#!/usr/bin/env python3
"""Press-list card thumbnails (700x392), v2. Never crops the sides of a scan.
 - catalogs/books and near-square scans (h/w <= 1.3): the WHOLE scan, contained on a neutral background;
 - tall newspaper pages: full width, anchored at the first content row (skips blank top margin), so the headline stays.
Usage: python3 card_thumbs_v2.py            # regenerate every press card in dist/ and dist-launch/ (old ones are backed up once)
"""
import json, os, re, shutil, sys
import numpy as np
from PIL import Image
CW, CH = 700, 392
BG = (233, 225, 208)
ROOT = str(__import__('pathlib').Path(__file__).resolve().parent)+'/'

def content_top(im):
    g = np.asarray(im.convert('L'), dtype=np.float32)
    bg = np.percentile(g, 90)
    rows = np.where((g < bg - 45).mean(1) > 0.012)[0]
    return int(rows[0]) if len(rows) else 0

def make_card(im, kind='press'):
    im = im.convert('RGB'); w, h = im.size
    out = Image.new('RGB', (CW, CH), BG)
    if kind in ('catalog', 'book') or h / w <= 1.3:
        s = min(CW / w, CH / h); r = im.resize((max(1, int(w*s)), max(1, int(h*s))), Image.LANCZOS)
        out.paste(r, ((CW-r.size[0])//2, (CH-r.size[1])//2))
    else:
        ch = int(w * CH / CW); y0 = max(0, content_top(im) - 8)
        if y0 + ch > h: y0 = max(0, h - ch)
        out.paste(im.crop((0, y0, w, y0+ch)).resize((CW, CH), Image.LANCZOS), (0, 0))
    return out

def ptype(pub):
    p = (pub or '').strip()
    return 'catalog' if p.startswith('Каталог') else 'book' if p.startswith('Кн.') else 'press'

def card_for(d, iid, pub, force=False):
    src = f'{d}{iid}-1-1400.webp'; dst = f'{d}{iid}-card.webp'
    if not os.path.exists(src): return False
    make_card(Image.open(src), ptype(pub)).save(dst, 'WEBP', quality=78); return True

if __name__ == '__main__':
    items = json.load(open(ROOT+'data/items.json'))['items']
    for root in ('dist', 'dist-launch'):
        d = f'{ROOT}{root}/img/s/'
        bk = f'{ROOT}backup-cards-2026-11-11/{root}/'
        if not os.path.exists(bk):
            os.makedirs(bk)
            for i in items:
                f = f'{d}{i["id"]}-card.webp'
                if os.path.exists(f): shutil.copy(f, bk)
        n = sum(card_for(d, i['id'], i['publication']) for i in items); print(root, n, 'cards')
