"""Routing via OpenRouteService (free tier, truck/HGV-aware profile).

Requires ORS_API_KEY (see backend/.env.example) — sign up free at
https://openrouteservice.org/dev/#/signup.
"""
import httpx
from django.conf import settings

ORS_URL = "https://api.openrouteservice.org/v2/directions/driving-hgv/geojson"
LB_TO_METRIC_TONS = 0.000453592


class RoutingError(Exception):
    pass


def get_routes(origin: dict, destination: dict, load_lb: float, target_count: int = 3) -> list:
    if not settings.ORS_API_KEY:
        raise RoutingError(
            "ORS_API_KEY is not configured. Get a free key at "
            "https://openrouteservice.org/dev/#/signup and set it in backend/.env "
            "(see .env.example)."
        )

    body = {
        "coordinates": [[origin["lon"], origin["lat"]], [destination["lon"], destination["lat"]]],
        "alternative_routes": {
            "target_count": target_count,
            "weight_factor": 1.6,
            "share_factor": 0.6,
        },
        "instructions": True,
        "geometry_simplify": False,
    }
    if load_lb and load_lb > 0:
        body["profile_params"] = {"restrictions": {"weight": round(load_lb * LB_TO_METRIC_TONS, 2)}}

    try:
        resp = httpx.post(
            ORS_URL,
            json=body,
            headers={
                "Authorization": settings.ORS_API_KEY,
                "Content-Type": "application/json; charset=utf-8",
                "Accept": "application/geo+json",
            },
            timeout=20,
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise RoutingError(f"Routing API error ({exc.response.status_code}): {exc.response.text}") from exc
    except httpx.HTTPError as exc:
        raise RoutingError(f"Routing request failed: {exc}") from exc

    data = resp.json()
    features = data.get("features", [])
    if not features:
        raise RoutingError("No routes returned for the given origin/destination.")

    routes = []
    for i, feature in enumerate(features):
        props = feature["properties"]
        steps = []
        for segment in props.get("segments", []):
            steps.extend(segment.get("steps", []))
        routes.append(
            {
                "route_id": f"route-{i + 1}",
                "coordinates": feature["geometry"]["coordinates"],
                "distance_miles": props["summary"]["distance"] / 1609.344,
                "duration_seconds": props["summary"]["duration"],
                "steps": steps,
            }
        )
    return routes
