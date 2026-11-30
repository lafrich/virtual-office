// Strict overlap audit of the NJH map (runs the offline bundle in headless Chrome).
//   node tools/offline/overlap-audit.mjs [--www offline-www] [--out file.json] [--region minX,maxX,minZ,maxZ] [--strict]
// Reports: (1) footprint intersections between solid objects, (2) sprite pairs whose
// alpha-trimmed screen rects overlap while the draw order disagrees with the iso
// footprint order, (3) art much larger than its footprint (needs art / Ellen).
// Exit code 1 with --strict when (1) or (2) is non-empty.
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {launch,startServer,waitWorld,sleep} from './harness.mjs';
const HERE=path.dirname(fileURLToPath(import.meta.url));
const arg=(n,d)=>{const i=process.argv.indexOf(n);return i>0?process.argv[i+1]:d;};
const WWW=path.resolve(HERE,'../..',arg('--www','offline-www'));
const OUT=arg('--out','/workspace/njh-apk/overlap-audit.json');
const REGION=arg('--region',null)?.split(',').map(Number);
const PORT=Number(arg('--port','8961'));
const srv=await startServer(WWW,PORT,{capacitorLike:true});
const H=await launch({mode:'offline',size:'land',root:WWW,port:PORT});const p=H.p;
await p.goto(H.base+'/virtual-office/mainkan/index.html?fresh=1');const fr=await waitWorld(p,{});
await sleep(4000);
const L=await fr.evaluate(async()=>{const R=window.VLNjhMapPreviewRuntime;R.focus(-30,45,60);await new Promise(r=>setTimeout(r,2500));return {objs:R.layout(),cam:R.camInfo(),map:R.map(),sprites:R.spriteOverlaps({})};});
await H.b.close();srv.close();
export const SKIP_CAT=new Set(['actor','marker','vehicle','ground']);
const flat=o=>/zebra|marka|jalan_garis|aspal|trotoar_|gorong|manhole|selokan|ground\//i.test(o.asset+' '+o.name)||o.layer==='ground'||o.layer==='road';
const objs=L.objs.filter(o=>o.fp&&!SKIP_CAT.has(o.cat)&&!['marker','avatar','npc','pedestrian','crowd','quest_npc','vehicle'].includes(o.type));
const rect=o=>({x0:o.x-o.fp[0]/2,x1:o.x+o.fp[0]/2,z0:o.z-o.fp[1]/2,z1:o.z+o.fp[1]/2});
const inR=o=>!REGION||(o.x>=REGION[0]&&o.x<=REGION[1]&&o.z>=REGION[2]&&o.z<=REGION[3]);
const E=0.02;const fpHits=[],depthBad=[],big=[];
for(let i=0;i<objs.length;i++)for(let j=i+1;j<objs.length;j++){
 const a=objs[i],b=objs[j];if(!inR(a)&&!inR(b))continue;
 if(flat(a)||flat(b))continue;
 const A=rect(a),B=rect(b);
 const ix=Math.min(A.x1,B.x1)-Math.max(A.x0,B.x0),iz=Math.min(A.z1,B.z1)-Math.max(A.z0,B.z0);
 if(ix>E&&iz>E)fpHits.push({a:a.id,b:b.id,an:a.name,bn:b.name,area:+(ix*iz).toFixed(2),A:[a.x,a.z,a.fp],B:[b.x,b.z,b.fp]});
}
// pixel-accurate sprite overlaps (opaque pixels of two static sprites on the same screen point)
// HARD (must be 0): footprint intersection, wrong draw order, front sprite covering the
// back sprite's base band (lowest 35%: ground contact, door, counter), or two sprites side by
// side (centre depth within 1.5 tiles) interpenetrating. SOFT: a front object hiding only the
// upper part (roof/canopy) of something farther back — normal iso occlusion, reported only.
const STRICT=arg('--strict-region',null)?.split(',').map(Number);
const inS=o=>STRICT&&o.x>=STRICT[0]&&o.x<=STRICT[1]&&o.z>=STRICT[2]&&o.z<=STRICT[3];
const byId=new Map(L.objs.map(o=>[o.id,o]));const spriteHits=[],hard=[],soft=[];
const depth=o=>(o.x+o.z)/Math.SQRT2;
for(const h of L.sprites){
 const a=byId.get(h.a),b=byId.get(h.b);if(!a||!b)continue;if(!inR(a)&&!inR(b))continue;if(flat(a)||flat(b))continue;
 let truth=0;
 if(a.fp&&b.fp){const A=rect(a),B=rect(b);
  const bF=B.x0>=A.x1-E||B.z0>=A.z1-E,aF=A.x0>=B.x1-E||A.z0>=B.z1-E;truth=bF&&!aF?1:aF&&!bF?-1:0;}
 const drawn=b.order>a.order?1:b.order<a.order?-1:0;
 const wrong=!!truth&&drawn!==truth;
 const front=(truth||drawn)>0?'b':'a';
 const baseCover=front==='b'?h.baseA:h.baseB;
 const side=Math.abs(depth(a)-depth(b))<1.5;
 const reasons=[];if(wrong)reasons.push('wrong-order');if(baseCover>0.05)reasons.push('covers-base');if(side&&h.area>0.05)reasons.push('side-by-side');
 if(inS(a)||inS(b))reasons.push('strict-region');
 const rec={...h,front:front==='b'?h.b:h.a,baseCover,reasons};spriteHits.push(rec);
 if(wrong)depthBad.push(rec);
 (reasons.length?hard:soft).push(rec);
}
for(const o of objs){if(!inR(o)||!o.ab||flat(o))continue;
 // screen width of the footprint diamond (ortho iso: (w+d)/√2 world units across)
 const fpW=(o.fp[0]+o.fp[1])/Math.SQRT2, scrW=(o.ab[2]-o.ab[0])/2*(L.cam.r-L.cam.l)/(L.cam.zoom||1);
 if(o.cat!=='tree'&&scrW>fpW*1.35+0.3)big.push({id:o.id,name:o.name,asset:o.asset,fp:o.fp,artTiles:+scrW.toFixed(2),fpTiles:+fpW.toFixed(2)});
}
const res={region:REGION,objects:objs.length,footprintOverlaps:fpHits.length,spriteOverlaps:spriteHits.length,hardSprite:hard.length,softSprite:soft.length,hard,soft,depthErrors:depthBad.length,spriteHits,artBiggerThanFootprint:big.length,fpHits,depthBad,big,cam:L.cam,map:L.map};
fs.writeFileSync(OUT,JSON.stringify(res,null,1));
console.log(JSON.stringify({objects:objs.length,footprintOverlaps:fpHits.length,spriteOverlaps:spriteHits.length,hardSprite:hard.length,softSprite:soft.length,depthErrors:depthBad.length,artBigger:big.length,out:OUT}));
if(process.argv.includes('--strict')&&(fpHits.length||depthBad.length||hard.length))process.exitCode=1;
