"""Silhouette for any (asset, rotation, scale): the renderer-exported fixture when an object with the same
asset/rotation/scale exists in it, else the PNG alpha (same cell grid; vegetation starts at trunk base)."""
import json, math, subprocess
from PIL import Image
from common import *
_fx = None
def _fixture():
    global _fx
    if _fx is None:
        M = json.loads(MASKS.read_text())['objects']
        rev = subprocess.run(['git', '-C', str(REPO), 'log', '-1', '--format=%H', '--', str(MASKS.relative_to(REPO))], capture_output=True, text=True).stdout.strip()
        base = {o['id']: o for o in json.loads(subprocess.run(['git', '-C', str(REPO), 'show', rev+':'+str(CITY.relative_to(REPO))], capture_output=True, text=True).stdout)['record']['document']['objects']}
        _fx = {}
        for m in M:
            b = base.get(m['id'])
            if not b: continue
            k = (m['asset'], int(b.get('rotation', 0) or 0), round(float(b.get('scale', 1) or 1), 3))
            cells = set((i, j) for j, runs in m['rows'] for a, bb in runs for i in range(a, bb+1))
            if cells and (k not in _fx or len(cells) > len(_fx[k])): _fx[k] = cells
        # renderer-exported masks of the current working map (all new assets drawn once) win over the fixture
        import os
        for rp, cp in ((os.environ.get('NJH_STAGE_MASKS'), os.environ.get('NJH_STAGE_CITY')), (os.environ.get('NJH_REAL_MASKS'), None)):
          if rp and os.path.exists(rp):
            os.environ['NJH_REAL_MASKS_CITY'] = cp or ''
            cur = {o['id']: o for o in json.loads(open(os.environ.get('NJH_REAL_MASKS_CITY') or CITY).read())['record']['document']['objects']}
            for m in json.loads(open(rp).read())['objects']:
                b = cur.get(m['id'])
                if not b or b.get('asset') != m['asset']: continue
                k = (m['asset'], int(b.get('rotation', 0) or 0), round(float(b.get('scale', 1) or 1), 3))
                cells = set((i, j) for j, runs in m['rows'] for a, bb in runs for i in range(a, bb+1))
                if cells: _fx[k] = cells
    return _fx
_png = {}
def png_cells(asset, rot, scale):
    k = (asset, rot, scale)
    if k in _png: return _png[k]
    hit = png_for(asset, rot)
    if not hit or not Path(hit[0]).exists(): _png[k] = None; return None
    p, (pvx, pvy), kind = hit
    im = Image.open(p).convert('RGBA'); a = im.split()[3]; W, H = im.size; px = a.load()
    f = PX*scale/0.1; cells = set()
    for y in range(H):
        for x in range(W):
            if px[x, y] > 110: cells.add((math.floor((x-pvx+0.5)*f), math.floor((pvy-y-0.5)*f)))
    if kind == 'veg' and cells:
        j0 = min(j for _, j in cells); cells = {(i, j-j0+1) for i, j in cells}
    _png[k] = cells; return cells
def cells_for(o):
    k = (o.get('asset'), int(o.get('rotation', 0) or 0), round(float(o.get('scale', 1) or 1), 3))
    c = _fixture().get(k)
    if c: return c, 'fixture'
    c = png_cells(*k)
    return c, 'png'
