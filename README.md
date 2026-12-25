# PROJECT3 — WrapYourJob (WYJ)

A personal job-discovery and application workspace, designed to grow into a SaaS platform.

## Current milestone: frontend MVP (Phase 5)

The frontend is implemented with React, TypeScript, Vite, Tailwind CSS/PostCSS, Lucide icons, React Router and locally adapted shadcn/ui-style components (Radix, CVA, clsx and tailwind-merge). It uses sample data and browser-local demo state. No job scraping, application submission, mail access, login, backend, database or scheduled worker is connected yet.

### Run locally (Windows PowerShell)

```powershell
cd D:\PRJ3\PROJECT3\frontend
npm install
npm run dev
```

If the dependencies are already present, `npm install` is not required. Open the local URL printed by Vite (normally `http://localhost:5173`). A package-lock.json is now present; use `npm ci` for a clean, reproducible install when npm registry access is available.

### Checks

```powershell
npm run typecheck
npm test
npm run build
npm run preview
```

`npm test` runs domain workflow checks and offline React render checks for the six routes, navigation state and shared UI components. It does not replace interactive browser testing.

For live desktop/mobile testing, follow the pending checklist in frontend/QA_CHECKLIST.md. The automated tests cover route markup and domain filtering/validation/approval logic without changing browser demo data.

### Frontend organization

```text
frontend/
  src/
    components/   reusable layout and UI primitives
    pages/        Dashboard, Jobs, Applications, Responses, Profile, Settings
    domain.mjs    daily counts and approval state transitions
    mockData.ts   fictional job and response fixtures
    store.tsx     local demo state and actions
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
- Pending application answers move to review, never directly to completed. Approval updates mock state only.
- Mock job collection dates, profile and preferences are saved locally in the browser, not a secure backend; the resume selector stores only the filename. Do not enter sensitive data in demo mode.
- Engine scheduling and start/stop are UI simulations. Original email redirection is supported once a real message URL is supplied; sample email previews do not link to any actual mailbox.
- Light and dark themes and responsive top navigation are implemented.

React Router now manages all six views through HashRouter, retaining the existing #/ URLs without server-side rewrite rules. Shared buttons, badges and cards use shadcn-style composition; dialogs use Radix UI. Components were integrated manually to preserve the existing theme, not generated using the shadcn CLI. Recharts remains deferred until charts are needed; TanStack Query remains deferred until backend API integration.

For project context and decisions, see `WYJ_CONTEXT.md`. For chronological progress, see `CHANGELOG.md`.
