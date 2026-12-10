"""Exercises the full plan_trip() pipeline end-to-end against the *real*
Nominatim (geocoding) and Open-Meteo (weather) APIs, with OpenRouteService
mocked out (so this runs without an ORS_API_KEY). Useful for sanity-checking
the geometry/weather/risk/recommendation wiring in isolation from ORS.

Run from backend/ with the venv active:
    python scripts/smoke_test_mocked_routing.py
"""
import os
import sys
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from planner import trip_planner  # noqa: E402
from planner.clients.geocode import geocode  # noqa: E402

# Two slightly offset straight-line "routes" between real geocoded points,
# standing in for what ORS would normally return.
def fake_routes(origin, destination, load_lb, target_count=3):
    lon1, lat1 = origin["lon"], origin["lat"]
    lon2, lat2 = destination["lon"], destination["lat"]
    mid_lat_a = (lat1 + lat2) / 2 + 0.3
    mid_lat_b = (lat1 + lat2) / 2 - 0.3

    def route(route_id, mid_lat, speed_mph):
        coords = [[lon1, lat1], [(lon1 + lon2) / 2, mid_lat], [lon2, lat2]]
        from planner.geometry import cumulative_distances

        distance_miles = cumulative_distances(coords)[-1]
        duration_seconds = distance_miles / speed_mph * 3600
        steps = [{"distance": distance_miles * 1609.344 / 2, "duration": duration_seconds / 2}] * 2
        return {
            "route_id": route_id,
            "coordinates": coords,
            "distance_miles": distance_miles,
            "duration_seconds": duration_seconds,
            "steps": steps,
        }

    return [
        route("route-1", mid_lat_a, 55),
        route("route-2", mid_lat_b, 50),
        route("route-3", (lat1 + lat2) / 2, 45),
    ]


def main():
    with mock.patch.object(trip_planner, "get_routes", side_effect=fake_routes):
        result = trip_planner.plan_trip(
            origin_address="Chicago, IL",
            destination_address="Indianapolis, IN",
            departure_dt=datetime.now(timezone.utc) + timedelta(hours=1),
            load_lb=35_000,
            interval_miles=25,
        )

    print("Recommended route:", result["recommended_route_id"])
    for route in result["routes"]:
        print(
            f"  {route['route_id']}: {route['distance_miles']} mi, "
            f"{route['duration_min']} min, summary={route['summary']}"
        )
    print("Checkpoints on recommended route:")
    recommended = next(r for r in result["routes"] if r["route_id"] == result["recommended_route_id"])
    for cp in recommended["checkpoints"]:
        print(f"  mile {cp['mile']:>6} eta={cp['eta']} risk={cp['risk']}")
    print("Heatmap checkpoints:", len(result["heatmap"]["checkpoints"]))
    print("Heatmap hours per checkpoint:", len(result["heatmap"]["checkpoints"][0]["hourly_risk"]))


if __name__ == "__main__":
    main()
