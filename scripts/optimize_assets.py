#!/usr/bin/env python3
"""Optimize repository image assets in-place (supports --dry-run):
1. Remove orphan painting IDs (removed/redirected works not in data/paintings.json)
2. Remove duplicate files in assets-base/img shadowed by assets-extra/img
3. Re-encode OG JPEGs as progressive optimized JPEG (quality=76, saves ~130-150 MB)
4. Re-compress oversized press scan full WebPs (>1.5 MB) to max 2400px / quality=76
"""
import argparse, json, os, re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE_IMG = ROOT / 'assets-base' / 'img'
EXTRA_IMG = ROOT / 'assets-extra' / 'img'

def fmt_mb(b: int) -> str:
    return f'{b / 1_000_000:.2f} MB'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true', help='Report savings without modifying files')
    ap.add_argument('--og-quality', type=int, default=76)
    ap.add_argument('--scan-max-bytes', type=int, default=1_500_000)
    ap.add_argument('--scan-max-dim', type=int, default=2400)
    ap.add_argument('--scan-quality', type=int, default=76)
    ap.add_argument('--thumb-max-bytes', type=int, default=150_000)
    args = ap.parse_args()

    paintings = json.loads((ROOT / 'data/paintings.json').read_text(encoding='utf-8'))['items']
    valid_pids = {a['id'][1:] for a in paintings}

    saved = 0
    # 1. Prune orphan painting IDs from assets-base/img and assets-extra/img
    orphan_files = []
    for root in (BASE_IMG, EXTRA_IMG):
        if not root.exists():
            continue
        for sub, pat in (('a', r'^([^/-]+)-'), ('og', r'^a-(\d+)\.jpg$')):
            d = root / sub
            if not d.exists():
                continue
            for p in sorted(d.iterdir()):
                m = re.match(pat, p.name)
                if m and m.group(1) not in valid_pids:
                    orphan_files.append(p)
    orphan_bytes = sum(p.stat().st_size for p in orphan_files)
    print(f'[1] Orphan painting/OG files: {len(orphan_files)} ({fmt_mb(orphan_bytes)})')
    if not args.dry_run:
        for p in orphan_files:
            p.unlink()
    saved += orphan_bytes

    # 2. Remove shadowed duplicates in assets-base/img
    dups = []
    if BASE_IMG.exists() and EXTRA_IMG.exists():
        for p in EXTRA_IMG.rglob('*'):
            if p.is_file():
                rel = p.relative_to(EXTRA_IMG)
                bp = BASE_IMG / rel
                if bp.exists():
                    dups.append(bp)
    dup_bytes = sum(p.stat().st_size for p in dups)
    print(f'[2] Duplicate files in assets-base shadowed by assets-extra: {len(dups)} ({fmt_mb(dup_bytes)})')
    if not args.dry_run:
        for p in dups:
            p.unlink()
    saved += dup_bytes

    # 3. Progressive optimize OG JPEGs
    og_saved = 0
    og_count = 0
    for root in (BASE_IMG, EXTRA_IMG):
        og_dir = root / 'og'
        if not og_dir.exists():
            continue
        for p in sorted(og_dir.glob('*.jpg')):
            old_sz = p.stat().st_size
            if args.dry_run:
                og_count += 1
                continue
            tmp = p.with_suffix('.jpg.tmp')
            with Image.open(p) as im:
                im.convert('RGB').save(tmp, 'JPEG', quality=args.og_quality, optimize=True, progressive=True)
            new_sz = tmp.stat().st_size
            if new_sz < old_sz:
                os.replace(tmp, p)
                og_saved += (old_sz - new_sz)
                og_count += 1
            else:
                tmp.unlink()
    print(f'[3] OG JPEGs optimized: {og_count} files (saved {fmt_mb(og_saved)})')
    saved += og_saved

    # 4. Re-compress oversized press scan WebPs
    scan_saved = 0
    scan_count = 0
    s_dir = BASE_IMG / 's'
    if s_dir.exists():
        for p in sorted(s_dir.glob('*-full.webp')):
            old_sz = p.stat().st_size
            if old_sz <= args.scan_max_bytes:
                continue
            scan_count += 1
            if args.dry_run:
                print(f'    would optimize {p.name} ({fmt_mb(old_sz)})')
                continue
            tmp = p.with_suffix('.webp.tmp')
            with Image.open(p) as im:
                im = im.convert('RGB')
                if max(im.size) > args.scan_max_dim:
                    im.thumbnail((args.scan_max_dim, args.scan_max_dim), Image.Resampling.LANCZOS)
                im.save(tmp, 'WEBP', quality=args.scan_quality, method=5)
            new_sz = tmp.stat().st_size
            if new_sz < old_sz:
                os.replace(tmp, p)
                scan_saved += (old_sz - new_sz)
            else:
                tmp.unlink()
    print(f'[4] Oversized press scan WebPs (> {fmt_mb(args.scan_max_bytes)}): {scan_count} files (saved {fmt_mb(scan_saved)})')
    saved += scan_saved

    # 5. Re-compress oversized press -700.webp thumbnails (> 150 KB)
    thumb_saved = 0
    thumb_count = 0
    if s_dir.exists():
        for p in sorted(s_dir.glob('*-700.webp')):
            old_sz = p.stat().st_size
            if old_sz <= args.thumb_max_bytes:
                continue
            thumb_count += 1
            if args.dry_run:
                print(f'    would compress thumb {p.name} ({old_sz / 1024:.1f} KB)')
                continue
            with Image.open(p) as im:
                rgb = im.convert('RGB')
                best_bytes = old_sz
                tmp = p.with_suffix('.webp.tmp')
                for q in (72, 64, 56, 48, 40, 32, 24):
                    rgb.save(tmp, 'WEBP', quality=q, method=6)
                    new_sz = tmp.stat().st_size
                    if new_sz < best_bytes:
                        best_bytes = new_sz
                    if new_sz <= args.thumb_max_bytes:
                        break
                if best_bytes > args.thumb_max_bytes:
                    for scale_w in (560, 480, 380):
                        if rgb.width > scale_w:
                            sh = round(rgb.height * scale_w / rgb.width)
                            resized = rgb.resize((scale_w, sh), Image.Resampling.LANCZOS)
                            for q in (60, 48, 36, 24):
                                resized.save(tmp, 'WEBP', quality=q, method=6)
                                new_sz = tmp.stat().st_size
                                if new_sz < best_bytes:
                                    best_bytes = new_sz
                                if new_sz <= args.thumb_max_bytes:
                                    break
                        if best_bytes <= args.thumb_max_bytes:
                            break
                if best_bytes < old_sz:
                    os.replace(tmp, p)
                    thumb_saved += (old_sz - best_bytes)
                elif tmp.exists():
                    tmp.unlink()
    print(f'[5] Oversized press -700.webp thumbnails (> {args.thumb_max_bytes // 1000} KB): {thumb_count} files (saved {fmt_mb(thumb_saved)})')
    saved += thumb_saved
    print(f'Total {"estimated " if args.dry_run else ""}savings: {fmt_mb(saved)}')

if __name__ == '__main__':
    main()
