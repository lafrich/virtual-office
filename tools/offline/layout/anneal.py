"""Simulated-annealing clean-up pass after the greedy placement (solve_layout.py).
Cost = hard violations (footprint/use-point/tile) + sprite rules (HARD everywhere,
<=10% overlap inside the market) + a small displacement term."""
import numpy as np, math, random
import layout_lib as L
class Bit:
    def __init__(self,S):
        self.step=S.step; self.b={}
        for k,e in S.by.items():
            W=e['i1']-e['i0']+1; H=e['j1']-e['j0']+1
            a=np.zeros((H,W),bool)
            for (i,j) in e['cells']: a[j-e['j0'],i-e['i0']]=True
            nb=int(math.ceil((e['band']-e['j0'])))
            self.b[k]=(a,e['i0'],e['j0'],nb,a.sum()*S.step**2)
    def pair(self,ka,pa,kb,pb):
        A,ai0,aj0,anb,_=self.b[ka]; B,bi0,bj0,bnb,_=self.b[kb]
        ua,va=L.screen(*pa); ub,vb=L.screen(*pb)
        ax=round(ua/self.step)+ai0; ay=round(va/self.step)+aj0
        bx=round(ub/self.step)+bi0; by=round(vb/self.step)+bj0
        x0=max(ax,bx); x1=min(ax+A.shape[1],bx+B.shape[1]); y0=max(ay,by); y1=min(ay+A.shape[0],by+B.shape[0])
        if x0>=x1 or y0>=y1: return 0,0,0
        sa=A[y0-ay:y1-ay,x0-ax:x1-ax]; sb=B[y0-by:y1-by,x0-bx:x1-bx]
        m=sa&sb
        n=m.sum()
        if not n: return 0,0,0
        st=self.step**2
        ra=max(0,min(y1,ay+anb)-y0); rb=max(0,min(y1,by+bnb)-y0)
        na=m[:ra].sum() if ra>0 else 0; nb=m[:rb].sum() if rb>0 else 0
        return n*st,na*st,nb*st
def run(items, statics, ctx, iters=60000, seed=7, log=print):
    """items: list of dict(id,x,z,x0,z0,fp,cat,solid,pin,anyblock,own_use(list of rel pts), allow)
       statics: list of dict(id,x,z,fp,solid) fixed obstacles.
       ctx: dict(valid_tiles(fn), in_market(fn), bit(Bit), maxr)"""
    rnd=random.Random(seed); bit=ctx['bit']; inm=ctx['in_market']
    allx=items+statics
    def unary(o,x,z):
        c=0.0
        if not ctx['tiles_ok'](o,x,z): c+=200
        d=abs(x-o['x0'])+abs(z-o['z0'])
        if o['pin'] and d>8.01: c+=200
        if not o['anyblock'] and d>18: c+=200
        if o.get('market') and not inm(x,z): c+=200
        if not o.get('market') and ctx['in_m2'](x,z): c+=200
        if o['cat']=='tree' and (inm(x,z) or inm(x-1,z-1) or inm(x+1,z+1)): c+=200
        return c+0.04*d
    def pc(o,x,z,p,px,pz):
        c=0.0
        if abs(px-x)>9 or abs(pz-z)>9:
            # sprites up to ~7 wide; cheap reject on screen distance
            if abs((x-z)-(px-pz))/L.S2>8 and abs((x+z)-(px+pz))>30: return 0
        g=0.25 if (o['solid'] and p['solid']) else 0.0
        ox=(o['fp'][0]+p['fp'][0])/2+g-abs(px-x); oz=(o['fp'][1]+p['fp'][1])/2+g-abs(pz-z)
        if ox>0.02 and oz>0.02: c+=150+40*ox*oz
        for (ux,uz) in o['use']:
            if abs(px-(x+ux))<p['fp'][0]/2+0.25 and abs(pz-(z+uz))<p['fp'][1]/2+0.25: c+=150
        for (ux,uz) in p['use']:
            if abs(x-(px+ux))<o['fp'][0]/2+0.25 and abs(z-(pz+uz))<o['fp'][1]/2+0.25: c+=150
        if o['id'] not in bit.b or p['id'] not in bit.b: return c
        ar,ba,bb=bit.pair(o['id'],(x,z),p['id'],(px,pz))
        if ar<0.02: return c
        t=L.iso_truth((x,z,o['fp']),(px,pz,p['fp']))
        if t==0: t=1 if (px+pz)>(x+z) else -1
        base=ba if t>0 else bb
        if base>0.05: c+=30+20*base
        if abs((x+z)-(px+pz))/L.S2<1.5 and ar>0.05: c+=30+20*ar
        if (inm(x,z) or inm(px,pz)) and ar>0.02: c+=15+10*ar
        return c
    def ocost(i,x,z):
        o=items[i]; c=unary(o,x,z)
        for p in allx:
            if p is o: continue
            c+=pc(o,x,z,p,p['x'],p['z'])
        return c
    def total():
        t=0
        for i,o in enumerate(items):
            t+=unary(o,o['x'],o['z'])
            for p in allx[i+1:]: t+=pc(o,o['x'],o['z'],p,p['x'],p['z'])
        return t
    cur=[ocost(i,o['x'],o['z']) for i,o in enumerate(items)]
    T0=20.0
    best=total(); log('anneal start',round(best,1))
    for it in range(iters):
        T=T0*(1-it/iters)+0.05
        bad=[i for i,c in enumerate(cur) if c-0.04*(abs(items[i]['x']-items[i]['x0'])+abs(items[i]['z']-items[i]['z0']))>1] if it%200==0 else bad
        if it%200==0 and not bad and it>iters*0.3: break
        i=rnd.choice(bad) if bad and rnd.random()<0.85 else rnd.randrange(len(items))
        o=items[i]
        if rnd.random()<0.3:
            nx=o['x']+rnd.randint(-16,16)*0.5; nz=o['z']+rnd.randint(-16,16)*0.5
        else:
            r=rnd.choice((0.5,0.5,1,1.5,2,3,5))
            nx=o['x']+rnd.choice((-1,0,1))*r; nz=o['z']+rnd.choice((-1,0,1))*r
        if rnd.random()<0.1: nx,nz=o['x0'],o['z0']
        nc=ocost(i,nx,nz); oc=ocost(i,o['x'],o['z'])
        dlt=nc-oc
        if dlt<0 or rnd.random()<math.exp(-dlt/T):
            o['x'],o['z']=nx,nz
            # refresh neighbours lazily
            cur[i]=nc
            for j,q in enumerate(items):
                if j!=i and abs(q['x']-nx)<12 and abs(q['z']-nz)<14: cur[j]=ocost(j,q['x'],q['z'])
        if it%5000==0: log('it',it,'T',round(T,2),'bad',len(bad),'sum',round(sum(cur),1))
    # repair pass: exhaustive search for anything still violating
    def badlist(): return [i for i,o in enumerate(items) if ocost(i,o['x'],o['z'])-0.04*(abs(o['x']-o['x0'])+abs(o['z']-o['z0']))>1]
    for rep in range(3):
        badl=badlist()
        log('repair',rep,[items[i]['id'] for i in badl])
        if not badl: break
        for i in badl:
            o=items[i]; bestc=ocost(i,o['x'],o['z']); bp=(o['x'],o['z'])
            R=8 if o['pin'] else 12
            for a in range(-2*R,2*R+1):
                for b in range(-2*R,2*R+1):
                    x=o['x0']+a*0.5; z=o['z0']+b*0.5
                    if unary(o,x,z)>=100: continue
                    c=ocost(i,x,z)
                    if c<bestc: bestc,bp=c,(x,z)
            if bestc>20 and not o['pin'] and not o.get('noeast') and ctx.get('east'):
                was=o['anyblock']; o['anyblock']=True; found=False; emin=1e9
                for (x,z) in ctx['east']:
                    if unary(o,x,z)>=100: continue
                    c=ocost(i,x,z); emin=min(emin,c)
                    if c<bestc*0.5 and c<bestc-5: bestc,bp=c,(x,z); found=True
                if not found: o['anyblock']=was
                log('   east min',round(emin,1))
            o['x'],o['z']=bp
            log('  ',o['id'],'->',bp,round(bestc,1))
    log('anneal end',round(total(),1))
    return items
