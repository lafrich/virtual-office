// node landing.cjs <objectId> <lx,lz> x,z x,z ...   runtime findLanding for a life site object at candidate spots
const fs=require('fs'),path=require('path'),vm=require('vm');
const ROOT=path.resolve(__dirname,'../../..'),WB=path.join(ROOT,'world-builder');
const window={};const ctx=vm.createContext({window,globalThis:window,Map,Set,Math,Number,Array,Object,JSON,WeakMap,String,console});
for(const n of ['style-rules.js','map-terrain.js','world-physics.js'])vm.runInContext(fs.readFileSync(path.join(WB,n),'utf8'),ctx,{filename:n});
const style=window.VLWorldStyle;
const catalog=new Map(JSON.parse(fs.readFileSync(path.join(ROOT,'tools/njh-catalog-snapshot.json'),'utf8')).assets.map(a=>[a.file,a]));
const doc=JSON.parse(fs.readFileSync(path.join(WB,'njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'),'utf8')).record.document;
const map=JSON.parse(JSON.stringify(doc.map));map.unbounded=false;
const tiles=new Map((map.terrain.cells||[]).map(c=>[c.c+','+c.r,c.type]));const tile=(x,z)=>tiles.get(Math.floor(x)+','+Math.floor(z))||'grass';
const [id,land,...cands]=process.argv.slice(2);const [lx,lz]=land.split(',').map(Number);
const o=doc.objects.find(q=>q.id===id);
for(const c of cands){const [x,z]=c.split(',').map(Number);o.x=x;o.z=z;
 const can=(a,b)=>!['road','water','river','drain'].includes(tile(a,b))&&!style.reason({id:'__h',type:'sprite',name:'Hobo tent',x:a,z:b,w:2.45,d:2.45,collision:true},doc.objects,map,catalog);
 let r=null;for(let rad=0;rad<=3&&!r;rad++)for(let st=0;st<8;st++){const a=st*Math.PI/4;const nx=Math.round((x+lx+Math.cos(a)*rad)*2)/2,nz=Math.round((z+lz+Math.sin(a)*rad)*2)/2;if(can(nx,nz)){r=[nx,nz];break;}}
 const why=style.reason({id:'__h',type:'sprite',name:'Hobo tent',x:x+lx,z:z+lz,w:2.45,d:2.45,collision:true},doc.objects,map,catalog);
 console.log(c,'-> landing',r,'npc',r&&[r[0]+.7,r[1]+.7],'| direct spot:',why||'ok');}
