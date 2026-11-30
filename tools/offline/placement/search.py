"""Greedy slot search used to lay out dense areas (Pasar Barat, Pasar Timur, Kampung Timur).
Each item: dict(id, target=(x,z), rect=(x0,x1,z0,z1) allowed root range, ground=set of terrain types its
footprint may cover, npc=(lx,lz) landing offset if a life NPC stands in front, prefer=list of explicit
(x,z) slots tried first). Hard constraints = footprint pads + stall aprons, terrain, reserved boxes,
silhouette overlap (zero inside markets, else the visual-bounds limits), NPC body cover <= 12%."""
import math
from geom import overlap, base_cover, body_cover, STALL, YARD
def rect(x, z, fp, pad=0.0): return (x-fp[0]/2-pad, x+fp[0]/2+pad, z-fp[1]/2-pad, z+fp[1]/2+pad)
def inter(a, b, e=1e-6): return a[0] < b[1]-e and a[1] > b[0]+e and a[2] < b[3]-e and a[3] > b[2]+e
class World:
    def __init__(self, masks, tile, markets):
        self.masks = masks; self.tile = tile; self.markets = markets; self.placed = []; self.reserved = []; self.npcs = []
    def in_market(self, x, z): return any(M[0] <= x <= M[1] and M[2] <= z <= M[3] for M in self.markets)
    def kind(self, o):
        m = self.masks.by[o['id']]['m']; a = o.get('asset', '') + ' ' + (o.get('name') or '')
        if YARD.search(a): return 'yardtree'
        if m['cat'] == 'tree': return 'tree'
        if STALL.search(a): return 'stall'
        if m['cat'] == 'building': return 'building'
        e = self.masks.by[o['id']]; return 'small' if (e['j1']-e['j0']+1)*0.1 < 1.3 else 'prop'
    def ok(self, o, x, z, why=None):
        self.why = ''
        fp = o['fp']; k = self.kind(o); R = rect(x, z, fp)
        # terrain under footprint
        for c in range(math.floor(R[0]+.08), math.ceil(R[1]-.08)):
            for r in range(math.floor(R[2]+.08), math.ceil(R[3]-.08)):
                if self.tile(c, r) not in o['ground']: self.why='terrain %s'%self.tile(c,r); return False
        if k in ('tree', 'yardtree') and self.tile(math.floor(x), math.floor(z)) not in o['ground']: return False
        for q in self.reserved:
            if inter(R, q[1]): self.why='reserved '+q[0]; return False
        A = self.masks.by[o['id']]
        for p in self.placed:
            pk = p['kind']; pad = 0.2 if 'building' in (k, pk) else 0.12
            if o.get('solid', True) and p.get('solid', True):
                ra = rect(x, z, fp, pad); rb = rect(p['x'], p['z'], p['fp'])
                if k == 'stall': ra = (ra[0]-.13, ra[1]+.13, ra[2]-.13, ra[3]+.38) if o.get('rot', 0) == 0 else (ra[0]-.13, ra[1]+.38, ra[2]-.13, ra[3]+.13)
                if pk == 'stall': rb = (rb[0]-.25, rb[1]+.25, rb[2]-.25, rb[3]+.5)
                if inter(ra, rb): self.why='fp/apron '+p['id']; return False
            elif inter(rect(x, z, fp), rect(p['x'], p['z'], p['fp'])): self.why='fp '+p['id']; return False
            if abs((x-z)-(p['x']-p['z'])) > 16 or abs((x+z)-(p['x']+p['z'])) > 30: continue
            if 'ground/' in (o.get('asset') or '') or 'ground/' in (p.get('asset') or ''): continue  # flat litter (guard skips it too)
            B = self.masks.by[p['id']]
            ar = overlap(A, (x, z), B, (p['x'], p['z']))
            # margins: renderer masks re-rasterise by a few cells when an object moves (guard limits 0.02/0.05)
            if ar > 0 and (self.in_market(x, z) or self.in_market(p['x'], p['z'])): self.why='market overlap %.2f %s'%(ar,p['id']); return False
            if ar < 0.02: continue
            ks = {k, pk}
            if base_cover(A, (x, z), B, (p['x'], p['z'])) > 0.025: self.why='base '+p['id']; return False
            if abs((x+z)-(p['x']+p['z']))/math.sqrt(2) < 1.5 and ar > 0.025: self.why='side '+p['id']; return False
            if 'tree' in ks:
                other = pk if k == 'tree' else k
                if ar > (0.10 if other in ('building', 'stall', 'yardtree') else 0.30): self.why='tree %.2f %s'%(ar,p['id']); return False
            elif 'yardtree' in ks and ks & {'building', 'stall'} and ar > 0.25: self.why='yard '+p['id']; return False
            elif 'stall' in ks and ks & {'building', 'prop', 'stall'} and ar > 0.05: self.why='stall %.2f %s'%(ar,p['id']); return False
            elif k == pk == 'building' and ar > 0.2*min(len(A['cells']), len(B['cells']))*0.01: self.why='bldg %s'%p['id']; return False
        # NPC cover: this object's own NPC, and every placed NPC
        cand = dict(o, x=x, z=z)
        objs = self.placed + [cand]
        for n in self.npcs:
            f, _ = body_cover(n, [cand], self.masks)
            if f > 0.0 and body_cover(n, objs, self.masks)[0] > 0.12: self.why='covers npc %s'%(n,); return False
        if o.get('npc'):
            L = self.landing(o, x, z, k)
            if L is None: self.why='no landing'; return False
            n = (L[0]+0.7, L[1]+0.7); o['_npc'] = n
            if body_cover(n, self.placed, self.masks)[0] > 0.12: self.why='own npc covered'; return False
            for p in self.placed:
                if p.get('solid', True) and inter(rect(n[0], n[1], (0.7, 0.7)), rect(p['x'], p['z'], p['fp'])): self.why='npc in '+p['id']; return False
        return True
    def can_stand(self, lx, lz, extra):
        if self.tile(math.floor(lx), math.floor(lz)) in ('road', 'water', 'river', 'drain'): return False
        for p in self.placed + extra:
            if not p.get('solid', True): continue
            pad = 0.2 if p.get('kind') == 'building' else 0.12
            if inter(rect(lx, lz, (1.25, 1.0), pad), rect(p['x'], p['z'], p['fp'])): return False
        return True
    def landing(self, o, x, z, k):
        """semesta-life-play.js findLanding(site + landing offset) with the runtime canStand"""
        bx, bz = x+o['npc'][0], z+o['npc'][1]; me = [dict(o, x=x, z=z, kind=k)]
        for rad in range(4):
            for st in range(8):
                a = st*math.pi/4; nx = round((bx+math.cos(a)*rad)*2)/2; nz = round((bz+math.sin(a)*rad)*2)/2
                if self.can_stand(nx, nz, me): return (nx, nz)
        return None
    def place(self, o, x, z):
        o = dict(o, x=x, z=z, kind=self.kind(o)); self.placed.append(o)
        if o.get('npc'):
            L = self.landing(o, x, z, o['kind']); n = (L[0]+0.7, L[1]+0.7); self.npcs.append(n)
            self.reserved.append(('npc:'+o['id'], rect(n[0], n[1], (1.0, 1.0))))
            # keep every tile findLanding visits before the chosen one unchanged: reserve the chosen landing
            self.reserved.append(('land:'+o['id'], rect(L[0], L[1], (1.25+0.3, 1.0+0.3))))
        for r in o.get('reserve', []): self.reserved.append(('r:'+o['id'], (x+r[0], x+r[1], z+r[2], z+r[3])))
        return o
    def solve(self, items, step=0.5, log=print):
        out = {}
        for o in items:
            x0, x1, z0, z1 = o['rect']; tx, tz = o['target']
            cands = list(o.get('prefer', []))
            g = o.get('grid', step)
            xs = [x0+i*g for i in range(int(round((x1-x0)/g))+1)]; zs = [z0+i*g for i in range(int(round((z1-z0)/g))+1)]
            cands += sorted(((x, z) for x in xs for z in zs), key=lambda p: (abs(p[0]-tx)+abs(p[1]-tz)*o.get('zw', 1.0)))
            first = True
            for (x, z) in cands:
                good = self.ok(o, x, z)
                if first and not good: log('  ', o['id'], 'target', (x, z), 'rejected:', self.why)
                first = False
                if good:
                    self.place(o, x, z); out[o['id']] = [x, z]; break
            else:
                log('  !! no slot for', o['id'], o.get('name')); out[o['id']] = None
        return out
