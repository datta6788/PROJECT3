import type { Job, Application, ApplicationDetail, ApplicationSummary, Response, ResponseRow, ResponseSummary, Profile, Settings, DashboardStats, Health, EngineState, Workspace } from './types';
export class ApiError extends Error { status: number; constructor(message: string, status?: number); }
export function errorMessage(error: unknown): string;
type Page<T> = { items:T[]; total:number; limit:number; offset:number };
export interface Api {
  health(signal?:AbortSignal):Promise<Health>;
  dashboard(signal?:AbortSignal):Promise<DashboardStats>;
  jobs(signal?:AbortSignal):Promise<Page<Job>>;
  applications(signal?:AbortSignal):Promise<Page<Application>&{summary:ApplicationSummary}>;
  responses(signal?:AbortSignal):Promise<Page<ResponseRow>&{summary:ResponseSummary}>;
  profile(signal?:AbortSignal):Promise<Profile>;
  settings(signal?:AbortSignal):Promise<Settings>;
  engines(signal?:AbortSignal):Promise<EngineState[]>;
  application(id:string,signal?:AbortSignal):Promise<ApplicationDetail>;
  prepare(jobId:string):Promise<ApplicationDetail>;
  answer(id:string,answer:string):Promise<ApplicationDetail>;
  approve(id:string,reviewToken:string,confirmed:boolean):Promise<ApplicationDetail>;
  markRead(id:string,read?:boolean):Promise<Response>;
  saveProfile(profile:Partial<Profile>):Promise<Profile>;
  saveSettings(settings:Partial<Settings>):Promise<Settings>;
}
export function createApi(fetcher?:typeof fetch):Api;
export const api: Api;
export function loadWorkspace(client?:Api,signal?:AbortSignal):Promise<Workspace>;
export function changedFields<T extends object>(original:T,draft:T):Partial<T>;
