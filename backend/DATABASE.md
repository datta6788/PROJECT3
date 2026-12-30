# Phase 8 — PostgreSQL development guide

## Architecture and theory

Compose runs three services: frontend (5173), backend (8000) and db (internal 5432). The backend communicates with db using SQLAlchemy and the Psycopg 3 driver. The database is not published on a host port, so the existing Windows PostgreSQL installation is unaffected.

SQLAlchemy maps Python objects to relational tables, binds values as query parameters and manages database sessions/transactions. Psycopg carries SQL commands between the Python process and PostgreSQL. Alembic tracks ordered schema migrations in the alembic_version table. The database named volume wyj_pgdata persists independently of the db container.

| Table | Key / purpose |
| --- | --- |
| profiles | Integer PK fixed to 1; local single-applicant workspace. |
| settings | profile_id PK/FK to profiles; one preferences row. |
| jobs | String PK; job metadata, UTC collection timestamp, JSONB skills list. |
| applications | String PK plus profile_id/job_id FKs; unique profile/job pair; status and timestamps. |
| application_approvals | application_id PK/FK; one exact approved review token and historical JSONB snapshot. |
| employer_responses | String PK plus application_id FK; many historical fictional replies per application. |

Foreign keys prevent orphaned records, a unique constraint prevents duplicate job applications within the profile, and check constraints guard application state/timestamp combinations, settings limits and approved demo mode. Indexes support timestamp/status and related application lookups; the current MVP query service still filters bounded demo data in Python. Query pushdown and multi-user auth/tenant isolation are future improvements. The repository uses one transaction per service workflow and a PostgreSQL transaction-scoped advisory lock to serialize the single-workspace check-and-write operations across connections. This is deliberately conservative for a single-user demo, not a scalable SaaS design. UTC timestamps are stored as timezone-aware PostgreSQL timestamps.

## Setup and verification (Windows PowerShell or CMD)

Open Docker Desktop. From the root:

```powershell
cd D:\PRJ3\PROJECT3
docker compose config --quiet
docker compose build backend
docker compose up -d --wait
docker compose ps
docker compose logs backend
docker compose run --rm -e WYJ_RUN_POSTGRES_TESTS=1 backend python -m pytest -q
```

The local .env is ignored by Git. It should have WYJ_DB_PASSWORD set to a random password. A new one was generated for the owner's workspace if absent. If cloning elsewhere, copy .env.example and replace the placeholder with a strong random value before the first startup. Do not share the value or run docker compose config without --quiet when sharing output (expanded config includes credentials). PostgreSQL initializes its database role/password only for an empty volume. Editing .env after initialization does not rotate the role password; do not regenerate the file blindly.

The backend container uses WYJ_STORAGE=postgresql and automatically applies Alembic migrations before running Uvicorn. Seed data is inserted transactionally only when the profile does not exist. An existing workspace is preserved, including original fixture dates. The native Uvicorn command defaults to temporary memory mode.

Health URL: http://127.0.0.1:8000/api/v1/health

Expected:
```json
{"status":"healthy","mode":"demo","storage":"postgresql"}
```

A failed connection or uninitialized workspace yields 503 rather than silently falling back to memory.

### Inspect the table structure

```powershell
docker compose exec db psql -U wyj -d wyj -c "\dt"
docker compose exec db psql -U wyj -d wyj -c "SELECT version_num FROM alembic_version;"
```

Expect six business tables plus alembic_version; revision 0001_initial.

### Confirm persistence yourself

Use Swagger UI at http://127.0.0.1:8000/docs or use a PowerShell terminal. Use fictional data only, and save the current value to restore it after the check:

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
$original = Invoke-RestMethod "$api/profile"
$marker = 'Demo persistence check ' + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')
Invoke-RestMethod "$api/profile" -Method Patch -ContentType 'application/json' -Body (@{ name = $marker } | ConvertTo-Json)
docker compose down
docker compose up -d --wait
Invoke-RestMethod "$api/profile"
```

Confirm the persisted name matches $marker, then restore it:

```powershell
Invoke-RestMethod "$api/profile" -Method Patch -ContentType 'application/json' -Body (@{ name = $original.name } | ConvertTo-Json)
```

Ordinary down removes containers but not the named volume. Do NOT use down -v, volume rm or volume prune on this workspace; they can delete data. Backup before changes to database versions or destructive migrations. The volume is persistence, not a backup.

## Migrations

Initial migration: backend/migrations/versions/0001_initial.py. It contains explicit DDL, independent of future ORM model changes. The application uses Alembic upgrade head on startup. For future changes, modify models and generate a revision inside a rebuilt development image, review the generated script, and create the corresponding source-controlled revision locally before deploying; container-only changes are not saved to the repository. Never use downgrade against the real initial schema without a backup; it drops those tables.

## Testing

- pytest -q in backend/: 38 existing memory/API cases plus 9 relational repository cases using temporary SQLite files and 9 PostgreSQL variants skipped by default.
- With WYJ_RUN_POSTGRES_TESTS=1, the PostgreSQL variants run against isolated, randomly named test schemas within the local database, apply actual Alembic migrations, check model/schema drift, and remove only the generated schemas. They exercise persistence, constraints, rollback and concurrency across separate connections. Expected total: 56 passed. The owner reported running the prescribed Docker commands successfully on 27 December 2026; the exact test output was not supplied. Explicit container recreation persistence verification is still pending.
- Offline SQLite tests validate the adapter's portable logic, not PostgreSQL itself. PostgreSQL compilation and Compose config were checked; driver and Alembic are not installed natively, and Docker engine access was denied to the assistant.
- Scope: local single-user demo. No authentication, real submissions, mail access, collection or scheduling. No import of browser-local demo state. PostgreSQL persists backend and connected frontend records through the API; legacy browser demo data is ignored. No credentials or sensitive applicant documents should be entered into this unauthenticated demo.
