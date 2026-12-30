import type { Job, Application, Response, Profile, Settings } from '../src/types';

const at = (days: number, hour: number, minute = 0) => {
  const date = new Date(); date.setDate(date.getDate() - days); date.setHours(hour, minute, 0, 0); return date.toISOString();
};
const sample = (id: number, title: string, company: string, location: string, source: string, days: number, hour: number, skills: string[], workMode = 'Hybrid'): Job => ({
  id: `job-${id}`, title, company, location, source, collectedAt: at(days, hour, id % 2 ? 15 : 40), skills, workMode,
  type: 'Full-time', salary: 'Not disclosed', experience: '0–2 years',
  description: `Join the ${company} team as a ${title}. Work with a collaborative team, contribute to production projects, and develop practical skills in ${skills.join(', ')}. This is a fictional listing for testing the job discovery and application workflow.`,
});
export const mockJobs: Job[] = [
  sample(1, 'Junior Data Analyst', 'Northstar Analytics', 'Hyderabad', 'Company careers', 0, 10, ['Python', 'SQL', 'Power BI']),
  sample(2, 'Backend Developer', 'Cedar Labs', 'Bengaluru', 'ATS feed', 0, 10, ['Python', 'FastAPI', 'PostgreSQL'], 'Remote'),
  sample(3, 'Machine Learning Intern', 'Aster Research', 'Hyderabad', 'Company careers', 0, 11, ['Python', 'Pandas', 'Scikit-learn']),
  sample(4, 'Software Engineer – Graduate', 'Mosaic Systems', 'Pune', 'ATS feed', 0, 12, ['Python', 'Git', 'REST APIs']),
  sample(5, 'Business Intelligence Analyst', 'Harbor Data', 'Chennai', 'Company careers', 0, 12, ['SQL', 'Tableau', 'Excel'], 'On-site'),
  sample(6, 'Frontend Developer', 'Orbit Studio', 'Hyderabad', 'ATS feed', 0, 13, ['React', 'TypeScript', 'CSS']),
  sample(7, 'Data Engineering Associate', 'Pinecone Systems', 'Bengaluru', 'Company careers', 0, 13, ['SQL', 'Python', 'ETL'], 'Remote'),
  sample(8, 'Junior Python Developer', 'Lumen Tech', 'Hyderabad', 'ATS feed', 1, 10, ['Python', 'Django', 'PostgreSQL']),
  sample(9, 'Data Science Intern', 'Silverline Insights', 'Remote', 'Company careers', 1, 11, ['Python', 'Statistics', 'SQL'], 'Remote'),
  sample(10, 'Associate Software Engineer', 'Maple Works', 'Mumbai', 'ATS feed', 2, 10, ['JavaScript', 'Git', 'SQL']),
];
export const mockApplications: Application[] = [
  { id: 'app-1', jobId: 'job-1', createdAt: at(0, 11), status: 'applied', appliedAt: at(0, 11, 25) },
  { id: 'app-2', jobId: 'job-2', createdAt: at(0, 11), status: 'pending', missingQuestion: 'What is your expected annual compensation?' },
  { id: 'app-3', jobId: 'job-3', createdAt: at(0, 12), status: 'ready' },
  { id: 'app-4', jobId: 'job-4', createdAt: at(0, 13), status: 'pending', missingQuestion: 'When are you available to start?' },
  { id: 'app-5', jobId: 'job-8', createdAt: at(1, 10), status: 'applied', appliedAt: at(1, 10, 35) },
  { id: 'app-6', jobId: 'job-10', createdAt: at(2, 11), status: 'applied', appliedAt: at(2, 11, 30) },
];
export const mockResponses: Response[] = [
  { id: 'mail-1', applicationId: 'app-1', subject: 'We received your application', sender: 'Recruitment team · Northstar Analytics', receivedAt: at(0, 14), body: 'Thank you for applying for the Junior Data Analyst position. Our recruitment team will review your application and contact you if your profile matches the role.\n\nThis is a demonstration email, not an actual employer message.', read: false },
  { id: 'mail-2', applicationId: 'app-5', subject: 'Next steps in your application', sender: 'Talent team · Lumen Tech', receivedAt: at(1, 14), body: 'Thank you for your interest in the Junior Python Developer role. We would like to discuss the next steps with you.\n\nThis is a demonstration email, not an actual employer message.', read: false },
];
export const initialProfile: Profile = {name:'', email:'', phone:'', location:'', degree:'', graduationYear:'', experience:'', linkedin:'', github:'', portfolio:'', resumeName:''};
export const initialSettings: Settings = {roles:'Data Analyst, Software Developer', jobType:'Any', workMode:'Any', dailyLimit:25, collectionScheduled:true, collectionTime:'10:00', applicationScheduled:false, applicationTime:'14:00'};
