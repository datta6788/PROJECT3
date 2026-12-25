# WrapYourJob (WYJ) — PROJECT3 Context

Imported on 25 December 2026 from the prior WYJ discussions and the two existing technical design documents. This is a consolidated project handoff, not a verbatim chat transcript. Keep confirmed user requirements separate from proposed implementation decisions.

## 1. Project identity and objective

- Product: **WrapYourJob (WYJ)**.
- Local repository: `D:\PRJ3\PROJECT3`.
- Goal: automate job discovery, matching and application preparation/submission, initially for the owner's personal use and eventually as a multi-user SaaS.
- Two principal engines: **Job Scraping Engine** and **Job Application Engine**.
- Start with a personal MVP; avoid over-engineering for SaaS before the core workflows are proven.

## 2. Confirmed user requirements (25 December 2026)

| Area | Agreed requirement |
| --- | --- |
| Theme | Both light and dark modes, with a toggle |
| Navigation | Top navigation only |
| Responsive design | Desktop and mobile support from day one |
| Dashboard | Cards for today's jobs, applications and responses |
| Profile and settings | Top-right access |
| Engine controls | Scheduled execution and manual start/stop |
| Application authorization | Review and approval before every submission |
| Response mail | Redirect to the original email |
| Authentication | No login required for local personal development |
| Product rollout | Personal MVP first, SaaS later |

### Finalized frontend MVP specification (reconfirmed by user)

The dashboard is the main landing page and must contain three clickable cards with today's activity. Clicking a card navigates to its dedicated page rather than expanding the card in place.

| Dashboard card | Today's summary | Dedicated page |
| --- | --- | --- |
| Jobs found | Number of jobs collected today; optionally show collection time windows (e.g., 10 jobs between 10 AM and 1 PM) | Historical job collections organized by day, with access to each job's profile, description and all collected information |
| Applications | Number of fully completed and pending applications for the current day only | List of completed and pending applications, status and reasons for pending applications; allow the user to supply required missing information and resume the workflow |
| Responses | New company responses or notifications received | List of applications that have received a response and those still awaiting one; received responses retain access to the original email, opened through redirection to that email |

All applications still require user review and approval before submission, even after missing data has been supplied.

**Profile page:** accessible from the profile icon at the top-right of the desktop navigation. Holds the verified personal information required by the application engine, including name, résumé and other relevant profile links. The application engine retrieves approved profile data to populate job applications.

**Settings page:** accessible from the settings icon beside the profile icon. Includes job type preferences, scheduled activation times for both the job collection and application engines, daily job collection limit, and manual engine start/stop controls. Additional settings can be introduced as development progresses.

**UI direction:** use a simple, functional design for the initial MVP. Retain light/dark toggle, top-only navigation and responsive desktop/mobile layout. Detailed visual styling can be revised later during development; no elaborate design phase is required before implementation.

**Scope:** these six views (dashboard, jobs found, applications, responses, profile and settings) form the initial MVP. Add other functionality incrementally, based on development needs.

## 3. Frontend and development plan previously discussed

The prior assistant proposed a frontend-first sequence. These technology and implementation choices are the documented working proposal, not a claim that software has already been built.

### Frontend stack

- React, TypeScript and Vite
- Tailwind CSS and shadcn/ui
- React Router for navigation
- Lucide icons and Recharts for suitable dashboard visuals
- TanStack Query later, when the frontend connects to backend APIs
- Figma for design planning where useful

### Development sequence

1. Define requirements, pages, navigation and initial UI direction. **Completed: requirements finalized; simple functional UI approved.**
2. Set up repository and initialize React + TypeScript + Vite. **Implemented.**
3. Establish frontend structure, theme and reusable components. **Implemented.**
4. Implement a responsive frontend with mock data and engine controls. **Implemented; Phase 5 milestone.**
5. Configure Docker as appropriate for repeatable local development.
6. Implement backend and database foundations.
7. Develop scraping, matching and application engines.
8. Add scheduling, status tracking, intervention and notifications.
9. Connect frontend and backend, test end-to-end and deploy.

The prior deployment proposal was Docker/Compose with an Ubuntu cloud VM later; the final local/cloud/hybrid execution model remains open.

## 4. Shared system architecture

The documented starting architecture is a modular monolith: one backend codebase and PostgreSQL database, with clearly separated engine modules and independent background workers when needed. FastAPI supports API endpoints, matching and task orchestration; the dashboard reads persisted job, profile, application and response states. Redis/Celery can be introduced for workload orchestration and scaling; the personal MVP can use simpler local scheduling first.

```text
Responsive user dashboard
          |
      FastAPI backend
       /           \
PostgreSQL       Task scheduler/queue
                  /                 \
       Scraping worker        Application worker
            |                         |
     Shared job repository     Application status + intervention
                  \                 /
                     Notifications
```

## 5. Job Scraping Engine

### Purpose and design

Collect job listings once into a centralized structured repository, enabling efficient matching for individual users rather than repeating the same discovery request per user. Capture source links, identifiers, timestamps, changes and availability.

Use a hybrid collection strategy, in this order:

1. Authorized API or job feed, when available.
2. Permitted HTTP/static HTML extraction.
3. Permitted browser automation only when necessary for dynamic pages.
4. Skip unsupported or prohibited sources or seek permission.

Candidate sources: LinkedIn, Naukri, Internshala, Unstop, direct company career pages and ATS feeds. These are **proposed targets, not confirmed authorized integrations**. Verify each platform's access and commercial-use terms before implementing adapters.

### Working stack

Python, HTTPX, Scrapy, BeautifulSoup/lxml, Playwright, PostgreSQL, Pytest; Redis/Celery/Beat when needed for distributed background jobs.

### Execution

Scheduler -> source-specific adapter -> permitted extractor -> normalize/validate -> deduplicate/reconcile -> persist/upsert -> record run status and actionable logs.

- Use source IDs, canonical links and cautious cross-source matching for duplicate detection.
- Preserve provenance and distinguish missing data from actual values.
- Support incremental collection where available, and periodic full reconciliation.
- Respect rate limits, isolate source failures, use bounded retries and avoid marking jobs expired on temporary errors alone.
- Proposed tables: `jobs`, `job_sources`, `companies`, `skills`, `job_skills`, `collection_runs` and task logs.

Suggested module boundaries: `scraping_engine/adapters`, `extractors`, `pipelines`, `repositories`, `schemas`, `workers`, `monitoring`, `tests`.

**MVP success:** reliable permitted collection from one source, valid records, duplicate detection, repeatable refresh and useful logs.

## 6. Job Application Engine

### Purpose and design

Take matched job records and a verified master applicant profile, detect the application platform, resolve questions, fill permitted application forms, request missing information, obtain approval before **every** submission, and verify the final outcome.

Use hybrid application automation: authorized APIs first; deterministic browser workflows and reusable handlers for permitted ATS forms; selective AI interpretation only where needed.

Answer resolution order: verified profile and rule-based mapping -> semantic matching -> grounded AI-assisted interpretation/drafting -> user intervention if unresolved. Never invent personal facts or bypass the user's review requirement.

Possible ATS targets discussed: Workday, Greenhouse, Lever, Ashby, SmartRecruiters and iCIMS. They are candidates, not confirmed integrations.

### Working stack

Python/FastAPI, Playwright, Pydantic, PostgreSQL, Pytest; optional Sentence Transformers/LLM for semantic or complex questions; Redis/Celery for background work at scale; private S3-compatible document storage when needed.

### Execution and state

Matched job + verified applicant profile -> application orchestrator -> platform detector/session manager -> known ATS or generic form handler -> form analyzer -> resolve and validate answers -> fill -> user review/approval -> submit -> verify and record.

- Persist missing questions, required user intervention, workflow status and verified answers.
- For CAPTCHA, OTP, assessments and personal verification, request user action.
- Release browser resources during extended waits; resume/restart safely.
- Never blindly retry an uncertain submission. Verify confirmation or account status to prevent duplicates.
- A submission click is not proof of success: mark verified only with reliable confirmation, otherwise mark uncertain.
- State model: queued, in progress, awaiting user input, ready to submit, awaiting approval, submitting, verified, failed/blocked, submission uncertain.

Suggested module boundaries: `application_engine/adapters`, `browser`, `forms`, `intelligence`, `orchestration`, `submission`, `intervention`, `repositories`, `workers`, `tests`.

**MVP success:** reliably fill a controlled form using verified profile data, support document uploads and missing-field intervention, require explicit approval, then verify a permitted submission.

## 7. Open decisions and actual progress

- Frontend MVP requirements and six initial views are finalized. Use a simple UI initially; detailed visual styling is intentionally deferred until development. Backend and database schemas remain to be designed.
- Which permitted job source and ATS workflow to support first remains open.
- Matching strategy, concrete scheduling policy and email-redirection integration remain to be specified.
- Cloud versus local versus hybrid execution remains open, particularly for application browser sessions and user credentials.
- On 25 December 2026, PROJECT3 was verified to contain `.git` and `README.md` only, before this context file was added. The prior discussion had stopped at the workspace-access problem; the directory is now accessible to the current session. No application code or dependencies have been created by this import.
- Later on 25 December 2026, the frontend MVP (Phases 1–5 in the user-facing plan) was implemented in `frontend/`. All six views, theme selection, demo data, local profile/preferences state, simulated engine controls, job details, missing-answer handling and explicit demo approval are present. The production build and three domain tests passed. No live backend or engines were connected.
- Initial milestone: registry access was unavailable, so the first build used locally available dependencies and temporary custom navigation/UI primitives.
- Follow-up on 25 December 2026: the owner installed React Router and the dependencies for local shadcn-style components. package-lock.json is present. React Router HashRouter replaces custom navigation; Button, Badge, Card and Modal now use the class-composition and Radix patterns described in CHANGELOG.md. The production build and all three existing domain tests pass. Browser smoke testing remains unverified because local preview access was declined. Recharts is planned when useful and TanStack Query when backend API integration begins.

- Follow-up testing: added eight offline React rendering and UI regression tests. All 11 automated tests now pass. Interactive browser smoke testing remains unavailable because of a saved local-preview permission denial, despite the owner authorizing a retry in chat.

- Six-page QA follow-up: offline audit and regression tests cover filters, input validation, duplicate prevention, response history and review/approval; 29/29 tests pass and the production build passes. Narrow-screen and dialog focus behavior were hardened by source review. The owner deferred browser permission work, so actual desktop/mobile visual and interactive testing is pending in frontend/QA_CHECKLIST.md.

## 8. Source discussions and documents

- Prior conversation: **Choosing a Development Order**, 25 December 2026 (frontend-first plan, preferences and local project location).
- Prior conversation: **wrapyourjob**, December 2026 (engine architecture and technical documentation discussion).
- **Job_Scraping_Engine.pdf**, 16 December 2026.
- **Job_Application_Engine.pdf**, 16 December 2026.

The source PDFs are saved separately in the user's ChatGPT Library. This file synthesizes the recovered context and deliberately excludes unrelated projects. Actual conversations were not moved, and topics not present in the recovered material should not be treated as final decisions.
