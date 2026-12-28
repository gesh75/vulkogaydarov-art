#!/usr/bin/env python3
"""Generate clean B&W colouring-page line art for Kids' Studio (/atelie/).

Uses pure PIL + numpy + scipy.ndimage:
  1. Resize source painting to ~1600 px on the long edge (minor 4 px edge trim).
  2. Multi-pass edge-preserving guided filter on RGB (NO square median filter,
     so curved/diagonal brush contours stay natural and organic).
  3. Opponent-colour XDoG (eXtended Difference of Gaussians):
       - Runs XDoG on luminance Y and fuses subtle colour-boundary DoG on
         opponent channels RG and BY (catches red roofs, petals, blue boats).
       - Produces smooth, continuous, hand-drawn-style ink outlines without
         boxy Canny/Sobel stair-stepping.
  4. Connected-component despeckle to remove isolated canvas/impasto flecks,
     tiny-hole cleanup, and 1-pass soft closing to tighten edges for flood-fill.
  5. Places art inside a 12 px pure white margin with a crisp 3 px dark border
     so edge regions close cleanly into fillable polygons.
  6. Writes RGB PNGs (#FFFFFF background, #181A1C graphite lines) to
     assets-extra/img/atelie/<num>-line.png and a contact sheet to
     /tmp/atelie-outlines/outlines-sheet.jpg.
"""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "kids-studio.json"
PAINTINGS_PATH = ROOT / "data" / "paintings.json"
OUT_DIR = ROOT / "assets-extra" / "img" / "atelie"
SHEET_DIR = Path("/tmp/atelie-outlines")
SHEET_PATH = SHEET_DIR / "outlines-sheet.jpg"

DEFAULTS = dict(
    gf_r=8,
    gf_eps=0.015,
    gf_passes=3,
    sigma=1.55,
    k=1.6,
    p_sharp=24.0,
    eps_xdog=0.018,
    phi=36.0,
    chroma_w=0.65,
    target_pct=11.0,
    thresh=0.46,
    min_area=55,
    min_hole=14,
    close_size=3,
    dilate_iters=0,
    aa_sigma=0.45,
)

# Per-work overrides tuned for museum colouring-book clarity.
TUNING = {
    "p0356": dict(gf_r=8, gf_eps=0.017, sigma=1.25, chroma_w=0.50, target_pct=7.5, min_area=75),
    "p9189": dict(gf_r=9, gf_eps=0.019, sigma=1.20, chroma_w=0.55, target_pct=6.5, min_area=75),
    "p9615": dict(gf_r=10, gf_eps=0.022, sigma=1.30, chroma_w=0.70, target_pct=7.0, min_area=85),
    "p9231": dict(gf_r=8, gf_eps=0.016, sigma=1.20, chroma_w=0.65, target_pct=6.8, min_area=60),
    "p9892": dict(gf_r=9, gf_eps=0.018, sigma=1.22, chroma_w=0.60, target_pct=7.0, min_area=70),
    "p9893": dict(gf_r=8, gf_eps=0.016, sigma=1.25, chroma_w=0.60, target_pct=7.8, min_area=70),
    "p9130": dict(gf_r=8, gf_eps=0.016, sigma=1.25, chroma_w=0.55, target_pct=8.2, min_area=70),
    "p0143": dict(gf_r=8, gf_eps=0.016, sigma=1.25, chroma_w=0.55, target_pct=7.8, min_area=70),
    "p9056": dict(gf_r=8, gf_eps=0.016, sigma=1.22, chroma_w=0.60, target_pct=7.2, min_area=65),
    "p9178": dict(gf_r=9, gf_eps=0.019, sigma=1.28, chroma_w=0.60, target_pct=7.2, min_area=85),
    "p0150": dict(gf_r=7, gf_eps=0.013, sigma=1.15, chroma_w=0.65, target_pct=6.5, min_area=55),
    "p9026": dict(gf_r=8, gf_eps=0.016, sigma=1.20, chroma_w=0.45, target_pct=6.8, min_area=65),
}


def locate_source(pid: str) -> Path:
    num = pid[1:]
    for cand in (
        ROOT / "assets-extra" / "img" / "a" / f"{num}-full.webp",
        ROOT / "assets-base" / "img" / "a" / f"{num}-full.webp",
    ):
        if cand.exists():
            return cand
    raise FileNotFoundError(f"No source artwork found for {pid}")


def guided_filter_channel(I: np.ndarray, p: np.ndarray, r: int, eps: float) -> np.ndarray:
    win = 2 * r + 1
    mean_I = ndimage.uniform_filter(I, size=win, mode="reflect")
    mean_p = ndimage.uniform_filter(p, size=win, mode="reflect")
    corr_I = ndimage.uniform_filter(I * I, size=win, mode="reflect")
    corr_Ip = ndimage.uniform_filter(I * p, size=win, mode="reflect")
    var_I = np.maximum(0.0, corr_I - mean_I * mean_I)
    cov_Ip = corr_Ip - mean_I * mean_p
    a = cov_Ip / (var_I + eps)
    b = mean_p - a * mean_I
    mean_a = ndimage.uniform_filter(a, size=win, mode="reflect")
    mean_b = ndimage.uniform_filter(b, size=win, mode="reflect")
    return mean_a * I + mean_b


def smooth_rgb(arr: np.ndarray, r: int, eps: float, passes: int) -> np.ndarray:
    out = arr.copy()
    for _ in range(passes):
        lum = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
        nxt = np.empty_like(out)
        for c in range(3):
            nxt[..., c] = guided_filter_channel(lum, out[..., c], r=r, eps=eps)
        out = np.clip(nxt, 0.0, 1.0)
    return out


def disk_se(size: int) -> np.ndarray:
    rad = size // 2
    yy, xx = np.ogrid[-rad : rad + 1, -rad : rad + 1]
    return (xx * xx + yy * yy) <= (rad * rad + 0.5)


def xdog_ink(ch: np.ndarray, sigma: float, k: float, p_sharp: float, eps: float, phi: float) -> np.ndarray:
    """Return brightness-invariant ink response from zero-mean Difference of Gaussians.

    Using (g2 - g1) makes edges fire equally well on dark shadows, bright snow
    roofs, blue sea water, and soft pastel flower petals.
    """
    g1 = ndimage.gaussian_filter(ch, sigma=sigma, mode="reflect")
    g2 = ndimage.gaussian_filter(ch, sigma=sigma * k, mode="reflect")
    dog = g2 - g1
    return np.maximum(0.0, dog)


def make_line_art(src_img: Image.Image, params: dict) -> tuple[Image.Image, float]:
    # Trim 4 px outer edge noise (scanner/frame specks) before scaling.
    if src_img.width > 64 and src_img.height > 64:
        src_img = src_img.crop((4, 4, src_img.width - 4, src_img.height - 4))
    w, h = src_img.size
    long_side = max(w, h)
    # Leave room for 12 px outer white margin so final long side ~1600 px.
    target = 1600 - 24
    scale = target / float(long_side)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    im = src_img.convert("RGB").resize((nw, nh), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0

    # 1. Edge-preserving guided smoothing (removes canvas grain, preserves curves).
    sm = smooth_rgb(arr, r=params["gf_r"], eps=params["gf_eps"], passes=params["gf_passes"])

    # 2. Luminance + opponent chroma channels.
    R, G, B = sm[..., 0], sm[..., 1], sm[..., 2]
    Y = 0.299 * R + 0.587 * G + 0.114 * B
    RG = R - G
    BY = 0.5 * (R + G) - B

    # 3. Brightness-invariant DoG ink response on Y + symmetric opponent chroma.
    sig = params["sigma"]
    k = params["k"]
    cw = params["chroma_w"]
    # Dark-edge side of luminance transitions (reads like hand-inked contours).
    ink_y = xdog_ink(Y, sig, k, 1.0, 0.0, 1.0)
    if cw > 0:
        dog_rg = np.abs(ndimage.gaussian_filter(RG, sig, mode="reflect") - ndimage.gaussian_filter(RG, sig * k, mode="reflect"))
        dog_by = np.abs(ndimage.gaussian_filter(BY, sig, mode="reflect") - ndimage.gaussian_filter(BY, sig * k, mode="reflect"))
        ink = np.maximum(ink_y, cw * np.maximum(dog_rg, dog_by))
    else:
        ink = ink_y

    # Adaptive percentile threshold targets a crisp pen-weight colouring book
    # ink density (~7-10% after despeckle) so regions stay open and airy.
    target_pct = params.get("target_pct", 8.0)
    thr_hi = float(np.percentile(ink, 100.0 - target_pct))
    thr_lo = thr_hi * 0.68
    edges = ndimage.binary_propagation(
        ink >= thr_hi, mask=(ink >= thr_lo), structure=np.ones((3, 3), dtype=bool)
    )

    # 4. Light close to bridge hairline breaks before despeckle.
    if params["close_size"] >= 3:
        edges = ndimage.binary_closing(edges, structure=disk_se(params["close_size"]))

    # 5. Connected-component despeckle (remove isolated canvas flecks).
    lbl, n_lbl = ndimage.label(edges, structure=np.ones((3, 3), dtype=bool))
    if n_lbl > 0:
        counts = np.bincount(lbl.ravel())
        keep = counts >= params["min_area"]
        keep[0] = False
        edges = keep[lbl]

    # 6. Remove tiny interior white pinholes inside strokes.
    if params["min_hole"] > 0:
        inv = ~edges
        lbl_w, n_w = ndimage.label(inv, structure=np.ones((3, 3), dtype=bool))
        if n_w > 0:
            w_counts = np.bincount(lbl_w.ravel())
            fill_hole = w_counts < params["min_hole"]
            fill_hole[0] = False
            edges = edges | fill_hole[lbl_w]

    if params["dilate_iters"] > 0:
        edges = ndimage.binary_dilation(edges, structure=disk_se(3), iterations=params["dilate_iters"])

    ink_pct = 100.0 * float(edges.mean())

    # 7. Crisp anti-aliased graphite (#181A1C) on pure white (#FFFFFF).
    aa = ndimage.gaussian_filter(edges.astype(np.float32), sigma=params["aa_sigma"])
    aa = np.clip(aa * 1.18, 0.0, 1.0)

    margin = 12
    border = 3
    fw, fh = nw + margin * 2, nh + margin * 2
    alpha = np.zeros((fh, fw), dtype=np.float32)
    alpha[margin : margin + nh, margin : margin + nw] = aa
    b0 = margin - border
    alpha[b0 : b0 + border, b0 : fw - b0] = 1.0
    alpha[fh - margin : fh - b0, b0 : fw - b0] = 1.0
    alpha[b0 : fh - b0, b0 : b0 + border] = 1.0
    alpha[b0 : fh - b0, fw - margin : fw - b0] = 1.0

    rgb = np.empty((fh, fw, 3), dtype=np.uint8)
    rgb[..., 0] = np.round(255.0 - alpha * (255.0 - 24.0)).astype(np.uint8)
    rgb[..., 1] = np.round(255.0 - alpha * (255.0 - 26.0)).astype(np.uint8)
    rgb[..., 2] = np.round(255.0 - alpha * (255.0 - 28.0)).astype(np.uint8)

    return Image.fromarray(rgb, mode="RGB"), ink_pct


def load_font(size: int):
    for p in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_contact_sheet(entries: list[tuple[dict, str, Image.Image, Image.Image, float]]) -> None:
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    cols = 2
    rows = (len(entries) + 1) // 2
    cell_w, cell_h = 340, 290
    gap = 10
    label_h = 34
    pair_w = cell_w * 2 + 6
    pad = 20
    sheet_w = pad * 2 + cols * pair_w + (cols - 1) * gap
    sheet_h = pad * 2 + rows * (cell_h + label_h) + (rows - 1) * gap

    sheet = Image.new("RGB", (sheet_w, sheet_h), (240, 243, 245))
    draw = ImageDraw.Draw(sheet)
    font = load_font(16)

    for idx, (work, title, orig, line, ink_pct) in enumerate(entries):
        r, c = divmod(idx, cols)
        x0 = pad + c * (pair_w + gap)
        y0 = pad + r * (cell_h + label_h + gap)
        label = f"{work['cat_no']} · {work['difficulty']} · {title} (ink {ink_pct:.1f}%)"
        draw.text((x0 + 2, y0 + 6), label, fill=(28, 37, 44), font=font)

        for side_idx, im in enumerate((orig, line)):
            bx = x0 + side_idx * (cell_w + 6)
            by = y0 + label_h
            draw.rectangle([bx, by, bx + cell_w - 1, by + cell_h - 1], fill=(255, 255, 255), outline=(190, 200, 208))
            tmp = im.copy()
            tmp.thumbnail((cell_w - 4, cell_h - 4), Image.Resampling.LANCZOS)
            ox = bx + (cell_w - tmp.width) // 2
            oy = by + (cell_h - tmp.height) // 2
            sheet.paste(tmp, (ox, oy))

    sheet.save(SHEET_PATH, "JPEG", quality=88, optimize=True)


def main():
    ks = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    paintings = {x["id"]: x for x in json.loads(PAINTINGS_PATH.read_text(encoding="utf-8"))["items"]}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sheet_entries = []

    for work in ks["works"]:
        pid = work["id"]
        num = pid[1:]
        src_path = locate_source(pid)
        params = dict(DEFAULTS)
        params.update(TUNING.get(pid, {}))
        orig = Image.open(src_path).convert("RGB")
        line_img, ink_pct = make_line_art(orig, params)
        out_path = OUT_DIR / f"{num}-line.png"
        line_img.save(out_path, "PNG", optimize=True)
        kb = out_path.stat().st_size / 1024.0
        title = paintings[pid]["title"]
        print(f"{work['cat_no']} ({work['difficulty']:8s}) {line_img.width}x{line_img.height} ink={ink_pct:5.1f}% {kb:6.1f} KB <- {src_path.name} | {title}")
        sheet_entries.append((work, title, orig, line_img, ink_pct))

    build_contact_sheet(sheet_entries)
    print(f"Contact sheet: {SHEET_PATH} ({SHEET_PATH.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()
