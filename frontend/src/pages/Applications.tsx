import { useEffect, useRef, useState } from 'react';
import { CheckCircle2, Clock3, FileText, AlertCircle } from 'lucide-react';
import { useStore } from '../store';
import { Badge, Button, Card, Empty, Modal, PageHeader, SearchInput, SelectField, dateLabel, statusLabel, statusTone } from '../components/ui';
import { filterApplications } from '../domain.mjs';
import { errorMessage } from '../api.mjs';
import type { ApplicationDetail, Profile } from '../types';

const profileFields: [keyof Profile,string][] = [
 ['name','Applicant'],['email','Email'],['phone','Phone'],['location','Location'],
 ['degree','Degree'],['graduationYear','Graduation year'],['experience','Experience'],
 ['linkedin','LinkedIn'],['github','GitHub'],['portfolio','Portfolio'],['resumeName','Resume filename'],
];

export function Applications(){
 const {jobs,applications,applicationSummary,dashboard,getApplication,provideAnswer,approve,canWrite}=useStore();
 const [filter,setFilter]=useState('All statuses'),[search,setSearch]=useState('');
 const [selected,setSelected]=useState<string|null>(null),[detail,setDetail]=useState<ApplicationDetail|null>(null);
 const [answer,setAnswer]=useState(''),[confirmed,setConfirmed]=useState(false),[error,setError]=useState(''),[reviewLoading,setReviewLoading]=useState(false);
 const controller=useRef<AbortController|null>(null);const selectedRef=useRef<string|null>(null);
 useEffect(()=>()=>controller.current?.abort(),[]);
 async function open(id:string){
   controller.current?.abort();
   const request=new AbortController();
   controller.current=request;
   selectedRef.current=id;setSelected(id);setDetail(null);setAnswer('');setConfirmed(false);setError('');setReviewLoading(true);
   try {const response=await getApplication(id,request.signal);if(!request.signal.aborted){setDetail(response);setAnswer(response.application.answer??'');}}
   catch(e){if(!request.signal.aborted)setError(errorMessage(e));}
   finally{if(!request.signal.aborted)setReviewLoading(false);}
 }
 function close(){selectedRef.current=null;controller.current?.abort();setSelected(null);setConfirmed(false);setDetail(null);}
 const rows=filterApplications(applications,jobs,search,filter);
 const current=detail?.application,job=detail?.job;
 return <>
   <PageHeader title="Applications" description="Track completed applications, resolve missing details and review before submission."/>
   <div className="summary-grid application-summary">
     <Card className="summary-card"><CheckCircle2 size={22}/><div><span>Completed</span><strong>{applicationSummary.applied}</strong></div></Card>
     <Card className="summary-card"><AlertCircle size={22}/><div><span>Pending input</span><strong>{applicationSummary.pending}</strong></div></Card>
     <Card className="summary-card"><FileText size={22}/><div><span>Ready for review</span><strong>{applicationSummary.ready}</strong></div></Card>
     <Card className="summary-card"><CheckCircle2 size={22}/><div><span>Approved, not submitted</span><strong>{applicationSummary.approved}</strong></div></Card>
   </div>
   <div className="toolbar"><SearchInput value={search} onChange={setSearch} placeholder="Search applications"/><SelectField value={filter} onChange={setFilter} label="Application status" options={['All statuses','Completed','Pending','Ready for review','Approved']}/><span className="muted count-label">{rows.length} applications</span></div>
   <Card className="list-card">{rows.length===0?<Empty detail="No applications match these filters."/>:rows.map(app=>{
     const j=jobs.find(x=>x.id===app.jobId);
     return <div className="application-row" key={app.id}><div className="company-mark">{j?.company[0]??'J'}</div><div className="job-info"><h3>{j?.title??'Job unavailable'}</h3><p>{j?.company} · {dateLabel(app.createdAt,dashboard.timezone,dashboard.day)}</p>{app.status==='pending'&&<p className="pending-reason"><Clock3 size={14}/>{app.missingQuestion}</p>}</div><div className="application-actions"><Badge tone={statusTone(app.status)}>{statusLabel(app.status)}</Badge><Button variant={app.status==='applied'||app.status==='approved'?'secondary':'primary'} onClick={()=>void open(app.id)}>{app.status==='pending'?'Provide details':app.status==='ready'?'Review':'View details'}</Button></div></div>;
   })}</Card>
   {selected&&<Modal title={current?.status==='pending'?'Complete missing information':current?.status==='ready'?'Review application':'Application details'} onClose={close}>
     {reviewLoading&&<p role="status">Loading the current review from the backend…</p>}
     {error&&<div><p role="alert" className="form-error">{error}</p><Button variant="secondary" disabled={!canWrite} onClick={()=>void open(selected)}>Reload review</Button></div>}
     {detail&&current&&job&&<>
       <p className="modal-subtitle">{job.title} · {job.company}</p><Badge tone={statusTone(current.status)}>{statusLabel(current.status)}</Badge>
       {current.status==='pending'?<form className="stack-form" onSubmit={async e=>{
         e.preventDefault();setError('');setConfirmed(false);
         try{const result=await provideAnswer(current.id,answer);if(selectedRef.current===current.id){setDetail(result);setAnswer(result.application.answer??'');}}
         catch(e){if(selectedRef.current===current.id)setError(errorMessage(e));}
       }}><label className="field"><span>{current.missingQuestion}</span><textarea required maxLength={5000} value={answer} onChange={e=>setAnswer(e.target.value)} placeholder="Enter the requested information" rows={4}/></label><Button disabled={!answer.trim()||!canWrite} type="submit">Save and continue to review</Button></form>:<>
         <h3>Applicant information</h3><div className="detail-grid review-grid">{profileFields.map(([key,label])=><div key={key}><span>{label}</span><strong>{detail.profile[key]||'Not provided'}</strong></div>)}</div>
         <h3>Job information</h3><div className="detail-grid review-grid">
           {([['Title',job.title],['Company',job.company],['Location',job.location],['Employment',job.type],['Work mode',job.workMode],['Salary',job.salary],['Experience',job.experience],['Source',job.source],['Collected',job.collectedAt],['Listing URL',job.applicationUrl],['Skills',job.skills.join(', ')]]).map(([label,value])=><div key={label}><span>{label}</span><strong>{value||'Not provided'}</strong></div>)}
         </div><p className="body-copy">{job.description}</p>
         {current.missingQuestion&&<div className="detail-grid review-grid"><div><span>{current.missingQuestion}</span><strong>{current.answer||'Not provided'}</strong></div></div>}
         {current.status==='ready'?<div className="stack-form">
           <div className="info-box"><AlertCircle size={18}/><p>Demo only. Approval records the reviewed information in the backend. It does not submit an application to an employer.</p></div>
           <label className="checkbox-field"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)} disabled={!canWrite||!!error}/>I have reviewed these details and approve this demo application.</label>
           <Button disabled={!confirmed||!canWrite||!detail.reviewToken||!!error} onClick={async()=>{
             if(!detail.reviewToken)return;
             try{const result=await approve(current.id,detail.reviewToken,confirmed);if(selectedRef.current===current.id){setConfirmed(false);setDetail(result);}}
             catch(e){if(selectedRef.current===current.id){setConfirmed(false);setError(errorMessage(e));}}
           }}>Approve demo application</Button>
         </div>:<p className="body-copy">{current.status==='approved'?'Approval recorded. This application has not been submitted.': 'Historical fictional completed application.'}</p>}
       </>}
     </>}
   </Modal>}
 </>;
}
