# WYJ frontend browser QA checklist

Status: **pending manual browser verification**. The assistant ran 47 automated frontend tests, native API integration and loopback proxy checks and the production build successfully, but did not open the browser because browser access was deferred. Do not mark this checklist complete until these actions have been verified visually.

## Setup

From the project root run docker compose up -d --build --wait, then open http://127.0.0.1:5173. Verify Connected · PostgreSQL. Use fictional data only: a private browser window does not create an independent workspace, because records live in the database. Restore test profile/settings values after testing.

Test at desktop widths (1440 px, also around 1024 px) and mobile widths (390 px and 320 px), using the browser's responsive/device mode (Chrome/Edge: open DevTools, then Ctrl+Shift+M). Run light and dark themes and check browser console errors.

## Six-page verification

| Page / flow | Expected result | Desktop | Mobile |
| --- | --- | --- | --- |
| Dashboard | All three metric cards open the correct pages; today's figures exclude older job collections and responses; both engines show Not connected and their start controls are disabled. | [ ] | [ ] |
| Jobs | Search with Python and spaces around the term, filter by a historical date, combine both, and enter an unmatched term. Results/counts and empty state match; job details open and close. | [ ] | [ ] |
| Applications | Search/filter all statuses; a pending application rejects blank/whitespace answers; saving an answer moves it to review only. The approval button stays disabled until the checkbox is checked. Approve only in demo mode, then confirm the status becomes Approved (not submitted), the approved count increases and the completed count does not. Open a review, change the profile through a second tab, then verify the stale review is rejected and reloading requires confirmation again. | [ ] | [ ] |
| Responses | Filter received/awaiting, search employer/company/email subject, open a mock email, and confirm its unread status changes. Multiple emails, if present, remain individually reachable. | [ ] | [ ] |
| Profile | Save optional fictional details; reject malformed email, graduation year and non-HTTP(S) links; use a dummy PDF/DOC/DOCX filename, remove it and reselect it; discard changes and refresh to check saved fields. | [ ] | [ ] |
| Settings | Reject blank, fractional, 0 or >1000 daily limit; enable a schedule and require a time; disable it and allow blank time; save and reload; engine start controls stay disabled and schedule preferences persist. | [ ] | [ ] |

## Cross-page checks

- [ ] Desktop: Dashboard, Jobs, Applications, Responses, Profile and Settings are navigable. The active item is highlighted.
- [ ] Mobile: menu opens/closes; selecting a page or pressing Escape while focused inside the header closes it; profile, settings and theme controls remain usable.
- [ ] Browser Back/Forward, a refreshed hash URL and an invalid route behave as expected.
- [ ] Dialogs close with Close, Escape or overlay click; Tab focus stays inside the dialog and returns appropriately after dismissal. Verify narrow-screen dialog scrolling, including long content.
- [ ] No unintended horizontal scrolling, clipped text, overlapping controls, or unreadable badges at the widths above. Light/dark themes apply consistently.
- [ ] Refresh or a separate tab shows persisted server data without moving original collection dates forward. Recreate containers with ordinary compose down/up (never down -v) and verify data remains.
- [ ] No uncaught console errors. No real job scraping, submission or email access occurs in demo mode.

Record any issues with the page, viewport, steps to reproduce and a screenshot. No real application submission or mail access is needed.

## Connection checks

- [ ] With backend stopped temporarily, reload to see an explicit connection error instead of fictional fallback data; restore backend, then Retry connection.
- [ ] On an allowed fictional edit, confirm a failed save remains visibly failed; after successful save and refresh, server data is displayed.
- [ ] Verify a duplicate preparation returns a conflict, multiple response rows remain accessible and the application review is the server snapshot rather than a locally invented approval.
- [ ] Run npm --prefix frontend run test:connected from host to verify the read-only Vite -> FastAPI -> PostgreSQL request chain.

## TanStack Query checks

- [ ] Load the workspace, navigate among the six pages and verify cached server data is reused within the freshness window.
- [ ] In a second tab change a fictional preference, wait 30 seconds, return focus to the first tab and verify the new server value appears (unsaved dirty drafts remain intact).
- [ ] Verify a successful save immediately refreshes server summaries; an interrupted connection retains the last retrieved data and blocks writes until refreshed.
- [ ] Reopen a review after a profile change; verify approval uses the exact freshly fetched review token. Do not submit real applications.
