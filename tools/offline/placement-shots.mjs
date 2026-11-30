// Phone-scale placement review shots of the NJH map (clean + labelled copy per spot).
//   node tools/offline/placement-shots.mjs --www offline-www --out dir --tag before [--size phone] [--spots "name,x,z,view;..."] [--labels 1]
// Labelled copy: every static object's ground anchor (white tag = name), life/quest NPC stand points (red),
// traffic vehicles (blue). Use it to look at the map like a player AND name what you see.
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,waitWorld,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const OUT=arg('--out','/workspace/njh-apk-placement/renders');
const tag=arg('--tag','after');const size=arg('--size','phone');const labels=arg('--labels','1')==='1';const port=Number(arg('--port','8966'));
fs.mkdirSync(OUT,{recursive:true});
const srv=await startServer(WWW,port,{capacitorLike:true});
const H=await launch({mode:'offline',size,root:WWW,port});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});await sleep(5000);
const spots=(arg('--spots','')||'').split(';').filter(Boolean).map(s=>s.split(',')).map(([n,x,z,v])=>[n,+x,+z,+v]);
const npcs=await fr.evaluate(()=>(window.SemestaLifePlay?.npcs?.()||[]).map(n=>({id:n.id,label:n.label,x:n.x,z:n.z})));
fs.writeFileSync(`${OUT}/${tag}-npcs.json`,JSON.stringify(npcs,null,1));
for(const [n,x,z,v] of spots){
  await fr.evaluate(([x,z,v])=>{document.getElementById('__lbl')?.remove();window.VLNjhMapPreviewRuntime.focus(x,z,v);},[x,z,v]);await sleep(2200);
  await p.screenshot({path:`${OUT}/${tag}-${size}-${n}.png`});
  if(!labels)continue;
  await fr.evaluate((npcs)=>{
    const R=window.VLNjhMapPreviewRuntime;const box=document.createElement('div');box.id='__lbl';
    box.style.cssText='position:fixed;inset:0;pointer-events:none;z-index:99999;font:9px monospace';
    const add=(x,z,t,c)=>{const s=window.SemestaPlay.worldToScreen(x,0,z);if(!s.visible)return;const d=document.createElement('div');
      d.textContent=t;d.style.cssText=`position:absolute;left:${s.x}px;top:${s.y}px;background:${c};color:#000;padding:0 2px;white-space:nowrap;transform:translate(-50%,-50%);opacity:.85`;box.appendChild(d);};
    for(const o of R.objects()){if(/zebra|selokan|grill/i.test(o.asset+o.name))continue;
      const t=o.type==='vehicle'?'#9cf':o.type==='quest_npc'?'#f88':o.type==='marker'||o.type==='avatar'?null:'#fff';if(!t)continue;
      add(o.x,o.z,(o.name||o.id).replace(/ · .*/,'').slice(0,18),t);}
    for(const n of npcs)add(n.x,n.z,'NPC '+n.label,'#f55');
    document.body.appendChild(box);
  },npcs);
  await sleep(300);
  await p.screenshot({path:`${OUT}/${tag}-${size}-${n}-labels.png`});
}
console.log('shots',OUT,H.log.errs.slice(0,5));
await H.b.close();srv.close();
