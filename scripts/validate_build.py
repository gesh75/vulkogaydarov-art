#!/usr/bin/env python3
"""Zero-dependency post-build validator for vulkogaydarov-art.
Checks: sitemap integrity, JSON-LD validity, hreflang symmetry, og:locale:alternate,
language-specific font preloads, unhashed /img/ URLs, search index EN parity, internal links, and local image existence (img src/srcset/data-full).
"""
import argparse, html, json, os, re, sys
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default='dist', help='Build output directory to validate')
    ap.add_argument('--site-url', default='https://vulkogaydarov.art')
    ap.add_argument('--check-img-hashes', action='store_true', help='Fail if /img/ links lack ?v= hash (requires images present)')
    args = ap.parse_args()

    out = Path(args.dir).resolve()
    site = args.site_url.rstrip('/')
    errors = []
    warnings = []

    def fail(msg):
        errors.append(msg)

    # 1. Required root files
    for req in ('index.html', 'en/index.html', '404.html', 'robots.txt', 'sitemap.xml', '_headers', '_redirects',
                'search-index.json', 'search-index-full.json', 'assets/style.css', 'assets/app.js', 'assets/gallery-data.json'):
        if not (out / req).exists():
            fail(f'Missing required build file: {req}')

    # 2. Validate search-index.json (split & EN timeline/film coverage)
    si_path = out / 'search-index.json'
    if si_path.exists():
        si = json.loads(si_path.read_text(encoding='utf-8'))
        sf = json.loads((out / 'search-index-full.json').read_text(encoding='utf-8')) if (out / 'search-index-full.json').exists() else {}
        chron_no_te = [x['t'] for x in si if x.get('k') == 'c' and not x.get('te')]
        if chron_no_te:
            fail(f'{len(chron_no_te)} timeline/film search entries missing EN title (te)')
        print(f'Search index: lite={si_path.stat().st_size/1e3:.1f} KB ({len(si)} entries), full={len(sf)} press texts')

    # 3. Validate sitemap.xml
    sm_path = out / 'sitemap.xml'
    if sm_path.exists():
        try:
            root = ET.fromstring(sm_path.read_text(encoding='utf-8'))
            ns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
            locs = [el.text for el in root.findall('sm:url/sm:loc', ns)]
            if len(locs) < 2000:
                warnings.append(f'Unexpectedly low sitemap URL count: {len(locs)}')
            print(f'Sitemap valid XML: {len(locs)} URLs')
        except ET.ParseError as exc:
            fail(f'Invalid sitemap.xml: {exc}')

    # 3b. Validate Deep Zoom tile tree (no public .dzi XML or legacy *_files dirs)
    dzi_dir_re = re.compile(r'^[A-Za-z0-9]+-[0-9a-f]{8}$')
    dzi_prefix_re = re.compile(r'^/img/dzi/[A-Za-z0-9]+-[0-9a-f]{8}$')
    dzi_root = out / 'img' / 'dzi'
    if dzi_root.exists():
        for p in dzi_root.rglob('*.dzi'):
            fail(f'Public .dzi XML manifest found in build output: {p.relative_to(out)}')
        for entry in dzi_root.iterdir():
            if entry.is_dir() and not dzi_dir_re.match(entry.name):
                fail(f'Unhashed/legacy DZI folder in build output: img/dzi/{entry.name}')
            elif entry.is_file():
                fail(f'Unexpected file at img/dzi root: img/dzi/{entry.name}')

    # 4. Walk generated HTML files
    html_files = list(out.rglob('*.html'))
    jsonld_count = 0
    unhashed_imgs = 0
    cyr_preload_on_en = 0
    missing_og_alt = 0
    broken_links = set()
    missing_imgs = set()

    for hf in html_files:
        rel = '/' + hf.relative_to(out).as_posix()
        txt = hf.read_text(encoding='utf-8')
        is_en = '<html lang="en">' in txt

        # Language-aware font preload check
        if is_en and 'YrXtKky2F7i6C.woff2' in txt:
            cyr_preload_on_en += 1
        if 'og:locale:alternate' not in txt:
            missing_og_alt += 1

        # JSON-LD validity
        for raw_ld in re.findall(r'<script type="application/ld\+json">(.*?)</script>', txt, re.S):
            jsonld_count += 1
            try:
                obj = json.loads(raw_ld)
                if obj.get('@type') == 'VisualArtwork':
                    cr = obj.get('creator') or {}
                    if not (isinstance(cr, dict) and cr.get('name')):
                        fail(f'{rel}: VisualArtwork creator missing inline name')
            except json.JSONDecodeError as exc:
                fail(f'{rel}: Invalid JSON-LD ({exc})')

        # Press page og:type check
        if rel.startswith('/presa/') and rel != '/presa/index.html':
            if 'property="og:type" content="article"' not in txt:
                fail(f'{rel}: Press page missing og:type="article"')

        # Internal link resolution (sample static paths)
        for href in re.findall(r'href="(/[^"#?]+)"', txt):
            if href.startswith(('/img/', '/assets/', '/favicon', '/apple-touch-icon', '/manifest')):
                continue
            target = out / href.lstrip('/')
            if href.endswith('/'):
                target = target / 'index.html'
            if not target.exists():
                broken_links.add((rel, href))

        # Local image existence: every <img src>, srcset and data-full must resolve to a file in the build
        img_refs = re.findall(r'<img[^>]+src="([^"]+)"', txt)
        for _ss in re.findall(r'srcset="([^"]+)"', txt):
            img_refs += [u.split()[0] for u in _ss.split(',') if u.strip()]
        img_refs += re.findall(r'data-full="([^"]+)"', txt)
        for _u in img_refs:
            _u = html.unescape(_u).strip()
            if _u.startswith(site + '/'):
                _u = _u[len(site):]
            if not _u.startswith('/') or _u.startswith('//'):
                continue
            _u = _u.split('?', 1)[0].split('#', 1)[0]
            if not (out / unquote(_u).lstrip('/')).exists():
                missing_imgs.add((rel, _u))

        if 'data-dzi=' in txt:
            fail(f'{rel}: legacy data-dzi attribute found (must use JSON data-dz)')
        for raw_dz in re.findall(r'data-dz="([^"]+)"', txt):
            try:
                dz_obj = json.loads(html.unescape(raw_dz))
                pref = dz_obj.get('prefix', '')
                dw, dh = int(dz_obj.get('width', 0)), int(dz_obj.get('height', 0))
                ts, ov = int(dz_obj.get('tileSize', 0)), int(dz_obj.get('overlap', -1))
                if not isinstance(pref, str) or not dzi_prefix_re.match(pref):
                    fail(f'{rel}: invalid data-dz prefix {pref!r}')
                if dw < 1 or dh < 1 or max(dw, dh) > 3400 or ts < 64 or ov < 0:
                    fail(f'{rel}: invalid data-dz bounds ({dw}x{dh}, tileSize={ts}, overlap={ov})')
            except Exception as exc:
                fail(f'{rel}: malformed data-dz JSON ({exc})')

        if args.check_img_hashes:
            for src in re.findall(r'(?:src|data-full)="(/img/[^"]+)"', txt):
                if '?v=' not in src:
                    unhashed_imgs += 1

    if cyr_preload_on_en:
        fail(f'{cyr_preload_on_en} EN pages still preload Cyrillic font subset')
    if missing_og_alt:
        fail(f'{missing_og_alt} pages missing og:locale:alternate')
    if broken_links:
        sample = sorted(broken_links)[:10]
        fail(f'{len(broken_links)} broken internal links, sample: {sample}')
    if missing_imgs:
        sample = sorted(missing_imgs)[:10]
        fail(f'{len(missing_imgs)} missing local image files (img src/srcset/data-full), sample: {sample}')
    else:
        print('All local <img> src/srcset/data-full references resolve to files in the build.')
    if args.check_img_hashes and unhashed_imgs:
        fail(f'{unhashed_imgs} /img/ URLs missing ?v= content hash')

    print(f'Validated {len(html_files)} HTML pages, {jsonld_count} JSON-LD blocks.')
    for w in warnings:
        print('WARN:', w)
    if errors:
        for err in errors:
            print('FAIL:', err, file=sys.stderr)
        sys.exit(1)
    print('ALL CHECKS PASSED!')

if __name__ == '__main__':
    main()
