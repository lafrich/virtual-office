"""Pasar Barat layout search (plaza x -30..-11, z 21..40). Prints a 'move' dict for plan.json."""
import json, sys, math
from common import *
from geom import Masks
from search import World
masks = Masks(sys.argv[1] if len(sys.argv) > 1 else '/tmp/prov.json')
doc = load_base()[0]['record']['document']
T = {(c['c'], c['r']): c['type'] for c in doc['map']['terrain']['cells']}
tile = lambda c, r: T.get((c, r), 'grass')
objs = {o['id']: o for o in doc['objects']}
W = World(masks, tile, [(-31, -11, 20, 40.9), (-6, 14, 20, 40.9)])
PL = {'plaza', 'grass'}; PLS = {'plaza', 'grass', 'sidewalk'}
def it(oid, target, rect=None, ground=PL, **kw):
    m = masks.by[oid]['m']; o = objs[oid]
    d = dict(id=oid, name=o.get('name'), asset=o.get('asset', ''), fp=m['fp'], target=target,
             rect=rect or (-30, -11, 21, 40.5), ground=ground, rot=int(o.get('rotation', 0) or 0),
             solid=o.get('collision') is not False and o.get('blocking') != 'no')
    d.update(kw); return d
items = [
 it('njh-toko-loak', (-14.0, 23.0), npc=(0, 2.6), reserve=[(-1, 1, 1.75, 3.0)]),
 it('njh-mushola', (-26.5, 23.5), reserve=[(-1, 1, 2.3, 3.6)]),
 it('jakarta-v3-4942', (-13.5, 37.5), npc=(0, 1.8)),
 it('njh-lapak-bekas', (-19.5, 23.5)),
 it('jakarta-v3-5046', (-27.5, 30.5)),
 it('njh-tenda-sate-madura', (-22.5, 30.5)),
 it('ref-hospital', (-17.0, 30.5)),
 it('jakarta-v3-13369', (-26.5, 37.5)),
 it('njh-tenda-pecel-lele', (-20.5, 37.0)),
 it('njh-lapak-siomay-batagor', (-16.5, 38.5), rect=(-30, -11, 21, 39.5), npc=(0, 1), prefer=[(-16.0, 39.5), (-15.5, 39.5), (-17.0, 39.5), (-29.0, 37.5), (-29.0, 36.5)]),
 it('njh-penanda-doa', (-21.0, 27.0), prefer=[(-20.5, 27.0), (-21.0, 27.5)]),
 it('jakarta-v3-22020', (-23.0, 21.75), grid=0.25),
 it('sprite-zhf6zq', (-23.75, 40.5), ground=PLS, grid=0.25),
 it('jakarta-green-v5-22740', (-22.5, 23.0), grid=0.25),
 it('jakarta-green-v5-22819', (-15.0, 40.5), ground=PLS, grid=0.25),
 it('njh-scavenge-botol-pasar-1', (-18.25, 21.75), grid=0.25),
 it('njh-scavenge-kardus-pasar-1', (-28.25, 33.5), grid=0.25),
]
ids = {i['id'] for i in items}
import re
FLATRE = re.compile(r'zebra|marka|jalan_garis|aspal|trotoar_|gorong|manhole|selokan|ground/', re.I)
AWAY = {'jakarta-v3-8252', 'jakarta-green-v5-22787', 'njh-atm-18'}  # notice board + house pot leave the plaza (to the NW kampung)
# fixed neighbours (everything else with a mask within reach of the plaza)
for oid, e in masks.by.items():
    o = objs.get(oid)
    if not o or oid in ids or oid in AWAY or o.get('type') in ('marker',) or FLATRE.search((o.get('asset') or '')+' '+(o.get('name') or '')): continue
    if -45 < o['x'] < 5 and 10 < o['z'] < 55:
        W.placed.append(dict(id=oid, x=o['x'], z=o['z'], fp=e['m']['fp'], asset=o.get('asset', ''), name=o.get('name'),
                             kind=W.kind(o), solid=o.get('collision') is not False and o.get('blocking') != 'no'))
# spawns (player) stay clear
for s in [(-14.5, 30.5), (-12.5, 30.5), (-14.5, 32.5), (-12.5, 32.5)]:
    W.reserved.append(('spawn', (s[0]-.6, s[0]+.6, s[1]-.6, s[1]+.6)))
res = W.solve(items)
print(json.dumps(res))
for n in W.npcs: print('npc', n)
