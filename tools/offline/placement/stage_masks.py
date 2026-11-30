"""Render every candidate new object once so the solver gets renderer masks (not PNG guesses):
writes a staging copy of the working city with all plan['all_add'] objects parked in a grid, the caller builds
+ exports masks from it, then restores the working city.  python3 stage_masks.py plan.json out.city.json"""
import json, sys, copy
from common import *
plan = json.load(open(sys.argv[1])); city = json.loads(CITY.read_text()); objs = city['record']['document']['objects']
have = {o['id'] for o in objs}; snap = {a['file']: a for a in json.loads(SNAP.read_text())['assets']}
k = 0
for a in plan['all_add']:
    if a['id'] in have: continue
    o = dict(dict(type='sprite', y=0, layer='prop'), **a); o.update(collision=False, blocking='no')
    s = snap.get(a['asset']) or veg_catalog().get(a['asset']) or pack_catalog().get(a['asset']) or {}
    o['width'] = s.get('width', 2); o['height'] = s.get('height', 2)
    o['x'] = -30 + (k % 12)*4.0; o['z'] = 47.5 + (k//12)*6.0; k += 1; objs.append(o)
json.dump(city, open(sys.argv[2], 'w')); print('staged', k)
