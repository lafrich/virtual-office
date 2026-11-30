"""Offline layout validator for the NJH map (mirrors tools/offline/overlap-audit.mjs).
Sprites are camera-facing billboards, so each silhouette (exported by export-masks.mjs
in screen tile units relative to its ground anchor) is translation-invariant."""
import json, math
S2 = math.sqrt(2)
FLAT = ('zebra','marka','jalan_garis','aspal','trotoar_','gorong','manhole','selokan','ground/')
def is_flat(o): s=(o.get('asset','')+' '+o.get('name','')).lower(); return any(k in s for k in FLAT)
def screen(x,z): return ((x-z)/S2, -(x+z)*0.35355339)
class Sprites:
    def __init__(self, path):
        M=json.load(open(path)); self.step=M['step']; self.by={}
        for o in M['objects']:
            ox,oy=screen(o['x'],o['z'])
            cells=set()
            for j,runs in o['rows']:
                for a,b in runs:
                    for i in range(a,b+1): cells.add((i,j))
            if not cells: continue
            js=[c[1] for c in cells]; j0,j1=min(js),max(js)
            band=j0+(j1-j0+1)*0.35
            self.by[o['id']]=dict(o=o,cells=cells,band=band,j0=j0,j1=j1,
              i0=min(c[0] for c in cells),i1=max(c[0] for c in cells))
    def cells_at(self, oid, x, z):
        e=self.by[oid]; sx,sy=screen(x,z); di=round(sx/self.step); dj=round(sy/self.step)
        return e, di, dj
def rect(x,z,fp): return (x-fp[0]/2,x+fp[0]/2,z-fp[1]/2,z+fp[1]/2)
def fp_overlap(a,b,E=0.02):
    A=rect(*a); B=rect(*b)
    ix=min(A[1],B[1])-max(A[0],B[0]); iz=min(A[3],B[3])-max(A[2],B[2])
    return (ix>E and iz>E), max(0,ix)*max(0,iz)
def iso_truth(a,b,E=0.02):
    A=rect(*a); B=rect(*b)
    bF=B[0]>=A[1]-E or B[2]>=A[3]-E; aF=A[0]>=B[1]-E or A[2]>=B[3]-E
    return 1 if bF and not aF else -1 if aF and not bF else 0
def sprite_pair(S, ida, pa, idb, pb):
    """pa/pb=(x,z). returns (area, baseCoverOfBack, front('a'|'b'|None))"""
    A,ai,aj=S.cells_at(ida,*pa); B,bi,bj=S.cells_at(idb,*pb)
    # quick bbox
    if A['i1']+ai<B['i0']+bi or B['i1']+bi<A['i0']+ai or A['j1']+aj<B['j0']+bj or B['j1']+bj<A['j0']+aj: return 0,0,0,0
    sh=(bi-ai,bj-aj); na=nb=n=0
    small,big,sw=(A,B,False) if len(A['cells'])<len(B['cells']) else (B,A,True)
    # transform small cells into big's frame
    if not sw: off=(ai-bi,aj-bj)
    else: off=(bi-ai,bj-aj)
    for (i,j) in small['cells']:
        c=(i+off[0],j+off[1])
        if c in big['cells']:
            n+=1
            # j in A frame / B frame
            ja = j if not sw else c[1]
            jb = c[1] if not sw else j
            if ja < A['band']: na+=1
            if jb < B['band']: nb+=1
    st=S.step*S.step
    return n*st, na*st, nb*st, 1
def audit(objs, S, strict_region=None, min_area=0.02):
    """objs: list of dict(id,x,z,fp,cat,name,asset). returns dict with fp hits, hard, soft."""
    solid=[o for o in objs if o.get('fp') and o['cat'] not in ('actor','marker','vehicle','ground') and not is_flat(o)]
    fph=[];hard=[];soft=[]
    for i in range(len(solid)):
        a=solid[i]
        for j in range(i+1,len(solid)):
            b=solid[j]
            hit,area=fp_overlap((a['x'],a['z'],a['fp']),(b['x'],b['z'],b['fp']))
            if hit: fph.append((a['id'],b['id'],round(area,2)))
            if a['id'] not in S.by or b['id'] not in S.by: continue
            ar,ba,bb,_=sprite_pair(S,a['id'],(a['x'],a['z']),b['id'],(b['x'],b['z']))
            if ar<min_area: continue
            t=iso_truth((a['x'],a['z'],a['fp']),(b['x'],b['z'],b['fp']))
            if t==0: t=1 if (b['x']+b['z'])>(a['x']+a['z']) else -1
            base=ba if t>0 else bb
            side=abs((a['x']+a['z'])-(b['x']+b['z']))/S2<1.5
            rs=[]
            if base>0.05: rs.append('covers-base')
            if side and ar>0.05: rs.append('side-by-side')
            arA=len(S.by[a['id']]['cells'])*S.step**2; arB=len(S.by[b['id']]['cells'])*S.step**2
            regs=strict_region if (strict_region and isinstance(strict_region[0],(list,tuple))) else ([strict_region] if strict_region else [])
            if ar>0.02 and any(R[0]<=o['x']<=R[1] and R[2]<=o['z']<=R[3] for R in regs for o in (a,b)): rs.append('strict-region')
            rec=dict(a=a['id'],b=b['id'],an=a.get('name'),bn=b.get('name'),area=round(ar,2),base=round(base,2),reasons=rs)
            (hard if rs else soft).append(rec)
    return dict(fp=fph,hard=hard,soft=soft)
