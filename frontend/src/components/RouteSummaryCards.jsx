import { riskColor } from "../riskColors";

export default function RouteSummaryCards({ routes, recommendedRouteId, selectedRouteId, onSelect }) {
  return (
    <div className="route-cards">
      {routes.map((route, idx) => {
        const isRecommended = route.route_id === recommendedRouteId;
        const isSelected = route.route_id === selectedRouteId;
        return (
          <button
            key={route.route_id}
            className={`route-card${isSelected ? " selected" : ""}${isRecommended ? " recommended" : ""}`}
            onClick={() => onSelect(route.route_id)}
            type="button"
          >
            <div className="route-card-header">
              <span>Route {idx + 1}</span>
              {isRecommended && <span className="badge">Recommended</span>}
            </div>
            <div className="route-stat">
              <span>Distance</span>
              <strong>{route.distance_miles} mi</strong>
            </div>
            <div className="route-stat">
              <span>Travel time</span>
              <strong>{(route.duration_min / 60).toFixed(1)} hr</strong>
            </div>
            <div className="route-stat">
              <span>No-Travel miles</span>
              <strong style={{ color: riskColor("No Travel") }}>{route.summary.no_travel_miles}</strong>
            </div>
            <div className="route-stat">
              <span>Severe miles</span>
              <strong style={{ color: riskColor("Severe") }}>{route.summary.severe_miles}</strong>
            </div>
            <div className="route-stat">
              <span>High miles</span>
              <strong style={{ color: riskColor("High") }}>{route.summary.high_miles}</strong>
            </div>
            <div className="route-stat">
              <span>Avg risk score</span>
              <strong>{route.summary.avg_risk_score}</strong>
            </div>
          </button>
        );
      })}
    </div>
  );
}
