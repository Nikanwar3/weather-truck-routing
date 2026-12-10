import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, useMap } from "react-leaflet";
import { useEffect } from "react";
import "leaflet/dist/leaflet.css";
import { riskColor } from "../riskColors";

const ROUTE_COLORS = ["#1d6fd6", "#9b59b6", "#16a085"];

function FitBounds({ routes }) {
  const map = useMap();
  useEffect(() => {
    if (!routes.length) return;
    const allCoords = routes.flatMap((r) => r.geometry.coordinates);
    if (!allCoords.length) return;
    const bounds = allCoords.map(([lon, lat]) => [lat, lon]);
    map.fitBounds(bounds, { padding: [30, 30] });
  }, [routes, map]);
  return null;
}

export default function MapView({ routes, selectedRouteId, heatmap, heatmapHour }) {
  const showHeatmap = heatmapHour !== null && heatmap;

  return (
    <MapContainer center={[39.5, -89.0]} zoom={6} className="map">
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      />
      <FitBounds routes={routes} />

      {routes.map((route, idx) => {
        const isSelected = route.route_id === selectedRouteId;
        const positions = route.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
        return (
          <Polyline
            key={route.route_id}
            positions={positions}
            pathOptions={{
              color: ROUTE_COLORS[idx % ROUTE_COLORS.length],
              weight: isSelected ? 6 : 3,
              opacity: isSelected ? 0.95 : 0.45,
            }}
          />
        );
      })}

      {!showHeatmap &&
        routes
          .filter((r) => r.route_id === selectedRouteId)
          .flatMap((route) =>
            route.checkpoints.map((cp) => (
              <CircleMarker
                key={`${route.route_id}-${cp.mile}`}
                center={[cp.lat, cp.lon]}
                radius={7}
                pathOptions={{ color: "#222", weight: 1, fillColor: riskColor(cp.risk), fillOpacity: 0.9 }}
              >
                <Popup>
                  <strong>Mile {cp.mile}</strong>
                  <br />
                  ETA: {new Date(cp.eta).toLocaleString()}
                  <br />
                  Risk: <strong style={{ color: riskColor(cp.risk) }}>{cp.risk}</strong>
                  <br />
                  Wind: {cp.wind_mph} mph ({cp.risk_breakdown.wind})
                  <br />
                  Rain: {cp.rain_in_hr} in/hr ({cp.risk_breakdown.rain})
                  <br />
                  Snow: {cp.snow_in_hr} in/hr ({cp.risk_breakdown.snow})
                </Popup>
              </CircleMarker>
            ))
          )}

      {showHeatmap &&
        heatmap.checkpoints.map((cp) => {
          const entry = cp.hourly_risk[heatmapHour] ?? cp.hourly_risk[cp.hourly_risk.length - 1];
          return (
            <CircleMarker
              key={`heatmap-${cp.mile}`}
              center={[cp.lat, cp.lon]}
              radius={9}
              pathOptions={{ color: "#222", weight: 1, fillColor: riskColor(entry.risk), fillOpacity: 0.85 }}
            >
              <Popup>
                <strong>Mile {cp.mile}</strong>
                <br />
                Forecast time: {new Date(entry.time).toLocaleString()}
                <br />
                Risk: <strong style={{ color: riskColor(entry.risk) }}>{entry.risk}</strong>
              </Popup>
            </CircleMarker>
          );
        })}
    </MapContainer>
  );
}
