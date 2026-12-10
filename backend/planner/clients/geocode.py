"""Geocoding via OpenStreetMap Nominatim (free, no API key).

Nominatim's usage policy requires a descriptive User-Agent and caps usage at
~1 request/second, which is more than adequate for this app's interactive,
low-volume geocoding of two addresses per trip request.
"""
import httpx
from django.conf import settings


class GeocodeError(Exception):
    pass


def geocode(address: str) -> dict:
    try:
        resp = httpx.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": address, "format": "jsonv2", "limit": 1},
            headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
            timeout=10,
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise GeocodeError(f"Geocoding request failed: {exc}") from exc

    results = resp.json()
    if not results:
        raise GeocodeError(f"No match found for address: {address!r}")

    top = results[0]
    return {
        "lat": float(top["lat"]),
        "lon": float(top["lon"]),
        "display_name": top.get("display_name", address),
    }
