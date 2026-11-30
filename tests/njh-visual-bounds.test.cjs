'use strict';
/* Bug 30 Nov / 1 Dec 2026 (Ichsan on the phone): trees covering roofs, awnings over the next stall,
 * Ibu Pasar and Babeh Loak hidden behind their stalls. Cause: placement checks used footprints only.
 * Rule: placement checks use VISUAL bounds (renderer silhouettes) and are reviewed at phone scale.
 * Check: tools/njh-visual-bounds-check.cjs (V1-V10) must be clean on the preview map, and must catch
 * the old cases. */
const test=require('node:test');const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),cp=require('node:child_process');
const {check}=require('../tools/njh-visual-bounds-check.cjs');
const ROOT=path.resolve(__dirname,'..');
const CITY=path.join(ROOT,'world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json');
const MASKS=path.join(__dirname,'fixtures/njh-sprite-masks.json');
const tmp=(name,data)=>{const p=path.join(os.tmpdir(),`njh-vb-${process.pid}-${name}`);fs.writeFileSync(p,typeof data==='string'?data:JSON.stringify(data));return p;};

test('preview map: no visual-bounds errors (V1-V10)',()=>{
 const r=check({city:CITY,masks:MASKS});
 assert.deepEqual(r.errors,[]);
 const n=Object.fromEntries(r.npcs.map(n=>[n.id,n]));
 for(const id of ['npc_pasar','npc_loak'])assert.ok(n[id]&&n[id].cover<=0.05,id+' visible in front of the stall ('+(n[id]&&n[id].cover)+')');
});

test('tree canopy moved over a roof fails V1',()=>{
 const raw=JSON.parse(fs.readFileSync(CITY,'utf8'));const objs=raw.record.document.objects;
 const tree=objs.find(o=>/^vegetation:pohon_mahoni_L/.test(o.asset));const house=objs.find(o=>o.id==='njh-mushola');
 const M=JSON.parse(fs.readFileSync(MASKS,'utf8'));
 tree.x=house.x-2;tree.z=house.z-3;   // just behind the roof: the canopy draws over it
 const r=check({city:tmp('tree.json',raw),masks:MASKS});
 assert.ok(r.errors.some(e=>e.startsWith('V1')&&e.includes(tree.id)),r.errors.join('\n'));
 void M;
});

test('stall in front of Ibu Pasar fails V5',()=>{
 const raw=JSON.parse(fs.readFileSync(CITY,'utf8'));const objs=raw.record.document.objects;
 const base=check({city:CITY,masks:MASKS});const ibu=base.npcs.find(n=>n.id==='npc_pasar');
 const stall=objs.find(o=>o.id==='jakarta-v3-13369');stall.x=ibu.x+0.5;stall.z=ibu.z+1.5;
 const r=check({city:tmp('npc.json',raw),masks:MASKS});
 assert.ok(r.errors.some(e=>e.startsWith('V5 npc_pasar')||e.startsWith('V10')),r.errors.join('\n'));
});

test('the 63954e5 map (before this pass) is caught',{skip:!fs.existsSync(path.join(ROOT,'.git'))&&'no git'},()=>{
 let city,masks;
 try{city=cp.execSync('git show 63954e5:world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json',{cwd:ROOT,maxBuffer:1<<28}).toString();
  masks=cp.execSync('git show 63954e5:tests/fixtures/njh-sprite-masks.json',{cwd:ROOT,maxBuffer:1<<28}).toString();}
 catch{return;}
 const r=check({city:tmp('old.json',city),masks:tmp('oldm.json',masks)});
 const rules=new Set(r.errors.map(e=>e.split(' ')[0]));
 for(const k of ['V1','V5'])assert.ok(rules.has(k),'old map should fail '+k+': '+[...rules]);
});
