import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { once } from 'node:events';
import { fileURLToPath } from 'node:url';
import { createApi } from '../src/api.mjs';
import { createWorkspaceQueryClient, workspaceKey, workspaceMutationOptions, workspaceQueryOptions } from '../src/query.mjs';

const backend=fileURLToPath(new URL('../../backend/',import.meta.url));

// Actual front-end request methods sent into actual FastAPI via HTTPX ASGI.
// This is a cross-language API contract test, not a browser or live DB test.
test('frontend REST client and TanStack Query drive the real FastAPI demo end to end', {timeout:30000}, async t=>{
  const child=spawn(process.env.WYJ_TEST_PYTHON||'python',['-u','-c',"import runpy;runpy.run_path('tests/frontend_bridge.py',run_name='__main__')"],{cwd:backend,stdio:['pipe','pipe','pipe']});
  let next=0, stderr='';
  const pending=new Map();
  child.stderr.on('data',chunk=>{stderr+=chunk;});
  const lines=createInterface({input:child.stdout});
  lines.on('line',line=>{
    try{
      const result=JSON.parse(line);
      const entry=pending.get(result.id);
      if(entry){pending.delete(result.id);entry.resolve(new Response(result.body,{status:result.status}));}
    }catch(e){for(const entry of pending.values())entry.reject(e);pending.clear();}
  });
  function fail(error){for(const entry of pending.values())entry.reject(error);pending.clear();}
  child.on('error',fail);
  child.on('exit',code=>fail(new Error('Backend bridge exited '+code+': '+stderr)));
  t.after(async()=>{child.stdin.end();lines.close();if(child.exitCode===null){const exited=once(child,'exit');child.kill();await exited;}});
  const client=createApi((path,init)=>new Promise((resolve,reject)=>{
    const id=++next;pending.set(id,{resolve,reject});
    if(init.signal.aborted){pending.delete(id);reject(init.signal.reason);return;}
    init.signal.addEventListener('abort',()=>{if(pending.delete(id))reject(init.signal.reason);},{once:true});
    child.stdin.write(JSON.stringify({id,path,method:init.method,body:init.body,headers:init.headers})+'\n');
  }));
  const cache=createWorkspaceQueryClient();
  t.after(()=>cache.clear());
  const options=workspaceQueryOptions(client);
  const write=operation=>cache.getMutationCache().build(cache,workspaceMutationOptions(cache,client)).execute({operation});
  const initial=await cache.fetchQuery(options);
  // Fresh cached data is reused without sending an additional API request.
  const requests=next;
  assert.deepEqual(await cache.fetchQuery(options),initial);
  assert.equal(next,requests);
  assert.equal(initial.jobs.length,10);
  assert.equal(initial.applications.length,6);
  assert.equal(initial.responses.length,2);
  assert.equal(initial.dashboard.applied,1);
  assert.equal(initial.health.storage,'memory');
  assert.ok(initial.engines.every(engine=>!engine.running&&engine.status==='not_connected'));
  const profile=await write(()=>client.saveProfile({name:'Integration Demo'}));
  assert.equal(profile.name,'Integration Demo');
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Integration Demo');
  const settings=await write(()=>client.saveSettings({dailyLimit:42}));
  assert.equal(settings.dailyLimit,42);
  await assert.rejects(write(()=>client.saveSettings({dailyLimit:0})),{status:422});
  const prepared=await write(()=>client.prepare('job-5'));
  assert.equal(prepared.application.status,'ready');
  await assert.rejects(write(()=>client.prepare('job-5')),{status:409});
  const pendingReview=await client.application('app-2');
  assert.equal(pendingReview.reviewToken,null);
  const ready=await write(()=>client.answer('app-2','Demo answer'));
  assert.equal(ready.application.status,'ready');
  await client.saveProfile({name:'Updated Demo'});
  await assert.rejects(write(()=>client.approve('app-2',ready.reviewToken,true)),{status:409});
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Updated Demo');
  const latest=await client.application('app-2');
  const approved=await write(()=>client.approve('app-2',latest.reviewToken,true));
  assert.equal(approved.application.status,'approved');
  assert.equal(approved.application.appliedAt,null);
  assert.equal(approved.approval.snapshot.profile.name,'Updated Demo');
  await write(()=>client.saveProfile({name:'Changed after approval'}));
  assert.equal((await client.application('app-2')).profile.name,'Updated Demo');
  await write(()=>client.markRead('mail-1'));
  const refreshed=cache.getQueryData(workspaceKey);
  assert.equal(refreshed.profile.name,'Changed after approval');
  assert.equal(refreshed.settings.dailyLimit,42);
  assert.equal(refreshed.applications.length,7);
  assert.equal(refreshed.applicationSummary.approved,1);
  assert.equal(refreshed.dashboard.applied,1);
  assert.equal(refreshed.responseSummary.newResponses,1);
  assert.equal(refreshed.dashboard.newResponses,0);
});
