"""Orchestrates geocoding -> routing -> checkpoint placement -> weather ->
risk classification -> recommendation into one trip-plan response."""
import math
from datetime import timedelta

from .clients.geocode import geocode
from .clients.routing import get_routes
from .clients.weather import get_forecast_batch
from .forecast import hourly_series, weather_at
from .geometry import build_checkpoints, segment_lengths_miles
from .recommendation import recommend, score_route
from .risk import classify_checkpoint

HEATMAP_HOURS = 49  # 0..48 inclusive


def plan_trip(origin_address: str, destination_address: str, departure_dt, load_lb: float, interval_miles: int) -> dict:
    origin = geocode(origin_address)
    destination = geocode(destination_address)

    raw_routes = get_routes(origin, destination, load_lb)

    routes_checkpoints = []
    for route in raw_routes:
        checkpoints = build_checkpoints(
            coords=route["coordinates"],
            steps=route["steps"],
            interval_miles=interval_miles,
            total_distance_miles=route["distance_miles"],
        )
        routes_checkpoints.append(checkpoints)

    max_eta_seconds = max(
        (cp.eta_seconds for checkpoints in routes_checkpoints for cp in checkpoints),
        default=0,
    )
    max_target_hours_from_now = max_eta_seconds / 3600
    forecast_days = max(3, math.ceil(max_target_hours_from_now / 24) + 2)

    all_points = [(cp.lat, cp.lon) for checkpoints in routes_checkpoints for cp in checkpoints]
    hourly_payloads = get_forecast_batch(all_points, forecast_days=forecast_days)

    cursor = 0
    routes_out = []
    scores = []
    recommended_heatmap = None

    for route, checkpoints in zip(raw_routes, routes_checkpoints):
        hourly_for_route = hourly_payloads[cursor : cursor + len(checkpoints)]
        cursor += len(checkpoints)

        checkpoint_out = []
        checkpoint_risks = []
        for cp, hourly in zip(checkpoints, hourly_for_route):
            arrival = departure_dt + timedelta(seconds=cp.eta_seconds)
            weather = weather_at(hourly, arrival)
            risk = classify_checkpoint(weather, load_lb)
            checkpoint_risks.append(risk.overall)
            checkpoint_out.append(
                {
                    "mile": cp.mile,
                    "lat": cp.lat,
                    "lon": cp.lon,
                    "eta": arrival.isoformat(),
                    "wind_mph": round(weather.wind_mph, 1),
                    "rain_in_hr": round(weather.rain_in_hr, 2),
                    "snow_in_hr": round(weather.snow_in_hr, 2),
                    "risk": risk.overall.label,
                    "risk_breakdown": {
                        "wind": risk.wind.label,
                        "rain": risk.rain.label,
                        "snow": risk.snow.label,
                    },
                }
            )

        segment_miles = segment_lengths_miles([cp.mile for cp in checkpoints])
        duration_min = route["duration_seconds"] / 60
        score = score_route(route["route_id"], checkpoint_risks, segment_miles, duration_min)
        scores.append(score)

        routes_out.append(
            {
                "route_id": route["route_id"],
                "distance_miles": round(route["distance_miles"], 1),
                "duration_min": round(duration_min, 1),
                "geometry": {"type": "LineString", "coordinates": route["coordinates"]},
                "checkpoints": checkpoint_out,
                "summary": {
                    "no_travel_miles": round(score.no_travel_miles, 1),
                    "severe_miles": round(score.severe_miles, 1),
                    "high_miles": round(score.high_miles, 1),
                    "avg_risk_score": round(score.avg_risk_score, 2),
                },
            }
        )

        # Build the 0-48h heatmap series off the first route's checkpoints
        # that we encounter and keep overwriting until we hit the
        # recommended one (cheap: just list/dict building, no extra calls).
        route["_heatmap_hourly"] = hourly_for_route
        route["_checkpoints"] = checkpoints

    recommended_id = recommend(scores)

    recommended_route = next(r for r in raw_routes if r["route_id"] == recommended_id)
    heatmap = []
    for cp, hourly in zip(recommended_route["_checkpoints"], recommended_route["_heatmap_hourly"]):
        series = hourly_series(hourly, max_hours=HEATMAP_HOURS)
        hourly_risk = []
        for entry in series:
            risk = classify_checkpoint(entry["weather"], load_lb)
            hourly_risk.append(
                {
                    "hour_offset": entry["hour_offset"],
                    "time": entry["time"],
                    "risk": risk.overall.label,
                }
            )
        heatmap.append({"mile": cp.mile, "lat": cp.lat, "lon": cp.lon, "hourly_risk": hourly_risk})

    return {
        "origin": origin,
        "destination": destination,
        "routes": routes_out,
        "recommended_route_id": recommended_id,
        "heatmap": {"route_id": recommended_id, "checkpoints": heatmap},
    }
