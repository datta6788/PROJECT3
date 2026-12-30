import test from 'node:test';
import assert from 'node:assert/strict';
import { QueryObserver, focusManager } from '@tanstack/react-query';
import { ApiError } from '../src/api.mjs';
import {
  createWorkspaceQueryClient, workspaceKey, workspaceQueryOptions,
  workspaceStaleTime, workspaceMutationOptions, refreshWorkspace,
} from '../src/query.mjs';

function setup(t) {
  const cache=createWorkspaceQueryClient();
  // Use the production retry policy, but omit its actual delay in unit tests.
  cache.setDefaultOptions({...cache.getDefaultOptions(),queries:{...cache.getDefaultOptions().queries,retryDelay:0}});
  t.after(()=>cache.clear());
  const server={name:'Initial demo',dailyLimit:25,readError:null};
  const counts={};
  const read=(key,value)=>async()=>{
    counts[key]=(counts[key]??0)+1;
    if(key==='health'&&server.readError)throw server.readError;
    return structuredClone(value());
  };
  const api={
    health:read('health',()=>({status:'healthy',mode:'demo',storage:'memory'})),
    dashboard:read('dashboard',()=>({day:'2026-12-27',timezone:'Asia/Kolkata',jobs:0,applied:0,pending:0,newResponses:0,todaysResponses:0})),
    jobs:read('jobs',()=>({items:[],total:0,limit:200,offset:0})),
    applications:read('applications',()=>({items:[],total:0,limit:200,offset:0,summary:{applied:0,pending:0,approved:0,ready:0}})),
    responses:read('responses',()=>({items:[],total:0,limit:200,offset:0,summary:{newResponses:0,received:0,awaiting:0}})),
    profile:read('profile',()=>({name:server.name})),
    settings:read('settings',()=>({dailyLimit:server.dailyLimit})),
    engines:read('engines',()=>[]),
  };
  const options=workspaceQueryOptions(api);
  const write=operation=>cache.getMutationCache().build(cache,workspaceMutationOptions(cache,api)).execute({operation});
  return {cache,api,server,counts,options,write};
}

test('TanStack deduplicates simultaneous reads and reuses fresh cached data',async t=>{
  const {cache,counts,options}=setup(t);
  const [first,second]=await Promise.all([cache.fetchQuery(options),cache.fetchQuery(options)]);
  assert.deepEqual(first,second);
  assert.equal(counts.health,1);
  assert.equal(counts.profile,1);
  assert.deepEqual(await cache.fetchQuery(options),first);
  assert.equal(counts.health,1);
  assert.equal(cache.getDefaultOptions().queries.staleTime,workspaceStaleTime);
  assert.equal(cache.getDefaultOptions().queries.refetchOnReconnect,true);
});

test('manual refresh invalidates fresh cache and retrieves a new server snapshot',async t=>{
  const {cache,api,server,counts,options}=setup(t);
  await cache.fetchQuery(options);
  server.name='Refreshed demo';
  assert.equal(await refreshWorkspace(cache,api),true);
  assert.equal(counts.health,2);
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Refreshed demo');
});

test('successful mutation waits for server refresh without optimistic data',async t=>{
  const {cache,server,counts,options,write}=setup(t);
  await cache.fetchQuery(options);
  const saved=await write(async()=>{
    assert.equal(cache.getQueryData(workspaceKey).profile.name,'Initial demo');
    server.name='Saved demo';
    return {name:server.name};
  });
  assert.equal(saved.name,'Saved demo');
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Saved demo');
  assert.equal(counts.health,2);
});

test('a successful write remains successful if the follow-up read fails',async t=>{
  const {cache,server,options,write}=setup(t);
  await cache.fetchQuery(options);
  let writes=0;
  const result=await write(async()=>{
    writes++;
    server.name='Saved but offline';
    server.readError=new ApiError('Unavailable',503);
    return {name:server.name};
  });
  assert.equal(writes,1);
  assert.equal(result.name,'Saved but offline');
  assert.equal(cache.getQueryState(workspaceKey).status,'error');
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Initial demo');
});

test('write errors are not retried, and an uncertain result triggers read-only reconciliation',async t=>{
  const {cache,server,options,counts,write}=setup(t);
  await cache.fetchQuery(options);
  let writes=0;
  await assert.rejects(write(async()=>{
    writes++;
    server.name='Server changed before connection failed';
    throw new ApiError('Connection lost after request',0);
  }),{status:0});
  assert.equal(writes,1);
  assert.equal(counts.health,2);
  assert.equal(cache.getQueryData(workspaceKey).profile.name,server.name);
  await assert.rejects(write(async()=>{writes++;throw new ApiError('Invalid value',422);}),{status:422});
  assert.equal(writes,2);
  assert.equal(counts.health,2);
  assert.equal(cache.getDefaultOptions().mutations.retry,false);
  assert.equal(cache.getDefaultOptions().mutations.networkMode,'always');
});

test('stale review conflict reconciles the shared cache, never retries approval',async t=>{
  const {cache,server,options,counts,write}=setup(t);
  await cache.fetchQuery(options);
  let attempts=0;
  server.name='Updated from another tab';
  await assert.rejects(write(async()=>{attempts++;throw new ApiError('Review changed',409);}),{status:409});
  assert.equal(attempts,1);
  assert.equal(counts.profile,2);
  assert.equal(cache.getQueryData(workspaceKey).profile.name,server.name);
});

test('temporary read failures retry once and a failed refresh retains its error and data',async t=>{
  const {cache,api,server,counts,options}=setup(t);
  await cache.fetchQuery(options);
  server.readError=new ApiError('Backend unavailable',503);
  assert.equal(await refreshWorkspace(cache,api),false);
  assert.equal(counts.health,3);
  assert.equal(cache.getQueryState(workspaceKey).status,'error');
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Initial demo');
  server.readError=null;
  assert.equal(await refreshWorkspace(cache,api),true);
  assert.equal(cache.getQueryState(workspaceKey).status,'success');
});

test('initial failed query never invents a workspace, and client errors are not retried',async t=>{
  const {cache,server,counts,options}=setup(t);
  server.readError=new ApiError('Invalid request',422);
  await assert.rejects(cache.fetchQuery(options),{status:422});
  assert.equal(counts.health,1);
  assert.equal(cache.getQueryData(workspaceKey),undefined);
});

test('refresh cancels obsolete read and does not let it replace the new data',async t=>{
  const {cache,api,server,options}=setup(t);
  const original=api.profile;
  let aborted=false,started=false;
  api.profile=signal=>new Promise((resolve,reject)=>{
    started=true;
    signal.addEventListener('abort',()=>{aborted=true;reject(new Error('Cancelled'));},{once:true});
  });
  const first=cache.fetchQuery(options).catch(error=>error);
  assert.equal(started,true);
  api.profile=original;
  server.name='Newest snapshot';
  assert.equal(await refreshWorkspace(cache,api),true);
  await first;
  assert.equal(aborted,true);
  assert.equal(cache.getQueryData(workspaceKey).profile.name,'Newest snapshot');
});

test('stale active query refetches when window focus returns', {timeout:5000}, async t=>{
  const {cache,server,options}=setup(t);
  cache.mount();
  t.after(()=>{cache.unmount();focusManager.setFocused(undefined);});
  await cache.fetchQuery(options);
  const observer=new QueryObserver(cache,{...options,staleTime:0,refetchOnMount:false});
  let resolveUpdated;
  const updated=new Promise(resolve=>{resolveUpdated=resolve;});
  const unsubscribe=observer.subscribe(result=>{
    if(result.data?.profile.name==='Changed during inactivity'&&!result.isFetching)resolveUpdated();
  });
  t.after(unsubscribe);
  focusManager.setFocused(false);
  server.name='Changed during inactivity';
  focusManager.setFocused(true);
  await updated;
  assert.equal(cache.getQueryData(workspaceKey).profile.name,server.name);
});
