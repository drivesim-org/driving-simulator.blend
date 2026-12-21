#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-091 — Harleshausen West / Daspel (Tier 3, Harleshausen) — Cycle 3 builder.

Splits sector bbox [200, 1500, -9350, -8250] into 8 strictly disjoint sub-block GLBs
(each <= 2.15 MiB target / 2.20 MiB hard cap) with rich 4-sided residential facades,
3D Erker bays, shutters, balconies, gable attic windows, chimneys, dormers, solar PV,
complex L-shaped wing decomposition, ground-floor retail frontages with colored side-cheek
awnings & fascia signage along Wilhelm-Fuehrer-Strasse / Rasenallee / Daspel,
bespoke heroes (Habichtswald lookout tower, school, 15.5m mansard block, AWO Saengelsrain,
16.55m Daspel block, 15.19m hillside block, Harleshausen clinic), German-stripe zebra
crossings + granite refuge island at the Rasenallee & school crossings, lightweight
recycling bays / bike racks / campus furniture, stepped hillside retaining-wall stairs &
driveway aprons, smooth curbs/sidewalks, retaining walls, fences, hedges, lamps, and
dense Habichtswald mixed native forest (0 GLB tris).

Zones (strictly disjoint rectangular tiling, 8 blocks):
  1. ks091_habichtswald_school        [200,  905, -9038, -8250]
  2. ks091_west_sonnenhang            [200,  910, -9350, -9038]
  3. ks091_central_north_awo          [905, 1220, -9038, -8250]
  4. ks091_central_south_daspel       [910, 1070, -9350, -9038]
  5. ks091_east_sonnenhang_mid        [1070, 1300, -9350, -9038]
  6. ks091_east_clinic_harleshausen   [1220, 1500, -8847, -8250] (clinic north)
  7. ks091_east_harleshausen_mid      [1220, 1500, -9038, -8847] (Seeberg / mid)
  8. ks091_east_sonnenhang_south      [1300, 1500, -9350, -9038]
"""
import math
import os
import random
import sys

import numpy  # noqa: F401
import PIL  # noqa: F401

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de

SID = "KS-091"
TILES = [
    [400, 381], [400, 382], [400, 383],
    [401, 381], [401, 382], [401, 383],
    [402, 381], [402, 382], [402, 383],
]
ANCHOR = (850.0, -8800.0)

# Strictly disjoint sub-block rectangles tiling [200, 1500, -9350, -8250]
# Cycle 4: Z3/Z6a border moved from x=1220 to x=1150 to relieve Z3 (65 -> 54 blds), dropping compact=True.
ZONE_BOUNDS = [
    ("ks091_habichtswald_school", [200.0, 905.0, -9038.0, -8250.0]),
    ("ks091_west_sonnenhang", [200.0, 910.0, -9350.0, -9038.0]),
    ("ks091_central_north_awo", [905.0, 1220.0, -9038.0, -8250.0]),
    ("ks091_central_south_daspel", [910.0, 1070.0, -9350.0, -9038.0]),
    ("ks091_east_sonnenhang_mid", [1070.0, 1300.0, -9350.0, -9038.0]),
    ("ks091_east_clinic_harleshausen", [1150.0, 1500.0, -8847.0, -8250.0]),
    ("ks091_east_harleshausen_mid", [1220.0, 1500.0, -9038.0, -8847.0]),
    ("ks091_east_sonnenhang_south", [1300.0, 1500.0, -9350.0, -9038.0]),
]

# Cycle 3 ground-floor retail frontages: id -> (face_normal(nx,nz), sign_text, awning_mat, roof_override)
RETAIL_SPECS = {
    # Zone 1 — Rasenallee frontages
    "Building_DEHE06180000yDGN": ((-0.96, -0.29), "BLUMEN UND GARTEN", "ks091_awning_green", None),
    "Building_DEHE06180000yDHG": ((0.06, 1.00), "BISTRO RASENALLEE", "ks091_awning_red", None),
    "way/342666361": ((-0.04, -1.00), "MODE UND SCHUHE", "ks091_awning_blue", None),
    "way/373468458": ((-0.05, -1.00), "SPARKASSE FILIALE", "ks091_awning_red", None),
    # Zone 2 — Sonnenhang
    "way/376114528": ((-0.99, -0.16), "BACKEREI SONNENHANG", "ks091_awning_red", None),
    # Zone 3 — Wilhelm-Fuehrer-Strasse / Seeberg / Saengelsrain local centre
    "way/341855328": ((0.34, 0.94), "BAECKEREI MEISSNER", "ks091_awning_red", None),
    "way/341855337": ((0.90, -0.43), "NAHKAUF DASPEL", "ks091_awning_green", "flat"),
    "way/341855336": ((-0.91, 0.41), "METZGEREI LANGE", "ks091_awning_red", None),
    "way/341855331": ((0.39, 0.92), "CAFE SONNENBLICK", "ks091_awning_ochre", None),
    "way/301833220": ((-0.23, -0.97), "APOTHEKE SONNENHANG", "ks091_awning_green", None),
    "way/341855333": ((0.40, 0.92), "FRISEUR HARLESHAUSEN", "ks091_awning_blue", None),
    "way/341855330": ((0.38, 0.92), "KIOSK UND LOTTO", "ks091_awning_blue", None),
    "way/342581163": ((0.20, 0.98), "PHYSIOTHERAPIE", "ks091_awning_blue", None),
    # Zone 4 — Daspel south shops
    "Building_DEHE06180000yEhM": ((-0.95, -0.31), "ARZTPRAXIS SONNENBLICK", "ks091_awning_blue", None),
    "Building_DEHE06180000yEmM": ((-0.99, -0.13), "BUCHHANDLUNG DASPEL", "ks091_awning_ochre", None),
}

# Exact LoD2 GT IDs replaced by bespoke hero geometries
HERO_IDS = {
    "Building_DEHE06180000z5p1",   # Habichtswald tower (278.5, -8357.1)
    "Building_DEHE06180000yDH7",   # Hillside school main (782.0, -8680.5)
    "Building_DEHE06180000yDHd",   # School annex (793.5, -8665.1)
    "Building_DEHE06180000yDJf",   # AWO west care tower (922.4, -8680.1)
    "way/167288677",               # AWO main campus (960.2, -8684.6)
    "Building_DEHE06180001uhYA",   # 15.5m mansard block A (821.7, -9071.6)
    "Building_DEHE06180001uhYB",   # 15.5m mansard block B (825.1, -9070.3)
    "Building_DEHE06180001uhYz",   # Mansard annex (814.6, -9074.5)
    "Building_DEHE06180000yEAF",   # 15.19m hillside apartment (945.2, -9289.4)
    "Building_DEHE061800013psw",   # 16.55m Daspel apartment (1090.4, -9334.2)
    "way/113490250",               # Harleshausen clinic main (1466.5, -8695.4)
    "way/1222811781",              # Harleshausen clinic annex (1430.8, -8669.6)
}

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


def ensure_mats(sc):
    """Register authentic regional Kessel/plaster/shutter/solar/roof/glass materials."""
    mb = sc.mat_bank
    specs = [
        ("ks091_plaster_cream", (0.84, 0.80, 0.71), 0.82, 0.0, 0.20),
        ("ks091_plaster_warm", (0.76, 0.67, 0.52), 0.84, 0.0, 0.18),
        ("ks091_plaster_grey", (0.60, 0.60, 0.58), 0.85, 0.0, 0.18),
        ("ks091_brick_red", (0.46, 0.21, 0.16), 0.86, 0.0, 0.16),
        ("ks091_roof_clay", (0.48, 0.22, 0.14), 0.78, 0.0, 0.22),
        ("ks091_roof_clay_light", (0.58, 0.31, 0.20), 0.80, 0.0, 0.20),
        ("ks091_roof_slate", (0.20, 0.22, 0.25), 0.72, 0.04, 0.28),
        ("ks091_roof_metal", (0.34, 0.38, 0.42), 0.54, 0.35, 0.40),
        ("ks091_stone", (0.64, 0.59, 0.50), 0.86, 0.0, 0.18),
        ("ks091_stone_dark", (0.38, 0.35, 0.31), 0.88, 0.0, 0.16),
        ("ks091_tower_brick", (0.52, 0.36, 0.28), 0.85, 0.0, 0.16),
        ("ks091_tower_roof", (0.22, 0.24, 0.27), 0.70, 0.08, 0.30),
        ("ks091_awo_stucco", (0.82, 0.79, 0.72), 0.80, 0.0, 0.22),
        ("ks091_awo_trim", (0.68, 0.65, 0.58), 0.82, 0.0, 0.20),
        ("ks091_clinic_cladding", (0.78, 0.80, 0.78), 0.55, 0.15, 0.38),
        ("ks091_clinic_accent", (0.36, 0.50, 0.52), 0.50, 0.20, 0.42),
        ("ks091_glass_dark", (0.14, 0.22, 0.28), 0.14, 0.30, 0.82),
        ("ks091_canopy_metal", (0.26, 0.29, 0.32), 0.48, 0.50, 0.45),
        ("ks091_wood_deck", (0.38, 0.26, 0.15), 0.86, 0.0, 0.14),
        ("ks091_paving_grey", (0.58, 0.58, 0.56), 0.86, 0.0, 0.18),
        # Cycle 2 additions (textureless solids: negligible GLB cost)
        ("ks091_shutter_burgundy", (0.38, 0.10, 0.11), 0.78, 0.02, 0.22),
        ("ks091_shutter_green", (0.12, 0.25, 0.16), 0.78, 0.02, 0.20),
        ("ks091_shutter_grey", (0.32, 0.35, 0.38), 0.76, 0.04, 0.24),
        ("ks091_solar_panel", (0.05, 0.09, 0.18), 0.26, 0.38, 0.48),
        ("ks091_fence_timber", (0.24, 0.16, 0.10), 0.86, 0.0, 0.14),
        ("ks091_chimney_cap", (0.28, 0.26, 0.24), 0.86, 0.02, 0.18),
        ("ks091_arch_door", (0.20, 0.13, 0.08), 0.78, 0.04, 0.20),
        ("ks091_clinic_red", (0.72, 0.11, 0.11), 0.52, 0.05, 0.30),
        # Cycle 3 additions (textureless solids: negligible GLB cost)
        ("ks091_curb_concrete", (0.70, 0.69, 0.66), 0.82, 0.0, 0.20),
        ("ks091_awning_red", (0.55, 0.10, 0.10), 0.88, 0.0, 0.14),
        ("ks091_awning_green", (0.12, 0.32, 0.18), 0.88, 0.0, 0.14),
        ("ks091_awning_blue", (0.12, 0.24, 0.44), 0.88, 0.0, 0.14),
        ("ks091_awning_ochre", (0.66, 0.44, 0.12), 0.88, 0.0, 0.14),
        ("ks091_glassbin_white", (0.80, 0.82, 0.78), 0.46, 0.10, 0.40),
        ("ks091_glassbin_brown", (0.28, 0.12, 0.04), 0.46, 0.10, 0.40),
        ("ks091_glassbin_green", (0.03, 0.20, 0.08), 0.46, 0.10, 0.40),
        ("ks091_recycle_steel", (0.12, 0.13, 0.15), 0.50, 0.40, 0.40),
        ("ks091_bollard_white", (0.86, 0.86, 0.84), 0.60, 0.05, 0.30),
        ("ks091_bollard_red", (0.62, 0.10, 0.10), 0.60, 0.05, 0.30),
        # Cycle 4 additions (textureless solids: negligible GLB cost)
        ("ks091_gutter_zinc", (0.60, 0.64, 0.68), 0.42, 0.68, 0.45),
        ("ks091_plaque_bronze", (0.20, 0.15, 0.08), 0.44, 0.72, 0.50),
        ("ks091_plaque_panel", (0.66, 0.52, 0.26), 0.38, 0.80, 0.55),
        ("ks091_flowers_red", (0.74, 0.09, 0.10), 0.86, 0.0, 0.16),
        ("ks091_flowers_pink", (0.84, 0.34, 0.46), 0.86, 0.0, 0.16),
        ("ks091_flowers_ivory", (0.86, 0.82, 0.68), 0.86, 0.0, 0.16),
        ("ks091_planter_box", (0.22, 0.14, 0.09), 0.84, 0.0, 0.16),
        ("ks091_lobby_glazing", (0.44, 0.58, 0.62), 0.12, 0.22, 0.62),
    ]
    for name, rgb, rough, metal, spec in specs:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.88, 0.88, 0.86), roughness=0.72, metallic=0.0, spec=0.18)
    _ensure_panel_textures(sc)


AWNING_STRIPE_KEYS = {
    "ks091_awning_red": "ShopSign_ks091_awn_red",
    "ks091_awning_green": "ShopSign_ks091_awn_green",
    "ks091_awning_blue": "ShopSign_ks091_awn_blue",
    "ks091_awning_ochre": "ShopSign_ks091_awn_ochre",
}
_AWNING_RGB = {
    "ShopSign_ks091_awn_red": ((154, 26, 26), (240, 232, 214)),
    "ShopSign_ks091_awn_green": ((26, 88, 48), (238, 236, 220)),
    "ShopSign_ks091_awn_blue": ((30, 60, 116), (238, 240, 244)),
    "ShopSign_ks091_awn_ochre": ((176, 118, 28), (246, 238, 214)),
}
_BLADE_RGB = {
    "ks091_awning_red": (146, 26, 26),
    "ks091_awning_green": (26, 84, 46),
    "ks091_awning_blue": (30, 60, 112),
    "ks091_awning_ochre": (170, 114, 28),
}


def _save_panel_jpeg(im, path, quality=84):
    """Save a baseline SOF0 JPEG (never progressive)."""
    im.save(path, "JPEG", quality=quality, progressive=False, optimize=False)
    return path


def _ensure_panel_textures(sc):
    """Create tiny baseline SOF0 panel textures (striped awnings, blade signs, bronze plaque)."""
    from PIL import Image, ImageDraw, ImageFont
    mb = sc.mat_bank
    # Striped fabric awning textures (256x64, vertical stripes with front valance stripe)
    for key, (c1, c2) in _AWNING_RGB.items():
        if key in mb._proc_files:
            continue
        path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
        if not os.path.exists(path):
            im = Image.new("RGB", (256, 64), c1)
            dr = ImageDraw.Draw(im)
            for k in range(0, 256, 32):
                dr.rectangle([k, 0, k + 15, 63], fill=c2)
            dr.rectangle([0, 54, 255, 63], fill=c2)
            _save_panel_jpeg(im, path, 80)
        mb._proc_files[key] = path
    # Bronze dedication plaque texture (256x176) with crisp serif/sans inscription
    key_p = "ShopSign_ks091_plaque"
    if key_p not in mb._proc_files:
        path = os.path.join(mb.cache_dir, f"mk_{key_p}.jpg")
        if not os.path.exists(path):
            W, H = 320, 220
            im = Image.new("RGB", (W, H), (46, 36, 20))
            dr = ImageDraw.Draw(im)
            dr.rectangle([6, 6, W - 7, H - 7], outline=(190, 158, 88), width=5)
            dr.rectangle([16, 16, W - 17, H - 17], outline=(132, 106, 54), width=2)
            lines = [
                (32, "HABICHTSWALD", (222, 192, 118)),
                (82, "AUSSICHTSTURM", (222, 192, 118)),
                (136, "ERBAUT 1902", (196, 168, 100)),
                (176, "SANIERUNG 1987", (166, 142, 88)),
            ]
            for fi, (ys, txt, col) in enumerate(lines):
                fs = 34 if fi < 2 else 24
                try:
                    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", fs)
                except Exception:
                    font = ImageFont.load_default()
                bb = dr.textbbox((0, 0), txt, font=font)
                tw = bb[2] - bb[0]
                dr.text(((W - tw) * 0.5, ys), txt, fill=col, font=font)
            _save_panel_jpeg(im, path, 86)
        mb._proc_files[key_p] = path


def _ensure_blade_tex(sc, sign_text, awning_mat):
    """Tiny horizontal blade-sign texture (two short lines of the shop name)."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    words = [w for w in str(sign_text).replace("-", " ").split() if w]
    top = words[0][:10] if words else "SHOP"
    sub = words[1][:10] if len(words) > 1 else "HARLESHAUSEN"
    key = "ShopSign_blade_" + hashlib.md5(f"{top}|{sub}|{awning_mat}".encode()).hexdigest()[:8]
    mb = sc.mat_bank
    if key in mb._proc_files:
        return key
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    if not os.path.exists(path):
        bg = _BLADE_RGB.get(awning_mat, (30, 60, 112))
        W, H = 256, 128
        im = Image.new("RGB", (W, H), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, W - 5, H - 5], outline=(244, 240, 228), width=4)
        try:
            f1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 36)
            f2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        except Exception:
            f1 = f2 = ImageFont.load_default()
        for yy, txt, font, col in ((24, top, f1, (250, 246, 232)), (76, sub, f2, (232, 220, 176))):
            bb = dr.textbbox((0, 0), txt, font=font)
            dr.text(((W - (bb[2] - bb[0])) * 0.5, yy), txt, fill=col, font=font)
        _save_panel_jpeg(im, path, 84)
    mb._proc_files[key] = path
    return key


# ---------------------------------------------------------------------------
# Basic geometry helpers
# ---------------------------------------------------------------------------
def ground_bounds(sc, x0, x1, z0, z1):
    ys = []
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        for u in (0.0, 0.25, 0.5, 0.75, 1.0):
            ys.append(float(sc.ground_y(x0 + (x1 - x0) * t, z0 + (z1 - z0) * u)))
    ys.sort()
    return ys[0], sum(ys) / len(ys), ys[-1]


def add_wcyl_direct(sc, wx, wz, y_bot, y_top, r_bot, r_top, mat_name, segs=8, cap_top=True, cap_bottom=False):
    """Welded low-vertex cylinder (2*segs verts + shared ring, smooth side quads)."""
    bot, top = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        lb = sc.to_local(wx + ca * r_bot, y_bot, wz + sa * r_bot)
        lt = sc.to_local(wx + ca * r_top, y_top, wz + sa * r_top)
        bot.append(sc.mesh.add_vert(*lb))
        top.append(sc.mesh.add_vert(*lt))
    h = max(0.05, abs(y_top - y_bot))
    for i in range(segs):
        j = (i + 1) % segs
        ua, ub = 2.0 * i / segs, 2.0 * (i + 1) / segs
        sc.mesh.add_face((bot[i], bot[j], top[j], top[i]), mat_name,
                         uvs=[(ua, 0.0), (ub, 0.0), (ub, h), (ua, h)], smooth=True)
    if cap_top:
        idxs = list(top)
        sc.mesh.add_face(idxs, mat_name, uvs=[(0.5 + 0.45 * math.cos(2 * math.pi * i / segs),
                                               0.5 + 0.45 * math.sin(2 * math.pi * i / segs)) for i in range(segs)], smooth=False)
    if cap_bottom:
        idxs = list(reversed(bot))
        sc.mesh.add_face(idxs, mat_name, uvs=[(0.5, 0.5)] * segs, smooth=False)


def add_wbox(sc, x0, x1, z0, z1, y_bot, y_top, mat_name, uv_scale=4.0, skip_bottom=False):
    lx0, ly0, lz0 = sc.to_local(min(x0, x1), min(y_bot, y_top), max(z0, z1))
    lx1, ly1, lz1 = sc.to_local(max(x0, x1), max(y_bot, y_top), min(z0, z1))
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat_name, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_wcyl(sc, wx, wz, y_bot, y_top, radius, mat_name, segs=12, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = sc.to_local(wx, y_bot, wz)
    _, _, lz1 = sc.to_local(wx, y_top, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat_name, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom)


def add_oriented_box_world(sc, cx, cz, y0, y1, yaw_rad, sx, sz, mat_name, uv_scale=3.0, skip_bottom=True):
    """Add a horizontal-box aligned to yaw_rad at world (cx, cz) spanning y0..y1.

    Vertices are transformed EXACTLY once via sc.to_local(wx, wy, wz) (local x East,
    y North, z Up) so the box lands at the requested world elevation (never y=0).
    """
    hx, hz = 0.5 * sx, 0.5 * sz
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def pt(lx, y, lz):
        return (cx + lx * c - lz * s, y, cz + lx * s + lz * c)

    corners = [pt(-hx, 0.0, -hz), pt(hx, 0.0, -hz), pt(hx, 0.0, hz), pt(-hx, 0.0, hz)]
    v000 = [sc.to_local(p[0], y0, p[2]) for p in corners]
    v111 = [sc.to_local(p[0], y1, p[2]) for p in corners]
    u0 = 1.0 / max(0.2, float(uv_scale))
    PX, PY = sx * u0, sz * u0
    PH = abs(y1 - y0) * u0

    def emit_q(a, b, c_, d, uw, vh, up=False):
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        flip = (ny < 0.0) if up else False
        if not up:
            # compute expected outward normal for smooth=False safety: ignore, we check face centroid
            pass
        pts = (a, d, c_, b) if flip else (a, b, c_, d)
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        uvs = [(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)]
        if flip:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        sc.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)

    # top
    emit_q(v111[3], v111[2], v111[1], v111[0], PX, PY, up=True)
    if not skip_bottom:
        emit_q(v000[0], v000[1], v000[2], v000[3], PX, PY, up=False)
    # 4 side walls using known outward directions
    # side edge i: corners[i] -> corners[(i+1)%4], outward normal in world XZ
    for i in range(4):
        jn = (i + 1) % 4
        ux_w = corners[jn][0] - corners[i][0]
        uz_w = corners[jn][2] - corners[i][2]
        nx_w, nz_w = uz_w, -ux_w  # right-hand normal in XZ (x East, z South)
        # local x East, local y North (-z South), local z Up
        mid_w = (0.5 * (corners[i][0] + corners[jn][0]) - cx,
                 0.0,
                 0.5 * (corners[i][2] + corners[jn][2]) - cz)
        if nx_w * mid_w[0] + nz_w * mid_w[2] < 0.0:
            nx_w, nz_w = -nx_w, -nz_w
        a = v000[i]
        b = v000[jn]
        c_ = v111[jn]
        d = v111[i]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
        # local normal
        lnx = e1[1] * e2[2] - e1[2] * e2[1]
        lny = e1[2] * e2[0] - e1[0] * e2[2]
        lnz = e1[0] * e2[1] - e1[1] * e2[0]
        # world normal of local (nx, ny, nz) = (lx East, ly North, lz Up) -> world (lx, wy=lz, wz=-ly)
        wnx, wnz = lnx, -lny
        if wnx * nx_w + wnz * nz_w < 0.0:
            pts = (a, d, c_, b)
        else:
            pts = (a, b, c_, d)
        side_w = math.hypot(ux_w, uz_w) * u0
        idxs = [sc.mesh.add_vert(*p) for p in pts]
        sc.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (side_w, 0.0), (side_w, PH), (0.0, PH)], smooth=False)


def add_quad_world(sc, p0, p1, p2, p3, mat_name, uv_scale=2.0, expected_n=None):
    locs = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    a, b, c = locs[0], locs[1], locs[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if expected_n is not None:
        en_l = (expected_n[0], -expected_n[2], expected_n[1])
        if nx * en_l[0] + ny * en_l[1] + nz * en_l[2] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
    inv = 1.0 / max(0.2, float(uv_scale))
    w = math.sqrt(sum((locs[1][k] - locs[0][k]) ** 2 for k in range(3))) * inv
    h = math.sqrt(sum((locs[3][k] - locs[0][k]) ** 2 for k in range(3))) * inv
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)], smooth=False)


def add_cbox(sc, cid, cx, cz, length, width, base_y, height, fp):
    sc.register_collision_box(cid, "building", cx, cz, length, width, 0.0, base_y, height, footprint_xz=fp)


def add_sign_panel(sc, x0, x1, z0, z1, y0, y1, mat_key):
    """Crisp single-quad facade sign with exact 0..1 UV mapping (front facing -Z/south or +Z/north)."""
    # z0 < z1: place slightly outside south face (max z) or north face (min z) depending on thin depth
    zc = 0.5 * (z0 + z1)
    p0 = sc.to_local(x0, y0, zc)
    p1 = sc.to_local(x1, y0, zc)
    p2 = sc.to_local(x1, y1, zc)
    p3 = sc.to_local(x0, y1, zc)
    idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
    sc.mesh.add_face(idxs, mat_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_sign_panel_x(sc, xc, z0, z1, y0, y1, mat_key):
    """Crisp single-quad sign in YZ plane (facing +X or -X)."""
    p0 = sc.to_local(xc, y0, z0)
    p1 = sc.to_local(xc, y0, z1)
    p2 = sc.to_local(xc, y1, z1)
    p3 = sc.to_local(xc, y1, z0)
    idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
    sc.mesh.add_face(idxs, mat_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_text_panel(sc, cx, cz, y0, y1, nx, nz, w, mat_key, lift=0.014):
    """Vertical text panel with exact 0..1 UVs, facing world XZ normal (nx,nz).
    Winding is chosen so text reads left-to-right from the front and the normal is exact."""
    tl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / tl, nz / tl
    tx, tz = nz, -nx           # reading direction (left -> right seen from the front)
    hw = w * 0.5
    px, pz = cx + nx * lift, cz + nz * lift
    p0 = sc.to_local(px - tx * hw, y0, pz - tz * hw)
    p1 = sc.to_local(px + tx * hw, y0, pz + tz * hw)
    p2 = sc.to_local(px + tx * hw, y1, pz + tz * hw)
    p3 = sc.to_local(px - tx * hw, y1, pz - tz * hw)
    idxs = [sc.mesh.add_vert(*p) for p in (p0, p1, p2, p3)]
    sc.mesh.add_face(idxs, mat_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def add_panel_xz(sc, cx, cz, y0, y1, yaw_rad, w, mat_key, double=True):
    """Vertical double-sided sign/plaque panel with exact 0..1 UVs, centred at (cx,cz),
    facing world direction (sin(yaw), -cos(yaw))."""
    nx, nz = math.sin(yaw_rad), -math.cos(yaw_rad)
    add_text_panel(sc, cx, cz, y0, y1, nx, nz, w, mat_key)
    if double:
        add_text_panel(sc, cx, cz, y0, y1, -nx, -nz, w, mat_key)


def add_blade_sign(sc, bh, fk, u_pos, y_bottom, sign_text, awning_mat, width=1.05, height=0.56):
    """Projecting 3D double-sided retail blade sign perpendicular to a shopfront face (~50 verts)."""
    fr = bh.faces[fk]
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    key = _ensure_blade_tex(sc, sign_text, awning_mat)
    frame_mat = "DarkMetalFrameDE"
    off_out = 0.30
    cx = p0x + ux * u_pos + nx * off_out
    cz = p0z + uz * u_pos + nz * off_out
    # Blade plane spans along facade outward normal (nx,nz); its faces point along +-facade tangent
    yaw = math.atan2(nz, nx)   # local x axis = outward normal direction
    Y0, Y1 = y_bottom, y_bottom + height
    add_oriented_box_world(sc, cx, cz, Y0, Y1, yaw, width, 0.06, frame_mat, uv_scale=2.0, skip_bottom=False)
    hw = width * 0.5 - 0.05
    hh = height * 0.5 - 0.05
    yc = 0.5 * (Y0 + Y1)
    # blade board sides face +-facade tangent: normals (+ux,+uz) and (-ux,-uz)
    for sgn in (1.0, -1.0):
        fx_n, fz_n = ux * sgn, uz * sgn
        add_text_panel(sc, cx, cz, yc - hh, yc + hh, fx_n, fz_n, hw * 2.0, key, lift=0.036)
    # mounting arms + bracket to facade
    ax = p0x + ux * u_pos + nx * 0.05
    az = p0z + uz * u_pos + nz * 0.05
    bx, bz = ax + nx * 0.26, az + nz * 0.26
    add_oriented_box_world(sc, 0.5 * (ax + bx), 0.5 * (az + bz), Y1 - 0.07, Y1 + 0.01,
                           yaw, 0.50, 0.055, frame_mat, uv_scale=2.0, skip_bottom=False)
    add_oriented_box_world(sc, 0.5 * (ax + bx), 0.5 * (az + bz), Y0 - 0.02, Y0 + 0.06,
                           yaw, 0.50, 0.055, frame_mat, uv_scale=2.0, skip_bottom=False)


def add_eave_gutters(sc, bh, mat_name="ks091_gutter_zinc"):
    """Lightweight zinc eaves gutter along both long pitched-roof eaves + 2 corner downspouts.
    ~60 verts per house; only for gable/hip roofs (never flat)."""
    if bh.roof not in ("gable", "hip"):
        return
    eave_y = float(bh.eave_y) - 0.10
    L0 = float(bh.faces["0"]["L"])
    L1 = float(bh.faces["1"]["L"])
    eave_keys = ("0", "2") if L0 >= L1 else ("1", "3")
    for fk in eave_keys:
        fr = bh.faces[fk]
        L = float(fr["L"])
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]
        d = 0.36
        cx = p0x + ux * (0.5 * L) + nx * d
        cz = p0z + uz * (0.5 * L) + nz * d
        yaw = math.atan2(uz, ux)
        add_oriented_box_world(sc, cx, cz, eave_y - 0.09, eave_y + 0.05, yaw, L + 0.66, 0.15,
                               mat_name, uv_scale=2.0, skip_bottom=True)
    # 2 slim zinc downspouts on opposite gable corners
    for fk in ("1", "3") if L0 >= L1 else ("0", "2"):
        fr = bh.faces[fk]
        p0x, p0z = fr["p0"]
        nx, nz = fr["nx"], fr["nz"]
        dx = p0x + nx * 0.20
        dz = p0z + nz * 0.20
        add_wcyl(sc, dx, dz, float(bh.plinth_top_y) - 0.12, eave_y + 0.02, 0.045, mat_name, segs=5, cap_top=False)


def add_floral_balcony_box(sc, bh, fk, u_center, floor_y, width=1.62, depth=0.98, seed=0):
    """Projected balcony + flower planter box along its outer railing with 3 colored bloom clumps."""
    add_projected_balcony(sc, bh, fk, u_center, floor_y, width=width, depth=depth)
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    u0 = max(0.3, u_center - width * 0.5)
    u1 = min(L - 0.3, u_center + width * 0.5)
    if u1 - u0 < 1.0:
        return
    yb = floor_y + 0.13 + 0.80   # hung on outer railing face
    d = depth - 0.05
    cxm = p0x + ux * (0.5 * (u0 + u1)) + nx * d
    czm = p0z + uz * (0.5 * (u0 + u1)) + nz * d
    yaw = math.atan2(uz, ux)
    add_oriented_box_world(sc, cxm, czm, yb, yb + 0.19, yaw, (u1 - u0) - 0.10, 0.20,
                           "ks091_planter_box", uv_scale=2.0, skip_bottom=False)
    cols = ("ks091_flowers_red", "ks091_flowers_pink", "ks091_flowers_ivory")
    n = 4
    for k in range(n):
        uf = u0 + 0.16 + (u1 - u0 - 0.32) * k / (n - 1)
        fx = p0x + ux * uf + nx * d
        fz = p0z + uz * uf + nz * d
        cmat = cols[(seed + k) % 3]
        # compact 2x1 crossed bloom clump (4 tris)
        for ang in (0.6, 2.2):
            ca, sa = math.cos(ang), math.sin(ang)
            hw, hh = 0.17, 0.15
            yc = yb + 0.29
            pa = sc.to_local(fx - ca * hw, yc - hh, fz - sa * hw)
            pb = sc.to_local(fx + ca * hw, yc - hh, fz + sa * hw)
            pc = sc.to_local(fx + ca * hw, yc + hh, fz + sa * hw)
            pd = sc.to_local(fx - ca * hw, yc + hh, fz - sa * hw)
            idxs = [sc.mesh.add_vert(*p) for p in (pa, pb, pc, pd)]
            sc.mesh.add_face(idxs, cmat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_safe_stvo_sign(sc, wx, wz, yaw_deg=0.0, code="Z205", height=2.2):
    """Grounded StVO sign built in local coordinates (no double-anchor clamp offset)."""
    from mapkit.terrain_math import footprint_min_ground_y, ground_prop_safely
    gmin = footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(sc.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    height = float(height)
    add_wcyl(sc, wx, wz, anchor_y, gmin + height + 0.08, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    c_loc = sc.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    z_g = gmin - sc.anchor_y
    plate_cz = z_g + height - 0.40
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = STVO_UV.get(code) or STVO_UV["Z205"]
    rad = math.radians(float(yaw_deg))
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
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in p_b], "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    for dz in (-0.16, 0.16):
        zc = plate_cz + dz
        sc.mesh.add_box_world(
            (lx - 0.05, ly - 0.05, zc - 0.025),
            (lx + 0.05, ly + 0.05, zc + 0.025),
            "GalvSteelDE", uv_scale=2.0, skip_bottom=True,
        )


def add_zebra_crossing(sc, p0, p1, width=3.2, skip_center=0.0):
    """Flush authentic DE zebra bars (0.50m bars / 0.50m gaps PERPENDICULAR to walking direction)
    at +0.018m above live GM_ASPHALT, detected from the real contiguous asphalt span."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.8:
        return
    ux, uz = dx / L, dz / L          # walk axis
    vx, vz = -uz, ux                 # traffic / stripe-long axis
    # Sample along the walk line to find the contiguous asphalt span
    n_s = max(4, int(math.ceil(L / 0.10)) + 1)
    flags = [bool(sc.is_asphalt(x0 + dx * i / (n_s - 1), z0 + dz * i / (n_s - 1))) for i in range(n_s)]
    best_s0, best_s1 = 0.0, 0.0
    i = 0
    while i < n_s:
        if not flags[i]:
            i += 1
            continue
        j = i
        while j + 1 < n_s and flags[j + 1]:
            j += 1
        sA = i / float(n_s - 1) * L
        sB = j / float(n_s - 1) * L
        if (sB - sA) > (best_s1 - best_s0):
            best_s0, best_s1 = sA, sB
        i = j + 1
    if best_s1 - best_s0 < 2.0:
        return
    s0 = best_s0 + 0.08
    s1 = best_s1 - 0.08
    usable = s1 - s0
    if usable < 0.9:
        return
    stripe_w, gap = 0.50, 0.50
    n = max(1, int(usable / (stripe_w + gap)))
    total = n * stripe_w + (n - 1) * gap
    start = s0 + (usable - total) * 0.5
    s_mid = 0.5 * (s0 + s1)
    w_half = float(width) * 0.5
    for k in range(n):
        a0 = start + k * (stripe_w + gap)
        a1 = a0 + stripe_w
        uc = 0.5 * (a0 + a1)
        if skip_center > 0.0 and abs(uc - s_mid) < skip_center * 0.5 + 0.28:
            continue  # gap left for granite pedestrian refuge island
        # Shrink stripe width until all 4 corners are strictly on asphalt
        wh = w_half
        corners_ok = False
        while wh >= 0.65:
            cs = []
            ok = True
            for s in (a0, a1):
                for d in (-wh, wh):
                    px = x0 + ux * s + vx * d
                    pz = z0 + uz * s + vz * d
                    if not sc.is_asphalt(px, pz):
                        ok = False
                    cs.append((px, pz))
            if ok:
                corners_ok = True
                break
            wh -= 0.15
        if not corners_ok:
            continue
        # Two sub-quads along traffic axis so the paint follows the road crown
        rows = []
        for s in (a0, a1):
            row = []
            for d in (-wh, 0.0, wh):
                px = x0 + ux * s + vx * d
                pz = z0 + uz * s + vz * d
                row.append((px, float(sc.road_y(px, pz)) + 0.018, pz))
            rows.append(row)
        for side in (0, 1):
            pA, pB = rows[0][side], rows[0][side + 1]
            pC, pD = rows[1][side + 1], rows[1][side]
            add_quad_world(sc, pA, pB, pC, pD, "RM_ZebraWhiteDE", uv_scale=2.0, expected_n=(0.0, 1.0, 0.0))


def add_quad_uv01(sc, pts_world, mat_key, expected_n=None):
    """Single quad with exact 0..1 UV mapping oriented to expected outward normal."""
    locs = [sc.to_local(*p) for p in pts_world]
    a, b, c = locs[0], locs[1], locs[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if expected_n is not None:
        # local (x,y,z) = (world x, -world z, world y)
        en_l = (expected_n[0], -expected_n[2], expected_n[1])
        if nx * en_l[0] + ny * en_l[1] + nz * en_l[2] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
    idxs = [sc.mesh.add_vert(*p) for p in locs]
    sc.mesh.add_face(idxs, mat_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


def _local_pt(cx, cz, yaw_rad, lx, lz):
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    return (cx + lx * c - lz * s, cz + lx * s + lz * c)


def add_granite_refuge_island(sc, cx, cz, yaw_rad, length=3.2, width=1.15):
    """Granite pedestrian refuge island at a zebra crossing: curb-exempt ks091_curb_concrete,
    vertices strictly >= +0.006m above live GM_ASPHALT and top <= +0.26m (0 road hits, 0 wheel sink)."""
    mat = "ks091_curb_concrete"
    ry_c = float(sc.road_y(cx, cz))
    n_st = 4
    hw_max = width * 0.5
    hw_profile = [0.34, 0.55, 0.575, 0.55, 0.34]
    rings = []
    for i in range(n_st + 1):
        s = -length * 0.5 + length * i / n_st
        hw = hw_max * (hw_profile[i] / 0.575)
        ring_t, ring_b = [], []
        for lz in (-hw, hw):
            wx, wz = _local_pt(cx, cz, yaw_rad, s, lz)
            r_here = float(sc.road_y(wx, wz))
            base = max(ry_c, r_here) + 0.006
            ring_b.append((wx, base, wz))
            ring_t.append((wx, base + 0.155, wz))
        rings.append((ring_t, ring_b))
    for i in range(n_st):
        t0, b0 = rings[i]
        t1, b1 = rings[i + 1]
        # top quad (t0[0]=right? choose winding with expected up)
        add_quad_world(sc, t0[0], t1[0], t1[1], t0[1], mat, uv_scale=1.5, expected_n=(0, 1, 0))
        # two longitudinal sides
        add_quad_world(sc, b0[0], b1[0], t1[0], t0[0], mat, uv_scale=1.5)
        add_quad_world(sc, b0[1], b1[1], t1[1], t0[1], mat, uv_scale=1.5)
    # end caps
    t_first, b_first = rings[0]
    t_last, b_last = rings[-1]
    add_quad_world(sc, b_first[0], b_first[1], t_first[1], t_first[0], mat, uv_scale=1.5)
    add_quad_world(sc, b_last[0], b_last[1], t_last[1], t_last[0], mat, uv_scale=1.5)


def add_light_recycling_bay(sc, wx, wz, yaw_deg=0.0, seed=0):
    """Lightweight (~170 tris) concrete pad + 3 colour-coded glass dome containers + steel hoods + GLAS sign."""
    yaw_rad = math.radians(float(yaw_deg))
    # clearance guard around 3.8 x 1.15 footprint
    for lx in (-1.95, -1.0, 0.0, 1.0, 1.95):
        for lz in (-0.62, 0.0, 0.62):
            px, pz = _local_pt(wx, wz, yaw_rad, lx, lz)
            if sc.is_asphalt(px, pz):
                return False
    # pad ground bounds (axis-aligned sample box enclosing footprint)
    gmin, gmean, gmax = ground_bounds(sc, wx - 2.0, wx + 2.0, wz - 1.0, wz + 1.0)
    add_oriented_box_world(sc, wx, wz, gmin - 0.55, gmax + 0.07, yaw_rad, 3.8, 1.15,
                           "ks091_paving_grey", uv_scale=3.0, skip_bottom=False)
    pad_top = gmax + 0.07
    cols = ["ks091_glassbin_white", "ks091_glassbin_brown", "ks091_glassbin_green"]
    pads_top = pad_top
    for k, lx in enumerate((-1.05, 0.0, 1.05)):
        px, pz = _local_pt(wx, wz, yaw_rad, lx, 0.03)
        y0 = pads_top - 0.02
        # steel base collar, coloured dome body, dark steel hood (welded low-vert cylinders)
        add_wcyl_direct(sc, px, pz, y0, y0 + 0.16, 0.43, 0.41, "ks091_recycle_steel", segs=8, cap_top=True)
        add_wcyl_direct(sc, px, pz, y0 + 0.16, y0 + 0.98, 0.40, 0.40, cols[k], segs=8, cap_top=False)
        add_wcyl_direct(sc, px, pz, y0 + 0.98, y0 + 1.12, 0.40, 0.28, "ks091_recycle_steel", segs=8, cap_top=True)
    # GLAS sign board on the front edge of the pad facing -local-z
    glas_key = sc.mat_bank.make_shop_sign_tex("GLAS", bg_rgb=(22, 78, 48), fg_rgb=(246, 246, 240))
    scx, scz = _local_pt(wx, wz, yaw_rad, 0.0, -0.42)
    add_oriented_box_world(sc, scx, scz, pad_top - 0.02, pad_top + 0.62, yaw_rad, 1.25, 0.06,
                           "ks091_recycle_steel", uv_scale=2.0, skip_bottom=True)
    # front face quad slightly proud of board
    fx, fz = _local_pt(wx, wz, yaw_rad, 0.0, -0.46)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    nx_f, nz_f = s, -c  # outward toward -local z
    tx, tz = c, s
    hw_s = 0.56
    pts = [
        (fx - tx * hw_s, pad_top + 0.04, fz - tz * hw_s),
        (fx + tx * hw_s, pad_top + 0.04, fz + tz * hw_s),
        (fx + tx * hw_s, pad_top + 0.56, fz + tz * hw_s),
        (fx - tx * hw_s, pad_top + 0.56, fz - tz * hw_s),
    ]
    add_quad_uv01(sc, pts, glas_key, expected_n=(nx_f, 0.0, nz_f))
    return True


def add_bike_rack(sc, wx, wz, yaw_deg=0.0, n_hoops=3):
    """Low-poly galvanized steel bike stand: 3 inverted-U hoops (~200 verts, ~140 tris)."""
    yaw_rad = math.radians(float(yaw_deg))
    for lx in (-1.15, 0.0, 1.15):
        for lz in (-0.32, 0.32):
            px, pz = _local_pt(wx, wz, yaw_rad, lx, lz)
            if sc.is_asphalt(px, pz):
                return False
    gmin, gmean, gmax = ground_bounds(sc, wx - 1.3, wx + 1.3, wz - 0.6, wz + 0.6)
    y_bot = gmin - 0.35
    y_top = gmax + 0.86
    offs = [-0.72, 0.0, 0.72] if n_hoops == 3 else [(-0.78, 0.0, 0.78)[i] for i in range(n_hoops)]
    for lx in offs[:n_hoops]:
        for lz in (-0.27, 0.27):
            px, pz = _local_pt(wx, wz, yaw_rad, lx, lz)
            add_oriented_box_world(sc, px, pz, y_bot, y_top, yaw_rad, 0.055, 0.055,
                                   "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
        tx, tz = _local_pt(wx, wz, yaw_rad, lx, 0.0)
        add_oriented_box_world(sc, tx, tz, y_top - 0.07, y_top + 0.02, yaw_rad, 0.065, 0.64,
                               "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
        # mid rail for visual readability
        add_oriented_box_world(sc, tx, tz, gmax + 0.40, gmax + 0.45, yaw_rad, 0.045, 0.60,
                               "GalvSteelDE", uv_scale=2.0, skip_bottom=True)
    return True


def add_hillside_stairs(sc, p_start, p_end, width=1.25):
    """Stepped hillside retaining-wall entry stairs grounded into live terrain along a line."""
    x0, z0 = float(p_start[0]), float(p_start[1])
    x1, z1 = float(p_end[0]), float(p_end[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.0:
        return False
    g0, g1 = float(sc.ground_y(x0, z0)), float(sc.ground_y(x1, z1))
    if g1 < g0:
        x0, z0, x1, z1, g0, g1 = x1, z1, x0, z0, g1, g0
        L = math.hypot(x1 - x0, z1 - z0)
    rise = g1 - g0
    if rise < 0.35:
        return False
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    vx, vz = -uz, ux
    yaw = math.atan2(uz, ux)
    n = max(4, min(15, int(round(L / 0.62))))
    step_d = L / n
    # clearance guard along centerline & sides
    for k in range(n + 1):
        for off in (-0.5 * width, 0.0, 0.5 * width):
            px = x0 + ux * (step_d * k) + vx * off
            pz = z0 + uz * (step_d * k) + vz * off
            if sc.is_asphalt(px, pz):
                return False
    mat = "ks091_stone"
    dark = "ks091_stone_dark"
    y_prev = g0 + 0.04
    for i in range(n):
        s0 = i * step_d - 0.03
        s1 = (i + 1) * step_d + 0.04
        sc_x = 0.5 * (s0 + s1)
        sc_z = 0.0
        wxm, wzm = x0 + ux * sc_x, z0 + uz * sc_x
        # local terrain max over step corners
        g_loc = max(float(sc.ground_y(x0 + ux * sc_x + vx * off, z0 + uz * sc_x + vz * off))
                    for off in (-0.45 * width, 0.45 * width))
        lin_y = g0 + (i + 1) * (rise / n) + 0.055
        y_top = max(lin_y, g_loc + 0.055, y_prev + 0.055)
        y_bot = min(g_loc, g0 + i * (rise / n)) - 0.65
        add_oriented_box_world(sc, wxm, wzm, y_bot, y_top, yaw, (s1 - s0), width,
                               mat if i % 2 == 0 else dark, uv_scale=1.6, skip_bottom=False)
        y_prev = y_top
    # 3 stepped cheek segments per side (low stone parapet cheeks)
    for side_sgn in (-1.0, 1.0):
        for ci in range(3):
            a = L * ci / 3.0
            b = L * (ci + 1) / 3.0
            sm = 0.5 * (a + b)
            off = side_sgn * (0.5 * width + 0.10)
            cxm = x0 + ux * sm + vx * off
            czm = z0 + uz * sm + vz * off
            g_hi = max(float(sc.ground_y(x0 + ux * t + vx * off, z0 + uz * t + vz * off))
                       for t in (a, sm, b))
            g_lo = min(float(sc.ground_y(x0 + ux * t + vx * off, z0 + uz * t + vz * off))
                       for t in (a, sm, b))
            y_top_c = g_hi + 0.22
            y_bot_c = g_lo - 0.55
            add_oriented_box_world(sc, cxm, czm, y_bot_c, y_top_c, yaw, (b - a) + 0.05, 0.22,
                                   dark, uv_scale=1.8, skip_bottom=False)
    return True


def add_slope_apron(sc, cx, cz, yaw_deg=0.0, L=4.2, W=3.2, mat="ks091_paving_grey"):
    """Terrain-conforming driveway apron grid (4x3 quads) + perimeter retaining skirt (0 levitation)."""
    yaw_rad = math.radians(float(yaw_deg))
    nx_n, nz_n = 4, 3
    grid = []
    ys = []
    for ix in range(nx_n + 1):
        lx = -0.5 * L + L * ix / nx_n
        row = []
        for iz in range(nz_n + 1):
            lz = -0.5 * W + W * iz / nz_n
            px, pz = _local_pt(cx, cz, yaw_rad, lx, lz)
            if sc.is_asphalt(px, pz):
                return False
            gy = float(sc.ground_y(px, pz))
            row.append((px, gy + 0.045, pz, gy))
            ys.append(gy)
        grid.append(row)
    y_bot = min(ys) - 0.55
    for ix in range(nx_n):
        for iz in range(nz_n):
            p00 = grid[ix][iz]
            p10 = grid[ix + 1][iz]
            p11 = grid[ix + 1][iz + 1]
            p01 = grid[ix][iz + 1]
            add_quad_world(sc, (p00[0], p00[1], p00[2]), (p01[0], p01[1], p01[2]),
                           (p11[0], p11[1], p11[2]), (p10[0], p10[1], p10[2]),
                           mat, uv_scale=2.2, expected_n=(0.0, 1.0, 0.0))
    # perimeter skirts (outward)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for ix in range(nx_n):
        for edge_iz, sgn in ((0, -1.0), (nz_n, 1.0)):
            a = grid[ix][edge_iz]
            b = grid[ix + 1][edge_iz]
            en = (-s * sgn, 0.0, c * sgn)  # outward perpendicular to local x
            add_quad_world(sc, (a[0], y_bot, a[2]), (b[0], y_bot, b[2]),
                           (b[0], b[1], b[2]), (a[0], a[1], a[2]), mat, uv_scale=2.0, expected_n=en)
    for iz in range(nz_n):
        for edge_ix, sgn in ((0, -1.0), (nx_n, 1.0)):
            a = grid[edge_ix][iz]
            b = grid[edge_ix][iz + 1]
            en = (c * sgn, 0.0, s * sgn)  # outward perpendicular to local z
            add_quad_world(sc, (a[0], y_bot, a[2]), (b[0], y_bot, b[2]),
                           (b[0], b[1], b[2]), (a[0], a[1], a[2]), mat, uv_scale=2.0, expected_n=en)
    return True


def add_retaining_wall(sc, pts, mat="ks091_stone", thick=0.55, extra_h=0.65):
    """Build a stepped, buried stone retaining wall along a clear polyline (list of (x,z))."""
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        yaw = math.atan2(z1 - z0, x1 - x0)
        nseg = max(1, int(round(L / 3.0)))
        for k in range(nseg):
            t0, t1 = k / nseg, (k + 1) / nseg
            xa, za = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            xb, zb = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb)
            ga = float(sc.ground_y(xa, za))
            gb = float(sc.ground_y(xb, zb))
            gmin_s, gmax_s = min(ga, gb), max(ga, gb)
            y_bot = gmin_s - 1.4
            y_top = gmax_s + extra_h
            seg_l = math.hypot(xb - xa, zb - za) + 0.12
            add_oriented_box_world(sc, mx, mz, y_bot, y_top, yaw, seg_l, thick, mat, uv_scale=2.5, skip_bottom=False)
            # Stone coping cap
            add_oriented_box_world(sc, mx, mz, y_top - 0.04, y_top + 0.10, yaw, seg_l + 0.08, thick + 0.12,
                                   "ks091_stone_dark", uv_scale=2.5, skip_bottom=True)


def add_fence(sc, pts, height=1.10, style="metal", post_spacing=2.4):
    """Low-cost grounded garden/boundary fence (posts + 2 rails + spaced pickets, ~70 verts / 2.5m)."""
    rail_mat = "ks091_fence_timber" if style == "timber" else "DarkMetalFrameDE"
    post_mat = "ks091_fence_timber" if style == "timber" else "GalvSteelDE"
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        yaw = math.atan2(z1 - z0, x1 - x0)
        # Long panels (~2.8m), grounded at both ends, with 2 rails + 4 vertical pickets per panel
        n_panels = max(1, int(round(L / 2.8)))
        for k in range(n_panels):
            t0, t1 = k / n_panels, (k + 1) / n_panels
            xa, za = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            xb, zb = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            ga = float(sc.ground_y(xa, za))
            gb = float(sc.ground_y(xb, zb))
            mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb)
            gm = min(ga, gb)
            seg_l = math.hypot(xb - xa, zb - za)
            # Start post (buried)
            add_wcyl(sc, xa, za, min(ga, gb) - 0.30, max(ga, gb) + height + 0.05, 0.040,
                     post_mat, segs=5, cap_top=True)
            # Two horizontal rails (single-quad thin strips -> 2 quads each)
            for ry in (0.24, height - 0.16):
                add_oriented_box_world(
                    sc, mx, mz, gm + ry - 0.025, gm + ry + 0.025, yaw, seg_l + 0.03, 0.032, rail_mat,
                    uv_scale=2.0, skip_bottom=True,
                )
            # 4 slim vertical pickets per panel
            for bi in range(1, 4):
                tb = bi / 4.0
                bx, bz = xa + (xb - xa) * tb, za + (zb - za) * tb
                gb_i = float(sc.ground_y(bx, bz))
                add_oriented_box_world(
                    sc, bx, bz, gb_i + 0.08, gm + height - 0.08, yaw, 0.055, 0.020, rail_mat,
                    uv_scale=2.0, skip_bottom=True,
                )


def add_clean_curb_strip(sc, pts, curb_h=0.12, width=0.18, mat="granite_de"):
    """Clean beveled granite curb strip along a gently graded clear polyline (buried skirt)."""
    left_bot, left_top, right_top, right_bot = [], [], [], []
    for i, (wx, wz) in enumerate(pts):
        if i == 0:
            dx, dz = pts[1][0] - wx, pts[1][1] - wz
        elif i == len(pts) - 1:
            dx, dz = wx - pts[i - 1][0], wz - pts[i - 1][1]
        else:
            dx, dz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        gy = float(sc.ground_y(wx, wz))
        yt = gy + curb_h
        yb = gy - 0.45
        hw = 0.5 * width
        left_bot.append((wx + nx * hw, yb, wz + nz * hw))
        left_top.append((wx + nx * hw, yt, wz + nz * hw))
        right_top.append((wx - nx * hw, yt, wz - nz * hw))
        right_bot.append((wx - nx * hw, yb, wz - nz * hw))
    for i in range(len(pts) - 1):
        # top face
        add_quad_world(sc, left_top[i], right_top[i], right_top[i + 1], left_top[i + 1], mat, uv_scale=1.0, expected_n=(0, 1, 0))
        # outer side + inner side
        add_quad_world(sc, left_bot[i], left_bot[i + 1], left_top[i + 1], left_top[i], mat, uv_scale=1.0)
        add_quad_world(sc, right_bot[i + 1], right_bot[i], right_top[i], right_top[i + 1], mat, uv_scale=1.0)


def _point_clear(sc, x, z, r=1.15):
    for k in range(8):
        ang = k * math.pi / 4.0
        if sc.is_asphalt(x + math.cos(ang) * r, z + math.sin(ang) * r):
            return False
    return not sc.is_asphalt(x, z)


def _row_clear(sc, pts, spacing=24.0, r=1.15):
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / max(4.0, spacing))))
        for k in range(n + 1):
            t = k / n
            if not _point_clear(sc, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, r):
                return False
    return True


def _hedge_clear(sc, pts, r=1.6):
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(2, int(L))
        for k in range(n + 1):
            t = k / float(n)
            if not _point_clear(sc, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, r):
                return False
    return True


def add_hedge_safe(sc, pts, height=1.25, width=0.85, style="privet_trimmed", seed=42):
    """Add organic botanical hedge strictly clear of asphalt, clipped/short enough for budget."""
    if not _hedge_clear(sc, pts, r=1.7):
        return False
    # Subdivide into short 8-10m strips if long to avoid bloating GLB verts
    tot = 0.0
    for x0, z0 in pts:
        pass
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    if cum[-1] < 2.0:
        return False
    # Keep up to 12 m length per call (about 1600 verts)
    out_pts = []
    max_len = 11.0
    acc = 0.0
    out_pts.append(pts[0])
    for i in range(1, len(pts)):
        seg = math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
        if acc + seg <= max_len:
            out_pts.append(pts[i])
            acc += seg
        else:
            rem = max_len - acc
            if rem > 0.5 and seg > 0:
                t = rem / seg
                out_pts.append((pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t,
                                pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t))
            break
    if len(out_pts) < 2:
        return False
    sc.add_hedge(out_pts, height=height, width=width, style=style, seed=seed)
    return True


def add_trees_safe(sc, tree_pts, min_sep=6.6):
    """Add native tree instances with strict spacing and 4.5m asphalt guard."""
    placed = []
    for tx, tz, sp, scl in tree_pts:
        if sc.is_asphalt(tx, tz):
            continue
        if any(sc.is_asphalt(tx + dx, tz + dz) for dx, dz in (
                (4.0, 0), (-4.0, 0), (0, 4.0), (0, -4.0), (2.8, 2.8), (-2.8, 2.8), (2.8, -2.8), (-2.8, -2.8))):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        # Ensure tree height >= 7.5m
        sp_l = sp.lower()
        min_sc = {"oak": 0.88, "linden": 0.86, "birch": 0.82, "conifer": 0.80}.get(sp_l, 0.86)
        scl = max(min_sc, float(scl))
        placed.append((tx, tz))
        ent = sc.add_tree((tx, tz), species=sp_l, scale=scl, yaw_deg=(tx * 29.0 + tz * 13.0) % 360.0)
        if isinstance(ent, dict):
            ent["species"] = sp_l
    return len(placed)


# ---------------------------------------------------------------------------
# Enhanced facade & roofscape builders (Cycle 2 architectural richness)
# ---------------------------------------------------------------------------
def emit_rich_windows(
    sc, bh, fk, floors, bays, with_shop_ground=False, frame_mat="WhiteFrameDE",
    shutter_mat=None, ribbon=False, mullions=True, with_sill=True, skip_bay=None, skip_floors=None,
):
    """Low-tri mullioned THA7 facade windows with optional sills, mullions, transom & shutters."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    skip_bay = skip_bay or {}
    skip_floors = set(skip_floors or ())

    def pt_l(u, y, out_d):
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    if ribbon:
        win_w = min(max(1.4, bay_w * 0.86), 2.3)
        win_h = min(1.24, fl_h * 0.46)
    else:
        win_w = min(1.42, bay_w * 0.54)
        win_h = min(1.46, fl_h * 0.53)
    start_fl = 1 if with_shop_ground else 0

    for fl in range(start_fl, floors):
        if fl in skip_floors:
            continue
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.34, cy - win_h * 0.5)
        y1 = min(y_top - 0.26, cy + win_h * 0.5)
        if y1 - y0 < 0.42:
            continue
        for b in range(bays):
            if skip_bay.get(fl) == b:
                continue
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # Outer frame slightly proud (+0.025m)
            sc.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.075, y0 - 0.06, 0.025),
                pt_l(u1 + 0.075, y0 - 0.06, 0.025),
                pt_l(u1 + 0.075, y1 + 0.06, 0.025),
                pt_l(u0 - 0.075, y1 + 0.06, 0.025),
                frame_mat, uv_scale=2.0,
            )
            # Crisp glass pane (THA7WindowAtlasDE)
            sc.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.042), pt_l(u1, y0, 0.042),
                pt_l(u1, y1, 0.042), pt_l(u0, y1, 0.042),
                "THA7WindowAtlasDE", uv_scale=1.6,
            )
            if with_sill:
                sc.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.10, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.10, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.10, y0 - 0.06, 0.10),
                    pt_l(u0 - 0.10, y0 - 0.06, 0.10),
                    frame_mat, uv_scale=2.0, force_up=True,
                )
            if mullions and not ribbon:
                um = cu
                mw = 0.032
                sc.mesh.add_quad_auto_uv(
                    pt_l(um - mw, y0, 0.050), pt_l(um + mw, y0, 0.050),
                    pt_l(um + mw, y1, 0.050), pt_l(um - mw, y1, 0.050),
                    frame_mat, uv_scale=2.0,
                )
                if y1 - y0 >= 1.05:
                    ytr = y0 + (y1 - y0) * 0.68
                    sc.mesh.add_quad_auto_uv(
                        pt_l(u0, ytr - mw, 0.050), pt_l(u1, ytr - mw, 0.050),
                        pt_l(u1, ytr + mw, 0.050), pt_l(u0, ytr + mw, 0.050),
                        frame_mat, uv_scale=2.0,
                    )
            if shutter_mat and not ribbon and fl >= 1:
                sw = win_w * 0.48
                sc.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.10 - sw, y0 + 0.02, 0.038),
                    pt_l(u0 - 0.10, y0 + 0.02, 0.038),
                    pt_l(u0 - 0.10, y1 - 0.02, 0.038),
                    pt_l(u0 - 0.10 - sw, y1 - 0.02, 0.038),
                    shutter_mat, uv_scale=2.0,
                )
                sc.mesh.add_quad_auto_uv(
                    pt_l(u1 + 0.10, y0 + 0.02, 0.038),
                    pt_l(u1 + 0.10 + sw, y0 + 0.02, 0.038),
                    pt_l(u1 + 0.10 + sw, y1 - 0.02, 0.038),
                    pt_l(u1 + 0.10, y1 - 0.02, 0.038),
                    shutter_mat, uv_scale=2.0,
                )


def emit_gable_attic_windows(sc, bh, frame_mat="WhiteFrameDE"):
    """Add a centered framed attic window inside each gable triangle so gables are never blank."""
    if bh.roof != "gable" or bh.n_edges != 4:
        return
    L0 = float(bh.faces["0"]["L"])
    L1 = float(bh.faces["1"]["L"])
    gable_keys = ("1", "3") if L0 >= L1 else ("0", "2")
    eave_y = float(bh.eave_y)
    rh = float(bh.roof_h)
    for fk in gable_keys:
        fr = bh.faces[fk]
        Lg = float(fr["L"])
        if Lg < 4.2:
            continue
        p0x, p0z = fr["p0"]
        ux, uz = fr["ux"], fr["uz"]
        nx, nz = fr["nx"], fr["nz"]
        cu = 0.5 * Lg
        ww = min(0.95, Lg * 0.20)
        wh = min(0.78, rh * 0.32)
        yc = eave_y + rh * 0.40
        y0, y1 = yc - wh * 0.5, yc + wh * 0.5
        frac = (y1 - eave_y) / max(0.2, rh)
        half_avail = 0.5 * Lg * max(0.12, (1.0 - frac))
        ww = min(ww, half_avail * 1.1)

        def pt(u, y, d):
            return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        sc.mesh.add_quad_auto_uv(
            pt(cu - ww * 0.5 - 0.08, y0 - 0.06, 0.025), pt(cu + ww * 0.5 + 0.08, y0 - 0.06, 0.025),
            pt(cu + ww * 0.5 + 0.08, y1 + 0.06, 0.025), pt(cu - ww * 0.5 - 0.08, y1 + 0.06, 0.025),
            frame_mat, uv_scale=2.0,
        )
        sc.mesh.add_quad_auto_uv(
            pt(cu - ww * 0.5, y0, 0.042), pt(cu + ww * 0.5, y0, 0.042),
            pt(cu + ww * 0.5, y1, 0.042), pt(cu - ww * 0.5, y1, 0.042),
            "THA7WindowAtlasDE", uv_scale=1.6,
        )


def add_roofscape(sc, bh, bld, idx, area_m2, allow_dormer=True):
    """Add pitched-roof chimney, dormer, and solar panel anchored to actual roof geometry."""
    if bh.n_edges != 4:
        return
    eave_y = float(bh.eave_y)
    rh = float(bh.roof_h)
    rtype = bh.roof
    L0 = float(bh.faces["0"]["L"])
    L1 = float(bh.faces["1"]["L"])
    fr0, fr1, fr2, fr3 = bh.faces["0"], bh.faces["1"], bh.faces["2"], bh.faces["3"]
    fp = bh.footprint
    cx = float(fp[:, 0].mean())
    cz = float(fp[:, 1].mean())

    if rtype == "flat":
        if area_m2 >= 140.0:
            add_wbox(sc, cx - 3.5, cx - 1.2, cz - 1.8, cz + 0.4, eave_y + 0.05, eave_y + 0.72, "ks091_canopy_metal", uv_scale=3.0)
            add_wbox(sc, cx + 1.5, cx + 3.8, cz - 1.6, cz + 0.6, eave_y + 0.05, eave_y + 0.68, "ks091_canopy_metal", uv_scale=3.0)
            add_wbox(sc, cx - 2.8, cx + 2.8, cz - 1.4, cz + 1.4, eave_y + 0.10, eave_y + 0.42, "ks091_glass_dark", uv_scale=2.0)
        return

    if L0 >= L1:
        rux, ruz = fr0["ux"], fr0["uz"]
        half_span = 0.5 * min(L0, L1)
        ridge_len = max(3.0, L0 - min(L0, L1) * 0.35)
        south_fr = fr0 if fr0["nz"] >= fr2["nz"] else fr2
    else:
        rux, ruz = fr1["ux"], fr1["uz"]
        half_span = 0.5 * min(L0, L1)
        ridge_len = max(3.0, L1 - min(L0, L1) * 0.35)
        south_fr = fr1 if fr1["nz"] >= fr3["nz"] else fr3

    # 1) Chimney astride the ridge (embedded into roof -> structurally supported)
    if area_m2 >= 55.0 and (idx % 3 != 2):
        t_off = (ridge_len * 0.28) * (1.0 if (idx % 2 == 0) else -1.0)
        ch_x = cx + rux * t_off
        ch_z = cz + ruz * t_off
        ch_h = 0.55
        y_bot = eave_y + rh * 0.25
        y_top = eave_y + rh + 0.72
        mat_ch = ("brick_red_de", "ks091_stone", "plaster_grey_de")[idx % 3]
        add_wbox(sc, ch_x - ch_h * 0.5, ch_x + ch_h * 0.5, ch_z - ch_h * 0.5, ch_z + ch_h * 0.5,
                 y_bot, y_top, mat_ch, uv_scale=2.5, skip_bottom=True)
        add_wbox(sc, ch_x - 0.38, ch_x + 0.38, ch_z - 0.38, ch_z + 0.38,
                 y_top, y_top + 0.14, "ks091_chimney_cap", uv_scale=2.0, skip_bottom=True)

    # 2) Dormer on primary roof slope (gable & hip roofs; select larger buildings)
    if allow_dormer and rtype in ("gable", "hip") and area_m2 >= 150.0 and half_span >= 4.0:
        fr_p = fr0 if L0 >= L1 else fr1
        pnx, pnz = fr_p["nx"], fr_p["nz"]
        frac = 0.44 if rtype == "gable" else 0.38
        slope_d = half_span * frac
        y_roof = eave_y - 0.08 + rh * (half_span - slope_d) / max(0.5, half_span)
        y_roof = max(eave_y + rh * 0.25, min(eave_y + rh * 0.78, y_roof))
        yaw_dorm = math.atan2(ruz, rux)
        dx_c = cx + pnx * slope_d
        dz_c = cz + pnz * slope_d
        dw, dd = (1.55, 1.45) if rtype == "gable" else (1.32, 1.28)
        wh_d = 0.82 if rtype == "gable" else 0.74
        add_oriented_box_world(
            sc, dx_c, dz_c, y_roof - 0.55, y_roof + wh_d, yaw_dorm, dw, dd,
            bh.wall_mat, uv_scale=3.0, skip_bottom=True,
        )
        add_oriented_box_world(
            sc, dx_c, dz_c, y_roof + wh_d, y_roof + wh_d + 0.16, yaw_dorm, dw + 0.23, dd + 0.23,
            "plinth_dark_de", uv_scale=3.0, skip_bottom=True,
        )
        side_x, side_z = -pnz, pnx
        w_half = 0.48 if rtype == "gable" else 0.40
        y_w0, y_w1 = y_roof + 0.12, y_roof + wh_d - 0.14
        out_d = dd * 0.5 + 0.015
        p_bl = (dx_c + side_x * (-w_half) + pnx * out_d, y_w0, dz_c + side_z * (-w_half) + pnz * out_d)
        p_br = (dx_c + side_x * (w_half) + pnx * out_d, y_w0, dz_c + side_z * (w_half) + pnz * out_d)
        p_tr = (dx_c + side_x * (w_half) + pnx * (out_d + 0.03), y_w1, dz_c + side_z * (w_half) + pnz * (out_d + 0.03))
        p_tl = (dx_c + side_x * (-w_half) + pnx * (out_d + 0.03), y_w1, dz_c + side_z * (-w_half) + pnz * (out_d + 0.03))
        add_quad_world(sc, p_bl, p_br, p_tr, p_tl, "THA7WindowAtlasDE", uv_scale=1.6, expected_n=(pnx, 0.0, pnz))

    # 3) Solar panel array on south-facing pitched slope
    if area_m2 >= 110.0 and rtype in ("gable", "hip") and (idx % 8 == 0):
        fr_s = south_fr
        snx, snz = fr_s["nx"], fr_s["nz"]
        srx, srz = -snz, snx
        if abs(rux * srx + ruz * srz) < 0.5:
            srx, srz = rux, ruz
        s_lo = half_span * 0.22
        s_hi = half_span * 0.62
        hw_p = min(ridge_len * 0.26, 3.2)

        def roof_pt(down_d, side_d):
            y_r = eave_y - 0.08 + rh * max(0.0, (half_span - down_d) / max(0.5, half_span)) + 0.16
            return (cx + snx * down_d + srx * side_d, y_r, cz + snz * down_d + srz * side_d)

        p0 = roof_pt(s_lo, -hw_p)
        p1 = roof_pt(s_lo, hw_p)
        p2 = roof_pt(s_hi, hw_p)
        p3 = roof_pt(s_hi, -hw_p)
        en = (snx * 0.7, 0.7, snz * 0.7)
        add_quad_world(sc, p0, p1, p2, p3, "ks091_solar_panel", uv_scale=1.2, expected_n=en)


def add_erker_bay(sc, bh, fk, u_center, floors, frame_mat="WhiteFrameDE"):
    """Projecting 3D Erker / bay window (0.62m depth < 0.85m asphalt pad) on floors 1..floors-1."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    y_base = float(bh.plinth_top_y)
    y_top = float(bh.eave_y)
    fl_h = (y_top - y_base) / max(1, floors)
    if floors < 2:
        return
    y0 = y_base + fl_h * 0.92
    y1 = y_top - 0.14
    if y1 - y0 < 2.2:
        return
    bw = min(2.1, L * 0.34)
    depth = 0.62
    u0 = max(0.35, u_center - bw * 0.5)
    u1 = min(L - 0.35, u_center + bw * 0.5)
    u_mid = 0.5 * (u0 + u1)

    def fp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def fl(u, y, d):
        return sc.to_local(*fp(u, y, d))

    # Base corbel/sill under Erker
    sc.mesh.add_box_world(
        tuple(min(v) for v in zip(fl(u0, y0 - 0.18, 0.0), fl(u1, y0 - 0.18, depth))),
        tuple(max(v) for v in zip(fl(u0, y0 - 0.18, 0.0), fl(u1, y0 - 0.18, depth))),
        "plinth_dark_de", uv_scale=3.0, skip_bottom=False,
    )
    # Front wall face
    sc.mesh.add_quad_auto_uv(fl(u0, y0, depth), fl(u1, y0, depth), fl(u1, y1, depth), fl(u0, y1, depth),
                             bh.wall_mat, uv_scale=2.0)
    # Left & right side walls
    sc.mesh.add_quad_auto_uv(fl(u0, y0, 0.0), fl(u0, y0, depth), fl(u0, y1, depth), fl(u0, y1, 0.0),
                             bh.wall_mat, uv_scale=2.0)
    sc.mesh.add_quad_auto_uv(fl(u1, y0, depth), fl(u1, y0, 0.0), fl(u1, y1, 0.0), fl(u1, y1, depth),
                             bh.wall_mat, uv_scale=2.0)
    # Top cap roof
    sc.mesh.add_quad_auto_uv(fl(u0 - 0.08, y1, 0.0), fl(u1 + 0.08, y1, 0.0), fl(u1 + 0.08, y1, depth + 0.10),
                             fl(u0 - 0.08, y1, depth + 0.10), "plinth_dark_de", uv_scale=2.0, force_up=True)
    sc.mesh.add_quad_auto_uv(fl(u0, y1 - 0.10, depth), fl(u1, y1 - 0.10, depth), fl(u1, y1, depth), fl(u0, y1, depth),
                             "plinth_dark_de", uv_scale=2.0)
    # Windows on each floor of the Erker
    n_ef = max(1, floors - 1)
    for fl_i in range(n_ef):
        cy = y0 + (fl_i + 0.52) * (y1 - y0) / n_ef
        wh = min(1.32, (y1 - y0) / n_ef * 0.54)
        wy0, wy1 = cy - wh * 0.5, cy + wh * 0.5
        if wy1 > y1 - 0.12:
            wy1 = y1 - 0.12
            wy0 = wy1 - wh
        # Front glass
        fu0, fu1 = u_mid - bw * 0.36, u_mid + bw * 0.36
        sc.mesh.add_quad_auto_uv(fl(fu0 - 0.06, wy0 - 0.05, depth + 0.020), fl(fu1 + 0.06, wy0 - 0.05, depth + 0.020),
                                 fl(fu1 + 0.06, wy1 + 0.05, depth + 0.020), fl(fu0 - 0.06, wy1 + 0.05, depth + 0.020),
                                 frame_mat, uv_scale=2.0)
        sc.mesh.add_quad_auto_uv(fl(fu0, wy0, depth + 0.036), fl(fu1, wy0, depth + 0.036),
                                 fl(fu1, wy1, depth + 0.036), fl(fu0, wy1, depth + 0.036),
                                 "THA7WindowAtlasDE", uv_scale=1.6)
        # Side narrow glass
        sd0, sd1 = depth * 0.18, depth * 0.84
        sc.mesh.add_quad_auto_uv(fl(u0 - 0.02, wy0, sd0), fl(u0 - 0.02, wy0, sd1),
                                 fl(u0 - 0.02, wy1, sd1), fl(u0 - 0.02, wy1, sd0),
                                 "THA7WindowAtlasDE", uv_scale=1.6)
        sc.mesh.add_quad_auto_uv(fl(u1 + 0.02, wy0, sd1), fl(u1 + 0.02, wy0, sd0),
                                 fl(u1 + 0.02, wy1, sd0), fl(u1 + 0.02, wy1, sd1),
                                 "THA7WindowAtlasDE", uv_scale=1.6)


def add_projected_balcony(sc, bh, fk, u_center, floor_y, width=1.65, depth=0.98, mat_slab="concrete_conc"):
    """Lightweight 3D balcony (44 verts): slab + metal railing + balusters."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    u0 = max(0.3, u_center - width * 0.5)
    u1 = min(L - 0.3, u_center + width * 0.5)
    if u1 - u0 < 1.0:
        return

    def fp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def fl(u, y, d):
        return sc.to_local(*fp(u, y, d))

    slab_y0 = floor_y - 0.02
    slab_y1 = floor_y + 0.13
    # Slab top + front fascia + left/right sides (4 quads = 16 verts)
    sc.mesh.add_quad_auto_uv(fl(u0, slab_y1, 0.0), fl(u1, slab_y1, 0.0), fl(u1, slab_y1, depth), fl(u0, slab_y1, depth),
                             mat_slab, uv_scale=2.5, force_up=True)
    sc.mesh.add_quad_auto_uv(fl(u0, slab_y1, depth), fl(u1, slab_y1, depth), fl(u1, slab_y0, depth), fl(u0, slab_y0, depth),
                             mat_slab, uv_scale=2.5)
    sc.mesh.add_quad_auto_uv(fl(u0, slab_y0, 0.0), fl(u0, slab_y0, depth), fl(u0, slab_y1, depth), fl(u0, slab_y1, 0.0),
                             mat_slab, uv_scale=2.5)
    sc.mesh.add_quad_auto_uv(fl(u1, slab_y0, depth), fl(u1, slab_y0, 0.0), fl(u1, slab_y1, 0.0), fl(u1, slab_y1, depth),
                             mat_slab, uv_scale=2.5)
    # Metal railing: top rail quad + 4 vertical balusters (4 quads = 16 verts)
    rail_h = 1.00
    rail_y = slab_y1 + rail_h
    rail_d = depth - 0.05
    rail_mat = "DarkMetalFrameDE"
    sc.mesh.add_quad_auto_uv(fl(u0, rail_y - 0.035, rail_d), fl(u1, rail_y - 0.035, rail_d),
                             fl(u1, rail_y + 0.035, rail_d), fl(u0, rail_y + 0.035, rail_d), rail_mat, uv_scale=2.0)
    n_bars = 4
    for k in range(n_bars + 1):
        ub = u0 + (u1 - u0) * k / n_bars
        sc.mesh.add_quad_auto_uv(fl(ub - 0.024, slab_y1, rail_d), fl(ub + 0.024, slab_y1, rail_d),
                                 fl(ub + 0.024, rail_y, rail_d), fl(ub - 0.024, rail_y, rail_d), rail_mat, uv_scale=2.0)
    # Side rail quads (left + right = 8 verts)
    for us in (u0 + 0.025, u1 - 0.025):
        sc.mesh.add_quad_auto_uv(fl(us - 0.02, slab_y1, 0.0), fl(us - 0.02, rail_y, 0.0),
                                 fl(us - 0.02, rail_y, rail_d), fl(us - 0.02, slab_y1, rail_d), rail_mat, uv_scale=2.0)


def add_colored_awning(sc, bh, fk, mat_name, ground_h):
    """Colored fabric shopfront awning with front valance and triangular side cheeks (both sides)."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    m_u = L * 0.06
    su0 = max(0.25, m_u) + 0.12
    su1 = min(L - 0.25, L - m_u) - 0.12
    if su1 - su0 < 1.6:
        return
    sy0 = float(bh.plinth_top_y) + 0.05
    fascia_y0 = sy0 + (float(ground_h) - 0.60) + 0.02
    yt = fascia_y0 + 0.03
    aw_d = 0.86
    aw_drop = 0.36
    val_h = 0.15
    wd = 0.10

    def P(u, y, d):
        return sc.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Striped fabric texture key for this awning color (falls back to solid mat)
    aw_mat = AWNING_STRIPE_KEYS.get(mat_name, mat_name)
    TL = P(su0, yt, wd)
    TR = P(su1, yt, wd)
    FR = P(su1, yt - aw_drop, wd + aw_d)
    FL = P(su0, yt - aw_drop, wd + aw_d)
    # Top slope & underside
    sc.mesh.add_quad_auto_uv(TL, TR, FR, FL, aw_mat, uv_scale=0.75, force_up=True)
    sc.mesh.add_quad_auto_uv(TR, TL, FL, FR, aw_mat, uv_scale=0.75)
    # Front valance (double-sided)
    FL_b = P(su0, yt - aw_drop - val_h, wd + aw_d)
    FR_b = P(su1, yt - aw_drop - val_h, wd + aw_d)
    sc.mesh.add_quad_auto_uv(FL, FR, FR_b, FL_b, aw_mat, uv_scale=0.75)
    sc.mesh.add_quad_auto_uv(FR, FL, FL_b, FR_b, aw_mat, uv_scale=0.75)
    # Triangular side cheeks at both ends (double-sided)
    for us in (su0, su1):
        A = P(us, yt + 0.02, wd - 0.02)
        B = P(us, yt - aw_drop, wd - 0.02)
        C = P(us, yt - aw_drop, wd + aw_d - 0.02)
        for tri in ((A, B, C), (A, C, B)):
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in tri], mat_name,
                             uvs=[(0.0, 0.0), (0.0, aw_drop * 2.0), (aw_d * 2.0, 0.0)], smooth=False)


# Exact vertical fits pre-verified against live FSB ground on shrunk footprints:
# id -> (plinth_h, floors, floor_h, ground_h, roof_override)
RETAIL_FITS = {
    "Building_DEHE06180000yDGN": (4.30, 3, 3.11, 3.41, None),
    "Building_DEHE06180000yDHG": (1.51, 2, 3.93, 3.50, None),
    "way/342666361": (1.43, 2, 3.59, 3.50, None),
    "way/373468458": (1.27, 2, 3.93, 3.50, None),
    "way/376114528": (3.60, 2, 3.42, 3.50, None),
    "way/341855328": (0.97, 2, 3.89, 3.50, None),
    "way/341855337": (0.82, 2, 3.19, 3.49, "flat"),
    "way/341855336": (1.81, 2, 3.37, 3.50, None),
    "way/341855331": (1.43, 2, 4.00, 3.50, None),
    "way/301833220": (0.65, 2, 3.93, 3.50, None),
    "way/341855333": (1.25, 2, 3.68, 3.50, None),
    "way/341855330": (0.65, 2, 3.98, 3.50, None),
    "way/342581163": (1.04, 2, 3.80, 3.50, None),
    "Building_DEHE06180000yEhM": (2.32, 3, 3.04, 3.34, None),
    "Building_DEHE06180000yEmM": (4.50, 2, 3.70, 3.50, None),
}


def add_retail_building(sc, corners, bld, idx, spec):
    """Ground-floor glazed retail shopfront (mapkit add_shopfront, no hardcoded awning)
    + colored fabric awning with side cheeks + full upper-floor & side/rear facades."""
    bid = bld["id"]
    face_nx, sign_text, awn_mat, roof_ov = spec
    ph, fl, fh, gh, roof_ov2 = RETAIL_FITS.get(bid, (0.65, 2, 3.5, 3.4, None))
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    if roof_ov2 or roof_ov:
        r_type = roof_ov2 or roof_ov
    if r_type == "flat" and r_mat not in ("ks091_roof_metal", "ks091_roof_slate"):
        r_mat = "ks091_roof_metal"
    bname = "".join(ch if ch.isalnum() else "_" for ch in (bld.get("name") or bid))[:18]
    bh = sc.add_building(
        corners, floors=fl, floor_h=fh, roof=r_type,
        roof_mat=r_mat, wall_mat=w_mat, plinth_h=ph,
        mask=False, collider=True, name=f"r_{idx:03d}_{bname}",
    )
    # Pick shop face by outward normal match
    fk_shop = None
    best_dot = -9.0
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        dot = fr["nx"] * face_nx[0] + fr["nz"] * face_nx[1]
        if dot > best_dot:
            best_dot = dot
            fk_shop = str(i)
    btype = (bld.get("building_type") or "").lower()
    if fk_shop is None or float(bh.faces[fk_shop]["L"]) < 5.0:
        return add_rich_building(sc, corners, bld, idx)
    bh.add_shopfront(
        fk_shop, ground_h=gh, sign_text=sign_text, awning_color=None,
        glass_style="reflective_interior", frame_mat="DarkMetalFrameDE", margin_ratio=0.06,
    )
    fmat = "DarkMetalFrameDE" if w_mat in ("plaster_grey_de", "concrete_conc", "stone_wall_de") else "WhiteFrameDE"
    shutter_palette = ("ks091_shutter_burgundy", "ks091_shutter_burgundy", "ks091_shutter_green", "ks091_shutter_grey")
    shutter_mat = shutter_palette[idx % 4] if (r_type != "flat" and idx % 3 == 0) else None
    is_tiny = float(bld.get("area_m2") or 0.0) < 30.0 or btype in ("garage", "garages", "carport", "shed")
    side_keys = [str(i) for i in range(bh.n_edges) if str(i) != fk_shop]
    for fk in [fk_shop] + side_keys:
        L = float(bh.faces[fk]["L"])
        if L < 3.4:
            continue
        is_shop_face = (fk == fk_shop)
        if is_shop_face:
            bays = max(2, min(4, int(round(L / 3.4)))) if L >= 7.0 else 1
        else:
            bays = 1 if L < 14.5 else 2
        if is_tiny:
            bays = 1
        emit_rich_windows(
            sc, bh, fk, floors=min(fl, 3) if is_shop_face else min(fl, 2), bays=bays,
            with_shop_ground=is_shop_face, frame_mat=fmat,
            shutter_mat=(shutter_mat if (is_shop_face and not is_tiny) else None),
            mullions=is_shop_face, with_sill=False,
        )
        if is_shop_face:
            add_colored_awning(sc, bh, fk, awn_mat, gh)
            # Cycle 4: projecting double-sided blade sign perpendicular to shopfront
            Ls = float(bh.faces[fk]["L"])
            u_blade = min(Ls - 0.85, max(0.85, Ls * 0.16)) if idx % 2 == 0 else min(Ls - 0.85, max(0.85, Ls * 0.82))
            add_blade_sign(sc, bh, fk, u_blade, float(bh.plinth_top_y) + gh + 0.42, sign_text, awn_mat)
    emit_gable_attic_windows(sc, bh, frame_mat=fmat)
    if idx % 2 == 0:
        add_roofscape(sc, bh, bld, idx, float(bld.get("area_m2") or 120.0), allow_dormer=(idx % 4 == 0))
    bh.flush_faces()
    return bh


def decompose_complex_poly(poly, area, min_cell_area=28.0):
    """Decompose an L/C/T-shaped LoD2 polygon into 2-3 oriented rectangular wings."""
    corners, met = kbk.oriented_rect_from_poly(poly)
    if met["area"] <= 0 or area / met["area"] >= 0.82:
        return None
    cx, cz, yaw = met["cx"], met["cz"], met["yaw_rad"]
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    us = [(p[0] - cx) * ux + (p[1] - cz) * uz for p in poly]
    vs = [(p[0] - cx) * vx + (p[1] - cz) * vz for p in poly]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    ucuts = sorted(set(round(u, 3) for u in us if u0 + 0.8 < u < u1 - 0.8))
    vcuts = sorted(set(round(v, 3) for v in vs if v0 + 0.8 < v < v1 - 0.8))

    def to_world(u, v):
        return (cx + u * ux + v * vx, cz + u * uz + v * vz)

    def point_in(x, z):
        inside = False
        n = len(poly)
        j = n - 1
        for i in range(n):
            xi, zi = poly[i]
            xj, zj = poly[j]
            if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi) + xi):
                inside = not inside
            j = i
        return inside

    best = None
    cand_splits = []
    for uc in ucuts:
        cand_splits.append([(u0, uc, v0, v1), (uc, u1, v0, v1)])
    for vc in vcuts:
        cand_splits.append([(u0, u1, v0, vc), (u0, u1, vc, v1)])
    for uc in ucuts:
        for vc in vcuts:
            cells = [(u0, uc, v0, vc), (uc, u1, v0, vc), (u0, uc, vc, v1), (uc, u1, vc, v1)]
            kept = []
            for (a, b, c, d) in cells:
                if b - a < 3.0 or d - c < 3.0:
                    continue
                wc = to_world(0.5 * (a + b), 0.5 * (c + d))
                if point_in(wc[0], wc[1]):
                    kept.append((a, b, c, d))
            if len(kept) >= 2:
                cand_splits.append(kept)
    for cells in cand_splits:
        good = [c for c in cells if (c[1] - c[0]) * (c[3] - c[2]) >= min_cell_area and (c[1] - c[0]) >= 3.0 and (c[3] - c[2]) >= 3.0]
        if len(good) < 2:
            continue
        tot = sum((b - a) * (d - c) for a, b, c, d in good)
        ratio = tot / max(area, 1.0)
        if 0.86 <= ratio <= 1.18:
            score = abs(ratio - 1.0) + 0.025 * len(good)
            if best is None or score < best[0]:
                rects = []
                for (a, b, c, d) in good:
                    quad = [to_world(a, c), to_world(b, c), to_world(b, d), to_world(a, d)]
                    rects.append(quad)
                best = (score, ratio, rects)
    return best[2] if best else None


def _fit_height(h_total, short_span, roof_kind):
    roof_allow = min(3.6, max(1.6, short_span * (0.28 if roof_kind == "hip" else 0.30))) if roof_kind in ("gable", "hip") else 0.55
    plinth = 0.65
    wall_h = max(2.6, h_total - plinth - roof_allow)
    floors = max(1, min(8, int(round(wall_h / 3.05))))
    floor_h = max(2.55, min(3.55, wall_h / floors))
    return floors, floor_h


def add_rich_building(sc, corners, bld, idx, use_shutters=True, use_erker=True, use_balcony=True, use_door=True, dense=False, heavy=False, roof_variant=None, compact=False):
    """Add one detailed 4-sided LoD2+OSM building with architectural richness."""
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    h_total = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    # Short span estimate
    L0 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    L1 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    short_span = min(L0, L1)
    # Respect explicit flat/roof shape; pitched clay/slate otherwise
    btype = (bld.get("building_type") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    if "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "industrial", "warehouse", "parking"):
        r_type = "flat"
    elif area < 90.0 and r_type == "flat":
        r_type = "hip" if idx % 2 == 0 else "gable"
        r_mat = "roof_slate_de" if idx % 3 == 0 else "roof_clay_de"
    if roof_variant:
        # Varied clay/slate/stead mansard-style palettes on west Sonnenhang
        kind = idx % 5
        if kind in (0, 2):
            r_mat = "ks091_roof_clay" if kind == 0 else "ks091_roof_clay_light"
        elif kind == 1:
            r_mat = "ks091_roof_slate"
        elif kind == 3:
            r_mat = "roof_slate_de"
        else:
            r_mat = "roof_clay_de"
        if r_type == "flat" and area < 140.0:
            r_type = "gable" if btype not in ("garage", "carports") else "flat"
        if r_type in ("gable", "hip") and idx % 3 == 0:
            r_type = "hip"
    floors, floor_h = _fit_height(h_total, short_span, r_type)

    bname = "".join(ch if ch.isalnum() else "_" for ch in (bld.get("name") or bld.get("id") or f"b_{idx}"))[:22]
    bh = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof=r_type,
        roof_mat=r_mat, wall_mat=w_mat, plinth_h=0.65,
        mask=False, collider=True, name=f"b_{idx:03d}_{bname}",
    )
    face_keys = [str(i) for i in range(bh.n_edges)]
    longest_key = max(face_keys, key=lambda fk: bh.faces[fk]["L"])
    fmat = "DarkMetalFrameDE" if w_mat in ("plaster_grey_de", "concrete_conc", "stone_wall_de") else "WhiteFrameDE"
    shutter_palette = ("ks091_shutter_burgundy", "ks091_shutter_burgundy", "ks091_shutter_green", "ks091_shutter_grey")
    shutter_mat = shutter_palette[idx % 4] if (use_shutters and area < 320.0 and r_type != "flat" and (idx % 3 != 2)) else None

    has_shop = bool(bld.get("shop_name")) or btype in ("commercial", "retail", "mixed")
    is_tiny = area < 30.0 or btype in ("garage", "garages", "carport", "shed")
    is_small = area < 200.0

    # Decide Erker on primary street face
    Lp0 = float(bh.faces[longest_key]["L"])
    bay_div = 4.8 if dense else 4.0
    bays_p = max(1, min(3 if dense else 4, int(round(Lp0 / bay_div))))
    if compact:
        bays_p = max(1, min(3, bays_p))
    margin_p = min(0.85, Lp0 * 0.10)
    span_p = max(0.5, Lp0 - 2.0 * margin_p)
    bay_w_p = span_p / max(1, bays_p)
    erker_bay = None
    mod_e = 6 if dense else 4
    if (not heavy) and use_erker and r_type != "flat" and floors >= 2 and area >= 140.0 and Lp0 >= 7.4 and bays_p >= 3 and (idx % mod_e == 0):
        eb = bays_p // 2
        erker_bay = (eb, margin_p + (eb + 0.5) * bay_w_p, bays_p)

    # Decide balcony stack bay on primary face (different building subset)
    balcony_plan = None
    mod_b = 7 if dense else 5
    if (not heavy) and use_balcony and floors >= 3 and area >= 170.0 and erker_bay is None and bays_p >= 2 and (idx % mod_b == 0):
        bb = (0, bays_p - 1)[idx % 2]
        balcony_plan = (bb, margin_p + (bb + 0.5) * bay_w_p, bays_p)

    auto_shop = None
    for fk in face_keys:
        L = float(bh.faces[fk]["L"])
        if L < 3.4:
            continue
        is_prim = (fk == longest_key)
        if is_tiny:
            bays = 1 if L >= 3.4 else 0
            if bays == 0:
                continue
        elif is_prim:
            bays = bays_p
        else:
            bays = 1 if (dense or L < 7.6) else 2
        if heavy and is_prim:
            bays = min(bays, 2)
        w_floors = min(floors, 3 if dense else 4) if is_prim else min(floors, 1 if heavy else 2)
        if compact and not is_prim:
            bays = 1
        if compact:
            w_floors = min(w_floors, 2 if is_prim else 1)
        did_shop = False
        if is_prim and has_shop and floors >= 2 and L >= 6.5:
            sign = "".join(ch for ch in (bld.get("shop_name") or bld.get("name") or "") if ch.isascii() and (ch.isalnum() or ch == " "))[:18]
            gh_s = min(floor_h + 0.30, 3.5)
            bh.add_shopfront(fk, ground_h=gh_s, sign_text=sign or None, awning_color=None,
                             glass_style="reflective_interior", frame_mat="DarkMetalFrameDE", margin_ratio=0.06)
            did_shop = True
            a_m = ("ks091_awning_red", "ks091_awning_blue", "ks091_awning_green", "ks091_awning_ochre", None)[idx % 5]
            auto_shop = (fk, gh_s, a_m)
            skip_bay_map = {}
        elif is_prim and erker_bay is not None:
            eb, _, bays_p = erker_bay
            skip_bay_map = {fl: eb for fl in range(1, w_floors)}
        elif is_prim and balcony_plan is not None:
            bb, _, bays_p = balcony_plan
            skip_bay_map = {fl: bb for fl in range(1, w_floors)}
        else:
            skip_bay_map = {}
        # Emit crisp compact windows: frame + glass on all faces; sill/mullions/shutters on primary
        emit_rich_windows(
            sc, bh, fk, floors=w_floors, bays=bays, with_shop_ground=did_shop,
            frame_mat=fmat,
            shutter_mat=(shutter_mat if (is_prim and (idx % (4 if dense else 3) == 0)) else None),
            mullions=(is_prim and (idx % (4 if dense else 3) == 0)),
            with_sill=(is_prim and (idx % (3 if dense else 2) == 0)),
            skip_bay=skip_bay_map,
        )
        # Emit 3D Erker once on primary face
        if is_prim and erker_bay is not None:
            eb, uc, bays_p = erker_bay
            add_erker_bay(sc, bh, fk, uc, floors, frame_mat=fmat)
        # Emit projected balconies on primary face
        if is_prim and balcony_plan is not None:
            bb, uc, bays_p = balcony_plan
            for fl in range(1, min(floors, 3)):
                fy = float(bh.plinth_top_y) + fl * floor_h
                if idx % 2 == 0:
                    add_floral_balcony_box(sc, bh, fk, uc, fy, width=1.65, depth=0.98, seed=idx + fl)
                else:
                    add_projected_balcony(sc, bh, fk, uc, fy, width=1.65, depth=0.98)

    emit_gable_attic_windows(sc, bh, frame_mat=fmat)
    # Cycle 4: zinc eaves gutters + 2 corner downspouts on pitched roofs
    if r_type != "flat" and not is_tiny:
        add_eave_gutters(sc, bh)
    if not heavy:
        add_roofscape(sc, bh, bld, idx, area, allow_dormer=(not dense and not compact and area >= 150.0 and (idx % 3 != 2)))
    elif idx % 2 == 0:
        add_roofscape(sc, bh, bld, idx, area, allow_dormer=False)
    bh.flush_faces()
    if auto_shop is not None:
        if auto_shop[2] is not None:
            add_colored_awning(sc, bh, auto_shop[0], auto_shop[2], auto_shop[1])
        # Cycle 4: projecting blade sign on street-facing ground-floor commercial fronts
        Lf = float(bh.faces[auto_shop[0]]["L"])
        if Lf >= 6.0:
            bsign = "".join(ch for ch in (bld.get("shop_name") or bld.get("name") or "") if ch.isascii() and (ch.isalnum() or ch == " "))[:14]
            add_blade_sign(sc, bh, auto_shop[0], min(Lf - 0.85, max(0.85, Lf * 0.12)),
                           float(bh.plinth_top_y) + auto_shop[1] + 0.44, bsign or "HAUS", auto_shop[2] or "ks091_awning_blue")
    return bh


def build_regular_block(sc, blds, zone_bbox, global_offset, roof_variant=False, compact=False, clamp_bbox=None):
    ensure_mats(sc)
    added = 0
    dense = len(blds) >= 82
    heavy = len(blds) >= 115
    decomp_min_area = 340.0 if compact else 220.0
    fit_bbox = clamp_bbox or zone_bbox
    for idx, bld in enumerate(blds):
        gidx = global_offset + idx
        area = float(bld.get("area_m2") or 0.0)
        poly = bld.get("polygon_world") or []
        # Dedicated ground-floor retail frontage buildings
        if bld.get("id") in RETAIL_SPECS and bld.get("id") in RETAIL_FITS:
            corners_raw, _ = kbk.oriented_rect_from_poly(poly)
            corners = kbk.shrink_rect_clear_of_asphalt(sc, corners_raw, fit_bbox, margin_m=0.8)
            if corners is not None:
                bh = add_retail_building(sc, corners, bld, gidx, RETAIL_SPECS[bld["id"]])
                if bh is not None:
                    added += 1
                    continue
        # Decompose complex L/C/T-shaped LoD2 footprints into exact rectangular wings
        sub_rects = decompose_complex_poly(poly, area) if (area >= decomp_min_area and len(poly) >= 5 and float(bld.get("height_m") or 0) >= 6.0) else None
        if sub_rects:
            ok_any = False
            for si, rect in enumerate(sub_rects):
                corners = kbk.shrink_rect_clear_of_asphalt(sc, rect, fit_bbox, margin_m=0.8)
                if corners is None:
                    continue
                add_rich_building(
                    sc, corners, bld, gidx * 7 + si,
                    use_shutters=(si == 0), use_erker=False,
                    use_balcony=(si == 0 and area >= 240.0 and float(bld.get("height_m") or 0) >= 9.5),
                    use_door=(si == 0), dense=dense, heavy=heavy, roof_variant=roof_variant, compact=compact,
                )
                ok_any = True
            if ok_any:
                added += 1
                continue
        corners_raw, _ = kbk.oriented_rect_from_poly(poly)
        corners = kbk.shrink_rect_clear_of_asphalt(sc, corners_raw, fit_bbox, margin_m=0.8)
        if corners is None:
            continue
        bh = add_rich_building(sc, corners, bld, gidx, dense=dense, heavy=heavy, roof_variant=roof_variant, compact=compact)
        if bh is not None:
            added += 1
    return added


# ---------------------------------------------------------------------------
# HERO 1 (Zone 1): Habichtswald Lookout Tower (upgraded) + Retaining Terrace
# ---------------------------------------------------------------------------
def add_lofted_tower_shell(sc, cx, cz, segs, bands, cap_top_mat=None):
    """Build one continuous welded lofted tower shell with optional per-facet recessed glass."""
    ring_cache = {}

    def ring(yw, r):
        key = (round(yw, 4), round(r, 4))
        if key in ring_cache:
            return ring_cache[key]
        ids = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            px = cx + math.cos(ang) * r
            pz = cz + math.sin(ang) * r
            lx, ly, lz = sc.to_local(px, yw, pz)
            ids.append(sc.mesh.add_vert(lx, ly, lz))
        ring_cache[key] = ids
        return ids

    for (y0, y1, r0, r1, mat, glass_sides, dbl) in bands:
        rb = ring(y0, r0)
        rt = ring(y1, r1)
        h = max(abs(y1 - y0), 0.12)
        circ = 2.0 * math.pi * max(r0, r1)
        for i in range(segs):
            jn = (i + 1) % segs
            m = "ks091_glass_dark" if (glass_sides and i in glass_sides) else mat
            ua = circ * i / segs / 4.0
            ub = circ * (i + 1) / segs / 4.0
            uvs = [(ua, 0.0), (ub, 0.0), (ub, h / 4.0), (ua, h / 4.0)]
            sc.mesh.add_face((rb[i], rb[jn], rt[jn], rt[i]), m, uvs=uvs, smooth=(abs(y1 - y0) > 0.05))
            if dbl:
                sc.mesh.add_face((rb[i], rt[i], rt[jn], rb[jn]), m, uvs=uvs, smooth=False)
    if cap_top_mat:
        last = bands[-1]
        y_top, r_top = last[1], last[3]
        rtop = ring(y_top, r_top)
        lx, ly, lz = sc.to_local(cx, y_top + 0.05, cz)
        cid = sc.mesh.add_vert(lx, ly, lz)
        for i in range(segs):
            jn = (i + 1) % segs
            sc.mesh.add_face((cid, rtop[i], rtop[jn]), cap_top_mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)


def build_habichtswald_forest(sc):
    ensure_mats(sc)
    cx, cz = 278.6, -8357.2
    gmin, gmean, _ = ground_bounds(sc, 272.0, 286.0, -8363.0, -8351.0)
    base_y = gmin - 1.5
    stone = "ks091_stone"
    brick = "ks091_tower_brick"
    dark = "ks091_stone_dark"
    slate = "ks091_tower_roof"
    metal = "ks091_canopy_metal"

    # Window slit facet sets (4 cardinal-angled facets of the 12-sided shaft)
    wset_a = {0, 6}
    wset_b = {1, 7}
    wset_c = {2, 8}
    wset_d = {4, 10}
    r_shaft = 3.25
    r_recess = 2.98  # TRUE geometric recess for window slits!
    r_lip = 3.34

    # Continuous welded shell with recessed window slits, 3 stone cornice rings,
    # open balustrade gallery (thin curb + handrail) and steep slate conical roof.
    bands = [
        (base_y, gmean + 2.8, 4.2, 4.2, stone, None, False),                  # buried stone tower base
        (gmean + 2.8, gmean + 3.25, 4.2, r_shaft, stone, None, False),        # plinth shoulder
        (gmean + 3.25, gmean + 4.25, r_shaft, r_shaft, brick, None, False),   # shaft 1
        # Recessed slit tier 1: reveal out -> recessed glass slit -> reveal back out
        (gmean + 4.25, gmean + 4.50, r_shaft, r_lip, stone, None, False),     # slit 1 sill lip
        (gmean + 4.50, gmean + 4.72, r_lip, r_recess, stone, None, False),    # reveal bevel in
        (gmean + 4.72, gmean + 6.25, r_recess, r_recess, brick, wset_a, False),  # recessed glass slit 1
        (gmean + 6.25, gmean + 6.47, r_recess, r_lip, stone, None, False),    # reveal bevel out
        (gmean + 6.47, gmean + 6.72, r_lip, r_shaft, stone, None, False),     # lintel slope
        (gmean + 6.72, gmean + 7.20, r_shaft, r_shaft, brick, None, False),
        # Cornice band 1
        (gmean + 7.20, gmean + 7.44, r_shaft, r_lip + 0.16, stone, None, False),
        (gmean + 7.44, gmean + 7.78, r_lip + 0.16, r_lip + 0.16, stone, None, False),
        (gmean + 7.78, gmean + 7.78, r_lip + 0.16, r_shaft, stone, None, True),
        (gmean + 7.78, gmean + 8.55, r_shaft, r_shaft, brick, None, False),
        # Recessed slit tier 2
        (gmean + 8.55, gmean + 8.80, r_shaft, r_lip, stone, None, False),
        (gmean + 8.80, gmean + 9.02, r_lip, r_recess, stone, None, False),
        (gmean + 9.02, gmean + 10.75, r_recess, r_recess, brick, wset_b, False),
        (gmean + 10.75, gmean + 10.97, r_recess, r_lip, stone, None, False),
        (gmean + 10.97, gmean + 11.22, r_lip, r_shaft, stone, None, False),
        (gmean + 11.22, gmean + 11.55, r_shaft, r_shaft, brick, None, False),
        # Cornice band 2
        (gmean + 11.55, gmean + 11.79, r_shaft, r_lip + 0.16, stone, None, False),
        (gmean + 11.79, gmean + 12.13, r_lip + 0.16, r_lip + 0.16, stone, None, False),
        (gmean + 12.13, gmean + 12.13, r_lip + 0.16, r_shaft, stone, None, True),
        (gmean + 12.13, gmean + 12.85, r_shaft, r_shaft, brick, None, False),
        # Recessed slit tier 3 (lower short slits below gallery)
        (gmean + 12.85, gmean + 13.08, r_shaft, r_lip, stone, None, False),
        (gmean + 13.08, gmean + 13.28, r_lip, r_recess, stone, None, False),
        (gmean + 13.28, gmean + 14.75, r_recess, r_recess, brick, wset_c, False),
        (gmean + 14.75, gmean + 14.95, r_recess, r_lip, stone, None, False),
        (gmean + 14.95, gmean + 15.18, r_lip, r_shaft, stone, None, False),
        (gmean + 15.18, gmean + 15.75, r_shaft, r_shaft, brick, None, False),
        # Gallery underside flare & deck
        (gmean + 15.75, gmean + 16.20, r_shaft, 4.48, dark, None, False),
        (gmean + 16.20, gmean + 16.78, 4.48, 4.48, dark, None, False),         # gallery deck fascia
        (gmean + 16.78, gmean + 17.15, 4.48, 4.48, stone, None, False),        # low balustrade curb base
        (gmean + 17.15, gmean + 17.15, 4.48, 3.45, dark, None, True),          # deck floor ring
        # Inner shaft observation room + steep conical slate roof
        (gmean + 17.15, gmean + 17.42, 3.45, 3.45, brick, wset_d, False),      # upper observation slits (all 4)
        # Wait: wset_d only 2 facets; include 4 facets via extra band? add second faceted band:
        (gmean + 17.42, gmean + 17.68, 3.45, 3.45, brick, {5, 11}, False),     # upper observation slits N/S
        (gmean + 17.68, gmean + 17.95, 3.45, 3.75, slate, None, False),        # slate eave flare
        (gmean + 17.95, gmean + 19.65, 3.75, 3.05, slate, None, False),
        (gmean + 19.65, gmean + 20.65, 3.05, 2.00, slate, None, False),
        (gmean + 20.65, gmean + 21.50, 2.00, 1.05, slate, None, False),
        (gmean + 21.50, gmean + 22.25, 1.05, 0.34, slate, None, False),
        (gmean + 22.25, gmean + 23.05, 0.34, 0.05, metal, None, False),        # finial spire
    ]
    add_lofted_tower_shell(sc, cx, cz, 12, bands, cap_top_mat=metal)

    # 12 stone corbel brackets supporting the observation gallery deck (welded into shaft + deck)
    for i in range(12):
        ang = 2.0 * math.pi * (i + 0.5) / 12.0
        r_corb = 3.62
        bx = cx + math.cos(ang) * r_corb
        bz = cz + math.sin(ang) * r_corb
        add_oriented_box_world(
            sc, bx, bz, gmean + 15.72, gmean + 16.24, ang, 1.45, 0.42, stone, uv_scale=2.5, skip_bottom=True,
        )

    # 36 gallery balusters + 12 corner newel posts + continuous metal top handrail (all attached to curb top)
    curb_top = gmean + 17.15
    rail_top = gmean + 18.26
    r_bal = 4.42
    for i in range(36):
        ang = 2.0 * math.pi * i / 36.0
        bx = cx + math.cos(ang) * r_bal
        bz = cz + math.sin(ang) * r_bal
        add_wcyl(sc, bx, bz, curb_top - 0.10, rail_top - 0.06, 0.065, stone, segs=6, cap_top=False)
    # Corner newel piers at 12 facet vertices
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0
        bx = cx + math.cos(ang) * 4.48
        bz = cz + math.sin(ang) * 4.48
        add_oriented_box_world(
            sc, bx, bz, curb_top - 0.12, rail_top + 0.16, ang, 0.28, 0.28, stone, uv_scale=2.5, skip_bottom=True,
        )
    # Continuous 12-sided top handrail ring built as 12 welded quads + mid rail for crisp viewing balustrade detail
    for rail_y, thick in ((rail_top - 0.55, 0.10), (rail_top, 0.15)):
        for i in range(12):
            a0 = 2.0 * math.pi * i / 12.0
            a1 = 2.0 * math.pi * (i + 1) / 12.0
            r0, r1 = r_bal - thick * 0.7, r_bal + thick * 0.7
            p0 = (cx + math.cos(a0) * r0, rail_y, cz + math.sin(a0) * r0)
            p1 = (cx + math.cos(a1) * r0, rail_y, cz + math.sin(a1) * r0)
            p2 = (cx + math.cos(a1) * r1, rail_y, cz + math.sin(a1) * r1)
            p3 = (cx + math.cos(a0) * r1, rail_y, cz + math.sin(a0) * r1)
            nx_m, nz_m = math.cos(0.5 * (a0 + a1)), math.sin(0.5 * (a0 + a1))
            # outer + top + inner faces of rail bar
            add_quad_world(sc, p0, p1, (p1[0], rail_y + thick, p1[2]), (p0[0], rail_y + thick, p0[2]),
                           metal, uv_scale=2.0, expected_n=(nx_m, 0.0, nz_m))
            add_quad_world(sc, p0, p1, p2, p3, metal, uv_scale=2.0, expected_n=(0, 1, 0))
            add_quad_world(sc, (p0[0], rail_y + thick, p0[2]), (p1[0], rail_y + thick, p1[2]),
                           (p2[0], rail_y + thick, p2[2]), (p3[0], rail_y + thick, p3[2]), metal, uv_scale=2.0, expected_n=(0, 1, 0))
            add_quad_world(sc, p0, p1, p2, p3, metal, uv_scale=2.0, expected_n=(0, -1, 0))
            add_quad_world(sc, p1, p0, (p0[0], rail_y + thick, p0[2]), (p1[0], rail_y + thick, p1[2]),
                           metal, uv_scale=2.0, expected_n=(-nx_m, 0.0, -nz_m))
    # Slim dark steel vertical pickets in-fill between the 36 stone balusters (72 extra slim rods, welded to mid/top rails)
    for i in range(72):
        ang = 2.0 * math.pi * (i + 0.5) / 72.0
        bx = cx + math.cos(ang) * r_bal
        bz = cz + math.sin(ang) * r_bal
        add_wcyl(sc, bx, bz, rail_top - 0.55, rail_top + 0.04, 0.022, metal, segs=4, cap_top=False)

    # Finial sphere/weathervane atop spire
    f_y = gmean + 23.05
    add_wcyl(sc, cx, cz, f_y - 0.05, f_y + 0.55, 0.16, metal, segs=8, cap_top=True)
    add_wcyl(sc, cx, cz, f_y + 0.50, f_y + 1.35, 0.035, metal, segs=6, cap_top=True)

    # --- Arched Stone Entrance Portal on north side (overlaps tower base, 0 levitation) ---
    # North direction is -Z (z from cz-3.2 to cz-7.6 => -8360.4 .. -8364.8)
    px0, px1 = cx - 3.1, cx + 3.1
    pz_back = cz - 2.85     # embedded inside tower base (r=3.25)
    pz_front = cz - 7.45    # porch front face at -8364.65
    g_pmin, g_pmean, _ = ground_bounds(sc, px0, px1, pz_front, pz_back)
    p_base = g_pmin - 1.4
    p_wall_top = g_pmean + 3.15
    p_groin = g_pmean + 3.35

    # Side walls (left/right piers)
    add_wbox(sc, px0, px0 + 0.72, pz_front, pz_back, p_base, p_wall_top, stone, uv_scale=2.5)
    add_wbox(sc, px1 - 0.72, px1, pz_front, pz_back, p_base, p_wall_top, stone, uv_scale=2.5)
    # Back wall (flush against tower, solid behind door)
    add_wbox(sc, px0 + 0.7, px1 - 0.7, pz_back, pz_back + 0.45, p_base, p_wall_top, brick, uv_scale=2.5)
    # Porch roof slab + gable/pitched stone hood
    add_wbox(sc, px0 - 0.25, px1 + 0.25, pz_front - 0.28, pz_back, p_wall_top, p_groin, stone, uv_scale=2.5, skip_bottom=True)
    add_wbox(sc, px0 + 0.20, px1 - 0.20, pz_front + 0.40, pz_back, p_groin, p_groin + 0.45, slate, uv_scale=2.5, skip_bottom=True)
    # Gable pediment triangle above arch
    ped_cx = 0.5 * (px0 + px1)
    ped_y0 = p_groin + 0.45
    ped_y1 = ped_y0 + 1.35
    # Front & back pediment triangles
    for zf, expected_nz in ((pz_front, -1.0), (pz_front + 0.45, 1.0)):
        p_l = sc.to_local(px0 - 0.10, ped_y0, zf)
        p_r = sc.to_local(px1 + 0.10, ped_y0, zf)
        p_t = sc.to_local(ped_cx, ped_y1, zf)
        idxs = [sc.mesh.add_vert(*p) for p in (p_l, p_r, p_t)]
        sc.mesh.add_face(idxs, stone, uvs=[(0.0, 0.0), (3.0, 0.0), (1.5, 0.8)], smooth=False)
    # Sloped slate roof planes on pediment
    for sgn_x in (-1.0, 1.0):
        x_e = ped_cx + sgn_x * (px1 - px0) * 0.5
        add_quad_world(
            sc, (x_e, ped_y0, pz_front - 0.18), (ped_cx, ped_y1, pz_front - 0.18),
            (ped_cx, ped_y1, pz_back), (x_e, ped_y0, pz_back), slate, uv_scale=2.0,
            expected_n=(sgn_x * 0.7, 0.8, -0.3),
        )

    # Actual arch opening on front portal wall: left/right spandrel piers & radial voussoirs
    arch_cx = ped_cx
    arch_r = 1.18
    arch_spring_y = g_pmean + 2.45
    arch_hw = 1.18
    # Front spandrel walls above arch shoulders
    add_wbox(sc, px0 + 0.72, arch_cx - arch_hw, pz_front, pz_front + 0.55, p_base, g_pmean + 0.0, stone, uv_scale=2.5)
    add_wbox(sc, arch_cx + arch_hw, px1 - 0.72, pz_front, pz_front + 0.55, p_base, p_wall_top, stone, uv_scale=2.5)
    # Fill spandrel corners above springline around arch with 7 curved arch/voussoir blocks
    n_vous = 9
    for vi in range(n_vous):
        a0 = math.pi * vi / n_vous
        a1 = math.pi * (vi + 1) / n_vous
        am = 0.5 * (a0 + a1)
        vx = arch_cx - math.cos(am) * (arch_r + 0.26)
        vy = arch_spring_y + math.sin(am) * (arch_r + 0.26)
        # Approximate each voussoir with an oriented box
        yaw_v = -am
        add_oriented_box_world(
            sc, vx, pz_front + 0.28, vy - 0.36, vy + 0.36, yaw_v,
            0.56, 0.56, dark if vi % 2 == 0 else stone, uv_scale=2.0, skip_bottom=False,
        )
    # Corner spandrel fillers between arch shoulders and side piers
    for sx0, sx1 in ((px0 + 0.72, arch_cx - arch_hw - 0.15), (arch_cx + arch_hw + 0.15, px1 - 0.72)):
        if sx1 - sx0 > 0.15:
            add_wbox(sc, sx0, sx1, pz_front, pz_front + 0.55, g_pmean + 1.9, p_wall_top, stone, uv_scale=2.5)
    # Upper arch spandrel wall above crown
    add_wbox(sc, px0 + 0.72, px1 - 0.72, pz_front, pz_front + 0.55, arch_spring_y + arch_r + 0.10, p_wall_top, stone, uv_scale=2.5)
    # Recessed arched double timber door set back inside portal (at pz_front + 0.85, dark wood + metal hinges)
    door_z = pz_front + 0.85
    add_wbox(sc, arch_cx - arch_hw, arch_cx + arch_hw, door_z, door_z + 0.14, p_base, arch_spring_y, "ks091_arch_door", uv_scale=2.0)
    # Semicircular fanlight glass in upper arch at door_z
    n_fan = 6
    for fi in range(n_fan):
        a0 = math.pi * fi / n_fan
        a1 = math.pi * (fi + 1) / n_fan
        p0 = (arch_cx - math.cos(a0) * arch_hw, arch_spring_y + math.sin(a0) * arch_hw, door_z)
        p1 = (arch_cx - math.cos(a1) * arch_hw, arch_spring_y + math.sin(a1) * arch_hw, door_z)
        add_quad_world(sc, p0, p1, (arch_cx, arch_spring_y, door_z), (arch_cx, arch_spring_y, door_z + 0.01),
                       "ks091_glass_dark", uv_scale=2.0, expected_n=(0, 0, -1))
    # Vertical stone center mullion on door + iron door ring handles
    add_wbox(sc, arch_cx - 0.06, arch_cx + 0.06, door_z - 0.12, door_z + 0.02, p_base, arch_spring_y + arch_r, dark, uv_scale=2.0)
    for sx_h in (-0.35, 0.35):
        add_wbox(sc, arch_cx + sx_h - 0.05, arch_cx + sx_h + 0.05, door_z - 0.16, door_z - 0.06,
                 g_pmean + 0.95, g_pmean + 1.35, metal, uv_scale=2.0)
    # Two stone entrance steps leading to portal threshold
    add_wbox(sc, px0 + 0.55, px1 - 0.55, pz_front - 0.75, pz_front + 0.05, p_base, g_pmean + 0.16, stone, uv_scale=3.0, skip_bottom=True)
    add_wbox(sc, px0 + 0.35, px1 - 0.35, pz_front - 1.35, pz_front - 0.70, p_base, g_pmean + 0.06, stone, uv_scale=3.0, skip_bottom=True)
    # Corner buttress piers flanking portal
    for bx0, bx1 in ((px0 - 0.35, px0 + 0.15), (px1 - 0.15, px1 + 0.35)):
        add_wbox(sc, bx0, bx1, pz_front - 0.05, pz_front + 0.55, p_base, g_pmean + 2.25, dark, uv_scale=2.5)

    # Retaining stone terrace wall on downhill south-east side of tower clearing
    add_retaining_wall(sc, [(272.2, -8353.2), (274.0, -8351.2), (278.5, -8350.6), (283.2, -8351.5), (285.4, -8353.8)],
                       mat="ks091_stone", thick=0.65, extra_h=0.75)
    # Trail sign / Naturpark board near trailhead north-west of tower
    add_wbox(sc, 263.5, 265.2, -8366.6, -8366.3, gmin - 0.4, gmean + 1.55, "ks091_fence_timber", uv_scale=2.0)
    sign_key = sc.mat_bank.make_shop_sign_tex("NATURPARK HABICHTSWALD", bg_rgb=(26, 74, 42), fg_rgb=(246, 244, 236))
    add_wbox(sc, 262.8, 265.9, -8366.4, -8366.15, gmean + 1.55, gmean + 2.05, sign_key, uv_scale=2.0)
    # Cycle 4: bronze dedication plaque on the north portal pediment
    add_panel_xz(sc, ped_cx, pz_front - 0.04, ped_y0 + 0.25, ped_y0 + 0.95, 0.0, 2.20, "ShopSign_ks091_plaque")

    add_cbox(sc, "tower_habichtswald", cx, cz - 1.8, 9.2, 14.5, base_y, gmean + 22.4 - base_y,
             [(cx - 4.2, cz - 4.2), (cx + 4.2, cz - 4.2), (cx + 4.2, cz + 4.2), (cx - 4.2, cz + 4.2)])

    # Forest footpath signposts & trail lamp row (clear of asphalt)
    for sx, sz, yaw, code in [(262.0, -8368.0, 0.4, "H"), (350.0, -8520.0, 1.8, "H"), (312.0, -8860.0, 0.9, "H")]:
        if _point_clear(sc, sx, sz, 1.2):
            add_safe_stvo_sign(sc, sx, sz, yaw_deg=yaw, code=code, height=2.2)
    for lpts in [[(596.0, -8408.0), (602.0, -8420.0), (658.0, -8474.0)], [(280.0, -8366.0), (286.0, -8366.0)]]:
        safe = [p for p in lpts if _point_clear(sc, p[0], p[1], 1.2)]
        if len(safe) >= 2:
            sc.add_lamp_row(safe, spacing=30.0, style="de_galv_led", min_dedup_m=14.0, height=6.5)


def add_forest_trees(sc, z_lo, z_hi, tower_xz=(278.6, -8357.2)):
    """Deterministic dense Habichtswald mixed native forest for a z-band (0 GLB tris)."""
    import hashlib
    cx, cz = tower_xz
    sp_grid = 26.5
    species_cycle = ["conifer"] * 45 + ["oak"] * 32 + ["birch"] * 13 + ["linden"] * 10
    cand_trees = []
    row_i = 0
    z_row = -9340.0
    while z_row <= -8258.0:
        x_start = 204.0 + (sp_grid * 0.5 if row_i % 2 else 0.0)
        col_i = 0
        x = x_start
        while x <= 652.0:
            # Deterministic pseudo-random jitter per grid node
            h = int(hashlib.md5(f"ks091:{row_i}:{col_i}".encode()).hexdigest()[:8], 16)
            jx = ((h & 1023) / 1023.0 - 0.5) * 10.0
            jz = (((h >> 10) & 1023) / 1023.0 - 0.5) * 10.0
            px = x + jx
            pz = z_row + jz
            if z_lo <= pz < z_hi and math.hypot(px - cx, pz - cz) >= 21.0:
                # Include ~52% of grid nodes deterministically for natural canopy with 360+ total
                if ((row_i * 7 + col_i * 13 + (h >> 20)) % 2) == 0:
                    if not any(sc.is_asphalt(px + dx, pz + dz) for dx, dz in (
                            (0, 0), (4.8, 0), (-4.8, 0), (0, 4.8), (0, -4.8),
                            (3.2, 3.2), (-3.2, 3.2), (3.2, -3.2), (-3.2, -3.2))):
                        cand_trees.append((px, pz))
            x += sp_grid
            col_i += 1
        z_row += sp_grid * 0.866
        row_i += 1
    forest_trees = []
    for i, (tx, tz) in enumerate(cand_trees):
        sp = species_cycle[(i * 5 + (i // 7)) % len(species_cycle)]
        h2 = int(hashlib.md5(f"ks091s:{i}:{int(tx*3)}:{int(tz*3)}".encode()).hexdigest()[:8], 16)
        u = (h2 & 1023) / 1023.0
        scl = (0.90 + 0.32 * u) if sp != "birch" else (0.85 + 0.22 * u)
        forest_trees.append((tx, tz, sp, scl))
    n_pl = add_trees_safe(sc, forest_trees, min_sep=6.6)
    print(f"[forest] band z[{z_lo},{z_hi}] candidates={len(cand_trees)} placed={n_pl}")
    return n_pl


# ---------------------------------------------------------------------------
# HERO 2 (Zone 2): Hillside School + 15.5m Mansard Apartment Block
# ---------------------------------------------------------------------------
def build_west_daspel_school_hero(sc):
    ensure_mats(sc)
    # 1) Hillside School main building at (782.0, -8680.5), LoD2 h=11.77m
    sx0, sx1, sz0, sz1 = 768.2, 791.0, -8695.5, -8660.2
    if not kbk.rect_hits_asphalt(sc, [(sx0, sz0), (sx1, sz0), (sx1, sz1), (sx0, sz1)]):
        gmin_s, gmean_s, _ = ground_bounds(sc, sx0, sx1, sz0, sz1)
        base_s = gmin_s - 1.5
        school_fp = [(sx0, sz0), (sx1, sz0), (sx1, sz1), (sx0, sz1)]
        bh = sc.add_building(
            school_fp, floors=2, floor_h=3.65, roof="gable",
            roof_mat="ks091_roof_slate", wall_mat="ks091_plaster_warm",
            plinth_h=0.80, mask=False, collider=True, name="schule_habichtswald",
        )
        # Deep recessed 3D window grids on primary south (0) & north (2) faces + compact mullion on E/W
        Ls0 = float(bh.faces["0"]["L"])
        Ls1 = float(bh.faces["1"]["L"])
        if Ls0 >= Ls1:
            prim_k, side_k = ("0", "2"), ("1", "3")
        else:
            prim_k, side_k = ("1", "3"), ("0", "2")
        # Main street-facing face gets deep 3D recessed windows (2 floors x 6 bays)
        bh.add_window_grid(prim_k[0], floors=2, bays=6, style="casement_de", recess=0.11)
        emit_rich_windows(sc, bh, prim_k[1], floors=2, bays=5, frame_mat="WhiteFrameDE")
        for fk in side_k:
            emit_rich_windows(sc, bh, fk, floors=2, bays=3, frame_mat="WhiteFrameDE")
        # Main entrance portal + glazed stairwell bay on east street face
        bh.add_entry_door("E", center_u=8.0, width=1.5, height=2.35, with_canopy=True)
        # Gable attic windows + slate roof dormers/chimneys
        emit_gable_attic_windows(sc, bh, frame_mat="WhiteFrameDE")
        eave_s = float(bh.eave_y)
        rh_s = float(bh.roof_h)
        # 2 roof dormers facing south
        for dx_d in (774.5, 783.5):
            dz_d = -8672.0
            add_wbox(sc, dx_d - 0.9, dx_d + 0.9, dz_d - 1.2, dz_d + 1.1, eave_s + 0.15, eave_s + 1.55,
                     "ks091_awo_stucco", uv_scale=3.0, skip_bottom=True)
            add_wbox(sc, dx_d - 1.05, dx_d + 1.05, dz_d - 1.35, dz_d + 1.25, eave_s + 1.55, eave_s + 1.72,
                     "plinth_dark_de", uv_scale=2.5, skip_bottom=True)
            add_wbox(sc, dx_d - 0.48, dx_d + 0.48, dz_d + 1.08, dz_d + 1.14, eave_s + 0.60, eave_s + 1.25,
                     "ks091_glass_dark", uv_scale=1.8, skip_bottom=True)
        # 2 brick chimneys on school ridge
        for cx_ch in (775.0, 784.0):
            add_wbox(sc, cx_ch - 0.45, cx_ch + 0.45, -8680.0, -8679.1, eave_s + rh_s - 0.8, eave_s + rh_s + 0.95,
                     "brick_red_de", uv_scale=2.5, skip_bottom=True)
            add_wbox(sc, cx_ch - 0.58, cx_ch + 0.58, -8680.15, -8678.95, eave_s + rh_s + 0.95, eave_s + rh_s + 1.09,
                     "ks091_chimney_cap", uv_scale=2.0, skip_bottom=True)
        bh.flush_faces()

        # East stairwell/sports annex wing (clear verified: 791.4..797.0, -8671.2..-8660.2)
        ax0, ax1, az0, az1 = 791.4, 797.0, -8671.2, -8660.2
        if not kbk.rect_hits_asphalt(sc, [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1)]):
            add_fp = [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1)]
            bha = sc.add_building(
                add_fp, floors=2, floor_h=3.3, roof="flat",
                roof_mat="ks091_roof_metal", wall_mat="ks091_plaster_grey",
                plinth_h=0.70, mask=False, collider=True, name="schule_nebenbau",
            )
            emit_rich_windows(sc, bha, "2", floors=2, bays=2, frame_mat="DarkMetalFrameDE", ribbon=True)
            emit_rich_windows(sc, bha, "0", floors=2, bays=2, frame_mat="DarkMetalFrameDE", ribbon=True)
            emit_rich_windows(sc, bha, "1", floors=2, bays=1, frame_mat="DarkMetalFrameDE", ribbon=True)
            bha.flush_faces()
            eave_a = float(bha.eave_y)
            add_wbox(sc, ax0 - 0.15, ax1 + 0.15, az0 - 0.15, az1 + 0.15, eave_a + 0.42, eave_a + 0.62, "ks091_roof_metal", uv_scale=3.0, skip_bottom=True)
            add_cbox(sc, "schule_nebenbau", 0.5 * (ax0 + ax1), 0.5 * (az0 + az1), ax1 - ax0, az1 - az0, base_s, 7.6, add_fp)

        # Paved schoolyard apron + curbs + boundary wall + benches/planters/bollards
        add_wbox(sc, 768.2, 791.2, -8700.4, -8696.0, base_s, gmin_s + 0.14, "ks091_paving_grey", uv_scale=5.0, skip_bottom=True)
        add_clean_curb_strip(sc, [(768.8, -8700.2), (778.0, -8700.2), (790.6, -8700.2)], curb_h=0.10, width=0.18)
        add_retaining_wall(sc, [(792.8, -8695.4), (792.8, -8662.0)], mat="ks091_stone", thick=0.55, extra_h=0.85)
        add_fence(sc, [(768.2, -8700.5), (791.0, -8700.5)], height=1.1, style="metal")
        add_fence(sc, [(767.9, -8700.5), (767.9, -8696.2)], height=1.1, style="metal")

        add_cbox(sc, "schule_habichtswald", 0.5 * (sx0 + sx1), 0.5 * (sz0 + sz1), sx1 - sx0, sz1 - sz0,
                 base_s, gmean_s + 11.8 - base_s, school_fp)

    # 2) Bespoke 15.5m Hillside Mansard Apartment Block at (821.7, -9071.6)
    m_quad = [(813.71, -9080.45), (827.53, -9075.92), (822.09, -9058.89), (811.96, -9060.63)]
    if not kbk.rect_hits_asphalt(sc, m_quad):
        gm_min, gm_mean, _ = ground_bounds(sc, 811.5, 828.0, -9081.0, -9058.0)
        bm_base = gm_min - 1.8
        bhm = sc.add_building(
            m_quad, floors=4, floor_h=2.79, roof="gable",
            roof_mat="ks091_roof_slate", wall_mat="ks091_plaster_cream",
            plinth_h=0.80, mask=False, collider=True, name="daspel_mansard_block",
        )
        # Deep windows on primary face + rich mullioned windows with shutters on others
        Lm0 = float(bhm.faces["0"]["L"])
        Lm1 = float(bhm.faces["1"]["L"])
        prim_m = "0" if Lm0 >= Lm1 else "1"
        bhm.add_window_grid(prim_m, floors=3, bays=4, style="casement_de", recess=0.10)
        emit_rich_windows(sc, bhm, "2" if prim_m == "0" else "0", floors=4, bays=3,
                          frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_burgundy")
        emit_rich_windows(sc, bhm, "1" if prim_m == "0" else "1", floors=4, bays=4,
                          frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_burgundy")
        emit_rich_windows(sc, bhm, "3", floors=4, bays=4,
                          frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_burgundy")
        # South balcony stack via mapkit add_balcony_stack on face "0" or "3"
        bhm.add_balcony_stack("3", bay_indices=[1], floors=[1, 2], depth=1.15, style="metal_railing", parapet_h=1.04, flowers="lush")
        emit_gable_attic_windows(sc, bhm, frame_mat="WhiteFrameDE")
        eave_m = float(bhm.eave_y)
        rh_m = float(bhm.roof_h)
        add_roofscape(sc, bhm, {"height_m": 15.5}, 402, 180.0)
        # Stone hillside retaining terrace on downhill east side
        add_retaining_wall(sc, [(829.0, -9076.0), (828.2, -9064.0)], mat="ks091_stone", thick=0.60, extra_h=0.95)
        bhm.flush_faces()
        add_cbox(sc, "daspel_mansard_block", 820.0, -9070.5, 16.5, 21.5, bm_base, gm_mean + 15.5 - bm_base, m_quad)


# ---------------------------------------------------------------------------
# HERO 3 (Zone 4): AWO-Altenzentrum Sängelsrain Campus + 15.35m Care Tower
# ---------------------------------------------------------------------------
def build_awo_hero(sc):
    ensure_mats(sc)
    # 1) 15.35m AWO West Care Tower (912.0..933.8, -8690.0..-8656.4)
    x0, x1, z0, z1 = 912.0, 933.8, -8690.0, -8656.4
    awo_sign_key = sc.mat_bank.make_shop_sign_tex("AWO ALTENZENTRUM", bg_rgb=(24, 86, 68), fg_rgb=(248, 246, 240))
    awo_tower_sign = sc.mat_bank.make_shop_sign_tex("AWO PFLEGE", bg_rgb=(24, 86, 68), fg_rgb=(248, 246, 240))
    if not kbk.rect_hits_asphalt(sc, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]):
        gmin, gmean, _ = ground_bounds(sc, x0, x1, z0, z1)
        base_y = gmin - 1.5
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bh = sc.add_building(
            fp, floors=4, floor_h=2.75, roof="gable",
            roof_mat="ks091_roof_slate", wall_mat="ks091_awo_stucco",
            plinth_h=0.75, mask=False, collider=True, name="awo_west_tower",
        )
        # Glazed stairwell bay on west street face + rich facade windows (low-tri budget-safe)
        bh.add_stairwell_bay("W", center_u=None, width=2.4, top="semicircular_arch", grid=(3, 8))
        emit_rich_windows(sc, bh, "W", floors=4, bays=4, frame_mat="WhiteFrameDE", mullions=True, with_sill=True)
        emit_rich_windows(sc, bh, "S", floors=4, bays=6, frame_mat="WhiteFrameDE", mullions=True, with_sill=True,
                          skip_floors={1, 2, 3})
        emit_rich_windows(sc, bh, "S", floors=3, bays=6, frame_mat="WhiteFrameDE", mullions=False, with_sill=True,
                          skip_bay={1: 1, 2: 1, 3: 1})
        emit_rich_windows(sc, bh, "N", floors=4, bays=5, frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_green", mullions=True, with_sill=True)
        emit_rich_windows(sc, bh, "E", floors=4, bays=5, frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_green", mullions=True, with_sill=True)
        # South balcony stack (lightweight 3D terraces at bays 1,3,5 on floors 1-3, replacing window slots)
        for fl in range(1, 4):
            fy = float(bh.plinth_top_y) + fl * 2.75
            for b_idx in (1, 3, 5):
                uc = min(0.85, float(bh.faces["S"]["L"]) * 0.10) + (b_idx + 0.5) * (
                    (float(bh.faces["S"]["L"]) - 2.0 * min(0.85, float(bh.faces["S"]["L"]) * 0.10)) / 6.0)
                add_projected_balcony(sc, bh, "S", uc, fy, width=1.55, depth=1.10)
        emit_gable_attic_windows(sc, bh, frame_mat="WhiteFrameDE")
        bh.flush_faces()

        eave_y = float(bh.eave_y)
        rh_t = float(bh.roof_h)
        # 3 Mansard roof dormers along east & west slopes + rooftop stair head
        for dz_d in (-8685.0, -8673.5, -8662.5):
            # West slope dormer
            add_wbox(sc, x0 - 0.55, x0 + 0.9, dz_d - 1.0, dz_d + 1.0, eave_y + 0.25, eave_y + 1.65,
                     "ks091_awo_stucco", uv_scale=3.0, skip_bottom=True)
            add_wbox(sc, x0 - 0.72, x0 + 1.0, dz_d - 1.15, dz_d + 1.15, eave_y + 1.65, eave_y + 1.82,
                     "plinth_dark_de", uv_scale=2.5, skip_bottom=True)
            add_wbox(sc, x0 - 0.62, x0 - 0.55, dz_d - 0.48, dz_d + 0.48, eave_y + 0.65, eave_y + 1.32,
                     "ks091_glass_dark", uv_scale=1.8, skip_bottom=True)
        add_wbox(sc, 918.0, 928.0, -8678.5, -8668.0, eave_y + rh_t * 0.45, eave_y + rh_t + 0.65, "ks091_awo_trim", uv_scale=3.0, skip_bottom=True)
        add_wbox(sc, 920.2, 925.8, -8676.2, -8670.4, eave_y + rh_t + 0.60, eave_y + rh_t + 1.35, "ks091_roof_metal", uv_scale=3.0, skip_bottom=True)
        # Deep projecting entrance canopy on north/east corner with AWO PFLEGE sign
        add_wbox(sc, 921.0, 929.0, -8655.6, -8652.2, gmean + 3.85, gmean + 4.25, "ks091_canopy_metal", uv_scale=3.0, skip_bottom=True)
        add_wbox(sc, 921.2, 921.6, -8653.0, -8652.6, gmin - 0.8, gmean + 3.85, "ks091_canopy_metal", uv_scale=2.5)
        add_wbox(sc, 928.4, 928.8, -8653.0, -8652.6, gmin - 0.8, gmean + 3.85, "ks091_canopy_metal", uv_scale=2.5)
        add_wbox(sc, 922.2, 927.8, -8652.75, -8652.62, gmean + 3.88, gmean + 4.20, awo_tower_sign, uv_scale=1.0, skip_bottom=True)
        add_cbox(sc, "awo_west_tower", 0.5 * (x0 + x1), 0.5 * (z0 + z1), x1 - x0, z1 - z0, base_y, gmean + 15.35 - base_y, fp)

    # 2) AWO-Altenzentrum Sängelsrain main campus (north bar + east wing + south-west activity link)
    # 2a) North main bar: 939.0..993.2, -8681.0..-8655.8 (3 floors, h=10.65m, clay hip/gable)
    nx0, nx1, nz0, nz1 = 939.0, 993.2, -8681.0, -8655.8
    if not kbk.rect_hits_asphalt(sc, [(nx0, nz0), (nx1, nz0), (nx1, nz1), (nx0, nz1)]):
        gmin_n, gmean_n, _ = ground_bounds(sc, nx0, nx1, nz0, nz1)
        base_n = gmin_n - 1.5
        nfp = [(nx0, nz0), (nx1, nz0), (nx1, nz1), (nx0, nz1)]
        bhn = sc.add_building(
            nfp, floors=3, floor_h=3.15, roof="gable",
            roof_mat="ks091_roof_clay", wall_mat="ks091_awo_stucco",
            plinth_h=0.75, mask=False, collider=True, name="awo_main_bar",
        )
        # Central glazed stairwell / wintergarden bay + rich compact window grids on south & north faces
        bhn.add_stairwell_bay("S", center_u=27.0, width=3.0, top="semicircular_arch", grid=(3, 9))
        emit_rich_windows(sc, bhn, "S", floors=3, bays=12, frame_mat="WhiteFrameDE", mullions=True, with_sill=True)
        emit_rich_windows(sc, bhn, "N", floors=3, bays=12, frame_mat="WhiteFrameDE", mullions=False, with_sill=True)
        emit_rich_windows(sc, bhn, "E", floors=3, bays=5, frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_green", mullions=True, with_sill=True)
        emit_rich_windows(sc, bhn, "W", floors=3, bays=5, frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_green", mullions=True, with_sill=True)
        bhn.flush_faces()
        eave_n = float(bhn.eave_y)
        rh_n = float(bhn.roof_h)
        # Roof lanterns / dormers along ridge + brick chimneys
        for rx in (945.0, 953.0, 965.0, 974.0, 983.0):
            add_wbox(sc, rx - 1.5, rx + 1.5, -8671.2, -8669.2, eave_n + rh_n * 0.52, eave_n + rh_n + 0.42, "ks091_awo_trim", uv_scale=3.0, skip_bottom=True)
            add_wbox(sc, rx - 1.15, rx + 1.15, -8670.95, -8669.45, eave_n + rh_n + 0.40, eave_n + rh_n + 0.62, "ks091_glass_dark", uv_scale=2.0, skip_bottom=True)
        for cx_ch in (949.0, 978.0, 989.0):
            add_wbox(sc, cx_ch - 0.45, cx_ch + 0.45, -8669.6, -8668.8, eave_n + rh_n * 0.55, eave_n + rh_n + 0.85, "brick_red_de", uv_scale=2.5, skip_bottom=True)
        # Deep south entrance canopy + glazed vestibule doors + AWO ALTENZENTRUM sign
        add_wbox(sc, 945.5, 960.5, nz1, nz1 + 3.4, gmean_n + 3.95, gmean_n + 4.35, "ks091_canopy_metal", uv_scale=3.0, skip_bottom=True)
        for cpx in (946.4, 959.6):
            add_wcyl(sc, cpx, nz1 + 3.15, gmin_n - 1.2, gmean_n + 3.95, 0.14, "ks091_canopy_metal", segs=10)
        # Glass entrance vestibule + PIL sign band
        add_wbox(sc, 947.5, 958.5, nz1, nz1 + 0.45, gmean_n + 0.15, gmean_n + 2.65, "ks091_glass_dark", uv_scale=2.2, skip_bottom=True)
        add_wbox(sc, 948.0, 958.0, nz1 + 3.18, nz1 + 3.32, gmean_n + 3.92, gmean_n + 4.28, awo_sign_key, uv_scale=1.0, skip_bottom=True)
        # Paved entrance apron + curbs
        add_wbox(sc, 944.5, 962.0, nz1, nz1 + 4.2, base_n, gmin_n + 0.14, "ks091_paving_grey", uv_scale=4.5, skip_bottom=True)
        add_clean_curb_strip(sc, [(945.0, nz1 + 4.25), (953.0, nz1 + 4.25), (961.5, nz1 + 4.25)], curb_h=0.10, width=0.18)
        add_cbox(sc, "awo_main_bar", 0.5 * (nx0 + nx1), 0.5 * (nz0 + nz1), nx1 - nx0, nz1 - nz0, base_n, gmean_n + 10.65 - base_n, nfp)

    # 2b) East wing: 966.5..993.2, -8694.0..-8681.0 (2 floors, clay gable, clear verified!)
    ex0, ex1, ez0, ez1 = 966.5, 993.2, -8694.0, -8681.0
    if not kbk.rect_hits_asphalt(sc, [(ex0, ez0), (ex1, ez0), (ex1, ez1), (ex0, ez1)]):
        gmin_e, gmean_e, _ = ground_bounds(sc, ex0, ex1, ez0, ez1)
        base_e = gmin_e - 1.5
        efp = [(ex0, ez0), (ex1, ez0), (ex1, ez1), (ex0, ez1)]
        bhe = sc.add_building(
            efp, floors=2, floor_h=3.2, roof="gable",
            roof_mat="ks091_roof_clay", wall_mat="ks091_awo_stucco",
            plinth_h=0.75, mask=False, collider=True, name="awo_east_wing",
        )
        emit_rich_windows(sc, bhe, "E", floors=2, bays=4, frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_green")
        emit_rich_windows(sc, bhe, "S", floors=2, bays=6, frame_mat="WhiteFrameDE")
        emit_rich_windows(sc, bhe, "N", floors=2, bays=6, frame_mat="WhiteFrameDE")
        bhe.add_window_grid("W", floors=2, bays=3, style="casement_de", recess=0.10)
        emit_gable_attic_windows(sc, bhe, frame_mat="WhiteFrameDE")
        bhe.flush_faces()
        add_roofscape(sc, bhe, {"height_m": 10.65}, 420, 260.0)
        add_cbox(sc, "awo_east_wing", 0.5 * (ex0 + ex1), 0.5 * (ez0 + ez1), ex1 - ex0, ez1 - ez0, base_e, gmean_e + 10.65 - base_e, efp)

    # 2c) South-west activity/chapel link: 939.2..966.3, -8702.0..-8688.0 (2 floors, clay gable)
    swx0, swx1, swz0, swz1 = 939.2, 966.3, -8702.0, -8688.0
    if not kbk.rect_hits_asphalt(sc, [(swx0, swz0), (swx1, swz0), (swx1, swz1), (swx0, swz1)]):
        gmin_w, gmean_w, _ = ground_bounds(sc, swx0, swx1, swz0, swz1)
        base_w = gmin_w - 1.5
        wfp = [(swx0, swz0), (swx1, swz0), (swx1, swz1), (swx0, swz1)]
        bhw = sc.add_building(
            wfp, floors=2, floor_h=3.2, roof="gable",
            roof_mat="ks091_roof_clay", wall_mat="ks091_awo_stucco",
            plinth_h=0.75, mask=False, collider=True, name="awo_activity_wing",
        )
        emit_rich_windows(sc, bhw, "S", floors=2, bays=5, frame_mat="WhiteFrameDE", shutter_mat="ks091_shutter_green")
        emit_rich_windows(sc, bhw, "N", floors=2, bays=5, frame_mat="WhiteFrameDE")
        emit_rich_windows(sc, bhw, "W", floors=2, bays=3, frame_mat="WhiteFrameDE")
        emit_rich_windows(sc, bhw, "E", floors=2, bays=3, frame_mat="WhiteFrameDE")
        bhw.add_entry_door("W", center_u=None, width=1.25, height=2.3, with_canopy=True)
        emit_gable_attic_windows(sc, bhw, frame_mat="WhiteFrameDE")
        bhw.flush_faces()
        add_roofscape(sc, bhw, {"height_m": 10.65}, 421, 300.0)
        # South activity terrace paving
        add_wbox(sc, 942.0, 963.0, swz1 + 0.2, swz1 + 3.6, base_w, gmin_w + 0.14, "ks091_paving_grey", uv_scale=4.5, skip_bottom=True)
        add_cbox(sc, "awo_activity_wing", 0.5 * (swx0 + swx1), 0.5 * (swz0 + swz1), swx1 - swx0, swz1 - swz0, base_w, gmean_w + 10.65 - base_w, wfp)

    # Parking bays & dropoff aprons around AWO (clear probes verified)
    try:
        # North staff parking: p0->p1 westward so right normal points north (-Z)
        sc.add_parking_bay([(990.0, -8654.4), (942.0, -8654.4)], bays=8, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=4.6)
    except Exception as exc:
        print("  [warn] AWO north parking skipped:", exc)
    try:
        # South dropoff lay-by eastward -> extends south
        sc.add_parking_bay([(941.0, -8681.6), (964.0, -8681.6)], bays=4, angle_deg=0, surface="cobble_cool_de", with_cars=False, depth=4.2)
    except Exception as exc:
        print("  [warn] AWO south dropoff skipped:", exc)
        # West garden wall / fence
    add_retaining_wall(sc, [(908.8, -8689.5), (908.8, -8658.0)], mat="ks091_stone", thick=0.50, extra_h=0.65)
    add_fence(sc, [(940.0, -8654.2), (990.0, -8654.2)], height=1.0, style="metal")
    add_clean_curb_strip(sc, [(910.2, -8658.5), (910.2, -8689.0)], curb_h=0.11, width=0.18)


# ---------------------------------------------------------------------------
# HERO 4 (Zone 5): 16.55m Daspel Apartment Block
# ---------------------------------------------------------------------------
def build_daspel_hero(sc):
    ensure_mats(sc)
    d_quad = [(1080.61, -9328.25), (1081.6, -9342.14), (1100.22, -9340.82), (1099.23, -9326.92)]
    if kbk.rect_hits_asphalt(sc, d_quad):
        return
    gmin, gmean, _ = ground_bounds(sc, 1080.5, 1100.5, -9342.5, -9326.5)
    base_y = gmin - 1.8
    bh = sc.add_building(
        d_quad, floors=4, floor_h=3.05, roof="gable",
        roof_mat="ks091_roof_clay", wall_mat="ks091_plaster_cream",
        plinth_h=0.90, mask=False, collider=True, name="daspel_apartments",
    )
    # Rich facade windows on all 4 sides + lightweight 3D balconies on west & south faces
    emit_rich_windows(sc, bh, "W", floors=4, bays=4, frame_mat="WhiteFrameDE", mullions=True, with_sill=True,
                      skip_bay={1: 0, 2: 0, 3: 0})
    emit_rich_windows(sc, bh, "S", floors=4, bays=4, frame_mat="WhiteFrameDE", mullions=True, with_sill=True)
    emit_rich_windows(sc, bh, "N", floors=4, bays=4, frame_mat="WhiteFrameDE")
    emit_rich_windows(sc, bh, "E", floors=4, bays=4, frame_mat="WhiteFrameDE")
    for fl in range(1, 4):
        fy = float(bh.plinth_top_y) + fl * 3.05
        add_projected_balcony(sc, bh, "W", 0.10 * float(bh.faces["W"]["L"]) + 0.5 * 0.8 * float(bh.faces["W"]["L"]) / 4.0, fy, width=1.55, depth=1.15)
    bh.add_entry_door("S", center_u=None, width=1.25, height=2.3, with_canopy=True)
    emit_gable_attic_windows(sc, bh, frame_mat="WhiteFrameDE")
    bh.flush_faces()
    eave_d = float(bh.eave_y)
    # Hillside retaining plinth / garage base on downhill east side
    add_wbox(sc, 1100.1, 1104.2, -9340.6, -9328.6, base_y, gmin + 2.65, "ks091_stone", uv_scale=4.0)
    add_wbox(sc, 1104.2, 1104.32, -9337.6, -9331.0, gmin + 0.15, gmin + 2.25, "DarkMetalFrameDE", uv_scale=2.5, skip_bottom=True)
    # Paved garage apron pad + clean curb
    add_wbox(sc, 1104.4, 1110.2, -9339.8, -9329.0, base_y, gmin + 0.12, "ks091_paving_grey", uv_scale=4.0, skip_bottom=True)
    add_clean_curb_strip(sc, [(1109.8, -9339.5), (1104.8, -9339.5), (1104.8, -9329.2)], curb_h=0.10, width=0.16)
    add_roofscape(sc, bh, {"height_m": 16.55}, 508, 260.0)
    # 2 additional dormers on roof slope
    rh_d = float(bh.roof_h)
    for dz_d in (-9337.8, -9332.4):
        add_wbox(sc, 1086.5, 1094.5, dz_d - 0.9, dz_d + 0.9, eave_d + 0.55, eave_d + 1.65, "plinth_dark_de", uv_scale=3.0, skip_bottom=True)
        add_wbox(sc, 1087.2, 1093.8, dz_d + 0.86, dz_d + 0.92, eave_d + 0.80, eave_d + 1.42, "ks091_glass_dark", uv_scale=1.8, skip_bottom=True)
    add_cbox(sc, "daspel_apartments", 1090.4, -9334.5, 19.5, 15.2, base_y, gmean + 16.55 - base_y, d_quad)


def build_central_south_hero(sc, include_daspel=False):
    if include_daspel:
        build_daspel_hero(sc)
    ensure_mats(sc)
    # 15.19m Hillside Apartment Block at (945.2, -9289.4) in Zone 4
    a_quad = [(931.43, -9299.26), (945.11, -9298.87), (944.57, -9280.42), (930.89, -9280.81)]
    if not kbk.rect_hits_asphalt(sc, a_quad):
        gmin, gmean, _ = ground_bounds(sc, 931.0, 945.5, -9299.5, -9280.0)
        base_y = gmin - 1.8
        bh = sc.add_building(
            a_quad, floors=4, floor_h=2.71, roof="gable",
            roof_mat="ks091_roof_clay", wall_mat="ks091_plaster_warm",
            plinth_h=0.80, mask=False, collider=True, name="sonnenhang_apartments_15m",
        )
        emit_rich_windows(sc, bh, "E", floors=4, bays=3, frame_mat="WhiteFrameDE", mullions=True, with_sill=True)
        emit_rich_windows(sc, bh, "W", floors=4, bays=4, frame_mat="WhiteFrameDE", mullions=True, with_sill=True,
                          skip_bay={1: 1, 2: 1})
        emit_rich_windows(sc, bh, "S", floors=4, bays=4, frame_mat="WhiteFrameDE")
        emit_rich_windows(sc, bh, "N", floors=4, bays=4, frame_mat="WhiteFrameDE")
        for fl in range(1, 3):
            fy = float(bh.plinth_top_y) + fl * 2.71
            uc = 0.10 * float(bh.faces["W"]["L"]) + 1.5 * 0.8 * float(bh.faces["W"]["L"]) / 4.0
            add_projected_balcony(sc, bh, "W", uc, fy, width=1.55, depth=1.12)
        bh.add_entry_door("E", center_u=None, width=1.15, height=2.25, with_canopy=True)
        emit_gable_attic_windows(sc, bh, frame_mat="WhiteFrameDE")
        bh.flush_faces()
        add_roofscape(sc, bh, {"height_m": 15.19}, 525, 252.0)
        add_retaining_wall(sc, [(946.0, -9298.5), (946.0, -9282.0)], mat="ks091_stone", thick=0.55, extra_h=0.80)
        add_cbox(sc, "sonnenhang_apartments_15m", 938.0, -9289.8, 15.0, 19.2, base_y, gmean + 15.19 - base_y, a_quad)


# ---------------------------------------------------------------------------
# HERO 5 (Zone 6): Harleshausen Clinic / Hospital Campus
# ---------------------------------------------------------------------------
def build_east_clinic_hero(sc):
    ensure_mats(sc)
    notauf_sign = sc.mat_bank.make_shop_sign_tex("NOTAUFNAHME", bg_rgb=(168, 22, 24), fg_rgb=(252, 250, 246))
    klinik_sign = sc.mat_bank.make_shop_sign_tex("KLINIK HARLESHAUSEN", bg_rgb=(28, 72, 84), fg_rgb=(248, 248, 246))

    # 1) Main stepped flat-roofed clinic wings (all asphalt-clear verified)
    wings = [
        # (x0, x1, z0, z1, floors, floor_h, wall_mat, stair_face, deep_faces, ribbon_faces)
        (1394.5, 1452.0, -8728.0, -8694.5, 3, 3.15, "ks091_clinic_cladding", "W", ("S", "N"), ("E",)),
        (1452.0, 1498.0, -8726.5, -8668.0, 3, 3.15, "ks091_clinic_cladding", "E", ("N", "S"), ("W",)),
        (1404.0, 1434.0, -8694.5, -8668.0, 3, 3.15, "ks091_clinic_cladding", None, ("N", "S"), ("E", "W")),
    ]
    for wi, (wx0, wx1, wz0, wz1, fl, fh, wmat, st_face, deep_f, rib_f) in enumerate(wings):
        if kbk.rect_hits_asphalt(sc, [(wx0, wz0), (wx1, wz0), (wx1, wz1), (wx0, wz1)]):
            continue
        gmin, gmean, _ = ground_bounds(sc, wx0, wx1, wz0, wz1)
        base_y = gmin - 1.8
        fp = [(wx0, wz0), (wx1, wz0), (wx1, wz1), (wx0, wz1)]
        bh = sc.add_building(
            fp, floors=fl, floor_h=fh, roof="flat",
            roof_mat="ks091_roof_metal", wall_mat=wmat, plinth_h=0.80,
            mask=False, collider=True, name=f"klinik_harleshausen_wing{wi}",
        )
        if st_face is not None:
            bh.add_stairwell_bay(st_face, width=2.8, top="semicircular_arch", grid=(3, 9))
        for fk in deep_f:
            Lf = float(bh.faces[fk]["L"])
            nb = max(3, min(8, int(round(Lf / 3.8))))
            emit_rich_windows(sc, bh, fk, floors=3, bays=nb, frame_mat="DarkMetalFrameDE", ribbon=True, with_sill=False)
        for fk in rib_f:
            Lf = float(bh.faces[fk]["L"])
            nb = max(2, min(7, int(round(Lf / 4.0))))
            emit_rich_windows(sc, bh, fk, floors=3, bays=nb, frame_mat="DarkMetalFrameDE", ribbon=True, with_sill=False)
        bh.flush_faces()
        eave_c = float(bh.eave_y)
        # Accent teal parapet fascia band + metal parapet coping
        add_wbox(sc, wx0 - 0.22, wx1 + 0.22, wz0 - 0.22, wz1 + 0.22, eave_c - 0.95, eave_c - 0.18, "ks091_clinic_accent", uv_scale=4.0)
        add_wbox(sc, wx0 + 0.12, wx1 - 0.12, wz0 + 0.12, wz1 - 0.12, eave_c - 0.12, eave_c + 0.42, "ks091_roof_metal", uv_scale=5.0, skip_bottom=True)
        # Rooftop AHUs + solar panel arrays embedded into flat roof deck
        n_hvac = max(2, int((wx1 - wx0) / 13.0))
        for k in range(n_hvac):
            hx = wx0 + (k + 0.5) * (wx1 - wx0) / n_hvac
            hz = 0.5 * (wz0 + wz1)
            add_wbox(sc, hx - 1.7, hx + 1.7, hz - 1.3, hz + 1.3, eave_c - 0.05, eave_c + 0.88, "ks091_canopy_metal", uv_scale=3.0, skip_bottom=True)
            add_wbox(sc, hx - 2.2, hx + 2.2, hz - 1.8, hz + 1.8, eave_c + 0.86, eave_c + 1.04, "ks091_solar_panel", uv_scale=2.0, skip_bottom=True)
        add_cbox(sc, f"klinik_wing_{wi}", 0.5 * (wx0 + wx1), 0.5 * (wz0 + wz1), wx1 - wx0, wz1 - wz0, base_y, fl * fh + 1.8, fp)

    # 2) North clinic annex at (1436..1464, -8684.5..-8652.0), h=10.65m, hip slate roof
    ax0, ax1, az0, az1 = 1436.0, 1464.0, -8684.5, -8652.0
    if not kbk.rect_hits_asphalt(sc, [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1)]):
        gmin2, gmean2, _ = ground_bounds(sc, ax0, ax1, az0, az1)
        base2 = gmin2 - 1.8
        annex_fp = [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1)]
        bh2 = sc.add_building(
            annex_fp, floors=3, floor_h=3.15, roof="hip",
            roof_mat="ks091_roof_slate", wall_mat="ks091_plaster_cream",
            plinth_h=0.80, mask=False, collider=True, name="klinik_annex_north",
        )
        bh2.add_stairwell_bay("W", width=2.5, top="semicircular_arch", grid=(3, 9))
        emit_rich_windows(sc, bh2, "N", floors=3, bays=5, frame_mat="WhiteFrameDE", mullions=True, with_sill=True)
        emit_rich_windows(sc, bh2, "E", floors=3, bays=5, frame_mat="WhiteFrameDE", mullions=True, with_sill=True)
        emit_rich_windows(sc, bh2, "S", floors=3, bays=3, frame_mat="WhiteFrameDE")
        emit_rich_windows(sc, bh2, "W", floors=3, bays=3, frame_mat="WhiteFrameDE")
        bh2.add_entry_door("N", center_u=None, width=1.45, height=2.35, with_canopy=True)
        bh2.flush_faces()
        eave2 = float(bh2.eave_y)
        add_roofscape(sc, bh2, {"height_m": 10.65}, 631, 350.0)
        add_wbox(sc, ax0 + 5.0, ax1 - 5.0, az0 + 6.0, az1 - 6.0, eave2 + 0.60, eave2 + 1.25, "ks091_canopy_metal", uv_scale=3.0, skip_bottom=True)
        add_cbox(sc, "klinik_annex_north", 0.5 * (ax0 + ax1), 0.5 * (az0 + az1), ax1 - ax0, az1 - az0, base2, gmean2 + 10.65 - base2, annex_fp)

    # 3) Ambulance porte-cochere + main entrance signage (x 1414..1442, z -8667.2..-8662.0)
    gmin_e, gmean_e, _ = ground_bounds(sc, 1412.0, 1444.0, -8668.0, -8659.0)
    add_wbox(sc, 1413.0, 1443.0, -8667.2, -8661.8, gmean_e + 4.15, gmean_e + 4.65, "ks091_canopy_metal", uv_scale=3.0, skip_bottom=True)
    add_wbox(sc, 1412.4, 1443.6, -8667.4, -8661.6, gmean_e + 4.65, gmean_e + 4.82, "ks091_clinic_accent", uv_scale=3.0, skip_bottom=True)
    for px, pz in ((1414.0, -8662.6), (1428.0, -8662.6), (1442.0, -8662.6), (1428.0, -8666.4)):
        add_wcyl(sc, px, pz, gmin_e - 1.3, gmean_e + 4.16, 0.22, "ks091_canopy_metal", segs=12)
    # Red ambulance fascia sign + clinic name band
    add_wbox(sc, 1416.5, 1439.5, -8661.75, -8661.62, gmean_e + 4.72, gmean_e + 4.96, klinik_sign, uv_scale=1.0, skip_bottom=True)
    add_wbox(sc, 1421.0, 1435.0, -8662.62, -8662.50, gmean_e + 4.20, gmean_e + 4.56, notauf_sign, uv_scale=1.0, skip_bottom=True)
    add_wbox(sc, 1411.5, 1444.5, -8672.2, -8661.2, gmin_e - 1.3, gmean_e + 0.14, "ks091_paving_grey", uv_scale=5.0, skip_bottom=True)
    add_clean_curb_strip(sc, [(1412.0, -8661.5), (1428.0, -8661.5), (1444.0, -8661.5)], curb_h=0.10, width=0.18)

    # 4) Staff parking bays south of main wing (verified clear)
    try:
        sc.add_parking_bay([(1398.0, -8731.2), (1450.0, -8731.2)], bays=9, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=4.8)
    except Exception as exc:
        print("  [warn] clinic south parking skipped:", exc)
    # Western hillside retaining wall (steep -22% slope!) + south terrace wall + fences
    add_retaining_wall(sc, [(1391.2, -8728.5), (1391.2, -8695.0)], mat="ks091_stone", thick=0.65, extra_h=1.15)
    add_fence(sc, [(1397.0, -8735.2), (1452.0, -8735.2)], height=1.05, style="metal")
    add_fence(sc, [(1388.5, -8727.0), (1388.5, -8696.0)], height=1.05, style="metal")


# ---------------------------------------------------------------------------
# Green, streetscape, transit & furniture helpers
# ---------------------------------------------------------------------------
def add_zone_furniture_and_greenery(
    sc, zone_name, zbbox, tree_pts, lamp_rows, hedge_segs, sign_pts, fence_segs,
    ret_walls, curb_strips, zebra_specs, stops, furniture_pts, seed=91,
):
    x0, x1, z0, z1 = zbbox
    # Native trees (keep strictly inside zone bbox)
    tree_pts = [t for t in tree_pts if x0 + 2.0 < t[0] < x1 - 2.0 and z0 + 2.0 < t[1] < z1 - 2.0]
    n_t = add_trees_safe(sc, tree_pts, min_sep=6.6)
    # Lamps
    for pts in lamp_rows:
        safe = [p for p in pts if x0 + 2 < p[0] < x1 - 2 and z0 + 2 < p[1] < z1 - 2 and _point_clear(sc, p[0], p[1], 1.25)]
        if len(safe) >= 2 and _row_clear(sc, safe, spacing=30.0, r=1.2):
            sc.add_lamp_row(safe, spacing=30.0, style="de_galv_led", min_dedup_m=13.0, height=8.2)
    # Keep hedges short & selective to protect per-GLB vertex budget
    for hi, pts in enumerate(hedge_segs):
        if all(x0 + 2 < px < x1 - 2 and z0 + 2 < pz < z1 - 2 for px, pz in pts):
            # Truncate each hedge segment to <= 8m for ~950 verts
            p0, p1 = pts[0], pts[-1]
            Lh = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if Lh > 9.0:
                t = 9.0 / Lh
                pts = [p0, (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)]
            add_hedge_safe(sc, pts, height=1.25, width=0.85, style="privet_trimmed", seed=seed + hi * 7)
    # StVO signs
    for px, pz, yaw, code in sign_pts:
        if x0 + 2 < px < x1 - 2 and z0 + 2 < pz < z1 - 2 and _point_clear(sc, px, pz, 1.0):
            add_safe_stvo_sign(sc, px, pz, yaw_deg=yaw, code=code, height=2.2)
    # Fences
    for pts in fence_segs:
        if all(x0 + 1.5 < px < x1 - 1.5 and z0 + 1.5 < pz < z1 - 1.5 for px, pz in pts):
            if _hedge_clear(sc, pts, r=0.35):
                add_fence(sc, pts, height=1.10, style="metal")
    # Retaining walls
    for pts in ret_walls:
        if all(x0 + 1.5 < px < x1 - 1.5 and z0 + 1.5 < pz < z1 - 1.5 for px, pz in pts):
            if _hedge_clear(sc, pts, r=0.6):
                add_retaining_wall(sc, pts, mat="ks091_stone", thick=0.55, extra_h=0.72)
    # Clean curb strips on verified smooth gently graded lines
    for pts in curb_strips:
        if all(x0 + 1.5 < px < x1 - 1.5 and z0 + 1.5 < pz < z1 - 1.5 for px, pz in pts):
            if _hedge_clear(sc, pts, r=0.35):
                add_clean_curb_strip(sc, pts, curb_h=0.12, width=0.18)
    # Zebra crossings (3- or 4-tuple with skip_center)
    for zs in zebra_specs:
        if len(zs) == 4:
            p0, p1, w, sk = zs
            add_zebra_crossing(sc, p0, p1, width=w, skip_center=sk)
        else:
            p0, p1, w = zs
            add_zebra_crossing(sc, p0, p1, width=w)
    # NVV stop pylons & shelters
    for px, pz, yaw, kind in stops:
        if not (x0 + 2 < px < x1 - 2 and z0 + 2 < pz < z1 - 2):
            continue
        if kind == "pylon":
            if _point_clear(sc, px, pz, 1.45):
                furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=yaw)
        elif kind == "shelter":
            # Exact 5.3 x 1.65 footprint clearance check (props yaw convention, degrees)
            yr = math.radians(float(yaw))
            cr, sr = math.cos(yr), math.sin(yr)
            ok_s = True
            for lx in (-2.65, -1.3, 0.0, 1.3, 2.65):
                for ly in (-0.83, 0.0, 0.83):
                    wx = px + lx * cr - ly * sr
                    wz = pz - (lx * sr + ly * cr)
                    if sc.is_asphalt(wx, wz):
                        ok_s = False
            if ok_s:
                sc.add_bus_shelter((px, pz), yaw=yaw, bays=2, style="de_glass_dark")
    # Street furniture
    for fx, fz, yaw, kind in furniture_pts:
        if not (x0 + 2 < fx < x1 - 2 and z0 + 2 < fz < z1 - 2):
            continue
        if kind in ("recycle_light", "bike_rack"):
            try:
                if not _point_clear(sc, fx, fz, 0.55):
                    print(f"  [{zone_name}] {kind} skipped clearance at ({fx},{fz})")
                    continue
                if kind == "recycle_light":
                    ok_r = add_light_recycling_bay(sc, fx, fz, yaw_deg=yaw, seed=seed)
                    print(f"  [{zone_name}] recycle_light ({fx},{fz}) -> {ok_r}")
                else:
                    ok_b = add_bike_rack(sc, fx, fz, yaw_deg=yaw)
                    print(f"  [{zone_name}] bike_rack ({fx},{fz}) -> {ok_b}")
            except Exception as exc:
                print(f"  [warn] furniture {kind} skipped at ({fx},{fz}): {exc}")
            continue
        if kind == "cross_bollard":
            if _point_clear(sc, fx, fz, 0.40):
                try:
                    furniture_de.add_stvo_bollard(sc, (fx, fz), yaw=yaw, style="drop_post", height=0.92, add_collider=False)
                except Exception as exc:
                    print(f"  [warn] cross_bollard skipped at ({fx},{fz}): {exc}")
            continue
        if not _point_clear(sc, fx, fz, 1.0):
            continue
        try:
            if kind == "bench":
                furniture_de.add_german_park_bench(sc, (fx, fz), yaw=yaw, length=1.8)
            elif kind == "planter":
                furniture_de.add_hex_concrete_planter(sc, (fx, fz), yaw=yaw, with_shrub=True)
            elif kind == "bollard":
                furniture_de.add_stvo_bollard(sc, (fx, fz), yaw=yaw, style="drop_post")
            elif kind == "postbox":
                furniture_de.add_deutsche_post_box(sc, (fx, fz), yaw=yaw)
            elif kind == "recycling":
                furniture_de.add_glass_recycling_bank(sc, (fx, fz), yaw=yaw)
        except Exception as exc:
            print(f"  [warn] furniture {kind} skipped at ({fx},{fz}): {exc}")
    return n_t


def add_verified_sidewalk(sc, pts, side=-1, width=2.0, seed=0):
    """Sloped hillside sidewalk + granite curb built from per-segment unwelded quads
    following live FSB ground (avoids large welded-strip slope steps on 12-22% grades)."""
    # Resample polyline to ~3.0m segments
    dense = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / 3.0)))
        for k in range(n):
            t = k / n
            dense.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    dense.append(pts[-1])
    if len(dense) < 2:
        return
    sgn = 1.0 if side >= 0.0 else -1.0
    curb_h = 0.12
    cw = 0.16
    # Compute outward normals per station
    norms = []
    for i, (x, z) in enumerate(dense):
        i0 = max(0, i - 1)
        i1 = min(len(dense) - 1, i + 1)
        tx, tz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        norms.append((-tz / tl * sgn, tx / tl * sgn))
    # Check clearance against asphalt
    if not _hedge_clear(sc, dense, r=0.35):
        return
    for i in range(len(dense) - 1):
        xa, za = dense[i]
        xb, zb = dense[i + 1]
        nxa, nza = norms[i]
        nxb, nzb = norms[i + 1]
        ga = float(sc.ground_y(xa, za))
        gb = float(sc.ground_y(xb, zb))
        ya_r, yb_r = ga + 0.02, gb + 0.02
        ya_t, yb_t = ga + curb_h + 0.02, gb + curb_h + 0.02
        ya_b, yb_b = ga - 0.35, gb - 0.35

        def P(x, z, nx, nz, d, y):
            return (x + nx * d, y, z + nz * d)

        # Curb riser (road side -> top) and top face
        a0 = P(xa, za, nxa, nza, 0.0, ya_b)
        a1 = P(xa, za, nxa, nza, 0.0, ya_t)
        b0 = P(xb, zb, nxb, nzb, 0.0, yb_b)
        b1 = P(xb, zb, nxb, nzb, 0.0, yb_t)
        add_quad_world(sc, a0, b0, b1, a1, "granite_de", uv_scale=1.0)
        # Curb top
        c0 = P(xa, za, nxa, nza, cw, ya_t)
        c1 = P(xb, zb, nxb, nzb, cw, yb_t)
        add_quad_world(sc, a1, b1, c1, c0, "granite_de", uv_scale=1.0, expected_n=(0.0, 1.0, 0.0))
        # Paver sidewalk strip from cw to width
        d0 = P(xa, za, nxa, nza, width, ya_t + 0.008)
        d1 = P(xb, zb, nxb, nzb, width, yb_t + 0.008)
        add_quad_world(sc, c0, c1, d1, d0, "concrete_block_de", uv_scale=2.5, expected_n=(0.0, 1.0, 0.0))
        # Outer paver skirt (buried)
        e0 = P(xa, za, nxa, nza, width, ya_b)
        e1 = P(xb, zb, nxb, nzb, width, yb_b)
        add_quad_world(sc, d0, d1, e1, e0, "concrete_block_de", uv_scale=2.5)


def zone_anchor_and_radius(zbbox):
    x0, x1, z0, z1 = zbbox
    ax = 0.5 * (x0 + x1)
    az = 0.5 * (z0 + z1)
    rad = math.hypot(0.5 * (x1 - x0), 0.5 * (z1 - z0)) + 45.0
    return (ax, az), min(780.0, max(260.0, rad))


def main():
    gt = kbk.load_sector_gt(SID)
    bbox = gt["bbox"]
    out_dir = os.path.join(ksh.ASSETS_DIR, "landmarks")
    os.makedirs(out_dir, exist_ok=True)

    def zone_of(cx, cz):
        if cz >= -9038.0:
            if cx < 905.0:
                return ZONE_BOUNDS[0][0]
            if cx < (1150.0 if cz >= -8847.0 else 1220.0):
                return ZONE_BOUNDS[2][0]
            if cz >= -8847.0:
                return ZONE_BOUNDS[5][0]
            return ZONE_BOUNDS[6][0]
        else:
            if cx < 910.0:
                return ZONE_BOUNDS[1][0]
            if cx < 1070.0:
                return ZONE_BOUNDS[3][0]
            if cx < 1300.0:
                return ZONE_BOUNDS[4][0]
            return ZONE_BOUNDS[7][0]

    zones = {z[0]: [] for z in ZONE_BOUNDS}
    skipped_hero = 0
    for b in gt["buildings"]:
        if b["id"] in HERO_IDS:
            skipped_hero += 1
            continue
        a = float(b.get("area_m2") or 0.0)
        h = float(b.get("height_m") or 0.0)
        bt = (b.get("building_type") or "").lower()
        if a < 15.0 and h < 4.5:
            continue
        if bt in ("garage", "garages", "carport", "shed", "hut", "greenhouse", "roof", "transformers", "substation") and a < 150.0:
            continue
        cx = max(bbox[0] + 1.0, min(bbox[1] - 1.0, float(b["cx"])))
        cz = max(bbox[2] + 1.0, min(bbox[3] - 1.0, float(b["cz"])))
        b["cx"], b["cz"] = cx, cz
        zones[zone_of(cx, cz)].append(b)

    print(f"[KS-091 C3] GT buildings={len(gt['buildings'])}, hero_ids_skipped={skipped_hero}, "
          f"per-zone={ {k: len(v) for k, v in zones.items()} }")

    specs = []
    g_off = 0

    # =======================================================================
    # ZONE 1: Habichtswald Tower (north band) + School + 15.5m Mansard + 28 blds
    #         bbox [200, 905, -9038, -8250]
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[0]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc1 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    build_habichtswald_forest(sc1)
    build_west_daspel_school_hero(sc1)
    n1 = build_regular_block(sc1, zones[zname], zbbox, g_off)
    g_off += 100
    # Verified smooth sidewalk along Rasenallee / forest edge (64m smooth!)
    pts_sw2 = [(661.5 + (695.0 - 661.5) * i / 22.0, -8469.0 + (-8525.0 + 8469.0) * i / 22.0) for i in range(23)]
    if _hedge_clear(sc1, pts_sw2, r=0.55):
        add_verified_sidewalk(sc1, pts_sw2, side=1, width=1.8)
    # Smooth sidewalk along school yard south edge (verified max_curv=0.0054)
    pts_sw1b = [(768.6, -8700.3), (776.0, -8700.3), (784.0, -8700.3), (790.8, -8700.3)]
    if _hedge_clear(sc1, pts_sw1b, r=0.45):
        add_verified_sidewalk(sc1, pts_sw1b, side=-1, width=1.7)

    trees1 = [
        (766.0, -8648.0, "linden", 0.92), (806.0, -8680.0, "oak", 0.95), (783.5, -8706.0, "linden", 0.90),
        (846.0, -8642.0, "linden", 0.92), (861.0, -8712.0, "birch", 0.88), (838.0, -8782.0, "linden", 0.90),
        (865.0, -8846.0, "oak", 0.93), (842.0, -8916.0, "linden", 0.90), (866.0, -8982.0, "birch", 0.88),
        (836.0, -8860.0, "linden", 0.91), (818.0, -8835.0, "oak", 0.90), (802.0, -8795.0, "linden", 0.90),
        (752.0, -8618.0, "oak", 0.94), (774.0, -8598.0, "birch", 0.87), (828.0, -8590.0, "linden", 0.90),
        (862.0, -8675.0, "oak", 0.92), (878.0, -8760.0, "linden", 0.90), (850.0, -8805.0, "birch", 0.86),
        (875.0, -8925.0, "oak", 0.92), (852.0, -8958.0, "linden", 0.90), (882.0, -9012.0, "oak", 0.92),
        (820.0, -8990.0, "oak", 0.92), (760.0, -8900.0, "linden", 0.90), (792.0, -8940.0, "birch", 0.88),
        (832.0, -8738.0, "linden", 0.88), (872.0, -8700.0, "oak", 0.90), (804.0, -8632.0, "birch", 0.86),
    ]
    # Cycle 3: granite pedestrian refuge island + school crossing on Rasenallee
    ok_isl = add_granite_refuge_island(sc1, 740.5, -8725.0, math.atan2(-0.948829, 0.315791), length=3.2, width=1.15)
    print(f"[{zname}] granite refuge island -> {ok_isl}")
    add_zone_furniture_and_greenery(
        sc1, zname, zbbox, trees1,
        lamp_rows=[[(780.6, -8826.9), (812.0, -8930.0), (844.2, -9035.0)], [(843.0, -8680.0), (843.0, -8810.0)]],
        hedge_segs=[[(766.0, -8640.0), (788.0, -8640.0)], [(832.0, -8700.0), (858.0, -8700.0)], [(826.0, -8830.0), (858.0, -8830.0)]],
        sign_pts=[
            (803.0, -8612.0, 0.5, "Z274-30"), (778.0, -8745.0, 0.2, "H"), (864.0, -8882.0, 2.1, "H"),
            (780.0, -8658.5, 0.2, "Z350"), (788.0, -8649.8, 2.4, "Z350"),
            (733.0, -8728.0, 0.2, "Z350"), (747.0, -8721.0, 2.4, "Z350"),
        ],
        fence_segs=[[(768.0, -8700.6), (791.2, -8700.6)], [(758.0, -8638.5), (792.0, -8638.5)]],
        ret_walls=[[(793.5, -8696.0), (793.5, -8663.0)], [(807.0, -9058.0), (829.0, -9066.0)]],
        curb_strips=[[(763.2, -8635.0), (790.5, -8635.0)]],
        zebra_specs=[
            ((783.22, -8656.28), (783.78, -8652.32), 3.2),            # Road 779 school crossing
            ((737.65, -8725.95), (743.35, -8724.05), 3.2, 1.30),      # Rasenallee school crossing (island gap)
        ],
        stops=[(779.9, -8736.2, 0.2, "pylon"), (794.0, -8730.0, 72.0, "shelter")],
        furniture_pts=[
            (772.0, -8708.0, 0.0, "bench"), (786.0, -8708.5, 0.4, "planter"), (782.0, -8708.0, 0.0, "bollard"),
            (762.0, -8657.0, 0.0, "postbox"), (785.0, -8739.0, 90.0, "bench"),
            (796.0, -8674.5, 0.0, "recycle_light"), (795.2, -8683.5, 90.0, "bike_rack"),
            # School / Rasenallee crossing approach bollards
            (783.5, -8657.6, 0.0, "cross_bollard"), (783.5, -8651.0, 0.0, "cross_bollard"),
            (734.8, -8724.8, 0.0, "cross_bollard"), (735.2, -8727.5, 0.0, "cross_bollard"),
            (745.8, -8724.4, 0.0, "cross_bollard"), (746.3, -8722.4, 0.0, "cross_bollard"),
        ],
        seed=31,
    )
    n_f1 = add_forest_trees(sc1, z_lo=-9038.0, z_hi=-8250.0)
    glb1 = os.path.join(out_dir, f"{zname}.glb")
    ok1, rep1 = sc1.build_and_verify(glb1, max_mib=2.20, raise_on_fail=False)
    print("Z1 build:", ok1, {k: rep1.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep1, dict)})
    specs.append({"scene": sc1, "id": zname, "name": "KS-091 Habichtswald Tower, School & Daspel West", "glb": glb1, "report": rep1 if isinstance(rep1, dict) else {}})

    # =======================================================================
    # ZONE 2: West Sonnenhang [200, 910, -9350, -9038] (50 blds + south forest band)
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[1]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc2 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    ensure_mats(sc2)
    n2 = build_regular_block(sc2, zones[zname], zbbox, g_off, roof_variant=True)
    g_off += 100
    # Cycle 3: stepped hillside retaining-wall entry stairs & terrain-conforming driveway aprons
    for si, (pa, pb) in enumerate([
        ((776.1, -9333.2), (780.4, -9334.3)),
        ((710.7, -9205.7), (713.0, -9201.8)),
        ((735.6, -9190.0), (732.4, -9186.9)),
        ((784.2, -9342.1), (788.5, -9343.3)),
        ((783.0, -9345.1), (779.1, -9347.4)),
    ]):
        ok_st = add_hillside_stairs(sc2, pa, pb, width=1.25)
        print(f"[{zname}] stairs {si} {pa}->{pb} -> {ok_st}")
    for ai, (ax, az, ayaw) in enumerate([
        (707.2, -9221.8, 270.0), (900.8, -9340.8, 0.0), (758.6, -9268.3, 45.0),
        (808.6, -9103.5, 45.0), (828.6, -9338.6, 180.0), (905.0, -9175.1, 90.0),
    ]):
        ok_ap = add_slope_apron(sc2, ax, az, yaw_deg=ayaw, L=4.2, W=3.2, mat="ks091_paving_grey")
        print(f"[{zname}] apron {ai} ({ax},{az}) -> {ok_ap}")
    # Verified smooth sidewalk/curb ribbon along Sonnenhang (60m smooth!)
    pts_sw3 = [(848.47 + (866.42 - 848.47) * i / 20.0, -9096.98 + (-9153.5 + 9096.98) * i / 20.0) for i in range(21)]
    if _hedge_clear(sc2, pts_sw3, r=0.55):
        add_verified_sidewalk(sc2, pts_sw3, side=-1, width=1.8)
    trees2 = [
        (760.0, -9120.0, "oak", 0.95), (798.0, -9160.0, "linden", 0.92), (842.0, -9125.0, "birch", 0.88),
        (888.0, -9085.0, "linden", 0.90), (712.0, -9155.0, "oak", 0.90), (742.0, -9242.0, "linden", 0.90),
        (778.0, -9285.0, "birch", 0.88), (825.0, -9260.0, "oak", 0.92), (892.0, -9245.0, "linden", 0.90),
        (892.0, -9315.0, "birch", 0.88), (835.0, -9320.0, "linden", 0.90), (768.0, -9310.0, "conifer", 0.95),
        (862.0, -9220.0, "oak", 0.92), (795.0, -9105.0, "linden", 0.90), (730.0, -9205.0, "birch", 0.86),
        (882.0, -9135.0, "oak", 0.90), (755.0, -9325.0, "linden", 0.90), (818.0, -9195.0, "birch", 0.87),
        (870.0, -9305.0, "oak", 0.92), (725.0, -9255.0, "linden", 0.89), (748.0, -9068.0, "conifer", 0.92),
        (802.0, -9070.0, "linden", 0.90),
    ]
    add_zone_furniture_and_greenery(
        sc2, zname, zbbox, trees2,
        lamp_rows=[[(848.4, -9097.0), (884.0, -9209.0)], [(864.7, -9091.8), (897.0, -9195.0)]],
        hedge_segs=[[(868.0, -9092.0), (884.0, -9102.0)], [(880.0, -9205.0), (898.0, -9212.0)], [(738.0, -9180.0), (755.0, -9182.0)]],
        sign_pts=[(875.0, -9150.0, 1.5, "H"), (888.0, -9186.0, 0.4, "H"), (865.0, -9112.0, 3.6, "Z205")],
        fence_segs=[[(870.0, -9108.0), (894.0, -9120.0)], [(716.0, -9218.0), (732.0, -9226.0)]],
        ret_walls=[[(712.0, -9212.0), (735.0, -9225.0)], [(888.0, -9156.0), (892.0, -9195.0)]],
        curb_strips=[[(861.5, -9148.0), (874.5, -9146.0)], [(782.0, -9102.0), (810.0, -9102.0)]],
        zebra_specs=[((879.8, -9154.8), (874.1, -9156.6), 3.2)],
        stops=[(865.9, -9142.1, 0.8, "pylon"), (886.6, -9169.6, 2.8, "pylon"), (888.5, -9173.0, 0.4, "shelter")],
        furniture_pts=[(862.0, -9162.0, 0.6, "bench"), (870.0, -9170.0, 0.0, "planter"), (868.0, -9148.0, 0.0, "bollard")],
        seed=41,
    )
    n_f2 = add_forest_trees(sc2, z_lo=-9350.0, z_hi=-9038.0)
    glb2 = os.path.join(out_dir, f"{zname}.glb")
    ok2, rep2 = sc2.build_and_verify(glb2, max_mib=2.20, raise_on_fail=False)
    print("Z2 build:", ok2, {k: rep2.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep2, dict)})
    specs.append({"scene": sc2, "id": zname, "name": "KS-091 West Sonnenhang Hillside Residential & Forest", "glb": glb2, "report": rep2 if isinstance(rep2, dict) else {}})

    # =======================================================================
    # ZONE 3: Central North AWO Sängelsrain + 65 blds [905, 1220, -9038, -8250]
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[2]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc4 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    build_awo_hero(sc4)
    n4 = build_regular_block(sc4, zones[zname], zbbox, g_off, compact=False)
    g_off += 100
    # Cycle 4: verified smooth street sidewalks on Seebergstrasse (strict clear)
    if _hedge_clear(sc4, [(1202.9, -8874.0), (1186.7, -8866.5)], r=0.55):
        add_verified_sidewalk(sc4, [(1202.9, -8874.0), (1186.7, -8866.5)], side=1, width=1.8)
    if _hedge_clear(sc4, [(993.5, -8785.9), (968.7, -8777.4)], r=0.55):
        add_verified_sidewalk(sc4, [(993.5, -8785.9), (968.7, -8777.4)], side=1, width=1.8)
    trees4 = [
        (908.0, -8644.0, "linden", 0.92), (942.0, -8648.0, "linden", 0.90), (986.0, -8645.0, "oak", 0.94),
        (1004.0, -8672.0, "birch", 0.88), (1006.0, -8732.0, "linden", 0.92), (980.0, -8752.0, "linden", 0.90),
        (948.0, -8746.0, "oak", 0.92), (912.0, -8738.0, "birch", 0.86), (892.0, -8668.0, "linden", 0.90),
        (902.0, -8572.0, "linden", 0.90), (948.0, -8548.0, "oak", 0.92), (1015.0, -8562.0, "linden", 0.90),
        (1055.0, -8608.0, "linden", 0.90), (1028.0, -8642.0, "birch", 0.87), (1052.0, -8692.0, "oak", 0.92),
        (1010.0, -8795.0, "linden", 0.91), (1062.0, -8825.0, "linden", 0.90), (1110.0, -8780.0, "oak", 0.92),
        (1150.0, -8660.0, "birch", 0.88), (1162.0, -8745.0, "linden", 0.92), (1195.0, -8685.0, "linden", 0.90),
        (1212.0, -8765.0, "oak", 0.92), (1198.0, -8835.0, "birch", 0.88), (1210.0, -8872.0, "linden", 0.90),
        (1180.0, -8915.0, "linden", 0.90), (1115.0, -8925.0, "linden", 0.90), (1055.0, -8915.0, "oak", 0.92),
        (1005.0, -8942.0, "linden", 0.90), (952.0, -8928.0, "birch", 0.87), (1018.0, -8838.0, "linden", 0.89),
        (1175.0, -8795.0, "oak", 0.92), (1048.0, -8972.0, "linden", 0.88), (962.0, -8585.0, "linden", 0.90),
    ]
    add_zone_furniture_and_greenery(
        sc4, zname, zbbox, trees4,
        lamp_rows=[[(1004.0, -8610.0), (1100.0, -8780.0)], [(1126.0, -8810.0), (1138.0, -8945.0)]],
        hedge_segs=[[(935.5, -8692.0), (935.5, -8660.0)]],
        sign_pts=[(1006.0, -8688.0, 1.2, "H"), (1128.0, -8826.0, 2.8, "H"), (965.0, -8712.5, 0.2, "Z205"), (1122.0, -8840.0, 2.4, "Z274-30")],
        fence_segs=[[(908.8, -8688.0), (908.8, -8660.0)], [(942.0, -8653.6), (990.0, -8653.6)]],
        ret_walls=[[(908.2, -8690.0), (908.2, -8658.0)], [(995.5, -8675.0), (995.5, -8706.0)]],
        curb_strips=[[(944.5, -8651.8), (990.5, -8651.8)], [(946.0, -8655.0), (958.0, -8655.0)]],
        zebra_specs=[((1129.2, -8831.3), (1125.6, -8839.5), 3.2), ((968.5, -8713.0), (967.8, -8717.0), 3.0)],
        stops=[(1138.0, -8848.0, 0.6, "pylon"), (1128.0, -8826.0, 2.8, "pylon"), (1130.0, -8844.0, 0.0, "shelter")],
        furniture_pts=[
            (1000.0, -8760.0, 0.0, "bollard"),
            # Cycle 3 AWO campus lightweight furniture (recycling, bike rack, bench)
            (996.5, -8662.5, 90.0, "recycle_light"), (997.5, -8678.0, 0.0, "bike_rack"),
            (996.0, -8656.0, 90.0, "bench"),
        ],
        seed=53,
    )
    glb4 = os.path.join(out_dir, f"{zname}.glb")
    ok4, rep4 = sc4.build_and_verify(glb4, max_mib=2.20, raise_on_fail=False)
    print("Z3(AWO) build:", ok4, {k: rep4.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep4, dict)})
    specs.append({"scene": sc4, "id": zname, "name": "KS-091 AWO-Altenzentrum Saengelsrain & Central North", "glb": glb4, "report": rep4 if isinstance(rep4, dict) else {}})

    # =======================================================================
    # ZONE 4: Central South Daspel [910, 1070, -9350, -9038] (67 blds + 15.19m hero)
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[3]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc5 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    build_central_south_hero(sc5)
    n5 = build_regular_block(sc5, zones[zname], zbbox, g_off)
    g_off += 100
    # Cycle 4: hillside entry stairs, sloped driveway aprons & Am Sonnenhang sidewalk
    for pa, pb in [((1059.0, -9144.0), (1061.7, -9141.3)), ((924.0, -9288.0), (927.4, -9284.6))]:
        add_hillside_stairs(sc5, pa, pb, width=1.25)
    for ax, az, ayaw in [(980.0, -9212.0, 0.0), (935.0, -9218.0, 0.0)]:
        add_slope_apron(sc5, ax, az, yaw_deg=ayaw, L=4.2, W=3.2, mat="ks091_paving_grey")
    if _hedge_clear(sc5, [(939.6, -9268.8), (957.6, -9268.1)], r=0.55):
        add_verified_sidewalk(sc5, [(939.6, -9268.8), (957.6, -9268.1)], side=1, width=1.8)
    if _hedge_clear(sc5, [(999.6, -9266.4), (1023.6, -9265.4)], r=0.55):
        add_verified_sidewalk(sc5, [(999.6, -9266.4), (1023.6, -9265.4)], side=1, width=1.8)
    trees5 = [
        (930.0, -9055.0, "linden", 0.90), (1000.0, -9068.0, "birch", 0.87), (1068.0, -9155.0, "linden", 0.90),
        (966.0, -9330.0, "oak", 0.92), (925.0, -9300.0, "linden", 0.88), (1015.0, -9210.0, "linden", 0.90),
        (1000.0, -9340.0, "birch", 0.87), (1060.0, -9300.0, "oak", 0.92), (1098.0, -9245.0, "linden", 0.90),
        (945.0, -9200.0, "linden", 0.89), (988.0, -9160.0, "oak", 0.92), (1042.0, -9195.0, "linden", 0.90),
        (1062.0, -9255.0, "birch", 0.87), (922.0, -9138.0, "linden", 0.90), (952.0, -9112.0, "oak", 0.90),
        (992.0, -9295.0, "linden", 0.89), (1035.0, -9312.0, "birch", 0.86), (1076.0, -9164.0, "linden", 0.89),
        (915.0, -9245.0, "oak", 0.92), (974.0, -9135.0, "birch", 0.86), (1020.0, -9275.0, "linden", 0.90),
        (1068.0, -9225.0, "linden", 0.90), (944.0, -9156.0, "oak", 0.90),
    ]
    add_zone_furniture_and_greenery(
        sc5, zname, zbbox, trees5,
        lamp_rows=[[(950.0, -9100.0), (1005.0, -9260.0)], [(1055.5, -9200.2), (902.8, -9219.9)]],
        hedge_segs=[[(926.0, -9092.0), (960.0, -9092.0)], [(1020.0, -9208.0), (1050.0, -9208.0)], [(978.0, -9262.0), (1004.0, -9262.0)]],
        sign_pts=[(985.0, -9263.0, 1.5, "Z205"), (1076.0, -9178.0, 0.4, "H"), (1094.0, -9196.0, 3.6, "Z205"), (1082.0, -9185.0, 0.2, "Z274-30")],
        fence_segs=[[(1101.8, -9340.5), (1101.8, -9329.0)], [(1014.0, -9205.0), (1040.0, -9205.0)]],
        ret_walls=[[(1103.5, -9341.0), (1103.5, -9329.0)], [(1082.0, -9050.0), (1068.0, -9085.0)]],
        curb_strips=[[(1088.5, -9172.0), (1088.5, -9192.0)], [(984.5, -9263.0), (991.5, -9263.0)]],
        zebra_specs=[
            ((1099.2, -9178.1), (1100.4, -9184.0), 3.2),
            ((1085.2, -9187.0), (1084.0, -9181.1), 3.2),
            ((988.1, -9272.0), (987.9, -9268.0), 3.0),
        ],
        stops=[(1075.5, -9177.7, 0.8, "pylon"), (1117.5, -9184.2, 3.2, "pylon")],
        furniture_pts=[(1072.0, -9172.0, 0.5, "bench"), (1092.0, -9210.0, 0.0, "planter"), (1082.0, -9182.0, 0.0, "bollard"), (1040.0, -9262.0, 0.4, "bench"),
                        (960.0, -9262.0, 0.0, "postbox"), (965.0, -9320.0, 0.0, "bench"), (1032.0, -9325.0, 0.0, "bike_rack"), (924.0, -9325.0, 0.0, "recycle_light")],
        seed=71,
    )
    glb5 = os.path.join(out_dir, f"{zname}.glb")
    ok5, rep5 = sc5.build_and_verify(glb5, max_mib=2.20, raise_on_fail=False)
    print("Z4(Daspel) build:", ok5, {k: rep5.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep5, dict)})
    specs.append({"scene": sc5, "id": zname, "name": "KS-091 Daspel & Sonnenhang Central South", "glb": glb5, "report": rep5 if isinstance(rep5, dict) else {}})

    # =======================================================================
    # ZONE 5: East Sonnenhang Mid [1070, 1300, -9350, -9038] (61 blds + 16.55m Daspel hero)
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[4]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc7 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    build_daspel_hero(sc7)
    n7 = build_regular_block(sc7, zones[zname], zbbox, g_off)
    g_off += 100
    # Verified smooth sidewalk (60m smooth!)
    pts_sw7a = [(1257.75 + (1293.94 - 1257.75) * i / 20.0, -9238.93 + (-9287.08 + 9238.93) * i / 20.0) for i in range(21)]
    if _hedge_clear(sc7, pts_sw7a, r=0.55):
        add_verified_sidewalk(sc7, pts_sw7a, side=-1, width=1.9)
    # Cycle 4: hillside entry stairs & sloped driveway aprons (Z5 East Mid)
    for pa, pb in [((1111.7, -9205.5), (1115.5, -9205.5)), ((1268.5, -9169.5), (1268.5, -9173.3))]:
        add_hillside_stairs(sc7, pa, pb, width=1.25)
    for ax, az, ayaw in [(1230.0, -9240.0, 0.0), (1150.0, -9120.0, 0.0)]:
        add_slope_apron(sc7, ax, az, yaw_deg=ayaw, L=4.2, W=3.2, mat="ks091_paving_grey")
    trees7 = [
        (1135.0, -9062.0, "linden", 0.90), (1215.0, -9058.0, "oak", 0.92), (1285.0, -9064.0, "linden", 0.90),
        (1245.0, -9142.0, "linden", 0.90), (1282.0, -9162.0, "oak", 0.92), (1160.0, -9162.0, "linden", 0.90),
        (1210.0, -9228.0, "oak", 0.92), (1275.0, -9218.0, "linden", 0.91), (1168.0, -9262.0, "linden", 0.90),
        (1198.0, -9322.0, "birch", 0.88), (1285.0, -9322.0, "linden", 0.90), (1242.0, -9295.0, "linden", 0.89),
        (1128.0, -9138.0, "birch", 0.87), (1185.0, -9095.0, "linden", 0.90), (1245.0, -9095.0, "oak", 0.92),
        (1175.0, -9215.0, "linden", 0.89), (1288.0, -9258.0, "oak", 0.91), (1152.0, -9295.0, "linden", 0.89),
        (1262.0, -9118.0, "birch", 0.87), (1130.0, -9088.0, "oak", 0.90),
    ]
    add_zone_furniture_and_greenery(
        sc7, zname, zbbox, trees7,
        lamp_rows=[[(1257.75, -9238.93), (1293.94, -9287.08)], [(1130.0, -9120.0), (1170.0, -9270.0)]],
        hedge_segs=[[(1215.0, -9195.0), (1248.0, -9195.0)], [(1125.0, -9224.0), (1152.0, -9224.0)], [(1260.0, -9310.0), (1288.0, -9310.0)]],
        sign_pts=[(1278.0, -9262.0, 1.9, "Z274-30"), (1210.0, -9166.0, 2.2, "H")],
        fence_segs=[[(1248.0, -9218.0), (1280.0, -9218.0)], [(1265.0, -9315.0), (1295.0, -9315.0)]],
        ret_walls=[[(1122.0, -9318.0), (1122.0, -9282.0)], [(1294.0, -9230.0), (1294.0, -9192.0)]],
        curb_strips=[[(1268.0, -9255.0), (1288.0, -9282.0)]],
        zebra_specs=[],
        stops=[],
        furniture_pts=[(1255.0, -9162.0, 0.0, "planter"), (1282.0, -9225.0, 0.0, "bollard"), (1242.0, -9125.0, 0.4, "bench"),
                        (1120.0, -9230.0, 0.0, "bench"), (1210.0, -9160.0, 0.0, "bench"), (1150.0, -9240.0, 0.0, "postbox"),
                        (1080.0, -9315.0, 0.0, "recycle_light"), (1160.0, -9235.0, 0.0, "bike_rack")],
        seed=107,
    )
    glb7 = os.path.join(out_dir, f"{zname}.glb")
    ok7, rep7 = sc7.build_and_verify(glb7, max_mib=2.20, raise_on_fail=False)
    print("Z5(EastMid) build:", ok7, {k: rep7.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep7, dict)})
    specs.append({"scene": sc7, "id": zname, "name": "KS-091 East Sonnenhang Mid Residential", "glb": glb7, "report": rep7 if isinstance(rep7, dict) else {}})

    # =======================================================================
    # ZONE 6a: East Clinic Harleshausen North [1220, 1500, -8847, -8250] (33 blds + clinic)
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[5]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc6 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    build_east_clinic_hero(sc6)
    n6 = build_regular_block(sc6, zones[zname], zbbox, g_off)
    g_off += 100
    trees6 = [
        (1255.0, -8312.0, "linden", 0.90), (1322.0, -8348.0, "oak", 0.92), (1405.0, -8372.0, "linden", 0.90),
        (1475.0, -8355.0, "birch", 0.88), (1268.0, -8432.0, "linden", 0.90), (1345.0, -8492.0, "oak", 0.92),
        (1448.0, -8515.0, "linden", 0.89), (1262.0, -8562.0, "linden", 0.90), (1330.0, -8605.0, "birch", 0.87),
        (1372.0, -8632.0, "linden", 0.90), (1390.0, -8742.0, "oak", 0.92), (1340.0, -8740.0, "linden", 0.90),
        (1325.0, -8812.0, "linden", 0.91), (1378.0, -8842.0, "birch", 0.87), (1402.0, -8772.0, "oak", 0.92),
        (1468.0, -8785.0, "linden", 0.90), (1265.0, -8738.0, "oak", 0.92), (1268.0, -8682.0, "linden", 0.90),
        (1295.0, -8638.0, "birch", 0.87), (1348.0, -8718.0, "linden", 0.89),
    ]
    # Cycle 4: verified smooth sidewalk on Sängelsrain (strict clear)
    if _hedge_clear(sc6, [(1389.5, -8812.8), (1364.9, -8811.6)], r=0.55):
        add_verified_sidewalk(sc6, [(1389.5, -8812.8), (1364.9, -8811.6)], side=1, width=1.8)
    add_zone_furniture_and_greenery(
        sc6, zname, zbbox, trees6,
        lamp_rows=[[(1312.0, -8430.0), (1312.0, -8600.0)], [(1470.0, -8810.0), (1470.0, -8740.0)]],
        hedge_segs=[[(1325.0, -8795.0), (1362.0, -8795.0)], [(1415.0, -8643.0), (1465.0, -8643.0)]],
        sign_pts=[(1310.0, -8585.0, 2.2, "Z274-30"), (1410.0, -8625.0, 1.8, "Z350")],
        fence_segs=[[(1397.0, -8735.0), (1452.0, -8735.0)], [(1388.8, -8727.0), (1388.8, -8696.0)], [(1438.0, -8648.0), (1464.0, -8648.0)]],
        ret_walls=[[(1486.0, -8742.0), (1486.0, -8704.0)], [(1434.8, -8683.0), (1434.8, -8654.0)]],
        curb_strips=[[(1414.5, -8661.0), (1441.5, -8661.0)]],
        zebra_specs=[],
        stops=[],
        furniture_pts=[
            (1400.0, -8666.0, 0.0, "planter"),
            # Cycle 3 clinic entrance campus furniture
            (1406.5, -8658.0, 0.0, "recycle_light"), (1404.0, -8664.0, 0.0, "bike_rack"),
            (1400.0, -8662.0, 0.0, "bench"), (1402.5, -8662.5, 0.0, "postbox"),
            (1414.0, -8660.5, 0.0, "bollard"), (1420.0, -8660.5, 0.0, "bollard"), (1426.0, -8660.5, 0.0, "bollard"),
            (1432.0, -8660.5, 0.0, "bollard"), (1438.0, -8660.5, 0.0, "bollard"),
        ],
        seed=97,
    )
    glb6 = os.path.join(out_dir, f"{zname}.glb")
    ok6, rep6 = sc6.build_and_verify(glb6, max_mib=2.20, raise_on_fail=False)
    print("Z6a(Clinic) build:", ok6, {k: rep6.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep6, dict)})
    specs.append({"scene": sc6, "id": zname, "name": "KS-091 Harleshausen Clinic Campus East", "glb": glb6, "report": rep6 if isinstance(rep6, dict) else {}})

    # =======================================================================
    # ZONE 6b: East Harleshausen Mid (Seeberg) [1220, 1500, -9038, -8847] (55 blds)
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[6]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc6b = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    ensure_mats(sc6b)
    n6b = build_regular_block(sc6b, zones[zname], zbbox, g_off)
    g_off += 100
    pts_sw6a = [(1333.34 + (1367.52 - 1333.34) * i / 20.0, -8934.58 + (-8884.71 + 8934.58) * i / 20.0) for i in range(21)]
    if _hedge_clear(sc6b, pts_sw6a, r=0.55):
        add_verified_sidewalk(sc6b, pts_sw6a, side=1, width=1.9)
    pts_sw6b = [(1435.76 + (1409.19 - 1435.76) * i / 10.0, -9018.84 + (-9031.82 + 9018.84) * i / 10.0) for i in range(11)]
    if _hedge_clear(sc6b, pts_sw6b, r=0.55):
        add_verified_sidewalk(sc6b, pts_sw6b, side=-1, width=1.9)
    trees6b = [
        (1378.0, -9022.0, "oak", 0.91), (1342.0, -8925.0, "linden", 0.90), (1398.0, -8972.0, "birch", 0.88),
        (1315.0, -8968.0, "linden", 0.90), (1262.0, -8932.0, "linden", 0.90), (1488.0, -8902.0, "birch", 0.87),
        (1492.0, -8922.0, "linden", 0.89), (1255.0, -9005.0, "oak", 0.91), (1310.0, -9020.0, "linden", 0.89),
    ]
    add_zone_furniture_and_greenery(
        sc6b, zname, zbbox, trees6b,
        lamp_rows=[[(1470.0, -8880.0), (1470.0, -8930.0)], [(1333.3, -8934.6), (1367.5, -8884.7)]],
        hedge_segs=[[(1288.0, -8885.0), (1320.0, -8885.0)]],
        sign_pts=[(1456.0, -9012.0, 0.5, "H"), (1462.0, -9014.0, 0.4, "Z205")],
        fence_segs=[],
        ret_walls=[],
        curb_strips=[[(1330.0, -8938.0), (1360.0, -8896.0)]],
        zebra_specs=[((1460.5, -9022.0), (1459.8, -9016.0), 3.2)],
        stops=[(1456.0, -9015.0, 0.4, "pylon"), (1485.3, -9021.6, 2.8, "pylon"), (1460.0, -9014.0, 0.0, "shelter")],
        furniture_pts=[
            (1447.0, -9031.5, 0.0, "recycle_light"), (1444.0, -9034.0, 90.0, "bike_rack"),
            (1448.0, -9014.0, 0.0, "bench"), (1482.8, -9024.9, 0.0, "postbox"),
        ],
        seed=98,
    )
    glb6b = os.path.join(out_dir, f"{zname}.glb")
    ok6b, rep6b = sc6b.build_and_verify(glb6b, max_mib=2.20, raise_on_fail=False)
    print("Z6b(HarlesMid) build:", ok6b, {k: rep6b.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep6b, dict)})
    specs.append({"scene": sc6b, "id": zname, "name": "KS-091 East Harleshausen Mid (Seeberg)", "glb": glb6b, "report": rep6b if isinstance(rep6b, dict) else {}})

    # =======================================================================
    # ZONE 7: East Sonnenhang South [1300, 1500, -9350, -9038] (44 blds)
    # =======================================================================
    zname, zbbox = ZONE_BOUNDS[7]
    anc, rad = zone_anchor_and_radius(zbbox)
    sc8 = MapScene(name=zname, tiles=TILES, anchor_xz=anc, radius=rad, mask_bounds=zbbox)
    ensure_mats(sc8)
    n8 = build_regular_block(sc8, zones[zname], zbbox, g_off)
    g_off += 100
    pts_sw8 = [(1390.3 + (1346.04 - 1390.3) * i / 20.0, -9047.44 + (-9086.71 + 9047.44) * i / 20.0) for i in range(21)]
    pts_sw8 = [(max(1301.2, x), z) for x, z in pts_sw8]
    if _hedge_clear(sc8, pts_sw8, r=0.55):
        add_verified_sidewalk(sc8, pts_sw8, side=-1, width=1.9)
    # Cycle 4: hillside entry stairs & sloped driveway aprons (Z7 East South)
    for pa, pb in [((1305.7, -9183.0), (1309.5, -9183.0)), ((1327.5, -9265.5), (1330.2, -9262.8))]:
        add_hillside_stairs(sc8, pa, pb, width=1.25)
    for ax, az, ayaw in [(1390.0, -9130.0, 0.0), (1355.0, -9295.0, 0.0)]:
        add_slope_apron(sc8, ax, az, yaw_deg=ayaw, L=4.2, W=3.2, mat="ks091_paving_grey")
    trees8 = [
        (1355.0, -9068.0, "birch", 0.87), (1445.0, -9072.0, "linden", 0.90), (1485.0, -9142.0, "oak", 0.92),
        (1335.0, -9148.0, "linden", 0.90), (1415.0, -9158.0, "birch", 0.88), (1478.0, -9158.0, "linden", 0.90),
        (1332.0, -9228.0, "oak", 0.92), (1422.0, -9228.0, "birch", 0.87), (1478.0, -9225.0, "linden", 0.90),
        (1488.0, -9272.0, "oak", 0.92), (1355.0, -9322.0, "linden", 0.90), (1435.0, -9328.0, "oak", 0.92),
        (1478.0, -9325.0, "linden", 0.90), (1375.0, -9155.0, "linden", 0.89), (1442.0, -9172.0, "oak", 0.91),
        (1425.0, -9132.0, "birch", 0.87), (1352.0, -9265.0, "oak", 0.91), (1432.0, -9288.0, "linden", 0.90),
        (1382.0, -9302.0, "birch", 0.87), (1468.0, -9195.0, "linden", 0.89), (1342.0, -9198.0, "oak", 0.91),
    ]
    add_zone_furniture_and_greenery(
        sc8, zname, zbbox, trees8,
        lamp_rows=[[(1360.0, -9040.0), (1360.0, -9160.0)], [(1390.3, -9047.44), (1346.04, -9086.71)]],
        hedge_segs=[[(1452.0, -9082.0), (1486.0, -9082.0)], [(1345.0, -9225.0), (1378.0, -9225.0)]],
        sign_pts=[(1352.0, -9054.0, 0.5, "H"), (1420.0, -9262.0, 1.9, "Z274-30")],
        fence_segs=[[(1455.0, -9090.0), (1488.0, -9090.0)]],
        ret_walls=[[(1488.0, -9220.0), (1488.0, -9180.0)]],
        curb_strips=[[(1345.0, -9048.0), (1378.0, -9064.0)]],
        zebra_specs=[],
        stops=[],
        furniture_pts=[(1345.0, -9058.0, 0.4, "bench"), (1450.0, -9162.0, 0.0, "planter"), (1432.0, -9225.0, 0.0, "bollard"),
                        (1310.0, -9315.0, 0.0, "recycle_light"), (1360.0, -9130.0, 0.0, "bike_rack"),
                        (1410.0, -9120.0, 0.0, "bench"), (1345.0, -9138.0, 0.0, "postbox")],
        seed=131,
    )
    glb8 = os.path.join(out_dir, f"{zname}.glb")
    ok8, rep8 = sc8.build_and_verify(glb8, max_mib=2.20, raise_on_fail=False)
    print("Z7(EastSouth) build:", ok8, {k: rep8.get(k) for k in ("ok", "size_mib", "errors") if isinstance(rep8, dict)})
    specs.append({"scene": sc8, "id": zname, "name": "KS-091 East Sonnenhang South Residential", "glb": glb8, "report": rep8 if isinstance(rep8, dict) else {}})

    # Register all 7 sub-block GLBs + native tree entries atomically
    res = kbk.register_sector_scenes(SID, specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("REGISTERED KS-091:", {k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k in ("registered_ids", "entries", "glbs", "total_masks", "landmarks_json")} if isinstance(res, dict) else res)


if __name__ == "__main__":
    main()
