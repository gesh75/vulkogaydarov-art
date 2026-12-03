#!/usr/bin/env python3
"""Generate hardened Deep Zoom Image (DZI) WebP tile pyramids from local high-res masters.

Security & protection model (no visible watermark on DZI tiles):
  - Caps long-edge resolution via --max-dim (default 3400px) so 6K+ masters stay offline in raw-masters/.
  - Writes tiles to a deterministic content-hashed directory: img/dzi/<id>-<8char_hash>/<level>/<col>_<row>.webp
  - Does NOT emit a public .dzi XML manifest and removes legacy <id>.dzi / <id>_files/ artifacts.
  - Persists tile metadata (prefix, width, height, tileSize, overlap) in data/paintings.json.
  - Embeds invisible EXIF/XMP copyright metadata in -1000.webp and -full.webp derivatives (not on DZI tiles).

Usage:
  python3 scripts/build_dzi.py --id p9019 --input raw-masters/p9019-master.jpg
  python3 scripts/build_dzi.py --id p9019 --input raw-masters/p9019-master.jpg --max-dim 3400 --update-web
"""
import argparse
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / 'assets-extra' / 'img' / 'dzi'
DEFAULT_MAX_DIM = 3400
COPYRIGHT_TEXT = '© Архив „Вълко Гайдаров“ — vulkogaydarov.art'
COPYRIGHT_EXIF_ASCII = 'Copyright (c) Archive Vulko Gaydarov - vulkogaydarov.art'
ARTIST_EXIF_ASCII = 'Vulko Gaydarov (1937-2009)'


def norm_num(pid: str) -> str:
    pid = pid.strip()
    return pid[1:] if pid.startswith('p') else pid


def cap_image(im: Image.Image, max_dim: int) -> Image.Image:
    """Downscale image proportionally so its long edge does not exceed max_dim."""
    w, h = im.size
    if max(w, h) <= max_dim:
        return im
    if w >= h:
        nw, nh = max_dim, max(1, round(h * max_dim / w))
    else:
        nh, nw = max_dim, max(1, round(w * max_dim / h))
    return im.resize((nw, nh), Image.Resampling.LANCZOS)


def compute_dzi_hash(im: Image.Image, num: str, tile_size: int, overlap: int, quality: int) -> str:
    """Deterministic 8-hex-char content hash for obfuscated DZI tile folder."""
    h = hashlib.sha256()
    h.update(f'{num}:{im.size[0]}x{im.size[1]}:{tile_size}:{overlap}:{quality}:'.encode('utf-8'))
    h.update(im.tobytes())
    return h.hexdigest()[:8]


def build_copyright_metadata() -> tuple[bytes, bytes]:
    """Return (exif_bytes, xmp_bytes) with ASCII EXIF + UTF-8 XMP copyright notice."""
    ex = Image.Exif()
    ex[33432] = COPYRIGHT_EXIF_ASCII
    ex[315] = ARTIST_EXIF_ASCII
    ex_bytes = ex.tobytes()

    esc = html.escape(COPYRIGHT_TEXT, quote=False)
    xmp_bytes = (
        '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/" '
        'xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/">'
        f'<dc:rights><rdf:Alt><rdf:li xml:lang="x-default">{esc}</rdf:li></rdf:Alt></dc:rights>'
        '<dc:creator><rdf:Seq><rdf:li>Вълко Гайдаров (1937–2009)</rdf:li></rdf:Seq></dc:creator>'
        f'<photoshop:Credit>{esc}</photoshop:Credit>'
        '<xmpRights:Marked>True</xmpRights:Marked>'
        '<xmpRights:WebStatement>https://vulkogaydarov.art/</xmpRights:WebStatement>'
        '</rdf:Description>'
        '</rdf:RDF>'
        '</x:xmpmeta>'
        '<?xpacket end="w"?>'
    ).encode('utf-8')
    return ex_bytes, xmp_bytes


def save_webp_with_meta(im: Image.Image, path: Path, quality: int, method: int, ex_bytes: bytes, xmp_bytes: bytes):
    try:
        im.save(path, 'WEBP', quality=quality, method=method, exif=ex_bytes, xmp=xmp_bytes)
    except TypeError:
        im.save(path, 'WEBP', quality=quality, method=method, exif=ex_bytes)


def cleanup_stale_dzi(out_dir: Path, num: str, keep_dir_name: str):
    """Remove legacy <id>.dzi, <id>_files/, and older hashed <id>-* folders."""
    legacy_xml = out_dir / f'{num}.dzi'
    if legacy_xml.exists():
        legacy_xml.unlink()
    legacy_dir = out_dir / f'{num}_files'
    if legacy_dir.exists():
        shutil.rmtree(legacy_dir)
    old_pat = re.compile(rf'^{re.escape(num)}-[0-9a-f]{{8}}$')
    for entry in list(out_dir.iterdir()):
        if entry.name == keep_dir_name:
            continue
        if entry.is_dir() and old_pat.match(entry.name):
            shutil.rmtree(entry)


def generate_dzi_vips(im: Image.Image, tile_dir: Path, tile_size: int, overlap: int, quality: int) -> tuple[int, int] | None:
    """Use libvips CLI if available on the already-capped RGB image without emitting a public .dzi file."""
    vips = shutil.which('vips')
    if not vips:
        return None
    with tempfile.TemporaryDirectory(prefix='dzi-vips-') as tmp_s:
        tmp = Path(tmp_s)
        capped_src = tmp / 'capped.png'
        im.save(capped_src, 'PNG')
        base = tmp / 'py'
        cmd = [
            vips, 'dzsave', str(capped_src), str(base),
            '--tile-size', str(tile_size),
            '--overlap', str(overlap),
            '--suffix', f'.webp[Q={quality}]',
        ]
        subprocess.run(cmd, check=True)
        gen_files = Path(f'{base}_files')
        if tile_dir.exists():
            shutil.rmtree(tile_dir)
        shutil.move(str(gen_files), str(tile_dir))
    tiles = list(tile_dir.rglob('*.webp'))
    max_level = max(int(p.name) for p in tile_dir.iterdir() if p.is_dir() and p.name.isdigit())
    return len(tiles), max_level


def generate_dzi_pillow(im: Image.Image, tile_dir: Path, tile_size: int, overlap: int, quality: int) -> tuple[int, int]:
    """Pure-Pillow Deep Zoom Image pyramid generator (WebP tiles, no .dzi XML, no per-tile EXIF/XMP)."""
    w, h = im.size
    max_level = math.ceil(math.log2(max(w, h)))
    if tile_dir.exists():
        shutil.rmtree(tile_dir)
    tile_dir.mkdir(parents=True, exist_ok=True)

    tile_count = 0
    cur = im
    # Build from max_level down to 0 so each halving reuses the previous level cleanly
    for level in range(max_level, -1, -1):
        scale = 1 / (2 ** (max_level - level))
        lw = max(1, math.ceil(w * scale))
        lh = max(1, math.ceil(h * scale))
        if cur.size != (lw, lh):
            cur = cur.resize((lw, lh), Image.Resampling.LANCZOS)

        ldir = tile_dir / str(level)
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

    return tile_count, max_level


def update_web_derivatives(im: Image.Image, num: str) -> tuple[int, int]:
    """Regenerate -480, -1000, -full (capped 2400px master) & OG JPEG in assets-extra/img with EXIF/XMP copyright."""
    w, h = im.size
    a_dir = ROOT / 'assets-extra' / 'img' / 'a'
    og_dir = ROOT / 'assets-extra' / 'img' / 'og'
    a_dir.mkdir(parents=True, exist_ok=True)
    og_dir.mkdir(parents=True, exist_ok=True)

    ex_bytes, xmp_bytes = build_copyright_metadata()

    full_w = min(w, 2400)
    full_h = round(h * full_w / w)
    full_im = im.resize((full_w, full_h), Image.Resampling.LANCZOS) if full_w != w else im
    save_webp_with_meta(full_im, a_dir / f'{num}-full.webp', quality=90, method=6, ex_bytes=ex_bytes, xmp_bytes=xmp_bytes)

    im_1000 = im.resize((1000, round(h * 1000 / w)), Image.Resampling.LANCZOS)
    save_webp_with_meta(im_1000, a_dir / f'{num}-1000.webp', quality=86, method=6, ex_bytes=ex_bytes, xmp_bytes=xmp_bytes)

    im_480 = im.resize((480, round(h * 480 / w)), Image.Resampling.LANCZOS)
    im_480.save(a_dir / f'{num}-480.webp', 'WEBP', quality=84, method=6)

    og_im = Image.new('RGB', (1200, 630), (31, 27, 22))
    contained = ImageOps.contain(im, (1200 - 80, 630 - 80), Image.Resampling.LANCZOS)
    og_im.paste(contained, ((1200 - contained.width) // 2, (630 - contained.height) // 2))
    og_im.save(og_dir / f'a-{num}.jpg', 'JPEG', quality=76, optimize=True, progressive=True)

    return full_w, full_h


def update_paintings_json(num: str, dz_meta: dict, web_dims: tuple[int, int] | None = None):
    pj = ROOT / 'data' / 'paintings.json'
    data = json.loads(pj.read_text(encoding='utf-8'))
    found = False
    for a in data['items']:
        if a['id'] == f'p{num}':
            if web_dims is not None:
                a['w'], a['h'] = web_dims
            a['deep_zoom'] = dz_meta
            a.pop('has_deep_zoom', None)
            found = True
            break
    if not found:
        raise SystemExit(f'Painting p{num} not found in {pj}')
    pj.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True, help='Painting ID (e.g. p9019 or 9019)')
    ap.add_argument('--input', required=True, help='Path to high-res master image')
    ap.add_argument('--out-dir', default=str(DEFAULT_OUT), help='Output directory for hashed tile folders')
    ap.add_argument('--max-dim', type=int, default=DEFAULT_MAX_DIM, help='Cap long edge of DZI pyramid in pixels (default: 3400)')
    ap.add_argument('--tile-size', type=int, default=256)
    ap.add_argument('--overlap', type=int, default=1)
    ap.add_argument('--quality', type=int, default=82)
    ap.add_argument('--update-web', action='store_true', help='Also regenerate -480/-1000/-full/og with EXIF/XMP copyright')
    args = ap.parse_args()

    if args.max_dim < 256:
        raise SystemExit('--max-dim must be at least 256')

    num = norm_num(args.id)
    inp = Path(args.input)
    if not inp.is_absolute():
        inp = (ROOT / inp).resolve()
    if not inp.exists():
        raise SystemExit(f'Input master not found: {inp}')

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(inp) as raw:
        im = ImageOps.exif_transpose(raw).convert('RGB')
        orig_w, orig_h = im.size
        dzi_im = cap_image(im, args.max_dim)
        w, h = dzi_im.size
        hash8 = compute_dzi_hash(dzi_im, num, args.tile_size, args.overlap, args.quality)
        dir_name = f'{num}-{hash8}'
        tile_dir = out_dir / dir_name

        vips_res = generate_dzi_vips(dzi_im, tile_dir, args.tile_size, args.overlap, args.quality)
        if vips_res is not None:
            tile_count, max_level = vips_res
            engine = 'vips'
        else:
            tile_count, max_level = generate_dzi_pillow(dzi_im, tile_dir, args.tile_size, args.overlap, args.quality)
            engine = 'pillow'

        cleanup_stale_dzi(out_dir, num, dir_name)

        web_dims = None
        if args.update_web:
            web_dims = update_web_derivatives(im, num)
            print(f'Updated web derivatives: {web_dims[0]}x{web_dims[1]} in assets-extra/img/')

    dz_meta = {
        'prefix': f'/img/dzi/{dir_name}',
        'width': w,
        'height': h,
        'tileSize': args.tile_size,
        'overlap': args.overlap,
    }
    update_paintings_json(num, dz_meta, web_dims=web_dims)

    total_bytes = sum(f.stat().st_size for f in tile_dir.rglob('*') if f.is_file())
    capped_note = f' (capped from {orig_w}x{orig_h})' if (w, h) != (orig_w, orig_h) else ''
    print(f'DZI ({engine}) built for p{num}: {w}x{h}{capped_note} -> {max_level+1} levels, {tile_count} tiles, {total_bytes / 1_000_000:.2f} MB ({dz_meta["prefix"]})')


if __name__ == '__main__':
    main()
