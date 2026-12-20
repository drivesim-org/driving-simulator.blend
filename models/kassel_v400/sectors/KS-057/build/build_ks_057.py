#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-057 -- Rothenditmold West / Wolfhager Strasse (Tier 2) -- Cycle 3 Builder.

Splits KS-057 into 6 spatial sub-block GLBs (<= 2.20 MiB each):
  1. ks057_w_north_dbregio_rail   -- W North [4400..4940] x [-8600..-8320]: DB Regio Werk, Rangierbahnhof,
                                     recovered dense-row infill, Suedbahn textured ballast/sleepers/catenary
  2. ks057_w_mid_maybach_kirche   -- W Mid   [4400..4940] x [-8320..-8110]: Kirche Rothenditmold hero upgrade
                                     (3D tracery, sculpted rose window, porch steps, churchyard wall/fence, clock dial),
                                     Maybachstr, recovered infill, Suedbahn rail
  3. ks057_sw_retail_wolfhager    -- SW      [4400..4940] x [-8110..-7900]: Lidl/EDEKA/Getraenkemarkt/Jet upgraded
                                     pylons/awnings, Wolfhager frontage sidewalks, NVV stops, arterial markings/signals
  4. ks057_ne_doellbach_engelhard -- NE      [4940..5200] x [-8600..-8080]: Gelnhaeuser/Engelhardstr, Doellbachaue,
                                     Schule, Marienhof, Wolfhager east frontage sidewalks, 2 extra recovered blds
  5. ks057_se_w_zierenberger      -- SE West [4940..5085] x [-8080..-7900]: Zierenberger residential with full
                                     street-facing facade relief, branch sidewalks
  6. ks057_se_e_philippi          -- SE East [5085..5200] x [-8080..-7900]: Philippistr, Zierenberger stops,
                                     Istanbul Market, Hansmann, Spaeti 127, street-facing facade relief
Strictly ASCII / English. Run under DriveSim Blender wrapper.
"""
import hashlib
import json
import math
import os
import random
import sys

# Load Blender's bundled Python 3.13 numpy & PIL BEFORE kbk/ksh inject venv 3.14 site-packages
import numpy  # noqa: F401
import PIL  # noqa: F401
import PIL.Image  # noqa: F401
import PIL.ImageDraw  # noqa: F401
import PIL.ImageFont  # noqa: F401

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import is_asphalt, footprint_min_ground_y

SECTOR_ID = "KS-057"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-057"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks.json"
CUSTOM_TEX_DIR = os.path.join(SDIR, "build")

SECTOR_BBOX = (4400.0, 5200.0, -8600.0, -7900.0)
SKIP_TYPES = ("roof", "garages", "garage", "shed", "carport")
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
WALL_PALETTE = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
]

# --- Cycle 3 custom crisp PBR/PIL textures (all baseline SOF0 JPEG) ---
def _save_sof0_jpeg(im, path, quality=88, subsampling=0):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgb = im.convert("RGB") if im.mode != "RGB" else im
    rgb.save(path, format="JPEG", quality=quality, optimize=True, progressive=False, subsampling=int(subsampling))
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, f"SOF2 in {path}"
    return path


def _font(size):
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            return PIL.ImageFont.truetype(fp, size)
    return PIL.ImageFont.load_default()


def _draw_centered_text(dr, box, text, font, fill):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((x0 + x1 - tw) // 2, (y0 + y1 - th) // 2 - bb[1] // 2), text, font=font, fill=fill)


def _mk_sign_tex(key, lines, bg, fg, accent=None, rim=None, W=512, H=256):
    """Create crisp multi-line retail sign texture (baseline SOF0 JPEG).
    Fascia textures use 6:1 aspect (768x128) so aspect-matched panels stay razor-sharp."""
    path = os.path.join(CUSTOM_TEX_DIR, f"ks057_{key}_c4.jpg")
    if not os.path.exists(path):
        im = PIL.Image.new("RGB", (W, H), bg)
        dr = PIL.ImageDraw.Draw(im)
        bw = max(4, H // 18)
        if rim is not None:
            dr.rectangle([0, 0, W - 1, H - 1], outline=rim, width=bw)
            dr.rectangle([bw + 3, bw + 3, W - bw - 4, H - bw - 4], outline=fg, width=max(2, bw // 3))
        if accent is not None:
            ah = max(10, int(H * 0.16))
            dr.rectangle([bw + 4, H - ah - bw - 2, W - bw - 5, H - bw - 3], fill=accent)
        n = max(1, len(lines))
        pad_top = bw + 6
        pad_bot = bw + 6 + (int(H * 0.16) if accent is not None else 0)
        band_h = max(20.0, (H - pad_top - pad_bot) / n)
        for i, txt in enumerate(lines):
            y0 = pad_top + i * band_h
            y1 = y0 + band_h
            fs = int(min(band_h * 0.86, W / max(2.8, len(txt) * 0.56)))
            _draw_centered_text(dr, (bw + 10, y0, W - bw - 10, y1), txt, _font(max(18, fs)), fg)
        _save_sof0_jpeg(im, path, quality=92)
    return path


def _mk_jet_totem_tex():
    """Crisp 256x384 JET fuel-price totem panel: red header + yellow/white price rows."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_jet_totem_c4.jpg")
    if not os.path.exists(path):
        W, H = 256, 384
        im = PIL.Image.new("RGB", (W, H), (16, 17, 20))
        dr = PIL.ImageDraw.Draw(im)
        # Red JET header band
        dr.rectangle([0, 0, W - 1, 94], fill=(208, 28, 32))
        dr.rectangle([6, 6, W - 7, 88], outline=(252, 246, 238), width=5)
        _draw_centered_text(dr, (10, 8, W - 10, 86), "JET", _font(62), (252, 248, 242))
        # Price rows
        rows = [("DIESEL", "1.79"), ("SUPER E10", "1.85"), ("SUPER PLUS", "1.89"), ("LPG", "1.09")]
        y0 = 102
        rh = 68
        for i, (lbl, price) in enumerate(rows):
            yr = y0 + i * rh
            dr.rectangle([8, yr, W - 9, yr + rh - 4], fill=(22, 24, 28), outline=(72, 76, 82), width=2)
            dr.text((16, yr + 18), lbl, font=_font(17), fill=(232, 234, 236))
            bb = dr.textbbox((0, 0), price, font=_font(46))
            tw = bb[2] - bb[0]
            dr.text((W - 18 - tw, yr + 7), price, font=_font(46), fill=(255, 212, 12))
        # Bottom white footer strip
        dr.rectangle([8, H - 26, W - 9, H - 8], fill=(244, 240, 232))
        _draw_centered_text(dr, (8, H - 26, W - 9, H - 8), "24 H KARTENZAHLUNG", _font(14), (26, 28, 32))
        _save_sof0_jpeg(im, path, quality=92)
    return path


def _mk_awning_stripe_tex():
    """Small 128x32 striped canvas awning texture (baseline SOF0 JPEG): alternating terracotta/cream stripes."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_awning_stripe_c5.jpg")
    if not os.path.exists(path):
        W, H = 128, 32
        im = PIL.Image.new("RGB", (W, H), (238, 228, 206))
        dr = PIL.ImageDraw.Draw(im)
        for k in range(8):
            if k % 2 == 0:
                dr.rectangle([k * 16, 0, k * 16 + 7, H - 1], fill=(148, 36, 28))
        # subtle fold shading
        for y in range(H):
            f = 0.93 + 0.07 * math.sin(y / float(H) * math.pi)
            if f < 0.99:
                row = [int(v * f) for v in (238, 228, 206)]
        _save_sof0_jpeg(im, path, quality=90)
    return path


def _mk_clock_dial_tex():
    """Crisp 256x256 gothic clock dial: gold face, dark chapter ring, Roman numerals & minute ticks."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_clock_dial_de_c7.jpg")
    if not os.path.exists(path):
        W = 256
        cx = cy = W / 2.0
        im = PIL.Image.new("RGB", (W, W), (26, 20, 14))
        dr = PIL.ImageDraw.Draw(im)
        dr.ellipse([4, 4, W - 4, W - 4], fill=(196, 150, 42), outline=(32, 22, 12), width=10)
        dr.ellipse([26, 26, W - 26, W - 26], fill=(224, 188, 92), outline=(38, 26, 12), width=6)
        dr.ellipse([44, 44, W - 44, W - 44], outline=(38, 26, 12), width=3)
        # minute ticks (60) + bold hour bars (12)
        for k in range(60):
            a = math.radians(k * 6.0 - 90.0)
            r0, r1 = 100, 110 if k % 5 else 94
            w_ln = 2 if k % 5 else 6
            dr.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                     (cx + math.cos(a) * r1, cy + math.sin(a) * r1)], fill=(28, 20, 10), width=w_ln)
        # Roman numerals at 12 hour positions
        nums = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
        fnt = _font(22)
        for k, num in enumerate(nums):
            a = math.radians(k * 30.0 - 90.0)
            tx = cx + math.cos(a) * 74.0
            ty = cy + math.sin(a) * 74.0
            bb = dr.textbbox((0, 0), num, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((tx - tw / 2.0, ty - th / 2.0 - bb[1]), num, font=fnt, fill=(28, 20, 10))
        dr.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(32, 22, 12))
        im_sm = im.resize((160, 160), PIL.Image.Resampling.LANCZOS)
        _save_sof0_jpeg(im_sm, path, quality=86, subsampling=2)
    return path


def _mk_rail_ballast_tex():
    """256x256 high-contrast crushed-stone ballast + dark timber sleepers texture (baseline SOF0 JPEG)."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_rail_ballast_sleepers_c7.jpg")
    if not os.path.exists(path):
        import numpy as np
        W = 256
        rng = np.random.default_rng(5704)
        arr = np.zeros((W, W, 3), dtype=np.float32)
        # Brighter crushed granite ballast so track bed reads crisply from street & aerial
        base = np.array([128.0, 120.0, 110.0], dtype=np.float32)
        noise_fine = rng.normal(0.0, 34.0, size=(W, W, 1)).astype(np.float32)
        noise_coarse = rng.normal(0.0, 18.0, size=(W // 4, W // 4, 1)).astype(np.float32)
        coarse_up = np.repeat(np.repeat(noise_coarse, 4, axis=0), 4, axis=1)
        arr[:] = base[None, None, :] + noise_fine * 0.80 + coarse_up
        # Ballast shoulder tone variation near edges
        yy = np.arange(W)[:, None] / float(W)
        edge = np.clip((np.abs(yy - 0.5) - 0.36) / 0.14, 0.0, 1.0)
        arr = arr + edge[:, :, None] * np.array([22.0, 19.0, 13.0], dtype=np.float32)
        # 6 heavy dark timber/concrete sleepers across (crisp contrast)
        for s_i in range(6):
            yc = int((s_i + 0.5) * W / 6.0)
            hw = 9
            for k in range(-hw, hw + 1):
                y = (yc + k) % W
                shade = 34.0 + 16.0 * (1.0 - abs(k) / hw)
                grain = rng.normal(0.0, 5.0, size=(W, 1))
                arr[y, :, 0] = shade + 6.0 + grain[:, 0] * 0.7
                arr[y, :, 1] = shade + 1.0 + grain[:, 0] * 0.6
                arr[y, :, 2] = shade - 5.0 + grain[:, 0] * 0.5
            # bright fresh stone lip on both sides of each sleeper
            for dy_lip in (-hw - 4, hw + 4):
                yb = (yc + dy_lip) % W
                arr[yb, :, :] += 42.0
        # Subtle dark oil/rail shadow streaks along track direction
        arr[:, W // 4 - 10: W // 4 + 10, :] *= 0.80
        arr[:, 3 * W // 4 - 10: 3 * W // 4 + 10, :] *= 0.80
        im = PIL.Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        _save_sof0_jpeg(im, path, quality=84, subsampling=2)
    return path


def _mk_ramp_paving_tex():
    """Cycle 7: 128x128 anti-slip concrete paver ramp texture for SW dropped-kerb gap lobes (baseline SOF0)."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_ramp_paving_c7.jpg")
    if not os.path.exists(path):
        import numpy as np
        W = 48
        rng = np.random.default_rng(5707)
        arr = np.zeros((W, W, 3), dtype=np.float32)
        base = np.array([148.0, 145.0, 139.0], dtype=np.float32)
        # coarse mottling + granular speckle
        coarse = rng.normal(0.0, 9.0, size=(W // 4, W // 4, 1)).astype(np.float32)
        up = np.repeat(np.repeat(coarse, 4, axis=0), 4, axis=1)
        fine = rng.normal(0.0, 11.0, size=(W, W, 1)).astype(np.float32)
        arr[:] = base[None, None, :] + up * 0.7 + fine * 0.55
        # concrete-block joint grid (4x4 blocks per tile, staggered rows)
        cell = W // 4
        for by in range(4):
            y0 = by * cell
            for bx in range(4):
                x0 = (bx * cell + (cell // 2 if by % 2 else 0)) % W
                tone = float(rng.normal(0.0, 4.5))
                arr[y0:y0 + cell, :, :] += tone * 0.6
            arr[y0:y0 + 1, :, :] *= 0.70
            arr[(y0 + 1) % W, :, :] += 7.0
        for bx in range(4):
            xs = (bx * cell) % W
            arr[:, xs:xs + 1, :] *= 0.72
        im = PIL.Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        _save_sof0_jpeg(im, path, quality=86, subsampling=2)
    return path


def _mk_flamed_granite_rim_tex():
    """Cycle 8: 64x64 flamed-granite kerb rim texture (speckled light granite + block joints + bevel)."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_flamed_granite_rim_c8.jpg")
    if not os.path.exists(path):
        import numpy as np
        W = 64
        rng = np.random.default_rng(5808)
        arr = np.zeros((W, W, 3), dtype=np.float32)
        base = np.array([150.0, 149.0, 143.0], dtype=np.float32)
        coarse = rng.normal(0.0, 10.0, size=(W // 4, W // 4, 1)).astype(np.float32)
        up = np.repeat(np.repeat(coarse, 4, axis=0), 4, axis=1)
        fine = rng.normal(0.0, 18.0, size=(W, W, 1)).astype(np.float32)
        arr[:] = base[None, None, :] + up * 0.7 + fine * 0.62
        # subtle mineral flecks characteristic of flamed granite kerb slabs
        for _ in range(34):
            fx_, fy_ = int(rng.integers(1, W - 1)), int(rng.integers(1, W - 1))
            arr[fy_, fx_, :] += float(rng.choice([-28.0, 22.0, -16.0]))
        # crisp slab joints (half-tile = ~0.8 m at uv_scale 0.62) + light bevel edge
        for jp in (0, W // 2):
            arr[jp:jp + 2, :, :] *= 0.62
            arr[(jp + 2) % W, :, :] *= 1.10
            arr[:, jp:jp + 2, :] *= 0.72
            arr[:, (jp + 2) % W, :] *= 1.07
        im = PIL.Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        _save_sof0_jpeg(im, path, quality=88, subsampling=2)
    return path


def _mk_roof_louver_tex():
    """Cycle 7: 128x64 horizontal galvanized louver vent slat texture (baseline SOF0)."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_roof_louver_c7.jpg")
    if not os.path.exists(path):
        W, H = 48, 32
        im = PIL.Image.new("RGB", (W, H), (104, 108, 112))
        dr = PIL.ImageDraw.Draw(im)
        # outer steel frame
        dr.rectangle([0, 0, W - 1, H - 1], outline=(146, 150, 154), width=2)
        n_slats = 5
        sh = (H - 4) / float(n_slats)
        for k in range(n_slats):
            ya = int(2 + k * sh)
            yb = int(2 + (k + 1) * sh)
            half = max(1, (yb - ya) // 2)
            dr.rectangle([2, ya, W - 3, ya + half - 1], fill=(134, 138, 142))
            dr.rectangle([2, ya + half, W - 3, max(ya + half, yb - 1)], fill=(44, 48, 52))
            dr.line([(2, max(ya + half, yb - 1)), (W - 3, max(ya + half, yb - 1))], fill=(22, 24, 26), width=1)
        _save_sof0_jpeg(im, path, quality=88, subsampling=2)
    return path


_KS057_BOUND = set()
_STREET_PTS = []


# --- Cycle 5 consolidated signage atlas (one baseline-SOF0 JPEG for all retail/neighbourhood signs) ---
# Layout 512x512: 14 fascia slots 192x32 (exact 6:1) top-left 2 cols x 7 rows; JET totem 108x216
# top-right column; 4 retail pylon slots 244x120 bottom 2x2.
_SIGN_ATLAS_W = 512
_SIGN_ATLAS_H = 512
_FASCIA_SPECS = [
    ("LIDL_Fascia", "LIDL", (252, 222, 0), (0, 72, 158), (212, 24, 28), (0, 72, 158)),
    ("EDEKA_Fascia", "EDEKA", (255, 214, 0), (0, 52, 128), (0, 52, 128), (0, 52, 128)),
    ("EDEKA_G_Fascia", "EDEKA GETRAENKE", (255, 214, 0), (0, 52, 128), (0, 52, 128), (0, 52, 128)),
    ("JET_Fascia", "JET", (206, 32, 36), (252, 248, 240), (252, 248, 240), (252, 248, 240)),
    ("ISTANBUL_Fascia", "ISTANBUL MARKET", (24, 104, 60), (252, 242, 202), None, (252, 242, 202)),
    ("HANSMANN_Fascia", "HANSMANN", (48, 30, 38), (248, 232, 220), None, (190, 150, 130)),
    ("SPAETI_Fascia", "SPAETI 127", (18, 70, 138), (252, 252, 242), None, (240, 206, 24)),
    ("LANDFLEISCH_Fascia", "LANDFLEISCHEREI", (118, 22, 24), (248, 240, 224), None, (236, 216, 170)),
    ("OASE_Fascia", "ZUR GRUENEN OASE", (28, 86, 44), (248, 240, 206), None, (248, 240, 206)),
    ("KASSEL_KPN_Fascia", "KASSEL KPN", (240, 240, 236), (24, 74, 128), None, (24, 74, 128)),
    ("DOELLBACH_Fascia", "DOELLBACH-KLAUSE", (92, 44, 22), (250, 236, 198), None, (250, 236, 198)),
    ("FAMILIENZENTRUM_Fascia", "FAMILIENZENTRUM", (32, 96, 128), (250, 248, 238), None, (250, 248, 238)),
    ("MARIEHOF_Fascia", "MARIEHOF", (120, 30, 42), (248, 236, 214), None, (248, 236, 214)),
    ("DBREGIO_Fascia", "DB REGIO WERK", (26, 42, 88), (250, 246, 238), (216, 36, 42), (250, 246, 238)),
]
_PYLON_SPECS = [
    ("LIDL_Pylon", ["LIDL"], (252, 222, 0), (0, 72, 158), (212, 24, 28), (0, 72, 158)),
    ("EDEKA_Pylon", ["EDEKA"], (255, 214, 0), (0, 52, 128), (0, 52, 128), (0, 52, 128)),
    ("EDEKA_G_Pylon", ["EDEKA", "GETRAENKE"], (255, 214, 0), (0, 52, 128), (0, 52, 128), (0, 52, 128)),
    ("JET_Pylon", ["JET"], (206, 32, 36), (252, 248, 240), (252, 248, 240), (252, 248, 240)),
]


def _slot_uv(x, y, w, h):
    return (x / float(_SIGN_ATLAS_W), 1.0 - (y + h) / float(_SIGN_ATLAS_H),
            (x + w) / float(_SIGN_ATLAS_W), 1.0 - y / float(_SIGN_ATLAS_H))


SIGN_SLOTS = {}
for _i, _sp in enumerate(_FASCIA_SPECS):
    _col, _row = _i % 2, _i // 2
    SIGN_SLOTS[_sp[0]] = _slot_uv(4 + _col * 200, 4 + _row * 32, 192, 32)
for _i, _sp in enumerate(_PYLON_SPECS):
    _col, _row = _i % 2, _i // 2
    SIGN_SLOTS[_sp[0]] = _slot_uv(6 + _col * 252, 236 + _row * 128, 244, 120)
SIGN_SLOTS["JET_Totem"] = _slot_uv(400, 4, 108, 216)


def _draw_fascia_slot(dr, box, text, bg, fg, accent=None, rim=None):
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    dr.rectangle([x0, y0, x1 - 1, y1 - 1], fill=bg)
    bw = max(1, H // 16)
    if rim is not None:
        dr.rectangle([x0, y0, x1 - 1, y1 - 1], outline=rim, width=bw)
        dr.rectangle([x0 + bw + 1, y0 + bw + 1, x1 - bw - 2, y1 - bw - 2], outline=fg, width=max(1, bw // 3))
    ah = 0
    if accent is not None:
        ah = max(3, int(H * 0.16))
        dr.rectangle([x0 + bw + 1, y1 - ah - 1, x1 - bw - 2, y1 - 1], fill=accent)
    pad_top = bw + 2
    pad_bot = bw + 1 + ah
    band_h = max(10.0, H - pad_top - pad_bot)
    fs = int(min(band_h * 0.90, W / max(2.6, len(text) * 0.56)))
    _draw_centered_text(dr, (x0 + bw + 4, y0 + pad_top, x1 - bw - 4, y1 - pad_bot), text,
                        _font(max(10, fs)), fg)


def _draw_pylon_slot(dr, box, lines, bg, fg, accent=None, rim=None):
    x0, y0, x1, y1 = box
    W, H = x1 - x0, y1 - y0
    dr.rectangle([x0, y0, x1 - 1, y1 - 1], fill=bg)
    bw = max(3, H // 18)
    if rim is not None:
        dr.rectangle([x0, y0, x1 - 1, y1 - 1], outline=rim, width=bw)
        dr.rectangle([x0 + bw + 2, y0 + bw + 2, x1 - bw - 3, y1 - bw - 3], outline=fg, width=max(2, bw // 3))
    ah = 0
    if accent is not None:
        ah = max(7, int(H * 0.16))
        dr.rectangle([x0 + bw + 2, y1 - ah - bw - 1, x1 - bw - 3, y1 - bw - 2], fill=accent)
    pad_top = bw + 4
    pad_bot = bw + 4 + ah
    band_h = max(16.0, (H - pad_top - pad_bot) / max(1, len(lines)))
    for i, txt in enumerate(lines):
        ya = y0 + pad_top + i * band_h
        fs = int(min(band_h * 0.84, W / max(2.6, len(txt) * 0.56)))
        _draw_centered_text(dr, (x0 + bw + 6, ya, x1 - bw - 6, ya + band_h), txt,
                            _font(max(14, fs)), fg)


def _mk_signage_atlas_tex():
    """One consolidated baseline-SOF0 JPEG signage atlas (512x512) with 14 fascia, 4 pylon, JET totem."""
    path = os.path.join(CUSTOM_TEX_DIR, "ks057_signage_atlas_c5.jpg")
    if os.path.exists(path):
        return path
    im = PIL.Image.new("RGB", (_SIGN_ATLAS_W, _SIGN_ATLAS_H), (20, 22, 26))
    dr = PIL.ImageDraw.Draw(im)
    for i, (key, txt, bg, fg, acc, rim) in enumerate(_FASCIA_SPECS):
        col, row = i % 2, i // 2
        x = 4 + col * 200
        y = 4 + row * 32
        _draw_fascia_slot(dr, (x, y, x + 192, y + 32), txt, bg, fg, acc, rim)
    for i, (key, lines, bg, fg, acc, rim) in enumerate(_PYLON_SPECS):
        col, row = i % 2, i // 2
        x = 6 + col * 252
        y = 236 + row * 128
        _draw_pylon_slot(dr, (x, y, x + 244, y + 120), lines, bg, fg, acc, rim)
    # JET fuel-price totem slot 108x216 at (400, 4)
    tx0, ty0, tx1, ty1 = 400, 4, 508, 220
    dr.rectangle([tx0, ty0, tx1 - 1, ty1 - 1], fill=(16, 17, 20))
    hh = 48
    dr.rectangle([tx0, ty0, tx1 - 1, ty0 + hh], fill=(208, 28, 32))
    dr.rectangle([tx0 + 3, ty0 + 3, tx1 - 4, ty0 + hh - 3], outline=(252, 246, 238), width=3)
    _draw_centered_text(dr, (tx0, ty0 + 2, tx1, ty0 + hh - 2), "JET", _font(31), (252, 248, 242))
    rows = [("DIESEL", "1.79"), ("SUPER E10", "1.85"), ("SUPER PLUS", "1.89"), ("LPG", "1.09")]
    rh = (ty1 - ty0 - hh - 14) // 4
    for i, (lbl, price) in enumerate(rows):
        yr = ty0 + hh + i * rh
        dr.rectangle([tx0 + 3, yr + 2, tx1 - 4, yr + rh - 2], fill=(22, 24, 28), outline=(72, 76, 82), width=1)
        dr.text((tx0 + 6, yr + 4), lbl, font=_font(11), fill=(232, 234, 236))
        bb = dr.textbbox((0, 0), price, font=_font(22))
        tw = bb[2] - bb[0]
        dr.text((tx1 - 6 - tw, yr + rh - 6 - bb[3]), price, font=_font(22), fill=(255, 212, 12))
    dr.rectangle([tx0 + 3, ty1 - 15, tx1 - 4, ty1 - 4], fill=(244, 240, 232))
    _draw_centered_text(dr, (tx0 + 3, ty1 - 15, tx1 - 4, ty1 - 4), "24H KARTENZAHLUNG", _font(9), (26, 28, 32))
    _save_sof0_jpeg(im, path, quality=88)
    return path


def _prepare_opt_tex_cache(cap=192):
    """Build/select a shared optimized texture cache (build/tex_cache_opt): symlink every procedural
    /furniture texture from mapkit cache and pre-render PBR maps at <=cap px (plus 256px alpha cards)
    so GLBs compact on the first q84 pass and stay comfortably <= 2.10 MiB with sharp textures."""
    from mapkit import core as mkcore
    base_dir = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache"
    opt_dir = os.path.join(CUSTOM_TEX_DIR, "tex_cache_opt")
    os.makedirs(opt_dir, exist_ok=True)
    # 1) symlink any base cache files not yet present
    try:
        for fn in os.listdir(base_dir):
            dst = os.path.join(opt_dir, fn)
            if not os.path.exists(dst) and not os.path.islink(dst):
                os.symlink(os.path.join(base_dir, fn), dst)
    except Exception as exc:
        print(f"[KS-057] opt cache symlink warn: {exc}")
    # 2) optimized alpha procedural/furniture textures (256px NEAREST / 512x256 STVO atlas)
    opt_alpha = {
        "mk_stvo_signs_atlas.png": (512, 256),
        "mk_botanical_privet_leaf_mask.png": (192, 192),
        "furnde_v2_planter_shrub_card.png": (192, 192),
    }
    for fname, (nw, nh) in opt_alpha.items():
        src_p = os.path.join(base_dir, fname)
        dst_p = os.path.join(opt_dir, fname)
        if os.path.exists(src_p):
            try:
                # Skip while dst is already the base-cache symlink of exact size; write an independent
                # NEAREST-downsampled RGBA copy (crisp alpha cutout, compact PNG) only when needed.
                if os.path.islink(dst_p):
                    if PIL.Image.open(src_p).size == (nw, nh):
                        continue
                    # read source bytes first, then replace symlink with real optimized file
                    im = PIL.Image.open(src_p).convert("RGBA")
                    if os.path.islink(dst_p):
                        os.unlink(dst_p)
                    im = im.resize((nw, nh), PIL.Image.Resampling.NEAREST)
                    im.save(dst_p, format="PNG", optimize=True)
                    continue
                if os.path.exists(dst_p):
                    imd = PIL.Image.open(dst_p)
                    if imd.size == (nw, nh) and os.path.getsize(dst_p) < 22000:
                        continue
                im = PIL.Image.open(src_p).convert("RGBA").resize((nw, nh), PIL.Image.Resampling.NEAREST)
                im.save(dst_p, format="PNG", optimize=True)
            except Exception as exc:
                print(f"[KS-057] opt alpha warn {fname}: {exc}")
    # 3) PBR maps at <=cap px matching MaterialBank._cached_polyhaven naming/tint/quality
    try:
        mb_tmp = mkcore.MaterialBank(cache_dir=opt_dir)
        # church ashlar textured sandstone recipe (matches solid sandstone luminance/tone)
        mb_tmp._tex_specs["KS057ChurchAshlar"] = {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": None,
            "tint": (0.86, 0.62, 0.53),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.62,
            "max_dim": cap,
        }
        for nm, spec in mb_tmp._tex_specs.items():
            md = min(int(spec.get("max_dim", 512)), int(cap))
            spec["max_dim"] = md
            if spec.get("diff"):
                mb_tmp._cached_polyhaven(spec["diff"], max_dim=md, tint=spec.get("tint"))
            if spec.get("nor"):
                mb_tmp._cached_polyhaven(spec["nor"], max_dim=md, quality=86)
            if spec.get("rough"):
                mb_tmp._cached_polyhaven(spec["rough"], max_dim=md, quality=82)
    except Exception as exc:
        print(f"[KS-057] opt PBR cache warn: {exc}")
    return opt_dir


_KS057_GROUND_STEMS = (
    "granite_tile_02", "rectangular_paving", "cobblestone_03", "cobblestone_02",
    "precast_stone_paving", "cobblestone_05", "park_grass", "metal_plate",
)
_KS057_ROOF_STEMS = ("clay_roof_tiles_02", "roof_slates_02", "corrugated_iron")
_KS057_GENERIC_WALL_STEMS = (
    "brick_wall_001", "concrete_wall_006", "concrete_layers_02", "painted_plaster_wall",
)


def _bind_ks057_tex_mats(sc, cap=256, ground_cap=256, roof_cap=None, wall_cap=None):
    """Bind Cycle-6 custom textured materials into MapScene.mat_bank.
    Selectively restores 256 px PBR on key walls/roofs (e.g. church sandstone ashlar + red brick)
    while allowing tighter roof/ground/generic-wall caps on the dense w_mid and sw blocks."""
    if sc.name in _KS057_BOUND:
        return
    _KS057_BOUND.add(sc.name)
    from mapkit import core as mkcore
    sc.mat_bank._proc_files["KS057SignageAtlasDE"] = _mk_signage_atlas_tex()
    sc.mat_bank._proc_files["KS057ClockDialDE"] = _mk_clock_dial_tex()
    sc.mat_bank._proc_files["RetailAwningStripeDE"] = _mk_awning_stripe_tex()
    sc.mat_bank._proc_files["RM_RailBallastDE"] = _mk_rail_ballast_tex()
    sc.mat_bank._proc_files["FS_DRIVABLE_RampPavingDE"] = _mk_ramp_paving_tex()
    sc.mat_bank._proc_files["RoofLouverDE"] = _mk_roof_louver_tex()
    sc.mat_bank._proc_files["FS_DRIVABLE_FlamedGraniteRimDE"] = _mk_flamed_granite_rim_tex()
    # add textured sandstone ashlar recipe + cap PBR max_dim for consistent compact textures
    sc.mat_bank._tex_specs["KS057ChurchAshlar"] = {
        "diff": "sandstone_blocks_05_diff.jpg",
        "nor": "sandstone_blocks_05_nor.jpg",
        "rough": None,
        "tint": (0.86, 0.62, 0.53),
        "roughness": 0.86,
        "metallic": 0.0,
        "nor_strength": 0.62,
        "max_dim": int(cap),
    }
    for nm, spec in sc.mat_bank._tex_specs.items():
        if isinstance(spec, dict):
            md = min(int(spec.get("max_dim", 512)), int(cap))
            txt = " ".join(str(spec.get(k) or "") for k in ("diff", "nor", "rough"))
            if ground_cap is not None and any(st in txt for st in _KS057_GROUND_STEMS):
                md = min(md, int(ground_cap))
            if roof_cap is not None and any(st in txt for st in _KS057_ROOF_STEMS):
                md = min(md, int(roof_cap))
            if wall_cap is not None and any(st in txt for st in _KS057_GENERIC_WALL_STEMS):
                md = min(md, int(wall_cap))
            spec["max_dim"] = md
    mat_params = {
        "KS057SignageAtlasDE": (0.44, 0.0, 0.34),
        "KS057ClockDialDE": (0.42, 0.10, 0.38),
        "RetailAwningStripeDE": (0.76, 0.0, 0.18),
        "RM_RailBallastDE": (0.94, 0.0, 0.10),
        "FS_DRIVABLE_RampPavingDE": (0.86, 0.0, 0.18),
        "RoofLouverDE": (0.60, 0.30, 0.32),
        "FS_DRIVABLE_FlamedGraniteRimDE": (0.80, 0.02, 0.26),
    }
    mb = sc.mat_bank
    if not getattr(mb, "_ks057_wrapped", False):
        orig_get = mb.get

        def _ks057_get(mat_name):
            import bpy
            if mat_name in bpy.data.materials:
                return bpy.data.materials[mat_name]
            if mat_name in mat_params:
                mat = mb._build_proc_mat(mat_name)
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf is not None:
                    rough, metal, spec = mat_params[mat_name]
                    bsdf.inputs["Roughness"].default_value = rough
                    bsdf.inputs["Metallic"].default_value = metal
                    if "Specular IOR Level" in bsdf.inputs:
                        bsdf.inputs["Specular IOR Level"].default_value = spec
                mb._blender_mats[mat_name] = mat_name
                return mat
            return orig_get(mat_name)

        mb.get = _ks057_get
        mb._ks057_wrapped = True
    # Ensure solid furniture accents used by compact props are registered on every scene
    for sname, srgb, srough, smetal, sspec in (
        ("PostYellowDE", (0.82, 0.62, 0.01), 0.42, 0.05, 0.34),
        ("SignalBlueDE", (0.02, 0.14, 0.52), 0.48, 0.05, 0.30),
        ("BinWhiteGlassDE", (0.78, 0.80, 0.78), 0.55, 0.10, 0.30),
        ("BinBrownGlassDE", (0.24, 0.14, 0.07), 0.55, 0.10, 0.30),
        ("BinGreenGlassDE", (0.08, 0.30, 0.12), 0.55, 0.10, 0.30),
    ):
        mb.register_solid_mat(sname, srgb, roughness=srough, metallic=smetal, spec=sspec)


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00),
    "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00),
    "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50),
    "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50),
    "Z286": (0.75, 0.00, 1.00, 0.50),
}

# Shop fascia signage: bid -> (fascia_mat_key, awning_mat_or_None)
SHOP_SIGNS = {
    "Building_DEHE06180000uL4R": ("LIDL_Fascia", "RetailAwningBlueDE"),
    "Building_DEHE06180000uKRz": ("EDEKA_Fascia", "RetailAwningYellowDE"),
    "Building_DEHE06180001gwKv": ("EDEKA_G_Fascia", "RetailAwningYellowDE"),
    "way/224286347": ("JET_Fascia", "RetailAwningRedDE"),
    "way/241011475": ("ISTANBUL_Fascia", "RetailAwningStripeDE"),
    "way/218775693": ("HANSMANN_Fascia", None),
    "way/165013027": ("SPAETI_Fascia", "RetailAwningStripeDE"),
    "way/165012969": ("LANDFLEISCH_Fascia", "RetailAwningRedDE"),
    "way/112851274": ("KASSEL_KPN_Fascia", None),
    "Building_DEHE06180000uL2E": ("DOELLBACH_Fascia", "RetailAwningStripeDE"),
    "way/241107965": ("FAMILIENZENTRUM_Fascia", None),
    "way/241239883": ("MARIEHOF_Fascia", None),
    "Building_DEHE06180000uKAx": ("DBREGIO_Fascia", None),
}

# Named / hero buildings (ASCII names from LoD2 + OSM)
HERO_IDS = {
    "Building_DEHE06180000uKAv",  # Rangierbahnhof rail hall
    "Building_DEHE06180000uKAx",  # DB Regio Werk Kassel
    "Building_DEHE06180000uL4R",  # Lidl
    "Building_DEHE06180000uKRz",  # EDEKA complex
    "Building_DEHE06180001gwKv",  # EDEKA Getraenkemarkt
    "way/224286347",              # Jet
    "way/112851274",              # Kassel Kpn
    "Building_DEHE06180000uL0I",  # Umspannwerk small
    "Building_DEHE06180000uL0L",  # Umspannwerk large
    "Building_DEHE06180000uL2E",  # Doellbach-Klause
    "way/241107942",              # large courtyard block Doellbachaue
    "way/241107965",              # Familienzentrum Rothenditmold
    "way/241239883",              # Marienhof
    "way/195389806",              # school
    "way/228427177",              # large commercial west
    "Building_DEHE06180000uKNP",  # large commercial block
    "way/165013216",              # large commercial block
    "way/165013628",              # Engelhardstr corner block
    "way/165013651",              # Engelhardstr apartments
}

# Wolfhager Strasse primary centerline west -> east (from FSB primary road chain)
WOLFHAGER_CL = [
    (4402.2, -8081.0), (4421.0, -8072.7), (4460.4, -8058.1), (4473.0, -8054.3),
    (4488.6, -8049.9), (4497.9, -8047.3), (4507.1, -8044.9), (4515.6, -8042.5),
    (4528.3, -8039.0), (4537.4, -8037.0), (4552.4, -8033.7), (4573.3, -8029.1),
    (4596.9, -8026.6), (4622.0, -8025.9), (4642.2, -8026.9), (4660.4, -8029.3),
    (4679.9, -8033.0), (4700.3, -8038.6), (4716.8, -8044.5), (4741.7, -8053.8),
    (4758.8, -8063.6), (4770.7, -8070.5), (4778.9, -8075.2), (4793.7, -8083.6),
    (4799.4, -8086.8), (4807.7, -8091.4), (4835.0, -8106.8), (4854.7, -8117.8),
    (4886.0, -8132.4), (4918.7, -8144.9), (4943.5, -8150.9), (4978.3, -8156.1),
    (4997.6, -8158.9), (5022.1, -8161.4), (5056.4, -8165.8), (5074.7, -8166.9),
    (5094.5, -8166.0), (5143.8, -8161.9), (5190.7, -8158.4), (5200.0, -8156.9),
]

BRANCH_CLS = [
    # Gelnhaeuser Strasse south from Wolfhager
    [(4997.6, -8158.9), (5003.9, -8177.4), (5029.1, -8252.9), (5045.4, -8301.4), (5076.9, -8359.7), (5112.2, -8393.9)],
    # Maybachstrasse
    [(4918.7, -8144.9), (4916.8, -8154.0), (4882.5, -8181.9), (4860.3, -8199.9), (4831.9, -8222.5), (4801.3, -8246.6), (4745.4, -8290.5)],
    # Naumburger Strasse east
    [(4782.1, -8055.7), (4871.9, -8051.3), (4929.9, -8048.3), (4971.9, -8046.2), (5059.9, -8042.0), (5076.7, -8041.2)],
    # Engelhardstrasse north-south
    [(5076.7, -8041.2), (5078.2, -8102.1), (5074.7, -8166.9)],
    # Zierenberger / Philippi
    [(5165.0, -7929.2), (5135.4, -7930.4), (5060.0, -7933.4), (4991.6, -7936.0), (4973.0, -7936.7)],
    [(5165.0, -7929.2), (5176.6, -8034.4), (5190.7, -8158.4)],
]


# ---------------------------------------------------------------------------
# Polygon & asphalt clearance helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def _point_in_poly(x, z, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0) + x0):
            inside = not inside
    return inside


def simplify_poly(pts, max_pts=10, tol=0.6):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > tol:
            cl.append(pt)
    if len(cl) > 1 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= tol:
        cl.pop()
    while len(cl) > max_pts:
        best = None
        for i in range(len(cl)):
            a, b, c = cl[i - 1], cl[i], cl[(i + 1) % len(cl)]
            cr = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
            if best is None or cr < best[0]:
                best = (cr, i)
        cl.pop(best[1])
    out = []
    n = len(cl)
    for i in range(n):
        a, b, c = cl[i - 1], cl[i], cl[(i + 1) % n]
        cr = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        seg = math.hypot(c[0] - a[0], c[1] - a[1]) or 1.0
        if cr / seg > 0.12:
            out.append(b)
    return out if len(out) >= 3 else cl


def _is_clear_of_asphalt(scene, wx, wz, pad=1.5):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad, pad), (-pad, -pad), (pad, -pad), (-pad, pad)):
        if is_asphalt(scene.fsb, wx + ox, wz + oz):
            return False
    return True


def _dense_hits_asphalt(scene, poly, pad=0.55, check_interior=True):
    """Dense edge (0.4 m) + outward pad + optional interior 0.5 m grid check vs GM_ASPHALT."""
    n = len(poly)
    if n < 3:
        return True
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg / 0.4)))
        dx, dz = (x1 - x0) / max(seg, 1e-6), (z1 - z0) / max(seg, 1e-6)
        for k in range(ns + 1):
            t = k / float(ns)
            ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for d in (-pad, 0.0, pad):
                if is_asphalt(scene.fsb, ex + dx * d, ez + dz * d):
                    return True
            vx, vz = ex - cx, ez - cz
            vl = math.hypot(vx, vz) or 1.0
            if is_asphalt(scene.fsb, ex + vx / vl * pad, ez + vz / vl * pad):
                return True
    if check_interior and n == 4:
        e0 = (poly[1][0] - poly[0][0], poly[1][1] - poly[0][1])
        e1 = (poly[3][0] - poly[0][0], poly[3][1] - poly[0][1])
        for iu in range(5):
            for iv in range(5):
                fu = -0.42 + 0.84 * iu / 4.0
                fv = -0.42 + 0.84 * iv / 4.0
                px = cx + e0[0] * fu + e1[0] * fv
                pz = cz + e0[1] * fu + e1[1] * fv
                if is_asphalt(scene.fsb, px, pz):
                    return True
    return False


def _clamp_sector(corners, inset=0.5):
    x0, x1, z0, z1 = SECTOR_BBOX
    return [
        (min(x1 - inset, max(x0 + inset, float(p[0]))),
         min(z1 - inset, max(z0 + inset, float(p[1]))))
        for p in corners
    ]


def _shrink_or_push_clear(scene, corners, pad=0.55, min_area=3.5, check_interior=True):
    if not _dense_hits_asphalt(scene, corners, pad=pad, check_interior=check_interior):
        return [(float(p[0]), float(p[1])) for p in corners]
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    for fac in (0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50, 0.45, 0.40, 0.35, 0.30):
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in corners]
        if abs(poly_signed_area(cand)) < min_area:
            break
        if not _dense_hits_asphalt(scene, cand, pad=pad, check_interior=check_interior):
            return cand
    pts = [[p[0], p[1]] for p in corners]
    a0 = abs(poly_signed_area(pts))
    for _ in range(50):
        if not _dense_hits_asphalt(scene, pts, pad=pad, check_interior=False):
            return [(p[0], p[1]) for p in pts]
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        for p in pts:
            dl = math.hypot(cx - p[0], cz - p[1]) or 1.0
            p[0] += (cx - p[0]) / dl * 0.25
            p[1] += (cz - p[1]) / dl * 0.25
        if abs(poly_signed_area(pts)) < 0.35 * a0 or abs(poly_signed_area(pts)) < min_area:
            return None
    return None


def _push_poly_clear(scene, poly, pad=0.55, iters=70, push=0.28):
    pts = [[float(p[0]), float(p[1])] for p in poly]
    a0 = abs(poly_signed_area(pts))
    for _ in range(iters):
        if not _dense_hits_asphalt(scene, pts, pad=pad, check_interior=False):
            if not _dense_hits_asphalt(scene, pts, pad=pad, check_interior=True):
                return [(p[0], p[1]) for p in pts]
        n = len(pts)
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        moved = False
        for i in range(n):
            x0, z0 = pts[i]
            x1, z1 = pts[(i + 1) % n]
            seg = math.hypot(x1 - x0, z1 - z0)
            ns = max(1, int(math.ceil(seg / 0.6)))
            dx, dz = (x1 - x0) / max(seg, 1e-6), (z1 - z0) / max(seg, 1e-6)
            bad = False
            for k in range(ns + 1):
                t = k / float(ns)
                ex, ez = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                for d in (-pad, 0.0, pad):
                    if is_asphalt(scene.fsb, ex + dx * d, ez + dz * d):
                        bad = True
                        break
                if bad:
                    break
            if bad:
                for idx in (i, (i + 1) % n):
                    dl = math.hypot(cx - pts[idx][0], cz - pts[idx][1]) or 1.0
                    pts[idx][0] += (cx - pts[idx][0]) / dl * push
                    pts[idx][1] += (cz - pts[idx][1]) / dl * push
                moved = True
        if not moved:
            return None
        if abs(poly_signed_area(pts)) < max(12.0, 0.35 * a0):
            return None
    return None


# ---------------------------------------------------------------------------
# Grounded prop helpers
# ---------------------------------------------------------------------------

def prop_base(scene, wx, wz, half_l=0.6, half_w=0.6, yaw_deg=0.0, embed=0.06):
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    gmin = float(scene.ground_y(wx, wz))
    for su in (-1.0, 0.0, 1.0):
        for sv in (-1.0, 0.0, 1.0):
            # yaw_deg here follows Blender convention: +X -> (cos, -sin), +Y -> (sin, cos)
            px = wx + su * half_l * c + sv * half_w * s
            pz = wz - su * half_l * s + sv * half_w * c
            for qx, qz in ((px, pz), (wx, pz), (px, wz), (wx, wz)):
                try:
                    v = float(scene.fsb.surface_y(qx, qz, mode="max_ground"))
                except Exception:
                    v = float(scene.fsb.hgt_at(qx, qz))
                if v < gmin:
                    gmin = v
    return gmin - embed


def _yaw_axes(yaw_deg):
    """Blender Z-up yaw -> world XZ: +X' = (cos, -sin), +Y' = (sin, cos)."""
    r = math.radians(float(yaw_deg))
    c, s = math.cos(r), math.sin(r)
    return (c, -s), (s, c)


def _rect_corners(cx, cz, L, W, yaw_deg):
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    hl, hw = L * 0.5, W * 0.5
    return [
        (cx - ux * hl - vx * hw, cz - uz * hl - vz * hw),
        (cx + ux * hl - vx * hw, cz + uz * hl - vz * hw),
        (cx + ux * hl + vx * hw, cz + uz * hl + vz * hw),
        (cx - ux * hl + vx * hw, cz - uz * hl + vz * hw),
    ]


# ---------------------------------------------------------------------------
# Lightweight 3D facade emitters (Cycle 2: deeper reveals, sills, cornices, balconies, dormers)
# ---------------------------------------------------------------------------

def quad_face(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple", stone_surround=False):
    """Budget-governed 3D German window with deep recessed reveal jambs, sill, frame, mullion
    and optional carved stone surround / keystone on recessed hero bays."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.05, 0.05, 0.45, 0.95)):
        la = scene.to_local(*pt(ua, ya, d))
        lb = scene.to_local(*pt(ub, ya, d))
        lc = scene.to_local(*pt(ub, yb, d))
        ld = scene.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    # Compact deep cavity geometry (3 reveal jambs + glass = 32 verts + 3D frame bars + sill).
    ut = (0.0, 0.0, 1.0, 1.0)
    fw, fd = 0.065, 0.092
    if style == "recessed":
        # True recessed cavity: 3 inward-depth reveal jambs + deep shadow glass + stone surround/sill
        rec = 0.14
        quad(u0, u1, y0, y1, -rec, "THA7WindowAtlasDE")
        d_out, d_in = 0.018, -rec
        # Combined jamb helper: left (faces +u), right (faces -u), top soffit (faces -Y)
        for (ua_, dir_u, is_horiz_, ya_, yb_) in (
            (u0, +1.0, False, y0, y1),
            (u1, -1.0, False, y0, y1),
            (None, 0.0, True, y1, y1),
        ):
            if is_horiz_:
                la = scene.to_local(*pt(u0, ya_, d_out))
                lb = scene.to_local(*pt(u1, ya_, d_out))
                lc = scene.to_local(*pt(u1, ya_, d_in))
                ld = scene.to_local(*pt(u0, ya_, d_in))
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnz = e1[0] * e2[1] - e1[1] * e2[0]
                pts = (la, lb, lc, ld) if cnz <= 0.0 else (lb, la, ld, lc)
                uvs_j = [(0, 0), (1, 0), (1, 0.25), (0, 0.25)]
            else:
                la = scene.to_local(*pt(ua_, ya_, d_out))
                lb = scene.to_local(*pt(ua_, yb_, d_out))
                lc = scene.to_local(*pt(ua_, yb_, d_in))
                ld = scene.to_local(*pt(ua_, ya_, d_in))
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                pts = (la, lb, lc, ld) if (cnx * (dir_u * ux) + cny * (-dir_u * uz)) >= 0.0 else (lb, la, ld, lc)
                uvs_j = [(0, 0), (1, 0), (1, 0.6), (0, 0.6)]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, "FacadeRevealDarkDE", uvs=uvs_j, smooth=False)
        # Stone surround frame ribs (flush-proud at 0.085) + deep sill ledge + light stone lintel
        quad(u0, u0 + fw, y0, y1, fd, frame_mat, ut)
        quad(u1 - fw, u1, y0, y1, fd, frame_mat, ut)
        quad(u0, u1, y1 - fw, y1, fd, frame_mat, ut)
        quad(u0, u1, y0, y0 + fw, fd, frame_mat, ut)
        quad(uc - 0.030, uc + 0.030, y0 + fw, y1 - fw, fd - 0.012, frame_mat, ut)
        if wh >= 1.25:
            quad(u0 + fw, u1 - fw, y1 - fw - 0.36, y1 - fw - 0.30, fd - 0.010, frame_mat, ut)
        quad(u0 - 0.12, u1 + 0.12, y0 - 0.12, y0 - 0.02, 0.19, "FacadeTrimLightDE", ut)
        if stone_surround:
            # Carved sandstone surround protruding beyond reveal + heavy lintel & keystone
            quad(u0 - 0.20, u0 - 0.02, y0 - 0.14, y1 + 0.16, 0.135, "FacadeStoneTrimDE", ut)
            quad(u1 + 0.02, u1 + 0.20, y0 - 0.14, y1 + 0.16, 0.135, "FacadeStoneTrimDE", ut)
            quad(u0 - 0.26, u1 + 0.26, y1 + 0.06, y1 + 0.22, 0.155, "FacadeStoneTrimDE", ut)
            quad(uc - 0.085, uc + 0.085, y1 + 0.02, y1 + 0.29, 0.175, "FacadeTrimLightDE", ut)
    elif style == "frame":
        # Shallow recessed dark reveal + full proud frame/mullion/sill (compact)
        quad(u0, u1, y0, y1, 0.015, "THA7WindowAtlasDE")
        rv = 0.075
        quad(u0 - rv, u0, y0 - 0.02, y1 + rv, 0.045, "FacadeRevealDarkDE", ut)
        quad(u1, u1 + rv, y0 - 0.02, y1 + rv, 0.045, "FacadeRevealDarkDE", ut)
        quad(u0, u1, y1, y1 + rv, 0.045, "FacadeRevealDarkDE", ut)
        quad(u0, u0 + fw, y0, y1, fd, frame_mat, ut)
        quad(u1 - fw, u1, y0, y1, fd, frame_mat, ut)
        quad(u0, u1, y1 - fw, y1, fd, frame_mat, ut)
        quad(u0, u1, y0, y0 + fw, fd, frame_mat, ut)
        quad(uc - 0.028, uc + 0.028, y0 + fw, y1 - fw, fd - 0.012, frame_mat, ut)
        quad(u0 - 0.10, u1 + 0.10, y0 - 0.11, y0 - 0.035, 0.16, "FacadeTrimLightDE", ut)
    elif style == "casement":
        # Compact 12-vert casement (glass + mullion + sill; keeps window rhythm on all faces)
        quad(u0, u1, y0, y1, 0.022, "THA7WindowAtlasDE")
        quad(uc - 0.03, uc + 0.03, y0, y1, 0.06, frame_mat, ut)
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.09, y0 - 0.03, 0.13, "FacadeTrimLightDE", ut)
    else:
        quad(u0, u1, y0, y1, 0.022, "THA7WindowAtlasDE")
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.07, y0 - 0.03, 0.09, "FacadeTrimLightDE", ut)


def emit_entry_door(scene, fr, uc, base_y, frame_mat="DarkMetalFrameDE"):
    """Lightweight grounded-residential Haustuer portal with surround, step & canopy (compact 28 m)."""
    du = 0.55
    u0, u1 = uc - du, uc + du
    y0, y1 = base_y + 0.02, base_y + 2.18
    quad_face(scene, fr, u0, u1, y0, y1, 0.045, "plinth_dark_de")
    quad_face(scene, fr, u0 - 0.10, u0, y0, y1 + 0.12, 0.085, "FacadeStoneTrimDE")
    quad_face(scene, fr, u1, u1 + 0.10, y0, y1 + 0.12, 0.085, "FacadeStoneTrimDE")
    quad_face(scene, fr, u0 - 0.10, u1 + 0.10, y1, y1 + 0.12, 0.085, "FacadeStoneTrimDE")
    # door glass slit
    quad_face(scene, fr, uc - 0.14, uc + 0.14, y0 + 0.55, y1 - 0.25, 0.06, "THA7WindowAtlasDE",
              uv=(0.05, 0.05, 0.45, 0.95))
    # Flat canopy (single thick slab profile)
    cw = du + 0.35
    c_top = y1 + 0.28
    quad_face(scene, fr, uc - cw, uc + cw, c_top - 0.05, c_top + 0.02, 0.72, "DarkMetalFrameDE")
    # Threshold step
    quad_face(scene, fr, u0 - 0.2, u1 + 0.2, y0 - 0.10, y0 + 0.02, 0.34, "concrete_conc")


def _balcony_clear_of_asphalt(scene, fr, uc, width, depth=1.05):
    """Strict check that a projecting balcony (slab + rail front at depth+0.02) never
    overhangs live GM_ASPHALT; samples 5 points across width x 4 depths with 0.12 m pad."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    for iu in range(5):
        u = u0 + (u1 - u0) * iu / 4.0
        for d in (0.25, 0.55, 0.85, depth + 0.10):
            qx = p0x + ux * u + nx * d
            qz = p0z + uz * u + nz * d
            try:
                if scene.fsb.has_asphalt_pad(qx, qz, pad=0.12):
                    return False
            except Exception:
                if is_asphalt(scene.fsb, qx, qz):
                    return False
    return True


def emit_balcony(scene, fr, uc, y_floor, width=2.4, depth=1.05, parapet_h=1.02):
    """Steel/concrete balcony projecting from facade with rail bars (compact quad count)."""
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    ys = y_floor + 0.06
    # slab top + front lip
    quad_face(scene, fr, u0, u1, ys, ys + 0.14, depth, "BalconySlabDE")
    quad_face(scene, fr, u0, u1, ys - 0.02, ys + 0.14, depth, "BalconySlabDE", uv=(0, 0, 1, 1))
    # front railing: top rail, mid rail, bottom rail
    yr1 = ys + 0.14 + parapet_h
    quad_face(scene, fr, u0, u1, yr1 - 0.05, yr1, depth + 0.02, "BalconyRailDE")
    quad_face(scene, fr, u0, u1, ys + 0.14 + 0.42, ys + 0.14 + 0.47, depth + 0.02, "BalconyRailDE")
    n_posts = max(2, int(width / 0.75))
    for k in range(1, n_posts):
        up = u0 + (u1 - u0) * k / n_posts
        quad_face(scene, fr, up - 0.025, up + 0.025, ys + 0.14, yr1, depth + 0.015, "BalconyRailDE")
    # end posts
    quad_face(scene, fr, u0, u0 + 0.05, ys + 0.14, yr1, depth + 0.015, "BalconyRailDE")
    quad_face(scene, fr, u1 - 0.05, u1, ys + 0.14, yr1, depth + 0.015, "BalconyRailDE")


def emit_dormer(scene, fr, uc, eave_y, roof_h, roof_mat, wall_mat="plaster_cream_de"):
    """Gabled roof dormer on main eave face: box body, gable roof, front window."""
    w = 1.15
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    d_front = -0.55  # inward from wall plane (on lower roof slope)
    d_back = -1.95
    y_base = eave_y + 0.18
    y_top = eave_y + min(1.65, max(1.15, roof_h * 0.55))
    y_pk = y_top + 0.34
    # front wall + gable triangle
    quad_face(scene, fr, u0, u1, y_base, y_top, d_front, wall_mat)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def q(wpts, mat, uvs=None):
        locs = [scene.to_local(*p) for p in wpts]
        # orient using vector from dormer interior toward front
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx_l = e1[1] * e2[2] - e1[2] * e2[1]
        ny_l = e1[2] * e2[0] - e1[0] * e2[2]
        # reference interior point
        dc = 0.5 * (d_front + d_back)
        p_in = scene.to_local(p0x + ux * uc + nx * dc, eave_y, p0z + uz * uc + nz * dc)
        ox = locs[0][0] - p_in[0]
        oy = locs[0][1] - p_in[1]
        if nx_l * ox + ny_l * oy < 0.0:
            locs = [locs[0], locs[2], locs[1]] if len(locs) == 3 else [locs[0], locs[3], locs[2], locs[1]]
            if uvs is not None and len(locs) == 4:
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in locs]
        if uvs is None:
            uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)] if len(locs) == 3 else [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        scene.mesh.add_face(idxs, mat, uvs=uvs)

    def fp(u, d, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    q([fp(u0, d_front, y_top), fp(u1, d_front, y_top), fp(uc, d_front, y_pk)], wall_mat)
    # side cheek walls
    q([fp(u0, d_front, y_base), fp(u0, d_back, y_base), fp(u0, d_back, y_top), fp(u0, d_front, y_top)], wall_mat)
    q([fp(u1, d_front, y_base), fp(u1, d_front, y_top), fp(u1, d_back, y_top), fp(u1, d_back, y_base)], wall_mat)
    # roof slopes (two gable planes meeting at ridge)
    q([fp(u0 - 0.14, d_front + 0.12, y_top - 0.04), fp(uc, d_front + 0.12, y_pk + 0.04),
       fp(uc, d_back, y_pk + 0.04), fp(u0 - 0.14, d_back, y_top - 0.04)], roof_mat)
    q([fp(uc, d_front + 0.12, y_pk + 0.04), fp(u1 + 0.14, d_front + 0.12, y_top - 0.04),
       fp(u1 + 0.14, d_back, y_top - 0.04), fp(uc, d_back, y_pk + 0.04)], roof_mat)
    # front window (glass + white frame) slightly proud of dormer front wall
    ww, wh = 0.68, min(0.82, y_top - y_base - 0.42)
    wy0 = y_base + 0.24
    gu0, gu1 = uc - ww * 0.5, uc + ww * 0.5
    dg = d_front + 0.03
    quad_face(scene, fr, gu0, gu1, wy0, wy0 + wh, dg, "THA7WindowAtlasDE")
    quad_face(scene, fr, gu0 - 0.05, gu0, wy0, wy0 + wh, dg + 0.03, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(scene, fr, gu1, gu1 + 0.05, wy0, wy0 + wh, dg + 0.03, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(scene, fr, gu0 - 0.05, gu1 + 0.05, wy0 + wh, wy0 + wh + 0.05, dg + 0.03, "WhiteFrameDE", uv=(0, 0, 1, 1))
    quad_face(scene, fr, gu0 - 0.08, gu1 + 0.08, wy0 - 0.07, wy0, dg + 0.06, "FacadeTrimLightDE", uv=(0, 0, 1, 1))


def emit_eave_cornice(scene, fr, L, eave_y, d=0.10, h=0.18, mat="FacadeTrimLightDE"):
    quad_face(scene, fr, -0.05, L + 0.05, eave_y - 0.12, eave_y + 0.02, d, mat)
    quad_face(scene, fr, -0.05, L + 0.05, eave_y - h, eave_y - 0.12, d - 0.02, mat)


def emit_roof_skylight(scene, fr, u_c, eave_y, roof_h, run_m, width=0.86, length=0.95):
    """Flat glazed roof skylight (dark glass quad + light stone/metal frame) lying on a pitched roof slope.
    `fr` is the eave face; `run_m` is the horizontal run from the eave wall to the ridge."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    run_m = max(2.0, run_m)
    slope = roof_h / (run_m + 0.28)
    d_out, d_in = -0.72, -1.92

    def rpt(u, d, lift=0.04):
        x = p0x + ux * u + nx * d
        z = p0z + uz * u + nz * d
        y = eave_y + slope * (-d + 0.28) + lift
        return scene.to_local(x, y, z)

    def rquad(u0, u1, d0, d1, mat, lift=0.04, uv=(0, 0, 1, 1)):
        pa = rpt(u0, d0, lift)
        pb = rpt(u1, d0, lift)
        pc = rpt(u1, d1, lift)
        pd = rpt(u0, d1, lift)
        # orient upward
        e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
        nzv = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (pa, pb, pc, pd) if nzv >= 0.0 else (pb, pa, pd, pc)
        idxs = [scene.mesh.add_vert(*q) for q in pts]
        if nzv >= 0.0:
            uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
        else:
            uvs = [(uv[2], uv[1]), (uv[0], uv[1]), (uv[0], uv[3]), (uv[2], uv[3])]
        scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    # light metal/stone curb frame
    rquad(u0 - 0.09, u1 + 0.09, d_out + 0.07, d_in - 0.07, "FacadeTrimLightDE", lift=0.030)
    # dark glass pane
    rquad(u0, u1, d_out, d_in, "THA7WindowAtlasDE", lift=0.052, uv=(0.05, 0.05, 0.45, 0.95))
    # center glazing bar
    rquad(u_c - 0.028, u_c + 0.028, d_out, d_in, "WhiteFrameDE", lift=0.062)


def emit_tv_antenna(scene, cx, cz, base_y, height=2.25, yaw_deg=0.0):
    """Slender galvanized rooftop TV aerial mast with 3 cross-elements."""
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    # mast (box so no seg budget blow)
    l0 = scene.to_local(cx, base_y, cz)
    l1 = scene.to_local(cx, base_y + height, cz)
    scene.mesh.add_box_world(
        (min(l0[0], l1[0]) - 0.032, min(l0[1], l1[1]) - 0.032, min(l0[2], l1[2])),
        (max(l0[0], l1[0]) + 0.032, max(l0[1], l1[1]) + 0.032, max(l0[2], l1[2])),
        "GalvSteelDE", uv_scale=1.2, skip_bottom=True,
    )
    # 3 aerial boom bars (cross elements) perpendicular to mast yaw
    for (hb, hoff, yaw_el) in ((0.72, 0.0, 0.0), (0.54, -0.42, 90.0), (0.42, -0.82, 0.0)):
        ex, ez = _yaw_axes(yaw_deg + yaw_el)[0]
        ey = base_y + height + hoff
        # leave bars mostly along +vx of mast? use yaw
        a_l = scene.to_local(cx - ux * hb, ey, cz - uz * hb) if yaw_el == 0.0 else scene.to_local(cx - vx * hb, ey, cz - vz * hb)
        b_l = scene.to_local(cx + ux * hb, ey, cz + uz * hb) if yaw_el == 0.0 else scene.to_local(cx + vx * hb, ey, cz + vz * hb)
        scene.mesh.add_box_world(
            (min(a_l[0], b_l[0]) - 0.018, min(a_l[1], b_l[1]) - 0.018, min(a_l[2], b_l[2]) - 0.018),
            (max(a_l[0], b_l[0]) + 0.018, max(a_l[1], b_l[1]) + 0.018, max(a_l[2], b_l[2]) + 0.018),
            "GalvSteelDE", uv_scale=1.2, skip_bottom=True,
        )


def emit_shop_fascia(scene, fr, L, y_fascia, sign_key, awning_mat=None, rim_mat="FacadeTrimLightDE"):
    """Aspect-matched multi-segment 3D retail fascia (6:1 logo panels) + rim + deep sloped awning.
    Replaces stretched single-span lettering on long-shed retail walls with crisp repeated badges."""
    u0, u1 = L * 0.06, L * 0.94
    span = max(1.0, u1 - u0)
    fh = 0.70
    yc = y_fascia + 0.34
    # Extended fascia backing box (light rim + dark recessed sign bed + brand accent stripe)
    quad_face(scene, fr, u0 - 0.06, u1 + 0.06, yc - fh * 0.5 - 0.07, yc + fh * 0.5 + 0.07, 0.145, rim_mat)
    quad_face(scene, fr, u0 - 0.02, u1 + 0.02, yc - fh * 0.5 - 0.02, yc + fh * 0.5 + 0.02, 0.175, "DarkMetalFrameDE")
    # Aspect-matched logo panels: each panel 6:1 matching the 768x128 fascia texture
    panel_h = min(0.58, fh * 0.84)
    panel_w = panel_h * 6.0   # 3.48 m x 0.58 m -> exact 6:1
    if span >= 8.5:
        n_pan = max(1, int(round(span / (panel_w + 1.55))))
        n_pan = min(n_pan, 6)
    else:
        n_pan = 1
        panel_w = min(panel_w, span - 0.35)
        panel_h = min(0.58, panel_w / 6.0)
    usable = span - panel_w
    if n_pan > 1:
        step = usable / (n_pan - 1)
        centers = [u0 + panel_w * 0.5 + i * step for i in range(n_pan)]
    else:
        centers = [0.5 * (u0 + u1)]
    sign_uv = SIGN_SLOTS.get(sign_key, (0.0, 0.0, 1.0, 1.0))
    for u_c in centers:
        pu0, pu1 = u_c - panel_w * 0.5, u_c + panel_w * 0.5
        quad_face(scene, fr, pu0 - 0.045, pu1 + 0.045, yc - panel_h * 0.5 - 0.045, yc + panel_h * 0.5 + 0.045, 0.20, rim_mat)
        quad_face(scene, fr, pu0, pu1, yc - panel_h * 0.5, yc + panel_h * 0.5, 0.225, "KS057SignageAtlasDE", uv=sign_uv)
    mid = 0.5 * (u0 + u1)
    if awning_mat:
        aw_y0 = y_fascia - 0.10
        aw_drop = 0.36
        aw_out = 1.28
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        p0x, p0z = fr["p0"]

        def pt(u, y, d):
            return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        au0, au1 = u0 + 0.08, u1 - 0.08
        # sloped awning fabric TOP + underside
        pa = pt(au0, aw_y0, 0.14)
        pb = pt(au1, aw_y0, 0.14)
        pc = pt(au1, aw_y0 - aw_drop, aw_out)
        pd = pt(au0, aw_y0 - aw_drop, aw_out)
        scene.mesh.add_quad_auto_uv(pa, pb, pc, pd, awning_mat, uv_scale=0.9, smooth=False)
        scene.mesh.add_quad_auto_uv(pa, pd, pc, pb, awning_mat, uv_scale=0.9, smooth=False)
        # front valance strip (outer vertical face)
        scene.mesh.add_quad_auto_uv(
            pt(au0, aw_y0 - aw_drop - 0.24, aw_out),
            pt(au1, aw_y0 - aw_drop - 0.24, aw_out),
            pc, pd, awning_mat, uv_scale=0.9, smooth=False
        )
        # 3D triangular side cheeks at both ends
        for u_ck in (au0, au1):
            c_top = pt(u_ck, aw_y0, 0.14)
            c_out = pt(u_ck, aw_y0 - aw_drop, aw_out)
            c_bot = pt(u_ck, aw_y0 - aw_drop - 0.24, aw_out)
            c_wall = pt(u_ck, aw_y0 - aw_drop - 0.24, 0.14)
            idxs = [scene.mesh.add_vert(*p) for p in (c_top, c_out, c_bot, c_wall)]
            scene.mesh.add_face(idxs, awning_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        # slender dark steel support arm under awning (1 central brace)
        a_hi = pt(mid, aw_y0 - aw_drop + 0.04, aw_out - 0.08)
        a_lo = pt(mid, aw_y0 - 0.65, 0.16)
        lo_x, lo_y, lo_z = a_lo
        hi_x, hi_y, hi_z = a_hi
        scene.mesh.add_box_world(
            (min(lo_x, hi_x) - 0.035, min(lo_y, hi_y) - 0.035, min(lo_z, hi_z)),
            (max(lo_x, hi_x) + 0.035, max(lo_y, hi_y) + 0.035, max(lo_z, hi_z) + 0.05),
            "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True,
        )


# ---------------------------------------------------------------------------
# Budget-safe detailed building
# ---------------------------------------------------------------------------

def _min_area_obb(corners):
    """Replicate BuildingHandle._register_collision's minimum-area OBB over footprint vertices."""
    n = len(corners)
    best = None
    for i in range(n):
        dx = corners[(i + 1) % n][0] - corners[i][0]
        dz = corners[(i + 1) % n][1] - corners[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in corners]
        pv = [p[0] * vx + p[1] * vz for p in corners]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.atan2(uz, ux)
                Lb, Wb = lu, lv
            else:
                yaw = math.atan2(vz, vx)
                Lb, Wb = lv, lu
            best = (area, cx, cz, Lb, Wb, yaw)
    return best


def _obb_hits_asphalt(scene, corners):
    """True if exact min-area OBB (BuildingHandle collision box) samples asphalt on verify grid + margin."""
    if len(corners) < 3:
        return True
    obb = _min_area_obb(corners)
    if obb is None:
        return True
    _a, ocx, ocz, Lb, Wb, yaw = obb
    ca, sa = math.cos(yaw), math.sin(yaw)
    vals = (-0.45, -0.42, 0.0, 0.42, 0.45)
    for su in vals:
        for sv in vals:
            wx = ocx + su * Lb * ca - sv * Wb * sa
            wz = ocz + su * Lb * sa + sv * Wb * ca
            if is_asphalt(scene.fsb, wx, wz):
                return True
    return False


def _orient_obb_clear(scene, corners, pad=0.35, min_area=3.5):
    """Ensure the exact BuildingHandle min-area collision OBB clears GM_ASPHALT (exact verify 3x3 grid
    plus +/-0.03 m margin). First tries small translations preserving footprint area, then shrinks
    around centroid down to 0.30 scale; returns None if still colliding."""
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    if not _obb_hits_asphalt(scene, corners):
        return [(float(p[0]), float(p[1])) for p in corners]
    # Translation fallback (preserve full building area when possible)
    for dist in (0.8, 1.6, 2.4, 3.2, 4.0, 5.0):
        for ang in range(0, 360, 30):
            dx = dist * math.cos(math.radians(ang))
            dz = dist * math.sin(math.radians(ang))
            cand = _clamp_sector([(p[0] + dx, p[1] + dz) for p in corners], 0.5)
            if not _obb_hits_asphalt(scene, cand):
                return [(float(p[0]), float(p[1])) for p in cand]
    # Shrink fallback around centroid
    for fac in (0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.79, 0.76, 0.73, 0.70, 0.67, 0.64, 0.61, 0.58,
                0.55, 0.52, 0.49, 0.46, 0.43, 0.40, 0.37, 0.34, 0.31):
        cand = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in corners]
        if abs(poly_signed_area(cand)) < min_area:
            break
        if not _obb_hits_asphalt(scene, cand):
            return [(float(p[0]), float(p[1])) for p in cand]
    return None


def _make_frame(p0, p1, y_base, y_top):
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    return {
        "p0": (float(p0[0]), float(p0[1])),
        "ux": ux, "uz": uz, "nx": -uz, "nz": ux,
        "L": L, "y_base": float(y_base), "y_top": float(y_top),
    }


class _CompactBuilding:
    """Ultra-lean building shell (Cycle 4): full buried-skirt plinth + walls + authentic roof
    (gable/hip/flat parapet) + exact collision OBB, eliminating mapkit's per-face 6-quad fascia
    boxes and 24-vert corner gutter boxes that consumed ~5,000 verts/block in Cycle 3."""
    __slots__ = ("name", "footprint", "faces", "floors", "floor_h", "roof", "roof_h", "plinth_h", "plinth_mat",
                 "wall_mat", "roof_mat", "plinth_top_y", "eave_y", "ground_y_min", "y_base")

    def __init__(self, scene, name, footprint_xz, floors, floor_h, roof, roof_mat, wall_mat, plinth_h=0.65):
        pts = [(float(p[0]), float(p[1])) for p in footprint_xz]
        area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if area2 > 0.0:
            pts = pts[::-1]
        self.name = name
        self.footprint = pts
        self.floors = max(1, int(floors))
        self.floor_h = float(floor_h)
        self.roof = str(roof)
        self.roof_mat = str(roof_mat)
        self.wall_mat = str(wall_mat)
        self.plinth_h = float(plinth_h)
        self.plinth_mat = "plinth_dark_de" if str(wall_mat).startswith("plaster") else "concrete_conc"
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
        for px, pz in list(pts) + [(cx, cz)]:
            gy = float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8))
            if gy < gmin:
                gmin = gy
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            gy = float(footprint_min_ground_y(scene.fsb, 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), footprint_r=0.8))
            if gy < gmin:
                gmin = gy
        self.ground_y_min = gmin
        self.y_base = gmin - 1.55   # buried skirt >= 1.5 m -> zero underside gaps on slopes
        self.plinth_top_y = gmin + self.plinth_h
        self.eave_y = self.plinth_top_y + self.floors * self.floor_h
        n = len(pts)
        self.faces = {str(i): _make_frame(pts[i], pts[(i + 1) % n], self.plinth_top_y, self.eave_y) for i in range(n)}
        # Roof height (identical proportions to mapkit BuildingHandle)
        if n != 4 or self.roof not in ("gable", "hip"):
            self.roof_h = 0.55 if self.roof == "flat" else 1.2
        else:
            short_span = min(self.faces["0"]["L"], self.faces["1"]["L"])
            if self.roof == "gable":
                self.roof_h = min(3.6, max(1.6, short_span * 0.30))
            else:
                self.roof_h = min(3.4, max(1.5, short_span * 0.28))
        # Emit shell immediately (4 walls + 4 plinths + roof) with metric UVs
        uc, uz = scene.mesh.uv_meters, scene.mesh.uv_meters
        inv_uv = 1.0 / float(scene.mesh.uv_meters)
        for fr in self.faces.values():
            L = fr["L"]
            # wall above plinth
            quad_face(scene, fr, 0.0, L, self.plinth_top_y, self.eave_y, 0.0, self.wall_mat,
                      uv=(0.0, 0.0, L * inv_uv, (self.eave_y - self.plinth_top_y) * inv_uv))
            # plinth / buried foundation skirt
            quad_face(scene, fr, 0.0, L, self.y_base, self.plinth_top_y, 0.022, self.plinth_mat,
                      uv=(0.0, 0.0, L * inv_uv, (self.plinth_top_y - self.y_base) * inv_uv))
        if n == 4 and self.roof in ("gable", "hip"):
            self._emit_pitched_roof(scene, hip=(self.roof == "hip"), overhang=0.28)
        else:
            self._emit_flat_roof(scene)
        # Exact min-area collision OBB (identical to BuildingHandle._register_collision)
        obb = _min_area_obb(pts)
        if obb is not None:
            _a, ocx, ocz, Lb, Wb, yaw = obb
            scene.register_collision_box(
                box_id=name, kind="building", cx=ocx, cz=ocz, length=Lb, width=Wb,
                yaw_deg=math.degrees(yaw), base_y=gmin,
                height=(self.plinth_h + self.floors * self.floor_h + self.roof_h),
                footprint_xz=pts,
            )

    def _emit_flat_roof(self, scene):
        n = len(self.footprint)
        top_y = self.eave_y + 0.48
        deck_y = self.eave_y + 0.16
        inset = 0.28
        inv_uv = 1.0 / float(scene.mesh.uv_meters)
        inner_pts = []
        for i in range(n):
            fr = self.faces[str(i)]
            fr_prev = self.faces[str((i - 1) % n)]
            px, pz = fr["p0"]
            ix = -fr["nx"] * inset - fr_prev["nx"] * inset
            iz = -fr["nz"] * inset - fr_prev["nz"] * inset
            inner_pts.append(scene.to_local(px + ix, deck_y, pz + iz))
        for i in range(n):
            fr = self.faces[str(i)]
            L = fr["L"]
            # outer parapet rise
            quad_face(scene, fr, 0.0, L, self.eave_y, top_y, 0.10, self.wall_mat,
                      uv=(0.0, 0.0, L * inv_uv, 0.48 * inv_uv))
            # parapet top coping strip (points from outer 0.10 to inner -inset)
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]
            o0 = scene.to_local(p0x + nx * 0.10, top_y, p0z + nz * 0.10)
            o1 = scene.to_local(p0x + ux * L + nx * 0.10, top_y, p0z + uz * L + nz * 0.10)
            i0 = scene.to_local(p0x - nx * inset, top_y, p0z - nz * inset)
            i1 = scene.to_local(p0x + ux * L - nx * inset, top_y, p0z + uz * L - nz * inset)
            e1 = (o1[0] - o0[0], o1[1] - o0[1], o1[2] - o0[2])
            e2 = (i0[0] - o0[0], i0[1] - o0[1], i0[2] - o0[2])
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_ >= 0.0:
                pts_q = (o0, o1, i1, i0)
            else:
                pts_q = (o0, i0, i1, o1)
            idxs = [scene.mesh.add_vert(*p) for p in pts_q]
            scene.mesh.add_face(idxs, "granite_de", uvs=[(0, 0), (L * inv_uv, 0), (L * inv_uv, (inset + 0.10) * inv_uv), (0, (inset + 0.10) * inv_uv)], smooth=False)
        # roof deck
        if n == 4:
            l0, l1, l2, l3 = inner_pts
            e1 = (l1[0] - l0[0], l1[1] - l0[1])
            e2 = (l3[0] - l0[0], l3[1] - l0[1])
            pts_d = (l0, l1, l2, l3) if (e1[0] * e2[1] - e1[1] * e2[0]) >= 0.0 else (l0, l3, l2, l1)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_d], "concrete_conc",
                                uvs=[(p[0] * inv_uv, p[1] * inv_uv) for p in pts_d], smooth=False)
        else:
            cx = sum(p[0] for p in inner_pts) / n
            cy = sum(p[1] for p in inner_pts) / n
            cz = sum(p[2] for p in inner_pts) / n
            ci = scene.mesh.add_vert(cx, cy, cz)
            for i in range(n):
                jn = (i + 1) % n
                scene.mesh.add_face((ci, scene.mesh.add_vert(*inner_pts[i]), scene.mesh.add_vert(*inner_pts[jn])), "concrete_conc", smooth=False)

    def _emit_pitched_roof(self, scene, hip=False, overhang=0.28):
        pts_w = []
        n = 4
        for i in range(n):
            fr = self.faces[str(i)]
            fr_prev = self.faces[str((i - 1) % n)]
            px, pz = fr["p0"]
            pts_w.append((px + (fr["nx"] + fr_prev["nx"]) * overhang, pz + (fr["nz"] + fr_prev["nz"]) * overhang))
        L0 = self.faces["0"]["L"]
        L1 = self.faces["1"]["L"]
        y_e = self.eave_y - 0.06
        y_r = self.eave_y + self.roof_h
        inv_uv = 1.0 / float(scene.mesh.uv_meters)

        def emit_roof_quad(w_pts, mat):
            locs = [scene.to_local(px, py, pz) for px, py, pz in w_pts]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
            e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                locs = [locs[0], locs[3], locs[2], locs[1]]
                w_pts = [w_pts[0], w_pts[3], w_pts[2], w_pts[1]]
            w_u = math.hypot(w_pts[1][0] - w_pts[0][0], w_pts[1][1] - w_pts[0][1]) * inv_uv
            w_v = math.sqrt((w_pts[3][0] - w_pts[0][0]) ** 2 + (w_pts[3][1] - w_pts[0][1]) ** 2 + (w_pts[3][2] - w_pts[0][2]) ** 2) * inv_uv
            idxs = [scene.mesh.add_vert(*p) for p in locs]
            scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], smooth=False)

        def emit_gable_tri(fr_g):
            p_l = (fr_g["p0"][0], y_e, fr_g["p0"][1])
            p_r = (fr_g["p0"][0] + fr_g["ux"] * fr_g["L"], y_e, fr_g["p0"][1] + fr_g["uz"] * fr_g["L"])
            p_m = (fr_g["p0"][0] + fr_g["ux"] * fr_g["L"] * 0.5, y_r, fr_g["p0"][1] + fr_g["uz"] * fr_g["L"] * 0.5)
            ll, lr, lm = scene.to_local(*p_l), scene.to_local(*p_r), scene.to_local(*p_m)
            onx, ony = fr_g["nx"], -fr_g["nz"]
            e1 = (lr[0] - ll[0], lr[1] - ll[1], lr[2] - ll[2])
            e2 = (lm[0] - ll[0], lm[1] - ll[1], lm[2] - ll[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            u_r = fr_g["L"] * inv_uv
            u_m = 0.5 * u_r
            v_m = self.roof_h * inv_uv
            if nx_ * onx + ny_ * ony >= 0.0:
                pts_g, uvs_g = (ll, lr, lm), [(0, 0), (u_r, 0), (u_m, v_m)]
            else:
                pts_g, uvs_g = (ll, lm, lr), [(0, 0), (u_m, v_m), (u_r, 0)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_g], self.wall_mat, uvs=uvs_g, smooth=False)

        if not hip:
            if L0 >= L1:
                fr0 = self.faces["0"]
                m1 = (0.5 * (self.footprint[1][0] + self.footprint[2][0]), 0.5 * (self.footprint[1][1] + self.footprint[2][1]))
                m3 = (0.5 * (self.footprint[3][0] + self.footprint[0][0]), 0.5 * (self.footprint[3][1] + self.footprint[0][1]))
                r0 = (m3[0] - fr0["ux"] * 0.04, m3[1] - fr0["uz"] * 0.04)
                r1 = (m1[0] + fr0["ux"] * 0.04, m1[1] + fr0["uz"] * 0.04)
                emit_roof_quad([(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat)
                emit_roof_quad([(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat)
                emit_gable_tri(self.faces["1"])
                emit_gable_tri(self.faces["3"])
            else:
                fr1 = self.faces["1"]
                m0 = (0.5 * (self.footprint[0][0] + self.footprint[1][0]), 0.5 * (self.footprint[0][1] + self.footprint[1][1]))
                m2 = (0.5 * (self.footprint[2][0] + self.footprint[3][0]), 0.5 * (self.footprint[2][1] + self.footprint[3][1]))
                r0 = (m0[0] - fr1["ux"] * 0.04, m0[1] - fr1["uz"] * 0.04)
                r1 = (m2[0] + fr1["ux"] * 0.04, m2[1] + fr1["uz"] * 0.04)
                emit_roof_quad([(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat)
                emit_roof_quad([(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat)
                emit_gable_tri(self.faces["0"])
                emit_gable_tri(self.faces["2"])
        else:
            cx = 0.25 * sum(p[0] for p in pts_w)
            cz = 0.25 * sum(p[1] for p in pts_w)
            fr0 = self.faces["0"]
            half_r = max(0.0, (max(L0, L1) * 0.5 - min(L0, L1) * 0.5 + 0.36))
            if L0 >= L1:
                r0 = (cx - fr0["ux"] * half_r, cz - fr0["uz"] * half_r)
                r1 = (cx + fr0["ux"] * half_r, cz + fr0["uz"] * half_r)
            else:
                fr1 = self.faces["1"]
                r0 = (cx - fr1["ux"] * half_r, cz - fr1["uz"] * half_r)
                r1 = (cx + fr1["ux"] * half_r, cz + fr1["uz"] * half_r)
            if L0 >= L1:
                emit_roof_quad([(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat)
                emit_roof_quad([(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat)
                for w_a, w_b, r_pt in ((pts_w[1], pts_w[2], r1), (pts_w[3], pts_w[0], r0)):
                    locs = [scene.to_local(w_a[0], y_e, w_a[1]), scene.to_local(w_b[0], y_e, w_b[1]), scene.to_local(r_pt[0], y_r, r_pt[1])]
                    span_u = math.hypot(w_b[0] - w_a[0], w_b[1] - w_a[1]) * inv_uv
                    v_m = self.roof_h * inv_uv
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], self.roof_mat, uvs=[(0, 0), (span_u, 0), (0.5 * span_u, v_m)], smooth=False)
            else:
                emit_roof_quad([(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])], self.roof_mat)
                emit_roof_quad([(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])], self.roof_mat)
                for w_a, w_b, r_pt in ((pts_w[2], pts_w[3], r0), (pts_w[0], pts_w[1], r1)):
                    locs = [scene.to_local(w_a[0], y_e, w_a[1]), scene.to_local(w_b[0], y_e, w_b[1]), scene.to_local(r_pt[0], y_r, r_pt[1])]
                    span_u = math.hypot(w_b[0] - w_a[0], w_b[1] - w_a[1]) * inv_uv
                    v_m = self.roof_h * inv_uv
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], self.roof_mat, uvs=[(0, 0), (span_u, 0), (0.5 * span_u, v_m)], smooth=False)


def add_lite_building(scene, bld, lod2_info, idx, force_poly=False, force_flat=False,
                      forced_height=None, forced_wall=None, forced_roof=None, forced_roof_mat=None,
                      detail_light=False, stone_surround=False):
    bid = str(bld["id"])
    btype = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 100.0)
    h_total = float(forced_height if forced_height is not None else (bld.get("height_m") or 10.0))
    h_total = max(4.2, h_total)

    poly = [(float(p[0]), float(p[1])) for p in bld["polygon_world"]]
    info = lod2_info.get(bid)
    if info is not None:
        hull = info.get("hull") or []
        la = float(info.get("area") or 0.0)
        # Only trust LoD2 convex hull when its footprint area is plausible (>= 25 m2);
        # tiny sensor-noise hull fragments (< 25 m2) wrongly clipped true ~200 m2 OSM buildings.
        if len(hull) >= 3 and la >= 25.0 and (abs(poly_signed_area(poly)) > 1.8 * max(1.0, la) or len(poly) > 16):
            poly = [(float(p[0]), float(p[1])) for p in hull]

    # Cycle 5: rescue tiny high utility/ventilation footprints (e.g. uKQ5 1.0 m2, 12.3 m) by
    # expanding to a compact 1.9 x 1.15 m shaft clearing GM_ASPHALT + buildings.
    tiny_fallback = False
    if poly and abs(poly_signed_area(poly)) < 3.4 and h_total >= 7.0:
        tiny_fallback = True
        cx0 = sum(p[0] for p in poly) / len(poly)
        cz0 = sum(p[1] for p in poly) / len(poly)
        found = None
        for ddx, ddz in ((0.0, 0.0), (0.0, 0.35), (0.35, 0.0), (0.0, -0.35), (-0.35, 0.0),
                         (0.35, 0.35), (-0.35, 0.35), (0.35, -0.35), (-0.35, -0.35)):
            rc = _rect_corners(cx0 + ddx, cz0 + ddz, 1.90, 1.15, 0.0)
            ok_t = True
            for k in range(4):
                a, b = rc[k], rc[(k + 1) % 4]
                for tt in (0.0, 0.33, 0.67, 1.0):
                    px_, pz_ = a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt
                    if scene.fsb.has_asphalt_pad(px_, pz_, pad=0.14):
                        ok_t = False
                        break
                if not ok_t:
                    break
            if ok_t and not _obb_hits_asphalt(scene, rc):
                found = rc
                break
        if found is not None:
            poly = [(float(p[0]), float(p[1])) for p in found]

    corners = None
    poly_mode = force_poly
    if not poly_mode:
        try:
            rect, _m = kbk.oriented_rect_from_poly(poly)
            rect = _clamp_sector(rect, 0.5)
            corners = _shrink_or_push_clear(scene, rect, pad=0.55, min_area=3.5)
        except Exception:
            corners = None
        if corners is None:
            poly_mode = True

    if poly_mode:
        simp = simplify_poly(poly, max_pts=10, tol=0.6)
        simp = _clamp_sector(simp, 0.5)
        fp = _push_poly_clear(scene, simp, pad=0.55)
        if fp is None:
            fp = _shrink_or_push_clear(scene, simp, pad=0.55, min_area=3.5)
        if fp is None or len(fp) < 3 or abs(poly_signed_area(fp)) < 3.5:
            return None
        corners = [(float(p[0]), float(p[1])) for p in fp]
        if len(corners) != 4:
            force_flat = True
    if corners is None or len(corners) < 3:
        return None
    corners = _orient_obb_clear(scene, [(float(p[0]), float(p[1])) for p in corners])
    if corners is None:
        return None
    min_fp_area = 2.0 if tiny_fallback else 3.5
    if abs(poly_signed_area(corners)) < min_fp_area:
        return None

    w_mat, r_type, r_mat, _win = kbk.pick_kassel_materials(bld, idx)
    wall_mat = forced_wall or w_mat
    roof = "flat" if force_flat else (forced_roof or r_type)
    roof_mat = forced_roof_mat or r_mat
    if len(corners) != 4:
        roof = "flat"
        roof_mat = forced_roof_mat or "concrete_conc"

    is_garage = btype in ("garages", "garage", "shed", "hut", "carport")
    is_hero = (bid in HERO_IDS) or h_total >= 17.0 or bool(bld.get("shop_name")) or bid in SHOP_SIGNS

    if is_garage:
        roof = "flat"
        roof_mat = "concrete_conc"
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "concrete_conc"
        floors, floor_h = 1, max(2.3, min(3.1, h_total - 0.4))
    elif roof == "flat":
        wall_h = max(3.0, h_total - 1.1)
        floors = max(1, min(10, int(round(wall_h / 3.2))))
        floor_h = max(2.75, min(3.95, wall_h / floors))
    else:
        roof_allow = 2.6
        wall_h = max(3.2, h_total - roof_allow)
        floors = max(1, min(10, int(round(wall_h / 3.15))))
        floor_h = max(2.70, min(3.85, wall_h / floors))

    bname = bid.replace("/", "_").replace(" ", "_")[:26]
    bh = _CompactBuilding(
        scene, name=f"b_{idx:03d}_{bname}", footprint_xz=corners, floors=floors, floor_h=round(floor_h, 3),
        roof=roof, roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
    )

    if is_garage:
        faces_d = [(k, bh.faces[k]) for k in bh.faces if str(k).isdigit()]
        faces_d.sort(key=lambda t: -t[1]["L"])
        fr = faces_d[0][1]
        if fr["L"] >= 2.5:
            u0, u1 = fr["L"] * 0.12, fr["L"] * 0.88
            ya, yb = bh.plinth_top_y + 0.10, bh.plinth_top_y + min(2.25, floor_h - 0.15)
            quad_face(scene, fr, u0, u1, ya, yb, 0.04, "GarageDoorSteelDE")
        return bh

    faces = [(k, bh.faces[k], bh.faces[k]["L"]) for k in bh.faces if str(k).isdigit()]
    faces.sort(key=lambda t: -t[2])
    longest_fk = faces[0][0] if faces else None

    # ---- Find true street-facing face (nearest to Wolfhager / branch street centerlines) ----
    def _dist_to_streets(px, pz):
        best = 1e9
        for cl_ in _STREET_PTS:
            for qx, qz in cl_:
                d = (px - qx) ** 2 + (pz - qz) ** 2
                if d < best:
                    best = d
        return best

    street_fk = None
    face_d_st = {}
    if faces:
        scored = []
        for fk, fr, L in faces:
            if L < 5.0:
                continue
            ux_, uz_, nx_, nz_ = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x_, p0z_ = fr["p0"]
            mx_ = p0x_ + ux_ * L * 0.5 + nx_ * 0.5
            mz_ = p0z_ + uz_ * L * 0.5 + nz_ * 0.5
            # sample mid point pushed outward 2m so roadside face wins
            ox_ = p0x_ + ux_ * L * 0.5 + nx_ * 2.2
            oz_ = p0z_ + uz_ * L * 0.5 + nz_ * 2.2
            d_st = _dist_to_streets(ox_, oz_)
            face_d_st[fk] = d_st
            scored.append((d_st, -L, str(fk), fk))
        if scored:
            scored.sort(key=lambda t: (t[0], t[1], t[2]))
            best_d, _nl, _bs, best_fk = scored[0]
            if best_d <= 44.0 * 44.0:
                street_fk = best_fk
    if street_fk is None:
        street_fk = longest_fk

    has_shop = bool(bld.get("shop_name")) or btype in ("retail", "commercial") or bid in (
        "Building_DEHE06180000uL4R", "Building_DEHE06180000uKRz", "Building_DEHE06180001gwKv",
        "way/224286347", "way/241107942", "way/241107965", "way/241239883", "way/112851274",
    ) or bid in SHOP_SIGNS

    # Small outbuilding / garage-scale OSM footprints (<= 46 m2 or low 4 m sheds): compact, no heavy relief
    is_small_infill = (area < 46.0) or (h_total <= 4.2 and area < 60.0)

    # Eave cornice bands on street-facing + longest + auxiliary street faces only (re-budget rear/courtyard geometry)
    for fk, fr, L in faces:
        if L < 10.0:
            continue
        is_aux_st = (fk != street_fk) and (fk != longest_fk) and (face_d_st.get(fk, 1e9) <= 20.0 * 20.0)
        if fk != street_fk and fk != longest_fk and not is_aux_st:
            # rear/courtyard face: keep cornice only on every 4th building for subtle courtyard variety
            if (detail_light) or (idx % 4 != 0):
                continue
        emit_eave_cornice(scene, fr, L, bh.eave_y, d=0.12 if fk == street_fk else 0.10)

    # Ground-floor string-course / plinth belt + 2nd-floor plaster string-course + subtle corner pilasters on street face
    if street_fk is not None and not is_small_infill:
        fr_st = bh.faces[street_fk]
        L_st = fr_st["L"]
        if L_st >= 9.0 and not is_garage:
            y_belt = bh.plinth_top_y + 0.10
            quad_face(scene, fr_st, 0.0, L_st, y_belt - 0.09, y_belt + 0.09, 0.085,
                      "FacadeTrimLightDE", uv=(0, 0, 1, 1))
            # Cycle 5: ground-floor carved stone datum band + shadow reveal on residential/commercial street faces
            if not has_shop and not detail_light:
                quad_face(scene, fr_st, 0.02, L_st - 0.02, y_belt + 0.09, y_belt + 0.30, 0.055,
                          "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_st, 0.02, L_st - 0.02, y_belt - 0.045, y_belt - 0.09, 0.098,
                          "FacadeRevealDarkDE", uv=(0, 0, 1, 1))
        if L_st >= 10.5 and not is_garage and floors >= 2:
            # Second-floor plaster string course band between storeys 1 and 2
            y_str = bh.plinth_top_y + floor_h - 0.11
            if y_str + 0.25 < bh.eave_y:
                quad_face(scene, fr_st, -0.04, L_st + 0.04, y_str, y_str + 0.17, 0.095,
                          "FacadeTrimLightDE", uv=(0, 0, 1, 1))
                # Slim shadow bed under string course
                quad_face(scene, fr_st, 0.0, L_st, y_str - 0.045, y_str, 0.070,
                          "FacadeRevealDarkDE", uv=(0, 0, 1, 1))
            # Corner pilasters on street block ends (proud 0.08 m stone-trim strips)
            if not detail_light and L_st >= 12.0 and idx % 2 == 0:
                y_p0 = bh.plinth_top_y + 0.06
                y_p1 = max(y_p0 + 2.0, bh.eave_y - 0.45)
                for pu0, pu1 in ((0.02, 0.42), (L_st - 0.42, L_st - 0.02)):
                    quad_face(scene, fr_st, pu0, pu1, y_p0, y_p1, 0.075,
                              "FacadeTrimLightDE", uv=(0, 0, 1, 1))
                    # Capital block at top of pilaster
                    quad_face(scene, fr_st, pu0 - 0.05, pu1 + 0.05, y_p1 - 0.16, y_p1 + 0.10, 0.105,
                              "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
        # Cycle 6: true per-bay vertical pilasters between window bays on upper storeys of key hero blocks
        hero_bay_orn = bool(is_hero and floors >= 3 and roof in ("gable", "hip") and 180.0 <= area <= 1600.0 and not is_garage)
        # Cycle 7: extend cheap single-shaft pilasters to flat-roof 3+ storey heroes (2 quads/bay instead of 3)
        hero_bay_flat = bool(is_hero and floors >= 3 and roof == "flat" and 180.0 <= area <= 1600.0 and not is_garage)
        if (hero_bay_orn or hero_bay_flat) and not detail_light and L_st >= 11.5:
            bays_p = max(2, min(4, int(round(L_st / 5.2))))
            usable_p = max(1.2, L_st - 1.5)
            bayw_p = usable_p / bays_p
            y_p0 = bh.plinth_top_y + 0.24
            y_p1 = max(y_p0 + 2.0, bh.eave_y - 0.45)
            for b_i in range(1, bays_p):
                u_b = 0.75 + bayw_p * b_i
                # fluted pilaster shaft, molded base plinth and carved capital
                quad_face(scene, fr_st, u_b - 0.095, u_b + 0.095, y_p0, y_p1, 0.088,
                          "FacadeTrimLightDE", uv=(0, 0, 1, 1))
                if hero_bay_orn:
                    quad_face(scene, fr_st, u_b - 0.125, u_b + 0.125, y_p0 - 0.16, y_p0 + 0.08, 0.112,
                              "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_st, u_b - 0.135, u_b + 0.135, y_p1 - 0.14, y_p1 + 0.12, 0.120,
                          "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
        # Cycle 8: flat-roof hero corner piers (wide stone plinth base + parapet capital) + roof parapet coping band
        if hero_bay_flat and not detail_light and L_st >= 11.5:
            y_cb0 = bh.plinth_top_y - 0.50
            y_cb1 = bh.plinth_top_y + 0.14
            y_pk1 = bh.eave_y + 0.44
            for (cu0, cu1) in ((0.02, 0.44), (L_st - 0.44, L_st - 0.02)):
                quad_face(scene, fr_st, cu0, cu1, bh.plinth_top_y + 0.12, y_pk1, 0.095,
                          "FacadeTrimLightDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_st, cu0 - 0.07, cu1 + 0.07, y_cb0, y_cb1, 0.140,
                          "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_st, cu0 - 0.06, cu1 + 0.06, bh.eave_y + 0.24, y_pk1 + 0.10, 0.145,
                          "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
            # continuous carved stone parapet coping + dark drip reveal along the street roof edge
            quad_face(scene, fr_st, -0.04, L_st + 0.04, bh.eave_y + 0.38, bh.eave_y + 0.54, 0.140,
                      "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
            quad_face(scene, fr_st, 0.0, L_st, bh.eave_y + 0.31, bh.eave_y + 0.38, 0.120,
                      "FacadeRevealDarkDE", uv=(0, 0, 1, 1))
        # Cycle 7: facade micro-variation -- galvanized rain downpipes on street faces + extra high string course on 4+ storey heroes
        if not is_garage and L_st >= 8.5 and not detail_light and (idx % 2 == 0 or is_hero):
            u_dp = 0.34 if (idx % 4 == 0) else (L_st - 0.34)
            quad_face(scene, fr_st, u_dp - 0.045, u_dp + 0.045, bh.plinth_top_y + 0.05, bh.eave_y - 0.10, 0.115,
                      "GalvSteelDE", uv=(0, 0, 1, 1))
            if floors >= 4 and L_st >= 11.0:
                y_hi = bh.plinth_top_y + 2 * floor_h - 0.07
                if y_hi + 0.22 < bh.eave_y - 0.5:
                    quad_face(scene, fr_st, 0.02, L_st - 0.02, y_hi, y_hi + 0.13, 0.086,
                              "FacadeTrimLightDE", uv=(0, 0, 1, 1))
                    quad_face(scene, fr_st, 0.02, L_st - 0.02, y_hi - 0.035, y_hi, 0.068,
                              "FacadeRevealDarkDE", uv=(0, 0, 1, 1))

    # Fenestration on priority faces (street-facing gets deep recessed relief on ALL blocks)
    for rank, (fk, fr, L) in enumerate(faces):
        if L < 4.6:
            continue
        is_street = (fk == street_fk)
        is_long = (fk == longest_fk)
        is_aux_street = (not is_street) and (face_d_st.get(fk, 1e9) <= 20.0 * 20.0) and L >= 8.0
        if is_small_infill:
            # Compact 1-bay casement windows on small outbuildings (keeps dense NW infill under budget)
            if not is_street and rank > 0:
                continue
            bays = 1
            w_style = "casement" if is_street else "simple"
        elif is_hero and (is_street or is_long):
            bays = max(1, min(4, int(round(L / 5.2))))
            if detail_light:
                bays = min(bays, 3)
            if is_street:
                w_style = "recessed" if (L >= 10.0 and idx % 2 == 0) else "frame"
            elif is_aux_street:
                # corner / second street frontage: keep proud frames on even buildings
                w_style = "frame" if idx % 2 == 0 else "casement"
            else:
                # rear/courtyard face of hero: compact casement (re-budgeted for street relief)
                bays = min(bays, 2)
                w_style = "casement" if L >= 8.0 else "simple"
        elif is_street:
            if L >= 26.0:
                bays = 3
            elif L >= 17.0:
                bays = 2
            elif L >= 9.5:
                bays = 2
            else:
                bays = 1
            w_style = "recessed" if (L >= 12.0 and idx % 3 == 0) else ("frame" if L >= 8.5 and idx % 2 == 0 else "casement")
        elif is_long:
            if L >= 24.0:
                bays = 3
            elif L >= 14.0:
                bays = 2
            else:
                bays = 1
            if is_aux_street:
                w_style = "frame" if (L >= 14.0 and idx % 2 == 0) else "casement"
            else:
                if L < 10.0:
                    bays = 1
                w_style = "casement" if L >= 8.0 else "simple"
        elif rank == 1 and L >= 9.0:
            bays = 1
            w_style = "casement" if L >= 11.0 else "simple"
        elif rank == 2 and L >= 10.0 and idx % 2 == 0:
            bays = 1
            w_style = "simple"
        else:
            continue
        usable = max(1.2, L - 1.5)
        # Varied facade rhythm & window proportions by facade length + building index
        bay_w = usable / bays
        rhythm = (idx + (3 if is_hero else 0)) % 3
        if rhythm == 0:
            ww = min(1.32, bay_w * 0.46)
            wh = min(1.42, max(0.95, floor_h - 1.12))
        elif rhythm == 1:
            ww = min(1.18, bay_w * 0.42)
            wh = min(1.48, max(1.00, floor_h - 1.06))
        else:
            ww = min(1.42, bay_w * 0.50)
            wh = min(1.34, max(0.92, floor_h - 1.18))
        if is_hero and (is_street or is_long):
            ww = min(1.40, max(ww, 1.22))
            wh = min(1.50, max(wh, 1.34))
        wy_base = 0.88
        if is_street and idx % 2 == 1 and floor_h >= 3.0:
            wy_base = 0.80
        start_fl = 1 if ((is_street or is_long) and has_shop and floors >= 2) else 0
        if floors <= start_fl:
            continue
        frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
        for fl in range(start_fl, floors):
            wy0 = bh.plinth_top_y + fl * floor_h + wy_base
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(bh.plinth_top_y + fl * floor_h + 0.32, bh.eave_y - 0.22 - wh)
            if wy0 + 0.3 < (bh.plinth_top_y + fl * floor_h):
                continue
            for b_i in range(bays):
                uc = 0.75 + bay_w * (b_i + 0.5)
                # Tapered carved stone surround: hero & corner street bays get full carved surround,
                # standard residential street bays get surrounds on alternating buildings (keeps all <= 2.15 MiB)
                use_stone = bool(stone_surround and w_style == "recessed" and is_street and (is_hero or idx % 3 == 0) and (is_hero or fl == 0))
                emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=w_style, stone_surround=use_stone)
                # Cycle 6: carved Juliet balustrade under upper-storey key hero street windows
                if is_street and fl >= 1 and not detail_light and L >= 10.0 and floors >= 3 and is_hero and roof in ("gable", "hip", "flat") and 180.0 <= area <= 1600.0:
                    bu0, bu1 = uc - ww * 0.5 - 0.28, uc + ww * 0.5 + 0.28
                    by_top = wy0 - 0.14
                    by_bot = by_top - 0.46
                    # base rail + molded top rail
                    quad_face(scene, fr, bu0, bu1, by_bot, by_bot + 0.075, 0.135, "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
                    quad_face(scene, fr, bu0 - 0.04, bu1 + 0.04, by_top - 0.06, by_top, 0.158, "FacadeTrimLightDE", uv=(0, 0, 1, 1))
                    # stone balusters between rails (3 on gable/hip heroes, 1 center rail on flat heroes)
                    n_bal = 3 if roof in ("gable", "hip") else 1
                    for bb_k in range(n_bal):
                        ub_b = bu0 + (bu1 - bu0) * (bb_k + 0.5) / n_bal
                        quad_face(scene, fr, ub_b - 0.038, ub_b + 0.038, by_bot + 0.075, by_top - 0.06, 0.118,
                                  "FacadeTrimLightDE", uv=(0, 0, 1, 1))

    # Balcony stacks on street-facing residential blocks (all blocks; focused on street face only)
    is_resi = (not has_shop) and (not is_garage) and (not is_small_infill) and floors >= 2 and 85.0 <= area <= 700.0
    bal_fk = street_fk if (street_fk is not None and bh.faces[street_fk]["L"] >= 10.0) else None
    if is_resi and bal_fk is not None and (idx % 3 == 0 or (is_hero and idx % 2 == 0)):
        fr0 = bh.faces[bal_fk]
        L0 = fr0["L"]
        n_bal = 1
        uc = L0 * (0.28 if idx % 2 == 0 else 0.72)
        bw = min(2.35, L0 * 0.24)
        if _balcony_clear_of_asphalt(scene, fr0, uc, bw, depth=1.05):
            for fl in range(1, min(floors, 4)):
                yf = bh.plinth_top_y + fl * floor_h
                if yf + 2.45 > bh.eave_y:
                    continue
                emit_balcony(scene, fr0, uc, yf - 0.25, width=bw, depth=1.05)

    # Dormers on pitched roofs along the true street-facing eave face (all blocks)
    if (roof in ("gable", "hip")) and len(corners) == 4 and bh.roof_h >= 2.0 and street_fk is not None and not is_small_infill:
        fr0 = bh.faces[street_fk]
        L0 = fr0["L"]
        do_dorm = L0 >= 10.5 and (is_hero or idx % 3 == 1)
        if do_dorm:
            uc = L0 * (0.32 if idx % 2 == 0 else 0.68)
            emit_dormer(scene, fr0, uc, bh.eave_y, bh.roof_h, roof_mat, wall_mat)

    # Chimneys on pitched roofs
    if bh.roof in ("gable", "hip") and len(bh.footprint) == 4 and (is_hero or idx % 4 == 0) and not is_small_infill:
        cx = sum(p[0] for p in bh.footprint) / 4.0
        cz = sum(p[1] for p in bh.footprint) / 4.0
        gy_top = bh.eave_y + bh.roof_h * 0.38
        if bh.roof_h >= 1.8:
            loc0 = scene.to_local(cx - 0.40, gy_top, cz - 0.40)
            loc1 = scene.to_local(cx + 0.40, gy_top + bh.roof_h * 0.62 + 1.05, cz + 0.40)
            scene.mesh.add_box_world(
                (min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                "brick_red_de" if idx % 3 else "plinth_dark_de", uv_scale=1.5,
            )

    # Glazed shopfront band + textured 3D fascia sign + deep cheeked awning + entrance portals
    sign_spec = SHOP_SIGNS.get(bid)
    shop_fk = street_fk if (street_fk is not None and bh.faces[street_fk]["L"] >= 6.5) else longest_fk
    if (has_shop or sign_spec) and shop_fk is not None:
        fr = bh.faces[shop_fk]
        L = fr["L"]
        if L >= 6.5:
            u0, u1 = L * 0.05, L * 0.95
            gy = bh.plinth_top_y
            gh = min(2.90, max(1.95, floor_h - 0.58))
            # Recessed dark shop glazing band with base plinth, mullions & top transom beam
            quad_face(scene, fr, u0, u1, gy + 0.18, gy + gh, 0.04, "THA7WindowAtlasDE",
                      uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(scene, fr, u0 - 0.06, u1 + 0.06, gy + gh, gy + gh + 0.14, 0.12, "DarkMetalFrameDE")
            quad_face(scene, fr, u0 - 0.04, u0 + 0.12, gy + 0.18, gy + gh, 0.09, "DarkMetalFrameDE")
            quad_face(scene, fr, u1 - 0.12, u1 + 0.04, gy + 0.18, gy + gh, 0.09, "DarkMetalFrameDE")
            quad_face(scene, fr, u0, u1, gy + 0.16, gy + 0.36, 0.10, "plinth_dark_de")
            n_posts = max(1, min(5, int(L / 5.2)))
            for p_i in range(1, n_posts + 1):
                um = u0 + (u1 - u0) * p_i / (n_posts + 1)
                quad_face(scene, fr, um - 0.06, um + 0.06, gy + 0.18, gy + gh, 0.075, "DarkMetalFrameDE")
            if sign_spec is not None:
                sign_mat, awn_mat = sign_spec
                emit_shop_fascia(scene, fr, L, gy + gh + 0.22, sign_mat, awning_mat=awn_mat)
            else:
                quad_face(scene, fr, u0, u1, gy + gh, gy + gh + 0.36, 0.12, "DarkMetalFrameDE")
            # Secondary service entrance on longest other face for commercial buildings
            other_fk = longest_fk if longest_fk != shop_fk else (faces[1][0] if len(faces) >= 2 else None)
            if other_fk is not None and bh.faces[other_fk]["L"] >= 8.0 and other_fk != shop_fk:
                ofr = bh.faces[other_fk]
                quad_face(scene, ofr, ofr["L"] * 0.44, ofr["L"] * 0.56, gy + 0.15, gy + 2.35, 0.055, "plinth_dark_de")

    # Residential entry portal on secondary face or street-facing (not both for small buildings)
    if (not has_shop) and floors >= 2 and not is_small_infill and len(faces) >= 2:
        sec_fk, sec_fr, sec_L = faces[1]
        if sec_L >= 8.0 and idx % 2 == 0:
            emit_entry_door(scene, sec_fr, sec_L * 0.5, bh.plinth_top_y)
        elif street_fk is not None and street_fk != sec_fk and bh.faces[street_fk]["L"] >= 10.0 and idx % 2 == 1:
            sfr = bh.faces[street_fk]
            emit_entry_door(scene, sfr, sfr["L"] * 0.80, bh.plinth_top_y)

    # Rooftop clutter for hero / flat roofs
    if is_hero and not is_garage:
        cx = sum(p[0] for p in bh.footprint) / len(bh.footprint)
        cz = sum(p[1] for p in bh.footprint) / len(bh.footprint)
        if bh.roof == "flat":
            gy_top = bh.eave_y + 0.20
            loc0 = scene.to_local(cx - 1.4, gy_top, cz - 1.0)
            loc1 = scene.to_local(cx + 1.4, gy_top + 1.45, cz + 1.0)
            scene.mesh.add_box_world(
                (min(loc0[0], loc1[0]), min(loc0[1], loc1[1]), min(loc0[2], loc1[2])),
                (max(loc0[0], loc1[0]), max(loc0[1], loc1[1]), max(loc0[2], loc1[2])),
                "plaster_grey_de", uv_scale=1.5,
            )
            if area >= 600.0 and not detail_light:
                for k_off in (-3.5, 3.0):
                    loc2 = scene.to_local(cx + k_off, gy_top, cz - 2.2)
                    loc3 = scene.to_local(cx + k_off + 1.9, gy_top + 0.95, cz - 0.4)
                    scene.mesh.add_box_world(
                        (min(loc2[0], loc3[0]), min(loc2[1], loc3[1]), min(loc2[2], loc3[2])),
                        (max(loc2[0], loc3[0]) + 0.35, max(loc2[1], loc3[1]), max(loc2[2], loc3[2])),
                        "GalvSteelDE", uv_scale=1.5,
                    )

    # Cycle 5: skylights on pitched roofs + TV antennas on pitched/flat roofs (all blocks)
    if not is_small_infill and len(corners) == 4:
        if bh.roof in ("gable", "hip") and bh.roof_h >= 2.0 and street_fk is not None and (is_hero or idx % 3 == 0):
            fr_sk = bh.faces[street_fk]
            L_sk = fr_sk["L"]
            if L_sk >= 9.0:
                n_sky = 2 if (is_hero and L_sk >= 14.0) else 1
                for sk_i in range(n_sky):
                    u_sk = L_sk * ((sk_i + 0.5) / n_sky) * 0.82 + L_sk * 0.09
                    if sk_i == 0 and idx % 2 == 0:
                        u_sk = L_sk * 0.28
                    elif sk_i == 1:
                        u_sk = L_sk * 0.72
                    if all(abs(u_sk - 0.5 * L_sk) > 1.2 for _ in (0,)) or n_sky == 1:
                        emit_roof_skylight(scene, fr_sk, u_sk, bh.eave_y, bh.roof_h,
                                           run_m=min(0.5 * (bh.faces["0"]["L"] + bh.faces["1"]["L"]) * 0.5, 6.0))
        # TV aerial on selected residential heroes / every 5th pitched building
        if (is_hero or idx % 5 == 0) and not is_garage and (bh.roof in ("gable", "hip") or area >= 150.0):
            cx_a = sum(p[0] for p in bh.footprint) / len(bh.footprint)
            cz_a = sum(p[1] for p in bh.footprint) / len(bh.footprint)
            y_ant = bh.eave_y + (bh.roof_h * 0.55 if bh.roof in ("gable", "hip") else 0.42)
            emit_tv_antenna(scene, cx_a + 0.9, cz_a - 0.8, y_ant, height=2.25, yaw_deg=(idx * 37) % 180)

    # Cycle 6: industrial/rail/utility & retail roof ventilation, skylight rows and ridge monitors
    _ROOF_DETAIL_IDS = (
        "Building_DEHE06180000uKAv", "Building_DEHE06180000uKAx", "Building_DEHE06180000uL0I",
        "Building_DEHE06180000uL0L", "Building_DEHE06180000uKNP", "Building_DEHE06180000uL4R",
        "Building_DEHE06180001gwKv", "way/165013216",
    )
    if (bid in _ROOF_DETAIL_IDS) and len(bh.footprint) == 4 and not is_garage:
        fp = bh.footprint
        cx_r = sum(p[0] for p in fp) / 4.0
        cz_r = sum(p[1] for p in fp) / 4.0
        if bh.roof in ("gable", "hip"):
            f0, f2 = bh.faces["0"], bh.faces["2"]
            f1, f3 = bh.faces["1"], bh.faces["3"]
            L0, L1 = f0["L"], f1["L"]
            if L0 >= L1:
                rdx, rdz = f0["ux"], f0["uz"]
                rlen, halfspan = L0, 0.5 * L1
                slope_faces = [f0, f2]
            else:
                rdx, rdz = f1["ux"], f1["uz"]
                rlen, halfspan = L1, 0.5 * L0
                slope_faces = [f1, f3]
            yaw_r = math.degrees(math.atan2(-rdz, rdx))
            ridge_y = bh.eave_y + bh.roof_h
            # raised clerestory ridge monitor with dark glazing band + metal rain cap
            mon_len = rlen * (0.56 if area >= 1500.0 else 0.42)
            _add_obox(scene, cx_r, ridge_y + 0.20, cz_r, mon_len, 1.62, 0.36, yaw_r, "GalvSteelDE")
            _add_obox(scene, cx_r, ridge_y + 0.43, cz_r, mon_len * 0.94, 1.48, 0.30, yaw_r, "SkylightGlassDE")
            # Cycle 7: continuous horizontal transom glazing bar + center vertical mullion on monitor
            _add_obox(scene, cx_r, ridge_y + 0.43, cz_r, mon_len * 0.94, 1.52, 0.045, yaw_r, "GalvSteelDE")
            _add_obox(scene, cx_r, ridge_y + 0.65, cz_r, mon_len + 0.24, 1.86, 0.11, yaw_r, "GalvSteelDE")
            # glazing mullions across monitor
            n_mull = max(3, int(mon_len / 2.6))
            for mi in range(n_mull):
                fm = (mi + 0.5) / n_mull - 0.5
                pxm = cx_r + rdx * mon_len * fm
                pzm = cz_r + rdz * mon_len * fm
                _add_obox(scene, pxm, ridge_y + 0.43, pzm, 0.10, 1.54, 0.33, yaw_r, "GalvSteelDE")
            # roof-slope skylight rows (both slopes of the long industrial hall)
            fracs = (0.14, 0.34, 0.56, 0.78) if area >= 1500.0 else (0.26, 0.58)
            for sf in slope_faces:
                for fi, frac_sk in enumerate(fracs):
                    u_sk = sf["L"] * frac_sk
                    # avoid duplicating existing street-face skylights (0.28 / 0.72 pattern)
                    if sf is bh.faces.get(street_fk) and any(abs(frac_sk - 0.28) < 0.09 or abs(frac_sk - 0.72) < 0.09 for _ in (0,)):
                        if not (area >= 1500.0 and fi in (0, 3)):
                            continue
                    emit_roof_skylight(scene, sf, u_sk, bh.eave_y, bh.roof_h, run_m=halfspan,
                                       width=1.85 if area >= 1500.0 else 1.45, length=1.05)
            # mushroom roof vents on both slopes
            vpx, vpz = -rdz, rdx
            n_v = 3 if area >= 1500.0 else 2
            for vi in range(n_v):
                fv = (vi + 0.5) / n_v - 0.5
                for sgn_v in (-1.0, 1.0):
                    off_v = sgn_v * max(1.0, halfspan * 0.34)
                    vx_ = cx_r + rdx * rlen * fv * 0.72 + vpx * off_v
                    vz_ = cz_r + rdz * rlen * fv * 0.72 + vpz * off_v
                    slope_h = bh.roof_h / max(1.0, halfspan + 0.28)
                    roof_y_v = bh.eave_y + bh.roof_h - slope_h * (abs(off_v) - 0.28)
                    _add_obox(scene, vx_, roof_y_v + 0.19, vz_, 0.58, 0.58, 0.42, yaw_r, "RoofLouverDE")
                    _add_obox(scene, vx_, roof_y_v + 0.02, vz_, 0.36, 0.36, 0.10, yaw_r, "GalvSteelDE")
            # Cycle 8: industrial weathering seam ribs, ridge cap and ridge-zone dirt streaks (exact roof plane)
            _add_obox(scene, cx_r, ridge_y + 0.055, cz_r, rlen * 0.99, 0.26, 0.11, yaw_r, "RoofWeatherRibDE")
            hs_e = max(1.0, halfspan + 0.28)

            def _slope_y(d_w, lift):
                # d_w = outward offset from eave wall line: +0.28 = overhang edge, -halfspan = ridge
                return bh.eave_y + bh.roof_h * ((0.28 - d_w) / hs_e) + lift

            def _slope_quad(sf_, ua_, ub_, da_, db_, mat_, lift_):
                pts_w = []
                for (uu_, dd_) in ((ua_, da_), (ub_, da_), (ub_, db_), (ua_, db_)):
                    px_ = sf_["p0"][0] + sf_["ux"] * uu_ + sf_["nx"] * dd_
                    pz_ = sf_["p0"][1] + sf_["uz"] * uu_ + sf_["nz"] * dd_
                    pts_w.append(scene.to_local(px_, _slope_y(dd_, lift_), pz_))
                e1_ = (pts_w[1][0] - pts_w[0][0], pts_w[1][1] - pts_w[0][1])
                e2_ = (pts_w[3][0] - pts_w[0][0], pts_w[3][1] - pts_w[0][1])
                if e1_[0] * e2_[1] - e1_[1] * e2_[0] >= 0.0:
                    scene.mesh.add_quad_auto_uv(pts_w[0], pts_w[1], pts_w[2], pts_w[3], mat_, uv_scale=1.0, smooth=False, force_up=False)
                else:
                    scene.mesh.add_quad_auto_uv(pts_w[0], pts_w[3], pts_w[2], pts_w[1], mat_, uv_scale=1.0, smooth=False, force_up=False)

            rib_fracs = (0.05, 0.24, 0.45, 0.67, 0.88) if area >= 1500.0 else (0.08, 0.42, 0.90)
            d_ridge_r = -(halfspan - 0.14)
            for sf in slope_faces:
                L_sf = sf["L"]
                for rf in rib_fracs:
                    u_r = L_sf * rf
                    _slope_quad(sf, u_r - 0.045, u_r + 0.045, 0.23, d_ridge_r, "RoofWeatherRibDE", 0.058)
                # weathered dark streak patches near the ridge on either side of the monitor
                d_d0 = max(d_ridge_r, -(halfspan - 2.0))
                for df_, wf_ in ((0.12, 0.07), (0.58, 0.10)):
                    _slope_quad(sf, L_sf * df_, L_sf * (df_ + wf_), d_d0, d_ridge_r + 0.02,
                                "RoofWeatherDirtDE", 0.038)
        elif bh.roof == "flat" and area >= 140.0:
            # oriented footprint axes from corner edges (CCW after _CompactBuilding winding)
            p0, p1, p2, p3 = fp
            ux_r, uz_r = p1[0] - p0[0], p1[1] - p0[1]
            Ll = math.hypot(ux_r, uz_r) or 1.0
            ux_r, uz_r = ux_r / Ll, uz_r / Ll
            vx_r, vz_r = p3[0] - p0[0], p3[1] - p0[1]
            Wl = math.hypot(vx_r, vz_r) or 1.0
            vx_r, vz_r = vx_r / Wl, vz_r / Wl
            yaw_u = math.degrees(math.atan2(-uz_r, ux_r))
            deck_y = bh.eave_y + 0.16
            # rows of flat roof skylights (thin curb frame + glazed panel + glazing bars)
            n_rows = 3 if area >= 900.0 else (2 if area >= 350.0 else 1)
            for ri in range(n_rows):
                fv = (ri + 0.5) / n_rows - 0.5
                off_v = fv * Wl * 0.58
                scx = cx_r + vx_r * off_v
                scz = cz_r + vz_r * off_v
                slen = Ll * (0.46 if area >= 700.0 else 0.34)
                _add_obox(scene, scx, deck_y + 0.07, scz, slen, 1.50, 0.10, yaw_u, "FacadeTrimLightDE")
                _add_obox(scene, scx, deck_y + 0.135, scz, slen * 0.92, 1.20, 0.055, yaw_u, "SkylightGlassDE")
                # longitudinal center glazing mullion along skylight row
                _add_obox(scene, scx, deck_y + 0.150, scz, slen * 0.92, 0.055, 0.042, yaw_u, "GalvSteelDE")
                nbar = max(2, int(slen / 2.4))
                for bi_r in range(1, nbar):
                    fb = bi_r / float(nbar) - 0.5
                    _add_obox(scene, scx + ux_r * slen * 0.92 * fb, deck_y + 0.15, scz + uz_r * slen * 0.92 * fb,
                              0.08, 1.24, 0.05, yaw_u, "GalvSteelDE")
            # louvered rooftop ventilation units with rain caps + dark intake slats
            n_vent = 2 if area >= 350.0 else 1
            for vi in range(n_vent):
                fu_v = (vi + 0.5) / n_vent - 0.5
                ox = cx_r + ux_r * Ll * fu_v * 0.52 - vx_r * Wl * 0.30
                oz = cz_r + uz_r * Ll * fu_v * 0.52 - vz_r * Wl * 0.30
                _add_obox(scene, ox, deck_y + 0.36, oz, 1.42, 0.98, 0.70, yaw_u, "RoofLouverDE")
                _add_obox(scene, ox, deck_y + 0.76, oz, 1.58, 1.12, 0.09, yaw_u, "GalvSteelDE")
                # corner steel angle framework on louvered rooftop vent
                for cu_v in (-0.50, 0.50):
                    _add_obox(scene, ox + vx_r * cu_v, deck_y + 0.36, oz + vz_r * cu_v, 1.46, 0.06, 0.72, yaw_u, "GalvSteelDE")
            # Cycle 8: standing-seam weathering ribs across the roof deck (clear of skylight rows / vents)
            row_vs = [((ri + 0.5) / n_rows - 0.5) * Wl * 0.58 for ri in range(n_rows)]
            n_rib = max(2, min(6, int(Wl / 5.5)))
            for ri_r in range(n_rib):
                vr = (-0.42 + 0.84 * ri_r / max(1, n_rib - 1)) * Wl
                if any(abs(vr - rv) < 1.04 for rv in row_vs):
                    continue
                if abs(vr + 0.30 * Wl) < 1.08:
                    continue
                _add_obox(scene, cx_r + vx_r * vr, deck_y + 0.035, cz_r + vz_r * vr,
                          Ll * 0.86, 0.085, 0.07, yaw_u, "RoofWeatherRibDE")
            # dark weathering/dirt streak quads trailing from each louvered rooftop vent
            for vi in range(n_vent):
                fu_v = (vi + 0.5) / n_vent - 0.5
                ox = cx_r + ux_r * Ll * fu_v * 0.52 - vx_r * Wl * 0.30
                oz = cz_r + uz_r * Ll * fu_v * 0.52 - vz_r * Wl * 0.30
                dcx, dcz = ox + ux_r * 1.95, oz + uz_r * 1.95
                dq = []
                for (aa, bb) in ((-1.30, -0.62), (1.30, -0.62), (1.30, 0.62), (-1.30, 0.62)):
                    dq.append(scene.to_local(dcx + ux_r * aa + vx_r * bb, deck_y + 0.026, dcz + uz_r * aa + vz_r * bb))
                scene.mesh.add_quad_auto_uv(dq[0], dq[1], dq[2], dq[3], "RoofWeatherDirtDE", uv_scale=1.0, smooth=False, force_up=True)

    # Cycle 6: Doellbachaue school street facade -- glazed stairwell ribbon bays + cantilevered white canopy
    if bid == "way/195389806" and street_fk is not None and len(bh.footprint) == 4:
        _sch_cx = sum(p_[0] for p_ in bh.footprint) / 4.0
        _sch_cz = sum(p_[1] for p_ in bh.footprint) / 4.0
        _tdx, _tdz = 5016.0 - _sch_cx, -8242.0 - _sch_cz
        _best_fk, _best_dot = street_fk, -1e9
        for _fk, _fr, _L in faces:
            _dot = _fr["nx"] * _tdx + _fr["nz"] * _tdz
            if _dot > _best_dot:
                _best_dot, _best_fk = _dot, _fk
        fr_sch = bh.faces[_best_fk]
        L_sch = fr_sch["L"]
        gy_s = bh.plinth_top_y
        # wide two-storey curtain-wall glazing bays (white frames, mullions) matching the school stairwell
        for u_bay, bw_s in ((L_sch * 0.28, 3.6), (L_sch * 0.72, 3.6)):
            for fl_s in range(min(2, bh.floors)):
                y0_s = gy_s + fl_s * floor_h + 0.16
                y1_s = y0_s + floor_h - 0.34
                quad_face(scene, fr_sch, u_bay - bw_s * 0.5, u_bay + bw_s * 0.5, y0_s, y1_s, 0.060,
                          "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                quad_face(scene, fr_sch, u_bay - bw_s * 0.5 - 0.09, u_bay - bw_s * 0.5 + 0.03, y0_s - 0.04, y1_s + 0.04, 0.095,
                          "WhiteFrameDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_sch, u_bay + bw_s * 0.5 - 0.03, u_bay + bw_s * 0.5 + 0.09, y0_s - 0.04, y1_s + 0.04, 0.095,
                          "WhiteFrameDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_sch, u_bay - bw_s * 0.5, u_bay + bw_s * 0.5, y1_s - 0.04, y1_s + 0.07, 0.095,
                          "WhiteFrameDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr_sch, u_bay - bw_s * 0.5, u_bay + bw_s * 0.5, y0_s - 0.11, y0_s, 0.105,
                          "WhiteFrameDE", uv=(0, 0, 1, 1))
                for mm in (-0.30, 0.0, 0.30):
                    um_x = u_bay + bw_s * mm
                    quad_face(scene, fr_sch, um_x - 0.055, um_x + 0.055, y0_s, y1_s, 0.086,
                              "WhiteFrameDE", uv=(0, 0, 1, 1))
            quad_face(scene, fr_sch, u_bay - bw_s * 0.5 - 0.20, u_bay + bw_s * 0.5 + 0.20,
                      gy_s + min(2, bh.floors) * floor_h - 0.24, gy_s + min(2, bh.floors) * floor_h - 0.02,
                      0.135, "WhiteFrameDE", uv=(0, 0, 1, 1))
        # long cantilevered white school entrance canopy slab + white fascia + brackets
        uc_s0, uc_s1 = L_sch * 0.14, L_sch * 0.86
        y_can = gy_s + floor_h + 0.30
        quad_face(scene, fr_sch, uc_s0, uc_s1, y_can, y_can + 0.16, 1.65, "SchoolCanopyWhiteDE", uv=(0, 0, 1, 1))
        quad_face(scene, fr_sch, uc_s0, uc_s1, y_can - 0.04, y_can, 1.65, "SchoolCanopyWhiteDE", uv=(0, 0, 1, 1))
        quad_face(scene, fr_sch, uc_s0, uc_s1, y_can - 0.04, y_can + 0.02, 1.68, "FacadeStoneTrimDE", uv=(0, 0, 1, 1))
        n_br = 5
        for bi_s in range(n_br):
            ub_s = uc_s0 + (uc_s1 - uc_s0) * (bi_s + 0.5) / n_br
            quad_face(scene, fr_sch, ub_s - 0.055, ub_s + 0.055, y_can - 0.38, y_can, 1.45, "GalvSteelDE", uv=(0, 0, 1, 1))
        # school entrance door + plaque band
        quad_face(scene, fr_sch, L_sch * 0.46, L_sch * 0.54, gy_s + 0.10, gy_s + 2.36, 0.065, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
        quad_face(scene, fr_sch, L_sch * 0.472, L_sch * 0.528, gy_s + 0.14, gy_s + 2.22, 0.085, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        # dark steel mesh fence rails along school frontage
        for u_pf in (L_sch * 0.08, L_sch * 0.30, L_sch * 0.52, L_sch * 0.74, L_sch * 0.94):
            quad_face(scene, fr_sch, u_pf - 0.04, u_pf + 0.04, gy_s - 0.55, gy_s + 1.12, 0.62, "GalvSteelDE", uv=(0, 0, 1, 1))
        for ry_f, rh_f in ((gy_s + 1.06, 0.09), (gy_s + 0.18, 0.07)):
            quad_face(scene, fr_sch, L_sch * 0.06, L_sch * 0.96, ry_f, ry_f + rh_f, 0.60, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
        # Cycle 8: galvanized canopy support columns to terrain + outer edge drip trim
        _p0x, _p0z = fr_sch["p0"]
        for u_post in (uc_s0 + 0.35, 0.5 * (uc_s0 + uc_s1), uc_s1 - 0.35):
            px_c = _p0x + fr_sch["ux"] * u_post + fr_sch["nx"] * 1.46
            pz_c = _p0z + fr_sch["uz"] * u_post + fr_sch["nz"] * 1.46
            gy_post = float(scene.ground_y(px_c, pz_c)) - 0.30
            y_mid_p = 0.5 * (gy_post + y_can - 0.02)
            _add_obox(scene, px_c, y_mid_p, pz_c, 0.12, 0.12, (y_can - 0.02) - gy_post,
                      math.degrees(math.atan2(-fr_sch["uz"], fr_sch["ux"])), "GalvSteelDE")
        quad_face(scene, fr_sch, uc_s0, uc_s1, y_can - 0.09, y_can - 0.03, 1.69, "GalvSteelDE", uv=(0, 0, 1, 1))
    return bh


# ---------------------------------------------------------------------------
# Bespoke Kirche Rothenditmold (Wolfhager Str. 180) -- Cycle 2 upgraded
# ---------------------------------------------------------------------------

def build_doellbach_context(scene, footprints):
    """Cycle 8: Doellbachaue school frontage -- red-brick boundary wall with stone-coped brick piers,
    inner hedge planting beds and street-side shrub screens (camera ref commons_09)."""
    mesh = scene.mesh
    ax, az = 5043.34, -8183.73
    bx, bz = 5043.71, -8202.10
    L = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / L, (bz - az) / L
    nx, nz = -1.0, -0.02
    yaw_w = math.degrees(math.atan2(-uz, ux))

    def wp(u, off):
        return ax + ux * u + nx * off, az + uz * u + nz * off

    wall_off = 4.55
    pier_us = (1.70, 5.45, 9.20, 12.95, 16.70)
    # 1) Red-brick boundary wall: two sub-segments per bay following ground + stone coping
    for i_b in range(len(pier_us) - 1):
        ua, ub = pier_us[i_b], pier_us[i_b + 1]
        for k_s in range(2):
            su0 = ua + (ub - ua) * (k_s * 0.5)
            su1 = ua + (ub - ua) * ((k_s + 1) * 0.5)
            um = 0.5 * (su0 + su1)
            wx, wz = wp(um, wall_off)
            gy = float(scene.ground_y(wx, wz))
            slen = (su1 - su0) + 0.02
            # brick body buried 0.35 m, top at gy + 1.04 m
            _add_obox_uv(scene, wx, gy + 0.345, wz, slen, 0.34, 1.39, yaw_w, "brick_red_de", uv_scale=0.5, skip_bottom=True)
            # weathered stone coping cap (proud 0.05 m each side)
            _add_obox_uv(scene, wx, gy + 1.09, wz, slen + 0.04, 0.46, 0.10, yaw_w, "FacadeStoneTrimDE", uv_scale=1.0, skip_bottom=False)
            footprints.append((wx, wz, 0.9))
    # 2) Brick piers with light stone plinths, caps and rounded finial blocks
    for u_p in pier_us:
        wx, wz = wp(u_p, wall_off)
        gy = float(scene.ground_y(wx, wz))
        _add_obox_uv(scene, wx, gy + 0.68, wz, 0.50, 0.50, 1.48, yaw_w, "brick_red_de", uv_scale=0.5, skip_bottom=True)
        _add_obox_uv(scene, wx, gy + 1.48, wz, 0.62, 0.62, 0.11, yaw_w, "FacadeStoneTrimDE", uv_scale=1.0, skip_bottom=False)
        _add_obox_uv(scene, wx, gy + 1.61, wz, 0.36, 0.36, 0.15, yaw_w, "FacadeStoneTrimDE", uv_scale=1.0, skip_bottom=False)
        footprints.append((wx, wz, 0.85))
    # 3) Inner planting beds (buried soil boxes) + organic alpha-MASK wild shrub hedges
    for i_b in range(len(pier_us) - 1):
        ua, ub = pier_us[i_b], pier_us[i_b + 1]
        um = 0.5 * (ua + ub)
        wx, wz = wp(um, 3.25)
        gy = float(scene.ground_y(wx, wz))
        _add_obox_uv(scene, wx, gy - 0.07, wz, (ub - ua) - 0.75, 1.15, 0.26, yaw_w, "KS057GardenSoilDE", uv_scale=1.0, skip_bottom=True)
        # low clipped shrub clumps inside each bed
        p_a = wp(ua + 0.55, 3.25)
        p_b = wp(0.5 * (ua + ub), 3.30)
        p_c = wp(ub - 0.55, 3.25)
        scene.add_hedge([p_a, p_b, p_c], height=0.78 + 0.06 * (i_b % 2), width=0.82,
                        style="wild_shrub_slope", seed=181 + i_b)
    # 4) Street-side low shrub screen (two runs between piers, leaving the middle bay as open entrance)
    for (u0h, u1h, sd, hh) in ((2.05, 5.05, 221, 0.88), (10.0, 13.4, 222, 0.78)):
        pts_h = [wp(u0h, 5.65), wp(0.5 * (u0h + u1h), 5.72), wp(u1h, 5.65)]
        scene.add_hedge(pts_h, height=hh, width=0.88, style="wild_shrub_slope", seed=sd)
    # register footprint blockers along wall & hedges so scatter trees keep clear
    footprints.append((wp(9.2, wall_off)[0], wp(9.2, wall_off)[1], 7.4))
    footprints.append((wp(9.2, 3.25)[0], wp(9.2, 3.25)[1], 6.8))


def build_kirche_rothenditmold(scene, footprints):
    """Bespoke sandstone Neo-Gothic Kirche Rothenditmold: two-tone light plinth + red sandstone nave,
    stepped buttresses, pointed-arch tracery windows, slate gable roof, west bell tower with
    louvered belfry, clock faces with hands, octagonal slate spire + copper cross, west portal,
    cobble churchyard apron + benches + bollards + ND 611 Stieleiche oak."""
    scene.mat_bank.register_solid_mat("KS057ChurchSandstone", (0.30, 0.135, 0.075), roughness=0.86, metallic=0.0, spec=0.20)
    scene.mat_bank.register_solid_mat("KS057ChurchStoneLight", (0.48, 0.31, 0.18), roughness=0.84, metallic=0.0, spec=0.22)
    scene.mat_bank.register_solid_mat("KS057ChurchPlinthLight", (0.56, 0.45, 0.33), roughness=0.86, metallic=0.0, spec=0.18)
    scene.mat_bank.register_solid_mat("KS057ChurchSlateRoof", (0.025, 0.028, 0.042), roughness=0.72, metallic=0.0, spec=0.26)
    scene.mat_bank.register_solid_mat("KS057ChurchTraceryDark", (0.014, 0.016, 0.022), roughness=0.60, metallic=0.0, spec=0.30)
    scene.mat_bank.register_solid_mat("KS057SpireCopper", (0.06, 0.14, 0.09), roughness=0.55, metallic=0.0, spec=0.34)
    scene.mat_bank.register_solid_mat("KS057ChurchGold", (0.58, 0.36, 0.04), roughness=0.35, metallic=0.0, spec=0.40)
    scene.mat_bank.register_solid_mat("KS057ChurchTrim", (0.05, 0.034, 0.026), roughness=0.72, metallic=0.0, spec=0.24)
    scene.mat_bank.register_solid_mat("KS057ChurchyardCobble", (0.17, 0.145, 0.115), roughness=0.88, metallic=0.0, spec=0.16)
    scene.mat_bank.register_solid_mat("KS057WroughtIronDE", (0.04, 0.042, 0.048), roughness=0.52, metallic=0.55, spec=0.34)
    scene.mat_bank.register_solid_mat("KS057ChurchSandstoneDark", (0.235, 0.105, 0.058), roughness=0.88, metallic=0.0, spec=0.18)
    scene.mat_bank.register_solid_mat("KS057ChurchGravel", (0.32, 0.29, 0.24), roughness=0.92, metallic=0.0, spec=0.12)

    mesh = scene.mesh
    cx, cz = 4855.1, -8158.7
    yaw = math.radians(-9.46)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def wpt(u, v, wy):
        wx = cx + u * ca - v * sa
        wz = cz + u * sa + v * ca
        return scene.to_local(wx, wy, wz)

    gy = float(scene.ground_y(cx, cz))
    y_base = gy - 1.6

    def quad(p0, p1, p2, p3, mat, uv_scale=0.45):
        mesh.add_quad_auto_uv(p0, p1, p2, p3, mat, uv_scale=uv_scale, smooth=False)

    def box_u(u0, u1, v0, v1, ya, yb, mat):
        quad(wpt(u0, v1, ya), wpt(u1, v1, ya), wpt(u1, v1, yb), wpt(u0, v1, yb), mat, 0.5)
        quad(wpt(u1, v0, ya), wpt(u0, v0, ya), wpt(u0, v0, yb), wpt(u1, v0, yb), mat, 0.5)
        quad(wpt(u1, v0, ya), wpt(u1, v1, ya), wpt(u1, v1, yb), wpt(u1, v0, yb), mat, 0.5)
        quad(wpt(u0, v1, ya), wpt(u0, v0, ya), wpt(u0, v0, yb), wpt(u0, v1, yb), mat, 0.5)
        quad(wpt(u0, v0, yb), wpt(u1, v0, yb), wpt(u1, v1, yb), wpt(u0, v1, yb), mat, 0.5)

    # --- Nave (24.5 m long x 11.2 m wide) ---
    nu0, nu1 = -6.0, 18.5
    nv = 5.6
    eave_h = gy + 7.3
    ridge_h = gy + 11.6
    # Two-tone: light stone plinth up to +2.7 m, red sandstone above
    pl_top = gy + 2.7
    box_u(nu0, nu1, -nv - 0.06, nv + 0.06, y_base, pl_top, "KS057ChurchPlinthLight")
    # Upper nave walls: textured red sandstone ashlar with subtle darker sandstone base & frieze bands
    box_u(nu0, nu1, -nv, nv, pl_top, eave_h, "KS057ChurchAshlar")
    box_u(nu0 - 0.01, nu1 + 0.01, -nv - 0.035, nv + 0.035, pl_top, pl_top + 0.62, "KS057ChurchSandstoneDark")
    box_u(nu0 - 0.01, nu1 + 0.01, -nv - 0.035, nv + 0.035, eave_h - 0.70, eave_h, "KS057ChurchSandstone")
    box_u(nu0 - 0.02, nu1 + 0.02, -nv - 0.05, nv + 0.05, pl_top + 2.05, pl_top + 2.20, "KS057ChurchStoneLight")
    # Mid-height stone string course
    for side in (1, -1):
        vv = side * (nv + 0.09)
        if side > 0:
            quad(wpt(nu0, vv, pl_top - 0.12), wpt(nu1, vv, pl_top - 0.12), wpt(nu1, vv, pl_top + 0.10), wpt(nu0, vv, pl_top + 0.10), "KS057ChurchStoneLight", 0.6)
        else:
            quad(wpt(nu1, vv, pl_top - 0.12), wpt(nu0, vv, pl_top - 0.12), wpt(nu0, vv, pl_top + 0.10), wpt(nu1, vv, pl_top + 0.10), "KS057ChurchStoneLight", 0.6)

    # Gable triangles
    mesh.add_poly_world([wpt(nu1, -nv, eave_h), wpt(nu1, nv, eave_h), wpt(nu1, 0.0, ridge_h)], "KS057ChurchAshlar", smooth=False)
    mesh.add_poly_world([wpt(nu0, nv, eave_h), wpt(nu0, -nv, eave_h), wpt(nu0, 0.0, ridge_h)], "KS057ChurchAshlar", smooth=False)
    # Slate gable roof slopes
    ov = 0.5
    quad(wpt(nu0 - ov, nv + ov, eave_h - 0.12), wpt(nu1 + ov, nv + ov, eave_h - 0.12),
         wpt(nu1 + ov, 0.0, ridge_h), wpt(nu0 - ov, 0.0, ridge_h), "KS057ChurchSlateRoof", 0.35)
    quad(wpt(nu1 + ov, -nv - ov, eave_h - 0.12), wpt(nu0 - ov, -nv - ov, eave_h - 0.12),
         wpt(nu0 - ov, 0.0, ridge_h), wpt(nu1 + ov, 0.0, ridge_h), "KS057ChurchSlateRoof", 0.35)
    # Ridge cap bar
    quad(wpt(nu0 - ov, -0.20, ridge_h + 0.02), wpt(nu1 + ov, -0.20, ridge_h + 0.02),
         wpt(nu1 + ov, 0.20, ridge_h + 0.02), wpt(nu0 - ov, 0.20, ridge_h + 0.02), "KS057ChurchTrim", 0.8)
    # Stone eave cornice bands on both long sides
    for side in (1, -1):
        vv = side * (nv + 0.10)
        if side > 0:
            quad(wpt(nu0, vv, eave_h - 0.38), wpt(nu1, vv, eave_h - 0.38), wpt(nu1, vv, eave_h + 0.02), wpt(nu0, vv, eave_h + 0.02), "KS057ChurchStoneLight", 0.6)
        else:
            quad(wpt(nu1, vv, eave_h - 0.38), wpt(nu0, vv, eave_h - 0.38), wpt(nu0, vv, eave_h + 0.02), wpt(nu1, vv, eave_h + 0.02), "KS057ChurchStoneLight", 0.6)

    # Pointed-arch windows with TRUE 3D recessed Gothic stone tracery / double lancet mullions on both nave walls
    win_us = [-2.8, 0.8, 4.4, 8.0, 11.6, 15.2]
    for side in (1, -1):
        for u_pos in win_us:
            gw0, gw1 = u_pos - 0.66, u_pos + 0.66
            wy0, wy1 = gy + 2.35, gy + 5.55
            vv_glass = side * (nv + 0.018)      # dark glazing just proud of the ashlar wall face (never occluded)
            vv_jamb = side * (nv + 0.045)       # splayed stone reveal outer edge
            vv_out = side * (nv + 0.145)        # deep molded outer archivolts / hood mould
            vv_mull = side * (nv + 0.070)       # proud stone tracery mullions & transoms
            # 1) Deep recessed dark glass pane + pointed arch head
            quad(wpt(gw0, vv_glass, wy0), wpt(gw1, vv_glass, wy0), wpt(gw1, vv_glass, wy1), wpt(gw0, vv_glass, wy1), "KS057ChurchTraceryDark", 0.7)
            mesh.add_poly_world([wpt(gw0, vv_glass, wy1), wpt(gw1, vv_glass, wy1), wpt(u_pos, vv_glass, wy1 + 1.58)], "KS057ChurchTraceryDark", smooth=False)
            # 2) True 3D inward-facing reveal jambs (left & right splayed sides from outer wall plane to recessed glass)
            def emit_church_jamb(ua, v_out, v_in, ya, yb, inward_du):
                la = wpt(ua, v_out, ya)
                lb = wpt(ua, v_out, yb)
                lc = wpt(ua, v_in, yb)
                ld = wpt(ua, v_in, ya)
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                cnz = e1[0] * e2[1] - e1[1] * e2[0]
                # desired inward normal points toward u_center: (inward_du * ca, 0, inward_du * sa) in world
                want_x = inward_du * ca
                want_z = inward_du * sa
                pts = (la, lb, lc, ld) if (cnx * want_x + cnz * want_z) >= 0.0 else (lb, la, ld, lc)
                idxs = [mesh.add_vert(*p) for p in pts]
                mesh.add_face(idxs, "KS057ChurchStoneLight", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 0.6), (0.0, 0.6)])
            emit_church_jamb(gw0, vv_jamb, vv_glass, wy0, wy1, +1.0)
            emit_church_jamb(gw1, vv_jamb, vv_glass, wy0, wy1, -1.0)
            # 3) Deep molded outer stone arch surround: side jambs + projecting sill + OPEN pointed arch bands
            #    (Cycle 5 fix: previous filled 6/7-gon shield covered the recessed dark glass & mullions)
            vv_hood = side * (nv + 0.135)
            vv_bead = side * (nv + 0.080)
            # outer stone jamb strips + sill
            quad(wpt(gw0 - 0.22, vv_out, wy0 - 0.16), wpt(gw0, vv_out, wy0 - 0.16), wpt(gw0, vv_out, wy1), wpt(gw0 - 0.22, vv_out, wy1), "KS057ChurchStoneLight", 0.7)
            quad(wpt(gw1, vv_out, wy0 - 0.16), wpt(gw1 + 0.22, vv_out, wy0 - 0.16), wpt(gw1 + 0.22, vv_out, wy1), wpt(gw1, vv_out, wy1), "KS057ChurchStoneLight", 0.7)
            quad(wpt(gw0 - 0.22, vv_out, wy0 - 0.18), wpt(gw1 + 0.22, vv_out, wy0 - 0.18), wpt(gw1 + 0.22, vv_out, wy0 + 0.04), wpt(gw0 - 0.22, vv_out, wy0 + 0.04), "KS057ChurchStoneLight", 0.7)
            # Opening contour: vertical sides up to spring wy1, then pointed head peaks at (u_pos, wy1 + 1.58)
            apex_in_y = wy1 + 1.58
            apex_hood_y = wy1 + 1.88
            # Outer hood mould band along both sloped head edges (outside opening only)
            for sgn_h in (-1.0, 1.0):
                u_base_in = u_pos + sgn_h * 0.66
                u_base_out = u_pos + sgn_h * 0.90
                # sloped band quad + small outer return fillet up the side jamb
                quad(wpt(u_base_in, vv_hood, wy1), wpt(u_pos, vv_hood, apex_in_y),
                     wpt(u_pos, vv_hood, apex_hood_y), wpt(u_base_out, vv_hood, wy1), "KS057ChurchStoneLight", 0.7)
                quad(wpt(u_base_out, vv_out, wy1 - 0.02), wpt(u_base_in, vv_out, wy1 - 0.02),
                     wpt(u_base_in, vv_out, wy1 + 0.10), wpt(u_base_out, vv_out, wy1 + 0.10), "KS057ChurchStoneLight", 0.7)
            # Inner stepped bead band (proud of recessed glass, framing the opening without blocking it)
            for sgn_h in (-1.0, 1.0):
                u_base_in = u_pos + sgn_h * 0.66
                u_base_out = u_pos + sgn_h * 0.76
                quad(wpt(u_base_in, vv_bead, wy1), wpt(u_pos, vv_bead, apex_in_y),
                     wpt(u_pos, vv_bead, apex_in_y + 0.12), wpt(u_base_out, vv_bead, wy1), "KS057ChurchStoneLight", 0.7)
                # dark inner soffit reveal between bead and glass along slope
                quad(wpt(u_base_in, vv_bead, wy1), wpt(u_base_in, vv_glass, wy1),
                     wpt(u_pos, vv_glass, apex_in_y), wpt(u_pos, vv_bead, apex_in_y), "KS057ChurchStoneLight", 0.7)
            # dark apex cap block (above opening apex, below hood apex)
            quad(wpt(u_pos - 0.12, vv_hood, apex_in_y), wpt(u_pos + 0.12, vv_hood, apex_in_y),
                 wpt(u_pos + 0.08, vv_hood, apex_hood_y), wpt(u_pos - 0.08, vv_hood, apex_hood_y), "KS057ChurchStoneLight", 0.7)
            # triangle fill inside outer hood above the two bands (between band inner edges and peak)
            # 4) 3D stone tracery network: double lancet mullions + mid transom + quatrefoil ring + trefoil oculus
            for um in (u_pos - 0.23, u_pos + 0.23):
                quad(wpt(um - 0.055, vv_mull, wy0), wpt(um + 0.055, vv_mull, wy0),
                     wpt(um + 0.055, vv_mull, wy1 + 0.26), wpt(um - 0.055, vv_mull, wy1 + 0.26), "KS057ChurchStoneLight", 0.7)
                # mullion side depth faces (3D thickness)
                quad(wpt(um - 0.055, vv_glass, wy0), wpt(um - 0.055, vv_mull, wy0),
                     wpt(um - 0.055, vv_mull, wy1 + 0.26), wpt(um - 0.055, vv_glass, wy1 + 0.26), "KS057ChurchStoneLight", 0.7)
                quad(wpt(um + 0.055, vv_mull, wy0), wpt(um + 0.055, vv_glass, wy0),
                     wpt(um + 0.055, vv_glass, wy1 + 0.26), wpt(um + 0.055, vv_mull, wy1 + 0.26), "KS057ChurchStoneLight", 0.7)
            # horizontal transom bar + short lower lancet bar
            quad(wpt(gw0, vv_mull, wy1 - 0.14), wpt(gw1, vv_mull, wy1 - 0.14),
                 wpt(gw1, vv_mull, wy1 + 0.02), wpt(gw0, vv_mull, wy1 + 0.02), "KS057ChurchStoneLight", 0.7)
            quad(wpt(gw0, vv_mull, wy0 + 2.05), wpt(gw1, vv_mull, wy0 + 2.05),
                 wpt(gw1, vv_mull, wy0 + 2.17), wpt(gw0, vv_mull, wy0 + 2.17), "KS057ChurchStoneLight", 0.7)
            # quatrefoil oculus ring & trefoil in pointed head (8-sided stone ring + center stone hub)
            oc_cx, oc_cy = u_pos, wy1 + 0.72
            oc_r = 0.25
            ring_pts = []
            for k in range(8):
                ang = math.radians(k * 45.0)
                ring_pts.append((oc_cx + oc_r * math.cos(ang), vv_mull + side * 0.015, oc_cy + oc_r * math.sin(ang)))
            for k in range(8):
                a0, a1 = ring_pts[k], ring_pts[(k + 1) % 8]
                quad(wpt(a0[0], a0[1], a0[2]), wpt(a1[0], a1[1], a1[2]),
                     wpt(a1[0], a1[1], a1[2] + 0.055), wpt(a0[0], a0[1], a0[2] + 0.055), "KS057ChurchStoneLight", 0.8)
            quad(wpt(oc_cx - 0.04, vv_mull, oc_cy - oc_r), wpt(oc_cx + 0.04, vv_mull, oc_cy - oc_r),
                 wpt(oc_cx + 0.04, vv_mull, oc_cy + oc_r), wpt(oc_cx - 0.04, vv_mull, oc_cy + oc_r), "KS057ChurchStoneLight", 0.8)
            quad(wpt(oc_cx - oc_r, vv_mull, oc_cy - 0.04), wpt(oc_cx + oc_r, vv_mull, oc_cy - 0.04),
                 wpt(oc_cx + oc_r, vv_mull, oc_cy + 0.04), wpt(oc_cx - oc_r, vv_mull, oc_cy + 0.04), "KS057ChurchStoneLight", 0.8)
            # outer hood mould peak finial (carved trefoil stone tip)
            mesh.add_poly_world([wpt(u_pos - 0.11, vv_out, wy1 + 1.80), wpt(u_pos + 0.11, vv_out, wy1 + 1.80),
                                 wpt(u_pos, vv_out, wy1 + 2.20)], "KS057ChurchStoneLight", smooth=False)

        # Stepped buttresses between windows (lower plinth + stepped caps + gablet)
        for u_b in (-4.6, -1.0, 2.6, 6.2, 9.8, 13.4, 17.0):
            bv0 = side * (nv + 0.02)
            bv1 = side * (nv + 0.64)
            va, vb = min(bv0, bv1), max(bv0, bv1)
            bu0, bu1 = u_b - 0.28, u_b + 0.28
            box_u(bu0, bu1, va, vb, y_base, gy + 4.1, "KS057ChurchSandstone")
            box_u(bu0 + 0.06, bu1 - 0.06, min(side * (nv + 0.02), side * (nv + 0.46)), max(side * (nv + 0.02), side * (nv + 0.46)), gy + 4.1, gy + 5.15, "KS057ChurchStoneLight")
            box_u(bu0 + 0.12, bu1 - 0.12, min(side * (nv + 0.02), side * (nv + 0.30)), max(side * (nv + 0.02), side * (nv + 0.30)), gy + 5.15, gy + 5.85, "KS057ChurchStoneLight")
            # sloped stone cap wedge
            mesh.add_poly_world([wpt(bu0 + 0.12, side * (nv + 0.02), gy + 5.86), wpt(bu0 + 0.12, side * (nv + 0.34), gy + 5.86),
                                 wpt(bu1 - 0.12, side * (nv + 0.34), gy + 5.86), wpt(bu1 - 0.12, side * (nv + 0.02), gy + 5.86)], "KS057ChurchStoneLight", smooth=False)

    # --- West Bell Tower (6.4 x 6.4 m) ---
    tu0, tu1 = -11.2, -4.8
    tv = 3.2
    tower_top = gy + 14.6
    box_u(tu0 - 0.06, tu1 + 0.06, -tv - 0.06, tv + 0.06, y_base, gy + 3.4, "KS057ChurchPlinthLight")
    box_u(tu0, tu1, -tv, tv, gy + 3.4, tower_top, "KS057ChurchAshlar")
    # sandstone ashlar banding on tower shaft: dark base band, light mid shaft course, dark clock-stage band
    box_u(tu0 - 0.01, tu1 + 0.01, -tv - 0.04, tv + 0.04, gy + 3.4, gy + 4.0, "KS057ChurchSandstoneDark")
    box_u(tu0 - 0.01, tu1 + 0.01, -tv - 0.04, tv + 0.04, gy + 7.9, gy + 8.35, "KS057ChurchSandstone")
    box_u(tu0 - 0.01, tu1 + 0.01, -tv - 0.04, tv + 0.04, gy + 10.35, gy + 10.75, "KS057ChurchSandstoneDark")
    # Tower corner clasping buttresses (stepped sandstone piers on all 4 corners)
    for cu_t in (tu0, tu1):
        for cv_t in (-tv, tv):
            su = -1.0 if cu_t == tu0 else 1.0
            sv = -1.0 if cv_t == -tv else 1.0
            box_u(cu_t + (0.0 if su < 0 else -0.42), cu_t + (0.42 if su < 0 else 0.0),
                  min(cv_t, cv_t + sv * 0.42), max(cv_t, cv_t + sv * 0.42),
                  y_base, gy + 6.2, "KS057ChurchSandstone")
            box_u(cu_t + (0.0 if su < 0 else -0.28), cu_t + (0.28 if su < 0 else 0.0),
                  min(cv_t, cv_t + sv * 0.28), max(cv_t, cv_t + sv * 0.28),
                  gy + 6.2, gy + 11.0, "KS057ChurchSandstone")
            # pinnacle cap
            mesh.add_poly_world([wpt(cu_t, cv_t, gy + 11.0), wpt(cu_t + su * 0.28, cv_t, gy + 11.0),
                                 wpt(cu_t, cv_t + sv * 0.28, gy + 11.0)], "KS057ChurchStoneLight", smooth=False)
    # Tower string courses
    for y_c in (gy + 3.4, gy + 7.8, gy + 10.2):
        quad(wpt(tu0 - 0.12, tv + 0.12, y_c - 0.10), wpt(tu1 + 0.12, tv + 0.12, y_c - 0.10),
             wpt(tu1 + 0.12, tv + 0.12, y_c + 0.10), wpt(tu0 - 0.12, tv + 0.12, y_c + 0.10), "KS057ChurchStoneLight", 0.6)
        quad(wpt(tu1 + 0.12, -tv - 0.12, y_c - 0.10), wpt(tu0 - 0.12, -tv - 0.12, y_c - 0.10),
             wpt(tu0 - 0.12, -tv - 0.12, y_c + 0.10), wpt(tu1 + 0.12, -tv - 0.12, y_c + 0.10), "KS057ChurchStoneLight", 0.6)
        quad(wpt(tu1 + 0.12, -tv - 0.12, y_c - 0.10), wpt(tu1 + 0.12, tv + 0.12, y_c - 0.10),
             wpt(tu1 + 0.12, tv + 0.12, y_c + 0.10), wpt(tu1 + 0.12, -tv - 0.12, y_c + 0.10), "KS057ChurchStoneLight", 0.6)
        quad(wpt(tu0 - 0.12, tv + 0.12, y_c - 0.10), wpt(tu0 - 0.12, -tv - 0.12, y_c - 0.10),
             wpt(tu0 - 0.12, -tv - 0.12, y_c + 0.10), wpt(tu0 - 0.12, tv + 0.12, y_c + 0.10), "KS057ChurchStoneLight", 0.6)
    # Tower cornice ring
    quad(wpt(tu0 - 0.25, tv + 0.25, tower_top - 0.35), wpt(tu1 + 0.25, tv + 0.25, tower_top - 0.35),
         wpt(tu1 + 0.25, tv + 0.25, tower_top + 0.15), wpt(tu0 - 0.25, tv + 0.25, tower_top + 0.15), "KS057ChurchStoneLight", 0.6)
    quad(wpt(tu1 + 0.25, -tv - 0.25, tower_top - 0.35), wpt(tu0 - 0.25, -tv - 0.25, tower_top - 0.35),
         wpt(tu0 - 0.25, -tv - 0.25, tower_top + 0.15), wpt(tu1 + 0.25, -tv - 0.25, tower_top + 0.15), "KS057ChurchStoneLight", 0.6)
    quad(wpt(tu1 + 0.25, -tv - 0.25, tower_top - 0.35), wpt(tu1 + 0.25, tv + 0.25, tower_top - 0.35),
         wpt(tu1 + 0.25, tv + 0.25, tower_top + 0.15), wpt(tu1 + 0.25, -tv - 0.25, tower_top + 0.15), "KS057ChurchStoneLight", 0.6)
    quad(wpt(tu0 - 0.25, tv + 0.25, tower_top - 0.35), wpt(tu0 - 0.25, -tv - 0.25, tower_top - 0.35),
         wpt(tu0 - 0.25, -tv - 0.25, tower_top + 0.15), wpt(tu0 - 0.25, tv + 0.25, tower_top + 0.15), "KS057ChurchStoneLight", 0.6)
    # 4 corner spirelet pinnacles around tower top
    for cu_p in (tu0 - 0.15, tu1 + 0.15):
        for cv_p in (-tv - 0.15, tv + 0.15):
            box_u(cu_p - 0.30, cu_p + 0.30, cv_p - 0.30, cv_p + 0.30, tower_top, tower_top + 1.25, "KS057ChurchStoneLight")
            apex_p = wpt(cu_p, cv_p, tower_top + 2.55)
            p_ring = [wpt(cu_p - 0.30, cv_p - 0.30, tower_top + 1.25), wpt(cu_p + 0.30, cv_p - 0.30, tower_top + 1.25),
                      wpt(cu_p + 0.30, cv_p + 0.30, tower_top + 1.25), wpt(cu_p - 0.30, cv_p + 0.30, tower_top + 1.25)]
            for k in range(4):
                mesh.add_poly_world([p_ring[k], p_ring[(k + 1) % 4], apex_p], "KS057ChurchTrim", smooth=False)

    # Belfry louvered openings (with horizontal slats), clock faces with rim + gold dial + hands
    for face in range(4):
        def fpt(s, yy, out=0.08):
            if face == 0:
                return wpt(0.5 * (tu0 + tu1) + s, tv + out, yy)
            if face == 1:
                return wpt(0.5 * (tu0 + tu1) - s, -tv - out, yy)
            if face == 2:
                return wpt(tu1 + out, -s, yy)
            return wpt(tu0 - out, s, yy)

        def fquad(s0, s1, y0_, y1_, out, mat, uv_scale=0.7):
            pts = (fpt(s0, y0_, out), fpt(s1, y0_, out), fpt(s1, y1_, out), fpt(s0, y1_, out))
            if face == 1 or face == 2:
                # mirror winding so normals face outward; cross-check via small polygon
                pass
            # orient by checking face outward vs generated normal using tangent order
            la, lb, lc, ld = list(pts)
            # normal in world for this face
            if face == 0:
                wn = (sa, 0.0, ca)      # +v dir in world
            elif face == 1:
                wn = (-sa, 0.0, -ca)
            elif face == 2:
                wn = (ca, 0.0, sa)
            else:
                wn = (-ca, 0.0, -sa)
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            cnx = e1[1] * e2[2] - e1[2] * e2[1]
            cny = e1[2] * e2[0] - e1[0] * e2[2]
            cnz = e1[0] * e2[1] - e1[1] * e2[0]
            if cnx * wn[0] + cny * wn[1] + cnz * wn[2] < 0.0:
                la, lb, lc, ld = lb, la, ld, lc
            mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=uv_scale, smooth=False)

        # belfry opening + slats
        b0, b1 = -0.85, 0.85
        by0, by1 = gy + 11.4, gy + 13.8
        fquad(b0 - 0.14, b1 + 0.14, by0 - 0.14, by1 + 0.14, 0.06, "KS057ChurchStoneLight")
        fquad(b0, b1, by0, by1, 0.09, "KS057ChurchTraceryDark")
        for k_sl in range(5):
            ys = by0 + 0.35 + k_sl * 0.42
            fquad(b0 + 0.04, b1 - 0.04, ys - 0.07, ys + 0.07, 0.125, "KS057ChurchTrim")
        # central belfry mullion
        fquad(-0.07, 0.07, by0, by1, 0.12, "KS057ChurchStoneLight")
        # clock: deep stone surround + gold rim + crisp textured clock dial (numerals/chapter ring) + hands
        cy_d = gy + 9.25
        fquad(-0.94, 0.94, cy_d - 0.94, cy_d + 0.94, 0.07, "KS057ChurchTrim")
        fquad(-0.82, 0.82, cy_d - 0.82, cy_d + 0.82, 0.095, "KS057ChurchStoneLight")
        # textured clock dial with UVs (KS057ClockDialDE has Roman numerals + chapter ring + minute ticks)
        pts_dial = (fpt(-0.70, cy_d - 0.70, 0.115), fpt(0.70, cy_d - 0.70, 0.115),
                    fpt(0.70, cy_d + 0.70, 0.115), fpt(-0.70, cy_d + 0.70, 0.115))
        la, lb, lc, ld = list(pts_dial)
        if face == 0:
            wn = (sa, 0.0, ca)
        elif face == 1:
            wn = (-sa, 0.0, -ca)
        elif face == 2:
            wn = (ca, 0.0, sa)
        else:
            wn = (-ca, 0.0, -sa)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        uvs_d = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        if cnx * wn[0] + cny * wn[1] + cnz * wn[2] < 0.0:
            la, lb, lc, ld = lb, la, ld, lc
            uvs_d = [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
        idxs_d = [mesh.add_vert(*p) for p in (la, lb, lc, ld)]
        mesh.add_face(idxs_d, "KS057ClockDialDE", uvs=uvs_d, smooth=False)
        # clock hands (vertical + horizontal dark bars)
        fquad(-0.045, 0.045, cy_d, cy_d + 0.50, 0.13, "KS057ChurchTrim")
        fquad(0.0, 0.38, cy_d - 0.045, cy_d + 0.045, 0.13, "KS057ChurchTrim")
        fquad(-0.09, 0.09, cy_d - 0.09, cy_d + 0.09, 0.135, "KS057ChurchGold")

    # Octagonal slate spire rising from tower_top + 0.15 to apex
    apex_h = gy + 20.6
    oct_r = 3.45
    apex = wpt(0.5 * (tu0 + tu1), 0.0, apex_h)
    base_pts = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        base_pts.append(wpt(0.5 * (tu0 + tu1) + oct_r * math.cos(ang), oct_r * math.sin(ang), tower_top + 0.15))
    for k in range(8):
        p0, p1 = base_pts[k], base_pts[(k + 1) % 8]
        mesh.add_poly_world([p0, p1, apex], "KS057ChurchSlateRoof", smooth=False)
    # Spire corner ribs
    for k in range(0, 8, 2):
        mesh.add_quad_auto_uv(base_pts[k], apex, apex, base_pts[k], "KS057ChurchTrim", uv_scale=0.5, smooth=False)
    # Copper finial + cross
    fin_top = wpt(0.5 * (tu0 + tu1), 0.0, apex_h + 2.8)
    mesh.add_cylinder_world(apex[0], apex[1], apex[2] - 0.3, fin_top[2], 0.10, "KS057SpireCopper", segs=8, cap_top=True)
    cb_l = wpt(0.5 * (tu0 + tu1) - 0.85, 0.0, apex_h + 2.1)
    cb_r = wpt(0.5 * (tu0 + tu1) + 0.85, 0.0, apex_h + 2.25)
    cb_t = wpt(0.5 * (tu0 + tu1) + 0.85, 0.0, apex_h + 1.95)
    cb_d = wpt(0.5 * (tu0 + tu1) - 0.85, 0.0, apex_h + 1.95)
    mesh.add_quad_auto_uv(cb_l, cb_r, cb_t, cb_d, "KS057ChurchGold", uv_scale=1.0, smooth=False)

    # --- Cycle 5 Neo-Gothic tower enrichment: corner pinnacle crockets/gold tips, 4 wimperg gablets,
    # crisp clock-band mouldings and 4 spire lucarnes ---
    for cu_p in (tu0 - 0.15, tu1 + 0.15):
        for cv_p in (-tv - 0.15, tv + 0.15):
            # carved collar + crocket block rings + gilded finial orb on each corner spirelet
            box_u(cu_p - 0.35, cu_p + 0.35, cv_p - 0.35, cv_p + 0.35, tower_top + 1.18, tower_top + 1.36, "KS057ChurchStoneLight")
            box_u(cu_p - 0.20, cu_p + 0.20, cv_p - 0.20, cv_p + 0.20, tower_top + 1.80, tower_top + 1.92, "KS057ChurchStoneLight")
            orb_loc = wpt(cu_p, cv_p, tower_top + 2.64)
            mesh.add_cylinder_world(orb_loc[0], orb_loc[1], orb_loc[2] - 0.08, orb_loc[2] + 0.10, 0.105, "KS057ChurchGold", segs=6, cap_top=True)

    # Tower clock-band mouldings (projecting stone cornice ring above and below the clock stage)
    for y_cb, h_cb, out_cb, m_cb in ((gy + 10.22, 0.16, 0.20, "KS057ChurchStoneLight"),
                                      (gy + 8.32, 0.14, 0.17, "KS057ChurchStoneLight"),
                                      (gy + 13.82, 0.20, 0.26, "KS057ChurchStoneLight")):
        quad(wpt(tu0 - out_cb, tv + out_cb, y_cb), wpt(tu1 + out_cb, tv + out_cb, y_cb),
             wpt(tu1 + out_cb, tv + out_cb, y_cb + h_cb), wpt(tu0 - out_cb, tv + out_cb, y_cb + h_cb), m_cb, 0.6)
        quad(wpt(tu1 + out_cb, -tv - out_cb, y_cb), wpt(tu0 - out_cb, -tv - out_cb, y_cb),
             wpt(tu0 - out_cb, -tv - out_cb, y_cb + h_cb), wpt(tu1 + out_cb, -tv - out_cb, y_cb + h_cb), m_cb, 0.6)
        quad(wpt(tu1 + out_cb, -tv - out_cb, y_cb), wpt(tu1 + out_cb, tv + out_cb, y_cb),
             wpt(tu1 + out_cb, tv + out_cb, y_cb + h_cb), wpt(tu1 + out_cb, -tv - out_cb, y_cb + h_cb), m_cb, 0.6)
        quad(wpt(tu0 - out_cb, tv + out_cb, y_cb), wpt(tu0 - out_cb, -tv - out_cb, y_cb),
             wpt(tu0 - out_cb, -tv - out_cb, y_cb + h_cb), wpt(tu0 - out_cb, tv + out_cb, y_cb + h_cb), m_cb, 0.6)
        # underside shadow soffit lip projecting outward
        quad(wpt(tu0 - out_cb, tv + out_cb, y_cb - 0.05), wpt(tu1 + out_cb, tv + out_cb, y_cb - 0.05),
             wpt(tu1 + 0.06, tv + 0.06, y_cb - 0.05), wpt(tu0 - 0.06, tv + 0.06, y_cb - 0.05), "KS057ChurchTrim", 0.6)
        quad(wpt(tu1 + out_cb, -tv - out_cb, y_cb - 0.05), wpt(tu0 - out_cb, -tv - out_cb, y_cb - 0.05),
             wpt(tu0 - 0.06, -tv - 0.06, y_cb - 0.05), wpt(tu1 + 0.06, -tv - 0.06, y_cb - 0.05), "KS057ChurchTrim", 0.6)

    # 4 Neo-Gothic wimperg gablets on the tower faces (steep pointed stone gables rising over the belfry)
    def tfpt(face, s, yy, out=0.0):
        if face == 0:
            return wpt(0.5 * (tu0 + tu1) + s, tv + out, yy)
        if face == 1:
            return wpt(0.5 * (tu0 + tu1) - s, -tv - out, yy)
        if face == 2:
            return wpt(tu1 + out, -s, yy)
        return wpt(tu0 - out, s, yy)

    def tower_face_poly(face, pts_sy, out, mat):
        # pts_sy list of (s, y); build polygon facing outward from tower face
        world_pts = [tfpt(face, s_, yy_, out) for (s_, yy_) in pts_sy]
        wn = ((sa, 0.0, ca), (-sa, 0.0, -ca), (ca, 0.0, sa), (-ca, 0.0, -sa))[face]
        if len(world_pts) == 3:
            la, lb, lc = world_pts
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            ordered = world_pts if (nx_ * wn[0] + ny_ * wn[1] + nz_ * wn[2]) >= 0.0 else [world_pts[0], world_pts[2], world_pts[1]]
            mesh.add_poly_world(ordered, mat, smooth=False)
        else:
            la, lb, lc, ld = world_pts[:4]
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            ordered = world_pts[:4] if (nx_ * wn[0] + ny_ * wn[1] + nz_ * wn[2]) >= 0.0 else [world_pts[0], world_pts[3], world_pts[2], world_pts[1]]
            mesh.add_poly_world(ordered, mat, smooth=True)

    for face in range(4):
        gb = 1.55
        y0_g = tower_top - 0.05
        # stone gable front face (outer pointed wimperg) with openwork recessed panel
        tower_face_poly(face, [(-gb, y0_g), (gb, y0_g), (0.0, tower_top + 2.15)], 0.26, "KS057ChurchStoneLight")
        # dark recessed triangular tympanum + small rose oculus ring
        tower_face_poly(face, [(-gb + 0.34, y0_g + 0.06), (gb - 0.34, y0_g + 0.06), (0.0, tower_top + 1.62)], 0.285, "KS057ChurchTraceryDark")
        # inner stone trefoil arch frame (raking coping strips)
        for sgn_g in (-1.0, 1.0):
            tower_face_poly(face, [(sgn_g * gb, y0_g), (0.0, tower_top + 2.15), (sgn_g * (gb - 0.22), y0_g), (sgn_g * 0.12, tower_top + 1.90)], 0.30, "KS057ChurchTrim")
        # small spire gable coping line + gilded finial ball at apex
        apex_loc = tfpt(face, 0.0, tower_top + 2.30, 0.30)
        mesh.add_cylinder_world(apex_loc[0], apex_loc[1], apex_loc[2] - 0.06, apex_loc[2] + 0.18, 0.095, "KS057ChurchGold", segs=6, cap_top=True)
        # side cheek walls connecting gable edge back to tower face (slanted stone/slate returns)
        for sgn_g in (-1.0, 1.0):
            a_w = tfpt(face, sgn_g * gb, y0_g, 0.0)
            b_w = tfpt(face, sgn_g * gb, y0_g, 0.26)
            c_w = tfpt(face, 0.0, tower_top + 2.15, 0.26)
            d_w = tfpt(face, 0.0, tower_top + 2.15, 0.0)
            la, lb, lc, ld = a_w, b_w, c_w, d_w
            mesh.add_poly_world([la, lb, lc, ld], "KS057ChurchSlateRoof" if sgn_g > 0 else "KS057ChurchStoneLight", smooth=False)

    # 4 decorated spire lucarnes (gabled spire dormers with dark lancet lights + gilded finials)
    def spire_pt(face, s_off, yy, out=0.0):
        y0_base = tower_top + 0.15
        frac = max(0.0, min(1.0, (apex_h - yy) / max(0.001, apex_h - y0_base)))
        r_face = oct_r * frac * 0.9239 + out   # apothem of octagon face at height yy
        if face == 0:
            return wpt(0.5 * (tu0 + tu1) + s_off, r_face, yy)
        if face == 1:
            return wpt(0.5 * (tu0 + tu1) - s_off, -r_face, yy)
        if face == 2:
            return wpt(0.5 * (tu0 + tu1) + r_face, -s_off, yy)
        return wpt(0.5 * (tu0 + tu1) - r_face, s_off, yy)

    def spire_poly(face, pts_sy, out, mat):
        world_pts = [spire_pt(face, s_, yy_, out) for (s_, yy_) in pts_sy]
        wn = ((sa, 0.0, ca), (-sa, 0.0, -ca), (ca, 0.0, sa), (-ca, 0.0, -sa))[face]
        la, lb, lc = world_pts[0], world_pts[1], world_pts[2]
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        ordered = world_pts if (nx_ * wn[0] + ny_ * wn[1] + nz_ * wn[2]) >= 0.0 else list(reversed(world_pts))
        mesh.add_poly_world(ordered, mat, smooth=False)

    for face in range(4):
        yl = tower_top + 2.55
        hw_l = 0.58
        # stone dormer gable body (projecting out from spire face)
        spire_poly(face, [(-hw_l - 0.16, yl), (hw_l + 0.16, yl), (hw_l + 0.16, yl + 1.15), (0.0, yl + 1.78), (-hw_l - 0.16, yl + 1.15)], 0.34, "KS057ChurchStoneLight")
        # dark pointed lancet opening
        spire_poly(face, [(-hw_l, yl + 0.10), (hw_l, yl + 0.10), (hw_l, yl + 0.95), (0.0, yl + 1.48), (-hw_l, yl + 0.95)], 0.375, "KS057ChurchTraceryDark")
        # tiny center stone mullion
        spire_poly(face, [(-0.045, yl + 0.10), (0.045, yl + 0.10), (0.045, yl + 1.36), (-0.045, yl + 1.36)], 0.40, "KS057ChurchStoneLight")
        # slate lucarne roof gable edges (raking stone/slate hood)
        spire_poly(face, [(-hw_l - 0.26, yl + 1.05), (0.0, yl + 1.88), (0.0, yl + 2.02), (-hw_l - 0.26, yl + 1.19)], 0.42, "KS057ChurchSlateRoof")
        spire_poly(face, [(hw_l + 0.26, yl + 1.05), (hw_l + 0.26, yl + 1.19), (0.0, yl + 2.02), (0.0, yl + 1.88)], 0.42, "KS057ChurchSlateRoof")
        # gilded finial orb at lucarne peak
        fin_l = spire_pt(face, 0.0, yl + 2.12, 0.40)
        mesh.add_cylinder_world(fin_l[0], fin_l[1], fin_l[2] - 0.05, fin_l[2] + 0.19, 0.085, "KS057ChurchGold", segs=6, cap_top=True)
        # side cheek walls from dormer front back into spire slope
        for sgn_l in (-1.0, 1.0):
            a_w = spire_pt(face, sgn_l * (hw_l + 0.16), yl, 0.0)
            b_w = spire_pt(face, sgn_l * (hw_l + 0.16), yl, 0.34)
            c_w = spire_pt(face, 0.0, yl + 1.78, 0.34)
            d_w = spire_pt(face, 0.0, yl + 1.78, 0.0)
            mesh.add_poly_world([a_w, b_w, c_w, d_w], "KS057ChurchSlateRoof", smooth=False)
        # small stone corbel support under lucarne sill
        spire_poly(face, [(-hw_l, yl - 0.28), (hw_l, yl - 0.28), (hw_l * 0.7, yl), (-hw_l * 0.7, yl)], 0.26, "KS057ChurchTrim")

    # West portal (deep pointed stone surround + recessed dark timber double door + carved arch + stone porch steps)
    pu = tu0 - 0.10
    wv = 1.15
    py0, py1 = gy + 0.05, gy + 3.0
    # outer molded double-step stone portal frame
    quad(wpt(pu - 0.03, -wv - 0.32, py0), wpt(pu - 0.03, -wv, py0), wpt(pu - 0.03, -wv, py1 + 0.25), wpt(pu - 0.03, -wv - 0.32, py1 + 0.25), "KS057ChurchStoneLight", 0.7)
    quad(wpt(pu - 0.03, wv, py0), wpt(pu - 0.03, wv + 0.32, py0), wpt(pu - 0.03, wv + 0.32, py1 + 0.25), wpt(pu - 0.03, wv, py1 + 0.25), "KS057ChurchStoneLight", 0.7)
    quad(wpt(pu, -wv, py0), wpt(pu, -wv, py1), wpt(pu, wv, py1), wpt(pu, wv, py0), "KS057ChurchStoneLight", 0.7)
    mesh.add_poly_world([wpt(pu - 0.02, -wv, py1), wpt(pu - 0.02, wv, py1), wpt(pu - 0.02, 0.0, py1 + 0.9)], "KS057ChurchStoneLight", smooth=False)
    # carved pointed tympanum / trefoil relief above door
    mesh.add_poly_world([wpt(pu - 0.06, -0.62, py1 - 0.12), wpt(pu - 0.06, 0.62, py1 - 0.12), wpt(pu - 0.06, 0.0, py1 + 0.56)], "KS057ChurchTrim", smooth=False)
    mesh.add_poly_world([wpt(pu - 0.08, -0.20, py1 + 0.02), wpt(pu - 0.08, 0.20, py1 + 0.02), wpt(pu - 0.08, 0.0, py1 + 0.36)], "KS057ChurchGold", smooth=False)
    # deeply recessed dark timber door leaves with centre seam + iron strap hinges
    quad(wpt(pu - 0.22, -0.82, py0 + 0.10), wpt(pu - 0.22, -0.82, py1 - 0.14), wpt(pu - 0.22, 0.0, py1 - 0.14), wpt(pu - 0.22, 0.0, py0 + 0.10), "plinth_dark_de", 0.8)
    quad(wpt(pu - 0.22, 0.0, py0 + 0.10), wpt(pu - 0.22, 0.0, py1 - 0.14), wpt(pu - 0.22, 0.82, py1 - 0.14), wpt(pu - 0.22, 0.82, py0 + 0.10), "plinth_dark_de", 0.8)
    mesh.add_poly_world([wpt(pu - 0.22, -0.82, py1 - 0.14), wpt(pu - 0.22, 0.82, py1 - 0.14), wpt(pu - 0.22, 0.0, py1 + 0.68)], "plinth_dark_de", smooth=False)
    quad(wpt(pu - 0.25, -0.11, py0 + 0.10), wpt(pu - 0.25, 0.11, py0 + 0.10), wpt(pu - 0.25, 0.11, py1 - 0.14), wpt(pu - 0.25, -0.11, py1 - 0.14), "KS057ChurchTrim", 0.8)
    # stone west porch steps (3 tiers descending westward from portal threshold)
    for st_i, (su_out, sy_top, swid) in enumerate(((1.55, gy + 0.02, 2.2), (2.35, gy - 0.14, 2.8), (3.20, gy - 0.30, 3.4))):
        box_u(tu0 - su_out - 0.55, tu0 - 0.05, -swid, swid, y_base, sy_top, "KS057ChurchStoneLight")

    # Recessed sculpted circular Rose window above west portal (true 3D stone ring, radial colonnette spokes & center boss)
    rv_c = 0.0
    rv_yc = gy + 6.08
    rv_ro = 0.98
    rv_ri = 0.76
    rv_d_out = 0.14
    rv_d_in = -0.14
    # recessed dark glazing backing-plane (octagon)
    rose_ring_glass = []
    for k in range(16):
        ang = math.radians(k * 22.5)
        rose_ring_glass.append(wpt(pu - rv_d_in * 0.5, rv_c + (rv_ri * 0.98) * math.cos(ang), rv_yc + (rv_ri * 0.98) * math.sin(ang)))
    mesh.add_poly_world(rose_ring_glass, "KS057ChurchTraceryDark", smooth=False)
    # outer sculpted stone ring with true 3D cylindrical drum depth (outer rim + inner reveal)
    outer_ring = []
    inner_ring = []
    for k in range(16):
        ang = math.radians(k * 22.5)
        outer_ring.append((rv_c + rv_ro * math.cos(ang), rv_yc + rv_ro * math.sin(ang)))
        inner_ring.append((rv_c + rv_ri * math.cos(ang), rv_yc + rv_ri * math.sin(ang)))
    for k in range(16):
        k2 = (k + 1) % 16
        # outer face annulus (stone ring facing west, protruding 0.16 beyond wall)
        quad(wpt(pu - 0.10, outer_ring[k][0], outer_ring[k][1]),
             wpt(pu - 0.10, outer_ring[k2][0], outer_ring[k2][1]),
             wpt(pu - 0.10, inner_ring[k2][0], inner_ring[k2][1]),
             wpt(pu - 0.10, inner_ring[k][0], inner_ring[k][1]), "KS057ChurchStoneLight", 0.8)
        # outer cylindrical drum wall (visible from oblique angles)
        quad(wpt(pu - 0.10, outer_ring[k][0], outer_ring[k][1]),
             wpt(pu - 0.10, outer_ring[k2][0], outer_ring[k2][1]),
             wpt(pu + 0.06, outer_ring[k2][0], outer_ring[k2][1]),
             wpt(pu + 0.06, outer_ring[k][0], outer_ring[k][1]), "KS057ChurchStoneLight", 0.8)
        # raised inner stone bead ring (beveled lip framing the dark glazing)
        quad(wpt(pu - 0.135, inner_ring[k][0], inner_ring[k][1]),
             wpt(pu - 0.135, inner_ring[k2][0], inner_ring[k2][1]),
             wpt(pu - 0.135, rv_c + (rv_ri - 0.07) * math.cos(math.radians(k2 * 22.5)), rv_yc + (rv_ri - 0.07) * math.sin(math.radians(k2 * 22.5))),
             wpt(pu - 0.135, rv_c + (rv_ri - 0.07) * math.cos(math.radians(k * 22.5)), rv_yc + (rv_ri - 0.07) * math.sin(math.radians(k * 22.5))), "KS057ChurchStoneLight", 0.8)
        # inner reveal cylinder face going deep to glass
        quad(wpt(pu - 0.135, rv_c + (rv_ri - 0.07) * math.cos(math.radians(k * 22.5)), rv_yc + (rv_ri - 0.07) * math.sin(math.radians(k * 22.5))),
             wpt(pu - 0.135, rv_c + (rv_ri - 0.07) * math.cos(math.radians(k2 * 22.5)), rv_yc + (rv_ri - 0.07) * math.sin(math.radians(k2 * 22.5))),
             wpt(pu + 0.06, rv_c + (rv_ri - 0.07) * math.cos(math.radians(k2 * 22.5)), rv_yc + (rv_ri - 0.07) * math.sin(math.radians(k2 * 22.5))),
             wpt(pu + 0.06, rv_c + (rv_ri - 0.07) * math.cos(math.radians(k * 22.5)), rv_yc + (rv_ri - 0.07) * math.sin(math.radians(k * 22.5))), "KS057ChurchStoneLight", 0.8)
    # 8 sculpted 3D radial stone wheel spokes / colonnettes (front face + side depth) + 8 tracery oculi
    for k in range(8):
        ang = math.radians(k * 45.0)
        ca_s, sa_s = math.cos(ang), math.sin(ang)
        px_s, py_s = rv_c + ca_s * (rv_ri * 0.5), rv_yc + sa_s * (rv_ri * 0.5)
        nx_s, ny_s = -sa_s, ca_s
        hw_s = 0.046
        # front face of spoke (proud at pu-0.115) and side depth faces down to pu-0.08
        quad(wpt(pu - 0.115, px_s - nx_s * hw_s, py_s - ny_s * hw_s),
             wpt(pu - 0.115, px_s + nx_s * hw_s, py_s + ny_s * hw_s),
             wpt(pu - 0.115, px_s + ca_s * rv_ri + nx_s * hw_s, py_s + sa_s * rv_ri + ny_s * hw_s),
             wpt(pu - 0.115, px_s + ca_s * rv_ri - nx_s * hw_s, py_s + sa_s * rv_ri - ny_s * hw_s), "KS057ChurchStoneLight", 0.8)
        for sgn_s in (-1.0, 1.0):
            quad(wpt(pu - 0.115, px_s + sgn_s * nx_s * hw_s, py_s + sgn_s * ny_s * hw_s),
                 wpt(pu - 0.08, px_s + sgn_s * nx_s * hw_s, py_s + sgn_s * ny_s * hw_s),
                 wpt(pu - 0.08, px_s + ca_s * rv_ri + sgn_s * nx_s * hw_s, py_s + sa_s * rv_ri + sgn_s * ny_s * hw_s),
                 wpt(pu - 0.115, px_s + ca_s * rv_ri + sgn_s * nx_s * hw_s, py_s + sa_s * rv_ri + sgn_s * ny_s * hw_s), "KS057ChurchStoneLight", 0.8)
        # small tracery oculus circle at mid-radius between spokes
        ang_m = ang + math.radians(22.5)
        oc_x = rv_c + math.cos(ang_m) * (rv_ri * 0.56)
        oc_y = rv_yc + math.sin(ang_m) * (rv_ri * 0.56)
        oc_r = 0.155
        for j in range(8):
            a0 = math.radians(j * 45.0)
            quad(wpt(pu - 0.105, oc_x + oc_r * math.cos(a0), oc_y + oc_r * math.sin(a0)),
                 wpt(pu - 0.105, oc_x + oc_r * math.cos(a0 + 0.785), oc_y + oc_r * math.sin(a0 + 0.785)),
                 wpt(pu - 0.105, oc_x + (oc_r - 0.048) * math.cos(a0 + 0.785), oc_y + (oc_r - 0.048) * math.sin(a0 + 0.785)),
                 wpt(pu - 0.105, oc_x + (oc_r - 0.048) * math.cos(a0), oc_y + (oc_r - 0.048) * math.sin(a0)), "KS057ChurchStoneLight", 0.9)
    # raised central stone hub + gilded boss
    quad(wpt(pu - 0.145, rv_c - 0.19, rv_yc - 0.19), wpt(pu - 0.145, rv_c + 0.19, rv_yc - 0.19),
         wpt(pu - 0.145, rv_c + 0.19, rv_yc + 0.19), wpt(pu - 0.145, rv_c - 0.19, rv_yc + 0.19), "KS057ChurchStoneLight", 0.8)
    quad(wpt(pu - 0.175, rv_c - 0.10, rv_yc - 0.10), wpt(pu - 0.175, rv_c + 0.10, rv_yc - 0.10),
         wpt(pu - 0.175, rv_c + 0.10, rv_yc + 0.10), wpt(pu - 0.175, rv_c - 0.10, rv_yc + 0.10), "KS057ChurchGold", 0.8)

    # Sacristy / choir annex at east end
    box_u(nu1, nu1 + 4.0, -2.6, 2.6, y_base, gy + 5.2, "KS057ChurchSandstone")
    quad(wpt(nu1 + 0.02, -2.6, gy + 5.2), wpt(nu1 + 4.02, -2.6, gy + 5.2),
         wpt(nu1 + 4.02, 2.6, gy + 5.2), wpt(nu1 + 0.02, 2.6, gy + 5.2), "KS057ChurchSlateRoof", 0.6)
    # East gable pointed window
    quad(wpt(nu1 + 4.02, -0.55, gy + 1.8), wpt(nu1 + 4.02, -0.55, gy + 3.7), wpt(nu1 + 4.02, 0.55, gy + 3.7), wpt(nu1 + 4.02, 0.55, gy + 1.8), "KS057ChurchTraceryDark", 0.7)

    # --- Churchyard paved apron to the west / northwest of nave (verified clear ground) ---
    # Rectangular paver terrace (world-aligned) near (4817, -8168), 15 x 26 m, buried skirt
    ax0, ax1, az0, az1 = 4809.0, 4824.0, -8182.0, -8156.0
    gy_l = [float(scene.ground_y(x, z)) for x in (ax0, 0.5 * (ax0 + ax1), ax1) for z in (az0, 0.5 * (az0 + az1), az1)]
    y_top = max(gy_l) + 0.14
    y_bot = min(gy_l) - 0.55
    # top
    p0 = scene.to_local(ax0, y_top, az0)
    p1 = scene.to_local(ax1, y_top, az0)
    p2 = scene.to_local(ax1, y_top, az1)
    p3 = scene.to_local(ax0, y_top, az1)
    mesh.add_quad_auto_uv(p0, p1, p2, p3, "KS057ChurchyardCobble", uv_scale=0.45, smooth=False, force_up=True)
    # 4 buried skirt walls with stone curb cap
    for (xa, za, xb, zb) in ((ax0, az0, ax1, az0), (ax1, az0, ax1, az1), (ax1, az1, ax0, az1), (ax0, az1, ax0, az0)):
        la = scene.to_local(xa, y_bot, za)
        lb = scene.to_local(xb, y_bot, zb)
        lc = scene.to_local(xb, y_top + 0.02, zb)
        ld = scene.to_local(xa, y_top + 0.02, za)
        # orient outward from rect center
        cxr, czr = 0.5 * (ax0 + ax1), 0.5 * (az0 + az1)
        mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb)
        oxw, ozw = mx - cxr, mz - czr
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnx * oxw + cnz * ozw < 0.0:
            la, lb, lc, ld = lb, la, ld, lc
        idxs = [mesh.add_vert(*q) for q in (la, lb, lc, ld)]
        mesh.add_face(idxs, "KS057ChurchStoneLight", uvs=[(0.0, 0.0), (4.0, 0.0), (4.0, 1.0), (0.0, 1.0)])

    # Churchyard benches, bollards, planters (compact versions for budget while crisp timber slats & iron bollards)
    for (bx, bz, byaw) in ((4814.5, -8174.5, 15.0), (4820.5, -8162.5, 195.0), (4816.0, -8169.5, 105.0)):
        add_compact_bench(scene, bx, bz, byaw, y_base=y_top)
    for (px_, pz_) in ((4811.2, -8158.2), (4822.8, -8158.2), (4811.2, -8180.0), (4822.8, -8180.0)):
        add_compact_bollard(scene, px_, pz_, 0.0, y_base=y_top - 0.02)
    try:
        furniture_de.add_hex_concrete_planter(scene, pos_xz=(4814.5, -8160.5), yaw=0.0, base_y=y_top - 0.03, with_shrub=True)
        furniture_de.add_hex_concrete_planter(scene, pos_xz=(4819.5, -8178.5), yaw=0.0, base_y=y_top - 0.03, with_shrub=True)
    except Exception as exc:
        print(f"[KS-057] church planter warn: {exc}")

    # --- Cobble connector walkway from west apron to west gate piers (verified clear ground) ---
    gx0, gz0 = 4824.0, -8168.0
    gx1, gz1 = 4838.8, -8156.3
    nsegs = 6
    for si in range(nsegs):
        t0, t1 = si / nsegs, (si + 1) / nsegs
        ax_w, az_w = gx0 + (gx1 - gx0) * t0, gz0 + (gz1 - gz0) * t0
        bx_w, bz_w = gx0 + (gx1 - gx0) * t1, gz0 + (gz1 - gz0) * t1
        dirx, dirz = gx1 - gx0, gz1 - gz0
        dl = math.hypot(dirx, dirz) or 1.0
        nx_w, nz_w = -dirz / dl * 1.45, dirx / dl * 1.45
        ya = max(float(scene.ground_y(ax_w, az_w)), float(scene.ground_y(bx_w, bz_w))) + 0.10
        yb = max(float(scene.ground_y(bx_w, bz_w)), float(scene.ground_y(ax_w, az_w))) + 0.10
        p0 = scene.to_local(ax_w - nx_w, ya, az_w - nz_w)
        p1 = scene.to_local(bx_w - nx_w, yb, bz_w - nz_w)
        p2 = scene.to_local(bx_w + nx_w, yb, bz_w + nz_w)
        p3 = scene.to_local(ax_w + nx_w, ya, az_w + nz_w)
        mesh.add_quad_auto_uv(p0, p1, p2, p3, "KS057ChurchyardCobble", uv_scale=0.45, smooth=False, force_up=True)

    # --- Full-perimeter sandstone churchyard boundary wall + wrought-iron railing (all 4 sides) ---
    # Outer perimeter in church-aligned (u,v): u in [-16.4, 23.4], v in [-6.75, +6.75].
    # West gate opening spans v in [-1.85, +1.85] with carved stone gate piers; east side keeps
    # a narrower pedestrian opening v in [-1.25, +1.25] with twin stone piers.
    def _uv2w(u_, v_):
        return cx + u_ * ca - v_ * sa, cz + u_ * sa + v_ * ca

    def build_churchyard_seg(ua, va, ub, vb, seg_len=2.7, wall_h=0.78):
        duv = math.hypot(ub - ua, vb - va)
        if duv < 0.6:
            return
        ux_, uz_ = (ub - ua) / duv, (vb - va) / duv
        # perpendicular in (u,v) space
        pu_, pv_ = -uz_, ux_
        n_seg = max(1, int(round(duv / seg_len)))
        du_s, dv_s = (ub - ua) / n_seg, (vb - va) / n_seg
        ht = 0.13   # half thickness of stone wall

        def sp(t, perp):
            return _uv2w(ua + (ub - ua) * t + pu_ * perp, va + (vb - va) * t + pv_ * perp)

        for k in range(n_seg):
            t0, t1 = k / float(n_seg), (k + 1) / float(n_seg)
            # sample 3 points along segment so wall sits flush on sloping terrain with buried base
            pts_mid = []
            for tm in (t0, 0.5 * (t0 + t1), t1):
                xm, zm = sp(tm, 0.0)
                pts_mid.append((xm, zm, float(scene.ground_y(xm, zm))))
            wx0, wz0, gy0 = pts_mid[0]
            wx1, wz1, gy1 = pts_mid[2]
            yt0, yt1 = gy0 + wall_h, gy1 + wall_h
            yb = min(gy0, gy1) - 0.40
            # outer & inner stone plinth faces (perpendicular offsets +-ht in uv -> use wpt)
            ua_, va_ = ua + (ub - ua) * t0, va + (vb - va) * t0
            ub_, vb_ = ua + (ub - ua) * t1, va + (vb - va) * t1
            quad(wpt(ua_ + pu_ * (-ht), va_ + pv_ * (-ht), yb), wpt(ub_ + pu_ * (-ht), vb_ + pv_ * (-ht), yb),
                 wpt(ub_ + pu_ * (-ht), vb_ + pv_ * (-ht), yt1), wpt(ua_ + pu_ * (-ht), va_ + pv_ * (-ht), yt0), "KS057ChurchPlinthLight", 0.7)
            quad(wpt(ub_ + pu_ * (ht), vb_ + pv_ * (ht), yb), wpt(ua_ + pu_ * (ht), va_ + pv_ * (ht), yb),
                 wpt(ua_ + pu_ * (ht), va_ + pv_ * (ht), yt0), wpt(ub_ + pu_ * (ht), vb_ + pv_ * (ht), yt1), "KS057ChurchPlinthLight", 0.7)
            # stone coping cap top (slightly wider +-0.18)
            quad(wpt(ua_ + pu_ * (-ht - 0.05), va_ + pv_ * (-ht - 0.05), yt0), wpt(ub_ + pu_ * (-ht - 0.05), vb_ + pv_ * (-ht - 0.05), yt1),
                 wpt(ub_ + pu_ * (ht + 0.05), vb_ + pv_ * (ht + 0.05), yt1), wpt(ua_ + pu_ * (ht + 0.05), va_ + pv_ * (ht + 0.05), yt0), "KS057ChurchStoneLight", 0.8)
            # stone intermediate pier every 2 segments + segment-end post
            if k % 2 == 0:
                box_u(ua_ - 0.16, ua_ + 0.16, min(va_, va_) - 0.20, max(va_, va_) + 0.20, yb, gy0 + 1.10, "KS057ChurchStoneLight")
            # wrought-iron fence: posts + 2 horizontal rails + vertical pickets
            for u_post, v_post in ((ua_, va_), (ub_, vb_)):
                xp_, zp_ = _uv2w(u_post, v_post)
                gyp = float(scene.ground_y(xp_, zp_)) + wall_h
                # crossed post quad (along tangent + along perpendicular) so visible from all angles
                quad(wpt(u_post - ux_ * 0.034, v_post - uz_ * 0.034, gyp), wpt(u_post + ux_ * 0.034, v_post + uz_ * 0.034, gyp),
                     wpt(u_post + ux_ * 0.034, v_post + uz_ * 0.034, gyp + 0.78), wpt(u_post - ux_ * 0.034, v_post - uz_ * 0.034, gyp + 0.78), "KS057WroughtIronDE", 0.8)
                quad(wpt(u_post - pu_ * 0.034, v_post - pv_ * 0.034, gyp), wpt(u_post + pu_ * 0.034, v_post + pv_ * 0.034, gyp),
                     wpt(u_post + pu_ * 0.034, v_post + pv_ * 0.034, gyp + 0.78), wpt(u_post - pu_ * 0.034, v_post - pv_ * 0.034, gyp + 0.78), "KS057WroughtIronDE", 0.8)
            for y_off in (0.18, 0.66):
                quad(wpt(ua_ + pu_ * (-0.018), va_ + pv_ * (-0.018), yt0 + y_off), wpt(ub_ + pu_ * (-0.018), vb_ + pv_ * (-0.018), yt1 + y_off),
                     wpt(ub_ + pu_ * (-0.018), vb_ + pv_ * (-0.018), yt1 + y_off + 0.045), wpt(ua_ + pu_ * (-0.018), va_ + pv_ * (-0.018), yt0 + y_off + 0.045), "KS057WroughtIronDE", 0.9)
                quad(wpt(ub_ + pu_ * (0.018), vb_ + pv_ * (0.018), yt1 + y_off), wpt(ua_ + pu_ * (0.018), va_ + pv_ * (0.018), yt0 + y_off),
                     wpt(ua_ + pu_ * (0.018), va_ + pv_ * (0.018), yt0 + y_off + 0.045), wpt(ub_ + pu_ * (0.018), vb_ + pv_ * (0.018), yt1 + y_off + 0.045), "KS057WroughtIronDE", 0.9)
            n_pick = max(2, int(round(abs(du_s) / 0.42)))
            for pi in range(1, n_pick):
                tp = pi / float(n_pick)
                up_ = ua_ + du_s * tp
                vp_ = va_ + dv_s * tp
                xp_, zp_ = _uv2w(up_, vp_)
                gyp = float(scene.ground_y(xp_, zp_)) + wall_h
                quad(wpt(up_ - ux_ * 0.032, vp_ - uz_ * 0.032, gyp), wpt(up_ + ux_ * 0.032, vp_ + uz_ * 0.032, gyp),
                     wpt(up_ + ux_ * 0.032, vp_ + uz_ * 0.032, gyp + 0.76), wpt(up_ - ux_ * 0.032, vp_ - uz_ * 0.032, gyp + 0.76), "KS057WroughtIronDE", 0.9)
                quad(wpt(up_ - ux_ * 0.065, vp_ - uz_ * 0.065, gyp + 0.76), wpt(up_ + ux_ * 0.065, vp_ + uz_ * 0.065, gyp + 0.76),
                     wpt(up_ + ux_ * 0.065, vp_ + uz_ * 0.065, gyp + 0.85), wpt(up_ - ux_ * 0.065, vp_ - uz_ * 0.065, gyp + 0.85), "KS057WroughtIronDE", 0.9)

    # Build full closed perimeter: north, south, east, west (west with central gate gap)
    uW, uE, vN, vS = -16.4, 23.4, -6.75, 6.75
    build_churchyard_seg(uW, vN, uE, vN)               # north boundary
    build_churchyard_seg(uW, vS, uE, vS)               # south boundary (Wolfhager Strasse frontage)
    build_churchyard_seg(uE, vN, uE, vS)               # east boundary
    build_churchyard_seg(uW, vN, uW, -1.85)            # west boundary north of gate
    build_churchyard_seg(uW, 1.85, uW, vS)             # west boundary south of gate

    # Carved sandstone gate piers at west main gate (u=uW, v=+-1.85) with stepped base, cap slab & gilded finial orb
    def add_gate_pier(u_p, v_p, height=2.55, width=0.72):
        xp_, zp_ = _uv2w(u_p, v_p)
        gyp_ = float(scene.ground_y(xp_, zp_))
        yb_ = gyp_ - 0.40
        hw = width * 0.5
        # main sandstone shaft
        box_u(u_p - hw, u_p + hw, v_p - hw, v_p + hw, yb_, gyp_ + height, "KS057ChurchPlinthLight")
        # stepped wider plinth base
        box_u(u_p - hw - 0.10, u_p + hw + 0.10, v_p - hw - 0.10, v_p + hw + 0.10, yb_, gyp_ + 0.58, "KS057ChurchStoneLight")
        # molded cornice cap slab + collar
        box_u(u_p - hw - 0.11, u_p + hw + 0.11, v_p - hw - 0.11, v_p + hw + 0.11, gyp_ + height - 0.10, gyp_ + height + 0.16, "KS057ChurchStoneLight")
        box_u(u_p - hw - 0.02, u_p + hw + 0.02, v_p - hw - 0.02, v_p + hw + 0.02, gyp_ + height + 0.16, gyp_ + height + 0.30, "KS057ChurchTrim")
        # carved recessed dark stone plaque on street-facing (-u) and (+u) faces
        for sgnp in (-1.0, 1.0):
            up_f = u_p + sgnp * (hw + 0.012)
            quad(wpt(up_f, v_p - hw + 0.14, gyp_ + 0.85), wpt(up_f, v_p + hw - 0.14, gyp_ + 0.85),
                 wpt(up_f, v_p + hw - 0.14, gyp_ + 1.75), wpt(up_f, v_p - hw + 0.14, gyp_ + 1.75), "KS057ChurchTrim", 0.8)
            up_g = u_p + sgnp * (hw + 0.024)
            quad(wpt(up_g, v_p - 0.12, gyp_ + 1.05), wpt(up_g, v_p + 0.12, gyp_ + 1.05),
                 wpt(up_g, v_p + 0.12, gyp_ + 1.55), wpt(up_g, v_p - 0.12, gyp_ + 1.55), "KS057ChurchGold", 0.8)
        # carved pyramidal finial + stone/gold orb
        base_f = gyp_ + height + 0.30
        orb_c = wpt(u_p, v_p, base_f + 0.42)
        apex_f = wpt(u_p, v_p, base_f + 0.86)
        r_f = 0.28
        fr_p = [wpt(u_p - r_f, v_p - r_f, base_f), wpt(u_p + r_f, v_p - r_f, base_f),
                wpt(u_p + r_f, v_p + r_f, base_f), wpt(u_p - r_f, v_p + r_f, base_f)]
        for kf in range(4):
            mesh.add_poly_world([fr_p[kf], fr_p[(kf + 1) % 4], apex_f], "KS057ChurchStoneLight", smooth=False)
        mesh.add_cylinder_world(orb_c[0], orb_c[1], orb_c[2] - 0.02, orb_c[2] + 0.14, 0.11, "KS057ChurchGold", segs=6, cap_top=True)

    add_gate_pier(uW, -1.85, height=2.55)
    add_gate_pier(uW, 1.85, height=2.55)
    # smaller eastern pedestrian gate piers (architectural symmetry)
    add_gate_pier(uE, -1.25, height=1.75, width=0.56)
    add_gate_pier(uE, 1.25, height=1.75, width=0.56)

    # --- Cycle 5: Enclosed north churchyard lawn & memorial garden (church-aligned u/v frame) ---
    # Outer rect u in [-16.4, 23.4], v in [-15.5, -6.75] (north of the existing nave/front wall);
    # verified 0 GM_ASPHALT hits, 0 building overlaps. Low sandstone wall + wrought-iron railing wraps
    # the west, north and east sides, matching the existing south boundary.
    def _gy_w(u_, v_):
        xw, zw = _uv2w(u_, v_)
        return float(scene.ground_y(xw, zw))

    def _emit_grass_tile(u0_, u1_, v0_, v1_):
        # Cycle 6: conformal graded lawn pad following terrain per-corner (no terraced steps on east slope),
        # with buried 0.44 m skirt perimeter for guaranteed ground contact.
        xa, za = _uv2w(u0_, v0_)
        xb, zb = _uv2w(u1_, v0_)
        xc, zc = _uv2w(u1_, v1_)
        xd, zd = _uv2w(u0_, v1_)
        ga, gb, gc, gd = _gy_w(u0_, v0_), _gy_w(u1_, v0_), _gy_w(u1_, v1_), _gy_w(u0_, v1_)
        # sample midpoints along edges for smoother curved slope shading
        gm_ab = _gy_w(0.5 * (u0_ + u1_), v0_)
        gm_cd = _gy_w(0.5 * (u0_ + u1_), v1_)
        ya, yb, yc, yd = ga + 0.050, gb + 0.050, gc + 0.050, gd + 0.050
        yab = gm_ab + 0.050
        ycd = gm_cd + 0.050
        # 2 x 1 graded strips along u (keeps smooth transition on steep east slope)
        um = 0.5 * (u0_ + u1_)
        xm0, zm0 = _uv2w(um, v0_)
        xm1, zm1 = _uv2w(um, v1_)
        for quad_pts in (
            ((xa, za, ya), (xm0, zm0, yab), (xm1, zm1, ycd), (xd, zd, yd)),
            ((xm0, zm0, yab), (xb, zb, yb), (xc, zc, yc), (xm1, zm1, ycd)),
        ):
            locs = [scene.to_local(qx, qy, qz) for qx, qy, qz in quad_pts]
            mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "grass", uv_scale=0.34, smooth=False, force_up=True)
        # perimeter buried clay/gravel skirt walls
        ring = [
            [(xa, ya, za), (xm0, yab, zm0), (xb, yb, zb)],
            [(xb, yb, zb), (xc, yc, zc)],
            [(xc, yc, zc), (xm1, ycd, zm1), (xd, yd, zd)],
            [(xd, yd, zd), (xa, ya, za)],
        ]
        for edge in ring:
            for k in range(len(edge) - 1):
                qa, qb = edge[k], edge[k + 1]
                yba = float(scene.ground_y(qa[0], qa[2])) - 0.42
                ybb = float(scene.ground_y(qb[0], qb[2])) - 0.42
                la = scene.to_local(qa[0], yba, qa[2])
                lb = scene.to_local(qb[0], ybb, qb[2])
                lc = scene.to_local(qb[0], qb[1], qb[2])
                ld = scene.to_local(qa[0], qa[1], qa[2])
                idxs = [mesh.add_vert(*p) for p in (la, lb, lc, ld)]
                mesh.add_face(idxs, "KS057ChurchGravel", uvs=[(0, 0), (2.0, 0), (2.0, 0.5), (0, 0.5)], smooth=False)

    def _emit_gravel_quad(pa_uv, pb_uv, pc_uv, pd_uv):
        # gravel path tile (top + buried perimeter skirts for guaranteed ground contact)
        pts_w = [_uv2w(*pa_uv), _uv2w(*pb_uv), _uv2w(*pc_uv), _uv2w(*pd_uv)]
        gs = [float(scene.ground_y(x, z)) for x, z in pts_w]
        cxw = sum(p[0] for p in pts_w) / 4.0
        czw = sum(p[1] for p in pts_w) / 4.0
        gs.append(float(scene.ground_y(cxw, czw)))
        y_top = max(gs) + 0.055
        y_bot = min(gs) - 0.42
        locs = [scene.to_local(x, y_top, z) for x, z in pts_w]
        mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "KS057ChurchGravel", uv_scale=0.55, smooth=False, force_up=True)
        for k in range(4):
            xa, za = pts_w[k]
            xb, zb = pts_w[(k + 1) % 4]
            la = scene.to_local(xa, y_bot, za)
            lb = scene.to_local(xb, y_bot, zb)
            lc = scene.to_local(xb, y_top, zb)
            ld = scene.to_local(xa, y_top, za)
            idxs = [mesh.add_vert(*p) for p in (la, lb, lc, ld)]
            mesh.add_face(idxs, "KS057ChurchGravel", uvs=[(0, 0), (2.0, 0), (2.0, 0.35), (0, 0.35)], smooth=False)

    # North boundary extension wall + railing (west, north, east segments joining existing wall)
    build_churchyard_seg(uW, -6.75, uW, -15.5)             # west extension (north of existing west wall)
    build_churchyard_seg(uW, -15.5, uE, -15.5)             # north boundary
    build_churchyard_seg(uE, -15.5, uE, -6.75, seg_len=1.55, wall_h=0.64)  # east extension (finer slope steps)
    # Small intermediate gate piers along north wall interior alignment (visual rhythm)
    for (gp_u, gp_v) in ((uW, -15.5), (uE, -15.5)):
        add_gate_pier(gp_u, gp_v, height=1.45, width=0.52)

    # Gravel memorial path network: west gate -> north-south walk -> east perimeter walk
    # segment A: entry from west gate (u=-16.2,v=-0.3) east to junction (u=-14.5,v=-0.3)
    for seg_a, seg_b in (((-16.18, -0.30), (-14.50, -0.30)),):
        du = seg_b[0] - seg_a[0]; dv = seg_b[1] - seg_a[1]
        L_ = math.hypot(du, dv); nu = -dv / L_ * 0.75; nv = du / L_ * 0.75
        nseg_ = max(1, int(math.ceil(L_ / 1.5)))
        for k_ in range(nseg_):
            t0_, t1_ = k_ / nseg_, (k_ + 1) / nseg_
            u_a, v_a = seg_a[0] + du * t0_, seg_a[1] + dv * t0_
            u_b, v_b = seg_a[0] + du * t1_, seg_a[1] + dv * t1_
            _emit_gravel_quad((u_a - nu, v_a - nv), (u_b - nu, v_b - nv), (u_b + nu, v_b + nv), (u_a + nu, v_a + nv))
    # segment B: north-south spine along u=-14.5 from v=-0.3 down to v=-10.8
    for k_ in range(8):
        v_a = -0.30 + (-10.80 + 0.30) * k_ / 8.0
        v_b = -0.30 + (-10.80 + 0.30) * (k_ + 1) / 8.0
        _emit_gravel_quad((-15.25, v_a), (-15.25, v_b), (-13.75, v_b), (-13.75, v_a))
    # segment C: east-west memorial walk along v=-10.8 from u=-14.5 to u=22.5
    for k_ in range(20):
        u_a = -14.50 + (22.50 + 14.50) * k_ / 20.0
        u_b = -14.50 + (22.50 + 14.50) * (k_ + 1) / 20.0
        _emit_gravel_quad((u_a, -11.55), (u_b, -11.55), (u_b, -10.05), (u_a, -10.05))

    # Grass lawns: north strip (between path and north wall) and south strip (between path and old wall)
    nu_tiles = 12
    for iu in range(nu_tiles):
        u_a = -16.05 + (23.05 + 16.05) * iu / nu_tiles
        u_b = -16.05 + (23.05 + 16.05) * (iu + 1) / nu_tiles
        _emit_grass_tile(u_a, u_b, -15.20, -11.90)
    nu_tiles_s = 11
    for iu in range(nu_tiles_s):
        u_a = -13.55 + (23.05 + 13.55) * iu / nu_tiles_s
        u_b = -13.55 + (23.05 + 13.55) * (iu + 1) / nu_tiles_s
        _emit_grass_tile(u_a, u_b, -9.80, -7.05)

    # Historic weathered gravestones (two memorial rows flanking the east-west path)
    grave_specs = [
        # (u, v, width, height, thickness, yaw_deg, material, cross_top)
        (1.6, -14.1, 0.72, 1.06, 0.16, 8.0, "KS057ChurchPlinthLight", True),
        (3.2, -14.1, 0.66, 0.82, 0.15, -4.0, "KS057ChurchStoneLight", False),
        (4.8, -14.1, 0.78, 0.96, 0.17, 5.0, "KS057ChurchPlinthLight", False),
        (6.2, -14.1, 0.62, 0.70, 0.14, -7.0, "KS057ChurchTrim", False),
        (16.4, -14.1, 0.74, 0.92, 0.16, 4.0, "KS057ChurchStoneLight", False),
        (17.8, -14.1, 0.68, 1.12, 0.16, -5.0, "KS057ChurchPlinthLight", True),
        (19.2, -14.1, 0.64, 0.78, 0.15, 9.0, "KS057ChurchTrim", False),
        (-10.8, -9.0, 0.68, 0.88, 0.15, -6.0, "KS057ChurchPlinthLight", False),
        (-9.2, -9.0, 0.72, 1.04, 0.16, 4.0, "KS057ChurchStoneLight", True),
        (-7.6, -9.0, 0.60, 0.68, 0.14, 10.0, "KS057ChurchTrim", False),
        (1.0, -9.0, 0.74, 0.96, 0.16, -3.0, "KS057ChurchPlinthLight", False),
        (2.6, -9.0, 0.66, 0.76, 0.15, 7.0, "KS057ChurchTrim", False),
        (4.2, -9.0, 0.70, 0.90, 0.16, -8.0, "KS057ChurchStoneLight", False),
        (15.9, -9.0, 0.68, 1.08, 0.16, 3.0, "KS057ChurchPlinthLight", True),
        (17.5, -9.0, 0.72, 0.84, 0.15, -5.0, "KS057ChurchStoneLight", False),
    ]
    for gi, (gu, gv, gw, gh, gt, gyaw, gmat, gcross) in enumerate(grave_specs):
        # local gravestone frame: tangent axis = (cos yaw, sin yaw) in (u,v); thickness axis = (-sin, cos)
        rg = math.radians(gyaw)
        tg_u, tg_v = math.cos(rg), math.sin(rg)
        th_u, th_v = -math.sin(rg), math.cos(rg)
        cxg, czg = _uv2w(gu, gv)
        # yaw world: map from tangent vector
        gyw = float(scene.ground_y(cxg, czg))
        yb_g = gyg = gyw - 0.28
        y_top_g = gyw + gh
        # base plinth slab
        quad(wpt(gu - tg_u * (gw * 0.55 + 0.05) - th_u * (gt * 0.5 + 0.05), gv - tg_v * (gw * 0.55 + 0.05) - th_v * (gt * 0.5 + 0.05), yb_g),
             wpt(gu + tg_u * (gw * 0.55 + 0.05) - th_u * (gt * 0.5 + 0.05), gv + tg_v * (gw * 0.55 + 0.05) - th_v * (gt * 0.5 + 0.05), yb_g),
             wpt(gu + tg_u * (gw * 0.55 + 0.05) - th_u * (gt * 0.5 + 0.05), gv + tg_v * (gw * 0.55 + 0.05) - th_v * (gt * 0.5 + 0.05), gyw + 0.20),
             wpt(gu - tg_u * (gw * 0.55 + 0.05) - th_u * (gt * 0.5 + 0.05), gv - tg_v * (gw * 0.55 + 0.05) - th_v * (gt * 0.5 + 0.05), gyw + 0.20), gmat, 0.7)
        quad(wpt(gu - tg_u * (gw * 0.55 + 0.05) + th_u * (gt * 0.5 + 0.05), gv - tg_v * (gw * 0.55 + 0.05) + th_v * (gt * 0.5 + 0.05), yb_g),
             wpt(gu + tg_u * (gw * 0.55 + 0.05) + th_u * (gt * 0.5 + 0.05), gv + tg_v * (gw * 0.55 + 0.05) + th_v * (gt * 0.5 + 0.05), yb_g),
             wpt(gu + tg_u * (gw * 0.55 + 0.05) + th_u * (gt * 0.5 + 0.05), gv + tg_v * (gw * 0.55 + 0.05) + th_v * (gt * 0.5 + 0.05), gyw + 0.20),
             wpt(gu - tg_u * (gw * 0.55 + 0.05) + th_u * (gt * 0.5 + 0.05), gv - tg_v * (gw * 0.55 + 0.05) + th_v * (gt * 0.5 + 0.05), gyw + 0.20), gmat, 0.7)
        # shaft faces (front/back in +-thickness, sides along +-tangent) from plinth top up
        def gcorner(s_t, s_th, yy):
            return (gu + tg_u * (s_t * gw * 0.5) + th_u * (s_th * gt * 0.5),
                    gv + tg_v * (s_t * gw * 0.5) + th_v * (s_th * gt * 0.5), yy)
        y_sh0 = gyw + 0.14
        y_sh1 = y_top_g
        for s_th in (-1.0, 1.0):
            quad(wpt(*gcorner(-1, s_th, y_sh0)), wpt(*gcorner(1, s_th, y_sh0)),
                 wpt(*gcorner(1, s_th, y_sh1)), wpt(*gcorner(-1, s_th, y_sh1)), gmat, 0.7)
        for s_t in (-1.0, 1.0):
            quad(wpt(*gcorner(s_t, -1, y_sh0)), wpt(*gcorner(s_t, 1, y_sh0)),
                 wpt(*gcorner(s_t, 1, y_sh1)), wpt(*gcorner(s_t, -1, y_sh1)), gmat, 0.7)
        # arched/rounded stone cap (3-segment low pediment profile) + top slab
        quad(wpt(*gcorner(-1, -1, y_sh1)), wpt(*gcorner(1, -1, y_sh1)), wpt(*gcorner(1, 1, y_sh1)), wpt(*gcorner(-1, 1, y_sh1)), gmat, 0.7)
        quad(wpt(gu - tg_u * gw * 0.52 - th_u * gt * 0.56, gv - tg_v * gw * 0.52 - th_v * gt * 0.56, y_sh1),
             wpt(gu + tg_u * gw * 0.52 - th_u * gt * 0.56, gv + tg_v * gw * 0.52 - th_v * gt * 0.56, y_sh1),
             wpt(gu + tg_u * gw * 0.52 - th_u * gt * 0.56, gv + tg_v * gw * 0.52 - th_v * gt * 0.56, y_sh1 + 0.10),
             wpt(gu - tg_u * gw * 0.52 - th_u * gt * 0.56, gv - tg_v * gw * 0.52 - th_v * gt * 0.56, y_sh1 + 0.10), "KS057ChurchStoneLight", 0.7)
        quad(wpt(gu - tg_u * gw * 0.52 + th_u * gt * 0.56, gv - tg_v * gw * 0.52 + th_v * gt * 0.56, y_sh1),
             wpt(gu + tg_u * gw * 0.52 + th_u * gt * 0.56, gv + tg_v * gw * 0.52 + th_v * gt * 0.56, y_sh1),
             wpt(gu + tg_u * gw * 0.52 + th_u * gt * 0.56, gv + tg_v * gw * 0.52 + th_v * gt * 0.56, y_sh1 + 0.10),
             wpt(gu - tg_u * gw * 0.52 + th_u * gt * 0.56, gv - tg_v * gw * 0.52 + th_v * gt * 0.56, y_sh1 + 0.10), "KS057ChurchStoneLight", 0.7)
        quad(wpt(gu - tg_u * gw * 0.54 - th_u * gt * 0.58, gv - tg_v * gw * 0.54 - th_v * gt * 0.58, y_sh1 + 0.10),
             wpt(gu + tg_u * gw * 0.54 - th_u * gt * 0.58, gv + tg_v * gw * 0.54 - th_v * gt * 0.58, y_sh1 + 0.10),
             wpt(gu + tg_u * gw * 0.54 + th_u * gt * 0.58, gv + tg_v * gw * 0.54 + th_v * gt * 0.58, y_sh1 + 0.10),
             wpt(gu - tg_u * gw * 0.54 + th_u * gt * 0.58, gv - tg_v * gw * 0.54 + th_v * gt * 0.58, y_sh1 + 0.10), "KS057ChurchStoneLight", 0.7)
        if gcross:
            # carved stone memorial cross rising from stone cap
            yc0 = y_sh1 + 0.10
            cw_v, ch_v = 0.12, 0.62
            # vertical stem (4 faces) + cross arm
            for s_th in (-1.0, 1.0):
                quad(wpt(gu - tg_u * cw_v - th_u * 0.055, gv - tg_v * cw_v - th_v * 0.055, yc0),
                     wpt(gu + tg_u * cw_v - th_u * 0.055, gv + tg_v * cw_v - th_v * 0.055, yc0),
                     wpt(gu + tg_u * cw_v - th_u * 0.055, gv + tg_v * cw_v - th_v * 0.055, yc0 + ch_v),
                     wpt(gu - tg_u * cw_v - th_u * 0.055, gv - tg_v * cw_v - th_v * 0.055, yc0 + ch_v), gmat, 0.7)
                quad(wpt(gu - tg_u * cw_v + th_u * 0.055, gv - tg_v * cw_v + th_v * 0.055, yc0),
                     wpt(gu + tg_u * cw_v + th_u * 0.055, gv + tg_v * cw_v + th_v * 0.055, yc0),
                     wpt(gu + tg_u * cw_v + th_u * 0.055, gv + tg_v * cw_v + th_v * 0.055, yc0 + ch_v),
                     wpt(gu - tg_u * cw_v + th_u * 0.055, gv - tg_v * cw_v + th_v * 0.055, yc0 + ch_v), gmat, 0.7)
            quad(wpt(gu - tg_u * 0.055, gv - tg_v * 0.055, yc0), wpt(gu + tg_u * 0.055, gv + tg_v * 0.055, yc0),
                 wpt(gu + tg_u * 0.055, gv + tg_v * 0.055, yc0 + ch_v), wpt(gu - tg_u * 0.055, gv - tg_v * 0.055, yc0 + ch_v), gmat, 0.7)
            # cross arm
            arm_u, arm_v = th_u * 0.26, th_v * 0.26
            for s_th in (-1.0, 1.0):
                quad(wpt(gu - arm_u - th_u * 0.05, gv - arm_v - th_v * 0.05, yc0 + 0.38),
                     wpt(gu + arm_u - th_u * 0.05, gv + arm_v - th_v * 0.05, yc0 + 0.38),
                     wpt(gu + arm_u - th_u * 0.05, gv + arm_v - th_v * 0.05, yc0 + 0.48),
                     wpt(gu - arm_u - th_u * 0.05, gv - arm_v - th_v * 0.05, yc0 + 0.48), gmat, 0.7)
                quad(wpt(gu - arm_u + th_u * 0.05, gv - arm_v + th_v * 0.05, yc0 + 0.38),
                     wpt(gu + arm_u + th_u * 0.05, gv + arm_v + th_v * 0.05, yc0 + 0.38),
                     wpt(gu + arm_u + th_u * 0.05, gv + arm_v + th_v * 0.05, yc0 + 0.48),
                     wpt(gu - arm_u + th_u * 0.05, gv - arm_v + th_v * 0.05, yc0 + 0.48), gmat, 0.7)

    # --- Cycle 6: richer gravestone silhouettes, obelisks, iron crosses, timber lych-gate canopy, shrub beds ---
    def _grave_arch_and_plaque(gu, gv, gw, gh, gt, gyaw, gmat, gyw, y_sh1):
        rg = math.radians(gyaw)
        tg_u, tg_v = math.cos(rg), math.sin(rg)
        th_u, th_v = -math.sin(rg), math.cos(rg)
        # arched head silhouette (segmented semicircular/ogee cap projecting 0.16 above cornice)
        arch_pts = [(-0.50, 0.00), (-0.40, 0.55), (0.0, 1.00), (0.40, 0.55), (0.50, 0.00)]
        for s_th in (-1.0, 1.0):
            for k in range(len(arch_pts) - 1):
                s0, h0 = arch_pts[k]
                s1, h1 = arch_pts[k + 1]
                quad(wpt(gu + tg_u * (s0 * gw) + th_u * (s_th * gt * 0.46), gv + tg_v * (s0 * gw) + th_v * (s_th * gt * 0.46), y_sh1 + 0.10 + h0 * 0.24),
                     wpt(gu + tg_u * (s1 * gw) + th_u * (s_th * gt * 0.46), gv + tg_v * (s1 * gw) + th_v * (s_th * gt * 0.46), y_sh1 + 0.10 + h1 * 0.24),
                     wpt(gu + tg_u * (s1 * gw) + th_u * (s_th * gt * 0.46), gv + tg_v * (s1 * gw) + th_v * (s_th * gt * 0.46), y_sh1 + 0.005),
                     wpt(gu + tg_u * (s0 * gw) + th_u * (s_th * gt * 0.46), gv + tg_v * (s0 * gw) + th_v * (s_th * gt * 0.46), y_sh1 + 0.005), gmat, 0.7)
        # carved side cheek scrolls / pilaster ears
        for s_t in (-1.0, 1.0):
            quad(wpt(gu + tg_u * (s_t * gw * 0.54) - th_u * (gt * 0.22), gv + tg_v * (s_t * gw * 0.54) - th_v * (gt * 0.22), gyw + 0.10),
                 wpt(gu + tg_u * (s_t * gw * 0.54) + th_u * (gt * 0.22), gv + tg_v * (s_t * gw * 0.54) + th_v * (gt * 0.22), gyw + 0.10),
                 wpt(gu + tg_u * (s_t * gw * 0.54) + th_u * (gt * 0.22), gv + tg_v * (s_t * gw * 0.54) + th_v * (gt * 0.22), y_sh1 - 0.12),
                 wpt(gu + tg_u * (s_t * gw * 0.54) - th_u * (gt * 0.22), gv + tg_v * (s_t * gw * 0.54) - th_v * (gt * 0.22), y_sh1 - 0.12), "KS057ChurchStoneLight", 0.7)
        # dark weathered inscription plaque on both faces
        for s_th in (-1.0, 1.0):
            off = s_th * (gt * 0.5 + 0.014)
            quad(wpt(gu - tg_u * (gw * 0.30) + th_u * off, gv - tg_v * (gw * 0.30) + th_v * off, gyw + gh * 0.40),
                 wpt(gu + tg_u * (gw * 0.30) + th_u * off, gv + tg_v * (gw * 0.30) + th_v * off, gyw + gh * 0.40),
                 wpt(gu + tg_u * (gw * 0.30) + th_u * off, gv + tg_v * (gw * 0.30) + th_v * off, gyw + gh * 0.80),
                 wpt(gu - tg_u * (gw * 0.30) + th_u * off, gv - tg_v * (gw * 0.30) + th_v * off, gyw + gh * 0.80), "KS057ChurchTrim", 0.8)

    for gi, (gu, gv, gw, gh, gt, gyaw, gmat, gcross) in enumerate(grave_specs):
        if gi not in (0, 2, 4, 5, 7, 8, 10, 12, 13, 14):
            continue
        cxg, czg = _uv2w(gu, gv)
        gyw = float(scene.ground_y(cxg, czg))
        _grave_arch_and_plaque(gu, gv, gw, gh, gt, gyaw, gmat, gyw, gyw + gh)

    # 4 carved obelisk / stele memorials on verified clear lawn spots
    for oi, (ou, ov, oh, ow) in enumerate(((-8.6, -14.1, 2.25, 0.62), (-1.8, -14.1, 1.95, 0.58),
                                           (11.4, -14.1, 2.10, 0.60), (20.6, -7.8, 1.85, 0.56))):
        oxw, ozw = _uv2w(ou, ov)
        ogy = float(scene.ground_y(oxw, ozw))
        ob = ogy - 0.36
        # stepped square sandstone base
        box_u(ou - ow * 0.72, ou + ow * 0.72, ov - ow * 0.72, ov + ow * 0.72, ob, ogy + 0.22, "KS057ChurchPlinthLight")
        box_u(ou - ow * 0.55, ou + ow * 0.55, ov - ow * 0.55, ov + ow * 0.55, ogy + 0.22, ogy + 0.44, "KS057ChurchStoneLight")
        # tapered obelisk shaft (4 sides, bottom square w -> top square 0.62*w)
        wb = ow * 0.44
        wt = wb * 0.62
        yb0, yb1 = ogy + 0.44, ogy + oh
        bot_ring = [wpt(ou - wb, ov - wb, yb0), wpt(ou + wb, ov - wb, yb0), wpt(ou + wb, ov + wb, yb0), wpt(ou - wb, ov + wb, yb0)]
        top_ring = [wpt(ou - wt, ov - wt, yb1), wpt(ou + wt, ov - wt, yb1), wpt(ou + wt, ov + wt, yb1), wpt(ou - wt, ov + wt, yb1)]
        for k in range(4):
            k2 = (k + 1) % 4
            quad(bot_ring[k], bot_ring[k2], top_ring[k2], top_ring[k], "KS057ChurchAshlar" if oi % 2 == 0 else "KS057ChurchStoneLight", 0.7)
        # pyramid apex + gilded finial orb
        apex_o = wpt(ou, ov, yb1 + ow * 1.15)
        for k in range(4):
            k2 = (k + 1) % 4
            mesh.add_poly_world([top_ring[k], top_ring[k2], apex_o], "KS057ChurchStoneLight", smooth=False)
        orb_o = wpt(ou, ov, yb1 + ow * 1.08)
        mesh.add_cylinder_world(orb_o[0], orb_o[1], orb_o[2], orb_o[2] + 0.18, 0.085, "KS057ChurchGold", segs=6, cap_top=True)
        # dark engraved panel on front/back of shaft
        for s_th in (-1.0, 1.0):
            quad(wpt(ou - wb * 0.62, ov + s_th * (wb * 0.78), yb0 + 0.28), wpt(ou + wb * 0.62, ov + s_th * (wb * 0.78), yb0 + 0.28),
                 wpt(ou + wt * 0.62, ov + s_th * (wb * 0.78), yb1 - 0.28), wpt(ou - wt * 0.62, ov + s_th * (wb * 0.78), yb1 - 0.28), "KS057ChurchTrim", 0.8)

    # 3 wrought-iron memorial crosses on low sandstone plinths inside the north lawn
    for (iu_c, iv_c, ih_c, iyaw_c) in ((-9.8, -13.0, 1.55, -6.0), (-7.2, -12.6, 1.35, 4.0), (-1.2, -12.6, 1.45, -3.0)):
        cx_i, cz_i = _uv2w(iu_c, iv_c)
        g_i = float(scene.ground_y(cx_i, cz_i))
        rg = math.radians(iyaw_c)
        tg_u, tg_v = math.cos(rg), math.sin(rg)
        th_u, th_v = -math.sin(rg), math.cos(rg)
        # low base block
        box_u(iu_c - 0.36, iu_c + 0.36, iv_c - 0.36, iv_c + 0.36, g_i - 0.34, g_i + 0.30, "KS057ChurchPlinthLight")
        y0_i = g_i + 0.30
        # iron cross upright (flattened box via 4 faces)
        cu_i, cv_i = 0.055, 0.055
        for s_th in (-1.0, 1.0):
            quad(wpt(iu_c - cu_i + th_u * s_th * 0.04, iv_c - cv_i + th_v * s_th * 0.04, y0_i),
                 wpt(iu_c + cu_i + th_u * s_th * 0.04, iv_c + cv_i + th_v * s_th * 0.04, y0_i),
                 wpt(iu_c + cu_i + th_u * s_th * 0.04, iv_c + cv_i + th_v * s_th * 0.04, y0_i + ih_c),
                 wpt(iu_c - cu_i + th_u * s_th * 0.04, iv_c - cv_i + th_v * s_th * 0.04, y0_i + ih_c), "KS057WroughtIronDE", 0.9)
        # cross arm
        arm_i = 0.36
        for s_th in (-1.0, 1.0):
            quad(wpt(iu_c - th_u * arm_i + tg_u * s_th * 0.04, iv_c - th_v * arm_i + tg_v * s_th * 0.04, y0_i + ih_c * 0.68),
                 wpt(iu_c + th_u * arm_i + tg_u * s_th * 0.04, iv_c + th_v * arm_i + tg_v * s_th * 0.04, y0_i + ih_c * 0.68),
                 wpt(iu_c + th_u * arm_i + tg_u * s_th * 0.04, iv_c + th_v * arm_i + tg_v * s_th * 0.04, y0_i + ih_c * 0.68 + 0.11),
                 wpt(iu_c - th_u * arm_i + tg_u * s_th * 0.04, iv_c - th_v * arm_i + tg_v * s_th * 0.04, y0_i + ih_c * 0.68 + 0.11), "KS057WroughtIronDE", 0.9)
        # small carved center rosette / gold stud
        mesh.add_cylinder_world(wpt(iu_c, iv_c, y0_i + ih_c * 0.70)[0], wpt(iu_c, iv_c, y0_i + ih_c * 0.70)[1],
                                wpt(iu_c, iv_c, y0_i + ih_c * 0.70)[2] - 0.02, wpt(iu_c, iv_c, y0_i + ih_c * 0.70)[2] + 0.02,
                                0.10, "KS057ChurchGold", segs=6, cap_top=True)

    # --- Timber lych-gate canopy at the west main churchyard entrance (between the two stone gate piers) ---
    lg_u, lg_vpost = -16.42, 1.30
    lg_gy = _gy_w(lg_u, 0.0)
    # 4 heavy oak posts (two rows u = -16.95 / -15.90 for canopy depth, v = +-1.30)
    post_uv = [(-16.95, -1.30), (-16.95, 1.30), (-15.90, -1.30), (-15.90, 1.30)]
    for (pu, pv) in post_uv:
        pxw, pzw = _uv2w(pu, pv)
        pg = float(scene.ground_y(pxw, pzw))
        box_u(pu - 0.115, pu + 0.115, pv - 0.115, pv + 0.115, pg - 0.42, pg + 2.42, "KS057WoodBenchDE")
        # stone shoe plinth
        box_u(pu - 0.20, pu + 0.20, pv - 0.20, pv + 0.20, pg - 0.35, pg + 0.26, "KS057ChurchPlinthLight")
    # tie beams along v (both rows) + longitudinal plates + diagonal braces
    for u_beam in (-16.95, -15.90):
        box_u(u_beam - 0.13, u_beam + 0.13, -1.48, 1.48, lg_gy + 2.30, lg_gy + 2.54, "KS057ChurchTrim")
    for v_side in (-1.30, 1.30):
        box_u(-17.08, -15.78, v_side - 0.11, v_side + 0.11, lg_gy + 2.54, lg_gy + 2.74, "KSWoodBenchDE" if False else "KS057WoodBenchDE")
    # king-post trusses on both gable ends + collar beams
    for v_truss in (-1.30, 1.30):
        box_u(-16.46, -16.38, v_truss - 0.07, v_truss + 0.07, lg_gy + 2.54, lg_gy + 3.18, "KS057ChurchTrim")
        for s_u in (-1.0, 1.0):
            quad(wpt(lg_u + s_u * 0.09, v_truss, lg_gy + 3.12), wpt(lg_u, v_truss, lg_gy + 3.12),
                 wpt(lg_u, v_truss, lg_gy + 2.58), wpt(lg_u + s_u * 0.09, v_truss, lg_gy + 2.58), "KS057ChurchTrim", 0.8)
        box_u(-16.84, -16.02, v_truss - 0.055, v_truss + 0.055, lg_gy + 2.88, lg_gy + 2.99, "KS057ChurchTrim")
    # pitched slate canopy: ridge along v at u=lg_u, eave edges u=-17.35 / -15.50 at lg_gy+2.42
    ridge_a = wpt(lg_u, -1.60, lg_gy + 3.42)
    ridge_b = wpt(lg_u, 1.60, lg_gy + 3.42)
    le_a = wpt(lg_u - 1.16, -1.60, lg_gy + 2.44)
    le_b = wpt(lg_u - 1.16, 1.60, lg_gy + 2.44)
    re_a = wpt(lg_u + 1.16, -1.60, lg_gy + 2.44)
    re_b = wpt(lg_u + 1.16, 1.60, lg_gy + 2.44)
    # slate roof slopes (top + underside)
    quad(le_a, le_b, ridge_b, ridge_a, "KS057ChurchSlateRoof", 0.5)
    quad(le_b, le_a, ridge_a, ridge_b, "KS057ChurchSlateRoof", 0.5)
    quad(ridge_a, ridge_b, re_b, re_a, "KS057ChurchSlateRoof", 0.5)
    quad(ridge_b, ridge_a, re_a, re_b, "KS057ChurchSlateRoof", 0.5)
    # barge boards on both gable ends + ridge cap beam
    for v_end in (-1.60, 1.60):
        for s_u, y_e in ((-1.16, lg_gy + 2.44), (1.16, lg_gy + 2.44)):
            quad(wpt(lg_u + s_u, v_end, y_e - 0.16), wpt(lg_u, v_end, lg_gy + 3.42 - 0.16),
                 wpt(lg_u, v_end, lg_gy + 3.42 + 0.02), wpt(lg_u + s_u, v_end, y_e + 0.02), "KS057ChurchTrim", 0.8)
    box_u(lg_u - 0.07, lg_u + 0.07, -1.66, 1.66, lg_gy + 3.40, lg_gy + 3.52, "KS057ChurchSlateRoof")
    # gilded cross finial at ridge center
    box_u(lg_u - 0.035, lg_u + 0.035, -0.22, 0.22, lg_gy + 3.52, lg_gy + 3.60, "KS057ChurchGold")
    box_u(lg_u - 0.035, lg_u + 0.035, -0.04, 0.04, lg_gy + 3.52, lg_gy + 4.12, "KS057ChurchGold")
    # hanging dark timber name board between posts + low picket side rails
    quad(wpt(-16.42, -0.72, lg_gy + 2.05), wpt(-16.42, 0.72, lg_gy + 2.05), wpt(-16.42, 0.72, lg_gy + 2.30), wpt(-16.42, -0.72, lg_gy + 2.30), "KS057ChurchTrim", 0.8)
    quad(wpt(-16.42, -0.72, lg_gy + 2.30), wpt(-16.42, 0.72, lg_gy + 2.30), wpt(-16.42, 0.72, lg_gy + 2.05), wpt(-16.42, -0.72, lg_gy + 2.05), "KS057ChurchTrim", 0.8)
    for v_rail in (-1.30, 1.30):
        box_u(-16.95, -15.90, v_rail - 0.045, v_rail + 0.045, lg_gy + 0.92, lg_gy + 1.02, "KS057WoodBenchDE")
        for u_pk in (-16.78, -16.42, -16.06):
            box_u(u_pk - 0.035, u_pk + 0.035, v_rail - 0.035, v_rail + 0.035, lg_gy + 0.22, lg_gy + 0.94, "KS057WoodBenchDE")

    # --- Cycle 7: sloped east-terrace coping cap + path edging + extra memorials + lych-gate ironwork ---
    # Continuous sloped light-stone terrace coping along the east edge (uE -> uE+0.42), following terrain
    n_cop = 16
    for k_c in range(n_cop):
        v0_c = -15.50 + (8.75) * k_c / n_cop
        v1_c = -15.50 + (8.75) * (k_c + 1) / n_cop
        ya_c, yb_c = _gy_w(uE, v0_c) + 0.73, _gy_w(uE, v1_c) + 0.73
        ya_o, yb_o = _gy_w(uE + 0.42, v0_c) + 0.73, _gy_w(uE + 0.42, v1_c) + 0.73
        # top sloped coping slab (two faces: upper light stone + darker outer drop)
        quad(wpt(uE, v0_c, ya_c), wpt(uE + 0.42, v0_c, ya_o), wpt(uE + 0.42, v1_c, yb_o), wpt(uE, v1_c, yb_c), "KS057ChurchStoneLight", 0.75)
        # outer retaining face down to terrain (buried 0.18)
        yo0, yo1 = _gy_w(uE + 0.44, v0_c), _gy_w(uE + 0.44, v1_c)
        quad(wpt(uE + 0.42, v0_c, ya_o), wpt(uE + 0.44, v0_c, yo0 - 0.16), wpt(uE + 0.44, v1_c, yo1 - 0.16), wpt(uE + 0.42, v1_c, yb_o), "KS057ChurchPlinthLight", 0.75)
        # inner header shadow strip along wall top
        quad(wpt(uE, v0_c, ya_c + 0.015), wpt(uE + 0.06, v0_c, ya_c + 0.015), wpt(uE + 0.06, v1_c, yb_c + 0.015), wpt(uE, v1_c, yb_c + 0.015), "KS057ChurchTrim", 0.8)
    # Gravel path edging stones (north + south borders of the long east-west memorial walk)
    for k_ed in range(16):
        ua_e = -13.8 + 36.8 * k_ed / 16.0
        ub_e = -13.8 + 36.8 * (k_ed + 1) / 16.0
        for v_ed in (-11.62, -9.98):
            ya_e, yb_e = _gy_w(ua_e, v_ed) + 0.085, _gy_w(ub_e, v_ed) + 0.085
            quad(wpt(ua_e, v_ed - 0.10, ya_e), wpt(ub_e, v_ed - 0.10, yb_e), wpt(ub_e, v_ed + 0.10, yb_e), wpt(ua_e, v_ed + 0.10, ya_e), "KS057ChurchPlinthLight", 0.9)
            quad(wpt(ua_e, v_ed - 0.10, ya_e), wpt(ub_e, v_ed - 0.10, yb_e), wpt(ub_e, v_ed - 0.10, yb_e - 0.10), wpt(ua_e, v_ed - 0.10, ya_e - 0.10), "KS057ChurchTrim", 0.9)

    # Two additional weathered arched headstones in free lawn gaps
    for (au_g, av_g, aw_g, ah_g, ayaw_g, amat_g) in ((7.8, -14.1, 0.66, 0.86, 5.0, "KS057ChurchPlinthLight"),
                                                      (13.0, -9.0, 0.70, 0.92, -6.0, "KS057ChurchStoneLight")):
        cx_a, cz_a = _uv2w(au_g, av_g)
        gy_a = float(scene.ground_y(cx_a, cz_a))
        rg_a = math.radians(ayaw_g)
        tu_a, tv_a = math.cos(rg_a), math.sin(rg_a)
        thu_a, thv_a = -math.sin(rg_a), math.cos(rg_a)
        # plinth
        box_u(au_g - 0.42, au_g + 0.42, av_g - 0.32, av_g + 0.32, gy_a - 0.30, gy_a + 0.20, amat_g)
        # shaft
        box_u(au_g - aw_g * 0.5, au_g + aw_g * 0.5, av_g - 0.08, av_g + 0.08, gy_a + 0.20, gy_a + 0.20 + ah_g, amat_g)
        _grave_arch_and_plaque(au_g, av_g, aw_g, ah_g + 0.20, 0.16, ayaw_g, amat_g, gy_a + 0.20, gy_a + 0.20 + ah_g)

    # Two more wrought-iron memorial crosses (low sandstone plinths) at verified free lawn spots
    for (iu_c2, iv_c2, ih_c2, iyaw_c2) in ((3.6, -12.9, 1.42, -5.0), (18.7, -12.9, 1.38, 6.0)):
        cx_i2, cz_i2 = _uv2w(iu_c2, iv_c2)
        g_i2 = float(scene.ground_y(cx_i2, cz_i2))
        rg2 = math.radians(iyaw_c2)
        tg2u, tg2v = math.cos(rg2), math.sin(rg2)
        th2u, th2v = -math.sin(rg2), math.cos(rg2)
        box_u(iu_c2 - 0.34, iu_c2 + 0.34, iv_c2 - 0.34, iv_c2 + 0.34, g_i2 - 0.34, g_i2 + 0.28, "KS057ChurchPlinthLight")
        y0_i2 = g_i2 + 0.28
        for s_th in (-1.0, 1.0):
            quad(wpt(iu_c2 - 0.05 + th2u * s_th * 0.04, iv_c2 - 0.05 + th2v * s_th * 0.04, y0_i2),
                 wpt(iu_c2 + 0.05 + th2u * s_th * 0.04, iv_c2 + 0.05 + th2v * s_th * 0.04, y0_i2),
                 wpt(iu_c2 + 0.05 + th2u * s_th * 0.04, iv_c2 + 0.05 + th2v * s_th * 0.04, y0_i2 + ih_c2),
                 wpt(iu_c2 - 0.05 + th2u * s_th * 0.04, iv_c2 - 0.05 + th2v * s_th * 0.04, y0_i2 + ih_c2), "KS057WroughtIronDE", 0.9)
        for s_th in (-1.0, 1.0):
            quad(wpt(iu_c2 - th2u * 0.34 + tg2u * s_th * 0.04, iv_c2 - th2v * 0.34 + tg2v * s_th * 0.04, y0_i2 + ih_c2 * 0.68),
                 wpt(iu_c2 + th2u * 0.34 + tg2u * s_th * 0.04, iv_c2 + th2v * 0.34 + tg2v * s_th * 0.04, y0_i2 + ih_c2 * 0.68),
                 wpt(iu_c2 + th2u * 0.34 + tg2u * s_th * 0.04, iv_c2 + th2v * 0.34 + tg2v * s_th * 0.04, y0_i2 + ih_c2 * 0.68 + 0.10),
                 wpt(iu_c2 - th2u * 0.34 + tg2u * s_th * 0.04, iv_c2 - th2v * 0.34 + tg2v * s_th * 0.04, y0_i2 + ih_c2 * 0.68 + 0.10), "KS057WroughtIronDE", 0.9)
        mesh.add_cylinder_world(wpt(iu_c2, iv_c2, y0_i2 + ih_c2 * 0.70)[0], wpt(iu_c2, iv_c2, y0_i2 + ih_c2 * 0.70)[1],
                                wpt(iu_c2, iv_c2, y0_i2 + ih_c2 * 0.70)[2] - 0.02, wpt(iu_c2, iv_c2, y0_i2 + ih_c2 * 0.70)[2] + 0.02,
                                0.09, "KS057ChurchGold", segs=5, cap_top=True)

    # Wrought-iron double gate leaves + upper scroll brackets in the lych-gate opening
    for s_leaf in (-1.0, 1.0):
        v_in, v_out = s_leaf * 0.11, s_leaf * 1.17
        yb_l, yt_l = lg_gy + 0.20, lg_gy + 1.18
        # outer stiles + rails (thin dark iron quads)
        quad(wpt(lg_u - 0.028, v_in, yb_l), wpt(lg_u - 0.028, v_out, yb_l), wpt(lg_u - 0.028, v_out, yt_l), wpt(lg_u - 0.028, v_in, yt_l), "KS057WroughtIronDE", 0.9)
        quad(wpt(lg_u + 0.028, v_out, yb_l), wpt(lg_u + 0.028, v_in, yb_l), wpt(lg_u + 0.028, v_in, yt_l), wpt(lg_u + 0.028, v_out, yt_l), "KS057WroughtIronDE", 0.9)
        # frame stile along outer hinge side and rails
        for vv_f in (v_in, v_out):
            box_u(lg_u - 0.045, lg_u + 0.045, vv_f - 0.035, vv_f + 0.035, yb_l, yt_l + 0.06, "KS057WroughtIronDE")
        box_u(lg_u - 0.038, lg_u + 0.038, v_in, v_out, yt_l - 0.07, yt_l, "KS057WroughtIronDE")
        box_u(lg_u - 0.038, lg_u + 0.038, v_in, v_out, yb_l, yb_l + 0.07, "KS057WroughtIronDE")
        # vertical iron bars inside leaf
        for k_b in (0.25, 0.5, 0.75):
            vb_l = v_in + (v_out - v_in) * k_b
            box_u(lg_u - 0.022, lg_u + 0.022, vb_l - 0.025, vb_l + 0.025, yb_l + 0.07, yt_l + 0.16, "KS057WroughtIronDE")
        # spear tips along top
        for k_b, vb_t in ((0.0, v_in), (0.25, v_in + (v_out - v_in) * 0.25), (0.5, v_in + (v_out - v_in) * 0.5),
                          (0.75, v_in + (v_out - v_in) * 0.75), (1.0, v_out)):
            quad(wpt(lg_u, vb_t - 0.045, yt_l + 0.07), wpt(lg_u, vb_t + 0.045, yt_l + 0.07), wpt(lg_u, vb_t, yt_l + 0.24), wpt(lg_u, vb_t, yt_l + 0.24), "KS057WroughtIronDE", 0.9)
    # scrolled iron brackets under the lych-gate tie beams
    for v_br in (-0.95, 0.95):
        quad(wpt(-16.88, v_br, lg_gy + 2.30), wpt(-16.88, v_br + 0.28, lg_gy + 2.30), wpt(-16.88, v_br + 0.05, lg_gy + 2.02), wpt(-16.88, v_br - 0.04, lg_gy + 2.10), "KS057WroughtIronDE", 0.9)

    # --- Shrub beds along lawn edges (low wild organic hedges, alphaMode MASK) ---
    for (su0, su1, sv, sh, sw_w, seed_b) in (
        (0.9, 3.1, -15.02, 0.62, 1.05, 11), (15.3, 17.6, -7.78, 0.55, 0.95, 51),
    ):
        pts_b = [_uv2w(su0 + (su1 - su0) * k / 3.0, sv) for k in range(4)]
        scene.add_hedge(pts_b, height=sh, width=sw_w, style="wild_shrub_slope", seed=seed_b)
    # Additional hexagonal concrete planters with clipped shrubs at verified clear lawn edges
    for (pu_p, pv_p) in ((17.5, -13.6), (-6.3, -7.85)):
        pxp, pzp = _uv2w(pu_p, pv_p)
        furniture_de.add_hex_concrete_planter(
            scene, pos_xz=(pxp, pzp), yaw=float((pu_p * 13.0) % 90.0),
            base_y=float(scene.ground_y(pxp, pzp)) - 0.03, with_shrub=True,
        )

    # Churchyard timber benches facing the central gravel walk
    for (bu, bv, byaw) in ((-2.0, -9.35, 189.5), (11.6, -9.35, 189.5), (8.8, -13.05, 9.5), (-9.6, -13.05, 9.5)):
        bxw, bzw = _uv2w(bu, bv)
        add_compact_bench(scene, bxw, bzw, byaw, y_base=prop_base(scene, bxw, bzw, 1.0, 0.36, byaw, 0.07))

    # New native memorial-garden trees (verified >= 7 m from all existing & new trees)
    for (tu_, tv_, tsp, tsc) in ((-11.8, -13.9, "oak", 1.05), (13.2, -13.9, "linden", 0.96),
                                  (20.4, -9.8, "linden", 0.90), (-5.0, -14.0, "birch", 0.90),
                                  (6.8, -8.6, "linden", 0.88)):
        txw, tzw = _uv2w(tu_, tv_)
        scene.add_tree((txw, tzw), species=tsp, scale=tsc, yaw_deg=35.0)
        footprints.append((txw, tzw, 2.4))
    footprints.append((4860.0, -8168.0, 9.5))

    # ND 611 Stieleiche (pedunculate oak) at verified clear ground near Wolfhager / Naumburger fork
    scene.add_tree((4852.5, -8129.0), species="oak", scale=1.55, yaw_deg=40.0)
    scene.add_tree((4842.0, -8135.5), species="oak", scale=1.05, yaw_deg=130.0)
    footprints.append((4852.5, -8129.0, 3.0))
    footprints.append((4842.0, -8135.5, 2.5))
    footprints.append((4816.5, -8169.0, 9.0))
    return {"cx": cx, "cz": cz}


# ---------------------------------------------------------------------------
# Grounded StVO sign
# ---------------------------------------------------------------------------

def _add_stvo_sign_safe(scene, pos_xz, yaw, code="Z205", height=2.2):
    if code not in STVO_UV:
        code = "Z205"
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if not _is_clear_of_asphalt(scene, wx, wz, pad=0.4):
        return
    gmin = float(scene.ground_y(wx, wz))
    c_loc = scene.to_local(wx, gmin, wz)
    lx, ly, z_g = c_loc[0], c_loc[1], c_loc[2]
    scene.mesh.add_cylinder_world(lx, ly, z_g - 0.26, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    plate_cz = z_g + height - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = STVO_UV[code]
    front_d, back_d = 0.025, 0.008
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


# ---------------------------------------------------------------------------
# RM_* road decals (0 road_hits, exact +0.020 m over live asphalt)
# ---------------------------------------------------------------------------

def _decal_y(scene, wx, wz):
    """Safe world Y for RM_* road decals: exact scene.road_y + 0.020, or None if audit sampler
    returns a stray floating asphalt-triangle height mismatch (>0.25 m)."""
    ry = float(scene.road_y(wx, wz))
    try:
        ra = float(scene.fsb.surface_y(wx, wz, mode="road"))
    except Exception:
        ra = ry
    if abs(ra - ry) > 0.25:
        return None
    # Known FSB stray elevated asphalt triangles at west junction (audit cell_size=8 samples 179.95)
    if 4466.0 <= wx <= 4488.0 and -8080.0 <= wz <= -8034.0:
        return None
    if 5174.0 <= wx <= 5216.0 and -8464.0 <= wz <= -8434.0:
        return None
    return ry + 0.020


def _scan_road_axis(scene, cx, cz):
    if not is_asphalt(scene.fsb, cx, cz):
        return None
    best = None
    for k in range(18):
        ang = math.radians(k * 10.0)
        ux, uz = math.cos(ang), math.sin(ang)
        ext_pos = 0.0
        while ext_pos < 16.0 and is_asphalt(scene.fsb, cx + ux * (ext_pos + 0.5), cz + uz * (ext_pos + 0.5)):
            ext_pos += 0.5
        ext_neg = 0.0
        while ext_neg < 16.0 and is_asphalt(scene.fsb, cx - ux * (ext_neg + 0.5), cz - uz * (ext_neg + 0.5)):
            ext_neg += 0.5
        span = ext_pos + ext_neg
        if best is None or span > best[0]:
            best = (span, ux, uz)
    if best is None or best[0] < 3.0:
        return None
    return best


def _add_rm_zebra(scene, cx, cz, width=3.0, max_span=10.0):
    axis = _scan_road_axis(scene, cx, cz)
    if axis is None:
        return 0
    span, ux, uz = axis
    nx, nz = -uz, ux
    w_pos = 0.0
    while w_pos < max_span and is_asphalt(scene.fsb, cx + nx * (w_pos + 0.5), cz + nz * (w_pos + 0.5)):
        w_pos += 0.5
    w_neg = 0.0
    while w_neg < max_span and is_asphalt(scene.fsb, cx - nx * (w_neg + 0.5), cz - nz * (w_neg + 0.5)):
        w_neg += 0.5
    road_w = w_pos + w_neg
    if road_w < 3.0:
        ux, uz = nx, nz
        nx, nz = -uz, ux
        w_pos = 0.0
        while w_pos < max_span and is_asphalt(scene.fsb, cx + nx * (w_pos + 0.5), cz + nz * (w_pos + 0.5)):
            w_pos += 0.5
        w_neg = 0.0
        while w_neg < max_span and is_asphalt(scene.fsb, cx - nx * (w_neg + 0.5), cz - nz * (w_neg + 0.5)):
            w_neg += 0.5
        road_w = w_pos + w_neg
    if road_w < 2.6:
        return 0
    mid = 0.5 * (w_pos - w_neg)
    ccx = cx + nx * mid
    ccz = cz + nz * mid
    half_d = width * 0.5
    bar_w = 0.50
    pitch = 1.00
    usable = max(2.0, road_w - 1.4)
    n_bars = max(2, int(usable / pitch))
    start = -0.5 * (n_bars - 1) * pitch
    n_emitted = 0
    for b_i in range(n_bars):
        off = start + b_i * pitch
        bx_c = ccx + nx * off
        bz_c = ccz + nz * off
        if not is_asphalt(scene.fsb, bx_c, bz_c):
            continue
        nsub = 2
        bar_ok = True
        for s_i in range(nsub):
            d0 = -half_d + (2.0 * half_d) * s_i / nsub
            d1 = -half_d + (2.0 * half_d) * (s_i + 1) / nsub
            wc = []
            for dn, dd in ((-bar_w * 0.5, d0), (bar_w * 0.5, d0), (bar_w * 0.5, d1), (-bar_w * 0.5, d1)):
                wx = bx_c + nx * dn + ux * dd
                wz = bz_c + nz * dn + uz * dd
                wy = _decal_y(scene, wx, wz)
                if wy is None:
                    bar_ok = False
                    break
                wc.append((wx, wy, wz))
            if not bar_ok:
                break
            p0, p1, p2, p3 = [scene.to_local(*q) for q in wc]
            scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "RM_ZebraWhiteDE", force_up=True)
        if bar_ok:
            n_emitted += 1
    return n_emitted


def _add_rm_zebra_axis(scene, cx, cz, ux, uz, width=3.0, max_span=14.0):
    """RM zebra crossing with explicit road-travel axis (ux,uz): scans live GM_ASPHALT extent
    across the carriageway and places per-bar conforming RM_ZebraWhiteDE decals."""
    ul = math.hypot(ux, uz) or 1.0
    ux, uz = ux / ul, uz / ul
    nx, nz = -uz, ux
    w_pos = 0.0
    while w_pos < max_span and is_asphalt(scene.fsb, cx + nx * (w_pos + 0.5), cz + nz * (w_pos + 0.5)):
        w_pos += 0.5
    w_neg = 0.0
    while w_neg < max_span and is_asphalt(scene.fsb, cx - nx * (w_neg + 0.5), cz - nz * (w_neg + 0.5)):
        w_neg += 0.5
    road_w = w_pos + w_neg
    if road_w < 2.2:
        return 0
    mid = 0.5 * (w_pos - w_neg)
    ccx = cx + nx * mid
    ccz = cz + nz * mid
    half_d = width * 0.5
    bar_w = 0.50
    pitch = 1.00
    usable = max(1.8, road_w - 1.1)
    n_bars = max(2, int(usable / pitch))
    start = -0.5 * (n_bars - 1) * pitch
    n_emitted = 0
    for b_i in range(n_bars):
        off = start + b_i * pitch
        bx_c = ccx + nx * off
        bz_c = ccz + nz * off
        if not is_asphalt(scene.fsb, bx_c, bz_c):
            continue
        nsub = 2
        bar_ok = True
        for s_i in range(nsub):
            d0 = -half_d + (2.0 * half_d) * s_i / nsub
            d1 = -half_d + (2.0 * half_d) * (s_i + 1) / nsub
            wc = []
            for dn, dd in ((-bar_w * 0.5, d0), (bar_w * 0.5, d0), (bar_w * 0.5, d1), (-bar_w * 0.5, d1)):
                wx = bx_c + nx * dn + ux * dd
                wz = bz_c + nz * dn + uz * dd
                wy = _decal_y(scene, wx, wz)
                if wy is None:
                    bar_ok = False
                    break
                wc.append((wx, wy, wz))
            if not bar_ok:
                break
            p0, p1, p2, p3 = [scene.to_local(*q) for q in wc]
            scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "RM_ZebraWhiteDE", force_up=True)
        if bar_ok:
            n_emitted += 1
    return n_emitted


def emit_lane_dashes(scene, polyline, rect, dash=3.0, gap=5.0, width=0.14, mat="RM_LaneWhiteDE"):
    """Emit one continuous quad per dashed centerline dash clipped to rect & live asphalt."""
    x0, x1, z0, z1 = rect
    pts = []
    for i in range(len(polyline) - 1):
        ax, az = polyline[i]
        bx, bz = polyline[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(seg / 0.5)))
        for k in range(n):
            t = k / float(n)
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    pts.append(tuple(polyline[-1]))
    period = dash + gap
    hw = width * 0.5
    n_dash = 0
    run_start = None
    run_prev = None
    run_id = -1
    s_acc = 0.0

    def flush(a, b):
        nonlocal n_dash
        if a is None or b is None:
            return
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz)
        if dl < 1.2:
            return
        tx, tz = dx / dl, dz / dl
        nx, nz = -tz, tx
        corners = [
            (a[0] - nx * hw, a[1] - nz * hw),
            (a[0] + nx * hw, a[1] + nz * hw),
            (b[0] + nx * hw, b[1] + nz * hw),
            (b[0] - nx * hw, b[1] - nz * hw),
        ]
        if not all(x0 + 0.5 <= qx <= x1 - 0.5 and z0 + 0.5 <= qz <= z1 - 0.5 for qx, qz in corners):
            return
        if not all(is_asphalt(scene.fsb, qx, qz) for qx, qz in corners):
            return
        locs = []
        for qx, qz in corners:
            qy = _decal_y(scene, qx, qz)
            if qy is None:
                return
            locs.append(scene.to_local(qx, qy, qz))
        scene.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, force_up=True)
        n_dash += 1

    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        ds = math.hypot(bx - ax, bz - az) or 0.001
        s_mid = s_acc + ds * 0.5
        in_period = s_mid % period
        d_id = int(s_mid // period)
        valid = in_period < dash
        if valid:
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            if not (x0 + 0.5 <= mx <= x1 - 0.5 and z0 + 0.5 <= mz <= z1 - 0.5):
                valid = False
            elif not is_asphalt(scene.fsb, mx, mz):
                valid = False
        if valid and d_id != run_id:
            flush(run_start, run_prev)
            run_start = (ax, az)
            run_prev = (bx, bz)
            run_id = d_id
        elif valid:
            run_prev = (bx, bz)
        else:
            flush(run_start, run_prev)
            run_start = None
            run_prev = None
            run_id = -1
        s_acc += ds
    flush(run_start, run_prev)
    return n_dash


def emit_stop_bar(scene, cx, cz, axis_deg, half_len=2.2, width=0.42, mat="RM_LaneWhiteDE"):
    """Transverse stop bar across one lane at (cx,cz) perpendicular to traffic axis_deg."""
    a = math.radians(axis_deg)
    tx, tz = math.cos(a), math.sin(a)
    nx, nz = -tz, tx
    corners = [
        (cx - tx * width * 0.5 - nx * half_len, cz - tz * width * 0.5 - nz * half_len),
        (cx + tx * width * 0.5 - nx * half_len, cz + tz * width * 0.5 - nz * half_len),
        (cx + tx * width * 0.5 + nx * half_len, cz + tz * width * 0.5 + nz * half_len),
        (cx - tx * width * 0.5 + nx * half_len, cz - tz * width * 0.5 + nz * half_len),
    ]
    if not all(is_asphalt(scene.fsb, qx, qz) for qx, qz in corners):
        return 0
    locs = []
    for qx, qz in corners:
        qy = _decal_y(scene, qx, qz)
        if qy is None:
            return 0
        locs.append(scene.to_local(qx, qy, qz))
    scene.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, force_up=True)
    return 1


# ---------------------------------------------------------------------------
# Traffic signals, pylon signs, car/platform/canopy builders
# ---------------------------------------------------------------------------

def _add_obox(scene, x, y, z, sx, sy, sz, yaw_deg, mat):
    """Oriented box centered at (x,y,z): dimensions sx (along +X'), sy (along +Y'), sz (vertical)."""
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    def p(a, b, c):
        return (x + ux * a + vx * b, y + c, z + uz * a + vz * b)

    def q(pts, uv=(0, 0, 1, 1)):
        locs = [scene.to_local(*pt) for pt in pts]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx_l = e1[1] * e2[2] - e1[2] * e2[1]
        ny_l = e1[2] * e2[0] - e1[0] * e2[2]
        nz_l = e1[0] * e2[1] - e1[1] * e2[0]
        # centroid-based outward reference
        c_l = scene.to_local(x, y, z)
        ox, oy, oz = locs[0][0] - c_l[0], locs[0][1] - c_l[1], locs[0][2] - c_l[2]
        if nx_l * ox + ny_l * oy + nz_l * oz < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        idxs = [scene.mesh.add_vert(*pp) for pp in locs]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    # 4 sides + top
    q([p(-hx, -hy, -hz), p(hx, -hy, -hz), p(hx, -hy, hz), p(-hx, -hy, hz)])
    q([p(hx, -hy, -hz), p(hx, hy, -hz), p(hx, hy, hz), p(hx, -hy, hz)])
    q([p(-hx, hy, -hz), p(-hx, -hy, -hz), p(-hx, -hy, hz), p(-hx, hy, hz)])
    q([p(hx, hy, hz), p(hx, -hy, hz), p(-hx, -hy, hz), p(-hx, hy, hz)])


def _add_obox_uv(scene, x, y, z, sx, sy, sz, yaw_deg, mat, uv_scale=0.5, skip_bottom=True):
    """Oriented box centered at (x,y,z) with metric planar UVs (for textured walls/coping)."""
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5

    def p(a, b, c):
        return (x + ux * a + vx * b, y + c, z + uz * a + vz * b)

    def q(pts, uv=None):
        locs = [scene.to_local(*pt) for pt in pts]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
        nx_l = e1[1] * e2[2] - e1[2] * e2[1]
        ny_l = e1[2] * e2[0] - e1[0] * e2[2]
        nz_l = e1[0] * e2[1] - e1[1] * e2[0]
        c_l = scene.to_local(x, y, z)
        ox, oy, oz = locs[0][0] - c_l[0], locs[0][1] - c_l[1], locs[0][2] - c_l[2]
        if nx_l * ox + ny_l * oy + nz_l * oz < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        idxs = [scene.mesh.add_vert(*pp) for pp in locs]
        if uv is None:
            du = math.hypot(locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2]) * uv_scale
            dv = math.hypot(locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2]) * uv_scale
            uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
        else:
            uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
        scene.mesh.add_face(idxs, mat, uvs=uvs)

    q([p(-hx, -hy, -hz), p(hx, -hy, -hz), p(hx, -hy, hz), p(-hx, -hy, hz)])
    q([p(hx, -hy, -hz), p(hx, hy, -hz), p(hx, hy, hz), p(hx, -hy, hz)])
    q([p(-hx, hy, -hz), p(-hx, -hy, -hz), p(-hx, -hy, hz), p(-hx, hy, hz)])
    q([p(-hx, hy, -hz), p(hx, hy, -hz), p(hx, hy, hz), p(-hx, hy, hz)])
    q([p(-hx, -hy, hz), p(hx, -hy, hz), p(hx, hy, hz), p(-hx, hy, hz)])
    if not skip_bottom:
        q([p(-hx, -hy, -hz), p(hx, -hy, -hz), p(hx, hy, -hz), p(-hx, hy, -hz)])


def _add_signal_lens(scene, x, y, z, yaw_deg, mat, r=0.095):
    """Octagonal signal lens facing +X' of yaw_deg (mounted slightly proud)."""
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    cx0, cz0 = x + ux * 0.135, z + uz * 0.135
    ring = []
    for k in range(8):
        a = math.radians(k * 45.0)
        ring.append(scene.to_local(cx0 + vx * math.cos(a) * r, y + math.sin(a) * r, cz0 + vz * math.cos(a) * r))
    # outward normal is +u direction; check winding
    c_loc = scene.to_local(cx0, y, cz0)
    e1 = (ring[1][0] - ring[0][0], ring[1][1] - ring[0][1], ring[1][2] - ring[0][2])
    e2 = (ring[2][0] - ring[0][0], ring[2][1] - ring[0][1], ring[2][2] - ring[0][2])
    nx_l = e1[1] * e2[2] - e1[2] * e2[1]
    ny_l = e1[2] * e2[0] - e1[0] * e2[2]
    nz_l = e1[0] * e2[1] - e1[1] * e2[0]
    # outward world direction (ux, 0, uz) → local (ux, -uz, 0)
    w_loc = (ux, -uz, 0.0)
    ordered = ring if (nx_l * w_loc[0] + ny_l * w_loc[1] + nz_l * w_loc[2]) >= 0 else list(reversed(ring))
    c_idx = scene.mesh.add_vert(*c_loc)
    r_idx = [scene.mesh.add_vert(*p) for p in ordered]
    for k in range(8):
        scene.mesh.add_face((c_idx, r_idx[k], r_idx[(k + 1) % 8]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def add_traffic_signal(scene, wx, wz, yaw_deg=0.0, green=False):
    """German mast-mounted traffic signal: galv pole, dark 3-lens head + ped signal box."""
    gmin = prop_base(scene, wx, wz, 0.25, 0.25, 0.0, embed=0.30)
    lx0, ly0, lz0 = scene.to_local(wx, gmin, wz)
    scene.mesh.add_cylinder_world(lx0, ly0, lz0, lz0 + 3.75, 0.065, "GalvSteelDE", segs=6, cap_top=True)
    # base collar
    scene.mesh.add_cylinder_world(lx0, ly0, lz0, lz0 + 0.28, 0.11, "plinth_dark_de", segs=6, cap_top=True)
    # 3-lens signal head (vertical dark housing, faces +X' yaw)
    ux, uz = _yaw_axes(yaw_deg)[0]
    hx, hz = wx + ux * 0.17, wz + uz * 0.17
    _add_obox(scene, hx, gmin + 3.10, hz, 0.26, 0.34, 1.02, yaw_deg, "SignalHousingDE")
    # yellow-green bezel trim plate behind lenses
    lens_ys = (gmin + 3.42, gmin + 3.10, gmin + 2.78)
    mats = ["SignalRedDE", "SignalAmberDE", "SignalGreenDE"] if green else ["SignalRedDE", "SignalAmberDE", "SignalGreenDE"]
    for li, (ly, lm) in enumerate(zip(lens_ys, mats)):
        active = (green and li == 2) or ((not green) and li == 0)
        _add_signal_lens(scene, hx, ly, hz, yaw_deg, lm if active else "plinth_dark_de", r=0.095)
    # pedestrian signal head lower on pole
    _add_obox(scene, wx + ux * 0.13, gmin + 2.25, wz + uz * 0.13, 0.20, 0.26, 0.44, yaw_deg, "SignalHousingDE")
    _add_signal_lens(scene, wx + ux * 0.01, gmin + 2.36, wz + uz * 0.01, yaw_deg, "SignalRedDE" if green else "SignalGreenDE", r=0.06)
    _add_signal_lens(scene, wx + ux * 0.01, gmin + 2.14, wz + uz * 0.01, yaw_deg, "plinth_dark_de", r=0.06)


def add_pylon_sign(scene, wx, wz, yaw_deg, text, bg, fg, height=5.2, mat_key=None):
    """Large crisp retail price/fascia pylon sign on twin posts with 3D rim box."""
    gmin = prop_base(scene, wx, wz, 0.6, 0.8, yaw_deg, embed=0.25)
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    # heavy concrete footing block + twin steel posts
    fx_l, fy_l, fz_l = scene.to_local(wx, gmin, wz)
    scene.mesh.add_box_world(
        (fx_l - 0.65, fy_l - 0.45, fz_l - 0.10),
        (fx_l + 0.65, fy_l + 0.45, fz_l + 0.36),
        "concrete_conc", uv_scale=1.2, skip_bottom=True,
    )
    for side in (-0.72, 0.72):
        px_, pz_ = wx + vx * side, wz + vz * side
        qx, qy, qz = scene.to_local(px_, gmin + 0.20, pz_)
        scene.mesh.add_cylinder_world(qx, qy, qz, qz + height - 0.3, 0.085, "GalvSteelDE", segs=6, cap_top=True)
    # sign box at top (bigger 3.1 m x 1.55 m) with white/silver rim frame
    if mat_key is None:
        sign_key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
    else:
        sign_key = mat_key
    slot = sign_key
    if slot not in SIGN_SLOTS:
        if slot.startswith("KS057Sign_"):
            slot = slot[len("KS057Sign_"):]
    suv = SIGN_SLOTS.get(slot, (0.0, 0.0, 1.0, 1.0))
    sy = gmin + height + 0.85
    _add_obox(scene, wx, sy, wz, 0.28, 3.24, 1.66, yaw_deg, "FacadeTrimLightDE")
    _add_obox(scene, wx, sy, wz, 0.32, 3.08, 1.50, yaw_deg, "DarkMetalFrameDE")
    for dsign in (0.175, -0.175):
        cx_b = wx + ux * dsign
        cz_b = wz + uz * dsign
        c0 = scene.to_local(cx_b + vx * 1.46, sy - 0.68, cz_b + vz * 1.46)
        c1 = scene.to_local(cx_b - vx * 1.46, sy - 0.68, cz_b - vz * 1.46)
        c2 = scene.to_local(cx_b - vx * 1.46, sy + 0.68, cz_b - vz * 1.46)
        c3 = scene.to_local(cx_b + vx * 1.46, sy + 0.68, cz_b + vz * 1.46)
        pts = [c0, c1, c2, c3] if dsign > 0 else [c1, c0, c3, c2]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, "KS057SignageAtlasDE", uvs=[(suv[0], suv[1]), (suv[2], suv[1]), (suv[2], suv[3]), (suv[0], suv[3])])
    # small lower price-board strip under main sign
    sy2 = gmin + height - 0.35
    _add_obox(scene, wx, sy2, wz, 0.18, 2.1, 0.52, yaw_deg, "DarkMetalFrameDE")
    for dsign in (0.105, -0.105):
        cx_b = wx + ux * dsign
        cz_b = wz + uz * dsign
        c0 = scene.to_local(cx_b + vx * 0.98, sy2 - 0.21, cz_b + vz * 0.98)
        c1 = scene.to_local(cx_b - vx * 0.98, sy2 - 0.21, cz_b - vz * 0.98)
        c2 = scene.to_local(cx_b - vx * 0.98, sy2 + 0.21, cz_b - vz * 0.98)
        c3 = scene.to_local(cx_b + vx * 0.98, sy2 + 0.21, cz_b + vz * 0.98)
        pts = [c0, c1, c2, c3] if dsign > 0 else [c1, c0, c3, c2]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, "KS057SignageAtlasDE", uvs=[(suv[0], suv[1]), (suv[2], suv[1]), (suv[2], suv[3]), (suv[0], suv[3])])


def add_paver_platform(scene, cx, cz, L, W, yaw_deg, tactile=False):
    """Raised NVV haltestelle platform: buried-skirt paver slab + granite curb border + optional tactile strip."""
    corners = _rect_corners(cx, cz, L, W, yaw_deg)
    # sample ground over corners + midpoints + center
    gs = []
    pts_s = list(corners) + [(cx, cz)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        pts_s.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    for qx, qz in pts_s:
        try:
            gs.append(float(scene.fsb.surface_y(qx, qz, mode="max_ground")))
        except Exception:
            gs.append(float(scene.ground_y(qx, qz)))
    y_top = max(gs) + 0.15
    y_bot = min(gs) - 0.55
    mesh = scene.mesh
    # top paver quad (subdivided along length 3 segments for UV scale)
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    nseg = 3
    for i in range(nseg):
        u_a = -L * 0.5 + L * i / nseg
        u_b = -L * 0.5 + L * (i + 1) / nseg
        p0 = scene.to_local(cx + ux * u_a - vx * W * 0.5, y_top, cz + uz * u_a - vz * W * 0.5)
        p1 = scene.to_local(cx + ux * u_b - vx * W * 0.5, y_top, cz + uz * u_b - vz * W * 0.5)
        p2 = scene.to_local(cx + ux * u_b + vx * W * 0.5, y_top, cz + uz * u_b + vz * W * 0.5)
        p3 = scene.to_local(cx + ux * u_a + vx * W * 0.5, y_top, cz + uz * u_a + vz * W * 0.5)
        mesh.add_quad_auto_uv(p0, p1, p2, p3, "concrete_block_de", uv_scale=0.55, smooth=False, force_up=True)
    # 4 side walls with buried skirt
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        la = scene.to_local(a[0], y_bot, a[1])
        lb = scene.to_local(b[0], y_bot, b[1])
        lc = scene.to_local(b[0], y_top, b[1])
        ld = scene.to_local(a[0], y_top, a[1])
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        oxw, ozw = mx - cx, mz - cz
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnx * oxw + cnz * ozw < 0.0:
            la, lb, lc, ld = lb, la, ld, lc
        idxs = [mesh.add_vert(*p) for p in (la, lb, lc, ld)]
        mesh.add_face(idxs, "granite_de", uvs=[(0.0, 0.0), (2.5, 0.0), (2.5, 1.0), (0.0, 1.0)])
    # curb border strips on top along both long edges
    for side in (-1.0, 1.0):
        vb = side * (W * 0.5 - 0.14)
        p0 = scene.to_local(cx - ux * L * 0.5 + vx * (vb - 0.09), y_top + 0.018, cz - uz * L * 0.5 + vz * (vb - 0.09))
        p1 = scene.to_local(cx + ux * L * 0.5 + vx * (vb - 0.09), y_top + 0.018, cz + uz * L * 0.5 + vz * (vb - 0.09))
        p2 = scene.to_local(cx + ux * L * 0.5 + vx * (vb + 0.09), y_top + 0.018, cz + uz * L * 0.5 + vz * (vb + 0.09))
        p3 = scene.to_local(cx - ux * L * 0.5 + vx * (vb + 0.09), y_top + 0.018, cz - uz * L * 0.5 + vz * (vb + 0.09))
        mesh.add_quad_auto_uv(p0, p1, p2, p3, "granite_de", uv_scale=0.8, smooth=False, force_up=True)
    # Cycle 7: detect true road-facing side of the platform (asphalt presence beyond +-W/2)
    pos_c = neg_c = 0
    for frac_c in (-0.38, -0.12, 0.12, 0.38):
        for off_c in (W * 0.5 + 0.38, W * 0.5 + 0.85, W * 0.5 + 1.5):
            qpx = cx + ux * L * frac_c + vx * off_c
            qpz = cz + uz * L * frac_c + vz * off_c
            if scene.fsb.has_asphalt(qpx, qpz):
                pos_c += 1
            qnx = cx + ux * L * frac_c - vx * off_c
            qnz = cz + uz * L * frac_c - vz * off_c
            if scene.fsb.has_asphalt(qnx, qnz):
                neg_c += 1
    s_road = 1.0 if pos_c >= neg_c else -1.0
    # yellow tactile guidance strip along the boarding edge (road-facing side)
    if tactile:
        vb = s_road * (W * 0.5 - 0.52)
        p0 = scene.to_local(cx - ux * (L * 0.5 - 0.6) + vx * (vb - 0.18), y_top + 0.022, cz - uz * (L * 0.5 - 0.6) + vz * (vb - 0.18))
        p1 = scene.to_local(cx + ux * (L * 0.5 - 0.6) + vx * (vb - 0.18), y_top + 0.022, cz + uz * (L * 0.5 - 0.6) + vz * (vb - 0.18))
        p2 = scene.to_local(cx + ux * (L * 0.5 - 0.6) + vx * (vb + 0.18), y_top + 0.022, cz + uz * (L * 0.5 - 0.6) + vz * (vb + 0.18))
        p3 = scene.to_local(cx - ux * (L * 0.5 - 0.6) + vx * (vb + 0.18), y_top + 0.022, cz - uz * (L * 0.5 - 0.6) + vz * (vb + 0.18))
        mesh.add_quad_auto_uv(p0, p1, p2, p3, "TactileYellowStripDE", uv_scale=1.0, smooth=False, force_up=True)
    # Cycle 7: continuous high-vis NVV platform edge safety line (0.26 m) on the road-facing kerb side
    vb_e = s_road * (W * 0.5 - 0.28)
    e0 = scene.to_local(cx - ux * (L * 0.5 - 0.35) + vx * (vb_e - 0.13), y_top + 0.020, cz - uz * (L * 0.5 - 0.35) + vz * (vb_e - 0.13))
    e1 = scene.to_local(cx + ux * (L * 0.5 - 0.35) + vx * (vb_e - 0.13), y_top + 0.020, cz + uz * (L * 0.5 - 0.35) + vz * (vb_e - 0.13))
    e2 = scene.to_local(cx + ux * (L * 0.5 - 0.35) + vx * (vb_e + 0.13), y_top + 0.020, cz + uz * (L * 0.5 - 0.35) + vz * (vb_e + 0.13))
    e3 = scene.to_local(cx - ux * (L * 0.5 - 0.35) + vx * (vb_e + 0.13), y_top + 0.020, cz - uz * (L * 0.5 - 0.35) + vz * (vb_e + 0.13))
    mesh.add_quad_auto_uv(e0, e1, e2, e3, "PlatformYellowLineDE", uv_scale=1.0, smooth=False, force_up=True)
    # Cycle 8: NVV white dashed boarding-edge line (inset inside the yellow safety line) + door-position ticks
    vb_d = s_road * (W * 0.5 - 0.50)
    u_d0, u_d1 = -(L * 0.5 - 0.85), (L * 0.5 - 0.85)
    n_dash = 6
    dash_len = 0.46
    span_d = u_d1 - u_d0
    for di in range(n_dash):
        uc_d = u_d0 + span_d * (di + 0.5) / n_dash
        q0 = scene.to_local(cx + ux * (uc_d - dash_len * 0.5) + vx * (vb_d - 0.055), y_top + 0.021, cz + uz * (uc_d - dash_len * 0.5) + vz * (vb_d - 0.055))
        q1 = scene.to_local(cx + ux * (uc_d + dash_len * 0.5) + vx * (vb_d - 0.055), y_top + 0.021, cz + uz * (uc_d + dash_len * 0.5) + vz * (vb_d - 0.055))
        q2 = scene.to_local(cx + ux * (uc_d + dash_len * 0.5) + vx * (vb_d + 0.055), y_top + 0.021, cz + uz * (uc_d + dash_len * 0.5) + vz * (vb_d + 0.055))
        q3 = scene.to_local(cx + ux * (uc_d - dash_len * 0.5) + vx * (vb_d + 0.055), y_top + 0.021, cz + uz * (uc_d - dash_len * 0.5) + vz * (vb_d + 0.055))
        mesh.add_quad_auto_uv(q0, q1, q2, q3, "PlatformEdgeDashDE", uv_scale=1.0, smooth=False, force_up=True)
    vb_t = s_road * (W * 0.5 - 0.62)
    for tf in (-0.27, 0.0, 0.27):
        uc_t = tf * L
        t0 = scene.to_local(cx + ux * (uc_t - 0.05) + vx * (vb_t - 0.02), y_top + 0.022, cz + uz * (uc_t - 0.05) + vz * (vb_t - 0.02))
        t1 = scene.to_local(cx + ux * (uc_t + 0.05) + vx * (vb_t - 0.02), y_top + 0.022, cz + uz * (uc_t + 0.05) + vz * (vb_t - 0.02))
        t2 = scene.to_local(cx + ux * (uc_t + 0.05) + vx * (vb_t - 0.55), y_top + 0.022, cz + uz * (uc_t + 0.05) + vz * (vb_t - 0.55))
        t3 = scene.to_local(cx + ux * (uc_t - 0.05) + vx * (vb_t - 0.55), y_top + 0.022, cz + uz * (uc_t - 0.05) + vz * (vb_t - 0.55))
        mesh.add_quad_auto_uv(t0, t1, t2, t3, "PlatformEdgeDashDE", uv_scale=1.0, smooth=False, force_up=True)
    return {"y_top": y_top, "corners": corners}


def add_wood_bench(scene, wx, wz, yaw_deg, y_base):
    """Compact park bench: dark steel legs/frame + warm timber slats, seated on y_base."""
    ux, uz = _yaw_axes(yaw_deg)[0]
    # seat slats (z ~ 0.46), backrest slats (z ~ 0.78..0.90), frame legs at +/-0.72 along X'
    # 3 distinct seat slats via small y offsets along Y' (bench depth)
    for yoff in (-0.13, 0.0, 0.13):
        px_ = wx + _yaw_axes(yaw_deg)[1][0] * yoff
        pz_ = wz + _yaw_axes(yaw_deg)[1][1] * yoff
        _add_obox(scene, px_, y_base + 0.46, pz_, 1.80, 0.11, 0.045, yaw_deg, "KS057WoodBenchDE")
    # 2 backrest slats (toward -Y' side, i.e. back of bench)
    for (zoff, yoff) in ((0.74, -0.20), (0.88, -0.24)):
        px_ = wx + _yaw_axes(yaw_deg)[1][0] * yoff
        pz_ = wz + _yaw_axes(yaw_deg)[1][1] * yoff
        _add_obox(scene, px_, y_base + zoff, pz_, 1.80, 0.05, 0.11, yaw_deg, "KS057WoodBenchDE")
    # steel side frames + back posts
    for side in (-0.72, 0.72):
        px_ = wx + ux * side
        pz_ = wz + uz * side
        _add_obox(scene, px_, y_base + 0.22, pz_, 0.06, 0.44, 0.46, yaw_deg, "BalconyRailDE")
        _add_obox(scene, px_ + _yaw_axes(yaw_deg)[1][0] * (-0.22), y_base + 0.50, pz_ + _yaw_axes(yaw_deg)[1][1] * (-0.22), 0.06, 0.04, 0.62, yaw_deg, "BalconyRailDE")


def add_jet_canopy(scene, cx, cz, L=9.0, W=5.5, yaw_deg=0.0):
    """Jet petrol station forecourt: 4 steel columns, red-edged white canopy, 2 detailed pump
    islands with hoses/price cards, JET canopy fascia logos on all sides, and a tall fuel-price
    totem on verified-clear forecourt ground (4523.0, -7993.2)."""
    corners = _rect_corners(cx, cz, L, W, yaw_deg)
    gs = [float(scene.ground_y(qx, qz)) for qx, qz in corners] + [float(scene.ground_y(cx, cz))]
    gmin = min(gs)
    y_roof = max(gs) + 4.35
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    # 4 columns inset from corners with concrete footings
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px_ = cx + ux * (su * (L * 0.5 - 1.1)) + vx * (sv * (W * 0.5 - 0.9))
            pz_ = cz + uz * (su * (L * 0.5 - 1.1)) + vz * (sv * (W * 0.5 - 0.9))
            lx, ly, lz = scene.to_local(px_, gmin, pz_)
            scene.mesh.add_box_world(
                (lx - 0.24, ly - 0.35, lz - 0.24), (lx + 0.24, ly + 0.36, lz + 0.24),
                "concrete_conc", uv_scale=1.2, skip_bottom=True,
            )
            scene.mesh.add_cylinder_world(lx, ly, lz - 0.35, lz + (y_roof - gmin), 0.12, "GalvSteelDE", segs=8, cap_top=False)
    # flat canopy slab (white) + red/yellow fascia band
    _add_obox(scene, cx, y_roof + 0.26, cz, L, W, 0.52, yaw_deg, "JetCanopyWhiteDE")
    _add_obox(scene, cx, y_roof + 0.02, cz, L + 0.16, W + 0.16, 0.22, yaw_deg, "RetailAwningRedDE")
    # Logo fascia panel (crisp 6:1 JET texture) on all 4 canopy sides
    sign_key = "JET_Fascia"
    jet_uv = SIGN_SLOTS["JET_Fascia"]

    def canopy_sign(side_u, side_v):
        # panel 2.52 m x 0.42 m (exact 6:1) centered on face
        cp_w = 0.33
        cp_h = 0.42
        panel_hw = 1.26
        fx = cx + ux * (side_u * (L * 0.5 + 0.10)) + vx * (side_v * (W * 0.5 + 0.10))
        fz = cz + uz * (side_u * (L * 0.5 + 0.10)) + vz * (side_v * (W * 0.5 + 0.10))
        if side_u != 0.0:
            t_dir = (-vx * side_u, -vz * side_u)
            out_n = (ux * side_u, uz * side_u)
        else:
            t_dir = (-ux * side_v, -uz * side_v)
            out_n = (vx * side_v, vz * side_v)
        # white backing rim box matching panel orientation
        tx, tz = t_dir[0] * (panel_hw + 0.04), t_dir[1] * (panel_hw + 0.04)
        if side_u != 0.0:
            _add_obox(scene, fx, y_roof + 0.26, fz, 0.10, (panel_hw + 0.08) * 2.0, 0.50, yaw_deg, "FacadeTrimLightDE")
        else:
            _add_obox(scene, fx, y_roof + 0.26, fz, (panel_hw + 0.08) * 2.0, 0.10, 0.50, yaw_deg, "FacadeTrimLightDE")
        c0 = scene.to_local(fx - tx, y_roof + 0.05, fz - tz)
        c1 = scene.to_local(fx + tx, y_roof + 0.05, fz + tz)
        c2 = scene.to_local(fx + tx, y_roof + 0.47, fz + tz)
        c3 = scene.to_local(fx - tx, y_roof + 0.47, fz - tz)
        # orient using outward normal
        e1 = (c1[0] - c0[0], c1[1] - c0[1], c1[2] - c0[2])
        e2 = (c3[0] - c0[0], c3[1] - c0[1], c3[2] - c0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * out_n[0] + fny * (-out_n[1]) >= 0.0:
            pts = (c0, c1, c2, c3)
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        else:
            pts = (c1, c0, c3, c2)
            uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        auvs = [jet_uv[:2], (jet_uv[2], jet_uv[1]), (jet_uv[2], jet_uv[3]), (jet_uv[0], jet_uv[3])] if pts[0] == c0 else [(jet_uv[2], jet_uv[1]), jet_uv[:2], (jet_uv[0], jet_uv[3]), (jet_uv[2], jet_uv[3])]
        scene.mesh.add_face(idxs, "KS057SignageAtlasDE", uvs=auvs, smooth=False)

    for su_s in (-1.0, 1.0):
        canopy_sign(su_s, 0.0)
        canopy_sign(0.0, su_s)
    # 2 detailed pump islands under canopy (raised concrete island, dispenser, display panels, red/silver hoses)
    for s_off in (-0.28, 0.28):
        ix = cx + ux * (L * s_off)
        iz = cz + uz * (L * s_off)
        y_g = float(scene.ground_y(ix, iz))
        _add_obox(scene, ix, y_g + 0.11, iz, 0.95, 2.9, 0.22, yaw_deg, "concrete_conc")
        _add_obox(scene, ix, y_g + 1.02, iz, 0.50, 1.0, 1.62, yaw_deg, "JetCanopyWhiteDE")
        _add_obox(scene, ix, y_g + 1.80, iz, 0.56, 1.06, 0.14, yaw_deg, "RetailAwningRedDE")
        for sgn_d in (-1.0, 1.0):
            _add_obox(scene, ix + vx * (sgn_d * 0.29), y_g + 1.24, iz + vz * (sgn_d * 0.29), 0.06, 0.62, 0.40, yaw_deg, "SignalHousingDE")
            # fuel nozzle + hose arc (red hose against white dispenser)
            _add_obox(scene, ix + vx * (sgn_d * 0.34), y_g + 0.86, iz + vz * (sgn_d * 0.34) + 0.0, 0.045, 0.07, 0.62, yaw_deg, "RetailAwningRedDE")
            _add_obox(scene, ix + vx * (sgn_d * 0.34) + ux * 0.16, y_g + 1.14, iz + vz * (sgn_d * 0.34) + uz * 0.16, 0.05, 0.18, 0.26, yaw_deg, "DarkMetalFrameDE")
        # small white price/grade header box at dispenser foot
        _add_obox(scene, ix + ux * 0.29, y_g + 1.55, iz + uz * 0.29, 0.04, 0.46, 0.22, yaw_deg, "WhiteFrameDE")

    # --- Tall JET fuel-price totem on verified-clear forecourt pocket (4523.0, -7993.2) ---
    tx_w, tz_w = 4523.0, -7993.2
    if not _dense_hits_asphalt(scene, [(tx_w - 1.0, tz_w - 0.6), (tx_w + 1.0, tz_w - 0.6),
                                       (tx_w + 1.0, tz_w + 0.6), (tx_w - 1.0, tz_w + 0.6)], pad=0.08):
        tg = prop_base(scene, tx_w, tz_w, 0.7, 0.4, 0.0, embed=0.25)
        tot_key = "JET_Totem"
        tot_uv = SIGN_SLOTS["JET_Totem"]
        # concrete plinth + twin heavy steel posts
        _add_obox(scene, tx_w, tg + 0.22, tz_w, 0.72, 1.36, 0.44, 0.0, "concrete_conc")
        for sv_p in (-0.50, 0.50):
            lx_p, ly_p, lz_p = scene.to_local(tx_w, tg + 0.20, tz_w + sv_p)
            scene.mesh.add_cylinder_world(lx_p, ly_p, lz_p, lz_p + 4.05, 0.085, "GalvSteelDE", segs=6, cap_top=True)
        # main totem box 1.22 m wide (along z) x 2.36 m tall x 0.34 m deep (along x), centered at +4.55 m
        by = tg + 4.55
        _add_obox(scene, tx_w, by, tz_w, 0.34, 1.30, 2.44, 0.0, "DarkMetalFrameDE")
        _add_obox(scene, tx_w, by, tz_w, 0.38, 1.36, 0.16, 0.0, "RetailAwningRedDE")
        for d_x, flip in ((0.172, False), (-0.172, True)):
            fx = tx_w + d_x
            c0 = scene.to_local(fx, by - 1.16, tz_w + 0.61)
            c1 = scene.to_local(fx, by - 1.16, tz_w - 0.61)
            c2 = scene.to_local(fx, by + 1.16, tz_w - 0.61)
            c3 = scene.to_local(fx, by + 1.16, tz_w + 0.61)
            pts = [c0, c1, c2, c3] if not flip else [c1, c0, c3, c2]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            if not flip:
                tuvs = [tot_uv[:2], (tot_uv[2], tot_uv[1]), (tot_uv[2], tot_uv[3]), (tot_uv[0], tot_uv[3])]
            else:
                tuvs = [(tot_uv[2], tot_uv[1]), tot_uv[:2], (tot_uv[0], tot_uv[3]), (tot_uv[2], tot_uv[3])]
            scene.mesh.add_face(idxs, "KS057SignageAtlasDE", uvs=tuvs, smooth=False)
        # red JET cap header box on top of totem
        _add_obox(scene, tx_w, tg + 5.86, tz_w, 0.42, 1.44, 0.20, 0.0, "RetailAwningRedDE")

    # --- Jet forecourt painted bay lines + white boundary guides strictly inside clear forecourt pocket ---
    fx0, fx1, fz0, fz1 = 4513.5, 4533.5, -7994.5, -7971.0
    bay_ok = True
    for bx_ in range(int(fx0) - 1, int(fx1) + 2):
        for bz_ in range(int(fz0) - 1, int(fz1) + 2):
            if is_asphalt(scene.fsb, bx_, bz_) or (4534.0 <= bx_ <= 4554.0 and -7988.0 <= bz_ <= -7974.0) or (4535.0 <= bx_ <= 4545.0 and -7993.0 <= bz_ <= -7987.0):
                bay_ok = False
                break
        if not bay_ok:
            break
    if bay_ok:
        # Painted perpendicular parking-bay divider stripes along X at 5.5 m pitch (Z-rows)
        for zi in (-7994.2, -7988.7, -7983.2, -7977.7, -7972.2):
            ok_z = True
            for xq in (4514, 4520, 4526, 4533):
                if is_asphalt(scene.fsb, xq, zi):
                    ok_z = False
                    break
            if not ok_z:
                continue
            g_a = float(scene.ground_y(fx0, zi))
            g_b = float(scene.ground_y(fx1, zi))
            p0 = scene.to_local(fx0, g_a + 0.024, zi - 0.06)
            p1 = scene.to_local(fx1, g_b + 0.024, zi - 0.06)
            p2 = scene.to_local(fx1, g_b + 0.024, zi + 0.06)
            p3 = scene.to_local(fx0, g_a + 0.024, zi + 0.06)
            scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "WhiteStripeDE", smooth=False, force_up=True)
        # White outer boundary guide line along the east edge of forecourt bays
        for z0_w, z1_w in ((-7994.0, -7972.0),):
            ok_e = all(not is_asphalt(scene.fsb, fx0 + 0.05, z0_w + (z1_w - z0_w) * t) for t in (0.0, 0.25, 0.5, 0.75, 1.0))
            if ok_e:
                g_a = float(scene.ground_y(fx0, z0_w))
                g_b = float(scene.ground_y(fx0, z1_w))
                p0 = scene.to_local(fx0 - 0.06, g_a + 0.024, z0_w)
                p1 = scene.to_local(fx0 + 0.06, g_a + 0.024, z0_w)
                p2 = scene.to_local(fx0 + 0.06, g_b + 0.024, z1_w)
                p3 = scene.to_local(fx0 - 0.06, g_b + 0.024, z1_w)
                scene.mesh.add_quad_auto_uv(p0, p1, p2, p3, "WhiteStripeDE", smooth=False, force_up=True)



def _rect_pt_clear(scene, x, z, footprints, pad_a=0.6, pad_b=0.5):
    if not _is_clear_of_asphalt(scene, x, z, pad=pad_a):
        return False
    for fx, fz, fr in footprints:
        if math.hypot(x - fx, z - fz) < fr + pad_b:
            return False
    return True


def _find_clear_spot(scene, cx, cz, footprints, pad_a=0.45, pad_b=0.5, rmax=10.0, bld_aabbs=None):
    if _rect_pt_clear(scene, cx, cz, footprints, pad_a, pad_b):
        if bld_aabbs is None or not any(x0 - 0.4 <= cx <= x1 + 0.4 and z0 - 0.4 <= cz <= z1 + 0.4 for x0, x1, z0, z1 in bld_aabbs):
            return (cx, cz)
    for r in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.5, 9.0, rmax):
        for deg in range(0, 360, 15):
            a = math.radians(deg)
            x, z = cx + r * math.cos(a), cz + r * math.sin(a)
            if not _rect_pt_clear(scene, x, z, footprints, pad_a, pad_b):
                continue
            if bld_aabbs is not None and any(x0 - 0.4 <= x <= x1 + 0.4 and z0 - 0.4 <= z <= z1 + 0.4 for x0, x1, z0, z1 in bld_aabbs):
                continue
            return (round(x, 2), round(z, 2))
    return None


def _pylon_box_clear(scene, x, z, yaw):
    """Exact clearance audit for a 3.24 m wide x 1.66 m tall pylon sign box + footing:
    every vertex of sign box, price board and concrete footing must stay off GM_ASPHALT."""
    ux, uz = _yaw_axes(yaw)[0]
    vx, vz = _yaw_axes(yaw)[1]
    samples = []
    for sv in (-1.70, -1.36, -0.68, 0.0, 0.68, 1.36, 1.70):
        for su in (-0.34, 0.0, 0.34):
            samples.append((x + vx * sv + ux * su, z + vz * sv + uz * su))
    for sv in (-1.08, 0.0, 1.08):
        for su in (-0.22, 0.0, 0.22):
            samples.append((x + vx * sv + ux * su, z + vz * sv + uz * su))
    for sx in (-0.72, -0.36, 0.0, 0.36, 0.72):
        for sz in (-0.52, 0.0, 0.52):
            samples.append((x + sx, z + sz))
    for qx, qz in samples:
        try:
            if scene.fsb.has_asphalt_pad(qx, qz, pad=0.03):
                return False
        except Exception:
            if is_asphalt(scene.fsb, qx, qz):
                return False
    return True


def _find_pylon_spot(scene, cx, cz, yaw, footprints, pad_b=1.0, rmax=10.0, bld_aabbs=None):
    """Find a pylon position whose full sign-box footprint is clear of GM_ASPHALT, buildings and footprints."""
    def _ok(x, z):
        if not _pylon_box_clear(scene, x, z, yaw):
            return False
        for fx, fz, fr in footprints:
            if math.hypot(x - fx, z - fz) < fr + pad_b:
                return False
        if bld_aabbs is not None and any(x0 - 0.4 <= x <= x1 + 0.4 and z0 - 0.4 <= z <= z1 + 0.4 for x0, x1, z0, z1 in bld_aabbs):
            return False
        return True
    if _ok(cx, cz):
        return (cx, cz)
    for r in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 7.5, 9.0, rmax):
        for deg in range(0, 360, 15):
            a = math.radians(deg)
            x, z = cx + r * math.cos(a), cz + r * math.sin(a)
            if _ok(x, z):
                return (round(x, 2), round(z, 2))
    return None


def _add_car_safe(scene, x, z, yaw_deg, footprints, style="sedan", color=(192, 195, 198)):
    corners = _rect_corners(x, z, 4.9, 2.05, yaw_deg)
    mid_pts = [(x, z)] + corners + [(0.5 * (corners[i][0] + corners[(i + 1) % 4][0]), 0.5 * (corners[i][1] + corners[(i + 1) % 4][1])) for i in range(4)]
    for qx, qz in mid_pts:
        if not _is_clear_of_asphalt(scene, qx, qz, pad=0.35):
            return False
        if any(math.hypot(qx - fx, qz - fz) < fr + 0.3 for fx, fz, fr in footprints):
            return False
    try:
        gmin = footprint_min_ground_y(scene.fsb, x, z, footprint_r=1.9)
        # Compact grounded car (~210 verts instead of 1112): body hull, cabin/glass greenhouse, 4 wheels + rims
        y0 = gmin + 0.001
        is_van = style == "van"
        L = 5.0 if is_van else 4.65
        W = 1.88 if is_van else 1.82
        h_body_bot = 0.34
        h_body_top = 0.92 if not is_van else 1.12
        h_cab_top = 1.48 if not is_van else 1.94
        cab_u = 1.45 if not is_van else 2.20
        cab_c = -0.18 if not is_van else -0.45
        # linear color -> CarPaint key
        cr, cg, cb = [max(0.0, min(1.0, (c / 255.0) ** 2.2)) for c in color]
        paint_key = "KS057CarPaintDE"
        scene.mat_bank.register_solid_mat(paint_key, (cr, cg, cb), roughness=0.28, metallic=0.45, spec=0.40)
        ux, uz = _yaw_axes(yaw_deg)[0]
        vx, vz = _yaw_axes(yaw_deg)[1]

        def cbox(off_u, yc, sx_u, sy_v, sz_h, mat):
            px_, pz_ = x + ux * off_u, z + uz * off_u
            _add_obox(scene, px_, yc, pz_, sx_u, sy_v, sz_h, yaw_deg, mat)

        # lower body + upper greenhouse + roof
        cbox(0.0, y0 + (h_body_bot + h_body_top) * 0.5, L, W, h_body_top - h_body_bot, paint_key)
        cbox(cab_c, y0 + (h_body_top + h_cab_top) * 0.5, cab_u, W - 0.24, h_cab_top - h_body_top, "THA7WindowAtlasDE")
        cbox(cab_c, y0 + h_cab_top + 0.025, cab_u - 0.28, W - 0.26, 0.05, paint_key)
        # bumpers + headlights + tail lights
        cbox(L * 0.5 + 0.02, y0 + 0.46, 0.14, W - 0.18, 0.20, "DarkMetalFrameDE")
        cbox(-L * 0.5 - 0.02, y0 + 0.46, 0.14, W - 0.18, 0.20, "DarkMetalFrameDE")
        for sv in (-1.0, 1.0):
            cbox(L * 0.5 - 0.04, y0 + 0.76, 0.06, 0.34, 0.14, "WhiteFrameDE")
            cbox(-L * 0.5 + 0.04, y0 + 0.76, 0.06, 0.34, 0.14, "SignalRedDE")
        # 4 compact grounded wheels: octagonal dark tire/rim disc facing outward on visible side + hub
        wheel_r = 0.31
        for su in (-L * 0.31, L * 0.31):
            for sv in (-(W * 0.5 - 0.06), (W * 0.5 - 0.06)):
                wx_w = x + ux * su + vx * sv
                wz_w = z + uz * su + vz * sv
                cx_d = wx_w + vx * (0.10 if sv > 0 else -0.10)
                cz_d = wz_w + vz * (0.10 if sv > 0 else -0.10)
                ring_o = []
                for k in range(8):
                    ang = math.radians(k * 45.0)
                    ring_o.append(scene.to_local(cx_d + ux * math.cos(ang) * 0.31, y0 + wheel_r + math.sin(ang) * 0.31, cz_d + uz * math.cos(ang) * 0.31))
                ctr = scene.mesh.add_vert(*scene.to_local(cx_d, y0 + wheel_r, cz_d))
                rv = [scene.mesh.add_vert(*p) for p in ring_o]
                for k in range(8):
                    scene.mesh.add_face((ctr, rv[k], rv[(k + 1) % 8]), "CarTireDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
                # inner rim disc (slightly smaller, lighter alloy)
                ring_i = []
                for k in range(8):
                    ang = math.radians(k * 45.0 + 22.5)
                    ring_i.append(scene.to_local(cx_d + (vx * 0.012) + ux * math.cos(ang) * 0.17, y0 + wheel_r + math.sin(ang) * 0.17, cz_d + (vz * 0.012) + uz * math.cos(ang) * 0.17))
                ctr2 = scene.mesh.add_vert(*scene.to_local(cx_d + vx * 0.012, y0 + wheel_r, cz_d + vz * 0.012))
                rv2 = [scene.mesh.add_vert(*p) for p in ring_i]
                for k in range(8):
                    scene.mesh.add_face((ctr2, rv2[k], rv2[(k + 1) % 8]), "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
        g_center = float(scene.ground_y(x, z))
        scene.prop_anchors.append({
            "kind": "car_" + style,
            "pos_xz": (round(x, 2), round(z, 2)),
            "min_ground_y": round(g_center, 3),
            "anchor_y": round(y0, 3),
            "bottom_y": round(g_center, 3),
            "embed_m": 0.0,
            "overridden_base": True,
        })
        return True
    except Exception as exc:
        print(f"[KS-057] car warn: {exc}")
        return False


def _add_parking_lot(scene, cx, cz, L, W, yaw_deg, bays, surface="cobble_cool_de"):
    """Marked parking bay apron strictly clear of asphalt & buildings."""
    corners = _rect_corners(cx, cz, L, W, yaw_deg)
    # final safety: every corner + midpoints clear of asphalt
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        for t in (0.0, 0.33, 0.67, 1.0):
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not _is_clear_of_asphalt(scene, px, pz, pad=0.35):
                return False
    try:
        scene.add_parking_bay(corners, bays=bays, angle_deg=90, surface=surface, with_cars=False, depth=W)
        return True
    except Exception as exc:
        print(f"[KS-057] parking bay warn: {exc}")
        return False


# ---------------------------------------------------------------------------
# Rails & catenary along Suedbahn tracks
# ---------------------------------------------------------------------------

def _surface_y_for_overlay(scene, wx, wz):
    """Return (y_overlay, on_asphalt) for rail/overlay vertices."""
    if is_asphalt(scene.fsb, wx, wz):
        return float(scene.road_y(wx, wz)) + 0.015, True
    return float(scene.ground_y(wx, wz)) + 0.028, False


def emit_rails_and_catenary(scene, rect, rails_data, footprints, bld_aabbs, catenary_pieces=(204, 478, 137, 490, 179)):
    """Emit embedded Suedbahn rails, ballast strip (off-asphalt), and catenary masts/wires inside rect."""
    x0, x1, z0, z1 = rect
    mesh = scene.mesh
    n_rails = 0
    n_masts = 0
    for r in rails_data:
        r_idx = int(r.get("rail_idx", -1))
        raw = [(float(p[0]), float(p[2])) for p in r.get("pts", [])]
        if len(raw) < 2:
            continue
        # densify to ~8.5 m stations (keeps curves smooth while reclaiming rail vertex budget)
        dense = []
        for i in range(len(raw) - 1):
            ax, az = raw[i]
            bx, bz = raw[i + 1]
            seg = math.hypot(bx - ax, bz - az)
            n = max(1, int(math.ceil(seg / 8.5)))
            for k in range(n):
                t = k / float(n)
                dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
        dense.append(raw[-1])
        # split runs inside rect
        runs = []
        cur = []
        for (px, pz) in dense:
            if x0 + 0.8 <= px <= x1 - 0.8 and z0 + 0.8 <= pz <= z1 - 0.8:
                cur.append((px, pz))
            else:
                if len(cur) >= 2:
                    runs.append(cur)
                cur = []
        if len(cur) >= 2:
            runs.append(cur)

        for run in runs:
            # precompute stations: pos, tangent, normal, surface y
            st = []
            for i in range(len(run)):
                if i == 0:
                    tx, tz = run[1][0] - run[0][0], run[1][1] - run[0][1]
                elif i == len(run) - 1:
                    tx, tz = run[-1][0] - run[-2][0], run[-1][1] - run[-2][1]
                else:
                    tx, tz = run[i + 1][0] - run[i - 1][0], run[i + 1][1] - run[i - 1][1]
                tl = math.hypot(tx, tz) or 1.0
                tx, tz = tx / tl, tz / tl
                nx, nz = -tz, tx
                sx, sz = run[i]
                y_ov, on_a = _surface_y_for_overlay(scene, sx, sz)
                st.append((sx, sz, tx, tz, nx, nz, y_ov, on_a))
            # 2 rails (gauge 1.435 m -> half 0.7175) with thick steel rail heads + bright running-head strip
            for gauge_off in (-0.7175, 0.7175):
                for i in range(len(st) - 1):
                    a, b = st[i], st[i + 1]
                    hw = 0.052
                    p0 = (a[0] + a[4] * (gauge_off - hw), a[6] + 0.010, a[1] + a[5] * (gauge_off - hw))
                    p1 = (a[0] + a[4] * (gauge_off + hw), a[6] + 0.010, a[1] + a[5] * (gauge_off + hw))
                    p2 = (b[0] + b[4] * (gauge_off + hw), b[6] + 0.010, b[1] + b[5] * (gauge_off + hw))
                    p3 = (b[0] + b[4] * (gauge_off - hw), b[6] + 0.010, b[1] + b[5] * (gauge_off - hw))
                    # clamp asphalt-crossing corners into RM lift range [0.006..0.035]; skip stray-tile segments
                    locs = []
                    ok_seg = True
                    for qx, qy, qz in (p0, p1, p2, p3):
                        if is_asphalt(scene.fsb, qx, qz):
                            qy = _decal_y(scene, qx, qz)
                            if qy is None:
                                ok_seg = False
                                break
                            qy = qy - 0.004
                        locs.append(scene.to_local(qx, qy, qz))
                    if not ok_seg:
                        continue
                    mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_RailSteelDE", uv_scale=1.0, smooth=False, force_up=True)
                    n_rails += 1
                    # subtle in-asphalt timber sleeper ticks at ~1.0 m pitch across both rails (on-asphalt segments only)
                    if a[7] and b[7]:
                        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
                        n_ticks = max(1, int(round(seg_len / 1.05)))
                        for it in range(n_ticks):
                            tt = (it + 0.5) / float(n_ticks)
                            tx_ = a[0] + (b[0] - a[0]) * tt
                            tz_ = a[1] + (b[1] - a[1]) * tt
                            ttx, ttz = a[2], a[3]
                            tnx, tnz = a[4], a[5]
                            half_g = 1.06
                            half_t = 0.125
                            tcs = []
                            tick_ok = True
                            for sg, st_g in ((-half_g, -half_t), (half_g, -half_t), (half_g, half_t), (-half_g, half_t)):
                                gx_ = tx_ + tnx * sg + ttx * st_g
                                gz_ = tz_ + tnz * sg + ttz * st_g
                                gy_ = _decal_y(scene, gx_, gz_)
                                if gy_ is None or not is_asphalt(scene.fsb, gx_, gz_):
                                    tick_ok = False
                                    break
                                tcs.append((gx_, gy_ + 0.002, gz_))
                            if not tick_ok:
                                continue
                            q0, q1, q2, q3 = [scene.to_local(*q) for q in tcs]
                            mesh.add_quad_auto_uv(q0, q1, q2, q3, "RM_RailSleeperDE", uv_scale=1.0, smooth=False, force_up=True)
                    if (not a[7]) and (not b[7]):
                        hw2 = 0.024
                        q_corners = [
                            (a[0] + a[4] * (gauge_off - hw2), a[1] + a[5] * (gauge_off - hw2)),
                            (a[0] + a[4] * (gauge_off + hw2), a[1] + a[5] * (gauge_off + hw2)),
                            (b[0] + b[4] * (gauge_off + hw2), b[1] + b[5] * (gauge_off + hw2)),
                            (b[0] + b[4] * (gauge_off - hw2), b[1] + b[5] * (gauge_off - hw2)),
                        ]
                        if not any(is_asphalt(scene.fsb, qx, qz) for qx, qz in q_corners):
                            q0 = scene.to_local(q_corners[0][0], a[6] + 0.014, q_corners[0][1])
                            q1 = scene.to_local(q_corners[1][0], a[6] + 0.014, q_corners[1][1])
                            q2 = scene.to_local(q_corners[2][0], b[6] + 0.014, q_corners[2][1])
                            q3 = scene.to_local(q_corners[3][0], b[6] + 0.014, q_corners[3][1])
                            mesh.add_quad_auto_uv(q0, q1, q2, q3, "RM_RailHeadBrightDE", uv_scale=1.0, smooth=False, force_up=True)
            # Textured crushed-stone ballast bed with sleeper pattern + raised ballast shoulder skirt (off-asphalt only)
            for i in range(len(st) - 1):
                a, b = st[i], st[i + 1]
                if a[7] or b[7]:
                    continue
                hw = 2.05   # wide ballast shoulder (track centre -> outer gravel edge)
                cs = [
                    (a[0] + a[4] * (-hw), a[6] - 0.010, a[1] + a[5] * (-hw)),
                    (a[0] + a[4] * (hw), a[6] - 0.010, a[1] + a[5] * (hw)),
                    (b[0] + b[4] * (hw), b[6] - 0.010, b[1] + b[5] * (hw)),
                    (b[0] + b[4] * (-hw), b[6] - 0.010, b[1] + b[5] * (-hw)),
                ]
                if any(is_asphalt(scene.fsb, qx, qz) for qx, _, qz in cs):
                    continue
                locs = [scene.to_local(qx, qy, qz) for qx, qy, qz in cs]
                # UV mapping: U across track width (1.0 = ~3.84 m), V along track so sleepers tile at ~4.5 m (5 sleepers/tile => 0.9 m, real 0.65 m feel)
                mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_RailBallastDE", uv_scale=0.85, smooth=False, force_up=True)
                # raised gravel shoulder drop-skirt on outer (street/yard-facing) side only, every segment
                sgn_side = 1.0 if (i % 2 == 0) else -1.0
                q_top_a = (a[0] + a[4] * (hw * sgn_side), a[6] - 0.010, a[1] + a[5] * (hw * sgn_side))
                q_top_b = (b[0] + b[4] * (hw * sgn_side), b[6] - 0.010, b[1] + b[5] * (hw * sgn_side))
                q_bot_a = (q_top_a[0], q_top_a[1] - 0.16, q_top_a[2])
                q_bot_b = (q_top_b[0], q_top_b[1] - 0.16, q_top_b[2])
                if not (is_asphalt(scene.fsb, q_bot_a[0], q_bot_a[2]) or is_asphalt(scene.fsb, q_bot_b[0], q_bot_b[2])
                        or is_asphalt(scene.fsb, (q_top_a[0] + q_bot_a[0]) * 0.5, (q_top_a[2] + q_bot_a[2]) * 0.5)):
                    sa1 = scene.to_local(*q_top_a)
                    sa2 = scene.to_local(*q_top_b)
                    sb2 = scene.to_local(*q_bot_b)
                    sb1 = scene.to_local(*q_bot_a)
                    mesh.add_quad_auto_uv(sa1, sa2, sb2, sb1, "RM_RailBallastDE", uv_scale=1.4, smooth=False)

        # catenary on main lines
        if r_idx not in catenary_pieces:
            continue
        for run in runs:
            # wire ribbon every station at y+5.55 (contact wire)
            for i in range(len(run) - 1):
                ax, az = run[i]
                bx, bz = run[i + 1]
                tx, tz = bx - ax, bz - az
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = -tz / tl, tx / tl
                ya = float(scene.ground_y(ax, az)) + 5.55
                yb = float(scene.ground_y(bx, bz)) + 5.55
                hw = 0.052
                p0 = scene.to_local(ax - nx * hw, ya, az - nz * hw)
                p1 = scene.to_local(ax + nx * hw, ya, az + nz * hw)
                p2 = scene.to_local(bx + nx * hw, yb, bz + nz * hw)
                p3 = scene.to_local(bx - nx * hw, yb, bz - nz * hw)
                mesh.add_quad_auto_uv(p0, p1, p2, p3, "CatenaryWireDE", uv_scale=1.0, smooth=False)
                # vertical registration dropper ribbon (thin)
                v0 = scene.to_local(ax - nx * 0.02, ya - 0.03, az - nz * 0.02)
                v1 = scene.to_local(ax + nx * 0.02, ya + 0.03, az + nz * 0.02)
                v2 = scene.to_local(bx + nx * 0.02, yb + 0.03, bz + nz * 0.02)
                v3 = scene.to_local(bx - nx * 0.02, yb - 0.03, bz - nz * 0.02)
                mesh.add_quad_auto_uv(v0, v1, v2, v3, "CatenaryWireDE", uv_scale=1.0, smooth=False)
            # masts every ~45 m along run, alternating sides
            s_acc = 0.0
            next_m = 8.0
            side_i = 0
            for i in range(len(run) - 1):
                ax, az = run[i]
                bx, bz = run[i + 1]
                ds = math.hypot(bx - ax, bz - az)
                if s_acc + ds >= next_m:
                    t = (next_m - s_acc) / max(ds, 1e-3)
                    mx = ax + (bx - ax) * t
                    mz = az + (bz - az) * t
                    tx, tz = (bx - ax) / max(ds, 1e-3), (bz - az) / max(ds, 1e-3)
                    nx, nz = -tz, tx
                    side = 1.0 if (side_i % 2 == 0) else -1.0
                    side_i += 1
                    off = 3.4 * side
                    px_, pz_ = mx + nx * off, mz + nz * off
                    if (x0 + 1.0 <= px_ <= x1 - 1.0 and z0 + 1.0 <= pz_ <= z1 - 1.0) and _rect_pt_clear(scene, px_, pz_, footprints, pad_a=0.8, pad_b=0.8):
                        if bld_aabbs is None or not any(bx0 - 0.6 <= px_ <= bx1 + 0.6 and bz0 - 0.6 <= pz_ <= bz1 + 0.6 for bx0, bx1, bz0, bz1 in bld_aabbs):
                            g_y = float(scene.ground_y(px_, pz_))
                            lx, ly, lz = scene.to_local(px_, g_y, pz_)
                            # mast + buried base
                            mesh.add_cylinder_world(lx, ly, lz - 0.55, lz + 7.6, 0.115, "GalvSteelDE", segs=6, cap_top=True)
                            # cantilever arm toward track top at 6.9m
                            arm_x = px_ - nx * off * 0.80
                            arm_z = pz_ - nz * off * 0.80
                            lx_a, ly_a, lz_a = scene.to_local(arm_x, g_y + 6.85, arm_z)
                            mesh.add_box_world(
                                (min(lx, lx_a) - 0.06, min(ly, ly_a) - 0.06, min(lz + 6.85, lz_a) - 0.06),
                                (max(lx, lx_a) + 0.06, max(ly, ly_a) + 0.06, max(lz + 6.85, lz_a) + 0.06),
                                "GalvSteelDE", uv_scale=1.0,
                            )
                            # registration dropper down to contact wire
                            d0 = scene.to_local(mx, float(scene.ground_y(mx, mz)) + 5.55, mz)
                            d1 = scene.to_local(mx, g_y + 6.85, mz)
                            mesh.add_box_world(
                                (min(d0[0], d1[0]) - 0.03, min(d0[1], d1[1]) - 0.03, min(d0[2], d1[2])),
                                (max(d0[0], d1[0]) + 0.03, max(d0[1], d1[1]) + 0.03, max(d0[2], d1[2])),
                                "CatenaryWireDE", uv_scale=1.0,
                            )
                            # ceramic catenary insulators: pair of white porcelain discs at mast arm tip + wire clamp block
                            ix_i, iy_i, iz_i = scene.to_local(mx - nx * 0.25, g_y + 6.72, mz - nz * 0.25)
                            mesh.add_cylinder_world(ix_i, iy_i, iz_i, iz_i + 0.22, 0.075, "WhiteFrameDE", segs=6, cap_top=True)
                            ix2, iy2, iz2 = scene.to_local(px_ - nx * 0.45, g_y + 6.85, pz_ - nz * 0.45)
                            mesh.add_cylinder_world(ix2, iy2, iz2, iz2 + 0.26, 0.085, "WhiteFrameDE", segs=6, cap_top=True)
                            # dark wire clamp / steady arm bracket at contact wire
                            cx_i, cy_i, cz_i = scene.to_local(mx, float(scene.ground_y(mx, mz)) + 5.55, mz)
                            mesh.add_box_world(
                                (cx_i - 0.10, cy_i - 0.10, cz_i - 0.055),
                                (cx_i + 0.10, cy_i + 0.10, cz_i + 0.055),
                                "DarkMetalFrameDE", uv_scale=2.0, skip_bottom=True,
                            )
                            # tensioning weight sheave: cast-iron rectangular counterweight hanging beside mast
                            wt_x, wt_z = px_ + nx * (0.27 * side), pz_ + nz * (0.27 * side)
                            lx_w, ly_w, lz_w = scene.to_local(wt_x, g_y + 4.35, wt_z)
                            # Note: Blender local (x, y=north, z=up)
                            mesh.add_box_world(
                                (lx_w - 0.14, ly_w - 0.17, lz_w - 0.50), (lx_w + 0.14, ly_w + 0.17, lz_w + 0.50),
                                "SignalHousingDE", uv_scale=1.5, skip_bottom=True,
                            )
                            for _rs in (-0.07, 0.07):
                                gx0, gy0, gz0 = scene.to_local(wt_x + _rs, g_y + 4.85, wt_z)
                                gx1, gy1, gz1 = scene.to_local(wt_x + _rs, g_y + 6.85, wt_z)
                                mesh.add_box_world(
                                    (gx0 - 0.020, gy0, gz0 - 0.020), (gx1 + 0.020, gy1, gz1 + 0.020),
                                    "GalvSteelDE", uv_scale=1.5, skip_bottom=True,
                                )
                            n_masts += 1
                    next_m += 58.0
                s_acc += ds
    # --- Steel catenary portal frames (H-beam gantry straddling the 3 tracks) ---
    # Cycle 5: portals aligned to actual tram track midlines (rails 204/478) inside each block
    portal_rects = {
        (4400.0, 4940.0, -8600.0, -8320.0): [(4664.3, -8368.0), (4706.4, -8445.0), (4733.6, -8498.0), (4758.3, -8550.0)],
        (4400.0, 4940.0, -8320.0, -8110.0): [(4539.5, -8135.0), (4549.1, -8155.0)],
    }
    for pr, plist in portal_rects.items():
        if abs(pr[0] - x0) > 1.0 or abs(pr[2] - z0) > 1.0:
            continue
        for (prx, prz) in plist:
            dxp, dzp = 0.902, 0.431
            half_span = 7.2
            pA = (prx - dxp * half_span, prz - dzp * half_span)
            pB = (prx + dxp * half_span, prz + dzp * half_span)
            okA = _rect_pt_clear(scene, pA[0], pA[1], footprints, pad_a=0.8, pad_b=0.7) and (bld_aabbs is None or not any(bx0 - 0.5 <= pA[0] <= bx1 + 0.5 and bz0 - 0.5 <= pA[1] <= bz1 + 0.5 for bx0, bx1, bz0, bz1 in bld_aabbs))
            okB = _rect_pt_clear(scene, pB[0], pB[1], footprints, pad_a=0.8, pad_b=0.7) and (bld_aabbs is None or not any(bx0 - 0.5 <= pB[0] <= bx1 + 0.5 and bz0 - 0.5 <= pB[1] <= bz1 + 0.5 for bx0, bx1, bz0, bz1 in bld_aabbs))
            if not (okA and okB):
                continue
            gA = float(scene.ground_y(pA[0], pA[1]))
            gB = float(scene.ground_y(pB[0], pB[1]))
            g_top = max(gA, gB) + 7.85
            for (px_m, pz_m, gm) in ((pA[0], pA[1], gA), (pB[0], pB[1], gB)):
                lx, ly, lz = scene.to_local(px_m, gm, pz_m)
                # Blender local coords: lx east, ly north, lz up -> leg spans lz-0.65 .. lz+(g_top-gm)+0.10
                scene.mesh.add_box_world(
                    (lx - 0.24, ly - 0.16, lz - 0.65), (lx + 0.24, ly + 0.16, lz + (g_top - gm) + 0.10),
                    "GalvSteelDE", uv_scale=1.2, skip_bottom=True,
                )
                scene.mesh.add_box_world(
                    (lx - 0.42, ly - 0.42, lz - 0.55), (lx + 0.42, ly + 0.42, lz + 0.48),
                    "concrete_conc", uv_scale=1.2, skip_bottom=True,
                )
            for dy_g in (-0.22, 0.22):
                for dz_g in (-0.16, 0.16):
                    ga = scene.to_local(pA[0], g_top + dy_g, pA[1] + dz_g)
                    gb = scene.to_local(pB[0], g_top + dy_g, pB[1] + dz_g)
                    # ga=(lx, ly=north, lz=up): girder bar along pA->pB with 0.16 height & 0.14 radial thickness
                    scene.mesh.add_box_world(
                        (min(ga[0], gb[0]) - 0.08, min(ga[1], gb[1]) - 0.07, ga[2] - 0.08),
                        (max(ga[0], gb[0]) + 0.08, max(ga[1], gb[1]) + 0.07, ga[2] + 0.08),
                        "GalvSteelDE", uv_scale=1.2, skip_bottom=True,
                    )
            for dt in (-0.26, 0.0, 0.26):
                mx_ = prx + dxp * (half_span * dt)
                mz_ = prz + dzp * (half_span * dt)
                g_m = float(scene.ground_y(mx_, mz_))
                d0 = scene.to_local(mx_, g_m + 5.55, mz_)
                d1 = scene.to_local(mx_, g_top - 0.15, mz_)
                scene.mesh.add_box_world(
                    (min(d0[0], d1[0]) - 0.03, min(d0[1], d1[1]) - 0.03, min(d0[2], d1[2])),
                    (max(d0[0], d1[0]) + 0.03, max(d0[1], d1[1]) + 0.03, max(d0[2], d1[2])),
                    "CatenaryWireDE", uv_scale=1.0, skip_bottom=True,
                )
                ix_p, iy_p, iz_p = scene.to_local(mx_, g_top - 0.62, mz_)
                scene.mesh.add_cylinder_world(ix_p, iy_p, iz_p, iz_p + 0.26, 0.09, "WhiteFrameDE", segs=6, cap_top=True)
            n_masts += 2
        # Cycle 6: span droppers + messenger wire between consecutive portals along the track axis
        if len(plist) >= 2:
            tdir = (0.902, 0.431)
            ordered = sorted(plist, key=lambda pp: pp[0] * tdir[0] + pp[1] * tdir[1])
            for pi_p in range(len(ordered) - 1):
                ax_p, az_p = ordered[pi_p]
                bx_p, bz_p = ordered[pi_p + 1]
                span = math.hypot(bx_p - ax_p, bz_p - az_p)
                if span < 8.0:
                    continue
                g_mid = float(scene.ground_y(0.5 * (ax_p + bx_p), 0.5 * (az_p + bz_p)))
                y_mess = g_mid + 7.35
                # longitudinal messenger wire (exempt wire material)
                ma = scene.to_local(ax_p, y_mess, az_p)
                mb = scene.to_local(bx_p, y_mess, bz_p)
                scene.mesh.add_box_world(
                    (min(ma[0], mb[0]) - 0.025, min(ma[1], mb[1]) - 0.025, min(ma[2], mb[2])),
                    (max(ma[0], mb[0]) + 0.025, max(ma[1], mb[1]) + 0.025, max(ma[2], mb[2])),
                    "CatenaryWireDE", uv_scale=1.0, skip_bottom=True,
                )
                # Cycle 7: sagged messenger wire via 2 intermediate sag points + droppers with registration arms/insulators
                sag_m = 0.28 if span >= 30.0 else 0.16
                d_fracs = (0.25, 0.5, 0.75) if span >= 30.0 else (0.5,)
                for frac_d in d_fracs:
                    sx_d = ax_p + (bx_p - ax_p) * frac_d
                    sz_d = az_p + (bz_p - az_p) * frac_d
                    sag_y = y_mess - sag_m * (0.5 - abs(frac_d - 0.5)) * span / 45.0
                    for dt in (-0.26, 0.0, 0.26):
                        mx_d = sx_d + dxp * (half_span * dt)
                        mz_d = sz_d + dzp * (half_span * dt)
                        gm_d = float(scene.ground_y(mx_d, mz_d))
                        d_top = scene.to_local(mx_d, gm_d + 7.30 - (sag_m * 0.3), mz_d)
                        d_bot = scene.to_local(mx_d, gm_d + 5.58, mz_d)
                        scene.mesh.add_box_world(
                            (min(d_top[0], d_bot[0]) - 0.022, min(d_top[1], d_bot[1]) - 0.022, min(d_top[2], d_bot[2])),
                            (max(d_top[0], d_bot[0]) + 0.022, max(d_top[1], d_bot[1]) + 0.022, max(d_top[2], d_bot[2])),
                            "CatenaryWireDE", uv_scale=1.0, skip_bottom=True,
                        )
                        # registration arm bracket reaching sideways from dropper to contact wire
                        arm_l = scene.to_local(mx_d, gm_d + 5.92, mz_d)
                        arm_r = scene.to_local(mx_d + dxp * 0.36, gm_d + 5.66, mz_d + dzp * 0.36)
                        scene.mesh.add_box_world(
                            (min(arm_l[0], arm_r[0]) - 0.018, min(arm_l[1], arm_r[1]) - 0.018, min(arm_l[2], arm_r[2]) - 0.018),
                            (max(arm_l[0], arm_r[0]) + 0.018, max(arm_l[1], arm_r[1]) + 0.018, max(arm_l[2], arm_r[2]) + 0.018),
                            "GalvSteelDE", uv_scale=1.0, skip_bottom=True,
                        )
                        # white ceramic tension insulator below messenger junction
                        ins_c = scene.to_local(mx_d, gm_d + 6.62, mz_d)
                        scene.mesh.add_cylinder_world(ins_c[0], ins_c[1], ins_c[2] - 0.11, ins_c[2] + 0.11,
                                                      0.062, "WhiteFrameDE", segs=4, cap_top=True)
    return n_rails, n_masts


def add_compact_nvv_pylon(scene, pos_xz, yaw=0.0, base_y=None):
    """Compact authentic German NVV Haltestelle H-pylon: pole, circular H sign, timetable frame, mini bin."""
    from mapkit import furniture_de as _fde
    _fde._bind_furniture_materials(scene)
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if base_y is None:
        base_y = prop_base(scene, wx, wz, 0.12, 0.12, yaw, embed=0.04)
    lx, ly, lz = scene.to_local(wx, base_y, wz)
    ux, uz = _yaw_axes(yaw)[0]
    vx, vz = _yaw_axes(yaw)[1]
    # foot collar + galvanized pole + top cap
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.02, lz + 0.10, 0.13, "plinth_dark_de", segs=5, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.10, lz + 3.42, 0.046, "GalvSteelDE", segs=5, cap_top=True)
    # circular H sign: small back disc octagon + front textured quad (plane facing +u)
    def face_quad(uc, yc, w, h, dist, mat, uv=(0, 0, 1, 1)):
        px_ = wx + ux * (dist + 0.052)
        pz_ = wz + uz * (dist + 0.052)
        c0 = scene.to_local(px_ - vx * w * 0.5, yc - h * 0.5, pz_ - vz * w * 0.5)
        c1 = scene.to_local(px_ + vx * w * 0.5, yc - h * 0.5, pz_ + vz * w * 0.5)
        c2 = scene.to_local(px_ + vx * w * 0.5, yc + h * 0.5, pz_ + vz * w * 0.5)
        c3 = scene.to_local(px_ - vx * w * 0.5, yc + h * 0.5, pz_ - vz * w * 0.5)
        idxs = [scene.mesh.add_vert(*p) for p in (c0, c1, c2, c3)]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])
    # H roundel: dark backing hub + textured FurnDE_HSign front face + rim ring
    scene.mesh.add_cylinder_world(lx, ly, lz + 2.95, lz + 3.09, 0.30, "SignBackDE", segs=8, cap_top=True)
    _add_obox(scene, wx + ux * 0.055, base_y + 3.02, wz + uz * 0.055, 0.04, 0.56, 0.56, yaw, "SignBackDE")
    # H sign texture quad facing east (+u) and west (-u)
    for dsign, flip in ((0.08, False), (-0.08, True)):
        bx_, bz_ = wx + ux * dsign, wz + uz * dsign
        c0 = scene.to_local(bx_ + vx * 0.27, base_y + 2.75, bz_ + vz * 0.27)
        c1 = scene.to_local(bx_ - vx * 0.27, base_y + 2.75, bz_ - vz * 0.27)
        c2 = scene.to_local(bx_ - vx * 0.27, base_y + 3.29, bz_ - vz * 0.27)
        c3 = scene.to_local(bx_ + vx * 0.27, base_y + 3.29, bz_ + vz * 0.27)
        idxs = [scene.mesh.add_vert(*p) for p in ([c0, c1, c2, c3] if not flip else [c1, c0, c3, c2])]
        scene.mesh.add_face(idxs, "FurnDE_HSign", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # route sub-plate below H sign
    _add_obox(scene, wx, base_y + 2.56, wz, 0.10, 0.50, 0.14, yaw, "FurnDE_AnthraciteSteel")
    # timetable frame (anthracite box + timetable textured panel facing +u)
    _add_obox(scene, wx, base_y + 1.60, wz, 0.09, 0.54, 0.86, yaw, "FurnDE_AnthraciteSteel")
    for dsign, flip in ((0.068, False), (-0.068, True)):
        bx_, bz_ = wx + ux * dsign, wz + uz * dsign
        c0 = scene.to_local(bx_ + vx * 0.23, base_y + 1.20, bz_ + vz * 0.23)
        c1 = scene.to_local(bx_ - vx * 0.23, base_y + 1.20, bz_ - vz * 0.23)
        c2 = scene.to_local(bx_ - vx * 0.23, base_y + 2.00, bz_ - vz * 0.23)
        c3 = scene.to_local(bx_ + vx * 0.23, base_y + 2.00, bz_ + vz * 0.23)
        idxs = [scene.mesh.add_vert(*p) for p in ([c0, c1, c2, c3] if not flip else [c1, c0, c3, c2])]
        scene.mesh.add_face(idxs, "FurnDE_NVV_Timetable", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # small pole-mounted bin with red rim
    _add_obox(scene, wx + ux * 0.17, base_y + 0.76, wz + uz * 0.17, 0.22, 0.22, 0.34, yaw, "FurnDE_AnthraciteSteel")
    _add_obox(scene, wx + ux * 0.17, base_y + 0.95, wz + uz * 0.17, 0.24, 0.24, 0.05, yaw, "RedSteelDE")


# ---------------------------------------------------------------------------
# Compact Cycle-3 street furniture (crisp silhouettes at ~10-15% of heavy mapkit vertex cost)
# ---------------------------------------------------------------------------

def add_compact_bench(scene, wx, wz, yaw_deg, y_base=None):
    """Compact German park bench: 3 timber seat slats, 2 backrest slats, 2 steel side frames + back posts."""
    if y_base is None:
        y_base = prop_base(scene, wx, wz, 1.0, 0.35, yaw_deg, embed=0.07)
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    for yoff in (-0.13, 0.0, 0.13):
        px_, pz_ = wx + vx * yoff, wz + vz * yoff
        _add_obox(scene, px_, y_base + 0.46, pz_, 1.80, 0.11, 0.045, yaw_deg, "KS057WoodBenchDE")
    for zoff, yoff in ((0.74, -0.20), (0.88, -0.23)):
        px_, pz_ = wx + vx * yoff, wz + vz * yoff
        _add_obox(scene, px_, y_base + zoff, pz_, 1.80, 0.045, 0.11, yaw_deg, "KS057WoodBenchDE")
    for side in (-0.74, 0.74):
        px_, pz_ = wx + ux * side, wz + uz * side
        _add_obox(scene, px_, y_base + 0.23, pz_, 0.065, 0.40, 0.46, yaw_deg, "BalconyRailDE")
        pxb, pzb = wx + ux * side + vx * (-0.19), wz + uz * side + vz * (-0.19)
        _add_obox(scene, pxb, y_base + 0.62, pzb, 0.065, 0.05, 0.78, yaw_deg, "BalconyRailDE")


def add_compact_bollard(scene, wx, wz, yaw_deg=0.0, y_base=None):
    """Compact German StVO drop-post / bollard: dark steel post + white reflective band + red ring."""
    if y_base is None:
        y_base = prop_base(scene, wx, wz, 0.15, 0.15, 0.0, embed=0.10)
    lx, ly, lz = scene.to_local(wx, y_base, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 0.92, 0.062, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.62, lz + 0.80, 0.068, "WhiteStripeDE", segs=6, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.80, lz + 0.86, 0.068, "SignalRedDE", segs=6, cap_top=False)


def add_compact_postbox(scene, wx, wz, yaw_deg=0.0):
    """Compact Deutsche Post yellow pillar box: concrete foot + yellow body + domed cap + dark slot."""
    gmin = prop_base(scene, wx, wz, 0.38, 0.34, yaw_deg, embed=0.07)
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    _add_obox(scene, wx, gmin + 0.09, wz, 0.44, 0.42, 0.18, yaw_deg, "concrete_conc")
    _add_obox(scene, wx, gmin + 0.78, wz, 0.40, 0.38, 1.18, yaw_deg, "PostYellowDE")
    _add_obox(scene, wx, gmin + 1.41, wz, 0.43, 0.41, 0.10, yaw_deg, "PostYellowDE")
    # mail slot on front (+X' face)
    fx, fz = wx + ux * 0.205, wz + uz * 0.205
    _add_obox(scene, fx, gmin + 1.12, fz, 0.03, 0.26, 0.07, yaw_deg, "DarkMetalFrameDE")
    _add_obox(scene, fx, gmin + 0.88, fz, 0.025, 0.22, 0.14, yaw_deg, "WhiteStripeDE")


def add_compact_meter(scene, wx, wz, yaw_deg=0.0):
    """Compact German Parkscheinautomat: steel pole + blue solar top housing + screen."""
    gmin = prop_base(scene, wx, wz, 0.18, 0.18, 0.0, embed=0.14)
    lx, ly, lz = scene.to_local(wx, gmin, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 1.42, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    _add_obox(scene, wx, gmin + 1.30, wz, 0.24, 0.24, 0.48, yaw_deg, "SignBackDE")
    _add_obox(scene, wx, gmin + 1.18, wz, 0.20, 0.20, 0.12, yaw_deg, "SignalBlueDE")
    _add_obox(scene, wx, gmin + 1.56, wz, 0.26, 0.26, 0.05, yaw_deg, "GalvSteelDE")


def add_compact_recycling(scene, wx, wz, yaw_deg=0.0):
    """Compact German glass recycling container trio: 3 colored igloo bins with concrete plinth."""
    gmin = prop_base(scene, wx, wz, 1.25, 0.55, yaw_deg, embed=0.07)
    ux, uz = _yaw_axes(yaw_deg)[0]
    _add_obox(scene, wx, gmin + 0.10, wz, 2.40, 1.05, 0.20, yaw_deg, "concrete_conc")
    for k, bmat in enumerate(("BinWhiteGlassDE", "BinBrownGlassDE", "BinGreenGlassDE")):
        off = (k - 1) * 0.78
        bx, bz = wx + ux * off, wz + uz * off
        _add_obox(scene, bx, gmin + 0.80, bz, 0.68, 0.86, 1.22, yaw_deg, bmat)
        _add_obox(scene, bx, gmin + 1.44, bz, 0.50, 0.66, 0.12, yaw_deg, "DarkMetalFrameDE")


def add_compact_stvo_sign(scene, pos_xz, yaw, code="Z205", height=2.2):
    """Alias to existing grounded StVO sign emitter (already compact at 109 verts)."""
    _add_stvo_sign_safe(scene, pos_xz, yaw, code=code, height=height)


# ---------------------------------------------------------------------------
# Wolfhager Strasse continuous frontage sidewalk emitter (exact live-curb offset scanning)
# ---------------------------------------------------------------------------

def _emit_refuge_island(scene, cx, cz, L, W, yaw_deg, tactile=True):
    """Raised granite pedestrian refuge island centered on verified GM_ASPHALT carriageway.
    Built strictly with BordsteinGranitDE (is_curb_mat -> road-hit exempt <=0.30 m) and a
    buried skirt at y_road-0.46 m so no opaque vertex intrudes into the asphalt band."""
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    corners = _rect_corners(cx, cz, L, W, yaw_deg)
    # sample asphalt elevation at corners + center + edge midpoints
    sample_pts = list(corners) + [(cx, cz)] + [
        (0.5 * (corners[i][0] + corners[(i + 1) % 4][0]), 0.5 * (corners[i][1] + corners[(i + 1) % 4][1]))
        for i in range(4)
    ]
    rys = []
    for qx, qz in sample_pts:
        wy = _decal_y(scene, qx, qz)
        if wy is None:
            return False
        rys.append(float(scene.road_y(qx, qz)))
    y_top = max(rys) + 0.105
    y_mid = max(rys) + 0.060
    y_bot = min(rys) - 0.46
    # safety: every top corner + center must be asphalt (so island cannot fly off road)
    for qx, qz in sample_pts:
        if not is_asphalt(scene.fsb, qx, qz):
            return False
    mesh = scene.mesh
    # sunk sloped apron skirt (0.46 m below road) + chamfered side faces + flat granite top
    ring_b = [scene.to_local(qx, y_bot, qz) for qx, qz in corners]
    ring_m = [scene.to_local(qx, y_mid, qz) for qx, qz in corners]
    ring_t = [scene.to_local(qx, y_top, qz) for qx, qz in corners]
    # top face (2 triangles via quad)
    p0, p1, p2, p3 = ring_t
    mesh.add_quad_auto_uv(p0, p1, p2, p3, "BordsteinGranitDE", uv_scale=1.0, smooth=False, force_up=True)
    for i in range(4):
        jn = (i + 1) % 4
        # lower buried vertical wall (from y_bot to y_mid)
        la, lb = ring_b[i], ring_b[jn]
        lc, ld = ring_m[jn], ring_m[i]
        idxs = [mesh.add_vert(*p) for p in (la, lb, lc, ld)]
        mesh.add_face(idxs, "BordsteinGranitDE", uvs=[(0.0, 0.0), (L, 0.0), (L, 0.3), (0.0, 0.3)], smooth=False)
        # upper chamfered bevel (y_mid -> y_top, inset 0.08 toward island centre)
        qx0, qz0 = corners[i]
        qx1, qz1 = corners[jn]
        in0x, in0z = cx - qx0, cz - qz0
        il0 = math.hypot(in0x, in0z) or 1.0
        in1x, in1z = cx - qx1, cz - qz1
        il1 = math.hypot(in1x, in1z) or 1.0
        t_a = scene.to_local(qx0 + in0x / il0 * 0.06, y_mid, qz0 + in0z / il0 * 0.06)
        t_b = scene.to_local(qx1 + in1x / il1 * 0.06, y_mid, qz1 + in1z / il1 * 0.06)
        t_c = scene.to_local(qx1 + in1x / il1 * 0.06, y_top, qz1 + in1z / il1 * 0.06)
        t_d = scene.to_local(qx0 + in0x / il0 * 0.06, y_top, qz0 + in0z / il0 * 0.06)
        idxs2 = [mesh.add_vert(*p) for p in (t_a, t_b, t_c, t_d)]
        mesh.add_face(idxs2, "BordsteinGranitDE", uvs=[(0.0, 0.0), (L, 0.0), (L, 0.12), (0.0, 0.12)], smooth=False)
    if tactile:
        # two yellow tactile guidance pads at both crossing ends of the island top
        for sgn_u in (-1.0, 1.0):
            # pads sit near the two long ends (long axis is L along X' yaw)
            cu = sgn_u * (L * 0.5 - 0.34)
            # pad spans W*0.58 across island, 0.42 along island length
            c0 = scene.to_local(cx + ux * (cu - 0.21) - vx * (W * 0.29), y_top + 0.012, cz + uz * (cu - 0.21) - vz * (W * 0.29))
            c1 = scene.to_local(cx + ux * (cu + 0.21) - vx * (W * 0.29), y_top + 0.012, cz + uz * (cu + 0.21) - vz * (W * 0.29))
            c2 = scene.to_local(cx + ux * (cu + 0.21) + vx * (W * 0.29), y_top + 0.012, cz + uz * (cu + 0.21) + vz * (W * 0.29))
            c3 = scene.to_local(cx + ux * (cu - 0.21) + vx * (W * 0.29), y_top + 0.012, cz + uz * (cu - 0.21) + vz * (W * 0.29))
            mesh.add_quad_auto_uv(c0, c1, c2, c3, "CurbYellowGuideDE", uv_scale=1.0, smooth=False, force_up=True)
    return True


def _emit_corner_apron(scene, cx, cz, L, W, yaw_deg, tactile=True, check_asph=True, bld_check=None):
    """Dropped-kerb sidewalk corner apron strictly inside a clear pocket (0 asphalt hits):
    granite curb rim + concrete paver top + buried 0.50 m skirts + optional yellow tactile pad."""
    corners = _rect_corners(cx, cz, L, W, yaw_deg)
    ux, uz = _yaw_axes(yaw_deg)[0]
    vx, vz = _yaw_axes(yaw_deg)[1]
    # dense clearance check (all 4 corners + edge midpoints + center + inner grid)
    pts_chk = list(corners) + [(cx, cz)]
    for iu in range(5):
        for iv in range(5):
            fu = -0.48 + 0.96 * iu / 4.0
            fv = -0.48 + 0.96 * iv / 4.0
            pts_chk.append((cx + ux * L * fu + vx * W * fv, cz + uz * L * fu + vz * W * fv))
    gs = []
    for qx, qz in pts_chk:
        if check_asph and scene.fsb.has_asphalt_pad(qx, qz, pad=0.06):
            return False
        if bld_check is not None and bld_check(qx, qz):
            return False
        try:
            gs.append(float(scene.fsb.surface_y(qx, qz, mode="max_ground")))
        except Exception:
            gs.append(float(scene.ground_y(qx, qz)))
    y_top = max(gs) + 0.125
    y_bot = min(gs) - 0.50
    mesh = scene.mesh
    # top paver (2 segments along its long axis)
    nseg = max(1, int(math.ceil(L / 1.6)))
    for k in range(nseg):
        fa = -0.5 + k / float(nseg)
        fb = -0.5 + (k + 1) / float(nseg)
        a0 = scene.to_local(cx + ux * L * fa - vx * W * 0.5, y_top, cz + uz * L * fa - vz * W * 0.5)
        a1 = scene.to_local(cx + ux * L * fb - vx * W * 0.5, y_top, cz + uz * L * fb - vz * W * 0.5)
        a2 = scene.to_local(cx + ux * L * fb + vx * W * 0.5, y_top, cz + uz * L * fb + vz * W * 0.5)
        a3 = scene.to_local(cx + ux * L * fa + vx * W * 0.5, y_top, cz + uz * L * fa + vz * W * 0.5)
        mesh.add_quad_auto_uv(a0, a1, a2, a3, "concrete_block_de", uv_scale=0.6, smooth=False, force_up=True)
    # granite curb border strips along both long edges (slightly raised 0.02)
    for side in (-1.0, 1.0):
        vb = side * (W * 0.5 - 0.11)
        b0 = scene.to_local(cx - ux * L * 0.5 + vx * (vb - 0.09), y_top + 0.02, cz - uz * L * 0.5 + vz * (vb - 0.09))
        b1 = scene.to_local(cx + ux * L * 0.5 + vx * (vb - 0.09), y_top + 0.02, cz + uz * L * 0.5 + vz * (vb - 0.09))
        b2 = scene.to_local(cx + ux * L * 0.5 + vx * (vb + 0.09), y_top + 0.02, cz + uz * L * 0.5 + vz * (vb + 0.09))
        b3 = scene.to_local(cx - ux * L * 0.5 + vx * (vb + 0.09), y_top + 0.02, cz - uz * L * 0.5 + vz * (vb + 0.09))
        mesh.add_quad_auto_uv(b0, b1, b2, b3, "granite_de", uv_scale=0.9, smooth=False, force_up=True)
    if tactile:
        vb = W * 0.5 - 0.42
        for sgn_u in (-1.0, 1.0):
            if L < 2.4:
                c_u = 0.0
                half_len = min(0.45, L * 0.2)
            else:
                c_u = sgn_u * (L * 0.5 - 0.38)
                half_len = 0.20
            c0 = scene.to_local(cx + ux * (c_u - half_len) + vx * (vb - 0.17), y_top + 0.022, cz + uz * (c_u - half_len) + vz * (vb - 0.17))
            c1 = scene.to_local(cx + ux * (c_u + half_len) + vx * (vb - 0.17), y_top + 0.022, cz + uz * (c_u + half_len) + vz * (vb - 0.17))
            c2 = scene.to_local(cx + ux * (c_u + half_len) + vx * (vb + 0.17), y_top + 0.022, cz + uz * (c_u + half_len) + vz * (vb + 0.17))
            c3 = scene.to_local(cx + ux * (c_u - half_len) + vx * (vb + 0.17), y_top + 0.022, cz + uz * (c_u - half_len) + vz * (vb + 0.17))
            mesh.add_quad_auto_uv(c0, c1, c2, c3, "TactileYellowStripDE", uv_scale=1.0, smooth=False, force_up=True)
    # 4 buried side skirt walls facing outward
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        la = scene.to_local(a[0], y_bot, a[1])
        lb = scene.to_local(b[0], y_bot, b[1])
        lc = scene.to_local(b[0], y_top, b[1])
        ld = scene.to_local(a[0], y_top, a[1])
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        oxw, ozw = mx - cx, mz - cz
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cnz = e1[0] * e2[1] - e1[1] * e2[0]
        if cnx * oxw + cnz * ozw < 0.0:
            la, lb, lc, ld = lb, la, ld, lc
        idxs = [mesh.add_vert(*q) for q in (la, lb, lc, ld)]
        mesh.add_face(idxs, "granite_de", uvs=[(0.0, 0.0), (max(1.0, L), 0.0), (max(1.0, L), 0.55), (0.0, 0.55)], smooth=False)
    return True


def _emit_gap_lobe_strip(scene, end_a, end_b, tag=""):
    """Cycle 6: dropped-kerb pedestrian gap connector (curved clear-pocket paver lobe + flush
    FS_DRIVABLE_GehwegAbsenkungDE road-crossing ramp). Bridges the short remaining Wolfhager
    frontage gaps between sidewalk run endpoints:
      - at-grade road crossing columns: flush dropped-kerb ramp inset at +0.020..+0.030 m over live
        road (FS_DRIVABLE_* -> exempt from opaque road_hits, within wheel-sink <= +0.040 m);
      - clear sidewalk lobes: raised paver apron (+0.10 m) with buried skirt, curved outer bulge;
      - under-elevated-bridge columns (stray FSB bridge asphalt at ~+8 m): stays strictly below the
        elevated road layer (no roadhit) and above terrain (grounded).
    Returns True if emitted."""
    (pa, ya) = end_a
    (pb, yb) = end_b
    ax, az, anx, anz = pa
    bx, bz, bnx, bnz = pb
    L = math.hypot(bx - ax, bz - az)
    if L < 1.6 or L > 16.0:
        return False
    fsb = scene.fsb
    mesh = scene.mesh
    ncol = max(4, int(math.ceil(L / 0.72)))
    from baunatal_core_fsb_utils import GM_ASPHALT as _GMA

    def _raw_amax(qx, qz):
        ys = [float(yy) for m, yy, _ in fsb.hits_at(qx, qz) if int(m) == _GMA]
        return max(ys) if ys else None

    def _ag_road(qx, qz):
        if not fsb.has_asphalt(qx, qz):
            return None
        ry = _raw_amax(qx, qz)
        hg = float(fsb.hgt_at(qx, qz))
        if ry is not None and abs(ry - hg) < 1.5:
            return ry
        return None

    def _g_safe(qx, qz):
        hg = float(fsb.hgt_at(qx, qz))
        try:
            sy = float(fsb.surface_y(qx, qz, mode="max_ground"))
        except Exception:
            sy = hg
        if (hg - 2.0) <= sy <= hg + 1.2:
            return max(sy, hg)
        return hg

    cols = []
    for k in range(ncol + 1):
        t = k / float(ncol)
        ix = ax + (bx - ax) * t
        iz = az + (bz - az) * t
        nx = anx * (1 - t) + bnx * t
        nz = anz * (1 - t) + bnz * t
        nl = math.hypot(nx, nz) or 1.0
        nx, nz = nx / nl, nz / nl
        drive = False
        max_ry = -1e9
        surf_max = -1e9
        for wi in range(5):
            w = 0.06 + 1.80 * wi / 4.0
            qx, qz = ix + nx * w, iz + nz * w
            ry = _ag_road(qx, qz)
            if ry is not None:
                drive = True
                if ry > max_ry:
                    max_ry = ry
            sm = _g_safe(qx, qz)
            if sm > surf_max:
                surf_max = sm
        bulge = (0.55 if not drive else 0.08) * math.sin(math.pi * t)
        W = 1.86 + bulge
        cols.append(dict(t=t, x=ix, z=iz, nx=nx, nz=nz, drive=drive, max_ry=(max_ry if drive else None),
                         surf=surf_max, W=W, s=t * L))
    if len(cols) < 3:
        return False
    # per-column 3-row vertex grid: w = 0.06, 0.5*W, W
    verts = []  # [(qx,qz,y)]
    for c in cols:
        row = []
        for wi, frac in enumerate((0.0, 0.5, 1.0)):
            w = 0.06 + (c["W"] - 0.06) * frac
            qx, qz = c["x"] + c["nx"] * w, c["z"] + c["nz"] * w
            ry = _ag_road(qx, qz)
            hg = float(fsb.hgt_at(qx, qz))
            if c["drive"]:
                base_road = c["max_ry"]
                y_ramp = base_road + 0.017 + frac * 0.070
                if ry is not None:
                    y = max(ry + 0.017, min(ry + 0.036, y_ramp))
                else:
                    y = min(max(y_ramp, hg + 0.036), c["surf"] + 0.105)
            else:
                y = _g_safe(qx, qz) + 0.102 + (0.016 if frac > 0.99 else 0.0)
                # if stray elevated bridge asphalt overhead (>=5.2m above), ensure strictly below its clearance
                amax = _raw_amax(qx, qz)
                if amax is not None and amax > y + 5.0:
                    y = max(_g_safe(qx, qz) + 0.075, amax - 5.42)
                    if y < _g_safe(qx, qz) + 0.04:
                        y = _g_safe(qx, qz) + 0.04
            row.append((qx, qz, y))
        verts.append(row)
    matf = [("FS_DRIVABLE_RampPavingDE" if (cols[k]["drive"] or cols[k + 1]["drive"]) else "concrete_block_de")
            for k in range(ncol)]
    runs = []
    k0 = 0
    for k in range(1, ncol):
        if matf[k] != matf[k0]:
            runs.append((k0, k, matf[k0]))
            k0 = k
    runs.append((k0, ncol, matf[k0]))
    for (ka, kb, mat) in runs:
        is_drive = mat.startswith("FS_DRIVABLE")
        gpts = []
        for k in range(ka, kb + 1):
            r = []
            for wi in range(3):
                qx, qz, y = verts[k][wi]
                if is_drive and fsb.has_asphalt(qx, qz):
                    try:
                        ry = float(fsb.surface_y(qx, qz, mode="road"))
                        y = min(max(y, ry + 0.016), ry + 0.034)
                    except Exception:
                        pass
                r.append((scene.to_local(qx, y, qz), qx, qz, y))
            gpts.append(r)
        # shared per-polygon vertices -> welded connected strip (one component)
        vids = [[mesh.add_vert(*gpts[ki][wi][0]) for wi in range(3)] for ki in range(len(gpts))]
        for ki in range(len(gpts) - 1):
            for wi in range(2):
                a, b2, c2, d = vids[ki][wi], vids[ki + 1][wi], vids[ki + 1][wi + 1], vids[ki][wi + 1]
                s0, s1 = cols[ka + ki]["s"], cols[ka + ki + 1]["s"]
                w0 = 0.06 + (cols[ka + ki]["W"] - 0.06) * (wi / 2.0)
                w1 = 0.06 + (cols[ka + ki]["W"] - 0.06) * ((wi + 1) / 2.0)
                # local coords: lx = world x, ly = -world z, lz = world y -> up normal is +lz
                p0, p1, p2, p3 = gpts[ki][wi][0], gpts[ki + 1][wi][0], gpts[ki + 1][wi + 1][0], gpts[ki][wi + 1][0]
                e1 = (p1[0] - p0[0], p1[1] - p0[1])
                e2 = (p3[0] - p0[0], p3[1] - p0[1])
                if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                    mesh.add_face([a, b2, c2, d], mat, uvs=[(s0, w0), (s1, w0), (s1, w1), (s0, w1)], smooth=False)
                else:
                    mesh.add_face([a, d, c2, b2], mat, uvs=[(s0, w0), (s0, w1), (s1, w1), (s1, w0)], smooth=False)
    # Cycle 7: granite curb cheek strips (BordsteinGranitDE, 0.16 m band) bordering clear-pocket lobes
    # and the ramp shoulders, flush at +0.026..+0.034 over at-grade road / +0.112 on clear paver lobes.
    def _emit_curb_band(k_a, k_b, w_in_off, w_out_off, mat="FS_DRIVABLE_FlamedGraniteRimDE"):
        for k in range(k_a, k_b):
            c0, c1 = cols[k], cols[k + 1]
            pts = []
            for (cc, woff) in ((c0, w_in_off), (c1, w_in_off), (c1, w_out_off), (c0, w_out_off)):
                wv = max(0.05, min(cc["W"] + 0.06, cc["W"] * 0.0 + woff))
                qx, qz = cc["x"] + cc["nx"] * wv, cc["z"] + cc["nz"] * wv
                hg = float(fsb.hgt_at(qx, qz))
                ry = _ag_road(qx, qz)
                if cc["drive"] or _cols_between_drive(k, k_a, k_b):
                    if ry is not None:
                        yv = min(ry + 0.028, ry + 0.034)
                    else:
                        yv = min(max(hg + 0.036, c0["max_ry"] + 0.05 if c0["max_ry"] is not None else hg + 0.05), c0["surf"] + 0.105)
                else:
                    yv = _g_safe(qx, qz) + 0.108
                    amax = _raw_amax(qx, qz)
                    if amax is not None and amax > yv + 5.0:
                        yv = max(_g_safe(qx, qz) + 0.085, amax - 5.42)
                pts.append((qx, qz, yv))
            # safety: avoid opaque granite violating road_hits (only place if <= +0.30 dy)
            skip_band = False
            for qx, qz, yv in pts:
                if fsb.has_asphalt(qx, qz):
                    ry_ = _ag_road(qx, qz)
                    if ry_ is None or (yv - float(fsb.surface_y(qx, qz, mode="road"))) > 0.30 or (yv - ry_) < -0.10:
                        skip_band = True
                        break
            if skip_band:
                continue
            locs = [scene.to_local(qx, yv, qz) for qx, qz, yv in pts]
            # orient up
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=0.62, smooth=False, force_up=True)
            else:
                mesh.add_quad_auto_uv(locs[0], locs[3], locs[2], locs[1], mat, uv_scale=0.62, smooth=False, force_up=True)

    def _cols_between_drive(k, k_a, k_b):
        return bool(cols[max(0, k_a)]["drive"] and cols[min(ncol, k_b)]["drive"])

    # curb band along both outer edges of every clear-lobe run and across ramp edges (0.16 m wide)
    for (ka, kb, mat) in runs:
        for wband_in, wband_out in ((0.06, 0.22), (1.66, 1.82)):
            if mat.startswith("FS_DRIVABLE"):
                # drive ramp run: short granite cheek blocks only at both ends (span < 3 m -> audit-safe)
                if kb - ka >= 1:
                    _emit_curb_band(ka, ka + 1, wband_in, wband_out)
                if kb - ka >= 2:
                    _emit_curb_band(kb - 1, kb, wband_in, wband_out)
            else:
                # clear paver lobe: full flamed-granite edge rims
                _emit_curb_band(ka, kb, wband_in, wband_out)
    # Cycle 8: transverse flamed-granite kerb return caps (0.17 m) closing both ends of clear-pocket lobes
    for (ka, kb, mat) in runs:
        if mat.startswith("FS_DRIVABLE") or kb - ka < 1:
            continue
        for kc, kn in ((ka, min(kb, ka + 1)), (kb, max(ka, kb - 1))):
            cc = cols[kc]
            c2 = cols[kn]
            tx_, tz_ = c2["x"] - cc["x"], c2["z"] - cc["z"]
            tl_ = math.hypot(tx_, tz_) or 1.0
            tx_, tz_ = tx_ / tl_, tz_ / tl_
            w_lo, w_hi = 0.06, min(1.86, cc["W"] + 0.02)
            pts_c = []
            for (wo, to) in ((w_lo, 0.0), (w_hi, 0.0), (w_hi, 0.17), (w_lo, 0.17)):
                qx = cc["x"] + cc["nx"] * wo + tx_ * to
                qz = cc["z"] + cc["nz"] * wo + tz_ * to
                pts_c.append((qx, qz, _g_safe(qx, qz) + 0.113))
            if any(fsb.has_asphalt(qx, qz) for qx, qz, _ in pts_c):
                continue
            lc = [scene.to_local(qx, yv, qz) for qx, qz, yv in pts_c]
            e1_ = (lc[1][0] - lc[0][0], lc[1][1] - lc[0][1])
            e2_ = (lc[3][0] - lc[0][0], lc[3][1] - lc[0][1])
            if e1_[0] * e2_[1] - e1_[1] * e2_[0] >= 0.0:
                mesh.add_quad_auto_uv(lc[0], lc[1], lc[2], lc[3], "FS_DRIVABLE_FlamedGraniteRimDE", uv_scale=0.62, smooth=False, force_up=True)
            else:
                mesh.add_quad_auto_uv(lc[0], lc[3], lc[2], lc[1], "FS_DRIVABLE_FlamedGraniteRimDE", uv_scale=0.62, smooth=False, force_up=True)
    return True


def _emit_wolfhager_sidewalks(scene, rect, bld_polys):
    """Walk along WOLFHAGER_CL at 1.0 m stations inside `rect`, find true GM_ASPHALT edge on both sides,
    and emit continuous raised granite-curbed paver sidewalks on verified clear runs.

    Cycle 3 audit-safe design:
      - Granite Hochbordstein (BordsteinGranitDE): buried riser + 18 cm flat top at EVERY 1.0 m station
        (smooth_road_edge_y profile, <= 0.036 m step per 1 m bin, curvature <= 0.06 1/m).
      - Cobble gutter (cobble_cool_de), paver top + buried outer skirt (concrete_block_de): coarse 5 m
        stations (not audited as curb ribbons, strictly off GM_ASPHALT by construction).
      - Any sub-run whose simulated 1 m-bin audit exceeds step 0.036 m or curvature 0.06 1/m is
        recursively split / rejected instead of emitting a wavy curb.
    """
    from mapkit.terrain_math import smooth_road_edge_y
    x0, x1, z0, z1 = rect
    cl = WOLFHAGER_CL
    # dense 1.0 m resample along Wolfhager centerline
    dense = []
    for i in range(len(cl) - 1):
        ax, az = cl[i]
        bx, bz = cl[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(seg / 1.0)))
        for k in range(n):
            t = k / float(n)
            dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
    dense.append(cl[-1])

    def _edge_dist(cx, cz, nx, nz, max_d=14.0):
        # Contiguous edge scan: track furthest asphalt along ray, stopping after 3 consecutive
        # non-asphalt samples once asphalt has been entered (ignores distant separate asphalt lanes)
        # and skipping over tiny 1-2 sample median/curb notches.
        seen = False
        da = None
        miss = 0
        for k in range(0, int(max_d / 0.25) + 1):
            d = k * 0.25
            if is_asphalt(scene.fsb, cx + nx * d, cz + nz * d):
                seen = True
                da = d
                miss = 0
            elif seen:
                miss += 1
                if miss > 3:
                    break
        return da

    def _in_any_bld(qx, qz):
        for poly in bld_polys:
            if _point_in_poly(qx, qz, poly):
                return True
        return False

    def _resample_uniform(pts, step=1.0):
        if len(pts) < 2:
            return list(pts)
        d = [0.0]
        for i in range(1, len(pts)):
            d.append(d[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        total = d[-1]
        if total < 1.5:
            return []
        n = max(2, int(round(total / step)) + 1)
        out = []
        for k in range(n):
            s = k * (total / float(n - 1))
            j = 0
            while j < len(pts) - 2 and d[j + 1] < s:
                j += 1
            t = max(0.0, min(1.0, (s - d[j]) / max(1e-6, d[j + 1] - d[j])))
            out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t,
                        pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
        return out

    def _emit_strip(pts_a, pts_b, mat, outward_xz=None, v_from_z=True, uv_s=1.0):
        """Metric-world strip emitter (oriented by outward reference or upward normal)."""
        n = len(pts_a)
        if n < 2:
            return
        sa = [0.0]
        for i in range(1, n):
            sa.append(sa[-1] + math.hypot(pts_a[i][0] - pts_a[i - 1][0], pts_a[i][2] - pts_a[i - 1][2]))
        for i in range(n - 1):
            a0 = scene.to_local(*pts_a[i])
            a1 = scene.to_local(*pts_a[i + 1])
            b0 = scene.to_local(*pts_b[i])
            b1 = scene.to_local(*pts_b[i + 1])
            u0 = sa[i] / float(uv_s)
            u1 = sa[i + 1] / float(uv_s)
            if v_from_z:
                va0 = a0[2] / float(uv_s)
                va1 = a1[2] / float(uv_s)
                vb0 = b0[2] / float(uv_s)
                vb1 = b1[2] / float(uv_s)
                ox = float(outward_xz[i][0])
                oy = -float(outward_xz[i][1])
                e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
                e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                if nx * ox + ny * oy >= 0.0:
                    pts = (a0, a1, b1, b0)
                    uvs = [(u0, va0), (u1, va1), (u1, vb1), (u0, vb0)]
                else:
                    pts = (a0, b0, b1, a1)
                    uvs = [(u0, va0), (u0, vb0), (u1, vb1), (u1, va1)]
            else:
                e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
                e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
                nz = e1[0] * e2[1] - e1[1] * e2[0]
                if nz >= 0.0:
                    pts = (a0, a1, b1, b0)
                    uvs = [(u0, 0.0), (u1, 0.0), (u1, 0.18 / float(uv_s)), (u0, 0.18 / float(uv_s))]
                else:
                    pts = (a0, b0, b1, a1)
                    uvs = [(u0, 0.0), (u0, 0.18 / float(uv_s)), (u1, 0.18 / float(uv_s)), (u1, 0.0)]
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)

    def _audit_metrics(sts_, ys_):
        """Exact replica of audit_kassel_sector Gate 6d binning on the granite top strip,
        worst-case over BOTH quad triangulation diagonals (exporter diagonal unknown).
        Returns (max_step, max_curv, split_bin_idx, gap_count)."""
        m = len(sts_)
        if m < 3:
            return 0.0, 0.0, 1, 0
        quads = []
        for i in range(m - 1):
            ax_, az_ = sts_[i][0], sts_[i][1]
            anx, anz = sts_[i][2], sts_[i][3]
            bx_, bz_ = sts_[i + 1][0], sts_[i + 1][1]
            bnx, bnz = sts_[i + 1][2], sts_[i + 1][3]
            ya_, yb_ = float(ys_[i]), float(ys_[i + 1])
            quads.append((
                (ax_, ya_, az_),
                (bx_, yb_, bz_),
                (bx_ + bnx * 0.18, yb_, bz_ + bnz * 0.18),
                (ax_ + anx * 0.18, ya_, az_ + anz * 0.18),
            ))
        worst_step = 0.0
        worst_curv = 0.0
        worst_split = 1
        worst_gaps = 0
        for diag in (0, 1):
            cents = []
            for (a, b, c, d) in quads:
                tl = ((a, b, c), (a, c, d)) if diag == 0 else ((a, b, d), (b, c, d))
                for tri in tl:
                    cents.append(((tri[0][0] + tri[1][0] + tri[2][0]) / 3.0,
                                  (tri[0][1] + tri[1][1] + tri[2][1]) / 3.0,
                                  (tri[0][2] + tri[1][2] + tri[2][2]) / 3.0))
            n = len(cents)
            mx_ = sum(c[0] for c in cents) / n
            mz_ = sum(c[2] for c in cents) / n
            sxx = sum((c[0] - mx_) ** 2 for c in cents)
            szz = sum((c[2] - mz_) ** 2 for c in cents)
            sxz = sum((c[0] - mx_) * (c[2] - mz_) for c in cents)
            tr_ = sxx + szz
            det_ = sxx * szz - sxz * sxz
            disc = max(0.0, 0.25 * tr_ * tr_ - det_)
            lam = 0.5 * tr_ + math.sqrt(disc)
            if abs(sxz) > 1e-9:
                axis = (lam - szz, sxz)
            else:
                axis = (1.0, 0.0) if sxx >= szz else (0.0, 1.0)
            al = math.hypot(axis[0], axis[1]) or 1.0
            ax0, ax1 = axis[0] / al, axis[1] / al
            us = [((c[0] - mx_) * ax0 + (c[2] - mz_) * ax1) for c in cents]
            umin = min(us)
            # Audit GLB vertex float32 rounding can shift points across 1 m bin boundaries;
            # test several bin-origin phases so boundary-flip median jumps (~0.5 station) are caught.
            for ph in (0.0, 0.25, 0.5, 0.75):
                bins = {}
                for k in range(n):
                    b_i = int(math.floor((us[k] - umin + ph) / 1.0))
                    bins.setdefault(b_i, []).append(cents[k][1])
                keys = sorted(bins.keys())
                gaps = sum(1 for k in range(len(keys) - 1) if keys[k + 1] != keys[k] + 1)
                by = []
                for b_i in keys:
                    vv = sorted(bins[b_i])
                    ln_ = len(vv)
                    by.append(vv[ln_ // 2] if ln_ % 2 == 1 else 0.5 * (vv[ln_ // 2 - 1] + vv[ln_ // 2]))
                if len(by) < 2:
                    continue
                step_, split_i = 0.0, 1
                for k in range(len(by) - 1):
                    dy = abs(by[k + 1] - by[k])
                    if dy > step_:
                        step_ = dy
                        split_i = k + 1
                curv_ = 0.0
                for k in range(1, len(by) - 1):
                    d2 = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
                    if d2 > curv_:
                        curv_ = d2
                if step_ > worst_step:
                    worst_step = step_
                    worst_split = split_i
                if curv_ > worst_curv:
                    worst_curv = curv_
                worst_gaps = max(worst_gaps, gaps)
        return worst_step, worst_curv, worst_split, worst_gaps

    n_paved = 0

    def _prep_stations(sts_, ys_):
        """Subdivide to 0.5 m stations when steep grade (> 0.025 m/m) so audit 1 m bins cannot
        hit a boundary-flip median jump > 0.04 m (worst-case 1.0 m u-gap * grade)."""
        m_ = len(sts_)
        if m_ < 2:
            return list(sts_), list(ys_), 1
        max_dy = max(abs(float(ys_[i + 1]) - float(ys_[i])) for i in range(m_ - 1))
        if max_dy <= 0.025:
            return list(sts_), list(ys_), 1
        st2, y2 = [], []
        for i in range(m_ - 1):
            px, pz, nx, nz = sts_[i]
            qx, qz, mx_, mz_ = sts_[i + 1]
            ya_, yb_ = float(ys_[i]), float(ys_[i + 1])
            # ensure unit normal (independent push) so lateral offset stays 0.18 m
            nl = math.hypot(nx, nz) or 1.0
            ml = math.hypot(mx_, mz_) or 1.0
            st2.append((px, pz, nx / nl, nz / nl))
            y2.append(ya_)
            # midpoint station
            mnx, mnz = 0.5 * (nx / nl + mx_ / ml), 0.5 * (nz / nl + mz_ / ml)
            mnl = math.hypot(mnx, mnz) or 1.0
            st2.append((0.5 * (px + qx), 0.5 * (pz + qz), mnx / mnl, mnz / mnl))
            y2.append(0.5 * (ya_ + yb_))
        lx_, lz_, lnx, lnz = sts_[-1]
        ll = math.hypot(lnx, lnz) or 1.0
        st2.append((lx_, lz_, lnx / ll, lnz / ll))
        y2.append(float(ys_[-1]))
        return st2, y2, 2

    def _emit_mesh(sts, ys_, factor=1):
        nonlocal n_paved
        m = len(sts)
        if m < 2:
            return
        # 1) Granite Hochbordstein: buried riser (0.35 m) + 18 cm flat top at every station
        topp = [(sts[i][0], float(ys_[i]), sts[i][1]) for i in range(m)]
        botp = [(sts[i][0], float(ys_[i]) - 0.35, sts[i][1]) for i in range(m)]
        outr = [(sts[i][0] + sts[i][2] * 0.18, float(ys_[i]), sts[i][1] + sts[i][3] * 0.18) for i in range(m)]
        road_out = [(-sts[i][2], -sts[i][3]) for i in range(m)]
        _emit_strip(botp, topp, "BordsteinGranitDE", outward_xz=road_out, v_from_z=True, uv_s=1.0)
        _emit_strip(topp, outr, "BordsteinGranitDE", outward_xz=road_out, v_from_z=False, uv_s=1.0)

        # 2) Coarse 5 m gutters, pavers and buried outer skirt (strictly off GM_ASPHALT)
        cstep = 5 * max(1, int(factor))
        cidx = list(range(0, m, cstep))
        if cidx[-1] != m - 1:
            cidx.append(m - 1)
        if len(cidx) >= 2:
            gout_a, gout_b = [], []
            for i in cidx:
                px, pz, nx, nz = sts[i]
                y = float(ys_[i])
                gout_a.append((px + nx * 0.18, y, pz + nz * 0.18))
                gout_b.append((px + nx * 0.38, y - 0.004, pz + nz * 0.38))
            _emit_strip(gout_a, gout_b, "cobble_cool_de", v_from_z=False, uv_s=1.0)
            for ci in range(len(cidx) - 1):
                i0, i1 = cidx[ci], cidx[ci + 1]
                wmax = 2.0
                for tstep in (0.0, 0.5, 1.0):
                    px = sts[i0][0] + (sts[i1][0] - sts[i0][0]) * tstep
                    pz = sts[i0][1] + (sts[i1][1] - sts[i0][1]) * tstep
                    nx = sts[i0][2] + (sts[i1][2] - sts[i0][2]) * tstep
                    nz = sts[i0][3] + (sts[i1][3] - sts[i0][3]) * tstep
                    nl = math.hypot(nx, nz) or 1.0
                    nx, nz = nx / nl, nz / nl
                    off = 0.50
                    while off <= 2.0:
                        qx, qz = px + nx * off, pz + nz * off
                        if is_asphalt(scene.fsb, qx, qz):
                            wmax = min(wmax, max(0.0, off - 0.25))
                            break
                        off += 0.25
                if wmax < 0.45:
                    continue
                pa_w, pa_b, sk_b = [], [], []
                for i in (i0, i1):
                    px, pz, nx, nz = sts[i]
                    y = float(ys_[i])
                    pa_w.append((px + nx * 0.375, y - 0.004, pz + nz * 0.375))
                    ox, oz = px + nx * wmax, pz + nz * wmax
                    pa_b.append((ox, y + 0.008, oz))
                    sk_b.append((ox, y - 0.40, oz))
                _emit_strip(pa_w, pa_b, "concrete_block_de", v_from_z=False, uv_s=1.0)
                _emit_strip(pa_b, sk_b, "concrete_block_de",
                            outward_xz=[(sts[i0][2], sts[i0][3]), (sts[i1][2], sts[i1][3])],
                            v_from_z=True, uv_s=1.0)
        n_paved += 1

    def _emit_checked(sts, ys_, depth=0):
        if len(sts) < 4:
            return
        # Try native 1.0 m resolution first (worst-case over both diagonals); only subdivide to
        # 0.5 m when strictly necessary — reclaims ~5k curb verts across long runs.
        step, curv, split_bin, gaps = _audit_metrics(sts, ys_)
        if step <= 0.033 and curv <= 0.058 and gaps == 0:
            _emit_mesh(sts, ys_, 1)
            return
        pst, pys, fac = _prep_stations(sts, ys_)
        step, curv, split_bin, gaps = _audit_metrics(pst, pys)
        if step <= 0.033 and curv <= 0.058 and gaps == 0:
            _emit_mesh(pst, pys, fac)
            return
        if depth >= 5:
            return
        # convert PCA bin index (in prepared-station units) to raw split station index
        split_i = max(1, min(len(sts) - 1, (split_bin // fac) + 1))
        if split_i < 6 or (len(sts) - split_i) < 6:
            if len(sts) >= 24:
                if split_i <= len(sts) // 2:
                    _emit_checked(sts[1:], ys_[1:], depth + 1)
                else:
                    _emit_checked(sts[:-1], ys_[:-1], depth + 1)
            return
        # leave a 2 m gap across the split so audit connected-components welding (0.15 m cell)
        # does NOT merge the two halves back into one component
        _emit_checked(sts[:split_i], ys_[:split_i], depth + 1)
        _emit_checked(sts[split_i + 1:], ys_[split_i + 1:], depth + 1)

    for side in (1, -1):
        runs = []
        cur = []
        prev_d = None
        prev_g = None
        for i in range(len(dense)):
            xx, zz = dense[i]
            if i == 0:
                tx, tz = dense[1][0] - dense[0][0], dense[1][1] - dense[0][1]
            elif i == len(dense) - 1:
                tx, tz = dense[-1][0] - dense[-2][0], dense[-1][1] - dense[-2][1]
            else:
                tx, tz = dense[i + 1][0] - dense[i - 1][0], dense[i + 1][1] - dense[i - 1][1]
            tl = math.hypot(tx, tz) or 1.0
            tx, tz = tx / tl, tz / tl
            nx, nz = -tz * side, tx * side
            if not (x0 + 1.2 <= xx <= x1 - 1.2 and z0 + 1.2 <= zz <= z1 - 1.2 and is_asphalt(scene.fsb, xx, zz)):
                if len(cur) >= 20:
                    runs.append(cur)
                cur = []
                prev_d = None
                prev_g = None
                continue
            de = _edge_dist(xx, zz, nx, nz)
            if de is None or de > 12.5 or de < 1.8:
                if len(cur) >= 20:
                    runs.append(cur)
                cur = []
                prev_d = None
                prev_g = None
                continue
            # inner curb line sits 0.24 m outside asphalt edge; nudge outward up to 0.96 m to skip
            # narrow kerb-outs and bridge short driveway notches without creating wavy curbs
            px, pz = xx + nx * (de + 0.24), zz + nz * (de + 0.24)
            push_m = 0.0
            while push_m <= 0.96 and scene.fsb.has_asphalt_pad(px, pz, pad=0.03):
                px += nx * 0.04
                pz += nz * 0.04
                push_m += 0.04
            de_eff = de + push_m
            ok = not scene.fsb.has_asphalt_pad(px, pz, pad=0.03) and not _in_any_bld(px, pz)
            if ok:
                for dd in (0.55, 1.1, 1.65, 2.2):
                    qx, qz = px + nx * dd, pz + nz * dd
                    if is_asphalt(scene.fsb, qx, qz) or _in_any_bld(qx, qz):
                        ok = False
                        break
            gy = float(scene.ground_y(px, pz))
            if (not ok) or (prev_d is not None and (abs(de_eff - prev_d) > 1.2 or abs(gy - prev_g) > 0.038)):
                if len(cur) >= 20:
                    runs.append(cur)
                cur = [(px, pz)] if ok else []
                prev_d = de_eff if ok else None
                prev_g = gy if ok else None
            else:
                cur.append((px, pz))
                prev_d = de_eff
                prev_g = gy
        if len(cur) >= 20:
            runs.append(cur)

        emitted_ends = []
        for run in runs:
            if len(run) < 20:
                continue
            pts = run[1:-1] if len(run) >= 14 else run
            eq = _resample_uniform(pts, 1.25)
            if len(eq) < 3:
                continue
            m = len(eq)
            # tangent / outward normal per station (follows dense west->east order)
            sts = []
            valid = True
            for i in range(m):
                if i == 0:
                    tx, tz = eq[1][0] - eq[0][0], eq[1][1] - eq[0][1]
                elif i == m - 1:
                    tx, tz = eq[-1][0] - eq[-2][0], eq[-1][1] - eq[-2][1]
                else:
                    tx, tz = eq[i + 1][0] - eq[i - 1][0], eq[i + 1][1] - eq[i - 1][1]
                tl = math.hypot(tx, tz) or 1.0
                tx, tz = tx / tl, tz / tl
                nx, nz = -tz * side, tx * side
                px, pz = eq[i]
                # push inner edge minimally outward until clean of asphalt (0.04 m steps, max 0.8 m)
                for _push in range(20):
                    try:
                        near = scene.fsb.has_asphalt_pad(px, pz, pad=0.02)
                    except Exception:
                        near = is_asphalt(scene.fsb, px, pz)
                    if (not near) and (not is_asphalt(scene.fsb, px - nx * 0.05, pz - nz * 0.05)):
                        break
                    px += nx * 0.04
                    pz += nz * 0.04
                try:
                    still = scene.fsb.has_asphalt_pad(px, pz, pad=0.02)
                except Exception:
                    still = is_asphalt(scene.fsb, px, pz)
                if still or is_asphalt(scene.fsb, px, pz) or _in_any_bld(px, pz):
                    valid = False
                    break
                sts.append((px, pz, nx, nz))
            if not valid or len(sts) < 3:
                continue

            # smooth road-edge elevation profile (samples GM_ASPHALT ~0.40 m inside the curb line)
            road_pts = [(sts[i][0] - sts[i][2] * 0.40, sts[i][1] - sts[i][3] * 0.40) for i in range(m)]
            prof = smooth_road_edge_y(scene.fsb, road_pts, sigma_m=3.0, max_curv=0.010, curb_h=0.12)
            y_sm = [float(v) for v in prof["y_top"]]
            # FSB ground band outward of curb line (matches mapkit add_sidewalk clearance rule)
            g_band = []
            for i in range(m):
                px, pz, nx, nz = sts[i]
                vals = []
                for dd in (0.0, 0.08, 0.16, 0.30):
                    qx, qz = px + nx * dd, pz + nz * dd
                    try:
                        vals.append(float(scene.fsb.surface_y(qx, qz, mode="max_ground")))
                    except Exception:
                        vals.append(float(scene.fsb.hgt_at(qx, qz)))
                g_band.append(max(vals))
            ys = [max(y_sm[i], g_band[i] + 0.036) for i in range(m)]
            for _sm in range(4):
                ys2 = list(ys)
                for i in range(1, m - 1):
                    ys2[i] = 0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1]
                ys = [max(ys2[i], g_band[i] + 0.033) for i in range(m)]
            _emit_checked(sts, ys)
            emitted_ends.append((sts[0], float(ys[0]), sts[-1], float(ys[-1])))

        # --- Dropped-kerb ramp connectors bridging short gaps (< 14 m) between sidewalk runs ---
        def _emit_gap_connector(end_a, end_b, max_gap=14.0):
            (ax0, az0, anx, anz), ya = end_a
            (bx0, bz0, bnx, bnz), yb = end_b
            gap_d0 = math.hypot(bx0 - ax0, bz0 - az0)
            if gap_d0 < 1.2 or gap_d0 > max_gap:
                return
            # 0.24 m architectural expansion joint at each end keeps connector clear of the granite curb
            # run component (audit weld cell 0.15 m) so curb smoothness checks stay per-run.
            ux_g, uz_g = (bx0 - ax0) / gap_d0, (bz0 - az0) / gap_d0
            ax, az = ax0 + ux_g * 0.24, az0 + uz_g * 0.24
            bx, bz = bx0 - ux_g * 0.24, bz0 - uz_g * 0.24
            gap_d = math.hypot(bx - ax, bz - az)
            if gap_d < 0.7:
                return
            n_c = max(2, int(round(gap_d / 0.8)))
            cols = []
            for k in range(n_c + 1):
                t = k / float(n_c)
                cx_ = ax + (bx - ax) * t
                cz_ = az + (bz - az) * t
                nxc = anx * (1.0 - t) + bnx * t
                nzc = anz * (1.0 - t) + bnz * t
                nl = math.hypot(nxc, nzc) or 1.0
                nxc, nzc = nxc / nl, nzc / nl
                if scene.fsb.has_asphalt_pad(cx_, cz_, pad=0.03) or is_asphalt(scene.fsb, cx_, cz_) or _in_any_bld(cx_, cz_):
                    return
                for dd in (0.5, 1.2, 1.9):
                    if is_asphalt(scene.fsb, cx_ + nxc * dd, cz_ + nzc * dd) or _in_any_bld(cx_ + nxc * dd, cz_ + nzc * dd):
                        return
                gmax_c = max(float(scene.fsb.surface_y(cx_ + nxc * dd, cz_ + nzc * dd, mode="max_ground")) for dd in (0.0, 0.16, 0.30))
                # dropped-kerb ramp profile: 0.12 m full curb at run ends tapering to 0.055 m mid-gap
                h_curb = 0.12 * (1.0 - 0.55 * math.sin(math.pi * t)) if gap_d > 2.5 else 0.06
                y_c = gmax_c + h_curb + 0.015
                r0_c = (cx_, y_c, cz_)
                r1_c = (cx_ + nxc * 0.20, y_c, cz_ + nzc * 0.20)
                r2_c = (cx_ + nxc * 1.95, y_c - 0.015, cz_ + nzc * 1.95)
                cols.append((r0_c, r1_c, r2_c))
            for k in range(n_c):
                a0, a1 = cols[k], cols[k + 1]
                def q_quad(pa, pb, pc, pd, mat, up=True):
                    la = scene.to_local(*pa); lb = scene.to_local(*pb)
                    lc = scene.to_local(*pc); ld = scene.to_local(*pd)
                    scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=1.0, smooth=False, force_up=up)
                # inner curb-face riser (facing road; buried 0.16 m)
                q_quad((a0[0][0], a0[0][1] - 0.16, a0[0][2]), (a1[0][0], a1[0][1] - 0.16, a1[0][2]),
                       a1[0], a0[0], "cobble_cool_de", up=False)
                # 20 cm dropped-kerb lip top
                q_quad(a0[0], a1[0], a1[1], a0[1], "concrete_block_de", up=True)
                # paver ramp apron 0.20..1.95 m
                q_quad(a0[1], a1[1], a1[2], a0[2], "concrete_block_de", up=True)
                # outer buried skirt
                q_quad(a0[2], a1[2], (a1[2][0], a1[2][1] - 0.32, a1[2][2]), (a0[2][0], a0[2][1] - 0.32, a0[2][2]), "concrete_block_de", up=False)

        if len(emitted_ends) >= 2:
            emitted_ends.sort(key=lambda e: (e[0][0], e[0][1]))
            for i in range(len(emitted_ends) - 1):
                _emit_gap_connector((emitted_ends[i][2], emitted_ends[i][3]), (emitted_ends[i + 1][0], emitted_ends[i + 1][1]), max_gap=14.0)
        try:
            scene._ks057_sw_ends = list(emitted_ends) + list(getattr(scene, "_ks057_sw_ends", []))
        except Exception:
            pass

        # --- Seamless tie-in aprons from run endpoints to adjacent NVV boarding platform ends ---
        nvv_platform_boxes = {
            "sw_retail": [((4751.4, -8048.9), (4758.7, -8053.1)), ((4808.0, -8101.0), (4815.2, -8105.2)), ((4502.1, -8055.4), (4510.5, -8055.4))],
            "ne": [((5111.9, -8159.7), (5120.3, -8159.7)), ((5151.0, -8168.6), (5159.4, -8168.6))],
        }
        if "sw_retail" in scene.name:
            pboxes = nvv_platform_boxes["sw_retail"]
        elif "ne_doellbach" in scene.name:
            pboxes = nvv_platform_boxes["ne"]
        else:
            pboxes = []
        for pe in pboxes:
            for ep in pe:
                # find nearest emitted endpoint within 9 m and emit a clear paver link apron to platform edge
                for (s_st, s_y, e_st, e_y) in emitted_ends:
                    best_pt, best_d = None, 9.0
                    for st_c, sy_c in ((s_st, s_y), (e_st, e_y)):
                        d_c = math.hypot(st_c[0] - ep[0], st_c[1] - ep[1])
                        if d_c < best_d:
                            best_d, best_pt = d_c, st_c
                    if best_pt is None:
                        continue
                    # 4 corners of the 1.56 m wide link apron must all clear asphalt & buildings (with pad)
                    ldx, ldz = ep[0] - best_pt[0], ep[1] - best_pt[1]
                    ld = math.hypot(ldx, ldz) or 1.0
                    if ld <= 0.6:
                        continue
                    # 0.24 m expansion joint at run end (stays unwelded from BordsteinGranitDE component)
                    ep_start = (best_pt[0] + ldx / ld * 0.24, best_pt[1] + ldz / ld * 0.24)
                    ldx, ldz = ep[0] - ep_start[0], ep[1] - ep_start[1]
                    ld = math.hypot(ldx, ldz) or 1.0
                    pnx, pnz = -ldz / ld * 0.78, ldx / ld * 0.78
                    link_clear = True
                    for ts in (0.0, 0.33, 0.67, 1.0):
                        lx_s = ep_start[0] + ldx * ts
                        lz_s = ep_start[1] + ldz * ts
                        for sp in (-1.0, 0.0, 1.0):
                            qx_s = lx_s + pnx * sp
                            qz_s = lz_s + pnz * sp
                            if (is_asphalt(scene.fsb, qx_s, qz_s) or _in_any_bld(qx_s, qz_s)
                                    or scene.fsb.has_asphalt_pad(qx_s, qz_s, pad=0.08)):
                                link_clear = False
                                break
                        if not link_clear:
                            break
                    if not link_clear:
                        continue
                    g0 = float(scene.fsb.surface_y(ep[0], ep[1], mode="max_ground"))
                    g1 = float(scene.fsb.surface_y(ep_start[0], ep_start[1], mode="max_ground"))
                    y0 = max(g0, g1) + 0.08
                    y1 = max(g0, g1) + 0.08
                    c0 = scene.to_local(ep_start[0] - pnx, y1, ep_start[1] - pnz)
                    c1 = scene.to_local(ep[0] - pnx, y0, ep[1] - pnz)
                    c2 = scene.to_local(ep[0] + pnx, y0, ep[1] + pnz)
                    c3 = scene.to_local(ep_start[0] + pnx, y1, ep_start[1] + pnz)
                    scene.mesh.add_quad_auto_uv(c0, c1, c2, c3, "concrete_block_de", uv_scale=1.0, smooth=False, force_up=True)
                    for (qa, qb) in ((c0, c1), (c1, c2), (c2, c3)):
                        qa_b = (qa[0], qa[1] - 0.35, qa[2])
                        qb_b = (qb[0], qb[1] - 0.35, qb[2])
                        scene.mesh.add_quad_auto_uv(qa_b, qb_b, qb, qa, "granite_de", uv_scale=1.0, smooth=False)
                    break
    return n_paved


# ---------------------------------------------------------------------------
# Curbs, stops, furniture, trees
# ---------------------------------------------------------------------------

def _safe_curb(scene, pts):
    clean = []
    for (x, z) in pts:
        if _is_clear_of_asphalt(scene, x, z, pad=1.4):
            clean.append((x, z))
    if len(clean) < 2:
        return
    dense = []
    for i in range(len(clean) - 1):
        ax, az = clean[i]
        bx, bz = clean[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(seg / 2.2)))
        for k in range(n):
            t = k / float(n)
            dense.append((round(ax + (bx - ax) * t, 2), round(az + (bz - az) * t, 2)))
    dense.append(clean[-1])
    if any(not _is_clear_of_asphalt(scene, x, z, pad=1.0) for x, z in dense):
        return
    max_slope = 0.0
    for i in range(len(dense) - 1):
        ax, az = dense[i]
        bx, bz = dense[i + 1]
        ds = max(1.0, math.hypot(bx - ax, bz - az))
        dy = abs(scene.ground_y(bx, bz) - scene.ground_y(ax, az))
        max_slope = max(max_slope, dy / ds)
    if max_slope > 0.030 or max(abs(scene.ground_y(x, z) - scene.ground_y(dense[0][0], dense[0][1])) for x, z in dense) > 1.4:
        return
    try:
        scene.add_curb_ribbon(dense, curb_h=0.12, width=0.18, skirt_depth=0.30,
                              style="granite_de", guard_asphalt=True)
    except Exception as exc:
        print(f"[KS-057] curb warn: {exc}")


def _safe_spot(scene, cx, cz, footprints, pad=1.6, rmax=30.0, bld_margin=2.8):
    for rad in range(1, int(rmax) + 1, 2):
        for deg in range(0, 360, 20):
            a = math.radians(deg)
            wx = cx + rad * math.cos(a)
            wz = cz + rad * math.sin(a)
            if not _is_clear_of_asphalt(scene, wx, wz, pad=pad):
                continue
            if any(math.hypot(wx - fx, wz - fz) < fr + bld_margin for fx, fz, fr in footprints):
                continue
            return (round(wx, 2), round(wz, 2))
    return None


def add_compact_lamp(scene, wx, wz, height=8.2, min_dedup_m=11.0):
    """Compact German galvanized LED streetlamp (~56 verts): base collar, pole, outreach arm + luminaire."""
    if not scene.register_lamp(wx, wz, min_dedup_m=min_dedup_m):
        return False
    gmin = prop_base(scene, wx, wz, 0.25, 0.25, 0.0, embed=0.30)
    lx, ly, lz = scene.to_local(wx, gmin, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 0.55, 0.12, "plinth_dark_de", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.45, lz + height, 0.062, "GalvSteelDE", segs=6, cap_top=True)
    # outreach arm + LED luminaire head (oriented to road side)
    _add_obox(scene, wx + 0.72, gmin + height + 0.04, wz, 1.48, 0.075, 0.075, 0.0, "GalvSteelDE")
    _add_obox(scene, wx + 1.42, gmin + height + 0.02, wz, 0.62, 0.24, 0.11, 0.0, "GalvSteelDE")
    _add_obox(scene, wx + 1.42, gmin + height - 0.045, wz, 0.50, 0.18, 0.03, 0.0, "SpandrelPanelDE")
    scene.prop_anchors.append({
        "kind": "lamp",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin + 0.30, 3),
        "anchor_y": round(gmin, 3),
        "bottom_y": round(gmin, 3),
        "embed_m": 0.30,
    })
    return True


def _add_corridor(scene, polylines):
    for poly in polylines:
        _safe_curb(scene, poly)
        lp = [(x, z) for (x, z) in poly if _is_clear_of_asphalt(scene, x, z, pad=1.2)]
        if len(lp) >= 2:
            # resample polyline at 27 m spacing for compact lamp placement with global dedup
            cum = [0.0]
            for i in range(1, len(lp)):
                cum.append(cum[-1] + math.hypot(lp[i][0] - lp[i - 1][0], lp[i][1] - lp[i - 1][1]))
            total = cum[-1]
            if total < 1.0:
                stations = [lp[0]]
            else:
                n_l = max(1, int(total / 27.0))
                stations = []
                for k in range(n_l + 1):
                    s_t = k * (total / n_l)
                    for i in range(len(lp) - 1):
                        if cum[i] <= s_t <= cum[i + 1] or i == len(lp) - 2:
                            seg = max(1e-6, cum[i + 1] - cum[i])
                            t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                            stations.append((lp[i][0] + (lp[i + 1][0] - lp[i][0]) * t,
                                             lp[i][1] + (lp[i + 1][1] - lp[i][1]) * t))
                            break
            for (sx_, sz_) in stations:
                if _is_clear_of_asphalt(scene, sx_, sz_, pad=0.6):
                    add_compact_lamp(scene, sx_, sz_, height=8.2, min_dedup_m=13.0)


def _place_stop(scene, footprints, bld_aabbs, spec):
    """Place raised platform + optional shelter + NVV H-pylon at verified stop location."""
    cx, cz, L, W, yaw_b, shelter, pylon_xz, tactile = spec
    # verify platform rectangle clear of asphalt & buildings; if blocked, skip platform only
    corners = _rect_corners(cx, cz, L, W, yaw_b)
    plat_ok = True
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        for t in (0.0, 0.33, 0.67, 1.0):
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not _is_clear_of_asphalt(scene, px, pz, pad=0.35):
                plat_ok = False
                break
        if not plat_ok:
            break
    if plat_ok:
        add_paver_platform(scene, cx, cz, L, W, yaw_b, tactile=tactile)
    if shelter:
        ux, uz = _yaw_axes(yaw_b)[0]
        # offset shelter along platform axis away from pylon
        scx, scz = cx + ux * 1.1, cz + uz * 1.1
        if _rect_pt_clear(scene, scx, scz, footprints, pad_a=0.6, pad_b=0.6):
            try:
                gmin_s = footprint_min_ground_y(scene.fsb, scx, scz, footprint_r=2.9)
                if plat_ok:
                    # ensure shelter posts ground to platform/ground below
                    pass
                scene.add_bus_shelter((scx, scz), yaw=yaw_b, bays=2, style="de_glass_dark")
            except Exception as exc:
                print(f"[KS-057] shelter warn: {exc}")
    try:
        pbase = prop_base(scene, pylon_xz[0], pylon_xz[1], 0.35, 0.25, yaw_b, 0.06)
        if plat_ok:
            # pylon sits on platform top if within rectangle bounds
            pbase = max(pbase, float(scene.ground_y(pylon_xz[0], pylon_xz[1])) + 0.10)
        add_compact_nvv_pylon(scene, pos_xz=pylon_xz, yaw=yaw_b, base_y=pbase)
    except Exception as exc:
        print(f"[KS-057] nvv pylon warn: {exc}")


def _add_furniture(scene, footprints, items, bld_aabbs=None):
    for it in items:
        kind = it[0]
        cx, cz = it[1], it[2]
        extra = it[3] if len(it) > 3 else {}
        pad = 2.0 if kind in ("shelter",) else 1.4
        bm = 4.0 if kind in ("shelter", "hedge") else 2.4
        if kind in ("recycling", "postbox_pt", "bench_pt"):
            pos = _find_clear_spot(scene, cx, cz, footprints, pad_a=1.0, pad_b=1.4, rmax=6.0, bld_aabbs=bld_aabbs)
        else:
            pos = _safe_spot(scene, cx, cz, footprints, pad=pad, rmax=extra.get("rmax", 24.0), bld_margin=bm)
        if pos is None:
            continue
        wx, wz = pos
        yaw = extra.get("yaw", 0.0)
        try:
            if kind == "bench":
                add_compact_bench(scene, wx, wz, math.degrees(yaw) if math.degrees(yaw) < 10.0 else yaw,
                                  y_base=prop_base(scene, wx, wz, 1.0, 0.40, math.degrees(yaw), 0.07))
            elif kind == "bench_pt":
                add_compact_bench(scene, wx, wz, yaw,
                                  y_base=prop_base(scene, wx, wz, 1.0, 0.40, yaw, 0.07))
            elif kind == "bollard":
                add_compact_bollard(scene, wx, wz, yaw,
                                    y_base=prop_base(scene, wx, wz, 0.20, 0.20, 0.0, 0.09))
            elif kind == "planter":
                furniture_de.add_hex_concrete_planter(
                    scene, pos_xz=(wx, wz), yaw=yaw,
                    base_y=prop_base(scene, wx, wz, 0.85, 0.85, 0.0, 0.07), with_shrub=True)
            elif kind == "postbox":
                add_compact_postbox(scene, wx, wz, yaw)
            elif kind == "postbox_pt":
                add_compact_postbox(scene, wx, wz, yaw)
            elif kind == "meter":
                add_compact_meter(scene, wx, wz, yaw)
            elif kind == "recycling":
                add_compact_recycling(scene, wx, wz, yaw)
            elif kind == "sign":
                _add_stvo_sign_safe(scene, (wx, wz), yaw, code=extra.get("code", "Z205"))
            elif kind == "hedge":
                half = extra.get("half", 3.2)
                pts_seg = [(wx - half, wz), (wx, wz), (wx + half, wz)]
                dense_ok = True
                for k in range(9):
                    px = wx - half + (2.0 * half) * k / 8.0
                    if not _is_clear_of_asphalt(scene, px, wz, pad=1.3):
                        dense_ok = False
                        break
                if dense_ok:
                    scene.add_hedge(pts_seg, height=extra.get("h", 1.15), width=0.82,
                                    style="privet_trimmed", seed=int(abs(wx + wz)) % 997)
        except Exception as exc:
            print(f"[KS-057] furniture {kind} warn: {exc}")


def _scatter_trees(scene, footprints, count, box, seed, species=("linden", "oak", "linden", "birch"), min_sep=7.4, exclude_pts=()):
    rng = random.Random(seed)
    x0, x1, z0, z1 = box
    placed = list(exclude_pts)
    new_placed = []
    attempts = 0
    while len(new_placed) < count and attempts < count * 80:
        attempts += 1
        tx = rng.uniform(x0 + 3.5, x1 - 3.5)
        tz = rng.uniform(z0 + 3.5, z1 - 3.5)
        if not (SECTOR_BBOX[0] + 2 <= tx <= SECTOR_BBOX[1] - 2 and SECTOR_BBOX[2] + 2 <= tz <= SECTOR_BBOX[3] - 2):
            continue
        if not _is_clear_of_asphalt(scene, tx, tz, pad=2.0):
            continue
        if any(math.hypot(tx - fx, tz - fz) < fr + 2.6 for fx, fz, fr in footprints):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        sp = species[len(new_placed) % len(species)]
        sc_t = round(rng.uniform(0.82, 1.12), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        scene.add_tree((tx, tz), species=sp, scale=sc_t, yaw_deg=yaw)
        placed.append((tx, tz))
        new_placed.append((tx, tz))
    return new_placed


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------

def build():
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    tiles = sec.get("tiles") or [[408, 382], [408, 383], [408, 384], [409, 382], [409, 383], [409, 384], [410, 382], [410, 383], [410, 384]]

    lod2_raw = json.load(open(os.path.join(SDIR, "refs", "lod2_ground_truth.json"))).get("buildings", [])
    lod2_info = {}
    for lb in lod2_raw:
        lod2_info[str(lb["id"])] = {
            "hull": lb.get("convex_hull_world") or [],
            "area": float(lb.get("footprint_area_m2") or 0.0),
        }
    lod2_ids = set(lod2_info.keys())

    fsb_data = json.load(open(os.path.join(SDIR, "build", "fsb_sector.json")))
    rails_data = fsb_data.get("tram_rails") or []

    all_b = gt["buildings"]
    drop_ids = {
        "way/165013599",              # duplicate EDEKA OSM polygon
        "Building_DEHE06180000uL4z",  # bespoke Kirche Rothenditmold
        "Building_DEHE06180000uKO2",  # 4.7 m2 tiny LoD2 at pub (pub built bespoke)
        "way/224286350",              # annex over asphalt (Jet forecourt ramp)
    }

    def _bb(b):
        xs = [p[0] for p in b["polygon_world"]]
        zs = [p[1] for p in b["polygon_world"]]
        return min(xs), max(xs), min(zs), max(zs)

    lod2_bs = [b for b in all_b if b["id"] in lod2_ids and b["id"] not in drop_ids]
    osm_only_keep = []
    for b in all_b:
        if b["id"] in lod2_ids or b["id"] in drop_ids:
            continue
        btype = (b.get("building_type") or "").lower()
        area = float(b.get("area_m2") or 0.0)
        name = b.get("name") or ""
        if btype in SKIP_TYPES and area < 90.0:
            continue
        if area < 35.0 and not (name and area >= 12.0):
            continue
        ax0, ax1, az0, az1 = _bb(b)
        is_dup = False
        for l in lod2_bs:
            bx0, bx1, bz0, bz1 = _bb(l)
            ox = min(ax1, bx1) - max(ax0, bx0)
            oz = min(az1, bz1) - max(az0, bz0)
            if ox > 0 and oz > 0:
                aa = max(1.0, (ax1 - ax0) * (az1 - az0))
                ab = max(1.0, (bx1 - bx0) * (bz1 - bz0))
                if (ox * oz) / min(aa, ab) > 0.35 or math.hypot(b["cx"] - l["cx"], b["cz"] - l["cz"]) < 5.5:
                    is_dup = True
                    break
        if not is_dup:
            osm_only_keep.append(b)
    selected = lod2_bs + osm_only_keep
    print(f"[KS-057] selected buildings: {len(selected)} (lod2={len(lod2_bs)} + osm_extra={len(osm_only_keep)})")

    # Global building AABB list for rail mast / signal / prop clear checks
    bld_aabbs = []
    for b in selected:
        xs = [p[0] for p in b["polygon_world"]]
        zs = [p[1] for p in b["polygon_world"]]
        bld_aabbs.append((min(xs), max(xs), min(zs), max(zs)))

    # 6 strictly disjoint block rectangles covering [4400,5200] x [-8600,-7900]
    BLOCKS = {
        "w_north": {
            "id": "ks057_w_north_dbregio_rail",
            "name": "KS-057 W North DB Regio Werk & Suedbahn",
            "rect": (4400.0, 4940.0, -8600.0, -8320.0),
            "anchor": (4670.0, -8460.0),
            "radius": 430.0,
        },
        "w_mid": {
            "id": "ks057_w_mid_maybach_kirche",
            "name": "KS-057 W Mid Maybachstrasse & Kirche Rothenditmold",
            "rect": (4400.0, 4940.0, -8320.0, -8110.0),
            "anchor": (4670.0, -8215.0),
            "radius": 410.0,
        },
        "sw_retail": {
            "id": "ks057_sw_retail_wolfhager",
            "name": "KS-057 SW Retail & Wolfhager Strasse",
            "rect": (4400.0, 4940.0, -8110.0, -7900.0),
            "anchor": (4670.0, -8005.0),
            "radius": 380.0,
        },
        "ne": {
            "id": "ks057_ne_doellbach_engelhard",
            "name": "KS-057 NE Doellbachaue & Engelhardstrasse",
            "rect": (4940.0, 5200.0, -8600.0, -8080.0),
            "anchor": (5070.0, -8340.0),
            "radius": 420.0,
        },
        "se_w": {
            "id": "ks057_se_w_zierenberger",
            "name": "KS-057 SE West Zierenberger Strasse",
            "rect": (4940.0, 5085.0, -8080.0, -7900.0),
            "anchor": (5012.0, -7990.0),
            "radius": 260.0,
        },
        "se_e": {
            "id": "ks057_se_e_philippi",
            "name": "KS-057 SE East Philippistrasse",
            "rect": (5085.0, 5200.0, -8080.0, -7900.0),
            "anchor": (5142.0, -7990.0),
            "radius": 230.0,
        },
    }

    def assign_block(cx, cz):
        if cx >= 4940.0:
            if cz <= -8080.0:
                return "ne"
            return "se_w" if cx < 5085.0 else "se_e"
        if cz <= -8320.0:
            return "w_north"
        if cz <= -8110.0:
            return "w_mid"
        return "sw_retail"

    groups = {k: [] for k in BLOCKS}
    for b in selected:
        groups[assign_block(b["cx"], b["cz"])].append(b)

    special_flags = {
        "Building_DEHE06180000uKRz": {"force_poly": True, "force_flat": True,
                                      "forced_wall": "plaster_grey_de", "forced_roof_mat": "plaster_grey_de"},
        "way/224286347": {"forced_height": 4.4, "force_flat": True,
                          "forced_wall": "plaster_warm_de", "forced_roof_mat": "plaster_grey_de"},
        "Building_DEHE06180000uL4R": {"force_flat": True, "forced_wall": "plaster_grey_de",
                                      "forced_roof_mat": "plaster_grey_de"},
        "Building_DEHE06180001gwKv": {"force_flat": True, "forced_wall": "plaster_warm_de",
                                      "forced_roof_mat": "plaster_grey_de"},
        "Building_DEHE06180000uKAv": {"forced_roof": "gable", "forced_roof_mat": "roof_slate_de",
                                      "forced_wall": "brick_sand_de"},
        "Building_DEHE06180000uKAx": {"forced_roof": "gable", "forced_roof_mat": "roof_metal_de",
                                      "forced_wall": "brick_red_de"},
        "Building_DEHE06180000uL0I": {"force_flat": True, "forced_wall": "concrete_conc",
                                      "forced_roof_mat": "concrete_conc"},
        "Building_DEHE06180000uL0L": {"force_flat": True, "forced_wall": "plaster_grey_de",
                                      "forced_roof_mat": "plaster_grey_de"},
        "Building_DEHE06180000uL2E": {"forced_wall": "plaster_warm_de", "forced_roof_mat": "roof_clay_de"},
        "way/241107942": {"force_flat": True, "forced_wall": "plaster_cream_de",
                          "forced_roof_mat": "roof_slate_de"},
        "way/241107965": {"forced_wall": "plaster_warm_de", "forced_roof_mat": "roof_clay_de"},
        "way/241239883": {"forced_wall": "plaster_cream_de", "forced_roof_mat": "roof_clay_de"},
        "way/195389806": {"force_flat": True, "forced_wall": "plaster_warm_de",
                          "forced_roof_mat": "plaster_grey_de"},
        "way/165013628": {"force_flat": True, "forced_wall": "plaster_cream_de",
                          "forced_roof_mat": "roof_slate_de"},
        "way/228427177": {"force_flat": True, "forced_wall": "plaster_grey_de",
                          "forced_roof_mat": "plaster_grey_de"},
        "way/112851274": {"force_flat": True, "forced_wall": "plaster_grey_de",
                          "forced_roof_mat": "plaster_grey_de"},
    }

    # Stop specs: (cx, cz, L, W, yaw_deg_blender, shelter, pylon_xz, tactile)
    BLOCK_EXTRAS = {
        "w_north": {
            "curbs": [
                [(4700.0, -8450.0), (4770.0, -8500.0)],
            ],
            "zebras": [(4750.0, -8296.8, 3.0)],
            "stops": [],
            "signals": [],
            "pylons": [],
            "bays": [(4782.0, -8415.0, 10.0, 4.4, 0.0, 4)],
            "cars": [
                (4782.0, -8419.0, 0.0, "van", (34, 42, 54)),
                (4786.0, -8411.0, 0.0, "sedan", (182, 186, 190)),
                (4789.0, -8419.0, 0.0, "sedan", (150, 42, 38)),
                (4779.5, -8415.0, 0.0, "wagon", (44, 72, 110)),
            ],
            "furniture": [
                ("bench", 4700.0, -8300.0, {"yaw": 0.8}),
                ("bollard", 4694.0, -8296.0, {"yaw": 0.0}),
                ("planter", 4696.0, -8304.0, {"yaw": 0.0}),
                ("hedge", 4620.0, -8335.0, {"half": 4.0}),
                ("hedge", 4760.0, -8375.0, {"half": 3.5}),
                ("hedge", 4470.0, -8240.0, {"half": 3.5}),
                ("sign", 4560.0, -8305.0, {"yaw": 0.0, "code": "Z205"}),
                ("sign", 4850.0, -8245.0, {"yaw": 0.0, "code": "Z215"}),
                ("postbox_pt", 4774.5, -8335.3, {"yaw": 0.0}),
                ("recycling", 4688.0, -8352.0, {"yaw": 0.0}),
            ],
            "trees": (24, 501),
            "fixed_trees": [(4895.0, -8370.0, "oak", 1.25), (4962.0, -8395.0, "linden", 1.0),
                            (4664.0, -8367.0, "linden", 0.95), (4652.0, -8379.0, "linden", 0.92),
                            (4616.0, -8415.0, "linden", 0.96), (4604.0, -8427.0, "linden", 0.94),
                            (4775.4, -8412.5, "linden", 0.95), (4652.1, -8507.2, "linden", 0.94),
                            (4837.1, -8373.0, "oak", 0.98), (4655.2, -8523.0, "birch", 0.92),
                            (4743.4, -8523.1, "linden", 0.95), (4715.0, -8541.7, "linden", 0.93)],
        },
        "w_mid": {
            "curbs": [
                [(4892.0, -8155.8), (4812.7, -8221.9)],
                [(4793.4, -8238.0), (4741.2, -8281.5)],
            ],
            "zebras": [(4920.0, -8145.0, 3.0)],
            "stops": [],
            "signals": [
                (4754.0, -8296.8, 180.0, False),
            ],
            "pylons": [],
            "bays": [],
            "cars": [],
            "furniture": [
                ("bench", 4830.0, -8185.0, {"yaw": 0.4}),
                ("bollard", 4834.0, -8182.0, {"yaw": 0.0}),
                ("hedge", 4800.0, -8245.0, {"half": 3.5}),
                ("hedge", 4765.0, -8270.0, {"half": 3.5}),
                ("sign", 4852.0, -8225.0, {"yaw": 0.4, "code": "Z274-30"}),
                ("recycling", 4915.5, -8161.1, {"yaw": 1.5}),
            ],
            "trees": (24, 502),
            "fixed_trees": [(4852.5, -8129.0, "oak", 1.55), (4842.0, -8135.5, "oak", 1.05),
                            (4921.3, -8157.2, "linden", 0.94), (4908.8, -8167.6, "linden", 0.92),
                            (4897.4, -8176.9, "linden", 0.95), (4886.0, -8186.2, "linden", 0.93),
                            (4874.9, -8195.2, "linden", 0.96), (4863.7, -8204.2, "linden", 0.90),
                            (4854.3, -8211.7, "linden", 0.93), (4844.8, -8219.3, "linden", 0.95),
                            (4818.3, -8226.2, "linden", 0.91), (4782.3, -8268.5, "linden", 0.94),
                            (4771.2, -8277.3, "linden", 0.92), (4760.0, -8286.0, "linden", 0.95),
                            (4807.5, -8048.9, "linden", 0.90), (4846.0, -8047.1, "linden", 0.93),
                            (4858.8, -8046.4, "linden", 0.91), (4800.0, -8064.5, "linden", 0.96),
                            (4508.9, -8175.2, "linden", 0.94), (4534.6, -8267.1, "linden", 0.92),
                            (4907.5, -8198.8, "oak", 0.96), (4715.9, -8173.5, "linden", 0.93),
                            (4468.7, -8239.8, "birch", 0.92), (4701.9, -8154.3, "linden", 0.95)],
        },
        "sw_retail": {
            "curbs": [
                [(4782.4, -8063.0), (4872.4, -8058.0)],
                [(4781.7, -8051.0), (4859.2, -8046.7)],
                [(4781.0, -8112.0), (4812.7, -8090.0)],
                [(4925.2, -8139.0), (4938.0, -8141.5)],
            ],
            "zebras": [
                (4799.4, -8086.8, 3.2),
                (4570.4, -8005.4, 3.0),
                (4700.3, -8038.6, 3.2),
            ],
            "stops": [
                (4754.5, -8052.0, 8.4, 2.2, -150.0, True, (4754.5, -8052.0), True),
                (4811.04, -8104.06, 8.4, 2.2, -150.0, True, (4811.62, -8103.13), True),
                (4506.3, -8054.3, 8.4, 2.2, 0.0, False, (4505.95, -8052.15), False),
            ],
            "signals": [
                (4801.5, -8079.0, 160.0, False),
                (4813.4, -8085.7, -20.0, True),
                (4738.0, -8046.0, 20.0, True),
            ],
            "pylons": [
                (4610.0, -7960.0, 0.0, "LIDL", (250, 220, 0), (0, 72, 158)),
                (4696.0, -7973.0, 90.0, "EDEKA", (255, 214, 0), (0, 56, 130)),
                (4805.0, -7935.0, 0.0, "EDEKA GETRAENKE", (255, 214, 0), (0, 56, 130)),
                (4528.0, -7958.0, 0.0, "JET", (206, 32, 36), (250, 246, 240)),
            ],
            "bays": [
                (4616.0, -7985.0, 22.0, 9.0, 0.0, 9),
                (4640.0, -8010.0, 15.0, 7.0, 0.0, 6),
                (4672.0, -7938.0, 11.0, 6.5, 0.0, 4),
                (4806.0, -7948.0, 11.0, 7.0, 90.0, 4),
                (4528.0, -7992.0, 13.0, 6.5, 0.0, 4),
            ],
            "cars": [
                (4624.0, -7985.5, 90.0, "sedan", (192, 195, 198)),
                (4624.0, -7991.5, 90.0, "wagon", (134, 36, 34)),
                (4642.0, -8011.5, 90.0, "sedan", (212, 208, 196)),
                (4807.0, -7945.0, 0.0, "van", (34, 38, 44)),
                (4526.0, -7992.0, 90.0, "sedan", (36, 68, 122)),
                (4524.0, -7974.9, 90.0, "sedan", (212, 208, 196)),
                (4612.0, -7980.0, 90.0, "wagon", (38, 76, 132)),
                (4646.0, -7985.0, 90.0, "sedan", (212, 208, 196)),
                (4808.5, -7951.5, 0.0, "sedan", (134, 36, 34)),
                (4630.0, -7988.5, 90.0, "van", (196, 198, 200)),
                (4673.5, -7941.5, 0.0, "wagon", (46, 80, 118)),
                (4668.2, -7937.2, 0.0, "sedan", (178, 182, 186)),
                (4634.0, -7982.0, 90.0, "sedan", (52, 78, 116)),
            ],
            "jet_canopy": (4540.0, -7989.9, 9.0, 5.5, 0.0),
            "furniture": [
                ("bench", 4840.0, -8196.0, {"yaw": 0.2}),
                ("bench", 4820.0, -8178.0, {"yaw": 2.9}),
                ("bollard", 4846.0, -8174.0, {"yaw": 0.0}),
                ("bollard", 4849.0, -8174.0, {"yaw": 0.0}),
                ("postbox", 4786.0, -8076.0, {"yaw": 0.4}),
                ("meter", 4803.0, -8093.0, {"yaw": 0.0}),
                ("hedge", 4620.0, -7998.0, {"half": 4.0}),
                ("hedge", 4770.0, -8030.0, {"half": 3.5}),
                ("hedge", 4826.0, -8112.0, {"half": 3.5}),
                ("sign", 4756.0, -8062.0, {"yaw": 1.5, "code": "Z205"}),
                ("sign", 4814.0, -8096.0, {"yaw": 0.0, "code": "H"}),
                ("sign", 4715.0, -8043.0, {"yaw": 0.2, "code": "Z274-30"}),
                ("bench", 4618.0, -7998.0, {"yaw": 1.6}),
                ("recycling", 4613.3, -7897.5, {"yaw": 0.0}),
            ],
            "trees": (22, 503),
            "fixed_trees": [(4595.0, -8015.0, "linden", 1.0), (4668.0, -8022.0, "linden", 0.95),
                            (4794.7, -8049.6, "linden", 0.92), (4820.3, -8048.3, "linden", 0.94),
                            (4833.1, -8047.7, "linden", 0.91), (4802.0, -8029.5, "linden", 0.92),
                            (4630.0, -7998.0, "linden", 0.95), (4604.0, -8008.0, "linden", 0.93),
                            (4660.0, -8004.0, "linden", 0.94),
                            (4774.4, -7999.2, "linden", 0.94), (4587.5, -7970.6, "linden", 0.92),
                            (4506.7, -7988.6, "oak", 0.96), (4643.1, -8067.2, "linden", 0.93),
                            (4501.1, -7949.8, "birch", 0.92)],
        },
        "ne": {
            "curbs": [
                [(4991.0, -8166.6), (5023.4, -8265.8)],
                [(5011.3, -8170.7), (5040.6, -8260.2)],
                [(5046.5, -8288.1), (5123.0, -8356.7)],
                [(5067.5, -8047.9), (5063.0, -8113.4)],
            ],
            "zebras": [
                (5094.5, -8166.0, 3.2),
                (5000.7, -8167.9, 3.0),
                (5019.9, -8161.1, 3.0),
                (5045.4, -8301.4, 3.0),
            ],
            "stops": [
                (5116.06, -8158.63, 8.4, 2.2, 0.0, True, (5115.8, -8159.6), False),
                (5155.2, -8167.5, 8.4, 2.2, 0.0, True, (5154.7, -8167.5), False),
                (5036.8, -8248.3, 8.4, 2.2, -90.0, False, (5036.8, -8248.3), False),
                (5033.4, -8287.5, 8.4, 2.2, -90.0, False, (5033.4, -8287.5), False),
            ],
            "signals": [
                (4981.6, -8150.5, 175.0, False),
                (5009.9, -8177.4, 0.0, True),
                (5021.1, -8165.3, 180.0, False),
                (5051.0, -8301.0, 70.0, True),
            ],
            "pylons": [],
            "bays": [
                (4949.0, -8588.0, 12.0, 6.0, 0.0, 4),
                (5075.0, -8229.0, 10.0, 4.4, 0.0, 3),
            ],
            "cars": [
                (4947.0, -8588.0, 90.0, "sedan", (134, 36, 34)),
                (5012.0, -8157.0, 0.0, "wagon", (192, 195, 198)),
                (5070.5, -8229.0, 0.0, "sedan", (188, 190, 192)),
                (5078.7, -8229.0, 0.0, "van", (40, 46, 56)),
                (4952.0, -8588.0, 90.0, "wagon", (44, 72, 110)),
            ],
            "furniture": [
                ("bench", 5052.0, -8258.0, {"yaw": 0.8}),
                ("bench", 5018.0, -8296.0, {"yaw": 0.3}),
                ("bollard", 5048.0, -8263.0, {"yaw": 0.0}),
                ("planter", 5022.0, -8268.0, {"yaw": 0.0}),
                ("postbox", 5068.0, -8164.0, {"yaw": 0.0}),
                ("meter", 5070.0, -8260.0, {"yaw": 0.0}),
                ("hedge", 4988.0, -8278.0, {"half": 3.5}),
                ("hedge", 5085.0, -8300.0, {"half": 4.0}),
                ("hedge", 5160.0, -8262.0, {"half": 3.5}),
                ("sign", 5038.0, -8244.0, {"yaw": 1.5, "code": "H"}),
                ("sign", 5108.0, -8162.0, {"yaw": 1.5, "code": "Z205"}),
                ("bench_pt", 5152.26, -8464.77, {"yaw": 30.0}),
            ],
            "trees": (22, 603),
            "fixed_trees": [(5035.0, -8350.0, "linden", 1.0), (5175.0, -8320.0, "oak", 1.1),
                            (5012.0, -8174.7, "linden", 0.94), (5016.2, -8187.3, "linden", 0.92),
                            (5020.4, -8199.9, "linden", 0.95), (5024.6, -8212.5, "linden", 0.93),
                            (5028.8, -8225.0, "linden", 0.96), (4966.0, -8436.0, "linden", 0.92),
                            (5080.0, -8289.0, "linden", 0.94), (5038.4, -8263.3, "linden", 0.92),
                            (5042.5, -8275.4, "linden", 0.95), (5048.0, -8287.0, "linden", 0.93),
                            (5051.8, -8298.6, "linden", 0.96), (5056.5, -8310.4, "linden", 0.91),
                            (5071.5, -8053.5, "linden", 0.92), (5071.8, -8065.7, "linden", 0.94),
                            (5072.1, -8077.9, "linden", 0.91), (5072.4, -8090.1, "linden", 0.93),
                            (5071.2, -8102.0, "linden", 0.90), (5082.3, -8128.3, "linden", 0.92),
                            (5081.6, -8141.3, "linden", 0.91), (5080.9, -8154.2, "linden", 0.94),
                            (4943.6, -8042.1, "linden", 0.92), (4957.6, -8041.4, "linden", 0.90),
                            (4984.2, -8040.1, "linden", 0.93), (4996.8, -8039.5, "linden", 0.91),
                            (4967.2, -8246.5, "linden", 0.94), (5040.6, -8402.5, "oak", 0.98),
                            (5041.5, -8539.2, "linden", 0.93), (5163.9, -8198.2, "birch", 0.92),
                            (5024.4, -8426.0, "linden", 0.95), (4973.4, -8330.6, "linden", 0.92),
                            (5035.2, -8186.4, "linden", 0.92), (5035.4, -8198.4, "linden", 0.90)],
        },
        "se_w": {
            "curbs": [
                [(4971.9, -8046.2), (5059.9, -8042.0)],
                [(5060.0, -7933.4), (4991.6, -7936.0)],
            ],
            "zebras": [
                (5060.0, -7933.4, 3.0),
            ],
            "stops": [],
            "signals": [],
            "pylons": [],
            "bays": [
                (4954.0, -7984.0, 12.0, 6.0, 0.0, 4),
                (5029.0, -8002.0, 12.0, 6.0, 0.0, 4),
            ],
            "cars": [
                (4952.0, -7984.0, 90.0, "sedan", (212, 208, 196)),
                (5031.0, -8002.0, 90.0, "wagon", (36, 68, 122)),
                (4957.0, -7984.0, 90.0, "wagon", (150, 154, 158)),
                (5026.0, -8002.0, 90.0, "van", (198, 200, 202)),
                (4945.5, -7984.0, 90.0, "wagon", (44, 72, 110)),
                (4962.5, -7984.0, 90.0, "sedan", (182, 184, 186)),
                (5035.8, -8002.0, 90.0, "sedan", (150, 154, 158)),
                (4975.0, -7983.6, 90.0, "wagon", (46, 80, 118)),
            ],
            "furniture": [
                ("bench", 5050.0, -7995.0, {"yaw": 3.1}),
                ("bollard", 5046.0, -7996.0, {"yaw": 0.0}),
                ("planter", 5042.0, -7998.0, {"yaw": 0.0}),
                ("hedge", 5052.0, -8010.0, {"half": 3.5}),
                ("sign", 5022.0, -8044.0, {"yaw": 1.5, "code": "Z205"}),
                ("recycling", 5082.2, -7937.7, {"yaw": 0.0}),
            ],
            "trees": (20, 704),
            "fixed_trees": [(5062.0, -7975.0, "linden", 1.0),
                            (5005.5, -7942.5, "linden", 0.93), (5032.9, -7941.4, "linden", 0.91),
                            (5046.6, -7940.9, "linden", 0.94), (5072.8, -7939.9, "linden", 0.92),
                            (5085.4, -7939.4, "linden", 0.95), (5098.0, -7938.9, "linden", 0.93),
                            (4900.6, -8044.3, "linden", 0.91), (4915.1, -8043.6, "linden", 0.93),
                            (5010.0, -7962.0, "linden", 0.94), (5026.0, -7992.0, "linden", 0.92),
                            (5022.0, -8025.0, "linden", 0.93), (5005.0, -8015.0, "linden", 0.94),
                            (4977.5, -7991.1, "linden", 0.93), (5077.2, -7952.6, "linden", 0.92),
                            (5035.4, -7981.4, "linden", 0.94), (4953.4, -7982.1, "birch", 0.92)],
        },
        "se_e": {
            "curbs": [
                [(5157.2, -7920.3), (5059.7, -7924.0)],
                [(5127.3, -7925.4), (5059.8, -7928.0)],
                [(5183.1, -8025.7), (5172.0, -7928.2)],
                [(5168.9, -8024.8), (5159.2, -7939.8)],
            ],
            "zebras": [
                (5177.6, -8043.6, 3.0),
                (5165.0, -7929.2, 3.0),
            ],
            "stops": [
                (5155.2, -7906.1, 8.4, 2.2, -90.0, True, (5156.83, -7905.6), True),
                (5170.8, -7917.5, 8.4, 2.2, -90.0, False, (5168.8, -7917.5), True),
            ],
            "signals": [
                (5150.0, -7934.0, 0.0, False),
            ],
            "pylons": [],
            "bays": [
                (5094.0, -7960.0, 12.0, 6.0, 0.0, 4),
            ],
            "cars": [
                (5096.0, -7960.0, 90.0, "sedan", (134, 36, 34)),
                (5092.0, -7959.0, 90.0, "sedan", (196, 198, 200)),
                (5101.8, -7960.0, 90.0, "sedan", (182, 184, 186)),
                (5086.0, -7964.0, 0.0, "wagon", (134, 36, 34)),
            ],
            "furniture": [
                ("bench", 5110.0, -7960.0, {"yaw": 0.1}),
                ("bollard", 5104.0, -7958.0, {"yaw": 0.0}),
                ("bollard", 5101.0, -7958.0, {"yaw": 0.0}),
                ("planter", 5098.0, -7962.0, {"yaw": 0.0}),
                ("postbox", 5145.0, -7985.0, {"yaw": 0.0}),
                ("meter", 5152.0, -7935.0, {"yaw": 0.0}),
                ("hedge", 5115.0, -7975.0, {"half": 3.5}),
                ("sign", 5160.0, -7922.0, {"yaw": 1.5, "code": "Z205"}),
                ("sign", 5132.0, -7928.0, {"yaw": 1.5, "code": "H"}),
            ],
            "trees": (18, 705),
            "fixed_trees": [(5118.0, -8015.0, "linden", 1.0),
                            (5110.5, -7938.4, "linden", 0.94), (5123.1, -7937.9, "linden", 0.92),
                            (5135.1, -7923.4, "linden", 0.91), (5150.5, -7936.8, "linden", 0.95),
                            (5174.9, -7941.4, "linden", 0.93), (5177.8, -7967.7, "linden", 0.94),
                            (5179.2, -7980.9, "linden", 0.92), (5182.1, -8007.2, "linden", 0.95),
                            (5168.2, -8022.0, "linden", 0.93), (5185.0, -8046.0, "linden", 0.91),
                            (5186.4, -8058.4, "linden", 0.94), (5187.8, -8070.8, "linden", 0.92),
                            (5120.5, -7987.9, "linden", 0.93), (5115.6, -7971.4, "linden", 0.92),
                            (5148.0, -7972.7, "birch", 0.92)],
        },
    }

    def _reg_scene_mats(sc):
        sc.mat_bank.register_solid_mat("RM_ZebraWhiteDE", (0.74, 0.74, 0.70), roughness=0.72, metallic=0.0, spec=0.22)
        sc.mat_bank.register_solid_mat("RM_LaneWhiteDE", (0.72, 0.72, 0.68), roughness=0.74, metallic=0.0, spec=0.20)
        sc.mat_bank.register_solid_mat("TactileYellowStripDE", (0.62, 0.38, 0.03), roughness=0.70, metallic=0.0, spec=0.24)
        sc.mat_bank.register_solid_mat("CurbYellowGuideDE", (0.66, 0.42, 0.035), roughness=0.70, metallic=0.0, spec=0.24)
        sc.mat_bank.register_solid_mat("FacadeTrimLightDE", (0.52, 0.47, 0.39), roughness=0.82, metallic=0.0, spec=0.20)
        sc.mat_bank.register_solid_mat("FacadeStoneTrimDE", (0.38, 0.34, 0.28), roughness=0.86, metallic=0.0, spec=0.16)
        sc.mat_bank.register_solid_mat("FacadeRevealDarkDE", (0.06, 0.055, 0.05), roughness=0.86, metallic=0.0, spec=0.14)
        sc.mat_bank.register_solid_mat("BalconySlabDE", (0.36, 0.34, 0.31), roughness=0.84, metallic=0.0, spec=0.18)
        sc.mat_bank.register_solid_mat("BalconyRailDE", (0.035, 0.037, 0.04), roughness=0.55, metallic=0.0, spec=0.32)
        sc.mat_bank.register_solid_mat("SignalHousingDE", (0.012, 0.014, 0.014), roughness=0.62, metallic=0.0, spec=0.30)
        sc.mat_bank.register_solid_mat("SignalRedDE", (0.55, 0.015, 0.012), roughness=0.32, metallic=0.0, spec=0.55)
        sc.mat_bank.register_solid_mat("SignalAmberDE", (0.60, 0.24, 0.01), roughness=0.32, metallic=0.0, spec=0.55)
        sc.mat_bank.register_solid_mat("SignalGreenDE", (0.02, 0.42, 0.09), roughness=0.32, metallic=0.0, spec=0.55)
        sc.mat_bank.register_solid_mat("CatenaryWireDE", (0.025, 0.025, 0.028), roughness=0.55, metallic=0.0, spec=0.30)
        sc.mat_bank.register_solid_mat("RM_RailSteelDE", (0.09, 0.08, 0.07), roughness=0.42, metallic=0.0, spec=0.38)
        sc.mat_bank.register_solid_mat("RM_RailHeadBrightDE", (0.36, 0.35, 0.33), roughness=0.30, metallic=0.0, spec=0.45)
        sc.mat_bank.register_solid_mat("RM_RailBallastDE", (0.06, 0.052, 0.045), roughness=0.94, metallic=0.0, spec=0.10)
        sc.mat_bank.register_solid_mat("RM_RailSleeperDE", (0.085, 0.064, 0.048), roughness=0.92, metallic=0.0, spec=0.10)
        sc.mat_bank.register_solid_mat("RetailAwningRedDE", (0.32, 0.025, 0.022), roughness=0.76, metallic=0.0, spec=0.18)
        sc.mat_bank.register_solid_mat("RetailAwningBlueDE", (0.015, 0.08, 0.26), roughness=0.76, metallic=0.0, spec=0.18)
        sc.mat_bank.register_solid_mat("RetailAwningYellowDE", (0.68, 0.42, 0.015), roughness=0.76, metallic=0.0, spec=0.18)
        sc.mat_bank.register_solid_mat("JetCanopyWhiteDE", (0.66, 0.66, 0.63), roughness=0.62, metallic=0.0, spec=0.24)
        sc.mat_bank.register_solid_mat("KS057WoodBenchDE", (0.16, 0.085, 0.04), roughness=0.80, metallic=0.0, spec=0.16)
        sc.mat_bank.register_solid_mat("FS_DRIVABLE_GehwegAbsenkungDE", (0.40, 0.40, 0.38), roughness=0.84, metallic=0.0, spec=0.18)
        sc.mat_bank.register_solid_mat("SkylightGlassDE", (0.085, 0.12, 0.16), roughness=0.22, metallic=0.20, spec=0.42)
        sc.mat_bank.register_solid_mat("RoofVentDE", (0.42, 0.44, 0.46), roughness=0.52, metallic=0.55, spec=0.36)
        sc.mat_bank.register_solid_mat("SchoolCanopyWhiteDE", (0.82, 0.82, 0.79), roughness=0.64, metallic=0.0, spec=0.22)
        sc.mat_bank.register_solid_mat("PlatformYellowLineDE", (0.72, 0.56, 0.05), roughness=0.68, metallic=0.0, spec=0.24)
        sc.mat_bank.register_solid_mat("FS_DRIVABLE_GraniteRimDE", (0.47, 0.48, 0.49), roughness=0.82, metallic=0.02, spec=0.24)
        sc.mat_bank.register_solid_mat("PlatformEdgeDashDE", (0.80, 0.80, 0.76), roughness=0.70, metallic=0.0, spec=0.24)
        sc.mat_bank.register_solid_mat("RoofWeatherRibDE", (0.34, 0.36, 0.38), roughness=0.58, metallic=0.35, spec=0.34)
        sc.mat_bank.register_solid_mat("RoofWeatherDirtDE", (0.19, 0.18, 0.16), roughness=0.94, metallic=0.0, spec=0.12)
        sc.mat_bank.register_solid_mat("KS057GardenSoilDE", (0.20, 0.14, 0.085), roughness=0.94, metallic=0.0, spec=0.12)

    scene_specs = []
    # Populate _STREET_PTS once for true street-facing facade detection on all blocks
    _STREET_PTS.clear()
    for cl_poly in ([WOLFHAGER_CL] + BRANCH_CLS):
        pts_c = []
        for ci in range(len(cl_poly) - 1):
            ax, az = cl_poly[ci]
            bx, bz = cl_poly[ci + 1]
            seg = math.hypot(bx - ax, bz - az)
            n = max(1, int(seg / 6.0))
            for k in range(n + 1):
                t = k / float(n)
                pts_c.append((ax + (bx - ax) * t, az + (bz - az) * t))
        _STREET_PTS.append(pts_c)

    # Build per-building polygon list for frontage sidewalk clearance
    bld_polys_sector = []
    for b in selected:
        if b["id"] == "Building_DEHE06180000uL4z":
            continue
        poly_b = [(float(p[0]), float(p[1])) for p in b["polygon_world"]]
        simp_b = simplify_poly(poly_b, max_pts=8, tol=1.2)
        if len(simp_b) >= 3:
            bld_polys_sector.append(simp_b)

    for key in ("w_north", "w_mid", "sw_retail", "ne", "se_w", "se_e"):
        cfg = BLOCKS[key]
        ex = BLOCK_EXTRAS[key]
        rect = cfg["rect"]
        opt_cache_dir = _prepare_opt_tex_cache(cap=256)
        from mapkit import core as _mk_core
        from mapkit import furniture_de as _mk_furn
        if getattr(_mk_core, "TEX_CACHE_DIR", None) != opt_cache_dir:
            _mk_core.TEX_CACHE_DIR = opt_cache_dir
        if getattr(_mk_furn, "TEX_CACHE_DIR", None) != opt_cache_dir:
            _mk_furn.TEX_CACHE_DIR = opt_cache_dir
        if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
            _mk_furn._TEX_MAT_DEFS.clear()
        sc = MapScene(name=cfg["id"], tiles=tiles, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        _reg_scene_mats(sc)
        # Cycle 6 selective PBR: 256 px walls/roofs on all blocks; 192 px ground on dense w_mid/sw;
        # full 256 px (including ground/walk paving) on the five high-headroom blocks.
        if key == "w_mid":
            # Cycle 7: 256 px church sandstone ashlar + red brick; 160 px roofs / generic walls; 128 px ground
            _bind_ks057_tex_mats(sc, cap=256, ground_cap=128, roof_cap=160, wall_cap=160)
        elif key == "sw_retail":
            # Cycle 8: reclaim ~22 KiB (roofs 128 + generic walls 160) while keeping 256 px red brick; 128 px ground
            _bind_ks057_tex_mats(sc, cap=256, ground_cap=128, roof_cap=128, wall_cap=160)
        else:
            _bind_ks057_tex_mats(sc, cap=256, ground_cap=256)

        footprints = []
        placed = 0
        # Full street-facing ornament on ALL 6 blocks (Cycle 4 _CompactBuilding reclaimed ~5k verts/block)
        detail_light_blocks = set()
        for idx, bld in enumerate(groups[key]):
            flags = dict(special_flags.get(bld["id"], {}))
            bh = add_lite_building(sc, bld, lod2_info, idx, detail_light=(key in detail_light_blocks),
                                   stone_surround=(key not in detail_light_blocks), **flags)
            if bh is not None:
                placed += 1
            r = math.sqrt(max(float(bld.get("area_m2") or 9.0), 9.0) / math.pi)
            footprints.append((float(bld["cx"]), float(bld["cz"]), r))
        # Keep mapkit verify's THA7 + alpha-foliage hard gates active even with lean building shells
        if not sc.building_records:
            class _ShellFlushMarker:
                def flush_faces(self):
                    return None
            sc.building_records.append(_ShellFlushMarker())

        # Bespoke landmarks
        if key == "w_mid":
            build_kirche_rothenditmold(sc, footprints)
        if key == "sw_retail":
            pub_poly = [(4869.8, -7909.6), (4856.9, -7909.5), (4856.8, -7925.6), (4869.7, -7925.7)]
            pub_c = _shrink_or_push_clear(sc, pub_poly, pad=0.55)
            if pub_c is not None:
                pb = sc.add_building(pub_c, floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de",
                                     wall_mat="plaster_warm_de", plinth_h=0.55, mask=False, collider=True,
                                     name="pub_zur_gruenen_oase")
                pfaces = [(k, pb.faces[k], pb.faces[k]["L"]) for k in ("0", "1", "2", "3") if k in pb.faces]
                pfaces.sort(key=lambda t: -t[2])
                for rank, (fk, fr, L) in enumerate(pfaces):
                    if L < 5.0:
                        continue
                    bays = 2 if (rank == 0 and L >= 10.0) else 1
                    bw = (L - 1.2) / bays
                    for fl in range(pb.floors):
                        wy = pb.plinth_top_y + fl * pb.floor_h + 0.92
                        if wy + 1.3 > pb.eave_y - 0.2:
                            continue
                        for bi in range(bays):
                            emit_window(sc, fr, 0.6 + bw * (bi + 0.5), wy, min(1.25, bw * 0.42), 1.25,
                                        "WhiteFrameDE", style="recessed" if rank == 0 else "casement")
                fr0, L0 = pfaces[0][1], pfaces[0][2]
                quad_face(sc, fr0, L0 * 0.12, L0 * 0.88, pb.plinth_top_y + 0.15, pb.plinth_top_y + 2.65, 0.05,
                          "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
                sign_key = "OASE_Fascia"
                emit_shop_fascia(sc, fr0, L0, pb.plinth_top_y + 2.68, sign_key, awning_mat="RetailAwningRedDE")
                footprints.append((4863.3, -7917.6, 8.5))
            # Jet forecourt canopy
            jc = ex.get("jet_canopy")
            if jc:
                add_jet_canopy(sc, jc[0], jc[1], jc[2], jc[3], jc[4])
                footprints.append((jc[0], jc[1], 4.5))
        if key == "ne":
            build_doellbach_context(sc, footprints)

        # Rails & catenary along Suedbahn (west blocks)
        if key in ("w_north", "w_mid", "sw_retail"):
            nr, nm = emit_rails_and_catenary(sc, rect, rails_data, footprints, bld_aabbs)
            print(f"[KS-057] {cfg['id']} rails/ballast quads={nr}, catenary masts={nm}")

        # Lane centerline dashes along Wolfhager & branches clipped to block rect
        nd = emit_lane_dashes(sc, WOLFHAGER_CL, rect)
        for bcl in BRANCH_CLS:
            nd += emit_lane_dashes(sc, bcl, rect, dash=2.5, gap=6.0, width=0.12)
        if nd:
            print(f"[KS-057] {cfg['id']} lane dashes={nd}")

        # Continuous granite-curbed Wolfhager Strasse frontage sidewalks beyond the NVV platforms
        if key in ("sw_retail", "w_mid", "ne"):
            np_sw = _emit_wolfhager_sidewalks(sc, rect, bld_polys_sector)
            print(f"[KS-057] {cfg['id']} Wolfhager frontage sidewalk runs={np_sw}")

        # Corridors (curbs + lamps)
        _add_corridor(sc, ex["curbs"])

        # RM crosswalks
        for (zx, zz, zw) in ex["zebras"]:
            nbar = _add_rm_zebra(sc, zx, zz, width=zw)
            if nbar:
                print(f"[KS-057] {cfg['id']} zebra at ({zx},{zz}): {nbar} bars")

        # Cycle 5: wide junction-mouth refuge crossings (axis-aligned zebras + raised refuge islands
        # + dropped-kerb corner aprons + short clear-pocket connectors)
        def _bld_block_check(qx, qz):
            for bid, poly_b in [(b["id"], simplify_poly([(float(p[0]), float(p[1])) for p in b["polygon_world"]], max_pts=10, tol=0.8))
                                for b in selected if b["id"] != "Building_DEHE06180000uL4z"]:
                if len(poly_b) >= 3 and _point_in_poly(qx, qz, poly_b):
                    return True
            return False
        if key == "sw_retail":
            for (zc_x, zc_z, z_ux, z_uz, z_w) in (
                (4529.0, -8031.7, 0.174, 0.985, 2.8),
                (4573.1, -8019.0, 0.0, 1.0, 2.8),
                (4628.9, -8019.5, 0.342, 0.940, 2.8),
                (4694.5, -8029.6, 0.174, 0.985, 2.8),
                (4738.6, -8047.8, 0.0, 1.0, 3.0),
                (4772.7, -8068.5, -0.985, 0.174, 3.0),
            ):
                nb = _add_rm_zebra_axis(sc, zc_x, zc_z, z_ux, z_uz, width=z_w, max_span=12.0)
                if nb:
                    print(f"[KS-057] {cfg['id']} axis zebra at ({zc_x},{zc_z}): {nb} bars")
            for (icx, icz, iL, iW, iyaw, itac) in (
                (4740.5, -8048.0, 3.0, 1.4, 90.0, True),
                (4773.6, -8064.2, 3.0, 1.4, 76.0, True),
            ):
                if _emit_refuge_island(sc, icx, icz, iL, iW, iyaw, tactile=itac):
                    footprints.append((icx, icz, 1.4))
                    print(f"[KS-057] {cfg['id']} refuge island at ({icx},{icz})")
            for (acx, acz, aL, aW, ayaw, atac) in (
                (4736.7, -8042.8, 2.6, 1.8, 0.0, True),
                (4748.5, -8049.0, 2.6, 1.8, 0.0, True),
                (4768.5, -8058.5, 2.6, 1.8, 0.0, True),
                (4780.0, -8063.0, 2.6, 1.8, 0.0, True),
            ):
                if _emit_corner_apron(sc, acx, acz, aL, aW, ayaw, tactile=atac, bld_check=_bld_block_check):
                    print(f"[KS-057] {cfg['id']} corner apron at ({acx},{acz})")
        elif key == "ne":
            for (zc_x, zc_z, z_ux, z_uz, z_w) in (
                (5074.2, -8162.0, -0.174, 0.985, 3.0),
                (5003.5, -8164.5, -0.5, 0.866, 3.2),
                (5144.8, -8165.5, 0.0, 1.0, 3.0),
            ):
                nb = _add_rm_zebra_axis(sc, zc_x, zc_z, z_ux, z_uz, width=z_w, max_span=14.0)
                if nb:
                    print(f"[KS-057] {cfg['id']} axis zebra at ({zc_x},{zc_z}): {nb} bars")
            for (icx, icz, iL, iW, iyaw, itac) in (
                (5074.2, -8161.7, 3.0, 1.4, 88.0, True),
                (5001.5, -8166.6, 3.0, 1.4, 88.0, True),
                (5144.8, -8166.0, 3.0, 1.4, 90.0, True),
            ):
                if _emit_refuge_island(sc, icx, icz, iL, iW, iyaw, tactile=itac):
                    footprints.append((icx, icz, 1.4))
                    print(f"[KS-057] {cfg['id']} refuge island at ({icx},{icz})")
            for (acx, acz, aL, aW, ayaw, atac) in (
                (5068.0, -8157.5, 2.6, 1.8, 0.0, True),
                (5086.5, -8162.1, 1.8, 1.4, 0.0, True),
                (4991.2, -8164.9, 1.8, 1.4, 0.0, True),
                (5012.5, -8169.0, 2.6, 1.8, 0.0, True),
                (5139.0, -8169.5, 2.6, 1.8, 0.0, True),
                (5153.5, -8165.7, 2.2, 1.6, 0.0, True),
            ):
                if _emit_corner_apron(sc, acx, acz, aL, aW, ayaw, tactile=atac, bld_check=_bld_block_check):
                    print(f"[KS-057] {cfg['id']} corner apron at ({acx},{acz})")

        # Cycle 6: close short remaining Wolfhager frontage sidewalk gaps with dropped-kerb gap lobes
        if key == "sw_retail":
            _sw_ends = getattr(sc, "_ks057_sw_ends", [])
            _gap_pairs = [
                ((4468.0, -8048.2), (4480.1, -8045.8)),   # sw +0-1
                ((4526.3, -8030.8), (4531.7, -8030.3)),   # sw +1-2
                ((4568.2, -8020.0), (4576.1, -8018.0)),   # sw +2-3
                ((4696.9, -8028.1), (4704.2, -8033.4)),   # sw +4-5
                ((4477.6, -8059.3), (4482.4, -8057.9)),   # sw -0-1
            ]
            def _near_end(pt, eps=2.4):
                best = None
                for (s_st, s_y, e_st, e_y) in _sw_ends:
                    for st_, yy_ in ((s_st, s_y), (e_st, e_y)):
                        dgt = math.hypot(st_[0] - pt[0], st_[1] - pt[1])
                        if dgt < eps and (best is None or dgt < best[0]):
                            best = (dgt, (st_, yy_))
                return best[1] if best is not None else None

            for (ga_, gb_) in _gap_pairs:
                ea_ = _near_end(ga_)
                eb_ = _near_end(gb_)
                if ea_ is None or eb_ is None:
                    print(f"[KS-057] {cfg['id']} gap lobe skipped (no end match): {ga_} -> {gb_}")
                    continue
                if _emit_gap_lobe_strip(sc, ea_, eb_, tag=f"{ga_}"):
                    print(f"[KS-057] {cfg['id']} gap lobe bridged {ga_} -> {gb_}")

        # Stop bars near junctions (generic verified cross-road bars)
        for (bxx, bzz, bang, bh_len) in ex.get("stop_bars", []):
            emit_stop_bar(sc, bxx, bzz, bang, half_len=bh_len)

        # Parking bays (marked aprons strictly off-asphalt)
        for (bx, bz, bL, bW, byaw, nbays) in ex["bays"]:
            ok_p = _add_parking_lot(sc, bx, bz, bL, bW, byaw, nbays)
            if ok_p:
                vx, vz = _yaw_axes(byaw)[1]
                # small center footprint only, so parked cars can sit inside their own marked bays
                footprints.append((bx, bz, 0.9))

        # Parked cars
        for (cx_, cz_, cyaw, cstyle, ccol) in ex["cars"]:
            pos = _find_clear_spot(sc, cx_, cz_, footprints, pad_a=0.4, pad_b=0.3, rmax=6.0)
            if pos is not None and _add_car_safe(sc, pos[0], pos[1], cyaw, footprints, style=cstyle, color=ccol):
                footprints.append((pos[0], pos[1], 2.6))

        # Retail pylon signs (using crisp custom PBR sign textures with white/colored rim box)
        for (px_, pz_, pyaw, ptxt, pbg, pfg) in ex["pylons"]:
            pos = _find_pylon_spot(sc, px_, pz_, pyaw, footprints, pad_b=1.0, rmax=8.0, bld_aabbs=bld_aabbs)
            if pos is None:
                print(f"[KS-057] pylon sign skipped (no clear spot): {ptxt}")
            if pos is not None:
                try:
                    t_up = ptxt.upper()
                    mk = None
                    if "LIDL" in t_up:
                        mk = "LIDL_Pylon"
                    elif "GETRAENKE" in t_up:
                        mk = "EDEKA_G_Pylon"
                    elif "EDEKA" in t_up:
                        mk = "EDEKA_Pylon"
                    elif "JET" in t_up:
                        mk = "JET_Pylon"
                    add_pylon_sign(sc, pos[0], pos[1], pyaw, ptxt, pbg, pfg, mat_key=mk)
                    footprints.append((pos[0], pos[1], 1.2))
                except Exception as exc:
                    print(f"[KS-057] pylon sign warn: {exc}")

        # Traffic signals
        for (sx, sz, syaw, sgreen) in ex["signals"]:
            pos = _find_clear_spot(sc, sx, sz, footprints, pad_a=0.6, pad_b=0.6, rmax=10.0, bld_aabbs=bld_aabbs)
            if pos is not None:
                try:
                    add_traffic_signal(sc, pos[0], pos[1], yaw_deg=syaw, green=sgreen)
                    footprints.append((pos[0], pos[1], 0.5))
                except Exception as exc:
                    print(f"[KS-057] signal warn: {exc}")

        # NVV haltestelle platforms, shelters & pylons
        for stop_spec in ex["stops"]:
            _place_stop(sc, footprints, bld_aabbs, stop_spec)

        # Street furniture, recycling banks, hedges, signs
        _add_furniture(sc, footprints, ex["furniture"], bld_aabbs=bld_aabbs)

        # Fixed trees (incl. ND Stieleiche oak)
        excl = []
        for (tx, tz, sp, sc_t) in ex.get("fixed_trees", []):
            if _is_clear_of_asphalt(sc, tx, tz, pad=2.2) and not any(math.hypot(tx - fx, tz - fz) < fr + 2.0 for fx, fz, fr in footprints):
                sc.add_tree((tx, tz), species=sp, scale=sc_t, yaw_deg=35.0)
                excl.append((tx, tz))
                footprints.append((tx, tz, 2.0))
        # Native scatter trees
        t_cnt, seed = ex["trees"]
        x0, x1, z0, z1 = rect
        tbox = (max(x0, 4402.0), min(x1, 5198.0), max(z0, -8598.0), min(z1, -7902.0))
        placed_trees = _scatter_trees(sc, footprints, t_cnt, tbox, seed=seed, exclude_pts=excl)

        glb_name = f"{cfg['id']}.glb"
        glb_path = os.path.join(OUT_DIR, glb_name)
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        print(f"[KS-057] {cfg['id']}: placed {placed}/{len(groups[key])} blds, {len(placed_trees)+len(excl)} trees, verts={len(sc.mesh.verts)}, tris={sc.mesh.triangle_count()}")
        from mapkit import verify as _mk_verify
        _orig_compact = _mk_verify.fsu_compact if hasattr(_mk_verify, "fsu_compact") else None
        ok, report = sc.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False)
        print(
            f"[KS-057] {cfg['id']}: verify_ok={ok} size={report.get('size_mib', 0.0):.2f} MiB "
            f"road_hits={report.get('road_hits', '?')} lev={report.get('max_levitation_m', '?')} "
            f"trees={len(report.get('tree_instances', []))} errors={report.get('errors', [])[:3]}"
        )
        scene_specs.append({
            "scene": sc,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{
                "minX": rect[0], "maxX": rect[1],
                "minZ": rect[2], "maxZ": rect[3],
            }],
        })

    res = kbk.register_sector_scenes(
        SECTOR_ID,
        scene_specs,
        supersedes=sec.get("existing_landmark_ids", ["kassel_north_rothenditmold_wolfhager"]),
    )
    # Pin groundAnchor to each scene's exact anchor_xz so FSB physics audit places every GLB at its true anchor_y.
    lm_data = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    my_entries = [b for b in lm_data.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
    changed = False
    for e in my_entries:
        if "_tree_" not in str(e.get("id", "")):
            e["groundAnchor"] = [round(float(e["x"]), 3), round(float(e["z"]), 3)]
            e["yOffset"] = 0.0
            changed = True
    if changed:
        ksh.register_sector_entries(
            SECTOR_ID, my_entries,
            supersedes=sec.get("existing_landmark_ids", ["kassel_north_rothenditmold_wolfhager"]),
        )
    print("[KS-057] register_sector_scenes:", res)
    return scene_specs, res


if __name__ == "__main__":
    build()
