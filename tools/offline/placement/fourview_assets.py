# 4-view facing sheet of every asset on the map. Run from /workspace/njh-apk-placement (needs work/runtime-catalog.json and the www-after-fix bundle).
import json,collections,os
from PIL import Image, ImageDraw
from urllib.parse import urlparse,unquote
cat={e['file']:e for e in json.load(open('work/runtime-catalog.json'))}
a=json.load(open('repo/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json'))['record']['document']['objects']
idx=collections.defaultdict(list)
for dp,dn,fn in os.walk('www-after-fix'):
    for f in fn:
        if f.endswith('.png'): idx[f].append(os.path.join(dp,f))
def find(x):
    if not x: return None
    if isinstance(x,dict): x=x.get('file') or x.get('url')
    if not x: return None
    if x.startswith('http'): p='www-after-fix'+unquote(urlparse(x).path); return p if os.path.isfile(p) else None
    c=[p for p in idx.get(os.path.basename(x),[]) if p.endswith(x)]
    return c[0] if c else None
used=collections.defaultdict(set)
for o in a:
    if not o.get('asset') or o.get('type') in ('vehicle','npc','avatar','pedestrian','marker','quest_npc'):continue
    used[o['asset']].add(o.get('rotation',0))
rows=[];issues=[]
for asset,rots in sorted(used.items()):
    e=cat.get(asset) or {}
    v=e.get('variants') or {}
    views={k:find(v.get(k)) for k in ['sw','se','ne','nw']}
    if not any(views.values()):
        nm=asset.split(':',1)[-1]
        c=[p for f,ps in idx.items() if f.startswith(nm) for p in ps] or ([find(asset)] if find(asset) else [])
        if c: views['sw']=sorted(c,key=len)[0]
    nv=sum(1 for x in views.values() if x)
    for r in rots:
        f=['sw','se','ne','nw'][(r//90)%4]
        if not views.get(f) and nv>1: issues.append((asset,r,f,'used facing missing'))
    if not nv: issues.append((asset,'no png resolved'))
    rows.append((asset,sorted(rots),views))
for i in issues: print(i)
print(collections.Counter(sum(1 for x in r[2].values() if x) for r in rows))
cell=96; cols=2; per=len(rows)
W=cols*(170+4*cell); Hh=((per+cols-1)//cols)*(cell+4)
sheet=Image.new('RGB',(W,Hh),(40,110,60)); d=ImageDraw.Draw(sheet)
for i,(asset,rots,views) in enumerate(rows):
    cx=(i%cols)*(170+4*cell); cy=(i//cols)*(cell+4)
    d.text((cx+3,cy+3),asset.split(':')[-1][:26],fill=(255,255,255)); d.text((cx+3,cy+16),'rot '+','.join(map(str,rots)),fill=(255,255,0))
    usedf={['sw','se','ne','nw'][(r//90)%4] for r in rots}
    for j,k in enumerate(['sw','se','ne','nw']):
        x=cx+170+j*cell
        if views[k]:
            im=Image.open(views[k]).convert('RGBA'); im.thumbnail((cell-6,cell-6),Image.NEAREST); sheet.paste(im,(x+3,cy+3),im)
        else: d.text((x+40,cy+40),'-',fill=(200,200,200))
        d.text((x+2,cy+cell-14),k,fill=(255,255,255))
        if k in usedf: d.rectangle([x,cy,x+cell-1,cy+cell-1],outline=(255,60,60),width=2)
sheet.save('renders/FOUR-VIEWS-ASSETS.jpg',quality=85); print(sheet.size, os.path.getsize('renders/FOUR-VIEWS-ASSETS.jpg'))
