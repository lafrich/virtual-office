"""Objects that ended at their original (0.1.1) position get their original meta entries back
verbatim (door/use points, interactables, sites, homes), so float drift never leaks into meta."""
import json,subprocess
REPO='/workspace/njh-offline-apk'
CITY=REPO+'/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'
META=REPO+'/world-builder/njh-map-preview/njh-map-meta.json'
git=lambda f:json.loads(subprocess.check_output(['git','-C',REPO,'show','22123b3:'+f]))
bc=git('world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'); bm=git('world-builder/njh-map-preview/njh-map-meta.json')
c=json.load(open(CITY)); m=json.load(open(META))
B={o['id']:o for o in bc['record']['document']['objects']}; C={o['id']:o for o in c['record']['document']['objects']}
same={k for k,o in C.items() if k in B and (o['x'],o['z'])==(B[k]['x'],B[k]['z'])}
n=0
for key in ('doors','interactables','homes','pendingAssets'):
    bidx={(e.get('id'),e.get('player'),e.get('objectId')):e for e in bm.get(key,[])}
    for i,e in enumerate(m.get(key,[])):
        oid=e.get('objectId') or e.get('id')
        k=(e.get('id'),e.get('player'),e.get('objectId'))
        if oid in same and k in bidx and bidx[k]!=e: m[key][i]=bidx[k]; n+=1
for k,s in (m.get('gameplaySites') or {}).items():
    if isinstance(s,dict) and s.get('objectId') in same and bm['gameplaySites'].get(k)!=s: m['gameplaySites'][k]=bm['gameplaySites'][k]; n+=1
# anchors of unmoved objects
for o in c['record']['document']['objects']:
    if o['id'].endswith('-anchor') and o['id'][:-7] in same and o['id'] in B: o['x'],o['z']=B[o['id']]['x'],B[o['id']]['z']
open(META,'w').write(json.dumps(m,indent=1,ensure_ascii=False)+'\n')
open(CITY,'w').write(json.dumps(c,indent=2,ensure_ascii=False)+'\n')
print('restored',n,'meta entries for',len(same),'unmoved objects')
