# TravelConnect — Travel Information Aggregation Platform

TravelConnect is a Flask backend that looks up a city once and returns geography, weather, and country information in one JSON response. Clients talk only to TravelConnect. The service talks to the public providers, normalizes their different payloads, stores useful local data, and handles timeouts, retries, and caching.

## Problem statement

Trip planning usually needs several facts at the same time: where a city is, what the weather looks like, and basic country details such as capital, currency, and languages.

Those facts live in different public APIs, each with its own URL, query parameters, and JSON shape. A client that calls every provider itself must learn all of those contracts and handle every failure separately.

TravelConnect solves that as an aggregation API. For a request such as Chennai, it:

1. Resolves the city to coordinates.
2. Fetches current weather and a short forecast.
3. Fetches country information.
4. Combines the results into one response.

This project is an API aggregation service. It is not an API gateway or management platform.

## Features

- Search destinations by city name and return ranked matches.
- Build a unified destination summary from geography, weather, and country data.
- Store resolved destinations and look them up later by TravelConnect id.
- Save, list, and delete bookmarked destinations.
- Record search and summary history with timestamps.
- Cache provider results in PostgreSQL.
- Retry only transient provider failures, with a hard stop.
- Return a partial summary when weather or country lookup fails after the city was found.
- Expose Swagger/OpenAPI docs at `/docs`.
- Provide a `/health` check that verifies database connectivity.

## Technology stack

| Technology | Version | Why it was selected |
| --- | --- | --- |
| Python | 3.12+ | Matches the rest of the backend work and current library support. |
| Flask | 3.1.3 | Small, explicit WSGI framework. Easy to show request flow in an interview. |
| Flask-SQLAlchemy | 3.1.1 | Flask integration for SQLAlchemy models and sessions. |
| SQLAlchemy | 2.0.59 | Current 2.0 ORM line used by Flask-SQLAlchemy. |
| Flask-Migrate / Alembic | 4.1.0 / 1.20.1 | Versioned schema changes instead of hand-edited tables. |
| PostgreSQL | local install | Relational storage for destinations, history, bookmarks, and cache. |
| psycopg | 3.3.10 | Current PostgreSQL driver. Connection URLs use `postgresql+psycopg://`. |
| requests | 2.34.2 | Synchronous HTTP client. Flask itself is synchronous, so this stays simple. |
| Pydantic | 2.14.4 | Validates provider payloads and public request/response schemas. |
| flask-openapi3 | 4.3.2 | Builds Swagger docs from the same Pydantic models used by the routes. |
| pytest | 9.2.0 | Unit and integration tests. |
| python-dotenv | 1.2.4 | Loads local `.env` values without committing secrets. |

Redis, Kafka, Docker, and microservices were left out on purpose. The first version runs from a normal virtual environment.

## Architecture

```text
Client
  -> Flask routes
    -> Services
      -> PostgreSQL
      -> Provider clients
        -> Open-Meteo Geocoding
        -> Open-Meteo Forecast
        -> countries.dev
```

Layer responsibilities:

- **Routes** read query parameters or JSON bodies, call a service, and choose the HTTP status.
- **Services** contain product rules: ranking matches, writing history, reading cache, combining providers.
- **Integrations** call external APIs and raise typed errors. They do not know about tables.
- **Models** are the PostgreSQL tables.
- **Schemas** are the JSON contracts.

![TravelConnect Architecture](docs/architecture.svg)

### Request lifecycle for a summary

`GET /api/v1/destinations/summary?city=Chennai`

1. The route validates `city` and `forecast_days`.
2. The aggregation service asks destination search for up to 10 matches.
3. Destination search checks the geocoding cache. On a miss it calls Open-Meteo, then stores the result.
4. Matches are saved in `destinations` and sorted by population, largest first.
5. Weather and country services check cache, then call their providers if needed.
6. Search history records the lookup.
7. The route returns one TravelConnect JSON object.

If weather or country lookup fails after the city was found, the summary still returns HTTP 200. The failed section is omitted, and `providers` reports `unavailable`.

## Database design

![TravelConnect ER diagram](docs/er-diagram.svg)

| Table | Purpose |
| --- | --- |
| `destinations` | Stable place resolved from Open-Meteo. Unique on `provider_location_id`. |
| `saved_destinations` | Local bookmarks. Unique on `destination_id`. `ON DELETE RESTRICT`. |
| `search_history` | One row per search or summary. `selected_destination_id` uses `ON DELETE SET NULL`. |
| `external_cache` | Normalized provider JSON with `expires_at`. |

There is no user table. This version has no accounts, so saved destinations belong to the local application.

Indexes:

- unique `destinations.provider_location_id`
- unique `saved_destinations.destination_id`
- unique `external_cache.cache_key`
- `search_history.normalized_query`
- `search_history.created_at`
- `external_cache.expires_at`

## Folder structure

```text
app/
  __init__.py              application factory
  config.py                environment settings
  extensions.py            SQLAlchemy and Migrate
  models/                  destinations, saved places, history, cache
  routes/                  HTTP endpoints only
  services/                business rules
  integrations/            Open-Meteo and countries.dev clients
  schemas/                 Pydantic request and response models
  utils/                   logging and JSON error handlers
migrations/                Alembic revisions
tests/unit/                service, provider, cache, and retry tests
tests/integration/         HTTP tests with mocked or real app wiring
docs/architecture.svg      system diagram
docs/er-diagram.svg        database diagram
.env.example               environment template
requirements.txt           pinned dependencies
run.py                     local entry point
```

## Setup

### 1. Create a virtual environment

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Create the PostgreSQL database

```sql
CREATE DATABASE travelconnect;
```

### 3. Configure environment variables

```powershell
copy .env.example .env
```

Edit `.env` and set `DATABASE_URL` to your local PostgreSQL user and password.

| Variable | Purpose | Default |
| --- | --- | --- |
| `FLASK_ENV` | `development`, `testing`, or `production` | `development` |
| `SECRET_KEY` | Flask secret | development placeholder |
| `DATABASE_URL` | PostgreSQL URL | local example in `.env.example` |
| `LOG_LEVEL` | Application log level | `INFO` |
| `GEOCODING_BASE_URL` | Open-Meteo geocoding host | `https://geocoding-api.open-meteo.com` |
| `WEATHER_BASE_URL` | Open-Meteo forecast host | `https://api.open-meteo.com` |
| `COUNTRY_BASE_URL` | countries.dev host | `https://countries.dev` |
| `HTTP_CONNECT_TIMEOUT_SECONDS` | Connect timeout | `3` |
| `HTTP_READ_TIMEOUT_SECONDS` | Read timeout | `8` |
| `HTTP_MAX_RETRIES` | Extra attempts after the first call | `2` |
| `HTTP_RETRY_BACKOFF_SECONDS` | First retry wait | `0.3` |
| `CACHE_TTL_GEOCODING_SECONDS` | Geocoding cache lifetime | `86400` |
| `CACHE_TTL_WEATHER_SECONDS` | Weather cache lifetime | `1800` |
| `CACHE_TTL_COUNTRY_SECONDS` | Country cache lifetime | `604800` |

Never commit `.env`.

### 4. Apply migrations

```powershell
$env:FLASK_APP = "run.py"
flask db upgrade
```

### 5. Run the application

```powershell
python run.py
```

If an older process is still bound to port 5000, stop it first and start `python run.py` again so the running server matches this code.

Then open:

- API: http://127.0.0.1:5000
- Health: http://127.0.0.1:5000/health
- Swagger: http://127.0.0.1:5000/docs

## REST API

All resource routes live under `/api/v1`. Successful list responses use `{ "items": [...], "count": n }`.

| Method | Path | Success | Common errors |
| --- | --- | --- | --- |
| `GET` | `/health` | 200 | 503 if the database is down |
| `GET` | `/api/v1/destinations/search?city=Chennai` | 200 | 404 unknown city, 422 invalid query, 503 geocoding down |
| `GET` | `/api/v1/destinations/summary?city=Chennai` | 200 | 404, 422, 503 |
| `GET` | `/api/v1/destinations/summary?destination_id=1` | 200 | 404 unknown stored id, 422 if both or neither lookup keys are sent |
| `GET` | `/api/v1/destinations/{id}` | 200 stored place only | 404 |
| `POST` | `/api/v1/saved-destinations` | 201 | 404 unknown destination, 409 already saved, 422 invalid body |
| `GET` | `/api/v1/saved-destinations` | 200 | |
| `DELETE` | `/api/v1/saved-destinations/{id}` | 204 | 404 |
| `GET` | `/api/v1/search-history?limit=20` | 200 newest first | 422 invalid limit |

Query limits:

- `city`: 2 to 100 characters
- search `count`: 1 to 10, default 5
- `forecast_days`: 1 to 7, default 3
- history `limit`: 1 to 100, default 20

Summary accepts exactly one of `city` or `destination_id`.

The examples below were captured from a local TravelConnect process on 22 December 2026. Weather values change over time. Destination ids depend on your database.

### Health

```powershell
curl.exe http://127.0.0.1:5000/health
```

```json
{
  "checks": {
    "database": {
      "status": "ok"
    }
  },
  "service": "travelconnect",
  "status": "ok",
  "timestamp": "2026-12-22T12:45:32.047775+00:00"
}
```

### Search destinations

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/destinations/search?city=Chennai&count=2"
```

```json
{
  "count": 2,
  "items": [
    {
      "admin1": "Tamil Nadu",
      "country_code": "IN",
      "country_name": "India",
      "elevation_m": 14.0,
      "id": 1,
      "latitude": 13.08784,
      "longitude": 80.27847,
      "name": "Chennai",
      "population": 4681087,
      "provider_location_id": 1264527,
      "source": "Open-Meteo Geocoding",
      "timezone": "Asia/Kolkata"
    },
    {
      "admin1": "Karnataka",
      "country_code": "IN",
      "country_name": "India",
      "elevation_m": 899.0,
      "id": 2,
      "latitude": 12.46944,
      "longitude": 76.10655,
      "name": "Chennaikan Koppal",
      "provider_location_id": 10896363,
      "source": "Open-Meteo Geocoding",
      "timezone": "Asia/Kolkata"
    }
  ],
  "query": "Chennai"
}
```

### Destination summary

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/destinations/summary?city=Chennai&forecast_days=2"
```

```json
{
  "country": {
    "capital": "New Delhi",
    "country_code": "IN",
    "currencies": [
      {
        "code": "INR",
        "name": "Indian rupee",
        "symbol": "₹"
      }
    ],
    "languages": ["Hindi", "English"],
    "name": "India",
    "region": "Asia",
    "source": "countries.dev"
  },
  "destination": {
    "admin1": "Tamil Nadu",
    "country_code": "IN",
    "country_name": "India",
    "elevation_m": 14.0,
    "id": 1,
    "latitude": 13.08784,
    "longitude": 80.27847,
    "name": "Chennai",
    "population": 4681087,
    "provider_location_id": 1264527,
    "source": "Open-Meteo Geocoding",
    "timezone": "Asia/Kolkata"
  },
  "providers": {
    "country": { "status": "ok" },
    "geocoding": { "status": "ok" },
    "weather": { "status": "ok" }
  },
  "query": "Chennai",
  "weather": {
    "current": {
      "relative_humidity_percent": 63,
      "temperature_c": 26.6,
      "time": "2026-12-22T18:15",
      "weather_code": 1,
      "weather_description": "Mainly clear",
      "wind_speed_kmh": 12.2
    },
    "forecast": [
      {
        "date": "2026-12-22",
        "precipitation_sum_mm": 0.0,
        "temperature_max_c": 29.1,
        "temperature_min_c": 24.3,
        "weather_code": 3,
        "weather_description": "Overcast"
      },
      {
        "date": "2026-12-23",
        "precipitation_sum_mm": 0.0,
        "temperature_max_c": 28.9,
        "temperature_min_c": 24.7,
        "weather_code": 3,
        "weather_description": "Overcast"
      }
    ],
    "source": "Open-Meteo",
    "timezone": "Asia/Kolkata"
  }
}
```

A stored destination can be summarized without searching by city again:

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/destinations/summary?destination_id=1&forecast_days=1"
```

Captured live:

```json
{
  "country": {
    "capital": "New Delhi",
    "country_code": "IN",
    "currencies": [
      {
        "code": "INR",
        "name": "Indian rupee",
        "symbol": "₹"
      }
    ],
    "languages": ["Hindi", "English"],
    "name": "India",
    "region": "Asia",
    "source": "countries.dev"
  },
  "destination": {
    "admin1": "Tamil Nadu",
    "country_code": "IN",
    "country_name": "India",
    "elevation_m": 14.0,
    "id": 1,
    "latitude": 13.08784,
    "longitude": 80.27847,
    "name": "Chennai",
    "population": 4681087,
    "provider_location_id": 1264527,
    "source": "Open-Meteo Geocoding",
    "timezone": "Asia/Kolkata"
  },
  "providers": {
    "country": { "status": "ok" },
    "geocoding": { "status": "ok" },
    "weather": { "status": "ok" }
  },
  "query": "Chennai",
  "weather": {
    "current": {
      "relative_humidity_percent": 63,
      "temperature_c": 26.6,
      "time": "2026-12-22T18:15",
      "weather_code": 1,
      "weather_description": "Mainly clear",
      "wind_speed_kmh": 12.2
    },
    "forecast": [
      {
        "date": "2026-12-22",
        "precipitation_sum_mm": 0.0,
        "temperature_max_c": 29.1,
        "temperature_min_c": 24.3,
        "weather_code": 3,
        "weather_description": "Overcast"
      }
    ],
    "source": "Open-Meteo",
    "timezone": "Asia/Kolkata"
  }
}
```

### Get a stored destination

This endpoint reads PostgreSQL only. It does not call weather or country providers.

```powershell
curl.exe http://127.0.0.1:5000/api/v1/destinations/1
```

```json
{
  "admin1": "Tamil Nadu",
  "country_code": "IN",
  "country_name": "India",
  "elevation_m": 14.0,
  "id": 1,
  "latitude": 13.08784,
  "longitude": 80.27847,
  "name": "Chennai",
  "population": 4681087,
  "provider_location_id": 1264527,
  "source": "Open-Meteo Geocoding",
  "timezone": "Asia/Kolkata"
}
```

### Save a destination

Search first, then save the returned TravelConnect `id`.

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/saved-destinations -H "Content-Type: application/json" -d "{\"destination_id\": 1, \"note\": \"Weekend plan\"}"
```

HTTP 201, with `Location: /api/v1/saved-destinations/2`:

```json
{
  "created_at": "2026-12-22T18:15:32.158130+05:30",
  "destination": {
    "admin1": "Tamil Nadu",
    "country_code": "IN",
    "country_name": "India",
    "elevation_m": 14.0,
    "id": 1,
    "latitude": 13.08784,
    "longitude": 80.27847,
    "name": "Chennai",
    "population": 4681087,
    "provider_location_id": 1264527,
    "source": "Open-Meteo Geocoding",
    "timezone": "Asia/Kolkata"
  },
  "destination_id": 1,
  "id": 2,
  "note": "Weekend plan"
}
```

```powershell
curl.exe http://127.0.0.1:5000/api/v1/saved-destinations
```

```json
{
  "count": 1,
  "items": [
    {
      "created_at": "2026-12-22T18:15:32.158130+05:30",
      "destination": {
        "admin1": "Tamil Nadu",
        "country_code": "IN",
        "country_name": "India",
        "elevation_m": 14.0,
        "id": 1,
        "latitude": 13.08784,
        "longitude": 80.27847,
        "name": "Chennai",
        "population": 4681087,
        "provider_location_id": 1264527,
        "source": "Open-Meteo Geocoding",
        "timezone": "Asia/Kolkata"
      },
      "destination_id": 1,
      "id": 2,
      "note": "Weekend plan"
    }
  ]
}
```

```powershell
curl.exe -X DELETE http://127.0.0.1:5000/api/v1/saved-destinations/2
```

Delete returns HTTP 204 with an empty body.

### Search history

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/search-history?limit=3"
```

```json
{
  "count": 3,
  "items": [
    {
      "created_at": "2026-12-22T18:15:32.196409+05:30",
      "id": 9,
      "matched_count": 1,
      "query_text": "Chennai",
      "selected_destination_id": 1,
      "status": "success"
    },
    {
      "created_at": "2026-12-22T18:15:32.122714+05:30",
      "id": 8,
      "matched_count": 1,
      "query_text": "Chennai",
      "selected_destination_id": 1,
      "status": "success"
    },
    {
      "created_at": "2026-12-22T18:15:32.081023+05:30",
      "id": 7,
      "matched_count": 2,
      "query_text": "Chennai",
      "selected_destination_id": 1,
      "status": "success"
    }
  ]
}
```

History `status` values are `success`, `not_found`, and `provider_error`.

## Error responses

Unknown city, captured live:

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/destinations/search?city=NotARealCityXYZ"
```

```json
{
  "error": {
    "code": "destination_not_found",
    "message": "No destination found for 'NotARealCityXYZ'.",
    "status": 404
  }
}
```

Invalid city, captured live:

```powershell
curl.exe "http://127.0.0.1:5000/api/v1/destinations/search?city=A"
```

```json
{
  "error": {
    "code": "validation_error",
    "details": [
      {
        "loc": ["city"],
        "msg": "String should have at least 2 characters",
        "type": "string_too_short"
      }
    ],
    "message": "Request validation failed.",
    "status": 422
  }
}
```

Missing stored destination, captured live:

```powershell
curl.exe http://127.0.0.1:5000/api/v1/destinations/999999
```

```json
{
  "error": {
    "code": "destination_not_found",
    "message": "Destination 999999 was not found.",
    "status": 404
  }
}
```

Duplicate save, captured live:

```powershell
curl.exe -X POST http://127.0.0.1:5000/api/v1/saved-destinations -H "Content-Type: application/json" -d "{\"destination_id\": 1, \"note\": \"Weekend plan\"}"
```

```json
{
  "error": {
    "code": "saved_destination_conflict",
    "message": "Destination 1 is already saved.",
    "status": 409
  }
}
```

Geocoding unavailable, from the implemented error type:

```json
{
  "error": {
    "code": "geocoding_unavailable",
    "message": "Destination lookup is temporarily unavailable.",
    "status": 503
  }
}
```

Partial summary, illustrative example of the implemented schema when weather lookup fails after the city was found:

```json
{
  "query": "Chennai",
  "destination": {
    "id": 1,
    "name": "Chennai",
    "country_code": "IN"
  },
  "country": {
    "name": "India",
    "capital": "New Delhi"
  },
  "providers": {
    "geocoding": { "status": "ok" },
    "weather": { "status": "unavailable" },
    "country": { "status": "ok" }
  }
}
```

The weather object is omitted when that provider is unavailable.

## External providers

Provider base URLs come from environment variables. No API key is required for the providers used here.

### Open-Meteo Geocoding

- Docs: https://open-meteo.com/en/docs/geocoding-api
- Call: `GET {GEOCODING_BASE_URL}/v1/search?name=Chennai&count=5&language=en&format=json`
- Unknown names return HTTP 200 with no `results` array. TravelConnect treats that as not found.
- Free non-commercial use is limited by Open-Meteo. Data is CC BY 4.0.

### Open-Meteo Forecast

- Docs: https://open-meteo.com/en/docs
- Call: `GET {WEATHER_BASE_URL}/v1/forecast` with `latitude`, `longitude`, `current`, `daily`, `forecast_days`, and `timezone=auto`
- `weather_code` is a WMO code. TravelConnect keeps the number and adds a label such as `Mainly clear`.

### Country data

REST Countries `v3.1` now returns a deprecation error, and REST Countries `v5` requires an API key. TravelConnect uses countries.dev instead.

- Docs: https://countries.dev/docs
- Call: `GET {COUNTRY_BASE_URL}/alpha/IN`
- A 404 means the country code was not found and is not retried.

## Timeouts, retries, and caching

Timeouts:

- connect: 3 seconds
- read: 8 seconds

Retries:

- retry timeouts, connection errors, and HTTP 429, 502, 503, 504
- do not retry 400, 401, 403, 404, or 500
- at most 2 retries
- waits: 0.3 seconds, then 0.6 seconds

Caching uses PostgreSQL table `external_cache`:

| Data | Cache key example | Lifetime |
| --- | --- | --- |
| Geocoding | `geocode:chennai:5` | 24 hours |
| Weather | `weather:13.09:80.28:3` | 30 minutes |
| Country | `country:IN` | 7 days |

Weather coordinates in the cache key are rounded to two decimal places. A repeated Chennai search can skip Open-Meteo Geocoding while the cache row is still valid. Expired rows are ignored and replaced on the next successful lookup.

Logs include provider, operation, status, attempt, and duration. Response bodies are not written to logs.

## Sample Postman requests

Use the local base URL `http://127.0.0.1:5000`. Swagger at `/docs` lists the same routes.

| Request | Postman setup |
| --- | --- |
| Health | GET `/health` |
| Search | GET `/api/v1/destinations/search?city=Chennai&count=2` |
| Summary by city | GET `/api/v1/destinations/summary?city=Chennai&forecast_days=2` |
| Summary by id | GET `/api/v1/destinations/summary?destination_id=1&forecast_days=1` |
| Stored destination | GET `/api/v1/destinations/1` |
| Save destination | POST `/api/v1/saved-destinations` with JSON body `{ "destination_id": 1, "note": "Weekend plan" }` |
| List saved | GET `/api/v1/saved-destinations` |
| Delete saved | DELETE `/api/v1/saved-destinations/2` |
| Search history | GET `/api/v1/search-history?limit=3` |

For POST, set header `Content-Type` to `application/json`. Save a destination only after search or summary has created that TravelConnect id.

## Tests

```powershell
pytest -v
```

The suite uses an in-memory SQLite database and mocked provider calls. It covers:

- health checks
- provider normalization
- retry and cache behaviour
- destination persistence and upserts
- saved destinations and search history
- invalid requests
- provider failures and partial summaries

Current result on this project: `65 passed`.

## Limitations and future improvements

Current limitations:

- No user accounts or authentication. Saved destinations are global to the local app.
- Search is city-name based. There is no map or nearby-place search.
- Summary by city uses the most populous match when several places share a name.
- Open-Meteo free access is for non-commercial use.
- countries.dev is a third-party public API and can change or disappear.
- Cache cleanup of expired rows is lazy. Expired rows are ignored, then overwritten later.
- The Flask development server is for local use only.

Possible next improvements:

- Add user accounts and per-user saved destinations.
- Let clients choose among ambiguous matches instead of always taking the largest population.
- Add pagination to history and saved-destination lists.
- Delete expired cache rows on a schedule.
- Add a production WSGI server and container packaging if deployment becomes a goal.
- Add more providers, such as air quality, without changing the public summary shape more than necessary.

## Attribution

- Location and weather data: [Open-Meteo](https://open-meteo.com/) under CC BY 4.0
- Country data: [countries.dev](https://countries.dev/), with geographic data from GeoNames under CC BY 4.0
