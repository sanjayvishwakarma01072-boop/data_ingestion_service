## Overview

The service is a single FastAPI application backed by PostgreSQL. HTTP handlers validate requests with Pydantic schemas, inject an asynchronous SQLAlchemy session, and delegate database work to service functions.

```text
Client
  |
  v
FastAPI routes (app/main.py, app/routes/event_routes.py)
  | request validation (app/schemas/)
  v
Async service functions (app/services/event_service.py)
  | AsyncSession / asyncpg
  v
PostgreSQL
  |- events
  `- aggregates
```

## Request flows

### Single event

1. `POST /events` validates the event, including a timezone-aware timestamp.
2. The service issues a PostgreSQL `INSERT ... ON CONFLICT DO NOTHING`, keyed by `event_id`.
3. It commits the transaction and returns 201 for a new event or 200 when that ID already exists.

### Bulk events

1. `POST /events/bulk` validates an `events` array of 1–5,000 event objects.
2. The service splits the input into groups of 500 and inserts each group with duplicate protection.
3. All groups are committed in one transaction. On a database exception, the transaction is rolled back and the exception propagates.

### Event listing

`GET /events` requires a `tenant_id`; optional source, event type, and inclusive time bounds narrow the query. Results are ordered by event timestamp and event ID, then paginated. Timestamps are checked for timezone information and normalized to UTC.

### Metrics and readiness

`GET /metrics` uses async SQL queries to group `events.created_at` by minute and hour. These are counts by ingestion time, not by the event's supplied `timestamp`.

`GET /ready` executes `SELECT 1` against PostgreSQL and returns 503 if the database is unavailable. `/health` reports process health without checking database connectivity.

## Data model

- **events**: event ID primary key; tenant, source, type, event timestamp, JSONB payload, and server-generated `created_at`. Indexes support tenant/time and tenant/source/type/time lookups.
- **aggregates**: a separate table definition for tenant bucket counts, with a check constraint for minute/hour bucket sizes. Current request handlers do not write or read this table; `/metrics` calculates counts directly from `events`.

## Configuration and lifecycle

`DATABASE_URL` is read from the environment or `.env` and must use the asyncpg SQLAlchemy URL form, for example `postgresql+asyncpg://...`. The engine and async session factory are shared by request dependencies. Application startup currently calls `Base.metadata.create_all`; use explicit, reviewed migrations rather than this startup behavior for production schema changes.

## Performance benchmark

[`scripts/benchmark_bulk_ingestion.py`](./scripts/benchmark_bulk_ingestion.py) exercises `POST /events/bulk` with unique event IDs. The documented baseline scenario is 20 requests × 50 events at concurrency 2. It reports wall-clock event throughput and p50/p95/max request latency.

Benchmark numbers are deployment-specific and are intentionally not hard-coded here. Record the emitted JSON together with the git revision, runtime/database versions, host resources, and database location when establishing or comparing a baseline. Each run writes events to PostgreSQL, so use a disposable database for repeated tests.

## Current operational constraints

- No authentication or tenant authorization layer is implemented; `tenant_id` is a query/data field, not an access-control boundary.
- There is no background aggregation worker, retention policy, or queue. Bulk requests write synchronously.
- Startup schema creation is suitable for development, not coordinated production migrations.
- The benchmark measures end-to-end bulk API latency, including network and database work; it is not an isolated database microbenchmark.