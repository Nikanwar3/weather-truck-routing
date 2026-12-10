from datetime import datetime

from django.test import SimpleTestCase

from planner.forecast import hourly_series, nearest_hour_index, weather_at

SAMPLE_HOURLY = {
    "time": ["2026-12-10T00:00", "2026-12-10T01:00", "2026-12-10T02:00"],
    "wind_speed_10m": [10.0, 20.0, 30.0],
    "rain": [0.0, 0.1, 0.2],
    "snowfall": [0.0, 0.0, 0.5],
}


class NearestHourTests(SimpleTestCase):
    def test_exact_match(self):
        target = datetime.fromisoformat("2026-12-10T01:00")
        self.assertEqual(nearest_hour_index(SAMPLE_HOURLY["time"], target), 1)

    def test_rounds_to_nearest(self):
        target = datetime.fromisoformat("2026-12-10T01:40")
        self.assertEqual(nearest_hour_index(SAMPLE_HOURLY["time"], target), 2)


class WeatherAtTests(SimpleTestCase):
    def test_returns_values_at_nearest_hour(self):
        target = datetime.fromisoformat("2026-12-10T02:00")
        weather = weather_at(SAMPLE_HOURLY, target)
        self.assertEqual(weather.wind_mph, 30.0)
        self.assertEqual(weather.snow_in_hr, 0.5)


class HourlySeriesTests(SimpleTestCase):
    def test_caps_at_max_hours(self):
        series = hourly_series(SAMPLE_HOURLY, max_hours=2)
        self.assertEqual(len(series), 2)
        self.assertEqual(series[0]["hour_offset"], 0)
        self.assertEqual(series[1]["hour_offset"], 1)

    def test_full_series(self):
        series = hourly_series(SAMPLE_HOURLY, max_hours=10)
        self.assertEqual(len(series), 3)
