import type { QueryClient, QueryFunctionContext, UseMutationOptions } from '@tanstack/react-query';
import type { Api } from './api.mjs';
import type { Workspace } from './types';
export const workspaceKey: readonly ['workspace','v1'];
export const workspaceStaleTime: number;
export function createWorkspaceQueryClient():QueryClient;
export function workspaceQueryOptions(client?:Api):{
  queryKey:typeof workspaceKey;
  queryFn:(context:QueryFunctionContext<typeof workspaceKey>)=>Promise<Workspace>;
};
export function refreshWorkspace(queryClient:QueryClient,client?:Api):Promise<boolean>;
export function workspaceMutationOptions(queryClient:QueryClient,client?:Api):UseMutationOptions<unknown,Error,{operation:()=>Promise<unknown>}>;
