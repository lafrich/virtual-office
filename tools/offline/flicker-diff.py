# Diff the 8 still frames per spot from flicker-check.mjs; HUD clock area masked out.
import json,sys
from PIL import Image,ImageChops
import numpy as np
d=json.load(open(sys.argv[1]));out=[]
for s in d:
    ims=[np.asarray(Image.open(f).convert('RGB')).astype(int) for f in s['files']]
    h,w,_=ims[0].shape;acc=np.zeros((h,w),bool);flips=0
    for a,b in zip(ims,ims[1:]):
        m=np.abs(a-b).sum(2)>40;acc|=m
    acc[:int(h*.27),:int(w*.18)]=False   # Profil clock
    share=acc.mean();ys,xs=np.nonzero(acc)
    out.append({'spot':s['name'],'changedShare':round(float(share),4),'bbox':[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else None})
    Image.fromarray((acc*255).astype('uint8')).save(s['files'][0].replace('-0.png','-diffmask.png'))
print(json.dumps(out,indent=1))
