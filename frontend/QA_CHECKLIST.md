# WYJ frontend browser QA checklist

Status: **pending manual browser verification**. The assistant ran all 29 automated domain/markup tests and the production build successfully, but did not open the browser because browser access was deferred. Do not mark this checklist complete until these actions have been verified visually.

## Setup

From the frontend folder, run npm run dev. Open the URL printed by Vite in your browser. Use a private window if you want a fresh set of fictional job/application data without modifying your existing local demo state. Do not enter sensitive personal data.

Test at desktop widths (1440 px, also around 1024 px) and mobile widths (390 px and 320 px), using the browser's responsive/device mode (Chrome/Edge: open DevTools, then Ctrl+Shift+M). Run light and dark themes and check browser console errors.

## Six-page verification

| Page / flow | Expected result | Desktop | Mobile |
| --- | --- | --- | --- |
| Dashboard | All three metric cards open the correct pages; today's figures exclude older job collections and responses; both manual engine toggles update simulated status. | [ ] | [ ] |
| Jobs | Search with Python and spaces around the term, filter by a historical date, combine both, and enter an unmatched term. Results/counts and empty state match; job details open and close. | [ ] | [ ] |
| Applications | Search/filter all statuses; a pending application rejects blank/whitespace answers; saving an answer moves it to review only. The approval button stays disabled until the checkbox is checked. Approve only in demo mode, then confirm the status becomes completed and the dashboard updates. | [ ] | [ ] |
| Responses | Filter received/awaiting, search employer/company/email subject, open a mock email, and confirm its unread status changes. Multiple emails, if present, remain individually reachable. | [ ] | [ ] |
| Profile | Save optional fictional details; reject malformed email, graduation year and non-HTTP(S) links; use a dummy PDF/DOC/DOCX filename, remove it and reselect it; discard changes and refresh to check saved fields. | [ ] | [ ] |
| Settings | Reject blank, fractional, 0 or >1000 daily limit; enable a schedule and require a time; disable it and allow blank time; save and reload; start/stop both simulated engines. | [ ] | [ ] |

## Cross-page checks

- [ ] Desktop: Dashboard, Jobs, Applications, Responses, Profile and Settings are navigable. The active item is highlighted.
- [ ] Mobile: menu opens/closes; selecting a page or pressing Escape while focused inside the header closes it; profile, settings and theme controls remain usable.
- [ ] Browser Back/Forward, a refreshed hash URL and an invalid route behave as expected.
- [ ] Dialogs close with Close, Escape or overlay click; Tab focus stays inside the dialog and returns appropriately after dismissal. Verify narrow-screen dialog scrolling, including long content.
- [ ] No unintended horizontal scrolling, clipped text, overlapping controls, or unreadable badges at the widths above. Light/dark themes apply consistently.
- [ ] Refresh does not move old mock job collection dates forward and preserves profile, settings, application and response state.
- [ ] No uncaught console errors. No real job scraping, submission or email access occurs in demo mode.

Record any issues with the page, viewport, steps to reproduce and a screenshot. No real application submission or mail access is needed.
