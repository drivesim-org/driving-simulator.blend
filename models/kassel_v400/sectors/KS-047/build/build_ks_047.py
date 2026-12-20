#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-047 - Niederzwehren Nordwest / Korbacher Strasse (Tier 2) Cycle 2 Builder.

Splits KS-047 [3600, 4400] x [-4300, -3450] into 8 strictly disjoint sub-block GLBs
(<= 2.20 MiB each, 0 overlaps) so every street-facing house gets multi-floor/multi-bay
framed windows, sills, entry doors, balconies and real roofs:

  1. ks047_01_nw_magazinhof_gewerbe   [3600,4030] x [-4300,-4070]: Moebel Boss, Action,
                                      Alte Heeresbaeckerei, Magazinhof Silos N/S/W & Parkhaus
  2. ks047_02_ne_herz_jesu_zentrum    [4030,4400] x [-4300,-4070]: Herz Jesu Kirche (refined),
                                      Johann-Amos-Comenius Schule, Gym, Pfarrbuero, Kita
  3. ks047_03_w_turnhalle_heckenpfad  [3600,4090] x [-4070,-3890]
  4. ks047_04_e_leimborn_langenhof    [4090,4400] x [-4070,-3890]
  5. ks047_05_w_rosengarten_korbacher [3600,4140] x [-3890,-3660]
  6. ks047_06_e_bruder_grimm_korbacher[4140,4400] x [-3890,-3660]
  7. ks047_07_sw_am_kranichholz       [3600,4070] x [-3660,-3450]: NVV stop, Korbacher West
  8. ks047_08_se_hofanlage_korbacher  [4070,4400] x [-3660,-3450]: Fraenkische Hofanlage,
                                      Highrise mjad, Korbacher Ost

Strictly ASCII / English (0 Cyrillic).
"""
from __future__ import annotations

import math
import os
import random
import sys

# Pre-import Blender-native numpy & PIL BEFORE ksh prepends venv site-packages
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
if "blender" in sys.executable.lower() or any("blender" in p.lower() for p in sys.path):
    sys.path[:] = [p for p in sys.path if "drivesim-venv" not in p]

import json
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import smooth_road_edge_y
try:
    import numpy as np
except Exception:
    np = None

SECTOR_ID = "KS-047"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-047"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

CHURCH_ID = "way/232013420"
COMENIUS_L_ID = "relation/5230018"
MOEBEL_ID = "way/173992296"
ACTION_ID = "way/260960677"
HEERES_ID = "way/370468217"
SILO_S_ID = "way/370468226"
SILO_N_ID = "way/370468228"
SILO_W_ID = "way/370468231"
PARKHAUS_ID = "way/926721347"
HALL08_ID = "way/1110480868"
GYM_ID = "way/231124060"
HOFANLAGE_ID = "Building_DEHE06180000K7gy"
HIGHRISE_ID = "Building_DEHE06180001mjad"

BESPOKE_NW = {MOEBEL_ID, ACTION_ID, HEERES_ID, SILO_S_ID, SILO_N_ID, SILO_W_ID, PARKHAUS_ID, HALL08_ID}
BESPOKE_OTHER = {CHURCH_ID, COMENIUS_L_ID, HOFANLAGE_ID}

# Architectural overrides for named / special buildings handled by add_fast_building
HERO_OVERRIDES = {
    GYM_ID: dict(wall_mat="plaster_cream_de", roof="flat", roof_mat="concrete_conc", win="ribbon"),
    HIGHRISE_ID: dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="concrete_conc", win="raffstore"),
    "way/350612386": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/350612387": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301276746": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301276268": dict(wall_mat="plaster_grey_de", roof="flat", roof_mat="concrete_conc", win="ribbon"),
    "way/489497508": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/232013421": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/138761757": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301355087": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301006163": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301101587": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301101588": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/301101589": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/170708744": dict(wall_mat="plaster_warm_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
    "way/257075312": dict(wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de", win="casement"),
}

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "PlasterOchreDE", "plaster_cream_de", "PlasterRoseDE",
    "plaster_warm_de", "brick_sand_de", "PlasterSageDE", "plaster_grey_de",
    "brick_red_de", "plaster_cream_de",
]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]


# ==============================================================================
# Materials
# ==============================================================================

def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("PlasterOchreDE", (0.78, 0.65, 0.41), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.64, 0.68, 0.61), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.74, 0.61, 0.56), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.72, 0.72, 0.70), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.52, 0.15, 0.14), 0.52, 0.25, 0.35),
        ("CopperSageGreyDE", (0.39, 0.50, 0.44), 0.56, 0.30, 0.32),
        ("CopperSageRibDE", (0.27, 0.37, 0.32), 0.50, 0.38, 0.36),
        ("SandstoneTrimDE", (0.64, 0.53, 0.39), 0.82, 0.0, 0.20),
        ("SandstoneDarkDE", (0.47, 0.39, 0.28), 0.85, 0.0, 0.18),
        ("GoldFinialDE", (0.84, 0.65, 0.19), 0.28, 0.85, 0.50),
        ("DoorDarkDE", (0.07, 0.055, 0.045), 0.55, 0.05, 0.25),
        ("DarkTimberDE", (0.20, 0.135, 0.08), 0.84, 0.0, 0.16),
        ("ShutterGreenDE", (0.16, 0.31, 0.20), 0.65, 0.05, 0.22),
        ("SkyGlassDE", (0.50, 0.64, 0.74), 0.20, 0.35, 0.50),
        ("BalconyGlassDE", (0.46, 0.53, 0.57), 0.28, 0.15, 0.42),
        ("SignBlueDE", (0.09, 0.27, 0.62), 0.52, 0.05, 0.26),
        ("SignRedDE", (0.72, 0.11, 0.12), 0.52, 0.05, 0.26),
        ("SignWhiteDE", (0.91, 0.91, 0.89), 0.55, 0.02, 0.22),
        ("SignYellowDE", (0.87, 0.68, 0.08), 0.55, 0.02, 0.22),
        ("RM_zebra_stripe", (0.88, 0.88, 0.86), 0.72, 0.0, 0.20),
        ("RM_bus_bay", (0.90, 0.72, 0.08), 0.72, 0.0, 0.20),
        ("TactileYellowDE", (0.88, 0.66, 0.05), 0.72, 0.0, 0.22),
        ("RidgeClayDE", (0.47, 0.21, 0.14), 0.80, 0.0, 0.18),
        ("RidgeSlateDE", (0.19, 0.21, 0.24), 0.66, 0.08, 0.26),
        ("ChimneyBrickDE", (0.43, 0.22, 0.16), 0.86, 0.0, 0.16),
        ("SoilGardenDE", (0.13, 0.095, 0.065), 0.94, 0.0, 0.10),
        ("BarkMulchDE", (0.18, 0.13, 0.09), 0.93, 0.0, 0.12),
        # Cycle 4 compact lite parked-car paints (smooth PBR, zero textures)
        ("CarSilverLiteDE", (0.58, 0.60, 0.63), 0.28, 0.42, 0.42),
        ("CarWhiteLiteDE", (0.78, 0.78, 0.75), 0.30, 0.28, 0.40),
        ("CarRedLiteDE", (0.42, 0.045, 0.055), 0.28, 0.36, 0.42),
        ("CarBlueLiteDE", (0.055, 0.14, 0.32), 0.28, 0.38, 0.42),
        ("CarGraphiteLiteDE", (0.09, 0.10, 0.12), 0.30, 0.40, 0.40),
        ("CarRoofLiteDE", (0.36, 0.38, 0.41), 0.34, 0.34, 0.38),
        ("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.12),
        ("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.42),
        ("BinBodyDarkDE", (0.11, 0.12, 0.13), 0.62, 0.18, 0.30),
        ("RopeHempDE", (0.56, 0.46, 0.30), 0.92, 0.0, 0.12),
        ("PicketTimberDE", (0.36, 0.28, 0.19), 0.88, 0.0, 0.14),
        ("ShrubDarkGreenDE", (0.10, 0.19, 0.09), 0.86, 0.0, 0.16),
        ("ShrubOliveGreenDE", (0.17, 0.21, 0.10), 0.88, 0.0, 0.15),
        ("StreamWaterDE", (0.09, 0.20, 0.22), 0.12, 0.15, 0.65),
        ("ReedGreenDE", (0.22, 0.30, 0.11), 0.90, 0.0, 0.12),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # Cycle 4 roof micro-relief materials: reuse the exact same Poly Haven diffuse/normal/rough
    # files (zero extra texture bytes) with boosted normal-map strength for crisp clay/slate courses.
    try:
        ts = mb._tex_specs
        # Cycle 5 texture budget trim: 512px -> 384px on the heaviest masonry/roof PBR sets
        # (~0.12 MiB extra per-block headroom; imperceptible at street scale, zero extra images).
        for _tk in ("stone_wall_de", "brick_sand_de", "brick_red_de",
                    "roof_clay_de", "roof_slate_de", "concrete_conc"):
            if _tk in ts:
                ts[_tk]["max_dim"] = 384
        if "RoofClayReliefDE" not in ts and "roof_clay_de" in ts:
            rc = dict(ts["roof_clay_de"])
            rc["nor_strength"] = 1.55
            rc["roughness"] = 0.74
            ts["RoofClayReliefDE"] = rc
        if "RoofSlateReliefDE" not in ts and "roof_slate_de" in ts:
            rs = dict(ts["roof_slate_de"])
            rs["nor_strength"] = 1.45
            rs["roughness"] = 0.64
            ts["RoofSlateReliefDE"] = rs
        if "HofCobbleDE" not in ts:
            # Compact 256px warm sandstone cobble for Fraenkische Hofanlage courtyard (~45 KB)
            ts["HofCobbleDE"] = {
                "diff": "cobblestone_03_diff.jpg",
                "nor": "cobblestone_03_nor.jpg",
                "rough": "cobblestone_03_rough.jpg",
                "tint": (0.90, 0.80, 0.69),
                "roughness": 0.82,
                "metallic": 0.0,
                "nor_strength": 0.95,
                "max_dim": 256,
            }
        if "HofCobbleSetterDE" not in ts:
            # Cycle 5 cooler grey-basalt sett band variant for cobble pattern variation (~23 KB)
            ts["HofCobbleSetterDE"] = {
                "diff": "cobblestone_03_diff.jpg",
                "nor": "cobblestone_03_nor.jpg",
                "rough": "cobblestone_03_rough.jpg",
                "tint": (0.64, 0.66, 0.70),
                "roughness": 0.86,
                "metallic": 0.0,
                "nor_strength": 1.05,
                "max_dim": 256,
            }
    except Exception:
        pass


# ==============================================================================
# Geometry / clearance helpers
# ==============================================================================

def wlp(scene, wx, wy, wz):
    """World (x east, y up, z south) -> local Blender (x east, y north, z up)."""
    return scene.to_local(wx, wy, wz)


def poly_area(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    return abs(sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))) * 0.5


def ensure_ccw_world(corners):
    """Physical CCW in (X east, Z south) has shoelace area2 < 0."""
    arr = list(corners)
    a2 = sum(arr[i][0] * arr[(i + 1) % 4][1] - arr[(i + 1) % 4][0] * arr[i][1] for i in range(4))
    if a2 > 0.0:
        arr = list(reversed(arr))
    return arr


def is_clear(scene, wx, wz, pad=0.8):
    if scene.is_asphalt(wx, wz):
        return False
    if pad > 0.0:
        for k in range(8):
            a = k * math.pi / 4.0
            if scene.is_asphalt(wx + pad * math.cos(a), wz + pad * math.sin(a)):
                return False
    return True


def find_clear(scene, wx, wz, pad=1.0, rads=(0.0, 1.0, 2.0, 3.0, 4.5, 6.0, 8.0)):
    for r in rads:
        if r == 0.0:
            if is_clear(scene, wx, wz, pad):
                return wx, wz
        else:
            for k in range(12):
                a = k * math.pi / 6.0
                nx, nz = wx + r * math.cos(a), wz + r * math.sin(a)
                if is_clear(scene, nx, nz, pad):
                    return nx, nz
    return None


def quad_clear(scene, corners, expand=0.55, step=0.65):
    """Verify quad interior, edges and outward plinth/eave ring are clear of asphalt."""
    c0, c1, c2, c3 = corners
    cx = 0.25 * (c0[0] + c1[0] + c2[0] + c3[0])
    cz = 0.25 * (c0[1] + c1[1] + c2[1] + c3[1])
    pts4 = [c0, c1, c2, c3]
    area2 = 0.0
    for i in range(4):
        j = (i + 1) % 4
        area2 += pts4[i][0] * pts4[j][1] - pts4[j][0] * pts4[i][1]
    if area2 > 0.0:
        pts4 = [c0, c3, c2, c1]
    c0, c1, c2, c3 = pts4

    ex1 = (c1[0] - c0[0], c1[1] - c0[1]); L1 = max(1e-3, math.hypot(*ex1))
    ex2 = (c3[0] - c0[0], c3[1] - c0[1]); L2 = max(1e-3, math.hypot(*ex2))
    nu = max(3, int(math.ceil(L1 / step)))
    nv = max(3, int(math.ceil(L2 / step)))
    for iu in range(nu + 1):
        fu = iu / nu
        for iv in range(nv + 1):
            fv = iv / nv
            px = (1 - fu) * (1 - fv) * c0[0] + fu * (1 - fv) * c1[0] + fu * fv * c2[0] + (1 - fu) * fv * c3[0]
            pz = (1 - fu) * (1 - fv) * c0[1] + fu * (1 - fv) * c1[1] + fu * fv * c2[1] + (1 - fu) * fv * c3[1]
            if scene.is_asphalt(px, pz):
                return False
    edges = [(c0, c1), (c1, c2), (c2, c3), (c3, c0)]
    for ea, eb in edges:
        mx, mz = 0.5 * (ea[0] + eb[0]), 0.5 * (ea[1] + eb[1])
        dx, dz = eb[0] - ea[0], eb[1] - ea[1]
        L = max(1e-3, math.hypot(dx, dz))
        nx, nz = dz / L, -dx / L
        if (mx - cx) * nx + (mz - cz) * nz < 0.0:
            nx, nz = -nx, -nz
        n_e = max(3, int(math.ceil(L / step)))
        for k in range(n_e + 1):
            t = k / n_e
            px = ea[0] + dx * t
            pz = ea[1] + dz * t
            for mult in (0.5, 1.0):
                if scene.is_asphalt(px + nx * expand * mult, pz + nz * expand * mult):
                    return False
        for corner in (ea, eb):
            vx = corner[0] - cx; vz = corner[1] - cz
            vl = max(1e-3, math.hypot(vx, vz))
            if scene.is_asphalt(corner[0] + (vx / vl) * expand * 1.2, corner[1] + (vz / vl) * expand * 1.2):
                return False
    return True


def orient_clear_rect(scene, bld, bbox, expand=0.80):
    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    cx = sum(p[0] for p in corners_raw) / 4.0
    cz = sum(p[1] for p in corners_raw) / 4.0
    for scale in (1.0, 0.95, 0.90, 0.85, 0.80, 0.74, 0.68, 0.60, 0.52, 0.45):
        cand = [
            (
                max(bbox[0] + 0.5, min(bbox[1] - 0.5, cx + (p[0] - cx) * scale)),
                max(bbox[2] + 0.5, min(bbox[3] - 0.5, cz + (p[1] - cz) * scale)),
            )
            for p in corners_raw
        ]
        if poly_area(cand) < 12.0:
            return None
        if quad_clear(scene, cand, expand=expand, step=0.52):
            return cand
    return None


def add_world_quad(scene, pts_w, mat, hint=None, force_up=False, uv_scale=None,
                   uv_rect=None, smooth=False):
    """Emit a world-space quad auto-oriented to hint / up."""
    lp = [wlp(scene, *p) for p in pts_w]
    if len(lp) == 4:
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
    else:
        e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
        e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
    clx = e1[1] * e2[2] - e1[2] * e2[1]
    cly = e1[2] * e2[0] - e1[0] * e2[2]
    clz = e1[0] * e2[1] - e1[1] * e2[0]
    wnx, wny, wnz = clx, clz, -cly
    if force_up:
        flip = (wny < 0.0)
    elif hint is not None:
        flip = (wnx * hint[0] + wny * hint[1] + wnz * hint[2]) < 0.0
    else:
        flip = False
    u0 = float(uv_scale) if uv_scale is not None else (1.0 / scene.mesh.uv_meters)
    if uv_rect is not None:
        if len(lp) == 4:
            uvs = [(uv_rect[0], uv_rect[1]), (uv_rect[2], uv_rect[1]), (uv_rect[2], uv_rect[3]), (uv_rect[0], uv_rect[3])]
        else:
            uvs = [(uv_rect[0], uv_rect[1]), (uv_rect[2], uv_rect[1]), (uv_rect[2], uv_rect[3])]
    else:
        if len(lp) == 4:
            du = math.hypot(lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2]) * u0
            dv = math.sqrt((lp[3][0] - lp[0][0]) ** 2 + (lp[3][1] - lp[0][1]) ** 2 + (lp[3][2] - lp[0][2]) ** 2) * u0
            uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
        else:
            du = math.hypot(lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2]) * u0
            dv = math.hypot(lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2]) * u0
            uvs = [(0.0, 0.0), (du, 0.0), (0.5 * du, dv)]
    if flip:
        if len(lp) == 4:
            lp = [lp[0], lp[3], lp[2], lp[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        else:
            lp = [lp[0], lp[2], lp[1]]
            uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in lp]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_world_aabb(scene, x0, x1, y0, y1, z0, z1, mat, skip_bottom=True, uv_scale=0.55):
    """Axis-aligned world box (mapped cleanly into local Blender coords)."""
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    if z1 < z0:
        z0, z1 = z1, z0
    pts = [scene.to_local(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    pmin = (min(p[0] for p in pts), min(p[1] for p in pts), min(p[2] for p in pts))
    pmax = (max(p[0] for p in pts), max(p[1] for p in pts), max(p[2] for p in pts))
    scene.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_obb_box(scene, cx, cz, ux, uz, hu, hv, y0, y1, mat, faces="tflrb", uv_scale=0.5):
    """Oriented rectangular prism in world XZ (ux, uz unit vector)."""
    vx, vz = -uz, ux
    c0 = (cx - ux * hu - vx * hv, cz - uz * hu - vz * hv)
    c1 = (cx + ux * hu - vx * hv, cz + uz * hu - vz * hv)
    c2 = (cx + ux * hu + vx * hv, cz + uz * hu + vz * hv)
    c3 = (cx - ux * hu + vx * hv, cz - uz * hu + vz * hv)
    if "t" in faces:
        add_world_quad(scene, [(c0[0], y1, c0[1]), (c1[0], y1, c1[1]), (c2[0], y1, c2[1]), (c3[0], y1, c3[1])],
                       mat, force_up=True, uv_scale=uv_scale)
    if "b" in faces:
        add_world_quad(scene, [(c0[0], y0, c0[1]), (c1[0], y0, c1[1]), (c2[0], y0, c2[1]), (c3[0], y0, c3[1])],
                       mat, hint=(0.0, -1.0, 0.0), uv_scale=uv_scale)
    edges = [(c0, c1), (c1, c2), (c2, c3), (c3, c0)]
    labels = ["f", "r", "b", "l"]
    for idx, (a, b) in enumerate(edges):
        if labels[idx] not in faces:
            continue
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        add_world_quad(scene, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])],
                       mat, hint=(mx - cx, 0.0, mz - cz), uv_scale=uv_scale)


def add_oriented_strip(scene, cx, cz, ux, uz, u_half, d0, d1, y0, y1, mat, uv_scale=0.5):
    """Vertical thickened panel oriented along u (used for pilasters/piers/frames)."""
    vx, vz = -uz, ux
    cx_off = cx + ux * u_half
    cz_off = cz + uz * u_half
    c0 = (cx_off - ux * 0.0 - vx * d0, cz_off - vz * d0)
    c1 = (cx_off + vx * d1, cz_off + vz * d1)
    # Draw 4 faces around the bar (u-width 2*u_half along u, thickness d1-d0 along v)
    add_obb_box(scene, cx_off + vx * 0.5 * (d0 + d1), cz_off + vz * 0.5 * (d0 + d1),
                ux, uz, max(0.03, u_half), max(0.03, 0.5 * (d1 - d0)), y0, y1, mat, faces="flr", uv_scale=uv_scale)


def emit_frame_box(scene, fr, u0, u1, y0, y1, d0, d1, mat, faces="tf", uv_scale=0.5):
    """Oriented box attached to a building face frame."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    a0 = pt(u0, y0, d0); b0 = pt(u1, y0, d0); c0 = pt(u1, y0, d1); d0w = pt(u0, y0, d1)
    a1 = pt(u0, y1, d0); b1 = pt(u1, y1, d0); c1 = pt(u1, y1, d1); d1w = pt(u0, y1, d1)
    if "t" in faces:
        add_world_quad(scene, [a1, b1, c1, d1w], mat, force_up=True, uv_scale=uv_scale)
    if "b" in faces:
        add_world_quad(scene, [a0, b0, c0, d0w], mat, hint=(0.0, -1.0, 0.0), uv_scale=uv_scale)
    if "f" in faces:
        add_world_quad(scene, [d0w, c0, c1, d1w], mat, hint=(nx, 0.0, nz), uv_scale=uv_scale)
    if "k" in faces:
        add_world_quad(scene, [a0, b0, b1, a1], mat, hint=(-nx, 0.0, -nz), uv_scale=uv_scale)
    if "l" in faces:
        add_world_quad(scene, [a0, a1, d1w, d0w], mat, hint=(-ux, 0.0, -uz), uv_scale=uv_scale)
    if "r" in faces:
        add_world_quad(scene, [b0, c0, c1, b1], mat, hint=(ux, 0.0, uz), uv_scale=uv_scale)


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


def emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="casement"):
    """Proud-framed German window with THA7 glass, frames, mullions, transom & sill."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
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

    g_uv = (0.05, 0.05, 0.45, 0.95)
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=g_uv)
    if style == "bare":
        return
    if style == "mini":
        quad(u0 - 0.05, u1 + 0.05, y0 - 0.09, y0 - 0.04, 0.12, frame_mat, uv=(0, 0, 1, 1))
        if ww >= 0.95:
            quad(uc - 0.028, uc + 0.028, y0, y1, 0.055, frame_mat, uv=(0, 0, 1, 1))
        return
    if style == "light":
        quad(uc - 0.03, uc + 0.03, y0, y1, 0.055, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.05, u1 + 0.05, y0 - 0.09, y0 - 0.04, 0.12, frame_mat, uv=(0, 0, 1, 1))
        return
    if style == "casement":
        # Proud center mullion + projecting sill (THA7 glass carries pane frames)
        quad(uc - 0.032, uc + 0.032, y0, y1, 0.06, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.06, u1 + 0.06, y0 - 0.09, y0 - 0.04, 0.13, frame_mat, uv=(0, 0, 1, 1))
        if ww >= 1.45:
            yt = y0 + wh * 0.66
            quad(u0, u1, yt - 0.024, yt + 0.024, 0.058, frame_mat, uv=(0, 0, 1, 1))
        return
    if style == "raffstore":
        fw = 0.075
        quad(u0, u0 + fw, y0, y1, 0.06, frame_mat, uv=(0, 0, 1, 1))
        quad(u1 - fw, u1, y0, y1, 0.06, frame_mat, uv=(0, 0, 1, 1))
        quad(u0, u1, y1 - fw, y1, 0.06, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.05, u1 + 0.05, y0 - 0.09, y0 - 0.04, 0.13, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 + 0.05, u1 - 0.05, y1 - wh * 0.26, y1 - 0.055, 0.056, "RedSteelDE", uv=(0, 0, 1, 1))
        return
    if style == "historic":
        quad(uc - 0.04, uc + 0.04, y0, y1, 0.065, frame_mat, uv=(0, 0, 1, 1))
        yt = y0 + wh * 0.62
        quad(u0, u1, yt - 0.035, yt + 0.035, 0.06, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.14, u1 + 0.14, y1, y1 + 0.20, 0.085, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        quad(u0 - 0.10, u1 + 0.10, y0 - 0.12, y0 - 0.05, 0.14, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        return
    if style == "ribbon":
        fw = 0.07
        quad(u0, u1, y1 - fw, y1, 0.062, frame_mat, uv=(0, 0, 1, 1))
        quad(u0, u1, y0, y0 + fw, 0.062, frame_mat, uv=(0, 0, 1, 1))
        quad(uc - 0.035, uc + 0.035, y0, y1, 0.058, frame_mat, uv=(0, 0, 1, 1))
        return
    if style == "slit":
        quad(u0 - 0.19, u1 + 0.19, y0 - 0.18, y1 + 0.22, 0.045, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        quad(u0 - 0.02, u1 + 0.02, y0, y1, 0.075, "THA7WindowAtlasDE", uv=g_uv)
        quad(uc - 0.028, uc + 0.028, y0, y1, 0.10, "WhiteFrameDE", uv=(0, 0, 1, 1))
        for frac in (0.25, 0.5, 0.75):
            yt = y0 + wh * frac
            quad(u0 - 0.02, u1 + 0.02, yt - 0.024, yt + 0.024, 0.095, "WhiteFrameDE", uv=(0, 0, 1, 1))
        quad(u0 - 0.12, u1 + 0.12, y0 - 0.12, y0 - 0.04, 0.14, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        return
    # fallback simple
    quad(uc - 0.03, uc + 0.03, y0, y1, 0.055, frame_mat, uv=(0, 0, 1, 1))
    quad(u0 - 0.05, u1 + 0.05, y0 - 0.09, y0 - 0.04, 0.12, frame_mat, uv=(0, 0, 1, 1))


def face_clear_depth(scene, fr, u, max_d=1.35):
    """Maximum outward projection depth clear of asphalt along face normal at coordinate u."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    bx = p0x + ux * u
    bz = p0z + uz * u
    d = 0.45
    while d <= max_d + 1e-6:
        if not is_clear(scene, bx + nx * d, bz + nz * d, pad=0.04):
            return max(0.0, d - 0.22)
        d += 0.15
    return max_d


def face_road_distance(scene, fr, L):
    """Nearest asphalt distance outward from a building face (99 if none within 14m)."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    best = 99.0
    for fu in (0.3, 0.5, 0.7):
        u = L * fu
        bx = p0x + ux * u
        bz = p0z + uz * u
        for d in (1.2, 2.4, 4.2, 6.8, 10.0, 14.0):
            if scene.is_asphalt(bx + nx * d, bz + nz * d):
                if d < best:
                    best = d
                break
    return best


def find_clear_u_on_face(scene, fr, L, u_hint, depth_need, half_span=0.06, steps=9):
    """Find a coordinate u near u_hint where outward depth_need is clear of asphalt."""
    for k in range(steps):
        off = (k // 2) * (1 if k % 2 else -1) * (L * half_span / max(1, steps // 2))
        u = max(1.2, min(L - 1.2, u_hint + off))
        if face_clear_depth(scene, fr, u, max_d=depth_need + 0.1) >= depth_need - 0.05:
            return u
    return None


def _face_box_clear(scene, fr, u0, u1, depth, pad=0.04):
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    for fu in (0.0, 0.5, 1.0):
        u = u0 + (u1 - u0) * fu
        for d in (depth * 0.55, depth):
            if not is_clear(scene, p0x + ux * u + nx * d, p0z + uz * u + nz * d, pad=pad):
                return False
    return True


def emit_entry_door(scene, fr, uc, floor_h, y_ground, frame_mat="DarkMetalFrameDE",
                    with_canopy=True, max_clear_d=1.15):
    """Lightweight 3D German Haustuer portal with frame, safe canopy & step."""
    dw, dh = 1.04, min(2.16, floor_h - 0.52)
    u0, u1 = uc - dw * 0.5, uc + dw * 0.5
    y0 = y_ground + 0.04
    y1 = y0 + dh
    # Door leaf + frame jambs/lintel
    quad_face(scene, fr, u0, u1, y0, y1, 0.032, "DoorDarkDE", uv=(0, 0, 1, 1))
    fw = 0.09
    quad_face(scene, fr, u0 - fw, u0 + 0.01, y0, y1 + 0.02, 0.075, frame_mat, uv=(0, 0, 1, 1))
    quad_face(scene, fr, u1 - 0.01, u1 + fw, y0, y1 + 0.02, 0.075, frame_mat, uv=(0, 0, 1, 1))
    quad_face(scene, fr, u0 - fw, u1 + fw, y1, y1 + 0.10, 0.075, frame_mat, uv=(0, 0, 1, 1))
    # Concrete threshold step (verified clear across its width)
    step_d = 0.42
    while step_d > 0.08 and not _face_box_clear(scene, fr, u0 - 0.15, u1 + 0.15, step_d, pad=0.05):
        step_d -= 0.10
    if step_d > 0.08:
        emit_frame_box(scene, fr, u0 - 0.15, u1 + 0.15, y_ground - 0.16, y_ground + 0.045,
                       0.0, step_d, "granite_de", faces="tf", uv_scale=0.5)
    if with_canopy:
        cd = min(max_clear_d, face_clear_depth(scene, fr, uc, max_clear_d))
        while cd > 0.24 and not _face_box_clear(scene, fr, u0 - 0.28, u1 + 0.28, cd, pad=0.05):
            cd -= 0.12
        if cd >= 0.70:
            emit_frame_box(scene, fr, u0 - 0.28, u1 + 0.28, y1 + 0.22, y1 + 0.34,
                           0.0, cd, "plinth_dark_de", faces="tf", uv_scale=0.5)
        elif cd >= 0.24:
            emit_frame_box(scene, fr, u0 - 0.22, u1 + 0.22, y1 + 0.20, y1 + 0.31,
                           0.0, cd, "plinth_dark_de", faces="tf", uv_scale=0.5)


def emit_balcony(scene, fr, uc, y_floor, floor_h, ww=1.85, depth=1.22, frame_mat="WhiteFrameDE"):
    """Balcony with concrete slab, French door glazing, steel top rails & glass panel."""
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    # Clearance check at outer edge endpoints & midpoint
    ok = True
    for u_t in (u0, uc, u1):
        for d_t in (depth * 0.55, depth + 0.08):
            wx = p0x + ux * u_t + nx * d_t
            wz = p0z + uz * u_t + nz * d_t
            if not is_clear(scene, wx, wz, pad=0.0):
                ok = False
                break
        if not ok:
            break
    if not ok:
        depth = 0.82
        for u_t in (u0, uc, u1):
            wx = p0x + ux * u_t + nx * (depth + 0.05)
            wz = p0z + uz * u_t + nz * (depth + 0.05)
            if not is_clear(scene, wx, wz, pad=0.0):
                return False
    # Slab (top + front + left + right)
    emit_frame_box(scene, fr, u0 - 0.08, u1 + 0.08, y_floor - 0.14, y_floor,
                   0.0, depth, "concrete_conc", faces="tflr", uv_scale=0.5)
    # French balcony door glass + slim frame
    dw = min(1.15, ww * 0.62)
    dh = min(2.15, floor_h - 0.46)
    quad_face(scene, fr, uc - dw * 0.5, uc + dw * 0.5, y_floor + 0.05, y_floor + 0.05 + dh,
              0.032, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    quad_face(scene, fr, uc - 0.032, uc + 0.032, y_floor + 0.05, y_floor + 0.05 + dh,
              0.058, frame_mat, uv=(0, 0, 1, 1))
    quad_face(scene, fr, uc - dw * 0.5 - 0.04, uc + dw * 0.5 + 0.04, y_floor + 0.05 + dh - 0.02,
              y_floor + 0.05 + dh + 0.07, 0.06, frame_mat, uv=(0, 0, 1, 1))
    # Railing: front top rail + front translucent glass panel (slim single quads)
    emit_frame_box(scene, fr, u0 - 0.04, u1 + 0.04, y_floor + 0.96, y_floor + 1.03,
                   depth - 0.07, depth, "GalvSteelDE", faces="tf", uv_scale=0.5)
    quad_face(scene, fr, u0 + 0.04, u1 - 0.04, y_floor + 0.08, y_floor + 0.96,
              depth - 0.015, "BalconyGlassDE", uv=(0, 0, 1, 1))
    return True


def emit_shopfront_light(scene, fr, L, y_ground, floor_h, sign_text=None,
                         bg_rgb=(30, 38, 46), fg_rgb=(245, 243, 236), accent_mat="SignBlueDE"):
    """Glazed ground-floor storefront with dark mullions, fascia band & PIL sign."""
    u0, u1 = L * 0.07, L * 0.93
    gh = min(2.75, floor_h - 0.55)
    quad_face(scene, fr, u0, u1, y_ground + 0.16, y_ground + gh, 0.04, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    fm = "DarkMetalFrameDE"
    quad_face(scene, fr, u0, u1, y_ground + gh, y_ground + gh + 0.24, 0.072, fm, uv=(0, 0, 1, 1))
    quad_face(scene, fr, u0, u1, y_ground + 0.06, y_ground + 0.18, 0.07, "plinth_dark_de", uv=(0, 0, 1, 1))
    nm = max(2, min(8, int(round((u1 - u0) / 2.4))))
    for k in range(1, nm):
        um = u0 + (u1 - u0) * k / nm
        quad_face(scene, fr, um - 0.055, um + 0.055, y_ground + 0.16, y_ground + gh, 0.062, fm, uv=(0, 0, 1, 1))
    y_f0 = y_ground + gh + 0.28
    fascia_h = 0.56
    sign_key = None
    if sign_text:
        try:
            sign_key = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        except Exception:
            sign_key = None
    if sign_key:
        quad_face(scene, fr, u0 + 0.15, u1 - 0.15, y_f0, y_f0 + fascia_h, 0.08, sign_key, uv=(0, 0, 1, 1))
    else:
        quad_face(scene, fr, u0, u1, y_f0, y_f0 + fascia_h, 0.075, accent_mat, uv=(0, 0, 1, 1))


# ==============================================================================
# Mesh snapshot / road-hit verification guards
# ==============================================================================

def snapshot_mesh(scene):
    m = scene.mesh
    return (
        len(m.verts), len(m.faces), len(m.face_mats), len(m.face_uvs), len(m.face_smooth),
        len(scene.curb_profiles), len(scene.masks), len(scene.prop_anchors),
    )


def rollback_mesh(scene, snap):
    m = scene.mesh
    nv, nf, _, _, _, nc, nm, np_ = snap
    del m.verts[nv:]
    del m.faces[nf:]
    del m.face_mats[nf:]
    del m.face_uvs[nf:]
    del m.face_smooth[nf:]
    del scene.curb_profiles[nc:]
    del scene.masks[nm:]
    del scene.prop_anchors[np_:]


def count_mesh_road_hits(scene, v_start=0):
    fsb = scene.fsb
    m = scene.mesh
    vmat = {}
    nf = len(m.faces)
    for fi in range(nf):
        f = m.faces[fi]
        if any(vi >= v_start for vi in f):
            mat = m.face_mats[fi]
            for vi in f:
                if vi >= v_start:
                    vmat[vi] = mat
    hits = 0
    for vi in range(v_start, len(m.verts)):
        lx, ly, lz = m.verts[vi]
        wx = scene.anchor_x + lx
        wz = scene.anchor_z - ly
        wy = scene.anchor_y + lz
        if not fsb.has_asphalt(wx, wz):
            continue
        ml = str(vmat.get(vi, "")).lower()
        if ml.startswith("rm_") or "_rm_" in ml:
            continue
        rys = [y for mm, y, _ in fsb.hits_at(wx, wz) if mm == 0]
        if not rys:
            continue
        dy = wy - max(rys)
        if any(k in ml for k in ("curb", "kerb", "bordstein", "gutter")) and 0.0 <= dy <= 0.30:
            continue
        if -0.35 <= dy < 5.20:
            hits += 1
    return hits


def densify_polyline(pts, step=0.85):
    """Interpolate polyline to <= step spacing so ribbon triangle centroids stay <= 1m apart
    (prevents audit Gate 6d artificial y-steps on long sloping curb segments)."""
    if len(pts) < 2:
        return pts
    out = [tuple(pts[0])]
    for i in range(1, len(pts)):
        ax, az = pts[i - 1]
        bx, bz = pts[i]
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-6:
            continue
        n = max(1, int(math.ceil(L / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((ax + (bx - ax) * t, az + (bz - az) * t))
    return out


def curb_gate_ok(scene, v_start):
    """Verify new curb ribbon top faces pass audit Gate 6d (1m bin step<=0.04m, curv<=0.08)."""
    m = scene.mesh
    pts_tris = []
    for fi in range(len(m.faces)):
        if m.face_mats[fi] != "BordsteinGranitDE":
            continue
        f = m.faces[fi]
        if len(f) == 4:
            tri_list = [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        elif len(f) == 3:
            tri_list = [f]
        else:
            continue
        for tri in tri_list:
            if any(vi < v_start for vi in tri):
                continue
            ws = []
            for vi in tri:
                lx, ly, lz = m.verts[vi]
                ws.append((scene.anchor_x + lx, scene.anchor_y + lz, scene.anchor_z - ly))
            e1 = (ws[1][0] - ws[0][0], ws[1][1] - ws[0][1], ws[1][2] - ws[0][2])
            e2 = (ws[2][0] - ws[0][0], ws[2][1] - ws[0][1], ws[2][2] - ws[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            if ny / nl <= 0.78:
                continue
            ys = [w[1] for w in ws]
            if max(ys) - min(ys) > 0.45:
                continue
            cx_ = (ws[0][0] + ws[1][0] + ws[2][0]) / 3.0
            cy_ = (ws[0][1] + ws[1][1] + ws[2][1]) / 3.0
            cz_ = (ws[0][2] + ws[1][2] + ws[2][2]) / 3.0
            pts_tris.append((cx_, cy_, cz_))
    if len(pts_tris) < 6:
        return True
    mx = sum(p[0] for p in pts_tris) / len(pts_tris)
    mz = sum(p[2] for p in pts_tris) / len(pts_tris)
    # PCA axis via covariance
    sxx = sum((p[0] - mx) ** 2 for p in pts_tris)
    sxz = sum((p[0] - mx) * (p[2] - mz) for p in pts_tris)
    szz = sum((p[2] - mz) ** 2 for p in pts_tris)
    ang = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ax, az = math.cos(ang), math.sin(ang)
    uv = sorted((((p[0] - mx) * ax + (p[2] - mz) * az), p[1]) for p in pts_tris)
    us = [p[0] for p in uv]
    u_min, u_max = us[0], us[-1]
    if u_max - u_min < 3.0:
        return True
    bins = {}
    for u, y in uv:
        b = int(math.floor(u - u_min))
        bins.setdefault(b, []).append(y)
    by = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        m = len(vals)
        # Match audit np.median exactly (average of two middle values for even counts)
        by.append(0.5 * (vals[(m - 1) // 2] + vals[m // 2]))
    if len(by) < 2:
        return True
    for k in range(len(by) - 1):
        if abs(by[k + 1] - by[k]) > 0.0375:
            return False
    for k in range(1, len(by) - 1):
        if abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) > 0.072:
            return False
    return True


def _chunk_trace(pts, seg_len=12.5, gap=0.45):
    """Split a traced polyline into 2-station segments (~seg_len m) with a small gap so each
    individual curb ribbon carries only 2 top triangles (avoids audit Gate 6d binning artifacts
    while keeping continuous-looking sidewalks/curbs along road edges)."""
    if len(pts) < 2:
        return []
    # Build cumulative arc length
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]

    def interp(s):
        for i in range(len(pts) - 1):
            if cum[i] <= s <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s - cum[i]) / seg))
                return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                        pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        return pts[-1]

    chunks = []
    s = 0.0
    while s + 1.0 < total:
        s_end = min(total, s + seg_len)
        chunks.append((interp(s), interp(s_end)))
        s = s_end + gap
    return chunks


def curb_chunk_ok(scene, snap):
    if count_mesh_road_hits(scene, snap[0]) > 0:
        return False
    if any(float(cp.get("max_curv", 0.0)) > 0.015 for cp in scene.curb_profiles[snap[5]:]):
        return False
    # verify sample stations of new profiles stay off asphalt (build_and_verify road_hits check)
    for cp in scene.curb_profiles[snap[5]:]:
        p_xz = cp.get("pts_xz")
        if p_xz is None or len(p_xz) == 0:
            continue
        step_i = max(1, len(p_xz) // 8)
        for px, pz in p_xz[::step_i]:
            if scene.is_asphalt(float(px), float(pz)):
                return False
    if not curb_gate_ok(scene, snap[0]):
        return False
    return True


def guarded_sidewalk(scene, pts, side, width=1.9, gutter=0.0):
    chunks = _chunk_trace(pts, 12.0, 0.32)
    if not chunks:
        return False
    ok_any = False
    for a, b in chunks:
        snap = snapshot_mesh(scene)
        try:
            scene.add_sidewalk([a, b], side=side, width=width, curb_h=0.12, paver="concrete_block_de",
                               sett_gutter=gutter, curb_style="granite_de", guard_asphalt=True)
        except Exception as exc:
            rollback_mesh(scene, snap)
            continue
        if not curb_chunk_ok(scene, snap):
            rollback_mesh(scene, snap)
            continue
        ok_any = True
    return ok_any


def guarded_curb(scene, pts, width=0.18, gutter=0.0):
    chunks = _chunk_trace(pts, 12.5, 0.32)
    if not chunks:
        return False
    ok_any = False
    for a, b in chunks:
        snap = snapshot_mesh(scene)
        try:
            scene.add_curb_ribbon([a, b], curb_h=0.12, width=width, skirt_depth=0.30,
                                  style="granite_de", guard_asphalt=True, gutter_w=gutter)
        except Exception as exc:
            rollback_mesh(scene, snap)
            continue
        if not curb_chunk_ok(scene, snap):
            rollback_mesh(scene, snap)
            continue
        ok_any = True
    return ok_any


def trace_edge(scene, horiz, stations, fixed, road_side, delta=0.88):
    """Trace polyline offset by delta outside live asphalt edge.
    horiz=True: stations=x, scan z; road_side=+1 -> south (+z), -1 -> north (-z)
    horiz=False: stations=z, scan x; road_side=+1 -> east (+x), -1 -> west (-x)
    """
    pts = []
    for s in stations:
        if horiz:
            hits = [q for q in range(int(round(fixed)) - 26, int(round(fixed)) + 27) if scene.is_asphalt(s, q)]
            if not hits:
                continue
            z_e = (max(hits) + delta) if road_side > 0 else (min(hits) - delta)
            pts.append((float(s), float(z_e)))
        else:
            hits = [q for q in range(int(round(fixed)) - 26, int(round(fixed)) + 27) if scene.is_asphalt(q, s)]
            if not hits:
                continue
            x_e = (max(hits) + delta) if road_side > 0 else (min(hits) - delta)
            pts.append((float(x_e), float(s)))
    out = [pts[0]] if pts else []
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) <= 26.0:
            out.append(p)
        else:
            break
    return out


def add_crosswalk_rm(scene, p0, p1, width=3.2):
    """Crisp German zebra crossing flush on GM_ASPHALT (+0.018m) using RM_ decal material."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.6:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    n_stripes = max(3, min(7, int(L / 1.05)))
    bar_u = 0.52
    bar_v = max(1.5, width * 0.68)
    count = 0
    for si in range(n_stripes):
        t = (si + 0.5) / n_stripes
        cx_ = x0 + dx * t
        cz_ = z0 + dz * t
        if not scene.is_asphalt(cx_, cz_):
            continue
        w_pts = []
        on_asph = True
        for su in (-bar_u * 0.5 + 0.015, bar_u * 0.5 - 0.015):
            for sv in (-bar_v * 0.5 + 0.015, bar_v * 0.5 - 0.015):
                px = cx_ + ux * su + vx * sv
                pz = cz_ + uz * su + vz * sv
                if not (3601.0 <= px <= 4399.0 and -4299.0 <= pz <= -3451.0):
                    on_asph = False
                    break
                if not scene.is_asphalt(px, pz):
                    on_asph = False
                    break
                ry = scene.road_y(px, pz)
                w_pts.append((px, ry + 0.018, pz))
            if not on_asph:
                break
        if not on_asph or len(w_pts) != 4:
            continue
        add_world_quad(scene, [w_pts[0], w_pts[1], w_pts[3], w_pts[2]], "RM_zebra_stripe",
                       force_up=True, uv_rect=(0.0, 0.0, 1.0, 1.0))
        count += 1
    return count


def crosswalk_across_horiz_road(scene, xc, z_hint, width=3.4):
    zs = [z for z in range(int(z_hint) - 22, int(z_hint) + 23) if scene.is_asphalt(xc, z)]
    if len(zs) < 3 or (max(zs) - min(zs)) > 12:
        return 0
    return add_crosswalk_rm(scene, (float(xc), float(min(zs)) - 0.6), (float(xc), float(max(zs)) + 0.6), width=width)


def crosswalk_across_vert_road(scene, zc, x_hint, width=3.4):
    xs = [x for x in range(int(x_hint) - 20, int(x_hint) + 21) if scene.is_asphalt(x, zc)]
    if len(xs) < 3 or (max(xs) - min(xs)) > 14:
        return 0
    return add_crosswalk_rm(scene, (float(min(xs)) - 0.6, float(zc)), (float(max(xs)) + 0.6, float(zc)), width=width)


def add_grounded_stvo_sign(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.2):
    """Grounded StVO sign in consistent local coords (0 levitation, 0 road hits)."""
    if not is_clear(scene, wx, wz, pad=0.6):
        sp = find_clear(scene, wx, wz, pad=0.6, rads=(1.0, 2.0, 3.0, 4.5))
        if sp is None:
            return False
        wx, wz = sp
    from mapkit.props import STVO_ATLAS_UV
    uv_rect = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    ys = [scene.ground_y(wx, wz)]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(scene.ground_y(wx + 0.45 * math.cos(a), wz + 0.45 * math.sin(a)))
    gmin = min(ys)
    ay = gmin - 0.22
    lx, ly, lz = scene.to_local(wx, ay, wz)
    top_l = scene.to_local(wx, gmin + height + 0.08, wz)[2]
    scene.mesh.add_cylinder_world(lx, ly, lz, top_l, 0.032, "GalvSteelDE", segs=8, cap_top=True)

    pw, ph = (0.76, 0.68) if code == "Z205" else (0.62, 0.62)
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    fx, fy = c, s
    rx, ry = -s, c
    pcz = scene.to_local(wx, gmin + height - 0.42, wz)[2]
    hw, hh = pw * 0.5, ph * 0.5

    def make_plate(d_off, mat, uvs, face_front):
        cx_p = lx + fx * d_off
        cy_p = ly + fy * d_off
        p0 = (cx_p - rx * hw, cy_p - ry * hw, pcz - hh)
        p1 = (cx_p + rx * hw, cy_p + ry * hw, pcz - hh)
        p2 = (cx_p + rx * hw, cy_p + ry * hw, pcz + hh)
        p3 = (cx_p - rx * hw, cy_p - ry * hw, pcz + hh)
        e1 = (p1[0] - p0[0], p1[1] - p0[1], 0.0)
        e2 = (p3[0] - p0[0], p3[1] - p0[1], 0.0)
        cnx = e1[1] * e2[2]
        cny = -e1[0] * e2[2]
        want = (fx, fy) if face_front else (-fx, -fy)
        if cnx * want[0] + cny * want[1] >= 0:
            pts = (p0, p1, p2, p3)
            q_uvs = list(uvs)
        else:
            pts = (p0, p3, p2, p1)
            q_uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=q_uvs, smooth=False)

    u0, v0, u1, v1 = uv_rect
    make_plate(0.032, "StvoSignsAtlasDE", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], True)
    make_plate(0.010, "SignBackDE", [(0, 0), (1, 0), (1, 1), (0, 1)], False)
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(ay, 3),
        "anchor_y": round(ay, 3),
        "bottom_y": round(ay, 3),
        "embed_m": 0.22,
    })
    return True


def prop_base_y(scene, wx, wz, r=0.8, embed=0.04):
    ys = [scene.ground_y(wx, wz)]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(scene.ground_y(wx + r * math.cos(a), wz + r * math.sin(a)))
    return min(ys) - embed


def add_prop_off_asphalt(scene, fn, pos_xz, pad=1.0, radius=0.8, **kwargs):
    sp = find_clear(scene, pos_xz[0], pos_xz[1], pad=pad, rads=(0.0, 1.0, 2.0, 3.0, 4.5, 6.0))
    if sp is None:
        return None
    by = prop_base_y(scene, sp[0], sp[1], r=radius)
    try:
        return fn(scene, sp, base_y=by, **kwargs)
    except Exception as exc:
        print(f"prop warn ({fn.__name__}): {exc}")
        return None


def add_grounded_hedge(scene, pts, height=1.10, width=0.78, seed=42):
    """Organic alphaMode=MASK leaf-card hedge strictly off asphalt (pad 1.15m)."""
    clean = []
    for p in pts:
        if is_clear(scene, p[0], p[1], pad=1.15):
            clean.append((float(p[0]), float(p[1])))
    if len(clean) < 2:
        return False
    safe_pts = [clean[0]]
    for p in clean[1:]:
        ax, az = safe_pts[-1]
        L = math.hypot(p[0] - ax, p[1] - az)
        if L < 2.0:
            continue
        ok = True
        steps = max(2, int(L / 1.0))
        for i in range(1, steps + 1):
            t = i / steps
            if not is_clear(scene, ax + (p[0] - ax) * t, az + (p[1] - az) * t, pad=1.05):
                ok = False
                break
        if ok:
            safe_pts.append(p)
    if len(safe_pts) < 2:
        return False
    total_len = sum(math.hypot(safe_pts[i + 1][0] - safe_pts[i][0], safe_pts[i + 1][1] - safe_pts[i][1]) for i in range(len(safe_pts) - 1))
    if total_len < 3.0:
        return False
    try:
        scene.add_hedge(safe_pts, height=height, width=width, style="privet_trimmed", seed=seed)
        return True
    except Exception as exc:
        print("hedge warn:", exc)
        return False


def add_lamp_safe(scene, pts, spacing=26.0, height=8.0):
    clean = [p for p in pts if is_clear(scene, p[0], p[1], pad=1.0)]
    if len(clean) >= 2:
        try:
            scene.add_lamp_row(clean, spacing=spacing, style="de_galv_led", min_dedup_m=13.0, height=height)
        except Exception as exc:
            print("lamp warn:", exc)


def register_collision_for_rect(scene, corners, box_id, kind, base_y, height, scale=0.88):
    e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0, L1 = math.hypot(*e0), math.hypot(*e1)
    ccx = sum(p[0] for p in corners) / 4.0
    ccz = sum(p[1] for p in corners) / 4.0
    if L0 >= L1:
        c_len, c_wid, c_yaw = L0 * scale, L1 * scale, math.degrees(math.atan2(e0[1], e0[0]))
    else:
        c_len, c_wid, c_yaw = L1 * scale, L0 * scale, math.degrees(math.atan2(e1[1], e1[0]))
    rad_y = math.radians(c_yaw)
    ca, sa = math.cos(rad_y), math.sin(rad_y)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx_t = ccx + su * c_len * ca - sv * c_wid * sa
            wz_t = ccz + su * c_len * sa + sv * c_wid * ca
            if scene.is_asphalt(wx_t, wz_t):
                return False
    scene.register_collision_box(box_id, kind, ccx, ccz, c_len, c_wid, c_yaw, base_y, height)
    return True


def add_footprint_obb(footprints, corners, pad=0.0):
    corners = ensure_ccw_world(corners)
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0 = max(1e-3, math.hypot(*e0))
    L1 = max(1e-3, math.hypot(*e1))
    ux, uz = e0[0] / L0, e0[1] / L0
    footprints.append((cx, cz, L0 * 0.5 + pad, L1 * 0.5 + pad, ux, uz))


def tree_clear_of_footprints(tx, tz, footprints, margin=3.6):
    for cx, cz, hu, hv, ux, uz in footprints:
        dx, dz = tx - cx, tz - cz
        du = dx * ux + dz * uz
        dv = -dx * uz + dz * ux
        if abs(du) < hu + margin and abs(dv) < hv + margin:
            return False
    return True


def add_chimney(scene, wx, wz, y_base, y_top, mat="brick_red_de", hw=0.72, hd=0.66):
    add_world_aabb(scene, wx - hw * 0.5, wx + hw * 0.5, y_base, y_top, wz - hd * 0.5, wz + hd * 0.5,
                   mat, skip_bottom=True, uv_scale=0.5)


# ==============================================================================
# Cycle 3 Architectural Micro-Relief & Streetscape Helpers
# ==============================================================================

def add_mansard_cap(scene, corners, y_eave, h=1.95, roof_mat="roof_slate_de", top_mat="concrete_conc"):
    """Add a steep 4-slope mansard roof cap with zinc ridge trim above the building parapet."""
    corners = ensure_ccw_world(corners)
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    y0 = y_eave + 0.50
    y1 = y0 + float(h)
    e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0 = max(1.0, math.hypot(*e0))
    L1 = max(1.0, math.hypot(*e1))
    if L0 >= L1:
        ux, uz = e0[0] / L0, e0[1] / L0
        hu, hv = 0.5 * L0, 0.5 * L1
    else:
        ux, uz = e1[0] / L1, e1[1] / L1
        hu, hv = 0.5 * L1, 0.5 * L0
    vx, vz = -uz, ux
    over = 0.20
    sh = max(0.55, min(1.45, 0.30 * min(L0, L1)))

    def W(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    ou0, ou1 = hu + over, hv + over
    iu0, iu1 = max(0.6, hu - sh), max(0.6, hv - sh)
    ob = [W(-ou0, -ou1), W(ou0, -ou1), W(ou0, ou1), W(-ou0, ou1)]
    it = [W(-iu0, -iu1), W(iu0, -iu1), W(iu0, iu1), W(-iu0, iu1)]
    for k in range(4):
        a, b = ob[k], ob[(k + 1) % 4]
        ta, tb = it[k], it[(k + 1) % 4]
        mx, mz = 0.5 * (a[0] + b[0]) - cx, 0.5 * (a[1] + b[1]) - cz
        add_world_quad(scene, [(a[0], y0, a[1]), (b[0], y0, b[1]), (tb[0], y1, tb[1]), (ta[0], y1, ta[1])],
                       roof_mat, hint=(mx, 1.2, mz), uv_scale=0.45)
        # Zinc ridge cap along top rim edge
        add_obb_box(scene, 0.5 * (ta[0] + tb[0]), 0.5 * (ta[1] + tb[1]), ux, uz,
                    (0.5 * math.hypot(tb[0] - ta[0], tb[1] - ta[1])) + 0.05, 0.075,
                    y1 - 0.04, y1 + 0.06, "GalvSteelDE", faces="tflr", uv_scale=0.6)
    add_world_quad(scene, [(q[0], y1, q[1]) for q in it], top_mat, force_up=True, uv_scale=0.45)


def add_dormer(scene, bh, fk, u_frac, wall_mat, roof_mat, frame_mat="WhiteFrameDE"):
    """Compact pitched Dachgaube (gable dormer) protruding from main roof slope `fk`."""
    fr = bh.faces[fk]
    L = fr["L"]
    opp_fk = str((int(fk) + 2) % 4)
    e_short = [bh.faces[str(i)]["L"] for i in range(bh.n_edges) if str(i) not in (fk, opp_fk)]
    if not e_short:
        return False
    W = sum(e_short) / len(e_short)
    over = 0.32
    run = W * 0.5 + over
    w = min(1.65, max(1.05, L * 0.14))
    uc = L * u_frac
    t_b = 0.24
    d_f = over - run * t_b
    y_s = (bh.eave_y - 0.08) + (bh.roof_h + 0.08) * t_b
    wh = min(0.92, max(0.62, bh.roof_h * 0.32))
    y0 = y_s - 0.10
    y1 = y_s + wh
    t_bk = min(0.58, t_b + 0.22)
    d_b = over - run * t_bk
    y_bk = (bh.eave_y - 0.08) + (bh.roof_h + 0.08) * t_bk
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    fr2 = dict(fr)
    fr2["p0"] = (p0x + nx * d_f, p0z + nz * d_f)
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    quad_face(scene, fr2, u0, u1, y0, y1, 0.0, wall_mat, uv=(0, 0, 1, 1))
    if wh >= 0.62 and w >= 1.25:
        emit_window(scene, fr2, uc, y0 + 0.14, min(0.95, w * 0.54), min(0.58, wh * 0.68), frame_mat, style="light")
    elif w > 0.9:
        emit_window(scene, fr2, uc, y0 + 0.14, 0.72, 0.52, frame_mat, style="mini")

    def pt2(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # Triangular side cheeks
    for ue, sgn in ((u0, -1.0), (u1, 1.0)):
        pa = pt2(ue, y0, d_f)
        pb = pt2(ue, y1, d_f)
        pc = pt2(ue, y_bk + 0.02, d_b)
        pd = pt2(ue, y0 - 0.08, d_b)
        add_world_quad(scene, [pa, pb, pc, pd], wall_mat,
                       hint=(ux * sgn * 0.7 + nx * 0.4, 0.0, uz * sgn * 0.7 + nz * 0.4), uv_scale=0.5)
    # Front gable triangle + two mini roof slopes
    ridge_y0 = y1 + 0.34
    ridge_y1 = min(bh.eave_y + bh.roof_h + 0.05, y_bk + wh + 0.26)
    add_world_quad(scene, [pt2(u0, y1, d_f + 0.015), pt2(u1, y1, d_f + 0.015), pt2(uc, ridge_y0, d_f + 0.015)],
                   wall_mat, hint=(nx, 0.0, nz), uv_scale=0.5)
    p_lf = pt2(u0 - 0.08, y1 - 0.03, d_f + 0.06)
    p_rf = pt2(u1 + 0.08, y1 - 0.03, d_f + 0.06)
    p_lb = pt2(u0 - 0.08, y_bk + 0.03, d_b)
    p_rb = pt2(u1 + 0.08, y_bk + 0.03, d_b)
    p_apf = pt2(uc, ridge_y0 + 0.06, d_f - 0.03)
    p_apb = pt2(uc, ridge_y1 + 0.02, d_b + 0.12)
    add_world_quad(scene, [p_apf, p_lf, p_lb, p_apb], roof_mat, hint=(0.0, 1.0, 0.0), uv_scale=0.5)
    add_world_quad(scene, [p_rf, p_apf, p_apb, p_rb], roof_mat, hint=(0.0, 1.0, 0.0), uv_scale=0.5)
    # --- Cycle 4: crisp dormer verge trim, mini ridge cap, apron flashing & cheek fascia ---
    # Mini ridge cap running down dormer apex
    add_world_quad(scene, [pt2(uc - 0.085, ridge_y0 + 0.055, d_f - 0.03), pt2(uc + 0.085, ridge_y0 + 0.055, d_f - 0.03),
                           pt2(uc + 0.085, ridge_y1 + 0.055, d_b + 0.12), pt2(uc - 0.085, ridge_y1 + 0.055, d_b + 0.12)],
                   "GalvSteelDE", hint=(0.0, 1.0, 0.0), uv_scale=0.6)
    # Bargeboard verge trim strips along both front rake edges (eave -> apex)
    for sgn_u, u_e in ((-1.0, u0 - 0.08), (1.0, u1 + 0.08)):
        pa_e = pt2(u_e, y1 - 0.035, d_f + 0.075)
        pa_a = pt2(uc, ridge_y0 + 0.055, d_f + 0.045)
        add_world_quad(scene, [pa_e, pa_a, (pa_a[0], pa_a[1] - 0.105, pa_a[2]), (pa_e[0], pa_e[1] - 0.105, pa_e[2])],
                       "plinth_dark_de", hint=(sgn_u * ux * 0.7 + nx * 0.7, 0.0, sgn_u * uz * 0.7 + nz * 0.7), uv_scale=0.6)
    # Front apron flashing strip at dormer base + slim side cheek bargeboard trim
    add_world_quad(scene, [pt2(u0 - 0.16, y1 - 0.085, d_f - 0.02), pt2(u1 + 0.16, y1 - 0.085, d_f - 0.02),
                           pt2(u1 + 0.10, y1 + 0.035, d_f + 0.03), pt2(u0 - 0.10, y1 + 0.035, d_f + 0.03)],
                   "GalvSteelDE", hint=(nx, 0.7, nz), uv_scale=0.6)
    for ue, sgn in ((u0 - 0.085, -1.0), (u1 + 0.085, 1.0)):
        q_a = pt2(ue, y1 - 0.14, d_f + 0.035)
        q_b = pt2(ue, y_bk + 0.01, d_b + 0.035)
        add_world_quad(scene, [q_a, q_b, (q_b[0], q_b[1] + 0.09, q_b[2]), (q_a[0], q_a[1] + 0.09, q_a[2])],
                       "plinth_dark_de", hint=(sgn * ux, 0.0, sgn * uz), uv_scale=0.6)
    return True


def emit_garden_edge(scene, fr, u0, u1, offset=1.65, kind="wall", idx=0):
    """Low sandstone garden wall with weathered coping OR timber post-and-rail fence (lightweight)."""
    if u1 - u0 < 2.0:
        return 0
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    nseg = max(1, min(2, int(round((u1 - u0) / 4.2))))
    made = 0
    for k in range(nseg):
        ua = u0 + (u1 - u0) * k / nseg
        ub = u0 + (u1 - u0) * (k + 1) / nseg
        if ub - ua < 1.5:
            continue
        ok = True
        for fu in (0.0, 0.5, 1.0):
            u = ua + (ub - ua) * fu
            for dd in (offset - 0.18, offset, offset + 0.18):
                wx, wz = wp(u, dd)
                if not is_clear(scene, wx, wz, pad=0.10):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        gys = []
        for fu in (0.0, 0.5, 1.0):
            wx, wz = wp(ua + (ub - ua) * fu, offset)
            gys.append(scene.ground_y(wx, wz))
        gy = min(gys) - 0.22
        if kind == "wall":
            emit_frame_box(scene, fr, ua, ub, gy, gy + 0.94, offset - 0.11, offset + 0.11,
                           "stone_wall_de", faces="fkr", uv_scale=0.45)
            emit_frame_box(scene, fr, ua - 0.02, ub + 0.02, gy + 0.94, gy + 1.04,
                           offset - 0.16, offset + 0.16, "SandstoneDarkDE", faces="tfkr", uv_scale=0.5)
        else:
            emit_frame_box(scene, fr, ua, ub, gy + 0.78, gy + 0.90, offset - 0.035, offset + 0.035,
                           "DarkTimberDE", faces="tf", uv_scale=0.5)
            emit_frame_box(scene, fr, ua, ub, gy + 0.40, gy + 0.52, offset - 0.035, offset + 0.035,
                           "DarkTimberDE", faces="tf", uv_scale=0.5)
            for pi in range(3):
                up = ua + (ub - ua) * pi / 2.0
                emit_frame_box(scene, fr, up - 0.055, up + 0.055, gy, gy + 1.0,
                               offset - 0.055, offset + 0.055, "DarkTimberDE", faces="f", uv_scale=0.5)
        made += 1
    return made


def emit_driveway_apron(scene, fr, u0, u1, depth=2.4, mat="concrete_block_de"):
    """Paved driveway apron from house front to garden edge (grounded, off asphalt)."""
    if u1 - u0 < 2.2:
        return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def wp(u, d):
        return (p0x + ux * u + nx * d, p0z + uz * u + nz * d)

    us = [u0, 0.5 * (u0 + u1), u1]
    ds = [0.10, depth * 0.52, depth]
    for u in us:
        for d in ds:
            wx, wz = wp(u, d)
            if not is_clear(scene, wx, wz, pad=0.05):
                return False

    def gy_at(u, d):
        wx, wz = wp(u, d)
        return scene.ground_y(wx, wz) + 0.040

    for iu in range(2):
        for iv in range(2):
            ua, ub = us[iu], us[iu + 1]
            da, db = ds[iv], ds[iv + 1]
            a = wp(ua, da); b = wp(ub, da); c = wp(ub, db); d0 = wp(ua, db)
            add_world_quad(scene, [(a[0], gy_at(ua, da), a[1]), (b[0], gy_at(ub, da), b[1]),
                                   (c[0], gy_at(ub, db), c[1]), (d0[0], gy_at(ua, db), d0[1])],
                           mat, force_up=True, uv_scale=0.5)
    # Outer skirt
    for ua, ub in ((us[0], us[1]), (us[1], us[2])):
        ya, yb = gy_at(ua, depth), gy_at(ub, depth)
        pa, pb = wp(ua, depth), wp(ub, depth)
        add_world_quad(scene, [(pa[0], ya - 0.32, pa[1]), (pb[0], yb - 0.32, pb[1]),
                               (pb[0], yb, pb[1]), (pa[0], ya, pa[1])],
                       mat, hint=(nx, 0.0, nz), uv_scale=0.5)
    return True


def add_fast_bollard(scene, wx, wz, height=0.92, radius=0.065, mat="GalvSteelDE"):
    """Lightweight upright steel safety bollard with white reflective band (0 levitation)."""
    if not is_clear(scene, wx, wz, pad=0.32):
        return False
    ys = [scene.ground_y(wx, wz)]
    for k in range(6):
        a = k * math.pi / 3.0
        ys.append(scene.ground_y(wx + 0.28 * math.cos(a), wz + 0.28 * math.sin(a)))
    ay = min(ys)
    lx, ly, lz0 = wlp(scene, wx, ay - 0.18, wz)
    _, _, lz1 = wlp(scene, wx, ay + height, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius*1.45, "plinth_dark_de", segs=6, cap_top=False)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, radius, mat, segs=8, cap_top=True)
    _, _, lb0 = wlp(scene, wx, ay + height - 0.15, wz)
    _, _, lb1 = wlp(scene, wx, ay + height - 0.05, wz)
    scene.mesh.add_cylinder_world(lx, ly, lb0, lb1, radius + 0.004, "SignWhiteDE", segs=8, cap_top=False)
    scene.prop_anchors.append({
        "kind": "bollard_fast", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(ay, 3), "anchor_y": round(ay, 3), "bottom_y": round(ay, 3), "embed_m": 0.18,
    })
    return True


def add_cart_corral(scene, cx, cz, yaw_deg=0.0, carts=2):
    """Steel shopping-cart corral with nested wire carts for retail forecourts."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hu, hv = 1.95, 0.58
    for iu in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for iv in (-1.0, 0.0, 1.0):
            wx = cx + ux * hu * iu + vx * hv * iv
            wz = cz + uz * hu * iu + vz * hv * iv
            if not is_clear(scene, wx, wz, pad=0.30):
                return False
    gys = []
    for iu in (-1.0, 0.0, 1.0):
        for iv in (-1.0, 0.0, 1.0):
            gys.append(scene.ground_y(cx + ux * hu * iu + vx * hv * iv, cz + uz * hu * iu + vz * hv * iv))
    gy = min(gys)
    paint = "GalvSteelDE"
    # 6 posts
    for su in (-hu, 0.0, hu):
        for sv in (-hv, hv):
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            add_obb_box(scene, px, pz, ux, uz, 0.045, 0.045, gy - 0.22, gy + 1.05, paint, faces="tflr", uv_scale=0.6)
    # Side rails + back rail
    for sv in (-hv, hv):
        px = cx + vx * sv
        pz = cz + vz * sv
        add_obb_box(scene, px, pz, ux, uz, hu, 0.034, gy + 0.98, gy + 1.04, paint, faces="tflr", uv_scale=0.6)
        add_obb_box(scene, px, pz, ux, uz, hu, 0.030, gy + 0.46, gy + 0.51, paint, faces="tflr", uv_scale=0.6)
    px = cx + ux * hu
    pz = cz + uz * hu
    add_obb_box(scene, px, pz, ux, uz, 0.045, hv, gy + 0.46, gy + 1.04, paint, faces="tflr", uv_scale=0.6)
    # Simplified nested steel carts (basket, handle bar, chassis)
    for ci in range(max(1, int(carts))):
        cu = -hu + 0.85 + ci * 0.54
        pcx = cx + ux * cu
        pcz = cz + uz * cu
        add_obb_box(scene, pcx, pcz, ux, uz, 0.44, 0.27, gy + 0.45, gy + 0.88, paint, faces="tflr", uv_scale=0.6)
        add_obb_box(scene, pcx - ux * 0.44, pcz - uz * 0.44, ux, uz, 0.035, 0.30, gy + 0.86, gy + 1.00,
                    "SignRedDE", faces="tflr", uv_scale=0.6)
        add_obb_box(scene, pcx, pcz, ux, uz, 0.40, 0.22, gy + 0.15, gy + 0.24,
                    "plinth_dark_de", faces="tflr", uv_scale=0.6)
    scene.prop_anchors.append({
        "kind": "cart_corral", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.22,
    })
    return True


def add_cart_corral(scene, cx, cz, yaw_deg=0.0, carts=2, sign_text="EINKAUFSWAGEN"):
    """Cycle 4 steel/glass shopping-cart corral with canopy roof, fascia sign & nested carts."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hu, hv = 1.95, 0.58
    for iu in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for iv in (-1.0, 0.0, 1.0):
            wx = cx + ux * hu * iu + vx * hv * iv
            wz = cz + uz * hu * iu + vz * hv * iv
            if not is_clear(scene, wx, wz, pad=0.30):
                return False
    gys = []
    for iu in (-1.0, 0.0, 1.0):
        for iv in (-1.0, 0.0, 1.0):
            gys.append(scene.ground_y(cx + ux * hu * iu + vx * hv * iv, cz + uz * hu * iu + vz * hv * iv))
    gy = min(gys)
    paint = "GalvSteelDE"
    post_h = 2.28
    # 6 corner/mid posts (canopy height)
    for su in (-hu, 0.0, hu):
        for sv in (-hv, hv):
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            add_obb_box(scene, px, pz, ux, uz, 0.045, 0.045, gy - 0.22, gy + post_h, paint, faces="flr", uv_scale=0.6)
    # Side rails + back rail
    for sv in (-hv, hv):
        px = cx + vx * sv
        pz = cz + vz * sv
        add_obb_box(scene, px, pz, ux, uz, hu, 0.034, gy + 0.98, gy + 1.04, paint, faces="tlr", uv_scale=0.6)
        add_obb_box(scene, px, pz, ux, uz, hu, 0.030, gy + 0.46, gy + 0.51, paint, faces="tlr", uv_scale=0.6)
    px = cx + ux * hu
    pz = cz + uz * hu
    add_obb_box(scene, px, pz, ux, uz, 0.045, hv, gy + 0.46, gy + 1.04, paint, faces="tflr", uv_scale=0.6)
    # Canopy: steel perimeter fascia + 4 inclined glass roof panels + ridge bar
    y_c0 = gy + post_h - 0.06
    y_c1 = gy + post_h + 0.32
    ch = hv + 0.16
    for sv in (-hv, hv):
        px = cx + vx * sv
        pz = cz + vz * sv
        # Cycle 5: thicker corrugated fascia box + lower steel valance lip
        add_obb_box(scene, px, pz, ux, uz, hu + 0.10, 0.060, y_c0 - 0.02, y_c0 + 0.20, paint, faces="tflr", uv_scale=0.6)
        add_obb_box(scene, px, pz, ux, uz, hu + 0.09, 0.036, y_c0 - 0.14, y_c0 - 0.02, "plinth_dark_de", faces="flr", uv_scale=0.6)
    for su in (-hu, hu):
        px = cx + ux * su
        pz = cz + uz * su
        add_obb_box(scene, px, pz, vx, vz, hv + 0.10, 0.050, y_c0 - 0.02, y_c0 + 0.20, paint, faces="lr", uv_scale=0.6)
        add_obb_box(scene, px, pz, vx, vz, hv + 0.09, 0.032, y_c0 - 0.14, y_c0 - 0.02, "plinth_dark_de", faces="lr", uv_scale=0.6)
    # 4 corner gutter downspouts from canopy fascia down to forecourt
    for su in (-hu, hu):
        for sv in (-hv, hv):
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            add_obb_box(scene, px, pz, ux, uz, 0.030, 0.030, gy - 0.12, y_c0 - 0.02, paint, faces="lr", uv_scale=0.8)
    # Two glazed roof slopes (front/back lean-to) + ridge cap
    for sgn in (-1.0, 1.0):
        q0 = (cx - ux * (hu + 0.12) + vx * sgn * ch, y_c0 + 0.09, cz - uz * (hu + 0.12) + vz * sgn * ch)
        q1 = (cx + ux * (hu + 0.12) + vx * sgn * ch, y_c0 + 0.09, cz + uz * (hu + 0.12) + vz * sgn * ch)
        q2 = (cx + ux * (hu + 0.12), y_c1, cz + uz * (hu + 0.12))
        q3 = (cx - ux * (hu + 0.12), y_c1, cz - uz * (hu + 0.12))
        add_world_quad(scene, [q0, q1, q2, q3], "SkyGlassDE", hint=(vx * sgn, 1.0, vz * sgn), uv_scale=0.5)
    add_obb_box(scene, cx, cz, ux, uz, hu + 0.14, 0.060, y_c1 - 0.03, y_c1 + 0.075, paint, faces="tlr", uv_scale=0.6)
    # Cycle 5: 3 transverse steel roof ribs following both glass slopes (corrugated frame depth)
    for rip_u in (-hu * 0.62, 0.0, hu * 0.62):
        for sgn in (-1.0, 1.0):
            pa0 = (cx + ux * (rip_u - 0.045) + vx * sgn * ch, y_c0 + 0.105, cz + uz * (rip_u - 0.045) + vz * sgn * ch)
            pb0 = (cx + ux * (rip_u + 0.045) + vx * sgn * ch, y_c0 + 0.105, cz + uz * (rip_u + 0.045) + vz * sgn * ch)
            pb1 = (cx + ux * (rip_u + 0.045), y_c1 + 0.032, cz + uz * (rip_u + 0.045))
            pa1 = (cx + ux * (rip_u - 0.045), y_c1 + 0.032, cz + uz * (rip_u - 0.045))
            add_world_quad(scene, [pa0, pb0, pb1, pa1], "plinth_dark_de", hint=(0.0, 1.0, 0.0), uv_scale=0.6)
    # Fascia sign board on front long edge with PIL text (front + back readable)
    sign_key = None
    if sign_text:
        try:
            sign_key = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(28, 58, 104), fg_rgb=(250, 248, 242))
        except Exception:
            sign_key = None
    sx, sz = cx + vx * (hv + 0.03), cz + vz * (hv + 0.03)
    add_obb_box(scene, sx, sz, ux, uz, hu * 0.86, 0.035, y_c0 + 0.13, y_c0 + 0.42, "SignBlueDE", faces="lr", uv_scale=0.5)
    if sign_key:
        add_world_quad(scene, [
            (cx - ux * hu * 0.82 + vx * (hv + 0.07), y_c0 + 0.155, cz - uz * hu * 0.82 + vz * (hv + 0.07)),
            (cx + ux * hu * 0.82 + vx * (hv + 0.07), y_c0 + 0.155, cz + uz * hu * 0.82 + vz * (hv + 0.07)),
            (cx + ux * hu * 0.82 + vx * (hv + 0.07), y_c0 + 0.395, cz + uz * hu * 0.82 + vz * (hv + 0.07)),
            (cx - ux * hu * 0.82 + vx * (hv + 0.07), y_c0 + 0.395, cz - uz * hu * 0.82 + vz * (hv + 0.07)),
        ], sign_key, hint=(vx, 0.0, vz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Simplified nested steel carts (basket, handle bar, chassis) - Cycle 5: two nested rows
    def _emit_cart_row(n_row, u_st0, v_off):
        for ci in range(max(1, int(n_row))):
            cu = u_st0 + ci * 0.54
            if cu > hu - 0.35:
                break
            pcx = cx + ux * cu + vx * v_off
            pcz = cz + uz * cu + vz * v_off
            add_obb_box(scene, pcx, pcz, ux, uz, 0.44, 0.25, gy + 0.45, gy + 0.88, paint, faces="tflr", uv_scale=0.6)
            add_obb_box(scene, pcx - ux * 0.44, pcz - uz * 0.44, ux, uz, 0.035, 0.28, gy + 0.86, gy + 1.00,
                        "SignRedDE", faces="tflr", uv_scale=0.6)
            add_obb_box(scene, pcx, pcz, ux, uz, 0.40, 0.21, gy + 0.15, gy + 0.24,
                        "plinth_dark_de", faces="flr", uv_scale=0.6)
    _emit_cart_row(carts, -hu + 0.85, 0.18)
    _emit_cart_row(2, -hu + 1.05, -0.26)
    scene.prop_anchors.append({
        "kind": "cart_corral", "pos_xz": (round(cx, 2), round(cz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy, 3), "bottom_y": round(gy, 3), "embed_m": 0.22,
    })
    return True


def add_curb_cut_ramp(scene, x0, x1, z0, z1, drop=0.095, nx=4, along_z=False):
    """Cycle 6: bevelled concrete kerb-cut ramp descending from apron to street edge.
    Uses concrete_block_de (not a Gate 6d curb ribbon mat) and validates off GM_ASPHALT."""
    if along_z:
        # x0..x1 is transition length (outer edge x1 -> street), z0..z1 along street
        xi0, xi1, zi0, zi1 = x0, x1, z0, z1
        n_u, n_v = max(1, int(nx)), 4
    else:
        xi0, xi1, zi0, zi1 = x0, x1, z0, z1
        n_u, n_v = max(1, int(nx)), 2
    grid = {}
    for iu in range(n_u + 1):
        for iv in range(n_v + 1):
            x = xi0 + (xi1 - xi0) * iu / n_u
            z = zi0 + (zi1 - zi0) * iv / n_v
            if scene.is_asphalt(x, z):
                return False
            grid[(iu, iv)] = (x, z)
    # high edge (apron side) is z0 if not along_z else x0; low edge is z1 / x1
    def height_at(iu, iv):
        x, z = grid[(iu, iv)]
        g = scene.ground_y(x, z) + 0.028
        t = (iv / n_v) if not along_z else (iu / n_u)
        # t=0 apron top; t=1 street edge steep drop (kerb cut bevel)
        return g + 0.034 * (1.0 - t) - drop * (t ** 1.7)
    for iu in range(n_u):
        for iv in range(n_v):
            p = [grid[(iu, iv)], grid[(iu + 1, iv)], grid[(iu + 1, iv + 1)], grid[(iu, iv + 1)]]
            q = [(px, height_at(ai, bi), pz) for (px, pz), (ai, bi) in zip(
                p, [(iu, iv), (iu + 1, iv), (iu + 1, iv + 1), (iu, iv + 1)])]
            add_world_quad(scene, q, "concrete_block_de", force_up=True, uv_scale=0.7)
    # low-edge vertical riser skirt down into ground
    edges = []
    if not along_z:
        edges = [(grid[(iu, n_v)], grid[(iu + 1, n_v)], (iu, n_v), (iu + 1, n_v)) for iu in range(n_u)]
        hint = (0.0, 0.0, 1.0)
    else:
        edges = [(grid[(n_u, iv)], grid[(n_u, iv + 1)], (n_u, iv), (n_u, iv + 1)) for iv in range(n_v)]
        hint = (1.0, 0.0, 0.0)
    for a, b, ka, kb in edges:
        ya, yb = height_at(*ka), height_at(*kb)
        q = [(a[0], ya - 0.20, a[1]), (b[0], yb - 0.20, b[1]), (b[0], yb, b[1]), (a[0], ya, a[1])]
        if not any(scene.is_asphalt(pt[0], pt[2]) for pt in q):
            add_world_quad(scene, q, "concrete_block_de", hint=hint, uv_scale=0.7)
    return True


def add_bay_stop_line(scene, a0, a1, line_c, text="01", text_c=None, along_z=False):
    """Cycle 6: painted white stall stop bar + small bay-number plate flush above apron lift."""
    try:
        key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=(245, 245, 242), fg_rgb=(30, 32, 36))
    except Exception:
        key = None
    if not along_z:
        px0, px1 = a0 + 0.15, a1 - 0.15
        if scene.is_asphalt(px0, line_c) or scene.is_asphalt(px1, line_c):
            return False
        y = max(scene.ground_y(px0, line_c), scene.ground_y(px1, line_c)) + 0.046
        add_world_quad(scene, [(px0, y, line_c - 0.065), (px1, y, line_c - 0.065),
                               (px1, y, line_c + 0.065), (px0, y, line_c + 0.065)],
                       "SignWhiteDE", force_up=True, uv_scale=1.0)
        if key and text_c is not None:
            zt = line_c - 0.60
            ny = max(scene.ground_y(text_c - 0.60, zt), scene.ground_y(text_c + 0.60, zt)) + 0.047
            add_world_quad(scene, [(text_c - 0.60, ny, zt - 0.26), (text_c + 0.60, ny, zt - 0.26),
                                   (text_c + 0.60, ny, zt + 0.26), (text_c - 0.60, ny, zt + 0.26)],
                           key, force_up=True, uv_rect=(0.0, 0.0, 1.0, 1.0))
    else:
        # a0..a1 is z-range along the stall depth; line_c is x of the stop bar; text_c is text z-center
        pz0, pz1 = a0 + 0.15, a1 - 0.15
        if scene.is_asphalt(line_c, pz0) or scene.is_asphalt(line_c, pz1):
            return False
        y = max(scene.ground_y(line_c, pz0), scene.ground_y(line_c, pz1)) + 0.046
        add_world_quad(scene, [(line_c - 0.065, y, pz0), (line_c - 0.065, y, pz1),
                               (line_c + 0.065, y, pz1), (line_c + 0.065, y, pz0)],
                       "SignWhiteDE", force_up=True, uv_scale=1.0)
        if key and text_c is not None:
            xt = line_c + 0.60
            ny = max(scene.ground_y(xt, text_c - 0.60), scene.ground_y(xt, text_c + 0.60)) + 0.047
            add_world_quad(scene, [(xt - 0.26, ny, text_c - 0.60), (xt - 0.26, ny, text_c + 0.60),
                                   (xt + 0.26, ny, text_c + 0.60), (xt + 0.26, ny, text_c - 0.60)],
                           key, force_up=True, uv_rect=(0.0, 0.0, 1.0, 1.0))
    return True


def add_wheel_stop(scene, wx, wz, yaw_deg=0.0, length=0.95, base_y=None):
    """Cycle 5: yellow precast concrete wheel-stop block seated flush on forecourt asphalt/paving."""
    if not is_clear(scene, wx, wz, pad=0.22):
        return False
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.14, 0.14):
            if scene.is_asphalt(wx + ux * su * length + vx * sv, wz + uz * su * length + vz * sv):
                return False
    gy = scene.ground_y(wx, wz) if base_y is None else float(base_y)
    gy = min(gy, scene.ground_y(wx + ux * 0.45, wz + uz * 0.45), scene.ground_y(wx - ux * 0.45, wz - uz * 0.45))
    add_obb_box(scene, wx, wz, ux, uz, length * 0.5, 0.085, gy - 0.07, gy + 0.11, "SignYellowDE", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, wx, wz, ux, uz, length * 0.44, 0.055, gy + 0.11, gy + 0.135, "plinth_dark_de", faces="t", uv_scale=0.6)
    return True


def add_parked_car_lite(scene, wx, wz, yaw_deg, style="sedan", paint_mat="CarSilverLiteDE"):
    """Cycle 4 compact sculpted passenger car with flush octagonal wheels (grounded, off-asphalt)."""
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

    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)

    def _g(px, pz):
        try:
            return float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        except Exception:
            return float(scene.ground_y(px, pz))

    ys = [_g(wx, wz)]
    for lx in (-1.65, 0.0, 1.65):
        for lz in (-0.82, 0.82):
            ys.append(_g(wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    yg = min(ys) + 0.012

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz + lx * sa + lz * ca)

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
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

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
        for key_a, key_b, mat in (
            ("b_r", "s_r", paint_mat), ("s_r", "t_r", paint_mat),
            ("b_l", "t_l", paint_mat), ("t_l", "s_l", paint_mat),
            ("t_l", "t_r", paint_mat),
        ):
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), mat, exp_c=(mid_x, 0.45, 0.0))
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.36), (rings[-1], stations[-1][0] + 0.36)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.6, 0.0))
    gl = []
    for gx, hw_c, zt in ((glass_x0, 0.64, roof_z), (glass_x0 + 0.40, 0.74, roof_z),
                         (glass_x1 - 0.52, 0.74, roof_z), (glass_x1, 0.64, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -0.76 if abs(gx) < 1.9 else -0.68),
                   (gx, belt + 0.02, 0.76 if abs(gx) < 1.9 else 0.68),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        quad((a0[0], a1[0], a1[2], a0[2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, -1.0))
        quad((a0[1], a1[1], a1[3], a0[3]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, 1.0))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    quad((gl[0][2], gl[1][2], gl[1][3], gl[0][3]), "CarRoofLiteDE", up=True)
    quad((gl[-2][2], gl[-1][2], gl[-1][3], gl[-2][3]), "CarRoofLiteDE", up=True)
    # 4 octagonal wheels (outer tire ring + rim cap on outer face)
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            sgn = 1 if wz_l > 0 else -1
            for k in range(segs):
                ang = math.tau * k / segs
                cx = wx_l + math.cos(ang) * r_w
                cy = math.sin(ang) * r_w + r_w
                outer.append((cx, cy, wz_l + 0.10 * sgn))
                inner.append((cx, cy, wz_l - 0.10 * sgn))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            lpts = [WL(*pp) for pp in outer]
            for a_, b_, c_, d_ in ((lpts[0], lpts[1], lpts[2], lpts[3]), (lpts[0], lpts[3], lpts[4], lpts[6])):
                idxs = [scene.mesh.add_vert(*pp) for pp in (a_, b_, c_, d_)]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            rl = []
            for k in range(4):
                ang = math.tau * k / 4 + math.pi * 0.25
                rl.append((wx_l + math.cos(ang) * r_w * 0.56, math.sin(ang) * r_w * 0.56 + r_w, wz_l + 0.104 * sgn))
            quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))
    try:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, L, W, yaw_deg, yg, 1.45,
        )
    except Exception:
        pass
    return yg


def add_parked_car_safe(scene, cx, cz, yaw_deg=0.0, style="sedan", color=(192, 195, 198)):
    """Parked car seated flush (+0.02m) on verified off-asphalt forecourt ground."""
    if not is_clear(scene, cx, cz, pad=2.15):
        return False
    gys = [scene.ground_y(cx, cz)]
    rad = math.radians(yaw_deg)
    for dx, dz in ((1.6, 0.0), (-1.6, 0.0), (0.0, 0.85), (0.0, -0.85)):
        gys.append(scene.ground_y(cx + dx, cz + dz))
    wy = max(gys) + 0.020
    try:
        scene.add_parked_car((cx, cz), yaw_deg, style=style, color=color, base_y_override=wy)
        return True
    except Exception as exc:
        print("car warn:", exc)
        return False


# ==============================================================================
# Cycle 4 Streetscape / Forecourt / Residential Micro-Life Helpers
# ==============================================================================

def add_nvv_lightbox(scene, wx, wz, yaw_deg=0.0, base_y=None, sign_text="NVV FAHRPLAN"):
    """Sleek double-sided illuminated ad/timetable lightbox beside the NVV vitrine."""
    if not is_clear(scene, wx, wz, pad=0.42):
        return False
    if base_y is None:
        base_y = prop_base_y(scene, wx, wz, r=0.55, embed=0.03)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    y0 = float(base_y)
    hw, hd = 0.72, 0.085
    top_h = 2.42
    # Twin slim steel legs + base plates
    for su in (-0.56, 0.56):
        px = wx + ux * su
        pz = wz + uz * su
        add_obb_box(scene, px, pz, ux, uz, 0.055, 0.055, y0 - 0.16, y0 + top_h, "FurnDE_AnthraciteSteel", faces="flr", uv_scale=0.7)
        add_obb_box(scene, px, pz, ux, uz, 0.16, 0.16, y0 - 0.10, y0 + 0.035, "plinth_dark_de", faces="tlr", uv_scale=0.6)
    # Anthracite frame cabinet
    add_obb_box(scene, wx, wz, ux, uz, hw, hd, y0 + 0.72, y0 + 2.32, "FurnDE_AnthraciteSteel", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, wx, wz, ux, uz, hw + 0.06, hd + 0.06, y0 + 2.32, y0 + 2.40, "FurnDE_AnthraciteSteel", faces="tflr", uv_scale=0.6)
    # Illuminated poster glazing on both faces (warm timetable ad panel)
    sign_key = None
    if sign_text:
        try:
            sign_key = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=(238, 228, 200), fg_rgb=(150, 24, 32))
        except Exception:
            sign_key = None
    for sgn in (-1.0, 1.0):
        dx = wx + vx * sgn * (hd + 0.012)
        dz = wz + vz * sgn * (hd + 0.012)
        qs = [
            (dx - ux * (hw - 0.075), y0 + 0.80, dz - uz * (hw - 0.075)),
            (dx + ux * (hw - 0.075), y0 + 0.80, dz + uz * (hw - 0.075)),
            (dx + ux * (hw - 0.075), y0 + 2.24, dz + uz * (hw - 0.075)),
            (dx - ux * (hw - 0.075), y0 + 2.24, dz - uz * (hw - 0.075)),
        ]
        if sign_key:
            add_world_quad(scene, qs, sign_key, hint=(vx * sgn, 0.0, vz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            add_world_quad(scene, qs, "THA7WindowAtlasDE", hint=(vx * sgn, 0.0, vz * sgn), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Slim burgundy NVV accent header strip
    add_obb_box(scene, wx, wz, ux, uz, hw + 0.02, hd + 0.025, y0 + 2.18, y0 + 2.30, "FurnDE_BurgundySteel", faces="lr", uv_scale=0.7)
    scene.prop_anchors.append({
        "kind": "nvv_lightbox", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(y0, 3), "anchor_y": round(y0, 3), "bottom_y": round(y0, 3), "embed_m": 0.16,
    })
    return True


def add_ground_patch(scene, x0, x1, z0, z1, mat="concrete_block_de", lift=0.030, nx=4, nz=3, skirt=0.30,
                     border_mat=None):
    """Terrain-following subdivided paved patch (+lift) with buried skirts; off-asphalt only."""
    pts = []
    for ix in range(nx + 1):
        for iz in range(nz + 1):
            x = x0 + (x1 - x0) * ix / nx
            z = z0 + (z1 - z0) * iz / nz
            if scene.is_asphalt(x, z):
                return False
            pts.append((x, z, scene.ground_y(x, z) + lift))
    grid = {}
    for ix in range(nx + 1):
        for iz in range(nz + 1):
            grid[(ix, iz)] = pts[ix * (nz + 1) + iz]
    for ix in range(nx):
        for iz in range(nz):
            a = grid[(ix, iz)]; b = grid[(ix + 1, iz)]; c = grid[(ix + 1, iz + 1)]; d = grid[(ix, iz + 1)]
            add_world_quad(scene, [(a[0], a[2], a[1]), (b[0], b[2], b[1]), (c[0], c[2], c[1]), (d[0], d[2], d[1])],
                           mat, force_up=True, uv_scale=0.5)
    # Perimeter curb / skirt walls buried below terrain
    edges = []
    for ix in range(nx):
        edges.append((grid[(ix, 0)], grid[(ix + 1, 0)], (0.0, -1.0)))
        edges.append((grid[(ix, nz)], grid[(ix + 1, nz)], (0.0, 1.0)))
    for iz in range(nz):
        edges.append((grid[(0, iz)], grid[(0, iz + 1)], (-1.0, 0.0)))
        edges.append((grid[(nx, iz)], grid[(nx, iz + 1)], (1.0, 0.0)))
    for a, b, hint in edges:
        add_world_quad(scene, [(a[0], a[2] - skirt, a[1]), (b[0], b[2] - skirt, b[1]),
                               (b[0], b[2], b[1]), (a[0], a[2], a[1])],
                       border_mat or "granite_de", hint=(hint[0], 0.0, hint[1]), uv_scale=0.5)
    return True


def add_painted_symbol(scene, cx, cz, yaw_deg=0.0, kind="accessible", surface_y=None):
    """Painted stall symbol (accessible wheelchair / loading hatch) flush on concrete bay surface."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux

    def pt(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    def rect(u0, u1, v0, v1, mat):
        if surface_y is not None:
            ys = [surface_y] * 4
        else:
            ys = [scene.ground_y(*pt(u, v)) + 0.036 for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        q = []
        for (u, v), y in zip(((u0, v0), (u1, v0), (u1, v1), (u0, v1)), ys):
            wx, wz = pt(u, v)
            if scene.is_asphalt(wx, wz):
                return
            q.append((wx, scene.ground_y(wx, wz) + 0.036 if surface_y is None else y, wz))
        add_world_quad(scene, q, mat, force_up=True, uv_scale=0.5)

    if kind == "accessible":
        # Blue box with white stylised wheelchair glyph (3 quads + cross)
        rect(-0.80, 0.80, -0.80, 0.80, "SignBlueDE")
        rect(-0.44, -0.10, -0.44, 0.10, "SignWhiteDE")     # torso
        rect(-0.10, 0.36, -0.58, -0.44, "SignWhiteDE")     # head/arm
        rect(-0.44, 0.34, -0.58, -0.44, "SignWhiteDE") if False else None
        rect(-0.36, 0.34, -0.42, -0.28, "SignWhiteDE")     # arm
        rect(-0.62, -0.32, -0.50, 0.30, "SignWhiteDE")     # back
        rect(-0.30, 0.44, 0.20, 0.36, "SignWhiteDE")       # seat
        rect(0.18, 0.36, 0.24, 0.62, "SignWhiteDE")        # wheel
    elif kind == "loading":
        # Yellow bordered loading hatch with white 'LADEN' bar cross
        rect(-0.85, 0.85, -0.85, -0.68, "SignYellowDE")
        rect(-0.85, 0.85, 0.68, 0.85, "SignYellowDE")
        rect(-0.85, -0.68, -0.68, 0.68, "SignYellowDE")
        rect(0.68, 0.85, -0.68, 0.68, "SignYellowDE")
        rect(-0.30, 0.30, -0.22, 0.22, "SignWhiteDE")
        rect(-0.14, 0.14, -0.46, 0.46, "SignWhiteDE")
    elif kind == "electric":
        # Green/blue E-charging stall marker
        rect(-0.80, 0.80, -0.80, 0.80, "SignBlueDE")
        rect(-0.12, 0.12, -0.50, 0.44, "SignWhiteDE")
        rect(-0.34, -0.08, 0.02, 0.18, "SignWhiteDE")
        rect(0.08, 0.34, -0.24, -0.08, "SignWhiteDE")


def add_bin_pair(scene, wx, wz, yaw_deg=0.0, n=2, base_y=None):
    """Street/rear-courtyard German wheelie-bin cluster (grounded, compact)."""
    if not is_clear(scene, wx, wz, pad=0.48):
        return False
    if base_y is None:
        base_y = prop_base_y(scene, wx, wz, r=0.50, embed=0.04)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    y0 = float(base_y)
    for i in range(max(1, int(n))):
        off = (i - (n - 1) * 0.5) * 0.66
        px = wx + ux * off
        pz = wz + uz * off
        # Wheelie bin body + sloped lid + rim + handle bar + 2 tiny feet
        add_obb_box(scene, px, pz, ux, uz, 0.27, 0.32, y0 + 0.07, y0 + 0.98,
                    ("BinBodyDarkDE" if i % 2 == 0 else "SignBlueDE"), faces="flr", uv_scale=0.6)
        add_obb_box(scene, px, pz, ux, uz, 0.29, 0.35, y0 + 0.98, y0 + 1.05, "BinBodyDarkDE", faces="tflr", uv_scale=0.6)
        add_obb_box(scene, px - vx * 0.31, pz - vz * 0.31, ux, uz, 0.26, 0.035, y0 + 1.03, y0 + 1.13, "BinBodyDarkDE", faces="tflr", uv_scale=0.6)
        add_obb_box(scene, px, pz, ux, uz, 0.24, 0.29, y0 - 0.10, y0 + 0.09, "plinth_dark_de", faces="flr", uv_scale=0.6)
    return True


def add_bike_rack(scene, wx, wz, yaw_deg=0.0, bikes=2, base_y=None):
    """Galvanised steel bicycle hoop rack with simplified parked bikes."""
    if not is_clear(scene, wx, wz, pad=0.72):
        return False
    if base_y is None:
        base_y = prop_base_y(scene, wx, wz, r=0.80, embed=0.04)
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    y0 = float(base_y)
    # 3 inverted-U hoops
    for i in range(3):
        off = (i - 1) * 0.78
        px = wx + ux * off
        pz = wz + uz * off
        add_obb_box(scene, px, pz, vx, vz, 0.36, 0.028, y0 + 0.80, y0 + 0.85, "GalvSteelDE", faces="tlr", uv_scale=0.7)
        for sv in (-0.36, 0.36):
            add_obb_box(scene, px + vx * sv, pz + vz * sv, ux, uz, 0.028, 0.028, y0 - 0.14, y0 + 0.85, "GalvSteelDE", faces="flr", uv_scale=0.7)
    # Up to 2 parked bikes leaning in hoops (two octagonal wheel rings + frame bars)
    for bi in range(max(0, min(int(bikes), 2))):
        bx = wx + ux * ((-0.39) + bi * 0.78)
        bz = wz + uz * ((-0.39) + bi * 0.78)
        for su_w in (-0.50, 0.50):
            wc_x = bx + ux * su_w
            wc_z = bz + uz * su_w
            ring_o, ring_i = [], []
            for k in range(8):
                ang = math.tau * k / 8
                cu, cy = math.cos(ang) * 0.33, math.sin(ang) * 0.33 + 0.33
                ring_o.append((wc_x + ux * cu + vx * 0.03, y0 + 0.02 + cy, wc_z + uz * cu + vz * 0.03))
                ring_i.append((wc_x + ux * cu - vx * 0.03, y0 + 0.02 + cy, wc_z + uz * cu - vz * 0.03))
            for k in range(8):
                kn = (k + 1) % 8
                add_world_quad(scene, [ring_o[k], ring_o[kn], ring_i[kn], ring_i[k]],
                               "CarTireDE", hint=(ux * math.cos(math.tau * (k + 0.5) / 8) + vx * 0.5, 0.2, uz * math.cos(math.tau * (k + 0.5) / 8) + vz * 0.5), uv_scale=0.8)
        # Simplified frame (top tube, down tube, seat tube, handlebars) in blue/red steel
        fm = "RedSteelDE" if bi % 2 == 0 else "GalvSteelDE"
        add_obb_box(scene, bx + ux * 0.02, bz + uz * 0.02, ux, uz, 0.30, 0.022, y0 + 0.62, y0 + 0.67, fm, faces="flr", uv_scale=0.8)
        add_obb_box(scene, bx - ux * 0.16, bz - uz * 0.16, ux, uz, 0.20, 0.022, y0 + 0.44, y0 + 0.72, fm, faces="lr", uv_scale=0.8)
        add_obb_box(scene, bx + ux * 0.44, bz + uz * 0.44, vx, vz, 0.22, 0.022, y0 + 0.86, y0 + 0.91, "GalvSteelDE", faces="tlr", uv_scale=0.8)
    return True


def add_ridge_cap(scene, bh, corners, roof, roof_mat, span_pad=0.12):
    """Compact bespoke ridge cap (triangular tile prism, 14 verts) along gable/hip ridge."""
    L0 = bh.faces["0"]["L"]; L1 = bh.faces["1"]["L"]
    top_y = bh.eave_y + bh.roof_h
    mat = "RidgeSlateDE" if "slate" in str(roof_mat).lower() else "RidgeClayDE"
    cx_b = float(bh.footprint[:, 0].mean()); cz_b = float(bh.footprint[:, 1].mean())
    if L0 >= L1:
        ru = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        rl = max(1e-3, math.hypot(*ru)); rux, ruz = ru[0] / rl, ru[1] / rl
        long_l, short_l = L0, L1
    else:
        ru = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        rl = max(1e-3, math.hypot(*ru)); rux, ruz = ru[0] / rl, ru[1] / rl
        long_l, short_l = L1, L0
    vx, vz = -ruz, rux
    if roof == "hip":
        half_r = max(0.0, 0.5 * long_l - 0.5 * short_l + 0.4)
        if half_r < 0.55:
            half_r = 0.22
        hl = half_r + 0.14
    else:
        hl = 0.5 * long_l + span_pad
    w = 0.21
    y_b = top_y - 0.085
    y_a = top_y + 0.125
    a0 = (cx_b - rux * hl, cz_b - ruz * hl)
    a1 = (cx_b + rux * hl, cz_b + ruz * hl)
    # Two roof-facing tile slopes (left / right of ridge)
    for sgn in (-1.0, 1.0):
        p_a = (a0[0] + vx * sgn * w, y_b, a0[1] + vz * sgn * w)
        p_b = (a1[0] + vx * sgn * w, y_b, a1[1] + vz * sgn * w)
        p_c = (a1[0], y_a, a1[1])
        p_d = (a0[0], y_a, a0[1])
        add_world_quad(scene, [p_a, p_b, p_c, p_d], mat, hint=(vx * sgn, 1.0, vz * sgn), uv_scale=0.7)
    # End gable caps
    for p_e, sgn_u in ((a0, -1.0), (a1, 1.0)):
        q0 = (p_e[0] - vx * w, y_b, p_e[1] - vz * w)
        q1 = (p_e[0] + vx * w, y_b, p_e[1] + vz * w)
        q2 = (p_e[0], y_a, p_e[1])
        add_world_quad(scene, [q0, q1, q2], mat, hint=(rux * sgn_u, 0.3, ruz * sgn_u), uv_scale=0.7)


def add_weathervane(scene, wx, wz, y_base, ux, uz, height=1.65, with_arrow=True):
    """Wrought-iron gable ridge weathervane: rod, cardinal cross, arrow & pennant finial."""
    m = "GalvSteelDE"
    vx, vz = -uz, ux
    top = y_base + height
    lx, ly, lz0 = wlp(scene, wx, y_base - 0.18, wz)
    _, _, lz1 = wlp(scene, wx, top, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, 0.032, "plinth_dark_de", segs=6, cap_top=True)
    # Decorative iron ball midway
    _, _, lb0 = wlp(scene, wx, y_base + height * 0.72, wz)
    _, _, lb1 = wlp(scene, wx, y_base + height * 0.82, wz)
    scene.mesh.add_cylinder_world(lx, ly, lb0, lb1, 0.10, m, segs=6, cap_top=True)
    # Cardinal cross bars (N/S + E/W)
    cy = y_base + height * 0.60
    add_obb_box(scene, wx, wz, ux, uz, 0.34, 0.022, cy - 0.022, cy + 0.022, m, faces="tflr", uv_scale=0.7)
    add_obb_box(scene, wx, wz, vx, vz, 0.26, 0.022, cy - 0.022, cy + 0.022, m, faces="tflr", uv_scale=0.7)
    if with_arrow:
        ay = top - 0.06
        # Arrow shaft pointing along u (east-west wind) + triangular head + tail fin
        add_obb_box(scene, wx, wz, ux, uz, 0.46, 0.026, ay - 0.03, ay + 0.03, m, faces="tflr", uv_scale=0.7)
        tip_x, tip_z = wx + ux * 0.62, wz + uz * 0.62
        hw_x, hw_z = wx + ux * 0.40, wz + uz * 0.40
        add_world_quad(scene, [
            (tip_x, ay, tip_z),
            (hw_x + vx * 0.16, ay, hw_z + vz * 0.16),
            (hw_x - vx * 0.16, ay, hw_z - vz * 0.16),
        ], m, hint=(0.0, 1.0, 0.0), uv_scale=0.7)
        # Tail pennant (vertical flag blade)
        tx = wx - ux * 0.44
        tz = wz - uz * 0.44
        add_obb_box(scene, tx, tz, ux, uz, 0.22, 0.022, ay - 0.18, ay + 0.18, m, faces="flr", uv_scale=0.7)
        add_world_quad(scene, [
            (tx + ux * 0.22, ay - 0.16, tz + uz * 0.22),
            (tx - ux * 0.08, ay - 0.02, tz - uz * 0.08),
            (tx + ux * 0.22, ay + 0.16, tz + uz * 0.22),
        ], "GoldFinialDE", hint=(vx, 0.0, vz), uv_scale=0.7)


def add_garage_door_facade(scene, fr, L, y0):
    """Roll-up steel residential garage door with frame jambs, lintel & concrete threshold."""
    if L < 3.4:
        return False
    dw = min(2.55, L - 0.9)
    dh = min(2.12, 2.18)
    uc = L * 0.5
    u0, u1 = uc - dw * 0.5, uc + dw * 0.5
    if not _face_box_clear(scene, fr, u0 - 0.12, u1 + 0.12, 0.58, pad=0.06):
        # fall back to flush overlay only
        quad_face(scene, fr, u0, u1, y0 + 0.04, y0 + dh, 0.05, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        quad_face(scene, fr, u0 - 0.14, u1 + 0.14, y0 + dh, y0 + dh + 0.18, 0.07, "ConcreteLightDE", uv=(0, 0, 1, 1))
        for uu in (u0 - 0.09, u1 + 0.01):
            quad_face(scene, fr, uu, uu + 0.09, y0 + 0.03, y0 + dh, 0.07, "ConcreteLightDE", uv=(0, 0, 1, 1))
        return True
    quad_face(scene, fr, u0, u1, y0 + 0.05, y0 + dh, 0.045, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
    # Horizontal sectional panel seam lines (3 subtle relief strips)
    for k in (0.28, 0.52, 0.76):
        yy = y0 + 0.05 + (dh - 0.05) * k
        quad_face(scene, fr, u0 + 0.02, u1 - 0.02, yy - 0.022, yy + 0.022, 0.062, "plinth_dark_de", uv=(0, 0, 1, 1))
    # Concrete surround jambs & lintel + flush step
    quad_face(scene, fr, u0 - 0.14, u0, y0 + 0.03, y0 + dh + 0.16, 0.075, "ConcreteLightDE", uv=(0, 0, 1, 1))
    quad_face(scene, fr, u1, u1 + 0.14, y0 + 0.03, y0 + dh + 0.16, 0.075, "ConcreteLightDE", uv=(0, 0, 1, 1))
    quad_face(scene, fr, u0 - 0.14, u1 + 0.14, y0 + dh, y0 + dh + 0.19, 0.075, "ConcreteLightDE", uv=(0, 0, 1, 1))
    emit_frame_box(scene, fr, u0 - 0.12, u1 + 0.12, y0 - 0.16, y0 + 0.055, 0.0, 0.56, "granite_de", faces="tfr", uv_scale=0.5)
    return True


def add_corner_return(scene, cx, cz, a0, a1, r=1.8, y_top=None, mat="granite_de"):
    """Quarter-circle curb return with paver wedge joining Korbacher curb to side-street curb."""
    # ax, az from angle a0 to a1 (radians, world XZ)
    n = 5
    for i in range(n):
        t0 = i / n; t1 = (i + 1) / n
        x0 = cx + r * math.cos(a0 + (a1 - a0) * t0)
        z0 = cz + r * math.sin(a0 + (a1 - a0) * t0)
        x1 = cx + r * math.cos(a0 + (a1 - a0) * t1)
        z1 = cz + r * math.sin(a0 + (a1 - a0) * t1)
        y0 = scene.ground_y(x0, z0) if y_top is None else y_top
        y1 = scene.ground_y(x1, z1) if y_top is None else y_top
        if scene.is_asphalt(x0, z0) or scene.is_asphalt(x1, z1):
            continue
        nx0, nz0 = math.cos(a0 + (a1 - a0) * t0), math.sin(a0 + (a1 - a0) * t0)
        nx1, nz1 = math.cos(a0 + (a1 - a0) * t1), math.sin(a0 + (a1 - a0) * t1)
        w = 0.17
        add_world_quad(scene, [
            (x0, y0 + 0.10, z0), (x1, y1 + 0.10, z1),
            (x1 + nx1 * w, y1 + 0.10, z1 + nz1 * w), (x0 + nx0 * w, y0 + 0.10, z0 + nz0 * w),
        ], mat, force_up=True, uv_scale=0.8)
        add_world_quad(scene, [
            (x0, y0 - 0.18, z0), (x1, y1 - 0.18, z1), (x1, y1 + 0.10, z1), (x0, y0 + 0.10, z0),
        ], mat, hint=(-nx0, 0.0, -nz0), uv_scale=0.8)


def add_fachwerk_diag(scene, fr, u_a, y_a, u_b, y_b, mat="DarkTimberDE", half_w=0.075, d0=0.0, d1=0.105, faces="fsr"):
    """Protruding dark-oak diagonal timber brace on a building face (3-quad prism, 12 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    du, dy = u_b - u_a, y_b - y_a
    L = max(1e-4, math.hypot(du, dy))
    pu, py = -dy / L * half_w, du / L * half_w

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    a_f = [pt(u_a - pu, y_a - py, d1), pt(u_a + pu, y_a + py, d1),
           pt(u_b + pu, y_b + py, d1), pt(u_b - pu, y_b - py, d1)]
    a_b = [pt(u_a - pu, y_a - py, d0), pt(u_a + pu, y_a + py, d0),
           pt(u_b + pu, y_b + py, d0), pt(u_b - pu, y_b - py, d0)]
    if "f" in faces:
        add_world_quad(scene, a_f, mat, hint=(nx, 0.0, nz), uv_scale=0.5)
    if "k" in faces:
        add_world_quad(scene, a_b, mat, hint=(-nx, 0.0, -nz), uv_scale=0.5)
    # narrow side faces (top/bottom in facade plane): edge 0-1 and edge 2-3
    for i_a, i_b in ((0, 1), (3, 2)):
        add_world_quad(scene, [a_b[i_a], a_b[i_b], a_f[i_b], a_f[i_a]], mat,
                       hint=(0.0, 1.0 if i_a == 0 else -1.0, 0.0), uv_scale=0.5)


def add_hof_front_wall(scene, wpt_local, u0, u1, v_edge, seg_len=1.55, height=0.92, thick=0.22):
    """Segmented terrain-following sandstone garden wall with weathered coping (0 levitation)."""
    total = abs(u1 - u0)
    nseg = max(1, int(round(total / seg_len)))
    for k in range(nseg):
        ua = u0 + (u1 - u0) * k / nseg
        ub = u0 + (u1 - u0) * (k + 1) / nseg
        pa = wpt_local(ua, v_edge)
        pb = wpt_local(ub, v_edge)
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        if scene.is_asphalt(mx, mz) or scene.is_asphalt(pa[0], pa[1]) or scene.is_asphalt(pb[0], pb[1]):
            continue
        g0 = scene.ground_y(pa[0], pa[1])
        g1 = scene.ground_y(pb[0], pb[1])
        yb = min(g0, g1) - 0.45
        yt = max(g0, g1) + height
        dx, dz = pb[0] - pa[0], pb[1] - pa[1]
        L = max(1e-3, math.hypot(dx, dz))
        add_obb_box(scene, mx, mz, dx / L, dz / L, L * 0.5 + 0.03, thick * 0.5,
                    yb, yt, "stone_wall_de", faces="tflr", uv_scale=0.5)
        add_obb_box(scene, mx, mz, dx / L, dz / L, L * 0.5 + 0.05, thick * 0.5 + 0.055,
                    yt, yt + 0.115, "SandstoneDarkDE", faces="tflr", uv_scale=0.6)


def _curb_end_y_near(scene, x, z, max_d=1.6):
    """Nearest existing curb-strip endpoint top elevation (for flush corner-return grading)."""
    best = None
    bd = max_d
    for cp in scene.curb_profiles:
        pts = cp.get("pts_xz")
        yt = cp.get("y_top")
        if pts is None or yt is None or len(pts) < 2:
            continue
        for idx in (0, len(pts) - 1):
            d = math.hypot(float(pts[idx, 0]) - x, float(pts[idx, 1]) - z)
            if d < bd:
                bd = d
                best = float(yt[idx])
    return best


def emit_corner_fillet_strip(scene, pts, out_hint, w=0.16, apron_w=0.50, skirt=0.26,
                             top_mat="granite_de", apron_mat="concrete_block_de"):
    """Cycle 5: faceted granite quarter-arc curb fillet (riser + bevelled top + caps) with
    adjacent paver wedge. Uses granite_de/concrete_block_de (not Gate 6d curb-ribbon mats) and
    validates every vertex strictly off GM_ASPHALT (road_hits=0)."""
    n = len(pts)
    if n < 2:
        return 0
    norms = []
    for i in range(n):
        ia, ib = max(0, i - 1), min(n - 1, i + 1)
        tx, tz = pts[ib][0] - pts[ia][0], pts[ib][1] - pts[ia][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = tz / tl, -tx / tl
        if nx * out_hint[0] + nz * out_hint[1] < 0.0:
            nx, nz = -nx, -nz
        norms.append((nx, nz))
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    L = max(1e-4, cum[-1])
    y0 = _curb_end_y_near(scene, pts[0][0], pts[0][1])
    y1 = _curb_end_y_near(scene, pts[-1][0], pts[-1][1])
    if y0 is None and y1 is None:
        y0 = scene.road_y(pts[0][0], pts[0][1]) + 0.11
        y1 = scene.road_y(pts[-1][0], pts[-1][1]) + 0.11
    elif y0 is None:
        y0 = y1 + (scene.road_y(pts[0][0], pts[0][1]) - scene.road_y(pts[-1][0], pts[-1][1]))
    elif y1 is None:
        y1 = y0 + (scene.road_y(pts[-1][0], pts[-1][1]) - scene.road_y(pts[0][0], pts[0][1]))
    max_drop = 0.105 * L
    if abs(y1 - y0) > max_drop:
        mid = 0.5 * (y0 + y1)
        sgn_d = 1.0 if (y0 - y1) >= 0.0 else -1.0
        y0 = mid + sgn_d * 0.5 * max_drop
        y1 = mid - sgn_d * 0.5 * max_drop
    ys = []
    for i in range(n):
        t = cum[i] / L
        yy = y0 + (y1 - y0) * t
        ry = scene.road_y(pts[i][0], pts[i][1]) + 0.09
        ys.append(max(yy, ry))
    made = 0
    for i in range(n - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        nax, naz = norms[i]
        nbx, nbz = norms[i + 1]
        ya, yb = ys[i], ys[i + 1]
        a_top = (ax, ya, az)
        b_top = (bx, yb, bz)
        a_bot = (ax, ya - skirt, az)
        b_bot = (bx, yb - skirt, bz)
        a_out = (ax + nax * w, ya, az + naz * w)
        b_out = (bx + nbx * w, yb, bz + nbz * w)
        if any(scene.is_asphalt(p[0], p[2]) for p in (a_top, b_top, a_out, b_out)):
            continue
        add_world_quad(scene, [a_bot, b_bot, b_top, a_top], top_mat,
                       hint=(-nax, 0.0, -naz), uv_scale=0.9)
        add_world_quad(scene, [a_top, b_top, b_out, a_out], top_mat, force_up=True, uv_scale=0.9)
        ga = scene.ground_y(a_out[0], a_out[2]) - 0.20
        gb = scene.ground_y(b_out[0], b_out[2]) - 0.20
        add_world_quad(scene, [(a_out[0], ga, a_out[2]), (b_out[0], gb, b_out[2]), b_out, a_out],
                       apron_mat, hint=(nax, 0.0, naz), uv_scale=0.6)
        ea = (a_out[0] + nax * apron_w, ya + 0.006, a_out[2] + naz * apron_w)
        eb = (b_out[0] + nbx * apron_w, yb + 0.006, b_out[2] + nbz * apron_w)
        if not any(scene.is_asphalt(p[0], p[2]) for p in (ea, eb)):
            add_world_quad(scene, [a_out, b_out, eb, ea], apron_mat, force_up=True, uv_scale=0.6)
            ega = scene.ground_y(ea[0], ea[2]) - 0.20
            egb = scene.ground_y(eb[0], eb[2]) - 0.20
            add_world_quad(scene, [ea, eb, (eb[0], egb, eb[2]), (ea[0], ega, ea[2])],
                           apron_mat, hint=(nax, 0.0, naz), uv_scale=0.6)
        made += 1
    # End caps
    for idx_end, sgn in ((0, -1.0), (n - 1, 1.0)):
        px, pz = pts[idx_end]
        nx, nz = norms[idx_end]
        yy = ys[idx_end]
        j0 = 0 if idx_end == 0 else n - 2
        tx, tz = pts[j0 + 1][0] - pts[j0][0], pts[j0 + 1][1] - pts[j0][1]
        tl = math.hypot(tx, tz) or 1.0
        tx, tz = tx / tl * sgn, tz / tl * sgn
        cap = [(px, yy - skirt, pz), (px, yy, pz),
               (px + nx * w, yy, pz + nz * w), (px + nx * w, yy - skirt, pz + nz * w)]
        if not any(scene.is_asphalt(p[0], p[2]) for p in cap):
            add_world_quad(scene, cap, top_mat, hint=(tx, 0.0, tz), uv_scale=0.8)
        # Cycle 7: 0.30 m overlap nosing into adjacent straight curb strip for seam-free join
        tx_ov, tz_ov = tx * 0.30, tz * 0.30
        if not scene.is_asphalt(px + tx_ov, pz + tz_ov):
            ov = [(px, yy + 0.002, pz), (px + nx * w, yy + 0.002, pz + nz * w),
                  (px + nx * w + tx_ov, yy + 0.002, pz + nz * w + tz_ov),
                  (px + tx_ov, yy + 0.002, pz + tz_ov)]
            if not any(scene.is_asphalt(p[0], p[2]) for p in ov):
                add_world_quad(scene, ov, top_mat, force_up=True, uv_scale=0.8)
    return made


CYCLE5_CORNER_FILLETS = {
    "b5": [
        # x~3788 north-west corner flare (Korbacher N curb -> north lane west edge)
        ([(3781.78, -3640.00), (3783.31, -3641.06), (3784.37, -3642.62),
          (3784.90, -3644.40), (3785.50, -3646.00)], (-0.7, -0.7)),
        # x~3788 south-side straight curb bridge (west half)
        ([(3786.20, -3631.74), (3787.00, -3631.64), (3787.80, -3631.52)], (0.0, 1.0)),
    ],
    "b6": [
        # x~3788 north-east corner flare
        ([(3791.00, -3646.00), (3790.75, -3644.23), (3791.00, -3642.47),
          (3791.46, -3640.79), (3792.06, -3639.25)], (0.7, -0.7)),
        # x~3788 south-side straight curb bridge (east half)
        ([(3788.20, -3631.46), (3789.00, -3631.34), (3789.80, -3631.20),
          (3790.60, -3631.08), (3791.40, -3631.00), (3791.90, -3630.97)], (0.0, 1.0)),
        # x~4035 Am Kranichholz south mouth: west + east quarter-arc corners
        ([(4029.92, -3618.38), (4029.73, -3618.20), (4030.02, -3618.00),
          (4030.60, -3617.83), (4030.82, -3617.91)], (-0.7, 0.7)),
        ([(4038.08, -3618.23), (4038.02, -3618.15), (4038.05, -3618.04),
          (4038.01, -3617.90)], (0.7, 0.7)),
        # x~4033 north-side curb bridge across Am Kranichholz mouth
        ([(4032.30, -3625.86), (4033.20, -3625.95), (4034.10, -3626.04),
          (4035.00, -3626.13), (4035.90, -3626.24), (4036.80, -3626.33),
          (4037.70, -3626.40)], (0.0, -1.0)),
    ],
    "b7": [
        # x~4080 recessed bay: west + east quarter-arc corners
        ([(4069.92, -3630.21), (4070.58, -3630.58), (4071.09, -3631.09),
          (4071.60, -3631.60), (4071.75, -3632.25)], (-0.5, -0.86)),
        ([(4080.08, -3630.44), (4079.09, -3630.50), (4078.35, -3630.90),
          (4077.64, -3631.36), (4077.00, -3632.00)], (0.5, -0.86)),
        # x~4142 Langenhofsweg north mouth: west + east quarter-arc returns
        ([(4135.92, -3627.81), (4138.25, -3630.38), (4139.25, -3633.28),
          (4139.50, -3636.64), (4139.75, -3640.25)], (-0.7, -0.7)),
        ([(4146.06, -3627.17), (4145.00, -3630.27), (4144.75, -3633.70),
          (4145.00, -3636.51), (4145.25, -3640.25)], (0.7, -0.7)),
        # x~4142 south-side curb bridge along Korbacher
        ([(4138.30, -3619.74), (4139.20, -3619.64), (4140.10, -3619.54),
          (4141.00, -3619.46), (4141.90, -3619.36), (4142.80, -3619.26),
          (4143.70, -3619.15), (4144.60, -3619.08), (4145.50, -3619.00)], (0.0, 1.0)),
        # Cycle 6: x~4146 south curb bridge (Langenhofsweg SE return)
        ([(4138.30, -3619.76), (4139.30, -3619.64), (4140.30, -3619.52),
          (4141.30, -3619.42), (4142.30, -3619.34), (4143.30, -3619.24),
          (4144.30, -3619.14), (4145.30, -3619.02), (4145.95, -3618.96)], (0.0, 1.0)),
    ],
    "b8": [
        # Cycle 6: x~4205 In der Hofstatt south mouth: west + east quarter-arc corners
        ([(4197.85, -3615.42), (4198.50, -3615.00), (4199.30, -3614.30),
          (4199.95, -3613.40), (4200.25, -3612.40), (4200.70, -3611.40),
          (4201.05, -3610.40), (4201.20, -3609.30), (4201.20, -3608.20)], (-0.7, 0.7)),
        ([(4206.70, -3608.20), (4206.75, -3610.00), (4206.85, -3612.50),
          (4207.15, -3614.50), (4207.85, -3616.30), (4209.05, -3617.75),
          (4210.05, -3618.55)], (0.7, 0.7)),
        # x~4205 north-side curb bridge across In der Hofstatt mouth
        ([(4199.95, -3623.35), (4201.00, -3623.55), (4202.20, -3623.75),
          (4203.40, -3624.00), (4204.60, -3624.30), (4205.80, -3624.60),
          (4207.00, -3624.85), (4208.20, -3625.15), (4209.30, -3625.45),
          (4210.05, -3625.75)], (0.0, -1.0)),
    ],
}

CYCLE6_CORNER_FILLETS = {
    "b5": [
        # x~3640 mouth (west edge of sector): SW/SE corners + north bridge
        ([(3637.95, -3633.45), (3638.30, -3632.70), (3638.65, -3631.80),
          (3638.90, -3630.80), (3639.10, -3629.80)], (-0.7, 0.7)),
        ([(3644.05, -3635.02), (3644.05, -3634.10), (3643.90, -3633.20),
          (3643.85, -3632.20), (3643.95, -3631.00)], (0.7, 0.7)),
        ([(3638.10, -3641.46), (3639.10, -3641.70), (3640.10, -3641.85),
          (3641.10, -3641.98), (3642.10, -3642.08), (3643.10, -3642.22),
          (3643.98, -3642.36)], (0.0, -1.0)),
        # x~3754 mouth: west/east corners + north bridge
        ([(3749.92, -3635.84), (3749.88, -3634.70), (3749.95, -3633.60),
          (3750.05, -3632.60), (3750.15, -3631.60)], (-0.7, 0.7)),
        ([(3753.45, -3630.20), (3753.40, -3631.40), (3753.50, -3632.60),
          (3753.70, -3633.70), (3754.20, -3634.70), (3755.10, -3635.35),
          (3756.30, -3635.60), (3757.90, -3635.64)], (0.7, 0.7)),
        ([(3750.15, -3642.95), (3751.50, -3642.80), (3752.80, -3642.65),
          (3754.00, -3642.50), (3755.20, -3642.25), (3756.50, -3641.95),
          (3758.05, -3641.72)], (0.0, -1.0)),
    ],
    "b6": [
        # x~3877 mouth (north & south side corners)
        ([(3867.98, -3626.06), (3870.00, -3626.45), (3872.20, -3627.75),
          (3873.90, -3629.60), (3874.80, -3631.60)], (-0.7, -0.7)),
        ([(3886.05, -3623.86), (3884.60, -3624.80), (3883.40, -3626.20),
          (3882.70, -3628.00)], (0.7, -0.7)),
        ([(3867.95, -3617.86), (3868.30, -3616.90), (3868.75, -3615.90),
          (3869.20, -3614.90)], (-0.7, 0.7)),
        ([(3882.05, -3617.22), (3879.60, -3616.20), (3878.10, -3614.60),
          (3877.30, -3612.60)], (0.7, 0.7)),
    ],
}


def emit_mouth_corner_returns(scene, block_key):
    """Emit the Cycle 5 Korbacher-side-street mouth corner returns for this block."""
    made = 0
    for pts, hint in CYCLE5_CORNER_FILLETS.get(block_key, []) + CYCLE6_CORNER_FILLETS.get(block_key, []):
        try:
            # Cycle 8: double arc resolution (one midpoint between fillet vertices) for smoother
            # 1.8-2.0 m corner returns, deduping near-identical points.
            pts_dense = []
            for i, p in enumerate(pts):
                pts_dense.append(p)
                if i < len(pts) - 1:
                    q = pts[i + 1]
                    mx, mz = 0.5 * (p[0] + q[0]), 0.5 * (p[1] + q[1])
                    if not scene.is_asphalt(mx, mz) and math.hypot(mx - p[0], mz - p[1]) > 0.12:
                        pts_dense.append((round(mx, 3), round(mz, 3)))
            made += emit_corner_fillet_strip(scene, pts_dense, hint)
        except Exception as exc:
            print(f"  corner fillet warn ({block_key}): {exc}")
    return made


def _nvv_find_curb_profile(scene, wx_hint, wz_hint):
    best = None
    best_d = 1e9
    for cp in scene.curb_profiles:
        if cp.get("kind") != "sidewalk":
            continue
        pts = cp.get("pts_xz")
        if pts is None or len(pts) < 4:
            continue
        xs = np.array([p[0] for p in pts], dtype=float)
        zs = np.array([p[1] for p in pts], dtype=float)
        m = (xs >= wx_hint - 12.0) & (xs <= wx_hint + 12.0)
        if not np.any(m):
            continue
        d = abs(float(np.mean(zs[m])) - wz_hint)
        if d < best_d:
            best_d = d
            best = cp
    return best if best_d < 3.5 else None


def add_bus_bay_rm(scene, x0=3984.6, x1=4005.8, depth=2.45, step=1.4):
    """Painted yellow German bus-bay road marking flush at road_y + 0.018 (RM_bus_bay)."""
    def south_edge(x):
        zs = []
        z = -3626.0
        while z <= -3612.0 + 1e-6:
            if scene.is_asphalt(x, z):
                zs.append(z)
            z += 0.1
        if not zs:
            return None
        # contiguous interval nearest -3620
        runs = []
        a = zs[0]; prev = zs[0]
        for zz in zs[1:]:
            if zz - prev > 0.35:
                runs.append((a, prev)); a = zz
            prev = zz
        runs.append((a, prev))
        sel = min(runs, key=lambda r: abs(0.5 * (r[0] + r[1]) + 3620.0))
        return sel[1]

    def rq(xa, za, xb, zb, mat="RM_bus_bay"):
        # quad from (xa,za)-(xb,zb) with perpendicular width 0.14 m
        mx, mz = 0.5 * (xa + xb), 0.5 * (za + zb)
        dx, dz = xb - xa, zb - za
        L = math.hypot(dx, dz)
        if L < 0.05:
            return
        px, pz = -dz / L * 0.065, dx / L * 0.065
        pts2 = [(xa - px, za - pz), (xb - px, zb - pz), (xb + px, zb + pz), (xa + px, za + pz)]
        pts = []
        for (x, z) in pts2:
            if not scene.is_asphalt(x, z):
                return
            pts.append((x, scene.road_y(x, z) + 0.018, z))
        add_world_quad(scene, pts, mat, force_up=True, uv_scale=0.5)

    n_seg = max(4, int(round((x1 - x0) / step)))
    prev = None
    for i in range(n_seg + 1):
        x = x0 + (x1 - x0) * i / n_seg
        ze = south_edge(x)
        if ze is None:
            prev = None
            continue
        z_far = ze - depth
        z_near = ze - 0.42
        cur = (x, z_near, z_far)
        if prev is not None:
            rq(prev[0], prev[2], cur[0], cur[2])
            rq(prev[0], prev[1], cur[0], cur[1])
        prev = cur
    # End ticks + interior diagonal hatch ticks
    for xt in (x0, x1):
        ze = south_edge(xt)
        if ze is not None:
            rq(xt, ze - 0.42, xt, ze - depth)
    for fx in (0.22, 0.42, 0.62, 0.82):
        xh = x0 + (x1 - x0) * fx
        ze = south_edge(xh)
        if ze is not None:
            rq(xh, ze - 0.48, xh + 0.55, ze - 1.45)


def add_tactile_curb_strip(scene, wx_hint=3994.0, wz_hint=-3616.0, x0=3988.8, x1=4000.6,
                           off0=0.17, off1=0.76, lift=0.012):
    """Crisp yellow tactile paving strip laid along the curb top using the emitted curb profile."""
    cp = _nvv_find_curb_profile(scene, wx_hint, wz_hint)
    if cp is None:
        return False
    px = cp["pts_xz"]
    yt = cp["y_top"]
    samples = [(float(px[i, 0]), float(px[i, 1]), float(yt[i])) for i in range(len(px))
               if x0 - 0.5 <= float(px[i, 0]) <= x1 + 0.5]
    if len(samples) < 3:
        return False
    samples.sort(key=lambda t: t[0])
    # Resample uniformly in x to get clean strip top surface
    ns = max(4, int(round((x1 - x0) / 0.85)))

    def interp(x):
        if x <= samples[0][0]:
            return samples[0][1], samples[0][2]
        if x >= samples[-1][0]:
            return samples[-1][1], samples[-1][2]
        for i in range(len(samples) - 1):
            a, b = samples[i], samples[i + 1]
            if a[0] <= x <= b[0]:
                t = (x - a[0]) / max(1e-6, b[0] - a[0])
                return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
        return samples[-1][1], samples[-1][2]

    stations = []
    for i in range(ns + 1):
        x = x0 + (x1 - x0) * i / ns
        zc, yc = interp(x)
        zc2, _ = interp(min(x1, x + 0.8))
        zc1, _ = interp(max(x0, x - 0.8))
        tx, tz = min(x1, x + 0.8) - max(x0, x - 0.8), zc2 - zc1
        tl = max(1e-6, math.hypot(tx, tz))
        # outward normal (toward south/+z, away from road)
        nx, nz = -tz / tl, tx / tl
        if nz < 0.0:
            nx, nz = -nx, -nz
        stations.append((x, zc, yc, nx, nz))
    made = 0
    for i in range(len(stations) - 1):
        a, b = stations[i], stations[i + 1]
        pa0 = (a[0] + a[3] * off0, a[2] + lift, a[1] + a[4] * off0)
        pa1 = (b[0] + b[3] * off0, b[2] + lift, b[1] + b[4] * off0)
        pb1 = (b[0] + b[3] * off1, b[2] + lift, b[1] + b[4] * off1)
        pb0 = (a[0] + a[3] * off1, a[2] + lift, a[1] + a[4] * off1)
        if any(scene.is_asphalt(p[0], p[2]) for p in (pa0, pa1, pb1, pb0)):
            continue
        add_world_quad(scene, [pa0, pa1, pb1, pb0], "TactileYellowDE", force_up=True, uv_scale=0.6)
        # Raised rib edge strips (darker ocher borders front & back)
        for off_b in (off0 - 0.035, off1 + 0.035):
            q0 = (a[0] + a[3] * off_b, a[2] + lift + 0.004, a[1] + a[4] * off_b)
            q1 = (b[0] + b[3] * off_b, b[2] + lift + 0.004, b[1] + b[4] * off_b)
            q2 = (b[0] + b[3] * (off_b + 0.045), b[2] + lift + 0.004, b[1] + b[4] * (off_b + 0.045))
            q3 = (a[0] + a[3] * (off_b + 0.045), a[2] + lift + 0.004, a[1] + a[4] * (off_b + 0.045))
            add_world_quad(scene, [q0, q1, q2, q3], "SignYellowDE", force_up=True, uv_scale=0.6)
        made += 1
    return made > 0


def add_nvv_stop_island(scene, x0=3989.2, x1=3997.9, z_top=-3614.78, z_bot=-3613.28, nx=7, nz=4):
    """Concrete access ramp / stop island bridging sidewalk top down to terrace shelter level."""
    cp = _nvv_find_curb_profile(scene, 3994.0, -3616.0)
    if cp is None:
        return False
    px = cp["pts_xz"]; yt = cp["y_top"]
    sam = sorted([(float(px[i, 0]), float(yt[i])) for i in range(len(px)) if 3984.0 <= float(px[i, 0]) <= 4006.0])
    if len(sam) < 2:
        return False
    xs_s = [s[0] for s in sam]; ys_s = [s[1] for s in sam]

    def curb_top(x):
        return float(np.interp(x, xs_s, ys_s))

    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z_top + (z_bot - z_top) * k / nz for k in range(nz + 1)]
    top = {}
    for ix, x in enumerate(xs):
        y_hi = curb_top(x) + 0.018
        y_lo = scene.ground_y(x, z_bot) + 0.045
        for iz, z in enumerate(zs):
            t = (z - z_top) / (z_bot - z_top)
            gy = scene.ground_y(x, z)
            y_blend = y_hi + (y_lo - y_hi) * t
            y = max(y_blend, gy + 0.024)
            if iz == 0:
                y = y_hi
            elif iz == nz:
                y = max(y_lo, gy + 0.030)
            top[(ix, iz)] = (x, z, y)
    # Top grid (concrete_block pavers)
    for ix in range(nx):
        for iz in range(nz):
            a = top[(ix, iz)]; b = top[(ix + 1, iz)]; c = top[(ix + 1, iz + 1)]; d = top[(ix, iz + 1)]
            if any(scene.is_asphalt(p[0], p[1]) for p in (a, b, c, d)):
                continue
            add_world_quad(scene, [(a[0], a[2], a[1]), (b[0], b[2], b[1]), (c[0], c[2], c[1]), (d[0], d[2], d[1])],
                           "concrete_block_de", force_up=True, uv_scale=0.55)
    # Granite side kerbs along both long edges (top + outer skirt)
    for ix_edge, hint_x in ((0, -1.0), (nx, 1.0)):
        for iz in range(nz):
            a = top[(ix_edge, iz)]; b = top[(ix_edge, iz + 1)]
            xk = a[0] - hint_x * 0.12
            ya, yb = a[2], b[2]
            add_world_quad(scene, [(a[0], ya, a[1]), (b[0], yb, b[1]),
                                   (xk, yb + 0.015, b[1]), (xk, ya + 0.015, a[1])],
                           "granite_de", force_up=True, uv_scale=0.8)
            g_sk = min(scene.ground_y(xk, a[1]), scene.ground_y(xk, b[1])) - 0.22
            add_world_quad(scene, [(xk, g_sk, a[1]), (xk, g_sk, b[1]),
                                   (xk, yb + 0.015, b[1]), (xk, ya + 0.015, a[1])],
                           "granite_de", hint=(hint_x, 0.0, 0.0), uv_scale=0.8)
    # Bottom-end skirt + top-end skirt buried
    for ix in range(nx):
        a = top[(ix, nz)]; b = top[(ix + 1, nz)]
        gs = min(scene.ground_y(a[0], a[1]), scene.ground_y(b[0], b[1])) - 0.22
        add_world_quad(scene, [(a[0], gs, a[1]), (b[0], gs, b[1]), (b[0], b[2], b[1]), (a[0], a[2], a[1])],
                       "granite_de", hint=(0.0, 0.0, 1.0), uv_scale=0.8)
        a0 = top[(ix, 0)]; b0 = top[(ix + 1, 0)]
        gs0 = min(scene.ground_y(a0[0], a0[1]), scene.ground_y(b0[0], b0[1])) - 0.22
        add_world_quad(scene, [(a0[0], gs0, a0[1]), (b0[0], gs0, b0[1]), (b0[0], b0[2], b0[1]), (a0[0], a0[2], a0[1])],
                       "granite_de", hint=(0.0, 0.0, -1.0), uv_scale=0.8)
    # Paver landing apron beside shelter east (connects ramp foot to lightbox terrace)
    add_ground_patch(scene, 3996.4, 3999.5, -3613.25, -3610.0, mat="concrete_block_de", lift=0.026, nx=2, nz=3, skirt=0.22)
    add_ground_patch(scene, 3988.2, 3992.0, -3613.25, -3611.4, mat="concrete_block_de", lift=0.026, nx=2, nz=2, skirt=0.22)
    # Steel boarding-pole / curb edge marker at ramp top
    add_fast_bollard(scene, 3989.6, -3614.95, height=0.92, radius=0.06, mat="GalvSteelDE")
    return True


def add_sloped_rail(scene, p0, p1, w=0.045, h=0.045, mat="GalvSteelDE"):
    """Sloped rectangular handrail bar between two world points (4 faces, 16 verts)."""
    ax, ay, az = p0
    bx, by, bz = p1
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz) or 1.0
    px, pz = -dz / L, dx / L
    hw = w * 0.5
    hh = h * 0.5

    def P(x, y, z, o, up):
        return (x + px * o, y + up, z + pz * o)

    a1l = P(ax, ay, az, -hw, hh); a1r = P(ax, ay, az, hw, hh)
    b1l = P(bx, by, bz, -hw, hh); b1r = P(bx, by, bz, hw, hh)
    a0l = P(ax, ay, az, -hw, -hh); a0r = P(ax, ay, az, hw, -hh)
    b0l = P(bx, by, bz, -hw, -hh); b0r = P(bx, by, bz, hw, -hh)
    add_world_quad(scene, [a1l, a1r, b1r, b1l], mat, hint=(0.0, 1.0, 0.0), uv_scale=0.8)
    add_world_quad(scene, [a0l, a0r, b0r, b0l], mat, hint=(0.0, -1.0, 0.0), uv_scale=0.8)
    add_world_quad(scene, [a0l, a1l, b1l, b0l], mat, hint=(-px, 0.0, -pz), uv_scale=0.8)
    add_world_quad(scene, [a0r, a1r, b1r, b0r], mat, hint=(px, 0.0, pz), uv_scale=0.8)


def add_shrub_cluster(scene, wx, wz, r=0.42, h=0.72, seed=1):
    """Cycle 8: compact low-poly evergreen shrub dome (10-gon, off-asphalt guarded)."""
    if not is_clear(scene, wx, wz, pad=r + 0.18):
        return False
    rng = random.Random(seed)
    gy = scene.ground_y(wx, wz)
    nseg = 10
    ring0, ring1 = [], []
    for k in range(nseg):
        a = math.tau * k / nseg
        rr = r * (0.86 + 0.26 * rng.random())
        ring0.append((wx + rr * math.cos(a), wz + rr * math.sin(a), gy - 0.08))
        if scene.is_asphalt(wx + rr * math.cos(a), wz + rr * math.sin(a)):
            return False
    ytop = gy + h
    apex = (wx + 0.08 * math.cos(seed * 1.7), ytop, wz + 0.08 * math.sin(seed * 1.7))
    # Cycle 10: alternate two green tints for natural shrub variety
    smat = "ShrubOliveGreenDE" if (int(seed) % 2 == 0) else "ShrubDarkGreenDE"
    for k in range(nseg):
        k2 = (k + 1) % nseg
        p0 = (ring0[k][0], gy + h * 0.34, ring0[k][1])
        p1 = (ring0[k2][0], gy + h * 0.34, ring0[k2][1])
        add_world_quad(scene, [(ring0[k][0], ring0[k][2], ring0[k][1]),
                               (ring0[k2][0], ring0[k2][2], ring0[k2][1]),
                               p1, p0], smat,
                       hint=(ring0[k][0] - wx, 0.0, ring0[k][1] - wz), uv_scale=0.7)
        add_world_quad(scene, [p0, p1, apex, apex], smat,
                       hint=(ring0[k][0] - wx, 1.0, ring0[k][1] - wz), uv_scale=0.7)
    return True


def add_grunnelbach_stream(scene, pts, half_w=0.62, depth=0.18, bank_h=0.16):
    """Cycle 11: vegetated open stream corridor (Grunnelbach) following terrain off asphalt."""
    if len(pts) < 2:
        return 0
    made = 0
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        # water surface quad (sunk slightly into terrain)
        a0 = (p0[0] - nx * half_w, min(scene.ground_y(p0[0] - nx * half_w, p0[1] - nz * half_w),
                                     scene.ground_y(p0[0], p0[1])) - depth, p0[1] - nz * half_w)
        a1 = (p0[0] + nx * half_w, min(scene.ground_y(p0[0] + nx * half_w, p0[1] + nz * half_w),
                                       scene.ground_y(p0[0], p0[1])) - depth, p0[1] + nz * half_w)
        b0 = (p1[0] - nx * half_w, min(scene.ground_y(p1[0] - nx * half_w, p1[1] - nz * half_w),
                                       scene.ground_y(p1[0], p1[1])) - depth, p1[1] - nz * half_w)
        b1 = (p1[0] + nx * half_w, min(scene.ground_y(p1[0] + nx * half_w, p1[1] + nz * half_w),
                                       scene.ground_y(p1[0], p1[1])) - depth, p1[1] + nz * half_w)
        if any(scene.is_asphalt(q[0], q[2]) for q in (a0, a1, b0, b1)):
            continue
        add_world_quad(scene, [a0, b0, b1, a1], "StreamWaterDE", force_up=True, uv_scale=0.5)
        # stone/earth bank lips on both sides
        for sgn, pa, pb in ((-1.0, a0, b0), (1.0, a1, b1)):
            ox, oz = p0[0] + sgn * nx * (half_w + 0.22), p0[1] + sgn * nz * (half_w + 0.22)
            qx, qz = p1[0] + sgn * nx * (half_w + 0.22), p1[1] + sgn * nz * (half_w + 0.22)
            if scene.is_asphalt(ox, oz) or scene.is_asphalt(qx, qz):
                continue
            oa = (ox, scene.ground_y(ox, oz) + bank_h * 0.35, oz)
            ob = (qx, scene.ground_y(qx, qz) + bank_h * 0.35, qz)
            add_world_quad(scene, [(pa[0], pa[1] - 0.04, pa[2]), (pb[0], pb[1] - 0.04, pb[2]), ob, oa],
                           "concrete_block_de", hint=(sgn * nx, 0.6, sgn * nz), uv_scale=0.7)
        # reed clumps alternating on banks
        for k_r, (sgn, base) in enumerate(((-1.0, p0), (1.0, p1))):
            if i % 2 != k_r:
                continue
            rx = base[0] + sgn * nx * (half_w + 0.55)
            rz = base[1] + sgn * nz * (half_w + 0.55)
            if scene.is_asphalt(rx, rz):
                continue
            gy = scene.ground_y(rx, rz)
            for a_i in range(3):
                aa = a_i * 2.09 + i * 0.7
                hx = rx + 0.16 * math.cos(aa)
                hz = rz + 0.16 * math.sin(aa)
                add_obb_box(scene, hx, hz, math.cos(aa), math.sin(aa), 0.05, 0.05,
                            gy - 0.06, gy + 0.52 + 0.12 * a_i, "ReedGreenDE", faces="tflr", uv_scale=0.7)
        made += 1
    return made


def add_hofanlage_gable_bed(scene, wx, wz, yaw_deg=0.0, length=2.2, width=0.8):
    """Cycle 11: low raised bed with mixed shrub domes beside the Hofanlage barn gable."""
    if not is_clear(scene, wx, wz, pad=1.05):
        return False
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    pts = [(wx + ux * length * 0.48 * su + vx * width * 0.48 * sv,
            wz + uz * length * 0.48 * su + vz * width * 0.48 * sv) for su in (-1, 1) for sv in (-1, 1)]
    if any(scene.is_asphalt(px, pz) for px, pz in pts):
        return False
    gy = min(scene.ground_y(px, pz) for px, pz in pts)
    add_obb_box(scene, wx, wz, ux, uz, length * 0.5, width * 0.5, gy - 0.18, gy + 0.20,
                "SandstoneDarkDE", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, wx, wz, ux, uz, length * 0.5 - 0.09, width * 0.5 - 0.09, gy + 0.20, gy + 0.25,
                "SoilGardenDE", faces="t", uv_scale=0.6)
    for k in (-0.72, 0.0, 0.72):
        add_shrub_cluster(scene, wx + ux * k, wz + uz * k, r=0.34 + 0.05 * abs(k),
                          h=0.54 + 0.16 * (1.0 - abs(k)), seed=8610 + int(abs(k) * 10))
    return True


def add_nvv_cycle5_details(scene):
    """Cycle 5 NVV Am Kranichholz stop enhancements: stainless pedestrian handrail at the
    boarding ramp head, yellow tactile warning dome disc, route-map side flag on the lightbox
    cluster, and sloped paver cheeks + timber-edged planter bed softening the rear terrace step."""
    made = 0
    # 1) Steel pedestrian handrail along the west edge of the boarding ramp (3 posts + sloped rails)
    rail_x = 3989.38
    st_pts = []
    for rz in (-3614.55, -3613.30, -3611.85):
        gy = scene.ground_y(rail_x, rz)
        top = gy + 0.96
        add_obb_box(scene, rail_x, rz, 1.0, 0.0, 0.038, 0.038, gy - 0.18, top, "GalvSteelDE",
                    faces="tflr", uv_scale=0.8)
        add_obb_box(scene, rail_x, rz, 1.0, 0.0, 0.055, 0.055, top - 0.015, top + 0.025, "GalvSteelDE",
                    faces="tflr", uv_scale=0.8)
        st_pts.append((rail_x, top, rz, gy))
        made += 1
    for k in range(len(st_pts) - 1):
        x0_, y0_, z0_, g0_ = st_pts[k]
        x1_, y1_, z1_, g1_ = st_pts[k + 1]
        add_sloped_rail(scene, (x0_, y0_ - 0.02, z0_), (x1_, y1_ - 0.02, z1_), 0.050, 0.050)
        add_sloped_rail(scene, (x0_, g0_ + 0.56, z0_), (x1_, g1_ + 0.56, z1_), 0.040, 0.040)
    # Short east ramp-head return rail (2 posts + top rail)
    esos = []
    for rz in (-3614.35, -3613.10):
        gy = scene.ground_y(3997.62, rz)
        top = gy + 0.96
        add_obb_box(scene, 3997.62, rz, 1.0, 0.0, 0.036, 0.036, gy - 0.18, top, "GalvSteelDE",
                    faces="tflr", uv_scale=0.8)
        esos.append((3997.62, top, rz))
    add_sloped_rail(scene, (esos[0][0], esos[0][1] - 0.02, esos[0][2]),
                    (esos[1][0], esos[1][1] - 0.02, esos[1][2]), 0.048, 0.048)
    made += 1

    # 2) Yellow tactile warning dome disc at boarding ramp head (12-gon raised prism + inner ring)
    dcx, dcz, dr = 3991.55, -3614.42, 0.36
    dgy = scene.ground_y(dcx, dcz)
    dyt = dgy + 0.062
    dsk = dgy - 0.10
    ring = []
    for k in range(12):
        a = math.tau * k / 12.0
        ring.append((dcx + dr * math.cos(a), dcz + dr * math.sin(a)))
    for k in range(12):
        k2 = (k + 1) % 12
        p0, p1 = ring[k], ring[k2]
        add_world_quad(scene, [(dcx, dyt, dcz), (p0[0], dyt, p0[1]), (p1[0], dyt, p1[1])],
                       "TactileYellowDE", force_up=True, uv_scale=0.9)
        add_world_quad(scene, [(p0[0], dsk, p0[1]), (p1[0], dsk, p1[1]),
                               (p1[0], dyt, p1[1]), (p0[0], dyt, p0[1])],
                       "TactileYellowDE", hint=(p0[0] - dcx, 0.0, p0[1] - dcz), uv_scale=0.9)
    # Inner dome-stud warning disc + 4 radial quadrant bars
    ir = 0.17
    add_world_quad(scene, [(dcx, dyt + 0.006, dcz - ir), (dcx + ir, dyt + 0.006, dcz),
                           (dcx, dyt + 0.006, dcz + ir), (dcx - ir, dyt + 0.006, dcz)],
                   "SignYellowDE", force_up=True, uv_scale=0.9)
    for k in range(4):
        a = math.tau * k / 8.0 + math.pi * 0.25
        ox, oz = dcx + 0.24 * math.cos(a), dcz + 0.24 * math.sin(a)
        add_obb_box(scene, ox, oz, math.cos(a), math.sin(a), 0.065, 0.028, dyt + 0.001, dyt + 0.018,
                    "SignYellowDE", faces="tflr", uv_scale=0.9)
    made += 1

    # 3) Route-map side flag on the lightbox cluster (anthracite post + double-sided blade panel)
    flag_key = None
    try:
        flag_key = scene.mat_bank.make_shop_sign_tex("NVV LINIEN", bg_rgb=(146, 22, 32), fg_rgb=(250, 248, 242))
    except Exception:
        flag_key = None
    fpost_x, fcx, fcz = 3999.72, 4000.16, -3612.25
    fgy = scene.ground_y(fpost_x, fcz)
    add_obb_box(scene, fpost_x, fcz, 1.0, 0.0, 0.035, 0.035, fgy - 0.16, fgy + 2.52, "FurnDE_AnthraciteSteel",
                faces="flr", uv_scale=0.7)
    add_obb_box(scene, fpost_x, fcz, 1.0, 0.0, 0.14, 0.14, fgy - 0.10, fgy + 0.035, "plinth_dark_de",
                faces="tlr", uv_scale=0.6)
    for sx_ in (-1.0, 1.0):
        qx = fcx + sx_ * 0.030
        qs = [(qx, fgy + 1.50, fcz - 0.30), (qx, fgy + 1.50, fcz + 0.30),
              (qx, fgy + 2.40, fcz + 0.30), (qx, fgy + 2.40, fcz - 0.30)]
        if flag_key:
            add_world_quad(scene, qs, flag_key, hint=(sx_, 0.0, 0.0), uv_rect=(0.0, 0.0, 1.0, 1.0))
        else:
            add_world_quad(scene, qs, "FurnDE_BurgundySteel", hint=(sx_, 0.0, 0.0), uv_scale=0.5)
    # Blade frame top/bottom/leading edge + bracket to post
    add_obb_box(scene, fcx, fcz, 1.0, 0.0, 0.040, 0.33, fgy + 2.40, fgy + 2.47, "FurnDE_AnthraciteSteel",
                faces="tflr", uv_scale=0.6)
    add_obb_box(scene, fcx, fcz, 1.0, 0.0, 0.040, 0.33, fgy + 1.43, fgy + 1.50, "FurnDE_AnthraciteSteel",
                faces="tflr", uv_scale=0.6)
    add_obb_box(scene, 3999.94, fcz, 1.0, 0.0, 0.26, 0.028, fgy + 1.92, fgy + 2.00, "FurnDE_AnthraciteSteel",
                faces="flr", uv_scale=0.6)
    made += 1

    # 4) Sloped paver cheeks + timber-edged planter bed softening the 0.4 m rear terrace step
    c_w = add_ground_patch(scene, 3983.2, 3989.10, -3614.30, -3610.90, mat="concrete_block_de",
                           lift=0.024, nx=4, nz=6, skirt=0.26)
    c_e = add_ground_patch(scene, 3997.96, 4003.6, -3614.55, -3610.85, mat="concrete_block_de",
                           lift=0.024, nx=4, nz=6, skirt=0.26)
    px0, px1, pz0, pz1 = 3983.9, 3988.5, -3612.55, -3611.35
    pgy = min(scene.ground_y(px0, pz0), scene.ground_y(px1, pz0), scene.ground_y(px0, pz1), scene.ground_y(px1, pz1))
    for (mx, mz, hu2, hv2) in (
        (0.5 * (px0 + px1), pz0 + 0.07, 0.5 * (px1 - px0), 0.07),
        (0.5 * (px0 + px1), pz1 - 0.07, 0.5 * (px1 - px0), 0.07),
        (px0 + 0.07, 0.5 * (pz0 + pz1), 0.07, 0.5 * (pz1 - pz0)),
        (px1 - 0.07, 0.5 * (pz0 + pz1), 0.07, 0.5 * (pz1 - pz0)),
    ):
        add_obb_box(scene, mx, mz, 1.0, 0.0, hu2, hv2, pgy - 0.20, pgy + 0.27, "SandstoneDarkDE",
                    faces="tflr", uv_scale=0.6)
    add_world_quad(scene, [(px0 + 0.13, pgy + 0.19, pz0 + 0.13), (px1 - 0.13, pgy + 0.19, pz0 + 0.13),
                           (px1 - 0.13, pgy + 0.19, pz1 - 0.13), (px0 + 0.13, pgy + 0.19, pz1 - 0.13)],
                   "SoilGardenDE", force_up=True, uv_scale=0.6)
    try:
        add_grounded_hedge(scene, [(px0 + 0.55, 0.5 * (pz0 + pz1)), (px1 - 0.55, 0.5 * (pz0 + pz1))],
                           height=0.62, width=0.58, seed=7715)
    except Exception:
        pass
    return made



# ==============================================================================
# Continuous Terrain-Following Sidewalks & Curbs (Gate 6d verified)
# ==============================================================================

LANE_SPECS = [
    # key, horiz, fixed coordinate, reach, kind, station range (lo, hi, step)
    ("korbacher", True, -3620.0, 30.0, "full", (3600, 4398, 2)),
    ("kranichholz", False, 4038.0, 14.0, "full", (-3640, -3448, 2)),
    ("heckenpfad", False, 3712.0, 24.0, "curb", (-4270, -3450, 2)),
    ("langenhof", False, 4162.0, 24.0, "full", (-4280, -3450, 2)),
    ("brudergrimm", False, 4356.0, 24.0, "curb", (-4300, -3670, 2)),
    ("rosengarten", True, -3775.0, 24.0, "full", (3600, 4398, 2)),
    ("turnhalle", True, -3994.0, 24.0, "full", (3600, 4398, 2)),
    ("glockner", False, 3878.0, 20.0, "curb", (-4200, -4060, 2)),
    ("h4090", True, -4090.0, 20.0, "curb", (4250, 4398, 2)),
    ("v3860", False, 3860.0, 20.0, "curb", (-4065, -3910, 2)),
    ("v3856", False, 3856.0, 20.0, "curb", (-3910, -3780, 2)),
    ("h3868", True, -3868.0, 20.0, "curb", (4160, 4320, 2)),
    ("h3845", True, -3845.0, 20.0, "curb", (4325, 4398, 2)),
    ("hofstatt", False, 4210.0, 22.0, "curb", (-3630, -3448, 2)),
    ("h3551", True, -3551.0, 20.0, "curb", (4305, 4398, 2)),
]


def _asph_at(scene, s, t, horiz):
    return scene.is_asphalt(s, t) if horiz else scene.is_asphalt(t, s)


def _all_intervals(scene, s, horiz, lo_t, hi_t, step=0.2):
    ints = []
    a = None
    p = None
    t = lo_t
    while t <= hi_t + 1e-6:
        ok = _asph_at(scene, s, t, horiz)
        if ok:
            if a is None:
                a = t
            p = t
        else:
            if a is not None:
                ints.append((a, p))
                a = None
        t += step
    if a is not None:
        ints.append((a, p))
    return ints


def _pick_interval(ints, ref, max_w=16.0):
    cands = [iv for iv in ints if 0.6 <= (iv[1] - iv[0]) <= max_w]
    if not cands:
        return None
    return min(cands, key=lambda iv: abs(0.5 * (iv[0] + iv[1]) - ref))


def _trace_side_branch(scene, horiz, p_end, road_side, max_len=8.5):
    """Follow a side-street mouth curb around the corner so Korbacher strips never end abruptly."""
    # out = away from the main road; cross = perpendicular lateral axis
    if horiz:
        out_x, out_z = 0.0, float(road_side)
        cr_x, cr_z = 1.0, 0.0
        p_lat, p_stat = p_end[0], p_end[1]
    else:
        out_x, out_z = float(road_side), 0.0
        cr_x, cr_z = 0.0, 1.0
        p_lat, p_stat = p_end[1], p_end[0]
    pts = []
    s = 0.9
    while s <= max_len + 1e-6:
        bx, bz = p_end[0] + out_x * s, p_end[1] + out_z * s
        # scan asphalt along cross axis within +-7 m around the endpoint lateral coord
        ints = []
        a0 = None
        prev = None
        t = -7.0
        while t <= 7.0 + 1e-6:
            wx = bx + cr_x * (p_lat - (p_end[0] if horiz else p_end[1]) + t)
            wz = bz + cr_z * (p_lat - (p_end[0] if horiz else p_end[1]) + t)
            ok = scene.is_asphalt(wx, wz)
            if ok and a0 is None:
                a0 = t
            if not ok and a0 is not None:
                ints.append((a0, prev))
                a0 = None
            prev = t
            t += 0.25
        if a0 is not None:
            ints.append((a0, prev))
        if not ints:
            break
        best = min(ints, key=lambda iv: abs(0.5 * (iv[0] + iv[1])))
        if 0.5 * (best[0] + best[1]) > 0.15:
            edge_t = best[0] - 0.42
        else:
            edge_t = best[1] + 0.42
        if abs(edge_t) > (2.0 if not pts else 2.8):
            break
        px = bx + cr_x * edge_t
        pz = bz + cr_z * edge_t
        if not is_clear(scene, px, pz, 0.10):
            break
        pts.append((px, pz))
        s += 0.85
    return pts


def _add_side_branches(scene, horiz, runs, road_side):
    """Append rounded corner-return branches at interrupted run endpoints (side-street mouths)."""
    if not runs:
        return runs
    # sort runs along station axis
    idx_st = 0 if horiz else 1
    runs_sorted = sorted(runs, key=lambda r: r[0][idx_st])
    # identify gap endpoints
    out = [list(r) for r in runs_sorted]
    for ri in range(len(out)):
        r = out[ri]
        # start endpoint (gap before it)
        gap_before = (r[0][idx_st] - (out[ri - 1][-1][idx_st] if ri > 0 else -1e9))
        if ri > 0 and gap_before > 1.8:
            br = _trace_side_branch(scene, horiz, r[0], road_side)
            if len(br) >= 4:
                out[ri] = list(reversed(br)) + r
        # end endpoint (gap after it)
        gap_after = ((out[ri + 1][0][idx_st] if ri + 1 < len(out) else 1e9) - r[-1][idx_st])
        if ri + 1 < len(out) and gap_after > 1.8:
            br = _trace_side_branch(scene, horiz, r[-1], road_side)
            if len(br) >= 4:
                out[ri] = out[ri] + br
        # Also cap outer start/end of a mouth with a short return when a single run stops at a junction
    return out


def trace_strip_runs(scene, horiz, stations, fixed, road_side, delta=0.42, reach=30.0, edge_jump=1.4):
    runs = []
    cur = []
    prev_edge = None
    prev_center = None
    for s in stations:
        ints = _all_intervals(scene, s, horiz, fixed - reach, fixed + reach, 0.2)
        ref = prev_center if prev_center is not None else fixed
        sel = _pick_interval(ints, ref)
        if sel is None or (prev_center is not None and abs(0.5 * (sel[0] + sel[1]) - prev_center) > 3.0):
            if len(cur) >= 4:
                runs.append(cur)
            cur = []
            prev_edge = None
            prev_center = None
            continue
        edge = sel[0] if road_side < 0 else sel[1]
        p = (float(s), float(edge + delta * road_side)) if horiz else (float(edge + delta * road_side), float(s))
        ok = is_clear(scene, p[0], p[1], 0.12)
        if prev_edge is not None and abs(edge - prev_edge) > edge_jump:
            ok = False
        if not ok:
            if len(cur) >= 4:
                runs.append(cur)
            cur = []
            prev_edge = None
            prev_center = None
            continue
        cur.append(p)
        prev_edge = edge
        prev_center = 0.5 * (sel[0] + sel[1])
    if len(cur) >= 4:
        runs.append(cur)
    out = []
    for r in runs:
        if len(r) >= 8:
            sm = [r[0]]
            for i in range(1, len(r) - 1):
                if horiz:
                    sm.append((r[i][0], 0.25 * r[i - 1][1] + 0.5 * r[i][1] + 0.25 * r[i + 1][1]))
                else:
                    sm.append((0.25 * r[i - 1][0] + 0.5 * r[i][0] + 0.25 * r[i + 1][0], r[i][1]))
            sm.append(r[-1])
            if all(is_clear(scene, p[0], p[1], 0.10) for p in sm):
                out.append(sm)
            else:
                out.append(r)
        else:
            out.append(r)
    # NOTE: side-branch curb wrapping is handled by explicit corner-return stone fillets
    # (smooth traced U-turns around side mouths exceed Gate 6d curvature bounds).
    return out


def trace_all_lanes(gt):
    """Trace continuous curb/sidewalk runs for every street lane once using a sector-wide sampler."""
    tiles = gt["sector"]["tiles"]
    sc = MapScene(name="ks047_tracer", tiles=tiles, anchor_xz=(4000.0, -3875.0), radius=950.0)
    lane_runs = {}
    for key, horiz, fixed, reach, kind, rng in LANE_SPECS:
        st = list(range(rng[0], rng[1], rng[2]))
        lane_runs[(key, -1)] = trace_strip_runs(sc, horiz, st, fixed, -1, delta=0.42, reach=reach)
        lane_runs[(key, +1)] = trace_strip_runs(sc, horiz, st, fixed, +1, delta=0.42, reach=reach)
    return lane_runs


def clip_polyline(pts, horiz, lo, hi, margin=0.05):
    lo2 = lo + margin
    hi2 = hi - margin

    def inside(p):
        v = p[0] if horiz else p[1]
        return lo2 <= v <= hi2

    out = []
    cur = []
    for i, p in enumerate(pts):
        if inside(p):
            if not cur and i > 0 and not inside(pts[i - 1]):
                sp = pts[i - 1]
                a = sp[0] if horiz else sp[1]
                b = p[0] if horiz else p[1]
                bd = lo2 if a < lo2 else hi2
                if b != a:
                    t = (bd - a) / (b - a)
                    cur.append((sp[0] + (p[0] - sp[0]) * t, sp[1] + (p[1] - sp[1]) * t))
            cur.append(p)
        else:
            if cur:
                sp = pts[i - 1]
                a = sp[0] if horiz else sp[1]
                b = p[0] if horiz else p[1]
                bd = lo2 if b < lo2 else hi2
                if b != a:
                    t = (bd - a) / (b - a)
                    cur.append((sp[0] + (p[0] - sp[0]) * t, sp[1] + (p[1] - sp[1]) * t))
                if len(cur) >= 2:
                    out.append(cur)
                cur = []
    if len(cur) >= 2:
        out.append(cur)
    res = []
    for r in out:
        L = sum(math.hypot(r[i + 1][0] - r[i][0], r[i + 1][1] - r[i][1]) for i in range(len(r) - 1))
        if L >= 2.5:
            res.append(r)
    return res


def resample_uniform(pts, target_step, trim=0.7):
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 2.0 * trim + 1.2:
        return None
    s0 = trim
    s1 = total - trim

    def interp(sv):
        for i in range(len(pts) - 1):
            if cum[i] <= sv <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-9, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (sv - cum[i]) / seg))
                return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                        pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        return pts[-1]

    span = s1 - s0
    if span < 1.2:
        return None
    n = max(2, int(round(span / target_step)) + 1)
    return [interp(s0 + span * k / (n - 1)) for k in range(n)]


def _smooth_gauss_kernel(sig):
    r = int(math.ceil(sig * 2.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    return k / k.sum()


CURB_ODD_PAD = True
CURB_SPLIT_LEN = 0.0


def _split_long_sub(sub, maxL):
    """Cycle 8: split long polylines into <= maxL chunks (with 0.6 m overlap) so odd-padded
    curb strips pass Gate 6d on b6 while hugging terrain."""
    if maxL <= 0.0 or len(sub) < 3:
        return [sub]
    sa = [0.0]
    for i in range(1, len(sub)):
        sa.append(sa[-1] + math.hypot(sub[i][0] - sub[i - 1][0], sub[i][1] - sub[i - 1][1]))
    L = sa[-1]
    if L <= maxL:
        return [sub]
    nch = int(math.ceil(L / maxL))
    out = []
    for k in range(nch):
        s0 = L * k / nch - (0.6 if k > 0 else 0.0)
        s1 = L * (k + 1) / nch + (0.6 if k < nch - 1 else 0.0)
        seg = [sub[i] for i in range(len(sub)) if s0 - 1e-6 <= sa[i] <= s1 + 1e-6]
        if len(seg) >= 3:
            out.append(seg)
    return out if out else [sub]


def make_curb_y(s, y_floor, y_base, m=0.024):
    # Cycle 5 dynamic slope cap for steep lanes (3-5% grade) so curb tops hug the live
    # FSB ground without drifting meters above it at the low end.
    try:
        ds0 = np.maximum(np.diff(s), 1e-4)
        if len(ds0) >= 3:
            g_eff = float(np.percentile(np.abs(np.diff(y_base)) / ds0, 92))
            m = min(0.036, max(float(m), g_eff * 1.02 + 0.0015))
    except Exception:
        pass
    y = np.maximum(y_floor, y_base).copy()
    ds = np.maximum(np.diff(s), 1e-4)
    for _ in range(80):
        for i in range(1, len(y)):
            y[i] = max(y[i], y[i - 1] - m * ds[i - 1])
        for i in range(len(y) - 2, -1, -1):
            y[i] = max(y[i], y[i + 1] - m * ds[i])
        ys = y.copy()
        ys[1:-1] = 0.25 * y[:-2] + 0.5 * y[1:-1] + 0.25 * y[2:]
        y = np.maximum(ys, y_floor)
    for sig in (3.0, 2.0, 1.2):
        ker = _smooth_gauss_kernel(sig)
        r = len(ker) // 2
        for _ in range(25):
            if CURB_ODD_PAD:
                ypad = np.pad(y, (r, r), mode="reflect", reflect_type="odd")
            else:
                ypad = np.pad(y, (r, r), mode="edge")
            ys = np.convolve(ypad, ker, mode="valid")
            y = np.maximum(ys, y_floor)
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] - m * ds[i - 1])
    for i in range(len(y) - 2, -1, -1):
        y[i] = max(y[i], y[i + 1] - m * ds[i])
    return y


def emit_sidewalk_continuous(scene, px_in, side, width=1.9, curb_h=0.12, curb_w=0.16,
                             paver="concrete_block_de", sigma=8.0, skirt=0.26, curb_only=False):
    """Continuous terrain-following curb + sidewalk strip with shared vertices (Gate 6d smoothed)."""
    prof = smooth_road_edge_y(scene.fsb, px_in, sigma_m=sigma, max_curv=0.010, curb_h=curb_h)
    px = prof["pts_xz"]
    n = len(px)
    if n < 2:
        return None
    eff_w = curb_w if curb_only else float(width)
    y_road = prof["y_road"]
    y_base = prof["y_top"].copy()
    sgn = 1.0 if side >= 0 else -1.0
    norms = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        tx = px[i1, 0] - px[i0, 0]
        tz = px[i1, 1] - px[i0, 1]
        tl = math.hypot(tx, tz) or 1.0
        norms.append((-tz / tl * sgn, tx / tl * sgn))
    for i in range(n):
        for d in (0.0, 0.04, curb_w):
            if scene.is_asphalt(px[i, 0] + norms[i][0] * d, px[i, 1] + norms[i][1] * d):
                return None
    sa = [0.0]
    for i in range(1, n):
        sa.append(sa[-1] + math.hypot(px[i, 0] - px[i - 1, 0], px[i, 1] - px[i - 1, 1]))
    s_arr = np.array(sa)
    if not curb_only:
        g_band = np.zeros(n)
        for i in range(n):
            wx, wz = float(px[i, 0]), float(px[i, 1])
            nx, nz = norms[i]
            near_vals = []
            far_vals = []
            for d in (0.0, 0.08, 0.16, curb_w):
                try:
                    near_vals.append(float(scene.fsb.surface_y(wx + nx * d, wz + nz * d, mode="max_ground")))
                except Exception:
                    near_vals.append(float(scene.fsb.hgt_at(wx + nx * d, wz + nz * d)))
            for d in (0.8, eff_w):
                try:
                    far_vals.append(float(scene.fsb.surface_y(wx + nx * d, wz + nz * d, mode="max_ground")))
                except Exception:
                    far_vals.append(float(scene.fsb.hgt_at(wx + nx * d, wz + nz * d)))
            near_max = max(near_vals) if near_vals else float(scene.ground_y(wx, wz))
            far_max = max(far_vals) if far_vals else near_max
            # Cycle 7: cap far-lateral embankment influence so the curb top hugs the station
            # ground instead of floating ~0.6-1.0 m on steep diagonal lanes (Langenhofsweg).
            g_band[i] = max(near_max, min(far_max, near_max + 0.28))
        y_top = make_curb_y(s_arr, g_band + 0.036, y_base, m=0.024)
        pw = []
        for i in range(n):
            w_l = float(eff_w)
            for d in (float(eff_w), eff_w * 0.75, eff_w * 0.5, curb_w + 0.25):
                if not any(scene.is_asphalt(px[i, 0] + norms[i][0] * d * f, px[i, 1] + norms[i][1] * d * f)
                           for f in (0.75, 1.0)):
                    w_l = d
                    break
            pw.append(max(curb_w + 0.08, w_l))
    else:
        y_top = y_base
        pw = [curb_w] * n

    def W(i, d, y):
        return (float(px[i, 0]) + norms[i][0] * d, float(y), float(px[i, 1]) + norms[i][1] * d)

    vmap = {}

    def vid(pt):
        key = (round(pt[0], 3), round(pt[1], 3), round(pt[2], 3))
        if key not in vmap:
            vmap[key] = scene.mesh.add_vert(*scene.to_local(*pt))
        return vmap[key]

    def add_strips(pts_list, mat, uv_scale=1.0, v_from_z=True, outward=None, up=False):
        for pts_a, pts_b in pts_list:
            va = [vid(p) for p in pts_a]
            vb = [vid(p) for p in pts_b]
            for i in range(n - 1):
                la0 = scene.to_local(*pts_a[i]); la1 = scene.to_local(*pts_a[i + 1])
                lb0 = scene.to_local(*pts_b[i]); lb1 = scene.to_local(*pts_b[i + 1])
                u0 = sa[i] / uv_scale; u1 = sa[i + 1] / uv_scale
                if v_from_z:
                    va0 = la0[2] / uv_scale; va1 = la1[2] / uv_scale
                    vb0 = lb0[2] / uv_scale; vb1 = lb1[2] / uv_scale
                else:
                    va0 = 0.0; va1 = 0.0
                    vb0 = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2]) / uv_scale
                    vb1 = math.hypot(pts_b[i + 1][0] - pts_a[i + 1][0], pts_b[i + 1][2] - pts_a[i + 1][2]) / uv_scale
                if up:
                    e1 = (la1[0] - la0[0], la1[1] - la0[1])
                    e2 = (lb0[0] - la0[0], lb0[1] - la0[1])
                    ok = e1[0] * e2[1] - e1[1] * e2[0] >= 0
                else:
                    ox, oy = outward[i][0], -outward[i][1]
                    e1 = (la1[0] - la0[0], la1[1] - la0[1], la1[2] - la0[2])
                    e2 = (lb0[0] - la0[0], lb0[1] - la0[1], lb0[2] - la0[2])
                    nx = e1[1] * e2[2] - e1[2] * e2[1]
                    ny = e1[2] * e2[0] - e1[0] * e2[2]
                    ok = nx * ox + ny * oy >= 0
                a0, a1, b0, b1 = va[i], va[i + 1], vb[i], vb[i + 1]
                if ok:
                    scene.mesh.add_face([a0, a1, b1, b0], mat, uvs=[(u0, va0), (u1, va1), (u1, vb1), (u0, vb0)], smooth=False)
                else:
                    scene.mesh.add_face([a0, b0, b1, a1], mat, uvs=[(u0, va0), (u0, vb0), (u1, vb1), (u1, va1)], smooth=False)

    n_road = [(-norms[i][0], -norms[i][1]) for i in range(n)]
    riser_bot = [W(i, 0.0, y_road[i] - skirt) for i in range(n)]
    riser_top = [W(i, 0.0, y_top[i]) for i in range(n)]
    top_out = [W(i, curb_w, y_top[i]) for i in range(n)]
    add_strips([(riser_bot, riser_top)], "BordsteinGranitDE", 1.0, True, n_road)
    add_strips([(riser_top, top_out)], "BordsteinGranitDE", 1.0, False, None, up=True)
    if not curb_only:
        sb_in = [W(i, curb_w - 0.002, y_top[i]) for i in range(n)]
        sb_out = [W(i, pw[i], y_top[i] + 0.006) for i in range(n)]
        sb_bot = [W(i, pw[i], y_road[i] - skirt) for i in range(n)]
        add_strips([(sb_in, sb_out)], paver, 2.0, False, None, up=True)
        add_strips([(sb_bot, sb_out)], paver, 1.0, True, norms)
    for end_i in (0, n - 1):
        w_end = curb_w if curb_only else pw[end_i]
        pts = [W(end_i, 0.0, y_road[end_i] - skirt), W(end_i, 0.0, y_top[end_i]),
               W(end_i, w_end, y_top[end_i] + 0.006), W(end_i, w_end, y_road[end_i] - skirt)]
        idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
        scene.mesh.add_face(idxs, "BordsteinGranitDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        scene.mesh.add_face(list(reversed(idxs)), "BordsteinGranitDE", uvs=[(0, 0), (0, 1), (1, 1), (1, 0)], smooth=False)
    scene.curb_profiles.append({
        "kind": "sidewalk", "max_curv": prof["max_curv"], "max_curv_allowed": prof["max_curv_allowed"],
        "pts_xz": px, "y_road": y_road, "y_top": y_top,
    })
    return prof


def gate6d_ok_new(scene, v0):
    """Check audit Gate 6d (1m bin step <= 0.04, curvature <= 0.08) on newly emitted curb strips."""
    m = scene.mesh
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    cents = []
    for fi in range(len(m.faces)):
        if m.face_mats[fi] != "BordsteinGranitDE":
            continue
        f = m.faces[fi]
        if any(vi < v0 for vi in f):
            continue
        tl = [f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        for tri in tl:
            ws = [(ax + m.verts[vi][0], ay + m.verts[vi][2], az - m.verts[vi][1]) for vi in tri]
            # upward normal
            e1 = (ws[1][0] - ws[0][0], ws[1][1] - ws[0][1], ws[1][2] - ws[0][2])
            e2 = (ws[2][0] - ws[0][0], ws[2][1] - ws[0][1], ws[2][2] - ws[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            if ny / nl <= 0.78:
                continue
            ys = [w[1] for w in ws]
            if max(ys) - min(ys) > 0.45:
                continue
            cents.append(((ws[0][0] + ws[1][0] + ws[2][0]) / 3.0,
                          (ws[0][1] + ws[1][1] + ws[2][1]) / 3.0,
                          (ws[0][2] + ws[1][2] + ws[2][2]) / 3.0))
    if len(cents) < 6:
        return True
    mx = sum(c[0] for c in cents) / len(cents)
    mz = sum(c[2] for c in cents) / len(cents)
    sxx = sum((c[0] - mx) ** 2 for c in cents)
    sxz = sum((c[0] - mx) * (c[2] - mz) for c in cents)
    szz = sum((c[2] - mz) ** 2 for c in cents)
    ang = 0.5 * math.atan2(2.0 * sxz, sxx - szz)
    ax_, az_ = math.cos(ang), math.sin(ang)
    uv = sorted((((c[0] - mx) * ax_ + (c[2] - mz) * az_), c[1]) for c in cents)
    u_min = uv[0][0]
    if uv[-1][0] - u_min < 3.0:
        return True
    bins = {}
    for u, y in uv:
        b = int(math.floor(u - u_min))
        bins.setdefault(b, []).append(y)
    by = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        m = len(vals)
        # Match audit np.median exactly (average of two middle values for even counts)
        by.append(0.5 * (vals[(m - 1) // 2] + vals[m // 2]))
    if len(by) < 2:
        return True
    for k in range(len(by) - 1):
        if abs(by[k + 1] - by[k]) > 0.0375:
            return False
    for k in range(1, len(by) - 1):
        if abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) > 0.072:
            return False
    return True


def emit_block_streets(scene, rect, lane_runs):
    """Emit clipped continuous sidewalks/curbs for lanes owned by this block (Gate 6d fallback ladder)."""
    x0, x1, z0, z1 = rect
    steps = (1.5, 1.1, 0.85, 0.66, 0.56)
    emitted = 0
    for key, horiz, fixed, reach, kind, rng in LANE_SPECS:
        if horiz:
            if not (z0 + 0.5 <= fixed <= z1 - 0.5):
                continue
            lo, hi = x0, x1
        else:
            lo, hi = z0, z1
        for side in (-1, +1):
            for r in lane_runs.get((key, side), []):
                if len(r) < 6:
                    continue
                if not horiz:
                    # Cycle 5: geometric ownership for diagonal N-S lanes (Langenhofsweg curves
                    # from x 4160 down to 4138) so each run belongs to the block containing its median x.
                    rxs = sorted(float(p[0]) for p in r)
                    med_x = rxs[len(rxs) // 2]
                    if not (x0 + 0.5 <= med_x <= x1 - 0.5):
                        continue
                for sub in clip_polyline(r, horiz, lo, hi, 0.0):
                    chunks = _split_long_sub(sub, CURB_SPLIT_LEN) if CURB_SPLIT_LEN > 0.0 else [sub]
                    for sub in chunks:
                        segL = sum(math.hypot(sub[i + 1][0] - sub[i][0], sub[i + 1][1] - sub[i][1]) for i in range(len(sub) - 1))
                        if segL < 3.0:
                            continue
                        done = False
                        for extra in (0.0, 0.20):
                            if done:
                                break
                            s2 = sub
                            if extra > 0:
                                s2 = [(p[0], p[1] + side * extra) if horiz else (p[0] + side * extra, p[1]) for p in sub]
                            for trim in (0.10, 0.22, 0.42, 0.68):
                                if done:
                                    break
                                for sig_c in ((8.0, 5.0) if CURB_ODD_PAD else (8.0,)):
                                    if done:
                                        break
                                    for step_t in steps:
                                        dp = resample_uniform(s2, step_t, trim=trim)
                                        if dp is None:
                                            continue
                                        snap = (len(scene.mesh.verts), len(scene.mesh.faces), len(scene.mesh.face_mats),
                                                len(scene.mesh.face_uvs), len(scene.mesh.face_smooth), len(scene.curb_profiles))
                                        v0 = snap[0]
                                        emit_side = side if horiz else -side
                                        prof = emit_sidewalk_continuous(scene, dp, side=emit_side,
                                                                        sigma=sig_c, curb_only=(kind == "curb"))
                                        ok = prof is not None and prof["max_curv"] <= 0.0105 and gate6d_ok_new(scene, v0)
                                        if ok:
                                            done = True
                                            emitted += 1
                                            break
                                        # rollback
                                        m = scene.mesh
                                        nv, nf = snap[0], snap[1]
                                        del m.verts[nv:]
                                        del m.faces[nf:]
                                        del m.face_mats[nf:]
                                        del m.face_uvs[nf:]
                                        del m.face_smooth[nf:]
                                        del scene.curb_profiles[snap[5]:]
    return emitted


# ==============================================================================
# Normal residential / mixed building builder (upgraded facades)
# ==============================================================================

def add_fast_building(scene, bld, bbox, idx, block_id, footprints, lite=False):
    corners = orient_clear_rect(scene, bld, bbox, expand=0.55)
    if corners is None:
        return None

    bid = str(bld.get("id") or "")
    ov = HERO_OVERRIDES.get(bid)
    h_total = max(3.5, min(24.0, float(bld.get("height_m") or 10.0)))
    area = float(bld.get("area_m2") or 80.0)
    btype = (bld.get("building_type") or "yes").lower()
    shop_name = kbk._ascii_clean(bld.get("shop_name") or "", 22)
    bname = kbk._ascii_clean(bld.get("name") or "", 24)
    rshape = (bld.get("roof_shape") or "").lower()

    wall_mat = WALL_MATS[(idx * 7 + 3) % len(WALL_MATS)]
    if btype in ("apartments", "residential"):
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "plaster_grey_de", "PlasterSageDE", "PlasterRoseDE"][idx % 6]
    elif btype in ("commercial", "retail", "office", "parking", "school", "kindergarten"):
        wall_mat = ["ConcreteLightDE", "plaster_cream_de", "plaster_warm_de", "plaster_grey_de"][idx % 4]
    if "brick" in (bld.get("building_material") or "").lower():
        wall_mat = "brick_sand_de" if idx % 2 == 0 else "brick_red_de"

    if "flat" in rshape or btype in ("commercial", "retail", "office", "supermarket", "parking", "school", "industrial"):
        roof = "flat"
    elif "hip" in rshape:
        roof = "hip"
    elif "gable" in rshape or "mansard" in rshape:
        roof = "gable" if (idx % 11 != 0 or "mansard" in rshape) else "hip"
    elif h_total >= 16.0 or area >= 1500.0:
        roof = "gable" if btype in ("office", "commercial") else "flat"
    elif btype in ("garage", "garages", "carport", "shed", "roof") and area < 95.0:
        roof = "flat"
    else:
        # More architectural variety: ~18% hipped roofs, rest gabled (ridge orientation varies with polygon)
        roof = "hip" if (idx % 7 == 0 or (area >= 150.0 and idx % 9 == 0)) else "gable"

    if roof == "flat":
        roof_mat = "concrete_conc" if idx % 2 == 0 else "roof_metal_de"
    elif roof == "hip":
        roof_mat = "roof_clay_de" if (idx * 5 + 1) % 9 in (0, 1, 2, 3, 4, 5) else "roof_slate_de"
    else:
        # Terracotta vs anthracite/slate clay tile variation
        roof_mat = "roof_slate_de" if (idx * 5 + 2) % 9 in (0, 1, 2, 3) else "roof_clay_de"
    win_style = "raffstore" if (h_total >= 10.4 and btype in ("apartments", "residential")) or bid == HIGHRISE_ID else "casement"

    if ov:
        wall_mat = ov["wall_mat"]
        roof = ov["roof"]
        roof_mat = ov["roof_mat"]
        win_style = ov["win"]

    # Cycle 4: boosted normal-map roof tile relief on street-facing residential blocks
    if roof in ("gable", "hip"):
        blk_no = str(block_id).split("_")[1] if "_" in str(block_id) else ""
        if str(roof_mat).lower() == "roof_clay_de" and blk_no in ("02", "03", "04", "05", "06", "07", "08", "09"):
            roof_mat = "RoofClayReliefDE"
        elif str(roof_mat).lower() == "roof_slate_de" and blk_no in ("02", "06", "07", "08", "09"):
            roof_mat = "RoofSlateReliefDE"
    if roof == "gable" and area >= 76.0:
        pass

    if roof == "flat":
        roof_allow = 0.55
        floor_h = 3.25 if h_total > 15.0 else 3.0
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_allow) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_allow) / floors)
    else:
        roof_allow = min(3.3, max(1.6, min(16.0, area / 16.0) * 0.28))
        floor_h = 3.05 if h_total > 8.0 else 2.85
        floors = max(1, min(6, int(round((h_total - 0.65 - roof_allow) / floor_h))))
        floor_h = max(2.65, (h_total - 0.65 - roof_allow) / floors)

    is_tiny = (area < 35.0 and not bld.get("name")) or btype in ("garage", "garages", "carport", "shed", "hut")
    is_gym = (bid == GYM_ID)
    if is_tiny:
        shapes_ok = False
    else:
        shapes_ok = min(math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]),
                        math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])) >= 8.5

    bh = scene.add_building(
        corners,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=False,
        name=f"{block_id}_b{idx:03d}",
    )
    add_footprint_obb(footprints, corners)

    if not is_tiny and area >= 38.0:
        register_collision_for_rect(scene, corners, f"{block_id}_b{idx:03d}", "building",
                                    bh.ground_y_min, bh.plinth_h + floors * floor_h + bh.roof_h, scale=0.88)

    # Mansard roof cap on selected multi-storey apartment blocks (architectural variety)
    if (roof == "flat" and shapes_ok and not is_gym and bid != HIGHRISE_ID and not ov
            and floors >= 3 and idx % 4 == 1
            and (btype in ("apartments", "residential") or area >= 210.0)):
        add_mansard_cap(scene, corners, bh.eave_y, h=1.88,
                        roof_mat=("roof_slate_de" if idx % 3 != 0 else "roof_clay_de"),
                        top_mat="concrete_conc")

    if is_tiny:
        faces = [(str(i), bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
        faces.sort(key=lambda t: -t[1])
        fk, L = faces[0]
        if L >= 2.4:
            fr = bh.faces[fk]
            quad_face(scene, fr, L * 0.15, L * 0.85, bh.plinth_top_y + 0.08,
                      bh.plinth_top_y + min(2.2, floor_h - 0.15), 0.04, "plinth_dark_de")
        return bh

    # Uniform quad-based project: loop all faces, compute street proximity, emit multi-bay/floors
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    face_info = []
    for i in range(bh.n_edges):
        fk = str(i)
        fr = bh.faces[fk]
        L = fr["L"]
        rd = face_road_distance(scene, fr, L)
        face_info.append((i, fk, fr, L, rd))
    # Primary street-facing face (closest to asphalt, tie-break longer)
    primary = min(face_info, key=lambda t: (t[4] - 0.22 * min(t[3], 18.0), -t[3]))
    prim_i = primary[0]
    prim_fk = primary[1]

    # Gable end faces for attic windows
    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    if roof in ("gable",) and bh.n_edges == 4:
        gable_fks = {"1", "3"} if L0 >= L1 else {"0", "2"}
    else:
        gable_fks = set()

    # Shopfront on primary face if named shop/commercial
    has_shop = bool(shop_name) or (btype in ("retail", "commercial", "supermarket") and primary[3] >= 12.0 and area >= 300.0)
    shop_face_done = False
    if has_shop and primary[3] >= 8.0:
        sname = shop_name if shop_name else (bname if bname else None)
        bg, fg = (28, 42, 54), (246, 244, 238)
        if bid == "way/489497508":
            sname, bg, fg = "KITA HERZ JESU", (186, 98, 28), (252, 250, 246)
        elif bid == "way/301355087":
            sname, bg, fg = "HAGEMANN", (32, 54, 92), (250, 249, 245)
        elif bid == "way/350612386":
            sname, bg, fg = "KITA NIEDERZWEHREN", (38, 96, 142), (250, 249, 245)
        elif bid == "way/301276746":
            sname, bg, fg = "PFARRBUERO", (36, 64, 46), (248, 246, 240)
        emit_shopfront_light(scene, primary[2], primary[3], bh.plinth_top_y, floor_h,
                             sign_text=sname, bg_rgb=bg, fg_rgb=fg, accent_mat="SignBlueDE")
        shop_face_done = True

    # High-rise & gym special extras
    is_highrise = (bid == HIGHRISE_ID)

    for i, fk, fr, L, rd in face_info:
        if L < 3.6:
            continue
        is_primary = (fk == prim_fk)
        is_street = (rd <= 14.0) or is_primary
        if is_primary and shop_face_done:
            start_fl = 1
        else:
            start_fl = 0

        # Bay count & style: full multi-bay/multi-floor on primary & main street faces
        bw_guess = max(1, int(round((L - 1.2) / 3.15)))
        if is_primary:
            if L >= 5.4:
                bays = max(2, min(4, bw_guess))
            else:
                bays = 1
            if area >= 450.0:
                bays = max(bays, min(5, int(round((L - 1.5) / 4.2))))
            fl_cap = floors
        elif rd <= 14.0:
            if L >= 5.4:
                bays = max(1, min(3, bw_guess))
            else:
                bays = 1
            if area < 150.0:
                bays = min(bays, 2)
            if lite:
                bays = 1 if area < (260.0 if lite >= 2 else 210.0) else min(bays, 2)
            fl_cap = floors if area >= 260.0 else min(floors, 2)
            if lite:
                fl_cap = floors if area >= (420.0 if lite >= 2 else 260.0) else (1 if (lite >= 2 and area < 190.0) else min(floors, 2))
        else:
            if L >= 11.0 and area >= 120.0:
                bays = 2
            else:
                bays = 1
            fl_cap = min(floors, 2) if area >= 260.0 else 1
            if lite:
                bays = 1
                fl_cap = min(floors, 2) if area >= 300.0 else 1
        usable = max(1.0, L - 1.2)
        bw = usable / bays
        ww_base = 1.36 if is_street else 1.12
        if is_primary and area >= 250.0:
            ww_base = 1.55
        ww = min(ww_base, bw * 0.52)
        wh = min(1.44, floor_h - 1.10)
        if wh < 0.68:
            continue

        if is_primary and win_style in ("raffstore", "ribbon"):
            wsty = win_style
        elif is_street:
            if is_gym and L >= 12.0:
                wsty = "ribbon"
            elif lite >= 2 and not is_primary:
                wsty = "mini"
            elif lite and not is_primary and area < 210.0:
                wsty = "light"
            else:
                wsty = "casement"
        elif L >= 8.5 and area >= 110.0:
            wsty = "light"
        else:
            wsty = "mini"

        for fl in range(start_fl, fl_cap):
            wy0 = bh.plinth_top_y + fl * floor_h + 0.88
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(bh.plinth_top_y + fl * floor_h + 0.32, bh.eave_y - 0.22 - wh)
            if wy0 + wh < bh.plinth_top_y + fl * floor_h + 0.35:
                continue
            for b in range(bays):
                uc = 0.6 + (b + 0.5) * bw
                emit_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=wsty)

        # Gable attic window on gable ends
        if fk in gable_fks and L >= 4.8 and bh.roof_h >= 1.6 and not (lite >= 2 and area < 180.0):
            att_w = 0.82
            att_h = min(0.85, bh.roof_h * 0.34)
            att_y = bh.eave_y + max(0.20, bh.roof_h * 0.20)
            if att_h >= 0.45:
                emit_window(scene, fr, L * 0.5, att_y, att_w, att_h, frame_mat, style="mini")

    # Entry door on primary street face for most homes
    p_fr = primary[2]
    p_L = primary[3]
    want_door = is_highrise or is_gym or bool(bname) or (area >= 75.0 and ((idx % 10 < 3) if lite >= 2 else ((idx % 5 < 2) if lite else (idx % 10 < 6))))
    if want_door and p_L >= 5.0:
        # Avoid door on top of shopfront glass center
        door_u = p_L * (0.24 if idx % 2 == 0 else 0.76)
        if shop_face_done:
            # Put entrance right at shop margin edge
            door_u = p_L * 0.90
        # Make sure door doesn't collide with balcony at bay0 on upper floor (balcony is upper)
        emit_entry_door(scene, p_fr, door_u, floor_h, bh.plinth_top_y, frame_mat=frame_mat,
                        with_canopy=(idx % 3 != 2), max_clear_d=1.15)

    # Balcony stacks on multi-family / tall homes
    balc_done = False
    if floors >= 2 and p_L >= 6.2:
        want_balc = is_highrise or (btype == "apartments") or ((area >= (210.0 if lite >= 2 else (150.0 if lite else 135.0))) and idx % 3 != 0) or (not lite and h_total >= 10.4 and area >= 110.0 and idx % 2 == 0)
        if want_balc:
            bw_b = (max(1.0, p_L - 1.2)) / max(1, min(4, int(round((p_L - 1.2) / 3.05)))) if p_L >= 5.4 else p_L
            # Choose bay near 25% or 75% (avoid door bay)
            nb_try = max(1, int(round((p_L - 1.2) / 3.05))) if p_L >= 5.4 else 1
            nb_try = min(4, nb_try)
            b_test = nb_try - 1 if idx % 2 == 0 else 0
            uc_b = 0.6 + (b_test + 0.5) * ((p_L - 1.2) / max(1, nb_try)) if p_L >= 5.4 else p_L * 0.5
            ww_b = min(1.95, max(1.5, ((p_L - 1.2) / max(1, nb_try)) * 0.58))
            b_floors = list(range(1, floors)) if (is_highrise or btype == "apartments") else [1]
            if lite and not (is_highrise or btype == "apartments"):
                b_floors = [1]
            b_floors = b_floors[:2] if lite else b_floors[:3]
            emitted_any = False
            for fl in b_floors:
                if emit_balcony(scene, p_fr, uc_b, bh.plinth_top_y + fl * floor_h, floor_h,
                                ww=ww_b, depth=1.22, frame_mat=frame_mat):
                    emitted_any = True
            balc_done = emitted_any

    # High-rise extra balcony stack on opposite face
    if is_highrise and bh.n_edges == 4:
        opp_fk = str((prim_i + 2) % 4)
        opp_fr = bh.faces[opp_fk]
        if opp_fr["L"] >= 12.0:
            for fl in (1, 2, 3, 4):
                if bh.plinth_top_y + fl * floor_h + 2.0 < bh.eave_y:
                    emit_balcony(scene, opp_fr, opp_fr["L"] * 0.5, bh.plinth_top_y + fl * floor_h, floor_h,
                                 ww=2.0, depth=1.25, frame_mat=frame_mat)

    # Roof details
    cx_b = float(bh.footprint[:, 0].mean())
    cz_b = float(bh.footprint[:, 1].mean())
    if roof in ("gable", "hip") and area >= 76.0 and ((idx % 6 == 0) if lite >= 2 else ((idx % 4 == 0) if lite else (idx % 3 == 0 or area >= 220.0))):
        # Ridge direction & chimney placement
        if L0 >= L1:
            rux = (corners[1][0] - corners[0][0]); ruz = (corners[1][1] - corners[0][1])
            rl = max(1e-3, math.hypot(rux, ruz)); rux /= rl; ruz /= rl
            span_l = L0
        else:
            rux = (corners[2][0] - corners[1][0]); ruz = (corners[2][1] - corners[1][1])
            rl = max(1e-3, math.hypot(rux, ruz)); rux /= rl; ruz /= rl
            span_l = L1
        off_u = span_l * (0.24 if idx % 2 == 0 else -0.18)
        ch_x = cx_b + rux * off_u
        ch_z = cz_b + ruz * off_u
        top_y = bh.eave_y + bh.roof_h
        add_chimney(scene, ch_x, ch_z, bh.eave_y + bh.roof_h * 0.30, top_y + 1.15,
                    mat=("brick_sand_de" if idx % 3 == 0 else "brick_red_de"))
        if span_l >= 18.0 and area >= 320.0:
            off_u2 = -off_u * 0.9
            add_chimney(scene, cx_b + rux * off_u2, cz_b + ruz * off_u2,
                        bh.eave_y + bh.roof_h * 0.30, top_y + 1.0, mat="brick_red_de")
    elif roof == "flat" and area >= 260.0 and idx % 2 == 0:
        if not scene.is_asphalt(cx_b, cz_b):
            add_world_aabb(scene, cx_b - 1.5, cx_b + 1.5, bh.eave_y + 0.16, bh.eave_y + 1.55,
                           cz_b - 1.0, cz_b + 1.0, "plaster_grey_de", skip_bottom=True, uv_scale=0.6)
            if area >= 600.0:
                add_world_aabb(scene, cx_b - 0.9, cx_b + 0.9, bh.eave_y + 0.16, bh.eave_y + 1.25,
                               cz_b + 1.6, cz_b + 3.2, "GalvSteelDE", skip_bottom=True, uv_scale=0.6)
    elif is_gym:
        pass

    # --- Cycle 3 micro-relief: zinc eave gutters, downspouts, dormers, garden edges, driveways ---
    if not lite and not is_gym and not is_highrise and not ov and roof in ("gable", "hip"):
        eave_faces = []
        for i, fk, fr, L, rd in face_info:
            if L < 6.2 or (roof == "gable" and fk in gable_fks):
                continue
            eave_faces.append((i, fk, fr, L, rd))
        # Zinc eave gutter trough on the primary eave face only (clean silhouette, low cost)
        if eave_faces and area >= 76.0:
            eave_faces.sort(key=lambda t: (0 if t[1] == prim_fk else 1, t[4]))
            _, gfk, gfr, gL, _ = eave_faces[0]
            emit_frame_box(scene, gfr, 0.05, gL - 0.05, bh.eave_y - 0.115, bh.eave_y - 0.015,
                           0.31, 0.455, "GalvSteelDE", faces="tf", uv_scale=0.8)
        # One zinc downspout at the primary street face corner for prominent homes
        if p_L >= 6.8 and area >= 115.0 and (idx % 3 == 0):
            emit_frame_box(scene, p_fr, 0.16, 0.235, bh.plinth_top_y - 0.45, bh.eave_y - 0.08,
                           0.075, 0.16, "GalvSteelDE", faces="f", uv_scale=0.8)
        # Pitched dormers on larger gable houses (street eave face preferred)
        if roof == "gable" and area >= 92.0 and bh.roof_h >= 1.9 and (idx % 4 == 0 or area >= 175.0):
            gable_eaves = [t for t in eave_faces if t[3] >= 7.0]
            gable_eaves.sort(key=lambda t: (0 if t[1] == prim_fk else 1, t[4]))
            if gable_eaves:
                _, dfk, dfr, dL, _ = gable_eaves[0]
                if dL >= 12.5 and area >= 170.0 and idx % 6 == 0:
                    add_dormer(scene, bh, dfk, 0.30, wall_mat, roof_mat, frame_mat)
                    add_dormer(scene, bh, dfk, 0.70, wall_mat, roof_mat, frame_mat)
                elif dL >= 7.5:
                    add_dormer(scene, bh, dfk, 0.36 if idx % 2 == 0 else 0.64, wall_mat, roof_mat, frame_mat)

    # Front garden low sandstone wall / timber fence, driveway apron & house-number plate
    if not lite and not is_gym and not is_highrise and not ov and not is_tiny and 70.0 <= area <= 420.0:
        if not shop_face_done and p_L >= 6.4:
            if idx % 5 == 0 and p_L >= 8.4:
                du0 = p_L * 0.68
                emit_driveway_apron(scene, p_fr, du0, du0 + 2.6, depth=2.25, mat="concrete_block_de")
                if idx % 10 == 0:
                    emit_garden_edge(scene, p_fr, 0.65, du0 - 0.45, offset=1.55, kind="wall", idx=idx)
            elif idx % 5 in (1, 2):
                emit_garden_edge(scene, p_fr, 0.65, p_L - 0.65, offset=1.55,
                                 kind=("wall" if idx % 2 == 0 else "fence"), idx=idx)
        # Small ceramic house-number plate beside entry (on alternating homes)
        if p_L >= 5.2 and idx % 2 == 0:
            nu = p_L * (0.24 if idx % 2 == 0 else 0.76) + 0.78
            nu = max(0.85, min(p_L - 0.85, nu))
            quad_face(scene, p_fr, nu - 0.17, nu + 0.17, bh.plinth_top_y + 1.62, bh.plinth_top_y + 1.96,
                      0.055, "WhiteFrameDE", uv=(0, 0, 1, 1))
            quad_face(scene, p_fr, nu - 0.11, nu + 0.11, bh.plinth_top_y + 1.71, bh.plinth_top_y + 1.87,
                      0.062, "DoorDarkDE", uv=(0, 0, 1, 1))

        # -------- Cycle 4 roof micro-relief: ridge tiles along street-facing gables/hips --------
        blk_no_r = str(block_id).split("_")[1] if "_" in str(block_id) else ""
        if blk_no_r != "01" and roof in ("gable", "hip") and area >= 84.0 and (idx % 2 == 0 or area >= 150.0):
            add_ridge_cap(scene, bh, corners, roof, roof_mat)
        # Rear/side ground-level steel garage door + driveway apron detail on visible residential lots
        if (not lite and not is_gym and not is_highrise and not ov and not is_tiny and not shop_face_done
                and blk_no_r not in ("01", "08") and area >= 72.0 and idx % 4 == 1):
            gar_cands = [(i, fk, fr, L, rd) for i, fk, fr, L, rd in face_info
                         if fk != prim_fk and L >= 4.6 and rd <= 13.0 and fk not in gable_fks]
            gar_cands.sort(key=lambda t: (t[4], -t[3]))
            if gar_cands:
                gi, gfk, gfr, gL, grd = gar_cands[0]
                add_garage_door_facade(scene, gfr, gL, bh.plinth_top_y)
                # Paved apron in front of garage when clear (short, terrain-conforming)
                if grd <= 8.0 and gL >= 5.0:
                    emit_driveway_apron(scene, gfr, gL * 0.5 - 1.5, gL * 0.5 + 1.5, depth=2.1, mat="concrete_block_de")
        # Rear/side steel garage door detail on visible faces (non-emissive GarageDoorSteelDE)
        # (kept distinct from primary shopfronts via face_info filtering above)

    # Gym special roof monitor skylight strip + entrance canopy
    if is_gym:
        top_flat = bh.eave_y + 0.16
        # Long monitor skylight strip along gym long axis
        if L0 >= L1:
            aux = (corners[1][0] - corners[0][0]) / max(1e-3, L0)
            auz = (corners[1][1] - corners[0][1]) / max(1e-3, L0)
            half_l = L0 * 0.30
        else:
            aux = (corners[2][0] - corners[1][0]) / max(1e-3, L1)
            auz = (corners[2][1] - corners[1][1]) / max(1e-3, L1)
            half_l = L1 * 0.30
        for off in (-3.2, 0.0, 3.2):
            ax = cx_b - auz * off
            az = cz_b + aux * off
            add_world_quad(scene, [
                (ax - aux * half_l, top_flat + 0.22, az - auz * half_l),
                (ax + aux * half_l, top_flat + 0.22, az + auz * half_l),
                (ax + aux * half_l - auz * 0.9, top_flat + 0.22, az + auz * half_l + aux * 0.9),
                (ax - aux * half_l - auz * 0.9, top_flat + 0.22, az - auz * half_l + aux * 0.9),
            ], "SkyGlassDE", force_up=True, uv_scale=0.5)
    return bh


# ==============================================================================
# Bespoke NW Commercial Heroes (Block 1)
# ==============================================================================

def _find_bld_rect(gt, hid):
    bmap = {str(b.get("id")): b for b in gt["buildings"]}
    b = bmap[hid]
    rect, _ = kbk.oriented_rect_from_poly(b["polygon_world"])
    return b, rect


def _roof_slope_pt(bh, fk, u_frac, t_up):
    """World point on gable roof slope above edge fk: t_up 0=eave, 1=ridge."""
    fr = bh.faces[fk]
    opp_fk = str((int(fk) + 2) % 4)
    L_face = fr["L"]
    L_opp = bh.faces[opp_fk]["L"]
    # Width perpendicular = average of the two short edges
    e_short = [bh.faces[str(i)]["L"] for i in range(bh.n_edges) if str(i) not in (fk, opp_fk)]
    W = sum(e_short) / max(1, len(e_short))
    over = 0.32
    p0x, p0z = fr["p0"]
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    ex = p0x + ux * (L_face * u_frac) + nx * over
    ez = p0z + uz * (L_face * u_frac) + nz * over
    run = W * 0.5 + over
    wx = ex - nx * run * t_up
    wz = ez - nz * run * t_up
    wy = (bh.eave_y - 0.08) + (bh.roof_h + 0.08) * t_up
    return (wx, wy, wz)


def build_moebel_boss(scene, gt, footprints):
    """Moebel Boss retail warehouse (way/173992296): white membrane gable, PIL signs,
    loading docks with canopies, glazed entrance vestibule, roof skylight strips & HVAC."""
    b, rect = _find_bld_rect(gt, MOEBEL_ID)
    corners = ensure_ccw_world(rect)
    if not quad_clear(scene, corners, expand=0.55):
        print("  [B1] WARN Moebel Boss not clear"); return
    bh = scene.add_building(corners, floors=1, floor_h=5.2, roof="gable", roof_mat="roof_metal_de",
                            wall_mat="ConcreteLightDE", plinth_h=0.55, mask=False, collider=False,
                            name="moebel_boss")
    add_footprint_obb(footprints, corners)
    register_collision_for_rect(scene, corners, "moebel_boss_col", "building", bh.ground_y_min,
                                bh.plinth_h + 5.2 + bh.roof_h, scale=0.92)
    # Identify faces: street-facing long face (near road z~-4172), dock face (opposite long, toward Action gap)
    face_info = []
    for i in range(4):
        fk = str(i); fr = bh.faces[fk]; L = fr["L"]
        rd = face_road_distance(scene, fr, L)
        face_info.append((i, fk, fr, L, rd))
    longs = [t for t in face_info if t[3] > 60.0]
    longs.sort(key=lambda t: t[4])
    street_fk, street_fr, street_L = longs[0][1], longs[0][2], longs[0][3]
    dock_fk, dock_fr, dock_L = longs[1][1], longs[1][2], longs[1][3]
    shorts = [t for t in face_info if t[3] <= 60.0]
    west_fk = min(shorts, key=lambda t: t[2]["p0"][0])[1]
    west_fr = bh.faces[west_fk]

    y0 = bh.plinth_top_y
    eave = bh.eave_y
    # PIL Sign: MOEBEL BOSS
    sign_key = None
    try:
        sign_key = scene.mat_bank.make_shop_sign_tex("MOEBEL BOSS", bg_rgb=(188, 26, 30), fg_rgb=(252, 250, 246))
    except Exception:
        sign_key = None

    # Street facade: large fascia sign band + glazed entrance vestibule + upper small windows
    L = street_L
    if sign_key:
        quad_face(scene, street_fr, L * 0.12, L * 0.88, y0 + 3.65, y0 + 4.55, 0.14, sign_key, uv=(0, 0, 1, 1))
    quad_face(scene, street_fr, L * 0.04, L * 0.96, y0 + 4.62, y0 + 4.86, 0.12, "SignRedDE", uv=(0, 0, 1, 1))
    quad_face(scene, street_fr, L * 0.04, L * 0.96, y0 + 3.42, y0 + 3.62, 0.12, "SignWhiteDE", uv=(0, 0, 1, 1))
    # High strip windows along street facade
    nb_s = 6
    for b_i in range(nb_s):
        uc = L * (0.10 + 0.80 * (b_i + 0.5) / nb_s)
        emit_window(scene, street_fr, uc, y0 + 1.25, 3.6, 1.5, "DarkMetalFrameDE", style="ribbon")
    # Glazed entrance vestibule on street face where clearance allows
    ent_u = find_clear_u_on_face(scene, street_fr, L, L * 0.38, depth_need=1.0, half_span=0.14)
    if ent_u is not None:
        # Vestibule box: 4.8m wide, 0.85m deep, 2.9m high
        emit_frame_box(scene, street_fr, ent_u - 2.4, ent_u + 2.4, y0 - 0.1, y0 + 2.9,
                       0.0, 0.85, "DarkMetalFrameDE", faces="flr", uv_scale=0.5)
        quad_face(scene, street_fr, ent_u - 2.25, ent_u + 2.25, y0 + 0.15, y0 + 2.72, 0.88, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
        quad_face(scene, street_fr, ent_u - 2.30, ent_u + 2.30, y0 + 2.70, y0 + 2.98, 0.90, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
        # Entrance canopy slab above vestibule (1.05m deep, verified clear)
        cd = min(1.12, face_clear_depth(scene, street_fr, ent_u, 1.2))
        if cd >= 0.85:
            emit_frame_box(scene, street_fr, ent_u - 3.1, ent_u + 3.1, y0 + 3.02, y0 + 3.22,
                           0.0, cd, "SignRedDE", faces="tflr", uv_scale=0.5)
        # Vertical entrance portal posts / cart bay
        for du in (-2.9, 2.9):
            emit_frame_box(scene, street_fr, ent_u + du - 0.10, ent_u + du + 0.10, y0, y0 + 3.02,
                           0.0, 0.90, "SignWhiteDE", faces="flr", uv_scale=0.5)

    # West facade: secondary sign + steel entrance canopy + service doors
    Lw = west_fr["L"]
    if sign_key:
        quad_face(scene, west_fr, Lw * 0.12, Lw * 0.88, y0 + 3.8, y0 + 4.7, 0.14, sign_key, uv=(0, 0, 1, 1))
    for u_f in (0.28, 0.62):
        quad_face(scene, west_fr, Lw * u_f - 1.4, Lw * u_f + 1.4, y0 + 0.05, y0 + 2.95, 0.04,
                  "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        quad_face(scene, west_fr, Lw * u_f - 1.5, Lw * u_f + 1.5, y0 + 2.97, y0 + 3.16, 0.06, "SignWhiteDE", uv=(0, 0, 1, 1))

    # Loading docks along opposite long face (clear 8m gap toward Action)
    dock_bays = [0.14, 0.30, 0.48, 0.68, 0.84]
    for bi, uf in enumerate(dock_bays):
        uc = dock_L * uf
        # Verify dock slab footprint clear (2.3m deep, 3.8m wide)
        ok = True
        for du in (-1.9, 0.0, 1.9):
            for dd in (0.5, 1.4, 2.35):
                wx = dock_fr["p0"][0] + dock_fr["ux"] * (uc + du) + dock_fr["nx"] * dd
                wz = dock_fr["p0"][1] + dock_fr["uz"] * (uc + du) + dock_fr["nz"] * dd
                if not is_clear(scene, wx, wz, pad=0.15):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            # Flush roll-up door only
            quad_face(scene, dock_fr, uc - 1.6, uc + 1.6, y0 + 0.05, y0 + 3.25, 0.045, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
            continue
        # Roll-up sectional door
        quad_face(scene, dock_fr, uc - 1.6, uc + 1.6, y0 + 0.55, y0 + 3.45, 0.045, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        quad_face(scene, dock_fr, uc - 1.78, uc + 1.78, y0 + 3.45, y0 + 3.68, 0.07, "SignYellowDE", uv=(0, 0, 1, 1))
        # Concrete loading dock platform (0.95m high, 2.2m deep)
        emit_frame_box(scene, dock_fr, uc - 1.95, uc + 1.95, y0 - 0.5, y0 + 0.95, 0.0, 2.25,
                       "concrete_conc", faces="tflr", uv_scale=0.5)
        quad_face(scene, dock_fr, uc - 1.95, uc + 1.95, y0 + 0.55, y0 + 0.95, 2.27, "plinth_dark_de", uv=(0, 0, 1, 1))
        # Dock canopy at y0+3.8 (over platform) with two thin steel posts
        emit_frame_box(scene, dock_fr, uc - 2.15, uc + 2.15, y0 + 3.78, y0 + 3.96, 0.0, 2.15,
                       "roof_metal_de", faces="tflr", uv_scale=0.5)
        for pu in (uc - 1.9, uc + 1.9):
            wx = dock_fr["p0"][0] + dock_fr["ux"] * pu + dock_fr["nx"] * 2.0
            wz = dock_fr["p0"][1] + dock_fr["uz"] * pu + dock_fr["nz"] * 2.0
            lx, ly, lz0 = wlp(scene, wx, y0 + 0.90, wz)
            _, _, lz1 = wlp(scene, wx, y0 + 3.80, wz)
            scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, 0.07, "GalvSteelDE", segs=6, cap_top=False)
        # Rubber dock bumpers
        for du in (-1.35, 1.35):
            wx = dock_fr["p0"][0] + dock_fr["ux"] * (uc + du) + dock_fr["nx"] * 0.18
            wz = dock_fr["p0"][1] + dock_fr["uz"] * (uc + du) + dock_fr["nz"] * 0.18
            add_world_aabb(scene, wx - 0.16, wx + 0.16, y0 + 0.12, y0 + 0.55, wz - 0.16, wz + 0.16, "DoorDarkDE", skip_bottom=True, uv_scale=0.5)

    # Roof skylight strips on both long slopes (3 strips x 2 rows)
    L0_face = bh.faces["0"]["L"]
    L1_face = bh.faces["1"]["L"]
    if L0_face >= L1_face:
        long_fks = ["0", "2"]
        long_len = L0_face
        rux_m, ruz_m = corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]
    else:
        long_fks = ["1", "3"]
        long_len = L1_face
        rux_m, ruz_m = corners[2][0] - corners[1][0], corners[2][1] - corners[1][1]
    rl_m = max(1e-3, math.hypot(rux_m, ruz_m)); rux_m /= rl_m; ruz_m /= rl_m
    for lfk in long_fks:
        for u_frac in (0.18, 0.42, 0.66):
            for t_up in (0.32, 0.63):
                t0, t1 = t_up - 0.045, t_up + 0.045
                seg = 0.105
                u0f, u1f = u_frac, u_frac + seg
                # Offset 0.07m above roof surface along slope normal-ish (add y + 0.08)
                p_a = _roof_slope_pt(bh, lfk, u0f, t0)
                p_b = _roof_slope_pt(bh, lfk, u1f, t0)
                p_c = _roof_slope_pt(bh, lfk, u1f, t1)
                p_d = _roof_slope_pt(bh, lfk, u0f, t1)
                add_world_quad(scene, [(p[0], p[1] + 0.09, p[2]) for p in (p_a, p_b, p_c, p_d)],
                               "SkyGlassDE", force_up=True, uv_scale=0.4)
    # Rooftop HVAC units on ridge
    top_y = bh.eave_y + bh.roof_h
    for uf in (0.26, 0.72):
        wx = bh.footprint[0, 0] * (1 - uf) + bh.footprint[1, 0] * uf
        wz = bh.footprint[0, 1] * (1 - uf) + bh.footprint[1, 1] * uf
        # midpoint towards opposite side
        wx = 0.5 * (wx + (bh.footprint[2, 0] * (1 - uf) + bh.footprint[3, 0] * uf))
        wz = 0.5 * (wz + (bh.footprint[2, 1] * (1 - uf) + bh.footprint[3, 1] * uf))
        add_world_aabb(scene, wx - 1.8, wx + 1.8, top_y - 0.3, top_y + 1.2, wz - 1.1, wz + 1.1,
                       "plaster_grey_de", skip_bottom=True, uv_scale=0.6)
    # Cycle 4 bespoke gable ridge metal cap + standing-seam ribs across both long roof slopes
    add_obb_box(scene, 0.5 * (corners[0][0] + corners[2][0]), 0.5 * (corners[0][1] + corners[2][1]),
                rux_m, ruz_m, 0.5 * long_len + 0.22, 0.16, top_y - 0.07, top_y + 0.12, "GalvSteelDE", faces="tlr", uv_scale=0.6)
    for u_frac in (0.06, 0.15, 0.24, 0.33, 0.42, 0.51, 0.60, 0.69, 0.78, 0.87, 0.94):
        for lfk in long_fks:
            p0 = _roof_slope_pt(bh, lfk, u_frac, 0.04)
            p1 = _roof_slope_pt(bh, lfk, u_frac, 0.96)
            add_world_quad(scene, [
                (p0[0] - ruz_m * 0.045, p0[1] + 0.045, p0[2] + rux_m * 0.045),
                (p0[0] + ruz_m * 0.045, p0[1] + 0.045, p0[2] - rux_m * 0.045),
                (p1[0] + ruz_m * 0.045, p1[1] + 0.045, p1[2] - rux_m * 0.045),
                (p1[0] - ruz_m * 0.045, p1[1] + 0.045, p1[2] + rux_m * 0.045),
            ], "plinth_dark_de", hint=(0.0, 1.0, 0.0), uv_scale=0.6)

    # Parking bays on west clear strip + 2 parked cars
    try:
        scene.add_parking_bay(
            [(3712.4, -4226.0), (3723.4, -4226.2), (3723.4, -4211.0), (3712.4, -4210.8)],
            bays=2, angle_deg=90, surface="concrete_conc", with_cars=False,
        )
    except Exception as exc:
        print("  [B1] parking bay warn:", exc)
    # Additional Möbel Boss forecourt bay (south apron, 2 bays with parked cars)
    try:
        scene.add_parking_bay(
            [(3732.0, -4280.0), (3746.0, -4280.3), (3746.0, -4272.5), (3732.0, -4272.2)],
            bays=2, angle_deg=90, surface="concrete_conc", with_cars=False,
        )
    except Exception as exc:
        print("  [B1] MB south bay warn:", exc)
    # Paved pedestrian apron strips from forecourt to street edge + safety bollards
    for bx in (3728.5, 3731.5, 3734.5):
        add_fast_bollard(scene, bx, -4238.0, height=0.92, radius=0.06, mat="GalvSteelDE")
    for bx in (3738.0, 3741.5, 3745.0):
        add_fast_bollard(scene, bx, -4252.0, height=0.92, radius=0.06, mat="GalvSteelDE")
    add_cart_corral(scene, 3720.0, -4248.0, yaw_deg=0.0, carts=2, sign_text="EINKAUFSWAGEN")
    # Cycle 7: faded yellow cart-bay hatch stripes flanking the Moebel Boss corral
    for dx_h in (-1.35, 1.35):
        hx = 3720.0 + dx_h
        hz0, hz1 = -4251.4, -4244.6
        if scene.is_asphalt(hx, hz0) or scene.is_asphalt(hx, hz1):
            continue
        hy = max(scene.ground_y(hx, hz0), scene.ground_y(hx, hz1)) + 0.042
        for k_h in range(6):
            za = hz0 + (hz1 - hz0) * k_h / 6.0 + 0.08
            zb = za + 0.36
            add_world_quad(scene, [(hx - 0.055, hy, za), (hx + 0.055, hy, za),
                                   (hx + 0.055, hy, zb), (hx - 0.055, hy, zb)],
                           "SignYellowDE", force_up=True, uv_scale=0.8)
    # Cycle 4 forecourt polish: curbside entry apron, accessible/loading markings, 4 lite flush cars
    add_ground_patch(scene, 3704.4, 3712.0, -4222.4, -4214.6, mat="concrete_block_de", lift=0.032, nx=3, nz=3)
    add_ground_patch(scene, 3733.2, 3744.8, -4272.4, -4269.6, mat="concrete_block_de", lift=0.030, nx=3, nz=3)
    # Cycle 6: bevelled kerb-cut ramp + painted stop bars + bay numbers for MB aprons
    add_curb_cut_ramp(scene, 3704.4, 3712.0, -4214.6, -4212.2, drop=0.090, nx=3)
    add_bay_stop_line(scene, 3735.2, 3740.2, -4271.85, "01", text_c=3737.7)
    add_bay_stop_line(scene, 3740.8, 3744.8, -4271.85, "02", text_c=3742.8)
    add_painted_symbol(scene, 3718.6, -4223.8, yaw_deg=0.0, kind="accessible")
    add_painted_symbol(scene, 3735.2, -4278.2, yaw_deg=90.0, kind="accessible")
    add_painted_symbol(scene, 3743.4, -4278.2, yaw_deg=90.0, kind="loading")
    add_parked_car_lite(scene, 3713.6, -4221.0, yaw_deg=0.0, style="sedan", paint_mat="CarBlueLiteDE")
    add_parked_car_lite(scene, 3733.0, -4274.3, yaw_deg=90.0, style="sedan", paint_mat="CarRedLiteDE")
    add_parked_car_lite(scene, 3745.0, -4273.2, yaw_deg=90.0, style="wagon", paint_mat="CarSilverLiteDE")
    # Cycle 5: +1 flush car in Moebel Boss south bay + yellow wheel stops
    add_parked_car_lite(scene, 3739.0, -4275.0, yaw_deg=90.0, style="sedan", paint_mat="CarBlueLiteDE")
    for wsx, wsz, wsy in [(3735.4, -4279.4, 0.0), (3742.6, -4279.4, 0.0), (3739.0, -4279.4, 0.0),
                          (3722.6, -4223.4, 90.0), (3722.6, -4213.8, 90.0)]:
        add_wheel_stop(scene, wsx, wsz, yaw_deg=wsy)


def build_action(scene, gt, footprints):
    """Action discount store (way/260960677): flat roof, ACTION PIL signs, glazed storefront,
    east entrance canopy & parking apron, loading dock on gap side, roof skylights."""
    b, rect = _find_bld_rect(gt, ACTION_ID)
    corners = ensure_ccw_world(rect)
    if not quad_clear(scene, corners, expand=0.55):
        print("  [B1] WARN Action not clear"); return
    bh = scene.add_building(corners, floors=1, floor_h=2.95, roof="flat", roof_mat="concrete_conc",
                            wall_mat="plaster_grey_de", plinth_h=0.45, mask=False, collider=False,
                            name="action_store")
    add_footprint_obb(footprints, corners)
    register_collision_for_rect(scene, corners, "action_col", "building", bh.ground_y_min,
                                bh.plinth_h + 2.95 + 0.55, scale=0.92)
    y0 = bh.plinth_top_y
    eave = bh.eave_y
    face_info = []
    for i in range(4):
        fk = str(i); fr = bh.faces[fk]; L = fr["L"]
        rd = face_road_distance(scene, fr, L)
        face_info.append((i, fk, fr, L, rd))
    longs = sorted([t for t in face_info if t[3] > 35.0], key=lambda t: t[4])
    road_fk, road_fr, road_L = longs[0][1], longs[0][2], longs[0][3]
    gap_fk, gap_fr, gap_L = longs[1][1], longs[1][2], longs[1][3]
    shorts = [t for t in face_info if t[3] <= 35.0]
    # East face = short face with larger x (p0[0]+p1[0] bigger)
    east = max(shorts, key=lambda t: t[2]["p0"][0] + t[2]["p0"][0] + t[2]["ux"] * t[3])
    east_fr, east_L = east[2], east[3]

    sign_key = None
    try:
        sign_key = scene.mat_bank.make_shop_sign_tex("ACTION", bg_rgb=(18, 78, 182), fg_rgb=(252, 250, 246))
    except Exception:
        sign_key = None

    # Road-facing long facade: glazed storefront ribbon + sign + red accent stripe
    u0, u1 = 2.2, road_L - 2.2
    quad_face(scene, road_fr, u0, u1, y0 + 0.45, y0 + 2.62, 0.04, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    quad_face(scene, road_fr, u0, u1, y0 + 0.10, y0 + 0.46, 0.07, "plinth_dark_de", uv=(0, 0, 1, 1))
    quad_face(scene, road_fr, u0, u1, y0 + 2.60, y0 + 2.86, 0.07, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    for k in range(1, 9):
        um = u0 + (u1 - u0) * k / 9.0
        quad_face(scene, road_fr, um - 0.065, um + 0.065, y0 + 0.45, y0 + 2.64, 0.065, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    if sign_key:
        quad_face(scene, road_fr, road_L * 0.20, road_L * 0.80, y0 + 2.92, y0 + 3.48, 0.10, sign_key, uv=(0, 0, 1, 1))
    quad_face(scene, road_fr, road_L * 0.05, road_L * 0.95, y0 + 2.86, y0 + 2.93, 0.08, "SignRedDE", uv=(0, 0, 1, 1))

    # Gap-facing long facade: 2 loading dock bays near west side + sign fascia
    for uf in (0.18, 0.36):
        uc = gap_L * uf
        quad_face(scene, gap_fr, uc - 1.5, uc + 1.5, y0 + 0.15, y0 + 2.75, 0.045, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        quad_face(scene, gap_fr, uc - 1.68, uc + 1.68, y0 + 2.76, y0 + 2.94, 0.07, "SignYellowDE", uv=(0, 0, 1, 1))
        ok = True
        for du in (-1.7, 0.0, 1.7):
            for dd in (0.6, 1.4, 2.1):
                wx = gap_fr["p0"][0] + gap_fr["ux"] * (uc + du) + gap_fr["nx"] * dd
                wz = gap_fr["p0"][1] + gap_fr["uz"] * (uc + du) + gap_fr["nz"] * dd
                if not is_clear(scene, wx, wz, pad=0.1):
                    ok = False; break
            if not ok: break
        if ok:
            emit_frame_box(scene, gap_fr, uc - 1.75, uc + 1.75, y0 - 0.4, y0 + 0.78, 0.0, 2.05,
                           "concrete_conc", faces="tflr", uv_scale=0.5)
            quad_face(scene, gap_fr, uc - 1.75, uc + 1.75, y0 + 0.38, y0 + 0.78, 2.07, "plinth_dark_de", uv=(0, 0, 1, 1))
    if sign_key:
        quad_face(scene, gap_fr, gap_L * 0.52, gap_L * 0.94, y0 + 2.92, y0 + 3.48, 0.10, sign_key, uv=(0, 0, 1, 1))

    # East facade: main ACTION storefront entrance, vestibule, deep canopy & PIL sign (clear apron east!)
    Le = east_L
    ent_u = Le * 0.5
    quad_face(scene, east_fr, 1.8, Le - 1.8, y0 + 0.40, y0 + 2.62, 0.04, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    quad_face(scene, east_fr, 1.8, Le - 1.8, y0 + 0.08, y0 + 0.42, 0.07, "plinth_dark_de", uv=(0, 0, 1, 1))
    quad_face(scene, east_fr, 1.8, Le - 1.8, y0 + 2.60, y0 + 2.86, 0.07, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    for k in range(1, 6):
        um = 1.8 + (Le - 3.6) * k / 6.0
        quad_face(scene, east_fr, um - 0.065, um + 0.065, y0 + 0.40, y0 + 2.64, 0.065, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
    if sign_key:
        quad_face(scene, east_fr, Le * 0.16, Le * 0.84, y0 + 2.94, y0 + 3.50, 0.11, sign_key, uv=(0, 0, 1, 1))
    # Projecting entrance canopy (2.0m deep verified clear east apron)
    cd = face_clear_depth(scene, east_fr, ent_u, 2.1)
    if cd >= 1.2:
        cd = min(cd, 1.95)
        emit_frame_box(scene, east_fr, ent_u - 4.2, ent_u + 4.2, y0 + 2.95, y0 + 3.13,
                       0.0, cd, "SignBlueDE", faces="tflr", uv_scale=0.5)
        quad_face(scene, east_fr, ent_u - 4.2, ent_u + 4.2, y0 + 2.87, y0 + 2.96, cd, "SignWhiteDE", uv=(0, 0, 1, 1))
        for du in (-3.8, 3.8):
            wx = east_fr["p0"][0] + east_fr["ux"] * (ent_u + du) + east_fr["nx"] * (cd - 0.15)
            wz = east_fr["p0"][1] + east_fr["uz"] * (ent_u + du) + east_fr["nz"] * (cd - 0.15)
            lx, ly, lz0 = wlp(scene, wx, y0 - 0.15, wz)
            _, _, lz1 = wlp(scene, wx, y0 + 2.96, wz)
            scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, 0.08, "GalvSteelDE", segs=6, cap_top=False)
    # East parking bays with 3 flush-seated parked cars
    try:
        scene.add_parking_bay(
            [(3805.2, -4260.0), (3818.0, -4260.2), (3818.0, -4241.0), (3805.2, -4240.8)],
            bays=3, angle_deg=90, surface="concrete_conc", with_cars=False,
        )
    except Exception as exc:
        print("  [B1] action bay warn:", exc)
    # Second Action east apron bay row (3 bays with cars) + cart corral & bollards
    try:
        scene.add_parking_bay(
            [(3834.0, -4258.0), (3845.0, -4258.3), (3845.0, -4240.0), (3834.0, -4239.7)],
            bays=3, angle_deg=90, surface="concrete_conc", with_cars=False,
        )
    except Exception as exc:
        print("  [B1] action row2 bay warn:", exc)
    add_cart_corral(scene, 3821.5, -4248.0, yaw_deg=1.5708, carts=2, sign_text="EINKAUFSWAGEN")
    # Cycle 4: smooth curb-cut apron at Action east row2 -> sidewalk edge, painted symbols, 6 lite flush cars
    add_ground_patch(scene, 3845.4, 3855.2, -4253.2, -4244.8, mat="concrete_block_de", lift=0.032, nx=4, nz=4)
    add_ground_patch(scene, 3845.4, 3852.2, -4239.4, -4233.2, mat="concrete_block_de", lift=0.032, nx=3, nz=3)
    # Cycle 6: bevelled kerb-cut ramps (east edge toward street) + painted stop lines + bay numbers
    add_curb_cut_ramp(scene, 3855.2, 3858.2, -4253.2, -4244.8, drop=0.095, nx=1, along_z=True)
    add_curb_cut_ramp(scene, 3852.2, 3855.2, -4239.4, -4233.2, drop=0.090, nx=1, along_z=True)
    add_bay_stop_line(scene, -4252.4, -4245.4, 3854.4, "03", text_c=-4251.2, along_z=True)
    add_bay_stop_line(scene, -4244.2, -4242.0, 3854.4, "04", text_c=-4243.0, along_z=True)
    add_painted_symbol(scene, 3814.8, -4256.2, yaw_deg=0.0, kind="accessible")
    add_painted_symbol(scene, 3814.8, -4244.2, yaw_deg=0.0, kind="loading")
    add_painted_symbol(scene, 3842.8, -4243.8, yaw_deg=0.0, kind="accessible")
    add_parked_car_lite(scene, 3808.8, -4256.2, yaw_deg=0.0, style="sedan", paint_mat="CarSilverLiteDE")
    add_parked_car_lite(scene, 3808.8, -4250.5, yaw_deg=0.0, style="wagon", paint_mat="CarGraphiteLiteDE")
    add_parked_car_lite(scene, 3838.0, -4256.4, yaw_deg=0.0, style="sedan", paint_mat="CarRedLiteDE")
    add_parked_car_lite(scene, 3838.0, -4243.8, yaw_deg=0.0, style="sedan", paint_mat="CarWhiteLiteDE")
    # Cycle 5: +1 flush car in Action east row1 bay + yellow wheel stops
    add_parked_car_lite(scene, 3808.8, -4244.6, yaw_deg=0.0, style="sedan", paint_mat="CarBlueLiteDE")
    for wsx, wsz, wsy in [(3816.4, -4256.2, 90.0), (3816.4, -4250.5, 90.0), (3816.4, -4244.6, 90.0),
                          (3843.4, -4256.4, 90.0), (3843.4, -4243.8, 90.0)]:
        add_wheel_stop(scene, wsx, wsz, yaw_deg=wsy)
    for bz in (-4258.0, -4252.5, -4247.0, -4241.5):
        add_fast_bollard(scene, 3800.4, bz, height=0.90, radius=0.06, mat="GalvSteelDE")

    # Roof skylights & HVAC
    deck = bh.eave_y + 0.16
    cx_b = float(bh.footprint[:, 0].mean()); cz_b = float(bh.footprint[:, 1].mean())
    if bh.faces["0"]["L"] >= bh.faces["1"]["L"]:
        aux = (corners[1][0] - corners[0][0]); auz = (corners[1][1] - corners[0][1])
        rl = max(1e-3, math.hypot(aux, auz)); aux /= rl; auz /= rl
        span = bh.faces["0"]["L"]
    else:
        aux = (corners[2][0] - corners[1][0]); auz = (corners[2][1] - corners[1][1])
        rl = max(1e-3, math.hypot(aux, auz)); aux /= rl; auz /= rl
        span = bh.faces["1"]["L"]
    # perpendicular vector
    pux, puz = -auz, aux
    for vf in (-5.4, -1.8, 1.8, 5.4):
        for uf in (-0.28, 0.10):
            ax = cx_b + aux * span * uf + pux * vf
            az = cz_b + auz * span * uf + puz * vf
            hl = span * 0.15
            hw = 0.55
            add_world_quad(scene, [
                (ax - aux * hl - pux * hw, deck + 0.20, az - auz * hl - puz * hw),
                (ax + aux * hl - pux * hw, deck + 0.20, az + auz * hl - puz * hw),
                (ax + aux * hl + pux * hw, deck + 0.20, az + auz * hl + puz * hw),
                (ax - aux * hl + pux * hw, deck + 0.20, az - auz * hl + puz * hw),
            ], "SkyGlassDE", force_up=True, uv_scale=0.5)
    add_world_aabb(scene, cx_b - 2.0, cx_b + 2.0, deck, deck + 1.2, cz_b - 1.2, cz_b + 1.2,
                   "plaster_grey_de", skip_bottom=True, uv_scale=0.6)


def build_alte_heeresbaeckerei(scene, gt, footprints):
    """Alte Heeresbaeckerei (way/370468217): 110m historic sandstone-brick hipped slate roof,
    tall arched/segmented windows, carriage doors, cornices & brick chimneys."""
    b, rect = _find_bld_rect(gt, HEERES_ID)
    corners = ensure_ccw_world(rect)
    if not quad_clear(scene, corners, expand=0.55):
        print("  [B1] WARN Heeresbaeckerei not clear"); return
    bh = scene.add_building(corners, floors=2, floor_h=3.55, roof="hip", roof_mat="roof_slate_de",
                            wall_mat="brick_sand_de", plinth_h=0.78, mask=False, collider=False,
                            name="alte_heeresbaeckerei")
    add_footprint_obb(footprints, corners)
    register_collision_for_rect(scene, corners, "heeres_col", "building", bh.ground_y_min,
                                bh.plinth_h + 2 * 3.55 + bh.roof_h, scale=0.94)
    y0 = bh.plinth_top_y
    eave = bh.eave_y
    face_info = []
    for i in range(4):
        fk = str(i); fr = bh.faces[fk]; L = fr["L"]
        face_info.append((i, fk, fr, L))
    longs = [t for t in face_info if t[3] > 60.0]
    shorts = [t for t in face_info if t[3] <= 60.0]

    # Both long facades: alternating tall arched-style windows 2 floors x 5 bays + sandstone bands
    for idx_t, (i, fk, fr, L) in enumerate(longs):
        # Sandstone stringcourses
        quad_face(scene, fr, 0.4, L - 0.4, y0 + 3.44, y0 + 3.64, 0.09, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        quad_face(scene, fr, 0.4, L - 0.4, y0 - 0.18, y0 + 0.05, 0.11, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        nb = 5
        for fl in range(2):
            wy = y0 + fl * 3.55 + 0.80
            for bi in range(nb):
                uc = L * (0.08 + 0.84 * (bi + 0.5) / nb)
                # Carriage door bay at ground floor center on east long face
                if idx_t == 0 and fl == 0 and bi == 2:
                    continue
                emit_window(scene, fr, uc, wy, 1.42, 1.82, "WhiteFrameDE", style="historic")
        # Carriage arch doors at ground floor center of first long face
        if idx_t == 0:
            dc = L * 0.5
            # Sandstone arch surround
            quad_face(scene, fr, dc - 2.35, dc + 2.35, y0 - 0.25, y0 + 4.15, 0.07, "SandstoneTrimDE", uv=(0, 0, 1, 1))
            quad_face(scene, fr, dc - 1.95, dc + 1.95, y0 + 0.02, y0 + 3.85, 0.095, "DoorDarkDE", uv=(0, 0, 1, 1))
            quad_face(scene, fr, dc - 0.04, dc + 0.04, y0 + 0.02, y0 + 3.85, 0.12, "SandstoneTrimDE", uv=(0, 0, 1, 1))
            # Steel lintel band + small sign
            quad_face(scene, fr, dc - 2.1, dc + 2.1, y0 + 4.18, y0 + 4.38, 0.10, "plinth_dark_de", uv=(0, 0, 1, 1))
            # 2 steel loading doors further along
            for uf in (0.16, 0.84):
                uc = L * uf
                quad_face(scene, fr, uc - 1.45, uc + 1.45, y0 + 0.06, y0 + 2.85, 0.05, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
                emit_window(scene, fr, uc, y0 + 3.55 + 0.80, 1.42, 1.82, "WhiteFrameDE", style="historic")
    # Short end facades: 2F x 2 bays windows
    for i, fk, fr, L in shorts:
        quad_face(scene, fr, 0.2, L - 0.2, y0 + 3.44, y0 + 3.64, 0.09, "SandstoneTrimDE", uv=(0, 0, 1, 1))
        for fl in range(2):
            wy = y0 + fl * 3.55 + 0.80
            for uc in (L * 0.30, L * 0.70):
                emit_window(scene, fr, uc, wy, 1.36, 1.78, "WhiteFrameDE", style="historic")
    # Brick chimneys along ridge (center line along long axis)
    cx_b = float(bh.footprint[:, 0].mean()); cz_b = float(bh.footprint[:, 1].mean())
    if bh.faces["0"]["L"] >= bh.faces["1"]["L"]:
        ru = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        rl = max(1e-3, math.hypot(*ru)); ux0, uz0 = ru[0] / rl, ru[1] / rl
        span = bh.faces["0"]["L"]
    else:
        ru = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        rl = max(1e-3, math.hypot(*ru)); ux0, uz0 = ru[0] / rl, ru[1] / rl
        span = bh.faces["1"]["L"]
    top_y = bh.eave_y + bh.roof_h
    for uf in (-0.36, -0.14, 0.14, 0.36):
        add_chimney(scene, cx_b + ux0 * span * uf, cz_b + uz0 * span * uf,
                    bh.eave_y + bh.roof_h * 0.35, top_y + 1.85, mat="brick_red_de", hw=1.0, hd=0.85)
    # Ridge skylight strip along center
    add_world_quad(scene, [
        (cx_b - ux0 * span * 0.24, top_y + 0.12, cz_b - uz0 * span * 0.24),
        (cx_b + ux0 * span * 0.24, top_y + 0.12, cz_b + uz0 * span * 0.24),
        (cx_b + ux0 * span * 0.24 - uz0 * 1.1, top_y - 0.72, cz_b + uz0 * span * 0.24 + ux0 * 1.1),
        (cx_b - ux0 * span * 0.24 - uz0 * 1.1, top_y - 0.72, cz_b - uz0 * span * 0.24 + ux0 * 1.1),
    ], "SkyGlassDE", force_up=True, uv_scale=0.5)
    # Cycle 4 hero roof detail: slate hip ridge cap + ridge vents
    add_ridge_cap(scene, bh, corners, "hip", "RoofSlateReliefDE", span_pad=0.20)
    for uf in (-0.24, 0.24):
        rvx = cx_b + ux0 * span * uf
        rvz = cz_b + uz0 * span * uf
        add_world_aabb(scene, rvx - 0.52, rvx + 0.52, top_y - 0.35, top_y + 0.58,
                       rvz - 0.52, rvz + 0.52, "plinth_dark_de", skip_bottom=True, uv_scale=0.5)


def build_magazinhof_silos(scene, gt, footprints):
    """Magazinhof Silo Sued/Nord/West + hall 1110480868: vertical concrete ribs, external
    steel framing/catwalks, grain chutes, stair towers, roof vents & loading shutters."""
    specs = [
        (SILO_S_ID, dict(floors=5, floor_h=3.05, roof="gable", roof_mat="roof_metal_de",
                         wall_mat="ConcreteLightDE", plinth_h=0.62, name="silo_sued")),
        (SILO_N_ID, dict(floors=6, floor_h=2.95, roof="gable", roof_mat="roof_metal_de",
                         wall_mat="plaster_grey_de", plinth_h=0.62, name="silo_nord")),
        (SILO_W_ID, dict(floors=5, floor_h=3.05, roof="gable", roof_mat="roof_slate_de",
                         wall_mat="ConcreteLightDE", plinth_h=0.62, name="silo_west")),
        (HALL08_ID, dict(floors=5, floor_h=2.95, roof="flat", roof_mat="concrete_conc",
                         wall_mat="plaster_grey_de", plinth_h=0.62, name="magazinhof_halle")),
    ]
    for hid, sp in specs:
        b, rect = _find_bld_rect(gt, hid)
        corners = ensure_ccw_world(rect)
        if not quad_clear(scene, corners, expand=0.55):
            print(f"  [B1] WARN {sp['name']} not clear"); continue
        bh = scene.add_building(corners, floors=sp["floors"], floor_h=sp["floor_h"], roof=sp["roof"],
                                roof_mat=sp["roof_mat"], wall_mat=sp["wall_mat"], plinth_h=sp["plinth_h"],
                                mask=False, collider=False, name=sp["name"])
        add_footprint_obb(footprints, corners)
        register_collision_for_rect(scene, corners, sp["name"] + "_col", "building", bh.ground_y_min,
                                    bh.plinth_h + sp["floors"] * sp["floor_h"] + bh.roof_h, scale=0.92)
        y0 = bh.plinth_top_y
        eave = bh.eave_y
        face_info = []
        for i in range(4):
            fk = str(i); fr = bh.faces[fk]; L = fr["L"]
            face_info.append((i, fk, fr, L))
        longs = sorted([t for t in face_info if t[3] > 40.0], key=lambda t: -t[3])
        shorts = [t for t in face_info if t[3] <= 40.0]
        # Long faces: concrete pilaster ribs + floor-level steel beams + window/vent slots + chutes
        for li, (i, fk, fr, L) in enumerate(longs):
            fr_len = L
            # Vertical concrete pilasters
            n_ribs = max(5, int(round(L / 5.4)))
            for r in range(n_ribs):
                ur = fr_len * (r + 0.5) / n_ribs
                quad_face(scene, fr, ur - 0.28, ur + 0.28, y0, eave, 0.16, "ConcreteLightDE", uv=(0, 0, 1, 1))
                quad_face(scene, fr, ur + 0.20, ur + 0.30, y0, eave, 0.17, "plinth_dark_de", uv=(0, 0, 1, 1))
            # Horizontal steel ledger bands at each floor
            for fl in range(1, sp["floors"]):
                yb = y0 + fl * sp["floor_h"]
                quad_face(scene, fr, 0.3, L - 0.3, yb - 0.09, yb + 0.09, 0.13, "GalvSteelDE", uv=(0, 0, 1, 1))
            # Steel vertical columns
            n_cols = max(3, int(round(L / 11.5)))
            for c_i in range(n_cols + 1):
                uc = max(0.45, min(L - 0.45, L * c_i / n_cols))
                quad_face(scene, fr, uc - 0.12, uc + 0.12, y0, eave + 0.35, 0.22, "GalvSteelDE", uv=(0, 0, 1, 1))
            # Vertical grain chutes on first long face
            if li == 0:
                for uf in (0.26, 0.74):
                    uc = L * uf
                    emit_frame_box(scene, fr, uc - 0.45, uc + 0.45, y0 + 1.6, eave + 0.5,
                                   0.15, 0.75, "GalvSteelDE", faces="flr", uv_scale=0.5)
                    # Hopper cone at bottom
                    quad_face(scene, fr, uc - 0.65, uc + 0.65, y0 + 0.65, y0 + 1.65, 0.45, "plinth_dark_de", uv=(0, 0, 1, 1))
            # Small recessed industrial vent/window slots between ribs on alternating floors (1-quad, low-vertex)
            for fl in range(1, sp["floors"]):
                wy = y0 + fl * sp["floor_h"] + 0.75
                if wy + 1.1 > eave - 0.3:
                    continue
                for b_i in range(n_ribs):
                    if (b_i + fl) % 3 == 0:
                        continue
                    uc = fr_len * (b_i + 0.5) / n_ribs
                    quad_face(scene, fr, uc - 0.58, uc + 0.58, wy, wy + 1.05, 0.045, "THA7WindowAtlasDE",
                              uv=(0.05, 0.05, 0.45, 0.95))
                    quad_face(scene, fr, uc - 0.62, uc + 0.62, wy - 0.09, wy - 0.03, 0.10, "DarkMetalFrameDE", uv=(0, 0, 1, 1))
            # Top catwalk / hoist beam + railing above eave
            emit_frame_box(scene, fr, 0.6, L - 0.6, eave + 0.05, eave + 0.17, 0.0, 0.95,
                           "GalvSteelDE", faces="tf", uv_scale=0.5)
            quad_face(scene, fr, 0.6, L - 0.6, eave + 0.95, eave + 1.02, 0.93, "GalvSteelDE", uv=(0, 0, 1, 1))
            # Vertical rail posts every ~12m (reduced cadence for Cycle 4 budget)
            n_rp = max(3, int(L / 12.0))
            for k in range(n_rp + 1):
                up = 0.6 + (L - 1.2) * k / max(1, n_rp)
                quad_face(scene, fr, up - 0.05, up + 0.05, eave + 0.10, eave + 1.02, 0.91, "GalvSteelDE", uv=(0, 0, 1, 1))
            # Ground-floor loading shutters on alternating bays
            for uf in (0.32, 0.68):
                uc = L * uf
                quad_face(scene, fr, uc - 1.35, uc + 1.35, y0 + 0.02, y0 + 2.85, 0.045, "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        # Short end faces: ribs + stair tower + windows
        for i, fk, fr, L in shorts:
            for ur in (L * 0.25, L * 0.5, L * 0.75):
                quad_face(scene, fr, ur - 0.25, ur + 0.25, y0, eave, 0.15, "ConcreteLightDE", uv=(0, 0, 1, 1))
            # Exterior enclosed stair tower box projecting 1.2m (within footprint corners / clear gap)
            cd = face_clear_depth(scene, fr, L * 0.5, 1.25)
            if cd >= 1.0:
                emit_frame_box(scene, fr, L * 0.34, L * 0.66, bh.plinth_top_y - 1.2, eave + 0.6,
                               0.0, 1.05, "plaster_grey_de", faces="flr", uv_scale=0.5)
                nf_st = sp["floors"]
                for fl in range(nf_st):
                    yw = y0 + fl * sp["floor_h"] + 0.85
                    if yw + 1.15 > eave:
                        continue
                    quad_face(scene, fr, L * 0.40, L * 0.60, yw, yw + 1.15, 1.08, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            # End louver vents at top
            for ur in (L * 0.28, L * 0.72):
                quad_face(scene, fr, ur - 0.75, ur + 0.75, eave - 1.5, eave - 0.6, 0.06, "plinth_dark_de", uv=(0, 0, 1, 1))
        # Roof ridge vents / HVAC
        cx_b = float(bh.footprint[:, 0].mean()); cz_b = float(bh.footprint[:, 1].mean())
        top_y = bh.eave_y + bh.roof_h if sp["roof"] == "gable" else bh.eave_y + 0.16
        if bh.faces["0"]["L"] >= bh.faces["1"]["L"]:
            ru = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
            rl = max(1e-3, math.hypot(*ru)); ux0, uz0 = ru[0] / rl, ru[1] / rl
            span = bh.faces["0"]["L"]
        else:
            ru = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
            rl = max(1e-3, math.hypot(*ru)); ux0, uz0 = ru[0] / rl, ru[1] / rl
            span = bh.faces["1"]["L"]
        if sp["roof"] == "gable":
            # Bespoke slate/metal ridge cap plus 3 roof monitor vents
            add_obb_box(scene, cx_b, cz_b, ux0, uz0, 0.5 * span + 0.18, 0.17, top_y - 0.07, top_y + 0.12,
                        ("RidgeSlateDE" if "slate" in sp["roof_mat"] else "GalvSteelDE"), faces="tlr", uv_scale=0.6)
        for uf in (-0.26, 0.0, 0.26):
            vx = cx_b + ux0 * span * uf; vz = cz_b + uz0 * span * uf
            add_world_aabb(scene, vx - 0.75, vx + 0.75, top_y - 0.25, top_y + 1.15,
                           vz - 0.75, vz + 0.75, "plaster_grey_de", skip_bottom=True, uv_scale=0.5)
        # Loading bay + dock platform on Silo Sued west clear strip
        if hid == SILO_S_ID:
            try:
                scene.add_parking_bay(
                    [(3941.6, -4232.0), (3951.4, -4232.2), (3951.4, -4214.0), (3941.6, -4213.8)],
                    bays=2, angle_deg=90, surface="concrete_conc", with_cars=False,
                )
            except Exception as exc:
                print("  [B1] silo bay warn:", exc)
            try:
                scene.add_parking_bay(
                    [(3938.5, -4204.0), (3948.5, -4204.2), (3948.5, -4186.5), (3938.5, -4186.3)],
                    bays=2, angle_deg=90, surface="concrete_conc", with_cars=False,
                )
            except Exception as exc:
                print("  [B1] silo bay2 warn:", exc)
            for bz in (-4214.0, -4219.0, -4224.0):
                add_fast_bollard(scene, 3955.6, bz, height=0.92, radius=0.065, mat="GalvSteelDE")
            # Cycle 4: Silo Sued forecourt micro-life: cart-corral canopy, mid-bay apron, 5 lite flush cars
            add_cart_corral(scene, 3949.8, -4209.0, yaw_deg=1.5708, carts=2, sign_text="EINKAUFSWAGEN")
            add_ground_patch(scene, 3945.2, 3951.2, -4212.8, -4205.2, mat="concrete_block_de", lift=0.032, nx=3, nz=3)
            add_painted_symbol(scene, 3949.6, -4228.8, yaw_deg=0.0, kind="loading")
            add_painted_symbol(scene, 3949.6, -4199.8, yaw_deg=0.0, kind="accessible")
            add_parked_car_lite(scene, 3945.2, -4223.2, yaw_deg=0.0, style="wagon", paint_mat="CarBlueLiteDE")
            add_parked_car_lite(scene, 3942.8, -4199.8, yaw_deg=0.0, style="sedan", paint_mat="CarGraphiteLiteDE")
            # Cycle 5: yellow wheel stops at Silo Sued bays + +1 flush car
            add_parked_car_lite(scene, 3946.2, -4228.4, yaw_deg=0.0, style="sedan", paint_mat="CarWhiteLiteDE")
            for wsx, wsz, wsy in [(3949.8, -4231.2, 0.0), (3950.4, -4223.2, 90.0),
                                  (3943.6, -4203.4, 90.0), (3949.4, -4190.0, 90.0)]:
                add_wheel_stop(scene, wsx, wsz, yaw_deg=wsy)


def build_parkhaus(scene, gt, footprints):
    """Parkhaus Magazinhof (way/926721347): open-deck garage with horizontal slab bands,
    dark open-deck slot bays, concrete piers, corner stair/elevator core with PARKHAUS sign,
    ramp portal and rooftop deck."""
    b, rect = _find_bld_rect(gt, PARKHAUS_ID)
    corners_raw = ensure_ccw_world(rect)
    cx = sum(p[0] for p in corners_raw) / 4.0
    cz = sum(p[1] for p in corners_raw) / 4.0
    # Scale 0.93 (verified clear of SW corner asphalt); also nudge slightly NE by 0.4m if needed
    corners = [(cx + (p[0] - cx) * 0.93, cz + (p[1] - cz) * 0.93) for p in corners_raw]
    if not quad_clear(scene, corners, expand=0.50):
        for scv in (0.90, 0.87, 0.84):
            cand = [(cx + (p[0] - cx) * scv, cz + (p[1] - cz) * scv) for p in corners_raw]
            if quad_clear(scene, cand, expand=0.50):
                corners = cand
                break
    corners = ensure_ccw_world(corners)
    n_floors = 6
    floor_h = 2.95
    bh = scene.add_building(corners, floors=n_floors, floor_h=floor_h, roof="flat",
                            roof_mat="concrete_conc", wall_mat="concrete_conc",
                            plinth_h=0.45, mask=False, collider=False, name="parkhaus_magazinhof")
    add_footprint_obb(footprints, corners)
    register_collision_for_rect(scene, corners, "parkhaus_col", "building", bh.ground_y_min,
                                bh.plinth_h + n_floors * floor_h + 0.55, scale=0.94)
    y0 = bh.plinth_top_y
    eave = bh.eave_y
    face_info = []
    for i in range(4):
        fk = str(i); fr = bh.faces[fk]; L = fr["L"]
        face_info.append((i, fk, fr, L))
    # Open-deck slot overlay on all 4 faces
    for i, fk, fr, L in face_info:
        n_bays = max(2, int(round(L / 10.5)))
        bw = L / n_bays
        # Horizontal slab lip bands at each deck + roof parapet cap
        for fl in range(n_floors + 1):
            ys = y0 + fl * floor_h
            if fl == n_floors:
                ys = eave
                band_h = 0.62
            else:
                band_h = 0.34
            quad_face(scene, fr, 0.0, L, ys - 0.04, ys + band_h, 0.22, "ConcreteLightDE", uv=(0, 0, 1, 1))
        # Vertical concrete piers between bays
        for b_i in range(n_bays + 1):
            up = max(0.45, min(L - 0.45, b_i * bw))
            quad_face(scene, fr, up - 0.32, up + 0.32, y0 - 0.35, eave + 0.55, 0.20, "ConcreteLightDE", uv=(0, 0, 1, 1))
        # Deep dark open-deck slot openings between piers & slabs
        for fl in range(n_floors):
            ys = y0 + fl * floor_h
            slot_y0 = ys + 0.42 if fl == 0 else ys + 0.34
            slot_y1 = ys + floor_h - 0.14
            if slot_y1 - slot_y0 < 0.7:
                continue
            for b_i in range(n_bays):
                u_a = max(0.55, b_i * bw + 0.42)
                u_b = min(L - 0.55, (b_i + 1) * bw - 0.42)
                if u_b - u_a < 1.2:
                    continue
                # SpandrelPanelDE is non-emissive dark panel (validates emissiveFactor == 0)
                quad_face(scene, fr, u_a, u_b, slot_y0, slot_y1, 0.045, "SpandrelPanelDE", uv=(0, 0, 1, 1))
        # Roof parapet coping highlight strip
        quad_face(scene, fr, 0.0, L, eave + 0.54, eave + 0.68, 0.26, "ConcreteLightDE", uv=(0, 0, 1, 1))
    # Ramp entry portal on south end of the long face (facing Korbacher / entrance)
    # Find long face whose outward normal has +z (south, toward Korbacher Str.)
    south_faces = [t for t in face_info if t[3] > 60.0 and t[2]["nz"] > 0.0]
    if not south_faces:
        south_faces = sorted([t for t in face_info if t[3] > 60.0], key=lambda t: t[2]["p0"][1] + t[2]["p1"][1] if "p1" in t[2] else 0)
    # Easier: east/west face based on nz/nx sign: choose long face with larger nz (south-ish)
    lfaces = [t for t in face_info if t[3] > 60.0]
    lfaces.sort(key=lambda t: -(t[2]["nz"]))
    sf = lfaces[0]
    sfr, sL = sf[2], sf[3]
    # Ramp portal near one end (u=L*0.16 or 0.84) — flush dark opening + concrete surround + yellow clearance bar
    u_ramp = sL * 0.17
    quad_face(scene, sfr, u_ramp - 3.4, u_ramp + 3.4, y0 + 0.05, y0 + 2.75, 0.06, "DoorDarkDE", uv=(0, 0, 1, 1))
    quad_face(scene, sfr, u_ramp - 3.7, u_ramp - 3.35, y0 - 0.1, y0 + 3.05, 0.16, "ConcreteLightDE", uv=(0, 0, 1, 1))
    quad_face(scene, sfr, u_ramp + 3.35, u_ramp + 3.7, y0 - 0.1, y0 + 3.05, 0.16, "ConcreteLightDE", uv=(0, 0, 1, 1))
    quad_face(scene, sfr, u_ramp - 3.7, u_ramp + 3.7, y0 + 2.75, y0 + 3.15, 0.16, "ConcreteLightDE", uv=(0, 0, 1, 1))
    quad_face(scene, sfr, u_ramp - 3.2, u_ramp + 3.2, y0 + 2.38, y0 + 2.52, 0.11, "SignYellowDE", uv=(0, 0, 1, 1))

    # Corner stair/elevator core tower at south end (towards Korbacher) + PIL sign PARKHAUS
    cx_b = float(bh.footprint[:, 0].mean()); cz_b = float(bh.footprint[:, 1].mean())
    if bh.faces["0"]["L"] >= bh.faces["1"]["L"]:
        ru = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        rl = max(1e-3, math.hypot(*ru)); ux0, uz0 = ru[0] / rl, ru[1] / rl
        span = bh.faces["0"]["L"]
    else:
        ru = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        rl = max(1e-3, math.hypot(*ru)); ux0, uz0 = ru[0] / rl, ru[1] / rl
        span = bh.faces["1"]["L"]
    # Choose tower at SE corner of footprint: end with larger z (south) and larger x (east)
    p_a = (cx_b - ux0 * span * 0.44, cz_b - uz0 * span * 0.44)
    p_b = (cx_b + ux0 * span * 0.44, cz_b + uz0 * span * 0.44)
    south_pt = p_a if p_a[1] > p_b[1] else p_b
    # East side offset perpendicular
    pvx, pvz = -uz0, ux0
    e_pt = (cx_b + pvx * 8.0, cz_b + pvz * 8.0)
    w_pt = (cx_b - pvx * 8.0, cz_b - pvz * 8.0)
    east_pt = e_pt if e_pt[0] > w_pt[0] else w_pt
    # tower center near south-east corner inset 4m along axis and 3.5m across
    tx = south_pt[0] * 0.92 + cx_b * 0.08 + (east_pt[0] - cx_b) * 0.24
    tz = south_pt[1] * 0.92 + cz_b * 0.08 + (east_pt[1] - cz_b) * 0.24
    t_hu, t_hv = 3.6, 2.7
    ty_top = eave + 2.35
    add_obb_box(scene, tx, tz, ux0, uz0, t_hu, t_hv, y0 - 1.0, ty_top, "ConcreteLightDE",
                faces="tflrb", uv_scale=0.5)
    # Tower glazing slit bands & PARKHAUS signs on south & east tower faces
    t_rot = math.degrees(math.atan2(uz0, ux0))
    bh_t = scene.add_building([
        (tx - ux0 * t_hu + pvx * t_hv, tz - uz0 * t_hu + pvz * t_hv),
        (tx + ux0 * t_hu + pvx * t_hv, tz + uz0 * t_hu + pvz * t_hv),
        (tx + ux0 * t_hu - pvx * t_hv, tz + uz0 * t_hu - pvz * t_hv),
        (tx - ux0 * t_hu - pvx * t_hv, tz - uz0 * t_hu - pvz * t_hv),
    ], floors=1, floor_h=1.0, roof="flat", roof_mat="concrete_conc", wall_mat="ConcreteLightDE",
        plinth_h=0.01, mask=False, collider=False, name="parkhaus_tower_tmp") if False else None
    # Vertical glazing slit strips along tower (flush boxes)
    for fl in range(n_floors):
        yw = y0 + fl * floor_h + 0.9
        if yw + 1.3 > ty_top:
            continue
        quad_face(scene, sfr, 0, 0, 0, 0, 0, "ConcreteLightDE") if False else None
    # Instead: glazing strips on tower using world quads on all 4 sides
    t_corners = [
        (tx - ux0 * t_hu - pvx * t_hv, tz - uz0 * t_hu - pvz * t_hv),
        (tx + ux0 * t_hu - pvx * t_hv, tz + uz0 * t_hu - pvz * t_hv),
        (tx + ux0 * t_hu + pvx * t_hv, tz + uz0 * t_hu + pvz * t_hv),
        (tx - ux0 * t_hu + pvx * t_hv, tz - uz0 * t_hu + pvz * t_hv),
    ]
    for k in range(4):
        a = t_corners[k]; b2 = t_corners[(k + 1) % 4]
        mx, mz = 0.5 * (a[0] + b2[0]), 0.5 * (a[1] + b2[1])
        nx_o, nz_o = mx - tx, mz - tz
        L_o = max(1e-3, math.hypot(nx_o, nz_o)); nx_o /= L_o; nz_o /= L_o
        # Tall vertical glass strip centered
        ax = mx + (ux0 if abs(nx_o) < 0.5 else 0) * 0.0
        # compute along-edge direction
        tx_e = b2[0] - a[0]; tz_e = b2[1] - a[1]
        tl_e = max(1e-3, math.hypot(tx_e, tz_e)); tx_e /= tl_e; tz_e /= tl_e
        mid_x, mid_z = mx, mz
        hw_s = 1.1
        q_a = (mid_x - tx_e * hw_s + nx_o * 0.05, y0 + 1.2, mid_z - tz_e * hw_s + nz_o * 0.05)
        q_b = (mid_x + tx_e * hw_s + nx_o * 0.05, y0 + 1.2, mid_z + tz_e * hw_s + nz_o * 0.05)
        q_c = (mid_x + tx_e * hw_s + nx_o * 0.05, ty_top - 0.9, mid_z + tz_e * hw_s + nz_o * 0.05)
        q_d = (mid_x - tx_e * hw_s + nx_o * 0.05, ty_top - 0.9, mid_z - tz_e * hw_s + nz_o * 0.05)
        add_world_quad(scene, [q_a, q_b, q_c, q_d], "THA7WindowAtlasDE",
                       hint=(nx_o, 0.0, nz_o), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # PARKHAUS sign on tower south & east faces near top
    sign_key = None
    try:
        sign_key = scene.mat_bank.make_shop_sign_tex("PARKHAUS", bg_rgb=(20, 56, 118), fg_rgb=(250, 250, 248))
    except Exception:
        sign_key = None
    if sign_key:
        for k in (0, 1):
            a = t_corners[k]; b2 = t_corners[(k + 1) % 4]
            mx, mz = 0.5 * (a[0] + b2[0]), 0.5 * (a[1] + b2[1])
            nx_o, nz_o = mx - tx, mz - tz
            L_o = max(1e-3, math.hypot(nx_o, nz_o)); nx_o /= L_o; nz_o /= L_o
            tx_e = b2[0] - a[0]; tz_e = b2[1] - a[1]
            tl_e = max(1e-3, math.hypot(tx_e, tz_e)); tx_e /= tl_e; tz_e /= tl_e
            hw_s = min(t_hu, t_hv) * 0.88
            y_s0, y_s1 = ty_top - 2.9, ty_top - 1.5
            add_world_quad(scene, [
                (mx - tx_e * hw_s + nx_o * 0.13, y_s0, mz - tz_e * hw_s + nz_o * 0.13),
                (mx + tx_e * hw_s + nx_o * 0.13, y_s0, mz + tz_e * hw_s + nz_o * 0.13),
                (mx + tx_e * hw_s + nx_o * 0.13, y_s1, mz + tz_e * hw_s + nz_o * 0.13),
                (mx - tx_e * hw_s + nx_o * 0.13, y_s1, mz - tz_e * hw_s + nz_o * 0.13),
            ], sign_key, hint=(nx_o, 0.0, nz_o), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Rooftop utility box + parking deck stripes
    deck = eave + 0.16
    add_world_aabb(scene, cx_b - 2.2, cx_b + 2.2, deck, deck + 1.6, cz_b - 1.6, cz_b + 1.6,
                   "plaster_grey_de", skip_bottom=True, uv_scale=0.6)
    # Parking deck white bay lines on roof
    for k in range(-4, 5):
        vx = cx_b + pvx * k * 2.6 - ux0 * span * 0.14
        vz = cz_b + pvz * k * 2.6 - uz0 * span * 0.14
        add_world_quad(scene, [
            (vx - ux0 * 1.6 - pvx * 0.06, deck + 0.03, vz - uz0 * 1.6 - pvz * 0.06),
            (vx + ux0 * 1.6 - pvx * 0.06, deck + 0.03, vz + uz0 * 1.6 - pvz * 0.06),
            (vx + ux0 * 1.6 + pvx * 0.06, deck + 0.03, vz + uz0 * 1.6 + pvz * 0.06),
            (vx - ux0 * 1.6 + pvx * 0.06, deck + 0.03, vz - uz0 * 1.6 + pvz * 0.06),
        ], "SignWhiteDE", force_up=True, uv_scale=0.5)
    # Parking bays on east clear strip (with parked cars) + second row + cart corral & bollards
    try:
        scene.add_parking_bay(
            [(4014.6, -4245.0), (4026.0, -4245.2), (4026.0, -4225.0), (4014.6, -4224.8)],
            bays=3, angle_deg=90, surface="concrete_conc", with_cars=False,
        )
    except Exception as exc:
        print("  [B1] parkhaus bay warn:", exc)
    try:
        scene.add_parking_bay(
            [(4035.0, -4256.0), (4046.0, -4256.3), (4046.0, -4235.0), (4035.0, -4234.7)],
            bays=3, angle_deg=90, surface="concrete_conc", with_cars=False,
        )
    except Exception as exc:
        print("  [B1] parkhaus bay2 warn:", exc)
    add_cart_corral(scene, 4018.5, -4226.5, yaw_deg=1.5708, carts=2, sign_text="EINKAUFSWAGEN")
    # Cycle 4: Parkhaus forecourt apron, painted symbols & 6 lite flush cars (flat terrace rows)
    add_ground_patch(scene, 4034.6, 4045.8, -4234.8, -4225.2, mat="concrete_block_de", lift=0.032, nx=4, nz=3)
    add_painted_symbol(scene, 4020.6, -4238.0, yaw_deg=90.0, kind="accessible")
    add_painted_symbol(scene, 4043.8, -4252.0, yaw_deg=0.0, kind="accessible")
    add_painted_symbol(scene, 4043.8, -4240.0, yaw_deg=0.0, kind="loading")
    add_parked_car_lite(scene, 4014.3, -4240.0, yaw_deg=90.0, style="sedan", paint_mat="CarSilverLiteDE")
    add_parked_car_lite(scene, 4038.0, -4252.0, yaw_deg=0.0, style="sedan", paint_mat="CarGraphiteLiteDE")
    add_parked_car_lite(scene, 4038.0, -4240.0, yaw_deg=0.0, style="wagon", paint_mat="CarBlueLiteDE")
    # Cycle 5: yellow wheel stops at Parkhaus bays
    for wsx, wsz, wsy in [(4014.3, -4244.6, 0.0), (4025.4, -4235.0, 90.0),
                          (4045.2, -4252.0, 90.0), (4045.2, -4240.0, 90.0)]:
        add_wheel_stop(scene, wsx, wsz, yaw_deg=wsy)
    for bz in (-4244.0, -4238.0, -4232.0):
        add_fast_bollard(scene, 4028.8, bz, height=0.90, radius=0.06, mat="GalvSteelDE")


# ==============================================================================
# Bespoke NE Heroes: Herz Jesu Kirche & Comenius Schule
# ==============================================================================

def build_herz_jesu_kirche(scene, footprints):
    """Refined octagonal Herz Jesu Kirche: lighter verdigris sage roof with radial ribs,
    tall narrow slit windows with deep sandstone surrounds, strong 8 corner buttresses,
    low octagonal lantern, south entrance portico & broad steps, west cloister link."""
    cx, cz = 4182.4, -4199.6
    gy = scene.ground_y(cx, cz)
    y_base = gy - 2.0
    eave_y = gy + 9.55
    apex_y = gy + 14.45  # gentle broad octagonal roof matching DOP20 silhouette

    n = 8
    R = 13.7
    angs = [math.radians(22.5 + k * 45.0) for k in range(n)]
    ring_w = [(cx + R * math.cos(a), cz + R * math.sin(a)) for a in angs]
    ring_l = [wlp(scene, wx, 0.0, wz) for wx, wz in ring_w]
    is_ccw = sum(ring_l[i][0] * ring_l[(i + 1) % n][1] - ring_l[(i + 1) % n][0] * ring_l[i][1] for i in range(n)) > 0.0
    if not is_ccw:
        ring_w = list(reversed(ring_w))
        ring_l = list(reversed(ring_l))

    # 1) 8 wall facets: plinth, warm plaster, sandstone stringcourses
    for i in range(n):
        j = (i + 1) % n
        wa = ring_w[i]; wb = ring_w[j]
        la = wlp(scene, wa[0], 0.0, wa[1]); lb = wlp(scene, wb[0], 0.0, wb[1])
        ex, ey = lb[0] - la[0], lb[1] - la[1]
        Lf = max(1e-3, math.hypot(ex, ey))
        # Outward normal: physics CCW world has (-uz, ux); in local (x, y=north), world dir (dx, dz) -> local (dx, -dz)
        # World edge dir = (wb.x-wa.x, wb.z-wa.z) => local dir (ex, ey) = (dx, -dz).
        # World outward = (-dz_w, dx_w) = (ey, ex) in local coords! Check: dz_w = -ey, dx_w = ex => (-dz_w, dx_w) = (ey, ex).
        nx_l, ny_l = ey / Lf, ex / Lf
        # verify pointing away from center
        mid_lx = 0.5 * (la[0] + lb[0]); mid_ly = 0.5 * (la[1] + lb[1])
        c_l = wlp(scene, cx, 0.0, cz)
        if (mid_lx - c_l[0]) * nx_l + (mid_ly - c_l[1]) * ny_l < 0.0:
            nx_l, ny_l = -nx_l, -ny_l

        def fpt(u_frac, wy, d_out):
            return (la[0] + ex * u_frac + nx_l * d_out, la[1] + ey * u_frac + ny_l * d_out, wy - scene.anchor_y)

        def wpt(u_frac, wy, d_out):
            return (wa[0] + (wb[0] - wa[0]) * u_frac + (nx_l * d_out), wy,
                    wa[1] + (wb[1] - wa[1]) * u_frac - (ny_l * d_out))

        # Wall facet via world quad (hint = world outward normal (ey, 0, -ex)? Check: world outward = (-dz_w, dx_w); dx_w = wb.x-wa.x, dz_w = wb.z-wa.z; local edge (ex,ey) = (dx_w, -dz_w); nx_l = ey/L = -dz_w/L; ny_l = ex/L = dx_w/L.
        # World outward = (nx_w, nz_w) = (ny_l, nx_l)! wait: world x = local x: nx_w = ny_l; world z = -local y: nz_w = -ny_l? Let's derive directly: world outward=(-dz_w, dx_w)/L = (ey, ex)/L = (ny_l, nx_l).
        nx_w, nz_w = ny_l, nx_l
        def q_facet(u0, u1, y0, y1, d, mat, uv=None):
            p0 = (wpt(u0, y0, d), wpt(u1, y0, d), wpt(u1, y1, d), wpt(u0, y1, d))
            add_world_quad(scene, list(p0), mat, hint=(nx_w, 0.0, nz_w), uv_scale=0.35, uv_rect=uv)

        q_facet(0.0, 1.0, y_base, gy + 1.15, 0.0, "plinth_dark_de")
        q_facet(0.0, 1.0, gy + 1.15, eave_y, 0.0, "plaster_warm_de")
        # Sandstone stringcourses
        q_facet(0.0, 1.0, gy + 7.05, gy + 7.40, 0.09, "SandstoneTrimDE")
        q_facet(0.0, 1.0, gy + 9.15, gy + 9.55, 0.13, "SandstoneTrimDE")
        q_facet(0.0, 1.0, gy + 1.12, gy + 1.36, 0.08, "SandstoneTrimDE")

        # South-facing facet index: facet whose midpoint z is max (south = +z)
        mid_wz = 0.5 * (wa[1] + wb[1])
        is_south = (mid_wz > cz + 8.0)

        # Tall narrow slit windows: 3 per facet (2 on south entrance facet flanking portal)
        slit_fracs = (0.26, 0.74) if is_south else (0.28, 0.50, 0.72)
        for uc_f in slit_fracs:
            u0 = uc_f - 0.027
            u1 = uc_f + 0.027
            wy0 = gy + 2.35
            wy1 = gy + 7.15
            # Deep sandstone surround
            q_facet(u0 - 0.052, u1 + 0.052, wy0 - 0.22, wy1 + 0.25, 0.075, "SandstoneTrimDE")
            # Dark recess backing
            q_facet(u0 - 0.022, u1 + 0.022, wy0 - 0.04, wy1 + 0.04, 0.105, "plinth_dark_de")
            # Glass
            q_facet(u0, u1, wy0, wy1, 0.135, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            # Slim white center mullion + 3 horizontal glazing bars
            q_facet(uc_f - 0.006, uc_f + 0.006, wy0, wy1, 0.158, "WhiteFrameDE")
            for frac in (0.25, 0.5, 0.75):
                yb = wy0 + (wy1 - wy0) * frac
                q_facet(u0, u1, yb - 0.010, yb + 0.010, 0.154, "WhiteFrameDE")
            q_facet(u0 - 0.075, u1 + 0.075, wy0 - 0.30, wy0 - 0.20, 0.16, "SandstoneTrimDE")

    # 2) Strong 8 corner buttresses (two-tier projecting outward radially)
    for k in range(n):
        vx, vz = ring_w[k]
        rdx = (vx - cx); rdz = (vz - cz)
        rl = max(1e-3, math.hypot(rdx, rdz))
        ux_b, uz_b = rdx / rl, rdz / rl  # radial outward
        # buttress center shifted outward so base sits on vertex, projecting 0.85m
        bx = vx + ux_b * 0.45
        bz = vz + uz_b * 0.45
        # lower tier (wider) 0.85m wide x 1.05m radial
        add_obb_box(scene, bx, bz, -uz_b, ux_b, 0.44, 0.58, y_base, gy + 4.7, "SandstoneDarkDE",
                    faces="flr", uv_scale=0.45)
        # upper tier narrower
        add_obb_box(scene, bx, bz, -uz_b, ux_b, 0.34, 0.44, gy + 4.7, gy + 8.9, "SandstoneTrimDE",
                    faces="tflr", uv_scale=0.45)
        # sloped cap stone
        add_obb_box(scene, bx + ux_b * 0.05, bz + uz_b * 0.05, -uz_b, ux_b, 0.38, 0.50, gy + 8.9, gy + 9.35,
                    "SandstoneDarkDE", faces="tflr", uv_scale=0.45)

    # 3) Octagonal copper-sage roof with radial seam ribs
    R_roof = R + 0.62
    roof_w = [(cx + R_roof * math.cos(a), cz + R_roof * math.sin(a)) for a in angs]
    # keep consistent CCW order with ring_w
    roof_ring_w = []
    for wx, wz in roof_w:
        roof_ring_w.append((wx, eave_y - 0.10, wz))
    # Determine ordering matching ring_w: build from original angle order then reverse if needed
    is_ccw = sum(ring_l[i][0] * ring_l[(i + 1) % n][1] - ring_l[(i + 1) % n][0] * ring_l[i][1] for i in range(n)) > 0.0
    roof_pts = [(cx + R_roof * math.cos(a), eave_y - 0.10, cz + R_roof * math.sin(a)) for a in angs]
    if not is_ccw:
        roof_pts = list(reversed(roof_pts))
    apex_w = (cx, apex_y, cz)
    for i in range(n):
        j = (i + 1) % n
        add_world_quad(scene, [roof_pts[i], roof_pts[j], apex_w], "CopperSageGreyDE",
                       hint=(0.0, 1.0, 0.0), uv_scale=0.35)
    # Roof ridge seam ribs: from each outer vertex to apex (thin raised wedge)
    apex_l = wlp(scene, apex_w[0], apex_w[1] + 0.05, apex_w[2])
    for i in range(n):
        va = roof_pts[i]
        # perpendicular tangent around rim at vertex
        rdx = va[0] - cx; rdz = va[2] - cz
        rl = max(1e-3, math.hypot(rdx, rdz))
        tx, tz = -rdz / rl, rdx / rl
        hw = 0.17
        add_world_quad(scene, [
            (va[0] - tx * hw, va[1] + 0.09, va[2] - tz * hw),
            (va[0] + tx * hw, va[1] + 0.09, va[2] + tz * hw),
            (apex_w[0] + tx * 0.04, apex_w[1] + 0.10, apex_w[2] + tz * 0.04),
            (apex_w[0] - tx * 0.04, apex_w[1] + 0.10, apex_w[2] - tz * 0.04),
        ], "CopperSageRibDE", force_up=True, uv_scale=0.5)
    # Eave copper fascia ring
    for i in range(n):
        j = (i + 1) % n
        va = roof_pts[i]; vb = roof_pts[j]
        mx, mz = 0.5 * (va[0] + vb[0]), 0.5 * (va[2] + vb[2])
        add_world_quad(scene, [
            (va[0], eave_y - 0.34, va[2]), (vb[0], eave_y - 0.34, vb[2]),
            (vb[0], eave_y - 0.06, vb[2]), (va[0], eave_y - 0.06, va[2]),
        ], "CopperSageRibDE", hint=(mx - cx, 0.0, mz - cz), uv_scale=0.5)

    # 4) Low central octagonal lantern with slit louvres, cornice, verdigris cap & gold cross
    lanR = 3.05
    lan_bot = apex_y - 0.85
    lan_top = apex_y + 1.65
    cap_bot = lan_top + 0.30
    cap_top = lan_top + 2.15
    lcx, lcy, lz0 = wlp(scene, cx, lan_bot, cz)
    _, _, lz1 = wlp(scene, cx, lan_top, cz)
    scene.mesh.add_cylinder_world(lcx, lcy, lz0, lz1, lanR, "plaster_cream_de", segs=8, cap_top=False)
    # 8 sandstone pilasters at lantern vertices
    for k in range(8):
        a = math.radians(k * 45.0)
        px = cx + (lanR + 0.05) * math.cos(a)
        pz = cz + (lanR + 0.05) * math.sin(a)
        add_obb_box(scene, px, pz, math.cos(a), math.sin(a), 0.28, 0.22, lan_bot - 0.2, lan_top + 0.05,
                    "SandstoneTrimDE", faces="flr", uv_scale=0.5)
    # 8 tall louver window openings on lantern facets
    for k in range(8):
        a0 = math.radians(22.5 + k * 45.0)
        pa = (cx + lanR * math.cos(a0), cz + lanR * math.sin(a0))
        pb = (cx + lanR * math.cos(a0 + math.pi / 4), cz + lanR * math.sin(a0 + math.pi / 4))
        mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
        ex_e = pb[0] - pa[0]; ez_e = pb[1] - pa[1]
        el = max(1e-3, math.hypot(ex_e, ez_e)); ux_e, uz_e = ex_e / el, ez_e / el
        nx_o, nz_o = mx - cx, mz - cz
        nl = max(1e-3, math.hypot(nx_o, nz_o)); nx_o /= nl; nz_o /= nl
        hw = 0.82
        q0 = (mx - ux_e * hw + nx_o * 0.06, lan_bot + 0.55, mz - uz_e * hw + nz_o * 0.06)
        q1 = (mx + ux_e * hw + nx_o * 0.06, lan_bot + 0.55, mz + uz_e * hw + nz_o * 0.06)
        q2 = (mx + ux_e * hw + nx_o * 0.06, lan_top - 0.30, mz + uz_e * hw + nz_o * 0.06)
        q3 = (mx - ux_e * hw + nx_o * 0.06, lan_top - 0.30, mz - uz_e * hw + nz_o * 0.06)
        add_world_quad(scene, [q0, q1, q2, q3], "THA7WindowAtlasDE", hint=(nx_o, 0.0, nz_o),
                       uv_rect=(0.05, 0.05, 0.45, 0.95))
        # white mullion
        add_world_quad(scene, [
            (mx - 0.03 + nx_o * 0.10, lan_bot + 0.55, mz - 0.0 + nz_o * 0.10),
            (mx + 0.03 + nx_o * 0.10, lan_bot + 0.55, mz + 0.0 + nz_o * 0.10),
            (mx + 0.03 + nx_o * 0.10, lan_top - 0.30, mz + 0.0 + nz_o * 0.10),
            (mx - 0.03 + nx_o * 0.10, lan_top - 0.30, mz - 0.0 + nz_o * 0.10),
        ], "WhiteFrameDE", hint=(nx_o, 0.0, nz_o), uv_scale=0.5)
    # Lantern cornice + octagonal verdigris cap
    _, _, lcz = wlp(scene, cx, lan_top, cz)
    scene.mesh.add_cylinder_world(lcx, lcy, lcz, lcz + 0.34, lanR + 0.42, "SandstoneTrimDE", segs=8, cap_top=True)
    cap_ring = []
    for k in range(8):
        a = math.radians(22.5 + k * 45.0)
        cap_ring.append((cx + (lanR + 0.42) * math.cos(a), lan_top + 0.32, cz + (lanR + 0.42) * math.sin(a)))
    is_ccw_cap = (sum(wlp(scene, *p)[0] * 0 + 0 for p in cap_ring) == 0)
    # ring in angle increasing order is CCW in local? use hint up on each tri
    cap_apex_w = (cx, cap_top, cz)
    for i in range(8):
        j = (i + 1) % 8
        add_world_quad(scene, [cap_ring[i], cap_ring[j], cap_apex_w], "CopperSageGreyDE",
                       hint=(0.0, 1.0, 0.0), uv_scale=0.4)
    # Gold cross finial
    _, _, fz0 = wlp(scene, cx, cap_top - 0.35, cz)
    _, _, fz1 = wlp(scene, cx, cap_top + 2.15, cz)
    scene.mesh.add_cylinder_world(lcx, lcy, fz0, fz1, 0.085, "GoldFinialDE", segs=8, cap_top=True)
    bar_y = cap_top + 1.72
    add_world_aabb(scene, cx - 0.68, cx + 0.68, bar_y - 0.08, bar_y + 0.08, cz - 0.07, cz + 0.07,
                   "GoldFinialDE", skip_bottom=False, uv_scale=0.5)

    # 5) South entrance portico (facing south = +z edge at z ~ -4186.9), broad steps & doors
    # South facet midpoint z ~ cz + R*sin(67.5) = -4199.6 + 12.66 = -4186.94
    # To be safe place portico from z=-4187.2 to z=-4183.8 (inside footprint z max -4182.4)
    px0, px1 = cx - 3.2, cx + 3.2
    pz_in = -4187.6
    pz_out = -4183.9
    # Portico side walls (two short sandstone cheeks)
    for sx in (px0, px1 - 0.55):
        add_world_aabb(scene, sx, sx + 0.55, gy - 1.2, gy + 4.25, pz_in, pz_out, "SandstoneTrimDE", skip_bottom=True, uv_scale=0.45)
    # Portico front gable wall + triangular pediment
    add_world_aabb(scene, px0, px1, gy + 4.25, gy + 4.78, pz_out - 0.55, pz_out, "SandstoneTrimDE", skip_bottom=True, uv_scale=0.45)
    # Sloped copper pediment roof
    add_world_quad(scene, [(px0 - 0.25, gy + 4.78, pz_out + 0.15), (px1 + 0.25, gy + 4.78, pz_out + 0.15),
                           (cx, gy + 5.75, pz_in + 0.8), (cx, gy + 5.75, pz_in + 0.8)], "CopperSageGreyDE",
                   hint=(0.0, 1.0, 0.4), uv_scale=0.4)
    # Portico roof slab over entrance
    add_world_aabb(scene, px0 - 0.2, px1 + 0.2, gy + 4.18, gy + 4.38, pz_in, pz_out + 0.2, "CopperSageGreyDE", skip_bottom=True, uv_scale=0.45)
    # Recessed dark double door + frame on front wall (facing south +z)
    add_world_quad(scene, [(cx - 1.45, gy + 0.15, pz_out + 0.03), (cx + 1.45, gy + 0.15, pz_out + 0.03),
                           (cx + 1.45, gy + 3.15, pz_out + 0.03), (cx - 1.45, gy + 3.15, pz_out + 0.03)],
                   "DoorDarkDE", hint=(0.0, 0.0, 1.0), uv_scale=0.5)
    add_world_quad(scene, [(cx - 0.05, gy + 0.15, pz_out + 0.06), (cx + 0.05, gy + 0.15, pz_out + 0.06),
                           (cx + 0.05, gy + 3.15, pz_out + 0.06), (cx - 0.05, gy + 3.15, pz_out + 0.06)],
                   "SandstoneTrimDE", hint=(0.0, 0.0, 1.0), uv_scale=0.5)
    # Broad 3-step sandstone plinth stairs descending south
    for st_i, (z_max, y_top) in enumerate(((pz_out + 1.15, gy + 0.34), (pz_out + 0.75, gy + 0.18), (pz_out + 0.35, gy + 0.04))):
        add_world_aabb(scene, cx - 2.9, cx + 2.9, gy - 0.9, y_top, pz_out, z_max, "granite_de", skip_bottom=True, uv_scale=0.5)

    # 6) West cloister link between church (x~4168.7) and annex (x~4158.7) across z -4204.5..-4199.5
    cl_x0, cl_x1 = 4158.4, 4169.2
    cl_z0, cl_z1 = -4204.6, -4199.7
    cl_g0 = min(scene.ground_y(cl_x0, cl_z0), scene.ground_y(cl_x1, cl_z1)) - 0.3
    cl_eave = cl_g0 + 3.55
    # 4 sandstone piers along south edge (z=cl_z1-0.45) + north wall back
    for px in (cl_x0 + 0.45, cl_x0 + 3.4, cl_x0 + 6.4, cl_x1 - 0.45):
        add_world_aabb(scene, px - 0.34, px + 0.34, cl_g0, cl_eave, cl_z1 - 0.72, cl_z1 - 0.04, "SandstoneTrimDE", skip_bottom=True, uv_scale=0.5)
    add_world_aabb(scene, cl_x0, cl_x1, cl_g0, cl_eave, cl_z0, cl_z0 + 0.45, "plaster_warm_de", skip_bottom=True, uv_scale=0.4)
    # Cloister gable roof (ridge along x, slopes north/south)
    cl_ridge_y = cl_eave + 1.35
    mid_z = 0.5 * (cl_z0 + cl_z1)
    add_world_quad(scene, [(cl_x0 - 0.15, cl_eave - 0.06, cl_z1 + 0.18), (cl_x1 + 0.15, cl_eave - 0.06, cl_z1 + 0.18),
                           (cl_x1 + 0.15, cl_ridge_y, mid_z), (cl_x0 - 0.15, cl_ridge_y, mid_z)], "roof_clay_de",
                   hint=(0.0, 1.0, 0.5), uv_scale=0.4)
    add_world_quad(scene, [(cl_x0 - 0.15, cl_eave - 0.06, cl_z0 - 0.18), (cl_x1 + 0.15, cl_eave - 0.06, cl_z0 - 0.18),
                           (cl_x1 + 0.15, cl_ridge_y, mid_z), (cl_x0 - 0.15, cl_ridge_y, mid_z)], "roof_clay_de",
                   hint=(0.0, 1.0, -0.5), uv_scale=0.4)
    # Gable triangle filler at both ends
    for gx in (cl_x0, cl_x1):
        add_world_quad(scene, [(gx, cl_eave, cl_z0), (gx, cl_eave, cl_z1), (gx, cl_ridge_y, mid_z)],
                       "plaster_warm_de", hint=(-1 if gx == cl_x0 else 1, 0.0, 0.0), uv_scale=0.4)
    # Arcade dark arch openings on south face between piers (flush dark recesses)
    for ax in (cl_x0 + 1.95, cl_x0 + 4.95):
        add_world_quad(scene, [(ax - 1.05, cl_g0 + 0.25, cl_z1 - 0.16), (ax + 1.05, cl_g0 + 0.25, cl_z1 - 0.16),
                               (ax + 1.05, cl_eave - 0.55, cl_z1 - 0.16), (ax - 1.05, cl_eave - 0.55, cl_z1 - 0.16)],
                       "DoorDarkDE", hint=(0.0, 0.0, 1.0), uv_scale=0.5)
    # Dark bronze silhouette/statue accent + forecourt furniture near south entrance
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4175.0, -4179.5), pad=1.2, radius=1.1, yaw=0.0, length=1.85, add_collider=False)
    add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4189.5, -4179.5), pad=1.2, radius=1.1, yaw=0.0, length=1.85, add_collider=False)
    add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4167.5, -4181.5), pad=1.3, radius=0.8, yaw=0.0, with_shrub=True, seed=61, add_collider=False)
    add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4196.5, -4181.0), pad=1.3, radius=0.8, yaw=0.4, with_shrub=True, seed=62, add_collider=False)
    footprints.append((cx, cz, 14.5, 14.5, 1.0, 0.0))
    footprints.append(((cl_x0 + cl_x1) * 0.5, (cl_z0 + cl_z1) * 0.5, 6.0, 3.0, 1.0, 0.0))
    scene.register_collision_box("ks047_herz_jesu_col", "structure", cx, cz, 21.0, 21.0, 0.0, gy, 22.5)


def build_comenius_schule(scene, footprints):
    """Bespoke multi-wing Johann-Amos-Comenius-Schule (relation/5230018): 3F gabled wings,
    rich school window grids with reveals, stringcourses, entrance portal & PIL sign, stairwell."""
    wings = [
        ("comenius_west_main", [(4341.8, -4136.4), (4364.2, -4134.2), (4365.0, -4178.2), (4355.2, -4179.4)],
         3, 3.15, "plaster_cream_de", "roof_slate_de"),
        ("comenius_link_nw", [(4358.8, -4111.2), (4368.8, -4109.6), (4368.8, -4131.2), (4358.8, -4131.8)],
         3, 3.15, "plaster_warm_de", "roof_slate_de"),
        ("comenius_east_a", [(4369.0, -4123.2), (4416.0, -4124.4), (4416.0, -4132.4), (4369.0, -4131.8)],
         2, 3.25, "plaster_cream_de", "roof_slate_de"),
        ("comenius_east_b", [(4424.0, -4123.8), (4462.0, -4124.8), (4462.0, -4132.8), (4424.0, -4132.6)],
         2, 3.25, "plaster_cream_de", "roof_slate_de"),
    ]
    sign_key = None
    try:
        sign_key = scene.mat_bank.make_shop_sign_tex("COMENIUS SCHULE", bg_rgb=(28, 66, 72), fg_rgb=(248, 246, 240))
    except Exception:
        sign_key = None
    main_fr = None
    main_bh = None
    for wname, corners, floors, floor_h, wmat, rmat in wings:
        if not quad_clear(scene, corners, expand=0.50, step=2.2):
            print(f"  [B2] WARN hero wing {wname} not clear of asphalt, skipping")
            continue
        bh = scene.add_building(
            corners, floors=floors, floor_h=floor_h, roof="gable",
            roof_mat=rmat, wall_mat=wmat, plinth_h=0.70, mask=False, collider=False,
            name=wname,
        )
        add_footprint_obb(footprints, corners)
        register_collision_for_rect(scene, corners, wname + "_col", "building",
                                    bh.ground_y_min, bh.plinth_h + floors * floor_h + bh.roof_h, scale=0.92)
        faces = [(str(i), bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
        faces.sort(key=lambda t: -t[1])
        main_fk = faces[0][0]
        y0 = bh.plinth_top_y
        eave = bh.eave_y
        if wname == "comenius_west_main":
            main_fr = bh.faces[main_fk]
            main_bh = bh
        for rank, (fk, L) in enumerate(faces):
            fr = bh.faces[fk]
            if L < 4.2:
                continue
            # Stone stringcourses between floors
            for fl in range(1, floors):
                yb = y0 + fl * floor_h - 0.16
                quad_face(scene, fr, 0.25, L - 0.25, yb, yb + 0.22, 0.07, "plaster_grey_de", uv=(0, 0, 1, 1))
            # Window grid: 3-4 bays on long faces, 2 on short
            if rank == 0:
                bays = max(2, min(4, int(round(L / 9.5))))
                fl_cap = floors
            elif L >= 15.0:
                bays = max(2, min(3, int(round(L / 12.0))))
                fl_cap = floors
            else:
                bays = 2 if L >= 8.0 else 1
                fl_cap = floors
            usable = max(1.0, L - 1.4)
            bw = usable / bays
            ww = min(1.62, bw * 0.56)
            wh = min(1.72, floor_h - 1.15)
            for fl in range(fl_cap):
                wy = y0 + fl * floor_h + 0.88
                if wy + wh > eave - 0.22:
                    wy = max(y0 + fl * floor_h + 0.35, eave - 0.22 - wh)
                for b_i in range(bays):
                    uc = 0.70 + (b_i + 0.5) * bw
                    emit_window(scene, fr, uc, wy, ww, wh, "WhiteFrameDE",
                                style=("casement" if (rank == 0 or L >= 12.0) else "light"))
        # Entrance portal + PIL sign on main wing's longest face
        if wname == "comenius_west_main":
            fr = bh.faces[main_fk]
            L = fr["L"]
            eu = find_clear_u_on_face(scene, fr, L, L * 0.52, depth_need=1.35, half_span=0.16)
            if eu is None:
                eu = L * 0.52
            emit_entry_door(scene, fr, eu, floor_h, y0, frame_mat="DarkMetalFrameDE", with_canopy=True, max_clear_d=1.55)
            # Wider stone entrance surround + steps
            quad_face(scene, fr, eu - 1.5, eu - 1.05, y0, y0 + 2.75, 0.09, "plaster_grey_de", uv=(0, 0, 1, 1))
            quad_face(scene, fr, eu + 1.05, eu + 1.5, y0, y0 + 2.75, 0.09, "plaster_grey_de", uv=(0, 0, 1, 1))
            if sign_key:
                quad_face(scene, fr, eu - 4.6, eu + 4.6, y0 + 3.15, y0 + 3.82, 0.14, sign_key, uv=(0, 0, 1, 1))
            # Vertical glazed stairwell bay centered on opposite long face
            opp_fk = faces[1][0]
            ofr = bh.faces[opp_fk]
            oL = ofr["L"]
            su = oL * 0.5
            quad_face(scene, ofr, su - 1.25, su + 1.25, y0 + 0.25, eave - 0.45, 0.04, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
            quad_face(scene, ofr, su - 1.32, su + 1.32, y0 + 0.20, y0 + 0.32, 0.07, "WhiteFrameDE", uv=(0, 0, 1, 1))
            quad_face(scene, ofr, su - 1.32, su + 1.32, eave - 0.55, eave - 0.40, 0.07, "WhiteFrameDE", uv=(0, 0, 1, 1))
            for du in (-1.28, 0.0, 1.28):
                quad_face(scene, ofr, su + du - 0.06, su + du + 0.06, y0 + 0.25, eave - 0.45, 0.065, "WhiteFrameDE", uv=(0, 0, 1, 1))
            for fl in range(1, floors):
                ym = y0 + fl * floor_h - 0.1
                quad_face(scene, ofr, su - 1.28, su + 1.28, ym - 0.07, ym + 0.07, 0.065, "WhiteFrameDE", uv=(0, 0, 1, 1))
        # Roof ridge vents / chimneys
        cx_w = sum(p[0] for p in corners) / 4.0
        cz_w = sum(p[1] for p in corners) / 4.0
        top_w = bh.eave_y + bh.roof_h
        add_chimney(scene, cx_w, cz_w, bh.eave_y + bh.roof_h * 0.3, top_w + 1.35, mat="brick_red_de", hw=0.9, hd=0.8)
        if wname == "comenius_west_main":
            # Roof skylight strips on west main wing
            L0w = bh.faces["0"]["L"]; L1w = bh.faces["1"]["L"]
            lfks = ["0", "2"] if L0w >= L1w else ["1", "3"]
            for lfk in lfks:
                for u_frac in (0.22, 0.62):
                    for t_up in (0.42,):
                        p0 = _roof_slope_pt(bh, lfk, u_frac, t_up - 0.05)
                        p1 = _roof_slope_pt(bh, lfk, u_frac + 0.16, t_up - 0.05)
                        p2 = _roof_slope_pt(bh, lfk, u_frac + 0.16, t_up + 0.05)
                        p3 = _roof_slope_pt(bh, lfk, u_frac, t_up + 0.05)
                        add_world_quad(scene, [(p[0], p[1] + 0.08, p[2]) for p in (p0, p1, p2, p3)],
                                       "SkyGlassDE", force_up=True, uv_scale=0.4)
    # Schoolyard courtyard tree protection footprint
    footprints.append((4398.0, -4128.0, 55.0, 22.0, 0.96, 0.27))


# ==============================================================================
# Bespoke SE Hero: Fraenkische Hofanlage
# ==============================================================================

def build_fraenkische_hofanlage(scene, gt, footprints):
    """Bespoke multi-wing historic Fraenkische Hofanlage (Building_DEHE06180000K7gy):
    U-shaped sandstone/timber-framed main farmhouse along Korbacher Strasse, west slate-roofed
    barn with arched oak gate, east clay-roofed stable shed enclosing a wide cobbled courtyard,
    protruding dark-oak Fachwerk, shutters, ridge tiles, wrought-iron weathervane and
    terrain-following sandstone garden walls."""
    b, rect = _find_bld_rect(gt, HOFANLAGE_ID)
    corners = ensure_ccw_world(rect)
    cx = sum(p[0] for p in corners) / 4.0
    cz = sum(p[1] for p in corners) / 4.0
    e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
    e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
    L0, L1 = math.hypot(*e0), math.hypot(*e1)
    if L0 >= L1:
        ux, uz = e0[0] / L0, e0[1] / L0
        L_full, W_full = L0, L1
    else:
        ux, uz = e1[0] / L1, e1[1] / L1
        L_full, W_full = L1, L0
    vx, vz = -uz, ux

    def wpt_local(u, v):
        return (cx + ux * u + vx * v, cz + uz * u + vz * v)

    def wing_corners(u0, u1, v0, v1):
        return [wpt_local(u0, v0), wpt_local(u1, v0), wpt_local(u1, v1), wpt_local(u0, v1)]

    hu = L_full * 0.5
    hv = W_full * 0.5
    # Connected U-shaped courtyard plan inside original parcel envelope:
    #   main farmhouse runs along the Korbacher street side (v 0.6..hv-0.15),
    #   slate barn attaches at the west end (u -hu..-7.2), stable shed at the east end (u 7.0..hu),
    #   wide cobbled courtyard opens to the north between the wings.
    wings = [
        ("hof_main", (-hu + 0.15, hu - 0.15, 0.6, hv - 0.15), 2, 3.42, "stone_wall_de", "RoofClayReliefDE", 0.84),
        ("hof_barn", (-hu + 0.15, -7.2, -hv + 0.15, 0.6), 1, 4.55, "brick_sand_de", "RoofSlateReliefDE", 0.98),
        ("hof_stable", (7.0, hu - 0.15, -hv + 0.15, 0.6), 1, 3.30, "plaster_warm_de", "RoofClayReliefDE", 0.74),
    ]
    wing_bh = {}
    for wname, (u0, u1, v0, v1), floors, fh, wmat, rmat, ph in wings:
        wc = ensure_ccw_world(wing_corners(u0, u1, v0, v1))
        if not quad_clear(scene, wc, expand=0.42, step=1.2):
            print(f"  [B9] WARN Hofanlage wing {wname} not clear")
            continue
        bh = scene.add_building(wc, floors=floors, floor_h=fh, roof="gable", roof_mat=rmat,
                                wall_mat=wmat, plinth_h=ph, mask=False, collider=False, name=wname)
        wing_bh[wname] = bh
        add_footprint_obb(footprints, wc)
        register_collision_for_rect(scene, wc, wname + "_col", "building", bh.ground_y_min,
                                    bh.plinth_h + floors * fh + bh.roof_h, scale=0.94)
        y0 = bh.plinth_top_y
        eave = bh.eave_y
        faces = [(str(i), bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
        faces.sort(key=lambda t: -t[1])
        # Ridge cap tiles along each wing ridge
        add_ridge_cap(scene, bh, wc, "gable", rmat, span_pad=0.16)

        for rank, (fk, L) in enumerate(faces):
            fr = bh.faces[fk]
            if L < 2.8:
                continue
            nx_w, nz_w = fr["nx"], fr["nz"]
            nu = nx_w * ux + nz_w * uz
            nv = nx_w * vx + nz_w * vz
            p0x, p0z = fr["p0"]
            # Local u-coordinate of face start along the wing's main axis (for visible central span)
            s0_u = (p0x - cx) * ux + (p0z - cz) * uz

            if wname == "hof_main":
                # Main farmhouse: 2 storeys, Fachwerk upper floor, green shutters, sandstone details
                is_street = nv > 0.5
                is_court = nv < -0.5
                is_gable = abs(nu) > 0.55
                if is_street:
                    nb = 6
                    bw = (L - 1.6) / nb
                    for fl in range(2):
                        wy = y0 + fl * fh + 0.84
                        for bi in range(nb):
                            uc = 0.8 + (bi + 0.5) * bw
                            if fl == 0 and bi == 2:
                                # Historic sandstone-framed oak entrance door
                                quad_face(scene, fr, uc - 0.78, uc + 0.78, y0 + 0.0, y0 + 2.86, 0.055, "SandstoneTrimDE", uv=(0, 0, 1, 1))
                                quad_face(scene, fr, uc - 0.56, uc + 0.56, y0 + 0.03, y0 + 2.50, 0.09, "DarkTimberDE", uv=(0, 0, 1, 1))
                                quad_face(scene, fr, uc - 0.04, uc + 0.04, y0 + 0.03, y0 + 2.50, 0.12, "SandstoneTrimDE", uv=(0, 0, 1, 1))
                                quad_face(scene, fr, uc - 0.86, uc + 0.86, y0 + 2.86, y0 + 3.06, 0.10, "SandstoneDarkDE", uv=(0, 0, 1, 1))
                                quad_face(scene, fr, uc + 0.30, uc + 0.40, y0 + 1.15, y0 + 1.32, 0.14, "GoldFinialDE", uv=(0, 0, 1, 1))
                                continue
                            emit_window(scene, fr, uc, wy, 0.96, 1.32, "WhiteFrameDE", style="historic")
                            if fl == 1 or bi % 2 == 0:
                                quad_face(scene, fr, uc - 0.50 - 0.42, uc - 0.50, wy, wy + 1.32, 0.085, "ShutterGreenDE", uv=(0, 0, 1, 1))
                                quad_face(scene, fr, uc + 0.50, uc + 0.50 + 0.42, wy, wy + 1.32, 0.085, "ShutterGreenDE", uv=(0, 0, 1, 1))
                    # Sandstone ground-floor string course + plinth top band
                    quad_face(scene, fr, 0.15, L - 0.15, y0 - 0.12, y0 + 0.10, 0.075, "SandstoneTrimDE", uv=(0, 0, 1, 1))
                    # Protruding dark-oak Fachwerk: sill, jetty floor beam, wall plate, posts, diagonal braces
                    emit_frame_box(scene, fr, 0.05, L - 0.05, y0 + 0.14, y0 + 0.30, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, 0.02, L - 0.02, y0 + fh - 0.12, y0 + fh + 0.13, 0.0, 0.14, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, 0.02, L - 0.02, eave - 0.19, eave - 0.02, 0.0, 0.11, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    for bi in range(nb + 1):
                        up = min(L - 0.09, max(0.09, 0.8 + bi * bw - 0.5 * bw + 0.0))
                        # posts at bay boundaries instead:
                        up = min(L - 0.09, max(0.09, 0.8 + bi * bw))
                        emit_frame_box(scene, fr, up - 0.075, up + 0.075, y0 + 0.10, eave - 0.14, 0.0, 0.108,
                                       "DarkTimberDE", faces="flr", uv_scale=0.45)
                    # Diagonal oak braces in upper-floor end & middle bays
                    for bi in (0, nb - 1, nb // 2):
                        ua = 0.8 + bi * bw + 0.10
                        ub = 0.8 + (bi + 1) * bw - 0.10
                        add_fachwerk_diag(scene, fr, ua, y0 + fh + 0.18, ub, eave - 0.28, "DarkTimberDE")
                        if bi in (0, nb - 1):
                            add_fachwerk_diag(scene, fr, ub, y0 + fh + 0.18, ua, eave - 0.28, "DarkTimberDE")
                    # Jetty corbel blocks under overhanging floor beam
                    for bi in range(0, nb + 1, 2):
                        up = min(L - 0.18, max(0.18, 0.8 + bi * bw))
                        emit_frame_box(scene, fr, up - 0.08, up + 0.08, y0 + fh - 0.42, y0 + fh - 0.12, 0.0, 0.17,
                                       "DarkTimberDE", faces="flr", uv_scale=0.45)
                    # Cycle 5: denser timber bay framing - lintels, sills, foot braces, corbels & shadow line
                    emit_frame_box(scene, fr, 0.04, L - 0.04, y0 + fh - 0.135, y0 + fh - 0.110, 0.0, 0.115,
                                   "plinth_dark_de", faces="lr", uv_scale=0.6)
                    for bi in range(nb):
                        uc = 0.8 + (bi + 0.5) * bw
                        if bi == 2:
                            # door bay gets a heavy timber lintel only
                            emit_frame_box(scene, fr, uc - 0.86, uc + 0.86, y0 + 3.08, y0 + 3.24, 0.0, 0.13,
                                           "DarkTimberDE", faces="tflr", uv_scale=0.45)
                        else:
                            emit_frame_box(scene, fr, uc - 0.62, uc + 0.62, y0 + 0.66, y0 + 0.80, 0.0, 0.115,
                                           "DarkTimberDE", faces="tflr", uv_scale=0.45)
                        emit_frame_box(scene, fr, uc - 0.62, uc + 0.62, y0 + fh + 2.22, y0 + fh + 2.36, 0.0, 0.12,
                                       "DarkTimberDE", faces="tflr", uv_scale=0.45)
                    for bi in range(nb + 1):
                        up = min(L - 0.18, max(0.18, 0.8 + bi * bw))
                        emit_frame_box(scene, fr, up - 0.082, up + 0.082, y0 + fh - 0.36, y0 + fh - 0.12, 0.0, 0.155,
                                       "DarkTimberDE", faces="flr", uv_scale=0.45)
                        # short 45-deg foot braces flanking each post base on the ground floor
                        if 0.9 < up < L - 0.9:
                            add_fachwerk_diag(scene, fr, up - 0.06, y0 + 0.34, up - 0.48, y0 + 0.86,
                                              "DarkTimberDE", half_w=0.055)
                            add_fachwerk_diag(scene, fr, up + 0.06, y0 + 0.34, up + 0.48, y0 + 0.86,
                                              "DarkTimberDE", half_w=0.055)
                    # Additional upper-floor diagonal braces in remaining bays
                    for bi in range(nb):
                        if bi in (0, nb - 1, nb // 2):
                            continue
                        ua = 0.8 + bi * bw + 0.12
                        ub = 0.8 + (bi + 1) * bw - 0.12
                        if (bi % 2) == 0:
                            add_fachwerk_diag(scene, fr, ua, y0 + fh + 0.20, ub, eave - 0.30, "DarkTimberDE", half_w=0.06)
                        else:
                            add_fachwerk_diag(scene, fr, ub, y0 + fh + 0.20, ua, eave - 0.30, "DarkTimberDE", half_w=0.06)
                elif is_court:
                    # Courtyard-facing north wall: visible central 55% span only (ends hidden by barn/stable)
                    span = L * 0.54
                    u_start = (L - span) * 0.5
                    nb = 4
                    bw = (span - 1.0) / nb
                    for fl in range(2):
                        wy = y0 + fl * fh + 0.84
                        for bi in range(nb):
                            uc = u_start + 0.5 + (bi + 0.5) * bw
                            emit_window(scene, fr, uc, wy, 0.94, 1.30, "WhiteFrameDE", style="historic")
                            if fl == 1:
                                quad_face(scene, fr, uc - 0.50 - 0.40, uc - 0.50, wy, wy + 1.30, 0.085, "ShutterGreenDE", uv=(0, 0, 1, 1))
                                quad_face(scene, fr, uc + 0.50, uc + 0.50 + 0.40, wy, wy + 1.30, 0.085, "ShutterGreenDE", uv=(0, 0, 1, 1))
                    # Courtyard timber jetty beam, wall plate, posts and braces over visible span
                    emit_frame_box(scene, fr, 0.05, L - 0.05, y0 + 0.14, y0 + 0.30, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, 0.02, L - 0.02, y0 + fh - 0.12, y0 + fh + 0.13, 0.0, 0.14, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, 0.02, L - 0.02, eave - 0.19, eave - 0.02, 0.0, 0.11, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    for bi in range(nb + 1):
                        up = u_start + 0.5 + bi * (bw - 1.0 / nb)
                        up = u_start + 0.5 + bi * ((span - 1.0) / nb)
                        if up > L - 0.12:
                            up = L - 0.12
                        emit_frame_box(scene, fr, up - 0.075, up + 0.075, y0 + 0.10, eave - 0.14, 0.0, 0.108,
                                       "DarkTimberDE", faces="flr", uv_scale=0.45)
                    for bi in (0, nb - 1):
                        ua = u_start + 0.5 + bi * bw + 0.10
                        ub = u_start + 0.5 + (bi + 1) * bw - 0.10
                        add_fachwerk_diag(scene, fr, ua, y0 + fh + 0.18, ub, eave - 0.28, "DarkTimberDE")
                        add_fachwerk_diag(scene, fr, ub, y0 + fh + 0.18, ua, eave - 0.28, "DarkTimberDE")
                    # Cycle 5: denser courtyard-facing bay framing with lintels, sills, braces & corbels
                    emit_frame_box(scene, fr, 0.04, L - 0.04, y0 + fh - 0.135, y0 + fh - 0.110, 0.0, 0.115,
                                   "plinth_dark_de", faces="lr", uv_scale=0.6)
                    for bi in range(nb):
                        uc = u_start + 0.5 + (bi + 0.5) * bw
                        emit_frame_box(scene, fr, uc - 0.62, uc + 0.62, y0 + 0.66, y0 + 0.80, 0.0, 0.115,
                                       "DarkTimberDE", faces="tflr", uv_scale=0.45)
                        emit_frame_box(scene, fr, uc - 0.62, uc + 0.62, y0 + fh + 2.20, y0 + fh + 2.34, 0.0, 0.12,
                                       "DarkTimberDE", faces="tflr", uv_scale=0.45)
                    for bi in range(nb + 1):
                        up = u_start + 0.5 + bi * ((span - 1.0) / nb)
                        if up > L - 0.14:
                            up = L - 0.14
                        emit_frame_box(scene, fr, up - 0.082, up + 0.082, y0 + fh - 0.36, y0 + fh - 0.12, 0.0, 0.155,
                                       "DarkTimberDE", faces="flr", uv_scale=0.45)
                        add_fachwerk_diag(scene, fr, up - 0.06, y0 + 0.34, up - 0.44, y0 + 0.84,
                                          "DarkTimberDE", half_w=0.052)
                        add_fachwerk_diag(scene, fr, up + 0.06, y0 + 0.34, up + 0.44, y0 + 0.84,
                                          "DarkTimberDE", half_w=0.052)
                    for bi in (1, nb - 2):
                        ua = u_start + 0.5 + bi * bw + 0.12
                        ub = u_start + 0.5 + (bi + 1) * bw - 0.12
                        add_fachwerk_diag(scene, fr, ua, y0 + fh + 0.20, ub, eave - 0.30, "DarkTimberDE", half_w=0.06)
                        add_fachwerk_diag(scene, fr, ub, y0 + fh + 0.20, ua, eave - 0.30, "DarkTimberDE", half_w=0.06)
                elif is_gable:
                    # Gable end wall (visible above lower side wings): windows + Fachwerk king-post/struts
                    for fl in range(2):
                        wy = y0 + fl * fh + 0.84
                        for uc in (L * 0.32, L * 0.68) if fl == 0 else (L * 0.34, L * 0.66):
                            emit_window(scene, fr, uc, wy, 0.90, 1.28, "WhiteFrameDE", style="historic")
                    emit_frame_box(scene, fr, 0.04, L - 0.04, y0 + fh - 0.12, y0 + fh + 0.12, 0.0, 0.12, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, 0.04, L - 0.04, eave - 0.18, eave - 0.02, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    # King post + collar beam + diagonal struts in gable triangle
                    y_r = eave + bh.roof_h
                    emit_frame_box(scene, fr, L * 0.5 - 0.075, L * 0.5 + 0.075, eave - 0.05, y_r - 0.12, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    add_fachwerk_diag(scene, fr, L * 0.5 - 0.06, eave + bh.roof_h * 0.16, L * 0.5 - L * 0.24, eave + 0.12, "DarkTimberDE", half_w=0.07)
                    add_fachwerk_diag(scene, fr, L * 0.5 + 0.06, eave + bh.roof_h * 0.16, L * 0.5 + L * 0.24, eave + 0.12, "DarkTimberDE", half_w=0.07)
                    # Small attic window in gable
                    if bh.roof_h >= 1.5:
                        emit_window(scene, fr, L * 0.5, eave + bh.roof_h * 0.18, 0.78, min(0.82, bh.roof_h * 0.34), "WhiteFrameDE", style="mini")

            elif wname == "hof_barn":
                # West slate-roofed barn: brick/stone with projecting gable framing, arched oak gate to courtyard
                is_court_gable = nu > 0.5   # face at u=-7.2 looks east into courtyard
                for fl in range(1):
                    for bi in range(2):
                        if is_court_gable and bi == 1:
                            continue
                        uc = L * (0.26 + 0.48 * bi)
                        emit_window(scene, fr, uc, y0 + 1.95, 0.72, 0.92, "DarkTimberDE", style="mini")
                emit_frame_box(scene, fr, 0.04, L - 0.04, y0 + 0.08, y0 + 0.24, 0.0, 0.09, "DarkTimberDE", faces="flr", uv_scale=0.45)
                emit_frame_box(scene, fr, 0.04, L - 0.04, eave - 0.16, eave - 0.02, 0.0, 0.095, "DarkTimberDE", faces="flr", uv_scale=0.45)
                if is_court_gable:
                    gc = L * 0.5
                    # Sandstone arched portal + double oak gate with iron strap hinges & lantern
                    quad_face(scene, fr, gc - 2.15, gc + 2.15, y0 - 0.10, y0 + 4.15, 0.07, "SandstoneTrimDE", uv=(0, 0, 1, 1))
                    quad_face(scene, fr, gc - 1.76, gc + 1.76, y0 + 0.02, y0 + 3.72, 0.10, "DarkTimberDE", uv=(0, 0, 1, 1))
                    quad_face(scene, fr, gc - 0.07, gc + 0.07, y0 + 0.02, y0 + 3.72, 0.13, "SandstoneTrimDE", uv=(0, 0, 1, 1))
                    for yb in (y0 + 1.05, y0 + 2.35):
                        quad_face(scene, fr, gc - 1.68, gc + 1.68, yb - 0.055, yb + 0.055, 0.145, "GalvSteelDE", uv=(0, 0, 1, 1))
                    # Keystone + sandstone arch apex block
                    quad_face(scene, fr, gc - 0.30, gc + 0.30, y0 + 3.76, y0 + 4.24, 0.13, "SandstoneDarkDE", uv=(0, 0, 1, 1))
                    # Cycle 5: curved sandstone arch voussoir ring framing the oak gate + plank seams
                    for kv in range(5):
                        ua_v = gc - 1.92 + 3.84 * kv / 5.0
                        ub_v = gc - 1.92 + 3.84 * (kv + 1) / 5.0
                        um_v = 0.5 * (ua_v + ub_v)
                        rise_v = 0.20 * (1.0 - ((um_v - gc) / 1.92) ** 2)
                        emit_frame_box(scene, fr, ua_v + 0.015, ub_v - 0.015, y0 + 3.84 + rise_v, y0 + 4.08 + rise_v,
                                       0.0, 0.165, "SandstoneTrimDE", faces="tflr", uv_scale=0.5)
                    for du_p in (-1.12, -0.40, 0.40, 1.12):
                        quad_face(scene, fr, gc + du_p - 0.022, gc + du_p + 0.022, y0 + 0.04, y0 + 3.70,
                                  0.118, "plinth_dark_de", uv=(0, 0, 1, 1))
                    # Wrought-iron lantern above gate
                    emit_frame_box(scene, fr, gc - 0.10, gc + 0.10, y0 + 3.58, y0 + 3.80, 0.13, 0.27,
                                   "DoorDarkDE", faces="tflr", uv_scale=0.6)
                    quad_face(scene, fr, gc - 0.065, gc + 0.065, y0 + 3.63, y0 + 3.76, 0.285, "GoldFinialDE", uv=(0, 0, 1, 1))
                    # Upper hayloft hatch + hoist beam projection (dark box protruding over gate)
                    quad_face(scene, fr, L * 0.42, L * 0.58, eave - 1.75, eave - 0.72, 0.075, "DarkTimberDE", uv=(0, 0, 1, 1))
                    emit_frame_box(scene, fr, L * 0.47, L * 0.53, eave - 0.95, eave - 0.72, 0.0, 0.62, "DarkTimberDE", faces="tflr", uv_scale=0.5)
                    # Gable Fachwerk vertical king post + collar + diagonal braces
                    y_r = eave + bh.roof_h
                    emit_frame_box(scene, fr, L * 0.5 - 0.085, L * 0.5 + 0.085, eave - 0.04, y_r - 0.10, 0.0, 0.11, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, L * 0.30, L * 0.70, eave + bh.roof_h * 0.32, eave + bh.roof_h * 0.32 + 0.16, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    add_fachwerk_diag(scene, fr, L * 0.5 - 0.05, eave + bh.roof_h * 0.36, L * 0.27, eave + 0.14, "DarkTimberDE", half_w=0.065)
                    add_fachwerk_diag(scene, fr, L * 0.5 + 0.05, eave + bh.roof_h * 0.36, L * 0.73, eave + 0.14, "DarkTimberDE", half_w=0.065)
                    # Vertical timber posts on gable
                    for fx in (0.12, 0.88):
                        up = L * fx
                        emit_frame_box(scene, fr, up - 0.07, up + 0.07, y0, eave - 0.10, 0.0, 0.095, "DarkTimberDE", faces="flr", uv_scale=0.45)
                else:
                    # Side walls: wall anchors / timber bands + small louver vents
                    if L >= 4.0:
                        for bi in range(2):
                            uc = L * (0.30 + 0.40 * bi)
                            emit_window(scene, fr, uc, y0 + 2.35, 0.62, 0.78, "DarkTimberDE", style="mini")
                    for fx in (0.10, 0.90):
                        up = L * fx
                        emit_frame_box(scene, fr, up - 0.075, up + 0.075, y0, eave - 0.10, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    # 3D corbelled brick buttress piers on outer long wall
                    if abs(nu) < 0.4 and abs(nv) > 0.5 and L >= 4.0:
                        for fx in (0.28, 0.72):
                            up = L * fx
                            emit_frame_box(scene, fr, up - 0.24, up + 0.24, y0 - 0.35, y0 + 1.55, 0.0, 0.16,
                                           "stone_wall_de", faces="tflr", uv_scale=0.45)

            else:
                # East stable shed: warm plaster upper gable with timber framing and Dutch stable door
                is_court_gable = nu < -0.5   # face at u=7.0 looks west into courtyard
                if is_court_gable:
                    for bi, fx in enumerate((0.24, 0.76)):
                        uc = L * fx
                        emit_window(scene, fr, uc, y0 + 1.15, 0.72, 0.94, "DarkTimberDE", style="mini")
                    # Half-timber stable door with green shutter planks near left bay
                    dc = L * 0.50
                    quad_face(scene, fr, dc - 0.85, dc + 0.85, y0 - 0.05, y0 + 2.38, 0.065, "SandstoneTrimDE", uv=(0, 0, 1, 1))
                    quad_face(scene, fr, dc - 0.65, dc + 0.65, y0 + 0.02, y0 + 2.18, 0.095, "ShutterGreenDE", uv=(0, 0, 1, 1))
                    quad_face(scene, fr, dc - 0.035, dc + 0.035, y0 + 0.02, y0 + 2.18, 0.12, "DarkTimberDE", uv=(0, 0, 1, 1))
                    emit_frame_box(scene, fr, 0.05, L - 0.05, y0 + 0.08, y0 + 0.25, 0.0, 0.09, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    emit_frame_box(scene, fr, 0.04, L - 0.04, eave - 0.17, eave - 0.02, 0.0, 0.10, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    # Gable king post + braces
                    y_r = eave + bh.roof_h
                    emit_frame_box(scene, fr, L * 0.5 - 0.075, L * 0.5 + 0.075, eave - 0.03, y_r - 0.10, 0.0, 0.095, "DarkTimberDE", faces="flr", uv_scale=0.45)
                    add_fachwerk_diag(scene, fr, L * 0.5 - 0.05, eave + bh.roof_h * 0.20, L * 0.28, eave + 0.12, "DarkTimberDE", half_w=0.06)
                    add_fachwerk_diag(scene, fr, L * 0.5 + 0.05, eave + bh.roof_h * 0.20, L * 0.72, eave + 0.12, "DarkTimberDE", half_w=0.06)
                    # Feed trough / hay rack on courtyard wall
                    emit_frame_box(scene, fr, L * 0.10, L * 0.28, y0 + 0.42, y0 + 0.56, 0.02, 0.42, "DarkTimberDE", faces="tflr", uv_scale=0.5)
                    # Cycle 5: stepped sandstone arched door head + hayloft hatch / ladder on stable gable
                    emit_frame_box(scene, fr, dc - 1.02, dc + 1.02, y0 + 2.36, y0 + 2.50, 0.0, 0.135,
                                   "SandstoneTrimDE", faces="tflr", uv_scale=0.5)
                    emit_frame_box(scene, fr, dc - 0.74, dc + 0.74, y0 + 2.50, y0 + 2.63, 0.0, 0.12,
                                   "SandstoneTrimDE", faces="tflr", uv_scale=0.5)
                    emit_frame_box(scene, fr, dc - 0.42, dc + 0.42, y0 + 2.70, y0 + 3.16, 0.0, 0.085,
                                   "DarkTimberDE", faces="flr", uv_scale=0.5)
                    emit_frame_box(scene, fr, dc - 0.50, dc + 0.50, y0 + 3.16, y0 + 3.30, 0.0, 0.115,
                                   "SandstoneTrimDE", faces="tflr", uv_scale=0.5)
                    for su_l in (-0.22, 0.0, 0.22):
                        emit_frame_box(scene, fr, dc + su_l - 0.032, dc + su_l + 0.032, y0 + 0.05, y0 + 2.16,
                                       0.0, 0.075, "DarkTimberDE", faces="lr", uv_scale=0.6)
                    # Cycle 7: timber flower box with green/shrub tufts on the stable gable lintel
                    emit_frame_box(scene, fr, dc - 0.64, dc + 0.64, y0 + 3.34, y0 + 3.52, 0.0, 0.20,
                                   "PicketTimberDE", faces="tflr", uv_scale=0.6)
                    emit_frame_box(scene, fr, dc - 0.58, dc + 0.58, y0 + 3.52, y0 + 3.70, 0.0, 0.16,
                                   "ShrubDarkGreenDE", faces="tflr", uv_scale=0.6)
                else:
                    for bi in range(2):
                        uc = L * (0.28 + 0.44 * bi)
                        emit_window(scene, fr, uc, y0 + 1.02, 0.74, 0.98, "DarkTimberDE", style="mini")
                    emit_frame_box(scene, fr, 0.04, L - 0.04, eave - 0.16, eave - 0.02, 0.0, 0.09, "DarkTimberDE", faces="flr", uv_scale=0.45)

        # Chimneys on main house (2) and barn (1)
        wcx = sum(p[0] for p in wc) / 4.0; wcz = sum(p[1] for p in wc) / 4.0
        tw = bh.eave_y + bh.roof_h
        if wname == "hof_main":
            for off in (-4.6, 3.4):
                add_chimney(scene, wcx + ux * off, wcz + uz * off, bh.eave_y + bh.roof_h * 0.32, tw + 1.38,
                            mat="brick_red_de", hw=0.86, hd=0.74)
            # Wrought-iron weathervane mounted on main ridge above street frontage
            add_weathervane(scene, wcx + ux * (-0.8), wcz + uz * (-0.8), tw + 0.04, ux, uz, height=2.38)
        elif wname == "hof_barn":
            add_chimney(scene, wcx - vx * 0.6, wcz - vz * 0.6, bh.eave_y + bh.roof_h * 0.30, tw + 1.15, mat="brick_red_de", hw=0.72, hd=0.66)
            # Small gable finial on barn apex
            add_obb_box(scene, wcx + vx * 0.0, wcz + vz * 0.0, ux, uz, 0.10, 0.10, tw - 0.05, tw + 0.48, "plinth_dark_de", faces="tflr", uv_scale=0.6)

    # --- Wide 3D cobblestone courtyard between the three wings (terrain-conforming grid) ---
    cu0, cu1 = -7.05, 6.85
    cv0, cv1 = -hv + 0.32, 0.48
    nu_g, nv_g = 12, 5

    def court_y(u, v):
        wx, wz = wpt_local(u, v)
        return scene.ground_y(wx, wz) + 0.022

    grid = {}
    for iu in range(nu_g + 1):
        for iv in range(nv_g + 1):
            u = cu0 + (cu1 - cu0) * iu / nu_g
            v = cv0 + (cv1 - cv0) * iv / nv_g
            wx, wz = wpt_local(u, v)
            grid[(iu, iv)] = (wx, wz, scene.ground_y(wx, wz) + 0.022)
    for iu in range(nu_g):
        for iv in range(nv_g):
            a = grid[(iu, iv)]; b = grid[(iu + 1, iv)]; c = grid[(iu + 1, iv + 1)]; d = grid[(iu, iv + 1)]
            # UV in metres so cobble texture scale is physically consistent
            du = (cu1 - cu0) / nu_g * 0.72
            dv = (cv1 - cv0) / nv_g * 0.72
            lp = [wlp(scene, a[0], a[2], a[1]), wlp(scene, b[0], b[2], b[1]),
                  wlp(scene, c[0], c[2], c[1]), wlp(scene, d[0], d[2], d[1])]
            # Ensure upward winding
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1]); e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
                uvs = [(iu * du, iv * dv), (iu * du, (iv + 1) * dv), ((iu + 1) * du, (iv + 1) * dv), ((iu + 1) * du, iv * dv)]
            else:
                uvs = [(iu * du, iv * dv), ((iu + 1) * du, iv * dv), ((iu + 1) * du, (iv + 1) * dv), (iu * du, (iv + 1) * dv)]
            idxs = [scene.mesh.add_vert(*p) for p in lp]
            # Cycle 5: richer cobble color/sett variation (basalt sett bands + checker accents)
            mat_c = "HofCobbleDE"
            if iv in (0, nv_g - 1) or (iu + iv) % 5 == 0 or (iu % 4 == 2 and iv == 2) or (iu % 6 == 3 and iv == 1):
                mat_c = "HofCobbleSetterDE"
            scene.mesh.add_face(idxs, mat_c, uvs=uvs, smooth=False)

    # Granite sett border bands framing the cobbled court (slightly crowned +3 cm)
    def cobble_strip(u0, u1, v0, v1, n_u, n_v, mat="granite_de", lift=0.030):
        g2 = {}
        for iu in range(n_u + 1):
            for iv in range(n_v + 1):
                u = u0 + (u1 - u0) * iu / n_u
                v = v0 + (v1 - v0) * iv / n_v
                wx, wz = wpt_local(u, v)
                g2[(iu, iv)] = (wx, wz, scene.ground_y(wx, wz) + lift)
        for iu in range(n_u):
            for iv in range(n_v):
                a = g2[(iu, iv)]; b = g2[(iu + 1, iv)]; c = g2[(iu + 1, iv + 1)]; d = g2[(iu, iv + 1)]
                add_world_quad(scene, [(a[0], a[2], a[1]), (b[0], b[2], b[1]), (c[0], c[2], c[1]), (d[0], d[2], d[1])],
                               mat, force_up=True, uv_scale=0.62)

    bw_s = 0.42
    cobble_strip(cu0, cu1, cv0, cv0 + bw_s, 12, 1)
    cobble_strip(cu0, cu1, cv1 - bw_s, cv1, 12, 1)
    cobble_strip(cu0, cu0 + bw_s, cv0 + bw_s, cv1 - bw_s, 1, 4)
    cobble_strip(cu1 - bw_s, cu1, cv0 + bw_s, cv1 - bw_s, 1, 4)
    # Cycle 5: two cross sett bands dividing the warm cobble field
    cobble_strip(cu0 + bw_s, cu1 - bw_s, -1.12, -1.04, 10, 1, mat="HofCobbleSetterDE", lift=0.026)
    cobble_strip(cu0 + bw_s, cu1 - bw_s, -3.86, -3.78, 10, 1, mat="HofCobbleSetterDE", lift=0.026)
    # Central drainage channel (dark granite gutter line) + flagstone path from north gate to well
    cobble_strip(cu0 + bw_s, cu1 - bw_s, -2.32, -2.02, 12, 1, mat="plinth_dark_de", lift=0.034)
    cobble_strip(-0.55, 0.55, cv0 + bw_s, -2.32, 1, 3, mat="granite_de", lift=0.032)
    # Raised stone curb kerb around courtyard edges next to wing walls
    cobble_strip(cu0 - 0.06, cu0 + 0.14, cv0, cv1, 1, 5, mat="granite_de", lift=0.055)
    cobble_strip(cu1 - 0.14, cu1 + 0.06, cv0, cv1, 1, 5, mat="granite_de", lift=0.055)

    # Segmented terrain-following sandstone garden walls along open north courtyard edge (gate gap) & street frontage
    add_hof_front_wall(scene, wpt_local, -6.85, -1.35, -hv + 0.42, seg_len=1.5, height=0.90, thick=0.22)
    add_hof_front_wall(scene, wpt_local, 1.35, 6.65, -hv + 0.42, seg_len=1.5, height=0.90, thick=0.22)
    # Timber gate posts & low timber rail at central opening
    for gu in (-1.30, 1.30):
        gx, gz = wpt_local(gu, -hv + 0.42)
        g_gy = scene.ground_y(gx, gz)
        add_obb_box(scene, gx, gz, ux, uz, 0.12, 0.12, g_gy - 0.50, g_gy + 1.80, "DarkTimberDE", faces="tflr", uv_scale=0.5)
        add_obb_box(scene, gx, gz, ux, uz, 0.16, 0.16, g_gy + 1.80, g_gy + 1.92, "SandstoneDarkDE", faces="tflr", uv_scale=0.55)
    # Street-side front garden walls (left & right of entry path) anchored on sloping verge
    add_hof_front_wall(scene, wpt_local, -8.4, -0.8, hv + 1.35, seg_len=1.55, height=0.86, thick=0.22)
    add_hof_front_wall(scene, wpt_local, 0.8, 7.6, hv + 1.35, seg_len=1.55, height=0.86, thick=0.22)

    # --- Heritage courtyard props (re-seated on the cobbled court via per-prop terrain sampling) ---
    # 1) Sandstone courtyard well with timber winch frame & clay mini-roof
    wx_w, wz_w = wpt_local(2.4, -2.6)
    w_g = scene.ground_y(wx_w, wz_w) + 0.02
    scene.mesh.add_cylinder_world(*wlp(scene, wx_w, w_g - 0.30, wz_w)[:2],
                                  wlp(scene, wx_w, w_g - 0.30, wz_w)[2],
                                  wlp(scene, wx_w, w_g + 0.86, wz_w)[2],
                                  0.78, "stone_wall_de", segs=8, cap_top=False)
    scene.mesh.add_cylinder_world(*wlp(scene, wx_w, w_g + 0.22, wz_w)[:2],
                                  wlp(scene, wx_w, w_g + 0.22, wz_w)[2],
                                  wlp(scene, wx_w, w_g + 0.76, wz_w)[2],
                                  0.56, "DoorDarkDE", segs=8, cap_top=True)
    add_world_aabb(scene, wx_w - 0.88, wx_w + 0.88, w_g + 0.86, w_g + 1.00,
                   wz_w - 0.88, wz_w + 0.88, "SandstoneTrimDE", skip_bottom=True, uv_scale=0.5)
    for dxw in (-0.80, 0.80):
        add_world_aabb(scene, wx_w + dxw - 0.07, wx_w + dxw + 0.07, w_g - 0.20, w_g + 2.05,
                       wz_w - 0.07, wz_w + 0.07, "DarkTimberDE", skip_bottom=True, uv_scale=0.5)
    add_world_aabb(scene, wx_w - 0.86, wx_w + 0.86, w_g + 2.02, w_g + 2.16,
                   wz_w - 0.30, wz_w + 0.30, "DarkTimberDE", skip_bottom=True, uv_scale=0.5)
    add_world_quad(scene, [(wx_w - 0.98, w_g + 1.98, wz_w - 0.46), (wx_w + 0.98, w_g + 1.98, wz_w - 0.46),
                           (wx_w + 0.98, w_g + 2.38, wz_w), (wx_w - 0.98, w_g + 2.38, wz_w)],
                   "RoofClayReliefDE", hint=(0.0, 1.0, -0.5), uv_scale=0.5)
    add_world_quad(scene, [(wx_w - 0.98, w_g + 1.98, wz_w + 0.46), (wx_w + 0.98, w_g + 1.98, wz_w + 0.46),
                           (wx_w + 0.98, w_g + 2.38, wz_w), (wx_w - 0.98, w_g + 2.38, wz_w)],
                   "RoofClayReliefDE", hint=(0.0, 1.0, 0.5), uv_scale=0.5)
    # Cycle 5: windlass drum + crank, hemp rope coil, hanging rope & wooden well bucket with iron hoop
    add_world_aabb(scene, wx_w - 0.64, wx_w + 0.64, w_g + 1.28, w_g + 1.40,
                   wz_w - 0.065, wz_w + 0.065, "DarkTimberDE", skip_bottom=True, uv_scale=0.6)
    add_world_aabb(scene, wx_w + 0.86, wx_w + 0.94, w_g + 1.24, w_g + 1.30,
                   wz_w - 0.03, wz_w + 0.03, "GalvSteelDE", skip_bottom=True, uv_scale=0.8)
    add_world_aabb(scene, wx_w + 0.88, wx_w + 0.92, w_g + 1.00, w_g + 1.28,
                   wz_w + 0.16, wz_w + 0.20, "GalvSteelDE", skip_bottom=True, uv_scale=0.8)
    for rx in (-0.36, -0.18, 0.0, 0.18, 0.36):
        lx_r, ly_r, lz_r0 = wlp(scene, wx_w + rx, w_g + 1.26, wz_w)
        _, _, lz_r1 = wlp(scene, wx_w + rx, w_g + 1.42, wz_w)
        scene.mesh.add_cylinder_world(lx_r, ly_r, lz_r0, lz_r1, 0.092, "RopeHempDE", segs=7, cap_top=False)
    # Timber bucket resting on cobbles beside the well (8-gon staved body + iron hoop + bail handle)
    bkx, bkz = wpt_local(3.55, -1.85)
    bk_y = scene.ground_y(bkx, bkz) + 0.026
    lx_bk, ly_bk, lz_bk0 = wlp(scene, bkx, bk_y - 0.03, bkz)
    _, _, lz_bk1 = wlp(scene, bkx, bk_y + 0.30, bkz)
    scene.mesh.add_cylinder_world(lx_bk, ly_bk, lz_bk0, lz_bk1, 0.145, "DarkTimberDE", segs=8, cap_top=True)
    _, _, lz_bk2 = wlp(scene, bkx, bk_y + 0.19, bkz)
    _, _, lz_bk3 = wlp(scene, bkx, bk_y + 0.25, bkz)
    scene.mesh.add_cylinder_world(lx_bk, ly_bk, lz_bk2, lz_bk3, 0.156, "GalvSteelDE", segs=8, cap_top=False)
    for sgn_b in (-1.0, 1.0):
        add_sloped_rail(scene, (bkx - 0.14, bk_y + 0.29, bkz), (bkx, bk_y + 0.47, bkz + sgn_b * 0.02), 0.022, 0.022, "GalvSteelDE")
        add_sloped_rail(scene, (bkx + 0.14, bk_y + 0.29, bkz), (bkx, bk_y + 0.47, bkz + sgn_b * 0.02), 0.022, 0.022, "GalvSteelDE")
    # Hemp rope slung from windlass drum down to the bucket bail
    add_sloped_rail(scene, (wx_w + 0.30, w_g + 1.32, wz_w + 0.28), (bkx, bk_y + 0.46, bkz), 0.028, 0.028, "RopeHempDE")
    add_sloped_rail(scene, (wx_w + 0.30, w_g + 0.88, wz_w + 0.60), (bkx - 0.06, bk_y + 0.30, bkz - 0.06), 0.024, 0.024, "RopeHempDE")

    # 2) Wooden farm wagon (bed, side boards, 4 spoked wheels, drawbar)
    wx_g, wz_g = wpt_local(-2.4, -2.7)
    cy_g = scene.ground_y(wx_g, wz_g) + 0.02
    add_obb_box(scene, wx_g, wz_g, ux, uz, 1.32, 0.66, cy_g + 0.62, cy_g + 0.82, "DarkTimberDE", faces="tflr", uv_scale=0.5)
    for sv in (-0.62, 0.62):
        px_s = wx_g + vx * sv
        pz_s = wz_g + vz * sv
        add_obb_box(scene, px_s, pz_s, ux, uz, 1.30, 0.045, cy_g + 0.82, cy_g + 1.14, "DarkTimberDE", faces="tflr", uv_scale=0.5)
    for su in (-0.86, 0.86):
        for sv in (-0.62, 0.62):
            px_w = wx_g + ux * su + vx * sv
            pz_w = wz_g + uz * su + vz * sv
            add_obb_box(scene, px_w, pz_w, ux, uz, 0.42, 0.055, cy_g + 0.08, cy_g + 0.92, "DarkTimberDE", faces="flr", uv_scale=0.5)
            add_obb_box(scene, px_w, pz_w, vx, vz, 0.42, 0.055, cy_g + 0.08, cy_g + 0.92, "DarkTimberDE", faces="flr", uv_scale=0.5)
            add_obb_box(scene, px_w, pz_w, ux, uz, 0.22, 0.075, cy_g + 0.34, cy_g + 0.66, "SandstoneDarkDE", faces="tflr", uv_scale=0.5)
    add_obb_box(scene, wx_g - ux * 1.95, wz_g - uz * 1.95, ux, uz, 0.72, 0.06, cy_g + 0.42, cy_g + 0.52,
                "DarkTimberDE", faces="tflr", uv_scale=0.5)

    # 3) Timber/steel-hooped barrels beside barn wall
    for bx_o, bz_o, br in ((-6.0, -3.6, 0.34), (-5.8, -4.15, 0.31)):
        pbx, pbz = wpt_local(bx_o, bz_o)
        pg = scene.ground_y(pbx, pbz) + 0.02
        lx_b, ly_b, lz_b0 = wlp(scene, pbx, pg - 0.12, pbz)
        _, _, lz_b1 = wlp(scene, pbx, pg + 0.92, pbz)
        scene.mesh.add_cylinder_world(lx_b, ly_b, lz_b0, lz_b1, br, "DarkTimberDE", segs=10, cap_top=True)
        for hb0, hb1 in ((0.16, 0.23), (0.70, 0.77)):
            _, _, lh0 = wlp(scene, pbx, pg + hb0, pbz)
            _, _, lh1 = wlp(scene, pbx, pg + hb1, pbz)
            scene.mesh.add_cylinder_world(lx_b, ly_b, lh0, lh1, br + 0.025, "GalvSteelDE", segs=10, cap_top=False)

    # 4) Courtyard timber bench along main house wall + raised flower bed near stable
    bwx, bwz = wpt_local(1.2, -0.05)
    bg_y = scene.ground_y(bwx, bwz) + 0.02
    add_obb_box(scene, bwx, bwz, ux, uz, 0.95, 0.21, bg_y + 0.42, bg_y + 0.50, "DarkTimberDE", faces="tflr", uv_scale=0.5)
    add_obb_box(scene, bwx, bwz, ux, uz, 0.95, 0.05, bg_y + 0.72, bg_y + 0.88, "DarkTimberDE", faces="tflr", uv_scale=0.5)
    for su in (-0.78, 0.78):
        add_obb_box(scene, bwx + ux * su, bwz + uz * su, ux, uz, 0.06, 0.21, bg_y - 0.15, bg_y + 0.45,
                    "DarkTimberDE", faces="tflr", uv_scale=0.5)
    fbx, fbz = wpt_local(4.5, -3.5)
    fg_y = scene.ground_y(fbx, fbz) + 0.02
    add_obb_box(scene, fbx, fbz, ux, uz, 1.55, 0.62, fg_y - 0.15, fg_y + 0.28, "stone_wall_de", faces="tflr", uv_scale=0.5)
    add_obb_box(scene, fbx, fbz, ux, uz, 1.38, 0.48, fg_y + 0.28, fg_y + 0.34, "SoilGardenDE", faces="t", uv_scale=0.5)
    for su_b, sv_b in ((-0.85, -0.18), (0.0, 0.14), (0.88, -0.08)):
        px_f = fbx + ux * su_b + vx * sv_b
        pz_f = fbz + uz * su_b + vz * sv_b
        try:
            scene.add_hedge([(px_f - ux * 0.34, pz_f - uz * 0.34), (px_f + ux * 0.34, pz_f + uz * 0.34)],
                            height=0.62, width=0.46, style="privet_trimmed", seed=9100 + int(abs(su_b) * 100))
        except Exception:
            pass
    # Cycle 7: hitching post & cart wheel moved to the street-facing (-v) frontage beside the
    # sandstone front-wall gap so they read clearly from Korbacher Strasse.
    hp_x, hp_z = wpt_local(-4.2, -hv - 0.85)
    hp_gy = min(scene.ground_y(hp_x, hp_z), scene.ground_y(hp_x + 0.3, hp_z + 0.1), scene.ground_y(hp_x - 0.3, hp_z - 0.1))
    add_obb_box(scene, hp_x, hp_z, ux, uz, 0.17, 0.17, hp_gy - 0.22, hp_gy + 1.12, "SandstoneDarkDE", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, hp_x, hp_z, ux, uz, 0.21, 0.21, hp_gy + 1.04, hp_gy + 1.14, "SandstoneTrimDE", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, hp_x + vx * 0.24, hp_z + vz * 0.24, ux, uz, 0.06, 0.12, hp_gy + 0.94, hp_gy + 1.00, "plinth_dark_de", faces="tflr", uv_scale=0.8)
    # Cycle 8: small paver apron + wrought-iron horse ring on the street face of the hitching post
    add_ground_patch(scene, hp_x - 0.55, hp_x + 0.55, hp_z - 0.55, hp_z + 0.55, mat="concrete_block_de", lift=0.022, nx=2, nz=2, skirt=0.16)
    rcx, rcz = hp_x + vx * 0.20 * (1.0 if vz >= 0 else -1.0) * 0.0 - vx * 0.20, hp_z - vz * 0.20
    if not scene.is_asphalt(rcx, rcz):
        # Cycle 9: brass horse ring for readability at street distance (kept 6-seg)
        for k_r in range(6):
            aa = k_r * math.pi / 3.0
            rb0 = (rcx + ux * 0.09 * math.cos(aa), hp_gy + 0.86 + 0.09 * math.sin(aa), rcz + uz * 0.09 * math.cos(aa))
            rb1 = (rcx + ux * 0.09 * math.cos(aa + math.pi / 3.0), hp_gy + 0.86 + 0.09 * math.sin(aa + math.pi / 3.0), rcz + uz * 0.09 * math.cos(aa + math.pi / 3.0))
            add_sloped_rail(scene, rb0, rb1, 0.030, 0.030, "GoldFinialDE")
    # Leaning spoked cart wheel against the stone front wall (vertical plane along u-axis)
    cw_x, cw_z = wpt_local(-2.3, -hv - 1.15)
    cw_gy = scene.ground_y(cw_x, cw_z)
    cw_r = 0.48
    hub_y = cw_gy + 0.50
    for sp_a in range(0, 360, 45):
        aa = math.radians(sp_a)
        cu, sn = math.cos(aa), math.sin(aa)
        ex = cw_x + ux * cu * cw_r * 0.95
        ez = cw_z + uz * cu * cw_r * 0.95
        ey = hub_y + sn * cw_r
        add_sloped_rail(scene, (cw_x, hub_y, cw_z), (ex, ey, ez), 0.036, 0.050, "DarkTimberDE")
        # outer rim felloes segment along circumference (8-gon)
        aa2 = math.radians(sp_a + 45)
        ex2 = cw_x + ux * math.cos(aa2) * cw_r * 0.95
        ez2 = cw_z + uz * math.cos(aa2) * cw_r * 0.95
        ey2 = hub_y + math.sin(aa2) * cw_r
        add_sloped_rail(scene, (ex, ey, ez), (ex2, ey2, ez2), 0.060, 0.085, "DarkTimberDE")
    # Timber water trough
    tr_x, tr_z = wpt_local(3.8, hv + 0.85)
    tr_gy = scene.ground_y(tr_x, tr_z)
    add_obb_box(scene, tr_x, tr_z, ux, uz, 0.78, 0.26, tr_gy - 0.18, tr_gy + 0.44, "DarkTimberDE", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, tr_x, tr_z, ux, uz, 0.66, 0.16, tr_gy + 0.44, tr_gy + 0.47, "SkyGlassDE", faces="t", uv_scale=0.6)
    # Window-sill flower boxes along the main house street facade (3 bays on upper floor)
    for fu in (-4.4, -1.5, 1.5, 4.4):
        fb_x, fb_z = wpt_local(fu, hv + 0.12)
        fb_gy = scene.ground_y(fb_x, fb_z) + 3.34
        add_obb_box(scene, fb_x, fb_z, ux, uz, 0.50, 0.13, fb_gy, fb_gy + 0.20, "PicketTimberDE", faces="tflr", uv_scale=0.7)
        add_obb_box(scene, fb_x, fb_z, ux, uz, 0.45, 0.10, fb_gy + 0.20, fb_gy + 0.32, "ShrubDarkGreenDE", faces="tflr", uv_scale=0.7)

    # Keep tree scatter out of the whole heritage courtyard envelope
    footprints.append((cx, cz, hu, hv, ux, uz))


# ==============================================================================
# Trees
# ==============================================================================

def add_tree_safe(scene, footprints, global_placed, tx, tz, species="linden", scale=0.9, yaw=0.0,
                  min_tree_sep=8.8, bounds=None):
    if bounds is not None:
        if not (bounds[0] <= tx <= bounds[1] and bounds[2] <= tz <= bounds[3]):
            return False
    if not is_clear(scene, tx, tz, pad=2.2):
        return False
    if not tree_clear_of_footprints(tx, tz, footprints, margin=4.0):
        return False
    for px, pz in global_placed:
        if math.hypot(tx - px, tz - pz) < min_tree_sep:
            return False
    try:
        rec = scene.add_tree((tx, tz), species=species, scale=scale, yaw_deg=yaw)
        if rec is None:
            return False
        global_placed.append((tx, tz))
        return True
    except Exception as exc:
        print("tree warn:", exc)
        return False


def scatter_trees(scene, footprints, global_placed, count, x_range, z_range, seed=101,
                  species=("linden", "oak", "birch", "conifer", "broadleaf", "linden", "oak", "birch")):
    rng = random.Random(seed)
    x0, x1 = x_range
    z0, z1 = z_range
    added = 0
    attempts = 0
    max_attempts = count * 180
    while added < count and attempts < max_attempts:
        attempts += 1
        tx = rng.uniform(x0, x1)
        tz = rng.uniform(z0, z1)
        sp = species[added % len(species)]
        ok = add_tree_safe(scene, footprints, global_placed, tx, tz, species=sp,
                           scale=round(rng.uniform(0.82, 1.12), 2),
                           yaw=round(rng.uniform(0.0, 360.0), 1), min_tree_sep=8.8,
                           bounds=(x0, x1, z0, z1))
        if ok:
            added += 1
    return added


def _point_near_curb(scene, wx, wz, dmin=1.6):
    for cp in scene.curb_profiles:
        if cp.get("kind") == "median":
            continue
        pts = cp.get("pts_xz")
        if pts is None:
            continue
        for i in range(0, len(pts), 2):
            if math.hypot(float(pts[i, 0]) - wx, float(pts[i, 1]) - wz) < dmin:
                return True
    return False


def _point_in_collision_box(scene, wx, wz, margin=0.7):
    for box in scene.collision_boxes:
        rad = math.radians(float(box.get("yawDeg", 0.0)))
        ca, sa = math.cos(rad), math.sin(rad)
        dx, dz = wx - float(box["cx"]), wz - float(box["cz"])
        du = dx * ca + dz * sa
        dv = -dx * sa + dz * ca
        if abs(du) < float(box["length"]) * 0.5 + margin and abs(dv) < float(box["width"]) * 0.5 + margin:
            return True
    return False


def _spot_ok_micro(scene, wx, wz, footprints, pad=1.25, slope_max=0.16):
    if not is_clear(scene, wx, wz, pad=pad):
        return False
    if not tree_clear_of_footprints(wx, wz, footprints, margin=1.15):
        return False
    if _point_near_curb(scene, wx, wz, 2.0):
        return False
    if _point_in_collision_box(scene, wx, wz, 0.55):
        return False
    for pa in scene.prop_anchors:
        px, pz = pa.get("pos_xz", (1e9, 1e9))
        if math.hypot(px - wx, pz - wz) < 2.3:
            return False
    for ti in scene.tree_instances:
        if math.hypot(float(ti.get("x", 1e9)) - wx, float(ti.get("z", 1e9)) - wz) < 2.4:
            return False
    gys = [scene.ground_y(wx, wz)]
    for dx, dz in ((0.7, 0), (-0.7, 0), (0, 0.7), (0, -0.7)):
        gys.append(scene.ground_y(wx + dx, wz + dz))
    if max(gys) - min(gys) > slope_max:
        return False
    return True


def scatter_micro_life(scene, footprints, rect, seed=1, n_bins=3, n_bikes=1):
    """Place rear/side-courtyard wheelie-bin clusters and bicycle racks in clear yard pockets."""
    rng = random.Random(seed)
    x0, x1, z0, z1 = rect
    cands = []
    for (cx, cz, hu, hv, ux, uz) in footprints:
        if not (x0 - 2.0 <= cx <= x1 + 2.0 and z0 - 2.0 <= cz <= z1 + 2.0):
            continue
        vx, vz = -uz, ux
        for su, sv in ((hu + 1.9, hv * 0.35), (-(hu + 1.9), -hv * 0.35),
                       (hu + 2.5, -hv * 0.55), (-(hu + 2.5), hv * 0.55),
                       (hu * 0.4, -(hv + 1.9)), (-hu * 0.4, hv + 1.9),
                       (hu * 0.15, -(hv + 2.4)), (-hu * 0.25, hv + 2.4)):
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            cands.append((px, pz, math.degrees(math.atan2(uz, ux))))
    rng.shuffle(cands)
    placed_bins = 0
    placed_bikes = 0
    used = []
    for px, pz, yaw in cands:
        if placed_bins >= n_bins and placed_bikes >= n_bikes:
            break
        if not (x0 + 1.2 <= px <= x1 - 1.2 and z0 + 1.2 <= pz <= z1 - 1.2):
            continue
        if any(math.hypot(px - u[0], pz - u[1]) < 4.2 for u in used):
            continue
        if placed_bikes < n_bikes and (placed_bins >= n_bins or (placed_bins + placed_bikes) % 2 == 1):
            if _spot_ok_micro(scene, px, pz, footprints, pad=1.65, slope_max=0.16):
                by = prop_base_y(scene, px, pz, r=0.85, embed=0.05)
                if add_bike_rack(scene, px, pz, yaw_deg=yaw, bikes=1, base_y=by):
                    placed_bikes += 1
                    used.append((px, pz))
        else:
            if _spot_ok_micro(scene, px, pz, footprints, pad=1.25, slope_max=0.22):
                by = prop_base_y(scene, px, pz, r=0.55, embed=0.05)
                if add_bin_pair(scene, px, pz, yaw_deg=yaw, n=2, base_y=by):
                    placed_bins += 1
                    used.append((px, pz))
    return placed_bins, placed_bikes


def add_rear_shed(scene, wx, wz, yaw_deg=0.0, wall_mat="DarkTimberDE"):
    """Cycle 5: compact timber garden shed (2.1 x 1.56 m, slate gable, plank door) on a rear yard."""
    if not is_clear(scene, wx, wz, pad=1.65):
        return False
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hu, hv = 1.05, 0.78
    gys = [scene.ground_y(wx, wz)]
    for su in (-hu, 0.0, hu):
        for sv in (-hv, 0.0, hv):
            xq = wx + ux * su + vx * sv
            zq = wz + uz * su + vz * sv
            if scene.is_asphalt(xq, zq):
                return False
            gys.append(scene.ground_y(xq, zq))
    if max(gys) - min(gys) > 0.26:
        return False
    gy = min(gys)
    add_obb_box(scene, wx, wz, ux, uz, hu, hv, gy - 0.22, gy + 2.00, wall_mat, faces="flr", uv_scale=0.55)
    # plank door on front (+v) face with dark battens
    dfx = wx + vx * (hv + 0.030)
    dfz = wz + vz * (hv + 0.030)
    add_obb_box(scene, dfx, dfz, ux, uz, 0.72, 0.030, gy - 0.04, gy + 1.84, "PicketTimberDE", faces="lr", uv_scale=0.7)
    for du in (-0.20, 0.0, 0.20):
        add_obb_box(scene, dfx + ux * du, dfz + uz * du, ux, uz, 0.018, 0.036, gy + 0.04, gy + 1.80,
                    "DarkTimberDE", faces="lr", uv_scale=0.8)
    # gable roof slopes + ridge cap + gable end triangles
    ey = gy + 2.00
    ry = ey + 0.54
    ov_v = hv + 0.18
    ov_u = hu + 0.16
    for sgn in (-1.0, 1.0):
        pa0 = (wx - ux * ov_u + vx * sgn * ov_v, ey, wz - uz * ov_u + vz * sgn * ov_v)
        pb0 = (wx + ux * ov_u + vx * sgn * ov_v, ey, wz + uz * ov_u + vz * sgn * ov_v)
        pb1 = (wx + ux * (hu + 0.14), ry, wz + uz * (hu + 0.14))
        pa1 = (wx - ux * (hu + 0.14), ry, wz - uz * (hu + 0.14))
        add_world_quad(scene, [pa0, pb0, pb1, pa1], "RoofSlateReliefDE",
                       hint=(vx * sgn, 0.8, vz * sgn), uv_scale=0.55)
        # Cycle 6: pale bargeboard / fascia trim for stronger shed roof contrast
        add_world_quad(scene, [(pa0[0], pa0[1] - 0.10, pa0[2]), (pb0[0], pb0[1] - 0.10, pb0[2]),
                               (pb0[0], pb0[1] + 0.02, pb0[2]), (pa0[0], pa0[1] + 0.02, pa0[2])],
                       "SignWhiteDE", hint=(vx * sgn, 0.2, vz * sgn), uv_scale=0.8)
    add_obb_box(scene, wx, wz, ux, uz, hu + 0.18, 0.055, ry - 0.03, ry + 0.085, "SignWhiteDE", faces="tlr", uv_scale=0.7)
    # Dark band above the door (fascia accent) + small window on the side
    add_obb_box(scene, dfx, dfz, ux, uz, 0.86, 0.028, gy + 1.88, gy + 2.00, "SignWhiteDE", faces="lr", uv_scale=0.7)
    for sgn in (-1.0, 1.0):
        cxg = wx + ux * sgn * hu
        czg = wz + uz * sgn * hu
        pa = (cxg - vx * hv, ey - 0.02, czg - vz * hv)
        pb = (cxg + vx * hv, ey - 0.02, czg + vz * hv)
        pt = (cxg, ry - 0.04, czg)
        add_world_quad(scene, [pa, pb, pt], wall_mat, hint=(ux * sgn, 0.0, uz * sgn), uv_scale=0.55)
    return True


def add_picket_fence(scene, wx, wz, yaw_deg=0.0, length=4.0, height=0.92):
    """Cycle 5: light timber picket/rail garden fence following terrain (0 levitation)."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    nbay = 4
    sts = []
    for i in range(nbay + 1):
        t = -0.5 * length + length * i / nbay
        px = wx + ux * t
        pz = wz + uz * t
        if not is_clear(scene, px, pz, pad=0.55):
            return False
        sts.append((px, pz, scene.ground_y(px, pz)))
    for i, (px, pz, gy) in enumerate(sts):
        add_obb_box(scene, px, pz, ux, uz, 0.045, 0.045, gy - 0.22, gy + height + 0.04,
                    "PicketTimberDE", faces="tflr", uv_scale=0.7)
        if i < nbay:
            nx_, nz_, ny_ = sts[i + 1]
            add_sloped_rail(scene, (px, gy + height - 0.22, pz), (nx_, ny_ + height - 0.22, nz_), 0.036, 0.045, "PicketTimberDE")
            add_sloped_rail(scene, (px, gy + height - 0.62, pz), (nx_, ny_ + height - 0.62, nz_), 0.036, 0.045, "PicketTimberDE")
            for k in (1, 2):
                tt = k / 3.0
                qx = px + (nx_ - px) * tt
                qz = pz + (nz_ - pz) * tt
                qy = gy + (ny_ - gy) * tt
                add_obb_box(scene, qx, qz, ux, uz, 0.055, 0.016, qy - 0.14, qy + height - 0.10,
                            "PicketTimberDE", faces="flr", uv_scale=0.7)
    return True


def add_garden_planter(scene, wx, wz, yaw_deg=0.0, length=1.45, width=0.62):
    """Cycle 5: raised timber garden planter with soil bed and evergreen shrub tufts."""
    if not is_clear(scene, wx, wz, pad=0.80):
        return False
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    gy = min(scene.ground_y(wx + ux * length * 0.5 * su + vx * width * 0.5 * sv,
                            wz + uz * length * 0.5 * su + vz * width * 0.5 * sv)
             for su in (-1, 1) for sv in (-1, 1))
    add_obb_box(scene, wx, wz, ux, uz, length * 0.5, width * 0.5, gy - 0.20, gy + 0.40,
                "PicketTimberDE", faces="tflr", uv_scale=0.6)
    add_obb_box(scene, wx, wz, ux, uz, length * 0.5 - 0.08, width * 0.5 - 0.08, gy + 0.40, gy + 0.45,
                "SoilGardenDE", faces="t", uv_scale=0.6)
    for su, sv in ((-0.42, 0.04), (0.0, -0.05), (0.42, 0.03)):
        add_obb_box(scene, wx + ux * su + vx * sv, wz + uz * su + vz * sv, ux, uz, 0.15, 0.16,
                    gy + 0.44, gy + 0.72, "ShrubDarkGreenDE", faces="tflr", uv_scale=0.6)
    return True


def add_garden_set(scene, wx, wz, yaw_deg=0.0):
    """Cycle 6: courtyard garden table with 2 timber benches on a small stone pad."""
    if not is_clear(scene, wx, wz, pad=1.35):
        return False
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    gys = [scene.ground_y(wx + ux * su + vx * sv, wz + uz * su + vz * sv)
           for su in (-0.7, 0.0, 0.7) for sv in (-0.8, 0.0, 0.8)]
    if max(gys) - min(gys) > 0.24:
        return False
    gy = min(gys)
    # table top + 2 trestle legs
    add_obb_box(scene, wx, wz, ux, uz, 0.68, 0.40, gy + 0.69, gy + 0.75, "PicketTimberDE", faces="tflr", uv_scale=0.6)
    for su in (-0.48, 0.48):
        add_obb_box(scene, wx + ux * su, wz + uz * su, vx, vz, 0.34, 0.045, gy - 0.14, gy + 0.69, "DarkTimberDE",
                    faces="flr", uv_scale=0.6)
    # two benches flanking along +/-v
    for sv in (-0.68, 0.68):
        bx, bz = wx + vx * sv, wz + vz * sv
        add_obb_box(scene, bx, bz, ux, uz, 0.64, 0.15, gy + 0.41, gy + 0.47, "PicketTimberDE", faces="tflr", uv_scale=0.6)
        for su in (-0.46, 0.46):
            add_obb_box(scene, bx + ux * su, bz + uz * su, ux, uz, 0.045, 0.13, gy - 0.14, gy + 0.41,
                        "DarkTimberDE", faces="flr", uv_scale=0.6)
    # small stone pad
    add_ground_patch(scene, wx - 1.05, wx + 1.05, wz - 1.05, wz + 1.05, mat="concrete_block_de",
                     lift=0.020, nx=2, nz=2, skirt=0.18)
    return True


def scatter_rear_yard_depth(scene, footprints, rect, seed=1, n_sheds=1, n_fences=1, n_planters=2, n_sets=0):
    """Place small timber sheds, picket fences, garden planters and table/bench sets in rear yards."""
    rng = random.Random(seed)
    x0, x1, z0, z1 = rect
    cands = []
    for (cx, cz, hu, hv, ux, uz) in footprints:
        if not (x0 - 2.0 <= cx <= x1 + 2.0 and z0 - 2.0 <= cz <= z1 + 2.0):
            continue
        vx, vz = -uz, ux
        yaw = math.degrees(math.atan2(uz, ux))
        for su, sv in ((hu + 3.0, hv * 0.45), (-(hu + 3.0), -hv * 0.45),
                       (hu + 3.6, -hv * 0.60), (-(hu + 3.6), hv * 0.60),
                       (hu * 0.35, -(hv + 3.0)), (-hu * 0.35, hv + 3.0),
                       (hu * 0.20, -(hv + 3.6)), (-hu * 0.25, hv + 3.6),
                       (hu * 0.55, hv + 3.2), (-hu * 0.55, -(hv + 3.2))):
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            cands.append((px, pz, yaw))
    rng.shuffle(cands)
    placed = [0, 0, 0, 0]
    used = []
    for px, pz, yaw in cands:
        if placed[0] >= n_sheds and placed[1] >= n_fences and placed[2] >= n_planters and placed[3] >= n_sets:
            break
        if not (x0 + 2.6 <= px <= x1 - 2.6 and z0 + 2.6 <= pz <= z1 - 2.6):
            continue
        if any(math.hypot(px - u[0], pz - u[1]) < 5.2 for u in used):
            continue
        done = False
        if placed[0] < n_sheds:
            if _spot_ok_micro(scene, px, pz, footprints, pad=1.90, slope_max=0.16):
                if add_rear_shed(scene, px, pz, yaw_deg=yaw):
                    placed[0] += 1
                    used.append((px, pz))
                    done = True
        if not done and placed[1] < n_fences:
            # 4.0 m picket fence segment in a clear side/rear yard pocket
            if is_clear(scene, px, pz, pad=0.80) and not _point_in_collision_box(scene, px, pz, 0.45):
                if add_picket_fence(scene, px, pz, yaw_deg=yaw + 90.0, length=4.0):
                    placed[1] += 1
                    used.append((px, pz))
                    done = True
        if not done and placed[2] < n_planters:
            if _spot_ok_micro(scene, px, pz, footprints, pad=0.95, slope_max=0.20):
                if add_garden_planter(scene, px, pz, yaw_deg=yaw):
                    placed[2] += 1
                    used.append((px, pz))
        if not done and placed[3] < n_sets:
            if _spot_ok_micro(scene, px, pz, footprints, pad=1.60, slope_max=0.15):
                if add_garden_set(scene, px, pz, yaw_deg=yaw):
                    placed[3] += 1
                    used.append((px, pz))
    return tuple(placed)


# ==============================================================================
# Main builder
# ==============================================================================

def build_all(dry=False):
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    tiles = gt["sector"]["tiles"]

    # Seed global placed trees from OTHER sectors near our bbox
    global_placed = []
    try:
        lm_data = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm_data.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID:
                continue
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            bid_l = str(b.get("id", "")).lower()
            if "_tree_" in bid_l or "tree_" in glb_l:
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 25 <= tx <= bbox[1] + 25 and bbox[2] - 25 <= tz <= bbox[3] + 25:
                    global_placed.append((tx, tz))
    except Exception as exc:
        print("seed trees warn:", exc)
    print(f"[KS-047] seeded {len(global_placed)} neighbor trees near bbox")

    blds_all = []
    for b in gt["buildings"]:
        bid = str(b.get("id") or "")
        if bid in BESPOKE_NW or bid in BESPOKE_OTHER:
            continue
        area = float(b.get("area_m2") or 0.0)
        btype = (b.get("building_type") or "").lower()
        if area < 58.0 and not b.get("name") and not b.get("shop_name"):
            continue
        if btype in ("garages", "garage", "carport", "shed", "hut") and area < 85.0:
            continue
        blds_all.append(b)

    # 9 strictly disjoint block rectangles tiling [3600,4400] x [-4300,-3450]
    # Rebalanced so every block stays comfortably below 2.20 MiB at full (lite=0) facade detail.
    specs_cfg = [
        {
            "key": "b1", "id": "ks047_01_nw_magazinhof_gewerbe",
            "name": "KS-047 01 NW Magazinhof Gewerbe",
            "rect": (3600.0, 4030.0, -4300.0, -4070.0),
            "anchor": (3815.0, -4185.0), "radius": 400.0,
        },
        {
            "key": "b2", "id": "ks047_02_ne_herz_jesu_zentrum",
            "name": "KS-047 02 NE Herz Jesu & Comenius Schule",
            "rect": (4030.0, 4400.0, -4300.0, -4070.0),
            "anchor": (4215.0, -4185.0), "radius": 380.0,
        },
        {
            "key": "b3", "id": "ks047_03_w_turnhalle_heckenpfad",
            "name": "KS-047 03 W An der Turnhalle & Heckenpfad",
            "rect": (3600.0, 4090.0, -4070.0, -3890.0),
            "anchor": (3845.0, -3980.0), "radius": 400.0,
        },
        {
            "key": "b4", "id": "ks047_04_e_leimborn_langenhof",
            "name": "KS-047 04 E Leimbornstrasse & Langenhofsweg",
            "rect": (4090.0, 4400.0, -4070.0, -3890.0),
            "anchor": (4245.0, -3980.0), "radius": 350.0,
        },
        {
            "key": "b5", "id": "ks047_05_w_rosengarten",
            "name": "KS-047 05 W Am Rosengarten & Korbacher West",
            "rect": (3600.0, 3788.0, -3890.0, -3450.0),
            "anchor": (3694.0, -3670.0), "radius": 420.0,
        },
        {
            "key": "b6", "id": "ks047_06_sw_am_kranichholz",
            "name": "KS-047 06 SW Am Kranichholz & NVV Haltestelle",
            "rect": (3788.0, 4060.0, -3890.0, -3450.0),
            "anchor": (3924.0, -3670.0), "radius": 400.0,
        },
        {
            "key": "b7", "id": "ks047_07_sc_korbacher_mitte",
            "name": "KS-047 07 SC Korbacher Strasse Mitte",
            "rect": (4060.0, 4159.0, -3890.0, -3450.0),
            "anchor": (4109.0, -3670.0), "radius": 300.0,
        },
        {
            "key": "b8", "id": "ks047_08_se_korbacher_ost",
            "name": "KS-047 08 SE Korbacher Strasse Ost & Hofstatt",
            "rect": (4159.0, 4292.0, -3890.0, -3450.0),
            "anchor": (4225.0, -3670.0), "radius": 320.0,
        },
        {
            "key": "b9", "id": "ks047_09_se_hofanlage_korbacher",
            "name": "KS-047 09 SE Fraenkische Hofanlage & Maerchenweg",
            "rect": (4292.0, 4400.0, -3890.0, -3450.0),
            "anchor": (4346.0, -3670.0), "radius": 320.0,
        },
    ]

    only_env = os.environ.get("KS047_ONLY", "").strip()
    if only_env:
        keep_keys = {t.strip() for t in only_env.split(",") if t.strip()}
        specs_cfg = [cfg for cfg in specs_cfg if cfg["key"] in keep_keys]

    groups = {cfg["key"]: [] for cfg in specs_cfg}
    unassigned = 0
    for b in blds_all:
        cx, cz = float(b["cx"]), float(b["cz"])
        hit = None
        for cfg in specs_cfg:
            r = cfg["rect"]
            if r[0] <= cx < r[1] and r[2] <= cz < r[3]:
                hit = cfg["key"]
                break
        if hit is None:
            unassigned += 1
        else:
            groups[hit].append(b)
    for k, lst in groups.items():
        lst.sort(key=lambda b: (
            0 if (b.get("name") or b.get("shop_name")) else 1,
            -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0)),
        ))
    print("[KS-047] block candidates:", {k: len(v) for k, v in groups.items()}, "unassigned:", unassigned)

    # Trace all street lanes ONCE on a shared sector-wide sampler (continuous curb/sidewalk runs)
    lane_runs = trace_all_lanes(gt)

    scene_specs = []
    for cfg in specs_cfg:
        k = cfg["key"]
        rect = cfg["rect"]
        x0, x1, z0, z1 = rect
        scene = MapScene(name=cfg["id"], tiles=tiles, anchor_xz=cfg["anchor"], radius=cfg["radius"], cell_size=4.0)
        register_mats(scene)

        added_blds = 0
        footprints = []
        for idx, b in enumerate(groups[k]):
            # Full-detail (lite=0) facades on EVERY block (Cycle 3: zero lite compromise)
            bh = add_fast_building(scene, b, bbox, idx, cfg["id"], footprints, lite=0)
            if bh is not None:
                added_blds += 1
            else:
                print(f"  [{cfg['id']}] skipped bld {b.get('id')} ({b.get('name')}) near asphalt")

        # Continuous terrain-following sidewalks & curbs clipped to this block's rect
        # Cycle 7/8: odd-reflection curb-end padding on all blocks except b6 (audit welds neighbouring
        # strips at 0.15 m, so splitting cannot isolate b6 and odd padding pushes b6 over Gate 6d).
        global CURB_ODD_PAD, CURB_SPLIT_LEN
        CURB_ODD_PAD = (k != "b6")
        CURB_SPLIT_LEN = 0.0
        n_curb = emit_block_streets(scene, rect, lane_runs)
        # Cycle 5: short-radius faceted granite quarter-arc corner returns at Korbacher side mouths
        n_fillets = emit_mouth_corner_returns(scene, k)

        # -------------------- Block-specific heroes, crosswalks, furniture, trees --------------------
        if k == "b1":
            build_moebel_boss(scene, gt, footprints)
            build_action(scene, gt, footprints)
            build_alte_heeresbaeckerei(scene, gt, footprints)
            build_magazinhof_silos(scene, gt, footprints)
            build_parkhaus(scene, gt, footprints)
            added_blds += 8  # 7 named + hall08 bespoke
            # Crosswalk across Moebel Boss street
            crosswalk_across_horiz_road(scene, 3770, -4172, 2.8)
            crosswalk_across_horiz_road(scene, 3752, -4172, 2.8)
            # Lamps
            add_lamp_safe(scene, [(3714.0, -4222.0), (3714.0, -4186.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(3812.0, -4262.0), (3810.0, -4238.0), (3806.0, -4214.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(3850.0, -4166.0), (3890.0, -4168.0), (3930.0, -4168.0), (3972.0, -4168.0)], spacing=26.0, height=8.0)
            add_lamp_safe(scene, [(3740.0, -4040.0), (3716.0, -4022.0), (3714.0, -3992.0)], spacing=28.0, height=8.0)
            # Forecourt edge accents: compact shrub planters instead of long hedges (industrial zone)
            # Facilities
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3728.0, -4169.5), pad=1.3, radius=0.8, yaw=0.0, with_shrub=True, seed=47, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3752.0, -4170.0), pad=1.3, radius=0.8, yaw=0.3, with_shrub=True, seed=48, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3822.0, -4245.0), pad=1.3, radius=0.8, yaw=0.6, with_shrub=True, seed=49, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (3708.0, -4158.0), pad=1.2, radius=1.1, yaw=0.0, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (3816.0, -4248.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (3788.0, -4166.0, 180.0, "Z205"), (3816.0, -4266.0, 90.0, "Z274-30"),
                (3822.0, -4234.0, 270.0, "Z205"), (3948.0, -4162.0, 0.0, "H"),
                (3612.0, -4020.0, 90.0, "Z350"), (3692.0, -4178.0, 180.0, "Z205"),
                (3936.0, -4266.0, 0.0, "Z283"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            for tx, tz, sp, scv in [
                (3704.0, -4198.0, "linden", 1.0), (3710.0, -4254.0, "oak", 0.95),
                (3834.0, -4262.0, "birch", 0.92), (3908.0, -4210.0, "conifer", 0.95),
                (4020.0, -4240.0, "linden", 0.95), (4022.0, -4180.0, "conifer", 0.92),
            ]:
                add_tree_safe(scene, footprints, global_placed, tx, tz, species=sp, scale=scv, yaw=tx * 1.3,
                              min_tree_sep=8.0, bounds=(x0 + 2, x1 - 2, z0 + 2, z1 - 2))
            n_trees = scatter_trees(scene, footprints, global_placed, 16, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4711)

        elif k == "b2":
            build_herz_jesu_kirche(scene, footprints)
            build_comenius_schule(scene, footprints)
            added_blds += 2
            crosswalk_across_vert_road(scene, -4205, 4240, 3.4)
            crosswalk_across_vert_road(scene, -4200, 4242, 3.4)
            crosswalk_across_horiz_road(scene, 4180, -4126, 3.2)
            crosswalk_across_horiz_road(scene, 4296, -4128, 3.2)
            add_lamp_safe(scene, [(4152.0, -4182.0), (4154.0, -4158.0), (4150.0, -4136.0)], spacing=26.0, height=8.0)
            add_lamp_safe(scene, [(4325.0, -4186.0), (4328.0, -4168.0), (4330.0, -4150.0)], spacing=26.0, height=8.0)
            add_lamp_safe(scene, [(4205.0, -4098.0), (4240.0, -4100.0), (4282.0, -4108.0)], spacing=28.0, height=8.0)
            add_grounded_hedge(scene, [(4312.0, -4184.0), (4322.0, -4185.0)], height=1.10, width=0.78, seed=4201)
            add_grounded_hedge(scene, [(4332.0, -4186.0), (4342.0, -4187.0)], height=1.08, width=0.78, seed=4202)
            add_grounded_hedge(scene, [(4226.0, -4212.0), (4238.0, -4211.0)], height=1.08, width=0.78, seed=4203)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (4157.0, -4163.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_glass_recycling_bank, (4308.0, -4166.0), pad=1.4, radius=1.2, yaw=1.2, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4334.0, -4172.0), pad=1.2, radius=1.1, yaw=1.57, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4290.0, -4176.0), pad=1.3, radius=0.8, yaw=0.2, with_shrub=True, seed=63, add_collider=False)
            for sx, sz, syaw, code in [
                (4152.0, -4166.0, 180.0, "Z205"), (4192.0, -4176.0, 0.0, "H"),
                (4236.0, -4194.0, 90.0, "Z274-30"), (4320.0, -4126.0, 180.0, "Z205"),
                (4284.0, -4110.0, 90.0, "Z350"), (4358.0, -4194.0, 270.0, "Z205"),
                (4140.0, -4092.0, 180.0, "H"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            for tx, tz, sp, scv in [
                (4144.0, -4210.0, "linden", 1.02), (4214.0, -4212.0, "linden", 1.05),
                (4212.0, -4166.0, "oak", 0.96), (4142.0, -4156.0, "birch", 0.92),
                (4282.0, -4160.0, "linden", 0.95), (4306.0, -4122.0, "conifer", 0.92),
                (4328.0, -4196.0, "oak", 0.94), (4408.0, -4138.0, "conifer", 0.9),
            ]:
                add_tree_safe(scene, footprints, global_placed, tx, tz, species=sp, scale=scv, yaw=tx * 1.3,
                              min_tree_sep=8.0, bounds=(x0 + 2, x1 - 2, z0 + 2, z1 - 2))
            n_trees = scatter_trees(scene, footprints, global_placed, 16, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4722)

        elif k == "b3":
            crosswalk_across_vert_road(scene, -3955, 3712, 3.2)
            crosswalk_across_vert_road(scene, -3930, 3712, 3.2)
            add_lamp_safe(scene, [(3742.0, -3992.0), (3778.0, -3993.0), (3820.0, -3993.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(3718.0, -3982.0), (3717.0, -3952.0), (3716.0, -3924.0)], spacing=28.0, height=8.0)
            add_grounded_hedge(scene, [(3872.0, -3942.0), (3884.0, -3942.5)], height=1.10, width=0.78, seed=4301)
            add_grounded_hedge(scene, [(3768.0, -4018.0), (3780.0, -4019.0)], height=1.08, width=0.78, seed=4302)
            add_grounded_hedge(scene, [(3924.0, -3986.0), (3936.0, -3987.0)], height=1.08, width=0.78, seed=4303)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3918.0, -3998.0), pad=1.3, radius=0.8, yaw=0.0, with_shrub=True, seed=71, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (3752.0, -3988.0), pad=1.2, radius=1.1, yaw=0.0, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (3734.0, -3994.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (3724.0, -3992.0, 90.0, "Z205"), (3824.0, -3988.0, 0.0, "Z274-30"),
                (3716.0, -3942.0, 270.0, "H"), (3872.0, -3990.0, 90.0, "Z350"),
                (3622.0, -3916.0, 180.0, "Z205"), (3898.0, -3936.0, 180.0, "Z205"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 21, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4733)

        elif k == "b4":
            crosswalk_across_vert_road(scene, -3990, 4162, 3.2)
            crosswalk_across_vert_road(scene, -4010, 4164, 3.2)
            add_lamp_safe(scene, [(4168.0, -4022.0), (4168.0, -3992.0), (4168.0, -3964.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4244.0, -3988.0), (4242.0, -3954.0), (4240.0, -3920.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4264.0, -4046.0), (4298.0, -4052.0), (4334.0, -4058.0)], spacing=28.0, height=8.0)
            add_grounded_hedge(scene, [(4176.0, -4042.0), (4188.0, -4042.5)], height=1.10, width=0.78, seed=4401)
            add_grounded_hedge(scene, [(4312.0, -3966.0), (4324.0, -3966.5)], height=1.08, width=0.78, seed=4402)
            add_grounded_hedge(scene, [(4202.0, -3930.0), (4214.0, -3930.5)], height=1.08, width=0.78, seed=4403)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (4196.0, -4040.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4268.0, -3960.0), pad=1.3, radius=0.8, yaw=0.3, with_shrub=True, seed=74, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4232.0, -3936.0), pad=1.2, radius=1.1, yaw=0.0, length=1.8, add_collider=False)
            for sx, sz, syaw, code in [
                (4172.0, -3996.0, 90.0, "Z205"), (4254.0, -3984.0, 270.0, "Z274-30"),
                (4170.0, -4042.0, 90.0, "H"), (4292.0, -4052.0, 180.0, "Z350"),
                (4232.0, -3928.0, 0.0, "Z205"), (4338.0, -3972.0, 270.0, "Z205"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 21, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4744)

        elif k == "b5":
            crosswalk_across_horiz_road(scene, 3730, -3775, 3.2)
            add_lamp_safe(scene, [(3728.0, -3770.0), (3764.0, -3769.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(3672.0, -3820.0), (3672.0, -3790.0)], spacing=30.0, height=8.0)
            add_grounded_hedge(scene, [(3745.0, -3808.0), (3753.5, -3808.4)], height=1.10, width=0.78, seed=4501)
            add_grounded_hedge(scene, [(3650.0, -3862.0), (3662.0, -3862.5)], height=1.08, width=0.78, seed=4502)
            add_grounded_hedge(scene, [(3770.0, -3530.0), (3778.0, -3531.0)], height=1.08, width=0.78, seed=4503)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (3754.0, -3766.0), pad=1.2, radius=1.1, yaw=0.0, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3704.0, -3768.0), pad=1.3, radius=0.8, yaw=0.4, with_shrub=True, seed=75, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (3736.0, -3748.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (3736.0, -3768.0, 0.0, "Z205"), (3776.0, -3768.0, 180.0, "Z274-30"),
                (3696.0, -3766.0, 90.0, "Z205"), (3716.0, -3692.0, 0.0, "Z350"),
                (3672.0, -3556.0, 90.0, "Z205"), (3762.0, -3518.0, 180.0, "H"),
                (3698.0, -3500.0, 0.0, "Z205"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 19, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4755)

        elif k == "b6":
            # --- NVV Haltestelle Am Kranichholz: authentic Kassel burgundy shelter with vitrine, bench & bin ---
            sh_x, sh_z = 3994.0, -3612.6
            sh_by = prop_base_y(scene, sh_x, sh_z, r=2.45, embed=0.02)
            try:
                furniture_de.add_baunatal_bus_shelter(
                    scene, (sh_x, sh_z), yaw=0.0, base_y=sh_by, bays=2,
                    with_vitrine=True, with_bin=True, add_collider=True,
                    name="ks047_nvv_shelter_am_kranichholz",
                )
            except Exception as exc:
                print("  [B6] NVV shelter warn:", exc)
            # Cycle 4 NVV stop upgrade: tactile strip, stop island/ramp, bus-bay paint, ad lightbox
            nvv_isl = add_nvv_stop_island(scene, x0=3989.2, x1=3997.9, z_top=-3614.78, z_bot=-3613.28, nx=7, nz=4)
            nvv_tac = add_tactile_curb_strip(scene, 3994.0, -3616.0, x0=3988.8, x1=4000.6, off0=0.17, off1=0.76, lift=0.012)
            add_bus_bay_rm(scene, x0=3984.6, x1=4005.8, depth=2.45, step=1.4)
            add_nvv_lightbox(scene, 3998.7, -3611.75, yaw_deg=0.0, base_y=None, sign_text="NVV FAHRPLAN")
            # Cycle 5: handrail, tactile warning disc, route-map side flag, terrace cheeks + planter
            add_nvv_cycle5_details(scene)
            # NVV stop pylons at OSM stop positions (south curbside full; north pylon re-seated on level terrace)
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, (3990.2, -3626.5), pad=0.95, radius=0.6, yaw=math.pi, with_bin=False, add_collider=False)
            for py_n in [(3986.6, -3612.5), (3987.2, -3612.0), (3986.0, -3613.0)]:
                if is_clear(scene, py_n[0], py_n[1], pad=0.95):
                    furniture_de.add_nvv_stop_pylon(scene, py_n, yaw=0.0, base_y=prop_base_y(scene, py_n[0], py_n[1], r=0.55),
                                                   with_bin=False, add_collider=False)
                    break
            # Foreground smaller neon-brown supplementary timetable board beside shelter
            for bx_s, bz_s in [(3990.0, -3629.0), (3989.4, -3611.6)]:
                add_fast_bollard(scene, bx_s, bz_s, height=0.92, radius=0.065, mat="GalvSteelDE")
            # Crosswalks along Korbacher Strasse + Am Kranichholz (middle sector)
            for xc, zh, wd in [(3840, -3629, 3.4), (3910, -3618, 3.6),
                               (3949.5, -3617, 3.6), (3975, -3619, 3.4),
                               (4020, -3621, 3.4)]:
                crosswalk_across_horiz_road(scene, xc, zh, wd)
            crosswalk_across_vert_road(scene, -3590, 4037, 3.2)
            crosswalk_across_vert_road(scene, -3540, 4038, 3.2)
            # Lamps
            add_lamp_safe(scene, [(3908.0, -3607.5), (3910.0, -3662.0), (3902.0, -3698.0), (3884.0, -3742.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(3830.0, -3622.0), (3862.0, -3620.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4034.0, -3596.0), (4036.0, -3560.0), (4038.0, -3524.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(3990.0, -3570.0), (3992.0, -3540.0), (3994.0, -3510.0)], spacing=28.0, height=8.0)
            # Hedges (trimmed to 3.4 m run to keep b6 below 2.13 MiB)
            add_grounded_hedge(scene, [(3970.8, -3638.0), (3974.2, -3638.2)], height=1.10, width=0.78, seed=4701)
            # Cycle 8: low shrub clusters softening hedge gaps in b6 (varied scale, kept to 3)
            for si, (sx_sh, sz_sh) in enumerate([(3967.4, -3638.5), (3968.4, -3640.4), (3965.9, -3639.6)]):
                add_shrub_cluster(scene, sx_sh, sz_sh, r=(0.46, 0.34, 0.52)[si % 3], h=(0.50, 0.70, 0.62)[si % 3], seed=8300 + si)
            # Facilities (slimmed for NVV stop upgrade budget headroom)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4016.0, -3602.0), pad=1.2, radius=1.1, yaw=1.57, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4000.0, -3604.0), pad=1.3, radius=0.8, yaw=0.0, with_shrub=False, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3978.0, -3638.0), pad=1.3, radius=0.8, yaw=0.5, with_shrub=True, seed=84, add_collider=False)
            # Cycle 5: postbox relocated cleanly beside the shelter/lightbox/flag cluster
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (4001.9, -3612.3), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (3976.0, -3604.0, 180.0, "H"), (4004.0, -3604.0, 0.0, "Z205"),
                (3812.0, -3622.0, 90.0, "Z274-30"), (3830.0, -3632.0, 180.0, "Z350"),
                (3948.0, -3610.0, 0.0, "Z205"), (3964.0, -3612.0, 180.0, "H"),
                (4032.0, -3564.0, 270.0, "Z205"), (4032.0, -3518.0, 270.0, "Z274-30"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 20, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4777)

        elif k == "b7":
            # Korbacher Strasse middle-east residential strip
            for xc, zh, wd in [(4075, -3628, 3.6), (4110, -3626, 3.4)]:
                crosswalk_across_horiz_road(scene, xc, zh, wd)
            add_lamp_safe(scene, [(4082.0, -3606.0), (4086.0, -3660.0), (4084.0, -3722.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4138.0, -3700.0), (4138.0, -3646.0)], spacing=28.0, height=8.0)
            add_grounded_hedge(scene, [(4112.0, -3762.0), (4124.0, -3762.5)], height=1.10, width=0.78, seed=4801)
            add_grounded_hedge(scene, [(4096.0, -3678.0), (4108.0, -3678.5)], height=1.08, width=0.78, seed=4802)
            add_grounded_hedge(scene, [(4104.0, -3592.0), (4116.0, -3592.5)], height=1.08, width=0.78, seed=4803)
            # Cycle 8: low shrub clusters at hedge gaps in b7 (mid-block verges & yard corners)
            for si, (sx_sh, sz_sh) in enumerate([(4126.4, -3761.0), (4128.2, -3763.2), (4125.6, -3764.0),
                                                  (4109.4, -3680.2), (4094.2, -3679.0),
                                                  (4118.2, -3591.4), (4119.8, -3593.6),
                                                  (4079.2, -3797.5), (4081.6, -3798.8)]):
                add_shrub_cluster(scene, sx_sh, sz_sh, r=(0.48, 0.34, 0.54)[si % 3], h=(0.52, 0.76, 0.64)[si % 3], seed=8400 + si)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4118.0, -3730.0), pad=1.2, radius=1.1, yaw=0.0, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4084.0, -3796.0), pad=1.3, radius=0.8, yaw=0.2, with_shrub=True, seed=85, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (4126.0, -3632.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (4088.0, -3624.0, 0.0, "Z205"), (4126.0, -3622.0, 180.0, "Z274-30"),
                (4104.0, -3680.0, 90.0, "H"), (4134.0, -3732.0, 0.0, "Z350"),
                (4078.0, -3582.0, 0.0, "Z205"), (4138.0, -3520.0, 180.0, "Z205"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 21, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4799)

        elif k == "b8":
            # Korbacher east & In der Hofstatt
            for xc, zh, wd in [(4180, -3619, 3.4), (4210, -3622, 3.4), (4255, -3636, 3.4)]:
                crosswalk_across_horiz_road(scene, xc, zh, wd)
            crosswalk_across_vert_road(scene, -3512, 4040, 3.2)
            add_lamp_safe(scene, [(4176.0, -3668.0), (4178.0, -3740.0), (4180.0, -3818.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4232.0, -3710.0), (4250.0, -3650.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4206.0, -3556.0), (4208.0, -3512.0)], spacing=28.0, height=8.0)
            add_grounded_hedge(scene, [(4256.6, -3538.15), (4262.6, -3539.65)], height=1.10, width=0.78, seed=4902)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4224.0, -3528.0), pad=1.3, radius=0.8, yaw=0.2, with_shrub=True, seed=91, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (4276.0, -3652.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (4204.0, -3624.0, 180.0, "Z350"), (4242.0, -3634.0, 0.0, "Z205"),
                (4278.0, -3644.0, 180.0, "Z205"), (4194.0, -3540.0, 90.0, "Z274-30"),
                (4268.0, -3482.0, 0.0, "Z205"), (4172.0, -3738.0, 270.0, "H"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 17, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4788)
            # Cycle 11: open Grunnelbach stream corridor + steel bank railing in the SE meadow
            stream_pts = [(4242.6, -3458.5), (4240.3, -3462.5), (4236.6, -3467.5), (4232.2, -3471.5),
                          (4228.6, -3476.5), (4224.8, -3482.5), (4221.4, -3488.5), (4219.6, -3494.0)]
            add_grunnelbach_stream(scene, stream_pts, half_w=0.62, depth=0.18, bank_h=0.16)
            # Cycle 12: small timber footbridge planks across the stream at mid-span (off water plane)
            fbx0, fbz0 = 4230.45, -3473.65
            fux, fuz = 0.81, -0.58  # across-stream axis
            for k_pl in range(5):
                off_a = -0.48 + 0.24 * k_pl
                pxp = fbx0 + fux * off_a
                pzp = fbz0 + fuz * off_a
                gyp = scene.ground_y(pxp, pzp) + 0.09
                add_obb_box(scene, pxp, pzp, -fuz, fux, 0.095, 0.62, gyp - 0.05, gyp + 0.045,
                            "DarkTimberDE", faces="tflr", uv_scale=0.7)
            # Cycle 13: low timber handrail posts + sloped rail along both footbridge edges
            for sgn_e in (-1.0, 1.0):
                ex0 = fbx0 - fuz * sgn_e * 0.56
                ez0 = fbz0 + fux * sgn_e * 0.56
                ey0 = scene.ground_y(ex0, ez0) + 0.09
                add_obb_box(scene, ex0, ez0, -fuz, fux, 0.045, 0.045, ey0 - 0.18, ey0 + 0.82,
                            "DarkTimberDE", faces="tflr", uv_scale=0.7)
                px_rail = fbx0 + fux * 0.48 - fuz * sgn_e * 0.56
                pz_rail = fbz0 + fuz * 0.48 + fux * sgn_e * 0.56
                add_sloped_rail(scene, (ex0, ey0 + 0.78, ez0), (px_rail, ey0 + 0.78, pz_rail),
                                0.042, 0.042, "DarkTimberDE")
            # steel pedestrian/waterside railing on the east bank (6 bays, terrain-following)
            rail_pts = [(4244.0, -3458.2), (4241.8, -3462.4), (4238.1, -3467.4), (4233.8, -3471.6),
                        (4230.2, -3476.6), (4226.4, -3482.6), (4223.0, -3488.4)]
            for i_r in range(len(rail_pts) - 1):
                p0r, p1r = rail_pts[i_r], rail_pts[i_r + 1]
                if scene.is_asphalt(*p0r) or scene.is_asphalt(*p1r):
                    continue
                y0r, y1r = scene.ground_y(*p0r), scene.ground_y(*p1r)
                add_obb_box(scene, p0r[0], p0r[1], 1.0, 0.0, 0.032, 0.032, y0r - 0.16, y0r + 0.98, "GalvSteelDE", faces="flr", uv_scale=0.8)
                add_sloped_rail(scene, (p0r[0], y0r + 0.94, p0r[1]), (p1r[0], y1r + 0.94, p1r[1]), 0.055, 0.045)
                add_sloped_rail(scene, (p0r[0], y0r + 0.52, p0r[1]), (p1r[0], y1r + 0.52, p1r[1]), 0.036, 0.036)
            # Cycle 14: waterside gravel path on east bank with low steel edging + grass tuft strip
            for i_r in range(len(rail_pts) - 1):
                p0r, p1r = rail_pts[i_r], rail_pts[i_r + 1]
                dxr, dzr = p1r[0] - p0r[0], p1r[1] - p0r[1]
                Lr = math.hypot(dxr, dzr) or 1.0
                uxr, uzr = dxr / Lr, dzr / Lr
                rxr, rzr = -uzr, uxr
                c0 = (p0r[0] + rxr * 0.62, p0r[1] + rzr * 0.62)
                c1 = (p1r[0] + rxr * 0.62, p1r[1] + rzr * 0.62)
                e0a = (c0[0] + rxr * 0.48, c0[1] + rzr * 0.48)
                e1a = (c1[0] + rxr * 0.48, c1[1] + rzr * 0.48)
                e0b = (c0[0] - rxr * 0.46, c0[1] - rzr * 0.46)
                e1b = (c1[0] - rxr * 0.46, c1[1] - rzr * 0.46)
                if any(scene.is_asphalt(px_, pz_) for px_, pz_ in (c0, c1, e0a, e1a, e0b, e1b)):
                    continue
                add_world_quad(scene, [
                    (c0[0] + rxr * 0.48, scene.ground_y(*e0a) + 0.022, c0[1] + rzr * 0.48),
                    (c1[0] + rxr * 0.48, scene.ground_y(*e1a) + 0.022, c1[1] + rzr * 0.48),
                    (c1[0] - rxr * 0.46, scene.ground_y(*e1b) + 0.022, c1[1] - rzr * 0.46),
                    (c0[0] - rxr * 0.46, scene.ground_y(*e0b) + 0.022, c0[1] - rzr * 0.46),
                ], "concrete_block_de", force_up=True, uv_scale=0.6)
                # low steel edging between path and stream bank
                add_sloped_rail(scene,
                                (e0b[0], scene.ground_y(*e0b) + 0.055, e0b[1]),
                                (e1b[0], scene.ground_y(*e1b) + 0.055, e1b[1]), 0.045, 0.075, "GalvSteelDE")
                # grass tuft strip along outer edge of path
                for tt in (0.25, 0.75):
                    gx = c0[0] + dxr * tt + rxr * 1.12
                    gz = c0[1] + dzr * tt + rzr * 1.12
                    if scene.is_asphalt(gx, gz):
                        continue
                    gy = scene.ground_y(gx, gz)
                    for gk in (-0.10, 0.10):
                        txg = gx + uxr * gk
                        tzg = gz + uzr * gk
                        add_obb_box(scene, txg, tzg, uxr, uzr, 0.045, 0.028, gy - 0.04, gy + 0.20 + 0.05 * (gk > 0),
                                    "ReedGreenDE", faces="tflr", uv_scale=0.7)
            # Wire-mesh fence posts + 3 horizontal wires along west bank (6 posts)
            west_pts = [(4241.6, -3458.4), (4239.0, -3462.4), (4235.6, -3467.6), (4231.2, -3472.4),
                        (4227.6, -3477.4), (4223.8, -3483.4), (4220.4, -3489.2)]
            wst_ok = []
            for wp_x, wp_z in west_pts:
                if scene.is_asphalt(wp_x, wp_z):
                    wst_ok.append(None)
                    continue
                gyw = scene.ground_y(wp_x, wp_z)
                add_obb_box(scene, wp_x, wp_z, 1.0, 0.0, 0.034, 0.034, gyw - 0.14, gyw + 1.06,
                            "GalvSteelDE", faces="flr", uv_scale=0.8)
                wst_ok.append((wp_x, wp_z, gyw))
            for iw in range(len(wst_ok) - 1):
                a_, b_ = wst_ok[iw], wst_ok[iw + 1]
                if a_ is None or b_ is None:
                    continue
                for hwire in (0.34, 0.62, 0.94):
                    add_sloped_rail(scene, (a_[0], a_[2] + hwire, a_[1]), (b_[0], b_[2] + hwire, b_[1]),
                                    0.016, 0.016, "GalvSteelDE")
            # 3 steel U-hoop barriers at the waterside path entrance (start of path near Korbacher)
            for uh_x, uh_z, uh_yaw in ((4244.9, -3459.6, 33.0), (4245.3, -3461.4, 33.0), (4243.6, -3457.8, 33.0)):
                if scene.is_asphalt(uh_x, uh_z):
                    continue
                rad_u = math.radians(uh_yaw)
                uxu, uzu = math.cos(rad_u), math.sin(rad_u)
                vxu, vzu = -uzu, uxu
                gyu = scene.ground_y(uh_x, uh_z)
                for s_u in (-0.38, 0.38):
                    add_obb_box(scene, uh_x + uxu * s_u, uh_z + uzu * s_u, uxu, uzu, 0.030, 0.030,
                                gyu - 0.14, gyu + 0.86, "GalvSteelDE", faces="flr", uv_scale=0.8)
                add_obb_box(scene, uh_x, uh_z, uxu, uzu, 0.42, 0.030, gyu + 0.86, gyu + 0.92,
                            "GalvSteelDE", faces="tflr", uv_scale=0.8)
                # small diagonal reflective stripe plate on top bar centre
                add_obb_box(scene, uh_x, uh_z + 0.0, uxu, uzu, 0.11, 0.012, gyu + 0.74, gyu + 0.86,
                            "SignWhiteDE", faces="lr", uv_scale=0.8)
            # Extra bank shrub/reed cluster at mid-stream (between footbridge and meadow edge)
            for k_ex, (ex_sh, ez_sh) in enumerate(((4224.2, -3481.4), (4220.6, -3487.2))):
                if not scene.is_asphalt(ex_sh, ez_sh):
                    add_shrub_cluster(scene, ex_sh, ez_sh, r=0.42 - 0.05 * k_ex, h=0.62 + 0.08 * k_ex, seed=8710 + k_ex)

        elif k == "b9":
            # Fraenkische Hofanlage hero + Highrise + Maerchenweg / Brudergrimm east
            build_fraenkische_hofanlage(scene, gt, footprints)
            added_blds += 1
            crosswalk_across_horiz_road(scene, 4330, -3656, 3.4)
            crosswalk_across_vert_road(scene, -3576, 4038, 3.2)
            add_lamp_safe(scene, [(4316.0, -3650.0), (4352.0, -3658.0), (4384.0, -3664.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4348.0, -3736.0), (4346.0, -3704.0), (4342.0, -3672.0)], spacing=28.0, height=8.0)
            add_lamp_safe(scene, [(4322.0, -3558.0), (4358.0, -3558.0)], spacing=28.0, height=8.0)
            add_grounded_hedge(scene, [(4346.0, -3544.4), (4352.8, -3545.5)], height=1.12, width=0.80, seed=4901)
            add_grounded_hedge(scene, [(4320.0, -3732.4), (4326.8, -3733.5)], height=1.08, width=0.78, seed=4905)
            # Cycle 11: sandstone-edged raised shrub bed beside the Hofanlage barn gable
            add_hofanlage_gable_bed(scene, 4366.8, -3522.2, yaw_deg=-17.0, length=2.2, width=0.8)
            # Cycle 12: timber garden bench beside the barn gable bed
            if is_clear(scene, 4368.6, -3519.4, pad=0.75):
                bgy = scene.ground_y(4368.6, -3519.4)
                add_obb_box(scene, 4368.6, -3519.4, 0.94, 0.57, 0.66, 0.17, bgy + 0.40, bgy + 0.46, "PicketTimberDE", faces="tflr", uv_scale=0.6)
                add_obb_box(scene, 4368.6 - 0.57 * 0.16, -3519.4 + 0.94 * 0.16, 0.94, 0.57, 0.66, 0.035, bgy + 0.46, bgy + 0.86, "PicketTimberDE", faces="flr", uv_scale=0.6)
                for bu_d in (-0.52, 0.52):
                    add_obb_box(scene, 4368.6 + 0.94 * bu_d, -3519.4 + 0.57 * bu_d, 0.94, 0.57, 0.045, 0.15, bgy - 0.14, bgy + 0.40, "DarkTimberDE", faces="flr", uv_scale=0.6)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4377.6, -3470.2), pad=1.2, radius=1.1, yaw=0.0, length=1.85, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4348.0, -3524.0), pad=1.3, radius=0.8, yaw=0.0, with_shrub=True, seed=92, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4336.0, -3510.0), pad=1.2, radius=1.1, yaw=1.57, length=1.8, add_collider=False)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (4396.0, -3676.0), pad=1.0, radius=0.5, yaw=0.0, add_collider=False)
            for sx, sz, syaw, code in [
                (4320.0, -3650.0, 180.0, "Z205"), (4368.0, -3660.0, 0.0, "Z205"),
                (4352.0, -3554.0, 90.0, "Z274-30"), (4312.0, -3740.0, 270.0, "H"),
                (4378.0, -3482.0, 0.0, "Z205"), (4344.0, -3462.0, 180.0, "Z350"),
            ]:
                add_grounded_stvo_sign(scene, sx, sz, yaw_deg=syaw, code=code)
            n_trees = scatter_trees(scene, footprints, global_placed, 21, (x0 + 3, x1 - 3), (z0 + 3, z1 - 3), seed=4789)

        # Cycle 4 residential/rear-courtyard micro-life: wheelie bins + bicycle racks
        microb = {"b1": (0, 0), "b2": (2, 1), "b3": (2, 1), "b4": (2, 1), "b5": (2, 1),
                  "b6": (1, 0), "b7": (2, 1), "b8": (0, 0), "b9": (2, 1)}.get(k, (0, 0))
        if microb[0] or microb[1]:
            try:
                scatter_micro_life(scene, footprints, rect, seed=9100 + int(k[1:]) * 7,
                                   n_bins=microb[0], n_bikes=microb[1])
            except Exception as exc:
                print(f"  [{cfg['id']}] micro-life warn:", exc)
        # Cycle 5/6: rear-yard depth - timber sheds, picket fences, raised planters & garden sets (b2-b9)
        yard_cfg = {"b1": (0, 0, 0, 0), "b2": (1, 1, 1, 1), "b3": (1, 1, 1, 1), "b4": (1, 1, 1, 1),
                    "b5": (1, 0, 1, 1), "b6": (1, 0, 1, 0), "b7": (1, 0, 1, 1), "b8": (1, 1, 1, 1), "b9": (1, 1, 1, 1)}.get(k, (0, 0, 0, 0))
        if any(yard_cfg):
            try:
                yd = scatter_rear_yard_depth(scene, footprints, rect, seed=9300 + int(k[1:]) * 5,
                                             n_sheds=yard_cfg[0], n_fences=yard_cfg[1], n_planters=yard_cfg[2],
                                             n_sets=yard_cfg[3])
                print(f"  [{cfg['id']}] rear-yard sheds/fences/planters/sets: {yd}")
            except Exception as exc:
                print(f"  [{cfg['id']}] rear-yard warn:", exc)

        extra_masks = [{"minX": rect[0] + 0.25, "maxX": rect[1] - 0.25,
                        "minZ": rect[2] + 0.25, "maxZ": rect[3] - 0.25}]

        if dry:
            # Audit-like dry check
            rh = count_mesh_road_hits(scene, 0) if hasattr(scene, "fsb") and scene.fsb is not None else 0
            curb_hits = 0
            for cp in scene.curb_profiles:
                if cp.get("kind") == "median":
                    continue
                p_xz = cp["pts_xz"]
                if len(p_xz):
                    for px, pz in p_xz:
                        if scene.is_asphalt(float(px), float(pz)):
                            curb_hits += 1
                            break
            max_curv = max([float(c.get("max_curv", 0)) for c in scene.curb_profiles] or [0.0])
            max_pk = max([float(p.get("max_above_fsb_m", 0)) for p in scene.parking_surfaces] or [0.0])
            cb_hits = 0
            for box in scene.collision_boxes:
                cx_b, cz_b, Lb, Wb = box["cx"], box["cz"], box["length"], box["width"]
                rad = math.radians(box["yawDeg"]); ca, sa = math.cos(rad), math.sin(rad)
                bad = False
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        if scene.is_asphalt(cx_b + su * Lb * ca - sv * Wb * sa, cz_b + su * Lb * sa + sv * Wb * ca):
                            bad = True; break
                    if bad: break
                if bad: cb_hits += 1
            pa_hits = 0
            for pa in scene.prop_anchors:
                if str(pa.get("kind", "")).startswith("car_"):
                    continue
                if scene.is_asphalt(pa["pos_xz"][0], pa["pos_xz"][1]):
                    pa_hits += 1
            max_pa_lev = max([max(0.0, float(pa["bottom_y"]) - float(pa["min_ground_y"])) for pa in scene.prop_anchors] or [0.0])
            # debug road-hit details (material + world pos)
            hit_by_mat = {}
            if hasattr(scene, "fsb") and scene.fsb is not None:
                m_dbg = scene.mesh
                vmat = {}
                for fi_d in range(len(m_dbg.faces)):
                    for vi_d in m_dbg.faces[fi_d]:
                        vmat[vi_d] = m_dbg.face_mats[fi_d]
                for vi_d in range(len(m_dbg.verts)):
                    lx, ly, lz = m_dbg.verts[vi_d]
                    wx_d = scene.anchor_x + lx; wz_d = scene.anchor_z - ly; wy_d = scene.anchor_y + lz
                    if not scene.fsb.has_asphalt(wx_d, wz_d):
                        continue
                    ml_d = str(vmat.get(vi_d, "")).lower()
                    if ml_d.startswith("rm_") or "_rm_" in ml_d:
                        continue
                    rys = [y for mm, y, _ in scene.fsb.hits_at(wx_d, wz_d) if mm == 0]
                    if not rys:
                        continue
                    dy_d = wy_d - max(rys)
                    if any(k in ml_d for k in ("curb", "kerb", "bordstein", "gutter")) and 0.0 <= dy_d <= 0.30:
                        continue
                    if -0.35 <= dy_d < 5.20:
                        mm_k = str(vmat.get(vi_d, "?"))
                        if mm_k not in hit_by_mat:
                            hit_by_mat[mm_k] = (round(wx_d,1), round(wy_d,2), round(wz_d,1), round(dy_d,2))
                            if sum(1 for _ in hit_by_mat) >= 8:
                                pass
            scene_specs.append({
                "id": cfg["id"], "dry": True,
                "verts": len(scene.mesh.verts), "tris": scene.mesh.triangle_count(),
                "curbs": len(scene.curb_profiles),
            })
            print(f"[DRY {cfg['id']}] blds={added_blds}/{len(groups[k])} verts={len(scene.mesh.verts)} "
                  f"tris={scene.mesh.triangle_count()} trees={len(scene.tree_instances)} "
                  f"props={len(scene.prop_anchors)} coll={len(scene.collision_boxes)} curbs={len(scene.curb_profiles)} "
                  f"masks={len(scene.masks)} | road_hits={rh} curb_hits={curb_hits} cb_hits={cb_hits} pa_hits={pa_hits} hits={hit_by_mat} "
                  f"max_curv={max_curv:.4f} max_pk={max_pk:.4f} max_lev={max_pa_lev:.3f} trees_total={len(global_placed)}")
            continue

        glb_path = os.path.join(OUT_DIR, f"{cfg['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{cfg['id']}_manifest.json")
        # Cycle 10 budget: all blocks <= 2.13 MiB; B8 kept <= 2.12 MiB
        block_max_mib = 2.12 if k == "b8" else 2.13
        ok, report = scene.build_and_verify(
            glb_path, max_mib=block_max_mib, out_manifest_json=manifest_path, raise_on_fail=False
        )
        print(f"[KS-047] {cfg['id']} ok={ok} blds={added_blds} curbs={n_curb} "
              f"size={report.get('size_mib', 0.0):.3f}MiB tris={report.get('tris', report.get('triangles'))} "
              f"verts={report.get('verts')} road_hits={report.get('road_hits')} "
              f"lev={report.get('max_levitation_m')} wrench={report.get('wavy_curb_ok')} "
              f"park={report.get('max_parking_above_fsb_m')} trees={len(scene.tree_instances)}")
        if not ok:
            print("  FAILURES:", report.get("errors"))
        scene_specs.append({
            "scene": scene,
            "id": cfg["id"],
            "name": cfg["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": extra_masks,
        })

    if dry:
        return scene_specs

    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("[KS-047] registered:", {k: res.get(k) for k in ("count", "glbs", "trees", "mask_overlaps") if isinstance(res, dict) and k in res} if isinstance(res, dict) else res)


if __name__ == "__main__":
    build_all(dry=("--dry" in sys.argv))
