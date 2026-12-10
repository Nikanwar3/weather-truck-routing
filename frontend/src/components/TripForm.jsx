import { useState } from "react";

function nowLocalInputValue() {
  const d = new Date(Date.now() + 60 * 60 * 1000); // default: 1h from now
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

export default function TripForm({ onSubmit, loading }) {
  const [origin, setOrigin] = useState("Chicago, IL");
  const [destination, setDestination] = useState("Indianapolis, IN");
  const [departure, setDeparture] = useState(nowLocalInputValue());
  const [loadWeight, setLoadWeight] = useState(35000);
  const [interval, setInterval] = useState(25);

  function handleSubmit(e) {
    e.preventDefault();
    onSubmit({
      origin,
      destination,
      departureDatetime: new Date(departure).toISOString(),
      loadWeightLb: Number(loadWeight),
      checkpointIntervalMiles: Number(interval),
    });
  }

  return (
    <form className="trip-form" onSubmit={handleSubmit}>
      <h2>Plan a route</h2>

      <label>
        Origin
        <input value={origin} onChange={(e) => setOrigin(e.target.value)} placeholder="City, State" required />
      </label>

      <label>
        Destination
        <input
          value={destination}
          onChange={(e) => setDestination(e.target.value)}
          placeholder="City, State"
          required
        />
      </label>

      <label>
        Departure date/time
        <input type="datetime-local" value={departure} onChange={(e) => setDeparture(e.target.value)} required />
      </label>

      <label>
        Load weight (lb)
        <input
          type="number"
          min="0"
          max="200000"
          step="500"
          value={loadWeight}
          onChange={(e) => setLoadWeight(e.target.value)}
          required
        />
      </label>

      <label>
        Checkpoint sampling interval
        <select value={interval} onChange={(e) => setInterval(e.target.value)}>
          <option value={10}>Every 10 miles (finest)</option>
          <option value={25}>Every 25 miles</option>
          <option value={50}>Every 50 miles (coarsest)</option>
        </select>
      </label>

      <button type="submit" disabled={loading}>
        {loading ? "Planning route..." : "Find safest route"}
      </button>
    </form>
  );
}
