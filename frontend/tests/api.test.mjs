import test from 'node:test';
import assert from 'node:assert/strict';
import { createApi, loadWorkspace, changedFields, ApiError } from '../src/api.mjs';

const json=(value,status=200)=>new Response(JSON.stringify(value),{status,headers:{'content-type':'application/json'}});

test('client follows server pagination beyond the initial page',async()=>{
  const paths=[];
  const client=createApi(async path=>{
    paths.push(path);
    const offset=Number(new URL(path,'http://local').searchParams.get('offset'));
    return json({items:Array.from({length:offset?1:200},(_,i)=>({id:String(offset+i)})),total:201,limit:200,offset});
  });
  const result=await client.jobs();
  assert.equal(result.items.length,201);
  assert.equal(result.items[200].id,'200');
  assert.deepEqual(paths,['/api/v1/jobs?limit=200&offset=0','/api/v1/jobs?limit=200&offset=200']);
});

test('client rejects incomplete pagination',async()=>{
  const client=createApi(async()=>json({items:[],total:3,limit:200,offset:0}));
  await assert.rejects(client.jobs(),/incomplete page/);
});

test('approval sends exact review token and explicit true, never submits',async()=>{
  const calls=[];
  const client=createApi(async(path,init)=>{calls.push({path,method:init.method,body:JSON.parse(init.body)});return json({application:{status:'approved',appliedAt:null}});});
  const token='a'.repeat(64);
  assert.throws(()=>client.approve('app-1',token,false),ApiError);
  assert.throws(()=>client.approve('app-1','missing',true),ApiError);
  const result=await client.approve('app-1',token,true);
  assert.deepEqual(calls,[{path:'/api/v1/applications/app-1/approve',method:'POST',body:{confirmed:true,reviewToken:token}}]);
  assert.equal(result.application.appliedAt,null);
});

test('validation error and conflict remain visible to callers',async()=>{
  const validation=createApi(async()=>json({detail:[{loc:['body','dailyLimit'],msg:'Invalid limit'}]},422));
  await assert.rejects(validation.saveSettings({dailyLimit:0}),{status:422,message:'dailyLimit: Invalid limit'});
  const conflict=createApi(async()=>json({detail:'Review content has changed.'},409));
  await assert.rejects(conflict.approve('a','b'.repeat(64),true),{status:409,message:'Review content has changed.'});
});

test('network failure never fabricates a successful mutation or mock workspace',async()=>{
  const client=createApi(async()=>{throw new TypeError('failed to fetch');});
  await assert.rejects(client.prepare('j'),/Check the current server state/);
  await assert.rejects(loadWorkspace(client),/Cannot reach the backend/);
});

test('changed fields preserve unsupplied settings and profile values',()=>{
  assert.deepEqual(changedFields({name:'A',email:'a@test'},{name:'B',email:'a@test'}),{name:'B'});
  assert.deepEqual(changedFields({roles:'Python',dailyLimit:25},{roles:'Python',dailyLimit:25}),{});
});
