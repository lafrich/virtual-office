"""Shared helpers for the NJH placement pass (preview/njh-apk-placement).
Paths are relative to this repo; the asset mirror is the offline build mirror."""
import json, math, os, re
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
CITY = REPO/'world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'
META = REPO/'world-builder/njh-map-preview/njh-map-meta.json'
SNAP = REPO/'tools/njh-catalog-snapshot.json'
MASKS = REPO/'tests/fixtures/njh-sprite-masks.json'
MIRROR = Path(os.environ.get('NJH_MIRROR', '/workspace/njh-offline-mirror'))
SB = MIRROR/'vlap-raw/assets/street_buildings'
PX = math.sqrt(2)/64

def load_city(): return json.loads(CITY.read_text())
def save_city(c): CITY.write_text(json.dumps(c, indent=2, ensure_ascii=False)+'\n')
def load_meta(): return json.loads(META.read_text())
def save_meta(m): META.write_text(json.dumps(m, indent=1, ensure_ascii=False)+'\n')

_veg = None
def veg_catalog():
    global _veg
    if _veg is None:
        s = (REPO/'world-builder/vegetation-catalog.js').read_text()
        _veg = {e['file']: e for e in json.loads(re.search(r'const entries=(\[.*?\]);', s, re.S).group(1))}
    return _veg

_pk = None
def pack_catalog():
    """Published pipeline packs (indonesia*, mainkan_gameplay, jakarta_urban) by 'pipeline:<id>'."""
    global _pk
    if _pk is None:
        _pk = {}
        for f in ('indonesia_200_catalog.json', 'indonesia_catalog.json', 'indonesia_custom_catalog.json',
                  'mainkan_gameplay_catalog.json', 'jakarta_urban_catalog.json'):
            p = SB/f
            if not p.exists(): continue
            d = json.loads(p.read_text()); arr = d['assets'] if isinstance(d, dict) else d
            for a in arr: _pk.setdefault('pipeline:'+a['id'], a)
        js = (REPO/'world-builder/pipeline-catalog.js').read_text()
        for m in re.finditer(r'\{"id":"([a-z0-9_]+)","file":"pipeline:', js):
            dec = json.JSONDecoder()
            try: a, _ = dec.raw_decode(js, m.start())
            except Exception: continue
            _pk.setdefault(a['file'], a)
    return _pk

def png_for(asset, rotation=0):
    """(path, pivot) of the sprite PNG for an asset in the mirror, or None."""
    v = veg_catalog().get(asset)
    if v: return MIRROR/'vlap-raw/assets/vegetation_kebonsirih'/v['relativeFile'], v['pivot'], 'veg'
    a = pack_catalog().get(asset)
    if a:
        view = {0: 'sw', 90: 'se', 180: 'ne', 270: 'nw'}[int(rotation) % 360]
        var = a.get('variants', {}).get(view) or a.get('variants', {}).get('sw')
        return SB/var['file'], var['pivot'], 'pack'
    return None

def load_base(rev='63954e5'):
    import subprocess
    g = lambda p: json.loads(subprocess.run(['git', '-C', str(REPO), 'show', rev+':'+str(p.relative_to(REPO))], capture_output=True, text=True, check=True).stdout)
    return g(CITY), g(META)

def snapshot():
    return {a['file']: a for a in json.loads(SNAP.read_text())['assets']}
def catent(asset, snap=None):
    snap = snap or snapshot()
    return snap.get(asset) or veg_catalog().get(asset) or pack_catalog().get(asset)
def category(o, snap=None):
    """mirror of world-builder/style-rules.js category()"""
    s = catent(o.get('asset'), snap) if o.get('type') == 'sprite' else None
    t = o.get('type')
    if t in ('avatar', 'npc', 'pedestrian', 'crowd', 'quest_npc'): return 'actor'
    if t == 'vehicle': return 'vehicle'
    if t == 'marker': return 'marker'
    if s:
        src = s.get('source')
        if src == 'pipeline-vegetation': return 'tree' if 'trees' in s.get('group', '') else 'ground'
        idf = (str(s.get('id', ''))+' '+o.get('asset', '')).lower()
        if re.search(r'bangku|chair|armchair|stool', idf): return 'bench'
        if re.search(r'meja|table', idf): return 'table'
        if re.search(r'lamp|tiang', idf): return 'lamp'
        if re.search(r'tong_sampah|trash|bin', idf): return 'trash'
        if re.search(r'pohon|tree|vegetation', idf): return 'tree'
        if s.get('group') in ('jalan', 'kampung', 'gang', 'loak') and src in ('pipeline-street', 'custom-building'): return 'building'
        if s.get('group') in ('taman', 'prop', 'sinyal'): return 'prop'
        return 'furniture'
    return 'building' if t in ('building', 'shop') else 'prop'
def footprint(o, cat, snap=None):
    s = catent(o.get('asset'), snap) or {}
    rot = int(o.get('rotation', 0) or 0) % 180
    sc = float(o.get('scale', 1) or 1)
    if cat == 'building':
        w, d = (s.get('footprint') or [o.get('w', 6), o.get('d', 5)])
        if rot == 90: w, d = d, w
        return [w*sc, d*sc]
    native = {'tree': [1.4, 1.4], 'ground': [.2, .2], 'bench': [2, 1], 'table': [2, 1.6], 'trash': [.95, .95], 'lamp': [.75, .75], 'prop': [1.25, 1], 'furniture': [1.4, 1.2]}.get(cat, [1.2, 1.2])
    w, d = s.get('footprint') or native
    if s.get('rotateFootprint') and rot == 90: w, d = d, w
    if cat == 'tree': return [w, d]
    return [w*sc, d*sc]
