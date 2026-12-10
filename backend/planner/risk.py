"""Weather risk classification and load-adjustment rules.

Pure, side-effect-free functions so they can be unit tested in isolation from
any network/API code. See README.md "Risk Rules" section for the source
thresholds this module encodes.
"""
from dataclasses import dataclass
from enum import IntEnum


class RiskLevel(IntEnum):
    """Ordinal so routes/checkpoints can be compared/maxed numerically."""

    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def label(self) -> str:
        return {
            RiskLevel.LOW: "Low",
            RiskLevel.MODERATE: "Moderate",
            RiskLevel.HIGH: "High",
            RiskLevel.SEVERE: "Severe",
            RiskLevel.NO_TRAVEL: "No Travel",
        }[self]


def wind_risk(wind_mph: float) -> RiskLevel:
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= 45:
        return RiskLevel.SEVERE
    if wind_mph >= 35:
        return RiskLevel.HIGH
    if wind_mph >= 25:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def rain_risk(rain_in_hr: float) -> RiskLevel:
    if rain_in_hr > 1.00:
        return RiskLevel.NO_TRAVEL
    if rain_in_hr >= 0.50:
        return RiskLevel.SEVERE
    if rain_in_hr >= 0.25:
        return RiskLevel.HIGH
    if rain_in_hr >= 0.10:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def snow_risk(snow_in_hr: float) -> RiskLevel:
    if snow_in_hr > 3.0:
        return RiskLevel.NO_TRAVEL
    if snow_in_hr >= 2.0:
        return RiskLevel.SEVERE
    if snow_in_hr >= 1.0:
        return RiskLevel.HIGH
    if snow_in_hr >= 0.5:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def load_adjusted_wind_risk(wind_mph: float, load_lb: float) -> RiskLevel:
    """Encodes the load-weight override rules, which only tighten (never
    loosen) the plain wind-threshold risk for heavier loads."""
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if 45 <= wind_mph < 55 and load_lb > 30_000:
        return RiskLevel.NO_TRAVEL
    if 35 <= wind_mph < 45 and load_lb > 40_000:
        return RiskLevel.SEVERE
    return wind_risk(wind_mph)


@dataclass(frozen=True)
class CheckpointWeather:
    wind_mph: float
    rain_in_hr: float
    snow_in_hr: float


@dataclass(frozen=True)
class CheckpointRisk:
    overall: RiskLevel
    wind: RiskLevel
    rain: RiskLevel
    snow: RiskLevel


def classify_checkpoint(weather: CheckpointWeather, load_lb: float) -> CheckpointRisk:
    """Worst-case-wins across the three weather factors, then apply the
    load/wind override rules on top of the plain wind classification."""
    w_risk = load_adjusted_wind_risk(weather.wind_mph, load_lb)
    r_risk = rain_risk(weather.rain_in_hr)
    s_risk = snow_risk(weather.snow_in_hr)
    overall = max(w_risk, r_risk, s_risk)
    return CheckpointRisk(overall=overall, wind=w_risk, rain=r_risk, snow=s_risk)
