#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_tram_catenary_textures.py -- Generates compact baseline PNG/JPEG (SOF0 only)
textures for the Baunatal Tram Line 5 Catenary & StVO Crossing Signals GLB:
  - cat_stvo_signs_atlas.png  (512x256 RGBA PNG): StVO Andreaskreuz Z201, yellow Bue box, 50m plate
  - cat_mast_green_diff.jpg   (256x256 SOF0 JPEG): KVG weathered green-grey steel
  - cat_mast_green_nor.jpg    (256x256 SOF0 JPEG): subtle brushed steel normal map
  - cat_galv_diff.jpg         (256x256 SOF0 JPEG): galvanized steel
  - cat_galv_nor.jpg          (256x256 SOF0 JPEG): galvanized normal map
  - cat_plinth_diff.jpg       (256x256 SOF0 JPEG): weathered concrete plinth
  - cat_plinth_nor.jpg        (256x256 SOF0 JPEG): concrete normal map
  - cat_wire_nor.jpg          (64x64 SOF0 JPEG): fine copper wire normal map

Strictly ASCII / English (zero Cyrillic), baseline SOF0 JPEG / PNG only (zero SOF2/WebP).
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

STVO_UVS = {
    # UV rects in OpenGL/glTF convention: (u0, v0, u1, v1) with v=0 bottom, v=1 top
    "andreaskreuz": (0.015, 0.030, 0.455, 0.970),
    "bue_box":      (0.520, 0.530, 0.760, 0.950),
    "dist_50":      (0.790, 0.530, 0.965, 0.950),
    "signal_plate": (0.520, 0.045, 0.965, 0.455),
}


def _load_font(size, bold=True):
    cands = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_centered(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _save_jpeg(im, path, quality=86):
    im.convert("RGB").save(path, format="JPEG", quality=quality, optimize=True, progressive=False)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, f"Progressive SOF2 JPEG in {path}"


def generate_textures():
    paths = {}

    # 1) StVO Signs / Andreaskreuz Atlas (512x256 RGBA PNG)
    W, H = 512, 256
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)

    # Left half [x=0..256, y=0..256]: Andreaskreuz (Zeichen 201)
    # Classic German tram crossing white diagonal cross with red tips, dark edge.
    cx0, cy0 = 0, 0
    cx1, cy1 = 256, 256
    cx, cy = 128, 128
    # Subtle dark rim so white cross reads clearly against light sky/facades
    for col, w, r_arm in [((35, 35, 38, 255), 54, 108), ((248, 248, 245, 255), 44, 104)]:
        for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            x_end = cx + sx * r_arm * 0.72
            y_end = cy + sy * r_arm * 0.72
            dr.line([(cx, cy), (x_end, y_end)], fill=col, width=w)
    # Bold red outer tips on all 4 arms (StVO 201 signature red tips)
    for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        p0 = (cx + sx * 76, cy + sy * 76)
        p1 = (cx + sx * 108, cy + sy * 108)
        dr.line([p0, p1], fill=(212, 26, 26, 255), width=44)
    # Center white hub with subtle dark border ring
    dr.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(242, 242, 240, 255), outline=(40, 40, 44, 255), width=4)

    # Top-right [x=266..400, y=12..122]: Yellow "Bue" tram track box plate
    dr.rectangle([278, 24, 388, 108], fill=(236, 196, 22, 255), outline=(22, 22, 24, 255), width=5)
    _draw_centered(dr, (278, 24, 388, 108), "Bue", _load_font(34), (18, 18, 20, 255))

    # Far top-right [x=404..498, y=24..108]: White "50 m" distance sub-plate (Z201-50)
    dr.rectangle([406, 28, 496, 104], fill=(246, 246, 242, 255), outline=(24, 24, 26, 255), width=5)
    _draw_centered(dr, (406, 28, 496, 104), "50 m", _load_font(28), (18, 18, 20, 255))

    # Bottom-right [x=266..494, y=138..236]: White border plate for signal housing
    dr.rectangle([270, 144, 490, 234], fill=(240, 241, 242, 255), outline=(28, 28, 30, 255), width=5)
    _draw_centered(dr, (270, 144, 490, 234), "TRAM SIGNAL", _load_font(22), (22, 22, 24, 255))

    atlas_path = os.path.join(TEX_DIR, "cat_stvo_signs_atlas.png")
    img.save(atlas_path, format="PNG", optimize=True)
    paths["stvo_atlas"] = atlas_path

    # 2) Weathered KVG Green-Grey Steel Texture (256x256 baseline JPEG diff + normal)
    rng = np.random.default_rng(202612)
    N = 256
    base = np.zeros((N, N, 3), dtype=np.float32)
    # KVG green-grey / slate green RAL-ish (weathered steel)
    base[:, :, 0] = 72.0
    base[:, :, 1] = 98.0
    base[:, :, 2] = 84.0
    # Vertical galvanizing streaks & subtle horizontal weld/weathering bands
    vert = rng.normal(0.0, 5.5, (1, N))
    horiz = np.sin(np.linspace(0, 6 * math.pi, N))[:, None] * 2.5
    grain = rng.normal(0.0, 4.2, (N, N))
    # Fine vertical hot-dip galvanizing spangle
    spangle = np.sin(np.linspace(0, 24 * math.pi, N))[None, :] * 2.2
    mod = vert + horiz + grain + spangle
    base[:, :, 0] += mod * 0.85
    base[:, :, 1] += mod * 1.10
    base[:, :, 2] += mod * 0.90
    # Slight lower grime gradient
    grad = np.linspace(1.06, 0.90, N)[:, None]
    base *= grad[:, :, None]
    diff_green = os.path.join(TEX_DIR, "cat_mast_green_diff.jpg")
    _save_jpeg(Image.fromarray(np.clip(base, 24, 210).astype(np.uint8)), diff_green, quality=86)

    # Brushed/weathered metal normal map (tangent-space +Z blue)
    h_field = rng.normal(0.0, 1.0, (N, N))
    # smooth slightly along y for vertical brushing
    h_field = 0.5 * h_field + 0.5 * np.roll(h_field, 1, axis=0)
    gx = np.roll(h_field, -1, axis=1) - np.roll(h_field, 1, axis=1)
    gy = np.roll(h_field, -1, axis=0) - np.roll(h_field, 1, axis=0)
    nx = -gx * 0.45
    ny = -gy * 0.45
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nor_img = np.stack(
        [(nx / ln * 0.5 + 0.5) * 255.0, (ny / ln * 0.5 + 0.5) * 255.0, (nz / ln * 0.5 + 0.5) * 255.0],
        axis=-1,
    )
    nor_green = os.path.join(TEX_DIR, "cat_mast_green_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(nor_img, 0, 255).astype(np.uint8)), nor_green, quality=84)
    paths["mast_green_diff"] = diff_green
    paths["mast_green_nor"] = nor_green

    # 3) Galvanized Steel (cantilever arms, signal poles, sign backs)
    base_g = np.zeros((N, N, 3), dtype=np.float32)
    base_g[:, :, 0] = 152.0
    base_g[:, :, 1] = 158.0
    base_g[:, :, 2] = 160.0
    mod_g = rng.normal(0.0, 5.5, (1, N)) + rng.normal(0.0, 3.5, (N, N))
    base_g += mod_g[:, :, None]
    diff_galv = os.path.join(TEX_DIR, "cat_galv_diff.jpg")
    _save_jpeg(Image.fromarray(np.clip(base_g, 60, 230).astype(np.uint8)), diff_galv, quality=86)

    hg = rng.normal(0.0, 1.0, (N, N))
    hg = 0.5 * hg + 0.5 * np.roll(hg, 1, axis=0)
    gxg = np.roll(hg, -1, axis=1) - np.roll(hg, 1, axis=1)
    gyg = np.roll(hg, -1, axis=0) - np.roll(hg, 1, axis=0)
    nxg, nyg, nzg = -gxg * 0.35, -gyg * 0.35, np.ones_like(gxg)
    lng = np.sqrt(nxg * nxg + nyg * nyg + nzg * nzg)
    nor_g_img = np.stack(
        [(nxg / lng * 0.5 + 0.5) * 255.0, (nyg / lng * 0.5 + 0.5) * 255.0, (nzg / lng * 0.5 + 0.5) * 255.0],
        axis=-1,
    )
    nor_galv = os.path.join(TEX_DIR, "cat_galv_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(nor_g_img, 0, 255).astype(np.uint8)), nor_galv, quality=84)
    paths["galv_diff"] = diff_galv
    paths["galv_nor"] = nor_galv

    # 4) Weathered Concrete Plinth
    base_c = np.zeros((N, N, 3), dtype=np.float32)
    base_c[:, :, 0] = 134.0
    base_c[:, :, 1] = 134.0
    base_c[:, :, 2] = 130.0
    base_c += rng.normal(0.0, 8.5, (N, N, 1))
    diff_conc = os.path.join(TEX_DIR, "cat_plinth_diff.jpg")
    _save_jpeg(Image.fromarray(np.clip(base_c, 60, 205).astype(np.uint8)), diff_conc, quality=84)

    hc = rng.normal(0.0, 1.4, (N, N))
    hc = 0.25 * (hc + np.roll(hc, 1, axis=0) + np.roll(hc, 1, axis=1) + np.roll(hc, 2, axis=0))
    gxc = np.roll(hc, -1, axis=1) - np.roll(hc, 1, axis=1)
    gyc = np.roll(hc, -1, axis=0) - np.roll(hc, 1, axis=0)
    nxc, nyc, nzc = -gxc * 0.85, -gyc * 0.85, np.ones_like(gxc)
    lnc = np.sqrt(nxc * nxc + nyc * nyc + nzc * nzc)
    nor_c_img = np.stack(
        [(nxc / lnc * 0.5 + 0.5) * 255.0, (nyc / lnc * 0.5 + 0.5) * 255.0, (nzc / lnc * 0.5 + 0.5) * 255.0],
        axis=-1,
    )
    nor_conc = os.path.join(TEX_DIR, "cat_plinth_nor.jpg")
    _save_jpeg(Image.fromarray(np.clip(nor_c_img, 0, 255).astype(np.uint8)), nor_conc, quality=84)
    paths["plinth_diff"] = diff_conc
    paths["plinth_nor"] = nor_conc

    # 5) Tiny neutral wire normal map 64x64
    M = 64
    nw = np.zeros((M, M, 3), dtype=np.uint8)
    nw[:, :, 0] = 128
    nw[:, :, 1] = 128
    nw[:, :, 2] = 255
    nor_wire = os.path.join(TEX_DIR, "cat_wire_nor.jpg")
    _save_jpeg(Image.fromarray(nw), nor_wire, quality=85)
    paths["wire_nor"] = nor_wire

    print("Generated textures:")
    for k, v in paths.items():
        print(f"  {k}: {v} ({os.path.getsize(v)} bytes)")
    return paths


if __name__ == "__main__":
    generate_textures()
