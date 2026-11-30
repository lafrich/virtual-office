#!/usr/bin/env node
'use strict';
/* NJH visual-bounds placement check (preview/njh-apk-placement, 1 Dec 2026).
 * error : on the phone the step-2 map still looked "berantakan": tree canopies 3-4 tiles wide on a
 *         1.25-tile trunk covered roofs, lapak/tenda awnings stuck out ~1 tile past their footprint
 *         into the next stall, Ibu Pasar and Babeh Loak stood behind stall tables/roofs.
 * cause : every placement check used FOOTPRINTS only (the ground box). Canopies, awnings and roofs are
 *         billboards much bigger than their footprint, so they passed while visibly overlapping.
 *         Reviews used zoomed-out stills, not the phone play scale.
 * rule  : placement checks must use VISUAL bounds (the camera-facing silhouette of the sprite), not only
 *         footprints, and every placement change is reviewed at phone play scale.
 * check : this tool (and tests/njh-visual-bounds.test.cjs). Silhouettes come from
 *         tests/fixtures/njh-sprite-masks.json (exported from the real renderer by
 *         tools/offline/export-masks.mjs; translation-invariant, 0.1 screen-tile cells, j up).
 *  V1 tree canopy (vegetation tree) silhouette overlaps a building / stall / yard tree / tall prop
 *     (> 0.10 tile²) or another tree (> 0.30 tile²)
 *  V2 yard tree (id200 tanaman pohon/bambu) overlaps a building or stall (> 0.25 tile²)
 *  V3 stall / tent / gerobak (awning) silhouette overlaps a building, stall or tall prop (> 0.05 tile²),
 *     or its awning apron (footprint grown 0.5 to the front, 0.25 to the sides/back) touches another
 *     solid footprint
 *  V4 building silhouettes overlap by more than 20% of the smaller one
 *  V5 a life NPC / quest NPC body (0.6 x 1.7 screen tiles at its stand point) is covered > 20% by
 *     sprites drawn in front of it (higher x+z), or the stand point is inside a solid footprint
 *  V6 terrain: buildings, stalls and trees not on road/sidewalk/drain/river; props not on road/drain/river
 *  V7 grid snap: buildings, stalls and trees on a 0.5 grid, other props on 0.25
 *  V8 door faces the road: the 2.5 tiles in front of a building (+z for rotation 0, +x for 90) reach
 *     sidewalk/plaza/road, and the tile right in front is not inside a solid
 *  V9 reachability (BFS, 0.5 grid, runtime style.reason dummy like canStand): door/interactable use
 *     points, NPC stand points, spawns, home spawns and npcPaths points are reachable from spawn 1
 *  V10 life NPC sites still bind to the same objects (pattern first match must not drift)
 * CLI: node tools/njh-visual-bounds-check.cjs [--masks file] [--city file] [--json]
 */
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const args=process.argv.slice(2);const opt=(n,d)=>{const i=args.indexOf(n);return i>=0?args[i+1]:d;};
const ROOT=path.resolve(__dirname,'..'),WB=path.join(ROOT,'world-builder'),PREVIEW=path.join(WB,'njh-map-preview');
const CITY=opt('--city',path.join(PREVIEW,'city/njh-semesta-map-draft1.with-pending-assets.city.json'));
const MASKS=opt('--masks',path.join(ROOT,'tests/fixtures/njh-sprite-masks.json'));
const S2=Math.SQRT2;
const FLAT=/zebra|marka|jalan_garis|aspal|trotoar_|gorong|manhole|selokan|ground\//i;
const STALL=/lapak(?!_silver|.manusia)|tenda|gerobak|booth|payung_pedagang|br-warung|br-lapak|siomay_cart/i; // lapak_silver is a 1x1 pedestal, no awning
const YARDTREE=/tanaman_pohon|rumpun_bambu/i;
// Expected binding of each life NPC site (first pattern match in object order, see semesta-life-play.js SITES)
const SITE_BIND={pasar_ikan:[/pasar.?ikan|fish.?market/i,'jakarta-v3-4942'],loak:[/toko.?loak|babeh|pawnshop/i,'njh-toko-loak'],
 siomay_batagor:[/siomay|batagor/i,'njh-lapak-siomay-batagor'],hansip:[/hansip|satpam|security.guard/i,'ref-north-row-a'],
 job_silver:[/manusia.?silver|street.performer/i,null],job_pak_ogah:[/pak.?ogah/i,null],job_kang_parkir:[/kang.?parkir|parking.attendant/i,null],
 kost:[/kost|kos_|boarding.?room|cove|kamar.?sewa/i,'njh-kos-noor'],tent:[/tenda|hobo.?tent|hobo.?camp/i,null],
 charity:[/sedekah|donation|sumbangan|kotak.?amal/i,'njh-kotak-amal-anchor'],minimarket:[/minimarket|njh.?mart|swalayan|supermarket/i,'njh-minimarket'],
 fish:[/sungai|river|danau|kolam|fishing|mancing/i,null],bench:[/bench|kursi.?taman|bangku/i,null],coffee:[/kopi|coffee|kafe|cafe/i,null],
 public_wc:[/wc.umum|public.?toilet|toilet.umum/i,'njh-wc-umum']};
const LIFE=[['npc_silver','job_silver'],['npc_ogah','job_pak_ogah'],['npc_parkir','job_kang_parkir'],['npc_siomay','siomay_batagor',[0,1]],
 ['npc_pasar','pasar_ikan',[0,1.8]],['npc_loak','loak',[0,2.6]],['npc_hansip','hansip']];
function runtime(){
 const window={};
 const ctx=vm.createContext({window,globalThis:window,Map,Set,Math,Number,Array,Object,JSON,WeakMap,String,console});
 for(const n of ['style-rules.js','map-terrain.js','world-physics.js','semesta-traffic.js','semesta-traffic-catalog.js'])
  vm.runInContext(fs.readFileSync(path.join(WB,n),'utf8'),ctx,{filename:n});
 return {style:window.VLWorldStyle,physics:window.VLWorldPhysics};
}
function snapshot(){
 for(const p of [path.join(PREVIEW,'catalog-snapshot.json'),path.join(ROOT,'tools/njh-catalog-snapshot.json')])
  if(fs.existsSync(p))return JSON.parse(fs.readFileSync(p,'utf8'));
 throw new Error('catalog snapshot missing');
}
const name=o=>[o.name,o.label,o.asset,o.subtype,o.questId,...(Array.isArray(o.tags)?o.tags:[])].filter(Boolean).join(' ');
function check({city=CITY,masks=MASKS}={}){
 const {style,physics}=runtime();
 const catalog=new Map(snapshot().assets.map(a=>[a.file,a]));
 const raw=JSON.parse(fs.readFileSync(city,'utf8'));const doc=raw.record?.document||raw;
 const meta=JSON.parse(fs.readFileSync(path.join(PREVIEW,'njh-map-meta.json'),'utf8'));
 const M=JSON.parse(fs.readFileSync(masks,'utf8'));const STEP=M.step;
 const map=JSON.parse(JSON.stringify(doc.map));map.unbounded=false;
 const tiles=new Map((map.terrain.cells||[]).map(c=>[c.c+','+c.r,c.type]));
 const tile=(x,z)=>tiles.get(Math.floor(x)+','+Math.floor(z))||map.terrain.default||'grass';
 const objs=doc.objects;const errors=[],warns=[];const E=(rule,msg)=>errors.push(rule+' '+msg);
 const byMask=new Map();
 for(const m of M.objects){const cells=new Set();let i0=1e9,i1=-1e9,j0=1e9,j1=-1e9;
  for(const [j,runs] of m.rows)for(const [a,b] of runs)for(let i=a;i<=b;i++){cells.add(i*4096+j);i0=Math.min(i0,i);i1=Math.max(i1,i);j0=Math.min(j0,j);j1=Math.max(j1,j);}
  byMask.set(m.id,{m,cells,i0,i1,j0,j1});}
 const skip=new Set(['avatar','npc','pedestrian','crowd','quest_npc','vehicle','marker']);
 const list=[];
 for(const o of objs){
  if(skip.has(o.type))continue;const e=byMask.get(o.id);
  if(!e||e.m.asset!==o.asset||FLAT.test(name(o)))continue;
  const cat=style.category(o,catalog);if(['ground','actor','marker','vehicle'].includes(cat))continue;
  const fp=style.footprint(o,catalog);const h=(e.j1-e.j0+1)*STEP;
  const kind=YARDTREE.test(o.asset)?'yardtree':cat==='tree'?'tree':STALL.test(name(o))?'stall':cat==='building'?'building':h<1.3?'small':'prop';
  const [sx,sy]=[(o.x-o.z)/S2,-(o.x+o.z)*0.35355339];
  list.push({o,id:o.id,name:o.name||o.id,x:+o.x,z:+o.z,fp,cat,kind,e,di:Math.round(sx/STEP),dj:Math.round(sy/STEP),solid:physics.solid(o)&&o.collision!==false});
 }
 const ov=(a,b)=>{
  const A=a.e,B=b.e;
  if(A.i1+a.di<B.i0+b.di||B.i1+b.di<A.i0+a.di||A.j1+a.dj<B.j0+b.dj||B.j1+b.dj<A.j0+a.dj)return 0;
  const [s,g]=A.cells.size<B.cells.size?[a,b]:[b,a];let n=0;
  for(const k of s.e.cells){const i=Math.round(k/4096),j=k-i*4096;const ci=i+s.di-g.di,cj=j+s.dj-g.dj;if(g.e.cells.has(ci*4096+cj))n++;}
  return n*STEP*STEP;
 };
 const area=a=>a.e.cells.size*STEP*STEP;
 const tall=k=>['building','stall','yardtree','tree','prop'].includes(k);
 for(let i=0;i<list.length;i++)for(let j=i+1;j<list.length;j++){
  const a=list[i],b=list[j];
  if(Math.abs((a.x-a.z)-(b.x-b.z))>16||Math.abs((a.x+a.z)-(b.x+b.z))>30)continue;
  const k=[a.kind,b.kind];const has=x=>k.includes(x);const other=x=>a.kind===x?b:a;
  if(!(tall(a.kind)&&tall(b.kind)))continue;
  const A=ov(a,b);if(A<0.05)continue;
  const tag=`${a.id} (${a.name}) x ${b.id} (${b.name}) ${A.toFixed(2)} tile²`;
  if(has('tree')){
   const o=other('tree');const lim=['building','stall','yardtree'].includes(o.kind)?0.10:0.30;
   if(A>lim)E('V1',`tree canopy overlaps ${o.kind}: ${tag}`);continue;
  }
  if(has('yardtree')&&(has('building')||has('stall'))){if(A>0.25)E('V2',`yard tree overlaps ${other('yardtree').kind}: ${tag}`);continue;}
  if(has('stall')&&(has('building')||has('prop')||a.kind===b.kind)){E('V3',`awning/stall silhouette overlaps ${other('stall').kind}: ${tag}`);continue;}
  if(a.kind==='building'&&b.kind==='building'&&A>0.2*Math.min(area(a),area(b)))E('V4',`buildings overlap ${(100*A/Math.min(area(a),area(b))).toFixed(0)}%: ${tag}`);
 }
 // V3 apron
 for(const s of list.filter(x=>x.kind==='stall')){
  const rot=((+s.o.rotation||0)%360+360)%360;const [w,d]=s.fp;
  let r={x0:s.x-w/2-.25,x1:s.x+w/2+.25,z0:s.z-d/2-.25,z1:s.z+d/2+.25};
  if(rot===90)r.x1+=.25;else r.z1+=.25;
  for(const o of list){if(o===s||!o.solid||o.kind==='small')continue;
   const q={x0:o.x-o.fp[0]/2,x1:o.x+o.fp[0]/2,z0:o.z-o.fp[1]/2,z1:o.z+o.fp[1]/2};
   if(r.x0<q.x1-1e-6&&r.x1>q.x0+1e-6&&r.z0<q.z1-1e-6&&r.z1>q.z0+1e-6)E('V3',`no awning clearance: ${s.id} (${s.name}) apron touches ${o.id} (${o.name})`);}
 }
 // V6 terrain + V7 grid
 for(const a of list){
  const [w,d]=a.fp;const bad=new Set();
  const ban=['building','stall','tree','yardtree'].includes(a.kind)?['road','sidewalk','drain','river','water']:['road','drain','river','water'];
  if(a.kind==='tree'||a.kind==='yardtree'){const t=tile(a.x,a.z);if(ban.includes(t))bad.add(t);}
  else for(let c=Math.floor(a.x-w/2+.08);c<Math.ceil(a.x+w/2-.08);c++)for(let r=Math.floor(a.z-d/2+.08);r<Math.ceil(a.z+d/2-.08);r++){const t=tiles.get(c+','+r)||'grass';if(ban.includes(t))bad.add(t);}
  if(bad.size)E('V6',`${a.kind} ${a.id} (${a.name}) @${a.x},${a.z} sits on ${[...bad].join('/')}`);
  const g=['building','stall','tree','yardtree'].includes(a.kind)?.5:.25;
  // Kost Cove keeps its authored spot: player home spawn + lobby door are pinned to it (tests/njh-map-preview)
  if(a.id==='njh-kos-noor')continue;
  if(Math.abs(a.x/g-Math.round(a.x/g))>1e-6||Math.abs(a.z/g-Math.round(a.z/g))>1e-6)E('V7',`${a.kind} ${a.id} (${a.name}) @${a.x},${a.z} is off the ${g} grid`);
 }
 // canStand / blocked exactly like the runtime (builder.js spawnWorldAdapter + style.reason dummy)
 const blocked=(x,z)=>!!style.reason({id:'__hobo-tent__',type:'sprite',name:'Hobo tent',x,z,w:2.45,d:2.45,collision:true},objs,map,catalog);
 const canStand=(x,z)=>!['road','water','river','drain'].includes(tile(x,z))&&!blocked(x,z);
 const inSolid=(x,z)=>list.find(o=>o.solid&&Math.abs(x-o.x)<o.fp[0]/2&&Math.abs(z-o.z)<o.fp[1]/2);
 // V8 door faces road
 for(const b of list.filter(x=>x.kind==='building')){
  const rot=((+b.o.rotation||0)%360+360)%360;const f=rot===90?[1,0]:rot===270?[-1,0]:rot===180?[0,-1]:[0,1];
  const half=(f[0]?b.fp[0]:b.fp[1])/2;let ok=false;
  for(let t=0.25;t<=2.5;t+=.25){const x=b.x+f[0]*(half+t),z=b.z+f[1]*(half+t);if(['sidewalk','plaza','road'].includes(tile(x,z))){ok=true;break;}}
  if(!ok)E('V8',`building ${b.id} (${b.name}) front (${rot===90?'+x':'+z'}) does not face a street/gang/plaza within 2.5 tiles`);
  const fx=b.x+f[0]*(half+.5),fz=b.z+f[1]*(half+.5);const s=inSolid(fx,fz);
  if(s&&s!==b)E('V8',`building ${b.id} (${b.name}) door side blocked by ${s.id} (${s.name})`);
 }
 // V10 site binding + life NPC stand points (findLanding + 0.7 like semesta-life-play.js)
 const sitePos={};
 for(const [sid,[re,want]] of Object.entries(SITE_BIND)){
  const f=objs.find(o=>re.test(name(o)));
  if(want&&(!f||f.id!==want))E('V10',`site ${sid} now binds ${f?f.id+' ('+f.name+')':'nothing'} instead of ${want}`);
  sitePos[sid]=f;
 }
 const findLanding=(x,z)=>{for(let rad=0;rad<=3;rad++)for(let st=0;st<8;st++){const a=st*Math.PI/4;const nx=Math.round((x+Math.cos(a)*rad)*2)/2,nz=Math.round((z+Math.sin(a)*rad)*2)/2;if(canStand(nx,nz))return {x:nx,z:nz};}return {x,z};};
 const npcs=[];
 for(const [id,sid,land] of LIFE){const f=sitePos[sid];if(!f)continue;const p=findLanding(+f.x+(land?.[0]||0),+f.z+(land?.[1]||0));npcs.push({id,site:sid,source:f.id,x:p.x+.7,z:p.z+.7});}
 for(const o of objs)if(['quest_npc','npc'].includes(o.type))npcs.push({id:o.id,site:'object',x:+o.x,z:+o.z});
 for(const n of npcs){
  const s=inSolid(n.x,n.z);if(s)E('V5',`${n.id} stands inside ${s.id} (${s.name}) @${n.x},${n.z}`);
  const ni=Math.round((n.x-n.z)/S2/STEP),nj=Math.round(-(n.x+n.z)*0.35355339/STEP);
  let tot=0,hit=0;const by=new Map();
  const front=list.filter(o=>o.x+o.z>n.x+n.z+1e-6&&Math.abs((o.x-o.z)-(n.x-n.z))<12);
  for(let i=-3;i<=3;i++)for(let j=0;j<=17;j++){tot++;const I=ni+i,J=nj+j;
   const o=front.find(o=>o.e.cells.has((I-o.di)*4096+(J-o.dj)));if(o){hit++;by.set(o.id,(by.get(o.id)||0)+1);}}
  n.cover=hit/tot;n.coveredBy=[...by.keys()];
  if(n.cover>0.2)E('V5',`${n.id} (${n.site}) @${n.x},${n.z} is ${(100*n.cover).toFixed(0)}% hidden behind ${[...by.entries()].sort((a,b)=>b[1]-a[1]).map(e=>e[0]).join(', ')}`);
 }
 // V9 reachability
 const wb=map.worldBounds,G=.5;const free=new Map();
 const pass=(a,b)=>{const k=a+','+b;if(free.has(k))return free.get(k);const x=a*G,z=b*G;
  const v=x>=wb.minX&&x<wb.maxX&&z>=wb.minZ&&z<wb.maxZ&&!['river','water'].includes(tile(x,z))&&!list.some(o=>o.solid&&Math.abs(x-o.x)<o.fp[0]/2+.2&&Math.abs(z-o.z)<o.fp[1]/2+.2);
  free.set(k,v);return v;};
 const sp=(meta.spawns||[])[0];const seen=new Set();const q=[[Math.round(sp.x/G),Math.round(sp.z/G)]];seen.add(q[0].join(','));
 while(q.length){const [a,b]=q.pop();for(const [da,db] of [[1,0],[-1,0],[0,1],[0,-1]]){const n=[a+da,b+db],k=n.join(',');if(seen.has(k)||!pass(...n))continue;seen.add(k);q.push(n);}}
 const reach=(x,z)=>{for(let a=Math.round(x/G)-2;a<=Math.round(x/G)+2;a++)for(let b=Math.round(z/G)-2;b<=Math.round(z/G)+2;b++)if(seen.has(a+','+b)&&Math.abs(a*G-x)+Math.abs(b*G-z)<=1.01)return true;return false;};
 const pts=[];
 for(const d of meta.doors||[])if(d.usePoint)pts.push(['door '+d.doorId,...d.usePoint]);
 for(const it of meta.interactables||[])if(it.usePoint)pts.push(['use '+it.id,...it.usePoint]);
 for(const s of meta.spawns||[])pts.push(['spawn '+s.id,s.x,s.z]);
 for(const h of meta.homes||[])if(Array.isArray(h.homeSpawn))pts.push(['home '+h.player,...h.homeSpawn]);
 for(const p of meta.npcPaths||[])for(const [x,z] of p.points)pts.push(['path '+p.id,x,z]);
 for(const n of npcs)pts.push(['npc '+n.id,n.x,n.z]);
 for(const [id,x,z] of pts)if(!reach(x,z))E('V9',`${id} @${x},${z} not reachable from spawn`);
 return {errors,warns,npcs,objects:list.length,reachable:seen.size};
}
module.exports={check};
if(require.main===module){
 const r=check();
 if(args.includes('--json'))console.log(JSON.stringify(r,null,1));
 else{for(const n of r.npcs)console.log(`  npc ${n.id.padEnd(22)} ${String(n.x).padStart(6)},${String(n.z).padEnd(6)} cover ${(100*n.cover).toFixed(0)}% ${n.coveredBy.join(' ')}`);
  for(const e of r.errors)console.log('  FAIL '+e);
  const by={};for(const e of r.errors){const k=e.split(' ')[0];by[k]=(by[k]||0)+1;}
  console.log(r.errors.length?'FAIL':'OK',r.objects,'objects',JSON.stringify(by));}
 process.exitCode=r.errors.length?1:0;
}
