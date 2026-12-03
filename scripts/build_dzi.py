#!/usr/bin/env python3
"""Generate Deep Zoom Image (DZI) WebP tile pyramids from high-res master images.

Usage:
    python3 scripts/build_dzi.py --id p9019 --input raw-masters/p9019-master.jpg
    python3 scripts/build_dzi.py --id p9019 --input raw-masters/p9019-master.jpg --update-web
"""
import argparse
import json
import math
import os
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / 'assets-extra' / 'img' / 'dzi'


def norm_num(pid: str) -> str:
    pid = pid.strip()
    return pid[1:] if pid.startswith('p') else pid


def generate_dzi_vips(input_path: Path, dzi_base: Path, tile_size: int, overlap: int, quality: int) -> bool:
    """Use libvips CLI if available; returns True on success."""
    vips = shutil.which('vips')
    if not vips:
        return False
    cmd = [
        vips, 'dzsave', str(input_path), str(dzi_base),
        '--tile-size', str(tile_size),
        '--overlap', str(overlap),
        '--suffix', f'.webp[Q={quality}]',
    ]
    subprocess.run(cmd, check=True)
    return True


def generate_dzi_pillow(im: Image.Image, dzi_base: Path, tile_size: int, overlap: int, quality: int) -> tuple[int, int]:
    """Pure-Pillow Deep Zoom Image pyramid generator (WebP tiles). Returns (tile_count, max_level)."""
    w, h = im.size
    max_level = math.ceil(math.log2(max(w, h)))
    files_dir = Path(f'{dzi_base}_files')
    if files_dir.exists():
        shutil.rmtree(files_dir)
    files_dir.mkdir(parents=True, exist_ok=True)

    tile_count = 0
    cur = im
    # Build from max_level down to 0 so each halving reuses the previous level cleanly
    for level in range(max_level, -1, -1):
        scale = 1 / (2 ** (max_level - level))
        lw = max(1, math.ceil(w * scale))
        lh = max(1, math.ceil(h * scale))
        if cur.size != (lw, lh):
            cur = cur.resize((lw, lh), Image.Resampling.LANCZOS)

        ldir = files_dir / str(level)
        ldir.mkdir(parents=True, exist_ok=True)
        cols = math.ceil(lw / tile_size)
        rows = math.ceil(lh / tile_size)
        for col in range(cols):
            x0 = col * tile_size - (overlap if col > 0 else 0)
            x1 = min(lw, (col + 1) * tile_size + overlap)
            for row in range(rows):
                y0 = row * tile_size - (overlap if row > 0 else 0)
                y1 = min(lh, (row + 1) * tile_size + overlap)
                tile = cur.crop((x0, y0, x1, y1))
                tile.save(ldir / f'{col}_{row}.webp', 'WEBP', quality=quality, method=5)
                tile_count += 1

    dzi_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<Image xmlns="http://schemas.microsoft.com/deepzoom/2008" Format="webp" Overlap="{overlap}" TileSize="{tile_size}">\n'
        f'  <Size Width="{w}" Height="{h}"/>\n'
        '</Image>\n'
    )
    Path(f'{dzi_base}.dzi').write_text(dzi_xml, encoding='utf-8')
    return tile_count, max_level


def update_web_derivatives(im: Image.Image, num: str):
    """Regenerate standard -480, -1000, -full (capped 2400px master) & OG JPEG in assets-extra/img."""
    w, h = im.size
    a_dir = ROOT / 'assets-extra' / 'img' / 'a'
    og_dir = ROOT / 'assets-extra' / 'img' / 'og'
    a_dir.mkdir(parents=True, exist_ok=True)
    og_dir.mkdir(parents=True, exist_ok=True)

    full_w = min(w, 2400)
    full_h = round(h * full_w / w)
    full_im = im.resize((full_w, full_h), Image.Resampling.LANCZOS) if full_w != w else im
    full_im.save(a_dir / f'{num}-full.webp', 'WEBP', quality=90, method=6)

    for tw, q in ((1000, 86), (480, 84)):
        th = round(h * tw / w)
        im.resize((tw, th), Image.Resampling.LANCZOS).save(a_dir / f'{num}-{tw}.webp', 'WEBP', quality=q, method=6)

    og_im = Image.new('RGB', (1200, 630), (31, 27, 22))
    contained = ImageOps.contain(im, (1200 - 80, 630 - 80), Image.Resampling.LANCZOS)
    og_im.paste(contained, ((1200 - contained.width) // 2, (630 - contained.height) // 2))
    og_im.save(og_dir / f'a-{num}.jpg', 'JPEG', quality=76, optimize=True, progressive=True)

    pj = ROOT / 'data' / 'paintings.json'
    data = json.loads(pj.read_text(encoding='utf-8'))
    for a in data['items']:
        if a['id'] == f'p{num}':
            a['w'], a['h'] = full_w, full_h
            a['has_deep_zoom'] = True
            break
    pj.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return full_w, full_h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True, help='Painting ID (e.g. p9019 or 9019)')
    ap.add_argument('--input', required=True, help='Path to high-res master image')
    ap.add_argument('--out-dir', default=str(DEFAULT_OUT), help='Output directory for .dzi and _files')
    ap.add_argument('--tile-size', type=int, default=256)
    ap.add_argument('--overlap', type=int, default=1)
    ap.add_argument('--quality', type=int, default=82)
    ap.add_argument('--update-web', action='store_true', help='Also regenerate -480/-1000/-full/og and update paintings.json')
    args = ap.parse_args()

    num = norm_num(args.id)
    inp = Path(args.input)
    if not inp.is_absolute():
        inp = (ROOT / inp).resolve()
    if not inp.exists():
        raise SystemExit(f'Input master not found: {inp}')

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dzi_base = out_dir / num

    with Image.open(inp) as raw:
        im = ImageOps.exif_transpose(raw).convert('RGB')
        w, h = im.size
        if generate_dzi_vips(inp, dzi_base, args.tile_size, args.overlap, args.quality):
            files_dir = Path(f'{dzi_base}_files')
            tiles = list(files_dir.rglob('*.webp'))
            tile_count = len(tiles)
            max_level = max(int(p.name) for p in files_dir.iterdir() if p.is_dir())
            engine = 'vips'
        else:
            tile_count, max_level = generate_dzi_pillow(im, dzi_base, args.tile_size, args.overlap, args.quality)
            engine = 'pillow'

        if args.update_web:
            fw, fh = update_web_derivatives(im, num)
            print(f'Updated web derivatives: {fw}x{fh} in assets-extra/img/')

    files_dir = Path(f'{dzi_base}_files')
    total_bytes = sum(f.stat().st_size for f in files_dir.rglob('*') if f.is_file())
    print(f'DZI ({engine}) built for p{num}: {w}x{h} -> {max_level+1} levels, {tile_count} tiles, {total_bytes / 1_000_000:.2f} MB ({dzi_base}.dzi)')


if __name__ == '__main__':
    main()
