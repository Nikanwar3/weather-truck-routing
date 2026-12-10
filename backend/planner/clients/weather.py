"""Weather via Open-Meteo (free, no API key required).

Uses the batch-location form of the forecast endpoint so one HTTP call
fetches hourly data for every checkpoint on a route at once.
"""
import httpx

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_VARS = "wind_speed_10m,rain,snowfall"


class WeatherError(Exception):
    pass


def get_forecast_batch(points: list, forecast_days: int) -> list:
    """points: list of (lat, lon). Returns a list of hourly dicts, one per
    point, each shaped {"time": [...], "wind_speed_10m": [...], "rain": [...],
    "snowfall": [...]}, in the same order as `points`."""
    forecast_days = max(1, min(forecast_days, 16))
    lats = ",".join(str(p[0]) for p in points)
    lons = ",".join(str(p[1]) for p in points)

    try:
        resp = httpx.get(
            OPEN_METEO_URL,
            params={
                "latitude": lats,
                "longitude": lons,
                "hourly": HOURLY_VARS,
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "UTC",
                "forecast_days": forecast_days,
            },
            timeout=20,
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise WeatherError(f"Weather request failed: {exc}") from exc

    data = resp.json()
    # Single-location requests return one object; multi-location requests
    # return a list of objects in request order.
    payloads = data if isinstance(data, list) else [data]
    return [p["hourly"] for p in payloads]
