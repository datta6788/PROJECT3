# PROJECT3 — WrapYourJob (WYJ)

A personal job-discovery and application workspace, designed to grow into a SaaS platform.

## Current milestone: frontend–backend–database integration

The frontend is implemented with React, TypeScript, Vite, Tailwind CSS/PostCSS, Lucide icons, React Router and locally adapted shadcn/ui-style components (Radix, CVA, clsx and tailwind-merge). It displays fictional records retrieved from the FastAPI API. Phase 7 added a separate FastAPI demo backend. Phase 8 adds an SQLAlchemy PostgreSQL repository, schema migrations and a persistent database container. Native memory mode remains available for tests. React now reads and writes server data through a same-origin Vite proxy; only theme preference remains browser-local. Docker uses PostgreSQL; native memory mode is for testing. No live job scraping, submission, mail access, login or scheduled workers are implemented.

### Run locally (Windows PowerShell)

```powershell
cd D:\PRJ3\PROJECT3\frontend
npm install
npm run dev
```

If the dependencies are already present, `npm install` is not required. Open the local URL printed by Vite (normally `http://localhost:5173`). A package-lock.json is now present; use `npm ci` for a clean, reproducible install when npm registry access is available.

### Run with Docker (Phase 6)

Docker Desktop with WSL 2 and Docker Compose is required on Windows. Start Docker Desktop and verify the engine with docker info.

The frontend uses a Node.js 22 Debian-based development image. The Dockerfile installs the exact npm lockfile dependencies, excludes host node_modules and local secrets, and runs as the non-root node user. Compose exposes port 5173 only on the host loopback address. The image contains a snapshot of the source; rebuild after code changes.

The matching Tailwind Linux x64 GNU optional binding (4.3.3) is now explicitly recorded in package.json and package-lock.json; the owner reported successfully starting the frontend container and loading the site. Recheck the binding version if Tailwind is upgraded.

From the project root (first create a local .env as described in the Phase 8 section if missing):

```powershell
cd D:\PRJ3\PROJECT3
docker compose config --quiet
docker compose build frontend
docker compose run --rm frontend npm test
docker compose run --rm frontend npm run build
docker compose up -d frontend
docker compose ps
docker compose logs frontend
```

Open http://127.0.0.1:5173 in your browser and check the application. Stop the regular native Vite server first if it is using that port.

To stop the Compose environment:

```powershell
docker compose down
```

After source changes, rebuild and restart using docker compose up -d --build. For live editing, the existing native npm run dev workflow remains available. The owner reported successful Phase 6 frontend container startup and site loading. The assistant did not independently verify the in-container test/build output or visual appearance. Phase 7 adds a backend service to the same Compose project; see below.

### Phases 7–8: FastAPI and PostgreSQL

The Python backend exposes versioned REST endpoints for the six views, health and simulated engine status. Phase 8 preserves those APIs but adds persistent relational storage in the Compose environment. Approval creates an approved fictional record, not a real job submission.

From the project root, with Docker Desktop running, ensure the ignored .env file contains a strong, local WYJ_DB_PASSWORD (see .env.example, and do not commit .env). On the owner's machine a random password was generated for Phase 8. Do not replace it once the database volume has been initialized.

```powershell
docker compose config --quiet
docker compose build backend
docker compose up -d --wait
docker compose run --rm -e WYJ_RUN_POSTGRES_TESTS=1 backend python -m pytest -q
docker compose ps
```

PostgreSQL uses an official postgres:17-alpine image, a private internal network port 5432 and a named data volume. The backend migrates and seeds the database only once before serving requests. Open http://127.0.0.1:8000/docs or http://127.0.0.1:8000/api/v1/health (expect storage: postgresql when the database is ready). The frontend at http://127.0.0.1:5173 now requests server data via the Vite proxy.

Ordinary docker compose down stops/removes the containers while retaining the named volume. Do not run docker compose down -v unless intentionally deleting all database records after a backup. The native memory mode is still available without Docker. See [backend/README.md](backend/README.md) for commands and API reference and [backend/DATABASE.md](backend/DATABASE.md) for schema, migration, integration tests and persistence verification. The owner reported successful Phase 8 Docker commands; exact live test output and explicit named-volume recreation verification remain unconfirmed. Offline tests and static Compose configuration passed. Frontend integration has since been implemented; see below.

### Frontend–backend integration

The browser sends relative /api/v1 requests to Vite; Vite forwards them to FastAPI at http://backend:8000 inside Compose (native target http://127.0.0.1:8000). FastAPI uses the PostgreSQL repository in Compose. No browser access to the database or public exposure. The frontend only stores the theme in localStorage; previous demo records are ignored, never imported or deleted automatically.

Rebuild both source snapshots from the project root and verify:

```powershell
docker compose up -d --build --wait
docker compose ps
npm --prefix frontend run test:connected
```

Open http://127.0.0.1:5173 and check the Connected · PostgreSQL label. The read-only test checks the actual HTTP path through the frontend proxy and requires the running Compose stack and native Node.js. Use the browser checklist for writes and desktop/mobile interaction. The demo stays local-only and has no login; use fictional data only.

TanStack Query 5.108.11 now manages the server workspace cache, request deduplication, loading/error states, reads and mutations. The existing native Fetch client remains the HTTP transport, including timeouts, cancellation, validation errors and pagination. One shared workspace query (workspace/v1) serves all six pages for the small MVP. Data is fresh for 30 seconds; stale data refetches on focus/reconnect, and inactive browser queries are garbage-collected after 5 minutes. Manual refresh and confirmed writes force a fresh server snapshot. A transient failed read is retried at most once; writes are never automatically retried or queued offline. A failed refresh retains the last snapshot with writes disabled; no fake mock fallback. Application reviews always fetch a fresh exact review token directly and remain unaffected by background cache refresh. Search/filter currently runs over paginated server-loaded data; summary counts come from FastAPI.

For native development, run the backend (or leave the Compose backend on port 8000) before npm run dev. A static production deployment will need an equivalent reverse proxy for /api/v1.

### Checks

```powershell
npm run typecheck
npm test
npm run build
npm run preview
```

`npm test` runs domain workflow checks and offline React render checks for the six routes, navigation state and shared UI components. It does not replace interactive browser testing.

For live desktop/mobile testing, follow the pending checklist in frontend/QA_CHECKLIST.md. The automated tests cover route markup, domain logic and the API client without changing the actual workspace. Native Python/Node integration and loopback proxy tests are available via npm run test:integration and npm run test:proxy from frontend/.

### Frontend organization

```text
frontend/
  src/
    components/   reusable layout and UI primitives
    pages/        Dashboard, Jobs, Applications, Responses, Profile, Settings
    domain.mjs    daily counts and approval state transitions
    api.mjs       REST client, pagination and workspace loader
    query.mjs     TanStack Query cache and mutation policy
    store.tsx     QueryClientProvider and shared UI/mutation interface
    App.tsx       React Router route definitions
    main.tsx      HashRouter and state-provider setup
    lib/utils.ts  cn() helper for composing Tailwind classes
    components/ui/ local shadcn-style Button and Radix dialog
    types.ts      shared data contracts
    styles.css    theme and responsive layout
  tests/          domain workflow and offline frontend regression tests
```

### Demo behavior

- Three clickable dashboard cards, job history and job details, application review queue, and response tracking.
- Pending answers move to review. Explicit approval uses a previously reviewed server token and records approved (not submitted), never applied.
- Job dates, profile, preferences and demo application records come from the server. The resume selector stores only the filename. Do not enter sensitive data in this unauthenticated demo.
- Engine status is retrieved from FastAPI and start controls are disabled until the real engines exist; schedules are stored preferences only. Original email redirection is supported once a real message URL is supplied; sample email previews do not link to any actual mailbox.
- Light and dark themes and responsive top navigation are implemented.

React Router now manages all six views through HashRouter, retaining the existing #/ URLs without server-side rewrite rules. Shared buttons, badges and cards use shadcn-style composition; dialogs use Radix UI. Components were integrated manually to preserve the existing theme, not generated using the shadcn CLI. Recharts remains deferred until charts are needed; TanStack Query is integrated for server-state management; React remains responsible for local UI state. Fetch is still used for HTTP transport.

For project context and decisions, see `WYJ_CONTEXT.md`. For chronological progress, see `CHANGELOG.md`.


## Phase 9 - Jooble India collector

The collector is available in Settings. See [CHANGELOG.md](CHANGELOG.md) for
configuration, scheduling, limits, API field limitations and verified live results.
The supplied API key is configured in the ignored root .env. Rebuild source changes
with `docker compose up -d --build --wait`.
