#!/usr/bin/env python3
"""Export compact read-only BG/EN catalog JSON for the vulkogaydarov.art MCP Worker.
Reads directly from the site's single source of truth:
  - data/paintings.json
  - data/featured.json
  - en_data.py
Zero personal data, zero withdrawn works, zero donations/shop info.
"""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
import en_data  # noqa: E402

SITE = 'https://vulkogaydarov.art'

# Load canonical paintings (same roman/no-number rule as build.py)
raw = json.load(open(os.path.join(ROOT, 'data', 'paintings.json'), encoding='utf-8'))
art = [a for a in raw['items'] if not a.get('portrait') and not a.get('hidden')]

def roman(n):
    o = ''
    for v, r in ((100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')):
        while n >= v:
            o += r; n -= v
    return o

groups = {}
for a in art:
    if a.get('title_batch') in ('2026-12-18', '2026-12-15'):
        continue
    groups.setdefault(re.sub(r'\s+', ' ', a['title']).strip().lower(), []).append(a)

display_bg = {a['id']: a['title'] for a in art}
for g in groups.values():
    if len(g) > 1:
        techs = [(a.get('technique') or '').strip() for a in g]
        if len(set(techs)) == len(g) and all(techs):
            continue
        elif len(g) <= 5:
            for k, a in enumerate(sorted(g, key=lambda x: x['id'])):
                display_bg[a['id']] = f"{a['title']} ({roman(k + 1)})"
        # Groups > 5: do NOT append (№ XXXX) to displayed titles/descriptions (per Georgi 2026-12-18)

def translate_title(bg_base, bg_disp, pid):
    en_base = en_data.TITLES.get(bg_base, bg_base)
    if bg_disp == bg_base:
        return en_base
    suffix = bg_disp[len(bg_base):]
    suffix_en = suffix.replace('№ ', 'No. ')
    return en_base + suffix_en

def translate_tech(t):
    if not t:
        return ''
    return en_data.TECH.get(t, t)

def translate_note(n):
    if not n:
        return ''
    return en_data.NOTES.get(n, '')

paintings = []
for a in art:
    pid = a['id']
    num = pid[1:]
    t_bg = display_bg[pid]
    t_en = translate_title(a['title'], t_bg, pid)
    tech_bg = (a.get('technique') or '').strip()
    tech_en = translate_tech(tech_bg)
    entry = {
        'id': f'VG-{num}',
        'num': num,
        'title_bg': t_bg,
        'title_en': t_en,
        'year': a.get('year'),
        'technique_bg': tech_bg,
        'technique_en': tech_en,
        'size': (a.get('size') or '').strip(),
        'collection': (a.get('collection') or '').strip(),
        'note_bg': (a.get('note') or '').strip(),
        'note_en': translate_note((a.get('note') or '').strip()),
        'alt_titles': a.get('alt_titles') or [],
        'has_deep_zoom': bool(a.get('deep_zoom') or a.get('has_deep_zoom')),
        'image_url': f'{SITE}/img/a/{num}-1000.webp',
        'thumb_url': f'{SITE}/img/a/{num}-480.webp',
        'url_bg': f'{SITE}/kartini/{num}/',
        'url_en': f'{SITE}/en/paintings/{num}/',
    }
    paintings.append(entry)

# Load featured.json
feat_raw = json.load(open(os.path.join(ROOT, 'data', 'featured.json'), encoding='utf-8'))
featured = []
for w in feat_raw.get('works', []):
    num = w['work_id'][1:]
    featured.append({
        'id': f'VG-{num}',
        'num': num,
        'title_bg': w['display_title']['bg'],
        'title_en': w['display_title']['en'],
        'image_url': SITE + w['hero_img'],
        'url_bg': f'{SITE}/kartini/{num}/',
        'url_en': f'{SITE}/en/paintings/{num}/',
    })

out_path = os.path.join(ROOT, 'mcp', 'src', 'catalog.generated.json')
os.makedirs(os.path.dirname(out_path), exist_ok=True)
payload = {
    'generated_from': 'data/paintings.json + data/featured.json + en_data.py',
    'total_paintings': len(paintings),
    'featured': featured,
    'paintings': paintings,
}
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))

size_kb = os.path.getsize(out_path) / 1024
print(f'Exported {len(paintings)} paintings + {len(featured)} featured works -> {out_path} ({size_kb:.1f} KB)')
