// Long phone play-test of the offline bundle: new character -> several in-game days of the
// real life loop (scavenge, sell to Babeh Loak, work, eat, shop, sell to Ibu Pasar, sleep),
// NPC + door checks, keyboard walking across the map incl. the east expansion, then app
// restart -> Lanjutkan must restore the outdoor position.
//   node tools/offline/playtest.mjs --www dir --out dir [--days 3] [--size phone]
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,bootGuest,sleep,frameOf,tap,waitWorld} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const OUT=arg('--out','/workspace/njh-apk/playtest-0.1.2');
const DAYS=+arg('--days','3');const size=arg('--size','phone');fs.mkdirSync(OUT,{recursive:true});
const srv=await startServer(WWW,8967,{capacitorLike:true});
const H=await launch({mode:'offline',size,root:WWW,port:8967});const p=H.p;const R={size,days:[],steps:[],problems:[]};
const log=(...a)=>{const s=a.map(x=>typeof x==='string'?x:JSON.stringify(x)).join(' ');R.steps.push(s.slice(0,600));console.log(s.slice(0,400));};
const bad=(...a)=>{const s=a.map(x=>typeof x==='string'?x:JSON.stringify(x)).join(' ');R.problems.push(s.slice(0,600));console.log('PROBLEM',s.slice(0,400));};
let shotN=0;const shot=async n=>{shotN++;await p.screenshot({path:`${OUT}/${String(shotN).padStart(2,'0')}-${n}.png`});};
let fr;const L=(f,a)=>fr.evaluate(f,a);
const st=()=>L(()=>{const S=window.SemestaLifePlay,s=S.state?.()||{};const c=S.clock?.()||{};
  return {money:S.money?.(),day:c.day??s.visualClock?.day,minute:c.minute??s.visualClock?.minute,needs:s.needs||null,energy:s.needs?.energy??s.energy,bag:(S.bag?.()||[]).slice(0,12),
   housing:s.housing?.roomId||null,rest:s.restMinutes||0,pos:S.playerPosition?.()||null,inside:!!window.VLNjhPlayInteriors?.active?.()};});
const sites=()=>L(()=>(window.SemestaLifePlay.sites?.()||[]).map(s=>({id:s.id,label:s.label,action:s.action,x:s.x,z:s.z,jobId:s.jobId||null})));
const tp=async(x,z,ms=900)=>{await L(([x,z])=>window.VLNjhMapPreviewRuntime.teleport(x,z),[x,z]);await sleep(ms);};
const act=async(a,args={})=>{const r=await L(([a,args])=>{try{const r=window.SemestaLifePlay.runAction(a,args);return r&&typeof r==='object'?JSON.parse(JSON.stringify(r,(k,v)=>typeof v==='function'?undefined:v)):r;}catch(e){return {ok:false,reason:'THROW '+e.message};}},[a,args]);await sleep(700);return r;};
const nearby=()=>L(()=>(window.SemestaLifePlay.nearbyActions?.()||[]).map(a=>a.id+(a.label?':'+a.label:'')).slice(0,14));
const msgs=()=>L(()=>(window.SemestaLifePlay.messages?.()||[]).slice(-3).map(m=>typeof m==='string'?m:(m.text||JSON.stringify(m))));
const walk=async(keys,ms)=>{for(const k of keys)await p.keyboard.down(k);await sleep(ms);for(const k of keys)await p.keyboard.up(k);await sleep(250);};
const focusGame=async()=>{const b=await p.evaluate(()=>{const r=document.getElementById('semestaFrame').getBoundingClientRect();return {x:r.x+r.width*0.55,y:r.y+r.height*0.45};});await p.mouse.click(b.x,b.y);await sleep(200);};
const exitInside=async()=>{const s=await st();if(s.inside){await act('exit_interior');await sleep(600);}};
const closeUi=()=>p.evaluate(()=>{try{window.NJH98?.closeWindows?.();document.querySelectorAll('[data-close]').forEach(b=>{if(b.offsetParent)b.click();});}catch{}});
const site=(S,re)=>S.find(s=>re.test(s.id+' '+s.label));
async function atSite(S,re,action,args={},name){
  const s=site(S,re);if(!s){bad('site missing',String(re));return null;}
  await exitInside();await tp(s.x,s.z);const nb=await nearby();
  const before=await st();const r=await act(action||s.action,{...(s.jobId?{jobId:s.jobId}:{}),...args});await sleep(400);const after=await st();
  log(`[day ${after.day} ${Math.floor((after.minute||0)/60)}:${String((after.minute||0)%60).padStart(2,'0')}]`,name||s.id,'->',r?.ok?'ok':'FAIL '+(r?.reason||''),'Rp',before.money,'->',after.money,'| nearby',nb.join(','));
  return {r,before,after,nearby:nb,site:s};
}
try{
  await bootGuest(p,H.base,R,'Ichsan Tes');fr=frameOf(p);await sleep(3500);
  await p.evaluate(()=>{try{document.getElementById('njhHowtoWinSkip')?.click();window.NJH98?.closeWindows?.();}catch{}});
  await shot('spawn');R.start=await st();log('start',R.start);
  const S=await sites();R.sites=S;log('sites',S.map(s=>s.id).join(','));
  // NPCs: Ibu Pasar + Babeh Loak visible + reachable
  const npcs=await L(()=>window.SemestaLifePlay.npcs());R.npcs=npcs;
  for(const id of ['npc_pasar','npc_loak','npc_siomay']){
    const n=npcs.find(x=>x.id===id);if(!n){bad('npc missing',id);continue;}
    await tp(n.x+0.8,n.z+0.8,1400);const nb=await nearby();await shot('npc-'+id);
    const vis=await L(([x,z])=>{const w=window.VLNjhMapPreviewRuntime.worldToScreen?.(x,1,z);return w||null;},[n.x,n.z]).catch(()=>null);
    log('npc',id,n.label,'at',n.x.toFixed(1),n.z.toFixed(1),'placeholder',n.placeholder,'nearby',nb.join(','));
    if(n.placeholder)bad('npc placeholder',id);
  }
  // keyboard walk across the market and to the east expansion
  await tp(-14.5,30.5);await focusGame();const w0=await st();
  await walk(['d'],2500);await walk(['s'],1500);await walk(['d','s'],2000);const w1=await st();
  log('keyboard walk',w0.pos,'->',w1.pos);if(w0.pos&&w1.pos&&Math.hypot(w1.pos.x-w0.pos.x,w1.pos.z-w0.pos.z)<1)bad('keyboard walk did not move');
  await tp(0,30);await shot('pasar-timur');await tp(30,55);await shot('kampung-timur');
  await focusGame();for(let k=0;k<4;k++)await walk(['d'],1500);const edge=await st();log('east edge walk ->',edge.pos);
  if(edge.pos&&edge.pos.x>45.01)bad('walked past the east edge',edge.pos);
  // the life loop
  for(let d=0;d<DAYS;d++){
    const day={start:await st(),acts:[]};
    const push=x=>{if(x)day.acts.push({id:x.site?.id,ok:!!x.r?.ok,reason:x.r?.reason||null,money:[x.before.money,x.after.money]});return x;};
    for(const re of [/scavenge/i]){const sc=S.filter(s=>re.test(s.id+s.label)).slice(0,1);for(const s of sc)push(await atSite([s],/./,s.action,{},'scavenge'));}
    push(await atSite(S,/^loak/i,'sell_loak',{},'sell to Babeh Loak'));
    const job=S.find(s=>s.jobId==='pak_ogah')||S.find(s=>s.jobId);
    if(job){push(await atSite([job],/./,'work',{jobId:job.jobId},'work '+job.jobId));}
    push(await atSite(S,/warung/i,'eat',{},'eat at warteg'));
    push(await atSite(S,/fish|mancing/i,'fish',{},'fish'));
    push(await atSite(S,/pasar_ikan/i,'sell_fish',{},'sell to Ibu Pasar'));
    const mm=await atSite(S,/minimarket/i,'shop',{},'enter minimarket');push(mm);await sleep(800);await shot('day'+(d+1)+'-minimarket');await exitInside();
    push(await atSite(S,/public_wc/i,'public_toilet',{},'WC umum'));
    const sl=await atSite(S,/^tent/i,'sleep_until_morning',{},'sleep in tent');push(sl);
    for(let k=0;k<40;k++){const s=await st();const info=await L(()=>window.SemestaLifePlay.sleepInfo?.()||null);if(!info)break;await sleep(1000);}
    await closeUi();day.end=await st();R.days.push(day);
    log('DAY',d+1,'end',{money:day.end.money,day:day.end.day,minute:day.end.minute,needs:day.end.needs});
    if(day.end.day===day.start.day)bad('day did not advance after sleeping',day.start.day,day.end.day);
    await shot('day'+(d+1)+'-end');
  }
  // doors: enter + exit every enterable
  const ents=await L(()=>(window.SemestaLifePlay.enterables?.()||[]).map(e=>({id:e.id,name:e.name||e.label,x:e.x,z:e.z,closed:!!e.closed})));R.enterables=ents;
  for(const e of ents){if(e.x==null)continue;await exitInside();await tp(e.x,e.z,900);const r=await act('enter_interior');const s=await st();log('door',e.name,e.closed?'(closed)':'',r?.ok?'entered':'no: '+(r?.reason||''),'inside',s.inside);if(!e.closed&&!s.inside)bad('door does not open',e.id,e.name,r?.reason);await exitInside();}
  // Lanjutkan
  await exitInside();await tp(5.5,47.5,1500);await focusGame();await walk(['a'],800);const savedAt=(await st()).pos;await sleep(6500);
  log('before restart pos',savedAt);
  await p.goto(H.base+'/virtual-office/mainkan/',{waitUntil:'domcontentloaded'});
  for(let i=0;i<60;i++){if(await p.evaluate(()=>{const g=document.getElementById('welcomeContinue');return !!g&&!g.hidden&&g.offsetParent!==null}))break;await tap(p,'#skipSplash');await sleep(400);}
  await tap(p,'#welcomeContinue');await waitWorld(p,{});fr=frameOf(p);await sleep(6000);
  const back=await st();log('after Lanjutkan pos',back.pos,'money',back.money,'day',back.day);R.lanjutkan={savedAt,back:back.pos};
  if(!savedAt||!back.pos||Math.hypot(back.pos.x-savedAt.x,back.pos.z-savedAt.z)>1.5)bad('Lanjutkan did not restore the position',savedAt,back.pos);
  await shot('lanjutkan');
}catch(e){bad('THROW',String(e.stack||e).slice(0,500));await shot('ERR').catch(()=>{});}
R.pageErrors=[...new Set(H.log.errs)].slice(0,30);R.http4xx=[...new Set(H.log.bad)].slice(0,30);R.external=[...new Set(H.log.external||[])].slice(0,10);
fs.writeFileSync(`${OUT}/playtest-${size}.json`,JSON.stringify(R,null,1));
console.log('PROBLEMS',R.problems.length,'pageErrors',R.pageErrors.length);
await H.b.close();srv.close();
