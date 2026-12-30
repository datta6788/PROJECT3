/** Native loopback smoke test of the actual Vite proxy and a fresh FastAPI app. */
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';
import { once } from 'node:events';
import { createServer } from 'vite';
import { createApi } from '../src/api.mjs';
import { createWorkspaceQueryClient, workspaceKey, workspaceMutationOptions, workspaceQueryOptions } from '../src/query.mjs';
const backend=fileURLToPath(new URL('../../backend/',import.meta.url));
const frontend=fileURLToPath(new URL('../',import.meta.url));
const code=[
  'import socket, uvicorn',
  'from app.main import create_app',
  'from app.core.config import AppConfig',
  'sock=socket.socket(); sock.bind(("127.0.0.1",0)); sock.listen(128)',
  'print("WYJ_TEST_PORT="+str(sock.getsockname()[1]),flush=True)',
  'uvicorn.Server(uvicorn.Config(create_app(config=AppConfig(storage="memory")),log_level="warning")).run(sockets=[sock])'
].join('\n');
const child=spawn(process.env.WYJ_TEST_PYTHON||'python',['-u','-c',code],{cwd:backend,stdio:['ignore','pipe','pipe']});
let server; const cache=createWorkspaceQueryClient();
let childError='';
child.stderr.on('data',chunk=>{childError+=chunk;});
const lines=createInterface({input:child.stdout});
const portReady=new Promise((resolve,reject)=>{
  const timeout=setTimeout(()=>reject(new Error('Timed out starting native API: '+childError)),10000);
  child.on('error',error=>{clearTimeout(timeout);reject(error);});
  child.on('exit',code=>{clearTimeout(timeout);reject(new Error('Native API exited '+code+': '+childError));});
  lines.on('line',line=>{const match=/^WYJ_TEST_PORT=(\d+)$/.exec(line);if(match){clearTimeout(timeout);resolve(Number(match[1]));}});
});
try {
  const backendPort=await portReady;
  process.env.WYJ_API_PROXY_TARGET='http://127.0.0.1:'+backendPort;
  process.chdir(frontend);
  server=await createServer({server:{host:'127.0.0.1',port:0,strictPort:true,watch:null,hmr:false},logLevel:'silent'});
  await server.listen();
  const address=server.httpServer.address();
  if(!address||typeof address==='string')throw new Error('No frontend listening port');
  const api=createApi((path,options)=>fetch('http://127.0.0.1:'+address.port+path,options));
  const workspace=await cache.fetchQuery(workspaceQueryOptions(api));
  if(workspace.health.storage!=='memory'||workspace.jobs.length!==10)throw new Error('Unexpected test workspace');
  const saved=await cache.getMutationCache().build(cache,workspaceMutationOptions(cache,api)).execute({operation:()=>api.saveProfile({name:'Loopback Proxy Demo'})});
  if(saved.name!=='Loopback Proxy Demo'||cache.getQueryData(workspaceKey).profile.name!==saved.name||(await api.profile()).name!==saved.name)throw new Error('Proxy mutation failed');
  console.log('TanStack Query -> Vite proxy -> FastAPI HTTP read/write smoke passed (isolated memory workspace).');
} finally {
  cache.clear();
  if(server)await server.close();
  lines.close();
  if(child.exitCode===null){const exited=once(child,'exit');child.kill();await exited;}
}
