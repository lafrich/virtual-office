"""Silhouette geometry for the placement pass (same conventions as tests/njh-overlap-guard.test.cjs and
tools/njh-visual-bounds-check.cjs): masks in 0.1 screen-tile cells, j up, anchored at the object root;
screen(x,z)=((x-z)/sqrt2, -(x+z)*0.35355); higher x+z is drawn in front."""
import json, math, re
S2 = math.sqrt(2)
STALL = re.compile(r'lapak(?!_silver|.manusia)|tenda|gerobak|booth|payung_pedagang|br-warung|br-lapak|siomay_cart', re.I)
YARD = re.compile(r'tanaman_pohon|rumpun_bambu', re.I)
class Masks:
    def __init__(self, path):
        M = json.load(open(path)); self.step = M['step']; self.by = {}
        for m in M['objects']:
            cells = set()
            for j, runs in m['rows']:
                for a, b in runs:
                    for i in range(a, b+1): cells.add((i, j))
            if cells: self.by[m['id']] = dict(m=m, cells=cells, i0=min(c[0] for c in cells), i1=max(c[0] for c in cells),
                                              j0=min(c[1] for c in cells), j1=max(c[1] for c in cells))
    def add_cells(self, oid, m, cells):
        self.by[oid] = dict(m=m, cells=cells, i0=min(c[0] for c in cells), i1=max(c[0] for c in cells),
                            j0=min(c[1] for c in cells), j1=max(c[1] for c in cells))
def off(x, z, step=0.1): return round((x-z)/S2/step), round(-(x+z)*0.35355339/step)
def overlap(A, pa, B, pb):
    ai, aj = off(*pa); bi, bj = off(*pb)
    if A['i1']+ai < B['i0']+bi or B['i1']+bi < A['i0']+ai or A['j1']+aj < B['j0']+bj or B['j1']+bj < A['j0']+aj: return 0.0
    s, g, so, go = (A, B, (ai, aj), (bi, bj)) if len(A['cells']) < len(B['cells']) else (B, A, (bi, bj), (ai, aj))
    di, dj = so[0]-go[0], so[1]-go[1]
    return sum(1 for (i, j) in s['cells'] if (i+di, j+dj) in g['cells'])*0.01
def base_cover(A, pa, B, pb):
    """area of the lowest 35% of the BACK sprite covered by the front one (guard rule 2)."""
    ai, aj = off(*pa); bi, bj = off(*pb)
    front_is_b = (pb[0]+pb[1]) > (pa[0]+pa[1])
    back, bo, fr, fo = (A, (ai, aj), B, (bi, bj)) if front_is_b else (B, (bi, bj), A, (ai, aj))
    band = back['j0']+(back['j1']-back['j0']+1)*0.35
    di, dj = bo[0]-fo[0], bo[1]-fo[1]
    return sum(1 for (i, j) in back['cells'] if j < band and (i+di, j+dj) in fr['cells'])*0.01
def body_cover(npc, objs, masks):
    """fraction of a 0.7x1.8 screen-tile NPC body at npc=(x,z) hidden by sprites drawn in front."""
    ni, nj = off(*npc); hit = 0; tot = 0; by = {}
    front = [o for o in objs if o['x']+o['z'] > npc[0]+npc[1]+1e-6 and abs((o['x']-o['z'])-(npc[0]-npc[1])) < 12 and o['id'] in masks.by]
    for i in range(-3, 4):
        for j in range(0, 18):
            tot += 1
            for o in front:
                e = masks.by[o['id']]; oi, oj = off(o['x'], o['z'])
                if (ni+i-oi, nj+j-oj) in e['cells']: hit += 1; by[o['id']] = by.get(o['id'], 0)+1; break
    return hit/tot, by
