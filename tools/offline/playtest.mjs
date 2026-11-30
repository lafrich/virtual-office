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
const exitInside=async()=>{await act('exit_interior');await sleep(500);};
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
  // the life loop: what a player does with the AKSI menu, day after day
  const keys=await L(()=>Object.keys(window.SemestaLifePlay.state()||{}));log('state keys',keys.join(','));
  const need=()=>L(()=>{const s=window.SemestaLifePlay.state()||{};return {wallet:s.wallet,energy:s.energy,hunger:s.hunger,hygiene:s.hygiene,bladder:s.bladder,mood:s.mood,health:s.health,day:window.SemestaLifePlay.clock?.()?.day,minute:Math.round(window.SemestaLifePlay.clock?.()?.minute||0),inv:(s.inventory||[]).length};});
  const nearbyFull=()=>L(()=>(window.SemestaLifePlay.nearbyActions?.()||[]).map(a=>({id:a.id,label:a.label,args:a.args||{},disabled:!!a.disabled,price:a.price})));
  const goSite=async id=>{const s=S.find(x=>x.id===id);if(!s){bad('site missing',id);return false;}await act('exit_interior');await tp(s.x,s.z,700);return true;};
  const menu=async(siteId,actId,extra={})=>{if(!await goSite(siteId))return null;const nb=await nearbyFull();const e=nb.find(a=>a.id===actId);
    const b=await need();if(!e){log('  no menu entry',actId,'at',siteId,'| menu',nb.map(a=>a.id+(a.disabled?'(off)':'')).join(','));return {ok:false,reason:'no menu entry',menu:nb};}
    if(e.disabled){return {ok:false,reason:'disabled',menu:nb};}
    const r=await act(actId,{...e.args,...extra});const a=await need();
    log(`  [d${a.day} ${String(Math.floor(a.minute/60)).padStart(2,'0')}:${String(a.minute%60).padStart(2,'0')}] ${siteId}/${actId}`,r?.ok?'ok':'FAIL '+(r?.reason||''),'Rp',b.wallet,'->',a.wallet,'E',b.energy,'->',a.energy,'lapar',a.hunger,'bersih',a.hygiene);
    return r;};
  let minMoney=1e9;const bagItems=()=>L(()=>{const s=window.SemestaLifePlay.state()||{};return (s.inventory||[]).map(id=>({id,species:s.itemMeta?.[id]?.species||null}));});
  for(let d=0;d<DAYS;d++){
    const day={start:await need(),log:[]};log('=== DAY',day.start.day,'start',day.start);
    const waitSleep=async(max=420)=>{let i=0;for(;i<max;i++){const info=await L(()=>window.SemestaLifePlay.sleepInfo?.()||null);if(!info)break;await sleep(1000);}await closeUi();await sleep(600);return i;};
    for(let guard=0;guard<220;guard++){
      const n=await need();minMoney=Math.min(minMoney,n.wallet);
      if(n.day!==day.start.day)break;
      // night: go to sleep in the tent if the menu allows it
      if(n.minute>=20*60||n.minute<5*60){const r=await menu('tent','sleep_until_morning');
        if(r?.ok){const secs=await waitSleep();const w=await need();log('  slept until morning, real s',secs,'->',w);day.log.push({sleptUntilMorning:secs,after:w});continue;}
        if(r?.reason==='disabled'){const r2=await menu('tent','sleep');if(r2?.ok)await waitSleep();continue;}}
      if(n.energy<45&&n.wallet>=15000&&guard%2===0){const r=await menu('warung','eat');if(r?.ok)continue;}
      if((n.hygiene??100)<20&&n.wallet>=5000&&guard%2===0){const r=await menu('public_bath','public_shower');if(r?.ok)continue;}
      if((n.bladder??0)>=70){await menu('public_wc','public_toilet');continue;}
      if(n.energy<15){const r=await menu('tent','sleep');if(!r?.ok)bad('cannot rest when exhausted',r?.reason);else{const secs=await waitSleep();log('  nap real s',secs,'->',await need());}continue;}
      if(n.inv<3&&guard%3===0){await menu('scavenge','scavenge');continue;}
      const items=(await bagItems()).filter(x=>x.species==='barang_bekas');
      if(items.length){await menu('loak','sell_loak',{itemId:items[0].id});continue;}
      const r=await menu('job_pak_ogah','work');if(!r?.ok){const r2=await menu('job_kang_parkir','work');if(!r2?.ok){const r3=await menu('job_silver','work');if(!r3?.ok)await menu('scavenge','scavenge');}}
    }
    await closeUi();day.end=await need();R.days.push(day);log('=== DAY',day.start.day,'end',day.end);
    if(day.end.day===day.start.day)bad('day did not advance (softlock?)',day.start,day.end);
    await shot('day'+(d+1)+'-end');
  }
  R.minMoney=minMoney;
  // NJH Mart: enter, list, buy the cheapest item, eat it if it is food
  await goSite('minimarket');const mm=await act('shop_minimarket');await sleep(1200);await shot('minimarket');
  const shop=await L(()=>{try{const l=window.SemestaLifePlay.shopList?.();return JSON.parse(JSON.stringify(l));}catch(e){return {err:e.message};}});
  log('minimarket enter',mm?.ok?'ok':'FAIL '+(mm?.reason||''),'shopList',JSON.stringify(shop).slice(0,300));
  try{const items=(shop?.items||shop||[]);const cheap=[...items].filter(i=>i&&i.price!=null).sort((a,b)=>a.price-b.price)[0];if(cheap)cheap.id=cheap.itemId;
    if(cheap){const b=await L(id=>{try{return JSON.parse(JSON.stringify(window.SemestaLifePlay.buy(id)));}catch(e){return {ok:false,reason:e.message};}},cheap.id);log('buy',cheap.id,cheap.price,b?.ok?'ok':'FAIL '+(b?.reason||''));}}catch(e){bad('shop parse',String(e));}
  await act('exit_interior');
  // doors: enter + exit every enterable
  const ents=await L(()=>(window.SemestaLifePlay.enterables?.()||[]).map(e=>({id:e.id,name:e.name||e.label,x:e.x,z:e.z,closed:!!e.closed})));R.enterables=ents;
  for(const e of ents){if(e.x==null)continue;await exitInside();await tp(e.x,e.z,900);const r=await act('enter_interior');await sleep(700);const s=await st();s.inside=s.inside||!!r?.ok;log('door',e.name,e.closed?'(closed)':'',r?.ok?'entered':'no: '+(r?.reason||''),'inside',s.inside);if(!e.closed&&!s.inside)bad('door does not open',e.id,e.name,r?.reason);await exitInside();}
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
