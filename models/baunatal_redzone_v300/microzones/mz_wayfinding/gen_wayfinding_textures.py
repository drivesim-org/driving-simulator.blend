#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_wayfinding_textures.py -- Crisp Texture & Atlas Generator for Baunatal
Red-Zone German Signage, Street-Name Plaques (Strassenschilder) and Yellow
Route Wayfinding Boards (Wegweiser StVO Z432/Z434 + blue P-Parkleitsystem).

All text atlases are lossless crisp PNGs with clean solid fields (no random
pixel grain) so they compress tightly while preserving razor-sharp DIN 1451
lettering. PBR metal maps are baseline SOF0 JPEGs.

Strictly ASCII / English identifiers and zero Cyrillic.
"""

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
PLAN_JSON = os.path.join(BASE_DIR, "wayfinding_plan.json")

FONT_DIN_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedBold.ttf"
FONT_DIN_XBOLD = "/usr/share/fonts/truetype/noto/NotoSans-CondensedExtraBold.ttf"
FONT_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_font(size, style="bold"):
    paths = [FONT_DIN_XBOLD, FONT_DIN_BOLD, FONT_DEJAVU] if style == "xbold" else [FONT_DIN_BOLD, FONT_DEJAVU]
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, int(size))
            except Exception:
                continue
    return ImageFont.load_default()


def has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in str(text))


def save_baseline_jpeg(im, path, quality=84):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q = min(int(quality), 84)
    im.convert("RGB").save(path, format="JPEG", quality=q, optimize=True, progressive=False, subsampling=0)
    raw = open(path, "rb").read()
    assert raw[:2] == b"\xff\xd8" and len(raw) > 100, f"Invalid JPEG: {path}"
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 forbidden: {path}"


def save_png(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    raw = open(path, "rb").read()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG: {path}"
    assert b"WEBP" not in raw[:64], f"WebP forbidden: {path}"


def _draw_text_fit(dr, box, text, style, max_font_size, fill, min_font_size=12, stroke=0):
    assert not has_cyrillic(text), f"Cyrillic forbidden: {text}"
    x0, y0, x1, y1 = box
    bw = max(4, x1 - x0)
    bh = max(4, y1 - y0)
    fs = int(max_font_size)
    while fs >= min_font_size:
        fnt = load_font(fs, style)
        bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= bw and th <= bh:
            tx = x0 + (bw - tw) // 2 - bb[0]
            ty = y0 + (bh - th) // 2 - bb[1]
            dr.text((tx, ty), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
            return fs
        fs -= 2
    fnt = load_font(min_font_size, style)
    bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (bw - tw) // 2 - bb[0]
    ty = y0 + (bh - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
    return min_font_size


def _draw_arrow(dr, cx, cy, size, direction, fill):
    """Draw crisp German StVO directional arrow centered at (cx, cy)."""
    s = float(size)
    hw = s * 0.40
    hh = s * 0.44
    sw = s * 0.21
    L = s * 0.48
    base_pts = [
        (-sw, L), (sw, L), (sw, -L + hh), (hw, -L + hh),
        (0.0, -L), (-hw, -L + hh), (-sw, -L + hh),
    ]
    rot = {"up": 0.0, "right": math.pi / 2.0, "left": -math.pi / 2.0, "down": math.pi}.get(direction, 0.0)
    c, sn = math.cos(rot), math.sin(rot)
    pts = [(cx + px * c - py * sn, cy + px * sn + py * c) for px, py in base_pts]
    dr.polygon(pts, fill=fill)
    return pts


# ==============================================================================
# 1. Street-Name Plaques Atlas (Strassenschilder)
# ==============================================================================

def draw_street_plate_cell(name, w=480, h=120):
    assert not has_cyrillic(name)
    im = Image.new("RGB", (w, h), (246, 247, 244))
    dr = ImageDraw.Draw(im)

    # Crisp 2px plate rim
    dr.rectangle([0, 0, w - 1, h - 1], outline=(204, 208, 205), width=2)
    dr.line([(2, 2), (w - 3, 2)], fill=(253, 253, 252), width=2)

    # Authentic German Strassenschild: white enamel field + bold dark double border
    m = 8
    dr.rectangle([m, m, w - 1 - m, h - 1 - m], outline=(16, 18, 20), width=6)
    m2 = 15
    dr.rectangle([m2, m2, w - 1 - m2, h - 1 - m2], outline=(34, 38, 42), width=2)

    tx0, ty0 = m2 + 10, m2 + 5
    tx1, ty1 = w - m2 - 10, h - m2 - 5
    max_fs = 68 if len(name) <= 22 else 58
    _draw_text_fit(dr, (tx0, ty0, tx1, ty1), name, "bold", max_fs, (12, 14, 16), min_font_size=22, stroke=1)

    # Small mounting rivets inside border left/right mid
    for bx in (m + 7, w - m - 8):
        cy = h // 2
        dr.ellipse([bx - 2, cy - 2, bx + 2, cy + 2], fill=(118, 122, 126))
    return im


def build_street_atlas(plan):
    names = []
    for it in plan["streets"]:
        nm = it["street_name"]
        if nm not in names:
            names.append(nm)
    core = [
        "Friedrich-Ebert-Allee", "Theodor-Heuss-Allee", "Altenritter Straße",
        "Kirchbaunaer Straße", "Heinrich-Nordhoff-Straße", "Rudolf-Diesel-Straße",
        "Birkenallee", "Ulmenstraße", "Mozartstraße", "Carl-Bantzer-Straße",
        "Schulze-Delitzsch-Straße", "Marktstraße", "Im Wiesental",
        "Albert-Einstein-Straße", "Maximilian-Kolbe-Straße", "Glatzer Straße",
    ]
    ordered = [n for n in core if n in names] + sorted([n for n in names if n not in core])

    cols = 4
    rows = int(math.ceil(len(ordered) / float(cols)))
    cell_w, cell_h = 504, 136
    plate_w, plate_h = 480, 120
    pad_x = (cell_w - plate_w) // 2
    pad_y = (cell_h - plate_h) // 2

    atlas_w, atlas_h = cols * cell_w, rows * cell_h
    atlas = Image.new("RGB", (atlas_w, atlas_h), (246, 247, 244))

    uv_map = {}
    for idx, nm in enumerate(ordered):
        col = idx % cols
        row = idx // cols
        cx0 = col * cell_w + pad_x
        cy0 = row * cell_h + pad_y
        plate = draw_street_plate_cell(nm, w=plate_w, h=plate_h)
        atlas.paste(plate, (cx0, cy0))
        u0 = cx0 / float(atlas_w)
        u1 = (cx0 + plate_w) / float(atlas_w)
        v_top = 1.0 - cy0 / float(atlas_h)
        v_bot = 1.0 - (cy0 + plate_h) / float(atlas_h)
        uv_map[nm] = [round(u0, 6), round(v_bot, 6), round(u1, 6), round(v_top, 6)]

    out_path = os.path.join(TEX_DIR, "wf_street_atlas.png")
    save_png(atlas, out_path)
    print(f"[tex] street atlas: {out_path} {atlas_w}x{atlas_h} size={os.path.getsize(out_path)/1024:.1f} KiB cells={len(ordered)}")
    return uv_map, atlas.size


# ==============================================================================
# 2. Wegweiser Atlas (Yellow StVO Z432/Z434 + White local + Blue P boards)
# ==============================================================================

def draw_wegweiser_panel_cell(kind, text, arrow, w=480, h=120):
    assert not has_cyrillic(text)
    if kind == "yellow":
        bg = (250, 198, 12)
        fg = (14, 16, 18)
        border_col = (12, 14, 16)
        rim_hi = (255, 226, 98)
        rim_sh = (194, 146, 4)
    elif kind == "white":
        bg = (246, 247, 244)
        fg = (14, 16, 18)
        border_col = (14, 16, 18)
        rim_hi = (254, 254, 252)
        rim_sh = (196, 200, 198)
    else:
        bg = (8, 66, 150)
        fg = (248, 250, 252)
        border_col = (248, 250, 252)
        rim_hi = (44, 104, 190)
        rim_sh = (4, 42, 102)

    im = Image.new("RGB", (w, h), bg)
    dr = ImageDraw.Draw(im)

    dr.rectangle([0, 0, w - 1, h - 1], outline=rim_sh, width=2)
    dr.line([(2, 2), (w - 3, 2)], fill=rim_hi, width=2)

    m = 7
    dr.rounded_rectangle([m, m, w - 1 - m, h - 1 - m], radius=8, outline=border_col, width=5)

    if kind == "blue":
        p_sz = h - 38
        px0, py0 = 20, (h - p_sz) // 2
        dr.rounded_rectangle([px0, py0, px0 + p_sz, py0 + p_sz], radius=6, fill=(8, 66, 150), outline=(250, 252, 252), width=4)
        _draw_text_fit(dr, (px0 + 3, py0 + 1, px0 + p_sz - 3, py0 + p_sz - 1), "P", "xbold", int(p_sz * 0.86), (250, 252, 252), min_font_size=20)
        disp = text[2:].strip() if text.upper().startswith("P ") else text
        x_left = px0 + p_sz + 16
        x_right = w - 100
        _draw_arrow(dr, w - 52, h * 0.5, 64, arrow if arrow in ("left", "right", "up") else "left", (250, 252, 252))
    else:
        disp = text
        x_left = 28
        x_right = w - 100
        if arrow == "left":
            _draw_arrow(dr, 52, h * 0.5, 64, "left", fg)
            x_left = 98
            x_right = w - 26
        else:
            _draw_arrow(dr, w - 52, h * 0.5, 64, arrow if arrow in ("up", "right", "left") else "up", fg)

    fs_max = 54 if len(disp) <= 14 else (46 if len(disp) <= 20 else 38)
    _draw_text_fit(dr, (x_left, 18, x_right, h - 18), disp, "xbold" if kind != "white" else "bold", fs_max, fg, min_font_size=16)
    return im


def collect_wegweiser_panels(plan):
    combos = []
    seen = set()

    def add(kind, text, arrow):
        key = (kind, text, arrow)
        if key not in seen:
            seen.add(key)
            combos.append(key)

    for spec in plan.get("towers", []):
        for p in spec["panels"]:
            add(p["kind"], p["text"], p["arrow"])
    for spec in plan.get("parkleit", []):
        add("blue", spec["text"], spec["arrow"])

    # Ensure all required mission strings are present in atlas
    for txt, ar in [
        ("Kassel / L 3219", "up"), ("Kassel / L 3219", "right"),
        ("Baunatal-Altenbauna", "right"), ("Baunatal-Altenbauna", "left"),
        ("Stadtmitte", "up"), ("Stadtmitte", "right"),
        ("VW-Werk", "right"), ("VW-Werk", "left"),
        ("Parkstadion", "left"), ("Parkstadion", "up"),
        ("AquaPark", "left"), ("AquaPark", "right"),
        ("Rundsporthalle", "left"), ("Rundsporthalle", "up"),
        ("ZOB / Rathaus", "up"), ("ZOB / Rathaus", "left"),
        ("Hertingshausen", "left"), ("Hertingshausen", "right"),
        ("Großenritte", "left"), ("Großenritte", "up"),
    ]:
        add("yellow", txt, ar)
    for txt, ar in [
        ("Parkhaus", "left"), ("Parkhaus", "right"),
        ("Cineplex", "right"), ("Cineplex", "up"),
        ("KSV Sportwelt", "left"), ("KSV Sportwelt", "right"),
    ]:
        add("white", txt, ar)
    for txt, ar in [
        ("P Parkhaus", "left"), ("P AquaPark", "left"),
        ("P Parkstadion", "left"), ("P Rathaus", "right"),
        ("P Cineplex", "right"), ("P KSV Sportwelt", "left"),
    ]:
        add("blue", txt, ar)
    return combos


def build_wegweiser_atlas(plan):
    combos = collect_wegweiser_panels(plan)
    cols = 3
    rows = int(math.ceil(len(combos) / float(cols)))
    cell_w, cell_h = 504, 136
    panel_w, panel_h = 480, 120
    pad_x = (cell_w - panel_w) // 2
    pad_y = (cell_h - panel_h) // 2

    atlas_w, atlas_h = cols * cell_w, rows * cell_h
    atlas = Image.new("RGB", (atlas_w, atlas_h), (30, 32, 36))

    uv_map = {}
    for idx, (kind, text, arrow) in enumerate(combos):
        col = idx % cols
        row = idx // cols
        cx0 = col * cell_w + pad_x
        cy0 = row * cell_h + pad_y
        cell = draw_wegweiser_panel_cell(kind, text, arrow, w=panel_w, h=panel_h)
        atlas.paste(cell, (cx0, cy0))
        key = f"{kind}|{text}|{arrow}"
        u0 = cx0 / float(atlas_w)
        u1 = (cx0 + panel_w) / float(atlas_w)
        v_top = 1.0 - cy0 / float(atlas_h)
        v_bot = 1.0 - (cy0 + panel_h) / float(atlas_h)
        uv_map[key] = [round(u0, 6), round(v_bot, 6), round(u1, 6), round(v_top, 6)]

    out_path = os.path.join(TEX_DIR, "wf_wegweiser_atlas.png")
    save_png(atlas, out_path)
    print(f"[tex] wegweiser atlas: {out_path} {atlas_w}x{atlas_h} size={os.path.getsize(out_path)/1024:.1f} KiB cells={len(combos)}")
    return uv_map, atlas.size


# ==============================================================================
# 3. PBR Metal Textures: Galvanized Steel Post + Bare Aluminum Back
# ==============================================================================

def height_to_normal(h, strength=1.4):
    h = h.astype(np.float64)
    dcol = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    drow = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dcol * strength * h.shape[0] / 64.0
    ny = drow * strength * h.shape[0] / 64.0
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln; ny /= ln; nz /= ln
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def generate_galvanized_textures():
    W = 256
    rng = np.random.default_rng(1201)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float64)
    n_pts = 70
    px = rng.uniform(0, W, n_pts)
    py = rng.uniform(0, W, n_pts)
    pv = rng.uniform(-1.0, 1.0, n_pts)
    dmin = np.full((W, W), 1e18, dtype=np.float64)
    val = np.zeros((W, W), dtype=np.float64)
    for i in range(n_pts):
        dx = np.abs(xx - px[i]); dx = np.minimum(dx, W - dx)
        dy = np.abs(yy - py[i]); dy = np.minimum(dy, W - dy)
        d2 = dx * dx + dy * dy
        m = d2 < dmin
        dmin[m] = d2[m]
        val[m] = pv[i]
    seams = np.abs(np.gradient(val, axis=0)) + np.abs(np.gradient(val, axis=1))
    seams = np.clip(seams * 4.0, 0.0, 1.0)
    streak = rng.normal(0.0, 1.0, size=(1, W))
    streak = np.repeat(streak, W, axis=0)
    streak = np.asarray(
        Image.fromarray(np.clip(128 + streak * 30, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)),
        dtype=np.float64,
    ) - 128.0
    streak /= 30.0

    base = 172.0 + val * 16.0 + streak * 6.0 + rng.normal(0.0, 2.2, (W, W)) - seams * 10.0
    diff = np.stack([np.clip(base * 0.99, 0, 255), np.clip(base * 1.00, 0, 255), np.clip(base * 1.035, 0, 255)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff), os.path.join(TEX_DIR, "wf_galv_diff.jpg"), 82)
    hgt = 0.5 + val * 0.12 + streak * 0.08 - seams * 0.22
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt, strength=0.75)), os.path.join(TEX_DIR, "wf_galv_nor.jpg"), 82)
    rough = np.clip(0.44 + val * 0.10 + seams * 0.16 + rng.normal(0.0, 0.02, (W, W)), 0.24, 0.78)
    save_baseline_jpeg(Image.fromarray((rough * 255).astype(np.uint8)), os.path.join(TEX_DIR, "wf_galv_rough.jpg"), 80)


def generate_aluback_textures():
    W = 256
    rng = np.random.default_rng(1202)
    row_noise = rng.normal(0.0, 1.0, size=(W, 1))
    row_noise = np.repeat(row_noise, W, axis=1)
    row_noise = np.asarray(
        Image.fromarray(np.clip(128 + row_noise * 26, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)),
        dtype=np.float64,
    ) - 128.0
    row_noise /= 26.0
    fine = rng.normal(0.0, 1.4, (W, W))
    base = 204.0 + row_noise * 7.0 + fine * 1.2
    diff = np.stack([np.clip(base * 1.00, 0, 255), np.clip(base * 1.005, 0, 255), np.clip(base * 1.015, 0, 255)], axis=-1).astype(np.uint8)
    save_baseline_jpeg(Image.fromarray(diff), os.path.join(TEX_DIR, "wf_aluback_diff.jpg"), 82)
    hgt = 0.5 + row_noise * 0.08 + fine * 0.015
    save_baseline_jpeg(Image.fromarray(height_to_normal(hgt, strength=0.45)), os.path.join(TEX_DIR, "wf_aluback_nor.jpg"), 82)
    rough = np.clip(0.34 + row_noise * 0.06 + rng.normal(0.0, 0.015, (W, W)), 0.22, 0.56)
    save_baseline_jpeg(Image.fromarray((rough * 255).astype(np.uint8)), os.path.join(TEX_DIR, "wf_aluback_rough.jpg"), 80)


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    with open(PLAN_JSON, "r", encoding="utf-8") as f:
        plan = json.load(f)
    street_uv, street_sz = build_street_atlas(plan)
    weg_uv, weg_sz = build_wegweiser_atlas(plan)
    generate_galvanized_textures()
    generate_aluback_textures()

    uv_meta = {
        "street_atlas": "wf_street_atlas.png",
        "street_atlas_size": list(street_sz),
        "wegweiser_atlas": "wf_wegweiser_atlas.png",
        "wegweiser_atlas_size": list(weg_sz),
        "street_uv": {k: v for k, v in sorted(street_uv.items())},
        "wegweiser_uv": {k: v for k, v in sorted(weg_uv.items())},
    }
    out_meta = os.path.join(TEX_DIR, "wf_uv_map.json")
    with open(out_meta, "w", encoding="utf-8") as f:
        json.dump(uv_meta, f, indent=1, ensure_ascii=True)
    print(f"[tex] wrote {out_meta}: street_uv={len(street_uv)} wegweiser_uv={len(weg_uv)}")


if __name__ == "__main__":
    main()
