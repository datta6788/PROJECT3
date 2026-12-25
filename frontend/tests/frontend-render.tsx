import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { App } from '../src/App';
import { StoreProvider } from '../src/store';
import { Button } from '../src/components/ui/button';
import { Badge } from '../src/components/ui';

export { cn } from '../src/lib/utils';

export function renderPage(path: string) {
  return renderToStaticMarkup(
    <MemoryRouter initialEntries={[path]}>
      <StoreProvider><App /></StoreProvider>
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
