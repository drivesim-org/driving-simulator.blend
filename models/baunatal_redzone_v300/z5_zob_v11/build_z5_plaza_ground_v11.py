#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone Z5 (ZOB v12 Forensic 1:1 Upgrade) - Plaza Ground, Double-Rail Tracks,
Platforms, Rotated (H) Canopy Arches, Segmented Curbs, Umlaufsperre & StVO Signage.

Exports game-ready (strictly <= 3.45 MiB, 0 Draco, 0 WebP, 0 SOF2, 0 Cyrillic):
  1. zob_plaza_ground.glb          - Twin-rail Rillenschiene/Leitschiene double rails,
                                     flush dark sleepers in warm granite ballast, yellow
                                     track balise boxes, high-frequency PBR asphalt,
                                     raised north median curb, north sidewalk strip & 3 StVO signs.
  2. zob_west_bus_shelter.glb      - Center separating divider island with Poly Haven PBR maps.
  3. zob_south_platform_canopy.glb - 90-deg longitudinal (H) arches w/ 16 cm silver rim,
                                     twin 0.28 m steel columns w/ batten plates & dark collars,
                                     waist-high west-face waste bin, plinth-free clear glass
                                     windscreens, 3-segment Kasseler Sonderbord w/ 1 m joints &
                                     deep skirt, segmented granite footpath curb + grime toe,
                                     mossy brick-wall verge, crossing push-buttons, blue sign &
                                     white-red Umlaufsperre barriers.
  4. zob_north_platform_canopy.glb - Matching longitudinal (H) arch at crossing end (broadside to
                                     Kundenzentrum!), 2 yellow push-buttons, blue rectangular
                                     crossing sign, close Umlaufsperre barriers (~1.55 m from arch),
                                     segmented Kasseler Sonderbord & 3D Bue 16/17 signal.

Run under lock:
  flock /tmp/drivesim_blender.lock /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 --python build_z5_plaza_ground_v11.py
"""

import math
import os
import sys
import numpy as np
import bpy
from mathutils import Vector

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
BLEND_ROOT = "/home/user/Documents/driving-simulator.blend"
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
ZOB_V7_DIR = os.path.join(V300_DIR, "zob_v7")
TEX_Z5 = os.path.join(BASE_DIR, "textures")
TEX_V7 = os.path.join(V300_DIR, "textures_zob_v7")
TEX_V9 = os.path.join(ZOB_V7_DIR, "textures_v9")
TEX_OLD = os.path.join(V300_DIR, "textures")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
os.makedirs(EXPORT_DIR, exist_ok=True)

for _p in (REDZONE_DIR, V300_DIR, ZOB_V7_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import ultra_pbr_kit as upk
import z5_hedge_utils as z5h
import baunatal_core_fsb_utils as fsu
from build_baunatal_buildings import ArchBuilder, clear_scene

import build_zob_v9_tracks_ground as tg9
import build_zob_v7_tracks_platforms as v7
import build_zob_v7_plaza_buildings as pb
import zob_v9_layout as lay


# UV rectangles in procedural 512x256 z5_platform_stvo_atlas_v14.png (Blender v=0 bottom)
UV_STVO_BLUE_CROSS = (0.020, 0.54, 0.230, 0.96)
UV_STVO_250_DISC   = (0.260, 0.52, 0.490, 0.98)
UV_STVO_ZUSATZ     = (0.015, 0.04, 0.235, 0.46)
UV_STVO_BLUE_SQ    = (0.260, 0.03, 0.490, 0.48)
UV_STVO_BLUE_CYCLE = (0.530, 0.06, 0.970, 0.94)


def ensure_z5_stvo_atlas_png():
    """Generates a crisp cached 1024x512 baseline PNG atlas for ZOB crossing, StVO 250 + Linienverkehr frei & cycleway signs."""
    from PIL import ImageFont
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    out_path = os.path.join(upk.CACHE_DIR, "z5_platform_stvo_atlas_v15.png")
    if os.path.exists(out_path):
        return out_path

    W, H = 1024, 512
    im = Image.new("RGB", (W, H), (222, 224, 228))
    dr = ImageDraw.Draw(im)

    try:
        f_zus1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        f_zus2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 29)
    except Exception:
        f_zus1 = ImageFont.load_default()
        f_zus2 = f_zus1

    # 1. Top-left (y=8..244, x=8..244): Compact borderless solid royal-blue vertical crossing sign (0.24 x 0.32 m)
    dr.rectangle((8, 8, 244, 244), fill=(14, 70, 168))
    dr.rectangle((76, 66, 176, 186), fill=(244, 246, 250))
    dr.rectangle((94, 82, 158, 138), fill=(16, 58, 138))
    dr.rectangle((102, 90, 150, 114), fill=(242, 245, 248))
    dr.ellipse((100, 144, 116, 160), fill=(24, 28, 36))
    dr.ellipse((136, 144, 152, 160), fill=(24, 28, 36))
    dr.line([(88, 170), (164, 170)], fill=(24, 28, 36), width=6)

    # 2. Top-mid (y=8..244, x=264..500): Round red-ring white StVO Zeichen 250 prohibition disc
    cx, cy, r_out = 382, 126, 115
    dr.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(246, 247, 249), outline=(168, 172, 178), width=3)
    dr.ellipse((cx - 108, cy - 108, cx + 108, cy + 108), fill=(208, 24, 22))
    dr.ellipse((cx - 75, cy - 75, cx + 75, cy + 75), fill=(248, 248, 246))

    # 3. Bottom-left (y=276..492, x=15..240): Crisp readable German StVO 1026-32 "Linienverkehr / frei" Zusatzzeichen!
    dr.rectangle((15, 276, 240, 491), fill=(248, 249, 250), outline=(165, 168, 174), width=3)
    dr.rounded_rectangle((23, 284, 232, 483), radius=12, fill=(249, 250, 251), outline=(22, 24, 28), width=6)
    t1 = "Linienverkehr"
    b1 = dr.textbbox((0, 0), t1, font=f_zus1)
    dr.text((127 - (b1[2] - b1[0]) // 2, 336), t1, fill=(18, 20, 24), font=f_zus1)
    t2 = "frei"
    b2 = dr.textbbox((0, 0), t2, font=f_zus2)
    dr.text((127 - (b2[2] - b2[0]) // 2, 392), t2, fill=(18, 20, 24), font=f_zus2)

    # 4. Bottom-mid (y=266..498, x=266..498): Blue square StVO sign with white inner square
    dr.rectangle((266, 266, 498, 498), fill=(245, 247, 249), outline=(180, 184, 190), width=4)
    dr.rectangle((276, 276, 488, 488), fill=(12, 68, 162))
    dr.rectangle((320, 312, 444, 436), fill=(246, 248, 250))
    dr.rectangle((344, 340, 420, 396), fill=(12, 68, 162))
    dr.rectangle((352, 348, 412, 372), fill=(246, 248, 250))
    dr.ellipse((350, 396, 370, 416), fill=(24, 26, 30))
    dr.ellipse((394, 396, 414, 416), fill=(24, 26, 30))

    # 5. Right half (x=536..1000, y=24..488): German StVO 240/241 royal-blue cycleway + pedestrian sign
    dr.rectangle((536, 24, 1000, 488), fill=(246, 248, 252), outline=(176, 180, 186), width=4)
    dr.rectangle((552, 40, 984, 472), fill=(12, 70, 168))
    dr.rectangle((592, 252, 944, 266), fill=(246, 248, 252))
    dr.ellipse((644, 140, 724, 220), outline=(246, 248, 252), width=11)
    dr.ellipse((808, 140, 888, 220), outline=(246, 248, 252), width=11)
    dr.line([(684, 180), (748, 180), (796, 112), (724, 112), (684, 180)], fill=(246, 248, 252), width=10)
    dr.line([(748, 180), (720, 100)], fill=(246, 248, 252), width=10)
    dr.line([(848, 180), (796, 92), (824, 92)], fill=(246, 248, 252), width=10)
    dr.line([(704, 96), (740, 96)], fill=(246, 248, 252), width=10)
    dr.ellipse((750, 284, 786, 320), fill=(246, 248, 252))
    dr.polygon([(754, 328), (782, 328), (792, 392), (744, 392)], fill=(246, 248, 252))
    dr.line([(756, 336), (726, 384)], fill=(246, 248, 252), width=10)
    dr.line([(780, 336), (810, 384)], fill=(246, 248, 252), width=10)
    dr.line([(758, 390), (740, 448)], fill=(246, 248, 252), width=11)
    dr.line([(778, 390), (798, 448)], fill=(246, 248, 252), width=11)

    im.save(out_path, format="PNG", optimize=True)
    return out_path


def ensure_charcoal_footpath_asphalt_maps():
    """Synthesizes seamless warm weathered charcoal-grey coarse-grain asphalt diffuse & normal
    maps (sRGB ~ (86, 83, 78) with subtle macro aggregate variation, ZERO blue cast!)."""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    diff_path = os.path.join(upk.CACHE_DIR, "z5_footpath_warm_asphalt_v13_1.jpg")
    nor_path = os.path.join(upk.CACHE_DIR, "z5_footpath_warm_asphalt_nor_v13_1.jpg")
    if os.path.exists(diff_path) and os.path.exists(nor_path):
        return diff_path, nor_path

    N = 256
    rng = np.random.default_rng(20260514)
    fine = rng.normal(0.0, 1.0, (N, N)).astype(np.float32)
    med = sum(np.roll(np.roll(rng.normal(0.0, 1.0, (N, N)).astype(np.float32), dx, axis=1), dy, axis=0)
              for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / 3.0
    ky = np.fft.fftfreq(N)[:, None] * N
    kx = np.fft.fftfreq(N)[None, :] * N
    k2 = kx * kx + ky * ky
    spec_w = np.exp(-k2 / 11.0) * (k2 > 0)
    phase = rng.uniform(0.0, 2.0 * np.pi, (N, N))
    broad = np.real(np.fft.ifft2(spec_w * (np.cos(phase) + 1j * np.sin(phase)))).astype(np.float32)
    broad = (broad - broad.mean()) / max(1e-6, broad.std())

    chips_hi = (rng.random((N, N)) > 0.91).astype(np.float32) * 15.0
    chips_lo = (rng.random((N, N)) < 0.08).astype(np.float32) * (-12.0)
    h_field = 0.50 * fine + 0.32 * med + 0.34 * broad + 0.05 * (chips_hi + chips_lo)

    val = h_field * 7.6 + chips_hi * 0.55 + chips_lo * 0.45
    val = val - val.mean()
    rgb = np.zeros((N, N, 3), dtype=np.float32)
    rgb[:, :, 0] = np.clip(86.2 + val * 1.04 + broad * 3.0, 50, 136)
    rgb[:, :, 1] = np.clip(83.1 + val * 1.00 + broad * 2.7, 48, 132)
    rgb[:, :, 2] = np.clip(78.0 + val * 0.94 + broad * 2.2, 44, 125)
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(
        diff_path, format="JPEG", quality=88, progressive=False, optimize=True
    )

    dh_dx = (np.roll(h_field, -1, axis=1) - np.roll(h_field, 1, axis=1)) * 0.55
    dh_dy = (np.roll(h_field, -1, axis=0) - np.roll(h_field, 1, axis=0)) * 0.55
    nx = -dh_dx
    ny = dh_dy
    nz = np.ones_like(h_field)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nor = np.zeros((N, N, 3), dtype=np.uint8)
    nor[:, :, 0] = np.clip((nx * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    nor[:, :, 1] = np.clip((ny * inv_l * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    nor[:, :, 2] = np.clip((nz * inv_l * 0.5 + 0.5) * 255.0, 128, 255).astype(np.uint8)
    Image.fromarray(nor, mode="RGB").save(
        nor_path, format="JPEG", quality=86, progressive=False, optimize=True
    )
    return diff_path, nor_path


def ensure_dfi_amber_emissive_maps():
    """Creates crisp 512x352 royal-blue NVV/KVG center-island DFI face panel with sharp TrueType
    white station header ('Baunatal Stadtmitte') + readable glowing yellow/amber LED departure rows!"""
    from PIL import ImageFont
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    base_out = os.path.join(upk.CACHE_DIR, "z5_dfi_panel_v15.png")
    emis_out = os.path.join(upk.CACHE_DIR, "z5_dfi_amber_emissive_v15.png")
    if os.path.exists(base_out) and os.path.exists(emis_out):
        return base_out, emis_out

    W, H = 512, 352
    im_b = Image.new("RGB", (W, H), (14, 58, 148))
    im_e = Image.new("RGB", (W, H), (0, 0, 0))
    db = ImageDraw.Draw(im_b)
    de = ImageDraw.Draw(im_e)

    try:
        f_top = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 27)
        f_col = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        f_led = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 25)
        f_bot = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    except Exception:
        f_top = ImageFont.load_default()
        f_col = f_top
        f_led = f_top
        f_bot = f_top

    # 1. Crisp white top station header strip ("Baunatal Stadtmitte", 1:1 09_south_platform_wikimedia_fullres.png!)
    db.rectangle((10, 8, W - 11, 58), fill=(244, 247, 252), outline=(170, 182, 204), width=2)
    db.polygon([(20, 36), (44, 20), (44, 30), (62, 30), (62, 38), (38, 38)], fill=(12, 152, 168))
    db.text((76, 17), "Baunatal Stadtmitte", fill=(14, 44, 116), font=f_top)

    # 2. Recessed pitch-dark LED matrix window (y = 66 .. 282) with high-contrast amber/yellow destination lines
    db.rectangle((12, 66, W - 13, 282), fill=(10, 12, 16), outline=(36, 68, 128), width=3)
    db.rectangle((16, 70, W - 17, 94), fill=(20, 32, 58))
    db.text((24, 74), "Linie   Ziel                          Abfahrt", fill=(216, 226, 242), font=f_col)
    rows = [
        (106, " 5   Kassel Holl. Str.     3 Min"),
        (158, "61   Grossenritte          7 Min"),
        (210, " 5   Baunatal Gro.        13 Min"),
        (250, "64   Hertingshausen       18 Min"),
    ]
    for ry, txt in rows:
        db.text((20, ry), txt, fill=(255, 192, 32), font=f_led)
        de.text((20, ry), txt, fill=(255, 176, 22), font=f_led)

    # 3. Royal-blue NVV lower housing band (y = 286 .. 346)
    db.text((24, 304), "NVV", fill=(238, 244, 252), font=f_bot)
    db.polygon([(84, 316), (118, 316), (108, 306), (126, 316), (108, 326), (118, 316)], fill=(38, 204, 212))
    db.text((W - 92, 304), "KVG", fill=(220, 232, 248), font=f_bot)

    arr_b = np.asarray(im_b, dtype=np.float32).copy()
    arr_e = np.asarray(im_e, dtype=np.float32).copy()
    grid_mask = np.ones((H, W), dtype=np.float32)
    grid_mask[98:280:3, :] = 0.78
    grid_mask[:, 16:W-16:3] *= 0.84
    for c in range(3):
        arr_e[:, :, c] *= grid_mask
        arr_b[98:280, :, c] = np.maximum(arr_b[98:280, :, c] * grid_mask[98:280, :], arr_e[98:280, :, c])

    Image.fromarray(np.clip(arr_b, 0, 255).astype(np.uint8), mode="RGB").save(base_out, format="PNG", optimize=True)
    Image.fromarray(np.clip(arr_e, 0, 255).astype(np.uint8), mode="RGB").save(emis_out, format="PNG", optimize=True)
    return base_out, emis_out


def ensure_overhead_dfi_amber_maps():
    """Creates crisp 512x160 horizontal dark-matrix LED base + dedicated amber LED emission mask
    for the compact 1.10 x 0.34 x 0.18 m under-canopy overhead DFI box."""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    base_out = os.path.join(upk.CACHE_DIR, "z5_overhead_dfi_base_v13_1.png")
    emis_out = os.path.join(upk.CACHE_DIR, "z5_overhead_dfi_emis_v13_1.png")
    if os.path.exists(base_out) and os.path.exists(emis_out):
        return base_out, emis_out

    from PIL import ImageFont
    W, H = 512, 160
    im_b = Image.new("RGB", (W, H), (36, 38, 37))
    im_e = Image.new("RGB", (W, H), (0, 0, 0))
    db = ImageDraw.Draw(im_b)
    de = ImageDraw.Draw(im_e)

    # Recessed pitch-dark LED matrix cavity + subtle top legend bar
    db.rectangle((10, 10, W - 11, H - 11), fill=(12, 13, 16), outline=(58, 60, 58), width=2)
    db.rectangle((14, 14, W - 15, 36), fill=(22, 34, 56))
    try:
        f_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        f_led = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 25)
    except Exception:
        f_hdr = ImageFont.load_default()
        f_led = f_hdr

    db.text((22, 17), "Linie   Ziel                          Abfahrt", fill=(222, 228, 236), font=f_hdr)
    rows = [
        (48,  " 5   Kassel Holl. Str.     3 Min"),
        (84,  "61   Grossenritte Bhf      7 Min"),
        (118, " 5   Baunatal Gro.        13 Min"),
    ]
    for ry, txt in rows:
        db.text((20, ry), txt, fill=(255, 178, 28), font=f_led)
        de.text((20, ry), txt, fill=(255, 168, 20), font=f_led)

    # Subtle 2px LED dot-matrix grid modulation for authentic close-up realism
    arr_b = np.asarray(im_b, dtype=np.float32).copy()
    arr_e = np.asarray(im_e, dtype=np.float32).copy()
    grid_mask = np.ones((H, W), dtype=np.float32)
    grid_mask[38:H-12:3, :] = 0.72
    grid_mask[:, 14:W-14:3] *= 0.80
    for c in range(3):
        arr_e[:, :, c] *= grid_mask
        arr_b[38:H-12, :, c] = np.maximum(arr_b[38:H-12, :, c] * grid_mask[38:H-12, :], arr_e[38:H-12, :, c])

    Image.fromarray(np.clip(arr_b, 0, 255).astype(np.uint8), mode="RGB").save(base_out, format="PNG", optimize=True)
    Image.fromarray(np.clip(arr_e, 0, 255).astype(np.uint8), mode="RGB").save(emis_out, format="PNG", optimize=True)
    return base_out, emis_out


def make_overhead_dfi_amber_mat(name, emission_str=3.1):
    """Builds glTF-exportable horizontal dark-matrix DFI material with glowing amber LED rows."""
    base_p, emis_p = ensure_overhead_dfi_amber_maps()
    mat = tg9.make_packed_img_mat(name, base_p, roughness=0.22, metallic=0.05, spec=0.48)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and os.path.isfile(emis_p) and "Emission Color" in bsdf.inputs:
        img_e = bpy.data.images.load(emis_p, check_existing=True)
        try:
            img_e.pack()
        except Exception:
            pass
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.image = img_e
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_str
    return mat


def make_dfi_amber_glow_mat(name, emission_str=2.6):
    """Builds a glTF-exportable DFI material with crisp blue NVV base + glowing amber-orange LEDs."""
    base_p, emis_p = ensure_dfi_amber_emissive_maps()
    mat = tg9.make_packed_img_mat(name, base_p, roughness=0.26, metallic=0.04, spec=0.45)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and os.path.isfile(emis_p) and "Emission Color" in bsdf.inputs:
        img_e = bpy.data.images.load(emis_p, check_existing=True)
        try:
            img_e.pack()
        except Exception:
            pass
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.image = img_e
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_str
    return mat


def ensure_sandy_grit_jpg():
    """Creates a warm sandy-ochre fine grit/sand texture sRGB ~ (168, 146, 108) for wx=707.0."""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    out_path = os.path.join(upk.CACHE_DIR, "z5_track_sand_ochre_v13.jpg")
    if os.path.exists(out_path):
        return out_path
    N = 128
    rng = np.random.default_rng(7072026)
    g1 = rng.normal(0.0, 8.5, (N, N)).astype(np.float32)
    g2 = sum(np.roll(np.roll(rng.normal(0.0, 5.0, (N, N)).astype(np.float32), dx, 1), dy, 0)
             for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / 3.0
    v = g1 + g2
    v -= v.mean()
    rgb = np.zeros((N, N, 3), dtype=np.float32)
    rgb[:, :, 0] = np.clip(168.0 + v * 1.05, 118, 214)
    rgb[:, :, 1] = np.clip(146.0 + v * 0.95, 100, 190)
    rgb[:, :, 2] = np.clip(108.0 + v * 0.82, 68, 148)
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(
        out_path, format="JPEG", quality=85, progressive=False, optimize=True
    )
    return out_path


def ensure_warm_concrete_jpg(filename, target_srgb=(168, 163, 152), with_slab_joints=False):
    """Creates a clean fine-grained precast concrete diffuse map at exact target sRGB (zero blue cast!)."""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    out_path = os.path.join(upk.CACHE_DIR, filename)
    if os.path.exists(out_path):
        return out_path
    N = 256
    rng = np.random.default_rng(sum(target_srgb) * 97 + (13 if with_slab_joints else 7))
    fine = rng.normal(0.0, 4.2, (N, N)).astype(np.float32)
    med = sum(np.roll(np.roll(rng.normal(0.0, 3.0, (N, N)).astype(np.float32), dx, 1), dy, 0)
              for dx in (-1, 0, 1) for dy in (-1, 0, 1)) / 3.0
    v = fine + med
    v -= v.mean()
    rgb = np.zeros((N, N, 3), dtype=np.float32)
    rgb[:, :, 0] = np.clip(target_srgb[0] + v, 80, 235)
    rgb[:, :, 1] = np.clip(target_srgb[1] + v * 0.98, 80, 235)
    rgb[:, :, 2] = np.clip(target_srgb[2] + v * 0.95, 75, 230)
    if with_slab_joints:
        # Crisp subtle 50x50cm paver joints at 0 and N//2
        for idx in (0, 1, N // 2, N // 2 + 1):
            rgb[idx, :, :] *= 0.80
            rgb[:, idx, :] *= 0.80
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(
        out_path, format="JPEG", quality=86, progressive=False, optimize=True
    )
    return out_path


def ensure_warm_ballast_jpg():
    """Creates a high-contrast angular crushed grey-brown granite railway ballast (Schotteroberbau) JPEG."""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    out_path = os.path.join(upk.CACHE_DIR, "z5_crushed_granite_ballast_v13_1.jpg")
    if os.path.exists(out_path):
        return out_path
    src = os.path.join(TEX_V7, "zob_granite_ballast_base.jpg")
    im = Image.open(src).convert("RGB")
    if max(im.size) > 384:
        im = im.resize((384, 384), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    # Boost local stone-crevice contrast so individual angular crushed granite stones pop crisply
    lum = 0.30 * arr[:, :, 0] + 0.59 * arr[:, :, 1] + 0.11 * arr[:, :, 2]
    blur = sum(np.roll(np.roll(lum, dx, axis=1), dy, axis=0) for dx in (-2, 0, 2) for dy in (-2, 0, 2)) / 9.0
    detail = (lum - blur)[:, :, None] * 0.65
    arr = arr + detail
    arr[:, :, 0] = np.clip((arr[:, :, 0] - 118.0) * 1.24 + 124.0, 18, 238)
    arr[:, :, 1] = np.clip((arr[:, :, 1] - 118.0) * 1.22 + 116.0, 16, 230)
    arr[:, :, 2] = np.clip((arr[:, :, 2] - 118.0) * 1.18 + 105.0, 14, 218)
    Image.fromarray(arr.astype(np.uint8), mode="RGB").save(
        out_path, format="JPEG", quality=85, progressive=False, optimize=True
    )
    return out_path


def ensure_weathered_sleeper_jpg():
    """Creates a 128x128 dark weathered concrete/timber railway sleeper (Schwelle) diffuse map."""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    out_path = os.path.join(upk.CACHE_DIR, "z5_weathered_sleeper_v13_1.jpg")
    if os.path.exists(out_path):
        return out_path
    N = 128
    rng = np.random.default_rng(20261301)
    streak = np.repeat(rng.normal(0.0, 5.5, (1, N)).astype(np.float32), N, axis=0)
    streak = sum(np.roll(streak, dy, axis=0) for dy in (-1, 0, 1)) / 3.0
    fine = rng.normal(0.0, 4.2, (N, N)).astype(np.float32)
    v = streak * 0.7 + fine * 0.6
    v -= v.mean()
    rgb = np.zeros((N, N, 3), dtype=np.float32)
    rgb[:, :, 0] = np.clip(78.0 + v * 1.05, 36, 126)
    rgb[:, :, 1] = np.clip(71.0 + v * 0.98, 32, 116)
    rgb[:, :, 2] = np.clip(62.0 + v * 0.90, 28, 104)
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(
        out_path, format="JPEG", quality=84, progressive=False, optimize=True
    )
    return out_path


def ensure_kasseler_sonderbord_maps():
    """Synthesizes a dedicated 512x256 baseline JPEG diffuse + normal map pair for the precast
    off-white Kasseler Sonderbord bus-docking kerb (6.0 m repeat = six 1.0 m stones; Blender v=0
    at gutter toe -> v=1.0 at inner top lip):
      - Bright weathered off-white concrete sRGB ~ (216, 215, 210)
      - 8 fine longitudinal tactile ribs across top 10 cm lip (v = 0.76..1.00)
      - Realistic dark-grey/black horizontal bus-tire rubber scuff streaks along lower concave
        wheel-guidance curve (v = 0.14..0.54) + weathered gutter splash grime at toe (v = 0.00..0.14)
      - Crisp 1.0 m dark vertical expansion joints every 1/6 width!
    """
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    diff_path = os.path.join(upk.CACHE_DIR, "z5_kasseler_sonderbord_v14.jpg")
    nor_path = os.path.join(upk.CACHE_DIR, "z5_kasseler_sonderbord_nor_v14.jpg")
    if os.path.exists(diff_path) and os.path.exists(nor_path):
        return diff_path, nor_path

    W, H = 512, 256
    rng = np.random.default_rng(20261403)
    # Note: image row y=0 is top (Blender v=1.0 = inner top lip), row y=H-1 is bottom (Blender v=0.0 = gutter toe)
    v_coord = np.linspace(1.0, 0.0, H, dtype=np.float32)[:, None]
    u_coord = np.linspace(0.0, 6.0, W, endpoint=False, dtype=np.float32)[None, :]

    fine = rng.normal(0.0, 4.2, (H, W)).astype(np.float32)
    med = sum(np.roll(np.roll(rng.normal(0.0, 3.4, (H, W)).astype(np.float32), dx, 1), dy, 0)
              for dx in (-2, 0, 2) for dy in (-1, 0, 1)) / 3.0
    grain = fine * 0.65 + med * 0.55
    grain -= grain.mean()

    r = np.full((H, W), 217.0, dtype=np.float32) + grain
    g = np.full((H, W), 216.0, dtype=np.float32) + grain * 0.99
    b = np.full((H, W), 210.5, dtype=np.float32) + grain * 0.96
    h_map = grain * 0.08

    # 1. Fine longitudinal tactile ribs on top 10 cm lip (v = 0.77..0.985)
    in_ribs = (v_coord >= 0.775) & (v_coord <= 0.985)
    rib_phase = (v_coord - 0.775) / (0.985 - 0.775) * (8.0 * 2.0 * np.pi)
    rib_wave = np.sin(rib_phase) * in_ribs.astype(np.float32)
    r += rib_wave * 9.5
    g += rib_wave * 9.4
    b += rib_wave * 9.0
    h_map += rib_wave * 1.45

    # Subtle bright highlight on rounded nose (v = 0.64..0.76) and soft concave shadow tint (v = 0.46..0.64)
    nose_boost = np.exp(-((v_coord - 0.71) / 0.055) ** 2) * 5.0
    conc_shade = np.exp(-((v_coord - 0.54) / 0.09) ** 2) * (-7.0)
    r += nose_boost + conc_shade
    g += nose_boost + conc_shade
    b += (nose_boost + conc_shade) * 0.96

    # 2. Realistic horizontal dark-grey/black bus-tire rubber scuff streaks along lower concave face (v = 0.14..0.52)
    scuff_acc = np.zeros((H, W), dtype=np.float32)
    scuff_specs = [
        # (u_center_m, u_half_len_m, v_center, v_sigma, strength)
        (0.58, 0.42, 0.29, 0.042, 0.76),
        (0.72, 0.30, 0.36, 0.026, 0.62),
        (1.45, 0.36, 0.25, 0.038, 0.34),
        (2.35, 0.48, 0.31, 0.046, 0.82),
        (2.50, 0.26, 0.22, 0.028, 0.58),
        (3.62, 0.44, 0.28, 0.040, 0.48),
        (4.42, 0.52, 0.33, 0.045, 0.79),
        (4.58, 0.32, 0.24, 0.028, 0.64),
        (5.38, 0.40, 0.27, 0.036, 0.42),
    ]
    row_jitter = rng.normal(0.0, 1.0, (H, 1)).astype(np.float32)
    row_stripes = 0.62 + 0.38 * np.sin(v_coord * 175.0 + row_jitter * 0.6)
    for uc_m, ul_m, vc, vs, st in scuff_specs:
        du = np.minimum(np.abs(u_coord - uc_m), 6.0 - np.abs(u_coord - uc_m))
        u_env = np.clip(1.0 - (du / ul_m) ** 2.2, 0.0, 1.0)
        v_env = np.exp(-0.5 * ((v_coord - vc) / vs) ** 2)
        scuff_acc = np.maximum(scuff_acc, st * u_env * v_env * row_stripes)

    # Continuous subtle tire-zone greying along v = 0.16..0.44 + lower gutter splash grime (v = 0.00..0.15)
    tire_band = np.exp(-0.5 * ((v_coord - 0.27) / 0.11) ** 2) * (0.11 + 0.05 * np.sin(u_coord * 2.1))
    toe_grime = np.clip((0.155 - v_coord) / 0.155, 0.0, 1.0) ** 1.35 * 0.58
    dark_tot = np.clip(scuff_acc * 0.76 + tire_band + toe_grime, 0.0, 0.84)

    r = r * (1.0 - dark_tot) + 36.0 * dark_tot
    g = g * (1.0 - dark_tot) + 36.0 * dark_tot
    b = b * (1.0 - dark_tot) + 35.0 * dark_tot

    # 3. Crisp 1.0 m dark vertical expansion joints at u = 0, 1, 2, 3, 4, 5 m
    for k_j in range(6):
        jx = int(round(k_j * W / 6.0)) % W
        for dx_j, mul, dh_j in [(-2, 1.03, 0.3), (-1, 0.58, -1.6), (0, 0.30, -3.2), (1, 0.55, -1.6), (2, 1.03, 0.3)]:
            col = (jx + dx_j) % W
            r[:, col] *= mul
            g[:, col] *= mul
            b[:, col] *= mul
            h_map[:, col] += dh_j

    rgb = np.stack([np.clip(r, 22, 245), np.clip(g, 22, 244), np.clip(b, 20, 238)], axis=-1).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(diff_path, format="JPEG", quality=88, progressive=False, optimize=True)

    dh_dx = (np.roll(h_map, -1, axis=1) - np.roll(h_map, 1, axis=1)) * 0.65
    dh_dy = (np.roll(h_map, -1, axis=0) - np.roll(h_map, 1, axis=0)) * 0.75
    nx, ny = -dh_dx, dh_dy
    nz = np.ones_like(h_map)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nor = np.stack([
        np.clip((nx * inv_l * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((ny * inv_l * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz * inv_l * 0.5 + 0.5) * 255.0, 128, 255),
    ], axis=-1).astype(np.uint8)
    Image.fromarray(nor, mode="RGB").save(nor_path, format="JPEG", quality=85, progressive=False, optimize=True)
    return diff_path, nor_path


def ensure_earthy_moss_verge_maps():
    """Synthesizes natural warm earthy-moss, damp soil & low wild-grass verge diffuse + normal maps
    at exact target sRGB ~ (82, 92, 52) — ZERO neon and ZERO blue-teal tint!"""
    os.makedirs(upk.CACHE_DIR, exist_ok=True)
    diff_path = os.path.join(upk.CACHE_DIR, "z5_earthy_moss_verge_v14.jpg")
    nor_path = os.path.join(upk.CACHE_DIR, "z5_earthy_moss_verge_nor_v14.jpg")
    if os.path.exists(diff_path) and os.path.exists(nor_path):
        return diff_path, nor_path

    N = 256
    rng = np.random.default_rng(20261404)
    fine = rng.normal(0.0, 1.0, (N, N)).astype(np.float32)
    clump = sum(np.roll(np.roll(rng.normal(0.0, 1.0, (N, N)).astype(np.float32), dx, 1), dy, 0)
                for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2)) / 5.0
    ky = np.fft.fftfreq(N)[:, None] * N
    kx = np.fft.fftfreq(N)[None, :] * N
    k2 = kx * kx + ky * ky
    phase = rng.uniform(0.0, 2.0 * np.pi, (N, N))
    patch = np.real(np.fft.ifft2(np.exp(-k2 / 18.0) * (k2 > 0) * (np.cos(phase) + 1j * np.sin(phase)))).astype(np.float32)
    patch = (patch - patch.mean()) / max(1e-6, patch.std())

    # Blend between warm brown damp soil patches (~ 88, 76, 52) and natural olive-green moss/grass (~ 79, 98, 51)
    moss_fac = np.clip(0.62 + 0.28 * patch + 0.12 * clump, 0.0, 1.0)
    straw = (rng.random((N, N)) > 0.94).astype(np.float32)
    r = (1.0 - moss_fac) * 87.0 + moss_fac * 79.0 + fine * 6.5 + straw * 22.0
    g = (1.0 - moss_fac) * 75.0 + moss_fac * 99.5 + fine * 7.0 + straw * 18.0
    b = (1.0 - moss_fac) * 53.0 + moss_fac * 50.5 + fine * 4.5 + straw * 8.0

    rgb = np.stack([np.clip(r, 38, 148), np.clip(g, 42, 158), np.clip(b, 24, 102)], axis=-1).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(diff_path, format="JPEG", quality=86, progressive=False, optimize=True)

    h_f = 0.55 * fine + 0.45 * clump + 0.35 * patch
    dh_dx = (np.roll(h_f, -1, axis=1) - np.roll(h_f, 1, axis=1)) * 0.65
    dh_dy = (np.roll(h_f, -1, axis=0) - np.roll(h_f, 1, axis=0)) * 0.65
    nx, ny = -dh_dx, dh_dy
    nz = np.ones_like(h_f)
    inv_l = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nor = np.stack([
        np.clip((nx * inv_l * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((ny * inv_l * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz * inv_l * 0.5 + 0.5) * 255.0, 128, 255),
    ], axis=-1).astype(np.uint8)
    Image.fromarray(nor, mode="RGB").save(nor_path, format="JPEG", quality=84, progressive=False, optimize=True)
    return diff_path, nor_path


def _export_compacted_glb(ab, mats, obj_name, stem, max_mib=3.38, max_opaque=512, jpeg_q=80):
    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)

    blend_path = os.path.join(EXPORT_DIR, f"{stem}.blend")
    raw_glb = os.path.join(EXPORT_DIR, f"{stem}_raw.glb")
    final_glb = os.path.join(LANDMARKS_DIR, f"{stem}.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    orig_b, comp_b = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=max_mib, max_opaque_side=max_opaque, max_alpha_side=1024, jpeg_quality=jpeg_q,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(
        f"[Z5 {stem:26s} V12] {tris:,} tris | {rep['size_mib']:.3f} MiB "
        f"(raw {orig_b/1048576:.2f} MiB) | imgs={rep['image_count']} | ok={ok} errs={rep['errors']}"
    )
    assert ok, f"Hard gate failure for {stem}: {rep['errors']}"
    return tris, rep["size_mib"]


# ==============================================================================
# UPGRADED PBR MATERIALS (NON-PLASTIC ASPHALT, WARM BALLAST, GRANITE CURBS)
# ==============================================================================
def _upgrade_ground_mats_polyhaven(mats, M):
    """Upgrades ground/ballast/curb/verge/rail materials to forensic 1:1 photo reality."""
    asp_diff, asp_nor = ensure_charcoal_footpath_asphalt_maps()
    # Neutral charcoal road asphalt (slightly darker than footpath, ZERO blue tint, ZERO white line!)
    mats[M["ASPHALT_RD"]] = pb.make_pbr_mat(
        "ZobGroundV12_AsphaltRoad",
        diff_path=asp_diff,
        nor_path=asp_nor,
        tint=(0.86, 0.86, 0.86),
        roughness=0.91,
        spec=0.10,
        normal_str=0.80,
    )
    M["FOOTPATH_ASP"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_FootpathCharcoalAsphalt",
            diff_path=asp_diff,
            nor_path=asp_nor,
            roughness=0.93,
            spec=0.08,
            normal_str=0.72,
        )
    )
    M["LAYBY_DARK"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_LaybyDarkPaver",
            diff_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver.jpg"),
            nor_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
            tint=(0.56, 0.56, 0.55),
            roughness=0.88,
            spec=0.12,
            normal_str=0.78,
        )
    )
    mats[M["H_PAVER"]] = pb.make_pbr_mat(
        "ZobGroundV12_HerringboneGrey",
        diff_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver.jpg"),
        nor_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
        roughness=0.84,
        spec=0.16,
        normal_str=0.75,
    )
    mats[M["GRANITE_CURB"]] = upk.make_polyhaven_pbr_mat(
        "ZobGroundV12_GraniteCurbPH",
        "granite_tile_02_diff.jpg",
        "granite_tile_02_nor.jpg",
        tint=(1.42, 1.56, 1.62),
        roughness=0.82,
        normal_strength=0.78,
        max_dim=384,
    )
    mats[M["GRASS_VERGE"]] = upk.make_polyhaven_pbr_mat(
        "ZobGroundV12_GrassVergePH",
        "park_grass_diff.jpg",
        "park_grass_nor.jpg",
        tint=(0.84, 0.96, 0.78),
        roughness=0.94,
        normal_strength=0.72,
        max_dim=384,
    )
    mats[M["PLAT_SLAB"]] = upk.make_polyhaven_pbr_mat(
        "ZobGroundV12_PlatSlabPH",
        "precast_stone_paving_diff.jpg",
        "precast_stone_paving_nor.jpg",
        "concrete_wall_006_rough.jpg",
        tint=(1.04, 1.05, 1.02),
        roughness=0.87,
        normal_strength=0.85,
        max_dim=384,
    )
    mats[M["TAXI_PAVER"]] = upk.make_polyhaven_pbr_mat(
        "ZobGroundV12_TaxiPaverPH",
        "cobblestone_02_diff.jpg",
        "cobblestone_02_nor.jpg",
        tint=(0.88, 0.88, 0.86),
        roughness=0.85,
        normal_strength=0.78,
        max_dim=384,
    )
    mats[M["BALLAST"]] = pb.make_pbr_mat(
        "ZobGroundV12_WarmBallast",
        diff_path=ensure_warm_ballast_jpg(),
        nor_path=upk.get_pbr_texture_path("cobblestone_02_nor.jpg", max_dim=384),
        roughness=0.95,
        spec=0.09,
        normal_str=1.22,
    )
    # Unmistakable Vignoles rail contrast (bright polished steel running head + dark rusty iron-brown web/foot)
    mats[M["RAIL_STEEL"]] = pb.make_pbr_mat(
        "ZobGroundV12_RailHeadBrightSteel", color=(0.80, 0.82, 0.84), roughness=0.20, metallic=0.92, spec=0.60
    )
    mats[M["RAIL_RUST"]] = pb.make_pbr_mat(
        "ZobGroundV12_RailWebRustBrown", color=(0.135, 0.072, 0.044), roughness=0.85, metallic=0.24, spec=0.14
    )
    mats[M["GROOVE_DK"]] = pb.make_pbr_mat(
        "ZobGroundV12_FlangewayPitchDark", color=(0.015, 0.015, 0.018), roughness=0.96, spec=0.02
    )
    if "DFI_PANEL" in M:
        mats[M["DFI_PANEL"]] = make_dfi_amber_glow_mat("ZobGroundV12_DfiPanelGlow", emission_str=3.4)
    M["POST_DFI_LED"] = len(mats)
    mats.append(make_overhead_dfi_amber_mat("ZobGroundV15_PostDfiAmberLED", emission_str=3.6))
    if "SLEEPER" in M:
        mats[M["SLEEPER"]] = pb.make_pbr_mat(
            "ZobGroundV12_DarkSleeper",
            diff_path=ensure_weathered_sleeper_jpg(),
            nor_path=upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=256),
            roughness=0.91,
            spec=0.09,
            normal_str=0.65,
        )
    if "TIMBER_SW" in M:
        mats[M["TIMBER_SW"]] = pb.make_pbr_mat(
            "ZobGroundV12_SwitchTimber", color=(0.15, 0.125, 0.10), roughness=0.92, spec=0.08
        )
    if "CONC_DARK" in M:
        mats[M["CONC_DARK"]] = pb.make_pbr_mat(
            "ZobGroundV12_ConcJointDark", color=(0.14, 0.14, 0.13), roughness=0.92, spec=0.10
        )
    M["LIGHT_CURB"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_LightConcreteCurb",
            diff_path=ensure_warm_concrete_jpg("z5_light_concrete_curb_v13.jpg", (180, 177, 170), False),
            nor_path=upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=256),
            roughness=0.82,
            spec=0.12,
            normal_str=0.55,
        )
    )
    # Comment #45: Weathered brownish-grey precast concrete Kabelkanal slabs between Gleis 1 rails (roughness=0.92!)
    M["KABELKANAL_CONC"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV16_WeatheredKabelkanal",
            diff_path=ensure_warm_concrete_jpg("z5_weathered_kabelkanal_v17.jpg", (158, 148, 134), True),
            nor_path=upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=256),
            roughness=0.92,
            spec=0.07,
            normal_str=0.75,
        )
    )
    # Comment #39: 2.1 m wide light warm-grey/beige paved bus-bay apron strip sRGB ~ (168, 163, 152)
    M["WARM_APRON"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_BusBayWarmApron",
            diff_path=ensure_warm_concrete_jpg("z5_warm_beige_apron_v13.jpg", (168, 163, 152), True),
            nor_path=upk.get_pbr_texture_path("precast_stone_paving_nor.jpg", max_dim=384),
            roughness=0.86,
            spec=0.11,
            normal_str=0.65,
        )
    )
    # Comment #33: 1.8 x 1.3 m warm sandy-ochre fine grit/sand patch sRGB ~ (168, 146, 108)
    M["SAND_PATCH"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_TrackSandPatch",
            diff_path=ensure_sandy_grit_jpg(),
            roughness=0.95,
            spec=0.06,
        )
    )
    M["GULLY_GRATE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_GullyGrate", upk.ensure_gully_grate_jpg(), roughness=0.66, metallic=0.45, spec=0.35
        )
    )
    M["CAT_ROD"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_CatenaryDropperGalv", color=(0.58, 0.61, 0.65), roughness=0.38, metallic=0.62, spec=0.48
        )
    )
    M["TRACK_BALISE_YEL"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_TrackBaliseYellow", color=(0.95, 0.75, 0.05), roughness=0.34, spec=0.38
        )
    )
    M["BIN_BLUE"] = len(mats)
    mats.append(
        pb.make_pbr_mat("ZobGroundV12_RecycleBinBlue", color=(0.06, 0.25, 0.58), roughness=0.42, spec=0.34)
    )
    M["BIN_GREEN"] = len(mats)
    mats.append(
        pb.make_pbr_mat("ZobGroundV12_RecycleBinGreen", color=(0.11, 0.34, 0.14), roughness=0.44, spec=0.32)
    )
    M["STVO_SIGNS"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV12_StvoSigns", diff_path=ensure_z5_stvo_atlas_png(), roughness=0.34, spec=0.42
        )
    )
    moss_diff, moss_nor = ensure_earthy_moss_verge_maps()
    M["MOSS_VERGE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV14_EarthyMossVerge",
            diff_path=moss_diff,
            nor_path=moss_nor,
            roughness=0.95,
            spec=0.06,
            normal_str=0.80,
        )
    )
    M["GUTTER_EDGE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV14_StoneGutterEdge",
            diff_path=ensure_warm_concrete_jpg("z5_dark_gutter_stone_v14.jpg", (72, 70, 66), True),
            nor_path=upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=256),
            roughness=0.90,
            spec=0.09,
            normal_str=0.58,
        )
    )
    M["HEDGE_CORE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            "ZobGroundV14_ShrubCoreSoil",
            diff_path=moss_diff,
            nor_path=moss_nor,
            tint=(0.48, 0.50, 0.42),
            roughness=0.96,
            spec=0.04,
            normal_str=0.65,
        )
    )
    M["HEDGE_LEAF"] = len(mats)
    mats.append(
        upk.make_organic_hedge_foliage_mat("ZobGroundV14_ShrubLeafMask", tint=(0.84, 0.94, 0.76))
    )


def _upgrade_platform_mats_v12(mats, M, prefix):
    """Upgrades tram platform canopy, curb & deck materials to 1:1 photo reality."""
    # DB 703 dark warm anthracite/bronze-charcoal micaceous iron on ALL canopy structural steel!
    mats[M["STRUCT_GREY"]] = pb.make_pbr_mat(
        f"{prefix}_SteelDB703Anthracite", color=(0.062, 0.064, 0.060), roughness=0.46, metallic=0.36, spec=0.38
    )
    # Corrugated Trapezblech roof sheets above: bright light-silver/off-white linear ~(0.56, 0.58, 0.60)
    mats[M["TRAPEZ_GALV"]] = pb.make_pbr_mat(
        f"{prefix}_TrapezGalvSilver", color=(0.56, 0.58, 0.60), roughness=0.36, metallic=0.38, spec=0.48
    )
    M["TRAPEZ_UNDER_DARK"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_TrapezUnderSilver", color=(0.45, 0.47, 0.49), roughness=0.42, metallic=0.34, spec=0.42
        )
    )
    mats[M["TRAPEZ_TOP"]] = pb.make_pbr_mat(
        f"{prefix}_TrapezTopZinc", color=(0.56, 0.58, 0.60), roughness=0.38, metallic=0.38, spec=0.46
    )
    # ONLY round tubular Haltestelle (H) hoop posts are galvanized light silver linear ~(0.34, 0.36, 0.37)
    if "GALV" in M:
        mats[M["GALV"]] = pb.make_pbr_mat(
            f"{prefix}_ArchGalvTube", color=(0.34, 0.36, 0.37), roughness=0.36, metallic=0.60, spec=0.50
        )
    M["ARCH_RIM"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_HDrumSilverRim", color=(0.64, 0.66, 0.67), roughness=0.28, metallic=0.78, spec=0.58
        )
    )
    M["TASTER_YEL"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_TasterYellow", color=(0.94, 0.72, 0.04), roughness=0.34, metallic=0.05, spec=0.42
        )
    )
    # Black steel base collars on grouted pads + matte black Bue sun-visor hood
    M["BASE_COLLAR"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_BaseCollarBlack", color=(0.045, 0.048, 0.052), roughness=0.48, metallic=0.44, spec=0.36
        )
    )
    M["BIN_GREY"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_WasteBinGrey", color=(0.33, 0.34, 0.33), roughness=0.44, metallic=0.46, spec=0.42
        )
    )
    M["BENCH_BASE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_BenchBaseDark", color=(0.24, 0.25, 0.25), roughness=0.48, metallic=0.42, spec=0.38
        )
    )
    m_gl = mats[M["GLASS"]]
    m_gl.use_backface_culling = False
    if hasattr(m_gl, "blend_method"):
        m_gl.blend_method = "BLEND"
    if hasattr(m_gl, "surface_render_method"):
        m_gl.surface_render_method = "BLENDED"
    bsdf_g = m_gl.node_tree.nodes.get("Principled BSDF")
    if bsdf_g:
        bsdf_g.inputs["Base Color"].default_value = (0.76, 0.82, 0.85, 1.0)
        bsdf_g.inputs["Roughness"].default_value = 0.08
        if "Specular IOR Level" in bsdf_g.inputs:
            bsdf_g.inputs["Specular IOR Level"].default_value = 0.22
        if "Coat Weight" in bsdf_g.inputs:
            bsdf_g.inputs["Coat Weight"].default_value = 0.0
        if "Alpha" in bsdf_g.inputs:
            bsdf_g.inputs["Alpha"].default_value = 0.16

    # Flat 50x50 cm neutral medium-grey concrete platform paving slabs (zero blue cast!)
    mats[M["PLAT_SLAB"]] = upk.make_polyhaven_pbr_mat(
        f"{prefix}_PlatPavingPH",
        "precast_stone_paving_diff.jpg",
        "precast_stone_paving_nor.jpg",
        "concrete_wall_006_rough.jpg",
        tint=(1.04, 1.05, 1.00),
        roughness=0.87,
        normal_strength=0.85,
        max_dim=512,
    )
    # Dedicated precast off-white Kasseler Sonderbord (sRGB ~ 216,215,210 w/ longitudinal top ribs,
    # horizontal tire rubber scuff streaks, weathered gutter grime & 1.0 m expansion joints!)
    ks_diff, ks_nor = ensure_kasseler_sonderbord_maps()
    mats[M["TACTILE_WH"]] = pb.make_pbr_mat(
        f"{prefix}_KasselerSonderbordV14",
        diff_path=ks_diff,
        nor_path=ks_nor,
        roughness=0.78,
        spec=0.14,
        normal_str=0.82,
    )
    M["KASSELER_BORD"] = M["TACTILE_WH"]
    # Comment #25: Footpath-side straight precast light-warm-grey concrete edging kerb (Tiefbordstein, sRGB ~ 178,175,168!)
    mats[M["CURB_WHITE"]] = pb.make_pbr_mat(
        f"{prefix}_TiefbordPrecastConcrete",
        diff_path=ensure_warm_concrete_jpg("z5_tiefbord_concrete_v13.jpg", (178, 175, 168), False),
        nor_path=upk.get_pbr_texture_path("concrete_wall_008_nor.jpg", max_dim=384),
        roughness=0.83,
        spec=0.12,
        normal_str=0.45,
    )
    # Comments #48 & #49: 3-band North Platform rail edge:
    #   (1) 0.18 m weathered light granite outer curbstone (sRGB ~ 172, 168, 162)
    #   (2) 0.35 m mid-grey concrete platform pavers (PLAT_SLAB)
    #   (3) 0.28 m crisp bright-white ribbed tactile warning strip (Blindenleitstreifen)
    M["NORTH_GRANITE_CURB"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_WeatheredGraniteCurb",
            diff_path=ensure_warm_concrete_jpg("z5_weathered_granite_kerb_v17.jpg", (172, 168, 162), False),
            nor_path=upk.get_pbr_texture_path("granite_tile_02_nor.jpg", max_dim=384),
            roughness=0.82,
            spec=0.14,
            normal_str=0.72,
        )
    )
    M["BLINDENLEIT_WHT"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_BrightWhiteBlindenleit",
            diff_path=ks_diff,
            nor_path=ks_nor,
            tint=(1.22, 1.23, 1.24),
            roughness=0.68,
            spec=0.18,
            normal_str=0.90,
        )
    )
    M["BUE_YELLOW_GLOW"] = len(mats)
    m_by = pb.make_pbr_mat(f"{prefix}_BueYellowAspect", color=(1.0, 0.78, 0.04), roughness=0.22, spec=0.50)
    bsdf_by = m_by.node_tree.nodes.get("Principled BSDF")
    if bsdf_by and "Emission Color" in bsdf_by.inputs:
        bsdf_by.inputs["Emission Color"].default_value = (1.0, 0.75, 0.02, 1.0)
        bsdf_by.inputs["Emission Strength"].default_value = 1.9
    mats.append(m_by)
    mats[M["CONC_DARK"]] = pb.make_pbr_mat(
        f"{prefix}_JointAndSkirtDark", color=(0.14, 0.14, 0.135), roughness=0.92, spec=0.08
    )
    M["TIEFBORD_JOINT"] = len(mats)
    mats.append(
        pb.make_pbr_mat(f"{prefix}_HairlineKerbJoint", color=(0.22, 0.215, 0.205), roughness=0.90, spec=0.06)
    )
    M["GRIME_TOE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(f"{prefix}_KerbToeScuff", color=(0.15, 0.145, 0.14), roughness=0.94, spec=0.05)
    )
    mats[M["WHITE_STRIPE"]] = pb.make_pbr_mat(
        f"{prefix}_BarrierWhiteTube", color=(0.90, 0.91, 0.90), roughness=0.34, metallic=0.10, spec=0.44
    )
    mats[M["RED_SIGN"]] = pb.make_pbr_mat(
        f"{prefix}_BarrierRedReflect", color=(0.76, 0.07, 0.07), roughness=0.30, metallic=0.12, spec=0.48
    )

    z7_tex = os.path.join(REDZONE_DIR, "z7_theodor_heuss", "textures")
    if "BRICK_PIER" in M and os.path.isfile(os.path.join(z7_tex, "z7_pbr_brick_tha5_warm.jpg")):
        mats[M["BRICK_PIER"]] = pb.make_pbr_mat(
            f"{prefix}_NFKlinkerBrickPier",
            diff_path=os.path.join(z7_tex, "z7_pbr_brick_tha5_warm.jpg"),
            nor_path=os.path.join(z7_tex, "z7_pbr_brick_tha5_nor.jpg"),
            roughness=0.90,
            spec=0.08,
            normal_str=0.86,
        )
        # Slightly darker shaded recessed NF red-brick wall panel between proud piers (#34: matte non-plastic!)
        M["BRICK_PANEL_DARK"] = len(mats)
        mats.append(
            pb.make_pbr_mat(
                f"{prefix}_NFKlinkerBrickRecessed",
                diff_path=os.path.join(z7_tex, "z7_pbr_brick_tha5_warm.jpg"),
                nor_path=os.path.join(z7_tex, "z7_pbr_brick_tha5_nor.jpg"),
                tint=(0.76, 0.73, 0.71),
                roughness=0.91,
                spec=0.07,
                normal_str=0.88,
            )
        )
    else:
        M["BRICK_PANEL_DARK"] = M["BRICK_PIER"]
    if "CAP_CONC" in M:
        # Comment #34: Poly Haven weathered precast concrete PBR coping & base plinth (ZERO plastic solid grey!)
        mats[M["CAP_CONC"]] = upk.make_polyhaven_pbr_mat(
            f"{prefix}_WeatheredCapConcretePH",
            "concrete_wall_006_diff.jpg",
            "concrete_wall_006_nor.jpg",
            "concrete_wall_006_rough.jpg",
            tint=(0.68, 0.67, 0.65),
            roughness=0.90,
            normal_strength=0.76,
            max_dim=384,
        )
    moss_diff, moss_nor = ensure_earthy_moss_verge_maps()
    M["MOSS_TUFT"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_EarthyMossTuft",
            diff_path=moss_diff,
            nor_path=moss_nor,
            roughness=0.94,
            spec=0.06,
            normal_str=0.72,
        )
    )
    M["WILD_GRASS_BLADE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_WildGrassOlive",
            color=(0.092, 0.122, 0.036),
            roughness=0.88,
            spec=0.08,
        )
    )
    M["BIKE_FRAME_DARK"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_BikeFrameBlueAnth",
            color=(0.045, 0.068, 0.115),
            roughness=0.34,
            metallic=0.62,
            spec=0.48,
        )
    )
    M["BIKE_TIRE"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_BikeTireRubber",
            color=(0.032, 0.033, 0.035),
            roughness=0.88,
            metallic=0.02,
            spec=0.10,
        )
    )
    M["BUE_SIG"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_BueSignalAtlas", diff_path=os.path.join(TEX_Z5, "z5_bue_signal_atlas.png"), roughness=0.30, spec=0.44
        )
    )
    M["STVO_SIGNS"] = len(mats)
    mats.append(
        pb.make_pbr_mat(
            f"{prefix}_StvoCrossingSign", diff_path=ensure_z5_stvo_atlas_png(), roughness=0.34, spec=0.42
        )
    )
    M["DFI_PANEL"] = len(mats)
    mats.append(make_dfi_amber_glow_mat(f"{prefix}_DfiPanelGlow", emission_str=2.6))
    M["DFI_BLUE"] = len(mats)
    mats.append(pb.make_pbr_mat(f"{prefix}_DfiBlueCase", color=(0.042, 0.135, 0.365), roughness=0.36, metallic=0.18))
    M["DFI_SILVER"] = len(mats)
    mats.append(pb.make_pbr_mat(f"{prefix}_DfiSilverPole", color=(0.74, 0.76, 0.79), roughness=0.28, metallic=0.76))


# ==============================================================================
# AUTHENTIC 1:1 PLATFORM CANOPY, ROTATED (H) ARCHES, UMLAUFSPERRE & SIGNS
# ==============================================================================
def add_h_drum_v12(ab, center, u_dir, n_face_dir, radius, half_t, M, n_seg=24):
    """Builds the circular double-sided yellow/green (H) drum facing +-n_face_dir (NORTH & SOUTH
    across the tracks!) with a brushed silver-grey cylindrical side rim (~16.4 cm thick)."""
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    n_face = Vector((n_face_dir.x, n_face_dir.y, 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    u0, v0, u1, v1 = v7.UV_ATLAS["H_SIGN"]
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    ru, rv = (u1 - u0) * 0.455, (v1 - v0) * 0.455

    rim_f, rim_b = [], []
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        rad_v = u * (math.cos(ang) * radius) + up * (math.sin(ang) * radius)
        rim_f.append(center + n_face * half_t + rad_v)
        rim_b.append(center - n_face * half_t + rad_v)
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        out_n = ((rim_f[k] + rim_f[kn]) * 0.5 - (center + n_face * half_t)).normalized()
        v7.add_quad_dir(
            ab, rim_b[k], rim_b[kn], rim_f[kn], rim_f[k],
            [(k / float(n_seg), 0.0), ((k + 1) / float(n_seg), 0.0), ((k + 1) / float(n_seg), 1.0), (k / float(n_seg), 1.0)],
            M["ARCH_RIM"], out_n,
        )

    for sgn in (1.0, -1.0):
        fn = n_face * sgn
        r_vec = up.cross(fn).normalized()
        c_pt = center + fn * (half_t + 0.003)
        # Stepped thin silver bezel ring around the yellow/green (H) face
        for k in range(n_seg):
            a0 = 2.0 * math.pi * k / n_seg
            a1 = 2.0 * math.pi * ((k + 1) % n_seg) / n_seg
            r_in = radius * 0.935
            q0 = center + fn * half_t + r_vec * (math.cos(a0) * radius) + up * (math.sin(a0) * radius)
            q1 = center + fn * half_t + r_vec * (math.cos(a1) * radius) + up * (math.sin(a1) * radius)
            p0 = c_pt + r_vec * (math.cos(a0) * r_in) + up * (math.sin(a0) * r_in)
            p1 = c_pt + r_vec * (math.cos(a1) * r_in) + up * (math.sin(a1) * r_in)
            v7.add_quad_dir(ab, q0, q1, p1, p0, [(0, 0), (1, 0), (1, 1), (0, 1)], M["ARCH_RIM"], fn)

            uv_c = (uc, vc)
            uv_0 = (uc + math.cos(a0) * ru, vc + math.sin(a0) * rv)
            uv_1 = (uc + math.cos(a1) * ru, vc + math.sin(a1) * rv)
            if (p0 - c_pt).cross(p1 - c_pt).dot(fn) >= 0.0:
                ab.add_poly([c_pt, p0, p1], [uv_c, uv_0, uv_1], M["ATLAS"])
            else:
                ab.add_poly([c_pt, p1, p0], [uv_c, uv_1, uv_0], M["ATLAS"])


def add_overhead_canopy_dfi_v13(ab, spline, anc_x, anc_y, anc_z, M, x_pos, n_edge_fn, side_sign):
    """Builds the compact dark-anthracite DB 703 horizontal overhead LED departure box
    (1.10 m wide x 0.34 m tall x 0.18 m deep) suspended high up directly under the canopy roof
    (z_bot ~ wy + 2.48 m .. z_top ~ wy + 2.82 m) with glowing amber LED rows on both faces."""
    wx, wy, wz, tx, tz, nx, nz = spline.sample_x(x_pos)
    u_tr = Vector((tx, -tz, 0.0)).normalized()
    v_tr = Vector((nx, -nz, 0.0)).normalized()
    ne = n_edge_fn(x_pos)
    dn_c = side_sign * 1.94  # centered under platform-walkway slope between spine (1.34) & back eave (2.54)
    p_box = v7.w2b(wx + nx * (ne + dn_c), wy + 2.65, wz + nz * (ne + dn_c), anc_x, anc_y, anc_z)
    z_bot = p_box.z - 0.17
    z_top = p_box.z + 0.17
    # DB 703 dark-anthracite outer housing (1.10 m wide along v_tr x 0.34 m tall x 0.18 m deep along u_tr)
    v7.add_box_frame(ab, p_box, v_tr, u_tr, 0.55, 0.090, z_bot, z_top, M["STRUCT_GREY"])
    v7.add_box_frame(ab, p_box, v_tr, u_tr, 0.525, 0.093, z_bot + 0.024, z_top - 0.024, M["BASE_COLLAR"])
    # Two short dark DB 703 suspension hanger struts up to canopy roof underside (~wy + 3.00 m)
    for sv_h in (-0.36, +0.36):
        p_st = p_box + v_tr * sv_h
        v7.add_box_frame(ab, p_st, v_tr, u_tr, 0.024, 0.024, z_top - 0.01, z_top + 0.17, M["STRUCT_GREY"])
    # Glowing amber LED matrix display on both longitudinal approach faces
    for fn_d in (-u_tr, u_tr):
        r_d = Vector((0.0, 0.0, 1.0)).cross(fn_d).normalized()
        v7.add_uv_quad(
            ab, p_box + fn_d * 0.095, r_d, fn_d,
            1.02, 0.27, M["OVERHEAD_DFI_LED"], (0.0, 0.0, 1.0, 1.0),
        )


def add_tapered_quertraeger_arm(ab, p_root_xy, p_tip_xy, u_dir, z_bot_root, z_top_root, z_bot_tip, z_top_tip, mat_idx):
    """Builds a real 3D welded I-section tapered triangular cantilever cross-arm (Quertraeger, Comment #31):
    deep haunch at the central longitudinal girder tapering smoothly out to ~0.07 m at the outer roof eave!"""
    up = Vector((0.0, 0.0, 1.0))
    u = Vector((u_dir.x, u_dir.y, 0.0)).normalized()
    arm_vec = Vector((p_tip_xy.x - p_root_xy.x, p_tip_xy.y - p_root_xy.y, 0.0))
    arm_dir = arm_vec.normalized()
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]

    # 1. Central tapered triangular steel web (2 * 0.018 m = 3.6 cm thick)
    hw = 0.018
    for sgn in (-1.0, 1.0):
        off = u * (sgn * hw)
        p_rb = Vector((p_root_xy.x, p_root_xy.y, z_bot_root)) + off
        p_rt = Vector((p_root_xy.x, p_root_xy.y, z_top_root)) + off
        p_tt = Vector((p_tip_xy.x, p_tip_xy.y, z_top_tip)) + off
        p_tb = Vector((p_tip_xy.x, p_tip_xy.y, z_bot_tip)) + off
        v7.add_quad_dir(ab, p_rb, p_tb, p_tt, p_rt, uv, mat_idx, u * sgn)

    # 2. Sloped upper flange & sloped lower haunch flange (width = 0.112 m, thickness = 0.015 m)
    hf = 0.056
    tf = 0.015
    for z_r0, z_r1, z_t0, z_t1 in [
        (z_top_root - tf, z_top_root, z_top_tip - tf, z_top_tip),
        (z_bot_root, z_bot_root + tf, z_bot_tip, z_bot_tip + tf),
    ]:
        rb_l = Vector((p_root_xy.x, p_root_xy.y, z_r0)) - u * hf
        rb_r = Vector((p_root_xy.x, p_root_xy.y, z_r0)) + u * hf
        rt_l = Vector((p_root_xy.x, p_root_xy.y, z_r1)) - u * hf
        rt_r = Vector((p_root_xy.x, p_root_xy.y, z_r1)) + u * hf
        tb_l = Vector((p_tip_xy.x, p_tip_xy.y, z_t0)) - u * hf
        tb_r = Vector((p_tip_xy.x, p_tip_xy.y, z_t0)) + u * hf
        tt_l = Vector((p_tip_xy.x, p_tip_xy.y, z_t1)) - u * hf
        tt_r = Vector((p_tip_xy.x, p_tip_xy.y, z_t1)) + u * hf
        v7.add_quad_dir(ab, rt_l, tt_l, tt_r, rt_r, uv, mat_idx, up)
        v7.add_quad_dir(ab, rb_l, tb_l, tb_r, rb_r, uv, mat_idx, -up)
        v7.add_quad_dir(ab, rb_l, tb_l, tt_l, rt_l, uv, mat_idx, -u)
        v7.add_quad_dir(ab, rb_r, tb_r, tt_r, rt_r, uv, mat_idx, u)
        v7.add_quad_dir(ab, tb_l, tb_r, tt_r, tt_l, uv, mat_idx, arm_dir)

    # Vertical end cap plate at outer eave tip
    e_bl = Vector((p_tip_xy.x, p_tip_xy.y, z_bot_tip)) - u * hf
    e_br = Vector((p_tip_xy.x, p_tip_xy.y, z_bot_tip)) + u * hf
    e_tl = Vector((p_tip_xy.x, p_tip_xy.y, z_top_tip)) - u * hf
    e_tr = Vector((p_tip_xy.x, p_tip_xy.y, z_top_tip)) + u * hf
    v7.add_quad_dir(ab, e_bl, e_br, e_tr, e_tl, uv, mat_idx, arm_dir)


def add_canopy_nameplate_v12(ab, spline, anc_x, anc_y, anc_z, M, col_xs, n_edge_fn, n_c_mid, dy_name=2.55):
    """Authentic slim dark-charcoal 'Baunatal-Stadtmitte' nameplate centered directly beneath Bay 0 girder."""
    x_name = 0.5 * (col_xs[0] + col_xs[1])
    wx, wy, wz, tx, tz, nx, nz = spline.sample_x(x_name)
    u_e = Vector((tx, -tz, 0.0)).normalized()
    v_s = Vector((nx, -nz, 0.0)).normalized()
    ne = n_edge_fn(x_name)
    p_nm = v7.w2b(wx + nx * (ne + n_c_mid), wy + dy_name, wz + nz * (ne + n_c_mid), anc_x, anc_y, anc_z)
    v7.add_box_frame(ab, p_nm, u_e, v_s, 0.76, 0.018, p_nm.z - 0.135, p_nm.z + 0.135, M["SIGN_CHARCOAL"])
    for du_c in (-0.52, +0.52):
        v7.add_box_frame(ab, p_nm + u_e * du_c, u_e, v_s, 0.025, 0.024, p_nm.z + 0.130, p_nm.z + 0.20, M["STRUCT_GREY"])
    v7.add_box_frame(ab, p_nm, u_e, v_s, 0.545, 0.016, p_nm.z + 0.130, p_nm.z + 0.260, M["STRUCT_GREY"])
    for fn in (v_s, -v_s):
        v7.add_uv_quad(ab, p_nm + fn * 0.021, u_e, fn, 1.48, 0.25, M["CANOPY_SIGNS"], tg9.UV_V9_NAMEPLATE)


def add_platform_canopy_v12(
    ab,
    spline,
    anc_x,
    anc_y,
    anc_z,
    M,
    x0,
    x1,
    n_edge_fn,
    side_sign,
    n_bays=6,
    has_west_h=True,
    has_east_h=False,
    west_h_buttons=False,
    east_h_buttons=False,
    is_south=True,
):
    """Forensic 1:1 Baunatal Stadtmitte ZOB center-spine two-slope '^' T-canopy (Comments #21, #23, #30, #31):
      - Center-spine twin steel columns (n_c_mid = side_sign * 1.34, 0.26 m outer width) w/ open dark slots
        between batten tie-plates & black steel base collars on grouted pads
      - TWO tapered triangular steel cantilever cross-arms (Quertraeger, deep haunch at central girder
        tapering smoothly to ~0.07 m at both outer eaves, Comment #31!) at every twin column
      - True two-slope '^' fine-ribbed Trapezblech roof (#30!): sloping UP from trackside eave (wy + 2.94)
        to central ridge over girder (wy + 3.12), and sloping DOWN from central ridge (wy + 3.12) to
        back/footpath eave (wy + 2.88), w/ bright galvanized silver eave strip & darker underside!
      - Longitudinal steel girder extended 2.52 m past end column (#21 & #23) so a bold ~0.98 m girder
        section w/ 45-degree sloped underside tip juts out beyond the outer (H) arch leg!
    """
    up = Vector((0.0, 0.0, 1.0))

    # 1. Center-spine & eave lateral offsets relative to platform front edge
    #    - South Platform (#32 & #35): spine at +1.12 m (~2 slabs from track edge!) under single-slope mono-pitch Pultdach
    #      tilting UPWARD from lower trackside eave (wy + 2.74 m) to higher south footpath eave (wy + 3.15 m)!
    #    - North Platform: symmetric two-slope '^' canopy at -1.34 m!
    if is_south:
        n_f_off = side_sign * 0.12
        n_c_mid = side_sign * 1.28
        n_b_off = side_sign * 2.52
        n_f_lip = side_sign * 0.24
        n_b_lip = side_sign * 2.40
    else:
        n_f_off = side_sign * 0.14
        n_c_mid = side_sign * 1.34
        n_b_off = side_sign * 2.54
        n_f_lip = side_sign * 0.26
        n_b_lip = side_sign * 2.42

    n_c_off1 = n_c_mid - side_sign * 0.110   # track-side twin post center
    n_c_off2 = n_c_mid + side_sign * 0.110   # back-side twin post center (exact 0.22 m apart w/ crisp open slot!)

    # Fine-ribbed corrugated Trapezblech roof (pitch=0.145 m, rib_h=0.034 m)
    pitch = 0.145
    rib_h = 0.034
    t_sheet = Vector((0.0, 0.0, 0.015))
    x_roof0 = x0 - 0.24
    x_roof1 = x1 + 0.24
    n_ribs = max(24, int(round((x_roof1 - x_roof0) / pitch)))
    dx_rib = (x_roof1 - x_roof0) / float(n_ribs)
    fracs_z = [(0.16, 0.0), (0.33, rib_h), (0.67, rib_h), (0.84, 0.0)]

    def _roof_y_rel(dn_lat):
        if is_south:
            # Comment #35 & #43: Mono-pitch Pultdach tilting UPWARD from trackside eave (2.460 m -> un-occludes #43 Kirche chapel!)
            # up to south footpath eave (2.880 m), with x0=656.0 matching #41 (H) post & #36 Column 0 foot 1:1!
            t_lat = (abs(dn_lat) - abs(n_f_off)) / max(0.05, abs(n_b_off) - abs(n_f_off))
            return 2.460 + (2.880 - 2.460) * t_lat
        if abs(dn_lat) <= abs(n_c_mid):
            t1 = (abs(dn_lat) - abs(n_f_off)) / max(0.05, abs(n_c_mid) - abs(n_f_off))
            return 2.940 + (3.120 - 2.940) * t1
        t2 = (abs(dn_lat) - abs(n_c_mid)) / max(0.05, abs(n_b_off) - abs(n_c_mid))
        return 3.120 + (2.880 - 3.120) * t2

    def _roof_station(xq, dz):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xq)
        ne = n_edge_fn(xq)
        y_f = wy + _roof_y_rel(n_f_off) + dz
        y_fl = wy + _roof_y_rel(n_f_lip) + dz
        y_r = wy + _roof_y_rel(n_c_mid) + dz
        y_bl = wy + _roof_y_rel(n_b_lip) + dz
        y_b = wy + _roof_y_rel(n_b_off) + dz
        pf = v7.w2b(wx + nx * (ne + n_f_off), y_f, wz + nz * (ne + n_f_off), anc_x, anc_y, anc_z)
        pfl = v7.w2b(wx + nx * (ne + n_f_lip), y_fl, wz + nz * (ne + n_f_lip), anc_x, anc_y, anc_z)
        pr = v7.w2b(wx + nx * (ne + n_c_mid), y_r, wz + nz * (ne + n_c_mid), anc_x, anc_y, anc_z)
        pbl = v7.w2b(wx + nx * (ne + n_b_lip), y_bl, wz + nz * (ne + n_b_lip), anc_x, anc_y, anc_z)
        pb_pt = v7.w2b(wx + nx * (ne + n_b_off), y_b, wz + nz * (ne + n_b_off), anc_x, anc_y, anc_z)
        return (pf, pfl, pr, pbl, pb_pt, nx, nz, tx, tz)

    prof_pts = [_roof_station(x_roof0, 0.0)]
    for ri in range(n_ribs):
        xa = x_roof0 + ri * dx_rib
        for fr, dz in fracs_z:
            prof_pts.append(_roof_station(xa + fr * dx_rib, dz))
    prof_pts.append(_roof_station(x_roof1, 0.0))

    uv_r = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for idx_p in range(len(prof_pts) - 1):
        a, b = prof_pts[idx_p], prof_pts[idx_p + 1]
        is_gable_band = (idx_p < 4) or (idx_p >= len(prof_pts) - 5)
        m_under = M["TRAPEZ_GALV"] if is_gable_band else M["TRAPEZ_UNDER_DARK"]
        # Underside: bright galvanized silver eave strips + darker interior underside
        v7.add_quad_dir(ab, a[0], b[0], b[1], a[1], uv_r, M["TRAPEZ_GALV"], -up)
        v7.add_quad_dir(ab, a[1], b[1], b[2], a[2], uv_r, m_under, -up)
        v7.add_quad_dir(ab, a[2], b[2], b[3], a[3], uv_r, m_under, -up)
        v7.add_quad_dir(ab, a[3], b[3], b[4], a[4], uv_r, M["TRAPEZ_GALV"], -up)
        # Top weather sheet (two slopes meeting at central ridge!)
        v7.add_quad_dir(ab, a[0] + t_sheet, b[0] + t_sheet, b[2] + t_sheet, a[2] + t_sheet, uv_r, M["TRAPEZ_TOP"], up)
        v7.add_quad_dir(ab, a[2] + t_sheet, b[2] + t_sheet, b[4] + t_sheet, a[4] + t_sheet, uv_r, M["TRAPEZ_TOP"], up)
        # Bright galvanized silver corrugated longitudinal eave edges
        fn_f = Vector((-a[5] * side_sign, a[6] * side_sign, 0.0))
        v7.add_quad_dir(ab, a[0], b[0], b[0] + t_sheet, a[0] + t_sheet, uv_r, M["TRAPEZ_GALV"], fn_f)
        v7.add_quad_dir(ab, a[4], b[4], b[4] + t_sheet, a[4] + t_sheet, uv_r, M["TRAPEZ_GALV"], -fn_f)

    # Crisp galvanized gable-end trim fascia at x_roof0 and x_roof1 + central ridge cap flashing
    for g_st, g_sgn in [(prof_pts[0], -1.0), (prof_pts[-1], +1.0)]:
        u_g = Vector((g_st[7] * g_sgn, -g_st[8] * g_sgn, 0.0)).normalized()
        g_drop = Vector((0.0, 0.0, -0.020))
        v7.add_quad_dir(ab, g_st[0] + g_drop, g_st[2] + g_drop, g_st[2] + t_sheet, g_st[0] + t_sheet, uv_r, M["TRAPEZ_GALV"], u_g)
        v7.add_quad_dir(ab, g_st[2] + g_drop, g_st[4] + g_drop, g_st[4] + t_sheet, g_st[2] + t_sheet, uv_r, M["TRAPEZ_GALV"], u_g)

    if not is_south:
        ridge_xs = spline.sample_xs(x_roof0, x_roof1, step=2.5)
        for ri_c in range(len(ridge_xs) - 1):
            xa, xb = ridge_xs[ri_c], ridge_xs[ri_c + 1]
            xm = 0.5 * (xa + xb)
            wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xm)
            ne = n_edge_fn(xm)
            p_rc = v7.w2b(wx + nx * (ne + n_c_mid), wy + 3.12 + rib_h + 0.015, wz + nz * (ne + n_c_mid), anc_x, anc_y, anc_z)
            v7.add_box_frame(ab, p_rc, Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0)),
                             abs(xb - xa) * 0.504, 0.085, p_rc.z - 0.008, p_rc.z + 0.010, M["TRAPEZ_GALV"])

    # 2. Slimmer 0.22 m High Twin-Channel / Flanged Steel I-Girder (z = wy + 2.750 .. wy + 2.970)
    #    straddling the outer (H) round post, with top-longer beveled cantilever tips (top flange extends
    #    0.155 m further outward past the (H) post than bottom flange -> '\' on left in compare_04, '/' in compare_03!)
    cant_top = 2.160
    cant_bot = 2.005  # exact 0.155 m inward bevel from top flange to bottom flange!
    x_top0 = (x0 - cant_top) if has_west_h else (x0 - 0.22)
    x_bot0 = (x0 - cant_bot) if has_west_h else (x0 - 0.22)
    x_top1 = (x1 + cant_top) if has_east_h else (x1 + 0.22)
    x_bot1 = (x1 + cant_bot) if has_east_h else (x1 + 0.22)

    def _emit_twin_flanged_girder_seg(xa_t, xa_b, xb_t, xb_b, is_bevel_w=False, is_bevel_e=False):
        uv_g = [(0, 0), (1, 0), (1, 1), (0, 1)]
        z_g0, z_gf0, z_gf1, z_g1 = (2.440, 2.460, 2.640, 2.660) if is_south else (2.750, 2.770, 2.950, 2.970)

        def _pt_g(xq, dn_off, dy_off):
            wx_q, wy_q, wz_q, _, _, nx_q, nz_q = spline.sample_x(xq)
            ne_q = n_edge_fn(xq)
            return v7.w2b(wx_q + nx_q * (ne_q + dn_off), wy_q + dy_off, wz_q + nz_q * (ne_q + dn_off), anc_x, anc_y, anc_z)

        xm_g = 0.25 * (xa_t + xa_b + xb_t + xb_b)
        _, _, _, tx_m, tz_m, nx_m, nz_m = spline.sample_x(xm_g)
        u_g = Vector((tx_m, -tz_m, 0.0)).normalized()
        v_g = Vector((nx_m, -nz_m, 0.0)).normalized()

        # Twin straddling flanged C/I-channels around n_c_mid (clear inner slot +-0.048 m straddles r=0.046 m (H) post!)
        for ch_sgn in (-1.0, +1.0):
            lat_sgn = side_sign * ch_sgn
            dn_fl_in = n_c_mid + lat_sgn * 0.048
            dn_fl_out = n_c_mid + lat_sgn * 0.114
            dn_wb_in = n_c_mid + lat_sgn * 0.054
            dn_wb_out = n_c_mid + lat_sgn * 0.070
            fn_out = v_g * lat_sgn
            fn_in = -fn_out

            # Top flange (xa_t .. xb_t, z = 2.950 .. 2.970)
            tf_ai0, tf_ao0 = _pt_g(xa_t, dn_fl_in, z_gf1), _pt_g(xa_t, dn_fl_out, z_gf1)
            tf_ai1, tf_ao1 = _pt_g(xa_t, dn_fl_in, z_g1),  _pt_g(xa_t, dn_fl_out, z_g1)
            tf_bi0, tf_bo0 = _pt_g(xb_t, dn_fl_in, z_gf1), _pt_g(xb_t, dn_fl_out, z_gf1)
            tf_bi1, tf_bo1 = _pt_g(xb_t, dn_fl_in, z_g1),  _pt_g(xb_t, dn_fl_out, z_g1)
            v7.add_quad_dir(ab, tf_ai1, tf_bi1, tf_bo1, tf_ao1, uv_g, M["STRUCT_GREY"], up)
            v7.add_quad_dir(ab, tf_ai0, tf_bi0, tf_bo0, tf_ao0, uv_g, M["STRUCT_GREY"], -up)
            v7.add_quad_dir(ab, tf_ao0, tf_bo0, tf_bo1, tf_ao1, uv_g, M["STRUCT_GREY"], fn_out)
            v7.add_quad_dir(ab, tf_ai0, tf_bi0, tf_bi1, tf_ai1, uv_g, M["STRUCT_GREY"], fn_in)

            # Bottom flange (xa_b .. xb_b, z = 2.750 .. 2.770)
            bf_ai0, bf_ao0 = _pt_g(xa_b, dn_fl_in, z_g0),  _pt_g(xa_b, dn_fl_out, z_g0)
            bf_ai1, bf_ao1 = _pt_g(xa_b, dn_fl_in, z_gf0), _pt_g(xa_b, dn_fl_out, z_gf0)
            bf_bi0, bf_bo0 = _pt_g(xb_b, dn_fl_in, z_g0),  _pt_g(xb_b, dn_fl_out, z_g0)
            bf_bi1, bf_bo1 = _pt_g(xb_b, dn_fl_in, z_gf0), _pt_g(xb_b, dn_fl_out, z_gf0)
            v7.add_quad_dir(ab, bf_ai1, bf_bi1, bf_bo1, bf_ao1, uv_g, M["STRUCT_GREY"], up)
            v7.add_quad_dir(ab, bf_ai0, bf_bi0, bf_bo0, bf_ao0, uv_g, M["STRUCT_GREY"], -up)
            v7.add_quad_dir(ab, bf_ao0, bf_bo0, bf_bo1, bf_ao1, uv_g, M["STRUCT_GREY"], fn_out)
            v7.add_quad_dir(ab, bf_ai0, bf_bi0, bf_bi1, bf_ai1, uv_g, M["STRUCT_GREY"], fn_in)

            # Recessed vertical web (trapezoidal at beveled tips: top xa_t..xb_t, bottom xa_b..xb_b!)
            wb_ao, wb_bo = _pt_g(xa_b, dn_wb_out, z_gf0), _pt_g(xb_b, dn_wb_out, z_gf0)
            wt_ao, wt_bo = _pt_g(xa_t, dn_wb_out, z_gf1), _pt_g(xb_t, dn_wb_out, z_gf1)
            wb_ai, wb_bi = _pt_g(xa_b, dn_wb_in, z_gf0),  _pt_g(xb_b, dn_wb_in, z_gf0)
            wt_ai, wt_bi = _pt_g(xa_t, dn_wb_in, z_gf1),  _pt_g(xb_t, dn_wb_in, z_gf1)
            v7.add_quad_dir(ab, wb_ao, wb_bo, wt_bo, wt_ao, uv_g, M["STRUCT_GREY"], fn_out)
            v7.add_quad_dir(ab, wb_ai, wb_bi, wt_bi, wt_ai, uv_g, M["STRUCT_GREY"], fn_in)

            # Inclined beveled end-closure plate at outer cantilever tips!
            if is_bevel_w:
                n_bev = (-u_g - up * 0.70).normalized()
                v7.add_quad_dir(ab, bf_ai0, bf_ao0, tf_ao1, tf_ai1, uv_g, M["STRUCT_GREY"], n_bev)
            if is_bevel_e:
                n_bev = (u_g - up * 0.70).normalized()
                v7.add_quad_dir(ab, bf_bi0, bf_bo0, tf_bo1, tf_bi1, uv_g, M["STRUCT_GREY"], n_bev)

        # Transverse spacer tie-batten connecting twin channels at outer cantilever tip (clear of (H) post!)
        if is_bevel_w:
            dn_l, dn_r = n_c_mid - 0.052, n_c_mid + 0.052
            v7.add_quad_dir(
                ab, _pt_g(xa_b, dn_l, z_g0), _pt_g(xa_b, dn_r, z_g0),
                _pt_g(xa_t, dn_r, z_g1), _pt_g(xa_t, dn_l, z_g1),
                uv_g, M["STRUCT_GREY"], (-u_g - up * 0.70).normalized(),
            )
        if is_bevel_e:
            dn_l, dn_r = n_c_mid - 0.052, n_c_mid + 0.052
            v7.add_quad_dir(
                ab, _pt_g(xb_b, dn_l, z_g0), _pt_g(xb_b, dn_r, z_g0),
                _pt_g(xb_t, dn_r, z_g1), _pt_g(xb_t, dn_l, z_g1),
                uv_g, M["STRUCT_GREY"], (u_g - up * 0.70).normalized(),
            )

    core_x0 = (x0 - 1.55) if has_west_h else x_bot0
    core_x1 = (x1 + 1.55) if has_east_h else x_bot1
    if has_west_h:
        _emit_twin_flanged_girder_seg(x_top0, x_bot0, core_x0, core_x0, is_bevel_w=True)
    else:
        _emit_twin_flanged_girder_seg(x_top0, x_bot0, x_top0 + 0.02, x_bot0 + 0.02, is_bevel_w=True)

    beam_xs = spline.sample_xs(core_x0, core_x1, step=2.1, extra_xs=[core_x0, x0, x1, core_x1])
    for bi in range(len(beam_xs) - 1):
        xa, xb = beam_xs[bi], beam_xs[bi + 1]
        _emit_twin_flanged_girder_seg(xa, xa, xb, xb)
        xm = 0.5 * (xa + xb)
        if x0 - 0.14 <= xm <= x1 + 0.14:
            wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xm)
            u_b, v_b = Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0))
            seg_l = abs(xb - xa)
            ne = n_edge_fn(xm)
            if not is_south:
                # Slim recessed ridge purlin strictly under the two-slope North roof
                pg_m = v7.w2b(wx + nx * (ne + n_c_mid), wy + 2.970, wz + nz * (ne + n_c_mid), anc_x, anc_y, anc_z)
                v7.add_box_frame(ab, pg_m, u_b, v_b, seg_l * 0.504, 0.030, pg_m.z - 0.005, pg_m.z + 0.142, M["STRUCT_GREY"])
            # Dark DB 703 longitudinal eave fascia purlins directly under Trapezblech eaves
            eave_specs = (
                [(n_f_off + side_sign * 0.035, 2.432), (n_b_off - side_sign * 0.035, 2.850)]
                if is_south else
                [(n_f_off + side_sign * 0.035, 2.912), (n_b_off - side_sign * 0.035, 2.852)]
            )
            for dn_ef, dy_ef in eave_specs:
                p_ef = v7.w2b(wx + nx * (ne + dn_ef), wy + dy_ef, wz + nz * (ne + dn_ef), anc_x, anc_y, anc_z)
                v7.add_box_frame(ab, p_ef, u_b, v_b, seg_l * 0.505, 0.022, p_ef.z - 0.028, p_ef.z + 0.024, M["STRUCT_GREY"])

    if has_east_h:
        _emit_twin_flanged_girder_seg(core_x1, core_x1, x_top1, x_bot1, is_bevel_e=True)
    else:
        _emit_twin_flanged_girder_seg(x_top1 - 0.02, x_bot1 - 0.02, x_top1, x_bot1, is_bevel_e=True)

    # 3. Twin Center-Spine Steel Columns (2 vertical U-channels 0.22 m apart!), Transverse Vitrine Frames,
    #    Tapered Triangular Quertraeger Cross-Arms, Collars, Bin & Open-Sided Bays (1:1 09_south_platform_wikimedia_fullres.png!):
    #    - 85% of canopy bays are 100% OPEN-SIDED (zero continuous glass wall on either North or South platform!)
    #    - North Platform (is_south=False): ZERO longitudinal glass walls, only transverse vitrines & open benches
    #    - South Platform (is_south=True): ONLY two separated short single-bay windbreaks near the eastern waiting end
    #      (bays 4 & 5), each with a ~0.55 m grey precast concrete lower knee-wall plinth topped by ultra-clear BLEND glass!
    col_xs = [x0 + (x1 - x0) * (k / float(n_bays)) for k in range(n_bays + 1)]
    glass_bays = ({3, 4} if n_bays <= 6 else {4, 5}) if is_south else set()
    bench_bays = ({3, 4} if n_bays <= 6 else {4, 5}) if is_south else ({2, 5, 8} if n_bays >= 9 else {2, 5})
    vitrine_cols = ({1, 3} if n_bays <= 6 else {2, 4}) if is_south else ({2, 5, 8} if n_bays >= 9 else {2, 5})
    y_gird_bot = 2.440 if is_south else 2.750
    col_top_dh = 2.185 if is_south else 2.495

    for k, xc in enumerate(col_xs):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xc)
        u_v, v_v = Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0))
        ne = n_edge_fn(xc)
        p_base = v7.w2b(wx + nx * (ne + n_c_mid), wy + 0.26, wz + nz * (ne + n_c_mid), anc_x, anc_y, anc_z)

        # Comment #36: Single flat bolted STRUCT_GREY steel baseplate (0.14 x 0.30 x 0.018 m) flush on paving (ZERO black boots!)
        v7.add_box_frame(ab, p_base, u_v, v_v, 0.070, 0.150, p_base.z - 0.78, p_base.z + 0.018, M["STRUCT_GREY"])
        for sb_u in (-0.048, +0.048):
            for sb_v in (-0.125, +0.125):
                pb_bolt = p_base + u_v * sb_u + v_v * sb_v
                v7.add_box_frame(ab, pb_bolt, u_v, v_v, 0.010, 0.010, p_base.z + 0.018, p_base.z + 0.028, M["STRUCT_GREY"])
        for dn_c in (n_c_off1, n_c_off2):
            pc = v7.w2b(wx + nx * (ne + dn_c), wy + 0.26, wz + nz * (ne + dn_c), anc_x, anc_y, anc_z)
            v7.add_h_profile_column(
                ab, pc, u_v, v_v, pc.z + 0.018, pc.z + col_top_dh, M["STRUCT_GREY"],
                w_u=0.084, w_v=0.068, tf=0.013, tw=0.010,
            )
        # 4 horizontal batten tie-plates (Bindebleche) bridging the 0.22 m twin-leg slot!
        for dh_tie in ((0.44, 0.98, 1.52, 2.04) if is_south else (0.48, 1.10, 1.72, 2.30)):
            v7.add_box_frame(
                ab, p_base, u_v, v_v, 0.042, 0.082,
                p_base.z + dh_tie - 0.036, p_base.z + dh_tie + 0.036, M["STRUCT_GREY"],
            )
            v7.add_box_frame(
                ab, p_base, u_v, v_v, 0.030, 0.030,
                p_base.z + 0.018, p_base.z + dh_tie - 0.036, M["STRUCT_GREY"],
            )
        # Keep downspout strictly on interior column k == 3 so end/vitrine columns show crisp open twin-post slots!
        if k == 3:
            v7.add_cylinder_seg(
                ab, p_base + Vector((0, 0, 0.02)), p_base + Vector((0, 0, col_top_dh - 0.005)),
                0.021, M["BASE_COLLAR"], n_sides=8,
            )

        # TWO Tapered Triangular Steel Cantilever Cross-Arms (Quertraeger) at EVERY twin column!
        p_wy = v7.w2b(wx, wy, wz, anc_x, anc_y, anc_z).z
        dn_tr_root = n_c_mid - side_sign * 0.112
        dn_tr_tip = n_f_off + side_sign * 0.02
        p_tr_root = v7.w2b(wx + nx * (ne + dn_tr_root), wy, wz + nz * (ne + dn_tr_root), anc_x, anc_y, anc_z)
        p_tr_tip = v7.w2b(wx + nx * (ne + dn_tr_tip), wy, wz + nz * (ne + dn_tr_tip), anc_x, anc_y, anc_z)
        add_tapered_quertraeger_arm(
            ab, p_tr_root, p_tr_tip, u_v,
            z_bot_root=p_wy + y_gird_bot, z_top_root=p_wy + (_roof_y_rel(dn_tr_root) - 0.004),
            z_bot_tip=p_wy + (_roof_y_rel(dn_tr_tip) - 0.068), z_top_tip=p_wy + (_roof_y_rel(dn_tr_tip) - 0.002),
            mat_idx=M["STRUCT_GREY"],
        )
        dn_bk_root = n_c_mid + side_sign * 0.112
        dn_bk_tip = n_b_off - side_sign * 0.02
        p_bk_root = v7.w2b(wx + nx * (ne + dn_bk_root), wy, wz + nz * (ne + dn_bk_root), anc_x, anc_y, anc_z)
        p_bk_tip = v7.w2b(wx + nx * (ne + dn_bk_tip), wy, wz + nz * (ne + dn_bk_tip), anc_x, anc_y, anc_z)
        add_tapered_quertraeger_arm(
            ab, p_bk_root, p_bk_tip, u_v,
            z_bot_root=p_wy + y_gird_bot, z_top_root=p_wy + (_roof_y_rel(dn_bk_root) - 0.004),
            z_bot_tip=p_wy + (_roof_y_rel(dn_bk_tip) - 0.072), z_top_tip=p_wy + (_roof_y_rel(dn_bk_tip) - 0.002),
            mat_idx=M["STRUCT_GREY"],
        )

        # Waist-high rounded medium-grey waste bin mounted on WEST face of Column 2 (k == 1) & Column 4 (k == 3)
        if k in (1, 3):
            p_bin = p_base - u_v * 0.168
            v7.add_cylinder_seg(ab, p_bin + Vector((0, 0, 0.50)), p_bin + Vector((0, 0, 0.96)), 0.120, M["BIN_GREY"], n_sides=12)
            v7.add_cylinder_seg(ab, p_bin + Vector((0, 0, 0.96)), p_bin + Vector((0, 0, 1.05)), 0.124, M["BASE_COLLAR"], n_sides=12)
            v7.add_cylinder_seg(ab, p_bin - Vector((0, 0, 1.15)), p_bin + Vector((0, 0, 0.52)), 0.030, M["STRUCT_GREY"], n_sides=8)
            v7.add_box_frame(ab, p_base - u_v * 0.080, u_v, v_v, 0.042, 0.084, p_base.z + 0.54, p_base.z + 1.00, M["BASE_COLLAR"])

        # Comment #37: Forensic 1:1 Transverse Timetable Vitrine Frame:
        # Single slim outer square steel post (0.048 x 0.048 m at n_c_off2 + side_sign * 0.56), double-sided glass
        # timetable case spanning n_c_off2 .. dn_vit_out, and royal-blue header valance reaching underside of sloped cross-arm!
        if k in vitrine_cols:
            dn_vit_out = n_c_off2 + side_sign * 0.560
            pvf = v7.w2b(wx + nx * (ne + dn_vit_out), wy + 0.256, wz + nz * (ne + dn_vit_out), anc_x, anc_y, anc_z)
            # Interpolate exact cross-arm underside elevation at dn_vit_out
            t_arm_v = (abs(dn_vit_out) - abs(dn_bk_root)) / max(0.05, abs(dn_bk_tip) - abs(dn_bk_root))
            y_arm_bot_v = y_gird_bot + ((_roof_y_rel(dn_bk_tip) - 0.072) - y_gird_bot) * max(0.0, min(1.0, t_arm_v))
            z_arm_hit = (p_wy + y_arm_bot_v) - pvf.z
            v7.add_box_frame(ab, pvf, u_v, v_v, 0.045, 0.045, pvf.z - 1.25, pvf.z + 0.015, M["STRUCT_GREY"])
            v7.add_box_frame(ab, pvf, u_v, v_v, 0.024, 0.024, pvf.z + 0.015, pvf.z + z_arm_hit + 0.01, M["STRUCT_GREY"])

            dn_case = 0.5 * (n_c_off2 + dn_vit_out)
            half_span_v = 0.5 * abs(dn_vit_out - n_c_off2) - 0.022
            p_case = v7.w2b(wx + nx * (ne + dn_case), wy + 0.258, wz + nz * (ne + dn_case), anc_x, anc_y, anc_z)
            m_vblue = M["DFI_BLUE"] if "DFI_BLUE" in M else M["DFI_NAVY"]
            case_top_dh = 1.88 if is_south else 2.00
            v7.add_box_frame(ab, p_case, u_v, v_v, 0.036, half_span_v, p_case.z + 0.54, p_case.z + case_top_dh, m_vblue)
            v7.add_box_frame(ab, p_case, u_v, v_v, 0.039, half_span_v - 0.018, p_case.z + 0.59, p_case.z + case_top_dh - 0.06, M["ANTHRACITE"])
            for fn_t in (-u_v, u_v):
                r_t = up.cross(fn_t).normalized()
                v7.add_uv_quad(
                    ab, p_case + Vector((0, 0, 0.5 * (0.59 + case_top_dh - 0.06))) + fn_t * 0.042,
                    r_t, fn_t, 2.0 * (half_span_v - 0.028), (case_top_dh - 0.71), M["ATLAS"], v7.UV_ATLAS["TIMETABLE"],
                )
            # Royal-blue transverse header valance extending cleanly right up to the underside of the sloped cross-arm!
            t_arm_h = (abs(dn_case) - abs(dn_bk_root)) / max(0.05, abs(dn_bk_tip) - abs(dn_bk_root))
            y_arm_bot_h = y_gird_bot + ((_roof_y_rel(dn_bk_tip) - 0.072) - y_gird_bot) * max(0.0, min(1.0, t_arm_h))
            z_hdr_top = (p_wy + y_arm_bot_h) - p_case.z
            v7.add_box_frame(ab, p_case, u_v, v_v, 0.022, half_span_v + 0.015, p_case.z + (2.00 if is_south else 2.20), p_case.z + z_hdr_top + 0.01, m_vblue)

        # Short separated single-bay windbreak enclosures ONLY on South Platform eastern bays (bays 4 & 5):
        # ~0.55 m precast grey concrete lower knee-wall plinth + genuinely transparent clear glass above (NOT a continuous wall!)
        if k in glass_bays and (k + 1) < len(col_xs):
            xc2 = col_xs[k + 1]
            xm = 0.5 * (xc + xc2)
            bay_l = abs(xc2 - xc)
            wxm, wym, wzm, txm, tzm, nxm, nzm = spline.sample_x(xm)
            um, vm = Vector((txm, -tzm, 0.0)), Vector((nxm, -nzm, 0.0))
            ne_m = n_edge_fn(xm)
            pw_c = v7.w2b(wxm + nxm * (ne_m + n_c_mid), wym + 0.26, wzm + nzm * (ne_m + n_c_mid), anc_x, anc_y, anc_z)
            half_gl = bay_l * 0.335
            plinth_h = 0.55
            glass_top = 2.08 if is_south else 2.22

            # 0.55 m grey precast concrete knee-wall plinth + short 0.26 m rear cheek returns + dark sill cap
            v7.add_box_frame(ab, pw_c, um, vm, half_gl, 0.075, pw_c.z - 0.95, pw_c.z + plinth_h, M["CURB_WHITE"])
            v7.add_box_frame(ab, pw_c, um, vm, half_gl + 0.008, 0.082, pw_c.z + plinth_h, pw_c.z + plinth_h + 0.024, M["CONC_DARK"])
            for s_end in (-half_gl + 0.065, +half_gl - 0.065):
                p_chk = pw_c + um * s_end + vm * (side_sign * 0.13)
                v7.add_box_frame(ab, p_chk, um, vm, 0.065, 0.13, pw_c.z - 0.95, pw_c.z + plinth_h, M["CURB_WHITE"])
                v7.add_box_frame(ab, p_chk, um, vm, 0.022, 0.125, pw_c.z + plinth_h + 0.02, pw_c.z + glass_top + 0.03, M["STRUCT_GREY"])

            # Slim DB 703 steel mullions & top rail framing genuinely transparent clear glass (alpha ~ 0.16)
            v7.add_box_frame(ab, pw_c, um, vm, half_gl, 0.026, pw_c.z + plinth_h + 0.024, pw_c.z + plinth_h + 0.052, M["STRUCT_GREY"])
            v7.add_box_frame(ab, pw_c, um, vm, half_gl, 0.028, pw_c.z + glass_top, pw_c.z + glass_top + 0.042, M["STRUCT_GREY"])
            for s_im in (-half_gl, -half_gl * 0.333, +half_gl * 0.333, +half_gl):
                v7.add_box_frame(ab, pw_c + um * s_im, um, vm, 0.020, 0.026, pw_c.z + plinth_h + 0.02, pw_c.z + glass_top + 0.03, M["STRUCT_GREY"])
            g_l = pw_c - um * (half_gl - 0.022) + Vector((0, 0, plinth_h + 0.052))
            g_r = pw_c + um * (half_gl - 0.022) + Vector((0, 0, plinth_h + 0.052))
            g_h = glass_top - (plinth_h + 0.052)
            gn = Vector((-nxm * side_sign, nzm * side_sign, 0.0))
            v7.add_quad_dir(
                ab, g_l, g_r, g_r + Vector((0, 0, g_h)), g_l + Vector((0, 0, g_h)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["GLASS"], gn,
            )

        if k in bench_bays and (k + 1) < len(col_xs):
            xc2_b = col_xs[k + 1]
            xm_b = 0.5 * (xc + xc2_b)
            wxm_b, wym_b, wzm_b, txm_b, tzm_b, nxm_b, nzm_b = spline.sample_x(xm_b)
            um_b, vm_b = Vector((txm_b, -tzm_b, 0.0)), Vector((nxm_b, -nzm_b, 0.0))
            ne_mb = n_edge_fn(xm_b)
            pb_pt = v7.w2b(
                wxm_b + nxm_b * (ne_mb + n_c_off1 - side_sign * 0.24),
                wym_b + 0.26,
                wzm_b + nzm_b * (ne_mb + n_c_off1 - side_sign * 0.24),
                anc_x, anc_y, anc_z,
            )
            for du_b in (-0.52, 0.52):
                v7.add_box_frame(ab, pb_pt + um_b * du_b, um_b, vm_b, 0.06, 0.13, pb_pt.z - 0.85, pb_pt.z + 0.02, M["BENCH_BASE"])
            v7.add_box_frame(ab, pb_pt, um_b, vm_b, 0.64, 0.15, pb_pt.z, pb_pt.z + 0.43, M["BENCH_BASE"])
            v7.add_box_frame(ab, pb_pt, um_b, vm_b, 0.72, 0.19, pb_pt.z + 0.43, pb_pt.z + 0.475, M["BENCH_DARK"])
            pb_bk = pb_pt + vm_b * (side_sign * 0.17)
            v7.add_box_frame(ab, pb_bk, um_b, vm_b, 0.72, 0.025, pb_pt.z + 0.475, pb_pt.z + 0.80, M["BENCH_DARK"])

    # 4. 90-Degree Rotated Tubular (H) Arches ALONG the Beveled Cantilevered Girder!
    #    FORENSIC FIX (Image 4):
    #      - Inner leg sits directly above Column 1 (+0.04 m) and TERMINATES ON TOP OF THE LONGITUDINAL GIRDER
    #        (wy + 2.970 m -> ZERO silver pipe extending down next to Column 1!)
    #      - ONLY the outer leg (+1.24 m, 1.20 m hoop span) extends down to the platform paving!
    h_specs = []
    if has_west_h:
        h_specs.append((x0, -1.0, west_h_buttons))
    if has_east_h:
        h_specs.append((x1, +1.0, east_h_buttons))

    for x_col_end, end_sgn, has_btns in h_specs:
        x_leg_in = x_col_end + end_sgn * 0.04
        x_leg_out = x_col_end + end_sgn * 1.24
        x_arch_c = 0.5 * (x_leg_in + x_leg_out)
        arch_half = 0.5 * abs(x_leg_out - x_leg_in)  # 0.60 m -> 1.20 m arch span along girder!

        wxh, wyh, wzh, txh, tzh, nxh, nzh = spline.sample_x(x_arch_c)
        uh = Vector((txh, -tzh, 0.0)).normalized()
        vh = Vector((nxh, -nzh, 0.0)).normalized()
        ne_h = n_edge_fn(x_arch_c)
        ph = v7.w2b(wxh + nxh * (ne_h + n_c_mid), wyh + 0.26, wzh + nzh * (ne_h + n_c_mid), anc_x, anc_y, anc_z)
        z_spring = 3.16 if is_south else 3.44
        z_girder_top_rel = (2.660 if is_south else 2.970) - 0.260

        # Comment #41: Outer (H) leg, inner stub, arch ring & struts painted in STRUCT_GREY matching canopy columns 1:1!
        p_leg_out = ph + uh * (end_sgn * arch_half)
        v7.add_cylinder_seg(ab, p_leg_out - Vector((0, 0, 0.04)), p_leg_out + Vector((0, 0, 0.014)), 0.072, M["STRUCT_GREY"], n_sides=12)
        v7.add_cylinder_seg(ab, p_leg_out + Vector((0, 0, 0.012)), p_leg_out + Vector((0, 0, z_spring)), 0.046, M["STRUCT_GREY"], n_sides=12)

        # Inner leg TERMINATES ON TOP OF THE LONGITUDINAL GIRDER directly above Column 1 (ZERO lower half!)
        p_leg_in = ph - uh * (end_sgn * arch_half)
        v7.add_cylinder_seg(
            ab,
            p_leg_in + Vector((0, 0, z_girder_top_rel - 0.004)),
            p_leg_in + Vector((0, 0, z_girder_top_rel + 0.026)),
            0.058, M["STRUCT_GREY"], n_sides=10,
        )
        v7.add_cylinder_seg(
            ab,
            p_leg_in + Vector((0, 0, z_girder_top_rel + 0.018)),
            p_leg_in + Vector((0, 0, z_spring)),
            0.046, M["STRUCT_GREY"], n_sides=12,
        )

        n_arc = 16
        for ai in range(n_arc):
            a0 = math.pi * (ai / float(n_arc))
            a1 = math.pi * ((ai + 1) / float(n_arc))
            q0 = ph + uh * (arch_half * math.cos(a0)) + Vector((0, 0, z_spring + arch_half * math.sin(a0)))
            q1 = ph + uh * (arch_half * math.cos(a1)) + Vector((0, 0, z_spring + arch_half * math.sin(a1)))
            v7.add_cylinder_seg(ab, q0, q1, 0.046, M["STRUCT_GREY"], n_sides=10)

        p_disc = ph + Vector((0, 0, z_spring - 0.02))
        add_h_drum_v12(ab, p_disc, uh, vh, radius=0.41, half_t=0.082, M=M, n_seg=24)
        for ang_b in (0.0, 0.5 * math.pi, math.pi):
            dir_r = uh * math.cos(ang_b) + up * math.sin(ang_b)
            v7.add_cylinder_seg(ab, p_disc + dir_r * 0.40, p_disc + dir_r * arch_half, 0.018, M["STRUCT_GREY"], n_sides=6)

        if has_btns:
            p_btn = p_leg_out + uh * (end_sgn * 0.066)
            z_btn_cuts = (-0.95, 0.96, 1.18, 1.54, 1.76, 1.80)
            for zi_b in range(len(z_btn_cuts) - 1):
                v7.add_cylinder_seg(
                    ab,
                    Vector((p_btn.x, p_btn.y, p_leg_out.z + z_btn_cuts[zi_b])),
                    Vector((p_btn.x, p_btn.y, p_leg_out.z + z_btn_cuts[zi_b + 1])),
                    0.022, M["STRUCT_GREY"], n_sides=8,
                )
            for z_b0, z_b1 in [(0.96, 1.18), (1.54, 1.76)]:
                v7.add_box_frame(ab, p_btn, uh, vh, 0.052, 0.056, p_leg_out.z + z_b0, p_leg_out.z + z_b1, M["TASTER_YEL"])
                zc_b = p_leg_out.z + 0.5 * (z_b0 + z_b1)
                v7.add_box_frame(ab, p_btn + uh * (end_sgn * 0.048), uh, vh, 0.010, 0.026, zc_b - 0.032, zc_b + 0.032, M["BASE_COLLAR"])

    # 5. Authentic slim dark-charcoal 'Baunatal-Stadtmitte' nameplate centered under Bay 0 spine girder
    add_canopy_nameplate_v12(ab, spline, anc_x, anc_y, anc_z, M, col_xs, n_edge_fn, n_c_mid, dy_name=(2.25 if is_south else 2.55))
    # Grounding hanger bracket welding the Bay-0 nameplate assembly directly to the longitudinal girder
    x_name_nm = 0.5 * (col_xs[0] + col_xs[1])
    x_beam_near = min(beam_xs, key=lambda xb: abs(xb - x_name_nm))
    dy_nm = 2.25 if is_south else 2.55
    x_strap_nm = x_name_nm + (-0.52 if x_beam_near < x_name_nm else 0.52)

    def _nm_pt(xq):
        wxq, wyq, wzq, txq, tzq, nxq, nzq = spline.sample_x(xq)
        neq = n_edge_fn(xq)
        return v7.w2b(wxq + nxq * (neq + n_c_mid), wyq + dy_nm, wzq + nzq * (neq + n_c_mid), anc_x, anc_y, anc_z)

    p_sa = _nm_pt(x_strap_nm)
    p_sb = _nm_pt(x_beam_near)
    arm_v = p_sb - p_sa
    arm_v.z = 0.0
    arm_len = arm_v.length
    if arm_len > 1e-3:
        u_br = arm_v / arm_len
        v_br = Vector((-u_br.y, u_br.x, 0.0))
        dv_arm = abs((p_sb.x - p_sa.x) * v_br.x + (p_sb.y - p_sa.y) * v_br.y)
        p_br_c = p_sa.lerp(p_sb, 0.5)
        v7.add_box_frame(
            ab, p_br_c, u_br, v_br, 0.5 * arm_len + 0.040, 0.5 * dv_arm + 0.032,
            p_sa.z + 0.118, p_sa.z + 0.252, M["STRUCT_GREY"],
        )


def add_umlaufsperre_v12(ab, spline, anc_x, anc_y, anc_z, M, runs, n_edge_fn, deck_dh_fn=None):
    """Authentic 6.4 cm white tubular steel Umlaufsperre pedestrian chicane barriers with bold
    crimson-red reflective bands on top rail, middle rail, AND vertical corner/mid posts!"""
    def _striped_horiz_pipe(p0, p1, r=0.032):
        L = (p1 - p0).length
        if L < 0.08:
            return
        n_seg = max(3, int(round(L / 0.34)))
        for k in range(n_seg):
            a = p0.lerp(p1, k / float(n_seg))
            b = p0.lerp(p1, (k + 1) / float(n_seg))
            mk = M["RED_SIGN"] if (k % 2 == 1) else M["WHITE_STRIPE"]
            v7.add_cylinder_seg(ab, a, b, r, mk, n_sides=10)

    def _striped_vert_post(p_base, h_top=1.03, r=0.031):
        # Base mounting flange + white steel post with TWO bold red reflective bands
        v7.add_cylinder_seg(ab, p_base - Vector((0, 0, 0.65)), p_base + Vector((0, 0, 0.025)), r * 1.45, M["BASE_COLLAR"], n_sides=10)
        bands = [
            (0.02, 0.24, M["WHITE_STRIPE"]),
            (0.24, 0.45, M["RED_SIGN"]),
            (0.45, 0.67, M["WHITE_STRIPE"]),
            (0.67, 0.88, M["RED_SIGN"]),
            (0.88, h_top, M["WHITE_STRIPE"]),
        ]
        for z0, z1, mk in bands:
            v7.add_cylinder_seg(ab, p_base + Vector((0, 0, z0)), p_base + Vector((0, 0, z1)), r, mk, n_sides=10)

    for xa, dn_a, xb, dn_b in runs:
        wxa, wya, wza, _, _, nxa, nza = spline.sample_x(xa)
        wxb, wyb, wzb, _, _, nxb, nzb = spline.sample_x(xb)
        dha = deck_dh_fn(xa) if deck_dh_fn else 0.26
        dhb = deck_dh_fn(xb) if deck_dh_fn else 0.26
        na = n_edge_fn(xa) + dn_a
        nb = n_edge_fn(xb) + dn_b
        pa = v7.w2b(wxa + nxa * na, wya + dha, wza + nza * na, anc_x, anc_y, anc_z)
        pb_pt = v7.w2b(wxb + nxb * nb, wyb + dhb, wzb + nzb * nb, anc_x, anc_y, anc_z)
        h_top = 1.03
        h_mid = 0.54
        _striped_horiz_pipe(pa + Vector((0, 0, h_top)), pb_pt + Vector((0, 0, h_top)), 0.032)
        _striped_horiz_pipe(pa + Vector((0, 0, h_mid)), pb_pt + Vector((0, 0, h_mid)), 0.027)
        span_len = (pb_pt - pa).length
        post_ts = [0.0, 0.5, 1.0] if span_len > 1.75 else [0.0, 1.0]
        for t in post_ts:
            _striped_vert_post(pa.lerp(pb_pt, t), h_top=h_top, r=0.031)


def add_blue_crossing_sign_v12(ab, spline, anc_x, anc_y, anc_z, M, x_pos, dn_off, n_edge_fn, deck_dh=0.26):
    """Galvanized tubular post carrying the compact borderless 0.24 x 0.32 m royal-blue vertical
    crossing sign mounted lower (z ~ 1.78 m, well below girder!) right beside/behind the outer
    (H) arch leg where the red/white barrier begins (Comment #16)."""
    wx, wy, wz, tx, tz, nx, nz = spline.sample_x(x_pos)
    u_d = Vector((tx, -tz, 0.0)).normalized()
    v_d = Vector((nx, -nz, 0.0)).normalized()
    n_tot = n_edge_fn(x_pos) + dn_off
    p_base = v7.w2b(wx + nx * n_tot, wy + deck_dh, wz + nz * n_tot, anc_x, anc_y, anc_z)

    v7.add_cylinder_seg(ab, p_base - Vector((0, 0, 0.65)), p_base + Vector((0, 0, 0.022)), 0.044, M["BASE_COLLAR"], n_sides=10)
    v7.add_cylinder_seg(ab, p_base + Vector((0, 0, 0.02)), p_base + Vector((0, 0, 1.95)), 0.026, M["GALV"], n_sides=10)
    n_sign = (-u_d * 0.58 - v_d * 0.81).normalized()
    r_sign = Vector((0.0, 0.0, 1.0)).cross(n_sign).normalized()
    p_pl = p_base + Vector((0, 0, 1.78))
    v7.add_box_frame(ab, p_pl, r_sign, n_sign, 0.12, 0.008, p_pl.z - 0.16, p_pl.z + 0.16, M["GALV"])
    for sgn in (1.0, -1.0):
        v7.add_uv_quad(
            ab, p_pl + n_sign * (sgn * 0.011), r_sign * sgn, n_sign * sgn,
            0.24, 0.32, M["STVO_SIGNS"], UV_STVO_BLUE_CROSS,
        )


def add_north_verge_stvo_posts(ab, rsurf, anc_x, anc_y, anc_z, M):
    """Places the two authentic compact 0.48 m StVO Zeichen 250 ('Verbot fuer Fahrzeuge aller Art')
    discs with readable 'Linienverkehr frei' white Zusatzzeichen sub-plates back on the green
    planting/lawn edges flanking the Radsatz (Wheelset Island) bus-loop entrance (far-left background
    of 09_south_platform_wikimedia_fullres.png), leaving the bus-lane curb in front of Kundenzentrum
    (01_booth_nov2024_west.png) and foreground island 100% clear of road signs and bare poles!"""
    up = Vector((0.0, 0.0, 1.0))
    specs = [
        (680.4, -37.60),
        (689.6, -38.80),
    ]
    # Face SSW toward incoming traffic approaching the Radsatz bus-loop throat & compare_04 camera!
    n_face = Vector((-0.44, -0.90, 0.0)).normalized()
    r_dir = up.cross(n_face).normalized()

    for wx, wz in specs:
        wy = rsurf.road_y(wx, wz) + 0.14
        p_base = v7.w2b(wx, wy, wz, anc_x, anc_y, anc_z)
        # Galvanized post terminates cleanly behind top of Zeichen 250 disc (ZERO headless pole stub!)
        v7.add_cylinder_seg(ab, p_base - Vector((0, 0, 0.65)), p_base + Vector((0, 0, 2.22)), 0.026, M["GALV"], n_sides=10)

        # Compact 0.48 m diameter StVO Zeichen 250 red-ring white disc (rad = 0.24 m)
        p_disc = p_base + Vector((0, 0, 2.02))
        rad = 0.24
        u0, v0, u1, v1 = UV_STVO_250_DISC
        uc, vc, ru, rv = 0.5 * (u0 + u1), 0.5 * (v0 + v1), (u1 - u0) * 0.49, (v1 - v0) * 0.49
        n_g = 18
        c_bk = p_disc - n_face * 0.011
        c_fr = p_disc + n_face * 0.011
        for k in range(n_g):
            a0 = 2.0 * math.pi * k / n_g
            a1 = 2.0 * math.pi * ((k + 1) % n_g) / n_g
            p0 = c_fr + r_dir * (math.cos(a0) * rad) + up * (math.sin(a0) * rad)
            p1 = c_fr + r_dir * (math.cos(a1) * rad) + up * (math.sin(a1) * rad)
            uv0 = (uc + math.cos(a0) * ru, vc + math.sin(a0) * rv)
            uv1 = (uc + math.cos(a1) * ru, vc + math.sin(a1) * rv)
            if (p0 - c_fr).cross(p1 - c_fr).dot(n_face) >= 0.0:
                ab.add_poly([c_fr, p0, p1], [(uc, vc), uv0, uv1], M["STVO_SIGNS"])
            else:
                ab.add_poly([c_fr, p1, p0], [(uc, vc), uv1, uv0], M["STVO_SIGNS"])
            b0 = c_bk + r_dir * (math.cos(a0) * rad) + up * (math.sin(a0) * rad)
            b1 = c_bk + r_dir * (math.cos(a1) * rad) + up * (math.sin(a1) * rad)
            if (b1 - c_bk).cross(b0 - c_bk).dot(-n_face) >= 0.0:
                ab.add_poly([c_bk, b1, b0], [(0.5, 0.5), (0.6, 0.5), (0.5, 0.6)], M["GALV"])
            else:
                ab.add_poly([c_bk, b0, b1], [(0.5, 0.5), (0.5, 0.6), (0.6, 0.5)], M["GALV"])

        # Crisp readable white rectangular "Linienverkehr / frei" Zusatzzeichen sub-plate below disc
        p_zus = p_base + Vector((0, 0, 1.63))
        v7.add_box_frame(ab, p_zus, r_dir, n_face, 0.185, 0.009, p_zus.z - 0.105, p_zus.z + 0.105, M["GALV"])
        v7.add_uv_quad(ab, p_zus + n_face * 0.012, r_dir, n_face, 0.36, 0.20, M["STVO_SIGNS"], UV_STVO_ZUSATZ)


# ==============================================================================
# CURB & SIDEWALK HELPERS FOR ZOB PLAZA GROUND
# ==============================================================================
def add_low_granite_curb_run(ab, xs, z_curb_fn, y_road_fn, anc_x, anc_y, anc_z, M, curb_h=0.095, curb_w=0.22):
    """Segmented 1.0 m low granite curb bordering grass verge on north edge of west bus loop."""
    up = Vector((0.0, 0.0, 1.0))
    dense_xs = [xs[0]]
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        n_sub = max(1, int(round(abs(xb - xa) / 1.0)))
        for k in range(1, n_sub + 1):
            dense_xs.append(xa + (xb - xa) * (k / float(n_sub)))

    prev = None
    s_acc = 0.0
    for i, xq in enumerate(dense_xs):
        zc = z_curb_fn(xq)
        zb = zc - curb_w
        yr = y_road_fn(xq, zc)
        yt = yr + curb_h
        ys = yr - 0.35
        cur = (
            v7.w2b(xq, ys, zc + 0.02, anc_x, anc_y, anc_z),
            v7.w2b(xq, yt - 0.016, zc + 0.014, anc_x, anc_y, anc_z),
            v7.w2b(xq, yt, zc - 0.018, anc_x, anc_y, anc_z),
            v7.w2b(xq, yt + 0.004, zb, anc_x, anc_y, anc_z),
            v7.w2b(xq, ys, zb, anc_x, anc_y, anc_z),
        )
        if prev is not None:
            ds = abs(xq - dense_xs[i - 1])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            v7.add_quad_dir(ab, prev[0], cur[0], cur[1], prev[1],
                            [(s0 * 0.75, 0.0), (s1 * 0.75, 0.0), (s1 * 0.75, 0.45), (s0 * 0.75, 0.45)],
                            M["GRANITE_CURB"], Vector((0.0, -1.0, 0.0)))
            v7.add_quad_dir(ab, prev[1], cur[1], cur[2], prev[2],
                            [(s0 * 0.75, 0.45), (s1 * 0.75, 0.45), (s1 * 0.75, 0.55), (s0 * 0.75, 0.55)],
                            M["GRANITE_CURB"], Vector((0.0, -0.7, 0.7)).normalized())
            v7.add_quad_dir(ab, prev[2], cur[2], cur[3], prev[3],
                            [(s0 * 0.75, 0.0), (s1 * 0.75, 0.0), (s1 * 0.75, 0.25), (s0 * 0.75, 0.25)],
                            M["GRANITE_CURB"], up)
            v7.add_quad_dir(ab, prev[4], cur[4], cur[3], prev[3],
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], Vector((0.0, 1.0, 0.0)))
            if i < len(dense_xs) - 1:
                j0 = v7.w2b(xq - 0.009, yt + 0.005, zc - 0.014, anc_x, anc_y, anc_z)
                j1 = v7.w2b(xq + 0.009, yt + 0.005, zc - 0.014, anc_x, anc_y, anc_z)
                j2 = v7.w2b(xq + 0.009, yt + 0.005, zb + 0.004, anc_x, anc_y, anc_z)
                j3 = v7.w2b(xq - 0.009, yt + 0.005, zb + 0.004, anc_x, anc_y, anc_z)
                v7.add_quad_dir(ab, j0, j1, j2, j3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
        prev = cur


def add_raised_median_curb_v12(ab, x0, x1, z_curb_fn, y_road_fn, anc_x, anc_y, anc_z, M, curb_h=0.128, curb_w=0.26):
    """Visible 12.8 cm raised light-grey segmented concrete curb along the north edge of the
    trackside grass strip (Comment #33!), visible from BOTH the bus lane AND compare_04!"""
    up = Vector((0.0, 0.0, 1.0))
    n_seg = max(4, int(round((x1 - x0) / 1.0)))
    xs = [x0 + (x1 - x0) * (k / float(n_seg)) for k in range(n_seg + 1)]
    prev = None
    s_acc = 0.0
    for i, xq in enumerate(xs):
        zc = z_curb_fn(xq)
        zb = zc + curb_w
        yr = y_road_fn(xq, zc)
        yt = yr + curb_h
        ys = yr - 0.36
        cur = (
            v7.w2b(xq, ys, zc - 0.02, anc_x, anc_y, anc_z),          # 0: north buried foot
            v7.w2b(xq, yt - 0.022, zc - 0.005, anc_x, anc_y, anc_z), # 1: north face upper
            v7.w2b(xq, yt, zc + 0.020, anc_x, anc_y, anc_z),         # 2: north chamfer top
            v7.w2b(xq, yt, zb - 0.018, anc_x, anc_y, anc_z),         # 3: south chamfer top
            v7.w2b(xq, yt - 0.050, zb + 0.008, anc_x, anc_y, anc_z), # 4: south visible lip above grass!
            v7.w2b(xq, ys, zb + 0.01, anc_x, anc_y, anc_z),          # 5: south buried skirt
        )
        if prev is not None:
            ds = abs(xq - xs[i - 1])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            v7.add_quad_dir(ab, prev[0], cur[0], cur[1], prev[1],
                            [(s0 * 0.8, 0), (s1 * 0.8, 0), (s1 * 0.8, 0.4), (s0 * 0.8, 0.4)],
                            M["LIGHT_CURB"], Vector((0.0, 1.0, 0.0)))
            v7.add_quad_dir(ab, prev[1], cur[1], cur[2], prev[2],
                            [(s0 * 0.8, 0.4), (s1 * 0.8, 0.4), (s1 * 0.8, 0.5), (s0 * 0.8, 0.5)],
                            M["LIGHT_CURB"], Vector((0.0, 0.7, 0.7)).normalized())
            v7.add_quad_dir(ab, prev[2], cur[2], cur[3], prev[3],
                            [(s0 * 0.8, 0), (s1 * 0.8, 0), (s1 * 0.8, 0.26), (s0 * 0.8, 0.26)],
                            M["LIGHT_CURB"], up)
            v7.add_quad_dir(ab, prev[3], cur[3], cur[4], prev[4],
                            [(s0 * 0.8, 0), (s1 * 0.8, 0), (s1 * 0.8, 0.12), (s0 * 0.8, 0.12)],
                            M["LIGHT_CURB"], Vector((0.0, -0.7, 0.7)).normalized())
            v7.add_quad_dir(ab, prev[5], cur[5], cur[4], prev[4],
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], Vector((0.0, -1.0, 0.0)))
            if i < len(xs) - 1:
                j0 = v7.w2b(xq - 0.009, yt + 0.004, zc + 0.015, anc_x, anc_y, anc_z)
                j1 = v7.w2b(xq + 0.009, yt + 0.004, zc + 0.015, anc_x, anc_y, anc_z)
                j2 = v7.w2b(xq + 0.009, yt + 0.004, zb - 0.012, anc_x, anc_y, anc_z)
                j3 = v7.w2b(xq - 0.009, yt + 0.004, zb - 0.012, anc_x, anc_y, anc_z)
                v7.add_quad_dir(ab, j0, j1, j2, j3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
        prev = cur


def add_north_buslane_sidewalk_v12(ab, x0, x1, z_curb_fn, z_back_fn, y_road_fn, anc_x, anc_y, anc_z, M, curb_h=0.12, taper_ends=True):
    """Paved medium-grey concrete-slab pedestrian sidewalk + 12 cm raised light-grey concrete curb
    on the NORTH edge of the asphalt bus lane (Comment #33: clearly visible across the tracks in compare_04!)."""
    up = Vector((0.0, 0.0, 1.0))
    n_seg = max(6, int(round((x1 - x0) / 1.0)))
    xs = [x0 + (x1 - x0) * (k / float(n_seg)) for k in range(n_seg + 1)]
    prev = None
    s_acc = 0.0
    for i, xq in enumerate(xs):
        zc = z_curb_fn(xq)
        zb = min(zc - 0.35, z_back_fn(xq))
        zi = zc - 0.24
        yr = y_road_fn(xq, zc)
        tf = 1.0
        if taper_ends:
            if xq - x0 < 1.6:
                tf = max(0.15, (xq - x0) / 1.6)
            elif x1 - xq < 1.6:
                tf = max(0.15, (x1 - xq) / 1.6)
        yt = yr + curb_h * tf
        ys = yr - 0.36
        w_slab = abs(zi - zb)
        cur = (
            v7.w2b(xq, yt + 0.015 * tf, zb, anc_x, anc_y, anc_z),       # 0: sidewalk back
            v7.w2b(xq, yt, zi, anc_x, anc_y, anc_z),                    # 1: curb inner top
            v7.w2b(xq, yt, zc - 0.022, anc_x, anc_y, anc_z),            # 2: curb front chamfer top
            v7.w2b(xq, yt - 0.022 * tf, zc, anc_x, anc_y, anc_z),       # 3: curb front face top
            v7.w2b(xq, ys, zc + 0.015, anc_x, anc_y, anc_z),            # 4: front buried skirt
            v7.w2b(xq, ys, zb, anc_x, anc_y, anc_z),                    # 5: back buried skirt
            w_slab, yt, zc, zi,
        )
        if prev is not None:
            ds = abs(xq - xs[i - 1])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            # Paved grey sidewalk slabs (fine 1.6 m PBR tiling)
            v7.add_quad_dir(
                ab, prev[0], cur[0], cur[1], prev[1],
                [(s0 * 0.62, 0.0), (s1 * 0.62, 0.0), (s1 * 0.62, cur[6] * 0.62), (s0 * 0.62, prev[6] * 0.62)],
                M["PLAT_SLAB"], up,
            )
            # Light-grey concrete curb top, chamfer & vertical face (facing SOUTH = -Y in Blender!)
            v7.add_quad_dir(ab, prev[1], cur[1], cur[2], prev[2],
                            [(s0 * 0.8, 0), (s1 * 0.8, 0), (s1 * 0.8, 0.24), (s0 * 0.8, 0.24)], M["LIGHT_CURB"], up)
            v7.add_quad_dir(ab, prev[2], cur[2], cur[3], prev[3],
                            [(s0 * 0.8, 0.24), (s1 * 0.8, 0.24), (s1 * 0.8, 0.30), (s0 * 0.8, 0.30)],
                            M["LIGHT_CURB"], Vector((0.0, -0.7, 0.7)).normalized())
            v7.add_quad_dir(ab, prev[4], cur[4], cur[3], prev[3],
                            [(s0 * 0.8, 0), (s1 * 0.8, 0), (s1 * 0.8, 0.45), (s0 * 0.8, 0.45)],
                            M["LIGHT_CURB"], Vector((0.0, -1.0, 0.0)))
            v7.add_quad_dir(ab, prev[5], cur[5], cur[0], prev[0],
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], Vector((0.0, 1.0, 0.0)))
            if i < len(xs) - 1:
                j0 = v7.w2b(xq - 0.009, yt + 0.003, zc - 0.015, anc_x, anc_y, anc_z)
                j1 = v7.w2b(xq + 0.009, yt + 0.003, zc - 0.015, anc_x, anc_y, anc_z)
                j2 = v7.w2b(xq + 0.009, yt + 0.003, zi + 0.005, anc_x, anc_y, anc_z)
                j3 = v7.w2b(xq - 0.009, yt + 0.003, zi + 0.005, anc_x, anc_y, anc_z)
                v7.add_quad_dir(ab, j0, j1, j2, j3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
        prev = cur


def add_north_loop_sidewalk_v16(
    ab, x_curb_fn, y_sidewalk_fn, anc_x, anc_y, anc_z, rsurf, M,
    x0=581.5, x1=686.5, width=1.95, curb_h=0.145,
    ramp_gaps=None, sw_ramp_fn=None, cen_ramp_fn=None, fsb=None,
):
    """Continuous pale-grey concrete pedestrian sidewalk + raised light concrete curbs along the
    north perimeter of the west ZOB bus loop (Comment 1: matching real_c02_north_sidewalk.png 1:1),
    with flush concrete crossing pads and white zebra bars overlaid across the Parkhaus SW & central ramp mouths."""
    up = Vector((0.0, 0.0, 1.0))
    gaps = ramp_gaps or []
    n_seg = max(12, int(round((x1 - x0) / 1.8)))
    xs_set = {round(x0 + (x1 - x0) * (k / float(n_seg)), 3) for k in range(n_seg + 1)}
    for g in gaps:
        ga, gb = g[0], g[1]
        xs_set.add(round(ga, 3))
        xs_set.add(round(gb, 3))
        n_sub = max(1, int(round((gb - ga) / 1.8)))
        for ks in range(1, n_sub):
            xs_set.add(round(ga + (gb - ga) * (ks / float(n_sub)), 3))
    xs_raw = sorted(xs_set)
    xs = [x for i, x in enumerate(xs_raw) if i == 0 or abs(x - xs_raw[i - 1]) > 0.12]

    def _is_in_gap(xm):
        for g in gaps:
            if g[0] <= xm <= g[1]:
                return True
        return False

    def _ramp_surface_y(wx, wz):
        if sw_ramp_fn is not None and 616.1 <= wx <= 626.5:
            return sw_ramp_fn(wx, wz)
        if cen_ramp_fn is not None and 647.1 <= wx <= 654.7:
            return cen_ramp_fn(wx, wz)
        return -999.0

    def _pad_top_y(wx, wz):
        yb = max(rsurf.road_y(wx, x_curb_fn(wx)) + curb_h, rsurf.hgt_y(wx, wz) + 0.045)
        yr = _ramp_surface_y(wx, wz)
        if yr > -900.0:
            yv = yr + 0.010
        else:
            yv = yb
        return _clamp_fsb_road(fsb, wx, wz, yv, 0.018)

    prev = None
    s_acc = 0.0
    for i, xq in enumerate(xs):
        zc = x_curb_fn(xq)
        zb = zc - width
        zi = zc - 0.22
        wz_mid = 0.5 * (zc + zb)
        in_gap = _is_in_gap(xq)
        if in_gap:
            y_b = _pad_top_y(xq, zb)
            y_m = _pad_top_y(xq, wz_mid)
            y_2 = _pad_top_y(xq, zi)
            y_lip_p = _pad_top_y(xq, zc - 0.025) - 0.018
            yr_b = _ramp_surface_y(xq, zb)
            y_low_clr = yr_b if yr_b > -900.0 else rsurf.hgt_y(xq, zb)
            y_sk = min(rsurf.road_y(xq, zc), y_b, y_low_clr) - 0.36
            cur = (
                v7.w2b(xq, y_b, zb, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_m, wz_mid, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_2, zi, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_lip_p, zc - 0.025, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_lip_p - 0.026, zc, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_sk, zc + 0.015, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_sk, zb - 0.015, anc_x, anc_y, anc_z),
            )
        else:
            y_top = max(
                rsurf.road_y(xq, zc) + curb_h,
                rsurf.hgt_y(xq, zb) + 0.045,
                rsurf.road_y(xq, zb) + 0.055,
                y_sidewalk_fn(xq, zb) if y_sidewalk_fn is not None else -999.0,
            )
            y_sk = min(rsurf.road_y(xq, zc), rsurf.hgt_y(xq, zb)) - 0.36
            y_b = _clamp_fsb_road(fsb, xq, zb, y_top, 0.018)
            y_m = _clamp_fsb_road(fsb, xq, wz_mid, y_top, 0.018)
            y_2 = _clamp_fsb_road(fsb, xq, zi, y_top, 0.018)
            y_l = _clamp_fsb_road(fsb, xq, zc - 0.025, y_top, 0.018)
            cur = (
                v7.w2b(xq, y_b, zb, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_m, wz_mid, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_2, zi, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_l, zc - 0.025, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_l - 0.026, zc, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_sk, zc + 0.015, anc_x, anc_y, anc_z),
                v7.w2b(xq, y_sk, zb - 0.015, anc_x, anc_y, anc_z),
            )
        if prev is not None:
            ds = abs(xq - xs[i - 1])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            di_m = abs(wz_mid - zb)
            di_f = abs(zi - wz_mid)
            # 0->1 & 1->2: pale light-grey concrete sidewalk deck (WARM_APRON, matching south sidewalk 1:1)
            v7.add_quad_dir(
                ab, prev[0], cur[0], cur[1], prev[1],
                [(s0 * 0.90, 0.0), (s1 * 0.90, 0.0), (s1 * 0.90, di_m * 0.90), (s0 * 0.90, di_m * 0.90)],
                M["WARM_APRON"], up,
            )
            v7.add_quad_dir(
                ab, prev[1], cur[1], cur[2], prev[2],
                [(s0 * 0.90, di_m * 0.90), (s1 * 0.90, di_m * 0.90),
                 (s1 * 0.90, (di_m + di_f) * 0.90), (s0 * 0.90, (di_m + di_f) * 0.90)],
                M["WARM_APRON"], up,
            )
            # 2->3 & 3->4: raised light-grey concrete curb top + chamfer lip
            v7.add_quad_dir(
                ab, prev[2], cur[2], cur[3], prev[3],
                [(s0 * 0.85, 0.0), (s1 * 0.85, 0.0), (s1 * 0.85, 0.20), (s0 * 0.85, 0.20)],
                M["LIGHT_CURB"], up,
            )
            v7.add_quad_dir(
                ab, prev[3], cur[3], cur[4], prev[4],
                [(s0 * 0.85, 0.20), (s1 * 0.85, 0.20), (s1 * 0.85, 0.26), (s0 * 0.85, 0.26)],
                M["LIGHT_CURB"], Vector((0.0, -0.7, 0.7)).normalized(),
            )
            # 5->4: south-facing vertical curb face (toward bus loop roadway)
            v7.add_quad_dir(
                ab, prev[5], cur[5], cur[4], prev[4],
                [(s0 * 0.85, 0.0), (s1 * 0.85, 0.0), (s1 * 0.85, 0.45), (s0 * 0.85, 0.45)],
                M["LIGHT_CURB"], Vector((0.0, -1.0, 0.0)),
            )
            # 6->0: north/back edging curb skirt falling into lawn/verge
            v7.add_quad_dir(
                ab, prev[6], cur[6], cur[0], prev[0],
                [(s0 * 0.5, 0.0), (s1 * 0.5, 0.0), (s1 * 0.5, 0.25), (s0 * 0.5, 0.25)],
                M["LIGHT_CURB"], Vector((0.0, 1.0, 0.0)),
            )
            # Crisp dark transverse curb expansion joint every ~2.7 m on regular pavement
            if (not in_gap) and (not _is_in_gap(xs[i - 1])) and i < len(xs) - 1 and abs(xs[i + 1] - xq) < 2.3:
                if abs((round(s_acc / 2.7) * 2.7) - s_acc) < 0.35:
                    # prev[2] is a local Blender vector (z = wy - anc_y); w2b needs world wy
                    yj = prev[2].z + anc_y + 0.004
                    j0 = v7.w2b(xq - 0.012, yj, zi, anc_x, anc_y, anc_z)
                    j1 = v7.w2b(xq + 0.012, yj, zi, anc_x, anc_y, anc_z)
                    j2 = v7.w2b(xq + 0.012, yj, zc - 0.030, anc_x, anc_y, anc_z)
                    j3 = v7.w2b(xq - 0.012, yj, zc - 0.030, anc_x, anc_y, anc_z)
                    v7.add_quad_dir(ab, j0, j1, j2, j3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
        prev = cur

    # Subtle light-grey paver crossing bars over ramp mouths where n_bars > 0 (1:1 satellite central ramp)
    for g in gaps:
        ga, gb, n_bars = g[0], g[1], g[2]
        if n_bars <= 0:
            continue
        span = max(0.5, (gb - ga) - 0.6)
        hw_bar = 0.20
        for kb in range(n_bars):
            xb = ga + 0.3 + (kb + 0.5) * (span / float(n_bars))
            zc_b = x_curb_fn(xb)
            zb_b = zc_b - width + 0.14
            zf_b = zc_b - 0.24
            y0b = _pad_top_y(xb, zb_b) + 0.006
            y1b = _pad_top_y(xb, zf_b) + 0.006
            p0 = v7.w2b(xb - hw_bar, y0b, zb_b, anc_x, anc_y, anc_z)
            p1 = v7.w2b(xb + hw_bar, y0b, zb_b, anc_x, anc_y, anc_z)
            p2 = v7.w2b(xb + hw_bar, y1b, zf_b, anc_x, anc_y, anc_z)
            p3 = v7.w2b(xb - hw_bar, y1b, zf_b, anc_x, anc_y, anc_z)
            v7.add_quad_dir(ab, p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LIGHT_CURB"], up)


def _fsb_asphalt_y_at(fsb, wx, wz):
    if fsb is None:
        return None
    cx = int(math.floor(wx / fsb.cell_size))
    cz = int(math.floor(wz / fsb.cell_size))
    best = None
    for tid in fsb.grid.get((cx, cz), ()):
        if fsb.tri_mats[tid] != 0:
            continue
        y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
        if y is not None and (best is None or y > best):
            best = y
    return best


def _clamp_fsb_road(fsb, wx, wz, y, margin=0.022):
    fy = _fsb_asphalt_y_at(fsb, wx, wz)
    return min(y, fy + margin) if fy is not None else y


def _ground_above_fsb(fsb, rsurf, x, z, h_off=0.035, r_off=0.045, cap_above_h=0.12):
    """True FSB terrain + offset where no live asphalt exists; cap IDW road_y overshoot
    (up to +0.7 m over lawn/forecourt outside mat0/2) so decks never levitate."""
    yh = rsurf.hgt_y(x, z)
    fa = _fsb_asphalt_y_at(fsb, x, z)
    if fa is not None:
        return max(yh + h_off, fa + r_off)
    return min(max(yh + h_off, rsurf.road_y(x, z) + r_off), yh + cap_above_h)


def add_gutter_gully_grates(ab, xs_gully, z_curb_fn, y_road_fn, anc_x, anc_y, anc_z, M):
    """Flush cast-iron street storm-drain grates along the west bus loop curb gutter."""
    up = Vector((0.0, 0.0, 1.0))
    for xg in xs_gully:
        zc = z_curb_fn(xg) + 0.28
        yg = y_road_fn(xg, zc) + 0.008
        p0 = v7.w2b(xg - 0.24, yg, zc + 0.20, anc_x, anc_y, anc_z)
        p1 = v7.w2b(xg + 0.24, yg, zc + 0.20, anc_x, anc_y, anc_z)
        p2 = v7.w2b(xg + 0.24, yg, zc - 0.20, anc_x, anc_y, anc_z)
        p3 = v7.w2b(xg - 0.24, yg, zc - 0.20, anc_x, anc_y, anc_z)
        v7.add_quad_dir(ab, p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["GULLY_GRATE"], up)


# ==============================================================================
# 1. ZOB PLAZA GROUND V12 (DOUBLE RAILS, FLUSH SLEEPERS, YELLOW BALISE, NORTH CURBS & STVO)
# ==============================================================================
def build_zob_plaza_ground_v11(spline, terr, fsb, rsurf):
    clear_scene()
    ab = ArchBuilder()
    mats, M = tg9.make_zob_v9_materials("ZobGroundV12", include_dfi=True)
    _upgrade_ground_mats_polyhaven(mats, M)
    anc_x, anc_z = 690.4, -17.5
    anc_y = terr.height_at(anc_x, anc_z)
    up = Vector((0.0, 0.0, 1.0))

    x_frog_w = v7.find_frog_x(v7.SW_W0, v7.SW_W1)
    x_frog_e = v7.find_frog_x(v7.SW_E0, v7.SW_E1)
    print(f"  [ZOB v12] Frogs: West x={x_frog_w:.2f}, East x={x_frog_e:.2f}")

    crit_xs = [
        v7.X_START, 572.0, v7.SW_W0, x_frog_w, 600.93, v7.SW_W1,
        v7.CROSS_X0 - 0.12, v7.CROSS_X0, v7.CROSS_X0 + 0.10, v7.CROSS_X1 - 0.10, v7.CROSS_X1, v7.CROSS_X1 + 0.12,
        696.16, 724.53, 752.52, v7.SW_E0, x_frog_e, v7.SW_E1, 812.6, v7.X_END,
    ]
    xs = spline.sample_xs(v7.X_START, v7.X_END, step=1.32, extra_xs=crit_xs)
    samples = [spline.sample_x(x) for x in xs]

    # True open Schotteroberbau ballast depth: inside groundMask (585.0..757.8) FSB terrain is masked out,
    # allowing deep crushed-granite ballast (wy - 0.183 m east of crossing so 3D cross-sleepers protrude 0.065 m!)
    def _open_schotter_blend(wx):
        if wx <= 698.6:
            return 0.0
        if wx < 701.0:
            return (wx - 698.6) / 2.4
        if wx <= 756.2:
            return 1.0
        if wx < 758.8:
            return (758.8 - wx) / 2.6
        return 0.0

    def _terr_safe_h(wx, wz):
        """Upper bound of FSB terrain mesh across the 5 m grid facets (beats bilinear underestimation)."""
        best = terr.height_at(wx, wz)
        for dx_r, dz_r in ((1.1, 0.0), (-1.1, 0.0), (0.0, 1.1), (0.0, -1.1), (0.8, 0.8), (-0.8, -0.8)):
            hv = terr.height_at(wx + dx_r, wz + dz_r)
            if hv > best:
                best = hv
        return best

    def _ballast_crown_y(wx, wz, wy, dip=0.0):
        f_open = _open_schotter_blend(wx)
        target_depth = 0.154 * (1.0 - f_open) + 0.183 * f_open
        y_want = wy - target_depth - dip
        ht = _terr_safe_h(wx, wz)
        if 585.0 <= wx <= 758.4:
            # Keep ballast/concrete trackbed strictly ABOVE the FSB terrain mesh (5 m grid,
            # rendered inside groundMask ZOB) so bright-green FSB grass slivers cannot poke
            # through between tracks or on the trackbed slab (wave03 QA fix).
            return max(y_want, ht + 0.082)
        return min(wy - 0.042, max(y_want, ht + 0.024))

    # A. Crushed Grey-Brown Granite Ballast Corridor (Schotteroberbau)
    def ballast_profile(wx, wy, wz, nx, nz):
        n2 = v7.track2_offset(wx)
        n_s_top, n_s_toe = 1.48, 1.94
        n_n_top = min(0.0, n2) - 1.48
        n_n_toe = n_n_top - 0.48
        h_s_toe = min(wy - 0.44, terr.height_at(wx + nx * n_s_toe, wz + nz * n_s_toe) - 0.18)
        h_n_toe = min(wy - 0.44, terr.height_at(wx + nx * n_n_toe, wz + nz * n_n_toe) - 0.18)
        n_mid = 0.5 * n2
        mid_dip = 0.032 if abs(n2) > 1.2 else 0.0
        offs = [
            (n_s_toe, h_s_toe),
            (n_s_top, _ballast_crown_y(wx + nx * n_s_top, wz + nz * n_s_top, wy, 0.014)),
            (0.0,     _ballast_crown_y(wx, wz, wy, 0.000)),
            (n_mid,   _ballast_crown_y(wx + nx * n_mid, wz + nz * n_mid, wy, mid_dip)),
            (n2,      _ballast_crown_y(wx + nx * n2, wz + nz * n2, wy, 0.000)),
            (n_n_top, _ballast_crown_y(wx + nx * n_n_top, wz + nz * n_n_top, wy, 0.014)),
            (n_n_toe, h_n_toe),
        ]
        return [v7.w2b(wx + nx * no, yo, wz + nz * no, anc_x, anc_y, anc_z) for no, yo in offs]

    prev_prof = None
    s_acc = 0.0
    for i, (wx, wy, wz, tx, tz, nx, nz) in enumerate(samples):
        prof = ballast_profile(wx, wy, wz, nx, nz)
        if prev_prof is not None:
            ds = math.hypot(wx - samples[i - 1][0], wz - samples[i - 1][2])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            xm = 0.5 * (wx + samples[i - 1][0])
            in_road_or_cross = (v7.CROSS_X0 - 0.05 <= xm <= v7.CROSS_X1 + 0.05) or (762.8 <= xm <= 770.4)
            if not in_road_or_cross:
                for k in range(len(prof) - 1):
                    v7.add_quad_dir(
                        ab, prev_prof[k], prof[k], prof[k + 1], prev_prof[k + 1],
                        [(s0 * 1.28, k * 0.92), (s1 * 1.28, k * 0.92),
                         (s1 * 1.28, (k + 1) * 0.92), (s0 * 1.28, (k + 1) * 0.92)],
                        M["BALLAST"], up,
                    )
        prev_prof = prof

    # B. Gleis 1 & Gleis 2 Vignoles Rails (bright polished steel running head + dark rusty-brown web & flared base foot)
    def cross_boost(x):
        if v7.CROSS_X0 - 0.15 <= x <= v7.CROSS_X1 + 0.15:
            return 0.002
        if 760.5 < x < 772.0:
            t = (x - 760.5) / (772.0 - 760.5)
            return 0.115 * (0.5 * (1.0 - math.cos(2.0 * math.pi * t))) ** 0.5
        return 0.0

    def _add_running_rail_v13(pts_world):
        """Extrudes a true 3D Vignoles rail: 0.058 m bright steel crown, 0.018 m rusty web, 0.116 m rusty rail foot."""
        hh_w = 0.029
        hw_w = 0.010
        hf_w = 0.058
        prev = None
        s_r = 0.0
        for i_r, (wx_r, wy_r, wz_r, nx_r, nz_r) in enumerate(pts_world):
            yb = cross_boost(wx_r)
            # Lift rail head/web/foot so they stay visible above the terrain-safe raised ballast crown
            y_cr_r = _ballast_crown_y(wx_r, wz_r, wy_r, 0.0)
            yt = max(wy_r + yb, y_cr_r + 0.095)
            ym = yt - 0.013
            yw = y_cr_r + 0.050
            yf = y_cr_r + 0.036
            cur = (
                v7.w2b(wx_r - nx_r * hh_w, yt, wz_r - nz_r * hh_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r + nx_r * hh_w, yt, wz_r + nz_r * hh_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r - nx_r * hh_w, ym, wz_r - nz_r * hh_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r + nx_r * hh_w, ym, wz_r + nz_r * hh_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r - nx_r * hw_w, yw, wz_r - nz_r * hw_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r + nx_r * hw_w, yw, wz_r + nz_r * hw_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r - nx_r * hf_w, yf, wz_r - nz_r * hf_w, anc_x, anc_y, anc_z),
                v7.w2b(wx_r + nx_r * hf_w, yf, wz_r + nz_r * hf_w, anc_x, anc_y, anc_z),
                Vector((nx_r, -nz_r, 0.0)).normalized(),
            )
            if prev is not None:
                ds_r = math.hypot(wx_r - pts_world[i_r - 1][0], wz_r - pts_world[i_r - 1][2])
                uv_r = [(s_r, 0), (s_r + ds_r, 0), (s_r + ds_r, 1), (s_r, 1)]
                s_r += ds_r
                cn = cur[8]
                v7.add_quad_dir(ab, prev[1], cur[1], cur[0], prev[0], uv_r, M["RAIL_STEEL"], up)
                v7.add_quad_dir(ab, prev[3], cur[3], cur[1], prev[1], uv_r, M["RAIL_RUST"], cn)
                v7.add_quad_dir(ab, prev[0], cur[0], cur[2], prev[2], uv_r, M["RAIL_RUST"], -cn)
                v7.add_quad_dir(ab, prev[5], cur[5], cur[3], prev[3], uv_r, M["RAIL_RUST"], cn)
                v7.add_quad_dir(ab, prev[2], cur[2], cur[4], prev[4], uv_r, M["RAIL_RUST"], -cn)
                v7.add_quad_dir(ab, prev[7], cur[7], cur[5], prev[5], uv_r, M["RAIL_RUST"], (cn + up * 0.7).normalized())
                v7.add_quad_dir(ab, prev[4], cur[4], cur[6], prev[6], uv_r, M["RAIL_RUST"], (-cn + up * 0.7).normalized())
            prev = cur

    # Running rails for Gleis 1
    for side in (-v7.GAUGE_HALF, +v7.GAUGE_HALF):
        rpts = [(wx + nx * side, wy, wz + nz * side, nx, nz) for (wx, wy, wz, tx, tz, nx, nz) in samples]
        _add_running_rail_v13(rpts)

    # Running rails for Gleis 2
    sw_samples = [s for s in samples if v7.SW_W0 - 0.01 <= s[0] <= v7.SW_E1 + 0.01]
    for side in (-v7.GAUGE_HALF, +v7.GAUGE_HALF):
        rpts2 = []
        for (wx, wy, wz, tx, tz, nx, nz) in sw_samples:
            n2 = v7.track2_offset(wx)
            sl = v7.track2_slope_dndx(wx)
            t2x, t2z = tx + nx * sl, tz + nz * sl
            L2 = math.hypot(t2x, t2z) or 1.0
            n2x, n2z = -t2z / L2, t2x / L2
            rpts2.append((wx + nx * n2 + n2x * side, wy, wz + nz * n2 + n2z * side, n2x, n2z))
        _add_running_rail_v13(rpts2)

    # Comment #42: Double grooved/guard rails (Rillenschiene: main rail head + inner check/groove lip w/ dark flangeway!)
    def _emit_leitschiene_segment(x_a, x_b, is_g2, side):
        if x_b <= x_a + 0.5:
            return
        l_xs = spline.sample_xs(x_a, x_b, step=1.40)
        in_rail_off = side + (-0.078 if side > 0 else +0.078)
        slot_off = side + (-0.039 if side > 0 else +0.039)
        hw_r = 0.022   # 0.044 m bright steel check/groove lip head width
        hw_s = 0.024   # 0.048 m pitch-dark flangeway groove channel width
        prev_r = None
        s_l = 0.0
        for i_l, xq_l in enumerate(l_xs):
            wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xq_l)
            if not is_g2:
                cx, cz, rnx, rnz = wx, wz, nx, nz
            else:
                n2 = v7.track2_offset(wx)
                sl = v7.track2_slope_dndx(wx)
                t2x, t2z = tx + nx * sl, tz + nz * sl
                L2 = math.hypot(t2x, t2z) or 1.0
                rnx, rnz = -t2z / L2, t2x / L2
                cx, cz = wx + nx * n2, wz + nz * n2
            yb = cross_boost(wx)
            yt = wy + yb + 0.001
            ym = yt - 0.042
            ys = wy + yb - 0.014
            rc_x, rc_z = cx + rnx * in_rail_off, cz + rnz * in_rail_off
            sc_x, sc_z = cx + rnx * slot_off, cz + rnz * slot_off
            cur_r = (
                v7.w2b(rc_x - rnx * hw_r, yt, rc_z - rnz * hw_r, anc_x, anc_y, anc_z),
                v7.w2b(rc_x + rnx * hw_r, yt, rc_z + rnz * hw_r, anc_x, anc_y, anc_z),
                v7.w2b(rc_x - rnx * hw_r, ym, rc_z - rnz * hw_r, anc_x, anc_y, anc_z),
                v7.w2b(rc_x + rnx * hw_r, ym, rc_z + rnz * hw_r, anc_x, anc_y, anc_z),
                v7.w2b(sc_x - rnx * hw_s, ys, sc_z - rnz * hw_s, anc_x, anc_y, anc_z),
                v7.w2b(sc_x + rnx * hw_s, ys, sc_z + rnz * hw_s, anc_x, anc_y, anc_z),
                Vector((rnx, -rnz, 0.0)).normalized(),
            )
            if prev_r is not None:
                ds_l = abs(xq_l - l_xs[i_l - 1])
                uv_l = [(s_l, 0), (s_l + ds_l, 0), (s_l + ds_l, 1), (s_l, 1)]
                s_l += ds_l
                cn = cur_r[6]
                v7.add_quad_dir(ab, prev_r[1], cur_r[1], cur_r[0], prev_r[0], uv_l, M["RAIL_STEEL"], up)
                v7.add_quad_dir(ab, prev_r[3], cur_r[3], cur_r[1], prev_r[1], uv_l, M["RAIL_RUST"], cn)
                v7.add_quad_dir(ab, prev_r[0], cur_r[0], cur_r[2], prev_r[2], uv_l, M["RAIL_RUST"], -cn)
                v7.add_quad_dir(ab, prev_r[5], cur_r[5], cur_r[4], prev_r[4], uv_l, M["GROOVE_DK"], up)
            prev_r = cur_r

    # Keep inner Leitschiene check-rails strictly on the curved west/south-platform section (578..700.0);
    # east of the crossing (wx = 700.2..772.0) is open ballasted Vignoles Schotteroberbau!
    _emit_leitschiene_segment(578.0, 700.0, is_g2=False, side=+v7.GAUGE_HALF)
    _emit_leitschiene_segment(578.0, x_frog_w - 2.4, is_g2=False, side=-v7.GAUGE_HALF)
    _emit_leitschiene_segment(max(578.0, x_frog_w + 2.4), 700.0, is_g2=False, side=-v7.GAUGE_HALF)
    _emit_leitschiene_segment(max(578.0, x_frog_w + 2.4), 700.0, is_g2=True, side=-v7.GAUGE_HALF)
    _emit_leitschiene_segment(max(578.0, x_frog_w + 2.4), 700.0, is_g2=True, side=+v7.GAUGE_HALF)

    # 3D Switch hardware (West & East)
    for sw_name, x_toe, x_frog, x_dir in [("West", v7.SW_W0, x_frog_w, +1.0), ("East", v7.SW_E1, x_frog_e, -1.0)]:
        for dt in (0.6, 2.2, 4.0):
            xb = x_toe + x_dir * dt
            wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xb)
            p_bar = v7.w2b(wx, wy - 0.11, wz, anc_x, anc_y, anc_z)
            v7.add_box_frame(ab, p_bar, Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0)),
                             0.04, v7.GAUGE_HALF + 0.18, p_bar.z - 0.02, p_bar.z + 0.02, M["ANTHRACITE"])
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(x_frog)
        p_frog = v7.w2b(wx - nx * v7.GAUGE_HALF, wy, wz - nz * v7.GAUGE_HALF, anc_x, anc_y, anc_z)
        v7.add_box_frame(ab, p_frog, Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0)),
                         1.35, 0.15, p_frog.z - 0.112, p_frog.z - 0.010, M["RAIL_STEEL"])
        x_box = x_toe + x_dir * 2.2
        bwx, bwy, bwz, btx, btz, bnx, bnz = spline.sample_x(x_box)
        b_u, b_v = Vector((btx, -btz, 0.0)), Vector((bnx, -bnz, 0.0))
        pb_sw = v7.w2b(bwx - bnx * 1.85, bwy, bwz - bnz * 1.85, anc_x, anc_y, anc_z)
        v7.add_box_frame(ab, pb_sw, b_u, b_v, 0.42, 0.34, pb_sw.z - 0.45, pb_sw.z + 0.14, M["GALV"])
        p_rod = v7.w2b(bwx - bnx * 1.25, bwy - 0.10, bwz - bnz * 1.25, anc_x, anc_y, anc_z)
        v7.add_box_frame(ab, p_rod, b_u, b_v, 0.04, 0.65, p_rod.z - 0.02, p_rod.z + 0.02, M["ANTHRACITE"])
        pl_w = v7.w2b(bwx - bnx * 2.15, bwy, bwz - bnz * 2.15, anc_x, anc_y, anc_z)
        v7.add_box_frame(ab, pl_w, b_u, b_v, 0.04, 0.04, pl_w.z - 0.35, pl_w.z + 0.72, M["ANTHRACITE"])
        v7.add_box_frame(ab, pl_w, b_u, b_v, 0.14, 0.14, pl_w.z + 0.70, pl_w.z + 1.02, M["WHITE_STRIPE"])
        v7.add_box_frame(ab, pl_w, b_u, b_v, 0.16, 0.16, pl_w.z + 1.00, pl_w.z + 1.08, M["ANTHRACITE"])

    # C. 3D Dark Weathered Concrete/Timber Cross-Sleepers (Schwellen: 2.28 m wide x 0.22 m long x 0.065 m protruding
    #    out of open Schotteroberbau every 0.62 m across wx = 700.2 .. 772.0 under BOTH Gleis 1 & Gleis 2!)
    def _add_sleeper_5face(pc_s, u_s, v_s, hu_s, hv_s, dz_s, mat_s, end_caps=True):
        """Emits visible top + side faces of a railway sleeper without the buried underground bottom face!"""
        u_n, v_n = u_s.normalized(), v_s.normalized()
        t0 = pc_s - u_n * hu_s - v_n * hv_s
        t1 = pc_s + u_n * hu_s - v_n * hv_s
        t2 = pc_s + u_n * hu_s + v_n * hv_s
        t3 = pc_s - u_n * hu_s + v_n * hv_s
        drop = Vector((0.0, 0.0, dz_s))
        b0, b1, b2, b3 = t0 - drop, t1 - drop, t2 - drop, t3 - drop
        uv_top = [(0.0, 0.0), (hu_s * 1.8, 0.0), (hu_s * 1.8, hv_s * 1.8), (0.0, hv_s * 1.8)]
        uv_sd = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.25), (0.0, 0.25)]
        v7.add_quad_dir(ab, t0, t1, t2, t3, uv_top, mat_s, up)
        v7.add_quad_dir(ab, b0, b3, t3, t0, uv_sd, mat_s, -u_n)
        v7.add_quad_dir(ab, b1, b2, t2, t1, uv_sd, mat_s, u_n)
        if end_caps:
            v7.add_quad_dir(ab, b0, b1, t1, t0, uv_sd, mat_s, -v_n)
            v7.add_quad_dir(ab, b3, b2, t2, t3, uv_sd, mat_s, v_n)

    xs_sl = v7.X_START + 0.35
    while xs_sl < v7.X_END - 0.25:
        is_east_open = (700.2 <= xs_sl <= 772.0)
        is_hero_zone = (644.0 <= xs_sl <= 772.0)
        if not ((v7.CROSS_X0 - 0.30 <= xs_sl <= v7.CROSS_X1 + 0.30) or (762.6 <= xs_sl <= 770.6)):
            wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xs_sl)
            n2 = v7.track2_offset(xs_sl)
            b_u, b_v = Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0))
            in_switch = (v7.SW_W0 <= xs_sl <= v7.SW_W1) or (v7.SW_E0 <= xs_sl <= v7.SW_E1)
            if in_switch and abs(n2) < 2.65:
                n_lo, n_hi = n2 - 1.18, +1.18
                n_c, hw = 0.5 * (n_lo + n_hi), 0.5 * (n_hi - n_lo)
                y_sl = max(
                    _ballast_crown_y(wx, wz, wy) + 0.036,
                    min(wy - 0.118, _ballast_crown_y(wx, wz, wy) + 0.065),
                )
                pc = v7.w2b(wx + nx * n_c, y_sl, wz + nz * n_c, anc_x, anc_y, anc_z)
                _add_sleeper_5face(pc, b_u, b_v, 0.110, hw, 0.095, M["TIMBER_SW"], end_caps=is_hero_zone)
            else:
                protrusion = 0.065 if is_east_open else 0.036
                dz_sl = 0.95 if is_east_open else 0.095
                y_sl1 = _ballast_crown_y(wx, wz, wy) + protrusion
                p1 = v7.w2b(wx, y_sl1, wz, anc_x, anc_y, anc_z)
                _add_sleeper_5face(p1, b_u, b_v, 0.110, 1.14, dz_sl, M["SLEEPER"], end_caps=is_hero_zone)
                if abs(n2) >= 2.65:
                    y_sl2 = _ballast_crown_y(wx + nx * n2, wz + nz * n2, wy) + protrusion
                    p2 = v7.w2b(wx + nx * n2, y_sl2, wz + nz * n2, anc_x, anc_y, anc_z)
                    _add_sleeper_5face(p2, b_u, b_v, 0.110, 1.14, dz_sl, M["SLEEPER"], end_caps=is_hero_zone)
        xs_sl += (0.62 if is_east_open else (0.68 if is_hero_zone else 0.85))

    # D. Authentic 3.0 m STRAIL Pedestrian Track Crossing (x = 695.5 .. 698.5)
    def _add_crossing_band(xa, xb, n_south, n_north, dy_top, mat_idx, u_sc=0.5, v_sc=0.5):
        wxa, wya, wza, _, _, nxa, nza = spline.sample_x(xa)
        wxb, wyb, wzb, _, _, nxb, nzb = spline.sample_x(xb)
        p0 = v7.w2b(wxa + nxa * n_south, wya + dy_top, wza + nza * n_south, anc_x, anc_y, anc_z)
        p1 = v7.w2b(wxb + nxb * n_south, wyb + dy_top, wzb + nzb * n_south, anc_x, anc_y, anc_z)
        p2 = v7.w2b(wxb + nxb * n_north, wyb + dy_top, wzb + nzb * n_north, anc_x, anc_y, anc_z)
        p3 = v7.w2b(wxa + nxa * n_north, wya + dy_top, wza + nza * n_north, anc_x, anc_y, anc_z)
        du, dv = abs(xb - xa) * u_sc, abs(n_south - n_north) * v_sc
        v7.add_quad_dir(ab, p0, p1, p2, p3, [(0, 0), (du, 0), (du, dv), (0, dv)], mat_idx, up)

    n2_cr = v7.track2_offset(0.5 * (v7.CROSS_X0 + v7.CROSS_X1))
    wxc, wyc, wzc, txc, tzc, nxc, nzc = spline.sample_x(0.5 * (v7.CROSS_X0 + v7.CROSS_X1))
    n_mid_cr = 0.5 * (1.42 + (n2_cr - 1.42))
    hw_cr = 0.5 * (1.42 - (n2_cr - 1.42)) + 0.08
    pc_cr = v7.w2b(wxc + nxc * n_mid_cr, wyc, wzc + nzc * n_mid_cr, anc_x, anc_y, anc_z)
    v7.add_box_frame(ab, pc_cr, Vector((txc, -tzc, 0.0)), Vector((nxc, -nzc, 0.0)),
                     0.5 * (v7.CROSS_X1 - v7.CROSS_X0) + 0.08, hw_cr, pc_cr.z - 0.48, pc_cr.z - 0.055, M["CONC_DARK"])

    for ns, nn in [(+1.44, +0.758), (-0.758, n2_cr + 0.758), (n2_cr - 0.758, n2_cr - 1.44)]:
        _add_crossing_band(v7.CROSS_X0, v7.CROSS_X1, ns, nn, -0.008, M["CROSS_ASP"], 0.55, 0.55)
        _add_crossing_band(v7.CROSS_X0 + 0.04, v7.CROSS_X0 + 0.14, ns, nn, -0.004, M["WHITE_STRIPE"], 1.0, 1.0)
        _add_crossing_band(v7.CROSS_X1 - 0.14, v7.CROSS_X1 - 0.04, ns, nn, -0.004, M["WHITE_STRIPE"], 1.0, 1.0)
    for ns, nn in [(+0.590, -0.590), (n2_cr + 0.590, n2_cr - 0.590)]:
        _add_crossing_band(v7.CROSS_X0, v7.CROSS_X1, ns, nn, -0.005, M["CROSS_SLAB"], 0.66, 0.80)
    for ns, nn in [(+0.682, +0.590), (-0.590, -0.682), (n2_cr + 0.682, n2_cr + 0.590), (n2_cr - 0.590, n2_cr - 0.682)]:
        _add_crossing_band(v7.CROSS_X0, v7.CROSS_X1, ns, nn, -0.052, M["GROOVE_DK"], 1.0, 1.0)

    # E. Unified Quertragwerk Overhead Catenary
    mast_specs = [
        (582.0, +2.35, -3.95),
        (612.0, +2.45, -6.95),
        (638.0, +4.05, -6.75),
        (648.0, +4.05, -6.65),
        (689.0, +4.05, -6.45),
        (737.5, +2.45, -6.30),
        (754.0, +2.45, -6.25),
        (782.0, +2.45, -5.85),
        (806.0, +2.35, -2.55),
    ]
    for xm, ns_m, nn_m in mast_specs:
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xm)
        b_u, b_v = Vector((tx, -tz, 0.0)), Vector((nx, -nz, 0.0))
        p_s = v7.w2b(wx + nx * ns_m, wy, wz + nz * ns_m, anc_x, anc_y, anc_z)
        p_n = v7.w2b(wx + nx * nn_m, wy, wz + nz * nn_m, anc_x, anc_y, anc_z)
        for pm in (p_s, p_n):
            v7.add_box_frame(ab, pm, b_u, b_v, 0.13, 0.13, pm.z - 0.85, pm.z + 0.08, M["CONC_DARK"])
            v7.add_h_profile_column(ab, pm, b_u, b_v, pm.z + 0.06, pm.z + 7.05, M["STRUCT_GREY"],
                                    w_u=0.13, w_v=0.13, tf=0.016, tw=0.014)
        v7.add_cylinder_seg(ab, Vector((p_s.x, p_s.y, p_s.z + 5.64)), Vector((p_n.x, p_n.y, p_n.z + 5.64)), 0.014, M["CAT_WIRE"], n_sides=6)
        v7.add_cylinder_seg(ab, Vector((p_s.x, p_s.y, p_s.z + 6.65)), Vector((p_n.x, p_n.y, p_n.z + 6.65)), 0.016, M["CAT_WIRE"], n_sides=6)
        n2_m = v7.track2_offset(xm)
        for rn in ([0.0] if abs(n2_m) < 0.35 else [0.0, n2_m]):
            pr_lo = v7.w2b(wx + nx * rn, wy + 5.60, wz + nz * rn, anc_x, anc_y, anc_z)
            pr_hi = v7.w2b(wx + nx * rn, wy + 6.55, wz + nz * rn, anc_x, anc_y, anc_z)
            v7.add_cylinder_seg(ab, pr_lo, pr_hi, 0.012, M["CAT_ROD"], n_sides=6)
            v7.add_box_frame(ab, pr_lo + Vector((0, 0, 0.25)), b_u, b_v, 0.05, 0.05, pr_lo.z + 0.18, pr_lo.z + 0.32, M["CAT_ROD"])

    # Comment #50: Overhead longitudinal contact wire (wy + 5.60 m) & messenger cable (wy + 6.40 m) over BOTH Gleis 1 AND Gleis 2!
    wire_xs_g1 = spline.sample_xs(v7.X_START, v7.X_END, step=5.0, extra_xs=[v7.X_START, v7.SW_W0, v7.SW_E1, v7.X_END])
    prev_c1, prev_m1 = None, None
    for i, xw in enumerate(wire_xs_g1):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xw)
        pc1 = v7.w2b(wx, wy + 5.60, wz, anc_x, anc_y, anc_z)
        pm1 = v7.w2b(wx, wy + 6.40, wz, anc_x, anc_y, anc_z)
        if prev_c1 is not None:
            v7.add_cylinder_seg(ab, prev_c1, pc1, 0.014, M["CAT_WIRE"], n_sides=4)
            v7.add_cylinder_seg(ab, prev_m1, pm1, 0.012, M["CAT_WIRE"], n_sides=4)
            if i % 2 == 0:
                v7.add_cylinder_seg(ab, pc1, pm1, 0.008, M["CAT_WIRE"], n_sides=4)
        prev_c1, prev_m1 = pc1, pm1

    wire_xs = spline.sample_xs(v7.SW_W0, v7.SW_E1, step=5.0, extra_xs=[v7.SW_W0, v7.SW_W1, v7.SW_E0, v7.SW_E1])
    prev_c, prev_m = None, None
    for i, xw in enumerate(wire_xs):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xw)
        n2 = v7.track2_offset(xw)
        pc = v7.w2b(wx + nx * n2, wy + 5.60, wz + nz * n2, anc_x, anc_y, anc_z)
        pm = v7.w2b(wx + nx * n2, wy + 6.40, wz + nz * n2, anc_x, anc_y, anc_z)
        if prev_c is not None:
            v7.add_cylinder_seg(ab, prev_c, pc, 0.014, M["CAT_WIRE"], n_sides=4)
            v7.add_cylinder_seg(ab, prev_m, pm, 0.012, M["CAT_WIRE"], n_sides=4)
            if i % 2 == 0 and abs(n2) > 0.30:
                v7.add_cylinder_seg(ab, pc, pm, 0.008, M["CAT_WIRE"], n_sides=4)
        prev_c, prev_m = pc, pm

    # F. Track Balise + Warm Sandy-Ochre Patch at wx=707.0 (Comments #32 & #33: ZERO fake boxes at 669.5/686.5!)
    #    + East Inter-Track Precast Concrete Kabelkanal Cable-Trough Walkway (x=720..778)
    #    + TWO PAIRS of Yellow Indusi / Achszaehler Boxes on 4 Dark Steel Legs at wx=758.2 & wx=748.5 (Comment #42!)
    wx_707, wy_707, wz_707, tx_707, tz_707, nx_707, nz_707 = spline.sample_x(707.0)
    n2_707 = v7.track2_offset(707.0)
    bu_707, bv_707 = Vector((tx_707, -tz_707, 0.0)), Vector((nx_707, -nz_707, 0.0))
    # Yellow track balise box at wx=707.0 aligned in front of STRAIL crossing & barriers
    nb_707 = 0.50 * n2_707
    pr_707 = v7.w2b(wx_707 + nx_707 * nb_707, wy_707, wz_707 + nz_707 * nb_707, anc_x, anc_y, anc_z)
    v7.add_box_frame(ab, pr_707, bu_707, bv_707, 0.16, 0.14, pr_707.z - 0.28, pr_707.z + 0.01, M["ANTHRACITE"])
    v7.add_box_frame(ab, pr_707, bu_707, bv_707, 0.21, 0.17, pr_707.z + 0.01, pr_707.z + 0.29, M["TRACK_BALISE_YEL"])
    v7.add_box_frame(ab, pr_707, bu_707, bv_707, 0.22, 0.18, pr_707.z + 0.19, pr_707.z + 0.22, M["ANTHRACITE"])

    # Comment #33: 1.8 x 1.3 m warm sandy-ochre fine grit/sand patch (sRGB ~ 168,146,108) over ballast between rails at wx=707.0
    for n_sand_c in (0.0, n2_707):
        y_sand = _ballast_crown_y(wx_707 + nx_707 * n_sand_c, wz_707 + nz_707 * n_sand_c, wy_707) + 0.018
        p_sc = v7.w2b(wx_707 + nx_707 * n_sand_c, y_sand, wz_707 + nz_707 * n_sand_c, anc_x, anc_y, anc_z)
        # Crowned 2-tier mounded grit patch so edges feather smoothly into ballast without sharp block edges
        hu_s, hv_s = 0.90, 0.62
        s_in = [
            p_sc - bu_707 * (hu_s * 0.62) - bv_707 * (hv_s * 0.62) + Vector((0, 0, 0.010)),
            p_sc + bu_707 * (hu_s * 0.62) - bv_707 * (hv_s * 0.62) + Vector((0, 0, 0.010)),
            p_sc + bu_707 * (hu_s * 0.62) + bv_707 * (hv_s * 0.62) + Vector((0, 0, 0.010)),
            p_sc - bu_707 * (hu_s * 0.62) + bv_707 * (hv_s * 0.62) + Vector((0, 0, 0.010)),
        ]
        s_out = [
            p_sc - bu_707 * hu_s - bv_707 * hv_s - Vector((0, 0, 0.014)),
            p_sc + bu_707 * hu_s - bv_707 * hv_s - Vector((0, 0, 0.014)),
            p_sc + bu_707 * hu_s + bv_707 * hv_s - Vector((0, 0, 0.014)),
            p_sc - bu_707 * hu_s + bv_707 * hv_s - Vector((0, 0, 0.014)),
        ]
        v7.add_quad_dir(ab, s_in[0], s_in[1], s_in[2], s_in[3], [(0.2, 0.2), (1.4, 0.2), (1.4, 1.1), (0.2, 1.1)], M["SAND_PATCH"], up)
        for qi in range(4):
            qn = (qi + 1) % 4
            v7.add_quad_dir(ab, s_out[qi], s_out[qn], s_in[qn], s_in[qi], [(0, 0), (1, 0), (1, 0.4), (0, 0.4)], M["SAND_PATCH"], up)

    # Comment #45: Continuous Weathered Brownish-Grey Precast Concrete Kabelkanal Cover Slabs
    # (~0.37 m wide unified weathered buff-taupe concrete lids w/ 0.75 m dark transverse slab joints,
    # centered down Gleis 1 (n = 0.0) on top of the sleepers: 1:1 10_tram_crossing_feb2022.png!)
    kk_xs = [700.5 + k * 0.75 for k in range(82)]  # 700.5 .. 761.25
    kk_hw = 0.185
    for ik in range(len(kk_xs) - 1):
        xa_k, xb_k = kk_xs[ik], kk_xs[ik + 1]
        wxa, wya, wza, txa, tza, nxa, nza = spline.sample_x(xa_k)
        wxb, wyb, wzb, txb, tzb, nxb, nzb = spline.sample_x(xb_k)
        nca = 0.0
        ncb = 0.0
        ya_top = wya - 0.106
        yb_top = wyb - 0.106
        ya_bot, yb_bot = ya_top - 0.078, yb_top - 0.078

        q0 = v7.w2b(wxa + nxa * (nca - kk_hw), ya_top, wza + nza * (nca - kk_hw), anc_x, anc_y, anc_z)
        q1 = v7.w2b(wxb + nxb * (ncb - kk_hw), yb_top, wzb + nzb * (ncb - kk_hw), anc_x, anc_y, anc_z)
        q2 = v7.w2b(wxb + nxb * (ncb + kk_hw), yb_top, wzb + nzb * (ncb + kk_hw), anc_x, anc_y, anc_z)
        q3 = v7.w2b(wxa + nxa * (nca + kk_hw), ya_top, wza + nza * (nca + kk_hw), anc_x, anc_y, anc_z)
        v7.add_quad_dir(ab, q0, q1, q2, q3, [(0.0, 0.0), (0.75, 0.0), (0.75, 0.38), (0.0, 0.38)], M["KABELKANAL_CONC"], up)

        fn_k = Vector((nxa, -nza, 0.0)).normalized()
        for sgn_k in (-1.0, 1.0):
            ns_a, ns_b = nca + sgn_k * kk_hw, ncb + sgn_k * kk_hw
            t0 = v7.w2b(wxa + nxa * ns_a, ya_top, wza + nza * ns_a, anc_x, anc_y, anc_z)
            t1 = v7.w2b(wxb + nxb * ns_b, yb_top, wzb + nzb * ns_b, anc_x, anc_y, anc_z)
            b1 = v7.w2b(wxb + nxb * ns_b, yb_bot, wzb + nzb * ns_b, anc_x, anc_y, anc_z)
            b0 = v7.w2b(wxa + nxa * ns_a, ya_bot, wza + nza * ns_a, anc_x, anc_y, anc_z)
            v7.add_quad_dir(ab, b0, b1, t1, t0, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], M["CONC_DARK"], fn_k * sgn_k)

        # Crisp 1.6 cm dark 0.75 m transverse precast slab joint across top of Beton-Kabelkanal
        uj_k = Vector((txb, -tzb, 0.0)).normalized() * 0.008
        jl = v7.w2b(wxb + nxb * (ncb - kk_hw), yb_top + 0.0016, wzb + nzb * (ncb - kk_hw), anc_x, anc_y, anc_z)
        jr = v7.w2b(wxb + nxb * (ncb + kk_hw), yb_top + 0.0016, wzb + nzb * (ncb + kk_hw), anc_x, anc_y, anc_z)
        v7.add_quad_dir(ab, jl - uj_k, jl + uj_k, jr + uj_k, jr - uj_k, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)

    # Compact low-profile yellow track connection housings (Gleisanschlussgehaeuse / Indusi Koppelspule, #45):
    indusi_specs = [
        # (wx_pos, dn_from_duct_center, riser_h, hood_h)
        (730.15, -0.30, 0.115, 0.152),  # Pair 1A (foreground): in ballast flanking north edge of Beton-Kabelkanal
        (729.60, +0.30, 0.115, 0.152),  # Pair 1B (foreground): flanking south edge of Beton-Kabelkanal
        (718.08, +0.29, 0.062, 0.165),  # Pair 2A (below tram articulation joint): compact hood beside south duct edge
        (717.52, +0.28, 0.062, 0.165),  # Pair 2B (below tram articulation joint): compact hood beside south duct edge
    ]
    for xb_i, dn_duct, h_riser, h_hood in indusi_specs:
        wx_i, wy_i, wz_i, tx_i, tz_i, nx_i, nz_i = spline.sample_x(xb_i)
        ni_tot = 0.50 * v7.track2_offset(xb_i) + dn_duct
        yi_gnd = _ballast_crown_y(wx_i + nx_i * ni_tot, wz_i + nz_i * ni_tot, wy_i, 0.0) + 0.018
        pi_b = v7.w2b(wx_i + nx_i * ni_tot, yi_gnd, wz_i + nz_i * ni_tot, anc_x, anc_y, anc_z)
        ui_v, vi_v = Vector((tx_i, -tz_i, 0.0)).normalized(), Vector((nx_i, -nz_i, 0.0)).normalized()
        z_bot_b = pi_b.z + h_riser
        z_top_b = z_bot_b + h_hood
        # Compact dark grey base clamp & conduit pedestals (NOT tall 4-legged tables!)
        v7.add_box_frame(ab, pi_b, ui_v, vi_v, 0.088, 0.076, pi_b.z - 0.045, z_bot_b + 0.004, M["ANTHRACITE"])
        if h_riser > 0.06:
            for su_c in (-0.045, 0.045):
                p_cd = pi_b + ui_v * su_c
                v7.add_cylinder_seg(ab, Vector((p_cd.x, p_cd.y, pi_b.z - 0.03)), Vector((p_cd.x, p_cd.y, z_bot_b)), 0.016, M["ANTHRACITE"], n_sides=6)
        # Flared lower yellow flange rim (0.29 x 0.23 x 0.022 m) + compact low-profile yellow hood (0.26 x 0.20 m)
        v7.add_box_frame(ab, pi_b, ui_v, vi_v, 0.145, 0.115, z_bot_b, z_bot_b + 0.022, M["TRACK_BALISE_YEL"])
        v7.add_box_frame(ab, pi_b, ui_v, vi_v, 0.130, 0.100, z_bot_b + 0.022, z_top_b, M["TRACK_BALISE_YEL"])

    # Small compact grey/yellow-capped cable pot beside south edge of Beton-Kabelkanal next to Bue 16/17 post (wx = 713.15)
    wx_cp, wy_cp, wz_cp, tx_cp, tz_cp, nx_cp, nz_cp = spline.sample_x(713.15)
    n_cp = 0.50 * v7.track2_offset(713.15) + 0.28
    y_cp = _ballast_crown_y(wx_cp + nx_cp * n_cp, wz_cp + nz_cp * n_cp, wy_cp, 0.0) + 0.018
    p_cp = v7.w2b(wx_cp + nx_cp * n_cp, y_cp, wz_cp + nz_cp * n_cp, anc_x, anc_y, anc_z)
    u_cp, v_cp = Vector((tx_cp, -tz_cp, 0.0)).normalized(), Vector((nx_cp, -nz_cp, 0.0)).normalized()
    v7.add_box_frame(ab, p_cp, u_cp, v_cp, 0.070, 0.070, p_cp.z - 0.02, p_cp.z + 0.085, M["ANTHRACITE"])
    v7.add_box_frame(ab, p_cp, u_cp, v_cp, 0.076, 0.076, p_cp.z + 0.085, p_cp.z + 0.112, M["TRACK_BALISE_YEL"])

    wx_ak, wy_ak, wz_ak, tx_ak, tz_ak, nx_ak, nz_ak = spline.sample_x(572.8)
    u_ak, v_ak = Vector((tx_ak, -tz_ak, 0.0)), Vector((nx_ak, -nz_ak, 0.0))
    p_ak = v7.w2b(wx_ak - nx_ak * 2.45, wy_ak, wz_ak - nz_ak * 2.45, anc_x, anc_y, anc_z)
    v7.add_cylinder_seg(ab, Vector((p_ak.x, p_ak.y, p_ak.z - 0.6)), Vector((p_ak.x, p_ak.y, p_ak.z + 2.85)), 0.045, M["GALV"], n_sides=8)
    ak_c = Vector((p_ak.x, p_ak.y, p_ak.z + 2.15)) - u_ak * 0.06
    for sgn in (-1.0, 1.0):
        diag = (v_ak * 0.7071 + Vector((0, 0, sgn * 0.7071))).normalized()
        perp = u_ak.cross(diag).normalized()
        for t0, t1, mat_k in [(-0.52, -0.32, "RED_SIGN"), (-0.32, +0.32, "WHITE_STRIPE"), (+0.32, +0.52, "RED_SIGN")]:
            q0 = ak_c + diag * t0 - perp * 0.075
            q1 = ak_c + diag * t1 - perp * 0.075
            q2 = ak_c + diag * t1 + perp * 0.075
            q3 = ak_c + diag * t0 + perp * 0.075
            v7.add_quad_dir(ab, q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], M[mat_k], -u_ak)
            v7.add_quad_dir(ab, q0 + u_ak * 0.02, q1 + u_ak * 0.02, q2 + u_ak * 0.02, q3 + u_ak * 0.02, [(0, 0), (1, 0), (1, 1), (0, 1)], M[mat_k], u_ak)
    p_cab = v7.w2b(wx_ak + nx_ak * 2.45, wy_ak, wz_ak + nz_ak * 2.45, anc_x, anc_y, anc_z)
    v7.add_box_frame(ab, p_cab, u_ak, v_ak, 0.34, 0.24, p_cab.z - 0.50, p_cab.z + 1.08, M["GALV"])

    # --------------------------------------------------------------------------
    # PART 2: SATELLITE-EXACT GROUND HARDSCAPE, CURBS, NORTH SIDEWALK & STVO SIGNS
    # --------------------------------------------------------------------------
    def _y_road_seam(wx, wz, _t=0.0):
        edge_fade = 1.0
        if wx < 584.5:
            edge_fade = max(0.0, (wx - 581.8) / 2.7)
        elif wx > 757.5:
            edge_fade = max(0.0, (760.8 - wx) / 3.3)
        return _clamp_fsb_road(fsb, wx, wz, rsurf.road_y(wx, wz) + 0.002 + 0.006 * edge_fade, 0.018)

    # G1. West H-Verbundpflaster Bus & Taxi Turnaround Plaza (x = 581.5 .. 693.0)
    xs_plaza = sorted(set(
        [round(581.5 + k * 2.0, 2) for k in range(56)] +
        [581.5, 583.0, 588.0, 595.0, 599.0, 648.5, 658.0, 664.0, 668.5, 672.5, 676.5, 681.5, 685.5, 689.5, 691.5, 693.2]
    ))
    for i in range(len(xs_plaza) - 1):
        xa, xb = xs_plaza[i], xs_plaza[i + 1]
        if xb <= xa + 0.05:
            continue
        xm = 0.5 * (xa + xb)

        def _plaza_zn(xq):
            if xq <= 685.5:
                return lay.z_north_plaza_curb(xq)
            if xq <= 689.6:
                return -46.0
            dx = max(-lay.BOOTH_ARC_R, min(0.0, xq - lay.BOOTH_ARC_CX))
            return lay.BOOTH_ARC_CZ + math.sqrt(max(0.0, lay.BOOTH_ARC_R ** 2 - dx * dx)) - 0.15

        zn_a, zn_b = _plaza_zn(xa), _plaza_zn(xb)
        zs_a, zs_b = lay.z_paver_asphalt_seam(xa), lay.z_paver_asphalt_seam(xb)
        nz_s = 6
        for j in range(nz_s):
            t0, t1 = j / float(nz_s), (j + 1) / float(nz_s)
            z00 = zn_a * (1.0 - t0) + zs_a * t0
            z01 = zn_a * (1.0 - t1) + zs_a * t1
            z10 = zn_b * (1.0 - t0) + zs_b * t0
            z11 = zn_b * (1.0 - t1) + zs_b * t1
            zm = 0.25 * (z00 + z01 + z10 + z11)
            if lay.point_in_teardrop(xm, zm, margin=-0.95):
                continue
            p00 = v7.w2b(xa, _y_road_seam(xa, z00), z00, anc_x, anc_y, anc_z)
            p10 = v7.w2b(xb, _y_road_seam(xb, z10), z10, anc_x, anc_y, anc_z)
            p11 = v7.w2b(xb, _y_road_seam(xb, z11), z11, anc_x, anc_y, anc_z)
            p01 = v7.w2b(xa, _y_road_seam(xa, z01), z01, anc_x, anc_y, anc_z)
            v7.add_quad_dir(
                ab, p00, p10, p11, p01,
                [(xa * 0.62, z00 * 0.62), (xb * 0.62, z10 * 0.62),
                 (xb * 0.62, z11 * 0.62), (xa * 0.62, z01 * 0.62)], M["H_PAVER"], up,
            )

    # G2. Taxi / Kiss-and-Ride Painted Bays & StVO 229 TAXI Sign
    def _add_flat_stripe(xa, za, xb, zb, w_l=0.13, dy=0.015):
        dx, dz = xb - xa, zb - za
        L = math.hypot(dx, dz)
        if L < 0.05:
            return
        nx_l, nz_l = -dz / L * (w_l * 0.5), dx / L * (w_l * 0.5)
        corners = [(xa - nx_l, za - nz_l), (xb - nx_l, zb - nz_l),
                   (xb + nx_l, zb + nz_l), (xa + nx_l, za + nz_l)]
        pts = [v7.w2b(px, rsurf.road_y(px, pz) + dy, pz, anc_x, anc_y, anc_z) for px, pz in corners]
        v7.add_quad_dir(ab, pts[0], pts[1], pts[2], pts[3], [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_STRIPE"], up)
        # Hidden buried corner anchor pins keep each flat marking grounded on sloped FSB surface
        for px, pz in corners:
            yv = rsurf.road_y(px, pz) + dy
            deep = min(fsb.hgt_at(px, pz), fsb.surface_y(px, pz, "max_ground")) - 0.25
            pa = v7.w2b(px, yv, pz, anc_x, anc_y, anc_z)
            pbq = v7.w2b(px + 0.012, yv, pz + 0.012, anc_x, anc_y, anc_z)
            pc = v7.w2b(px + 0.012, deep, pz + 0.012, anc_x, anc_y, anc_z)
            pd = v7.w2b(px, deep, pz, anc_x, anc_y, anc_z)
            v7.add_quad_dir(ab, pa, pbq, pc, pd, [(0, 0), (0.02, 0), (0.02, 1), (0, 1)], M["WHITE_STRIPE"], Vector((1, 0, 0)))

    _add_flat_stripe(598.5, -41.4, 637.5, -41.4, 0.13)
    for tx_div in (598.5, 604.5, 610.5, 617.0, 623.5, 630.5, 637.5):
        _add_flat_stripe(tx_div, -43.85, tx_div, -41.4, 0.12)
    # White painted [X] keep-clear marking in westernmost parallel bay (matching satellite 1:1)
    _add_flat_stripe(599.0, -43.65, 604.0, -41.60, w_l=0.10, dy=0.015)
    _add_flat_stripe(599.0, -41.60, 604.0, -43.65, w_l=0.10, dy=0.015)

    p_ts = v7.w2b(644.2, rsurf.road_y(644.2, -44.6) + 0.11, -44.6, anc_x, anc_y, anc_z)
    v7.add_cylinder_seg(ab, p_ts - Vector((0, 0, 0.35)), p_ts + Vector((0, 0, 2.75)), 0.036, M["GALV"], n_sides=8)
    v7.add_box_frame(ab, p_ts + Vector((0, 0, 2.45)), Vector((1, 0, 0)), Vector((0, -1, 0)), 0.24, 0.022, p_ts.z + 2.20, p_ts.z + 2.70, M["GALV"])
    for fn_t in (Vector((0, -1, 0)), Vector((0, 1, 0))):
        v7.add_uv_quad(ab, p_ts + Vector((0, 0, 2.45)) + fn_t * 0.026, Vector((1, 0, 0)), fn_t, 0.44, 0.46, M["TAXI_SIGN"], (0, 0, 1, 1))

    # G2b. Straight North Sidewalk Curb Line (Cycle-2 1:1 satellite alignment: runs straight along
    #      lay.z_north_plaza_curb at z=-44.0 directly south of the 3-stall pocket, orange container,
    #      SW ramp apron, and Parkhaus lawn, then smoothly arcs northeast around Wheelset roundabout!)
    def _z_layby_curb(xq):
        return lay.z_north_plaza_curb(xq)

    # Comment #20: Recessed 3-stall perpendicular paved parking pocket immediately east of Orthopaedie's
    # south walkway (wx = 600.4 .. 608.6, wz = -54.2 .. -46.0, cleanly north of straight north sidewalk!)
    tg9.add_z_strip(
        ab, [600.4, 603.1, 605.8, 608.6],
        z_north_fn=lambda x: -54.20,
        z_south_fn=lambda x: -45.92,
        y_fn=lambda x, z, t: (rsurf.hgt_y(x, z) + 0.048) * (1.0 - t) + (rsurf.road_y(x, -44.0) + 0.135) * t,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["LAYBY_DARK"], uv_scale=0.62, nz_sub=3,
    )
    for sx_3 in (600.55, 603.18, 605.82, 608.45):
        p3_n = v7.w2b(sx_3 - 0.06, rsurf.hgt_y(sx_3, -53.95) + 0.064, -53.95, anc_x, anc_y, anc_z)
        p3_n2 = v7.w2b(sx_3 + 0.06, rsurf.hgt_y(sx_3, -53.95) + 0.064, -53.95, anc_x, anc_y, anc_z)
        p3_s2 = v7.w2b(sx_3 + 0.06, rsurf.road_y(sx_3, -44.0) + 0.130, -49.10, anc_x, anc_y, anc_z)
        p3_s = v7.w2b(sx_3 - 0.06, rsurf.road_y(sx_3, -44.0) + 0.130, -49.10, anc_x, anc_y, anc_z)
        v7.add_quad_dir(ab, p3_n, p3_n2, p3_s2, p3_s, [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_STRIPE"], up)
    # Concrete perimeter curb framing the 3-stall pocket
    tg9.add_z_strip(
        ab, [600.2, 604.5, 608.8],
        z_north_fn=lambda x: -54.42,
        z_south_fn=lambda x: -54.16,
        y_fn=lambda x, z, t: rsurf.hgt_y(x, z) + 0.072,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["LIGHT_CURB"], uv_scale=0.8, nz_sub=1,
    )

    # Comment #19: Wide smooth curved flared curb radii (R ~ 4.8 m) at central Parkhaus ramp exit/entry throat
    # (wx = 642.6 .. 659.2)
    def _z_layby_or_throat_curb(xq):
        if 642.6 < xq <= 647.5:
            t_fl = (xq - 642.6) / 4.9
            return _z_layby_curb(642.6) - 2.35 * (t_fl * t_fl)
        if 654.2 <= xq < 659.2:
            t_fr = (659.2 - xq) / 5.0
            return _z_layby_curb(659.2) - 2.35 * (t_fr * t_fr)
        return _z_layby_curb(xq)

    # G3. Comment 1: Continuous Light-Grey Concrete North Loop Sidewalk + Raised Curbs + Ramp Crossings
    anc_pk = fsb.hgt_at(641.7, -86.9)

    def _sw_ramp_plt(wx, wz):
        by = -86.9 - wz
        drv_y_throat, drv_y_south = -44.28, -42.86
        if by <= drv_y_throat + 0.06:
            return _clamp_fsb_road(fsb, wx, wz, rsurf.road_y(wx, wz) + 0.012, 0.016)
        if by <= drv_y_south:
            return _clamp_fsb_road(fsb, wx, wz, rsurf.road_y(wx, wz) + 0.026, 0.016)
        z_c = lay.z_north_plaza_curb(wx)
        z_s = z_c - 0.14
        t = max(0.0, min(1.0, (wz - (-61.8)) / max(1e-4, (z_s - (-61.8)))))
        yh = rsurf.hgt_y(wx, wz)
        yr = rsurf.road_y(wx, z_c)
        pg = max(yh + 0.035, (yh + 0.04) * (1.0 - t) + (yr + 0.09) * t)
        zg = (pg - anc_pk) + 0.032
        t_up = max(0.0, min(1.0, (by - drv_y_south) / max(1e-4, (-39.0 - drv_y_south))))
        z_crown = 0.376 + 0.036 * t_up - 0.005 * max(0.0, by - (-39.0))
        z_base = max(zg, z_crown)
        ts = max(0.0, min(1.0, (-41.55 - by) / (-41.55 - drv_y_south)))
        z_south = (rsurf.road_y(wx, -86.9 - drv_y_south) - anc_pk) + 0.026
        return _clamp_fsb_road(fsb, wx, wz, anc_pk + z_base * (1.0 - ts) + z_south * ts, 0.016)

    _pk_ry_out, _pk_ry_in = -42.8, -33.65
    _pk_z_rout = (rsurf.road_y(641.7 + 9.2, -86.9 - _pk_ry_out) - anc_pk) + 0.018
    _pk_z_rin = -0.98 + 0.01

    def _cen_ramp_plt(wx, wz):
        by = -86.9 - wz
        t = max(0.0, min(1.0, (by - _pk_ry_out) / (_pk_ry_in - _pk_ry_out)))
        return _clamp_fsb_road(fsb, wx, wz, anc_pk + _pk_z_rout * (1.0 - t) + _pk_z_rin * t, 0.016)

    def _north_sw_deck_y(wx, wz):
        return _clamp_fsb_road(
            fsb, wx, wz,
            max(
                rsurf.road_y(wx, _z_layby_curb(wx)) + 0.145,
                rsurf.hgt_y(wx, wz) + 0.045,
                rsurf.road_y(wx, wz) + 0.055,
            ), 0.018)

    add_north_loop_sidewalk_v16(
        ab, _z_layby_curb, _north_sw_deck_y,
        anc_x, anc_y, anc_z, rsurf, M,
        x0=581.5, x1=686.5, width=2.00, curb_h=0.145,
        ramp_gaps=[(616.2, 626.4, 0), (647.3, 654.5, 6)],
        sw_ramp_fn=_sw_ramp_plt, cen_ramp_fn=_cen_ramp_plt, fsb=fsb,
    )
    add_gutter_gully_grates(
        ab, [603.0, 624.5, 659.5, 677.5], _z_layby_curb,
        lambda x, z: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, z), 0.016),
        anc_x, anc_y, anc_z, M,
    )

    # Seamless Orthopaedie south walkway connection to straight north sidewalk (#20)
    tg9.add_z_strip(
        ab, [595.0, 600.35],
        z_north_fn=lambda x: -51.2,
        z_south_fn=lambda x: _z_layby_curb(x) - 1.94,
        y_fn=lambda x, z, t: (rsurf.hgt_y(x, -51.2) + 0.072) * (1.0 - t) + (rsurf.road_y(x, -44.0) + 0.140) * t,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["WARM_APRON"], uv_scale=0.90, nz_sub=2,
    )
    # Paved SW Parkhaus ramp apron north of the straight sidewalk (x = 616.5 .. 626.1)
    tg9.add_z_strip(
        ab, [616.5, 621.3, 626.1],
        z_north_fn=lambda x: -56.8,
        z_south_fn=lambda x: _z_layby_curb(x) - 1.94,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, (rsurf.hgt_y(x, z) + 0.04) * (1.0 - t) + (rsurf.road_y(x, -44.0) + 0.125) * t, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["H_PAVER"], uv_scale=0.52, nz_sub=3,
    )
    # Smooth flared herringbone throat at central Parkhaus ramp (#19)
    # Central lane strip (x 647.5..654.2) slopes gently down at the Z5 ramp slope so the
    # street-to-ramp handoff at z=-46.4..-53.25 has ZERO lip and matches Z5 ramp +0.012.
    _z5_rout_019 = rsurf.road_y(650.9, -42.8) + 0.018

    def _throat_y_019(x, z, t):
        yr = _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, z) + 0.012, 0.018)
        if 647.5 <= x <= 654.2 and z <= -44.1:
            tz = max(0.0, min(1.0, (-44.1 - z) / (-53.25 - (-44.1))))
            y_z5 = _z5_rout_019 + (208.6504 - _z5_rout_019) * tz + 0.012
            return min(yr, y_z5)
        return yr

    tg9.add_z_strip(
        ab, [642.6, 644.3, 646.0, 647.5, 650.8, 654.2, 655.8, 657.5, 659.2],
        z_north_fn=lambda x: _z_layby_or_throat_curb(x) - 0.16 if (x < 647.5 or x > 654.2) else -46.4,
        z_south_fn=lambda x: lay.z_north_plaza_curb(x) + 0.16,
        y_fn=_throat_y_019,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["H_PAVER"], uv_scale=0.52, nz_sub=2,
    )
    # Subtle dark cast-iron ACO transverse drainage grate + center lane divider line at central ramp mouth (#19)
    p_rg0 = v7.w2b(647.55, _clamp_fsb_road(fsb, 647.55, -45.32, rsurf.road_y(647.55, -45.2) + 0.016, 0.020), -45.32, anc_x, anc_y, anc_z)
    p_rg1 = v7.w2b(654.15, _clamp_fsb_road(fsb, 654.15, -45.32, rsurf.road_y(654.15, -45.2) + 0.016, 0.020), -45.32, anc_x, anc_y, anc_z)
    p_rg2 = v7.w2b(654.15, _clamp_fsb_road(fsb, 654.15, -45.04, rsurf.road_y(654.15, -45.0) + 0.016, 0.020), -45.04, anc_x, anc_y, anc_z)
    p_rg3 = v7.w2b(647.55, _clamp_fsb_road(fsb, 647.55, -45.04, rsurf.road_y(647.55, -45.0) + 0.016, 0.020), -45.04, anc_x, anc_y, anc_z)
    v7.add_quad_dir(ab, p_rg0, p_rg1, p_rg2, p_rg3, [(0, 0), (14, 0), (14, 1), (0, 1)], M["GULLY_GRATE"], up)
    _add_flat_stripe(650.9, -45.9, 650.9, -43.9, w_l=0.11, dy=0.017)

    tg9.add_z_strip(
        ab, [581.5, 585.0, 588.5, 592.4, 595.0],
        z_north_fn=lambda x: -62.2,
        z_south_fn=lambda x: _z_layby_curb(x) - 1.98,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.035,
                                 (rsurf.hgt_y(x, z) + 0.045) * (1.0 - t) + (rsurf.road_y(x, _z_layby_curb(x)) + 0.085) * t),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=5,
    )
    tg9.add_z_strip(
        ab, [600.2, 604.5, 608.7],
        z_north_fn=lambda x: -61.8,
        z_south_fn=lambda x: -54.35,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.038, rsurf.hgt_y(x, -54.3) + 0.06),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=2,
    )
    tg9.add_z_strip(
        ab, [608.6, 612.5, 616.5],
        z_north_fn=lambda x: -61.8,
        z_south_fn=lambda x: _z_layby_curb(x) - 1.98,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.035,
                                 (rsurf.hgt_y(x, z) + 0.04) * (1.0 - t) + (rsurf.road_y(x, _z_layby_curb(x)) + 0.085) * t),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=3,
    )
    xs_emb_w = sorted(set([626.1, 629.0, 631.4, 636.0, 640.0, 642.6, 645.0, 647.3] + [round(626.1 + k * 2.0, 2) for k in range(11)]))
    xs_emb_w = [x for x in xs_emb_w if 626.1 <= x <= 647.3]
    tg9.add_z_strip(
        ab, xs_emb_w,
        z_north_fn=lambda x: -61.8,
        z_south_fn=lambda x: _z_layby_curb(x) - 1.98,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.035,
                                 (rsurf.hgt_y(x, z) + 0.04) * (1.0 - t) + (rsurf.road_y(x, _z_layby_curb(x)) + 0.085) * t),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=4,
    )
    xs_emb_e = sorted(set([654.5, 657.5, 659.2, 662.5, 666.0, 669.5, 672.5, 675.5, 678.5, 681.5, 684.0, 685.4, 686.6] + [round(654.5 + k * 2.0, 2) for k in range(17)]))
    xs_emb_e = [x for x in xs_emb_e if 654.5 <= x <= 686.6]
    tg9.add_z_strip(
        ab, xs_emb_e,
        z_north_fn=lambda x: -61.8,
        z_south_fn=lambda x: _z_layby_curb(x) - 1.98,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.035,
                                 (rsurf.hgt_y(x, z) + 0.04) * (1.0 - t) + (rsurf.road_y(x, _z_layby_curb(x)) + 0.085) * t),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=4,
    )
    tg9.add_z_strip(
        ab, [685.2, 687.5, 689.8],
        z_north_fn=lambda x: -49.0,
        z_south_fn=lambda x: -41.5,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.05, rsurf.road_y(x, z) + 0.02),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["H_PAVER"], uv_scale=0.52, nz_sub=3,
    )
    tg9.add_z_strip(
        ab, [685.2, 689.8, 694.0, 700.0, 706.0, 712.0, 718.0, 722.0],
        z_north_fn=lambda x: -62.2,
        z_south_fn=lambda x: -49.0 if x < 689.6 else -35.2,
        y_fn=lambda x, z, t: _ground_above_fsb(fsb, rsurf, x, z, h_off=0.035, r_off=0.045, cap_above_h=0.10),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=5,
    )

    # G4. High-Frequency PBR Dark-Asphalt Bus Roadway (fine 1.6 m tiling -> ZERO smooth plastic!)
    xs_bus = sorted(set(
        [round(581.5 + k * 2.5, 2) for k in range(72)] +
        [581.5, 583.0, 586.0, 590.0, 595.0, 598.0, 648.5, 660.0, 672.0, 684.0, 689.5, 693.0,
         698.0, 705.0, 714.0, 725.0, 736.0, 745.0, 752.0, 756.0, 759.2, 760.8]
    ))

    def _bus_zn(xq):
        return lay.z_paver_asphalt_seam(xq) if xq <= 693.0 else lay.z_north_bus_curb(xq)

    tg9.add_z_strip(
        ab, xs_bus,
        z_north_fn=lambda x: _bus_zn(x) - 0.12,
        z_south_fn=lambda x: lay.z_south_bus_curb(x) + 0.14,
        y_fn=_y_road_seam,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["ASPHALT_RD"], uv_scale=0.62, nz_sub=3,
    )

    # Comment #33 & #23: Paved grey pedestrian sidewalk strip + 12 cm raised light-grey concrete curb
    # along the north edge of the asphalt bus lane (in front of Wheelset Island & Platz des Friedens)
    # + 3 galvanized StVO traffic sign posts clearly visible across the tracks on the left of compare_04!
    add_north_buslane_sidewalk_v12(
        ab, 664.8, 684.2,
        z_curb_fn=lambda x: lay.z_paver_asphalt_seam(x) - 0.04,
        z_back_fn=lambda x: -33.45,
        y_road_fn=rsurf.road_y,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, M=M, curb_h=0.125, taper_ends=True,
    )
    add_north_buslane_sidewalk_v12(
        ab, 702.2, 753.0,
        z_curb_fn=lay.z_north_bus_curb,
        z_back_fn=lambda x: lay.z_north_bus_curb(x) - 1.95,
        y_road_fn=rsurf.road_y,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, M=M, curb_h=0.12, taper_ends=True,
    )
    add_north_verge_stvo_posts(ab, rsurf, anc_x, anc_y, anc_z, M)

    # G5. Curved & Straight South Bus-Lane Curb (extended west to 581.5 around Kiosk Am ZOB!) + 2.1 m Warm Bus-Bay Apron
    add_raised_median_curb_v12(
        ab, 581.5, 688.8, lay.z_south_bus_curb, rsurf.road_y, anc_x, anc_y, anc_z, M,
        curb_h=0.128, curb_w=0.24,
    )

    def _wv_curb_back(xq):
        return lay.z_south_bus_curb(xq) + 0.22

    def _g2_ballast_north_z(xq):
        wx, wy, wz, _, _, nx, nz = spline.sample_x(xq)
        n2 = v7.track2_offset(xq)
        return wz + nz * (min(0.0, n2) - 1.45)

    def _west_apron_south_z(xq):
        # Comment #18: Western bus-unloading block-paved apron (wx = 591.5 .. 658.8) spans ~3.05 m south of
        # the north bus curb, leaving a natural green grass back verge along Gleis 2 ballast for verge_1..6 trees!
        z_bal = _g2_ballast_north_z(xq) - 1.35
        return max(_wv_curb_back(xq) + 1.85, min(_wv_curb_back(xq) + 3.05, z_bal))

    def _east_gruen_south_z(xq):
        # East of wx = 658.8 (south of Radsatz & Kundenzentrum, 04_booth_plaza_mar2024.png & 09_wikimedia left!):
        # Clean curbed green grass separator strip (Gruenstreifen) with ZERO trees & ZERO sidewalk pits!
        z_bal = _g2_ballast_north_z(xq) - 0.42
        return max(_wv_curb_back(xq) + 1.15, z_bal)

    # 1) Western Paved Bus-Unloading Apron (#18: wx = 591.5 .. 658.8 ONLY, matching real Google Satellite!)
    xs_apron_west = [591.5, 596.0, 602.0, 610.0, 618.0, 626.0, 634.0, 641.5, 648.0, 654.0, 658.8]
    tg9.add_z_strip(
        ab, xs_apron_west,
        z_north_fn=lambda x: _wv_curb_back(x) - 0.02,
        z_south_fn=_west_apron_south_z,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.124 - 0.008 * t, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["WARM_APRON"], uv_scale=0.92, nz_sub=2,
        skirt_south=0.14, skirt_mat=M["LIGHT_CURB"],
    )
    tg9.add_z_strip(
        ab, xs_apron_west,
        z_north_fn=lambda x: _wv_curb_back(x) - 0.02,
        z_south_fn=lambda x: _wv_curb_back(x) + 0.28,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.128, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["LIGHT_CURB"], uv_scale=0.80, nz_sub=1,
    )
    tg9.add_z_strip(
        ab, xs_apron_west,
        z_north_fn=lambda x: _west_apron_south_z(x) - 0.16,
        z_south_fn=lambda x: _west_apron_south_z(x) + 0.02,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.120, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["LIGHT_CURB"], uv_scale=0.80, nz_sub=1,
    )
    # Green grass back strip behind western paved apron (hosting verge_1..6 trees off the walking surface!)
    tg9.add_z_strip(
        ab, xs_apron_west,
        z_north_fn=lambda x: _west_apron_south_z(x) - 0.01,
        z_south_fn=lambda x: max(_west_apron_south_z(x) + 0.45, _g2_ballast_north_z(x) + 0.22),
        y_fn=lambda x, z, t: (rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.095) * (1.0 - t) + (terr.height_at(x, z) + 0.03) * t,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.55, nz_sub=2,
    )

    # 2) Comment 0: Continuous South Bus-Lane Concrete Sidewalk Continuation (wx = 658.8 .. 689.2)
    #    Seamless light-grey concrete sidewalk (exact same WARM_APRON material as wx=591.5..658.8,
    #    ZERO transverse color seam!) continuing east along the south curb to North Platform / Kundenzentrum,
    #    with a green grass verge strip remaining south of the sidewalk down to Gleis 2 ballast.
    xs_south_cont = [658.8, 664.0, 670.0, 675.0, 680.0, 685.5, 689.2]
    tg9.add_z_strip(
        ab, xs_south_cont,
        z_north_fn=lambda x: _wv_curb_back(x) - 0.02,
        z_south_fn=_west_apron_south_z,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.124 - 0.008 * t, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["WARM_APRON"], uv_scale=0.92, nz_sub=2,
        skirt_south=0.14, skirt_mat=M["LIGHT_CURB"],
    )
    tg9.add_z_strip(
        ab, xs_south_cont,
        z_north_fn=lambda x: _wv_curb_back(x) - 0.02,
        z_south_fn=lambda x: _wv_curb_back(x) + 0.28,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.128, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["LIGHT_CURB"], uv_scale=0.80, nz_sub=1,
    )
    tg9.add_z_strip(
        ab, xs_south_cont,
        z_north_fn=lambda x: _west_apron_south_z(x) - 0.16,
        z_south_fn=lambda x: _west_apron_south_z(x) + 0.02,
        y_fn=lambda x, z, t: _clamp_fsb_road(fsb, x, z, rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.120, 0.018),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["LIGHT_CURB"], uv_scale=0.80, nz_sub=1,
    )
    tg9.add_z_strip(
        ab, xs_south_cont,
        z_north_fn=lambda x: _west_apron_south_z(x) - 0.01,
        z_south_fn=lambda x: max(_west_apron_south_z(x) + 0.45, _g2_ballast_north_z(x) + 0.22),
        y_fn=lambda x, z, t: (rsurf.road_y(x, lay.z_south_bus_curb(x)) + 0.095) * (1.0 - t) + (terr.height_at(x, z) + 0.03) * t,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.55, nz_sub=2,
    )

    # 2 slim dark luminaire poles strictly along the western #18 bus apron (removed 647.5 duplicate 3.4 m from catenary mast at 647.64,-17.99)
    for lx_si in (602.5, 625.0):
        lz_si = lay.z_south_bus_curb(lx_si) + 1.35
        ly_si = rsurf.road_y(lx_si, lay.z_south_bus_curb(lx_si)) + 0.122
        pl_si = v7.w2b(lx_si, ly_si, lz_si, anc_x, anc_y, anc_z)
        v7.add_cylinder_seg(ab, pl_si - Vector((0, 0, 0.80)), pl_si + Vector((0, 0, 5.45)), 0.055, M["ANTHRACITE"], n_sides=8)
        v7.add_box_frame(ab, pl_si + Vector((0, 0.28, 5.45)), Vector((1, 0, 0)), Vector((0, 1, 0)), 0.12, 0.32, pl_si.z + 5.40, pl_si.z + 5.50, M["ANTHRACITE"])

    # G5b. Freestanding Blue NVV DFI Electronic Departure Boards w/ Crisp White Header & Glowing Amber LED Rows:
    #   1) Refined Center-Island DFI (09_south_platform_wikimedia_fullres.png left-center):
    #      Slender light-grey/silver square steel post on narrow curb/verge strip supporting a compact
    #      royal-blue double-sided LED display box (0.80 x 0.56 x 0.12 m, NEVER mirrored on either side!)
    wx_d1, wz_d1 = 674.5, -21.48
    _, _, _, tx1, tz1, nx1, nz1 = spline.sample_x(wx_d1)
    u_tr1 = Vector((tx1, -tz1, 0.0)).normalized()
    v_tr1 = Vector((nx1, -nz1, 0.0)).normalized()
    ang_d1 = math.radians(18.0)
    ca1, sa1 = math.cos(ang_d1), math.sin(ang_d1)
    u_dfi1 = (u_tr1 * ca1 + v_tr1 * sa1).normalized()
    v_dfi1 = (-u_tr1 * sa1 + v_tr1 * ca1).normalized()
    wy_d1 = rsurf.road_y(wx_d1, lay.z_south_bus_curb(wx_d1)) + 0.122
    p_d1 = v7.w2b(wx_d1, wy_d1, wz_d1, anc_x, anc_y, anc_z)
    v7.add_box_frame(ab, p_d1, u_dfi1, v_dfi1, 0.12, 0.12, p_d1.z - 0.55, p_d1.z - 0.01, M["CONC_DARK"])
    v7.add_box_frame(ab, p_d1, u_dfi1, v_dfi1, 0.056, 0.056, p_d1.z - 0.04, p_d1.z + 0.28, M["ANTHRACITE"])
    v7.add_box_frame(ab, p_d1, u_dfi1, v_dfi1, 0.048, 0.048, p_d1.z + 0.28, p_d1.z + 2.92, M["DFI_SILVER"])
    v7.add_box_frame(ab, p_d1, u_dfi1, v_dfi1, 0.054, 0.054, p_d1.z + 2.91, p_d1.z + 2.95, M["ANTHRACITE"])
    bw_d1, bh_d1, bt_d1 = 0.80, 0.56, 0.060
    zlo_d1 = p_d1.z + 2.30
    zhi_d1 = zlo_d1 + bh_d1
    p_box1 = p_d1 + u_dfi1 * (0.048 + 0.032 + bw_d1 * 0.5)
    v7.add_box_frame(ab, p_box1, u_dfi1, v_dfi1, bw_d1 * 0.5, bt_d1, zlo_d1, zhi_d1, M["DFI_BLUE"])
    p_br1 = p_d1 + u_dfi1 * 0.064
    for z_br1 in (zlo_d1 + 0.10, zhi_d1 - 0.10):
        v7.add_box_frame(ab, p_br1, u_dfi1, v_dfi1, 0.038, 0.030, z_br1 - 0.022, z_br1 + 0.022, M["DFI_SILVER"])
    p_led1_c = Vector((p_box1.x, p_box1.y, 0.5 * (zlo_d1 + zhi_d1)))
    for fn1 in (v_dfi1, -v_dfi1):
        r_f1 = Vector((0.0, 0.0, 1.0)).cross(fn1).normalized()
        v7.add_uv_quad(
            ab, p_led1_c + fn1 * (bt_d1 + 0.004), r_f1, fn1,
            bw_d1 - 0.024, bh_d1 - 0.024, M["DFI_PANEL"], (0.0, 0.0, 1.0, 1.0),
        )

    #   2) Freestanding South-verge post-mounted DFI behind the rails in compare_03 (step_530_shot_1_sv_kundenzentrum_foto1.png!):
    #      Stands on its own freestanding vertical white/light-grey steel post behind the rails on the south side
    #      (wx=710.85, wz=-12.78 -> post aligned directly behind right edge of yellow balise inside the open west canopy bay,
    #      at elevation z_box = 2.18..2.64 m cleanly above the low hedge with a clear ~0.60 m open gap below the dark
    #      underside of the canopy roof and the vertical white/light-grey post descending visibly on the left!).
    wx_d2, wz_d2 = 710.85, -12.78
    wy_d2 = terr.height_at(wx_d2, wz_d2) + 0.03
    p_d2 = v7.w2b(wx_d2, wy_d2, wz_d2, anc_x, anc_y, anc_z)
    # Right-handed basis (u_d2 x v_d2 = +Z): u_d2 points SW (viewer's RIGHT in c3), v_d2 points NW toward c3 camera!
    u_d2 = Vector((-0.60, -0.80, 0.0)).normalized()
    v_d2 = Vector((0.80, -0.60, 0.0)).normalized()
    v7.add_box_frame(ab, p_d2, u_d2, v_d2, 0.13, 0.13, p_d2.z - 0.55, p_d2.z - 0.01, M["CONC_DARK"])
    v7.add_box_frame(ab, p_d2, u_d2, v_d2, 0.068, 0.068, p_d2.z - 0.04, p_d2.z + 0.30, M["ANTHRACITE"])
    v7.add_box_frame(ab, p_d2, u_d2, v_d2, 0.058, 0.058, p_d2.z + 0.30, p_d2.z + 2.68, M["WHITE_STRIPE"])
    v7.add_box_frame(ab, p_d2, u_d2, v_d2, 0.066, 0.066, p_d2.z + 2.67, p_d2.z + 2.71, M["ANTHRACITE"])
    bw_d2, bh_d2, bt_d2 = 1.06, 0.46, 0.070
    zlo_d2 = p_d2.z + 2.18
    zhi_d2 = zlo_d2 + bh_d2
    p_box2 = p_d2 + u_d2 * (0.058 + 0.036 + bw_d2 * 0.5)
    # Deep royal-blue NVV outer housing & lower strip + recessed dark amber-LED matrix upper 72%
    v7.add_box_frame(ab, p_box2, u_d2, v_d2, bw_d2 * 0.5, bt_d2, zlo_d2, zhi_d2, M["DFI_BLUE"])
    p_br2 = p_d2 + u_d2 * 0.076
    for z_br2 in (zlo_d2 + 0.09, zhi_d2 - 0.09):
        v7.add_box_frame(ab, p_br2, u_d2, v_d2, 0.046, 0.036, z_br2 - 0.024, z_br2 + 0.024, M["WHITE_STRIPE"])
    z_led_lo = zlo_d2 + 0.125
    z_led_hi = zhi_d2 - 0.022
    p_led_c = Vector((p_box2.x, p_box2.y, 0.5 * (z_led_lo + z_led_hi)))
    for fn2 in (v_d2, -v_d2):
        r_f2 = Vector((0.0, 0.0, 1.0)).cross(fn2).normalized()
        v7.add_uv_quad(
            ab, p_led_c + fn2 * (bt_d2 + 0.005), r_f2, fn2,
            bw_d2 - 0.04, (z_led_hi - z_led_lo), M["POST_DFI_LED"], (0.0, 0.0, 1.0, 1.0),
        )

    # G6. South Charcoal-Warm-Grey Coarse-Grain Asphalt Footpath (sRGB ~ 86,83,78, fine 1.2 m tiling,
    #     exact 16.5 cm step below 6-segment concave Kasseler Sonderbord + flush 12 cm dark stone gutter edge
    #     + natural organic earthy-moss & wild-grass verge sRGB ~ 82,92,52 at brick wall toe! Images 1 & 3!)
    xs_sc = sorted(set(
        [round(576.0 + k * 2.0, 2) for k in range(93)] +
        [576.0, 583.0, 584.0, 598.0, 615.0, 635.0, 638.5, 650.5, 670.0, 690.0, 700.5, 704.2, 706.0, 720.0, 744.0, 752.0, 759.2, 760.8]
    ))

    def _cyc_north_z(xq):
        wx, wy, wz, _, _, nx, nz = spline.sample_x(xq)
        if 701.8 < xq < 706.5:
            # Smoothly follow the east bicycle-rack platform nose curve
            return wz + nz * 3.85
        return wz + nz * 3.98

    def _cyc_south_z(xq):
        wx, wy, wz, _, _, nx, nz = spline.sample_x(xq)
        # Along South Platform brick wall (638..702), footpath ends at n=+6.74 -> 12 cm dark stone gutter (6.74..6.86)
        # -> natural earthy-moss & wild-grass verge (6.86..7.40) meeting proud brick piers & recessed panels cleanly!
        n_s = 6.74 if (638.0 <= xq <= 701.5) else lay.south_cycleway_south_n(xq)
        if 634.0 < xq < 638.0:
            t_b = (xq - 634.0) / 4.0
            n_s = lay.south_cycleway_south_n(xq) * (1.0 - t_b) + 6.74 * t_b
        elif 701.5 < xq < 706.5:
            t_b = (706.5 - xq) / 5.0
            n_s = lay.south_cycleway_south_n(xq) * (1.0 - t_b) + 6.74 * t_b
        return wz + nz * n_s

    def _y_cyc(xq, zq, _t=0.0):
        wx, wy, wz, _, _, nx, nz = spline.sample_x(xq)
        # Along South Platform (638.5..701.6), footpath sits at wy + 0.090 m -> exact 16.5 cm below wy + 0.255 m Kasseler Sonderbord!
        plat_fade = 0.0
        if 634.0 <= xq <= 707.5:
            if xq < 638.5:
                plat_fade = (xq - 634.0) / 4.5
            elif xq > 701.6:
                plat_fade = (707.5 - xq) / 5.9
            else:
                plat_fade = 1.0
        y_low = max(terr.height_at(xq, zq) + 0.045, wy - 0.01)
        y_high = max(terr.height_at(xq, zq) + 0.045, wy + 0.090)
        y_base = y_low * (1.0 - plat_fade) + y_high * plat_fade
        if xq > 748.0:
            te = max(0.0, min(1.0, (xq - 748.0) / 11.5))
            return y_base * (1.0 - te) + (rsurf.road_y(xq, zq) + 0.005) * te
        return y_base

    tg9.add_z_strip(
        ab, xs_sc,
        z_north_fn=_cyc_north_z,
        z_south_fn=_cyc_south_z,
        y_fn=_y_cyc,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["FOOTPATH_ASP"], uv_scale=0.84, nz_sub=3,
        skirt_south=0.22, skirt_mat=M["CONC_DARK"],
    )
    # Image 1 Fix: Flush 12 cm weathered dark-grey asphalt/stone gutter edge strip right at the south edge of footpath asphalt!
    tg9.add_z_strip(
        ab, xs_sc,
        z_north_fn=lambda x: _cyc_south_z(x) - 0.005,
        z_south_fn=lambda x: _cyc_south_z(x) + 0.120,
        y_fn=lambda x, z, t: _y_cyc(x, _cyc_south_z(x)) + 0.003 + 0.004 * t,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GUTTER_EDGE"], uv_scale=1.0, nz_sub=1,
    )
    # Image 1 Fix: Natural narrow organic earthy-moss & wild-grass verge (sRGB ~ 82,92,52, ZERO teal, ZERO stepped blocks!)
    tg9.add_z_strip(
        ab, xs_sc,
        z_north_fn=lambda x: _cyc_south_z(x) + 0.115,
        z_south_fn=lambda x: _cyc_south_z(x) + 0.64,
        y_fn=lambda x, z, t: _y_cyc(x, _cyc_south_z(x)) + 0.007 + 0.024 * t + 0.008 * math.sin(x * 1.9 + t * 3.1),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["MOSS_VERGE"], uv_scale=0.85, nz_sub=3,
    )
    tg9.add_z_strip(
        ab, xs_sc,
        z_north_fn=lambda x: _cyc_south_z(x) + 0.60,
        z_south_fn=lambda x: max(_cyc_south_z(x) + 1.05, -0.20),
        y_fn=lambda x, z, t: (_y_cyc(x, _cyc_south_z(x)) + 0.030) * (1.0 - t) + (terr.height_at(x, z) + 0.03) * t,
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.45, nz_sub=2,
    )
    for x_seg in ([576.0, 584.0, 596.0, 608.0, 620.0, 635.2], [703.8, 714.0, 728.0, 742.0, 756.0]):
        tg9.add_z_strip(
            ab, x_seg,
            z_north_fn=lambda x: spline.sample_x(x)[2] + spline.sample_x(x)[6] * 1.45,
            z_south_fn=lambda x: _cyc_north_z(x) + 0.06,
            y_fn=lambda x, z, t: (terr.height_at(x, z) + 0.03) * (1.0 - t) + (_y_cyc(x, z) + 0.006) * t,
            anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.38, nz_sub=2,
        )

    # G7. Platz des Friedens East Walkway & Lawn Connection
    tg9.add_z_strip(
        ab, [748.0, 752.0, 756.0, 760.5],
        z_north_fn=lambda x: -43.5,
        z_south_fn=lambda x: lay.z_north_bus_curb(x) - 1.85,
        y_fn=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.035, rsurf.road_y(x, z) + 0.11),
        anc_x=anc_x, anc_y=anc_y, anc_z=anc_z, mat_idx=M["GRASS_VERGE"], uv_scale=0.35, nz_sub=3,
    )
    path_rings = [
        (754.6, 758.6, -43.5),
        (753.8, 758.2, -39.5),
        (752.8, 757.4, -35.2),
        (751.6, 756.6, -31.0),
    ]
    for ri in range(len(path_rings) - 1):
        xa0, xb0, z0 = path_rings[ri]
        xa1, xb1, z1 = path_rings[ri + 1]
        pts_w = [(xa0, z0), (xb0, z0), (xb1, z1), (xa1, z1)]
        pts_b = [v7.w2b(px, max(rsurf.hgt_y(px, pz) + 0.06, rsurf.road_y(px, pz) + 0.12), pz, anc_x, anc_y, anc_z)
                 for px, pz in pts_w]
        v7.add_quad_dir(ab, pts_b[0], pts_b[1], pts_b[2], pts_b[3],
                        [(px * 0.62, pz * 0.62) for px, pz in pts_w], M["PLAT_SLAB"], up)

    # --------------------------------------------------------------------------
    # G8. LIVE FSB ROAD-SAFE HELPER + COMPARE_02 WEST KIOSK FORECOURT +
    #     COMPARE_04 IMAGE 5 SHRUB CLUSTER & IMAGE 6 EAST HORIZON CORRIDOR (770..860)
    # --------------------------------------------------------------------------
    gmask_boxes = [(583.0, 759.0, -61.5, -0.5), (748.5, 788.0, -5.5, 32.0)]
    live_asph_tris = []
    for ix_t, iz_t in [(401, 399), (401, 400), (402, 399), (402, 400)]:
        pf_t = os.path.join(rc.FSB_CACHE, f"{ix_t}_{iz_t}.fsb")
        if not os.path.exists(pf_t):
            continue
        hdr_t, pay_t = fsu._read_fsb(pf_t)
        secs_t = hdr_t["sections"]
        tcx_t, tcz_t = float(hdr_t["cx"]), float(hdr_t["cz"])
        gp_t = fsu._decode_section(pay_t, secs_t["ground_pos"]).reshape(-1, 3)
        wxt_a, wzt_a = tcx_t + gp_t[:, 0] * 0.02, tcz_t + gp_t[:, 2] * 0.02
        gidx_t = fsu._decode_section(pay_t, secs_t["ground_idx"]).reshape(-1, 3)
        ga8_t = fsu._decode_section(pay_t, secs_t["ground_a8"])
        for kt in range(len(gidx_t)):
            if int(ga8_t[gidx_t[kt, 0]]) not in (0, 13):
                continue
            tr = gidx_t[kt]
            x0t, x1t, x2t = float(wxt_a[tr[0]]), float(wxt_a[tr[1]]), float(wxt_a[tr[2]])
            z0t, z1t, z2t = float(wzt_a[tr[0]]), float(wzt_a[tr[1]]), float(wzt_a[tr[2]])
            if max(x0t, x1t, x2t) < 555.0 or min(x0t, x1t, x2t) > 872.0 or max(z0t, z1t, z2t) < -75.0 or min(z0t, z1t, z2t) > 15.0:
                continue
            cxt, czt = (x0t + x1t + x2t) / 3.0, (z0t + z1t + z2t) / 3.0
            if any(gm[0] <= cxt <= gm[1] and gm[2] <= czt <= gm[3] for gm in gmask_boxes):
                continue
            live_asph_tris.append((min(x0t, x1t, x2t), max(x0t, x1t, x2t), min(z0t, z1t, z2t), max(z0t, z1t, z2t),
                                   x0t, z0t, x1t, z1t, x2t, z2t))

    def _hits_live_fsb_asphalt(px, pz, pad=0.18):
        for dx_p, dz_p in ((0.0, 0.0), (-pad, 0.0), (pad, 0.0), (0.0, -pad), (0.0, pad)):
            qx, qz = px + dx_p, pz + dz_p
            for xmin, xmax, zmin, zmax, x0t, z0t, x1t, z1t, x2t, z2t in live_asph_tris:
                if xmin <= qx <= xmax and zmin <= qz <= zmax:
                    d0 = (qx - x1t) * (z0t - z1t) - (x0t - x1t) * (qz - z1t)
                    d1 = (qx - x2t) * (z1t - z2t) - (x1t - x2t) * (qz - z2t)
                    d2 = (qx - x0t) * (z2t - z0t) - (x2t - x0t) * (qz - z0t)
                    if not (((d0 < 0) or (d1 < 0) or (d2 < 0)) and ((d0 > 0) or (d1 > 0) or (d2 > 0))):
                        return True
        return False

    def _add_safe_z_strip(xs_arr, z_n_fn, z_s_fn, y_fn_s, mat_idx, uv_sc=0.62, nz_sub=3, skirt_n=0.0, skirt_s=0.0):
        for idx_s in range(len(xs_arr) - 1):
            xa, xb = xs_arr[idx_s], xs_arr[idx_s + 1]
            if xb <= xa + 0.02:
                continue
            zna, zsa = z_n_fn(xa), z_s_fn(xa)
            znb, zsb = z_n_fn(xb), z_s_fn(xb)
            if zsa <= zna + 0.03 and zsb <= znb + 0.03:
                continue
            for j in range(nz_sub):
                t0, t1 = j / float(nz_sub), (j + 1) / float(nz_sub)
                z00 = zna + (zsa - zna) * t0
                z01 = zna + (zsa - zna) * t1
                z10 = znb + (zsb - znb) * t0
                z11 = znb + (zsb - znb) * t1
                pts_q = [(xa, z00), (xb, z10), (xb, z11), (xa, z01), (0.5 * (xa + xb), 0.25 * (z00 + z01 + z10 + z11))]
                if any(_hits_live_fsb_asphalt(qx, qz) for qx, qz in pts_q):
                    continue
                y00, y10 = y_fn_s(xa, z00, t0), y_fn_s(xb, z10, t0)
                y11, y01 = y_fn_s(xb, z11, t1), y_fn_s(xa, z01, t1)
                p00 = v7.w2b(xa, y00, z00, anc_x, anc_y, anc_z)
                p10 = v7.w2b(xb, y10, z10, anc_x, anc_y, anc_z)
                p11 = v7.w2b(xb, y11, z11, anc_x, anc_y, anc_z)
                p01 = v7.w2b(xa, y01, z01, anc_x, anc_y, anc_z)
                v7.add_quad_dir(
                    ab, p00, p10, p11, p01,
                    [(xa * uv_sc, z00 * uv_sc), (xb * uv_sc, z10 * uv_sc),
                     (xb * uv_sc, z11 * uv_sc), (xa * uv_sc, z01 * uv_sc)],
                    mat_idx, up,
                )
                if skirt_n > 0.0 and j == 0:
                    b00 = p00 - Vector((0, 0, skirt_n))
                    b10 = p10 - Vector((0, 0, skirt_n))
                    v7.add_quad_dir(ab, b00, b10, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LIGHT_CURB"], Vector((0, 1, 0)))
                if skirt_s > 0.0 and j == nz_sub - 1:
                    b01 = p01 - Vector((0, 0, skirt_s))
                    b11 = p11 - Vector((0, 0, skirt_s))
                    v7.add_quad_dir(ab, b01, b11, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], M["LIGHT_CURB"], Vector((0, -1, 0)))

    # G8a. compare_02 West / Bottom-Left Aerial Corner (Rudolf-Diesel-Str. x West Bus Loop & Kiosk Am ZOB):
    #   1) West roadside grass verge east of Rudolf-Diesel-Str. sidewalk (wx = 572.8 .. 582.0, wz = -62.2 .. -40.2)
    _add_safe_z_strip(
        [572.8, 575.5, 578.5, 581.8],
        z_n_fn=lambda x: -62.2,
        z_s_fn=lambda x: -40.2,
        y_fn_s=lambda x, z, t: max(rsurf.hgt_y(x, z) + 0.035, rsurf.road_y(x, z) + 0.045),
        mat_idx=M["GRASS_VERGE"], uv_sc=0.35, nz_sub=5,
    )

    #   2) Kiosk Am ZOB Chamfered Light-Grey Concrete-Paver Plaza Forecourt (wx = 572.8 .. 596.2, wz = -31.8 .. -8.6)
    def _kiosk_forecourt_zn(xq):
        if xq < 581.5:
            t_k = max(0.0, (xq - 572.8) / (581.5 - 572.8))
            return -29.2 * (1.0 - t_k) + (lay.z_south_bus_curb(581.5) + 0.18) * t_k
        return lay.z_south_bus_curb(xq) + 0.20

    def _kiosk_forecourt_zs(xq):
        if xq <= 586.5:
            return -9.40
        t_c = min(1.0, (xq - 586.5) / (596.2 - 586.5))
        return -9.40 * (1.0 - t_c) + (_kiosk_forecourt_zn(596.2) + 0.25) * t_c

    def _kiosk_forecourt_y(xq, zq, _t=0.0):
        # Flush on capped FSB terrain; stays ~3.5 cm below Kiosk_ConcreteApron near anchor (210.49 m).
        return _ground_above_fsb(fsb, rsurf, xq, zq, h_off=0.042, r_off=0.092, cap_above_h=0.12)

    xs_kiosk_fc = [572.8, 575.0, 577.5, 580.0, 581.5, 583.5, 586.5, 589.5, 592.8, 596.2]
    _add_safe_z_strip(
        xs_kiosk_fc,
        z_n_fn=_kiosk_forecourt_zn,
        z_s_fn=_kiosk_forecourt_zs,
        y_fn_s=_kiosk_forecourt_y,
        mat_idx=M["PLAT_SLAB"], uv_sc=0.66, nz_sub=4, skirt_n=0.14, skirt_s=0.14,
    )
    # Segmented light-grey concrete perimeter edging curb along the chamfered south/east & west forecourt borders
    _add_safe_z_strip(
        xs_kiosk_fc,
        z_n_fn=lambda x: _kiosk_forecourt_zs(x) - 0.18,
        z_s_fn=lambda x: _kiosk_forecourt_zs(x) + 0.02,
        y_fn_s=lambda x, z, t: _kiosk_forecourt_y(x, z) + 0.008,
        mat_idx=M["LIGHT_CURB"], uv_sc=0.80, nz_sub=1, skirt_s=0.16,
    )
    # Seamless SW/S grass verge closing 100% of groundMask around Kiosk Am ZOB down to Gleis 1 ballast (ZERO black gaps!)
    _add_safe_z_strip(
        [572.8, 576.0, 580.0, 583.0, 586.5, 589.5, 593.5, 597.5],
        z_n_fn=lambda x: _kiosk_forecourt_zs(x) - 0.04,
        z_s_fn=lambda x: max(_kiosk_forecourt_zs(x) + 0.25, _g2_ballast_north_z(x) + 0.30),
        y_fn_s=lambda x, z, t: (_kiosk_forecourt_y(x, z) - 0.012) * (1.0 - t) + (terr.height_at(x, z) + 0.032) * t,
        mat_idx=M["GRASS_VERGE"], uv_sc=0.40, nz_sub=3,
    )

    # Dark-green 3D ornamental shrub beds framing Kiosk Am ZOB + Image 5 2.4 m veil shrub cluster on Friedens lawn!
    uv_lay_g = ab.bm.loops.layers.uv.verify()
    def _add_world_shrub_run(wx0, wz0, wx1, wz1, w_sh, h_sh, seed_sh, card_sz=0.68):
        # Anchor shrubs to capped local deck/terrain height so cores bury cleanly (never float on IDW road_y).
        p0_b = v7.w2b(wx0, _ground_above_fsb(fsb, rsurf, wx0, wz0, h_off=0.045, r_off=0.07, cap_above_h=0.12), wz0, anc_x, anc_y, anc_z)
        p1_b = v7.w2b(wx1, _ground_above_fsb(fsb, rsurf, wx1, wz1, h_off=0.045, r_off=0.07, cap_above_h=0.12), wz1, anc_x, anc_y, anc_z)
        def _z_sh_fn(bx, by):
            wx_q = anc_x + bx
            wz_q = anc_z - by
            return v7.w2b(wx_q, _ground_above_fsb(fsb, rsurf, wx_q, wz_q, h_off=0.045, r_off=0.07, cap_above_h=0.12), wz_q, anc_x, anc_y, anc_z).z
        z5h.add_organic_trimmed_hedge_full(
            ab.bm, uv_lay_g, (p0_b.x, p0_b.y), (p1_b.x, p1_b.y), _z_sh_fn,
            width=w_sh, height=h_sh, core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"],
            seed=seed_sh, leaf_card_size=card_sz,
        )

    # Kiosk Am ZOB & Parkhaus ramp throat dark ornamental shrub beds (#19, #20, #21!)
    _add_world_shrub_run(585.8, -24.5, 591.4, -22.6, w_sh=1.05, h_sh=0.92, seed_sh=5871, card_sz=0.88)
    _add_world_shrub_run(574.8, -12.3, 583.8, -11.4, w_sh=1.05, h_sh=0.95, seed_sh=5742, card_sz=0.88)
    _add_world_shrub_run(632.5, -52.8, 644.8, -49.2, w_sh=1.85, h_sh=1.55, seed_sh=6431, card_sz=0.96)
    _add_world_shrub_run(655.8, -49.0, 663.5, -51.4, w_sh=1.85, h_sh=1.55, seed_sh=6581, card_sz=0.96)
    _add_world_shrub_run(608.8, -53.8, 614.8, -51.6, w_sh=1.40, h_sh=1.30, seed_sh=6112, card_sz=0.98)
    # Image 5: 2.42 m tall lush shrub cluster on Friedens north lawn veiling far-left grey building windows in compare_04!
    _add_world_shrub_run(684.6, -51.8, 693.6, -47.5, w_sh=1.55, h_sh=2.42, seed_sh=6895, card_sz=0.82)

    # G8b. Image 6: Small Royal-Blue Cycleway/Pedestrian StVO 240/241 Poles at wx = 705.5, 742.0, 758.0
    n_c_face = Vector((-0.92, -0.39, 0.0)).normalized()
    r_c_dir = up.cross(n_c_face).normalized()
    for x_cp in (705.5, 742.0, 758.0):
        wx_p, wy_p, wz_p, _, _, nx_p, nz_p = spline.sample_x(x_cp)
        px_p, pz_p = wx_p + nx_p * 3.55, wz_p + nz_p * 3.55
        py_p = max(terr.height_at(px_p, pz_p) + 0.05, _y_cyc(x_cp, pz_p) + 0.02)
        pb_cp = v7.w2b(px_p, py_p, pz_p, anc_x, anc_y, anc_z)
        v7.add_cylinder_seg(ab, pb_cp - Vector((0, 0, 0.25)), pb_cp + Vector((0, 0, 2.36)), 0.028, M["GALV"], n_sides=10)
        p_plq = pb_cp + Vector((0, 0, 2.12))
        v7.add_box_frame(ab, p_plq, r_c_dir, n_c_face, 0.21, 0.010, p_plq.z - 0.21, p_plq.z + 0.21, M["GALV"])
        v7.add_uv_quad(ab, p_plq + n_c_face * 0.013, r_c_dir, n_c_face, 0.42, 0.42, M["STVO_SIGNS"], UV_STVO_BLUE_CYCLE)

    # G8c. Image 6: Extended East Cycleway/Footpath + Dark Trackbed/Rails/Catenary + Hedge Horizon Ribbon (wx = 770.4 .. 860.0)
    wx_812, wy_812, wz_812, tx_812, tz_812, nx_812, nz_812 = spline.sample_x(812.0)

    def _sample_rail_ext(xq):
        if xq <= 812.0:
            return spline.sample_x(xq)
        dx_e = xq - 812.0
        wx_e = wx_812 + dx_e
        wz_e = wz_812 + (tz_812 / max(0.5, tx_812)) * dx_e
        wy_t = terr.height_at(wx_e, wz_e) + 0.16
        t_bl = min(1.0, dx_e / 12.0)
        wy_lin = wy_812 - 0.026 * dx_e
        wy_e = wy_lin * (1.0 - t_bl) + wy_t * t_bl
        return (wx_e, wy_e, wz_e, tx_812, tz_812, nx_812, nz_812)

    # Extend Gleis 1 ballast, sleepers, running rails & 2 distant catenary portals from 813.0 to 860.0
    xs_ext_rail = [round(812.0 + k * 4.0, 2) for k in range(13)]
    prev_eb = None
    s_eb = 0.0
    for ie, xq_e in enumerate(xs_ext_rail):
        wx_e, wy_e, wz_e, _, _, nx_e, nz_e = _sample_rail_ext(xq_e)
        if _hits_live_fsb_asphalt(wx_e, wz_e, pad=0.30):
            prev_eb = None
            continue
        eb_pts = [
            v7.w2b(wx_e + nx_e * 2.05, wy_e - 0.42, wz_e + nz_e * 2.05, anc_x, anc_y, anc_z),
            v7.w2b(wx_e + nx_e * 1.48, wy_e - 0.15, wz_e + nz_e * 1.48, anc_x, anc_y, anc_z),
            v7.w2b(wx_e - nx_e * 1.48, wy_e - 0.15, wz_e - nz_e * 1.48, anc_x, anc_y, anc_z),
            v7.w2b(wx_e - nx_e * 2.05, wy_e - 0.42, wz_e - nz_e * 2.05, anc_x, anc_y, anc_z),
        ]
        if prev_eb is not None:
            ds_e = abs(xq_e - xs_ext_rail[ie - 1])
            s0e, s1e = s_eb, s_eb + ds_e
            s_eb = s1e
            for ke in range(3):
                v7.add_quad_dir(
                    ab, prev_eb[ke], eb_pts[ke], eb_pts[ke + 1], prev_eb[ke + 1],
                    [(s0e * 1.1, ke), (s1e * 1.1, ke), (s1e * 1.1, ke + 1), (s0e * 1.1, ke + 1)],
                    M["BALLAST"], up,
                )
        prev_eb = eb_pts

    for side_e in (-v7.GAUGE_HALF, +v7.GAUGE_HALF):
        rpts_e = []
        for xq_e in xs_ext_rail:
            wx_e, wy_e, wz_e, _, _, nx_e, nz_e = _sample_rail_ext(xq_e)
            rpts_e.append((wx_e + nx_e * side_e, wy_e, wz_e + nz_e * side_e, nx_e, nz_e))
        _add_running_rail_v13(rpts_e)

    xsl_e = 814.5
    while xsl_e <= 859.0:
        wx_e, wy_e, wz_e, tx_e, tz_e, nx_e, nz_e = _sample_rail_ext(xsl_e)
        if not _hits_live_fsb_asphalt(wx_e, wz_e, pad=0.25):
            p_sle = v7.w2b(wx_e, wy_e - 0.118, wz_e, anc_x, anc_y, anc_z)
            v7.add_box_frame(ab, p_sle, Vector((tx_e, -tz_e, 0.0)), Vector((nx_e, -nz_e, 0.0)),
                             0.11, 1.12, p_sle.z - 0.09, p_sle.z, M["SLEEPER"], uv_scale=0.9)
        xsl_e += 1.65

    for xm_e in (828.0, 852.0):
        wx_e, wy_e, wz_e, tx_e, tz_e, nx_e, nz_e = _sample_rail_ext(xm_e)
        bu_e, bv_e = Vector((tx_e, -tz_e, 0.0)), Vector((nx_e, -nz_e, 0.0))
        ps_e = v7.w2b(wx_e + nx_e * 2.35, wy_e, wz_e + nz_e * 2.35, anc_x, anc_y, anc_z)
        pn_e = v7.w2b(wx_e - nx_e * 2.55, wy_e, wz_e - nz_e * 2.55, anc_x, anc_y, anc_z)
        for pm_e in (ps_e, pn_e):
            v7.add_h_profile_column(ab, pm_e, bu_e, bv_e, pm_e.z - 0.50, pm_e.z + 6.95, M["STRUCT_GREY"],
                                    w_u=0.13, w_v=0.13, tf=0.016, tw=0.014)
        v7.add_cylinder_seg(ab, ps_e + Vector((0, 0, 5.64)), pn_e + Vector((0, 0, 5.64)), 0.014, M["CAT_WIRE"], n_sides=6)
        v7.add_cylinder_seg(ab, ps_e + Vector((0, 0, 6.62)), pn_e + Vector((0, 0, 6.62)), 0.016, M["CAT_WIRE"], n_sides=6)

    # Extend East Dark Asphalt Cycleway/Footpath + Concrete Curb + North/South Verges & 3D Hedge Ribbon (770.6 .. 860.0)
    xs_east_corr = [round(770.6 + k * 4.5, 2) for k in range(21)]
    if xs_east_corr[-1] < 860.0:
        xs_east_corr[-1] = 860.0

    def _ec_z(xq, n_off):
        _, _, wz_e, _, _, _, nz_e = _sample_rail_ext(xq)
        return wz_e + nz_e * n_off

    def _ec_y(xq, zq, _t=0.0):
        _, wy_e, _, _, _, _, _ = _sample_rail_ext(xq)
        return max(terr.height_at(xq, zq) + 0.055, wy_e - 0.02)

    def _ec_ground_y(xq, zq):
        # Outer lawn/moss/hedge sits on real local FSB terrain (cap rail-height overshoot up to +0.24 m)
        yh = terr.height_at(xq, zq)
        return min(max(yh + 0.040, _ec_y(xq, zq) - 0.02), yh + 0.095)

    # North trackside grass embankment ribbon (strictly south of Maximilian-Kolbe-Strasse FSB asphalt!)
    _add_safe_z_strip(
        xs_east_corr,
        z_n_fn=lambda x: _ec_z(x, -5.8),
        z_s_fn=lambda x: _ec_z(x, -1.55),
        y_fn_s=lambda x, z, t: max(terr.height_at(x, z) + 0.05, _ec_y(x, z) - 0.06 * (1.0 - t)),
        mat_idx=M["GRASS_VERGE"], uv_sc=0.38, nz_sub=2,
    )
    # Track-to-cycleway grass separator + light-grey concrete cycleway edging curb
    _add_safe_z_strip(
        xs_east_corr,
        z_n_fn=lambda x: _ec_z(x, 1.50),
        z_s_fn=lambda x: _ec_z(x, 3.22),
        y_fn_s=lambda x, z, t: _ec_y(x, z) - 0.02,
        mat_idx=M["GRASS_VERGE"], uv_sc=0.40, nz_sub=1,
    )
    _add_safe_z_strip(
        xs_east_corr,
        z_n_fn=lambda x: _ec_z(x, 3.16),
        z_s_fn=lambda x: _ec_z(x, 3.34),
        y_fn_s=lambda x, z, t: _ec_y(x, z) + 0.028,
        mat_idx=M["LIGHT_CURB"], uv_sc=0.80, nz_sub=1,
    )
    # Dark charcoal-asphalt cycleway/footpath out to wx = 860.0
    _add_safe_z_strip(
        xs_east_corr,
        z_n_fn=lambda x: _ec_z(x, 3.32),
        z_s_fn=lambda x: _ec_z(x, 5.95),
        y_fn_s=_ec_y,
        mat_idx=M["FOOTPATH_ASP"], uv_sc=0.84, nz_sub=1, skirt_s=0.18,
    )
    # South earthy-moss & grass verge + 3D dark-green hedge horizon ribbon framing the far ENE vanishing point!
    _add_safe_z_strip(
        xs_east_corr,
        z_n_fn=lambda x: _ec_z(x, 5.92),
        z_s_fn=lambda x: _ec_z(x, 8.80),
        y_fn_s=lambda x, z, t: _ec_ground_y(x, z) + 0.010 * t,
        mat_idx=M["MOSS_VERGE"], uv_sc=0.65, nz_sub=1,
    )
    for hx0, hx1, h_seed in [(773.0, 798.0, 7731), (798.5, 826.0, 7982), (826.5, 856.0, 8263)]:
        hz0, hz1 = _ec_z(hx0, 6.75), _ec_z(hx1, 6.75)
        if not _hits_live_fsb_asphalt(hx0, hz0) and not _hits_live_fsb_asphalt(hx1, hz1):
            p0_eh = v7.w2b(hx0, _ec_ground_y(hx0, hz0) + 0.01, hz0, anc_x, anc_y, anc_z)
            p1_eh = v7.w2b(hx1, _ec_ground_y(hx1, hz1) + 0.01, hz1, anc_x, anc_y, anc_z)
            def _z_eh_fn(bx, by):
                wx_q, wz_q = anc_x + bx, anc_z - by
                return v7.w2b(wx_q, _ec_ground_y(wx_q, wz_q) + 0.01, wz_q, anc_x, anc_y, anc_z).z
            z5h.add_organic_trimmed_hedge_full(
                ab.bm, uv_lay_g, (p0_eh.x, p0_eh.y), (p1_eh.x, p1_eh.y), _z_eh_fn,
                width=0.95, height=1.45, core_mat_idx=M["HEDGE_CORE"], leaf_mat_idx=M["HEDGE_LEAF"],
                seed=h_seed, leaf_card_size=1.18,
            )

    return _export_compacted_glb(
        ab, mats, "ZOB_Plaza_Ground_v12", "zob_plaza_ground", max_mib=3.40, max_opaque=256, jpeg_q=68
    )


# ==============================================================================
# 2. WEST CENTER SEPARATING DIVIDER ISLAND V15 (COMMENT #8 - 1:1 SEGMENTED SPLITTER!)
# ==============================================================================
def build_zob_west_divider_v11(fsb, rsurf):
    """Forensic 1:1 rebuild of zob_west_bus_shelter.glb (Comment #8 - step_338_shot_1_sat_zob_parkhaus_95m.png
    & 14_bus_plaza_west_island_may2022.png):
      - Segmented buff/warm-grey block-paver waiting island w/ darker central spine strip,
      - Transverse dark paver expansion/module bands every 2.25 m across the full 47.5 m length,
      - Bright white ribbed Kasseler Sonderbord tactile boarding kerbs along north & south edges,
      - Tactile dropped-curb pedestrian crossing strips at West & East noses + manhole cover,
      - 5 slim dark-anthracite luminaire/sign poles + Litfasssaeule poster drum (wx=635.4) + dark bench & bin!
    """
    import build_zob_v7_plaza_buildings as pb
    clear_scene()
    pb.ensure_v7_textures()
    ax_w, az_w = 613.3, -30.5
    anc_y = fsb.hgt_at(ax_w, az_w)
    TEX_OLD = os.path.join(V300_DIR, "textures")

    mats = [
        # 0 M_BUFF: Warm buff/light-grey outer waiting platform pavers
        pb.make_pbr_mat("WDiv15_BuffPaver", diff_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver.jpg"),
                        nor_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
                        tint=(1.32, 1.25, 1.14), roughness=0.84, spec=0.18, normal_str=0.68),
        # 1 M_SPINE: Darker grey-taupe central paver/asphalt spine strip
        pb.make_pbr_mat("WDiv15_DarkCenterBand", diff_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver.jpg"),
                        nor_path=os.path.join(TEX_Z5, "z5_herringbone_grey_paver_nor.jpg"),
                        tint=(0.72, 0.70, 0.67), roughness=0.88, spec=0.14, normal_str=0.72),
        # 2 M_KBORD: Bright white ribbed Kasseler Sonderbord boarding kerb
        upk.make_polyhaven_pbr_mat("WDiv15_WhiteKasselerBord", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg",
                                   "granite_tile_02_rough.jpg", tint=(1.90, 1.96, 2.02), roughness=0.76, normal_strength=0.60, max_dim=384),
        # 3 M_BAND: Crisp dark charcoal transverse paver band & manhole iron (readable from 95m aerial!)
        pb.make_pbr_mat("WDiv15_TransverseBand", color=(0.17, 0.17, 0.18), roughness=0.88, spec=0.14),
        # 4 M_ANTH: Dark anthracite luminaire poles, bench & Litfass cap
        pb.make_pbr_mat("WDiv15_Anthracite", color=(0.11, 0.12, 0.14), roughness=0.42, metallic=0.52, spec=0.42),
        # 5 M_GALV: Brushed steel details & StVO sign pole collar
        pb.make_pbr_mat("WDiv15_Galv", color=(0.58, 0.61, 0.65), roughness=0.36, metallic=0.68, spec=0.48),
        # 6 M_GLOW: Warm streetlamp LED diffuser
        pb.make_pbr_mat("WDiv15_LampGlow", color=(1.0, 0.96, 0.88), roughness=0.22,
                        emission=(1.0, 0.95, 0.85), emission_str=0.70),
        # 7 M_ATLS: Litfasssaeule poster drum & StVO keep-right arrow
        pb.make_pbr_mat("WDiv15_ZobAtlas", diff_path=os.path.join(TEX_OLD, "baunatal_zob_v2_atlas.png"), roughness=0.44, spec=0.30),
        # 8 M_TACT: High-contrast white tactile crossing blister strip at West & East ends
        pb.make_pbr_mat("WDiv15_TactileWhite", color=(0.88, 0.89, 0.90), roughness=0.72, spec=0.18),
    ]
    M_BUFF, M_SPINE, M_KBORD, M_BAND, M_ANTH, M_GALV, M_GLOW, M_ATLS, M_TACT = range(9)

    ab = ArchBuilder()
    up = Vector((0.0, 0.0, 1.0))
    R = 1.58
    cw = 0.28       # Bright white ribbed boarding kerb width
    sw_half = 0.44  # Central darker spine half-width
    xa_c = 602.20
    xb_c = 647.20
    zc = -30.68

    def _w2l(wx, wy, wz):
        return Vector((wx - ax_w, -(wz - az_w), wy - anc_y))

    n_seg = 20  # ~2.25 m module bays matching satellite segmented stripes 1:1!
    for si in range(n_seg):
        x0 = xa_c + (xb_c - xa_c) * (si / float(n_seg))
        x1 = xa_c + (xb_c - xa_c) * ((si + 1) / float(n_seg))
        y0 = rsurf.road_y(x0, zc) + 0.135
        y1 = rsurf.road_y(x1, zc) + 0.135
        yb0, yb1 = y0 - 0.52, y1 - 0.52
        is_end_cross = (si in (0, n_seg - 1))
        m_outer = M_TACT if is_end_cross else M_BUFF
        m_mid = M_TACT if is_end_cross else M_SPINE

        # Central darker spine strip (-sw_half .. +sw_half)
        v7.add_quad_dir(
            ab,
            _w2l(x0, y0 + 0.003, zc - sw_half), _w2l(x1, y1 + 0.003, zc - sw_half),
            _w2l(x1, y1 + 0.003, zc + sw_half), _w2l(x0, y0 + 0.003, zc + sw_half),
            [(x0 * 0.6, 0), (x1 * 0.6, 0), (x1 * 0.6, 0.6), (x0 * 0.6, 0.6)], m_mid, up,
        )
        # North & South warm-buff paver waiting strips + bright white Kasseler Sonderbord kerbs
        for sgn in (-1.0, +1.0):
            z_sp = zc + sgn * sw_half
            z_in = zc + sgn * (R - cw)
            z_out = zc + sgn * R
            v7.add_quad_dir(
                ab,
                _w2l(x0, y0, z_sp), _w2l(x1, y1, z_sp),
                _w2l(x1, y1, z_in), _w2l(x0, y0, z_in),
                [(x0 * 0.6, 0), (x1 * 0.6, 0), (x1 * 0.6, 0.6), (x0 * 0.6, 0.6)], m_outer, up,
            )
            p_i0, p_i1 = _w2l(x0, y0 + 0.005, z_in), _w2l(x1, y1 + 0.005, z_in)
            p_o0, p_o1 = _w2l(x0, y0 - 0.012, z_out), _w2l(x1, y1 - 0.012, z_out)
            p_b0, p_b1 = _w2l(x0, yb0, z_out + sgn * 0.03), _w2l(x1, yb1, z_out + sgn * 0.03)
            v7.add_quad_dir(ab, p_i0, p_i1, p_o1, p_o0, [(x0 * 0.8, 0), (x1 * 0.8, 0), (x1 * 0.8, 0.3), (x0 * 0.8, 0.3)], M_KBORD, up)
            v7.add_quad_dir(ab, p_b0, p_b1, p_o1, p_o0, [(x0 * 0.8, 0), (x1 * 0.8, 0), (x1 * 0.8, 0.5), (x0 * 0.8, 0.5)], M_KBORD, Vector((0, -sgn, 0)))

        # Crisp 32 cm dark transverse paver module band at every segment boundary (gives exact 1:1 satellite look!)
        if 0 < si < n_seg:
            bw = 0.16
            v7.add_quad_dir(
                ab,
                _w2l(x0 - bw, y0 + 0.006, zc - (R - cw)), _w2l(x0 + bw, y0 + 0.006, zc - (R - cw)),
                _w2l(x0 + bw, y0 + 0.006, zc + (R - cw)), _w2l(x0 - bw, y0 + 0.006, zc + (R - cw)),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_BAND, up,
            )

    # Semicircular rounded West (xa_c) and East (xb_c) noses w/ bright white perimeter kerbs
    n_nose = 12
    for xc_n, a_start, a_end in [(xa_c, math.pi * 0.5, math.pi * 1.5), (xb_c, -math.pi * 0.5, math.pi * 0.5)]:
        y_n = rsurf.road_y(xc_n, zc) + 0.130
        yb_n = y_n - 0.52
        p_c = _w2l(xc_n, y_n, zc)
        for k in range(n_nose):
            a0 = a_start + (a_end - a_start) * (k / float(n_nose))
            a1 = a_start + (a_end - a_start) * ((k + 1) / float(n_nose))
            ox0, oz0 = xc_n + math.cos(a0) * R, zc - math.sin(a0) * R
            ox1, oz1 = xc_n + math.cos(a1) * R, zc - math.sin(a1) * R
            ix0, iz0 = xc_n + math.cos(a0) * (R - cw), zc - math.sin(a0) * (R - cw)
            ix1, iz1 = xc_n + math.cos(a1) * (R - cw), zc - math.sin(a1) * (R - cw)
            po0, po1 = _w2l(ox0, y_n - 0.012, oz0), _w2l(ox1, y_n - 0.012, oz1)
            pi0, pi1 = _w2l(ix0, y_n + 0.004, iz0), _w2l(ix1, y_n + 0.004, iz1)
            pb0, pb1 = _w2l(ox0, yb_n, oz0), _w2l(ox1, yb_n, oz1)
            if (pi0 - p_c).cross(pi1 - p_c).dot(up) >= 0:
                ab.add_poly([p_c, pi0, pi1], [(0, 0), (0.5, 0), (0.5, 0.5)], M_BUFF)
            else:
                ab.add_poly([p_c, pi1, pi0], [(0, 0), (0.5, 0.5), (0.5, 0)], M_BUFF)
            out_n = Vector((math.cos(0.5 * (a0 + a1)), math.sin(0.5 * (a0 + a1)), 0.0))
            v7.add_quad_dir(ab, pi0, pi1, po1, po0, [(0, 0), (0.6, 0), (0.6, 0.25), (0, 0.25)], M_KBORD, up)
            v7.add_quad_dir(ab, pb0, pb1, po1, po0, [(0, 0), (0.6, 0), (0.6, 0.5), (0, 0.5)], M_KBORD, out_n)

    # Dark circular manhole inspection cover near West end (wx = 605.8, 1:1 satellite!)
    pm_h = _w2l(605.8, rsurf.road_y(605.8, zc) + 0.142, zc + 0.15)
    pb.add_cyl_uv(ab, pm_h - Vector((0, 0, 0.02)), pm_h + Vector((0, 0, 0.01)), 0.44, 0.44, 14, M_BAND)

    # 5 dark slim luminaire/sign poles along the spine (wx = 602.5, 613.8, 625.6, 644.6 + 647.1 keep-right bollard!)
    for xl in (602.5, 613.8, 625.6, 644.6):
        pl = _w2l(xl, rsurf.road_y(xl, zc) + 0.135, zc)
        pb.add_cyl_uv(ab, pl - Vector((0, 0, 0.02)), pl + Vector((0, 0, 0.06)), 0.28, 0.24, 10, M_ANTH)
        pb.add_cyl_uv(ab, pl - Vector((0, 0, 0.40)), pl + Vector((0, 0, 6.85)), 0.125, 0.075, 10, M_ANTH)
        for dy_arm in (-0.88, +0.88):
            pa0 = pl + Vector((0, 0, 6.72))
            pa1 = pl + Vector((0, dy_arm, 6.94))
            pb.add_cyl_uv(ab, pa0, pa1, 0.042, 0.034, 6, M_ANTH)
            ab.add_box((pa1.x - 0.22, pa1.y - 0.34, pa1.z - 0.05), (pa1.x + 0.22, pa1.y + 0.34, pa1.z + 0.09), M_ANTH)
            ab.add_box((pa1.x - 0.14, pa1.y - 0.24, pa1.z - 0.06), (pa1.x + 0.14, pa1.y + 0.24, pa1.z - 0.04), M_GLOW)
    # Slim StVO sign post at East nose (wx = 647.1)
    ps_e = _w2l(647.1, rsurf.road_y(647.1, zc) + 0.135, zc)
    pb.add_cyl_uv(ab, ps_e - Vector((0, 0, 0.72)), ps_e + Vector((0, 0, 2.55)), 0.045, 0.042, 8, M_GALV)
    ab.add_box((ps_e.x - 0.03, ps_e.y - 0.26, ps_e.z + 1.95), (ps_e.x + 0.03, ps_e.y + 0.26, ps_e.z + 2.47), M_ANTH)

    # Classic Baunatal Litfasssaeule at exact satellite spot wx = 635.4 + dark waiting bench & bin at wx = 639.2!
    pl_lit = _w2l(635.4, rsurf.road_y(635.4, zc) + 0.135, zc)
    n_lit, r_lit = 14, 0.58
    uv_lit = v7.UV_ATLAS["LITFASS"]
    for k in range(n_lit):
        a0 = 2.0 * math.pi * k / n_lit
        a1 = 2.0 * math.pi * (k + 1) / n_lit
        u0_l = uv_lit[0] + (uv_lit[2] - uv_lit[0]) * (k / float(n_lit))
        u1_l = uv_lit[0] + (uv_lit[2] - uv_lit[0]) * ((k + 1) / float(n_lit))
        mn = Vector((math.cos(0.5 * (a0 + a1)), math.sin(0.5 * (a0 + a1)), 0.0))
        v7.add_quad_dir(ab,
                        Vector((pl_lit.x + math.cos(a0) * (r_lit + 0.05), pl_lit.y + math.sin(a0) * (r_lit + 0.05), pl_lit.z - 0.10)),
                        Vector((pl_lit.x + math.cos(a1) * (r_lit + 0.05), pl_lit.y + math.sin(a1) * (r_lit + 0.05), pl_lit.z - 0.10)),
                        Vector((pl_lit.x + math.cos(a1) * (r_lit + 0.05), pl_lit.y + math.sin(a1) * (r_lit + 0.05), pl_lit.z + 0.42)),
                        Vector((pl_lit.x + math.cos(a0) * (r_lit + 0.05), pl_lit.y + math.sin(a0) * (r_lit + 0.05), pl_lit.z + 0.42)),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M_BAND, mn)
        v7.add_quad_dir(ab,
                        Vector((pl_lit.x + math.cos(a0) * r_lit, pl_lit.y + math.sin(a0) * r_lit, pl_lit.z + 0.42)),
                        Vector((pl_lit.x + math.cos(a1) * r_lit, pl_lit.y + math.sin(a1) * r_lit, pl_lit.z + 0.42)),
                        Vector((pl_lit.x + math.cos(a1) * r_lit, pl_lit.y + math.sin(a1) * r_lit, pl_lit.z + 2.85)),
                        Vector((pl_lit.x + math.cos(a0) * r_lit, pl_lit.y + math.sin(a0) * r_lit, pl_lit.z + 2.85)),
                        [(u0_l, uv_lit[1]), (u1_l, uv_lit[1]), (u1_l, uv_lit[3]), (u0_l, uv_lit[3])], M_ATLS, mn)
        v7.add_quad_dir(ab,
                        Vector((pl_lit.x + math.cos(a0) * (r_lit + 0.08), pl_lit.y + math.sin(a0) * (r_lit + 0.08), pl_lit.z + 2.85)),
                        Vector((pl_lit.x + math.cos(a1) * (r_lit + 0.08), pl_lit.y + math.sin(a1) * (r_lit + 0.08), pl_lit.z + 2.85)),
                        Vector((pl_lit.x + math.cos(a1) * 0.05, pl_lit.y + math.sin(a1) * 0.05, pl_lit.z + 3.20)),
                        Vector((pl_lit.x + math.cos(a0) * 0.05, pl_lit.y + math.sin(a0) * 0.05, pl_lit.z + 3.20)),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M_ANTH, (mn + up * 0.6).normalized())

    # Dark anthracite waiting bench + cylindrical waste bin at wx = 639.2 (visible in both photo 14 & step_338 sat!)
    pb_bn = _w2l(639.2, rsurf.road_y(639.2, zc) + 0.135, zc - 0.18)
    ab.add_box((pb_bn.x - 1.05, pb_bn.y - 0.26, pb_bn.z + 0.40), (pb_bn.x + 1.05, pb_bn.y + 0.26, pb_bn.z + 0.47), M_ANTH)
    ab.add_box((pb_bn.x - 1.05, pb_bn.y + 0.20, pb_bn.z + 0.47), (pb_bn.x + 1.05, pb_bn.y + 0.27, pb_bn.z + 0.86), M_ANTH)
    for dx_lg in (-0.85, 0.85):
        ab.add_box((pb_bn.x + dx_lg - 0.04, pb_bn.y - 0.22, pb_bn.z - 0.02), (pb_bn.x + dx_lg + 0.04, pb_bn.y + 0.22, pb_bn.z + 0.42), M_ANTH)
    pb.add_cyl_uv(ab, pb_bn + Vector((1.45, 0.08, -0.02)), pb_bn + Vector((1.45, 0.08, 0.78)), 0.19, 0.19, 10, M_ANTH)

    return _export_compacted_glb(ab, mats, "ZOB_West_Divider_Island_v15", "zob_west_bus_shelter", max_mib=3.35, max_opaque=512, jpeg_q=82)


# ==============================================================================
# 2B. KIOSK AM ZOB V15 (COMMENT #21 - 1:1 FACETED WHITE-ROOF PAVILION + TURRET + LOTTO!)
# ==============================================================================
def build_zob_kiosk_am_zob_v15(fsb, rsurf):
    """Forensic 1:1 rebuild of zob_kiosk_am_zob.glb (Comment #21 - step_338_shot_1_sat_zob_parkhaus_95m.png
    & 15_bus_plaza_kiosk_wide.png):
      - Anchor (579.3, -19.8), yaw=0.0, strictly within mask [574.0..585.0, -27.0..-12.5].
      - Compact 5.6 m wide footprint (bx = -2.85 .. +2.75) revealing the wide curved light-grey paved terrace!
      - Pointed 45-degree chamfered/faceted north glazed sales pavilion converging to north apex (-0.05, +5.25)
        w/ white corner pillar, red/white 'Kiosk am ZOB' fascia signs, dark anthracite canopy rim,
        BRIGHT WEATHERED WHITE/LIGHT-GREY flat roof membrane, compact dark-slate octagonal pyramidal turret,
        rotating bright-yellow 3D 'LOTTO' cube at north tip, and terracotta-salmon rear south wing!
    """
    import build_zob_v7_plaza_buildings as pb
    clear_scene()
    pb.ensure_v7_textures()
    ax_w, az_w = 579.3, -19.8
    anc_y = fsb.hgt_at(ax_w, az_w)
    y_apron = max(rsurf.hgt_y(ax_w, az_w) + 0.050, rsurf.road_y(ax_w, az_w) + 0.100) - anc_y

    mats = [
        # 0 M_ROOF_WHT: Bright weathered off-white/light-grey flat pavilion roof membrane (1:1 satellite #21!)
        upk.make_polyhaven_pbr_mat("Kiosk15_LightRoofPH", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg",
                                   tint=(1.08, 1.09, 1.10), roughness=0.84, normal_strength=0.45, max_dim=384),
        # 1 M_TERRA: Warm terracotta-salmon rear masonry wing (1:1 photo 15!)
        upk.make_polyhaven_pbr_mat("Kiosk15_TerraPlasterPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg",
                                   tint=(0.86, 0.42, 0.28), roughness=0.85, normal_strength=0.55, max_dim=384),
        # 2 M_TURRET: Dark slate-zinc octagonal pyramidal turret & fascia trim
        pb.make_pbr_mat("Kiosk15_DarkSlate", color=(0.16, 0.17, 0.20), roughness=0.46, metallic=0.36, spec=0.40),
        # 3 M_WHT: Crisp white corner pillar, window trim & beer logo shields
        pb.make_pbr_mat("Kiosk15_WhiteTrim", color=(0.92, 0.93, 0.94), roughness=0.52, spec=0.26),
        # 4 M_ALU: Brushed aluminum coping & mullions
        pb.make_pbr_mat("Kiosk15_AluCoping", color=(0.66, 0.69, 0.72), roughness=0.34, metallic=0.62, spec=0.48),
        # 5 M_RED_SGN: Deep red 'Kiosk am ZOB' fascia signboards
        pb.make_pbr_mat("Kiosk15_RedSign", color=(0.68, 0.11, 0.12), roughness=0.38, spec=0.36),
        # 6 M_LOTTO: Bright yellow 3D rotating LOTTO cube & newspaper rack accents
        pb.make_pbr_mat("Kiosk15_LottoYellow", color=(0.95, 0.80, 0.08), roughness=0.34, spec=0.42),
        # 7 M_GLASS: Dark shopfront glazing
        pb.make_pbr_mat("Kiosk15_ShopGlass", color=(0.10, 0.14, 0.18), roughness=0.14, metallic=0.18, spec=0.68),
        # 8 M_PLINTH: Weathered grey concrete plinth & rear flat gravel
        upk.make_polyhaven_pbr_mat("Kiosk15_GreyPlinthPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg",
                                   tint=(0.95, 0.97, 0.99), roughness=0.88, normal_strength=0.55, max_dim=384),
    ]
    M_ROOF_WHT, M_TERRA, M_TURRET, M_WHT, M_ALU, M_RED_SGN, M_LOTTO, M_GLASS, M_PLINTH = range(9)

    ab = ArchBuilder()
    up = Vector((0.0, 0.0, 1.0))
    z0 = y_apron
    z_sk = z0 - 0.75
    z_eave = z0 + 3.12
    z_cop = z0 + 3.36

    # 1+2) Unified Continuous Pointed 7-Vertex White/Light-Grey Pavilion Roof + Stepped Rear South Wing (#21 1:1!)
    #      Eliminates the dark internal cross-seam so from 95m aerial the entire Kiosk reads as ONE crisp
    #      elongated white/light-grey pavilion w/ pointed 45-deg north nose, compact dark octagonal turret & yellow LOTTO!
    roof_poly_xy = [
        (-2.75, -5.35),
        ( 2.35, -5.35),
        ( 2.35,  0.35),
        ( 2.85,  0.35),
        ( 2.85,  2.60),
        (-0.05,  5.45),
        (-2.85,  2.60),
    ]
    # Rear terracotta masonry body (-2.60 .. +2.20, -5.20 .. +0.60) + front glazed pavilion body
    ab.add_box((-2.60, -5.20, z_sk), (2.20, 0.65, z_eave), M_TERRA, uv_scale=2.4, skip_faces=("bottom",))
    wall_poly_xy = [
        (-2.50, 0.55),
        ( 2.45, 0.55),
        ( 2.45, 2.40),
        (-0.05, 4.82),
        (-2.50, 2.40),
    ]
    n_wp = len(wall_poly_xy)
    for i_w in range(n_wp):
        x_a, y_a = wall_poly_xy[i_w]
        x_b, y_b = wall_poly_xy[(i_w + 1) % n_wp]
        fn_w = Vector((y_b - y_a, -(x_b - x_a), 0.0)).normalized()
        v7.add_quad_dir(ab, Vector((x_a, y_a, z_sk)), Vector((x_b, y_b, z_sk)),
                        Vector((x_b, y_b, z0 + 0.78)), Vector((x_a, y_a, z0 + 0.78)),
                        [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M_WHT, fn_w)
        v7.add_quad_dir(ab, Vector((x_a, y_a, z0 + 0.78)), Vector((x_b, y_b, z0 + 0.78)),
                        Vector((x_b, y_b, z_eave)), Vector((x_a, y_a, z_eave)),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS, fn_w)
        pb.add_cyl_uv(ab, Vector((x_a, y_a, z0)), Vector((x_a, y_a, z_eave)), 0.11, 0.11, 6, M_WHT)
        if i_w in (1, 2, 3):
            xm_w, ym_w = 0.5 * (x_a + x_b), 0.5 * (y_a + y_b)
            p_ad = Vector((xm_w, ym_w, z0 + 0.42)) + fn_w * 0.03
            u_w = Vector((x_b - x_a, y_b - y_a, 0.0)).normalized()
            v7.add_quad_dir(ab, p_ad - u_w * 0.45 - Vector((0, 0, 0.24)), p_ad + u_w * 0.45 - Vector((0, 0, 0.24)),
                            p_ad + u_w * 0.45 + Vector((0, 0, 0.24)), p_ad - u_w * 0.45 + Vector((0, 0, 0.24)),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_LOTTO, fn_w)

    # Continuous bright weathered white/light-grey top roof fan + brushed aluminum perimeter coping rim!
    c_rf = Vector((-0.10, 0.20, z_cop + 0.02))
    c_sf = Vector((-0.10, 0.20, z_eave))
    n_rp = len(roof_poly_xy)
    for i_r in range(n_rp):
        xa, ya = roof_poly_xy[i_r]
        xb, yb = roof_poly_xy[(i_r + 1) % n_rp]
        fn_r = Vector((yb - ya, -(xb - xa), 0.0)).normalized()
        pa_t = Vector((xa * 0.94, ya * 0.97, z_cop + 0.02))
        pb_t = Vector((xb * 0.94, yb * 0.97, z_cop + 0.02))
        ab.add_poly([c_rf, pa_t, pb_t], [(0, 0), ((xa + 3) * 0.3, (ya + 5) * 0.3), ((xb + 3) * 0.3, (yb + 5) * 0.3)], M_ROOF_WHT)
        pa_o, pb_o = Vector((xa, ya, z_cop + 0.05)), Vector((xb, yb, z_cop + 0.05))
        v7.add_quad_dir(ab, pa_t, pb_t, pb_o, pa_o, [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], M_ALU, up)
        pa_b, pb_b = Vector((xa, ya, z_eave)), Vector((xb, yb, z_eave))
        ab.add_poly([c_sf, pb_b, pa_b], [(0, 0), (1, 0), (1, 1)], M_WHT)
        v7.add_quad_dir(ab, pa_b, pb_b, pb_o, pa_o, [(0, 0), (1, 0), (1, 0.3), (0, 0.3)], M_TURRET, fn_r)
        if i_r in (3, 4, 5):
            u_r = Vector((xb - xa, yb - ya, 0.0)).normalized()
            L_r = math.hypot(xb - xa, yb - ya)
            ps0 = pa_b + u_r * (0.14 * L_r) + fn_r * 0.025 + Vector((0, 0, 0.04))
            ps1 = pa_b + u_r * (0.86 * L_r) + fn_r * 0.025 + Vector((0, 0, 0.04))
            v7.add_quad_dir(ab, ps0, ps1, ps1 + Vector((0, 0, 0.23)), ps0 + Vector((0, 0, 0.23)),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_RED_SGN, fn_r)
            pm_s = (ps0 + ps1) * 0.5 + fn_r * 0.015
            v7.add_quad_dir(ab, pm_s - u_r * 0.24, pm_s + u_r * 0.24,
                            pm_s + u_r * 0.24 + Vector((0, 0, 0.34)), pm_s - u_r * 0.24 + Vector((0, 0, 0.34)),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_WHT, fn_r)

    # 3) Compact Dark-Slate Octagonal Pyramidal Turret w/ finial ball at (-0.05, +2.05) (1:1 satellite #21 & photo 15!)
    tx_c, ty_c, r_tur = -0.05, 2.05, 1.08
    p_apex = Vector((tx_c, ty_c, z_cop + 1.38))
    for kt in range(8):
        a0 = kt * (2.0 * math.pi / 8.0) + math.pi / 8.0
        a1 = (kt + 1) * (2.0 * math.pi / 8.0) + math.pi / 8.0
        q0 = Vector((tx_c + math.cos(a0) * r_tur, ty_c + math.sin(a0) * r_tur, z_cop + 0.02))
        q1 = Vector((tx_c + math.cos(a1) * r_tur, ty_c + math.sin(a1) * r_tur, z_cop + 0.02))
        ab.add_poly([q0, q1, p_apex], [(0, 0), (1, 0), (0.5, 1)], M_TURRET)
    pb.add_cyl_uv(ab, p_apex - Vector((0, 0, 0.05)), p_apex + Vector((0, 0, 0.22)), 0.07, 0.02, 8, M_ALU)

    # 4) Iconic Bright-Yellow Tilted/Diamond 3D 'LOTTO' Sign at North Tip (-0.08, +5.15) (1:1 satellite #21 & photo 15!)
    p_lt = Vector((-0.08, 5.05, z_cop + 0.58))
    pb.add_cyl_uv(ab, Vector((p_lt.x, p_lt.y, z_cop)), p_lt, 0.04, 0.04, 6, M_ALU)
    ab.add_oriented_box(p_lt + Vector((0, 0, 0.24)), Vector((0.58, 0.58, 0.58)),
                        (math.radians(22.0), math.radians(18.0), math.radians(40.0)), M_LOTTO)

    return _export_compacted_glb(ab, mats, "ZOB_Kiosk_Am_ZOB_v15", "zob_kiosk_am_zob", max_mib=3.35, max_opaque=384, jpeg_q=80)


# ==============================================================================
# 3. SOUTH & NORTH TRAM PLATFORMS V12 (3-SEGMENT KASSELER BORD, 1M JOINTS, 0 GAPS)
# ==============================================================================
def _crossing_taper_factor(xq):
    """Smoothly tapers platform trackside curb height down across the 3.0 m STRAIL crossing
    (x = 695.5 .. 698.5) so pedestrians cross flush onto STRAIL without a 26 cm curb cliff!"""
    if xq <= 694.1 or xq >= 699.9:
        return 1.0
    if 695.55 <= xq <= 698.45:
        return 0.14
    if xq < 695.55:
        t = (xq - 694.1) / (695.55 - 694.1)
    else:
        t = (699.9 - xq) / (699.9 - 698.45)
    s = t * t * (3.0 - 2.0 * t)
    return 1.0 * (1.0 - s) + 0.14 * s


def add_irregular_wild_grass_tuft(ab, center_pt, u_dir, v_dir, seed_i, mat_idx):
    """Adds subtle organic irregular low wild-grass blades (3.5..8.5 cm high, ZERO rectangular blocks!)
    nestled naturally in the recesses between the proud red-brick piers (Image 1)."""
    for bi in range(6):
        ang = (seed_i * 1.91 + bi * 1.047) % (2.0 * math.pi)
        rad = 0.015 + 0.038 * ((seed_i * 3 + bi * 7) % 5) / 4.0
        bh = 0.038 + 0.046 * ((seed_i * 5 + bi * 3) % 4) / 3.0
        lean = 0.025 + 0.028 * ((bi + seed_i) % 3) / 2.0
        dir_b = (u_dir * math.cos(ang) + v_dir * math.sin(ang)).normalized()
        side_b = Vector((-dir_b.y, dir_b.x, 0.0))
        p_root = center_pt + dir_b * rad
        p0 = p_root - side_b * 0.011 - Vector((0, 0, 0.012))
        p1 = p_root + side_b * 0.011 - Vector((0, 0, 0.012))
        p2 = p_root + dir_b * lean + Vector((0, 0, bh))
        ab.add_poly([p0, p1, p2], [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], mat_idx)
        ab.add_poly([p1, p0, p2], [(1.0, 0.0), (0.0, 0.0), (0.5, 1.0)], mat_idx)


def add_fahrradstaender_and_bicycles_v14(ab, spline, anc_x, anc_y, anc_z, M, deck_dh_fn):
    """Builds 6 galvanized tubular U-hoop bicycle racks (Fahrradstaender) + 2 parked simplified 3D
    bicycles at the east end of the South Platform (wx ~ 699.5 .. 703.2, right of the Umlaufsperre
    barriers in 09_south_platform_wikimedia_fullres.png, Image 6!)."""
    up = Vector((0.0, 0.0, 1.0))
    hoop_xs = [699.65, 700.30, 700.95, 701.60, 702.25, 702.90]
    for hi, xh in enumerate(hoop_xs):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xh)
        dh = deck_dh_fn(xh)
        u_t = Vector((tx, -tz, 0.0)).normalized()
        v_t = Vector((nx, -nz, 0.0)).normalized()
        # Standard 18-deg angled German transit bike hoop centered at n = +2.82 m
        h_dir = (v_t * 0.95 + u_t * 0.31).normalized()
        p_c = v7.w2b(wx + nx * 2.82, wy + dh, wz + nz * 2.82, anc_x, anc_y, anc_z)
        hw = 0.36
        ht = 0.76
        rc_a = 0.14
        for sgn_h in (-1.0, 1.0):
            p_leg = p_c + h_dir * (sgn_h * hw)
            v7.add_cylinder_seg(ab, p_leg - Vector((0, 0, 0.75)), p_leg + Vector((0, 0, 0.018)), 0.036, M["BASE_COLLAR"], n_sides=8)
            v7.add_cylinder_seg(ab, p_leg + Vector((0, 0, 0.015)), p_leg + Vector((0, 0, 0.34)), 0.023, M["GALV"], n_sides=8)
            v7.add_cylinder_seg(ab, p_leg + Vector((0, 0, 0.34)), p_leg + Vector((0, 0, ht - rc_a)), 0.023, M["GALV"], n_sides=8)
            v7.add_cylinder_seg(ab, p_leg + Vector((0, 0, 0.32)), p_leg + Vector((0, 0, 0.36)), 0.026, M["GALV"], n_sides=8)
        # Top horizontal bar + rounded quarter-circle shoulders
        q_l0 = p_c - h_dir * hw + Vector((0, 0, ht - rc_a))
        q_l1 = p_c - h_dir * (hw - rc_a) + Vector((0, 0, ht))
        q_r1 = p_c + h_dir * (hw - rc_a) + Vector((0, 0, ht))
        q_r0 = p_c + h_dir * hw + Vector((0, 0, ht - rc_a))
        q_lm = p_c - h_dir * (hw - rc_a * 0.29) + Vector((0, 0, ht - rc_a * 0.29))
        q_rm = p_c + h_dir * (hw - rc_a * 0.29) + Vector((0, 0, ht - rc_a * 0.29))
        for pa, pb_q in [(q_l0, q_lm), (q_lm, q_l1), (q_l1, q_r1), (q_r1, q_rm), (q_rm, q_r0)]:
            v7.add_cylinder_seg(ab, pa, pb_q, 0.023, M["GALV"], n_sides=8)
        v7.add_cylinder_seg(ab, p_c - h_dir * hw + Vector((0, 0, 0.34)), p_c + h_dir * hw + Vector((0, 0, 0.34)), 0.016, M["GALV"], n_sides=6)

    # 2 parked simplified 3D bicycles leaned beside hoops #2 and #4 (visible right of Umlaufsperre in compare_04!)
    for bi_idx, (xb_k, nb_k, yaw_off, frame_mat) in enumerate([
        (700.52, 2.88, 0.26, M["BIKE_FRAME_DARK"]),
        (701.84, 2.94, 0.34, M["STRUCT_GREY"]),
    ]):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xb_k)
        dh = deck_dh_fn(xb_k)
        u_t = Vector((tx, -tz, 0.0)).normalized()
        v_t = Vector((nx, -nz, 0.0)).normalized()
        b_dir = (v_t * math.cos(yaw_off) + u_t * math.sin(yaw_off)).normalized()
        b_lat = up.cross(b_dir).normalized()
        lean_v = (up * 0.985 + b_lat * 0.17).normalized()
        p_gnd = v7.w2b(wx + nx * nb_k, wy + dh, wz + nz * nb_k, anc_x, anc_y, anc_z)

        rw = 0.325
        p_rw = p_gnd - b_dir * 0.53 + lean_v * rw
        p_fw = p_gnd + b_dir * 0.53 + lean_v * rw
        for pw_c in (p_rw, p_fw):
            n_w = 12
            for wi in range(n_w):
                a0 = 2.0 * math.pi * wi / float(n_w)
                a1 = 2.0 * math.pi * (wi + 1) / float(n_w)
                t0 = pw_c + b_dir * (math.cos(a0) * rw) + lean_v * (math.sin(a0) * rw)
                t1 = pw_c + b_dir * (math.cos(a1) * rw) + lean_v * (math.sin(a1) * rw)
                v7.add_cylinder_seg(ab, t0, t1, 0.018, M["BIKE_TIRE"], n_sides=6)
                if wi % 3 == 0:
                    v7.add_cylinder_seg(ab, pw_c, t0, 0.006, M["DFI_SILVER"], n_sides=4)
        p_bb = p_gnd - b_dir * 0.08 + lean_v * 0.29
        v7.add_cylinder_seg(ab, p_bb - Vector((0, 0, 1.05)), p_bb + Vector((0, 0, 0.02)), 0.015, M["STRUCT_GREY"], n_sides=6)
        p_st = p_gnd - b_dir * 0.22 + lean_v * 0.78
        p_ht = p_gnd + b_dir * 0.36 + lean_v * 0.76
        p_hb = p_gnd + b_dir * 0.33 + lean_v * 0.96
        for fa, fb in [(p_rw, p_bb), (p_rw, p_st), (p_bb, p_st), (p_bb, p_ht), (p_st, p_ht), (p_fw, p_ht), (p_ht, p_hb)]:
            v7.add_cylinder_seg(ab, fa, fb, 0.016, frame_mat, n_sides=6)
        # Handlebars, black saddle & rear carrier rack
        v7.add_cylinder_seg(ab, p_hb - b_lat * 0.26, p_hb + b_lat * 0.26, 0.014, M["DFI_SILVER"], n_sides=6)
        v7.add_box_frame(ab, p_st + lean_v * 0.06, b_dir, b_lat, 0.12, 0.065, p_st.z + 0.03, p_st.z + 0.08, M["BIKE_TIRE"])
        v7.add_box_frame(ab, p_rw + lean_v * 0.36 - b_dir * 0.04, b_dir, b_lat, 0.19, 0.07, p_rw.z + 0.34, p_rw.z + 0.365, M["DFI_SILVER"])


def build_zob_south_platform_v12(spline, terr):
    clear_scene()
    ab = ArchBuilder()
    mats, M = tg9.make_zob_v9_materials("ZobSouthPlatV12")
    _upgrade_platform_mats_v12(mats, M, "ZobSouthPlatV12")
    anc_x, anc_z = 667.5, -10.0
    anc_y = terr.height_at(anc_x, anc_z)
    up = Vector((0.0, 0.0, 1.0))

    x_p0, x_p1 = 635.0, 704.2
    n_front = +1.35
    n_tact = +1.75

    n_steps = int(round((x_p1 - x_p0) / 1.0))
    grid_1m = [x_p0 + (x_p1 - x_p0) * (k / float(n_steps)) for k in range(n_steps + 1)]
    xs = sorted(set(round(v, 3) for v in (grid_1m + [638.5, 694.1, v7.CROSS_X0, v7.CROSS_X1, 699.9, 701.6, 703.0])))

    def _south_dh(xq):
        if xq < 638.5:
            base = 0.26 * max(0.0, (xq - x_p0) / 3.5)
        elif xq > 701.6:
            t_e = max(0.0, (x_p1 - xq) / (x_p1 - 701.6))
            base = 0.09 + 0.17 * (t_e * t_e * (3.0 - 2.0 * t_e))
        else:
            base = 0.26
        return base * _crossing_taper_factor(xq)

    def _south_ks_in(xq):
        # 28 cm wide Kasseler Sonderbord (3.74 .. 4.02 m), curving gently inward at the east bike-rack nose (701.6..704.2)
        if xq <= 701.6:
            return 3.740
        t_n = min(1.0, (xq - 701.6) / (x_p1 - 701.6))
        return 3.740 * (1.0 - t_n) + 2.850 * t_n

    prev = None
    s_acc = 0.0
    next_joint_s = 1.0
    for i, xq in enumerate(xs):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xq)
        dh = _south_dh(xq)
        yt_front = wy + dh
        # South bus-docking Kasseler Sonderbord: 16.5 cm rise (yt_back = wy + 0.255, y_asph_toe = wy + 0.090!)
        if xq < 638.5:
            rf = max(0.0, (xq - x_p0) / 3.5)
            yt_back = wy + 0.255 * rf
            y_asph_toe = wy + 0.090 * max(0.0, (xq - 636.0) / 2.5)
        elif xq > 701.6:
            t_e = max(0.0, (x_p1 - xq) / (x_p1 - 701.6))
            se = t_e * t_e * (3.0 - 2.0 * t_e)
            y_asph_toe = wy + 0.045 + 0.045 * se
            yt_back = y_asph_toe + 0.035 + 0.130 * se
        else:
            yt_back = wy + 0.255
            y_asph_toe = wy + 0.090

        h_ks = max(0.030, yt_back - y_asph_toe)
        sc_ks = h_ks / 0.165
        n_ki = _south_ks_in(xq)
        yb_skirt = wy - 0.68

        cur = (
            v7.w2b(wx + nx * (n_front - 0.085), yb_skirt,            wz + nz * (n_front - 0.085), anc_x, anc_y, anc_z), # 0: track skirt bot
            v7.w2b(wx + nx * (n_front - 0.085), wy - 0.145,          wz + nz * (n_front - 0.085), anc_x, anc_y, anc_z), # 1: track Kasseler toe
            v7.w2b(wx + nx * (n_front - 0.042), yt_front - 0.11 * (dh / 0.26 + 0.15), wz + nz * (n_front - 0.042), anc_x, anc_y, anc_z), # 2: track waist
            v7.w2b(wx + nx * (n_front - 0.016), yt_front - 0.022,    wz + nz * (n_front - 0.016), anc_x, anc_y, anc_z), # 3: track nose
            v7.w2b(wx + nx * n_front,           yt_front,            wz + nz * n_front,           anc_x, anc_y, anc_z), # 4: track top lip
            v7.w2b(wx + nx * n_tact,            yt_front,            wz + nz * n_tact,            anc_x, anc_y, anc_z), # 5: track inner edge
            # Image 3 Fix: 6-Segment Smooth Concave Kasseler Sonderbord (28 cm wide, 16.5 cm rise, 2.5 cm gutter toe!)
            v7.w2b(wx + nx * n_ki,              yt_back,                      wz + nz * n_ki,              anc_x, anc_y, anc_z), # 6: inner top edge (v=1.00)
            v7.w2b(wx + nx * (n_ki + 0.100),    yt_back,                      wz + nz * (n_ki + 0.100),    anc_x, anc_y, anc_z), # 7: 10cm flat ribbed top lip (v=0.76)
            v7.w2b(wx + nx * (n_ki + 0.132),    yt_back - 0.016 * sc_ks,      wz + nz * (n_ki + 0.132),    anc_x, anc_y, anc_z), # 8: upper rounded nose (v=0.64)
            v7.w2b(wx + nx * (n_ki + 0.160),    yt_back - 0.064 * sc_ks,      wz + nz * (n_ki + 0.160),    anc_x, anc_y, anc_z), # 9: steep upper concave wall (v=0.46)
            v7.w2b(wx + nx * (n_ki + 0.208),    yt_back - 0.108 * sc_ks,      wz + nz * (n_ki + 0.208),    anc_x, anc_y, anc_z), # 10: mid concave tire-guide curve (v=0.29)
            v7.w2b(wx + nx * (n_ki + 0.276),    yt_back - 0.140 * sc_ks,      wz + nz * (n_ki + 0.276),    anc_x, anc_y, anc_z), # 11: lower flared concave apron (v=0.13)
            v7.w2b(wx + nx * (n_ki + 0.280),    y_asph_toe,                   wz + nz * (n_ki + 0.280),    anc_x, anc_y, anc_z), # 12: vertical 2.5cm gutter toe (v=0.00)
            v7.w2b(wx + nx * (n_ki + 0.285),    yb_skirt,                     wz + nz * (n_ki + 0.285),    anc_x, anc_y, anc_z), # 13: deep skirt
            n_ki - n_tact,
        )
        if prev is not None:
            ds = abs(xq - xs[i - 1])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            u0_k, u1_k = s0 / 6.0, s1 / 6.0
            fn_n = Vector((-nx, nz, 0.0)).normalized()  # North toward Gleis 1
            fn_s = -fn_n                                # South toward bus/cycle lane

            # Track-side skirt + Kasseler Sonderbord
            v7.add_quad_dir(ab, prev[0], cur[0], cur[1], prev[1], [(0, 0), (ds, 0), (ds, 1), (0, 1)], M["CONC_DARK"], fn_n)
            v7.add_quad_dir(ab, prev[1], cur[1], cur[2], prev[2],
                            [(u0_k, 0.02), (u1_k, 0.02), (u1_k, 0.30), (u0_k, 0.30)],
                            M["KASSELER_BORD"], (fn_n + up * 0.35).normalized())
            v7.add_quad_dir(ab, prev[2], cur[2], cur[3], prev[3],
                            [(u0_k, 0.30), (u1_k, 0.30), (u1_k, 0.64), (u0_k, 0.64)],
                            M["KASSELER_BORD"], (fn_n + up * 0.15).normalized())
            v7.add_quad_dir(ab, prev[3], cur[3], cur[4], prev[4],
                            [(u0_k, 0.64), (u1_k, 0.64), (u1_k, 0.76), (u0_k, 0.76)],
                            M["KASSELER_BORD"], (fn_n + up * 0.70).normalized())
            v7.add_quad_dir(ab, prev[4], cur[4], cur[5], prev[5],
                            [(u0_k, 0.76), (u1_k, 0.76), (u1_k, 1.00), (u0_k, 1.00)],
                            M["KASSELER_BORD"], up)

            # Flat 50x50 cm medium-grey concrete platform paving slabs
            v7.add_quad_dir(
                ab, prev[5], cur[5], cur[6], prev[6],
                [(s0 * 0.66, 0.0), (s1 * 0.66, 0.0), (s1 * 0.66, cur[14] * 0.66), (s0 * 0.66, prev[14] * 0.66)],
                M["PLAT_SLAB"], up,
            )

            # Right (South) 6-segment smooth concave Kasseler Sonderbord (Image 3!)
            ks_segs = [
                (6,  7,  1.00, 0.76, up),
                (7,  8,  0.76, 0.64, (fn_s + up * 0.78).normalized()),
                (8,  9,  0.64, 0.46, (fn_s + up * 0.32).normalized()),
                (9,  10, 0.46, 0.29, (fn_s + up * 0.56).normalized()),
                (10, 11, 0.29, 0.13, (fn_s + up * 0.88).normalized()),
                (11, 12, 0.13, 0.00, fn_s),
            ]
            for ia, ib, va, vb, nrm_seg in ks_segs:
                v7.add_quad_dir(
                    ab, prev[ia], cur[ia], cur[ib], prev[ib],
                    [(u0_k, va), (u1_k, va), (u1_k, vb), (u0_k, vb)],
                    M["KASSELER_BORD"], nrm_seg,
                )
            v7.add_quad_dir(ab, prev[13], cur[13], cur[12], prev[12],
                            [(0, 0), (ds, 0), (ds, 1), (0, 1)], M["CONC_DARK"], fn_s)

            if s_acc >= next_joint_s - 0.04 and i < len(xs) - 1:
                next_joint_s = round(s_acc) + 1.0
                u_n = Vector((tx, -tz, 0.0)).normalized()
                u_jk = u_n * 0.0055
                # Crisp 1.0 m dark vertical expansion joints on BOTH Kasseler Sonderbord edges!
                kt0, kt1 = cur[4] + Vector((0, 0, 0.0018)), cur[5] + Vector((0, 0, 0.0018))
                v7.add_quad_dir(ab, kt0 - u_jk, kt0 + u_jk, kt1 + u_jk, kt1 - u_jk, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
                gt0, gt1 = cur[6] + Vector((0, 0, 0.0018)), cur[7] + Vector((0, 0, 0.0018))
                v7.add_quad_dir(ab, gt0 - u_jk, gt0 + u_jk, gt1 + u_jk, gt1 - u_jk, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
                for ja, jb in [(7, 9), (9, 11), (11, 12)]:
                    pja = cur[ja] + fn_s * 0.0015 + Vector((0, 0, 0.001))
                    pjb = cur[jb] + fn_s * 0.0015 + Vector((0, 0, 0.001))
                    v7.add_quad_dir(ab, pjb - u_jk, pjb + u_jk, pja + u_jk, pja - u_jk, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], fn_s)
        prev = cur

    for end_x, sgn_u in [(x_p0, -1.0), (x_p1, +1.0)]:
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(end_x)
        n_eb = _south_ks_in(end_x) + 0.28
        yt = wy + (0.0 if end_x == x_p0 else 0.08)
        yb = wy - 0.68
        q0 = v7.w2b(wx + nx * (n_front - 0.08), yb, wz + nz * (n_front - 0.08), anc_x, anc_y, anc_z)
        q1 = v7.w2b(wx + nx * n_eb, yb, wz + nz * n_eb, anc_x, anc_y, anc_z)
        q2 = v7.w2b(wx + nx * n_eb, yt, wz + nz * n_eb, anc_x, anc_y, anc_z)
        q3 = v7.w2b(wx + nx * (n_front - 0.08), yt, wz + nz * (n_front - 0.08), anc_x, anc_y, anc_z)
        v7.add_quad_dir(ab, q0, q1, q2, q3, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], Vector((tx * sgn_u, -tz * sgn_u, 0.0)))

    # Comments #35 & #43: South Platform Single-Slope Mono-Pitch Pultdach Canopy starting at x0 = 659.6 .. 690.3
    # (6 bays of 5.12 m, tilting UPWARD from trackside eave wy+2.74 m to south footpath eave wy+3.15 m, un-occluding
    # the Kirche west chapel spirelet cross finial #43!)
    add_platform_canopy_v12(
        ab, spline, anc_x, anc_y, anc_z, M,
        656.0, 691.4, lambda x: n_front, +1.0,
        n_bays=7, has_west_h=True, has_east_h=True,
        west_h_buttons=False, east_h_buttons=True, is_south=True,
    )
    # Comment #40: Flush cast-iron/concrete rectangular inspection hatch (Schachtdeckel) in Bay 0 platform slabs
    wxh_p, wyh_p, wzh_p, txh_p, tzh_p, nxh_p, nzh_p = spline.sample_x(659.1)
    ph_mh = v7.w2b(wxh_p + nxh_p * (n_front + 0.86), wyh_p + 0.26, wzh_p + nzh_p * (n_front + 0.86), anc_x, anc_y, anc_z)
    uh_p, vh_p = Vector((txh_p, -tzh_p, 0.0)).normalized(), Vector((nxh_p, -nzh_p, 0.0)).normalized()
    v7.add_box_frame(ab, ph_mh, uh_p, vh_p, 0.38, 0.28, ph_mh.z - 0.65, ph_mh.z + 0.004, M["CONC_DARK"])
    v7.add_box_frame(ab, ph_mh, uh_p, vh_p, 0.34, 0.24, ph_mh.z - 0.001, ph_mh.z + 0.005, M["CURB_WHITE"])

    # Compact borderless royal-blue crossing sign (z ~ 1.78 m) right behind east girder tip where barrier begins!
    add_blue_crossing_sign_v12(ab, spline, anc_x, anc_y, anc_z, M, 692.65, +1.36, lambda x: n_front, deck_dh=0.26)
    south_chicane_runs = [
        (693.05, +0.20, 695.35, +0.20),
        (698.65, +0.20, 700.15, +0.20),
        (695.05, +1.30, 698.15, +1.30),
        (698.65, +0.20, 698.65, +1.30),
    ]
    add_umlaufsperre_v12(ab, spline, anc_x, anc_y, anc_z, M, south_chicane_runs, lambda x: n_front, deck_dh_fn=_south_dh)

    # Image 6: 6 Galvanized Hoop Bicycle Racks (Fahrradstaender) + 2 Parked Simplified 3D Bicycles right of Umlaufsperre!
    add_fahrradstaender_and_bicycles_v14(ab, spline, anc_x, anc_y, anc_z, M, _south_dh)

    # Proud 24 cm NF Red-Brick Piers w/ Dark Stone Caps + Recessed Dark Red-Brick Wall Panels
    # Image 1 Fix: ZERO projecting pier base pads, ZERO rectangular stepped blocks — natural organic wild-grass tufts ONLY in recesses!
    UV_BRICK = 0.50
    n_fence = lay.south_brick_fence_n()
    pier_xs = []
    fx = 639.0
    while fx <= 699.2:
        pier_xs.append(fx)
        fx += 3.15

    def _fence_pt(xq):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xq)
        px = wx + nx * n_fence
        pz = wz + nz * n_fence
        plat_f = 1.0 if 638.5 <= xq <= 701.5 else max(0.0, 1.0 - abs(xq - (638.5 if xq < 638.5 else 701.5)) / 5.0)
        py = max(terr.height_at(px, pz) + 0.02, wy + 0.01 + 0.095 * plat_f)
        return px, py, pz, tx, tz, nx, nz

    for pi, xq in enumerate(pier_xs):
        px, py, pz, tx, tz, nx, nz = _fence_pt(xq)
        u_f = Vector((tx, -tz, 0.0)).normalized()
        v_f = Vector((nx, -nz, 0.0)).normalized()
        pp = v7.w2b(px, py, pz, anc_x, anc_y, anc_z)
        # Comment #34: 6 cm weathered concrete/mortar base plinth along bottom contact + matte PBR stone coping!
        v7.add_box_frame(ab, pp, u_f, v_f, 0.225, 0.225, pp.z - 0.75, pp.z + 0.06, M["CAP_CONC"], uv_scale=0.65)
        v7.add_box_frame(ab, pp, u_f, v_f, 0.21, 0.21, pp.z + 0.055, pp.z + 1.70, M["BRICK_PIER"], uv_scale=UV_BRICK)
        v7.add_box_frame(ab, pp, u_f, v_f, 0.264, 0.264, pp.z + 1.685, pp.z + 1.700, M["CONC_DARK"])
        v7.add_box_frame(ab, pp, u_f, v_f, 0.260, 0.260, pp.z + 1.700, pp.z + 1.765, M["CAP_CONC"], uv_scale=0.65)
        v7.add_box_frame(ab, pp, u_f, v_f, 0.226, 0.226, pp.z + 1.765, pp.z + 1.805, M["CAP_CONC"], uv_scale=0.65)

        if pi + 1 < len(pier_xs):
            px2, py2, pz2, _, _, _, _ = _fence_pt(pier_xs[pi + 1])
            pp2 = v7.w2b(px2, py2, pz2, anc_x, anc_y, anc_z)
            span_v = pp2 - pp
            span_xy = Vector((span_v.x, span_v.y, 0.0))
            L_span = span_xy.length
            u_s = span_xy / max(1e-4, L_span)
            v_s = Vector((-u_s.y, u_s.x, 0.0))
            pm = (pp + pp2) * 0.5
            z_lo = min(pp.z, pp2.z) - 0.75
            z_g = pm.z
            half_bay = max(0.20, 0.5 * L_span - 0.20)

            # Continuous 6 cm weathered concrete/mortar bottom plinth grounding the recessed brick wall panel (#34!)
            v7.add_box_frame(ab, pm, u_s, v_s, half_bay + 0.03, 0.145, z_lo, z_g + 0.058, M["CAP_CONC"], uv_scale=0.65)

            # Subtle irregular 3D low wild-grass tufts nestled naturally ONLY in the recesses between proud brick piers!
            for ti in range(5):
                tu = -(half_bay - 0.22) + (ti + 0.5) * (2.0 * (half_bay - 0.22) / 5.0)
                tv = 0.145 + 0.085 * ((pi * 3 + ti * 2) % 3) / 2.0
                p_tf = pm + u_s * tu + v_s * tv + Vector((0, 0, 0.015))
                add_irregular_wild_grass_tuft(ab, p_tf, u_s, v_s, pi * 11 + ti, M["WILD_GRASS_BLADE"])

            if xq < 676.5:
                v7.add_box_frame(ab, pm, u_s, v_s, half_bay + 0.02, 0.125, z_g + 0.055, z_g + 1.54, M["BRICK_PANEL_DARK"], uv_scale=UV_BRICK)
                v7.add_box_frame(ab, pm, u_s, v_s, half_bay + 0.02, 0.158, z_g + 1.54, z_g + 1.605, M["CAP_CONC"], uv_scale=0.65)
            else:
                v7.add_box_frame(ab, pm, u_s, v_s, half_bay + 0.02, 0.125, z_g + 0.055, z_g + 0.44, M["BRICK_PANEL_DARK"], uv_scale=UV_BRICK)
                v7.add_box_frame(ab, pm, u_s, v_s, half_bay + 0.02, 0.152, z_g + 0.44, z_g + 0.495, M["CAP_CONC"], uv_scale=0.65)
                pm_rec = pm - v_s * 0.05
                v7.add_box_frame(ab, pm_rec, u_s, v_s, half_bay, 0.028, z_g + 0.51, z_g + 0.57, M["WOOD_FENCE"], uv_scale=0.8)
                v7.add_box_frame(ab, pm_rec, u_s, v_s, half_bay, 0.022, z_g + 1.00, z_g + 1.06, M["WOOD_FENCE"], uv_scale=0.8)
                v7.add_box_frame(ab, pm_rec, u_s, v_s, half_bay, 0.028, z_g + 1.48, z_g + 1.54, M["WOOD_FENCE"], uv_scale=0.8)
                n_planks = 14
                inner_w = 2.0 * (half_bay - 0.05)
                pitch_p = inner_w / float(n_planks)
                for pk in range(n_planks):
                    off_u = -(half_bay - 0.05) + (pk + 0.5) * pitch_p
                    v7.add_box_frame(ab, pm_rec + u_s * off_u, u_s, v_s, pitch_p * 0.43, 0.012,
                                     z_g + 0.53, z_g + 1.52, M["WOOD_FENCE"], uv_scale=0.85)
                for du_e in (-half_bay, +half_bay):
                    for zb_0, zb_1 in ((z_g - 0.90, z_g + 0.56), (z_g + 0.50, z_g + 1.06), (z_g + 1.00, z_g + 1.56)):
                        v7.add_box_frame(ab, pm_rec + u_s * du_e, u_s, v_s, 0.035, 0.014,
                                         zb_0, zb_1, M["WOOD_FENCE"], uv_scale=0.8)

    return _export_compacted_glb(
        ab, mats, "ZOB_South_Platform_v12", "zob_south_platform_canopy", max_mib=3.35, max_opaque=512, jpeg_q=84
    )


def add_bue_sun_visor_hood(ab, center_pt, fwd_dir, right_dir, radius=0.102, depth=0.20, mat_idx=0, n_arc=10):
    """Builds a deep 0.20 m protruding matte-black semi-cylindrical upper sun-visor hood (Comment #43)."""
    up = Vector((0.0, 0.0, 1.0))
    fw = fwd_dir.normalized()
    rt = right_dir.normalized()
    th = 0.010
    # Upper 210-degree cylindrical hood from -15 deg to +195 deg
    ang0 = math.radians(-15.0)
    ang1 = math.radians(195.0)
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for k in range(n_arc):
        a0 = ang0 + (ang1 - ang0) * (k / float(n_arc))
        a1 = ang0 + (ang1 - ang0) * ((k + 1) / float(n_arc))
        d0 = rt * math.cos(a0) + up * math.sin(a0)
        d1 = rt * math.cos(a1) + up * math.sin(a1)
        # Sloped front visor lip (0.20 m at top crown, tapering to 0.09 m at lower sides)
        ext0 = depth * (0.45 + 0.55 * max(0.0, math.sin(a0)))
        ext1 = depth * (0.45 + 0.55 * max(0.0, math.sin(a1)))
        r_out0 = center_pt + d0 * radius
        r_out1 = center_pt + d1 * radius
        f_out0 = r_out0 + fw * ext0
        f_out1 = r_out1 + fw * ext1
        r_in0 = center_pt + d0 * (radius - th)
        r_in1 = center_pt + d1 * (radius - th)
        f_in0 = r_in0 + fw * ext0
        f_in1 = r_in1 + fw * ext1
        mid_d = (d0 + d1).normalized()
        v7.add_quad_dir(ab, r_out0, r_out1, f_out1, f_out0, uv, mat_idx, mid_d)
        v7.add_quad_dir(ab, r_in0, r_in1, f_in1, f_in0, uv, mat_idx, -mid_d)
        v7.add_quad_dir(ab, f_in0, f_in1, f_out1, f_out0, uv, mat_idx, fw)


def build_zob_north_platform_v12(spline, terr, fsb, rsurf):
    clear_scene()
    ab = ArchBuilder()
    mats, M = tg9.make_zob_v9_materials("ZobNorthPlatV12")
    _upgrade_platform_mats_v12(mats, M, "ZobNorthPlatV12")
    anc_x, anc_z = 724.0, -21.5
    anc_y = fsb.hgt_at(anc_x, anc_z)
    up = Vector((0.0, 0.0, 1.0))

    # Extended east end x_p1 = 765.4 right up to Maximilian-Kolbe-Strasse crossing (Comments #48 & #49:
    # straight vertical flat precast concrete platform edge at -1.49 m from Gleis 2 centerline -> clear ballast strip
    # between rail & platform edge and ZERO wavy Kasseler Sonderbord curve on the tram-rail side!)
    x_p0, x_ramp_end, x_p1 = 686.5, 691.5, 765.4
    n_front_full_fn = lambda x: v7.track2_offset(x) - 1.49

    def _north_z_bus(xq):
        if xq <= 762.4:
            return lay.z_south_bus_curb(xq)
        t = max(0.0, min(1.0, (xq - 762.4) / (x_p1 - 762.4)))
        return -25.60 * (1.0 - t) + (-24.55) * t

    def _north_n_front_smooth(xq):
        nf = n_front_full_fn(xq)
        if xq >= x_ramp_end:
            return nf
        wx, wy, wz, _, _, nx, nz = spline.sample_x(xq)
        z_wv_s = _north_z_bus(xq) + 0.35
        n_wv = (z_wv_s - wz) / max(0.5, nz)
        t = max(0.0, min(1.0, (xq - x_p0) / (x_ramp_end - x_p0)))
        s = t * t * (3.0 - 2.0 * t)
        return n_wv * (1.0 - s) + nf * s

    def _north_dh(xq):
        if xq < x_ramp_end:
            t = max(0.0, min(1.0, (xq - x_p0) / (x_ramp_end - x_p0)))
            return 0.12 + 0.14 * (t * t * (3.0 - 2.0 * t))
        if xq > x_p1 - 2.2:
            t_e = max(0.0, (x_p1 - xq) / 2.2)
            return 0.06 + 0.20 * t_e
        return 0.26 * _crossing_taper_factor(xq)

    n_steps = int(round((x_p1 - x_p0) / 1.0))
    grid_1m = [x_p0 + (x_p1 - x_p0) * (k / float(n_steps)) for k in range(n_steps + 1)]
    xs = sorted(set(round(v, 3) for v in (grid_1m + [688.0, 690.0, x_ramp_end, 694.1, v7.CROSS_X0, v7.CROSS_X1, 699.9, 761.4, 763.2])))

    prev = None
    s_acc = 0.0
    next_joint_s = 1.0
    for i, xq in enumerate(xs):
        wx, wy, wz, tx, tz, nx, nz = spline.sample_x(xq)
        n_front = _north_n_front_smooth(xq)
        z_bus = _north_z_bus(xq)
        n_bus = (z_bus - wz) / max(0.5, nz)
        n_curb_in = n_bus + 0.32
        n_front = max(n_curb_in + 0.12, n_front)
        # Comments #48 & #49: Exact 3-band North Platform rail edge:
        #   0.18 m weathered granite curb | 0.35 m mid-grey concrete pavers | 0.28 m bright-white tactile Blindenleitstreifen!
        n_gcurb_in = max(n_curb_in + 0.10, n_front - 0.180)
        n_tact_out = max(n_curb_in + 0.08, n_front - 0.530)
        n_tact = max(n_curb_in + 0.05, n_front - 0.810)

        y_rd = rsurf.road_y(wx + nx * n_bus, wz + nz * n_bus)
        tf_cr = _crossing_taper_factor(xq)
        yt_tram_full = wy + 0.26 * tf_cr
        yt_bus_full = max(y_rd + 0.165, wy + 0.195)

        if xq < x_ramp_end:
            t_w = max(0.0, min(1.0, (xq - x_p0) / (x_ramp_end - x_p0)))
            s_w = t_w * t_w * (3.0 - 2.0 * t_w)
            yt_tram = (y_rd + 0.125) * (1.0 - s_w) + yt_tram_full * s_w
            yt_bus = (y_rd + 0.125) * (1.0 - s_w) + yt_bus_full * s_w
        elif xq > x_p1 - 2.2:
            t_e = max(0.0, (x_p1 - xq) / 2.2)
            yt_tram = (y_rd + 0.05) * (1.0 - t_e) + yt_tram_full * t_e
            yt_bus = (y_rd + 0.05) * (1.0 - t_e) + yt_bus_full * t_e
        else:
            yt_tram = yt_tram_full
            yt_bus = yt_bus_full

        yb = min(wy, y_rd) - 0.68
        h_nks = max(0.030, yt_bus - y_rd)
        sc_nks = h_nks / 0.165
        n_nki = n_bus + 0.180  # inner edge of 28 cm North Platform bus-side Kasseler Sonderbord (toe at n_bus - 0.100)
        cur = (
            # Comments #48 & #49: 3-band North Platform rail edge (0.18m granite curb | 0.35m grey pavers | 0.28m white tactile)!
            v7.w2b(wx + nx * n_front,           yb,               wz + nz * n_front,           anc_x, anc_y, anc_z), # 0
            v7.w2b(wx + nx * n_front,           wy - 0.185,       wz + nz * n_front,           anc_x, anc_y, anc_z), # 1
            v7.w2b(wx + nx * n_front,           yt_tram - 0.008,  wz + nz * n_front,           anc_x, anc_y, anc_z), # 2
            v7.w2b(wx + nx * (n_front - 0.008), yt_tram,          wz + nz * (n_front - 0.008), anc_x, anc_y, anc_z), # 3
            v7.w2b(wx + nx * n_gcurb_in,        yt_tram,          wz + nz * n_gcurb_in,        anc_x, anc_y, anc_z), # 4
            v7.w2b(wx + nx * n_tact_out,        yt_tram,          wz + nz * n_tact_out,        anc_x, anc_y, anc_z), # 5
            v7.w2b(wx + nx * n_tact,            yt_tram + 0.002,  wz + nz * n_tact,            anc_x, anc_y, anc_z), # 6
            # 6-segment smooth concave Kasseler Sonderbord on North Platform bus-docking edge (compare_03!)
            v7.w2b(wx + nx * n_nki,             yt_bus,                    wz + nz * n_nki,             anc_x, anc_y, anc_z), # 7
            v7.w2b(wx + nx * (n_nki - 0.100),   yt_bus,                    wz + nz * (n_nki - 0.100),   anc_x, anc_y, anc_z), # 8
            v7.w2b(wx + nx * (n_nki - 0.132),   yt_bus - 0.016 * sc_nks,   wz + nz * (n_nki - 0.132),   anc_x, anc_y, anc_z), # 9
            v7.w2b(wx + nx * (n_nki - 0.160),   yt_bus - 0.064 * sc_nks,   wz + nz * (n_nki - 0.160),   anc_x, anc_y, anc_z), # 10
            v7.w2b(wx + nx * (n_nki - 0.208),   yt_bus - 0.108 * sc_nks,   wz + nz * (n_nki - 0.208),   anc_x, anc_y, anc_z), # 11
            v7.w2b(wx + nx * (n_nki - 0.276),   yt_bus - 0.140 * sc_nks,   wz + nz * (n_nki - 0.276),   anc_x, anc_y, anc_z), # 12
            v7.w2b(wx + nx * (n_nki - 0.280),   y_rd,                      wz + nz * (n_nki - 0.280),   anc_x, anc_y, anc_z), # 13
            v7.w2b(wx + nx * (n_nki - 0.285),   yb,                        wz + nz * (n_nki - 0.285),   anc_x, anc_y, anc_z), # 14
            abs(n_tact - n_nki),
            abs(n_gcurb_in - n_tact_out),
        )
        if prev is not None:
            ds = abs(xq - xs[i - 1])
            s0, s1 = s_acc, s_acc + ds
            s_acc = s1
            u0_k, u1_k = s0 / 6.0, s1 / 6.0
            fn_s = Vector((nx, -nz, 0.0)).normalized()

            # Band 1: 0.18 m weathered light granite outer curbstone (sRGB ~ 172, 168, 162)
            v7.add_quad_dir(ab, prev[0], cur[0], cur[1], prev[1], [(0, 0), (ds, 0), (ds, 1), (0, 1)], M["CONC_DARK"], fn_s)
            v7.add_quad_dir(ab, prev[1], cur[1], cur[2], prev[2],
                            [(s0 * 0.6, 0.0), (s1 * 0.6, 0.0), (s1 * 0.6, 0.45), (s0 * 0.6, 0.45)],
                            M["NORTH_GRANITE_CURB"], fn_s)
            v7.add_quad_dir(ab, prev[2], cur[2], cur[3], prev[3],
                            [(s0 * 0.6, 0.45), (s1 * 0.6, 0.45), (s1 * 0.6, 0.50), (s0 * 0.6, 0.50)],
                            M["NORTH_GRANITE_CURB"], (fn_s + up).normalized())
            v7.add_quad_dir(ab, prev[3], cur[3], cur[4], prev[4],
                            [(s0 * 0.6, 0.50), (s1 * 0.6, 0.50), (s1 * 0.6, 0.85), (s0 * 0.6, 0.85)],
                            M["NORTH_GRANITE_CURB"], up)
            # Band 2: ~0.35 m mid-grey concrete platform pavers between granite curb & white tactile strip
            v7.add_quad_dir(
                ab, prev[4], cur[4], cur[5], prev[5],
                [(s0 * 0.66, 0.0), (s1 * 0.66, 0.0), (s1 * 0.66, cur[16] * 0.66), (s0 * 0.66, prev[16] * 0.66)],
                M["PLAT_SLAB"], up,
            )
            # Band 3: Crisp 0.28 m bright-white ribbed tactile warning strip (Blindenleitstreifen)
            v7.add_quad_dir(ab, prev[5], cur[5], cur[6], prev[6],
                            [(u0_k, 0.76), (u1_k, 0.76), (u1_k, 1.00), (u0_k, 1.00)],
                            M["BLINDENLEIT_WHT"], up)

            # Main mid-grey concrete platform paving deck
            v7.add_quad_dir(
                ab, prev[6], cur[6], cur[7], prev[7],
                [(s0 * 0.66, 0.0), (s1 * 0.66, 0.0), (s1 * 0.66, cur[15] * 0.66), (s0 * 0.66, prev[15] * 0.66)],
                M["PLAT_SLAB"], up,
            )

            nks_segs = [
                (7,  8,  1.00, 0.76, up),
                (8,  9,  0.76, 0.64, (-fn_s + up * 0.78).normalized()),
                (9,  10, 0.64, 0.46, (-fn_s + up * 0.32).normalized()),
                (10, 11, 0.46, 0.29, (-fn_s + up * 0.56).normalized()),
                (11, 12, 0.29, 0.13, (-fn_s + up * 0.88).normalized()),
                (12, 13, 0.13, 0.00, -fn_s),
            ]
            for ia, ib, va, vb, nrm_seg in nks_segs:
                v7.add_quad_dir(
                    ab, prev[ia], cur[ia], cur[ib], prev[ib],
                    [(u0_k, va), (u1_k, va), (u1_k, vb), (u0_k, vb)],
                    M["KASSELER_BORD"], nrm_seg,
                )
            v7.add_quad_dir(ab, prev[13], cur[13], cur[14], prev[14],
                            [(0, 0), (ds, 0), (ds, 1), (0, 1)], M["CONC_DARK"], -fn_s)

            if s_acc >= next_joint_s - 0.04 and i < len(xs) - 1:
                next_joint_s = round(s_acc) + 1.0
                u_j = Vector((tx, -tz, 0.0)).normalized() * 0.0055
                # Crisp 1.0 m curbstone joint across outer weathered granite curb (cur[3]..cur[4])
                v7.add_quad_dir(ab, cur[3] - u_j + Vector((0, 0, 0.002)), cur[3] + u_j + Vector((0, 0, 0.002)),
                                cur[4] + u_j + Vector((0, 0, 0.002)), cur[4] - u_j + Vector((0, 0, 0.002)),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
                v7.add_quad_dir(ab, cur[7] - u_j + Vector((0, 0, 0.002)), cur[7] + u_j + Vector((0, 0, 0.002)),
                                cur[8] + u_j + Vector((0, 0, 0.002)), cur[8] - u_j + Vector((0, 0, 0.002)),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], up)
                for ja, jb in [(8, 10), (10, 12), (12, 13)]:
                    pja = cur[ja] - fn_s * 0.0015 + Vector((0, 0, 0.001))
                    pjb = cur[jb] - fn_s * 0.0015 + Vector((0, 0, 0.001))
                    v7.add_quad_dir(ab, pjb - u_j, pjb + u_j, pja + u_j, pja - u_j, [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], -fn_s)
        prev = cur

    # East end cap
    wx_e, wy_e, wz_e, tx_e, tz_e, nx_e, nz_e = spline.sample_x(x_p1)
    nf_e = n_front_full_fn(x_p1)
    nb_e = (_north_z_bus(x_p1) - wz_e) / max(0.5, nz_e)
    yt_e = rsurf.road_y(wx_e + nx_e * nb_e, wz_e + nz_e * nb_e) + 0.05
    yb_e = wy_e - 0.68
    v7.add_quad_dir(
        ab,
        v7.w2b(wx_e + nx_e * nf_e, yb_e, wz_e + nz_e * nf_e, anc_x, anc_y, anc_z),
        v7.w2b(wx_e + nx_e * nb_e, yb_e, wz_e + nz_e * nb_e, anc_x, anc_y, anc_z),
        v7.w2b(wx_e + nx_e * nb_e, yt_e, wz_e + nz_e * nb_e, anc_x, anc_y, anc_z),
        v7.w2b(wx_e + nx_e * nf_e, yt_e, wz_e + nz_e * nf_e, anc_x, anc_y, anc_z),
        [(0, 0), (1, 0), (1, 1), (0, 1)], M["CONC_DARK"], Vector((tx_e, -tz_e, 0.0)),
    )

    # North Platform Center-Spine Two-Slope '^' T-Canopy: spans 701.10 .. 761.40 (11 bays of 5.48 m)
    # - West end: 2.52 m cantilevered girder + (H) arch facing broadside toward Kundenzentrum in compare_03!
    # - East end: roof eave at 761.64 clips the top-right corner of compare_05 from camera wx=763.2!
    # - ZERO hanging overhead DFI under canopy roof (DFI stands on its own post behind the rails in compare_03!)
    add_platform_canopy_v12(
        ab, spline, anc_x, anc_y, anc_z, M,
        701.10, 761.40, n_front_full_fn, -1.0,
        n_bays=11, has_west_h=True, has_east_h=False,
        west_h_buttons=True, east_h_buttons=False, is_south=False,
    )

    # Comment #16: Compact borderless royal-blue vertical crossing sign (0.24 x 0.32 m, z ~ 1.78 m)
    # right beside/behind the outer (H) arch leg & girder tip where the red/white barrier begins!
    add_blue_crossing_sign_v12(ab, spline, anc_x, anc_y, anc_z, M, 698.48, -1.42, n_front_full_fn, deck_dh=0.22)

    north_chicane_runs = [
        (698.15, -0.22, 698.15, -1.48),
        (694.85, -1.48, 698.15, -1.48),
        (690.60, -0.22, 695.35, -0.22),
        (690.60, -0.22, 690.60, -1.35),
    ]
    add_umlaufsperre_v12(ab, spline, anc_x, anc_y, anc_z, M, north_chicane_runs, n_front_full_fn, deck_dh_fn=_north_dh)

    # Trackside Tram Signal + Triangular Black/White '4' Speed Limit Sign at West Crossing
    wxs, wys, wzs, txs, tzs, nxs, nzs = spline.sample_x(694.8)
    us, vs = Vector((txs, -tzs, 0.0)), Vector((nxs, -nzs, 0.0))
    n_sig = n_front_full_fn(694.8) - 0.25
    ps = v7.w2b(wxs + nxs * n_sig, wys + 0.26, wzs + nzs * n_sig, anc_x, anc_y, anc_z)
    v7.add_cylinder_seg(ab, ps - Vector((0, 0, 1.15)), ps + Vector((0, 0, 2.35)), 0.055, M["GALV"], n_sides=8)
    v7.add_cylinder_seg(ab, ps + Vector((0, 0, 2.35)), ps + Vector((0, 0, 3.85)), 0.055, M["GALV"], n_sides=8)
    v7.add_box_frame(ab, ps, us, vs, 0.16, 0.10, ps.z + 2.35, ps.z + 3.15, M["ANTHRACITE"])
    v7.add_box_frame(ab, ps, us, vs, 0.16, 0.22, ps.z + 2.35, ps.z + 3.15, M["ANTHRACITE"])
    v7.add_box_frame(ab, ps + us * 0.16, us, vs, 0.03, 0.08, ps.z + 2.86, ps.z + 3.02, M["GREEN_LIGHT"])
    v7.add_uv_quad(ab, ps + Vector((0, 0, 3.55)) + us * 0.07, vs, us, 0.56, 0.56, M["ATLAS"], v7.UV_ATLAS["SIG_4"])
    v7.add_uv_quad(ab, ps + Vector((0, 0, 3.55)) - us * 0.07, -vs, -us, 0.56, 0.56, M["ATLAS"], v7.UV_ATLAS["SIG_4"])

    # Comment #46: Slim German tramway Bue 16/17 supervision signal at wx = 712.5 in the inter-track space
    # (~0.076 m mast diameter, crisp black signal housing + bright yellow aspect at wy + 4.68..5.14 m rising
    # clearly above background foliage into the blue sky inside panel_xy=(932,190)..(1003,512)!)
    wxb, wyb, wzb, txb, tzb, nxb, nzb = spline.sample_x(712.5)
    ub, vb = Vector((txb, -tzb, 0.0)).normalized(), Vector((nxb, -nzb, 0.0)).normalized()
    n_bu = 0.5 * v7.track2_offset(712.5)
    pb_pt = v7.w2b(wxb + nxb * n_bu, wyb, wzb + nzb * n_bu, anc_x, anc_y, anc_z)
    v7.add_cylinder_seg(ab, pb_pt - Vector((0, 0, 0.35)), pb_pt + Vector((0, 0, 5.15)), 0.038, M["GALV"], n_sides=10)
    for si_m in range(10):
        zm0 = pb_pt.z + 1.65 + si_m * 0.20
        mk_s = M["BASE_COLLAR"] if (si_m % 2 == 0) else M["WHITE_STRIPE"]
        v7.add_cylinder_seg(ab, Vector((pb_pt.x, pb_pt.y, zm0)), Vector((pb_pt.x, pb_pt.y, zm0 + 0.20)), 0.041, mk_s, n_sides=10)
    # Crisp white Bue 16/17 rectangular identification plate (0.19 x 0.33 m)
    v7.add_box_frame(ab, pb_pt, ub, vb, 0.046, 0.098, pb_pt.z + 2.84, pb_pt.z + 3.20, M["BASE_COLLAR"])
    v7.add_uv_quad(ab, pb_pt + Vector((0, 0, 3.02)) + ub * 0.050, vb, ub, 0.19, 0.33, M["BUE_SIG"], (0.01, 0.03, 0.24, 0.97))
    v7.add_uv_quad(ab, pb_pt + Vector((0, 0, 3.02)) - ub * 0.050, -vb, -ub, 0.19, 0.33, M["BUE_SIG"], (0.01, 0.03, 0.24, 0.97))

    # Crisp matte-black rectangular Bue signal housing (0.24 x 0.46 m at z = 4.68 .. 5.14 m) + bright yellow aspect + visor!
    v7.add_box_frame(ab, pb_pt, ub, vb, 0.054, 0.124, pb_pt.z + 4.68, pb_pt.z + 5.14, M["BASE_COLLAR"])
    v7.add_box_frame(ab, pb_pt, ub, vb, 0.057, 0.112, pb_pt.z + 4.70, pb_pt.z + 5.12, M["TASTER_YEL"])
    v7.add_box_frame(ab, pb_pt, ub, vb, 0.060, 0.098, pb_pt.z + 4.72, pb_pt.z + 5.10, M["BASE_COLLAR"])
    for sgn_b in (-1.0, 1.0):
        v7.add_uv_quad(
            ab, pb_pt + Vector((0, 0, 4.91)) + ub * (sgn_b * 0.062),
            vb * sgn_b, ub * sgn_b, 0.19, 0.36, M["BUE_SIG"], (0.265, 0.03, 0.610, 0.97),
        )
        # Bright glowing circular amber-yellow aspect lens centered in lower half of Bue housing (1:1 REAL #46!)
        p_asp = pb_pt + Vector((0, 0, 4.84)) + ub * (sgn_b * 0.061)
        v7.add_cylinder_seg(ab, p_asp, p_asp + ub * (sgn_b * 0.009), 0.072, M["BUE_YELLOW_GLOW"], n_sides=12)
        add_bue_sun_visor_hood(
            ab,
            pb_pt + Vector((0, 0, 5.01)) + ub * (sgn_b * 0.060),
            ub * sgn_b,
            vb * sgn_b,
            radius=0.078,
            depth=0.150,
            mat_idx=M["BASE_COLLAR"],
            n_arc=10,
        )

    return _export_compacted_glb(
        ab, mats, "ZOB_North_Platform_v12", "zob_north_platform_canopy", max_mib=3.35, max_opaque=384, jpeg_q=78
    )


def build_zob_platforms_v11(spline, terr, fsb, rsurf):
    build_zob_south_platform_v12(spline, terr)
    build_zob_north_platform_v12(spline, terr, fsb, rsurf)


def main():
    only_args = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
    targets = set(only_args[0].split(",")) if only_args else {"all"}
    spline = v7.LiveRailSpline()
    v7._SPLINE_REF = spline
    terr = v7.FsbTerrain()
    fsb = fsu.FSBSurfaceSampler(
        [(401, 399), (401, 400), (402, 399), (402, 400)],
        690.4, -17.5, roi=(560.0, 875.0, -70.0, 16.0),
    )
    rsurf = lay.ZobRoadSurface(fsb, x0=568.0, x1=868.0, z0=-66.0, z1=10.0)
    print(f"=== BUILDING Z5 (ZOB v15 FORENSIC 1:1) PLAZA GROUND, KIOSK, PLATFORMS & WEST DIVIDER (targets={sorted(targets)}) ===")
    if "all" in targets or "ground" in targets:
        build_zob_plaza_ground_v11(spline, terr, fsb, rsurf)
    if "all" in targets or "divider" in targets:
        build_zob_west_divider_v11(fsb, rsurf)
    if "all" in targets or "kiosk" in targets:
        build_zob_kiosk_am_zob_v15(fsb, rsurf)
    if "all" in targets or "platforms" in targets:
        build_zob_platforms_v11(spline, terr, fsb, rsurf)


if __name__ == "__main__":
    main()
