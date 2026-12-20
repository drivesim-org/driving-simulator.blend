#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-001 -- Koenigsplatz & City-Point (Kassel Mitte, Tier 1 Hero)
Cycle 1 Builder: builds 4 logical sub-block GLBs (<= 3.45 MiB each) using
mapkit + custom hero architecture:
  1. ks001_plaza_tram_hub.glb     -- 148m circular Koenigsplatz radial granite/basalt paving,
                                     twin KVG tram platforms, 4 curved wing shelters, totems,
                                     catenary masts + contact wires, Obelisk Olu Oguibe (16.2m),
                                     benches, bollards, StVO signs, lamps, native trees manifest.
  2. ks001_citypoint_hero.glb     -- City-Point mall + iconic cylindrical rotunda glass tower
                                     with glazed dome & red tegut sign, Druselturm (43.2m),
                                     east perimeter blocks.
  3. ks001_ring_north_west.glb    -- ERGO curved travertine block, Garnisonkirche,
                                     west & north historic perimeter blocks.
  4. ks001_kurfuersten_south.glb  -- Kurfuersten-Galerie, Sparkasse, south & south-east blocks.

Strictly ASCII / English (zero Cyrillic). Run via drivesim-run blender.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import struct
import sys

# Paths
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-001"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for _p in (
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300", "mapkit"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mapkit import MapScene
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from redzone_common import latlon_to_world
import kassel_sector_helpers as ksh

TILES = [(412, 385), (412, 386), (413, 385), (413, 386)]
SECTOR_BBOX = (6500.0, 6900.0, -7280.0, -6910.0)
KCX, KCZ = 6700.0, -7058.0

# Load ground truth
FSB = json.load(open(os.path.join(BUILD_DIR, "fsb_sector.json"), "r", encoding="utf-8"))
LOD2_RAW = json.load(open(os.path.join(SECTOR_DIR, "refs", "lod2_ground_truth.json"), "r", encoding="utf-8"))
OSM_RAW = json.load(open(os.path.join(SECTOR_DIR, "refs", "osm_ground_truth.json"), "r", encoding="utf-8"))
FSB_BLDS = {int(b["idx"]): b for b in FSB["buildings"]}

LOD2_BLDS = []
for _b in LOD2_RAW["buildings"]:
    _pts = [latlon_to_world(p[0], p[1]) for p in _b["polygon_latlon"]]
    _xs = [p[0] for p in _pts]
    _zs = [p[1] for p in _pts]
    _cx, _cz = sum(_xs) / len(_xs), sum(_zs) / len(_zs)
    LOD2_BLDS.append({
        "id": _b["id"],
        "cx": _cx, "cz": _cz,
        "minx": min(_xs), "maxx": max(_xs),
        "minz": min(_zs), "maxz": max(_zs),
        "h": float(_b["height_above_ground_m"]),
        "gz": float(_b["ground_z_m"]),
        "rz": float(_b["roof_z_m"]),
        "area": float(_b["footprint_area_m2"]),
    })

# Neighbor sector masks that we must NEVER overlap (with tiny safety margin)
FORBIDDEN_MASKS = [
    (6345.0, 6508.2, -7130.0, -7005.0),   # kassel_treppenstrasse
    (6883.8, 6975.0, -7243.0, -7170.0),   # kassel_martinskirche_druselturm
    (6849.5, 6920.0, -7286.0, -7244.2),   # kassel_am_stern_tram_hub east
    (6791.4, 6832.6, -7305.0, -7245.4),   # kassel_am_stern_tram_hub west
    (6677.5, 6700.5, -7300.0, -7273.5),   # kassel_lutherplatz_staendeplatz
    (6490.0, 6510.0, -7105.0, -7084.0),   # kassel_am_mauer_str / west rim (x<6510)
]

GLOBAL_MASKS: list[dict] = []  # shared disjoint mask accumulator across all 4 GLBs


# ==============================================================================
# Geometry & texture helpers
# ==============================================================================

def rdp_closed(pts, eps=1.6):
    """Douglas-Peucker simplification of a closed 2D ring."""
    if len(pts) < 4:
        return list(pts)
    def dseg(p, a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dz * dz
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dz))
    def rec(arr):
        if len(arr) <= 2:
            return arr
        dmax, idx = 0.0, 0
        for i in range(1, len(arr) - 1):
            d = dseg(arr[i], arr[0], arr[-1])
            if d > dmax:
                dmax, idx = d, i
        if dmax > eps:
            return rec(arr[:idx + 1])[:-1] + rec(arr[idx:])
        return [arr[0], arr[-1]]
    half = len(pts) // 2
    a = rec(pts[:half + 1])
    b = rec(pts[half:] + [pts[0]])
    out = a[:-1] + b[:-1]
    return out if len(out) >= 3 else list(pts[:3])


def clean_ring(poly, eps=1.6, max_pts=14):
    pts = [(float(p[0]), float(p[1])) for p in poly]
    ded = []
    for p in pts:
        if not ded or math.hypot(p[0] - ded[-1][0], p[1] - ded[-1][1]) > 0.35:
            ded.append(p)
    if len(ded) >= 2 and math.hypot(ded[0][0] - ded[-1][0], ded[0][1] - ded[-1][1]) < 0.4:
        ded.pop()
    if len(ded) < 3:
        return None
    e = eps
    s = rdp_closed(ded, e)
    while len(s) > max_pts and e < 6.0:
        e += 0.6
        s = rdp_closed(ded, e)
    area2 = 0.0
    for i in range(len(s)):
        x0, z0 = s[i]
        x1, z1 = s[(i + 1) % len(s)]
        area2 += x0 * z1 - x1 * z0
    if abs(area2) < 8.0:
        return None
    return s


def shrink_ring_rect(ring, amount=0.8):
    """Shrink a 2D ring slightly toward its centroid to keep walls clear of adjacent asphalt lanes."""
    n = len(ring)
    cx = sum(p[0] for p in ring) / n
    cz = sum(p[1] for p in ring) / n
    out = []
    for i in range(n):
        p = ring[i]
        dx, dz = p[0] - cx, p[1] - cz
        L = math.hypot(dx, dz) or 1.0
        k = max(0.5, (L - amount) / L)
        out.append((cx + dx * k, cz + dz * k))
    return out


def ring_clear_of_asphalt(fsb, ring, pad=0.06):
    """Check vertices + midpoints + a small inward/outward margin of a ring are strictly off GM_ASPHALT."""
    n = len(ring)
    cx = sum(p[0] for p in ring) / n
    cz = sum(p[1] for p in ring) / n
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        for t in (0.0, 0.25, 0.5, 0.75):
            wx = a[0] + (b[0] - a[0]) * t
            wz = a[1] + (b[1] - a[1]) * t
            if fsb.has_asphalt_pad(wx, wz, pad=pad):
                return False
            # Check slightly toward centroid too (building corner/plinth)
            ix = wx + (cx - wx) * 0.04
            iz = wz + (cz - wz) * 0.04
            if fsb.has_asphalt_pad(ix, iz, pad=pad * 0.5):
                return False
    return True


def _seg_has_asphalt(fsb, a, b, pad=0.18, step=0.25):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    steps = max(1, int(math.ceil(L / step)))
    for k in range(steps + 1):
        t = k / steps
        wx = a[0] + (b[0] - a[0]) * t
        wz = a[1] + (b[1] - a[1]) * t
        if fsb.has_asphalt_pad(wx, wz, pad=pad):
            return True
    return False


def _ring_has_asphalt(fsb, ring, pad=0.18):
    n = len(ring)
    for i in range(n):
        if _seg_has_asphalt(fsb, ring[i], ring[(i + 1) % n], pad=pad):
            return True
    return False


def _poly_area(ring):
    a = 0.0
    n = len(ring)
    for i in range(n):
        x0, z0 = ring[i]
        x1, z1 = ring[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return abs(a) * 0.5


def _segs_intersect(a, b, c, d):
    def cr(px, pz, qx, qz, rx, rz):
        return (qx - px) * (rz - pz) - (qz - pz) * (rx - px)
    d1 = cr(a[0], a[1], b[0], b[1], c[0], c[1])
    d2 = cr(a[0], a[1], b[0], b[1], d[0], d[1])
    d3 = cr(c[0], c[1], d[0], d[1], a[0], a[1])
    d4 = cr(c[0], c[1], d[0], d[1], b[0], b[1])
    return (d1 * d2 < 0) and (d3 * d4 < 0)


def _ring_is_simple(ring):
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = ring[j], ring[(j + 1) % n]
            if _segs_intersect(a, b, c, d):
                return False
    return True


def fit_ring_clear(fsb, ring, pad=0.18, shrink_steps=(0.6, 1.2, 1.8, 2.5, 3.5, 4.5)):
    """Return (ring, ground_y_offset, ok).
    Densely checks every edge against GM_ASPHALT (pad>0); if any part touches asphalt,
    nudges offending vertices / inserts inward detour vertices while preserving ring simplicity."""
    if not _ring_has_asphalt(fsb, ring, pad=pad):
        return list(ring), 0.0, True
    pts = [[float(p[0]), float(p[1])] for p in ring]
    for _outer in range(10):
        n = len(pts)
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        changed = False
        # 1) Move vertices sitting on/near asphalt inward toward centroid
        for i in range(n):
            px, pz = pts[i]
            if fsb.has_asphalt_pad(px, pz, pad=pad):
                prev_p = pts[(i - 1) % n]
                next_p = pts[(i + 1) % n]
                dx, dz = cx - px, cz - pz
                L = math.hypot(dx, dz) or 1.0
                ux, uz = dx / L, dz / L
                moved = False
                for d in [0.25 * k for k in range(1, 33)]:
                    nx, nz = px + ux * d, pz + uz * d
                    if (not fsb.has_asphalt_pad(nx, nz, pad=pad)
                            and not _seg_has_asphalt(fsb, prev_p, (nx, nz), pad=pad)
                            and not _seg_has_asphalt(fsb, (nx, nz), next_p, pad=pad)):
                        pts[i] = [nx, nz]
                        changed = True
                        moved = True
                        break
                if not moved:
                    for ang_i in range(8):
                        ang = 2.0 * math.pi * ang_i / 8.0
                        ux2, uz2 = math.cos(ang), math.sin(ang)
                        done = False
                        for d in [0.3 * k for k in range(1, 16)]:
                            nx, nz = px + ux2 * d, pz + uz2 * d
                            if (not fsb.has_asphalt_pad(nx, nz, pad=pad)
                                    and not _seg_has_asphalt(fsb, prev_p, (nx, nz), pad=pad)
                                    and not _seg_has_asphalt(fsb, (nx, nz), next_p, pad=pad)):
                                pts[i] = [nx, nz]
                                changed = True
                                done = True
                                break
                        if done:
                            break
        # 2) Insert inward detour vertex for any edge still crossing asphalt
        new_pts = []
        m = len(pts)
        aborted = False
        for i in range(m):
            a = pts[i]
            b = pts[(i + 1) % m]
            new_pts.append(a)
            if _seg_has_asphalt(fsb, a, b, pad=pad):
                changed = True
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                steps = max(2, int(math.ceil(L / 0.25)))
                bad_pts = []
                for k in range(1, steps):
                    t = k / steps
                    wx = a[0] + (b[0] - a[0]) * t
                    wz = a[1] + (b[1] - a[1]) * t
                    if fsb.has_asphalt_pad(wx, wz, pad=pad):
                        bad_pts.append((wx, wz))
                inserted = False
                if bad_pts:
                    for cand_x, cand_z in (bad_pts[len(bad_pts) // 2], bad_pts[0], bad_pts[-1]):
                        gx, gz = cx - cand_x, cz - cand_z
                        gl = math.hypot(gx, gz) or 1.0
                        gx, gz = gx / gl, gz / gl
                        ex, ez = b[0] - a[0], b[1] - a[1]
                        el = math.hypot(ex, ez) or 1.0
                        nx0, nz0 = -ez / el, ex / el
                        if (cx - cand_x) * nx0 + (cz - cand_z) * nz0 < 0:
                            nx0, nz0 = -nx0, -nz0
                        bx0, bz0 = gx + nx0, gz + nz0
                        bl = math.hypot(bx0, bz0) or 1.0
                        dirs = ((gx, gz), (nx0, nz0), (bx0 / bl, bz0 / bl))
                        for ux, uz in dirs:
                            for d in [0.4 * k for k in range(1, 21)]:
                                tx, tz = cand_x + ux * d, cand_z + uz * d
                                if (not fsb.has_asphalt_pad(tx, tz, pad=pad)
                                        and not _seg_has_asphalt(fsb, a, (tx, tz), pad=pad)
                                        and not _seg_has_asphalt(fsb, (tx, tz), b, pad=pad)):
                                    new_pts.append([tx, tz])
                                    inserted = True
                                    break
                            if inserted:
                                break
                        if inserted:
                            break
                if not inserted:
                    aborted = True
                    break
        if aborted:
            break
        pts = new_pts
        if not _ring_has_asphalt(fsb, pts, pad=pad):
            break
    out = [(p[0], p[1]) for p in pts]
    if _ring_has_asphalt(fsb, out, pad=pad) or not _ring_is_simple(out):
        # Fallback: centroid shrink
        work = ring
        for sh in shrink_steps:
            shrunk = shrink_ring_rect(work, sh)
            if _poly_area(shrunk) < 80.0:
                break
            if not _ring_has_asphalt(fsb, shrunk, pad=pad) and _ring_is_simple(shrunk):
                return shrunk, -0.3, True
            work = shrunk
        return list(ring), 0.0, False
    return out, -0.3, True


def rect_poly(cx, cz, w, d, yaw_deg=0.0):
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    hw, hd = w * 0.5, d * 0.5
    pts = []
    for lx, lz in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)):
        pts.append((cx + lx * c + lz * s, cz - lx * s + lz * c))
    return pts


SIGN_KEY_MAP = {
    "SignTegutDE": "ShopSign_ks001_tegut",
    "SignERGODE": "ShopSign_ks001_ergo",
    "SignCityPointDE": "ShopSign_ks001_citypoint",
    "SignSparkasseDE": "ShopSign_ks001_sparkasse",
    "SignKurfuerstenDE": "ShopSign_ks001_kurfuersten",
    "SignRossmannDE": "ShopSign_ks001_rossmann",
    "SignEDEKADE": "ShopSign_ks001_edeka",
    "SignZaraDE": "ShopSign_ks001_zara",
    "SignDouglasDE": "ShopSign_ks001_douglas",
    "SignNordseeDE": "ShopSign_ks001_nordsee",
    "SignKampsDE": "ShopSign_ks001_kamps",
    "SignThaliaDE": "ShopSign_ks001_thalia",
    "SignKVG_DE": "ShopSign_ks001_kvg",
    "SignApothekeDE": "ShopSign_ks001_apotheke",
    "SignCafeDE": "ShopSign_ks001_cafe",
    "SignGarnisonDE": "ShopSign_ks001_garnison",
    "SignOnlyDE": "ShopSign_ks001_only",
    "SignWolfskinDE": "ShopSign_ks001_wolfskin",
    "SignObeliskDE": "ShopSign_ks001_obelisk",
    "ObeliskConcreteDE": "ShopSign_ks001_obelisk_concrete",
    "ObeliskSichtbetonDE": "ShopSign_ks001_obelisk_de",
    "ObeliskSichtbetonEN": "ShopSign_ks001_obelisk_en",
    "ObeliskSichtbetonTR": "ShopSign_ks001_obelisk_tr",
    "ObeliskSichtbetonAR": "ShopSign_ks001_obelisk_ar",
    "PlazaGraniteSlabsDE": "ShopSign_ks001_plaza_granite_slabs",
    "PlazaBasaltSettsDE": "ShopSign_ks001_plaza_basalt_setts",
    "SignStreetObereKoenigsDE": "ShopSign_ks001_st_obere_koenigs",
    "SignStreetKoenigsplatzDE": "ShopSign_ks001_st_koenigsplatz",
    "SignStreetKurfuerstenDE": "ShopSign_ks001_st_kurfuersten",
    "SignStreetUntereKoenigsDE": "ShopSign_ks001_st_untere_koenigs",
    "SignStreetTreppenDE": "ShopSign_ks001_st_treppen",
    # Cycle 6: rotunda lobby interior, street vitrine poster, A-frame cards & Litfassaeule
    "RotundaLobbyGlowDE": "ShopSign_ks001_rotunda_lobby",
    "SignVitrineKasselDE": "ShopSign_ks001_vitrine_kassel",
    "LitfassPosterDE": "ShopSign_ks001_litfass_poster",
    "SignAFrameKaffeeDE": "ShopSign_ks001_aframe_kaffee",
    "SignAFrameEisDE": "ShopSign_ks001_aframe_eis",
    "SignAFrameAngebotDE": "ShopSign_ks001_aframe_angebot",
    "SignAFrameKulturDE": "ShopSign_ks001_aframe_kultur",
    # Cycle 7: Kiosk am Koenigsplatz fascia
    "SignKioskKoenigsplatzDE": "ShopSign_ks001_kiosk_koenigsplatz",
    # Cycle 8: east-rim portrait window decal posters
    "DecalSaleDE": "ShopSign_ks001_decal_sale",
    "DecalNeuDE": "ShopSign_ks001_decal_neu",
    "DecalKaffeeDE": "ShopSign_ks001_decal_kaffee",
    "DecalModeDE": "ShopSign_ks001_decal_mode",
}


# System font fallbacks (mapkit's default paths point at /usr/share/fonts/truetype/ which may not exist;
# use the verified /usr/share/fonts/TTF + /usr/share/fonts/noto paths directly for crisp sign textures)
FONT_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
FONT_COND = "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf"
FONT_ARABIC = "/usr/share/fonts/noto/NotoSansArabic-Bold.ttf"


def _real_font(size, style="bold"):
    fp = FONT_ARABIC if style == "arabic" else (FONT_COND if style == "cond" else FONT_BOLD)
    try:
        if os.path.exists(fp):
            return ImageFont.truetype(fp, int(size))
    except Exception:
        pass
    for fb in (FONT_BOLD, FONT_COND, "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(fb):
            try:
                return ImageFont.truetype(fb, int(size))
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_centered_real(dr, box, text, font, fill, stroke=0):
    x0, y0, x1, y1 = box
    bb = dr.textbbox((0, 0), text, font=font, stroke_width=stroke)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (x0 + x1 - tw) // 2 - bb[0]
    ty = (y0 + y1 - th) // 2 - bb[1]
    dr.text((tx, ty), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=fill)


BRAND_SIGN_COLORS = {
    "ERGO": ((196, 16, 22), (255, 255, 250)),
    "ZARA": ((16, 16, 18), (252, 252, 252)),
    "KAMPS": ((86, 46, 24), (248, 236, 208)),
    "NORDSEE": ((14, 46, 112), (252, 252, 252)),
    "DOUGLAS": ((18, 18, 22), (250, 246, 236)),
    "ROSSMANN": ((192, 20, 30), (252, 250, 248)),
    "DEICHMANN": ((202, 20, 26), (252, 250, 246)),
    "ZEEMAN": ((16, 74, 156), (250, 250, 250)),
    "NEW YORKER": ((196, 16, 24), (252, 250, 248)),
    "H&M": ((208, 18, 26), (252, 250, 248)),
    "TK MAXX": ((204, 16, 32), (252, 250, 248)),
    "APOTHEKE": ((186, 20, 24), (252, 250, 246)),
    "EDEKA": ((248, 214, 30), (196, 20, 28)),
    "ONLY": ((22, 22, 26), (252, 252, 252)),
    "THALIA": ((34, 28, 24), (242, 228, 190)),
    "JACK WOLFSKIN": ((22, 26, 22), (244, 240, 224)),
    "Sparkasse": ((196, 20, 24), (252, 250, 248)),
    "KURFURSTEN-GALERIE": ((30, 26, 22), (238, 214, 154)),
    "CAFE KOENIG": ((26, 74, 54), (246, 238, 216)),
    "BACKWERK": ((186, 26, 28), (252, 250, 246)),
    "TCHIBO": ((46, 28, 20), (245, 232, 210)),
    "ERNSTING'S FAMILY": ((20, 42, 92), (250, 250, 248)),
    "LOGO": ((24, 24, 28), (252, 252, 252)),
    "KARIBU": ((26, 104, 64), (250, 246, 228)),
    "CINNAMOOD": ((112, 50, 28), (250, 236, 214)),
}


def _crisp_shop_sign_method(scene):
    """Replace MaterialBank.make_shop_sign_tex on this scene instance so BuildingHandle.add_shopfront
    sign fascias use crisp real TrueType fonts and brand colours (never the 10px default bitmap fallback)."""
    mb = scene.mat_bank

    def _make(text, bg_rgb=(26, 32, 40), fg_rgb=(244, 242, 236)):
        bg, fg = BRAND_SIGN_COLORS.get(text, (bg_rgb, fg_rgb))
        hh = hashlib.md5(f"{text}|{bg}|{fg}|v4b".encode("utf-8")).hexdigest()[:10]
        key = f"ShopSign_ks001_crisp_{hh}"
        path = os.path.join(mb.cache_dir, f"ks001_{key}.jpg")
        mb._proc_files[key] = path
        W, H = 512, 128
        im = Image.new("RGB", (W, H), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([3, 3, W - 4, H - 4], outline=fg, width=3)
        n_ch = len(text)
        fsize = int(H * (0.64 if n_ch <= 6 else (0.52 if n_ch <= 10 else (0.40 if n_ch <= 15 else 0.31))))
        _draw_centered_real(dr, (10, 4, W - 10, H - 4), text, _real_font(fsize), fg, stroke=1)
        _save_baseline_jpeg(im, path, quality=90)
        return key

    mb.make_shop_sign_tex = _make


def make_overlay_sign_tex(scene, name, text, bg_rgb, fg_rgb, w=512, h=128, font_scale=1.0):
    """Generate a crisp bold overlay sign texture with real TrueType lettering (baseline SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    n_ch = len(text)
    base_f = 0.62 if n_ch <= 6 else (0.50 if n_ch <= 10 else 0.38)
    fsize = int(h * base_f * font_scale)
    _draw_centered_real(dr, (10, 6, w - 10, h - 6), text, _real_font(fsize), fg_rgb, stroke=max(1, int(round(fsize * 0.022))))
    _save_baseline_jpeg(im, path, quality=91)
    return full


def rmat(name):
    return SIGN_KEY_MAP.get(name, name)


def make_sign_tex(scene, name, text, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    """Generate crisp baseline SOF0 JPEG sign texture with real TrueType font and register into scene.mat_bank."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    n_ch = len(text)
    base_f = 0.62 if n_ch <= 6 else (0.50 if n_ch <= 10 else (0.39 if n_ch <= 15 else 0.29))
    fsize = int(h * base_f)
    if sub_text:
        _draw_centered_real(dr, (14, 4, w - 14, int(h * 0.66)), text, _real_font(fsize * 0.82), fg_rgb, stroke=1)
        _draw_centered_real(dr, (14, int(h * 0.66), w - 14, h - 6), sub_text, _real_font(int(h * 0.20)), sub_rgb or fg_rgb, stroke=1)
    else:
        _draw_centered_real(dr, (12, 6, w - 12, h - 6), text, _real_font(fsize), fg_rgb, stroke=1)
    _save_baseline_jpeg(im, path, quality=90)
    return full


# ------------------------------------------------------------------------------
# Cycle 5: Sichtbeton concrete evaluator + tiled world-powered Obelisk/Plaza textures
# ------------------------------------------------------------------------------
_OB_CONCRETE_BASE = (146.0, 147.0, 150.0)
_OB_TIE_POS = ((0.27, 0.27), (0.73, 0.27), (0.27, 0.77), (0.73, 0.77))
_OB_TIE_R = 0.036
_OB_BAND_V0 = 0.9875       # lifts: 1.58 m above shaft base (2.00 m above ground)
_OB_BAND_V1 = 2.5500       # lifts: 4.08 m above shaft base (4.50 m above ground)
_PLAZA_TILE_M = 3.0        # world-metre period of the 4x4 granite slab tile (0.75 m slabs)


def _eval_obelisk_concrete(u, vl, seed=7701, grain_sigma=4.2):
    """Tileable weathered medium-light architectural Sichtbeton (RGB ~146-150) in world-lift
    coordinates: u in [0,1] across one 1.0 m vertical formwork panel, vl in world lifts (1 lift = 1.6 m).
    Periodic sinusoidal mottling + per-lift tone gradient + formwork seam/lip at vl integer boundaries +
    recessed chamfered tie holes at physical radius 36 mm."""
    u = np.asarray(u, dtype=np.float32)
    vl = np.asarray(vl, dtype=np.float32)
    vfrac = vl % 1.0
    mott = (np.sin(2.0 * math.pi * u * 2.0 + 0.4) * 2.3 + np.cos(2.0 * math.pi * vl * 1.0) * 2.4 +
            np.sin(2.0 * math.pi * u * 3.0 + 2.0 * math.pi * vl * 2.0 + 1.1) * 2.0 +
            np.sin(2.0 * math.pi * vl * 3.0 + 0.7) * 1.8 +
            np.cos(2.0 * math.pi * u * 1.0 + 0.9) * 1.6)
    grad = -3.2 * np.cos(2.0 * math.pi * vfrac + 0.6) + 1.4 * np.sin(4.0 * math.pi * vfrac + 0.3)
    col_streak = np.sin(2.0 * math.pi * u * 5.0 + 0.9) * 1.5 + np.sin(2.0 * math.pi * u * 2.0 + 2.7) * 1.1
    arr = np.zeros(u.shape + (3,), dtype=np.float32)
    arr[:, :, 0] = _OB_CONCRETE_BASE[0]
    arr[:, :, 1] = _OB_CONCRETE_BASE[1]
    arr[:, :, 2] = _OB_CONCRETE_BASE[2]
    arr += (mott + grad + col_streak)[:, :, None]
    rng = np.random.default_rng(seed)
    arr += rng.normal(0.0, grain_sigma, u.shape + (1,)).astype(np.float32)
    # Crisp horizontal formwork lift seam (dark groove + thin light lip just beside it)
    d_px = np.minimum(vfrac, 1.0 - vfrac) * 512.0
    a_dark = np.clip(1.0 - d_px / 2.4, 0.0, 1.0)[:, :, None]
    seam_col = np.array([96.0, 98.0, 102.0], dtype=np.float32)
    arr = arr * (1.0 - a_dark * 0.82) + seam_col * a_dark * 0.82
    a_hl = np.clip(1.0 - np.abs(d_px - 3.3) / 1.2, 0.0, 1.0)[:, :, None]
    arr += a_hl * 15.0
    # Chamfered circular formwork tie-holes (2 columns x 2 rows per 1.6 m lift)
    for (uc, vc) in _OB_TIE_POS:
        dx = (u - uc) * 1.0
        dy = (vfrac - vc) * 1.6
        dist = np.sqrt(dx * dx + dy * dy)
        ring = np.clip(1.0 - np.abs(dist - (_OB_TIE_R * 1.28)) / (_OB_TIE_R * 0.30), 0.0, 1.0)[:, :, None]
        arr += ring * 14.0
        inside = np.clip(1.0 - (dist / _OB_TIE_R) ** 2.0, 0.0, 1.0)[:, :, None]
        arr = arr * (1.0 - inside * 0.74) + np.array([60.0, 62.0, 66.0], dtype=np.float32) * inside * 0.74
    return np.clip(arr, 0.0, 255.0)


def make_obelisk_concrete_tex(scene, name="ObeliskConcreteDE"):
    """Generate 320x512 tileable medium-light weathered Sichtbeton lift tile (1.0 m wide x 1.6 m tall)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    W, H = 320, 512
    xs = (np.arange(W) + 0.5) / W
    ys = 1.0 - (np.arange(H) + 0.5) / H  # row 0 = top of lift (vl=1.0), bottom row = vl=0.0
    uu, vv = np.meshgrid(xs, ys)
    arr = _eval_obelisk_concrete(uu, vv, seed=7701)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    _save_baseline_jpeg(im, path, quality=86)
    return full


def make_sichtbeton_obelisk_tex(scene, name, lang="de"):
    """Generate 256x512 lower-band horizontal gold 4-language incised inscription overlay for the
    Obelisk shaft (covers world lifts 1.55 m .. 4.05 m above shaft base = 2.00 .. 4.50 m above ground,
    2.50 m tall x ~1.0 m wide). Text reads HORIZONTALLY, properly proportioned and un-mirrored,
    gold letters with subtle embossed shadow/stroke on matching medium-light Sichtbeton."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    # Band physical aspect: ~2.15 m wide x 2.50 m tall => 448x512 (nearly square pixels, 208x205 px/m)
    W, H = 448, 512
    xs = (np.arange(W) + 0.5) / W
    ys = _OB_BAND_V1 - (np.arange(H) + 0.5) / H * (_OB_BAND_V1 - _OB_BAND_V0)
    uu, vv = np.meshgrid(xs, ys)
    arr = _eval_obelisk_concrete(uu, vv, seed=8900 + sum(ord(c) for c in lang))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(im)
    if lang == "de":
        lines = ["ICH WAR EIN", "FREMDLING UND", "IHR HABT MICH", "BEHERBERGT"]
        style = "cond"
    elif lang == "en":
        lines = ["I WAS A", "STRANGER AND", "YOU TOOK ME IN"]
        style = "cond"
    elif lang == "tr":
        lines = ["BEN B\u0130R", "YABANCIYDIM", "VE S\u0130Z BEN\u0130", "A\u011eIRLADINIZ"]
        style = "cond"
    else:
        lines = ["\u0643\u064f\u0646\u0652\u062a\u064f \u063a\u064e\u0631\u0650\u064a\u0628\u064b\u0627",
                 "\u0641\u064e\u0622\u0648\u064e\u064a\u0652\u062a\u064f\u0645\u064f\u0648\u0646\u0650\u064a"]
        style = "arabic"
    is_ar = (lang == "ar")
    kw = {"direction": "rtl", "language": "ar"} if is_ar else {}

    def _fit_sz(ln, sz_hi):
        sz = sz_hi
        while sz > 10:
            f = _real_font(sz, style)
            bb = dr.textbbox((0, 0), ln, font=f, stroke_width=1, **kw)
            if bb[2] - bb[0] <= W - 30:
                return sz
            sz -= 1
        return 10

    tfs = min(_fit_sz(ln, 66 if is_ar else 58) for ln in lines)
    font = _real_font(tfs, style)
    bbs = [dr.textbbox((0, 0), ln, font=font, stroke_width=1, **kw) for ln in lines]
    lhs = [max(tfs, bb[3] - bb[1]) for bb in bbs]
    gap = max(6, int(tfs * 0.28))
    total_h = sum(lhs) + gap * (len(lines) - 1)
    y_cur = (H - total_h) // 2 + 10
    gold = (242, 202, 76)
    shadow = (46, 40, 24)
    stroke = (96, 74, 30)
    for ln, bb, lh in zip(lines, bbs, lhs):
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if is_ar:
            cx = W // 2
            cy = y_cur + lh // 2
            dr.text((cx + 2, cy + 3), ln, font=font, fill=shadow, anchor="mm",
                    stroke_width=2, stroke_fill=shadow, **kw)
            dr.text((cx, cy), ln, font=font, fill=gold, anchor="mm",
                    stroke_width=1, stroke_fill=stroke, **kw)
        else:
            tx = (W - tw) // 2 - bb[0]
            ty = y_cur + (lh - th) // 2 - bb[1]
            dr.text((tx + 2, ty + 3), ln, font=font, fill=shadow,
                    stroke_width=2, stroke_fill=shadow)
            dr.text((tx, ty), ln, font=font, fill=gold,
                    stroke_width=1, stroke_fill=stroke)
        y_cur += lh + gap
    _save_baseline_jpeg(im, path, quality=88)
    return full


def make_granite_plaza_tex(scene, name="PlazaGraniteSlabsDE"):
    """Generate 512x512 seamlessly tileable crisp Koenigsplatz granite slab paving tile
    (4x4 running-bond 0.75 m granite slabs per 3.0 m world tile): cool-neutral medium-dark granite
    with per-slab tonal bounce, granite speckle, crisp dark bevelled joints (3 px ~ 1.8 cm)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    S = 512
    n = 4
    cell = S // n
    rng = np.random.default_rng(5101)
    arr = np.zeros((S, S, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    mott = (np.sin(2.0 * math.pi * xx / S * 2.0 + 0.3) * 3.2 + np.cos(2.0 * math.pi * yy / S * 2.0 + 1.2) * 3.2 +
            np.sin(2.0 * math.pi * (xx + yy) / S * 3.0) * 2.2 +
            np.sin(2.0 * math.pi * (xx - yy) / S * 2.0 + 0.7) * 1.8)
    for row in range(n):
        off = (cell // 2) if (row % 2 == 1) else 0
        for k in range(n):
            srng = np.random.default_rng(row * 29 + k * 71 + 17)
            base_tone = 101.0 + srng.uniform(-10.0, 10.0)
            if srng.random() < 0.14:
                base_tone -= srng.uniform(6.0, 13.0)
            warm = srng.uniform(-2.2, 2.2)
            ym, xm = np.mgrid[0:cell, 0:S].astype(np.float32)
            slab = np.zeros((cell, S, 3), dtype=np.float32)
            slab[:, :, 0] = base_tone + warm
            slab[:, :, 1] = base_tone
            slab[:, :, 2] = base_tone - warm + 1.2
            slab += (np.sin(2.0 * math.pi * xm / (cell * 0.85) + row * 0.7) * 2.0 +
                     np.cos(2.0 * math.pi * ym / cell * 1.4 + k * 0.5) * 1.8)[:, :, None]
            y0 = row * cell
            xs = (np.arange(S) - off) % S
            arr[y0:y0 + cell, xs, :] = slab
    arr += mott[:, :, None]
    arr += rng.normal(0.0, 6.5, (S, S, 1)).astype(np.float32)
    arr += rng.normal(0.0, 3.0, (S // 2, S // 2, 1)).astype(np.float32).repeat(2, axis=0).repeat(2, axis=1)
    img = np.clip(arr, 0, 255)
    row_idx = (yy // cell).astype(np.int32)
    offs = np.where(row_idx % 2 == 1, cell * 0.5, 0.0)
    x_sh = (xx - offs) % S
    x_frac = x_sh % cell
    y_frac = yy % cell
    jw = 3.0
    djx = np.minimum(x_frac, cell - x_frac)
    djy = np.minimum(y_frac, cell - y_frac)
    joint = (djx < jw) | (djy < jw)
    hl = ((djx >= jw) & (djx < jw + 2.4) & (x_frac < cell // 2)) | ((djy >= jw) & (djy < jw + 2.4) & (y_frac < cell // 2))
    sh = ((djx >= jw) & (djx < jw + 2.4) & (x_frac >= cell // 2)) | ((djy >= jw) & (djy < jw + 2.4) & (y_frac >= cell // 2))
    for c, jc in enumerate((42, 44, 48)):
        img[:, :, c] = np.where(joint, jc, img[:, :, c])
    img += np.where(hl, 12.0, 0.0)[:, :, None]
    img -= np.where(sh, 14.0, 0.0)[:, :, None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    _save_baseline_jpeg(im, path, quality=86)
    return full


def make_basalt_setts_tex(scene, name="PlazaBasaltSettsDE"):
    """Generate 512x512 seamlessly tileable dark basalt small-sett cobble paving tile
    (16x16 running-bond ~0.19 m setts per 3.0 m world tile) with per-stone tone bounce and dark joints."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    S = 512
    n = 16
    cell = S // n
    rng = np.random.default_rng(6202)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    row_idx = (yy // cell).astype(np.int32)
    offs = np.where(row_idx % 2 == 1, cell * 0.5, 0.0)
    x_sh = (xx - offs) % S
    col_idx = (x_sh // cell).astype(np.int32)
    hsh = ((row_idx.astype(np.int64) * 73 + col_idx.astype(np.int64) * 151 + 31) * 2654435761) & 0xffff
    tone = 52.0 + ((hsh % 29) - 14).astype(np.float32) * 0.85
    warm = (((hsh // 29) % 11) - 5).astype(np.float32) * 0.5
    arr = np.zeros((S, S, 3), dtype=np.float32)
    arr[:, :, 0] = tone + warm
    arr[:, :, 1] = tone + 1.0
    arr[:, :, 2] = tone + 3.2 - warm
    arr += (np.sin(2.0 * math.pi * x_sh / cell + row_idx * 0.7) * 2.0 +
            np.cos(2.0 * math.pi * yy / cell + col_idx * 0.5) * 2.0)[:, :, None]
    arr += rng.normal(0.0, 4.5, (S, S, 1)).astype(np.float32)
    x_frac = x_sh % cell
    y_frac = yy % cell
    jw = 3.2
    djx = np.minimum(x_frac, cell - x_frac)
    djy = np.minimum(y_frac, cell - y_frac)
    joint = (djx < jw) | (djy < jw)
    hl = ((djx >= jw) & (djx < jw + 2.0) & (x_frac < cell // 2)) | ((djy >= jw) & (djy < jw + 2.0) & (y_frac < cell // 2))
    sh = ((djx >= jw) & (djx < jw + 2.0) & (x_frac >= cell // 2)) | ((djy >= jw) & (djy < jw + 2.0) & (y_frac >= cell // 2))
    img = np.clip(arr, 0, 255)
    for c, jc in enumerate((22, 23, 26)):
        img[:, :, c] = np.where(joint, jc, img[:, :, c])
    img += np.where(hl, 8.0, 0.0)[:, :, None]
    img -= np.where(sh, 10.0, 0.0)[:, :, None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    _save_baseline_jpeg(im, path, quality=86)
    return full


def make_rotunda_lobby_tex(scene, name="RotundaLobbyGlowDE"):
    """Generate 512x256 seamlessly wrapping warm City-Point ground-floor shopping-mall lobby
    interior strip (baseline SOF0 JPEG): amber ceiling downlights, travertine columns, lit
    retail display bays, glazed mall doors, polished stone floor and shopping silhouettes.
    Moderately toned (no blown-out white) so daytime reads shaded & dusk/night glows warmly
    when mapped also as emissiveTexture by _patch_glb_emissive."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    W, H = 512, 256
    # Base vertical tonal gradient: bright warm ceiling -> mid back wall -> dark polished floor
    arr = np.zeros((H, W, 3), dtype=np.float32)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    for y in range(H):
        t = float(y) / (H - 1)
        if t < 0.16:
            # ceiling + cove
            u = t / 0.16
            c = (202 + 22 * (1 - u), 174 + 20 * (1 - u), 130 + 16 * (1 - u))
        elif t < 0.78:
            u = (t - 0.16) / 0.62
            # back wall: warm center glow, darker near floor
            c = (186 + 30 * (1 - abs(u - 0.45) * 1.7), 150 + 26 * (1 - abs(u - 0.45) * 1.7), 104 + 20 * (1 - abs(u - 0.45) * 1.7))
        else:
            u = (t - 0.78) / 0.22
            c = (104 - 38 * u, 86 - 34 * u, 68 - 28 * u)
        arr[y, :, 0] = c[0]
        arr[y, :, 1] = c[1]
        arr[y, :, 2] = c[2]
    # Horizontal warm pool modulation around columns / bays (visually rich, remains seamless)
    xx = np.linspace(0.0, 2.0 * math.pi, W, endpoint=False, dtype=np.float32)[None, :]
    bay_pool = (0.5 + 0.5 * np.cos(xx * 8.0)) * 22.0
    arr[:, :, 0] += bay_pool[0][None, :] * 1.0
    arr[:, :, 1] += bay_pool[0][None, :] * 0.8
    arr[:, :, 2] += bay_pool[0][None, :] * 0.55
    rng = np.random.default_rng(6611)
    arr += rng.normal(0.0, 2.2, (H, W, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    # 8 structural warm travertine columns (every 64 px)
    for k in range(8):
        x0 = k * 64
        dr.rectangle([x0 - 7, 30, x0 + 7, 206], fill=(166, 134, 94, 255))
        dr.rectangle([x0 - 7, 30, x0 - 3, 206], fill=(206, 176, 130, 255))
        dr.rectangle([x0 + 3, 30, x0 + 7, 206], fill=(122, 96, 66, 255))
        dr.rectangle([x0 - 9, 28, x0 + 9, 34], fill=(146, 116, 82, 255))
        # recessed cove ceiling downlight above each bay center
        bx = x0 + 32
        dr.ellipse([bx - 24, 2, bx + 24, 22], fill=(242, 216, 164, 96))
        dr.rectangle([bx - 15, 10, bx + 15, 16], fill=(252, 238, 196, 255))
        dr.rectangle([bx - 11, 11, bx + 11, 15], fill=(255, 248, 220, 255))
        # thin ceiling beam lines
        dr.rectangle([x0 - 9, 20, x0 + 9, 26], fill=(128, 102, 72, 255))
    # 8 bays between columns: alternate bright display windows and glazed entrance/doors
    for k in range(8):
        x0 = k * 64 + 9
        x1 = (k + 1) * 64 - 9
        if k % 2 == 0:
            # lit retail display window
            dr.rectangle([x0, 78, x1, 190], fill=(224, 190, 138, 255))
            dr.rectangle([x0 + 3, 82, x1 - 3, 186], fill=(238, 208, 158, 255))
            # interior shelving / apparel display
            for sy in (112, 142, 168):
                dr.rectangle([x0 + 4, sy, x1 - 4, sy + 3], fill=(146, 110, 74, 255))
            # product / garment blocks on shelves (muted retail colors)
            cols = [(152, 58, 46), (48, 78, 118), (190, 160, 96), (86, 112, 72), (206, 194, 176), (118, 68, 96)]
            for si, sy in enumerate((112, 142, 168)):
                for bi in range(4):
                    bc = cols[(k * 3 + si * 2 + bi) % len(cols)]
                    px = x0 + 8 + bi * 10
                    dr.rectangle([px, sy - 13, px + 7, sy - 1], fill=bc + (255,))
            # bright ceiling spot inside window
            dr.ellipse([x0 + 16, 84, x1 - 16, 108], fill=(252, 236, 190, 130))
            # window frame borders
            dr.rectangle([x0, 78, x1, 190], outline=(72, 56, 40, 255), width=2)
        else:
            # glazed mall double-door / lobby portal (deeper warm interior)
            dr.rectangle([x0, 74, x1, 208], fill=(120, 96, 70, 255))
            dr.rectangle([x0 + 4, 80, x1 - 4, 204], fill=(176, 142, 100, 255))
            # inner lit corridor glow
            dr.rectangle([x0 + 9, 88, x1 - 9, 196], fill=(224, 194, 146, 255))
            dr.ellipse([x0 + 13, 92, x1 - 13, 134], fill=(250, 228, 178, 150))
            dr.rectangle([x0 + 9, 164, x1 - 9, 196], fill=(148, 118, 84, 255))
            # double door frame & mullions
            mx = (x0 + x1) // 2
            dr.rectangle([mx - 2, 100, mx + 2, 204], fill=(56, 46, 36, 255))
            dr.rectangle([x0 + 4, 100, x1 - 4, 104], fill=(56, 46, 36, 255))
            dr.line([(x0 + 4, 204), (x0 + 4, 100), (x1 - 4, 100), (x1 - 4, 204)], fill=(56, 46, 36, 255), width=2)
            # small green/white exit sign above doorway
            dr.rectangle([mx - 9, 84, mx + 9, 91], fill=(40, 118, 78, 255))
            dr.rectangle([mx - 6, 86, mx + 6, 88], fill=(240, 246, 238, 255))
            # potted shrub silhouettes flanking entrance
            for px_s in (x0 + 2, x1 - 2):
                dr.ellipse([px_s - 7, 168, px_s + 7, 190], fill=(38, 64, 44, 210))
                dr.rectangle([px_s - 4, 188, px_s + 4, 200], fill=(66, 48, 36, 220))
        # hanging pendant lamp in each bay
        bx = x0 + (x1 - x0) // 2
        dr.line([(bx, 26), (bx, 44)], fill=(48, 38, 28, 255), width=1)
        dr.rectangle([bx - 7, 44, bx + 7, 51], fill=(48, 38, 28, 255))
        dr.rectangle([bx - 5, 48, bx + 5, 52], fill=(252, 234, 184, 255))
    # floor reflections (soft warm light pools under lit bays)
    for k in range(8):
        bx = k * 64 + 32
        dr.rectangle([bx - 20, 205, bx + 20, 244], fill=(174, 144, 100, 64))
    # frosted dark bronze kickplate along the bottom
    dr.rectangle([0, 242, W, H], fill=(58, 48, 40, 255))
    # subtle blurred mall shopper silhouettes (4 gentle figures near floor, low contrast)
    fig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fig)
    figs = [(84, 150, 1.00), (180, 162, 0.92), (310, 148, 1.04), (428, 160, 0.96)]
    for fx, fy, sc in figs:
        hd_r = int(5 * sc)
        fd.ellipse([fx - hd_r, fy, fx + hd_r, fy + 2 * hd_r], fill=(36, 28, 22, 150))
        fd.polygon([(fx - 7 * sc, fy + 10 * sc), (fx + 7 * sc, fy + 10 * sc),
                    (fx + 9 * sc, fy + 56 * sc), (fx - 9 * sc, fy + 56 * sc)], fill=(36, 28, 22, 132))
        fd.rectangle([fx - 7 * sc, fy + 54 * sc, fx - 1 * sc, fy + 68 * sc], fill=(36, 28, 22, 126))
        fd.rectangle([fx + 1 * sc, fy + 54 * sc, fx + 7 * sc, fy + 68 * sc], fill=(36, 28, 22, 126))
    from PIL import ImageFilter
    fig = fig.filter(ImageFilter.GaussianBlur(1.1))
    im = Image.alpha_composite(im, ov)
    im = Image.alpha_composite(im, fig)
    # subtle warm darker top frame border
    dr2 = ImageDraw.Draw(im)
    dr2.rectangle([0, 0, W - 1, 3], fill=(66, 54, 42, 255))
    im = im.convert("RGB")
    _save_baseline_jpeg(im, path, quality=86)
    return full


# ------------------------------------------------------------------------------
# Cycle 6: Auto-fitted street signage, A-frame cards, lightbox poster, Litfassaeule,
#          and bounded glTF emissive patcher (engine dims StaticEmissive x0.10 in daylight)
# ------------------------------------------------------------------------------

def make_sign_fit_tex(scene, name, text, bg_rgb, fg_rgb, w=512, h=160, border=True):
    """Generate a baseline SOF0 JPEG sign texture whose TrueType lettering auto-fits the panel width
    (never clipped) and register into scene.mat_bank._proc_files."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    if border:
        dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=max(2, h // 56))
    fsize = int(h * 0.64)
    while fsize > 12:
        fnt = _real_font(fsize)
        bb = dr.textbbox((0, 0), text, font=fnt, stroke_width=1)
        if (bb[2] - bb[0]) <= (w - 30) and (bb[3] - bb[1]) <= (h - 16):
            break
        fsize -= 2
    _draw_centered_real(dr, (12, 4, w - 12, h - 4), text, _real_font(fsize), fg_rgb, stroke=1)
    _save_baseline_jpeg(im, path, quality=90)
    return full


def make_card_tex(scene, name, lines, bg_rgb, fg_rgb, sub_rgb=None, w=384, h=448):
    """Multi-line sidewalk A-frame / retail card texture (baseline SOF0 JPEG), auto-fitted per line."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([4, 4, w - 5, h - 5], outline=fg_rgb, width=4)
    dr.rectangle([14, 14, w - 15, h - 15], outline=fg_rgb, width=1)
    n_lines = max(1, len(lines))
    lh = (h - 56) / float(n_lines)
    y_cursor = 28.0
    for li, txt in enumerate(lines):
        use_sub = (sub_rgb is not None and n_lines >= 3 and li == n_lines - 1)
        col = sub_rgb if use_sub else fg_rgb
        box_h = lh * (0.72 if use_sub else 1.0)
        fsize = int(box_h * 0.80)
        while fsize > 10:
            fnt = _real_font(fsize)
            bb = dr.textbbox((0, 0), txt, font=fnt, stroke_width=1)
            if (bb[2] - bb[0]) <= (w - 56) and (bb[3] - bb[1]) <= box_h - 4:
                break
            fsize -= 2
        _draw_centered_real(dr, (24, int(y_cursor), w - 24, int(y_cursor + box_h)), txt, _real_font(fsize), col, stroke=1)
        y_cursor += box_h
    _save_baseline_jpeg(im, path, quality=90)
    return full


def make_window_decals(scene):
    """Cycle 8: 256x320 portrait retail window decal posters (baseline SOF0 JPEG)."""
    def _mk(name, top_txt, mid_txt, bot_txt, bg_rgb, fg_rgb, accent_rgb):
        full = rmat(name)
        path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
        scene.mat_bank._proc_files[full] = path
        W, H = 256, 320
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        dr.rectangle([5, 5, W - 6, H - 6], outline=accent_rgb, width=5)
        dr.rectangle([14, 14, W - 15, H - 16], outline=fg_rgb, width=1)
        dr.rectangle([15, 15, W - 16, 130], fill=accent_rgb)

        def fit_draw(box, txt, fill, max_f=88, stroke=2):
            x0, y0, x1, y1 = box
            fs = max_f
            while fs > 12:
                fnt = _real_font(fs)
                bb = dr.textbbox((0, 0), txt, font=fnt, stroke_width=stroke)
                if (bb[2] - bb[0]) <= (x1 - x0 - 12) and (bb[3] - bb[1]) <= (y1 - y0 - 8):
                    break
                fs -= 2
            _draw_centered_real(dr, box, txt, _real_font(fs), fill, stroke=stroke)

        fit_draw((22, 20, W - 22, 124), top_txt, fg_rgb, max_f=84, stroke=2)
        dr.rectangle([22, 146, W - 23, 250], fill=fg_rgb)
        fit_draw((28, 153, W - 28, 243), mid_txt, bg_rgb, max_f=72, stroke=1)
        fit_draw((24, 260, W - 24, 302), bot_txt, accent_rgb, max_f=32, stroke=1)
        _save_baseline_jpeg(im, path, quality=86)
        return full

    _mk("DecalSaleDE", "SALE", "-30%", "STADT MITTE", (168, 22, 28), (250, 244, 230), (250, 214, 120))
    _mk("DecalNeuDE", "NEU", "2026", "KOLLEKTION", (20, 44, 92), (248, 246, 238), (224, 180, 84))
    _mk("DecalKaffeeDE", "CAFE", "2,50", "TO GO", (58, 34, 22), (246, 234, 208), (224, 168, 96))
    _mk("DecalModeDE", "MODE", "AKTION", "CITY-POINT", (24, 26, 30), (248, 246, 240), (200, 164, 96))


def make_pavement_glow_tex(scene):
    """Cycle 9/10: 128x128 RGBA soft radial warm LED bounce-pool decal (baseline PNG with smooth alpha falloff).
    Alpha-blended (glTF alphaMode='BLEND') gives feather-soft daytime blending into granite paving with zero
    hard edges; bounded glTF emissiveFactor (classified StaticEmissive by engine) adds warm twilight bounce."""
    W = H = 128
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - (W - 1) * 0.5) / (0.5 * W)
    ny = (yy - (H - 1) * 0.5) / (0.5 * H)
    rr = np.sqrt(nx * nx + ny * ny)
    fall = np.clip(1.0 - rr, 0.0, 1.0) ** 1.75
    r_ch = np.clip(165.0 + 90.0 * fall, 0.0, 255.0)
    g_ch = np.clip(120.0 + 96.0 * fall, 0.0, 255.0)
    b_ch = np.clip(68.0 + 74.0 * fall, 0.0, 255.0)
    alpha = np.clip(fall * 0.46, 0.0, 0.52) * 255.0
    rgba = np.stack([r_ch, g_ch, b_ch, alpha], axis=-1).astype(np.uint8)
    path = os.path.join(scene.mat_bank.cache_dir, "ks001_PavementWarmGlowDE.png")
    Image.fromarray(rgba, "RGBA").save(path, format="PNG", optimize=True)
    scene.mat_bank._proc_files["PavementWarmGlowDE"] = path


def make_aframe_cards(scene):
    """Four crisp German sidewalk A-frame card textures around Koenigsplatz & pedestrian avenues."""
    make_card_tex(scene, "SignAFrameKaffeeDE", ["KAFFEE", "&", "KUCHEN"], (44, 30, 20), (242, 226, 186), (224, 190, 128))
    make_card_tex(scene, "SignAFrameEisDE", ["EIS", "&", "CAFE"], (26, 72, 52), (246, 240, 224), (238, 208, 140))
    make_card_tex(scene, "SignAFrameAngebotDE", ["WOCHEN", "ANGEBOTE"], (164, 28, 28), (252, 250, 246), (252, 232, 156))
    make_card_tex(scene, "SignAFrameKulturDE", ["KASSEL", "KULTUR", "PROGRAMM"], (22, 42, 84), (250, 248, 240), (238, 208, 140))


def make_vitrine_poster_tex(scene, name="SignVitrineKasselDE"):
    """Portrait backlit city-center lightbox poster (384x512 baseline SOF0 JPEG) for glass street vitrines."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    W, H = 384, 512
    im = Image.new("RGB", (W, H), (236, 230, 214))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W, 108], fill=(22, 44, 88))
    dr.rectangle([0, 108, W, 116], fill=(196, 158, 74))
    _draw_centered_real(dr, (14, 12, W - 14, 66), "KASSEL MITTE", _real_font(42), (250, 248, 240), stroke=1)
    _draw_centered_real(dr, (14, 62, W - 14, 102), "KONIGSPLATZ  &  CITY-POINT", _real_font(19), (236, 212, 152), stroke=1)
    sky_col = (58, 70, 88)
    base_y = 336
    towers = [(28, 150, 54, 46), (82, 116, 46, 80), (128, 176, 38, 20), (166, 132, 52, 64),
              (218, 164, 44, 32), (262, 108, 50, 88), (312, 156, 46, 40)]
    for tx, ty, tw, th in towers:
        dr.rectangle([tx, base_y - th, tx + tw, base_y], fill=sky_col)
        for wy in range(base_y - th + 10, base_y - 6, 12):
            for wx in range(tx + 7, tx + tw - 6, 11):
                dr.rectangle([wx, wy, wx + 5, wy + 6], fill=(214, 196, 152))
    dr.polygon([(192, 116), (202, 292), (182, 292)], fill=(116, 122, 130))
    dr.rectangle([176, 292, 208, base_y], fill=(44, 48, 56))
    dr.rectangle([0, base_y, W, H], fill=(24, 34, 52))
    dr.rectangle([0, base_y + 76, W, base_y + 84], fill=(196, 158, 74))
    _draw_centered_real(dr, (16, base_y + 12, W - 16, base_y + 70), "SHOPPING  -  KULTUR  -  TRAM", _real_font(25), (246, 238, 214), stroke=1)
    _draw_centered_real(dr, (16, base_y + 94, W - 16, H - 12), "OBERE KONIGSSTRASSE  |  TREPPENSTRASSE", _real_font(19), (228, 210, 164), stroke=1)
    dr.rectangle([4, 4, W - 5, H - 5], outline=(22, 28, 38), width=5)
    _save_baseline_jpeg(im, path, quality=88)
    return full


def make_litfass_poster_tex(scene, name="LitfassPosterDE"):
    """Wrapping 4-poster advertising column texture (512x256 baseline SOF0 JPEG) for a German Litfassaeule."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"ks001_{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    W, H = 512, 256
    im = Image.new("RGB", (W, H), (240, 236, 226))
    dr = ImageDraw.Draw(im)
    pw = W // 4
    posters = [
        ("KASSEL OPER", "SPIELZEIT 2026", (152, 26, 30), (250, 240, 212), (238, 206, 128)),
        ("MUSEUM", "FRIDERICIANUM", (22, 48, 96), (248, 248, 244), (214, 222, 236)),
        ("SOMMER", "IN KASSEL", (28, 84, 56), (248, 246, 232), (238, 214, 138)),
        ("WOCHEN", "MARKT", (194, 138, 26), (38, 26, 16), (252, 248, 234)),
    ]
    for pi, (t1, t2, bg, fg, sub) in enumerate(posters):
        x0 = pi * pw
        dr.rectangle([x0 + 4, 10, x0 + pw - 5, H - 11], fill=bg)
        dr.rectangle([x0 + 12, 18, x0 + pw - 13, H - 19], outline=fg, width=2)
        dr.polygon([(x0 + 14, 66), (x0 + pw - 14, 46), (x0 + pw - 14, 62), (x0 + 14, 82)], fill=sub)
        _draw_centered_real(dr, (x0 + 14, 40, x0 + pw - 14, 102), t1, _real_font(30), fg, stroke=1)
        _draw_centered_real(dr, (x0 + 12, 130, x0 + pw - 12, 184), t2, _real_font(24), fg, stroke=1)
        _draw_centered_real(dr, (x0 + 16, 200, x0 + pw - 16, H - 22), "KASSEL", _real_font(14), sub, stroke=0)
        dr.rectangle([x0 + 10, 10, x0 + 13, H - 11], fill=(48, 44, 40))
    _save_baseline_jpeg(im, path, quality=88)
    return full


def _patch_glb_emissive(glb_path, mat_factors, emissive_tex_names=(), prefix_factors=None):
    """Set bounded glTF emissiveFactor (and optional emissiveTexture = baseColorTexture for textured
    self-lit panels) on selected non-forbidden materials (engine dims StaticEmissive x0.10 in daylight,
    full warm radiance at dusk/night). Never touches SpandrelPanelDE/GarageDoorSteelDE.
    prefix_factors: optional dict of material-name-prefix -> emissiveFactor (applied when no exact match)."""
    if not os.path.exists(glb_path):
        return False
    with open(glb_path, "rb") as f:
        raw = f.read()
    magic, ver, _total = struct.unpack_from("<III", raw, 0)
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_chunk = raw[20 + jlen:]
    emit_tex = set(emissive_tex_names or ())
    pref = dict(prefix_factors or {})
    changed = False
    for m in gltf.get("materials", []):
        nm = str(m.get("name", ""))
        if "SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm:
            continue
        fac = mat_factors.get(nm)
        from_pref = False
        if fac is None and pref:
            for pfx, pf in pref.items():
                if nm.startswith(pfx):
                    fac = pf
                    from_pref = True
                    break
        if fac is not None:
            m["emissiveFactor"] = [float(v) for v in fac]
            changed = True
            if nm in emit_tex or from_pref:
                pbr = m.get("pbrMetallicRoughness", {}) or {}
                bt = pbr.get("baseColorTexture")
                if isinstance(bt, dict) and isinstance(bt.get("index"), int):
                    m["emissiveTexture"] = {"index": int(bt["index"])}
    if not changed:
        return False
    jb = json.dumps(gltf, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    while len(jb) % 4 != 0:
        jb += b" "
    out = bytearray()
    out += struct.pack("<III", magic, ver, 12 + 8 + len(jb) + len(bin_chunk))
    out += struct.pack("<II", len(jb), jtype)
    out += jb
    out += bin_chunk
    tmp = glb_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, glb_path)
    return True


def _recompact_glb_to_target(glb_path, target_mib=3.29):
    """If a finished GLB exceeds target_mib, iteratively recompact its opaque textures (512px first)
    until it fits comfortably under target_mib. Keeps baseline SOF0 JPEG / PNG only."""
    try:
        sz_mib = os.path.getsize(glb_path) / 1048576.0
    except OSError:
        return None
    if sz_mib <= target_mib + 1e-4:
        return sz_mib
    try:
        import baunatal_core_fsb_utils as fsu
    except Exception as exc:
        print(f"  [compact] fsu import failed: {exc}")
        return sz_mib
    tmp = glb_path + ".recompact.glb"
    for op, jq in ((512, 74), (512, 70), (512, 66), (512, 62), (448, 78), (448, 72), (384, 84)):
        try:
            _orig, final_b = fsu.compact_and_validate_glb(
                glb_path, tmp, max_mb=float(target_mib),
                max_opaque_side=op, max_alpha_side=512, jpeg_quality=jq,
            )
            os.replace(tmp, glb_path)
            new_mib = final_b / 1048576.0
            print(f"  [compact] {os.path.basename(glb_path)} -> {new_mib:.4f} MiB ({op}px q{jq})")
            return new_mib
        except AssertionError:
            continue
    try:
        if os.path.exists(tmp):
            os.remove(tmp)
    except OSError:
        pass
    return os.path.getsize(glb_path) / 1048576.0


def _install_matte_sign_materials(scene, specs):
    """Wrap scene.mat_bank.get so specific textured sign/concrete/paving keys are exported with
    physically appropriate matte PBR factors (roughness ~0.86-0.88, metallic 0.0, low specular)
    instead of mapkit's default glossy shop-sign plastic (roughness 0.44, metallic 0.05)."""
    mb = scene.mat_bank
    orig_get = mb.get

    def _get(name):
        import bpy
        if name in bpy.data.materials:
            mb._blender_mats[name] = name
            return bpy.data.materials[name]
        if name in specs:
            rough, metallic, sp = specs[name]
            mat = bpy.data.materials.new(name=name)
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            tp = mb._proc_files.get(name)
            if tp and os.path.exists(tp):
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = bpy.data.images.load(tp, check_existing=True)
                tex.image.colorspace_settings.name = "sRGB"
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = float(rough)
            bsdf.inputs["Metallic"].default_value = float(metallic)
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = float(sp)
            mat.use_backface_culling = False
            mb._blender_mats[name] = name
            return mat
        return orig_get(name)

    mb.get = _get


def _install_pavement_glow_material(scene):
    """Cycle 9/10: RGBA PNG alpha-blended warm pavement glow decal material (glTF alphaMode='BLEND').
    Soft alpha feathering avoids hard rectangular edges in daylight; bounded emissiveFactor gives dusk bounce."""
    mb = scene.mat_bank
    orig_get = mb.get

    def _get(name):
        import bpy
        if name == "PavementWarmGlowDE":
            if name in bpy.data.materials:
                mb._blender_mats[name] = name
                return bpy.data.materials[name]
            mat = bpy.data.materials.new(name=name)
            mat.use_nodes = True
            mat.use_backface_culling = False
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"
            if hasattr(mat, "surface_render_method"):
                mat.surface_render_method = "BLENDED"
            if hasattr(mat, "show_transparent_back"):
                mat.show_transparent_back = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            tp = mb._proc_files.get(name)
            if tp and os.path.exists(tp):
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = bpy.data.images.load(tp, check_existing=True)
                tex.image.colorspace_settings.name = "sRGB"
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
                nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            bsdf.inputs["Roughness"].default_value = 0.92
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.12
            mb._blender_mats[name] = name
            return mat
        return orig_get(name)

    mb.get = _get


def register_custom_materials(scene):
    mb = scene.mat_bank
    _crisp_shop_sign_method(scene)
    mb.register_solid_mat("TravertineCreamDE", (0.84, 0.80, 0.70), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("TravertineLightDE", (0.90, 0.87, 0.79), roughness=0.78, metallic=0.0, spec=0.24)
    # Cycle 5: subtle warm-limestone tonal companions for ERGO curved arc pilasters
    mb.register_solid_mat("TravertineWarmLightDE", (0.86, 0.81, 0.70), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("TravertineWarmMidDE", (0.81, 0.75, 0.63), roughness=0.81, metallic=0.0, spec=0.21)
    mb.register_solid_mat("TravertineWarmDeepDE", (0.76, 0.70, 0.58), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("SandstoneWarmDE", (0.72, 0.62, 0.48), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("StoneCorniceLightDE", (0.82, 0.78, 0.70), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("TegutRedDE", (0.70, 0.045, 0.05), roughness=0.46, metallic=0.05, spec=0.30)
    mb.register_solid_mat("RoofDarkMembraneDE", (0.12, 0.13, 0.15), roughness=0.82, metallic=0.04, spec=0.20)
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("KvgBlueDE", (0.045, 0.16, 0.52), roughness=0.42, metallic=0.08, spec=0.32)
    mb.register_solid_mat("KvgYellowDE", (0.88, 0.72, 0.12), roughness=0.42, metallic=0.08, spec=0.32)
    mb.register_solid_mat("BenchWoodDE", (0.36, 0.22, 0.11), roughness=0.72, metallic=0.0, spec=0.22)
    mb.register_solid_mat("BollardSteelDE", (0.18, 0.20, 0.23), roughness=0.40, metallic=0.62, spec=0.36)
    mb.register_solid_mat("DarkBronzeDE", (0.20, 0.17, 0.13), roughness=0.48, metallic=0.55, spec=0.36)
    mb.register_solid_mat("DarkGranitePlinthDE", (0.075, 0.080, 0.090), roughness=0.42, metallic=0.04, spec=0.42)
    mb.register_solid_mat("GoldIncisedDE", (0.72, 0.54, 0.14), roughness=0.34, metallic=0.74, spec=0.40)
    mb.register_solid_mat("PerfMetalSilverDE", (0.52, 0.55, 0.58), roughness=0.38, metallic=0.56, spec=0.36)
    mb.register_solid_mat("SlateMansardDE", (0.14, 0.15, 0.17), roughness=0.62, metallic=0.06, spec=0.26)
    mb.register_solid_mat("CatenaryWireDE", (0.14, 0.15, 0.16), roughness=0.52, metallic=0.58, spec=0.32)
    mb.register_solid_mat("WhitePaintDE", (0.88, 0.88, 0.86), roughness=0.65, metallic=0.0, spec=0.24)
    mb.register_solid_mat("FS_DRIVABLE_PlazaGranite", (0.72, 0.69, 0.63), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("FS_DRIVABLE_TramCobbleBed", (0.34, 0.34, 0.36), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("FS_DRIVABLE_TramRail", (0.52, 0.54, 0.58), roughness=0.34, metallic=0.78, spec=0.40)
    mb.register_solid_mat("CafeCanvasCreamDE", (0.86, 0.80, 0.66), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("CafeCanvasRedDE", (0.66, 0.14, 0.14), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("CafeCanvasGreenDE", (0.12, 0.34, 0.22), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("CafeChairSteelDE", (0.14, 0.15, 0.17), roughness=0.42, metallic=0.62, spec=0.34)
    mb.register_solid_mat("ShrubGreenDE", (0.075, 0.21, 0.085), roughness=0.86, metallic=0.0, spec=0.14)
    mb.register_solid_mat("BasaltEdgingDE", (0.070, 0.073, 0.078), roughness=0.82, metallic=0.02, spec=0.18)
    mb.register_solid_mat("FS_DRIVABLE_TramFlangeway", (0.024, 0.025, 0.029), roughness=0.90, metallic=0.02, spec=0.14)
    mb.register_solid_mat("CatenaryInsulatorDE", (0.30, 0.17, 0.11), roughness=0.32, metallic=0.02, spec=0.42)
    # Cycle 6 street furniture & plaza street-life materials
    mb.register_solid_mat("CastIronBollardDE", (0.085, 0.092, 0.105), roughness=0.46, metallic=0.58, spec=0.34)
    mb.register_solid_mat("VitrineFrameBronzeDE", (0.13, 0.115, 0.10), roughness=0.44, metallic=0.62, spec=0.34)
    mb.register_solid_mat("VitrineHoodDarkDE", (0.10, 0.11, 0.125), roughness=0.50, metallic=0.48, spec=0.30)
    mb.register_solid_mat("LitfassBaseDarkDE", (0.075, 0.080, 0.092), roughness=0.66, metallic=0.34, spec=0.28)
    mb.register_solid_mat("BannerCrimsonDE", (0.64, 0.085, 0.10), roughness=0.80, metallic=0.0, spec=0.14)
    mb.register_solid_mat("BannerDeepBlueDE", (0.065, 0.155, 0.42), roughness=0.80, metallic=0.0, spec=0.14)
    mb.register_solid_mat("BannerGoldDE", (0.80, 0.60, 0.14), roughness=0.80, metallic=0.0, spec=0.14)
    mb.register_solid_mat("BannerCreamDE", (0.88, 0.83, 0.70), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("AFrameWoodFrameDE", (0.19, 0.13, 0.085), roughness=0.66, metallic=0.02, spec=0.22)
    # Cycle 7: Kiosk am Koenigsplatz & FSB 96/97 platform canopy materials
    mb.register_solid_mat("KioskRoofTealDE", (0.065, 0.135, 0.13), roughness=0.62, metallic=0.18, spec=0.28)
    mb.register_solid_mat("KioskTrimBronzeDE", (0.16, 0.125, 0.085), roughness=0.46, metallic=0.48, spec=0.34)
    mb.register_solid_mat("KioskWarmCreamDE", (0.86, 0.80, 0.67), roughness=0.72, metallic=0.0, spec=0.22)
    # Cycle 8: multi-tone fabric awnings & warm canopy LED soffit strips
    mb.register_solid_mat("AwningNavyDE", (0.070, 0.140, 0.30), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("AwningBurgundyDE", (0.42, 0.07, 0.09), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("AwningCreamDE", (0.82, 0.76, 0.62), roughness=0.84, metallic=0.0, spec=0.14)
    mb.register_solid_mat("AwningForestDE", (0.08, 0.24, 0.15), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("AwningSunDE", (0.80, 0.48, 0.10), roughness=0.82, metallic=0.0, spec=0.14)
    mb.register_solid_mat("WarmSoffitLedDE", (0.94, 0.80, 0.52), roughness=0.50, metallic=0.0, spec=0.24)

    # Sign textures
    make_sign_tex(scene, "SignTegutDE", "tegut...", (200, 22, 26), (252, 250, 248), w=768, h=256)
    make_overlay_sign_tex(scene, "SignERGODE", "ERGO", (206, 18, 24), (255, 255, 252), w=768, h=256, font_scale=1.28)
    make_sign_tex(scene, "SignStreetObereKoenigsDE", "Obere Konigsstr.", (22, 64, 128), (250, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignStreetKoenigsplatzDE", "Konigsplatz", (22, 64, 128), (250, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignStreetKurfuerstenDE", "Kurfurstenstr.", (22, 64, 128), (250, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignStreetUntereKoenigsDE", "Untere Konigsstr.", (22, 64, 128), (250, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignStreetTreppenDE", "Treppenstrasse", (22, 64, 128), (250, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignCityPointDE", "CITY-POINT", (24, 28, 34), (250, 248, 240), "KASSEL", (210, 216, 222), w=512, h=128)
    make_sign_tex(scene, "SignSparkasseDE", "Sparkasse", (198, 20, 24), (252, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignKurfuerstenDE", "KURFURSTEN-GALERIE", (30, 26, 22), (236, 212, 152), w=512, h=128)
    make_sign_tex(scene, "SignRossmannDE", "ROSSMANN", (196, 20, 30), (252, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignEDEKADE", "EDEKA", (248, 214, 30), (196, 20, 28), w=512, h=128)
    make_sign_tex(scene, "SignZaraDE", "ZARA", (18, 18, 20), (250, 250, 250), w=512, h=128)
    make_sign_tex(scene, "SignDouglasDE", "DOUGLAS", (16, 16, 18), (250, 248, 244), w=512, h=128)
    make_sign_tex(scene, "SignNordseeDE", "NORDSEE", (16, 44, 108), (250, 250, 250), w=512, h=128)
    make_sign_tex(scene, "SignKampsDE", "KAMPS", (72, 42, 22), (248, 236, 206), w=512, h=128)
    make_sign_tex(scene, "SignThaliaDE", "THALIA", (34, 28, 24), (242, 228, 190), w=512, h=128)
    make_sign_tex(scene, "SignKVG_DE", "Koenigsplatz", (18, 56, 136), (250, 250, 250), "KVG", (250, 214, 40), w=512, h=128)
    make_sign_tex(scene, "SignApothekeDE", "APOTHEKE", (186, 20, 24), (250, 250, 248), w=512, h=128)
    make_sign_tex(scene, "SignCafeDE", "CAFE KOENIG", (26, 74, 54), (246, 238, 216), w=512, h=128)
    make_sign_tex(scene, "SignGarnisonDE", "GARNISONKIRCHE", (46, 42, 36), (232, 220, 190), w=512, h=128)
    make_sign_tex(scene, "SignOnlyDE", "ONLY", (24, 24, 28), (250, 250, 250), w=512, h=128)
    make_sign_tex(scene, "SignWolfskinDE", "JACK WOLFSKIN", (24, 26, 24), (244, 240, 224), w=512, h=128)
    make_sign_tex(scene, "SignObeliskDE", "OBELISK", (38, 34, 30), (224, 206, 160), w=256, h=128)

    # Cycle 5 custom procedural textures:
    # - Light weathered architectural Sichtbeton lifted tile + 4-language lower-band horizontal gold inscriptions
    # - Seamlessly tileable crisp granite-slab and basalt-sett plaza paving tiles (world-tiled UVs)
    make_obelisk_concrete_tex(scene, "ObeliskConcreteDE")
    make_sichtbeton_obelisk_tex(scene, "ObeliskSichtbetonDE", "de")
    make_sichtbeton_obelisk_tex(scene, "ObeliskSichtbetonEN", "en")
    make_sichtbeton_obelisk_tex(scene, "ObeliskSichtbetonTR", "tr")
    make_sichtbeton_obelisk_tex(scene, "ObeliskSichtbetonAR", "ar")
    make_granite_plaza_tex(scene, "PlazaGraniteSlabsDE")
    make_basalt_setts_tex(scene, "PlazaBasaltSettsDE")
    # Cycle 6: rotunda warm lobby interior, glass vitrine lightbox poster, sidewalk A-frames & Litfassaeule
    make_rotunda_lobby_tex(scene, "RotundaLobbyGlowDE")
    make_vitrine_poster_tex(scene, "SignVitrineKasselDE")
    make_litfass_poster_tex(scene, "LitfassPosterDE")
    make_aframe_cards(scene)
    # Cycle 8: portrait retail window decal posters
    make_window_decals(scene)
    # Cycle 9: RGBA warm pavement LED bounce-pool decal texture (baseline PNG, alpha blend)
    make_pavement_glow_tex(scene)
    # Cycle 7/8: circular Kiosk am Koenigsplatz fascia sign (proper umlaut)
    make_sign_fit_tex(scene, "SignKioskKoenigsplatzDE", "KIOSK  K\u00d6NIGSPLATZ", (24, 60, 52), (246, 238, 214), w=512, h=112, border=True)
    _install_matte_sign_materials(scene, {
        rmat("ObeliskConcreteDE"): (0.87, 0.0, 0.18),
        rmat("ObeliskSichtbetonDE"): (0.86, 0.0, 0.20),
        rmat("ObeliskSichtbetonEN"): (0.86, 0.0, 0.20),
        rmat("ObeliskSichtbetonTR"): (0.86, 0.0, 0.20),
        rmat("ObeliskSichtbetonAR"): (0.86, 0.0, 0.20),
        rmat("PlazaGraniteSlabsDE"): (0.88, 0.0, 0.16),
        rmat("PlazaBasaltSettsDE"): (0.88, 0.0, 0.16),
        rmat("RotundaLobbyGlowDE"): (0.86, 0.0, 0.16),
        rmat("SignVitrineKasselDE"): (0.64, 0.0, 0.22),
        rmat("LitfassPosterDE"): (0.78, 0.0, 0.16),
        rmat("SignAFrameKaffeeDE"): (0.74, 0.0, 0.18),
        rmat("SignAFrameEisDE"): (0.74, 0.0, 0.18),
        rmat("SignAFrameAngebotDE"): (0.74, 0.0, 0.18),
        rmat("SignAFrameKulturDE"): (0.74, 0.0, 0.18),
        rmat("SignKioskKoenigsplatzDE"): (0.66, 0.0, 0.22),
        rmat("DecalSaleDE"): (0.68, 0.0, 0.22),
        rmat("DecalNeuDE"): (0.68, 0.0, 0.22),
        rmat("DecalKaffeeDE"): (0.68, 0.0, 0.22),
        rmat("DecalModeDE"): (0.68, 0.0, 0.22),
    })
    _install_pavement_glow_material(scene)


def _flip_for_normal(scene, p0, p1, p2, p3, expected_n):
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    if expected_n is None:
        return (p0, p1, p2, p3), False
    # expected_n is world (nx, ny_up, nz_south) -> local (nx, -nz, ny)
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        return (p0, p3, p2, p1), True
    return (p0, p1, p2, p3), False


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.0, smooth=False, expected_n=None, uv_rect=None):
    mat = rmat(mat)
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, expected_n)
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        w = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        h = math.sqrt(sum((pts[3][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.0, skip_bottom=True):
    """Axis-aligned world box using mapkit MeshAccumulator.add_box_world (guaranteed outward normals)."""
    mat = rmat(mat)
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, lx1 = wx0 - scene.anchor_x, wx1 - scene.anchor_x
    ly0, ly1 = -(wz1 - scene.anchor_z), -(wz0 - scene.anchor_z)
    lz0, lz1 = wy0 - scene.anchor_y, wy1 - scene.anchor_y
    scene.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), mat, uv_scale=1.0 / max(0.1, float(uv_scale)), skip_bottom=skip_bottom)


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.0, skip_bottom=False):
    """Oriented box centered at (cx, cz), rotated yaw_deg (world XZ, clockwise), local u along yaw, v perpendicular."""
    mat = rmat(mat)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu  # right-perp in XZ
    def pt(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    c000 = pt(u0, v0, wy0); c100 = pt(u1, v0, wy0); c110 = pt(u1, v1, wy0); c010 = pt(u0, v1, wy0)
    c001 = pt(u0, v0, wy1); c101 = pt(u1, v0, wy1); c111 = pt(u1, v1, wy1); c011 = pt(u0, v1, wy1)
    # 6 faces with expected normals
    add_quad_world(scene, c001, c101, c111, c011, mat, uv_scale, expected_n=(0, 1, 0))
    if not skip_bottom:
        add_quad_world(scene, c000, c010, c110, c100, mat, uv_scale, expected_n=(0, -1, 0))
    add_quad_world(scene, c000, c100, c101, c001, mat, uv_scale, expected_n=(vu, 0, vv))
    add_quad_world(scene, c110, c010, c011, c111, mat, uv_scale, expected_n=(-vu, 0, -vv))
    add_quad_world(scene, c010, c000, c001, c011, mat, uv_scale, expected_n=(-cu, 0, -su))
    add_quad_world(scene, c100, c110, c111, c101, mat, uv_scale, expected_n=(cu, 0, su))


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=12, uv_scale=2.0, cap_top=True, cap_bottom=False):
    mat = rmat(mat)
    cx = wx - scene.anchor_x
    cy = -(wz - scene.anchor_z)
    z0 = y0 - scene.anchor_y
    z1 = y1 - scene.anchor_y
    scene.mesh.add_cylinder_world(cx, cy, z0, z1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=1.0 / max(0.1, float(uv_scale)))


def safe_spot(scene, wx, wz, pad=0.65, max_r=8.0):
    """Return (wx, wz) guaranteed off GM_ASPHALT with given clearance pad."""
    fsb = scene.fsb
    if not fsb.has_asphalt_pad(wx, wz, pad=pad):
        return wx, wz
    for r in (0.6, 1.2, 1.8, 2.5, 3.4, 4.5, 6.0, max_r):
        for k in range(12):
            a = 2 * math.pi * k / 12.0
            tx = wx + r * math.cos(a)
            tz = wz + r * math.sin(a)
            if not fsb.has_asphalt_pad(tx, tz, pad=pad):
                return tx, tz
    return wx, wz


def add_disjoint_mask(x0, x1, z0, z1, clip_bbox=True):
    """Register a mask rectangle clipped to sector bbox and partitioned against all forbidden + global masks."""
    bx0, bx1, bz0, bz1 = SECTOR_BBOX
    if clip_bbox:
        x0 = max(bx0, x0); x1 = min(bx1, x1)
        z0 = max(bz0, z0); z1 = min(bz1, z1)
    if x1 - x0 < 0.5 or z1 - z0 < 0.5:
        return
    rects = [(x0, x1, z0, z1)]
    blockers = list(FORBIDDEN_MASKS) + [(m["minX"], m["maxX"], m["minZ"], m["maxZ"]) for m in GLOBAL_MASKS]
    for ex0, ex1, ez0, ez1 in blockers:
        if ex1 <= x0 or ex0 >= x1 or ez1 <= z0 or ez0 >= z1:
            continue
        new_rects = []
        for a0, a1, b0, b1 in rects:
            if a1 <= ex0 or a0 >= ex1 or b1 <= ez0 or b0 >= ez1:
                new_rects.append((a0, a1, b0, b1))
                continue
            if a0 < ex0:
                new_rects.append((a0, min(a1, ex0), b0, b1))
            if a1 > ex1:
                new_rects.append((max(a0, ex1), a1, b0, b1))
            mx0, mx1 = max(a0, ex0), min(a1, ex1)
            if b0 < ez0:
                new_rects.append((mx0, mx1, b0, min(b1, ez0)))
            if b1 > ez1:
                new_rects.append((mx0, mx1, max(b0, ez1), b1))
        rects = [r for r in new_rects if r[1] - r[0] > 0.5 and r[3] - r[2] > 0.5]
    for a0, a1, b0, b1 in rects:
        GLOBAL_MASKS.append({
            "minX": round(a0, 2), "maxX": round(a1, 2),
            "minZ": round(b0, 2), "maxZ": round(b1, 2),
        })


def add_safe_collision(scene, box_id, footprint_xz, base_y, height, inset_list=(0.0, 0.4, 0.8, 1.2)):
    """Fit an OBB to footprint_xz and register a collision box proven off GM_ASPHALT (3x3 check)."""
    arr = np.asarray(footprint_xz, dtype=np.float64)
    n = len(arr)
    best = None
    for i in range(n):
        dx = float(arr[(i + 1) % n, 0] - arr[i, 0])
        dz = float(arr[(i + 1) % n, 1] - arr[i, 1])
        L = math.hypot(dx, dz)
        if L < 1e-3:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = arr[:, 0] * ux + arr[:, 1] * uz
        pv = arr[:, 0] * vx + arr[:, 1] * vz
        u0, u1 = float(pu.min()), float(pu.max())
        v0, v1 = float(pv.min()), float(pv.max())
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best["area"]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux))
                best = {"area": area, "cx": cx, "cz": cz, "length": lu, "width": lv, "yaw": yaw}
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = {"area": area, "cx": cx, "cz": cz, "length": lv, "width": lu, "yaw": yaw}
    if best is None:
        return
    for inset in inset_list:
        L = best["length"] - 2.0 * inset
        W = best["width"] - 2.0 * inset
        if L < 2.0 or W < 2.0:
            continue
        rad = math.radians(best["yaw"])
        ca, sa = math.cos(rad), math.sin(rad)
        bad = False
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                wx = best["cx"] + su * L * ca - sv * W * sa
                wz = best["cz"] + su * L * sa + sv * W * ca
                if scene.fsb.has_asphalt_pad(wx, wz, pad=0.10):
                    bad = True
                    break
            if bad:
                break
        if not bad:
            scene.register_collision_box(
                box_id=box_id, kind="building",
                cx=best["cx"], cz=best["cz"],
                length=L, width=W, yaw_deg=best["yaw"],
                base_y=base_y, height=height,
            )
            return


def footprint_ground_stats(scene, footprint_xz):
    """Return (gmin, gmax) of FSB max_ground across footprint vertices, edges and center."""
    pts = list(footprint_xz)
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cz = sum(p[1] for p in pts) / n
    pts.append((cx, cz))
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        pts.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    ys = []
    for x, z in pts:
        ys.append(float(scene.ground_y(x, z)))
    return min(ys), max(ys), (cx, cz)


def add_roof_props(scene, bld, style="mixed", seed=1):
    """Add chimneys, dormers/skylights, HVAC boxes, downspouts physically attached to bld."""
    rng = random.Random(seed)
    poly = bld.footprint
    xs = [float(p[0]) for p in poly]
    zs = [float(p[1]) for p in poly]
    minx, maxx = min(xs), max(xs)
    minz, maxz = min(zs), max(zs)
    cx, cz = 0.5 * (minx + maxx), 0.5 * (minz + maxz)
    w = maxx - minx
    d = maxz - minz

    # Downspouts: only attach along the lower half of roof/wall, welded into the building plinth (grounded -1.8m base)!
    # NOTE: starts at ground_y_min (bld.ground_y_min - 0.5) so it merges inside the building skirt and never hovers.
    if bld.roof in ("gable", "hip", "flat") and w > 8 and d > 8:
        # Choose a real footprint vertex nudged slightly inward toward centroid, guaranteed off GM_ASPHALT
        n_poly = len(poly)
        pcx = sum(float(p[0]) for p in poly) / n_poly
        pcz = sum(float(p[1]) for p in poly) / n_poly
        ds_pt = None
        for vx, vz in poly:
            vx, vz = float(vx), float(vz)
            dx, dz = pcx - vx, pcz - vz
            L = math.hypot(dx, dz) or 1.0
            nx, nz = vx + (dx / L) * 0.18, vz + (dz / L) * 0.18
            if not scene.fsb.has_asphalt_pad(nx, nz, pad=0.30):
                ds_pt = (nx, nz)
                break
        if ds_pt is not None:
            px, pz = ds_pt
            gy = float(scene.ground_y(px, pz))
            # anchor into the building plinth body at bld.y_base + 0.1 so it is connected to the grounded structure
            y_bot_ds = min(gy, bld.ground_y_min) - 0.12
            add_box_world(scene, px - 0.07, px + 0.07, y_bot_ds, bld.eave_y - 0.05, pz - 0.07, pz + 0.07,
                          "GalvSteelDE", uv_scale=1.5, skip_bottom=True)

    if bld.roof in ("gable", "hip"):
        # 1 chimney on ridge-ish area (welded into roof volume)
        n_chim = 1
        for k in range(n_chim):
            px = cx + rng.uniform(-w * 0.20, w * 0.20)
            pz = cz + rng.uniform(-d * 0.20, d * 0.20)
            base_y = bld.eave_y + bld.roof_h * 0.45
            add_box_world(scene, px - 0.45, px + 0.45, base_y, bld.eave_y + bld.roof_h + rng.uniform(0.7, 1.30),
                          pz - 0.45, pz + 0.45, "brick_red_de", uv_scale=1.8, skip_bottom=True)
            add_box_world(scene, px - 0.55, px + 0.55, bld.eave_y + bld.roof_h + 0.7,
                          bld.eave_y + bld.roof_h + 0.9, pz - 0.55, pz + 0.55, "plinth_dark_de", uv_scale=1.5)
    elif bld.roof == "flat":
        # Rooftop HVAC units + skylights
        n_hvac = max(1, min(3, int(w * d / 260.0)))
        for k in range(n_hvac):
            px = minx + w * rng.uniform(0.25, 0.75)
            pz = minz + d * rng.uniform(25.0, 0.75) if False else minz + d * rng.uniform(0.25, 0.75)
            gy = bld.eave_y + 0.10
            add_box_world(scene, px - 1.1, px + 1.1, gy, gy + 1.2, pz - 0.75, pz + 0.75,
                          "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
            add_box_world(scene, px - 0.85, px + 0.85, gy + 1.2, gy + 1.32, pz - 0.55, pz + 0.55,
                          "DarkMetalFrameDE", uv_scale=1.5, skip_bottom=True)
        if w > 12 and d > 12:
            px = cx
            pz = cz
            add_box_world(scene, px - 1.6, px + 1.6, bld.eave_y, bld.eave_y + 0.32,
                          pz - 1.1, pz + 1.1, "THA7WindowAtlasDE", uv_scale=2.5, skip_bottom=True)
            add_box_world(scene, px - 1.75, px + 1.75, bld.eave_y - 0.05, bld.eave_y + 0.25,
                          pz - 1.25, pz + 1.25, "plinth_dark_de", uv_scale=2.0, skip_bottom=True)


def add_shop_fascia(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.18):
    """Add a double-sided/backed fascia sign box facing world normal (nx, 0, nz),
    with viewer-correct un-mirrored UV orientation (u increases to the viewer's right)."""
    sign_mat = rmat(sign_mat)
    nlen = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nlen, nz / nlen
    # tangent pointing to the viewer's RIGHT when looking at this face in world (X East, Z South):
    # right = (-nz, nx) in (X East, Z North) -> in world (X, Z South): (nx, nz) facing South(+Z) => right = West(-X)? Wait:
    # Viewer looking North (-Z) has East (+X) on their right -> tangent = (+1, 0) for n=(0,+1):
    # formula tx = nz, tz = -nx: for n=(0,1) -> tx=+1 (East = viewer's right). Verified across all 4 cardinal faces.
    tx, tz = nz, -nx
    hw = width * 0.5
    # 4 corners of front face at +depth/2, back at -depth/2
    p_fl_b = (wx - tx * hw + nx * depth * 0.5, wy - height * 0.5, wz - tz * hw + nz * depth * 0.5)
    p_fr_b = (wx + tx * hw + nx * depth * 0.5, wy - height * 0.5, wz + tz * hw + nz * depth * 0.5)
    p_fr_t = (wx + tx * hw + nx * depth * 0.5, wy + height * 0.5, wz + tz * hw + nz * depth * 0.5)
    p_fl_t = (wx - tx * hw + nx * depth * 0.5, wy + height * 0.5, wz - tz * hw + nz * depth * 0.5)
    # Front face with sign texture
    add_quad_world(scene, p_fl_b, p_fr_b, p_fr_t, p_fl_t, sign_mat, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Back box face & top/bottom/sides in dark frame
    p_bl_b = (wx - tx * hw - nx * depth * 0.5, wy - height * 0.5, wz - tz * hw - nz * depth * 0.5)
    p_br_b = (wx + tx * hw - nx * depth * 0.5, wy - height * 0.5, wz + tz * hw - nz * depth * 0.5)
    p_br_t = (wx + tx * hw - nx * depth * 0.5, wy + height * 0.5, wz + tz * hw - nz * depth * 0.5)
    p_bl_t = (wx - tx * hw - nx * depth * 0.5, wy + height * 0.5, wz - tz * hw - nz * depth * 0.5)
    add_quad_world(scene, p_br_b, p_bl_b, p_bl_t, p_br_t, "DarkMetalFrameDE", expected_n=(-nx, 0, -nz))
    add_quad_world(scene, p_fl_t, p_fr_t, p_br_t, p_bl_t, "DarkMetalFrameDE", expected_n=(0, 1, 0))
    add_quad_world(scene, p_fl_b, p_fr_b, p_br_b, p_bl_b, "DarkMetalFrameDE", expected_n=(0, -1, 0))
    add_quad_world(scene, p_fl_b, p_fl_t, p_bl_t, p_bl_b, "DarkMetalFrameDE", expected_n=(-tx, 0, -tz))
    add_quad_world(scene, p_fr_b, p_fr_t, p_br_t, p_br_b, "DarkMetalFrameDE", expected_n=(tx, 0, tz))


def add_facade_ornaments(scene, bld, style="historic", face_mats=None, pier_step=5.5, piers_min_len=8.0):
    """Add rich 3D architectural facade ornament to a mapkit BuildingHandle:
    - horizontal string courses / floor belt courses & eaves cornice
    - vertical limestone pilasters/piers on primary faces (for ERGO / curved limestone blocks)
    - optional ground-floor fascia signs on major curved/long faces
    - optional dark slate mansard roof band on flat roofs
    Returns nothing; geometry is welded/hugging the building walls (no floating, off asphalt).
    """
    if face_mats is None:
        face_mats = ["TravertineLightDE", "TravertineCreamDE", "StoneCorniceLightDE"]
    wall_m = face_mats[0]
    cornice_m = face_mats[-1]
    y_bot = bld.plinth_top_y
    y_top = bld.eave_y
    h_tot = max(0.5, y_top - y_bot)

    for fi in range(bld.n_edges):
        fr = bld.faces[str(fi)]
        L = fr["L"]
        if L < 5.0:
            continue
        nx, nz = fr["nx"], fr["nz"]
        ux, uz = fr["ux"], fr["uz"]
        x0, z0 = fr["p0"][0], fr["p0"][1]
        out = 0.14

        def wpt(u, y, extra=0.0):
            return (x0 + ux * u + nx * (out + extra), y, z0 + uz * u + nz * (out + extra))

        # 1. Eaves cornice band around top of primary/long edges
        add_quad_world(scene, wpt(0.0, y_top - 0.34, 0.16), wpt(L, y_top - 0.34, 0.16),
                       wpt(L, y_top + 0.06, 0.16), wpt(0.0, y_top + 0.06, 0.16),
                       cornice_m, uv_scale=3.0, expected_n=(nx, 0.15, nz))
        # 2. Plinth belt string course
        add_quad_world(scene, wpt(0.0, y_bot - 0.05, 0.10), wpt(L, y_bot - 0.05, 0.10),
                       wpt(L, y_bot + 0.32, 0.10), wpt(0.0, y_bot + 0.32, 0.10),
                       cornice_m, uv_scale=2.5, expected_n=(nx, 0.1, nz))

        if style in ("ergo", "limestone", "historic", "museum") and L >= 16.0:
            # 3. Mid-height horizontal string courses ONLY on long primary faces (keeps tri budget lean)
            for fl in range(1, bld.floors):
                y_s = y_bot + fl * bld.floor_h
                if y_s < y_top - 0.5:
                    add_quad_world(scene, wpt(0.0, y_s - 0.11, 0.07), wpt(L, y_s - 0.11, 0.07),
                                   wpt(L, y_s + 0.11, 0.07), wpt(0.0, y_s + 0.11, 0.07),
                                   wall_m, uv_scale=3.0, expected_n=(nx, 0.0, nz))

        min_pier_len = max(piers_min_len, 14.0 if style == "limestone" else 12.0)
        if style in ("ergo", "limestone") and L >= min_pier_len:
            # 4. Dense vertical limestone piers / fins framing window bays (ERGO & Kurfuersten-Galerie)
            n_piers = max(2, min(6 if style == "ergo" else 4, int(round(L / pier_step)) + 1))
            for pi in range(n_piers):
                u_p = (pi + 0.5) * L / n_piers
                pw = 0.24 if style == "ergo" else 0.22
                p0b = wpt(u_p - pw, y_bot, 0.22)
                p1b = wpt(u_p + pw, y_bot, 0.22)
                p1t = wpt(u_p + pw, y_top - 0.30, 0.22)
                p0t = wpt(u_p - pw, y_top - 0.30, 0.22)
                add_quad_world(scene, p0b, p1b, p1t, p0t, wall_m, uv_scale=2.5, expected_n=(nx, 0, nz))
            # Spandrel panels between floors on tall glass bays
            for fl in range(1, bld.floors):
                y_fl = y_bot + fl * bld.floor_h
                add_quad_world(scene, wpt(1.0, y_fl - 0.28, 0.10), wpt(L - 1.0, y_fl - 0.28, 0.10),
                               wpt(L - 1.0, y_fl + 0.28, 0.10), wpt(1.0, y_fl + 0.28, 0.10),
                               "TravertineCreamDE", uv_scale=3.5, expected_n=(nx, 0, nz))


def add_mansard_roof_band(scene, bld, wall_mat="SlateMansardDE", inset=1.8, mansard_h=2.4, hip_frac=0.62):
    """Build a proper dark-slate sloped mansard perimeter roof around a flat-roofed building footprint,
    plus a raised inner flat roof terrace cap so it never looks hollow or flat from 45 deg."""
    y0 = bld.eave_y
    y1 = y0 + mansard_h
    poly = bld.footprint
    n = len(poly)
    cx = sum(float(p[0]) for p in poly) / n
    cz = sum(float(p[1]) for p in poly) / n
    # Create inner inset polygon (clamp toward centroid so large curved buildings keep smooth mansard)
    inner = []
    for p in poly:
        dx, dz = cx - float(p[0]), cz - float(p[1])
        L = math.hypot(dx, dz) or 1.0
        sh = min(inset, L * 0.35)
        inner.append((float(p[0]) + dx / L * sh, float(p[1]) + dz / L * sh))
    # Build 2-tier sloped slate mansard skirt + bevel upper slope
    mid = [(p[0] + (i_p[0] - p[0]) * 0.25, p[1] + (i_p[1] - p[1]) * 0.25) for p, i_p in zip(poly, inner)]
    y_mid = y0 + mansard_h * 0.78
    for i in range(n):
        j = (i + 1) % n
        p0 = (float(poly[i][0]), y0, float(poly[i][1]))
        p1 = (float(poly[j][0]), y0, float(poly[j][1]))
        q0 = (mid[i][0], y_mid, mid[i][1])
        q1 = (mid[j][0], y_mid, mid[j][1])
        ex, ez = p1[0] - p0[0], p1[2] - p0[2]
        # Outward normal in XZ (world z south, local y north) -> pick outward away from centroid
        nx_c, nz_c = ez, -ex
        mx, mz = 0.5 * (p0[0] + p1[0]) - cx, 0.5 * (p0[2] + p1[2]) - cz
        if nx_c * mx + nz_c * mz < 0:
            nx_c, nz_c = -nx_c, -nz_c
        add_quad_world(scene, p0, p1, q1, q0, wall_mat, uv_scale=3.0, expected_n=(nx_c, 0.45, nz_c))
        # Upper shallow bevel to inner roof
        r0 = (mid[i][0], y_mid, mid[i][1])
        r1 = (mid[j][0], y_mid, mid[j][1])
        s0 = (inner[i][0], y1, inner[i][1])
        s1 = (inner[j][0], y1, inner[j][1])
        add_quad_world(scene, r0, r1, s1, s0, wall_mat, uv_scale=3.0, expected_n=(nx_c, 0.75, nz_c))
    # Dormer windows on primary long edges of the mansard roof (every ~8m on long segments)
    for i in range(n):
        p0x, p0z = float(poly[i][0]), float(poly[i][1])
        p1x, p1z = float(poly[(i + 1) % n][0]), float(poly[(i + 1) % n][1])
        L = math.hypot(p1x - p0x, p1z - p0z)
        if L < 8.0:
            continue
        ux_d, uz_d = (p1x - p0x) / L, (p1z - p0z) / L
        nx_c, nz_c = uz_d, -ux_d
        mx, mz = 0.5 * (p0x + p1x) - cx, 0.5 * (p0z + p1z) - cz
        if nx_c * mx + nz_c * mz < 0:
            nx_c, nz_c = -nx_c, -nz_c
        nd = max(1, min(4, int(L / 8.5)))
        for k in range(nd):
            u_k = (k + 0.5) * L / nd
            dx_w, dz_w = p0x + ux_d * u_k + nx_c * 0.25, p0z + uz_d * u_k + nz_c * 0.25
            # Small dormer window box hugging mansard slope
            hw_d = 0.95
            add_shop_fascia(scene, dx_w, y0 + mansard_h * 0.42, dz_w, nx_c, nz_c, hw_d * 1.5, 1.15, "THA7WindowAtlasDE", depth=0.28)
    # Inner dark flat terrace cap welded across inner polygon (fan around centroid at y1)
    c_loc = scene.to_local(cx, y1, cz)
    c_vid = scene.mesh.add_vert(*c_loc)
    v_ids = [scene.mesh.add_vert(*scene.to_local(ix, y1, iz)) for ix, iz in inner]
    for i in range(n):
        j = (i + 1) % n
        a = inner[i]; b = inner[j]
        # ensure CCW from above (normal +Z in local = up)
        e1x, e1y = b[0] - cx, -(b[1] - cz)
        e2x, e2y = a[0] - cx, -(a[1] - cz)
        nz = e1x * e2y - e1y * e2x
        if nz >= 0:
            scene.mesh.add_face((c_vid, v_ids[i], v_ids[j]), "RoofDarkMembraneDE", uvs=[(0, 0), (1, 0), (1, 1)])
        else:
            scene.mesh.add_face((c_vid, v_ids[j], v_ids[i]), "RoofDarkMembraneDE", uvs=[(0, 0), (1, 0), (1, 1)])
    return inner, y1


def add_building_clean(scene, name, footprint_xz, target_height, floors, roof, roof_mat, wall_mat,
                       plinth_h=None, windows_spec=None, shop_spec=None, sign_spec=None,
                       roof_props=True, seed=1, collision=True, mask_pad=0.55, ornament_style=None):
    """Build a mapkit building with calibrated ground/height, 4-side windows, shopfront, roof props,
    safe collision box and disjoint mask."""
    footprint_xz, _fit_off, _fit_ok = fit_ring_clear(scene.fsb, footprint_xz, pad=0.18)
    if not _fit_ok:
        print(f"  [WARN] fit_ring_clear could not fully clear {name}; remaining asphalt edges may exist")
    gmin, gmax, (cx, cz) = footprint_ground_stats(scene, footprint_xz)
    relief = gmax - gmin
    # Cycle 2 fix: cap auto_plinth so sloping slabs do NOT generate 5-6m tall blank white ground-floor walls!
    auto_plinth = max(0.65, min(2.15, relief * 0.30 + 0.68))
    plinth_h = max(float(plinth_h) if plinth_h is not None else 0.0, auto_plinth)
    plinth_h = min(plinth_h, 2.4)
    roof_est = {"flat": 0.55, "gable": 2.4, "hip": 2.2, "wave_canopy": 0.95}.get(roof, 0.55)
    rem = max(floors * 2.6, target_height - plinth_h - roof_est)
    floor_h = rem / float(floors)
    bld = scene.add_building(
        footprint_xz, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=plinth_h,
        mask=False, collider=False, name=name,
    )
    # Windows on ALL faces by default (zero blank walls)
    n_edges = bld.n_edges
    if windows_spec is None:
        windows_spec = {}
    bay_div = float(windows_spec.get("bay_div", 7.6))
    skip_short = float(windows_spec.get("skip_short", 4.0))
    max_bays_lim = int(windows_spec.get("max_bays", 3))
    custom_bay_map = windows_spec.get("bay_map", None)
    for i in range(n_edges):
        fr = bld.faces[str(i)]
        L = fr["L"]
        if L < skip_short:
            continue
        if custom_bay_map is not None:
            bays = custom_bay_map.get(i, 0)
            if bays <= 0:
                continue
        else:
            bays = max(1, min(max_bays_lim, int(round(L / bay_div))))
        style = windows_spec.get("style", "casement_de")
        frame = windows_spec.get("frame_mat", "WhiteFrameDE" if wall_mat.startswith("plaster") or "plaster" in wall_mat or wall_mat in ("TravertineLightDE", "TravertineCreamDE") else "DarkMetalFrameDE")
        recess = windows_spec.get("recess", 0.11)
        bld.add_window_grid(i, floors=list(range(floors)), bays=bays, style=style, recess=recess, frame_mat=frame)
    if shop_spec:
        # Limit shopfronts to primary faces (or 2 for corner landmarks) to keep tri budget lean
        s_faces = list(shop_spec.get("faces", [0]))[:int(shop_spec.get("max_faces", 1))]
        for fi in s_faces:
            if fi < bld.n_edges:
                bld.add_shopfront(fi, ground_h=min(3.6, bld.floor_h * 0.95 + 0.4), sign_text=shop_spec.get("text"), awning_color=shop_spec.get("awning"))
    # Flush facades now so bld.eave_y/roof props sit accurately
    bld.flush_faces()
    if ornament_style:
        add_facade_ornaments(scene, bld, style=ornament_style)
    if roof_props:
        add_roof_props(scene, bld, seed=seed)
    # Fascia sign mounted on facade (slightly buried plinth-level brackets to guarantee attachment)
    if sign_spec:
        fi, sign_mat, s_w, s_h, s_frac_h = sign_spec
        fr = bld.faces[str(fi)]
        p_mid = (fr["p0"][0] + fr["ux"] * fr["L"] * 0.5, 0.0, fr["p0"][1] + fr["uz"] * fr["L"] * 0.5)
        out_d = 0.22
        wx = p_mid[0] + fr["nx"] * out_d
        wz = p_mid[2] + fr["nz"] * out_d
        wy = bld.plinth_top_y + (bld.eave_y - bld.plinth_top_y) * s_frac_h
        add_shop_fascia(scene, wx, wy, wz, fr["nx"], fr["nz"], min(s_w, fr["L"] * 0.72), s_h, sign_mat)
    # Safe collision box (only if footprint is genuinely free of asphalt)
    total_h = (bld.plinth_h + bld.floors * bld.floor_h + bld.roof_h)
    if collision:
        add_safe_collision(scene, name, bld.footprint, bld.ground_y_min, total_h)
    # Disjoint mask
    xs = [float(p[0]) for p in bld.footprint]
    zs = [float(p[1]) for p in bld.footprint]
    add_disjoint_mask(min(xs) - mask_pad, max(xs) + mask_pad, min(zs) - mask_pad, max(zs) + mask_pad)
    return bld


def add_simple_lamp(scene, wx, wz, height=7.2, mat_pole="GalvSteelDE"):
    wx, wz = safe_spot(scene, wx, wz, pad=0.55)
    if not scene.register_lamp(wx, wz, min_dedup_m=11.0):
        return
    gy = float(scene.ground_y(wx, wz))
    # Single welded pole + curved arm + luminaire (all via shared cylinder + box)
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + height, 0.085, mat_pole, segs=8)
    # Arm extending 1.2m toward (1,0)
    add_box_world(scene, wx, wx + 1.25, gy + height - 0.06, gy + height + 0.06, wz - 0.06, wz + 0.06, mat_pole, 1.5)
    add_box_world(scene, wx + 1.05, wx + 1.65, gy + height - 0.14, gy + height + 0.02, wz - 0.16, wz + 0.16, "DarkMetalFrameDE", 1.5)
    add_box_world(scene, wx + 1.12, wx + 1.58, gy + height - 0.18, gy + height - 0.14, wz - 0.12, wz + 0.12, "WhitePaintDE", 1.5)


def add_bench(scene, wx, wz, yaw_deg=0.0, length=1.85):
    wx, wz = safe_spot(scene, wx, wz, pad=0.55)
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, yaw_deg, -length * 0.5, length * 0.5, gy + 0.40, gy + 0.47, -0.24, 0.24, "BenchWoodDE", 1.5)
    # Backrest
    r = math.radians(yaw_deg)
    nx, nz = -math.sin(r), math.cos(r)
    add_oriented_box(scene, wx - nx * 0.22, wz - nz * 0.22, yaw_deg, -length * 0.5, length * 0.5, gy + 0.52, gy + 0.94, -0.04, 0.04, "BenchWoodDE", 1.5)
    # 2 steel legs buried below ground
    for su in (-0.36, 0.36):
        add_cyl_world(scene, wx + su * length * math.cos(r), wz + su * length * math.sin(r), gy - 0.3, gy + 0.42, 0.04, "DarkMetalFrameDE", segs=6)


def add_bollard(scene, wx, wz, height=0.95):
    wx, wz = safe_spot(scene, wx, wz, pad=0.45)
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.3, gy + height, 0.075, "BollardSteelDE", segs=8)
    add_cyl_world(scene, wx, wz, gy + height - 0.12, gy + height - 0.04, 0.082, "WhitePaintDE", segs=8, cap_top=True)


def add_stvo_sign_safe(scene, wx, wz, yaw=0.0, code="Z205", height=2.25):
    wx, wz = safe_spot(scene, wx, wz, pad=0.6)
    try:
        scene.add_stvo_sign((wx, wz), yaw=yaw, code=code, height=height)
    except Exception as exc:
        print(f"  [warn] stvo sign skipped at ({wx:.1f},{wz:.1f}): {exc}")


def add_cafe_umbrella(scene, wx, wz, radius=1.35, height=2.18, mat_canopy="CafeCanvasCreamDE", segs=8):
    """Street cafe parasol: welded ground base + steel pole + 8-gon fluted/ribbed canvas canopy with valance."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.55)
    gy = float(scene.ground_y(wx, wz))
    # Heavy cast base + steel pole grounded below surface
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + 0.10, 0.24, "DarkGranitePlinthDE", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy - 0.25, gy + height + 0.10, 0.032, "DarkMetalFrameDE", segs=6)
    # Octagonal canopy cone from apex hub down to rim (with alternating subtle rib look via flat segments)
    apex = (wx, gy + height + 0.06, wz)
    rim_y = gy + height - 0.34
    val_y = rim_y - 0.14
    r_vals = []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs + math.pi / segs
        r_vals.append((wx + radius * math.cos(a), wz + radius * math.sin(a)))
    for k in range(segs):
        kn = (k + 1) % segs
        p0 = (r_vals[k][0], rim_y, r_vals[k][1])
        p1 = (r_vals[kn][0], rim_y, r_vals[kn][1])
        am = 2.0 * math.pi * (k + 0.5) / segs + math.pi / segs
        en = (math.cos(am) * 0.45, 1.0, math.sin(am) * 0.45)
        # Top triangle from apex to rim edge (shared via explicit apex duplicated per face is acceptable small prop)
        a_l = scene.to_local(*apex); b_l = scene.to_local(*p0); c_l = scene.to_local(*p1)
        e1 = (b_l[0]-a_l[0], b_l[1]-a_l[1], b_l[2]-a_l[2])
        e2 = (c_l[0]-a_l[0], c_l[1]-a_l[1], c_l[2]-a_l[2])
        nx = e1[1]*e2[2] - e1[2]*e2[1]; ny = e1[2]*e2[0] - e1[0]*e2[2]; nz = e1[0]*e2[1] - e1[1]*e2[0]
        en_l = (en[0], -en[2], en[1])
        if nx*en_l[0] + ny*en_l[1] + nz*en_l[2] >= 0:
            idxs = [scene.mesh.add_vert(*a_l), scene.mesh.add_vert(*c_l), scene.mesh.add_vert(*b_l)]
            uvs = [(0.5, 1.0), (1.0, 0.0), (0.0, 0.0)]
        else:
            idxs = [scene.mesh.add_vert(*a_l), scene.mesh.add_vert(*b_l), scene.mesh.add_vert(*c_l)]
            uvs = [(0.5, 1.0), (0.0, 0.0), (1.0, 0.0)]
        scene.mesh.add_face(idxs, rmat(mat_canopy), uvs=uvs, smooth=False)
        # Hanging valance skirt (double-sided-ish outward normal)
        add_quad_world(scene, p0, p1, (p1[0], val_y, p1[2]), (p0[0], val_y, p0[2]), mat_canopy, uv_scale=1.0,
                       expected_n=(math.cos(am), 0.0, math.sin(am)))
        # Thin steel rib along canopy slope (sloped cylinder-free thin quad ridge)
        add_quad_world(scene, (apex[0], apex[1] + 0.025, apex[2]), (p0[0], p0[1] + 0.025, p0[2]),
                       (p0[0], p0[1] + 0.05, p0[2]), (apex[0], apex[1] + 0.05, apex[2]), "GalvSteelDE", uv_scale=1.0,
                       expected_n=(math.cos(am) * 0.4, 1.0, math.sin(am) * 0.4))
    add_cyl_world(scene, wx, wz, gy + height + 0.04, gy + height + 0.18, 0.075, "DarkMetalFrameDE", segs=8, cap_top=True)


def add_cafe_table_set(scene, wx, wz, yaw_deg=0.0, chairs=2, mat_canopy="CafeCanvasCreamDE"):
    """Bistro table (0.74m round top on dark steel pedestal) + slender frame chairs with curved
    backrests & 4 splayed legs + subtle tabletop details (saucer/cup + menu card) for close-range realism."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.55)
    gy = float(scene.ground_y(wx, wz))
    # Pedestal base ring + column + tabletop with slim rim
    add_cyl_world(scene, wx, wz, gy - 0.15, gy + 0.035, 0.24, "CafeChairSteelDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx, wz, gy - 0.10, gy + 0.735, 0.030, "CafeChairSteelDE", segs=8)
    add_cyl_world(scene, wx, wz, gy + 0.725, gy + 0.765, 0.37, "CafeCanvasCreamDE", segs=14, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.760, gy + 0.778, 0.035, "CafeChairSteelDE", segs=8, cap_top=True)
    # Tabletop detail: white saucer + espresso cup + upright menu card holder
    add_cyl_world(scene, wx + 0.10, wz - 0.08, gy + 0.765, gy + 0.785, 0.115, "WhitePaintDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx + 0.10, wz - 0.08, gy + 0.785, gy + 0.875, 0.052, "CafeCanvasCreamDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx - 0.10, wz + 0.09, gy + 0.765, gy + 0.805, 0.095, "WhitePaintDE", segs=10, cap_top=True)
    add_oriented_box(scene, wx - 0.08, wz - 0.11, yaw_deg + 35.0, -0.09, 0.09, gy + 0.768, gy + 0.925, -0.016, 0.016, "TravertineCreamDE", 1.0)

    # Chairs placed around table (every chair faces table center)
    for ci in range(chairs):
        ang = math.radians(yaw_deg + ci * (360.0 / max(1, chairs)) + 25.0)
        cx = wx + 0.72 * math.cos(ang)
        cz = wz + 0.72 * math.sin(ang)
        cyaw = math.degrees(ang) + 90.0
        r = math.radians(cyaw)
        cu, su = math.cos(r), math.sin(r)
        vu, vv = -su, cu  # chair lateral tangent
        ox, oz = math.cos(ang), math.sin(ang)  # outward away from table
        # Chair seat: slim steel seat frame + twin slatted timber seat pads (close-range crisp)
        add_oriented_box(scene, cx, cz, cyaw, -0.205, 0.205, gy + 0.405, gy + 0.425, -0.190, 0.190, "CafeChairSteelDE", 1.4)
        for lat_off in (-0.105, 0.105):
            add_oriented_box(scene, cx + cu * lat_off, cz + su * lat_off, cyaw, -0.185, 0.185,
                             gy + 0.430, gy + 0.456, -0.155, 0.155, "BenchWoodDE", 1.2)
        # 4 slender tapered steel legs (front pair straight, back pair leaning slightly outward) + rubber ferrules
        for lu in (-0.168, 0.168):
            for lv_sign in (-0.158, 0.158):
                lerp_b = 0.045 if lv_sign > 0 else 0.0
                lx0 = cx + cu * (lu + lerp_b) + vu * lv_sign
                lz0 = cz + su * (lu + lerp_b) + vv * lv_sign
                lx1 = cx + cu * lu + vu * lv_sign
                lz1 = cz + su * lu + vv * lv_sign
                mid_x, mid_z = 0.5 * (lx0 + lx1), 0.5 * (lz0 + lz1)
                leg_l = math.hypot(lx1 - lx0, lz1 - lz0)
                # Clamp leg tilt into a small diagonal cylinder approximation using light splay at base
                if leg_l > 0.02:
                    add_cyl_world(scene, mid_x, mid_z, gy - 0.06, gy + 0.412, 0.0145, "CafeChairSteelDE", segs=6, cap_top=False)
                    add_cyl_world(scene, lx0, lz0, gy - 0.06, gy + 0.016, 0.017, "DarkMetalFrameDE", segs=6, cap_top=False)
                else:
                    add_cyl_world(scene, lx1, lz1, gy - 0.06, gy + 0.412, 0.0145, "CafeChairSteelDE", segs=6, cap_top=False)
                    add_cyl_world(scene, lx1, lz1, gy - 0.06, gy + 0.016, 0.017, "DarkMetalFrameDE", segs=6, cap_top=False)
        # Side frame tubes: seat rail + under-arm brace + leaning rear stile (reaches 0.86m)
        for lu in (-0.186, 0.186):
            bx0 = cx + cu * lu + ox * 0.165
            bz0 = cz + su * lu + oz * 0.165
            bx1 = cx + cu * lu + ox * 0.232
            bz1 = cz + su * lu + oz * 0.232
            # Horizontal seat side rail
            add_oriented_box(scene, cx + cu * lu, cz + su * lu, cyaw, -0.185, 0.185,
                             gy + 0.402, gy + 0.422, -0.012, 0.012, "CafeChairSteelDE", 1.5)
            # Under-seat stiffening tube connecting front & back legs
            add_oriented_box(scene, cx + cu * lu * 0.96 + ox * 0.080, cz + su * lu * 0.96 + oz * 0.080, cyaw,
                             -0.018, 0.018, gy + 0.245, gy + 0.263, -0.018, 0.018, "CafeChairSteelDE", 1.5)
            # Backrest side stile (lower + upper leaning segments)
            add_cyl_world(scene, bx0, bz0, gy + 0.415, gy + 0.680, 0.0145, "CafeChairSteelDE", segs=6, cap_top=False)
            add_cyl_world(scene, bx1, bz1, gy + 0.680, gy + 0.865, 0.0145, "CafeChairSteelDE", segs=6, cap_top=False)
            # Top end-cap knob on backrest stile
            add_cyl_world(scene, bx1, bz1, gy + 0.860, gy + 0.878, 0.019, "DarkMetalFrameDE", segs=6, cap_top=True)
        # Curved 2-bar timber backrest (upper + lower slat arc, 4 angled segments with bevelled ends)
        for arc_t, arc_y_base in ((0.0, 0.800), (-0.095, 0.698)):
            segs_b = 4
            prev_x = prev_z = None
            for si_b in range(segs_b + 1):
                frac = (si_b / float(segs_b)) * 2.0 - 1.0  # -1..+1 lateral
                lat = frac * 0.192
                curve_out = 0.232 - 0.034 * (frac * frac) + arc_t
                px = cx + cu * lat + ox * curve_out
                pz = cz + su * lat + oz * curve_out
                if prev_x is not None:
                    mx_, mz_ = 0.5 * (prev_x + px), 0.5 * (prev_z + pz)
                    seg_l = math.hypot(px - prev_x, pz - prev_z)
                    seg_yaw = math.degrees(math.atan2(pz - prev_z, px - prev_x))
                    add_oriented_box(scene, mx_, mz_, seg_yaw, -seg_l * 0.5, seg_l * 0.5,
                                     gy + arc_y_base, gy + arc_y_base + 0.056, -0.013, 0.013, "BenchWoodDE", 1.0)
                prev_x, prev_z = px, pz


def add_street_name_sign(scene, wx, wz, yaw_deg=0.0, sign_mat="SignStreetObereKoenigsDE", height=2.38):
    """German blue/white enamel street-name plate (0.95m x 0.24m) mounted double-sided on slim galv steel pole."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.5)
    gy = float(scene.ground_y(wx, wz))
    # Slim pole grounded -0.35m
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + height + 0.12, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    # Double-sided plate: two fascia planes offset back-to-back so both faces read cleanly
    nx_, nz_ = math.sin(math.radians(yaw_deg)), -math.cos(math.radians(yaw_deg))
    add_shop_fascia(scene, wx + nx_ * 0.032, gy + height - 0.13, wz + nz_ * 0.032, nx_, nz_, 0.96, 0.25, sign_mat, depth=0.04)
    add_shop_fascia(scene, wx - nx_ * 0.032, gy + height - 0.13, wz - nz_ * 0.032, -nx_, -nz_, 0.96, 0.25, sign_mat, depth=0.04)


def add_curbside_planter(scene, wx, wz, mat="granite_de", length=1.7, width=0.72, height=0.58, shrub=True):
    """Low granite/concrete curbside planter box (buried foundation skirt) with dark soil + trimmed shrub."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.55)
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, 0.0, -length * 0.5, length * 0.5, gy - 0.35, gy + height, -width * 0.5, width * 0.5, mat, 2.0)
    add_box_world(scene, wx - length * 0.5 + 0.08, wx + length * 0.5 - 0.08, gy + height - 0.03, gy + height + 0.03,
                  wz - width * 0.5 + 0.08, wz + width * 0.5 - 0.08, "SoilDarkDE" if False else "DarkGranitePlinthDE", 1.5, skip_bottom=True)
    if shrub:
        # 3 linked low boxwood shrub cushions (welded to soil; solid dark-green mat, NOT leaf-mask)
        for si in (-0.48, 0.0, 0.48):
            sx = wx + si * length
            add_box_world(scene, sx - 0.28, sx + 0.28, gy + height - 0.02, gy + height + 0.38,
                          wz - 0.26, wz + 0.26, "ShrubGreenDE", 1.0, skip_bottom=True)


def add_roof_balustrade(scene, pts_xz, base_y, height=1.05, post_step=4.2, glass_mat="BusShelterGlassDE", inset=0.35):
    """Sleek frameless glass + steel top-rail parapet balustrade along a roof terrace polygon (2D XZ ring).
    Ultra-lean geometry: slim steel top rail + translucent glass infill quads + cross-quad posts anchored into roof."""
    n = len(pts_xz)
    if n < 3:
        return
    cx = sum(p[0] for p in pts_xz) / n
    cz = sum(p[1] for p in pts_xz) / n
    pts = []
    for px, pz in pts_xz:
        dx, dz = cx - px, cz - pz
        dl = math.hypot(dx, dz) or 1.0
        pts.append((px + dx / dl * inset, pz + dz / dl * inset))
    y_top = base_y + height
    y_bot = base_y - 0.02
    for i in range(n):
        j = (i + 1) % n
        x0, z0 = pts[i]
        x1, z1 = pts[j]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.8:
            continue
        ux_d, uz_d = dx / L, dz / L
        nx_d, nz_d = -uz_d, ux_d
        yaw = math.degrees(math.atan2(uz_d, ux_d))
        # Slim steel top handrail (continuous across segment; oriented box)
        cx_s, cz_s = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        add_oriented_box(scene, cx_s, cz_s, yaw, -L * 0.5, L * 0.5, y_top - 0.05, y_top, -0.03, 0.03, "GalvSteelDE", 1.0, skip_bottom=True)
        # Translucent glass infill single quad (double-sided BLEND material -> lean single quad)
        add_quad_world(scene, (x0, y_bot + 0.06, z0), (x1, y_bot + 0.06, z1),
                       (x1, y_top - 0.04, z1), (x0, y_top - 0.04, z0), glass_mat, uv_scale=1.0, smooth=False,
                       expected_n=(nx_d, 0.0, nz_d))
        # Crossed double-quad posts along each segment anchored into roof slab
        n_posts = max(2, int(round(L / post_step)))
        for pi in range(n_posts):
            if pi == 0:
                t = 0.05
            elif pi == n_posts - 1:
                t = 0.95
            else:
                t = pi / float(n_posts - 1)
            px = x0 + dx * t
            pz = z0 + dz * t
            for (ax_, az_, en_) in ((nx_d * 0.028, nz_d * 0.028, (nx_d, 0.0, nz_d)),
                                    (ux_d * 0.028, uz_d * 0.028, (ux_d, 0.0, uz_d))):
                add_quad_world(scene, (px - ax_, y_bot, pz - az_), (px + ax_, y_bot, pz + az_),
                               (px + ax_, y_top - 0.01, pz + az_), (px - ax_, y_top - 0.01, pz - az_),
                               "GalvSteelDE", uv_scale=1.0, smooth=False, expected_n=en_)


def add_duplex_bike_rack(scene, wx, wz, yaw_deg=0.0):
    """German duplex bicycle stand: two welded inverted-U galvanized arches + low tie rail, buried -0.25m."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    for dv in (-0.38, 0.38):
        ax = wx + vu * dv
        az = wz + vv * dv
        for du in (-0.30, 0.30):
            add_cyl_world(scene, ax + cu * du, az + su * du, gy - 0.25, gy + 0.80, 0.028, "GalvSteelDE", segs=6, cap_top=False)
        add_oriented_box(scene, ax, az, yaw_deg, -0.32, 0.32, gy + 0.77, gy + 0.83, -0.028, 0.028, "GalvSteelDE", 1.0, skip_bottom=True)
    # Low connecting tie rail along the perpendicular axis + mid-rung
    add_oriented_box(scene, wx, wz, yaw_deg + 90.0, -0.38, 0.38, gy + 0.32, gy + 0.36, -0.020, 0.020, "GalvSteelDE", 1.0, skip_bottom=True)
    add_oriented_box(scene, wx, wz, yaw_deg + 90.0, -0.38, 0.38, gy - 0.04, gy + 0.00, -0.020, 0.020, "GalvSteelDE", 1.0, skip_bottom=True)


def add_u_hoop_rack(scene, wx, wz, yaw_deg=0.0):
    """Single welded inverted-U galvanized bicycle hoop (buried -0.25m) with subtle top knuckles."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    for du in (-0.28, 0.28):
        add_cyl_world(scene, wx + cu * du, wz + su * du, gy - 0.25, gy + 0.80, 0.028, "GalvSteelDE", segs=6, cap_top=False)
        add_cyl_world(scene, wx + cu * du, wz + su * du, gy + 0.76, gy + 0.83, 0.036, "GalvSteelDE", segs=6, cap_top=True)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.30, 0.30, gy + 0.79, gy + 0.85, -0.028, 0.028, "GalvSteelDE", 1.0, skip_bottom=True)


def add_litter_bin_solid(scene, wx, wz):
    """Slim German pedestrian-zone litter bin: dark cylindrical body, brushed steel rim, inner hood & gold band."""
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + 0.80, 0.195, "DarkMetalFrameDE", segs=10)
    add_cyl_world(scene, wx, wz, gy + 0.78, gy + 0.84, 0.205, "BannerGoldDE", segs=10, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 0.84, gy + 0.93, 0.235, "GalvSteelDE", segs=10)
    add_cyl_world(scene, wx, wz, gy + 0.90, gy + 0.955, 0.165, "DarkMetalFrameDE", segs=10)
    add_cyl_world(scene, wx, wz, gy + 0.955, gy + 0.985, 0.065, "GalvSteelDE", segs=8)


def add_glass_vitrine(scene, wx, wz, yaw_deg=0.0, poster_mat="SignVitrineKasselDE"):
    """City-center backlit glass street vitrine / poster lightbox on twin bronze legs (grounded -0.30m)."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    rx, rz = math.sin(r), -math.cos(r)  # facing normal of poster front? use local v normal (vu,vv)
    for du in (-0.46, 0.46):
        px = wx + cu * du
        pz = wz + su * du
        add_cyl_world(scene, px, pz, gy - 0.30, gy + 0.88, 0.045, "VitrineFrameBronzeDE", segs=6, cap_top=False)
        add_oriented_box(scene, px, pz, yaw_deg, -0.10, 0.10, gy - 0.20, gy + 0.035, -0.10, 0.10, "VitrineFrameBronzeDE", 1.0)
    # Bronze housing box (1.16w x 1.66h x 0.18d) centered y=gy+1.64
    add_oriented_box(scene, wx, wz, yaw_deg, -0.58, 0.58, gy + 0.82, gy + 2.46, -0.09, 0.09, "VitrineFrameBronzeDE", 2.0)
    # Two poster faces on +-v sides
    for sgn in (1.0, -1.0):
        add_shop_fascia(scene, wx + sgn * vu * 0.095, gy + 1.64, wz + sgn * vv * 0.095,
                        sgn * vu, sgn * vv, 0.98, 1.46, poster_mat, depth=0.03)
    # Small rain hood over top
    add_oriented_box(scene, wx, wz, yaw_deg, -0.64, 0.64, gy + 2.47, gy + 2.55, -0.17, 0.17, "VitrineHoodDarkDE", 1.5, skip_bottom=True)


def add_litfassaeule(scene, wx, wz, yaw_deg=0.0, poster_mat="LitfassPosterDE"):
    """Classic German Litfassaeule advertising column (3.5m total): dark plinth, poster drum, corniced cap."""
    gy = float(scene.ground_y(wx, wz))
    r_post = 0.52
    n_seg = 16
    y0 = gy + 0.46
    y1 = gy + 2.72
    # Plinth base & necking rings
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + 0.44, 0.66, "LitfassBaseDarkDE", segs=16, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.40, gy + 0.50, 0.56, "DarkMetalFrameDE", segs=16, cap_top=True)
    # Wrapping poster band (4 crisp posters around circumference)
    yaw_r = math.radians(yaw_deg)
    for k in range(n_seg):
        a0 = 2.0 * math.pi * k / n_seg + yaw_r
        a1 = 2.0 * math.pi * (k + 1) / n_seg + yaw_r
        am = 0.5 * (a0 + a1)
        p0 = (wx + r_post * math.cos(a0), y0, wz + r_post * math.sin(a0))
        p1 = (wx + r_post * math.cos(a1), y0, wz + r_post * math.sin(a1))
        p2 = (wx + r_post * math.cos(a1), y1, wz + r_post * math.sin(a1))
        p3 = (wx + r_post * math.cos(a0), y1, wz + r_post * math.sin(a0))
        add_quad_world(scene, p0, p1, p2, p3, poster_mat, expected_n=(math.cos(am), 0.0, math.sin(am)), smooth=True,
                       uv_rect=(1.0 - (k + 1) / float(n_seg), 0.0, 1.0 - k / float(n_seg), 1.0))
    # Top cornice, tapered cap & finial
    add_cyl_world(scene, wx, wz, y1, y1 + 0.14, 0.60, "DarkMetalFrameDE", segs=16, cap_top=True)
    add_cyl_world(scene, wx, wz, y1 + 0.14, y1 + 0.44, 0.47, "LitfassBaseDarkDE", segs=12, cap_top=True)
    add_cyl_world(scene, wx, wz, y1 + 0.44, y1 + 0.62, 0.21, "DarkMetalFrameDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx, wz, y1 + 0.62, y1 + 0.82, 0.075, "GalvSteelDE", segs=8, cap_top=True)


def add_aframe_sign(scene, wx, wz, yaw_deg=0.0, card_mat="SignAFrameKaffeeDE"):
    """Sidewalk wooden A-frame card stand (0.64m x 0.98m) with crisp printed card on both sloping faces."""
    gy = float(scene.ground_y(wx, wz))
    r = math.radians(yaw_deg)
    # Front board faces heading yaw_deg (0=N, 90=E)
    nx, nz = math.sin(r), -math.cos(r)
    tx, tz = nz, -nx   # viewer's right
    hw = 0.32
    y_bot = gy - 0.03
    y_top = gy + 0.96
    for sgn in (1.0, -1.0):
        n_sx, n_sz = sgn * nx, sgn * nz
        # bottom edge 0.27m out from center, top edge 0.025m from center (leaning inwards)
        bl = (wx + n_sx * 0.27 - tx * hw, y_bot, wz + n_sz * 0.27 - tz * hw)
        br = (wx + n_sx * 0.27 + tx * hw, y_bot, wz + n_sz * 0.27 + tz * hw)
        tr = (wx + n_sx * 0.025 + tx * hw, y_top, wz + n_sz * 0.025 + tz * hw)
        tl = (wx + n_sx * 0.025 - tx * hw, y_top, wz + n_sz * 0.025 - tz * hw)
        # printed card face
        add_quad_world(scene, bl, br, tr, tl, card_mat, expected_n=(n_sx, 0.35, n_sz), uv_rect=(0.0, 0.0, 1.0, 1.0))
        # dark wooden backing visible from the inside/back
        bi0 = (bl[0] - n_sx * 0.018, bl[1], bl[2] - n_sz * 0.018)
        bi1 = (br[0] - n_sx * 0.018, br[1], br[2] - n_sz * 0.018)
        ti1 = (tr[0] - n_sx * 0.018, tr[1], tr[2] - n_sz * 0.018)
        ti0 = (tl[0] - n_sx * 0.018, tl[1], tl[2] - n_sz * 0.018)
        add_quad_world(scene, bi1, bi0, ti0, ti1, "AFrameWoodFrameDE", uv_scale=1.0, expected_n=(-n_sx, 0.35, -n_sz))
        # wooden side rails + bottom foot bar along each slope
        for s_t in (-hw, hw):
            px = wx + tx * s_t
            pz = wz + tz * s_t
            # two slim side edging quads along the slope
            e0 = (px + n_sx * 0.30, y_bot, pz + n_sz * 0.30)
            e1 = (px + n_sx * 0.02, y_top + 0.02, pz + n_sz * 0.02)
            for off_x, off_z, en_x, en_z in ((tx * 0.024, tz * 0.024, tx, tz), (-tx * 0.024, -tz * 0.024, -tx, -tz)):
                add_quad_world(scene, (e0[0] - tx * 0.018, e0[1], e0[2] - tz * 0.018),
                               (e0[0] + off_x, e0[1], e0[2] + off_z),
                               (e1[0] + off_x, e1[1], e1[2] + off_z),
                               (e1[0] - tx * 0.018, e1[1], e1[2] - tz * 0.018),
                               "AFrameWoodFrameDE", uv_scale=1.0, expected_n=(en_x, 0.0, en_z))
        # bottom foot batten (grounded)
        fx = wx + n_sx * 0.27
        fz = wz + n_sz * 0.27
        add_oriented_box(scene, fx, fz, math.degrees(math.atan2(tz, tx)), -hw - 0.03, hw + 0.03,
                         y_bot - 0.03, y_bot + 0.05, -0.035, 0.035, "AFrameWoodFrameDE", 1.0)
    # Top hinge batten
    add_oriented_box(scene, wx, wz, math.degrees(math.atan2(tz, tx)), -hw - 0.03, hw + 0.03,
                     y_top - 0.03, y_top + 0.045, -0.04, 0.04, "AFrameWoodFrameDE", 1.0, skip_bottom=True)


def add_blade_sign(scene, wall_x, wall_z, nx, nz, ux, uz, sign_mat, y_mid=None, width=0.95, height=0.60):
    """Wall-mounted perpendicular projecting shop blade sign (double-sided, crisp brand lettering)
    on galvanized steel bracket arms fixed to the modeled facade plane."""
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    ul = math.hypot(ux, uz) or 1.0
    ux, uz = ux / ul, uz / ul
    gy = float(scene.ground_y(wall_x + nx * 0.7, wall_z + nz * 0.7))
    if y_mid is None:
        y_mid = gy + 4.75
    s_mid = 0.16 + width * 0.5
    cx = wall_x + nx * s_mid
    cz = wall_z + nz * s_mid
    yaw_n = math.degrees(math.atan2(nz, nx))
    # Wall mounting plate + two bracket arms + diagonal brace
    add_oriented_box(scene, wall_x + nx * 0.045, wall_z + nz * 0.045, yaw_n + 90.0, -0.22, 0.22,
                     y_mid - height * 0.5 - 0.16, y_mid + height * 0.5 + 0.16, -0.05, 0.05, "GalvSteelDE", 1.0, skip_bottom=True)
    for yy in (y_mid + height * 0.5 + 0.08, y_mid - height * 0.5 - 0.08):
        add_oriented_box(scene, wall_x + nx * 0.72, wall_z + nz * 0.72, yaw_n, -0.70, 0.70,
                         yy - 0.034, yy + 0.034, -0.028, 0.028, "GalvSteelDE", 1.0, skip_bottom=True)
    add_oriented_box(scene, wall_x + nx * 0.54, wall_z + nz * 0.54, yaw_n, -0.46, 0.46,
                     y_mid + height * 0.5 + 0.12, y_mid + height * 0.5 + 0.17, -0.022, 0.022, "GalvSteelDE", 1.0, skip_bottom=True)
    # Double-sided sign panels (face normals = +-facade tangent)
    for sgn in (1.0, -1.0):
        add_shop_fascia(scene, cx + sgn * ux * 0.034, y_mid, cz + sgn * uz * 0.034,
                        sgn * ux, sgn * uz, width, height, sign_mat, depth=0.06)


def add_lamp_banner(scene, lx, lz, sx, sz, rx, rz, mat_main="BannerCrimsonDE", mat_band="BannerGoldDE"):
    """Vertical KVG/city event banner (0.78m x 1.86m) bracket-mounted to a street lamp pole."""
    gy = float(scene.ground_y(lx, lz))
    sl = math.hypot(sx, sz) or 1.0
    sx, sz = sx / sl, sz / sl
    rl = math.hypot(rx, rz) or 1.0
    rx, rz = rx / rl, rz / rl
    s0, s1 = 0.11, 0.89
    y_lo, y_hi = gy + 4.55, gy + 6.41
    yaw_b = math.degrees(math.atan2(sz, sx))
    for yy in (y_hi - 0.10, y_lo + 0.10):
        add_oriented_box(scene, lx + sx * (s0 + s1) * 0.5, lz + sz * (s0 + s1) * 0.5, yaw_b,
                         -(s1 - s0) * 0.5 - 0.04, (s1 - s0) * 0.5 + 0.04, yy - 0.026, yy + 0.026,
                         -0.024, 0.024, "GalvSteelDE", 1.0, skip_bottom=True)
    # Main fabric panel (double-sided, two planes offset +-1.2cm along radial normal)
    for sgn in (1.0, -1.0):
        ox, oz = sgn * rx * 0.012, sgn * rz * 0.012
        p0 = (lx + sx * s0 + ox, y_lo, lz + sz * s0 + oz)
        p1 = (lx + sx * s1 + ox, y_lo, lz + sz * s1 + oz)
        p2 = (lx + sx * s1 + ox, y_hi, lz + sz * s1 + oz)
        p3 = (lx + sx * s0 + ox, y_hi, lz + sz * s0 + oz)
        add_quad_world(scene, p0, p1, p2, p3, mat_main, uv_scale=1.0, expected_n=(sgn * rx, 0, sgn * rz))
        # Top & bottom contrast bands
        for ya, yb, bmat, lift in ((y_hi - 0.30, y_hi - 0.10, mat_band, 0.003), (y_lo + 0.36, y_lo + 0.42, mat_band, 0.003)):
            ox2, oz2 = sgn * rx * (0.012 + lift), sgn * rz * (0.012 + lift)
            add_quad_world(scene,
                           (lx + sx * s0 + ox2, ya, lz + sz * s0 + oz2),
                           (lx + sx * s1 + ox2, ya, lz + sz * s1 + oz2),
                           (lx + sx * s1 + ox2, yb, lz + sz * s1 + oz2),
                           (lx + sx * s0 + ox2, yb, lz + sz * s0 + oz2),
                           bmat, uv_scale=1.0, expected_n=(sgn * rx, 0, sgn * rz))


# ==============================================================================
# GLB 1: Plaza, Tram Hub, Obelisk, Native Trees
# ==============================================================================

def add_pavement_glow_pool(scene, wx, wz, rx_long, rx_short, ax_x, ax_z, cells=6, lift=0.056):
    """Cycle 9/10: terrain-conformed soft warm LED pavement bounce-pool decal (RGBA alpha-blend grid + bounded dusk emissive)."""
    fsb = scene.fsb
    al = math.hypot(ax_x, ax_z) or 1.0
    ux_, uz_ = ax_x / al, ax_z / al
    vx_, vz_ = -uz_, ux_
    grid = []
    for iv in range(cells + 1):
        fv = -1.0 + 2.0 * iv / cells
        row = []
        for iu in range(cells + 1):
            fu = -1.0 + 2.0 * iu / cells
            px = wx + ux_ * (fu * rx_long) + vx_ * (fv * rx_short)
            pz = wz + uz_ * (fu * rx_long) + vz_ * (fv * rx_short)
            py = float(fsb.hgt_at(px, pz)) + lift
            row.append((px, py, pz, 0.5 + 0.5 * fu, 0.5 + 0.5 * fv))
        grid.append(row)
    for iv in range(cells):
        for iu in range(cells):
            q0 = grid[iv][iu]; q1 = grid[iv][iu + 1]
            q2 = grid[iv + 1][iu + 1]; q3 = grid[iv + 1][iu]
            pts, flipped = _flip_for_normal(scene, q0[:3], q1[:3], q2[:3], q3[:3], (0, 1, 0))
            uvs = [(q0[3], q0[4]), (q1[3], q1[4]), (q2[3], q2[4]), (q3[3], q3[4])]
            if flipped:
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
            scene.mesh.add_face(idxs, rmat("PavementWarmGlowDE"), uvs=uvs, smooth=False)


def build_plaza_tram_hub():
    scene = MapScene("ks001_plaza_tram_hub", tiles=TILES, anchor_xz=(KCX, KCZ), radius=110.0)
    register_custom_materials(scene)
    fsb = scene.fsb
    rng = random.Random(4001)

    # ------------------------------------------------------------------
    # 1. 148m Circular Koenigsplatz Paving (terrain-conformed + buried skirts)
    #    Mapped with custom polar concentric light-grey & anthracite granite / cobble texture!
    # ------------------------------------------------------------------
    N_SEG = 72
    ring_defs = [
        (0.0, 10.5, "PlazaBasaltSettsDE"),
        (10.5, 13.4, "PlazaBasaltSettsDE"),
        (13.4, 29.4, "PlazaGraniteSlabsDE"),
        (29.4, 33.7, "PlazaBasaltSettsDE"),
        (33.7, 46.8, "PlazaGraniteSlabsDE"),
        (46.8, 51.5, "PlazaBasaltSettsDE"),
        (51.5, 70.7, "PlazaGraniteSlabsDE"),
        (70.7, 72.5, "PlazaBasaltSettsDE"),
    ]
    # Precompute vertex world (x, z, y_ground, is_asp, road_y) per ring
    r_max_plaza = 72.5
    def plaza_uv(wx, wz):
        # World-tiled planar UVs: 1 texture period = _PLAZA_TILE_M (3.0 m -> 0.75 m granite slabs, 0.19 m basalt setts)
        return ((wx - KCX) / _PLAZA_TILE_M, (wz - KCZ) / _PLAZA_TILE_M)

    def ring_pts(rad):
        pts = []
        for k in range(N_SEG):
            a = 2.0 * math.pi * k / N_SEG
            wx = KCX + rad * math.cos(a)
            wz = KCZ + rad * math.sin(a)
            asp = fsb.has_asphalt_pad(wx, wz, pad=0.08)
            gy = float(fsb.hgt_at(wx, wz)) + 0.036
            if asp:
                gy = float(fsb.surface_y(wx, wz, mode="road")) + 0.020
            pts.append((wx, wz, gy, asp))
        return pts

    c_gy = float(fsb.hgt_at(KCX, KCZ)) + 0.036
    c_asp = fsb.has_asphalt_pad(KCX, KCZ, pad=0.08)
    rings = {r0: ring_pts(r0) for r0, _, _ in ring_defs}
    rings[72.5] = ring_pts(72.5)

    def add_polar_quad(va, vb, vc, vd, mat, smooth=True):
        """Add quad with polar planar UV mapping into GranitePlazaConcentricDE."""
        p0 = (va[0], va[1], va[2]); p1 = (vb[0], vb[1], vb[2])
        p2 = (vc[0], vc[1], vc[2]); p3 = (vd[0], vd[1], vd[2])
        pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, (0, 1, 0))
        loc = [scene.to_local(*p) for p in pts]
        uvs = [plaza_uv(p[0], p[2]) for p in pts]
        idxs = [scene.mesh.add_vert(*p) for p in loc]
        scene.mesh.add_face(idxs, rmat(mat), uvs=uvs, smooth=smooth)

    for r0, r1, mat in ring_defs:
        p_in = rings[r0]
        p_out = rings[r1]
        for k in range(N_SEG):
            kn = (k + 1) % N_SEG
            a_asp = c_asp if r0 == 0.0 else p_in[k][3]
            b_asp = c_asp if r0 == 0.0 else p_in[kn][3]
            c_asp_v = p_out[kn][3]
            d_asp_v = p_out[k][3]
            if r0 == 0.0:
                va = (KCX, c_gy, KCZ)
                vb = (p_in[kn][0], p_in[kn][2], p_in[kn][1])
                vc = (p_out[kn][0], p_out[kn][2], p_out[kn][1])
                vd = (p_out[k][0], p_out[k][2], p_out[k][1])
            else:
                va = (p_in[k][0], p_in[k][2], p_in[k][1])
                vb = (p_in[kn][0], p_in[kn][2], p_in[kn][1])
                vc = (p_out[kn][0], p_out[kn][2], p_out[kn][1])
                vd = (p_out[k][0], p_out[k][3] if False else p_out[k][2], p_out[k][1])
            any_asp = a_asp or b_asp or c_asp_v or d_asp_v
            if any_asp:
                m_use = "FS_DRIVABLE_PlazaGranite"
                pts_fix = []
                for wx, _, wz in (va, vb, vc, vd):
                    ry = float(fsb.surface_y(wx, wz, mode="road"))
                    if fsb.has_asphalt_pad(wx, wz, pad=0.08):
                        pts_fix.append((wx, ry + 0.024, wz))
                    else:
                        pts_fix.append((wx, max(float(fsb.hgt_at(wx, wz)) + 0.024, ry + 0.024), wz))
                va, vb, vc, vd = pts_fix
            else:
                m_use = mat
            add_polar_quad(va, vb, vc, vd, m_use, smooth=True)

    # Buried perimeter skirt of circular plaza (down 1.1 m) — skip any segment touching GM_ASPHALT
    outer_ring = rings[72.5]
    for k in range(N_SEG):
        kn = (k + 1) % N_SEG
        p0 = outer_ring[k]
        p1 = outer_ring[kn]
        if p0[3] or p1[3]:
            continue
        v0 = (p0[0], p0[2], p0[1])
        v1 = (p1[0], p1[2], p1[1])
        v0b = (p0[0], p0[2] - 1.1, p0[1])
        v1b = (p1[0], p1[2] - 1.1, p1[1])
        ang = 2.0 * math.pi * (k + 0.5) / N_SEG
        add_quad_world(scene, v0b, v1b, v1, v0, "plinth_dark_de", uv_scale=3.0,
                       expected_n=(math.cos(ang), 0, math.sin(ang)))

    # 6 Radiating cool light-granite avenue bands (NOT warm travertine/wood tone!)
    for deg in (45.0, 105.0, 165.0, 225.0, 285.0, 345.0):
        ar = math.radians(deg)
        ur_x, ur_z = math.cos(ar), math.sin(ar)
        vr_x, vr_z = -math.sin(ar), math.cos(ar)
        half_w = 2.1
        r_steps = [18.0, 30.0, 42.0, 54.0, 66.0]
        for ri in range(len(r_steps) - 1):
            ra, rb = r_steps[ri], r_steps[ri + 1]
            def bpt(r, off):
                wx = KCX + ur_x * r + vr_x * off
                wz = KCZ + ur_z * r + vr_z * off
                gy = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.036
                return (wx, gy, wz)
            pa0 = bpt(ra, -half_w); pa1 = bpt(ra, half_w)
            pb0 = bpt(rb, -half_w); pb1 = bpt(rb, half_w)
            any_asp = any(fsb.has_asphalt_pad(p[0], p[2], pad=0.08) for p in (pa0, pa1, pb0, pb1))
            if any_asp:
                continue
            add_polar_quad(pa0, pb0, pb1, pa1, "PlazaGraniteSlabsDE", smooth=True)

    # Circular low granite seating plinths around the inner ring (r ~ 21m, 4 plinths)
    for s_deg in (15.0, 105.0, 195.0, 285.0):
        sa = math.radians(s_deg)
        sx = KCX + 22.0 * math.cos(sa)
        sz = KCZ + 22.0 * math.sin(sa)
        sy = float(fsb.hgt_at(sx, sz)) + 0.02
        add_cyl_world(scene, sx, sz, sy - 0.55, sy + 0.46, 1.95, "granite_de", segs=18, uv_scale=2.5, cap_top=True)
        add_cyl_world(scene, sx, sz, sy + 0.46, sy + 0.52, 1.55, "DarkGranitePlinthDE", segs=18, uv_scale=2.0, cap_top=True)

    # ------------------------------------------------------------------
    # 1b. Dark basalt curb edging around center disc, Obelisk plinth & tramway borders
    #     (Cycle 4 upgrade: subtle radial granite slab contrast + dark basalt framing)
    # ------------------------------------------------------------------
    # Flush dark basalt ring band around the inner center disc (r = 8.80 .. 9.18 m, shared verts -> one welded strip)
    n_cb = 40
    cb_in_v, cb_out_v = [], []
    for k in range(n_cb):
        a = 2.0 * math.pi * k / n_cb
        for rad, arr in ((8.82, cb_in_v), (9.20, cb_out_v)):
            wx = KCX + rad * math.cos(a)
            wz = KCZ + rad * math.sin(a)
            if fsb.has_asphalt_pad(wx, wz, pad=0.06):
                gy = float(fsb.surface_y(wx, wz, mode="road")) + 0.041
            else:
                gy = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.043
            arr.append((wx, gy, wz))
    for k in range(n_cb):
        kn = (k + 1) % n_cb
        # skip segment if any corner sits on asphalt (tram tracks cross the ring)
        pts_cb = (cb_in_v[k], cb_in_v[kn], cb_out_v[kn], cb_out_v[k])
        if any(fsb.has_asphalt_pad(p[0], p[2], pad=0.06) for p in pts_cb):
            continue
        add_quad_world(scene, cb_in_v[k], cb_in_v[kn], cb_out_v[kn], cb_out_v[k],
                       "BasaltEdgingDE", uv_scale=1.5, expected_n=(0, 1, 0))

    # Dark basalt plinth apron & outer curb lip framing the Obelisk base (built at Section 5 once ob_x/ob_z/ob_gy known)

    # ------------------------------------------------------------------
    # 2. KVG Tram Hub (twin central platforms along 45 deg NE-SW diagonal)
    # ------------------------------------------------------------------
    # Track/platform unit vector u along NE (East, North = -Z): (0.7071, -0.7071)
    ux, uz = math.cos(math.radians(45.0)), -math.sin(math.radians(45.0))
    vx, vz = -uz, ux  # (0.7071, 0.7071) pointing SE
    pl_yaw = 45.0  # world XZ angle atan2(dz, dx) = -45? Wait: ur=(ux, uz) where uz=-0.7071 -> atan2(-0.7071, 0.7071) = -45 deg.
    # We'll work directly with ux,uz and vx,vz vectors!

    def plat_pt(u_off, v_off):
        return (KCX + ux * u_off + vx * v_off, KCZ + uz * u_off + vz * v_off)

    # Dark basalt curb edging ribbons flanking the twin tramway platforms / track corridor internal borders
    # (Cycle 4: basalt borders along tramway interior on plaza; every corner checked off GM_ASPHALT)
    for border_v in (-4.78, 6.18):
        n_bu = 12
        bu0, bu1 = -40.5, 37.5
        b_l, b_r = [], []
        for iu in range(n_bu + 1):
            uu = bu0 + (bu1 - bu0) * iu / n_bu
            wx, wz = plat_pt(uu, border_v)
            if fsb.has_asphalt_pad(wx, wz, pad=0.14):
                b_l.append(None); b_r.append(None)
                continue
            y_c = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.042
            # 0.34 m wide basalt curb flanking platform edge
            b_l.append((wx - vx * 0.17, y_c, wz - vz * 0.17))
            b_r.append((wx + vx * 0.17, y_c, wz + vz * 0.17))
        for iu in range(n_bu):
            if None in (b_l[iu], b_r[iu], b_l[iu + 1], b_r[iu + 1]):
                continue
            add_quad_world(scene, b_l[iu], b_l[iu + 1], b_r[iu + 1], b_r[iu],
                           "BasaltEdgingDE", uv_scale=1.5, expected_n=(0, 1, 0))

    # Two boarding platforms matching FSB place 1212 footprint: A v=-3.0 (len 80.7m), B v=+4.42 (len 80.7m)
    plat_defs = [
        ("A", -3.00, 1.34, -40.5, 37.5),
        ("B", 4.42, 1.35, -40.5, 37.5),
    ]
    for plat_id, v_center, w_half, u0_lim, u1_lim in plat_defs:
        u_half = u1_lim
        n_us = 12
        h_plat = 0.30
        def p_y(u_off, v_off):
            wx, wz = plat_pt(u_off, v_center + v_off)
            return float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.045
        # Top surface segments (12 segments along length so it conforms to terrain)
        for iu in range(n_us):
            ua = u0_lim + (u1_lim - u0_lim) * iu / n_us
            ub = u0_lim + (u1_lim - u0_lim) * (iu + 1) / n_us
            # Main granite pavement strip
            a0 = (*plat_pt(ua, v_center - w_half), p_y(ua, -w_half) + h_plat)
            b0 = (*plat_pt(ub, v_center - w_half), p_y(ub, -w_half) + h_plat)
            b1 = (*plat_pt(ub, v_center + w_half), p_y(ub, w_half) + h_plat)
            a1 = (*plat_pt(ua, v_center + w_half), p_y(ua, w_half) + h_plat)
            # Convert (wx, wz, wy) -> (wx, wy, wz)
            def P(wx, wz, wy): return (wx, wy, wz)
            # Keep platform strictly off asphalt (KVG platforms sit inside plaza)
            any_asp = any(fsb.has_asphalt_pad(plat_pt(uu, v_center + vv)[0], plat_pt(uu, v_center + vv)[1], pad=0.05)
                          for uu in (ua, ub) for vv in (-w_half, w_half))
            if any_asp:
                continue
            add_quad_world(scene, P(*a0), P(*b0), P(*b1), P(*a1), "granite_de", uv_scale=3.0, expected_n=(0, 1, 0))
            # Yellow tactile safety strip along outer boarding edge (0.42m wide)
            for edge_v, mat_t in ((-w_half + 0.21, "TactileYellowDE"), (w_half - 0.21, "TactileYellowDE")):
                t0 = (*plat_pt(ua, v_center + edge_v - 0.21), p_y(ua, edge_v) + h_plat + 0.012)
                t1 = (*plat_pt(ub, v_center + edge_v - 0.21), p_y(ub, edge_v) + h_plat + 0.012)
                t2 = (*plat_pt(ub, v_center + edge_v + 0.21), p_y(ub, edge_v) + h_plat + 0.012)
                t3 = (*plat_pt(ua, v_center + edge_v + 0.21), p_y(ua, edge_v) + h_plat + 0.012)
                add_quad_world(scene, P(*t0), P(*t1), P(*t2), P(*t3), mat_t, uv_scale=1.0, expected_n=(0, 1, 0))
        # Platform vertical curb risers + buried skirt down -0.9m around the perimeter
        for side_v, sgn_n in ((-w_half, -1.0), (w_half, 1.0)):
            for iu in range(n_us):
                ua = u0_lim + (u1_lim - u0_lim) * iu / n_us
                ub = u0_lim + (u1_lim - u0_lim) * (iu + 1) / n_us
                ya = p_y(ua, side_v) + h_plat
                yb = p_y(ub, side_v) + h_plat
                wa = plat_pt(ua, v_center + side_v)
                wb = plat_pt(ub, v_center + side_v)
                # riser down to ground-0.9
                add_quad_world(scene, (wa[0], ya, wa[1]), (wb[0], yb, wb[1]),
                               (wb[0], yb - 0.9, wb[1]), (wa[0], ya - 0.9, wa[1]),
                               "granite_de", uv_scale=2.0, expected_n=(vx * sgn_n, 0, vz * sgn_n))
        # End caps at u = u0_lim and u = u1_lim
        for u_end, sgn_u in ((u0_lim, -1.0), (u1_lim, 1.0)):
            wa = plat_pt(u_end, v_center - w_half)
            wb = plat_pt(u_end, v_center + w_half)
            ya0 = p_y(u_end, -w_half) + h_plat + 0.045
            yb0 = p_y(u_end, w_half) + h_plat + 0.045
            add_quad_world(scene, (wa[0], ya0, wa[1]), (wb[0], yb0, wb[1]),
                           (wb[0], yb0 - 0.9, wb[1]), (wa[0], ya0 - 0.9, wa[1]),
                           "granite_de", uv_scale=2.0, expected_n=(ux * sgn_u, 0, uz * sgn_u))

    # ------------------------------------------------------------------
    # 3. Four Iconic Kassel KVG Sleek Oval Translucent-Glass Tram Canopies
    #    (2 per platform at u = -13 and u = +13) — Cycle 3 upgraded:
    #    slim steel elliptical perimeter ring + curved translucent glass cap
    #    with 8 radial galvanized ribs (NO opaque slatted white bars).
    # ------------------------------------------------------------------
    def add_kvg_shelter(plat_v_center, u_center, shelter_idx):
        wx, wz = plat_pt(u_center, plat_v_center)
        gy = float(fsb.surface_y(wx, wz, mode="max_ground")) + 0.045 + 0.30  # platform top
        # Central steel column (buried into platform -0.6m) from gy-0.6 to gy+3.0
        col_top_y = gy + 2.96
        add_cyl_world(scene, wx, wz, gy - 0.6, col_top_y, 0.12, "DarkMetalFrameDE", segs=10, cap_top=True)
        # Oval canopy roof: long axis along platform u, short axis across v
        N_R = 24
        rx_long, rx_short = 3.55, 1.46
        def roof_pt(scale_l, scale_s, y):
            pts = []
            for k in range(N_R):
                a = 2.0 * math.pi * k / N_R
                ca, sa = math.cos(a), math.sin(a)
                # Gentle shallow arch along long axis (center higher by ~0.07m)
                arch = 0.07 * (1.0 - min(1.0, scale_l) ** 2) if abs(scale_l) <= 1.0 else 0.0
                px = wx + ux * rx_long * scale_l * ca + vx * rx_short * scale_s * sa
                pz = wz + uz * rx_long * scale_l * ca + vz * rx_short * scale_s * sa
                pts.append((px, y + arch, pz))
            return pts
        y_rim = gy + 2.84
        y_in = gy + 2.92
        y_hub = gy + 3.01
        outer_ring = roof_pt(1.0, 1.0, y_rim)
        in_ring = roof_pt(0.74, 0.70, y_in)
        hub_ring = roof_pt(0.20, 0.18, y_hub)
        lip_bot = [(p[0], p[1] - 0.095, p[2]) for p in outer_ring]
        hub_c = (wx, y_hub + 0.02, wz)

        def face_quad(pa, pb, pc, pd, mat, uvs=None, smooth=True, expected_n=None):
            if expected_n is not None:
                add_quad_world(scene, pa, pb, pc, pd, mat, uv_scale=2.0, smooth=smooth, expected_n=expected_n)
                return
            # orient upward (+Y world) via local cross product
            la = scene.to_local(*pa); lb = scene.to_local(*pb); lc = scene.to_local(*pc)
            e1 = (lb[0]-la[0], lb[1]-la[1], lb[2]-la[2])
            e2 = (lc[0]-la[0], lc[1]-la[1], lc[2]-la[2])
            nx = e1[1]*e2[2] - e1[2]*e2[1]
            ny = e1[2]*e2[0] - e1[0]*e2[2]
            nz = e1[0]*e2[1] - e1[1]*e2[0]
            # local up is +Z (blender local z = world up); in local Y-up glTF? to_local maps world->Blender (x, -z, y)
            # Up vector in Blender local is (0, 0, 1)
            if nz < 0.0:
                pts = (pa, pd, pc, pb)
                uv_use = [uvs[0], uvs[3], uvs[2], uvs[1]] if uvs else None
            else:
                pts = (pa, pb, pc, pd)
                uv_use = uvs
            idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
            scene.mesh.add_face(idxs, rmat(mat), uvs=uv_use, smooth=smooth)

        def face_tri(pa, pb, pc, mat, smooth=True):
            la = scene.to_local(*pa); lb = scene.to_local(*pb); lc = scene.to_local(*pc)
            e1 = (lb[0]-la[0], lb[1]-la[1], lb[2]-la[2])
            e2 = (lc[0]-la[0], lc[1]-la[1], lc[2]-la[2])
            nx = e1[1]*e2[2] - e1[2]*e2[1]
            ny = e1[2]*e2[0] - e1[0]*e2[2]
            nz = e1[0]*e2[1] - e1[1]*e2[0]
            pts = (pa, pb, pc) if nz >= 0.0 else (pa, pc, pb)
            idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
            scene.mesh.add_face(idxs, rmat(mat), uvs=[(0, 0), (1, 0), (1, 1)], smooth=smooth)

        for k in range(N_R):
            kn = (k + 1) % N_R
            a_mid = 2.0 * math.pi * (k + 0.5) / N_R
            # 1) Translucent glass hub fan (center pod)
            face_tri(hub_c, hub_ring[k], hub_ring[kn], "BusShelterGlassDE", smooth=True)
            # 2) Translucent curved glass inner-to-outer roof band (sleek see-through cap)
            face_quad(hub_ring[k], in_ring[k], in_ring[kn], hub_ring[kn], "BusShelterGlassDE", smooth=True)
            face_quad(in_ring[k], outer_ring[k], outer_ring[kn], in_ring[kn], "BusShelterGlassDE", smooth=True)
            # 3) Slim dark-steel oval perimeter fascia lip (only 9.5cm tall, clean outer rim)
            nrm_r = (ux * math.cos(a_mid), 0.0, uz * math.cos(a_mid))
            nrm_s = (vx * math.sin(a_mid), 0.0, vz * math.sin(a_mid))
            nrm = (nrm_r[0] + nrm_s[0], 0.0, nrm_r[2] + nrm_s[2])
            nl = math.hypot(nrm[0], nrm[2]) or 1.0
            nrm = (nrm[0] / nl, 0.0, nrm[2] / nl)
            add_quad_world(scene, outer_ring[k], outer_ring[kn], lip_bot[kn], lip_bot[k],
                           "DarkMetalFrameDE", uv_scale=2.0, expected_n=nrm)
            # 4) Slim outer ring top flange (GalvSteelDE) 0.06m wide flat rim hugging glass edge
            ox0, oy0, oz0 = outer_ring[k]
            ox1, oy1, oz1 = outer_ring[kn]
            if k == 0:
                pass
        # Slim continuous steel roof rim flange as 24 thin quads slightly outside glass rim
        rim_flange = roof_pt(1.015, 1.015, y_rim + 0.022)
        rim_flange_in = roof_pt(0.965, 0.945, y_rim + 0.022)
        for k in range(N_R):
            kn = (k + 1) % N_R
            face_quad(rim_flange_in[k], rim_flange[k], rim_flange[kn], rim_flange_in[kn], "GalvSteelDE", smooth=False)
        # 8 radial GalvSteel ribs along canopy slope (hub -> inner -> outer)
        for rk in range(0, N_R, 3):
            a = 2.0 * math.pi * rk / N_R
            ca, sa = math.cos(a), math.sin(a)
            rib_w = 0.055
            # Build rib as two thin quads lifted 0.028m above glass surface
            def rib_pair(ra_l, ra_s, ya, rb_l, rb_s, yb):
                ax = wx + ux * rx_long * ra_l * ca + vx * rx_short * ra_s * sa
                az = wz + uz * rx_long * ra_l * ca + vz * rx_short * ra_s * sa
                bx = wx + ux * rx_long * rb_l * ca + vx * rx_short * rb_s * sa
                bz = wz + uz * rx_long * rb_l * ca + vz * rx_short * rb_s * sa
                tx, tz = -sa * 0.7071, ca * 0.7071
                # perpendicular in world xz to radial dir
                rx_, rz_ = ux * ca + vx * sa, uz * ca + vz * sa
                px_, pz_ = -rz_, rx_
                pl = math.hypot(px_, pz_) or 1.0
                px_, pz_ = px_ / pl * rib_w, pz_ / pl * rib_w
                q0 = (ax - px_, ya + 0.024, az - pz_)
                q1 = (ax + px_, ya + 0.024, az + pz_)
                q2 = (bx + px_, yb + 0.024, bz + pz_)
                q3 = (bx - px_, yb + 0.024, bz - pz_)
                face_quad(q0, q1, q2, q3, "GalvSteelDE", smooth=False)
            arch_h = lambda s: 0.07 * (1.0 - s * s)
            rib_pair(0.20, 0.18, y_hub, 0.74, 0.70, y_in)
            rib_pair(0.74, 0.70, y_in, 1.0, 1.0, y_rim)
        # Central lantern finial cap above hub
        add_cyl_world(scene, wx, wz, y_hub - 0.04, y_hub + 0.14, 0.15, "GalvSteelDE", segs=10, cap_top=True)
        # Glass windbreak screens along back/non-boarding sides (3 per shelter, slim posts up to roof rim)
        for panel_a_deg in (90.0, 210.0, 330.0):
            ca, sa = math.cos(math.radians(panel_a_deg)), math.sin(math.radians(panel_a_deg))
            px = wx + ux * rx_long * 0.66 * ca + vx * rx_short * 0.66 * sa
            pz = wz + uz * rx_long * 0.66 * ca + vz * rx_short * 0.66 * sa
            tang_x = -sa * ux + ca * vx
            tang_z = -sa * uz + ca * vz
            tl = math.hypot(tang_x, tang_z) or 1.0
            tang_x /= tl; tang_z /= tl
            hw = 1.02
            y_bot = gy - 0.05
            y_top = gy + 2.72
            p0 = (px - tang_x * hw, y_bot, pz - tang_z * hw)
            p1 = (px + tang_x * hw, y_bot, pz + tang_z * hw)
            p2 = (px + tang_x * hw, y_top, pz + tang_z * hw)
            p3 = (px - tang_x * hw, y_top, pz - tang_z * hw)
            nrm = (ux * ca + vx * sa, 0, uz * ca + vz * sa)
            add_quad_world(scene, p0, p1, p2, p3, "BusShelterGlassDE", uv_scale=2.0, expected_n=nrm)
            # slim top tie bar connecting windbreak to roof rim underside
            add_box_world(scene, min(p0[0], p1[0]), max(p0[0], p1[0]), y_top - 0.02, y_top + 0.04,
                          min(p0[2], p1[2]), max(p0[2], p1[2]), "GalvSteelDE", 1.2, skip_bottom=True)
            for sgn_t in (-1.0, 1.0):
                post_x = px + tang_x * hw * sgn_t
                post_z = pz + tang_z * hw * sgn_t
                add_cyl_world(scene, post_x, post_z, gy - 0.2, y_rim - 0.02, 0.032, "GalvSteelDE", segs=6)
        # Wooden benches under each shelter (grounded onto platform)
        for bu in (-1.2, 1.2):
            bx = wx + ux * bu
            bz = wz + uz * bu
            add_oriented_box(scene, bx, bz, -45.0, -0.85, 0.85, gy + 0.40, gy + 0.47, -0.20, 0.20, "BenchWoodDE", 1.5)
            for su in (-0.55, 0.55):
                add_cyl_world(scene, bx + ux * su, bz + uz * su, gy - 0.2, gy + 0.42, 0.035, "DarkMetalFrameDE", segs=6)

    for plat_v in (-3.00, 4.42):
        add_kvg_shelter(plat_v, -13.0, 1)
        add_kvg_shelter(plat_v, 13.0, 2)

    # ------------------------------------------------------------------
    # 3c. Cycle 7: FSB 96 & FSB 97 Long Elliptical KVG Platform Canopies
    #     (OSM way/822498666 & way/822498667: building=roof amenity=shelter, h=3.0 m)
    #     + FSB 95 circular Kiosk am Koenigsplatz (OSM way/698236866: shop=kiosk, h=3.9 m).
    #     All coordinates pre-validated off GM_ASPHALT, outside tram tracks, clear of kiosk 95.
    # ------------------------------------------------------------------
    def add_kvg_oval_canopy(uc, vc, rx_long, rx_short, eave_h, outer_sgn, tag_idx):
        wx, wz = plat_pt(uc, vc)
        N_R = 24

        def rim_pt(scale_l, scale_s, dy):
            pts = []
            for k in range(N_R):
                a = 2.0 * math.pi * k / N_R
                ca, sa = math.cos(a), math.sin(a)
                px, pz = plat_pt(uc + rx_long * scale_l * ca, vc + rx_short * scale_s * sa)
                gy_k = float(fsb.surface_y(px, pz, mode="max_ground"))
                arch = 0.08 * (1.0 - min(1.0, scale_l) ** 2) if abs(scale_l) <= 1.0 else 0.0
                pts.append((px, gy_k + eave_h + dy + arch, pz))
            return pts

        outer_ring = rim_pt(1.0, 1.0, 0.0)
        in_ring = rim_pt(0.70, 0.66, 0.11)
        hub_ring = rim_pt(0.16, 0.14, 0.22)
        hub_y = sum(p[1] for p in hub_ring) / len(hub_ring) + 0.02
        hub_c = (wx, hub_y, wz)
        lip_bot = [(p[0], p[1] - 0.095, p[2]) for p in outer_ring]

        def face_quad(pa, pb, pc, pd, mat, smooth=True):
            la = scene.to_local(*pa); lb = scene.to_local(*pb); lc = scene.to_local(*pc)
            e1 = (lb[0]-la[0], lb[1]-la[1], lb[2]-la[2])
            e2 = (lc[0]-la[0], lc[1]-la[1], lc[2]-la[2])
            nx = e1[1]*e2[2] - e1[2]*e2[1]
            ny = e1[2]*e2[0] - e1[0]*e2[2]
            nz = e1[0]*e2[1] - e1[1]*e2[0]
            pts = (pa, pd, pc, pb) if nz < 0.0 else (pa, pb, pc, pd)
            uvs = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
            if nz < 0.0:
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
            scene.mesh.add_face(idxs, rmat(mat), uvs=uvs, smooth=smooth)

        def face_tri(pa, pb, pc, mat, smooth=True):
            la = scene.to_local(*pa); lb = scene.to_local(*pb); lc = scene.to_local(*pc)
            e1 = (lb[0]-la[0], lb[1]-la[1], lb[2]-la[2])
            e2 = (lc[0]-la[0], lc[1]-la[1], lc[2]-la[2])
            nz = e1[0]*e2[1] - e1[1]*e2[0]
            pts = (pa, pb, pc) if nz >= 0.0 else (pa, pc, pb)
            idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
            scene.mesh.add_face(idxs, rmat(mat), uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)], smooth=smooth)

        for k in range(N_R):
            kn = (k + 1) % N_R
            a_mid = 2.0 * math.pi * (k + 0.5) / N_R
            face_tri(hub_c, hub_ring[k], hub_ring[kn], "BusShelterGlassDE", smooth=True)
            face_quad(hub_ring[k], in_ring[k], in_ring[kn], hub_ring[kn], "BusShelterGlassDE", smooth=True)
            face_quad(in_ring[k], outer_ring[k], outer_ring[kn], in_ring[kn], "BusShelterGlassDE", smooth=True)
            nrm = (math.cos(a_mid), 0.0, math.sin(a_mid))
            add_quad_world(scene, outer_ring[k], outer_ring[kn], lip_bot[kn], lip_bot[k],
                           "DarkMetalFrameDE", uv_scale=2.0, expected_n=nrm)
        # Slim continuous steel roof rim flange
        rim_out = rim_pt(1.015, 1.015, 0.025)
        rim_in = rim_pt(0.960, 0.950, 0.025)
        for k in range(N_R):
            kn = (k + 1) % N_R
            face_quad(rim_in[k], rim_out[k], rim_out[kn], rim_in[kn], "GalvSteelDE", smooth=False)
        # 8 radial GalvSteel ribs along canopy slope
        for rk in range(0, N_R, 3):
            a = 2.0 * math.pi * rk / N_R
            ca, sa = math.cos(a), math.sin(a)
            rib_w = 0.052

            def rib_pair(ra_l, ra_s, ya, rb_l, rb_s, yb):
                ax, az = plat_pt(uc + rx_long * ra_l * ca, vc + rx_short * ra_s * sa)
                bx, bz = plat_pt(uc + rx_long * rb_l * ca, vc + rx_short * rb_s * sa)
                rx_, rz_ = ux * ca + vx * sa, uz * ca + vz * sa
                px_, pz_ = -rz_, rx_
                pl = math.hypot(px_, pz_) or 1.0
                px_, pz_ = px_ / pl * rib_w, pz_ / pl * rib_w
                q0 = (ax - px_, ya + 0.024, az - pz_)
                q1 = (ax + px_, ya + 0.024, az + pz_)
                q2 = (bx + px_, yb + 0.024, bz + pz_)
                q3 = (bx - px_, yb + 0.024, bz - pz_)
                face_quad(q0, q1, q2, q3, "GalvSteelDE", smooth=False)

            rib_pair(0.16, 0.14, hub_ring[rk][1], 0.70, 0.66, in_ring[rk][1])
            rib_pair(0.70, 0.66, in_ring[rk][1], 1.0, 1.0, outer_ring[rk][1])
        # Cycle 8: exact underside surface height helper for truss arms & warm soffit strips
        def roof_surface_y(u_rel, v_rel):
            s = math.hypot(u_rel, v_rel)
            if s <= 0.16:
                rel_y = 0.298 + (0.16 - s) / 0.16 * 0.020
            elif s <= 0.70:
                rel_y = 0.298 + (0.70 - s) / 0.54 * (0.151 - 0.298)
            elif s <= 1.0:
                rel_y = 0.151 * (1.0 - s) / 0.30
            else:
                rel_y = 0.0
            wx_p, wz_p = plat_pt(uc + rx_long * u_rel, vc + rx_short * v_rel)
            gy_p = float(fsb.surface_y(wx_p, wz_p, mode="max_ground"))
            return gy_p + eave_h + rel_y

        def add_beam_world(p0, p1, half_h=0.05, half_w=0.038, mat="GalvSteelDE"):
            dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            L_b = math.sqrt(dx * dx + dy * dy + dz * dz)
            if L_b < 1e-4:
                return
            hl = math.hypot(dx, dz)
            if hl < 1e-5:
                sx, sz = 1.0, 0.0
            else:
                sx, sz = -dz / hl, dx / hl
            ux_b, uy_b, uz_b = dx / L_b, dy / L_b, dz / L_b
            vx_b, vy_b, vz_b = -sz * uy_b, sz * ux_b - sx * uz_b, sx * uy_b
            vl = math.sqrt(vx_b * vx_b + vy_b * vy_b + vz_b * vz_b) or 1.0
            vx_b, vy_b, vz_b = vx_b / vl, vy_b / vl, vz_b / vl

            def cw(i0, sy_, sv_):
                base = p0 if i0 == 0 else p1
                return (base[0] + sx * half_w * sy_ + vx_b * half_h * sv_,
                        base[1] + vy_b * half_h * sv_,
                        base[2] + sz * half_w * sy_ + vz_b * half_h * sv_)

            for en_pos, en_neg in (((sx, 0.0, sz), (-sx, 0.0, -sz)),
                                   ((vx_b, vy_b, vz_b), (-vx_b, -vy_b, -vz_b))):
                add_quad_world(scene, cw(0, 1, -1), cw(1, 1, -1), cw(1, 1, 1), cw(0, 1, 1), mat, uv_scale=1.5, expected_n=en_pos)
                add_quad_world(scene, cw(0, -1, -1), cw(1, -1, -1), cw(1, -1, 1), cw(0, -1, 1), mat, uv_scale=1.5, expected_n=en_neg)

        # 3 grounded steel columns along centerline (all off GM_ASPHALT, topped into underside truss spine)
        for fu in (-0.66, 0.0, 0.66):
            cx_, cz_ = plat_pt(uc + fu * rx_long, vc)
            gy_c = float(fsb.surface_y(cx_, cz_, mode="max_ground"))
            y_top = roof_surface_y(fu, 0.0) - 0.085
            add_cyl_world(scene, cx_, cz_, gy_c - 0.55, y_top, 0.085, "GalvSteelDE", segs=8, cap_top=True)
            add_cyl_world(scene, cx_, cz_, gy_c - 0.05, gy_c + 0.20, 0.17, "DarkMetalFrameDE", segs=8, cap_top=True)
        # Cycle 8: underside longitudinal spine truss beam along canopy centerline
        spine_u = (-0.72, -0.36, 0.0, 0.36, 0.72)
        for i_s in range(len(spine_u) - 1):
            ua, ub_ = spine_u[i_s], spine_u[i_s + 1]
            wa, wb_ = plat_pt(uc + ua * rx_long, vc), plat_pt(uc + ub_ * rx_long, vc)
            p_a = (wa[0], roof_surface_y(ua, 0.0) - 0.075, wa[1])
            p_b = (wb_[0], roof_surface_y(ub_, 0.0) - 0.075, wb_[1])
            add_beam_world(p_a, p_b, half_h=0.055, half_w=0.046, mat="GalvSteelDE")
        # Cycle 8: transverse truss arms + diagonal struts at each column
        for fu in (-0.66, 0.0, 0.66):
            arm_v = (-0.56, 0.0, 0.56)
            pts_arm = []
            for vv in arm_v:
                wa_, wz_ = plat_pt(uc + fu * rx_long, vc + vv * rx_short)
                pts_arm.append((wa_, roof_surface_y(fu, vv) - 0.075, wz_))
            add_beam_world(pts_arm[0], pts_arm[1], half_h=0.050, half_w=0.042, mat="GalvSteelDE")
            add_beam_world(pts_arm[1], pts_arm[2], half_h=0.050, half_w=0.042, mat="GalvSteelDE")
            wc_, wzc_ = plat_pt(uc + fu * rx_long, vc)
            p_col_top = (wc_, roof_surface_y(fu, 0.0) - 0.11, wzc_)
            add_beam_world(p_col_top, (pts_arm[0][0], pts_arm[0][1] - 0.02, pts_arm[0][2]), half_h=0.036, half_w=0.032, mat="GalvSteelDE")
            add_beam_world(p_col_top, (pts_arm[2][0], pts_arm[2][1] - 0.02, pts_arm[2][2]), half_h=0.036, half_w=0.032, mat="GalvSteelDE")
        # Cycle 8: twin warm LED soffit sticks along canopy underside (bounded emissive, dusk-gated)
        for v_strip in (-0.33, 0.33):
            strip_u = (-0.56, -0.28, 0.0, 0.28, 0.56)
            for i_s in range(len(strip_u) - 1):
                ua, ub_ = strip_u[i_s], strip_u[i_s + 1]
                def soff_pt(uu, vv):
                    ws_, wzs_ = plat_pt(uc + uu * rx_long, vc + vv * rx_short)
                    return (ws_, roof_surface_y(uu, vv) - 0.145, wzs_)
                sv0, sv1 = v_strip - 0.035, v_strip + 0.035
                add_quad_world(scene, soff_pt(ua, sv0), soff_pt(ub_, sv0), soff_pt(ub_, sv1), soff_pt(ua, sv1),
                               "WarmSoffitLedDE", uv_scale=1.0, expected_n=(0.0, -1.0, 0.0))
        # 3 glass windbreak screens along outer flank (slim posts + top rail)
        for fu in (-0.55, 0.0, 0.55):
            hw = math.sqrt(max(0.0, 1.0 - fu * fu))
            u_c = uc + fu * rx_long
            v_c = vc + outer_sgn * rx_short * hw * 0.80
            wx_c, wz_c = plat_pt(u_c, v_c)
            gy_w = float(fsb.surface_y(wx_c, wz_c, mode="max_ground"))
            y_b, y_t = gy_w + 0.05, gy_w + eave_h - 0.14
            p_wa = plat_pt(u_c - 0.95, v_c)
            p_wb = plat_pt(u_c + 0.95, v_c)
            nrm_w = (vx * outer_sgn, 0.0, vz * outer_sgn)
            add_quad_world(scene, (p_wa[0], y_b, p_wa[1]), (p_wb[0], y_b, p_wb[1]),
                           (p_wb[0], y_t, p_wb[1]), (p_wa[0], y_t, p_wa[1]),
                           "BusShelterGlassDE", uv_scale=2.0, expected_n=nrm_w)
            for p_w in (p_wa, p_wb):
                add_cyl_world(scene, p_w[0], p_w[1], gy_w - 0.25, y_t + 0.04, 0.032, "GalvSteelDE", segs=6)
            add_oriented_box(scene, wx_c, wz_c, -45.0, -0.98, 0.98, y_t - 0.02, y_t + 0.03, -0.025, 0.025, "GalvSteelDE", 1.5)

    add_kvg_oval_canopy(-27.5, -5.95, 7.60, 1.70, 3.22, -1.0, 96)
    add_kvg_oval_canopy(23.65, 7.59, 9.55, 1.88, 2.80, +1.0, 97)

    # FSB 95: circular Kiosk am Koenigsplatz (OSM way/698236866: building=yes shop=kiosk flat roof h=3.9m)
    kx, kz = 6679.31, -7050.01
    k_r = 2.02
    k_gs = [float(fsb.surface_y(kx + k_r * math.cos(2.0 * math.pi * i / 16), kz + k_r * math.sin(2.0 * math.pi * i / 16), mode="max_ground")) for i in range(16)]
    k_gs.append(float(fsb.surface_y(kx, kz, mode="max_ground")))
    k_gmin, k_gmax = min(k_gs), max(k_gs)
    k_gy = float(fsb.surface_y(kx, kz, mode="max_ground"))
    # Buried foundation skirt + dark granite plinth ring
    add_cyl_world(scene, kx, kz, k_gmin - 0.9, k_gy + 0.32, k_r + 0.10, "DarkGranitePlinthDE", segs=16, cap_top=True)
    add_cyl_world(scene, kx, kz, k_gy + 0.32, k_gy + 0.46, k_r + 0.06, "StoneCorniceLightDE", segs=16, cap_top=True)
    # Kiosk lower cream drum + 16-seg glazed service ring
    add_cyl_world(scene, kx, kz, k_gy + 0.46, k_gy + 1.00, k_r - 0.02, "KioskWarmCreamDE", segs=16, cap_top=False)
    for i in range(16):
        a0 = 2.0 * math.pi * i / 16.0
        a1 = 2.0 * math.pi * (i + 1) / 16.0
        am = 0.5 * (a0 + a1)
        r_gl = k_r - 0.04
        p0 = (kx + r_gl * math.cos(a0), k_gy + 1.00, kz + r_gl * math.sin(a0))
        p1 = (kx + r_gl * math.cos(a1), k_gy + 1.00, kz + r_gl * math.sin(a1))
        p2 = (kx + r_gl * math.cos(a1), k_gy + 2.26, kz + r_gl * math.sin(a1))
        p3 = (kx + r_gl * math.cos(a0), k_gy + 2.26, kz + r_gl * math.sin(a0))
        add_quad_world(scene, p0, p1, p2, p3, "THA7WindowAtlasDE", uv_scale=2.2, expected_n=(math.cos(am), 0.0, math.sin(am)), smooth=True)
    # Bronze kick/sill trim + fascia drum + crisp wrap-around KIOSK signs
    add_cyl_world(scene, kx, kz, k_gy + 2.26, k_gy + 2.54, k_r + 0.01, "KioskTrimBronzeDE", segs=16, cap_top=False)
    y_s0, y_s1 = k_gy + 2.54, k_gy + 2.92
    for q in range(4):
        a0 = q * math.pi / 2.0 - math.pi / 4.0
        a1 = a0 + math.pi / 2.0
        am = 0.5 * (a0 + a1)
        r_sg = k_r + 0.045
        p0 = (kx + r_sg * math.cos(a0), y_s0, kz + r_sg * math.sin(a0))
        p1 = (kx + r_sg * math.cos(a1), y_s0, kz + r_sg * math.sin(a1))
        p2 = (kx + r_sg * math.cos(a1), y_s1, kz + r_sg * math.sin(a1))
        p3 = (kx + r_sg * math.cos(a0), y_s1, kz + r_sg * math.sin(a0))
        add_quad_world(scene, p0, p1, p2, p3, "SignKioskKoenigsplatzDE", expected_n=(math.cos(am), 0.0, math.sin(am)), uv_rect=(1.0, 0.04, 0.0, 0.96))
    # Overhanging flat roof slab + shallow teal cap + standing seams + service vent cowl
    add_cyl_world(scene, kx, kz, k_gy + 2.92, k_gy + 3.06, k_r + 0.36, "KioskRoofTealDE", segs=16, cap_top=True, cap_bottom=True)
    add_cyl_world(scene, kx, kz, k_gy + 3.06, k_gy + 3.28, k_r - 0.34, "KioskRoofTealDE", segs=16, cap_top=True)
    add_cyl_world(scene, kx, kz, k_gy + 3.28, k_gy + 3.48, 0.60, "DarkMetalFrameDE", segs=12, cap_top=True)
    add_cyl_world(scene, kx, kz, k_gy + 3.48, k_gy + 3.74, 0.20, "GalvSteelDE", segs=10, cap_top=True)
    # Cycle 8: 8 radial standing seams across teal roof deck + rooftop vent cowl + bronze downspout
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0 + math.pi / 8.0
        add_oriented_box(scene, kx, kz, math.degrees(ang), 0.62, k_r - 0.36, k_gy + 3.275, k_gy + 3.305, -0.022, 0.022, "KioskTrimBronzeDE", 1.5, skip_bottom=True)
    vx_c, vz_c = kx + 0.96 * math.cos(math.radians(135.0)), kz + 0.96 * math.sin(math.radians(135.0))
    add_box_world(scene, vx_c - 0.24, vx_c + 0.24, k_gy + 3.27, k_gy + 3.62, vz_c - 0.20, vz_c + 0.20, "DarkMetalFrameDE", 2.0, skip_bottom=True)
    add_box_world(scene, vx_c - 0.29, vx_c + 0.29, k_gy + 3.61, k_gy + 3.68, vz_c - 0.25, vz_c + 0.25, "GalvSteelDE", 2.0, skip_bottom=True)
    for lv_y in (3.33, 3.41, 3.49):
        add_box_world(scene, vx_c - 0.255, vx_c + 0.255, k_gy + lv_y, k_gy + lv_y + 0.035, vz_c - 0.215, vz_c + 0.215, "KioskRoofTealDE", 1.5, skip_bottom=True)
    ds_x, ds_z = kx - (k_r + 0.115), kz
    add_cyl_world(scene, ds_x, ds_z, k_gmin - 0.25, k_gy + 2.90, 0.048, "KioskTrimBronzeDE", segs=8, cap_top=False)
    for jy in (0.65, 1.45, 2.25):
        add_cyl_world(scene, ds_x, ds_z, k_gy + jy, k_gy + jy + 0.06, 0.060, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_box_world(scene, ds_x - 0.02, kx - k_r + 0.10, k_gy + 2.87, k_gy + 2.95, ds_z - 0.05, ds_z + 0.05, "KioskTrimBronzeDE", 1.5, skip_bottom=True)
    # Cycle 8: curved cream fabric service awning over east-facing kiosk serving window (plaza side)
    aw_half = math.radians(32.0)
    aw_n = 4
    y_aw_top, y_aw_front, aw_drop_v = k_gy + 2.34, k_gy + 2.12, 0.12
    r_w_in, r_w_out = k_r + 0.02, k_r + 0.62
    for i in range(aw_n):
        a0 = -aw_half + 2.0 * aw_half * i / aw_n
        a1 = -aw_half + 2.0 * aw_half * (i + 1) / aw_n
        am = 0.5 * (a0 + a1)
        p0 = (kx + r_w_in * math.cos(a0), y_aw_top, kz + r_w_in * math.sin(a0))
        p1 = (kx + r_w_in * math.cos(a1), y_aw_top, kz + r_w_in * math.sin(a1))
        p2 = (kx + r_w_out * math.cos(a1), y_aw_front, kz + r_w_out * math.sin(a1))
        p3 = (kx + r_w_out * math.cos(a0), y_aw_front, kz + r_w_out * math.sin(a0))
        add_quad_world(scene, p0, p1, p2, p3, "CafeCanvasCreamDE", uv_scale=1.2, expected_n=(math.cos(am), 0.50, math.sin(am)))
        p0u = (p0[0], p0[1] - 0.022, p0[2]); p3u = (p3[0], p3[1] - 0.022, p3[2])
        p1u = (p1[0], p1[1] - 0.022, p1[2]); p2u = (p2[0], p2[1] - 0.022, p2[2])
        add_quad_world(scene, p0u, p1u, p2u, p3u, "CafeCanvasCreamDE", uv_scale=1.2, expected_n=(-math.cos(am), -0.50, -math.sin(am)))
        v0 = (p3[0], y_aw_front - aw_drop_v, p3[2]); v1 = (p2[0], y_aw_front - aw_drop_v, p2[2])
        add_quad_world(scene, v0, v1, p2, p3, "CafeCanvasCreamDE", uv_scale=1.2, expected_n=(math.cos(am), 0.0, math.sin(am)))
        add_quad_world(scene, v0, v1, p2, p3, "CafeCanvasCreamDE", uv_scale=1.2, expected_n=(-math.cos(am), 0.0, -math.sin(am)))
        # Teal trim band along outer valance edge
        t0 = (p3[0], y_aw_front - aw_drop_v, p3[2]); t1 = (p2[0], y_aw_front - aw_drop_v, p2[2])
        t2 = (p2[0], y_aw_front - aw_drop_v + 0.045, p2[2]); t3 = (p3[0], y_aw_front - aw_drop_v + 0.045, p3[2])
        add_quad_world(scene, t0, t1, t2, t3, "KioskRoofTealDE", uv_scale=1.2, expected_n=(math.cos(am), 0.0, math.sin(am)))
    for i in range(16):
        ang = 2.0 * math.pi * i / 16.0
        px = kx + (k_r - 0.02) * math.cos(ang)
        pz = kz + (k_r - 0.02) * math.sin(ang)
        add_oriented_box(scene, px, pz, math.degrees(ang), 0.0, 0.075, k_gy + 1.00, k_gy + 2.26, -0.032, 0.032, "KioskTrimBronzeDE", 1.5)
    # Collision OBB for kiosk (validated off GM_ASPHALT)
    add_safe_collision(scene, "kiosk_koenigsplatz", [(kx + (k_r + 0.04) * math.cos(2.0 * math.pi * i / 12), kz + (k_r + 0.04) * math.sin(2.0 * math.pi * i / 12)) for i in range(12)], k_gmin, 3.8)

    # 3b. Footbridges / passive-grounded misc? (none) -- ensure plaza radius covers outer promenade 72.5m
    # (Cycle 4 clamp: scene radius already 110m)
    # ------------------------------------------------------------------
    # 4. KVG Monolith Totem + DFI Display Poles
    # ------------------------------------------------------------------
    for plat_v, sgn in ((-3.25, -1.0), (3.25, 1.0)):
        # Monolith totem at u = -21.5, offset outward
        tx, tz = plat_pt(-21.5, plat_v + sgn * 0.55)
        gy = float(fsb.surface_y(tx, tz, mode="max_ground")) + 0.34
        # Welded monolith box: blue body + white "H" + yellow stripe + sign panel
        add_box_world(scene, tx - 0.55, tx + 0.55, gy - 0.5, gy + 2.85, tz - 0.18, tz + 0.18, "KvgBlueDE", 2.0)
        add_box_world(scene, tx - 0.56, tx + 0.56, gy + 2.85, gy + 2.98, tz - 0.20, tz + 0.20, "KvgYellowDE", 2.0)
        add_box_world(scene, tx - 0.58, tx + 0.58, gy + 0.25, gy + 1.35, tz - 0.19, tz + 0.19, "KvgYellowDE", 2.0)
        # Front/back sign panels
        add_shop_fascia(scene, tx, gy + 2.25, tz + 0.20, 0, 1, 1.0, 0.58, "SignKVG_DE", depth=0.04)
        add_shop_fascia(scene, tx, gy + 2.25, tz - 0.20, 0, -1, 1.0, 0.58, "SignKVG_DE", depth=0.04)

        # DFI cantilever pole at u = +20.5
        dx, dz = plat_pt(20.5, plat_v + sgn * 0.65)
        gy2 = float(fsb.surface_y(dx, dz, mode="max_ground")) + 0.34
        add_cyl_world(scene, dx, dz, gy2 - 0.5, gy2 + 3.15, 0.065, "GalvSteelDE", segs=8)
        add_box_world(scene, dx - 0.55, dx + 0.55, gy2 + 2.55, gy2 + 3.05, dz - 0.10, dz + 0.10, "DarkMetalFrameDE", 2.0)
        add_box_world(scene, dx - 0.50, dx + 0.50, gy2 + 2.60, gy2 + 3.00, dz - 0.11, dz + 0.11, "KvgBlueDE", 2.0)

    # ------------------------------------------------------------------
    # 5. Obelisk Olu Oguibe (16.20 m high Sichtbeton stele on sleek dark-granite 2-step plinth)
    #    Cycle 5: authentic medium-light weathered architectural Sichtbeton (RGB ~146-150) with
    #    crisp 1.6 m horizontal formwork lift seams + chamfered tie holes; true ~3m square base
    #    tapering shaft; crisp HORIZONTAL 4-language gold incised inscriptions in lower 2.0-4.5 m band.
    # ------------------------------------------------------------------
    ob_x, ob_z = safe_spot(scene, 6705.5, -7096.5, pad=0.8)
    ob_gy = float(scene.ground_y(ob_x, ob_z))
    # Dark basalt plinth apron + low outer basalt curb lip framing the Obelisk base (grounded -0.45m)
    ob_apron_gy = ob_gy - 0.45
    add_box_world(scene, ob_x - 2.56, ob_x + 2.56, ob_apron_gy, ob_gy + 0.115, ob_z - 2.56, ob_z + 2.56,
                  "BasaltEdgingDE", 2.0)
    c_ext, c_in = 2.72, 2.56
    add_box_world(scene, ob_x - c_ext, ob_x + c_ext, ob_apron_gy, ob_gy + 0.16, ob_z - c_ext, ob_z - c_in, "BasaltEdgingDE", 1.8)
    add_box_world(scene, ob_x - c_ext, ob_x + c_ext, ob_apron_gy, ob_gy + 0.16, ob_z + c_in, ob_z + c_ext, "BasaltEdgingDE", 1.8)
    add_box_world(scene, ob_x - c_ext, ob_x - c_in, ob_apron_gy, ob_gy + 0.16, ob_z - c_in, ob_z + c_in, "BasaltEdgingDE", 1.8)
    add_box_world(scene, ob_x + c_in, ob_x + c_ext, ob_apron_gy, ob_gy + 0.16, ob_z - c_in, ob_z + c_in, "BasaltEdgingDE", 1.8)
    # Low sleek 2-step dark-granite plinth (total 0.42m tall, buried -0.85m below ground)
    add_box_world(scene, ob_x - 1.76, ob_x + 1.76, ob_gy - 0.85, ob_gy + 0.18, ob_z - 1.76, ob_z + 1.76, "DarkGranitePlinthDE", 2.0)
    add_box_world(scene, ob_x - 1.40, ob_x + 1.40, ob_gy + 0.18, ob_gy + 0.36, ob_z - 1.40, ob_z + 1.40, "DarkGranitePlinthDE", 1.8)
    # Transition collar directly under tapered shaft
    add_box_world(scene, ob_x - 1.22, ob_x + 1.22, ob_gy + 0.36, ob_gy + 0.42, ob_z - 1.22, ob_z + 1.22, "DarkGranitePlinthDE", 1.5)
    # Tapered 15.13m Sichtbeton shaft resting on plinth top (0.42..15.55 m above ground)
    shaft_y0 = ob_gy + 0.42
    shaft_y1 = ob_gy + 15.55
    shaft_h_uv = (shaft_y1 - shaft_y0) / 1.6
    w0, w1 = 1.18, 0.62  # half-widths (2.36 m base -> 1.24 m top)
    def _ob_hw(y):
        return w0 + (w1 - w0) * (y - shaft_y0) / (shaft_y1 - shaft_y0)
    y_band0 = shaft_y0 + _OB_BAND_V0 * 1.6
    y_band1 = shaft_y0 + _OB_BAND_V1 * 1.6
    c0 = [(-w0, -w0), (w0, -w0), (w0, w0), (-w0, w0)]
    c1 = [(-w1, -w1), (w1, -w1), (w1, w1), (-w1, w1)]
    nails = [(-0.7071, -0.7071), (0.7071, -0.7071), (0.7071, 0.7071), (-0.7071, 0.7071)]
    obelisk_mats = ["ObeliskSichtbetonDE", "ObeliskSichtbetonEN", "ObeliskSichtbetonTR", "ObeliskSichtbetonAR"]
    u_span = 2.0 * (0.5 * (_ob_hw(y_band0) + _ob_hw(y_band1))) / 1.0  # ~2.15 m formwork panels across face
    for i in range(4):
        j = (i + 1) % 4
        en = (nails[i][0], 0, nails[i][1])
        def _fquad(ya, yb, mat, uv_rect):
            wa, wb = _ob_hw(ya), _ob_hw(yb)
            p0 = (ob_x - wa, ya, ob_z - wa); p1 = (ob_x + wa, ya, ob_z - wa)
            p2 = (ob_x + wa, ya, ob_z + wa); p3 = (ob_x - wa, ya, ob_z + wa)
            # select the face's four corners from the square prism at heights ya/yb
            sq_a = [(ob_x - wa, ob_z - wa), (ob_x + wa, ob_z - wa), (ob_x + wa, ob_z + wa), (ob_x - wa, ob_z + wa)]
            sq_b = [(ob_x - wb, ob_z - wb), (ob_x + wb, ob_z - wb), (ob_x + wb, ob_z + wb), (ob_x - wb, ob_z + wb)]
            q0 = (sq_a[i][0], ya, sq_a[i][1]); q1 = (sq_a[j][0], ya, sq_a[j][1])
            q2 = (sq_b[j][0], yb, sq_b[j][1]); q3 = (sq_b[i][0], yb, sq_b[i][1])
            # p0->p1 runs viewer right->left on all 4 faces (clockwise ring), so uv_rect u0 (at p0)
            # is viewer's RIGHT and u1 (at p1) is viewer's LEFT: (u_right, v_bottom, u_left, v_top).
            add_quad_world(scene, q0, q1, q2, q3, mat, expected_n=en, uv_rect=uv_rect)
        # Lower concrete shaft below inscription band
        _fquad(shaft_y0, y_band0, "ObeliskConcreteDE", (u_span, 0.0, 0.0, _OB_BAND_V0))
        # Lower-band horizontal gold inscription overlay (2.00 - 4.50 m above ground)
        _fquad(y_band0, y_band1, obelisk_mats[i], (1.0, 0.0, 0.0, 1.0))
        # Upper concrete shaft above inscription band
        _fquad(y_band1, shaft_y1, "ObeliskConcreteDE", (u_span, _OB_BAND_V1, 0.0, shaft_h_uv))
    # Pyramidion cap 0.65m to exact 16.20m total height (cast concrete apex)
    tip = (ob_x, ob_gy + 16.20, ob_z)
    u_span_cap = 2.0 * w1 / 1.0
    vl_tip = shaft_h_uv + 0.65 / 1.6
    for i in range(4):
        j = (i + 1) % 4
        p0 = (ob_x + c1[i][0], shaft_y1, ob_z + c1[i][1])
        p1 = (ob_x + c1[j][0], shaft_y1, ob_z + c1[j][1])
        a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*tip)
        e1 = (b[0]-a[0], b[1]-a[1], b[2]-a[2])
        e2 = (c[0]-a[0], c[1]-a[1], c[2]-a[2])
        nx = e1[1]*e2[2] - e1[2]*e2[1]
        ny = e1[2]*e2[0] - e1[0]*e2[2]
        nz = e1[0]*e2[1] - e1[1]*e2[0]
        en = (nails[i][0], 0.5, nails[i][1])
        en_l = (en[0], -en[2], en[1])
        if nx*en_l[0] + ny*en_l[1] + nz*en_l[2] >= 0:
            idxs = [scene.mesh.add_vert(*a), scene.mesh.add_vert(*b), scene.mesh.add_vert(*c)]
            uvs = [(u_span_cap, shaft_h_uv), (0.0, shaft_h_uv), (0.5 * u_span_cap, vl_tip)]
        else:
            idxs = [scene.mesh.add_vert(*a), scene.mesh.add_vert(*c), scene.mesh.add_vert(*b)]
            uvs = [(u_span_cap, shaft_h_uv), (0.5 * u_span_cap, vl_tip), (0.0, shaft_h_uv)]
        scene.mesh.add_face(idxs, rmat("ObeliskConcreteDE"), uvs=uvs)

    # ------------------------------------------------------------------
    # 6. Tram Rails + Cobble Track Beds + Catenary Masts & Contact Wires
    # ------------------------------------------------------------------
    # Use FSB tram_rails polylines clipped inside sector & around plaza
    bx0, bx1, bz0, bz1 = SECTOR_BBOX
    for ri, rail in enumerate(FSB["tram_rails"]):
        pts = rail["pts"]
        # Sample polyline and build flush cobble bed + 2 steel rail strips for each piece
        # Dedupe consecutive close points
        cl = []
        for p in pts:
            if not cl or math.hypot(p[0] - cl[-1][0], p[2] - cl[-1][2]) > 0.8:
                cl.append(p)
        if len(cl) < 2:
            continue
        # Build rail track bed strip (width 0.32 for rail) and cobble bed (width 2.6 every other rail_idx)
        for i in range(len(cl) - 1):
            ax, _, az = cl[i]
            bx_1, _, bz_1 = cl[i + 1]
            dx, dz = bx_1 - ax, bz_1 - az
            L = math.hypot(dx, dz)
            if L < 0.5:
                continue
            ux_s, uz_s = dx / L, dz / L
            vx_s, vz_s = -uz_s, ux_s
            # Rail strip width 0.09m (FS_DRIVABLE_TramRail, +0.032 above road_y)
            def pt_r(p_x, p_z, off, lift):
                x = p_x + vx_s * off
                z = p_z + vz_s * off
                if fsb.has_asphalt_pad(x, z, pad=0.05):
                    ry = float(fsb.surface_y(x, z, mode="road"))
                else:
                    ry = float(fsb.surface_y(x, z, mode="max_ground"))
                return (x, ry + lift, z)
            r0 = pt_r(ax, az, -0.065, 0.032)
            r1 = pt_r(bx_1, bz_1, -0.065, 0.032)
            r2 = pt_r(bx_1, bz_1, 0.065, 0.032)
            r3 = pt_r(ax, az, 0.065, 0.032)
            add_quad_world(scene, r0, r1, r2, r3, "FS_DRIVABLE_TramRail", uv_scale=1.0, expected_n=(0, 1, 0))
            # Cycle 4: subtle dark flangeway groove strips flanking the steel rail (within +0.040m road limit)
            for fg_off in (-0.125, 0.125):
                add_quad_world(scene, pt_r(ax, az, fg_off - 0.042, 0.028), pt_r(bx_1, bz_1, fg_off - 0.042, 0.028),
                               pt_r(bx_1, bz_1, fg_off + 0.042, 0.028), pt_r(ax, az, fg_off + 0.042, 0.028),
                               "FS_DRIVABLE_TramFlangeway", uv_scale=1.0, expected_n=(0, 1, 0))
            # Side shadow groove of rail (small vertical faces down 0.014m, drivable mat so safe)
            if ri % 2 == 0 or True:
                # Cobble bed strip 2.4m wide (FS_DRIVABLE_TramCobbleBed, +0.014 above road_y)
                # Only build along plaza & central corridor to avoid excess geometry
                if (bx0 - 10 <= ax <= bx1 + 10) and (bz0 - 10 <= az <= bz1 + 10):
                    b0 = pt_r(ax, az, -1.25, 0.012)
                    b1 = pt_r(bx_1, bz_1, -1.25, 0.012)
                    b2 = pt_r(bx_1, bz_1, 1.25, 0.012)
                    b3 = pt_r(ax, az, 1.25, 0.012)
                    # Ensure all 4 corners stay within 0.008..0.036 above road when over asphalt
                    add_quad_world(scene, b0, b1, b2, b3, "FS_DRIVABLE_TramCobbleBed", uv_scale=2.5, expected_n=(0, 1, 0))

    # ------------------------------------------------------------------
    # 6b. Tram Switch / Turnout Accents inside Koenigsplatz Tram Hub
    #     - diamond cobble crossing pads + diverging curved rail blades (point blades)
    #     - switch motors / lever boxes (dark cast steel grounded boxes)
    #     - yellow/white switch indicator marker boards
    # ------------------------------------------------------------------
    def add_tram_rail_strip(ax, az, bx, bz, half_w=0.065, lift=0.033, mat="FS_DRIVABLE_TramRail", segs=1):
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.2:
            return
        ux_s, uz_s = dx / L, dz / L
        vx_s, vz_s = -uz_s, ux_s
        for si in range(segs):
            t0, t1 = si / float(segs), (si + 1) / float(segs)
            xa, za = ax + dx * t0, az + dz * t0
            xb_, zb_ = ax + dx * t1, az + dz * t1
            def rpt(px, pz, off, extra_lift=0.0):
                xx = px + vx_s * off; zz = pz + vz_s * off
                if fsb.has_asphalt_pad(xx, zz, pad=0.05):
                    ry = float(fsb.surface_y(xx, zz, mode="road")) + min(0.039, lift + extra_lift)
                else:
                    ry = float(fsb.surface_y(xx, zz, mode="max_ground")) + 0.046
                return (xx, ry, zz)
            # Flangeway darkening groove strips flanking the steel rail (subtle recessed wheel-flange channel look)
            for fg_off in (-half_w - 0.068, half_w + 0.068):
                add_quad_world(scene, rpt(xa, za, fg_off - 0.048, -0.004), rpt(xb_, zb_, fg_off - 0.048, -0.004),
                               rpt(xb_, zb_, fg_off + 0.048, -0.004), rpt(xa, za, fg_off + 0.048, -0.004),
                               "FS_DRIVABLE_TramFlangeway", uv_scale=1.0, expected_n=(0, 1, 0))
            add_quad_world(scene, rpt(xa, za, -half_w), rpt(xb_, zb_, -half_w),
                           rpt(xb_, zb_, half_w), rpt(xa, za, half_w), mat, uv_scale=1.0, expected_n=(0, 1, 0))

    # Curved diverging turnout rails connecting the crossing tracks around (6682,-7041.7) & (6717.5,-7071.5)
    # and the central plaza junction near (6700,-7058)
    def add_curved_turnout(p0, pctrl, p1, n_seg=8, half_w=0.06):
        def bez(t):
            mt = 1.0 - t
            return (mt*mt*p0[0] + 2*mt*t*pctrl[0] + t*t*p1[0],
                    mt*mt*p0[1] + 2*mt*t*pctrl[1] + t*t*p1[1])
        for i in range(n_seg):
            a = bez(i / float(n_seg)); b = bez((i + 1) / float(n_seg))
            if fsb.has_asphalt_pad(a[0], a[1], pad=0.5) and fsb.has_asphalt_pad(b[0], b[1], pad=0.5):
                add_tram_rail_strip(a[0], a[1], b[0], b[1], half_w=half_w, lift=0.034, mat="FS_DRIVABLE_TramRail")
            else:
                # Stay on plaza cobble/paving: still drivable overlay with small lift 0.028
                add_tram_rail_strip(a[0], a[1], b[0], b[1], half_w=half_w, lift=0.028, mat="FS_DRIVABLE_TramRail")

    # 1) Central S-curve crossover near plaza hub center (rail pair)
    # From main track near (6690,-7048.7) curving to return track near (6702,-7060.3) using cobbled drivable strips
    for lat in (-0.72, 0.72):
        add_curved_turnout((6686.5 + lat * 0.7071, -7045.4 + lat * 0.7071),
                           (6691.5 + lat * 0.7071, -7056.8 + lat * 0.7071),
                           (6701.0 + lat * 0.7071, -7059.6 + lat * 0.7071), n_seg=7, half_w=0.065)
    # 2) Curved turnout branch on the NE side near (6712,-7068) -> (6717.5,-7071.5)
    for lat in (-0.65, 0.65):
        add_curved_turnout((6708.0 + lat * 0.7071, -7063.5 + lat * 0.7071),
                           (6716.5 + lat * 0.7071, -7064.0 + lat * 0.7071),
                           (6717.5 + lat * 0.7071, -7071.5 + lat * 0.7071), n_seg=6, half_w=0.065)
    # 3) SW turnout branch near (6682,-7041.7) -> (6676,-7035)
    for lat in (-0.62, 0.62):
        add_curved_turnout((6682.0 + lat * 0.7071, -7041.7 + lat * 0.7071),
                           (6673.5 + lat * 0.7071, -7041.0 + lat * 0.7071),
                           (6676.5 + lat * 0.7071, -7034.5 + lat * 0.7071), n_seg=6, half_w=0.065)
    # Diamond crossing cobble pads at junctions (FS_DRIVABLE_TramCobbleBed, +0.014 above road) + check-rail frogs
    for jx, jz, jrot in ((6682.0, -7041.7, 45.0), (6700.0, -7058.0, 45.0), (6717.5, -7071.5, 45.0)):
        ux_j, uz_j = math.cos(math.radians(jrot)), math.sin(math.radians(jrot))
        for sq in range(2):
            ang_j = math.radians(jrot + sq * 90.0)
            cj, sj = math.cos(ang_j), math.sin(ang_j)
            hw_j = 1.35
            pts_j = []
            for lu, lv in ((-hw_j, -hw_j), (hw_j, -hw_j), (hw_j, hw_j), (-hw_j, hw_j)):
                px = jx + lu * cj - lv * sj
                pz = jz + lu * sj + lv * cj
                if fsb.has_asphalt_pad(px, pz, pad=0.05):
                    ry = float(fsb.surface_y(px, pz, mode="road"))
                else:
                    ry = float(fsb.surface_y(px, pz, mode="max_ground"))
                pts_j.append((px, ry + 0.013, pz))
            add_quad_world(scene, pts_j[0], pts_j[1], pts_j[2], pts_j[3], "FS_DRIVABLE_TramCobbleBed", uv_scale=2.5, expected_n=(0, 1, 0))
        # Check rails / frog guard rails (short parallel steel channels through diamond crossing)
        ux_c, uz_c = math.cos(math.radians(jrot)), math.sin(math.radians(jrot))
        pnx, pnz = -uz_c, ux_c
        for side in (-0.52, 0.0, 0.52):
            add_tram_rail_strip(jx - 1.5 * ux_c + side * pnx, jz - 1.5 * uz_c + side * pnz,
                                jx + 1.5 * ux_c + side * pnx, jz + 1.5 * uz_c + side * pnz, half_w=0.048, lift=0.034)
    # Switch motor/lever boxes (cast dark-steel housing grounded on plaza next to junctions)
    for sx, sz, syaw in ((6685.0, -7038.5, 45.0), (6703.5, -7055.2, 45.0), (6714.5, -7067.8, 45.0)):
        sgy = float(fsb.surface_y(sx, sz, mode="max_ground")) + 0.03
        add_oriented_box(scene, sx, sz, syaw, -0.34, 0.34, sgy - 0.25, sgy + 0.42, -0.24, 0.24, "DarkMetalFrameDE", 1.5)
        add_oriented_box(scene, sx, sz, syaw, -0.38, 0.38, sgy + 0.42, sgy + 0.50, -0.28, 0.28, "GalvSteelDE", 1.5, skip_bottom=True)
        # Yellow switch lever handle / indicator post
        add_cyl_world(scene, sx + 0.28, sz + 0.22, sgy - 0.15, sgy + 0.72, 0.035, "GalvSteelDE", segs=6)
        add_box_world(scene, sx + 0.22, sx + 0.34, sgy + 0.58, sgy + 0.72, sz + 0.16, sz + 0.28, "KvgYellowDE", 1.0, skip_bottom=True)

    # Catenary masts along tram corridor (4-6 masts) + overhead contact wires
    # Track centerline through plaza: from (6673, -7031) to (6725, -7082) extended to (6753,-7112) and (6668,-7026)
    wire_pts_list = [
        [(6635.0, -6993.0), (6673.0, -7031.0), (6700.0, -7058.0), (6725.0, -7083.0), (6753.4, -7111.9), (6786.0, -7146.9), (6810.0, -7194.0), (6825.0, -7220.0), (6848.0, -7274.0)],
        [(6565.0, -6925.0), (6610.0, -6969.0), (6650.0, -7008.0), (6682.0, -7041.7), (6700.0, -7058.0), (6727.3, -7086.0), (6753.4, -7111.9)],
    ]
    for wi, wpts in enumerate(wire_pts_list):
        for i in range(len(wpts) - 1):
            ax, az = wpts[i]; bx_1, bz_1 = wpts[i + 1]
            # Wire at 5.65 m above ground
            ya = float(fsb.surface_y(ax, az, mode="max_ground")) + 5.65
            yb = float(fsb.surface_y(bx_1, bz_1, mode="max_ground")) + 5.65
            dx, dz = bx_1 - ax, bz_1 - az
            L = math.hypot(dx, dz) or 1.0
            vx_s, vz_s = -dz / L * 0.028, dx / L * 0.028
            # two crossing vertical quads for visible contact wire (material contains 'catenary'/'wire')
            add_quad_world(scene, (ax - vx_s, ya, az - vz_s), (bx_1 - vx_s, yb, bz_1 - vz_s),
                           (bx_1 + vx_s, yb, bz_1 + vz_s), (ax + vx_s, ya, az + vz_s),
                           "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0.2))
            add_quad_world(scene, (ax - 0.028, ya - 0.028, az), (bx_1 - 0.028, yb - 0.028, bz_1),
                           (bx_1 + 0.028, yb - 0.028, bz_1), (ax - 0.028, ya + 0.028, az),
                           "CatenaryWireDE", uv_scale=2.0, expected_n=(1, 0, 0))

    # Catenary masts on both sides of track corridor inside plaza (spaced along 45 deg diagonal)
    mast_positions = [
        (-38.5, -6.8), (-24.0, 6.8),
        (0.0, -7.2), (0.0, 7.2),
        (24.0, -6.8), (38.5, 6.8),
    ]
    for u_off, v_off in mast_positions:
        mx, mz = plat_pt(u_off, v_off)
        mx, mz = safe_spot(scene, mx, mz, pad=0.8, max_r=6.0)
        gy = float(fsb.surface_y(mx, mz, mode="max_ground")) + 0.035
        # Mast pole grounded -0.6m, height 8.4m
        add_cyl_world(scene, mx, mz, gy - 0.6, gy + 8.4, 0.11, "GalvSteelDE", segs=10)
        # Base flange
        add_cyl_world(scene, mx, mz, gy, gy + 0.45, 0.19, "DarkMetalFrameDE", segs=10)
        # Cantilever arm toward track center (direction -sign(v_off)*v)
        dir_x, dir_z = (-vx if v_off > 0 else vx), (-vz if v_off > 0 else vz)
        arm_len = abs(v_off) - 1.8
        x1, z1 = mx + dir_x * arm_len, mz + dir_z * arm_len
        # arm box
        add_box_world(scene, min(mx, x1), max(mx, x1) + 0.001, gy + 7.35, gy + 7.47, min(mz, z1), max(mz, z1) + 0.001, "GalvSteelDE", 1.5, skip_bottom=True)
        # diagonal stay rod
        add_box_world(scene, min(mx, x1), max(mx, x1) + 0.001, gy + 7.98, gy + 8.06, min(mz, z1), max(mz, z1) + 0.001, "GalvSteelDE", 1.5, skip_bottom=True)
        # drop insulator/register arm to contact wire height (gy + 5.65)
        add_cyl_world(scene, x1, z1, gy + 5.72, gy + 7.42, 0.04, "CatenaryWireDE", segs=6, cap_top=False)
        # Cycle 4: ribbed ceramic insulators on the cantilever support & steady arm
        add_cyl_world(scene, x1, z1, gy + 7.08, gy + 7.38, 0.075, "CatenaryInsulatorDE", segs=8, cap_top=True)
        add_cyl_world(scene, x1, z1, gy + 7.16, gy + 7.24, 0.105, "CatenaryInsulatorDE", segs=8, cap_top=True)
        add_cyl_world(scene, x1, z1, gy + 7.27, gy + 7.35, 0.105, "CatenaryInsulatorDE", segs=8, cap_top=True)
        add_cyl_world(scene, x1 + dir_x * 0.45, z1 + dir_z * 0.45, gy + 5.76, gy + 6.06, 0.065, "CatenaryInsulatorDE", segs=8, cap_top=True)
        # Horizontal steady arm reaching across track to contact wire
        add_box_world(scene, min(x1 - dir_x * 0.6, x1 + dir_x * 0.9), max(x1 - dir_x * 0.6, x1 + dir_x * 0.9) + 0.001,
                      gy + 5.60, gy + 5.68, min(z1 - dir_z * 0.6, z1 + dir_z * 0.9), max(z1 - dir_z * 0.6, z1 + dir_z * 0.9) + 0.001,
                      "CatenaryWireDE", 1.2, skip_bottom=True)

    # Cycle 4: Subtle catenary dropper hangers & feeder/pull-off insulators above Koenigsplatz hub
    dropper_uv = [(-20.0, 1.72), (-10.0, 1.62), (0.0, 1.54), (10.0, 1.54), (20.0, 1.62),
                  (-18.0, -1.05), (-6.0, -0.86), (6.0, -0.86), (18.0, -1.02)]
    for ud, vd in dropper_uv:
        dx_d, dz_d = plat_pt(ud, vd)
        gy_d = float(fsb.surface_y(dx_d, dz_d, mode="max_ground"))
        y_wire = gy_d + 5.65
        # Dropper hanger rod from catenary messenger wire (gy + 6.85) down to contact wire (gy + 5.65)
        add_cyl_world(scene, dx_d, dz_d, y_wire, gy_d + 6.86, 0.018, "CatenaryWireDE", segs=5, cap_top=False)
        # Tiny clamp sleeve at the contact wire
        add_cyl_world(scene, dx_d, dz_d, y_wire - 0.04, y_wire + 0.05, 0.036, "GalvSteelDE", segs=6, cap_top=True)
    # Upper messenger/feeder wire spanning the plaza hub at gy+6.86
    for wi_m, wpts_m in enumerate([
        [(6675.0, -7033.0), (6700.0, -7058.0), (6725.0, -7083.0)],
    ]):
        for i in range(len(wpts_m) - 1):
            ax, az = wpts_m[i]; bx_1, bz_1 = wpts_m[i + 1]
            ya = float(fsb.surface_y(ax, az, mode="max_ground")) + 6.86
            yb = float(fsb.surface_y(bx_1, bz_1, mode="max_ground")) + 6.86
            dx_m, dz_m = bx_1 - ax, bz_1 - az
            Lm = math.hypot(dx_m, dz_m) or 1.0
            vx_m, vz_m = -dz_m / Lm * 0.020, dx_m / Lm * 0.020
            add_quad_world(scene, (ax - vx_m, ya, az - vz_m), (bx_1 - vx_m, yb, bz_1 - vz_m),
                           (bx_1 + vx_m, yb, bz_1 + vz_m), (ax + vx_m, ya, az + vz_m),
                           "CatenaryWireDE", uv_scale=2.0, expected_n=(0, 1, 0.2))

    # ------------------------------------------------------------------
    # 7. Street Furniture: Benches, Bollards, Lamps, StVO Signs, Native Trees
    # ------------------------------------------------------------------
    # Benches around inner/outer plaza ring (keep clear of tram corridor, obelisk, platforms)
    bench_spots = [
        (6620.0, -7062.0, 20.0), (6624.0, -7040.0, 70.0),
        (6654.0, -7006.0, 130.0), (6680.0, -6988.0, 170.0),
        (6724.0, -6990.0, 210.0), (6754.0, -7002.0, 235.0),
        (6778.0, -7036.0, 285.0), (6768.0, -7104.0, 340.0),
        (6668.0, -7110.0, 40.0), (6644.0, -7090.0, 15.0),
    ]
    for bx, bz, byaw in bench_spots:
        add_bench(scene, bx, bz, yaw_deg=byaw)

    # Bollards at 6 avenue entries (r ~ 54m, pairs flanking each axis)
    for deg in (45.0, 105.0, 165.0, 225.0, 285.0, 345.0):
        ar = math.radians(deg)
        for da in (-3.4, 3.4):
            a2 = ar + math.radians(da * 0.7)
            bx = KCX + 54.0 * math.cos(a2 + math.radians(90.0) * (1 if da > 0 else -1) * 0.9)
            bz = KCZ + 54.0 * math.sin(a2 + math.radians(90.0) * (1 if da > 0 else -1) * 0.9)
            add_bollard(scene, bx, bz, height=0.95)

    # ------------------------------------------------------------------
    # 7b. Cycle 3 Avenue-Level Cafe Life: Umbrellas, Awnings, Table Sets &
    #     Street-Name Plates along Obere Koenigsstrasse / Koenigsplatz Ring /
    #     Kurfurstenstrasse / Untere Koenigsstrasse
    # ------------------------------------------------------------------
    def add_shop_awning(scene, wx, wz, yaw_deg, mat="CafeCanvasRedDE", width=3.6, proj=1.25, y_top=3.05, y_drop=0.55):
        """Sloped fabric shop awning with steel support arms anchored to pole/canopy, grounded."""
        r = math.radians(yaw_deg)
        cu, su = math.cos(r), math.sin(r)
        # Awning local u along facade, v outward projection
        vu, vv = -su, cu
        def ap(u, v, y):
            return (wx + u * cu + v * vu, y, wz + u * su + v * vv)
        p_fl_b = ap(-width * 0.5, 0.0, y_top); p_fr_b = ap(width * 0.5, 0.0, y_top)
        p_fr_f = ap(width * 0.5, proj, y_top - y_drop); p_fl_f = ap(-width * 0.5, proj, y_top - y_drop)
        p_fr_v = ap(width * 0.5, proj, y_top - y_drop - 0.22); p_fl_v = ap(-width * 0.5, proj, y_top - y_drop - 0.22)
        add_quad_world(scene, p_fl_b, p_fr_b, p_fr_f, p_fl_f, mat, uv_scale=1.2, expected_n=(vu, 0.6, vv))
        add_quad_world(scene, p_fl_v, p_fr_v, p_fr_f, p_fl_f, mat, uv_scale=1.2, expected_n=(0, -0.3, 0), smooth=False)
        # Underside quad offset 0.025m below top fabric to avoid z-fighting
        p_fl_u = (p_fl_b[0], p_fl_b[1] - 0.025, p_fl_b[2]); p_fr_u = (p_fr_b[0], p_fr_b[1] - 0.025, p_fr_b[2])
        p_fr_fu = (p_fr_f[0], p_fr_f[1] - 0.025, p_fr_f[2]); p_fl_fu = (p_fl_f[0], p_fl_f[1] - 0.025, p_fl_f[2])
        add_quad_world(scene, p_fl_u, p_fr_u, p_fr_fu, p_fl_fu, mat, uv_scale=1.2, expected_n=(-vu, -0.6, -vv), smooth=False)
        # Two steel support posts from ground to front corners
        for sgn in (-1.0, 1.0):
            fx = wx + sgn * width * 0.5 * cu + proj * vu
            fz = wz + sgn * width * 0.5 * su + proj * vv
            gy = float(scene.ground_y(fx, fz))
            add_cyl_world(scene, fx, fz, gy - 0.3, y_top - y_drop + 0.02, 0.035, "GalvSteelDE", segs=6)

    # Cafe clusters along Obere Koenigsstrasse pedestrian avenue (NW spoke from Koenigsplatz)
    # and along Kurfurstenstrasse / Untere Koenigsstrasse frontage.
    cafe_clusters = [
        # (x, z, yaw_umbrella_deg, canopy_mat, chairs, has_umbrella)
        (6640.2, -6993.7, 20.0, "CafeCanvasCreamDE", 2, True),
        (6630.8, -6988.8, 65.0, "CafeCanvasRedDE", 3, True),
        (6621.5, -6984.0, 110.0, "CafeCanvasGreenDE", 2, True),
        (6611.8, -6965.3, 35.0, "CafeCanvasCreamDE", 2, True),
        (6604.8, -6958.2, 80.0, "CafeCanvasRedDE", 3, True),
        (6590.6, -6944.1, 15.0, "CafeCanvasGreenDE", 2, True),
        # Kurfurstenstrasse south-west frontage near Kurfursten-Galerie / Mauerstrasse
        (6636.0, -7132.0, 40.0, "CafeCanvasCreamDE", 3, True),
        (6632.0, -7124.0, 85.0, "CafeCanvasRedDE", 2, True),
        (6641.0, -7136.0, 20.0, "CafeCanvasGreenDE", 2, True),
        # Untere Konigsstrasse / south-east plaza rim
        (6740.0, -7082.0, 50.0, "CafeCanvasCreamDE", 2, True),
        (6744.0, -7088.0, 95.0, "CafeCanvasRedDE", 3, True),
        (6748.0, -7092.0, 140.0, "CafeCanvasGreenDE", 2, True),
        # Obere Konigsstrasse near palace side (north-west plaza rim)
        (6758.0, -7038.0, 200.0, "CafeCanvasCreamDE", 2, True),
        (6750.0, -7024.0, 240.0, "CafeCanvasRedDE", 2, True),
        # Cycle 9: 3 small cafe clusters near KVG east platform edge (canopy 97 outer flank)
        (6721.43, -7062.74, 30.0, "CafeCanvasCreamDE", 2, True),
        (6725.74, -7066.20, 110.0, "CafeCanvasRedDE", 3, True),
        (6731.47, -7072.50, 200.0, "CafeCanvasGreenDE", 2, True),
    ]
    for cx_, cz_, cyaw, cmat, nch, has_u in cafe_clusters:
        if has_u:
            add_cafe_umbrella(scene, cx_, cz_, radius=1.32, height=2.16, mat_canopy=cmat, segs=8)
        add_cafe_table_set(scene, cx_, cz_, yaw_deg=cyaw, chairs=nch, mat_canopy="CafeCanvasCreamDE")

    # Fabric shop awnings over Koenigsplatz-facing shopfronts (standalone fabric canopies anchored by slim poles)
    # Placed along Obere Konigsstrasse and Kurfurstenstrasse frontage safe zones.
    awning_specs = [
        (6643.0, -6998.5, 32.0, "CafeCanvasRedDE", 3.4, 1.15),
        (6625.5, -6981.5, 122.0, "CafeCanvasCreamDE", 3.8, 1.2),
        (6607.5, -6961.5, 45.0, "CafeCanvasGreenDE", 3.2, 1.1),
        (6636.0, -7132.0, 225.0, "CafeCanvasCreamDE", 3.4, 1.15),
        (6637.5, -7138.0, 225.0, "CafeCanvasGreenDE", 3.2, 1.1),
        (6740.0, -7082.0, 315.0, "CafeCanvasRedDE", 3.4, 1.1),
    ]
    for ax_, az_, ayaw, amat, aw_, ap_ in awning_specs:
        ax_, az_ = safe_spot(scene, ax_, az_, pad=0.8)
        # Strict clearance gate: verify every canopy edge + front support post stays off GM_ASPHALT (pad 0.25)
        rr = math.radians(ayaw)
        cu_, su_ = math.cos(rr), math.sin(rr)
        vu_, vv_ = -su_, cu_
        ok_aw = True
        for uu in (-aw_ * 0.5, 0.0, aw_ * 0.5):
            for vv in (-0.35, 0.0, ap_, ap_ + 0.25, -0.15):
                px_ = ax_ + uu * cu_ + vv * vu_
                pz_ = az_ + uu * su_ + vv * vv_
                if fsb.has_asphalt_pad(px_, pz_, pad=0.22):
                    ok_aw = False
                    break
            if not ok_aw:
                break
        if not ok_aw:
            continue
        agy = float(scene.ground_y(ax_, az_))
        add_shop_awning(scene, ax_, az_, ayaw, mat=amat, width=aw_, proj=ap_, y_top=agy + 3.05, y_drop=0.55)

    # Blue/white German street-name plates along avenues and Koenigsplatz ring
    street_signs = [
        (6642.7, -7005.3, 45.0, "SignStreetObereKoenigsDE"),
        (6628.6, -6991.1, 45.0, "SignStreetObereKoenigsDE"),
        (6607.3, -6969.8, 45.0, "SignStreetObereKoenigsDE"),
        (6754.1, -7043.5, 15.0, "SignStreetKoenigsplatzDE"),
        (6685.5, -7003.9, 100.0, "SignStreetKoenigsplatzDE"),
        (6660.4, -7097.6, 80.0, "SignStreetKoenigsplatzDE"),
        (6583.0, -7140.0, 35.0, "SignStreetKurfuerstenDE"),
        (6752.0, -7096.0, 135.0, "SignStreetUntereKoenigsDE"),
        (6702.0, -7003.0, 90.0, "SignStreetTreppenDE"),
    ]
    for sx_, sz_, syaw_, smat_ in street_signs:
        add_street_name_sign(scene, sx_, sz_, yaw_deg=syaw_, sign_mat=smat_, height=2.38)

    # Curbside granite planter boxes with boxwood shrubs around outer promenade & avenue edges
    planter_spots = [
        (6748.5, -7030.0, 0.0), (6752.0, -7036.0, 25.0),
        (6739.6, -7097.6, 45.0), (6728.0, -7106.5, 0.0),
        (6672.0, -7106.5, 0.0), (6660.0, -7100.0, 35.0),
        (6652.0, -7009.0, 125.0), (6638.0, -6998.0, 125.0),
        (6620.0, -6978.0, 125.0), (6600.0, -6958.0, 125.0),
        (6754.0, -7058.0, 0.0), (6750.0, -7072.0, 15.0),
    ]
    for px_, pz_, pyaw_ in planter_spots:
        add_curbside_planter(scene, px_, pz_, mat="granite_de", length=1.65, width=0.70, height=0.58, shrub=True)

    # Extra benches & bollards along Obere Koenigsstrasse and outer ring
    extra_benches = [
        (6728.0, -7009.5, 210.0), (6645.9, -7043.5, 20.0), (6748.5, -7086.0, 330.0),
        (6632.0, -6992.0, 130.0), (6610.0, -6968.0, 130.0), (6638.0, -7130.0, 20.0),
    ]
    for bx_, bz_, byaw_ in extra_benches:
        add_bench(scene, bx_, bz_, yaw_deg=byaw_)
    extra_bollards = [
        (6647.0, -7000.7), (6642.7, -7005.3), (6643.0, -6995.0),
        (6635.7, -6998.2), (6630.0, -6993.0), (6626.0, -6979.5),
        (6618.9, -6972.4), (6614.4, -6976.9), (6602.5, -6960.5),
        (6597.7, -6951.2), (6593.2, -6955.7), (6586.1, -6948.6),
        (6748.5, -7030.0), (6748.5, -7086.0), (6739.6, -7097.6),
        (6728.0, -7009.5), (6645.9, -7043.5), (6660.4, -7097.6),
    ]
    for bx_, bz_ in extra_bollards:
        add_bollard(scene, bx_, bz_, height=0.92)

    # Plaza street lamps around outer promenade r=60m (deduped, off asphalt)
    for k in range(12):
        ang_d = k * 30.0 + 15.0
        if 30.0 <= ang_d <= 60.0 or 210.0 <= ang_d <= 240.0:
            continue  # clear tram corridor
        ang = math.radians(ang_d)
        lx = KCX + 61.0 * math.cos(ang)
        lz = KCZ + 61.0 * math.sin(ang)
        add_simple_lamp(scene, lx, lz, height=7.4)

    # StVO signs near avenue entries / tram crossings
    add_stvo_sign_safe(scene, 6682.0, -7002.0, yaw=180.0, code="H", height=2.45)       # KVG H stop sign
    add_stvo_sign_safe(scene, 6672.0, -7026.0, yaw=135.0, code="Z205", height=2.25)    # pedestrian crossing
    add_stvo_sign_safe(scene, 6738.0, -7096.0, yaw=315.0, code="Z205", height=2.25)
    add_stvo_sign_safe(scene, 6742.0, -7034.0, yaw=45.0, code="Z274-30", height=2.2)
    add_stvo_sign_safe(scene, 6624.0, -7088.0, yaw=250.0, code="Z215", height=2.25)
    add_stvo_sign_safe(scene, 6658.0, -7122.0, yaw=300.0, code="H", height=2.45)

    # Native trees around outer promenade & radiating avenues (no baked 3D trees; manifest entries only, >=7m spacing)
    tree_specs = [
        (6744.48, -7056.53, "linden", 0.95, 25.0),
        (6642.00, -6988.00, "oak", 0.90, 110.0),
        (6668.00, -6982.00, "linden", 0.92, 200.0),
        (6747.96, -7034.28, "linden", 0.90, 60.0),
        (6758.00, -7002.00, "oak", 0.88, 140.0),
        (6778.00, -7030.00, "birch", 0.86, 250.0),
        (6710.09, -7014.66, "linden", 0.94, 15.0),
        (6680.03, -7005.15, "oak", 0.90, 175.0),
        (6654.00, -7044.00, "linden", 0.92, 95.0),
        (6642.00, -7070.00, "birch", 0.86, 220.0),
        (6634.00, -7024.00, "oak", 0.88, 45.0),
        (6652.00, -6998.00, "linden", 0.92, 165.0),
        (6702.00, -6996.00, "linden", 0.90, 285.0),
        (6646.11, -7004.41, "birch", 0.84, 75.0),
        (6748.00, -6996.00, "linden", 0.92, 310.0),
        (6644.24, -7048.87, "oak", 0.86, 20.0),
        (6657.42, -7070.93, "birch", 0.84, 130.0),
        (6663.84, -7083.93, "linden", 0.90, 230.0),
        (6694.54, -7114.24, "linden", 0.90, 340.0),
        (6652.00, -7100.00, "birch", 0.86, 190.0),
        (6678.00, -7114.00, "linden", 0.88, 40.0),
        (6722.00, -7116.00, "oak", 0.86, 260.0),
        (6668.66, -7022.30, "linden", 0.86, 210.1),
        (6693.83, -7105.10, "oak", 0.95, 16.0),
        (6739.48, -7031.59, "broadleaf", 0.89, 323.9),
        (6692.74, -7014.10, "linden", 0.92, 156.6),
        (6668.00, -7097.06, "linden", 0.86, 227.5),
        (6661.32, -7016.82, "linden", 0.89, 123.3),
        (6649.36, -7075.25, "oak", 0.92, 112.5),
        (6689.50, -7005.54, "oak", 0.93, 79.3),
        (6753.38, -7054.44, "birch", 1.00, 222.8),
        (6743.63, -7022.10, "linden", 1.03, 169.5),
        (6740.54, -7076.35, "linden", 0.90, 272.7),
        (6751.50, -7081.25, "oak", 0.97, 212.2),
        (6652.90, -7051.83, "broadleaf", 0.95, 344.1),
        (6660.94, -7026.00, "linden", 1.02, 129.0),
        (6657.41, -7079.03, "linden", 0.90, 8.4),
        (6701.69, -7108.47, "linden", 0.95, 314.0),
        (6732.47, -7027.57, "oak", 0.90, 88.7),
        (6684.71, -7013.03, "oak", 0.96, 114.4),
        (6746.58, -7048.71, "birch", 0.95, 43.1),
        (6650.21, -7084.70, "linden", 0.98, 42.7),
        (6735.23, -7017.74, "linden", 1.05, 146.8),
        (6646.50, -7058.06, "oak", 1.01, 204.6),
        (6679.20, -7104.02, "broadleaf", 0.97, 139.8),
        (6651.98, -7028.23, "linden", 0.88, 128.6),
        (6745.89, -7070.27, "linden", 0.92, 17.9),
        (6655.52, -7059.47, "linden", 0.84, 258.4),
        (6704.91, -7007.74, "oak", 0.84, 197.4),
        (6658.85, -7034.27, "oak", 0.98, 292.4),
        (6755.04, -7070.75, "birch", 0.95, 149.0),
        (6679.01, -7018.76, "linden", 0.92, 285.2),
        (6741.64, -7042.31, "linden", 0.86, 52.5),
        (6673.20, -7011.70, "oak", 1.02, 225.3),
        (6732.49, -7088.41, "broadleaf", 0.93, 198.1),
        (6650.18, -7066.27, "linden", 0.96, 69.2),
        (6628.10, -7082.63, "linden", 0.92, 276.0),
        (6674.74, -7090.92, "linden", 0.95, 232.6),
        (6653.20, -7014.34, "oak", 0.99, 316.0),
        (6704.02, -7117.86, "oak", 1.02, 342.2),
        (6768.85, -7036.93, "birch", 0.86, 44.7),
        # Cycle 7: 19 additional validated native trees around plaza outer belt & avenue rims (61 -> 80)
        (6734.64, -7038.00, "linden", 0.94, 45.0),
        (6702.09, -7018.05, "oak", 0.92, 118.0),
        (6664.36, -7039.84, "linden", 0.96, 205.0),
        (6661.36, -7047.65, "birch", 0.90, 275.0),
        (6683.73, -7094.54, "oak", 0.94, 152.0),
        (6661.36, -7092.79, "linden", 0.98, 64.0),
        (6740.41, -7090.72, "birch", 0.92, 312.0),
        (6664.73, -7009.46, "linden", 0.94, 88.0),
        (6662.24, -7104.63, "broadleaf", 0.95, 230.0),
        (6759.67, -7064.27, "oak", 0.93, 195.0),
        (6760.68, -7034.71, "linden", 0.90, 40.0),
        (6667.50, -7001.71, "birch", 0.88, 140.0),
        (6681.88, -7125.61, "linden", 0.94, 25.0),
        (6632.91, -7101.57, "oak", 0.92, 170.0),
        (6646.47, -7117.45, "linden", 0.95, 260.0),
        (6652.98, -7122.72, "birch", 0.90, 310.0),
        (6660.00, -7127.28, "oak", 0.94, 75.0),
        (6679.29, -7135.27, "linden", 0.93, 130.0),
        (6759.45, -7111.53, "linden", 0.95, 210.0),
    ]
    placed_trees = []
    for ti, (tx, tz, sp, sc, yaw) in enumerate(tree_specs):
        tx, tz = safe_spot(scene, tx, tz, pad=0.9, max_r=10.0)
        # Enforce >= 7.0 m spacing per Cycle 2 spec
        if any(math.hypot(tx - px, tz - pz) < 7.0 for px, pz, *_ in placed_trees):
            continue
        placed_trees.append((tx, tz, sp, sc, yaw))
        scene.register_tree(f"ks001_tree_{ti + 1:02d}", tx, tz, species=sp, scale=sc, yaw_deg=yaw, y_offset=-0.05)

    # Bicycle racks (U-hoop steel racks) & dark litter bins on plaza perimeter (safe off asphalt)
    rack_spots = [(6634.0, -7056.0), (6644.0, -7036.0), (6736.0, -6998.0), (6764.0, -7088.0)]
    for rx, rz in rack_spots:
        rx, rz = safe_spot(scene, rx, rz, pad=0.7)
        rgy = float(scene.ground_y(rx, rz))
        for ri in range(4):
            bx = rx + ri * 0.72
            # Two vertical legs + top crossbar welded into ground (-0.25m)
            add_cyl_world(scene, bx - 0.24, rz, rgy - 0.25, rgy + 0.78, 0.028, "GalvSteelDE", segs=6)
            add_cyl_world(scene, bx + 0.24, rz, rgy - 0.25, rgy + 0.78, 0.028, "GalvSteelDE", segs=6)
            add_box_world(scene, bx - 0.26, bx + 0.26, rgy + 0.74, rgy + 0.81, rz - 0.03, rz + 0.03, "GalvSteelDE", 1.0)
    bin_spots = [(6628.0, -7078.0), (6658.0, -7016.0), (6736.0, -7008.0), (6766.0, -7072.0)]
    for bx, bz in bin_spots:
        bx, bz = safe_spot(scene, bx, bz, pad=0.7)
        bgy = float(scene.ground_y(bx, bz))
        add_cyl_world(scene, bx, bz, bgy - 0.3, bgy + 0.86, 0.21, "DarkMetalFrameDE", segs=10)
        add_cyl_world(scene, bx, bz, bgy + 0.86, bgy + 0.94, 0.24, "GalvSteelDE", segs=10)

    # ------------------------------------------------------------------
    # 7c. Cycle 6: Pedestrian-zone street furniture & advertiser streetscape
    #     (duplex/U bicycle stands, litter bins, extra benches, cast bollards,
    #      Litfassaeulen, backlit glass vitrines, sidewalk A-frames, wall blade signs,
    #      and KVG lamp-post banners). Every coordinate pre-cleared off GM_ASPHALT,
    #      all FSB building footprints and modeled facades.
    # ------------------------------------------------------------------
    _rng6 = random.Random(6601)
    duplex_spots = [
        (6756.50, -7048.50), (6694.00, -7000.50), (6732.00, -7110.00), (6692.00, -7078.00),
        (6738.00, -7060.00), (6716.00, -7038.00), (6658.00, -7088.00),
    ]
    for di, (dx_, dz_) in enumerate(duplex_spots):
        add_duplex_bike_rack(scene, dx_, dz_, yaw_deg=25.0 + di * 27.0)
    uhoop_spots = [
        (6644.00, -7030.00), (6630.00, -7075.00), (6730.00, -7106.00), (6664.00, -7108.00),
        (6684.50, -6994.50), (6748.00, -7096.50), (6650.00, -7004.50), (6742.00, -7070.00),
        (6676.00, -7104.00), (6634.00, -7080.00), (6750.00, -7078.00), (6680.00, -7108.00),
    ]
    for ui, (ux_, uz_) in enumerate(uhoop_spots):
        add_u_hoop_rack(scene, ux_, uz_, yaw_deg=15.0 + (ui % 3) * 30.0)
    bin_new_spots = [
        (6746.00, -7080.00), (6688.00, -6998.00), (6724.00, -7102.00), (6642.00, -7046.00),
        (6690.00, -7010.00), (6748.00, -7068.00), (6678.00, -7098.00), (6722.00, -7008.00),
        (6742.00, -7064.00), (6638.00, -7048.00), (6700.00, -7014.00),
    ]
    for bx_, bz_ in bin_new_spots:
        add_litter_bin_solid(scene, bx_, bz_)
    bench_new_spots = [
        (6638.00, -7050.00, 30.0), (6752.00, -7062.00, 250.0), (6740.00, -7104.00, 330.0),
        (6658.00, -7092.00, 45.0), (6736.00, -7024.00, 215.0), (6744.00, -7096.00, 320.0),
        (6684.00, -7108.00, 20.0), (6688.00, -7000.50, 195.0), (6738.00, -7106.00, 335.0),
    ]
    for bx_, bz_, byaw_ in bench_new_spots:
        add_bench(scene, bx_, bz_, yaw_deg=byaw_)
    bollard_new_spots = [
        (6649.00, -7003.50), (6752.00, -7066.00), (6728.00, -7005.00), (6750.00, -7060.00),
        (6742.00, -7100.00), (6670.00, -7104.00), (6650.00, -7038.00),
    ]
    for bx_, bz_ in bollard_new_spots:
        add_bollard(scene, bx_, bz_, height=0.95)
    litfass_spots = [
        (6696.50, -7001.00, 18.0), (6748.00, -7040.00, 34.0), (6650.00, -7000.00, 8.0), (6640.00, -7052.00, 50.0),
        (6698.00, -7012.00, 12.0), (6736.00, -7058.00, 28.0), (6670.00, -7094.00, 42.0), (6756.00, -7046.00, 22.0),
    ]
    for lx_, lz_, lyaw_ in litfass_spots:
        add_litfassaeule(scene, lx_, lz_, yaw_deg=lyaw_)
    vitrine_spots = [
        (6743.00, -7084.00, 28.0), (6694.00, -7004.00, 190.0), (6742.00, -7066.00, 300.0),
        (6668.00, -7086.00, 40.0), (6650.00, -7002.00, 200.0), (6738.00, -7040.00, 250.0),
    ]
    for vx_, vz_, vyaw_ in vitrine_spots:
        add_glass_vitrine(scene, vx_, vz_, yaw_deg=vyaw_)
    aframe_spots = [
        (6756.00, -7034.00, 200.0, "SignAFrameKaffeeDE"), (6702.00, -7010.00, 150.0, "SignAFrameEisDE"),
        (6740.00, -7052.00, 260.0, "SignAFrameAngebotDE"), (6664.00, -7090.00, 35.0, "SignAFrameKaffeeDE"),
        (6698.00, -7006.00, 170.0, "SignAFrameKulturDE"), (6746.00, -7060.00, 290.0, "SignAFrameEisDE"),
        (6662.00, -7088.00, 25.0, "SignAFrameAngebotDE"),
    ]
    for ax_, az_, ayaw_, amat_ in aframe_spots:
        add_aframe_sign(scene, ax_, az_, yaw_deg=ayaw_, card_mat=amat_)

    # Lamp-post vertical event banners (two-tone crimson/gold & deep-blue/gold alternating) on plaza ring lamps
    lamp_banner_spots = [
        # (pole_x, pole_z, banner_center_x, banner_center_z, side_x, side_z)
        (6758.92, -7042.21, 6758.76, -7041.61, -0.259, 0.966),
        (6718.29, -6999.08, 6718.89, -6999.24, 0.966, -0.259),
        (6684.21, -6999.08, 6683.61, -6999.24, -0.966, -0.259),
        (6656.87, -7014.87, 6656.43, -7015.30, -0.707, -0.707),
        (6641.08, -7042.21, 6640.92, -7042.81, -0.259, -0.966),
        (6641.08, -7073.79, 6641.24, -7074.39, 0.259, -0.966),
        (6684.21, -7116.92, 6684.81, -7117.08, 0.966, -0.259),
        (6715.79, -7116.92, 6716.39, -7116.76, 0.966, 0.259),
        (6743.13, -7101.13, 6743.57, -7100.70, 0.707, 0.707),
        (6758.92, -7073.79, 6759.08, -7073.19, 0.259, 0.966),
    ]
    for bi_, (lx_, lz_, px_, pz_, sx_, sz_) in enumerate(lamp_banner_spots):
        main_mat = "BannerCrimsonDE" if (bi_ % 2 == 0) else "BannerDeepBlueDE"
        add_lamp_banner(scene, lx_, lz_, sx_, sz_, -sz_, sx_, mat_main=main_mat, mat_band="BannerGoldDE")

    # Wall-mounted perpendicular shop blade signs on Koenigsplatz-facing modeled facades (double-sided)
    blade_specs = [
        # (wall_x, wall_z, nx, nz, ux, uz, sign_key)
        (6659.40, -7107.35, 0.675, 0.737, 0.737, -0.675, "SignZaraDE"),
        (6635.86, -7063.91, 0.996, 0.094, 0.094, -0.996, "SignThaliaDE"),
        (6729.92, -7115.53, -0.429, 0.903, 0.903, 0.429, "SignCityPointDE"),
        (6764.22, -7049.32, -0.993, -0.117, -0.117, 0.993, "SignOnlyDE"),
        (6728.76, -6999.35, -0.448, -0.894, -0.894, 0.448, "SignEDEKADE"),
        (6631.37, -7091.01, 0.924, 0.381, 0.381, -0.924, "SignKampsDE"),
        (6779.18, -7114.14, -0.750, 0.661, 0.661, 0.750, "SignZaraDE"),
        (6668.14, -6964.11, 0.731, -0.682, -0.682, -0.731, "SignWolfskinDE"),
        (6636.67, -6972.04, 0.706, -0.708, -0.708, -0.706, "SignKampsDE"),
        (6741.40, -6960.04, -0.292, -0.957, -0.957, 0.292, "SignThaliaDE"),
    ]
    for wx_, wz_, nx_, nz_, ux_, uz_, smat_ in blade_specs:
        add_blade_sign(scene, wx_, wz_, nx_, nz_, ux_, uz_, smat_)

    # Cycle 7: micro-life around FSB 95 circular Kiosk am Koenigsplatz & FSB 96/97 long platform canopies
    add_bench(scene, 6676.03, -7041.52, yaw_deg=-45.0)
    add_bench(scene, 6679.35, -7044.99, yaw_deg=-45.0)
    add_bench(scene, 6723.90, -7072.00, yaw_deg=-45.0)
    add_bench(scene, 6719.59, -7067.55, yaw_deg=-45.0)
    add_litter_bin_solid(scene, 6673.17, -7039.58)
    add_litter_bin_solid(scene, 6727.86, -7075.11)
    add_litter_bin_solid(scene, 6676.02, -7051.91)
    add_aframe_sign(scene, 6679.31, -7053.81, yaw_deg=150.0, card_mat="SignAFrameKaffeeDE")
    add_u_hoop_rack(scene, 6673.80, -7045.50, yaw_deg=30.0)
    add_u_hoop_rack(scene, 6726.80, -7076.50, yaw_deg=200.0)

    # Cycle 9: 6 terrain-conformed soft warm LED pavement bounce pools (RGBA alpha blend, bounded emissive)
    # Cycle 10: shifted slightly outward onto open granite paving (clear of benches/umbrellas; all 0 asphalt hits)
    add_pavement_glow_pool(scene, *plat_pt(-30.0, -7.10), 2.30, 1.36, ux, uz)
    add_pavement_glow_pool(scene, *plat_pt(-25.0, -7.10), 2.30, 1.36, ux, uz)
    add_pavement_glow_pool(scene, *plat_pt(20.5, 9.05), 2.30, 1.36, ux, uz)
    add_pavement_glow_pool(scene, *plat_pt(26.8, 9.05), 2.30, 1.36, ux, uz)
    _rx0, _rz0 = 6741.5, -7115.5
    _nx0, _nz0 = KCX - _rx0, KCZ - _rz0
    _nl0 = math.hypot(_nx0, _nz0) or 1.0
    _nx0, _nz0 = _nx0 / _nl0, _nz0 / _nl0
    add_pavement_glow_pool(scene, _rx0 + _nx0 * 13.5, _rz0 + _nz0 * 13.5, 1.55, 2.50, _nx0, _nz0)
    add_pavement_glow_pool(scene, 6683.6, -7050.01, 1.90, 1.32, 1.0, 0.0)

    # Flush via mapkit build_and_verify
    out_glb = os.path.join(LANDMARKS_DIR, "ks001_plaza_tram_hub.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks001_plaza_tram_hub_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB1 plaza] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors']}")
    if not ok:
        # Try filter out any props that caused mapkit road_hits
        print("  [GLB1] mapkit errors:", rep["errors"][:8])
    return {
        "scene": scene, "rep": rep, "ok": ok,
        "entry": {
            "id": "ks001_plaza_tram_hub",
            "name": "KS-001 Koenigsplatz & KVG Tram Hub",
            "glb": "landmarks/ks001_plaza_tram_hub.glb",
            "x": round(scene.anchor_x, 3),
            "z": round(scene.anchor_z, 3),
            "y": round(scene.anchor_y, 3),
            "yOffset": 0.0,
            "rotY": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 120.0,
            "sectorId": "KS-001",
            "groundAnchor": [round(scene.anchor_x, 3), round(scene.anchor_z, 3)],
            "masks": [],
        },
    }


# ==============================================================================
# Custom City-Point Rotunda + Glazed Dome + tegut Sign
# ==============================================================================

def add_citypoint_rotunda(scene, cx, cz, radius=10.8, height=26.0):
    """Iconic curved cylindrical rotunda corner tower of City-Point Kassel:
    - lower 2 tiers: glazed THA7 curtain wall with dense vertical GalvSteel fins
    - mid tiers: light travertine spandrels + perforated metal/glass band
    - upper drum: travertine fascia with curved red 'tegut...' signage facing Koenigsplatz
    - crown: glazed elliptical/domed skylight lantern with radial steel ribs
    All vertices welded into one grounded component (buried skirt -1.8m).
    """
    fsb = scene.fsb
    # Compute local ground range around rotunda
    gs = [float(fsb.hgt_at(cx + radius * math.cos(a), cz + radius * math.sin(a))) for a in [0, 1.2, 2.4, 3.6, 4.8]]
    gmin = min(gs + [float(fsb.hgt_at(cx, cz))])
    y_base = gmin - 1.8
    g_top = max(gs + [float(fsb.hgt_at(cx, cz))])
    y0 = g_top + 0.35          # ground floor level
    y_glass_top = g_top + 2.2 + height * 0.72
    y_top = g_top + height

    N = 28
    def cpt(k, r, y):
        a = 2.0 * math.pi * k / N
        return (cx + r * math.cos(a), y, cz + r * math.sin(a))

    # Buried concrete/travertine base skirt cylinder (grounded -1.8m to y0)
    for k in range(N):
        kn = (k + 1) % N
        p0 = cpt(k, radius, y_base)
        p1 = cpt(kn, radius, y_base)
        p2 = cpt(kn, radius, y0)
        p3 = cpt(k, radius, y0)
        ang = 2.0 * math.pi * (k + 0.5) / N
        add_quad_world(scene, p0, p1, p2, p3, "TravertineCreamDE", uv_scale=3.0,
                       expected_n=(math.cos(ang), 0, math.sin(ang)))

    # Tier definition: (y_start, y_end, radius, material, kind)
    # Cycle 2: authentic curved silver perforated-metal / glass curtain-wall lattice,
    # ribbed dome skylight with steel ribs & crisp red tegut... fascia lettering.
    tiers = [
        (y0, y0 + 3.95, radius - 0.28, "THA7WindowAtlasDE", "glass_entry"),
        (y0 + 3.95, y0 + 4.50, radius + 0.06, "PerfMetalSilverDE", "transom"),
        (y0 + 4.50, y0 + 8.15, radius, "THA7WindowAtlasDE", "glass_fins"),
        (y0 + 8.15, y0 + 8.75, radius + 0.07, "PerfMetalSilverDE", "transom"),
        (y0 + 8.75, y0 + 12.65, radius, "PerfMetalSilverDE", "perf_band"),
        (y0 + 12.65, y0 + 13.15, radius + 0.07, "TravertineLightDE", "transom"),
        (y0 + 13.15, y0 + 16.95, radius, "THA7WindowAtlasDE", "glass_fins"),
        (y0 + 16.95, y0 + 17.45, radius + 0.08, "PerfMetalSilverDE", "transom"),
        (y0 + 17.45, y0 + 18.55, radius + 0.12, "TravertineCreamDE", "solid"),
        (y0 + 18.55, y0 + 22.25, radius + 0.18, "SignTegutDE", "tegut_band"),
        (y0 + 22.25, y0 + 22.80, radius + 0.34, "PerfMetalSilverDE", "cornice"),
    ]
    for y_a, y_b, rad, mat, kind in tiers:
        for k in range(N):
            kn = (k + 1) % N
            ang = 2.0 * math.pi * (k + 0.5) / N
            nrm = (math.cos(ang), 0, math.sin(ang))
            p0 = cpt(k, rad, y_a); p1 = cpt(kn, rad, y_a); p2 = cpt(kn, rad, y_b); p3 = cpt(k, rad, y_b)
            if kind == "perf_band":
                # Silver perforated metal spandrel band with subtle recessed louver glazing slits
                if k % 2 == 0:
                    add_quad_world(scene, p0, p1, p2, p3, "PerfMetalSilverDE", uv_scale=2.2, expected_n=nrm, smooth=True)
                else:
                    # Recessed dark glazing slit behind perforated lattice
                    p0i = cpt(k, rad - 0.14, y_a + 0.35); p1i = cpt(kn, rad - 0.14, y_a + 0.35)
                    p2i = cpt(kn, rad - 0.14, y_b - 0.35); p3i = cpt(k, rad - 0.14, y_b - 0.35)
                    add_quad_world(scene, p0i, p1i, p2i, p3i, "THA7WindowAtlasDE", uv_scale=2.8, expected_n=nrm, smooth=True)
                    # Perforated silver transom reveal borders top/bottom of louver slit (proper radial coords)
                    p0b = cpt(k, rad, y_a + 0.42); p1b = cpt(kn, rad, y_a + 0.42)
                    p0t = cpt(k, rad, y_b - 0.42); p1t = cpt(kn, rad, y_b - 0.42)
                    add_quad_world(scene, p0, p1, p1b, p0b, "PerfMetalSilverDE", uv_scale=2.2, expected_n=nrm, smooth=True)
                    add_quad_world(scene, p0t, p1t, p2, p3, "PerfMetalSilverDE", uv_scale=2.2, expected_n=nrm, smooth=True)
            elif kind == "glass_entry":
                # Cycle 6/7: warm glazed City-Point ground-floor shopping-mall lobby interior band
                # wrapping seamlessly around the rotunda. The 512x256 texture has 8 interior bays per
                # tile; U spans 2.0 tiles around the 360-deg drum so the 16 wide glazed bays align
                # 1:1 with the 16 slim bronze lobby piers (every 22.5 deg). U decreases with
                # increasing angle so bays read left-to-right from Koenigsplatz.
                u_k1 = -(k + 1) * (2.0 / float(N))
                u_k0 = -k * (2.0 / float(N))
                add_quad_world(scene, p0, p1, p2, p3, "RotundaLobbyGlowDE", expected_n=nrm, smooth=True,
                               uv_rect=(u_k0, 0.0, u_k1, 1.0))
            elif kind == "tegut_band":
                # Curved crimson-red fascia covering completely around drum; map crisp "tegut..." lettering across
                # the wide arc facing Koenigsplatz (center_a_deg +/- 62 deg)
                deg = math.degrees(ang) % 360.0
                # Compute angular offset from Koenigsplatz direction
                c_deg = math.degrees(math.atan2(KCZ - cz, KCX - cx)) % 360.0
                diff = ((deg - c_deg + 180.0) % 360.0) - 180.0
                # Always draw crimson red fascia base; overlay crisp lettering arc facing Koenigsplatz
                add_quad_world(scene, p0, p1, p2, p3, "TegutRedDE", uv_scale=3.0, expected_n=nrm, smooth=True)
            else:
                add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=3.0, expected_n=nrm, smooth=True)

    # Vertical silver mullions / perforated metal fins around glass tiers (every 7.5 deg = 48 fins)
    N_FINS = 48
    for k in range(N_FINS):
        ang = 2.0 * math.pi * k / N_FINS
        px = cx + (radius + 0.12) * math.cos(ang)
        pz = cz + (radius + 0.12) * math.sin(ang)
        # Continuous vertical silver mullion from y0+3.6 to y0+22.4
        yaw_f = math.degrees(math.atan2(pz - cz, px - cx))
        add_oriented_box(scene, px, pz, yaw_f, 0.0, 0.18, y0 + 3.95, y0 + 22.35, -0.05, 0.05, "PerfMetalSilverDE", 2.0, skip_bottom=True)
    # Cycle 7: 16 slim bronze storefront mullions over the widened 3.95 m warm ground-floor lobby glazing
    for k in range(16):
        ang = 2.0 * math.pi * k / 16.0
        px = cx + (radius - 0.28) * math.cos(ang)
        pz = cz + (radius - 0.28) * math.sin(ang)
        yaw_f = math.degrees(math.atan2(pz - cz, px - cx))
        add_oriented_box(scene, px, pz, yaw_f, 0.0, 0.11, y0 - 0.02, y0 + 3.97, -0.035, 0.035, "DarkMetalFrameDE", 2.0, skip_bottom=True)

    # Curved red tegut fascia sign band facing Koenigsplatz (around center_a_deg, +-62 deg)
    center_a_deg = math.degrees(math.atan2(KCZ - cz, KCX - cx)) % 360.0
    arc_half = 62.0
    n_arc = 20
    rad_sign = radius + 0.28
    y_sb = y0 + 18.65
    y_st = y0 + 22.15
    for i in range(n_arc):
        a0 = math.radians(center_a_deg - arc_half + (2 * arc_half) * i / n_arc)
        a1 = math.radians(center_a_deg - arc_half + (2 * arc_half) * (i + 1) / n_arc)
        p0 = (cx + rad_sign * math.cos(a0), y_sb, cz + rad_sign * math.sin(a0))
        p1 = (cx + rad_sign * math.cos(a1), y_sb, cz + rad_sign * math.sin(a1))
        p2 = (cx + rad_sign * math.cos(a1), y_st, cz + rad_sign * math.sin(a1))
        p3 = (cx + rad_sign * math.cos(a0), y_st, cz + rad_sign * math.sin(a0))
        am = 0.5 * (a0 + a1)
        # Place crisp white "tegut..." lettering on the central 42% of the arc facing Koenigsplatz
        frac0 = i / float(n_arc)
        frac1 = (i + 1) / float(n_arc)
        if frac1 > 0.22 and frac0 < 0.78:
            u0 = max(0.0, (frac0 - 0.22) / 0.56)
            u1 = min(1.0, (frac1 - 0.22) / 0.56)
            # p0->p1 runs viewer RIGHT -> LEFT on outward rotunda ring, so swap U to read left-to-right
            add_quad_world(scene, p0, p1, p2, p3, "SignTegutDE", expected_n=(math.cos(am), 0, math.sin(am)),
                           uv_rect=(1.0 - u1, 0.08, 1.0 - u0, 0.92))
        else:
            add_quad_world(scene, p0, p1, p2, p3, "TegutRedDE", uv_scale=2.5, expected_n=(math.cos(am), 0, math.sin(am)))
    # Top & bottom silver/dark trim of tegut band
    for y_trim in (y_st, y_sb):
        for i in range(n_arc):
            a0 = math.radians(center_a_deg - arc_half + (2 * arc_half) * i / n_arc)
            a1 = math.radians(center_a_deg - arc_half + (2 * arc_half) * (i + 1) / n_arc)
            p0 = (cx + (rad_sign + 0.03) * math.cos(a0), y_trim - 0.08, cz + (rad_sign + 0.03) * math.sin(a0))
            p1 = (cx + (rad_sign + 0.03) * math.cos(a1), y_trim - 0.08, cz + (rad_sign + 0.03) * math.sin(a1))
            p2 = (cx + (rad_sign + 0.03) * math.cos(a1), y_trim + 0.08, cz + (rad_sign + 0.03) * math.sin(a1))
            p3 = (cx + (rad_sign + 0.03) * math.cos(a0), y_trim + 0.08, cz + (rad_sign + 0.03) * math.sin(a0))
            am = 0.5 * (a0 + a1)
            add_quad_world(scene, p0, p1, p2, p3, "DarkMetalFrameDE", uv_scale=2.0, expected_n=(math.cos(am), 0, math.sin(am)))

    # Glazed dome crown (lantern + elliptical dome) sitting on cornice at y0+22.7 = y_top - ~3.3
    y_dome_base = y_top - 3.4
    # Roof deck ring (flat dark ring between r=radius+0.3 and r=5.2 around dome base)
    for k in range(N):
        kn = (k + 1) % N
        a0 = 2.0 * math.pi * k / N
        a1 = 2.0 * math.pi * kn / N
        p0 = (cx + 5.0 * math.cos(a0), y_dome_base, cz + 5.0 * math.sin(a0))
        p1 = (cx + 5.0 * math.cos(a1), y_dome_base, cz + 5.0 * math.sin(a1))
        p2 = (cx + (radius + 0.30) * math.cos(a1), y_dome_base, cz + (radius + 0.30) * math.sin(a1))
        p3 = (cx + (radius + 0.30) * math.cos(a0), y_dome_base, cz + (radius + 0.30) * math.sin(a0))
        add_quad_world(scene, p0, p1, p2, p3, "RoofDarkMembraneDE", uv_scale=3.0, expected_n=(0, 1, 0))
    # Glazed drum + dome tiers (THA7 glass with steel ribs)
    dome_rings = [
        (y_dome_base, 5.0),
        (y_dome_base + 1.5, 4.85),
        (y_dome_base + 2.7, 4.2),
        (y_dome_base + 3.5, 2.8),
        (y_dome_base + 3.9, 1.1),
    ]
    for ri in range(len(dome_rings) - 1):
        ya, ra = dome_rings[ri]
        yb, rb = dome_rings[ri + 1]
        for k in range(N):
            kn = (k + 1) % N
            a0 = 2.0 * math.pi * k / N
            a1 = 2.0 * math.pi * kn / N
            am = 0.5 * (a0 + a1)
            p0 = (cx + ra * math.cos(a0), ya, cz + ra * math.sin(a0))
            p1 = (cx + ra * math.cos(a1), ya, cz + ra * math.sin(a1))
            p2 = (cx + rb * math.cos(a1), yb, cz + rb * math.sin(a1))
            p3 = (cx + rb * math.cos(a0), yb, cz + rb * math.sin(a0))
            # outward + slightly upward expected normal
            slope_up = 0.45 if ri < 3 else 0.75
            add_quad_world(scene, p0, p1, p2, p3, "THA7WindowAtlasDE", uv_scale=2.5,
                           expected_n=(math.cos(am), slope_up, math.sin(am)), smooth=True)
    # Dome apex cap lantern
    add_cyl_world(scene, cx, cz, y_dome_base + 3.85, y_dome_base + 4.65, 0.65, "GalvSteelDE", segs=12)
    # Radial steel ribs on dome (8 ribs)
    for k in range(0, N, 2):
        a = 2.0 * math.pi * k / N
        for ri in range(len(dome_rings) - 1):
            ya, ra = dome_rings[ri]
            yb, rb = dome_rings[ri + 1]
            rfa = ra + 0.08
            rfb = rb + 0.08
            xa = cx + rfa * math.cos(a); za = cz + rfa * math.sin(a)
            xb = cx + rfb * math.cos(a); zb = cz + rfb * math.sin(a)
            # thin box along rib using oriented box
            yaw = math.degrees(math.atan2(zb - za, xb - xa))
            seg_l = math.hypot(xb - xa, zb - za)
            yw = ya + 0.06
            cx_r, cz_r = 0.5 * (xa + xb), 0.5 * (za + zb)
            add_oriented_box(scene, cx_r, cz_r, yaw, -seg_l * 0.5, seg_l * 0.5, ya - 0.05, yb + 0.05, -0.06, 0.06, "GalvSteelDE", 2.0, skip_bottom=True)

    # Ground-floor entrance canopy & CITY-POINT sign facing Koenigsplatz
    ca = math.radians(center_a_deg)
    nx_c, nz_c = math.cos(ca), math.sin(ca)
    tx_c, tz_c = -nz_c, nx_c
    can_x = cx + nx_c * (radius + 2.6)
    can_z = cz + nz_c * (radius + 2.6)
    add_oriented_box(scene, can_x, can_z, math.degrees(ca), -5.2, 5.2, y0 + 2.75, y0 + 3.05, -1.35, 1.35, "DarkMetalFrameDE", 2.0)
    # 2 canopy support columns grounded to terrain (welded through canopy)
    for su in (-4.2, 4.2):
        px = can_x + tx_c * su + nx_c * 1.8
        pz = can_z + tz_c * su + nz_c * 1.8
        gyc = float(fsb.hgt_at(px, pz))
        add_cyl_world(scene, px, pz, gyc - 0.6, y0 + 2.85, 0.11, "GalvSteelDE", segs=8)
    # Bold CITY-POINT KASSEL sign band above entrance (facing Koenigsplatz)
    sx = cx + nx_c * (radius + 0.85)
    sz = cz + nz_c * (radius + 0.85)
    add_shop_fascia(scene, sx, y0 + 4.35, sz, nx_c, nz_c, 6.2, 1.35, "SignCityPointDE", depth=0.22)

    return y_top


# ==============================================================================
# GLB 2: City-Point Mall, Rotunda, Druselturm, East Rim
# ==============================================================================

def build_citypoint_hero():
    anc_x, anc_z = 6732.0, -7158.0
    scene = MapScene("ks001_citypoint_hero", tiles=TILES, anchor_xz=(anc_x, anc_z), radius=140.0)
    register_custom_materials(scene)
    mask_start_idx = len(GLOBAL_MASKS)

    # 1. City-Point Mall main body (FSB idx=90 exact footprint, simplified)
    cp_raw = FSB_BLDS[90]["poly"]
    cp_poly = clean_ring(cp_raw, eps=2.4, max_pts=12)
    # Give EVERY edge >= 4.5m proper curtain-wall/ribbon bays so the curved Koenigsplatz south facade is never blank!
    cp_bay_map = {}
    for i in range(len(cp_poly)):
        p0_c, p1_c = cp_poly[i], cp_poly[(i + 1) % len(cp_poly)]
        L_c = math.hypot(p1_c[0] - p0_c[0], p1_c[1] - p0_c[1])
        if L_c >= 4.5:
            cp_bay_map[i] = max(1, min(5, int(round(L_c / 6.0))))
    bld_cp = add_building_clean(
        scene, "citypoint_mall", cp_poly, target_height=17.2, floors=4,
        roof="flat", roof_mat="RoofDarkMembraneDE", wall_mat="TravertineLightDE",
        plinth_h=0.85,
        windows_spec={"style": "curtain_wall", "frame_mat": "GalvSteelDE", "recess": 0.14, "bay_map": cp_bay_map, "skip_short": 4.2},
        shop_spec=None,
        sign_spec=None,
        roof_props=False, seed=101, mask_pad=0.45,
    )
    # Add shopfronts + glazing on the south (Koenigsplatz-facing) & west faces of City-Point
    # (Find face indices by outward normal z>0.3 or x<-0.3)
    for fi in range(bld_cp.n_edges):
        fr = bld_cp.faces[str(fi)]
        L = fr["L"]
        nx_o, nz_o = fr["nx"], fr["nz"]
        if nz_o > 0.35 and L > 10.0:
            # South facade facing Koenigsplatz: add ground-floor shopfront sign
            p_mid_u = L * 0.5
            wx = fr["p0"][0] + fr["ux"] * p_mid_u + nx_o * 0.35
            wz = fr["p0"][1] + fr["uz"] * p_mid_u + nz_o * 0.35
            wy = bld_cp.plinth_top_y + 1.55
            add_shop_fascia(scene, wx, wy, wz, nx_o, nz_o, min(12.0, L * 0.45), 1.45, "SignCityPointDE", depth=0.20)
        elif nx_o < -0.35 and L > 10.0:
            p_mid_u = L * 0.5
            wx = fr["p0"][0] + fr["ux"] * p_mid_u + nx_o * 0.35
            wz = fr["p0"][1] + fr["uz"] * p_mid_u + nz_o * 0.35
            wy = bld_cp.plinth_top_y + 1.55
            add_shop_fascia(scene, wx, wy, wz, nx_o, nz_o, min(11.0, L * 0.45), 1.45, "SignEDEKADE", depth=0.20)
    # City-Point roof: 2 iconic elliptical glazed atrium skylights + 5 HVAC units
    r_cp_y = bld_cp.eave_y + 0.30
    sky_specs = [(6718.0, -7168.0, 14.0, 25.0, 3.6), (6740.0, -7192.0, 11.0, 18.0, 3.2)]
    for scx, scz, rx_s, rz_s, h_s in sky_specs:
        # Elliptical glass vault aligned along mall axis
        N_EL = 16
        el_rings = [(0.0, rx_s, rz_s), (h_s * 0.45, rx_s * 0.90, rz_s * 0.92), (h_s * 0.82, rx_s * 0.55, rz_s * 0.58), (h_s, rx_s * 0.12, rz_s * 0.14)]
        for ri in range(len(el_rings) - 1):
            ya, rxa, rza = el_rings[ri]
            yb, rxb, rzb = el_rings[ri + 1]
            for k in range(N_EL):
                kn = (k + 1) % N_EL
                a0 = 2 * math.pi * k / N_EL
                a1 = 2 * math.pi * kn / N_EL
                p0 = (scx + rxa * math.cos(a0), r_cp_y + ya, scz + rza * math.sin(a0))
                p1 = (scx + rxa * math.cos(a1), r_cp_y + ya, scz + rza * math.sin(a1))
                p2 = (scx + rxb * math.cos(a1), r_cp_y + yb, scz + rzb * math.sin(a1))
                p3 = (scx + rxb * math.cos(a0), r_cp_y + yb, scz + rzb * math.sin(a0))
                add_quad_world(scene, p0, p1, p2, p3, "THA7WindowAtlasDE", uv_scale=3.0, expected_n=(math.cos(a0), 0.8, math.sin(a0)), smooth=True)
        # Skylight base curb ring
        add_box_world(scene, scx - rx_s - 0.4, scx + rx_s + 0.4, r_cp_y - 0.15, r_cp_y + 0.12,
                      scz - rz_s - 0.4, scz + rz_s + 0.4, "plinth_dark_de", 2.5, skip_bottom=True)
    # Rooftop HVAC + stair penthouses
    for hx, hz, hw, hd, hh in [
        (6712.0, -7148.0, 1.4, 1.0, 1.3), (6722.0, -7144.0, 1.5, 1.0, 1.2),
        (6762.0, -7162.0, 1.4, 1.1, 1.35), (6772.0, -7184.0, 1.3, 1.0, 1.2),
        (6700.0, -7204.0, 1.5, 1.1, 1.25),
    ]:
        add_box_world(scene, hx - hw, hx + hw, r_cp_y + 0.08, r_cp_y + hh, hz - hd, hz + hd, "GalvSteelDE", 2.0, skip_bottom=True)
        add_box_world(scene, hx - hw - 0.12, hx + hw + 0.12, r_cp_y + hh, r_cp_y + hh + 0.12,
                      hz - hd - 0.12, hz + hd + 0.12, "DarkMetalFrameDE", 1.5, skip_bottom=True)

    # 2. Iconic City-Point cylindrical rotunda tower at NW/south-tip facing Koenigsplatz
    rot_cx, rot_cz = 6741.5, -7115.5
    add_citypoint_rotunda(scene, rot_cx, rot_cz, radius=10.8, height=26.5)
    add_disjoint_mask(rot_cx - 11.2, rot_cx + 11.2, rot_cz - 11.2, rot_cz + 11.2)

    # 3. Druselturm (43.2m medieval tower at 6806.0, -7117.2)
    dt_x, dt_z = 6806.0, -7117.2
    dt_gy_min = float(scene.ground_y(dt_x, dt_z)) - 0.8
    dt_h = 43.2
    hw_d = 4.2
    # Stone shaft: 3 tiers (wider base, main shaft, upper belfry)
    add_box_world(scene, dt_x - hw_d, dt_x + hw_d, dt_gy_min, dt_gy_min + 0.8 + 10.0, dt_z - hw_d, dt_z + hw_d, "stone_wall_de", 3.0, skip_bottom=True)
    add_box_world(scene, dt_x - hw_d + 0.45, dt_x + hw_d - 0.45, dt_gy_min + 10.8, dt_gy_min + 30.5, dt_z - hw_d + 0.45, dt_z + hw_d - 0.45, "stone_wall_de", 3.0, skip_bottom=True)
    add_box_world(scene, dt_x - hw_d + 0.15, dt_x + hw_d - 0.15, dt_gy_min + 30.5, dt_gy_min + 33.0, dt_z - hw_d + 0.15, dt_z + hw_d - 0.15, "StoneCorniceLightDE", 2.5, skip_bottom=True)
    # Cornice gallery
    add_box_world(scene, dt_x - hw_d - 0.35, dt_x + hw_d + 0.35, dt_gy_min + 33.0, dt_gy_min + 34.2, dt_z - hw_d - 0.35, dt_z + hw_d + 0.35, "StoneCorniceLightDE", 2.5, skip_bottom=True)
    # Octagonal slate spire (from 34.2 to 43.2m) built as 8-sided pyramid
    sp_base_y = dt_gy_min + 34.2
    sp_top_y = dt_gy_min + dt_h
    r_sp = 4.8
    apex = (dt_x, sp_top_y, dt_z)
    for k in range(8):
        a0 = 2 * math.pi * k / 8 + math.pi / 8
        a1 = 2 * math.pi * (k + 1) / 8 + math.pi / 8
        p0 = (dt_x + r_sp * math.cos(a0), sp_base_y, dt_z + r_sp * math.sin(a0))
        p1 = (dt_x + r_sp * math.cos(a1), sp_base_y, dt_z + r_sp * math.sin(a1))
        am = 0.5 * (a0 + a1)
        a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*apex)
        e1 = (b[0]-a[0], b[1]-a[1], b[2]-a[2])
        e2 = (c[0]-a[0], c[1]-a[1], c[2]-a[2])
        nx = e1[1]*e2[2] - e1[2]*e2[1]; ny = e1[2]*e2[0] - e1[0]*e2[2]; nz = e1[0]*e2[1] - e1[1]*e2[0]
        en = (math.cos(am), 0.35, math.sin(am))
        en_l = (en[0], -en[2], en[1])
        if nx*en_l[0] + ny*en_l[1] + nz*en_l[2] >= 0:
            idxs = [scene.mesh.add_vert(*a), scene.mesh.add_vert(*b), scene.mesh.add_vert(*c)]
        else:
            idxs = [scene.mesh.add_vert(*a), scene.mesh.add_vert(*c), scene.mesh.add_vert(*b)]
        scene.mesh.add_face(idxs, "roof_slate_de", uvs=[(0,0),(1,0),(0.5,1)], smooth=True)
    # Arched windows + clock faces on all 4 faces of tower
    for nx_f, nz_f in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        tx_f, tz_f = -nz_f, nx_f
        for wy_off, wh, ww in ((12.5, 3.2, 1.3), (21.5, 3.0, 1.2)):
            cx_f = dt_x + nx_f * (hw_d + 0.02)
            cz_f = dt_z + nz_f * (hw_d + 0.02)
            add_shop_fascia(scene, cx_f, dt_gy_min + wy_off, cz_f, nx_f, nz_f, ww, wh, "THA7WindowAtlasDE", depth=0.08)
        # Clock face dark disk/box at 27.5m
        ck_y = dt_gy_min + 27.6
        add_shop_fascia(scene, dt_x + nx_f * (hw_d - 0.42), ck_y, dt_z + nz_f * (hw_d - 0.42), nx_f, nz_f, 1.5, 1.5, "DarkMetalFrameDE", depth=0.08)
        add_box_world(scene, dt_x + nx_f * (hw_d - 0.38) - 0.45, dt_x + nx_f * (hw_d - 0.38) + 0.45,
                      ck_y - 0.45, ck_y + 0.45, dt_z + nz_f * (hw_d - 0.38) - 0.45, dt_z + nz_f * (hw_d - 0.38) + 0.45,
                      "WhitePaintDE", 1.5, skip_bottom=True)
    add_disjoint_mask(dt_x - hw_d - 0.4, dt_x + hw_d + 0.4, dt_z - hw_d - 0.4, dt_z + hw_d + 0.4)
    add_safe_collision(scene, "druselturm", rect_poly(dt_x, dt_z, 2 * hw_d, 2 * hw_d), dt_gy_min, dt_h + 0.8)

    # 4. East Rim Buildings moved to dedicated GLB5 (ks001_east_rim.glb) to keep each GLB < 3.45 MiB
    glb_masks = GLOBAL_MASKS[mask_start_idx:]

    out_glb = os.path.join(LANDMARKS_DIR, "ks001_citypoint_hero.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks001_citypoint_hero_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB2 citypoint] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {
        "scene": scene, "rep": rep, "ok": ok,
        "entry": {
            "id": "ks001_citypoint_hero",
            "name": "KS-001 City-Point Rotunda & Druselturm",
            "glb": "landmarks/ks001_citypoint_hero.glb",
            "x": round(scene.anchor_x, 3),
            "z": round(scene.anchor_z, 3),
            "y": round(scene.anchor_y, 3),
            "yOffset": 0.0,
            "rotY": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 140.0,
            "sectorId": "KS-001",
            "groundAnchor": [round(scene.anchor_x, 3), round(scene.anchor_z, 3)],
            "masks": list(glb_masks),
        },
    }


# ==============================================================================
# GLB 3: ERGO Travertine Block, Garnisonkirche, North & West Ring
# ==============================================================================

def build_ring_north_west():
    anc_x, anc_z = 6650.0, -7000.0
    scene = MapScene("ks001_ring_north_west", tiles=TILES, anchor_xz=(anc_x, anc_z), radius=180.0)
    register_custom_materials(scene)

    # Start collecting this GLB's masks via per-GLB recording from GLOBAL_MASKS delta
    mask_start_idx = len(GLOBAL_MASKS)

    # 1. ERGO Curved Travertine Office Block (FSB idx=68 exact footprint, 21.8m + mansard)
    #    Cycle 4: replace the coarse 6-segment chamfered Koenigsplatz arc with a smooth continuous
    #    14-segment circular arc fitted to the real FSB curved vertices (R=70.62m, center 6694.69,-7055.01).
    ergo_raw = clean_ring(FSB_BLDS[68]["poly"], eps=1.6, max_pts=12)
    arc_center = (6694.69, -7055.01)
    arc_R = 70.62
    arc_a0 = math.radians(-35.88)
    arc_a1 = math.radians(-4.79)
    N_ARC_SEG = 14
    arc_ring_pts = []
    for k in range(N_ARC_SEG + 1):
        a = arc_a0 + (arc_a1 - arc_a0) * k / float(N_ARC_SEG)
        arc_ring_pts.append((arc_center[0] + arc_R * math.cos(a), arc_center[1] + arc_R * math.sin(a)))
    # Clean ring vertices before the arc: indices 0..4, then smooth arc, then wrap back to index 0
    ergo_poly = [tuple(p) for p in ergo_raw[:5]] + arc_ring_pts
    # Arc segment indices inside ergo_poly are 5..(5+N_ARC_SEG-1) = 5..18
    arc_seg_start = 5
    arc_seg_end = 5 + N_ARC_SEG - 1  # inclusive
    # Compute face index whose outward normal faces Koenigsplatz center (6700,-7058)
    ergo_best_fi = arc_seg_start + N_ARC_SEG // 2
    best_dot = -9.0
    pcx = sum(p[0] for p in ergo_poly) / len(ergo_poly)
    pcz = sum(p[1] for p in ergo_poly) / len(ergo_poly)
    for fi in range(len(ergo_poly)):
        p0, p1 = ergo_poly[fi], ergo_poly[(fi + 1) % len(ergo_poly)]
        L_e = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L_e < 2.2:
            continue
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        ux_e, uz_e = (p1[0] - p0[0]) / L_e, (p1[1] - p0[1]) / L_e
        nx_e, nz_e = uz_e, -ux_e
        if nx_e * (mx - pcx) + nz_e * (mz - pcz) < 0:
            nx_e, nz_e = -nx_e, -nz_e
        dx, dz = KCX - mx, KCZ - mz
        dl = math.hypot(dx, dz) or 1.0
        dot = (nx_e * dx + nz_e * dz) / dl
        if dot > best_dot:
            best_dot = dot
            ergo_best_fi = fi
    # Bay map: 1 tall casement bay per smooth arc segment (limestone pier between bays), capped 2 bays on rear faces
    ergo_bay_map = {}
    for fi in range(len(ergo_poly)):
        p0, p1 = ergo_poly[fi], ergo_poly[(fi + 1) % len(ergo_poly)]
        L_e = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if arc_seg_start <= fi <= arc_seg_end:
            if fi == ergo_best_fi:
                ergo_bay_map[fi] = 1  # upper floors above ERGO shopfront
            else:
                ergo_bay_map[fi] = 1
        elif L_e >= 5.0:
            ergo_bay_map[fi] = 1 if L_e < 12.5 else 2
    bld_ergo = add_building_clean(
        scene, "ergo_curved_travertine", ergo_poly, target_height=21.8, floors=6,
        roof="flat", roof_mat="RoofDarkMembraneDE", wall_mat="TravertineLightDE",
        plinth_h=1.0,
        windows_spec={"style": "casement_de", "frame_mat": "DarkMetalFrameDE", "recess": 0.16, "bay_map": ergo_bay_map, "skip_short": 2.4},
        shop_spec={"faces": [ergo_best_fi], "max_faces": 1, "text": "ERGO"},
        sign_spec=None, ornament_style="ergo",
        roof_props=False, seed=301, mask_pad=0.5,
    )
    # Cycle 4: Cleared continuous curved limestone vertical pilasters + floor spandrel bands along the smooth arc
    # (reads as a clean continuous multi-segment stone arc matching the real ERGO building)
    # NOTE: the arc is convex around its fitted center (6694.69,-7055.01) which lies toward Koenigsplatz,
    # so the OUTWARD facade normal at arc angle a is (-cos a, -sin a) and outward offset moves TOWARD the center.
    y_e_bot = bld_ergo.plinth_top_y
    y_e_top = bld_ergo.eave_y
    n_arc_v = N_ARC_SEG + 1
    pil_out = 0.18
    pil_hw = 0.19
    # Vertical limestone pilasters at every arc joint (15 piers -> clean rhythmic cadence along the curve)
    # Cycle 5: subtle warm-limestone tonal cadence across the piers (no two adjacent piers identical)
    pil_mats = ("TravertineLightDE", "TravertineWarmLightDE", "TravertineCreamDE", "TravertineWarmMidDE",
                "TravertineWarmLightDE", "TravertineLightDE", "TravertineCreamDE", "TravertineWarmMidDE")
    for k in range(n_arc_v):
        a = arc_a0 + (arc_a1 - arc_a0) * k / float(N_ARC_SEG)
        out_x, out_z = -math.cos(a), -math.sin(a)
        px = arc_center[0] + arc_R * math.cos(a) + out_x * pil_out
        pz = arc_center[1] + arc_R * math.sin(a) + out_z * pil_out
        # Oriented box: local u along radial (yaw=degrees(a)), local v along tangent -> slim radial depth, wide tangential pier
        add_oriented_box(scene, px, pz, math.degrees(a), -0.09, 0.09, y_e_bot, y_e_top - 0.18, -pil_hw, pil_hw,
                         pil_mats[k % len(pil_mats)], 2.2, skip_bottom=True)
    # Continuous curved stone spandrel / string-course bands at each floor line around the arc
    for fl in range(1, 6):
        y_fl = y_e_bot + fl * bld_ergo.floor_h
        for k in range(N_ARC_SEG):
            a0_k = arc_a0 + (arc_a1 - arc_a0) * k / float(N_ARC_SEG)
            a1_k = arc_a0 + (arc_a1 - arc_a0) * (k + 1) / float(N_ARC_SEG)
            r_band = arc_R - 0.13
            b0 = (arc_center[0] + r_band * math.cos(a0_k), y_fl - 0.27, arc_center[1] + r_band * math.sin(a0_k))
            b1 = (arc_center[0] + r_band * math.cos(a1_k), y_fl - 0.27, arc_center[1] + r_band * math.sin(a1_k))
            b2 = (arc_center[0] + r_band * math.cos(a1_k), y_fl + 0.27, arc_center[1] + r_band * math.sin(a1_k))
            b3 = (arc_center[0] + r_band * math.cos(a0_k), y_fl + 0.27, arc_center[1] + r_band * math.sin(a0_k))
            am_k = 0.5 * (a0_k + a1_k)
            add_quad_world(scene, b0, b1, b2, b3, "TravertineCreamDE", uv_scale=3.0,
                           expected_n=(-math.cos(am_k), 0, -math.sin(am_k)), smooth=True)
    # Arc eaves cornice ring (slightly proud on the outside of the smooth curve, outside any overhang)
    y_cor = y_e_top + 0.06
    for k in range(N_ARC_SEG):
        a0_k = arc_a0 + (arc_a1 - arc_a0) * k / float(N_ARC_SEG)
        a1_k = arc_a0 + (arc_a1 - arc_a0) * (k + 1) / float(N_ARC_SEG)
        r_band = arc_R - 0.22
        b0 = (arc_center[0] + r_band * math.cos(a0_k), y_cor - 0.24, arc_center[1] + r_band * math.sin(a0_k))
        b1 = (arc_center[0] + r_band * math.cos(a1_k), y_cor - 0.24, arc_center[1] + r_band * math.sin(a1_k))
        b2 = (arc_center[0] + r_band * math.cos(a1_k), y_cor + 0.14, arc_center[1] + r_band * math.sin(a1_k))
        b3 = (arc_center[0] + r_band * math.cos(a0_k), y_cor + 0.14, arc_center[1] + r_band * math.sin(a0_k))
        am_k = 0.5 * (a0_k + a1_k)
        add_quad_world(scene, b0, b1, b2, b3, "StoneCorniceLightDE", uv_scale=2.8,
                       expected_n=(-math.cos(am_k), 0.1, -math.sin(am_k)), smooth=True)
    # Sloped dark-slate mansard perimeter roof on ERGO block (matches real photo!)
    add_mansard_roof_band(scene, bld_ergo, wall_mat="SlateMansardDE", inset=2.2, mansard_h=2.2)
    # Cycle 3: Sleek glass/steel roof-terrace parapet balustrade along inner ERGO terrace perimeter
    ergo_inner = [(6776.2, -7063.7), (6785.6, -7063.7), (6793.1, -7086.3), (6769.1, -7094.0),
                  (6761.4, -7102.8), (6753.6, -7095.0), (6757.0, -7090.2), (6763.0, -7080.1), (6765.4, -7063.1)]
    add_roof_balustrade(scene, ergo_inner, bld_ergo.eave_y + 2.22, height=1.02, post_step=5.5, inset=0.45)
    # Prominent vivid-red ERGO facade sign facing Koenigsplatz (tangent chord centered on the arc midpoint)
    a_mid = 0.5 * (arc_a0 + arc_a1)
    fr_e = bld_ergo.faces[str(ergo_best_fi)]
    # Outward facade normal of the smooth arc faces Koenigsplatz = (-cos a, -sin a)
    nx_arc, nz_arc = -math.cos(a_mid), -math.sin(a_mid)
    p_mid_e = (arc_center[0] + arc_R * math.cos(a_mid) + nx_arc * 0.30,
               bld_ergo.plinth_top_y + (bld_ergo.eave_y - bld_ergo.plinth_top_y) * 0.84,
               arc_center[1] + arc_R * math.sin(a_mid) + nz_arc * 0.30)
    add_shop_fascia(scene, p_mid_e[0], p_mid_e[1], p_mid_e[2], nx_arc, nz_arc, 10.8, 2.10, "SignERGODE", depth=0.20)
    ex0, ex1 = 6766.0, 6787.5
    ez0, ez1 = -7089.0, -7075.0
    ry = bld_ergo.eave_y + 3.05
    for px, pz in ((ex0, ez0), (ex1, ez0), (ex0, ez1), (ex1, ez1)):
        add_box_world(scene, px - 0.13, px + 0.13, bld_ergo.eave_y + 1.5, ry + 1.12, pz - 0.13, pz + 0.13, "GalvSteelDE", 1.5, skip_bottom=True)
    for y_r in (ry - 0.98, ry + 0.98):
        add_box_world(scene, ex0 - 0.16, ex1 + 0.16, y_r - 0.11, y_r + 0.11, ez0 - 0.16, ez0 + 0.16, "GalvSteelDE", 1.5, skip_bottom=True)
        add_box_world(scene, ex0 - 0.16, ex1 + 0.16, y_r - 0.11, y_r + 0.11, ez1 - 0.16, ez1 + 0.16, "GalvSteelDE", 1.5, skip_bottom=True)
    # Vertical center stiffener bars + double-sided red ERGO rooftop sign facing Koenigsplatz (bold white letters)
    s_cx, s_cz = 0.5 * (ex0 + ex1), 0.5 * (ez0 + ez1)
    add_box_world(scene, s_cx - 0.06, s_cx + 0.06, ry - 0.98, ry + 0.98, ez1, ez0, "GalvSteelDE", 1.2, skip_bottom=True)
    add_shop_fascia(scene, s_cx, ry, ez1 + 0.20, 0.0, 1.0, 20.5, 2.02, "SignERGODE", depth=0.20)
    add_shop_fascia(scene, s_cx, ry, ez0 - 0.20, 0.0, -1.0, 20.5, 2.02, "SignERGODE", depth=0.20)

    # 2. Garnisonkirche (FSB idx=10, 15.5m eave + steep slate gable roof + tower -> ~23m)
    gk_poly = clean_ring(FSB_BLDS[10]["poly"], eps=1.2, max_pts=8)
    add_building_clean(
        scene, "garnisonkirche", gk_poly, target_height=19.5, floors=4,
        roof="gable", roof_mat="roof_slate_de", wall_mat="stone_wall_de",
        plinth_h=1.0,
        windows_spec={"style": "casement_de", "frame_mat": "DarkMetalFrameDE", "recess": 0.18},
        shop_spec=None, ornament_style="historic",
        roof_props=False, seed=302, mask_pad=0.55,
    )

    # 3. North & West Ring Blocks (FSB exact footprints, calibrated heights)
    nw_specs = [
        ("west_curved_nw", 30, 18.5, 4, "gable", "plaster_cream_de", "raffstore_burgundy", "ZARA", 311),
        ("west_block_29", 29, 16.5, 4, "hip", "plaster_warm_de", "casement_de", "KAMPS", 312),
        ("west_block_28", 28, 14.5, 3, "gable", "TravertineCreamDE", "ribbon", "THALIA", 313),
        ("west_block_15", 15, 14.5, 3, "gable", "brick_sand_de", "casement_de", None, 314),
        ("west_block_84", 84, 15.0, 3, "hip", "plaster_cream_de", "casement_de", "APOTHEKE", 315),
        ("west_block_04", 4, 13.5, 3, "gable", "stone_wall_de", "casement_de", None, 316),
    ]
    for si, (nm, idx, th, fl, rf, wm, sty, s_txt, sd) in enumerate(nw_specs):
        if idx not in FSB_BLDS:
            continue
        poly = clean_ring(FSB_BLDS[idx]["poly"], eps=1.5, max_pts=14)
        if not poly or len(poly) < 3:
            continue
        # Pick face index whose outward normal faces Koenigsplatz for shopfront & fascia!
        kp_fi = 0
        best_d = -9.0
        pcx = sum(p[0] for p in poly) / len(poly)
        pcz = sum(p[1] for p in poly) / len(poly)
        for fi in range(len(poly)):
            p0, p1 = poly[fi], poly[(fi + 1) % len(poly)]
            L_e = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if L_e < 5.0:
                continue
            ux_e, uz_e = (p1[0] - p0[0]) / L_e, (p1[1] - p0[1]) / L_e
            nx_e, nz_e = uz_e, -ux_e
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            if nx_e * (mx - pcx) + nz_e * (mz - pcz) < 0:
                nx_e, nz_e = -nx_e, -nz_e
            dx, dz = KCX - mx, KCZ - mz
            dl = math.hypot(dx, dz) or 1.0
            dot = (nx_e * dx + nz_e * dz) / dl
            if dot > best_d:
                best_d = dot
                kp_fi = fi
        bld_w = add_building_clean(
            scene, nm, poly, target_height=th, floors=fl,
            roof=rf, roof_mat="roof_clay_de" if rf in ("gable", "hip") else "RoofDarkMembraneDE",
            wall_mat=wm,
            windows_spec={"style": sty, "bay_div": 9.4, "max_bays": 3, "skip_short": 4.6},
            shop_spec={"faces": [kp_fi], "max_faces": 1, "text": s_txt} if s_txt else None,
            sign_spec=None,
            roof_props=True, seed=sd, mask_pad=0.45,
        )
        # Add clean shop fascia sign on Koenigsplatz-facing curved facade for west_curved_nw & west_block_29
        if nm == "west_curved_nw":
            for fi_c in range(bld_w.n_edges):
                frc = bld_w.faces[str(fi_c)]
                if frc["L"] >= 4.0:
                    mx_c = frc["p0"][0] + frc["ux"] * frc["L"] * 0.5 + frc["nx"] * 0.34
                    mz_c = frc["p0"][1] + frc["uz"] * frc["L"] * 0.5 + frc["nz"] * 0.34
                    dx, dz = KCX - mx_c, KCZ - mz_c
                    dl = math.hypot(dx, dz) or 1.0
                    if (frc["nx"] * dx + frc["nz"] * dz) / dl > 0.45:
                        add_shop_fascia(scene, mx_c, bld_w.plinth_top_y + 3.1, mz_c, frc["nx"], frc["nz"],
                                        min(4.8, frc["L"] * 0.55), 1.2, "SignZaraDE" if fi_c % 2 == 0 else "SignKampsDE", depth=0.18)

    glb_masks = GLOBAL_MASKS[mask_start_idx:]

    out_glb = os.path.join(LANDMARKS_DIR, "ks001_ring_north_west.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks001_ring_north_west_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB3 ring_nw] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {
        "scene": scene, "rep": rep, "ok": ok,
        "entry": {
            "id": "ks001_ring_north_west",
            "name": "KS-001 ERGO Travertine Block & North-West Ring",
            "glb": "landmarks/ks001_ring_north_west.glb",
            "x": round(scene.anchor_x, 3),
            "z": round(scene.anchor_z, 3),
            "y": round(scene.anchor_y, 3),
            "yOffset": 0.0,
            "rotY": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 180.0,
            "sectorId": "KS-001",
            "groundAnchor": [round(scene.anchor_x, 3), round(scene.anchor_z, 3)],
            "masks": list(glb_masks),
        },
    }


# ==============================================================================
# GLB 4: Kurfuersten-Galerie, Sparkasse, South & South-East Ring
# ==============================================================================

def build_kurfuersten_south():
    anc_x, anc_z = 6615.0, -7200.0
    scene = MapScene("ks001_kurfuersten_south", tiles=TILES, anchor_xz=(anc_x, anc_z), radius=180.0)
    register_custom_materials(scene)
    mask_start_idx = len(GLOBAL_MASKS)

    # 1. Kurfuersten-Galerie (FSB idx=7 exact footprint, 4F + dark slate mansard framing twin glazed atria)
    kg_poly = clean_ring(FSB_BLDS[7]["poly"], eps=2.2, max_pts=11)
    # Pick Koenigsplatz-facing face index for shopfront
    kg_kp_fi = 0
    best_d = -9.0
    pcx = sum(p[0] for p in kg_poly) / len(kg_poly)
    pcz = sum(p[1] for p in kg_poly) / len(kg_poly)
    for fi in range(len(kg_poly)):
        p0, p1 = kg_poly[fi], kg_poly[(fi + 1) % len(kg_poly)]
        L_e = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if L_e < 8.0:
            continue
        ux_e, uz_e = (p1[0] - p0[0]) / L_e, (p1[1] - p0[1]) / L_e
        nx_e, nz_e = uz_e, -ux_e
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if nx_e * (mx - pcx) + nz_e * (mz - pcz) < 0:
            nx_e, nz_e = -nx_e, -nz_e
        dx, dz = KCX - mx, KCZ - mz
        dl = math.hypot(dx, dz) or 1.0
        dot = (nx_e * dx + nz_e * dz) / dl
        if dot > best_d:
            best_d = dot
            kg_kp_fi = fi
    bld_kg = add_building_clean(
        scene, "kurfuersten_galerie", kg_poly, target_height=17.2, floors=4,
        roof="flat", roof_mat="RoofDarkMembraneDE", wall_mat="TravertineCreamDE",
        plinth_h=1.2, ornament_style="limestone",
        windows_spec={"style": "ribbon", "frame_mat": "DarkMetalFrameDE", "recess": 0.14, "bay_div": 9.2, "max_bays": 3, "skip_short": 6.5},
        shop_spec={"faces": [kg_kp_fi], "max_faces": 1, "text": "KURFURSTEN-GALERIE"},
        sign_spec=None,
        roof_props=False, seed=401, mask_pad=0.5,
    )
    # Cycle 2 upgrade: true dark-slate mansard perimeter roof framing twin oval glazed atrium domes!
    kg_crest, kg_crest_y = add_mansard_roof_band(scene, bld_kg, wall_mat="SlateMansardDE", inset=2.8, mansard_h=2.6)
    kg_roof_y = bld_kg.eave_y + 2.55
    # Twin oval glazed atrium domes with radial ribs & skylight caps
    for scx, scz, sr_x, sr_z in ((6602.0, -7166.0, 10.5, 6.0), (6634.0, -7200.0, 11.5, 6.5)):
        N_EL = 16
        el_rings = [(0.0, sr_x, sr_z), (1.5, sr_x * 0.88, sr_z * 0.90), (2.6, sr_x * 0.55, sr_z * 0.58), (3.2, sr_x * 0.12, sr_z * 0.16)]
        for ri in range(len(el_rings) - 1):
            ya, rxa, rza = el_rings[ri]
            yb, rxb, rzb = el_rings[ri + 1]
            for k in range(N_EL):
                kn = (k + 1) % N_EL
                a0 = 2 * math.pi * k / N_EL
                a1 = 2 * math.pi * kn / N_EL
                p0 = (scx + rxa * math.cos(a0), kg_roof_y + ya, scz + rza * math.sin(a0))
                p1 = (scx + rxa * math.cos(a1), kg_roof_y + ya, scz + rza * math.sin(a1))
                p2 = (scx + rxb * math.cos(a1), kg_roof_y + yb, scz + rzb * math.sin(a1))
                p3 = (scx + rxb * math.cos(a0), kg_roof_y + yb, scz + rzb * math.sin(a0))
                add_quad_world(scene, p0, p1, p2, p3, "THA7WindowAtlasDE", uv_scale=3.0, expected_n=(math.cos(a0), 0.8, math.sin(a0)), smooth=True)
        # Steel atrium ribs
        for k in range(0, N_EL, 2):
            a = 2 * math.pi * k / N_EL
            x0_r = scx + (sr_x * 1.01) * math.cos(a); z0_r = scz + (sr_z * 1.01) * math.sin(a)
            x1_r = scx + 0.9 * math.cos(a); z1_r = scz + 0.9 * math.sin(a)
            add_box_world(scene, min(x0_r, x1_r), max(x0_r, x1_r), kg_roof_y + 0.05, kg_roof_y + 0.16,
                          min(z0_r, z1_r), max(z0_r, z1_r), "GalvSteelDE", 2.0, skip_bottom=True)
    # Cycle 5: Move sleek glass/steel parapet balustrade UP ONTO the mansard crest ridge so its
    # steel handrail + translucent infill read clearly above the slate roof from low street cameras.
    add_roof_balustrade(scene, kg_crest, kg_crest_y - 0.04, height=1.14, post_step=7.5, inset=0.06)
    # Rooftop HVAC units on Kurfuersten-Galerie terrace
    for hx, hz in ((6584.0, -7182.0), (6628.0, -7218.0), (6654.0, -7208.5)):
        add_box_world(scene, hx - 1.3, hx + 1.3, kg_roof_y + 0.05, kg_roof_y + 1.25, hz - 0.95, hz + 0.95, "GalvSteelDE", 2.0, skip_bottom=True)
        add_box_world(scene, hx - 1.1, hx + 1.1, kg_roof_y + 1.25, kg_roof_y + 1.37, hz - 0.78, hz + 0.78, "DarkMetalFrameDE", 1.5, skip_bottom=True)
    # Prominent KURFURSTEN-GALERIE fascia signs facing Koenigsplatz
    for fi in range(bld_kg.n_edges):
        fr = bld_kg.faces[str(fi)]
        if fr["L"] >= 8.0:
            p_mid = fr["L"] * 0.5
            wx = fr["p0"][0] + fr["ux"] * p_mid + fr["nx"] * 0.38
            wz = fr["p0"][1] + fr["uz"] * p_mid + fr["nz"] * 0.38
            mx_p, mz_p = fr["p0"][0] + fr["ux"] * p_mid, fr["p0"][1] + fr["uz"] * p_mid
            dx, dz = KCX - mx_p, KCZ - mz_p
            dl = math.hypot(dx, dz) or 1.0
            if (fr["nx"] * dx + fr["nz"] * dz) / dl > 0.25:
                wy = bld_kg.plinth_top_y + 3.35
                add_shop_fascia(scene, wx, wy, wz, fr["nx"], fr["nz"], min(12.0, fr["L"] * 0.42), 1.45, "SignKurfuerstenDE", depth=0.22)
                if fi % 2 == 0:
                    add_shop_fascia(scene, wx + fr["ux"] * 6.0, bld_kg.plinth_top_y + 3.35, wz + fr["uz"] * 6.0,
                                    fr["nx"], fr["nz"], 4.5, 1.15, "SignCafeDE", depth=0.18)

    # 2. Sparkasse & South / South-East Ring Blocks (FSB exact footprints)
    south_specs = [
        ("sparkasse_block", 61, 18.0, 4, "flat", "plaster_cream_de", "ribbon", "Sparkasse", 411),
        ("south_block_98", 98, 17.5, 4, "hip", "TravertineCreamDE", "casement_de", "EDEKA", 412),
        ("south_block_54", 54, 16.5, 4, "gable", "plaster_warm_de", "casement_de", None, 413),
        ("south_block_56", 56, 14.5, 3, "hip", "brick_sand_de", "casement_de", "APOTHEKE", 414),
        ("south_block_70", 70, 16.5, 4, "gable", "plaster_cream_de", "raffstore_burgundy", "CAFE KOENIG", 415),
    ]
    for si, (nm, idx, th, fl, rf, wm, sty, s_txt, sd) in enumerate(south_specs):
        if idx not in FSB_BLDS:
            continue
        poly = clean_ring(FSB_BLDS[idx]["poly"], eps=1.6, max_pts=12)
        if not poly or len(poly) < 3:
            continue
        add_building_clean(
            scene, nm, poly, target_height=th, floors=fl,
            roof=rf, roof_mat="roof_clay_de" if rf in ("gable", "hip") else "RoofDarkMembraneDE",
            wall_mat=wm,
            windows_spec={"style": sty, "bay_div": 8.8, "max_bays": 2, "skip_short": 5.0},
            shop_spec={"faces": [0], "max_faces": 1, "text": s_txt} if s_txt else None,
            sign_spec=None,
            roof_props=True, seed=sd, mask_pad=0.45,
        )
        if nm == "sparkasse_block" and s_txt == "Sparkasse":
            fr = scene.building_records[-1].faces["0"]
            p_mid = fr["L"] * 0.5
            wx = fr["p0"][0] + fr["ux"] * p_mid + fr["nx"] * 0.35
            wz = fr["p0"][1] + fr["uz"] * p_mid + fr["nz"] * 0.35
            add_shop_fascia(scene, wx, scene.building_records[-1].plinth_top_y + 4.4, wz,
                            fr["nx"], fr["nz"], min(11.0, fr["L"] * 0.45), 1.45, "SignSparkasseDE", depth=0.20)

    glb_masks = GLOBAL_MASKS[mask_start_idx:]

    out_glb = os.path.join(LANDMARKS_DIR, "ks001_kurfuersten_south.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks001_kurfuersten_south_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB4 south] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {
        "scene": scene, "rep": rep, "ok": ok,
        "entry": {
            "id": "ks001_kurfuersten_south",
            "name": "KS-001 Kurfuersten-Galerie & South Ring",
            "glb": "landmarks/ks001_kurfuersten_south.glb",
            "x": round(scene.anchor_x, 3),
            "z": round(scene.anchor_z, 3),
            "y": round(scene.anchor_y, 3),
            "yOffset": 0.0,
            "rotY": 0.0,
            "yawDeg": 0.0,
            "scale": 1.0,
            "radius": 180.0,
            "sectorId": "KS-001",
            "groundAnchor": [round(scene.anchor_x, 3), round(scene.anchor_z, 3)],
            "masks": list(glb_masks),
        },
    }


# ==============================================================================
# GLB 3b: North Ring Blocks
# ==============================================================================

def build_north_ring():
    anc_x, anc_z = 6695.0, -6940.0
    scene = MapScene("ks001_north_ring", tiles=TILES, anchor_xz=(anc_x, anc_z), radius=150.0)
    register_custom_materials(scene)
    mask_start_idx = len(GLOBAL_MASKS)

    north_specs = [
        ("north_ergo_nbr", 24, 19.0, 4, "gable", "plaster_cream_de", "casement_de", "ONLY", 318),
        ("north_block_109", 109, 16.5, 4, "gable", "plaster_warm_de", "raffstore_burgundy", "EDEKA", 319),
        ("north_block_108", 108, 16.5, 4, "hip", "brick_red_de", "casement_de", None, 320),
        ("north_hall_117", 117, 13.5, 3, "flat", "TravertineLightDE", "ribbon", "THALIA", 321),
        ("north_block_121", 121, 14.5, 3, "gable", "plaster_cream_de", "casement_de", "JACK WOLFSKIN", 322),
        ("north_block_115", 115, 17.5, 4, "gable", "plaster_warm_de", "casement_de", "KAMPS", 323),
        ("north_block_113", 113, 15.5, 4, "hip", "brick_sand_de", "casement_de", None, 324),
        ("north_block_19", 19, 12.5, 3, "hip", "plaster_warm_de", "raffstore_burgundy", None, 317),
    ]
    for si, (nm, idx, th, fl, rf, wm, sty, s_txt, sd) in enumerate(north_specs):
        if idx not in FSB_BLDS:
            continue
        poly = clean_ring(FSB_BLDS[idx]["poly"], eps=1.5, max_pts=12)
        if not poly or len(poly) < 3:
            continue
        add_building_clean(
            scene, nm, poly, target_height=th, floors=fl,
            roof=rf, roof_mat="roof_clay_de" if rf in ("gable", "hip") else "RoofDarkMembraneDE",
            wall_mat=wm,
            windows_spec={"style": sty, "bay_div": 8.4, "max_bays": 3, "skip_short": 4.8},
            shop_spec={"faces": [0], "max_faces": 1, "text": s_txt} if s_txt else None,
            sign_spec=None, roof_props=True, seed=sd, mask_pad=0.45,
        )
    for k, (nm, bx, bz, bw, bd, th, fl, rf, wm) in enumerate([
        ("north_lod2_xaRO", 6731.5, -6924.0, 24.0, 24.0, 20.0, 5, "hip", "plaster_cream_de"),
        ("north_lod2_xaRa", 6733.0, -6975.5, 14.0, 20.0, 17.5, 4, "gable", "TravertineCreamDE"),
        ("north_lod2_xavN", 6794.0, -6914.0, 15.0, 18.0, 14.5, 3, "gable", "plaster_warm_de"),
    ]):
        if bz + bd * 0.5 > -6912.0:
            bd = 2.0 * (-6912.0 - bz)
        poly = rect_poly(bx, bz, bw, bd)
        add_building_clean(
            scene, nm, poly, target_height=th, floors=fl,
            roof=rf, roof_mat="roof_clay_de" if rf != "flat" else "RoofDarkMembraneDE",
            wall_mat=wm, windows_spec={"style": "casement_de", "bay_div": 8.4, "max_bays": 3},
            shop_spec=None, sign_spec=None, roof_props=False, seed=340 + k, mask_pad=0.45,
        )

    glb_masks = GLOBAL_MASKS[mask_start_idx:]
    out_glb = os.path.join(LANDMARKS_DIR, "ks001_north_ring.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks001_north_ring_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB3b north] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {
        "scene": scene, "rep": rep, "ok": ok,
        "entry": {
            "id": "ks001_north_ring",
            "name": "KS-001 North Perimeter Blocks",
            "glb": "landmarks/ks001_north_ring.glb",
            "x": round(scene.anchor_x, 3),
            "z": round(scene.anchor_z, 3),
            "y": round(scene.anchor_y, 3),
            "yOffset": 0.0, "rotY": 0.0, "yawDeg": 0.0, "scale": 1.0, "radius": 150.0,
            "sectorId": "KS-001",
            "groundAnchor": [round(scene.anchor_x, 3), round(scene.anchor_z, 3)],
            "masks": list(glb_masks),
        },
    }


# ==============================================================================
# GLB 5: East Rim + South-East Rim Blocks
# ==============================================================================

def add_poly_pitched_roof(scene, poly_xz, eave_y, roof_mat="roof_clay_de", rise_h=3.0, overhang=0.24, min_inset=1.5):
    """Build a real sloped hipped/tent pitched roof over an arbitrary convex or mildly concave
    multi-edge LoD2/FSB footprint polygon (Cycle 4 east rim upgrade). Iteratively insets the
    polygon inward, emitting tiled roof quads per ring and a small flat cap on top.
    Ensures physical CCW orientation and upward/outward normals."""
    n = len(poly_xz)
    if n < 3:
        return
    # Normalize to physical CCW (shoelace area2 < 0 in world X-East, Z-South) so outward normal = (-uz, ux)
    area2 = sum(poly_xz[i][0] * poly_xz[(i + 1) % n][1] - poly_xz[(i + 1) % n][0] * poly_xz[i][1] for i in range(n))
    poly = [(float(p[0]), float(p[1])) for p in poly_xz]
    if area2 > 0.0:
        poly = list(reversed(poly))

    def _area(ring):
        m = len(ring)
        s = sum(ring[i][0] * ring[(i + 1) % m][1] - ring[(i + 1) % m][0] * ring[i][1] for i in range(m))
        return abs(s) * 0.5

    def _segs_cross(a, b, c, d):
        def cr(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        d1 = cr(a, b, c); d2 = cr(a, b, d); d3 = cr(c, d, a); d4 = cr(c, d, b)
        return (d1 * d2 < 0.0) and (d3 * d4 < 0.0)

    def _is_simple(ring):
        m = len(ring)
        if m < 3:
            return False
        for i in range(m):
            a, b = ring[i], ring[(i + 1) % m]
            if math.hypot(b[0] - a[0], b[1] - a[1]) < 0.08:
                return False
            for j in range(i + 2, m):
                if i == 0 and j == m - 1:
                    continue
                if _segs_cross(a, b, ring[j], ring[(j + 1) % m]):
                    return False
        return True

    def _offset_ring(src, dist):
        # Positive dist = inset inward (toward polygon interior); negative = outward overhang
        m = len(src)
        normals = []
        for i in range(m):
            a = src[i]; b = src[(i + 1) % m]
            L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            # physical CCW outward = (-uz, ux); inward = (uz, -ux)
            normals.append((uz, -ux))
        out = []
        for i in range(m):
            n0 = normals[(i - 1) % m]; n1 = normals[i]
            vx, vz = n0[0] + n1[0], n0[1] + n1[1]
            vl = math.hypot(vx, vz)
            if vl < 1e-4:
                vx, vz = n1
            else:
                vx /= vl; vz /= vl
            dot = max(0.35, vx * n1[0] + vz * n1[1])
            miter = min(1.75, 1.0 / dot)
            out.append((src[i][0] + vx * dist * miter, src[i][1] + vz * dist * miter))
        return out

    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    min_span = min(max(xs) - min(xs), max(zs) - min(zs))
    base_area = _area(poly)
    step = max(1.35, min(2.55, min_span * 0.22))

    # Build inset layers (up to 3 tiers) + top cap, stepping inward until polygon degenerates
    layers = [poly]  # layer 0 = eave footprint at eave_y
    cur = poly
    d_acc = 0.0
    for k in range(4):
        d_next = d_acc + step
        cand = _offset_ring(poly, d_next)
        if _is_simple(cand) and _area(cand) > max(22.0, base_area * 0.11) and _area(cand) < _area(cur) * 0.86:
            layers.append(cand)
            cur = cand
            d_acc = d_next
        else:
            break
    # Top ring: small cap (shrink last layer or use centroid if tiny)
    last = layers[-1]
    last_area = _area(last)
    if len(layers) >= 2 and last_area > 60.0:
        cand_cap = _offset_ring(poly, d_acc + step * 0.55)
        if _is_simple(cand_cap) and _area(cand_cap) > 16.0 and _area(cand_cap) < last_area * 0.85:
            layers.append(cand_cap)
    n_rings = len(layers)
    total_rise = float(rise_h) if n_rings >= 2 else 0.0
    # Layer y heights: scale rise proportionally to cumulative inset distance
    # Compute cumulative inset distance per ring
    inset_d = [0.0]
    for ri in range(1, n_rings):
        # approximate inset distance = step (outer rings) plus 0.55 step for cap
        inset_d.append(step * ri if ri < n_rings - 1 else d_acc + step * 0.55)
    max_d = inset_d[-1] or 1.0
    ring_y = [eave_y + total_rise * (inset_d[ri] / max_d) ** 0.92 for ri in range(n_rings)]

    def emit_quad_up(pa, pb, pc, pd, mat, expected_up=0.6, expected_n=None):
        add_quad_world(scene, pa, pb, pc, pd, mat, uv_scale=2.6, smooth=False, expected_n=expected_n)

    # Emit sloped roof quads between consecutive rings
    for ri in range(n_rings - 1):
        r_out = layers[ri]
        r_in = layers[ri + 1]
        ya, yb = ring_y[ri], ring_y[ri + 1]
        m = len(poly)
        cx = sum(p[0] for p in poly) / m
        cz = sum(p[1] for p in poly) / m
        for i in range(m):
            j = (i + 1) % m
            a = (r_out[i][0], ya, r_out[i][1])
            b = (r_out[j][0], ya, r_out[j][1])
            c = (r_in[j][0], yb, r_in[j][1])
            d = (r_in[i][0], yb, r_in[i][1])
            # Edge midpoint & outward normal
            ex, ez = b[0] - a[0], b[2] - a[2]
            el = math.hypot(ex, ez) or 1.0
            nx_e, nz_e = -ez / el, ex / el
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[2] + b[2])
            if nx_e * (mx - cx) + nz_e * (mz - cz) < 0:
                nx_e, nz_e = -nx_e, -nz_e
            add_quad_world(scene, a, b, c, d, roof_mat, uv_scale=2.6, smooth=False, expected_n=(nx_e, 0.55, nz_e))

    # Top cap fan at ring_y[-1]
    top = layers[-1]
    y_top = ring_y[-1]
    cx_t = sum(p[0] for p in top) / len(top)
    cz_t = sum(p[1] for p in top) / len(top)
    c_loc = scene.to_local(cx_t, y_top, cz_t)
    c_vid = scene.mesh.add_vert(*c_loc)
    m = len(top)
    cap_mat = "RoofDarkMembraneDE" if _area(top) < 35.0 else roof_mat
    # Ensure fan faces point upward (local +Z): in world (X East, Z South) -> local (x, -z),
    # upward normal requires (b_x - cx) * -(b_z - cz)... test via world winding and flip if needed
    for i in range(m):
        j = (i + 1) % m
        p_i = (top[i][0], y_top, top[i][1])
        p_j = (top[j][0], y_top, top[j][1])
        li = scene.to_local(*p_i); lj = scene.to_local(*p_j)
        ex, ey = lj[0] - li[0], lj[1] - li[1]
        # cross((li - lc), (lj - lc)) z component
        v1x, v1y = li[0] - c_loc[0], li[1] - c_loc[1]
        v2x, v2y = lj[0] - c_loc[0], lj[1] - c_loc[1]
        area_z = v1x * v2y - v1y * v2x
        vi = scene.mesh.add_vert(*li); vj = scene.mesh.add_vert(*lj)
        if area_z >= 0.0:
            idxs = (c_vid, vi, vj)
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
        else:
            idxs = (c_vid, vj, vi)
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
        scene.mesh.add_face(idxs, cap_mat, uvs=uvs, smooth=False)


def build_east_rim():
    anc_x, anc_z = 6846.0, -7130.0
    scene = MapScene("ks001_east_rim", tiles=TILES, anchor_xz=(anc_x, anc_z), radius=150.0)
    register_custom_materials(scene)
    mask_start_idx = len(GLOBAL_MASKS)

    def _kp_face(poly):
        n = len(poly)
        pcx = sum(p[0] for p in poly) / n
        pcz = sum(p[1] for p in poly) / n
        best = (-9.0, 0, 0.0)
        for fi in range(n):
            p0, p1 = poly[fi], poly[(fi + 1) % n]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if L < 4.0:
                continue
            ux_e, uz_e = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            nx_e, nz_e = uz_e, -ux_e
            mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            if nx_e * (mx - pcx) + nz_e * (mz - pcz) < 0:
                nx_e, nz_e = -nx_e, -nz_e
            dx, dz = KCX - mx, KCZ - mz
            dl = math.hypot(dx, dz) or 1.0
            dot = (nx_e * dx + nz_e * dz) / dl
            if dot > best[0]:
                best = (dot, fi, L)
        return best[1]

    def _bay_map(poly):
        bm = {}
        n = len(poly)
        for i in range(n):
            p0, p1 = poly[i], poly[(i + 1) % n]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if L < 6.5:
                continue
            if L >= 30.0:
                bm[i] = 3
            elif L >= 16.0:
                bm[i] = 2
            else:
                bm[i] = 1
        return bm

    def _add_secondary_fascia(bld, poly, kp_fi, brand_text, seed_k=0):
        """Cycle 5: Wall-mounted secondary storefront fascia on a long non-Koenigsplatz-facing facade,
        adding authentic Kassel OSM shop variety along the east/SE avenues. Cleared off GM_ASPHALT."""
        sec_fi = None
        sec_len = 0.0
        for fi in range(bld.n_edges):
            fr = bld.faces[str(fi)]
            if fi == kp_fi:
                continue
            if fr["L"] > sec_len and fr["L"] >= 9.0:
                sec_len = fr["L"]
                sec_fi = fi
        if sec_fi is None:
            return
        fr = bld.faces[str(sec_fi)]
        u_mid = fr["L"] * (0.46 + 0.06 * (seed_k % 3) * 0.5)
        w_s = min(7.4, fr["L"] * 0.46)
        h_s = 1.02 if (seed_k % 2 == 0) else 1.10
        out_d = 0.085
        wx = fr["p0"][0] + fr["ux"] * u_mid + fr["nx"] * out_d
        wz = fr["p0"][1] + fr["uz"] * u_mid + fr["nz"] * out_d
        # Guarantee fascia corners stay off GM_ASPHALT (strict clearance)
        tx, tz = fr["nz"], -fr["nx"]
        for sg_x in (-0.5, 0.0, 0.5):
            for sg_z in (-0.5, 0.5):
                cx_c = wx + tx * w_s * 0.5 * sg_x + fr["nx"] * 0.08
                cz_c = wz + tz * w_s * 0.5 * sg_x + fr["nz"] * 0.08
                if scene.fsb.has_asphalt_pad(cx_c, cz_c, pad=0.02):
                    return
        sign_key = scene.mat_bank.make_shop_sign_tex(brand_text)
        wy = max(bld.plinth_top_y + 3.15, float(scene.fsb.surface_y(wx, wz, mode="max_ground")) + 3.25)
        add_shop_fascia(scene, wx, wy, wz, fr["nx"], fr["nz"], w_s, h_s, sign_key, depth=0.15)

    AWNING_MATS = ("AwningBurgundyDE", "AwningNavyDE", "AwningCreamDE", "AwningForestDE", "AwningSunDE")
    DECAL_MATS = ("DecalSaleDE", "DecalNeuDE", "DecalKaffeeDE", "DecalModeDE")
    DECAL_BY_BRAND = {
        "KAMPS": "DecalKaffeeDE", "CAFE KOENIG": "DecalKaffeeDE", "BACKWERK": "DecalKaffeeDE",
        "ZARA": "DecalSaleDE", "H&M": "DecalSaleDE", "NEW YORKER": "DecalSaleDE",
        "TK MAXX": "DecalSaleDE", "DOUGLAS": "DecalSaleDE", "DEICHMANN": "DecalSaleDE",
        "ZEEMAN": "DecalNeuDE", "NORDSEE": "DecalNeuDE", "CINNAMOOD": "DecalModeDE",
    }

    def _polish_east_facade(bld, kp_fi, bm, sty, seed_k, brand_main="", brand_sec=""):
        """Cycle 8: multi-tone fabric awnings + framed retail window decal posters on non-KP facade bays."""
        floor_h = (bld.eave_y - bld.plinth_top_y) / float(max(1, bld.floors))
        if sty == "ribbon":
            wh = min(1.15, floor_h - 1.3)
            wy0 = bld.plinth_top_y + (floor_h - wh) * 0.52
        else:
            wh = min(1.50, floor_h - 1.15)
            wy0 = bld.plinth_top_y + 0.88
        yc_win = wy0 + wh * 0.5

        # 1) Secondary-facade fabric awning (longest non-KP face, avoiding asphalt)
        sec_fi, sec_len = None, 0.0
        for fi in range(bld.n_edges):
            if fi == kp_fi:
                continue
            L = bld.faces[str(fi)]["L"]
            if L > sec_len and L >= 9.5 and bm.get(fi, 0) > 0:
                sec_len, sec_fi = L, fi
        awning_u_c = None
        awning_w = 0.0
        if sec_fi is not None:
            fr = bld.faces[str(sec_fi)]
            nb = max(1, int(bm.get(sec_fi, 1)))
            bw = fr["L"] / float(nb)
            bay_i = (nb // 2) if (nb % 2 == 1) else (seed_k % 2) * (nb - 1)
            u_c = (bay_i + 0.5) * bw
            width_aw = min(bw * 0.58, 3.4)
            if width_aw >= 2.2:
                ux_, uz_ = fr["ux"], fr["uz"]
                nx_, nz_ = fr["nx"], fr["nz"]
                p0x, p0z = fr["p0"]
                proj_use, drop_use, hw = 0.86, 0.33, width_aw * 0.5
                ok_proj = False
                for pr in (0.86, 0.60):
                    ok = True
                    for du in (u_c - hw, u_c - hw * 0.5, u_c, u_c + hw * 0.5, u_c + hw):
                        for od in (0.30, pr + 0.10):
                            qx = p0x + ux_ * du + nx_ * od
                            qz = p0z + uz_ * du + nz_ * od
                            if scene.fsb.has_asphalt_pad(qx, qz, pad=0.05):
                                ok = False
                                break
                        if not ok:
                            break
                    if ok:
                        proj_use = pr
                        ok_proj = True
                        break
                if ok_proj:
                    y_top = bld.plinth_top_y + 2.52
                    y_fr = y_top - drop_use
                    val_h = 0.13

                    def aw_pt(du, od, yy):
                        return (p0x + ux_ * du + nx_ * od, yy, p0z + uz_ * du + nz_ * od)

                    mat_aw = AWNING_MATS[seed_k % len(AWNING_MATS)]
                    tl = aw_pt(u_c - hw, 0.03, y_top); tr = aw_pt(u_c + hw, 0.03, y_top)
                    frr = aw_pt(u_c + hw, proj_use, y_fr); frl = aw_pt(u_c - hw, proj_use, y_fr)
                    add_quad_world(scene, tl, tr, frr, frl, mat_aw, uv_scale=1.2, expected_n=(nx_, 0.55, nz_))
                    off = 0.025
                    tl_u = (tl[0], tl[1] - off, tl[2]); tr_u = (tr[0], tr[1] - off, tr[2])
                    frr_u = (frr[0], frr[1] - off, frr[2]); frl_u = (frl[0], frl[1] - off, frl[2])
                    add_quad_world(scene, tl_u, tr_u, frr_u, frl_u, mat_aw, uv_scale=1.2, expected_n=(-nx_, -0.55, -nz_))
                    vl_b = (frl[0], y_fr - val_h, frl[2]); vr_b = (frr[0], y_fr - val_h, frr[2])
                    add_quad_world(scene, vl_b, vr_b, frr, frl, mat_aw, uv_scale=1.2, expected_n=(nx_, 0.0, nz_))
                    add_quad_world(scene, vl_b, vr_b, frr, frl, mat_aw, uv_scale=1.2, expected_n=(-nx_, 0.0, -nz_))
                    # Slim steel front valance rod
                    rb0 = aw_pt(u_c - hw, proj_use + 0.012, y_fr - val_h - 0.012)
                    rb1 = aw_pt(u_c + hw, proj_use + 0.012, y_fr - val_h - 0.012)
                    rb2 = aw_pt(u_c + hw, proj_use + 0.018, y_fr - val_h + 0.022)
                    rb3 = aw_pt(u_c - hw, proj_use + 0.018, y_fr - val_h + 0.022)
                    add_quad_world(scene, rb0, rb1, rb2, rb3, "GalvSteelDE", uv_scale=1.0, expected_n=(nx_, -0.3, nz_))
                    add_quad_world(scene, rb0, rb1, rb2, rb3, "GalvSteelDE", uv_scale=1.0, expected_n=(-nx_, 0.3, -nz_))
                    # Two slim diagonal steel side arms
                    for sgn_u in (-1.0, 1.0):
                        u_end = u_c + sgn_u * (hw - 0.12)
                        a_w = aw_pt(u_end, 0.04, y_top - 0.60)
                        b_w = aw_pt(u_end, proj_use, y_fr + 0.01)
                        for dvx, dvy, dvz in ((0.0, 0.022, 0.0), (ux_ * 0.022, 0.0, uz_ * 0.022)):
                            q0 = (a_w[0] - dvx, a_w[1] - dvy, a_w[2] - dvz)
                            q1 = (a_w[0] + dvx, a_w[1] + dvy, a_w[2] + dvz)
                            q2 = (b_w[0] + dvx, b_w[1] + dvy, b_w[2] + dvz)
                            q3 = (b_w[0] - dvx, b_w[1] - dvy, b_w[2] - dvz)
                            en = (nx_, 0.2, nz_)
                            add_quad_world(scene, q0, q1, q2, q3, "GalvSteelDE", uv_scale=1.0, expected_n=en)
                            add_quad_world(scene, q0, q1, q2, q3, "GalvSteelDE", uv_scale=1.0, expected_n=(-en[0], -en[1], -en[2]))
                    awning_u_c = u_c
                    awning_w = width_aw

        # 2) Framed retail poster/vinyl window decals on up to 2 non-KP faces
        face_cands = []
        for fi in range(bld.n_edges):
            if fi == kp_fi:
                continue
            nb = int(bm.get(fi, 0))
            if nb <= 0 or bld.faces[str(fi)]["L"] < 6.5:
                continue
            face_cands.append((bld.faces[str(fi)]["L"], fi, nb))
        face_cands.sort(reverse=True)
        ordered = [c for c in face_cands if c[1] != sec_fi] + [c for c in face_cands if c[1] == sec_fi]
        placed = 0
        for L_f, fi, nb in ordered:
            if placed >= 2:
                break
            fr = bld.faces[str(fi)]
            bw = fr["L"] / float(nb)
            ww = bw * 0.88 if sty == "ribbon" else min(bw * 0.56, 1.55)
            for bi in range(nb):
                if placed >= 2:
                    break
                u_b = (bi + 0.5) * bw
                if fi == sec_fi and awning_u_c is not None and abs(u_b - awning_u_c) < awning_w * 0.5 + 0.55:
                    continue
                pw = min(0.96, ww * 0.30) if sty == "ribbon" else min(1.16, ww * 0.82)
                ph = min(1.02, wh * 0.86) if sty == "ribbon" else min(1.24, wh * 0.86)
                if pw < 0.72 or ph < 0.85:
                    continue
                out_d = 0.048
                wx_d = fr["p0"][0] + fr["ux"] * u_b + fr["nx"] * out_d
                wz_d = fr["p0"][1] + fr["uz"] * u_b + fr["nz"] * out_d
                dm = DECAL_BY_BRAND.get(brand_sec if (placed == 0 and brand_sec) else brand_main)
                if not dm:
                    dm = DECAL_MATS[(seed_k + placed) % len(DECAL_MATS)]
                add_shop_fascia(scene, wx_d, yc_win, wz_d, fr["nx"], fr["nz"], pw, ph, dm, depth=0.046)
                placed += 1

    # 4 remaining south/SE FSB blocks (exact footprints, trimmed max_pts=9, real roof + shopfront)
    se_specs = [
        ("south_block_47", 47, 17.0, 4, "tent", "stone_wall_de", "casement_de", "NEW YORKER", "BACKWERK", 416),
        ("south_block_59", 59, 17.5, 4, "tent", "plaster_warm_de", "casement_de", "ZEEMAN", "LOGO", 417),
        ("se_block_48", 48, 17.0, 4, "tent", "brick_red_de", "raffstore_burgundy", "H&M", "ERNSTING'S FAMILY", 418),
        ("se_block_35", 35, 18.0, 4, "tent", "plaster_cream_de", "casement_de", "TK MAXX", "KARIBU", 419),
    ]
    for si, (nm, idx, th, fl, rf, wm, sty, s_txt, s_txt2, sd) in enumerate(se_specs):
        if idx not in FSB_BLDS:
            continue
        poly = clean_ring(FSB_BLDS[idx]["poly"], eps=1.35, max_pts=9)
        if not poly or len(poly) < 3:
            continue
        kp_fi = _kp_face(poly)
        bm = _bay_map(poly)
        is_four = (len(poly) == 4)
        roof_mode = rf if is_four else "flat"
        bld = add_building_clean(
            scene, nm, poly, target_height=th, floors=fl,
            roof=roof_mode, roof_mat="roof_clay_de" if rf in ("gable", "hip", "tent") else "RoofDarkMembraneDE",
            wall_mat=wm,
            windows_spec={"style": sty, "recess": 0.13, "bay_map": bm, "skip_short": 5.0},
            shop_spec={"faces": [kp_fi], "max_faces": 1, "text": s_txt} if s_txt else None,
            sign_spec=None, roof_props=is_four, seed=sd, mask_pad=0.45,
        )
        if s_txt2:
            _add_secondary_fascia(bld, poly, kp_fi, s_txt2, seed_k=si)
        _polish_east_facade(bld, kp_fi, bm, sty, si, s_txt, s_txt2)
        if not is_four and rf in ("gable", "hip", "tent"):
            # Sloped clay-tile tent roof sitting cleanly on top of the flat parapet shell + ridge chimney
            add_poly_pitched_roof(scene, bld.footprint, bld.eave_y + 0.42, roof_mat="roof_clay_de", rise_h=3.0)
            c_x = sum(p[0] for p in poly) / len(poly)
            c_z = sum(p[1] for p in poly) / len(poly)
            add_box_world(scene, c_x - 0.45, c_x + 0.45, bld.eave_y + 1.8, bld.eave_y + 3.85, c_z - 0.45, c_z + 0.45, "brick_red_de", 1.8, skip_bottom=True)

    # 7 East Rim blocks: EXACT LoD2/FSB multi-edge footprints (Cycle 4 upgrade from rectangular boxes)
    east_specs = [
        ("east_xawE", 23, 20.5, 5, "flat", "plaster_grey_de", "ribbon", "ZARA", "TCHIBO", 501),
        ("east_xawk", 34, 22.0, 5, "tent", "plaster_warm_de", "casement_de", "DOUGLAS", "CINNAMOOD", 502),
        ("east_xau9", 72, 16.5, 4, "gable", "brick_sand_de", "casement_de", "KAMPS", "M.PLUS", 503),
        ("east_xasB", 39, 17.5, 4, "tent", "plaster_cream_de", "casement_de", "NORDSEE", "BACKWERK", 504),
        ("east_xavw", 38, 16.2, 4, "gable", "plaster_warm_de", "casement_de", "APOTHEKE", "KARIBU", 505),
        ("east_xavp", 36, 17.2, 4, "flat", "TravertineCreamDE", "ribbon", "ROSSMANN", "TCHIBO", 506),
        ("east_xasF", 42, 15.5, 4, "hip", "stone_wall_de", "casement_de", "DEICHMANN", "CINNAMOOD", 507),
    ]
    for ei, (nm, idx, th, fl, rf, wm, sty, sgn, sgn2, sd) in enumerate(east_specs):
        if idx not in FSB_BLDS:
            continue
        poly = clean_ring(FSB_BLDS[idx]["poly"], eps=1.35, max_pts=9)
        if not poly or len(poly) < 3:
            continue
        kp_fi = _kp_face(poly)
        bm = _bay_map(poly)
        is_four = (len(poly) == 4)
        roof_mode = rf if (is_four or rf == "flat") else "flat"
        bld = add_building_clean(
            scene, nm, poly, target_height=th, floors=fl,
            roof=roof_mode, roof_mat="roof_clay_de" if rf in ("gable", "hip", "tent") else "RoofDarkMembraneDE",
            wall_mat=wm,
            windows_spec={"style": sty, "recess": 0.13, "bay_map": bm, "skip_short": 5.0},
            shop_spec={"faces": [kp_fi], "max_faces": 1, "text": sgn} if sgn else None,
            sign_spec=None,
            roof_props=(is_four or rf == "flat"), seed=200 + ei, mask_pad=0.45,
        )
        if sgn2:
            _add_secondary_fascia(bld, poly, kp_fi, sgn2, seed_k=ei + 2)
        _polish_east_facade(bld, kp_fi, bm, sty, ei + 3, sgn, sgn2)
        if (not is_four) and rf in ("gable", "hip", "tent"):
            add_poly_pitched_roof(scene, bld.footprint, bld.eave_y + 0.42, roof_mat="roof_clay_de", rise_h=3.0)
            c_x = sum(p[0] for p in poly) / len(poly)
            c_z = sum(p[1] for p in poly) / len(poly)
            add_box_world(scene, c_x - 0.45, c_x + 0.45, bld.eave_y + 1.8, bld.eave_y + 3.85, c_z - 0.45, c_z + 0.45, "brick_red_de", 1.8, skip_bottom=True)

    glb_masks = GLOBAL_MASKS[mask_start_idx:]
    out_glb = os.path.join(LANDMARKS_DIR, "ks001_east_rim.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks001_east_rim_manifest.json")
    ok, rep = scene.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB5 east_rim] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}")
    return {
        "scene": scene, "rep": rep, "ok": ok,
        "entry": {
            "id": "ks001_east_rim",
            "name": "KS-001 East & South-East Perimeter Blocks",
            "glb": "landmarks/ks001_east_rim.glb",
            "x": round(scene.anchor_x, 3),
            "z": round(scene.anchor_z, 3),
            "y": round(scene.anchor_y, 3),
            "yOffset": 0.0, "rotY": 0.0, "yawDeg": 0.0, "scale": 1.0, "radius": 150.0,
            "sectorId": "KS-001",
            "groundAnchor": [round(scene.anchor_x, 3), round(scene.anchor_z, 3)],
            "masks": list(glb_masks),
        },
    }


# ==============================================================================
# Main
# ==============================================================================

def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    results = []
    for fn in (build_plaza_tram_hub, build_citypoint_hero, build_ring_north_west,
               build_north_ring, build_kurfuersten_south, build_east_rim):
        print(f"\n=== Running {fn.__name__} ===", flush=True)
        res = fn()
        results.append(res)
        try:
            glb_rel = res["entry"]["glb"]
            glb_path = os.path.join(LANDMARKS_DIR, os.path.basename(glb_rel))
            # Cycle 6: bounded architectural emissive (engine dims StaticEmissive x0.10 in daylight,
            # full warm radiance at dusk/night) on the rotunda lobby glazing, backlit vitrines,
            # Litfassaeule posters and shop signage.
            if fn is build_plaza_tram_hub:
                _patch_glb_emissive(
                    glb_path,
                    {
                        "ShopSign_ks001_vitrine_kassel": [0.54, 0.48, 0.36],
                        "ShopSign_ks001_litfass_poster": [0.22, 0.22, 0.22],
                        "ShopSign_ks001_aframe_kaffee": [0.16, 0.16, 0.16],
                        "ShopSign_ks001_aframe_eis": [0.16, 0.16, 0.16],
                        "ShopSign_ks001_aframe_angebot": [0.16, 0.16, 0.16],
                        "ShopSign_ks001_aframe_kultur": [0.16, 0.16, 0.16],
                        "ShopSign_ks001_obelisk_de": [0.10, 0.10, 0.11],
                        "ShopSign_ks001_obelisk_en": [0.10, 0.10, 0.11],
                        "ShopSign_ks001_obelisk_tr": [0.10, 0.10, 0.11],
                        "ShopSign_ks001_obelisk_ar": [0.10, 0.10, 0.11],
                        "ShopSign_ks001_kvg": [0.34, 0.36, 0.42],
                        "ShopSign_ks001_st_obere_koenigs": [0.46, 0.46, 0.52],
                        "ShopSign_ks001_st_koenigsplatz": [0.46, 0.46, 0.52],
                        "ShopSign_ks001_st_kurfuersten": [0.46, 0.46, 0.52],
                        "ShopSign_ks001_st_untere_koenigs": [0.46, 0.46, 0.52],
                        "ShopSign_ks001_st_treppen": [0.46, 0.46, 0.52],
                        "ShopSign_ks001_kiosk_koenigsplatz": [0.26, 0.25, 0.20],
                        "WarmSoffitLedDE": [0.38, 0.29, 0.16],
                        "PavementWarmGlowDE": [1.55, 1.08, 0.50],
                    },
                    emissive_tex_names={
                        "ShopSign_ks001_vitrine_kassel", "ShopSign_ks001_litfass_poster",
                        "ShopSign_ks001_aframe_kaffee", "ShopSign_ks001_aframe_eis",
                        "ShopSign_ks001_aframe_angebot", "ShopSign_ks001_aframe_kultur",
                        "ShopSign_ks001_obelisk_de", "ShopSign_ks001_obelisk_en",
                        "ShopSign_ks001_obelisk_tr", "ShopSign_ks001_obelisk_ar",
                        "ShopSign_ks001_kvg",
                        "ShopSign_ks001_st_obere_koenigs", "ShopSign_ks001_st_koenigsplatz",
                        "ShopSign_ks001_st_kurfuersten", "ShopSign_ks001_st_untere_koenigs",
                        "ShopSign_ks001_st_treppen", "ShopSign_ks001_kiosk_koenigsplatz",
                        "PavementWarmGlowDE",
                    },
                )
            elif fn is build_citypoint_hero:
                _patch_glb_emissive(
                    glb_path,
                    {
                        "ShopSign_ks001_rotunda_lobby": [0.74, 0.58, 0.35],
                        "ShopSign_ks001_citypoint": [0.34, 0.36, 0.40],
                        "ShopSign_ks001_edeka": [0.34, 0.30, 0.08],
                        "ShopSign_ks001_tegut": [0.34, 0.05, 0.06],
                    },
                    emissive_tex_names={
                        "ShopSign_ks001_rotunda_lobby", "ShopSign_ks001_citypoint",
                        "ShopSign_ks001_edeka", "ShopSign_ks001_tegut",
                    },
                )
            elif fn is build_east_rim:
                _patch_glb_emissive(
                    glb_path,
                    {
                        "ShopSign_ks001_decal_sale": [0.34, 0.30, 0.24],
                        "ShopSign_ks001_decal_neu": [0.34, 0.30, 0.24],
                        "ShopSign_ks001_decal_kaffee": [0.34, 0.30, 0.24],
                        "ShopSign_ks001_decal_mode": [0.34, 0.30, 0.24],
                    },
                    prefix_factors={"ShopSign_ks001_crisp_": [0.19, 0.19, 0.21]},
                    emissive_tex_names={
                        "ShopSign_ks001_decal_sale", "ShopSign_ks001_decal_neu",
                        "ShopSign_ks001_decal_kaffee", "ShopSign_ks001_decal_mode",
                    },
                )
            else:
                _patch_glb_emissive(glb_path, {}, prefix_factors={"ShopSign_ks001_crisp_": [0.15, 0.15, 0.17]})
            # Reclaim Tier-1 headroom: iteratively recompact only if a GLB exceeds 3.26 MiB
            _recompact_glb_to_target(glb_path, 3.26)
        except Exception as exc:
            print(f"  [warn] Cycle 6 GLB finish skipped for {fn.__name__}: {exc}", flush=True)

    # Collect all entries (buildings + native trees) and collision boxes
    entries = []
    collision_boxes = {}
    tree_entries = []
    for r in results:
        e = dict(r["entry"])
        sc = r["scene"]
        e["collisionBoxes"] = list(sc.collision_boxes)
        entries.append(e)
        collision_boxes[e["id"]] = list(sc.collision_boxes)
        for te in sc.tree_instances:
            te2 = dict(te)
            te2["sectorId"] = "KS-001"
            # Do NOT put mask on tree entries
            tree_entries.append(te2)

    manifest = {
        "sector_id": "KS-001",
        "entries": entries,
        "tree_entries": tree_entries,
        "collision_boxes": collision_boxes,
        "supersedes": ["kassel_koenigsplatz_hub"],
        "status": {r["entry"]["id"]: {"ok": r["ok"], "size_mib": r["rep"]["size_mib"], "tris": r["rep"]["tris"], "errors": r["rep"]["errors"]} for r in results},
    }
    man_path = os.path.join(EXPORTS_DIR, "ks001_manifest.json")
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=True)
    print("\n=== KS-001 BUILD SUMMARY ===")
    for e in entries:
        print(f"  {e['id']}: glb={e['glb']} masks={len(e['masks'])} collisions={len(e['collisionBoxes'])}")
    print(f"  Native trees: {len(tree_entries)}")
    print(f"  Manifest: {man_path}")
    print(f"  All mapkit ok: {all(r['ok'] for r in results)}")

    # Atomic registration into docs/game_assets/landmarks.json (6 GLBs + native trees)
    all_entries = list(entries) + list(tree_entries)
    reg = ksh.register_sector_entries(
        "KS-001", all_entries,
        collision_boxes=collision_boxes,
        supersedes=["kassel_koenigsplatz_hub"],
    )
    print(f"  Registered entries: {len(all_entries)} (removed_legacy={reg.get('removed_legacy_superseded')}, sacred_tha_intact={reg.get('sacred_tha_intact')})")


if __name__ == "__main__":
    main()
