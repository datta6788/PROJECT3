/** Read-only verification through the rebuilt frontend's real HTTP proxy. */
import { createApi,loadWorkspace } from '../src/api.mjs';
const client=createApi((path,options)=>fetch('http://127.0.0.1:5173'+path,options));
try {
  const workspace=await loadWorkspace(client);
  if(workspace.health.storage!=='postgresql')throw new Error('Expected PostgreSQL, found '+workspace.health.storage);
  console.log('Connected through frontend -> FastAPI -> PostgreSQL');
  console.log('Read-only workspace loaded:',{jobs:workspace.jobs.length,applications:workspace.applications.length,responses:workspace.responses.length,storage:workspace.health.storage});
} catch(error) {
  console.error(error.message);
  process.exitCode=1;
}
