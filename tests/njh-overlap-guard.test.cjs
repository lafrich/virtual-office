'use strict';
// node tests/njh-overlap-guard.test.cjs
// Overlap guard for the NJH step-2 city (offline APK branch).
//  error : two map objects stack on screen (Ichsan, 30 Nov: "asset masih tumpang tindih").
//  cause : stalls/houses spaced closer than their art, tree canopies over roofs, footprints sharing tiles.
//  rule  : (1) no two footprints intersect; (2) no sprite covers the lowest 35% (the base) of the sprite
//          behind it; (3) no two sprites at about the same depth (<1.5 tiles) overlap; (4) inside the market
//          block (x -31..-11, z 20..40.9) no two sprites overlap at all (>0.02 tile²) and no tree canopy;
//          (4b) the same zero-overlap rule holds in Pasar Timur (east expansion, x -6..14, z 20..40.9);
//          (5) the depth sort key (x+z of the root) must agree with the footprint front/back order.
//  check : this test, using tests/fixtures/njh-sprite-masks.json (camera-facing silhouettes exported from
//          the real renderer by tools/offline/export-masks.mjs; re-export when art or scale changes), and
//          the browser audit tools/offline/overlap-audit.mjs --strict on a built bundle.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const ROOT=path.resolve(__dirname,'..');
const city=JSON.parse(fs.readFileSync(path.join(ROOT,'world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'),'utf8'));
const M=JSON.parse(fs.readFileSync(process.env.NJH_MASKS||path.join(__dirname,'fixtures/njh-sprite-masks.json'),'utf8'));
const S2=Math.SQRT2,STEP=M.step;
const FLAT=['zebra','marka','jalan_garis','aspal','trotoar_','gorong','manhole','selokan','ground/'];
const isFlat=o=>{const s=((o.asset||'')+' '+(o.name||'')).toLowerCase();return FLAT.some(k=>s.includes(k));};
const MARKETS=[[-31,-11,20,40.9],[-6,14,20,40.9]];
const inMarket=(x,z)=>MARKETS.some(M=>x>=M[0]&&x<=M[1]&&z>=M[2]&&z<=M[3]);
const screen=(x,z)=>[(x-z)/S2,-(x+z)*0.35355339];
const byId=new Map(),byAsset=new Map();
for(const m of M.objects){
 const cells=new Set();let i0=1e9,i1=-1e9,j0=1e9,j1=-1e9;
 for(const [j,runs] of m.rows)for(const [a,b] of runs)for(let i=a;i<=b;i++){cells.add(i+','+j);i0=Math.min(i0,i);i1=Math.max(i1,i);j0=Math.min(j0,j);j1=Math.max(j1,j);}
 if(!cells.size)continue;
 const e={m,cells,i0,i1,j0,j1,band:j0+(j1-j0+1)*0.35,area:cells.size*STEP*STEP};
 byId.set(m.id,e);if(!byAsset.has(m.asset))byAsset.set(m.asset,e);
}
const objs=city.record.document.objects;
const skip=new Set(['avatar','npc','pedestrian','crowd','quest_npc','vehicle','marker']);
const list=[];const missing=[];
for(const o of objs){
 if(skip.has(o.type))continue;
 const e=byId.get(o.id)&&byId.get(o.id).m.asset===o.asset?byId.get(o.id):null;
 if(!e){if(o.asset&&!isFlat(o))missing.push(o.id);continue;}
 if(isFlat(e.m)||!e.m.fp||['actor','marker','vehicle','ground'].includes(e.m.cat))continue;
 list.push({id:o.id,name:o.name||o.id,x:Number(o.x),z:Number(o.z),fp:e.m.fp,cat:e.m.cat,e});
}
const rect=o=>[o.x-o.fp[0]/2,o.x+o.fp[0]/2,o.z-o.fp[1]/2,o.z+o.fp[1]/2];
function truth(a,b,E=0.02){const A=rect(a),B=rect(b);const bF=B[0]>=A[1]-E||B[2]>=A[3]-E,aF=A[0]>=B[1]-E||A[2]>=B[3]-E;return bF&&!aF?1:aF&&!bF?-1:0;}
function pair(a,b){
 const [ua,va]=screen(a.x,a.z),[ub,vb]=screen(b.x,b.z);
 const dai=Math.round(ua/STEP),daj=Math.round(va/STEP),dbi=Math.round(ub/STEP),dbj=Math.round(vb/STEP);
 const A=a.e,B=b.e;
 if(A.i1+dai<B.i0+dbi||B.i1+dbi<A.i0+dai||A.j1+daj<B.j0+dbj||B.j1+dbj<A.j0+daj)return null;
 let n=0,na=0,nb=0;
 const [sm,bg,sw]=A.cells.size<B.cells.size?[A,B,false]:[B,A,true];
 const oi=sw?dbi-dai:dai-dbi,oj=sw?dbj-daj:daj-dbj;
 for(const k of sm.cells){const [i,j]=k.split(',').map(Number);const ci=i+oi,cj=j+oj;
  if(!bg.cells.has(ci+','+cj))continue;n++;
  const ja=sw?cj:j,jb=sw?j:cj;if(ja<A.band)na++;if(jb<B.band)nb++;}
 const st=STEP*STEP;return {area:n*st,baseA:na*st,baseB:nb*st};
}
const errors=[];
for(const o of list)if(o.cat==='tree'&&(inMarket(o.x,o.z)||inMarket(o.x-1,o.z-1)||inMarket(o.x+1,o.z+1)))
 errors.push(`rule 4 tree canopy in market: ${o.id} ${o.name} @${o.x},${o.z}`);
for(let i=0;i<list.length;i++)for(let j=i+1;j<list.length;j++){
 const a=list[i],b=list[j];
 const A=rect(a),B=rect(b);const ix=Math.min(A[1],B[1])-Math.max(A[0],B[0]),iz=Math.min(A[3],B[3])-Math.max(A[2],B[2]);
 if(ix>0.02&&iz>0.02)errors.push(`rule 1 footprints intersect: ${a.id} (${a.name}) x ${b.id} (${b.name}) area ${(ix*iz).toFixed(2)}`);
 const p=pair(a,b);if(!p||p.area<0.02)continue;
 let t=truth(a,b);const depthT=(b.x+b.z)>(a.x+a.z)?1:(b.x+b.z)<(a.x+a.z)?-1:0;
 if(t!==0&&depthT!==0&&t!==depthT)errors.push(`rule 5 depth order wrong: ${a.id} x ${b.id} (footprint says ${t>0?b.id:a.id} in front)`);
 if(t===0)t=depthT||1;
 const base=t>0?p.baseA:p.baseB;
 if(base>0.05)errors.push(`rule 2 covers base: ${t>0?b.id:a.id} hides ${base.toFixed(2)} tile² of the base of ${t>0?a.id:b.id} (${a.name} | ${b.name})`);
 if(Math.abs((a.x+a.z)-(b.x+b.z))/S2<1.5&&p.area>0.05)errors.push(`rule 3 side by side: ${a.id} x ${b.id} overlap ${p.area.toFixed(2)} (${a.name} | ${b.name})`);
 if((inMarket(a.x,a.z)||inMarket(b.x,b.z))&&p.area>0.02)
  errors.push(`rule 4 market overlap: ${a.id} x ${b.id} ${p.area.toFixed(2)} tile² (${a.name} | ${b.name})`);
}
assert.deepEqual(missing,[],'objects without an exported sprite mask: re-run tools/offline/export-masks.mjs and copy to tests/fixtures/njh-sprite-masks.json');
const wb=city.record.document.map.worldBounds;
for(const o of list){const r=rect(o);if(r[0]<wb.minX||r[1]>wb.maxX||r[2]<wb.minZ||r[3]>wb.maxZ)errors.push(`rule 6 outside the map edge: ${o.id} @${o.x},${o.z}`);}
assert.ok(list.length>100,'guard sees the map ('+list.length+' objects)');
if(errors.length)console.error(errors.join('\n'));
assert.equal(errors.length,0,errors.length+' overlap error(s), see above');
console.log('njh overlap guard ok:',list.length,'objects, 0 footprint/sprite/depth errors');
