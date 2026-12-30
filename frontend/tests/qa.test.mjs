import test from 'node:test';
import assert from 'node:assert/strict';
import {
  dayKey, dailyStats, filterJobs, filterApplications, responseRows,
  addApplication, resolveAnswer, approveApplication,
  isResumeFilename, normalizeProfile, validateProfile, validateSettings,
} from '../src/domain.mjs';

const today = new Date(2026, 11, 25, 12);
const yesterday = new Date(2026, 11, 24, 12);
const iso = today.toISOString(), past = yesterday.toISOString();
const jobs = [
  {id:'j1',title:'Data Analyst',company:'Northstar',location:'Hyderabad',skills:['Python','SQL'],collectedAt:iso},
  {id:'j2',title:'Backend Developer',company:'Cedar Labs',location:'Bengaluru',skills:['Python','FastAPI'],collectedAt:past},
  {id:'j3',title:'Frontend Developer',company:'Orbit',location:'Hyderabad',skills:['React'],collectedAt:iso},
  {id:'j4',title:'Designer',company:'Maple',location:'Pune',skills:['Figma'],collectedAt:past},
];
const applications = [
  {id:'a1',jobId:'j1',status:'applied',createdAt:past,appliedAt:iso},
  {id:'a2',jobId:'j2',status:'pending',createdAt:iso,missingQuestion:'Start date?'},
  {id:'a3',jobId:'j3',status:'ready',createdAt:iso},
  {id:'a4',jobId:'j4',status:'applied',createdAt:past,appliedAt:past},
];
const responses = [
  {id:'r1',applicationId:'a1',subject:'Acknowledgement',sender:'Recruitment',read:true,receivedAt:past},
  {id:'r2',applicationId:'a1',subject:'Interview invitation',sender:'HR Team',read:false,receivedAt:iso},
  {id:'r3',applicationId:'a2',subject:'Unexpected fixture',sender:'HR Team',read:false,receivedAt:past},
];
const emptyProfile = {name:'',email:'',phone:'',location:'',degree:'',graduationYear:'',experience:'',linkedin:'',github:'',portfolio:'',resumeName:''};
const validSettings = {roles:'Python',jobType:'Any',workMode:'Any',dailyLimit:25,collectionScheduled:true,collectionTime:'10:00',applicationScheduled:false,applicationTime:''};
const ids = values => values.map(value => value.id);

test('dashboard ignores old unread responses but counts all responses received today', () => {
  const result = dailyStats(jobs, applications, [...responses, {receivedAt:iso,read:true}], today);
  assert.deepEqual(result,{jobs:2,applied:1,pending:2,newResponses:1,todaysResponses:2});
});

test('job search is case-insensitive and ignores extra whitespace', () => {
  assert.deepEqual(ids(filterJobs(jobs, '  DATA   analyst ')), ['j1']);
  assert.deepEqual(ids(filterJobs(jobs, 'python')), ['j1','j2']);
  assert.deepEqual(ids(filterJobs(jobs, '  ')), ids(jobs));
});

test('job search and stable collection date combine, including empty results', () => {
  assert.deepEqual(ids(filterJobs(jobs, 'python', dayKey(today))), ['j1']);
  assert.deepEqual(ids(filterJobs(jobs, '', dayKey(yesterday))), ['j2','j4']);
  assert.deepEqual(filterJobs(jobs, 'not-present'), []);
});

test('applications filter by each status and search by company/title', () => {
  assert.deepEqual(ids(filterApplications(applications,jobs,'','Completed')), ['a1','a4']);
  assert.deepEqual(ids(filterApplications(applications,jobs,'','Pending')), ['a2']);
  assert.deepEqual(ids(filterApplications(applications,jobs,'','Ready for review')), ['a3']);
  assert.deepEqual(ids(filterApplications(applications,jobs,'  CEDAR   labs ','Pending')), ['a2']);
  assert.deepEqual(filterApplications(applications,jobs,'Cedar','Completed'), []);
});

test('every email for a completed application is reachable; pending applications are excluded', () => {
  const rows = responseRows(applications,jobs,responses);
  assert.deepEqual(rows.map(row => row.response?.id ?? row.application.id), ['r2','r1','a4']);
  assert.deepEqual(responseRows(applications,jobs,responses,'','Received').map(row=>row.response.id), ['r2','r1']);
  assert.deepEqual(responseRows(applications,jobs,responses,'','Awaiting response').map(row=>row.application.id), ['a4']);
});

test('response search matches all email subjects and senders, and combines with status filters', () => {
  assert.deepEqual(responseRows(applications,jobs,responses,'  INTERVIEW  invitation ').map(row=>row.response.id), ['r2']);
  assert.deepEqual(responseRows(applications,jobs,responses,'hr team','Received').map(row=>row.response.id), ['r2']);
  assert.deepEqual(responseRows(applications,jobs,responses,'interview','Awaiting response'), []);
});

test('new application has to be ready, refer to a known job, and cannot duplicate a job or ID', () => {
  const candidate={id:'new',jobId:'j1',status:'ready'};
  const first=addApplication([],candidate,jobs);
  assert.deepEqual(first,[candidate]);
  assert.equal(addApplication(first,{...candidate,id:'other'},jobs),first);
  assert.equal(addApplication(first,{...candidate,jobId:'j2'},jobs),first);
  assert.equal(addApplication(first,{id:'missing',jobId:'unknown',status:'ready'},jobs),first);
  assert.equal(addApplication(first,{id:'applied',jobId:'j2',status:'applied'},jobs),first);
});

test('missing answer must be saved before approval, exactly true confirmation is required, and repeat approval is a no-op', () => {
  const pending=applications[1];
  assert.equal(approveApplication(pending,true,today),pending);
  assert.equal(resolveAnswer(pending,'  '),pending);
  const ready=resolveAnswer(pending,'  Available now  ');
  assert.equal(ready.answer,'Available now');
  assert.equal(ready.status,'ready');
  assert.equal(ready.appliedAt,undefined);
  assert.equal(approveApplication(ready,false,today),ready);
  assert.equal(approveApplication(ready,'true',today),ready);
  const completed=approveApplication(ready,true,today);
  assert.equal(completed.status,'approved');
  assert.equal(completed.approvedAt,iso);
  assert.equal(completed.appliedAt,null);
  assert.equal(approveApplication(completed,true,yesterday),completed);
  assert.equal(resolveAnswer(ready,'changed answer'),ready);
});

test('profile drafts may be incomplete; supplied values are trimmed and validated', () => {
  assert.equal(validateProfile(emptyProfile),null);
  const normal=normalizeProfile({...emptyProfile,name:'  Example User  ',email:' example@example.com ',graduationYear:' 2027 ',portfolio:' https://example.com '});
  assert.equal(normal.name,'Example User');
  assert.equal(normal.email,'example@example.com');
  assert.equal(validateProfile(normal),null);
});

test('profile rejects malformed email, graduation year and non-web professional links', () => {
  assert.match(validateProfile({...emptyProfile,email:'not-an-email'}),/email/i);
  assert.match(validateProfile({...emptyProfile,graduationYear:'27'}),/year/i);
  assert.match(validateProfile({...emptyProfile,linkedin:'javascript:alert(1)'}),/HTTP/i);
  assert.match(validateProfile({...emptyProfile,github:'github.com/example'}),/HTTP/i);
});

test('resume filename validation supports PDF and Word files but not executable or misleading extensions', () => {
  for (const name of ['Resume.pdf','Resume.DOC','Resume.docx']) assert.equal(isResumeFilename(name),true);
  for (const name of ['Resume.exe','Resume.pdf.exe','Resume.png','']) assert.equal(isResumeFilename(name),false);
  assert.match(validateProfile({...emptyProfile,resumeName:'Resume.exe'}),/PDF or Word/);
});

test('settings enforce integer limit from 1 to 1000 inclusively', () => {
  for(const dailyLimit of [1,25,1000]) assert.equal(validateSettings({...validSettings,dailyLimit}),null);
  for(const dailyLimit of [0,-1,1001,1.5,NaN,Infinity,'25']) assert.match(validateSettings({...validSettings,dailyLimit}),/collection limit/);
});

test('only enabled schedules require a valid time', () => {
  assert.equal(validateSettings(validSettings),null);
  for(const collectionTime of ['', '24:00','12:60','9:00']) assert.match(validateSettings({...validSettings,collectionTime}),/collection activation time/);
  assert.match(validateSettings({...validSettings,applicationScheduled:true,applicationTime:''}),/application activation time/);
  assert.equal(validateSettings({...validSettings,applicationScheduled:true,applicationTime:'00:00'}),null);
  assert.equal(validateSettings({...validSettings,collectionScheduled:false,collectionTime:''}),null);
});
