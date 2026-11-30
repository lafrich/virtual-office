"""Re-space the NJH step-2 map so nothing overlaps (offline branch only).
Inputs : city json + meta json (repo), masks.json (export-masks.mjs).
Outputs: rewritten city/meta json + /workspace/njh-apk/layout/plan.json (every move).
Rules  : footprints never intersect (0.5 tile walking gap for solid objects); no sprite
         covers another sprite's base band or interpenetrates side by side; inside the
         market block no two sprites overlap at all; door use points, spawn tiles, NPC
         stand tiles and life-site points stay free and reachable from spawn."""
import json, math, sys, collections, copy, os
sys.path.insert(0, os.path.dirname(__file__))
import layout_lib as L
REPO='/workspace/njh-offline-apk'
CITY=REPO+'/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'
META=REPO+'/world-builder/njh-map-preview/njh-map-meta.json'
MASKS='/workspace/njh-apk/layout/masks.json'
EXPAND=int(os.environ.get('NJH_EXPAND','1'))
city=json.load(open(CITY)); meta=json.load(open(META))
doc=city['record']['document']; mp=doc['map']; objs=doc['objects']
S=L.Sprites(MASKS)
masks={e['o']['id']:e['o'] for e in S.by.values()}
# ---------------- terrain + expansion -------------------------------------------------
cells={(c['c'],c['r']):c['type'] for c in mp['terrain']['cells']}
SHIFT=25
if EXPAND and mp['worldBounds']['maxX']<=-5:
    new={}
    for (c,r),t in list(cells.items()):
        if -31<=c<=-7:
            if t!='plaza' or 20<=r<=40: new[(c+SHIFT,r)]=t        # block 1 east (+ its road): Pasar Timur plaza kept
            if t!='plaza': new[(c+2*SHIFT,r)]=t                   # block 2 east (+ road): kampung, no plaza
    for r in range(14,77):
        t=cells.get((-6,r))
        if t: new[(44,r)]=t                         # outer sidewalk column
    for (c,r),t in new.items(): cells[(c,r)]=t
    mp['terrain']['cells']=[{'c':c,'r':r,'type':t} for (c,r),t in sorted(cells.items(),key=lambda k:(k[0][1],k[0][0]))]
    mp['worldBounds']={'minX':-57,'maxX':45,'minZ':14,'maxZ':77}
    mp['presetBounds']=dict(mp['worldBounds'])
    mp['worldBoundsNote']='Offline APK 0.1.2: map extended east by two blocks (c -6..44: Pasar Timur + Kampung Timur, roads c 15..18 and 40..43). Players/NPCs stay inside minX=-57,maxX=45,minZ=14,maxZ=77.'
    meta['bounds']={'minC':-57,'maxC':44,'minR':14,'maxR':76}
WB=mp['worldBounds']
def ttype(c,r): return cells.get((c,r),'grass')
FORBID={'road','river','drain'}
# blocks = connected components of non-road/non-river cells
comp={}
def flood():
    k=0
    for c in range(WB['minX'],WB['maxX']):
        for r in range(WB['minZ'],WB['maxZ']):
            if (c,r) in comp or ttype(c,r) in ('road','river'): continue
            k+=1; st=[(c,r)]; comp[(c,r)]=k
            while st:
                a,b=st.pop()
                for dc,dr in ((1,0),(-1,0),(0,1),(0,-1)):
                    n=(a+dc,b+dr)
                    if n in comp or not(WB['minX']<=n[0]<WB['maxX'] and WB['minZ']<=n[1]<WB['maxZ']): continue
                    if ttype(*n) in ('road','river'): continue
                    comp[n]=k; st.append(n)
flood()
def block_of(x,z): return comp.get((math.floor(x),math.floor(z)))
MARKET=(-31,-11,20,40.9)   # strict: zero sprite overlap
MARKET2=(-6,14,20,40.9)   # Pasar Timur (east expansion), same strict rule
def in_m2(x,z): return MARKET2[0]-1<=x<=MARKET2[1]+1 and MARKET2[2]-1<=z<=MARKET2[3]+1
def in_market(x,z): return (MARKET[0]<=x<=MARKET[1] and MARKET[2]<=z<=MARKET[3]) or (MARKET2[0]<=x<=MARKET2[1] and MARKET2[2]<=z<=MARKET2[3])
AREA={k:len(e['cells'])*S.step*S.step for k,e in S.by.items()}
# ---------------- object classes --------------------------------------------------------
ACTOR={'avatar','npc','pedestrian','crowd','quest_npc','vehicle','marker'}
byid={o['id']:o for o in objs}
doors=collections.defaultdict(list)
for d in meta['doors']: doors[d['objectId']].append(d)
inter=collections.defaultdict(list)
for it in meta['interactables']: inter[it['objectId']].append(it)
anchors={pa['id']:pa.get('anchorMarkerId') for pa in meta.get('pendingAssets',[])}
def fp_of(o): return masks[o['id']]['fp'] if o['id'] in masks else None
def cat_of(o): return masks[o['id']]['cat'] if o['id'] in masks else None
# reserved tiles: spawn markers, NPC stand tiles, crossing approach
reserved=set()
for o in objs:
    if o['type'] in ('quest_npc','avatar') or (o['type']=='marker' and 'spawn' in (o.get('markerKind') or o.get('subtype') or '')):
        reserved.add((math.floor(o['x']),math.floor(o['z'])))
movable=[o for o in objs if o['type'] not in ACTOR and o['id'] in S.by and fp_of(o) and not L.is_flat(masks[o['id']])]
fixed=[o for o in objs if o not in movable and o['type'] not in ACTOR and o['id'] in S.by]
def prio(o):
    fp=fp_of(o); c=cat_of(o); big=fp[0]*fp[1]
    return (0 if doors.get(o['id']) else 1, 0 if c=='building' else 1 if c in('prop','furniture') and big>=3 else 2 if c=='tree' else 3, -big, o['z'], o['x'])
PIN={d for d in doors}|{'njh-tiang-ogah','njh-tenda-hobo','njh-dermaga-mancing','njh-fishing-spot-kali-selatan','njh-penanda-doa','njh-scavenge-tong-kali-1'}
def prio(o, _p=prio): return (0 if o['id'] in PIN else 1,)+_p(o)
movable.sort(key=prio)
placed=[]  # (id,x,z,fp,cat,solid)
def solid(o): return o.get('collision',True)!=False and cat_of(o) not in ('ground',)
def fp_tiles(x,z,fp):
    x0=x-fp[0]/2+1e-6; x1=x+fp[0]/2-1e-6; z0=z-fp[1]/2+1e-6; z1=z+fp[1]/2-1e-6
    return [(c,r) for c in range(math.floor(x0),math.floor(x1)+1) for r in range(math.floor(z0),math.floor(z1)+1)]
def door_points(o,dx,dz):
    pts=[]
    for d in doors.get(o['id'],[]):
        if d.get('usePoint'): pts.append((d['usePoint'][0]+dx,d['usePoint'][1]+dz))
    for it in inter.get(o['id'],[]):
        if it.get('usePoint'): pts.append((it['usePoint'][0]+dx,it['usePoint'][1]+dz))
    return pts
use_pts=[]  # use points of placed objects (must stay free)
def valid(o,x,z):
    fp=fp_of(o); c=cat_of(o)
    blk=block_of(o['_x0'],o['_z0']) if not o.get('_anyblock') else block_of(x,z)
    small=fp[0]*fp[1]<=1.7
    for (cc,rr) in fp_tiles(x,z,fp):
        if not(WB['minX']<=cc<WB['maxX'] and WB['minZ']<=rr<WB['maxZ']): return False
        t=ttype(cc,rr)
        if t in FORBID and t not in o['_allow']: return False
        if comp.get((cc,rr))!=blk and not o.get('_anyblock'): return False
        if o.get('_anyblock') and comp.get((cc,rr)) is None: return False
        if (cc,rr) in reserved: return False
        if t=='sidewalk' and c=='building': return False
    for (ux,uz) in use_pts:
        if abs(ux-x)<fp[0]/2+0.25 and abs(uz-z)<fp[1]/2+0.25: return False
    own=door_points(o,x-o['_x0'],z-o['_z0'])
    for (ux,uz) in own:
        tt=ttype(math.floor(ux),math.floor(uz))
        if tt in FORBID and tt not in o['_allow']: return False
    mk=o.get('_market')
    if mk and not in_market(x,z): return False
    if not mk and in_m2(x,z): return False
    if c=='tree' and (in_market(x-1,z-1) or in_market(x+1,z+1) or in_market(x,z)): return False
    gap=0.25 if solid(o) else 0.0
    for p in placed:
        g=gap if p['solid'] else 0.0
        if abs(p['x']-x)<(p['fp'][0]+fp[0])/2+g-0.02 and abs(p['z']-z)<(p['fp'][1]+fp[1])/2+g-0.02: return False
        for (ux,uz) in own:
            if abs(p['x']-ux)<p['fp'][0]/2+0.25 and abs(p['z']-uz)<p['fp'][1]/2+0.25: return False
        ar,ba,bb,_=L.sprite_pair(S,o['id'],(x,z),p['id'],(p['x'],p['z']))
        if ar<0.02: continue
        strict=in_market(x,z) or in_market(p['x'],p['z'])
        if strict: return False
        t=L.iso_truth((x,z,fp),(p['x'],p['z'],p['fp']))
        if t==0: t=1 if (p['x']+p['z'])>(x+z) else -1
        base=ba if t>0 else bb
        if base>0.05: return False
        if abs((x+z)-(p['x']+p['z']))/L.S2<1.5 and ar>0.05: return False
    return True
def candidates(o, radius=14):
    x0,z0=o['_x0'],o['_z0']
    out=[]
    for i in range(-radius*2,radius*2+1):
        for j in range(-radius*2,radius*2+1):
            out.append((abs(i)+abs(j)+0.01*(i*i+j*j), x0+i*0.5, z0+j*0.5))
    out.sort()
    return [(x,z) for _,x,z in out]
plan=[]; failed=[]
for o in fixed:
    if L.is_flat(masks.get(o['id'],{})) or (fp_of(o) is None): continue
    placed.append(dict(id=o['id'],x=o['x'],z=o['z'],fp=fp_of(o) or [1,1],solid=False))
for o in movable:
    o['_x0'],o['_z0']=o['x'],o['z']
    o['_market']=in_market(o['x'],o['z']) and o['id'] not in PIN and not doors.get(o['id']) and cat_of(o)!='tree'
    o['_allow']={ttype(cc,rr) for (cc,rr) in fp_tiles(o['x'],o['z'],fp_of(o))}|{ttype(math.floor(u[0]),math.floor(u[1])) for u in door_points(o,0,0)}
    spot=None
    for (x,z) in candidates(o, 2 if o['id'] in PIN else 14):
        if valid(o,x,z): spot=(x,z); break
    if spot is None and EXPAND and not doors.get(o['id']) and (o['_market'] or not inter.get(o['id'])):
        o['_anyblock']=True
        ex=[(x,z) for x in [v*0.5 for v in range(-12,90)] for z in [v*0.5 for v in range(30,152)]]
        ex.sort(key=lambda p:(p[1],p[0]) if cat_of(o)=='building' else (abs(p[1]-o['_z0']),p[0]))
        if o['_market']: ex=[q for q in ex if in_market(*q)]
        for (x,z) in ex:
            if x<-6: continue
            if valid(o,x,z): spot=(x,z); break
    if spot is None:
        failed.append(o['id']); spot=(o['x'],o['z'])
    x,z=spot
    placed.append(dict(id=o['id'],x=x,z=z,fp=fp_of(o),solid=solid(o)))
    use_pts.extend(door_points(o,x-o['_x0'],z-o['_z0']))
    if (x,z)!=(o['_x0'],o['_z0']): plan.append(dict(id=o['id'],name=o.get('name'),frm=[o['_x0'],o['_z0']],to=[x,z]))
    o['x'],o['z']=x,z
print('greedy moved',len(plan),'failed',len(failed),failed)
import anneal
def tiles_ok(o,x,z):
    fp=fp_of(o); oo=byid[o['id']]
    blk=block_of(oo['_x0'],oo['_z0'])
    for (cc,rr) in fp_tiles(x,z,fp):
        if not(WB['minX']<=cc<WB['maxX'] and WB['minZ']<=rr<WB['maxZ']): return False
        t=ttype(cc,rr)
        if t in FORBID and t not in oo['_allow']: return False
        b=comp.get((cc,rr))
        if o['anyblock']:
            if b is None: return False
        elif b!=blk: return False
        if (cc,rr) in reserved: return False
        if t=='sidewalk' and cat_of(oo)=='building': return False
    for (ux,uz) in o['use']:
        tt=ttype(math.floor(x+ux),math.floor(z+uz))
        if tt in FORBID and tt not in oo['_allow']: return False
        if (math.floor(x+ux),math.floor(z+uz)) in reserved: return False
    return True
items=[]
for o in movable:
    items.append(dict(id=o['id'],x=o['x'],z=o['z'],x0=o['_x0'],z0=o['_z0'],fp=fp_of(o),cat=cat_of(o),solid=solid(o),
        pin=o['id'] in PIN,noeast=bool(doors.get(o['id']) or (inter.get(o['id']) and not in_market(o['_x0'],o['_z0']))),market=o['_market'],anyblock=o['_market'] or bool(o.get('_anyblock')) or abs(o['x']-o['_x0'])>20,
        use=[(u[0]-o['_x0'],u[1]-o['_z0']) for u in door_points(o,0,0)]))
statics=[dict(id=p['id'],x=p['x'],z=p['z'],fp=p['fp'],solid=p['solid'],use=[]) for p in placed[:len([1 for o in fixed if not(L.is_flat(masks.get(o['id'],{})) or fp_of(o) is None)])]]
anneal.run(items,statics,dict(tiles_ok=tiles_ok,in_market=in_market,bit=anneal.Bit(S),in_m2=in_m2,east=[(x*1.0,z*1.0) for x in range(-5,44) for z in range(16,75)]),iters=int(os.environ.get('NJH_ITERS','40000')))
plan=[]
for it in items:
    o=byid[it['id']]; o['x'],o['z']=it['x'],it['z']
    if (o['x'],o['z'])!=(o['_x0'],o['_z0']): plan.append(dict(id=o['id'],name=o.get('name'),frm=[o['_x0'],o['_z0']],to=[o['x'],o['z']]))
print('moved',len(plan))
json.dump(dict(plan=plan,failed=failed),open('/workspace/njh-apk/layout/plan.json','w'),indent=1)
# ---------------- apply deltas to meta + anchors --------------------------------------
moved={p['id']:(p['to'][0]-p['frm'][0],p['to'][1]-p['frm'][1]) for p in plan}
for oid,(dx,dz) in moved.items():
    for d in doors.get(oid,[]):
        for k in ('doorPoint','usePoint'):
            if d.get(k): d[k]=[round(d[k][0]+dx,3),round(d[k][1]+dz,3)]
        if d.get('useTile'): d['useTile']=[round(d['useTile'][0]+dx,3),round(d['useTile'][1]+dz,3)]
        if d.get('footprintRect'):
            fr=d['footprintRect']; d['footprintRect']=[round(fr[0]+dx,3),round(fr[1]+dx,3),round(fr[2]+dz,3),round(fr[3]+dz,3)]
    for it in inter.get(oid,[]):
        if it.get('usePoint'): it['usePoint']=[round(it['usePoint'][0]+dx,3),round(it['usePoint'][1]+dz,3)]
    for pa in meta.get('pendingAssets',[]):
        if pa['id']==oid and pa.get('minCorner'):
            pa['minCorner']['c']=round(pa['minCorner']['c']+dx,3); pa['minCorner']['r']=round(pa['minCorner']['r']+dz,3)
    am=anchors.get(oid) or (oid+'-anchor')
    if am in byid: byid[am]['x']=round(byid[am]['x']+dx,3); byid[am]['z']=round(byid[am]['z']+dz,3)
    for site in (meta.get('gameplaySites') or {}).values():
        if isinstance(site,dict) and site.get('objectId')==oid:
            if 'x' in site: site['x']=round(site['x']+dx,3); site['z']=round(site['z']+dz,3)
            for k in ('useTile','usePoint'):
                if site.get(k): site[k]=[round(site[k][0]+dx,3),round(site[k][1]+dz,3)]
            if site.get('waterTiles'): site['waterTiles']=[[w[0]+dx,w[1]+dz] for w in site['waterTiles']]
    for h in meta.get('homes',[]):
        if h.get('objectId')==oid and h.get('homeSpawn'):
            hs=h['homeSpawn']
            if isinstance(hs,dict): hs['x']=round(hs['x']+dx,3); hs['z']=round(hs['z']+dz,3)
            elif isinstance(hs,list): h['homeSpawn']=[round(hs[0]+dx,3),round(hs[1]+dz,3)]
for o in objs:
    for k in ('_x0','_z0','_anyblock','_allow','_market'): o.pop(k,None)
if '--write' in sys.argv:
    open(CITY,'w').write(json.dumps(city,indent=2,ensure_ascii=False)+'\n')
    open(META,'w').write(json.dumps(meta,indent=1,ensure_ascii=False)+'\n')
    print('written')
# verify with the same rules
chk=[dict(id=o['id'],x=o['x'],z=o['z'],fp=fp_of(o),cat=cat_of(o),name=o.get('name',''),asset=o.get('asset','')) for o in objs if o['id'] in S.by]
r=L.audit(chk,S,strict_region=[MARKET,MARKET2])
print('verify fp',len(r['fp']),'hard',len(r['hard']),'soft',len(r['soft']))
json.dump(r,open('/workspace/njh-apk/layout/verify.json','w'),indent=1)
