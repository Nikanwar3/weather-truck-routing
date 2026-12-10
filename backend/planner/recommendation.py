"""Route scoring and recommendation ranking."""
from dataclasses import dataclass

from .risk import RiskLevel


@dataclass(frozen=True)
class RouteScore:
    route_id: str
    no_travel_miles: float
    severe_miles: float
    high_miles: float
    avg_risk_score: float
    duration_min: float


def score_route(route_id: str, checkpoint_risks: list, segment_miles: list, duration_min: float) -> RouteScore:
    """checkpoint_risks[i] is the RiskLevel for the segment of length
    segment_miles[i] that checkpoint i represents (the interval ending at
    that checkpoint)."""
    no_travel = sum(m for r, m in zip(checkpoint_risks, segment_miles) if r == RiskLevel.NO_TRAVEL)
    severe = sum(m for r, m in zip(checkpoint_risks, segment_miles) if r == RiskLevel.SEVERE)
    high = sum(m for r, m in zip(checkpoint_risks, segment_miles) if r == RiskLevel.HIGH)
    avg_risk = sum(int(r) for r in checkpoint_risks) / len(checkpoint_risks) if checkpoint_risks else 0.0
    return RouteScore(
        route_id=route_id,
        no_travel_miles=no_travel,
        severe_miles=severe,
        high_miles=high,
        avg_risk_score=avg_risk,
        duration_min=duration_min,
    )


def recommend(scores: list) -> str:
    """Returns the route_id of the recommended route.

    Ranking order:
      1. Fewest No-Travel miles (a road segment the truck cannot legally/
         safely traverse must be avoided before anything else is weighed —
         this takes priority over the "fewest Severe miles" rule from the
         spec since No Travel is strictly worse than Severe).
      2. Fewest Severe miles
      3. Fewest High miles
      4. Lowest average risk score
      5. Shortest travel time
    """
    best = min(
        scores,
        key=lambda s: (
            s.no_travel_miles,
            s.severe_miles,
            s.high_miles,
            s.avg_risk_score,
            s.duration_min,
        ),
    )
    return best.route_id
