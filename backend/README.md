# WrapYourJob — Phase 7 backend

The FastAPI service is a local, single-user demo of the REST API. It uses fictional data, has no authentication, and never contacts any employer, collects live jobs, reads a mailbox or runs a scheduler. Do not expose this demo to the internet or enter sensitive information.

## Architecture

```text
HTTP request
  -> api/v1       (routes and response codes)
  -> schemas      (Pydantic data models and input validation)
  -> services     (filters, counts, profile/settings and application rules)
  -> repositories (PostgreSQL in Compose; memory adapter for native demo/testing)
  -> JSON response
```

`app/main.py` assembles the FastAPI app and dependency injection. `core/` holds settings, clock and business errors. `repositories/seed.py` creates ten fictional jobs, six applications (three historical mock submissions) and two fictional replies. Memory mode seeds on each process start; PostgreSQL mode seeds only on initial workspace creation and keeps mutations across restarts. The connected frontend now reads and writes these endpoints through the same-origin Vite development proxy. PostgreSQL is authoritative in Compose; only the theme preference remains local.

## Dependencies

| Package | Purpose |
| --- | --- |
| FastAPI | Define REST routes and generate OpenAPI/Swagger documentation. |
| Uvicorn | ASGI web server that serves the FastAPI application. |
| Pydantic | Validate typed request bodies and shape JSON responses. |
| pydantic-settings | Validate environment configuration, such as timezone and CORS. |
| tzdata | Supply IANA timezone data, including on Windows. |
| pytest | Run automated checks. |
| HTTPX | Send HTTP requests to the ASGI application in tests without a listening server. |
| SQLAlchemy | Object-relational mapping, sessions and transactions. |
| Psycopg 3 | PostgreSQL driver used by SQLAlchemy. |
| Alembic | Versioned database schema migrations. |

Python 3.13 is used; requirements.txt pins direct runtime package versions, requirements-dev.txt adds test dependencies. These are direct pins, not a complete transitive lockfile.

## Native Windows run (optional, without Docker)

From the backend directory in PowerShell:

```powershell
cd D:\PRJ3\PROJECT3\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Use Ctrl+C to stop the server. This native command defaults to memory storage unless WYJ_STORAGE is explicitly set to postgresql; keep one worker while using memory storage. When using an isolated virtual environment, explicit executable paths avoid changing PowerShell execution policy.

## Docker run (from the project root)

Start Docker Desktop and wait for its engine. Ensure the root ignored .env contains WYJ_DB_PASSWORD (see DATABASE.md). Stop any native backend or frontend using ports 8000 or 5173 before starting the containers.

```powershell
cd D:\PRJ3\PROJECT3
docker compose config --quiet
docker compose build backend
docker compose up -d --wait
docker compose run --rm -e WYJ_RUN_POSTGRES_TESTS=1 backend python -m pytest -q
docker compose ps
docker compose logs backend
```

- Frontend: http://127.0.0.1:5173
- Backend Swagger UI: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/v1/health
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

The development image contains a snapshot of the source and the test dependencies. From the project root, rebuild after changes with `docker compose up -d --build backend`. Both ports are bound to host loopback. Compose sets the timezone and checks backend health. Use `docker compose down` when finished. This removes containers but retains images and the database volume; do not use -v to stop normally.

Native API checks run without an exposed network socket. The Docker engine must be operational to verify the Linux container. Swagger's UI assets may require internet access; the OpenAPI JSON itself is served directly by the API.

## Endpoint reference

All routes below are prefixed with `/api/v1`. JSON field names use camelCase to align with the frontend. Date filters use YYYY-MM-DD in the configured timezone (Asia/Kolkata by default); stored timestamps use UTC. Lists return `items, total, limit, offset`. Pagination defaults to 100, max 200 per request. Search is case-insensitive; whitespace is normalized.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Verify API is healthy and report the active storage adapter. |
| GET | /dashboard | Daily counts; optional day. |
| GET | /jobs | List/filter using search, day, jobType, workMode, limit, offset. |
| GET | /jobs/{job_id} | Get one job. |
| GET | /applications | List/filter using search, status, limit, offset; overall summary included. |
| POST | /applications | Prepare a new demo review using jobId. Prevent duplicate applications. |
| GET | /applications/{application_id} | Review detail, profile, job, reviewToken when ready, approval record when approved. |
| PATCH | /applications/{application_id}/answer | Resolve a pending question using answer. |
| POST | /applications/{application_id}/approve | Explicitly approve the exact review using confirmed and reviewToken. |
| GET | /responses | List emails/awaiting applications with search, status (all/received/awaiting), limit, offset; overall summary included. |
| GET | /responses/{response_id} | Get single fictional email. |
| PATCH | /responses/{response_id}/read | Set read to true or false. |
| GET | /profile | Return the current demo profile. |
| PATCH | /profile | Update supplied fields only; omitted fields are preserved. |
| GET | /settings | Return demo preferences. |
| PATCH | /settings | Update supplied preferences; validates the complete merged settings. |
| GET | /engines | Both engine states are not_connected. |
| POST | /engines/{engine}/{action} | collection/application and start/stop; returns 501 until real engines exist. |

Expected statuses: 200 success, 201 new demo application, 404 unknown resource, 409 duplicate/invalid state/stale review, 422 invalid input, 501 not implemented. Profile/settings PATCH rejects explicit null; use an empty string to clear a field that permits it. Time values are 24-hour HH:MM. ResumeName is metadata, not an uploaded document. Settings store preferences only.

### Try the API yourself in PowerShell

While the backend runs, open a separate terminal:

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$api/health"
Invoke-RestMethod "$api/dashboard"
Invoke-RestMethod "$api/jobs?workMode=Remote"
Invoke-RestMethod "$api/applications?status=pending"
Invoke-RestMethod "$api/profile" -Method Patch -ContentType 'application/json' -Body '{"name":"Demo Applicant"}'
```

Expected health response:

```json
{"status":"healthy","mode":"demo","storage":"postgresql"}
```

On the initial seed date, the fresh dashboard has 7 demo jobs, 1 historically applied mock application, 3 pending/review applications and 1 new response. PostgreSQL preserves these dates rather than refreshing them on restart, so later dates may show zero.

### Approval lifecycle

```text
pending -> answer missing question -> ready -> explicit review approval -> approved
                                                                          |
                                                        no employer submission in Phase 7
```

POST a jobId to prepare a demo application; it has no live form analysis. Existing pending fixture app-2 demonstrates a missing question. Review the returned content before explicitly approving. For example, on a fresh demo:

```powershell
$review = Invoke-RestMethod "$api/applications/app-2/answer" -Method Patch -ContentType 'application/json' -Body '{"answer":"Demo answer"}'
$review | ConvertTo-Json -Depth 12
# Only run the next two lines if you have reviewed the content and wish to approve the demo.
$body = @{ confirmed = $true; reviewToken = $review.reviewToken } | ConvertTo-Json
Invoke-RestMethod "$api/applications/app-2/approve" -Method Post -ContentType 'application/json' -Body $body
```

The review token is a SHA-256 content version, not an authentication credential. Changing profile data before approval invalidates the earlier token. Approval captures the exact job/profile/question/answer snapshot in the active repository. Approved is distinct from applied: approvedAt is populated, appliedAt stays null, and the applied count does not increase. Applied fixtures are fictional historical examples; the API offers no submission endpoint.

## Local-only configuration and limitations

- Default allowed browser origins: http://127.0.0.1:5173 and http://localhost:5173. Trusted host names: localhost, 127.0.0.1 and backend.
- Settings can be overridden via WYJ_TIMEZONE, WYJ_ALLOWED_ORIGINS and WYJ_ALLOWED_HOSTS (JSON arrays for list values). CORS and trusted-host checking are not authentication; this is not a public-ready API.
- PostgreSQL and migrations are implemented; no real job source, ATS form handler, actual submission, scheduler, login, production secrets management or email integration.
- The connected frontend handles approved separately from applied and supports nullable JSON fields. See DATABASE.md for schema and PostgreSQL verification. See the root README for frontend integration and proxy checks.
