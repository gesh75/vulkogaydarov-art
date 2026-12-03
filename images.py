#!/usr/bin/env python3
"""Generate WebP derivatives + progressive OG images into output dir. Cached (skips existing)."""
import argparse, ast, json, os
from multiprocessing import Pool
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--data-dir', default=str(ROOT / 'data'))
ap.add_argument('--out-dir', default=str(ROOT / 'dist'))
ap.add_argument('--orig-dir', default=os.environ.get('VULKO_ORIG_DIR', str(ROOT.parent / 'vulko-archive' / 'originals-picks')))
ap.add_argument('--pages-dir', default=os.environ.get('VULKO_PAGES_DIR', str(ROOT.parent / 'vulko-library' / 'pages')))
ap.add_argument('--workers', type=int, default=4)
ARGS = ap.parse_args()

DATA_DIR = Path(ARGS.data_dir)
OUT_DIR = Path(ARGS.out_dir)
ORIG_DIR = Path(ARGS.orig_dir)
PAGES_DIR = Path(ARGS.pages_dir)

for sub in ('a', 's', 'og'):
    (OUT_DIR / 'img' / sub).mkdir(parents=True, exist_ok=True)

def save_webp(im, path: Path, w: int, q: int):
    if path.exists():
        return
    if im.size[0] > w:
        im = im.resize((w, round(im.size[1] * w / im.size[0])), Image.Resampling.LANCZOS)
    im.save(path, 'WEBP', quality=q, method=5)

def job(t):
    kind, src, key = t
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if kind == 'a':
        save_webp(im, OUT_DIR / 'img/a' / f'{key}-480.webp', 480, 78)
        save_webp(im, OUT_DIR / 'img/a' / f'{key}-1000.webp', 1000, 80)
        save_webp(im, OUT_DIR / 'img/a' / f'{key}-full.webp', 2400, 82)
        og = OUT_DIR / 'img/og' / f'a-{key}.jpg'
        if not og.exists():
            bg = Image.new('RGB', (1200, 630), (31, 27, 22))
            c = ImageOps.contain(im, (1200 - 80, 630 - 80), Image.Resampling.LANCZOS)
            bg.paste(c, ((1200 - c.size[0]) // 2, (630 - c.size[1]) // 2))
            bg.save(og, 'JPEG', quality=76, optimize=True, progressive=True)
    else:
        save_webp(im, OUT_DIR / 'img/s' / f'{key}-700.webp', 700, 76)
        save_webp(im, OUT_DIR / 'img/s' / f'{key}-1400.webp', 1400, 78)
        save_webp(im, OUT_DIR / 'img/s' / f'{key}-full.webp', 2400, 76)
        og = OUT_DIR / 'img/og' / f's-{key}.jpg'
        if not og.exists() and key.endswith('-1'):
            w, h = im.size
            c = im.crop((0, 0, w, min(h, int(w * 630 / 1200))))
            c = c.resize((1200, round(c.size[1] * 1200 / w)), Image.Resampling.LANCZOS)
            bg = Image.new('RGB', (1200, 630), (246, 241, 231))
            bg.paste(c, (0, 0))
            bg.save(og, 'JPEG', quality=76, optimize=True, progressive=True)
    return key

if __name__ == '__main__':
    items = json.loads((DATA_DIR / 'items.json').read_text(encoding='utf-8'))['items']
    art = json.loads((DATA_DIR / 'paintings.json').read_text(encoding='utf-8'))['items']
    jobs = []
    for a in art:
        n = a['id'][1:]
        src = ORIG_DIR / f'{n}.jpg'
        if src.exists():
            jobs.append(('a', str(src), n))
    for i in items:
        im_list = ast.literal_eval(i['images']) if isinstance(i['images'], str) else i['images']
        n = i['id'].replace('rb-smolyan-', '')
        for k, p in enumerate(im_list, 1):
            h = PAGES_DIR / f'{n}-{k}.jpg'
            s = ROOT / p
            if h.exists() and (not s.exists() or Image.open(h).size[0] > Image.open(s).size[0]):
                s = h
            if s.exists():
                jobs.append(('s', str(s), f'{i["id"]}-{k}'))
    with Pool(ARGS.workers) as pool:
        for _ in pool.imap_unordered(job, jobs):
            pass
    print('done', len(jobs))
