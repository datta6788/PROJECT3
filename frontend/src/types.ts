export type Job = {
  id: string; title: string; company: string; location: string; type: string;
  workMode: string; source: string; collectedAt: string; salary: string;
  experience: string; description: string; skills: string[]; applicationUrl?: string;
};
export type ApplicationStatus = 'pending' | 'ready' | 'applied';
export type Application = {
  id: string; jobId: string; createdAt: string; status: ApplicationStatus;
  missingQuestion?: string; answer?: string; appliedAt?: string;
};
export type Response = {
  id: string; applicationId: string; subject: string; sender: string;
  receivedAt: string; body: string; read: boolean; originalUrl?: string;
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
