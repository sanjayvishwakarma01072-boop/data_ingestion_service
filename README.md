# Data Ingestion Service

An asynchronous FastAPI service for accepting tenant-scoped events, storing them in PostgreSQL, listing them with filters, and reporting ingestion-time counts.

## Features

- Create one event or ingest a batch of up to 5,000 events.
- Idempotent inserts: duplicate `event_id` values are ignored.
- List events by tenant, with optional source, type, and time-range filters.
- Query minute- and hour-level counts grouped by database insertion time.
- Health and database-readiness endpoints.

## Requirements

- Python 3.10+
- PostgreSQL

## Setup and run

From the `data_ingestion_service` directory, create and activate a virtual environment, then install dependencies:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Set `DATABASE_URL` in a local `.env` file. Use the async PostgreSQL driver:

```dotenv
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@localhost:5432/data_ingestion
```

Keep credentials out of source control. Start the API from this directory:

```powershell
uvicorn app.main:app --reload
```

The application creates mapped tables on startup. This is convenient for development; use managed schema migrations for production deployments. Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Service welcome message |
| `GET` | `/health` | Process health |
| `GET` | `/ready` | Database connectivity; returns 503 when unavailable |
| `POST` | `/events` | Create one event; 201 when inserted, 200 for a duplicate |
| `POST` | `/events/bulk` | Insert a batch; duplicate IDs are skipped |
| `GET` | `/events` | List events; `tenant_id` is required |
| `GET` | `/metrics` | Minute/hour counts by `created_at` |

### Create an event

```http
POST /events
Content-Type: application/json
```

```json
{
  "event_id": "evt-001",
  "tenant_id": "tenant-a",
  "source": "web",
  "event_type": "page_view",
  "timestamp": "2026-12-03T10:15:00Z",
  "payload": {
    "path": "/home"
  }
}
```

`timestamp` must include a timezone. The API normalizes it to UTC. `payload` is optional and defaults to an empty object.

### Bulk ingestion

The request body wraps the list in an `events` property:

```json
{
  "events": [
    {
      "event_id": "evt-002",
      "tenant_id": "tenant-a",
      "source": "web",
      "event_type": "click",
      "timestamp": "2026-12-03T10:16:00Z",
      "payload": {}
    }
  ]
}
```

The endpoint accepts 1–5,000 events per request and returns `total_events`, `created_count`, and `duplicate_count`. Inserts are executed in database batches of 500.

### List events

`GET /events?tenant_id=tenant-a&source=web&event_type=click&from=2026-12-01T00:00:00Z&to=2026-12-04T00:00:00Z&limit=100&offset=0`

Only `tenant_id` is required. The response includes `total`, pagination values, and an `events` array. The default page size is 100; the maximum is 500.

## Tests

Run the API tests with:

```powershell
pytest -q tests
```

The integration tests need a reachable PostgreSQL database configured by `DATABASE_URL`.

## Bulk-ingestion benchmark

Start the service and database, then run this from the project directory:

```powershell
python scripts\benchmark_bulk_ingestion.py --requests 20 --concurrency 2 --batch-size 50
```

This sends 20 requests with 50 uniquely identified events each (1,000 attempted events total). The script reports request latency percentiles, successful created-event throughput, and any failed requests. Benchmark writes are persisted in the configured database. Use a disposable database when comparing runs.

For a reproducible report, record the command, commit, machine/CPU, Python version, database version/location, and the script's JSON output. Results depend on the environment; no throughput number is claimed until the benchmark is run against the target deployment.

## Project layout

```text
app/
  core/          Settings
  database/      SQLAlchemy base, engine, and session dependency
  models/        Event and aggregate table definitions
  routes/        Event endpoints
  schemas/       Request/response validation
  services/      Async database operations
  main.py        FastAPI app, health/readiness, and metrics endpoints
scripts/         Reproducible performance benchmark
tests/           API integration tests
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for request/data flows and current operational constraints.
