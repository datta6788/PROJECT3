import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { App } from '../src/App';
import { StoreProvider } from '../src/store';
import { Button } from '../src/components/ui/button';
import { Badge } from '../src/components/ui';
import { mockJobs, mockApplications, mockResponses, initialProfile, initialSettings } from './fixtures';
import { dayKey, dailyStats, responseRows } from '../src/domain.mjs';
import type { Workspace } from '../src/types';

const fixture:Workspace = {
  jobs:mockJobs,applications:mockApplications,responses:mockResponses,profile:initialProfile,settings:initialSettings,
  dashboard:{day:dayKey(new Date()),timezone:Intl.DateTimeFormat().resolvedOptions().timeZone,...dailyStats(mockJobs,mockApplications,mockResponses)},
  health:{status:'healthy',mode:'demo',storage:'postgresql'},
  engines:[{engine:'collection',status:'not_connected',running:false},{engine:'application',status:'not_connected',running:false}],
  applicationSummary:{applied:3,pending:2,ready:1,approved:0},
  responseSummary:{newResponses:2,received:2,awaiting:1},
  responseRows:responseRows(mockApplications,mockJobs,mockResponses).flatMap(row=>row.job?[{...row,job:row.job,response:row.response??null}]:[]),
};

export { cn } from '../src/lib/utils';

export function renderPage(path: string) {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}>
      <StoreProvider initialWorkspace={fixture}><App /></StoreProvider>
    </MemoryRouter>,
  );
}

export function renderButtons() {
  return renderToStaticMarkup(
    <>
      <form>
        <Button>Default action</Button>
        <Button variant="secondary" type="submit">Save</Button>
        <Button variant="danger" disabled>Delete</Button>
      </form>
      <Button asChild variant="ghost"><a href="/jobs">View jobs</a></Button>
      <Badge tone="amber">Pending</Badge>
    </>,
  );
}

export function renderUnconnected(){
  return renderToStaticMarkup(<MemoryRouter><StoreProvider><App/></StoreProvider></MemoryRouter>);
}
