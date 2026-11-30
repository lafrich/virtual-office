// Self-check 4 camera rotations at phone scale (Ichsan rule). Needs a bundle whose runtime has setDir/probe4v
// (test-only patch, see docs/placement/AUDIT). Writes shots + probe JSON per view.
//   node tools/offline/placement/four-views.mjs --www dir --out dir --tag after --spots "name,x,z,size;..."
import fs from 'node:fs';import path from 'node:path';
import {launch,startServer,waitWorld,sleep} from '../harness.mjs';
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(arg('--www'));const OUT=arg('--out');const tag=arg('--tag');const port=Number(arg('--port','8975'));
fs.mkdirSync(OUT,{recursive:true});
const spots=arg('--spots').split(';').filter(Boolean).map(s=>s.split(',')).map(([n,x,z,v])=>[n,+x,+z,+v]);
const DIRS=[['v1',1,1],['v2',-1,1],['v3',-1,-1],['v4',1,-1]];
const srv=await startServer(WWW,port,{capacitorLike:true});
const H=await launch({mode:'offline',size:'phone',root:WWW,port});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(5000);
const probes={};
for(const [vn,dx,dz] of DIRS){
 await fr.evaluate(([dx,dz])=>window.VLNjhMapPreviewRuntime.setDir(dx,dz),[dx,dz]);
 for(const [n,x,z,v] of spots){
  await fr.evaluate(([x,z,v])=>window.VLNjhMapPreviewRuntime.focus(x,z,v),[x,z,v]);await sleep(1600);
  await p.screenshot({path:`${OUT}/${tag}-${vn}-${n}.png`});
  if(n==='map-all'||n.startsWith('probe')){
   const pr=await fr.evaluate(()=>{const R=window.VLNjhMapPreviewRuntime;const o=R.probe4v();
    const npcs=(window.SemestaLifePlay?.npcs?.()||[]).map(n=>({id:n.id,label:n.label,x:n.x,z:n.z}));
    o.npcs=npcs.map(n=>({...n,pts:R.projPts([[n.x,0,n.z],[n.x,1.75,n.z],[n.x+.3,.9,n.z],[n.x-.3,.9,n.z],[n.x,.9,n.z+.3],[n.x,.9,n.z-.3]])}));return o;});
   probes[vn+'-'+n]=pr;
  }
 }
}
fs.writeFileSync(`${OUT}/${tag}-probe.json`,JSON.stringify(probes));
await H.close?.();srv.close?.();process.exit(0);
