#!/usr/bin/env python3
"""Generate WebP derivatives + OG images into dist/. Cached (skips existing)."""
import json,os,sys
from multiprocessing import Pool
from PIL import Image, ImageOps
S='/workspace/vulko-archive-site/';D='/workspace/vulko-site-v3/dist/'
ORIG='/workspace/vulko-archive/originals-picks/';PAGES='/workspace/vulko-library/pages/'
for d in('a','s','og'):os.makedirs(D+'img/'+d,exist_ok=True)
def save(im,path,w,q):
    if os.path.exists(path):return
    if im.size[0]>w:im=im.resize((w,round(im.size[1]*w/im.size[0])),Image.LANCZOS)
    im.save(path,'WEBP',quality=q,method=5)
def job(t):
    kind,src,key=t
    im=ImageOps.exif_transpose(Image.open(src));im=im.convert('RGB')
    if kind=='a':
        save(im,f'{D}img/a/{key}-480.webp',480,78);save(im,f'{D}img/a/{key}-1000.webp',1000,80);save(im,f'{D}img/a/{key}-full.webp',2400,82)
        og=f'{D}img/og/a-{key}.jpg'
        if not os.path.exists(og):
            bg=Image.new('RGB',(1200,630),(31,27,22));c=ImageOps.contain(im,(1200-80,630-80),Image.LANCZOS);bg.paste(c,((1200-c.size[0])//2,(630-c.size[1])//2));bg.save(og,quality=82)
    else:
        save(im,f'{D}img/s/{key}-700.webp',700,76);save(im,f'{D}img/s/{key}-1400.webp',1400,78);save(im,f'{D}img/s/{key}-full.webp',3200,80)
        og=f'{D}img/og/s-{key}.jpg'
        if not os.path.exists(og) and key.endswith('-1'):
            w,h=im.size;c=im.crop((0,0,w,min(h,int(w*630/1200))));c=c.resize((1200,round(c.size[1]*1200/w)),Image.LANCZOS)
            bg=Image.new('RGB',(1200,630),(246,241,231));bg.paste(c,(0,0));bg.save(og,quality=82)
    return key
if __name__=='__main__':
    items=json.load(open(S+'data/items.json'))['items'];art=json.load(open(S+'data/paintings.json'))['items']
    jobs=[]
    for a in art:
        n=a['id'][1:];jobs.append(('a',ORIG+n+'.jpg',n))
    for i in items:
        im=i['images']; im=eval(im) if isinstance(im,str) else im
        n=i['id'].replace('rb-smolyan-','')
        for k,p in enumerate(im,1):
            h=f'{PAGES}{n}-{k}.jpg';s=S+p
            if os.path.exists(h) and Image.open(h).size[0]>Image.open(s).size[0]:s=h
            jobs.append(('s',s,f'{i["id"]}-{k}'))
    with Pool(4) as p:
        for r in p.imap_unordered(job,jobs):pass
    print('done',len(jobs))
