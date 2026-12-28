#!/usr/bin/env python3
"""Generate 1600 px watermarked Viewing Room WebP assets (Variant A + ASCII EXIF).

Reads data/viewing-room.json, skips works that already have assets-extra/img/hero/<num>-hero.webp,
and for each remaining work whose repo master is >= 1600 px on the long edge writes
assets-extra/img/vr/<num>-vr.webp (WebP quality=75, method=6).
"""
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def find_wm_font():
    candidates = [
        ROOT / "src/fonts/watermark.ttf",
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    return next((str(p) for p in candidates if p.exists()), "")


def watermark(im, font_path):
    base = im.convert("RGBA")
    w, h = base.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    fs = max(14, int(round(w * 0.022)))
    if font_path:
        fnt = ImageFont.truetype(font_path, fs)
    else:
        try:
            fnt = ImageFont.load_default(size=fs)
        except TypeError:
            fnt = ImageFont.load_default()
    wm = "© vulkogaydarov.art"
    bx = dr.textbbox((0, 0), wm, font=fnt)
    tw, th = bx[2] - bx[0], bx[3] - bx[1]
    tx = max(12, w - tw - max(18, int(w * 0.07))) - bx[0]
    ty = max(12, h - th - max(18, int(h * 0.09))) - bx[1]
    dr.text((tx + 1, ty + 1), wm, font=fnt, fill=(0, 0, 0, 58))
    dr.text((tx, ty), wm, font=fnt, fill=(255, 250, 240, 66))
    return Image.alpha_composite(base, ov).convert("RGB")


def exif_bytes():
    ex = Image.Exif()
    ex[33432] = "Copyright (c) Archive Vulko Gaydarov - vulkogaydarov.art"
    ex[315] = "Vulko Gaydarov (1937-2009)"
    return ex.tobytes()


def main():
    vr_path = ROOT / "data/viewing-room.json"
    vr = json.loads(vr_path.read_text(encoding="utf-8"))
    out_dir = ROOT / "assets-extra/img/vr"
    out_dir.mkdir(parents=True, exist_ok=True)
    hero_dir = ROOT / "assets-extra/img/hero"
    font_path = find_wm_font()
    ex = exif_bytes()

    work_ids = []
    for ch in vr.get("chapters", []):
        if ch.get("works"):
            for w in ch["works"]:
                wid = w["id"] if isinstance(w, dict) else str(w)
                if wid not in work_ids:
                    work_ids.append(wid)
        else:
            for wid in ch.get("work_ids", []):
                if wid not in work_ids:
                    work_ids.append(wid)

    generated = []
    skipped_hero = []
    skipped_small = []
    missing = []

    for wid in work_ids:
        num = wid[1:] if wid.startswith("p") else wid
        if (hero_dir / f"{num}-hero.webp").exists():
            skipped_hero.append(wid)
            continue
        master = None
        for cand in (f"assets-extra/img/a/{num}-full.webp", f"assets-base/img/a/{num}-full.webp"):
            p = ROOT / cand
            if p.exists():
                master = p
                break
        if not master:
            missing.append(wid)
            continue
        with Image.open(master) as im:
            im.load()
            mw, mh = im.size
            if max(mw, mh) < 1600:
                skipped_small.append((wid, mw, mh))
                continue
            vr_im = im.copy()
            vr_im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            dst = out_dir / f"{num}-vr.webp"
            watermark(vr_im, font_path).save(dst, format="WEBP", quality=75, method=6, exif=ex)
            generated.append((wid, vr_im.size[0], vr_im.size[1], os.path.getsize(dst)))
            print(f"vr {dst.relative_to(ROOT)} {vr_im.size[0]}x{vr_im.size[1]} {os.path.getsize(dst)//1024}KB (from {mw}x{mh})")

    print(f"\nSummary: generated={len(generated)}, skipped_hero={len(skipped_hero)}, skipped_small={len(skipped_small)}, missing={len(missing)}")
    if skipped_small:
        print("Small masters kept on *-full.webp:", skipped_small)
    if missing:
        raise SystemExit(f"Missing masters: {missing}")


if __name__ == "__main__":
    main()
