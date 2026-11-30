'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const PX=Math.SQRT2/64, PY=PX*2/Math.sqrt(3);
const r=v=>+v.toFixed(3);
const read=rel=>fs.readFileSync(path.join(root,rel),'utf8');
const city=JSON.parse(read('world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'));
const objects=city.record.document.objects;
const byId=Object.fromEntries(objects.map(o=>[o.id,o]));
const meta=JSON.parse(read('world-builder/njh-map-preview/njh-map-meta.json'));

test('approved swaps: prayer mat and siomay cart replace placeholders',()=>{
 const mat=byId['njh-penanda-doa'];
 assert.equal(mat.asset,'pipeline:id_mainkan_prayer_mat');
 assert.equal(mat.width,r(101*PX));
 assert.equal(mat.width,2.232);
 assert.equal(mat.height,3.674);
 assert.ok(!objects.some(o=>o.asset==='object:njh_penanda_doa'),'old penanda asset must not remain on the map');
 const cart=byId['njh-lapak-siomay-batagor'];
 assert.equal(cart.asset,'pipeline:id_mainkan_siomay_cart');
 assert.equal(cart.width,2.232);
 assert.equal(cart.height,3.674);
 assert.notEqual(cart.asset,'pipeline:lapak_tas');
 // backup of the 4 placeholder views exists; live folder is gone
 const bak=path.join(root,'world-builder/njh-map-preview/props/_backup-20261122/njh_penanda_doa');
 for(const dir of ['sw','se','ne','nw'])
  assert.ok(fs.existsSync(path.join(bak,'njh_penanda_doa_'+dir+'.png')),dir);
 assert.ok(!fs.existsSync(path.join(root,'world-builder/njh-map-preview/props/njh_penanda_doa/njh_penanda_doa_sw.png')));
 assert.equal(meta.assetKeyMapping['object:obj-njh-penanda-doa'],'pipeline:id_mainkan_prayer_mat');
 assert.ok(!(meta.pendingAssets||[]).some(row=>row.asset==='object:njh_penanda_doa'||row.id==='njh-penanda-doa'));
 const pray=meta.interactables.find(x=>x.objectId==='njh-penanda-doa');
 assert.equal(pray.asset,'pipeline:id_mainkan_prayer_mat');
 // placement 1 Dec 2026 (preview/njh-apk-placement): mat moved next to the Mushola (visual-bounds V1/V5 fix)
 assert.deepEqual(pray.usePoint,[-20.5,28.0]);
 const siomay=meta.interactables.find(x=>x.objectId==='njh-lapak-siomay-batagor');
 assert.equal(siomay.asset,'pipeline:id_mainkan_siomay_cart');
 // offline 0.1.2: cart moved to the market's south edge (-25.5,40.5) so it no longer stacks on the tents
 // placement 1 Dec 2026: cart re-snapped inside Pasar Barat so its NPC stands in front (visual-bounds V5)
 assert.deepEqual(siomay.usePoint,[-12.5,36.0]);
});

test('vehicle catalog uses real PNG sizes and play art does not clamp to footprint',()=>{
 const sandbox={};
 new Function('window',read('world-builder/semesta-traffic-catalog.js'))(sandbox);
 const C=sandbox.VLSemestaCatalog;
 assert.equal(C.imagesPublished,true);
 for(const v of C.vehicles)assert.equal(v.published,true,v.id);
 const gojek=C.vehicle('gojek');
 assert.deepEqual(gojek.size,[60,87]);
 assert.deepEqual(gojek.pivot,[30,75]);
 const maxim=C.vehicle('maxim_pax');
 assert.deepEqual(maxim.size,[54,92]);
 assert.deepEqual(maxim.pivot,[27,80]);
 const sedan=C.vehicle('sedan_red');
 assert.deepEqual(sedan.size,[146,138]);
 assert.deepEqual(sedan.pivot,[73,100]);
 const taxi=C.vehicle('taxi_bluebird');
 assert.deepEqual(taxi.size,[152,148]);
 const art=read('world-builder/semesta-traffic-art.js');
 const graphic=art.slice(art.indexOf('function vehicleGraphic'),art.indexOf('const jobColor'));
 assert.ok(!graphic.includes('footprint[0]*.95')&&!graphic.includes('artFootprint[0]*.95'));
 assert.ok(graphic.includes('naturalWidth')||graphic.includes('naturalWidth*PX')||graphic.includes('imageWidth*PX'));
 assert.ok(graphic.includes('manifest-pivot'));
 assert.ok(!graphic.includes('wheelGround?.contact'));
 assert.ok(graphic.includes('mesh.visible=false'));
 assert.ok(graphic.includes('preloadVehicle'));
 assert.ok(!graphic.includes("size:spec.size,pivot:spec.pivot}]:[])"));
 assert.equal(byId.sedan.vehicleId,'sedan_red');
 assert.ok(!byId['njh-vehicle-angkot']);
 const prev=read('world-builder/njh-map-preview.js');
 assert.ok(prev.includes("VEHICLE_ID_ALIASES=Object.freeze({'njh-vehicle-angkot':'sedan'})"));
});

test('pending interiors toast Belum buka and never enter a fallback',()=>{
 const js=read('world-builder/njh-map-preview.js')+read('world-builder/njh-play-interiors.js')+read('world-builder/builder.js');
 assert.ok(js.includes("const BELUM_BUKA='Belum buka'"));
 assert.ok(js.includes("tell('Belum buka')")||js.includes("reason:closed.reason||'Belum buka'"));
 assert.ok(js.includes('if(r?.closed)'));
});

test('dailyWageCap is 150000 with a raised validator clamp',()=>{
 const schema=read('shared/gameplay-schema.js');
 assert.ok(schema.includes('dailyWageCap:150000')||schema.includes('dailyWageCap: 150000'));
 assert.ok(schema.includes('int(jobs.dailyWageCap,0,1000000,150000)'));
 const gp=JSON.parse(read('jiwa/gameplay.json'));
 assert.equal(gp.modules.jobs.dailyWageCap,150000);
 const eng=read('jiwa/foundation-engine.js');
 assert.ok(eng.includes('dailyWageCap:int(settings.dailyWageCap,0,1000000,150000)'));
});

test('Kang Parkir and Manusia Silver sit on r=41.5, trees left door/use/spawn tiles',()=>{
 assert.equal(byId['ref-ambient-9'].z,41.5);
 assert.equal(byId['ref-ambient-11'].z,41.5);
 // offline 0.1.2: trees re-placed by tools/offline/layout (their canopies covered Toko Loak, stalls and houses)
 // placement 1 Dec 2026: trees re-placed on visual bounds (canopy off roofs, >=2x LGR human height, grid snap)
 const moved={
  'jakarta-green-v5-22249':[10.0,49.0],
  'jakarta-green-v5-22258':[23.0,55.5],
  'jakarta-green-v5-22445':[-18.0,50.0],
  'jakarta-green-v5-22447':[22.0,57.0],
  'jakarta-green-v5-22452':[31.0,56.0],
  'jakarta-green-v5-22589':[-28.0,49.0]
 };
 for(const [id,pos] of Object.entries(moved)){
  assert.equal(byId[id].x,pos[0],id+' x');
  assert.equal(byId[id].z,pos[1],id+' z');
 }
});

test('pipeline catalog exposes prayer mat and siomay cart at the iso lock',()=>{
 const js=read('world-builder/pipeline-catalog.js');
 assert.ok(js.includes('"id":"id_mainkan_prayer_mat"'));
 assert.ok(js.includes('"id":"id_mainkan_siomay_cart"'));
 assert.ok(js.includes('"footprint":[2,1]'));
 assert.ok(js.includes('"width":2.232'));
 assert.ok(js.includes('"height":3.674'));
});
