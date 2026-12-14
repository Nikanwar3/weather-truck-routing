# Weather-Aware Truck Routing

A React + Django app that helps a truck driver pick the safest route between
two points by balancing weather risk (wind/rain/snow along the corridor),.
load weight, and travel time.

## How it works

1. **Geocode** the origin/destination addresses (OpenStreetMap Nominatim — free, no key).
2. **Route**: request up to 3 alternative truck (HGV) routes from OpenRouteService,
   restricted by the load weight.
3. **Checkpoints**: place a checkpoint every 10/25/50 miles (user's choice) along
   each route, interpolating each checkpoint's position and ETA from the route's
   turn-by-turn step timings (not just an average-speed guess).
4. **Weather**: fetch an hourly forecast (wind speed, rain rate, snowfall rate)
   for every checkpoint from Open-Meteo (free, no key), in mph / inches-per-hour
   to match the risk table directly.
5. **Risk**: classify each checkpoint's weather into Low / Moderate / High /
   Severe / No Travel per the thresholds below, then apply the load-weight
   override rules.
6. **Recommend**: rank the 3 routes and pick the best one.
7. **Visualize**: all routes, checkpoints, ETAs, and risk levels on a Leaflet
   map, plus a 0–48h forecast slider that re-colors the recommended route's
   checkpoints by the forecast at a scrubbed hour.

## Risk rules (as specified)

| Condition | Low | Moderate | High | Severe | No Travel |
|---|---|---|---|---|---|
| Wind | <25 mph | 25–34 | 35–44 | 45–54 | ≥55 mph |
| Rain | <0.10 in/hr | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | >1.00 |
| Snow | <0.5 in/hr | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | >3.0 |

A checkpoint's overall risk is the **worst** of its wind/rain/snow classification.

Load-weight overrides (apply on top of the wind classification):
- Wind ≥55 mph → No Travel, regardless of load.
- Wind 45–54 mph **and** load >30,000 lb → No Travel (upgraded from Severe).
- Wind 35–44 mph **and** load >40,000 lb → Severe (upgraded from High).

## Route recommendation

Routes are ranked, best first, by:

1. Fewest **No-Travel** miles — a segment the truck cannot safely traverse
   must be avoided before anything else is weighed. This isn't explicitly
   listed in the brief's 4-point ranking but is a necessary addition: No
   Travel is strictly worse than Severe, so it has to outrank the "fewest
   Severe miles" rule, not lose to it.
2. Fewest Severe miles
3. Fewest High miles
4. Lowest average risk score (mean of per-checkpoint risk, Low=0..No Travel=4)
5. Shortest travel time

See [backend/planner/recommendation.py](backend/planner/recommendation.py) and
[backend/planner/risk.py](backend/planner/risk.py) — both are pure functions,
fully unit tested in `backend/planner/tests/`.

## Design notes / known approximations

- **ETA interpolation** uses the route's own turn-by-turn step distances/durations
  (not a flat average speed), so ETAs reflect highway vs. surface-street speed
  changes along the route.
- **Checkpoint interval** (10/25/50 mi) is a parameter the driver picks per trip,
  not three simultaneous samplings — this matches "sample weather every 10/25/50
  miles" as a configurable granularity.
- **The 0–48h heatmap** is a forecast-exploration layer independent of the specific
  truck's ETA: it shows how corridor risk evolves over the next two days,
  scrubbed with a slider, computed for the recommended route's checkpoints.
  Hour 0 is the start of Open-Meteo's forecast window, not "right now" to the
  minute.
- Departure times far in the past aren't meaningfully supported — Open-Meteo is a
  forecast API, not a historical-weather one, so ETAs before "now" just resolve
  to the nearest available forecast hour.
- Nominatim (geocoding) is rate-limited to ~1 req/sec, which is fine for this
  app's two-geocode-calls-per-trip volume, but wouldn't scale to a batch/bulk
  use case without switching providers.

## Project layout

```
backend/    Django + DRF API (routing/weather/risk orchestration)
  planner/
    risk.py            risk classification + load-weight rules
    recommendation.py   route scoring/ranking
    geometry.py          polyline distance/ETA interpolation
    forecast.py          hourly-forecast lookup helpers
    clients/             geocode.py, routing.py, weather.py (external APIs)
    trip_planner.py       orchestrates the above into one response
    tests/                 unit tests for all of the above
frontend/   React (Vite) + Leaflet UI
render.yaml  Render.com deployment blueprint (two services: API + static site)
```

## Running locally

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set ORS_API_KEY (free signup, see below) and NOMINATIM_USER_AGENT
python manage.py migrate
python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env   # defaults to http://localhost:8000, fine for local dev
npm run dev
```

Open http://localhost:5173.

### Tests

```bash
cd backend && source .venv/bin/activate
python manage.py test planner
```

## API keys

- **OpenRouteService** (routing): free, no credit card — sign up at
  https://openrouteservice.org/dev/#/signup, then set `ORS_API_KEY` in
  `backend/.env`. Without it, `/api/trip/plan` returns a clear 502 explaining
  exactly this.
- **Open-Meteo** (weather) and **Nominatim** (geocoding): no key required.

## Deploying

`render.yaml` defines two Render services — a Python web service for the
Django API and a static site for the React build. From the Render dashboard,
"New > Blueprint", point it at this repo, and set the `ORS_API_KEY` secret
(and a real contact email in `NOMINATIM_USER_AGENT`) when prompted.

## Walkthrough

(Loom link goes here.)
