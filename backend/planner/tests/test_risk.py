from django.test import SimpleTestCase

from planner.risk import (
    CheckpointWeather,
    RiskLevel,
    classify_checkpoint,
    rain_risk,
    snow_risk,
    wind_risk,
)


class WindThresholdTests(SimpleTestCase):
    def test_boundaries(self):
        cases = [
            (0, RiskLevel.LOW),
            (24.9, RiskLevel.LOW),
            (25, RiskLevel.MODERATE),
            (34.9, RiskLevel.MODERATE),
            (35, RiskLevel.HIGH),
            (44.9, RiskLevel.HIGH),
            (45, RiskLevel.SEVERE),
            (54.9, RiskLevel.SEVERE),
            (55, RiskLevel.NO_TRAVEL),
            (80, RiskLevel.NO_TRAVEL),
        ]
        for mph, expected in cases:
            with self.subTest(mph=mph):
                self.assertEqual(wind_risk(mph), expected)


class RainThresholdTests(SimpleTestCase):
    def test_boundaries(self):
        cases = [
            (0.0, RiskLevel.LOW),
            (0.09, RiskLevel.LOW),
            (0.10, RiskLevel.MODERATE),
            (0.24, RiskLevel.MODERATE),
            (0.25, RiskLevel.HIGH),
            (0.49, RiskLevel.HIGH),
            (0.50, RiskLevel.SEVERE),
            (1.00, RiskLevel.SEVERE),
            (1.01, RiskLevel.NO_TRAVEL),
        ]
        for rate, expected in cases:
            with self.subTest(rate=rate):
                self.assertEqual(rain_risk(rate), expected)


class SnowThresholdTests(SimpleTestCase):
    def test_boundaries(self):
        cases = [
            (0.0, RiskLevel.LOW),
            (0.49, RiskLevel.LOW),
            (0.5, RiskLevel.MODERATE),
            (0.99, RiskLevel.MODERATE),
            (1.0, RiskLevel.HIGH),
            (1.99, RiskLevel.HIGH),
            (2.0, RiskLevel.SEVERE),
            (3.0, RiskLevel.SEVERE),
            (3.01, RiskLevel.NO_TRAVEL),
        ]
        for rate, expected in cases:
            with self.subTest(rate=rate):
                self.assertEqual(snow_risk(rate), expected)


class LoadRuleTests(SimpleTestCase):
    def test_55_plus_always_no_travel_regardless_of_load(self):
        light = classify_checkpoint(CheckpointWeather(60, 0, 0), load_lb=5_000)
        heavy = classify_checkpoint(CheckpointWeather(60, 0, 0), load_lb=60_000)
        self.assertEqual(light.overall, RiskLevel.NO_TRAVEL)
        self.assertEqual(heavy.overall, RiskLevel.NO_TRAVEL)

    def test_45_to_54_heavy_load_upgrades_to_no_travel(self):
        result = classify_checkpoint(CheckpointWeather(50, 0, 0), load_lb=30_001)
        self.assertEqual(result.overall, RiskLevel.NO_TRAVEL)

    def test_45_to_54_light_load_stays_severe(self):
        result = classify_checkpoint(CheckpointWeather(50, 0, 0), load_lb=30_000)
        self.assertEqual(result.overall, RiskLevel.SEVERE)

    def test_35_to_44_heavy_load_upgrades_to_severe(self):
        result = classify_checkpoint(CheckpointWeather(40, 0, 0), load_lb=40_001)
        self.assertEqual(result.overall, RiskLevel.SEVERE)

    def test_35_to_44_light_load_stays_high(self):
        result = classify_checkpoint(CheckpointWeather(40, 0, 0), load_lb=40_000)
        self.assertEqual(result.overall, RiskLevel.HIGH)

    def test_load_rules_do_not_apply_outside_their_wind_band(self):
        # 20,000 lb at 20 mph wind: no override band applies, plain low risk.
        result = classify_checkpoint(CheckpointWeather(20, 0, 0), load_lb=100_000)
        self.assertEqual(result.overall, RiskLevel.LOW)


class WorstCaseAcrossFactorsTests(SimpleTestCase):
    def test_severe_rain_dominates_low_wind(self):
        result = classify_checkpoint(CheckpointWeather(wind_mph=5, rain_in_hr=0.75, snow_in_hr=0), load_lb=10_000)
        self.assertEqual(result.overall, RiskLevel.SEVERE)
        self.assertEqual(result.rain, RiskLevel.SEVERE)
        self.assertEqual(result.wind, RiskLevel.LOW)

    def test_no_travel_snow_dominates_everything(self):
        result = classify_checkpoint(CheckpointWeather(wind_mph=10, rain_in_hr=0.05, snow_in_hr=5.0), load_lb=10_000)
        self.assertEqual(result.overall, RiskLevel.NO_TRAVEL)
