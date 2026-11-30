// Map overview / market shots for the layout audit (no player HUD needed).
//   node tools/offline/map-shots.mjs --www dir --out dir --tag after [--size land|phone]
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,waitWorld,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const OUT=arg('--out','/workspace/njh-apk/shots-0.1.2');const tag=arg('--tag','after');const size=arg('--size','land');
fs.mkdirSync(OUT,{recursive:true});
const srv=await startServer(WWW,8965,{capacitorLike:true});
const H=await launch({mode:'offline',size,root:WWW,port:8965});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(5000);
const spots=(arg('--spots','')||'').split(';').filter(Boolean).map(s=>s.split(',')).map(([n,x,z,v])=>[n,+x,+z,+v]);
const def=[['map-west',-31,45,70],['map-east',-6,45,70],['map-all',-18,45,95],['market-wide',-21,31,34],['market-mid',-21,31,22],['market-near',-22,30,14],['market-ne',-16,26,16],['market-sw',-26,36,16],['south-row',-30,66,30],['north-row',-42,36,24],['east-north',3,28,30],['east-south',3,60,30]];
for(const [n,x,z,v] of (spots.length?spots:def)){
  await fr.evaluate(([x,z,v])=>{window.VLNjhMapPreviewRuntime.focus(x,z,v);},[x,z,v]);await sleep(1800);
  await p.screenshot({path:`${OUT}/${tag}-${size}-${n}.png`});
}
console.log('shots',OUT,H.log.errs.slice(0,5));
await H.b.close();srv.close();
