"""Apply plan.json to the BASE map (63954e5 city + meta from git) and write the working files.
Re-runnable: always starts from the base. Plan keys:
  terrain: [[c,r,type],...]         cell overrides
  set:     {id:{field:value}}       asset swaps / renames / rotation / scale (width/height follow the catalog)
  move:    {id:[x,z]}               absolute; doors/interactables/sites/anchors/homes/pending follow
  add:     [{id,name,asset,x,z,rotation?,scale?,layer?,tags?}]   appended at the END of objects (site binding order)
  meta:    {spawns:[[x,z],..]}      direct meta edits
"""
import json, subprocess, sys, copy
from common import *
BASE = sys.argv[2] if len(sys.argv) > 2 else '63954e5'
plan = json.load(open(sys.argv[1]))
git = lambda p: subprocess.run(['git', '-C', str(REPO), 'show', BASE+':'+str(p.relative_to(REPO))], capture_output=True, text=True, check=True).stdout
city = json.loads(git(CITY)); meta = json.loads(git(META))
doc = city['record']['document']; objs = doc['objects']; by = {o['id']: o for o in objs}
snap = {a['file']: a for a in json.loads(SNAP.read_text())['assets']}
# terrain
cells = {(c['c'], c['r']): c for c in doc['map']['terrain']['cells']}
for c, r, t in plan.get('terrain', []):
    if (c, r) in cells: cells[(c, r)]['type'] = t
    else: doc['map']['terrain']['cells'].append({'c': c, 'r': r, 'type': t})
def catent(asset): return snap.get(asset) or veg_catalog().get(asset) or pack_catalog().get(asset)
# swaps
for oid, f in plan.get('set', {}).items():
    o = by[oid]; o.update(f)
    if 'asset' in f and 'subtype' in o or 'asset' in f:
        s = catent(f['asset'])
        if s: o['width'] = s.get('width', o.get('width')); o['height'] = s.get('height', o.get('height'))
        if f['asset'].startswith('vegetation:') and s and s.get('size'):  # iso lock, exactly like tests/njh-guide-map-guard
            import math as _m
            _PX = _m.sqrt(2)/64; _PY = _PX*2/_m.sqrt(3)
            o['width'] = float('%.3f' % (s['size'][0]*_PX)); o['height'] = float('%.3f' % (s['size'][1]*_PY))
        o['subtype'] = f['asset'].split(':', 1)[1]
        for it in meta['interactables']:
            if it.get('objectId') == oid and it.get('asset'): it['asset'] = f['asset']
# moves (meta carry, like layout/move.py)
anchors = {pa['id']: pa.get('anchorMarkerId') for pa in meta.get('pendingAssets', [])}
sh = lambda p, dx, dz: [round(p[0]+dx, 3), round(p[1]+dz, 3)]
for oid, (x, z) in plan.get('move', {}).items():
    o = by[oid]; dx, dz = x-o['x'], z-o['z']; o['x'], o['z'] = x, z
    for d in meta['doors']:
        if d.get('objectId') != oid: continue
        for k in ('doorPoint', 'usePoint', 'useTile'):
            if d.get(k): d[k] = sh(d[k], dx, dz)
        if d.get('footprintRect'):
            fr = d['footprintRect']; d['footprintRect'] = [round(fr[0]+dx, 3), round(fr[1]+dx, 3), round(fr[2]+dz, 3), round(fr[3]+dz, 3)]
    for it in meta['interactables']:
        if it.get('objectId') == oid and it.get('usePoint'): it['usePoint'] = sh(it['usePoint'], dx, dz)
    for pa in meta.get('pendingAssets', []):
        if pa['id'] == oid and pa.get('minCorner'):
            pa['minCorner']['c'] = round(pa['minCorner']['c']+dx, 3); pa['minCorner']['r'] = round(pa['minCorner']['r']+dz, 3)
    for s in (meta.get('gameplaySites') or {}).values():
        if isinstance(s, dict) and s.get('objectId') == oid:
            if 'x' in s: s['x'] = round(s['x']+dx, 3); s['z'] = round(s['z']+dz, 3)
            for k in ('useTile', 'usePoint'):
                if s.get(k): s[k] = sh(s[k], dx, dz)
            if s.get('waterTiles'): s['waterTiles'] = [[w[0]+dx, w[1]+dz] for w in s['waterTiles']]
    am = anchors.get(oid) or oid+'-anchor'
    if am in by: by[am]['x'] = round(by[am]['x']+dx, 3); by[am]['z'] = round(by[am]['z']+dz, 3)
    for h in meta.get('homes', []):
        if h.get('objectId') == oid and isinstance(h.get('homeSpawn'), list): h['homeSpawn'] = sh(h['homeSpawn'], dx, dz)
# additions
TEMPLATE = {"type": "sprite", "y": 0, "rotation": 0, "scale": 1, "replaceable": True, "layer": "prop", "tags": ["njh-apk-placement"],
            "interactions": [], "capacity": 1, "entranceFacing": "", "markerKind": "", "blocking": "auto", "notes": "", "collision": True}
for a in plan.get('add', []):
    o = copy.deepcopy(TEMPLATE); o.update({k: v for k, v in a.items()})
    s = catent(o['asset']) or {}
    o['width'] = s.get('width', 2); o['height'] = s.get('height', 2); o['subtype'] = o['asset'].split(':', 1)[1]
    if s.get('collision') is False: o['collision'] = False; o['blocking'] = 'no'
    if (s.get('group') in ('kampung', 'jalan')): o['layer'] = a.get('layer', 'structure')
    if s.get('source') == 'pipeline-vegetation': o['layer'] = 'vegetation'; o['blocking'] = 'yes'
    assert o['id'] not in by, o['id']
    objs.append(o); by[o['id']] = o
# held off the map (not deleted): full JSON backup next to the audit note, restore = append back
if plan.get('hold'):
    held = [by[h] for h in plan['hold']]
    (REPO/'docs/placement').mkdir(parents=True, exist_ok=True)
    json.dump({'note': 'Objects taken off the preview map by the placement pass because no visually clean slot exists. NOT deleted; asset files untouched. Restore only with Ichsan\'s OK.', 'objects': held}, open(REPO/'docs/placement/held-objects.json', 'w'), indent=1)
    objs[:] = [o for o in objs if o['id'] not in plan['hold']]
    for h in plan['hold']: by.pop(h)
# meta edits
if 'spawns' in plan.get('meta', {}):
    for s, (x, z) in zip(meta['spawns'], plan['meta']['spawns']):
        s['x'], s['z'] = x, z
        if s.get('markerId') in by: by[s['markerId']]['x'], by[s['markerId']]['z'] = x, z
for k, v in plan.get('meta', {}).get('interactableUse', {}).items():
    for it in meta['interactables']:
        if it['id'] == k: it['usePoint'] = v
save_city(city); save_meta(meta)
print('applied: terrain', len(plan.get('terrain', [])), 'set', len(plan.get('set', {})), 'move', len(plan.get('move', {})), 'add', len(plan.get('add', [])))
