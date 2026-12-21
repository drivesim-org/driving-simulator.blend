#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-018 — Kongress Palais / Wehlheiden Nord (Cycle 2 Hero Upgrade)

5 disjoint sub-block GLBs (<= 3.45 MiB each):
  1. ks018_hero_palais        - Kongress Palais hero: central hall + west/east wings with
                                true sloped hipped dark-slate roofs, dormers, copper ridges,
                                arched relief windows, pilasters, grand colonnaded portico +
                                sculpted pediment & steps; Aschrottfluegel & Kolonnadenfluegel;
                                butter-yellow neoclassical Stadthalle forecourt pavilions;
                                formal Stadthallengarten (promenade, tiered fountain, hedge
                                borders, trees, benches, planters); Kongress-Palais tram hub
                                (tactile paving, shelters, catenary, zebra + stop bars);
                                Sunday Hotel articulation + Pavilion; Parkhaus open decks;
  2. ks018_north_wehlheiden   - Northern Wehlheiden Gruenderzeit blocks (NW)
  3. ks018_north_east_blocks  - Northern Wehlheiden East blocks (NE)
  4. ks018_west_rathaus       - Rathaus 2 + western perimeter blocks + Aschrottstrasse stop
  5. ks018_south_rosenkranz   - Rosenkranzkirche (buttresses, belfry louvers, rose window,
                                pinnacles) + southern Aschrottstrasse blocks

Cycle 2 highlights:
  - Deduplicated facade frame iteration (mapkit `bh.faces` aliases each face under 4 keys,
    so iterating `.keys()` emitted windows 4x!). Use unique frames (`bh.n_edges` edge ids).
  - Full-floor multi-bay window grids on tall 5-8 story blocks (no blank upper bands).
  - Pitched clay/slate roofs on residential Gruenderzeit blocks; Erker bay-window stacks;
    lighter stone/sandstone plinths; varied shopfront awnings/signs.
  - Warm cream/ivory plaster + red clay mansard roofs + paired curved corner bay towers on
    Friedrich-Ebert-Str. 171 and adjacent blocks.
Strictly ASCII / English (0 Cyrillic).
"""
import math
import os
import sys

# Pre-import Blender-bundled Python 3.13 numpy & PIL before kbk adds venv 3.14 paths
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


def _install_crisp_fonts():
    """Cycle 4: override mapkit's font loader (DejaVu/Liberation missing on host -> 10px bitmap fallback)
    with NotoSans scalable fonts so all fascia signs, StVO glyphs & wide banners render crisply."""
    import hashlib
    from PIL import Image, ImageDraw, ImageFont
    import mapkit.core as _mkcore

    def _ks_load_font(size, bold=True):
        paths = [
            "/usr/share/fonts/noto/NotoSans-Black.ttf",
            "/usr/share/fonts/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ] if bold else [
            "/usr/share/fonts/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for _p in paths:
            if os.path.exists(_p):
                return ImageFont.truetype(_p, int(size))
        try:
            return ImageFont.load_default(size=int(size))
        except Exception:
            return ImageFont.load_default()

    _mkcore._load_font = _ks_load_font

    def _make_shop_sign_tex(self, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
        key = "ShopSign_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
        path = os.path.join(self.cache_dir, f"mk_{key}.jpg")
        self._proc_files[key] = path
        W, H = 512, 96
        im = Image.new("RGB", (W, H), bg_rgb)
        dr = ImageDraw.Draw(im)
        dr.rectangle([3, 3, W - 4, H - 4], outline=fg_rgb, width=3)
        fsize = 46 if len(text) <= 18 else (38 if len(text) <= 24 else 30)
        font = _ks_load_font(fsize)
        bb = dr.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (W - tw) // 2 - bb[0]
        ty = (H - th) // 2 - bb[1]
        dr.text((tx, ty), text, fill=fg_rgb, font=font)
        _mkcore._save_baseline_jpeg(im, path, quality=88)
        return key

    _mkcore.MaterialBank.make_shop_sign_tex = _make_shop_sign_tex
    return _ks_load_font


_load_font_crisp = _install_crisp_fonts()

SID = "KS-018"
TILES = [[407, 385], [407, 386], [408, 385], [408, 386]]
ANCHOR = (4145.0, -7080.0)


def ensure_mats(sc):
    mb = sc.mat_bank
    specs = [
        ("palais_sandstone_de", (0.76, 0.68, 0.52), 0.82, 0.0, 0.22),
        ("palais_trim_de", (0.86, 0.81, 0.69), 0.76, 0.0, 0.25),
        ("palais_dark_stone_de", (0.56, 0.50, 0.40), 0.85, 0.0, 0.20),
        ("palais_roof_slate_de", (0.25, 0.28, 0.31), 0.74, 0.05, 0.28),
        ("palais_copper_de", (0.30, 0.52, 0.46), 0.68, 0.12, 0.30),
        ("butter_yellow_de", (0.88, 0.73, 0.38), 0.82, 0.0, 0.22),
        ("yellow_trim_de", (0.93, 0.87, 0.72), 0.78, 0.0, 0.24),
        ("glass_atrium_de", (0.12, 0.20, 0.26), 0.16, 0.35, 0.80),
        ("hotel_cream_de", (0.86, 0.83, 0.75), 0.80, 0.0, 0.22),
        ("hotel_blue_glass_de", (0.14, 0.26, 0.40), 0.16, 0.42, 0.78),
        ("hotel_dark_trim_de", (0.16, 0.19, 0.24), 0.42, 0.35, 0.40),
        ("cream_stucco_de", (0.90, 0.86, 0.77), 0.84, 0.0, 0.20),
        ("ivory_stucco_de", (0.92, 0.89, 0.82), 0.84, 0.0, 0.20),
        ("gruender_ochre_de", (0.84, 0.75, 0.58), 0.84, 0.0, 0.20),
        ("plaster_rose_de", (0.84, 0.69, 0.62), 0.84, 0.0, 0.20),
        ("plaster_sage_de", (0.66, 0.71, 0.60), 0.84, 0.0, 0.20),
        ("plaster_sand_de", (0.86, 0.79, 0.64), 0.84, 0.0, 0.20),
        ("plaster_sienna_de", (0.78, 0.58, 0.44), 0.84, 0.0, 0.20),
        ("frame_green_de", (0.20, 0.34, 0.26), 0.55, 0.0, 0.30),
        ("awning_teal_de", (0.12, 0.42, 0.46), 0.72, 0.0, 0.22),
        ("awning_burgundy_de", (0.48, 0.14, 0.18), 0.72, 0.0, 0.22),
        ("awning_green_de", (0.16, 0.40, 0.24), 0.72, 0.0, 0.22),
        ("awning_gold_de", (0.82, 0.62, 0.18), 0.72, 0.0, 0.22),
        ("awning_blue_de", (0.14, 0.28, 0.52), 0.72, 0.0, 0.22),
        ("chimney_brick_de", (0.56, 0.29, 0.21), 0.88, 0.0, 0.16),
        ("clay_roof_de", (0.52, 0.23, 0.16), 0.82, 0.0, 0.20),
        ("church_sandstone_de", (0.68, 0.59, 0.47), 0.86, 0.0, 0.18),
        ("church_dark_stone_de", (0.50, 0.43, 0.35), 0.88, 0.0, 0.16),
        ("church_roof_slate_de", (0.20, 0.23, 0.26), 0.74, 0.05, 0.26),
        ("plaza_granite_de", (0.64, 0.62, 0.58), 0.84, 0.0, 0.20),
        ("plaza_dark_granite_de", (0.38, 0.37, 0.36), 0.86, 0.0, 0.18),
        ("parkhaus_conc_de", (0.70, 0.69, 0.66), 0.86, 0.0, 0.18),
        ("parkhaus_dark_de", (0.20, 0.21, 0.23), 0.88, 0.0, 0.16),
        ("brass_accent_de", (0.68, 0.55, 0.26), 0.38, 0.75, 0.50),
        ("tactile_yellow_de", (0.95, 0.77, 0.10), 0.78, 0.0, 0.22),
        ("RM_CrosswalkStripeDE", (0.88, 0.88, 0.86), 0.82, 0.0, 0.20),
        ("water_basin_de", (0.30, 0.54, 0.66), 0.10, 0.25, 0.85),
        ("RM_StopBarDE", (0.88, 0.88, 0.86), 0.82, 0.0, 0.20),
        ("rail_steel_de", (0.42, 0.44, 0.47), 0.35, 0.85, 0.45),
        ("ad_panel_blue_de", (0.10, 0.42, 0.82), 0.35, 0.0, 0.45),
        ("ad_panel_red_de", (0.86, 0.14, 0.16), 0.35, 0.0, 0.45),
        ("ad_panel_yellow_de", (0.94, 0.72, 0.12), 0.35, 0.0, 0.45),
        ("RM_TramRailSteel", (0.26, 0.29, 0.34), 0.24, 0.90, 0.62),
        ("water_jet_de", (0.86, 0.93, 0.99), 0.14, 0.0, 0.88),
        # Cycle 5: garden flower beds, zinc roof decks, bright fountain stone & accents
        ("flower_red_de", (0.84, 0.15, 0.14), 0.85, 0.0, 0.18),
        ("flower_yellow_de", (0.95, 0.80, 0.18), 0.85, 0.0, 0.18),
        ("flower_purple_de", (0.52, 0.28, 0.70), 0.85, 0.0, 0.18),
        ("flower_rose_de", (0.90, 0.40, 0.50), 0.85, 0.0, 0.18),
        ("roof_zinc_de", (0.50, 0.55, 0.60), 0.52, 0.25, 0.38),
    ]
    for name, rgb, rough, metal, spec in specs:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
    # Cycle 5: perimeter-only extra tinted clay roof variants (aged brown & bright ochre) for roofscape variety
    if sc.name != "ks018_hero_palais":
        mb._tex_specs.update({
            "roof_clay_brown_de": {
                "diff": "clay_roof_tiles_02_diff.jpg",
                "nor": "clay_roof_tiles_02_nor.jpg",
                "rough": "clay_roof_tiles_02_rough.jpg",
                "tint": (0.60, 0.48, 0.40),
                "roughness": 0.82,
                "metallic": 0.0,
                "nor_strength": 0.85,
                "max_dim": 256,
            },
            "roof_clay_ochre_de": {
                "diff": "clay_roof_tiles_02_diff.jpg",
                "nor": "clay_roof_tiles_02_nor.jpg",
                "rough": "clay_roof_tiles_02_rough.jpg",
                "tint": (0.98, 0.82, 0.62),
                "roughness": 0.82,
                "metallic": 0.0,
                "nor_strength": 0.85,
                "max_dim": 256,
            },
        })
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass


def add_wbox(sc, x0, x1, z0, z1, y_bot, y_top, mat_name, uv_scale=4.0, skip_bottom=False):
    lx0, ly0, lz0 = sc.to_local(min(x0, x1), min(y_bot, y_top), max(z0, z1))
    lx1, ly1, lz1 = sc.to_local(max(x0, x1), max(y_bot, y_top), min(z0, z1))
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat_name, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_wcyl(sc, wx, wz, y_bot, y_top, radius, mat_name, segs=16, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = sc.to_local(wx, y_bot, wz)
    _, _, lz1 = sc.to_local(wx, y_top, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat_name, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom)


def add_wtri(sc, p0, p1, p2, mat_name):
    sc.mesh.add_tri_world(sc.to_local(*p0), sc.to_local(*p1), sc.to_local(*p2), mat_name)


def add_wquad(sc, pts_world, mat_name, uv_scale=None, smooth=False, force_up=False):
    pts_l = [sc.to_local(p[0], p[1], p[2]) for p in pts_world]
    if len(pts_l) == 4:
        sc.mesh.add_quad_auto_uv(pts_l[0], pts_l[1], pts_l[2], pts_l[3], mat_name, uv_scale=uv_scale, smooth=smooth, force_up=force_up)
    else:
        sc.mesh.add_poly_world(pts_l, mat_name, smooth=smooth)


def add_quad_out(sc, p0, p1, p2, p3, out_nx_w, out_nz_w, mat_name, uv_scale=2.0):
    """Emit a quad in world coords with outward horizontal normal guaranteed to match (out_nx_w, out_nz_w)."""
    # World normal via cross product of (p1-p0) x (p3-p0)
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pts = (p0, p1, p2, p3) if (nx * out_nx_w + nz * out_nz_w) >= 0.0 else (p0, p3, p2, p1)
    locs = [sc.to_local(*p) for p in pts]
    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat_name, uv_scale=uv_scale)


def add_sloped_roof_quad(sc, p0, p1, p2, p3, mat_name, uv_m=2.5):
    """Emit upward-facing sloped roof quad with meter-scaled UVs."""
    locs = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pts = (p0, p1, p2, p3) if nz >= 0 else (p0, p3, p2, p1)
    w_u = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) / uv_m
    w_v = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) / uv_m
    idxs = [sc.mesh.add_vert(*sc.to_local(*p)) for p in pts]
    sc.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], smooth=False)


def add_sloped_tri(sc, p0, p1, p2, mat_name, uv_m=2.5):
    """Emit upward-facing sloped roof triangle."""
    locs = [sc.to_local(*p) for p in (p0, p1, p2)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pts = (p0, p1, p2) if nz >= 0 else (p0, p2, p1)
    w_u = math.hypot(pts[1][0] - pts[0][0], pts[1][2] - pts[0][2]) / uv_m
    idxs = [sc.mesh.add_vert(*sc.to_local(*p)) for p in pts]
    sc.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (w_u, 0), (0.5 * w_u, 1.5)], smooth=False)


def add_hip_roof(sc, x0, x1, z0, z1, y_eave, h_roof, ridge_x=None, ridge_frac=0.42, mat_name="palais_roof_slate_de", overhang=0.45, ridge_mat=None):
    """True 4-sided sloped hipped roof with overhanging eaves, ridge beam & fascia trim."""
    ex0, ex1 = x0 - overhang, x1 + overhang
    ez0, ez1 = z0 - overhang, z1 + overhang
    lx = ex1 - ex0
    lz = ez1 - ez0
    y_e = y_eave - 0.12
    y_r = y_eave + h_roof
    cx = 0.5 * (ex0 + ex1)
    cz = 0.5 * (ez0 + ez1)
    use_x = (lx >= lz) if ridge_x is None else bool(ridge_x)
    if use_x:
        # Ridge runs along X
        half_r = 0.5 * lx * (1.0 - ridge_frac * 2.0)
        if half_r < 0.3:
            rx0 = rx1 = cx
        else:
            rx0, rx1 = cx - half_r, cx + half_r
        # North slope (z=ez0)
        add_sloped_roof_quad(sc, (ex0, y_e, ez0), (ex1, y_e, ez0), (rx1, y_r, cz), (rx0, y_r, cz), mat_name)
        # South slope (z=ez1)
        add_sloped_roof_quad(sc, (ex1, y_e, ez1), (ex0, y_e, ez1), (rx0, y_r, cz), (rx1, y_r, cz), mat_name)
        # West & East hip triangles
        add_sloped_tri(sc, (ex0, y_e, ez1), (ex0, y_e, ez0), (rx0, y_r, cz), mat_name)
        add_sloped_tri(sc, (ex1, y_e, ez0), (ex1, y_e, ez1), (rx1, y_r, cz), mat_name)
        # Ridge beam
        if ridge_mat:
            add_wbox(sc, rx0 - 0.1, rx1 + 0.1, cz - 0.28, cz + 0.28, y_r - 0.05, y_r + 0.28, ridge_mat, uv_scale=2.0)
        # Eave fascia trim on N/S
        add_wbox(sc, ex0 - 0.05, ex1 + 0.05, ez0 - 0.12, ez0 + 0.10, y_e - 0.18, y_e + 0.05, "palais_dark_stone_de", uv_scale=2.0)
        add_wbox(sc, ex0 - 0.05, ex1 + 0.05, ez1 - 0.10, ez1 + 0.12, y_e - 0.18, y_e + 0.05, "palais_dark_stone_de", uv_scale=2.0)
    else:
        # Ridge runs along Z
        half_r = 0.5 * lz * (1.0 - ridge_frac * 2.0)
        if half_r < 0.3:
            rz0 = rz1 = cz
        else:
            rz0, rz1 = cz - half_r, cz + half_r
        add_sloped_roof_quad(sc, (ex0, y_e, ez1), (ex0, y_e, ez0), (cx, y_r, rz0), (cx, y_r, rz1), mat_name)
        add_sloped_roof_quad(sc, (ex1, y_e, ez0), (ex1, y_e, ez1), (cx, y_r, rz1), (cx, y_r, rz0), mat_name)
        add_sloped_tri(sc, (ex0, y_e, ez0), (ex1, y_e, ez0), (cx, y_r, rz0), mat_name)
        add_sloped_tri(sc, (ex1, y_e, ez1), (ex0, y_e, ez1), (cx, y_r, rz1), mat_name)
        if ridge_mat:
            add_wbox(sc, cx - 0.28, cx + 0.28, rz0 - 0.1, rz1 + 0.1, y_r - 0.05, y_r + 0.28, ridge_mat, uv_scale=2.0)
        add_wbox(sc, ex0 - 0.12, ex0 + 0.10, ez0 - 0.05, ez1 + 0.05, y_e - 0.18, y_e + 0.05, "palais_dark_stone_de", uv_scale=2.0)
        add_wbox(sc, ex1 - 0.10, ex1 + 0.12, ez0 - 0.05, ez1 + 0.05, y_e - 0.18, y_e + 0.05, "palais_dark_stone_de", uv_scale=2.0)


def add_mansard_roof(sc, x0, x1, z0, z1, y_eave, h_low, h_top, mat_low="palais_roof_slate_de", mat_top="palais_copper_de", inset=3.2):
    """True sloped mansard roof: steep lower slate slope, flat/hip upper crown + copper ridges."""
    y_e = y_eave - 0.15
    y_m = y_eave + h_low
    y_t = y_eave + h_low + h_top
    # Lower steep slopes (all 4 sides)
    add_sloped_roof_quad(sc, (x0, y_e, z0), (x1, y_e, z0), (x1 - inset, y_m, z0 + inset), (x0 + inset, y_m, z0 + inset), mat_low)
    add_sloped_roof_quad(sc, (x1, y_e, z1), (x0, y_e, z1), (x0 + inset, y_m, z1 - inset), (x1 - inset, y_m, z1 - inset), mat_low)
    add_sloped_roof_quad(sc, (x0, y_e, z1), (x0, y_e, z0), (x0 + inset, y_m, z0 + inset), (x0 + inset, y_m, z1 - inset), mat_low)
    add_sloped_roof_quad(sc, (x1, y_e, z0), (x1, y_e, z1), (x1 - inset, y_m, z1 - inset), (x1 - inset, y_m, z0 + inset), mat_low)
    # Upper gentle crown slopes to ridge
    add_hip_roof(sc, x0 + inset, x1 - inset, z0 + inset, z1 - inset, y_m, h_top, ridge_frac=0.28, mat_name=mat_top, overhang=0.0, ridge_mat=mat_top)
    # Cornice bands
    add_wbox(sc, x0 - 0.25, x1 + 0.25, z0 - 0.25, z1 + 0.25, y_e, y_e + 0.28, "palais_trim_de", uv_scale=2.0)
    add_wbox(sc, x0 + inset - 0.15, x1 - inset + 0.15, z0 + inset - 0.15, z1 - inset + 0.15, y_m - 0.15, y_m + 0.15, "palais_copper_de", uv_scale=2.0)


def add_tex_quad_out(sc, p0, p1, p2, p3, out_nx_w, out_nz_w, tex_key):
    """Emit a textured 0..1 UV quad guaranteed to face outward (out_nx_w, out_nz_w)."""
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pts = (p0, p1, p2, p3) if (nx * out_nx_w + nz * out_nz_w) >= 0.0 else (p0, p3, p2, p1)
    locs = [sc.to_local(*p) for p in pts]
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], tex_key, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def make_wide_sign_tex(sc, text, bg_rgb=(16, 20, 30), fg_rgb=(255, 224, 96), W=1024, H=96, border_w=5):
    """Create a crisp wide PIL fascia sign texture (baseline SOF0 JPEG) and register it on mat_bank."""
    from PIL import Image, ImageDraw
    mb = sc.mat_bank
    key = "ShopSign_wide_" + __import__("hashlib").md5(f"{text}|{bg_rgb}|{fg_rgb}|{W}|{H}|{border_w}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    im = Image.new("RGB", (W, H), tuple(int(c) for c in bg_rgb))
    dr = ImageDraw.Draw(im)
    if border_w > 0:
        for b in range(border_w):
            dr.rectangle([b, b, W - 1 - b, H - 1 - b], outline=tuple(int(c) for c in fg_rgb))
    n = len(text)
    fsize = int(H * (0.72 if n <= 12 else (0.60 if n <= 18 else 0.48)))
    # Cycle 5: auto-fit font so long/short banners always fit inside 88% width and 76% height
    while fsize > 14:
        font = _load_font_crisp(fsize)
        bbox = dr.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if tw <= W * 0.88 and th <= H * 0.76:
            break
        fsize = max(14, int(fsize * 0.92))
    font = _load_font_crisp(fsize)
    bbox = dr.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (W - tw) // 2 - bbox[0]
    ty = (H - th) // 2 - bbox[1]
    dr.text((tx, ty), text, fill=tuple(int(c) for c in fg_rgb), font=font)
    import mapkit.core as _mkcore
    _mkcore._save_baseline_jpeg(im, path, quality=92)
    return key


def make_vertical_sign_tex(sc, text, bg_rgb=(8, 14, 26), fg_rgb=(255, 236, 118), W=160, H=800, border_w=5):
    """Cycle 5: portrait blade-sign texture with stacked centred letters (top-to-bottom reading)."""
    from PIL import Image, ImageDraw
    mb = sc.mat_bank
    key = "ShopSign_vert_" + __import__("hashlib").md5(f"{text}|{bg_rgb}|{fg_rgb}|{W}|{H}|{border_w}".encode("utf-8")).hexdigest()[:10]
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    im = Image.new("RGB", (W, H), tuple(int(c) for c in bg_rgb))
    dr = ImageDraw.Draw(im)
    if border_w > 0:
        for b in range(border_w):
            dr.rectangle([b, b, W - 1 - b, H - 1 - b], outline=tuple(int(c) for c in fg_rgb))
    n = max(1, len(text))
    cell_h = (H - 26.0) / float(n)
    fsize = int(min(W * 0.76, cell_h * 0.84))
    font = _load_font_crisp(fsize)
    for idx_c, ch in enumerate(text):
        bbox = dr.textbbox((0, 0), ch, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if tw > W * 0.84:
            f2 = max(12, int(fsize * (W * 0.84) / max(1, tw)))
            font_c = _load_font_crisp(f2)
            bbox = dr.textbbox((0, 0), ch, font=font_c)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        else:
            font_c = font
        tx = (W - tw) // 2 - bbox[0]
        cy_c = 13.0 + cell_h * (idx_c + 0.5)
        ty = int(cy_c - th * 0.5) - bbox[1]
        dr.text((tx, ty), ch, fill=tuple(int(c) for c in fg_rgb), font=font_c)
    import mapkit.core as _mkcore
    _mkcore._save_baseline_jpeg(im, path, quality=92)
    return key


def add_curved_gable(sc, cx, z_front, thickness, y_base, half_w, height, mat_body="cream_stucco_de", mat_trim="yellow_trim_de"):
    """Sculpted wavy Baroque/Jugendstil gable with true concave-convex volute cheeks, curved trim ribbons,
    spiral volute scroll bosses & octagonal oculus. Cycle 4: natural cubic-spline resampled silhouette (23 smooth bands)."""
    # Control points of normalized left-half profile from outer base (1,0) up to apex (0,1): S-curve volute silhouette
    ctrl = [
        (1.000, 0.000), (0.985, 0.095), (0.920, 0.175), (0.790, 0.235), (0.655, 0.310),
        (0.595, 0.420), (0.635, 0.525), (0.575, 0.630), (0.445, 0.715), (0.365, 0.785),
        (0.340, 0.875), (0.235, 0.935), (0.115, 0.965), (0.000, 1.000),
    ]
    # Natural cubic spline x(y) -> smooth 23-sample profile (no straight chords)
    ys_c = numpy.array([p[1] for p in ctrl], dtype=float)
    xs_c = numpy.array([p[0] for p in ctrl], dtype=float)
    nc = len(ys_c)
    hh = numpy.diff(ys_c)
    Am = numpy.zeros((nc, nc))
    bm = numpy.zeros(nc)
    Am[0, 0] = 1.0
    Am[-1, -1] = 1.0
    for i in range(1, nc - 1):
        Am[i, i - 1] = hh[i - 1]
        Am[i, i] = 2.0 * (hh[i - 1] + hh[i])
        Am[i, i + 1] = hh[i]
        bm[i] = 3.0 * ((xs_c[i + 1] - xs_c[i]) / hh[i] - (xs_c[i] - xs_c[i - 1]) / hh[i - 1])
    cm = numpy.linalg.solve(Am, bm)
    def _spline_x(yv):
        i = int(numpy.searchsorted(ys_c, yv) - 1)
        i = max(0, min(nc - 2, i))
        hseg = ys_c[i + 1] - ys_c[i]
        t = (yv - ys_c[i]) / hseg
        bcoef = (xs_c[i + 1] - xs_c[i]) / hseg - hseg * (2.0 * cm[i] + cm[i + 1]) / 3.0
        dcoef = (cm[i + 1] - cm[i]) / (3.0 * hseg)
        return float(xs_c[i] + bcoef * (yv - ys_c[i]) + cm[i] * (yv - ys_c[i]) ** 2 + dcoef * (yv - ys_c[i]) ** 3)
    n_pts = 29
    prof = [(max(0.0, _spline_x(k / (n_pts - 1))), k / (n_pts - 1)) for k in range(n_pts)]
    prof[0] = (1.0, 0.0)
    prof[-1] = (0.0, 1.0)
    zb = z_front + thickness
    n = len(prof)
    # Banded solid body: each band is a horizontal slab trap between |x| = fx*half_w at adjacent profile heights
    for i in range(n - 1):
        fx0, fy0 = prof[i]
        fx1, fy1 = prof[i + 1]
        ya, yb = y_base + fy0 * height, y_base + fy1 * height
        xl0, xr0 = cx - fx0 * half_w, cx + fx0 * half_w
        xl1, xr1 = cx - fx1 * half_w, cx + fx1 * half_w
        # Front face (facing FES = -Z)
        add_quad_out(sc, (xl0, ya, z_front), (xr0, ya, z_front), (xr1, yb, z_front), (xl1, yb, z_front), 0.0, -1.0, mat_body, uv_scale=2.5)
        # Back face (facing roof +Z)
        add_quad_out(sc, (xr0, ya, zb), (xl0, ya, zb), (xl1, yb, zb), (xr1, yb, zb), 0.0, 1.0, mat_body, uv_scale=2.5)
        # Flat horizontal top cap of this band (cheek ledge) connecting outer profile steps
        add_sloped_roof_quad(sc, (xl1, yb, z_front), (xl0, yb, z_front), (xl0, yb, zb), (xl1, yb, zb), mat_trim)
        add_sloped_roof_quad(sc, (xr0, yb, z_front), (xr1, yb, z_front), (xr1, yb, zb), (xr0, yb, zb), mat_trim)
    # Curved pale trim ribbon following the concave-convex volute silhouette (proud 0.07m in Z)
    rw = 0.20  # half ribbon width in XY
    zt = z_front - 0.07
    zb_t = z_front + 0.06
    def ribbon_quad(xa, ya, xb, yb, side):
        dx, dy = xb - xa, yb - ya
        dl = math.hypot(dx, dy) or 1.0
        px, py = -dy / dl, dx / dl
        p0 = (xa - px * rw, ya - py * rw, zt)
        p1 = (xb - px * rw, yb - py * rw, zt)
        p2 = (xb + px * rw, yb + py * rw, zt)
        p3 = (xa + px * rw, ya + py * rw, zt)
        add_quad_out(sc, p0, p1, p2, p3, 0.0, -1.0, mat_trim, uv_scale=2.0)
        q0 = (xa - px * rw, ya - py * rw, zb_t)
        q1 = (xb - px * rw, yb - py * rw, zb_t)
        q2 = (xb + px * rw, yb + py * rw, zb_t)
        q3 = (xa + px * rw, ya + py * rw, zb_t)
        add_quad_out(sc, q0, q1, q2, q3, 0.0, -1.0, mat_trim, uv_scale=2.0)
    for sg in (-1, 1):
        for i in range(n - 1):
            xa = cx + sg * prof[i][0] * half_w
            ya = y_base + prof[i][1] * height
            xb = cx + sg * prof[i + 1][0] * half_w
            yb = y_base + prof[i + 1][1] * height
            ribbon_quad(xa, ya, xb, yb, sg)
    # Cycle 4/5: Smooth 16-segment Spiral volute scroll bosses (double raised concentric rings + gilded stud bosses)
    for sg in (-1, 1):
        for fx_s, fy_s, rad_s in ((0.595, 0.420, 0.27), (0.355, 0.790, 0.20)):
            scx, scy = cx + sg * fx_s * half_w, y_base + fy_s * height
            z_b0 = z_front - 0.095
            n_sc = 16
            ang_off = math.pi / 16.0
            ring_pts = [(scx + math.cos(2 * math.pi * k / n_sc + ang_off) * rad_s,
                         scy + math.sin(2 * math.pi * k / n_sc + ang_off) * rad_s) for k in range(n_sc)]
            # Outer spiral scroll band (r 0.62..1.00)
            for k in range(n_sc):
                a = ring_pts[k]
                b = ring_pts[(k + 1) % n_sc]
                ai = (scx + (a[0] - scx) * 0.62, scy + (a[1] - scy) * 0.62)
                bi = (scx + (b[0] - scx) * 0.62, scy + (b[1] - scy) * 0.62)
                add_quad_out(sc, (ai[0], ai[1], z_b0), (bi[0], bi[1], z_b0), (b[0], b[1], z_b0), (a[0], a[1], z_b0), 0.0, -1.0, mat_trim, uv_scale=1.8)
                # Inner spiral scroll band (r 0.34..0.55), proud 0.025m for deep relief
                qi0 = (scx + (a[0] - scx) * 0.34, scy + (a[1] - scy) * 0.34)
                qi1 = (scx + (b[0] - scx) * 0.34, scy + (b[1] - scy) * 0.34)
                qo0 = (scx + (a[0] - scx) * 0.55, scy + (a[1] - scy) * 0.55)
                qo1 = (scx + (b[0] - scx) * 0.55, scy + (b[1] - scy) * 0.55)
                add_quad_out(sc, (qi0[0], qi0[1], z_b0 - 0.025), (qi1[0], qi1[1], z_b0 - 0.025),
                             (qo1[0], qo1[1], z_b0 - 0.025), (qo0[0], qo0[1], z_b0 - 0.025), 0.0, -1.0, mat_trim, uv_scale=1.8)
            # Raised central stud boss (stucco dome) + gilded brass eye
            zboss = z_b0 - 0.05
            for k in range(n_sc):
                add_tri_out(sc, (scx, scy, zboss),
                            (scx + (ring_pts[k][0] - scx) * 0.33, scy + (ring_pts[k][1] - scy) * 0.33, zboss),
                            (scx + (ring_pts[(k + 1) % n_sc][0] - scx) * 0.33, scy + (ring_pts[(k + 1) % n_sc][1] - scy) * 0.33, zboss),
                            0.0, -1.0, mat_body)
            for k in range(n_sc):
                add_tri_out(sc, (scx, scy, zboss - 0.03),
                            (scx + (ring_pts[k][0] - scx) * 0.16, scy + (ring_pts[k][1] - scy) * 0.16, zboss - 0.03),
                            (scx + (ring_pts[(k + 1) % n_sc][0] - scx) * 0.16, scy + (ring_pts[(k + 1) % n_sc][1] - scy) * 0.16, zboss - 0.03),
                            0.0, -1.0, "brass_accent_de")
    # Sculpted central oculus cartouche (12-gon radial disc) + finial
    ocy = y_base + height * 0.58
    orad = min(0.62, half_w * 0.20)
    zc = z_front - 0.10
    # 12-sided oculus frame & glass built from radial triangles facing north (-Z)
    n_oc = 12
    o_pts = [(cx + math.cos(2 * math.pi * k / n_oc + math.pi / 12) * orad, ocy + math.sin(2 * math.pi * k / n_oc + math.pi / 12) * orad) for k in range(n_oc)]
    for k in range(n_oc):
        a = o_pts[k]
        b = o_pts[(k + 1) % n_oc]
        add_tri_out(sc, (cx, ocy, zc), (a[0], a[1], zc), (b[0], b[1], zc), 0.0, -1.0, "DarkMetalFrameDE")
        gi = 0.74
        ag = (cx + (a[0] - cx) * gi, ocy + (a[1] - ocy) * gi)
        bg = (cx + (b[0] - cx) * gi, ocy + (b[1] - ocy) * gi)
        add_tri_out(sc, (cx, ocy, zc - 0.03), (ag[0], ag[1], zc - 0.03), (bg[0], bg[1], zc - 0.03), 0.0, -1.0, "THA7WindowAtlasDE")
        # frame spokes between inner and outer radii
        add_quad_out(sc,
                     (a[0], a[1], zc - 0.05), (b[0], b[1], zc - 0.05),
                     (bg[0], bg[1], zc - 0.05), (ag[0], ag[1], zc - 0.05),
                     0.0, -1.0, mat_trim, uv_scale=1.8)
    # Sculpted crest palmette above oculus (3 raised stone leaves)
    for k_l, off_l in ((-1, -0.34), (0, 0.0), (1, 0.34)):
        ly0 = ocy + orad + 0.12
        add_tri_out(sc, (cx + off_l - 0.13, ly0, zc - 0.04), (cx + off_l + 0.13, ly0, zc - 0.04),
                    (cx + off_l * 1.25, ly0 + 0.52, zc - 0.04), 0.0, -1.0, mat_trim)
    # Top finial pedestal + copper orb + brass spike
    add_wbox(sc, cx - 0.30, cx + 0.30, z_front - 0.12, z_front + 0.25, y_base + height, y_base + height + 0.55, mat_trim, uv_scale=2.0)
    add_wcyl(sc, cx, z_front + 0.06, y_base + height + 0.55, y_base + height + 1.05, 0.20, "brass_accent_de", segs=8, cap_top=True)
    add_wcyl(sc, cx, z_front + 0.06, y_base + height + 1.05, y_base + height + 1.85, 0.055, "brass_accent_de", segs=6, cap_top=True)


def _add_tram_rails(sc, gt, bounds):
    """Embed FSB tram rails as higher-contrast RM_TramRailSteel decal strips conforming to roadway surface."""
    x0, x1, z0, z1 = bounds
    added = 0
    road_mats = {0, 2, 3, 10}
    for rail in gt["fsb"].get("tram_rails", []):
        pts = rail.get("pts") or []
        for i in range(len(pts) - 1):
            ax0, _, az0 = pts[i]
            ax1, _, az1 = pts[i + 1]
            if not (x0 < ax0 < x1 and z0 < az0 < z1 and x0 < ax1 < x1 and z0 < az1 < z1):
                continue
            # Require track centerline to lie on paved roadway/cobbled tram bed (mat 0/2/3/10)
            mx_c, mz_c = 0.5 * (ax0 + ax1), 0.5 * (az0 + az1)
            center_ok = any(
                any(h[0] in (0, 2, 3, 10) for h in sc.fsb.hits_at(qx, qz))
                for qx, qz in ((ax0, az0), (ax1, az1), (mx_c, mz_c))
            )
            if not center_ok:
                continue
            dx, dz = ax1 - ax0, az1 - az0
            L = math.hypot(dx, dz)
            if L < 0.25:
                continue
            ux, uz = dx / L, dz / L
            px_, pz_ = -uz, ux
            for side_off in (-0.72, 0.72):  # standard 1.435 m gauge pair
                hw = 0.048
                c0x, c0z = ax0 + px_ * side_off, az0 + pz_ * side_off
                c1x, c1z = ax1 + px_ * side_off, az1 + pz_ * side_off
                cs = [
                    (c0x + px_ * hw, c0z + pz_ * hw),
                    (c0x - px_ * hw, c0z - pz_ * hw),
                    (c1x - px_ * hw, c1z - pz_ * hw),
                    (c1x + px_ * hw, c1z + pz_ * hw),
                ]
                ys = []
                ok_corners = True
                for qx, qz in cs:
                    hits = sc.fsb.hits_at(qx, qz)
                    m0 = [h[1] for h in hits if h[0] == 0]
                    if m0:
                        # Exact GM_ASPHALT elevation matching audit's RM decal lift gate (+0.020 m)
                        ys.append(max(m0) + 0.020)
                    else:
                        paved = [h[1] for h in hits if h[0] in (2, 3, 10)]
                        if not paved:
                            ok_corners = False
                            break
                        ys.append(max(paved) + 0.020)
                if not ok_corners:
                    continue
                # Reject segments spanning vertical step/ramp discontinuity
                if max(ys) - min(ys) > 0.18:
                    continue
                locs = [sc.to_local(cs[k][0], ys[k], cs[k][1]) for k in range(4)]
                sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_TramRailSteel", force_up=True)
                added += 1
    return added


def add_graded_surface(sc, x0, x1, z0, z1, mat_name, lift=0.15, nx=2, nz=10, skirt=0.95, uv_m=3.0):
    """Emit a terrain-conforming graded paving/lawn slab (top + buried perimeter skirts) with zero steps."""
    dx = (x1 - x0) / nx
    dz = (z1 - z0) / nz
    def sy(ix, iz):
        wx = x0 + ix * dx
        wz = z0 + iz * dz
        return sc.ground_y(wx, wz) + lift
    # Top quads
    for ix in range(nx):
        for iz in range(nz):
            xa, xb = x0 + ix * dx, x0 + (ix + 1) * dx
            za, zb = z0 + iz * dz, z0 + (iz + 1) * dz
            add_sloped_roof_quad(sc, (xa, sy(ix, iz), za), (xb, sy(ix + 1, iz), za), (xb, sy(ix + 1, iz + 1), zb), (xa, sy(ix, iz + 1), zb), mat_name, uv_m=uv_m)
    # Perimeter buried skirts (west/east along z, north/south along x)
    for iz in range(nz):
        za, zb = z0 + iz * dz, z0 + (iz + 1) * dz
        add_quad_out(sc, (x0, sy(0, iz + 1) - skirt, zb), (x0, sy(0, iz + 1), zb), (x0, sy(0, iz), za), (x0, sy(0, iz) - skirt, za), -1.0, 0.0, mat_name, uv_scale=2.5)
        add_quad_out(sc, (x1, sy(nx, iz) - skirt, za), (x1, sy(nx, iz), za), (x1, sy(nx, iz + 1), zb), (x1, sy(nx, iz + 1) - skirt, zb), 1.0, 0.0, mat_name, uv_scale=2.5)
    for ix in range(nx):
        xa, xb = x0 + ix * dx, x0 + (ix + 1) * dx
        add_quad_out(sc, (xa, sy(ix, 0) - skirt, z0), (xa, sy(ix, 0), z0), (xb, sy(ix + 1, 0), z0), (xb, sy(ix + 1, 0) - skirt, z0), 0.0, -1.0, mat_name, uv_scale=2.5)
        add_quad_out(sc, (xb, sy(ix + 1, nz) - skirt, z1), (xb, sy(ix + 1, nz), z1), (xa, sy(ix, nz), z1), (xa, sy(ix, nz) - skirt, z1), 0.0, 1.0, mat_name, uv_scale=2.5)


def ground_bounds(sc, x0, x1, z0, z1):
    ys = []
    for fx in (0.0, 0.5, 1.0):
        for fz in (0.0, 0.5, 1.0):
            ys.append(sc.ground_y(x0 + (x1 - x0) * fx, z0 + (z1 - z0) * fz))
    return min(ys), sum(ys) / len(ys), max(ys)


def add_tri_out(sc, p0, p1, p2, out_nx_w, out_nz_w, mat_name, uvs=None):
    """Emit a world triangle with outward horizontal normal matching (out_nx_w, out_nz_w)."""
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * out_nx_w + nz * out_nz_w >= 0.0:
        locs = [sc.to_local(*p) for p in (p0, p1, p2)]
        idxs = [sc.mesh.add_vert(*p) for p in locs]
        sc.mesh.add_face(idxs, mat_name, uvs=uvs or [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)], smooth=False)
    else:
        locs = [sc.to_local(*p) for p in (p0, p2, p1)]
        idxs = [sc.mesh.add_vert(*p) for p in locs]
        u = uvs or [(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)]
        sc.mesh.add_face(idxs, mat_name, uvs=[u[0], u[2], u[1]], smooth=False)


def add_true_arched_window(sc, face, wx, wz, y_c, w, h, mat_glass="glass_atrium_de", mat_trim="palais_trim_de", mat_sill="palais_dark_stone_de"):
    """True arched facade window with curved semicircular top, recessed glass, jamb trim, keystone & projecting sill."""
    depth = 0.22
    half_w = w * 0.5
    rect_h = h - half_w * 0.85
    y_bot = y_c - h * 0.5
    y_spring = y_bot + rect_h
    arch_r = half_w
    if face in ("N", "S"):
        sgn = -1.0 if face == "N" else 1.0
        zf = wz + sgn * depth
        # Rectangular lower glass panel (outward single-sided quad + frame surround)
        add_quad_out(sc, (wx - half_w, y_bot, zf), (wx + half_w, y_bot, zf), (wx + half_w, y_spring + 0.05, zf), (wx - half_w, y_spring + 0.05, zf), 0.0, sgn, mat_glass, uv_scale=2.0)
        # Jamb trim (2 outward quads)
        zt = wz + sgn * (depth + 0.06)
        add_quad_out(sc, (wx - half_w - 0.20, y_bot, zt), (wx - half_w, y_bot, zt), (wx - half_w, y_spring, zt), (wx - half_w - 0.20, y_spring, zt), 0.0, sgn, mat_trim, uv_scale=2.0)
        add_quad_out(sc, (wx + half_w, y_bot, zt), (wx + half_w + 0.20, y_bot, zt), (wx + half_w + 0.20, y_spring, zt), (wx + half_w, y_spring, zt), 0.0, sgn, mat_trim, uv_scale=2.0)
        # Projecting 3D sill
        add_wbox(sc, wx - half_w - 0.26, wx + half_w + 0.26, min(wz + sgn * 0.04, zf + sgn * 0.14), max(wz + sgn * 0.04, zf + sgn * 0.14), y_bot - 0.20, y_bot + 0.02, mat_sill, uv_scale=2.0)
        # Semicircular arched head (glass fan + 5-seg masonry arch ring, single-sided outward)
        n_seg = 5
        zf_g = zf - sgn * 0.02
        arch_pts_glass = [(wx - math.cos(math.pi * k / n_seg) * half_w, y_spring + math.sin(math.pi * k / n_seg) * arch_r, zf_g) for k in range(n_seg + 1)]
        c_pt = (wx, y_spring, zf_g)
        for k in range(n_seg):
            add_tri_out(sc, c_pt, arch_pts_glass[k], arch_pts_glass[k + 1], 0.0, sgn, mat_glass)
        for k in range(n_seg):
            a0 = math.pi * k / n_seg
            a1 = math.pi * (k + 1) / n_seg
            x0i, y0i = wx - math.cos(a0) * half_w, y_spring + math.sin(a0) * arch_r
            x1i, y1i = wx - math.cos(a1) * half_w, y_spring + math.sin(a1) * arch_r
            x0o, y0o = wx - math.cos(a0) * (half_w + 0.22), y_spring + math.sin(a0) * (arch_r + 0.22)
            x1o, y1o = wx - math.cos(a1) * (half_w + 0.22), y_spring + math.sin(a1) * (arch_r + 0.22)
            add_quad_out(sc, (x0o, y0o, zt), (x1o, y1o, zt), (x1i, y1i, zt), (x0i, y0i, zt), 0.0, sgn, mat_trim, uv_scale=2.0)
        # Keystone relief (outward quad)
        add_quad_out(sc, (wx - 0.20, y_spring + arch_r - 0.05, zt), (wx + 0.20, y_spring + arch_r - 0.05, zt), (wx + 0.20, y_spring + arch_r + 0.42, zt), (wx - 0.20, y_spring + arch_r + 0.42, zt), 0.0, sgn, mat_trim, uv_scale=2.0)
    else:
        sgn = 1.0 if face == "E" else -1.0
        xf = wx + sgn * depth
        add_quad_out(sc, (xf, y_bot, wz - half_w), (xf, y_bot, wz + half_w), (xf, y_spring + 0.05, wz + half_w), (xf, y_spring + 0.05, wz - half_w), sgn, 0.0, mat_glass, uv_scale=2.0)
        xt = wx + sgn * (depth + 0.06)
        add_quad_out(sc, (xt, y_bot, wz - half_w - 0.20), (xt, y_bot, wz - half_w), (xt, y_spring, wz - half_w), (xt, y_spring, wz - half_w - 0.20), sgn, 0.0, mat_trim, uv_scale=2.0)
        add_quad_out(sc, (xt, y_bot, wz + half_w), (xt, y_bot, wz + half_w + 0.20), (xt, y_spring, wz + half_w + 0.20), (xt, y_spring, wz + half_w), sgn, 0.0, mat_trim, uv_scale=2.0)
        add_wbox(sc, min(wx + sgn * 0.04, xf + sgn * 0.14), max(wx + sgn * 0.04, xf + sgn * 0.14), wz - half_w - 0.26, wz + half_w + 0.26, y_bot - 0.20, y_bot + 0.02, mat_sill, uv_scale=2.0)
        n_seg = 5
        xf_g = xf - sgn * 0.02
        c_pt = (xf_g, y_spring, wz)
        arc_pts = [(xf_g, y_spring + math.sin(math.pi * k / n_seg) * arch_r, wz - math.cos(math.pi * k / n_seg) * half_w) for k in range(n_seg + 1)]
        for k in range(n_seg):
            add_tri_out(sc, c_pt, arc_pts[k], arc_pts[k + 1], sgn, 0.0, mat_glass)
            a0, a1 = math.pi * k / n_seg, math.pi * (k + 1) / n_seg
            y0i, y1i = y_spring + math.sin(a0) * arch_r, y_spring + math.sin(a1) * arch_r
            z0i, z1i = wz - math.cos(a0) * half_w, wz - math.cos(a1) * half_w
            y0o, y1o = y_spring + math.sin(a0) * (arch_r + 0.22), y_spring + math.sin(a1) * (arch_r + 0.22)
            z0o, z1o = wz - math.cos(a0) * (half_w + 0.22), wz - math.cos(a1) * (half_w + 0.22)
            add_quad_out(sc, (xt, y0o, z0o), (xt, y1o, z1o), (xt, y1i, z1i), (xt, y0i, z0i), sgn, 0.0, mat_trim, uv_scale=2.0)
        add_quad_out(sc, (xt, y_spring + arch_r - 0.05, wz - 0.20), (xt, y_spring + arch_r - 0.05, wz + 0.20), (xt, y_spring + arch_r + 0.42, wz + 0.20), (xt, y_spring + arch_r + 0.42, wz - 0.20), sgn, 0.0, mat_trim, uv_scale=2.0)


def add_safe_stvo_sign(sc, px, pz, yaw, code, height=2.2, with_pole=True):
    """Ground-anchored German StVO traffic sign (immune to mapkit anchor_y clamp bug)."""
    if sc.is_asphalt(px, pz):
        return
    gy = sc.ground_y(px, pz)
    if with_pole:
        add_wcyl(sc, px, pz, gy - 0.9, gy + height + 0.10, 0.032, "GalvSteelDE", segs=8)
    rad = math.radians(yaw)
    fx, fz = math.cos(rad), math.sin(rad)
    rx, rz = -fz, fx
    pw = 0.68
    ph = 0.68
    cy = gy + height - 0.40
    d = 0.025
    c_l = sc.to_local(px, cy, pz)
    lx, ly = c_l[0], c_l[1]
    sfx, sfy = fx, -fz
    srx, sry = rx, -rz
    hw, hh = pw * 0.5, ph * 0.5
    z_f = (cy + hh) - sc.anchor_y
    z_b = (cy - hh) - sc.anchor_y
    stvo_uv = {
        "Z205": (0.00, 0.50, 0.25, 1.00), "Z215": (0.25, 0.50, 0.50, 1.00),
        "Z274-30": (0.50, 0.50, 0.75, 1.00), "Z283": (0.75, 0.50, 1.00, 1.00),
        "Z350": (0.00, 0.00, 0.25, 0.50), "H": (0.25, 0.00, 0.50, 0.50),
        "Z101": (0.50, 0.00, 0.75, 0.50), "Z286": (0.75, 0.00, 1.00, 0.50),
    }
    u0, v0, u1, v1 = stvo_uv.get(code, (0.50, 0.00, 0.75, 0.50))
    # Viewer-right vector = (-sfy, sfx); place bottom-left on viewer-left side with outward winding (p_bl,p_br,p_tr,p_tl)
    rtx, rty = -sfy, sfx
    p_bl = (lx + sfx * d - rtx * hw, ly + sfy * d - rty * hw, z_b)
    p_br = (lx + sfx * d + rtx * hw, ly + sfy * d + rty * hw, z_b)
    p_tr = (lx + sfx * d + rtx * hw, ly + sfy * d + rty * hw, z_f)
    p_tl = (lx + sfx * d - rtx * hw, ly + sfy * d - rty * hw, z_f)
    # Single atlas cell mapped to square plate (matches props.STVO_ATLAS_UV; outward CCW winding)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_bl, p_br, p_tr, p_tl)], "StvoSignsAtlasDE",
                     uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], smooth=False)
    bd = -0.015
    q_bl = (lx + sfx * bd - rtx * hw, ly + sfy * bd - rty * hw, z_b)
    q_br = (lx + sfx * bd + rtx * hw, ly + sfy * bd + rty * hw, z_b)
    q_tr = (lx + sfx * bd + rtx * hw, ly + sfy * bd + rty * hw, z_f)
    q_tl = (lx + sfx * bd - rtx * hw, ly + sfy * bd - rty * hw, z_f)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (q_bl, q_tl, q_tr, q_br)], "SignBackDE",
                     uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)


def add_catenary_mast(sc, px, pz, yaw_rad=0.0, height=8.2, arm_len=4.6):
    """Tram catenary mast with cross-arm, insulators, and overhead contact wire span."""
    if sc.is_asphalt(px, pz):
        return
    gy = sc.ground_y(px, pz)
    add_wbox(sc, px - 0.28, px + 0.28, pz - 0.28, pz + 0.28, gy - 0.9, gy + 0.35, "concrete_conc", uv_scale=2.0)
    add_wcyl(sc, px, pz, gy + 0.30, gy + height, 0.14, "plinth_dark_de", segs=8)
    add_wcyl(sc, px, pz, gy + 0.30, gy + 2.2, 0.20, "plinth_dark_de", segs=8)
    # Horizontal arm
    cx_r, sx_r = math.cos(yaw_rad), math.sin(yaw_rad)
    def arm_pt(along, height_off):
        return (px + cx_r * along, gy + height_off, pz + sx_r * along)
    # Top bracket arm
    a0 = arm_pt(-0.15, height - 0.35)
    a1 = arm_pt(arm_len, height - 0.55)
    add_wbox(sc, min(a0[0], a1[0]) - 0.07, max(a0[0], a1[0]) + 0.07, min(a0[2], a1[2]) - 0.07, max(a0[2], a1[2]) + 0.07, min(a0[1], a1[1]), max(a0[1], a1[1]) + 0.14, "GalvSteelDE", uv_scale=2.0)
    # Diagonal brace
    b0 = arm_pt(0.0, height - 2.1)
    b1 = arm_pt(arm_len * 0.72, height - 0.55)
    add_wbox(sc, min(b0[0], b1[0]) - 0.05, max(b0[0], b1[0]) + 0.05, min(b0[2], b1[2]) - 0.05, max(b0[2], b1[2]) + 0.05, min(b0[1], b1[1]), max(b0[1], b1[1]) + 0.10, "GalvSteelDE", uv_scale=2.0)
    # Insulator + contact wire hanger
    tip = arm_pt(arm_len - 0.65, height - 0.62)
    add_wcyl(sc, tip[0], tip[2], gy + height - 1.75, gy + height - 0.55, 0.07, "concrete_conc", segs=8)
    return tip


def add_wire_span(sc, p0, p1, radius=0.035, mat_name="plinth_dark_de"):
    """Straight overhead tram contact wire segment between two world points."""
    # 3-sided thin triangular prism along span
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.2:
        return
    # perpendicular offset (horizontal)
    px, pz = -dz / max(0.1, math.hypot(dx, dz)), dx / max(0.1, math.hypot(dx, dz))
    r = radius
    a = sc.to_local(x0 + px * r, y0, z0 + pz * r)
    b = sc.to_local(x0 - px * r * 0.5, y0 - r, z0 - pz * r * 0.5)
    c = sc.to_local(x0 - px * r * 0.5, y0 + r, z0 - pz * r * 0.5)
    d = sc.to_local(x1 + px * r, y1, z1 + pz * r)
    e = sc.to_local(x1 - px * r * 0.5, y1 - r, z1 - pz * r * 0.5)
    f = sc.to_local(x1 - px * r * 0.5, y1 + r, z1 - pz * r * 0.5)
    for tri in ((a, b, d), (b, e, d), (b, c, e), (c, f, e), (c, a, f), (a, d, f)):
        idxs = [sc.mesh.add_vert(*v) for v in tri]
        sc.mesh.add_face(idxs, mat_name, uvs=[(0, 0), (1, 0), (0.5, 1)], smooth=False)


def shrink_rect_clear_full(sc, corners_raw, bbox, margin_m=1.2):
    """Shrink oriented rect until boundary, OBB interior & padded edge checks are clear of GM_ASPHALT."""
    cx = sum(p[0] for p in corners_raw) / len(corners_raw)
    cz = sum(p[1] for p in corners_raw) / len(corners_raw)
    for scale in (1.0, 0.95, 0.90, 0.85, 0.80, 0.74, 0.68, 0.60, 0.52, 0.44, 0.36, 0.30, 0.24):
        cand = [
            (
                max(bbox[0] + margin_m, min(bbox[1] - margin_m, cx + (p[0] - cx) * scale)),
                max(bbox[2] + margin_m, min(bbox[3] - margin_m, cz + (p[1] - cz) * scale)),
            )
            for p in corners_raw
        ]
        if kbk._poly_area_xz(cand) < 14.0:
            continue
        if kbk.rect_hits_asphalt(sc, cand, pad_m=1.0):
            continue
        oc, om = kbk.oriented_rect_from_poly(cand)
        ox = sum(p[0] for p in oc) / len(oc)
        oz = sum(p[1] for p in oc) / len(oc)
        L, W = float(om["length"]), float(om["width"])
        dx, dz = oc[1][0] - oc[0][0], oc[1][1] - oc[0][1]
        dl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / dl, dz / dl
        vx, vz = -uz, ux
        hits = False
        for su in (-0.48, -0.42, -0.24, 0.0, 0.24, 0.42, 0.48):
            for sv in (-0.48, -0.42, -0.24, 0.0, 0.24, 0.42, 0.48):
                wx = ox + su * L * ux + sv * W * vx
                wz = oz + su * L * uz + sv * W * vz
                if sc.is_asphalt(wx, wz):
                    hits = True
                    break
            if hits:
                break
        if not hits:
            rim_clear = True
            for hx, hz in cand:
                for (ddx, ddz) in ((0.35, 0), (-0.35, 0), (0, 0.35), (0, -0.35)):
                    if sc.is_asphalt(hx + ddx, hz + ddz):
                        rim_clear = False
                        break
                if not rim_clear:
                    break
            if rim_clear:
                return cand
    return None


def emit_face_windows_unique(sc, bh, fk, floors, bays, with_shop_ground=False, frame_mat="WhiteFrameDE", sill_mat=None, win_w_max=1.45, win_h_frac=0.58, shutter_mat=None, header_mat=None, emit_sill=True, min_y_bottom=0.0, min_y_bottom_fn=None):
    """Deduplicated crisp framed THA7 windows + 3D sills + optional shutters & header lintels on a single face."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]

    def pt_l(u, y, out_d):
        return sc.to_local(p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)

    margin = min(0.75, L * 0.08)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(win_w_max, bay_w * 0.54)
    win_h = min(1.60, fl_h * win_h_frac)
    start_fl = 1 if with_shop_ground else 0

    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.55
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        if y0 < float(min_y_bottom):
            continue
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            if min_y_bottom_fn is not None:
                try:
                    wxb = p0x + ux * cu + nx * 0.35
                    wzb = p0z + uz * cu + nz * 0.35
                    if y0 < float(min_y_bottom_fn(wxb, wzb)) - 0.35:
                        continue
                except Exception:
                    pass
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            # Outer frame slightly proud (+0.025m)
            sc.mesh.add_quad_auto_uv(
                pt_l(u0 - 0.075, y0 - 0.06, 0.025),
                pt_l(u1 + 0.075, y0 - 0.06, 0.025),
                pt_l(u1 + 0.075, y1 + 0.06, 0.025),
                pt_l(u0 - 0.075, y1 + 0.06, 0.025),
                frame_mat, uv_scale=2.0,
            )
            # Glass pane (THA7WindowAtlasDE)
            sc.mesh.add_quad_auto_uv(
                pt_l(u0, y0, 0.040),
                pt_l(u1, y0, 0.040),
                pt_l(u1, y1, 0.040),
                pt_l(u0, y1, 0.040),
                "THA7WindowAtlasDE", uv_scale=1.6,
            )
            if emit_sill:
                # Projecting 3D sill (+0.10m)
                sc.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.12, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.12, y0 - 0.06, 0.025),
                    pt_l(u1 + 0.12, y0 - 0.06, 0.105),
                    pt_l(u0 - 0.12, y0 - 0.06, 0.105),
                    sill_mat or frame_mat, uv_scale=2.0, force_up=True,
                )
            # Optional flanking louvred shutters (compact single quad each side)
            if shutter_mat and (bay_w > win_w + 0.55):
                sw = min(0.42, (bay_w - win_w) * 0.36)
                for su0, su1 in ((u0 - 0.10 - sw, u0 - 0.10), (u1 + 0.10, u1 + 0.10 + sw)):
                    sc.mesh.add_quad_auto_uv(
                        pt_l(su0, y0 - 0.02, 0.032),
                        pt_l(su1, y0 - 0.02, 0.032),
                        pt_l(su1, y1 + 0.04, 0.032),
                        pt_l(su0, y1 + 0.04, 0.032),
                        shutter_mat, uv_scale=2.0,
                    )
            # Optional classical window header / lintel cap
            if header_mat:
                sc.mesh.add_quad_auto_uv(
                    pt_l(u0 - 0.15, y1 + 0.06, 0.06),
                    pt_l(u1 + 0.15, y1 + 0.06, 0.06),
                    pt_l(u1 + 0.15, y1 + 0.24, 0.06),
                    pt_l(u0 - 0.15, y1 + 0.24, 0.06),
                    header_mat, uv_scale=2.0,
                )


def add_cornice_band(sc, bh, fk, y_level, height=0.24, out_d=0.14, mat_name="palais_trim_de"):
    """Horizontal projecting cornice / string course around one facade face."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    def pw(u, y, out_dd):
        return (p0x + ux * u + nx * out_dd, y, p0z + uz * u + nz * out_dd)
    add_quad_out(sc, pw(0, y_level, out_d), pw(L, y_level, out_d), pw(L, y_level + height, out_d), pw(0, y_level + height, out_d), nx, nz, mat_name, uv_scale=3.0)
    add_quad_out(sc, pw(0, y_level, out_d), pw(L, y_level, out_d), pw(L, y_level, 0.01), pw(0, y_level, 0.01), 0.0, 0.0, mat_name, uv_scale=3.0)
    # top ledge (force up)
    loc_t = [sc.to_local(*pw(0, y_level + height, 0.01)), sc.to_local(*pw(L, y_level + height, 0.01)), sc.to_local(*pw(L, y_level + height, out_d)), sc.to_local(*pw(0, y_level + height, out_d))]
    sc.mesh.add_quad_auto_uv(loc_t[0], loc_t[1], loc_t[2], loc_t[3], mat_name, uv_scale=3.0, force_up=True)
    loc_b = [sc.to_local(*pw(0, y_level, out_d)), sc.to_local(*pw(L, y_level, out_d)), sc.to_local(*pw(L, y_level, 0.01)), sc.to_local(*pw(0, y_level, 0.01))]
    sc.mesh.add_quad_auto_uv(loc_b[0], loc_b[1], loc_b[2], loc_b[3], mat_name, uv_scale=3.0, force_up=True)


def add_dormer_on_face(sc, bh, fk, frac, mat_dormer="roof_slate_de", mat_window="WhiteFrameDE"):
    """Compact 3D roof dormer (Dachgaube) sitting cleanly on a pitched roof slope of BuildingHandle `bh`."""
    if bh.n_edges != 4 or bh.roof not in ("gable", "hip") or bh.roof_h < 1.0:
        return False
    mat_window = "WhiteFrameDE"
    fr = bh.faces[fk]
    L = float(fr["L"])
    L0 = float(bh.faces["0"]["L"])
    L1 = float(bh.faces["1"]["L"])
    eave_faces = ("0", "2") if L0 >= L1 else ("1", "3")
    if fk not in eave_faces:
        return False  # gable end faces carry no dormers
    short_span = min(L0, L1)
    run_total = short_span * 0.5 + 0.32
    rise = bh.roof_h + 0.08
    y_e = bh.eave_y - 0.08
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    uc = L * frac
    depth_in = 0.55  # dormer front face sits 0.55m inward from wall plane on the roof slope
    y_roof_front = y_e + rise * ((depth_in + 0.32) / run_total)
    dw = 1.25   # full dormer width
    dh = 1.55   # dormer body height
    dd = 1.85   # dormer depth inward along slope
    def pt(u, d, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    u0, u1 = uc - dw * 0.5, uc + dw * 0.5
    y_bot = y_roof_front - 0.30
    y_top = y_roof_front + dh
    # Dormer front cheek wall (facing outward)
    add_quad_out(sc, pt(u0, -depth_in, y_bot), pt(u1, -depth_in, y_bot), pt(u1, -depth_in, y_top), pt(u0, -depth_in, y_top), nx, nz, mat_dormer, uv_scale=2.0)
    # Side cheek walls
    add_quad_out(sc, pt(u0, -depth_in, y_bot), pt(u0, -depth_in - dd, y_bot), pt(u0, -depth_in - dd, y_top + 0.35), pt(u0, -depth_in, y_top), -ux, -uz, mat_dormer, uv_scale=2.0)
    add_quad_out(sc, pt(u1, -depth_in - dd, y_bot), pt(u1, -depth_in, y_bot), pt(u1, -depth_in, y_top), pt(u1, -depth_in - dd, y_top + 0.35), ux, uz, mat_dormer, uv_scale=2.0)
    # Sloped dormer roof (lean-to toward ridge, slightly overhanging front)
    add_sloped_roof_quad(sc, pt(u0 - 0.12, -depth_in - 0.12, y_top + 0.06), pt(u1 + 0.12, -depth_in - 0.12, y_top + 0.06),
                         pt(u1 + 0.12, -depth_in - dd - 0.1, y_top + 0.42), pt(u0 - 0.12, -depth_in - dd - 0.1, y_top + 0.42), mat_dormer)
    # Front window frame + THA7 glass + tiny sill
    ww = dw * 0.62
    wh = dh * 0.68
    wy0 = y_roof_front + (dh - wh) * 0.5 + 0.04
    wy1 = wy0 + wh
    def fpt(uu, yy, dd_out):
        return pt(uu, -depth_in - dd_out, yy)
    add_quad_out(sc, fpt(uc - ww * 0.5 - 0.07, wy0 - 0.06, 0.03), fpt(uc + ww * 0.5 + 0.07, wy0 - 0.06, 0.03),
                 fpt(uc + ww * 0.5 + 0.07, wy1 + 0.06, 0.03), fpt(uc - ww * 0.5 - 0.07, wy1 + 0.06, 0.03), nx, nz, mat_window, uv_scale=2.0)
    add_quad_out(sc, fpt(uc - ww * 0.5, wy0, 0.045), fpt(uc + ww * 0.5, wy0, 0.045),
                 fpt(uc + ww * 0.5, wy1, 0.045), fpt(uc - ww * 0.5, wy1, 0.045), nx, nz, "THA7WindowAtlasDE", uv_scale=1.6)
    add_sloped_roof_quad(sc, fpt(uc - ww * 0.5 - 0.12, wy0 - 0.06, 0.03), fpt(uc + ww * 0.5 + 0.12, wy0 - 0.06, 0.03),
                         fpt(uc + ww * 0.5 + 0.12, wy0 - 0.06, 0.12), fpt(uc - ww * 0.5 - 0.12, wy0 - 0.06, 0.12), "palais_dark_stone_de")
    return True


def add_roof_chimney(sc, wx, wz, y_base, mat_name="chimney_brick_de", w=1.05, d=1.05, h=1.75):
    """Grounded brick/plaster roof chimney stack with cornice cap & twin flue pots."""
    x0, x1 = wx - w * 0.5, wx + w * 0.5
    z0, z1 = wz - d * 0.5, wz + d * 0.5
    add_wbox(sc, x0, x1, z0, z1, y_base - 0.55, y_base + h, mat_name, uv_scale=2.0)
    add_wbox(sc, x0 - 0.10, x1 + 0.10, z0 - 0.10, z1 + 0.10, y_base + h, y_base + h + 0.20, "palais_dark_stone_de", uv_scale=2.0)
    add_wcyl(sc, wx - w * 0.22, wz, y_base + h + 0.20, y_base + h + 0.62, 0.13, "chimney_brick_de", segs=6, cap_top=True)
    add_wcyl(sc, wx + w * 0.22, wz, y_base + h + 0.20, y_base + h + 0.62, 0.13, "chimney_brick_de", segs=6, cap_top=True)


def add_local_box90(sc, wx, wz, yaw_deg, lx0, lx1, ly0, ly1, y0, y1, mat_name, uv_scale=2.0):
    """Axis-aligned box from a local frame (x along, y depth -> world -Z at yaw=0, z up)."""
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    xs, zs = [], []
    for lx, ly in ((lx0, ly0), (lx1, ly0), (lx1, ly1), (lx0, ly1)):
        xs.append(wx + lx * c - ly * s)
        zs.append(wz - (lx * s + ly * c))
    add_wbox(sc, min(xs), max(xs), min(zs), max(zs), y0, y1, mat_name, uv_scale=uv_scale)


def add_compact_park_bench(sc, pos_xz, yaw_deg=0.0, length=1.80):
    """Low-tri grounded German timber-slat park bench (~288 verts vs ~1344 for full furniture prop)."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if sc.is_asphalt(wx, wz):
        return
    gy = sc.ground_y(wx, wz)
    hl = float(length) * 0.5
    fx = hl - 0.25
    for sgn in (-1.0, 1.0):
        add_local_box90(sc, wx, wz, yaw_deg, sgn * fx - 0.11, sgn * fx + 0.11, -0.20, 0.22, gy - 0.25, gy + 0.07, "concrete_conc", 1.4)
        add_local_box90(sc, wx, wz, yaw_deg, sgn * fx - 0.028, sgn * fx + 0.028, -0.22, 0.23, gy + 0.05, gy + 0.455, "GalvSteelDE", 1.4)
        add_local_box90(sc, wx, wz, yaw_deg, sgn * fx - 0.028, sgn * fx + 0.028, -0.30, -0.24, gy + 0.05, gy + 0.88, "GalvSteelDE", 1.4)
    for sy0 in (-0.21, -0.07, 0.07):
        add_local_box90(sc, wx, wz, yaw_deg, -hl, hl, sy0, sy0 + 0.13, gy + 0.455, gy + 0.495, "FurnDE_Timber", 1.0)
    for bz0 in (0.58, 0.70, 0.80):
        add_local_box90(sc, wx, wz, yaw_deg, -hl, hl, -0.33, -0.27, gy + bz0, gy + bz0 + 0.085, "FurnDE_Timber", 1.0)


def add_compact_nvv_pylon(sc, pos_xz, yaw_deg=0.0):
    """Compact grounded NVV Haltestelle pylon: H sign atlas, timetable frame & mini bin."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if sc.is_asphalt(wx, wz):
        return
    gy = sc.ground_y(wx, wz)
    add_wbox(sc, wx - 0.12, wx + 0.12, wz - 0.12, wz + 0.12, gy - 0.25, gy + 0.10, "concrete_conc", 1.4)
    add_wcyl(sc, wx, wz, gy + 0.08, gy + 3.32, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    add_safe_stvo_sign(sc, wx, wz, yaw_deg, "H", 3.05, with_pole=False)
    # Slim timetable vitrine frame aligned to sign facing (box local y aligns to sign outward normal)
    yaw_box = -float(yaw_deg) - 90.0
    add_local_box90(sc, wx, wz, yaw_box, -0.28, 0.28, 0.03, 0.12, gy + 1.12, gy + 2.00, "hotel_dark_trim_de", 1.8)
    add_local_box90(sc, wx, wz, yaw_box, -0.23, 0.23, 0.118, 0.128, gy + 1.18, gy + 1.94, "ad_panel_blue_de", 1.4)
    # pole-mounted mini bin
    add_wcyl(sc, wx + math.cos(math.radians(yaw_deg)) * 0.18, wz + math.sin(math.radians(yaw_deg)) * 0.18,
             gy - 0.1, gy + 0.82, 0.13, "hotel_dark_trim_de", segs=6, cap_top=True)


def face_ground_max_y(sc, bh, fk, out_d=0.35):
    """Max FSB ground elevation sampled along a building face just outside the wall."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    ys = []
    for k in range(7):
        u = L * k / 6.0
        ys.append(sc.ground_y(p0x + ux * u + nx * out_d, p0z + uz * u + nz * out_d))
    return max(ys)


def add_hero_balcony(sc, bh, fk, bays, bay_idx, fl, floors, depth=1.15, mat_slab="concrete_conc", win_h_frac=0.56):
    """Projecting balcony slab + steel guardrail tied to an existing window bay (never orphaned)."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    margin = min(0.75, L * 0.08)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    uc = margin + (bay_idx + 0.5) * bay_w
    win_h = min(1.60, fl_h * win_h_frac)
    cy = y_base + fl * fl_h + fl_h * 0.55
    y0_win = max(y_base + 0.35, cy - win_h * 0.5)
    slab_top = y0_win - 0.04
    slab_bot = slab_top - 0.16
    hw = min(bay_w * 0.36, 0.95)
    u0, u1 = uc - hw, uc + hw
    def fp(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)
    c00, c10, c11, c01 = fp(u0, 0.0), fp(u1, 0.0), fp(u1, depth), fp(u0, depth)
    xs = [c[0] for c in (c00, c10, c11, c01)]
    zs = [c[1] for c in (c00, c10, c11, c01)]
    add_wbox(sc, min(xs), max(xs), min(zs), max(zs), slab_bot, slab_top, mat_slab, 2.0)
    # Front & side guardrails (top rail, mid rail, 5 posts, 2 side rails)
    rail_h = 0.98
    for ry0, ry1 in ((slab_top + rail_h - 0.07, slab_top + rail_h), (slab_top + 0.42, slab_top + 0.48)):
        a, b = fp(u0, depth - 0.05), fp(u1, depth - 0.05)
        add_wbox(sc, min(a[0], b[0]) - 0.035, max(a[0], b[0]) + 0.035, min(a[1], b[1]) - 0.035, max(a[1], b[1]) + 0.035, ry0, ry1, "DarkMetalFrameDE", 1.8)
    for k in range(5):
        uu = u0 + (u1 - u0) * k / 4.0
        p = fp(uu, depth - 0.05)
        add_wbox(sc, p[0] - 0.025, p[0] + 0.025, p[1] - 0.025, p[1] + 0.025, slab_top, slab_top + rail_h, "DarkMetalFrameDE", 1.8)
    for uu in (u0, u1):
        for d0, d1 in ((0.02, depth),):
            a, b = fp(uu, d0), fp(uu, d1)
            add_wbox(sc, min(a[0], b[0]) - 0.03, max(a[0], b[0]) + 0.03, min(a[1], b[1]) - 0.03, max(a[1], b[1]) + 0.03, slab_top + rail_h - 0.06, slab_top + rail_h, "DarkMetalFrameDE", 1.8)


def add_colored_awning(sc, bh, fk, mat_name="awning_teal_de", ground_h=3.3, margin_ratio=0.06, out_d=0.88, drop=0.32):
    """Coloured fabric awning overlay above a mapkit shopfront glazing band."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_bot = float(bh.plinth_top_y)
    y_base = y_bot + ground_h
    su0 = max(0.3, L * margin_ratio) + 0.10
    su1 = min(L - 0.3, L - L * margin_ratio) - 0.10
    if su1 - su0 < 1.2:
        return
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    def fp(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    # Top sloped fabric panel + underside + front valance
    add_sloped_roof_quad(sc, fp(su0, y_base, 0.07), fp(su1, y_base, 0.07), fp(su1, y_base - drop, out_d), fp(su0, y_base - drop, out_d), mat_name)
    pts_top = [fp(su0, y_base, 0.07), fp(su1, y_base, 0.07), fp(su1, y_base - drop, out_d), fp(su0, y_base - drop, out_d)]
    locs_u = [sc.to_local(*p) for p in (pts_top[0], pts_top[3], pts_top[2], pts_top[1])]
    sc.mesh.add_quad_auto_uv(locs_u[0], locs_u[1], locs_u[2], locs_u[3], mat_name, uv_scale=2.0)
    add_quad_out(sc, fp(su0, y_base - drop, out_d), fp(su1, y_base - drop, out_d), fp(su1, y_base - drop - 0.17, out_d), fp(su0, y_base - drop - 0.17, out_d), nx, nz, mat_name, uv_scale=2.0)


def add_erker_bay(sc, bh, fk, bay_frac, y0, y1, width=2.6, depth=0.85, mat_wall="cream_stucco_de", mat_trim="ivory_stucco_de", floors_win=4, roof_cap="palais_roof_slate_de"):
    """Projecting polygonal Gruenderzeit/Wehlheiden bay window (Erker) with glazing + ornate octagonal cap + back wall closure."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    uc = L * bay_frac
    p0x, p0z = fr["p0"]
    ux, uz = fr["ux"], fr["uz"]
    nx, nz = fr["nx"], fr["nz"]
    def pw(u, y, out_d):
        return (p0x + ux * u + nx * out_d, y, p0z + uz * u + nz * out_d)
    half = width * 0.5
    cham = 0.52
    pts_plan = [
        (uc - half, 0.0),
        (uc - half + cham, depth),
        (uc + half - cham, depth),
        (uc + half, 0.0),
    ]
    # Bay side/front walls (3 faces: W angled, S front, E angled)
    n_p = len(pts_plan)
    bay_h = y1 - y0
    for i in range(n_p - 1):
        ua, da = pts_plan[i]
        ub, db = pts_plan[i + 1]
        wa0 = (p0x + ux * ua + nx * da, p0z + uz * ua + nz * da)
        wa1 = (p0x + ux * ub + nx * db, p0z + uz * ub + nz * db)
        seg_len = math.hypot(wa1[0] - wa0[0], wa1[1] - wa0[1])
        if seg_len < 0.2:
            continue
        sx, sz = wa1[0] - wa0[0], wa1[1] - wa0[1]
        onx, onz = sz / seg_len, -sx / seg_len
        # ensure normal points away from footprint center (consistent with face normal)
        if onx * nx + onz * nz < 0:
            onx, onz = -onx, -onz
        add_quad_out(
            sc, (wa0[0], y0, wa0[1]), (wa1[0], y0, wa1[1]),
            (wa1[0], y1, wa1[1]), (wa0[0], y1, wa0[1]),
            onx, onz, mat_wall, uv_scale=2.5,
        )
        floors_n = max(1, int(floors_win))
        fh = bay_h / floors_n
        bw_bay = min(1.35, seg_len * 0.68)
        for fl in range(floors_n):
            cy = y0 + (fl + 0.55) * fh
            hw = 0.65
            ax0 = wa0[0] + sx * 0.5 + onx * 0.04 - (sx / seg_len) * bw_bay * 0.5
            az0 = wa0[1] + sz * 0.5 + onz * 0.04 - (sz / seg_len) * bw_bay * 0.5
            ax1 = ax0 + (sx / seg_len) * bw_bay
            az1 = az0 + (sz / seg_len) * bw_bay
            add_quad_out(sc, (ax0 - onx * 0.02, cy - hw, az0 - onz * 0.02), (ax1 - onx * 0.02, cy - hw, az1 - onz * 0.02), (ax1 - onx * 0.02, cy + hw, az1 - onz * 0.02), (ax0 - onx * 0.02, cy + hw, az0 - onz * 0.02), onx, onz, "WhiteFrameDE", uv_scale=2.0)
            add_quad_out(sc, (ax0, cy - hw * 0.9, az0), (ax1, cy - hw * 0.9, az1), (ax1, cy + hw * 0.9, az1), (ax0, cy + hw * 0.9, az0), onx, onz, "THA7WindowAtlasDE", uv_scale=1.6)
        # Horizontal string band under each floor on the bay face
        for fl in range(1, floors_n):
            cy_b = y0 + fl * fh
            add_quad_out(sc, (wa0[0] + onx * 0.05, cy_b - 0.08, wa0[1] + onz * 0.05),
                         (wa1[0] + onx * 0.05, cy_b - 0.08, wa1[1] + onz * 0.05),
                         (wa1[0] + onx * 0.05, cy_b + 0.10, wa1[1] + onz * 0.05),
                         (wa0[0] + onx * 0.05, cy_b + 0.10, wa0[1] + onz * 0.05), onx, onz, mat_trim, uv_scale=2.0)
    # Corbel transition skirt under bay (closes underside cleanly against wall)
    for i in range(n_p - 1):
        ua, da = pts_plan[i]
        ub, db = pts_plan[i + 1]
        w0 = pw(ua, y0, da)
        w1 = pw(ub, y0, db)
        add_wquad(sc, [w0, w1, pw(ub, y0 - 0.55, 0.0), pw(ua, y0 - 0.55, 0.0)], mat_trim, force_up=False)
    # Octagonal slate hood + timber/stone cap over bay
    cap_pts = [pw(u, 0, d) for u, d in pts_plan]
    cx_b = 0.5 * (cap_pts[0][0] + cap_pts[3][0])
    cz_b = 0.5 * (cap_pts[0][2] + cap_pts[3][2])
    add_wbox(sc, min(p[0] for p in cap_pts) - 0.16, max(p[0] for p in cap_pts) + 0.16,
             min(p[1] for p in cap_pts) - 0.16, max(p[1] for p in cap_pts) + 0.16,
             y1 - 0.05, y1 + 0.30, mat_trim, uv_scale=2.0)
    # Small pyramidal slate cap over the Erker
    tx0, tx1 = min(p[0] for p in cap_pts) - 0.20, max(p[0] for p in cap_pts) + 0.20
    tz0, tz1 = min(p[1] for p in cap_pts) - 0.20, max(p[1] for p in cap_pts) + 0.20
    ap_x, ap_z = cx_b, cz_b
    ap_y = y1 + 1.05
    add_sloped_tri(sc, (tx0, y1 + 0.30, tz0), (tx1, y1 + 0.30, tz0), (ap_x, ap_y, ap_z), roof_cap)
    add_sloped_tri(sc, (tx1, y1 + 0.30, tz0), (tx1, y1 + 0.30, tz1), (ap_x, ap_y, ap_z), roof_cap)
    add_sloped_tri(sc, (tx1, y1 + 0.30, tz1), (tx0, y1 + 0.30, tz1), (ap_x, ap_y, ap_z), roof_cap)
    add_sloped_tri(sc, (tx0, y1 + 0.30, tz1), (tx0, y1 + 0.30, tz0), (ap_x, ap_y, ap_z), roof_cap)


def add_compact_building(sc, bld, bbox, idx, max_bays_prim=3, max_bays_sec=2, max_floors=5, with_shop=True):
    """High-detail low-tri 4-sided LoD2 building with full-height bay grid, pitched roofs, Erker bays, dormers,
    brick chimneys, projecting cornice/string courses, shutters, lintels & varied shopfronts/awnings."""
    corners_raw, _ = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = shrink_rect_clear_full(sc, corners_raw, bbox, margin_m=1.2)
    if corners is None:
        return None
    w_mat, r_type, r_mat, _ = kbk.pick_kassel_materials(bld, idx)
    h_total = float(bld.get("height_m") or 10.0)
    rshp = (bld.get("roof_shape") or "").lower()
    btype = (bld.get("building_type") or "").lower()
    # Prefer pitched clay/slate roofs on residential Gruenderzeit blocks (not very large/low commercial)
    if btype in ("apartments", "house", "yes") and 8.0 <= h_total <= 26.0 and not ("flat" in rshp):
        r_type = "hip" if ("hip" in rshp or idx % 3 == 0) else "gable"
        # Cycle 5: varied perimeter roofscape (standard clay / aged brown clay / bright ochre clay / slate)
        rcol = (bld.get("roof_colour") or "").lower()
        if "slate" in rcol or "grey" in rcol or "black" in rcol:
            r_mat = "roof_slate_de" if (idx % 5 != 4) else "roof_clay_brown_de"
        elif sc.name != "ks018_hero_palais":
            rr = idx % 10
            if rr in (0, 1, 2, 3, 4):
                r_mat = "roof_clay_de"
            elif rr in (5, 6):
                r_mat = "roof_clay_brown_de"
            elif rr == 7:
                r_mat = "roof_clay_ochre_de"
            elif rr == 8:
                r_mat = "roof_slate_de"
            else:
                r_mat = "roof_clay_de"
        else:
            r_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"
    # Cycle 4: varied Gruenderzeit plaster palette rotation (ochre, sand, rose, sage, cream, warm, ivory, grey)
    palette_repl = {
        "plaster_cream_de": ["plaster_cream_de", "cream_stucco_de", "gruender_ochre_de", "ivory_stucco_de", "plaster_sand_de"],
        "plaster_warm_de": ["plaster_warm_de", "gruender_ochre_de", "plaster_rose_de", "plaster_sand_de", "plaster_sienna_de"],
        "plaster_grey_de": ["plaster_grey_de", "plaster_sage_de", "plaster_sand_de"],
    }
    if w_mat in palette_repl:
        opts = palette_repl[w_mat]
        w_mat = opts[(idx * 3 + (idx // 5)) % len(opts)]
    elif w_mat == "brick_red_de" and idx % 5 == 2:
        w_mat = "plaster_sienna_de"
    # Trim colour per building family
    trim_choices = ["palais_trim_de", "ivory_stucco_de", "yellow_trim_de", "plaster_sand_de", "plaster_cream_de"]
    trim_mat = trim_choices[(idx * 2 + 1) % len(trim_choices)]
    frame_choices = ["WhiteFrameDE", "WhiteFrameDE", "WhiteFrameDE", "frame_green_de", "ivory_stucco_de"]
    frame_mat = frame_choices[idx % len(frame_choices)]
    shutter_choices = [None, "frame_green_de", "awning_burgundy_de", "frame_green_de", None, "awning_green_de"]
    shutter_mat = shutter_choices[idx % len(shutter_choices)] if floor_flags_ok(idx, 3) else None
    header_mat = trim_mat if (idx % 2 == 0 and h_total >= 13.0) else None

    roof_allowance = 2.4 if r_type in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allowance)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    bname = kbk._ascii_clean(bld.get("name") or bld.get("id") or f"b_{idx}", 26).replace(" ", "_")
    light_plaster = w_mat in ("plaster_cream_de", "plaster_warm_de", "cream_stucco_de", "ivory_stucco_de", "gruender_ochre_de", "plaster_rose_de", "plaster_sage_de", "plaster_sand_de", "plaster_sienna_de")
    plinth_h = 0.45 if light_plaster else 0.65
    bh = sc.add_building(
        corners, floors=floors, floor_h=floor_h, roof=r_type,
        roof_mat=r_mat, wall_mat=w_mat, plinth_h=plinth_h, mask=False, collider=True,
        name=f"b_{idx:03d}_{bname}",
    )
    # Unique frames only (bh.faces aliases each frame 4x -> iterate n_edges!)
    edge_fks = [str(i) for i in range(bh.n_edges)]
    longest = max(edge_fks, key=lambda fk: bh.faces[fk]["L"]) if edge_fks else None
    has_shop = with_shop and (
        bool(bld.get("shop_name"))
        or bld.get("building_type") in ("commercial", "retail", "mixed")
        or (idx % 3 != 2 and -7089.0 < float(bld.get("cz", 0.0)) < -7051.0 and h_total <= 24.5 and btype in ("apartments", "house", "yes"))
    )
    awning_choices = [
        (154, 36, 36), (28, 70, 128), (34, 98, 56), (172, 116, 30),
        None, (120, 42, 82), (22, 108, 118), (186, 70, 24),
    ]
    # Custom coloured awning materials for extra awning variety
    extra_awning_mats = ["awning_teal_de", "awning_burgundy_de", "awning_green_de", "awning_gold_de", "awning_blue_de"]
    is_pitched = (bh.n_edges == 4 and bh.roof in ("gable", "hip") and bh.roof_h >= 1.0)
    L0 = float(bh.faces["0"]["L"]) if bh.n_edges == 4 else 0.0
    L1 = float(bh.faces["1"]["L"]) if bh.n_edges == 4 else 0.0
    eave_edges = []
    if is_pitched:
        if L0 >= L1:
            eave_edges = ["0", "2"]
        else:
            eave_edges = ["1", "3"]
    for fk in edge_fks:
        L = float(bh.faces[fk]["L"])
        if L < 4.2:
            continue
        is_prim = (fk == longest)
        # Dense multi-bay grids on tall blocks: ~3.4m per bay on primary, ~4.4m on side/rear faces
        target_bay = 3.4 if is_prim else 4.4
        raw_bays = int(round(L / target_bay))
        bays = max(1, min(max_bays_prim if is_prim else max_bays_sec, raw_bays))
        did_shop = False
        if is_prim and has_shop and floors >= 2 and L >= 8.0 and sc.mesh.triangle_count() < 52000:
            sign = kbk._ascii_clean(bld.get("shop_name") or bld.get("name") or "", 20)
            gh = min(floor_h + 0.3, 3.4)
            aw_mat = extra_awning_mats[(idx * 2 + (1 if fk == longest else 0)) % len(extra_awning_mats)]
            bh.add_shopfront(fk, ground_h=gh, sign_text=sign or None, awning_color=None)
            add_colored_awning(sc, bh, fk, mat_name=aw_mat, ground_h=gh)
            did_shop = True
        # Full-height bay grid with shutters/lintels on selected primaries
        emit_face_windows_unique(
            sc, bh, fk, floors=floors, bays=bays, with_shop_ground=did_shop,
            frame_mat=frame_mat, sill_mat="palais_dark_stone_de",
            shutter_mat=(shutter_mat if is_prim else None),
            header_mat=(header_mat if is_prim else None),
        )
        # Cycle 4: projecting string courses (under floor 1 & near eave) + heavy eave cornice on all main faces
        if L >= 7.0:
            y_plinth_top = bh.plinth_top_y
            add_cornice_band(sc, bh, fk, y_plinth_top + floor_h - 0.12, height=0.16, out_d=0.11, mat_name=trim_mat)
            if floors >= 4:
                add_cornice_band(sc, bh, fk, y_plinth_top + (floors - 1) * floor_h - 0.10, height=0.14, out_d=0.10, mat_name=trim_mat)
            # Heavy projecting eave cornice (crown molding)
            add_cornice_band(sc, bh, fk, bh.eave_y - 0.34, height=0.30, out_d=0.26, mat_name=trim_mat)
            add_cornice_band(sc, bh, fk, bh.eave_y - 0.56, height=0.16, out_d=0.14, mat_name=trim_mat)
        # Add visible Erker bay window on ~25% of residential blocks on primary face
        if is_prim and btype in ("apartments", "house") and L >= 11.0 and floors >= 3 and (idx % 4 == 0) and bh.roof_h > 1.0:
            try:
                add_erker_bay(
                    sc, bh, fk, bay_frac=0.5, y0=bh.plinth_top_y + floor_h + 0.1,
                    y1=bh.eave_y - 0.15, width=min(3.1, L * 0.17), depth=0.82,
                    mat_wall=w_mat, mat_trim=trim_mat, floors_win=min(3, floors - 1),
                    roof_cap=("roof_slate_de" if "clay" not in r_mat else r_mat),
                )
            except Exception:
                pass
        # Balcony stacks (wrought iron / slab) on ~18% of tall residential buildings on street-facing face
        if is_prim and btype in ("apartments", "house") and floors >= 4 and L >= 10.0 and (idx % 6 == 1) and not is_pitched:
            try:
                bh.add_balcony_stack(fk, bay_indices=[max(0, bays // 2)], floors=[2, 4], depth=1.15, style="metal_railing", parapet_h=1.0, flowers="normal")
            except Exception:
                pass
    bh.flush_faces()
    # Cycle 4: roof detail — dormers (Dachgauben) on pitched roofs & brick chimney stacks
    if is_pitched and bh.n_edges == 4:
        for fk_d in eave_edges:
            Lf = float(bh.faces[fk_d]["L"])
            if Lf < 9.0:
                continue
            # Dormers on both long slopes, more on primary face
            fracs = (0.28, 0.72) if Lf < 16.0 else ((0.22, 0.5, 0.78) if (idx % 2 == 0) else (0.28, 0.72))
            for fd in fracs:
                if (idx + int(fd * 10)) % 5 == 4 and Lf < 14.0:
                    continue
                try:
                    add_dormer_on_face(sc, bh, fk_d, fd, mat_dormer=r_mat, mat_window=frame_mat)
                except Exception:
                    pass
        # Ridge chimneys: place along ridge midpoint line using footprint geometry
        try:
            fp = bh.footprint
            if L0 >= L1:
                m0 = 0.5 * (fp[1] + fp[2])
                m2 = 0.5 * (fp[3] + fp[0])
            else:
                m0 = 0.5 * (fp[0] + fp[1])
                m2 = 0.5 * (fp[2] + fp[3])
            y_ridge = bh.eave_y + bh.roof_h - 0.45
            for t_c in ((0.32, 0.68) if idx % 2 == 0 else (0.5,)):
                wx_c = float(m0[0] + (m2[0] - m0[0]) * t_c)
                wz_c = float(m0[1] + (m2[1] - m0[1]) * t_c)
                add_roof_chimney(sc, wx_c, wz_c, y_ridge, mat_name=("chimney_brick_de" if idx % 3 != 0 else w_mat), w=0.95, d=0.95, h=1.65)
            # Cycle 5: twin galvanized ridge vent cowls on every third pitched block
            if idx % 3 == 1:
                for t_v in (0.18, 0.82):
                    wx_v = float(m0[0] + (m2[0] - m0[0]) * t_v)
                    wz_v = float(m0[1] + (m2[1] - m0[1]) * t_v)
                    add_wcyl(sc, wx_v, wz_v, y_ridge + 0.08, y_ridge + 0.68, 0.11, "GalvSteelDE", segs=6, cap_top=True)
                    add_wcyl(sc, wx_v, wz_v, y_ridge + 0.68, y_ridge + 0.81, 0.20, "DarkMetalFrameDE", segs=6, cap_top=True)
        except Exception:
            pass
    elif bh.roof == "flat" and bh.n_edges == 4:
        # Flat-roofed blocks: parapet cornice + varied deck surface overlay + rooftop plant & vent stacks
        for fk in edge_fks:
            if float(bh.faces[fk]["L"]) >= 6.0:
                add_cornice_band(sc, bh, fk, bh.eave_y - 0.30, height=0.26, out_d=0.18, mat_name=trim_mat)
        try:
            fp = bh.footprint
            xs = [float(p[0]) for p in fp]
            zs = [float(p[1]) for p in fp]
            rx_f = max(0.5, max(xs) - min(xs))
            rz_f = max(0.5, max(zs) - min(zs))
            cx, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs))
            fx_in = max(0.80, 1.0 - 0.70 / max(1.0, rx_f))
            fz_in = max(0.80, 1.0 - 0.70 / max(1.0, rz_f))
            fp2 = [(cx + (float(p[0]) - cx) * fx_in, cz + (float(p[1]) - cz) * fz_in) for p in fp]
            y_deck = bh.eave_y + 0.185
            deck_mat = "roof_zinc_de" if (idx % 3 == 0) else ("plaster_grey_de" if idx % 3 == 1 else "roof_slate_de")
            add_sloped_roof_quad(sc, (fp2[0][0], y_deck, fp2[0][1]), (fp2[1][0], y_deck, fp2[1][1]),
                                 (fp2[2][0], y_deck, fp2[2][1]), (fp2[3][0], y_deck, fp2[3][1]), deck_mat, uv_m=3.0)
            if h_total >= 12.0:
                add_wbox(sc, cx - 1.8, cx + 1.8, cz - 1.4, cz + 1.4, bh.eave_y + 0.55, bh.eave_y + 1.9, "plaster_grey_de", uv_scale=2.5)
            if idx % 2 == 0:
                # Twin rooftop ventilation/plant stacks placed safely inside parapet
                c_fp = (sum(float(p[0]) for p in fp) / 4.0, sum(float(p[1]) for p in fp) / 4.0)
                m0 = (0.5 * (float(fp[0][0]) + float(fp[1][0])), 0.5 * (float(fp[0][1]) + float(fp[1][1])))
                m2 = (0.5 * (float(fp[2][0]) + float(fp[3][0])), 0.5 * (float(fp[2][1]) + float(fp[3][1])))
                for vmx, vmz in (m0, m2):
                    vx = c_fp[0] + (vmx - c_fp[0]) * 0.52
                    vz = c_fp[1] + (vmz - c_fp[1]) * 0.52
                    add_wbox(sc, vx - 0.34, vx + 0.34, vz - 0.34, vz + 0.34, bh.eave_y + 0.12, bh.eave_y + 0.98,
                             ("roof_zinc_de" if idx % 4 == 0 else "GalvSteelDE"), uv_scale=2.0)
                    add_wbox(sc, vx - 0.44, vx + 0.44, vz - 0.44, vz + 0.44, bh.eave_y + 0.98, bh.eave_y + 1.07,
                             "DarkMetalFrameDE", uv_scale=2.0)
        except Exception:
            pass
    return bh


def floor_flags_ok(idx, mod):
    return (idx % mod) != 0


def build_yellow_stadthalle_pavilion(sc, name, cx, cz, w=7.2, d=12.5, gnd_y=187.7, facing_z_sign=1.0):
    """Butter-yellow neoclassical Stadthalle forecourt pavilion with pale colonnade, pediment & red tile roof."""
    x0, x1 = cx - w * 0.5, cx + w * 0.5
    z0, z1 = cz - d * 0.5, cz + d * 0.5
    # z0 is north (facing FES), z1 south. facing_z_sign=-1 means north faces FES.
    y_floor = gnd_y + 1.15  # elevated on stepped stone stylobate
    y_wall_top = y_floor + 6.8
    y_eave = y_wall_top + 1.0
    y_ridge = y_eave + 3.2
    # Stone plinth + buried foundation skirt
    add_wbox(sc, x0 - 0.35, x1 + 0.35, z0 - 0.35, z1 + 0.35, gnd_y - 1.6, y_floor, "plaza_granite_de", uv_scale=2.5)
    # Grand front steps descending toward FES
    for st in range(5):
        sy_top = y_floor - (st + 1) * 0.22
        add_wbox(sc, x0 + 0.6 - st * 0.15, x1 - 0.6 + st * 0.15, z0 - 0.45 - (st + 1) * 0.42, z0 + 0.1, gnd_y - 1.2, sy_top, "plaza_granite_de", uv_scale=2.0)
    # Main butter-yellow body
    add_wbox(sc, x0, x1, z0, z1, y_floor, y_wall_top, "butter_yellow_de", uv_scale=3.0)
    # Pale sandstone corner pilasters & base moldings
    for px in (x0 - 0.08, x1 - 0.38):
        add_wbox(sc, px, px + 0.46, z0 - 0.06, z1 + 0.06, y_floor, y_wall_top, "yellow_trim_de", uv_scale=2.0)
    for pz in (z0 - 0.08, z1 - 0.38):
        add_wbox(sc, x0 - 0.06, x1 + 0.06, pz, pz + 0.46, y_floor, y_wall_top, "yellow_trim_de", uv_scale=2.0)
    # Entablature architrave + cornice
    add_wbox(sc, x0 - 0.25, x1 + 0.25, z0 - 0.25, z1 + 0.25, y_wall_top - 0.1, y_eave + 0.15, "yellow_trim_de", uv_scale=2.5)
    add_wbox(sc, x0 - 0.40, x1 + 0.40, z0 - 0.40, z1 + 0.40, y_eave - 0.22, y_eave + 0.22, "palais_trim_de", uv_scale=2.5)

    # Pale neoclassical front colonnade portico facing FES (z0 - 1.65)
    pz_front = z0 - 1.85
    pz_back = z0 + 0.15
    y_port_floor = y_floor + 0.2
    col_xs = [x0 + 0.55, x0 + w * 0.37, x1 - w * 0.37, x1 - 0.55]
    for cx_p in col_xs:
        add_wcyl(sc, cx_p, pz_front, y_floor, y_wall_top + 0.15, 0.30, "yellow_trim_de", segs=10)
        add_wbox(sc, cx_p - 0.42, cx_p + 0.42, pz_front - 0.42, pz_front + 0.42, y_wall_top + 0.15, y_wall_top + 0.52, "yellow_trim_de", uv_scale=2.0)
        add_wbox(sc, cx_p - 0.38, cx_p + 0.38, pz_front - 0.38, pz_front + 0.38, y_floor, y_floor + 0.32, "yellow_trim_de", uv_scale=2.0)
    # Portico deck + ceiling entablature
    add_wbox(sc, x0 - 0.1, x1 + 0.1, pz_front - 0.65, pz_back, y_floor + 0.05, y_floor + 0.35, "plaza_granite_de", uv_scale=2.0)
    add_wbox(sc, x0 - 0.2, x1 + 0.2, pz_front - 0.55, pz_back, y_wall_top + 0.52, y_eave + 0.15, "yellow_trim_de", uv_scale=2.5)
    # Triangular classical pediment facing FES (north)
    ped_base = y_eave + 0.15
    ped_peak = ped_base + 2.15
    mid_x = cx
    # Front tympanum triangle (double-sided facing north)
    add_wtri(sc, (x0 - 0.2, ped_base, pz_front - 0.52), (x1 + 0.2, ped_base, pz_front - 0.52), (mid_x, ped_peak, pz_front - 0.32), "yellow_trim_de")
    add_wtri(sc, (x1 + 0.2, ped_base, pz_front - 0.52), (x0 - 0.2, ped_base, pz_front - 0.52), (mid_x, ped_peak, pz_front - 0.32), "yellow_trim_de")
    # Back slope of pediment
    add_wtri(sc, (x0 - 0.2, ped_base, pz_back + 0.1), (x1 + 0.2, ped_base, pz_back + 0.1), (mid_x, ped_peak, pz_back + 0.1), "yellow_trim_de")
    # Thick pediment raking cornices
    for sgn_x in (-1, 1):
        ex = x1 + 0.25 if sgn_x > 0 else x0 - 0.25
        add_sloped_roof_quad(sc, (mid_x, ped_peak + 0.18, pz_front - 0.62), (ex, ped_base + 0.10, pz_front - 0.62), (ex, ped_base + 0.10, pz_back + 0.1), (mid_x, ped_peak + 0.18, pz_back + 0.1), "yellow_trim_de")
    # Simple circular medallion drawn as small box relief
    add_wbox(sc, mid_x - 0.48, mid_x + 0.48, pz_front - 0.64, pz_front - 0.45, ped_base + 0.55, ped_base + 1.25, "palais_dark_stone_de", uv_scale=2.0)

    # Pitched clay-tiled main roof (gable along Z)
    add_sloped_roof_quad(sc, (x0 - 0.35, y_eave, z1 + 0.35), (x0 - 0.35, y_eave, z0 - 0.25), (cx, y_ridge, z0 - 0.25), (cx, y_ridge, z1 + 0.35), "clay_roof_de")
    add_sloped_roof_quad(sc, (x1 + 0.35, y_eave, z0 - 0.25), (x1 + 0.35, y_eave, z1 + 0.35), (cx, y_ridge, z1 + 0.35), (cx, y_ridge, z0 - 0.25), "clay_roof_de")
    # Gable end triangles (butter yellow)
    add_wtri(sc, (x0, y_eave - 0.1, z1), (x1, y_eave - 0.1, z1), (cx, y_ridge, z1), "butter_yellow_de")
    add_wtri(sc, (x1, y_eave - 0.1, z1), (x0, y_eave - 0.1, z1), (cx, y_ridge, z1), "butter_yellow_de")
    add_wtri(sc, (x0, y_eave - 0.1, z0), (x1, y_eave - 0.1, z0), (cx, y_ridge, z0), "butter_yellow_de")
    add_wtri(sc, (x1, y_eave - 0.1, z0), (x0, y_eave - 0.1, z0), (cx, y_ridge, z0), "butter_yellow_de")
    add_wbox(sc, cx - 0.18, cx + 0.18, z0 - 0.32, z1 + 0.42, y_ridge - 0.05, y_ridge + 0.24, "palais_trim_de", uv_scale=2.0)

    # Tall arched windows on north (FES) & south & sides
    for i in range(3):
        wx_w = x0 + (i + 0.5) * w / 3.0
        add_true_arched_window(sc, "N", wx_w, z0, y_floor + 3.7, 1.45, 3.3, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
        add_true_arched_window(sc, "S", wx_w, z1, y_floor + 3.7, 1.45, 3.3, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
    # Central grand bronze-trimmed doorway on north
    add_wbox(sc, cx - 0.95, cx + 0.95, z0 - 0.16, z0 + 0.08, y_floor + 0.15, y_floor + 3.45, "glass_atrium_de", uv_scale=2.0)
    add_wbox(sc, cx - 1.12, cx + 1.12, z0 - 0.22, z0 + 0.06, y_floor + 3.45, y_floor + 3.78, "brass_accent_de", uv_scale=2.0)
    # Side windows (E & W)
    for wz_s in (cz - d * 0.28, cz + d * 0.28):
        add_true_arched_window(sc, "W", x0, wz_s, y_floor + 3.7, 1.35, 3.1, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
        add_true_arched_window(sc, "E", x1, wz_s, y_floor + 3.7, 1.35, 3.1, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
    # Add collision box & building record
    sc.register_collision_box(
        box_id=f"{name}_coll", kind="structure",
        cx=cx, cz=cz, length=max(w, d), width=min(w, d), yaw_deg=0.0,
        base_y=gnd_y - 1.5, height=(y_ridge - gnd_y + 1.5),
        footprint_xz=[[x0, z0], [x1, z0], [x1, z1], [x0, z1]],
    )


def build_fes171_hero(sc):
    """Bespoke Jugendstil/Baroque corner palace Friedrich-Ebert-Strasse 171 (LoD2 h=24.84m, 507 m2).

    Exact 16-vertex OSM/LoD2 footprint along Friedrich-Ebert-Strasse (north facade z=-7067.5)
    and Diakonissenstrasse (east facade x=4190.6), with warm cream/ivory plaster,
    paired curved corner bay towers, wavy Baroque/Jugendstil roof gables, red clay
    mansard roof, wrought-iron balcony railings, dense multi-bay white-framed windows
    with 3D sills/cornices, and ground-floor rusticated shopfronts.
    """
    ensure_mats(sc)
    poly = [
        (4190.5, -7067.5), (4190.6, -7056.4), (4179.1, -7056.1), (4177.4, -7054.3),
        (4179.7, -7052.3), (4173.7, -7045.5), (4157.7, -7059.5), (4157.6, -7060.7),
        (4158.6, -7061.8), (4157.6, -7062.6), (4160.9, -7066.4), (4161.9, -7065.6),
        (4162.5, -7066.4), (4163.2, -7066.9), (4164.3, -7067.2), (4165.4, -7067.4),
    ]
    gmin, gmean, _ = ground_bounds(sc, 4157.6, 4190.6, -7067.5, -7045.5)
    bh = sc.add_building(
        poly, floors=5, floor_h=3.80, roof="flat",
        roof_mat="clay_roof_de", wall_mat="cream_stucco_de",
        plinth_h=0.55, mask=False, collider=True, name="fes171_jugendstil_palace",
    )
    bh.flush_faces()
    # Base levels from bh
    y_plinth = bh.plinth_top_y
    y_eave = bh.eave_y  # ~185.15 + 19.0 = 204.15
    fh = 3.80
    fl_w = fh * 0.56

    # ------------------------------------------------------------------
    # 1. NORTH FACADE (along Friedrich-Ebert-Strasse, z = -7067.5, 33m wide)
    # ------------------------------------------------------------------
    z_n = -7067.5
    # Ground-floor rusticated sandstone/cream base band + 3 shopfront bays & main portal
    add_wbox(sc, 4158.0, 4190.4, z_n - 0.18, z_n + 0.12, y_plinth - 0.2, y_plinth + 3.65, "ivory_stucco_de", uv_scale=3.0)
    # Rusticated horizontal stone joint bands on ground floor
    for jy in (y_plinth + 0.95, y_plinth + 1.85, y_plinth + 2.75):
        add_wbox(sc, 4157.9, 4190.5, z_n - 0.24, z_n + 0.10, jy, jy + 0.14, "palais_trim_de", uv_scale=2.5)
    # Shopfront glazing bays (3 bays on north facade)
    shop_specs = [
        (4168.5, 3.6, "CAFE PALAIS", (26, 34, 44)),
        (4174.5, 3.2, "ATELIER", (34, 48, 42)),
        (4184.2, 3.8, "APOTHEKE", (30, 36, 48)),
    ]
    for sx_c, sw, stxt, sbg in shop_specs:
        # Dark bronze shopfront frame + glass
        add_wbox(sc, sx_c - sw * 0.5, sx_c + sw * 0.5, z_n - 0.22, z_n + 0.05, y_plinth + 0.15, y_plinth + 3.15, "DarkMetalFrameDE", uv_scale=2.0)
        add_wbox(sc, sx_c - sw * 0.45, sx_c + sw * 0.45, z_n - 0.26, z_n + 0.02, y_plinth + 0.30, y_plinth + 2.95, "glass_atrium_de", uv_scale=2.0)
        # Fascia sign
        skey = sc.mat_bank.make_shop_sign_tex(kbk._ascii_clean(stxt, 16), bg_rgb=sbg, fg_rgb=(242, 234, 208))
        p0 = sc.to_local(sx_c - sw * 0.48, y_plinth + 3.22, z_n - 0.26)
        p1 = sc.to_local(sx_c + sw * 0.48, y_plinth + 3.22, z_n - 0.26)
        p2 = sc.to_local(sx_c + sw * 0.48, y_plinth + 3.64, z_n - 0.26)
        p3 = sc.to_local(sx_c - sw * 0.48, y_plinth + 3.64, z_n - 0.26)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p0, p3, p2, p1)], skey, uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)
    # Main central ornate entrance portal at x=4173.3
    add_wbox(sc, 4171.7, 4174.9, z_n - 0.35, z_n + 0.12, y_plinth, y_plinth + 3.85, "palais_trim_de", uv_scale=2.5)
    add_wbox(sc, 4172.1, 4174.5, z_n - 0.40, z_n + 0.05, y_plinth + 0.05, y_plinth + 3.35, "palais_dark_stone_de", uv_scale=2.0)
    add_wbox(sc, 4172.35, 4173.2, z_n - 0.44, z_n - 0.38, y_plinth + 1.35, y_plinth + 2.55, "glass_atrium_de", uv_scale=1.5)
    add_wbox(sc, 4173.4, 4174.25, z_n - 0.44, z_n - 0.38, y_plinth + 1.35, y_plinth + 2.55, "glass_atrium_de", uv_scale=1.5)
    add_wbox(sc, 4171.3, 4175.3, z_n - 1.15, z_n + 0.05, y_plinth + 3.95, y_plinth + 4.25, "palais_dark_stone_de", uv_scale=2.0)  # bronze canopy
    add_wcyl(sc, 4171.5, z_n - 1.0, gmin - 0.8, y_plinth + 3.95, 0.09, "DarkMetalFrameDE", segs=8)
    add_wcyl(sc, 4175.1, z_n - 1.0, gmin - 0.8, y_plinth + 3.95, 0.09, "DarkMetalFrameDE", segs=8)

    # Dense multi-bay upper floor windows on north facade (floors 1..4 above ground)
    north_bay_xs = [4161.2, 4164.6, 4168.0, 4171.2, 4175.4, 4178.8, 4182.2, 4185.6, 4188.6]
    for fl in range(1, 5):
        cy_n = y_plinth + fl * fh + fh * 0.54
        for bx in north_bay_xs:
            # Projecting white-framed window + 3D sill + classical lintel hood
            add_wbox(sc, bx - 0.72, bx + 0.72, z_n - 0.07, z_n + 0.02, cy_n - fl_w * 0.5, cy_n + fl_w * 0.5, "WhiteFrameDE", uv_scale=2.0)
            add_wbox(sc, bx - 0.60, bx + 0.60, z_n - 0.095, z_n - 0.05, cy_n - fl_w * 0.45, cy_n + fl_w * 0.45, "THA7WindowAtlasDE", uv_scale=1.6)
            # 3D sill & cornice pediment over window
            add_wbox(sc, bx - 0.85, bx + 0.85, z_n - 0.24, z_n + 0.02, cy_n - fl_w * 0.5 - 0.14, cy_n - fl_w * 0.5 + 0.02, "palais_trim_de", uv_scale=2.0)
            add_wbox(sc, bx - 0.86, bx + 0.86, z_n - 0.20, z_n + 0.02, cy_n + fl_w * 0.5 + 0.02, cy_n + fl_w * 0.5 + 0.24, "yellow_trim_de", uv_scale=2.0)
    # Horizontal string courses & heavy roof cornice across north facade
    for fy_b in (y_plinth + fh, y_plinth + 3 * fh, y_eave - 0.35):
        add_wbox(sc, 4157.4, 4190.8, z_n - 0.26, z_n + 0.15, fy_b - 0.14, fy_b + 0.16, "yellow_trim_de", uv_scale=2.5)
    add_wbox(sc, 4157.2, 4191.0, z_n - 0.55, z_n + 0.25, y_eave - 0.30, y_eave + 0.30, "yellow_trim_de", uv_scale=2.5)

    # Wrought-iron balcony railings on north facade (floors 2 & 3 at bays 4167.5..4172 & 4175.5..4180.5)
    for b_x0, b_x1, fl in [(4166.2, 4169.6, 2), (4176.2, 4179.6, 2), (4166.2, 4169.6, 3), (4176.2, 4179.6, 3)]:
        by = y_plinth + fl * fh
        add_wbox(sc, b_x0 - 0.3, b_x1 + 0.3, z_n - 0.78, z_n + 0.05, by - 0.14, by + 0.04, "palais_trim_de", uv_scale=2.0)  # stone balcony slab
        # Top rail & bottom rail
        add_wbox(sc, b_x0 - 0.3, b_x1 + 0.3, z_n - 0.76, z_n - 0.68, by + 0.90, by + 1.00, "DarkMetalFrameDE", uv_scale=2.0)
        add_wbox(sc, b_x0 - 0.3, b_x1 + 0.3, z_n - 0.76, z_n - 0.68, by + 0.02, by + 0.10, "DarkMetalFrameDE", uv_scale=2.0)
        # Vertical wrought-iron balusters
        nb = 9
        for k in range(nb):
            bx_b = b_x0 - 0.2 + (b_x1 - b_x0 + 0.4) * k / (nb - 1)
            add_wbox(sc, bx_b - 0.03, bx_b + 0.03, z_n - 0.75, z_n - 0.69, by + 0.05, by + 0.92, "DarkMetalFrameDE", uv_scale=2.0)
        # Side returns
        for sx_r in (b_x0 - 0.28, b_x1 + 0.25):
            add_wbox(sc, sx_r - 0.03, sx_r + 0.03, z_n - 0.74, z_n - 0.02, by + 0.92, by + 1.00, "DarkMetalFrameDE", uv_scale=2.0)

    # ------------------------------------------------------------------
    # 2. PAIRED CURVED CORNER BAY TOWERS (Erker / corner oriels)
    #    at NE corner (x 4188.4, z -7065.4) and NW corner (x 4160.2, z -7065.6)
    #    Cycle 3: 14-segment drums, facet-aligned curved window bays & slender mullions
    # ------------------------------------------------------------------
    for cx_t, cz_t, label in [(4188.4, -7065.3, "ne"), (4160.2, -7065.5, "nw")]:
        r_drum = 1.46
        segs_t = 14
        # Semi-circular corner oriel rising from floor 1 to above eave (14 facets)
        add_wcyl(sc, cx_t, cz_t, y_plinth + fh * 0.45, y_eave + 0.5, r_drum, "cream_stucco_de", segs=segs_t, cap_top=True)
        # Ornate carved fluted corbel base under oriel (12-sided transition)
        add_wcyl(sc, cx_t, cz_t, y_plinth + fh * 0.1, y_plinth + fh * 0.45, 0.92, "yellow_trim_de", segs=12, cap_top=True)
        add_wcyl(sc, cx_t, cz_t, y_plinth + fh * 0.38, y_plinth + fh * 0.48, 1.24, "yellow_trim_de", segs=segs_t, cap_top=True)
        # Horizontal trim rings (14-gon matching drum)
        for ry_t in (y_plinth + fh * 1.0, y_plinth + fh * 2.0, y_plinth + fh * 3.0, y_eave - 0.25):
            add_wcyl(sc, cx_t, cz_t, ry_t, ry_t + 0.24, r_drum + 0.10, "yellow_trim_de", segs=segs_t)
        # Facet-aligned curved window bays + slim pilaster ribs on outward-facing facets
        # Determine corner outward radial direction from building corner
        out_dx = (1.0 if label == "ne" else -1.0) * 0.7071
        out_dz = -0.7071
        for k_seg in range(segs_t):
            a0 = 2 * math.pi * k_seg / segs_t
            a1 = 2 * math.pi * (k_seg + 1) / segs_t
            am = 0.5 * (a0 + a1)
            # Outward normal of 14-gon facet midpoint (in cylinder x = cos, z = sin plane)
            nx_f = math.cos(am)
            nz_f = math.sin(am)
            # Only facets facing outward away from building center
            if nx_f * out_dx + nz_f * out_dz < 0.10:
                continue
            # Facet endpoints on drum radius
            p0x, p0z = cx_t + math.cos(a0) * r_drum, cz_t + math.sin(a0) * r_drum
            p1x, p1z = cx_t + math.cos(a1) * r_drum, cz_t + math.sin(a1) * r_drum
            chord = math.hypot(p1x - p0x, p1z - p0z)
            # Facet plane radius (apothem)
            r_face = r_drum * math.cos(math.pi / segs_t)
            # Direction along facet from p0 -> p1
            tx_f, tz_f = (p1x - p0x) / chord, (p1z - p0z) / chord
            # Place window slightly proud of the flat facet plane
            off_n = 0.035
            hw_w = chord * 0.34
            mx, mz = 0.5 * (p0x + p1x) + nx_f * off_n, 0.5 * (p0z + p1z) + nz_f * off_n
            # Vertical pilaster ribs at facet boundaries (narrow, staggered between windows)
            bx0, bz0 = cx_t + math.cos(a0) * (r_drum + 0.04), cz_t + math.sin(a0) * (r_drum + 0.04)
            add_wbox(sc, bx0 - 0.06, bx0 + 0.06, bz0 - 0.06, bz0 + 0.06, y_plinth + fh * 0.45, y_eave + 0.42, "ivory_stucco_de", uv_scale=2.0)
            for fl in range(1, 5):
                cy_t = y_plinth + fl * fh + fh * 0.54
                hh_w = fl_w * 0.46
                # White frame quad on facet plane
                fp0 = (mx - tx_f * hw_w - nx_f * 0.005, cy_t - hh_w, mz - tz_f * hw_w - nz_f * 0.005)
                fp1 = (mx + tx_f * hw_w - nx_f * 0.005, cy_t - hh_w, mz + tz_f * hw_w - nz_f * 0.005)
                fp2 = (mx + tx_f * hw_w - nx_f * 0.005, cy_t + hh_w, mz + tz_f * hw_w - nz_f * 0.005)
                fp3 = (mx - tx_f * hw_w - nx_f * 0.005, cy_t + hh_w, mz - tz_f * hw_w - nz_f * 0.005)
                add_quad_out(sc, fp0, fp1, fp2, fp3, nx_f, nz_f, "WhiteFrameDE", uv_scale=1.5)
                # Glass pane inset within frame
                gi = 0.80
                gp0 = (mx - tx_f * hw_w * gi + nx_f * 0.012, cy_t - hh_w * gi, mz - tz_f * hw_w * gi + nz_f * 0.012)
                gp1 = (mx + tx_f * hw_w * gi + nx_f * 0.012, cy_t - hh_w * gi, mz + tz_f * hw_w * gi + nz_f * 0.012)
                gp2 = (mx + tx_f * hw_w * gi + nx_f * 0.012, cy_t + hh_w * gi, mz + tz_f * hw_w * gi + nz_f * 0.012)
                gp3 = (mx - tx_f * hw_w * gi + nx_f * 0.012, cy_t + hh_w * gi, mz - tz_f * hw_w * gi + nz_f * 0.012)
                add_quad_out(sc, gp0, gp1, gp2, gp3, nx_f, nz_f, "THA7WindowAtlasDE", uv_scale=1.6)
                # Slim projecting sill under each curved window
                if fl in (1, 3):
                    add_wbox(sc, mx - 0.26, mx + 0.26, mz - 0.16, mz + 0.16, cy_t - hh_w - 0.10, cy_t - hh_w + 0.02, "palais_trim_de", uv_scale=2.0)
        # Curved Baroque/Jugendstil bell dome + copper finial over corner tower (14-seg faceted dome)
        add_wcyl(sc, cx_t, cz_t, y_eave + 0.45, y_eave + 1.55, r_drum + 0.08, "clay_roof_de", segs=segs_t, cap_top=True)
        add_wcyl(sc, cx_t, cz_t, y_eave + 1.55, y_eave + 2.75, 1.08, "clay_roof_de", segs=segs_t, cap_top=True)
        add_wcyl(sc, cx_t, cz_t, y_eave + 2.75, y_eave + 3.95, 0.52, "palais_copper_de", segs=12, cap_top=True)
        add_wcyl(sc, cx_t, cz_t, y_eave + 3.95, y_eave + 5.25, 0.11, "brass_accent_de", segs=8, cap_top=True)

    # ------------------------------------------------------------------
    # 3. RED CLAY MANSARD ROOF + WAVY BAROQUE / JUGENDSTIL FRONT GABLES
    # ------------------------------------------------------------------
    # Main red clay mansard roof over entire footprint footprint x[4160..4189.5], z[-7066..-7050]
    add_mansard_roof(sc, 4160.5, 4188.5, -7066.0, -7049.5, y_eave + 0.25, h_low=3.4, h_top=2.1, mat_low="clay_roof_de", mat_top="clay_roof_de", inset=2.2)
    # Ornate wavy Baroque/Jugendstil central gable on north facade (x=4173.3, facing FES)
    # Cycle 3: sculpted concave-convex volute cheeks + raised curved trim ribbons & octagonal oculus
    gx = 4173.3
    gy0 = y_eave + 0.15
    g_zf = z_n - 0.55
    # Decorative flanking pedestal finials on parapet either side of gable
    for sg_p in (-1, 1):
        gx_p = gx + sg_p * 3.45
        add_wbox(sc, gx_p - 0.42, gx_p + 0.42, g_zf - 0.08, g_zf + 0.42, gy0, gy0 + 1.85, "yellow_trim_de", uv_scale=2.0)
        add_wbox(sc, gx_p - 0.56, gx_p + 0.56, g_zf - 0.16, g_zf + 0.48, gy0 + 1.85, gy0 + 2.15, "palais_trim_de", uv_scale=2.0)
        add_wcyl(sc, gx_p, g_zf + 0.16, gy0 + 2.15, gy0 + 2.75, 0.22, "brass_accent_de", segs=8, cap_top=True)
    # Continuous lower parapet entablature under gable
    add_wbox(sc, gx - 3.75, gx + 3.75, g_zf - 0.12, g_zf + 0.42, gy0 - 0.10, gy0 + 0.32, "yellow_trim_de", uv_scale=2.5)
    # Sculpted curved Baroque gable (true concave-convex volute profile, base half-width 3.05m, height 5.1m)
    add_curved_gable(sc, gx, g_zf, 0.42, gy0 + 0.32, half_w=3.05, height=5.10, mat_body="cream_stucco_de", mat_trim="yellow_trim_de")
    # Dormers along north mansard slope
    for dx in (4165.2, 4169.2, 4179.2, 4183.4):
        add_wbox(sc, dx - 0.95, dx + 0.95, z_n + 0.35, z_n + 2.2, y_eave + 0.45, y_eave + 2.55, "clay_roof_de", uv_scale=2.0)
        add_wbox(sc, dx - 0.58, dx + 0.58, z_n + 0.28, z_n + 0.42, y_eave + 1.0, y_eave + 2.25, "THA7WindowAtlasDE", uv_scale=1.5)
        add_wbox(sc, dx - 0.78, dx + 0.78, z_n + 0.22, z_n + 0.46, y_eave + 0.86, y_eave + 1.02, "palais_trim_de", uv_scale=2.0)
    # Ornate monumental stone chimneys
    for chx, chz in [(4163.5, -7054.0), (4185.0, -7054.0), (4174.0, -7058.5)]:
        add_wbox(sc, chx - 0.55, chx + 0.55, chz - 0.75, chz + 0.75, y_eave + 3.6, y_eave + 5.6, "ivory_stucco_de", uv_scale=2.0)
        add_wbox(sc, chx - 0.68, chx + 0.68, chz - 0.88, chz + 0.88, y_eave + 5.6, y_eave + 5.95, "palais_dark_stone_de", uv_scale=2.0)

    # ------------------------------------------------------------------
    # 4. EAST FACADE (along Diakonissenstrasse, x=4190.6, z -7067.5..-7056.4)
    # ------------------------------------------------------------------
    x_e = 4190.6
    for fl in range(1, 5):
        cy_e = y_plinth + fl * fh + fh * 0.54
        for bz in (-7064.8, -7061.8, -7058.6):
            add_wbox(sc, x_e - 0.03, x_e + 0.07, bz - 0.72, bz + 0.72, cy_e - fl_w * 0.5, cy_e + fl_w * 0.5, "WhiteFrameDE", uv_scale=2.0)
            add_wbox(sc, x_e + 0.04, x_e + 0.095, bz - 0.60, bz + 0.60, cy_e - fl_w * 0.45, cy_e + fl_w * 0.45, "THA7WindowAtlasDE", uv_scale=1.6)
            add_wbox(sc, x_e - 0.02, x_e + 0.22, bz - 0.85, bz + 0.85, cy_e - fl_w * 0.5 - 0.14, cy_e - fl_w * 0.5 + 0.02, "palais_trim_de", uv_scale=2.0)
    for fl in range(1, 4):
        cy_e = y_plinth + fl * fh + fh * 0.54
        for bz in (-7064.8, -7061.8, -7058.6):
            add_wbox(sc, x_e - 0.2, x_e + 0.04, bz - 0.85, bz + 0.85, cy_e + fl_w * 0.5 + 0.02, cy_e + fl_w * 0.5 + 0.24, "yellow_trim_de", uv_scale=2.0)
    for fy_b in (y_plinth + fh, y_plinth + 3 * fh, y_eave - 0.35):
        add_wbox(sc, x_e - 0.15, x_e + 0.26, -7067.6, -7056.2, fy_b - 0.14, fy_b + 0.16, "yellow_trim_de", uv_scale=2.5)
    add_wbox(sc, x_e - 0.25, x_e + 0.55, -7067.7, -7056.0, y_eave - 0.30, y_eave + 0.30, "yellow_trim_de", uv_scale=2.5)
    # Cycle 3 east facade enrichment: rusticated ground floor, arched portal + bronze canopy, corner quoins, wrought-iron balcony & arched ground windows
    add_wbox(sc, x_e - 0.12, x_e + 0.16, -7067.55, -7056.35, y_plinth - 0.2, y_plinth + 3.65, "ivory_stucco_de", uv_scale=3.0)
    for jy in (y_plinth + 0.95, y_plinth + 1.85, y_plinth + 2.75):
        add_wbox(sc, x_e - 0.04, x_e + 0.24, -7067.6, -7056.3, jy, jy + 0.14, "palais_trim_de", uv_scale=2.5)
    # East side arched ground windows + entrance portal at z=-7062.2
    for bz_g in (-7065.2, -7059.0):
        add_true_arched_window(sc, "E", x_e, bz_g, y_plinth + 1.95, 1.55, 2.85, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
    add_wbox(sc, x_e - 0.10, x_e + 0.30, -7063.45, -7060.95, y_plinth + 0.05, y_plinth + 3.30, "palais_trim_de", uv_scale=2.0)
    add_wbox(sc, x_e + 0.24, x_e + 0.34, -7063.20, -7061.20, y_plinth + 0.12, y_plinth + 2.95, "glass_atrium_de", uv_scale=1.6)
    add_wbox(sc, x_e, x_e + 1.35, -7064.10, -7060.30, y_plinth + 3.42, y_plinth + 3.72, "palais_dark_stone_de", uv_scale=2.0)
    add_wcyl(sc, x_e + 1.18, -7063.85, y_plinth - 0.8, y_plinth + 3.42, 0.075, "DarkMetalFrameDE", segs=8)
    add_wcyl(sc, x_e + 1.18, -7060.55, y_plinth - 0.8, y_plinth + 3.42, 0.075, "DarkMetalFrameDE", segs=8)
    # East facade protruding stone quoins at corners + mid-bay vertical pilasters
    for pz_pil in (-7066.8, -7060.2):
        add_wbox(sc, x_e - 0.05, x_e + 0.22, pz_pil - 0.34, pz_pil + 0.34, y_plinth + 3.65, y_eave - 0.15, "palais_trim_de", uv_scale=2.0)
    # East facade ornate wrought-iron balconies on floors 2 & 3 around central bay (z=-7061.8)
    for fl_b in (2, 3):
        by_b = y_plinth + fl_b * fh
        add_wbox(sc, x_e - 0.05, x_e + 0.82, -7063.15, -7060.45, by_b - 0.14, by_b + 0.04, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, x_e + 0.76, x_e + 0.86, -7063.10, -7060.50, by_b + 0.88, by_b + 0.98, "DarkMetalFrameDE", uv_scale=2.0)
        add_wbox(sc, x_e + 0.76, x_e + 0.86, -7063.10, -7060.50, by_b + 0.02, by_b + 0.10, "DarkMetalFrameDE", uv_scale=2.0)
        for kb_i in range(7):
            bz_k = -7062.95 + 2.30 * kb_i / 6.0
            add_wbox(sc, x_e + 0.78, x_e + 0.84, bz_k - 0.03, bz_k + 0.03, by_b + 0.05, by_b + 0.90, "DarkMetalFrameDE", uv_scale=2.0)
        for bz_e in (-7063.05, -7060.55):
            add_wbox(sc, x_e + 0.02, x_e + 0.84, bz_e - 0.03, bz_e + 0.03, by_b + 0.88, by_b + 0.98, "DarkMetalFrameDE", uv_scale=2.0)
    # East attic cornice dentil frieze
    add_wbox(sc, x_e - 0.05, x_e + 0.38, -7067.5, -7056.3, y_eave - 0.95, y_eave - 0.55, "palais_trim_de", uv_scale=2.5)
    # East corner roof finial ornament
    add_wbox(sc, x_e - 0.30, x_e + 0.30, -7066.95, -7066.35, y_eave + 0.15, y_eave + 1.55, "yellow_trim_de", uv_scale=2.0)
    add_wbox(sc, x_e - 0.40, x_e + 0.40, -7067.05, -7066.25, y_eave + 1.55, y_eave + 1.85, "palais_trim_de", uv_scale=2.0)

    # ------------------------------------------------------------------
    # 5. WEST FACADE (x=4157.6, z -7067.5..-7059.5) & SOUTH / CHAMFER FACADES
    # ------------------------------------------------------------------
    x_w = 4157.6
    for fl in range(1, 5):
        cy_w = y_plinth + fl * fh + fh * 0.54
        for bz in (-7065.2, -7062.2):
            add_wbox(sc, x_w - 0.07, x_w + 0.03, bz - 0.65, bz + 0.65, cy_w - fl_w * 0.5, cy_w + fl_w * 0.5, "WhiteFrameDE", uv_scale=2.0)
            add_wbox(sc, x_w - 0.095, x_w - 0.04, bz - 0.52, bz + 0.52, cy_w - fl_w * 0.45, cy_w + fl_w * 0.45, "THA7WindowAtlasDE", uv_scale=1.6)
            add_wbox(sc, x_w - 0.22, x_w + 0.02, bz - 0.78, bz + 0.78, cy_w - fl_w * 0.5 - 0.14, cy_w - fl_w * 0.5 + 0.02, "palais_trim_de", uv_scale=2.0)
    # SW chamfered facade windows + south step facade (z=-7056.1 / -7056.4 / -7052.3)
    for fl in range(1, 5):
        cy_s = y_plinth + fl * fh + fh * 0.54
        for bx in (4182.2, 4185.4, 4188.4):
            add_wbox(sc, bx - 0.65, bx + 0.65, -7056.35, -7056.25, cy_s - fl_w * 0.5, cy_s + fl_w * 0.5, "WhiteFrameDE", uv_scale=2.0)
            add_wbox(sc, bx - 0.52, bx + 0.52, -7056.38, -7056.27, cy_s - fl_w * 0.45, cy_s + fl_w * 0.45, "THA7WindowAtlasDE", uv_scale=1.6)
            add_wbox(sc, bx - 0.78, bx + 0.78, -7056.48, -7056.20, cy_s - fl_w * 0.5 - 0.14, cy_s - fl_w * 0.5 + 0.02, "palais_trim_de", uv_scale=2.0)
        # SW diagonal chamfer windows (between (4157.7,-7059.5) and (4173.7,-7045.5))
        dx_c, dz_c = 4173.7 - 4157.7, -7045.5 - (-7059.5)
        dl = math.hypot(dx_c, dz_c)
        ux_c, uz_c = dx_c / dl, dz_c / dl
        nx_c, nz_c = uz_c, -ux_c  # SW outward normal
        if nx_c > 0 or nz_c > 0:
            nx_c, nz_c = -nx_c, -nz_c
        for k_w in (3.0, 7.0, 11.0, 15.0):
            wx_c = 4157.7 + ux_c * k_w
            wz_c = -7059.5 + uz_c * k_w
            tx_c, tz_c = -nz_c, nx_c
            hw, hh = 0.56, fl_w * 0.46
            p0 = (wx_c + nx_c * 0.05 - tx_c * hw, cy_s - hh, wz_c + nz_c * 0.05 - tz_c * hw)
            p1 = (wx_c + nx_c * 0.05 + tx_c * hw, cy_s - hh, wz_c + nz_c * 0.05 + tz_c * hw)
            p2 = (wx_c + nx_c * 0.05 + tx_c * hw, cy_s + hh, wz_c + nz_c * 0.05 + tz_c * hw)
            p3 = (wx_c + nx_c * 0.05 - tx_c * hw, cy_s + hh, wz_c + nz_c * 0.05 - tz_c * hw)
            add_quad_out(sc, p0, p1, p2, p3, nx_c, nz_c, "WhiteFrameDE", uv_scale=1.8)
            q0 = (wx_c + nx_c * 0.085 - tx_c * (hw - 0.09), cy_s - hh + 0.09, wz_c + nz_c * 0.085 - tz_c * (hw - 0.09))
            q1 = (wx_c + nx_c * 0.085 + tx_c * (hw - 0.09), cy_s - hh + 0.09, wz_c + nz_c * 0.085 + tz_c * (hw - 0.09))
            q2 = (wx_c + nx_c * 0.085 + tx_c * (hw - 0.09), cy_s + hh - 0.09, wz_c + nz_c * 0.085 + tz_c * (hw - 0.09))
            q3 = (wx_c + nx_c * 0.085 - tx_c * (hw - 0.09), cy_s + hh - 0.09, wz_c + nz_c * 0.085 - tz_c * (hw - 0.09))
            add_quad_out(sc, q0, q1, q2, q3, nx_c, nz_c, "THA7WindowAtlasDE", uv_scale=1.6)
    # Cycle 3 south/chamfer enrichment: rusticated base, string courses, arched ground windows, pediments, corner quoin strips & balcony
    add_wbox(sc, 4179.0, 4190.6, -7056.52, -7056.20, y_plinth - 0.2, y_plinth + 3.65, "ivory_stucco_de", uv_scale=3.0)
    add_wbox(sc, 4180.5, 4190.5, -7056.60, -7056.30, y_plinth + fh - 0.12, y_plinth + fh + 0.18, "yellow_trim_de", uv_scale=2.5)
    add_wbox(sc, 4180.5, 4190.5, -7056.60, -7056.30, y_plinth + 3 * fh - 0.12, y_plinth + 3 * fh + 0.18, "yellow_trim_de", uv_scale=2.5)
    add_wbox(sc, 4179.9, 4190.9, -7056.75, -7056.15, y_eave - 0.30, y_eave + 0.30, "yellow_trim_de", uv_scale=2.5)
    # South ground-floor arched shopfront windows & door
    for bx_g in (4182.2, 4185.4, 4188.4):
        add_true_arched_window(sc, "S", bx_g, -7056.40, y_plinth + 1.95, 1.55, 2.85, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
    # South upper-floor sculpted triangular window pediments on floor 3 & 4
    for fl_p in (3, 4):
        cy_p = y_plinth + fl_p * fh + fh * 0.54 + fl_w * 0.5 + 0.28
        for bx_p in (4182.2, 4185.4, 4188.4):
            add_wbox(sc, bx_p - 0.88, bx_p + 0.88, -7056.44, -7056.18, cy_p, cy_p + 0.16, "palais_trim_de", uv_scale=2.0)
            add_wtri(sc, (bx_p - 0.78, cy_p + 0.16, -7056.28), (bx_p + 0.78, cy_p + 0.16, -7056.28), (bx_p, cy_p + 0.54, -7056.28), "yellow_trim_de")
            add_wtri(sc, (bx_p + 0.78, cy_p + 0.16, -7056.24), (bx_p - 0.78, cy_p + 0.16, -7056.24), (bx_p, cy_p + 0.54, -7056.24), "yellow_trim_de")
    # South facade vertical corner quoins & mid pilaster
    for bx_q in (4179.35, 4181.0, 4189.9):
        add_wbox(sc, bx_q - 0.28, bx_q + 0.28, -7056.48, -7056.20, y_plinth + 3.65, y_eave - 0.15, "palais_trim_de", uv_scale=2.0)
    # SW diagonal chamfer enrichment: stone string courses + arched ground windows + corner quoin piers
    dx_c2, dz_c2 = 4173.7 - 4157.7, -7045.5 - (-7059.5)
    dl2 = math.hypot(dx_c2, dz_c2)
    ux2, uz2 = dx_c2 / dl2, dz_c2 / dl2
    nx2, nz2 = uz2, -ux2
    if nx2 > 0 or nz2 > 0:
        nx2, nz2 = -nx2, -nz2
    tx2, tz2 = -nz2, nx2
    # String courses along diagonal chamfer
    for fy_c in (y_plinth + fh, y_plinth + 3 * fh, y_eave - 0.35):
        p_a = (4157.7 + nx2 * 0.22, fy_c, -7059.5 + nz2 * 0.22)
        p_b = (4173.7 + nx2 * 0.22, fy_c, -7045.5 + nz2 * 0.22)
        add_quad_out(sc, (p_a[0], fy_c - 0.16, p_a[2]), (p_b[0], fy_c - 0.16, p_b[2]), (p_b[0], fy_c + 0.18, p_b[2]), (p_a[0], fy_c + 0.18, p_a[2]), nx2, nz2, "yellow_trim_de", uv_scale=2.5)
    # Diagonal chamfer arched ground windows (3 bays) + central chamfer balcony
    for k_w in (3.5, 8.0, 12.5):
        wx_c2 = 4157.7 + ux2 * k_w + nx2 * 0.02
        wz_c2 = -7059.5 + uz2 * k_w + nz2 * 0.02
        # arched trim + glass facing SW normal
        cy_g = y_plinth + 2.0
        hw_g, hh_g = 0.72, 1.22
        p0 = (wx_c2 - tx2 * hw_g, cy_g - hh_g, wz_c2 - tz2 * hw_g)
        p1 = (wx_c2 + tx2 * hw_g, cy_g - hh_g, wz_c2 + tz2 * hw_g)
        p2 = (wx_c2 + tx2 * hw_g, cy_g + hh_g, wz_c2 + tz2 * hw_g)
        p3 = (wx_c2 - tx2 * hw_g, cy_g + hh_g, wz_c2 - tz2 * hw_g)
        add_quad_out(sc, p0, p1, p2, p3, nx2, nz2, "glass_atrium_de", uv_scale=2.0)
        add_quad_out(sc, (p0[0] - nx2 * 0.03 - tx2 * 0.16, cy_g - hh_g - 0.15, p0[2] - nz2 * 0.03 - tz2 * 0.16),
                     (p1[0] - nx2 * 0.03 + tx2 * 0.16, cy_g - hh_g - 0.15, p1[2] - nz2 * 0.03 + tz2 * 0.16),
                     (p1[0] - nx2 * 0.03 + tx2 * 0.16, cy_g - hh_g, p1[2] - nz2 * 0.03 + tz2 * 0.16),
                     (p0[0] - nx2 * 0.03 - tx2 * 0.16, cy_g - hh_g, p0[2] - nz2 * 0.03 - tz2 * 0.16), nx2, nz2, "palais_dark_stone_de", uv_scale=2.0)
    # Chamfer balcony on floor 3 (k=8.0)
    k_b2 = 8.0
    wx_b2 = 4157.7 + ux2 * k_b2
    wz_b2 = -7059.5 + uz2 * k_b2
    by_b2 = y_plinth + 3 * fh
    add_wbox(sc, wx_b2 - 1.55, wx_b2 + 1.55, wz_b2 - 0.10, wz_b2 + 0.86, by_b2 - 0.14, by_b2 + 0.04, "palais_trim_de", uv_scale=2.0)
    # diagonal top & bottom rails
    r_len = 2.9 / 2.0
    for r_off, r_ht in ((0.80, 0.92), (0.80, 0.04)):
        add_quad_out(sc, (wx_b2 + tx2 * r_len + nx2 * r_off - nx2 * 0.04, by_b2 + r_ht, wz_b2 + tz2 * r_len + nz2 * r_off - nz2 * 0.04),
                     (wx_b2 - tx2 * r_len + nx2 * r_off - nx2 * 0.04, by_b2 + r_ht, wz_b2 - tz2 * r_len + nz2 * r_off - nz2 * 0.04),
                     (wx_b2 - tx2 * r_len + nx2 * r_off + nx2 * 0.04, by_b2 + r_ht + 0.09, wz_b2 - tz2 * r_len + nz2 * r_off + nz2 * 0.04),
                     (wx_b2 + tx2 * r_len + nx2 * r_off + nx2 * 0.04, by_b2 + r_ht + 0.09, wz_b2 + tz2 * r_len + nz2 * r_off + nz2 * 0.04), nx2, nz2, "DarkMetalFrameDE", uv_scale=2.0)
    for kb_2 in range(7):
        kk = -1.30 + 2.60 * kb_2 / 6.0
        px_k = wx_b2 + tx2 * kk + nx2 * 0.80
        pz_k = wz_b2 + tz2 * kk + nz2 * 0.80
        add_wbox(sc, px_k - 0.03, px_k + 0.03, pz_k - 0.03, pz_k + 0.03, by_b2 + 0.04, by_b2 + 0.92, "DarkMetalFrameDE", uv_scale=2.0)
    # SW chamfer corner pilasters at both ends
    for k_p, sgn_p in ((0.6, 1), (21.0, 1)):
        px_p = 4157.7 + ux2 * k_p
        pz_p = -7059.5 + uz2 * k_p
        add_wbox(sc, px_p - 0.42, px_p + 0.42, pz_p - 0.42, pz_p + 0.42, y_plinth + 3.65, y_eave - 0.15, "yellow_trim_de", uv_scale=2.0)
    # West facade ground floor rustication & entrance bay (x=4157.6, z -7067.5..-7059.5)
    add_wbox(sc, x_w - 0.12, x_w + 0.16, -7067.40, -7059.70, y_plinth - 0.2, y_plinth + 3.65, "ivory_stucco_de", uv_scale=3.0)
    for jy in (y_plinth + 0.95, y_plinth + 1.85, y_plinth + 2.75):
        add_wbox(sc, x_w - 0.24, x_w + 0.04, -7067.45, -7059.65, jy, jy + 0.14, "palais_trim_de", uv_scale=2.5)
    for bz_wg in (-7065.2, -7062.2):
        add_true_arched_window(sc, "W", x_w, bz_wg, y_plinth + 1.95, 1.55, 2.85, mat_glass="glass_atrium_de", mat_trim="yellow_trim_de", mat_sill="palais_dark_stone_de")
    # West facade pilaster & quoin strips
    for pz_p in (-7066.8, -7060.2):
        add_wbox(sc, x_w - 0.20, x_w + 0.06, pz_p - 0.32, pz_p + 0.32, y_plinth + 3.65, y_eave - 0.15, "palais_trim_de", uv_scale=2.0)
    # Cycle 4: attic stone balustrade either side of the curved central gable (north parapet)
    y_bal = gy0 + 0.32
    for sg_b in (-1.0, 1.0):
        x_ba, x_bb = gx + sg_b * 6.55, gx + sg_b * 11.2
        x0_bal, x1_bal = min(x_ba, x_bb), max(x_ba, x_bb)
        add_wbox(sc, x0_bal, x1_bal, g_zf - 0.03, g_zf + 0.30, y_bal + 0.92, y_bal + 1.15, "yellow_trim_de", uv_scale=2.2)  # handrail
        add_wbox(sc, x0_bal, x1_bal, g_zf - 0.02, g_zf + 0.28, y_bal - 0.10, y_bal + 0.14, "yellow_trim_de", uv_scale=2.2)  # base rail
        nx_b = max(3, int((x1_bal - x0_bal) / 0.62))
        for kb in range(nx_b + 1):
            xb = x0_bal + (x1_bal - x0_bal) * kb / float(nx_b)
            add_wbox(sc, xb - 0.075, xb + 0.075, g_zf - 0.01, g_zf + 0.26, y_bal + 0.14, y_bal + 0.92, "ivory_stucco_de", uv_scale=2.0)
        # End piers with ball finials
        add_wbox(sc, x_bb - (0.26 if sg_b > 0 else 0.0), x_bb + (0.26 if sg_b < 0 else 0.0), g_zf - 0.06, g_zf + 0.36, y_bal, y_bal + 1.25, "yellow_trim_de", uv_scale=2.0)
        add_wcyl(sc, x_bb, g_zf + 0.14, y_bal + 1.25, y_bal + 1.62, 0.17, "palais_copper_de", segs=8, cap_top=True)
    # Cycle 4: Diakonissenstrasse (east) outer-bay relieving arches (clear of portal z -7063.45..-7060.95 & inner arches)
    for bz_arc in (-7066.75, -7057.45):
        add_true_arched_window(sc, "E", x_e + 0.02, bz_arc, y_plinth + 2.05, 0.85, 2.55,
                               mat_glass="glass_atrium_de", mat_trim="palais_trim_de", mat_sill="palais_dark_stone_de")
        # Decorative arch voussoir keystone accent
        add_wbox(sc, x_e + 0.24, x_e + 0.40, bz_arc - 0.14, bz_arc + 0.14, y_plinth + 3.30, y_plinth + 3.62, "brass_accent_de", uv_scale=1.6)
    # Cycle 4/5: stronger gilded wrought-iron roof crest, ornate weathervane sunburst & tall central finial above gable apex
    g_fin_y = gy0 + 0.32 + 5.10 + 1.85
    for k_cr in range(5):
        off_cr = (k_cr - 2) * 0.40
        add_wbox(sc, gx + off_cr - 0.055, gx + off_cr + 0.055, g_zf + 0.01, g_zf + 0.16, g_fin_y - 0.22, g_fin_y + 0.92, "DarkMetalFrameDE", uv_scale=2.0)
        add_wcyl(sc, gx + off_cr, g_zf + 0.08, g_fin_y + 0.92, g_fin_y + 1.10, 0.065, "brass_accent_de", segs=6, cap_top=True)
    # Horizontal crossbar with scrolled end knobs + lower trellis bar for dense crest silhouette
    add_wbox(sc, gx - 0.86, gx + 0.86, g_zf + 0.03, g_zf + 0.14, g_fin_y - 0.06, g_fin_y + 0.08, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, gx - 0.74, gx + 0.74, g_zf + 0.04, g_zf + 0.13, g_fin_y + 0.36, g_fin_y + 0.46, "DarkMetalFrameDE", uv_scale=2.0)
    for sg_k in (-1.0, 1.0):
        add_wcyl(sc, gx + sg_k * 0.90, g_zf + 0.08, g_fin_y - 0.14, g_fin_y + 0.16, 0.075, "brass_accent_de", segs=6, cap_top=True)
    # Tall central gilded crest spear + orb + weathervane arrow
    add_wbox(sc, gx - 0.06, gx + 0.06, g_zf + 0.04, g_zf + 0.13, g_fin_y + 0.90, g_fin_y + 1.55, "DarkMetalFrameDE", uv_scale=2.0)
    add_wcyl(sc, gx, g_zf + 0.085, g_fin_y + 1.55, g_fin_y + 1.85, 0.14, "brass_accent_de", segs=8, cap_top=True)
    add_wbox(sc, gx - 0.36, gx + 0.36, g_zf + 0.06, g_zf + 0.11, g_fin_y + 1.70, g_fin_y + 1.78, "brass_accent_de", uv_scale=2.0)
    # Sunburst gilded rays behind crest (9 bolder gold wedges radiating from finial orb, radius 0.24..1.04m)
    for k_sun in range(9):
        ang_s = math.pi * (0.08 + 0.84 * k_sun / 8.0)
        dx_s, dy_s = math.cos(ang_s), math.sin(ang_s)
        px_s, py_s = gx + dx_s * 0.24, g_fin_y + 0.80 + dy_s * 0.24
        qx_s, qy_s = gx + dx_s * 1.04, g_fin_y + 0.80 + dy_s * 1.04
        tx_s, ty_s = -dy_s * 0.085, dx_s * 0.085
        add_quad_out(sc, (px_s - tx_s, py_s - ty_s, g_zf + 0.015), (px_s + tx_s, py_s + ty_s, g_zf + 0.015),
                     (qx_s + tx_s * 0.35, qy_s + ty_s * 0.35, g_zf + 0.015), (qx_s - tx_s * 0.35, qy_s - ty_s * 0.35, g_zf + 0.015),
                     0.0, -1.0, "brass_accent_de", uv_scale=1.6)
    # Flanking gable shoulder finials reinforced with brass orbs
    for sg_f in (-1.0, 1.0):
        add_wcyl(sc, gx + sg_f * 3.45, g_zf + 0.16, gy0 + 2.72, gy0 + 3.10, 0.12, "brass_accent_de", segs=6, cap_top=True)
    # East/NE corner roof crest ornaments (orange-copper bud finials)
    for rfx, rfz in [(4188.4, -7056.6), (4160.2, -7056.0)]:
        add_wbox(sc, rfx - 0.22, rfx + 0.22, rfz - 0.22, rfz + 0.22, y_eave + 4.4, y_eave + 6.1, "palais_copper_de", uv_scale=2.0)
        add_wcyl(sc, rfx, rfz, y_eave + 6.1, y_eave + 7.0, 0.18, "brass_accent_de", segs=6, cap_top=True)


def build_kongress_palais_hero(sc):
    """Bespoke neo-baroque Kongress Palais Kassel + wings + forecourt pavilions + garden + tram hub + Sunday Hotel + Parkhaus."""
    ensure_mats(sc)

    # =========================================================================
    # 1. MAIN HALL (x 4099.5..4131.5, z -7180..-7111.5) with TRUE SLOPED HIPPED ROOF
    # =========================================================================
    gmin, gmean, _ = ground_bounds(sc, 4099.5, 4131.5, -7180.0, -7111.5)
    # True sloped hipped dark-slate main roof covering full main hall footprint (7.4m ridge height)
    y_main_eave = gmean + 17.2
    add_hip_roof(sc, 4099.5, 4131.5, -7180.0, -7111.5, y_main_eave, h_roof=7.4, ridge_frac=0.22, mat_name="palais_roof_slate_de", overhang=0.55, ridge_mat="palais_copper_de")
    # Cycle 3: Secondary raised mansard/clerestory silver-slate & copper crown integrated inside the main hipped ridge.
    # Base footprint (x 4113.35..4117.65, half-width 2.15m) at y_main_eave+6.35 sits flush on / slightly embedded into
    # the main slate hip slope (main roof height at dx=2.15 is +6.44), while N/S ends stay inside the flat ridge zone
    # (rz0=-7165.24..rz1=-7126.26), so the steep crown emerges cleanly out of the ridgeline with zero stepped-box seam.
    y_crown_base = y_main_eave + 6.35
    add_mansard_roof(sc, 4113.35, 4117.65, -7155.5, -7136.0, y_crown_base, h_low=2.6, h_top=1.65, mat_low="palais_roof_slate_de", mat_top="palais_copper_de", inset=0.85)
    # Copper ridge crest vents flanking the crown along the flat main ridge
    for vz_c in (-7161.0, -7131.0):
        add_wbox(sc, 4115.1, 4115.9, vz_c - 0.72, vz_c + 0.72, y_main_eave + 7.35, y_main_eave + 8.35, "palais_copper_de", uv_scale=2.0)
    # Central copper lantern / cupola spire atop integrated crown
    y_crown_top = y_crown_base + 2.6 + 1.65  # y_main_eave + 10.6
    add_wbox(sc, 4114.15, 4116.85, -7147.3, -7143.7, y_crown_top - 0.05, y_crown_top + 2.65, "palais_copper_de", uv_scale=2.0)
    # Glazed slit lights on lantern N/S faces
    add_wbox(sc, 4114.45, 4116.55, -7147.38, -7147.24, y_crown_top + 0.55, y_crown_top + 1.95, "glass_atrium_de", uv_scale=1.6)
    add_wbox(sc, 4114.45, 4116.55, -7143.76, -7143.62, y_crown_top + 0.55, y_crown_top + 1.95, "glass_atrium_de", uv_scale=1.6)
    add_wbox(sc, 4114.55, 4116.45, -7146.9, -7144.1, y_crown_top + 2.65, y_crown_top + 3.95, "palais_copper_de", uv_scale=2.0)
    add_wcyl(sc, 4115.5, -7145.5, y_crown_top + 3.95, y_crown_top + 5.65, 0.12, "brass_accent_de", segs=8, cap_top=True)
    # Copper eave gutters + downspouts on main hall (all 4 eaves) and flanking wings
    y_gut = y_main_eave - 0.10
    for gz_g in (-7180.55, -7110.95):
        add_wbox(sc, 4098.85, 4132.15, gz_g - 0.11, gz_g + 0.11, y_gut, y_gut + 0.17, "palais_copper_de", uv_scale=2.0)
    for gx_g in (4098.95, 4132.05):
        add_wbox(sc, gx_g - 0.11, gx_g + 0.11, -7180.55, -7110.95, y_gut, y_gut + 0.17, "palais_copper_de", uv_scale=2.0)
    # Vertical copper downspouts at main hall corners & mid-bays
    for dxs, dzs in [(4099.05, -7179.6), (4131.95, -7179.6), (4099.05, -7112.1), (4131.95, -7112.1),
                     (4099.05, -7161.0), (4131.95, -7161.0), (4099.05, -7138.5), (4131.95, -7138.5)]:
        add_wbox(sc, dxs - 0.075, dxs + 0.075, dzs - 0.075, dzs + 0.075, gmin - 1.2, y_main_eave - 0.25, "palais_copper_de", uv_scale=2.0)
    # Wing copper eave gutters + downspouts (west & east wings)
    gmin_w0, gmean_w0, _ = ground_bounds(sc, 4076.5, 4099.5, -7185.0, -7137.0)
    add_wbox(sc, 4076.0, 4099.9, -7185.08, -7184.86, gmean_w0 + 16.42, gmean_w0 + 16.58, "palais_copper_de", uv_scale=2.0)
    add_wbox(sc, 4076.0, 4076.22, -7185.0, -7137.0, gmean_w0 + 16.42, gmean_w0 + 16.58, "palais_copper_de", uv_scale=2.0)
    for dzw in (-7184.5, -7161.0, -7137.5):
        add_wbox(sc, 4076.42, 4076.56, dzw - 0.06, dzw + 0.06, gmin_w0 - 1.2, gmean_w0 + 16.4, "palais_copper_de", uv_scale=2.0)
    gmin_e0, gmean_e0, _ = ground_bounds(sc, 4131.5, 4153.5, -7186.0, -7137.0)
    add_wbox(sc, 4131.1, 4154.0, -7186.08, -7185.86, gmean_e0 + 16.42, gmean_e0 + 16.58, "palais_copper_de", uv_scale=2.0)
    add_wbox(sc, 4153.28, 4153.50, -7186.0, -7137.0, gmean_e0 + 16.42, gmean_e0 + 16.58, "palais_copper_de", uv_scale=2.0)
    for dze in (-7185.5, -7161.0, -7137.5):
        add_wbox(sc, 4153.44, 4153.58, dze - 0.06, dze + 0.06, gmin_e0 - 1.2, gmean_e0 + 16.4, "palais_copper_de", uv_scale=2.0)
    # Roof dormers along S & N main roof slopes (Cycle 4: fixed outward glazing orientation)
    for dx in (4105.0, 4110.8, 4120.2, 4126.0):
        add_wbox(sc, dx - 1.1, dx + 1.1, -7119.5, -7115.0, y_main_eave + 1.4, y_main_eave + 3.8, "palais_roof_slate_de", uv_scale=2.0)
        add_true_arched_window(sc, "S", dx, -7115.0, y_main_eave + 2.6, 1.15, 1.95, mat_glass="glass_atrium_de", mat_trim="palais_trim_de", mat_sill="palais_trim_de")
    for dx in (4108.0, 4115.5, 4123.0):
        add_wbox(sc, dx - 1.25, dx + 1.25, -7176.5, -7172.0, y_main_eave + 1.5, y_main_eave + 3.9, "palais_roof_slate_de", uv_scale=2.0)
        add_true_arched_window(sc, "N", dx, -7176.5, y_main_eave + 2.7, 1.20, 2.05, mat_glass="glass_atrium_de", mat_trim="palais_trim_de", mat_sill="palais_trim_de")
    # Decorative stone chimneys on main roof
    for cx_ch in (4104.5, 4126.5):
        for cz_ch in (-7164.0, -7128.0):
            add_wbox(sc, cx_ch - 0.55, cx_ch + 0.55, cz_ch - 0.55, cz_ch + 0.55, y_main_eave + 4.5, y_main_eave + 7.3, "palais_trim_de", uv_scale=2.0)
            add_wbox(sc, cx_ch - 0.68, cx_ch + 0.68, cz_ch - 0.68, cz_ch + 0.68, y_main_eave + 7.3, y_main_eave + 7.65, "palais_dark_stone_de", uv_scale=2.0)

    # Main hall full-height sandstone walls (extend from buried base to y_main_eave; 1.5cm proud of inner handle wall)
    add_wbox(sc, 4099.485, 4131.515, -7180.015, -7111.485, gmin - 1.8, y_main_eave, "palais_sandstone_de", uv_scale=4.0)
    central = sc.add_building(
        [(4099.5, -7111.5), (4131.5, -7111.5), (4131.5, -7180.0), (4099.5, -7180.0)],
        floors=1, floor_h=1.0, roof="flat",
        roof_mat="palais_roof_slate_de", wall_mat="palais_sandstone_de",
        plinth_h=1.1, mask=False, collider=True, name="kongress_palais_main",
    )
    # Manually sculpt vertical pilasters, all 5 floors of true arched windows on N/S/E/W
    # South front (z=-7111.5, facing Friedrich-Ebert-Str. & portico): ground arch + tall organ-hall arch rows
    for wx in (4102.5, 4106.5, 4110.5, 4115.5, 4120.5, 4124.5, 4128.5):
        add_true_arched_window(sc, "S", wx, -7111.5, gmean + 4.4, 2.2, 4.2)
        add_true_arched_window(sc, "S", wx, -7111.5, gmean + 10.4, 2.2, 4.6)
    # Rear (north), East & West large arched bays (Cycle 4: N/S outward orientation fixed -> windows now proud of wall)
    for wz_n in (4103.5, 4109.0, 4115.0, 4121.0, 4127.0):
        add_true_arched_window(sc, "N", wz_n, -7180.0, gmean + 4.4, 2.0, 4.0)
        add_true_arched_window(sc, "N", wz_n, -7180.0, gmean + 10.4, 2.0, 4.4)
    for wz_w in (-7178.0, -7172.5, -7167.0, -7161.5, -7156.0, -7150.5, -7145.0):
        add_true_arched_window(sc, "W", 4099.5, wz_w, gmean + 4.4, 2.2, 4.2)
        add_true_arched_window(sc, "W", 4099.5, wz_w, gmean + 10.6, 2.2, 4.8)
    for wz_e in (-7178.0, -7172.5, -7167.0, -7161.5, -7156.0, -7150.5, -7145.0):
        add_true_arched_window(sc, "E", 4131.5, wz_e, gmean + 4.4, 2.2, 4.2)
        add_true_arched_window(sc, "E", 4131.5, wz_e, gmean + 10.6, 2.2, 4.8)
    # Corner quoins / pilaster strips around main hall
    for px in (4099.3, 4113.0, 4131.3):
        add_wbox(sc, px, px + 0.48, -7111.4, -7110.7, gmean + 1.0, gmean + 17.2, "palais_trim_de", uv_scale=2.0)
    for pz in (-7180.1, -7160.0, -7139.5):
        add_wbox(sc, 4099.0, 4099.8, pz, pz + 0.55, gmean + 1.0, gmean + 17.2, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, 4131.2, 4132.0, pz, pz + 0.55, gmean + 1.0, gmean + 17.2, "palais_trim_de", uv_scale=2.0)
    # Main entablature / cornice band under eave
    add_wbox(sc, 4098.7, 4132.3, -7180.6, -7110.9, gmean + 16.6, gmean + 17.3, "palais_trim_de", uv_scale=3.0)
    add_wbox(sc, 4098.4, 4132.6, -7181.0, -7110.5, gmean + 17.3, gmean + 17.8, "palais_dark_stone_de", uv_scale=3.0)

    # =========================================================================
    # 2. WEST & EAST SIDE WINGS with TRUE SLOPED HIPPED ROOFS
    # =========================================================================
    # West wing (x 4076.5..4099.5, z -7185..-7137)
    gmin_w, gmean_w, _ = ground_bounds(sc, 4076.5, 4099.5, -7185.0, -7137.0)
    add_wbox(sc, 4076.5, 4099.5, -7185.0, -7137.0, gmin_w - 1.8, gmean_w + 16.5, "palais_sandstone_de", uv_scale=4.0)
    add_hip_roof(sc, 4076.5, 4099.5, -7185.0, -7137.0, gmean_w + 16.5, h_roof=4.6, ridge_x=False, ridge_frac=0.30, mat_name="palais_roof_slate_de", overhang=0.50, ridge_mat="palais_copper_de")
    add_wbox(sc, 4076.1, 4099.9, -7185.4, -7136.6, gmean_w + 15.9, gmean_w + 16.6, "palais_trim_de", uv_scale=3.0)
    for wz_w in (-7181.0, -7175.0, -7169.0, -7163.0, -7157.0, -7151.0, -7144.0):
        add_true_arched_window(sc, "W", 4076.5, wz_w, gmean_w + 4.4, 2.1, 4.0)
        add_true_arched_window(sc, "W", 4076.5, wz_w, gmean_w + 10.4, 2.1, 4.4)
    for wx_w in (4083.0, 4089.0, 4095.0):
        add_true_arched_window(sc, "S", wx_w, -7137.0, gmean_w + 4.4, 2.0, 3.8)
        add_true_arched_window(sc, "S", wx_w, -7137.0, gmean_w + 10.4, 2.0, 4.2)
    # West wing dormers
    for dz in (-7175.0, -7161.0, -7147.0):
        add_wbox(sc, 4078.5, 4082.5, dz - 0.9, dz + 0.9, gmean_w + 17.5, gmean_w + 19.6, "palais_roof_slate_de", uv_scale=2.0)
        add_true_arched_window(sc, "W", 4078.5, dz, gmean_w + 18.5, 0.85, 1.35, mat_glass="glass_atrium_de", mat_trim="palais_trim_de", mat_sill="palais_trim_de")

    # East wing (x 4131.5..4153.5, z -7186..-7137)
    gmin_e, gmean_e, _ = ground_bounds(sc, 4131.5, 4153.5, -7186.0, -7137.0)
    add_wbox(sc, 4131.5, 4153.5, -7186.0, -7137.0, gmin_e - 1.8, gmean_e + 16.5, "palais_sandstone_de", uv_scale=4.0)
    add_hip_roof(sc, 4131.5, 4153.5, -7186.0, -7137.0, gmean_e + 16.5, h_roof=4.6, ridge_x=False, ridge_frac=0.30, mat_name="palais_roof_slate_de", overhang=0.50, ridge_mat="palais_copper_de")
    add_wbox(sc, 4131.1, 4153.9, -7186.4, -7136.6, gmean_e + 15.9, gmean_e + 16.6, "palais_trim_de", uv_scale=3.0)
    for wz_e in (-7182.0, -7176.0, -7170.0, -7164.0, -7158.0, -7152.0, -7145.0):
        add_true_arched_window(sc, "E", 4153.5, wz_e, gmean_e + 4.4, 2.1, 4.0)
        add_true_arched_window(sc, "E", 4153.5, wz_e, gmean_e + 10.4, 2.1, 4.4)
    # Cycle 5: exposed inner courtyard faces of main hall (east face x=4131.5 & west face x=4099.5, z -7137..-7111.5)
    # filling blank sandstone walls visible from Stadthallengarten & sv_commons_04 (2 upper-story arched bay rows)
    for wz_mh_e in (-7132.0, -7127.0, -7122.0, -7117.0):
        add_true_arched_window(sc, "E", 4131.5, wz_mh_e, gmean + 4.8, 1.9, 3.8)
        add_true_arched_window(sc, "E", 4131.5, wz_mh_e, gmean + 10.6, 1.9, 4.2)
    for wz_mh_w in (-7132.0, -7127.0, -7122.0, -7117.0):
        add_true_arched_window(sc, "W", 4099.5, wz_mh_w, gmean + 4.8, 1.9, 3.8)
        add_true_arched_window(sc, "W", 4099.5, wz_mh_w, gmean + 10.6, 1.9, 4.2)
    # Upper-story arched windows on main hall north rear wall (z=-7180.0) above Kolonnadenfluegel roof
    for wx_nh in (4103.5, 4109.0, 4115.0, 4121.0, 4127.0):
        add_true_arched_window(sc, "N", wx_nh, -7180.0, gmean + 14.6, 1.8, 2.8)
    for wx_e in (4137.0, 4143.0, 4149.0):
        add_true_arched_window(sc, "S", wx_e, -7137.0, gmean_e + 4.4, 2.0, 3.8)
        add_true_arched_window(sc, "S", wx_e, -7137.0, gmean_e + 10.4, 2.0, 4.2)
    for dz in (-7175.0, -7161.0, -7147.0):
        add_wbox(sc, 4150.0, 4154.0, dz - 0.9, dz + 0.9, gmean_e + 17.5, gmean_e + 19.6, "palais_roof_slate_de", uv_scale=2.0)
        add_true_arched_window(sc, "E", 4154.0, dz, gmean_e + 18.5, 0.85, 1.35, mat_glass="glass_atrium_de", mat_trim="palais_trim_de", mat_sill="palais_trim_de")
    # East wing north colonnade portico (z -7137..-7131)
    for col_x in (4134.5, 4140.5, 4146.5, 4152.5):
        add_wcyl(sc, col_x, -7131.5, gmean_e - 0.5, gmean_e + 12.6, 0.58, "palais_trim_de", segs=12)
    add_wbox(sc, 4131.5, 4154.5, -7137.2, -7130.8, gmean_e + 12.6, gmean_e + 13.8, "palais_trim_de", uv_scale=3.0)

    # =========================================================================
    # 3. GRAND COLONNADED PORTICO, SCULPTED PEDIMENT & STEPS (North front)
    # =========================================================================
    port_x0, port_x1 = 4104.5, 4126.5
    port_z0, port_z1 = -7113.5, -7101.2
    # Cycle 4 terrain-fix: portico deck & steps anchored to the LIVE north-front terrain (ground ~190.6m),
    # not the uphill-skewed main-hall mean (193.7m). Previously steps hung 5-6m above the slope.
    port_ground = sc.ground_y(0.5 * (port_x0 + port_x1), -7105.0)
    p_floor_y = port_ground + 2.55
    p_ent_y = p_floor_y + 10.85      # entablature base
    p_frieze_y = p_floor_y + 12.40   # dark frieze base
    ped_base_y = p_floor_y + 13.20
    ped_peak_y = ped_base_y + 5.10
    # 12 broad granite entrance steps descending continuously to terrain at z -7093.8
    n_steps = 12
    st_z_start = port_z1
    st_run = 0.62
    st_top_first = p_floor_y - 0.05
    st_top_last = sc.ground_y(0.5 * (port_x0 + port_x1), port_z1 + n_steps * st_run) + 0.16
    st_gmin = min(sc.ground_y(0.5 * (port_x0 + port_x1), port_z1 + (k + 0.5) * st_run) for k in range(n_steps))
    for i in range(n_steps):
        sy_top = st_top_first + (st_top_last - st_top_first) * (i / float(n_steps - 1))
        sz0 = st_z_start + i * st_run
        sz1 = sz0 + st_run + 0.04
        add_wbox(sc, port_x0 - 0.9 + i * 0.10, port_x1 + 0.9 - i * 0.10, sz0, sz1,
                 st_gmin - 1.6, sy_top, "plaza_granite_de" if i % 2 == 0 else "plaza_dark_granite_de", uv_scale=2.0)
    # Low stone cheek walls flanking the stair flight (grounded down to terrain)
    for sx_ch in (port_x0 - 1.35, port_x1 + 0.35):
        add_wbox(sc, sx_ch, sx_ch + 1.0, port_z1, port_z1 + n_steps * st_run + 0.4,
                 st_gmin - 1.6, p_floor_y + 0.45, "palais_sandstone_de", uv_scale=2.5)
        add_wbox(sc, sx_ch - 0.10, sx_ch + 1.10, port_z1, port_z1 + n_steps * st_run + 0.5,
                 p_floor_y + 0.45, p_floor_y + 0.68, "palais_trim_de", uv_scale=2.0)
    # Portico deck slab + buried podium foundation
    add_wbox(sc, port_x0, port_x1, port_z0, port_z1, st_gmin - 1.6, p_floor_y, "palais_sandstone_de", uv_scale=3.0)
    add_wbox(sc, port_x0 - 0.15, port_x1 + 0.15, port_z0, port_z1 + 0.15, p_floor_y - 0.22, p_floor_y + 0.04, "palais_trim_de", uv_scale=2.5)
    # 6 monumental Corinthian-scaled columns + bases + capitals
    col_xs = [4106.2, 4109.8, 4113.4, 4117.6, 4121.2, 4124.8]
    for cx in col_xs:
        add_wbox(sc, cx - 0.85, cx + 0.85, port_z1 - 1.45, port_z1 + 0.25, p_floor_y, p_floor_y + 0.55, "palais_trim_de", uv_scale=2.0)
        add_wcyl(sc, cx, port_z1 - 0.6, p_floor_y + 0.50, p_floor_y + 10.20, 0.62, "palais_trim_de", segs=12)
        add_wbox(sc, cx - 0.88, cx + 0.88, port_z1 - 1.45, port_z1 + 0.25, p_floor_y + 10.15, p_floor_y + 10.85, "palais_trim_de", uv_scale=2.0)
    # Side return columns
    for sz in (-7107.0, -7110.5):
        add_wcyl(sc, port_x0 + 0.6, sz, p_floor_y, p_floor_y + 10.20, 0.62, "palais_trim_de", segs=12)
        add_wcyl(sc, port_x1 - 0.6, sz, p_floor_y, p_floor_y + 10.20, 0.62, "palais_trim_de", segs=12)
    # Entablature + dark frieze band
    add_wbox(sc, port_x0 - 0.5, port_x1 + 0.5, port_z0, port_z1 + 0.4, p_ent_y, p_frieze_y, "palais_trim_de", uv_scale=3.0)
    add_wbox(sc, port_x0 - 0.8, port_x1 + 0.8, port_z0, port_z1 + 0.8, p_frieze_y, ped_base_y, "palais_dark_stone_de", uv_scale=3.0)
    # Cycle 4: gilded frieze lettering KONGRESS PALAIS on north entablature face
    frieze_key = make_wide_sign_tex(sc, "KONGRESS PALAIS", bg_rgb=(38, 34, 28), fg_rgb=(232, 198, 96), W=1024, H=96)
    add_tex_quad_out(sc,
                     (4110.0, p_frieze_y + 0.14, port_z1 + 0.84), (4121.0, p_frieze_y + 0.14, port_z1 + 0.84),
                     (4121.0, ped_base_y - 0.14, port_z1 + 0.84), (4110.0, ped_base_y - 0.14, port_z1 + 0.84),
                     0.0, 1.0, frieze_key)
    # Sculpted triangular pediment (thick front + back + sloped copper roof slopes)
    ped_mid_x = 0.5 * (port_x0 + port_x1)
    pz_f = port_z1 + 0.75
    pz_b = port_z0
    # Front tympanum (double-sided to prevent backface hole)
    add_wtri(sc, (port_x0 - 0.1, ped_base_y, pz_f), (port_x1 + 0.1, ped_base_y, pz_f), (ped_mid_x, ped_peak_y, pz_f), "palais_trim_de")
    add_wtri(sc, (port_x1 + 0.1, ped_base_y, pz_f), (port_x0 - 0.1, ped_base_y, pz_f), (ped_mid_x, ped_peak_y, pz_f), "palais_trim_de")
    # Back tympanum
    add_wtri(sc, (port_x0 - 0.1, ped_base_y, pz_b), (port_x1 + 0.1, ped_base_y, pz_b), (ped_mid_x, ped_peak_y, pz_b), "palais_trim_de")
    # Sloped copper roof slopes of pediment
    add_sloped_roof_quad(sc, (port_x0 - 0.35, ped_base_y + 0.15, pz_f + 0.18), (ped_mid_x, ped_peak_y + 0.25, pz_f + 0.18), (ped_mid_x, ped_peak_y + 0.25, pz_b), (port_x0 - 0.35, ped_base_y + 0.15, pz_b), "palais_copper_de")
    add_sloped_roof_quad(sc, (ped_mid_x, ped_peak_y + 0.25, pz_f + 0.18), (port_x1 + 0.35, ped_base_y + 0.15, pz_f + 0.18), (port_x1 + 0.35, ped_base_y + 0.15, pz_b), (ped_mid_x, ped_peak_y + 0.25, pz_b), "palais_copper_de")
    # Cycle 4: deeper sculpted pediment tympanum relief (coat-of-arms laurel wreath, flanking scrolls, acroteria)
    # Dark inner recessed tympanum field (slightly proud panel adding shadow depth)
    add_tri_out(sc, (port_x0 + 1.1, ped_base_y + 0.35, pz_f + 0.03), (port_x1 - 1.1, ped_base_y + 0.35, pz_f + 0.03),
                (ped_mid_x, ped_peak_y - 0.45, pz_f + 0.03), 0.0, 1.0, "palais_dark_stone_de")
    # Central wreath medallion (12-gon raised ring + brass boss) at pediment centre
    wcy = ped_base_y + 1.95
    wr = 1.05
    n_w = 12
    w_pts = [(ped_mid_x + math.cos(2 * math.pi * k / n_w + math.pi / 12) * wr, wcy + math.sin(2 * math.pi * k / n_w + math.pi / 12) * wr) for k in range(n_w)]
    for k in range(n_w):
        a0 = w_pts[k]
        b0 = w_pts[(k + 1) % n_w]
        a1 = (ped_mid_x + (a0[0] - ped_mid_x) * 0.64, wcy + (a0[1] - wcy) * 0.64)
        b1 = (ped_mid_x + (b0[0] - ped_mid_x) * 0.64, wcy + (b0[1] - wcy) * 0.64)
        add_quad_out(sc, (a1[0], a1[1], pz_f + 0.14), (b1[0], b1[1], pz_f + 0.14), (b0[0], b0[1], pz_f + 0.14), (a0[0], a0[1], pz_f + 0.14), 0.0, 1.0, "palais_trim_de", uv_scale=1.8)
        add_tri_out(sc, (ped_mid_x, wcy, pz_f + 0.18), (a1[0], a1[1], pz_f + 0.18), (b1[0], b1[1], pz_f + 0.18), 0.0, 1.0, "brass_accent_de")
    # Flanking low-relief sculpted scroll panels left/right of wreath
    for sx_rel, cx_rel in ((-1, ped_mid_x - 3.8), (1, ped_mid_x + 3.8)):
        add_wbox(sc, cx_rel - 1.15, cx_rel + 1.15, pz_f + 0.04, pz_f + 0.16, ped_base_y + 0.85, ped_base_y + 1.55, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, cx_rel - 0.75, cx_rel + 0.75, pz_f + 0.15, pz_f + 0.25, ped_base_y + 1.05, ped_base_y + 1.35, "brass_accent_de", uv_scale=2.0)
    # Raking cornice edge trim + apex acroterion pedestal + bronze Nike/finial silhouette
    for sg_x in (-1.0, 1.0):
        ex = port_x1 + 0.35 if sg_x > 0 else port_x0 - 0.35
        add_wbox(sc, min(ex, ped_mid_x) - 0.12, max(ex, ped_mid_x) + 0.12, pz_f + 0.08, pz_f + 0.22, ped_base_y + 0.12, ped_base_y + 0.34, "palais_trim_de", uv_scale=2.0)
    add_wbox(sc, ped_mid_x - 0.55, ped_mid_x + 0.55, pz_f - 0.10, pz_f + 0.30, ped_peak_y, ped_peak_y + 0.45, "palais_trim_de", uv_scale=2.0)
    add_wbox(sc, ped_mid_x - 0.28, ped_mid_x + 0.28, pz_f - 0.06, pz_f + 0.24, ped_peak_y + 0.45, ped_peak_y + 1.35, "palais_trim_de", uv_scale=2.0)
    add_wbox(sc, ped_mid_x - 0.55, ped_mid_x + 0.55, pz_f - 0.04, pz_f + 0.22, ped_peak_y + 1.05, ped_peak_y + 1.35, "brass_accent_de", uv_scale=2.0)
    for ex_ac in (port_x0 - 0.35, port_x1 + 0.35):
        add_wbox(sc, ex_ac - 0.32, ex_ac + 0.32, pz_f - 0.05, pz_f + 0.28, ped_base_y, ped_base_y + 0.55, "palais_trim_de", uv_scale=2.0)
        add_wcyl(sc, ex_ac, pz_f + 0.12, ped_base_y + 0.55, ped_base_y + 1.15, 0.20, "brass_accent_de", segs=6)
    # Deep bronze-framed glazed entrance portal with canopy
    add_wbox(sc, 4111.5, 4119.5, -7113.9, -7112.2, p_floor_y, p_floor_y + 7.4, "glass_atrium_de", uv_scale=2.0)
    add_wbox(sc, 4111.0, 4112.0, -7114.1, -7112.0, p_floor_y, p_floor_y + 7.6, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4119.0, 4120.0, -7114.1, -7112.0, p_floor_y, p_floor_y + 7.6, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4110.6, 4120.4, -7114.2, -7111.8, p_floor_y + 7.4, p_floor_y + 8.3, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4110.8, 4120.2, -7116.8, -7113.8, p_floor_y + 6.4, p_floor_y + 6.9, "palais_roof_slate_de", uv_scale=2.0)
    add_wbox(sc, 4111.0, 4111.6, -7116.6, -7113.8, p_floor_y, p_floor_y + 6.4, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4119.4, 4120.0, -7116.6, -7113.8, p_floor_y, p_floor_y + 6.4, "brass_accent_de", uv_scale=2.0)
    # Portico wood-and-brass double doors
    add_wbox(sc, 4113.6, 4114.9, -7113.9, -7112.7, p_floor_y + 0.1, p_floor_y + 4.1, "palais_dark_stone_de", uv_scale=2.0)
    add_wbox(sc, 4116.1, 4117.4, -7113.9, -7112.7, p_floor_y + 0.1, p_floor_y + 4.1, "palais_dark_stone_de", uv_scale=2.0)
    # Cycle 4: bronze & glowing-glass entrance lanterns flanking the grand stairs (top & bottom landings)
    for lx_l, lz_l, ly_l in (
        (port_x0 - 1.72, port_z1 - 0.4, p_floor_y), (port_x1 + 1.72, port_z1 - 0.4, p_floor_y),
        (port_x0 - 0.95, port_z1 + n_steps * st_run + 0.7, st_top_last), (port_x1 + 0.95, port_z1 + n_steps * st_run + 0.7, st_top_last),
    ):
        l_gy = sc.ground_y(lx_l, lz_l)
        l_base = min(ly_l, l_gy + 0.1)
        add_wbox(sc, lx_l - 0.26, lx_l + 0.26, lz_l - 0.26, lz_l + 0.26, l_gy - 1.2, l_base + 0.95, "palais_dark_stone_de", uv_scale=2.0)
        add_wbox(sc, lx_l - 0.20, lx_l + 0.20, lz_l - 0.20, lz_l + 0.20, l_base + 0.95, l_base + 2.65, "brass_accent_de", uv_scale=2.0)
        add_wbox(sc, lx_l - 0.15, lx_l + 0.15, lz_l - 0.15, lz_l + 0.15, l_base + 1.10, l_base + 2.20, "ad_panel_yellow_de", uv_scale=1.5)
        add_wbox(sc, lx_l - 0.30, lx_l + 0.30, lz_l - 0.30, lz_l + 0.30, l_base + 2.65, l_base + 3.00, "palais_copper_de", uv_scale=2.0)
        add_wcyl(sc, lx_l, lz_l, l_base + 3.00, l_base + 3.35, 0.10, "brass_accent_de", segs=6, cap_top=True)

    # =========================================================================
    # 4. ASCHROTTFLUEGEL (east-south wing, x 4155..4190, z -7180.5..-7150)
    # =========================================================================
    gmin_a, gmean_a, _ = ground_bounds(sc, 4155.0, 4190.0, -7180.5, -7149.0)
    add_wbox(sc, 4155.0, 4181.5, -7180.5, -7153.0, gmin_a - 1.8, gmean_a + 4.2, "palais_dark_stone_de", uv_scale=4.0)
    add_wbox(sc, 4155.0, 4177.5, -7177.0, -7157.0, gmin_a - 1.8, gmean_a + 12.6, "palais_sandstone_de", uv_scale=4.0)
    # Sloped slate hip roof over Aschrottfluegel
    add_hip_roof(sc, 4155.0, 4177.5, -7177.0, -7157.0, gmean_a + 12.6, h_roof=2.8, ridge_x=False, ridge_frac=0.28, mat_name="palais_roof_slate_de", overhang=0.45, ridge_mat="palais_copper_de")
    # Glazed modern atrium / foyer box
    add_wbox(sc, 4179.0, 4189.5, -7179.5, -7150.0, gmin_a - 1.8, gmean_a + 8.2, "glass_atrium_de", uv_scale=3.0)
    add_wbox(sc, 4177.5, 4190.2, -7180.5, -7149.0, gmean_a + 8.2, gmean_a + 9.4, "palais_trim_de", uv_scale=3.0)
    # Aschrottfluegel south facade arched windows + cornice
    add_wbox(sc, 4154.6, 4178.2, -7180.9, -7156.6, gmean_a + 12.0, gmean_a + 12.7, "palais_trim_de", uv_scale=2.5)
    for wx in (4157.5, 4162.0, 4166.5, 4171.0, 4175.5):
        add_true_arched_window(sc, "N", wx, -7180.5, gmean_a + 9.2, 2.0, 3.8)
        add_true_arched_window(sc, "N", wx, -7180.5, gmean_a + 3.6, 2.0, 3.2)
    for wx in (4160.0, 4166.0, 4172.0):
        add_true_arched_window(sc, "S", wx, -7153.0, gmean_a + 3.6, 2.1, 3.4)

    # =========================================================================
    # 5. KOLONNADENFLUEGEL (south colonnade wing x 4099..4131, z -7221..-7180)
    # =========================================================================
    gmin_k, _, _ = ground_bounds(sc, 4098.5, 4131.5, -7222.2, -7180.5)
    base_k = gmin_k - 1.8
    k_mean = sc.ground_y(4115.0, -7200.0)
    add_wbox(sc, 4099.0, 4131.2, -7222.0, -7180.6, base_k, k_mean + 9.2, "palais_sandstone_de", uv_scale=4.0)
    add_hip_roof(sc, 4099.0, 4131.2, -7222.0, -7180.6, k_mean + 9.2, h_roof=3.0, ridge_x=False, ridge_frac=0.36, mat_name="palais_roof_slate_de", overhang=0.45, ridge_mat="palais_copper_de")
    add_wbox(sc, 4098.4, 4132.0, -7222.4, -7180.2, k_mean + 8.6, k_mean + 9.3, "palais_trim_de", uv_scale=3.0)
    # East & south & west colonnades + tall windows
    for cz in (-7184.0, -7190.0, -7196.0, -7202.0, -7208.0, -7214.0, -7218.5):
        add_wcyl(sc, 4132.2, cz, base_k, k_mean + 8.5, 0.38, "palais_trim_de", segs=10)
    for cx in (4104.0, 4110.0, 4116.0, 4122.0, 4128.0):
        add_wcyl(sc, cx, -7222.2, base_k, k_mean + 8.5, 0.38, "palais_trim_de", segs=10)
    for wx in (4103.5, 4108.5, 4113.5, 4118.5, 4123.5, 4128.0):
        add_true_arched_window(sc, "S", wx, -7180.6, k_mean + 4.6, 1.9, 3.8)
        add_true_arched_window(sc, "N", wx, -7222.0, k_mean + 4.6, 1.9, 3.8)
    for wz in (-7185.0, -7191.0, -7197.0, -7203.0, -7209.0, -7215.0):
        add_true_arched_window(sc, "E", 4131.2, wz, k_mean + 4.6, 1.9, 3.8)
        add_true_arched_window(sc, "W", 4099.0, wz, k_mean + 4.6, 1.9, 3.8)
    # Kolonnadenfluegel south-western corner turret accent & heavy south cornice/coping
    add_wbox(sc, 4098.4, 4132.4, -7222.6, -7221.9, k_mean + 8.55, k_mean + 9.25, "palais_trim_de", uv_scale=3.0)
    for cx_k in (4101.5, 4115.0, 4129.5):
        add_wbox(sc, cx_k - 0.42, cx_k + 0.42, -7222.55, -7221.92, k_mean + 1.5, k_mean + 8.65, "palais_trim_de", uv_scale=2.0)

    # =========================================================================
    # 6. BUTTER-YELLOW NEOCLASSICAL STADTHALLE FORECOURT PAVILIONS
    #    (along Friedrich-Ebert-Strasse north frontage — Kunsttempel footprints)
    # =========================================================================
    build_yellow_stadthalle_pavilion(sc, "stadthalle_pav_w", 4105.4, -7059.6, w=7.4, d=12.4, gnd_y=187.75)
    build_yellow_stadthalle_pavilion(sc, "stadthalle_pav_e", 4122.7, -7059.3, w=7.4, d=12.4, gnd_y=187.25)

    # =========================================================================
    # 7. STADTHALLENGARTEN FORMAL GARDEN & AXIAL PROMENADE
    # =========================================================================
    _, pg, _ = ground_bounds(sc, 4100.0, 4154.0, -7137.0, -7090.0)
    # Colored granite forecourt slabs following natural slope with buried skirts
    # Cycle 3: continuous terrain-conforming graded surfaces (zero steps/seams) for lower forecourt & upper terrace
    add_graded_surface(sc, 4101.0, 4130.5, -7099.5, -7089.5, "plaza_granite_de", lift=0.16, nx=3, nz=3, skirt=1.95, uv_m=3.0)
    # Upper terrace / axial granite promenade leading from steps into garden (z -7135.5..-7099.5)
    add_graded_surface(sc, 4100.5, 4133.5, -7135.5, -7099.5, "plaza_granite_de", lift=0.16, nx=4, nz=8, skirt=1.95, uv_m=3.0)
    # Axial dark-granite promenade band - single continuous graded strip from FES tram hub up to grand steps
    # (z -7135.5..-7090.0; lifted 0.20m above local FSB terrain at every station with flush shared edges)
    prom_nz = 16
    prom_z0, prom_z1 = -7135.5, -7090.0
    prom_x0, prom_x1 = 4112.6, 4118.4
    prom_dz = (prom_z1 - prom_z0) / prom_nz
    prom_dx = (prom_x1 - prom_x0) / 2.0
    def _prom_y(ix, iz):
        wx_p = prom_x0 + ix * prom_dx
        wz_p = prom_z0 + iz * prom_dz
        return sc.ground_y(wx_p, wz_p) + 0.22
    for iz in range(prom_nz):
        za, zb = prom_z0 + iz * prom_dz, prom_z0 + (iz + 1) * prom_dz
        if sc.is_asphalt(4115.5, 0.5 * (za + zb)):
            continue
        for ix in range(2):
            xa, xb = prom_x0 + ix * prom_dx, prom_x0 + (ix + 1) * prom_dx
            add_sloped_roof_quad(sc, (xa, _prom_y(ix, iz), za), (xb, _prom_y(ix + 1, iz), za), (xb, _prom_y(ix + 1, iz + 1), zb), (xa, _prom_y(ix, iz + 1), zb), "plaza_dark_granite_de", uv_m=2.5)
        # Flush vertical side kerb skirts (continuous edges, no gaps/seams)
        add_quad_out(sc, (prom_x0, _prom_y(0, iz + 1) - 0.65, zb), (prom_x0, _prom_y(0, iz + 1), zb), (prom_x0, _prom_y(0, iz), za), (prom_x0, _prom_y(0, iz) - 0.65, za), -1.0, 0.0, "plaza_dark_granite_de", uv_scale=2.5)
        add_quad_out(sc, (prom_x1, _prom_y(2, iz) - 0.65, za), (prom_x1, _prom_y(2, iz), za), (prom_x1, _prom_y(2, iz + 1), zb), (prom_x1, _prom_y(2, iz + 1) - 0.65, zb), 1.0, 0.0, "plaza_dark_granite_de", uv_scale=2.5)
    # West & East formal grass lawn parterres (terrain-conforming graded lawn slabs sitting 4cm proud of granite terrace)
    for lx0, lx1, lz0, lz1 in [
        (4102.0, 4111.0, -7133.5, -7101.5),
        (4120.0, 4131.5, -7133.5, -7101.5),
    ]:
        add_graded_surface(sc, lx0, lx1, lz0, lz1, "grass", lift=0.20, nx=3, nz=7, skirt=0.75, uv_m=3.5)
    # Side lawns west & east of forecourt (terrain-conforming graded slabs)
    add_graded_surface(sc, 4094.0, 4100.5, -7134.5, -7102.0, "grass", lift=0.16, nx=2, nz=6, skirt=1.6, uv_m=3.5)
    add_graded_surface(sc, 4134.0, 4144.0, -7134.5, -7112.0, "grass", lift=0.16, nx=2, nz=5, skirt=1.6, uv_m=3.5)

    # Tiered circular stone FOUNTAIN in east garden plaza (x 4145.5, z -7122.5)
    fx, fz = 4141.5, -7122.5
    fy = sc.ground_y(fx, fz)
    # Outer circular paved apron (Cycle 5: bright sunlit granite apron + pale marble trim ring & outer kerb)
    add_wcyl(sc, fx, fz, fy - 1.2, fy + 0.18, 4.9, "plaza_granite_de", segs=20)
    add_wcyl(sc, fx, fz, fy - 1.2, fy + 0.26, 4.98, "palais_trim_de", segs=20, cap_top=False)
    # Lower basin wall & water (pale limestone basin wall + thin dark accent band)
    add_wcyl(sc, fx, fz, fy + 0.18, fy + 0.82, 3.65, "palais_trim_de", segs=16)
    add_wcyl(sc, fx, fz, fy + 0.46, fy + 0.58, 3.69, "palais_dark_stone_de", segs=16, cap_top=False)
    add_wcyl(sc, fx, fz, fy + 0.80, fy + 0.88, 3.05, "water_basin_de", segs=16)
    # Pedestal & middle tier bowl
    add_wcyl(sc, fx, fz, fy + 0.88, fy + 1.85, 0.92, "palais_trim_de", segs=12)
    add_wcyl(sc, fx, fz, fy + 1.85, fy + 2.20, 2.05, "ivory_stucco_de", segs=14)
    add_wcyl(sc, fx, fz, fy + 2.18, fy + 2.25, 1.65, "water_basin_de", segs=14)
    # Upper bowl & finial
    add_wcyl(sc, fx, fz, fy + 2.25, fy + 3.15, 0.42, "palais_trim_de", segs=10)
    add_wcyl(sc, fx, fz, fy + 3.15, fy + 3.42, 0.95, "ivory_stucco_de", segs=12)
    add_wcyl(sc, fx, fz, fy + 3.40, fy + 3.48, 0.68, "water_basin_de", segs=12)
    add_wcyl(sc, fx, fz, fy + 3.48, fy + 4.25, 0.16, "brass_accent_de", segs=8)
    # Cycle 3/5 FOUNTAIN upgrades: bolder aerated water jets/spouts + bright stone seating rim around apron
    # Central tall aerated water jet + crown of 4 vertical jets on upper bowl
    add_wcyl(sc, fx, fz, fy + 4.25, fy + 6.55, 0.12, "water_jet_de", segs=6, cap_top=True)
    add_wcyl(sc, fx, fz, fy + 6.55, fy + 7.05, 0.24, "water_jet_de", segs=6, cap_top=True)
    for a_j in range(4):
        aj = math.pi * 0.5 * a_j + math.pi * 0.25
        jx, jz = fx + math.cos(aj) * 0.52, fz + math.sin(aj) * 0.52
        add_wcyl(sc, jx, jz, fy + 3.46, fy + 5.05, 0.09, "water_jet_de", segs=6, cap_top=True)
    # Middle bowl crown of 6 arcing spouts & falling water curtains down into lower basin
    for a_m in range(6):
        am = 2 * math.pi * a_m / 6.0
        mx_j, mz_j = fx + math.cos(am) * 1.72, fz + math.sin(am) * 1.72
        add_wcyl(sc, mx_j, mz_j, fy + 2.22, fy + 3.05, 0.08, "water_jet_de", segs=6, cap_top=True)
        # Arcing translucent-blue spout ribbons cascading outward to lower basin water surface
        nx_s, nz_s = math.cos(am), math.sin(am)
        tx_s, tz_s = -nz_s, nx_s
        x_in, z_in = fx + nx_s * 1.88, fz + nz_s * 1.88
        x_out, z_out = fx + nx_s * 2.66, fz + nz_s * 2.66
        add_quad_out(
            sc,
            (x_in - tx_s * 0.14, fy + 2.30, z_in - tz_s * 0.14),
            (x_in + tx_s * 0.14, fy + 2.30, z_in + tz_s * 0.14),
            (x_out + tx_s * 0.20, fy + 0.90, z_out + tz_s * 0.20),
            (x_out - tx_s * 0.20, fy + 0.90, z_out - tz_s * 0.20),
            nx_s * 0.5, nz_s * 0.5, "water_jet_de", uv_scale=2.0,
        )
        add_quad_out(
            sc,
            (x_in + tx_s * 0.14, fy + 2.30, z_in + tz_s * 0.14),
            (x_in - tx_s * 0.14, fy + 2.30, z_in - tz_s * 0.14),
            (x_out - tx_s * 0.20, fy + 0.90, z_out - tz_s * 0.20),
            (x_out + tx_s * 0.20, fy + 0.90, z_out + tz_s * 0.20),
            nx_s * 0.5, nz_s * 0.5, "water_jet_de", uv_scale=2.0,
        )
    # Circular stone seating rim around outer fountain apron (16-facet ring bench, r 3.92..4.62m, top fy+0.56)
    # Cycle 4: 20 sectors with 4 cardinal gangway gaps -> 16 crisp granite seating segments + grader-parterre ring walk
    n_rim = 20
    r_in_r, r_out_r = 3.90, 4.64
    for k_r in range(n_rim):
        a0 = 2 * math.pi * k_r / n_rim + math.pi / n_rim
        a1 = 2 * math.pi * (k_r + 1) / n_rim + math.pi / n_rim
        # Leave 4 gangway gaps at cardinals for visitors to reach fountain basin
        if k_r % 5 == 0:
            continue
        # Slight gap between seat blocks to read as individual granite/marble seating stones
        a0s = a0 + 0.012
        a1s = a1 - 0.012
        ix0, iz0 = fx + math.cos(a0s) * r_in_r, fz + math.sin(a0s) * r_in_r
        ix1, iz1 = fx + math.cos(a1s) * r_in_r, fz + math.sin(a1s) * r_in_r
        ox0, oz0 = fx + math.cos(a0s) * r_out_r, fz + math.sin(a0s) * r_out_r
        ox1, oz1 = fx + math.cos(a1s) * r_out_r, fz + math.sin(a1s) * r_out_r
        y_seat = fy + 0.56
        y_base_r = fy - 0.85  # buried foundation base so every rim segment is strictly grounded on sloping terrain
        # Top seat slab (Cycle 5: bright ivory marble coping so the 16-segment seating rim reads clearly in overview)
        add_sloped_roof_quad(sc, (ix0, y_seat, iz0), (ox0, y_seat, oz0), (ox1, y_seat, oz1), (ix1, y_seat, iz1), "ivory_stucco_de", uv_m=2.0)
        # Thin dark granite kerb lip along inner rim base for crisp contrast
        add_wbox(sc, ix0 - 0.06, ix0 + 0.06, iz0 - 0.06, iz0 + 0.06, y_base_r, y_seat - 0.06, "plaza_dark_granite_de", uv_scale=2.0)
        # Inner vertical face (facing fountain center)
        add_quad_out(sc, (ix0, y_base_r, iz0), (ix0, y_seat, iz0), (ix1, y_seat, iz1), (ix1, y_base_r, iz1), -math.cos(am), -math.sin(am), "plaza_dark_granite_de", uv_scale=2.0)
        # Outer vertical face (facing garden path)
        add_quad_out(sc, (ox1, y_base_r, oz1), (ox1, y_seat, oz1), (ox0, y_seat, oz0), (ox0, y_base_r, oz0), math.cos(am), math.sin(am), "plaza_dark_granite_de", uv_scale=2.0)
        # Radial end faces of each stone seat segment (outward-facing from sector ends)
        vx_e, vz_e = math.sin(a0s), -math.cos(a0s)
        add_quad_out(sc, (ix0, y_base_r, iz0), (ix0, y_seat, iz0), (ox0, y_seat, oz0), (ox0, y_base_r, oz0), vx_e, vz_e, "plaza_dark_granite_de", uv_scale=2.0)
        vx_e2, vz_e2 = -math.sin(a1s), math.cos(a1s)
        add_quad_out(sc, (ox1, y_base_r, oz1), (ox1, y_seat, oz1), (ix1, y_seat, iz1), (ix1, y_base_r, iz1), vx_e2, vz_e2, "plaza_dark_granite_de", uv_scale=2.0)
        # Raised granite divider blocks between seating sectors (buried base)
        if k_r % 2 == 0:
            add_wbox(sc, fx + math.cos(a0) * 4.25 - 0.16, fx + math.cos(a0) * 4.25 + 0.16,
                     fz + math.sin(a0) * 4.25 - 0.16, fz + math.sin(a0) * 4.25 + 0.16,
                     fy - 0.85, fy + 0.86, "palais_trim_de", uv_scale=2.0)
    # Cycle 4: Terrain-conforming radial garden walkways (4 broad granite paths framing the fountain terrace)
    n_rw = 16
    for k_w in range(4):
        ang = k_w * math.pi * 0.5
        ux_w, uz_w = math.cos(ang), math.sin(ang)
        vx_w, vz_w = -uz_w, ux_w
        hw_w = 1.05
        r0_w, r1_w = 4.95, 9.2
        seg_steps = 4
        for s_i in range(seg_steps):
            ra = r0_w + (r1_w - r0_w) * s_i / seg_steps
            rb = r0_w + (r1_w - r0_w) * (s_i + 1) / seg_steps
            corner_pt = lambda rr, ss: (fx + ux_w * rr + vx_w * hw_w * ss, fz + uz_w * rr + vz_w * hw_w * ss)
            c00, c01, c10, c11 = corner_pt(ra, -1.0), corner_pt(ra, 1.0), corner_pt(rb, -1.0), corner_pt(rb, 1.0)
            y00 = sc.ground_y(*c00) + 0.19
            y01 = sc.ground_y(*c01) + 0.19
            y10 = sc.ground_y(*c10) + 0.19
            y11 = sc.ground_y(*c11) + 0.19
            add_sloped_roof_quad(sc, (c00[0], y00, c00[1]), (c01[0], y01, c01[1]), (c11[0], y11, c11[1]), (c10[0], y10, c10[1]), "plaza_dark_granite_de", uv_m=2.5)
            # Buried kerb skirts along both sides so path never floats
            add_quad_out(sc, (c00[0], y00 - 0.65, c00[1]), (c00[0], y00, c00[1]), (c10[0], y10, c10[1]), (c10[0], y10 - 0.65, c10[1]), -vx_w, -vz_w, "plaza_dark_granite_de", uv_scale=2.5)
            add_quad_out(sc, (c01[0], y01 - 0.65, c01[1]), (c01[0], y01, c01[1]), (c11[0], y11, c11[1]), (c11[0], y11 - 0.65, c11[1]), vx_w, vz_w, "plaza_dark_granite_de", uv_scale=2.5)
    # Low circular kerb ring / apron extension around fountain (r=4.66..7.4, per-facet terrain-conforming so zero floating)
    for k_ap in range(16):
        aa0 = 2 * math.pi * k_ap / 16
        aa1 = 2 * math.pi * (k_ap + 1) / 16
        pin0 = (fx + math.cos(aa0) * 4.64, fz + math.sin(aa0) * 4.64)
        pin1 = (fx + math.cos(aa1) * 4.64, fz + math.sin(aa1) * 4.64)
        pout0 = (fx + math.cos(aa0) * 7.35, fz + math.sin(aa0) * 7.35)
        pout1 = (fx + math.cos(aa1) * 7.35, fz + math.sin(aa1) * 7.35)
        yin0, yin1 = sc.ground_y(*pin0) + 0.20, sc.ground_y(*pin1) + 0.20
        yo0, yo1 = sc.ground_y(*pout0) + 0.17, sc.ground_y(*pout1) + 0.17
        add_sloped_roof_quad(sc, (pin0[0], yin0, pin0[1]), (pout0[0], yo0, pout0[1]), (pout1[0], yo1, pout1[1]), (pin1[0], yin1, pin1[1]), "plaza_granite_de", uv_m=2.5)
        # Outer buried rim skirt
        add_quad_out(sc, (pout0[0], yo0 - 0.75, pout0[1]), (pout0[0], yo0, pout0[1]), (pout1[0], yo1, pout1[1]), (pout1[0], yo1 - 0.75, pout1[1]), math.cos(0.5 * (aa0 + aa1)), math.sin(0.5 * (aa0 + aa1)), "plaza_dark_granite_de", uv_scale=2.5)

    # Formal trimmed hedge borders framing the lawn parterres (Cycle 4: trimmed view corridor gaps toward fountain terrace)
    hedge_segs = [
        [(4102.5, -7101.5), (4111.0, -7101.5)],
        [(4120.0, -7101.5), (4130.5, -7101.5)],
        [(4102.5, -7133.2), (4110.5, -7133.2)],
        [(4120.0, -7133.2), (4130.5, -7133.2)],
        [(4102.0, -7104.0), (4102.0, -7130.5)],
        [(4111.2, -7102.5), (4111.2, -7132.0)],
        [(4119.8, -7102.5), (4119.8, -7115.2)],
        [(4119.8, -7130.2), (4119.8, -7132.5)],
        [(4131.6, -7102.5), (4131.6, -7114.6)],
        [(4131.6, -7130.8), (4131.6, -7132.5)],
    ]
    for seg in hedge_segs:
        if all(not sc.is_asphalt(px, pz) for px, pz in seg):
            try:
                sc.add_hedge(seg, height=1.05, width=0.80, style="privet_trimmed", seed=42)
            except Exception:
                pass

    # Cycle 5: formal colourful low flower-bed ribbons inside the lawn parterres (bright red/yellow/purple/rose)
    flower_strips = [
        (4103.4, 4110.2, -7105.2, "flower_red_de"),
        (4103.4, 4110.2, -7129.8, "flower_yellow_de"),
        (4120.6, 4130.4, -7105.2, "flower_purple_de"),
        (4120.6, 4130.4, -7129.8, "flower_rose_de"),
    ]
    for fx0, fx1, fz_s, fmat in flower_strips:
        n_ch = 3
        ch_dx = (fx1 - fx0) / float(n_ch)
        for ci in range(n_ch):
            xa, xb = fx0 + ci * ch_dx, fx0 + (ci + 1) * ch_dx
            y_a = sc.ground_y(xa, fz_s)
            y_b = sc.ground_y(xb, fz_s)
            if sc.is_asphalt(0.5 * (xa + xb), fz_s):
                continue
            y_lo, y_hi = min(y_a, y_b), max(y_a, y_b)
            # Dark soil kerb border + raised flower ribbon sitting cleanly above lawn slab
            add_wbox(sc, xa - 0.08, xb + 0.08, fz_s - 0.44, fz_s + 0.44, y_lo - 0.25, y_lo + 0.29, "plaza_dark_granite_de", uv_scale=2.0)
            add_wbox(sc, xa, xb, fz_s - 0.34, fz_s + 0.34, y_lo - 0.10, y_hi + 0.36, fmat, uv_scale=2.0)

    # Park benches framing promenade & fountain (compact grounded low-poly benches, correct facing)
    bench_specs = [
        (4111.8, -7103.0, -90.0), (4111.8, -7124.0, -90.0),
        (4119.2, -7103.0, 90.0), (4119.2, -7124.0, 90.0),
        (4135.4, -7126.8, -90.0), (4135.4, -7118.2, -90.0),
        (4105.0, -7093.5, 180.0), (4126.0, -7093.5, 180.0),
    ]
    for bx, bz, yaw_d in bench_specs:
        add_compact_park_bench(sc, (bx, bz), yaw_deg=yaw_d, length=1.8)
    # Extra benches around the fountain ring facing the basin
    for ang_b in (30.0, 150.0, 210.0, 330.0):
        ab = math.radians(ang_b)
        bx_f, bz_f = fx + math.cos(ab) * 5.55, fz + math.sin(ab) * 5.55
        add_compact_park_bench(sc, (bx_f, bz_f), yaw_deg=(90.0 - ang_b), length=1.7)

    # Hex concrete planters + bollards along FES plaza kerb and garden (6 planters; trimmed for headroom)
    for px, pz in [(4103.5, -7091.5), (4108.0, -7091.5), (4123.0, -7091.5), (4127.5, -7091.5), (4135.0, -7111.5), (4093.5, -7111.5)]:
        if not sc.is_asphalt(px, pz):
            furniture_de.add_hex_concrete_planter(sc, (px, pz), radius=0.72, with_shrub=True, seed=18)
    for px, pz in [(4101.5, -7090.2), (4106.0, -7090.2), (4110.5, -7090.2), (4121.5, -7090.2), (4126.0, -7090.2), (4130.5, -7090.2)]:
        if not sc.is_asphalt(px, pz):
            furniture_de.add_stvo_bollard(sc, (px, pz), style="drop_post")
    # Deutsche Post box & glass recycling bank on plaza side
    if not sc.is_asphalt(4092.0, -7089.5):
        furniture_de.add_deutsche_post_box(sc, (4092.0, -7089.5), yaw=0.0)
    if not sc.is_asphalt(4137.5, -7135.0):
        furniture_de.add_glass_recycling_bank(sc, (4137.5, -7135.0), yaw=0.0)

    # Rich native trees in formal garden & around Palais (>= 7m spacing, strictly clear of asphalt)
    garden_trees = [
        (4106.0, -7108.0, "linden", 1.08), (4106.0, -7119.0, "linden", 0.98),
        (4106.0, -7129.5, "oak", 0.95), (4125.0, -7108.0, "linden", 1.05),
        (4125.0, -7119.5, "linden", 0.98), (4125.0, -7129.5, "oak", 0.92),
        (4139.5, -7107.5, "linden", 0.95), (4143.0, -7132.5, "oak", 0.90),
        (4090.0, -7108.0, "linden", 0.95), (4090.0, -7121.0, "linden", 0.96), (4090.0, -7132.0, "oak", 0.92),
        (4133.5, -7100.5, "linden", 0.95),
    ]
    for tx, tz, sp, scl in garden_trees:
        if not sc.is_asphalt(tx, tz):
            sc.add_tree((tx, tz), species=sp, scale=scl, yaw_deg=(tx * 37 + tz * 19) % 360)

    # =========================================================================
    # 8. TRAM STOP KONGRESS-PALAIS/STADTHALLE (Friedrich-Ebert-Strasse)
    # =========================================================================
    # Raised granite platforms with yellow tactile guide strips
    for px0, px1, pz0, pz1, ty0, ty1 in [
        (4101.4, 4130.0, -7075.5, -7071.5, -7074.8, -7074.22),
        (4101.4, 4130.0, -7085.7, -7081.5, -7082.78, -7082.20),
    ]:
        _, pg_y, _ = ground_bounds(sc, px0, px1, pz0, pz1)
        add_wbox(sc, px0, px1, pz0, pz1, pg_y - 1.5, pg_y + 0.22, "plaza_granite_de", uv_scale=3.0)
        # Curb coping edge
        add_wbox(sc, px0 + 0.2, px1 - 0.2, pz0 + 0.1, pz0 + 0.42, pg_y + 0.20, pg_y + 0.27, "plaza_dark_granite_de", uv_scale=2.0)
        # Yellow tactile paving strip along safety edge
        add_wbox(sc, px0 + 1.2, px1 - 1.2, ty0, ty1, pg_y + 0.22, pg_y + 0.245, "tactile_yellow_de", uv_scale=2.0)
    # Glass shelters with dark frames + bright branded KVG/Kongress-Palais ad lightbox panels (Cycle 3)
    sc.add_bus_shelter((4111.5, -7073.5), yaw=0.0, bays=2, style="de_glass_dark")
    sc.add_bus_shelter((4120.5, -7083.7), yaw=math.pi, bays=2, style="de_glass_dark")
    # Bright saturated branded shelter poster textures & lightbox panels facing the FES tram tracks
    ad_tex_1 = sc.mat_bank.make_shop_sign_tex("KONGRESS PALAIS", bg_rgb=(22, 96, 198), fg_rgb=(255, 232, 86))
    ad_tex_2 = sc.mat_bank.make_shop_sign_tex("STADTHALLE KASSEL", bg_rgb=(216, 38, 40), fg_rgb=(255, 255, 255))
    ad_tex_3 = sc.mat_bank.make_shop_sign_tex("KVG KASSEL", bg_rgb=(252, 196, 22), fg_rgb=(18, 24, 32))
    # Shelter 1 at (4111.5, -7073.5) yaw=0: back glass wall faces north (-Z) at z=-7074.205; road/track at z=-7078.5
    # Platform surface height at shelter footprint
    _, gy_s1, _ = ground_bounds(sc, 4109.5, 4113.5, -7074.6, -7072.4)
    z_b1 = -7073.5 - 0.79  # just proud of back glass frame at -7074.205
    # Two bright poster panels along shelter 1 back wall facing north (-Z)
    add_tex_quad_out(sc, (4109.55, gy_s1 + 1.14, z_b1), (4110.85, gy_s1 + 1.14, z_b1), (4110.85, gy_s1 + 1.96, z_b1), (4109.55, gy_s1 + 1.96, z_b1), 0.0, -1.0, ad_tex_1)
    add_tex_quad_out(sc, (4111.65, gy_s1 + 1.14, z_b1), (4112.95, gy_s1 + 1.14, z_b1), (4112.95, gy_s1 + 1.96, z_b1), (4111.65, gy_s1 + 1.96, z_b1), 0.0, -1.0, ad_tex_2)
    # Backing frames for shelter 1 ad panels
    add_wbox(sc, 4109.48, 4110.92, z_b1 - 0.04, z_b1 + 0.02, gy_s1 + 1.08, gy_s1 + 2.02, "ad_panel_blue_de", uv_scale=2.0)
    add_wbox(sc, 4111.58, 4113.02, z_b1 - 0.04, z_b1 + 0.02, gy_s1 + 1.08, gy_s1 + 2.02, "ad_panel_red_de", uv_scale=2.0)
    # Shelter 1 side lightbox end-cap poster facing west/east (double-sided bright yellow KVG panel)
    z_l1 = -7073.5 - 0.61
    add_wbox(sc, 4113.80, 4114.34, z_l1 - 0.14, z_l1 + 0.14, gy_s1 + 1.04, gy_s1 + 1.96, "ad_panel_yellow_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4113.75, gy_s1 + 1.10, z_l1 + 0.11), (4113.75, gy_s1 + 1.10, z_l1 - 0.11), (4113.75, gy_s1 + 1.90, z_l1 - 0.11), (4113.75, gy_s1 + 1.90, z_l1 + 0.11), -1.0, 0.0, ad_tex_3)
    add_tex_quad_out(sc, (4114.39, gy_s1 + 1.10, z_l1 - 0.11), (4114.39, gy_s1 + 1.10, z_l1 + 0.11), (4114.39, gy_s1 + 1.90, z_l1 + 0.11), (4114.39, gy_s1 + 1.90, z_l1 - 0.11), 1.0, 0.0, ad_tex_3)
    # Shelter 2 at (4120.5, -7083.7) yaw=pi: back glass wall faces south (+Z) at z=-7082.995; road/track at z=-7078.5
    _, gy_s2, _ = ground_bounds(sc, 4118.5, 4122.5, -7084.8, -7082.6)
    z_b2 = -7083.7 + 0.79
    add_tex_quad_out(sc, (4120.15, gy_s2 + 1.14, z_b2), (4118.85, gy_s2 + 1.14, z_b2), (4118.85, gy_s2 + 1.96, z_b2), (4120.15, gy_s2 + 1.96, z_b2), 0.0, 1.0, ad_tex_1)
    add_tex_quad_out(sc, (4118.05, gy_s2 + 1.14, z_b2), (4116.75, gy_s2 + 1.14, z_b2), (4116.75, gy_s2 + 1.96, z_b2), (4118.05, gy_s2 + 1.96, z_b2), 0.0, 1.0, ad_tex_2)
    add_wbox(sc, 4118.78, 4120.22, z_b2 - 0.02, z_b2 + 0.04, gy_s2 + 1.08, gy_s2 + 2.02, "ad_panel_blue_de", uv_scale=2.0)
    add_wbox(sc, 4116.68, 4118.12, z_b2 - 0.02, z_b2 + 0.04, gy_s2 + 1.08, gy_s2 + 2.02, "ad_panel_red_de", uv_scale=2.0)
    # Shelter 2 side lightbox end-cap poster (at local +X end = world x=4120.5-2.35=4118.15)
    z_l2 = -7083.7 + 0.61
    add_wbox(sc, 4117.96, 4118.50, z_l2 - 0.14, z_l2 + 0.14, gy_s2 + 1.04, gy_s2 + 1.96, "ad_panel_yellow_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4117.91, gy_s2 + 1.10, z_l2 - 0.11), (4117.91, gy_s2 + 1.10, z_l2 + 0.11), (4117.91, gy_s2 + 1.90, z_l2 + 0.11), (4117.91, gy_s2 + 1.90, z_l2 - 0.11), -1.0, 0.0, ad_tex_3)
    add_tex_quad_out(sc, (4118.55, gy_s2 + 1.10, z_l2 + 0.11), (4118.55, gy_s2 + 1.10, z_l2 - 0.11), (4118.55, gy_s2 + 1.90, z_l2 - 0.11), (4118.55, gy_s2 + 1.90, z_l2 + 0.11), 1.0, 0.0, ad_tex_3)
    # Also brighten the built-in side lightbox panel on shelter front edges with luminous ad plates
    add_wbox(sc, 4109.9, 4110.5, -7073.5 - 0.74, -7073.5 - 0.66, gy_s1 + 1.12, gy_s1 + 1.88, "ad_panel_blue_de", uv_scale=1.8)
    add_wbox(sc, 4119.8, 4120.4, -7083.7 + 0.66, -7083.7 + 0.74, gy_s2 + 1.12, gy_s2 + 1.88, "ad_panel_red_de", uv_scale=1.8)
    # Digital dark-blue KVG departure display boards on posts
    for dx, dz in [(4106.2, -7073.4), (4125.4, -7083.8)]:
        gy_d = sc.ground_y(dx, dz)
        add_wcyl(sc, dx, dz, gy_d - 0.5, gy_d + 2.55, 0.06, "plinth_dark_de", segs=8)
        add_wbox(sc, dx - 0.48, dx + 0.48, dz - 0.12, dz + 0.12, gy_d + 2.15, gy_d + 2.85, "hotel_dark_trim_de", uv_scale=2.0)
        add_wbox(sc, dx - 0.42, dx + 0.42, dz - 0.15, dz + 0.15, gy_d + 2.22, gy_d + 2.78, "hotel_blue_glass_de", uv_scale=2.0)
    # Compact grounded NVV Haltestelle pylons on both platforms (facing the tracks across FES)
    add_compact_nvv_pylon(sc, (4103.0, -7073.5), yaw_deg=-90.0)
    add_compact_nvv_pylon(sc, (4129.0, -7083.7), yaw_deg=90.0)
    add_compact_nvv_pylon(sc, (4128.5, -7073.5), yaw_deg=-90.0)
    add_compact_nvv_pylon(sc, (4103.5, -7083.7), yaw_deg=90.0)
    add_compact_park_bench(sc, (4115.5, -7073.8), yaw_deg=0.0, length=1.8)
    add_compact_park_bench(sc, (4116.5, -7083.3), yaw_deg=0.0, length=1.8)
    # Cycle 5: freestanding StVO H/Z205 signs re-oriented toward FES road & tracks (south side faces north -Z; north side faces south +Z)
    add_safe_stvo_sign(sc, 4102.0, -7070.8, -90.0, "H", 2.2)
    add_safe_stvo_sign(sc, 4129.5, -7086.3, 90.0, "H", 2.2)
    add_safe_stvo_sign(sc, 4136.0, -7069.8, -90.0, "Z205", 2.2)
    add_safe_stvo_sign(sc, 4136.0, -7087.0, 90.0, "Z205", 2.2)

    # Catenary masts along both sides of Friedrich-Ebert-Strasse + overhead contact wires
    masts_n = [(4098.5, -7087.4, 0.0), (4124.0, -7087.4, 0.0), (4139.5, -7087.6, 0.0)]
    masts_s = [(4098.5, -7068.6, math.pi), (4124.0, -7068.6, math.pi), (4139.5, -7068.8, math.pi)]
    tip_n = []
    for mx, mz, yaw in masts_n:
        tip_n.append(add_catenary_mast(sc, mx, mz, yaw_rad=yaw, height=8.4, arm_len=5.8))
    tip_s = []
    for mx, mz, yaw in masts_s:
        tip_s.append(add_catenary_mast(sc, mx, mz, yaw_rad=yaw, height=8.4, arm_len=5.8))
    # Parallel contact wires along both tracks
    for i in range(len(tip_n) - 1):
        add_wire_span(sc, tip_n[i], tip_n[i + 1])
        add_wire_span(sc, tip_s[i], tip_s[i + 1])
    # Longitudinal span over tracks at x~4115 (full corridor contact wire)
    y_wire = 188.72 + 6.8
    add_wire_span(sc, (4098.5, y_wire, -7078.0), (4139.5, y_wire, -7078.5))
    add_wire_span(sc, (4098.5, y_wire, -7080.5), (4139.5, y_wire, -7081.0))

    # Bold wide zebra crosswalk stripes + stop bars at x 4135.4..4140.6 (Cycle 3: wider stripes 0.92m,
    # 9 bars covering full crossing span, higher visibility from corridor view)
    for z_c in (-7069.8, -7072.0, -7074.2, -7076.4, -7078.6, -7080.8, -7083.0, -7085.2, -7087.4):
        c_xz = [(4135.4, z_c - 0.46), (4140.6, z_c - 0.46), (4140.6, z_c + 0.46), (4135.4, z_c + 0.46)]
        y_st = min(sc.ground_y(cx_, cz_) for cx_, cz_ in c_xz) + 0.018
        sc.mesh.add_quad_auto_uv(
            sc.to_local(c_xz[0][0], y_st, c_xz[0][1]), sc.to_local(c_xz[1][0], y_st, c_xz[1][1]),
            sc.to_local(c_xz[2][0], y_st, c_xz[2][1]), sc.to_local(c_xz[3][0], y_st, c_xz[3][1]),
            "RM_CrosswalkStripeDE", uv_scale=2.0, force_up=True,
        )
    # Stop bars before crosswalk (clean wider RM_StopBarDE flush quads)
    for sb_pts in [
        [(4132.4, -7074.6), (4133.2, -7074.6), (4133.2, -7081.8), (4132.4, -7081.8)],
        [(4142.7, -7074.6), (4143.5, -7074.6), (4143.5, -7081.8), (4142.7, -7081.8)],
    ]:
        y_sb = min(sc.ground_y(cx_, cz_) for cx_, cz_ in sb_pts) + 0.018
        sc.mesh.add_quad_auto_uv(
            sc.to_local(sb_pts[0][0], y_sb, sb_pts[0][1]), sc.to_local(sb_pts[1][0], y_sb, sb_pts[1][1]),
            sc.to_local(sb_pts[2][0], y_sb, sb_pts[2][1]), sc.to_local(sb_pts[3][0], y_sb, sb_pts[3][1]),
            "RM_StopBarDE", uv_scale=2.0, force_up=True,
        )
    sc.add_lamp_row([(4085.0, -7070.0), (4145.0, -7070.0), (4158.0, -7086.0), (4212.0, -7086.0)], spacing=30.0, style="de_galv_led", height=8.2)

    # =========================================================================
    # 9. PARKHAUS STADTHALLE (open-deck horizontal concrete parapet slots & ramps)
    # =========================================================================
    gmin_p, p_mean, _ = ground_bounds(sc, 4163.5, 4213.5, -7121.5, -7093.0)
    p_base = gmin_p - 1.8
    p_height = p_mean + 8.6
    # Strictly clear of internal live FSB service aisles (x 4171..4174, z -7114..-7112, z -7102..-7100, x 4205..4207)
    park_wings = [
        (4164.0, 4168.0, -7121.0, -7093.0),   # W wing (shifted +0.5m clear of FSB asphalt edge at 4163.5)
        (4163.5, 4213.5, -7097.5, -7093.0),   # S wing (clear south of inner aisle)
        (4175.5, 4213.5, -7121.5, -7116.5),   # N wing
        (4209.0, 4213.5, -7121.5, -7093.0),   # E wing
    ]
    for wi, (px0, px1, pz0, pz1) in enumerate(park_wings):
        add_wbox(sc, px0, px1, pz0, pz1, p_base, p_height, "parkhaus_conc_de", uv_scale=4.0)
        # Parapet coping
        add_wbox(sc, px0, px1, pz0, pz1, p_height, p_height + 0.55, "plaster_grey_de", uv_scale=3.0)
        # Open-deck horizontal dark slot bands + intermediate concrete spandrel ledges (flush inside wing bounds)
        for deck_y in (p_mean + 2.7, p_mean + 5.4):
            if wi in (0, 3):  # E/W wings: long along Z
                if wi == 0:
                    # W wing outer face is west (px0)
                    add_wbox(sc, px0 - 0.12, px0 + 0.04, pz0 + 1.2, pz1 - 1.2, deck_y, deck_y + 1.35, "parkhaus_dark_de", uv_scale=2.0)
                    n_slots = max(2, int((pz1 - pz0) / 5.5))
                    for k in range(1, n_slots):
                        sz = pz0 + (pz1 - pz0) * k / n_slots
                        add_wbox(sc, px0 - 0.18, px0 + 0.04, sz - 0.40, sz + 0.40, deck_y - 0.1, deck_y + 1.45, "parkhaus_conc_de", uv_scale=2.0)
                else:
                    # E wing outer face is east (px1)
                    add_wbox(sc, px1 - 0.04, px1 + 0.12, pz0 + 1.2, pz1 - 1.2, deck_y, deck_y + 1.35, "parkhaus_dark_de", uv_scale=2.0)
                    n_slots = max(2, int((pz1 - pz0) / 5.5))
                    for k in range(1, n_slots):
                        sz = pz0 + (pz1 - pz0) * k / n_slots
                        add_wbox(sc, px1 - 0.04, px1 + 0.18, sz - 0.40, sz + 0.40, deck_y - 0.1, deck_y + 1.45, "parkhaus_conc_de", uv_scale=2.0)
            elif wi == 1:  # S wing: slots on south face (pz1)
                add_wbox(sc, px0 + 1.2, px1 - 1.2, pz1 - 0.04, pz1 + 0.12, deck_y, deck_y + 1.35, "parkhaus_dark_de", uv_scale=2.0)
                n_slots = max(2, int((px1 - px0) / 5.5))
                for k in range(1, n_slots):
                    sx = px0 + (px1 - px0) * k / n_slots
                    add_wbox(sc, sx - 0.40, sx + 0.40, pz1 - 0.04, pz1 + 0.18, deck_y - 0.1, deck_y + 1.45, "parkhaus_conc_de", uv_scale=2.0)
            elif wi == 2:  # N wing: slots on north face (pz0)
                add_wbox(sc, px0 + 1.2, px1 - 1.2, pz0 - 0.12, pz0 + 0.04, deck_y, deck_y + 1.35, "parkhaus_dark_de", uv_scale=2.0)
                n_slots = max(2, int((px1 - px0) / 5.5))
                for k in range(1, n_slots):
                    sx = px0 + (px1 - px0) * k / n_slots
                    add_wbox(sc, sx - 0.40, sx + 0.40, pz0 - 0.18, pz0 + 0.04, deck_y - 0.1, deck_y + 1.45, "parkhaus_conc_de", uv_scale=2.0)
        # Floor slab ledges horizontally separating deck levels (strictly inside wing footprint)
        for slab_y in (p_mean + 2.45, p_mean + 5.15):
            add_wbox(sc, px0, px1, pz0, pz1, slab_y, slab_y + 0.32, "plaster_grey_de", uv_scale=3.0)
    # Parkhaus entrance sign box (facing west on W wing, clear of asphalt) — Cycle 5: wider bright luminous fascia + trim
    add_wbox(sc, 4163.8, 4164.6, -7096.7, -7093.3, p_mean + 5.2, p_mean + 6.2, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, 4163.6, 4163.9, -7096.5, -7093.5, p_mean + 5.30, p_mean + 6.10, "hotel_dark_trim_de", uv_scale=2.0)
    add_wbox(sc, 4163.52, 4163.84, -7096.7, -7093.3, p_mean + 6.02, p_mean + 6.18, "tactile_yellow_de", uv_scale=2.0)
    add_wbox(sc, 4163.52, 4163.84, -7096.7, -7093.3, p_mean + 5.12, p_mean + 5.28, "tactile_yellow_de", uv_scale=2.0)
    # Cycle 4/5 Parkhaus upgrades: interior stair core, high-contrast deck guardrails, columns, stall stripes & ramp barriers
    # Central stair/lift core inside the asphalt-free inner court (x 4190.1..4194.9, z -7108.6..-7104.7)
    # Top stepped below p_height (no floating crown above roof decks).
    core_gy = sc.ground_y(4192.5, -7106.6)
    add_wbox(sc, 4190.1, 4194.9, -7108.6, -7104.7, p_base, p_height + 0.42, "parkhaus_conc_de", uv_scale=3.0)
    add_wbox(sc, 4189.85, 4195.15, -7108.85, -7104.45, p_height + 0.42, p_height + 0.72, "plaster_grey_de", uv_scale=2.5)
    # Bright hazard-yellow roof beacon crown around stair core top (street + aerial legibility)
    add_wbox(sc, 4189.72, 4195.28, -7108.98, -7104.32, p_height + 0.72, p_height + 0.96, "tactile_yellow_de", uv_scale=2.0)
    add_wbox(sc, 4190.25, 4194.75, -7108.5, -7104.8, p_height + 0.96, p_height + 1.12, "DarkMetalFrameDE", uv_scale=2.0)
    # Glazed stairwell slot + dark entry on south and north faces of core
    add_wbox(sc, 4191.2, 4193.8, -7104.76, -7104.62, core_gy + 0.1, p_height + 0.26, "hotel_blue_glass_de", uv_scale=2.0)
    add_wbox(sc, 4191.2, 4193.8, -7108.68, -7108.54, core_gy + 0.1, p_height + 0.26, "hotel_blue_glass_de", uv_scale=2.0)
    add_wbox(sc, 4190.8, 4194.2, -7104.85, -7104.60, core_gy - 0.15, core_gy + 2.55, "hotel_dark_trim_de", uv_scale=2.0)
    # Cycle 5: dark-framed bright yellow entry portal trim around stair core doors (N & S)
    for zp_p in (-7104.56, -7108.72):
        add_wbox(sc, 4190.72, 4194.28, zp_p - 0.07, zp_p + 0.07, core_gy + 2.55, core_gy + 2.78, "tactile_yellow_de", uv_scale=2.0)
        add_wbox(sc, 4190.72, 4190.86, zp_p - 0.07, zp_p + 0.07, core_gy - 0.10, core_gy + 2.78, "tactile_yellow_de", uv_scale=2.0)
        add_wbox(sc, 4194.14, 4194.28, zp_p - 0.07, zp_p + 0.07, core_gy - 0.10, core_gy + 2.78, "tactile_yellow_de", uv_scale=2.0)
    # Vertical dark floor-band stripes on stair core
    for cy_core in (p_mean + 2.45, p_mean + 5.15, p_height + 0.30):
        add_wbox(sc, 4189.92, 4195.08, -7108.78, -7104.52, cy_core, cy_core + 0.30, "plaster_grey_de", uv_scale=2.5)
    # Open-deck concrete support columns along N & S inner court edges (top raised for positive deck support)
    for cx_col in (4177.6, 4182.2, 4186.8, 4199.2, 4203.6):
        add_wbox(sc, cx_col - 0.28, cx_col + 0.28, -7116.48, -7115.92, p_base, p_height + 0.85, "parkhaus_conc_de", uv_scale=2.5)
        add_wbox(sc, cx_col - 0.28, cx_col + 0.28, -7098.08, -7097.52, p_base, p_height + 0.85, "parkhaus_conc_de", uv_scale=2.5)
    # Cycle 5: high-visibility black & yellow hazard wraps on court-facing sides of columns at street level
    for cx_col in (4177.6, 4182.2, 4186.8, 4199.2, 4203.6):
        gy_col_s = sc.ground_y(cx_col, -7097.80)
        gy_col_n = sc.ground_y(cx_col, -7116.20)
        # South-row columns face court toward north (-Z); north-row columns face court toward south (+Z)
        for gy_c, cz_c, zsgn_c in ((gy_col_s, -7097.80, -1.0), (gy_col_n, -7116.20, 1.0)):
            z_w0 = cz_c + zsgn_c * 0.27
            z_w1 = cz_c + zsgn_c * 0.335
            add_wbox(sc, cx_col - 0.335, cx_col + 0.335, min(z_w0, z_w1), max(z_w0, z_w1), gy_c + 0.25, gy_c + 0.72, "tactile_yellow_de", uv_scale=2.0)
            add_wbox(sc, cx_col - 0.335, cx_col + 0.335, min(z_w0, z_w1), max(z_w0, z_w1), gy_c + 0.95, gy_c + 1.32, "tactile_yellow_de", uv_scale=2.0)
            add_wbox(sc, cx_col - 0.335, cx_col + 0.335, min(z_w0 - zsgn_c * 0.02, z_w1), max(z_w0 + zsgn_c * 0.02, z_w1), gy_c + 0.72, gy_c + 0.95, "parkhaus_dark_de", uv_scale=2.0)
    # Roof parapet guardrails (Cycle 5: dark steel frame with bright safety-yellow top rail) around all 4 wing decks
    for rx0, rx1, rz0, rz1 in [(4176.0, 4202.5, -7116.55, -7116.43), (4176.0, 4202.5, -7097.57, -7097.45)]:
        add_wbox(sc, rx0, rx1, rz0 - 0.01, rz1 + 0.01, p_height + 0.55, p_height + 0.99, "DarkMetalFrameDE", uv_scale=2.0)
        add_wbox(sc, rx0, rx1, rz0 - 0.04, rz1 + 0.04, p_height + 0.99, p_height + 1.14, "tactile_yellow_de", uv_scale=2.0)
        for kp in range(8):
            px_p = rx0 + (rx1 - rx0) * kp / 7.0
            add_wbox(sc, px_p - 0.045, px_p + 0.045, rz0 - 0.04, rz1 + 0.04, p_height + 0.50, p_height + 1.04, "DarkMetalFrameDE", uv_scale=2.0)
    for rz0, rz1, rx_r in [(-7120.0, -7094.5, 4168.13), (-7120.0, -7094.5, 4208.87)]:
        add_wbox(sc, rx_r - 0.06, rx_r + 0.06, rz0, rz1, p_height + 0.55, p_height + 0.99, "DarkMetalFrameDE", uv_scale=2.0)
        add_wbox(sc, rx_r - 0.09, rx_r + 0.09, rz0, rz1, p_height + 0.99, p_height + 1.14, "tactile_yellow_de", uv_scale=2.0)
        for kp in range(7):
            pz_p = rz0 + (rz1 - rz0) * kp / 6.0
            add_wbox(sc, rx_r - 0.10, rx_r + 0.10, pz_p - 0.045, pz_p + 0.045, p_height + 0.50, p_height + 1.04, "DarkMetalFrameDE", uv_scale=2.0)
    # Inner court deck guardrails at both slab levels along N & S wing edges (Cycle 5: dark steel + bright yellow rail & kick bands)
    for deck_top in (p_mean + 2.77, p_mean + 5.47):
        for rz_g in (-7116.62, -7097.38):
            add_wbox(sc, 4177.8, 4202.2, rz_g - 0.055, rz_g + 0.055, deck_top + 0.44, deck_top + 0.60, "tactile_yellow_de", uv_scale=2.0)
            add_wbox(sc, 4177.8, 4202.2, rz_g - 0.05, rz_g + 0.05, deck_top + 0.92, deck_top + 1.06, "tactile_yellow_de", uv_scale=2.0)
            add_wbox(sc, 4177.8, 4202.2, rz_g - 0.045, rz_g + 0.045, deck_top + 0.60, deck_top + 0.92, "DarkMetalFrameDE", uv_scale=2.0)
            add_wbox(sc, 4177.8, 4202.2, rz_g - 0.035, rz_g + 0.035, deck_top, deck_top + 0.44, "DarkMetalFrameDE", uv_scale=2.0)
            for kp in range(7):
                px_p = 4178.2 + 23.6 * kp / 6.0
                add_wbox(sc, px_p - 0.038, px_p + 0.038, rz_g - 0.045, rz_g + 0.045, deck_top - 0.1, deck_top + 1.10, "DarkMetalFrameDE", uv_scale=2.0)
    # Interior court ramp lane edges: high-contrast dark steel barriers with yellow top rail & posts (clear x 4168.2..4169.8 and 4207.6..4208.6)
    for rz_r0, rz_r1 in [(-7111.0, -7103.2), (-7116.2, -7114.2), (-7101.8, -7098.2)]:
        add_wbox(sc, 4207.43, 4207.72, rz_r0, rz_r1, core_gy + 0.15, core_gy + 0.82, "DarkMetalFrameDE", uv_scale=2.0)
        add_wbox(sc, 4207.38, 4207.77, rz_r0 - 0.02, rz_r1 + 0.02, core_gy + 0.82, core_gy + 1.02, "tactile_yellow_de", uv_scale=2.0)
        for k_rp in range(4):
            pz_rp = rz_r0 + (rz_r1 - rz_r0) * k_rp / 3.0
            add_wbox(sc, 4207.38, 4207.77, pz_rp - 0.045, pz_rp + 0.045, core_gy - 0.2, core_gy + 1.06, "DarkMetalFrameDE", uv_scale=2.0)
    # Terrain-conforming bold white painted parking-stall stripe dividers in the inner court (0.20m wide)
    for sx_st in (4176.6, 4179.0, 4181.4, 4183.8, 4186.2, 4188.6, 4196.0, 4198.4, 4200.8, 4203.0):
        z_steps = 4
        z_a, z_b = -7109.6, -7103.8
        for si in range(z_steps):
            za = z_a + (z_b - z_a) * si / z_steps
            zb = z_a + (z_b - z_a) * (si + 1) / z_steps
            ya = sc.ground_y(sx_st, za) + 0.055
            yb = sc.ground_y(sx_st, zb) + 0.055
            add_sloped_roof_quad(sc, (sx_st - 0.105, ya, za), (sx_st + 0.105, ya, za), (sx_st + 0.105, yb, zb), (sx_st - 0.105, yb, zb), "RM_CrosswalkStripeDE", uv_m=2.0)
    # Cross-aisle stop stripes near south & north court exits (terrain-following quads)
    for sx_ca0, sx_ca1 in ((4176.4, 4189.7), (4189.7, 4203.2)):
        ya_ca = sc.ground_y(0.5 * (sx_ca0 + sx_ca1), -7103.72) + 0.055
        add_sloped_roof_quad(sc, (sx_ca0, ya_ca, -7103.95), (sx_ca1, ya_ca, -7103.95), (sx_ca1, ya_ca, -7103.50), (sx_ca0, ya_ca, -7103.50), "RM_CrosswalkStripeDE", uv_m=2.0)
        ya_cb = sc.ground_y(0.5 * (sx_ca0 + sx_ca1), -7109.82) + 0.055
        add_sloped_roof_quad(sc, (sx_ca0, ya_cb, -7109.95), (sx_ca1, ya_cb, -7109.95), (sx_ca1, ya_cb, -7109.55), (sx_ca0, ya_cb, -7109.55), "RM_CrosswalkStripeDE", uv_m=2.0)
    # Bold blue PARKHAUS entrance signs: large west fascia + stair core south & north faces + yellow header strips
    ph_key = sc.mat_bank.make_shop_sign_tex("PARKHAUS", bg_rgb=(14, 62, 148), fg_rgb=(255, 255, 250))
    # West exterior fascia sign (facing -X, readable left=+Z? facing west looking east: left=north(-Z), right=south(+Z))
    add_tex_quad_out(sc, (4163.45, p_mean + 5.36, -7096.55), (4163.45, p_mean + 5.36, -7093.45),
                     (4163.45, p_mean + 6.04, -7093.45), (4163.45, p_mean + 6.04, -7096.55), -1.0, 0.0, ph_key)
    # Stair core south face sign (normal +Z: viewer looks north, left=+X? facing north: left is west(-X), right is east(+X) -> x increasing)
    add_wbox(sc, 4190.8, 4194.2, -7104.52, -7104.34, core_gy + 2.92, core_gy + 3.62, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4190.95, core_gy + 2.99, -7104.32), (4194.05, core_gy + 2.99, -7104.32),
                     (4194.05, core_gy + 3.55, -7104.32), (4190.95, core_gy + 3.55, -7104.32), 0.0, 1.0, ph_key)
    # Stair core north face sign (normal -Z: viewer looks south, left=+X=east? facing south: left is east(+X), right is west(-X) -> x decreasing)
    add_wbox(sc, 4190.8, 4194.2, -7108.96, -7108.78, core_gy + 0.65, core_gy + 1.35, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4194.05, core_gy + 0.72, -7108.98), (4190.95, core_gy + 0.72, -7108.98),
                     (4190.95, core_gy + 1.28, -7108.98), (4194.05, core_gy + 1.28, -7108.98), 0.0, -1.0, ph_key)
    # Bright yellow directional chevron boards on court-facing wing walls ("P1"/"P2" level markers)
    for z_mk, txt_mk in ((-7101.0, "P 1"), (-7112.6, "P 2")):
        pkey_m = sc.mat_bank.make_shop_sign_tex(txt_mk, bg_rgb=(236, 186, 18), fg_rgb=(16, 18, 22))
        add_wbox(sc, 4168.02, 4168.16, z_mk - 0.52, z_mk + 0.52, p_mean + 1.38, p_mean + 1.98, "tactile_yellow_de", uv_scale=2.0)
        add_tex_quad_out(sc, (4168.18, p_mean + 1.42, z_mk - 0.48), (4168.18, p_mean + 1.42, z_mk + 0.48),
                         (4168.18, p_mean + 1.94, z_mk + 0.48), (4168.18, p_mean + 1.94, z_mk - 0.48), 1.0, 0.0, pkey_m)

    # =========================================================================
    # 10. SUNDAY HOTEL KASSEL — Cycle 4 exact U-shaped OSM/LoD2 massing, no orphan walls/balconies
    # =========================================================================
    # Footprint (OSM 25-vertex polygon): tower (north), shoulder + mid wing, SW wing, neck,
    # east wing (open drop-off canopy) & south stub (open porte-cochere around SV camera).
    # NOTE: in world XZ, -Z is NORTH and +Z is SOUTH (so z=-7211 is north, z=-7148 is south toward FES).
    # 10A. TOWER (x 4052..4076, z -7211.6..-7183.4, 14 floors ~48.0 m to eave)
    tower = sc.add_building(
        [(4052.0, -7183.4), (4076.0, -7183.4), (4076.0, -7211.6), (4052.0, -7211.6)],
        floors=14, floor_h=3.05, roof="flat",
        roof_mat="concrete_conc", wall_mat="hotel_cream_de",
        plinth_h=1.35, mask=False, collider=True, name="sunday_hotel_tower",
    )
    tw_base = tower.plinth_top_y
    tw_eave = tower.eave_y
    for fk in ("0", "1", "2", "3"):
        L_t = float(tower.faces[fk]["L"])
        bays_t = 6 if L_t < 26.0 else 7
        emit_face_windows_unique(sc, tower, fk, floors=14, bays=bays_t, frame_mat="WhiteFrameDE",
                                 sill_mat="hotel_dark_trim_de", win_w_max=1.42, win_h_frac=0.56,
                                 emit_sill=False, min_y_bottom=tw_base - 0.2)
        add_cornice_band(sc, tower, fk, tw_eave - 0.55, height=0.30, out_d=0.20, mat_name="hotel_dark_trim_de")
        add_cornice_band(sc, tower, fk, tw_base + 0.25, height=0.40, out_d=0.22, mat_name="hotel_dark_trim_de")
    tower.flush_faces()
    # Blue-grey glass ribbon belts in the inter-floor grooves (between window rows, tower perimeter only)
    for k_band in (2, 5, 8, 11):
        by = tw_base + k_band * 3.05 + 2.56
        add_wbox(sc, 4051.88, 4076.12, -7211.72, -7183.28, by, by + 1.22, "hotel_blue_glass_de", uv_scale=3.0)
        add_wbox(sc, 4051.78, 4076.22, -7211.82, -7183.18, by + 1.22, by + 1.50, "hotel_dark_trim_de", uv_scale=2.5)
    # Vertical ivory corner piers on tower
    for cx_p, cz_p in [(4051.78, -7183.68), (4075.62, -7183.68), (4051.78, -7211.82), (4075.62, -7211.82)]:
        add_wbox(sc, cx_p, cx_p + 0.60, cz_p, cz_p + 0.60, tw_base - 0.9, tw_eave + 0.20, "ivory_stucco_de", uv_scale=2.0)
    # Tower rooftop plant enclosure + rooftop SUNDAY signage
    add_wbox(sc, 4056.5, 4067.5, -7206.5, -7196.5, tw_eave + 0.16, tw_eave + 2.55, "plaster_grey_de", uv_scale=3.0)
    add_wbox(sc, 4068.5, 4073.5, -7203.5, -7194.0, tw_eave + 0.16, tw_eave + 1.85, "parkhaus_conc_de", uv_scale=3.0)
    sunday_key = make_wide_sign_tex(sc, "SUNDAY", bg_rgb=(14, 18, 30), fg_rgb=(255, 226, 100), W=768, H=128)
    hotel_sign_key = make_wide_sign_tex(sc, "SUNDAY HOTEL", bg_rgb=(14, 18, 30), fg_rgb=(255, 228, 112), W=1024, H=160)
    # Roof crown sign facing SOUTH (+Z, toward FES/Palais) on tower parapet
    add_wbox(sc, 4056.8, 4071.2, -7184.15, -7183.55, tw_eave + 0.55, tw_eave + 3.05, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4057.0, tw_eave + 0.72, -7183.50), (4071.0, tw_eave + 0.72, -7183.50),
                     (4071.0, tw_eave + 2.88, -7183.50), (4057.0, tw_eave + 2.88, -7183.50), 0.0, 1.0, sunday_key)
    # Roof crown sign facing EAST (+X, toward Palais / overview)
    add_wbox(sc, 4075.55, 4076.15, -7201.0, -7186.6, tw_eave + 0.55, tw_eave + 3.05, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4076.20, tw_eave + 0.72, -7186.8), (4076.20, tw_eave + 0.72, -7200.8),
                     (4076.20, tw_eave + 2.88, -7200.8), (4076.20, tw_eave + 2.88, -7186.8), 1.0, 0.0, sunday_key)
    # High facade SUNDAY HOTEL fascia on tower SOUTH face (visible from FES corridor & garden)
    y_tw_sign = tw_eave - 7.4
    add_wbox(sc, 4058.0, 4070.0, -7183.62, -7183.35, y_tw_sign - 0.16, y_tw_sign + 2.16, "hotel_dark_trim_de", uv_scale=2.0)
    add_wbox(sc, 4058.1, 4070.1, -7183.56, -7183.38, y_tw_sign + 1.92, y_tw_sign + 2.12, "brass_accent_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4058.2, y_tw_sign, -7183.30), (4069.8, y_tw_sign, -7183.30),
                     (4069.8, y_tw_sign + 2.00, -7183.30), (4058.2, y_tw_sign + 2.00, -7183.30), 0.0, 1.0, hotel_sign_key)
    # East face mid-height SUNDAY HOTEL strip (visible above the lower wings from Palais)
    y_te_sign = tw_base + 8 * 3.05 + 3.2
    add_wbox(sc, 4076.0, 4076.30, -7196.0, -7187.0, y_te_sign - 0.14, y_te_sign + 1.94, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4076.34, y_te_sign, -7187.2), (4076.34, y_te_sign, -7195.8),
                     (4076.34, y_te_sign + 1.80, -7195.8), (4076.34, y_te_sign + 1.80, -7187.2), 1.0, 0.0, hotel_sign_key)
    # Rooftop beacon LED fin on tower NW/N corners (beacon strips, not dark orphan boxes)
    for bx_b in (4052.6, 4074.6):
        add_wbox(sc, bx_b, bx_b + 0.24, -7211.2, -7210.9, tw_eave + 0.55, tw_eave + 2.4, "ad_panel_red_de", uv_scale=2.0)

    # 10B. NORTH SHOULDER WING (x 4031.4..4076.0, z -7183.5..-7179.0, 3 floors)
    shoulder = sc.add_building(
        [(4031.4, -7179.0), (4076.0, -7179.0), (4076.0, -7183.5), (4031.4, -7183.5)],
        floors=3, floor_h=3.15, roof="flat",
        roof_mat="concrete_conc", wall_mat="hotel_cream_de",
        plinth_h=1.2, mask=False, collider=True, name="sunday_hotel_shoulder",
    )
    sh_base = shoulder.plinth_top_y
    sh_eave = shoulder.eave_y
    for fk in ("1", "3"):
        emit_face_windows_unique(sc, shoulder, fk, floors=3, bays=1, frame_mat="WhiteFrameDE",
                                 sill_mat="hotel_dark_trim_de", win_w_max=1.35, win_h_frac=0.54,
                                 emit_sill=True, min_y_bottom_fn=sc.ground_y)
    # north face (z=-7183.5) exposed only west of tower (x 4031.4..4052); emit 4 bays on west half via per-bay ground skip
    emit_face_windows_unique(sc, shoulder, "2", floors=3, bays=9, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.35, win_h_frac=0.54,
                             emit_sill=False, min_y_bottom_fn=sc.ground_y)
    for fk in ("1", "2", "3"):
        add_cornice_band(sc, shoulder, fk, sh_eave - 0.35, height=0.28, out_d=0.18, mat_name="hotel_dark_trim_de")
        add_cornice_band(sc, shoulder, fk, sh_base + 0.2, height=0.30, out_d=0.16, mat_name="hotel_dark_trim_de")
    shoulder.flush_faces()
    # Roof parapet + mechanical units on shoulder
    add_wbox(sc, 4034.0, 4044.0, -7182.2, -7180.3, sh_eave + 0.16, sh_eave + 1.45, "plaster_grey_de", uv_scale=3.0)

    # 10C. MID WING (x 4027.6..4076.1, z -7179.4..-7169.8, 8 floors)
    mid_wing = sc.add_building(
        [(4027.6, -7169.8), (4076.1, -7169.8), (4076.1, -7179.4), (4027.6, -7179.4)],
        floors=8, floor_h=3.15, roof="flat",
        roof_mat="concrete_conc", wall_mat="hotel_cream_de",
        plinth_h=0.8, mask=False, collider=True, name="sunday_hotel_midwing",
    )
    mw_base = mid_wing.plinth_top_y
    mw_eave = mid_wing.eave_y
    emit_face_windows_unique(sc, mid_wing, "0", floors=8, bays=12, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.42, win_h_frac=0.56,
                             emit_sill=False, min_y_bottom_fn=sc.ground_y)
    emit_face_windows_unique(sc, mid_wing, "1", floors=8, bays=2, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.35, win_h_frac=0.54,
                             emit_sill=True, min_y_bottom_fn=sc.ground_y)
    emit_face_windows_unique(sc, mid_wing, "3", floors=8, bays=2, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.35, win_h_frac=0.54,
                             emit_sill=True, min_y_bottom_fn=sc.ground_y)
    for fk in ("0", "1", "3"):
        add_cornice_band(sc, mid_wing, fk, mw_eave - 0.45, height=0.32, out_d=0.20, mat_name="hotel_dark_trim_de")
        add_cornice_band(sc, mid_wing, fk, mw_base + 3.05, height=0.22, out_d=0.14, mat_name="hotel_dark_trim_de")
    mid_wing.flush_faces()
    # Glass ribbon bands on mid wing east/south/west at floors 3 & 6 grooves
    for k_mb in (3, 6):
        bym = mw_base + k_mb * 3.15 + 2.62
        add_wbox(sc, 4027.50, 4076.20, -7179.48, -7179.12, bym, bym + 1.18, "hotel_blue_glass_de", uv_scale=3.0)  # N only small
        add_wbox(sc, 4027.50, 4027.88, -7179.35, -7169.85, bym, bym + 1.18, "hotel_blue_glass_de", uv_scale=3.0)  # W
        add_wbox(sc, 4075.82, 4076.20, -7179.35, -7169.85, bym, bym + 1.18, "hotel_blue_glass_de", uv_scale=3.0)  # E
        add_wbox(sc, 4027.5, 4027.9, -7179.4, -7169.8, bym + 1.18, bym + 1.44, "hotel_dark_trim_de", uv_scale=2.5)
        add_wbox(sc, 4075.8, 4076.2, -7179.4, -7169.8, bym + 1.18, bym + 1.44, "hotel_dark_trim_de", uv_scale=2.5)
    # SUNDAY HOTEL sign on mid-wing south face east portion (clear of SW wing roof x<4066.4)
    y_mw_sign = mw_base + 5 * 3.15 + 3.0
    add_wbox(sc, 4066.6, 4075.9, -7169.84, -7169.62, y_mw_sign - 0.14, y_mw_sign + 1.98, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4066.8, y_mw_sign, -7169.58), (4075.7, y_mw_sign, -7169.58),
                     (4075.7, y_mw_sign + 1.84, -7169.58), (4066.8, y_mw_sign + 1.84, -7169.58), 0.0, 1.0, hotel_sign_key)
    # Cycle 5: large high-contrast SUNDAY HOTEL street-level facade fascia (centred in sv_commons_01 view under east canopy)
    hotel_tall_key = make_wide_sign_tex(sc, "SUNDAY HOTEL", bg_rgb=(8, 14, 28), fg_rgb=(255, 236, 118), W=1024, H=320, border_w=7)
    add_wbox(sc, 4066.35, 4075.98, -7169.78, -7169.40, 195.58, 199.24, "hotel_dark_trim_de", uv_scale=2.0)
    add_wbox(sc, 4066.38, 4075.95, -7169.78, -7169.36, 195.50, 195.68, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4066.38, 4075.95, -7169.78, -7169.36, 199.14, 199.32, "brass_accent_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4066.55, 195.98, -7169.34), (4075.82, 195.98, -7169.34),
                     (4075.82, 198.86, -7169.34), (4066.55, 198.86, -7169.34), 0.0, 1.0, hotel_tall_key)
    # Subtle warm LED cove strip below fascia band
    add_wbox(sc, 4066.6, 4075.8, -7169.72, -7169.46, 195.40, 195.50, "ad_panel_yellow_de", uv_scale=2.0)
    # Rooftop mechanical plant on mid wing
    add_wbox(sc, 4035.0, 4049.0, -7177.5, -7172.4, mw_eave + 0.16, mw_eave + 1.95, "plaster_grey_de", uv_scale=3.0)
    add_wbox(sc, 4058.0, 4068.0, -7177.0, -7173.0, mw_eave + 0.16, mw_eave + 1.55, "parkhaus_conc_de", uv_scale=3.0)

    # 10D. SOUTH-WEST WING (x 4027.6..4066.1, z -7169.9..-7162.0, 7 floors)
    sw_wing = sc.add_building(
        [(4027.6, -7162.0), (4066.1, -7162.0), (4066.1, -7169.9), (4027.6, -7169.9)],
        floors=7, floor_h=3.15, roof="flat",
        roof_mat="concrete_conc", wall_mat="hotel_cream_de",
        plinth_h=0.8, mask=False, collider=True, name="sunday_hotel_swwing",
    )
    sw_base = sw_wing.plinth_top_y
    sw_eave = sw_wing.eave_y
    # South face (z=-7162.0): bays 9; East face (x=4066.1): 2 bays; West face: 2 bays; North side hidden inside mid wing (overlap)
    emit_face_windows_unique(sc, sw_wing, "0", floors=7, bays=9, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.42, win_h_frac=0.56,
                             emit_sill=False, min_y_bottom_fn=lambda wx, wz: sc.ground_y(wx, wz) + 3.30)
    emit_face_windows_unique(sc, sw_wing, "1", floors=7, bays=2, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.35, win_h_frac=0.54,
                             emit_sill=True, min_y_bottom_fn=sc.ground_y)
    emit_face_windows_unique(sc, sw_wing, "3", floors=7, bays=2, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.35, win_h_frac=0.54,
                             emit_sill=True, min_y_bottom_fn=sc.ground_y)
    for fk in ("0", "1", "3"):
        add_cornice_band(sc, sw_wing, fk, sw_eave - 0.45, height=0.30, out_d=0.20, mat_name="hotel_dark_trim_de")
        add_cornice_band(sc, sw_wing, fk, sw_base + 3.15 - 0.15, height=0.20, out_d=0.14, mat_name="hotel_dark_trim_de")
    sw_wing.flush_faces()
    # Ground-floor glazed lobby strip on SW wing south face west exposed half (x 4038.0..4049.0, clear of neck)
    sw_gy_l = sc.ground_y(4043.5, -7162.0)
    add_wbox(sc, 4038.0, 4049.0, -7162.14, -7161.86, sw_gy_l - 0.3, sw_gy_l + 3.15, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, 4038.3, 4048.7, -7162.22, -7161.94, sw_gy_l + 0.15, sw_gy_l + 2.90, "glass_atrium_de", uv_scale=2.0)
    add_wbox(sc, 4037.4, 4049.6, -7162.2, -7159.9, sw_gy_l + 3.18, sw_gy_l + 3.56, "hotel_dark_trim_de", uv_scale=2.0)
    add_wbox(sc, 4037.6, 4049.4, -7162.05, -7160.05, sw_gy_l + 3.06, sw_gy_l + 3.20, "hotel_blue_glass_de", uv_scale=2.0)
    for px_c in (4038.4, 4048.6):
        add_wcyl(sc, px_c, -7160.15, sw_gy_l - 0.8, sw_gy_l + 3.18, 0.13, "hotel_dark_trim_de", segs=8)
    # SW wing rooftop plant
    add_wbox(sc, 4033.0, 4046.0, -7167.4, -7164.4, sw_eave + 0.16, sw_eave + 1.75, "plaster_grey_de", uv_scale=3.0)

    # 10E. SOUTH NECK (x 4051.1..4063.0, z -7162.2..-7157.2, 6 floors) — south face hosts glazed entrance lobby
    neck = sc.add_building(
        [(4051.1, -7157.2), (4063.0, -7157.2), (4063.0, -7162.2), (4051.1, -7162.2)],
        floors=6, floor_h=3.15, roof="flat",
        roof_mat="concrete_conc", wall_mat="hotel_cream_de",
        plinth_h=0.8, mask=False, collider=True, name="sunday_hotel_neck",
    )
    nk_base = neck.plinth_top_y
    nk_eave = neck.eave_y
    for fk in ("1", "3"):
        emit_face_windows_unique(sc, neck, fk, floors=6, bays=2, frame_mat="WhiteFrameDE",
                                 sill_mat="hotel_dark_trim_de", win_w_max=1.30, win_h_frac=0.54,
                                 emit_sill=True, min_y_bottom_fn=sc.ground_y)
    # South face (face 0): emit upper-floor windows (floors 2-5) above glazed lobby & illuminated fascia
    emit_face_windows_unique(sc, neck, "0", floors=6, bays=2, frame_mat="WhiteFrameDE",
                             sill_mat="hotel_dark_trim_de", win_w_max=1.30, win_h_frac=0.54,
                             emit_sill=True, min_y_bottom=nk_base + 7.0)
    for fk in ("0", "1", "3"):
        add_cornice_band(sc, neck, fk, nk_eave - 0.45, height=0.28, out_d=0.18, mat_name="hotel_dark_trim_de")
        if fk != "0":
            add_cornice_band(sc, neck, fk, nk_base + 3.15 - 0.15, height=0.20, out_d=0.14, mat_name="hotel_dark_trim_de")
        add_cornice_band(sc, neck, fk, nk_base + 5 * 3.15 - 0.15, height=0.20, out_d=0.14, mat_name="hotel_dark_trim_de")
    neck.flush_faces()
    # Neck south face glazed entrance lobby + bright illuminated SUNDAY HOTEL fascia (faces +Z toward camera/FES; proud of wall plane z=-7157.2)
    nk_gy = sc.ground_y(4057.0, -7157.2)
    add_wbox(sc, 4052.0, 4062.3, -7157.24, -7156.96, nk_gy - 0.25, nk_gy + 2.96, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, 4052.3, 4062.0, -7157.28, -7157.04, nk_gy + 0.20, nk_gy + 2.72, "glass_atrium_de", uv_scale=2.0)
    # Vertical bronze mullions on lobby glazing
    for mx_l in (4054.5, 4057.0, 4059.5):
        add_wbox(sc, mx_l - 0.08, mx_l + 0.08, -7157.12, -7156.92, nk_gy + 0.15, nk_gy + 2.78, "palais_dark_stone_de", uv_scale=2.0)
    # Cycle 5: lowered & brightened gold-trimmed hotel fascia (fully visible in sv_commons_01 left-centre)
    add_wbox(sc, 4051.4, 4062.9, -7157.30, -7156.80, nk_gy + 2.86, nk_gy + 4.76, "hotel_dark_trim_de", uv_scale=2.0)
    add_wbox(sc, 4051.5, 4062.8, -7157.25, -7156.76, nk_gy + 4.62, nk_gy + 4.88, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4051.5, 4062.8, -7157.25, -7156.76, nk_gy + 2.76, nk_gy + 3.00, "brass_accent_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4051.75, nk_gy + 3.04, -7156.75), (4062.55, nk_gy + 3.04, -7156.75),
                     (4062.55, nk_gy + 4.58, -7156.75), (4051.75, nk_gy + 4.58, -7156.75), 0.0, 1.0, hotel_sign_key)
    # Warm under-fascia lobby canopy light strip
    add_wbox(sc, 4052.2, 4062.1, -7156.98, -7156.62, nk_gy + 2.66, nk_gy + 2.78, "ad_panel_yellow_de", uv_scale=2.0)
    # Upper-neck small gold SUNDAY accent blade facing south in the groove between floors 3 & 4
    y_nk_b = nk_base + 12.00
    add_wbox(sc, 4054.0, 4060.0, -7157.24, -7156.94, y_nk_b - 0.06, y_nk_b + 1.22, "hotel_dark_trim_de", uv_scale=2.0)
    add_tex_quad_out(sc, (4054.15, y_nk_b + 0.04, -7156.90), (4059.85, y_nk_b + 0.04, -7156.90),
                     (4059.85, y_nk_b + 1.04, -7156.90), (4054.15, y_nk_b + 1.04, -7156.90), 0.0, 1.0, sunday_key)

    # 10F. OPEN PORTE-COCHERE CANOPY (replaces solid neck tip z -7157.2..-7150.5; keeps SV camera view open to Palais)
    # Pale concrete/plaster canopy roof tied to neck south wall, with grounded bronze corner columns
    can_y_bot, can_y_top = 197.45, 198.05
    add_wbox(sc, 4051.3, 4063.1, -7157.25, -7150.45, can_y_bot, can_y_top, "hotel_cream_de", uv_scale=3.0)
    # Cycle 5: light ivory soffit (was dark trim -> lifts entire sv_commons_01 foreground) + warm recessed LED cove strips
    add_wbox(sc, 4051.20, 4063.20, -7157.30, -7150.35, can_y_bot - 0.22, can_y_bot + 0.04, "ivory_stucco_de", uv_scale=2.5)
    for lx_c in (-7155.6, -7154.1, -7152.6):
        add_wbox(sc, 4052.6, 4061.8, lx_c - 0.14, lx_c + 0.14, can_y_bot - 0.265, can_y_bot - 0.16, "ad_panel_yellow_de", uv_scale=2.0)
    add_wbox(sc, 4051.20, 4063.20, -7157.30, -7150.35, can_y_top - 0.02, can_y_top + 0.22, "palais_dark_stone_de", uv_scale=2.5)
    # Perimeter fascia light strip (under-canopy warm light band) on south edge
    add_wbox(sc, 4051.6, 4062.8, -7150.47, -7150.36, can_y_top + 0.14, can_y_top + 0.38, "brass_accent_de", uv_scale=2.0)
    for col_x, col_z in [(4051.75, -7150.85), (4062.65, -7150.85), (4051.75, -7154.4), (4051.75, -7157.0)]:
        c_gy = sc.ground_y(col_x, col_z)
        add_wbox(sc, col_x - 0.16, col_x + 0.16, col_z - 0.16, col_z + 0.16, c_gy - 1.2, can_y_bot - 0.18, "hotel_dark_trim_de", uv_scale=2.0)
        add_wbox(sc, col_x - 0.28, col_x + 0.28, col_z - 0.28, col_z + 0.28, c_gy - 1.2, c_gy + 0.45, "palais_dark_stone_de", uv_scale=2.0)
    # Drop-off planters flanking the entrance forecourt (clear of camera ray)
    for bx_p, bz_p in [(4053.4, -7151.3), (4060.9, -7151.3), (4055.6, -7154.9)]:
        furniture_de.add_hex_concrete_planter(sc, (bx_p, bz_p), radius=0.62, with_shrub=True, seed=22)

    # 10G. EAST WING OPEN CANOPY (replaces solid 4-storey east wing; DOP shows pale low roof in courtyard)
    # Low flat-roof drop-off wing x 4062.8..4076.5, z -7154.0..-7150.5 with slim grounded columns & open sightlines
    ecan_y0, ecan_y1 = 197.20, 197.85
    add_wbox(sc, 4062.8, 4076.6, -7154.05, -7150.45, ecan_y0, ecan_y1, "hotel_cream_de", uv_scale=3.0)
    # Cycle 5: bright ivory soffit (was dark trim) + recessed warm LED strips + bright cream fascia
    add_wbox(sc, 4062.7, 4076.7, -7154.15, -7150.35, ecan_y0 - 0.22, ecan_y0 + 0.03, "ivory_stucco_de", uv_scale=2.5)
    for lz_e, lx_e0, lx_e1 in ((-7153.30, 4064.2, 4075.2), (-7151.20, 4064.2, 4075.2)):
        add_wbox(sc, lx_e0, lx_e1, lz_e - 0.13, lz_e + 0.13, ecan_y0 - 0.265, ecan_y0 - 0.16, "ad_panel_yellow_de", uv_scale=2.0)
    add_wbox(sc, 4062.7, 4076.7, -7154.15, -7150.35, ecan_y1 - 0.02, ecan_y1 + 0.20, "palais_dark_stone_de", uv_scale=2.5)
    # Roof planter/parapet lip around east canopy edge (reads as low roof in aerial/overview)
    add_wbox(sc, 4063.2, 4076.2, -7153.6, -7150.9, ecan_y1 + 0.20, ecan_y1 + 0.46, "plaza_dark_granite_de", uv_scale=3.0)
    for col_x, col_z in [(4066.4, -7150.85), (4071.2, -7150.85), (4076.0, -7150.85),
                         (4071.2, -7153.75), (4076.0, -7153.75), (4066.2, -7153.75)]:
        c_gy = sc.ground_y(col_x, col_z)
        add_wbox(sc, col_x - 0.14, col_x + 0.14, col_z - 0.14, col_z + 0.14, c_gy - 1.1, ecan_y0 - 0.18, "hotel_dark_trim_de", uv_scale=2.0)

    # 10I. Cycle 5 SUNDAY HOTEL FORECOURT TERRACE: terrazzo aprons, stone balustrade & vertical SUNDAY blade sign
    # Terrain-conforming stone forecourt paving between porte-cochere, east canopy & Palais west wing
    add_graded_surface(sc, 4051.3, 4076.2, -7157.1, -7147.8, "plaza_granite_de", lift=0.16, nx=3, nz=3, skirt=1.7, uv_m=3.0)
    # Low warm-ivory stone terrace balustrade along hotel drop-off edge (z=-7152.15, x 4051.8..4062.75)
    balu_xs = [4051.8, 4053.46, 4055.02, 4056.58, 4058.14, 4059.70, 4061.26, 4062.75]
    balu_gy = {}
    for bi_x in balu_xs:
        gy_b = sc.ground_y(bi_x, -7152.15)
        balu_gy[bi_x] = gy_b
        # Buried granite base plinth + ivory stone pier + pale cap
        add_wbox(sc, bi_x - 0.21, bi_x + 0.21, -7152.36, -7151.94, gy_b - 0.75, gy_b + 0.32, "plaza_granite_de", uv_scale=2.0)
        add_wbox(sc, bi_x - 0.15, bi_x + 0.15, -7152.30, -7152.00, gy_b - 0.75, gy_b + 1.08, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, bi_x - 0.20, bi_x + 0.20, -7152.34, -7151.96, gy_b + 1.08, gy_b + 1.19, "ivory_stucco_de", uv_scale=2.0)
        if bi_x in (balu_xs[0], balu_xs[3], balu_xs[4], balu_xs[-1]):
            add_wcyl(sc, bi_x, -7152.15, gy_b + 1.19, gy_b + 1.42, 0.115, "brass_accent_de", segs=6, cap_top=True)
    for k_b in range(len(balu_xs) - 1):
        xa_b, xb_b = balu_xs[k_b], balu_xs[k_b + 1]
        gy_a, gy_b = balu_gy[xa_b], balu_gy[xb_b]
        gy_hi = max(gy_a, gy_b)
        gy_mid = 0.5 * (gy_a + gy_b)
        # Top & bottom stone rails overlapping piers
        add_wbox(sc, xa_b + 0.04, xb_b - 0.04, -7152.24, -7152.06, gy_hi + 0.96, gy_hi + 1.10, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, xa_b + 0.04, xb_b - 0.04, -7152.21, -7152.09, gy_mid + 0.20, gy_mid + 0.33, "ivory_stucco_de", uv_scale=2.0)
        # Three turned ivory balusters per bay (grounded in buried rail base)
        for fb in (0.25, 0.50, 0.75):
            xv_b = xa_b + (xb_b - xa_b) * fb
            add_wbox(sc, xv_b - 0.048, xv_b + 0.048, -7152.20, -7152.10, gy_mid - 0.60, gy_mid + 0.99, "ivory_stucco_de", uv_scale=2.0)
    # Vertical gold-on-navy SUNDAY blade sign projecting from east canopy west edge (centre-right of sv_commons_01)
    sunday_vert_key = make_vertical_sign_tex(sc, "SUNDAY", bg_rgb=(8, 14, 28), fg_rgb=(255, 236, 118), W=160, H=800, border_w=5)
    # Cantilever bracket tied into canopy soffit/edge + tall hanging blade frame + brass caps + twin hanger straps
    add_wbox(sc, 4062.62, 4063.28, -7153.86, -7152.64, 196.82, 197.12, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, 4062.92, 4063.16, -7153.62, -7152.84, 193.46, 196.74, "hotel_dark_trim_de", uv_scale=2.0)
    for hz_bl in (-7153.48, -7153.02):
        add_wbox(sc, 4062.96, 4063.12, hz_bl - 0.05, hz_bl + 0.05, 196.55, 197.06, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, 4062.90, 4063.18, -7153.64, -7152.82, 193.32, 193.48, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4062.90, 4063.18, -7153.64, -7152.82, 196.72, 196.88, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, 4062.95, 4063.13, -7153.52, -7152.94, 193.20, 193.34, "ad_panel_yellow_de", uv_scale=2.0)
    # West face (-X, viewer left=north z_min -> right=south z_max) & East face (+X, left=south -> right=north)
    add_tex_quad_out(sc, (4062.91, 193.52, -7153.59), (4062.91, 193.52, -7152.87),
                     (4062.91, 196.70, -7152.87), (4062.91, 196.70, -7153.59), -1.0, 0.0, sunday_vert_key)
    add_tex_quad_out(sc, (4063.17, 193.52, -7152.87), (4063.17, 193.52, -7153.59),
                     (4063.17, 196.70, -7153.59), (4063.17, 196.70, -7152.87), 1.0, 0.0, sunday_vert_key)
    # Low glazed hotel shopfront / bar pavilion tucked under the east canopy (facing south toward the forecourt)
    ep_gy = sc.ground_y(4070.0, -7152.0)
    add_wbox(sc, 4066.5, 4075.8, -7153.45, -7152.55, ep_gy - 0.3, ep_gy + 2.95, "hotel_cream_de", uv_scale=2.5)
    add_wbox(sc, 4066.9, 4075.4, -7152.60, -7152.48, ep_gy + 0.25, ep_gy + 2.55, "glass_atrium_de", uv_scale=2.0)
    for mx_e in (4069.0, 4071.2, 4073.4):
        add_wbox(sc, mx_e - 0.07, mx_e + 0.07, -7152.64, -7152.46, ep_gy + 0.18, ep_gy + 2.60, "DarkMetalFrameDE", uv_scale=2.0)

    # 10H. LOW GLASS CONSERVATORY ANNEX (woXI x 4043.4..4050.8, z -7162.2..-7157.4, h~4.3 m)
    axi_x0, axi_x1, axi_z0, axi_z1 = 4043.4, 4050.8, -7162.2, -7157.4
    axi_gmin, axi_gmean, _ = ground_bounds(sc, axi_x0, axi_x1, axi_z0, axi_z1)
    axi_floor = axi_gmean + 0.35
    axi_roof = axi_gmean + 4.05
    add_wbox(sc, axi_x0 - 0.12, axi_x1 + 0.12, axi_z0 - 0.12, axi_z1 + 0.12, axi_gmin - 1.5, axi_floor, "hotel_dark_trim_de", uv_scale=2.5)
    add_wbox(sc, axi_x0, axi_x1, axi_z0, axi_z1, axi_floor, axi_roof, "glass_atrium_de", uv_scale=2.5)
    # Dark mullions on conservatory corners & faces
    for mx_a in (axi_x0, 0.5 * (axi_x0 + axi_x1), axi_x1):
        for mz_a in (axi_z0, axi_z1):
            add_wbox(sc, mx_a - 0.10, mx_a + 0.10, mz_a - 0.10, mz_a + 0.10, axi_floor - 0.1, axi_roof + 0.15, "DarkMetalFrameDE", uv_scale=2.0)
    for mz_a in (axi_z0, axi_z1):
        add_wbox(sc, axi_x0 - 0.06, axi_x1 + 0.06, mz_a - 0.07, mz_a + 0.07, axi_roof - 0.22, axi_roof + 0.10, "DarkMetalFrameDE", uv_scale=2.0)
    add_wbox(sc, axi_x0 - 0.28, axi_x1 + 0.28, axi_z0 - 0.28, axi_z1 + 0.28, axi_roof, axi_roof + 0.36, "hotel_cream_de", uv_scale=2.5)
    add_wbox(sc, axi_x0 - 0.34, axi_x1 + 0.34, axi_z0 - 0.34, axi_z1 + 0.34, axi_roof + 0.36, axi_roof + 0.56, "palais_trim_de", uv_scale=2.0)
    # Conservatory collision box
    sc.register_collision_box(
        box_id="sunday_hotel_conservatory_coll", kind="building",
        cx=0.5 * (axi_x0 + axi_x1), cz=0.5 * (axi_z0 + axi_z1),
        length=(axi_z1 - axi_z0), width=(axi_x1 - axi_x0), yaw_deg=0.0,
        base_y=axi_gmin - 1.5, height=(axi_roof + 0.56 - (axi_gmin - 1.5)),
        footprint_xz=[(axi_x0, axi_z1), (axi_x1, axi_z1), (axi_x1, axi_z0), (axi_x0, axi_z0)],
    )


def add_rose_window(sc, face, wx, wz, y_c, radius=1.35, mat_stone="church_dark_stone_de", mat_trim="palais_trim_de", mat_glass="glass_atrium_de", off_base=0.0):
    """Cycle 5: true radial Gothic rose window relief (16-gon stone ring, pale outer hood, 12 tracery spokes,
    recessed glass disc & gilded central boss) facing outward along `face` ('N','S','E','W')."""
    if face == "N":
        nx_o, nz_o = 0.0, -1.0
        tx_o, tz_o = 1.0, 0.0
    elif face == "S":
        nx_o, nz_o = 0.0, 1.0
        tx_o, tz_o = -1.0, 0.0
    elif face == "W":
        nx_o, nz_o = -1.0, 0.0
        tx_o, tz_o = 0.0, 1.0
    else:
        nx_o, nz_o = 1.0, 0.0
        tx_o, tz_o = 0.0, -1.0

    def pt(u, v, off):
        return (wx + tx_o * u + nx_o * (off_base + off), y_c + v, wz + tz_o * u + nz_o * (off_base + off))

    n_seg = 16
    r_glass = radius * 0.90
    r_ring_in = radius * 0.90
    r_ring_out = radius * 1.10
    r_hood_out = radius * 1.26
    off_g = 0.0
    off_st = 0.035
    off_rib = 0.06
    # Glass disc fan (recessed plane)
    for k in range(n_seg):
        a0 = 2.0 * math.pi * k / n_seg
        a1 = 2.0 * math.pi * (k + 1) / n_seg
        add_tri_out(sc, pt(0.0, 0.0, off_g),
                    pt(math.cos(a0) * r_glass, math.sin(a0) * r_glass, off_g),
                    pt(math.cos(a1) * r_glass, math.sin(a1) * r_glass, off_g),
                    nx_o, nz_o, mat_glass)
        # Outer dark stone tracery ring
        add_quad_out(sc, pt(math.cos(a0) * r_ring_in, math.sin(a0) * r_ring_in, off_st),
                     pt(math.cos(a1) * r_ring_in, math.sin(a1) * r_ring_in, off_st),
                     pt(math.cos(a1) * r_ring_out, math.sin(a1) * r_ring_out, off_st),
                     pt(math.cos(a0) * r_ring_out, math.sin(a0) * r_ring_out, off_st),
                     nx_o, nz_o, mat_stone, uv_scale=2.0)
        # Pale projecting stone hood molding
        add_quad_out(sc, pt(math.cos(a0) * r_ring_out, math.sin(a0) * r_ring_out, off_st * 0.7),
                     pt(math.cos(a1) * r_ring_out, math.sin(a1) * r_ring_out, off_st * 0.7),
                     pt(math.cos(a1) * r_hood_out, math.sin(a1) * r_hood_out, off_st * 0.7),
                     pt(math.cos(a0) * r_hood_out, math.sin(a0) * r_hood_out, off_st * 0.7),
                     nx_o, nz_o, mat_trim, uv_scale=2.0)
    # 12 radial stone tracery spokes (r 0.20..0.95 R)
    n_sp = 12
    sp_hw = radius * 0.055
    for k in range(n_sp):
        a = 2.0 * math.pi * k / n_sp + math.pi / n_sp
        ca, sa = math.cos(a), math.sin(a)
        r0, r1 = radius * 0.20, radius * 0.93
        add_quad_out(sc, pt(ca * r0 - sa * sp_hw, sa * r0 + ca * sp_hw, off_rib),
                     pt(ca * r0 + sa * sp_hw, sa * r0 - ca * sp_hw, off_rib),
                     pt(ca * r1 + sa * sp_hw, sa * r1 - ca * sp_hw, off_rib),
                     pt(ca * r1 - sa * sp_hw, sa * r1 + ca * sp_hw, off_rib),
                     nx_o, nz_o, mat_stone, uv_scale=2.0)
    # Inner pale hub ring + gilded brass boss
    r_h0, r_h1 = radius * 0.17, radius * 0.28
    for k in range(n_sp):
        a0 = 2.0 * math.pi * k / n_sp + math.pi / n_sp
        a1 = 2.0 * math.pi * (k + 1) / n_sp + math.pi / n_sp
        add_quad_out(sc, pt(math.cos(a0) * r_h0, math.sin(a0) * r_h0, off_rib + 0.025),
                     pt(math.cos(a1) * r_h0, math.sin(a1) * r_h0, off_rib + 0.025),
                     pt(math.cos(a1) * r_h1, math.sin(a1) * r_h1, off_rib + 0.025),
                     pt(math.cos(a0) * r_h1, math.sin(a0) * r_h1, off_rib + 0.025),
                     nx_o, nz_o, mat_trim, uv_scale=2.0)
        add_tri_out(sc, pt(0.0, 0.0, off_rib + 0.05),
                    pt(math.cos(a0) * r_h0, math.sin(a0) * r_h0, off_rib + 0.05),
                    pt(math.cos(a1) * r_h0, math.sin(a1) * r_h0, off_rib + 0.05),
                    nx_o, nz_o, "brass_accent_de")


def build_rosenkranzkirche_hero(sc):
    """Bespoke Rosenkranzkirche (h=35.9m) + nave, buttresses, transept, apse, tall east bell tower, louvres, rose window & pinnacles."""
    ensure_mats(sc)
    gmin, gmean, _ = ground_bounds(sc, 4252.0, 4294.0, -7118.0, -7095.0)
    base_y = gmin - 1.8
    # Nave body
    add_wbox(sc, 4254.5, 4293.0, -7115.5, -7097.5, base_y, gmean + 15.6, "church_sandstone_de", uv_scale=4.0)
    # Pitched slate gable roof on nave
    n_y_eave = gmean + 15.6
    n_y_ridge = n_y_eave + 4.6
    add_sloped_roof_quad(sc, (4254.5, n_y_eave, -7115.8), (4293.0, n_y_eave, -7115.8), (4293.0, n_y_ridge, -7106.5), (4254.5, n_y_ridge, -7106.5), "church_roof_slate_de")
    add_sloped_roof_quad(sc, (4293.0, n_y_eave, -7097.2), (4254.5, n_y_eave, -7097.2), (4254.5, n_y_ridge, -7106.5), (4293.0, n_y_ridge, -7106.5), "church_roof_slate_de")
    # Nave gable triangles
    add_wtri(sc, (4254.5, n_y_eave, -7106.5), (4254.5, n_y_ridge, -7106.5), (4254.5, n_y_eave, -7097.5), "church_sandstone_de")
    add_wtri(sc, (4254.5, n_y_eave, -7106.5), (4254.5, n_y_eave, -7115.5), (4254.5, n_y_ridge, -7106.5), "church_sandstone_de")
    # Rusticated stone base band & cornice
    add_wbox(sc, 4254.1, 4293.4, -7115.9, -7097.1, gmean - 0.2, gmean + 1.6, "church_dark_stone_de", uv_scale=3.0)
    add_wbox(sc, 4254.1, 4293.4, -7115.9, -7097.1, gmean + 14.8, gmean + 15.6, "palais_trim_de", uv_scale=3.0)

    # Steep Gothic buttresses along north & south walls
    for bx in (4258.0, 4264.0, 4270.0, 4276.0, 4282.0, 4288.0):
        # North buttress (z -7097.5 -> -7095.6)
        add_wbox(sc, bx - 0.48, bx + 0.48, -7096.0, -7097.5, base_y, gmean + 12.6, "church_dark_stone_de", uv_scale=2.5)
        add_wbox(sc, bx - 0.32, bx + 0.32, -7095.2, -7097.5, base_y, gmean + 8.8, "church_sandstone_de", uv_scale=2.5)
        # Pinnacle cap on north buttress
        add_wbox(sc, bx - 0.36, bx + 0.36, -7096.0, -7097.2, gmean + 12.6, gmean + 13.8, "palais_trim_de", uv_scale=2.0)
        add_wtri(sc, (bx - 0.36, gmean + 13.8, -7095.5), (bx + 0.36, gmean + 13.8, -7095.5), (bx, gmean + 15.8, -7095.5), "church_dark_stone_de")
        add_wtri(sc, (bx + 0.36, gmean + 13.8, -7095.5), (bx - 0.36, gmean + 13.8, -7095.5), (bx, gmean + 15.8, -7095.5), "church_dark_stone_de")
        # South buttress (z -7115.5 -> -7117.4); skip where the South Transept wing projects
        if not (4272.0 < bx < 4286.0):
            add_wbox(sc, bx - 0.48, bx + 0.48, -7115.5, -7117.0, base_y, gmean + 12.6, "church_dark_stone_de", uv_scale=2.5)
            add_wbox(sc, bx - 0.32, bx + 0.32, -7115.5, -7118.0, base_y, gmean + 8.8, "church_sandstone_de", uv_scale=2.5)

    # Tall gothic lancet windows between buttresses (south wall z=-7097.5 faces FES; north wall z=-7115.5 faces garden)
    # Cycle 5: N/S outward faces corrected so every lancet sits proud of the wall (was buried 0.22m inside body)
    for wx in (4261.0, 4267.0, 4273.0, 4279.0, 4285.0):
        add_true_arched_window(sc, "S", wx, -7097.5, gmean + 9.2, 1.85, 5.6, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
        add_true_arched_window(sc, "N", wx, -7115.5, gmean + 9.2, 1.85, 5.6, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    # Cycle 5: true radial Gothic rose window on south-west nave wall (clear of buttress at x=4258)
    add_rose_window(sc, "S", 4256.0, -7097.48, gmean + 9.6, radius=1.05, mat_stone="church_dark_stone_de", mat_trim="palais_trim_de")
    # Main south portal with recessed molded reveal + pointed arch pediment + wide steps (faces FES +Z at z=-7093.0)
    add_wbox(sc, 4270.8, 4271.75, -7093.06, -7092.66, base_y, gmean + 6.50, "church_dark_stone_de", uv_scale=2.5)
    add_wbox(sc, 4276.65, 4277.6, -7093.06, -7092.66, base_y, gmean + 6.50, "church_dark_stone_de", uv_scale=2.5)
    add_wbox(sc, 4270.8, 4277.6, -7093.06, -7092.66, gmean + 5.90, gmean + 6.85, "church_dark_stone_de", uv_scale=2.5)
    add_wbox(sc, 4271.75, 4276.65, -7093.06, -7092.82, base_y, gmean + 5.95, "glass_atrium_de", uv_scale=2.0)
    add_wtri(sc, (4270.9, gmean + 6.85, -7092.64), (4277.5, gmean + 6.85, -7092.64), (4274.2, gmean + 8.30, -7092.64), "church_dark_stone_de")
    add_wbox(sc, 4270.6, 4277.8, -7093.10, -7092.50, gmean + 6.85, gmean + 7.25, "palais_trim_de", uv_scale=2.0)
    for st in range(3):
        add_wbox(sc, 4270.9 - st * 0.32, 4277.5 + st * 0.32, -7093.10, -7092.30 + st * 0.45, base_y, gmean + 0.78 - st * 0.22, "plaza_granite_de", uv_scale=2.0)

    # Octagonal apse at west end (x~4253.5, z~-7106.5) — Cycle 3 true octagonal faceted slate roof + lancet windows
    apx_cx, apx_cz = 4253.5, -7106.5
    apx_R = 3.8
    apx_y_eave = gmean + 15.15
    # Stone octagonal body + projecting dark plinth base ring + eave cornice ring
    add_wcyl(sc, apx_cx, apx_cz, base_y, apx_y_eave, apx_R, "church_sandstone_de", segs=8, cap_top=False)
    add_wcyl(sc, apx_cx, apx_cz, base_y, gmean + 1.55, apx_R + 0.14, "church_dark_stone_de", segs=8, cap_top=True)
    add_wcyl(sc, apx_cx, apx_cz, gmean + 14.45, apx_y_eave + 0.22, apx_R + 0.20, "palais_trim_de", segs=8, cap_top=True)
    # Apse wall lancet windows & corner buttresses on outward-facing octagonal facets
    for k_a in range(8):
        a0 = 2 * math.pi * k_a / 8.0
        a1 = 2 * math.pi * (k_a + 1) / 8.0
        am = 0.5 * (a0 + a1)
        # world normal= (cos(am), -sin(am)); expose facets facing west/north/south (not buried into nave east)
        nx_a, nz_a = math.cos(am), -math.sin(am)
        # Facet corner buttress/pilaster at a0
        vx_a, vz_a = math.cos(a0), -math.sin(a0)
        bx_b, bz_b = apx_cx + vx_a * (apx_R + 0.12), apx_cz + vz_a * (apx_R + 0.12)
        add_wbox(sc, bx_b - 0.34, bx_b + 0.34, bz_b - 0.34, bz_b + 0.34, base_y, gmean + 13.4, "church_dark_stone_de", uv_scale=2.5)
        add_wbox(sc, bx_b - 0.42, bx_b + 0.42, bz_b - 0.42, bz_b + 0.42, gmean + 13.4, gmean + 14.3, "palais_trim_de", uv_scale=2.0)
        add_wtri(sc, (bx_b - 0.34, gmean + 14.3, bz_b - 0.34), (bx_b + 0.34, gmean + 14.3, bz_b - 0.34), (bx_b, gmean + 16.1, bz_b), "church_dark_stone_de")
        add_wtri(sc, (bx_b + 0.34, gmean + 14.3, bz_b + 0.34), (bx_b - 0.34, gmean + 14.3, bz_b + 0.34), (bx_b, gmean + 16.1, bz_b), "church_dark_stone_de")
        if nx_a > 0.25:
            continue  # east half buried against nave
        # Facet midpoint on octagon face, tangent vector (world XZ)
        p0x, p0z = apx_cx + math.cos(a0) * apx_R, apx_cz - math.sin(a0) * apx_R
        p1x, p1z = apx_cx + math.cos(a1) * apx_R, apx_cz - math.sin(a1) * apx_R
        mx_a, mz_a = 0.5 * (p0x + p1x), 0.5 * (p0z + p1z)
        dl_a = math.hypot(p1x - p0x, p1z - p0z)
        tx_a, tz_a = (p1x - p0x) / dl_a, (p1z - p0z) / dl_a
        # Slightly proud of flat octagon face
        ox_a, oz_a = mx_a + nx_a * 0.045, mz_a + nz_a * 0.045
        hw_a, hh_a = min(0.86, dl_a * 0.27), 2.60
        cy_a = gmean + 8.6
        # Recessed blue glass lancet + trimmed frame
        gp0 = (ox_a - tx_a * hw_a, cy_a - hh_a, oz_a - tz_a * hw_a)
        gp1 = (ox_a + tx_a * hw_a, cy_a - hh_a, oz_a + tz_a * hw_a)
        gp2 = (ox_a + tx_a * hw_a, cy_a + hh_a, oz_a + tz_a * hw_a)
        gp3 = (ox_a - tx_a * hw_a, cy_a + hh_a, oz_a - tz_a * hw_a)
        add_quad_out(sc, gp0, gp1, gp2, gp3, nx_a, nz_a, "glass_atrium_de", uv_scale=2.0)
        # Dark stone frame jambs + sill
        for s_j, hw_off in ((-1, 0.18), (1, 0.18)):
            jx_in = ox_a + tx_a * (s_j * hw_a) - nx_a * 0.02
            jz_in = oz_a + tz_a * (s_j * hw_a) - nz_a * 0.02
            jx_out = ox_a + tx_a * (s_j * (hw_a + hw_off)) - nx_a * 0.02
            jz_out = oz_a + tz_a * (s_j * (hw_a + hw_off)) - nz_a * 0.02
            add_quad_out(sc, (jx_in, cy_a - hh_a - 0.15, jz_in), (jx_out, cy_a - hh_a - 0.15, jz_out),
                         (jx_out, cy_a + hh_a + 0.35, jz_out), (jx_in, cy_a + hh_a + 0.35, jz_in), nx_a, nz_a, "church_dark_stone_de", uv_scale=2.0)
        add_wbox(sc, ox_a - 0.78, ox_a + 0.78, oz_a - 0.24, oz_a + 0.24, cy_a - hh_a - 0.22, cy_a - hh_a + 0.02, "church_dark_stone_de", uv_scale=2.0)
        # Arched pointed top triangle trim
        add_tri_out(sc, (ox_a - tx_a * (hw_a + 0.16), cy_a + hh_a + 0.05, oz_a - tz_a * (hw_a + 0.16)),
                    (ox_a + tx_a * (hw_a + 0.16), cy_a + hh_a + 0.05, oz_a + tz_a * (hw_a + 0.16)),
                    (ox_a, cy_a + hh_a + 0.95, oz_a), nx_a, nz_a, "church_dark_stone_de")
        # Cycle 5: Gothic apse relief — central stone mullion, twin transoms, pale arch voussoir ribs & trefoil oculus
        m_off = 0.055
        mx_m, mz_m = ox_a + nx_a * m_off, oz_a + nz_a * m_off
        add_quad_out(sc, (mx_m - tx_a * 0.075, cy_a - hh_a, mz_m - tz_a * 0.075),
                     (mx_m + tx_a * 0.075, cy_a - hh_a, mz_m + tz_a * 0.075),
                     (mx_m + tx_a * 0.075, cy_a + hh_a, mz_m + tz_a * 0.075),
                     (mx_m - tx_a * 0.075, cy_a + hh_a, mz_m - tz_a * 0.075), nx_a, nz_a, "church_dark_stone_de", uv_scale=2.0)
        for dy_tr in (-0.85, 0.85):
            add_quad_out(sc, (mx_m - tx_a * hw_a, cy_a + dy_tr - 0.055, mz_m - tz_a * hw_a),
                         (mx_m + tx_a * hw_a, cy_a + dy_tr - 0.055, mz_m + tz_a * hw_a),
                         (mx_m + tx_a * hw_a, cy_a + dy_tr + 0.055, mz_m + tz_a * hw_a),
                         (mx_m - tx_a * hw_a, cy_a + dy_tr + 0.055, mz_m - tz_a * hw_a), nx_a, nz_a, "church_dark_stone_de", uv_scale=2.0)
        # Pale stone pointed-arch hood ribs flanking the lancet head
        r_off = 0.085
        rx_p, rz_p = ox_a + nx_a * r_off, oz_a + nz_a * r_off
        for sg_r in (-1.0, 1.0):
            bx_l = rx_p + tx_a * hw_a * sg_r
            bz_l = rz_p + tz_a * hw_a * sg_r
            add_quad_out(sc, (bx_l - tx_a * 0.10 * sg_r, cy_a + hh_a - 0.10, bz_l - tz_a * 0.10 * sg_r),
                         (bx_l + tx_a * 0.10 * sg_r, cy_a + hh_a - 0.10, bz_l + tz_a * 0.10 * sg_r),
                         (rx_p + tx_a * 0.06 * sg_r, cy_a + hh_a + 0.86, rz_p + tz_a * 0.06 * sg_r),
                         (rx_p - tx_a * 0.06 * sg_r, cy_a + hh_a + 0.86, rz_p - tz_a * 0.06 * sg_r), nx_a, nz_a, "palais_trim_de", uv_scale=2.0)
        # Small trefoil oculus inside pointed arch head (8-gon pale ring + dark glass core)
        ty_o = cy_a + hh_a + 0.42
        n_tf = 8
        for k_t in range(n_tf):
            t0 = 2 * math.pi * k_t / n_tf
            t1 = 2 * math.pi * (k_t + 1) / n_tf
            p0i = (rx_p + tx_a * math.cos(t0) * 0.16, ty_o + math.sin(t0) * 0.16, rz_p + tz_a * math.cos(t0) * 0.16)
            p1i = (rx_p + tx_a * math.cos(t1) * 0.16, ty_o + math.sin(t1) * 0.16, rz_p + tz_a * math.cos(t1) * 0.16)
            p0o = (rx_p + tx_a * math.cos(t0) * 0.27, ty_o + math.sin(t0) * 0.27, rz_p + tz_a * math.cos(t0) * 0.27)
            p1o = (rx_p + tx_a * math.cos(t1) * 0.27, ty_o + math.sin(t1) * 0.27, rz_p + tz_a * math.cos(t1) * 0.27)
            add_quad_out(sc, p0i, p1i, p1o, p0o, nx_a, nz_a, "palais_trim_de", uv_scale=1.6)
            add_tri_out(sc, (rx_p, ty_o, rz_p), p0i, p1i, nx_a, nz_a, "glass_atrium_de")
    # TRUE 8-facet octagonal slate cone roof over apse (eave ring R=4.15 -> apex point at gmean+19.75)
    apx_Rr = 4.12
    apx_y_r = apx_y_eave + 0.12
    apx_y_top = gmean + 19.75
    ring_pts = []
    for k_a in range(8):
        ang = 2 * math.pi * k_a / 8.0 + math.pi / 8.0
        ring_pts.append((apx_cx + math.cos(ang) * apx_Rr, apx_y_r, apx_cz - math.sin(ang) * apx_Rr))
    apex_p = (apx_cx, apx_y_top, apx_cz)
    for k_a in range(8):
        p_a = ring_pts[k_a]
        p_b = ring_pts[(k_a + 1) % 8]
        add_sloped_tri(sc, p_a, p_b, apex_p, "church_roof_slate_de")
        # Slate eave gutter/fascia rim under each facet
        add_wbox(sc, min(p_a[0], p_b[0]) - 0.08, max(p_a[0], p_b[0]) + 0.08,
                 min(p_a[2], p_b[2]) - 0.08, max(p_a[2], p_b[2]) + 0.08,
                 apx_y_r - 0.20, apx_y_r + 0.14, "church_dark_stone_de", uv_scale=2.0)
        # Raised standing-seam hip rib along each octagonal hip from eave corner to apex
        hx_m, hy_m, hz_m = p_a[0] * 0.5 + apex_p[0] * 0.5, p_a[1] * 0.5 + apex_p[1] * 0.5, p_a[2] * 0.5 + apex_p[2] * 0.5
        add_wbox(sc, hx_m - 0.09, hx_m + 0.09, hz_m - 0.09, hz_m + 0.09, hy_m + 0.08, hy_m + 0.22, "church_roof_slate_de", uv_scale=2.0)
    # Apse apex boss & brass cross finial
    add_wcyl(sc, apx_cx, apx_cz, apx_y_top - 0.25, apx_y_top + 0.55, 0.32, "palais_trim_de", segs=8, cap_top=True)
    add_wbox(sc, apx_cx - 0.09, apx_cx + 0.09, apx_cz - 0.09, apx_cz + 0.09, apx_y_top + 0.55, apx_y_top + 2.05, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, apx_cx - 0.48, apx_cx + 0.48, apx_cz - 0.08, apx_cz + 0.08, apx_y_top + 1.42, apx_y_top + 1.62, "brass_accent_de", uv_scale=2.0)

    # Transept south wing (z -7097.5..-7093.0, street-facing face z=-7093.0 is SOUTH +Z)
    gmin_t, gmean_t, _ = ground_bounds(sc, 4272.5, 4285.5, -7093.0, -7097.5)
    add_wbox(sc, 4272.5, 4285.5, -7093.0, -7097.5, base_y, gmean_t + 14.8, "church_sandstone_de", uv_scale=3.5)
    add_sloped_roof_quad(sc, (4272.5, gmean_t + 14.8, -7093.0), (4285.5, gmean_t + 14.8, -7093.0), (4285.5, gmean_t + 18.2, -7096.5), (4272.5, gmean_t + 18.2, -7096.5), "church_roof_slate_de")
    add_wtri(sc, (4272.5, gmean_t + 14.8, -7093.0), (4272.5, gmean_t + 18.2, -7096.5), (4272.5, gmean_t + 14.8, -7096.5), "church_sandstone_de")
    add_wtri(sc, (4285.5, gmean_t + 14.8, -7093.0), (4285.5, gmean_t + 14.8, -7096.5), (4285.5, gmean_t + 18.2, -7096.5), "church_sandstone_de")
    # Cycle 5: main south transept lancet corrected to outward SOUTH (+Z) so it reads proud of street-facing wall
    add_true_arched_window(sc, "S", 4279.0, -7093.0, gmean_t + 9.0, 2.2, 6.2, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    # Flanking narrow lancets on street-facing south transept face
    for wx_ts_s in (4274.7, 4283.3):
        add_true_arched_window(sc, "S", wx_ts_s, -7093.0, gmean_t + 8.4, 1.05, 4.4, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    # Transept corner buttresses + stone pinnacles on street-facing gable corners
    for px in (4272.7, 4285.3):
        add_wbox(sc, px - 0.42, px + 0.42, -7093.45, -7092.75, base_y, gmean_t + 14.4, "church_dark_stone_de", uv_scale=2.0)
        add_wbox(sc, px - 0.52, px + 0.52, -7093.55, -7092.65, gmean_t + 14.4, gmean_t + 16.4, "palais_trim_de", uv_scale=2.0)
        add_wtri(sc, (px - 0.48, gmean_t + 16.4, -7093.10), (px + 0.48, gmean_t + 16.4, -7093.10), (px, gmean_t + 19.4, -7093.10), "church_roof_slate_de")
        add_wtri(sc, (px + 0.48, gmean_t + 16.4, -7093.10), (px - 0.48, gmean_t + 16.4, -7093.10), (px, gmean_t + 19.4, -7093.10), "church_roof_slate_de")

    # Cycle 3 SOUTH TRANSEPT WING (matching mirrored north transept, z -7115.5..-7120.4)
    gmin_ts, gmean_ts, _ = ground_bounds(sc, 4272.5, 4285.5, -7120.4, -7115.5)
    ts_x0, ts_x1, ts_z0, ts_z1 = 4272.5, 4285.5, -7120.4, -7115.5
    ts_eave_y = gmean_ts + 14.8
    ts_ridge_y = ts_eave_y + 3.4
    ts_ridge_z = -7116.9
    add_wbox(sc, ts_x0, ts_x1, ts_z0, ts_z1, base_y, ts_eave_y, "church_sandstone_de", uv_scale=3.5)
    # Dark rusticated base band + heavy cornice on transept
    add_wbox(sc, ts_x0 - 0.14, ts_x1 + 0.14, ts_z0 - 0.14, ts_z1 + 0.05, base_y, gmean_ts + 1.55, "church_dark_stone_de", uv_scale=3.0)
    add_wbox(sc, ts_x0 - 0.16, ts_x1 + 0.16, ts_z0 - 0.16, ts_z1 + 0.05, ts_eave_y - 0.55, ts_eave_y + 0.15, "palais_trim_de", uv_scale=2.5)
    # Pitched slate gable roof: south slope (z1->ridge) and north slope (z0->ridge)
    add_sloped_roof_quad(sc, (ts_x1 + 0.25, ts_eave_y, ts_z0 - 0.15), (ts_x0 - 0.25, ts_eave_y, ts_z0 - 0.15), (ts_x0 - 0.25, ts_ridge_y, ts_ridge_z), (ts_x1 + 0.25, ts_ridge_y, ts_ridge_z), "church_roof_slate_de")
    add_sloped_roof_quad(sc, (ts_x0 - 0.25, ts_eave_y, ts_z1 + 0.15), (ts_x1 + 0.25, ts_eave_y, ts_z1 + 0.15), (ts_x1 + 0.25, ts_ridge_y, ts_ridge_z), (ts_x0 - 0.25, ts_ridge_y, ts_ridge_z), "church_roof_slate_de")
    # Sloped gable triangle walls at east/west sides of transept
    # West gable triangle (outward facing -X)
    add_tri_out(sc, (ts_x0, ts_eave_y, ts_z1), (ts_x0, ts_eave_y, ts_z0), (ts_x0, ts_ridge_y, ts_ridge_z), -1.0, 0.0, "church_sandstone_de")
    # East gable triangle (outward facing +X)
    add_tri_out(sc, (ts_x1, ts_eave_y, ts_z0), (ts_x1, ts_eave_y, ts_z1), (ts_x1, ts_ridge_y, ts_ridge_z), 1.0, 0.0, "church_sandstone_de")
    # South facing gable triangle wall above eave (facing +Z)
    add_wtri(sc, (ts_x0, ts_eave_y, ts_z0), (ts_x1, ts_eave_y, ts_z0), (0.5 * (ts_x0 + ts_x1), ts_eave_y + 1.4, ts_z0), "church_sandstone_de")
    add_wtri(sc, (ts_x1, ts_eave_y, ts_z0), (ts_x0, ts_eave_y, ts_z0), (0.5 * (ts_x0 + ts_x1), ts_eave_y + 1.4, ts_z0), "church_sandstone_de")
    # South transept rose/oculus louvre in gable apex
    add_wbox(sc, 4278.2, 4280.4, ts_z0 - 0.16, ts_z0 + 0.02, ts_eave_y + 0.35, ts_eave_y + 1.25, "church_dark_stone_de", uv_scale=2.0)
    add_wbox(sc, 4278.55, 4280.05, ts_z0 - 0.22, ts_z0 - 0.10, ts_eave_y + 0.52, ts_eave_y + 1.08, "glass_atrium_de", uv_scale=1.6)
    # Large Gothic lancet window on north transept outer face (z=-7120.4 faces NORTH -Z)
    add_true_arched_window(sc, "N", 4279.0, ts_z0, gmean_ts + 9.0, 2.2, 6.2, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    # Flanking narrower lancets on north transept outer face
    for wx_ts in (4274.8, 4283.2):
        add_true_arched_window(sc, "N", wx_ts, ts_z0, gmean_ts + 8.6, 1.15, 4.8, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    # West & East transept side lancets
    for wz_ts in (-7118.0,):
        add_true_arched_window(sc, "W", ts_x0, wz_ts, gmean_ts + 9.0, 1.3, 5.2, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
        add_true_arched_window(sc, "E", ts_x1, wz_ts, gmean_ts + 9.0, 1.3, 5.2, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    # South transept corner buttresses + stone pinnacles at gable corners
    for px_ts in (ts_x0 + 0.15, ts_x1 - 0.15):
        add_wbox(sc, px_ts - 0.45, px_ts + 0.45, ts_z0 - 0.45, ts_z0 + 0.55, base_y, gmean_ts + 12.6, "church_dark_stone_de", uv_scale=2.5)
        add_wbox(sc, px_ts - 0.30, px_ts + 0.30, ts_z0 - 0.32, ts_z0 + 0.45, base_y, gmean_ts + 8.2, "church_sandstone_de", uv_scale=2.5)
        add_wbox(sc, px_ts - 0.48, px_ts + 0.48, ts_z0 - 0.48, ts_z0 + 0.52, gmean_ts + 14.3, gmean_ts + 16.2, "palais_trim_de", uv_scale=2.0)
        add_wtri(sc, (px_ts - 0.44, gmean_ts + 16.2, ts_z0 - 0.04), (px_ts + 0.44, gmean_ts + 16.2, ts_z0 - 0.04), (px_ts, gmean_ts + 19.2, ts_z0 - 0.04), "church_roof_slate_de")
        add_wtri(sc, (px_ts + 0.44, gmean_ts + 16.2, ts_z0 + 0.04), (px_ts - 0.44, gmean_ts + 16.2, ts_z0 + 0.04), (px_ts, gmean_ts + 19.2, ts_z0 + 0.04), "church_roof_slate_de")
    # Ridge copper crest beam on south transept
    add_wbox(sc, ts_x0 - 0.15, ts_x1 + 0.15, ts_ridge_z - 0.12, ts_ridge_z + 0.12, ts_ridge_y - 0.08, ts_ridge_y + 0.28, "church_dark_stone_de", uv_scale=2.0)

    # =========================================================================
    # BELL TOWER (x 4294..4303.5, z -7112..-7095.5, h=35.9m)
    # =========================================================================
    tx0, tx1, tz0, tz1 = 4294.0, 4303.5, -7112.0, -7095.5
    tcx, tcz = 0.5 * (tx0 + tx1), 0.5 * (tz0 + tz1)
    gmin_tw, gmean_tw, _ = ground_bounds(sc, tx0, tx1, tz0, tz1)
    y_tw_base = gmean_tw + 26.4
    add_wbox(sc, tx0, tx1, tz0, tz1, gmin_tw - 1.8, y_tw_base, "church_sandstone_de", uv_scale=4.0)
    # Corner buttresses on tower (all 4 corners)
    for bx in (tx0 - 0.10, tx1 - 0.85):
        for bz in (tz0 - 0.10, tz1 - 0.85):
            add_wbox(sc, bx, bx + 0.95, bz, bz + 0.95, gmin_tw - 1.2, gmean_tw + 19.5, "church_dark_stone_de", uv_scale=2.5)
            add_wbox(sc, bx - 0.08, bx + 1.03, bz - 0.08, bz + 1.03, gmean_tw + 19.5, gmean_tw + 21.2, "palais_trim_de", uv_scale=2.0)
            add_wtri(sc, (bx - 0.08, gmean_tw + 21.2, bz - 0.08), (bx + 1.03, gmean_tw + 21.2, bz - 0.08), (bx + 0.48, gmean_tw + 24.4, bz + 0.48), "church_dark_stone_de")
    # Horizontal string courses & belfry cornice
    for cy in (gmean_tw + 8.8, gmean_tw + 16.5, gmean_tw + 23.4, gmean_tw + 24.4):
        add_wbox(sc, tx0 - 0.22, tx1 + 0.22, tz0 - 0.22, tz1 + 0.22, cy, cy + 0.55, "palais_trim_de", uv_scale=2.5)
    # Clock / radial rose-window relief on all 4 tower faces (Cycle 5: true 16-gon stone rings, 12 spokes & glass)
    for face_t in ("N", "W", "E", "S"):
        if face_t in ("N", "S"):
            wz_f = tz0 if face_t == "N" else tz1
            sgn = -1.0 if face_t == "N" else 1.0
            add_wbox(sc, tcx - 1.55, tcx + 1.55, min(wz_f, wz_f + sgn * 0.22), max(wz_f, wz_f + sgn * 0.22), gmean_tw + 15.2, gmean_tw + 18.0, "church_dark_stone_de", uv_scale=2.0)
            add_wbox(sc, tcx - 1.15, tcx + 1.15, min(wz_f, wz_f + sgn * 0.28), max(wz_f, wz_f + sgn * 0.28), gmean_tw + 15.6, gmean_tw + 17.6, "palais_trim_de", uv_scale=2.0)
            add_rose_window(sc, face_t, tcx, wz_f + sgn * 0.28, gmean_tw + 16.6, radius=1.12, off_base=0.0)
        else:
            wx_f = tx0 if face_t == "W" else tx1
            sgn = -1.0 if face_t == "W" else 1.0
            add_wbox(sc, min(wx_f, wx_f + sgn * 0.22), max(wx_f, wx_f + sgn * 0.22), tcz - 1.55, tcz + 1.55, gmean_tw + 15.2, gmean_tw + 18.0, "church_dark_stone_de", uv_scale=2.0)
            add_wbox(sc, min(wx_f, wx_f + sgn * 0.28), max(wx_f, wx_f + sgn * 0.28), tcz - 1.15, tcz + 1.15, gmean_tw + 15.6, gmean_tw + 17.6, "palais_trim_de", uv_scale=2.0)
            add_rose_window(sc, face_t, wx_f + sgn * 0.28, tcz, gmean_tw + 16.6, radius=1.12, off_base=0.0)
    # Tall paired BELFRY LOUVERS on all 4 tower faces (x2 per face; Cycle 5 adds street-facing SOUTH face too)
    for lw in (tcx - 1.7, tcx + 0.3):
        add_wbox(sc, lw, lw + 1.4, tz0 - 0.20, tz0, gmean_tw + 19.2, gmean_tw + 23.2, "church_dark_stone_de", uv_scale=2.0)
        for sl in range(6):
            sy = gmean_tw + 19.5 + sl * 0.60
            add_wbox(sc, lw + 0.08, lw + 1.32, tz0 - 0.28, tz0 - 0.18, sy, sy + 0.22, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, lw, lw + 1.4, tz1, tz1 + 0.20, gmean_tw + 19.2, gmean_tw + 23.2, "church_dark_stone_de", uv_scale=2.0)
        for sl in range(6):
            sy = gmean_tw + 19.5 + sl * 0.60
            add_wbox(sc, lw + 0.08, lw + 1.32, tz1 + 0.18, tz1 + 0.28, sy, sy + 0.22, "palais_trim_de", uv_scale=2.0)
    for lw in (tcz - 1.7, tcz + 0.3):
        add_wbox(sc, tx0 - 0.20, tx0, lw, lw + 1.4, gmean_tw + 19.2, gmean_tw + 23.2, "church_dark_stone_de", uv_scale=2.0)
        for sl in range(6):
            sy = gmean_tw + 19.5 + sl * 0.60
            add_wbox(sc, tx0 - 0.28, tx0 - 0.18, lw + 0.08, lw + 1.32, sy, sy + 0.22, "palais_trim_de", uv_scale=2.0)
        add_wbox(sc, tx1, tx1 + 0.20, lw, lw + 1.4, gmean_tw + 19.2, gmean_tw + 23.2, "church_dark_stone_de", uv_scale=2.0)
        for sl in range(6):
            sy = gmean_tw + 19.5 + sl * 0.60
            add_wbox(sc, tx1 + 0.18, tx1 + 0.28, lw + 0.08, lw + 1.32, sy, sy + 0.22, "palais_trim_de", uv_scale=2.0)
    # Small lancet windows on all 4 lower tower faces (south & east faces face FES street & corridor)
    add_true_arched_window(sc, "N", tcx, tz0, gmean_tw + 10.2, 1.5, 4.8, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    add_true_arched_window(sc, "S", tcx, tz1, gmean_tw + 10.2, 1.5, 4.8, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    add_true_arched_window(sc, "W", tx0, tcz, gmean_tw + 10.2, 1.5, 4.8, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")
    add_true_arched_window(sc, "E", tx1, tcz, gmean_tw + 10.2, 1.5, 4.8, mat_glass="glass_atrium_de", mat_trim="church_dark_stone_de", mat_sill="church_dark_stone_de")

    # Corner pinnacles at spire base (4 corners)
    for px in (tx0 - 0.25, tx1 - 0.75):
        for pz in (tz0 - 0.25, tz1 - 0.75):
            add_wbox(sc, px, px + 1.0, pz, pz + 1.0, y_tw_base - 0.2, y_tw_base + 1.4, "palais_trim_de", uv_scale=2.0)
            add_wtri(sc, (px, y_tw_base + 1.4, pz), (px + 1.0, y_tw_base + 1.4, pz), (px + 0.5, y_tw_base + 4.1, pz + 0.5), "church_roof_slate_de")
            add_wtri(sc, (px + 1.0, y_tw_base + 1.4, pz), (px, y_tw_base + 1.4, pz), (px + 0.5, y_tw_base + 4.1, pz + 0.5), "church_roof_slate_de")

    # Pointed slate pyramid spire (4 triangular slopes)
    spire_top = gmean_tw + 35.9
    p_a = (tx0 - 0.15, y_tw_base, tz0 - 0.15)
    p_b = (tx1 + 0.15, y_tw_base, tz0 - 0.15)
    p_c = (tx1 + 0.15, y_tw_base, tz1 + 0.15)
    p_d = (tx0 - 0.15, y_tw_base, tz1 + 0.15)
    apx = (tcx, spire_top, tcz)
    add_sloped_tri(sc, p_a, p_b, apx, "church_roof_slate_de")
    add_sloped_tri(sc, p_b, p_c, apx, "church_roof_slate_de")
    add_sloped_tri(sc, p_c, p_d, apx, "church_roof_slate_de")
    add_sloped_tri(sc, p_d, p_a, apx, "church_roof_slate_de")
    # Cross finial
    add_wbox(sc, tcx - 0.14, tcx + 0.14, tcz - 0.14, tcz + 0.14, spire_top - 0.2, spire_top + 2.7, "brass_accent_de", uv_scale=2.0)
    add_wbox(sc, tcx - 0.85, tcx + 0.85, tcz - 0.14, tcz + 0.14, spire_top + 1.65, spire_top + 1.95, "brass_accent_de", uv_scale=2.0)
    # Forecourt stairs / plaza pad at north portal (grounded)
    add_wbox(sc, 4272.8, 4276.8, -7095.0, -7092.4, base_y, gmean + 0.75, "plaza_granite_de", uv_scale=2.0)
    # Register main nave collision box (covers whole church footprint)
    sc.register_collision_box(
        box_id="rosenkranzkirche_coll", kind="building",
        cx=4279.2, cz=-7106.0, length=51.0, width=25.0, yaw_deg=0.0,
        base_y=base_y, height=(gmean_tw + 36.0 - base_y),
        footprint_xz=[(4253.0, -7093.0), (4303.5, -7093.0), (4303.5, -7118.0), (4253.0, -7118.0)],
    )


def build_rathaus2_hero(sc):
    """Bespoke Rathaus 2 modernist civic complex (3 wings, flat roof, ribbon windows)."""
    ensure_mats(sc)
    gmin, gmean, _ = ground_bounds(sc, 3908.0, 3970.0, -7161.5, -7125.0)
    r_wings = [
        ("rathaus2_nwing", [(3922.0, -7125.5), (3960.0, -7125.5), (3960.0, -7138.5), (3922.0, -7138.5)]),
        ("rathaus2_wwing", [(3909.0, -7125.5), (3922.0, -7125.5), (3922.0, -7161.0), (3909.0, -7161.0)]),
        ("rathaus2_swing", [(3922.0, -7151.5), (3968.0, -7151.5), (3968.0, -7161.0), (3922.0, -7161.0)]),
    ]
    for rname, foot in r_wings:
        rb = sc.add_building(
            foot, floors=3, floor_h=3.45, roof="flat",
            roof_mat="concrete_conc", wall_mat="concrete_conc",
            plinth_h=0.70, mask=False, collider=True, name=rname,
        )
        for ei in range(rb.n_edges):
            L = float(rb.faces[str(ei)]["L"])
            if L < 4.0:
                continue
            bays = max(3, min(7, int(round(L / 3.8))))
            emit_face_windows_unique(sc, rb, str(ei), floors=3, bays=bays, win_w_max=1.65, win_h_frac=0.46)
        rb.flush_faces()
    add_wbox(sc, 3935.0, 3952.0, -7134.0, -7129.0, gmean + 10.35, gmean + 11.5, "plaza_dark_granite_de", uv_scale=3.0)


EXTRA_TREES = {
    "hero": [
        (4149.5, -7124.5, "linden", 1.08), (4152.8, -7115.8, "birch", 1.02), (4132.7, -7124.3, "linden", 1.14), (4134.7, -7134.2, "linden", 1.00),
        (4150.5, -7132.6, "linden", 1.12), (4157.2, -7135.1, "linden", 0.97), (4136.3, -7093.9, "linden", 1.04), (4146.4, -7103.0, "linden", 1.11),
        (4147.6, -7094.1, "oak", 0.97), (4161.5, -7128.6, "oak", 1.09), (4156.5, -7124.2, "linden", 1.16), (4161.5, -7119.8, "linden", 1.02),
        (4161.5, -7111.0, "linden", 1.16), (4156.5, -7093.4, "conifer", 1.02), (4161.5, -7089.0, "linden", 1.09), (4087.0, -7098.8, "birch", 1.12),
        (4092.5, -7094.4, "birch", 0.98), (4087.0, -7090.0, "oak", 1.05), (4098.0, -7229.0, "birch", 1.00), (4108.0, -7229.0, "oak", 1.00),
        (4118.0, -7229.0, "linden", 1.00), (4128.0, -7229.0, "oak", 1.00), (4103.0, -7234.0, "oak", 1.00), (4113.0, -7234.0, "birch", 1.00),
        (4123.0, -7234.0, "oak", 1.00), (4136.5, -7190.0, "linden", 1.00), (4145.5, -7190.0, "birch", 1.00), (4021.6, -7085.7, "linden", 0.98),
        (4029.8, -7085.7, "oak", 1.05), (4038.0, -7085.7, "linden", 1.12), (4046.2, -7085.7, "conifer", 0.98), (4054.4, -7085.7, "oak", 1.05),
        (4062.6, -7085.7, "birch", 1.12), (4070.8, -7085.7, "linden", 0.98), (4095.4, -7085.7, "conifer", 0.98), (4103.6, -7085.7, "linden", 1.05),
        (4111.8, -7085.7, "birch", 1.12), (4120.0, -7085.7, "linden", 0.98), (4128.2, -7085.7, "linden", 1.05), (4136.4, -7085.7, "linden", 1.12),
        (4144.6, -7085.7, "oak", 0.98), (4169.2, -7085.7, "oak", 0.98), (4177.4, -7085.7, "linden", 1.05), (4185.6, -7085.7, "conifer", 1.12),
        (4193.8, -7085.7, "oak", 0.98), (4210.2, -7085.7, "linden", 1.12), (4218.4, -7085.7, "oak", 0.98), (4097.5, -7102.5, "linden", 1.02),
        (4097.5, -7115.0, "linden", 1.05), (4097.5, -7127.5, "oak", 0.98), (4078.0, -7115.5, "linden", 1.00), (4078.0, -7128.0, "oak", 0.96),
        (4068.5, -7158.5, "linden", 0.95),
    ],
    "nw": [
        (3878.1, -7069.3, "linden", 0.95), (3886.3, -7069.0, "linden", 1.02), (3894.5, -7069.3, "linden", 1.09), (3902.7, -7069.0, "conifer", 0.95),
        (3910.9, -7069.3, "linden", 1.02), (3919.1, -7069.0, "birch", 1.09), (3935.5, -7069.0, "linden", 1.02), (3943.7, -7069.3, "linden", 1.09),
        (4058.5, -7069.3, "birch", 1.02), (4066.7, -7069.0, "linden", 1.09), (4074.9, -7069.3, "linden", 0.95), (4083.1, -7069.0, "linden", 1.02),
        (3876.0, -7044.0, "linden", 0.92), (3884.6, -7042.5, "birch", 0.99), (3893.2, -7044.0, "linden", 1.06), (3901.8, -7042.5, "birch", 0.92),
        (3910.4, -7044.0, "linden", 0.99), (3919.0, -7042.5, "birch", 1.06), (3927.6, -7044.0, "conifer", 0.92), (3936.2, -7042.5, "linden", 0.99),
        (3944.8, -7044.0, "conifer", 1.06), (3953.4, -7042.5, "linden", 0.92), (3962.0, -7044.0, "conifer", 0.99), (3979.2, -7044.0, "oak", 0.92),
        (3987.8, -7042.5, "oak", 0.99), (3996.4, -7044.0, "oak", 1.06), (4005.0, -7042.5, "oak", 0.92), (4030.8, -7044.0, "linden", 0.92),
        (4056.6, -7042.5, "linden", 0.92), (4073.8, -7042.5, "linden", 1.06), (3876.0, -7020.0, "linden", 0.92), (3884.6, -7018.5, "birch", 0.99),
        (3893.2, -7020.0, "linden", 1.06), (3901.8, -7018.5, "birch", 0.92), (3910.4, -7020.0, "linden", 0.99), (3919.0, -7018.5, "birch", 1.06),
        (3927.6, -7020.0, "conifer", 0.92), (3936.2, -7018.5, "linden", 0.99), (3944.8, -7020.0, "conifer", 1.06), (3953.4, -7018.5, "linden", 0.92),
        (3962.0, -7020.0, "conifer", 0.99), (3979.2, -7020.0, "oak", 0.92), (3987.8, -7018.5, "oak", 0.99), (3996.4, -7020.0, "oak", 1.06),
        (4056.6, -7018.5, "linden", 0.92), (4065.2, -7020.0, "birch", 0.99), (4073.8, -7018.5, "linden", 1.06), (4082.4, -7020.0, "birch", 0.92),
        (3884.6, -6994.5, "birch", 0.99), (3893.2, -6996.0, "linden", 1.06), (3944.8, -6996.0, "conifer", 1.06), (3953.4, -6994.5, "linden", 0.92),
        (3962.0, -6996.0, "conifer", 0.99), (3970.6, -6994.5, "oak", 1.06), (4005.0, -6994.5, "oak", 0.92), (4013.6, -6996.0, "linden", 0.99),
        (4022.2, -6994.5, "linden", 1.06), (4030.8, -6996.0, "linden", 0.92), (4048.0, -6996.0, "linden", 1.06), (4056.6, -6994.5, "linden", 0.92),
        (4065.2, -6996.0, "birch", 0.99), (4073.8, -6994.5, "linden", 1.06), (4082.4, -6996.0, "birch", 0.92), (3884.6, -6970.5, "birch", 0.99),
        (3893.2, -6972.0, "linden", 1.06), (3944.8, -6972.0, "conifer", 1.06), (3953.4, -6970.5, "linden", 0.92), (3962.0, -6972.0, "conifer", 0.99),
        (3970.6, -6970.5, "oak", 1.06), (3996.4, -6972.0, "oak", 1.06), (4005.0, -6970.5, "oak", 0.92), (4013.6, -6972.0, "linden", 0.99),
        (4022.2, -6970.5, "linden", 1.06), (4030.8, -6972.0, "linden", 0.92), (4039.4, -6970.5, "linden", 0.99), (4048.0, -6972.0, "linden", 1.06),
        (4056.6, -6970.5, "linden", 0.92), (4065.2, -6972.0, "birch", 0.99), (4073.8, -6970.5, "linden", 1.06), (4082.4, -6972.0, "birch", 0.92),
    ],
    "ne": [
        (4247.1, -7069.0, "birch", 0.95), (4255.3, -7069.3, "oak", 1.02), (4263.5, -7069.0, "linden", 1.09), (4271.7, -7069.3, "linden", 0.95),
    ],
    "sw": [
        (3874.0, -7085.7, "linden", 0.98), (3882.2, -7085.7, "linden", 1.05), (3890.4, -7085.7, "oak", 1.12), (3898.6, -7085.7, "linden", 0.98),
        (3906.8, -7085.7, "conifer", 1.05), (3923.2, -7085.7, "birch", 0.98), (3931.4, -7085.7, "linden", 1.05), (3939.6, -7085.7, "linden", 1.12),
        (3947.8, -7085.7, "linden", 0.98), (3956.0, -7085.7, "conifer", 1.05), (3964.2, -7085.7, "linden", 1.12), (3972.4, -7085.7, "birch", 0.98),
        (3980.6, -7085.7, "oak", 1.05), (3988.8, -7085.7, "linden", 1.12), (3997.0, -7085.7, "linden", 0.98), (4005.2, -7085.7, "oak", 1.05),
        (4013.4, -7085.7, "linden", 1.12), (4108.0, -7364.4, "oak", 0.94), (4129.0, -7361.4, "linden", 0.94), (4108.0, -7372.0, "linden", 0.94),
        (4129.0, -7369.0, "oak", 0.94),
        # Cycle 5: lush 52-tree native canopy around Stadthallengarten SW quadrant (x 3850..4050, z -7365..-7240)
        (3861.9, -7251.9, "linden", 0.98), (3862.8, -7312.7, "oak", 1.04), (3863.9, -7278.6, "birch", 0.96), (3865.5, -7300.1, "linden", 1.02),
        (3873.0, -7322.8, "oak", 0.95), (3873.2, -7351.7, "linden", 1.05), (3882.0, -7333.2, "conifer", 0.98), (3883.5, -7273.0, "linden", 1.00),
        (3887.0, -7252.1, "birch", 0.96), (3887.3, -7318.1, "linden", 1.03), (3887.8, -7347.8, "oak", 1.02), (3887.9, -7241.0, "linden", 0.97),
        (3888.6, -7292.8, "oak", 0.95), (3900.4, -7254.0, "linden", 1.01), (3905.5, -7305.5, "birch", 0.97), (3907.7, -7333.0, "linden", 1.04),
        (3908.0, -7286.3, "oak", 0.99), (3917.3, -7298.7, "linden", 1.02), (3919.0, -7322.4, "conifer", 0.98), (3922.3, -7348.6, "linden", 1.05),
        (3926.5, -7257.4, "oak", 0.96), (3927.3, -7332.0, "linden", 1.03), (3935.9, -7314.4, "birch", 0.98), (3937.2, -7268.9, "linden", 1.02),
        (3938.0, -7292.7, "oak", 1.00), (3946.8, -7358.3, "linden", 1.06), (3948.5, -7329.0, "linden", 0.99), (3952.9, -7297.1, "birch", 0.96),
        (3960.2, -7260.3, "linden", 1.01), (3962.9, -7241.0, "oak", 0.97), (3963.1, -7288.7, "linden", 1.04), (3964.0, -7327.1, "conifer", 0.97),
        (3967.6, -7342.0, "linden", 1.05), (3967.8, -7271.4, "oak", 0.98), (3967.9, -7313.8, "linden", 1.02), (3978.1, -7296.4, "birch", 0.96),
        (3980.7, -7241.0, "linden", 0.99), (3985.8, -7285.1, "oak", 1.03), (3992.0, -7347.8, "linden", 1.05), (3997.9, -7252.8, "linden", 0.98),
        (4010.4, -7284.0, "oak", 1.02), (4013.2, -7352.8, "linden", 1.06), (4022.0, -7256.8, "birch", 0.97), (4023.3, -7287.9, "linden", 1.03),
        (4027.9, -7312.3, "oak", 0.99), (4032.0, -7243.6, "linden", 1.01), (4032.1, -7336.3, "conifer", 0.98), (4035.0, -7295.8, "linden", 1.04),
        (4040.3, -7350.9, "oak", 1.02), (4042.7, -7312.0, "linden", 1.00), (4043.7, -7251.7, "birch", 0.96), (4044.8, -7285.7, "linden", 1.05),
    ],
    "se": [
        (4226.6, -7085.7, "linden", 1.05), (4234.8, -7085.7, "conifer", 1.12), (4284.0, -7085.7, "conifer", 1.12), (4292.2, -7085.7, "linden", 0.98),
    ],
}


def add_street_greenery(sc, tree_pts, lamp_rows=None, hedge_segs=None, sign_pts=None):
    for tx, tz, sp, scl in tree_pts:
        if not sc.is_asphalt(tx, tz):
            sc.add_tree((tx, tz), species=sp, scale=scl, yaw_deg=(tx * 29 + tz * 13) % 360)
    if lamp_rows:
        for pts in lamp_rows:
            sc.add_lamp_row(pts, spacing=26.0, style="de_galv_led", height=8.2)
    if hedge_segs:
        for pts in hedge_segs:
            if all(not sc.is_asphalt(px, pz) for px, pz in pts):
                try:
                    sc.add_hedge(pts, height=1.05, width=0.78, style="privet_trimmed", seed=18)
                except Exception:
                    pass
    if sign_pts:
        for px, pz, yaw, code in sign_pts:
            if not sc.is_asphalt(px, pz):
                add_safe_stvo_sign(sc, px, pz, yaw, code, 2.2)


def add_extra_trees_for_zone(sc, zone):
    """Add Cycle 4 native tree canopy (manifest-only tree_*_lod1 entries: ZERO GLB bytes)."""
    for tx, tz, sp, scl in EXTRA_TREES.get(zone, []):
        if sc.is_asphalt(tx, tz):
            continue
        try:
            sc.add_tree((tx, tz), species=sp, scale=scl, yaw_deg=(tx * 31 + tz * 17) % 360)
        except Exception:
            pass


def assign_zone(b):
    cx, cz = b["cx"], b["cz"]
    if 4020 <= cx < 4220 and -7235 <= cz < -7080:
        return "hero"
    if cz >= -7080:
        return "north_west" if cx < 4105 else "north_east"
    return "south_west" if cx < 4215 else "south_east"


def main():
    gt = kbk.load_sector_gt(SID)
    bbox = gt["bbox"]
    out_dir = os.path.join(kbk.ksh.ASSETS_DIR, "landmarks")
    os.makedirs(out_dir, exist_ok=True)

    zone_blds = {"hero": [], "north_west": [], "north_east": [], "south_west": [], "south_east": []}
    for b in gt["buildings"]:
        zone_blds[assign_zone(b)].append(b)

    bespoke_hero_names = {
        "Kongress Palais Kassel", "Kolonnadenfluegel", "Aschrottfluegel",
        "Sunday Hotel Kassel (ehem. H4 Hotel)", "Parkhaus Stadthalle",
        "Kunsttempel",
    }
    bespoke_hero_ids = {
        "Building_DEHE06180000woXF", "Building_DEHE06180000woXL",
        "Building_DEHE06180000woXK", "Building_DEHE06180000woXI",
    }
    bespoke_east_names = {"Rosenkranzkirche"}
    bespoke_west_names = {"Rathaus 2"}

    specs = []

    # --- 1. HERO PALAIS ---
    sc_hero = MapScene(name="ks018_hero_palais", tiles=TILES, anchor_xz=ANCHOR, radius=220.0)
    build_kongress_palais_hero(sc_hero)
    # Cycle 3: embed high-contrast RM_TramRailSteel gauge pairs into live Friedrich-Ebert-Straße asphalt
    _add_tram_rails(sc_hero, gt, (4085.0, 4156.0, -7102.0, -7064.0))
    idx_h = 0
    for b in zone_blds["hero"]:
        if b["id"] in bespoke_hero_ids:
            continue
        if b.get("name") in bespoke_hero_names and b["area_m2"] > 30:
            continue
        if add_compact_building(sc_hero, b, bbox, idx_h) is not None:
            idx_h += 1
    add_extra_trees_for_zone(sc_hero, "hero")
    glb = os.path.join(out_dir, "ks018_hero_palais.glb")
    ok, rep = sc_hero.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
    print(f"[HERO] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}", flush=True)
    specs.append({"scene": sc_hero, "id": "ks018_hero_palais", "name": "KS-018 Kongress Palais / Stadthalle Hero", "glb": glb, "report": rep})

    # --- 2. NORTH WEST ---
    sc_nw = MapScene(name="ks018_north_wehlheiden", tiles=TILES, anchor_xz=(3975.0, -7015.0), radius=240.0)
    ensure_mats(sc_nw)
    for i, b in enumerate(zone_blds["north_west"]):
        if b.get("name") == "Kunsttempel" and b["area_m2"] > 30:
            continue  # rendered as butter-yellow stadthalle pavilion in hero GLB
        add_compact_building(sc_nw, b, bbox, i)
    add_street_greenery(
        sc_nw,
        [(4068.0, -7062.0, "linden", 0.92), (4092.0, -7068.0, "linden", 0.90), (3930.0, -7065.0, "linden", 0.92),
         (4018.0, -7040.0, "linden", 0.90), (4038.0, -6990.0, "oak", 0.90), (4084.0, -7005.0, "linden", 0.88),
         (4050.0, -7066.5, "linden", 0.92), (4012.0, -7067.0, "linden", 0.90), (3984.0, -6968.0, "linden", 0.88),
         (4035.0, -6985.0, "oak", 0.90), (4072.0, -7064.5, "linden", 0.85), (4099.0, -7065.8, "linden", 0.85)],
        lamp_rows=[[(4060.0, -7066.0), (4104.0, -7066.0)], [(3895.0, -7068.0), (4010.0, -7068.0)]],
        hedge_segs=[[(4088.0, -7068.5), (4100.0, -7068.5)]],
        sign_pts=[(4095.0, -7066.5, 0.0, "Z274-30")],
    )
    add_extra_trees_for_zone(sc_nw, "nw")
    glb = os.path.join(out_dir, "ks018_north_wehlheiden.glb")
    ok, rep = sc_nw.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
    print(f"[NW] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}", flush=True)
    specs.append({"scene": sc_nw, "id": "ks018_north_wehlheiden", "name": "KS-018 Wehlheiden Nord West Blocks", "glb": glb, "report": rep})

    # --- 3. NORTH EAST ---
    sc_ne = MapScene(name="ks018_north_east_blocks", tiles=TILES, anchor_xz=(4185.0, -7015.0), radius=240.0)
    ensure_mats(sc_ne)
    build_fes171_hero(sc_ne)
    for i, b in enumerate(zone_blds["north_east"]):
        if b.get("name") == "Kunsttempel" and b["area_m2"] > 30:
            continue  # rendered as butter-yellow stadthalle pavilion in hero GLB
        if abs(b["cx"] - 4171.4) < 4.0 and abs(b["cz"] + 7059.5) < 4.0 and b["area_m2"] > 400:
            continue  # bespoke Jugendstil corner palace FES 171
        add_compact_building(sc_ne, b, bbox, 100 + i)
    add_street_greenery(
        sc_ne,
        [(4136.0, -7066.0, "linden", 0.92), (4215.0, -7068.0, "oak", 0.92), (4242.0, -7048.0, "linden", 0.90),
         (4208.0, -7005.0, "linden", 0.90), (4268.0, -6998.0, "oak", 0.90), (4125.0, -6985.0, "linden", 0.88),
         (4152.0, -7067.0, "linden", 0.92), (4195.0, -7068.0, "linden", 0.92), (4230.0, -7068.0, "linden", 0.90),
         (4285.0, -7068.0, "oak", 0.90), (4210.0, -7035.0, "linden", 0.88), (4165.0, -7020.0, "linden", 0.90)],
        lamp_rows=[[(4108.0, -7066.0), (4212.0, -7066.0)], [(4215.0, -6980.0), (4260.0, -7060.0)]],
        hedge_segs=[[(4112.0, -7068.5), (4132.0, -7068.5)]],
        sign_pts=[(4148.0, -7065.0, 180.0, "Z274-30")],
    )
    add_extra_trees_for_zone(sc_ne, "ne")
    glb = os.path.join(out_dir, "ks018_north_east_blocks.glb")
    ok, rep = sc_ne.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
    print(f"[NE] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}", flush=True)
    specs.append({"scene": sc_ne, "id": "ks018_north_east_blocks", "name": "KS-018 Wehlheiden Nord East Blocks", "glb": glb, "report": rep})

    # --- 4. WEST RATHAUS ---
    sc_sw = MapScene(name="ks018_west_rathaus", tiles=TILES, anchor_xz=(3985.0, -7200.0), radius=260.0)
    build_rathaus2_hero(sc_sw)
    for i, b in enumerate(zone_blds["south_west"]):
        if b.get("name") in bespoke_west_names and b["area_m2"] > 1500:
            continue
        add_compact_building(sc_sw, b, bbox, 200 + i)
    add_street_greenery(
        sc_sw,
        [(4018.0, -7108.0, "linden", 0.92), (4018.0, -7158.0, "oak", 0.92), (3920.0, -7180.0, "linden", 0.90),
         (3882.0, -7172.0, "linden", 0.88), (3975.0, -7255.0, "linden", 0.90), (3925.0, -7280.0, "oak", 0.92),
         (4010.0, -7300.0, "linden", 0.88), (4085.0, -7298.0, "linden", 0.90), (4152.0, -7305.0, "linden", 0.90),
         (4025.0, -7135.0, "linden", 0.90), (4020.0, -7215.0, "oak", 0.90), (4070.0, -7260.0, "linden", 0.88),
         (3950.0, -7235.0, "linden", 0.90), (3915.0, -7085.0, "oak", 0.90), (4050.0, -7095.0, "linden", 0.88)],
        lamp_rows=[[(4018.0, -7095.0), (4018.0, -7200.0)], [(4095.0, -7300.0), (4095.0, -7355.0)]],
        hedge_segs=[[(4020.0, -7170.0), (4020.0, -7186.0)]],
        sign_pts=[(4018.0, -7185.0, 90.0, "Z205"), (3900.0, -7172.0, 0.0, "Z274-30")],
    )
    # Aschrottstrasse tram platforms + tactile strips + shelters + NVV pylons + catenary
    _add_tram_rails(sc_sw, gt, (4098.0, 4132.0, -7352.0, -7290.0))
    for px0, px1, pz0, pz1 in [(4101.5, 4104.8, -7335.0, -7301.0), (4123.3, 4126.0, -7335.0, -7304.0)]:
        _, pg_y, _ = ground_bounds(sc_sw, px0, px1, pz0, pz1)
        add_wbox(sc_sw, px0, px1, pz0, pz1, pg_y - 1.2, pg_y + 0.20, "plaza_granite_de", uv_scale=3.0)
    add_wbox(sc_sw, 4102.8, 4103.5, -7333.0, -7303.0, sc_sw.ground_y(4103.1, -7318.0) + 0.20, sc_sw.ground_y(4103.1, -7318.0) + 0.225, "tactile_yellow_de", uv_scale=2.0)
    add_wbox(sc_sw, 4124.6, 4125.3, -7333.0, -7306.0, sc_sw.ground_y(4124.9, -7318.0) + 0.20, sc_sw.ground_y(4124.9, -7318.0) + 0.225, "tactile_yellow_de", uv_scale=2.0)
    sc_sw.add_bus_shelter((4103.1, -7318.0), yaw=math.pi / 2, bays=2, style="de_glass_dark")
    furniture_de.add_nvv_stop_pylon(sc_sw, (4103.1, -7328.0), yaw=math.pi / 2)
    furniture_de.add_nvv_stop_pylon(sc_sw, (4124.6, -7310.0), yaw=-math.pi / 2)
    # Aschrottstrasse catenary masts
    t1 = add_catenary_mast(sc_sw, 4100.0, -7305.0, yaw_rad=0.0, height=8.2, arm_len=5.5)
    t2 = add_catenary_mast(sc_sw, 4127.2, -7305.0, yaw_rad=math.pi, height=8.2, arm_len=5.5)
    t3 = add_catenary_mast(sc_sw, 4100.0, -7333.0, yaw_rad=0.0, height=8.2, arm_len=5.5)
    t4 = add_catenary_mast(sc_sw, 4127.2, -7333.0, yaw_rad=math.pi, height=8.2, arm_len=5.5)
    add_wire_span(sc_sw, t1, t3)
    add_wire_span(sc_sw, t2, t4)
    add_extra_trees_for_zone(sc_sw, "sw")
    glb = os.path.join(out_dir, "ks018_west_rathaus.glb")
    ok, rep = sc_sw.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
    print(f"[SW] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}", flush=True)
    specs.append({"scene": sc_sw, "id": "ks018_west_rathaus", "name": "KS-018 Rathaus 2 / West Blocks", "glb": glb, "report": rep})

    # --- 5. SOUTH ROSENKRANZ ---
    sc_se = MapScene(name="ks018_south_rosenkranz", tiles=TILES, anchor_xz=(4185.0, -7260.0), radius=260.0)
    build_rosenkranzkirche_hero(sc_se)
    for i, b in enumerate(zone_blds["south_east"]):
        if b.get("name") in bespoke_east_names and b["area_m2"] > 800:
            continue
        add_compact_building(sc_se, b, bbox, 300 + i)
    add_street_greenery(
        sc_se,
        [(4246.0, -7096.0, "linden", 0.92), (4282.0, -7124.0, "linden", 0.90), (4230.0, -7132.0, "oak", 0.88),
         (4296.0, -7128.0, "linden", 0.88), (4250.0, -7185.0, "linden", 0.90), (4232.0, -7245.0, "linden", 0.90),
         (4275.0, -7290.0, "oak", 0.90), (4292.0, -7350.0, "linden", 0.88), (4235.0, -7122.0, "linden", 0.90),
         (4305.0, -7130.0, "linden", 0.88), (4280.0, -7185.0, "oak", 0.90), (4255.0, -7265.0, "linden", 0.90)],
        lamp_rows=[[(4238.0, -7098.0), (4238.0, -7185.0)], [(4240.0, -7240.0), (4240.0, -7365.0)]],
        hedge_segs=[[(4254.0, -7092.5), (4284.0, -7092.5)]],
        sign_pts=[(4246.0, -7088.0, 0.0, "Z274-30"), (4230.0, -7180.0, 180.0, "Z205")],
    )
    add_extra_trees_for_zone(sc_se, "se")
    glb = os.path.join(out_dir, "ks018_south_rosenkranz.glb")
    ok, rep = sc_se.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
    print(f"[SE] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}", flush=True)
    specs.append({"scene": sc_se, "id": "ks018_south_rosenkranz", "name": "KS-018 Rosenkranzkirche / South Blocks", "glb": glb, "report": rep})

    # Register all 5 scenes atomically
    res = kbk.register_sector_scenes(SID, specs, supersedes=gt["sector"]["existing_landmark_ids"])
    print("REGISTERED KS-018:", res)


if __name__ == "__main__":
    main()
