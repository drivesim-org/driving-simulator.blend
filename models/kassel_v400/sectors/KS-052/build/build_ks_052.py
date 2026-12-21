#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-052 -- Wesertor / Josephplatz / Weserspitze (Cycle 2 Builder, Tier 2).

Splits KS-052 [7450, 7900, -8060, -7480] into 6 balanced disjoint sub-block GLBs (<= 2.20 MiB each):
  - ks052_sw_west          : x[7450,7550] z[-8060,-7830]  SW far residential
  - ks052_bonifatius       : x[7550,7710] z[-8060,-7830]  Sankt Bonifatius basilica, Seniorenhaus, Pfarrzentrum
  - ks052_weserspitze_hub  : x[7710,7900] z[-8060,-7830]  Weserspitze tram hub, Aral canopy, EDEKA
  - ks052_nw_west          : x[7450,7550] z[-7830,-7480]  Ysenburgstrasse west / Unouno
  - ks052_goethe_bruederkirche : x[7550,7710] z[-7830,-7480] Goethe-Gymnasium fence/trees, Neue Bruederkirche
  - ks052_josephplatz      : x[7710,7900] z[-7830,-7480]  Josephplatz, Josephstrasse, Junghenn-Halle, Esso

Cycle 2 upgrades: bright cream/ochre German perimeter blocks with dense 5-6 bay white-framed
windows + 3D sills, ground-floor shopfronts/awnings/sign fascias, mansard/dormered clay roofs,
lightweight balconies; bespoke Sankt Bonifatius basilica + Neue Bruederkirche; blue-canopy ARAL
station; Weserspitze raised paver tram platform (dark tactile stripe + yellow safety edge),
tubular steel guardrails, glass shelters, dark-blue Weserspitze digital departure sign, tram
catenary masts + span/contact wires; Josephplatz paved plaza + linden grove + bronze sculpture;
Goethe-Gymnasium galvanized steel mesh schoolyard fence + dense native tree canopy (>= 7 m);
RM_* zebra crosswalks (+0.018 m); fixed add_sidewalk paver strips; 100-140 native trees.
"""
import os
import sys
import math
import json
import random

import numpy as _np_preloaded
import PIL as _pil_preloaded
import PIL.Image as _pil_image
import PIL.ImageDraw as _pil_draw
import PIL.ImageFont as _pil_font

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
import baunatal_core_fsb_utils as fsu
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import sample_asphalt_y, sample_ground_y

SECTOR_ID = "KS-052"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-052"
ASSETS_DIR = ksh.ASSETS_DIR

GT = kbk.load_sector_gt(SECTOR_ID)
BBOX = [float(v) for v in GT["bbox"]]  # [7450, 7900, -8060, -7480]
TILES = [tuple(t) for t in GT["sector"]["tiles"]]
ALL_BUILDINGS = GT["buildings"]
OSM = GT["osm"]

# ---------------------------------------------------------------------------
# 15 disjoint sub-blocks (Cycle 4 - guaranteed crisp jq>=75/384+ texture budget):
#   South row z[-8060,-7830]: x cuts 7560, 7655, 7710, 7775, 7840 (6 blocks)
#   North row z[-7830,-7480]: west x[7450,7540] split z -7650; mid x[7540,7675]
#   split z -7690; east-mid x[7675,7775] split z -7660; NE x[7775,7900] split
#   z -7680 and x 7840 (8 blocks)
# ---------------------------------------------------------------------------
BLOCK_DEFS = [
    ("ks052_sw_west", "KS-052 SW West residential", (7450.0, 7560.0, -8060.0, -7830.0), "sw_w"),
    ("ks052_sw_senioren", "KS-052 Seniorenhaus St. Bonifatius / Pfaramt", (7560.0, 7655.0, -8060.0, -7830.0), "sw_e"),
    ("ks052_bonifatius", "KS-052 Sankt Bonifatius basilica / Wesertor south", (7655.0, 7710.0, -8060.0, -7830.0), "bon"),
    ("ks052_weserspitze_hub", "KS-052 Weserspitze tram hub / Aral / apron markings", (7710.0, 7775.0, -8060.0, -7830.0), "hub"),
    ("ks052_edeka", "KS-052 EDEKA west / Weserstrasse commercial", (7775.0, 7840.0, -8060.0, -7830.0), "ed_w"),
    ("ks052_edeka_ost", "KS-052 EDEKA east / commercial blocks", (7840.0, 7900.0, -8060.0, -7830.0), "ed_e"),
    ("ks052_nw_sued", "KS-052 NW West Ysenburgstrasse south", (7450.0, 7540.0, -7830.0, -7650.0), "nw_s"),
    ("ks052_nw_nord", "KS-052 NW Nord Ysenburgstrasse / Neue Bruederkirche west church", (7450.0, 7540.0, -7650.0, -7480.0), "nw_n"),
    ("ks052_goethe_sued", "KS-052 Goethe-Gymnasium yard / alpha-cutout fence", (7540.0, 7675.0, -7830.0, -7690.0), "goe_s"),
    ("ks052_bruederkirche", "KS-052 Neue Bruederkirche / Stadtteilzentrum Wesertor", (7540.0, 7675.0, -7690.0, -7480.0), "goe_n"),
    ("ks052_ysenb_sued", "KS-052 Ysenburgstrasse south / Josephstrasse west", (7675.0, 7775.0, -7830.0, -7660.0), "ys_s"),
    ("ks052_ysenb_nord", "KS-052 East Ysenburgstrasse north / Josephstrasse west", (7675.0, 7775.0, -7660.0, -7480.0), "ys_n"),
    ("ks052_josephplatz", "KS-052 Josephplatz south / Josephstrasse", (7775.0, 7840.0, -7830.0, -7680.0), "jp_s"),
    ("ks052_josephplatz_ost", "KS-052 Josephplatz east / Esso / UNI Automobile", (7840.0, 7900.0, -7830.0, -7680.0), "jp_e"),
    ("ks052_josephplatz_nord", "KS-052 Josephplatz plaza / Junghenn-Halle / Josephstrasse north", (7775.0, 7900.0, -7680.0, -7480.0), "jp_n"),
]

SHOP_NAMES = [
    "Unouno", "Jackman's", "Phet Thai", "Reisebüro Klass", "Stefan Kantor KFZ",
    "Bäckerei Streiter", "Apotheke", "Kiosk am Weser", "Weser Späti",
    "Salon Cagla", "Copywelt", "Backhaus Streiter", "Frühling Florist",
    "Hilal Markt", "Nobbi's Journal", "Sessinna's",
]

# Global tree bookkeeping across blocks
_PLACED_TREES = []
_PLACED_CARS = []
_FOREIGN_TREES = []
_TREE_CAP = [18, 14, 16, 16, 14, 14, 14, 16, 16, 14, 14, 14, 14, 12, 16]
# Per-block projecting 3D blade sign budget [used, limit] (block 0 sw_west, 3 hub, 7 nw_n, 9 goe_n get higher cap for named POIs)
_BLADE_CAP = {}
_BLADE_LIMITS = [6, 4, 3, 6, 4, 4, 4, 10, 4, 5, 4, 4, 4, 4, 4]


def _rect_aabb(corners):
    xs = [p[0] for p in corners]
    zs = [p[1] for p in corners]
    return (min(xs), max(xs), min(zs), max(zs))


def _aabb_inter(a, b):
    ix = min(a[1], b[1]) - max(a[0], b[0])
    iz = min(a[3], b[3]) - max(a[2], b[2])
    if ix <= 0 or iz <= 0:
        return 0.0
    return ix * iz


_DEDUP_CACHE = None


def _global_kept_buildings():
    global _DEDUP_CACHE
    if _DEDUP_CACHE is not None:
        return _DEDUP_CACHE
    cand = []
    for b in ALL_BUILDINGS:
        area = float(b.get("area_m2") or 0.0)
        if area < 28.0:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (BBOX[0] <= cx <= BBOX[1] and BBOX[2] <= cz <= BBOX[3]):
            continue
        try:
            corners, _ = kbk.oriented_rect_from_poly(b["polygon_world"])
        except Exception:
            continue
        is_named = 1 if (b.get("name") or b.get("shop_name")) else 0
        is_church = 1 if str(b.get("building_type") or "").lower() == "church" else 0
        cand.append((b, corners, area, is_named, is_church))
    cand.sort(key=lambda t: (-t[4], -t[3], -t[2], -float(t[0].get("height_m") or 0.0)))
    kept = []
    kept_aabb = []
    for b, corners, area, _, _ in cand:
        # Skip tiny duplicated church annex records (same polygon as main church)
        bb = _rect_aabb(corners)
        bb_area = max(1.0, (bb[1] - bb[0]) * (bb[3] - bb[2]))
        dup = False
        for kbb, karea in kept_aabb:
            inter = _aabb_inter(bb, kbb)
            if inter > 38.0 and inter > 0.55 * min(bb_area, karea):
                dup = True
                break
        if dup:
            continue
        kept.append((b, corners))
        kept_aabb.append((bb, bb_area))
    _DEDUP_CACHE = kept
    return kept


def _select_block_buildings(block_idx):
    x0, x1, z0, z1 = BLOCK_DEFS[block_idx][2]
    out = []
    for b, corners in _global_kept_buildings():
        cx, cz = float(b["cx"]), float(b["cz"])
        if x0 <= cx < x1 and z0 <= cz < z1:
            out.append((b, corners))
    return out


SIGN_ATLAS_TEXTS = [
    ("EDEKA", (12, 48, 118), (248, 248, 248)),
    ("EDEKA GETRAENKE", (12, 48, 118), (248, 248, 248)),
    ("ARAL", (8, 46, 128), (248, 248, 250)),
    ("ESSO", (20, 22, 26), (248, 246, 242)),
    ("UNI AUTOMOBILE", (30, 34, 42), (248, 246, 238)),
    ("STADTTEILZENTRUM", (34, 42, 50), (248, 244, 230)),
    ("STADTTEILBUERO", (34, 42, 50), (248, 244, 230)),
    ("Weserspitze", (8, 24, 72), (255, 208, 56)),
    ("Unouno", (22, 62, 68), (248, 242, 220)),
    ("Jackman's", (86, 28, 34), (250, 242, 224)),
    ("Phet Thai", (128, 38, 20), (250, 238, 200)),
    ("Reisebüro Klass", (18, 64, 120), (248, 246, 238)),
    ("Stefan Kantor KFZ", (34, 38, 46), (248, 208, 72)),
    ("Bäckerei Streiter", (92, 52, 24), (252, 244, 226)),
    ("Apotheke", (176, 24, 24), (250, 248, 244)),
    ("Kiosk am Weser", (24, 88, 54), (248, 246, 236)),
    ("Weser Späti", (24, 78, 68), (250, 240, 200)),
    ("Salon Cagla", (96, 34, 74), (250, 242, 238)),
    ("Copywelt", (26, 34, 46), (248, 246, 236)),
    ("Backhaus Streiter", (110, 42, 22), (252, 244, 228)),
    ("Frühling Florist", (30, 86, 40), (248, 248, 236)),
    ("Hilal Markt", (20, 86, 68), (250, 246, 230)),
    ("Nobbi's Journal", (38, 40, 44), (250, 238, 188)),
    ("Sessinna's", (110, 42, 22), (252, 244, 228)),
]
_SIGN_CELLS = {}
for _i, (_txt, _, _) in enumerate(SIGN_ATLAS_TEXTS):
    # Crisp 512x512 unified atlas (never downscaled by compact_and_validate_glb at max_opaque_side<=512!):
    #   Top 384 px (y 0..383): 3 cols x 8 rows = 24 horizontal fascia cells (170x48 px each, ~3.5:1)
    #   Bottom 128 px (y 384..511): 4 cols x 2 rows = 8 blade sign cells (128x64 px each, 2:1)
    _col = _i % 3
    _row = _i // 3
    _u0, _u1 = _col / 3.0, (_col + 1) / 3.0
    _v1 = 1.0 - _row / 8.0
    _v0 = 1.0 - (_row + 1) / 8.0
    _SIGN_CELLS[_txt] = (_u0, _v0, _u1, _v1)

BLADE_ATLAS_TEXTS = [
    ("UNOUNO", "SECOND HAND", (22, 62, 68), (248, 242, 220)),
    ("JACKMAN'S", "CAFE", (86, 28, 34), (250, 242, 224)),
    ("PHET THAI", "MASSAGE", (128, 38, 20), (250, 238, 200)),
    ("REISEBÜRO", "KLASS", (18, 64, 120), (248, 246, 238)),
    ("STEFAN", "KANTOR KFZ", (34, 38, 46), (248, 208, 72)),
    ("BÄCKEREI", "FRISCH", (92, 52, 24), (252, 244, 226)),
    ("APOTHEKE", "A", (176, 24, 24), (250, 248, 244)),
    ("KIOSK", "WESER", (24, 88, 54), (248, 246, 236)),
]
_BLADE_CELLS = {}
for _i, (_l1, _l2, _, _) in enumerate(BLADE_ATLAS_TEXTS):
    _col = _i % 4
    _row = _i // 4
    _u0, _u1 = _col * 0.25, (_col + 1) * 0.25
    _v1 = 0.25 * (1.0 - _row)
    _v0 = 0.25 * (0.75 - _row)
    _BLADE_CELLS[_l1] = (_u0, _v0, _u1, _v1)

_BLADE_FOR_SIGN = {
    "Unouno": "UNOUNO",
    "Jackman's": "JACKMAN'S",
    "Phet Thai": "PHET THAI",
    "Reisebüro Klass": "REISEBÜRO",
    "Stefan Kantor KFZ": "STEFAN",
    "Bäckerei Streiter": "BÄCKEREI",
    "Apotheke": "APOTHEKE",
    "Kiosk am Weser": "KIOSK",
    "Weser Späti": "KIOSK",
    "Salon Cagla": "JACKMAN'S",
    "Copywelt": "UNOUNO",
    "Backhaus Streiter": "BÄCKEREI",
    "Frühling Florist": "BÄCKEREI",
    "Hilal Markt": "KIOSK",
    "Nobbi's Journal": "KIOSK",
    "Sessinna's": "BÄCKEREI",
}


def _sign_font(size):
    for fp in (
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    ):
        if os.path.exists(fp):
            try:
                return _pil_font.truetype(fp, size)
            except Exception:
                pass
    return _pil_font.load_default()


def _serif_font(size):
    for fp in (
        "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ):
        if os.path.exists(fp):
            try:
                return _pil_font.truetype(fp, size)
            except Exception:
                pass
    return _sign_font(size)


def _ensure_sign_atlas(mb):
    key = "ShopSign_ks052_signage"
    path = os.path.join(mb.cache_dir, "ks052_signage_atlas_v5c.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        W, H = 512, 512
        im = _pil_image.new("RGB", (W, H), (24, 28, 34))
        dr = _pil_draw.Draw(im)
        # Top 384 px: 3 cols x 8 rows = 24 horizontal fascia cells (171x48 each)
        CW, CH = 171, 48
        for i, (txt, bg, fg) in enumerate(SIGN_ATLAS_TEXTS):
            col = i % 3
            row = i // 3
            x0, y0 = col * CW, row * CH
            dr.rectangle([x0, y0, x0 + CW - 1, y0 + CH - 1], fill=bg)
            dr.rectangle([x0 + 2, y0 + 2, x0 + CW - 3, y0 + CH - 3], outline=fg, width=2)
            fsize = 22 if len(txt) <= 13 else (16 if len(txt) <= 17 else 13)
            fnt = _sign_font(fsize)
            bb = dr.textbbox((0, 0), txt, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = x0 + (CW - tw) * 0.5 - bb[0]
            ty = y0 + (CH - th) * 0.5 - bb[1]
            dr.text((tx, ty), txt, fill=fg, font=fnt)
        # Bottom 128 px: 4 cols x 2 rows = 8 blade sign cells (128x64 each, 2.0:1)
        BW, BH = 128, 64
        y_off = 384
        for i, (l1, l2, bg, fg) in enumerate(BLADE_ATLAS_TEXTS):
            col = i % 4
            row = i // 4
            x0, y0 = col * BW, y_off + row * BH
            x1 = x0 + BW - 1
            y1 = y0 + BH - 1
            dr.rectangle([x0, y0, x1, y1], fill=bg)
            dr.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=fg, width=2)
            f1 = _sign_font(20 if len(l1) <= 8 else 15)
            f2 = _sign_font(15 if len(l2) <= 8 else 11)
            for t, fn, cy in ((l1, f1, y0 + 21), (l2, f2, y0 + 44)):
                bb = dr.textbbox((0, 0), t, font=fn)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                dr.text((x0 + (BW - tw) * 0.5 - bb[0], cy - th * 0.5 - bb[1]), t, fill=fg, font=fn)
        im.save(path, format="JPEG", quality=82, progressive=False, subsampling=2)
    return key


def _ensure_clockface_tex(mb):
    key = "ShopSign_ks052_clockface"
    path = os.path.join(mb.cache_dir, "ks052_clock_roman_v5c.jpg")
    mb._proc_files[key] = path
    if not os.path.exists(path):
        W = 512
        # bright aged ivory dial with soft vignette
        arr = _np_preloaded.zeros((W, W, 3), dtype=_np_preloaded.float32)
        yy, xx = _np_preloaded.mgrid[0:W, 0:W]
        rr = _np_preloaded.sqrt((xx - W * 0.5) ** 2 + (yy - W * 0.5) ** 2) / (W * 0.5)
        base = 244.0 - 10.0 * _np_preloaded.clip(rr, 0, 1) ** 2
        arr[..., 0] = base
        arr[..., 1] = base - 2.0
        arr[..., 2] = base - 12.0
        im = _pil_image.fromarray(_np_preloaded.clip(arr, 0, 255).astype("uint8"), mode="RGB")
        dr = _pil_draw.Draw(im)
        cx = cy = 256
        # gilded outer chapter accent rings + dark frame rings
        dr.ellipse([cx - 249, cy - 249, cx + 249, cy + 249], outline=(44, 44, 48), width=10)
        dr.ellipse([cx - 234, cy - 234, cx + 234, cy + 234], outline=(184, 142, 42), width=7)
        dr.ellipse([cx - 224, cy - 224, cx + 224, cy + 224], outline=(54, 52, 52), width=4)
        dr.ellipse([cx - 174, cy - 174, cx + 174, cy + 174], outline=(172, 132, 38), width=4)
        for k in range(60):
            ang = math.radians(k * 6.0)
            ca, sa = math.cos(ang), math.sin(ang)
            r_out = 220
            r_in = 194 if k % 5 == 0 else 207
            dr.line([(cx + ca * r_in, cy + sa * r_in), (cx + ca * r_out, cy + sa * r_out)],
                    fill=(38, 36, 40), width=6 if k % 5 == 0 else 2)
        # Part 2: Bold enlarged Roman numerals I .. XII (IIII convention at 4 o'clock)
        romans = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
        num_font = _serif_font(76)
        small_font = _serif_font(62)
        for k, rtxt in enumerate(romans):
            ang = math.radians(k * 30.0)
            px = cx + math.sin(ang) * 154.0
            py = cy - math.cos(ang) * 154.0
            fnt = num_font if len(rtxt) <= 3 else small_font
            bb = dr.textbbox((0, 0), rtxt, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text((px - tw * 0.5 - bb[0], py - th * 0.5 - bb[1]), rtxt, fill=(18, 18, 22), font=fnt)
        # subtle gilded center rosette ring
        dr.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], outline=(168, 130, 40), width=4)
        im.save(path, format="JPEG", quality=82, progressive=False, subsampling=2)
    return key


def _ensure_fence_mask_tex(sc):
    """Create crisp RGBA cutout wire-mesh texture and register alphaMode=MASK material."""
    from mapkit import furniture_de as _fd
    _fd._ensure_all_furnde_textures()
    path = os.path.join(sc.mat_bank.cache_dir, "ks052_wrought_iron_mask.png")
    if not os.path.exists(path):
        W = H = 256
        im = _pil_image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = _pil_draw.Draw(im)
        # crisp dark anthracite chain-link diamond wires (16 diamonds across 256px)
        pitch = 16
        for k in range(-H - pitch, W + H + pitch, pitch):
            dr.line([(k, 0), (k + H, H)], fill=(34, 38, 44, 255), width=3)
            dr.line([(k, 0), (k - H, H)], fill=(34, 38, 44, 255), width=3)
        # subtle lighter wire specular glints at node crossings
        for gx in range(0, W + 1, pitch):
            for gy in range(0, H + 1, pitch):
                if (gx // pitch + gy // pitch) % 2 == 0:
                    dr.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(82, 88, 96, 255))
        im.save(path, format="PNG", optimize=True)
    _fd._TEX_MAT_DEFS["FurnDE_WroughtIronMesh"] = (path, 0.46, 0.58, 0.34, True, "mask")
    _fd._bind_furniture_materials(sc)
    return "FurnDE_WroughtIronMesh"


def _emit_atlas_sign_quad(scene, p_bl, p_br, p_tr, p_tl, text, mat_key="ShopSign_ks052_signage"):
    u0, v0, u1, v1 = _SIGN_CELLS.get(text) or _SIGN_CELLS["Unouno"]
    idxs = [scene.mesh.add_vert(*p) for p in (p_bl, p_br, p_tr, p_tl)]
    scene.mesh.add_face(idxs, mat_key, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)


def _emit_blade_quad(scene, p_bl, p_br, p_tr, p_tl, text, mat_key="ShopSign_ks052_signage"):
    u0, v0, u1, v1 = _BLADE_CELLS.get(text) or _BLADE_CELLS["UNOUNO"]
    idxs = [scene.mesh.add_vert(*p) for p in (p_bl, p_br, p_tr, p_tl)]
    scene.mesh.add_face(idxs, mat_key, uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)


def _register_solids(sc):
    mb = sc.mat_bank
    _ensure_sign_atlas(mb)
    _ensure_clockface_tex(mb)
    _ensure_fence_mask_tex(sc)
    # Rich German Wesertor plaster palette: tinted Poly Haven plaster variants sharing the same
    # normal/roughness maps (only one small tinted diffuse image per variant => rich color, low cost).
    plaster_variants = {
        "plaster_ochre_de": (1.15, 0.95, 0.66),
        "plaster_sandstone_de": (1.08, 0.96, 0.82),
        "plaster_rose_de": (1.04, 0.84, 0.80),
        "plaster_sage_de": (0.86, 0.95, 0.82),
    }
    for nm, tint in plaster_variants.items():
        mb._tex_specs[nm] = {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": tint,
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.55,
            "max_dim": 512,
        }
    solids = [
        ("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.50),
        ("CopperPatinaDE", (0.20, 0.42, 0.34), 0.58, 0.30, 0.32),
        ("StainedGlassBlueDE", (0.14, 0.30, 0.58), 0.22, 0.12, 0.45),
        ("StainedGlassAmberDE", (0.58, 0.30, 0.12), 0.22, 0.12, 0.45),
        ("StainedGlassRoseDE", (0.52, 0.16, 0.22), 0.22, 0.12, 0.45),
        ("AralBlueDE", (0.015, 0.18, 0.58), 0.40, 0.12, 0.35),
        ("AralRedDE", (0.70, 0.05, 0.04), 0.40, 0.10, 0.35),
        ("PumpWhiteDE", (0.86, 0.86, 0.84), 0.45, 0.05, 0.30),
        ("SignBoardNavyDE", (0.012, 0.032, 0.13), 0.36, 0.20, 0.40),
        ("TactileDarkDE", (0.10, 0.10, 0.12), 0.84, 0.0, 0.14),
        ("TactileYellowDE", (0.80, 0.61, 0.08), 0.70, 0.0, 0.20),
        ("TubularSteelDE", (0.56, 0.59, 0.63), 0.36, 0.74, 0.40),
        ("CatenaryWireDE", (0.11, 0.11, 0.12), 0.55, 0.35, 0.30),
        ("CatenaryMastDE", (0.40, 0.43, 0.46), 0.46, 0.62, 0.34),
        ("BronzePatinaDE", (0.14, 0.20, 0.16), 0.46, 0.68, 0.42),
        ("ShopBoxDarkDE", (0.06, 0.065, 0.075), 0.42, 0.45, 0.34),
        ("RM_ZebraStripeDE", (0.88, 0.89, 0.87), 0.74, 0.0, 0.18),
        ("RM_StopLineDE", (0.88, 0.89, 0.87), 0.74, 0.0, 0.18),
        ("RM_ArrowDE", (0.88, 0.89, 0.87), 0.74, 0.0, 0.18),
        ("DormerSlateDE", (0.24, 0.25, 0.28), 0.58, 0.10, 0.28),
        ("ShopAwningRedDE", (0.56, 0.09, 0.08), 0.72, 0.0, 0.22),
        ("ShopAwningBlueDE", (0.07, 0.18, 0.44), 0.72, 0.0, 0.22),
        ("ShopAwningGreenDE", (0.08, 0.30, 0.15), 0.72, 0.0, 0.22),
        ("PlazaPaverWarmDE", (0.64, 0.60, 0.54), 0.82, 0.0, 0.20),
        ("ClockFaceIvoryDE", (0.88, 0.86, 0.80), 0.72, 0.0, 0.20),
        ("ClockRimDarkDE", (0.11, 0.12, 0.14), 0.48, 0.35, 0.32),
        ("WroughtIronDE", (0.075, 0.082, 0.095), 0.42, 0.58, 0.36),
        ("BinOrangeDE", (0.72, 0.26, 0.04), 0.48, 0.10, 0.30),
        ("RM_DiamondDE", (0.88, 0.89, 0.87), 0.74, 0.0, 0.18),
        ("RM_TramRailSteel", (0.72, 0.75, 0.78), 0.22, 0.90, 0.62),
        ("RM_FlangewayDarkDE", (0.055, 0.060, 0.070), 0.88, 0.04, 0.12),
        ("RM_TearLineYellowDE", (0.86, 0.62, 0.05), 0.70, 0.0, 0.20),
        ("SolarPanelDE", (0.055, 0.130, 0.340), 0.09, 0.55, 0.82),
        ("SolarThermalDE", (0.095, 0.080, 0.105), 0.14, 0.50, 0.78),
        ("PlateWhiteDE", (0.94, 0.94, 0.91), 0.28, 0.24, 0.48),
        ("PlaqueBronzeDE", (0.24, 0.30, 0.27), 0.36, 0.72, 0.46),
        ("SignalRedDE", (0.96, 0.06, 0.04), 0.16, 0.0, 0.80),
        ("SignalAmberDE", (1.00, 0.62, 0.03), 0.16, 0.0, 0.80),
        ("SignalGreenDE", (0.05, 0.88, 0.28), 0.16, 0.0, 0.80),
        ("LimestoneTrimDE", (0.74, 0.68, 0.56), 0.80, 0.0, 0.22),
        ("BenchTimberDE", (0.46, 0.25, 0.11), 0.68, 0.0, 0.18),
        ("CarGlassDarkDE", (0.045, 0.062, 0.088), 0.14, 0.22, 0.60),
        ("SkylightGlassDE", (0.34, 0.44, 0.54), 0.16, 0.20, 0.55),
        ("ParkingBayDE", (0.105, 0.110, 0.118), 0.86, 0.0, 0.16),
        ("ParkBayEdgeDE", (0.125, 0.130, 0.138), 0.88, 0.0, 0.14),
    ]
    for nm, rgb, rgh, met, sp in solids:
        mb.register_solid_mat(nm, rgb, rgh, met, sp)


# ---------------------------------------------------------------------------
# Building style: bright Wesertor palette
# ---------------------------------------------------------------------------
CORRIDOR_PAIRS = {
    "wesen": [(7700.1, -7796.7), (7729.8, -7846.7), (7747.0, -7882.2), (7753.0, -7908.0),
              (7753.8, -7929.5), (7755.5, -7977.3), (7756.9, -8027.5)],
    "ysenb": [(7597.3, -7655.7), (7610.4, -7648.6), (7625.9, -7677.7), (7644.3, -7708.7),
              (7667.1, -7744.6), (7687.6, -7776.8), (7700.1, -7796.7), (7707.9, -7792.7),
              (7732.0, -7777.8), (7786.3, -7730.1), (7820.3, -7686.7), (7856.1, -7629.4)],
    "joseph": [(7733.1, -7640.0), (7808.9, -7632.1), (7856.1, -7629.4), (7873.4, -7628.0)],
    "garten": [(7795.4, -7670.3), (7809.2, -7679.1), (7820.3, -7686.7), (7829.2, -7691.7),
               (7845.9, -7701.4), (7865.2, -7713.5), (7890.3, -7729.4)],
    "ihring": [(7747.0, -7882.2), (7749.0, -7928.8), (7749.3, -8017.2), (7746.0, -8017.3),
               (7719.9, -8053.5)],
    "magazin": [(7492.5, -7713.3), (7544.1, -7690.6), (7595.6, -7665.4), (7664.4, -7596.9),
                (7722.6, -7558.6)],
    "buergi": [(7538.0, -7824.0), (7551.0, -7875.0), (7580.0, -7953.0), (7617.0, -8044.0)],
}

# Auto-collected named OSM street polylines (primary/secondary/residential) for corridor detection
_OSM_CORR_POLYS = []
try:
    for _st in OSM.get("streets", []):
        if not _st.get("name"):
            continue
        if str(_st.get("highway") or "") in ("footway", "path", "steps", "cycleway"):
            continue
        _g = _st.get("geometry_world") or []
        if len(_g) >= 2:
            _OSM_CORR_POLYS.append([(float(p[0]), float(p[1])) for p in _g])
except Exception:
    _OSM_CORR_POLYS = []


def _dist_to_polyline(x, z, pts):
    best = 1e9
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L2 = dx * dx + dz * dz
        if L2 < 1e-6:
            continue
        t = max(0.0, min(1.0, ((x - x0) * dx + (z - z0) * dz) / L2))
        px, pz = x0 + dx * t, z0 + dz * t
        d = math.hypot(x - px, z - pz)
        if d < best:
            best = d
    return best


def _near_corridor(x, z, max_d=14.0):
    for pts in CORRIDOR_PAIRS.values():
        if _dist_to_polyline(x, z, pts) <= max_d:
            return True
    for pts in _OSM_CORR_POLYS:
        if _dist_to_polyline(x, z, pts) <= max_d:
            return True
    return False


def _canonical_shop_name(raw, idx=0, pid=0):
    low = str(raw or "").lower()
    if not low:
        return SHOP_NAMES[(idx * 3 + pid * 2) % len(SHOP_NAMES)]
    if "edeka" in low:
        return "EDEKA GETRAENKE" if "getr" in low else "EDEKA"
    if "aral" in low:
        return "ARAL"
    if "esso" in low:
        return "ESSO"
    if "uni autom" in low:
        return "UNI AUTOMOBILE"
    if "stadtteilzentrum" in low:
        return "STADTTEILZENTRUM"
    if "stadtteil" in low:
        return "STADTTEILBUERO"
    if "unouno" in low or "gebraucht" in low:
        return "Unouno"
    if "jackman" in low or "fourseven" in low or "four" in low:
        return "Jackman's"
    if "phet" in low:
        return "Phet Thai"
    if "reise" in low:
        return "Reisebüro Klass"
    if "kantor" in low or "baron" in low or "kfz" in low:
        return "Stefan Kantor KFZ"
    if "backhaus" in low:
        return "Backhaus Streiter"
    if "streiter" in low or "bäck" in low or "baeck" in low:
        return "Bäckerei Streiter"
    if "apotheke" in low:
        return "Apotheke"
    if "katzensprung" in low:
        return "Kiosk am Weser"
    if "späti" in low or "spati" in low or "kiosk" in low:
        return "Weser Späti"
    if "cagla" in low or "dmg" in low or "friseur" in low or "salon" in low:
        return "Salon Cagla"
    if "copy" in low or "aria" in low:
        return "Copywelt"
    if "frühling" in low or "fruhling" in low or "florist" in low:
        return "Frühling Florist"
    if "hilal" in low:
        return "Hilal Markt"
    if "nobbi" in low:
        return "Nobbi's Journal"
    if "sessinna" in low:
        return "Sessinna's"
    return SHOP_NAMES[(idx * 3 + pid * 2) % len(SHOP_NAMES)]


def _style_for(b, idx, pid):
    """Return (wall_mat, roof, roof_mat, shop_sign, has_shop, is_church, dormer)."""
    area = float(b.get("area_m2") or 0.0)
    h = float(b.get("height_m") or 8.0)
    btype = str(b.get("building_type") or "").lower()
    name = str(b.get("name") or "")
    shop = str(b.get("shop_name") or "")
    nlow = name.lower()
    cx, cz = float(b["cx"]), float(b["cz"])

    # --- Named hero landmarks ---
    if btype == "church":
        return "stone_wall_de", "gable", "roof_slate_de", "", False, True, False
    if "pfarr" in nlow or btype == "kindergarten":
        return "plaster_cream_de", "hip", "roof_clay_de", "", False, False, True
    if "seniorenhaus" in nlow or btype == "dormitory":
        return "plaster_cream_de", "flat", "roof_slate_de", "", False, False, False
    if "stadtteilzentrum" in nlow or btype == "public":
        return "plaster_warm_de", "flat", "roof_metal_de", "STADTTEILZENTRUM", True, False, False
    if "junghenn" in nlow or btype == "sports_hall":
        return "brick_red_de", "gable", "roof_metal_de", "", False, False, False
    if "edeka" in nlow or "getraenkemarkt" in nlow or "getränkemarkt" in nlow:
        sign = "EDEKA GETRAENKE" if "getr" in nlow else "EDEKA"
        return "plaster_cream_de", "flat", "roof_metal_de", sign, True, False, False
    if "esso" in nlow:
        return "plaster_grey_de", "flat", "roof_metal_de", "ESSO", True, False, False
    if "aral" in nlow:
        return "plaster_cream_de", "flat", "roof_metal_de", "ARAL", True, False, False
    if "uni automobile" in nlow:
        return "plaster_grey_de", "flat", "roof_metal_de", "UNI AUTOMOBILE", True, False, False
    if "jackman" in nlow:
        return "plaster_cream_de", "flat", "roof_slate_de", "Jackman's", True, False, False
    if "stadtteilbuero" in nlow or "stadtteilbüro" in nlow:
        return "plaster_cream_de", "gable", "roof_clay_de", "STADTTEILBUERO", True, False, True

    # --- Garages / sheds / low industrial ---
    if btype in ("garages", "garage", "roof", "shed", "industrial") or (area >= 850.0 and h <= 11.0 and btype not in ("school", "retail")):
        if btype in ("garages", "garage", "industrial", "shed"):
            return "concrete_conc", "flat", "roof_metal_de", "", False, False, False
        return "plaster_warm_de", "hip", "roof_clay_de", "", False, False, False

    # --- Commercial / retail ---
    if btype in ("commercial", "retail"):
        # Bright cream / ochre / sandstone modern retail with shopfronts on corridors
        wall = ["plaster_cream_de", "plaster_ochre_de", "plaster_sandstone_de", "plaster_warm_de"][(idx + pid) % 4]
        sn = _canonical_shop_name(shop, idx, pid) if (shop or _near_corridor(cx, cz, 18.0)) else ""
        rf = "flat" if area >= 120.0 else "gable"
        return wall, rf, ("roof_metal_de" if rf == "flat" else "roof_clay_de"), sn, bool(sn), False, (rf != "flat")

    # --- Generic Wesertor residential fabric: warm bright German plaster mix + brick accents ---
    hsel = (idx * 7 + pid * 3) % 20
    if hsel in (0, 1, 2):
        wall = "plaster_cream_de"
    elif hsel in (3, 4, 5):
        wall = "plaster_warm_de"
    elif hsel in (6, 7, 8):
        wall = "plaster_ochre_de"
    elif hsel in (9, 10, 11):
        wall = "plaster_sandstone_de"
    elif hsel in (12, 13):
        wall = "plaster_rose_de"
    elif hsel in (14, 15):
        wall = "plaster_sage_de"
    elif hsel == 16:
        wall = "plaster_grey_de"
    elif hsel == 17:
        wall = "brick_sand_de"
    elif hsel == 18:
        wall = "brick_red_de"
    else:
        wall = "plaster_cream_de" if h >= 12.0 else "plaster_grey_de"

    near = _near_corridor(cx, cz, 17.0)
    if h >= 18.0 or (h >= 14.8 and area >= 140.0 and (idx + pid) % 2 == 0 and btype not in ("house", "garages", "garage", "shed", "industrial")):
        rf = "flat"
        rmat = "roof_slate_de" if (idx % 2 == 0) else "roof_metal_de"
        dorm = False
    elif h >= 11.5 and area >= 110.0:
        # Gründerzeit / post-war perimeter blocks: gable + dormers + clay tiles
        rf = "hip" if area > 620.0 else "gable"
        rmat = "roof_clay_de" if ((idx + pid) % 5 != 0) else "roof_slate_de"
        dorm = (rf == "gable" and area >= 130.0)
    else:
        rf = "gable" if (idx % 4 != 3) else "hip"
        rmat = "roof_clay_de" if ((idx + pid) % 4 != 0) else "roof_slate_de"
        dorm = (rf == "gable" and area >= 140.0)

    sn = ""
    has_shop = False
    # Prioritize named OSM shops on buildings even if slightly set back, plus corridor fronts
    if shop and btype not in ("house", "garages", "garage", "shed", "industrial") and area >= 45.0 and h >= 3.2:
        sn = _canonical_shop_name(shop, idx, pid)
        has_shop = True
        # named shop buildings on main corridors often have flat roofs if tall
        if h >= 15.0 and area >= 180.0:
            rf = "flat"
            rmat = "roof_metal_de"
            dorm = False
    elif near and btype not in ("house", "garages", "garage", "shed", "industrial") and area >= 88.0 and h <= 22.0 and h >= 6.0:
        # Shopfronts/awnings along corridor-facing ground floors (denser on Weserstr./Ysenburgstr./Josephstr.)
        sn = SHOP_NAMES[(idx * 3 + pid * 2) % len(SHOP_NAMES)]
        has_shop = True
    return wall, rf, rmat, sn, has_shop, False, dorm


def floors_ok(h):
    return h >= 6.5


# ---------------------------------------------------------------------------
# Compact windows with optional balcony door cells
# ---------------------------------------------------------------------------
def _emit_windows_ex(scene, bh, fk, floors, bays, with_shop_ground=False,
                     frame_mat="WhiteFrameDE", skip_cells=None, fine=False):
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.75, L * 0.085)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.42 if fine else 1.55, bay_w * (0.60 if fine else 0.56))
    win_h = min(1.62 if fine else 1.55, fl_h * 0.56)
    start_fl = 1 if with_shop_ground else 0
    sk = skip_cells or set()

    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        for b in range(bays):
            if (fl, b) in sk:
                continue
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # Outer white frame (proud 0.028 m)
            scene.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.09, y0 - 0.07, 0.028),
                pt_l(u1 + 0.09, y0 - 0.07, 0.028),
                pt_l(u1 + 0.09, y1 + 0.07, 0.028),
                pt_l(u0 - 0.09, y1 + 0.07, 0.028),
                frame_mat, uv_scale=2.0,
            )
            # Glass pane (proud 0.046 m) THA7WindowAtlasDE
            scene.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.046),
                pt_l(u1, y0, 0.046),
                pt_l(u1, y1, 0.046),
                pt_l(u0, y1, 0.046),
                "THA7WindowAtlasDE", uv_scale=1.6,
            )
            if fine:
                # Primary street faces: crisp white transom + central vertical mullion
                ym = y0 + (y1 - y0) * 0.60
                scene.mesh.add_quad_auto_uv(
                    pt_l(u0, ym - 0.032, 0.052),
                    pt_l(u1, ym - 0.032, 0.052),
                    pt_l(u1, ym + 0.032, 0.052),
                    pt_l(u0, ym + 0.032, 0.052),
                    frame_mat, uv_scale=2.0,
                )
                xm = 0.5 * (u0 + u1)
                scene.mesh.add_quad_auto_uv(
                    pt_l(xm - 0.028, y0, 0.055),
                    pt_l(xm + 0.028, y0, 0.055),
                    pt_l(xm + 0.028, y1, 0.055),
                    pt_l(xm - 0.028, y1, 0.055),
                    frame_mat, uv_scale=2.0,
                )
            # Projecting 3D window sill (+0.105 m outward) on every window
            scene.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.13, y0 - 0.07, 0.028),
                pt_l(u1 + 0.13, y0 - 0.07, 0.028),
                pt_l(u1 + 0.13, y0 - 0.07, 0.105),
                pt_l(u0 - 0.13, y0 - 0.07, 0.105),
                frame_mat, uv_scale=2.0, force_up=True,
            )


def _oriented_box_world2(scene, cx, cz, ux, uz, half_L, half_W, y0, y1,
                         mat, skip_bottom=True, uv_scale=2.0):
    """Oriented box in world XZ (center cx,cz; axis ux,uz; half extents)."""
    vx, vz = -uz, ux
    pts = []
    for sl, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        pts.append((cx + ux * half_L * sl + vx * half_W * sw,
                    cz + uz * half_L * sl + vz * half_W * sw))
    def L(p, y):
        return scene.to_local(p[0], y, p[1])
    # top
    scene.mesh.add_quad_auto_uv(L(pts[0], y1), L(pts[1], y1), L(pts[2], y1), L(pts[3], y1),
                                mat, uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        scene.mesh.add_quad_auto_uv(L(pts[0], y0), L(pts[3], y0), L(pts[2], y0), L(pts[1], y0),
                                    mat, uv_scale=uv_scale)
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        # ensure outward winding based on box center
        midx = 0.5 * (a[0] + b[0])
        midz = 0.5 * (a[1] + b[1])
        ox, oz = midx - cx, midz - cz
        l0, l1 = L(a, y0), L(b, y0)
        u0, u1 = L(a, y1), L(b, y1)
        # normal of (l0,l1,u1) in local coords
        e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
        e2 = (u1[0] - l0[0], u1[1] - l0[1], u1[2] - l0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        # local x = world x - ancx, local y = -(world z - ancz), local z = world y - ancy
        out_loc = (ox, -oz, 0.0)
        if nx * out_loc[0] + ny * out_loc[1] + nz * out_loc[2] >= 0.0:
            q = (l0, l1, u1, u0)
        else:
            q = (l1, l0, u0, u1)
        scene.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale)


def _add_light_balconies(scene, bh, fk, floors, floor_h, frame_mat="WhiteFrameDE", n_cols=2):
    """Lightweight Juliet-style concrete/metal balconies on a facade (slab + front/side panels)."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 6.5 or floors < 2:
        return
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fh = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    margin = min(1.2, L * 0.12)
    span = L - 2.0 * margin
    if span < 2.2:
        return
    depth = 1.05
    bw = min(2.0, max(1.25, span / max(2.0, n_cols * 2.3)))
    for c in range(n_cols):
        cu = margin + span * (c + 0.5) / n_cols
        u0, u1 = cu - bw * 0.5, cu + bw * 0.5
        for fl in range(1, min(floors, 5)):
            yb = y_base + fl * fh - 0.03
            yt = yb + 0.13
            # coordinates along outward normal
            os = (nx, nz)
            # slab: 4 corners in world
            a = (p0x + ux * u0 + os[0] * 0.02, p0z + uz * u0 + os[1] * 0.02)
            b = (p0x + ux * u1 + os[0] * 0.02, p0z + uz * u1 + os[1] * 0.02)
            c2 = (p0x + ux * u1 + os[0] * depth, p0z + uz * u1 + os[1] * depth)
            d = (p0x + ux * u0 + os[0] * depth, p0z + uz * u0 + os[1] * depth)

            def lc(p, y):
                return scene.to_local(p[0], y, p[1])
            # slab top + front + side edges
            scene.mesh.add_quad_auto_uv(lc(a, yt), lc(b, yt), lc(c2, yt), lc(d, yt),
                                        "concrete_conc", uv_scale=2.0, force_up=True)
            # underside
            scene.mesh.add_quad_auto_uv(lc(a, yb), lc(d, yb), lc(c2, yb), lc(b, yb),
                                        "concrete_conc", uv_scale=2.0)
            # front slab edge
            scene.mesh.add_quad_auto_uv(lc(d, yb), lc(c2, yb), lc(c2, yt), lc(d, yt),
                                        "concrete_conc", uv_scale=2.0)
            # balcony railing: front metal panel + 2 side panels (h=0.98); materials are doubleSided
            rh = 0.98
            ry0 = yt
            ry1 = yt + rh
            pm = "GalvSteelDE" if frame_mat.startswith("White") else "plinth_dark_de"
            # front panel (single quad; material doubleSided)
            scene.mesh.add_quad_auto_uv(lc(d, ry0), lc(c2, ry0), lc(c2, ry1), lc(d, ry1),
                                        pm, uv_scale=2.0)
            # top handrail bar
            scene.mesh.add_quad_auto_uv(lc(d, ry1), lc(c2, ry1), lc(c2, ry1 + 0.045), lc(d, ry1 + 0.045),
                                        pm, uv_scale=2.0)
            # side panels
            for pa, pb in ((a, d), (b, c2)):
                scene.mesh.add_quad_auto_uv(lc(pa, ry0), lc(pb, ry0), lc(pb, ry1), lc(pa, ry1),
                                            pm, uv_scale=2.0)


def _add_shop_awning(scene, bh, fk, sign_tex=None, color_mat="ShopAwningRedDE",
                     y0=None, height=2.55):
    """Lightweight ground-floor shopfront: glazed strip + sign fascia/awning over the facade."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 6.0:
        return
    yb = float(fr["y_base"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.6, L * 0.07)
    u0, u1 = margin, L - margin
    # dark aluminium shopfront frame band + glazing
    scene.mesh.add_quad_auto_uv(
        pt_l(u0, yb + 0.08, 0.035), pt_l(u1, yb + 0.08, 0.035),
        pt_l(u1, yb + height, 0.035), pt_l(u0, yb + height, 0.035),
        "ShopBoxDarkDE", uv_scale=2.0)
    g0, g1 = u0 + 0.14, u1 - 0.14
    gy0, gy1 = yb + 0.34, yb + height - 0.52
    if g1 - g0 > 1.2:
        # glazing split into bays with dark mullions
        nb = max(2, int(round((g1 - g0) / 1.9)))
        for k in range(nb):
            ga = g0 + (g1 - g0) * k / nb + 0.05
            gb = g0 + (g1 - g0) * (k + 1) / nb - 0.05
            scene.mesh.add_quad_auto_uv(
                pt_l(ga, gy0, 0.058), pt_l(gb, gy0, 0.058),
                pt_l(gb, gy1, 0.058), pt_l(ga, gy1, 0.058),
                "THA7WindowAtlasDE", uv_scale=1.5)
    # sign fascia box (crisp shared signage atlas cell)
    fy0, fy1 = yb + height - 0.45, yb + height + 0.15
    if sign_tex:
        _emit_atlas_sign_quad(
            scene,
            pt_l(u0 + 0.08, fy0, 0.10), pt_l(u1 - 0.08, fy0, 0.10),
            pt_l(u1 - 0.08, fy1, 0.10), pt_l(u0 + 0.08, fy1, 0.10),
            sign_tex if sign_tex in _SIGN_CELLS else "Unouno",
        )
    # sloped awning canopy below fascia (single doubleSided-material quad)
    ay_top = fy0 - 0.02
    ay_bot = ay_top - 0.34
    ad = 0.95
    scene.mesh.add_quad_auto_uv(
        pt_l(u0 + 0.1, ay_top, 0.06), pt_l(u1 - 0.1, ay_top, 0.06),
        pt_l(u1 - 0.1, ay_bot, 0.06 + ad), pt_l(u0 + 0.1, ay_bot, 0.06 + ad),
        color_mat, uv_scale=2.0, force_up=True)
    # front valance (single doubleSided-material quad)
    scene.mesh.add_quad_auto_uv(
        pt_l(u0 + 0.1, ay_bot, 0.06 + ad), pt_l(u1 - 0.1, ay_bot, 0.06 + ad),
        pt_l(u1 - 0.1, ay_bot - 0.16, 0.06 + ad), pt_l(u0 + 0.1, ay_bot - 0.16, 0.06 + ad),
        color_mat, uv_scale=2.0)


def _add_blade_sign(scene, bh, fk, sign_tex, y_c, u_pref_frac=0.24, _cap=None, force=False):
    """Double-sided 3D projecting blade sign on steel wall brackets (authentic German urban shopfront)."""
    blade_key = _BLADE_FOR_SIGN.get(sign_tex)
    if not blade_key or blade_key not in _BLADE_CELLS:
        return False
    if _cap is not None and not force and _cap[0] >= _cap[1]:
        return False
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 5.6:
        return False
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    # Place near right/left edge of facade, backed off 0.55 m from corner
    for u_cand in (L * u_pref_frac, L * (1.0 - u_pref_frac), 0.55, L - 0.55, L * 0.5):
        u_pos = max(0.45, min(L - 0.45, u_cand))
        if not _facade_band_clear(scene, fr, u_pos, u_pos, 1.20, step=0.45):
            continue
        # Base on wall
        bx = p0x + ux * u_pos
        bz = p0z + uz * u_pos
        d0, d1 = 0.16, 1.00
        d_mid = 0.5 * (d0 + d1)
        half_w = 0.5 * (d1 - d0)  # 0.42 m half-width => 0.84 m wide blade
        y_bot = y_c - 0.30
        y_top = y_c + 0.30       # 0.60 m tall => 1.4:1 aspect matches 128x64 blade cell!
        # Two back-to-back textured faces separated by 0.045 m thickness, text un-mirrored on BOTH sides
        for s in (-1.0, 1.0):
            fnx, fnz = s * ux, s * uz          # outward face normal along facade tangent
            rwx, rwz = fnz, -fnx               # viewer's right in world XZ
            ox, oz = bx + nx * d_mid + fnx * 0.024, bz + nz * d_mid + fnz * 0.024
            p_bl = scene.to_local(ox - rwx * half_w, y_bot, oz - rwz * half_w)
            p_br = scene.to_local(ox + rwx * half_w, y_bot, oz + rwz * half_w)
            p_tr = scene.to_local(ox + rwx * half_w, y_top, oz + rwz * half_w)
            p_tl = scene.to_local(ox - rwx * half_w, y_top, oz - rwz * half_w)
            _emit_blade_quad(scene, p_bl, p_br, p_tr, p_tl, blade_key)
        # Central dark steel sign board core (single box = top/bottom/front/back crisp 3D edge silhouette)
        _box_w(scene, bx + nx * d_mid, bz + nz * d_mid, nx, nz, half_w + 0.020, 0.022,
               y_bot - 0.016, y_top + 0.016, "WroughtIronDE", skip_bottom=False)
        # Steel wall mounting bracket arms (top + bottom) from wall to blade
        for yy in (y_c + 0.24, y_c - 0.24):
            _box_w(scene, bx + nx * (d_mid - 0.02), bz + nz * (d_mid - 0.02), nx, nz,
                   half_w + 0.06, 0.022, yy - 0.020, yy + 0.020, "WroughtIronDE", skip_bottom=False)
        if _cap is not None:
            _cap[0] += 1
        return True
    return False


def _add_rooftop_life(scene, bh, corners, wall_mat, roof_mat, h_total, area, idx, pid, cx, cz):
    """German urban flat-roof skyline enrichment: cornice coping band, stair bulkhead, HVAC + caps, TV antennas, solar PV."""
    cxs_ = [float(p[0]) for p in corners]
    czs_ = [float(p[1]) for p in corners]
    eave_y = bh.eave_y
    deck_y = eave_y + 0.16
    para_y = eave_y + 0.55
    # 1) Crisp concrete parapet coping cornice band along all 4 true footprint faces (follows rotation)
    c_y0, c_y1 = para_y - 0.24, para_y - 0.02
    for fk in [str(i) for i in range(bh.n_edges)]:
        fr = bh.faces[fk]
        p0x, p0z = fr["p0"]
        ux_f, uz_f = fr["ux"], fr["uz"]
        nx_f, nz_f = fr["nx"], fr["nz"]
        Lf = float(fr["L"])
        d_c = 0.095
        p_a = (p0x + nx_f * d_c, p0z + nz_f * d_c)
        p_b = (p0x + ux_f * Lf + nx_f * d_c, p0z + uz_f * Lf + nz_f * d_c)
        _quad_out(scene, [(p_a[0], c_y0, p_a[1]), (p_b[0], c_y0, p_b[1]),
                          (p_b[0], c_y1, p_b[1]), (p_a[0], c_y1, p_a[1])],
                  (nx_f, 0.0, nz_f), "concrete_conc", uv_scale=1.5)

    # True oriented footprint frame from corners (guarantees everything stays inside roof polygon)
    if len(corners) < 4:
        return
    c0, c1, c2, c3 = corners[0], corners[1], corners[2], corners[3]
    ocx, ocz = 0.25 * (c0[0] + c1[0] + c2[0] + c3[0]), 0.25 * (c0[1] + c1[1] + c2[1] + c3[1])
    dx01, dz01 = c1[0] - c0[0], c1[1] - c0[1]
    dx12, dz12 = c2[0] - c1[0], c2[1] - c1[1]
    L01, L12 = math.hypot(dx01, dz01) or 1.0, math.hypot(dx12, dz12) or 1.0
    if L01 >= L12:
        u_x, u_z = dx01 / L01, dz01 / L01
        v_x, v_z = -u_z, u_x
        hu = 0.5 * (L01 + math.hypot(c3[0] - c2[0], c3[1] - c2[1])) * 0.5
        hv = 0.5 * (L12 + math.hypot(c3[0] - c0[0], c3[1] - c0[1])) * 0.5
    else:
        u_x, u_z = dx12 / L12, dz12 / L12
        v_x, v_z = -u_z, u_x
        hu = 0.5 * L12
        hv = 0.5 * L01

    def o_box_oriented(du, dv, su, sv, y0, y1, mat):
        _oriented_box_world2(scene, ocx + u_x * du + v_x * dv, ocz + u_z * du + v_z * dv,
                             u_x, u_z, su, sv, y0, y1, mat, skip_bottom=True)

    rng = random.Random(idx * 23 + pid * 41 + 7)
    # 2) Stair / elevator penthouse bulkhead with overhanging metal roof cap + dark door recess
    has_bulk = (h_total >= 14.5 and area >= 130.0) or (area >= 280.0)
    used_slots = []
    if has_bulk and hu >= 2.15 and hv >= 1.95:
        pw = min(hu - 0.55, 1.95 if area < 450 else 2.45)
        pd = min(hv - 0.55, 1.55 if area < 450 else 1.95)
        if pw >= 1.15 and pd >= 1.05:
            su_s = 1.0 if (idx % 2 == 0) else -1.0
            sv_s = 1.0 if ((idx + pid) % 2 == 0) else -1.0
            bu = su_s * (hu - pw - 0.25)
            bv = sv_s * (hv - pd - 0.25)
            bh_y = deck_y + 2.45
            o_box_oriented(bu, bv, pw, pd, deck_y - 0.15, bh_y, "concrete_conc")
            o_box_oriented(bu, bv, pw + 0.16, pd + 0.16, bh_y, bh_y + 0.18, "roof_metal_de")
            # Dark roof-access door on outward-facing bulkhead side (along v_ax)
            d_x = ocx + u_x * bu + v_x * (bv + sv_s * (pd + 0.025))
            d_z = ocz + u_z * bu + v_z * (bv + sv_s * (pd + 0.025))
            _quad_out(scene,
                      [(d_x - u_x * 0.42, deck_y + 0.02, d_z - u_z * 0.42),
                       (d_x + u_x * 0.42, deck_y + 0.02, d_z + u_z * 0.42),
                       (d_x + u_x * 0.42, deck_y + 2.00, d_z + u_z * 0.42),
                       (d_x - u_x * 0.42, deck_y + 2.00, d_z - u_z * 0.42)],
                      (v_x * sv_s, 0.0, v_z * sv_s), "ShopBoxDarkDE", uv_scale=1.5)
            used_slots.append((bu, bv, pw + 0.45, pd + 0.45))
    # 3) Rooftop HVAC units with metallic louver caps
    n_hvac = 3 if area >= 550.0 else (2 if area >= 240.0 else (1 if area >= 95.0 else 0))
    for k in range(n_hvac):
        w = 0.85 if area < 280 else 1.20
        d = 0.72 if area < 280 else 0.95
        h_box = 0.68 if area < 550 else 0.92
        lim_u = max(0.1, hu - w * 0.5 - 0.40)
        lim_v = max(0.1, hv - d * 0.5 - 0.40)
        placed_h = False
        for _try in range(4):
            ou = rng.uniform(-lim_u, lim_u)
            ov = rng.uniform(-lim_v, lim_v)
            if any(abs(ou - sx) < sw + w * 0.5 and abs(ov - sz) < sd + d * 0.5 for sx, sz, sw, sd in used_slots):
                continue
            o_box_oriented(ou, ov, w * 0.5, d * 0.5, deck_y - 0.08, deck_y + h_box, "concrete_conc")
            o_box_oriented(ou, ov, w * 0.5 + 0.05, d * 0.5 + 0.05, deck_y + h_box, deck_y + h_box + 0.08, "roof_metal_de")
            used_slots.append((ou, ov, w * 0.5 + 0.1, d * 0.5 + 0.1))
            placed_h = True
            break
        if not placed_h:
            break
    # 4) South-facing rooftop photovoltaic arrays (roof-oriented, slopes down toward +Z south; 4 verts/panel)
    pv_any = False
    if h_total >= 3.5 and area >= 62.0 and hu >= 1.9 and hv >= 1.5:
        tilt = math.radians(24.0)
        pv_len = min(1.42, max(0.82, 2.0 * min(hu, hv) * 0.42))
        d_half = math.cos(tilt) * pv_len * 0.5
        rise = math.sin(tilt) * pv_len
        modes = (("u", u_x, u_z, hu, v_x, v_z, hv), ("v", v_x, v_z, hv, u_x, u_z, hu)) if hu >= hv else \
                (("v", v_x, v_z, hv, u_x, u_z, hu), ("u", u_x, u_z, hu, v_x, v_z, hv))
        for (_gtag, g_x, g_z, half_g, r_x, r_z, half_r) in modes:
            pv_n = 3 if area >= 360.0 else (2 if area >= 95.0 else 1)
            pv_w = min(1.45, max(0.78, (2.0 * half_g * 0.84 - (pv_n - 1) * 0.16) / pv_n))
            if pv_n * pv_w + (pv_n - 1) * 0.16 > 2.0 * half_g - 0.50:
                pv_n = max(1, pv_n - 1)
                pv_w = min(1.45, max(0.78, (2.0 * half_g * 0.84 - (pv_n - 1) * 0.16) / pv_n))
            sgn_s = 1.0 if r_z >= 0.0 else -1.0
            r_eff_x, r_eff_z = r_x * sgn_s, r_z * sgn_s
            placed_any = False
            rows_placed = 0
            max_rows = 3 if area >= 600.0 else (2 if area >= 120.0 else 1)
            for cd in (half_r - 0.58 - d_half, half_r - 1.18 - d_half, half_r - 1.85 - d_half, half_r - 2.55 - d_half):
                if cd < d_half + 0.40:
                    continue
                row_ok = 0
                for k in range(pv_n):
                    cg = (k - 0.5 * (pv_n - 1)) * (pv_w + 0.16)
                    if _gtag == "u":
                        du0, dv0 = cg, sgn_s * cd
                    else:
                        du0, dv0 = sgn_s * cd, cg
                    coll = False
                    for (sxu, sxv, ssu, ssv) in used_slots:
                        if abs(du0 - sxu) < ssu + pv_w * 0.5 + 0.12 and abs(dv0 - sxv) < ssv + d_half + 0.12:
                            coll = True
                            break
                    if coll:
                        continue
                    pcx_ = ocx + u_x * du0 + v_x * dv0
                    pcz_ = ocz + u_z * du0 + v_z * dv0
                    corners_ok = True
                    for sg_g in (-1.0, 1.0):
                        for sg_d in (-1.0, 1.0):
                            qx_ = pcx_ + g_x * (sg_g * pv_w * 0.5) + r_eff_x * (sg_d * d_half)
                            qz_ = pcz_ + g_z * (sg_g * pv_w * 0.5) + r_eff_z * (sg_d * d_half)
                            du_q = (qx_ - ocx) * u_x + (qz_ - ocz) * u_z
                            dv_q = (qx_ - ocx) * v_x + (qz_ - ocz) * v_z
                            if abs(du_q) > hu - 0.34 or abs(dv_q) > hv - 0.34:
                                corners_ok = False
                                break
                        if not corners_ok:
                            break
                    if not corners_ok:
                        continue
                    y_lo = deck_y + 0.30
                    y_hi = y_lo + rise
                    lo_l = (pcx_ - g_x * pv_w * 0.5 + r_eff_x * d_half, y_lo, pcz_ - g_z * pv_w * 0.5 + r_eff_z * d_half)
                    lo_r = (pcx_ + g_x * pv_w * 0.5 + r_eff_x * d_half, y_lo, pcz_ + g_z * pv_w * 0.5 + r_eff_z * d_half)
                    hi_r = (pcx_ + g_x * pv_w * 0.5 - r_eff_x * d_half, y_hi, pcz_ + g_z * pv_w * 0.5 - r_eff_z * d_half)
                    hi_l = (pcx_ - g_x * pv_w * 0.5 - r_eff_x * d_half, y_hi, pcz_ - g_z * pv_w * 0.5 - r_eff_z * d_half)
                    _quad_out(scene, [lo_l, lo_r, hi_r, hi_l], (r_eff_x * 0.45, 0.9, r_eff_z * 0.45), "SolarPanelDE", uv_scale=1.2)
                    row_ok += 1
                    placed_any = True
                if row_ok >= max(1, pv_n - 1):
                    rows_placed += 1
                    if rows_placed >= max_rows:
                        break
            if placed_any:
                pv_any = True
                break
    # 4b) Skylight strips + rooftop access hatch / doors (large flat roofs: EDEKA, Seniorenhaus, Stadtteilzentrum, Junghenn annex...)
    if area >= 125.0 and hu >= 2.5 and hv >= 2.2 and ((idx + pid) % 2 == 0 or area >= 200.0 or h_total <= 12.0):
        sl_hl, sl_hw2 = min(1.05, max(0.62, hu * 0.16)), 0.40
        for (cu, cv) in ((0.0, -0.34 * hv), (0.30 * hu, -0.30 * hv), (-0.32 * hu, 0.10 * hv)):
            fits = abs(cu) + sl_hl + 0.25 <= hu and abs(cv) + sl_hw2 + 0.25 <= hv
            if not fits:
                continue
            if any(abs(cu - sx) < sw + sl_hl + 0.15 and abs(cv - sz) < sd + sl_hw2 + 0.15 for sx, sz, sw, sd in used_slots):
                continue
            cx_s = ocx + u_x * cu + v_x * cv
            cz_s = ocz + u_z * cu + v_z * cv
            # low metal curb frame + glass strip (reads as crisp skylight from elevated/oblique views)
            o_box_oriented(cu, cv, sl_hl + 0.05, sl_hw2 + 0.05, deck_y - 0.02, deck_y + 0.085, "roof_metal_de")
            _quad_out(scene, [
                (cx_s - u_x * sl_hl - v_x * sl_hw2, deck_y + 0.092, cz_s - u_z * sl_hl - v_z * sl_hw2),
                (cx_s + u_x * sl_hl - v_x * sl_hw2, deck_y + 0.092, cz_s + u_z * sl_hl - v_z * sl_hw2),
                (cx_s + u_x * sl_hl + v_x * sl_hw2, deck_y + 0.092, cz_s + u_z * sl_hl + v_z * sl_hw2),
                (cx_s - u_x * sl_hl + v_x * sl_hw2, deck_y + 0.092, cz_s - u_z * sl_hl + v_z * sl_hw2),
            ], (0, 1, 0), "SkylightGlassDE", uv_scale=1.0, force_up=True)
            used_slots.append((cu, cv, sl_hl + 0.1, sl_hw2 + 0.1))
            break
        # secondary skylight strip parallel to first on very large roofs
        if area >= 480.0:
            for (cu, cv) in ((0.0, -0.34 * hv - 1.05), (0.0, 0.24 * hv)):
                if abs(cu) + sl_hl + 0.25 > hu or abs(cv) + sl_hw2 + 0.25 > hv:
                    continue
                if any(abs(cu - sx) < sw + sl_hl + 0.15 and abs(cv - sz) < sd + sl_hw2 + 0.15 for sx, sz, sw, sd in used_slots):
                    continue
                cx_s = ocx + u_x * cu + v_x * cv
                cz_s = ocz + u_z * cu + v_z * cv
                o_box_oriented(cu, cv, sl_hl + 0.05, sl_hw2 + 0.05, deck_y - 0.02, deck_y + 0.085, "roof_metal_de")
                _quad_out(scene, [
                    (cx_s - u_x * sl_hl - v_x * sl_hw2, deck_y + 0.092, cz_s - u_z * sl_hl - v_z * sl_hw2),
                    (cx_s + u_x * sl_hl - v_x * sl_hw2, deck_y + 0.092, cz_s + u_z * sl_hl - v_z * sl_hw2),
                    (cx_s + u_x * sl_hl + v_x * sl_hw2, deck_y + 0.092, cz_s + u_z * sl_hl + v_z * sl_hw2),
                    (cx_s - u_x * sl_hl + v_x * sl_hw2, deck_y + 0.092, cz_s - u_z * sl_hl + v_z * sl_hw2),
                ], (0, 1, 0), "SkylightGlassDE", uv_scale=1.0, force_up=True)
                used_slots.append((cu, cv, sl_hl + 0.1, sl_hw2 + 0.1))
                break
    if area >= 185.0 and hu >= 2.4 and hv >= 2.2 and ((area >= 225.0 and h_total >= 12.0) or area >= 450.0 or h_total >= 15.0):
        # Small concrete roof-access hatch / stair door penthouse
        hw_d, hd_d = 0.78, 0.66
        for (du_d, dv_d, s_face) in ((-(hu - hw_d - 0.45), (hv - hd_d - 0.45), 1.0),
                                      ((hu - hw_d - 0.45), -(hv - hd_d - 0.45), -1.0),
                                      (-(hu - hw_d - 0.45), -(hv - hd_d - 0.45), -1.0)):
            if abs(du_d) + hw_d + 0.25 > hu or abs(dv_d) + hd_d + 0.25 > hv:
                continue
            if any(abs(du_d - sx) < sw + hw_d + 0.15 and abs(dv_d - sz) < sd + hd_d + 0.15 for sx, sz, sw, sd in used_slots):
                continue
            o_box_oriented(du_d, dv_d, hw_d, hd_d, deck_y - 0.05, deck_y + 2.15, "concrete_conc")
            o_box_oriented(du_d, dv_d, hw_d + 0.14, hd_d + 0.14, deck_y + 2.15, deck_y + 2.32, "roof_metal_de")
            # dark metal access door on outward v face
            d_x = ocx + u_x * du_d + v_x * (dv_d + s_face * (hd_d + 0.02))
            d_z = ocz + u_z * du_d + v_z * (dv_d + s_face * (hd_d + 0.02))
            _quad_out(scene, [(d_x - u_x * 0.44, deck_y + 0.02, d_z - u_z * 0.44), (d_x + u_x * 0.44, deck_y + 0.02, d_z + u_z * 0.44),
                              (d_x + u_x * 0.44, deck_y + 1.92, d_z + u_z * 0.44), (d_x - u_x * 0.44, deck_y + 1.92, d_z - u_z * 0.44)],
                      (v_x * s_face, 0.0, v_z * s_face), "ShopBoxDarkDE", uv_scale=1.5)
            used_slots.append((du_d, dv_d, hw_d + 0.2, hd_d + 0.2))
            break
    # 4c) Rooftop solar-thermal collector + insulated hot-water tank on select mid-size flat roofs
    # Rule extended (Cycle 13): guarantees coverage on josephplatz, edeka_ost, goethe_sued + all major blocks
    _st_rule = (pv_any and 150.0 <= area <= 640.0 and 9.0 <= h_total <= 23.5 and hu >= 2.4 and hv >= 2.0 and (
        ((idx * 3 + pid) % 3 == 0) or
        ((pid == 12 and idx in (0,)) or (pid == 5 and idx in (1, 4)) or (pid == 8 and idx in (6, 8)))))
    if _st_rule:
        th_hl, th_hw = min(1.05, max(0.75, hu * 0.26)), 0.48
        placed_tank = False
        for (du_t, dv_t) in ((-(hu - th_hl - 0.45), -(hv - 0.95)), ((hu - th_hl - 0.45), -(hv - 0.95)),
                             (-(hu - 0.95), hv - 0.65), (-(hu - 0.95), -(hv - 0.65))):
            if abs(du_t) + th_hl + 0.20 > hu or abs(dv_t) + 0.60 + 0.20 > hv:
                continue
            if any(abs(du_t - sx) < sw + th_hl + 0.12 and abs(dv_t - sz) < sd + 0.60 + 0.12 for sx, sz, sw, sd in used_slots):
                continue
            tx_s = ocx + u_x * du_t + v_x * dv_t
            tz_s = ocz + u_z * du_t + v_z * dv_t
            # two tilted dark glazed solar-thermal collector panels beside the tank
            for k_t in (-1, 1):
                cx_t = tx_s - u_x * 0.68 + v_x * (k_t * (th_hw + 0.06))
                cz_t = tz_s - u_z * 0.68 + v_z * (k_t * (th_hw + 0.06))
                r_tx, r_tz = v_x, v_z
                if abs(r_tz) < 0.25:
                    r_tx, r_tz = u_x, u_z
                yl_t, yh_t = deck_y + 0.26, deck_y + 0.26 + 0.36
                l_lo = (cx_t - r_tx * th_hw * 0.5, yl_t, cz_t - r_tz * th_hw * 0.5)
                r_lo = (cx_t + r_tx * th_hw * 0.5, yl_t, cz_t + r_tz * th_hw * 0.5)
                r_hi = (cx_t + r_tx * th_hw * 0.5, yh_t, cz_t + r_tz * th_hw * 0.5)
                l_hi = (cx_t - r_tx * th_hw * 0.5, yh_t, cz_t - r_tz * th_hw * 0.5)
                # ensure slope rises toward -v (south-facing)
                _quad_out(scene, [l_lo, r_lo, r_hi, l_hi], (-v_x * 0.5, 0.8, -v_z * 0.5), "SolarThermalDE", uv_scale=1.2)
            # horizontal insulated cylindrical hot-water tank on two short steel cradles
            tank_r = 0.34
            tank_cy = deck_y + 0.62
            # tank axis along u (segment axis in world XZ via cylinder + 2 hemispherical-ish end boxes)
            _oriented_box_world2(scene, tx_s + u_x * 0.25, tz_s + u_z * 0.25, u_x, u_z, 0.72, 0.46, tank_cy - tank_r, tank_cy + tank_r, "WhiteFrameDE", skip_bottom=True)
            _oriented_box_world2(scene, tx_s + u_x * 0.25, tz_s + u_z * 0.25, u_x, u_z, 0.16, 0.12, tank_cy - tank_r - 0.02, deck_y + 0.05, "WroughtIronDE", skip_bottom=True)
            _oriented_box_world2(scene, tx_s + u_x * 0.25, tz_s + u_z * 0.25, u_x, u_z, 0.34, 0.12, tank_cy - tank_r - 0.02, deck_y + 0.05, "WroughtIronDE", skip_bottom=True)
            used_slots.append((du_t, dv_t, th_hl + 0.3, 0.75))
            placed_tank = True
            break
    # 5) Stainless TV / radio Yagi antenna masts on tall blocks + bulkhead
    masts = []
    if h_total >= 12.5 and area >= 110.0:
        mu = rng.uniform(-max(0.2, hu * 0.42), max(0.2, hu * 0.42))
        mv = rng.uniform(-max(0.2, hv * 0.42), max(0.2, hv * 0.42))
        masts.append((ocx + u_x * mu + v_x * mv, ocz + u_z * mu + v_z * mv, deck_y, 2.85 + (idx % 4) * 0.32))
    if has_bulk and used_slots:
        sx_b, sz_b = used_slots[0][0], used_slots[0][1]
        masts.append((ocx + u_x * sx_b + v_x * sz_b, ocz + u_z * sx_b + v_z * sz_b, deck_y + 2.63, 2.30))
    for mi, (mx, mz, my0, mh) in enumerate(masts):
        _cyl_w(scene, mx, mz, my0 - 0.10, my0 + mh, 0.022, "WroughtIronDE", segs=4, cap_top=True)
        for j, (dy, yaw_e, el) in enumerate(((mh - 0.18, 0.35 + mi * 0.5, 0.42), (mh - 0.50, 1.15 + mi * 0.4, 0.30))):
            ex, ez = math.cos(yaw_e), math.sin(yaw_e)
            _quad_out(scene, [(mx - ex * el, my0 + dy, mz - ez * el), (mx + ex * el, my0 + dy, mz + ez * el),
                              (mx + ex * el, my0 + dy + 0.022, mz + ez * el), (mx - ex * el, my0 + dy + 0.022, mz - ez * el)],
                      (0, 1, 0), "WroughtIronDE", uv_scale=1.0)
    # 6) Small-roof vent stack + brick chimney stub on compact flat roofs (skyline detail)
    # Cycle 13: also dress narrow garage/annex flat roofs (hv 1.6-2.5, area 62-140, no PV) with vent + roof hatch
    _bare_vent = (not pv_any) and hv >= 1.55 and hu >= 2.6 and area >= 62.0 and area < 150.0
    if _bare_vent and not ((area < 95.0) and ((idx + pid) % 2 == 0) and hu >= 1.6 and hv >= 1.4):
        # galvanized exhaust vent with rain cap on one end + low metal roof-access hatch with 2 concrete cleats
        vu_b, vv_b = (-(hu - 0.75)), 0.0
        vx_w = ocx + u_x * vu_b + v_x * vv_b
        vz_w = ocz + u_z * vu_b + v_z * vv_b
        _cyl_w(scene, vx_w, vz_w, deck_y - 0.06, deck_y + 0.92, 0.075, "GalvSteelDE", segs=4, cap_top=True)
        _cyl_w(scene, vx_w, vz_w, deck_y + 0.92, deck_y + 0.99, 0.145, "TubularSteelDE", segs=4, cap_top=True)
        hu_b, hv_b = (hu - 1.35), 0.0
        hx_w = ocx + u_x * hu_b + v_x * hv_b
        hz_w = ocz + u_z * hu_b + v_z * hv_b
        o_box_oriented(hu_b, hv_b, 0.46, 0.34, deck_y - 0.02, deck_y + 0.22, "roof_metal_de")
        # dark louvered side strips on hatch box
        o_box_oriented(hu_b, hv_b, 0.40, 0.36, deck_y + 0.06, deck_y + 0.17, "ShopBoxDarkDE")
        used_slots.append((hu_b, hv_b, 0.5, 0.4))
        # 2 more compact exhaust vents on long annex roofs (area >= 100)
        if area >= 100.0:
            for vc_u in (-(hu - 2.55), -(hu - 1.65)):
                if abs(vc_u) + 0.30 > hu:
                    continue
                vx_w = ocx + u_x * vc_u + v_x * 0.0
                vz_w = ocz + u_z * vc_u + v_z * 0.0
                _cyl_w(scene, vx_w, vz_w, deck_y - 0.06, deck_y + 0.80, 0.070, "GalvSteelDE", segs=4, cap_top=True)
                _cyl_w(scene, vx_w, vz_w, deck_y + 0.80, deck_y + 0.86, 0.13, "TubularSteelDE", segs=4, cap_top=True)
    if area < 95.0 and (not pv_any) and ((idx + pid) % 2 == 0) and hu >= 1.6 and hv >= 1.4:
        # single galvanized exhaust vent pipe with rain cap (alternating corner so skyline stays varied)
        vu = (-(hu - 0.62)) if ((idx + pid) % 2 == 0) else (hu - 0.62)
        vv = -(hv - 0.55)
        if not any(abs(vu - sx) < sw + 0.25 and abs(vv - sz) < sd + 0.25 for sx, sz, sw, sd in used_slots):
            vx_w = ocx + u_x * vu + v_x * vv
            vz_w = ocz + u_z * vu + v_z * vv
            _cyl_w(scene, vx_w, vz_w, deck_y - 0.06, deck_y + 0.78, 0.085, "GalvSteelDE", segs=4, cap_top=True)
            _cyl_w(scene, vx_w, vz_w, deck_y + 0.78, deck_y + 0.84, 0.155, "TubularSteelDE", segs=4, cap_top=True)
            used_slots.append((vu, vv, 0.2, 0.2))
        # one compact brick chimney stack with slim overhanging brick cap course
        cu_c, cv_c = ((hu - 0.55) if (hu >= 1.9) else 0.0), (-(hv - 0.50) if (hv >= 1.8) else 0.0)
        if not any(abs(cu_c - sx) < sw + 0.36 and abs(cv_c - sz) < sd + 0.36 for sx, sz, sw, sd in used_slots):
            o_box_oriented(cu_c, cv_c, 0.26, 0.24, deck_y - 0.08, deck_y + 0.92, "brick_red_de")
            o_box_oriented(cu_c, cv_c, 0.30, 0.28, deck_y + 0.92, deck_y + 0.99, "brick_red_de")


def _add_dormers(scene, bh, roof, corners, n_dorm=2):
    """Small dormer boxes with window quads + tiny gable cap on primary roof slope."""
    if roof not in ("gable", "hip"):
        return
    xs = [p[0] for p in corners]
    zs = [p[1] for p in corners]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    # roof geometry: ridge along longest edge direction
    fr0 = bh.faces["0"]
    fr1 = bh.faces["1"]
    L0, L1 = float(fr0["L"]), float(fr1["L"])
    if L0 >= L1:
        fr_long, fr_side = fr0, fr1
        span = L1
    else:
        fr_long, fr_side = fr1, fr0
        span = L0
    if span < 6.0:
        return
    ux, uz = fr_long["ux"], fr_long["uz"]
    nx, nz = fr_long["nx"], fr_long["nz"]  # across roof slope direction (pointing outward)
    L = float(fr_long["L"])
    # pick the sunlit/street facing slope: the side whose outward normal faces corridor/road -> use fr_long normal direction side
    eave = bh.eave_y
    rh = bh.roof_h
    if rh < 0.8:
        return
    # points along facade edge p0 -> p1 on chosen slope
    p0x, p0z = fr_long["p0"]
    for k in range(n_dorm):
        t = (k + 0.5) / n_dorm
        u = L * (0.18 + 0.64 * t)
        # position on roof slope: inward from eave along -n_out
        out_d = span * 0.26
        wx = p0x + ux * u - nx * out_d
        wz = p0z + uz * u - nz * out_d
        d_front = max(0.4, out_d - 0.95)
        y_roof_front = eave - 0.08 + (rh + 0.08) * ((d_front + 0.32) / (0.5 * span + 0.32))
        yb = max(eave + rh * 0.10, y_roof_front - 0.10)
        yt = min(yb + 1.50, eave + rh - 0.25)
        if yt - yb < 0.85:
            continue
        # dormer front box aligned with facade (ux,uz)
        half_w = 1.05
        _oriented_box_world2(scene, wx, wz, ux, uz, half_w, 0.95, yb - 0.35, yt + 0.35,
                             bh.wall_mat if ("plaster" in bh.wall_mat.lower() or "brick" in bh.wall_mat) else "concrete_conc",
                             skip_bottom=True)
        # dormer window on outward face (normal nx,nz)
        fx = wx + nx * 0.98
        fz = wz + nz * 0.98
        # quad corners slightly proud
        q0 = (fx - ux * half_w * 0.72 - nx * 0.03, fz - uz * half_w * 0.72 - nz * 0.03)
        q1 = (fx + ux * half_w * 0.72 - nx * 0.03, fz + uz * half_w * 0.72 - nz * 0.03)
        y0, y1 = yb + 0.18, yt - 0.08
        scene.mesh.add_quad_auto_uv(
            scene.to_local(q0[0], y0, q0[1]), scene.to_local(q1[0], y0, q1[1]),
            scene.to_local(q1[0], y1, q1[1]), scene.to_local(q0[0], y1, q0[1]),
            "THA7WindowAtlasDE", uv_scale=1.4)
        scene.mesh.add_quad_auto_uv(
            scene.to_local(q0[0] - nx * 0.02, y0 - 0.08, q0[1] - nz * 0.02),
            scene.to_local(q1[0] - nx * 0.02, y0 - 0.08, q1[1] - nz * 0.02),
            scene.to_local(q1[0], y1 + 0.08, q1[1]), scene.to_local(q0[0], y1 + 0.08, q0[1]),
            "WhiteFrameDE", uv_scale=1.4)
        # tiny dormer gable cap (doubleSided roof_mat -> single face each)
        apex = (wx - nx * 0.55, yt + 0.92, wz - nz * 0.55)
        c0 = (wx + nx * 0.98 - ux * (half_w + 0.12), yt + 0.35, wz + nz * 0.98 - uz * (half_w + 0.12))
        c1 = (wx + nx * 0.98 + ux * (half_w + 0.12), yt + 0.35, wz + nz * 0.98 + uz * (half_w + 0.12))
        scene.mesh.add_tri_world(scene.to_local(*c0), scene.to_local(*c1), scene.to_local(*apex),
                                 bh.roof_mat)
        # two little slope quads from front cap back to roof ridge direction
        bk0 = (wx - nx * 0.95 - ux * (half_w + 0.12), yt + 0.55, wz - nz * 0.95 - uz * (half_w + 0.12))
        bk1 = (wx - nx * 0.95 + ux * (half_w + 0.12), yt + 0.55, wz - nz * 0.95 + uz * (half_w + 0.12))
        apex_b = (wx - nx * 0.95, yt + 0.92, wz - nz * 0.95)
        scene.mesh.add_tri_world(scene.to_local(*c0), scene.to_local(*apex),
                                 scene.to_local(*bk0), bh.roof_mat)
        scene.mesh.add_tri_world(scene.to_local(*apex), scene.to_local(*c1),
                                 scene.to_local(*bk1), bh.roof_mat)
        scene.mesh.add_tri_world(scene.to_local(*apex), scene.to_local(*apex_b),
                                 scene.to_local(*bk0), bh.roof_mat)
        scene.mesh.add_tri_world(scene.to_local(*apex_b), scene.to_local(*apex),
                                 scene.to_local(*bk1), bh.roof_mat)


def _facade_band_clear(scene, fr, u0, u1, d_max, step=1.2):
    """True if a facade band from out_d 0.04..d_max across u0..u1 stays strictly off GM_ASPHALT."""
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    nu = max(2, int(math.ceil((u1 - u0) / step)) + 1)
    for i in range(nu):
        u = u0 + (u1 - u0) * i / (nu - 1)
        for d in (0.04, d_max * 0.55, d_max):
            if scene.is_asphalt(p0x + ux * u + nx * d, p0z + uz * u + nz * d):
                return False
    return True


def _emit_cheap_window(scene, bh, fk, bay_u, fl_y, win_w, win_h, frame_mat):
    """Low-tri balcony door/window: single glass quad + thin white frame border quads."""
    fr = bh.faces[fk]
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return scene.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    u0, u1 = bay_u - win_w * 0.5, bay_u + win_w * 0.5
    y0, y1 = fl_y - win_h * 0.5, fl_y + win_h * 0.5
    # outer frame quad + glass quad only (2 quads per window)
    scene.mesh.add_quad_auto_uv(
        pt_l(u0 - 0.08, y0 - 0.06, 0.028), pt_l(u1 + 0.08, y0 - 0.06, 0.028),
        pt_l(u1 + 0.08, y1 + 0.06, 0.028), pt_l(u0 - 0.08, y1 + 0.06, 0.028),
        frame_mat, uv_scale=2.0)
    scene.mesh.add_quad_auto_uv(
        pt_l(u0, y0, 0.046), pt_l(u1, y0, 0.046),
        pt_l(u1, y1, 0.046), pt_l(u0, y1, 0.046),
        "THA7WindowAtlasDE", uv_scale=1.6)


def _add_building(scene, b, corners, idx, pid, dense=False, shop_budget=None):
    wall_mat, roof, roof_mat, sign, has_shop, is_church_flag, dorm = _style_for(b, idx, pid)
    if is_church_flag:
        return None
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners, BBOX, margin_m=0.8)
    if corners is None:
        return None
    for _ in range(8):
        xs_ = [p[0] for p in corners]
        zs_ = [p[1] for p in corners]
        ccx, ccz = 0.5 * (min(xs_) + max(xs_)), 0.5 * (min(zs_) + max(zs_))
        cwx, cwz = max(xs_) - min(xs_), max(zs_) - min(zs_)
        hit = False
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                if scene.is_asphalt(ccx + su * cwx, ccz + sv * cwz):
                    hit = True
                    break
            if hit:
                break
        if not hit:
            break
        corners = [(ccx + (p[0] - ccx) * 0.92, ccz + (p[1] - ccz) * 0.92) for p in corners]
        corners = kbk.shrink_rect_clear_of_asphalt(scene, corners, BBOX, margin_m=0.5)
        if corners is None:
            return None

    h_total = float(b.get("height_m") or 8.0)
    area = float(b.get("area_m2") or 0.0)
    roof_allow = 2.6 if roof in ("gable", "hip") else 0.55
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))

    bname = "b_%03d" % idx
    bh = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=bname)

    faces = [str(i) for i in range(bh.n_edges)]
    longest = max(faces, key=lambda fk: float(bh.faces[fk]["L"]))
    is_plaster = "plaster" in wall_mat.lower()
    frame_mat = "WhiteFrameDE" if (is_plaster or "brick" in wall_mat) else "DarkMetalFrameDE"
    is_res = is_plaster or ("brick" in wall_mat)
    btype = str(b.get("building_type") or "").lower()

    # ---- Window density: 4-6 bays primary (street facades), 2-3 side, 1-2 rear ----
    compact_only = (btype in ("garages", "garage", "shed", "industrial") or wall_mat == "concrete_conc")
    max_fl_win = 4 if dense else 5
    do_shop = bool(has_shop) and is_res and floors >= 1
    if do_shop and shop_budget is not None and shop_budget[0] >= shop_budget[1] and "EDEKA" not in sign and "ARAL" not in sign and "ESSO" not in sign and "UNI" not in sign and "STADTTEIL" not in sign:
        do_shop = False

    balc_done = False
    for fk in faces:
        L = float(bh.faces[fk]["L"])
        if L < 4.0 or area < 32.0:
            continue
        is_prim = (fk == longest)
        if compact_only:
            bays = max(1, min(2, int(round(L / 5.5))))
        elif is_prim:
            if dense:
                bays = max(4, min(6, int(round(L / 2.9))))
            else:
                bays = max(4, min(6, int(round(L / 3.15))))
        else:
            if dense:
                bays = max(2, min(3, int(round(L / 5.0))))
            else:
                bays = max(2, min(3, int(round(L / 5.2)))) if L >= 8.0 else max(1, min(2, int(round(L / 5.2))))
        did_shop = False
        blade_done = False
        if is_prim and do_shop and L >= 6.4 and floors >= 1 and _facade_band_clear(scene, bh.faces[fk], 0.1, L - 0.1, 1.12):
            awn_mat = ["ShopAwningRedDE", "ShopAwningBlueDE", "ShopAwningGreenDE"][(idx + pid) % 3]
            sign_tex = None
            if sign:
                sign_tex = sign if sign in _SIGN_CELLS else "Unouno"
            _add_shop_awning(scene, bh, fk, sign_tex=sign_tex, color_mat=awn_mat,
                             height=min(floor_h + 0.25, 3.45))
            did_shop = True
            # Projecting 3D blade sign on street-level shopfronts (named POIs always priority)
            y_bl = float(bh.faces[fk]["y_base"]) + min(floor_h + 0.25, 3.45) - 0.06
            is_named_poi = sign_tex in ("Unouno", "Jackman's", "Phet Thai", "Reisebüro Klass", "Stefan Kantor KFZ", "Bäckerei Streiter", "Backhaus Streiter", "Weser Späti", "Kiosk am Weser", "Apotheke", "Salon Cagla", "Copywelt")
            if sign_tex and (is_named_poi or (idx + pid) % 2 == 0 or (idx + pid) % 3 == 1):
                blade_done = _add_blade_sign(scene, bh, fk, sign_tex, y_bl, u_pref_frac=0.24,
                                             _cap=_BLADE_CAP.get(pid), force=is_named_poi)
            if shop_budget is not None and sign not in ("EDEKA", "EDEKA GETRAENKE", "ARAL", "ESSO", "UNI AUTOMOBILE", "STADTTEILZENTRUM", "STADTTEILBUERO"):
                shop_budget[0] += 1
        elif sign and (sign in ("Unouno", "Jackman's", "Phet Thai", "Reisebüro Klass", "Stefan Kantor KFZ", "Bäckerei Streiter", "Backhaus Streiter", "Salon Cagla", "Copywelt", "Weser Späti", "Kiosk am Weser", "Apotheke")) and not blade_done:
            # Fallback blade sign on secondary face of named POIs that didn't get a primary shopfront
            y_bl = float(bh.faces[fk]["y_base"]) + min(floor_h + 0.25, 3.45) - 0.06
            blade_done = _add_blade_sign(scene, bh, fk, sign, y_bl, u_pref_frac=0.25,
                                         _cap=_BLADE_CAP.get(pid), force=True)

        # Balconies on primary face (corridor-facing blocks & regular parity; allowed above shopfronts too)
        skip_cells = set()
        want_balc = (
            is_prim and floors >= 2 and L >= 6.6 and area >= 85.0 and h_total >= 10.2
            and not compact_only
            and ((idx + pid) % 2 == 0 or _near_corridor(cx_b if False else float(b.get("cx") or 0.0), float(b.get("cz") or 0.0), 18.0))
            and _facade_band_clear(scene, bh.faces[fk], 0.4, L - 0.4, 1.25)
        )
        if want_balc:
            nb_cols = 2 if (L >= 14.5 and (idx + pid) % 3 == 0) else 1
            _add_light_balconies(scene, bh, fk, min(floors, 4), floor_h, frame_mat=frame_mat,
                                 n_cols=nb_cols)
            balc_done = True

        _emit_windows_ex(
            scene, bh, fk,
            floors=min(floors, max_fl_win) if not (do_shop or did_shop) else max(1, min(floors, max_fl_win + 1)),
            bays=bays, with_shop_ground=did_shop, frame_mat=frame_mat,
            skip_cells=skip_cells, fine=is_prim,
        )
        # Side/rear ground-floor service doors (small dark door with frame) on non-shop secondary faces
        if (not is_prim) and L >= 7.5 and area >= 70.0 and (idx + int(fk)) % 4 == 0 and floors >= 1:
            fr = bh.faces[fk]
            du = fr["L"] * 0.5
            p0x, p0z = fr["p0"]
            ux, uz = fr["ux"], fr["uz"]
            nx, nz = fr["nx"], fr["nz"]
            yb = float(fr["y_base"])
            hw = 0.55
            def ptl(u, y, od):
                return scene.to_local(p0x + ux * u + nx * od, y, p0z + uz * u + nz * od)
            scene.mesh.add_quad_auto_uv(ptl(du - hw - 0.1, yb, 0.03), ptl(du + hw + 0.1, yb, 0.03),
                                        ptl(du + hw + 0.1, yb + 2.35, 0.03), ptl(du - hw - 0.1, yb + 2.35, 0.03),
                                        "WhiteFrameDE" if frame_mat.startswith("White") else "DarkMetalFrameDE",
                                        uv_scale=2.0)
            scene.mesh.add_quad_auto_uv(ptl(du - hw, yb, 0.05), ptl(du + hw, yb, 0.05),
                                        ptl(du + hw, yb + 2.15, 0.05), ptl(du - hw, yb + 2.15, 0.05),
                                        "plinth_dark_de", uv_scale=2.0)

    # ---- Roof details ----
    # Use true footprint bbox center (matched b cx/cz can be offset for merged multi-part polygons)
    cxs_ = [float(p[0]) for p in corners]
    czs_ = [float(p[1]) for p in corners]
    cx = 0.5 * (min(cxs_) + max(cxs_))
    cz = 0.5 * (min(czs_) + max(czs_))
    half_x = max(1.2, 0.5 * (max(cxs_) - min(cxs_)))
    half_z = max(1.2, 0.5 * (max(czs_) - min(czs_)))
    eave_y = bh.eave_y
    roof_h = bh.roof_h
    if roof == "flat":
        if area >= 62.0:
            _add_rooftop_life(scene, bh, corners, wall_mat, roof_mat, h_total, area, idx, pid, cx, cz)
    else:
        # chimney + roof vent stacks
        if area >= 70.0 and roof_h > 0.5:
            c_hw = min(0.42, max(0.15, min(half_x, half_z) - 0.45))
            p0 = scene.to_local(cx - c_hw, eave_y + roof_h * 0.20, cz - c_hw)
            p1 = scene.to_local(cx + c_hw, eave_y + roof_h + 0.85, cz + c_hw)
            scene.mesh.add_box_world(p0, p1, "brick_red_de", skip_bottom=True)
            if area >= 260.0:
                ox2 = min(1.9, max(0.2, half_x - 0.65))
                oz2 = min(1.9, max(0.2, half_z - 0.65))
                p0 = scene.to_local(cx + ox2, eave_y + roof_h * 0.12, cz - oz2)
                p1 = scene.to_local(cx + ox2 + 0.65, eave_y + roof_h + 0.55, cz - oz2 + 0.65)
                scene.mesh.add_box_world(p0, p1, "brick_red_de", skip_bottom=True)
        # dormers on pitched roofs
        if dorm and not compact_only and area >= 130.0 and h_total >= 10.0:
            nd = 2 if area < 420.0 else 3
            _add_dormers(scene, bh, roof, corners, n_dorm=nd)
        # skylight strips on large pitched/gable halls (Junghenn-Halle, school/retail halls)
        if area >= 380.0 and roof_h >= 1.8 and btype in ("sports_hall", "retail", "industrial", "school", "public"):
            fr0 = bh.faces["0"]; fr1 = bh.faces["1"]
            fr_slope = fr0 if float(fr0["L"]) >= float(fr1["L"]) else fr1
            ux_s, uz_s = fr_slope["ux"], fr_slope["uz"]
            nx_s, nz_s = fr_slope["nx"], fr_slope["nz"]
            Lsl = float(fr_slope["L"]); p0s = fr_slope["p0"]
            n_st = 3 if area >= 600.0 else 2
            for k in range(n_st):
                u_s = Lsl * (0.24 + 0.52 * k / max(1, n_st - 1))
                d_s = min(half_x, half_z) * 0.42
                wx_s = p0s[0] + ux_s * u_s - nx_s * d_s
                wz_s = p0s[1] + uz_s * u_s - nz_s * d_s
                y_s = eave_y + roof_h * (0.5 - 0.5 * (d_s / max(0.6, min(half_x, half_z)))) + 0.06
                y_s = min(eave_y + roof_h * 0.86, max(eave_y + roof_h * 0.35, y_s))
                hl_s, hw_s = 0.95, 0.42
                # small frame skirt + glass strip lying on the roof slope
                _quad_out(scene, [
                    (wx_s - ux_s * (hl_s + 0.08) - nx_s * (hw_s + 0.08), y_s - 0.01, wz_s - uz_s * (hl_s + 0.08) - nz_s * (hw_s + 0.08)),
                    (wx_s + ux_s * (hl_s + 0.08) - nx_s * (hw_s + 0.08), y_s - 0.01, wz_s + uz_s * (hl_s + 0.08) - nz_s * (hw_s + 0.08)),
                    (wx_s + ux_s * (hl_s + 0.08) + nx_s * (hw_s + 0.08), y_s - 0.01, wz_s + uz_s * (hl_s + 0.08) + nz_s * (hw_s + 0.08)),
                    (wx_s - ux_s * (hl_s + 0.08) + nx_s * (hw_s + 0.08), y_s - 0.01, wz_s - uz_s * (hl_s + 0.08) + nz_s * (hw_s + 0.08)),
                ], (nx_s, 0.7, nz_s), "roof_metal_de", uv_scale=1.5)
                _quad_out(scene, [
                    (wx_s - ux_s * hl_s - nx_s * hw_s, y_s + 0.018, wz_s - uz_s * hl_s - nz_s * hw_s),
                    (wx_s + ux_s * hl_s - nx_s * hw_s, y_s + 0.018, wz_s + uz_s * hl_s - nz_s * hw_s),
                    (wx_s + ux_s * hl_s + nx_s * hw_s, y_s + 0.018, wz_s + uz_s * hl_s + nz_s * hw_s),
                    (wx_s - ux_s * hl_s + nx_s * hw_s, y_s + 0.018, wz_s - uz_s * hl_s + nz_s * hw_s),
                ], (nx_s, 0.7, nz_s), "SkylightGlassDE", uv_scale=1.0)
    return bh


# ---------------------------------------------------------------------------
# Bespoke churches
# ---------------------------------------------------------------------------
def _shrink_for_church(scene, corners):
    cur = list(corners)
    xs = [p[0] for p in cur]
    zs = [p[1] for p in cur]
    cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
    for sc in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80):
        cand = [(cx + (p[0] - cx) * sc, cz + (p[1] - cz) * sc) for p in cur]
        ok = True
        for i in range(4):
            x0, z0 = cand[i]
            x1, z1 = cand[(i + 1) % 4]
            for t in (0.0, 0.25, 0.5, 0.75):
                px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                if scene.is_asphalt(px, pz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return cand
    return None


def _face_rect(corners):
    xs = [p[0] for p in corners]
    zs = [p[1] for p in corners]
    cx, cz = sum(xs) / 4.0, sum(zs) / 4.0
    # long axis = corners[0]->corners[1]
    dx, dz = corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]
    L0 = math.hypot(dx, dz)
    ux, uz = dx / L0, dz / L0
    vx, vz = -uz, ux
    proj_u = [(p[0] - cx) * ux + (p[1] - cz) * uz for p in corners]
    proj_v = [(p[0] - cx) * vx + (p[1] - cz) * vz for p in corners]
    Lu = max(proj_u) - min(proj_u)
    Lv = max(proj_v) - min(proj_v)
    if Lv > Lu:
        ux, uz, vx, vz = vx, vz, -ux, -uz
        proj_u, proj_v = proj_v, proj_u
        Lu, Lv = Lv, Lu
    return cx, cz, ux, uz, vx, vz, Lu, Lv


def _stained_window(scene, wx, wz, ux, uz, nx, nz, y0, w, h, mat, frame_mat="stone_wall_de", arch=True, segs=4):
    """Arched or rectangular stained-glass window proud of a wall plane."""
    hw = w * 0.5
    def p(u, y, od):
        return scene.to_local(wx + ux * u + nx * od, y, wz + uz * u + nz * od)
    # outer stone frame
    scene.mesh.add_quad_auto_uv(p(-hw - 0.16, y0 - 0.12, 0.05), p(hw + 0.16, y0 - 0.12, 0.05),
                                p(hw + 0.16, y0 + h + 0.22, 0.05), p(-hw - 0.16, y0 + h + 0.22, 0.05),
                                frame_mat, uv_scale=2.0)
    # glass body
    scene.mesh.add_quad_auto_uv(p(-hw, y0, 0.08), p(hw, y0, 0.08),
                                p(hw, y0 + h, 0.08), p(-hw, y0 + h, 0.08),
                                mat, uv_scale=1.5)
    if arch:
        apex_y = y0 + h + hw * 0.95
        apex = p(0.0, apex_y, 0.08)
        # arch fan (segs segments; default 4, 3 on budget-tight Bruederkirche)
        prev = p(-hw, y0 + h, 0.08)
        for i in range(1, segs + 1):
            a = math.pi * (1.0 - i / segs)
            uu = math.cos(a) * hw
            yy = y0 + h + math.sin(a) * hw * 0.95
            cur_p = p(uu, yy, 0.08)
            scene.mesh.add_tri_world(prev, cur_p, apex, mat)
            # frame arch tick
            prev = cur_p
        # stone arch surround thin band
        prev_o, prev_i = p(-hw - 0.15, y0 + h, 0.055), p(-hw, y0 + h, 0.075)
        for i in range(1, segs + 1):
            a = math.pi * (1.0 - i / segs)
            uo = math.cos(a) * (hw + 0.15)
            ui = math.cos(a) * hw
            yo = y0 + h + math.sin(a) * (hw + 0.15) * 0.95
            yi = y0 + h + math.sin(a) * hw * 0.95
            po = p(uo, yo, 0.055)
            pi_ = p(ui, yi, 0.075)
            scene.mesh.add_quad_auto_uv(prev_o, po, pi_, prev_i, frame_mat, uv_scale=2.0)
            prev_o, prev_i = po, pi_
        # stone sill
        scene.mesh.add_quad_auto_uv(p(-hw - 0.2, y0 - 0.14, 0.06), p(hw + 0.2, y0 - 0.14, 0.06),
                                    p(hw + 0.2, y0 - 0.14, 0.28), p(-hw - 0.2, y0 - 0.14, 0.28),
                                    frame_mat, uv_scale=2.0, force_up=True)
    # vertical stone mullion divider
    scene.mesh.add_quad_auto_uv(p(-0.045, y0, 0.095), p(0.045, y0, 0.095),
                                p(0.045, y0 + h, 0.095), p(-0.045, y0 + h, 0.095),
                                frame_mat, uv_scale=2.0)


def _build_tower(scene, tx, tz, yaw_rad, base_w, base_h, spire_h, gmin,
                 wall_mat="stone_wall_de", spire_mat="roof_slate_de", belfry_h=3.0, with_clock=True):
    """Bespoke grounded church bell tower with belfry louvers, clock faces, copper/slate spire + gold cross."""
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    vx, vz = -uz, ux
    hw = base_w * 0.5
    gy = gmin
    # shaft from buried -1.8 to base_h
    _oriented_box_world2(scene, tx, tz, ux, uz, hw, hw, gy - 1.8, gy + base_h, wall_mat, skip_bottom=True)
    # corner piers / buttresses
    for sl in (-1, 1):
        for sw in (-1, 1):
            px = tx + ux * (hw * sl) + vx * (hw * sw)
            pz = tz + uz * (hw * sl) + vz * (hw * sw)
            _oriented_box_world2(scene, px, pz, ux, uz, 0.42, 0.42, gy - 0.6, gy + base_h + 0.5,
                                 wall_mat, skip_bottom=True)
    # belfry shaft (narrower)
    by0 = gy + base_h
    by1 = by0 + belfry_h
    bw = hw * 0.88
    _oriented_box_world2(scene, tx, tz, ux, uz, bw, bw, by0, by1, wall_mat, skip_bottom=True)
    # dark louver bands + clock faces on 4 sides
    for k in range(4):
        ang = k * math.pi * 0.5
        nx0, nz0 = ux * math.cos(ang) + vx * math.sin(ang), uz * math.cos(ang) + vx * 0.0
        # compute face normal properly using rotation in XZ
        ca, sa = math.cos(ang), math.sin(ang)
        fnx = ux * ca - uz * sa
        fnz = uz * ca + ux * sa
        fx = tx + fnx * (bw + 0.02)
        fz = tz + fnz * (bw + 0.02)
        txv = -fnz
        tzv = fnx
        # louver dark panel: two stacked dark quads
        lw = bw * 0.58
        ly0 = by0 + 0.35
        ly1 = by1 - 0.55
        scene.mesh.add_quad_auto_uv(
            scene.to_local(fx - txv * lw, ly0, fz - tzv * lw),
            scene.to_local(fx + txv * lw, ly0, fz + tzv * lw),
            scene.to_local(fx + txv * lw, ly1, fz + tzv * lw),
            scene.to_local(fx - txv * lw, ly1, fz - tzv * lw),
            "ShopBoxDarkDE", uv_scale=1.6)
        # louver slats
        for si in range(2):
            sy = ly0 + (ly1 - ly0) * (si + 0.5) / 2.0
            scene.mesh.add_quad_auto_uv(
                scene.to_local(fx - txv * lw + fnx * 0.02, sy - 0.03, fz - tzv * lw + fnz * 0.02),
                scene.to_local(fx + txv * lw + fnx * 0.02, sy - 0.03, fz + tzv * lw + fnz * 0.02),
                scene.to_local(fx + txv * lw + fnx * 0.02, sy + 0.03, fz + tzv * lw + fnz * 0.02),
                scene.to_local(fx - txv * lw + fnx * 0.02, sy + 0.03, fz - tzv * lw + fnz * 0.02),
                "plinth_dark_de", uv_scale=1.5)
        # crisp clock: dark outer rim ring + gilded rim accent + enlarged roman-numeral dial + dark 10:10 hands
        if not with_clock:
            continue
        cy = gy + base_h - 1.15
        fwc = hw + 0.025
        bcx = tx + fnx * fwc
        bcz = tz + fnz * fwc
        outv = (fnx, 0.0, fnz)

        def cw(t, y, od):
            return (bcx + txv * t + fnx * od, cy + y, bcz + tzv * t + fnz * od)

        def ctri(p0, p1, p2, od, mat):
            wls = [scene.to_local(p[0], p[1], p[2]) for p in (cw(p0[0], p0[1], od), cw(p1[0], p1[1], od), cw(p2[0], p2[1], od))]
            e1 = (wls[1][0] - wls[0][0], wls[1][1] - wls[0][1], wls[1][2] - wls[0][2])
            e2 = (wls[2][0] - wls[0][0], wls[2][1] - wls[0][1], wls[2][2] - wls[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            olx, oly = fnx, -fnz
            if nx_ * olx + ny_ * oly < 0.0:
                wls = [wls[0], wls[2], wls[1]]
            scene.mesh.add_tri_world(wls[0], wls[1], wls[2], mat,
                                     uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)

        # dark outer rim ring + gilded outer accent band + enlarged dial
        slim_tower = (base_w < 3.20)
        nseg = 8 if slim_tower else 16
        if slim_tower:
            r_rim_o, r_rim_i, r_dial = 0.78, 0.60, 0.615
        else:
            r_rim_o, r_rim_i, r_dial = 1.06, 0.84, 0.855
        for si in range(nseg):
            a0 = 2.0 * math.pi * si / nseg
            a1 = 2.0 * math.pi * (si + 1) / nseg
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            _quad_out(scene,
                      [cw(r_rim_i * c0, r_rim_i * s0, 0.062), cw(r_rim_o * c0, r_rim_o * s0, 0.062),
                       cw(r_rim_o * c1, r_rim_o * s1, 0.062), cw(r_rim_i * c1, r_rim_i * s1, 0.062)],
                      outv, "ClockRimDarkDE", uv_scale=2.0)
            if not slim_tower:
                # subtle gilded outer rim accent ring framing the slate bezel
                r_g_o, r_g_i = 1.13, 1.06
                _quad_out(scene,
                          [cw(r_g_i * c0, r_g_i * s0, 0.056), cw(r_g_o * c0, r_g_o * s0, 0.056),
                           cw(r_g_o * c1, r_g_o * s1, 0.056), cw(r_g_i * c1, r_g_i * s1, 0.056)],
                          outv, "GoldCrossDE", uv_scale=2.0)
                # inner slim gilded bezel ring between slate rim and dial
                r_gi_o, r_gi_i = 0.84, 0.805
                _quad_out(scene,
                          [cw(r_gi_i * c0, r_gi_i * s0, 0.068), cw(r_gi_o * c0, r_gi_o * s0, 0.068),
                           cw(r_gi_o * c1, r_gi_o * s1, 0.068), cw(r_gi_i * c1, r_gi_i * s1, 0.068)],
                          outv, "GoldCrossDE", uv_scale=2.0)
        if not slim_tower:
            # subtle LimestoneTrimDE gothic label / hood above clock face
            _box_w(scene, bcx + fnx * 0.04, bcz + fnz * 0.04, txv, tzv, 1.06, 0.085,
                   cy + 1.13, cy + 1.27, "LimestoneTrimDE", skip_bottom=False)
        # Roman-numeral clock dial texture on a crisp polygon disc tucked behind the rim ring
        # (+t is viewer's left; u = 0.5 - 0.5*(t/r) maps +t to left edge, +y to top so numerals are never mirrored)
        dial_mat = "ShopSign_ks052_clockface"
        nseg_d = 8 if slim_tower else 16
        dial_pts = []
        for si in range(nseg_d):
            ang_d = 2.0 * math.pi * si / nseg_d
            ct_, sy_ = math.cos(ang_d), math.sin(ang_d)
            dial_pts.append((r_dial * ct_, r_dial * sy_, 0.5 - 0.5 * ct_, 0.5 + 0.5 * sy_))

        def dial_tri(p0w, p1w, p2w, uv0, uv1, uv2, od):
            wls = [scene.to_local(*p) for p in (cw(p0w[0], p0w[1], od), cw(p1w[0], p1w[1], od), cw(p2w[0], p2w[1], od))]
            e1 = (wls[1][0] - wls[0][0], wls[1][1] - wls[0][1], wls[1][2] - wls[0][2])
            e2 = (wls[2][0] - wls[0][0], wls[2][1] - wls[0][1], wls[2][2] - wls[0][2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            olx, oly = fnx, -fnz
            if nx_ * olx + ny_ * oly >= 0.0:
                scene.mesh.add_tri_world(wls[0], wls[1], wls[2], dial_mat, uvs=[uv0, uv1, uv2], smooth=False)
            else:
                scene.mesh.add_tri_world(wls[0], wls[2], wls[1], dial_mat, uvs=[uv0, uv2, uv1], smooth=False)

        c_w = (0.0, 0.0)
        for si in range(nseg_d):
            a_pt = dial_pts[si]
            b_pt = dial_pts[(si + 1) % nseg_d]
            dial_tri(c_w, (a_pt[0], a_pt[1]), (b_pt[0], b_pt[1]),
                     (0.5, 0.5), (a_pt[2], a_pt[3]), (b_pt[2], b_pt[3]), 0.050)
        # dark hands (10:10 pose): hour toward 10 o'clock, minute toward 2 o'clock
        def hand(angle_deg, length, hw_h, od):
            ang = math.radians(angle_deg)
            dt_, dy_ = math.sin(ang), math.cos(ang)
            pp_, py_ = math.cos(ang), -math.sin(ang)
            tail = 0.10
            _quad_out(scene,
                      [cw(-dt_ * tail - pp_ * hw_h, -dy_ * tail - py_ * hw_h, od),
                       cw(dt_ * length - pp_ * hw_h * 0.72, dy_ * length - py_ * hw_h * 0.72, od),
                       cw(dt_ * length + pp_ * hw_h * 0.72, dy_ * length + py_ * hw_h * 0.72, od),
                       cw(-dt_ * tail + pp_ * hw_h, -dy_ * tail + py_ * hw_h, od)],
                      outv, "ClockRimDarkDE", uv_scale=2.0)

        hand(300.0, 0.43, 0.058, 0.074)   # hour hand
        hand(58.0, 0.63, 0.042, 0.080)    # minute hand
        # gilded centre boss
        for si in range(8):
            a0 = 2.0 * math.pi * si / 8.0
            a1 = 2.0 * math.pi * (si + 1) / 8.0
            ctri((0.0, 0.0), (0.095 * math.cos(a0), 0.095 * math.sin(a0)),
                 (0.095 * math.cos(a1), 0.095 * math.sin(a1)), 0.086, "GoldCrossDE")
    # belfry cornice band
    _oriented_box_world2(scene, tx, tz, ux, uz, bw + 0.28, bw + 0.28, by1 - 0.02, by1 + 0.32,
                         "roof_slate_de", skip_bottom=True)
    pe = by1 + 0.32
    if base_w >= 3.4:
        # ---- Sankt Bonifatius: taller crisp octagonal belfry lantern stage + octagonal broach spire + 4 pinnacles ----
        # Octagonal open-air belfry lantern stage between main tower shaft and broach spire
        lan_h = 1.85
        lan_r = bw + 0.26
        lan_top = pe + lan_h
        # 8 lantern corner posts (LimestoneTrimDE) with copper capitals
        for k in range(8):
            ang = (k + 0.5) * (math.pi / 4.0)
            cx_l = tx + (ux * math.cos(ang) + vx * math.sin(ang)) * lan_r
            cz_l = tz + (uz * math.cos(ang) + vz * math.sin(ang)) * lan_r
            _oriented_box_world2(scene, cx_l, cz_l, ux, uz, 0.135, 0.135, pe, lan_top + 0.06,
                                 "LimestoneTrimDE", skip_bottom=True)
        # 8 recessed dark louvered lantern faces (gives crisp airy belfry silhouette from street!)
        for k in range(8):
            ang = k * (math.pi / 4.0)
            mid_a = ang + math.pi / 8.0
            fnx = ux * math.cos(mid_a) + vx * math.sin(mid_a)
            fnz = uz * math.cos(mid_a) + vz * math.sin(mid_a)
            tx_l, tz_l = -fnz, fnx
            # face flat half-width at apothem lan_r*cos(pi/8)
            ap = lan_r * math.cos(math.pi / 8.0)
            fcx = tx + fnx * (ap + 0.01)
            fcz = tz + fnz * (ap + 0.01)
            hw_l = lan_r * math.sin(math.pi / 8.0) * 0.72
            _quad_out(scene,
                      [(fcx - tx_l * hw_l, pe + 0.12, fcz - tz_l * hw_l),
                       (fcx + tx_l * hw_l, pe + 0.12, fcz + tz_l * hw_l),
                       (fcx + tx_l * hw_l, lan_top - 0.10, fcz + tz_l * hw_l),
                       (fcx - tx_l * hw_l, lan_top - 0.10, fcz - tz_l * hw_l)],
                      (fnx, 0.0, fnz), "ShopBoxDarkDE", uv_scale=1.6)
            # 3 crisp copper louver slats across each lantern arch
            for sl_i in range(3):
                sy_l = pe + 0.42 + sl_i * 0.46
                _quad_out(scene,
                          [(fcx - tx_l * hw_l + fnx * 0.03, sy_l - 0.045, fcz - tz_l * hw_l + fnz * 0.03),
                           (fcx + tx_l * hw_l + fnx * 0.03, sy_l - 0.035, fcz + tz_l * hw_l + fnz * 0.03),
                           (fcx + tx_l * hw_l + fnx * 0.03, sy_l + 0.045, fcz + tz_l * hw_l + fnz * 0.03),
                           (fcx - tx_l * hw_l + fnx * 0.03, sy_l + 0.035, fcz - tz_l * hw_l + fnz * 0.03)],
                          (fnx, 0.0, fnz), "CopperPatinaDE", uv_scale=1.5)
        # octagonal copper lantern ring cornice supporting the broach spire base
        for k in range(8):
            a0 = k * (math.pi / 4.0)
            a1 = (k + 1) * (math.pi / 4.0)
            r_in_l, r_out_l = lan_r - 0.14, lan_r + 0.22
            p_a0 = (tx + (ux * math.cos(a0) + vx * math.sin(a0)) * r_in_l, lan_top,
                    tz + (uz * math.cos(a0) + vz * math.sin(a0)) * r_in_l)
            p_a1 = (tx + (ux * math.cos(a1) + vx * math.sin(a1)) * r_in_l, lan_top,
                    tz + (uz * math.cos(a1) + vz * math.sin(a1)) * r_in_l)
            p_b1 = (tx + (ux * math.cos(a1) + vx * math.sin(a1)) * r_out_l, lan_top + 0.16,
                    tz + (uz * math.cos(a1) + vz * math.sin(a1)) * r_out_l)
            p_b0 = (tx + (ux * math.cos(a0) + vx * math.sin(a0)) * r_out_l, lan_top + 0.16,
                    tz + (uz * math.cos(a0) + vz * math.sin(a0)) * r_out_l)
            na = 0.5 * (a0 + a1)
            _quad_out(scene, [p_a0, p_a1, p_b1, p_b0],
                      (ux * math.cos(na) + vx * math.sin(na), 0.35, uz * math.cos(na) + vz * math.sin(na)),
                      "CopperPatinaDE", uv_scale=1.8)
        w0 = bw + 0.34                      # square tower-top eave half-width
        pe_h = lan_top + 0.16
        broach_h = 3.65                     # steep swept broach transition (square -> octagon)
        yb = pe_h + broach_h
        # Octagonal spire: circumradius at yb, tapering to apex
        Ro = w0 * 0.94
        apex_h = pe_h + spire_h + 2.15

        def oct_pt(k, r, y):
            # 8 octagon vertices at 45deg steps starting at 0deg (cardinal East)
            ang = (k % 8) * (math.pi / 4.0)
            dx = math.cos(ang) * r
            dz = math.sin(ang) * r
            return (tx + ux * dx + vx * dz, y, tz + uz * dx + vz * dz)

        # square top corners in EN coords (diagonals at 45,135,225,315 deg)
        sq = []
        for ang_deg in (45.0, 135.0, 225.0, 315.0):
            a = math.radians(ang_deg)
            sq.append((tx + (ux * math.cos(a) + vx * math.sin(a)) * w0 * 1.12,
                       tz + (uz * math.cos(a) + vz * math.sin(a)) * w0 * 1.12))
        oct_b = [oct_pt(k, Ro, yb) for k in range(8)]
        apex = scene.to_local(tx, apex_h, tz)

        # 4 corner broach triangles + 4 cardinal broach faces (8 crisp slate facets)
        # Corner i = sq[i] at diagonal angle; its two adjacent octagon vertices are k=2*i (cardinal) ... let's map by angle:
        # sq[0]=45deg (NE, between oct 0deg and 90deg). In our (dx,dz) axes rotated by yaw, use signed basis directly.
        # Build broach facets by generic square->octagon fan around square perimeter.
        sq_mid = []
        for ang_deg in (0.0, 90.0, 180.0, 270.0):
            a = math.radians(ang_deg)
            sq_mid.append((tx + (ux * math.cos(a) + vx * math.sin(a)) * w0 * 1.12,
                           tz + (uz * math.cos(a) + vx * 0 + vz * math.sin(a)) * w0 * 1.12))
        # Actually use ux/vx basis: local EN coordinates (e_u = ux,vx ; e_v = uz,vz)
        def sq_pt(du, dv, y):
            return (tx + ux * du + vx * dv, y, tz + uz * du + vz * dv)

        # square perimeter stations in (du,dv): alternating edge-midpoints and corners
        sq_ring = [
            (w0, 0.0), (w0, w0), (0.0, w0), (-w0, w0),
            (-w0, 0.0), (-w0, -w0), (0.0, -w0), (w0, -w0),
        ]
        # Octagon vertices in same (du,dv) order: at angles 0,45,90,... measured from +du toward +dv
        oct_ring = []
        for k in range(8):
            ang = k * (math.pi / 4.0)
            du = math.cos(ang) * Ro
            dv = math.sin(ang) * Ro
            oct_ring.append((tx + ux * du + vx * dv, yb, tz + uz * du + vz * dv))

        def tri_out(pa, pb, pc, mat, uvs=None):
            la, lb, lc = scene.to_local(*pa), scene.to_local(*pb), scene.to_local(*pc)
            # orientation check relative to tower vertical axis (local X=East, Y=North=-South, Z=Up)
            c_l = scene.to_local(tx, 0.5 * (pa[1] + pb[1] + pc[1]), tz)
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            outx = (la[0] + lb[0] + lc[0]) / 3.0 - c_l[0]
            outy = (la[1] + lb[1] + lc[1]) / 3.0 - c_l[1]
            if nx_ * outx + ny_ * outy >= 0.0:
                pts, ul = (la, lb, lc), uvs
            else:
                pts, ul = (la, lc, lb), (uvs[0], uvs[2], uvs[1]) if uvs else None
            scene.mesh.add_tri_world(pts[0], pts[1], pts[2], mat, uvs=ul, smooth=False)

        for k in range(8):
            # square perimeter station k at pe_h, octagon vertices k and (k+1)%8 at yb,
            # plus square edge endpoints connecting to those octagon vertices
            a_sq = sq_pt(sq_ring[k][0], sq_ring[k][1], pe_h)
            b_sq = sq_pt(sq_ring[(k + 1) % 8][0], sq_ring[(k + 1) % 8][1], pe_h)
            o_k = oct_ring[k]
            o_k1 = oct_ring[(k + 1) % 8]
            # broach quad/triangle pair: (a_sq, b_sq, o_k1) and (a_sq, o_k1, o_k) -> crisp faceted slate skirt
            tri_out(a_sq, b_sq, o_k1, spire_mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.6, 1.4)])
            tri_out(a_sq, o_k1, o_k, spire_mat, uvs=[(0.0, 0.0), (0.6, 1.4), (0.0, 1.6)])
        # 8 octagonal spire facets up to the gilded finial apex
        for k in range(8):
            a = scene.to_local(*oct_ring[k])
            b = scene.to_local(*oct_ring[(k + 1) % 8])
            tri_out(oct_ring[k], oct_ring[(k + 1) % 8], (tx, apex_h, tz), spire_mat,
                    uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 2.2)])
        # sloped copper broach hip ribs along the 8 octagon hips (base -> apex) + base trim
        apex_w = (tx, apex_h - 0.15, tz)
        for k in range(8):
            bx_, by_, bz_ = oct_ring[k]
            rx_, rz_ = bx_ - tx, bz_ - tz
            rl = math.hypot(rx_, rz_) or 1.0
            rx_, rz_ = rx_ / rl, rz_ / rl
            lx_, lz_ = -rz_, rx_  # tangential lateral
            hw_r = 0.07
            p_l0 = (bx_ + lx_ * hw_r + rx_ * 0.045, by_ + 0.02, bz_ + lz_ * hw_r + rz_ * 0.045)
            p_r0 = (bx_ - lx_ * hw_r + rx_ * 0.045, by_ + 0.02, bz_ - lz_ * hw_r + rz_ * 0.045)
            p_l1 = (apex_w[0] + rx_ * 0.03, apex_w[1], apex_w[2] + rz_ * 0.03)
            p_r1 = (apex_w[0] + rx_ * 0.03, apex_w[1], apex_w[2] + rz_ * 0.03)
            la, lb, lc, ld = scene.to_local(*p_l0), scene.to_local(*p_r0), scene.to_local(*p_r1), scene.to_local(*p_l1)
            # outward radial face of hip rib
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            if nx_ * rx_ + ny_ * (-rz_) >= 0.0:
                tris = ((la, lb, lc), (la, lc, ld))
            else:
                tris = ((lb, la, ld), (lb, ld, lc))
            for ta, tb, tc in tris:
                scene.mesh.add_tri_world(ta, tb, tc, "CopperPatinaDE", smooth=False)
        _oriented_box_world2(scene, tx, tz, ux, uz, w0 + 0.02, w0 + 0.02, pe_h - 0.12, pe_h + 0.14,
                             "CopperPatinaDE", skip_bottom=True)
        # 4 corner belfry pinnacles (slim stone shafts + copper pyramid caps + gold tips)
        for (du, dv) in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            px = tx + ux * (bw + 0.12) * du + vx * (bw + 0.12) * dv
            pz = tz + uz * (bw + 0.12) * du + vz * (bw + 0.12) * dv
            _oriented_box_world2(scene, px, pz, ux, uz, 0.24, 0.24, by1 - 0.1, pe_h + 2.15,
                                 wall_mat, skip_bottom=True)
            pin_apex = (px, pe_h + 3.35, pz)
            pin_ring = []
            for ca, sa in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
                pin_ring.append((px + (ux * ca + vx * sa) * 0.30, pe_h + 2.15,
                                 pz + (uz * ca + vz * sa) * 0.30))
            for j in range(4):
                tri_out(pin_ring[j], pin_ring[(j + 1) % 4], pin_apex, "CopperPatinaDE")
            # gilded finial orb + crosslet on each pinnacle
            c_loc = scene.to_local(px, pin_apex[1] + 0.12, pz)
            scene.mesh.add_box_world(scene.to_local(px - 0.07, pin_apex[1], pz - 0.07),
                                     scene.to_local(px + 0.07, pin_apex[1] + 0.62, pz + 0.07),
                                     "GoldCrossDE", skip_bottom=True)
        # gilded finial orb + cross on main octagonal apex
        orb_c = scene.to_local(tx, apex_h + 0.22, tz)
        scene.mesh.add_cylinder_world(orb_c[0], orb_c[1], apex_h - 0.15 - scene.anchor_y,
                                      apex_h + 0.62 - scene.anchor_y, 0.24, "GoldCrossDE", segs=8, cap_top=True)
        c0 = scene.to_local(tx - 0.085, apex_h + 0.50, tz - 0.085)
        c1 = scene.to_local(tx + 0.085, apex_h + 3.05, tz + 0.085)
        scene.mesh.add_box_world(c0, c1, "GoldCrossDE", skip_bottom=True)
        r0 = scene.to_local(tx - 0.88, apex_h + 1.95, tz - 0.085)
        r1 = scene.to_local(tx + 0.88, apex_h + 2.16, tz + 0.085)
        scene.mesh.add_box_world(r0, r1, "GoldCrossDE", skip_bottom=True)
        return pe
    else:
        # ---- Neue Bruederkirche: steep 4-sided copper spire + gold cross ----
        apex_h = by1 + 0.32 + float(spire_h)
        csx = []
        for sl, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            csx.append((tx + ux * (bw + 0.38) * sl + vx * (bw + 0.38) * sw,
                        tz + uz * (bw + 0.38) * sl + vz * (bw + 0.38) * sw))
        apex = scene.to_local(tx, apex_h, tz)
        for i in range(4):
            a = scene.to_local(csx[i][0], pe, csx[i][1])
            b = scene.to_local(csx[(i + 1) % 4][0], pe, csx[(i + 1) % 4][1])
            scene.mesh.add_tri_world(a, b, apex, spire_mat)
        _oriented_box_world2(scene, tx, tz, ux, uz, bw + 0.42, bw + 0.42, pe - 0.05, pe + 0.18,
                             "CopperPatinaDE", skip_bottom=True)
        c0 = scene.to_local(tx - 0.085, apex_h - 0.35, tz - 0.085)
        c1 = scene.to_local(tx + 0.085, apex_h + 2.6, tz + 0.085)
        scene.mesh.add_box_world(c0, c1, "GoldCrossDE", skip_bottom=True)
        r0 = scene.to_local(tx - 0.85, apex_h + 1.55, tz - 0.085)
        r1 = scene.to_local(tx + 0.85, apex_h + 1.76, tz + 0.085)
        scene.mesh.add_box_world(r0, r1, "GoldCrossDE", skip_bottom=True)
        return pe


def _add_church(scene, b, corners, pid, idx):
    if scene.is_asphalt(float(b["cx"]), float(b["cz"])):
        pass
    corners = _shrink_for_church(scene, corners)
    if corners is None:
        return None
    cx, cz, ux, uz, vx, vz, Lu, Lv = _face_rect(corners)
    h_total = float(b.get("height_m") or 11.0)
    is_bonifatius = "bonifatius" in (str(b.get("name") or "") + str(b.get("city") or "")).lower() or Lu >= 26.0
    wall_h = max(5.6, h_total - 4.2)
    # Base stone hall walls with flat cap (bespoke pitched basilica roof added on top)
    roof_c = [(cx + ux * Lu * 0.5 + vx * Lv * 0.5, cz + uz * Lu * 0.5 + vz * Lv * 0.5),
              (cx - ux * Lu * 0.5 + vx * Lv * 0.5, cz - uz * Lu * 0.5 + vz * Lv * 0.5),
              (cx - ux * Lu * 0.5 - vx * Lv * 0.5, cz - uz * Lu * 0.5 - vz * Lv * 0.5),
              (cx + ux * Lu * 0.5 - vx * Lv * 0.5, cz + uz * Lu * 0.5 - vz * Lv * 0.5)]
    bh = scene.add_building(
        roof_c, floors=1, floor_h=wall_h, roof="flat", roof_mat="roof_slate_de",
        wall_mat="stone_wall_de", plinth_h=0.85, mask=False, collider=True,
        name="church_%d" % idx)
    gy = bh.ground_y_min
    eave = bh.eave_y
    pt = bh.plinth_top_y

    # Outer wall frames
    fr_long_p = (ux, uz, -vx, -vz)  # +u axis, outward normal -v? we compute walls directly
    # four wall planes: +v, -v (long walls along u), +u, -u (short/gable walls along v)
    def wall_basis(axis, sign):
        # axis 'u' -> wall runs along u, normal +/- v; axis 'v' -> runs along v, normal +/- u
        if axis == 'u':
            tux, tuz = ux * sign, uz * sign
            nx, nz = vx * sign, vz * sign
            Lw = Lu
            wcx, wcz = cx + nx * (Lv * 0.5), cz + nz * (Lv * 0.5)
        else:
            tux, tuz = vx * sign, vz * sign
            nx, nz = ux * sign, uz * sign
            Lw = Lv
            wcx, wcz = cx + nx * (Lu * 0.5), cz + nz * (Lu * 0.5)
        return wcx, wcz, tux, tuz, nx, nz, Lw

    # --- Buttresses + tall stained glass windows on both long walls ---
    for sgn in (-1, 1):
        wcx, wcz, tux, tuz, nx, nz, Lw = wall_basis('u', sgn)
        nb = max(4, int(Lw / 4.2)) if is_bonifatius else max(3, int(Lw / 3.8))
        # buttresses at bay divisions
        for k in range(nb + 1):
            u = -Lw * 0.5 + Lw * k / nb
            bx = wcx + tux * u + nx * 0.20
            bz = wcz + tuz * u + nz * 0.20
            _oriented_box_world2(scene, bx, bz, tux, tuz, 0.30, 0.42, gy - 1.2, eave + 0.1,
                                 "stone_wall_de", skip_bottom=True)
            # buttress cap
            _oriented_box_world2(scene, bx, bz, tux, tuz, 0.38, 0.50, eave + 0.1, eave + 0.45,
                                 "stone_wall_de", skip_bottom=True)
        # tall stained glass bays between buttresses
        win_mats = ["StainedGlassBlueDE", "StainedGlassAmberDE", "StainedGlassBlueDE", "StainedGlassRoseDE"]
        for k in range(nb):
            u = -Lw * 0.5 + Lw * (k + 0.5) / nb
            wx = wcx + tux * u + nx * 0.04
            wz = wcz + tuz * u + nz * 0.04
            if is_bonifatius:
                _stained_window(scene, wx, wz, tux, tuz, nx, nz, pt + 1.0, 1.35, 3.7,
                                win_mats[k % len(win_mats)], arch=True)
            else:
                _stained_window(scene, wx, wz, tux, tuz, nx, nz, pt + 1.7, 1.25, 3.4,
                                win_mats[k % len(win_mats)], arch=True)
    # --- Gable-end walls: windows + portal ---
    for sgn in (-1, 1):
        wcx, wcz, tux, tuz, nx, nz, Lw = wall_basis('v', sgn)
        nb = 3
        for k in range(nb):
            u = -Lw * 0.5 + Lw * (k + 0.5) / nb
            wx = wcx + tux * u + nx * 0.04
            wz = wcz + tuz * u + nz * 0.04
            if sgn == -1 and k == 1:
                # main portal door
                _stained_window(scene, wx, wz, tux, tuz, nx, nz, gy + 0.55, 1.55, 2.55,
                                "plinth_dark_de", arch=True)
            else:
                _stained_window(scene, wx, wz, tux, tuz, nx, nz, pt + 1.9, 1.15, 3.2,
                                "StainedGlassBlueDE" if k != 1 else "StainedGlassAmberDE", arch=True)
        # corner pilasters
        for k in (-1, 1):
            u = k * (Lw * 0.5 - 0.35)
            bx = wcx + tux * u + nx * 0.18
            bz = wcz + tuz * u + nz * 0.18
            _oriented_box_world2(scene, bx, bz, tux, tuz, 0.34, 0.40, gy - 1.2, eave + 0.15,
                                 "stone_wall_de", skip_bottom=True)
        # ---- Sankt Bonifatius: classical gable portal portico (4 limestone columns, entablature, pediment, granite steps) ----
        if is_bonifatius and sgn == -1:
            def _pp(u_, d_):
                return (wcx + tux * u_ + nx * d_, wcz + tuz * u_ + nz * d_)
            # local ground plateau: raise the whole portico above the highest grass under the steps/columns
            _gp = []
            for _gu in (-2.7, -1.72, 0.0, 1.72, 2.7):
                for _gd in (0.35, 1.0, 1.92, 2.8, 3.95, 4.45):
                    _gx, _gz = _pp(_gu, _gd)
                    _gp.append(sample_ground_y(scene.fsb, _gx, _gz))
            gy_p = max(_gp) + 0.04
            p_h = min(4.55, max(3.80, wall_h * 0.62))
            y_ent0 = gy_p + p_h
            y_ent1 = y_ent0 + 0.62
            # 3 broad granite steps descending from the portal toward the forecourt (clear of grass at every landing)
            for (d0_, d1_, ytop_, bloom) in ((2.28, 3.96, 0.14, 0.05), (2.08, 3.52, 0.28, 0.04), (1.90, 3.04, 0.42, 0.03)):
                cxs_, czs_ = _pp(0.0, 0.5 * (d0_ + d1_))
                _oriented_box_world2(scene, cxs_, czs_, tux, tuz, 2.58 + bloom, 0.5 * (d1_ - d0_), gy_p - 0.45, gy_p + ytop_,
                                     "granite_de", skip_bottom=True, uv_scale=1.6)
                # light limestone nosing strip along the front lip of each step
                nx_e, nz_e = _pp(0.0, d1_ - 0.055)
                _oriented_box_world2(scene, nx_e, nz_e, tux, tuz, 2.58 + bloom, 0.055, gy_p + ytop_ - 0.012, gy_p + ytop_ + 0.012,
                                     "LimestoneTrimDE", skip_bottom=True)
            # 4 limestone columns (front pair d=1.92, rear pair d=0.48) with plinth, base, shaft and capital
            for du_c in (-1.72, 1.72):
                for d_c in (0.48, 1.92):
                    cxc_, czc_ = _pp(du_c, d_c)
                    _oriented_box_world2(scene, cxc_, czc_, tux, tuz, 0.37, 0.37, gy_p + 0.30, gy_p + 0.60,
                                         "LimestoneTrimDE", skip_bottom=True)
                    _cyl_w(scene, cxc_, czc_, gy_p + 0.56, y_ent0, 0.245, "LimestoneTrimDE", segs=8, cap_top=False)
                    _oriented_box_world2(scene, cxc_, czc_, tux, tuz, 0.34, 0.34, y_ent0 - 0.08, y_ent0 + 0.12,
                                         "LimestoneTrimDE", skip_bottom=True)
                    # recessed dark bronze door leaf panels on the wall behind each front column
            # twin bronze relief door leaves flanking the central portal (recessed frames on gable wall inside portico)
            for du_d in (-0.98, 0.98):
                dq_x, dq_z = _pp(du_d, 0.045)
                _oriented_box_world2(scene, dq_x, dq_z, tux, tuz, 0.46, 0.035, gy_p + 0.56, gy_p + 2.46, "PlaqueBronzeDE", skip_bottom=False)
                _oriented_box_world2(scene, dq_x, dq_z, tux, tuz, 0.38, 0.045, gy_p + 0.66, gy_p + 2.34, "plinth_dark_de", skip_bottom=False)
                # raised bronze relief centre panel + handle bar
                _oriented_box_world2(scene, dq_x + tux * (-0.16 if du_d > 0 else 0.16), dq_z + tuz * (-0.16 if du_d > 0 else 0.16),
                                     tux, tuz, 0.035, 0.052, gy_p + 1.05, gy_p + 1.65, "GoldCrossDE", skip_bottom=False)
            # 4 short limestone bollards with bronze chain links guarding the front portico corners/steps
            _boll_pts = [(-2.78, 3.98), (-1.40, 3.98), (1.40, 3.98), (2.78, 3.98)]
            _boll_w = []
            for (bu_, bd_) in _boll_pts:
                bx_, bz_ = _pp(bu_, bd_)
                _cyl_w(scene, bx_, bz_, gy_p - 0.35, gy_p + 0.62, 0.115, "LimestoneTrimDE", segs=6, cap_top=True)
                _cyl_w(scene, bx_, bz_, gy_p + 0.62, gy_p + 0.70, 0.145, "LimestoneTrimDE", segs=6, cap_top=True)
                _boll_w.append((bx_, bz_, gy_p + 0.56))
            for _bi in range(len(_boll_w) - 1):
                qa, qb = _boll_w[_bi], _boll_w[_bi + 1]
                if abs(_boll_pts[_bi + 1][0] - _boll_pts[_bi][0]) > 2.0:
                    continue  # leave the central stair opening open
                _box_w(scene, 0.5 * (qa[0] + qb[0]), 0.5 * (qa[1] + qb[1]), qb[0] - qa[0], qb[1] - qa[1],
                       0.5 * math.hypot(qb[0] - qa[0], qb[1] - qa[1]), 0.022, qa[2] - 0.03, qa[2] + 0.03,
                       "PlaqueBronzeDE", skip_bottom=False)
            # welcome / notice plaque beside the portal on the wall
            wq_x, wq_z = _pp(3.42, 0.045)
            _oriented_box_world2(scene, wq_x, wq_z, tux, tuz, 0.34, 0.035, gy_p + 1.30, gy_p + 1.86, "LimestoneTrimDE", skip_bottom=False)
            _oriented_box_world2(scene, wq_x, wq_z, tux, tuz, 0.28, 0.045, gy_p + 1.36, gy_p + 1.80, "SignBoardNavyDE", skip_bottom=False)
            # architrave, frieze and projecting limestone cornice
            ce_x, ce_z = _pp(0.0, 1.20)
            _oriented_box_world2(scene, ce_x, ce_z, tux, tuz, 2.30, 1.18, y_ent0 + 0.10, y_ent0 + 0.42,
                                 "stone_wall_de", skip_bottom=True)
            _oriented_box_world2(scene, ce_x, ce_z, tux, tuz, 2.44, 1.26, y_ent0 + 0.42, y_ent1,
                                 "LimestoneTrimDE", skip_bottom=True)
            # triangular pediment: front & back stone gable faces + two raked slate slabs
            y_ped = y_ent1
            p_ped = 1.55
            a_l = _pp(-2.44, 2.40); a_r = _pp(2.44, 2.40); a_top = _pp(0.0, 2.40)
            b_l = _pp(-2.44, 0.00); b_r = _pp(2.44, 0.00); b_top = _pp(0.0, 0.00)
            for (pl_, pr_, pt_) in ((a_l, a_r, a_top), (b_l, b_r, b_top)):
                l_ = scene.to_local(pl_[0], y_ped, pl_[1])
                r_ = scene.to_local(pr_[0], y_ped, pr_[1])
                ap_ = scene.to_local(pt_[0], y_ped + p_ped, pt_[1])
                scene.mesh.add_tri_world(l_, r_, ap_, "LimestoneTrimDE")
                scene.mesh.add_tri_world(ap_, r_, l_, "LimestoneTrimDE")
            # raked slate roof slabs
            for (pa_, pb_, pa2_, pb2_) in ((a_l, a_top, b_l, b_top), (a_top, a_r, b_top, b_r)):
                _quad_out(scene, [(pa_[0], y_ped + 0.02, pa_[1]), (pb_[0], y_ped + p_ped + 0.02, pb_[1]),
                                  (pb2_[0], y_ped + p_ped + 0.02, pb2_[1]), (pa2_[0], y_ped + 0.02, pa2_[1])],
                          (0, 1, 0), "roof_slate_de", uv_scale=2.0, force_up=True)
            # gilded cross finial centred on pediment apex
            ap_cx, ap_cz = _pp(0.0, 1.20)
            _cyl_w(scene, ap_cx, ap_cz, y_ped + p_ped - 0.06, y_ped + p_ped + 0.95, 0.045, "GoldCrossDE", segs=4, cap_top=True)
            _box_w(scene, ap_cx, ap_cz, tux, tuz, 0.030, 0.030, y_ped + p_ped + 0.56, y_ped + p_ped + 0.64, "GoldCrossDE", skip_bottom=False)
            # circular bronze tympanum medallion (cooler green-bronze) with gilded rim ring
            pl_c = scene.to_local(a_top[0] - nx * 0.02, y_ped + 0.68, a_top[1] - nz * 0.02)
            for r_p, mat_p in ((0.40, "PlaqueBronzeDE"), (0.315, "GoldCrossDE"), (0.245, "PlaqueBronzeDE")):
                ring_p = []
                for k in range(10):
                    aa = 2 * math.pi * k / 10.0
                    ring_p.append(scene.to_local(
                        a_top[0] - nx * (0.05 + 0.004 * (1 if r_p < 0.30 else 0)) - tux * math.cos(aa) * r_p,
                        y_ped + 0.68 + math.sin(aa) * r_p,
                        a_top[1] - nz * (0.05 + 0.004 * (1 if r_p < 0.30 else 0)) - tuz * math.cos(aa) * r_p))
                for k in range(10):
                    scene.mesh.add_tri_world(pl_c, ring_p[k], ring_p[(k + 1) % 10], mat_p)
                    scene.mesh.add_tri_world(ring_p[(k + 1) % 10], ring_p[k], pl_c, mat_p)

    # --- Bespoke pitched basilica roof ---
    if is_bonifatius:
        nave_w = Lv * 0.52
        aisle_w = (Lv - nave_w) * 0.5
        cl_h = 2.1       # clerestory height above wall eave
        ridge_up = 4.0
        # side aisle lean-to roofs (outer wall -> inner clerestory wall)
        for sgn in (-1, 1):
            v_outer = sgn * (Lv * 0.5 + 0.32)
            v_inner = sgn * (nave_w * 0.5)
            ya = eave - 0.05
            yb = eave + cl_h - 0.15
            p_vo_l = (cx - ux * (Lu * 0.5 + 0.3) + vx * v_outer, cz - uz * (Lu * 0.5 + 0.3) + vz * v_outer)
            p_vo_r = (cx + ux * (Lu * 0.5 + 0.3) + vx * v_outer, cz + uz * (Lu * 0.5 + 0.3) + vz * v_outer)
            p_vi_l = (cx - ux * (Lu * 0.5 + 0.1) + vx * v_inner, cz - uz * (Lu * 0.5 + 0.1) + vz * v_inner)
            p_vi_r = (cx + ux * (Lu * 0.5 + 0.1) + vx * v_inner, cz + uz * (Lu * 0.5 + 0.1) + vz * v_inner)
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_vo_l[0], ya, p_vo_l[1]), scene.to_local(p_vo_r[0], ya, p_vo_r[1]),
                scene.to_local(p_vi_r[0], yb, p_vi_r[1]), scene.to_local(p_vi_l[0], yb, p_vi_l[1]),
                "CopperPatinaDE", uv_scale=2.0, force_up=True)
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_vo_l[0], ya, p_vo_l[1]), scene.to_local(p_vi_l[0], yb, p_vi_l[1]),
                scene.to_local(p_vi_r[0], yb, p_vi_r[1]), scene.to_local(p_vo_r[0], ya, p_vo_r[1]),
                "CopperPatinaDE", uv_scale=2.0)
            # outer eaves fascia
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_vo_l[0], ya - 0.22, p_vo_l[1]), scene.to_local(p_vo_r[0], ya - 0.22, p_vo_r[1]),
                scene.to_local(p_vo_r[0], ya, p_vo_r[1]), scene.to_local(p_vo_l[0], ya, p_vo_l[1]),
                "plinth_dark_de", uv_scale=2.0)
            # clerestory wall strip above nave sides + arched clerestory windows
            # wall plane at v = sgn*nave_w/2 from eave to eave+cl_h, facing outward
            ncl_x, ncl_z = vx * sgn, vz * sgn
            tcl_x, tcl_z = ux, uz
            for seg_i in range(2):
                ua = (-0.5 + seg_i * 0.5) * Lu
                ub = (-0.5 + (seg_i + 1) * 0.5) * Lu
                ax = cx + tcl_x * ua + ncl_x * (nave_w * 0.5)
                az = cz + tcl_z * ua + ncl_z * (nave_w * 0.5)
                bx = cx + tcl_x * ub + ncl_x * (nave_w * 0.5)
                bz = cz + tcl_z * ub + ncl_z * (nave_w * 0.5)
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(ax, eave, az), scene.to_local(bx, eave, bz),
                    scene.to_local(bx, eave + cl_h, bz), scene.to_local(ax, eave + cl_h, az),
                    "stone_wall_de", uv_scale=2.0)
                scene.mesh.add_quad_auto_uv(
                    scene.to_local(ax, eave, az), scene.to_local(ax, eave + cl_h, az),
                    scene.to_local(bx, eave + cl_h, bz), scene.to_local(bx, eave, bz),
                    "stone_wall_de", uv_scale=2.0)
            n_cw = max(5, int(Lu / 3.6))
            for k in range(n_cw):
                u = -Lu * 0.45 + Lu * 0.90 * k / max(1, n_cw - 1)
                wx = cx + ux * u + ncl_x * (nave_w * 0.5 + 0.05)
                wz = cz + uz * u + ncl_z * (nave_w * 0.5 + 0.05)
                _stained_window(scene, wx, wz, tcl_x, tcl_z, ncl_x, ncl_z, eave + 0.28, 0.78, 1.0,
                                "StainedGlassAmberDE" if k % 2 == 0 else "StainedGlassBlueDE", arch=True)
        # central nave pitched roof (slate) from clerestory top to ridge
        y_e = eave + cl_h
        y_r = y_e + ridge_up
        half_n = nave_w * 0.5 + 0.35
        for sgn in (-1, 1):
            v_out = sgn * half_n
            p_l_out = (cx - ux * (Lu * 0.5 + 0.35) + vx * v_out, cz - uz * (Lu * 0.5 + 0.35) + vz * v_out)
            p_r_out = (cx + ux * (Lu * 0.5 + 0.35) + vx * v_out, cz + uz * (Lu * 0.5 + 0.35) + vz * v_out)
            p_l_rdg = (cx - ux * (Lu * 0.5 + 0.35), cz - uz * (Lu * 0.5 + 0.35))
            p_r_rdg = (cx + ux * (Lu * 0.5 + 0.35), cz + uz * (Lu * 0.5 + 0.35))
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_l_out[0], y_e, p_l_out[1]), scene.to_local(p_r_out[0], y_e, p_r_out[1]),
                scene.to_local(p_r_rdg[0], y_r, p_r_rdg[1]), scene.to_local(p_l_rdg[0], y_r, p_l_rdg[1]),
                "roof_slate_de", uv_scale=2.0, force_up=True)
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_l_out[0], y_e, p_l_out[1]), scene.to_local(p_l_rdg[0], y_r, p_l_rdg[1]),
                scene.to_local(p_r_rdg[0], y_r, p_r_rdg[1]), scene.to_local(p_r_out[0], y_e, p_r_out[1]),
                "roof_slate_de", uv_scale=2.0)
            # copper ridge cap
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_l_rdg[0] - vx * 0.18, y_r, p_l_rdg[1] - vz * 0.18),
                scene.to_local(p_r_rdg[0] - vx * 0.18, y_r, p_r_rdg[1] - vz * 0.18),
                scene.to_local(p_r_rdg[0] + vx * 0.18, y_r + 0.28, p_r_rdg[1] + vz * 0.18),
                scene.to_local(p_l_rdg[0] + vx * 0.18, y_r + 0.28, p_l_rdg[1] + vz * 0.18),
                "CopperPatinaDE", uv_scale=2.0)
        # gable triangles at both nave ends (stone wall + rose window)
        for sgn in (-1, 1):
            u_end = sgn * (Lu * 0.5 + 0.05)
            a = (cx + ux * u_end - vx * half_n, eave + cl_h, cz + uz * u_end - vz * half_n)
            b = (cx + ux * u_end + vx * half_n, eave + cl_h, cz + uz * u_end + vz * half_n)
            ap = (cx + ux * u_end, y_r, cz + uz * u_end)
            al = scene.to_local(*a); bl = scene.to_local(*b); apl = scene.to_local(*ap)
            scene.mesh.add_tri_world(al, bl, apl, "stone_wall_de")
            scene.mesh.add_tri_world(bl, al, apl, "stone_wall_de")
            # rose window
            for rr, rmat in ((1.05, "stone_wall_de"), (0.78, "StainedGlassBlueDE"), (0.46, "StainedGlassRoseDE")):  # nave gable rose
                c_loc = scene.to_local(cx + ux * (u_end + sgn * 0.06), eave + cl_h + 1.25, cz + uz * (u_end + sgn * 0.06))
                pts = []
                for k in range(8):
                    aa = 2 * math.pi * k / 8
                    px = cx + ux * (u_end + sgn * 0.06) - vx * math.cos(aa) * rr
                    py = eave + cl_h + 1.25 + math.sin(aa) * rr
                    pz = cz + uz * (u_end + sgn * 0.06) - vz * math.cos(aa) * rr
                    pts.append(scene.to_local(px, py, pz))
                # single outward-facing rose disc ring (gable faces along +sgn*u)
                for k in range(8):
                    if sgn > 0:
                        scene.mesh.add_tri_world(c_loc, pts[k], pts[(k + 1) % 8], rmat)
                    else:
                        scene.mesh.add_tri_world(c_loc, pts[(k + 1) % 8], pts[k], rmat)
        # transept cross wing: raised gable roof across middle of nave (ridge along v)
        tr_u = 0.06 * Lu     # slightly forward of center
        tr_len_u = Lu * 0.30
        tr_y_e = eave + cl_h * 0.55
        tr_ridge = tr_y_e + 4.2
        for sgn in (-1, 1):
            u_out = tr_u + sgn * (tr_len_u * 0.5 + 0.3)
            u_in = tr_u
            p_end_a = (cx + ux * u_out - vx * (Lv * 0.5 + 0.35), cz + uz * u_out - vz * (Lv * 0.5 + 0.35))
            p_end_b = (cx + ux * u_out + vx * (Lv * 0.5 + 0.35), cz + uz * u_out + vz * (Lv * 0.5 + 0.35))
            p_rdg_a = (cx + ux * u_in - vx * (Lv * 0.5 + 0.35), cz + uz * u_in - vz * (Lv * 0.5 + 0.35))
            p_rdg_b = (cx + ux * u_in + vx * (Lv * 0.5 + 0.35), cz + uz * u_in + vz * (Lv * 0.5 + 0.35))
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_end_a[0], tr_y_e + 0.12, p_end_a[1]), scene.to_local(p_end_b[0], tr_y_e + 0.12, p_end_b[1]),
                scene.to_local(p_rdg_b[0], tr_ridge, p_rdg_b[1]), scene.to_local(p_rdg_a[0], tr_ridge, p_rdg_a[1]),
                "roof_slate_de", uv_scale=2.0, force_up=True)
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_end_a[0], tr_y_e + 0.12, p_end_a[1]), scene.to_local(p_rdg_a[0], tr_ridge, p_rdg_a[1]),
                scene.to_local(p_rdg_b[0], tr_ridge, p_rdg_b[1]), scene.to_local(p_end_b[0], tr_y_e + 0.12, p_end_b[1]),
                "roof_slate_de", uv_scale=2.0)
        # transept gable ends (stone triangles at +/-v ends, single outward-facing smooth-shaded)
        for sgn in (-1, 1):
            v_end = sgn * (Lv * 0.5 + 0.08)
            a = (cx + ux * (tr_u - tr_len_u * 0.45) + vx * v_end, eave + 0.4, cz + uz * (tr_u - tr_len_u * 0.45) + vz * v_end)
            b = (cx + ux * (tr_u + tr_len_u * 0.45) + vx * v_end, eave + 0.4, cz + uz * (tr_u + tr_len_u * 0.45) + vz * v_end)
            ap = (cx + ux * tr_u + vx * v_end, tr_ridge, cz + uz * tr_u + vz * v_end)
            al, bl, apl = scene.to_local(*a), scene.to_local(*b), scene.to_local(*ap)
            # outward normal = sgn * (vx, vz) -> ensure winding faces outward
            e1 = (bl[0] - al[0], bl[1] - al[1], bl[2] - al[2])
            e2 = (apl[0] - al[0], apl[1] - al[1], apl[2] - al[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            olx, oly, olz = vx * sgn, -vz * sgn, 0.0
            if nx_ * olx + ny_ * oly + nz_ * olz < 0.0:
                scene.mesh.add_tri_world(bl, al, apl, "stone_wall_de", smooth=True)
            else:
                scene.mesh.add_tri_world(al, bl, apl, "stone_wall_de", smooth=True)
            # transept rose window
            for rr, rmat in ((0.95, "stone_wall_de"), (0.68, "StainedGlassAmberDE"), (0.52, "StainedGlassBlueDE"), (0.30, "StainedGlassRoseDE")):
                c_loc = scene.to_local(cx + ux * tr_u + vx * (v_end + sgn * 0.06), eave + 2.6, cz + uz * tr_u + vz * (v_end + sgn * 0.06))
                pts = []
                for k in range(8):
                    aa = 2 * math.pi * k / 8
                    px = cx + ux * (tr_u + math.cos(aa) * rr) + vx * (v_end + sgn * 0.06)
                    py = eave + 2.6 + math.sin(aa) * rr
                    pz = cz + uz * (tr_u + math.cos(aa) * rr) + vz * (v_end + sgn * 0.06)
                    pts.append(scene.to_local(px, py, pz))
                # single-sided disc facing outward along sgn * v
                if sgn > 0:
                    order = [(k, (k + 1) % 8) for k in range(8)]
                else:
                    order = [((k + 1) % 8, k) for k in range(8)]
                for i0, i1 in order:
                    scene.mesh.add_tri_world(c_loc, pts[i0], pts[i1], rmat, smooth=False)
        # polygonal apse at +u end inside footprint: smooth-shaded outward wall strip + single-sided slate roof
        au = Lu * 0.40
        ar = min(Lv * 0.24, Lu * 0.16)
        ay_e = eave + 2.4
        n_ap = 8
        ap_pts = []
        for k in range(n_ap + 1):
            ang = -math.pi * 0.5 + math.pi * k / n_ap
            ap_pts.append((cx + ux * (au + math.cos(ang) * ar) + vx * (math.sin(ang) * ar),
                           cz + uz * (au + math.cos(ang) * ar) + vz * (math.sin(ang) * ar)))
        apex = scene.to_local(cx + ux * au, ay_e + 3.4, cz + uz * au)
        acx, acz = cx + ux * au, cz + uz * au
        # shared ring vertices -> smooth continuous apse wall cylinder (no duplicated back faces/z-fighting)
        wall_bot, wall_top = [], []
        for k in range(n_ap + 1):
            p = ap_pts[k]
            # slightly inset below eave to blend cleanly with stone nave wall
            wall_bot.append(scene.mesh.add_vert(*scene.to_local(p[0], eave - 0.02, p[1])))
            wall_top.append(scene.mesh.add_vert(*scene.to_local(p[0], ay_e, p[1])))
        for k in range(n_ap):
            a = ap_pts[k]; b = ap_pts[k + 1]
            midx, midz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            onx, onz = midx - acx, midz - acz
            # tangent a->b; outward normal right-hand check
            tax, taz = b[0] - a[0], b[1] - a[1]
            # cross product in world XZ (y up): (t x up) = (tax,0,taz) x (0,1,0) = (-taz, 0, tax)
            cxx, czz = -taz, tax
            if cxx * onx + czz * onz < 0.0:
                v0, v1, v2, v3 = wall_bot[k], wall_bot[k + 1], wall_top[k + 1], wall_top[k]
            else:
                v0, v1, v2, v3 = wall_bot[k + 1], wall_bot[k], wall_top[k], wall_top[k + 1]
            seg_len = math.hypot(tax, taz) / 2.0
            seg_h = (ay_e - eave) / 2.0
            scene.mesh.add_face((v0, v1, v2, v3), "stone_wall_de",
                                uvs=[(0.0, 0.0), (seg_len, 0.0), (seg_len, seg_h), (0.0, seg_h)],
                                smooth=True)
            # apse conical slate roof facet (single outward-facing)
            e1 = (b[0] - a[0], 0.0, b[1] - a[1])
            # triangle world->local normal
            al = scene.to_local(a[0], ay_e, a[1])
            bl = scene.to_local(b[0], ay_e, b[1])
            e_u = (bl[0] - al[0], bl[1] - al[1], bl[2] - al[2])
            e_v = (apex[0] - al[0], apex[1] - al[1], apex[2] - al[2])
            nx_ = e_u[1] * e_v[2] - e_u[2] * e_v[1]
            ny_ = e_u[2] * e_v[0] - e_u[0] * e_v[2]
            nz_ = e_u[0] * e_v[1] - e_u[1] * e_v[0]
            olx, oly, olz = onx, 0.25, -onz
            if nx_ * olx + ny_ * oly + nz_ * olz >= 0.0:
                scene.mesh.add_tri_world(al, bl, apex, "roof_slate_de", smooth=True)
            else:
                scene.mesh.add_tri_world(bl, al, apex, "roof_slate_de", smooth=True)
            # apse stained glass narrow window
            ol = math.hypot(onx, onz) or 1.0
            onx, onz = onx / ol, onz / ol
            tlx, tlz = -onz, onx
            _stained_window(scene, midx + onx * 0.04, midz + onz * 0.04, tlx, tlz, onx, onz,
                            pt + 2.6, 0.55, 1.8, "StainedGlassBlueDE", arch=True)
        # west/front corner bell tower inside footprint
        tower_candidates = [
            (cx - ux * (Lu * 0.34) - vx * (Lv * 0.34), cz - uz * (Lu * 0.34) - vz * (Lv * 0.34)),
            (cx - ux * (Lu * 0.34) + vx * (Lv * 0.34), cz - uz * (Lu * 0.34) + vz * (Lv * 0.34)),
            (cx + ux * (Lu * 0.34) - vx * (Lv * 0.34), cz + uz * (Lu * 0.34) - vz * (Lv * 0.34)),
        ]
        tx, tz = tower_candidates[0]
        for (cand_x, cand_z) in tower_candidates:
            if not scene.is_asphalt(cand_x, cand_z) and not scene.is_asphalt(cand_x + 1.5, cand_z) and not scene.is_asphalt(cand_x - 1.5, cand_z):
                tx, tz = cand_x, cand_z
                break
        yaw_rad = math.atan2(uz, ux)
        tower_base_h = max(17.2, wall_h + 10.4)
        _build_tower(scene, tx, tz, yaw_rad, 3.7, tower_base_h, 14.2, gy,
                     wall_mat="stone_wall_de", spire_mat="roof_slate_de", belfry_h=3.25)
    else:
        # ---- Neue Bruederkirche: stepped Gothic corner buttresses + tall lancet windows + twin copper-capped corner turrets ----
        ridge_up = 4.8
        half_w = Lv * 0.5 + 0.32
        y_e = eave - 0.05
        y_r = eave + ridge_up
        # Crown cornice band under eaves (LimestoneTrimDE)
        _oriented_box_world2(scene, cx, cz, ux, uz, Lu * 0.5 + 0.16, Lv * 0.5 + 0.16, eave - 0.22, eave + 0.04,
                             "LimestoneTrimDE", skip_bottom=True)
        # Stepped Gothic corner & bay buttresses on all 4 corners + long-wall bay piers
        for sgn in (-1, 1):
            for su in (-1, 1):
                for sv in (-1, 1):
                    bx_b = cx + ux * (Lu * 0.5 - 0.12) * su + vx * (Lv * 0.5 + 0.18) * sv
                    bz_b = cz + uz * (Lu * 0.5 - 0.12) * su + vz * (Lv * 0.5 + 0.18) * sv
                    # Lower stepped plinth buttress
                    _oriented_box_world2(scene, bx_b, bz_b, ux, uz, 0.42, 0.44, gy - 1.2, gy + 3.2,
                                         "stone_wall_de", skip_bottom=True)
                    # Upper slender buttress shaft
                    bx_u = cx + ux * (Lu * 0.5 - 0.06) * su + vx * (Lv * 0.5 + 0.10) * sv
                    bz_u = cz + uz * (Lu * 0.5 - 0.06) * su + vz * (Lv * 0.5 + 0.10) * sv
                    _oriented_box_world2(scene, bx_u, bz_u, ux, uz, 0.29, 0.32, gy + 3.2, eave + 0.30,
                                         "stone_wall_de", skip_bottom=True)
                    # Sloped stone gablet cap + copper finial tip
                    _oriented_box_world2(scene, bx_u, bz_u, ux, uz, 0.34, 0.36, eave + 0.30, eave + 0.78,
                                         "LimestoneTrimDE", skip_bottom=True)
            # Mid-wall stepped Gothic buttresses + lancet stained-glass windows along long walls
            w_bx = cx + vx * sgn * (Lv * 0.5 + 0.14)
            w_bz = cz + vz * sgn * (Lv * 0.5 + 0.14)
            for bu in (-Lu * 0.22, Lu * 0.22):
                px_b = w_bx + ux * bu
                pz_b = w_bz + uz * bu
                _oriented_box_world2(scene, px_b - vx * sgn * 0.04, pz_b - vz * sgn * 0.04, ux, uz, 0.25, 0.40,
                                     gy - 1.2, eave + 0.42, "stone_wall_de", skip_bottom=True)
            # 3 tall pointed-arch stained glass windows per long wall (between stepped buttresses)
            win_mats = ["StainedGlassBlueDE", "StainedGlassAmberDE"]
            for wi, wu in enumerate((-Lu * 0.34, 0.0, Lu * 0.34)):
                wx_w = cx + ux * wu + vx * sgn * (Lv * 0.5 + 0.04)
                wz_w = cz + uz * wu + vz * sgn * (Lv * 0.5 + 0.04)
                _stained_window(scene, wx_w, wz_w, ux, uz, vx * sgn, vz * sgn, pt + 1.35, 1.05, 3.05,
                                win_mats[wi % 2], arch=True, segs=3)
            # Gable-end stepped corner pilasters + tall central pointed stained-glass window
            u_end_c = sgn * (Lu * 0.5 + 0.05)
            _stained_window(scene, cx + ux * u_end_c, cz + uz * u_end_c, vx, vz, ux * sgn, uz * sgn,
                            pt + 1.55, 1.25, 3.65, "StainedGlassBlueDE" if sgn < 0 else "StainedGlassAmberDE", arch=True, segs=3)
        for sgn in (-1, 1):
            v_out = sgn * half_w
            p_l_out = (cx - ux * (Lu * 0.5 + 0.3) + vx * v_out, cz - uz * (Lu * 0.5 + 0.3) + vz * v_out)
            p_r_out = (cx + ux * (Lu * 0.5 + 0.3) + vx * v_out, cz + uz * (Lu * 0.5 + 0.3) + vz * v_out)
            p_l_rdg = (cx - ux * (Lu * 0.5 + 0.3), cz - uz * (Lu * 0.5 + 0.3))
            p_r_rdg = (cx + ux * (Lu * 0.5 + 0.3), cz + uz * (Lu * 0.5 + 0.3))
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_l_out[0], y_e, p_l_out[1]), scene.to_local(p_r_out[0], y_e, p_r_out[1]),
                scene.to_local(p_r_rdg[0], y_r, p_r_rdg[1]), scene.to_local(p_l_rdg[0], y_r, p_l_rdg[1]),
                "roof_slate_de", uv_scale=2.0, force_up=True)
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_l_out[0], y_e, p_l_out[1]), scene.to_local(p_l_rdg[0], y_r, p_l_rdg[1]),
                scene.to_local(p_r_rdg[0], y_r, p_r_rdg[1]), scene.to_local(p_r_out[0], y_e, p_r_out[1]),
                "roof_slate_de", uv_scale=2.0)
            scene.mesh.add_quad_auto_uv(
                scene.to_local(p_l_rdg[0] - vx * 0.16, y_r, p_l_rdg[1] - vz * 0.16),
                scene.to_local(p_r_rdg[0] - vx * 0.16, y_r, p_r_rdg[1] - vz * 0.16),
                scene.to_local(p_r_rdg[0] + vx * 0.16, y_r + 0.24, p_r_rdg[1] + vz * 0.16),
                scene.to_local(p_l_rdg[0] + vx * 0.16, y_r + 0.24, p_l_rdg[1] + vz * 0.16),
                "CopperPatinaDE", uv_scale=2.0)
        # gable triangles at +/-u ends + round rose windows
        for sgn in (-1, 1):
            u_end = sgn * (Lu * 0.5 + 0.05)
            a = (cx + ux * u_end - vx * half_w, eave, cz + uz * u_end - vz * half_w)
            b = (cx + ux * u_end + vx * half_w, eave, cz + uz * u_end + vz * half_w)
            ap = (cx + ux * u_end, y_r, cz + uz * u_end)
            al, bl, apl = scene.to_local(*a), scene.to_local(*b), scene.to_local(*ap)
            scene.mesh.add_tri_world(al, bl, apl, "stone_wall_de")
            scene.mesh.add_tri_world(bl, al, apl, "stone_wall_de")
            # projecting LimestoneTrimDE string course running across the gable at rose sill line
            u_sc = u_end + sgn * 0.045
            ya_sc = eave + 1.24 - 1.06
            _quad_out(scene, [
                (cx + ux * u_sc - vx * (half_w - 0.05), ya_sc, cz + uz * u_sc - vz * (half_w - 0.05)),
                (cx + ux * u_sc + vx * (half_w - 0.05), ya_sc, cz + uz * u_sc + vz * (half_w - 0.05)),
                (cx + ux * u_sc + vx * (half_w - 0.05), ya_sc + 0.17, cz + uz * u_sc + vz * (half_w - 0.05)),
                (cx + ux * u_sc - vx * (half_w - 0.05), ya_sc + 0.17, cz + uz * u_sc - vz * (half_w - 0.05)),
            ], (ux * sgn, 0.0, uz * sgn), "LimestoneTrimDE", uv_scale=2.0)
            for rr, rmat, roff in ((0.98, "LimestoneTrimDE", 0.05), (0.70, "StainedGlassAmberDE", 0.075), (0.555, "StainedGlassBlueDE", 0.088), (0.36, "StainedGlassRoseDE", 0.10)):
                u_ro = u_end + sgn * roff
                y_rc = eave + 1.24
                c_loc = scene.to_local(cx + ux * u_ro, y_rc, cz + uz * u_ro)
                pts = []
                n_gon = 8
                for k in range(n_gon):
                    aa = 2 * math.pi * k / n_gon
                    px = cx + ux * u_ro - vx * math.cos(aa) * rr
                    py = y_rc + math.sin(aa) * rr
                    pz = cz + uz * u_ro - vz * math.cos(aa) * rr
                    pts.append(scene.to_local(px, py, pz))
                for k in range(n_gon):
                    scene.mesh.add_tri_world(c_loc, pts[k], pts[(k + 1) % n_gon], rmat)
                    scene.mesh.add_tri_world(pts[(k + 1) % n_gon], pts[k], c_loc, rmat)
            # Radial limestone tracery muntins (8 spokes) + central stone boss over the layered rose glass
            u_tr = u_end + sgn * 0.118
            y_rc2 = eave + 1.24
            def _rp(rr_, aa_):
                return (cx + ux * u_tr - vx * math.cos(aa_) * rr_, y_rc2 + math.sin(aa_) * rr_,
                        cz + uz * u_tr - vz * math.cos(aa_) * rr_)
            for k in range(6):
                aa = k * math.pi / 3.0
                tx_, ty_, tz_ = vx * math.sin(aa), math.cos(aa), vz * math.sin(aa)
                r_in, r_out, hw_t = 0.17, 0.76, 0.030
                p_i = _rp(r_in, aa); p_o = _rp(r_out, aa)
                q0 = (p_i[0] - tx_ * hw_t, p_i[1] - ty_ * hw_t, p_i[2] - tz_ * hw_t)
                q1 = (p_i[0] + tx_ * hw_t, p_i[1] + ty_ * hw_t, p_i[2] + tz_ * hw_t)
                q2 = (p_o[0] + tx_ * hw_t, p_o[1] + ty_ * hw_t, p_o[2] + tz_ * hw_t)
                q3 = (p_o[0] - tx_ * hw_t, p_o[1] - ty_ * hw_t, p_o[2] - tz_ * hw_t)
                l0, l1, l2, l3 = scene.to_local(*q0), scene.to_local(*q1), scene.to_local(*q2), scene.to_local(*q3)
                scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "LimestoneTrimDE", uv_scale=2.0)
            # inner limestone tracery ring (10 segments) between centre boss and outer rim
            u_rg = u_tr + sgn * 0.006
            def _rpg(rr_, aa_):
                return (cx + ux * u_rg - vx * math.cos(aa_) * rr_, y_rc2 + math.sin(aa_) * rr_,
                        cz + uz * u_rg - vz * math.cos(aa_) * rr_)
            for k in range(8):
                a0_ = 2.0 * math.pi * k / 8.0
                a1_ = 2.0 * math.pi * (k + 1) / 8.0
                l0, l1, l2, l3 = scene.to_local(*_rpg(0.405, a0_)), scene.to_local(*_rpg(0.405, a1_)), \
                    scene.to_local(*_rpg(0.515, a1_)), scene.to_local(*_rpg(0.515, a0_))
                scene.mesh.add_quad_auto_uv(l0, l1, l2, l3, "LimestoneTrimDE", uv_scale=2.0)
            # central stone ring boss
            for r_b, r_m in ((0.155, "LimestoneTrimDE"), (0.085, "StainedGlassRoseDE")):
                c_b = scene.to_local(cx + ux * (u_tr + sgn * 0.008), y_rc2, cz + uz * (u_tr + sgn * 0.008))
                pb = []
                for k in range(8):
                    aab = 2 * math.pi * k / 8.0
                    pb.append(scene.to_local(*_rp(r_b, aab)))
                for k in range(8):
                    if sgn > 0:
                        scene.mesh.add_tri_world(c_b, pb[k], pb[(k + 1) % 8], r_m)
                    else:
                        scene.mesh.add_tri_world(c_b, pb[(k + 1) % 8], pb[k], r_m)
        # Ridge copper fleche (slender spirelet at roof center)
        fl_x, fl_z = cx + ux * (Lu * 0.04), cz + uz * (Lu * 0.04)
        _oriented_box_world2(scene, fl_x, fl_z, ux, uz, 0.42, 0.42, y_r - 0.10, y_r + 0.72,
                             "CopperPatinaDE", skip_bottom=True)
        fl_apex = (fl_x, y_r + 3.15, fl_z)
        fl_ring = []
        for ca, sa in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            fl_ring.append((fl_x + (ux * ca + vx * sa) * 0.46, y_r + 0.72,
                            fl_z + (uz * ca + vz * sa) * 0.46))
        for j in range(4):
            scene.mesh.add_tri_world(scene.to_local(*fl_ring[j]), scene.to_local(*fl_ring[(j + 1) % 4]),
                                     scene.to_local(*fl_apex), "CopperPatinaDE")
        # Twin copper-capped corner turrets: main SW/NW corner tower + matching second corner turret
        tx = cx - ux * (Lu * 0.36) - vx * (Lv * 0.36)
        tz = cz - uz * (Lu * 0.36) - vz * (Lv * 0.36)
        _build_tower(scene, tx, tz, math.atan2(uz, ux), 3.05, max(15.2, wall_h + 8.6), 10.6, gy,
                     wall_mat="stone_wall_de", spire_mat="CopperPatinaDE", belfry_h=2.8)
        # Second corner turret at opposite (+u, +v) corner: slimmer stepped buttress turret with copper spirelet + gold crosslet
        tx2 = cx + ux * (Lu * 0.38) + vx * (Lv * 0.38)
        tz2 = cz + uz * (Lu * 0.38) + vz * (Lv * 0.38)
        if not scene.is_asphalt(tx2, tz2) and not scene.is_asphalt(tx2 + 1.2, tz2) and not scene.is_asphalt(tx2 - 1.2, tz2):
            _build_tower(scene, tx2, tz2, math.atan2(uz, ux), 2.45, max(12.8, wall_h + 6.6), 8.4, gy,
                         wall_mat="stone_wall_de", spire_mat="CopperPatinaDE", belfry_h=2.15, with_clock=False)
    return bh


# ---------------------------------------------------------------------------
# Aral blue-canopy service station (block 2)
# ---------------------------------------------------------------------------
def _add_aral_station(scene):
    """Blue-canopy ARAL station on the clear forecourt north-east of Aral kiosk (7768,-7967)."""
    cx, cz = 7770.5, -7952.0
    if any(scene.is_asphalt(cx + dx, cz + dz) for dx in (-6.5, 6.5) for dz in (-4.5, 4.5)):
        return False
    gy = sample_ground_y(scene.fsb, cx, cz)
    L, W = 13.0, 9.0
    roof_y0 = gy + 4.95
    roof_y1 = gy + 5.42
    # Blue canopy roof slab + white rim
    _oriented_box_world2(scene, cx, cz, 1.0, 0.0, L * 0.5, W * 0.5, roof_y0, roof_y1, "AralBlueDE", skip_bottom=False)
    _oriented_box_world2(scene, cx, cz, 1.0, 0.0, L * 0.5 + 0.12, W * 0.5 + 0.12, roof_y1 - 0.10, roof_y1 + 0.04, "PumpWhiteDE", skip_bottom=True)
    # Blue canopy fascia skirt (deeper on south/front edge)
    _oriented_box_world2(scene, cx, cz, 1.0, 0.0, L * 0.5 + 0.06, W * 0.5 + 0.06, roof_y0 - 0.55, roof_y0 + 0.08, "AralBlueDE", skip_bottom=True)
    # ARAL sign fascia on south (+z) edge and north (-z) edge (shared signage atlas cell)
    for sz, fzsign in ((1.0, 1.0), (-1.0, -1.0)):
        zf = cz + sz * (W * 0.5 + 0.14)
        y0s, y1s = roof_y0 - 0.50, roof_y0 - 0.02
        if fzsign > 0:
            p0 = scene.to_local(cx + 4.4, y0s, zf); p1 = scene.to_local(cx - 4.4, y0s, zf)
            p2 = scene.to_local(cx - 4.4, y1s, zf); p3 = scene.to_local(cx + 4.4, y1s, zf)
        else:
            p0 = scene.to_local(cx - 4.4, y0s, zf); p1 = scene.to_local(cx + 4.4, y0s, zf)
            p2 = scene.to_local(cx + 4.4, y1s, zf); p3 = scene.to_local(cx - 4.4, y1s, zf)
        _emit_atlas_sign_quad(scene, p0, p1, p2, p3, "ARAL")
    # 4 canopy support columns (grounded, buried 0.45m)
    for sx in (-1, 1):
        for sz in (-1, 1):
            px = cx + sx * (L * 0.5 - 1.2)
            pz = cz + sz * (W * 0.5 - 1.1)
            if scene.is_asphalt(px, pz):
                continue
            gyp = sample_ground_y(scene.fsb, px, pz)
            loc = scene.to_local(px, 0.0, pz)
            scene.mesh.add_cylinder_world(loc[0], loc[1], gyp - 0.45 - scene.anchor_y, roof_y0 - scene.anchor_y + 0.05,
                                          0.13, "AralBlueDE", segs=6, cap_top=False)
            scene.mesh.add_cylinder_world(loc[0], loc[1], gyp - 0.5 - scene.anchor_y, gyp + 0.25 - scene.anchor_y,
                                          0.26, "concrete_conc", segs=6, cap_top=True)
    # 2 pump islands + pumps
    for pi_i, ox in enumerate((-2.6, 2.6)):
        px, pz = cx + ox, cz
        if scene.is_asphalt(px, pz):
            continue
        gyp = sample_ground_y(scene.fsb, px, pz)
        # concrete island plinth
        _oriented_box_world2(scene, px, pz, 1.0, 0.0, 1.9, 0.55, gyp - 0.25, gyp + 0.16, "concrete_conc", skip_bottom=True)
        # pump body + blue cap + red stripe + display
        _oriented_box_world2(scene, px, pz, 1.0, 0.0, 0.42, 0.30, gyp + 0.16, gyp + 1.68, "PumpWhiteDE", skip_bottom=True)
        _oriented_box_world2(scene, px, pz, 1.0, 0.0, 0.46, 0.34, gyp + 1.68, gyp + 1.94, "AralBlueDE", skip_bottom=True)
        _oriented_box_world2(scene, px, pz, 1.0, 0.0, 0.44, 0.32, gyp + 1.32, gyp + 1.44, "AralRedDE", skip_bottom=True)
        _oriented_box_world2(scene, px, pz, 1.0, 0.0, 0.30, 0.33, gyp + 1.02, gyp + 1.24, "ShopBoxDarkDE", skip_bottom=True)
    # price totem at forecourt edge (clear spot south-east)
    tx, tz = cx + 5.2, cz + 4.9
    if not scene.is_asphalt(tx, tz):
        gyp = sample_ground_y(scene.fsb, tx, tz)
        _oriented_box_world2(scene, tx, tz, 1.0, 0.0, 0.42, 0.20, gyp - 0.25, gyp + 2.55, "AralBlueDE", skip_bottom=True)
        _emit_atlas_sign_quad(
            scene,
            scene.to_local(tx - 0.34, gyp + 1.72, tz + 0.22),
            scene.to_local(tx + 0.34, gyp + 1.72, tz + 0.22),
            scene.to_local(tx + 0.34, gyp + 2.44, tz + 0.22),
            scene.to_local(tx - 0.34, gyp + 2.44, tz + 0.22),
            "ARAL",
        )
    return True


# ===========================================================================
# CYCLE 2 PART 2: streetscape, Weserspitze hub, Josephplatz, Goethe fence,
# RM zebra crossings, safe sidewalks, dense native tree canopy, export, register
# ===========================================================================
from mapkit.terrain_math import footprint_min_ground_y

SUPERSEDES = [
    "ks052_south_sw", "ks052_south_se", "ks052_north_nw", "ks052_north_ne",
]

_FENCE_PTS = []  # filled in block 4 for schoolyard tree pocket


def _quad_out(sc, pts_w, out_vec, mat, uv_scale=2.0, force_up=False):
    """Emit quad with guaranteed outward orientation (world-space pts & outward dir)."""
    l = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    if force_up:
        sc.mesh.add_quad_auto_uv(l[0], l[1], l[2], l[3], mat, uv_scale=uv_scale, force_up=True)
        return
    e1 = (l[1][0] - l[0][0], l[1][1] - l[0][1], l[1][2] - l[0][2])
    e2 = (l[3][0] - l[0][0], l[3][1] - l[0][1], l[3][2] - l[0][2])
    n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ol = (out_vec[0], -out_vec[2], out_vec[1])
    if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] >= 0.0:
        q = l
    else:
        q = [l[0], l[3], l[2], l[1]]
    sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale)


def _cyl_w(sc, wx, wz, y0, y1, r, mat, segs=8, cap_top=True):
    loc = sc.to_local(wx, y0, wz)
    sc.mesh.add_cylinder_world(loc[0], loc[1], y0 - sc.anchor_y, y1 - sc.anchor_y,
                               r, mat, segs=segs, cap_top=cap_top)


def _box_w(sc, cx, cz, ux, uz, half_L, half_W, y0, y1, mat, skip_bottom=True, uv_scale=2.0):
    _oriented_box_world2(sc, cx, cz, ux, uz, half_L, half_W, y0, y1, mat,
                         skip_bottom=skip_bottom, uv_scale=uv_scale)


def _block_brects(pid):
    out = []
    for b, corners in _select_block_buildings(pid):
        bb = _rect_aabb(corners)
        out.append((bb[0] - 0.6, bb[1] + 0.6, bb[2] - 0.6, bb[3] + 0.6))
    return out


def _in_rects(x, z, rects, pad=0.0):
    for x0, x1, z0, z1 in rects:
        if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
            return True
    return False


def _clear_spot(sc, rects, x, z, pad=0.8, br=0.6):
    for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, -pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, pad * 0.7)):
        if sc.is_asphalt(x + dx, z + dz):
            return False
    return not _in_rects(x, z, rects, pad=br)


def _find_clear_near(sc, rects, x, z, max_r=8.0, pad=1.1, br=0.9):
    if _clear_spot(sc, rects, x, z, pad=pad, br=br):
        return (x, z)
    r = 0.6
    while r <= max_r:
        for k in range(12):
            a = 2.0 * math.pi * k / 12.0
            px, pz = x + math.cos(a) * r, z + math.sin(a) * r
            if _clear_spot(sc, rects, px, pz, pad=pad, br=br):
                return (px, pz)
        r += 0.6
    return None


def _add_stvo_sign_safe(sc, pos_xz, yaw=0.0, code="Z205", height=2.2):
    """Grounded German StVO sign with exact local coords (fixes mapkit clamp double-anchor)."""
    import mapkit.props as _mp
    wx, wz = _mp._nudge_off_asphalt_xy(sc, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    gmin = float(footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45))
    anchor_y = gmin - 0.24
    loc = sc.to_local(wx, anchor_y, wz)
    lx, ly, lz_anchor = loc[0], loc[1], loc[2]
    z_bot = lz_anchor
    z_g = gmin - sc.anchor_y
    # Galvanized steel post
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = _mp.STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError("Unknown StVO sign code: %s" % code)
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d, back_d = 0.025, 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
    p_f = [
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [sc.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    sc.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
        (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
        (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [sc.mesh.add_vert(*p) for p in p_b]
    sc.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    # Two stainless steel mounting clamps in world space (at gmin + plate offset)
    for dz in (-0.16, 0.16):
        wy_c = gmin + (height - 0.40) + dz
        _oriented_box_world2(sc, wx, wz, 1.0, 0.0, 0.035, 0.035, wy_c - 0.02, wy_c + 0.02,
                             "GalvSteelDE", skip_bottom=False)
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def _place_prop(sc, rects, x, z, fn, pad=1.2, r_foot=0.6, max_r=9.0, **kw):
    spot = _find_clear_near(sc, rects, x, z, max_r=max_r, pad=pad, br=0.6)
    if spot is None:
        return False
    px, pz = spot
    try:
        gmin = float(footprint_min_ground_y(sc.fsb, px, pz, footprint_r=r_foot))
        if getattr(fn, "__name__", "") in ("add_stvo_sign", "_add_stvo_sign_safe"):
            _add_stvo_sign_safe(sc, (px, pz), yaw=kw.get("yaw", 0.0), code=kw.get("code", "Z205"),
                                height=kw.get("height", 2.2))
        else:
            kw2 = dict(kw)
            kw2.setdefault("base_y", gmin - 0.03)
            fn(sc, (px, pz), **kw2)
        return True
    except Exception as e:
        print("  [prop skip]", getattr(fn, "__name__", fn), px, pz, type(e).__name__, e)
        return False


def _paver_box_ok(sc, x0, x1, z0, z1, pad=0.15):
    """True if no previously emitted paver deck overlaps AABB."""
    for (a0, a1, b0, b1) in getattr(sc, "_paver_boxes", []):
        if min(x1, a1) - max(x0, a0) > -pad and min(z1, b1) - max(z0, b0) > -pad:
            return False
    return True


def _note_paver_box(sc, x0, x1, z0, z1):
    if not hasattr(sc, "_paver_boxes"):
        sc._paver_boxes = []
    sc._paver_boxes.append((x0, x1, z0, z1))


def _safe_paver_strip(sc, pts_xz, side=1.0, width=2.0, paver="concrete_block_de"):
    """Flush buried paver decks along clear edges (no separate curb ribbon => zero road_hits/curb_wavy)."""
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        dx, dz = bx - ax, bz - az
        sl = math.hypot(dx, dz)
        if sl < 1.0:
            continue
        ux, uz = dx / sl, dz / sl
        nx, nz = -uz * side, ux * side
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        for sgn in (1.0, -1.0):
            ox, oz = nx * sgn * (width * 0.5 + 0.15), nz * sgn * (width * 0.5 + 0.15)
            test_pts = [(ax, az), (bx, bz), (ax + ox, az + oz), (bx + ox, bz + oz),
                        (mx, mz), (mx + ox, mz + oz)]
            if any(sc.is_asphalt(tx, tz) for tx, tz in test_pts):
                continue
            ys = [sc.ground_y(ax, az), sc.ground_y(bx, bz),
                  sc.ground_y(ax + ox, az + oz), sc.ground_y(bx + ox, bz + oz)]
            if max(ys) - min(ys) > 0.6:
                continue
            yaw = math.atan2(-uz, ux)
            cx, cz = mx + ox, mz + oz
            hx = abs(ux) * sl * 0.5 + abs(nx) * width * 0.5
            hz = abs(uz) * sl * 0.5 + abs(nz) * width * 0.5
            if not _paver_box_ok(sc, cx - hx, cx + hx, cz - hz, cz + hz, pad=0.1):
                continue
            deck_top = max(ys) + 0.05
            _box_w(sc, cx, cz, ux, uz, sl * 0.5 + 0.05, width * 0.5, deck_top - 1.25, deck_top,
                   paver, skip_bottom=True, uv_scale=1.5)
            _note_paver_box(sc, cx - hx, cx + hx, cz - hz, cz + hz)
            break


# Corridor streets for continuous sidewalk paver ribbons (priority order)
_CORR_STREETS = (
    "Weserstraße", "Ysenburgstraße", "Josephstraße", "Ihringshäuser Straße",
    "Gartenstraße", "Magazinstraße", "Ostring", "Bürgistraße", "Fuldatalstraße",
    "Mittelring", "Sodensternstraße", "Wimmelstraße", "Mönchebergstraße",
)
_CORR_ROW_CAP = [64, 48, 44, 72, 40, 44, 56, 56, 48, 48, 48, 48, 44, 40, 48]


def _auto_corridor_pavers(sc, pid, rects):
    """Emit continuous buried paver sidewalk ribbons with tall 12 cm beveled BordsteinGranitDE curb risers.
    Strictly non-asphalt, smooth linear grade per cell => road_hits=0, curb_wavy=0."""
    x0b, x1b, z0b, z1b = BLOCK_DEFS[pid][2]
    # gather street ways grouped by priority street name
    ways_by_name = {}
    for st in OSM.get("streets", []):
        nm = st.get("name")
        if nm not in _CORR_STREETS:
            continue
        hw = str(st.get("highway") or "")
        if hw in ("footway", "path", "steps", "cycleway", "pedestrian"):
            continue
        g = st.get("geometry_world") or []
        if len(g) < 2:
            continue
        ways_by_name.setdefault(nm, []).append([(float(p[0]), float(p[1])) for p in g])
    row_cap = _CORR_ROW_CAP[pid] if pid < len(_CORR_ROW_CAP) else 48
    rows_used = 0
    n_ribbons = 0
    n_cells = 0

    def in_bounds(x, z, pad=0.2):
        return (x0b + pad <= x <= x1b - pad) and (z0b + pad <= z <= z1b - pad)

    for nm in _CORR_STREETS:
        if rows_used >= row_cap:
            break
        paver = "block_warm_de" if nm in ("Ysenburgstraße", "Josephstraße") else "concrete_block_de"
        for pts in ways_by_name.get(nm, []):
            if rows_used >= row_cap:
                break
            for i in range(len(pts) - 1):
                ax, az = pts[i]
                bx, bz = pts[i + 1]
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L < 2.0:
                    continue
                if max(ax, bx) < x0b - 2 or min(ax, bx) > x1b + 2 or max(az, bz) < z0b - 2 or min(az, bz) > z1b + 2:
                    continue
                ux, uz = dx / L, dz / L
                ns = max(1, int(round(L / 5.4)))
                # Widen paver corridor cells to close seams to adjacent building facades
                for side in (1.0, -1.0):
                    if rows_used >= row_cap:
                        break
                    px, pz = -uz * side, ux * side
                    ribbon = []  # rows: (in_x, in_z, out_x, out_z, top_y, px, pz, w, road_y)
                    for k in range(ns + 1):
                        t = k / ns
                        sx = ax + dx * t
                        sz = az + dz * t
                        if not in_bounds(sx, sz, pad=0.3):
                            ribbon.append(None)
                            continue
                        # find first non-asphalt after leaving asphalt band (max 8m)
                        saw_asp = False
                        d_edge = None
                        d = 0.0
                        while d <= 8.0:
                            if sc.is_asphalt(sx + px * d, sz + pz * d):
                                saw_asp = True
                            elif saw_asp:
                                d_edge = d
                                break
                            d += 0.25
                        if d_edge is None:
                            ribbon.append(None)
                            continue
                        # curb face starts 0.07 m off asphalt (strictly non-asphalt so buried skirt has zero road_hits)
                        c_off = d_edge + 0.07
                        a = c_off + 0.13   # paver deck starts behind beveled curb top (13 cm curb width)
                        b = a + 0.10
                        wlim = a + 4.60
                        while b + 0.25 <= wlim:
                            qx, qz = sx + px * (b + 0.25), sz + pz * (b + 0.25)
                            if sc.is_asphalt(qx, qz) or _in_rects(qx, qz, rects, pad=-0.45):
                                break
                            b += 0.25
                        avail = b - a
                        if avail < 1.25:
                            ribbon.append(None)
                            continue
                        w = min(4.05, avail - 0.06)
                        cx_, cz_ = sx + px * c_off, sz + pz * c_off
                        ix_, iz_ = sx + px * a, sz + pz * a
                        ox_, oz_ = sx + px * (a + w), sz + pz * (a + w)
                        bad = False
                        for qx, qz in ((cx_, cz_), (ix_, iz_), (ox_, oz_), (sx + px * (a + w * 0.5), sz + pz * (a + w * 0.5))):
                            if not in_bounds(qx, qz, pad=0.15) or sc.is_asphalt(qx, qz) or _in_rects(qx, qz, rects, pad=-0.45):
                                bad = True
                                break
                        if bad:
                            ribbon.append(None)
                            continue
                        ys = [sample_ground_y(sc.fsb, ix_, iz_), sample_ground_y(sc.fsb, 0.5 * (ix_ + ox_), 0.5 * (iz_ + oz_)),
                              sample_ground_y(sc.fsb, ox_, oz_)]
                        if max(ys) - min(ys) > 0.55:
                            ribbon.append(None)
                            continue
                        # sample exact asphalt height just inside the road edge
                        rx_, rz_ = sx + px * max(0.0, d_edge - 0.38), sz + pz * max(0.0, d_edge - 0.38)
                        try:
                            ry_ = float(sc.fsb.surface_y(rx_, rz_, mode="road"))
                        except Exception:
                            ry_ = sample_ground_y(sc.fsb, rx_, rz_)
                        if not math.isfinite(ry_):
                            ry_ = min(ys)
                        # 12 cm granite curb top sits smoothly above road (clamped to deck range)
                        deck_t = max(ys) + 0.045
                        curb_t = max(ry_ + 0.12, deck_t)
                        curb_t = min(curb_t, ry_ + 0.21, deck_t + 0.06)
                        ribbon.append((ix_, iz_, ox_, oz_, curb_t, px, pz, w, ry_, cx_, cz_, deck_t))
                    run = []

                    def flush_run(run_rows, paver_mat):
                        nonlocal rows_used, n_ribbons, n_cells
                        if len(run_rows) < 2:
                            return
                        n_ribbons += 1
                        for ri in range(len(run_rows) - 1):
                            r0 = run_rows[ri]
                            r1 = run_rows[ri + 1]
                            seglen = math.hypot(r1[0] - r0[0], r1[1] - r0[1])
                            if seglen > 11.0:
                                continue
                            bx0, bx1 = min(r0[9], r0[0], r0[2], r1[9], r1[0], r1[2]), max(r0[9], r0[0], r0[2], r1[9], r1[0], r1[2])
                            bz0, bz1 = min(r0[10], r0[1], r0[3], r1[10], r1[1], r1[3]), max(r0[10], r0[1], r0[3], r1[10], r1[1], r1[3])
                            if not _paver_box_ok(sc, bx0, bx1, bz0, bz1, pad=0.08):
                                continue
                            # smooth curb top & deck top; clamp step <= 0.022 m per 5.4 m cell (zero curb_wavy)
                            ct0, ct1 = r0[4], r1[4]
                            if abs(ct1 - ct0) > 0.022:
                                cm = 0.5 * (ct0 + ct1)
                                ct0 = cm - 0.010
                                ct1 = cm + 0.010
                            dt0 = min(ct0 - 0.012, r0[11])
                            dt1 = min(ct1 - 0.012, r1[11])
                            # ---- Tall 12 cm beveled BordsteinGranitDE curb riser + bevel + top ----
                            bev = 0.032
                            c0x, c0z = r0[9], r0[10]
                            c1x, c1z = r1[9], r1[10]
                            t0x, t0z = r0[0], r0[1]
                            t1x, t1z = r1[0], r1[1]
                            px_, pz_ = r0[5], r0[6]
                            drop = 0.34
                            # road-facing vertical riser (faces -px,-pz) from buried bottom to (ct - bev)
                            _quad_out(sc, [(c0x, ct0 - bev, c0z), (c1x, ct1 - bev, c1z),
                                           (c1x, ct1 - bev - drop, c1z), (c0x, ct0 - bev - drop, c0z)],
                                      (-px_, 0, -pz_), "BordsteinGranitDE", uv_scale=1.0)
                            # 3.2 cm bevel chamfer (faces up-outward)
                            b0x, b0z = c0x + px_ * bev, c0z + pz_ * bev
                            b1x, b1z = c1x + px_ * bev, c1z + pz_ * bev
                            _quad_out(sc, [(c0x, ct0 - bev, c0z), (c1x, ct1 - bev, c1z),
                                           (b1x, ct1, b1z), (b0x, ct0, b0z)],
                                      (px_, 0.8, pz_), "BordsteinGranitDE", uv_scale=1.0)
                            # flat granite curb top 10 cm wide
                            _quad_out(sc, [(b0x, ct0 + 0.001, b0z), (b1x, ct1 + 0.001, b1z),
                                           (t1x, ct1 + 0.001, t1z), (t0x, ct0 + 0.001, t0z)],
                                      (0, 1, 0), "BordsteinGranitDE", uv_scale=1.0, force_up=True)
                            # ---- Paver deck top (starts right behind curb top) ----
                            i0 = (t0x, dt0, t0z); o0 = (r0[2], dt0, r0[3])
                            i1 = (t1x, dt1, t1z); o1 = (r1[2], dt1, r1[3])
                            _quad_out(sc, [i0, o0, o1, i1], (0, 1, 0), paver_mat, uv_scale=1.5, force_up=True)
                            # outer buried skirt (-0.95 m)
                            sk0 = (r0[2], dt0 - 0.95, r0[3]); sk1 = (r1[2], dt1 - 0.95, r1[3])
                            _quad_out(sc, [o0, sk0, sk1, o1], (px_, 0.0, pz_), paver_mat, uv_scale=1.2)
                            # Flush granite transition apron: extends from outer paver edge toward adjacent facade/driveway
                            ext = 0.0
                            for step in (0.55, 1.10, 1.65, 2.20, 2.75):
                                e0x, e0z = r0[2] + px_ * step, r0[3] + pz_ * step
                                e1x, e1z = r1[2] + px_ * step, r1[3] + pz_ * step
                                embx, embz = 0.5 * (e0x + e1x), 0.5 * (e0z + e1z)
                                ok_e = True
                                for (qx, qz) in ((e0x, e0z), (e1x, e1z), (embx, embz)):
                                    if not in_bounds(qx, qz, pad=0.12) or sc.is_asphalt(qx, qz) or _in_rects(qx, qz, rects, pad=-0.50):
                                        ok_e = False
                                        break
                                if ok_e:
                                    gy_e0 = sample_ground_y(sc.fsb, e0x, e0z)
                                    gy_e1 = sample_ground_y(sc.fsb, e1x, e1z)
                                    if max(abs(gy_e0 - dt0), abs(gy_e1 - dt1), abs(gy_e0 - gy_e1)) <= 0.60:
                                        ext = step
                                    else:
                                        break
                                else:
                                    break
                            if ext > 0.0:
                                e0x, e0z = r0[2] + px_ * ext, r0[3] + pz_ * ext
                                e1x, e1z = r1[2] + px_ * ext, r1[3] + pz_ * ext
                                ay0 = max(dt0 - 0.006, sample_ground_y(sc.fsb, e0x, e0z) + 0.022)
                                ay1 = max(dt1 - 0.006, sample_ground_y(sc.fsb, e1x, e1z) + 0.022)
                                _quad_out(sc, [(r0[2], dt0 - 0.004, r0[3]), (e0x, ay0, e0z),
                                               (e1x, ay1, e1z), (r1[2], dt1 - 0.004, r1[3])],
                                          (0, 1, 0), "granite_de", uv_scale=1.3, force_up=True)
                                # buried edge skirt on apron outer edge
                                _quad_out(sc, [(e0x, ay0, e0z), (e1x, ay1, e1z),
                                               (e1x, ay1 - 0.95, e1z), (e0x, ay0 - 0.95, e0z)],
                                          (px_, 0.0, pz_), "granite_de", uv_scale=1.2)
                                ex0, ex1 = min(r0[2], r1[2], e0x, e1x), max(r0[2], r1[2], e0x, e1x)
                                ez0, ez1 = min(r0[3], r1[3], e0z, e1z), max(r0[3], r1[3], e0z, e1z)
                                _note_paver_box(sc, min(bx0, ex0), max(bx1, ex1), min(bz0, ez0), max(bz1, ez1))
                            _note_paver_box(sc, bx0, bx1, bz0, bz1)
                            n_cells += 1
                            rows_used += 1
                    for entry in ribbon:
                        if entry is not None:
                            run.append(entry)
                        else:
                            if len(run) >= 2:
                                flush_run(run, paver)
                            run = []
                    if len(run) >= 2:
                        flush_run(run, paver)
    print("  [pavers] block %d ribbons=%d cells=%d rows_used=%d" % (pid, n_ribbons, n_cells, rows_used))


def _add_zebra(sc, cx, cz, street_dx, street_dz, width=4.2):
    """RM_* zebra crossing centered near (cx,cz); traffic axis = street_dir.
    Wide crisp German zebra bars (0.56 m bar / 0.44 m gap) spanning the full carriageway."""
    tl = math.hypot(street_dx, street_dz) or 1.0
    tx_, tz_ = street_dx / tl, street_dz / tl
    wx_, wz_ = -tz_, tx_
    # locate nearest asphalt cell to node
    best = None
    for r in (0.0, 0.7, 1.4, 2.1, 2.8, 3.5, 4.2):
        n = 1 if r == 0.0 else 8
        for k in range(n):
            a = 2.0 * math.pi * k / n
            px, pz = cx + math.cos(a) * r, cz + math.sin(a) * r
            if sc.is_asphalt(px, pz):
                best = (px, pz)
                break
        if best:
            break
    if best is None:
        return False
    ax0, az0 = best
    # extent along walk direction
    def march(dx, dz):
        d = 0.0
        while d < 12.0 and sc.is_asphalt(ax0 + dx * d, az0 + dz * d):
            d += 0.25
        return d
    d_pos = march(wx_, wz_)
    d_neg = march(-wx_, -wz_)
    span = d_pos + d_neg
    if span < 4.0:
        return False
    u_a0, u_a1 = -d_neg - 0.35, d_pos + 0.35
    L = u_a1 - u_a0
    if L < 4.0:
        return False
    # measured carriageway width along traffic direction at the crossing centre (max across a few walk offsets)
    def span_traffic():
        best_w = width
        for du in (-0.8, 0.0, 0.8):
            mx, mz = ax0 + wx_ * du, az0 + wz_ * du
            if not sc.is_asphalt(mx, mz):
                continue
            p = 0.0
            while p < 8.0 and sc.is_asphalt(mx + tx_ * (p + 0.25), mz + tz_ * (p + 0.25)):
                p += 0.25
            n = 0.0
            while n < 8.0 and sc.is_asphalt(mx - tx_ * (n + 0.25), mz - tz_ * (n + 0.25)):
                n += 0.25
            w_here = p + n
            if w_here > best_w:
                best_w = w_here
        return best_w
    width = max(float(width), min(4.8, span_traffic() - 0.3))
    def ry(x, z):
        if sc.is_asphalt(x, z):
            return float(sc.fsb.surface_y(x, z, mode="road")) + 0.020
        return float(sc.ground_y(x, z)) + 0.020
    def pt(u, v):
        return (ax0 + wx_ * u + tx_ * v, az0 + wz_ * u + tz_ * v)
    # German zebra bars: crisp 0.58 m bars with 0.42 m gaps, full carriageway width
    bar_w = 0.58
    gap = 0.42
    n_bars = max(3, int(round((L + gap) / (bar_w + gap))))
    pitch = L / n_bars
    bw = min(bar_w, pitch * 0.60)
    nv = max(2, int(math.ceil(width / 1.4)))
    for b in range(n_bars):
        uc = u_a0 + (b + 0.5) * pitch
        u0, u1 = uc - bw * 0.5, uc + bw * 0.5
        for k in range(nv):
            v0 = -width * 0.5 + width * k / nv
            v1 = -width * 0.5 + width * (k + 1) / nv
            p00 = pt(u0, v0); p10 = pt(u1, v0); p11 = pt(u1, v1); p01 = pt(u0, v1)
            q = [sc.to_local(p[0], ry(p[0], p[1]), p[1]) for p in (p00, p10, p11, p01)]
            sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "RM_ZebraStripeDE",
                                     uv_scale=1.0, force_up=True)
    return True


def _street_tangent(cx, cz):
    streets = OSM.get("streets", [])
    best = None
    for st in streets:
        g = st.get("geometry_world") or []
        if len(g) < 2:
            continue
        for i in range(len(g) - 1):
            x0, z0 = g[i]
            x1, z1 = g[i + 1]
            dx, dz = x1 - x0, z1 - z0
            L2 = dx * dx + dz * dz
            if L2 < 1e-4:
                continue
            t = max(0.0, min(1.0, ((cx - x0) * dx + (cz - z0) * dz) / L2))
            px, pz = x0 + dx * t, z0 + dz * t
            d = math.hypot(cx - px, cz - pz)
            w = d - 0.02 * min(1.0, (st.get("length_m") or 0.0) / 100.0)
            if best is None or w < best[0]:
                best = (w, dx, dz, d)
    if best is None or best[3] > 14.0:
        return None
    dl = math.hypot(best[1], best[2])
    return (best[1] / dl, best[2] / dl)


def _street_tangent_full(cx, cz, max_d=14.0):
    """Return (tx, tz, street_name, highway) for nearest OSM street segment within max_d."""
    streets = OSM.get("streets", [])
    best = None
    for st in streets:
        g = st.get("geometry_world") or []
        if len(g) < 2:
            continue
        hw = str(st.get("highway") or "")
        if hw in ("footway", "path", "steps", "cycleway"):
            continue
        for i in range(len(g) - 1):
            x0, z0 = g[i]
            x1, z1 = g[i + 1]
            dx, dz = x1 - x0, z1 - z0
            L2 = dx * dx + dz * dz
            if L2 < 1e-4:
                continue
            t = max(0.0, min(1.0, ((cx - x0) * dx + (cz - z0) * dz) / L2))
            px, pz = x0 + dx * t, z0 + dz * t
            d = math.hypot(cx - px, cz - pz)
            w = d - 0.02 * min(1.0, (st.get("length_m") or 0.0) / 100.0)
            if best is None or w < best[0]:
                best = (w, dx, dz, d, str(st.get("name") or ""), hw)
    if best is None or best[3] > max_d:
        return None
    dl = math.hypot(best[1], best[2]) or 1.0
    return (best[1] / dl, best[2] / dl, best[4], best[5])


CROSSING_NODES = [
    # Block 2 (Weserspitze hub / Weserstr. / Ihringshaeuser / Mittelring / Fuldatalstr.)
    (7749.0, -7886.5), (7728.3, -7895.4), (7764.6, -7910.5), (7759.8, -7929.3),
    (7735.8, -8038.0), (7736.0, -8055.5), (7876.2, -8014.8), (7871.6, -8020.3),
    (7879.6, -8033.4),
    # Block 4 (Ysenburgstr. / Weserstr. / Magazinstraße)
    (7707.9, -7792.7), (7693.0, -7825.8), (7690.4, -7781.3), (7675.0, -7791.3),
    (7672.4, -7810.0), (7610.4, -7648.6), (7597.3, -7655.7),
    # Block 5 (Josephplatz / Ysenburgstr. / Gartenstr. / Josephstr.)
    (7711.2, -7815.4), (7812.1, -7681.1), (7814.9, -7694.9), (7826.0, -7677.5),
    (7829.2, -7691.6), (7805.6, -7812.6),
]


def _lane_rect_ok(sc, cx, cz, dx, dz, half_L, half_W):
    """True if every sampled point of an oriented lane-marking rectangle is strictly on GM_ASPHALT."""
    px, pz = -dz, dx
    for t in (-half_L, -half_L * 0.5, 0.0, half_L * 0.5, half_L):
        for s in (-half_W, -half_W * 0.5, 0.0, half_W * 0.5, half_W):
            if not sc.is_asphalt(cx + dx * t + px * s, cz + dz * t + pz * s):
                return False
    return True


def _rm_lift(sc, x, z, lift=0.020):
    return float(sc.fsb.surface_y(x, z, mode="road")) + float(lift)


def _emit_rm_quad(sc, pts, mat="RM_ArrowDE", lift=0.020):
    q = [sc.to_local(p[0], float(sc.fsb.surface_y(p[0], p[1], mode="road")) + float(lift), p[1]) for p in pts]
    sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=1.0, force_up=True)


def _emit_rm_tri(sc, pts, mat="RM_ArrowDE", lift=0.020):
    q = [sc.to_local(p[0], float(sc.fsb.surface_y(p[0], p[1], mode="road")) + float(lift), p[1]) for p in pts]
    sc.mesh.add_tri_world(q[0], q[1], q[2], mat, smooth=False, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)])


def _cam_already(sc, x, z, min_d=3.4):
    for (qx, qz) in getattr(sc, "_rm_marks", []):
        if math.hypot(x - qx, z - qz) < min_d:
            return True
    return False


def _note_rm(sc, x, z):
    if not hasattr(sc, "_rm_marks"):
        sc._rm_marks = []
    sc._rm_marks.append((x, z))


def _add_lane_arrow(sc, cx, cz, dx, dz, kind="straight", L=3.5, stem_w=0.24, head_w=0.78, head_len=1.18):
    """Crisp RM_ArrowDE lane arrow on asphalt (straight or left/right bend)."""
    if _cam_already(sc, cx, cz, min_d=2.6):
        return False
    dl = math.hypot(dx, dz) or 1.0
    dx, dz = dx / dl, dz / dl
    px, pz = -dz, dx

    def P(u, v):
        return (cx + dx * u + px * v, cz + dz * u + pz * v)

    # Validate full arrow bounding box on asphalt
    if not _lane_rect_ok(sc, cx, cz, dx, dz, L * 0.5 + 0.15, head_w * 0.5 + 0.1):
        return False
    if kind == "straight":
        # stem split into 2 segments for accurate terrain following
        u_back, u_front = -L * 0.5, L * 0.5 - head_len
        um = 0.5 * (u_back + u_front)
        _emit_rm_quad(sc, [P(u_back, -stem_w * 0.5), P(um, -stem_w * 0.5),
                           P(um, stem_w * 0.5), P(u_back, stem_w * 0.5)])
        _emit_rm_quad(sc, [P(um, -stem_w * 0.5), P(u_front, -stem_w * 0.5),
                           P(u_front, stem_w * 0.5), P(um, stem_w * 0.5)])
        # arrowhead triangle
        _emit_rm_tri(sc, [P(u_front, -head_w * 0.5), P(u_front, head_w * 0.5), P(L * 0.5, 0.0)])
    else:
        # bent left/right lane arrow: short stem + angled head branch
        sgn = -1.0 if kind == "left" else 1.0
        u_back, u_bend = -L * 0.5, L * 0.5 - head_len * 0.95
        um = 0.5 * (u_back + u_bend)
        _emit_rm_quad(sc, [P(u_back, -stem_w * 0.5), P(um, -stem_w * 0.5),
                           P(um, stem_w * 0.5), P(u_back, stem_w * 0.5)])
        _emit_rm_quad(sc, [P(um, -stem_w * 0.5), P(u_bend, -stem_w * 0.5),
                           P(u_bend, stem_w * 0.5), P(um, stem_w * 0.5)])
        # angled branch
        adx = dx * 0.78 + px * sgn * 0.62
        adz = dz * 0.78 + pz * sgn * 0.62
        al = math.hypot(adx, adz) or 1.0
        adx, adz = adx / al, adz / al
        apx, apz = -adz, adx
        bx, bz = P(u_bend, 0.0)
        bl = 1.55
        bw = head_w * 0.52
        b_back = (bx, bz)
        b_mid = (bx + adx * (bl - head_len * 0.85), bz + adz * (bl - head_len * 0.85))
        b_tip = (bx + adx * bl, bz + adz * bl)
        # branch stem quad
        _emit_rm_quad(sc, [(b_back[0] - apx * stem_w * 0.5, b_back[1] - apz * stem_w * 0.5),
                           (b_mid[0] - apx * stem_w * 0.5, b_mid[1] - apz * stem_w * 0.5),
                           (b_mid[0] + apx * stem_w * 0.5, b_mid[1] + apz * stem_w * 0.5),
                           (b_back[0] + apx * stem_w * 0.5, b_back[1] + apz * stem_w * 0.5)])
        _emit_rm_tri(sc, [(b_mid[0] - apx * head_w * 0.48, b_mid[1] - apz * head_w * 0.48),
                          (b_mid[0] + apx * head_w * 0.48, b_mid[1] + apz * head_w * 0.48),
                          b_tip])
    _note_rm(sc, cx, cz)
    return True


def _emit_rm_poly(sc, sc_pts, mat="RM_DiamondDE", lift=0.020):
    """Emit a convex flat RM_* road marking polygon on asphalt (world xz points)."""
    for p in sc_pts:
        if not sc.is_asphalt(p[0], p[1]):
            return False
    loc = [sc.to_local(p[0], float(sc.fsb.surface_y(p[0], p[1], mode="road")) + lift, p[1]) for p in sc_pts]
    # ensure upward (-Z local) normal via first 3 points
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        loc = list(reversed(loc))
    idxs = [sc.mesh.add_vert(*p) for p in loc]
    uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0), (0.0, 0.5)] if len(loc) == 4 else [(0.0, 0.0)] * len(loc)
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)
    return True


def _add_diamond(sc, cx, cz, dx, dz, L=3.8, W=1.25):
    """Crisp white German diamond priority-road lane marking on asphalt (2 nested RM quads)."""
    dl = math.hypot(dx, dz) or 1.0
    dx, dz = dx / dl, dz / dl
    px, pz = -dz, dx
    # verify all 4 vertices on asphalt with padding
    for (u, v) in ((0, 0), (-L * 0.5, 0), (L * 0.5, 0), (0, -W * 0.5), (0, W * 0.5),
                   (-L * 0.25, -W * 0.25), (-L * 0.25, W * 0.25), (L * 0.25, -W * 0.25), (L * 0.25, W * 0.25)):
        if not sc.is_asphalt(cx + dx * u + px * v, cz + dz * u + pz * v):
            return False
    # outer solid white diamond outline (4 tapered quads forming crisp hollow diamond)
    t_out, t_in = 0.26, 0.09   # lateral thickness at mid vs tip
    p_top = (cx + dx * (L * 0.5), cz + dz * (L * 0.5))
    p_bot = (cx - dx * (L * 0.5), cz - dz * (L * 0.5))
    p_rt = (cx + px * (W * 0.5), cz + pz * (W * 0.5))
    p_lt = (cx - px * (W * 0.5), cz - pz * (W * 0.5))
    for (a, b, t) in ((p_top, p_rt, t_out), (p_rt, p_bot, t_out), (p_bot, p_lt, t_out), (p_lt, p_top, t_out)):
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        vx_, vz_ = mx - cx, mz - cz
        vl = math.hypot(vx_, vz_) or 1.0
        vx_, vz_ = vx_ / vl, vz_ / vl
        # outer edge pushed out by t, inner edge pulled in
        a_o = (a[0] + vx_ * t * 0.5, a[1] + vz_ * t * 0.5)
        b_o = (b[0] + vx_ * t * 0.5, b[1] + vz_ * t * 0.5)
        a_i = (a[0] - vx_ * t * 0.35, a[1] - vz_ * t * 0.35)
        b_i = (b[0] - vx_ * t * 0.35, b[1] - vz_ * t * 0.35)
        # emit small thigh quads rather than whole rhombus outline (keeps hollow diamond crisp)
        s = 0.55
        m_o = (a_o[0] + (b_o[0] - a_o[0]) * s, a_o[1] + (b_o[1] - a_o[1]) * s)
        m_i = (a_i[0] + (b_i[0] - a_i[0]) * s, a_i[1] + (b_i[1] - a_i[1]) * s)
        _emit_rm_poly(sc, [a_i, a_o, m_o, m_i], "RM_DiamondDE")
    return True


def _add_apron_markings(sc):
    """Bold RM_ArrowDE turn arrows + hollow painted bus/tram diamond markings across the full Weserspitze apron."""
    dS = (0.44, -0.90)
    dN = (-0.44, 0.90)
    n_arr = 0
    n_dia = 0
    # ---- Directional arrows across all Weserspitze apron lanes (z -7836..-7920) ----
    # (cx, cz, direction_code, kind, L)
    arrow_specs = [
        # snapped along Weserspitze apron carriageway lanes (all verified strictly on GM_ASPHALT)
        (7714.0, -7839.0, 'S', 'straight', 3.6),
        (7731.5, -7842.0, 'N', 'straight', 3.6),
        (7711.5, -7844.0, 'S', 'left', 3.6),
        (7708.0, -7852.0, 'S', 'straight', 3.6),
        (7714.0, -7854.0, 'N', 'straight', 3.6),
        (7734.0, -7854.0, 'S', 'straight', 3.6),
        (7730.0, -7850.0, 'N', 'straight', 3.6),
        (7710.0, -7864.0, 'S', 'straight', 3.6),
        (7716.0, -7866.0, 'N', 'straight', 3.6),
        (7735.0, -7866.0, 'S', 'left', 3.6),
        (7740.0, -7864.0, 'N', 'straight', 3.6),
        (7714.0, -7878.0, 'S', 'straight', 3.6),
        (7720.0, -7882.0, 'N', 'straight', 3.6),
        (7741.5, -7879.5, 'S', 'straight', 3.6),
        (7746.0, -7878.0, 'N', 'right', 3.6),
        (7720.0, -7894.0, 'S', 'straight', 3.6),
        (7728.0, -7894.0, 'N', 'straight', 3.6),
        (7747.0, -7896.0, 'S', 'left', 3.6),
        (7752.0, -7896.0, 'N', 'straight', 3.6),
        (7729.5, -7907.5, 'S', 'straight', 3.6),
        (7735.0, -7908.5, 'N', 'straight', 3.6),
        (7751.0, -7912.0, 'S', 'straight', 3.6),
        (7755.0, -7910.0, 'N', 'right', 3.6),
        (7734.0, -7924.0, 'S', 'straight', 3.6),
        (7744.0, -7922.0, 'N', 'straight', 3.6),
        (7750.0, -7926.0, 'N', 'left', 3.6),
        (7755.5, -7922.0, 'S', 'straight', 3.6),
    ]
    for (ax, az, dcode, kind, L) in arrow_specs:
        dx, dz = dN if dcode == 'N' else dS
        if _add_lane_arrow(sc, ax, az, dx, dz, kind=kind, L=L):
            n_arr += 1
    # ---- Painted bus/tram lane diamonds across apron lanes ----
    diamond_specs = [
        (7716.0, -7846.0, 'S'),
        (7730.0, -7848.0, 'N'),
        (7712.0, -7858.0, 'N'),
        (7731.5, -7859.0, 'S'),
        (7716.0, -7870.0, 'S'),
        (7737.5, -7871.0, 'N'),
        (7722.0, -7884.0, 'S'),
        (7744.0, -7884.5, 'N'),
        (7726.0, -7898.0, 'S'),
        (7744.0, -7900.0, 'N'),
        (7734.0, -7912.0, 'S'),
        (7746.5, -7908.0, 'N'),
        (7739.0, -7920.5, 'N'),
        (7752.0, -7918.0, 'S'),
    ]
    for (cx, cz, dcode) in diamond_specs:
        dx, dz = dN if dcode == 'N' else dS
        if _add_diamond(sc, cx, cz, dx, dz):
            n_dia += 1
    # ---- Crisp yellow bus-lane box border markings around Weserspitze platform ----
    n_ybox = 0
    for (bx, bz, ux, uz, Lb, Wb) in (
        (7726.0, -7860.0, 0.33, -0.94, 10.0, 2.25),
        (7735.0, -7882.0, 0.28, -0.96, 11.0, 2.40),
        (7746.0, -7912.0, 0.28, -0.96, 11.0, 2.50),
    ):
        if _add_bus_lane_box(sc, bx, bz, ux, uz, Lb, Wb, thick=0.15):
            n_ybox += 1
    print("  [apron] arrows=%d diamonds=%d yellow_boxes=%d" % (n_arr, n_dia, n_ybox))


def _add_bus_lane_box(sc, cx, cz, ux, uz, L, W, thick=0.15):
    """Crisp yellow bus-lane box border frame (RM_TearLineYellowDE) broken into 1.4m terrain-following segments."""
    dl = math.hypot(ux, uz) or 1.0
    ux, uz = ux / dl, uz / dl
    px, pz = -uz, ux
    # Sample boundary points along 4 sides, emitting short quads wherever strictly on GM_ASPHALT
    sides = [
        ((0.0, -W * 0.5), (1.0, 0.0), L, thick),   # left long border
        ((0.0, W * 0.5), (1.0, 0.0), L, thick),    # right long border
        ((-L * 0.5, 0.0), (0.0, 1.0), W, thick),   # rear cross border
        ((L * 0.5, 0.0), (0.0, 1.0), W, thick),    # front cross border
    ]
    n_out = 0
    for (ou, ov), (su, sv), slen, sw in sides:
        # world center of this side
        scx = cx + ux * ou + px * ov
        scz = cz + uz * ou + pz * ov
        # side running vector
        ru, rv = ux * su + px * sv, uz * su + pz * sv
        nu, nv = -rv, ru
        rl = math.hypot(ru, rv) or 1.0
        ru, rv = ru / rl, rv / rl
        nseg = max(2, int(round(slen / 1.6)))
        step = slen / nseg
        for k in range(nseg):
            t0 = -slen * 0.5 + k * step
            t1 = t0 + step
            c0x, c0z = scx + ru * t0, scz + rv * t0
            c1x, c1z = scx + ru * t1, scz + rv * t1
            hw = sw * 0.5
            pts = [
                (c0x - nu * hw, c0z - nv * hw), (c1x - nu * hw, c1z - nv * hw),
                (c1x + nu * hw, c1z + nv * hw), (c0x + nu * hw, c0z + nv * hw),
            ]
            if all(sc.is_asphalt(p[0], p[1]) for p in pts):
                _emit_rm_quad(sc, pts, mat="RM_TearLineYellowDE")
                n_out += 1
    return n_out > 0


def _add_stop_line(sc, cx, cz, dx, dz, half_w=1.35, thick=0.46):
    """Transverse white stop line (Haltlinie) across one approach lane on asphalt."""
    if _cam_already(sc, cx, cz, min_d=1.6):
        return False
    dl = math.hypot(dx, dz) or 1.0
    dx, dz = dx / dl, dz / dl
    px, pz = -dz, dx
    if not _lane_rect_ok(sc, cx, cz, dx, dz, thick * 0.5 + 0.05, half_w + 0.05):
        return False
    ht = thick * 0.5
    def P(u, v):
        return (cx + dx * u + px * v, cz + dz * u + pz * v)
    _emit_rm_quad(sc, [P(-ht, -half_w), P(ht, -half_w), P(ht, half_w), P(-ht, half_w)], mat="RM_StopLineDE")
    _note_rm(sc, cx, cz)
    return True


def _add_crosswalks(sc, pid):
    rect = BLOCK_DEFS[pid][2]
    x0, x1, z0, z1 = rect
    n = 0
    n_arr = 0
    n_stop = 0
    ar_idx = 0
    for cx, cz in CROSSING_NODES:
        if not (x0 <= cx < x1 and z0 <= cz < z1):
            continue
        tg = _street_tangent_full(cx, cz)
        if tg is None:
            continue
        tx, tz, sname, hw = tg
        try:
            if _add_zebra(sc, cx, cz, tx, tz, width=4.2):
                n += 1
        except Exception as e:
            print("  [zebra skip]", cx, cz, type(e).__name__, e)
        # ---- Lane arrows & stop lines at this junction ----
        px, pz = -tz, tx
        # Approach direction A: travels along +d toward crossing from negative along; B: travels along -d
        for sgn, along_arr, along_stop in ((1.0, -9.4, -6.6), (-1.0, 9.4, 6.6)):
            ddx, ddz = tx * sgn, tz * sgn
            # choose up to 2 lane offsets on asphalt
            placed_lanes = []
            for off in (-2.75, 2.75, -1.9, 1.9, -3.5, 3.5):
                ax = cx + tx * along_arr + px * off
                az = cz + tz * along_arr + pz * off
                if not _lane_rect_ok(sc, ax, az, ddx, ddz, 2.0, 0.75):
                    continue
                if any(abs(off - q) < 1.3 for q in placed_lanes):
                    continue
                kind = "straight"
                if (ar_idx % 5) == 3:
                    kind = "left"
                if _add_lane_arrow(sc, ax, az, ddx, ddz, kind=kind):
                    placed_lanes.append(off)
                    n_arr += 1
                    ar_idx += 1
                if len(placed_lanes) >= 2:
                    break
            for off in placed_lanes:
                sx = cx + tx * along_stop + px * off
                sz = cz + tz * along_stop + pz * off
                if _lane_rect_ok(sc, sx, sz, ddx, ddz, 0.32, 1.45):
                    if _add_stop_line(sc, sx, sz, ddx, ddz, half_w=1.35, thick=0.46):
                        n_stop += 1
        if not hasattr(sc, "_rm_marks"):
            sc._rm_marks = []
    print("  [rm] block %d zebras=%d arrows=%d stoplines=%d" % (pid, n, n_arr, n_stop))


# ---------------------------------------------------------------------------
# Block 2: Weserspitze raised tram platform, shelters, sign, rails, catenary, ARAL
# ---------------------------------------------------------------------------
_HUB_SPINE = [(7716.0, -7835.0), (7742.5, -7892.0)]


def _hub_center_x(z):
    (xa, za), (xb, zb) = _HUB_SPINE
    t = (z - za) / (zb - za)
    return xa + (xb - xa) * t


def _free_run(sc, x, z, max_half=2.2, step=0.2):
    if sc.is_asphalt(x, z):
        return None
    xl = x
    while xl - step >= x - max_half and not sc.is_asphalt(xl - step, z):
        xl -= step
    xr = x
    while xr + step <= x + max_half and not sc.is_asphalt(xr + step, z):
        xr += step
    return xl, xr


def _corridor_run(sc, xg, z, half_scan=4.2, step=0.2, min_w=1.8):
    """Find contiguous non-asphalt free run nearest xg at row z; return (xl, xr) trimmed by 0.3m."""
    runs = []
    x = xg - half_scan
    cur = None
    while x <= xg + half_scan + 1e-6:
        fr = not sc.is_asphalt(x, z)
        if fr and cur is None:
            cur = x
        if (not fr) and cur is not None:
            runs.append((cur, x - step))
            cur = None
        x += step
    if cur is not None:
        runs.append((cur, x - step))
    best = None
    for (a, b) in runs:
        w = b - a
        if w < min_w:
            continue
        u_a = a + 0.28
        u_b = b - 0.28
        if u_b - u_a < 1.6:
            continue
        mid = 0.5 * (a + b)
        score = abs(mid - xg)
        if best is None or score < best[0]:
            best = (score, u_a, u_b)
    if best is None:
        return None
    return (best[1], best[2])


def _add_weserspitze_hub(sc, rects):
    rows = []
    z = -7835.5
    while z >= -7891.0:
        xg = _hub_center_x(z)
        run = _corridor_run(sc, xg, z)
        if run is not None:
            xl, xr = run
            rows.append((z, xl, xr))
        z -= 1.5
    if len(rows) < 4:
        print("  [hub] platform rows insufficient:", len(rows))
        return
    # per-row deck top elevations
    tops = []
    for (rz, xl, xr) in rows:
        g = max(sample_ground_y(sc.fsb, xl, rz), sample_ground_y(sc.fsb, xg if False else 0.5 * (xl + xr), rz),
                sample_ground_y(sc.fsb, xr, rz))
        tops.append(g + 0.27)
    deck_mat = "concrete_block_de"
    # build strip cells between rows
    for i in range(len(rows) - 1):
        z0, l0, r0 = rows[i]
        z1, l1, r1 = rows[i + 1]
        t0, t1 = tops[i], tops[i + 1]
        b0, b1 = t0 - 1.5, t1 - 1.5
        # top deck quad
        _quad_out(sc, [(l0, t0, z0), (r0, t0, z0), (r1, t1, z1), (l1, t1, z1)], (0, 1, 0),
                  deck_mat, uv_scale=1.6, force_up=True)
        # left riser (west side outward -X)
        _quad_out(sc, [(l0, t0, z0), (l1, t1, z1), (l1, b1, z1), (l0, b0, z0)], (-1, 0, 0),
                  "granite_de", uv_scale=1.2)
        # right riser (east side outward +X)
        _quad_out(sc, [(r0, t0, z0), (r0, b0, z0), (r1, b1, z1), (r1, t1, z1)], (1, 0, 0),
                  "granite_de", uv_scale=1.2)
        # tactile dark guide stripe along spine
        c0 = 0.5 * (l0 + r0) - 0.25
        c1 = 0.5 * (l1 + r1) - 0.25
        hw = 0.21
        _quad_out(sc, [(c0 - hw, t0 + 0.016, z0), (c0 + hw, t0 + 0.016, z0),
                       (c1 + hw, t1 + 0.016, z1), (c1 - hw, t1 + 0.016, z1)], (0, 1, 0),
                  "TactileDarkDE", uv_scale=1.0, force_up=True)
        # yellow tactile safety edge along east (track) side
        ye0a, ye0b = r0 - 0.46, r0 - 0.26
        ye1a, ye1b = r1 - 0.46, r1 - 0.26
        _quad_out(sc, [(ye0a, t0 + 0.018, z0), (ye0b, t0 + 0.018, z0),
                       (ye1b, t1 + 0.018, z1), (ye1a, t1 + 0.018, z1)], (0, 1, 0),
                  "TactileYellowDE", uv_scale=1.0, force_up=True)
    # end caps
    z0, l0, r0 = rows[0]; t0 = tops[0]
    _quad_out(sc, [(l0, t0, z0), (r0, t0, z0), (r0, t0 - 1.5, z0), (l0, t0 - 1.5, z0)], (0, 0, 1),
              "granite_de", uv_scale=1.2)
    zn, ln, rn = rows[-1]; tn = tops[-1]
    _quad_out(sc, [(rn, tn, zn), (ln, tn, zn), (ln, tn - 1.5, zn), (rn, tn - 1.5, zn)], (0, 0, -1),
              "granite_de", uv_scale=1.2)

    # --- tubular steel guardrail along the west (back) edge ---
    rail_posts = []
    for i in range(len(rows) - 1):
        z0, l0, r0 = rows[i]
        z1, l1, r1 = rows[i + 1]
        t0, t1 = tops[i], tops[i + 1]
        px0, pz0 = l0 + 0.14, z0
        px1, pz1 = l1 + 0.14, z1
        # tubular steel guardrail post every ~3 m along deck (Cycle 7: 24 posts -> hub budget headroom)
        if i % 3 == 0:
            _cyl_w(sc, px0, pz0, t0 - 0.55, t0 + 1.02, 0.036, "TubularSteelDE", segs=4, cap_top=True)
            rail_posts.append((px0, pz0, t0))
        # top & mid rail between row i and i+1 at west edge
        dx, dz = px1 - px0, pz1 - pz0
        L = math.hypot(dx, dz) or 1.0
        ux, uz = dx / L, dz / L
        mx, mz = 0.5 * (px0 + px1), 0.5 * (pz0 + pz1)
        my = 0.5 * (t0 + t1)
        _box_w(sc, mx, mz, ux, uz, L * 0.5, 0.028, my + 0.96, my + 1.03, "TubularSteelDE", skip_bottom=True)
        _box_w(sc, mx, mz, ux, uz, L * 0.5, 0.022, my + 0.50, my + 0.55, "TubularSteelDE", skip_bottom=True)
    px, pz, py = rows[-1][1] + 0.14, rows[-1][0], tops[-1]
    _cyl_w(sc, px, pz, py - 0.55, py + 1.02, 0.036, "TubularSteelDE", segs=4, cap_top=True)

    # --- custom glass tram shelters built on the deck (strictly on non-asphalt strip) ---
    def _deck_top_at(zq, xq):
        # interpolate deck top from rows
        for ii in range(len(rows) - 1):
            za = rows[ii][0]
            zb = rows[ii + 1][0]
            if zb <= zq <= za:
                t = (zq - za) / (zb - za)
                return tops[ii] + (tops[ii + 1] - tops[ii]) * t
        return tops[0] if zq > rows[0][0] else tops[-1]

    def _shelter_fits(cx, cz, ax_, az_, Ls, Ds, over=0.36):
        """Check the shelter roof/frame footprint (with overhang) stays strictly off GM_ASPHALT."""
        vx_, vz_ = -az_, ax_
        hl = Ls * 0.5 + over
        hd = Ds * 0.5 + over
        for iu in range(7):
            u = -hl + (2.0 * hl) * iu / 6.0
            for iv in range(5):
                v = -hd + (2.0 * hd) * iv / 4.0
                if sc.is_asphalt(cx + ax_ * u + vx_ * v, cz + az_ * u + vz_ * v):
                    return False
        return True

    def _add_deck_shelter(szc, cx, cz, top_y, ax_, az_, Ls=4.9, Ds=1.55, Hh=2.50):
        vx_, vz_ = -az_, ax_
        # 4 corner posts + 2 mid posts (buried 0.35 m into deck), galvanized tubular steel
        for su in (-Ls * 0.5 + 0.08, 0.0, Ls * 0.5 - 0.08):
            for sv in (-Ds * 0.5 + 0.07, Ds * 0.5 - 0.07):
                px = cx + ax_ * su + vx_ * sv
                pz = cz + az_ * su + vz_ * sv
                _cyl_w(szc, px, pz, top_y - 0.35, top_y + Hh, 0.048, "GalvSteelDE", segs=4, cap_top=True)
        # cantilevered glass roof: slight 4-deg slope toward track + galvanized fascia frame
        _box_w(szc, cx, cz, ax_, az_, Ls * 0.5 + 0.24, Ds * 0.5 + 0.34, top_y + Hh,
               top_y + Hh + 0.09, "GalvSteelDE", skip_bottom=False)
        # dark metal roof edge trim (single structural fascia band)
        _box_w(szc, cx, cz, ax_, az_, Ls * 0.5 + 0.26, Ds * 0.5 + 0.36, top_y + Hh - 0.10,
               top_y + Hh + 0.02, "TubularSteelDE", skip_bottom=False)
        # glass roof strip (translucent) across the top centre for bright steel-glass reading
        _box_w(szc, cx + vx_ * 0.15, cz + vz_ * 0.15, ax_, az_, Ls * 0.5 - 0.30, Ds * 0.5 - 0.15,
               top_y + Hh + 0.092, top_y + Hh + 0.115, "BusShelterGlassDE", skip_bottom=True)
        # horizontal side mullions at waist height (refined steel-glass framing on back & ends)
        gy0, gy1 = top_y + 0.30, top_y + Hh - 0.05
        gmid = 0.5 * (gy0 + gy1)
        for sv in (-1.0,):
            sx0 = cx + vx_ * (sv * (Ds * 0.5 - 0.06))
            sz0 = cz + vz_ * (sv * (Ds * 0.5 - 0.06))
            _box_w(szc, sx0, sz0, ax_, az_, Ls * 0.5 - 0.12, 0.022, gy0, gy1,
                   "BusShelterGlassDE", skip_bottom=True)
            _box_w(szc, sx0, sz0, ax_, az_, Ls * 0.5 - 0.10, 0.030, gy0, gy0 + 0.07,
                   "TubularSteelDE", skip_bottom=True)
            _box_w(szc, sx0, sz0, ax_, az_, Ls * 0.5 - 0.10, 0.026, gmid - 0.03, gmid + 0.03,
                   "TubularSteelDE", skip_bottom=True)
            _box_w(szc, sx0, sz0, ax_, az_, Ls * 0.5 - 0.10, 0.030, gy1 - 0.06, gy1,
                   "TubularSteelDE", skip_bottom=True)
        # both end glass panels (-u upwind + +u downstream) with steel frame posts
        for su_e, sgn_e in ((-Ls * 0.5 + 0.10, -1.0), (Ls * 0.5 - 0.10, 1.0)):
            ex_ = cx + ax_ * su_e
            ez_ = cz + az_ * su_e
            p1 = (ex_ + vx_ * (Ds * 0.5 - 0.08), gy0, ez_ + vz_ * (Ds * 0.5 - 0.08))
            p2 = (ex_ - vx_ * (Ds * 0.5 - 0.08), gy0, ez_ - vz_ * (Ds * 0.5 - 0.08))
            p3 = (ex_ - vx_ * (Ds * 0.5 - 0.08), gy1, ez_ - vz_ * (Ds * 0.5 - 0.08))
            p4 = (ex_ + vx_ * (Ds * 0.5 - 0.08), gy1, ez_ + vz_ * (Ds * 0.5 - 0.08))
            q = [szc.to_local(p[0], p[1], p[2]) for p in (p1, p2, p3, p4)]
            if sgn_e < 0:
                q = [q[1], q[0], q[3], q[2]]
            idxs = [szc.mesh.add_vert(*p) for p in q]
            szc.mesh.add_face(idxs, "BusShelterGlassDE", uvs=[(0, 0), (1.3, 0), (1.3, 1.7), (0, 1.7)], smooth=False)
            q2 = [szc.to_local(p[0], p[1], p[2]) for p in (p2, p1, p4, p3)]
            if sgn_e < 0:
                q2 = [q2[1], q2[0], q2[3], q2[2]]
            idxs2 = [szc.mesh.add_vert(*p) for p in q2]
            szc.mesh.add_face(idxs2, "BusShelterGlassDE", uvs=[(0, 0), (1.3, 0), (1.3, 1.7), (0, 1.7)], smooth=False)
            _box_w(szc, ex_, ez_, ax_, az_, 0.030, 0.035, gy0, gy1, "TubularSteelDE", skip_bottom=True)
        # bench inside along back wall
        bx_b = cx + vx_ * (-(Ds * 0.5 - 0.34))
        bz_b = cz + vz_ * (-(Ds * 0.5 - 0.34))
        _box_w(szc, bx_b, bz_b, ax_, az_, Ls * 0.5 - 0.55, 0.20, top_y + 0.40, top_y + 0.46,
               "block_warm_de", skip_bottom=False)
        for su in (-Ls * 0.5 + 0.75, Ls * 0.5 - 0.75):
            lx = cx + ax_ * su + vx_ * (-(Ds * 0.5 - 0.34))
            lz = cz + az_ * su + vz_ * (-(Ds * 0.5 - 0.34))
            _box_w(szc, lx, lz, ax_, az_, 0.05, 0.16, top_y + 0.05, top_y + 0.40,
                   "TubularSteelDE", skip_bottom=True)
        # illuminated timetable / info totem on +u end
        su_i = Ls * 0.5 - 0.55
        ix_ = cx + ax_ * su_i + vx_ * (Ds * 0.5 - 0.12)
        iz_ = cz + az_ * su_i + vz_ * (Ds * 0.5 - 0.12)
        _box_w(szc, ix_, iz_, ax_, az_, 0.24, 0.055, top_y + 1.00, top_y + 1.94,
               "SignBoardNavyDE", skip_bottom=False)
        _box_w(szc, ix_, iz_, ax_, az_, 0.20, 0.062, top_y + 1.60, top_y + 1.84,
               "WhiteFrameDE", skip_bottom=False)
        _box_w(szc, ix_, iz_, ax_, az_, 0.18, 0.064, top_y + 1.34, top_y + 1.48,
               "TactileYellowDE", skip_bottom=False)

    shelter_pts = [(-7857.0, 0.5), (-7839.5, 0.5)]
    n_sh = 0
    for (sz, frac) in shelter_pts:
        xg = _hub_center_x(sz)
        run = _corridor_run(sc, xg, sz)
        if run is None:
            continue
        xl, xr = run
        if xr - xl < 1.75:
            continue
        ax_, az_ = 0.42, -0.90
        # choose the largest shelter body that fits strictly on the non-asphalt platform strip
        chosen = None
        for cx_try in (xl + (xr - xl) * frac, 0.5 * (xl + xr)):
            for (Ls_t, Ds_t) in ((4.9, 1.55), (4.5, 1.35), (4.1, 1.15), (3.6, 1.00), (3.2, 0.90)):
                if _shelter_fits(cx_try, sz, ax_, az_, Ls_t, Ds_t):
                    chosen = (cx_try, Ls_t, Ds_t)
                    break
            if chosen is not None:
                break
        if chosen is None:
            print("  [hub] shelter skipped (no clear fit) at z=%.1f" % sz)
            continue
        cx, Ls_s, Ds_s = chosen
        top_y = _deck_top_at(sz, cx)
        _add_deck_shelter(sc, cx, sz, top_y, ax_, az_, Ls=Ls_s, Ds=Ds_s)
        n_sh += 1

    # --- dark-blue digital departure sign (`Weserspitze`) near north end of deck ---
    s_idx = 0
    for ii in range(min(5, len(rows))):
        if rows[ii][2] - rows[ii][1] > rows[s_idx][2] - rows[s_idx][1]:
            s_idx = ii
    sz0 = rows[s_idx][0]
    sl0, sr0 = rows[s_idx][1], rows[s_idx][2]
    half_run = 0.5 * (sr0 - sl0)
    hw_s = max(0.55, min(1.0, half_run - 0.12))
    sx_c = 0.5 * (sl0 + sr0)
    st = tops[s_idx]
    sign_key = "ShopSign_ks052_signage"
    y0s, y1s = st + 2.15, st + 2.74
    for sgn in (1.0, -1.0):
        zf = sz0 - sgn * 0.07
        if sgn > 0:
            pts = [(sx_c - hw_s, y0s, zf), (sx_c + hw_s, y0s, zf),
                   (sx_c + hw_s, y1s, zf), (sx_c - hw_s, y1s, zf)]
        else:
            pts = [(sx_c + hw_s, y0s, zf), (sx_c - hw_s, y0s, zf),
                   (sx_c - hw_s, y1s, zf), (sx_c + hw_s, y1s, zf)]
        lq = [sc.to_local(*p) for p in pts]
        _emit_atlas_sign_quad(sc, lq[0], lq[1], lq[2], lq[3], "Weserspitze", sign_key)
    # sign body box + two posts
    _box_w(sc, sx_c, sz0, 1.0, 0.0, hw_s + 0.06, 0.06, y0s - 0.05, y1s + 0.05, "SignBoardNavyDE", skip_bottom=False)
    for ox in (-hw_s + 0.12, hw_s - 0.12):
        _cyl_w(sc, sx_c + ox, sz0, st - 0.55, y0s - 0.02, 0.045, "TubularSteelDE", segs=6, cap_top=True)

    # --- KVG/NVV stop pylon + benches + planter on/next to deck ---
    _place_prop(sc, rects, sx_c + min(0.5, half_run * 0.5), sz0 + 2.4, furniture_de.add_nvv_stop_pylon, pad=0.8, r_foot=0.45,
                yaw=math.degrees(math.atan2(0.90, 0.42)) + 30.0)
    for (hbx, hbz) in ((7712.5, -7841.0), (7734.0, -7878.0)):
        hspot = _find_clear_near(sc, rects, hbx, hbz, max_r=3.0, pad=0.9, br=0.5)
        if hspot is not None:
            _add_lite_bench(sc, hspot[0], hspot[1], yaw_deg=65.0, length=1.8)
    _place_prop(sc, rects, 7726.0, -7869.0, furniture_de.add_hex_concrete_planter, pad=1.3, r_foot=0.85,
                with_shrub=True, seed=521)

    # --- Catenary masts + cross-street span wires + contact wire along tram track spine ---
    n_masts = 0
    n_spans = 0
    masts = []
    for mz in (-7838.0, -7854.0, -7870.0, -7886.0, -7908.0):
        xg = _hub_center_x(max(mz, -7892.0))
        for off in (3.6, -3.6, 4.6, -4.6, 5.6, -5.6):
            # perpendicular of (0.42,-0.90): (0.90,0.42)
            px = xg + 0.90 * off
            pz = max(mz, -7892.0) + 0.42 * off
            if mz > -7892.0:
                pz = mz
            spot = _find_clear_near(sc, rects, px, pz, max_r=2.0, pad=1.0, br=0.8)
            if spot is not None:
                masts.append((spot[0], spot[1], xg, mz))
                break
    # Ensure an additional north-end mast near z=-7838 and south masts along Weserstr.
    for mz_extra, px_t, pz_t in ((-7838.0, 7718.0, -7838.0), (-7928.0, 7759.0, -7928.0),
                                 (-7950.0, 7760.5, -7950.0), (-7968.0, 7761.0, -7968.0)):
        spot = _find_clear_near(sc, rects, px_t, pz_t, max_r=2.5, pad=0.9, br=0.6)
        if spot is not None:
            xg_e = _hub_center_x(max(mz_extra, -7892.0))
            if mz_extra < -7892.0:
                xg_e = _hub_center_x(-7892.0) + 0.42 * (-7892.0 - mz_extra) * 0.55
            masts.append((spot[0], spot[1], xg_e, mz_extra))
    # Cross-street span wire poles (opposite side of carriageway) for each mast
    span_poles = []
    for (mx, mz, tx, tz) in masts:
        best_pole = None
        # search across the roadway along perpendicular / straight west / straight east
        for hx, hz in ((-0.90, -0.42), (-1.0, 0.0), (1.0, 0.0), (0.0, -1.0), (0.0, 1.0)):
            # march past the carriageway (min distance 7 m) to find opposite kerb
            for dist in (8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 18.0, 20.0):
                px = mx + hx * dist
                pz = mz + hz * dist
                spot = _find_clear_near(sc, rects, px, pz, max_r=1.3, pad=0.8, br=0.55)
                if spot is not None:
                    # require there actually is asphalt between mast and opposite pole
                    mid_ok = False
                    for frac in (0.35, 0.5, 0.65):
                        qx = mx + (spot[0] - mx) * frac
                        qz = mz + (spot[1] - mz) * frac
                        if sc.is_asphalt(qx, qz):
                            mid_ok = True
                            break
                    if mid_ok:
                        best_pole = spot
                        break
            if best_pole is not None:
                break
        span_poles.append(best_pole)

    for mi, (mx, mz, tx, tz) in enumerate(masts):
        gy = sample_ground_y(sc.fsb, mx, mz)
        _cyl_w(sc, mx, mz, gy - 0.6, gy + 0.28, 0.24, "concrete_conc", segs=4, cap_top=True)
        _cyl_w(sc, mx, mz, gy - 0.3, gy + 8.2, 0.10, "CatenaryMastDE", segs=4, cap_top=True)
        # cantilever arm toward track centre
        vx, vz = tx - mx, tz - mz
        vL = math.hypot(vx, vz) or 1.0
        ux, uz = vx / vL, vz / vL
        amx, amz = mx + ux * vL * 0.5, mz + uz * vL * 0.5
        _box_w(sc, amx, amz, ux, uz, vL * 0.5 + 0.2, 0.04, gy + 7.35, gy + 7.45, "CatenaryMastDE",
               skip_bottom=False)
        # diagonal stay brace
        _box_w(sc, mx + ux * vL * 0.25, mz + uz * vL * 0.25, ux, uz, 0.5, 0.03,
               gy + 8.1, gy + 8.18, "CatenaryMastDE", skip_bottom=False)
        # dropper from cantilever down to contact wire
        _quad_out(sc, [(tx - 0.025, gy + 7.40, tz), (tx + 0.025, gy + 7.40, tz),
                       (tx + 0.025, gy + 5.75, tz), (tx - 0.025, gy + 5.75, tz)], (0, 0, 1),
                  "CatenaryWireDE", uv_scale=1.0)
        n_masts += 1
        # ---- Cross-street span pole + span wires (catenary & messenger wire) ----
        op = span_poles[mi] if mi < len(span_poles) else None
        if op is not None:
            ox, oz = op
            oy = sample_ground_y(sc.fsb, ox, oz)
            _cyl_w(sc, ox, oz, oy - 0.6, oy + 0.28, 0.22, "concrete_conc", segs=4, cap_top=True)
            _cyl_w(sc, ox, oz, oy - 0.3, oy + 7.75, 0.085, "CatenaryMastDE", segs=4, cap_top=True)
            # span wire from mast top across carriageway to opposite pole
            ax_, ay_, az_ = mx, gy + 7.55, mz
            bx_, by_, bz_ = ox, oy + 7.25, oz
            sl = math.hypot(bx_ - ax_, bz_ - az_) or 1.0
            sux, suz = (bx_ - ax_) / sl, (bz_ - az_) / sl
            spx, spz = -suz, sux  # horizontal normal to wire (for ribbon width)
            # upper messenger catenary wire: 3 segments with slight sag in the middle
            prev = (ax_, ay_, az_)
            for seg_i in range(1, 4):
                t = seg_i / 3.0
                nx_ = ax_ + (bx_ - ax_) * t
                nz_ = az_ + (bz_ - az_) * t
                ny_ = ay_ + (by_ - ay_) * t - math.sin(t * math.pi) * 0.42
                for face_s in (1.0, -1.0):
                    w0a = (prev[0] - spx * 0.018 * face_s, prev[1] - 0.022, prev[2] - spz * 0.018 * face_s)
                    w0b = (prev[0] + spx * 0.018 * face_s, prev[1] + 0.022, prev[2] + spz * 0.018 * face_s)
                    w1a = (nx_ - spx * 0.018 * face_s, ny_ - 0.022, nz_ - spz * 0.018 * face_s)
                    w1b = (nx_ + spx * 0.018 * face_s, ny_ + 0.022, nz_ + spz * 0.018 * face_s)
                    _quad_out(sc, [w0a, w1a, w1b, w0b], (spx * face_s, 0.0, spz * face_s),
                              "CatenaryWireDE", uv_scale=1.0)
                prev = (nx_, ny_, nz_)
            # straight lower contact span wire + 2 vertical hangers to messenger
            mqx = ax_ + (bx_ - ax_) * 0.5
            mqz = az_ + (bz_ - az_) * 0.5
            mqy = 0.5 * (ay_ + by_) - 0.42
            for t in (0.33, 0.67):
                hx = ax_ + (bx_ - ax_) * t
                hz = az_ + (bz_ - az_) * t
                hy_m = ay_ + (by_ - ay_) * t - math.sin(t * math.pi) * 0.42
                hy_c = min(gy, oy) + 5.78
                _quad_out(sc, [(hx - 0.016, hy_c, hz), (hx + 0.016, hy_c, hz),
                               (hx + 0.016, hy_m, hz), (hx - 0.016, hy_m, hz)], (0, 0, 1),
                          "CatenaryWireDE", uv_scale=1.0)
                _quad_out(sc, [(hx - 0.016, hy_c, hz), (hx + 0.016, hy_c, hz),
                               (hx + 0.016, hy_m, hz), (hx - 0.016, hy_m, hz)], (0, 0, -1),
                          "CatenaryWireDE", uv_scale=1.0)
            n_spans += 1
    # diagonal pull-off wires along track between masts (support contact line)
    # contact wire along track spine (z -7834 .. -7972) at 5.72m above local ground
    wpts = []
    wz_ = -7834.0
    while wz_ >= -8012.0:
        if wz_ >= -7892.0:
            wgx = _hub_center_x(wz_)
        else:
            # follow OSM tramway alignment south of the platform: (7742.5,-7892) -> (7749.0,-7928) -> (7749.1,-8012)
            if wz_ >= -7928.0:
                t_ = (-7892.0 - wz_) / 36.0
                wgx = _hub_center_x(-7892.0) + (7749.0 - _hub_center_x(-7892.0)) * t_
            else:
                t_ = (-7928.0 - wz_) / 84.0
                wgx = 7749.0 + 0.12 * t_
        wy = sample_ground_y(sc.fsb, wgx, wz_) + 5.72
        wpts.append((wgx, wy, wz_))
        wz_ -= 6.0
    for i in range(len(wpts) - 1):
        a, b = wpts[i], wpts[i + 1]
        _quad_out(sc, [(a[0], a[1] - 0.024, a[2]), (b[0], b[1] - 0.024, b[2]),
                       (b[0], b[1] + 0.024, b[2]), (a[0], a[1] + 0.024, a[2])], (1, 0, 0),
                  "CatenaryWireDE", uv_scale=1.0)
        _quad_out(sc, [(a[0], a[1] - 0.024, a[2]), (b[0], b[1] - 0.024, b[2]),
                       (b[0], b[1] + 0.024, b[2]), (a[0], a[1] + 0.024, a[2])], (-1, 0, 0),
                  "CatenaryWireDE", uv_scale=1.0)

    # ARAL blue-canopy service station + forecourt sign
    try:
        ok_aral = _add_aral_station(sc)
        print("  [hub] ARAL station:", ok_aral, "masts:", n_masts, "spans:", n_spans, "shelters:", n_sh)
    except Exception as e:
        print("  [hub] ARAL station failed:", type(e).__name__, e)
    # Embedded steel tram rails + dark flangeway bands across Weserspitze tram corridor
    n_tracks = _add_weserspitze_tram_rails(sc)
    # Cantilevered traffic signal masts around Weserspitze junction
    n_sig = 0
    for (px, pz, ax, az, al) in (
        (7753.0, -7882.2, -0.91, -0.42, 5.8),
        (7734.3, -7898.3, -0.30, -0.95, 5.2),
        (7743.3, -7934.0, -0.25, 0.97, 5.2),
        (7767.6, -7927.2, -0.75, -0.66, 5.8),
        (7715.5, -7833.0, 1.00, 0.00, 5.6),
        (7725.0, -7900.0, 1.00, 0.00, 5.6),
    ):
        spot = _find_clear_near(sc, rects, px, pz, max_r=1.2, pad=0.75, br=0.45)
        if spot is not None and _add_traffic_signal_mast(sc, spot[0], spot[1], ax, az, arm_len=al):
            n_sig += 1
    # Tram signal posts flanking the tram corridor (amber/green 2-aspect T-signals facing southbound trams)
    n_trsig = 0
    for (tx_, tz_, tyaw_, tr_clear) in ((7728.9, -7856.0, 0.0, 1.4), (7742.5, -7888.0, 0.0, 1.6)):
        spot_t = _find_clear_near(sc, rects, tx_, tz_, max_r=1.6, pad=0.55, br=0.45)
        if spot_t is not None and _add_tram_signal_post(sc, spot_t[0], spot_t[1], tyaw_):
            n_trsig += 1
    # Compact bicycle stand shelter on the open apron near the south end of the tram platform
    for (bsx_, bsz_, bsyaw_) in ((7712.0, -7943.0, 0.0), (7713.0, -7944.0, -5.0)):
        if _clear_spot(sc, rects, bsx_, bsz_, pad=0.9, br=0.6) and _add_bike_shelter(sc, bsx_, bsz_, bsyaw_):
            print("  [hub] bike_shelter=1 at (%.1f, %.1f)" % (bsx_, bsz_))
            break
    # Extra tram stop info pylons around the hub deck approaches (compact steel info cases)
    n_pylon = 0
    for (ipx_, ipz_, iyaw_, on_deck) in ((7719.6, -7841.8, 25.0, True), (7737.6, -7879.7, 25.0, True), (7757.5, -7912.0, 20.0, False)):
        ps = _find_clear_near(sc, rects, ipx_, ipz_, max_r=2.0, pad=0.62, br=0.45)
        if ps is not None:
            by_ = _deck_top_at(ps[1], ps[0]) if on_deck else None
            if _add_tram_info_pylon(sc, ps[0], ps[1], iyaw_, base_y=by_):
                n_pylon += 1
    if n_pylon:
        print("  [hub] tram_info_pylons=%d" % n_pylon)
    # Two extra south-corridor catenary posts feeding the extended contact wire (z -7938 & -7960)
    n_cat_post = 0
    for (cpx_, cpz_, cwx_, cwz_) in ((7759.3, -7938.0, 7748.8, -7938.0), (7759.3, -7958.0, 7749.0, -7958.0)):
        spot_c = _find_clear_near(sc, rects, cpx_, cpz_, max_r=1.6, pad=0.55, br=0.45)
        if spot_c is not None and _add_south_catenary_post(sc, spot_c[0], spot_c[1], cwx_, cwz_):
            n_cat_post += 1
    print("  [hub] tram_rail_segs=%d signal_masts=%d tram_signals=%d south_cat_posts=%d" % (n_tracks, n_sig, n_trsig, n_cat_post))


def _add_weserspitze_tram_rails(sc):
    """Embedded steel RM_TramRailSteel rails (1435mm gauge) + dark RM_FlangewayDarkDE bands
    along all valid GM_ASPHALT segments of the OSM tramways (dy strictly within +0.005..+0.040 m)."""
    n_pts = 0
    for tw in OSM.get("tramways", []):
        g = tw.get("geometry_world") or []
        if len(g) < 2:
            continue
        for i in range(len(g) - 1):
            ax, az = float(g[i][0]), float(g[i][1])
            bx, bz = float(g[i + 1][0]), float(g[i + 1][1])
            if not (7708.0 <= ax <= 7775.0 and -8015.0 <= az <= -7832.0):
                continue
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 1.2 or L > 26.0:
                continue
            ux, uz = dx / L, dz / L
            px, pz = -uz, ux
            nseg = max(1, int(round(L / 4.2)))
            for k in range(nseg):
                t0, t1 = k / nseg, (k + 1) / nseg
                p0x, p0z = ax + dx * t0, az + dz * t0
                p1x, p1z = ax + dx * t1, az + dz * t1
                # Verify all 3 strips at both ends sit strictly on GM_ASPHALT
                ok = True
                for off in (-0.7175, 0.0, 0.7175):
                    for (qx, qz) in ((p0x + px * off, p0z + pz * off), (p1x + px * off, p1z + pz * off),
                                     (0.5 * (p0x + p1x) + px * off, 0.5 * (p0z + p1z) + pz * off)):
                        if not sc.is_asphalt(qx, qz):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                # Dark flangeway separation band across full gauge (+0.016 m)
                fw = 0.94  # wider dark flangeway band for crisper twin-rail read
                pts_f = [
                    (p0x - px * fw, p0z - pz * fw), (p1x - px * fw, p1z - pz * fw),
                    (p1x + px * fw, p1z + pz * fw), (p0x + px * fw, p0z + pz * fw),
                ]
                if all(sc.is_asphalt(p[0], p[1]) for p in pts_f):
                    _emit_rm_quad(sc, pts_f, mat="RM_FlangewayDarkDE", lift=0.016)
                # Twin embedded steel rails at +/-0.7175 m (1435 mm standard gauge), 0.072 m wide (+0.028 m)
                hw_r = 0.048
                for sgn_r in (-0.7175, 0.7175):
                    pts_r = [
                        (p0x + px * (sgn_r - hw_r), p0z + pz * (sgn_r - hw_r)),
                        (p1x + px * (sgn_r - hw_r), p1z + pz * (sgn_r - hw_r)),
                        (p1x + px * (sgn_r + hw_r), p1z + pz * (sgn_r + hw_r)),
                        (p0x + px * (sgn_r + hw_r), p0z + pz * (sgn_r + hw_r)),
                    ]
                    _emit_rm_quad(sc, pts_r, mat="RM_TramRailSteel", lift=0.032)
                n_pts += 1
    return n_pts


def _add_bike_shelter(sc, cx, cz, yaw_deg=0.0, Ls=3.8, Ds=1.35):
    """Compact German open-sided bicycle stand shelter (~170 verts): 6 galv posts, sheet-metal roof,
    back rails, and 4 steel hoop stands underneath. Grounded on local min terrain (zero levitation)."""
    gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=2.1))
    a = math.radians(float(yaw_deg))
    ax_, az_ = math.cos(a), -math.sin(a)
    vx_, vz_ = -az_, ax_
    Hh = 2.20
    # flush paved apron slab with pale granite kerb rim (top level at max ground + 0.03, buried skirt)
    pad_hl, pad_hw = Ls * 0.5 + 0.70, Ds * 0.5 + 0.55
    corner_y = []
    for su_c in (-pad_hl, 0.0, pad_hl):
        for sv_c in (-pad_hw, 0.0, pad_hw):
            corner_y.append(sample_ground_y(sc.fsb, cx + ax_ * su_c + vx_ * sv_c, cz + az_ * su_c + vz_ * sv_c))
    pad_ok = True
    for su_c in (-pad_hl, pad_hl):
        for sv_c in (-pad_hw, pad_hw):
            if sc.is_asphalt(cx + ax_ * su_c + vx_ * sv_c, cz + az_ * su_c + vz_ * sv_c):
                pad_ok = False
    if pad_ok:
        py_t = max(corner_y) + 0.020
        py_b = min(corner_y) - 0.75
        rim_w = 0.14
        pad_cs = [(cx - ax_ * pad_hl - vx_ * pad_hw, cz - az_ * pad_hl - vz_ * pad_hw),
                  (cx + ax_ * pad_hl - vx_ * pad_hw, cz + az_ * pad_hl - vz_ * pad_hw),
                  (cx + ax_ * pad_hl + vx_ * pad_hw, cz + az_ * pad_hl + vz_ * pad_hw),
                  (cx - ax_ * pad_hl + vx_ * pad_hw, cz - az_ * pad_hl + vz_ * pad_hw)]
        # slab top (concrete block pavers) slightly inset from granite rim
        in_hl, in_hw = pad_hl - rim_w, pad_hw - rim_w
        sl_cs = [(cx - ax_ * in_hl - vx_ * in_hw, cz - az_ * in_hl - vz_ * in_hw),
                 (cx + ax_ * in_hl - vx_ * in_hw, cz + az_ * in_hl - vz_ * in_hw),
                 (cx + ax_ * in_hl + vx_ * in_hw, cz + az_ * in_hl + vz_ * in_hw),
                 (cx - ax_ * in_hl + vx_ * in_hw, cz - az_ * in_hl + vz_ * in_hw)]
        _quad_out(sc, [(p[0], py_t, p[1]) for p in sl_cs], (0, 1, 0), "concrete_block_de", uv_scale=1.6, force_up=True)
        # 4 pale granite kerb rim strips (flat top at same py_t => curb_wavy=0) + buried outer skirt
        for i_p in range(4):
            a_p, b_p = pad_cs[i_p], pad_cs[(i_p + 1) % 4]
            mx_p, mz_p = 0.5 * (a_p[0] + b_p[0]), 0.5 * (a_p[1] + b_p[1])
            ox_p, oz_p = mx_p - cx, mz_p - cz
            _quad_out(sc, [(a_p[0], py_t, a_p[1]), (b_p[0], py_t, b_p[1]),
                           (b_p[0], py_t - 0.9, b_p[1]), (a_p[0], py_t - 0.9, a_p[1])],
                      (ox_p, 0.0, oz_p), "granite_de", uv_scale=1.4)
            _quad_out(sc, [(sl_cs[i_p][0], py_t, sl_cs[i_p][1]), (sl_cs[(i_p + 1) % 4][0], py_t, sl_cs[(i_p + 1) % 4][1]),
                           (b_p[0], py_t, b_p[1]), (a_p[0], py_t, a_p[1])],
                      (0, 1, 0), "BordsteinGranitDE", uv_scale=1.4, force_up=True)
        gy = max(gy, py_t)
        sc._bike_pad_top = py_t
        sc._bike_pad_east = (cx + ax_ * pad_hl, cz + az_ * pad_hl)
        sc._bike_pad_center = (cx, cz)
    for su in (-Ls * 0.5 + 0.07, Ls * 0.5 - 0.07):
        for sv in (-Ds * 0.5 + 0.06, Ds * 0.5 - 0.06):
            px = cx + ax_ * su + vx_ * sv
            pz = cz + az_ * su + vz_ * sv
            _cyl_w(sc, px, pz, gy - 0.30, gy + Hh, 0.048, "GalvSteelDE", segs=4, cap_top=True)
    _box_w(sc, cx, cz, ax_, az_, Ls * 0.5 + 0.16, Ds * 0.5 + 0.22, gy + Hh, gy + Hh + 0.065, "roof_metal_de", skip_bottom=False)
    bx_b = cx + vx_ * (-(Ds * 0.5 - 0.05))
    bz_b = cz + vz_ * (-(Ds * 0.5 - 0.05))
    _box_w(sc, bx_b, bz_b, ax_, az_, Ls * 0.5 - 0.08, 0.022, gy + 0.98, gy + 1.03, "TubularSteelDE", skip_bottom=False)
    for k in range(2):
        su = (k - 0.5) * (Ls - 0.90)
        px = cx + ax_ * su
        pz = cz + az_ * su
        for sv in (-0.36, 0.36):
            _box_w(sc, px + vx_ * sv, pz + vz_ * sv, ax_, az_, 0.020, 0.020, gy - 0.18, gy + 0.74, "WroughtIronDE", skip_bottom=True)
        _box_w(sc, px, pz, vx_, vz_, 0.36, 0.020, gy + 0.70, gy + 0.74, "WroughtIronDE", skip_bottom=True)
    return True


def _add_bike_pad_connector(sc, hw=0.80):
    """Flush granite-rimmed concrete-block footpath linking the bike-shelter paved pad to the
    adjacent NE Weserstrasse sidewalk paver ribbon. Strictly non-asphalt, linear grade,
    buried granite skirts => road_hits=0, levitation=0, curb_wavy=0."""
    if not hasattr(sc, "_bike_pad_top"):
        return 0
    p_start = getattr(sc, "_bike_pad_east", (7714.6, -7943.0))
    y_start = float(sc._bike_pad_top)
    p_end = (7730.15, -7937.75)
    y_end = 140.944   # tucked 1.5 cm under the sidewalk ribbon deck (140.959) to avoid coplanar overlap
    pts = [(p_start[0] - 0.15, p_start[1]),
           (p_start[0] + 4.9, p_start[1] + 1.55),
           (p_start[0] + 9.8, p_start[1] + 3.05),
           (p_start[0] + 13.6, p_start[1] + 4.25),
           (p_end[0], p_end[1])]
    # validate entire ribbon strictly off asphalt (5 lanes x dense stations)
    for i in range(len(pts) - 1):
        (ax, az), (bx, bz) = pts[i], pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz) or 1.0
        px, pz = -dz / L, dx / L
        ns = max(4, int(round(L / 0.6)))
        for k in range(ns + 1):
            t = k / ns
            for s in (-hw, -hw * 0.5, 0.0, hw * 0.5, hw):
                qx = ax + dx * t + px * s
                qz = az + dz * t + pz * s
                if sc.is_asphalt(qx, qz):
                    print("  [bike_pad_conn] skip: asphalt at (%.2f, %.2f)" % (qx, qz))
                    return 0
    # chainage for smooth linear grade
    ch = [0.0]
    for i in range(1, len(pts)):
        ch.append(ch[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = ch[-1] or 1.0
    ys = [y_start + (y_end - y_start) * (c / tot) for c in ch]
    rim_w = 0.13
    n_seg = 0
    for i in range(len(pts) - 1):
        (ax, az), (bx, bz) = pts[i], pts[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        px, pz = -uz, ux
        ya, yb = ys[i], ys[i + 1]

        def P(x, z, s):
            return (x + px * s, z + pz * s)
        la, ra = P(ax, az, -hw), P(ax, az, hw)
        lb, rb = P(bx, bz, -hw), P(bx, bz, hw)
        # top concrete-block paver deck
        _quad_out(sc, [(la[0], ya, la[1]), (ra[0], ya, ra[1]), (rb[0], yb, rb[1]), (lb[0], yb, lb[1])],
                  (0, 1, 0), "concrete_block_de", uv_scale=1.6, force_up=True)
        # buried granite side skirts (-0.95 m) on both sides
        _quad_out(sc, [(la[0], ya, la[1]), (lb[0], yb, lb[1]), (lb[0], yb - 0.95, lb[1]), (la[0], ya - 0.95, la[1])],
                  (-px, 0, -pz), "granite_de", uv_scale=1.3)
        _quad_out(sc, [(ra[0], ya, ra[1]), (rb[0], yb, rb[1]), (rb[0], yb - 0.95, rb[1]), (ra[0], ya - 0.95, ra[1])],
                  (px, 0, pz), "granite_de", uv_scale=1.3)
        # flat pale granite rim strips on both edges (same level as deck top)
        for sgn in (-1.0, 1.0):
            oa = P(ax, az, sgn * hw)
            ob = P(bx, bz, sgn * hw)
            ia = P(ax, az, sgn * (hw - rim_w))
            ib = P(bx, bz, sgn * (hw - rim_w))
            _quad_out(sc, [(oa[0], ya + 0.001, oa[1]), (ob[0], yb + 0.001, ob[1]),
                           (ib[0], yb + 0.001, ib[1]), (ia[0], ya + 0.001, ia[1])],
                      (0, 1, 0), "BordsteinGranitDE", uv_scale=1.3, force_up=True)
        xs_ = (la[0], ra[0], lb[0], rb[0])
        zs_ = (la[1], ra[1], lb[1], rb[1])
        _note_paver_box(sc, min(xs_), max(xs_), min(zs_), max(zs_))
        n_seg += 1
    # granite edge apron bridging into the sidewalk ribbon deck (west edge x~7730.06)
    (ax, az), (bx, bz) = pts[-2], pts[-1]
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    px, pz = -uz, ux
    la = (bx - px * hw, bz - pz * hw)
    ra = (bx + px * hw, bz + pz * hw)
    _quad_out(sc, [(la[0], ys[-1], la[1]), (ra[0], ys[-1], ra[1]),
                   (ra[0], ys[-1] - 0.95, ra[1]), (la[0], ys[-1] - 0.95, la[1])],
              (ux, 0, uz), "granite_de", uv_scale=1.3)
    print("  [bike_pad_conn] segs=%d len=%.1fm" % (n_seg, tot))
    return n_seg


def _add_tram_info_pylon(sc, wx, wz, yaw_deg=0.0, base_y=None):
    """Compact KVG/NVV tram stop info pylon (~90 verts): base + pole + navy info case with white header & yellow route strip."""
    gy = float(base_y) if base_y is not None else sample_ground_y(sc.fsb, wx, wz)
    a = math.radians(float(yaw_deg))
    ux, uz = math.cos(a), math.sin(a)
    px_, pz_ = -uz, ux
    _cyl_w(sc, wx, wz, gy - 0.45, gy + 0.16, 0.14, "concrete_conc", segs=4, cap_top=True)
    _cyl_w(sc, wx, wz, gy - 0.20, gy + 2.95, 0.048, "GalvSteelDE", segs=5, cap_top=True)
    _box_w(sc, wx + px_ * 0.07, wz + pz_ * 0.07, px_, pz_, 0.44, 0.065, gy + 1.18, gy + 2.28, "SignBoardNavyDE", skip_bottom=True)
    # white timetable header band + yellow line strip + dark frame foot
    _box_w(sc, wx + px_ * 0.075, wz + pz_ * 0.075, px_, pz_, 0.39, 0.070, gy + 2.06, gy + 2.21, "WhiteFrameDE", skip_bottom=True)
    _box_w(sc, wx + px_ * 0.075, wz + pz_ * 0.075, px_, pz_, 0.39, 0.070, gy + 1.26, gy + 1.36, "TactileYellowDE", skip_bottom=True)
    _box_w(sc, wx + px_ * 0.07, wz + pz_ * 0.07, px_, pz_, 0.46, 0.075, gy + 1.12, gy + 1.20, "WroughtIronDE", skip_bottom=True)
    return True


def _add_south_catenary_post(sc, wx, wz, wire_x, wire_z):
    """Simple south-corridor catenary pole with cantilever arm + dropper to the contact wire (5.72 m above ground)."""
    gy = sample_ground_y(sc.fsb, wx, wz)
    _cyl_w(sc, wx, wz, gy - 0.45, gy + 0.22, 0.17, "concrete_conc", segs=5, cap_top=True)
    _cyl_w(sc, wx, wz, gy - 0.25, gy + 7.9, 0.085, "CatenaryMastDE", segs=5, cap_top=True)
    dx_, dz_ = wire_x - wx, wire_z - wz
    dl_ = math.hypot(dx_, dz_) or 1.0
    ux_, uz_ = dx_ / dl_, dz_ / dl_
    arm_y = gy + 7.15
    _box_w(sc, wx + ux_ * dl_ * 0.5, wz + uz_ * dl_ * 0.5, ux_, uz_, dl_ * 0.5, 0.035, arm_y - 0.04, arm_y + 0.04,
           "CatenaryMastDE", skip_bottom=False)
    wy_ = sample_ground_y(sc.fsb, wire_x, wire_z) + 5.72
    _quad_out(sc, [(wire_x - 0.02, arm_y, wire_z), (wire_x + 0.02, arm_y, wire_z),
                   (wire_x + 0.02, wy_, wire_z), (wire_x - 0.02, wy_, wire_z)], (0, 0, 1), "CatenaryWireDE", uv_scale=1.0)
    _quad_out(sc, [(wire_x - 0.02, arm_y, wire_z), (wire_x + 0.02, arm_y, wire_z),
                   (wire_x + 0.02, wy_, wire_z), (wire_x - 0.02, wy_, wire_z)], (0, 0, -1), "CatenaryWireDE", uv_scale=1.0)
    return True


def _add_tram_signal_post(sc, wx, wz, yaw_rad):
    """Compact German tram signal post: 3.1 m pole + dark signal case with white rim and amber signal lens (T-signal)."""
    gy = sample_ground_y(sc.fsb, wx, wz)
    ux, uz = math.cos(yaw_rad), math.sin(yaw_rad)
    _cyl_w(sc, wx, wz, gy - 0.45, gy + 0.18, 0.15, "concrete_conc", segs=5, cap_top=True)
    _cyl_w(sc, wx, wz, gy - 0.25, gy + 3.15, 0.055, "GalvSteelDE", segs=5, cap_top=True)
    pxs, pzs = -uz, ux
    cx_s, cz_s = wx + pxs * 0.11, wz + pzs * 0.11   # signal case offset to side of pole facing oncoming trams (-u)
    c0, c1 = gy + 2.28, gy + 2.96
    _box_w(sc, cx_s, cz_s, pxs, pzs, 0.20, 0.115, c0, c1, "ShopBoxDarkDE", skip_bottom=False)
    _box_w(sc, cx_s, cz_s, pxs, pzs, 0.245, 0.024, c0 - 0.06, c1 + 0.06, "WroughtIronDE", skip_bottom=False)
    _box_w(sc, cx_s + ux * 0.014, cz_s + uz * 0.014, pxs, pzs, 0.305, 0.020, c0 - 0.115, c1 + 0.115, "WhiteFrameDE", skip_bottom=False)
    lx_l, lz_l = -uz, ux
    for k2, lm2 in enumerate(("SignalAmberDE", "SignalGreenDE")):
        ly2 = c1 - 0.19 - k2 * 0.30
        fx2, fz2 = cx_s - ux * 0.130, cz_s - uz * 0.130
        ring = []
        for j in range(8):
            aa = 2.0 * math.pi * j / 8.0
            ring.append((fx2 + lx_l * math.cos(aa) * 0.108, ly2 + math.sin(aa) * 0.108, fz2 + lz_l * math.cos(aa) * 0.108))
        cc = sc.to_local(fx2 - ux * 0.014, ly2, fz2 - uz * 0.014)
        for j in range(8):
            pa_ = sc.to_local(*ring[j]); pb_ = sc.to_local(*ring[(j + 1) % 8])
            e1 = (pa_[0] - cc[0], pa_[1] - cc[1], pa_[2] - cc[2])
            e2 = (pb_[0] - cc[0], pb_[1] - cc[1], pb_[2] - cc[2])
            nr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            if nr[0] * (-ux) + nr[1] * (uz) >= 0.0:
                sc.mesh.add_tri_world(cc, pa_, pb_, lm2, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
            else:
                sc.mesh.add_tri_world(cc, pb_, pa_, lm2, uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)
    return True


def _add_traffic_signal_mast(sc, wx, wz, arm_dx, arm_dz, arm_len=5.6):
    """German cantilevered traffic signal mast: pole + concrete base + boom + 3-aspect hooded head.
    All overhanging geometry stays >= road_y + 5.45 m (zero road_hits)."""
    dl = math.hypot(arm_dx, arm_dz) or 1.0
    ux, uz = arm_dx / dl, arm_dz / dl
    px, pz = -uz, ux
    gy = sample_ground_y(sc.fsb, wx, wz)
    pole_h = 6.65
    _cyl_w(sc, wx, wz, gy - 0.50, gy + 0.26, 0.19, "concrete_conc", segs=6, cap_top=True)
    _cyl_w(sc, wx, wz, gy - 0.25, gy + pole_h, 0.075, "GalvSteelDE", segs=6, cap_top=True)
    # Horizontal cantilever boom arm at gy + 6.38 m
    arm_cy = gy + 6.38
    # find the first contiguous asphalt span along the arm (pole may sit on sidewalk 0.8-1.8 m back from kerb)
    d_first = None
    d_last = 0.0
    dist = 0.0
    while dist + 0.25 <= arm_len + 0.35:
        dist += 0.25
        qx, qz = wx + ux * dist, wz + uz * dist
        if sc.is_asphalt(qx, qz):
            if d_first is None:
                d_first = dist
            d_last = dist
        elif d_first is not None:
            break
    if d_first is not None:
        span_end = min(arm_len, d_last + 0.35)
        emit_len = max(1.6, span_end)
        d_head = max(d_first + 0.50, span_end - 0.55)
        d_head = min(d_head, span_end - 0.30, 4.75)
    else:
        emit_len = min(2.0, arm_len)
        d_head = 0.75 * emit_len
    _box_w(sc, wx + ux * emit_len * 0.5, wz + uz * emit_len * 0.5, ux, uz, emit_len * 0.5, 0.042,
           arm_cy - 0.045, arm_cy + 0.045, "GalvSteelDE", skip_bottom=False)
    # Signal head suspended near tip of boom (at least 5.50 m above ANY underlying asphalt under full backplate footprint)
    hx = wx + ux * d_head
    hz = wz + uz * d_head
    hy_bot = gy + 5.62
    ry_max_h = -1e9
    for du_b in (-0.32, 0.0, 0.32):
        for dv_b in (-0.32, 0.0, 0.32):
            qbx, qbz = hx + ux * du_b + px * dv_b, hz + uz * du_b + pz * dv_b
            if sc.is_asphalt(qbx, qbz):
                ry_max_h = max(ry_max_h, float(sc.fsb.surface_y(qbx, qbz, mode="road")))
    if ry_max_h > -1e8:
        hy_bot = max(hy_bot, ry_max_h + 5.52)
    # Hanger bracket from boom to head top
    _box_w(sc, hx, hz, 1.0, 0.0, 0.04, 0.04, arm_cy - 0.10, arm_cy + 0.02, "GalvSteelDE", skip_bottom=False)
    # Signal head housing + dark backplate (faces oncoming traffic along -u; wide axis = p = (-uz, ux))
    head_h = 1.06
    head_y0 = hy_bot
    head_y1 = hy_bot + head_h
    _box_w(sc, hx, hz, px, pz, 0.20, 0.15, head_y0, head_y1, "ShopBoxDarkDE", skip_bottom=False)
    # Backplate: wide dark plate (0.86 m across) with crisp light border rim showing around silhouette
    _box_w(sc, hx, hz, px, pz, 0.425, 0.032, head_y0 - 0.12, head_y1 + 0.12, "WroughtIronDE", skip_bottom=False)
    _box_w(sc, hx + ux * 0.018, hz + uz * 0.018, px, pz, 0.495, 0.020, head_y0 - 0.175, head_y1 + 0.175, "WhiteFrameDE", skip_bottom=False)
    # 3 signal lenses (Red top, Amber mid, Green bottom) + visors on front face (-ux side)
    for k, lmat in enumerate(("SignalRedDE", "SignalAmberDE", "SignalGreenDE")):
        ly = head_y1 - 0.20 - k * 0.31
        fx_l = hx - ux * 0.175
        fz_l = hz - uz * 0.175
        nx_l, nz_l = -ux, -uz
        lx_1, lz_1 = -uz, ux
        r_l = 0.140
        # octagonal lens disc facing -u
        ring = []
        for j in range(8):
            aa = 2.0 * math.pi * j / 8.0
            ring.append((fx_l + lx_1 * math.cos(aa) * r_l, ly + math.sin(aa) * r_l, fz_l + lz_1 * math.cos(aa) * r_l))
        c_l = sc.to_local(fx_l + nx_l * 0.018, ly, fz_l + nz_l * 0.018)
        for j in range(8):
            p_a = sc.to_local(*ring[j])
            p_b = sc.to_local(*ring[(j + 1) % 8])
            # ensure triangle faces outward (-ux, -uz): local out vector = (nx_l, -nz_l)
            e1 = (p_a[0] - c_l[0], p_a[1] - c_l[1], p_a[2] - c_l[2])
            e2 = (p_b[0] - c_l[0], p_b[1] - c_l[1], p_b[2] - c_l[2])
            nrm = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            if nrm[0] * nx_l + nrm[1] * (-nz_l) >= 0.0:
                sc.mesh.add_tri_world(c_l, p_a, p_b, lmat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
            else:
                sc.mesh.add_tri_world(c_l, p_b, p_a, lmat, uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)
        # Crisp sun visor hood above each lens
        _box_w(sc, fx_l + nx_l * 0.10, fz_l + nz_l * 0.10, nx_l, nz_l, 0.11, 0.14,
               ly + r_l + 0.015, ly + r_l + 0.052, "ShopBoxDarkDE", skip_bottom=False)

    def _head_on_pole(cy0, cy1, bp_hw, bp_hd, bp_th, rl, lens_pitch):
        """Compact secondary 3-aspect head / ped signal mounted on the pole facing -u (wide axis = p)."""
        _box_w(sc, wx, wz, px, pz, bp_hw * 0.56, 0.125, cy0, cy1, "ShopBoxDarkDE", skip_bottom=False)
        _box_w(sc, wx, wz, px, pz, bp_hw, bp_th, cy0 - 0.07, cy1 + 0.07, "WroughtIronDE", skip_bottom=False)
        _box_w(sc, wx + ux * 0.016, wz + uz * 0.016, px, pz, bp_hw + 0.065, max(0.020, bp_th * 0.8), cy0 - 0.115, cy1 + 0.115, "WhiteFrameDE", skip_bottom=False)
        for k2, lm2 in enumerate(("SignalRedDE", "SignalAmberDE", "SignalGreenDE") if lens_pitch > 0.2 else ("SignalRedDE", "SignalGreenDE")):
            ly2 = cy1 - 0.16 - k2 * (lens_pitch if lens_pitch > 0.2 else 0.26)
            fx2, fz2 = wx - ux * 0.143, wz - uz * 0.143
            lx2, lz2 = -uz, ux
            ns2 = 6
            ring2 = []
            for j in range(ns2):
                aa = 2.0 * math.pi * j / ns2
                ring2.append((fx2 + lx2 * math.cos(aa) * rl, ly2 + math.sin(aa) * rl, fz2 + lz2 * math.cos(aa) * rl))
            c2 = sc.to_local(fx2 - ux * 0.016, ly2, fz2 - uz * 0.016)
            for j in range(ns2):
                pa2 = sc.to_local(*ring2[j]); pb2 = sc.to_local(*ring2[(j + 1) % ns2])
                e1 = (pa2[0] - c2[0], pa2[1] - c2[1], pa2[2] - c2[2])
                e2 = (pb2[0] - c2[0], pb2[1] - c2[1], pb2[2] - c2[2])
                nr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
                if nr[0] * (-ux) + nr[1] * (uz) >= 0.0:
                    sc.mesh.add_tri_world(c2, pa2, pb2, lm2, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
                else:
                    sc.mesh.add_tri_world(c2, pb2, pa2, lm2, uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 0.0)], smooth=False)
            if bp_hw >= 0.30:
                _box_w(sc, fx2 - ux * 0.07, fz2 - uz * 0.07, -ux, -uz, 0.07, rl + 0.02, ly2 + rl + 0.008, ly2 + rl + 0.04,
                       "ShopBoxDarkDE", skip_bottom=True)

    # Secondary lower 3-aspect signal head mounted on the pole at ~2.9-3.6 m (eye-level street readability)
    _head_on_pole(gy + 2.84, gy + 3.62, 0.31, 0.028, 0.018, 0.100, 0.26)
    # Pedestrian signal box (2-aspect red/green) + push-button case & small yellow sign plate on the pole at ~1.2 m
    _head_on_pole(gy + 2.00, gy + 2.58, 0.23, 0.026, 0.018, 0.086, 0.0)
    bpy_ = gy + 1.06
    _box_w(sc, wx - ux * 0.095, wz - uz * 0.095, ux, uz, 0.058, 0.095, bpy_, bpy_ + 0.25, "TactileYellowDE", skip_bottom=True)
    _box_w(sc, wx - ux * 0.130, wz - uz * 0.130, ux, uz, 0.038, 0.058, bpy_ + 0.075, bpy_ + 0.175, "WhiteFrameDE", skip_bottom=True)
    _box_w(sc, wx - ux * 0.146, wz - uz * 0.146, ux, uz, 0.024, 0.036, bpy_ + 0.095, bpy_ + 0.155, "WroughtIronDE", skip_bottom=True)
    _box_w(sc, wx - ux * 0.075, wz - uz * 0.075, ux, uz, 0.185, 0.022, gy + 1.48, gy + 1.82, "SignBoardNavyDE", skip_bottom=True)
    return True


# ---------------------------------------------------------------------------
# Block 5: Josephplatz paved urban plaza + linden grove + bronze sculpture
# ---------------------------------------------------------------------------
def _add_josephplatz(sc, rects):
    # find a clear paved plaza rectangle of 18 x 10 m near Josephstrasse wedge
    chosen = None
    candidates = [(7804.0, -7652.0), (7800.0, -7656.0), (7798.0, -7648.0), (7808.0, -7658.0),
                  (7802.0, -7644.0), (7806.0, -7646.0), (7796.0, -7652.0), (7794.0, -7656.0)]
    for (cx, cz) in candidates:
        for (w, d) in ((18.0, 10.0), (16.0, 9.0), (14.0, 8.5), (12.0, 8.0)):
            ok = True
            for i in range(9):
                for j in range(5):
                    x = cx - w * 0.5 + w * i / 8.0
                    z = cz - d * 0.5 + d * j / 4.0
                    if sc.is_asphalt(x, z) or _in_rects(x, z, rects, pad=0.75):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                chosen = (cx, cz, w, d)
                break
        if chosen:
            break
    if chosen is None:
        print("  [josephplatz] no clear plaza rect found")
        return
    cx, cz, w, d = chosen
    ys = [sample_ground_y(sc.fsb, cx - w * 0.5 + w * i / 4.0, cz - d * 0.5 + d * j / 2.0)
          for i in range(5) for j in range(3)]
    gmax, gmin = max(ys), min(ys)
    top = gmax + 0.07
    bot = gmin - 1.0
    # main paved deck (warm pavers) + granite border band
    _box_w(sc, cx, cz, 1.0, 0.0, w * 0.5, d * 0.5, bot, top, "block_warm_de", skip_bottom=True, uv_scale=1.4)
    # raised granite edge borders (flush bands)
    bw = 0.45
    _box_w(sc, cx, cz - d * 0.5 + bw * 0.5, 1.0, 0.0, w * 0.5, bw * 0.5, top - 0.02, top + 0.025,
           "granite_de", skip_bottom=True, uv_scale=1.2)
    _box_w(sc, cx, cz + d * 0.5 - bw * 0.5, 1.0, 0.0, w * 0.5, bw * 0.5, top - 0.02, top + 0.025,
           "granite_de", skip_bottom=True, uv_scale=1.2)
    _box_w(sc, cx - w * 0.5 + bw * 0.5, cz, 1.0, 0.0, bw * 0.5, d * 0.5, top - 0.02, top + 0.025,
           "granite_de", skip_bottom=True, uv_scale=1.2)
    _box_w(sc, cx + w * 0.5 - bw * 0.5, cz, 1.0, 0.0, bw * 0.5, d * 0.5, top - 0.02, top + 0.025,
           "granite_de", skip_bottom=True, uv_scale=1.2)
    # bronze sculpture on granite plinth near centre
    sx, sz = cx + 0.8, cz + 0.4
    _box_w(sc, sx, sz, 1.0, 0.0, 0.62, 0.62, top - 0.1, top + 0.95, "granite_de", skip_bottom=True)
    _box_w(sc, sx, sz, 1.0, 0.0, 0.48, 0.48, top + 0.95, top + 1.08, "granite_de", skip_bottom=True)
    # abstract bronze figure: twisting tapered torso + head + raised arc
    for k, (ox, oz, hh, hw, ang) in enumerate(((0.0, 0.0, 1.15, 0.22, 0.35),
                                               (0.12, -0.08, 1.05, 0.18, 0.95),
                                               (0.20, 0.02, 0.85, 0.13, 1.55))):
        a = ang * 1.1
        _box_w(sc, sx + ox, sz + oz, math.cos(a), math.sin(a), hw, hw * 0.72,
               top + 1.08 + k * 0.55, top + 1.08 + k * 0.55 + hh, "BronzePatinaDE", skip_bottom=True)
    _box_w(sc, sx + 0.28, sz + 0.05, 1.0, 0.0, 0.19, 0.19, top + 2.55, top + 2.92, "BronzePatinaDE", skip_bottom=True)
    _box_w(sc, sx + 0.28, sz + 0.05, 0.7, 0.7, 0.34, 0.05, top + 2.98, top + 3.03, "BronzePatinaDE", skip_bottom=True)

    # benches facing plaza centre
    bench_specs = [
        (cx - w * 0.5 + 1.5, cz - d * 0.5 + 1.4, 65.0),
        (cx + w * 0.5 - 1.5, cz - d * 0.5 + 1.4, 115.0),
        (cx - w * 0.5 + 1.5, cz + d * 0.5 - 1.4, -65.0),
        (cx + w * 0.5 - 1.5, cz + d * 0.5 - 1.4, -115.0),
    ]
    for (bx, bz, byaw) in bench_specs:
        try:
            _add_lite_bench(sc, bx, bz, yaw_deg=byaw, length=1.8, base_y=top - 0.02)
        except Exception as e:
            print("  [josephplatz bench skip]", type(e).__name__, e)
    # planters flanking the plaza
    for (px, pz) in ((cx - w * 0.5 + 3.6, cz - d * 0.5 + 1.3), (cx + w * 0.5 - 3.6, cz + d * 0.5 - 1.3)):
        try:
            furniture_de.add_hex_concrete_planter(sc, (px, pz), base_y=top - 0.02, with_shrub=True,
                                                  seed=int(abs(px + pz)))
        except Exception as e:
            print("  [josephplatz planter skip]", type(e).__name__, e)
    print("  [josephplatz] plaza at (%.1f,%.1f) %.1fx%.1f top=%.2f" % (cx, cz, w, d, top))
    _PLAZA_INFO["jp_n"] = (cx, cz, w, d, top)


_PLAZA_INFO = {}


# ---------------------------------------------------------------------------
# Block 4: Goethe-Gymnasium galvanized steel mesh schoolyard fence
# ---------------------------------------------------------------------------
def _fence_mesh_mat(sc):
    # Crisp alphaMode=MASK dark wrought-iron / chain-link wire mesh (cutout, reads transparent from distance)
    return _ensure_fence_mask_tex(sc)


def _road_edge_x(sc, z, x_from=7590.0, x_to=7690.0):
    x = x_from
    while x < x_to:
        if sc.is_asphalt(x, z):
            return x
        x += 0.5
    return None


def _add_goethe_fence(sc, rects):
    global _FENCE_PTS
    mesh_mat = _fence_mesh_mat(sc)
    raw = []
    z = -7822.0
    while z <= -7750.0:
        ex = _road_edge_x(sc, z, 7595.0, 7688.0)
        if ex is not None:
            fx = ex - 2.85
            # ensure not inside building rect
            tries = 0
            while _in_rects(fx, z, rects, pad=0.25) and tries < 8:
                fx -= 0.6
                tries += 1
            raw.append((fx, z))
        z += 4.0
    if len(raw) < 4:
        print("  [fence] insufficient edge samples:", len(raw))
        return
    # smooth fence line with 3-point moving average
    pts = []
    for i in range(len(raw)):
        a = raw[max(0, i - 1)]
        b = raw[i]
        c = raw[min(len(raw) - 1, i + 1)]
        pts.append((0.25 * a[0] + 0.5 * b[0] + 0.25 * c[0], b[1]))
    # push every fence vertex west until strictly clear of asphalt (pad 0.5 m)
    def _push_west(px, pz, pad=0.5, max_push=5.0):
        d = 0.0
        while d <= max_push:
            qx = px - d
            ok = True
            for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                           (pad * 0.7, pad * 0.7), (-pad * 0.7, -pad * 0.7),
                           (pad * 0.7, -pad * 0.7), (-pad * 0.7, pad * 0.7)):
                if sc.is_asphalt(qx + ox, pz + oz):
                    ok = False
                    break
            if ok:
                return (qx, pz)
            d += 0.2
        return None
    pushed = []
    for (px, pz) in pts:
        q = _push_west(px, pz, pad=0.55)
        if q is not None:
            pushed.append(q)
    pts = pushed
    if len(pts) < 4:
        print("  [fence] insufficient clear points:", len(pts))
        return
    _FENCE_PTS = list(pts)
    H = 1.85
    n_posts = 0
    seg_skip = 0
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        sl = math.hypot(dx, dz)
        if sl < 0.8:
            continue
        # verify full panel stays clear (interior + 0.25m margin)
        seg_ok = True
        for k in range(7):
            t = k / 6.0
            qx, qz = ax + dx * t, az + dz * t
            if any(sc.is_asphalt(qx + ox, qz + oz) for ox, oz in ((0, 0), (0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25))):
                seg_ok = False
                break
        if not seg_ok:
            seg_skip += 1
            continue
        ux, uz = dx / sl, dz / sl
        ga = sample_ground_y(sc.fsb, ax, az)
        gb = sample_ground_y(sc.fsb, bx, bz)
        # slim dark wrought-iron posts & rails (new anthracite metal)
        for (px, pz, gy) in ((ax, az, ga), (bx, bz, gb)):
            _box_w(sc, px, pz, ux, uz, 0.038, 0.038, gy - 0.55, gy + H + 0.06, "WroughtIronDE", skip_bottom=True)
            n_posts += 1
        ym = 0.5 * (ga + gb)
        # top, mid, bottom rails
        _box_w(sc, 0.5 * (ax + bx), 0.5 * (az + bz), ux, uz, sl * 0.5, 0.024,
               max(ga, gb) + H - 0.055, max(ga, gb) + H + 0.005, "WroughtIronDE", skip_bottom=False)
        _box_w(sc, 0.5 * (ax + bx), 0.5 * (az + bz), ux, uz, sl * 0.5, 0.018,
               ym + 0.02, ym + 0.065, "WroughtIronDE", skip_bottom=False)
        # alpha-MASK cutout chain-link mesh panel (dark wire grid, transparent openings)
        pa = (ax, ga + 0.08, az)
        pb = (bx, gb + 0.08, bz)
        pc = (bx, gb + H - 0.05, bz)
        pd = (ax, ga + H - 0.05, az)
        q = [sc.to_local(*p) for p in (pa, pb, pc, pd)]
        # planar UV tiling ~1.6m per repeat horizontally, 1.6m vertically (crisp wire density)
        e_u = sl / 1.6
        e_v = H / 1.6
        idxs = [sc.mesh.add_vert(*p) for p in q]
        sc.mesh.add_face(idxs, mesh_mat, uvs=[(0, 0), (e_u, 0), (e_u, e_v), (0, e_v)], smooth=False)
    print("  [fence] pts=%d posts=%d skipped=%d" % (len(pts), n_posts, seg_skip))


def _add_school_stop(sc, rects):
    # Schulbushaltestelle Goethe-Gymnasium on Ysenburgstrasse near (7636,-7818)
    ex = _road_edge_x(sc, -7818.0, 7595.0, 7688.0)
    if ex is None:
        return
    px, pz = ex - 1.35, -7818.0
    if not _clear_spot(sc, rects, px, pz, pad=0.7, br=0.4):
        return
    _place_prop(sc, rects, px, pz, furniture_de.add_nvv_stop_pylon, pad=0.8, r_foot=0.45, yaw=140.0)
    bspot = _find_clear_near(sc, rects, ex - 1.6, -7821.5, max_r=3.0, pad=0.9, br=0.5)
    if bspot is not None:
        _add_lite_bench(sc, bspot[0], bspot[1], yaw_deg=50.0, length=1.8)


# ---------------------------------------------------------------------------
# Trees: native tree_*_lod1.glb instances (0 GLB tris), dense canopy
# ---------------------------------------------------------------------------
def _tree_spot_ok(sc, rects, x, z, pad=1.25):
    for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, -pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, pad * 0.7)):
        if sc.is_asphalt(x + dx, z + dz):
            return False
    if _in_rects(x, z, rects, pad=1.2):
        return False
    for (tx, tz) in _PLACED_TREES:
        if math.hypot(x - tx, z - tz) < 6.9:
            return False
    for (cx_, cz_) in _PLACED_CARS:
        if math.hypot(x - cx_, z - cz_) < 3.25:
            return False
    return True


def _add_tree(sc, x, z, k=0):
    if len(_PLACED_TREES) >= 240:
        return False
    sp = ("linden", "linden", "oak", "birch")[k % 4]
    sc_ = 0.84 + 0.05 * ((k * 7 + int(abs(x))) % 5)
    yaw = (k * 73.0 + x * 3.1) % 360.0
    try:
        sc.add_tree((x, z), species=sp, scale=sc_, yaw_deg=yaw)
        _PLACED_TREES.append((x, z))
        return True
    except Exception:
        return False


def _auto_trees(sc, pid, rects, cap):
    x0, x1, z0, z1 = BLOCK_DEFS[pid][2]
    placed = 0
    # 1) priority zones
    forced = []
    if BLOCK_DEFS[pid][3] == "goe_s" and _FENCE_PTS:
        # dense schoolyard canopy behind the fence (west of fence line, east of school)
        fpts = sorted(_FENCE_PTS, key=lambda p: p[1])
        def fence_x_at(z):
            for i in range(len(fpts) - 1):
                if fpts[i][1] <= z <= fpts[i + 1][1]:
                    t = (z - fpts[i][1]) / max(1e-6, fpts[i + 1][1] - fpts[i][1])
                    return fpts[i][0] + (fpts[i + 1][0] - fpts[i][0]) * t
            return fpts[-1][0]
        zz = -7818.0
        while zz <= -7752.0:
            fx = fence_x_at(zz)
            for off in (3.2, 9.4, 15.6):
                forced.append((fx - off, zz + (0.6 if off > 5 else 0.0)))
            zz += 5.4
    if BLOCK_DEFS[pid][3] == "jp_n":
        # linden grove around Josephplatz plaza
        if "jp_n" in _PLAZA_INFO:
            pcx, pcz, pw, pd, ptop = _PLAZA_INFO["jp_n"]
            for (ox, oz) in ((-pw * 0.5 - 2.4, -pd * 0.5 + 1.0), (-pw * 0.5 - 2.4, pd * 0.5 - 1.0),
                             (pw * 0.5 + 2.4, -pd * 0.5 + 1.0), (pw * 0.5 + 2.4, pd * 0.5 - 1.0),
                             (0.0, -pd * 0.5 - 2.2), (0.0, pd * 0.5 + 2.2)):
                forced.append((pcx + ox, pcz + oz))
    # explicit corridor street-tree rows (near curbs, verified clear by _tree_spot_ok)
    street_rows = {
        0: [(7500, -8010), (7500, -7990), (7482, -7972), (7518, -7965), (7505, -7942), (7480, -7925),
            (7520, -7915), (7492, -7898), (7524, -7878), (7500, -7858), (7528, -7842)],
        1: [(7600, -8038), (7640, -8040), (7680, -8044), (7590, -8008), (7612, -7978), (7648, -7964),
            (7580, -7948), (7660, -7932), (7585, -7900), (7608, -7866), (7582, -7844), (7622, -7852),
            (7650, -7850)],
        2: [(7766, -8048), (7782, -8008), (7826, -8008), (7846, -8030), (7775, -7960), (7788, -7940),
            (7772, -7902), (7747, -7844), (7752, -7858), (7746, -7872), (7752, -7886), (7756, -7932),
            (7762, -7978), (7764, -8008), (7726, -8036), (7718, -7992), (7722, -7946), (7732, -7918),
            (7748, -7908), (7832, -8010)],
        3: [(7468, -7820), (7500, -7812), (7536, -7814), (7468, -7786), (7500, -7778), (7536, -7770),
            (7468, -7746), (7504, -7740), (7528, -7736), (7472, -7704), (7508, -7700), (7538, -7696),
            (7470, -7664), (7504, -7658), (7536, -7652), (7470, -7622), (7504, -7616), (7536, -7610),
            (7472, -7578), (7508, -7572), (7538, -7566), (7472, -7534), (7508, -7528), (7538, -7522),
            (7472, -7504), (7510, -7500)],
        4: [(7558, -7822), (7592, -7816), (7628, -7808), (7558, -7782), (7548, -7752), (7562, -7718),
            (7598, -7712), (7634, -7708), (7556, -7672), (7592, -7668), (7628, -7664), (7558, -7634),
            (7596, -7630), (7632, -7624), (7558, -7598), (7594, -7594), (7630, -7588), (7556, -7564),
            (7592, -7560), (7628, -7554), (7558, -7528), (7594, -7524), (7630, -7518), (7560, -7500),
            (7600, -7498), (7636, -7494), (7672, -7736), (7684, -7716)],
        5: [(7718, -7820), (7722, -7792), (7716, -7758), (7718, -7724), (7720, -7690), (7716, -7656),
            (7720, -7620), (7718, -7584), (7722, -7548), (7720, -7514), (7724, -7494), (7880, -7820),
            (7882, -7786), (7886, -7750), (7880, -7716), (7892, -7588), (7888, -7552), (7892, -7518),
            (7752, -7560), (7784, -7562), (7818, -7564), (7700 + 120, -7540)],
    }
    _ROLE_TREE_ROW = {
        "sw_w": 0, "sw_e": 1, "bon": 1, "hub": 2, "ed_w": 2, "ed_e": 2,
        "nw_s": 3, "nw_n": 3, "goe_s": 4, "goe_n": 4,
        "ys_s": 5, "ys_n": 5, "jp_s": 5, "jp_e": 5, "jp_n": 5,
    }
    row_key = _ROLE_TREE_ROW.get(BLOCK_DEFS[pid][3], 0)
    for (tx, tz) in forced + street_rows.get(row_key, []):
        if placed >= cap:
            break
        if not (x0 + 1.5 <= tx <= x1 - 1.5 and z0 + 1.5 <= tz <= z1 - 1.5):
            continue
        if _tree_spot_ok(sc, rects, tx, tz, pad=1.1):
            if _add_tree(sc, tx, tz, k=pid * 31 + placed):
                placed += 1
    # 2) fill along corridors & block interior by deterministic grid scan
    if placed < cap:
        vals = []
        gx = x0 + 3.0
        ix = 0
        while gx < x1 - 2.0:
            gz = z0 + 3.0
            iz = 0
            while gz < z1 - 2.0:
                jx = ((ix * 37 + iz * 19 + pid * 13) % 7) - 3
                jz = ((ix * 23 + iz * 41 + pid * 7) % 7) - 3
                x = gx + jx * 0.85
                z = gz + jz * 0.85
                # priority weight: near corridors first
                dmin = 99.0
                for pts in CORRIDOR_PAIRS.values():
                    d = _dist_to_polyline(x, z, pts)
                    if d < dmin:
                        dmin = d
                # also include hub corridor & Josephstrasse
                d2 = _dist_to_polyline(x, z, [(7730.0, -7830.0), (7745.0, -7890.0), (7756.0, -8000.0)])
                dmin = min(dmin, d2)
                d3 = _dist_to_polyline(x, z, [(7710.0, -7800.0), (7750.0, -7740.0), (7800.0, -7700.0)])
                dmin = min(dmin, d3)
                vals.append((dmin + (ix * 7 + iz * 3 + pid) % 5 * 1.5, x, z))
                gz += 7.2
                iz += 1
            gx += 7.2
            ix += 1
        vals.sort(key=lambda t: t[0])
        for (_, x, z) in vals:
            if placed >= cap:
                break
            if _tree_spot_ok(sc, rects, x, z, pad=1.2):
                if _add_tree(sc, x, z, k=pid * 31 + placed):
                    placed += 1
    print("  [trees] block %d placed %d (cap %d)" % (pid, placed, cap))



def _try_hedge(sc, rects, pts, height=1.1, width=0.78, seed=500):
    """Add organic hedge only if entire padded strip is clear of asphalt & building rects."""
    pad = 2.7
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        ln = max(1e-6, math.hypot(dx, dz))
        ux, uz = dx / ln, dz / ln
        nx, nz = -uz, ux
        ns = max(2, int(math.ceil(ln / 0.8)))
        for k in range(ns + 1):
            px, pz = x0 + ux * ln * k / ns, z0 + uz * ln * k / ns
            for off in (-pad, -pad * 0.5, 0.0, pad * 0.5, pad):
                qx, qz = px + nx * off, pz + nz * off
                if sc.is_asphalt(qx, qz) or _in_rects(qx, qz, rects, pad=0.35):
                    return False
    try:
        sc.add_hedge(pts, height=height, width=width, seed=seed)
        return True
    except Exception as e:
        print("  [hedge skip]", type(e).__name__, e)
        return False

# ---------------------------------------------------------------------------
# Shared per-block street furniture / hedges / details
# ---------------------------------------------------------------------------
def _add_bike_rack(sc, cx, cz, yaw_deg=0.0, loops=3):
    """Authentic German galvanized/dark steel bicycle hoop rack (grounded, zero levitation)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), -math.sin(rad)
    vx, vz = -uz, ux
    gmin = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=1.1))
    # two longitudinal base rails (buried -0.25 m)
    L = loops * 0.62 + 0.16
    _box_w(sc, cx, cz, ux, uz, L * 0.5, 0.028, gmin - 0.25, gmin + 0.04, "WroughtIronDE", skip_bottom=True)
    for k in range(loops):
        off = (k - 0.5 * (loops - 1)) * 0.62
        px = cx + ux * off
        pz = cz + uz * off
        # inverted-U hoop: 2 vertical posts + top bar (5.5 cm ground clearance = 0.80 m tall)
        for sv in (-0.34, 0.34):
            hx = px + vx * sv
            hz = pz + vz * sv
            _box_w(sc, hx, hz, ux, uz, 0.022, 0.022, gmin - 0.20, gmin + 0.78, "WroughtIronDE", skip_bottom=True)
        _box_w(sc, px, pz, vx, vz, 0.34, 0.022, gmin + 0.74, gmin + 0.78, "WroughtIronDE", skip_bottom=True)


def _add_litter_bin(sc, cx, cz, yaw_deg=0.0):
    """German cylindrical municipal litter bin on steel pole with orange lid ring."""
    gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=0.35))
    _cyl_w(sc, cx, cz, gy - 0.25, gy + 0.88, 0.030, "GalvSteelDE", segs=8, cap_top=True)
    _cyl_w(sc, cx, cz, gy + 0.52, gy + 0.92, 0.165, "WroughtIronDE", segs=10, cap_top=False)
    _cyl_w(sc, cx, cz, gy + 0.90, gy + 0.98, 0.178, "BinOrangeDE", segs=10, cap_top=True)
    # base mounting foot
    _cyl_w(sc, cx, cz, gy - 0.22, gy + 0.04, 0.09, "WroughtIronDE", segs=8, cap_top=True)


_CAR_PALETTE = {
    "silver": (190, 194, 198),
    "darkgrey": (44, 50, 60),
    "red": (112, 40, 36),
    "navy": (46, 74, 128),
    "cream": (206, 202, 190),
}
# Curated curbside parking rows (74 validated spots; all strictly off-asphalt, off-building, slope<=0.055m)
_CAR_SPOTS_BY_ROLE = {
    "sw_w": [((7455.0, -8012.0), 83.1, "sedan", "silver"), ((7452.0, -8050.0), 83.1, "wagon", "darkgrey")],
    "sw_e": [((7562.5, -7933.0), 70.5, "sedan", "silver"), ((7562.2, -7921.7), 70.5, "sedan", "darkgrey"),
             ((7564.2, -7927.4), 70.5, "wagon", "red"), ((7566.2, -7933.1), 70.5, "sedan", "navy"),
             ((7576.0, -7925.3), 70.5, "sedan", "silver"), ((7578.0, -7931.0), 70.5, "sedan", "darkgrey")],
    "bon": [((7701.6, -7922.8), -16.2, "sedan", "silver"), ((7699.7, -7966.1), 69.9, "wagon", "navy")],
    "hub": [((7726.0, -7905.2), -104.6, "sedan", "silver"), ((7764.4, -8037.9), 89.3, "wagon", "darkgrey"),
            ((7752.2, -7873.6), 64.2, "sedan", "cream"), ((7770.2, -7925.7), 47.8, "wagon", "red"),
            ((7766.6, -7934.0), -152.5, "sedan", "navy"), ((7759.4, -7894.6), 76.5, "sedan", "silver"),
            ((7756.2, -7888.2), 70.1, "sedan", "darkgrey"), ((7735.2, -7974.9), -91.5, "sedan", "cream"),
            ((7735.0, -7969.2), -93.9, "sedan", "silver")],
    "ed_w": [((7779.3, -7925.6), 47.8, "sedan", "red"), ((7777.3, -7942.1), 40.9, "wagon", "silver")],
    "ed_e": [((7843.0, -8012.0), 221.4, "sedan", "silver"), ((7843.0, -8002.0), 221.4, "wagon", "navy")],
    "nw_s": [((7452.0, -7758.0), 349.1, "sedan", "cream"), ((7474.0, -7818.0), 75.3, "wagon", "darkgrey"),
             ((7477.2, -7688.9), 154.6, "sedan", "silver")],
    "nw_n": [((7513.0, -7482.0), 58.9, "sedan", "silver"), ((7517.0, -7644.0), 239.6, "wagon", "red"),
             ((7520.4, -7648.0), -120.4, "sedan", "navy")],
    "goe_s": [((7550.0, -7724.0), 65.4, "van", "cream"), ((7665.8, -7785.6), -115.9, "sedan", "navy"),
              ((7647.9, -7750.5), -118.9, "sedan", "silver"), ((7644.8, -7744.9), -120.3, "wagon", "darkgrey"),
              ((7642.2, -7739.5), -120.3, "sedan", "red"), ((7654.1, -7760.7), -118.9, "wagon", "navy")],
    "goe_n": [((7548.0, -7519.0), 45.8, "sedan", "darkgrey"), ((7550.0, -7491.0), 57.8, "wagon", "silver"),
              ((7592.9, -7613.3), 54.8, "sedan", "silver"), ((7596.1, -7630.7), -121.1, "sedan", "cream"),
              ((7654.0, -7637.2), 97.3, "wagon", "navy"), ((7661.2, -7638.1), 97.3, "sedan", "silver")],
    "ys_s": [((7678.0, -7826.0), 242.2, "wagon", "silver"), ((7679.0, -7817.0), 242.1, "sedan", "darkgrey"),
             ((7680.0, -7791.0), 242.8, "wagon", "red"), ((7683.1, -7826.5), -117.8, "sedan", "cream"),
             ((7691.3, -7810.6), -117.9, "wagon", "navy"), ((7681.0, -7816.1), -117.9, "sedan", "silver"),
             ((7682.9, -7796.5), -117.2, "van", "darkgrey"), ((7677.5, -7785.6), -115.9, "sedan", "red")],
    "ys_n": [((7677.0, -7634.0), 30.3, "sedan", "silver"), ((7677.0, -7608.0), 30.3, "wagon", "navy"),
             ((7748.0, -7630.4), -10.4, "sedan", "cream"), ((7762.5, -7628.3), -3.5, "van", "navy"),
             ((7739.7, -7631.9), -10.4, "sedan", "darkgrey"), ((7745.4, -7630.1), -10.4, "sedan", "silver"),
             ((7749.9, -7632.6), -10.4, "sedan", "red"), ((7755.8, -7631.4), -10.4, "wagon", "cream"),
             ((7760.7, -7630.8), -3.5, "sedan", "silver")],
    "jp_s": [((7815.0, -7813.0), 315.0, "sedan", "silver"), ((7820.0, -7787.0), 315.0, "wagon", "darkgrey"),
             ((7829.0, -7776.0), 315.7, "sedan", "red")],
    "jp_e": [((7843.0, -7729.0), 133.2, "sedan", "cream"), ((7847.0, -7724.0), 133.2, "sedan", "navy"),
             ((7864.4, -7706.2), -147.8, "sedan", "red"), ((7867.1, -7721.6), -147.8, "wagon", "silver")],
    "jp_n": [((7777.0, -7649.0), 32.6, "wagon", "navy"), ((7777.0, -7642.0), 356.5, "sedan", "silver"),
             ((7789.5, -7638.3), -3.4, "wagon", "darkgrey"), ((7816.3, -7636.9), -3.3, "wagon", "silver"),
             ((7830.4, -7636.1), -3.3, "sedan", "cream"), ((7783.1, -7638.8), -3.4, "sedan", "red"),
             ((7801.9, -7632.7), -2.3, "sedan", "navy"), ((7827.9, -7634.4), -2.3, "wagon", "silver")],
}

# Cycle 6 extra validated curbside parking spots (pushed 63 -> 78 flush cars; budget-safe blocks)
_CAR_SPOTS_EXTRA = {
    "sw_w": [((7454.4, -8007.0), 83.1, "sedan", "silver"), ((7453.1, -8054.9), 83.1, "wagon", "darkgrey"), ((7452.5, -8044.9), 83.1, "wagon", "darkgrey")],
    "ed_w": [((7783.1, -7928.9), 47.8, "sedan", "red"), ((7781.1, -7945.4), 40.9, "wagon", "silver")],
    "ed_e": [((7846.8, -8005.3), 221.4, "wagon", "navy")],
    "nw_n": [((7515.6, -7486.3), 58.9, "sedan", "silver")],
    "goe_s": [((7650.3, -7754.9), -118.9, "sedan", "silver"), ((7656.5, -7765.1), -118.9, "wagon", "navy")],
    "ys_n": [((7767.5, -7628.0), -3.5, "van", "navy")],
    "jp_s": [((7832.6, -7772.5), 315.7, "sedan", "red")],
    "jp_e": [((7862.3, -7719.9), -147.8, "wagon", "silver")],
    "jp_n": [((7794.5, -7638.0), -3.4, "wagon", "darkgrey"), ((7821.3, -7636.6), -3.3, "wagon", "silver"), ((7811.3, -7637.7), -3.3, "wagon", "silver")],
}


def _xform_car(wx, wz, base_y, yaw_deg, lx, ly, lz):
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    dx = lx * c - ly * s
    dz = -(lx * s + ly * c)
    return (wx + dx, base_y + lz, wz + dz)


def _car_box_lite(sc, wx, wz, base_y, yaw, cxl, cyl, z0, z1, dxl, dyl, mat, uv=2.0):
    hx, hy = 0.5 * dxl, 0.5 * dyl
    x0, x1 = cxl - hx, cxl + hx
    y0, y1 = cyl - hy, cyl + hy
    def pt(lx, ly, lz):
        return sc.to_local(*_xform_car(wx, wz, base_y, yaw, lx, ly, lz))
    c000, c100, c110, c010 = pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0)
    c001, c101, c111, c011 = pt(x0, y0, z1), pt(x1, y0, z1), pt(x1, y1, z1), pt(x0, y1, z1)
    ctr = pt(cxl, cyl, 0.5 * (z0 + z1))
    def quad(a, b, c, d, uw, vh):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        qx = (a[0] + b[0] + c[0] + d[0]) * 0.25
        qy = (a[1] + b[1] + c[1] + d[1]) * 0.25
        qz = (a[2] + b[2] + c[2] + d[2]) * 0.25
        pts = (a, b, c, d) if nx * (qx - ctr[0]) + ny * (qy - ctr[1]) + nz * (qz - ctr[2]) >= 0 else (a, d, c, b)
        sc.mesh.add_quad_auto_uv(pts[0], pts[1], pts[2], pts[3], mat, uv_scale=uv)
    quad(c001, c101, c111, c011, dxl / uv, dyl / uv)
    quad(c000, c100, c101, c001, dxl / uv, abs(z1 - z0) / uv)
    quad(c110, c010, c011, c111, dxl / uv, abs(z1 - z0) / uv)
    quad(c100, c110, c111, c101, dyl / uv, abs(z1 - z0) / uv)
    quad(c010, c000, c001, c011, dyl / uv, abs(z1 - z0) / uv)


def _car_loft_lite(sc, wx, wz, base_y, yaw, sections, mat, smooth=True):
    rings = []
    for lx, pts in sections:
        cy = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        ring = [(sc.mesh.add_vert(*sc.to_local(*_xform_car(wx, wz, base_y, yaw, lx, ly, lz))), ly, lz) for ly, lz in pts]
        rings.append((lx, cy, cz, ring))
    np_ = len(rings[0][3])
    for i in range(len(rings) - 1):
        lx0, cy0, cz0, r0 = rings[i]
        lx1, cy1, cz1, r1 = rings[i + 1]
        for j in range(np_):
            jn = (j + 1) % np_
            v00, ly00, lz00 = r0[j]
            v01, ly01, lz01 = r0[jn]
            v11, ly11, lz11 = r1[jn]
            v10, ly10, lz10 = r1[j]
            a = _np_preloaded.array([lx0, ly00, lz00])
            b = _np_preloaded.array([lx0, ly01, lz01])
            c = _np_preloaded.array([lx1, ly11, lz11])
            d = _np_preloaded.array([lx1, ly10, lz10])
            nrm = _np_preloaded.cross(b - a, c - a)
            ctr = 0.25 * (a + b + c + d)
            mid = _np_preloaded.array([0.5 * (lx0 + lx1), 0.5 * (cy0 + cy1), 0.5 * (cz0 + cz1)])
            idxs = (v00, v01, v11, v10) if float(_np_preloaded.dot(nrm, ctr - mid)) >= 0 else (v00, v10, v11, v01)
            sc.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=smooth)
    for idx_end, rev in ((0, True), (-1, False)):
        lx, cy, cz, ring = rings[idx_end]
        c_vi = sc.mesh.add_vert(*sc.to_local(*_xform_car(wx, wz, base_y, yaw, lx, cy, cz)))
        for j in range(np_):
            jn = (j + 1) % np_
            v0, v1 = ring[j][0], ring[jn][0]
            sc.mesh.add_face((c_vi, v0, v1) if rev else (c_vi, v1, v0), mat,
                             uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=smooth)


def _add_parking_pad(sc, cx, cz, yaw, L, W, base_y):
    """Flush paved parking bay (ParkingBayDE inset slab + BordsteinGranitDE granite curb rim) under curbside cars
    on bare/grass/verge FSB terrain. Strictly non-asphalt, flat top => road_hits=0, curb_wavy=0."""
    rad = math.radians(float(yaw))
    ca, sa = math.cos(rad), math.sin(rad)
    rim = 0.16
    hl, hw = L * 0.5 + 0.12, W * 0.5 + 0.22
    def wpt(lx, ly):
        return (cx + lx * ca - ly * sa, cz - (lx * sa + ly * ca))
    cs = [wpt(-hl, -hw), wpt(hl, -hw), wpt(hl, hw), wpt(-hl, hw)]
    test_pts = list(cs) + [wpt(0.0, 0.0), wpt(-hl, 0.0), wpt(hl, 0.0), wpt(0.0, -hw), wpt(0.0, hw)]
    for (qx, qz) in test_pts:
        if sc.is_asphalt(qx, qz):
            return
    y_top = base_y + 0.012
    y_bot = base_y - 0.65
    # pale granite kerb rim (4 top strips) + outer buried skirt
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]
        dx, dz = b[0] - a[0], b[1] - a[1]
        dl = math.hypot(dx, dz) or 1.0
        # inward normal (toward bay centre)
        nx_i, nz_i = -dz / dl, dx / dl
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (cx - mx) * nx_i + (cz - mz) * nz_i < 0:
            nx_i, nz_i = -nx_i, -nz_i
        ia = (a[0] + nx_i * rim, a[1] + nz_i * rim)
        ib = (b[0] + nx_i * rim, b[1] + nz_i * rim)
        _quad_out(sc, [(a[0], y_top, a[1]), (b[0], y_top, b[1]), (ib[0], y_top, ib[1]), (ia[0], y_top, ia[1])],
                  (0, 1, 0), "BordsteinGranitDE", uv_scale=1.4, force_up=True)
        mxo, mzo = mx - cx, mz - cz
        _quad_out(sc, [(a[0], y_top, a[1]), (b[0], y_top, b[1]), (b[0], y_bot, b[1]), (a[0], y_bot, a[1])],
                  (mxo, 0.0, mzo), "ParkBayEdgeDE", uv_scale=1.5)
    # inset bay slab
    hls, hws = hl - rim, hw - rim
    s0 = wpt(-hls, -hws); s1 = wpt(hls, -hws); s2 = wpt(hls, hws); s3 = wpt(-hls, hws)
    _quad_out(sc, [(s0[0], y_top + 0.001, s0[1]), (s1[0], y_top + 0.001, s1[1]),
                   (s2[0], y_top + 0.001, s2[1]), (s3[0], y_top + 0.001, s3[1])],
              (0, 1, 0), "ParkingBayDE", uv_scale=1.5, force_up=True)


def _add_lite_parked_car(sc, cx, cz, yaw, style, color, base_y, with_pad=False):
    """Compact sculpted German passenger car (~250 verts, ported from proven KS-080 model) with flush 8-seg wheels.
    All tire bottoms sit at min local max_ground + 0.006 -> grounded, 0 levitation, 0 road hits."""
    paint_rgb = tuple(float(c) / 255.0 for c in color[:3])
    paint_name = sc.mat_bank.register_car_paint(paint_rgb)
    style = str(style).lower()
    if style == "van":
        L, W, r_w, belt = 4.65, 1.86, 0.33, 0.96
        stations = [(-2.30, 0.76, 0.32, 0.78), (-2.06, 0.90, 0.24, 0.98), (-0.78, 0.95, 0.22, 1.06),
                    (0.58, 0.95, 0.22, 1.06), (1.22, 0.93, 0.23, 1.02), (1.96, 0.88, 0.26, 0.88), (2.28, 0.78, 0.30, 0.74)]
        roof_z = 1.84
        glass_x0, glass_x1 = -1.95, 1.15
        wheel_x = (-1.45, 1.46)
    elif style == "wagon":
        L, W, r_w, belt = 4.50, 1.80, 0.32, 0.86
        stations = [(-2.25, 0.72, 0.30, 0.70), (-2.03, 0.86, 0.24, 0.86), (-0.68, 0.90, 0.22, 0.94),
                    (0.53, 0.90, 0.22, 0.94), (1.28, 0.88, 0.24, 0.88), (1.96, 0.82, 0.26, 0.78), (2.22, 0.72, 0.30, 0.66)]
        roof_z = 1.46
        glass_x0, glass_x1 = -1.90, 1.16
        wheel_x = (-1.37, 1.39)
    else:
        L, W, r_w, belt = 4.32, 1.76, 0.31, 0.84
        stations = [(-2.13, 0.70, 0.30, 0.70), (-1.96, 0.84, 0.24, 0.84), (-0.92, 0.88, 0.22, 0.92),
                    (0.44, 0.88, 0.22, 0.92), (1.12, 0.86, 0.24, 0.86), (1.76, 0.80, 0.26, 0.74), (2.11, 0.70, 0.30, 0.64)]
        roof_z = 1.40
        glass_x0, glass_x1 = -1.40, 1.02
        wheel_x = (-1.31, 1.32)

    if with_pad:
        _add_parking_pad(sc, cx, cz, yaw, L, W, base_y)
    yg = base_y + 0.006
    a = math.radians(float(yaw))
    ca, sa = math.cos(a), math.sin(a)

    def WL(lx, y, lz):
        return sc.to_local(cx + lx * ca - lz * sa, y + yg, cz - (lx * sa + lz * ca))

    def quad(pts, mat, uv=(0, 0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [sc.mesh.add_vert(*p) for p in lp]
        sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    def tri(pts, mat, uv=(0, 0, 0.5, 0.4), exp_c=None):
        lp = [WL(*pt) for pt in pts]
        if exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) / 3.0 - ec[0]
            qy = sum(p[1] for p in lp) / 3.0 - ec[1]
            qz = sum(p[2] for p in lp) / 3.0 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[2], lp[1], lp[0]]
        idxs = [sc.mesh.add_vert(*p) for p in lp]
        sc.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[0], uv[3])])

    # 1) Sculpted body loft with shoulder crease, hood & trunk taper
    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), paint_name, exp_c=(mid_x, 0.45, 0.0))
    end_ext = 0.16 if style == "van" else (0.08 if style == "wagon" else 0.11)
    for r_end, sx_end, sgn_e in ((rings[0], stations[0][0] - end_ext, -1.0), (rings[-1], stations[-1][0] + end_ext, 1.0)):
        hw_e = abs(r_end["b_l"][2]) * 0.86
        e = {
            "b_r": (sx_end, r_end["b_r"][1] + 0.09, -hw_e),
            "b_l": (sx_end, r_end["b_l"][1] + 0.09, hw_e),
            "s_r": (sx_end, r_end["s_r"][1] - 0.06, -hw_e * 0.98),
            "s_l": (sx_end, r_end["s_l"][1] - 0.06, hw_e * 0.98),
            "t_r": (sx_end, r_end["t_r"][1] - 0.05, -hw_e * 0.93),
            "t_l": (sx_end, r_end["t_l"][1] - 0.05, hw_e * 0.93),
        }
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], e[kb], e[ka]), paint_name, exp_c=(sx_end, 0.6, 0.0))
        # flat end face (two quads)
        quad((e["b_r"], e["b_l"], e["s_l"], e["s_r"]), paint_name, exp_c=(sx_end + sgn_e, 0.6, 0.0))
        quad((e["s_l"], e["t_l"], e["t_r"], e["s_r"]), paint_name, exp_c=(sx_end + sgn_e, 0.9, 0.0))
        if sgn_e > 0:
            nose_x = sx_end
            nose_hw = hw_e
        else:
            tail_x = sx_end
            tail_hw = hw_e
    # 2) Raked greenhouse: rear/front windshield, tumblehome side glass, painted roof cap + A/B/C pillars
    x_rb = glass_x0
    x_rt = glass_x0 + 0.52
    x_ft = glass_x1 - 0.62
    x_fb = glass_x1
    z_b, z_t = belt + 0.02, roof_z + 0.05
    hw_b, hw_t = 0.80, 0.70
    RB_L, RB_R = (x_rb, z_b, -hw_b), (x_rb, z_b, hw_b)
    RT_L, RT_R = (x_rt, z_t - 0.012, -hw_t), (x_rt, z_t - 0.012, hw_t)
    FT_L, FT_R = (x_ft, z_t, -hw_t - 0.012), (x_ft, z_t, hw_t + 0.012)
    FB_L, FB_R = (x_fb, z_b, -hw_b - 0.01), (x_fb, z_b, hw_b + 0.01)
    quad((RB_L, RB_R, RT_R, RT_L), "CarGlassDarkDE", exp_c=(x_rb - 1.0, belt + 0.4, 0.0))
    quad((FT_L, FT_R, FB_R, FB_L), "CarGlassDarkDE", exp_c=(x_fb + 1.0, belt + 0.4, 0.0))
    quad((RB_L, RT_L, FT_L, FB_L), "CarGlassDarkDE", exp_c=(0.5 * (x_rb + x_fb), belt + 0.4, -2.0))
    quad((RB_R, RT_R, FT_R, FB_R), "CarGlassDarkDE", exp_c=(0.5 * (x_rb + x_fb), belt + 0.4, 2.0))
    quad((RT_L, RT_R, FT_R, FT_L), paint_name, up=True)
    # 2b) Rear roof shark-fin antenna + rear-window wiper strip (modern German street car silhouette)
    fin_x = 0.5 * (x_rt + x_ft) - 0.18
    fin_y = z_t + 0.004
    for sgn_q in (-1.0, 1.0):
        quad(((fin_x - 0.10, fin_y, sgn_q * 0.022), (fin_x + 0.16, fin_y, sgn_q * 0.022),
              (fin_x + 0.12, fin_y + 0.11, sgn_q * 0.012), (fin_x - 0.05, fin_y + 0.075, sgn_q * 0.012)),
             "CarTireDE", exp_c=(fin_x + 0.03, fin_y + 0.04, sgn_q * 1.0))
    # rear wiper bar across lower rear screen (flush dark strip)
    wy_ = z_b + 0.04
    for sgn_q in (-1.0, 1.0):
        p_a = (x_rb - 0.04 - sgn_q * 0.015, wy_, sgn_q * 0.10)
        p_b = (x_rb + 0.26 - sgn_q * 0.015, z_b + (z_t - z_b) * 0.33, sgn_q * (hw_b - 0.10))
        quad(((p_a[0], p_a[1], p_a[2]), (p_b[0], p_b[1], p_b[2]),
              (p_b[0], p_b[1] + 0.035, p_b[2]), (p_a[0], p_a[1] + 0.035, p_a[2])),
             "CarTireDE", exp_c=(0.5 * (p_a[0] + p_b[0]), 0.5 * (p_a[1] + p_b[1]), sgn_q * 2.0))

    def _gh_pt(s_, t_, sgn_):
        bx = RB_L[0] + (FB_L[0] - RB_L[0]) * s_
        tx = RT_L[0] + (FT_L[0] - RT_L[0]) * s_
        bz = hw_b + (hw_b + 0.01 - hw_b) * s_
        tz_ = hw_t + (hw_t + 0.012 - hw_t) * s_
        return (bx + (tx - bx) * t_, z_b + ((z_t - (0.012 if sgn_ < 0 else 0.0)) - z_b) * t_, sgn_ * ((bz + (tz_ - bz) * t_) + 0.011))

    # Pillars (body colour strips laid exactly on the sloped side-glass plane): C / B / A each side
    for (s0_, s1_) in ((0.0, 0.085), (0.455, 0.545), (0.925, 1.0)):
        for sgn_p in (-1.0, 1.0):
            pts_p = [_gh_pt(s0_, 0.0, sgn_p), _gh_pt(s1_, 0.0, sgn_p), _gh_pt(s1_, 1.0, sgn_p), _gh_pt(s0_, 1.0, sgn_p)]
            quad(pts_p, paint_name, exp_c=(0.5 * (x_rb + x_fb), belt + 0.4, sgn_p * 2.5))
    # Slim painted roof-edge trims + wheel-arch lip highlights
    for sgn_p in (-1.0, 1.0):
        quad(((x_rt + 0.07, z_t + 0.008, sgn_p * (hw_t - 0.075)), (x_ft - 0.05, z_t + 0.008, sgn_p * (hw_t - 0.075)),
              (x_ft - 0.05, z_t + 0.016, sgn_p * (hw_t - 0.115)), (x_rt + 0.07, z_t + 0.016, sgn_p * (hw_t - 0.115))),
             paint_name, exp_c=(0.5 * (x_rt + x_ft), z_t + 0.5, sgn_p * 1.5))
    # Door seam grooves on body flanks (thin dark quads between shoulder and sill)
    for sgn_p in (-1.0, 1.0):
        for xs_ in (0.5 * (x_rb + x_fb) - 0.02, x_fb - 0.72, x_rb + 0.08):
            quad(((xs_, 0.34, sgn_p * 0.885), (xs_ + 0.028, 0.34, sgn_p * 0.885),
                  (xs_ + 0.028, belt - 0.01, sgn_p * 0.935), (xs_, belt - 0.01, sgn_p * 0.935)),
                 "CarTireDE", exp_c=(xs_, belt * 0.6, sgn_p * 2.0))
    # 3) 4 smoother 10-seg wheels (outer+inner tire bands, full 10-gon caps, 10-gon alloy rim disc + hub)
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.085, W * 0.5 - 0.085):
            segs = 10
            outer, inner = [], []
            sgn = 1 if wz_l > 0 else -1
            r_out = 0.098
            for k in range(segs):
                ang = math.tau * k / segs
                wcx_ = wx_l + math.cos(ang) * r_w
                wcy_ = math.sin(ang) * r_w + r_w
                outer.append((wcx_, wcy_, wz_l + r_out * sgn))
                inner.append((wcx_, wcy_, wz_l - r_out * sgn))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            ec_in = (wx_l, r_w, wz_l)
            for cap in (outer, inner):
                for k in range(1, segs - 1):
                    tri((cap[0], cap[k], cap[k + 1]), "CarTireDE", exp_c=ec_in)
            # octagonal alloy rim disc (slightly proud of outer tire face) + hub cap
            rim_c = (wx_l, r_w, wz_l + (r_out + 0.006) * sgn)
            rims = []
            for k in range(segs):
                ang = math.tau * k / segs + math.pi / 10.0
                rims.append((wx_l + math.cos(ang) * r_w * 0.62, math.sin(ang) * r_w * 0.62 + r_w, rim_c[2]))
            for k in range(1, segs - 1):
                tri((rims[0], rims[k], rims[k + 1]), "CarRimDE", exp_c=ec_in)
            r_hub = r_w * 0.22
            hub = [(rim_c[0] + math.cos(math.tau * k / 8) * r_hub, rim_c[1] + math.sin(math.tau * k / 8) * r_hub, rim_c[2] + 0.005 * sgn) for k in range(8)]
            for k in range(1, 7):
                tri((hub[0], hub[k], hub[k + 1]), "CarRimDE", exp_c=ec_in)
            # bright center cap dot (reads as chrome hub highlight)
            r_cap = r_w * 0.085
            cap_c = (rim_c[0], rim_c[1], rim_c[2] + 0.008 * sgn)
            for k in range(5):
                a0 = math.tau * k / 5; a1 = math.tau * (k + 1) / 5
                tri((cap_c, (rim_c[0] + math.cos(a0) * r_cap, rim_c[1] + math.sin(a0) * r_cap, cap_c[2]),
                     (rim_c[0] + math.cos(a1) * r_cap, rim_c[1] + math.sin(a1) * r_cap, cap_c[2])), "GalvSteelDE", exp_c=ec_in)
    # 3b) Flank interpolator for mirrors
    def _flank_yw(xq):
        st = stations
        if xq <= st[0][0]:
            return st[0][2] + 0.02, st[0][1], belt, st[0][3]
        if xq >= st[-1][0]:
            return st[-1][2] + 0.02, st[-1][1], belt, st[-1][3]
        for si in range(len(st) - 1):
            if st[si][0] <= xq <= st[si + 1][0]:
                t_ = (xq - st[si][0]) / max(1e-6, st[si + 1][0] - st[si][0])
                yb_ = (st[si][2] + 0.02) + ((st[si + 1][2] + 0.02) - (st[si][2] + 0.02)) * t_
                hwb_ = st[si][1] + (st[si + 1][1] - st[si][1]) * t_
                hws_ = st[si][3] + (st[si + 1][3] - st[si][3]) * t_
                return yb_, hwb_, belt, hws_
        return st[-1][2] + 0.02, st[-1][1], belt, st[-1][3]

    def _flank_pt(xq, yq, sgn_f):
        yb_, hwb_, yt_, hws_ = _flank_yw(xq)
        t_ = max(0.0, min(1.0, (yq - yb_) / max(1e-6, yt_ - yb_)))
        return (xq, yq, sgn_f * (hwb_ + (hws_ - hwb_) * t_ + 0.010))

    # 3c) Body-colour side-mirror stubs at the A-pillar base (closed 5-quad housing each side)
    x_m = x_fb - 0.78
    for sgn_p in (-1.0, 1.0):
        p_in_b = _flank_pt(x_m, belt + 0.01, sgn_p)
        mp_ = 0.05 if style == "van" else (0.095 if style == "wagon" else 0.105)
        z0_m, z1_m = p_in_b[2], p_in_b[2] + sgn_p * mp_
        xm0, xm1 = x_m - 0.04, x_m + 0.04
        yb_m, yt_m = belt + 0.01, belt + 0.095
        pb0 = (xm0, yb_m, z0_m); pb1 = (xm1, yb_m, z0_m); pt1 = (xm1, yt_m, z0_m); pt0 = (xm0, yt_m, z0_m)
        ob0 = (xm0, yb_m, z1_m); ob1 = (xm1, yb_m, z1_m); ot1 = (xm1, yt_m, z1_m); ot0 = (xm0, yt_m, z1_m)
        em = (x_m, belt + 0.10, 0.5 * (z0_m + z1_m) + sgn_p * 0.3)
        quad((pb0, pb1, pt1, pt0), paint_name, exp_c=em)        # outward face
        quad((ob0, ob1, ot1, ot0), paint_name, exp_c=em)        # inner face
        quad((pb0, pb1, ob1, ob0), paint_name, exp_c=em)        # bottom
        quad((pt0, pt1, ot1, ot0), paint_name, exp_c=em)        # top
        quad((pb1, ob1, ot1, pt1), paint_name, exp_c=em)        # front
    # 3d) Bright door-handle strips + subtle wheel-arch highlight arcs (single flush quads per door flank)
    for sgn_p in (-1.0, 1.0):
        for xh_ in (x_fb - 0.98, 0.5 * (x_rb + x_fb) - 0.10):
            p_a = _flank_pt(xh_, belt - 0.135, sgn_p)
            p_b = _flank_pt(xh_ + 0.17, belt - 0.135, sgn_p)
            p_c = _flank_pt(xh_ + 0.17, belt - 0.085, sgn_p)
            p_d = _flank_pt(xh_, belt - 0.085, sgn_p)
            quad((p_a, p_b, p_c, p_d), "GalvSteelDE", exp_c=(xh_ + 0.08, belt - 0.11, sgn_p * 2.5))
        # thin body-colour wheel-arch eyebrow lips above each wheel (breaks up plain flank)
        for wx_l in wheel_x:
            px0_, px1_ = wx_l - 0.30, wx_l + 0.30
            ya_ = r_w * 2.0 + 0.035
            quad((_flank_pt(px0_, ya_, sgn_p), _flank_pt(px1_, ya_, sgn_p),
                  _flank_pt(px1_, ya_ + 0.045, sgn_p), _flank_pt(px0_, ya_ + 0.045, sgn_p)),
                 paint_name, exp_c=(wx_l, ya_ + 0.02, sgn_p * 2.5))
    # 4) Flush front grille, headlights, taillights & license plates on the flat end faces
    qx_f = nose_x + 0.012
    quad(((qx_f, 0.36, -0.42), (qx_f, 0.36, 0.42), (qx_f, 0.52, 0.42), (qx_f, 0.52, -0.42)),
         "CarTireDE", exp_c=(nose_x + 1.0, 0.44, 0.0))
    for sgn_ in (-1.0, 1.0):
        quad(((qx_f, 0.56, sgn_ * 0.34), (qx_f, 0.56, sgn_ * 0.66), (qx_f, 0.70, sgn_ * 0.66), (qx_f, 0.70, sgn_ * 0.34)),
             "GalvSteelDE", exp_c=(nose_x + 1.0, 0.63, 0.0))
    qx_fp = nose_x + 0.016
    quad(((qx_fp, 0.37, -0.22), (qx_fp, 0.37, 0.22), (qx_fp, 0.49, 0.22), (qx_fp, 0.49, -0.22)),
         "PlateWhiteDE", exp_c=(nose_x + 1.0, 0.43, 0.0))
    qx_t = tail_x - 0.012
    # Euro-style rear plate: dark recess frame, white plate, blue EU band at left, dark character bars
    quad(((qx_t, 0.425, -0.295), (qx_t, 0.425, 0.295), (qx_t, 0.595, 0.295), (qx_t, 0.595, -0.295)),
         "CarTireDE", exp_c=(tail_x - 1.0, 0.51, 0.0))
    qx_t2 = tail_x - 0.020
    # bright high-contrast white plate (Sunlit white, low roughness) + bold blue EU strip with yellow-star dot
    quad(((qx_t2, 0.435, -0.275), (qx_t2, 0.435, 0.275), (qx_t2, 0.585, 0.275), (qx_t2, 0.585, -0.275)),
         "PlateWhiteDE", exp_c=(tail_x - 1.0, 0.51, 0.0))
    qx_t3 = qx_t2 - 0.004
    quad(((qx_t3, 0.437, -0.272), (qx_t3, 0.437, -0.232), (qx_t3, 0.583, -0.232), (qx_t3, 0.583, -0.272)),
         "AralBlueDE", exp_c=(tail_x - 1.0, 0.51, 0.0))
    # tiny yellow EU circle (3x GoldCrossDE quads octagon-ish simplified to 6-tri disc not needed -> 2 quads)
    quad(((qx_t3, 0.490, -0.265), (qx_t3, 0.490, -0.240), (qx_t3, 0.530, -0.240), (qx_t3, 0.530, -0.265)),
         "TactileYellowDE", exp_c=(tail_x - 1.0, 0.51, 0.0))
    # darker, bolder FE-Schrift character bars (6 chars: 2-2-1 pattern) + dark separator dots
    for ch_, wbar_ in ((-0.172, 0.030), (-0.085, 0.075), (-0.015, 0.045), (0.075, 0.075), (0.165, 0.070)):
        quad(((qx_t3 - 0.002, 0.462, ch_ - wbar_ * 0.5), (qx_t3 - 0.002, 0.462, ch_ + wbar_ * 0.5),
              (qx_t3 - 0.002, 0.558, ch_ + wbar_ * 0.5), (qx_t3 - 0.002, 0.558, ch_ - wbar_ * 0.5)),
             "AralBlueDE", exp_c=(tail_x - 1.0, 0.51, 0.0))
    # subtle dark registration-band shadow frame around white plate edge for crisp 5-8m readability
    qx_t4 = qx_t2 + 0.004
    quad(((qx_t4, 0.595, -0.298), (qx_t4, 0.595, 0.298), (qx_t4, 0.615, 0.298), (qx_t4, 0.615, -0.298)),
         "CarTireDE", exp_c=(tail_x - 1.0, 0.6, 0.0))
    # chrome rear trunk badge / handle strip above plate (bright GalvSteelDE bar)
    quad(((tail_x - 0.012, 0.635, -0.11), (tail_x - 0.012, 0.635, 0.11), (tail_x - 0.012, 0.675, 0.11), (tail_x - 0.012, 0.675, -0.11)),
         "GalvSteelDE", exp_c=(tail_x - 1.0, 0.65, 0.0))
    for sgn_ in (-1.0, 1.0):
        quad(((qx_t, 0.56, sgn_ * 0.36), (qx_t, 0.56, sgn_ * 0.68), (qx_t, 0.72, sgn_ * 0.68), (qx_t, 0.72, sgn_ * 0.36)),
             "RedSteelDE", exp_c=(tail_x - 1.0, 0.64, 0.0))
    # Collision box + telemetry
    sc.prop_anchors.append({
        "kind": "car_lite_" + style,
        "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(yg, 3),
        "anchor_y": round(yg, 3),
        "bottom_y": round(yg, 3),
        "embed_m": 0.0,
        "overridden_base": True,
    })
    sc.register_collision_box(
        "%s_car_%02d" % (sc.name, len(sc.collision_boxes) + 1),
        "vehicle", cx, cz, L, W, float(yaw) + 90.0, yg, 1.45,
    )


def _add_lite_post_box(sc, cx, cz, yaw_deg=0.0, base_y=None):
    """Low-poly German Deutsche Post yellow pillar box (~64 verts vs 810): steel pedestal + yellow cabinet + slot/label."""
    gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=0.45)) if base_y is None else float(base_y)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), -math.sin(rad)
    vx, vz = -uz, ux
    _box_w(sc, cx, cz, ux, uz, 0.23, 0.20, gy - 0.22, gy + 0.30, "WroughtIronDE", skip_bottom=True)  # pedestal
    _box_w(sc, cx, cz, ux, uz, 0.29, 0.25, gy + 0.30, gy + 1.02, "TactileYellowDE", skip_bottom=False)  # yellow cabinet
    _box_w(sc, cx, cz, ux, uz, 0.31, 0.27, gy + 1.02, gy + 1.08, "WroughtIronDE", skip_bottom=False)   # dark cap
    # slot + white label on front (-v face)
    fx_, fz_ = cx - vx * 0.262, cz - vz * 0.262
    _box_w(sc, fx_, fz_, ux, uz, 0.18, 0.008, gy + 0.74, gy + 0.80, "ShopBoxDarkDE", skip_bottom=False)
    _box_w(sc, fx_, fz_, ux, uz, 0.10, 0.010, gy + 0.44, gy + 0.62, "WhiteFrameDE", skip_bottom=False)


def _add_lite_bench(sc, cx, cz, yaw_deg=0.0, length=1.8, base_y=None):
    """Low-poly German park bench (~130 verts vs 1344 for add_german_park_bench): timber slats + steel frames."""
    gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=0.9)) if base_y is None else float(base_y)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), -math.sin(rad)
    vx, vz = -uz, ux
    hl = 0.5 * length
    # 2 cast galvanized frame legs (buried 0.18 m)
    for su in (-hl + 0.24, hl - 0.24):
        px, pz = cx + ux * su, cz + uz * su
        _box_w(sc, px, pz, vx, vz, 0.035, 0.22, gy - 0.18, gy + 0.44, "GalvSteelDE", skip_bottom=True)
        _box_w(sc, px - vx * 0.16, pz - vz * 0.16, ux, uz, 0.035, 0.035, gy + 0.40, gy + 0.88, "GalvSteelDE", skip_bottom=True)
    # 3 warm timber seat slats (doubleSided BenchTimberDE quads = 12 verts!)
    for k, (ov, yy) in enumerate(((-0.16, 0.45), (0.0, 0.45), (0.16, 0.45))):
        _quad_out(sc, [(cx + ux * hl - vx * (ov + 0.065), gy + yy, cz + uz * hl - vz * (ov + 0.065)),
                       (cx + ux * hl - vx * (ov - 0.065), gy + yy, cz + uz * hl - vz * (ov - 0.065)),
                       (cx - ux * hl - vx * (ov - 0.065), gy + yy, cz - uz * hl - vz * (ov - 0.065)),
                       (cx - ux * hl - vx * (ov + 0.065), gy + yy, cz - uz * hl - vz * (ov + 0.065))],
                  (0, 1, 0), "BenchTimberDE", uv_scale=1.5, force_up=True)
    # 2 angled timber backrest slats
    for yy, bv in ((0.62, 0.15), (0.80, 0.18)):
        _quad_out(sc, [(cx + ux * hl - vx * (bv - 0.02), gy + yy, cz + uz * hl - vz * (bv - 0.02)),
                       (cx - ux * hl - vx * (bv - 0.02), gy + yy, cz - uz * hl - vz * (bv - 0.02)),
                       (cx - ux * hl - vx * (bv + 0.02), gy + yy + 0.11, cz - uz * hl - vz * (bv + 0.02)),
                       (cx + ux * hl - vx * (bv + 0.02), gy + yy + 0.11, cz + uz * hl - vz * (bv + 0.02))],
                  (-vx, 0.3, -vz), "BenchTimberDE", uv_scale=1.5)


def _add_lite_bollard(sc, cx, cz, height=0.92):
    """Low-poly German anthracite drop-post bollard with reflective band (~50 verts vs 456)."""
    gy = float(footprint_min_ground_y(sc.fsb, cx, cz, footprint_r=0.3))
    _cyl_w(sc, cx, cz, gy - 0.20, gy + height, 0.052, "WroughtIronDE", segs=6, cap_top=True)
    _cyl_w(sc, cx, cz, gy + height - 0.20, gy + height - 0.09, 0.058, "FurnDE_WhiteReflective" if False else "WhiteFrameDE", segs=6, cap_top=False)
    _cyl_w(sc, cx, cz, gy - 0.16, gy + 0.03, 0.085, "WroughtIronDE", segs=6, cap_top=True)


def _all_brects():
    out = []
    for b, corners in _global_kept_buildings():
        bb = _rect_aabb(corners)
        out.append((bb[0] - 0.6, bb[1] + 0.6, bb[2] - 0.6, bb[3] + 0.6))
    return out


def _add_parked_cars(sc, pid, rects):
    """Flush-seated parked vehicles along Josephplatz, Josephstrasse, Gartenstrasse & Ysenburgstrasse (wheel_sink=0)."""
    role = BLOCK_DEFS[pid][3]
    x0b, x1b, z0b, z1b = BLOCK_DEFS[pid][2]
    grects = _all_brects()
    n = 0
    for (cx, cz), yaw, style, cname in (_CAR_SPOTS_BY_ROLE.get(role, []) + _CAR_SPOTS_EXTRA.get(role, [])):
        if not (x0b + 2.0 <= cx <= x1b - 2.0 and z0b + 2.0 <= cz <= z1b - 2.0):
            continue
        L = 4.95 if style == "van" else (4.62 if style == "wagon" else 4.46)
        W = 1.92 if style == "van" else (1.80 if style == "wagon" else 1.78)
        rad = math.radians(yaw)
        ca, sa = math.cos(rad), math.sin(rad)
        ok = True
        ys = []
        # include mirror overhang pad (0.17 m beyond body half-width + 0.34 m outer safety halo) so zero opaque vertex sits over asphalt
        # grects already includes 0.6 m margin around each building footprint -> use pad=0.0 for safe 0.6 m clearance
        for lx in (-L * 0.5, -L * 0.25, 0.0, L * 0.25, L * 0.5):
            for ly in (-W * 0.5 - 0.17, 0.0, W * 0.5 + 0.17):
                qx = cx + lx * ca - ly * sa
                qz = cz - (lx * sa + ly * ca)
                if sc.is_asphalt(qx, qz) or _in_rects(qx, qz, grects, pad=0.0):
                    ok = False
                    break
                y = max(sc.fsb.hgt_at(qx, qz), min(sc.fsb.surface_y(qx, qz, mode="max_ground"),
                                                     sc.fsb.hgt_at(qx, qz) + 1.2))
                ys.append(y)
            if not ok:
                break
        if not ok or (max(ys) - min(ys)) > 0.055:
            continue
        try:
            try:
                hits_m = set(int(mm_) for mm_, _, _ in sc.fsb.hits_at(cx, cz))
            except Exception:
                hits_m = set()
            # paved bay pad when car sits on bare terrain / grass / verge / dirt / gravel / path / cycle (paved mats skip)
            _paved_mats = {0, 1, 2, 3, 8, 10, 14}
            need_pad = (len(hits_m) == 0) or all(m not in _paved_mats for m in hits_m)
            _add_lite_parked_car(sc, cx, cz, yaw, style, _CAR_PALETTE.get(cname, _CAR_PALETTE["silver"]),
                                 base_y=min(ys), with_pad=need_pad)
            _PLACED_CARS.append((cx, cz))
            n += 1
        except Exception as e:
            print("  [car skip]", pid, cx, cz, type(e).__name__, e)
    print("  [cars] block %d (%s) placed=%d" % (pid, role, n))


_FURN_BY_ROLE = {
    "sw_w": {
        "benches": [(7503.5, -7976.5), (7518.5, -7976.5)],
        "planters": [(7491.5, -7976.5), (7497.5, -7904.5)],
        "signs": [(7539.5, -7967.5), (7503.5, -7994.5)],
        "bollards": [(7506.5, -7976.5), (7500.5, -7976.5)],
        "posts": [(7548.5, -7958.5)],
        "racks": [(7512.5, -7970.5), (7527.5, -7985.5)],
        "bins": [(7512.5, -7976.5), (7491.5, -7904.5)],
    },
    "sw_e": {
        "benches": [(7595.5, -7946.5), (7619.5, -7946.5)],
        "planters": [(7595.5, -7964.5)],
        "signs": [(7580.5, -7937.5), (7634.5, -7928.5)],
        "bollards": [(7592.5, -7946.5), (7622.5, -7946.5)],
        "posts": [(7640.5, -7946.5)],
        "racks": [(7583.5, -7946.5), (7595.5, -7973.5)],
        "bins": [(7628.5, -7946.5), (7613.5, -7949.5)],
    },
    "bon": {
        "benches": [(7702.5, -7934.5), (7681.5, -7916.5)],
        "planters": [(7693.5, -7925.5), (7666.5, -7916.5)],
        "signs": [(7699.5, -7967.5), (7678.5, -7898.5)],
        "bollards": [(7699.5, -7934.5), (7678.5, -7916.5)],
        "posts": [(7681.5, -7928.5)],
        "racks": [(7681.5, -7907.5), (7657.5, -7916.5)],
        "bins": [(7702.5, -7940.5), (7675.5, -7907.5)],
    },
    "hub": {
        "benches": [(7742.5, -7937.5), (7727.5, -7955.5)],
        "planters": [(7760.5, -7937.5), (7763.5, -7955.5)],
        "signs": [(7757.5, -7910.5), (7733.5, -7982.5)],
        "bollards": [(7742.5, -7943.5), (7742.5, -7934.5)],
        "posts": [(7769.5, -7946.5)],
        "racks": [(7727.5, -7964.5), (7763.5, -7925.5)],
        "bins": [(7763.5, -7946.5), (7769.5, -7955.5)],
    },
    "ed_w": {
        "benches": [(7798.5, -7961.5), (7780.5, -7952.5)],
        "planters": [(7786.5, -7961.5), (7789.5, -7979.5)],
        "signs": [(7834.5, -7967.5), (7777.5, -7922.5)],
        "bollards": [(7798.5, -7952.5), (7789.5, -7961.5)],
        "posts": [(7783.5, -7988.5)],
        "racks": [(7780.5, -7979.5), (7780.5, -7967.5)],
        "bins": [(7780.5, -7961.5), (7777.5, -7934.5)],
    },
    "ed_e": {
        "benches": [(7872.5, -7949.5), (7860.5, -7940.5)],
        "planters": [(7884.5, -7940.5), (7878.5, -7931.5)],
        "signs": [(7848.5, -7955.5), (7893.5, -7964.5)],
        "bollards": [(7866.5, -7940.5), (7863.5, -7940.5)],
        "posts": [(7860.5, -7958.5)],
        "racks": [(7854.5, -7949.5), (7896.5, -7931.5)],
        "bins": [(7854.5, -7940.5), (7872.5, -7937.5)],
    },
    "nw_s": {
        "benches": [(7494.5, -7746.5), (7506.5, -7737.5)],
        "planters": [(7512.5, -7728.5), (7500.5, -7719.5)],
        "signs": [(7473.5, -7728.5), (7485.5, -7764.5)],
        "bollards": [(7497.5, -7746.5), (7491.5, -7746.5)],
        "posts": [],
        "racks": [(7503.5, -7728.5), (7515.5, -7737.5)],
        "bins": [(7497.5, -7740.5), (7488.5, -7719.5)],
    },
    "nw_n": {
        "benches": [(7497.5, -7557.5), (7482.5, -7566.5)],
        "planters": [(7506.5, -7566.5), (7488.5, -7584.5)],
        "signs": [(7530.5, -7554.5), (7536.5, -7521.5)],
        "bollards": [(7509.5, -7566.5), (7488.5, -7563.5)],
        "posts": [],
        "racks": [(7497.5, -7548.5), (7482.5, -7578.5)],
        "bins": [(7515.5, -7566.5), (7503.5, -7554.5)],
    },
    "goe_s": {
        "benches": [(7626.5, -7773.5), (7635.5, -7755.5)],
        "planters": [(7638.5, -7773.5), (7644.5, -7764.5)],
        "signs": [(7629.5, -7791.5), (7641.5, -7737.5)],
        "bollards": [(7629.5, -7773.5), (7623.5, -7782.5)],
        "posts": [],
        "racks": [(7644.5, -7755.5), (7638.5, -7782.5)],
        "bins": [(7638.5, -7764.5), (7629.5, -7782.5)],
    },
    "goe_n": {
        "benches": [(7596.5, -7606.5), (7632.5, -7579.5)],
        "planters": [(7638.5, -7588.5), (7629.5, -7561.5)],
        "signs": [(7572.5, -7579.5), (7626.5, -7615.5)],
        "bollards": [(7593.5, -7606.5), (7629.5, -7570.5)],
        "posts": [],
        "racks": [(7596.5, -7615.5), (7617.5, -7552.5)],
        "bins": [(7587.5, -7606.5), (7638.5, -7579.5)],
    },
    "ys_s": {
        "benches": [(7725.5, -7737.5), (7713.5, -7755.5)],
        "planters": [(7728.5, -7764.5), (7743.5, -7755.5)],
        "signs": [(7722.5, -7719.5), (7713.5, -7773.5)],
        "bollards": [(7722.5, -7737.5), (7728.5, -7737.5)],
        "posts": [(7716.5, -7710.5)],
        "racks": [(7725.5, -7728.5), (7716.5, -7764.5)],
        "bins": [(7716.5, -7719.5), (7719.5, -7773.5)],
    },
    "ys_n": {
        "benches": [(7725.5, -7570.5), (7713.5, -7561.5)],
        "planters": [(7731.5, -7561.5), (7725.5, -7552.5)],
        "signs": [(7701.5, -7579.5), (7725.5, -7534.5)],
        "bollards": [(7722.5, -7570.5), (7728.5, -7570.5)],
        "posts": [(7713.5, -7576.5)],
        "racks": [(7698.5, -7570.5), (7725.5, -7543.5)],
        "bins": [(7716.5, -7570.5), (7722.5, -7576.5)],
    },
    "jp_s": {
        "benches": [(7822.5, -7776.5), (7780.5, -7749.5)],
        "planters": [(7795.5, -7731.5), (7831.5, -7767.5)],
        "signs": [(7822.5, -7731.5), (7807.5, -7719.5)],
        "bollards": [(7825.5, -7776.5), (7834.5, -7767.5)],
        "posts": [(7813.5, -7785.5)],
        "racks": [(7822.5, -7785.5), (7834.5, -7776.5)],
        "bins": [(7828.5, -7782.5), (7819.5, -7791.5)],
    },
    "jp_e": {
        "benches": [(7863.5, -7746.5), (7875.5, -7737.5)],
        "planters": [(7860.5, -7764.5), (7854.5, -7755.5)],
        "signs": [(7854.5, -7728.5), (7884.5, -7719.5)],
        "bollards": [(7869.5, -7755.5), (7866.5, -7746.5)],
        "posts": [],
        "racks": [(7854.5, -7746.5), (7866.5, -7737.5)],
        "bins": [(7860.5, -7752.5), (7848.5, -7755.5)],
    },
    "jp_n": {
        "benches": [(7810.5, -7578.5), (7867.5, -7578.5)],
        "planters": [(7810.5, -7560.5), (7804.5, -7587.5)],
        "signs": [(7795.5, -7569.5), (7798.5, -7605.5)],
        "bollards": [(7810.5, -7569.5), (7807.5, -7578.5)],
        "posts": [(7801.5, -7551.5)],
        "racks": [(7810.5, -7551.5), (7801.5, -7596.5)],
        "bins": [(7867.5, -7587.5), (7801.5, -7578.5)],
    },
}


def _add_block_details(sc, pid, rects):
    x0, x1, z0, z1 = BLOCK_DEFS[pid][2]
    role = BLOCK_DEFS[pid][3]
    # continuous sidewalk paver ribbons along all named corridor streets (auto OSM scan)
    try:
        _auto_corridor_pavers(sc, pid, rects)
    except Exception as e:
        print("  [pavers fail] block %d: %s %s" % (pid, type(e).__name__, e))
    if role == "hub":
        try:
            _add_bike_pad_connector(sc)
        except Exception as e:
            print("  [bike_pad_conn fail]", type(e).__name__, e)
    if role == "jp_n":
        _add_josephplatz(sc, rects)
    spec = _FURN_BY_ROLE.get(role, {})
    seed_base = (pid + 1) * 17
    for bi, (bx, bz) in enumerate(spec.get("benches", [])):
        spot = _find_clear_near(sc, rects, bx, bz, max_r=6.0, pad=1.1, br=0.6)
        if spot is not None:
            _add_lite_bench(sc, spot[0], spot[1], yaw_deg=(25.0 + pid * 37.0 + bi * 115.0) % 360.0, length=1.8)
    for pi, (px, pz) in enumerate(spec.get("planters", [])):
        _place_prop(sc, rects, px, pz, furniture_de.add_hex_concrete_planter, pad=1.2, r_foot=0.85, max_r=6.0,
                    with_shrub=True, seed=seed_base + pi)
    for si, (sx, sz) in enumerate(spec.get("signs", [])):
        _place_prop(sc, rects, sx, sz, sc.add_stvo_sign, pad=0.7, r_foot=0.45, max_r=5.0,
                    code="Z205" if si == 0 else ("H" if role in ("sw_w", "ed_w", "hub", "ys_s") else "Z101"),
                    yaw=(170.0 + pid * 23.0 + si * 47.0) % 360.0, height=2.2 if si == 0 else 2.4)
    for bi, (bx, bz) in enumerate(spec.get("bollards", [])):
        spot = _find_clear_near(sc, rects, bx, bz, max_r=4.0, pad=0.7, br=0.5)
        if spot is not None:
            _add_lite_bollard(sc, spot[0], spot[1], height=0.92)
    for pi, (px, pz) in enumerate(spec.get("posts", [])):
        pspot = _find_clear_near(sc, rects, px, pz, max_r=5.0, pad=0.8, br=0.5)
        if pspot is not None:
            _add_lite_post_box(sc, pspot[0], pspot[1], yaw_deg=(15.0 + pid * 13.0) % 360.0)
    for ri, (rx, rz) in enumerate(spec.get("racks", [])):
        _add_bike_rack(sc, rx, rz, yaw_deg=(15.0 + pid * 31.0 + ri * 60.0) % 360.0, loops=3)
    for bi, (bx, bz) in enumerate(spec.get("bins", [])):
        _add_litter_bin(sc, bx, bz, yaw_deg=(20.0 + pid * 29.0) % 360.0)


# ---------------------------------------------------------------------------
# Export & registration
# ---------------------------------------------------------------------------
def _export_scene(scene, out_glb, max_mib=2.20):
    for b in scene.building_records:
        b.flush_faces()
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    # Subtle self-illumination on traffic/tram signal lenses so lit aspects read clearly in daylight
    try:
        for _m in bpy.data.materials:
            _nm = getattr(_m, "name", "")
            if _nm.startswith("SignalRedDE") or _nm.startswith("SignalAmberDE") or _nm.startswith("SignalGreenDE"):
                if not _m.use_nodes:
                    _m.use_nodes = True
                _nt = _m.node_tree
                for _nd in _nt.nodes:
                    if _nd.type == "BSDF_PRINCIPLED":
                        _ec = (0.96, 0.06, 0.04) if _nm.startswith("SignalRed") else ((1.0, 0.62, 0.03) if _nm.startswith("SignalAmber") else (0.05, 0.88, 0.28))
                        if "Emission Color" in _nd.inputs:
                            _nd.inputs["Emission Color"].default_value = (_ec[0], _ec[1], _ec[2], 1.0)
                        if "Emission Strength" in _nd.inputs:
                            _nd.inputs["Emission Strength"].default_value = 0.85
    except Exception as _e:
        print("  [emit boost skip]", type(_e).__name__, _e)
    tris_est = scene.mesh.triangle_count()
    print("  [build] %s: %d verts, %d polys, %d tris" % (scene.name, len(scene.mesh.verts),
                                                         len(scene.mesh.faces), tris_est), flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb, export_format="GLB", use_selection=True, export_yup=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_apply=True,
    )
    last_err = None
    for jq, max_op in ((80, 512), (78, 448), (76, 448), (75, 384), (72, 384), (66, 384), (60, 320), (54, 320), (48, 256), (42, 256)):
        try:
            o, f = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            print("    [compact] %s: %.3f MiB (jq=%d, side=%d)" % (
                os.path.basename(out_glb), f / 1048576.0, jq, max_op), flush=True)
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    rep = {
        "ok": True,
        "size_mib": round(os.path.getsize(out_glb) / (1024 * 1024), 4),
        "tris": int(tris_est),
        "collision_boxes": list(getattr(scene, "collision_boxes", []) or []),
        "tree_instances": list(getattr(scene, "tree_instances", []) or []),
        "masks": list(getattr(scene, "masks", []) or []),
        "road_hits": [],
        "errors": [],
    }
    return rep


def main():
    specs = []
    summary = {}
    for pid, (bid, name, rect, role) in enumerate(BLOCK_DEFS):
        t0 = __import__("time").time()
        _BLADE_CAP[pid] = [0, _BLADE_LIMITS[pid]]
        x0, x1, z0, z1 = rect
        anchor = (0.5 * (x0 + x1), 0.5 * (z0 + z1))
        sc = MapScene(name=bid, tiles=TILES, anchor_xz=anchor, radius=230.0)
        _register_solids(sc)
        rects = _block_brects(pid)
        items = _select_block_buildings(pid)
        nb = nc = 0
        for idx, (bl, corners) in enumerate(items):
            try:
                if str(bl.get("building_type") or "").lower() == "church":
                    r = _add_church(sc, bl, corners, pid, idx)
                    if r is not None:
                        nc += 1
                else:
                    r = _add_building(sc, bl, corners, idx, pid, dense=False, shop_budget=None)
                    if r is not None:
                        nb += 1
            except Exception as e:
                print("  [bld skip] block %d idx %d: %s %s" % (pid, idx, type(e).__name__, e))
        if role == "hub":
            _add_weserspitze_hub(sc, rects)
            _add_apron_markings(sc)
        elif role == "goe_s":
            _add_goethe_fence(sc, rects)
            _add_school_stop(sc, rects)
        _add_parked_cars(sc, pid, rects)
        _add_block_details(sc, pid, rects)
        _add_crosswalks(sc, pid)
        _auto_trees(sc, pid, rects, _TREE_CAP[pid])
        glb_path = os.path.join(ASSETS_DIR, "landmarks", bid + ".glb")
        rep = _export_scene(sc, glb_path, max_mib=2.15)
        print("[%s] blds=%d churches=%d tris=%d size=%.2f MiB trees=%d colliders=%d (%.1fs)" % (
            bid, nb, nc, rep["tris"], rep["size_mib"], len(rep["tree_instances"]),
            len(rep["collision_boxes"]), __import__("time").time() - t0), flush=True)
        summary[bid] = {
            "ok": True, "size_mib": rep["size_mib"], "tris": rep["tris"],
            "buildings": nb, "churches": nc, "trees": len(rep["tree_instances"]),
        }
        specs.append({
            "scene": sc, "id": bid, "name": name, "glb": glb_path, "report": rep,
        })
    reg = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    n_entries = len(reg.get("entries", [])) if isinstance(reg, dict) else "?"
    print("[REGISTER] result keys=%s entries=%s" % (list(reg.keys()) if isinstance(reg, dict) else reg,
                                                    n_entries), flush=True)
    # remove stale older-cycle GLBs no longer registered (keep ks052_weserspitze_hub.glb - reused in Cycle 4)
    for old in ("ks052_south_sw.glb", "ks052_south_se.glb", "ks052_north_nw.glb",
                "ks052_north_ne.glb", "ks052_south_sankt_bonifatius.glb.raw.glb",
                "ks052_hub_edeka.glb", "ks052_goethe_bruederkirche.glb",
                "ks052_nw_west.glb", "ks052_ysenb_ost.glb",
                "ks052_josephplatz.glb.raw.glb", "ks052_josephplatz.glb.raw.glb.raw.glb"):
        p_old = os.path.join(ASSETS_DIR, "landmarks", old)
        if os.path.exists(p_old):
            try:
                os.remove(p_old)
            except OSError:
                pass
    try:
        with open(os.path.join(SDIR, "build", "cycle5_build_summary.json"), "w") as f:
            json.dump({"blocks": summary}, f, indent=2)
    except Exception:
        pass


if __name__ == "__main__":
    main()
