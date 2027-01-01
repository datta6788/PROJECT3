import { useEffect, useState } from 'react';
import { Button, Card } from './ui';

type Filters = {
  location:string; minimum_salary:number; radius:string;
  scheduled:boolean; start_time:string; stop_time:string; interval_minutes:number; max_pages:number;
};
type Run = {id:string; started:string; outcome?:string; requests:number; added:number; updated:number; skipped:number};
type Status = {settings:Filters; configured:boolean; running:boolean; requests:number; remaining:number; limit:number; timezone:string; runs:Run[]; run?:Run};

async function request(path:string, method='GET', body?:unknown) {
  const response = await fetch('/api/v1/collection'+path, {
    method, headers:body ? {'Content-Type':'application/json'} : undefined,
    body:body ? JSON.stringify(body) : undefined, signal:AbortSignal.timeout(15000),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail==='string' ? data.detail : 'Check collection settings and try again.');
  return data;
}

export function Collection() {
  const [status,setStatus]=useState<Status|null>(null);
  const [draft,setDraft]=useState<Filters|null>(null);
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  useEffect(()=>{
    let active=true;
    const refresh=async()=>{
      try { const data:Status=await request(''); if(active){setStatus(data);setDraft(value=>value??data.settings);} }
      catch {if(active)setError('Could not load collection status.');}
    };
    void refresh();
    const timer=setInterval(()=>void refresh(),5000);
    return ()=>{active=false;clearInterval(timer);};
  },[]);
  async function act(path:string, method='POST', body?:unknown) {
    setBusy(true);setError('');
    try {await request(path,method,body);const data:Status=await request('');setStatus(data);if(path==='/stop')setDraft(data.settings);}
    catch(e){setError(e instanceof Error?e.message:'Collection request failed.');}
    finally{setBusy(false);}
  }
  if(!status||!draft)return <Card><h2>Job collection</h2><p role="status">{error||'Loading collection settings…'}</p></Card>;
  const dirty=(Object.keys(draft) as (keyof Filters)[]).some(key=>draft[key]!==status.settings[key]);
  return <Card className="form-card">
    <h2>Jooble India collection</h2>
    <p>{status.requests} / {status.limit} requests today · {status.remaining} remaining · resets at midnight UTC</p>
    <p>{status.configured?'API key configured':'Add WYJ_JOOBLE_API_KEY to the backend environment.'} · {status.running?'Collecting jobs':'Idle'}</p>
    <p className="muted">Each run uses the latest saved Target roles / keywords from Job preferences. Save your preferences before starting. Salary is Jooble’s minimum threshold. Descriptions contain provider snippets. Job type uses your saved preferences. Set work mode to Any because Jooble does not supply a structured work mode.</p>
    <div className="field-grid">
      <label className="field"><span>Location</span><input value={draft.location} maxLength={200} onChange={e=>setDraft({...draft,location:e.target.value})}/></label>
      <label className="field"><span>Minimum salary threshold</span><input type="number" min="0" value={draft.minimum_salary} onChange={e=>setDraft({...draft,minimum_salary:e.target.valueAsNumber})}/></label>
      <label className="field"><span>Search radius (km)</span><select value={draft.radius} onChange={e=>setDraft({...draft,radius:e.target.value})}>{['0','4','8','16','26','40','80'].map(v=><option key={v}>{v}</option>)}</select></label>
      <label className="checkbox-field"><input type="checkbox" checked={draft.scheduled} onChange={e=>setDraft({...draft,scheduled:e.target.checked})}/>Automatic collection</label>
      {(['start_time','stop_time'] as const).map(key=><label className="field" key={key}><span>{key==='start_time'?'Start time':'Stop time'} ({status.timezone})</span><input type="time" value={draft[key]} onChange={e=>setDraft({...draft,[key]:e.target.value})}/></label>)}
      <label className="field"><span>Repeat every (minutes)</span><input type="number" min="5" max="1440" value={draft.interval_minutes} onChange={e=>setDraft({...draft,interval_minutes:e.target.valueAsNumber})}/></label>
      <label className="field"><span>Maximum pages per run</span><input type="number" min="1" max="10" value={draft.max_pages} onChange={e=>setDraft({...draft,max_pages:e.target.valueAsNumber})}/></label>
    </div>
    <div className="modal-actions">
      <Button disabled={busy} onClick={()=>void act('/settings','PUT',draft)}>Save collection settings</Button>
      <Button disabled={busy||dirty||status.running||!status.configured||status.remaining===0} onClick={()=>void act('/start')}>Start collection</Button>
      <Button variant="secondary" disabled={busy} onClick={()=>void act('/stop')}>Stop and pause schedule</Button>
    </div>
    <p className="muted">Automatic runs require the backend to remain running. Stop takes effect after an in-flight request finishes. Refresh the workspace to see newly collected jobs.</p>
    {error&&<p role="alert" className="form-error">{error}</p>}
    <h3>Recent runs</h3>
    {status.runs.slice(0,5).map(run=><p key={run.id}>{new Date(run.started).toLocaleString()} — {run.outcome} · {run.requests} requests · {run.added} added · {run.updated} updated · {run.skipped} skipped</p>)}
  </Card>;
}
