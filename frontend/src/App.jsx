import { useState } from "react";
import "./App.css";
import { planTrip } from "./api";
import TripForm from "./components/TripForm";
import MapView from "./components/MapView";
import RouteSummaryCards from "./components/RouteSummaryCards";
import HeatmapSlider from "./components/HeatmapSlider";

export default function App() {
  const [result, setResult] = useState(null);
  const [selectedRouteId, setSelectedRouteId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [heatmapEnabled, setHeatmapEnabled] = useState(false);
  const [heatmapHour, setHeatmapHour] = useState(0);

  async function handleSubmit(params) {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await planTrip(params);
      setResult(data);
      setSelectedRouteId(data.recommended_route_id);
      setHeatmapEnabled(false);
      setHeatmapHour(0);
    } catch (err) {
      const detail = err.response?.data?.detail || err.message || "Something went wrong.";
      setError(detail);
    } finally {
      setLoading(false);
    }
  }

  const referenceTime = result?.heatmap?.checkpoints?.[0]?.hourly_risk?.[0]?.time;

  return (
    <div className="app">
      <header>
        <h1>Weather-Aware Truck Routing</h1>
        <p>Pick the safest route by balancing weather risk, load weight, and travel time.</p>
      </header>

      <div className="layout">
        <aside>
          <TripForm onSubmit={handleSubmit} loading={loading} />
          {error && <div className="error-banner">{error}</div>}
          {result && (
            <>
              <RouteSummaryCards
                routes={result.routes}
                recommendedRouteId={result.recommended_route_id}
                selectedRouteId={selectedRouteId}
                onSelect={setSelectedRouteId}
              />
              <HeatmapSlider
                enabled={heatmapEnabled}
                hour={heatmapHour}
                onToggle={setHeatmapEnabled}
                onChange={setHeatmapHour}
                referenceTime={referenceTime}
              />
            </>
          )}
        </aside>

        <main>
          {result ? (
            <MapView
              routes={result.routes}
              selectedRouteId={selectedRouteId}
              heatmap={result.heatmap}
              heatmapHour={heatmapEnabled ? heatmapHour : null}
            />
          ) : (
            <div className="map-placeholder">Enter a trip to see routes on the map.</div>
          )}
        </main>
      </div>
    </div>
  );
}
