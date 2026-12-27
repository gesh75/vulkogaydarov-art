#!/usr/bin/env python3
"""Generate homepage featured-work derivatives (hero + og detail) and, optionally, music.

Rotation (e.g. January 2027 anniversary portrait) -- 3 steps:
  1. Edit data/featured.json works[] (order = homepage rotation order): work_id,
     display_title {bg,en}, focus_x_pct/focus_y_pct (og crop focal point, % of painting).
  2. Run:  python3 scripts/make_hero_assets.py [--width 2000] [--focus-x N --focus-y N]
     (add --audio only when the music file must be (re)created).
  3. Mirror the same focus percentages + scale stops in src/style.css @keyframes featkb,
     then launch-build + validate (runbook Step 4) before commit/deploy.

Outputs (committed to git, copied to dist by build.py):
  assets-extra/img/hero/<num>-hero.webp   public derivative, Variant A watermark, ASCII EXIF
  assets-extra/img/og/hero-<num>.jpg      1200x630 detail crop for og:image
  src/audio/gymnopedie-no1.mp3            only with --audio (96k stereo, trailing silence trimmed)

Music source: Erik Satie, Gymnopédie No. 1 (1888, public domain composition);
recording by Michael Laucke via Wikimedia Commons (public domain dedication).
Hero resolution: default 2000px wide from the >=2400px master (better detail zoom
at 2.4x than the 1200px web cap); still lazy-loaded below the fold.
"""
import argparse, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAC_URL = ('https://upload.wikimedia.org/wikipedia/commons/a/a6/'
            'Satie_Gymnopedie_No_1_performed_by_Michael_Laucke.flac')
FLAC_TMP = os.path.join('/tmp', 'gymnopedie1-laucke.flac')
AUDIO_REL = 'src/audio/gymnopedie-no1.mp3'


def watermark(im):
    """Variant A watermark, identical recipe to build.py _protect_web_art."""
    candidates = [ROOT + '/src/fonts/watermark.ttf',
                  '/System/Library/Fonts/Supplemental/Arial.ttf',
                  '/Library/Fonts/Arial.ttf',
                  '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
    font_path = next((p for p in candidates if os.path.exists(p)), '')
    base = im.convert('RGBA')
    w, h = base.size
    ov = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    fs = max(14, int(round(w * 0.022)))
    if font_path:
        fnt = ImageFont.truetype(font_path, fs)
    else:
        try:
            fnt = ImageFont.load_default(size=fs)
        except TypeError:
            fnt = ImageFont.load_default()
    wm = '© vulkogaydarov.art'
    bx = dr.textbbox((0, 0), wm, font=fnt)
    tw, th = bx[2] - bx[0], bx[3] - bx[1]
    tx = max(12, w - tw - max(18, int(w * 0.07))) - bx[0]
    ty = max(12, h - th - max(18, int(h * 0.09))) - bx[1]
    dr.text((tx + 1, ty + 1), wm, font=fnt, fill=(0, 0, 0, 58))
    dr.text((tx, ty), wm, font=fnt, fill=(255, 250, 240, 66))
    return Image.alpha_composite(base, ov).convert('RGB')


def exif_bytes():
    ex = Image.Exif()  # ASCII only in EXIF fields (see AGENT_LEARNINGS 2026-11-29)
    ex[33432] = 'Copyright (c) Archive Vulko Gaydarov - vulkogaydarov.art'
    ex[315] = 'Vulko Gaydarov (1937-2009)'
    return ex.tobytes()


def make_audio():
    dst = os.path.join(ROOT, AUDIO_REL)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(FLAC_TMP):
        subprocess.run(['curl', '-sL', '-o', FLAC_TMP, FLAC_URL], check=True)
    # 96k stereo mp3 from the FLAC source (transparent for solo piano); trim long
    # head/tail silence (>0.2s kept) so the loop has no dead air. Internal pauses untouched.
    af = ('areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.2,'
          'areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.2')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', FLAC_TMP, '-af', af,
                    '-codec:a', 'libmp3lame', '-b:a', '96k', '-id3v2_version', '3',
                    '-metadata', 'title=Gymnopedie No. 1',
                    '-metadata', 'artist=Erik Satie (1866-1925), perf. Michael Laucke (public domain)',
                    dst], check=True)
    print(f'audio {AUDIO_REL} {os.path.getsize(dst)} bytes (96k, from FLAC source)')
    return dst


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--work-id', help='e.g. p9019 (default: data/featured.json work_id)')
    ap.add_argument('--width', type=int, default=1600, help='hero derivative width px (default 1600)')
    ap.add_argument('--quality', type=int, default=72, help='hero WebP quality (default 72)')
    ap.add_argument('--focus-x', type=int, help='zoom focus x %% (default: featured.json)')
    ap.add_argument('--focus-y', type=int, help='zoom focus y %% (default: featured.json)')
    ap.add_argument('--skip-og', action='store_true')
    ap.add_argument('--audio', action='store_true', help='also (re)create the music mp3')
    ap.add_argument('--no-config-update', action='store_true')
    a = ap.parse_args()

    cfg_path = os.path.join(ROOT, 'data/featured.json')
    cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else {}
    works = cfg.get('works') or ([cfg] if cfg.get('work_id') else [])
    work = a.work_id or (works[0].get('work_id', '') if works else '')
    entry = next((w for w in works if w.get('work_id') == work), None)
    if entry is None:
        entry = {'work_id': work}; works.append(entry)
    if not work:
        sys.exit('ERROR: no work_id given and none in data/featured.json')
    num = work[1:] if work.startswith('p') else work
    fx = a.focus_x if a.focus_x is not None else int(entry.get('focus_x_pct', cfg.get('focus_x_pct', 50)))
    fy = a.focus_y if a.focus_y is not None else int(entry.get('focus_y_pct', cfg.get('focus_y_pct', 50)))

    master = None
    for cand in (f'assets-extra/img/a/{num}-full.webp', f'assets-base/img/a/{num}-full.webp'):
        if os.path.exists(os.path.join(ROOT, cand)):
            master = os.path.join(ROOT, cand)
            break
    if not master:
        sys.exit(f'ERROR: master not found for {work} (looked in assets-extra/img/a and assets-base/img/a)')

    im = Image.open(master); im.load()
    print(f'master {os.path.relpath(master, ROOT)} {im.size}')

    hero = im.copy(); hero.thumbnail((a.width, a.width), Image.Resampling.LANCZOS)
    hero_rel = f'assets-extra/img/hero/{num}-hero.webp'
    os.makedirs(os.path.dirname(os.path.join(ROOT, hero_rel)), exist_ok=True)
    watermark(hero).save(os.path.join(ROOT, hero_rel), format='WEBP', quality=a.quality, method=6, exif=exif_bytes())
    print(f'hero {hero_rel} {hero.size} {os.path.getsize(os.path.join(ROOT, hero_rel))} bytes')

    og_rel = f'assets-extra/img/og/hero-{num}.jpg'
    if not a.skip_og:
        W, H = im.size
        ch = int(W * 630 / 1200)
        y0 = max(0, min(H - ch, int(fy / 100 * H - ch / 2)))
        og = im.crop((0, y0, W, y0 + ch)).resize((1200, 630), Image.Resampling.LANCZOS)
        og.save(os.path.join(ROOT, og_rel), format='JPEG', quality=85, exif=exif_bytes())
        print(f'og {og_rel} 1200x630 crop y0={y0} {os.path.getsize(os.path.join(ROOT, og_rel))} bytes')

    if a.audio:
        make_audio()

    if not a.no_config_update:
        entry.update({'work_id': work, 'focus_x_pct': fx, 'focus_y_pct': fy,
                    'hero_img': f'/img/hero/{num}-hero.webp',
                    'hero_width': hero.size[0], 'hero_height': hero.size[1],
                    'og_img': f'/img/og/hero-{num}.jpg'})
        cfg['works'] = works
        cfg.setdefault('og_img', works[0].get('og_img', ''))
        json.dump(cfg, open(cfg_path, 'w'), ensure_ascii=False, indent=2)
        print(f'updated data/featured.json (work {work}, focus {fx}%/{fy}%, hero {hero.size[0]}x{hero.size[1]})')
    print('DONE — next: mirror focus in @keyframes featkb (src/style.css), launch-build + validate.')


if __name__ == '__main__':
    main()
