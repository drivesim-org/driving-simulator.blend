#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-050 -- Oberzwehren Ost / Keilsberg (Tier 2, Oberzwehren)
Cycle 5 Builder: builds 6 strictly disjoint balanced sub-block GLBs (<= 2.15 MiB each)
using MapScene with full-sector FSB ROI (radius=650m):
  1. ks050_nw_oberzwehren_ost.glb        -- NW residential + Keglerheim Eichholz + Siebert + curbs (x [3550.5,3759.5], z [-2599.5,-2150.5])
  2. ks050_n_goldbach_mid.glb            -- North Goldbach LSG greenway (stream channel, banks, path) + Wintertal curbs + Friseur (x [3760,4063.5], z [-2599.5,-2150.5])
  3. ks050_sw_bahnhof_oberzwehren.glb    -- Bahnhof Oberzwehren + bus platforms/shelters/bike racks + Lebensbaum ND 611.075 + rail (x [3550.5,3807.5], z [-2849.5,-2600])
  4. ks050_c_goldbach_simmedenweg.glb    -- South Goldbach LSG greenway (stream, west branch, stone footbridge, riparian trees) + Simmedenweg (x [3808,4109.5], z [-2849.5,-2600])
  5. ks050_e_polizei_keilsberg.glb       -- Bereitschaftspolizei / Erstaufnahme compound + rooftop HVAC (x [4110,4449.5], z [-2849.5,-2600])
  6. ks050_ne_keilsberg.glb              -- Keilsberg north residential + parkette + smooth curbs (x [4064,4449.5], z [-2599.5,-2150.5])

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from collections import defaultdict

SECTOR_ID = "KS-050"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-050"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"

for _p in (
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300", "mapkit"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw

from mapkit import MapScene, furniture_de
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
from mapkit.props import STVO_ATLAS_UV, add_parked_car
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

TILES = [(407, 394), (407, 395), (408, 394), (408, 395)]
BBOX = (3550.0, 4450.0, -2850.0, -2150.0)
ANCHOR_XZ = (3920.0, -2650.0)
SUPERSEDES = ["kassel_oberzwehren_east_keilsberg"]
FULL_RADIUS = 650.0

# 6-block strictly disjoint staggered 3x2 seams (0.5 m mask gap around seams)
SEAM_Z = -2600.0
# North row (z >= -2600): col seams 3760.0 & 4064.0
SEAM_NX1 = 3760.0
SEAM_NX2 = 4064.0
# South row (z < -2600): col seams 3808.0 & 4110.0
SEAM_SX1 = 3808.0
SEAM_SX2 = 4110.0

GLB_NW = "ks050_nw_oberzwehren_ost"
GLB_NG = "ks050_n_goldbach_mid"
GLB_SW = "ks050_sw_bahnhof_oberzwehren"
GLB_CS = "ks050_c_goldbach_simmedenweg"
GLB_EAST_S = "ks050_e_polizei_keilsberg"
GLB_NE = "ks050_ne_keilsberg"

SIGN_MAP = {
    "SignBahnhofDE": "ShopSign_ks050_bahnhof",
    "SignPolizeiDE": "ShopSign_ks050_polizei",
    "SignErstaufnahmeDE": "ShopSign_ks050_erstaufnahme",
    "SignKeilsbergDE": "ShopSign_ks050_keilsberg",
    "SignKeglerheimDE": "ShopSign_ks050_keglerheim",
    "SignKantineDE": "ShopSign_ks050_kantine",
    "SignGoldbachDE": "ShopSign_ks050_goldbach",
    "SignLebensbaumDE": "ShopSign_ks050_lebensbaum",
    "SignSiebertDE": "ShopSign_ks050_siebert",
    "SignFriseurDE": "ShopSign_ks050_friseur",
    "SignRoutesDE": "ShopSign_ks050_routes",
    "SignTrailDE": "ShopSign_ks050_trail",
    "SignRadwegDE": "ShopSign_ks050_radweg",
}

# Primary streets (OSM centerlines) used to prioritise facade/entry/balcony detail and curbs
PRIMARY_STREETS = [
    [(3571.7, -2813.6), (3564.9, -2744.7), (3565.5, -2698.5), (3595.7, -2639.4), (3598.7, -2623.2),
     (3606.7, -2422.3), (3604.8, -2400.4), (3600.9, -2332.9)],  # Oberzwehrener Strasse
    [(3879.3, -2640.7), (3918.9, -2647.9), (3986.3, -2659.3), (4063.7, -2668.4), (4116.5, -2678.9), (4176.7, -2693.2)],  # Simmedenweg
    [(3777.3, -2370.0), (3822.0, -2372.9), (3866.4, -2375.0), (3907.3, -2376.4), (3957.1, -2375.4), (4004.1, -2373.2),
     (4076.8, -2370.1), (4148.0, -2363.7), (4177.7, -2357.6)],  # Wintertalstrasse
    [(4004.1, -2373.2), (4034.1, -2516.6), (4063.7, -2668.4), (4047.1, -2765.0), (4043.2, -2787.3), (4031.8, -2858.2)],  # Am Goldbach
    [(3555.9, -2729.5), (3565.5, -2698.5)],  # Brueckenhofstrasse
    [(4177.7, -2357.6), (4171.6, -2359.9), (4165.2, -2361.5), (4148.0, -2363.7)],  # Wintertalstrasse east end
    [(4178.0, -2380.0), (4173.0, -2440.0), (4170.0, -2500.0)],  # Keilsbergstrasse
]

TREE_SPECIES = ("linden", "oak", "birch", "conifer")


def rmat(name: str) -> str:
    return SIGN_MAP.get(name, name)


def make_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    if os.path.exists(path):
        return full
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=3)
    fsize = 54 if len(text) <= 9 else (40 if len(text) <= 14 else (30 if len(text) <= 20 else 24))
    if sub_text:
        _draw_centered(dr, (12, 4, w - 12, int(h * 0.72)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (12, int(h * 0.68), w - 12, h - 6), sub_text, _load_font(22), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=88)
    return full


def register_custom_materials(scene, signs=()):
    mb = scene.mat_bank
    mb.register_solid_mat("StationConcreteDE", (0.72, 0.73, 0.74), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("StationConcreteDarkDE", (0.55, 0.56, 0.58), roughness=0.84, metallic=0.0, spec=0.18)
    mb.register_solid_mat("StationRoofGlassDE", (0.30, 0.40, 0.46), roughness=0.18, metallic=0.10, spec=0.60)
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("PolicePanelLightDE", (0.74, 0.75, 0.74), roughness=0.68, metallic=0.04, spec=0.22)
    mb.register_solid_mat("PolicePanelWarmDE", (0.64, 0.59, 0.51), roughness=0.76, metallic=0.02, spec=0.20)
    mb.register_solid_mat("FenceDarkDE", (0.14, 0.16, 0.18), roughness=0.55, metallic=0.45, spec=0.32)
    mb.register_solid_mat("GraniteEdgeDE", (0.56, 0.57, 0.58), roughness=0.80, metallic=0.0, spec=0.18)
    # Cycle 2 materials: Goldbach stream, riparian banks, gravel path, heritage stone, HVAC, bike rack, awning colors
    mb.register_solid_mat("GoldbachWaterDE", (0.06, 0.12, 0.11), roughness=0.09, metallic=0.08, spec=0.78)
    mb.register_solid_mat("GoldbachBankDE", (0.095, 0.115, 0.075), roughness=0.95, metallic=0.0, spec=0.07)
    mb.register_solid_mat("RiparianPathDE", (0.45, 0.41, 0.34), roughness=0.92, metallic=0.0, spec=0.10)
    mb.register_solid_mat("LebensbaumStoneDE", (0.58, 0.55, 0.49), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("HVACUnitDE", (0.66, 0.68, 0.70), roughness=0.48, metallic=0.38, spec=0.36)
    mb.register_solid_mat("BikeRackSteelDE", (0.30, 0.33, 0.36), roughness=0.42, metallic=0.55, spec=0.40)
    mb.register_solid_mat("AwningBurgundyDE", (0.38, 0.06, 0.07), roughness=0.78, metallic=0.0, spec=0.16)
    mb.register_solid_mat("AwningGreenDE", (0.08, 0.20, 0.11), roughness=0.78, metallic=0.0, spec=0.16)
    mb.register_solid_mat("BlossomPinkDE", (0.55, 0.22, 0.28), roughness=0.82, metallic=0.0, spec=0.12)
    # Cycle 3 materials: riparian coping/boulders, OSM paper bin, roof details & micro-props
    mb.register_solid_mat("GoldbachCopingDE", (0.17, 0.18, 0.16), roughness=0.93, metallic=0.0, spec=0.09)
    mb.register_solid_mat("GoldbachBoulderDE", (0.17, 0.18, 0.155), roughness=0.92, metallic=0.0, spec=0.13)
    mb.register_solid_mat("PaperBinBlueDE", (0.10, 0.24, 0.42), roughness=0.62, metallic=0.02, spec=0.24)
    mb.register_solid_mat("RiparianReedDE", (0.14, 0.24, 0.08), roughness=0.90, metallic=0.0, spec=0.10)
    mb.register_solid_mat("RoofSkylightDE", (0.07, 0.10, 0.13), roughness=0.16, metallic=0.18, spec=0.58)
    mb.register_solid_mat("DispenserGreenDE", (0.07, 0.27, 0.12), roughness=0.58, metallic=0.06, spec=0.26)
    mb.register_solid_mat("TicketVendorDE", (0.09, 0.13, 0.22), roughness=0.42, metallic=0.26, spec=0.36)
    mb.register_solid_mat("InfoBoardBlueDE", (0.10, 0.24, 0.39), roughness=0.56, metallic=0.04, spec=0.26)
    mb.register_solid_mat("DormerSidingDE", (0.46, 0.44, 0.40), roughness=0.74, metallic=0.0, spec=0.20)
    # Cycle 4 materials: dark weathered pebble creek bed (dry swale), dormer trim, timber planks
    mb.register_solid_mat("GoldbachCreekBedDE", (0.072, 0.072, 0.062), roughness=0.96, metallic=0.0, spec=0.06)
    mb.register_solid_mat("DormerTrimDE", (0.13, 0.14, 0.15), roughness=0.62, metallic=0.16, spec=0.24)
    # Cycle 5 materials: Goldbach bank earth/moss/pebble/grass-tuft variation (natural, breaks flat grey)
    mb.register_solid_mat("GoldbachBankMossDE", (0.070, 0.098, 0.052), roughness=0.95, metallic=0.0, spec=0.07)
    mb.register_solid_mat("GoldbachBankEarthDE", (0.118, 0.094, 0.060), roughness=0.96, metallic=0.0, spec=0.06)
    mb.register_solid_mat("GoldbachPebblePaleDE", (0.205, 0.198, 0.172), roughness=0.92, metallic=0.0, spec=0.10)
    mb.register_solid_mat("GoldbachTuftDE", (0.105, 0.175, 0.062), roughness=0.90, metallic=0.0, spec=0.09)
    # Ensure all FurnDE_* solid & textured materials are available for lightweight custom props
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception as exc:
        print(f"  [warn] furniture material bind failed: {exc}")
    if "SignBahnhofDE" in signs:
        make_sign_tex(scene, "SignBahnhofDE", "BAHNHOF OBERZWEHREN", (20, 52, 98), (248, 250, 252), "KASSEL-OBERZWEHREN / S-BAHN", (240, 204, 92))
    if "SignPolizeiDE" in signs:
        make_sign_tex(scene, "SignPolizeiDE", "BEREITSCHAFTSPOLIZEI", (24, 46, 86), (248, 250, 252), "IV. ABTEILUNG KASSEL", (240, 204, 92))
    if "SignErstaufnahmeDE" in signs:
        make_sign_tex(scene, "SignErstaufnahmeDE", "ERSTAUFNAHME", (32, 58, 76), (244, 248, 250), "LAND HESSEN", (225, 230, 235))
    if "SignKeilsbergDE" in signs:
        make_sign_tex(scene, "SignKeilsbergDE", "KEILSBERG", (36, 72, 48), (248, 250, 246), "OBERZWEHREN", (222, 232, 198))
    if "SignKeglerheimDE" in signs:
        make_sign_tex(scene, "SignKeglerheimDE", "KEGLERHEIM EICHHOLZ", (62, 34, 22), (248, 238, 220), "OBERZWEHREN", (230, 198, 128))
    if "SignKantineDE" in signs:
        make_sign_tex(scene, "SignKantineDE", "KANTINE", (46, 54, 64), (248, 250, 252), w=384, h=128)
    if "SignGoldbachDE" in signs:
        make_sign_tex(scene, "SignGoldbachDE", "GOLDBACH", (24, 58, 38), (244, 248, 240), "LSG 378517 / OBERZWEHREN", (214, 224, 186))
    if "SignLebensbaumDE" in signs:
        make_sign_tex(scene, "SignLebensbaumDE", "ND 611.075", (62, 56, 46), (242, 232, 208), "LEBENSBAUM / NATURDENKMAL", (226, 208, 164), w=384, h=256)
    if "SignSiebertDE" in signs:
        make_sign_tex(scene, "SignSiebertDE", "METZGEREI SIEBERT", (128, 22, 24), (248, 240, 222), "PARTY-SERVICE / OBERZWEHREN", (238, 208, 140), w=512, h=128)
    if "SignFriseurDE" in signs:
        make_sign_tex(scene, "SignFriseurDE", "FRISEUR ELENA", (24, 44, 74), (248, 250, 252), "OBERZWEHREN", (188, 212, 238), w=512, h=128)
    if "SignRoutesDE" in signs:
        make_sign_tex(scene, "SignRoutesDE", "LINIEN & ABFAHRTEN", (18, 52, 102), (248, 250, 252), "S-BAHN S5 / BUS 18-27-52", (242, 206, 88), w=384, h=256)
    if "SignTrailDE" in signs:
        make_sign_tex(scene, "SignTrailDE", "STADTWANDERWEG", (22, 96, 58), (246, 248, 244), "KS-SUED / OBERZWEHREN", (235, 220, 140), w=384, h=256)
    if "SignRadwegDE" in signs:
        make_sign_tex(scene, "SignRadwegDE", "RADROUTEN KASSEL SUED", (20, 88, 54), (246, 248, 244), "RADFORUM 06-105", (222, 232, 188), w=384, h=96)


# ==============================================================================
# World-space geometry helpers
# ==============================================================================

def _flip_for_normal(scene, p0, p1, p2, p3, expected_n):
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    if expected_n is None:
        return (p0, p1, p2, p3), False
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        return (p0, p3, p2, p1), True
    return (p0, p1, p2, p3), False


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.5, smooth=False, expected_n=None, uv_rect=None):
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


def add_indexed_quad(scene, vi0, vi1, vi2, vi3, locs, wpos, expected_n, mat, uv_rect=None, uv_scale=2.0):
    """Emit a quad using pre-registered shared vertex indices (vi0..vi3) with proper winding."""
    mat = rmat(mat)
    a = locs[vi0]; b = locs[vi1]; c = locs[vi2]
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = (nx * en[0] + ny * en[1] + nz * en[2]) < 0.0
    if flip:
        idxs = [vi0, vi3, vi2, vi1]
        p_order = [wpos[vi0], wpos[vi3], wpos[vi2], wpos[vi1]]
    else:
        idxs = [vi0, vi1, vi2, vi3]
        p_order = [wpos[vi0], wpos[vi1], wpos[vi2], wpos[vi3]]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flip:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        w = math.dist(p_order[1], p_order[0]) * inv
        h = math.dist(p_order[3], p_order[0]) * inv
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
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


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.5, skip_bottom=False):
    mat = rmat(mat)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    c000 = pt(u0, v0, wy0); c100 = pt(u1, v0, wy0); c110 = pt(u1, v1, wy0); c010 = pt(u0, v1, wy0)
    c001 = pt(u0, v0, wy1); c101 = pt(u1, v0, wy1); c111 = pt(u1, v1, wy1); c011 = pt(u0, v1, wy1)
    add_quad_world(scene, c001, c101, c111, c011, mat, uv_scale, expected_n=(0, 1, 0))
    if not skip_bottom:
        add_quad_world(scene, c000, c010, c110, c100, mat, uv_scale, expected_n=(0, -1, 0))
    add_quad_world(scene, c000, c100, c101, c001, mat, uv_scale, expected_n=(vu, 0, vv))
    add_quad_world(scene, c110, c010, c011, c111, mat, uv_scale, expected_n=(-vu, 0, -vv))
    add_quad_world(scene, c010, c000, c001, c011, mat, uv_scale, expected_n=(-cu, 0, -su))
    add_quad_world(scene, c100, c110, c111, c101, mat, uv_scale, expected_n=(cu, 0, su))


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=10, uv_scale=2.0, cap_top=True, cap_bottom=False):
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=1.0 / max(0.1, float(uv_scale)))


def is_clear_point(scene, x, z, pad=0.0, margin=1.5):
    fsb = scene.fsb
    if not (BBOX[0] + margin <= x <= BBOX[1] - margin and BBOX[2] + margin <= z <= BBOX[3] - margin):
        return False
    if fsb.has_asphalt(x, z) or scene.is_asphalt(x, z):
        return False
    if pad > 0.0 and fsb.has_asphalt_pad(x, z, pad=pad):
        return False
    return True


def safe_spot(scene, wx, wz, pad=0.75, max_r=9.0, domain=None):
    def ok(x, z):
        if domain is not None and not domain(x, z):
            return False
        return is_clear_point(scene, x, z, pad=pad)
    if ok(wx, wz):
        return wx, wz
    for r in (0.8, 1.5, 2.3, 3.2, 4.3, 5.6, 7.2, 9.0, max_r):
        for k in range(16):
            a = math.tau * k / 16.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if ok(tx, tz):
                return tx, tz
    return wx, wz


def box_clear(scene, cx, cz, yaw_deg, uh, vh, pad=0.25, domain=None):
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    for i in range(5):
        for j in range(5):
            u = -uh + 2.0 * uh * i / 4.0
            v = -vh + 2.0 * vh * j / 4.0
            x = cx + u * cu + v * vu
            z = cz + u * su + v * vv
            if domain is not None and not domain(x, z):
                return False
            if not is_clear_point(scene, x, z, pad=pad):
                return False
    return True


def add_fascia_sign(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.20):
    sign_mat = rmat(sign_mat)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    hw = width * 0.5
    hh = height * 0.5
    hd = depth * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * hd, wy + sy * hh, wz + tz * su * hw + nz * sn * hd)

    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat,
                   expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), "FenceDarkDE", expected_n=(-nx, 0, -nz))
    add_quad_world(scene, P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1), "FenceDarkDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, -1, -1), P(-1, -1, -1), "FenceDarkDE", expected_n=(0, -1, 0))


def add_station_totem(scene, wx, wz, yaw_deg, sign_mat, width=3.2, height=2.5, domain=None, sub_tx=None):
    r = math.radians(yaw_deg)
    tx, tz = math.cos(r), math.sin(r)
    nx, nz = -math.sin(r), math.cos(r)
    hw = width * 0.5 + 0.55
    found = None
    for rad_i in (0.0, 1.5, 3.0, 4.5, 6.0, 8.0, 10.0):
        for k in range(16 if rad_i > 0 else 1):
            a = math.tau * k / 16.0
            cx = wx + rad_i * math.cos(a)
            cz = wz + rad_i * math.sin(a)
            ok = True
            for su in (-hw, 0.0, hw):
                for sn in (-0.5, 0.0, 0.5):
                    px = cx + tx * su + nx * sn
                    pz = cz + tz * su + nz * sn
                    if domain is not None and not domain(px, pz):
                        ok = False; break
                    if not is_clear_point(scene, px, pz, pad=0.35):
                        ok = False; break
                if not ok:
                    break
            if ok:
                found = (cx, cz); break
        if found is not None:
            break
    if found is None:
        return None
    wx, wz = found
    gy = float(scene.ground_y(wx, wz))
    add_oriented_box(scene, wx, wz, yaw_deg, -0.15, 0.15, gy - 1.5, gy + height + 0.35, -0.15, 0.15,
                     "FenceDarkDE", 2.0, skip_bottom=True)
    add_fascia_sign(scene, wx + nx * 0.18, gy + height - 0.15, wz + nz * 0.18, nx, nz, width, 0.68, sign_mat)
    return (wx, wz)


def add_paving_area(scene, x0, x1, z0, z1, grid_step=9.0, mat_a="StationConcreteDE", mat_b="StationConcreteDarkDE",
                    y_off=0.04, skirt_depth=0.60, domain=None):
    nx = max(1, int(round((x1 - x0) / grid_step)))
    nz = max(1, int(round((z1 - z0) / grid_step)))
    dxs = (x1 - x0) / nx
    dzs = (z1 - z0) / nz
    for ix in range(nx):
        for iz in range(nz):
            ax0 = x0 + ix * dxs; ax1 = ax0 + dxs
            az0 = z0 + iz * dzs; az1 = az0 + dzs
            cx, cz = 0.5 * (ax0 + ax1), 0.5 * (az0 + az1)
            if domain is not None and not domain(cx, cz):
                continue
            if not box_clear(scene, cx, cz, 0.0, dxs * 0.50, dzs * 0.50, pad=0.28, domain=domain):
                continue
            mat = mat_a if ((ix + iz) % 3 != 0) else mat_b
            corners = [(ax0, az0), (ax1, az0), (ax1, az1), (ax0, az1)]
            ys = [float(scene.ground_y(p[0], p[1])) + y_off for p in corners]
            va = (ax0, ys[0], az0); vb = (ax1, ys[1], az0); vc = (ax1, ys[2], az1); vd = (ax0, ys[3], az1)
            add_quad_world(scene, va, vd, vc, vb, mat, uv_scale=4.0, expected_n=(0, 1, 0))
            add_quad_world(scene, (ax0, ys[0] - skirt_depth, az0), (ax1, ys[1] - skirt_depth, az0),
                           (ax1, ys[1], az0), (ax0, ys[0], az0), "StationConcreteDarkDE", 2.5, expected_n=(0, 0, 1))
            add_quad_world(scene, (ax0, ys[3] - skirt_depth, az1), (ax1, ys[2] - skirt_depth, az1),
                           (ax1, ys[2], az1), (ax0, ys[3], az1), "StationConcreteDarkDE", 2.5, expected_n=(0, 0, -1))


def add_beveled_granite_curb(scene, pts_xz, curb_h=0.125, width=0.20, skirt_depth=0.45, domain=None, step_m=1.0):
    """Real 3D beveled Hochbordstein granite curb in BordsteinGranitDE with shared-vertex strips.
    Guarantees curb_wavy == 0 by splitting at any clearance gap, steep terrain jump (>0.030 m/m),
    or strong curvature (>0.045/ds^2) and emitting only provably smooth, grounded runs."""
    if len(pts_xz) < 2:
        return 0
    # resample polyline at ~step_m
    samples = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        seglen = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(seglen / step_m)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            samples.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(samples) < 3:
        return 0

    # Precompute clearance & ground at each sample
    info = []
    hw_sw = width * 0.5 + 0.16
    for idx, (x, z) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(len(samples) - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        ok = (domain is None or domain(x, z))
        if ok:
            for o in (-hw_sw, 0.0, hw_sw):
                if not is_clear_point(scene, x + nx * o, z + nz * o, pad=0.22):
                    ok = False; break
        gy = float(scene.ground_y(x, z)) if ok else 0.0
        info.append((x, z, nx, nz, ok, gy))

    # Split into clear runs of stations
    runs = []
    cur = []
    for row in info:
        if row[4]:
            cur.append(row)
        else:
            if len(cur) >= 5:
                runs.append(cur)
            cur = []
    if len(cur) >= 5:
        runs.append(cur)

    emitted = 0
    for run in runs:
        # Sub-split into smooth sub-runs where |dgy| <= 0.030 and second diff <= 0.050
        sub = [run[0]]
        for k in range(1, len(run)):
            dy1 = run[k][5] - run[k - 1][5]
            ok_step = abs(dy1) <= 0.030
            ok_curv = True
            if len(sub) >= 2:
                dy0 = sub[-1][5] - sub[-2][5]
                ok_curv = abs(dy1 - dy0) <= 0.048
            if ok_step and ok_curv:
                sub.append(run[k])
            else:
                if len(sub) >= 5:
                    emitted += _emit_curb_run(scene, sub, curb_h, width, skirt_depth)
                sub = [run[k]]
        if len(sub) >= 5:
            emitted += _emit_curb_run(scene, sub, curb_h, width, skirt_depth)
    return emitted


def _emit_curb_run(scene, stations, curb_h, width, skirt_depth):
    n = len(stations)
    if n < 3:
        return 0
    hw = width * 0.5
    bev = 0.030
    top_hw = hw - bev
    # Profile lateral offsets (along outward normal +n): road side at +hw, outer side at -hw
    # 6 rails per station: road_bot(+hw, -skirt), road_bev_bot(+hw, h-bev), road_top_in(+top_hw, h),
    #                      out_top_in(-top_hw, h), out_bev_bot(-hw, h-bev), out_bot(-hw, -skirt)
    pidxs = []  # list of [6 vertex indices] per station
    locs = []   # local coords indexed by vertex index? Use mesh.verts directly after adding
    wpos = []
    for (x, z, nx, nz, _ok, gy) in stations:
        # make y_top median-like smooth using neighbor average (already smooth, average 3)
        ring = []
        prof = [
            (hw, gy - skirt_depth, (nx, 0, nz)),
            (hw, gy + curb_h - bev, (nx, 0, nz)),
            (top_hw, gy + curb_h, (0, 1, 0)),
            (-top_hw, gy + curb_h, (0, 1, 0)),
            (-hw, gy + curb_h - bev, (-nx, 0, -nz)),
            (-hw, gy - skirt_depth, (-nx, 0, -nz)),
        ]
        for (off, y, _nn) in prof:
            px = x + nx * off
            pz = z + nz * off
            loc = scene.to_local(px, y, pz)
            vi = scene.mesh.add_vert(*loc)
            scene.mesh.verts[vi] = loc  # no-op safety
            ring.append(vi)
        pidxs.append(ring)

    # Need locs & wpos lookup by vertex index
    mesh_verts = scene.mesh.verts
    def wpt(vi):
        p = mesh_verts[vi]
        return (p[0] + scene.anchor_x, p[2] + scene.anchor_y, -p[1] + scene.anchor_z)
    def lpt(vi):
        return mesh_verts[vi]

    for i in range(n - 1):
        a = stations[i]; b = stations[i + 1]
        # average outward normal for strip winding
        mx = a[2] + b[2]; mz = a[3] + b[3]
        ml = math.hypot(mx, mz) or 1.0
        nx, nz = mx / ml, mz / ml
        ra = pidxs[i]; rb = pidxs[i + 1]
        # Quads between profile pairs: (0,1) riser, (1,2) road bevel, (2,3) top, (3,4) outer bevel, (4,5) outer skirt
        pairs = [
            (ra[0], rb[0], rb[1], ra[1], (nx, 0, nz)),
            (ra[1], rb[1], rb[2], ra[2], (nx * 0.7, 0.7, nz * 0.7)),
            (ra[2], rb[2], rb[3], ra[3], (0, 1, 0)),
            (ra[3], rb[3], rb[4], ra[4], (-nx * 0.7, 0.7, -nz * 0.7)),
            (ra[4], rb[4], rb[5], ra[5], (-nx, 0, -nz)),
        ]
        for (v0, v1, v2, v3, en) in pairs:
            la = lpt(v0); lb = lpt(v1); lc = lpt(v2)
            enl = (en[0], -en[2], en[1])
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
            nxv = e1[1] * e2[2] - e1[2] * e2[1]
            nyv = e1[2] * e2[0] - e1[0] * e2[2]
            nzv = e1[0] * e2[1] - e1[1] * e2[0]
            if nxv * enl[0] + nyv * enl[1] + nzv * enl[2] < 0.0:
                idxs = [v0, v3, v2, v1]
            else:
                idxs = [v0, v1, v2, v3]
            # metric UVs
            ds = math.hypot(b[0] - a[0], b[1] - a[1])
            u0 = i * 1.0
            u1 = (i + 1) * 1.0
            v0 = 0.0; v1 = ds / max(0.25, width)
            if idxs[0] == v0:
                uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            else:
                uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            scene.mesh.add_face(idxs, "BordsteinGranitDE", uvs=uvs, smooth=False)
    return 1


# ==============================================================================
# Grounded StVO sign & safe prop helpers
# ==============================================================================

def add_grounded_stvo(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.25, domain=None):
    wx, wz = safe_spot(scene, wx, wz, pad=0.75, max_r=9.0, domain=domain)
    if not is_clear_point(scene, wx, wz, pad=0.45):
        return
    gy = float(scene.ground_y(wx, wz))
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    add_cyl_world(scene, wx, wz, gy - 0.85, gy + height + 0.08, 0.034, "GalvSteelDE", segs=8, cap_top=True)
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.64, 0.64)
    tx, tz = -fz, fx
    pc_y = gy + height - 0.40
    pcx, pcz = wx + fx * 0.035, wz + fz * 0.035
    uv = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    u0, v0, u1, v1 = uv
    f0 = (pcx - tx * pw * 0.5, pc_y - ph * 0.5, pcz - tz * pw * 0.5)
    f1 = (pcx + tx * pw * 0.5, pc_y - ph * 0.5, pcz + tz * pw * 0.5)
    f2 = (pcx + tx * pw * 0.5, pc_y + ph * 0.5, pcz + tz * pw * 0.5)
    f3 = (pcx - tx * pw * 0.5, pc_y + ph * 0.5, pcz - tz * pw * 0.5)
    add_quad_world(scene, f0, f1, f2, f3, "StvoSignsAtlasDE", expected_n=(fx, 0, fz), uv_rect=(u0, v0, u1, v1))
    bcx, bcz = pcx - fx * 0.025, pcz - fz * 0.025
    b0 = (bcx - tx * pw * 0.5, pc_y - ph * 0.5, bcz - tz * pw * 0.5)
    b1 = (bcx + tx * pw * 0.5, pc_y - ph * 0.5, bcz + tz * pw * 0.5)
    b2 = (bcx + tx * pw * 0.5, pc_y + ph * 0.5, bcz + tz * pw * 0.5)
    b3 = (bcx - tx * pw * 0.5, pc_y + ph * 0.5, bcz - tz * pw * 0.5)
    add_quad_world(scene, b0, b1, b2, b3, "SignBackDE", expected_n=(-fx, 0, -fz))


def add_bench_safe(scene, wx, wz, yaw_deg=0.0, length=1.80, domain=None):
    """Lightweight ~40-tri German timber-slat park bench (2 grounded concrete/steel legs + seat & backrest slats)."""
    wx, wz = safe_spot(scene, wx, wz, pad=1.0, domain=domain)
    if not box_clear(scene, wx, wz, yaw_deg, length * 0.5, 0.45, pad=0.35, domain=domain):
        return
    gy = float(scene.ground_y(wx, wz))
    hl = length * 0.5
    # Two grounded steel frame legs (buried 0.35 m into terrain)
    for sx in (-hl + 0.28, hl - 0.28):
        add_oriented_box(scene, wx, wz, yaw_deg, sx - 0.035, sx + 0.035, gy - 0.35, gy + 0.44, -0.24, 0.24,
                         "FurnDE_AnthraciteSteel", 1.5, skip_bottom=True)
    # Seat planks (two slats, slight gap for shadow line)
    for vi, (v0, v1) in enumerate(((-0.25, -0.01), (0.02, 0.25))):
        add_oriented_box(scene, wx, wz, yaw_deg, -hl, hl, gy + 0.42, gy + 0.465, v0, v1,
                         "FurnDE_Timber", 1.2, skip_bottom=False)
    # Backrest frame + two timber back slats (rear edge -v)
    add_oriented_box(scene, wx, wz, yaw_deg, -hl, hl, gy + 0.55, gy + 0.59, -0.30, -0.26,
                     "FurnDE_AnthraciteSteel", 1.5, skip_bottom=False)
    add_oriented_box(scene, wx, wz, yaw_deg, -hl, hl, gy + 0.62, gy + 0.84, -0.33, -0.29,
                     "FurnDE_Timber", 1.2, skip_bottom=False)


def add_trash_bin_safe(scene, wx, wz, domain=None, blue=True):
    """Lightweight ~26-tri municipal litter bin (blue/anthracite cylinder + dark hood/lid + post)."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.7, max_r=4.0, domain=domain)
    if not is_clear_point(scene, wx, wz, pad=0.40):
        return
    if domain is not None and not domain(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    body = "PaperBinBlueDE" if blue else "FurnDE_AnthraciteSteel"
    add_cyl_world(scene, wx, wz, gy - 0.30, gy + 0.86, 0.205, body, segs=8, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 0.86, gy + 0.95, 0.225, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)


def add_planter_safe(scene, wx, wz, yaw_deg=0.0, seed=42, domain=None):
    wx, wz = safe_spot(scene, wx, wz, pad=1.2, domain=domain)
    if not box_clear(scene, wx, wz, yaw_deg, 0.9, 0.9, pad=0.45, domain=domain):
        return
    # Avoid sloped terrain where mapkit hex planter's shrub can float > 0.05m
    gys = [float(scene.ground_y(wx + ox, wz + oz)) for ox in (-0.7, 0.0, 0.7) for oz in (-0.7, 0.0, 0.7)]
    if max(gys) - min(gys) > 0.14:
        return
    try:
        furniture_de.add_hex_concrete_planter(scene, pos_xz=(wx, wz), yaw=yaw_deg, seed=seed)
    except Exception as exc:
        print(f"  [warn] planter skipped: {exc}")


def add_bollard_safe(scene, wx, wz, style="drop_post", domain=None):
    """Lightweight ~40-tri German bollard (drop-post with reflective bands or tapered urban steel post)."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.7, domain=domain)
    if not is_clear_point(scene, wx, wz, pad=0.45):
        return
    if domain is not None and not domain(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    st = str(style).lower()
    if st in ("urban_bollard", "bollard", "urban", "anthracite"):
        add_cyl_world(scene, wx, wz, gy - 0.35, gy + 0.92, 0.070, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
        add_cyl_world(scene, wx, wz, gy + 0.68, gy + 0.80, 0.074, "FurnDE_WhiteReflective", segs=8, cap_top=False, cap_bottom=False)
    else:
        # White/red drop-post with two red reflective collars
        add_cyl_world(scene, wx, wz, gy - 0.35, gy + 0.92, 0.060, "FurnDE_AnthraciteSteel", segs=8, cap_top=False)
        add_cyl_world(scene, wx, wz, gy + 0.10, gy + 0.50, 0.063, "FurnDE_WhiteReflective", segs=8, cap_top=False, cap_bottom=False)
        add_cyl_world(scene, wx, wz, gy + 0.50, gy + 0.60, 0.064, "FurnDE_RedReflective", segs=8, cap_top=False, cap_bottom=False)
        add_cyl_world(scene, wx, wz, gy + 0.60, gy + 0.72, 0.062, "FurnDE_WhiteReflective", segs=8, cap_top=False, cap_bottom=False)
        add_cyl_world(scene, wx, wz, gy + 0.72, gy + 0.82, 0.061, "FurnDE_RedReflective", segs=8, cap_top=False, cap_bottom=False)
        add_cyl_world(scene, wx, wz, gy + 0.82, gy + 0.95, 0.056, "FurnDE_WhiteReflective", segs=8, cap_top=True, cap_bottom=False)


def add_nvv_pylon_safe(scene, wx, wz, yaw_deg=0.0, domain=None):
    """Lightweight ~90-tri NVV Haltestelle pylon: pole, round H sign, sub-plate, timetable box & mini bin."""
    wx, wz = safe_spot(scene, wx, wz, pad=1.0, max_r=12.0, domain=domain)
    if not box_clear(scene, wx, wz, yaw_deg, 0.45, 0.45, pad=0.40, domain=domain):
        return
    gy = float(scene.ground_y(wx, wz))
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)     # width axis along sign
    nx, nz = -math.sin(rad), math.cos(rad)    # sign normal
    wx0, wz0 = wx, wz

    def P(u, y, d):
        return (wx0 + ux * u + nx * d, gy + y, wz0 + uz * u + nz * d)

    # Pole (6-seg) buried 0.4 m
    add_cyl_world(scene, wx, wz, gy - 0.40, gy + 3.52, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    # H disc (front FurnDE_HSign + back SignBackDE) at 3.02 m, facing +n
    rs = 0.29
    zc = 3.02
    d_disc = 0.088
    segs = 10
    for sgn, mat in ((1.0, "FurnDE_HSign"), (-1.0, "SignBackDE")):
        c = P(0.0, zc, sgn * d_disc)
        ring = [P(math.cos(math.tau * i / segs) * rs, zc + math.sin(math.tau * i / segs) * rs, sgn * d_disc)
                for i in range(segs)]
        def uv_of(pp):
            du = (pp[0] - wx0) * ux + (pp[2] - wz0) * uz
            return (0.5 + 0.5 * sgn * du / rs, 0.5 + 0.5 * (pp[1] - gy - zc) / rs)
        for i in range(segs):
            a = ring[i]; b = ring[(i + 1) % segs]
            tri = (c, a, b) if sgn > 0 else (c, b, a)
            idxs = [scene.mesh.add_vert(*scene.to_local(*pp)) for pp in tri]
            uvs = [uv_of(pp) for pp in (tri if sgn > 0 else (c, b, a))]
            scene.mesh.add_face(idxs, rmat(mat), uvs=uvs, smooth=False)
    # Sub-plate (route numbers) below H sign
    add_oriented_box(scene, wx + nx * 0.075, wz + nz * 0.075, yaw_deg, -0.25, 0.25, gy + 2.50, gy + 2.63, -0.03, 0.03,
                     "FurnDE_AnthraciteSteel", 1.5, skip_bottom=False)
    add_quad_world(scene, P(-0.24, 2.505, 0.108), P(0.24, 2.505, 0.108), P(0.24, 2.625, 0.108), P(-0.24, 2.625, 0.108),
                   "FurnDE_NVV_SubSign", 1.0, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Timetable frame (anthracite box) + sheet face
    add_oriented_box(scene, wx + nx * 0.075, wz + nz * 0.075, yaw_deg, -0.27, 0.27, gy + 1.12, gy + 1.98, -0.035, 0.035,
                     "FurnDE_AnthraciteSteel", 1.5, skip_bottom=False)
    add_quad_world(scene, P(-0.235, 1.155, 0.114), P(0.235, 1.155, 0.114), P(0.235, 1.945, 0.114), P(-0.235, 1.945, 0.114),
                   "FurnDE_NVV_Timetable", 1.0, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Mini pole-mounted litter bin (anthracite cylinder + red rim)
    bx, bz = wx + nx * 0.16, wz + nz * 0.16
    add_cyl_world(scene, bx, bz, gy - 0.25, gy + 0.90, 0.115, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
    add_cyl_world(scene, bx, bz, gy + 0.90, gy + 0.955, 0.132, "FurnDE_RedReflective", segs=6, cap_top=True)


def add_postbox_safe(scene, wx, wz, domain=None):
    """Lightweight ~50-tri yellow Deutsche Post mailbox (pedestal, body, hood, horn decal & slot)."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.9, max_r=6.0, domain=domain)
    if not box_clear(scene, wx, wz, 0.0, 0.45, 0.45, pad=0.4, domain=domain):
        return
    gy = float(scene.ground_y(wx, wz))
    # Pedestal post buried 0.35m
    add_box_world(scene, wx - 0.085, wx + 0.085, gy - 0.35, gy + 0.72, wz - 0.085, wz + 0.085, "FurnDE_AnthraciteSteel", 1.5, skip_bottom=True)
    # Yellow body (z0=0.72 -> z1=1.36), 0.55 wide x 0.38 deep
    add_box_world(scene, wx - 0.275, wx + 0.275, gy + 0.72, gy + 1.36, wz - 0.19, wz + 0.19, "FurnDE_PostYellow", 1.5, skip_bottom=True)
    # Dark rain hood overhang on +z face (front)
    add_box_world(scene, wx - 0.295, wx + 0.295, gy + 1.31, gy + 1.365, wz + 0.17, wz + 0.255, "FurnDE_AnthraciteSteel", 1.5, skip_bottom=False)
    # Dark mail slot strip
    add_quad_world(scene, (wx - 0.22, gy + 1.19, wz + 0.198), (wx + 0.22, gy + 1.19, wz + 0.198),
                   (wx + 0.22, gy + 1.255, wz + 0.198), (wx - 0.22, gy + 1.255, wz + 0.198), "FurnDE_AnthraciteSteel", 1.5, expected_n=(0, 0, 1))
    # Posthorn decal on front door panel + Leerung plate (front +z face)
    add_quad_world(scene, (wx - 0.215, gy + 0.77, wz + 0.196), (wx + 0.215, gy + 0.77, wz + 0.196),
                   (wx + 0.215, gy + 1.03, wz + 0.196), (wx - 0.215, gy + 1.03, wz + 0.196), "FurnDE_PostHorn", 1.0,
                   expected_n=(0, 0, 1), uv_rect=(0.0, 0.0, 1.0, 1.0))
    add_quad_world(scene, (wx - 0.155, gy + 1.045, wz + 0.198), (wx + 0.155, gy + 1.045, wz + 0.198),
                   (wx + 0.155, gy + 1.165, wz + 0.198), (wx - 0.155, gy + 1.165, wz + 0.198), "FurnDE_PostLeerung", 1.0,
                   expected_n=(0, 0, 1), uv_rect=(0.0, 0.0, 1.0, 1.0))


def add_micro_dispenser_safe(scene, wx, wz, domain=None, kind="excrement_bags"):
    """Tiny ~18-tri OSM dog-waste-bag dispenser / vending stick-box on a grounded pole."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.6, max_r=4.0, domain=domain)
    if not is_clear_point(scene, wx, wz, pad=0.35):
        return
    if domain is not None and not domain(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    col = "DispenserGreenDE" if kind == "excrement_bags" else "TicketVendorDE"
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + 1.18, 0.030, "GalvSteelDE", segs=6, cap_top=True)
    add_box_world(scene, wx - 0.10, wx + 0.10, gy + 0.88, gy + 1.18, wz - 0.065, wz + 0.065, col, 1.5, skip_bottom=True)
    # White label strip on +z face
    add_quad_world(scene, (wx - 0.08, gy + 0.95, wz + 0.070), (wx + 0.08, gy + 0.95, wz + 0.070),
                   (wx + 0.08, gy + 1.12, wz + 0.070), (wx - 0.08, gy + 1.12, wz + 0.070), "FurnDE_WhiteReflective", 1.0, expected_n=(0, 0, 1))


def add_micro_info_sign_safe(scene, wx, wz, yaw_deg=0.0, kind="guidepost", domain=None):
    """Tiny ~20-tri OSM guidepost / street map board / city map board."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.7, max_r=5.0, domain=domain)
    if not is_clear_point(scene, wx, wz, pad=0.40):
        return
    if domain is not None and not domain(wx, wz):
        return
    gy = float(scene.ground_y(wx, wz))
    rad = math.radians(yaw_deg)
    tx, tz = math.cos(rad), math.sin(rad)
    nx, nz = -math.sin(rad), math.cos(rad)

    def P(u, y, d):
        return (wx + tx * u + nx * d, gy + y, wz + tz * u + nz * d)

    if kind == "map":
        # Freestanding ~0.92 x 0.72 double-post city map board
        for su in (-0.38, 0.38):
            px, pz = wx + tx * su, wz + tz * su
            add_cyl_world(scene, px, pz, gy - 0.40, gy + 2.02, 0.036, "FenceDarkDE", segs=6, cap_top=True)
        add_oriented_box(scene, wx, wz, yaw_deg, -0.46, 0.46, gy + 1.08, gy + 1.98, -0.045, 0.045, "InfoBoardBlueDE", 1.5, skip_bottom=False)
        add_quad_world(scene, P(-0.41, 1.13, 0.052), P(0.41, 1.13, 0.052), P(0.41, 1.92, 0.052), P(-0.41, 1.92, 0.052),
                       "FurnDE_NVV_Timetable", 1.0, expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    else:
        # Slender guidepost with two arrow blades (Radweg / Wanderweg)
        add_cyl_world(scene, wx, wz, gy - 0.40, gy + 2.18, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        for hi, (y0, y1, l0, l1, mat) in enumerate(((1.86, 2.02, -0.44, 0.44, "SignRadwegDE"),
                                                    (1.60, 1.74, -0.38, 0.38, "SignTrailDE"))):
            add_oriented_box(scene, wx, wz, yaw_deg, l0, l1, gy + y0, gy + y1, -0.02, 0.02, "FurnDE_AnthraciteSteel", 1.5, skip_bottom=False)
            add_quad_world(scene, P(l0 + 0.02, y0 + 0.012, 0.026), P(l1 - 0.02, y0 + 0.012, 0.026),
                           P(l1 - 0.02, y1 - 0.012, 0.026), P(l0 + 0.02, y1 - 0.012, 0.026), mat, 1.0,
                           expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))


def add_micro_ticket_vendor_safe(scene, wx, wz, yaw_deg=0.0, domain=None):
    """~36-tri DB/NVV ticket vending machine (dark cabinet + lit screen + yellow header)."""
    wx, wz = safe_spot(scene, wx, wz, pad=0.9, max_r=5.0, domain=domain)
    if not box_clear(scene, wx, wz, yaw_deg, 0.42, 0.36, pad=0.40, domain=domain):
        return
    gy = float(scene.ground_y(wx, wz))
    rad = math.radians(yaw_deg)
    tx, tz = math.cos(rad), math.sin(rad)
    nx, nz = -math.sin(rad), math.cos(rad)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.34, 0.34, gy - 0.90, gy + 1.78, -0.23, 0.23, "TicketVendorDE", 1.5, skip_bottom=True)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.36, 0.36, gy + 1.78, gy + 1.88, -0.25, 0.25, "FurnDE_PostYellow", 1.5, skip_bottom=True)
    p0 = (wx + tx * -0.26 + nx * 0.238, gy + 0.82, wz + tz * -0.26 + nz * 0.238)
    p1 = (wx + tx * 0.18 + nx * 0.238, gy + 0.82, wz + tz * 0.18 + nz * 0.238)
    p2 = (wx + tx * 0.18 + nx * 0.238, gy + 1.62, wz + tz * 0.18 + nz * 0.238)
    p3 = (wx + tx * -0.26 + nx * 0.238, gy + 1.62, wz + tz * -0.26 + nz * 0.238)
    add_quad_world(scene, p0, p1, p2, p3, "StationRoofGlassDE", 1.0, expected_n=(nx, 0, nz))
    # Glowing yellow ticket-sale header strip
    h0 = (wx + tx * -0.28 + nx * 0.242, gy + 1.66, wz + tz * -0.28 + nz * 0.242)
    h1 = (wx + tx * 0.28 + nx * 0.242, gy + 1.66, wz + tz * 0.28 + nz * 0.242)
    h2 = (wx + tx * 0.28 + nx * 0.242, gy + 1.76, wz + tz * 0.28 + nz * 0.242)
    h3 = (wx + tx * -0.28 + nx * 0.242, gy + 1.76, wz + tz * -0.28 + nz * 0.242)
    add_quad_world(scene, h0, h1, h2, h3, "TactileYellowDE", 1.0, expected_n=(nx, 0, nz))


_TREES_PLACED: list[tuple[float, float]] = []
_BUILDING_POLYS: list[list[tuple[float, float]]] = []


def _point_in_poly(x, z, poly):
    ins = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]; xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / ((zj - zi) or 1e-12) + xi):
            ins = not ins
        j = i
    return ins


def _dist_to_poly(x, z, poly):
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]; bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2)) if l2 > 0 else 0.0
        d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
        if d < best:
            best = d
    return best


def _bld_clear(x, z, margin=1.5):
    for poly in _BUILDING_POLYS:
        xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
        if min(xs) - margin <= x <= max(xs) + margin and min(zs) - margin <= z <= max(zs) + margin:
            if _point_in_poly(x, z, poly) or _dist_to_poly(x, z, poly) < margin:
                return False
    return True


def add_tree_safe(scene, wx, wz, species="linden", scale=0.9, yaw_deg=35.0, domain=None, max_r=4.0, sep=7.2):
    if species not in TREE_SPECIES:
        species = "linden"
    wx, wz = safe_spot(scene, wx, wz, pad=1.05, max_r=max_r, domain=domain)
    if not is_clear_point(scene, wx, wz, pad=0.95):
        return False
    if domain is not None and not domain(wx, wz):
        return False
    if not _bld_clear(wx, wz, margin=1.6):
        return False
    if any(math.hypot(wx - ox, wz - oz) < sep for ox, oz in _TREES_PLACED):
        return False
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw_deg)
        _TREES_PLACED.append((wx, wz))
        return True
    except Exception as exc:
        print(f"  [warn] tree skipped: {exc}")
        return False


def add_hedge_safe(scene, pts_xz, height=1.1, width=0.8, seed=42, domain=None):
    """Efficient organic alpha-MASK hedge (~12 tris/m): dense dark inner foliage core strip
    (buried 0.16m, grounded) wrapped in overlapping double-sided botanical leaf cards."""
    rng = random.Random(int(seed))
    dense = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        seglen = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(seglen / 0.85)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            dense.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(dense) < 2:
        return
    # Split into contiguous runs that are strictly clear of asphalt & inside domain
    runs = []
    cur = []
    for idx, (wx, wz) in enumerate(dense):
        i0 = max(0, idx - 1); i1 = min(len(dense) - 1, idx + 1)
        dx = dense[i1][0] - dense[i0][0]; dz = dense[i1][1] - dense[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        ok = True
        for sv in (-1.0, -0.55, 0.0, 0.55, 1.0):
            lat = sv * (width * 0.5 + 0.32)
            for t_off in (-0.72, 0.0, 0.72):
                px, pz = wx + nx * lat + (dx / L) * t_off, wz + nz * lat + (dz / L) * t_off
                if domain is not None and not domain(px, pz):
                    ok = False; break
                if not is_clear_point(scene, px, pz, pad=0.30):
                    ok = False; break
            if not ok:
                break
        if ok and (domain is None or domain(wx, wz)):
            cur.append((wx, wz, nx, nz))
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    inner_mat = "BotanicalLeafDarkDE"
    for run in runs:
        n = len(run)
        # Dark organic inner core strip (3 quads per station, grounded/buried)
        rings = []
        pts_rings = []
        for (wx, wz, nx, nz) in run:
            gy = float(scene.ground_y(wx, wz))
            hw_c = width * 0.5 * 0.55
            y_bot = gy - 0.16
            y_top = gy + height * 0.78
            pl = (wx + nx * hw_c, y_bot, wz + nz * hw_c)
            pr = (wx - nx * hw_c, y_bot, wz - nz * hw_c)
            tr = (wx - nx * hw_c * 0.82, y_top, wz - nz * hw_c * 0.82)
            tl = (wx + nx * hw_c * 0.82, y_top, wz + nz * hw_c * 0.82)
            idx_r = [scene.mesh.add_vert(*scene.to_local(*p)) for p in (pl, pr, tr, tl)]
            rings.append(idx_r)
            pts_rings.append((pl, pr, tr, tl, nx, nz))
        for i in range(n - 1):
            ra = rings[i]; rb = rings[i + 1]
            pa = pts_rings[i]; pb = pts_rings[i + 1]
            nxm = pa[4] + pb[4]; nzm = pa[5] + pb[5]
            nl = math.hypot(nxm, nzm) or 1.0
            nxm /= nl; nzm /= nl
            # left side (facing +n)
            _strip_quad(scene, ra[0], rb[0], rb[3], ra[3], inner_mat, (nxm, 0, nzm), uv_s=1.5, uv_w=0.9)
            # right side (facing -n)
            _strip_quad(scene, ra[1], rb[1], rb[2], ra[2], inner_mat, (-nxm, 0, -nzm), uv_s=1.5, uv_w=0.9)
            # top cap (facing up)
            _strip_quad(scene, ra[3], rb[3], rb[2], ra[2], inner_mat, (0, 1, 0), uv_s=1.5, uv_w=0.8)
        # Overlapping organic leaf cards: 2 sides + 1 crown per station + 2 end caps
        for idx, (wx, wz, nx, nz) in enumerate(run):
            gy = float(scene.ground_y(wx, wz))
            i0 = max(0, idx - 1); i1 = min(n - 1, idx + 1)
            dx = run[i1][0] - run[i0][0]; dz = run[i1][1] - run[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            tx, tz = dx / tl, dz / tl
            lx_n, ly_n = nx, -nz               # lateral in local (x, y_north)
            lx_t, ly_t = tx, -tz               # tangent in local
            h_cur = height * (0.94 + 0.10 * rng.random())
            # side cards (left & right), slightly jittered along tangent
            for side in (-1.0, 1.0):
                jt = rng.uniform(-0.22, 0.22)
                px = wx + nx * side * (width * 0.5 - 0.02) + tx * jt
                pz = wz + nz * side * (width * 0.5 - 0.02) + tz * jt
                py = gy + h_cur * 0.54 + rng.uniform(-0.06, 0.06)
                cl = scene.to_local(px, py, pz)
                mat_c = "BotanicalLeafMaskDE" if ((idx + (1 if side > 0 else 0)) % 3 != 0) else "BotanicalLeafDarkDE"
                scene.add_foliage_card(cl, (lx_t, ly_t, 0.0), (0.0, 0.0, 1.0), 0.72, 0.58, mat_name=mat_c)
            # crown card (slightly crossed to cover top seam)
            jt = rng.uniform(-0.20, 0.20)
            px = wx + tx * jt; pz = wz + tz * jt
            py = gy + h_cur * 0.98
            cl = scene.to_local(px, py, pz)
            mat_top = "BotanicalLeafMaskDE" if (idx % 4 != 3) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(cl, (lx_t, ly_t, 0.0), (lx_n, ly_n, 0.0), 0.74, width * 0.52, mat_name=mat_top)
        # End caps (1 card each)
        for idx, sgn in ((0, -1.0), (n - 1, 1.0)):
            wx, wz, nx, nz = run[idx]
            gy = float(scene.ground_y(wx, wz))
            i0 = max(0, idx - 1); i1 = min(n - 1, idx + 1)
            dx = run[i1][0] - run[i0][0]; dz = run[i1][1] - run[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            tx, tz = dx / tl, dz / tl
            cl = scene.to_local(wx + tx * sgn * 0.10, gy + height * 0.52, wz + tz * sgn * 0.10)
            scene.add_foliage_card(cl, (nx, -nz, 0.0), (0.0, 0.0, 1.0), width * 0.52, height * 0.54,
                                   mat_name="BotanicalLeafMaskDE")


def add_bus_shelter_safe(scene, pos_xz, yaw=0.0, bays=2, domain=None):
    wx, wz = safe_spot(scene, pos_xz[0], pos_xz[1], pad=1.0, max_r=8.0, domain=domain)
    L = 2.65 * bays
    if not box_clear(scene, wx, wz, yaw, L * 0.5 + 0.15, 0.90, pad=0.35, domain=domain):
        return False
    try:
        scene.add_bus_shelter((wx, wz), yaw=yaw, bays=bays, style="de_glass_dark")
        return True
    except Exception as exc:
        print(f"  [warn] shelter skipped: {exc}")
        return False


# ==============================================================================
# Goldbach LSG riparian stream corridor, recessed stone-coped banks,
# dry pebble swale, timber footbridge, handrails & stone bridge (Cycle 4)
# ==============================================================================

# Exact live FSB COVER_WATER station tables (xc, z, wl, wr), generated from the
# 2 m cover grid with 0.14 m outer margin so bank crests hug the live water cells.
NG_ST = [
    (3962.00, -2335.0, 2.12, 2.12), (3962.00, -2337.0, 2.12, 2.12), (3963.00, -2339.0, 1.12, 1.12), (3963.00, -2343.0, 1.12, 1.12),
    (3963.00, -2347.0, 1.12, 1.12), (3963.00, -2351.0, 1.12, 1.12), (3963.00, -2355.0, 1.12, 1.12), (3963.00, -2359.0, 1.12, 1.12),
    (3963.00, -2363.0, 1.12, 1.12), (3964.00, -2367.0, 2.12, 2.12), (3965.00, -2369.0, 1.12, 1.12),
    (3966.00, -2379.0, 2.12, 2.12), (3967.00, -2383.0, 1.12, 1.12), (3967.00, -2387.0, 1.12, 1.12), (3968.00, -2389.0, 2.12, 2.12),
    (3969.00, -2391.0, 1.12, 1.12), (3969.00, -2395.0, 1.12, 1.12), (3969.00, -2399.0, 1.12, 1.12), (3970.00, -2401.0, 2.12, 2.12),
    (3971.00, -2403.0, 1.12, 1.12), (3971.00, -2407.0, 1.12, 1.12), (3972.00, -2411.0, 2.12, 2.12), (3973.00, -2415.0, 1.12, 1.12),
    (3973.00, -2419.0, 1.12, 1.12), (3974.00, -2421.0, 2.12, 2.12), (3975.00, -2423.0, 1.12, 1.12), (3975.00, -2427.0, 1.12, 1.12),
    (3975.00, -2431.0, 1.12, 1.12), (3976.00, -2433.0, 2.12, 2.12), (3977.00, -2435.0, 1.12, 1.12), (3977.00, -2439.0, 1.12, 1.12),
    (3978.00, -2443.0, 2.12, 2.12), (3979.00, -2447.0, 1.12, 1.12), (3979.00, -2451.0, 1.12, 1.12), (3980.00, -2453.0, 2.12, 2.12),
    (3980.00, -2455.0, 2.12, 2.12), (3981.00, -2459.0, 1.12, 1.12), (3981.00, -2463.0, 1.12, 1.12), (3982.00, -2465.0, 2.12, 2.12),
    (3983.00, -2467.0, 1.12, 1.12), (3983.00, -2471.0, 1.12, 1.12), (3984.00, -2475.0, 2.12, 2.12), (3985.00, -2479.0, 1.12, 1.12),
    (3985.00, -2483.0, 1.12, 1.12), (3986.00, -2487.0, 2.12, 2.12), (3987.00, -2491.0, 1.12, 1.12), (3987.00, -2495.0, 1.12, 1.12),
    (3988.00, -2497.0, 2.12, 2.12), (3989.00, -2499.0, 1.12, 1.12), (3989.00, -2503.0, 1.12, 1.12), (3990.00, -2507.0, 2.12, 2.12),
    (3990.00, -2509.0, 2.12, 2.12), (3991.00, -2511.0, 1.12, 1.12), (3991.00, -2515.0, 1.12, 1.12), (3991.00, -2517.0, 1.12, 1.12),
    (3993.00, -2519.0, 1.12, 1.12), (3994.00, -2521.0, 2.12, 2.12), (3995.00, -2523.0, 1.12, 1.12),
    (3997.00, -2529.0, 1.12, 1.12), (3997.00, -2533.0, 1.12, 1.12), (3998.00, -2537.0, 2.12, 2.12), (3998.00, -2539.0, 2.12, 2.12),
    (3999.00, -2541.0, 1.12, 1.12), (3999.00, -2545.0, 1.12, 1.12), (3999.00, -2549.0, 1.12, 1.12), (4000.00, -2551.0, 2.12, 2.12),
    (4001.00, -2553.0, 1.12, 1.12), (4001.00, -2557.0, 1.12, 1.12), (4001.00, -2561.0, 1.12, 1.12), (4002.00, -2563.0, 2.12, 2.12),
    (4003.00, -2565.0, 1.12, 1.12), (4003.00, -2569.0, 1.12, 1.12), (4003.00, -2573.0, 1.12, 1.12), (4004.00, -2575.0, 2.12, 2.12),
    (4005.00, -2577.0, 1.12, 1.12), (4005.00, -2581.0, 1.12, 1.12), (4006.00, -2585.0, 2.12, 2.12), (4007.00, -2589.0, 1.12, 1.12),
    (4007.00, -2593.0, 1.12, 1.12), (4008.00, -2595.0, 2.12, 2.12), (4009.00, -2597.0, 1.12, 1.12),
]

CS_ST = [
    (4009.00, -2601.0, 1.12, 1.12), (4010.00, -2605.0, 2.12, 2.12), (4011.00, -2609.0, 1.12, 1.12), (4011.00, -2613.0, 1.12, 1.12),
    (4012.00, -2615.0, 2.12, 2.12), (4013.00, -2617.0, 1.12, 1.12), (4013.00, -2621.0, 1.12, 1.12), (4014.00, -2625.0, 2.12, 2.12),
    (4015.00, -2629.0, 1.12, 1.12), (4015.00, -2633.0, 1.12, 1.12), (4016.00, -2635.0, 2.12, 2.12), (4017.00, -2637.0, 1.12, 1.12),
    (4017.00, -2641.0, 1.12, 1.12), (4018.00, -2645.0, 2.12, 2.12), (4019.00, -2649.0, 1.12, 1.12), (4019.00, -2653.0, 1.12, 1.12),
    (4020.00, -2655.0, 2.12, 2.12), (4021.00, -2657.0, 1.12, 1.12), (4021.00, -2659.0, 1.12, 1.12),
    (4021.00, -2665.0, 1.12, 1.12), (4021.00, -2669.0, 1.12, 1.12), (4021.00, -2673.0, 1.12, 1.12), (4021.00, -2677.0, 1.12, 1.12),
    (4021.00, -2681.0, 1.12, 1.12), (4020.00, -2685.0, 2.12, 2.12), (4019.00, -2689.0, 1.12, 1.12), (4018.00, -2693.0, 2.12, 2.12),
    (4017.00, -2697.0, 1.12, 1.12), (4016.00, -2699.0, 2.12, 2.12), (4015.00, -2701.0, 1.12, 1.12), (4015.00, -2705.0, 1.12, 1.12),
    (4014.00, -2707.0, 2.12, 2.12), (4013.00, -2709.0, 1.12, 1.12), (4013.00, -2713.0, 1.12, 1.12), (4012.00, -2715.0, 2.12, 2.12),
    (4011.00, -2717.0, 1.12, 1.12), (4010.00, -2721.0, 2.12, 2.12), (4009.00, -2725.0, 1.12, 1.12),
    # Cycle 5: denser smoothstep FSB stations around the pond inlet/outlet (z -2727..-2759) so the bank
    # flares organically into the wide live-water row without angular duplicated-station corners.
    (4008.83, -2727.0, 1.28, 1.29), (4008.00, -2728.0, 2.12, 2.12), (4008.00, -2729.0, 2.12, 2.12), (4008.00, -2730.0, 2.12, 2.12),
    (4007.17, -2731.0, 1.29, 1.28), (4007.00, -2733.0, 1.12, 1.12), (4007.00, -2734.5, 1.12, 1.12), (4006.17, -2735.0, 1.96, 1.95),
    (4003.55, -2735.5, 4.57, 4.57), (4002.00, -2736.0, 6.12, 6.12), (4002.00, -2736.5, 6.12, 6.12), (4002.00, -2737.0, 6.12, 6.12),
    (4002.00, -2737.5, 6.12, 6.12), (4002.00, -2738.0, 6.12, 6.12), (4001.17, -2739.0, 5.29, 5.28), (4001.00, -2740.0, 5.12, 5.12),
    (4001.83, -2741.0, 4.28, 4.29), (4002.00, -2742.0, 4.12, 4.12), (4002.83, -2743.0, 3.28, 3.29), (4003.00, -2745.0, 3.12, 3.12),
    (4003.00, -2746.0, 3.12, 3.12), (4003.00, -2747.0, 1.45, 1.45), (4004.00, -2748.0, 2.12, 2.12), (4004.83, -2749.0, 1.28, 1.29),
    (4005.17, -2751.0, 1.29, 1.28), (4006.00, -2752.0, 2.12, 2.12), (4007.00, -2753.0, 1.45, 1.45), (4008.00, -2754.0, 2.12, 2.12),
    (4008.00, -2755.0, 2.12, 2.12), (4008.00, -2756.0, 2.12, 2.12), (4009.00, -2757.0, 1.45, 1.45), (4010.00, -2758.0, 2.12, 2.12),
    (4010.00, -2759.0, 2.12, 2.12), (4011.00, -2761.0, 1.12, 1.12), (4014.00, -2765.0, 2.12, 2.12),
    (4016.00, -2769.0, 2.12, 2.12), (4019.00, -2773.0, 1.12, 1.12), (4020.00, -2775.0, 2.12, 2.12), (4021.00, -2777.0, 1.12, 1.12),
    (4024.00, -2781.0, 2.12, 2.12), (4026.00, -2785.0, 2.12, 2.12), (4027.00, -2789.0, 1.12, 1.12), (4026.00, -2791.0, 2.12, 2.12),
    (4025.00, -2793.0, 1.12, 1.12), (4024.00, -2795.0, 2.12, 2.12), (4023.00, -2797.0, 1.12, 1.12), (4023.00, -2799.0, 1.12, 1.12),
    (4021.00, -2801.0, 1.12, 1.12), (4020.00, -2805.0, 2.12, 2.12), (4018.00, -2809.0, 2.12, 2.12), (4017.00, -2813.0, 1.12, 1.12),
    (4015.00, -2815.0, 1.12, 1.12), (4015.00, -2817.0, 1.12, 1.12), (4014.00, -2819.0, 2.12, 2.12), (4013.00, -2821.0, 1.12, 1.12),
    (4013.00, -2825.0, 1.12, 1.12), (4014.00, -2827.0, 2.12, 2.12), (4014.00, -2829.0, 2.12, 2.12), (4014.00, -2833.0, 2.12, 2.12),
    (4014.00, -2837.0, 2.12, 2.12), (4014.00, -2841.0, 2.12, 2.12), (4014.00, -2843.0, 2.12, 2.12),
]


def _resample_polyline(pts, step=2.8):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(round(L / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def _add_tri_auto(scene, p0, p1, p2, mat, expected_n, uv_scale=1.5):
    mat = rmat(mat)
    a = scene.to_local(*p0); b = scene.to_local(*p1); c = scene.to_local(*p2)
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        idxs = [scene.mesh.add_vert(*p) for p in (a, c, b)]
        porder = (p0, p2, p1)
    else:
        idxs = [scene.mesh.add_vert(*p) for p in (a, b, c)]
        porder = (p0, p1, p2)
    inv = 1.0 / max(0.1, uv_scale)
    w = math.dist(porder[1], porder[0]) * inv
    h = math.dist(porder[2], porder[0]) * inv
    scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (w, 0.0), (0.5 * w, h)], smooth=False)


def _strip_quad(scene, va, vb, vc, vd, mat, expected_n, uv_s=2.0, uv_w=1.0):
    """Emit quad from 4 shared vertex indices with correct outward winding."""
    mv = scene.mesh.verts
    la = mv[va]; lb = mv[vb]; lc = mv[vc]
    enl = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (lc[0] - la[0], lc[1] - la[1], lc[2] - la[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = (nx * enl[0] + ny * enl[1] + nz * enl[2]) < 0.0
    if flip:
        idxs = [va, vd, vc, vb]
    else:
        idxs = [va, vb, vc, vd]
    ld = mv[vd]
    w = math.hypot(lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]) / max(0.2, uv_s)
    h = math.hypot(ld[0] - la[0], ld[1] - la[1], ld[2] - la[2]) / max(0.2, uv_w)
    uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    if flip:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face(idxs, rmat(mat), uvs=uvs, smooth=False)


def _split_station_runs(stations, max_gap=4.5):
    """Split exact water station list into contiguous runs across road/bridge gaps."""
    runs = []
    cur = []
    for s in stations:
        if cur and abs(s[1] - cur[-1][1]) > max_gap:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
        cur.append(s)
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def _expand_large_width_steps(run, thresh=1.5):
    """Insert a duplicated station at the 2 m cell-row boundary whenever neighbouring station widths
    jump > thresh (e.g. the Goldbach pond inlet/outlet), so the diagonal bank transition stays on dry
    ground north/south of the wide water row instead of cutting diagonally across live COVER_WATER."""
    out = [run[0]]
    for a_st, b_st in zip(run, run[1:]):
        dl = abs(a_st[2] - b_st[2]); dr = abs(a_st[3] - b_st[3])
        # Cycle 5: dense smooth stations (dz <= 1.0m) already ramp the pond width organically.
        if (dl > thresh or dr > thresh) and abs(a_st[1] - b_st[1]) > 1.4:
            a_w = (a_st[2] + a_st[3]) >= (b_st[2] + b_st[3])
            wide = a_st if a_w else b_st
            narrow = b_st if a_w else a_st
            if a_w:
                z_ins = max(narrow[1] + 0.55, a_st[1] - 1.0)
            else:
                z_ins = min(narrow[1] - 0.55, b_st[1] + 1.0)
            wl = max(a_st[2], b_st[2]) if dl > thresh else a_st[2]
            wr = max(a_st[3], b_st[3]) if dr > thresh else a_st[3]
            out.append((wide[0], z_ins, wl, wr))
        out.append(b_st)
    return out


def add_goldbach_channel(scene, stations, domain=None, seed=4100, bank_w=0.46, coping_mod=5, boulder_mod=5, reed_mod=3):
    """Cycle 4 recessed Goldbach creek channel aligned tightly to live FSB COVER_WATER cells.
    ZERO opaque water quads over live water: the engine's live mottled COVER_WATER plane stays fully
    visible between two low, dark, natural stone-and-earth banks: an outer grass/earth bank slope,
    a narrow dark wet-pebble berm, and a dark wet-stone inner bank wall stepping down under the live
    water edge.  Intermittent weathered stone coping blocks, riparian boulders & reed tufts line the
    bank crest.  Vertex-shared strips (~12 tris/station pair)."""
    runs = [_expand_large_width_steps(r) for r in _split_station_runs(stations, 4.5)]
    rng = random.Random(int(seed))
    segs_total = 0
    for run in runs:
        n = len(run)
        side_rings = {-1: [], 1: []}
        side_pts = {-1: [], 1: []}
        for (xc, z, wl, wr) in run:
            for side in (-1, 1):
                w = wl if side < 0 else wr
                xe = xc + side * (w - 0.14)          # true live water cell boundary (+0.14 margin)
                gyw = float(scene.ground_y(xe + side * 0.04, z))
                gyo = float(scene.ground_y(xe + side * (bank_w + 0.22), z))
                pts = [
                    (xe + side * (bank_w + 0.22), gyo - 0.50, z),   # r0 outer buried skirt (dark earth)
                    (xe + side * bank_w, gyo + 0.105, z),           # r1 outer bank crest (earth/grass)
                    (xe + side * 0.075, gyw + 0.085, z),            # r2 narrow dark pebble berm at water edge
                    (xe - side * 0.025, gyw - 0.26, z),             # r3 wet-stone wall toe under live water
                ]
                ring = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
                side_rings[side].append(ring)
                side_pts[side].append(pts)
        for side in (-1, 1):
            rings = side_rings[side]
            spts = side_pts[side]
            for i in range(n - 1):
                ra = rings[i]; rb = rings[i + 1]
                # Cycle 5: subtle natural albedo patchwork along the outer bank (grass/earth/moss)
                # so the bank never reads as a flat uniform grey ribbon at distance.
                bank_cycle = ("GoldbachBankDE", "GoldbachBankMossDE", "GoldbachBankEarthDE",
                              "GoldbachBankDE", "GoldbachBankMossDE")
                b_mat = bank_cycle[(i + (2 if side > 0 else 0) + (seed // 10)) % len(bank_cycle)]
                # outer grass/earth bank slope rising to the low crest
                _strip_quad(scene, ra[0], rb[0], rb[1], ra[1], b_mat,
                            (side * 0.50, 0.86, 0.0), uv_s=2.2, uv_w=0.68)
                # narrow dark wet-pebble berm hugging the live water edge (with pale weathered pebbles)
                berm_mat = "GoldbachPebblePaleDE" if ((i + (1 if side > 0 else 0)) % 6 == 0) else "GoldbachCreekBedDE"
                _strip_quad(scene, ra[1], rb[1], rb[2], ra[2], berm_mat,
                            (0.0, 1.0, 0.0), uv_s=2.2, uv_w=0.46)
                # dark wet-stone inner bank wall stepping down below the live water edge
                _strip_quad(scene, ra[2], rb[2], rb[3], ra[3], "GoldbachCreekBedDE",
                            (-side * 0.75, 0.66, 0.0), uv_s=2.0, uv_w=0.42)
                segs_total += 1
            for idx_end, enz in ((0, 1.0), (-1, -1.0)):
                pts = spts[idx_end]
                _add_tri_auto(scene, pts[0], pts[1], pts[2], "GoldbachBankDE", (0.0, 0.0, enz), uv_scale=1.5)
                _add_tri_auto(scene, pts[0], pts[2], pts[3], "GoldbachBankDE", (0.0, 0.0, enz), uv_scale=1.5)

        # intermittent weathered stone coping blocks on the outer bank crest (alternating banks)
        for i, (xc, z, wl, wr) in enumerate(run):
            if i == 0 or i == n - 1:
                continue
            for side in (-1, 1):
                if (i + (0 if side < 0 else 3)) % coping_mod != 0:
                    continue
                w = wl if side < 0 else wr
                xe = xc + side * (w - 0.14)
                bx = xe + side * (bank_w + 0.02)
                bz = z
                if domain is not None and not domain(bx, bz):
                    continue
                if not is_clear_point(scene, bx, bz, pad=0.05):
                    continue
                gy = float(scene.ground_y(bx, bz))
                blk_L = rng.uniform(0.75, 1.05); blk_W = rng.uniform(0.26, 0.34)
                y_top = gy + 0.175 + rng.uniform(0.0, 0.02)
                add_oriented_box(scene, bx, bz, rng.uniform(-4.0, 4.0), -0.5 * blk_L, 0.5 * blk_L,
                                 y_top - 0.34, y_top, -0.5 * blk_W, 0.5 * blk_W,
                                 "GoldbachCopingDE", 1.2, skip_bottom=True)

        # natural riparian boulders at the water edge & crossed reed tufts along the bank
        for i, (xc, z, wl, wr) in enumerate(run):
            if i == 0 or i == n - 1:
                continue
            for side in (-1, 1):
                w = wl if side < 0 else wr
                xe = xc + side * (w - 0.14)
                if (i + (0 if side < 0 else 2)) % boulder_mod == 0:
                    bx = xe + side * rng.uniform(-0.03, 0.10)
                    bz = z + rng.uniform(-0.65, 0.65)
                    if domain is not None and not domain(bx, bz):
                        continue
                    if not is_clear_point(scene, bx, bz, pad=0.03):
                        continue
                    gy = float(scene.ground_y(bx, bz))
                    rad = rng.uniform(0.22, 0.38)
                    h = rng.uniform(0.15, 0.26)
                    y0 = gy - 0.07
                    yaw0 = rng.uniform(0.0, math.tau)
                    base = []
                    bs = 5
                    for k in range(bs):
                        a = yaw0 + math.tau * k / bs
                        rr = rad * (0.80 + 0.30 * rng.random())
                        base.append((bx + math.cos(a) * rr, y0, bz + math.sin(a) * rr))
                    apex = (bx + rng.uniform(-0.07, 0.07), y0 + h + 0.11, bz + rng.uniform(-0.07, 0.07))
                    for k in range(bs):
                        p0 = base[k]; p1 = base[(k + 1) % bs]
                        mx = 0.5 * (p0[0] + p1[0]) + (apex[0] - bx) * 0.35
                        mz = 0.5 * (p0[2] + p1[2]) + (apex[2] - bz) * 0.35
                        _add_tri_auto(scene, p0, p1, apex, "GoldbachBoulderDE", (mx - bx, 0.55, mz - bz), uv_scale=0.8)
                if (i + (2 if side < 0 else 1)) % reed_mod == 0:
                    ryaw = rng.uniform(0.0, math.pi)
                    rx = xe + side * rng.uniform(0.20, 0.42)
                    rz = z + rng.uniform(-0.70, 0.70)
                    if domain is not None and not domain(rx, rz):
                        continue
                    if not is_clear_point(scene, rx, rz, pad=0.05):
                        continue
                    gy = float(scene.ground_y(rx, rz))
                    y_bot = gy - 0.10
                    th = rng.uniform(0.38, 0.64)
                    wb = rng.uniform(0.20, 0.30)
                    for ang in (ryaw, ryaw + math.pi * 0.5):
                        px, pz = -math.sin(ang), math.cos(ang)
                        b0 = (rx - px * wb * 0.5, y_bot, rz - pz * wb * 0.5)
                        b1 = (rx + px * wb * 0.5, y_bot, rz + pz * wb * 0.5)
                        t0 = (rx + px * wb * 0.10, y_bot + th, rz + pz * wb * 0.10)
                        t1 = (rx - px * wb * 0.10, y_bot + th, rz - pz * wb * 0.10)
                        add_quad_world(scene, b0, b1, t0, t1, "RiparianReedDE", 0.8, expected_n=None)
        # Cycle 5: low grass/reed tufts on the outer earth crest (soft, organic bank edge variation)
        for i, (xc, z, wl, wr) in enumerate(run):
            if i == 0 or i == n - 1:
                continue
            for side in (-1, 1):
                if (i + (1 if side > 0 else 0)) % 3 != 0:
                    continue
                w = wl if side < 0 else wr
                xe = xc + side * (w - 0.14)
                tx = xe + side * rng.uniform(bank_w * 0.45, bank_w + 0.28)
                tz = z + rng.uniform(-0.55, 0.55)
                if domain is not None and not domain(tx, tz):
                    continue
                if not is_clear_point(scene, tx, tz, pad=0.04):
                    continue
                gy = float(scene.ground_y(tx, tz))
                th = rng.uniform(0.24, 0.42)
                wb = rng.uniform(0.26, 0.40)
                ryaw = rng.uniform(0.0, math.pi)
                t_mat = "GoldbachTuftDE" if ((i + side) % 3 != 0) else "RiparianReedDE"
                for ang in (ryaw, ryaw + math.pi * 0.5):
                    px, pz = -math.sin(ang), math.cos(ang)
                    b0 = (tx - px * wb * 0.5, gy - 0.04, tz - pz * wb * 0.5)
                    b1 = (tx + px * wb * 0.5, gy - 0.04, tz + pz * wb * 0.5)
                    t0 = (tx + px * wb * 0.12, gy + th, tz + pz * wb * 0.12)
                    t1 = (tx - px * wb * 0.12, gy + th, tz - pz * wb * 0.12)
                    add_quad_world(scene, b0, b1, t0, t1, t_mat, 0.8, expected_n=None)
    return segs_total


def add_dry_creek_swale(scene, pts_xz, domain=None, offset=-2.1, width=1.35, seed=4300, step=4.5):
    """Natural weathered dark pebble/earth dry creek bed swale (NO opaque bright blue water)
    beside the west Goldbach footpath where FSB has no live COVER_WATER cells.  Grounded and
    strictly off asphalt; tapers/widens organically with scattered stones."""
    dense = _resample_polyline(pts_xz, step)
    if len(dense) < 2:
        return 0
    rng = random.Random(int(seed))
    good = []
    for idx, (x, z) in enumerate(dense):
        i0 = max(0, idx - 1); i1 = min(len(dense) - 1, idx + 1)
        dx = dense[i1][0] - dense[i0][0]; dz = dense[i1][1] - dense[i0][1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        tx, tz = dx / L, dz / L
        cx = x + nx * offset; cz = z + nz * offset
        hw = 0.5 * width * (0.84 + 0.24 * math.sin(idx * 0.85 + seed * 0.1))
        ok = (domain is None or domain(cx, cz))
        if ok:
            for (px, pz) in ((cx, cz), (cx + nx * hw, cz + nz * hw), (cx - nx * hw, cz - nz * hw),
                             (cx + tx * 0.35, cz + tz * 0.35), (cx - tx * 0.35, cz - tz * 0.35)):
                if domain is not None and not domain(px, pz):
                    ok = False; break
                if not is_clear_point(scene, px, pz, pad=0.18):
                    ok = False; break
        good.append((cx, cz, nx, nz, tx, tz, hw, ok))
    runs = []
    cur = []
    for g in good:
        if g[7]:
            cur.append(g)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    segs = 0
    for run in runs:
        m = len(run)
        rings = []
        ptrows = []
        for (cx, cz, nx, nz, tx, tz, hw, _ok) in run:
            gy = float(scene.ground_y(cx, cz))
            gy_l = float(scene.ground_y(cx + nx * hw, cz + nz * hw))
            gy_r = float(scene.ground_y(cx - nx * hw, cz - nz * hw))
            gy_lo = float(scene.ground_y(cx + nx * (hw + 0.45), cz + nz * (hw + 0.45)))
            gy_ro = float(scene.ground_y(cx - nx * (hw + 0.45), cz - nz * (hw + 0.45)))
            pts = [
                (cx + nx * (hw + 0.45), gy_lo - 0.40, cz + nz * (hw + 0.45)),  # 0 left skirt
                (cx + nx * hw, gy_l + 0.035, cz + nz * hw),                    # 1 left edge
                (cx - nx * hw, gy_r + 0.035, cz - nz * hw),                    # 2 right edge
                (cx - nx * (hw + 0.45), gy_ro - 0.40, cz - nz * (hw + 0.45)),  # 3 right skirt
            ]
            ring = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
            rings.append(ring)
            ptrows.append((pts, nx, nz, gy, hw, cx, cz))
        for i in range(m - 1):
            ra = rings[i]; rb = rings[i + 1]
            nx = ptrows[i][1] + ptrows[i + 1][1]; nz = ptrows[i][2] + ptrows[i + 1][2]
            nl = math.hypot(nx, nz) or 1.0
            nx /= nl; nz /= nl
            # dark weathered pebble/earth bed top (slightly convex crown) with subtle mix
            bed_mat = "GoldbachCreekBedDE" if (i % 5 != 2) else "GoldbachBankEarthDE"
            _strip_quad(scene, ra[1], rb[1], rb[2], ra[2], bed_mat, (0.0, 1.0, 0.0), uv_s=1.8, uv_w=1.2)
            # buried earth skirts
            _strip_quad(scene, ra[0], rb[0], rb[1], ra[1], "GoldbachBankDE" if i % 4 else "GoldbachBankMossDE", (nx, 0.25, nz), uv_s=2.0, uv_w=0.5)
            _strip_quad(scene, ra[3], rb[3], rb[2], ra[2], "GoldbachBankDE" if i % 4 else "GoldbachBankEarthDE", (-nx, 0.25, -nz), uv_s=2.0, uv_w=0.5)
            segs += 1
        # Cycle 5: a few dry-bank grass tufts & pale pebbles along the swale edge
        for i, (pts, nx, nz, gy, hw, cx, cz) in enumerate(ptrows):
            if i % 4 != 2:
                continue
            side = 1.0 if (i % 8 < 4) else -1.0
            tx = cx + nx * side * (hw + 0.16) + rng.uniform(-0.35, 0.35)
            tz = cz + nz * side * (hw + 0.16) + rng.uniform(-0.35, 0.35)
            if domain is not None and not domain(tx, tz):
                continue
            if not is_clear_point(scene, tx, tz, pad=0.04):
                continue
            g2 = float(scene.ground_y(tx, tz))
            th = rng.uniform(0.22, 0.36); wb = rng.uniform(0.24, 0.36)
            ryaw = rng.uniform(0.0, math.pi)
            for ang in (ryaw, ryaw + math.pi * 0.5):
                px, pz = -math.sin(ang), math.cos(ang)
                b0 = (tx - px * wb * 0.5, g2 - 0.04, tz - pz * wb * 0.5)
                b1 = (tx + px * wb * 0.5, g2 - 0.04, tz + pz * wb * 0.5)
                t0 = (tx + px * wb * 0.12, g2 + th, tz + pz * wb * 0.12)
                t1 = (tx - px * wb * 0.12, g2 + th, tz - pz * wb * 0.12)
                add_quad_world(scene, b0, b1, t0, t1, "GoldbachTuftDE" if (i % 12) else "RiparianReedDE", 0.8, expected_n=None)
        # scattered dark pebble stones on the dry bed
        for i, (pts, nx, nz, gy, hw, cx, cz) in enumerate(ptrows):
            if i % 3 != 1:
                continue
            t = rng.uniform(-0.35, 0.35) * hw
            bx = cx + nx * t + rng.uniform(-0.4, 0.4)
            bz = cz + nz * t + rng.uniform(-0.4, 0.4)
            if domain is not None and not domain(bx, bz):
                continue
            if not is_clear_point(scene, bx, bz, pad=0.05):
                continue
            g = float(scene.ground_y(bx, bz))
            rad = rng.uniform(0.16, 0.30)
            h = rng.uniform(0.10, 0.19)
            y0 = g - 0.05
            yaw0 = rng.uniform(0.0, math.tau)
            base = []
            bs = 5
            for k in range(bs):
                a = yaw0 + math.tau * k / bs
                rr = rad * (0.80 + 0.30 * rng.random())
                base.append((bx + math.cos(a) * rr, y0, bz + math.sin(a) * rr))
            apex = (bx, y0 + h + 0.08, bz)
            for k in range(bs):
                p0 = base[k]; p1 = base[(k + 1) % bs]
                _add_tri_auto(scene, p0, p1, apex, "GoldbachBoulderDE", (p0[0] - bx, 0.55, p0[2] - bz), uv_scale=0.8)
    return segs


def add_timber_handrail(scene, pts_xz, domain=None, height=0.98, post_spacing=2.6, pad=0.16):
    """Rustic German timber bank handrail: grounded square posts (buried -0.45m) + rounded top/mid rails."""
    if len(pts_xz) < 2:
        return 0
    rows = []
    for (x, z) in pts_xz:
        ok = (domain is None or domain(x, z)) and is_clear_point(scene, x, z, pad=pad)
        rows.append((x, z, ok))
    runs = []
    cur = []
    for r in rows:
        if r[2]:
            cur.append(r)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    emitted = 0
    for run in runs:
        cum = [0.0]
        for i in range(1, len(run)):
            cum.append(cum[-1] + math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1]))
        total = cum[-1]
        if total < 1.8:
            continue

        def pt_at(d):
            if d <= 0.0:
                return run[0][0], run[0][1]
            if d >= total:
                return run[-1][0], run[-1][1]
            for i in range(len(run) - 1):
                if cum[i + 1] >= d:
                    t = (d - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
                    return run[i][0] + (run[i + 1][0] - run[i][0]) * t, run[i][1] + (run[i + 1][1] - run[i][1]) * t
            return run[-1][0], run[-1][1]

        npost = max(2, int(round(total / post_spacing)) + 1)
        posts = [pt_at(total * k / (npost - 1)) for k in range(npost)]
        clear_p = True
        for (px, pz) in posts:
            if domain is not None and not domain(px, pz):
                clear_p = False; break
            if not is_clear_point(scene, px, pz, pad=pad * 0.7):
                clear_p = False; break
        if not clear_p:
            continue
        for (px, pz) in posts:
            gy = float(scene.ground_y(px, pz))
            add_box_world(scene, px - 0.050, px + 0.050, gy - 0.45, gy + height + 0.05, pz - 0.050, pz + 0.050,
                          "FurnDE_Timber", 1.2, skip_bottom=True)
        for k in range(npost - 1):
            ax, az = posts[k]; bx, bz = posts[k + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.25:
                continue
            yaw = math.degrees(math.atan2(bz - az, bx - ax))
            ya = float(scene.ground_y(ax, az)) + height
            yb = float(scene.ground_y(bx, bz)) + height
            ym = 0.5 * (ya + yb)
            add_oriented_box(scene, 0.5 * (ax + bx), 0.5 * (az + bz), yaw, -0.5 * L - 0.04, 0.5 * L + 0.04,
                             ym - 0.040, ym + 0.030, -0.036, 0.036, "FurnDE_Timber", 1.2, skip_bottom=True)
            # slim underside mid rail (Cycle 5 refined timber handrail profile)
            add_oriented_box(scene, 0.5 * (ax + bx), 0.5 * (az + bz), yaw, -0.5 * L, 0.5 * L,
                             ym - 0.375, ym - 0.325, -0.024, 0.024, "FurnDE_Timber", 1.2, skip_bottom=True)
        emitted += 1
    return emitted


def add_timber_footbridge(scene, cx, cz, length=5.0, width=1.32, yaw_deg=0.0, domain=None):
    """Cycle 5 refined rustic timber plank footbridge: wider 5-plank deck, slimmer twin stringers,
    proper twin-rail posts (0.10m) with mid posts, grounded stone abutments (Luedersweg crossing)."""
    hl = length * 0.5
    hw = width * 0.5
    best = None
    for ox, oz in [(0, 0), (0, 0.8), (0, -0.8), (0.8, 0), (-0.8, 0), (0.6, 1.4), (-0.6, 1.4),
                   (0.6, -1.4), (-0.6, -1.4), (1.5, 0), (-1.5, 0)]:
        tx, tz = cx + ox, cz + oz
        if box_clear(scene, tx, tz, yaw_deg, hl + 0.20, hw + 0.16, pad=0.12, domain=domain):
            best = (tx, tz); break
    if best is None:
        return None
    cx, cz = best
    rad = math.radians(yaw_deg)
    cu, su = math.cos(rad), math.sin(rad)
    vu, vv = -su, cu

    def W(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    gys = [float(scene.ground_y(*W(u, v))) for u in (-hl, 0.0, hl) for v in (-hw, 0.0, hw)]
    y_deck = max(gys) + 0.28
    gy_min = min(gys)
    # 5 timber deck planks with narrow shadow gaps
    n_pl = 5
    pl_w = (2.0 * hw) / n_pl
    for pi in range(n_pl):
        v0 = -hw + pi * pl_w + 0.015
        v1 = -hw + (pi + 1) * pl_w - 0.015
        add_oriented_box(scene, cx, cz, yaw_deg, -hl, hl, y_deck - 0.12, y_deck, v0, v1,
                         "FurnDE_Timber", 1.3, skip_bottom=True)
    # 2 dark timber stringers / fascia beams under deck edges
    for v_c in (-hw + 0.11, hw - 0.11):
        add_oriented_box(scene, cx, cz, yaw_deg, -hl - 0.05, hl + 0.05, y_deck - 0.26, y_deck - 0.12,
                         v_c - 0.07, v_c + 0.07, "plinth_dark_de", 1.5, skip_bottom=True)
    # 2 buried stone abutments (grounded supports)
    for sgn in (-1.0, 1.0):
        if sgn < 0:
            u0, u1 = -hl - 0.05, -hl + 0.46
        else:
            u0, u1 = hl - 0.46, hl + 0.05
        add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, gy_min - 0.75, y_deck - 0.12, -hw - 0.04, hw + 0.04,
                         "granite_de", 1.8, skip_bottom=True)
    # 4 corner posts + 2 mid posts (slimmer 0.10m square timber)
    post_u = (-hl + 0.11, 0.0, hl - 0.11)
    post_v = (-hw + 0.06, hw - 0.06)
    for pu in post_u:
        for pv in post_v:
            add_oriented_box(scene, cx, cz, yaw_deg, pu - 0.05, pu + 0.05, y_deck - 0.30, y_deck + 0.98,
                             pv - 0.05, pv + 0.05, "FurnDE_Timber", 1.3, skip_bottom=True)
    # twin horizontal rails per side (top handrail + mid rail) in two spans between posts
    for pv in post_v:
        for ua, ub in ((post_u[0], post_u[1]), (post_u[1], post_u[2])):
            add_oriented_box(scene, cx, cz, yaw_deg, ua, ub, y_deck + 0.885, y_deck + 0.955,
                             pv - 0.028, pv + 0.028, "FurnDE_Timber", 1.3, skip_bottom=True)
            add_oriented_box(scene, cx, cz, yaw_deg, ua, ub, y_deck + 0.465, y_deck + 0.520,
                             pv - 0.024, pv + 0.024, "FurnDE_Timber", 1.3, skip_bottom=True)
    return (round(cx, 2), round(cz, 2))


def _bank_rail_line(stations, side, z0, z1, crest_off=0.34, step=0.9):
    """Sample bank-crest handrail polyline along a z interval by interpolating exact stations."""
    runs = _split_station_runs(stations, 4.5)
    out = []
    z = z0
    while z >= z1 - 1e-6:
        found = None
        for run in runs:
            for a, b in zip(run, run[1:]):
                if (a[1] >= z >= b[1]) or (b[1] >= z >= a[1]):
                    t = (z - a[1]) / (b[1] - a[1]) if abs(b[1] - a[1]) > 1e-9 else 0.0
                    xc = a[0] + (b[0] - a[0]) * t
                    wl = a[2] + (b[2] - a[2]) * t
                    wr = a[3] + (b[3] - a[3]) * t
                    w = wl if side < 0 else wr
                    xe = xc + side * (w - 0.14)
                    found = (xe + side * crest_off, z)
                    break
            if found:
                break
        if found:
            out.append(found)
        z -= step
    return out


def add_goldbach_footbridge(scene, cx, cy_guess, cz, domain):
    """Stone arched footbridge across the Goldbach stream with buried abutments & low parapets."""
    best = None
    for ox, oz in [(0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5), (3.0, 0), (-3.0, 0)]:
        tx, tz = cx + ox, cz + oz
        if box_clear(scene, tx, tz, 0.0, 3.8, 1.2, pad=0.18, domain=domain):
            best = (tx, tz); break
    if best is None:
        return None
    cx, cz = best
    gy_l = float(scene.ground_y(cx - 3.6, cz))
    gy_r = float(scene.ground_y(cx + 3.6, cz))
    gy_c = float(scene.ground_y(cx, cz))
    y_bank = max(gy_l, gy_r)
    y_deck_center = max(y_bank, gy_c) + 0.52
    y_deck_end = y_bank + 0.24
    half_L = 3.65
    half_W = 1.05
    xs = [-half_L, -1.8, 0.0, 1.8, half_L]
    ys_top = [y_deck_end, y_deck_center - 0.08, y_deck_center, y_deck_center - 0.08, y_deck_end]
    deck_thick = 0.24
    st = []
    for xo, yt in zip(xs, ys_top):
        px = cx + xo
        yb = yt - deck_thick
        pts = [
            (px, yt, cz - half_W), (px, yt, cz + half_W),
            (px, yb, cz + half_W), (px, yb, cz - half_W),
        ]
        ring = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
        st.append(ring)
    for i in range(len(xs) - 1):
        ra = st[i]; rb = st[i + 1]
        _strip_quad(scene, ra[0], rb[0], rb[1], ra[1], "granite_de", (0, 1, 0), uv_s=2.0, uv_w=2.0)
        _strip_quad(scene, ra[2], rb[2], rb[3], ra[3], "GoldbachBankDE", (0, -1, 0), uv_s=2.0, uv_w=2.0)
        _strip_quad(scene, ra[1], rb[1], rb[2], ra[2], "GoldbachBankDE", (0, 0, 1), uv_s=2.0, uv_w=0.6)
        _strip_quad(scene, ra[3], rb[3], rb[0], ra[0], "GoldbachBankDE", (0, 0, -1), uv_s=2.0, uv_w=0.6)
    for sgn, xo, gy_end in [(-1, -half_L + 0.45, gy_l), (1, half_L - 0.45, gy_r)]:
        ax = cx + xo
        y_top = ys_top[0 if sgn < 0 else -1] + 0.02
        add_box_world(scene, ax - 0.75, ax + 0.75, gy_end - 1.65, y_top, cz - half_W - 0.12, cz + half_W + 0.12,
                      "granite_de", 2.0, skip_bottom=True)
    for sz in (-half_W + 0.11, half_W - 0.11):
        for i in range(len(xs) - 1):
            xa, xb = cx + xs[i], cx + xs[i + 1]
            ya = ys_top[i] + 0.62
            yb = ys_top[i + 1] + 0.62
            for sgn, z_off in [(1, 0.10), (-1, -0.10)]:
                z0 = cz + sz
                z1 = cz + sz + z_off
                add_quad_world(scene, (xa, ys_top[i] - 0.05, z1), (xb, ys_top[i + 1] - 0.05, z1),
                               (xb, yb, z1), (xa, ya, z1), "granite_de", 2.0, expected_n=(0, 0, sgn))
            add_quad_world(scene, (xa, ya, cz + sz - 0.10), (xb, yb, cz + sz - 0.10),
                           (xb, yb, cz + sz + 0.10), (xa, ya, cz + sz + 0.10), "granite_de", 2.0, expected_n=(0, 1, 0))
    for xo in (-half_L + 0.15, half_L - 0.15):
        for sz in (-half_W, half_W):
            gy_p = float(scene.ground_y(cx + xo, cz + sz))
            add_cyl_world(scene, cx + xo, cz + sz, gy_p - 0.9, max(gy_p, y_deck_end) + 0.88, 0.16, "LebensbaumStoneDE", segs=8)
    return (cx, cz)


# ==============================================================================
# Bahnhof Oberzwehren hero station (Block 3: SW)
# ==============================================================================

def add_bahnhof_oberzwehren(scene):
    """Bespoke Bahnhof Oberzwehren Cycle 2:
    - Forecourt paving, OSM-aligned bus boarding platform ribbons (p455 & p457) with tactile edge strips
    - 2 dedicated platform glass shelters + forecourt glass shelter, NVV pylons, station totems
    - Ticket vending machine, departure display board, station clock/wayfinding totem, bicycle racks
    - S-Bahn/RB island platform (5 slabs) + west platform + post-and-beam glass canopy + waiting shelter
    - Catenary masts/wires, StVO signs, bollards, benches, planters, hedges, lamps & bicycles
    - Lebensbaum ND 611.075 heritage stone marker + protective bollard ring + mature native tree & bench."""
    def d2(x, z):
        return x <= SEAM_SX1 - 0.5 and z <= SEAM_Z - 0.5 and BBOX[0] + 1.5 <= x and BBOX[2] + 1.5 <= z

    # 1. Forecourt paving around bus interchange
    add_paving_area(scene, 3556.0, 3604.0, -2646.0, -2598.0, grid_step=9.0, domain=d2)
    add_paving_area(scene, 3548.0, 3596.0, -2600.0, -2552.0, grid_step=9.0, domain=d2)

    # 2. OSM-aligned bus boarding platform ribbons (way/533547455 & way/533547457) with buried skirts + tactile edge
    p455 = [(3578.39, -2616.33), (3569.83, -2610.89), (3561.48, -2605.58)]
    p457 = [(3575.61, -2601.43), (3566.84, -2597.26), (3558.11, -2593.10)]
    for pts in (p455, p457):
        yaw = math.degrees(math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0]))
        # resample into 3 slabs per segment (~3.2m each)
        st = []
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]; x1, z1 = pts[i + 1]
            L = math.hypot(x1 - x0, z1 - z0)
            n = max(2, int(round(L / 3.2)))
            for k in range(n + (1 if i == len(pts) - 2 else 0)):
                t = k / float(n)
                st.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
        for i in range(len(st) - 1):
            mx = 0.5 * (st[i][0] + st[i + 1][0]); mz = 0.5 * (st[i][1] + st[i + 1][1])
            hl = 0.5 * math.hypot(st[i + 1][0] - st[i][0], st[i + 1][1] - st[i][1]) + 0.15
            if not box_clear(scene, mx, mz, yaw, hl, 0.85, pad=0.22, domain=d2):
                continue
            gy = min(float(scene.ground_y(mx + ox, mz + oz)) for ox in (-hl, 0, hl) for oz in (-0.8, 0, 0.8))
            add_oriented_box(scene, mx, mz, yaw, -hl, hl, gy - 1.25, gy + 0.20, -0.85, 0.85,
                             "StationConcreteDE", 2.4, skip_bottom=True)
            # Yellow tactile edge strip on road-facing side (+v = -0.85..-0.55? pick +v edge)
            add_oriented_box(scene, mx, mz, yaw, -hl + 0.08, hl - 0.08, gy + 0.20, gy + 0.232, 0.58, 0.82,
                             "TactileYellowDE", 2.0, skip_bottom=True)

    # 3. Dedicated bus platform glass shelters + forecourt shelter & NVV pylons
    yaw455 = math.degrees(math.atan2(p455[-1][1] - p455[0][1], p455[-1][0] - p455[0][0]))
    yaw457 = math.degrees(math.atan2(p457[-1][1] - p457[0][1], p457[-1][0] - p457[0][0]))
    add_bus_shelter_safe(scene, (3575.0, -2614.2), yaw=yaw455, bays=2, domain=d2)
    add_bus_shelter_safe(scene, (3568.8, -2598.2), yaw=yaw457, bays=2, domain=d2)
    add_bus_shelter_safe(scene, (3566.5, -2611.0), yaw=25.0, bays=2, domain=d2)
    add_nvv_pylon_safe(scene, 3569.8, -2610.9, yaw_deg=22.0, domain=d2)
    add_nvv_pylon_safe(scene, 3566.8, -2597.3, yaw_deg=195.0, domain=d2)
    add_nvv_pylon_safe(scene, 3758.6, -2607.0, yaw_deg=95.0, domain=d2)
    add_nvv_pylon_safe(scene, 3771.6, -2608.4, yaw_deg=275.0, domain=d2)

    # Station main totem sign + secondary forecourt totem + departure routes totem (Cycle 3)
    add_station_totem(scene, 3572.0, -2624.0, yaw_deg=25.0, sign_mat="SignBahnhofDE", width=3.4, height=2.7, domain=d2)
    add_station_totem(scene, 3576.0, -2630.0, yaw_deg=25.0, sign_mat="SignBahnhofDE", width=2.6, height=2.35, domain=d2)
    add_station_totem(scene, 3588.0, -2630.5, yaw_deg=25.0, sign_mat="SignRoutesDE", width=2.3, height=2.2, domain=d2)

    # 4. Ticket vending machine, departure display board, station clock & bicycle racks
    def add_ticket_machine(wx, wz, yaw_deg):
        if not box_clear(scene, wx, wz, yaw_deg, 0.42, 0.35, pad=0.40, domain=d2):
            return
        gy = float(scene.ground_y(wx, wz))
        add_oriented_box(scene, wx, wz, yaw_deg, -0.34, 0.34, gy - 1.1, gy + 1.82, -0.24, 0.24,
                         "FenceDarkDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, wx, wz, yaw_deg, -0.28, 0.28, gy + 1.82, gy + 1.90, -0.20, 0.20,
                         "StationConcreteDE", 2.0, skip_bottom=True)
        # screen/panel face
        nx, nz = -math.sin(math.radians(yaw_deg)), math.cos(math.radians(yaw_deg))
        tx, tz = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        p0 = (wx + tx * -0.26 + nx * 0.25, gy + 0.75, wz + tz * -0.26 + nz * 0.25)
        p1 = (wx + tx * 0.20 + nx * 0.25, gy + 0.75, wz + tz * 0.20 + nz * 0.25)
        p2 = (wx + tx * 0.20 + nx * 0.25, gy + 1.65, wz + tz * 0.20 + nz * 0.25)
        p3 = (wx + tx * -0.26 + nx * 0.25, gy + 1.65, wz + tz * -0.26 + nz * 0.25)
        add_quad_world(scene, p0, p1, p2, p3, "TactileYellowDE", 1.0, expected_n=(nx, 0, nz))

    add_ticket_machine(3582.0, -2618.0, 25.0)
    # Cycle 3: OSM ticket vending machine (node/1425002923 at 3647.9, -2620.6) + platform/forecourt litter bins
    add_micro_ticket_vendor_safe(scene, 3647.9, -2620.6, yaw_deg=10.0, domain=d2)
    add_micro_ticket_vendor_safe(scene, 3590.0, -2621.0, yaw_deg=25.0, domain=d2)
    for bx, bz in [(3577.2, -2615.6), (3570.9, -2599.5), (3586.0, -2626.0), (3593.0, -2604.0),
                   (3667.0, -2626.0), (3649.0, -2638.0), (3673.4, -2617.2), (3563.0, -2591.0)]:
        add_trash_bin_safe(scene, bx, bz, domain=d2, blue=True)
    # Cycle 3: OSM guideposts / city map boards in SW
    add_micro_info_sign_safe(scene, 3592.6, -2632.6, yaw_deg=20.0, kind="guidepost", domain=d2)
    add_micro_info_sign_safe(scene, 3560.0, -2747.4, yaw_deg=10.0, kind="map", domain=d2)
    add_micro_info_sign_safe(scene, 3564.4, -2789.7, yaw_deg=15.0, kind="guidepost", domain=d2)
    add_micro_info_sign_safe(scene, 3556.9, -2706.7, yaw_deg=5.0, kind="guidepost", domain=d2)
    add_micro_info_sign_safe(scene, 3561.8, -2751.7, yaw_deg=15.0, kind="guidepost", domain=d2)
    add_micro_info_sign_safe(scene, 3702.6, -2621.0, yaw_deg=310.0, kind="guidepost", domain=d2)
    # Cycle 3: OSM dog-waste-bag dispensers in SW
    add_micro_dispenser_safe(scene, 3561.5, -2750.2, domain=d2, kind="excrement_bags")
    add_micro_info_sign_safe(scene, 3640.0, -2625.4, yaw_deg=30.0, kind="guidepost", domain=d2)

    # Departure / information board on two steel posts
    if box_clear(scene, 3584.0, -2622.0, 25.0, 0.62, 0.25, pad=0.35, domain=d2):
        bx, bz = 3584.0, -2622.0
        gy = float(scene.ground_y(bx, bz))
        rad = math.radians(25.0)
        fx, fz = math.cos(rad), -math.sin(rad)
        tx, tz = -fz, fx
        add_cyl_world(scene, bx - tx * 0.50, bz - tz * 0.50, gy - 0.8, gy + 2.25, 0.045, "FenceDarkDE", segs=8)
        add_cyl_world(scene, bx + tx * 0.50, bz + tz * 0.50, gy - 0.8, gy + 2.25, 0.045, "FenceDarkDE", segs=8)
        add_oriented_box(scene, bx, bz, 25.0, -0.62, 0.62, gy + 1.38, gy + 2.12, -0.08, 0.08,
                         "FenceDarkDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, bx + fx * 0.04, bz + fz * 0.04, 25.0, -0.54, 0.54, gy + 1.44, gy + 2.06, -0.10, 0.10,
                         "StationRoofGlassDE", 2.0, skip_bottom=True)

    # Station clock pole on forecourt
    cx_clk, cz_clk = safe_spot(scene, 3580.0, -2606.0, pad=0.55, max_r=4.0, domain=d2)
    if is_clear_point(scene, cx_clk, cz_clk, pad=0.45):
        gyc = float(scene.ground_y(cx_clk, cz_clk))
        add_cyl_world(scene, cx_clk, cz_clk, gyc - 0.8, gyc + 3.15, 0.055, "FenceDarkDE", segs=8)
        add_cyl_world(scene, cx_clk, cz_clk, gyc + 2.78, gyc + 3.26, 0.28, "FenceDarkDE", segs=12, cap_top=True, cap_bottom=True)
        add_cyl_world(scene, cx_clk, cz_clk, gyc + 2.76, gyc + 3.24, 0.23, "WhiteFrameDE", segs=12, cap_top=False, cap_bottom=False)

    # Bicycle racks (OSM bicycle_parking at 3609.83,-2616.75 + forecourt pair)
    def add_bike_rack_cluster(cx, cz, yaw_deg, hoops=5, spacing=0.78):
        r = math.radians(yaw_deg)
        cu, su = math.cos(r), math.sin(r)
        for k in range(hoops):
            off = (k - (hoops - 1) * 0.5) * spacing
            hx = cx + cu * off; hz = cz + su * off
            if not is_clear_point(scene, hx, hz, pad=0.35):
                continue
            gy = float(scene.ground_y(hx, hz))
            # grounded inverted-U steel hoop: 2 legs + top bar (buried 0.55m)
            for v in (-0.34, 0.34):
                px = hx - su * v; pz = hz + cu * v
                add_cyl_world(scene, px, pz, gy - 0.55, gy + 0.78, 0.032, "BikeRackSteelDE", segs=6, cap_top=False)
            add_oriented_box(scene, hx, hz, yaw_deg + 90.0, -0.36, 0.36, gy + 0.745, gy + 0.802, -0.032, 0.032,
                             "BikeRackSteelDE", 2.0, skip_bottom=False)

    add_bike_rack_cluster(3608.5, -2618.0, 20.0, hoops=5, spacing=0.80)
    add_bike_rack_cluster(3578.0, -2628.0, 20.0, hoops=4, spacing=0.80)
    add_bike_rack_cluster(3562.0, -2584.0, 195.0, hoops=4, spacing=0.80)

    # 5. Rail-side S-Bahn island platform (5 slabs) + tactile strips + canopy + waiting shelter + departure display
    track_yaw = math.degrees(math.atan2(-2650.0 - (-2618.0), 3672.0 - 3666.0))
    island_slabs = []
    for k in range(5):
        t = (k + 0.5) / 5.0
        mx = 3666.2 + (3671.8 - 3666.2) * t
        mz = -2618.0 + (-2650.0 - (-2618.0)) * t
        if not box_clear(scene, mx, mz, track_yaw, 1.38, 1.15, pad=0.18, domain=d2):
            found = False
            for ox in (1.5, -1.5, 3.0, -3.0):
                if box_clear(scene, mx + ox, mz, track_yaw, 1.38, 1.15, pad=0.18, domain=d2):
                    mx += ox; found = True; break
            if not found:
                continue
        gy = min(float(scene.ground_y(mx + ox, mz + oz)) for ox in (-1.4, 0, 1.4) for oz in (-1.4, 0, 1.4))
        island_slabs.append((mx, mz, gy))
        add_oriented_box(scene, mx, mz, track_yaw, -1.38, 1.38, gy - 1.45, gy + 0.42, -1.15, 1.15,
                         "StationConcreteDE", 2.4, skip_bottom=True)
        add_oriented_box(scene, mx, mz, track_yaw, -1.26, 1.26, gy + 0.42, gy + 0.455, 0.72, 1.06,
                         "TactileYellowDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, mx, mz, track_yaw, -1.26, 1.26, gy + 0.42, gy + 0.455, -1.06, -0.72,
                         "TactileYellowDE", 2.0, skip_bottom=True)

    if len(island_slabs) >= 2:
        mid = island_slabs[len(island_slabs) // 2]
        cx_c, cz_c, c_gy = mid[0], mid[1], mid[2]
        r_tr = math.radians(track_yaw)
        ux, uz = math.cos(r_tr), math.sin(r_tr)
        vx, vz = -uz, ux
        roof_y = c_gy + 3.55
        for su in (-3.2, 3.2):
            for sv in (-0.78, 0.78):
                px = cx_c + ux * su + vx * sv
                pz = cz_c + uz * su + vz * sv
                if not box_clear(scene, px, pz, track_yaw, 0.15, 0.15, pad=0.05, domain=d2):
                    continue
                add_box_world(scene, px - 0.09, px + 0.09, c_gy - 0.6, roof_y, pz - 0.09, pz + 0.09,
                              "FenceDarkDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, cx_c, cz_c, track_yaw, -5.6, 5.6, roof_y, roof_y + 0.16, -1.55, 1.55,
                         "FenceDarkDE", 2.2, skip_bottom=True)
        add_oriented_box(scene, cx_c, cz_c, track_yaw, -5.3, 5.3, roof_y + 0.16, roof_y + 0.24, -1.28, 1.28,
                         "StationRoofGlassDE", 2.0, skip_bottom=True)
        add_fascia_sign(scene, cx_c + vx * 1.60, roof_y + 0.02, cz_c + vz * 1.60, vx, vz, 5.8, 0.60, "SignBahnhofDE")
        add_oriented_box(scene, cx_c + vx * 0.42, cz_c + vz * 0.42, track_yaw, -1.8, 1.8, c_gy + 0.42, c_gy + 2.65,
                         -0.06, 0.06, "StationRoofGlassDE", 2.0, skip_bottom=True)
        add_oriented_box(scene, cx_c + vx * 0.42, cz_c + vz * 0.42, track_yaw, -1.85, 1.85, c_gy + 2.63, c_gy + 2.76,
                         -0.12, 0.12, "FenceDarkDE", 2.0, skip_bottom=True)
        dx_p, dz_p = cx_c - ux * 5.6 + vx * 0.1, cz_c - uz * 5.6 + vz * 0.1
        if box_clear(scene, dx_p, dz_p, track_yaw, 0.2, 0.2, pad=0.05, domain=d2):
            gy_d = float(scene.ground_y(dx_p, dz_p))
            add_cyl_world(scene, dx_p, dz_p, gy_d - 0.6, gy_d + 2.75, 0.07, "FenceDarkDE", segs=8)
            add_oriented_box(scene, dx_p, dz_p, track_yaw, -0.65, 0.65, gy_d + 2.12, gy_d + 2.75, -0.07, 0.07,
                             "FenceDarkDE", 2.0, skip_bottom=True)
            add_oriented_box(scene, dx_p, dz_p, track_yaw, -0.58, 0.58, gy_d + 2.18, gy_d + 2.69, -0.10, 0.10,
                             "StationRoofGlassDE", 2.0, skip_bottom=True)

    # West side narrow platform along west track (~3644..3650)
    for k in range(3):
        t = (k + 0.5) / 3.0
        mx = 3646.0 + (3650.0 - 3646.0) * t
        mz = -2624.0 + (-2648.0 - (-2624.0)) * t
        if not box_clear(scene, mx, mz, track_yaw, 1.85, 0.72, pad=0.15, domain=d2):
            continue
        gy = min(float(scene.ground_y(mx + ox, mz + oz)) for ox in (-1.6, 0, 1.6) for oz in (-1.0, 0, 1.0))
        add_oriented_box(scene, mx, mz, track_yaw, -1.85, 1.85, gy - 1.40, gy + 0.38, -0.72, 0.72,
                         "StationConcreteDE", 2.4, skip_bottom=True)
        add_oriented_box(scene, mx, mz, track_yaw, -1.70, 1.55, gy + 0.38, gy + 0.415, 0.36, 0.66,
                         "TactileYellowDE", 2.0, skip_bottom=True)

    # Catenary masts & contact wires
    mast_coords = [(3642.0, -2610.0), (3645.0, -2636.0), (3649.0, -2662.0),
                   (3684.0, -2614.0), (3688.0, -2640.0), (3692.0, -2666.0)]
    placed = []
    for mx, mz in mast_coords:
        sx, sz = safe_spot(scene, mx, mz, pad=0.55, max_r=6.0, domain=d2)
        if math.hypot(sx - mx, sz - mz) > 4.0:
            continue
        if any(math.hypot(sx - a, sz - b) < 7.0 for a, b in placed):
            continue
        placed.append((sx, sz))
        gy = float(scene.ground_y(sx, sz))
        add_cyl_world(scene, sx, sz, gy - 0.45, gy + 7.6, 0.12, "FenceDarkDE", segs=8)
        arm_yaw = track_yaw + (90.0 if sx < 3666 else -90.0)
        add_oriented_box(scene, sx, sz, arm_yaw, -0.07, 3.8, gy + 6.15, gy + 6.27, -0.06, 0.06, "FenceDarkDE", 2.0, skip_bottom=True)
    for i in range(len(placed) - 1):
        a, b = placed[i], placed[i + 1]
        if math.hypot(a[0] - b[0], a[1] - b[1]) > 36.0 or (a[0] < 3666) != (b[0] < 3666):
            continue
        ya = float(scene.ground_y(a[0], a[1])) + 5.85
        yb = float(scene.ground_y(b[0], b[1])) + 5.85
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * 0.025, dx / L * 0.025
        add_quad_world(scene, (a[0] + nx, ya, a[1] + nz), (b[0] + nx, yb, b[1] + nz),
                       (b[0] + nx, yb + 0.05, b[1] + nz), (a[0] + nx, ya + 0.05, a[1] + nz),
                       "FenceDarkDE", 2.0, expected_n=(0, -1, 0))

    # 6. Lebensbaum ND 611.075 natural monument (near Altenbaunaer Str / Bahndamm at ~3612.5,-2622.0)
    lx, lz = 3612.5, -2622.0
    if box_clear(scene, lx, lz, 0.0, 2.0, 2.0, pad=0.35, domain=d2):
        gy_l = float(scene.ground_y(lx, lz))
        # Carved natural stone stele (2-tier beveled base + tapered pillar + plaque)
        add_box_world(scene, lx - 0.95, lx + 0.95, gy_l - 1.35, gy_l + 0.24, lz - 0.72, lz + 0.72,
                      "LebensbaumStoneDE", 2.0, skip_bottom=True)
        add_box_world(scene, lx - 0.68, lx + 0.68, gy_l + 0.24, gy_l + 0.44, lz - 0.52, lz + 0.52,
                      "LebensbaumStoneDE", 2.0, skip_bottom=True)
        add_box_world(scene, lx - 0.52, lx + 0.52, gy_l + 0.44, gy_l + 1.95, lz - 0.36, lz + 0.36,
                      "LebensbaumStoneDE", 2.0, skip_bottom=True)
        add_box_world(scene, lx - 0.60, lx + 0.60, gy_l + 1.90, gy_l + 2.06, lz - 0.44, lz + 0.44,
                      "LebensbaumStoneDE", 2.0, skip_bottom=True)
        # Engraved plaque on west face (facing Oberzwehrener Str / station: -x -> actually facing -x)
        add_fascia_sign(scene, lx - 0.535, gy_l + 1.28, lz, -1.0, 0.0, 0.86, 1.05, "SignLebensbaumDE", depth=0.06)
        # Protective stone bollards ring around root zone
        for ang_deg in (0, 60, 120, 180, 240, 300):
            a = math.radians(ang_deg)
            bx = lx + 2.05 * math.cos(a); bz = lz + 2.05 * math.sin(a)
            if is_clear_point(scene, bx, bz, pad=0.35):
                gyb = float(scene.ground_y(bx, bz))
                add_cyl_world(scene, bx, bz, gyb - 0.85, gyb + 0.62, 0.11, "LebensbaumStoneDE", segs=8)
        # Heritage Lebensbaum native tree (mature specimen) & reading bench
        add_tree_safe(scene, lx, lz, species="linden", scale=1.42, yaw_deg=40.0, domain=d2, max_r=1.5, sep=5.0)
        add_bench_safe(scene, 3615.8, -2624.8, yaw_deg=300.0, length=1.7, domain=d2)

    # 7. StVO signs, bollards, benches, planters, hedges, lamps & trees
    # Cycle 3: platform benches & trash bins along bus ribbons p455 & p457 + forecourt edge
    yaw_b455 = math.degrees(math.atan2(p455[-1][1] - p455[0][1], p455[-1][0] - p455[0][0]))
    yaw_b457 = math.degrees(math.atan2(p457[-1][1] - p457[0][1], p457[-1][0] - p457[0][0]))
    for bx, bz, byaw in [(3577.0, -2613.9, yaw_b455), (3571.0, -2610.1, yaw_b455),
                         (3570.4, -2598.5, yaw_b457), (3561.2, -2594.5, yaw_b457),
                         (3584.5, -2625.5, 115.0), (3592.0, -2640.0, 60.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=byaw, length=1.75, domain=d2)
        add_trash_bin_safe(scene, bx + 1.1 * math.cos(math.radians(byaw)), bz + 1.1 * math.sin(math.radians(byaw)),
                           domain=d2, blue=False)

    for sx, sz, code in [(3578.0, -2618.0, "H"), (3562.0, -2600.0, "H"), (3594.0, -2638.0, "Z205"),
                         (3748.0, -2610.0, "Z274-30")]:
        add_grounded_stvo(scene, sx, sz, yaw_deg=20.0, code=code, domain=d2)

    for bx, bz in [(3582.0, -2612.0), (3569.0, -2604.0), (3754.0, -2605.0), (3775.0, -2612.0), (3590.0, -2642.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post", domain=d2)

    for mx, mz, gy in island_slabs:
        add_bench_safe(scene, mx, mz + 0.4, yaw_deg=track_yaw + 90.0, length=1.6, domain=d2)
    for bx, bz, yaw in [(3586.0, -2628.0, 115.0), (3578.0, -2608.0, 20.0), (3762.0, -2614.0, 90.0),
                        (3564.0, -2588.0, 195.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=d2)
    for px, pz in [(3572.0, -2620.0), (3588.0, -2634.0), (3562.0, -2608.0), (3586.0, -2602.0)]:
        add_planter_safe(scene, px, pz, seed=hash((px, pz)) & 0xFFFF, domain=d2)
    add_postbox_safe(scene, 3604.0, -2640.0, domain=d2)

    add_hedge_safe(scene, [(3735.0, -2624.0), (3778.0, -2628.0)], height=1.05, width=0.75, seed=501, domain=d2)
    add_hedge_safe(scene, [(3615.0, -2575.0), (3655.0, -2582.0)], height=1.05, width=0.75, seed=502, domain=d2)
    add_hedge_safe(scene, [(3835.0, -2650.0), (3870.0, -2655.0)], height=1.05, width=0.75, seed=503, domain=d2)

    for tx, tz in [(3622.0, -2644.0), (3638.0, -2598.0), (3698.0, -2622.0), (3742.0, -2636.0),
                   (3782.0, -2634.0), (3610.0, -2612.0), (3700.0, -2678.0), (3722.0, -2572.0),
                   (3596.0, -2680.0), (3750.0, -2770.0), (3650.0, -2815.0), (3590.0, -2695.0),
                   (3628.0, -2670.0), (3668.0, -2692.0), (3710.0, -2712.0), (3582.0, -2732.0),
                   (3608.0, -2768.0), (3636.0, -2792.0), (3672.0, -2778.0), (3694.0, -2816.0)]:
        add_tree_safe(scene, tx, tz, species=("linden", "oak", "birch", "linden")[int(tx) % 4], scale=0.92,
                      yaw_deg=(tx * 5) % 360, domain=d2)

    for lx_, lz_ in [(3584.0, -2620.0), (3750.0, -2618.0), (3688.0, -2632.0), (3612.0, -2650.0)]:
        sx, sz = safe_spot(scene, lx_, lz_, pad=0.7, domain=d2)
        if is_clear_point(scene, sx, sz, pad=0.5):
            try:
                scene.add_lamp_row([(sx, sz)], spacing=28.0, style="de_galv_led", min_dedup_m=10.0, height=7.8)
            except Exception:
                pass


# ==============================================================================
# East institutional compound / Keilsberg details (Block 5 & Block 6)
# ==============================================================================

def add_polizei_keilsberg_details(scene):
    def de(x, z):
        return x >= SEAM_SX2 + 0.5 and BBOX[1] - 1.5 >= x and BBOX[2] + 1.5 <= z <= SEAM_Z - 0.5

    # 1. Forecourt paving around Bereitschaftspolizei bus stop & compound courtyards
    add_paving_area(scene, 4245.0, 4335.0, -2722.0, -2675.0, grid_step=12.0, domain=de)
    add_paving_area(scene, 4185.0, 4270.0, -2535.0, -2492.0, grid_step=12.0, domain=de)

    # 2. Institutional entrance totem signs
    add_station_totem(scene, 4256.0, -2700.0, yaw_deg=165.0, sign_mat="SignPolizeiDE", width=4.0, height=2.8, domain=de)
    add_station_totem(scene, 4246.0, -2518.0, yaw_deg=10.0, sign_mat="SignErstaufnahmeDE", width=3.8, height=2.5, domain=de)
    add_station_totem(scene, 4362.0, -2665.0, yaw_deg=170.0, sign_mat="SignKantineDE", width=2.4, height=2.1, domain=de)

    # 3. NVV stop pylons + shelters at Bereitschaftspolizei & Eckhardsborn poles
    add_nvv_pylon_safe(scene, 4307.2, -2704.2, yaw_deg=40.0, domain=de)
    add_nvv_pylon_safe(scene, 4280.5, -2685.3, yaw_deg=220.0, domain=de)
    add_bus_shelter_safe(scene, (4312.0, -2712.0), yaw=42.0, bays=2, domain=de)
    add_bus_shelter_safe(scene, (4276.0, -2690.0), yaw=222.0, bays=2, domain=de)
    add_nvv_pylon_safe(scene, 4177.2, -2757.8, yaw_deg=120.0, domain=de)

    # 4. Security bollards along gateway & compound entrances
    for bx, bz in [(4252.0, -2704.0), (4260.0, -2706.0), (4268.0, -2708.0),
                   (4258.0, -2518.0), (4246.0, -2522.0), (4268.0, -2524.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post" if (int(bx) % 2 == 0) else "urban_bollard", domain=de)

    # 5. Perimeter hedges around institutional courtyards
    add_hedge_safe(scene, [(4215.0, -2738.0), (4258.0, -2734.0)], height=1.25, width=0.85, seed=511, domain=de)
    add_hedge_safe(scene, [(4192.0, -2485.0), (4244.0, -2479.0)], height=1.10, width=0.78, seed=514, domain=de)

    # 6. Grounded StVO signs
    for sx, sz, code in [(4288.0, -2706.0, "H"), (4298.0, -2684.0, "H"), (4244.0, -2704.0, "Z274-30"),
                         (4204.0, -2486.0, "Z205"), (4316.0, -2722.0, "Z205"), (4178.0, -2550.0, "Z205")]:
        add_grounded_stvo(scene, sx, sz, yaw_deg=20.0, code=code, domain=de)

    # 7. Benches, planters, native trees & lamps
    for bx, bz, yaw in [(4228.0, -2704.0, 15.0), (4342.0, -2712.0, 195.0), (4202.0, -2504.0, 90.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=de)
    for px, pz in [(4232.0, -2710.0), (4335.0, -2718.0), (4206.0, -2498.0)]:
        add_planter_safe(scene, px, pz, seed=hash((px, pz)) & 0xFFFF, domain=de)
    # Cycle 3 OSM micro-props in East block: street-map info board (4347.0,-2832.7), post box (4295.7,-2670.8), bins
    add_micro_info_sign_safe(scene, 4347.0, -2832.7, yaw_deg=170.0, kind="map", domain=de)
    add_micro_info_sign_safe(scene, 4347.0, -2826.0, yaw_deg=170.0, kind="map", domain=de)
    add_postbox_safe(scene, 4295.7, -2670.8, domain=de)
    for bx, bz in [(4292.0, -2674.0), (4312.0, -2708.0), (4222.0, -2502.0)]:
        add_trash_bin_safe(scene, bx, bz, domain=de, blue=True)

    # Institutional campus trees + outer rail-buffer trees
    for tx, tz in [(4210.0, -2512.0), (4252.0, -2492.0), (4306.0, -2496.0), (4368.0, -2512.0),
                   (4420.0, -2510.0), (4242.0, -2748.0), (4320.0, -2740.0), (4396.0, -2774.0),
                   (4274.0, -2800.0), (4212.0, -2778.0), (4410.0, -2680.0), (4188.0, -2605.0),
                   (4186.0, -2660.0), (4182.0, -2715.0), (4340.0, -2805.0), (4408.0, -2745.0),
                   (4238.0, -2635.0), (4318.0, -2610.0), (4352.0, -2575.0), (4436.0, -2640.0),
                   (4272.0, -2832.0), (4378.0, -2822.0), (4196.0, -2822.0), (4428.0, -2800.0),
                   # Cycle 5: extra campus/courtyard tree candidates (Bereitschaftspolizei & Erstaufnahme)
                   (4235.0, -2745.0), (4265.0, -2770.0), (4305.0, -2785.0), (4345.0, -2760.0),
                   (4385.0, -2735.0), (4415.0, -2710.0), (4395.0, -2650.0), (4355.0, -2615.0),
                   (4295.0, -2625.0), (4245.0, -2655.0), (4205.0, -2685.0), (4195.0, -2755.0),
                   (4225.0, -2805.0), (4285.0, -2820.0), (4340.0, -2825.0), (4410.0, -2825.0)]:
        sp = ("linden", "oak", "birch", "conifer")[(int(tx) // 2) % 4]
        add_tree_safe(scene, tx, tz, species=sp, scale=0.92 + 0.06 * (int(tx) % 3), yaw_deg=(tx * 11) % 360, domain=de)

    for lx, lz in [(4252.0, -2706.0), (4304.0, -2714.0), (4212.0, -2520.0), (4346.0, -2495.0), (4202.0, -2780.0), (4370.0, -2780.0)]:
        sx, sz = safe_spot(scene, lx, lz, pad=0.7, domain=de)
        if is_clear_point(scene, sx, sz, pad=0.5) and de(sx, sz):
            try:
                scene.add_lamp_row([(sx, sz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=8.0)
            except Exception:
                pass


def add_keilsberg_north_details(scene):
    def dne(x, z):
        return x >= SEAM_NX2 + 0.5 and -2599.5 <= z <= BBOX[3] - 1.5 and BBOX[1] - 1.5 >= x

    # Keilsberg pocket park paving, Erstaufnahme forecourt pad, totems, hedges, benches, planters, trees, lamps & StVO
    add_paving_area(scene, 4188.0, 4268.0, -2490.0, -2410.0, grid_step=12.0, domain=dne)
    add_paving_area(scene, 4185.0, 4270.0, -2535.0, -2492.0, grid_step=12.0, domain=dne)
    add_station_totem(scene, 4200.0, -2442.0, yaw_deg=70.0, sign_mat="SignKeilsbergDE", width=3.0, height=2.3, domain=dne)
    add_station_totem(scene, 4246.0, -2518.0, yaw_deg=10.0, sign_mat="SignErstaufnahmeDE", width=3.8, height=2.5, domain=dne)
    for bx, bz in [(4258.0, -2518.0), (4246.0, -2522.0), (4268.0, -2524.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post", domain=dne)

    add_hedge_safe(scene, [(4226.0, -2432.6), (4262.0, -2424.6)], height=1.10, width=0.78, seed=531, domain=dne)
    add_hedge_safe(scene, [(4275.0, -2350.0), (4335.0, -2342.0)], height=1.05, width=0.75, seed=533, domain=dne)

    for bx, bz, yaw in [(4202.0, -2458.0, 90.0), (4230.0, -2422.0, 20.0), (4300.0, -2350.0, 180.0), (4370.0, -2410.0, 0.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=dne)
    for bx, bz in [(4210.0, -2462.0), (4256.0, -2428.0), (4318.0, -2372.0)]:
        add_trash_bin_safe(scene, bx, bz, domain=dne, blue=True)
    add_micro_info_sign_safe(scene, 4192.0, -2436.0, yaw_deg=70.0, kind="map", domain=dne)
    for px, pz in [(4206.0, -2452.0), (4236.0, -2426.0), (4310.0, -2348.0)]:
        add_planter_safe(scene, px, pz, seed=hash((px, pz)) & 0xFFFF, domain=dne)
    for bx, bz in [(4212.0, -2448.0), (4198.0, -2464.0), (4250.0, -2438.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post", domain=dne)
    add_postbox_safe(scene, 4216.0, -2462.0, domain=dne)

    for sx, sz, code in [(4214.0, -2460.0, "Z205"), (4292.0, -2362.0, "H"), (4380.0, -2404.0, "Z274-30"),
                         (4248.0, -2444.0, "H")]:
        add_grounded_stvo(scene, sx, sz, yaw_deg=10.0, code=code, domain=dne)

    for tx, tz in [(4210.0, -2462.0), (4252.0, -2432.0), (4306.0, -2436.0), (4368.0, -2464.0),
                   (4242.0, -2368.0), (4350.0, -2388.0), (4392.0, -2440.0), (4426.0, -2394.0),
                   (4192.0, -2380.0), (4218.0, -2305.0), (4245.0, -2245.0), (4270.0, -2175.0),
                   (4305.0, -2220.0), (4330.0, -2285.0), (4360.0, -2240.0), (4388.0, -2310.0),
                   (4415.0, -2255.0), (4428.0, -2330.0), (4198.0, -2260.0), (4232.0, -2200.0),
                   (4280.0, -2295.0), (4345.0, -2170.0), (4405.0, -2180.0), (4415.0, -2465.0),
                   (4186.0, -2495.0), (4265.0, -2395.0), (4318.0, -2375.0), (4382.0, -2350.0),
                   (4080.0, -2400.0), (4088.0, -2255.0), (4104.0, -2295.0), (4116.0, -2480.0),
                   (4135.0, -2530.0), (4158.0, -2390.0), (4172.0, -2270.0), (4198.0, -2175.0),
                   (4210.0, -2516.0), (4252.0, -2494.0), (4306.0, -2498.0), (4368.0, -2516.0),
                   (4420.0, -2512.0), (4072.0, -2540.0), (4122.0, -2205.0), (4285.0, -2505.0),
                   # Cycle 5: additional Keilsberg parkette / street tree candidates
                   (4215.0, -2480.0), (4240.0, -2455.0), (4275.0, -2440.0), (4320.0, -2435.0),
                   (4355.0, -2420.0), (4400.0, -2415.0), (4385.0, -2280.0), (4335.0, -2250.0),
                   (4295.0, -2215.0), (4250.0, -2235.0), (4195.0, -2320.0), (4160.0, -2285.0),
                   (4110.0, -2335.0), (4120.0, -2445.0), (4140.0, -2560.0), (4200.0, -2580.0)]:
        sp = ("linden", "oak", "birch", "conifer")[(int(tx) // 3) % 4]
        add_tree_safe(scene, tx, tz, species=sp, scale=0.90 + 0.06 * (int(tx) % 3), yaw_deg=(tx * 9) % 360, domain=dne)

    for lx, lz in [(4206.0, -2460.0), (4262.0, -2380.0), (4312.0, -2310.0), (4374.0, -2230.0), (4420.0, -2410.0)]:
        sx, sz = safe_spot(scene, lx, lz, pad=0.7, domain=dne)
        if is_clear_point(scene, sx, sz, pad=0.5) and dne(sx, sz):
            try:
                scene.add_lamp_row([(sx, sz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=8.0)
            except Exception:
                pass


# ==============================================================================
# Compact primary-street facade details & rooftop clutter
# ==============================================================================

def _face_pt(fr, u, y, d):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _face_quad(scene, fr, u0, u1, y0, y1, d, mat, n_sign=1, expected_n=None, uv_scale=2.0, uv_rect=None):
    nx, nz = fr["nx"] * n_sign, fr["nz"] * n_sign
    en = expected_n if expected_n is not None else (nx, 0, nz)
    p0 = _face_pt(fr, u0, y0, d)
    p1 = _face_pt(fr, u1, y0, d)
    p2 = _face_pt(fr, u1, y1, d)
    p3 = _face_pt(fr, u0, y1, d)
    add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=uv_scale, expected_n=en, uv_rect=uv_rect)


def add_compact_entry_portal(scene, bh, fk, u_c, portal_mat="granite_de", door_mat="plinth_dark_de",
                             awning_mat=None, width=1.08, height=2.18):
    """Lightweight ~36-tri proud German Haustuer portal with jambs, lintel, door, step and Vordach canopy."""
    fr = bh.faces[fk]
    y0 = float(fr["y_base"])
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    # Jambs (front + inner reveal)
    for su0, su1, side in ((u0 - 0.15, u0, 1), (u1, u1 + 0.15, -1)):
        _face_quad(scene, fr, su0, su1, y0, y1 + 0.16, 0.115, portal_mat, uv_scale=2.0)
        _face_quad(scene, fr, su0, su1, y0, y1 + 0.16, 0.012, portal_mat, uv_scale=2.0)
    # Lintel
    _face_quad(scene, fr, u0 - 0.20, u1 + 0.20, y1 + 0.02, y1 + 0.22, 0.14, portal_mat, uv_scale=2.0)
    # Door panel proud + vertical kickplate strip
    _face_quad(scene, fr, u0 + 0.05, u1 - 0.05, y0 + 0.02, y1 - 0.02, 0.045, door_mat, uv_scale=1.5)
    _face_quad(scene, fr, u0 + 0.60, u0 + 0.655, y0 + 0.02, y0 + 0.95, 0.062, "GalvSteelDE", uv_scale=1.0)
    # Grounded stone doorway step (buried down to y_base - 0.85 -> reaches sloping terrain)
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    sx0, sz0 = fr["p0"][0] + ux * (u0 - 0.18) + nx * 0.14, fr["p0"][1] + uz * (u0 - 0.18) + nz * 0.14
    sx1, sz1 = fr["p0"][0] + ux * (u1 + 0.18) + nx * 0.14, fr["p0"][1] + uz * (u1 + 0.18) + nz * 0.14
    step_top = y0 + 0.03
    step_out = 0.48
    # top tread
    p0 = (sx0, step_top, sz0); p1 = (sx1, step_top, sz1)
    p2 = (sx1 + nx * step_out, step_top, sz1 + nz * step_out); p3 = (sx0 + nx * step_out, step_top, sz0 + nz * step_out)
    add_quad_world(scene, p0, p1, p2, p3, "StationConcreteDE", uv_scale=2.0, expected_n=(0, 1, 0))
    # outer front + side skirts buried -0.95m
    add_quad_world(scene, (p3[0], step_top - 0.95, p3[2]), (p2[0], step_top - 0.95, p2[2]),
                   p2, p3, "StationConcreteDarkDE", 2.0, expected_n=(nx, 0, nz))
    add_quad_world(scene, (p0[0], step_top - 0.95, p0[2]), (p3[0], step_top - 0.95, p3[2]),
                   p3, p0, "StationConcreteDarkDE", 2.0, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, (p2[0], step_top - 0.95, p2[2]), (p1[0], step_top - 0.95, p1[2]),
                   p1, p2, "StationConcreteDarkDE", 2.0, expected_n=(ux, 0, uz))
    # Sloped Vordach canopy (slab) from wall to 0.72m proud, 2.55..2.73m above plinth
    cano_w = width + 0.55
    cu0, cu1 = u_c - cano_w * 0.5, u_c + cano_w * 0.5
    cy_wall = y1 + 0.34; cy_out = y1 + 0.18; depth_c = 0.74; thick = 0.10
    c_wall = [_face_pt(fr, cu0, cy_wall, 0.02), _face_pt(fr, cu1, cy_wall, 0.02),
              _face_pt(fr, cu1, cy_wall, depth_c), _face_pt(fr, cu0, cy_wall, depth_c)]
    c_out = [_face_pt(fr, cu0, cy_out, 0.02), _face_pt(fr, cu1, cy_out, 0.02),
             _face_pt(fr, cu1, cy_out, depth_c), _face_pt(fr, cu0, cy_out, depth_c)]
    aw_mat = rmat(awning_mat or "DarkMetalFrameDE")
    # top sloped surface
    add_quad_world(scene, c_wall[0], c_wall[1], c_wall[2], c_wall[3], aw_mat, 2.0, expected_n=(0, 1, 0))
    # underside sloped
    add_quad_world(scene, c_out[0], c_out[1], c_out[2], c_out[3], "FenceDarkDE", 2.0, expected_n=(0, -1, 0))
    # front fascia edge
    add_quad_world(scene, (c_wall[3][0], c_wall[3][1] - thick, c_wall[3][2]), (c_wall[2][0], c_wall[2][1] - thick, c_wall[2][2]),
                   c_wall[2], c_wall[3], aw_mat, 2.0, expected_n=(nx, 0, nz))
    # side edges
    add_quad_world(scene, c_wall[0], c_wall[3], c_out[3], c_out[0], aw_mat, 2.0, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, c_wall[2], c_wall[1], c_out[1], c_out[2], aw_mat, 2.0, expected_n=(ux, 0, uz))
    # 2 angled support brackets
    for su in (cu0 + 0.16, cu1 - 0.16):
        b_top = _face_pt(fr, su, cy_wall - 0.10, depth_c - 0.10)
        b_bot = _face_pt(fr, su, cy_wall - 0.55, 0.04)
        add_quad_world(scene, (b_top[0] - ux * 0.025, b_top[1], b_top[2] - uz * 0.025),
                       (b_top[0] + ux * 0.025, b_top[1], b_top[2] + uz * 0.025),
                       (b_bot[0] + ux * 0.025, b_bot[1], b_bot[2] + uz * 0.025),
                       (b_bot[0] - ux * 0.025, b_bot[1], b_bot[2] - uz * 0.025), "FenceDarkDE", 2.0, expected_n=(nx, 0, nz))


def add_secondary_entrance_door(scene, fr, u_c, frame_mat="DormerTrimDE", door_mat="plinth_dark_de",
                                width=0.98, height=2.06, portal_mat="granite_de", canopy_mat=None):
    """Lean grounded rear/side residential entrance door: proud dark surround + recessed
    door panel + grounded concrete/granite threshold step with buried front skirt.
    Cycle 5: adds a stone/steel lintel band and a small sloped rain canopy (Vordach) above the door."""
    y0 = float(fr["y_base"]) + 0.02
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    # outer frame surround (dark trim)
    _face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y0 - 0.02, y1 + 0.14, 0.050, frame_mat, uv_scale=1.5)
    # door leaf panel slightly proud of wall inside frame
    _face_quad(scene, fr, u0, u1, y0, y1, 0.070, door_mat, uv_scale=1.5)
    # Cycle 5: stone/steel lintel band above the door surround
    lint_mat = portal_mat if portal_mat else "granite_de"
    _face_quad(scene, fr, u0 - 0.20, u1 + 0.20, y1 + 0.16, y1 + 0.28, 0.085, lint_mat, uv_scale=2.0)
    # threshold step: clamp protrusion so outboard edge stays clear of asphalt
    nx, nz = fr["nx"], fr["nz"]; ux, uz = fr["ux"], fr["uz"]
    step_out = 0.0
    for cand_out in (0.44, 0.30, 0.18, 0.10):
        ok_step = True
        for su in (u0 - 0.10, 0.5 * (u0 + u1), u1 + 0.10):
            px = fr["p0"][0] + ux * su + nx * (0.06 + cand_out)
            pz = fr["p0"][1] + uz * su + nz * (0.06 + cand_out)
            if not is_clear_point(scene, px, pz, pad=0.04):
                ok_step = False; break
        if ok_step:
            step_out = cand_out; break
    if step_out >= 0.10:
        sx0 = fr["p0"][0] + ux * (u0 - 0.16) + nx * 0.05; sz0 = fr["p0"][1] + uz * (u0 - 0.16) + nz * 0.05
        sx1 = fr["p0"][0] + ux * (u1 + 0.16) + nx * 0.05; sz1 = fr["p0"][1] + uz * (u1 + 0.16) + nz * 0.05
        st = y0 - 0.01
        p2 = (sx1 + nx * step_out, st, sz1 + nz * step_out)
        p3 = (sx0 + nx * step_out, st, sz0 + nz * step_out)
        add_quad_world(scene, (sx0, st, sz0), (sx1, st, sz1), p2, p3, portal_mat, 2.0, expected_n=(0, 1, 0))
        add_quad_world(scene, (p3[0], st - 0.95, p3[2]), (p2[0], st - 0.95, p2[2]), p2, p3,
                       "StationConcreteDarkDE", 2.0, expected_n=(nx, 0, nz))
    # Cycle 5: small steel/stone door canopy (clamped depth so outboard edge stays strictly off asphalt)
    can_mat = canopy_mat or frame_mat
    cano_w = width + 0.42
    cu0, cu1 = u_c - cano_w * 0.5, u_c + cano_w * 0.5
    cano_depth = 0.0
    for cand_d in (0.58, 0.42, 0.30, 0.20):
        ok_c = True
        for su in (cu0, u_c, cu1):
            px = fr["p0"][0] + ux * su + nx * (0.05 + cand_d)
            pz = fr["p0"][1] + uz * su + nz * (0.05 + cand_d)
            if not is_clear_point(scene, px, pz, pad=0.05):
                ok_c = False; break
        if ok_c:
            cano_depth = cand_d; break
    if cano_depth >= 0.20:
        cy_wall = y1 + 0.34
        cy_out = cy_wall - 0.14 * (cano_depth / 0.58)
        a0 = _face_pt(fr, cu0, cy_wall, 0.03); a1 = _face_pt(fr, cu1, cy_wall, 0.03)
        a2 = _face_pt(fr, cu1, cy_out, cano_depth); a3 = _face_pt(fr, cu0, cy_out, cano_depth)
        add_quad_world(scene, a0, a1, a2, a3, can_mat, 1.6, expected_n=(0, 1, 0))
        add_quad_world(scene, a2, a1, (a1[0], a1[1] - 0.07, a1[2]), (a2[0], a2[1] - 0.07, a2[2]),
                       can_mat, 1.6, expected_n=(nx, 0, nz))


def add_compact_balcony(scene, fr, u_c, y_floor, width=2.05, depth=1.05, style="metal_railing"):
    """Compact ~32-tri balcony with slab, brackets, railing/parapet, optionally flower box."""
    y_t = float(y_floor) + 0.05
    y_b = y_t - 0.15
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    p_in0 = _face_pt(fr, u0, y_t, 0.02); p_in1 = _face_pt(fr, u1, y_t, 0.02)
    p_ou1 = _face_pt(fr, u1, y_t, depth); p_ou0 = _face_pt(fr, u0, y_t, depth)
    b_in0 = _face_pt(fr, u0, y_b, 0.02); b_in1 = _face_pt(fr, u1, y_b, 0.02)
    b_ou1 = _face_pt(fr, u1, y_b, depth); b_ou0 = _face_pt(fr, u0, y_b, depth)
    # slab top + bottom + front + sides
    add_quad_world(scene, p_in0, p_in1, p_ou1, p_ou0, "StationConcreteDE", 2.0, expected_n=(0, 1, 0))
    add_quad_world(scene, b_in0, b_in1, b_ou1, b_ou0, "plinth_dark_de", 2.0, expected_n=(0, -1, 0))
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    add_quad_world(scene, b_ou0, b_ou1, p_ou1, p_ou0, "StationConcreteDE", 2.0, expected_n=(nx, 0, nz))
    add_quad_world(scene, b_in0, b_ou0, p_ou0, p_in0, "StationConcreteDE", 2.0, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, b_ou1, b_in1, p_in1, p_ou1, "StationConcreteDE", 2.0, expected_n=(ux, 0, uz))
    # 2 support brackets under slab
    for su in (u0 + 0.25, u1 - 0.25):
        bt = _face_pt(fr, su, y_b, depth - 0.05); bb = _face_pt(fr, su, y_b - 0.48, 0.03)
        add_quad_world(scene, (bt[0] - ux * 0.03, bt[1], bt[2] - uz * 0.03),
                       (bt[0] + ux * 0.03, bt[1], bt[2] + uz * 0.03),
                       (bb[0] + ux * 0.03, bb[1], bb[2] + uz * 0.03),
                       (bb[0] - ux * 0.03, bb[1], bb[2] - uz * 0.03), "FenceDarkDE", 2.0, expected_n=(nx, 0, nz))
    # Railing: front top rail, mid rail, 2 end rails, 5 infill balusters
    rh = 1.02
    def rail_quad(pa, pb, h, mat):
        add_quad_world(scene, pa, pb, (pb[0], pb[1] + h, pb[2]), (pa[0], pa[1] + h, pa[2]),
                       mat, 2.0, expected_n=(nx, 0, nz))
    p_f0 = _face_pt(fr, u0, y_t, depth - 0.03); p_f1 = _face_pt(fr, u1, y_t, depth - 0.03)
    rmat_rail = "FenceDarkDE" if style == "metal_railing" else "plaster_grey_de"
    if style == "metal_railing":
        # top handrail (thin plane) + 2nd rail + vertical bars (single quads facing outward)
        add_quad_world(scene, p_f0, p_f1, (p_f1[0], p_f1[1] + rh, p_f1[2]), (p_f0[0], p_f0[1] + rh, p_f0[2]),
                       rmat_rail, 2.0, expected_n=(nx, 0, nz))
        for frac in (0.55, 0.25):
            add_quad_world(scene, (p_f0[0], p_f0[1] + rh * frac, p_f0[2]), (p_f1[0], p_f1[1] + rh * frac, p_f1[2]),
                           (p_f1[0], p_f1[1] + rh * frac + 0.045, p_f1[2]), (p_f0[0], p_f0[1] + rh * frac + 0.045, p_f0[2]),
                           rmat_rail, 2.0, expected_n=(nx, 0, nz))
        for k in range(6):
            t = k / 5.0
            bx = p_f0[0] + (p_f1[0] - p_f0[0]) * t
            bz = p_f0[2] + (p_f1[2] - p_f0[2]) * t
            by = p_f0[1] + (p_f1[1] - p_f0[1]) * t
            add_quad_world(scene, (bx - ux * 0.02, by, bz - uz * 0.02), (bx + ux * 0.02, by, bz + uz * 0.02),
                           (bx + ux * 0.02, by + rh, bz + uz * 0.02), (bx - ux * 0.02, by + rh, bz - uz * 0.02),
                           rmat_rail, 2.0, expected_n=(nx, 0, nz))
        # side railings
        for pa, pb, en in ((p_in0, p_f0, (-ux, 0, -uz)), (p_f1, p_in1, (ux, 0, uz))):
            add_quad_world(scene, pa, pb, (pb[0], pb[1] + rh, pb[2]), (pa[0], pa[1] + rh, pa[2]),
                           rmat_rail, 2.0, expected_n=en)
    else:
        # Solid parapet + front box flowers
        add_quad_world(scene, p_f0, p_f1, (p_f1[0], p_f1[1] + 0.88, p_f1[2]), (p_f0[0], p_f0[1] + 0.88, p_f0[2]),
                       rmat_rail, 2.0, expected_n=(nx, 0, nz))
        for pa, pb, en in ((p_in0, p_f0, (-ux, 0, -uz)), (p_f1, p_in1, (ux, 0, uz))):
            add_quad_world(scene, pa, pb, (pb[0], pb[1] + 0.88, pb[2]), (pa[0], pa[1] + 0.88, pa[2]),
                           rmat_rail, 2.0, expected_n=en)
    # Flower box planter on front railing center
    fb_a = _face_pt(fr, u_c - 0.62, y_t + rh - 0.22, depth + 0.02)
    fb_b = _face_pt(fr, u_c + 0.62, y_t + rh - 0.22, depth + 0.02)
    fb_c = _face_pt(fr, u_c + 0.62, y_t + rh - 0.06, depth + 0.20)
    fb_d = _face_pt(fr, u_c - 0.62, y_t + rh - 0.06, depth + 0.20)
    add_quad_world(scene, fb_d, fb_c, (fb_c[0], fb_c[1] + 0.18, fb_c[2]), (fb_d[0], fb_d[1] + 0.18, fb_d[2]),
                   "BlossomPinkDE", 1.5, expected_n=(nx, 0, nz))
    add_quad_world(scene, (fb_a[0], fb_a[1] - 0.14, fb_a[2]), (fb_b[0], fb_b[1] - 0.14, fb_b[2]), fb_c, fb_d,
                   "AwningGreenDE", 1.5, expected_n=(nx, 0, nz))


def add_roof_clutter(scene, bh, corners, idx=0, is_flat=False, add_chimney=True, add_hvac=False):
    """Add grounded rooftop chimneys (pitched) or HVAC units (flat) within/on the building roof volume."""
    cx = sum(p[0] for p in corners) / len(corners)
    cz = sum(p[1] for p in corners) / len(corners)
    # find longest face for ridge direction
    faces = [str(i) for i in range(len(corners)) if str(i) in bh.faces]
    if not faces:
        return
    longest = max(faces, key=lambda fk: bh.faces[fk]["L"])
    fr = bh.faces[longest]
    ux, uz = fr["ux"], fr["uz"]
    L_long = fr["L"]
    L_short = min(bh.faces[str(i)]["L"] for i in range(len(corners)) if str(i) in bh.faces)
    eave_y = float(bh.eave_y)
    roof_h = float(bh.roof_h)

    if add_chimney and not is_flat and roof_h > 1.2 and L_long > 6.0 and L_short > 5.0:
        # place 1 brick chimney along ridge
        offs = [L_long * (0.16 if idx % 2 == 0 else -0.17)]
        for ou in offs:
            px = cx + ux * ou; pz = cz + uz * ou
            y_bot = eave_y + roof_h * 0.35
            y_top = eave_y + roof_h + 0.78
            add_box_world(scene, px - 0.27, px + 0.27, y_bot, y_top, pz - 0.27, pz + 0.27,
                          "brick_red_de", 2.0, skip_bottom=True)
            # concrete cap slab
            add_box_world(scene, px - 0.36, px + 0.36, y_top, y_top + 0.13, pz - 0.36, pz + 0.36,
                          "plaster_grey_de", 2.0, skip_bottom=True)

    if add_hvac and is_flat:
        deck_y = eave_y + 0.16
        # 1-2 silver HVAC units inside roof deck
        offsets = [(0.16 * L_long, 0.14 * L_short)] if L_long < 18.0 or idx % 2 == 0 else [(-0.18 * L_long, 0.15 * L_short), (0.18 * L_long, -0.15 * L_short)]
        for (du, dv) in offsets:
            nx_f, nz_f = fr["nx"], fr["nz"]
            px = cx + ux * du + nx_f * dv
            pz = cz + uz * du + nz_f * dv
            hw_x, hw_z = 1.15, 0.85
            h_h = 1.35 if idx % 2 == 0 else 1.15
            add_box_world(scene, px - hw_x, px + hw_x, deck_y - 0.08, deck_y + h_h, pz - hw_z, pz + hw_z,
                          "HVACUnitDE", 2.0, skip_bottom=True)
            # twin fan shrouds on top
            for fx_o in (-0.52, 0.52):
                add_cyl_world(scene, px + ux * fx_o, pz + uz * fx_o, deck_y + h_h, deck_y + h_h + 0.22,
                              0.38, "FenceDarkDE", segs=10, cap_top=True)


def _roof_slope_point(fr, s_frac, d_out, overhang=0.32):
    """World-XZ point on the roof slope belonging to face `fr` (outward lateral distance d_out from wall plane)."""
    p0 = fr["p0"]
    u = s_frac * fr["L"]
    return (p0[0] + fr["ux"] * u + fr["nx"] * d_out, p0[1] + fr["uz"] * u + fr["nz"] * d_out)


def _roof_exact_y(q, L_short, y_e, y_r, roof, u, L_long, over=0.32):
    """Exact mesh roof surface height at inward distance q (-over = outer eave edge, L_short/2 = ridge).
    Matches architecture._build_pitched_roof: slopes rise linearly inward from eave (q=-over, y_e)
    to ridge (q=L_short/2, y_r); hip end slopes taper down beyond half_r along the long axis."""
    ridge_q = 0.5 * L_short
    t = max(0.0, min(1.0, (q + over) / max(0.05, ridge_q + over)))
    if u < -0.05 or u > L_long + 0.05:
        return None
    y_slope = y_e + (y_r - y_e) * t
    if roof == "gable":
        return y_slope
    half_r = max(0.0, 0.5 * L_long - 0.5 * L_short + 0.4)
    u_mid = 0.5 * L_long
    off = abs(u - u_mid)
    if off <= half_r + 1e-6:
        return y_slope
    u_end = -over if u < u_mid else L_long + over
    frac_end = abs(u_end - u_mid)
    if frac_end <= half_r + 0.05 or off >= frac_end + 0.05:
        return None
    t_end = (off - half_r) / (frac_end - half_r)
    # hip end plane runs from ridge end (u=u_mid +/- half_r, q=L_short/2, y_r) to eave corner (u_end, q=-over, y_e)
    y_corner_line = y_e + (y_r - y_e) * max(0.0, min(1.0, (q + over) / max(0.05, ridge_q + over)))
    return y_corner_line - (y_r - y_corner_line) * max(0.0, min(1.0, t_end))


def add_roof_dormer_and_skylights(scene, bh, corners, idx=0, area=0.0):
    """Cycle 3: attic dormers (Dachgauben) & flush dark roof skylights on pitched gable/hip houses.
    Inward coordinate q measured from each long face wall plane (q=-over outer eave, q=L_short/2 ridge).
    Skylights: 2 quads precisely conformal to the roof plane (lift 0.075m), never over asphalt below 5.35m.
    Dormers: front wall + THA7 window + 2 side cheeks + mini pitched roof cap, sunk 0.35m into slope;
    skipped on slopes whose front projection is within 1.3m of asphalt."""
    if bh.roof not in ("gable", "hip") or len(corners) != 4:
        return
    faces = bh.faces
    L0 = float(faces["0"]["L"]); L1 = float(faces["1"]["L"])
    if L0 >= L1:
        fk_l, fk_r = "0", "2"
        L_long = L0; L_short = L1
    else:
        fk_l, fk_r = "1", "3"
        L_long = L1; L_short = L0
    eave_y = float(bh.eave_y)
    roof_h = float(bh.roof_h)
    y_e = eave_y - 0.08
    y_r = eave_y + roof_h
    over = 0.32
    ridge_q = 0.5 * L_short
    half_r = max(0.0, 0.5 * L_long - 0.5 * L_short + 0.4)
    usable_half = (0.5 * L_long - 0.60) if bh.roof == "gable" else (half_r - 0.85)
    if usable_half < 0.55:
        return
    q_min = 0.55
    q_max = ridge_q - 0.60
    if q_max < q_min + 0.45:
        return
    slope_dy = (y_r - y_e) / max(0.05, ridge_q + over)
    nn_s = math.hypot(1.0, slope_dy)

    def slope_normal(fk):
        fr = faces[fk]
        return (fr["nx"] * slope_dy / nn_s, 1.0 / nn_s, fr["nz"] * slope_dy / nn_s)

    def wpt(fk, u, q, y):
        """World point at ridge-coordinate u (0..L_long along long-axis direction of fk_l) and inward q."""
        fr = faces[fk]
        u_face = u if fk == fk_l else (L_long - u)
        return (fr["p0"][0] + fr["ux"] * u_face - fr["nx"] * q, y,
                fr["p0"][1] + fr["uz"] * u_face - fr["nz"] * q)

    def clear_above_road(p_xyz, min_h=5.35):
        x, y, z = p_xyz
        if scene.fsb.has_asphalt(x, z):
            gy = float(scene.ground_y(x, z))
            if y - gy < min_h:
                return False
        return True

    def area_hits_asphalt(fk, u0, u1, q0, q1, min_h=5.35):
        """True if any sample in the roof patch lies over asphalt below min_h clearance."""
        for a in (0.0, 0.5, 1.0):
            for b in (0.0, 0.5, 1.0):
                uu = u0 + (u1 - u0) * a; qq = q0 + (q1 - q0) * b
                fr = faces[fk]
                u_face = uu if fk == fk_l else (L_long - uu)
                x = fr["p0"][0] + fr["ux"] * u_face - fr["nx"] * qq
                z = fr["p0"][1] + fr["uz"] * u_face - fr["nz"] * qq
                if scene.fsb.has_asphalt(x, z):
                    y_s = _roof_exact_y(qq, L_short, y_e, y_r, bh.roof, uu, L_long, over)
                    if y_s is None or y_s - float(scene.ground_y(x, z)) < min_h:
                        return True
        return False

    def vis_score(fk):
        fr = faces[fk]
        return fr["nx"] * 0.55 + fr["nz"] * 0.85
    fk_main = fk_l if vis_score(fk_l) >= vis_score(fk_r) else fk_r
    fk_opp = fk_r if fk_main == fk_l else fk_l
    u_mid = 0.5 * L_long

    def add_skylight(fk, u_c, w=0.86, h=1.12):
        u0, u1 = max(0.30, u_c - w * 0.5), min(L_long - 0.30, u_c + w * 0.5)
        q_c = 0.5 * (q_min + q_max)
        q0 = max(q_min, q_c - h * 0.42); q1 = min(q_max, q_c + h * 0.42)
        if u1 - u0 < 0.4 or q1 - q0 < 0.4:
            return
        if area_hits_asphalt(fk, u0 - 0.08, u1 + 0.08, q0 - 0.07, q1 + 0.07):
            return
        n = slope_normal(fk)

        def sp(u, q, lf):
            ys = _roof_exact_y(q, L_short, y_e, y_r, bh.roof, u, L_long, over)
            if ys is None:
                ys = y_e
            p = wpt(fk, u, q, ys)
            return (p[0] + n[0] * lf, p[1] + n[1] * lf, p[2] + n[2] * lf)

        # Cycle 4: crisp dark aluminium flashing frame (proud outer flange), top/bottom
        # aluminium drip lips, raised insulated glass dome + slim centre glazing bar.
        fw = 0.105
        add_quad_world(scene, sp(u0 - fw, q0 - fw, 0.058), sp(u1 + fw, q0 - fw, 0.058),
                       sp(u1 + fw, q1 + fw, 0.058), sp(u0 - fw, q1 + fw, 0.058),
                       "plinth_dark_de", 1.5, expected_n=n)
        add_quad_world(scene, sp(u0, q0, 0.078), sp(u1, q0, 0.078), sp(u1, q1, 0.078), sp(u0, q1, 0.078),
                       "RoofSkylightDE", 1.0, expected_n=n)
        um = 0.5 * (u0 + u1)
        add_quad_world(scene, sp(um - 0.028, q0, 0.095), sp(um + 0.028, q0, 0.095),
                       sp(um + 0.028, q1, 0.095), sp(um - 0.028, q1, 0.095),
                       "plinth_dark_de", 1.0, expected_n=n)

    # --- Skylights (1-2 per larger pitched roof) ---
    if area >= 48.0 and L_short >= 4.8 and L_long >= 5.8 and roof_h >= 1.85:
        n_sky = 2 if (L_long >= 9.8 and idx % 3 != 1) else 1
        if bh.roof == "hip" and half_r < 1.7:
            n_sky = 1
        for k in range(n_sky):
            if n_sky == 2:
                u = u_mid + (-0.19 if k == 0 else 0.19) * L_long
            else:
                u = u_mid + (0.13 if idx % 2 == 0 else -0.10) * L_long
            if abs(u - u_mid) <= usable_half - 0.55:
                add_skylight(fk_main, u)
        if area >= 88.0 and L_long >= 8.5 and idx % 2 == 0:
            u = u_mid + (0.12 if idx % 4 == 0 else -0.12) * L_long
            if abs(u - u_mid) <= usable_half - 0.55:
                add_skylight(fk_opp, u)

    # --- Attic gable dormers (Dachgauben) ---
    dorm_ok = (area >= 82.0 and L_short >= 6.2 and L_long >= 8.8 and roof_h >= 2.05
               and (bh.roof == "gable" or half_r >= 2.1))
    if not dorm_ok:
        return

    def add_dormer(fk, u_c, w=1.50, depth=1.05):
        fr = faces[fk]
        u0, u1 = max(0.40, u_c - w * 0.5), min(L_long - 0.40, u_c + w * 0.5)
        if u1 - u0 < 1.0:
            return
        u_c = 0.5 * (u0 + u1); w = u1 - u0
        q_front = 0.62                       # front wall ~0.62m inside wall plane (middle of lower slope)
        q_back = min(q_max, q_front + depth) # dormer roof extends 1.05m up-slope into roof
        if q_back - q_front < 0.65:
            return
        if area_hits_asphalt(fk, u0 - 0.25, u1 + 0.25, -over, q_back + 0.3):
            return
        y_sf = _roof_exact_y(q_front, L_short, y_e, y_r, bh.roof, u_c, L_long, over)
        y_sb = _roof_exact_y(q_back, L_short, y_e, y_r, bh.roof, u_c, L_long, over)
        if y_sf is None or y_sb is None:
            return
        y_fl = min(y_sf + 0.10, y_r - 0.95 - 0.24)
        y_top = min(y_fl + 1.08, y_r - 0.28)
        y_ridge = min(y_top + 0.26, y_r - 0.02)
        y_bot_emb = max(y_fl - 0.42, y_sf - 0.38)
        if y_top - y_fl < 0.68:
            return
        nfront = (fr["nx"], 0.0, fr["nz"])
        ux, uz = fr["ux"], fr["uz"]

        def cheek_dy_check(sgn, x, y, z):
            return clear_above_road((x, y, z), 5.35)

        # 1) Front wall (vertical, facing out along +n_out of fk) with bottom sunk into roof slope
        d_fw = q_front + 0.14     # roof surface at this q is higher; bottom embedded deeper
        p_bl = wpt(fk, u0, d_fw, y_bot_emb); p_br = wpt(fk, u1, d_fw, y_bot_emb)
        p_tr = wpt(fk, u1, d_fw, y_top); p_tl = wpt(fk, u0, d_fw, y_top)
        add_quad_world(scene, p_bl, p_br, p_tr, p_tl, "DormerSidingDE", 1.5, expected_n=nfront)
        # 2) Multi-pane window on dormer front: recessed glass in a proud dark outer frame,
        #    slim centre mullion, projecting stone sill with top face.
        ww = w * 0.60; wh = min((y_top - y_fl) - 0.24, 0.88)
        if wh > 0.36:
            wu0 = u_c - ww * 0.5; wu1 = u_c + ww * 0.5
            wy0 = y_fl + 0.15; wy1 = wy0 + wh
            q_w = q_front + 0.105
            fb = 0.065
            qf = q_w - 0.020
            # outer frame (dark trim) around glass
            add_quad_world(scene, wpt(fk, wu0 - fb, qf, wy0 - fb), wpt(fk, wu1 + fb, qf, wy0 - fb),
                           wpt(fk, wu1 + fb, qf, wy1 + fb), wpt(fk, wu0 - fb, qf, wy1 + fb),
                           "DormerTrimDE", 1.2, expected_n=nfront)
            # glass pane
            add_quad_world(scene, wpt(fk, wu0, q_w, wy0), wpt(fk, wu1, q_w, wy0),
                           wpt(fk, wu1, q_w, wy1), wpt(fk, wu0, q_w, wy1),
                           "THA7WindowAtlasDE", 1.4, expected_n=nfront)
            # centre vertical mullion + horizontal transom (proud slim bars)
            qm = qf - 0.018
            um = 0.5 * (wu0 + wu1); ym = 0.5 * (wy0 + wy1)
            add_quad_world(scene, wpt(fk, um - 0.028, qm, wy0), wpt(fk, um + 0.028, qm, wy0),
                           wpt(fk, um + 0.028, qm, wy1), wpt(fk, um - 0.028, qm, wy1),
                           "DormerTrimDE", 1.0, expected_n=nfront)
            add_quad_world(scene, wpt(fk, wu0, qm, ym - 0.025), wpt(fk, wu1, qm, ym - 0.025),
                           wpt(fk, wu1, qm, ym + 0.025), wpt(fk, wu0, qm, ym + 0.025),
                           "DormerTrimDE", 1.0, expected_n=nfront)
            # projecting stone sill: front face + top face
            qs = q_w - 0.085
            add_quad_world(scene, wpt(fk, wu0 - 0.10, qs, wy0 - 0.085), wpt(fk, wu1 + 0.10, qs, wy0 - 0.085),
                           wpt(fk, wu1 + 0.10, qs, wy0 - 0.020), wpt(fk, wu0 - 0.10, qs, wy0 - 0.020),
                           "granite_de", 1.2, expected_n=nfront)
            add_quad_world(scene, wpt(fk, wu0 - 0.10, q_w - 0.005, wy0 - 0.020), wpt(fk, wu1 + 0.10, q_w - 0.005, wy0 - 0.020),
                           wpt(fk, wu1 + 0.10, qs, wy0 - 0.020), wpt(fk, wu0 - 0.10, qs, wy0 - 0.020),
                           "granite_de", 1.2, expected_n=(0.0, 1.0, 0.0))
        # 3) Side cheeks: front-bottom (embedded) -> back-bottom (sunk under roof surface at q_back) -> top
        for sgn, u_edge in ((-1.0, u0), (1.0, u1)):
            en = (ux * sgn, 0.0, uz * sgn)
            pf_b = wpt(fk, u_edge, d_fw, y_bot_emb); pf_t = wpt(fk, u_edge, d_fw, y_top)
            y_s_b = _roof_exact_y(q_back, L_short, y_e, y_r, bh.roof, u_edge, L_long, over) or y_sb
            y_b_bot = min(y_s_b, y_fl) - 0.25
            pb_b = wpt(fk, u_edge, q_back, y_b_bot); pb_t = wpt(fk, u_edge, q_back, y_top - 0.02)
            add_quad_world(scene, pb_b, pf_b, pf_t, pb_t, "DormerSidingDE", 1.5, expected_n=en)
        # 4) Mini pitched roof cap: 2 slopes overhanging 0.12m + dark eaves fascia + verge bargeboards.
        ov = 0.12
        q_rf = q_front + 0.08
        q_rb = q_back - 0.02
        for sgn, u_e in ((-1.0, u0 - ov), (1.0, u1 + ov)):
            e0 = wpt(fk, u_e, q_rf, y_top + 0.015); e1 = wpt(fk, u_e, q_rb, y_top + 0.015)
            rg0 = wpt(fk, u_c, q_rf, y_ridge); rg1 = wpt(fk, u_c, q_rb, y_ridge - 0.04)
            rn = (ux * sgn * 0.75, 0.65, uz * sgn * 0.75)
            add_quad_world(scene, e0, e1, rg1, rg0, bh.roof_mat, 1.5, expected_n=rn)
        # eaves fascia strip across the dormer front roof edge
        add_quad_world(scene, wpt(fk, u0 - ov, q_rf - 0.012, y_top - 0.050), wpt(fk, u1 + ov, q_rf - 0.012, y_top - 0.050),
                       wpt(fk, u1 + ov, q_rf - 0.012, y_top + 0.020), wpt(fk, u0 - ov, q_rf - 0.012, y_top + 0.020),
                       "DormerTrimDE", 1.2, expected_n=nfront)
        tri_a = wpt(fk, u0 - ov, q_rf, y_top + 0.005)
        tri_b = wpt(fk, u1 + ov, q_rf, y_top + 0.005)
        tri_c = wpt(fk, u_c, q_rf, y_ridge - 0.008)
        _add_tri_auto(scene, tri_a, tri_b, tri_c, "DormerSidingDE", nfront, uv_scale=1.5)

    # Cycle 5 budget-aware dormer placement: single primary dormer per roof (keeps crisp Dachgauben
    # silhouette across the neighbourhood while funding deep-yard entrance canopies & curbside cars).
    add_dormer(fk_main, u_mid + (0.0 if idx % 3 != 0 else -0.13 * L_long))


def add_compact_shopfront(scene, bh, fk, sign_mat, awning_mat="AwningBurgundyDE", ground_h=2.62):
    """Ground-floor shopfront with fascia sign, 3-pane display glazing, framed door and awning."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y0 = float(fr["y_base"])
    # full-width fascia band
    margin = min(1.0, L * 0.08)
    u0, u1 = margin, L - margin
    span = u1 - u0
    # fascia band proud 0.14m
    _face_quad(scene, fr, u0, u1, y0 + ground_h, y0 + ground_h + 0.62, 0.145, "FenceDarkDE", uv_scale=2.0)
    # sign board centered on fascia
    sw = min(span * 0.70, 4.6)
    su0 = 0.5 * (u0 + u1) - sw * 0.5
    _face_quad(scene, fr, su0, su0 + sw, y0 + ground_h + 0.07, y0 + ground_h + 0.55, 0.16, sign_mat,
               uv_scale=1.0, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # 3 display panes along left 72% + door on right
    glass_h = ground_h - 0.42
    door_w = 1.02
    glass_span = max(1.5, span - door_w - 0.35)
    n_panes = 3 if glass_span > 3.6 else 2
    pw = (glass_span - (n_panes - 1) * 0.16) / n_panes
    for k in range(n_panes):
        gu0 = u0 + 0.08 + k * (pw + 0.16)
        gu1 = gu0 + pw
        # dark frame surround + THA7 glass pane
        _face_quad(scene, fr, gu0 - 0.06, gu1 + 0.06, y0 + 0.26, y0 + 0.36 + glass_h, 0.07, "DarkMetalFrameDE", uv_scale=2.0)
        _face_quad(scene, fr, gu0, gu1, y0 + 0.34, y0 + 0.28 + glass_h, 0.085, "THA7WindowAtlasDE", uv_scale=1.5,
                   uv_rect=(0.0, 0.0, 1.0, 1.0))
    # entry door at right
    du0 = u1 - door_w - 0.06
    du1 = u1 - 0.06
    _face_quad(scene, fr, du0 - 0.10, du1 + 0.10, y0 + 0.02, y0 + ground_h - 0.02, 0.11, "DarkMetalFrameDE", uv_scale=2.0)
    _face_quad(scene, fr, du0, du1, y0 + 0.06, y0 + ground_h - 0.08, 0.125, "plinth_dark_de", uv_scale=1.5)
    _face_quad(scene, fr, du0 + 0.12, du1 - 0.12, y0 + 0.85, y0 + ground_h - 0.26, 0.14, "THA7WindowAtlasDE", uv_scale=1.5,
               uv_rect=(0.0, 0.0, 1.0, 1.0))
    # grounded step under door (clamp protrusion to stay off asphalt)
    nx, nz = fr["nx"], fr["nz"]; ux, uz = fr["ux"], fr["uz"]
    step_out = 0.55
    for cand_out in (0.55, 0.34, 0.20, 0.08, 0.0):
        ok_step = True
        for su in (du0 - 0.1, 0.5 * (du0 + du1), du1 + 0.1):
            px = fr["p0"][0] + ux * su + nx * (0.14 + cand_out)
            pz = fr["p0"][1] + uz * su + nz * (0.14 + cand_out)
            if not is_clear_point(scene, px, pz, pad=0.08):
                ok_step = False; break
        if ok_step:
            step_out = cand_out; break
    if step_out >= 0.10:
        sx0 = fr["p0"][0] + ux * (du0 - 0.15) + nx * 0.14; sz0 = fr["p0"][1] + uz * (du0 - 0.15) + nz * 0.14
        sx1 = fr["p0"][0] + ux * (du1 + 0.15) + nx * 0.14; sz1 = fr["p0"][1] + uz * (du1 + 0.15) + nz * 0.14
        st = y0 + 0.03
        add_quad_world(scene, (sx0, st, sz0), (sx1, st, sz1),
                       (sx1 + nx * step_out, st, sz1 + nz * step_out), (sx0 + nx * step_out, st, sz0 + nz * step_out),
                       "StationConcreteDE", 2.0, expected_n=(0, 1, 0))
        add_quad_world(scene, (sx0 + nx * step_out, st - 0.9, sz0 + nz * step_out), (sx1 + nx * step_out, st - 0.9, sz1 + nz * step_out),
                       (sx1 + nx * step_out, st, sz1 + nz * step_out), (sx0 + nx * step_out, st, sz0 + nz * step_out),
                       "StationConcreteDarkDE", 2.0, expected_n=(nx, 0, nz))
    # Slim awning canopy across shopfront glass (clamp depth so outboard edge stays off asphalt)
    awn_depth = 0.95
    for cand_d in (0.95, 0.70, 0.45, 0.24, 0.0):
        ok_a = True
        for su in (u0 - 0.05, 0.5 * (u0 + u1), u1 + 0.05):
            px = fr["p0"][0] + ux * su + nx * (0.03 + cand_d)
            pz = fr["p0"][1] + uz * su + nz * (0.03 + cand_d)
            if not is_clear_point(scene, px, pz, pad=0.10):
                ok_a = False; break
        if ok_a:
            awn_depth = cand_d; break
    if awn_depth >= 0.20:
        cano_y_wall = y0 + ground_h + 0.02
        cano_y_out = cano_y_wall - 0.22 * (awn_depth / 0.95)
        depth = awn_depth
        a0 = _face_pt(fr, u0 - 0.1, cano_y_wall, 0.03); a1 = _face_pt(fr, u1 + 0.1, cano_y_wall, 0.03)
        a2 = _face_pt(fr, u1 + 0.1, cano_y_out, depth); a3 = _face_pt(fr, u0 - 0.1, cano_y_out, depth)
        b0 = _face_pt(fr, u0 - 0.1, cano_y_wall - 0.08, 0.03); b1 = _face_pt(fr, u1 + 0.1, cano_y_wall - 0.08, 0.03)
        b2 = _face_pt(fr, u1 + 0.1, cano_y_out - 0.08, depth); b3 = _face_pt(fr, u0 - 0.1, cano_y_out - 0.08, depth)
        aw = rmat(awning_mat)
        add_quad_world(scene, a0, a1, a2, a3, aw, 2.0, expected_n=(0, 1, 0))
        add_quad_world(scene, b0, b1, b2, b3, "FenceDarkDE", 2.0, expected_n=(0, -1, 0))
        add_quad_world(scene, b3, b2, a2, a3, aw, 2.0, expected_n=(nx, 0, nz))
        add_quad_world(scene, b0, b3, a3, a0, aw, 2.0, expected_n=(-ux, 0, -uz))
        add_quad_world(scene, b2, b1, a1, a2, aw, 2.0, expected_n=(ux, 0, uz))


# ==============================================================================
# Leveraged compact 4-sided building builder (<= 2.20 MiB safe, crisp windows)
# ==============================================================================

_PLACED_RECTS: list[tuple[float, float, float, float]] = []   # AABBs kept for tiny outbuilding rejection
_PLACED_POLYS: list[list[tuple[float, float]]] = []           # exact 4-corner footprints of placed main buildings
_SMALL_RECTS: list[tuple[float, float, float, float]] = []
_SMALL_POLYS: list[list[tuple[float, float]]] = []


def _rect_overlap_area(a, b):
    ox = min(a[1], b[1]) - max(a[0], b[0])
    oz = min(a[3], b[3]) - max(a[2], b[2])
    return max(0.0, ox) * max(0.0, oz)


def _rect_of_corners(corners):
    xs = [p[0] for p in corners]; zs = [p[1] for p in corners]
    return (min(xs), max(xs), min(zs), max(zs))


def _poly_area_signed(poly):
    a = 0.0
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]; x1, z1 = poly[(i + 1) % n]
        a += x0 * z1 - x1 * z0
    return 0.5 * a


def _convex_intersect_area(pa, pb):
    """Exact intersection area of two convex polygons via Sutherland-Hodgman clipping."""
    def orient(poly):
        return poly if _poly_area_signed(poly) > 0.0 else poly[::-1]
    subj = orient(list(pa))
    clip = orient(list(pb))

    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9

    def line_intersect(p, q, a, b):
        # intersection of segment p->q with infinite line a->b
        dx, dz = q[0] - p[0], q[1] - p[1]
        ex, ez = b[0] - a[0], b[1] - a[1]
        den = dx * ez - dz * ex
        if abs(den) < 1e-12:
            return q
        t = ((a[0] - p[0]) * ez - (a[1] - p[1]) * ex) / den
        return (p[0] + dx * t, p[1] + dz * t)

    out = subj
    for i in range(len(clip)):
        a = clip[i]; b = clip[(i + 1) % len(clip)]
        if not out:
            return 0.0
        inp = out
        out = []
        prev = inp[-1]
        prev_in = inside(prev, a, b)
        for cur in inp:
            cur_in = inside(cur, a, b)
            if cur_in:
                if not prev_in:
                    out.append(line_intersect(prev, cur, a, b))
                out.append(cur)
            elif prev_in:
                out.append(line_intersect(prev, cur, a, b))
            prev, prev_in = cur, cur_in
    if len(out) < 3:
        return 0.0
    return abs(_poly_area_signed(out))


def _poly_overlap_max(poly, others):
    best = 0.0
    for o in others:
        a = _convex_intersect_area(poly, o)
        if a > best:
            best = a
    return best


def _obb_hits_asphalt(scene, cand):
    """True if the mapkit building OBB (longest-edge algorithm in architecture.BuildingHandle._register_collision)
    3x3 collision sample grid (verify.verify_scene) touches any live FSB GM_ASPHALT cell."""
    best = None
    n = len(cand)
    for i in range(n):
        ax, az = cand[i]; bx, bz = cand[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        Lg = math.hypot(dx, dz)
        if Lg < 1e-4:
            continue
        ux, uz = dx / Lg, dz / Lg
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in cand]
        pv = [p[0] * vx + p[1] * vz for p in cand]
        u0, u1 = min(pu), max(pu); v0, v1 = min(pv), max(pv)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            bcx = uc * ux + vc * vx; bcz = uc * uz + vc * vz
            if u1 - u0 >= v1 - v0:
                yaw = math.degrees(math.atan2(uz, ux)); lng, wid = u1 - u0, v1 - v0
            else:
                yaw = math.degrees(math.atan2(vz, vx)); lng, wid = v1 - v0, u1 - u0
            best = (area, bcx, bcz, lng, wid, yaw)
    if best is None:
        return False
    rad = math.radians(best[5]); ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = best[1] + su * best[3] * ca - sv * best[4] * sa
            wz = best[2] + su * best[3] * sa + sv * best[4] * ca
            if scene.fsb.has_asphalt(wx, wz):
                return True
    return False


def add_ks_building(scene, bld, bbox, idx=0, institutional=False, wall_mat=None, roof=None, roof_mat=None,
                    primary_dist=999.0, shop_kind=None, small=False, recover=False):
    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    cx0 = sum(p[0] for p in corners_raw) / len(corners_raw)
    cz0 = sum(p[1] for p in corners_raw) / len(corners_raw)
    corners = None
    if small:
        # Compact outbuilding: shrink toward centroid with lighter clearance pad; reject if overlapping placed buildings
        for sc_f in (1.0, 0.86, 0.72, 0.60, 0.50):
            scaled = [(cx0 + (p[0] - cx0) * sc_f, cz0 + (p[1] - cz0) * sc_f) for p in corners_raw]
            cand = kbk.shrink_rect_clear_of_asphalt(scene, scaled, bbox, margin_m=0.55)
            if cand is None:
                continue
            rc = _rect_of_corners(cand)
            if (rc[1] - rc[0]) * (rc[3] - rc[2]) < 6.0:
                continue
            if _poly_overlap_max(cand, _PLACED_POLYS + _SMALL_POLYS) > 0.8:
                continue
            if any(_rect_overlap_area(rc, pr) > (rc[1] - rc[0]) * (rc[3] - rc[2]) * 0.55 for pr in _SMALL_RECTS):
                continue
            cx_r = 0.5 * (rc[0] + rc[1]); cz_r = 0.5 * (rc[2] + rc[3])
            ok_i = is_clear_point(scene, cx_r, cz_r, pad=0.06)
            if ok_i:
                for i in range(4):
                    a = cand[i]; b = cand[(i + 1) % 4]
                    for t in (0.0, 0.33, 0.66, 1.0):
                        px = a[0] + (b[0] - a[0]) * t; pz = a[1] + (b[1] - a[1]) * t
                        if not is_clear_point(scene, px, pz, pad=0.06):
                            ok_i = False; break
                    if not ok_i:
                        break
            if ok_i and not _obb_hits_asphalt(scene, cand):
                corners = cand
                break
        if corners is None:
            return None
    else:
        for sc_f, mg in ((1.0, 0.90), (0.90, 0.90), (0.80, 0.85)):
            scaled = [(cx0 + (p[0] - cx0) * sc_f, cz0 + (p[1] - cz0) * sc_f) for p in corners_raw]
            cand = kbk.shrink_rect_clear_of_asphalt(scene, scaled, bbox, margin_m=mg)
            if cand is None:
                continue
            cx_r = sum(p[0] for p in cand) / len(cand)
            cz_r = sum(p[1] for p in cand) / len(cand)
            clear_int = True
            for i in range(4):
                a = cand[i]; b = cand[(i + 1) % 4]
                for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                    px = a[0] + (b[0] - a[0]) * t
                    pz = a[1] + (b[1] - a[1]) * t
                    px += (cx_r - px) * 0.08
                    pz += (cz_r - pz) * 0.08
                    if not is_clear_point(scene, px, pz, pad=0.05):
                        clear_int = False; break
                if not clear_int:
                    break
            if clear_int and is_clear_point(scene, cx_r, cz_r, pad=0.05) and not _obb_hits_asphalt(scene, cand):
                corners = cand
                break
        if corners is None and not recover:
            # Cycle 3 edge-building recovery: keep TRUE oriented-rectangle footprint (scale toward centroid, then
            # translate inside sector bbox if needed) so mapkit's collision OBB matches the footprint 1:1.
            # Protruding portal/balcony canopies are disabled on recovered edge buildings (stays off asphalt).
            for sc_f in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52, 0.46, 0.40, 0.34):
                base = [(cx0 + (p[0] - cx0) * sc_f, cz0 + (p[1] - cz0) * sc_f) for p in corners_raw]
                mg = 0.42
                xs = [p[0] for p in base]; zs = [p[1] for p in base]
                tx = 0.0; tz = 0.0
                if min(xs) < bbox[0] + mg:
                    tx = (bbox[0] + mg) - min(xs)
                elif max(xs) > bbox[1] - mg:
                    tx = (bbox[1] - mg) - max(xs)
                if min(zs) < bbox[2] + mg:
                    tz = (bbox[2] + mg) - min(zs)
                elif max(zs) > bbox[3] - mg:
                    tz = (bbox[3] - mg) - max(zs)
                cand = [(p[0] + tx, p[1] + tz) for p in base]
                # verify both extents now fit bbox
                xs2 = [p[0] for p in cand]; zs2 = [p[1] for p in cand]
                if min(xs2) < bbox[0] + mg - 1e-6 or max(xs2) > bbox[1] - mg + 1e-6 or min(zs2) < bbox[2] + mg - 1e-6 or max(zs2) > bbox[3] - mg + 1e-6:
                    continue
                area_c = (max(xs2) - min(xs2)) * (max(zs2) - min(zs2))
                if area_c < 10.0:
                    continue
                pad_tests = (0.46, 0.40) if sc_f <= 0.55 else (0.46,)
                clear_a = False
                for pm in pad_tests:
                    if not kbk.rect_hits_asphalt(scene, cand, pad_m=pm):
                        clear_a = True
                        break
                if not clear_a:
                    continue
                # Cycle 4: reject candidates whose mapkit collision OBB 3x3 sample grid clips live asphalt
                if _obb_hits_asphalt(scene, cand):
                    continue
                cx_r = sum(p[0] for p in cand) / 4.0
                cz_r = sum(p[1] for p in cand) / 4.0
                if not is_clear_point(scene, cx_r, cz_r, pad=0.0):
                    continue
                if _poly_overlap_max(cand, _PLACED_POLYS) > 1.8:
                    continue
                corners = cand
                recover = True
                break
            if corners is None:
                return None
    if corners is None:
        return None
    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    if institutional:
        wt = float(bld.get("height_m") or 10.0)
        at = float(bld.get("area_m2") or 100.0)
        if wt >= 18.0 or at >= 1200:
            w_mat, r_type, r_mat = "PolicePanelLightDE", "flat", "roof_metal_de"
        else:
            w_mat, r_type, r_mat = ("PolicePanelWarmDE" if idx % 2 == 0 else "PolicePanelLightDE"), "flat", "roof_metal_de"
    if wall_mat:
        w_mat = wall_mat
    if roof:
        r_type = roof
    if roof_mat:
        r_mat = roof_mat

    btype_l = str(bld.get("building_type") or "").lower()
    h_total = float(bld.get("height_m") or 10.0)
    is_garage = ("garage" in btype_l)
    area_raw = float(bld.get("area_m2") or 0.0)
    if small:
        # Cheap, authentic low outbuilding / garage row: 1-storey flat-or-shallow gable, no windows/portal/chimney
        if is_garage:
            r_type = "flat"
            r_mat = "roof_slate_de"
            floors = 1
            floor_h = 2.35 if area_raw >= 22.0 else 2.15
            if w_mat == "plaster_cream_de":
                w_mat = "plaster_grey_de"
            if "brick" in w_mat:
                w_mat = "plaster_grey_de"
        else:
            r_type = "flat" if h_total >= 6.0 else "gable"
            r_mat = "roof_slate_de"
            floors = 1
            floor_h = max(2.15, min(2.9, h_total - (1.1 if r_type == "gable" else 0.45)))
        bh = scene.add_building(
            corners, floors=floors, floor_h=round(floor_h, 3), roof=r_type, roof_mat=r_mat,
            wall_mat=w_mat, plinth_h=0.22, mask=False, collider=True, name=f"s_{idx:03d}",
        )
        # Garage / roller-shutter door panel(s) on the longest face (GarageDoorSteelDE, emissive zero)
        if is_garage:
            faces_s = [str(i) for i in range(len(corners))]
            lng = max(faces_s, key=lambda fk: bh.faces[fk]["L"])
            fr = bh.faces[lng]
            Ls = float(fr["L"])
            n_doors = max(1, min(3, int(round(Ls / 3.0))))
            span_d = Ls - 1.1
            dw = min(2.35, span_d / n_doors - 0.18)
            yb = float(fr["y_base"]); yt = float(fr["y_top"])
            if dw >= 1.25 and yt - yb > 1.5:
                for k in range(n_doors):
                    cu = Ls * 0.5 + (k - (n_doors - 1) * 0.5) * (span_d / n_doors)
                    _face_quad(scene, fr, cu - dw * 0.5, cu + dw * 0.5, yb + 0.04, min(yt - 0.12, yb + 2.18), 0.035,
                               "GarageDoorSteelDE", uv_scale=1.8)
        _SMALL_RECTS.append(_rect_of_corners(corners))
        _SMALL_POLYS.append(list(corners))
        return bh

    if is_garage:
        # LoD2 default height 10.65m is bogus for 1-storey garage rows: cap to realistic low structures
        if area_raw >= 420.0:
            r_type = "flat"
            h_total = min(h_total, 4.9)
            floors = 1
            floor_h = 3.25
        else:
            r_type = "flat"
            r_mat = "roof_slate_de"
            h_total = min(h_total, 3.15)
            floors = 1
            floor_h = 2.30
    else:
        roof_allowance = 2.4 if r_type in ("gable", "hip") else 0.45
        wall_h = max(3.2, h_total - roof_allowance)
        floors = max(1, min(12, int(round(wall_h / 3.15))))
        floor_h = max(2.75, min(3.85, wall_h / floors))

    bh = scene.add_building(
        corners, floors=floors, floor_h=round(floor_h, 3), roof=r_type, roof_mat=r_mat,
        wall_mat=w_mat, plinth_h=0.65, mask=False, collider=True, name=f"b_{idx:03d}",
    )
    _PLACED_RECTS.append(_rect_of_corners(corners))
    _PLACED_POLYS.append(list(corners))

    frame_mat = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"][idx % 3]
    faces = [str(i) for i in range(len(corners))]
    longest = max(faces, key=lambda fk: bh.faces[fk]["L"]) if faces else None
    is_rich = (primary_dist <= 28.0)
    is_close = (primary_dist <= 18.0)
    # Recovered edge buildings: keep wall faces lean (no protruding canopies/balconies) to stay strictly off asphalt
    allow_portal = is_rich and not shop_kind and not recover
    allow_balcony = is_rich and not shop_kind and not recover

    # Entry portal on primary street buildings (not shopfronts) -> placed in bay 0 of ground floor on longest face
    portal_face = longest if (allow_portal and bh.faces[longest]["L"] >= 5.5) else None
    portal_bay_u = None
    portal_yaw_mat = ["granite_de", "plinth_dark_de", "granite_de"][idx % 3]
    portal_awn = ["AwningBurgundyDE", "AwningGreenDE", None][idx % 3] if is_close else None

    # Balcony selection: apartment / multi-storey primary street buildings
    apt_face = None
    apt_bay = 1
    if allow_balcony and floors >= 3 and float(bld.get("area_m2") or 0) >= 110.0:
        for fk in faces:
            if bh.faces[fk]["L"] >= 9.5 and fk != longest:
                apt_face = fk; break
        if apt_face is None and bh.faces[longest]["L"] >= 10.5:
            apt_face = longest; apt_bay = 1

    # Cycle 4: grounded rear/side entrance door on deep-yard secondary residential facades
    sec_door_face = None
    if (not is_rich) and (not shop_kind) and (not recover) and primary_dist > 40.0 and longest is not None:
        cands = [fk for fk in faces if fk != longest and bh.faces[fk]["L"] >= 5.2]
        if cands:
            sec_door_face = sorted(cands, key=lambda f: bh.faces[f]["L"])[0]

    for fk in faces:
        fr = bh.faces[fk]
        L = float(fr["L"])
        if L < 4.2:
            continue
        is_prim = (fk == longest)
        # Cycle 3 window budget policy: concise primary faces, lighter secondary faces with mullion relief
        bay_w = 5.2 if is_prim else 7.0
        if is_rich:
            max_bays = 3 if is_prim else 2
        else:
            max_bays = 2 if is_prim else 2
        bays = max(1, min(max_bays, int(round(L / bay_w))))
        y_base = float(fr["y_base"]); y_top = float(fr["y_top"])
        fl_h = (y_top - y_base) / max(1, floors)
        p0x, p0z = fr["p0"]; ux, uz = fr["ux"], fr["uz"]; nx, nz = fr["nx"], fr["nz"]
        is_secondary = (not is_rich) and (not is_prim)

        def pt_l(u, y, d):
            return scene.to_local(p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

        margin = min(0.85, L * 0.10)
        span = max(0.5, L - 2.0 * margin)
        bw = span / max(1, bays)
        ww = min(1.50, bw * 0.54)
        wh = min(1.52, fl_h * 0.54)
        if is_rich:
            max_fl = min(floors, 4 if is_prim else 3)
        elif is_prim:
            max_fl = min(floors, 3)
        else:
            max_fl = min(floors, 1 if primary_dist > 40.0 else 2)

        # Shopfront replaces ground-floor glazing on longest face
        if shop_kind and is_prim and L >= 6.0:
            add_compact_shopfront(scene, bh, fk, shop_kind[0], awning_mat=shop_kind[1], ground_h=min(2.62, fl_h * 0.86))
            fl_start = 1
        else:
            fl_start = 0

        if is_prim and portal_face == fk:
            portal_bay_u = margin + 0.5 * bw
            add_compact_entry_portal(scene, bh, fk, portal_bay_u, portal_mat=portal_yaw_mat, awning_mat=portal_awn)

        # Cycle 4: secondary rear/side entrance door in bay 0 of the chosen deep-yard face
        if fk == sec_door_face:
            can_mat = "DormerTrimDE" if (idx % 2 == 0) else "granite_de"
            add_secondary_entrance_door(scene, fr, margin + 0.5 * bw, frame_mat=frame_mat, canopy_mat=can_mat)

        # Balcony on apartment side faces
        if apt_face == fk and bays >= 2:
            b_u = margin + (apt_bay + 0.5) * bw
            add_compact_balcony(scene, bh.faces[fk], b_u, y_base + 1 * fl_h + 0.02, width=min(2.3, bw * 0.64), depth=1.05,
                                style="metal_railing" if idx % 2 == 0 else "concrete")

        for fl in range(fl_start, max_fl):
            cy = y_base + fl * fl_h + fl_h * 0.53
            y0 = max(y_base + 0.35, cy - wh * 0.5)
            y1 = min(y_top - 0.25, cy + wh * 0.5)
            if y1 - y0 < 0.45:
                continue
            for b in range(bays):
                cu = margin + (b + 0.5) * bw
                # skip slot covered by entry portal or ground-floor balcony
                if is_prim and portal_face == fk and fl == 0 and b == 0:
                    continue
                if apt_face == fk and fl == 1 and b == apt_bay:
                    continue
                if fk == sec_door_face and fl == 0 and b == 0:
                    continue
                u0, u1 = cu - ww * 0.5, cu + ww * 0.5
                if is_rich:
                    scene.mesh.add_quad_auto_uv(
                        pt_l(u0 - 0.08, y0 - 0.07, 0.022), pt_l(u1 + 0.08, y0 - 0.07, 0.022),
                        pt_l(u1 + 0.08, y1 + 0.07, 0.022), pt_l(u0 - 0.08, y1 + 0.07, 0.022),
                        frame_mat, uv_scale=2.0)
                scene.mesh.add_quad_auto_uv(
                    pt_l(u0, y0, 0.038), pt_l(u1, y0, 0.038),
                    pt_l(u1, y1, 0.038), pt_l(u0, y1, 0.038),
                    "THA7WindowAtlasDE", uv_scale=1.6)
                # Cycle 3: crisp projecting vertical mullion relief (and transom bar on rich windows)
                if is_secondary:
                    # Slim vertical center mullion + head/sill frame bar for secondary residential facades
                    scene.mesh.add_quad_auto_uv(
                        pt_l(cu - 0.045, y0 - 0.02, 0.054), pt_l(cu + 0.045, y0 - 0.02, 0.054),
                        pt_l(cu + 0.045, y1 + 0.03, 0.054), pt_l(cu - 0.045, y1 + 0.03, 0.054),
                        frame_mat, uv_scale=1.2)
                    scene.mesh.add_quad_auto_uv(
                        pt_l(u0 - 0.05, (y0 + y1) * 0.5 - 0.028, 0.047), pt_l(u1 + 0.05, (y0 + y1) * 0.5 - 0.028, 0.047),
                        pt_l(u1 + 0.05, (y0 + y1) * 0.5 + 0.028, 0.047), pt_l(u0 - 0.05, (y0 + y1) * 0.5 + 0.028, 0.047),
                        frame_mat, uv_scale=1.2)
                    # Cycle 4: projecting stone sill on secondary residential windows (not on recovered edge boxes)
                    if not recover:
                        _face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.115, y0 - 0.025, 0.095, "granite_de", uv_scale=1.5)
                elif is_rich:
                    # Vertical center mullion for richer primary-street windows
                    scene.mesh.add_quad_auto_uv(
                        pt_l(cu - 0.055, y0 - 0.02, 0.056), pt_l(cu + 0.055, y0 - 0.02, 0.056),
                        pt_l(cu + 0.055, y1 + 0.02, 0.056), pt_l(cu - 0.055, y1 + 0.02, 0.056),
                        frame_mat, uv_scale=1.2)
                    scene.mesh.add_quad_auto_uv(
                        pt_l(u0 - 0.04, (y0 + y1) * 0.5 - 0.032, 0.049), pt_l(u1 + 0.04, (y0 + y1) * 0.5 - 0.032, 0.049),
                        pt_l(u1 + 0.04, (y0 + y1) * 0.5 + 0.032, 0.049), pt_l(u0 - 0.04, (y0 + y1) * 0.5 + 0.032, 0.049),
                        frame_mat, uv_scale=1.2)
                if is_rich and is_prim:
                    # 3D projecting stone sill (front + top) on primary-street frontages
                    _face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y0 - 0.13, y0 - 0.03, 0.105, "granite_de", uv_scale=1.5)
                    sp0 = _face_pt(fr, u0 - 0.12, y0 - 0.03, 0.03); sp1 = _face_pt(fr, u1 + 0.12, y0 - 0.03, 0.03)
                    sp2 = _face_pt(fr, u1 + 0.12, y0 - 0.03, 0.105); sp3 = _face_pt(fr, u0 - 0.12, y0 - 0.03, 0.105)
                    add_quad_world(scene, sp0, sp1, sp2, sp3, "granite_de", 1.5, expected_n=(0, 1, 0))

    # Roof clutter: chimneys on pitched, HVAC on flat; grounded via building volume
    area = float(bld.get("area_m2") or 0.0)
    if r_type in ("gable", "hip") and area >= 42.0 and h_total <= 17.5:
        add_roof_clutter(scene, bh, corners, idx=idx, is_flat=False, add_chimney=True)
    elif r_type == "flat" and area >= 140.0 and not is_garage:
        add_roof_clutter(scene, bh, corners, idx=idx, is_flat=True, add_hvac=True)
    # Cycle 3: attic dormers (Dachgauben) & flush dark roof skylights on larger pitched houses
    if r_type in ("gable", "hip") and area >= 46.0 and h_total <= 18.0 and not institutional:
        add_roof_dormer_and_skylights(scene, bh, corners, idx=idx, area=area)
    return bh


# ==============================================================================
# Building partition & street distance helpers
# ==============================================================================

def _point_seg_dist(x, z, pts):
    best = 1e9
    for i in range(len(pts) - 1):
        ax, az = pts[i]; bx, bz = pts[i + 1]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        if l2 <= 0:
            continue
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
        d = math.hypot(x - (ax + dx * t), z - (az + dz * t))
        if d < best:
            best = d
    return best


def _primary_dist(x, z):
    return min(_point_seg_dist(x, z, p) for p in PRIMARY_STREETS)


def _subblock_of(cx, cz):
    if cz >= SEAM_Z:
        if cx < SEAM_NX1:
            return (1, 1)
        if cx < SEAM_NX2:
            return (2, 1)
        return (3, 1)
    else:
        if cx < SEAM_SX1:
            return (1, 2)
        if cx < SEAM_SX2:
            return (2, 2)
        return (3, 2)


def _filtered_buildings(gt):
    out = []
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        btype = str(b.get("building_type") or "").lower()
        if area < 28.0:
            continue
        if "garage" in btype and area < 70.0:
            continue
        out.append(b)
    return out


def _small_outbuildings(gt):
    """Cycle 3: tiny off-asphalt outbuildings / garages (< 70 m^2 garage, < 28 m^2 other) for recovery."""
    out = []
    for b in gt["buildings"]:
        area = float(b.get("area_m2") or 0.0)
        btype = str(b.get("building_type") or "").lower()
        is_gar = ("garage" in btype)
        if is_gar and 8.5 <= area < 70.0:
            out.append(b)
        elif (not is_gar) and 9.0 <= area < 28.0:
            out.append(b)
    return out


def _add_small_outbuildings(scene, gt, sub, base_idx=500):
    """Place cheap low outbuildings/garages in `sub` after all main buildings, avoiding overlaps."""
    placed = 0
    for k, b in enumerate([x for x in _small_outbuildings(gt) if _subblock_of(x["cx"], x["cz"]) == sub]):
        if add_ks_building(scene, b, gt["bbox"], idx=base_idx + k, primary_dist=999.0, small=True) is not None:
            placed += 1
    return placed


def _recover_skipped_buildings(scene, gt, sub, blds, base_idx=400, **kw):
    """Cycle 3: second pass for main buildings skipped by strict shrink/asphalt clearance."""
    placed = 0
    for k, b in enumerate(blds):
        if add_ks_building(scene, b, gt["bbox"], idx=base_idx + k, primary_dist=_primary_dist(b["cx"], b["cz"]),
                           **kw) is not None:
            placed += 1
    return placed


# Cycle 5: validated dry-pocked recovery footprints for Building_DEHE06180000K6LC (the last
# skipped E-block OSM parking pavilion at 4432.7,-2616.5): raw polygon straddles live FSB
# parking-lot asphalt, so the same 3.2m flat-roofed pavilion is anchored on the adjacent dry
# 9x5 m pocket (all corners/edges + OBB 3x3 collision samples verified strictly off GM_ASPHALT).
_K6LC_RECOVER_RECTS = [
    [(4436.4, -2611.9), (4444.1, -2607.4), (4441.6, -2603.1), (4433.9, -2607.6)],
    [(4437.4, -2611.9), (4445.1, -2607.4), (4442.6, -2603.1), (4434.9, -2607.6)],
    [(4438.4, -2611.9), (4446.1, -2607.4), (4443.6, -2603.1), (4435.9, -2607.6)],
]


def _place_k6lc_recovery(scene, gt, skipped, base_idx=700):
    orig = next((b for b in skipped if b.get("id") == "Building_DEHE06180000K6LC"), None)
    if orig is None:
        return False
    for cand in _K6LC_RECOVER_RECTS:
        cx_r = sum(p[0] for p in cand) / 4.0
        cz_r = sum(p[1] for p in cand) / 4.0
        if kbk.rect_hits_asphalt(scene, cand, pad_m=0.85) or _obb_hits_asphalt(scene, cand):
            continue
        if not is_clear_point(scene, cx_r, cz_r, pad=0.05):
            continue
        ok_int = True
        for i in range(4):
            a = cand[i]; b = cand[(i + 1) % 4]
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                px = a[0] + (b[0] - a[0]) * t; pz = a[1] + (b[1] - a[1]) * t
                px += (cx_r - px) * 0.04; pz += (cz_r - pz) * 0.04
                if not is_clear_point(scene, px, pz, pad=0.05):
                    ok_int = False; break
            if not ok_int:
                break
        if not ok_int:
            continue
        if _poly_overlap_max(cand, _PLACED_POLYS + _SMALL_POLYS) > 0.5:
            continue
        bcopy = dict(orig)
        bcopy["polygon_world"] = [(p[0], p[1]) for p in cand]
        bcopy["hull_world"] = [(p[0], p[1]) for p in cand]
        bcopy["cx"] = cx_r; bcopy["cz"] = cz_r
        bcopy["area_m2"] = 45.0; bcopy["height_m"] = 3.2
        bh = add_ks_building(scene, bcopy, gt["bbox"], idx=base_idx, primary_dist=999.0,
                             wall_mat="PolicePanelWarmDE", roof="flat", roof_mat="roof_slate_de")
        if bh is not None:
            return True
    return False


# ==============================================================================
# Cycle 4 curbside parked cars & bicycle rack helpers
# ==============================================================================

_CAR_SPECS = {"sedan": (4.46, 1.78), "wagon": (4.62, 1.80), "van": (4.95, 1.92)}


def add_bike_rack_cluster_safe(scene, cx, cz, yaw_deg, hoops=4, spacing=0.80, domain=None, pad=0.40):
    """Grounded inverted-U steel bike hoops (2 buried 6-seg legs + top bar, ~36 tris/hoop)."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    placed = 0
    for k in range(hoops):
        off = (k - (hoops - 1) * 0.5) * spacing
        hx = cx + cu * off; hz = cz + su * off
        if domain is not None and not domain(hx, hz):
            continue
        if not is_clear_point(scene, hx, hz, pad=pad):
            continue
        if not _bld_clear(hx, hz, margin=1.0):
            continue
        gy = float(scene.ground_y(hx, hz))
        for v in (-0.34, 0.34):
            px = hx - su * v; pz = hz + cu * v
            add_cyl_world(scene, px, pz, gy - 0.55, gy + 0.78, 0.032, "BikeRackSteelDE", segs=6, cap_top=False)
        add_oriented_box(scene, hx, hz, yaw_deg + 90.0, -0.36, 0.36, gy + 0.745, gy + 0.802, -0.032, 0.032,
                         "BikeRackSteelDE", 2.0, skip_bottom=False)
        placed += 1
    return placed


def add_parked_car_safe(scene, cx, cz, yaw_deg, style="sedan", color=(192, 195, 198), domain=None):
    """Grounded curbside parked car: validates flatness, off-asphalt 5x5 footprint, building clearance,
    existing prop/tree/lamp separation and mapkit collision-box 3x3 sample grid before placing."""
    L, W = _CAR_SPECS.get(style, _CAR_SPECS["sedan"])
    rad = math.radians(yaw_deg); c, s = math.cos(rad), math.sin(rad)
    gys = []
    for iu in (-0.48, -0.24, 0.0, 0.24, 0.48):
        for iv in (-0.48, -0.24, 0.0, 0.24, 0.48):
            lx = iu * L; ly = iv * W
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            if domain is not None and not domain(wx, wz):
                return None
            if scene.fsb.has_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=0.22):
                return None
            if not _bld_clear(wx, wz, margin=0.50):
                return None
            if any(math.hypot(wx - ox, wz - oz) < 2.2 for ox, oz in _TREES_PLACED):
                return None
            gys.append(float(scene.ground_y(wx, wz)))
    if max(gys) - min(gys) > 0.030:
        return None
    # mapkit registers the vehicle collider with yaw+90: require zero live asphalt & clear of buildings
    cr = math.radians(yaw_deg + 90.0); ca, sa = math.cos(cr), math.sin(cr)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if scene.fsb.has_asphalt(wx, wz) or not _bld_clear(wx, wz, margin=0.20):
                return None
    # avoid existing props / lamps / small outbuilding rects
    for pa in scene.prop_anchors:
        px, pz = pa.get("pos_xz", (0.0, 0.0))
        if math.hypot(cx - px, cz - pz) < 2.6:
            return None
    for lx_, lz_ in scene.lamp_positions:
        if math.hypot(cx - lx_, cz - lz_) < 2.8:
            return None
    for (x0, x1, z0, z1) in _SMALL_RECTS:
        if x0 - 2.6 <= cx <= x1 + 2.6 and z0 - 2.6 <= cz <= z1 + 2.6:
            return None
    gy_c = float(scene.ground_y(cx, cz))
    add_parked_car(scene, (cx, cz), yaw_deg, style=style, color=color, base_y_override=gy_c)
    return (round(cx, 2), round(cz, 2))


def place_curbside_cars(scene, domain, specs):
    """Try primary pocket specs (cx, cz, yaw, style, color) with small nudges/rotations; returns placed list."""
    out = []
    for (cx, cz, yaw, style, color) in specs:
        res = None
        for dyaw in (0.0, -6.0, 6.0, -12.0, 12.0):
            for (dx, dz) in ((0.0, 0.0), (0.9, 0.0), (-0.9, 0.0), (0.0, 0.9), (0.0, -0.9), (1.4, 1.4), (-1.4, 1.4)):
                res = add_parked_car_safe(scene, cx + dx, cz + dz, yaw + dyaw, style=style, color=color, domain=domain)
                if res is not None:
                    break
            if res is not None:
                break
        if res is not None:
            out.append(res)
    return out


# ==============================================================================
# Cycle 5 compact cars (budget-friendly ~135-tri curbside cars for NG / E / CS)
# ==============================================================================

def _validate_car_spot(scene, cx, cz, yaw_deg, style="sedan", domain=None):
    L, W = _CAR_SPECS.get(style, _CAR_SPECS["sedan"])
    rad = math.radians(yaw_deg); c, s = math.cos(rad), math.sin(rad)
    gys = []
    for iu in (-0.48, -0.24, 0.0, 0.24, 0.48):
        for iv in (-0.48, 0.0, 0.48):
            lx = iu * L; ly = iv * W
            wx = cx + lx * c - ly * s
            wz = cz - (lx * s + ly * c)
            if domain is not None and not domain(wx, wz):
                return None
            if scene.fsb.has_asphalt(wx, wz) or scene.fsb.has_asphalt_pad(wx, wz, pad=0.22):
                return None
            if not _bld_clear(wx, wz, margin=0.50):
                return None
            if any(math.hypot(wx - ox, wz - oz) < 2.2 for ox, oz in _TREES_PLACED):
                return None
            gys.append(float(scene.ground_y(wx, wz)))
    if max(gys) - min(gys) > 0.030:
        return None
    cr = math.radians(yaw_deg + 90.0); ca, sa = math.cos(cr), math.sin(cr)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if scene.fsb.has_asphalt(wx, wz) or not _bld_clear(wx, wz, margin=0.20):
                return None
    for pa in scene.prop_anchors:
        px, pz = pa.get("pos_xz", (0.0, 0.0))
        if math.hypot(cx - px, cz - pz) < 2.6:
            return None
    for lx_, lz_ in scene.lamp_positions:
        if math.hypot(cx - lx_, cz - lz_) < 2.8:
            return None
    for (x0, x1, z0, z1) in _SMALL_RECTS:
        if x0 - 2.6 <= cx <= x1 + 2.6 and z0 - 2.6 <= cz <= z1 + 2.6:
            return None
    return float(scene.ground_y(cx, cz))


def _add_compact_car(scene, cx, cz, yaw_deg, gy, style="sedan", color=(192, 195, 198)):
    """Compact grounded passenger car (~135 tris): sculpted two-tier body shell + THA7 glass +
    4 dark tires with silver rim hubs.  Matches mapkit _xform_point yaw convention 1:1 so the
    registered yaw+90 collider & car_* prop anchor validate cleanly (wheel_sink=0, road_hits=0)."""
    L, W = _CAR_SPECS.get(style, _CAR_SPECS["sedan"])
    rad = math.radians(yaw_deg); c, s = math.cos(rad), math.sin(rad)
    fx = (c, 0.0, -s); fy = (-s, 0.0, -c)

    def wp(lx, ly, lz):
        return (cx + lx * c - ly * s, gy + lz, cz - (lx * s + ly * c))

    paint_rgb = tuple(float(v) / 255.0 for v in color[:3])
    paint = scene.mat_bank.register_car_paint(paint_rgb)
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)

    def lbox(x0, x1, y0, y1, z0, z1, mat):
        add_quad_world(scene, wp(x0, y0, z1), wp(x1, y0, z1), wp(x1, y1, z1), wp(x0, y1, z1),
                       mat, 1.8, expected_n=(0, 1, 0))
        add_quad_world(scene, wp(x0, y0, z0), wp(x1, y0, z0), wp(x1, y0, z1), wp(x0, y0, z1),
                       mat, 1.8, expected_n=(-fy[0], 0.0, -fy[2]))
        add_quad_world(scene, wp(x1, y1, z0), wp(x0, y1, z0), wp(x0, y1, z1), wp(x1, y1, z1),
                       mat, 1.8, expected_n=fy)
        add_quad_world(scene, wp(x0, y1, z0), wp(x0, y0, z0), wp(x0, y0, z1), wp(x0, y1, z1),
                       mat, 1.8, expected_n=(-fx[0], 0.0, -fx[2]))
        add_quad_world(scene, wp(x1, y0, z0), wp(x1, y1, z0), wp(x1, y1, z1), wp(x1, y0, z1),
                       mat, 1.8, expected_n=fx)

    hb = W * 0.5; hl = L * 0.5
    # two-tier sculpted body shell
    lbox(-hl, hl, -hb + 0.06, hb - 0.06, 0.30, 0.86, paint)
    # dark rocker/sill & bumper band
    lbox(-hl + 0.05, hl - 0.05, -hb + 0.035, hb - 0.035, 0.19, 0.33, "plinth_dark_de")
    # cabin
    lbox(-hl * 0.56, hl * 0.28, -hb + 0.16, hb - 0.16, 0.86, 1.38, paint)
    # glass house panes (proud quads on 4 sides)
    gy0, gy1 = 0.95, 1.30
    sx0, sx1 = -hl * 0.50, hl * 0.22
    for sgn, yoff in ((1, hb - 0.155), (-1, -(hb - 0.155))):
        add_quad_world(scene, wp(sx0, yoff, gy0), wp(sx1, yoff, gy0), wp(sx1, yoff, gy1), wp(sx0, yoff, gy1),
                       "THA7WindowAtlasDE", 1.2, expected_n=(fy[0] * sgn, 0.0, fy[2] * sgn))
    add_quad_world(scene, wp(hl * 0.28, -hb + 0.20, gy0), wp(hl * 0.28, hb - 0.20, gy0),
                   wp(hl * 0.28, hb - 0.20, gy1), wp(hl * 0.28, -hb + 0.20, gy1),
                   "THA7WindowAtlasDE", 1.2, expected_n=fx)
    add_quad_world(scene, wp(-hl * 0.56, hb - 0.20, gy0), wp(-hl * 0.56, -hb + 0.20, gy0),
                   wp(-hl * 0.56, -hb + 0.20, gy1), wp(-hl * 0.56, hb - 0.20, gy1),
                   "THA7WindowAtlasDE", 1.2, expected_n=(-fx[0], 0.0, -fx[2]))
    # 4 wheels: 8-seg tire tread + silver hubcap disc
    wr, ww = 0.31, 0.20
    wxs = (-1.36, 1.36) if style != "van" else (-1.55, 1.45)
    for lx_w in wxs:
        for sgn in (-1, 1):
            ly_w = sgn * (hb - 0.09)
            y_in = ly_w - sgn * ww * 0.5
            y_out = ly_w + sgn * ww * 0.5
            ring_in = []; ring_out = []
            for i in range(8):
                a = 2.0 * math.pi * i / 8.0
                px = lx_w + math.cos(a) * wr; pz = wr + math.sin(a) * wr
                ring_in.append(scene.mesh.add_vert(*scene.to_local(*wp(px, y_in + sgn * 0.02, pz))))
                ring_out.append(scene.mesh.add_vert(*scene.to_local(*wp(px, y_out - sgn * 0.02, pz))))
            for i in range(8):
                jn = (i + 1) % 8
                a = 2.0 * math.pi * (i + 0.5) / 8.0
                rn = (math.cos(a) * fx[0], math.sin(a), math.cos(a) * fx[2])
                _strip_quad(scene, ring_in[i], ring_in[jn], ring_out[jn], ring_out[i], "CarTireDE", rn, uv_s=2.0, uv_w=1.0)
            en = (fy[0] * sgn, 0.0, fy[2] * sgn)
            hub = wp(lx_w, y_out + sgn * 0.012, wr)
            for i in range(8):
                jn = (i + 1) % 8
                a = 2.0 * math.pi * i / 8.0; b_ = 2.0 * math.pi * jn / 8.0
                p1 = wp(lx_w + math.cos(a) * wr * 0.94, y_out + sgn * 0.012, wr + math.sin(a) * wr * 0.94)
                p2 = wp(lx_w + math.cos(b_) * wr * 0.94, y_out + sgn * 0.012, wr + math.sin(b_) * wr * 0.94)
                _add_tri_auto(scene, hub, p1, p2, "CarRimDE", en, uv_scale=1.5)
    scene.prop_anchors.append({
        "kind": f"car_{style}",
        "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(gy, 3),
        "anchor_y": round(gy, 3),
        "bottom_y": round(gy, 3),
        "embed_m": 0.0,
        "overridden_base": True,
    })
    scene.register_collision_box(
        f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}",
        "vehicle", cx, cz, L, W, float(yaw_deg) + 90.0, gy, 1.42,
    )
    return (round(cx, 2), round(cz, 2))


def place_compact_cars(scene, domain, specs):
    """Try primary pocket specs with small nudges/rotations; places compact grounded cars."""
    out = []
    for (cx, cz, yaw, style, color) in specs:
        res = None
        for dyaw in (0.0, -6.0, 6.0, -12.0, 12.0):
            for (dx, dz) in ((0.0, 0.0), (0.8, 0.0), (-0.8, 0.0), (0.0, 0.8), (0.0, -0.8), (1.3, 1.3), (-1.3, 1.3), (1.3, -1.3), (-1.3, -1.3)):
                gy = _validate_car_spot(scene, cx + dx, cz + dz, yaw + dyaw, style=style, domain=domain)
                if gy is not None:
                    res = _add_compact_car(scene, cx + dx, cz + dz, yaw + dyaw, gy, style=style, color=color)
                    break
            if res is not None:
                break
        if res is not None:
            out.append(res)
    return out


def add_goldbach_bridges_and_rails(scene, stations, domain, which):
    """Cycle 4: rustic timber footbridge at Luedersweg crossing + timber bank handrails along
    the Goldbach crossing banks (NG); stone arched bridge + timber handrails at Simmedenweg (CS)."""
    out = {}
    if which == "NG":
        # Rustic timber footbridge across the Luedersweg crossing (z ~ -2526.5, east-west deck)
        out["timber_bridge_lueders"] = add_timber_footbridge(scene, 3997.5, -2526.5, length=5.0, width=1.32,
                                                             yaw_deg=0.0, domain=domain)
        # Timber handrails on both banks of the Luedersweg crossing (north & south of the timber deck)
        rails = [
            add_timber_handrail(scene, _bank_rail_line(stations, +1, -2514.0, -2522.5), domain=domain),
            add_timber_handrail(scene, _bank_rail_line(stations, -1, -2514.0, -2522.5), domain=domain),
            add_timber_handrail(scene, _bank_rail_line(stations, +1, -2530.5, -2539.0), domain=domain),
            add_timber_handrail(scene, _bank_rail_line(stations, -1, -2530.5, -2539.0), domain=domain),
            # Wintertal culvert / crossing entry handrails on the east bank run north of Wintertal
            add_timber_handrail(scene, _bank_rail_line(stations, +1, -2357.0, -2367.0), domain=domain),
        ]
        out["rails"] = tuple(rails)
    elif which == "CS":
        # Timber handrails on both banks at the Simmedenweg crossing (north & south of stone bridge)
        rails = [
            add_timber_handrail(scene, _bank_rail_line(stations, +1, -2648.0, -2657.0), domain=domain),
            add_timber_handrail(scene, _bank_rail_line(stations, -1, -2648.0, -2657.0), domain=domain),
        ]
        out["rails"] = tuple(rails)
        out["stone_bridge"] = add_goldbach_footbridge(scene, 4018.0, 162.5, -2665.0, domain)
    return out


# ==============================================================================
# Sub-block builders (6 strictly disjoint balanced regions, all 424 buildings)
# ==============================================================================

def build_block_1(gt):
    """NW residential x [3550.5, 3759.5], z [-2599.5, -2150.5] + Keglerheim Eichholz + Siebert."""
    scene = MapScene(GLB_NW, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=FULL_RADIUS)
    register_custom_materials(scene, signs=("SignKeglerheimDE", "SignSiebertDE"))

    def d1(x, z):
        return BBOX[0] + 1.5 <= x <= SEAM_NX1 - 0.5 and -2599.5 <= z <= BBOX[3] - 1.5

    # Smooth beveled granite curbs along Oberzwehrener Str NW & Wintertalstrasse West
    add_beveled_granite_curb(scene, [(3617.0, -2470.0), (3611.0, -2425.0), (3604.0, -2380.0),
                                     (3602.3, -2360.0), (3601.5, -2340.0)], domain=d1)
    add_beveled_granite_curb(scene, [(3782.0, -2373.9), (3822.0, -2372.9), (3866.2, -2378.6)], domain=d1)
    # Cycle 4: smooth granite curb continuation along Oberzwehrener Str south section (FSB mat-8 chain)
    add_beveled_granite_curb(scene, [(3597.5, -2598.0), (3596.6, -2560.0), (3598.0, -2520.0)], domain=d1)

    # Wintertalstrasse NVV stop pylon & shelter (3767.6, -2381.4)
    add_nvv_pylon_safe(scene, 3767.6, -2381.4, yaw_deg=90.0, domain=d1)
    add_bus_shelter_safe(scene, (3764.0, -2386.0), yaw=90.0, bays=2, domain=d1)
    # Cycle 3 OSM micro-props in NW: waste baskets & park benches (3583..3591, -2444..-2466)
    for wx_, wz_ in [(3592.0, -2457.7), (3760.0, -2384.0)]:
        add_trash_bin_safe(scene, wx_, wz_, domain=d1, blue=True)
    for bx_, bz_, yw_ in [(3583.6, -2444.0, 80.0), (3589.8, -2457.5, 85.0), (3591.3, -2465.8, 90.0), (3587.9, -2466.0, 90.0)]:
        add_bench_safe(scene, bx_, bz_, yaw_deg=yw_, length=1.7, domain=d1)

    for sx, sz, code in [(3774.0, -2378.0, "H"), (3618.0, -2448.0, "Z205"), (3655.0, -2320.0, "Z205"), (3808.0, -2370.0, "H")]:
        add_grounded_stvo(scene, sx, sz, yaw_deg=0.0, code=code, domain=d1)

    # Keglerheim Eichholz (3576, -2230) forecourt paving & totem sign
    add_paving_area(scene, 3558.0, 3622.0, -2265.0, -2205.0, grid_step=9.0, domain=d1)
    add_station_totem(scene, 3608.0, -2242.0, yaw_deg=170.0, sign_mat="SignKeglerheimDE", width=3.0, height=2.3, domain=d1)

    add_hedge_safe(scene, [(3800.0, -2360.0), (3868.0, -2364.0)], height=1.05, width=0.75, seed=521, domain=d1)
    add_hedge_safe(scene, [(3725.0, -2440.0), (3785.0, -2446.0)], height=1.10, width=0.78, seed=523, domain=d1)

    for bx, bz, yaw in [(3770.0, -2392.0, 90.0), (3822.0, -2366.0, 0.0), (3612.0, -2232.0, 170.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=d1)
    for px, pz in [(3776.0, -2388.0), (3828.0, -2368.0), (3606.0, -2230.0)]:
        add_planter_safe(scene, px, pz, seed=hash((px, pz)) & 0xFFFF, domain=d1)
    for bx, bz in [(3762.0, -2384.0), (3772.0, -2380.0), (3620.0, -2452.0), (3616.0, -2438.0)]:
        add_bollard_safe(scene, bx, bz, style="drop_post", domain=d1)
    add_postbox_safe(scene, 3768.0, -2374.0, domain=d1)

    for lx, lz in [(3614.0, -2450.0), (3610.0, -2400.0), (3624.0, -2350.0), (3770.0, -2374.0),
                   (3845.0, -2368.0), (3650.0, -2290.0), (3595.0, -2515.0)]:
        sx, sz = safe_spot(scene, lx, lz, pad=0.7, domain=d1)
        if is_clear_point(scene, sx, sz, pad=0.5) and d1(sx, sz):
            try:
                scene.add_lamp_row([(sx, sz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=8.0)
            except Exception:
                pass

    # Dense residential & garden trees (native tree_*_lod1.glb, >= 7.2m separation)
    tree_cands = [
        (3590.0, -2490.0), (3622.0, -2420.0), (3645.0, -2325.0), (3675.0, -2185.0),
        (3718.0, -2265.0), (3750.0, -2338.0), (3788.0, -2248.0), (3810.0, -2480.0),
        (3838.0, -2225.0), (3868.0, -2440.0), (3665.0, -2410.0), (3695.0, -2355.0),
        (3720.0, -2430.0), (3748.0, -2280.0), (3772.0, -2215.0), (3795.0, -2310.0),
        (3815.0, -2415.0), (3840.0, -2335.0), (3860.0, -2520.0), (3582.0, -2435.0),
        (3576.0, -2365.0), (3588.0, -2295.0), (3605.0, -2190.0), (3628.0, -2250.0),
        (3650.0, -2190.0), (3672.0, -2480.0), (3692.0, -2530.0), (3712.0, -2500.0),
        (3738.0, -2525.0), (3758.0, -2475.0), (3782.0, -2520.0), (3805.0, -2540.0),
        (3828.0, -2505.0), (3852.0, -2390.0), (3870.0, -2290.0), (3872.0, -2185.0),
        (3845.0, -2170.0), (3808.0, -2175.0), (3775.0, -2195.0), (3738.0, -2185.0),
        (3700.0, -2205.0), (3610.0, -2320.0), (3596.0, -2390.0), (3602.0, -2465.0),
        (3632.0, -2445.0), (3650.0, -2375.0), (3678.0, -2310.0), (3700.0, -2270.0),
        (3730.0, -2345.0), (3760.0, -2415.0), (3800.0, -2265.0), (3830.0, -2370.0),
        # Cycle 5: additional native street/garden tree candidates (auto-validated clearance & >=7.2m sep)
        (3570.0, -2570.0), (3592.0, -2540.0), (3618.0, -2505.0), (3640.0, -2470.0),
        (3668.0, -2435.0), (3690.0, -2400.0), (3712.0, -2365.0), (3735.0, -2320.0),
        (3758.0, -2285.0), (3778.0, -2250.0), (3798.0, -2210.0), (3822.0, -2185.0),
        (3848.0, -2240.0), (3856.0, -2315.0), (3862.0, -2475.0), (3678.0, -2555.0),
    ]
    for tx, tz in tree_cands:
        sp = ("linden", "oak", "birch", "conifer")[(int(tx) // 3) % 4]
        add_tree_safe(scene, tx, tz, species=sp, scale=0.90 + 0.10 * ((int(tx) % 3) / 2.0),
                      yaw_deg=(tx * 7) % 360, domain=d1, max_r=5.0)

    blds = [b for b in _filtered_buildings(gt) if _subblock_of(b["cx"], b["cz"]) == (1, 1)]
    built = 0
    skipped = []
    for idx, b in enumerate(blds):
        shop_kind = None
        if b["id"] == "way/207357886":
            shop_kind = ("SignKeglerheimDE", "AwningGreenDE")
        elif b["id"] == "way/340719281":
            shop_kind = ("SignSiebertDE", "AwningBurgundyDE")
        if add_ks_building(scene, b, gt["bbox"], idx=idx, primary_dist=_primary_dist(b["cx"], b["cz"]),
                           shop_kind=shop_kind) is not None:
            built += 1
        else:
            skipped.append(b)
    built += _recover_skipped_buildings(scene, gt, (1, 1), skipped)
    small_n = _add_small_outbuildings(scene, gt, (1, 1))
    print(f"  NW recovered={len(skipped)}->pass1 small={small_n}")
    # Cycle 4: curbside parked cars along Oberzwehrener Strasse
    print("  NW cars:", place_curbside_cars(scene, d1, [(3589.0, -2502.0, 92.4, "sedan", (192, 195, 198)),
                                                      (3589.0, -2446.0, 84.4, "wagon", (40, 52, 74))]))

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_NW}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
    print(f"[{GLB_NW}] ok={ok} blds={built}/{len(blds)} size={rep.get('size_mib')} tris={report_tris(rep)} road_hits={rep.get('road_hits')}")
    extra = [{"minX": 3550.5, "maxX": SEAM_NX1 - 0.5, "minZ": -2599.5, "maxZ": -2150.5}]
    return {"scene": scene, "id": GLB_NW, "name": "KS-050 NW Oberzwehren Residential & Eichholz", "glb": glb_path,
            "report": rep, "ok": ok, "extra_masks": extra, "bld_count": built}


def build_block_2(gt):
    """North Goldbach greenway & Wintertal central x [3760.0, 4063.5], z [-2599.5, -2150.5] + Friseur ELena."""
    scene = MapScene(GLB_NG, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=FULL_RADIUS)
    register_custom_materials(scene, signs=("SignGoldbachDE", "SignFriseurDE"))

    def d2(x, z):
        return SEAM_NX1 <= x <= SEAM_NX2 - 0.5 and -2599.5 <= z <= BBOX[3] - 1.5

    # Cycle 4: Goldbach north arm recessed stone-coped banks aligned to live FSB COVER_WATER
    # (ZERO opaque water quads) + dry weathered pebble/earth swale west branch (no live water).
    add_goldbach_channel(scene, NG_ST, domain=d2, seed=4100)
    branch_n = [(3908.0, -2382.0), (3912.0, -2410.0), (3926.0, -2439.0), (3938.0, -2460.0),
                (3950.0, -2480.0), (3964.0, -2497.0), (3972.0, -2508.0), (3976.5, -2522.0),
                (3978.5, -2540.0), (3980.0, -2575.0), (3983.0, -2596.0)]
    add_dry_creek_swale(scene, branch_n, domain=d2, offset=-2.65, width=1.35, seed=4301)
    print("  NG goldbach bridges/rails:", add_goldbach_bridges_and_rails(scene, NG_ST, d2, "NG"))

    # Greenway marker totem near Wintertal entrance (3992, -2376)
    add_station_totem(scene, 3989.0, -2372.0, yaw_deg=165.0, sign_mat="SignGoldbachDE", width=2.8, height=2.3, domain=d2)

    # Smooth beveled granite curb along Wintertalstrasse East (within block 2 x <= 4063.5)
    add_beveled_granite_curb(scene, [(4003.9, -2369.6), (4050.0, -2366.5), (4062.5, -2365.6)], domain=d2)

    # NVV stop near Am Goldbach (3993.6,-2371.1) + bus shelter
    add_nvv_pylon_safe(scene, 3993.6, -2371.1, yaw_deg=180.0, domain=d2)
    add_bus_shelter_safe(scene, (4000.0, -2368.0), yaw=180.0, bays=2, domain=d2)
    for sx, sz, code in [(3988.0, -2376.0, "H"), (4050.0, -2374.0, "Z274-30"), (4108.0, -2362.0, "Z205")]:
        add_grounded_stvo(scene, sx, sz, yaw_deg=10.0, code=code, domain=d2)

    # Riparian Native Hain / greenway trees around the Goldbach north arm (sightline-cleared along
    # the live stream and the commons_01 / commons_02 photo axes; dense native tree_*_lod1.glb backdrop).
    corr_trees = []
    for z in range(-2555, -2378, 7):
        for x in range(3892, 4112, 9):
            corr_trees.append((x, z))

    def _seg_dist_st(tx, tz):
        best = 1e9
        for a, b in zip(NG_ST, NG_ST[1:]):
            ax, az = a[0], a[1]; bx, bz = b[0], b[1]
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz
            if l2 <= 0:
                continue
            t = max(0.0, min(1.0, ((tx - ax) * dx + (tz - az) * dz) / l2))
            d = math.hypot(tx - (ax + dx * t), tz - (az + dz * t))
            if d < best:
                best = d
        return best

    def _in_sight_cone(cx, cz, hdg_deg, half_deg, max_d):
        hx, hz = cx + math.sin(math.radians(hdg_deg)) * 10.0, cz - math.cos(math.radians(hdg_deg)) * 10.0
        dx, dz = hx - cx, hz - cz
        L = math.hypot(dx, dz)
        dx /= L; dz /= L
        px, pz = tx_ - cx, tz_ - cz
        along = px * dx + pz * dz
        lat = abs(px * dz - pz * dx)
        return 0.0 < along < max_d and lat < max(2.6, along * math.tan(math.radians(half_deg)))

    for tx_, tz_ in corr_trees:
        dn = _seg_dist_st(tx_, tz_)
        dn_b = _point_seg_dist(tx_, tz_, branch_n)
        d_am = _point_seg_dist(tx_, tz_, [(4004.1, -2373.2), (4034.1, -2516.6), (4056.0, -2615.0)])
        if dn > 22.0 and dn_b > 20.0 and d_am > 20.0:
            continue
        # keep the live water channel and its stone-coped banks open (>= 6.2m from channel centreline)
        if dn < 6.2:
            continue
        if dn_b < 2.6:
            continue
        # clear selective foreground sightline cones for reference photo compositions
        if _in_sight_cone(3989.7, -2523.21, 156.07, 34.0, 42.0):
            continue
        if _in_sight_cone(3972.48, -2376.31, 12.54, 34.0, 42.0):
            continue
        sp = ("linden", "oak", "birch", "oak")[(int(tx_) + int(tz_)) % 4]
        add_tree_safe(scene, tx_, tz_, species=sp, scale=0.95 + 0.12 * (int(tx_) % 3), yaw_deg=(tx_ * 11) % 360,
                      domain=d2, max_r=3.0)

    # Additional greenway benches & planters along path
    for bx, bz, yaw in [(3996.0, -2455.0, 160.0), (4010.0, -2510.0, 160.0), (4024.0, -2362.0, 180.0),
                        (3968.0, -2400.0, 170.0), (4075.0, -2425.0, 90.0), (4096.0, -2525.0, 180.0),
                        (3905.0, -2384.0, 95.0), (3909.0, -2372.0, 95.0), (3905.0, -2379.0, 95.0),
                        (3920.0, -2469.6, 110.0), (3915.0, -2473.5, 110.0), (3925.5, -2466.0, 110.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=d2)
    # Cycle 3 OSM micro-props in NG: litter bins, dog-bag dispenser, cigarette vending box
    for bx, bz in [(3931.7, -2462.1), (3905.2, -2389.2), (3908.8, -2369.2), (3989.0, -2376.0)]:
        add_trash_bin_safe(scene, bx, bz, domain=d2, blue=True)
    add_micro_dispenser_safe(scene, 3957.8, -2372.4, domain=d2, kind="excrement_bags")
    add_micro_dispenser_safe(scene, 3782.5, -2341.6, domain=d2, kind="cigarettes")
    for px, pz in [(3994.0, -2376.0), (4020.0, -2460.0), (4072.0, -2372.0), (4104.0, -2450.0)]:
        add_planter_safe(scene, px, pz, seed=hash((px, pz)) & 0xFFFF, domain=d2)
    for lx, lz in [(4015.0, -2380.0), (4035.0, -2470.0), (4055.0, -2545.0), (4105.0, -2380.0)]:
        sx, sz = safe_spot(scene, lx, lz, pad=0.7, domain=d2)
        if is_clear_point(scene, sx, sz, pad=0.5) and d2(sx, sz):
            try:
                scene.add_lamp_row([(sx, sz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=7.6)
            except Exception:
                pass

    blds = [b for b in _filtered_buildings(gt) if _subblock_of(b["cx"], b["cz"]) == (2, 1)]
    built = 0
    skipped = []
    for idx, b in enumerate(blds):
        shop_kind = ("SignFriseurDE", "AwningBurgundyDE") if b["id"] == "way/206450930" else None
        if add_ks_building(scene, b, gt["bbox"], idx=idx, primary_dist=_primary_dist(b["cx"], b["cz"]),
                           shop_kind=shop_kind) is not None:
            built += 1
        else:
            skipped.append(b)
    built += _recover_skipped_buildings(scene, gt, (2, 1), skipped)
    small_n = _add_small_outbuildings(scene, gt, (2, 1))
    print(f"  NG recovered={len(skipped)}->pass1 small={small_n}")
    # Cycle 4: OSM bicycle_parking node/1453821987 (3911.1,-2378.9) near Wintertal entrance + curbside car
    print("  NG bike racks:", add_bike_rack_cluster_safe(scene, 3911.1, -2378.9, 95.0, hoops=3, spacing=0.80, domain=d2))
    # Cycle 5: grounded curbside cars in NG (validated flat pockets along residential streets)
    print("  NG cars:", place_compact_cars(scene, d2, [(3969.2, -2259.5, 125.5, "sedan", (150, 32, 30)),
                                                     (3779.6, -2202.5, 100.1, "wagon", (64, 74, 86)),
                                                     (3816.4, -2392.2, 177.9, "sedan", (200, 202, 205))]))

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_NG}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
    print(f"[{GLB_NG}] ok={ok} blds={built}/{len(blds)} size={rep.get('size_mib')} tris={report_tris(rep)} road_hits={rep.get('road_hits')}")
    extra = [{"minX": SEAM_NX1, "maxX": SEAM_NX2 - 0.5, "minZ": -2599.5, "maxZ": -2150.5}]
    return {"scene": scene, "id": GLB_NG, "name": "KS-050 North Goldbach Greenway & Wintertal", "glb": glb_path,
            "report": rep, "ok": ok, "extra_masks": extra, "bld_count": built}


def build_block_3(gt):
    """SW Bahnhof Oberzwehren + bus forecourt + Lebensbaum + rail x [3550.5, 3807.5], z [-2849.5, -2600.0]."""
    scene = MapScene(GLB_SW, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=FULL_RADIUS)
    register_custom_materials(scene, signs=("SignBahnhofDE", "SignLebensbaumDE", "SignSiebertDE", "SignRoutesDE", "SignTrailDE", "SignRadwegDE"))

    def d3(x, z):
        return BBOX[0] + 1.5 <= x <= SEAM_SX1 - 0.5 and BBOX[2] + 1.5 <= z <= SEAM_Z - 0.5

    add_bahnhof_oberzwehren(scene)

    # Smooth curbs along SW Oberzwehrener Str
    add_beveled_granite_curb(scene, [(3571.7, -2813.6), (3564.9, -2744.7), (3565.5, -2698.5)], domain=d3)

    # Additional SW residential trees & benches (20+ extra)
    for tx, tz in [(3672.0, -2586.0), (3740.0, -2690.0), (3780.0, -2730.0), (3770.0, -2800.0),
                   (3680.0, -2800.0), (3585.0, -2750.0), (3610.0, -2820.0), (3730.0, -2835.0),
                   (3580.0, -2635.0), (3592.0, -2655.0), (3600.0, -2600.0), (3630.0, -2620.0),
                   (3660.0, -2645.0), (3640.0, -2675.0), (3620.0, -2705.0), (3648.0, -2725.0),
                   (3675.0, -2700.0), (3715.0, -2660.0), (3725.0, -2745.0), (3758.0, -2725.0),
                   (3788.0, -2670.0), (3750.0, -2650.0), (3705.0, -2790.0), (3625.0, -2790.0),
                   # Cycle 5: extra SW residential/park-edge tree candidates
                   (3565.0, -2700.0), (3575.0, -2670.0), (3585.0, -2640.0), (3620.0, -2615.0),
                   (3650.0, -2625.0), (3690.0, -2650.0), (3730.0, -2670.0), (3765.0, -2695.0),
                   (3790.0, -2715.0), (3775.0, -2760.0), (3750.0, -2785.0), (3710.0, -2820.0),
                   (3665.0, -2830.0), (3640.0, -2810.0), (3595.0, -2815.0), (3570.0, -2785.0)]:
        sp = ("linden", "oak", "birch", "linden")[(int(tx) // 3) % 4]
        add_tree_safe(scene, tx, tz, species=sp, scale=0.92 + 0.06 * (int(tx) % 3), yaw_deg=(tx * 5) % 360,
                      domain=d3, max_r=5.0)
    for bx, bz, yaw in [(3628.0, -2660.0, 45.0), (3660.0, -2592.0, 0.0), (3745.0, -2685.0, 160.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=d3)

    blds = [b for b in _filtered_buildings(gt) if _subblock_of(b["cx"], b["cz"]) == (1, 2)]
    built = 0
    skipped = []
    for idx, b in enumerate(blds):
        shop_kind = None
        if add_ks_building(scene, b, gt["bbox"], idx=idx, primary_dist=_primary_dist(b["cx"], b["cz"]),
                           shop_kind=shop_kind) is not None:
            built += 1
        else:
            skipped.append(b)
    built += _recover_skipped_buildings(scene, gt, (1, 2), skipped)
    small_n = _add_small_outbuildings(scene, gt, (1, 2))
    print(f"  SW recovered={len(skipped)}->pass1 small={small_n}")
    # Cycle 4: OSM bicycle_parking node/1425002921 (3704.2,-2613.1, capacity 6) near Bahnhof + curbside cars
    print("  SW bike racks:", add_bike_rack_cluster_safe(scene, 3704.18, -2613.14, 25.0, hoops=5, spacing=0.80, domain=d3))
    print("  SW cars:", place_curbside_cars(scene, d3, [(3605.0, -2654.0, 87.2, "sedan", (128, 38, 36))]))

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_SW}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
    print(f"[{GLB_SW}] ok={ok} blds={built}/{len(blds)} size={rep.get('size_mib')} tris={report_tris(rep)} road_hits={rep.get('road_hits')}")
    extra = [{"minX": 3550.5, "maxX": SEAM_SX1 - 0.5, "minZ": -2849.5, "maxZ": SEAM_Z - 0.5}]
    return {"scene": scene, "id": GLB_SW, "name": "KS-050 SW Bahnhof Oberzwehren & Lebensbaum", "glb": glb_path,
            "report": rep, "ok": ok, "extra_masks": extra, "bld_count": built}


def build_block_4(gt):
    """South Goldbach LSG greenway + stone footbridge + Simmedenweg x [3808.0, 4109.5], z [-2849.5, -2600.0]."""
    scene = MapScene(GLB_CS, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=FULL_RADIUS)
    register_custom_materials(scene, signs=("SignGoldbachDE",))

    def d4(x, z):
        return SEAM_SX1 <= x <= SEAM_SX2 - 0.5 and BBOX[2] + 1.5 <= z <= SEAM_Z - 0.5

    # Cycle 4: Goldbach south arm recessed stone-coped banks aligned to live FSB COVER_WATER
    # (ZERO opaque water quads) + dry weathered pebble/earth swale west branch south.
    add_goldbach_channel(scene, CS_ST, domain=d4, seed=4120, coping_mod=6, boulder_mod=7, reed_mod=5)
    branch_sw = [(3984.0, -2606.0), (3986.0, -2620.0), (3990.0, -2634.0), (3995.0, -2645.0)]
    add_dry_creek_swale(scene, branch_sw, domain=d4, offset=-2.65, width=1.25, seed=4317, step=4.0)

    # Cycle 4: rustic timber footbridge at Luedersweg crossing + timber bank handrails +
    # stone arched footbridge at Simmedenweg connector crossing (~4018, -2665)
    print("  CS goldbach bridges/rails:", add_goldbach_bridges_and_rails(scene, CS_ST, d4, "CS"))

    # LSG greenway totem sign near footbridge entrance (clear spot)
    add_station_totem(scene, 4024.0, -2652.0, yaw_deg=10.0, sign_mat="SignGoldbachDE", width=2.8, height=2.35, domain=d4)

    # Greenway paving pad near Simmedenweg (3995..4060, -2675..-2620)
    add_paving_area(scene, 4002.0, 4048.0, -2652.0, -2624.0, grid_step=10.0, domain=d4)

    # Smooth beveled curb along Simmedenweg (clear run 3926..3979)
    add_beveled_granite_curb(scene, [(3926.2, -2652.8), (3952.0, -2657.0), (3978.8, -2661.7)], domain=d4)

    # NVV stop & shelter at Simmedenweg (4040, -2666)
    add_nvv_pylon_safe(scene, 4040.0, -2666.0, yaw_deg=70.0, domain=d4)
    add_bus_shelter_safe(scene, (4046.0, -2668.0), yaw=70.0, bays=1, domain=d4)
    for sx, sz, code in [(4058.0, -2666.5, "Z205"), (4046.0, -2372.0, "Z205"), (4104.0, -2640.0, "Z205"),
                         (3994.0, -2654.0, "H")]:
        add_grounded_stvo(scene, sx, sz, yaw_deg=10.0, code=code, domain=d4)

    # Riparian trees around the Goldbach south arm (sightline-cleared along live stream & pond;
    # commons_03 photo axis kept open). Dense native tree_*_lod1.glb backdrop retained.
    corr_trees = []
    for z in range(-2845, -2602, 7):
        for x in range(3888, 4112, 9):
            corr_trees.append((x, z))

    def _seg_dist_cs(tx, tz):
        best = 1e9
        for a, b in zip(CS_ST, CS_ST[1:]):
            ax, az = a[0], a[1]; bx, bz = b[0], b[1]
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz
            if l2 <= 0:
                continue
            t = max(0.0, min(1.0, ((tx - ax) * dx + (tz - az) * dz) / l2))
            d = math.hypot(tx - (ax + dx * t), tz - (az + dz * t))
            if d < best:
                best = d
        return best

    def _in_sight_cone3(cx, cz, hdg_deg, half_deg, max_d):
        hx, hz = cx + math.sin(math.radians(hdg_deg)) * 10.0, cz - math.cos(math.radians(hdg_deg)) * 10.0
        dx, dz = hx - cx, hz - cz
        L = math.hypot(dx, dz)
        dx /= L; dz /= L
        px, pz = tx_ - cx, tz_ - cz
        along = px * dx + pz * dz
        lat = abs(px * dz - pz * dx)
        return 0.0 < along < max_d and lat < max(2.6, along * math.tan(math.radians(half_deg)))

    for tx_, tz_ in corr_trees:
        dn = _seg_dist_cs(tx_, tz_)
        dn_b = _point_seg_dist(tx_, tz_, branch_sw)
        if dn > 22.0 and dn_b > 18.0:
            continue
        if dn < 6.2:
            continue
        if dn_b < 2.4:
            continue
        if _in_sight_cone3(4016.73, -2662.4, 185.88, 36.0, 46.0):
            continue
        sp = ("linden", "oak", "birch", "oak")[(int(tx_) + int(tz_)) % 4]
        add_tree_safe(scene, tx_, tz_, species=sp, scale=0.95 + 0.14 * (int(tx_) % 3), yaw_deg=(tx_ * 13) % 360,
                      domain=d4, max_r=3.0)

    # Hedges, benches, planters & lamps along greenway and Simmedenweg
    add_hedge_safe(scene, [(4012.0, -2683.5), (4048.0, -2690.0)], height=1.10, width=0.78, seed=541, domain=d4)
    add_hedge_safe(scene, [(3915.0, -2640.0), (3950.0, -2648.0)], height=1.05, width=0.75, seed=543, domain=d4)
    for bx, bz, yaw in [(4022.0, -2656.0, 0.0), (3960.0, -2642.0, 10.0), (4008.0, -2470.0, 160.0),
                        (4016.0, -2720.0, 170.0), (3988.0, -2590.0, 170.0), (4078.0, -2575.0, 180.0),
                        (3998.9, -2673.2, 190.0), (3996.0, -2675.1, 190.0), (3992.4, -2677.3, 190.0)]:
        add_bench_safe(scene, bx, bz, yaw_deg=yaw, domain=d4)
    # Cycle 3 OSM micro-props in CS: litter bins & dog-bag dispensers
    for bx, bz in [(4059.3, -2672.2), (3987.0, -2681.0), (4040.0, -2662.5)]:
        add_trash_bin_safe(scene, bx, bz, domain=d4, blue=True)
    add_micro_dispenser_safe(scene, 4057.2, -2669.2, domain=d4, kind="excrement_bags")
    add_micro_dispenser_safe(scene, 3967.9, -2719.2, domain=d4, kind="excrement_bags")
    add_micro_info_sign_safe(scene, 4012.0, -2645.0, yaw_deg=15.0, kind="map", domain=d4)
    for px, pz in [(4022.0, -2662.0), (4056.0, -2662.0), (4010.0, -2380.0), (4088.0, -2620.0)]:
        add_planter_safe(scene, px, pz, seed=hash((px, pz)) & 0xFFFF, domain=d4)
    for lx, lz in [(3935.0, -2644.0), (4010.0, -2668.0), (4028.0, -2740.0), (4098.0, -2560.0), (4090.0, -2475.0)]:
        sx, sz = safe_spot(scene, lx, lz, pad=0.7, domain=d4)
        if is_clear_point(scene, sx, sz, pad=0.5) and d4(sx, sz):
            try:
                scene.add_lamp_row([(sx, sz)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0, height=7.6)
            except Exception:
                pass

    blds = [b for b in _filtered_buildings(gt) if _subblock_of(b["cx"], b["cz"]) == (2, 2)]
    built = 0
    skipped = []
    for idx, b in enumerate(blds):
        if add_ks_building(scene, b, gt["bbox"], idx=idx, primary_dist=_primary_dist(b["cx"], b["cz"])) is not None:
            built += 1
        else:
            skipped.append(b)
    built += _recover_skipped_buildings(scene, gt, (2, 2), skipped)
    small_n = _add_small_outbuildings(scene, gt, (2, 2))
    print(f"  CS recovered={len(skipped)}->pass1 small={small_n}")
    # Cycle 4/5: OSM bicycle_parking node/1453822202 near Goldbach footbridge + compact curbside cars
    print("  CS bike racks:", add_bike_rack_cluster_safe(scene, 3994.13, -2665.68, 100.0, hoops=3, spacing=0.80, domain=d4))
    print("  CS cars:", place_compact_cars(scene, d4, [(4022.0, -2846.0, -99.1, "wagon", (44, 56, 78)),
                                                       (4070.0, -2642.0, -87.0, "sedan", (222, 224, 226))]))

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_CS}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
    print(f"[{GLB_CS}] ok={ok} blds={built}/{len(blds)} size={rep.get('size_mib')} tris={report_tris(rep)} road_hits={rep.get('road_hits')}")
    extra = [{"minX": SEAM_SX1, "maxX": SEAM_SX2 - 0.5, "minZ": -2849.5, "maxZ": SEAM_Z - 0.5}]
    return {"scene": scene, "id": GLB_CS, "name": "KS-050 Central South Goldbach LSG & Footbridge", "glb": glb_path,
            "report": rep, "ok": ok, "extra_masks": extra, "bld_count": built}


def build_block_5(gt):
    """East-South Bereitschaftspolizei / Erstaufnahme compound x [4110.0, 4449.5], z [-2849.5, -2600.0]."""
    scene = MapScene(GLB_EAST_S, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=FULL_RADIUS)
    register_custom_materials(scene, signs=("SignPolizeiDE", "SignErstaufnahmeDE", "SignKantineDE"))

    add_polizei_keilsberg_details(scene)

    hero_ids = {
        "Building_DEHE06180000K6wF", "Building_DEHE06180000K6ys", "Building_DEHE06180000K6cG",
        "Building_DEHE06180000K6yN", "Building_DEHE06180000K6cw", "Building_DEHE06180000K6cC",
        "Building_DEHE06180000K6yI",
    }

    blds = [b for b in _filtered_buildings(gt) if _subblock_of(b["cx"], b["cz"]) == (3, 2)]
    built = 0
    skipped = []
    for idx, b in enumerate(blds):
        if add_ks_building(scene, b, gt["bbox"], idx=idx, institutional=(b["id"] in hero_ids),
                           primary_dist=_primary_dist(b["cx"], b["cz"])) is not None:
            built += 1
        else:
            skipped.append(b)
    built += _recover_skipped_buildings(scene, gt, (3, 2), skipped, institutional=False)
    # Cycle 5: recover the last skipped E-block footprint (Building_DEHE06180000K6LC) on its dry
    # asphalt-free pocket so E reaches 79/79 main buildings.
    k6_ok = _place_k6lc_recovery(scene, gt, skipped, base_idx=700)
    if k6_ok:
        built += 1
    small_n = _add_small_outbuildings(scene, gt, (3, 2))
    print(f"  E recovered={len(skipped)}->pass1 k6lc={k6_ok} small={small_n}")

    def d_e(x, z):
        return SEAM_SX2 <= x <= BBOX[1] - 1.5 and BBOX[2] + 1.5 <= z <= SEAM_Z - 0.5

    # Cycle 5: grounded curbside cars on the Bereitschaftspolizei / Kantine service lanes
    print("  E cars:", place_compact_cars(scene, d_e, [(4393.0, -2814.1, 105.9, "wagon", (44, 56, 78)),
                                                    (4423.1, -2722.4, 106.2, "sedan", (192, 195, 198)),
                                                    (4333.5, -2618.7, 15.4, "wagon", (222, 224, 226)),
                                                    (4416.4, -2737.0, 106.2, "sedan", (132, 32, 30))]))

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_EAST_S}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
    print(f"[{GLB_EAST_S}] ok={ok} blds={built}/{len(blds)} size={rep.get('size_mib')} tris={report_tris(rep)} road_hits={rep.get('road_hits')}")
    extra = [{"minX": SEAM_SX2, "maxX": 4449.5, "minZ": -2849.5, "maxZ": SEAM_Z - 0.5}]
    return {"scene": scene, "id": GLB_EAST_S, "name": "KS-050 East Bereitschaftspolizei & Erstaufnahme", "glb": glb_path,
            "report": rep, "ok": ok, "extra_masks": extra, "bld_count": built}


def build_block_6(gt):
    """NE Keilsberg north residential + parkette x [4064.0, 4449.5], z [-2599.5, -2150.5]."""
    scene = MapScene(GLB_NE, tiles=TILES, anchor_xz=ANCHOR_XZ, radius=FULL_RADIUS)
    register_custom_materials(scene, signs=("SignKeilsbergDE", "SignErstaufnahmeDE"))

    add_keilsberg_north_details(scene)

    def dne(x, z):
        return SEAM_NX2 <= x <= BBOX[1] - 1.5 and -2599.5 <= z <= BBOX[3] - 1.5

    # Smooth beveled granite curbs along Keilsbergstrasse & Wintertal east end (block 6 x >= 4064.5)
    add_beveled_granite_curb(scene, [(4181.6, -2380.3), (4177.5, -2440.2), (4173.6, -2500.2)], domain=dne)
    add_beveled_granite_curb(scene, [(4064.8, -2365.5), (4100.0, -2362.7), (4148.0, -2363.7), (4177.0, -2357.8)], domain=dne)

    blds = [b for b in _filtered_buildings(gt) if _subblock_of(b["cx"], b["cz"]) == (3, 1)]
    built = 0
    skipped = []
    for idx, b in enumerate(blds):
        if add_ks_building(scene, b, gt["bbox"], idx=idx, primary_dist=_primary_dist(b["cx"], b["cz"])) is not None:
            built += 1
        else:
            skipped.append(b)
    built += _recover_skipped_buildings(scene, gt, (3, 1), skipped)
    small_n = _add_small_outbuildings(scene, gt, (3, 1))
    print(f"  NE recovered={len(skipped)}->pass1 small={small_n}")
    # Cycle 4: curbside parked cars along Wintertalstrasse / Keilsberg
    print("  NE cars:", place_curbside_cars(scene, dne, [(4150.0, -2358.0, 7.1, "wagon", (192, 195, 198)),
                                                      (4182.0, -2462.0, -93.8, "sedan", (62, 66, 70))]))

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_NE}.glb")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, raise_on_fail=False)
    print(f"[{GLB_NE}] ok={ok} blds={built}/{len(blds)} size={rep.get('size_mib')} tris={report_tris(rep)} road_hits={rep.get('road_hits')}")
    extra = [{"minX": SEAM_NX2, "maxX": 4449.5, "minZ": -2599.5, "maxZ": -2150.5}]
    return {"scene": scene, "id": GLB_NE, "name": "KS-050 NE Keilsberg Parkette & Residential", "glb": glb_path,
            "report": rep, "ok": ok, "extra_masks": extra, "bld_count": built}


def report_tris(rep):
    if isinstance(rep, dict):
        return rep.get("triangles") or rep.get("tris")
    return None


def _seed_existing_border_trees():
    """Pre-seed _TREES_PLACED with other-sector native trees within bbox pad 12m to guarantee >= 6.2m separation."""
    p = ksh.LANDMARKS_JSON
    if not os.path.exists(p):
        return
    try:
        lm = json.load(open(p, "r", encoding="utf-8"))
        for b in lm.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID or str(b.get("id", "")) in set(SUPERSEDES):
                continue
            bid_l = str(b.get("id", "")).lower()
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if BBOX[0] - 14.0 <= tx <= BBOX[1] + 14.0 and BBOX[2] - 14.0 <= tz <= BBOX[3] + 14.0:
                    _TREES_PLACED.append((tx, tz))
    except Exception:
        pass


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    _TREES_PLACED.clear()
    _BUILDING_POLYS.clear()
    _PLACED_RECTS.clear()
    _PLACED_POLYS.clear()
    _SMALL_RECTS.clear()
    _SMALL_POLYS.clear()
    gt = kbk.load_sector_gt(SECTOR_ID)
    for b in gt["buildings"]:
        pw = b.get("polygon_world") or []
        if len(pw) >= 3:
            _BUILDING_POLYS.append([(float(p[0]), float(p[1])) for p in pw])
    _seed_existing_border_trees()
    print(f"Seeded {len(_TREES_PLACED)} border trees & {len(_BUILDING_POLYS)} building polygons")

    specs = []
    for builder in (build_block_1, build_block_2, build_block_3, build_block_4, build_block_5, build_block_6):
        spec = builder(gt)
        if not spec.get("ok", False):
            print(f"[WARN] {spec['id']} build_and_verify issues: {spec['report'].get('issues') or spec['report'].get('errors')}")
        specs.append(spec)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    print("Registered sector scenes:", json.dumps({
        k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k in ("entries", "glbs", "total_masks", "landmarks_json")
    }))
    summary_path = os.path.join(BUILD_DIR, "cycle5_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "cycle": 5,
            "specs": [{
                "id": s["id"], "glb": s["glb"], "bld_count": s.get("bld_count"),
                "ok": s.get("ok", False),
                "size_mib": s["report"].get("size_mib") if isinstance(s["report"], dict) else None,
                "tris": report_tris(s["report"]),
                "road_hits": s["report"].get("road_hits") if isinstance(s["report"], dict) else None,
                "max_levitation": s["report"].get("max_levitation_m") if isinstance(s["report"], dict) else None,
                "wheel_sink": s["report"].get("wheel_sink_m") if isinstance(s["report"], dict) else None,
                "tree_instances": len(s["scene"].tree_instances),
            } for s in specs],
        }, f, indent=2)
    print("Saved summary:", summary_path)


if __name__ == "__main__":
    main()
