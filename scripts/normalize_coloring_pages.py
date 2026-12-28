#!/usr/bin/env python3
"""Normalize colouring-page line art in assets-extra/img/atelie/.

Does NOT touch original colour paintings or run make_coloring_pages.py.
For each of the 12 IDs in data/kids-studio.json:
  1. Accepts <num>-line.{png,jpg,jpeg,PNG,JPG,JPEG} (picks newest if duplicates).
  2. Cleans JPEG artifacts / grey noise: Y >= 228 -> #FFFFFF, Y <= 115 -> #181A1C,
     smooth anti-aliased ramp in (115..228).
  3. Resizes proportionally to ~1600 px on the long edge (inside 12 px white
     margin) and draws a crisp closed 3 px #181A1C frame border.
  4. Writes RGB PNG to assets-extra/img/atelie/<num>-line.png and deletes any
     temporary .jpg/.jpeg duplicate for that ID.
  5. Reports connected-components segmentation stats (closed white regions
     >= 120 px and largest region share) after a 2 px morphological closing on
     a hidden barrier mask (matching src/kids-studio.js).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "kids-studio.json"
ATELIE_DIR = ROOT / "assets-extra" / "img" / "atelie"
EXTS = (".png", ".jpg", ".jpeg", ".PNG", ".JPG", ".JPEG")


def disk_se(size: int) -> np.ndarray:
    rad = size // 2
    yy, xx = np.ogrid[-rad : rad + 1, -rad : rad + 1]
    return (xx * xx + yy * yy) <= (rad * rad + 0.5)


def find_source(num: str) -> tuple[Path, list[Path]]:
    matches = []
    for ext in EXTS:
        p = ATELIE_DIR / f"{num}-line{ext}"
        if p.exists():
            matches.append(p)
    if not matches:
        raise FileNotFoundError(f"No line-art file found for {num} in {ATELIE_DIR}")
    # Deduplicate by resolved lowercase path on case-insensitive macOS FS.
    seen = {}
    for p in matches:
        key = str(p).lower()
        if key not in seen:
            seen[key] = p
    uniq = sorted(seen.values(), key=lambda p: p.stat().st_mtime, reverse=True)
    return uniq[0], uniq


def normalize_image(src: Path) -> Image.Image:
    im = Image.open(src)
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        rgba = im.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, rgba).convert("RGB")
    else:
        im = im.convert("RGB")
    w, h = im.size
    margin = 12
    border = 3
    target = 1600 - margin * 2
    scale = target / float(max(w, h))
    nw = max(1, round(w * scale))
    nh = max(1, round(h * scale))
    # Resize only if meaningfully different from target size.
    if abs(max(w, h) - target) > 24 or max(w, h) > 1600:
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    else:
        nw, nh = w, h

    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]

    # Clean grey/JPEG noise: >=228 -> pure white (alpha 0), <=115 -> #181A1C (alpha 1).
    alpha = np.clip((228.0 - lum) / (228.0 - 115.0), 0.0, 1.0)
    # Remove any faint edge remnants outside interior if image already had a 12px margin.
    # Place inside a fresh 12 px pure white margin with a crisp 3 px dark frame border.
    # Trim existing outer margin/frame if present so we never double-frame.
    ink_rows = np.where((alpha > 0.25).any(axis=1))[0]
    ink_cols = np.where((alpha > 0.25).any(axis=0))[0]
    if ink_rows.size and ink_cols.size:
        r0, r1 = int(ink_rows[0]), int(ink_rows[-1]) + 1
        c0, c1 = int(ink_cols[0]), int(ink_cols[-1]) + 1
        # Check if the outermost rows/cols are a full solid dark border line.
        top_full = alpha[r0, c0:c1].mean() > 0.85
        bot_full = alpha[r1 - 1, c0:c1].mean() > 0.85
        lft_full = alpha[r0:r1, c0].mean() > 0.85
        rgt_full = alpha[r0:r1, c1 - 1].mean() > 0.85
        if top_full and bot_full and lft_full and rgt_full and (r1 - r0) > 100 and (c1 - c0) > 100:
            # Crop inside existing border so we redraw a single crisp 3 px border.
            inner_t = r0
            while inner_t < r0 + 8 and alpha[inner_t, c0:c1].mean() > 0.75:
                inner_t += 1
            inner_b = r1
            while inner_b > r1 - 8 and alpha[inner_b - 1, c0:c1].mean() > 0.75:
                inner_b -= 1
            inner_l = c0
            while inner_l < c0 + 8 and alpha[r0:r1, inner_l].mean() > 0.75:
                inner_l += 1
            inner_r = c1
            while inner_r > c1 - 8 and alpha[r0:r1, inner_r - 1].mean() > 0.75:
                inner_r -= 1
            alpha = alpha[inner_t:inner_b, inner_l:inner_r]
            nh, nw = alpha.shape

    fw, fh = nw + margin * 2, nh + margin * 2
    canvas_a = np.zeros((fh, fw), dtype=np.float32)
    canvas_a[margin : margin + nh, margin : margin + nw] = alpha
    b0 = margin - border
    canvas_a[b0 : b0 + border, b0 : fw - b0] = 1.0
    canvas_a[fh - margin : fh - b0, b0 : fw - b0] = 1.0
    canvas_a[b0 : fh - b0, b0 : b0 + border] = 1.0
    canvas_a[b0 : fh - b0, fw - margin : fw - b0] = 1.0

    rgb = np.empty((fh, fw, 3), dtype=np.uint8)
    rgb[..., 0] = np.round(255.0 - canvas_a * (255.0 - 24.0)).astype(np.uint8)
    rgb[..., 1] = np.round(255.0 - canvas_a * (255.0 - 26.0)).astype(np.uint8)
    rgb[..., 2] = np.round(255.0 - canvas_a * (255.0 - 28.0)).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")


def analyze_regions(im: Image.Image) -> tuple[int, float, float]:
    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    # Keep the closed 3 px dark frame border (at index 9..12) so stats match kids-studio.js.
    interior = lum[9:-9, 9:-9]
    raw_bar = interior < 195.0
    closed_bar = ndimage.binary_closing(raw_bar, structure=disk_se(5))
    white = ~closed_bar
    lbl, n_lbl = ndimage.label(white, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool))
    if n_lbl == 0:
        return 0, 0.0, 100.0 * float(raw_bar.mean())
    counts = np.bincount(lbl.ravel())
    counts[0] = 0
    big_regions = int((counts >= 120).sum())
    max_pct = 100.0 * float(counts.max()) / float(interior.size)
    ink_pct = 100.0 * float(raw_bar.mean())
    return big_regions, max_pct, ink_pct


def build_contact_sheet(rows: list[tuple[str, str, Image.Image, int, float]]) -> None:
    sheet_dir = Path("/tmp/atelie-outlines")
    sheet_dir.mkdir(parents=True, exist_ok=True)
    cols = 4
    n_rows = (len(rows) + cols - 1) // cols
    cw, ch, gap, lh, pad = 280, 250, 12, 30, 16
    sw = pad * 2 + cols * cw + (cols - 1) * gap
    sh = pad * 2 + n_rows * (ch + lh) + (n_rows - 1) * gap
    sheet = Image.new("RGB", (sw, sh), (238, 243, 245))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(sheet)
    for i, (cat, size_s, im, regions, max_pct) in enumerate(rows):
        r, c = divmod(i, cols)
        x0 = pad + c * (cw + gap)
        y0 = pad + r * (ch + lh + gap)
        dr.text((x0 + 2, y0 + 7), f"{cat} | {size_s} | {regions}z ({max_pct:.0f}%)", fill=(28, 37, 44))
        dr.rectangle([x0, y0 + lh, x0 + cw - 1, y0 + lh + ch - 1], fill=(255, 255, 255), outline=(180, 192, 200))
        tmp = im.copy()
        tmp.thumbnail((cw - 6, ch - 6), Image.Resampling.LANCZOS)
        sheet.paste(tmp, (x0 + (cw - tmp.width) // 2, y0 + lh + (ch - tmp.height) // 2))
    out_sheet = sheet_dir / "outlines-sheet.jpg"
    sheet.save(out_sheet, "JPEG", quality=88, optimize=True)
    print(f"Contact sheet updated: {out_sheet}")


def main():
    ks = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    print(f"{'ID':<8} {'Size':<11} {'KB':>7} {'Ink%':>6} {'Regions':>8} {'MaxReg%':>8}  Status")
    print("-" * 62)
    sheet_rows = []
    for w in ks["works"]:
        num = w["id"][1:]
        src, all_matches = find_source(num)
        out_path = ATELIE_DIR / f"{num}-line.png"
        norm = normalize_image(src)
        norm.save(out_path, "PNG", optimize=True)
        # Remove temporary .jpg/.jpeg copies after writing PNG.
        for p in all_matches:
            if p.suffix.lower() in (".jpg", ".jpeg") and p.exists():
                p.unlink()
        kb = out_path.stat().st_size / 1024.0
        regions, max_pct, ink_pct = analyze_regions(norm)
        status = "WARN" if (max_pct > 75.0 or regions < 8) else "OK"
        print(f"VG-{num:<5} {norm.width}x{norm.height:<5} {kb:7.1f} {ink_pct:5.1f}% {regions:8d} {max_pct:7.1f}%  {status}")
        sheet_rows.append((f"VG-{num}", f"{norm.width}x{norm.height}", norm, regions, max_pct))
    build_contact_sheet(sheet_rows)


if __name__ == "__main__":
    main()
