"""Polyline math: cumulative distance, checkpoint placement, and ETA
interpolation along a route's geometry using its turn-by-turn step timing."""
import math
from dataclasses import dataclass


EARTH_RADIUS_MILES = 3958.8


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def cumulative_distances(coords: list) -> list:
    """coords: list of (lon, lat) pairs (GeoJSON order). Returns cumulative
    miles at each coordinate, starting at 0.0."""
    cum = [0.0]
    for i in range(1, len(coords)):
        lon1, lat1 = coords[i - 1]
        lon2, lat2 = coords[i]
        cum.append(cum[-1] + haversine_miles(lat1, lon1, lat2, lon2))
    return cum


@dataclass(frozen=True)
class Checkpoint:
    mile: float
    lat: float
    lon: float
    eta_seconds: float


def _interpolate_latlon(coords: list, cum: list, target_mile: float) -> tuple:
    if target_mile <= cum[0]:
        lon, lat = coords[0]
        return lat, lon
    if target_mile >= cum[-1]:
        lon, lat = coords[-1]
        return lat, lon
    for i in range(1, len(cum)):
        if cum[i] >= target_mile:
            seg_len = cum[i] - cum[i - 1]
            frac = 0.0 if seg_len == 0 else (target_mile - cum[i - 1]) / seg_len
            lon1, lat1 = coords[i - 1]
            lon2, lat2 = coords[i]
            lat = lat1 + frac * (lat2 - lat1)
            lon = lon1 + frac * (lon2 - lon1)
            return lat, lon
    lon, lat = coords[-1]
    return lat, lon


def _interpolate_eta(step_cum_miles: list, step_cum_seconds: list, target_mile: float) -> float:
    """step_cum_miles/step_cum_seconds are parallel cumulative arrays built
    from the route's turn-by-turn steps (more accurate than assuming a
    constant average speed over the whole route)."""
    if target_mile <= step_cum_miles[0]:
        return step_cum_seconds[0]
    if target_mile >= step_cum_miles[-1]:
        return step_cum_seconds[-1]
    for i in range(1, len(step_cum_miles)):
        if step_cum_miles[i] >= target_mile:
            seg_len = step_cum_miles[i] - step_cum_miles[i - 1]
            frac = 0.0 if seg_len == 0 else (target_mile - step_cum_miles[i - 1]) / seg_len
            seg_time = step_cum_seconds[i] - step_cum_seconds[i - 1]
            return step_cum_seconds[i - 1] + frac * seg_time
    return step_cum_seconds[-1]


def build_checkpoints(
    coords: list,
    steps: list,
    interval_miles: float,
    total_distance_miles: float,
) -> list:
    """coords: GeoJSON (lon, lat) route geometry.
    steps: ORS step list, each with distance (meters), duration (seconds).
    Places a checkpoint every `interval_miles`, always including the final
    destination as the last checkpoint even if it falls short of a full
    interval.
    """
    cum = cumulative_distances(coords)

    step_cum_miles = [0.0]
    step_cum_seconds = [0.0]
    for step in steps:
        step_cum_miles.append(step_cum_miles[-1] + step["distance"] / 1609.344)
        step_cum_seconds.append(step_cum_seconds[-1] + step["duration"])

    checkpoints = []
    mile = interval_miles
    while mile < total_distance_miles:
        lat, lon = _interpolate_latlon(coords, cum, mile)
        eta = _interpolate_eta(step_cum_miles, step_cum_seconds, mile)
        checkpoints.append(Checkpoint(mile=round(mile, 1), lat=lat, lon=lon, eta_seconds=eta))
        mile += interval_miles

    lat, lon = _interpolate_latlon(coords, cum, total_distance_miles)
    eta = _interpolate_eta(step_cum_miles, step_cum_seconds, total_distance_miles)
    checkpoints.append(Checkpoint(mile=round(total_distance_miles, 1), lat=lat, lon=lon, eta_seconds=eta))

    return checkpoints


def segment_lengths_miles(checkpoint_miles: list) -> list:
    """Length attributed to each checkpoint = distance since the previous
    checkpoint (first checkpoint's segment starts at mile 0)."""
    lengths = []
    prev = 0.0
    for m in checkpoint_miles:
        lengths.append(m - prev)
        prev = m
    return lengths
