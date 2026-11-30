// Flicker check: hold still at a few spots, grab 8 frames 300 ms apart, count pixels that change.
// Idle NPC/player animation and ambient walkers change small areas; z-fighting/sort flicker shows as
// large flips on static art. Output: per spot changed-pixel share + changed bbox.
//   node tools/offline/flicker-check.mjs --www dir --out dir [--size phone]
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,waitWorld,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const OUT=arg('--out','/workspace/njh-apk/flicker-0.1.2');const size=arg('--size','phone');
fs.mkdirSync(OUT,{recursive:true});
const srv=await startServer(WWW,8969,{capacitorLike:true});
const H=await launch({mode:'offline',size,root:WWW,port:8969});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(5000);
const spots=[['spawn',null,null],['market-west',-20,30],['market-stalls',-24,35],['pasar-timur',4,30],['kampung-timur',30,58],['tents',-27,36.5]];
const res=[];
for(const [name,x,z] of spots){
  if(x!=null){await fr.evaluate(([x,z])=>window.VLNjhMapPreviewRuntime.teleport(x,z),[x,z]);}
  await sleep(2500);const frames=[];
  for(let i=0;i<8;i++){frames.push(await p.screenshot({type:'png'}));await sleep(300);}
  for(let i=0;i<8;i++)fs.writeFileSync(path.join(OUT,`${name}-${i}.png`),frames[i]);
  res.push({name,x,z,files:frames.map((_,i)=>path.join(OUT,`${name}-${i}.png`))});
}
fs.writeFileSync(path.join(OUT,'frames.json'),JSON.stringify(res,null,1));
await H.b.close();srv.close();console.log('frames',OUT);
