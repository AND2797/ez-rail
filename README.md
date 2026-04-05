# Railboard MVP

A lightweight front-end prototype for a cleaner train arrivals and departures experience, aimed at South Western Railway style journeys.

## What is included

- A polished single-page UI with:
  - origin and destination station inputs
  - departures or arrivals mode
  - route swap button
  - quick route shortcuts
  - service cards for the next trains
- A local demo data mode so the app works immediately without any setup
- A small integration seam for plugging in live board data later

## Project structure

```text
.
├── public/
│   ├── config.js
│   └── index.html
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── schemas/
│   │   └── services/
│   ├── requirements.txt
│   └── .env.example
├── src/
│   ├── app.js
│   ├── styles.css
│   ├── data/
│   ├── lib/
│   ├── services/
│   └── ui/
└── README.md
```

## Run it locally

Because this is a dependency-free static app, the easiest way to run it is with any local file server.

### Option 1: Python

```bash
python3 -m http.server 8000
```

Then open [http://localhost:8000/public/](http://localhost:8000/public/).

### Option 2: VS Code Live Server

If you already use Live Server, you can point it at this folder and open `public/index.html`.

## Run the backend

From [`backend/`](/Users/aditya/Projects/ez-rail/backend), create a virtual environment, install dependencies, and start FastAPI:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

The backend exposes:

- `GET /health`
- `GET /api/board?from=WAT&to=WOK&boardType=departures&when=2026-04-04T17:30:00.000Z`

Then point the frontend config at:

```js
window.RAILBOARD_API_BASE = "http://localhost:8001/api";
```

To enable live Darwin data, create `backend/.env` from [`backend/.env.example`](/Users/aditya/Projects/ez-rail/backend/.env.example) and set:

```env
DARWIN_LDBWS_TOKEN=your-token-here
```

The backend uses Darwin LDBWS `GetDepBoardWithDetails` for departures and `GetArrBoardWithDetails` for arrivals. If no token is configured, it falls back to demo data.

## Connecting live rail data

The current UI uses demo data unless you expose a backend endpoint and update [`public/config.js`](/Users/aditya/Projects/ez-rail/public/config.js):

```js
window.RAILBOARD_API_BASE = "http://localhost:3000/api";
```

That endpoint should respond to:

```text
GET /board?from=WAT&to=WOK&boardType=departures&when=2026-04-04T17:30:00.000Z
```

and return JSON like:

```json
{
  "mode": "live",
  "generatedAt": "2026-04-04T17:30:00.000Z",
  "services": [
    {
      "id": "service-1",
      "scheduledTime": "17:42",
      "relativeTime": "12 mins",
      "destination": "Woking",
      "operator": "South Western Railway",
      "platform": "9",
      "status": {
        "label": "On time",
        "variant": "ontime"
      },
      "callingPoints": ["Clapham Junction", "Woking"]
    }
  ]
}
```

## API notes

For live UK rail boards, a backend proxy is the safest shape because browser-side API keys are not secure and many transport APIs are not designed for direct client-side requests.

I checked current official provider information before scaffolding this:

- TransportAPI currently documents `app_id` and `app_key` authentication for its developer APIs: [developer.transportapi.com/docs](https://developer.transportapi.com/docs)
- TransportAPI’s rail information pages describe nationwide rail schedules and real-time information backed by official UK rail data sources: [transportapi.com/managed-services/rail-information](https://www.transportapi.com/managed-services/rail-information/)
- Their terms page currently mentions a free trial allowance of up to 30 requests per day, which is useful for an early prototype: [transportapi.com/terms](https://www.transportapi.com/terms/)

## Good next steps

1. Add a tiny Node proxy that maps this UI contract to your chosen live rail API.
2. Expand the station dataset into a full searchable station list.
3. Add service details like live calling points, delay reasons, and cancellation messaging.
