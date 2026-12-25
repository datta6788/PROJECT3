# WYJ Project Change Log

Record requirement changes, implementation progress and significant project decisions here as development proceeds. A log entry is not proof that software has been implemented or tested; its status states what actually changed.

## 2026-12-25 - Six-page QA audit, validation and responsive hardening

### Scope and fixes

- The owner deferred browser permissions. All six pages were audited using source review, offline React route/markup rendering, and focused logic tests. No browser viewport or live interaction testing was attempted.
- Dashboard: count only unread messages received today in today's response card (the Responses page still counts all unread messages). Persist mock job collection dates locally rather than recreating them on every reload.
- Jobs: trimmed/case-insensitive search, stable local-date filter keys (separate from display labels), combined date/search filters and empty results.
- Applications: shared search/status filtering; duplicate preparation and unknown job IDs rejected inside the state update; only a pending application can accept a nonblank answer and only a ready application with explicit true approval can complete. Repeated approval does not change its completion time.
- Responses: retain a reachable row for each individual received email, rather than hiding subsequent emails for the same application. Awaiting applications retain one row; search can include subject/sender. Summary counts still represent applications for received/awaiting, and messages for unread.
- Profile: optional draft values remain supported. Normalize saved text and reject malformed email, non-HTTP(S) professional links, invalid graduation-year format, and unsupported resume filename extensions. Reset the native file input after selection so the same file can be selected again. Only the filename is stored.
- Settings: enforce whole-number collection limit 1-1000 and valid time for enabled schedules before saving, with visible form errors. Disabled schedules may have an empty time.
- Shared UI: defensive wrapping for long content; narrow-phone header/action adjustments at 380 px and below; mobile menu closes on navigation/Escape; focus fallback to page heading when the dialog's original trigger disappears. Restrict Tailwind automatic source detection to src to avoid generating test/document utilities.
- No new packages, no live engine/API functionality and no approval policy relaxation.

### Testing and verification

- Expanded from 11 to 29 automated tests: 13 new functional/domain cases and 5 new markup cases, including six-page navigation controls, dashboard cards, all search/status/date filters, profile and settings input constraints, duplicate prevention and explicit review/approval.
- Improved the SSR test setup to use an isolated Vite build subprocess in the ignored .qa directory, with verified temporary-directory cleanup, after a previous programmatic test run emitted its results but did not exit promptly.
- Final npm test: 29/29 passed, 0 failures; command exited successfully. Final TypeScript/Vite production build passed (1.60 s Vite build).
- New frontend/QA_CHECKLIST.md documents remaining desktop/mobile tests with expected outcomes, including 1440/1024/390/320 px widths, both themes, browser history, dialog focus/scrolling, persistence and approval.
- Live browser tests and post-install npm audit remain pending; no visual claims are made. No Git commit made.


## 2026-12-25 - Frontend library regression testing

- The owner authorized browser testing in chat, but the browser retained a saved local-preview denial. The local development server started successfully; the automated browser could not open it and was not bypassed. The temporary server was stopped.
- Added tests/frontend.test.mjs and tests/frontend-render.tsx. These compile and render the actual frontend with React server rendering and MemoryRouter without a network server or browser. The temporary compiled test module is removed after the run.
- Eight new regression tests: six page routes render the correct heading and set exactly one active navigation link; shared buttons preserve native and submit semantics, CVA variants, disabled state, Radix Slot link composition and badge variants; cn() resolves conditional classes and conflicting Tailwind utilities.
- Verification: npm test passed 11/11 tests, 0 failures (3 existing domain tests plus 8 new frontend regression tests). No existing demo data or application code changed for the testing pass.
- Limitation: these are offline markup/component tests, not end-to-end browser tests. Hash URL history, interactive dialog dismissal/focus, theme switching and desktop/mobile appearance remain to be verified in a live browser. The post-install npm audit is still pending.
- No Git commit made.


## 2026-12-25 - Planned frontend libraries integrated (React Router + shadcn-style UI)

### Theory notes: why these dependencies are used

| Dependency | What it does in simple terms | Use in WYJ |
| --- | --- | --- |
| react-router-dom | Handles page navigation without reloading the entire website; supports browser history and URL-based routing. | Dashboard, Jobs, Applications, Responses, Profile and Settings. HashRouter preserves existing #/ URLs and avoids server rewrite requirements. |
| class-variance-authority (CVA) | Defines different styles of the same component in one place. | Button styles (primary, secondary, ghost, danger) and status badge colors. |
| clsx | Combines CSS classes and applies them conditionally. | Adds the active navigation class only to the current page. |
| tailwind-merge | Resolves conflicting Tailwind utility classes so the last appropriate override wins. | Shared cn() helper for reusable UI components and future Tailwind overrides. |
| @radix-ui/react-slot | Lets a reusable component pass its styling and props to a child element instead of adding another wrapper. | A link can use Button styling without nesting an anchor inside a button. |
| @radix-ui/react-dialog | Provides accessible modal behavior, focus containment, keyboard dismissal and an overlay. | Job details, application review/missing-information dialogs and response previews. |

These libraries replace some custom implementations and make them easier to reuse and maintain. shadcn/ui is a local component-code approach, not a single drop-in library; WYJ uses manually adapted shadcn-style components with its existing CSS/theme. Recharts is reserved for meaningful visualizations, and TanStack Query for backend API state management.

### Implementation

- The owner successfully installed all six dependencies; package.json and package-lock.json contain the dependency changes.
- Replaced the custom hash router (removed src/router.tsx) with React Router's HashRouter, Routes, Route, Link, NavLink, Outlet and Navigate. All six page routes remain available; unmatched routes redirect to the dashboard. Active navigation, mobile menu closing and scrolling to the top remain supported.
- Added src/lib/utils.ts with cn() (clsx + tailwind-merge).
- Added src/components/ui/button.tsx with CVA variants and Radix Slot support for asChild. Existing buttons retain their styles; external listing/email links and the application navigation link now reuse Button. Native buttons default to type=button unless submit is explicitly requested.
- Updated src/components/ui.tsx to reuse Button/Modal, apply CVA badge variants and merge card classes.
- Added src/components/ui/dialog.tsx to replace the native HTML dialog with Radix Dialog, an accessible title, dismiss controls, focus containment and focus restoration to the opening element where still present.
- Adjusted styles.css for the Radix overlay and centered content, retaining the existing theme, layout and responsive CSS. Updated README.md and WYJ_CONTEXT.md to reflect current progress.
- No backend, engine, data-model or application-approval policy changes.

### Verification

- TypeScript validation and Vite production build: passed (1.28 s Vite build; 1,873 modules).
- Existing automated domain tests: 3/3 passed, 0 failed.
- Production JavaScript grew from 258.77 kB to 376.46 kB (gzip from 80.06 kB to 118.89 kB), reflecting the additional routing and UI dependencies.
- Local development server started successfully. Browser permission for the preview was declined, so desktop/mobile interaction, keyboard focus and visual rendering have not been independently smoke-tested in a browser.
- A fresh npm audit after installing these dependencies has not been verified in this session; npm registry access was unavailable to the assistant environment.

### Status

- React Router and the planned UI dependencies are wired into the frontend.
- Browser smoke testing and a post-install security audit remain recommended verification steps before moving on.
- No Git commit made.


## 2026-12-25 — Frontend MVP implemented (Phases 1–5)

### Implementation

- Initialized a React, TypeScript and Vite project under `frontend/`, with Tailwind CSS/PostCSS and Lucide icons.
- Created shared data contracts, mock data, local demo state, reusable UI primitives and top navigation.
- Implemented all six agreed views: Dashboard, Jobs Found, Applications, Responses, Profile and Settings. Added search/filtering, job history/details, application review and approval, mail previews, local preferences and profile fields, and simulated engine controls.
- Added light/dark themes, responsive layouts, accessible labels and native modal dialogs.
- Explicit approval is required to complete a demo application. No real employer submission, mail access, job collection or schedule execution occurs.
- Added README setup instructions, Git ignore rules and three automated domain tests.

### Verification

- Production build: passed (TypeScript check + Vite build).
- Domain tests: 3/3 passed (daily dashboard counts, missing-answer state transition and mandatory approval).
- Browser visual and interaction smoke testing: not confirmed; session permissions restricted local-network access and browser execution.
- Fresh dependency install and package-lock generation: not verified because the npm registry is inaccessible. Used compatible packages already available locally for the successful build. Native hash navigation and local UI primitives temporarily replace the proposed React Router/shadcn CLI setup.

### Status

- Phases 1–5: frontend implementation complete, with visual smoke testing pending.
- Phase 6 (Docker) and later backend/engine phases have not started.
- No Git commit made; all changes remain in the local working tree for review.

## 2026-12-25 — Frontend MVP requirements finalized

### Requirements and decisions

- Confirmed the initial six frontend views: Dashboard, Jobs Found, Applications, Responses, Profile and Settings.
- Specified the three clickable dashboard cards and their corresponding detail pages.
- Jobs Found: daily count, optional collection time windows, historical collections and full collected job details.
- Applications: today's completed and pending counts; dedicated list, pending reasons and missing-information input. Retained mandatory review and approval before every submission.
- Responses: new responses/notifications, responded and awaiting-response applications, and access to original response emails through redirection.
- Profile: top-right icon, verified applicant information, résumé and profile links accessible to the application engine.
- Settings: adjacent icon, job type preferences, both engines' activation schedules, manual start/stop and daily collection limit.
- Confirmed a simple functional MVP UI, responsive desktop/mobile support, light/dark toggle and top-only navigation; visual refinements and additional features deferred until later development.

### Files changed

- Updated `WYJ_CONTEXT.md` with the finalized frontend specification and development status.
- Created `CHANGELOG.md` to track future changes.

### Status

- Frontend requirements: complete.
- Next step: initialize the frontend project and establish its basic structure.
- No application code, dependencies or runtime behavior changed. No Git commit made.

## 2026-12-25 — Prior WYJ context imported

- Recovered relevant prior WYJ discussions and technical designs for both engines.
- Created `WYJ_CONTEXT.md` to preserve decisions, requirements, the frontend-first development plan and architecture in PROJECT3.
- Verified access to `D:\PRJ3\PROJECT3`.
- Actual chat threads were not migrated; the context was consolidated instead.
