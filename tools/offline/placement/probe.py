"""Interactive layout probe: python3 probe.py spec.py  (spec defines ORDER=[(id,x,z,ground,extra)...] and REGION ids to clear)"""
import sys, json
src = open('make_plan.py').read().split('# ---------------------------------------------------------------- run')[0]
sys.argv = ['x', '/tmp/x.json']; exec(compile(src, 'mp', 'exec'))
placed_init()
for s in [(-14.5, 30.5), (-12.5, 30.5), (-14.5, 32.5), (-12.5, 32.5)]:
    W.reserved.append(('spawn', (s[0]-.6, s[0]+.6, s[1]-.6, s[1]+.6)))
ITEMS = {i['id']: i for _, its in REGIONS for i in its}
def run(order, clear, radius=1.5, grid=0.5):
    W.placed = [p for p in W.placed if p['id'] not in clear]
    res = {}
    for oid, x, z in order:
        o = ITEMS[oid]
        if W.ok(o, x, z): W.place(o, x, z); res[oid] = (x, z); print('  ok  %-26s (%.2f,%.2f)' % (oid, x, z)); continue
        why = W.why
        g = o.get('grid', grid); n = int(radius/g)
        cands = sorted(((x+i*g, z+j*g) for i in range(-n, n+1) for j in range(-n, n+1)), key=lambda p: abs(p[0]-x)+abs(p[1]-z))
        for (cx, cz) in cands:
            if W.ok(o, cx, cz): W.place(o, cx, cz); res[oid] = (cx, cz); print('  ~   %-26s (%.2f,%.2f) wanted (%.2f,%.2f): %s' % (oid, cx, cz, x, z, why)); break
        else: print('  !!  %-26s (%.2f,%.2f): %s' % (oid, x, z, why)); res[oid] = None
    return res
def pack(ids, rect, ground, clear, key=None, grid=0.5, fixed=()):
    W.placed = [p for p in W.placed if p['id'] not in clear]
    for oid, x, z in fixed: W.place(ITEMS[oid], x, z)
    x0, x1, z0, z1 = rect
    xs = [x0+i*grid for i in range(int((x1-x0)/grid)+1)]; zs = [z0+i*grid for i in range(int((z1-z0)/grid)+1)]
    cands = sorted(((x, z) for x in xs for z in zs), key=key or (lambda p: (p[1], p[0])))
    res = {}
    for oid in ids:
        o = dict(ITEMS[oid], ground=ground)
        for (x, z) in cands:
            if W.ok(o, x, z): W.place(o, x, z); res[oid] = (x, z); break
        else: res[oid] = None
        print('  %-26s %s' % (oid, res[oid]))
    return res
