/** TanStack Query policy for server-owned workspace data.
 * One shared workspace query keeps the small MVP's six views synchronized.
 * Application review snapshots deliberately stay outside this cache.
 */
import { QueryClient } from '@tanstack/react-query';
import { api, ApiError, loadWorkspace } from './api.mjs';

export const workspaceKey = Object.freeze(['workspace', 'v1']);
export const workspaceStaleTime = 30_000;

function transient(error) {
  return error instanceof ApiError && (error.status === 0 || error.status >= 500);
}

export function createWorkspaceQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: workspaceStaleTime,
        gcTime: typeof window === 'undefined' ? Infinity : 5 * 60_000,
        refetchOnWindowFocus: true,
        refetchOnReconnect: true,
        retry: (failures, error) => failures < 1 && transient(error),
        retryDelay: 750,
        // Attempt requests explicitly while offline too, so connection errors
        // are visible instead of silently pausing the UI.
        networkMode: 'always',
      },
      mutations: {
        retry: false,
        // Never queue a write to run automatically after reconnecting.
        networkMode: 'always',
      },
    },
  });
}

export function workspaceQueryOptions(client = api) {
  return {
    queryKey: workspaceKey,
    queryFn: ({ signal }) => loadWorkspace(client, signal),
  };
}

export async function refreshWorkspace(queryClient, client = api) {
  // Cancel obsolete reads, then force a new server snapshot even within
  // the fresh-cache window. Retain the last snapshot on failure.
  await queryClient.cancelQueries({ queryKey: workspaceKey, exact: true });
  await queryClient.invalidateQueries({ queryKey: workspaceKey, exact: true, refetchType: 'none' });
  try {
    await queryClient.fetchQuery(workspaceQueryOptions(client));
    return true;
  } catch {
    return false;
  }
}

export function workspaceMutationOptions(queryClient, client = api) {
  return {
    mutationFn: ({ operation }) => operation(),
    retry: false,
    networkMode: 'always',
    onMutate: () => queryClient.cancelQueries({ queryKey: workspaceKey, exact: true }),
    // The HTTP write already succeeded; a failed reload must not turn it into
    // a failed/retried write. The query retains its error for the UI to display.
    onSuccess: () => refreshWorkspace(queryClient, client),
    // Reconcile conflicts and uncertain write outcomes with the server.
    // Do not replay the operation, even after reconnecting.
    onError: error => {
      if (transient(error) || (error instanceof ApiError && error.status === 409)) {
        return refreshWorkspace(queryClient, client);
      }
    },
  };
}
