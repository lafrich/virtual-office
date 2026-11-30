"""Fast silhouette preview (no browser): terrain diamonds + every sprite mask painted in renderer depth
order (x+z), NPC bodies in red.  python3 iso_preview.py masks.json out.png x0,x1,z0,z1 [npcs.json]"""
import json, sys, math
from PIL import Image, ImageDraw
from common import *
from geom import Masks, off, STALL, YARD
masks = Masks(sys.argv[1]); out = sys.argv[2]; x0, x1, z0, z1 = map(float, sys.argv[3].split(','))
npcs = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else []
doc = load_city()['record']['document']; objs = {o['id']: o for o in doc['objects']}
P = 4  # px per 0.1 cell
S2 = math.sqrt(2)
def scr(x, z): return ((x-z)/S2, -(x+z)*0.35355339)
corners = [scr(x0, z0), scr(x1, z0), scr(x0, z1), scr(x1, z1)]
sx0 = min(c[0] for c in corners)-3; sx1 = max(c[0] for c in corners)+3
sy0 = min(c[1] for c in corners)-1; sy1 = max(c[1] for c in corners)+9
Wd, Ht = int((sx1-sx0)*10*P), int((sy1-sy0)*10*P)
im = Image.new('RGB', (Wd, Ht), (40, 110, 50)); g = ImageDraw.Draw(im)
px = lambda sx, sy: ((sx-sx0)*10*P, (sy1-sy)*10*P)
col = {'road': (70, 70, 75), 'sidewalk': (185, 185, 175), 'plaza': (220, 205, 175), 'river': (70, 120, 170), 'water': (70, 120, 170), 'drain': (40, 90, 120), 'grass': (90, 160, 80)}
for c in doc['map']['terrain']['cells']:
    if not (x0-2 <= c['c'] <= x1+2 and z0-2 <= c['r'] <= z1+2): continue
    pts = [px(*scr(c['c']+a, c['r']+b)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    g.polygon(pts, fill=col.get(c['type'], (200, 0, 200)), outline=(0, 0, 0) if c['type'] == 'road' else None)
items = []
for oid, e in masks.by.items():
    o = objs.get(oid)
    if not o: continue
    if not (x0-4 <= o['x'] <= x1+4 and z0-4 <= o['z'] <= z1+4): continue
    a = o.get('asset', '')+' '+(o.get('name') or '')
    k = 'yard' if YARD.search(a) else 'tree' if e['m']['cat'] == 'tree' else 'stall' if STALL.search(a) else e['m']['cat']
    items.append((o['x']+o['z'], 'o', o, e, k))
for n in npcs: items.append((n[0]+n[1]+1e-3, 'n', n, None, 'npc'))
C = {'building': (230, 140, 90), 'tree': (30, 120, 40), 'yard': (80, 170, 60), 'stall': (90, 160, 230), 'prop': (230, 220, 90), 'furniture': (200, 200, 240), 'trash': (130, 130, 130), 'lamp': (250, 250, 250), 'bench': (160, 110, 60)}
for d, t, o, e, k in sorted(items, key=lambda q: q[0]):
    if t == 'n':
        sx, sy = scr(o[0], o[1]); a = px(sx-0.3, sy+1.7); b = px(sx+0.3, sy)
        g.rectangle([a, b], fill=(230, 30, 30), outline=(0, 0, 0)); continue
    oi, oj = off(o['x'], o['z']); c = C.get(k, (255, 0, 255))
    for (i, j) in e['cells']:
        X = (((i+oi)*0.1)-sx0)*10*P; Y = (sy1-((j+oj+1)*0.1))*10*P
        g.rectangle([X, Y, X+P-1, Y+P-1], fill=c)
    # outline via bbox of cells per row edges
    sx, sy = scr(o['x'], o['z']); X, Y = px(sx, sy)
    g.text((X-20, Y-10), (o.get('name') or o['id'])[:16], fill=(0, 0, 0))
im.save(out); print(out, im.size)
