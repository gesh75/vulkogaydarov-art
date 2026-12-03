import json,os
from PIL import Image,ImageOps
import numpy as np
D=str(__import__('pathlib').Path(__file__).resolve().parent / 'dist/img/s')+'/'
items=json.load(open(str(__import__('pathlib').Path(__file__).resolve().parent / 'data/items.json')))['items']
for i in items:
    out=D+i['id']+'-card.webp'
    src=D+i['id']+'-1-1400.webp'
    im=Image.open(src).convert('RGB');g=np.asarray(ImageOps.autocontrast(im.convert('L'),cutoff=2))
    # background = bright; content = dark-ish text/images; find row/col density
    dark=g<150
    cols=np.where(dark.mean(0)>0.01)[0];rows=np.where(dark.mean(1)>0.02)[0]
    w,h=im.size
    x0,x1=(cols[0],cols[-1]) if len(cols) else (0,w);y0=rows[0] if len(rows) else 0
    x0=max(0,x0-10);x1=min(w,x1+10);cw=max(x1-x0,w//2);ch=int(cw*0.56)
    y0=max(0,y0-10);box=(x0,y0,min(w,x0+cw),min(h,y0+ch))
    im.crop(box).resize((700,int(700*(box[3]-box[1])/(box[2]-box[0]))) ).save(out,'WEBP',quality=76)
print('ok')
