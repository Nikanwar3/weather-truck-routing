import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const client = axios.create({ baseURL: API_BASE_URL });

export async function planTrip({ origin, destination, departureDatetime, loadWeightLb, checkpointIntervalMiles }) {
  const { data } = await client.post("/api/trip/plan", {
    origin,
    destination,
    departure_datetime: departureDatetime,
    load_weight_lb: loadWeightLb,
    checkpoint_interval_miles: checkpointIntervalMiles,
  });
  return data;
}
