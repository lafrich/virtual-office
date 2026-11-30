// Watch traffic in motion at phone scale: per spot, 6 frames 1.5 s apart (engine traffic running).
//   node tools/offline/placement/traffic-frames.mjs --www dir --out dir --spots "name,x,z,view;..."
import fs from 'node:fs';import path from 'node:path';
import {launch,startServer,waitWorld,sleep} from '../harness.mjs';
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(arg('--www'));const OUT=arg('--out');fs.mkdirSync(OUT,{recursive:true});
const spots=arg('--spots').split(';').filter(Boolean).map(s=>s.split(',')).map(([n,x,z,v])=>[n,+x,+z,+v]);
const srv=await startServer(WWW,8971,{capacitorLike:true});
const H=await launch({mode:'offline',size:'phone',root:WWW,port:8971});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(4000);
for(const [n,x,z,v] of spots){
 await fr.evaluate(([x,z,v])=>window.VLNjhMapPreviewRuntime.focus(x,z,v),[x,z,v]);await sleep(1500);
 for(let i=0;i<6;i++){await p.screenshot({path:`${OUT}/traffic-${n}-${i}.png`});await sleep(1500);}
}
await H.close?.();srv.close?.();process.exit(0);
