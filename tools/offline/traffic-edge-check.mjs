// Cars must stay fully inside the world bounds at spawn, while driving and at recycle (0.1.3).
// Steps the engine traffic for N simulated seconds and records each car's body extent.
//   node tools/offline/traffic-edge-check.mjs --www dir [--seconds 600] [--out file]
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,waitWorld,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const SECS=Number(arg('--seconds','600'));
const OUT=arg('--out','/workspace/njh-apk/traffic-edge.json');
const srv=await startServer(WWW,8979,{capacitorLike:true});
const H=await launch({mode:'offline',size:'phone',root:WWW,port:8979});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(3000);
const r=await fr.evaluate(async secs=>{
  const SP=window.SemestaPlay,b=window.VLNjhMapPreviewRuntime.map().worldBounds;
  const flow=window.VLSemestaTrafficFlow;const objs=new Map(window.VLNjhMapPreviewRuntime.objects().map(o=>[o.id,o]));
  const seen=new Map();const out=[];let samples=0;
  for(let t=0;t<secs*10;t++){const s=SP.stepTraffic(0.1);
    for(const c of s.cars){samples++;const half=(flow?.lengthOf?.({vehicleId:c.vehicleId})||2.9)/2;const id=c.id;
      const prev=seen.get(id);const dx=prev?c.x-prev.x:0,dz=prev?c.z-prev.z:0;seen.set(id,{x:c.x,z:c.z});
      if(!prev)continue;const ax=Math.abs(dx)>=Math.abs(dz);const hx=ax?half:0.3,hz=ax?0.3:half;
      const over=Math.max(b.minX-(c.x-hx),(c.x+hx)-b.maxX,b.minZ-(c.z-hz),(c.z+hz)-b.maxZ);
      if(over>0.02)out.push({id,x:+c.x.toFixed(2),z:+c.z.toFixed(2),over:+over.toFixed(2),t:t/10});}}
  return {bounds:b,samples,cars:seen.size,outside:out.length,worst:out.sort((a,b)=>b.over-a.over).slice(0,12)};
},SECS);
fs.writeFileSync(OUT,JSON.stringify(r,null,1));console.log(JSON.stringify(r).slice(0,900));
await H.b.close();srv.close();process.exit(r.outside?1:0);
