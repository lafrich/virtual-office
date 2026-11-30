"""Move map objects by hand and carry their meta (doors, interactables, sites, anchors, homes).
   python3 move.py <id> <x> <z> [<id> <x> <z> ...]   (absolute target positions)"""
import json,sys
REPO='/workspace/njh-offline-apk'
CITY=REPO+'/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'
META=REPO+'/world-builder/njh-map-preview/njh-map-meta.json'
city=json.load(open(CITY)); meta=json.load(open(META))
objs=city['record']['document']['objects']; byid={o['id']:o for o in objs}
anchors={pa['id']:pa.get('anchorMarkerId') for pa in meta.get('pendingAssets',[])}
sh=lambda p,dx,dz:[round(p[0]+dx,3),round(p[1]+dz,3)]
a=sys.argv[1:]
for k in range(0,len(a),3):
    oid,x,z=a[k],float(a[k+1]),float(a[k+2]); o=byid[oid]; dx,dz=x-o['x'],z-o['z']; o['x'],o['z']=x,z
    for d in meta['doors']:
        if d.get('objectId')!=oid: continue
        for kk in ('doorPoint','usePoint','useTile'):
            if d.get(kk): d[kk]=sh(d[kk],dx,dz)
        if d.get('footprintRect'): fr=d['footprintRect']; d['footprintRect']=[round(fr[0]+dx,3),round(fr[1]+dx,3),round(fr[2]+dz,3),round(fr[3]+dz,3)]
    for it in meta['interactables']:
        if it.get('objectId')==oid and it.get('usePoint'): it['usePoint']=sh(it['usePoint'],dx,dz)
    for pa in meta.get('pendingAssets',[]):
        if pa['id']==oid and pa.get('minCorner'): pa['minCorner']['c']=round(pa['minCorner']['c']+dx,3); pa['minCorner']['r']=round(pa['minCorner']['r']+dz,3)
    for s in (meta.get('gameplaySites') or {}).values():
        if isinstance(s,dict) and s.get('objectId')==oid:
            if 'x' in s: s['x']=round(s['x']+dx,3); s['z']=round(s['z']+dz,3)
            for kk in ('useTile','usePoint'):
                if s.get(kk): s[kk]=sh(s[kk],dx,dz)
            if s.get('waterTiles'): s['waterTiles']=[[w[0]+dx,w[1]+dz] for w in s['waterTiles']]
    am=anchors.get(oid) or oid+'-anchor'
    if am in byid: byid[am]['x']=round(byid[am]['x']+dx,3); byid[am]['z']=round(byid[am]['z']+dz,3)
    for h in meta.get('homes',[]):
        if h.get('objectId')==oid and isinstance(h.get('homeSpawn'),dict): h['homeSpawn']['x']+=dx; h['homeSpawn']['z']+=dz
        elif h.get('objectId')==oid and isinstance(h.get('homeSpawn'),list): h['homeSpawn']=sh(h['homeSpawn'],dx,dz)
    print('moved',oid,'by',dx,dz)
open(CITY,'w').write(json.dumps(city,indent=2,ensure_ascii=False)+'\n')
open(META,'w').write(json.dumps(meta,indent=1,ensure_ascii=False)+'\n')
