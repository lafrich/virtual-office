"""After solving: put every door/interactable object that moved back to its original spot when that
spot is clean (no footprint/sprite rule broken), so working sites and tests keep their positions."""
import json,sys,subprocess,math
sys.path.insert(0,'/workspace/njh-offline-apk/tools/offline/layout'); import layout_lib as L
REPO='/workspace/njh-offline-apk'
CITY=REPO+'/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'
S=L.Sprites(REPO+'/tests/fixtures/njh-sprite-masks.json'); M={k:e['o'] for k,e in S.by.items()}
plan=json.load(open('/workspace/njh-apk/layout/plan.json'))['plan']
meta=json.load(open(REPO+'/world-builder/njh-map-preview/njh-map-meta.json'))
keyids={d['objectId'] for d in meta['doors']}|{d['objectId'] for d in meta['interactables']}
MK=[(-31,-11,20,40.9),(-6,14,20,40.9)]
def load():
    c=json.load(open(CITY)); return c,[o for o in c['record']['document']['objects'] if o['id'] in S.by]
def cellmap(c): return {(t['c'],t['r']):t['type'] for t in c['record']['document']['map']['terrain']['cells']}
def tiles_ok(cells,oid,x,z,orig_allow):
    fp=M[oid]['fp']
    for cc in range(math.floor(x-fp[0]/2+1e-6),math.floor(x+fp[0]/2-1e-6)+1):
        for rr in range(math.floor(z-fp[1]/2+1e-6),math.floor(z+fp[1]/2-1e-6)+1):
            t=cells.get((cc,rr),'grass')
            if t in ('road','river','drain') and t not in orig_allow: return False
    return True
def clean(objs,oid,x,z):
    lst=[dict(id=o['id'],x=(x if o['id']==oid else o['x']),z=(z if o['id']==oid else o['z']),fp=M[o['id']]['fp'],cat=M[o['id']]['cat'],name=o.get('name',''),asset=o.get('asset','')) for o in objs]
    r=L.audit(lst,S,strict_region=MK)
    return not [h for h in r['hard'] if oid in (h['a'],h['b'])] and not [f for f in r['fp'] if oid in f[:2]]
c,objs=load();cells=cellmap(c)
base=json.loads(subprocess.check_output(['git','-C',REPO,'show','22123b3:world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json']))
bcells={(t['c'],t['r']):t['type'] for t in base['record']['document']['map']['terrain']['cells']}
borig={o['id']:o for o in base['record']['document']['objects']}
reverted=[]
for m in plan:
    oid=m['id']
    if oid not in keyids: continue
    o0=borig[oid]; fp=M[oid]['fp']
    allow={bcells.get((cc,rr),'grass') for cc in range(math.floor(o0['x']-fp[0]/2+1e-6),math.floor(o0['x']+fp[0]/2-1e-6)+1) for rr in range(math.floor(o0['z']-fp[1]/2+1e-6),math.floor(o0['z']+fp[1]/2-1e-6)+1)}
    c,objs=load()
    cur=[o for o in objs if o['id']==oid][0]
    if (cur['x'],cur['z'])==(o0['x'],o0['z']): continue
    if tiles_ok(cells,oid,o0['x'],o0['z'],allow) and clean(objs,oid,o0['x'],o0['z']):
        subprocess.check_call(['python3',REPO+'/tools/offline/layout/move.py',oid,str(o0['x']),str(o0['z'])])
        reverted.append(oid)
print('reverted',reverted)
