export type Job = {
  id: string; title: string; company: string; location: string; type: string;
  workMode: string; source: string; collectedAt: string; salary: string;
  experience: string; description: string; skills: string[]; applicationUrl?: string | null;
};
export type ApplicationStatus = 'pending' | 'ready' | 'approved' | 'applied';
export type Application = {
  id: string; jobId: string; createdAt: string; status: ApplicationStatus;
  missingQuestion?: string | null; answer?: string | null; approvedAt?: string | null; appliedAt?: string | null;
};
export type Response = {
  id: string; applicationId: string; subject: string; sender: string;
  receivedAt: string; body: string; read: boolean; originalUrl?: string | null;
};
export type Profile = {
  name: string; email: string; phone: string; location: string; degree: string;
  graduationYear: string; experience: string; linkedin: string; github: string;
  portfolio: string; resumeName: string;
};
export type Settings = {
  roles: string; jobType: string; workMode: string; dailyLimit: number;
  collectionScheduled: boolean; collectionTime: string;
  applicationScheduled: boolean; applicationTime: string;
};
export type Engine = 'collection' | 'application';

export type DashboardStats = { day:string; timezone:string; jobs:number; applied:number; pending:number; newResponses:number; todaysResponses:number };
export type Health = {status:'healthy';mode:'demo';storage:'memory'|'postgresql'};
export type EngineState = {engine:Engine;status:'not_connected'|'idle'|'running';running:boolean};
export type ApplicationSummary = Record<ApplicationStatus,number>;
export type ResponseSummary = {newResponses:number;received:number;awaiting:number};
export type ResponseRow = { application:Application; job:Job; response:Response|null };
export type ReviewSnapshot = {applicationId:string;job:Job;profile:Profile;missingQuestion:string|null;answer:string|null};
export type ApprovalRecord = {reviewToken:string;approvedAt:string;mode:'demo';snapshot:ReviewSnapshot};
export type ApplicationDetail = {application:Application;job:Job;profile:Profile;reviewToken:string|null;approval:ApprovalRecord|null};
export type Workspace = {
  health:Health; dashboard:DashboardStats; jobs:Job[]; applications:Application[];
  applicationSummary:ApplicationSummary; responses:Response[]; responseRows:ResponseRow[];
  responseSummary:ResponseSummary; profile:Profile; settings:Settings; engines:EngineState[];
};
