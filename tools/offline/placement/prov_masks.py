"""Provisional sprite masks for design iterations: fixture masks for unchanged objects, PNG-alpha
masks (same 0.1 screen-tile grid, pivot-anchored; vegetation trees start at the trunk base like the
renderer export) for new/moved-asset objects. The final fixture is always re-exported from the
real renderer with tools/offline/export-masks.mjs.   python3 prov_masks.py <out.json>"""
import json, sys, math
from PIL import Image
from common import *
fx = {m['id']: m for m in json.loads(MASKS.read_text())['objects']}
import subprocess
# scale/rotation the fixture was exported at = the city at the fixture's last commit
_rev = subprocess.run(['git','-C',str(REPO),'log','-1','--format=%H','--',str(MASKS.relative_to(REPO))],capture_output=True,text=True).stdout.strip()
_base = json.loads(subprocess.run(['git','-C',str(REPO),'show',_rev+':'+str(CITY.relative_to(REPO))],capture_output=True,text=True).stdout)['record']['document']['objects']
for b in _base:
    if b['id'] in fx: fx[b['id']].setdefault('scale', float(b.get('scale',1))); fx[b['id']].setdefault('rot', int(b.get('rotation',0) or 0))
city = load_city()['record']['document']['objects']
snap = {a['file']: a for a in json.loads(SNAP.read_text())['assets']}
cache = {}
def runs(cells):
    rows = {}
    for i, j in cells: rows.setdefault(j, []).append(i)
    out = []
    for j in sorted(rows):
        xs = sorted(set(rows[j])); r = []
        for i in xs:
            if r and i == r[-1][1]+1: r[-1][1] = i
            else: r.append([i, i])
        out.append([j, r])
    return out
def png_mask(asset, rot, scale):
    k = (asset, rot, scale)
    if k in cache: return cache[k]
    hit = png_for(asset, rot)
    if not hit: cache[k] = None; return None
    p, (pvx, pvy), kind = hit
    im = Image.open(p).convert('RGBA'); a = im.split()[3]; W, H = im.size; px = a.load()
    f = PX*scale/0.1; cells = set()
    for y in range(H):
        for x in range(W):
            if px[x, y] > 110: cells.add((math.floor((x-pvx+0.5)*f), math.floor((pvy-y-0.5)*f)))
    if kind == 'veg' and cells:
        j0 = min(j for _, j in cells); cells = {(i, j-j0+1) for i, j in cells}
    cache[k] = cells; return cells
def category(o):
    s = snap.get(o.get('asset'))
    if o.get('type') in ('avatar','npc','pedestrian','crowd','quest_npc'): return 'actor'
    if o.get('type') in ('vehicle','marker'): return o['type']
    if s:
        if s.get('source') == 'pipeline-vegetation': return 'tree' if 'trees' in s.get('group','') else 'ground'
        idf = (s.get('id','')+' '+o.get('asset','')).lower()
        import re
        if re.search(r'bangku|chair|armchair|stool', idf): return 'bench'
        if re.search(r'meja|table', idf): return 'table'
        if re.search(r'lamp|tiang', idf): return 'lamp'
        if re.search(r'tong_sampah|trash|bin', idf): return 'trash'
        if re.search(r'pohon|tree|vegetation', idf): return 'tree'
        if s.get('group') in ('jalan','kampung','gang','loak') and s.get('source') in ('pipeline-street','custom-building'): return 'building'
        if s.get('group') in ('taman','prop','sinyal'): return 'prop'
        return 'furniture'
    return 'prop'
def footprint(o, cat):
    s = snap.get(o.get('asset')) or {}
    if cat == 'building':
        w, d = (s.get('footprint') or [o.get('w', 6), o.get('d', 5)])
        if int(o.get('rotation', 0)) % 180 == 90: w, d = d, w
        sc = float(o.get('scale', 1)); return [w*sc, d*sc]
    native = {'tree': [1.4,1.4], 'ground': [.2,.2], 'bench': [2,1], 'table': [2,1.6], 'trash': [.95,.95], 'lamp': [.75,.75], 'prop': [1.25,1], 'furniture': [1.4,1.2]}.get(cat, [1.2,1.2])
    w, d = s.get('footprint') or native
    if s.get('rotateFootprint') and int(o.get('rotation', 0)) % 180 == 90: w, d = d, w
    if cat == 'tree': return [w, d]
    sc = float(o.get('scale', 1)); return [w*sc, d*sc]
out = []; prov = []
for o in city:
    if o.get('type') in ('avatar','npc','pedestrian','crowd','quest_npc','vehicle','marker'): continue
    m = fx.get(o['id'])
    if m and m['asset'] == o.get('asset') and abs(float(m.get('scale', o.get('scale', 1)) or 1) - float(o.get('scale', 1))) < 1e-6 and int(m.get('rot', o.get('rotation', 0)) or 0) == int(o.get('rotation', 0) or 0):
        out.append(dict(m, x=o['x'], z=o['z'], name=o.get('name'))); continue
    cat = category(o)
    cells = png_mask(o.get('asset'), int(o.get('rotation', 0) or 0), float(o.get('scale', 1)))
    if cells is None:
        if m: out.append(dict(m, x=o['x'], z=o['z'], name=o.get('name'), provisional='kept-fixture'))
        continue
    out.append({'id': o['id'], 'name': o.get('name'), 'asset': o.get('asset'), 'x': o['x'], 'z': o['z'], 'cat': cat,
                'fp': footprint(o, cat), 'rows': runs(cells), 'scale': float(o.get('scale', 1)), 'rot': int(o.get('rotation', 0) or 0), 'provisional': True})
    prov.append(o['id'])
json.dump({'step': 0.1, 'objects': out}, open(sys.argv[1], 'w'))
print('masks', len(out), 'provisional', len(prov))
