/** Same-origin API requests; Vite forwards /api to FastAPI. No mock fallback. */
export class ApiError extends Error {
  constructor(message, status = 0) { super(message); this.name = 'ApiError'; this.status = status; }
}

export function errorMessage(error) {
  return error instanceof Error ? error.message : 'An unexpected request error occurred.';
}

function detailMessage(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(entry => {
    const field = Array.isArray(entry.loc) ? entry.loc.filter(x => x !== 'body').join('.') : '';
    return (field ? field + ': ' : '') + (entry.msg || 'Invalid input');
  }).join('; ');
  return '';
}

export function createApi(fetcher = (...args) => fetch(...args)) {
  async function request(path, { method = 'GET', body, signal } = {}) {
    const timer = AbortSignal.timeout(15000);
    const combined = signal ? AbortSignal.any([signal, timer]) : timer;
    let response;
    try {
      response = await fetcher('/api/v1' + path, {
        method, signal: combined, cache: 'no-store', credentials: 'same-origin',
        ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
      });
    } catch (error) {
      if (signal?.aborted) throw error;
      const uncertain = method === 'GET' ? '' : ' Check the current server state before retrying.';
      throw new ApiError((timer.aborted ? 'Request timed out.' : 'Cannot reach the backend. Check that the services are running.') + uncertain);
    }
    let data;
    try { data = await response.json(); }
    catch {
      if (signal?.aborted) throw new DOMException('Request cancelled', 'AbortError');
      throw new ApiError(response.ok ? 'The backend returned an invalid response.' : 'Backend request failed (HTTP ' + response.status + ').', response.status);
    }
    if (!response.ok) throw new ApiError(detailMessage(data?.detail) || 'Backend request failed (HTTP ' + response.status + ').', response.status);
    if (data === null || typeof data !== 'object') throw new ApiError('The backend returned an invalid response.');
    return data;
  }

  // Fetch every page of demo records without silently dropping rows after 100.
  // The server's summary is kept intact; views filter the fetched records.
  async function all(path, signal) {
    const items = [];
    let first, offset = 0;
    while (true) {
      const page = await request(path + '?limit=200&offset=' + offset, { signal });
      if (!Array.isArray(page.items) || !Number.isInteger(page.total) || page.total < 0 ||
          page.offset !== offset || page.limit !== 200 || page.items.length > 200) {
        throw new ApiError('The backend returned an invalid paginated response.');
      }
      first ??= page;
      items.push(...page.items);
      offset += page.items.length;
      if (offset >= page.total) return { ...first, items, total: page.total };
      if (page.items.length === 0) throw new ApiError('The backend returned an incomplete page. Refresh and try again.');
    }
  }

  const key = id => encodeURIComponent(id);
  return {
    health: signal => request('/health', { signal }),
    dashboard: signal => request('/dashboard', { signal }),
    jobs: signal => all('/jobs', signal),
    applications: signal => all('/applications', signal),
    responses: signal => all('/responses', signal),
    profile: signal => request('/profile', { signal }),
    settings: signal => request('/settings', { signal }),
    engines: signal => request('/engines', { signal }),
    application: (id, signal) => request('/applications/' + key(id), { signal }),
    prepare: jobId => request('/applications', { method: 'POST', body: { jobId } }),
    answer: (id, answer) => request('/applications/' + key(id) + '/answer', { method: 'PATCH', body: { answer } }),
    approve: (id, reviewToken, confirmed) => {
      if (confirmed !== true || typeof reviewToken !== 'string' || !/^[a-f0-9]{64}$/.test(reviewToken)) {
        throw new ApiError('Review the current application and explicitly confirm approval.');
      }
      return request('/applications/' + key(id) + '/approve', { method: 'POST', body: { confirmed, reviewToken } });
    },
    markRead: (id, read = true) => request('/responses/' + key(id) + '/read', { method: 'PATCH', body: { read } }),
    saveProfile: profile => request('/profile', { method: 'PATCH', body: profile }),
    saveSettings: settings => request('/settings', { method: 'PATCH', body: settings }),
  };
}

export const api = createApi();

export async function loadWorkspace(client = api, signal) {
  const [health, dashboard, jobs, applications, responses, profile, settings, engines] = await Promise.all([
    client.health(signal), client.dashboard(signal), client.jobs(signal), client.applications(signal),
    client.responses(signal), client.profile(signal), client.settings(signal), client.engines(signal),
  ]);
  if (health.status !== 'healthy' || !['memory','postgresql'].includes(health.storage) ||
      !dashboard.timezone || !dashboard.day || !applications.summary || !responses.summary || !Array.isArray(engines)) {
    throw new ApiError('The backend returned an incompatible workspace. Check the API version.');
  }
  return {
    health, dashboard, jobs: jobs.items, applications: applications.items,
    applicationSummary: applications.summary, responseRows: responses.items, responseSummary: responses.summary,
    responses: responses.items.flatMap(row => row.response ? [row.response] : []),
    profile, settings, engines,
  };
}

export function changedFields(original, draft) {
  return Object.fromEntries(Object.entries(draft).filter(([key, value]) => original[key] !== value));
}
