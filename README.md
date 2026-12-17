# Aurora NZ

**Can I see the aurora australis from New Zealand tonight?**

Aurora NZ is a full-stack space weather dashboard that turns open, real-time data from
NOAA's Space Weather Prediction Center into a single, explainable answer for places across
New Zealand: an **Aurora Visibility Score** from 0 to 100, with alerts when it is worth
heading outside.

![Aurora NZ dashboard on a quiet night: Kp 2.3, the auroral oval far south of New Zealand](docs/dashboard.png)

> Status: in development. Ingestion, scoring, the dashboard, the LSTM Kp forecast and Telegram
> alerts all work against live data; a public deployment is next (see [Roadmap](#roadmap)).

## How it works

```
 NOAA SWPC (solar wind, Kp, OVATION)      Open-Meteo (cloud cover)
            │                                       │
            ▼                                       │
   ┌──────────────────┐     ┌────────────┐          │
   │ Ingestion worker │────▶│ PostgreSQL │          │
   │  (every 1-15 min)│     └─────┬──────┘          │
   └──────────────────┘           │                 │
                                  ▼                 ▼
                        ┌──────────────────────────────┐
                        │  FastAPI  ·  scoring engine  │
                        └──────────────┬───────────────┘
                                       ▼
         Next.js dashboard (map, charts) · Telegram bot and alerts (worker)
```

### Data sources

| Source | What | Cadence |
| --- | --- | --- |
| [NOAA SWPC real-time solar wind](https://services.swpc.noaa.gov/json/rtsw/) | Speed, density, temperature and IMF (Bx, By, **Bz**, Bt) at L1, from the spacecraft SWPC marks as active | 1 min |
| [NOAA planetary Kp forecast](https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json) | Observed, estimated and predicted Kp, NOAA G-scale | 3 h |
| [NOAA OVATION Prime](https://services.swpc.noaa.gov/json/ovation_aurora_latest.json) | Aurora probability on a 1° global grid, 30-90 min ahead | ~5 min |
| [Open-Meteo](https://open-meteo.com/) | Hourly total cloud cover | 1 h |

All sources are free and need no API key.

### The Aurora Visibility Score

From New Zealand the aurora sits low on the southern horizon, so "is the auroral oval
active?" is not the same question as "can I see it from here?". The score multiplies four
factors between 0 and 1:

1. **Geomagnetic**: the OVATION probability of each grid cell poleward of you, weighted by
   how high above your horizon emission at ~200 km altitude would appear from that
   distance. Cells that sink below ~2° of elevation (about 1,600 km away) do not count.
2. **Darkness**: 0 in daylight and civil twilight, 1 when the sun is 18° below the horizon.
   Around the December solstice, full darkness in Southland lasts only an hour or two
   around 1:30 am, and the score shows that.
3. **Moon**: a bright moon high in the sky washes out faint aurora.
4. **Cloud**: the clear-sky fraction for the current hour.

`score = 100 × geomagnetic × darkness × moon × cloud`, rated *unlikely* (< 10),
*possible* (10-30), *good* (30-60) or *excellent* (≥ 60). Every API response includes each
factor and the part of the oval you are looking at, so the number is never a black box.

## API

| Endpoint | Description |
| --- | --- |
| `GET /api/v1/now` | Latest solar wind sample, latest Kp and the highest Kp expected in the next 24 h |
| `GET /api/v1/solar-wind?hours=24` | Solar wind time series |
| `GET /api/v1/kp?days=3` | Kp history and forecast |
| `GET /api/v1/locations` | Preset viewing spots (Stewart Island, Invercargill, Lake Tekapo, ...) |
| `GET /api/v1/score?lat=-46.41&lon=168.35` | Visibility score and breakdown for any southern-hemisphere point |
| `GET /api/v1/score/locations` | Scores for every preset location |
| `GET /api/v1/forecast` | Next-24 h Kp forecast from the LSTM model (needs `AURORA_KP_FORECAST_URL`) |
| `GET /api/v1/ovation` | Latest OVATION grid around New Zealand (longitudes 0-360, so boxes can cross 180°) |

Interactive docs are served at `/docs`.

## Telegram alerts

The worker runs a Telegram bot. Anyone can subscribe to a place and a score threshold, and
the bot messages them when the aurora is worth going out for:

```
/subscribe invercargill 30    alert me when Invercargill reaches 30/100
/subscribe tekapo             default threshold (30)
/list                         my alerts
/now                          scores for every place right now
/unsubscribe all
```

Every five minutes the worker scores each subscribed place and messages the chats whose
threshold is reached, at most once every 6 hours per place, so a long storm is one alert and
not dozens. An alert says where to look and why:

```
🌌 Aurora alert: Invercargill
Visibility score 42/100 (good).
Look south: the oval is about 12° above the horizon (35% aurora probability at 55°S).
Kp 6.3, Bz -11.8 nT, cloud 20%.
```

To turn it on, create a bot with [@BotFather](https://t.me/BotFather) and set
`AURORA_TELEGRAM_BOT_TOKEN` (for Docker Compose, in a `.env` file next to
`docker-compose.yml`). Without a token the bot and alerts stay off and everything else works.
Chats that block the bot are removed automatically.

## Kp forecast with machine learning

NOAA forecasts Kp three days ahead, but only coarsely. The companion project
[kp-forecast](https://github.com/Flagos21/kp-forecast) trains an LSTM on decades of Kp history,
exports it to ONNX and serves it with FastAPI. Aurora NZ calls it through
`AURORA_KP_FORECAST_URL` and shows both forecasts side by side. If the service is down the API
serves its last forecast, and without it the rest of the dashboard keeps working.

## Dashboard

The Next.js frontend shows:

- **Stat tiles**: current Kp and NOAA G-scale, the highest Kp expected in the next 24 hours,
  IMF Bz with its direction, solar wind speed and density, and how fresh the data is.
- **Map**: the OVATION aurora probability grid over New Zealand and the Southern Ocean, a marker
  for each place with its score, and a dashed line showing where to look from the selected place.
- **Location table**: every place with its score and the four factors behind it, plus a
  plain-language explanation ("Look south: the best visible part of the oval is at 54°S, about
  840 km away and 9° above the horizon...").
- **Charts**: Bz and solar wind speed over the last 24 hours, and Kp in 3-hour blocks
  (observed vs forecast) against the G1 storm threshold.
- **Kp forecast**: the next 24 hours from an LSTM model, compared with NOAA's own forecast,
  with the chance of a geomagnetic storm in each 3-hour block.

The map uses Natural Earth coastlines bundled with the app, so it needs no tile service or API
key. The browser talks only to the Next.js server, which proxies `/api/v1/*` to the backend
(`API_URL`), so one Docker image works against any backend.

## Running locally

With Docker:

```bash
docker compose up --build
# Dashboard on http://localhost:3000, API docs on http://localhost:8000/docs.
# The worker starts filling the database right away.
```

Without Docker (SQLite):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m app.worker &          # ingestion
uvicorn app.api.main:app --reload

cd ../frontend
npm install
npm run dev                     # http://localhost:3000, proxies to localhost:8000
```

Tests and linting:

```bash
cd backend && pytest && ruff check . && ruff format --check .
cd frontend && npm test && npm run lint && npm run typecheck && npm run format:check
```

## Chilean satellite tracker

[`satelites-chile/`](satelites-chile/) is a side project in the same stack: a live 3D globe
with every Chilean satellite still in orbit (SUCHAI-4, LEMU NGE, FASat-Charlie, FASat-Bravo),
their orbits, and their next passes over cities in Chile and New Zealand. `docker compose up
satelites` serves it on http://localhost:8091 (set `SATELITES_PORT` to change it).

## Tech stack

**Backend**: Python 3.12 · FastAPI · SQLAlchemy 2 · PostgreSQL · httpx · astral · pytest.
**Frontend**: Next.js 16 · React 19 · TypeScript · MapLibre GL · Recharts · Vitest.
**Ops**: Docker Compose · GitHub Actions.

## Roadmap

- [x] Project skeleton, Docker Compose, CI
- [x] Ingestion of solar wind, Kp and OVATION; nowcast API with visibility score
- [x] Dashboard: NZ map with the auroral oval, Kp, Bz and solar wind charts
- [x] Alerts by location and threshold (Telegram bot)
- [ ] Public deployment and live demo
- [x] Kp forecasting with an LSTM model ([kp-forecast](https://github.com/Flagos21/kp-forecast)) served through the API

## License

[MIT](LICENSE)
