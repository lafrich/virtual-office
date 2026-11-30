// Visual audit: same flow + same camera spots on the APK bundle (offline, Capacitor-like server) and on live.
//   node tools/offline/audit-shots.mjs --target apk|live --size phone|land --tag before
import {launch,startServer,bootGuest,sleep,frameOf} from './harness.mjs';
import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const target=arg('--target','apk'),size=arg('--size','phone'),tag=arg('--tag','before');
const OUT=arg('--out','/workspace/njh-apk/audit-1130');fs.mkdirSync(OUT,{recursive:true});
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const PORT=8951;
let srv=null;if(target==='apk')srv=await startServer(WWW,PORT,{capacitorLike:true});
const H=await launch({mode:target==='apk'?'offline':'live',size,root:WWW,port:PORT});
const base=target==='apk'?H.base:'https://lafrich.github.io';const p=H.p;const R={target,size,tag};
const name=n=>`${OUT}/${tag}-${target}-${size}-${n}.png`;
try{
  await bootGuest(p,base,R,'ichsan');
  const fr=frameOf(p);
  await p.evaluate(()=>{try{window.NJH98?.closeWindows?.()}catch{}});
  await sleep(3000);
  // freeze the clock-driven light so shots are comparable
  await p.screenshot({path:name('01-spawn')});
  // layout metrics (mainkan page)
  R.viewport=await p.evaluate(()=>({w:innerWidth,h:innerHeight,dpr:devicePixelRatio}));
  R.frameRect=await p.evaluate(()=>{const r=document.getElementById('semestaFrame').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height};});
  R.bigUi=await p.evaluate(()=>{const W=innerWidth,Hh=innerHeight;return [...document.querySelectorAll('body *')].filter(e=>{if(e.offsetParent===null&&getComputedStyle(e).position!=='fixed')return false;const r=e.getBoundingClientRect();return r.width*r.height>W*Hh*0.04&&r.width<W*0.9&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('#semestaFrame');}).map(e=>{const r=e.getBoundingClientRect();return {sel:e.tagName+(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.split(' ').slice(0,2).join('.'):''),x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),pct:+(100*r.width*r.height/(W*Hh)).toFixed(1)};}).slice(0,12);});
  R.frameInner=await fr.evaluate(()=>({w:innerWidth,h:innerHeight,dpr:devicePixelRatio,canvas:(()=>{const c=document.querySelector('canvas#world')||document.querySelector('canvas');const r=c.getBoundingClientRect();return {css:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],px:[c.width,c.height]};})()}));
  R.brokenImgs=await fr.evaluate(()=>[...document.images].filter(i=>i.complete&&i.naturalWidth===0&&i.src).map(i=>i.src).slice(0,20));
  R.npcs=await fr.evaluate(()=>(window.SemestaLifePlay.npcs?.()||[]).map(n=>({id:n.id,label:n.label,placeholder:n.placeholder,lgr:n.lgr,x:+n.x.toFixed(1),z:+n.z.toFixed(1)})));
  // spots
  const spots=[['02-market',-20,36],['03-ogah',-26.5,42.5],['04-parkir',-16.5,41],['05-loak',-12,28],['06-road-trees',-8,36],['07-kampung',-30,55],['08-tenda',-51.5,64.5]];
  for(const [n,x,z] of spots){await fr.evaluate(([x,z])=>window.VLNjhMapPreviewRuntime.teleport(x,z),[x,z]);await sleep(2200);await p.screenshot({path:name(n)});}
  // touch joystick present?
  R.joystick=await p.evaluate(()=>{const j=[...document.querySelectorAll('[class*=joy],[id*=joy]')].filter(e=>e.offsetParent!==null).map(e=>{const r=e.getBoundingClientRect();return e.id+'.'+e.className+':'+Math.round(r.width)+'x'+Math.round(r.height)});return j.slice(0,4);});
}catch(e){R.error=String(e).slice(0,400);await p.screenshot({path:name('ERR')}).catch(()=>{});}
R.http4xx=[...new Set(H.log.bad.filter(x=>/^4\d\d /.test(x)))].slice(0,40);R.failed=[...new Set(H.log.bad.filter(x=>x.startsWith('FAIL')))].slice(0,20);
R.pageErrors=[...new Set(H.log.errs)].slice(0,20);R.external=target==='apk'?[...new Set(H.log.external)].slice(0,20):undefined;R.requests=H.log.reqs.length;R.MB=+(H.log.bytes/1048576).toFixed(2);
fs.writeFileSync(`${OUT}/${tag}-${target}-${size}.json`,JSON.stringify(R,null,1));
console.log(JSON.stringify(R).slice(0,5000));
await H.b.close();srv?.close();
