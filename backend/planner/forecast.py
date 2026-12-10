"""Pure helpers for reading values out of an Open-Meteo hourly forecast
payload — matching a specific arrival timestamp, or building a full 0-48h
series for the heatmap slider. Kept separate from the HTTP client (clients/
weather.py) so this logic is unit-testable without network access."""
from datetime import datetime, timezone

from .risk import CheckpointWeather


def _parse(iso: str) -> datetime:
    return datetime.fromisoformat(iso)


def _to_naive_utc(target: datetime) -> datetime:
    """Open-Meteo hourly timestamps are naive (requested with timezone=UTC).
    Normalize any aware datetime to naive UTC before comparing."""
    if target.tzinfo is not None:
        return target.astimezone(timezone.utc).replace(tzinfo=None)
    return target


def nearest_hour_index(times: list, target: datetime) -> int:
    target = _to_naive_utc(target)
    best_idx, best_diff = 0, None
    for i, t in enumerate(times):
        diff = abs((_parse(t) - target).total_seconds())
        if best_diff is None or diff < best_diff:
            best_idx, best_diff = i, diff
    return best_idx


def weather_at(hourly: dict, target: datetime) -> CheckpointWeather:
    idx = nearest_hour_index(hourly["time"], target)
    return CheckpointWeather(
        wind_mph=hourly["wind_speed_10m"][idx],
        rain_in_hr=hourly["rain"][idx],
        snow_in_hr=hourly["snowfall"][idx],
    )


def hourly_series(hourly: dict, max_hours: int = 49) -> list:
    """Returns up to max_hours entries starting at the first available hour
    (the forecast's own hour 0, i.e. "now"), each as
    {hour_offset, time, weather: CheckpointWeather}."""
    times = hourly["time"][:max_hours]
    out = []
    for i, t in enumerate(times):
        out.append(
            {
                "hour_offset": i,
                "time": t,
                "weather": CheckpointWeather(
                    wind_mph=hourly["wind_speed_10m"][i],
                    rain_in_hr=hourly["rain"][i],
                    snow_in_hr=hourly["snowfall"][i],
                ),
            }
        )
    return out
