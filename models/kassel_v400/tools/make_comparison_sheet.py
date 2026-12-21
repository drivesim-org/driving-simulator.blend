#!/usr/bin/env python3
"""
High-resolution 1:1 side-by-side comparison sheet builder for DriveSim 3.0.0 engine QA.

Given a list of {ref_img, engine_img, label, lat, lon, headingDeg, vfovDeg, sector, cycle}
(plus optional eyeHeight/pitchDeg), uses Pillow to render a clean, high-res comparison sheet:
  - Metadata header (label, sector, cycle, lat/lon, headingDeg/vfovDeg, eyeHeight)
  - 1:1 side-by-side panel: LEFT = real street photo, RIGHT = DriveSim C++ engine render
  - 2.5x detail crop strip along the bottom (center / ground / facade crops from BOTH images)
  - Optional batch JSON mode to generate a multi-shot contact sheet.

Output is saved as baseline SOF0 JPEG (quality=90, subsampling=0) or PNG depending on extension.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin


def load_font(size: int = 20) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for cand in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(cand):
            try:
                return ImageFont.truetype(cand, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    """Resize and center-crop `im` to exactly (tw, th) without distortion."""
    im = im.convert("RGB")
    sw, sh = im.size
    if sw <= 0 or sh <= 0:
        return Image.new("RGB", (tw, th), (32, 36, 42))
    scale = max(tw / sw, th / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = im.resize((max(1, nw), max(1, nh)), Image.Resampling.LANCZOS)
    x0 = max(0, (resized.width - tw) // 2)
    y0 = max(0, (resized.height - th) // 2)
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def center_crop_zoom(im: Image.Image, zoom: float = 2.5) -> Image.Image:
    """Return a center crop of `im` magnified by `zoom`x."""
    im = im.convert("RGB")
    sw, sh = im.size
    cw, ch = max(16, int(round(sw / zoom))), max(16, int(round(sh / zoom)))
    x0 = (sw - cw) // 2
    y0 = (sh - ch) // 2
    return im.crop((x0, y0, x0 + cw, y0 + ch))


def region_crop_zoom(im: Image.Image, cx_frac: float, cy_frac: float, zoom: float = 2.5) -> Image.Image:
    """Return a zoomed crop centered at (cx_frac, cy_frac) in normalized [0,1] image coords."""
    im = im.convert("RGB")
    sw, sh = im.size
    cw, ch = max(16, int(round(sw / zoom))), max(16, int(round(sh / zoom)))
    cx, cy = int(round(cx_frac * sw)), int(round(cy_frac * sh))
    x0 = max(0, min(sw - cw, cx - cw // 2))
    y0 = max(0, min(sh - ch, cy - ch // 2))
    return im.crop((x0, y0, x0 + cw, y0 + ch))


def make_comparison_sheet(entry: dict[str, Any], out_path: str | Path, panel_w: int = 1280, panel_h: int = 800) -> Path:
    ref_path = entry.get("ref_img") or entry.get("ref")
    eng_path = entry.get("engine_img") or entry.get("engine")
    label = str(entry.get("label") or entry.get("id") or "Kassel QA Shot")
    sector = str(entry.get("sector") or "")
    cycle = str(entry.get("cycle") or "")
    lat = entry.get("lat")
    lon = entry.get("lon")
    hdg = entry.get("headingDeg", 0.0)
    vfov = entry.get("vfovDeg", 65.0)
    eye_h = entry.get("eyeHeight", 2.4)
    pitch = entry.get("pitchDeg", -2.0)

    ref_im = Image.open(ref_path).convert("RGB") if ref_path and Path(ref_path).exists() else Image.new("RGB", (panel_w, panel_h), (70, 76, 86))
    eng_im = Image.open(eng_path).convert("RGB") if eng_path and Path(eng_path).exists() else Image.new("RGB", (panel_w, panel_h), (40, 48, 58))

    margin = 24
    gap = 16
    header_h = 90
    strip_label_h = 28
    strip_h = panel_h // 2  # zoomed strip frames (2.5x center crop scaled into wide cell or direct)
    # We render 1:1 side-by-side panels + 3 detail crops per side (center 2.5x, ground 2.5x, facade 2.5x)
    crop_w = (panel_w - gap * 2) // 3
    crop_h = int(round(crop_w * (panel_h / panel_w)))
    strip_section_h = strip_label_h + crop_h + 18

    sheet_w = margin * 2 + panel_w * 2 + gap
    sheet_h = margin * 2 + header_h + panel_h + 18 + strip_section_h
    canvas = Image.new("RGB", (sheet_w, sheet_h), (18, 21, 26))
    draw = ImageDraw.Draw(canvas)

    font_title = load_font(26)
    font_meta = load_font(18)
    font_small = load_font(16)

    # Metadata header
    title = label
    if sector:
        title = f"[{sector}] {title}"
    if cycle:
        title += f"  ({cycle})"
    draw.text((margin, margin), title, fill=(245, 248, 252), font=font_title)

    ll_text = "lat/lon: n/a"
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        ll_text = f"lat={lat:.6f}, lon={lon:.6f}"
    meta = (
        f"{ll_text}  |  heading={float(hdg):.1f} deg  pitch={float(pitch):.1f} deg  "
        f"vfov={float(vfov):.1f} deg  eyeH={float(eye_h):.2f} m"
    )
    draw.text((margin, margin + 34), meta, fill=(185, 198, 214), font=font_meta)
    draw.text(
        (margin, margin + 60),
        f"LEFT: Real street reference ({ref_im.size[0]}x{ref_im.size[1]})   |   "
        f"RIGHT: DriveSim 3.0.0 C++ EGL Engine ({eng_im.size[0]}x{eng_im.size[1]})   |   "
        f"Bottom strip: 2.5x detail crops (center / ground / facade)",
        fill=(140, 158, 178),
        font=font_small,
    )

    y_panels = margin + header_h
    x_left = margin
    x_right = margin + panel_w + gap

    ref_fit = fit_cover(ref_im, panel_w, panel_h)
    eng_fit = fit_cover(eng_im, panel_w, panel_h)
    canvas.paste(ref_fit, (x_left, y_panels))
    canvas.paste(eng_fit, (x_right, y_panels))
    draw.rectangle([x_left, y_panels, x_left + panel_w, y_panels + panel_h], outline=(70, 80, 95), width=2)
    draw.rectangle([x_right, y_panels, x_right + panel_w, y_panels + panel_h], outline=(70, 80, 95), width=2)

    # 2.5x detail crop strip: (center, ground/road, facade)
    y_strip_label = y_panels + panel_h + 14
    draw.text((margin, y_strip_label), "2.5x CENTER CROP", fill=(215, 225, 238), font=font_small)
    draw.text((x_right, y_strip_label), "2.5x CENTER CROP", fill=(215, 225, 238), font=font_small)
    y_crops = y_strip_label + strip_label_h

    regions = [
        ("center", 0.50, 0.50),
        ("ground", 0.50, 0.82),
        ("facade", 0.50, 0.38),
    ]
    for side_idx, (src_im, base_x) in enumerate(((ref_im, x_left), (eng_im, x_right))):
        for k, (rname, cx, cy) in enumerate(regions):
            c = region_crop_zoom(src_im, cx, cy, zoom=2.5)
            cell = c.resize((crop_w, crop_h), Image.Resampling.LANCZOS)
            cx0 = base_x + k * (crop_w + gap)
            canvas.paste(cell, (cx0, y_crops))
            draw.rectangle([cx0, y_crops, cx0 + crop_w, y_crops + crop_h], outline=(65, 74, 88), width=1)
            tag = f"2.5x {rname.upper()} ({'REF' if side_idx == 0 else 'ENGINE'})"
            draw.rectangle([cx0 + 4, y_crops + 4, cx0 + 210, y_crops + 26], fill=(12, 15, 20))
            draw.text((cx0 + 10, y_crops + 6), tag, fill=(230, 236, 244), font=font_small)

    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    ext = out_p.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        # Baseline SOF0 JPEG with 4:4:4 (subsampling=0) for crisp detail
        canvas.save(str(out_p), format="JPEG", quality=90, subsampling=0, progressive=False)
    else:
        pnginfo = PngImagePlugin.PngInfo()
        if meta:
            pnginfo.add_text("Description", f"{title} | {meta}")
        canvas.save(str(out_p), format="PNG", pnginfo=pnginfo)
    return out_p


def make_multi_sheet(entries: list[dict[str, Any]], out_dir: str | Path, rows_per_sheet: int = 4, prefix: str = "comparison") -> list[Path]:
    out_p = Path(out_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    outs: list[Path] = []
    for idx, e in enumerate(entries):
        eid = e.get("id") or e.get("label") or f"shot_{idx:02d}"
        safe = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in str(eid))
        out_file = out_p / f"{prefix}_{idx:02d}_{safe}.jpg"
        outs.append(make_comparison_sheet(e, out_file))
    return outs


def make_contact_grid(
    img_paths: list[str | Path],
    out_path: str | Path,
    cols: int = 2,
    cell_w: int = 1100,
    cell_h: int = 620,
    crop_top_frac: float | None = None,
    title_prefix: str = "",
) -> Path | None:
    """Stitch multiple diagnostic/comparison renders into 1 crisp baseline SOF0 contact sheet."""
    valid = [Path(p) for p in img_paths if Path(p).exists()]
    if not valid:
        return None
    cols = max(1, min(cols, len(valid)))
    rows = (len(valid) + cols - 1) // cols
    label_h = 26
    pad = 8
    W = cols * (cell_w + pad) + pad
    H = rows * (cell_h + label_h + pad) + pad
    canvas = Image.new("RGB", (W, H), (18, 21, 26))
    draw = ImageDraw.Draw(canvas)
    font = load_font(16)
    for idx, fp in enumerate(valid):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = pad + r * (cell_h + label_h + pad)
        try:
            im = Image.open(fp).convert("RGB")
            if crop_top_frac is not None and 0.2 <= crop_top_frac < 1.0:
                im = im.crop((0, 0, im.width, int(round(im.height * crop_top_frac))))
            im.thumbnail((cell_w, cell_h), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - im.width) // 2
            py = y0 + label_h + (cell_h - im.height) // 2
            canvas.paste(im, (px, py))
        except Exception:
            pass
        draw.rectangle([x0, y0, x0 + cell_w, y0 + label_h - 2], fill=(32, 37, 46))
        lbl = f"{title_prefix}{fp.name}"[:95]
        draw.text((x0 + 8, y0 + 4), lbl, fill=(235, 240, 248), font=font)
    out_p = Path(out_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out_p), format="JPEG", quality=88, subsampling=0, progressive=False)
    return out_p


def main() -> int:
    ap = argparse.ArgumentParser(description="Build high-res 1:1 DriveSim 3.0.0 engine vs street photo comparison sheets")
    ap.add_argument("--pairs", help="JSON file containing a list of comparison entries")
    ap.add_argument("--out", help="Single output image path (.jpg or .png) when using --pairs with 1 entry")
    ap.add_argument("--out-dir", help="Output directory when building sheets for multiple entries")
    ap.add_argument("--contact-dir", help="Optional render_dir to also generate qa_contact_overview.jpg and qa_contact_refs.jpg")
    ap.add_argument("--ref-img", help="Single-entry mode: real street photo path")
    ap.add_argument("--engine-img", help="Single-entry mode: DriveSim engine render path")
    ap.add_argument("--label", default="Kassel QA Shot")
    ap.add_argument("--sector", default="")
    ap.add_argument("--cycle", default="")
    ap.add_argument("--lat", type=float, default=None)
    ap.add_argument("--lon", type=float, default=None)
    ap.add_argument("--heading-deg", type=float, default=0.0)
    ap.add_argument("--vfov-deg", type=float, default=65.0)
    ap.add_argument("--pitch-deg", type=float, default=-2.0)
    ap.add_argument("--eye-height", type=float, default=2.4)
    ap.add_argument("--panel-w", type=int, default=1280)
    ap.add_argument("--panel-h", type=int, default=800)
    args = ap.parse_args()

    if args.pairs:
        entries = json.loads(Path(args.pairs).read_text(encoding="utf-8"))
        if isinstance(entries, dict) and "pairs" in entries:
            entries = entries["pairs"]
        if len(entries) == 1 and args.out:
            p = make_comparison_sheet(entries[0], args.out, panel_w=args.panel_w, panel_h=args.panel_h)
            print(f"[make_comparison_sheet] wrote {p}")
            return 0
        out_dir = args.out_dir or (str(Path(args.out).parent) if args.out else "comparison_sheets")
        outs = make_multi_sheet(entries, out_dir, prefix="comparison")
        for p in outs:
            print(f"[make_comparison_sheet] wrote {p}")
        if args.contact_dir:
            rdir = Path(args.contact_dir)
            diags = sorted(rdir.glob("diag_*.jpg"))
            if diags:
                ov = make_contact_grid(diags[:8], rdir / "qa_contact_overview.jpg", cols=2, cell_w=1050, cell_h=620)
                if ov:
                    print(f"[make_comparison_sheet] wrote {ov}")
            if outs:
                # Top 72% of each comparison sheet contains header + full 1:1 REF vs ENGINE panel
                rf = make_contact_grid(outs[:8], rdir / "qa_contact_refs.jpg", cols=2, cell_w=1180, cell_h=470, crop_top_frac=0.73)
                if rf:
                    print(f"[make_comparison_sheet] wrote {rf}")
        return 0

    if not args.ref_img or not args.engine_img or not args.out:
        ap.error("Provide either --pairs JSON, or --ref-img --engine-img --out")
    entry = {
        "ref_img": args.ref_img,
        "engine_img": args.engine_img,
        "label": args.label,
        "sector": args.sector,
        "cycle": args.cycle,
        "lat": args.lat,
        "lon": args.lon,
        "headingDeg": args.heading_deg,
        "vfovDeg": args.vfov_deg,
        "pitchDeg": args.pitch_deg,
        "eyeHeight": args.eye_height,
    }
    p = make_comparison_sheet(entry, args.out, panel_w=args.panel_w, panel_h=args.panel_h)
    print(f"[make_comparison_sheet] wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
