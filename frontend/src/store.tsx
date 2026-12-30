import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react';
import { QueryClientProvider, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, errorMessage, changedFields } from './api.mjs';
import {
  createWorkspaceQueryClient, refreshWorkspace, workspaceKey, workspaceMutationOptions, workspaceQueryOptions,
} from './query.mjs';
import { normalizeProfile, validateProfile, validateSettings } from './domain.mjs';
import type { Profile, Settings, Workspace } from './types';

const themeKey = 'wyj-demo-v1:theme';
type Theme = 'light' | 'dark';

function useModel(initialWorkspace?:Workspace) {
  const [theme, setTheme] = useState<Theme>(() => {
    try { return localStorage.getItem(themeKey) === '"dark"' ? 'dark' : 'light'; } catch { return 'light'; }
  });
  const [notice,setNotice] = useState('');
  const pending = useRef(false);
  const queryClient = useQueryClient();
  const mutation = useMutation(workspaceMutationOptions(queryClient));
  const query = useQuery({
    ...workspaceQueryOptions(),
    initialData:initialWorkspace,
    // No background read should race an ongoing write and its reconciliation.
    refetchOnWindowFocus:()=>!pending.current,
    refetchOnReconnect:()=>!pending.current,
  });
  const workspace = query.data;
  const loading = query.isFetching || (!workspace && query.isPending);
  const loadError = query.isError ? errorMessage(query.error) : '';
  const busy = mutation.isPending;

  useEffect(() => {
    try { localStorage.setItem(themeKey,JSON.stringify(theme)); } catch { /* storage unavailable */ }
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
  },[theme]);
  useEffect(() => {
    if (!notice) return;
    const timeout=window.setTimeout(()=>setNotice(''),4000);
    return ()=>window.clearTimeout(timeout);
  },[notice]);

  async function refresh(){
    if(pending.current) return false;
    return refreshWorkspace(queryClient);
  }

  // The ref covers same-tick double clicks before React renders isPending.
  // Inspect actual cache state rather than relying on a stale event closure.
  async function mutate<T>(operation:()=>Promise<T>, message:string):Promise<T> {
    const state=queryClient.getQueryState(workspaceKey);
    if(pending.current || state?.fetchStatus!=='idle' || state.status!=='success' || !state.data) {
      throw new Error('Refresh the workspace before making changes.');
    }
    pending.current=true;
    setNotice('');
    try {
      // Each operation determines its own return type; the shared mutation
      // handles refresh/error lifecycle without altering the server result.
      const result=await mutation.mutateAsync({operation}) as T;
      setNotice(message);
      return result;
    } finally {
      pending.current=false;
    }
  }

  return {
    workspace,loading,loadError,busy,theme,setTheme,notice,refresh,canWrite:!!workspace&&!loading&&!loadError&&!busy,
    // Always retrieve a fresh, exact review token on opening the modal.
    // Never update the user's selected review from a background query.
    getApplication:api.application,
    startApplication:(jobId:string)=>mutate(()=>api.prepare(jobId),'Added to the server review queue.'),
    provideAnswer:(id:string,answer:string)=>mutate(()=>api.answer(id,answer.trim()),'Answer saved. Ready for review.'),
    approve:(id:string,reviewToken:string,confirmed:boolean)=>mutate(()=>api.approve(id,reviewToken,confirmed),'Demo approval recorded. Nothing was submitted.'),
    markRead:(id:string)=>mutate(()=>api.markRead(id),'Response marked as read.'),
    async saveProfile(data:Profile,original:Profile){
      const normalized=normalizeProfile(data);
      const error=validateProfile(normalized);
      if(error) throw new Error(error);
      return mutate(()=>api.saveProfile(changedFields(original,normalized)),'Profile saved to the backend.');
    },
    async saveSettings(data:Settings,original:Settings){
      const error=validateSettings(data);
      if(error) throw new Error(error);
      return mutate(()=>api.saveSettings(changedFields(original,data)),'Preferences saved to the backend.');
    },
  };
}

const Store=createContext<ReturnType<typeof useModel>|null>(null);
function WorkspaceProvider({children,initialWorkspace}:{children:ReactNode;initialWorkspace?:Workspace}) {
  const model=useModel(initialWorkspace);
  return <Store.Provider value={model}>{children}</Store.Provider>;
}

// One client for this application lifetime, never persisted to browser storage.
// initialWorkspace is an explicit test/SSR fixture, never a production fallback.
export function StoreProvider({children,initialWorkspace}:{children:ReactNode;initialWorkspace?:Workspace}) {
  const [client]=useState(createWorkspaceQueryClient);
  return <QueryClientProvider client={client}><WorkspaceProvider initialWorkspace={initialWorkspace}>{children}</WorkspaceProvider></QueryClientProvider>;
}
export function useConnection(){const store=useContext(Store);if(!store)throw new Error('Store provider missing');return store;}
export function useStore(){
  const store=useConnection();
  if(!store.workspace)throw new Error('Workspace not loaded');
  return {...store,...store.workspace};
}
