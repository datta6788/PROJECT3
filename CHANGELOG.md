# WYJ change log

## Phase 9 - Jooble India collection

- Added backend-only Jooble credentials and API collection with editable keywords,
  location, minimum salary threshold, radius and maximum pages per run.
- Added Settings controls for manual start, stop/pause and automatic daily windows
  with repeat intervals. Defaults are schedule off, 09:00-18:00 Asia/Kolkata,
  60-minute intervals and two pages per run. Overnight windows are supported.
- Migration 0002_collection persists settings, the UTC daily counter and the most
  recent 50 runs. Every attempted provider request reserves quota before sending.
  The hard limit is 50 requests per UTC day, including failures. Calls from other
  applications using the same key are outside this counter.
- Jobs are upserted by Jooble India ID into PostgreSQL. First collection timestamps
  are preserved. The saved daily job limit caps new Jooble jobs per local day.
- Job type uses saved preferences. Work mode must be Any because the API does not
  provide a structured work-mode field. Jooble descriptions are snippets. Salary
  is forwarded without annual/monthly conversion because its documented threshold
  does not specify a period. Unavailable experience and skills remain unknown.
- Automatic runs require the backend to remain running, with one Uvicorn worker.
  Missed intervals are not replayed. Stop pauses the schedule and cancels remaining
  work after an in-flight request finishes. Interrupted runs are recorded on restart.
- Added database tests for persistence, duplicates, quota rollover, failures,
  schedule windows, duplicate run prevention, stop behavior and request filters.
- The supplied key was stored in the ignored .env. No credentials are committed.

### Operation

Start Docker Desktop, then run `docker compose up -d --build --wait`.
Open http://127.0.0.1:5173/#/settings and use Jooble India collection.
Save collection filters before starting. Refresh the workspace after a run to
display newly stored jobs. Automatic collection defaults off.

Endpoints under /api/v1 are GET /collection, PUT /collection/settings,
POST /collection/start and POST /collection/stop. Status polling uses local API
requests and consumes no Jooble quota. Native memory mode cannot collect live
jobs because the request counter must survive restarts.

Official reference: https://help.jooble.org/en/support/solutions/articles/60001448238

### Verification results

- Live Jooble India run stored 25 jobs with 2 requests using saved roles and Hyderabad.
- PostgreSQL migration and backend tests: 61 passed, including isolated PostgreSQL cases.
- Frontend tests: 47 passed. Final production build passed inside Docker.
- Backend restart preserved 25 Jooble records and 2/50 request usage.
- Interactive browser and desktop/mobile visual verification remains pending.

## Single keyword preference for collection

- Removed the duplicate keyword field from Jooble collection settings. Job preferences > Target roles / keywords is the single editable source.
- Manual and automatic runs read the latest saved roles atomically at startup and record that value in the run snapshot. Edits during a run apply to the next run.
- Legacy stored collector keywords are ignored; historical run snapshots remain readable. Blank keywords block startup before any request quota is spent.
- Added regression tests for manual and automatic starts, changed preferences, legacy data, run snapshots and blank input. All 8 collection tests passed.
