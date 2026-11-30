"""BFS reachability on a 0.5 grid: every door/interactable use point and life site must be reachable
from the spawn. Passable = inside world bounds, not river, not inside a solid footprint."""
import json,math,collections,sys
REPO='/workspace/njh-offline-apk'
c=json.load(open(REPO+'/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'))
meta=json.load(open(REPO+'/world-builder/njh-map-preview/njh-map-meta.json'))
M={m['id']:m for m in json.load(open(REPO+'/tests/fixtures/njh-sprite-masks.json'))['objects']}
doc=c['record']['document']; wb=doc['map']['worldBounds']
cells={(t['c'],t['r']):t['type'] for t in doc['map']['terrain']['cells']}
solid=[]
for o in doc['objects']:
    m=M.get(o['id'])
    if not m or not m.get('fp') or o.get('collision') is False or m['cat'] in ('ground','actor','marker','vehicle'): continue
    if any(k in (o.get('asset','')+o.get('name','')).lower() for k in ('zebra','marka','gorong','manhole','selokan')): continue
    solid.append((o['x'],o['z'],m['fp'][0]/2,m['fp'][1]/2,o['id']))
def blocked(x,z):
    if not(wb['minX']<=x<wb['maxX'] and wb['minZ']<=z<wb['maxZ']): return True
    if cells.get((math.floor(x),math.floor(z))) in ('river','water'): return True
    for (ox,oz,hx,hz,_) in solid:
        if abs(x-ox)<hx and abs(z-oz)<hz: return True
    return False
G=0.5
sp=[o for o in doc['objects'] if o['id']=='njh-spawn-1'][0]
start=(round(sp['x']/G),round(sp['z']/G))
seen={start};q=collections.deque([start])
while q:
    a,b=q.popleft()
    for da,db in ((1,0),(-1,0),(0,1),(0,-1)):
        n=(a+da,b+db)
        if n in seen: continue
        if blocked(n[0]*G,n[1]*G): continue
        seen.add(n);q.append(n)
def reach(p):
    x,z=p; best=min(((abs(a*G-x)+abs(b*G-z)),(a,b)) for a in range(round(x/G)-2,round(x/G)+3) for b in range(round(z/G)-2,round(z/G)+3) if (a,b) in seen) if any((a,b) in seen for a in range(round(x/G)-2,round(x/G)+3) for b in range(round(z/G)-2,round(z/G)+3)) else None
    return best is not None and best[0]<=1.01
bad=[]
for d in meta['doors']:
    if d.get('usePoint') and not reach(d['usePoint']): bad.append(('door',d.get('id'),d['usePoint']))
for it in meta['interactables']:
    if it.get('usePoint') and not reach(it['usePoint']): bad.append(('inter',it.get('id'),it['usePoint']))
print('reachable cells',len(seen),'unreachable',len(bad))
for b in bad: print(' ',b)
sys.exit(1 if bad else 0)
