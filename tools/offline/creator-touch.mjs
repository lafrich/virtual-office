// Character creator via TOUCH only, like a player on the APK: no ?fresh, offline menu,
// Mulai Main and Karakter Baru, optional pre-existing 0.1.1 save. Each tap goes to the element's
// centre with page.touchscreen.tap and is refused if the centre is off-screen or covered.
//   node tools/offline/creator-touch.mjs --www dir --out dir --size phone|land --path guest|new|over011 [--port n]
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));const OUT=arg('--out','/workspace/njh-apk/creator');
const size=arg('--size','phone');const flow=arg('--path','guest');const PORT=Number(arg('--port','8971'));
fs.mkdirSync(OUT,{recursive:true});
const srv=await startServer(WWW,PORT,{capacitorLike:true});
const H=await launch({mode:'offline',size,root:WWW,port:PORT});const p=H.p;
const R={size,flow,steps:[],problems:[]};let n=0;
const tag=`${size}-${flow}`;
const shot=async name=>{const f=path.join(OUT,`${tag}-${String(++n).padStart(2,'0')}-${name}.png`);await p.screenshot({path:f});R.steps.push({shot:f});return f;};
const bad=(...a)=>{R.problems.push(a.map(x=>typeof x==='string'?x:JSON.stringify(x)).join(' '));console.log('PROBLEM',...a);};
// where would a finger land: element centre, visible, inside the viewport, not covered
const probe=sel=>p.evaluate(sel=>{const el=typeof sel==='string'?document.querySelector(sel):null;if(!el)return {exists:false};
  const r=el.getBoundingClientRect();const cx=r.x+r.width/2,cy=r.y+r.height/2;const vw=innerWidth,vh=innerHeight;
  const cs=getComputedStyle(el);const shown=el.offsetParent!==null&&cs.visibility!=='hidden'&&cs.display!=='none'&&r.width>0&&r.height>0;
  const inView=cx>=0&&cy>=0&&cx<vw&&cy<vh;const top=inView?document.elementFromPoint(cx,cy):null;
  const hit=!!top&&(top===el||el.contains(top));
  const d=t=>t?(t.tagName.toLowerCase()+(t.id?'#'+t.id:'')+(t.className&&typeof t.className==='string'?'.'+t.className.trim().split(/\s+/).join('.'):'')):null;
  return {exists:true,shown,inView,hit,cx,cy,rect:[r.x,r.y,r.width,r.height].map(v=>Math.round(v)),vw,vh,top:d(top),
    disabled:!!el.disabled,scrollable:d(el.closest('*')&&(()=>{let q=el.parentElement;while(q){const s=getComputedStyle(q);if(/(auto|scroll)/.test(s.overflowY)&&q.scrollHeight>q.clientHeight)return q;q=q.parentElement;}return null;})())};},sel);
async function touch(sel,{scroll=true,label=sel}={}){
  let pr=await probe(sel);
  if(pr.exists&&pr.shown&&!pr.hit&&scroll){ // a player can swipe a scrollable panel; emulate the swipe result
    await p.evaluate(sel=>document.querySelector(sel)?.scrollIntoView({block:'center',inline:'center'}),sel);await sleep(300);pr=await probe(sel);pr.scrolled=true;}
  R.steps.push({tap:label,probe:pr});
  if(!pr.exists){bad('missing',label);return false;}
  if(!pr.shown){bad('not shown',label,pr);return false;}
  if(!pr.hit){bad('cannot tap (off-screen or covered)',label,pr);return false;}
  await p.touchscreen.tap(pr.cx,pr.cy);await sleep(350);return true;}
const VP=p.viewportSize();
async function typeName(sel,text){ // soft keyboard: focus by tap, then text arrives as input events
  if(!await touch(sel))return false;
  // the Android soft keyboard takes ~55 % of a landscape screen (adjustResize): the field must stay visible
  await p.setViewportSize({width:VP.width,height:Math.round(VP.height*0.45)});await sleep(600);
  const kb=await probe(sel);R.steps.push({keyboardUp:sel,probe:kb});
  if(!kb.inView||!kb.hit){await shot('keyboard-'+sel.slice(1));bad('field hidden while the keyboard is up',sel,kb);}
  await p.keyboard.insertText(text);await sleep(200);if(sel==='#playerName')await shot('keyboard-up');
  await p.setViewportSize(VP);await sleep(500);
  const v=await p.evaluate(s=>document.querySelector(s)?.value,sel);R.steps.push({typed:sel,value:v});if(v!==text)bad('input did not take text',sel,v);return true;}
const visible=()=>p.evaluate(()=>[...document.querySelectorAll('button,input,select,[role=menuitem]')].filter(b=>b.offsetParent!==null).map(b=>{const r=b.getBoundingClientRect();return (b.id||b.className||b.tagName)+'|'+(b.textContent||b.value||'').trim().slice(0,24)+'|'+[r.x,r.y,r.width,r.height].map(Math.round).join(',');}));
const screenVis=id=>p.evaluate(id=>{const e=document.getElementById(id);return !!e&&!e.hidden&&e.offsetParent!==null;},id);
const waitFor=async(fn,ms=30000)=>{const t=Date.now();while(Date.now()-t<ms){if(await fn().catch(()=>false))return true;await sleep(300);}return false;};
try{
  const base=H.base+'/virtual-office/mainkan/';
  if(flow==='continue'||flow==='new'){ // a phone that already played 0.1.1: same origin, its save keys
    await p.goto(base,{waitUntil:'domcontentloaded'});
    const seed=JSON.parse(fs.readFileSync(path.join(HERE,'fixtures-save-011.json'),'utf8'));
    await p.evaluate(seed=>{for(const [k,v] of Object.entries(seed))localStorage.setItem(k,v);},seed);
  }
  await p.goto(base,{waitUntil:'domcontentloaded',timeout:60000});await sleep(1500);await shot('splash');
  // splash: a player taps the screen
  for(let i=0;i<40;i++){if(await screenVis('welcomeGuest')||await screenVis('welcomeContinue'))break;const s=await probe('#skipSplash');if(s.exists&&s.shown&&s.hit)await p.touchscreen.tap(s.cx,s.cy);else await p.touchscreen.tap(Math.round(s.vw/2||300),Math.round((s.vh||300)/2));await sleep(500);}
  await sleep(800);R.menu=await visible();await shot('menu');
  let target=flow==='continue'?'#welcomeContinue':'#welcomeGuest';
  if(flow==='new'){ // Karakter Baru on a returning phone
    const id=await p.evaluate(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.offsetParent!==null&&/Karakter Baru/i.test(b.textContent));if(b&&!b.id)b.id='njhTestNewChar';return b?.id||null;});
    if(!id)bad('no Karakter Baru button',R.menu);target='#'+(id||'welcomeGuest');}
  if(!await touch(target,{label:'menu '+target}))throw new Error('menu tap failed');
  await sleep(600);
  // a confirm/warning dialog may appear (Karakter Baru over a save)
  if(flow==='continue'){ // Lanjutkan with the 0.1.1 save: straight into the city, old name kept
    await waitFor(()=>screenVis('gameScreen'),60000);
  }else for(let i=0;i<6;i++){const d=await p.evaluate(()=>{if(document.getElementById('characterScreen')&&!document.getElementById('characterScreen').hidden)return null;const b=[...document.querySelectorAll('button')].find(b=>b.offsetParent!==null&&/^(Ya|OK|Lanjut|Mulai baru|Hapus)/i.test(b.textContent.trim())&&b.closest('[role=dialog],.dialog,.modal,.window'));if(b&&!b.id)b.id='njhTestDlg'+Math.random().toString(36).slice(2,6);return b?b.id:null;});if(!d)break;await shot('dialog');await touch('#'+d,{label:'dialog '+d});await sleep(600);}
  if(flow!=='continue'){
  if(!await waitFor(()=>screenVis('characterScreen'),30000)){await shot('no-creator');bad('creator never opened',await visible());throw new Error('no creator');}
  await sleep(2500);await shot('creator');R.creator=await visible();
  // the preview and the tools must be usable, not just the name form
  for(const s of ['#charPreview','#ccTools','#ccOptions','#ccSwatches']){const pr=await probe(s);R.steps.push({area:s,probe:pr});if(!pr.exists||!pr.shown||pr.rect[2]<60||pr.rect[3]<60)bad('creator area too small or hidden',s,pr.rect);}
  // change something like a player: tap a tool, a choice and a swatch
  for(const s of ['#ccTools .cc-tool-btn:nth-child(3)','#ccOptions .cc-choice-btn:nth-child(2)','#ccSwatches .cc-swatch-row:nth-child(1) .cc-swatch:nth-of-type(4)']){await touch(s);}
  await sleep(1200);await shot('creator-edited');
  await typeName('#playerName','Ichsan HP');
  for(const [s,v] of [['#ccDay','15'],['#ccMonth','01'],['#ccYear','1990']]){
    const tagName=await p.evaluate(s=>document.querySelector(s)?.tagName,s);
    if(tagName==='SELECT'){if(await touch(s))await p.selectOption(s,v).catch(e=>bad('select',s,String(e)));}
    else await typeName(s,v);}
  await shot('creator-filled');
  // dismiss the soft keyboard like a player: tap the preview area
  if(!await touch('#ccCreate',{label:'Buat (ccCreate)'})){await shot('create-blocked');throw new Error('create blocked');}
  await sleep(800);
  if(!await waitFor(()=>screenVis('confirmScreen'),20000)){await shot('no-confirm');R.msg=await p.evaluate(()=>document.getElementById('characterMessage')?.textContent);bad('confirm never opened',R.msg);throw new Error('no confirm');}
  await sleep(800);await shot('confirm');R.confirm=await visible();
  if(!await touch('#confirmGo',{label:'confirmGo'})){await shot('confirm-blocked');throw new Error('confirm blocked');}
  }
  for(let i=0;i<60;i++){for(const s of ['#tutorialSkip','#tutorialDone','#njhHowtoWinSkip']){const pr=await probe(s);if(pr.exists&&pr.shown){await shot('tutorial');await touch(s);}}if(await screenVis('gameScreen'))break;await sleep(500);}
  if(!await screenVis('gameScreen')){await shot('no-game');bad('game screen never opened');}
  const ok=await waitFor(()=>p.evaluate(()=>{try{const w=document.getElementById('semestaFrame')?.contentWindow;return !!(w&&w.SemestaLifePlay&&w.SemestaLifePlay.state?.());}catch{return false;}}),180000);
  await sleep(7000);
  for(const s of ['#njhHowtoWinSkip','#tutorialSkip','#tutorialDone']){const pr=await probe(s);if(pr.exists&&pr.shown&&pr.hit)await touch(s);}
  await sleep(1500);await shot('city');
  R.city=ok?await p.evaluate(()=>{const w=document.getElementById('semestaFrame').contentWindow;const s=w.SemestaLifePlay.state();return {wallet:s.wallet,name:document.querySelector('#njhProfile, .njh-profile')?.textContent?.replace(/\s+/g,' ').trim().slice(0,80)};}):null;
  if(!ok)bad('city never loaded');
  const want=flow==='continue'?'Ichsan Lama':'Ichsan HP';if(ok&&!(R.city?.name||'').includes(want))bad('wrong player name in the city',want,R.city);
}catch(e){bad('aborted',String(e.message||e));}
R.pageErrors=H.log.errs;R.http4xx=H.log.bad.filter(x=>!/ERR_ABORTED/.test(x));
fs.writeFileSync(path.join(OUT,`${tag}.json`),JSON.stringify(R,null,1));
console.log(tag,'problems',R.problems.length,R.problems.join(' || ').slice(0,1500),'errors',H.log.errs.slice(0,8).join(' | '));
await H.b.close();srv.close();process.exit(R.problems.length?1:0);
