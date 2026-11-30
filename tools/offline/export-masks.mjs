// Export translation-invariant sprite silhouettes for the offline layout solver.
//   node tools/offline/export-masks.mjs [--www dir] [--out file]
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,waitWorld,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const OUT=arg('--out','/workspace/njh-apk/layout/masks.json');
const srv=await startServer(WWW,8963,{capacitorLike:true});
const H=await launch({mode:'offline',size:'land',root:WWW,port:8963});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(4000);
// Two camera spots (west + east half) so no sprite is clipped by the viewport; keep the fuller mask per object.
const cnt=o=>o.rows.reduce((n,[j,runs])=>n+runs.reduce((m,[a,b])=>m+b-a+1,0),0);
let M=null;
for(const [x,z] of [[-30,45],[12,45],[35,45]]){
  const part=await fr.evaluate(async([x,z])=>{const R=window.VLNjhMapPreviewRuntime;R.focus(x,z,60);await new Promise(r=>setTimeout(r,2500));return R.spriteMasks({step:0.1});},[x,z]);
  if(!M){M=part;continue;}
  const by=new Map(M.objects.map(o=>[o.id,o]));
  for(const o of part.objects){const q=by.get(o.id);if(!q){M.objects.push(o);}else if(cnt(o)>cnt(q))Object.assign(q,o);}
}
fs.writeFileSync(OUT,JSON.stringify(M));console.log('masks',M.objects.length,OUT);
await H.b.close();srv.close();
