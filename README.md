# Aurora NZ

**Can I see the aurora australis from New Zealand tonight?**

Aurora NZ is a full-stack space weather dashboard that turns open, real-time data from
NOAA's Space Weather Prediction Center into a single, explainable answer for places across
New Zealand: an **Aurora Visibility Score** from 0 to 100, with alerts when it is worth
heading outside.

> Status: early development. The ingestion pipeline and the scoring API work; the web
> dashboard and alerts are next (see [Roadmap](#roadmap)).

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
                     Dashboard (Next.js) · alerts (Telegram / email)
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

Interactive docs are served at `/docs`.

## Running locally

With Docker:

```bash
docker compose up --build
# API on http://localhost:8000/docs; the worker starts filling the database right away
```

Without Docker (SQLite):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m app.worker &          # ingestion
uvicorn app.api.main:app --reload
```

Tests and linting:

```bash
cd backend
pytest
ruff check . && ruff format --check .
```

## Tech stack

Python 3.12 · FastAPI · SQLAlchemy 2 · PostgreSQL · httpx · astral · pytest · Docker ·
GitHub Actions. Frontend (planned): Next.js, TypeScript, MapLibre.

## Roadmap

- [x] Project skeleton, Docker Compose, CI
- [x] Ingestion of solar wind, Kp and OVATION; nowcast API with visibility score
- [ ] Dashboard: NZ map with the auroral oval, Kp gauge, Bz and solar wind charts
- [ ] Alerts by location and threshold (Telegram / email)
- [ ] Public deployment and live demo
- [ ] Kp forecasting with an LSTM model served through the API

## License

[MIT](LICENSE)
