#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-073 -- Jungfernkopf / Zentrum & Rothenberg (Tier 3) Cycle 3 Builder.

Splits KS-073 [3600, 5200] x [-10100, -8600] into 8 strictly disjoint sub-block GLBs
(<= 2.20 MiB each) using kassel_builder_kit + mapkit MapScene + furniture_de,
then registers atomically via:
  kbk.register_sector_scenes("KS-073", ..., supersedes=gt["sector"]["existing_landmark_ids"])

Sub-blocks (8 balanced zones):
  1. ks073_nw_west      -- NW Civic west: Kirche, Buergerhaus, Mensa, Hort, Kita, Sporthalle
  2. ks073_nw_east      -- NW East: Jungfernkopf S-Bahn/tram stop, Kiefernwaeldchen pine grove
  3. ks073_sw_north     -- SW North: Geilebachtal slopes + residential terraces
  4. ks073_sw_mid       -- SW Mid: Geilebachtal valley floor + terraces
  5. ks073_sw_terraces  -- SW Terraces: William-Lukan-Strasse homes + valley east slope
  6. ks073_sw_south     -- SW South: Aldi, tegut, Paul-Gerhardt-Kirche, Husaren-Grill
  7. ks073_east_north   -- East North: M-halls M02/M03/M09/M21/M25/M26/M32, Bickhardt Bau, yards
  8. ks073_east_south   -- East South: Gueterbahnhof rail halls, Geilebachtal east, bunker relic

Strictly ASCII / English (0 Cyrillic).
"""
from __future__ import annotations

import math
import os
import random
import sys

# Pre-import Blender-native numpy & PIL (py3.13) before ksh prepends venv (py3.14) paths
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit.terrain_math import is_asphalt as _tm_is_asphalt
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
import kassel_builder_kit as kbk

SECTOR_ID = "KS-073"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-073"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

# Cycle 5: OSM/LoD2 low structures (garages, carports, sheds, greenhouses, roof-only canopies)
# often carry bogus LoD2 roof height 10.65 m; clamp to real single-storey heights.
LOW_BTYPE_HEIGHT = {
    "roof": 2.9, "garage": 3.3, "garages": 3.1, "carport": 2.9, "carports": 2.9,
    "shed": 2.7, "sheds": 2.7, "greenhouse": 3.1, "hut": 2.8,
}
LOW_ID_HEIGHT_OVERRIDE = {
    # Nursery glass hall at Geilebachtal aue (next to 3 greenhouse ranges of the same nursery)
    "way/702048971": 4.2,
}
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
WALL_PALETTE = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "plaster_cream_de"]

SOLID_MATS = [
    ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
    ("RoofMetalLightDE", (0.62, 0.65, 0.68), 0.55, 0.30, 0.30),
    ("RoofMetalDarkDE", (0.34, 0.36, 0.38), 0.60, 0.30, 0.28),
    ("RoofDarkDE", (0.27, 0.29, 0.32), 0.72, 0.20, 0.25),
    # Cycle 4: bright galvanized / blue-grey ribbed metal cladding for east Gewerbe halls
    ("CladGalvLightDE", (0.72, 0.75, 0.78), 0.44, 0.48, 0.36),
    ("CladBlueGreyDE", (0.50, 0.60, 0.68), 0.50, 0.30, 0.32),
    ("DockBumperDE", (0.08, 0.08, 0.09), 0.88, 0.0, 0.18),
    ("ShelterFasciaDE", (0.13, 0.17, 0.22), 0.48, 0.34, 0.34),
    ("DockBoardDE", (0.06, 0.08, 0.12), 0.40, 0.10, 0.35),
    ("SkylightBandDE", (0.56, 0.66, 0.74), 0.35, 0.15, 0.35),
    ("WoodDoorDE", (0.33, 0.22, 0.14), 0.78, 0.0, 0.22),
    ("PlatformConcreteDE", (0.60, 0.60, 0.58), 0.86, 0.0, 0.20),
    ("PlatformEdgeDE", (0.69, 0.70, 0.71), 0.80, 0.0, 0.24),
    ("TactileYellowDE", (0.86, 0.71, 0.12), 0.78, 0.0, 0.25),
    ("WireDarkDE", (0.09, 0.09, 0.10), 0.55, 0.25, 0.30),
    ("BunkerConcreteDE", (0.50, 0.51, 0.48), 0.90, 0.0, 0.18),
    ("FasciaWhiteDE", (0.90, 0.90, 0.88), 0.55, 0.10, 0.30),
    ("FasciaBlueDE", (0.06, 0.22, 0.48), 0.50, 0.10, 0.30),
    ("FasciaGreenDE", (0.08, 0.30, 0.18), 0.50, 0.10, 0.30),
    ("FasciaRedDE", (0.60, 0.10, 0.10), 0.50, 0.10, 0.30),
    ("FasciaDarkDE", (0.11, 0.13, 0.15), 0.50, 0.20, 0.30),
    ("RM_WhiteStripeDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
    ("FenceWoodDE", (0.34, 0.24, 0.15), 0.82, 0.0, 0.18),
    ("WoodlandPathDE", (0.50, 0.45, 0.34), 0.90, 0.0, 0.15),
    ("AwningRedDE", (0.55, 0.09, 0.08), 0.65, 0.0, 0.25),
    ("AwningGreenDE", (0.08, 0.28, 0.16), 0.65, 0.0, 0.25),
    ("ChimneyDE", (0.32, 0.21, 0.17), 0.85, 0.0, 0.18),
    ("FenceMetalDE", (0.30, 0.32, 0.35), 0.55, 0.65, 0.30),
    # Geilebachtal mossy basalt, gravel banks, wet stones & woodland path earth
    ("MossBasaltDE", (0.19, 0.21, 0.16), 0.92, 0.0, 0.14),
    ("CreekGravelDE", (0.42, 0.40, 0.36), 0.94, 0.0, 0.12),
    ("WetPebbleDE", (0.32, 0.37, 0.34), 0.42, 0.0, 0.42),
    ("CreekBeamDE", (0.16, 0.21, 0.12), 0.92, 0.0, 0.12),
    ("RidgeVentGlassDE", (0.46, 0.56, 0.64), 0.34, 0.15, 0.36),
    # Cycle 4: lightweight street furniture solids (letterbox cluster, stop-post board)
    ("LetterYellowDE", (0.86, 0.63, 0.06), 0.42, 0.30, 0.40),
    ("LetterSlotDE", (0.06, 0.06, 0.07), 0.62, 0.30, 0.20),
    ("NvvBlueDE", (0.05, 0.24, 0.52), 0.46, 0.20, 0.35),
    # Cycle 5: exterior roller shutters beside residential windows (solid colors, no images)
    ("ShutterGreyDE", (0.62, 0.64, 0.66), 0.62, 0.05, 0.25),
    ("ShutterWoodDE", (0.33, 0.23, 0.15), 0.78, 0.0, 0.20),
    ("CarGlassLiteDE", (0.07, 0.09, 0.12), 0.18, 0.20, 0.55),
]


def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in SOLID_MATS:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception as exc:
            print("mat reg warn:", name, exc)
    # Cycle 4: bright galvanized & blue-grey corrugated ribbed metal cladding (Poly Haven corrugated_iron)
    try:
        if hasattr(mb, "_tex_specs") and "roof_metal_de" in mb._tex_specs:
            base = mb._tex_specs["roof_metal_de"]
            mb._tex_specs["CladGalvLightDE"] = dict(base, tint=(0.95, 0.98, 1.02), metallic=0.42, roughness=0.48)
            mb._tex_specs["CladBlueGreyDE"] = dict(base, tint=(0.72, 0.86, 0.98), metallic=0.30, roughness=0.52)
    except Exception as exc:
        print("clad mat warn:", exc)


def get_sign(scene, text, bg_rgb, fg_rgb):
    cache = getattr(scene, "_ks_sign_cache", None)
    if cache is None:
        cache = {}
        scene._ks_sign_cache = cache
    key = (text, bg_rgb, fg_rgb)
    if key in cache:
        return cache[key]
    try:
        mat = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    except Exception as exc:
        print("sign warn:", exc)
        mat = "FasciaWhiteDE"
    cache[key] = mat
    return mat


# ---------------------------------------------------------------------------
# Polygon / clearance / terrain helpers
# ---------------------------------------------------------------------------

def poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw_phys(pts):
    if poly_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def clean_poly(pts, eps=0.15, max_pts=12):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def convex_hull(pts):
    p = sorted(set((round(float(x), 2), round(float(z), 2)) for x, z in pts))
    if len(p) <= 3:
        return p

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    up = []
    for q in reversed(p):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0:
            up.pop()
        up.append(q)
    return lo[:-1] + up[:-1]


def _pt_asph_clear(scene, x, z, pad=0.55):
    if scene.is_asphalt(x, z):
        return False
    if pad <= 1e-4:
        return True
    fsb = scene.fsb
    if hasattr(fsb, "has_asphalt_pad"):
        return not fsb.has_asphalt_pad(x, z, pad=pad)
    for k in range(8):
        a = k * math.pi / 4.0
        if scene.is_asphalt(x + pad * math.cos(a), z + pad * math.sin(a)):
            return False
    return True


def _poly_clear_of_asphalt(scene, pts, pad=0.55, step=1.2):
    if not pts:
        return False
    cx, cz = poly_centroid(pts)
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        ns = max(1, int(math.ceil(L / step)))
        for k in range(ns):
            t = k / float(ns)
            x = ax + (bx - ax) * t
            z = az + (bz - az) * t
            if not _pt_asph_clear(scene, x, z, pad):
                return False
            for u in (0.25, 0.5, 0.75):
                if not _pt_asph_clear(scene, x * (1 - u) + cx * u, z * (1 - u) + cz * u, pad):
                    return False
    return _pt_asph_clear(scene, cx, cz, pad)


def _shrink_poly(pts, fac):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]


RANGE_SHRINK = (1.0, 0.985, 0.97, 0.955, 0.94, 0.925, 0.91, 0.895, 0.88, 0.86, 0.84, 0.82,
                0.80, 0.775, 0.75, 0.72, 0.69, 0.66, 0.63, 0.60, 0.57, 0.54, 0.51, 0.48,
                0.45, 0.42, 0.39, 0.36, 0.33, 0.30)


def safe_footprint(scene, bld, pad=0.55, min_area=13.0):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    if len(poly) < 3:
        return None, None
    if len(poly) > 3 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 1e-3:
        poly = poly[:-1]
    area0 = abs(float(bld.get("area_m2") or abs(poly_area(poly))))
    candidates = []
    try:
        rect, _ = kbk.oriented_rect_from_poly(poly)
        candidates.append((rect, "rect"))
    except Exception:
        pass
    if area0 > 1200.0 or len(poly) > 6:
        hull = convex_hull(poly)
        if len(hull) >= 3:
            candidates.append((hull, "hull"))
    if not candidates:
        candidates.append((clean_poly(poly, 0.15, 8), "poly"))
    best = None
    for base, kind in candidates:
        base = ensure_ccw_phys(base)
        for fac in RANGE_SHRINK:
            cand = base if fac == 1.0 else _shrink_poly(base, fac)
            ar = abs(poly_area(cand))
            if ar < min_area:
                break
            if best is not None and ar <= best[0]:
                break
            if _poly_clear_of_asphalt(scene, cand, pad=pad):
                if best is None or ar > best[0]:
                    best = (ar, cand, kind)
                break
    if best is None:
        return None, None
    return best[1], best[2]


def ground_info(scene, corners):
    n = len(corners)
    cx, cz = poly_centroid(corners)
    pts = list(corners) + [(cx, cz)]
    for i in range(n):
        a = corners[i]
        b = corners[(i + 1) % n]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        pts.append((mx, mz))
    if n == 4 and abs(poly_area(corners)) > 900.0:
        for u in (0.25, 0.75):
            for v in (0.25, 0.75):
                ax = corners[0][0] + (corners[1][0] - corners[0][0]) * u + (corners[3][0] - corners[0][0]) * v
                az = corners[0][1] + (corners[1][1] - corners[0][1]) * u + (corners[3][1] - corners[0][1]) * v
                pts.append((ax, az))
    vals = []
    for x, z in pts:
        try:
            vals.append(float(scene.fsb.surface_y(x, z, mode="max_ground")))
        except Exception:
            vals.append(float(scene.ground_y(x, z)))
    return min(vals), max(vals), cx, cz


# ---------------------------------------------------------------------------
# Low-level oriented quads / boxes
# ---------------------------------------------------------------------------

def _local_dir(wdir):
    return (float(wdir[0]), -float(wdir[2]), float(wdir[1]))


def emit_quad_facing(scene, wpts, out_dir, mat, uv_rect=None, uv_scale=None):
    loc = [scene.to_local(*p) for p in wpts]
    n = len(loc)
    if n < 3:
        return
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[-1][0] - loc[0][0], loc[-1][1] - loc[0][1], loc[-1][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    od = _local_dir(out_dir)
    flipped = (nx * od[0] + ny * od[1] + nz * od[2]) < 0.0
    if flipped:
        loc = list(reversed(loc))
    if uv_rect is None:
        if n == 4:
            if uv_scale is None:
                scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat)
            else:
                scene.mesh.add_quad_auto_uv(loc[0], loc[1], loc[2], loc[3], mat, uv_scale=uv_scale)
        else:
            scene.mesh.add_tri_world(loc[0], loc[1], loc[2], mat)
        return
    uvs = list(uv_rect)
    if flipped:
        uvs = list(reversed(uvs))
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def face_frame(p0, p1, cx, cz):
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = uz, -ux
    mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    if nx * (mx - cx) + nz * (mz - cz) < 0.0:
        nx, nz = -nx, -nz
    return {"p0": p0, "p1": p1, "L": L, "ux": ux, "uz": uz, "nx": nx, "nz": nz}


def face_pt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d,
            y,
            fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def emit_face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None, uv_scale=None):
    if u1 - u0 < 1e-3 or y1 - y0 < 1e-3:
        return
    pts = [face_pt(fr, u0, y0, d), face_pt(fr, u1, y0, d),
           face_pt(fr, u1, y1, d), face_pt(fr, u0, y1, d)]
    emit_quad_facing(scene, pts, (fr["nx"], 0.0, fr["nz"]), mat, uv_rect=uv_rect, uv_scale=uv_scale)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=None):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, uv_scale=uv_scale)


def add_oriented_box(scene, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_s=0.5, bottom=False, top=True):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def pt(lx, ly, lz):
        return (cx + lx * c - lz * s, cy + ly, cz + lx * s + lz * c)

    cb = [pt(-hx, -hy, -hz), pt(hx, -hy, -hz), pt(hx, -hy, hz), pt(-hx, -hy, hz)]
    ct = [pt(-hx, hy, -hz), pt(hx, hy, -hz), pt(hx, hy, hz), pt(-hx, hy, hz)]
    if top:
        emit_quad_facing(scene, [ct[0], ct[1], ct[2], ct[3]], (0, 1, 0), mat, uv_scale=uv_s)
    if bottom:
        emit_quad_facing(scene, [cb[0], cb[1], cb[2], cb[3]], (0, -1, 0), mat, uv_scale=uv_s)
    for i in range(4):
        j = (i + 1) % 4
        a_b, b_b = cb[i], cb[j]
        a_t, b_t = ct[i], ct[j]
        nx = (a_b[0] + b_b[0]) * 0.5 - cx
        nz = (a_b[2] + b_b[2]) * 0.5 - cz
        emit_quad_facing(scene, [a_b, b_b, b_t, a_t], (nx, 0.0, nz), mat, uv_scale=uv_s)


# ---------------------------------------------------------------------------
# Building massing emitter
# ---------------------------------------------------------------------------

def emit_building(scene, bld, corners, idx, block_id, *,
                  roof=None, wall_mat=None, roof_mat=None,
                  plinth=False, roof_h_override=None, wall_top_override=None,
                  ridge_monitor=False):
    corners = ensure_ccw_phys(corners)
    n = len(corners)
    gmin, gmax, cx, cz = ground_info(scene, corners)
    h_total = max(3.2, float(bld.get("height_m") or 8.0))
    wm_auto, r_auto, rm_auto, _ = kbk.pick_kassel_materials(bld, idx)
    wall_mat = wall_mat or wm_auto
    roof = roof or r_auto
    roof_mat = roof_mat or rm_auto

    if n != 4 and roof in ("gable", "hip"):
        roof = "flat"

    if n == 4 and roof in ("gable", "hip"):
        len01 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        len12 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        short_span = min(len01, len12)
        if roof == "gable":
            roof_h = min(3.4, max(1.35, short_span * 0.27))
        else:
            roof_h = min(3.1, max(1.25, short_span * 0.24))
        if roof_h_override is not None:
            roof_h = roof_h_override
        eave_y = gmin + max(2.6, h_total - roof_h)
    else:
        roof_h = 0.0
        eave_y = gmin + h_total
        if wall_top_override is not None:
            eave_y = float(wall_top_override)

    plinth_h = 0.45 if plinth else 0.0
    y_base = gmin - 1.35
    frames = [face_frame(corners[i], corners[(i + 1) % n], cx, cz) for i in range(n)]
    y_pt = gmin + plinth_h

    for fr in frames:
        p0, p1 = fr["p0"], fr["p1"]
        if plinth_h > 0.05:
            emit_quad_facing(scene, [(p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                                     (p1[0], y_pt, p1[1]), (p0[0], y_pt, p0[1])],
                             (fr["nx"], 0.0, fr["nz"]), "plinth_dark_de", uv_scale=2.0)
            emit_quad_facing(scene, [(p0[0], y_pt, p0[1]), (p1[0], y_pt, p1[1]),
                                     (p1[0], eave_y, p1[1]), (p0[0], eave_y, p0[1])],
                             (fr["nx"], 0.0, fr["nz"]), wall_mat, uv_scale=2.0)
        else:
            emit_quad_facing(scene, [(p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                                     (p1[0], eave_y, p1[1]), (p0[0], eave_y, p0[1])],
                             (fr["nx"], 0.0, fr["nz"]), wall_mat, uv_scale=2.0)

    if roof == "flat":
        top_pts = [(p[0], eave_y + 0.015, p[1]) for p in corners]
        if n == 4:
            emit_quad_facing(scene, top_pts, (0.0, 1.0, 0.0), roof_mat, uv_scale=2.0)
        else:
            ctop = (cx, eave_y + 0.015, cz)
            for i in range(n):
                a = top_pts[i]
                b = top_pts[(i + 1) % n]
                emit_quad_facing(scene, [a, b, ctop], (0.0, 1.0, 0.0), roof_mat, uv_scale=2.0)
    else:
        c0, c1, c2, c3 = corners
        len01 = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
        len12 = math.hypot(c2[0] - c1[0], c2[1] - c1[1])
        e0 = (c0[0], eave_y, c0[1])
        e1 = (c1[0], eave_y, c1[1])
        e2 = (c2[0], eave_y, c2[1])
        e3 = (c3[0], eave_y, c3[1])
        if len01 >= len12:
            mA = ((c3[0] + c0[0]) * 0.5, (c3[1] + c0[1]) * 0.5)
            mB = ((c1[0] + c2[0]) * 0.5, (c1[1] + c2[1]) * 0.5)
            if roof == "hip":
                rA = (mA[0] + (mB[0] - mA[0]) * 0.22, eave_y + roof_h, mA[1] + (mB[1] - mA[1]) * 0.22)
                rB = (mA[0] + (mB[0] - mA[0]) * 0.78, eave_y + roof_h, mA[1] + (mB[1] - mA[1]) * 0.78)
            else:
                rA = (mA[0], eave_y + roof_h, mA[1])
                rB = (mB[0], eave_y + roof_h, mB[1])
            f0, f1, f2, f3 = frames[0], frames[1], frames[2], frames[3]
            emit_quad_facing(scene, [e0, e1, rB, rA], (f0["nx"], 1.0, f0["nz"]), roof_mat, uv_scale=2.0)
            emit_quad_facing(scene, [e2, e3, rA, rB], (f2["nx"], 1.0, f2["nz"]), roof_mat, uv_scale=2.0)
            if roof == "hip":
                emit_quad_facing(scene, [e1, e2, rB], (f1["nx"], 1.0, f1["nz"]), roof_mat, uv_scale=2.0)
                emit_quad_facing(scene, [e3, e0, rA], (f3["nx"], 1.0, f3["nz"]), roof_mat, uv_scale=2.0)
            else:
                emit_quad_facing(scene, [e1, e2, rB], (f1["nx"], 0.0, f1["nz"]), wall_mat, uv_scale=2.0)
                emit_quad_facing(scene, [e3, e0, rA], (f3["nx"], 0.0, f3["nz"]), wall_mat, uv_scale=2.0)
            ridge_axis = (0.5 * ((rA[0] + rB[0]) - (e0[0] + e3[0]) * 0.5 - (rA[0] + rB[0]) * 0.5), 0.0)
        else:
            mL = ((c0[0] + c1[0]) * 0.5, (c0[1] + c1[1]) * 0.5)
            mR = ((c2[0] + c3[0]) * 0.5, (c2[1] + c3[1]) * 0.5)
            if roof == "hip":
                rA = (mL[0] + (mR[0] - mL[0]) * 0.22, eave_y + roof_h, mL[1] + (mR[1] - mL[1]) * 0.22)
                rB = (mL[0] + (mR[0] - mL[0]) * 0.78, eave_y + roof_h, mL[1] + (mR[1] - mL[1]) * 0.78)
            else:
                rA = (mL[0], eave_y + roof_h, mL[1])
                rB = (mR[0], eave_y + roof_h, mR[1])
            f0, f1, f2, f3 = frames[0], frames[1], frames[2], frames[3]
            emit_quad_facing(scene, [e1, e2, rB, rA], (f1["nx"], 1.0, f1["nz"]), roof_mat, uv_scale=2.0)
            emit_quad_facing(scene, [e3, e0, rA, rB], (f3["nx"], 1.0, f3["nz"]), roof_mat, uv_scale=2.0)
            if roof == "hip":
                emit_quad_facing(scene, [e0, e1, rA], (f0["nx"], 1.0, f0["nz"]), roof_mat, uv_scale=2.0)
                emit_quad_facing(scene, [e2, e3, rB], (f2["nx"], 1.0, f2["nz"]), roof_mat, uv_scale=2.0)
            else:
                emit_quad_facing(scene, [e0, e1, rA], (f0["nx"], 0.0, f0["nz"]), wall_mat, uv_scale=2.0)
                emit_quad_facing(scene, [e2, e3, rB], (f2["nx"], 0.0, f2["nz"]), wall_mat, uv_scale=2.0)

    # Optional pitched roof ridge monitor (rail halls / large warehouses)
    if ridge_monitor and n == 4 and roof in ("gable",):
        c0, c1, c2, c3 = corners
        len01 = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
        len12 = math.hypot(c2[0] - c1[0], c2[1] - c1[1])
        if len01 >= len12:
            rA = ((c0[0] + c3[0]) * 0.5, eave_y + roof_h, (c0[1] + c3[1]) * 0.5)
            rB = ((c1[0] + c2[0]) * 0.5, eave_y + roof_h, (c1[1] + c2[1]) * 0.5)
        else:
            rA = ((c0[0] + c1[0]) * 0.5, eave_y + roof_h, (c0[1] + c1[1]) * 0.5)
            rB = ((c2[0] + c3[0]) * 0.5, eave_y + roof_h, (c2[1] + c3[1]) * 0.5)
        rL = math.hypot(rB[0] - rA[0], rB[2] - rA[1])
        if rL >= 14.0:
            yaw_r = math.atan2(rB[2] - rA[1], rB[0] - rA[0])
            mx, mz = 0.5 * (rA[0] + rB[0]), 0.5 * (rA[1] + rB[1])
            # clerestory monitor ridge with glazed sides + metal cap
            add_oriented_box(scene, mx, eave_y + roof_h + 0.62, mz, rL * 0.72, 1.15, 0.72, yaw_r,
                             "SkylightBandDE", uv_s=0.5, top=False)
            add_oriented_box(scene, mx, eave_y + roof_h + 1.28, mz, rL * 0.76, 0.24, 1.55, yaw_r,
                             "RoofMetalDarkDE", uv_s=0.5, bottom=True)

    top_y = eave_y if roof == "flat" else eave_y + roof_h
    slope_faces = []
    cross_span = 0.0
    if n == 4 and roof in ("gable", "hip"):
        len01 = math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        len12 = math.hypot(corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        if len01 >= len12:
            slope_faces = [0, 2]
            cross_span = len12
        else:
            slope_faces = [1, 3]
            cross_span = len01
    return {
        "corners": corners, "frames": frames, "n": n,
        "gmin": gmin, "gmax": gmax, "cx": cx, "cz": cz,
        "eave_y": eave_y, "roof_h": roof_h, "roof": roof, "wall_mat": wall_mat,
        "roof_mat": roof_mat, "top_y": top_y, "h_total": h_total, "y_base": y_base,
        "plinth_h": plinth_h, "area": abs(poly_area(corners)),
        "slope_faces": slope_faces, "cross_span": cross_span,
    }


# ---------------------------------------------------------------------------
# Windows & facade detail emitters
# ---------------------------------------------------------------------------

def emit_window(scene, fr, uc, y0, w, h, frame_mat, frame=False, mullion=False, sill=False, d=0.030):
    if w < 0.35 or h < 0.45:
        return
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    # Cycle 5: recessed glazing (d=0.030) behind proud frame / mullion / projecting sill for real facade relief
    if frame:
        emit_face_quad(scene, fr, u0 - 0.11, u1 + 0.11, y0 - 0.09, y0 + h + 0.09, d + 0.024, frame_mat, uv_scale=2.0)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + h, d, "THA7WindowAtlasDE",
                   uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    if mullion and w >= 0.95:
        emit_face_quad(scene, fr, uc - 0.035, uc + 0.035, y0, y0 + h, d + 0.028, frame_mat, uv_scale=2.0)
    if sill:
        emit_face_quad(scene, fr, u0 - 0.14, u1 + 0.14, y0 - 0.14, y0 - 0.07, d + 0.038, frame_mat, uv_scale=2.0)


def emit_windows_lite(scene, info, bld, idx, frame_mat, tier="small"):
    """Budget-governed windows. tier in ('small','mid','hero')."""
    area = info["area"]
    eave_y = info["eave_y"]
    gmin = info["gmin"]
    frames = info["frames"]
    if not frames:
        return
    _key = scene.name.replace("ks073_", "")
    order = sorted(range(len(frames)), key=lambda i: -frames[i]["L"])
    main_f = order[0]
    wall_h = max(2.6, eave_y - gmin)

    if tier == "hero":
        fl_cap = max(2, min(5, int(round(wall_h / 3.0))))
        floor_h = max(2.75, (wall_h - 0.25) / fl_cap)
        faces = list(range(len(frames)))
    elif tier == "mid":
        # Cycle 4: trim 4-face/fl4 mid-tier window budgets so residential blocks keep budget for street life
        fl_cap = max(2, min(3, int(round(wall_h / 3.15))))
        floor_h = max(2.75, (wall_h - 0.25) / fl_cap)
        # Cycle 5: 130-170 m2 homes show 2 main faces only; larger blocks keep 3/full 4
        if _key in MID_MAX_FACES:
            faces = order[:MID_MAX_FACES[_key]]
        else:
            faces = list(range(len(frames))) if area >= 270.0 else (order[:2] if area < 170.0 else order[:3])
    else:
        if wall_h < 5.3:
            fl_cap = 1
        elif wall_h < 8.1:
            fl_cap = 2
        else:
            fl_cap = 3
        floor_h = max(2.7, (wall_h - 0.3) / fl_cap)
        faces = [order[0]]
        if area >= 85.0 and len(order) > 1 and frames[order[1]]["L"] >= 5.5:
            faces.append(order[1])

    is_hero = (tier == "hero")
    # Cycle 6/7: side / rear facade relief on plain background blocks (gable/hip homes + flat apartments)
    extra_rear = []
    if REAR_FACADE.get(_key, True) and tier in ("small", "mid") and len(frames) >= 3 and _mesh_room(scene, 20):
        if info["roof"] in ("gable", "hip"):
            rem = [i for i in order if i not in faces]
            if rem and frames[rem[0]]["L"] >= 3.4 and (tier == "mid" or area >= 48.0):
                faces = list(faces) + [rem[0]]
                extra_rear.append(rem[0])
                if tier == "mid" and len(rem) > 1 and frames[rem[1]]["L"] >= 4.2 and area >= 140.0 and _mesh_room(scene, 40):
                    faces = faces + [rem[1]]
                    extra_rear.append(rem[1])
        elif info["roof"] == "flat" and area >= 115.0:
            rem = [i for i in order if i not in faces]
            if rem and frames[rem[0]]["L"] >= 4.2:
                faces = list(faces) + [rem[0]]
                extra_rear.append(rem[0])
    lvl = FACADE_LEVEL.get(_key, 1)
    hsh_w = int(abs(info["cx"] * 7.31 + info["cz"] * 3.17 + info["cx"] * info["cz"] * 0.013)) % 100
    shut_mat = "ShutterWoodDE" if (hsh_w % 3 == 0) else "ShutterGreyDE"
    for fi in faces:
        fr = frames[fi]
        L = fr["L"]
        if L < 3.2:
            continue
        is_main = (fi == main_f)
        is_extra = (fi in extra_rear)
        if is_hero:
            bays = max(2, min(5, int(round(L / 4.2))))
        elif is_extra:
            bays = 1
        elif tier == "mid":
            bays = max(1, min(3, int(round(L / (5.2 if is_main else 6.8)))))
        else:
            bays = 1 if L < 7.5 else 2
            if not is_main:
                bays = 1
        margin = 0.9
        usable = max(0.8, L - 2.0 * margin)
        bay_w = usable / bays
        ww = min(1.42 if is_hero or is_main else 1.22, bay_w * 0.50)
        fl_use = fl_cap
        if is_extra:
            fl_use = 2 if (area >= 150.0 and fl_cap >= 2) else 1
        elif tier == "small":
            fl_use = fl_cap if is_main else (min(fl_cap, 2) if area >= 110.0 else 1)
        elif tier == "mid":
            fl_use = fl_cap if is_main else (min(fl_cap, 2) if area >= 270.0 else 1)
        use_frame = is_hero or (tier == "mid" and is_main and area >= 230.0 and not is_extra)
        use_mull = is_hero or (tier == "mid" and is_main and area >= 280.0 and not is_extra)
        for fl in range(fl_use):
            y0 = gmin + (info["plinth_h"] + 0.75 if info["plinth_h"] > 0.05 else 0.92) + fl * floor_h
            wh = min(1.42 if is_hero else 1.30, max(0.85, floor_h - 1.25))
            wh = min(wh, eave_y - 0.26 - y0)
            if wh < 0.55:
                continue
            for b in range(bays):
                uc = margin + bay_w * (b + 0.5)
                emit_window(scene, fr, uc, y0, ww, wh, frame_mat,
                            frame=use_frame, mullion=(use_mull and fl >= 0), sill=(is_hero and is_main))
                # Cycle 5: exterior roller shutters beside residential windows (cheap 2-quad relief)
                if lvl > 0 and not is_hero and not is_extra and info["roof"] in ("gable", "hip"):
                    want = (hsh_w % 5 == 0) if is_main else (lvl >= 2 and hsh_w % 6 == 0)
                    if want and fl == 0 and _mesh_room(scene, 10):
                        sw_ = min(0.33, ww * 0.30)
                        sh0 = y0 + 0.02
                        sh1 = y0 + wh - 0.02
                        wl0, wr0 = uc - ww * 0.5, uc + ww * 0.5
                        emit_face_quad(scene, fr, wl0 - 0.07 - sw_, wl0 - 0.07, sh0, sh1, 0.042, shut_mat, uv_scale=2.0)
                        emit_face_quad(scene, fr, wr0 + 0.07, wr0 + 0.07 + sw_, sh0, sh1, 0.042, shut_mat, uv_scale=2.0)


def _mesh_room(scene, cost_verts=0):
    cap = getattr(scene, "_ks_extra_cap", None)
    if cap is None:
        return True
    return len(scene.mesh.verts) + int(cost_verts) <= int(cap)


def add_roof_dormer(scene, info, fr, uc, yaw_dormer):
    """Lean pitched dormer on a gable/hip roof slope (3 quads = 6 tris, 12 verts)."""
    roof_h = info["roof_h"]
    eave_y = info["eave_y"]
    if roof_h < 1.45:
        return
    ix = fr["p0"][0] + (fr["p1"][0] - fr["p0"][0]) * (uc / max(fr["L"], 1e-3))
    iz = fr["p0"][1] + (fr["p1"][1] - fr["p0"][1]) * (uc / max(fr["L"], 1e-3))
    inward = min(max(info.get("cross_span", 8.0) * 0.5, 2.2) * 0.42, 3.2)
    ix -= fr["nx"] * inward
    iz -= fr["nz"] * inward
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    wy = eave_y + roof_h * 0.20
    h_d = min(1.02, max(0.72, roof_h * 0.48))
    w_d = 1.36

    def P(su, y, sd):
        return (ix + ux * su + nx * sd, y, iz + uz * su + nz * sd)

    fw = [P(-w_d * 0.5, wy, 0.0), P(w_d * 0.5, wy, 0.0),
          P(w_d * 0.5, wy + h_d, 0.0), P(-w_d * 0.5, wy + h_d, 0.0)]
    emit_quad_facing(scene, fw, (nx, 0.0, nz), info["wall_mat"], uv_scale=2.0)
    gw = w_d * 0.52
    gh = h_d * 0.68
    gwq = [P(-gw * 0.5, wy + 0.09, 0.035), P(gw * 0.5, wy + 0.09, 0.035),
           P(gw * 0.5, wy + 0.09 + gh, 0.035), P(-gw * 0.5, wy + 0.09 + gh, 0.035)]
    emit_quad_facing(scene, gwq, (nx, 0.0, nz), "THA7WindowAtlasDE",
                     uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    top_l = P(-w_d * 0.5, wy + h_d + 0.04, 0.02)
    top_r = P(w_d * 0.5, wy + h_d + 0.04, 0.02)
    rA = P(-w_d * 0.36, wy + h_d + 0.36, -1.30)
    rB = P(w_d * 0.36, wy + h_d + 0.36, -1.30)
    emit_quad_facing(scene, [top_l, top_r, rB, rA], (0.0, 1.0, 0.0), info["roof_mat"], uv_scale=2.0)


def add_roof_chimney(scene, info, off_x, off_z, hh=1.15):
    cx, cz = info["cx"], info["cz"]
    ridge_y = info["eave_y"] + info["roof_h"] if info["roof"] != "flat" else info["eave_y"]
    add_oriented_box(scene, cx + off_x, ridge_y + hh * 0.5 - 0.25, cz + off_z,
                     0.68, hh + 0.5, 0.68, 0.0, "ChimneyDE")


def add_balcony(scene, fr, uc, y_floor, width=3.0, depth=1.0):
    """Lean balcony: slab + slim dark metal railing (6 quads = 12 tris, 24 verts)."""
    if fr["L"] < width + 1.0 or y_floor < 1.5:
        return False
    for ux_off in (-width * 0.5, 0.0, width * 0.5):
        p = face_pt(fr, uc + ux_off, y_floor, depth + 0.12)
        if scene.is_asphalt(p[0], p[2]):
            return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def P(su, y, sd):
        return face_pt(fr, uc + su, y, sd)

    half = width * 0.5
    emit_quad_facing(scene, [P(-half, y_floor + 0.12, 0.02), P(half, y_floor + 0.12, 0.02),
                             P(half, y_floor + 0.12, depth), P(-half, y_floor + 0.12, depth)],
                     (0.0, 1.0, 0.0), "PlatformConcreteDE", uv_scale=2.0)
    emit_quad_facing(scene, [P(-half, y_floor, depth), P(half, y_floor, depth),
                             P(half, y_floor + 0.12, depth), P(-half, y_floor + 0.12, depth)],
                     (nx, 0.0, nz), "PlatformConcreteDE", uv_scale=2.0)
    y0r, y1r = y_floor + 0.14, y_floor + 1.02
    rail_front = [P(-half + 0.04, y0r, depth - 0.03), P(half - 0.04, y0r, depth - 0.03),
                  P(half - 0.04, y1r, depth - 0.03), P(-half + 0.04, y1r, depth - 0.03)]
    emit_quad_facing(scene, rail_front, (nx, 0.0, nz), "DarkMetalFrameDE", uv_scale=2.0)
    rail_l = [P(-half + 0.04, y0r, 0.02), P(-half + 0.04, y0r, depth - 0.03),
              P(-half + 0.04, y1r, depth - 0.03), P(-half + 0.04, y1r, 0.02)]
    emit_quad_facing(scene, rail_l, (-ux, 0.0, -uz), "DarkMetalFrameDE", uv_scale=2.0)
    rail_r = [P(half - 0.04, y0r, 0.02), P(half - 0.04, y0r, depth - 0.03),
              P(half - 0.04, y1r, depth - 0.03), P(half - 0.04, y1r, 0.02)]
    emit_quad_facing(scene, rail_r, (ux, 0.0, uz), "DarkMetalFrameDE", uv_scale=2.0)
    return True


def add_shop_awning(scene, fr, info, frac=0.5, color="AwningRedDE"):
    L = fr["L"]
    if L < 4.5:
        return False
    u0, u1 = L * 0.5 - L * frac * 0.5, L * 0.5 + L * frac * 0.5
    for u in (u0, 0.5 * (u0 + u1), u1):
        p = face_pt(fr, u, info["eave_y"] - 1.0, 1.25)
        if scene.is_asphalt(p[0], p[2]):
            return False
    y1 = info["gmin"] + info["plinth_h"] + 2.68
    pA = face_pt(fr, u0, y1, 0.05)
    pB = face_pt(fr, u1, y1, 0.05)
    pC = face_pt(fr, u1, y1 - 0.48, 1.12)
    pD = face_pt(fr, u0, y1 - 0.48, 1.12)
    emit_quad_facing(scene, [pA, pB, pC, pD], (0.0, 1.0, 0.0), color, uv_scale=2.0)
    pE = face_pt(fr, u1, y1 - 0.72, 1.12)
    pF = face_pt(fr, u0, y1 - 0.72, 1.12)
    emit_quad_facing(scene, [pD, pC, pE, pF], (fr["nx"], 0.0, fr["nz"]), color, uv_scale=2.0)
    return True


def add_front_porch(scene, info, fr, width=2.2, depth=1.05):
    """Compact German house entry porch: buried step slab + 2 slim posts + lean canopy (5 quads = 20 verts)."""
    L = fr["L"]
    if L < width + 1.2:
        return False
    uc = L * 0.5
    g = info["gmin"]
    y_p = g + info["plinth_h"]
    # Reject if asphalt within porch projection
    for su in (-width * 0.5, 0.0, width * 0.5):
        for sd in (0.5, depth + 0.25):
            p = face_pt(fr, uc + su, y_p + 2.6, sd)
            if scene.is_asphalt(p[0], p[2]):
                return False
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]

    def P(su, y, sd):
        return face_pt(fr, uc + su, y, sd)

    half = width * 0.5
    y_slab = y_p + 0.14
    # Step slab top + buried outer riser down to gmin - 0.32 (no levitation on slopes)
    emit_quad_facing(scene, [P(-half - 0.1, y_slab, 0.02), P(half + 0.1, y_slab, 0.02),
                             P(half + 0.1, y_slab, depth), P(-half - 0.1, y_slab, depth)],
                     (0.0, 1.0, 0.0), "PlatformConcreteDE", uv_scale=2.0)
    emit_quad_facing(scene, [P(-half - 0.1, g - 0.35, depth), P(half + 0.1, g - 0.35, depth),
                             P(half + 0.1, y_slab, depth), P(-half - 0.1, y_slab, depth)],
                     (nx, 0.0, nz), "PlatformConcreteDE", uv_scale=2.0)
    # Canopy roof (sloped) + front timber fascia
    y_c0 = y_p + 2.48
    y_c1 = y_p + 2.66
    pA = P(-half - 0.15, y_c1, 0.03)
    pB = P(half + 0.15, y_c1, 0.03)
    pC = P(half + 0.15, y_c0, depth + 0.12)
    pD = P(-half - 0.15, y_c0, depth + 0.12)
    emit_quad_facing(scene, [pD, pC, pB, pA], (0.0, 1.0, 0.0),
                     info["roof_mat"] if info["roof"] == "gable" else "RoofDarkDE", uv_scale=2.0)
    emit_quad_facing(scene, [pD, pC, face_pt(fr, uc + half + 0.15, y_c0 - 0.15, depth + 0.12),
                             face_pt(fr, uc - half - 0.15, y_c0 - 0.15, depth + 0.12)],
                     (nx, 0.0, nz), "WoodDoorDE", uv_scale=2.0)
    # Two slim timber posts buried to gmin-0.35 (2 quads -> 8 verts)
    for sgn in (-half + 0.08, half - 0.08):
        q0 = P(sgn, g - 0.35, depth - 0.04)
        q1 = P(sgn, g - 0.35, depth + 0.02)
        q2 = P(sgn, y_c0 - 0.02, depth + 0.02)
        q3 = P(sgn, y_c0 - 0.02, depth - 0.04)
        emit_quad_facing(scene, [q0, q1, q2, q3], (nx, 0.0, nz), "FenceWoodDE", uv_scale=1.0)
    return True


def add_facade_extras(scene, info, area):
    """Budgeted residential richness: chimneys, dormers, balconies, porches, shop awnings."""
    if info["roof"] == "flat":
        if area >= 420.0 and _mesh_room(scene, 22):
            add_roof_hvac(scene, info, [(0.0, 0.0, 2.4, 1.4, 0.80)], mat="RoofMetalLightDE")
        return
    if info["roof"] not in ("gable", "hip"):
        return
    frames = info["frames"]
    if not frames:
        return
    order = sorted(range(len(frames)), key=lambda i: -frames[i]["L"])
    main_fi = order[0]
    fr = frames[main_fi]
    L = fr["L"]
    wall_h = info["eave_y"] - info["gmin"]
    hsh = int(abs(info["cx"] * 7.31 + info["cz"] * 3.17 + info["cx"] * info["cz"] * 0.013)) % 100
    # chimneys (box silhouette, 20 verts / 10 tris) -- Cycle 4: trim tiny/2nd chimneys to fund street life
    _ckey = scene.name.replace("ks073_", "")
    _ch_min = 150.0 if _ckey in ("sw_south", "east_north") else 80.0
    if area >= _ch_min and info["roof_h"] >= 1.45:
        if (hsh % 3 == 0 or area >= 260.0) and _mesh_room(scene, 22):
            add_roof_chimney(scene, info, 0.0, 0.0, hh=1.02)
        if area >= 280.0 and L >= 12.0 and (hsh % 4 == 0) and _mesh_room(scene, 22):
            add_roof_chimney(scene, info, min(3.0, L * 0.24), -0.9, hh=0.88)
    # dormers on pitched roofs (12 verts / 6 tris) -- Cycle 4: extended to more residential pitched roofs
    if main_fi in info.get("slope_faces", []) and area >= 95.0 and L >= 7.0 and info["roof_h"] >= 1.50:
        if (hsh % 3 == 0 or area >= 200.0) and _mesh_room(scene, 16):
            add_roof_dormer(scene, info, fr, L * 0.34, math.atan2(fr["uz"], fr["ux"]))
        if L >= 12.0 and area >= 260.0 and (hsh % 4 == 0) and _mesh_room(scene, 16):
            add_roof_dormer(scene, info, fr, L * 0.66, math.atan2(fr["uz"], fr["ux"]))
    # balconies on apartment/mid-size blocks
    if area >= 190.0 and L >= 7.4 and wall_h >= 5.6:
        if (hsh % 2 == 0 or area >= 300.0) and _mesh_room(scene, 30):
            fl = 1
            uc = L * 0.5
            wh_floor = min(3.1, (wall_h - 0.4) / 2.0)
            stacks = 2 if (area >= 260.0 and wall_h >= 7.0) else 1
            for _st in range(stacks):
                yf = info["gmin"] + 0.35 + fl * wh_floor
                if yf + 1.2 < info["eave_y"] - 0.3 and _mesh_room(scene, 26):
                    add_balcony(scene, fr, uc, yf, width=min(3.0, L * 0.42), depth=1.0)
                fl += 1
    # ground-floor entry porch on selected pitched houses (20 verts)
    _lvl = FACADE_LEVEL.get(scene.name.replace("ks073_", ""), 1)
    if 78.0 <= area < 195.0 and info["roof"] == "gable" and L >= 6.0 and (hsh % (4 if _lvl >= 2 else 5) == 0):
        if _mesh_room(scene, 26):
            add_front_porch(scene, info, fr, width=min(2.3, max(1.8, L * 0.28)), depth=1.0)
    # ground-floor shop awning on selected small commercial frontage
    if area < 210.0 and 5.4 <= L <= 16.0 and info["roof"] == "gable" and (hsh % 3 == 0):
        if _mesh_room(scene, 12):
            add_shop_awning(scene, fr, info, frac=0.46,
                            color="AwningRedDE" if (hsh % 2 == 0) else "AwningGreenDE")


def emit_shopfront(scene, fr, info, sign_mat=None, fascia_mat="FasciaDarkDE",
                   frac0=0.07, frac1=0.93, glass_h=2.55, door_u=None,
                   panes=4, with_trim=True):
    L = fr["L"]
    if L < 5.0:
        return
    g = info["gmin"]
    y_p = g + info.get("plinth_h", 0.0)
    u0, u1 = L * frac0, L * frac1
    y0 = y_p + 0.12
    y1 = min(info["eave_y"] - 0.35, y0 + glass_h)
    if y1 - y0 < 1.2:
        return
    span = u1 - u0
    nb = max(2, min(panes, int(round(span / 2.8))))
    pw = span / nb
    for k in range(nb):
        a = u0 + k * pw + 0.10
        b = u0 + (k + 1) * pw - 0.10
        emit_face_quad(scene, fr, a, b, y0, y1, 0.045, "THA7WindowAtlasDE",
                       uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        if door_u is not None and abs((a + b) * 0.5 - door_u) < pw * 0.55:
            emit_face_quad(scene, fr, a + 0.05, b - 0.05, y0, y0 + min(2.3, y1 - y0 - 0.08), 0.07, "DarkMetalFrameDE", uv_scale=2.0)
    if with_trim:
        emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y1 + 0.02, y1 + 0.20, 0.075, "DarkMetalFrameDE", uv_scale=2.0)
        for k in range(1, nb):
            um = u0 + k * pw
            emit_face_quad(scene, fr, um - 0.06, um + 0.06, y0, y1, 0.07, "DarkMetalFrameDE", uv_scale=2.0)
    fy0 = y1 + 0.22
    fy1 = fy0 + 0.58
    if fy1 < info["eave_y"] - 0.12:
        emit_face_quad(scene, fr, u0 - 0.15, u1 + 0.15, fy0, fy1, 0.05, fascia_mat, uv_scale=2.0)
        if sign_mat:
            sw = min(span * 0.55, 5.8)
            sh = min(0.92, (fy1 - fy0) + 0.24)
            uc = 0.5 * (u0 + u1)
            emit_face_quad(scene, fr, uc - sw * 0.5, uc + sw * 0.5, fy0 + 0.06, fy0 + 0.06 + sh, 0.13, sign_mat,
                           uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])


def emit_tall_church_window(scene, fr, uc, y0, w, h, frame_mat):
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    emit_face_quad(scene, fr, u0 - 0.14, u1 + 0.14, y0 - 0.10, y0 + h * 0.86, 0.025, frame_mat, uv_scale=2.0)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + h * 0.86, 0.05, "THA7WindowAtlasDE",
                   uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    eA = face_pt(fr, u0, y0 + h * 0.86, 0.05)
    eB = face_pt(fr, u1, y0 + h * 0.86, 0.05)
    ap = face_pt(fr, uc, y0 + h + 0.18, 0.05)
    emit_quad_facing(scene, [ap, eA, eB], (fr["nx"], 0.0, fr["nz"]), "THA7WindowAtlasDE",
                     uv_rect=[(0.25, 0.5), (0.05, 0.05), (0.45, 0.05)])
    emit_face_quad(scene, fr, uc - 0.045, uc + 0.045, y0, y0 + h * 0.86, 0.075, frame_mat, uv_scale=2.0)


def emit_entrance_door(scene, fr, uc, y_p, width=1.7, height=2.25, mat="WoodDoorDE", frame_mat="DarkMetalFrameDE", canopy=True):
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    y0 = y_p + 0.06
    y1 = y0 + height
    emit_face_quad(scene, fr, u0 - 0.14, u1 + 0.14, y0 - 0.08, y1 + 0.14, 0.03, frame_mat, uv_scale=2.0)
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.055, mat)
    emit_face_quad(scene, fr, u0 + 0.24, u0 + 0.78, y1 - 0.85, y1 - 0.14, 0.068, "THA7WindowAtlasDE",
                   uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    if canopy:
        cw = face_pt(fr, uc, y1 + 0.42, 0.55)
        yaw = math.atan2(fr["uz"], fr["ux"])
        add_oriented_box(scene, cw[0], cw[1], cw[2], min(width + 0.9, 2.8), 0.14, 1.25, yaw, "FasciaDarkDE")


def add_roof_hvac(scene, info, offsets, mat="RoofMetalLightDE"):
    cx, cz = info["cx"], info["cz"]
    top_y = info["top_y"] if info["roof"] == "flat" else info["eave_y"] + info["roof_h"] * 0.45
    for ox, oz, sx, sz, hh in offsets:
        add_oriented_box(scene, cx + ox, top_y + hh * 0.5 + 0.01, cz + oz, sx, hh, sz, 0.15, mat)


def add_square_tower(scene, wx, wz, y_base, shaft_top, half, wall_mat, spire_mat, spire_h,
                     belfry_mat="THA7WindowAtlasDE", cross=True, louver=True):
    corners = ensure_ccw_phys([(wx - half, wz - half), (wx + half, wz - half),
                               (wx + half, wz + half), (wx - half, wz + half)])
    frames = [face_frame(corners[i], corners[(i + 1) % 4], wx, wz) for i in range(4)]
    for fr in frames:
        p0, p1 = fr["p0"], fr["p1"]
        emit_quad_facing(scene, [(p0[0], y_base, p0[1]), (p1[0], y_base, p1[1]),
                                 (p1[0], shaft_top, p1[1]), (p0[0], shaft_top, p0[1])],
                         (fr["nx"], 0.0, fr["nz"]), wall_mat, uv_scale=2.0)
        L = fr["L"]
        for k in (0.30, 0.70):
            uc = L * k
            emit_face_quad(scene, fr, uc - 0.42, uc + 0.42, shaft_top - 2.4, shaft_top - 0.75, 0.05, belfry_mat,
                           uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        emit_face_quad(scene, fr, L * 0.5 - 0.22, L * 0.5 + 0.22, shaft_top - 6.4, shaft_top - 4.4, 0.05, belfry_mat,
                       uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        if louver:
            # Stone cornice band + copper-green louver band near belfry
            emit_face_quad(scene, fr, -0.03, L + 0.03, shaft_top - 0.42, shaft_top - 0.12, 0.14, "PlatformEdgeDE", uv_scale=2.0)
            emit_face_quad(scene, fr, L * 0.14, L * 0.86, shaft_top - 4.15, shaft_top - 3.55, 0.09, "FasciaDarkDE", uv_scale=2.0)
        # Cycle 10: church tower clock plate (white dial + dark bezel + hands) on each face
        ck_u, ck_y = L * 0.5, shaft_top - 5.55
        emit_face_quad(scene, fr, ck_u - 0.62, ck_u + 0.62, ck_y - 0.62, ck_y + 0.62, 0.08, "FasciaDarkDE", uv_scale=2.0)
        emit_face_quad(scene, fr, ck_u - 0.50, ck_u + 0.50, ck_y - 0.50, ck_y + 0.50, 0.10, "PlatformEdgeDE", uv_scale=2.0)
        emit_face_quad(scene, fr, ck_u - 0.05, ck_u + 0.05, ck_y - 0.02, ck_y + 0.38, 0.125, "FasciaDarkDE", uv_scale=2.0)
        emit_face_quad(scene, fr, ck_u - 0.02, ck_u + 0.30, ck_y - 0.05, ck_y + 0.05, 0.125, "FasciaDarkDE", uv_scale=2.0)
    c_top = [(p[0], shaft_top, p[1]) for p in corners]
    apex = (wx, shaft_top + spire_h, wz)
    for i in range(4):
        emit_quad_facing(scene, [c_top[i], c_top[(i + 1) % 4], apex],
                         (frames[i]["nx"], 1.0, frames[i]["nz"]), spire_mat, uv_scale=2.0)
    if cross:
        hc = 1.55
        arm_y = shaft_top + spire_h + 0.95
        add_world_box(scene, wx - 0.055, apex[1] - 0.02, wz - 0.055, wx + 0.055, apex[1] + hc, wz + 0.055, "FasciaDarkDE")
        add_world_box(scene, wx - 0.46, arm_y - 0.05, wz - 0.045, wx + 0.46, arm_y + 0.05, wz + 0.045, "FasciaDarkDE")


def _find_clear_center(scene, wx, wz, clear_r, max_r=14.0, relief=None):
    def is_clear(x, z):
        if scene.is_asphalt(x, z):
            return False
        pad = 0.3
        for ox, oz in ((pad, 0), (-pad, 0), (0, pad), (0, -pad)):
            if scene.is_asphalt(x + ox, z + oz):
                return False
        for rr in (clear_r * 0.55, clear_r):
            for k in range(12):
                a = k * math.pi / 6.0
                if scene.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                    return False
        if relief is not None:
            ys = []
            rr = max(0.8, clear_r * 0.6)
            for k in range(8):
                a = k * math.pi / 4.0
                ys.append(float(scene.fsb.surface_y(x + rr * math.cos(a), z + rr * math.sin(a), mode="max_ground")))
            if (max(ys) - min(ys)) > relief:
                return False
        return True

    if is_clear(wx, wz):
        return (wx, wz)
    for step in range(1, int(max_r / 1.0) + 1):
        r = step * 1.0
        for k in range(12):
            a = k * math.pi / 6.0
            nx, nz = wx + r * math.cos(a), wz + r * math.sin(a)
            if is_clear(nx, nz):
                return (round(nx, 2), round(nz, 2))
    return None


# ---------------------------------------------------------------------------
# Hero landmark builders
# ---------------------------------------------------------------------------

def build_church(scene, bld, corners, idx, kind="ev"):
    if kind == "ev":
        info = emit_building(scene, bld, corners, idx, "church", roof="gable",
                             wall_mat="plaster_warm_de", roof_mat="roof_clay_de", plinth=True)
        tower_top_above = 15.8
        spire_h = 7.6
        tw_half = 2.25
    else:
        info = emit_building(scene, bld, corners, idx, "church", roof="gable",
                             wall_mat="plaster_cream_de", roof_mat="roof_slate_de", plinth=True)
        tower_top_above = 16.5
        spire_h = 8.8
        tw_half = 2.1
    frames = info["frames"]
    order = sorted(range(len(frames)), key=lambda i: -frames[i]["L"])
    long_pair = (order[0], 3 - order[0])
    for fi in long_pair:
        fr = frames[fi]
        L = fr["L"]
        if L < 5.0:
            continue
        nb = max(2, min(5, int(round(L / 5.0))))
        for k in range(nb):
            uc = L * (0.12 + 0.76 * (k + 0.5) / nb)
            y0 = info["gmin"] + 2.35
            h = min(3.9, info["eave_y"] - y0 - 0.85)
            if h >= 2.0:
                emit_tall_church_window(scene, fr, uc, y0, 0.92, h, "WhiteFrameDE")
    short_pair = [i for i in range(4) if i not in long_pair]
    sf = frames[short_pair[0]]
    Ls = sf["L"]
    if Ls >= 3.2:
        emit_entrance_door(scene, sf, Ls * 0.5, info["gmin"] + info["plinth_h"], width=1.9, height=2.5,
                           mat="WoodDoorDE", frame_mat="DarkMetalFrameDE", canopy=False)
        emit_face_quad(scene, sf, Ls * 0.5 - 0.75, Ls * 0.5 + 0.75, info["eave_y"] - 2.05, info["eave_y"] - 1.25, 0.055,
                       "THA7WindowAtlasDE", uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    # Crossing roof dormers + ridge fleche on nave
    if frames:
        fr0 = frames[order[0]]
        if fr0["L"] >= 8.0 and info["roof_h"] >= 1.6:
            add_roof_dormer(scene, info, fr0, fr0["L"] * 0.32, math.atan2(fr0["uz"], fr0["ux"]))
            add_roof_dormer(scene, info, fr0, fr0["L"] * 0.68, math.atan2(fr0["uz"], fr0["ux"]))
    c0, c1, c2, c3 = info["corners"]
    mA = ((c0[0] + c1[0]) * 0.5, (c0[1] + c1[1]) * 0.5)
    mB = ((c2[0] + c3[0]) * 0.5, (c2[1] + c3[1]) * 0.5)
    dx, dz = mB[0] - mA[0], mB[1] - mA[1]
    dl = math.hypot(dx, dz) or 1.0
    ux, uz = dx / dl, dz / dl
    # Small ridge fleche/rooster finial at nave center
    add_oriented_box(scene, info["cx"], info["eave_y"] + info["roof_h"] + 0.85, info["cz"],
                     0.55, 1.7, 0.55, math.atan2(uz, ux), "ChimneyDE")
    # Cycle 10: crossing gable band + ridge-end finial crosses on both church gables
    _ry = info["eave_y"] + info["roof_h"]
    for _sgn in (-1.0, 1.0):
        _gx = info["cx"] + ux * _sgn * (dl * 0.5 - 0.35)
        _gz = info["cz"] + uz * _sgn * (dl * 0.5 - 0.35)
        add_world_box(scene, _gx - 0.06, _ry - 0.05, _gz - 0.06, _gx + 0.06, _ry + 0.95, _gz + 0.06, "FasciaDarkDE")
        add_world_box(scene, _gx - 0.34, _ry + 0.55, _gz - 0.05, _gx + 0.34, _ry + 0.65, _gz + 0.05, "FasciaDarkDE")
    cands = []
    for sgn in (-1.0, 1.0):
        base_x = info["cx"] + ux * sgn * (dl * 0.5 + tw_half * 0.55)
        base_z = info["cz"] + uz * sgn * (dl * 0.5 + tw_half * 0.55)
        cands.append((base_x, base_z))
        cands.append((base_x - uz * 1.9 * sgn, base_z + ux * 1.9 * sgn))
    tower_c = None
    for tx, tz in cands:
        tower_c = _find_clear_center(scene, tx, tz, tw_half + 0.6, max_r=4.0, relief=None)
        if tower_c is not None:
            break
    if tower_c is not None:
        tx, tz = tower_c
        gys = [float(scene.fsb.surface_y(tx + (tw_half + 0.3) * math.cos(k * math.pi / 4.0),
                                         tz + (tw_half + 0.3) * math.sin(k * math.pi / 4.0), mode="max_ground"))
               for k in range(8)]
        gmin_t = min(gys + [float(scene.fsb.surface_y(tx, tz, mode="max_ground"))])
        add_square_tower(scene, tx, tz, gmin_t - 1.35, gmin_t + tower_top_above, tw_half,
                         info["wall_mat"], "roof_slate_de", spire_h)
    return info


def add_retail_details(scene, info, bld, idx, brand="aldi"):
    if brand == "aldi":
        fascia, txt, bg, fg = "FasciaBlueDE", "ALDI", (0, 48, 135), (252, 210, 20)
    else:
        fascia, txt, bg, fg = "FasciaGreenDE", "tegut", (12, 92, 48), (250, 250, 244)
    frames = info["frames"]
    main_fi = max(range(len(frames)), key=lambda i: frames[i]["L"])
    fr = frames[main_fi]
    sign_mat = get_sign(scene, txt, bg, fg)
    info["skip_ground_band"] = True
    emit_shopfront(scene, fr, info, sign_mat=sign_mat, fascia_mat=fascia,
                   frac0=0.08, frac1=0.92, glass_h=min(2.85, info["eave_y"] - info["gmin"] - 1.10),
                   door_u=fr["L"] * 0.45, panes=max(3, int(fr["L"] / 4.2)))
    back_fi = (main_fi + 2) % len(frames)
    if frames[back_fi]["L"] >= 8.0:
        fr2 = frames[back_fi]
        u0 = fr2["L"] * 0.5 - 1.8
        emit_face_quad(scene, fr2, u0, u0 + 3.6, info["gmin"] + 0.50, info["gmin"] + 3.5, 0.04, "GarageDoorSteelDE")
    tx_off = 4.5 * fr["ux"]
    tz_off = 4.5 * fr["uz"]
    add_roof_hvac(scene, info, [(0.0, 0.0, 4.0, 2.1, 1.2), (tx_off, tz_off, 2.6, 1.7, 1.0)],
                  mat="RoofMetalLightDE")


def add_hero_facade(scene, info, bld, idx, sign_spec=None, tall_windows=False, commercial=False,
                    fascia="FasciaDarkDE", glass_frac=(0.10, 0.90), hvac=False):
    frames = info["frames"]
    main_fi = max(range(len(frames)), key=lambda i: frames[i]["L"])
    fr = frames[main_fi]
    sign_mat = get_sign(scene, sign_spec[0], sign_spec[1], sign_spec[2]) if sign_spec else None
    if commercial:
        info["skip_ground_band"] = True
        emit_shopfront(scene, fr, info, sign_mat=sign_mat, fascia_mat=fascia,
                       frac0=glass_frac[0], frac1=glass_frac[1],
                       glass_h=min(2.70, info["eave_y"] - info["gmin"] - 1.15),
                       door_u=fr["L"] * 0.5, panes=max(2, int(fr["L"] / 3.6)))
    elif sign_mat and fr["L"] >= 4.0:
        sw = min(fr["L"] * 0.62, 5.4)
        uc = fr["L"] * 0.5
        sy = min(info["eave_y"] - 0.95, info["gmin"] + info["plinth_h"] + 2.95)
        emit_face_quad(scene, fr, uc - sw * 0.5, uc + sw * 0.5, sy, sy + min(0.85, sw / 5.0), 0.12, sign_mat,
                       uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    emit_windows_lite(scene, info, bld, idx, "WhiteFrameDE", tier="hero")
    if tall_windows:
        for fi, fr2 in enumerate(frames):
            if fi == main_fi or fr2["L"] < 6.5:
                continue
            nbt = max(1, min(3, int(round(fr2["L"] / 8.0))))
            for k in range(nbt):
                uc = fr2["L"] * (0.18 + 0.64 * (k + 0.5) / nbt)
                emit_tall_church_window(scene, fr2, uc, info["gmin"] + 2.1, 0.85,
                                        min(3.2, info["eave_y"] - info["gmin"] - 3.0), "WhiteFrameDE")
        for fi, fr2 in enumerate(frames):
            if fi != main_fi and fr2["L"] >= 4.0:
                emit_entrance_door(scene, fr2, fr2["L"] * 0.5, info["gmin"] + info["plinth_h"],
                                   width=1.7, height=2.3, mat="WoodDoorDE", frame_mat="DarkMetalFrameDE", canopy=True)
                break
    if hvac:
        add_roof_hvac(scene, info, [(0.0, 0.0, 3.0, 1.9, 1.15)], mat="RoofMetalLightDE")


def add_hall_details(scene, info, bld, idx, sign_spec=None, huge=False, docks=2, bands=True, vents=1,
                     fascia="DarkMetalFrameDE", corrugated=True, rib_bands=True, downpipes=True,
                     ridge_mon=True, ramp=False, clad_mat="roof_metal_de", dock_trim=False):
    frames = info["frames"]
    main_fi = max(range(len(frames)), key=lambda i: frames[i]["L"])
    fr = frames[main_fi]
    L = fr["L"]
    g = info["gmin"]
    h = info["eave_y"] - g
    yaw = math.atan2(fr["uz"], fr["ux"])
    # Corrugated metal cladding bands above a concrete/plaster dado along long facades
    if corrugated and h >= 5.0 and L >= 14.0:
        y_clad0 = g + max(2.6, min(3.4, h * 0.38))
        y_clad1 = info["eave_y"] - 0.06
        if y_clad1 - y_clad0 >= 1.6:
            for fi in (main_fi, (main_fi + 2) % len(frames)):
                fr2 = frames[fi]
                if fr2["L"] < 12.0:
                    continue
                emit_face_quad(scene, fr2, 0.04, fr2["L"] - 0.04, y_clad0, y_clad1, 0.045, clad_mat, uv_scale=1.0)
                emit_face_quad(scene, fr2, -0.02, fr2["L"] + 0.02, y_clad0 - 0.14, y_clad0 + 0.04, 0.085,
                               "DarkMetalFrameDE", uv_scale=2.0)
                # Horizontal standing-seam shadow line at mid cladding for brightened hero halls
                if clad_mat != "roof_metal_de":
                    y_mid = 0.5 * (y_clad0 + y_clad1)
                    emit_face_quad(scene, fr2, 0.04, fr2["L"] - 0.04, y_mid - 0.05, y_mid + 0.05, 0.062,
                                   "RoofMetalDarkDE", uv_scale=2.0)
    # Vertical rib pilasters (corrugation rhythm) on main facade
    if rib_bands and L >= 18.0 and h >= 5.0:
        nb_r = max(2, min(4, int(L / 16.0)))
        for k in range(nb_r):
            u_r = L * (0.12 + 0.76 * k / max(1, nb_r - 1))
            emit_face_quad(scene, fr, u_r - 0.16, u_r + 0.16, g, info["eave_y"] - 0.05, 0.075, "RoofMetalDarkDE", uv_scale=2.0)
    # Ridge monitor / roof clerestory on huge rail halls
    if ridge_mon and L >= 30.0:
        n_mon = 2 if L >= 60.0 else 1
        for mi in range(n_mon):
            u_m = L * (0.28 + 0.44 * mi / max(1, n_mon - 1 if n_mon > 1 else 1))
            if n_mon == 1:
                u_m = L * 0.5
            p_m = face_pt(fr, u_m, g + h * 0.5, h * 0.16)
            cxw, czw = p_m[0], p_m[2]
            sx = min(L * (0.30 if n_mon == 2 else 0.42), 26.0 if huge else 16.0)
            add_oriented_box(scene, cxw, info["eave_y"] + 0.50, czw, sx, 0.95, 2.4, yaw,
                             "RidgeVentGlassDE", uv_s=0.5, top=False)
            add_oriented_box(scene, cxw, info["eave_y"] + 1.04, czw, sx + 0.4, 0.18, 2.9, yaw,
                             "RoofMetalDarkDE", uv_s=0.5, bottom=True)
    # Skylight / vent strips on roof
    if vents > 0 and L >= 16.0:
        for k in range(vents):
            lat = (k - (vents - 1) * 0.5) * 5.5
            cxw = info["cx"] + fr["nx"] * lat
            czw = info["cz"] + fr["nz"] * lat
            sx = min(L * 0.50, 46.0 if huge else 26.0)
            add_oriented_box(scene, cxw, info["eave_y"] + 0.26, czw, sx, 0.56, 1.35, yaw,
                             "SkylightBandDE" if (k % 2 == 0) else "RoofDarkDE")
    # Loading docks + concrete ramps + rubber dock bumpers / dock levelers
    if docks > 0 and L >= 12.0:
        nd = max(1, min(docks, int(L / 18.0) if L >= 30.0 else 1))
        for k in range(nd):
            uc = L * (0.20 + 0.60 * (k + 0.5) / nd)
            dw = min(4.0, max(2.8, L * 0.07))
            y0 = g + 0.50
            y1 = min(info["eave_y"] - 0.4, y0 + 3.20)
            emit_face_quad(scene, fr, uc - dw * 0.5, uc + dw * 0.5, y0, y1, 0.05, "GarageDoorSteelDE", uv_scale=2.0)
            # Crisp dock header canopy strip + 2 dark rubber dock bumpers (selected halls)
            if dock_trim:
                emit_face_quad(scene, fr, uc - dw * 0.5 - 0.14, uc + dw * 0.5 + 0.14, y1 + 0.02, y1 + 0.24, 0.12,
                               "DarkMetalFrameDE", uv_scale=2.0)
                for sgn in (-1.0, 1.0):
                    pb = face_pt(fr, uc + sgn * (dw * 0.5 + 0.16), g + 1.05, 0.14)
                    add_oriented_box(scene, pb[0], pb[1], pb[2], 0.24, 0.46, 0.16, yaw, "DockBumperDE", uv_s=1.0, top=True)
            if ramp:
                # sloped apron/dock slab tight against door base (2 quads)
                pL0 = face_pt(fr, uc - dw * 0.5 - 0.2, y0 + 0.26, 0.05)
                pR0 = face_pt(fr, uc + dw * 0.5 + 0.2, y0 + 0.26, 0.05)
                pL1 = face_pt(fr, uc - dw * 0.5 - 0.2, g + 0.05, 0.95)
                pR1 = face_pt(fr, uc + dw * 0.5 + 0.2, g + 0.05, 0.95)
                emit_quad_facing(scene, [pL0, pR0, pR1, pL1], (fr["nx"], 1.0, fr["nz"]), "PlatformConcreteDE", uv_scale=2.0)
    # Ribbon window bands
    if bands and h >= 5.2 and L >= 16.0:
        for fi in (main_fi, (main_fi + 2) % len(frames)):
            fr2 = frames[fi]
            L2 = fr2["L"]
            if L2 < 16.0:
                continue
            nb = max(2, min(4, int(L2 / 18.0) + 1))
            y_b0 = g + max(3.8, h * 0.56)
            y_b1 = min(info["eave_y"] - 0.55, y_b0 + 1.0)
            if y_b1 - y_b0 < 0.6:
                continue
            for k in range(nb):
                a = L2 * (0.16 + 0.68 * k / nb) + 0.5
                b = L2 * (0.16 + 0.68 * (k + 1) / nb) - 0.5
                if b - a > 1.2:
                    emit_face_quad(scene, fr2, a, b, y_b0, y_b1, 0.095, "THA7WindowAtlasDE",
                                   uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
            emit_face_quad(scene, fr2, L2 * 0.15, L2 * 0.85, y_b1, y_b1 + 0.13, 0.11, "DarkMetalFrameDE", uv_scale=2.0)
    # Downpipes at corners
    if downpipes and L >= 14.0:
        p_d0 = face_pt(fr, 1.15, g, 0.13)
        add_world_cyl_safe(scene, p_d0[0], p_d0[2], g - 0.25, info["eave_y"] - 0.10, 0.065, "GalvSteelDE", segs=6, cap_top=False)
        p_d1 = face_pt(fr, L - 1.15, g, 0.13)
        add_world_cyl_safe(scene, p_d1[0], p_d1[2], g - 0.25, info["eave_y"] - 0.10, 0.065, "GalvSteelDE", segs=6, cap_top=False)
    if sign_spec and L >= 10.0:
        sign_mat = get_sign(scene, sign_spec[0], sign_spec[1], sign_spec[2])
        sw = min(L * 0.42, 6.2)
        sh = min(1.05, sw / 5.2)
        uc = L * 0.5
        sy = info["eave_y"] - sh - 0.35
        emit_face_quad(scene, fr, uc - sw * 0.5, uc + sw * 0.5, sy, sy + sh, 0.16, sign_mat,
                       uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        emit_face_quad(scene, fr, uc - sw * 0.5 - 0.15, uc + sw * 0.5 + 0.15, sy - 0.14, sy + sh + 0.14, 0.10, fascia, uv_scale=2.0)


SHOP_SIGNS = {
    # Cycle 5: OSM shops hosted in residential/commercial buildings (Bauhaus/Dehner lie outside sector)
    "way/222698465": ("RUND-HAIR-UM", (34, 62, 96), (248, 248, 244), "AwningRedDE"),
    "way/217882378": ("TONGTHAI MASSAGE", (92, 34, 84), (250, 240, 236), "AwningGreenDE"),
    "way/217787554": ("KIOSK", (24, 92, 52), (250, 248, 240), "AwningRedDE"),
}


def add_shop_facade_sign(scene, info, spec):
    """Cycle 5: ground-floor retail fascia sign + awning + shop window on small OSM shop buildings."""
    if not _mesh_room(scene, 90):
        return
    txt, bg, fg, awn_col = spec
    frames = info.get("frames") or []
    if not frames:
        return
    fr = max(frames, key=lambda f: f["L"])
    L = fr["L"]
    if L < 3.6:
        return
    sign_mat = get_sign(scene, txt, bg, fg)
    g = info["gmin"]
    y_p = g + info.get("plinth_h", 0.0)
    uc = L * 0.5
    sw = min(L * 0.62, 4.4)
    sh = 0.56
    sy = min(info["eave_y"] - sh - 0.25, y_p + 2.95)
    if sy < y_p + 2.0:
        return
    emit_face_quad(scene, fr, uc - sw * 0.5 - 0.12, uc + sw * 0.5 + 0.12, sy - 0.09, sy + sh + 0.09, 0.065, "FasciaDarkDE", uv_scale=2.0)
    emit_face_quad(scene, fr, uc - sw * 0.5, uc + sw * 0.5, sy, sy + sh, 0.11, sign_mat,
                   uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    add_shop_awning(scene, fr, info, frac=0.58, color=awn_col)
    y0 = y_p + 0.16
    y1 = min(sy - 0.10, y0 + 2.15)
    if y1 - y0 > 1.1 and L >= 4.2:
        hw_ = min(sw * 0.42, 1.75)
        emit_face_quad(scene, fr, uc - hw_, uc + hw_, y0, y1, 0.045, "THA7WindowAtlasDE",
                       uv_rect=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
        emit_face_quad(scene, fr, uc - hw_ - 0.08, uc + hw_ + 0.08, y0 - 0.07, y0, 0.07, "DarkMetalFrameDE", uv_scale=2.0)


HERO_IDS = {
    "way/160575472", "way/219765775", "way/160614510", "way/160615269", "way/160615270",
    "way/160616087", "way/1535269851", "way/217882363", "way/219905840", "way/263686435",
    "way/307775509", "way/377019568", "way/112851754", "way/362422405", "way/1527636443",
    "way/40845736", "way/40845737", "way/40845739", "way/40845742", "way/208543996",
    "way/208545235", "way/435999958",
}

M_HALLS = {
    "way/40845736": "M32", "way/40845737": "M25", "way/40845739": "M09",
    "way/40845742": "M02", "way/208543996": "M21", "way/208545235": "M26",
    "way/435999958": "M03",
}


def build_hero_building(scene, bld, corners, idx):
    bid = str(bld.get("id") or "")
    if bid == "way/160575472":
        return build_church(scene, bld, corners, idx, kind="ev")
    if bid == "way/219765775":
        return build_church(scene, bld, corners, idx, kind="pg")
    if bid == "way/217882363":
        info = emit_building(scene, bld, corners, idx, "retail", roof="flat",
                             wall_mat="plaster_grey_de", roof_mat="RoofMetalLightDE", plinth=True)
        add_retail_details(scene, info, bld, idx, brand="aldi")
        return info
    if bid == "way/219905840":
        info = emit_building(scene, bld, corners, idx, "retail", roof="flat",
                             wall_mat="plaster_cream_de", roof_mat="RoofMetalLightDE", plinth=True)
        add_retail_details(scene, info, bld, idx, brand="tegut")
        return info
    if bid in M_HALLS:
        nm = M_HALLS[bid]
        # Cycle 4: brighten M32 / M02 / M25 with light galvanized & blue-grey ribbed cladding + crisp signs
        if bid in ("way/40845736", "way/40845742"):
            wall_m = "plaster_cream_de" if bid.endswith("742") else "plaster_grey_de"
            clad_m = "CladGalvLightDE" if bid.endswith("736") else "CladBlueGreyDE"
            sign_bg = (24, 46, 72) if bid.endswith("742") else (44, 52, 62)
        elif bid == "way/40845737":
            wall_m, clad_m, sign_bg = "plaster_grey_de", "CladGalvLightDE", (36, 48, 64)
        else:
            wall_m, clad_m, sign_bg = "plaster_grey_de", "roof_metal_de", (56, 60, 66)
        info = emit_building(scene, bld, corners, idx, "hall", roof="flat",
                             wall_mat=wall_m, roof_mat="RoofMetalLightDE", plinth=True)
        add_hall_details(scene, info, bld, idx, sign_spec=(nm, sign_bg, (244, 246, 244)),
                         docks=2, bands=True, vents=2, ramp=True, clad_mat=clad_m, dock_trim=True)
        return info
    if bid == "way/1535269851":  # Einfeld-Sporthalle
        info = emit_building(scene, bld, corners, idx, "hall", roof="flat",
                             wall_mat="plaster_grey_de", roof_mat="RoofMetalLightDE", plinth=True)
        add_hall_details(scene, info, bld, idx, sign_spec=("EINFELD-SPORTHALLE", (24, 72, 110), (250, 250, 248)),
                         docks=2, bands=True, vents=2, ramp=True, clad_mat="CladGalvLightDE", dock_trim=True)
        return info
    if bid == "way/1527636443":  # Bickhardt Bau
        info = emit_building(scene, bld, corners, idx, "hall", roof="flat",
                             wall_mat="plaster_cream_de", roof_mat="RoofMetalLightDE", plinth=True)
        add_hall_details(scene, info, bld, idx, sign_spec=("BICKHARDT BAU", (40, 44, 50), (240, 196, 30)),
                         docks=2, bands=True, vents=1, ramp=True, clad_mat="CladBlueGreyDE", dock_trim=True)
        return info
    if bid == "way/160614510":  # Buergerhaus
        info = emit_building(scene, bld, corners, idx, "hero", roof="gable",
                             wall_mat="plaster_cream_de", roof_mat="roof_clay_de", plinth=True)
        add_hero_facade(scene, info, bld, idx, sign_spec=("BURGERHAUS", (34, 78, 56), (250, 248, 240)))
        return info
    if bid == "way/160615269":  # Mensa
        info = emit_building(scene, bld, corners, idx, "hero", roof="flat",
                             wall_mat="plaster_warm_de", roof_mat="RoofDarkDE", plinth=True)
        add_hero_facade(scene, info, bld, idx, sign_spec=("MENSA", (140, 34, 30), (252, 250, 246)), hvac=True)
        return info
    if bid == "way/160615270":  # Hort
        info = emit_building(scene, bld, corners, idx, "hero", roof="gable",
                             wall_mat="plaster_cream_de", roof_mat="roof_clay_de", plinth=True)
        add_hero_facade(scene, info, bld, idx, sign_spec=("HORT", (28, 98, 120), (250, 250, 246)))
        return info
    if bid == "way/160616087":  # Kita
        info = emit_building(scene, bld, corners, idx, "hero", roof="gable",
                             wall_mat="plaster_warm_de", roof_mat="roof_clay_de", plinth=True)
        add_hero_facade(scene, info, bld, idx, sign_spec=("KITA JUNGFERNKOPF", (206, 122, 30), (252, 250, 244)))
        return info
    if bid == "way/377019568":  # Pflegedienst Schommer
        info = emit_building(scene, bld, corners, idx, "hero", roof="gable",
                             wall_mat="plaster_cream_de", roof_mat="roof_clay_de", plinth=True)
        add_hero_facade(scene, info, bld, idx, sign_spec=("PFLEGEDIENST SCHOMMER", (36, 66, 118), (250, 250, 248)),
                        commercial=True, fascia="FasciaWhiteDE")
        if info["frames"]:
            add_shop_awning(scene, max(info["frames"], key=lambda f: f["L"]), info, frac=0.55, color="AwningGreenDE")
        return info
    if bid == "way/263686435":  # Husaren-Grill
        info = emit_building(scene, bld, corners, idx, "hero", roof="gable",
                             wall_mat="plaster_warm_de", roof_mat="roof_clay_de", plinth=True)
        add_hero_facade(scene, info, bld, idx, sign_spec=("HUSAREN GRILL", (120, 28, 22), (252, 226, 150)),
                        commercial=True, fascia="FasciaRedDE")
        if info["frames"]:
            add_shop_awning(scene, max(info["frames"], key=lambda f: f["L"]), info, frac=0.55, color="AwningRedDE")
        return info
    if bid == "way/307775509":  # Haus Nordend
        info = emit_building(scene, bld, corners, idx, "hero", roof="hip",
                             wall_mat="plaster_warm_de", roof_mat="roof_clay_de", plinth=True)
        add_hero_facade(scene, info, bld, idx)
        return info
    if bid in ("way/112851754", "way/362422405"):  # Rbf Krf / Aufsicht Nord
        info = emit_building(scene, bld, corners, idx, "hero", roof="gable",
                             wall_mat="plaster_cream_de" if bid.endswith("405") else "plaster_grey_de",
                             roof_mat="roof_clay_de" if bid.endswith("405") else "roof_slate_de", plinth=True)
        add_hero_facade(scene, info, bld, idx)
        return info
    return None


# ---------------------------------------------------------------------------
# Street furniture / signs / curbs / crosswalks / hedges
# ---------------------------------------------------------------------------

def _clear_spot(scene, pos_xz, clear_r=1.5, max_relief=0.35):
    wx, wz = pos_xz
    fsb = scene.fsb

    def is_clear(x, z):
        if scene.is_asphalt(x, z):
            return False
        for r in (clear_r * 0.5, clear_r):
            for k in range(8):
                a = k * math.pi / 4.0
                if scene.is_asphalt(x + r * math.cos(a), z + r * math.sin(a)):
                    return False
        if max_relief is not None and max_relief > 0:
            ys = [float(fsb.hgt_at(x, z))]
            rr = min(1.6, clear_r)
            for k in range(8):
                a = k * math.pi / 4.0
                ys.append(float(fsb.hgt_at(x + rr * math.cos(a), z + rr * math.sin(a))))
            if (max(ys) - min(ys)) > max_relief:
                return False
        return True

    if is_clear(wx, wz):
        return (wx, wz)
    for r in (1.2, 2.0, 3.0, 4.2, 5.5, 7.0):
        for k in range(12):
            a = k * math.pi / 6.0
            nx, nz = wx + r * math.cos(a), wz + r * math.sin(a)
            if is_clear(nx, nz):
                return (nx, nz)
    return None


def _grounded_base_y(scene, spot, foot_r=1.0, embed=0.10):
    fsb = scene.fsb
    wx, wz = spot
    ys = [float(fsb.hgt_at(wx, wz))]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(float(fsb.hgt_at(wx + foot_r * math.cos(a), wz + foot_r * math.sin(a))))
    return float(min(ys)) - embed


def add_prop_off_asphalt(scene, fn, pos_xz, clear_r=1.5, max_relief=0.35, foot_r=0.9, embed=0.10, **kwargs):
    if not _mesh_room(scene, 320):
        return None
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=max_relief)
    if spot is None:
        return None
    import inspect
    try:
        sig = inspect.signature(fn)
        if "base_y" in sig.parameters and "base_y" not in kwargs:
            kwargs["base_y"] = _grounded_base_y(scene, spot, foot_r=foot_r, embed=embed)
    except Exception:
        pass
    try:
        if getattr(fn, "__self__", None) is not None:
            return fn(spot, **kwargs)
        return fn(scene, spot, **kwargs)
    except Exception as exc:
        print("prop warn:", exc)
        return None


def add_upgraded_shelter(scene, pos_xz, yaw_deg, bays=2, stop_name="JUNGFERNKOPF",
                         route_text="10  12  15  RT4", height_extra=0.42, top_y_abs=None):
    """Cycle 4 upgraded German glass shelter: glazed fascia header, tall glass back+windscreen,
    departure display board, stainless canopy fascia, timber bench & buried structural posts."""
    if not _mesh_room(scene, 340):
        return False
    spot = _clear_spot(scene, pos_xz, clear_r=1.55, max_relief=0.45)
    if spot is None:
        return False
    px, pz = spot
    L = bays * 2.65
    D = 1.68
    H = 2.62 + height_extra
    rad = math.radians(float(yaw_deg))
    cs, sn = math.cos(rad), math.sin(rad)

    def W(lx, ly, lz, y0):
        # world coords matching mapkit props._xform_point convention
        return (px + lx * cs - ly * sn, y0 + lz, pz - (lx * sn + ly * cs))

    # Sample local ground over full footprint for safe buried base
    gs = []
    for lx in (-L * 0.5 - 0.2, 0.0, L * 0.5 + 0.2):
        for ly in (-D * 0.5 - 0.15, 0.0, D * 0.5 + 0.15):
            w = W(lx, ly, 0.0, 0.0)
            gs.append(float(scene.fsb.surface_y(w[0], w[2], mode="max_ground")))
    gmin = min(gs)
    if top_y_abs is not None:
        # seat on elevated S-Bahn platform deck
        y_base = float(top_y_abs) - 0.04
    else:
        y_base = gmin + 0.02
    y_bot = (gmin - 0.65) if top_y_abs is None else (float(top_y_abs) - 0.55)

    hx = L * 0.5 - 0.12
    hy = D * 0.5 - 0.10

    # Local axis helper for oriented boxes: use add_world_box for thin panels in world axis or emit_quad_facing
    ux_w = (px + hx * cs - pz * 0 - px, 0.0, pz - hx * sn - pz)  # unit along local +X in world XZ
    ux_x, ux_z = cs, -sn            # local +X world dir
    uy_x, uy_z = -sn, -cs           # local +Y world dir
    yaw_world = math.atan2(ux_z, ux_x)  # world XZ angle of local +X
    yaw_rad_w = math.atan2(-ux_z, ux_x)  # add_oriented_box uses X=(cos, sin) in world XZ
    # Note: add_oriented_box local X -> world (cos(yaw), sin(yaw)) in XZ
    box_yaw = math.atan2(ux_z, ux_x)

    def P(lx, ly, y):
        return W(lx, ly, 0.0, y)

    # 1) Buried concrete plinth pad under shelter (no levitation; sits flush below deck)
    pad_y = y_base
    add_oriented_box(scene, px, pad_y - 0.28, pz, 2.0 * hx + 0.56, 0.66, 2.0 * hy + 0.44, box_yaw,
                     "PlatformConcreteDE", uv_s=2.0, top=True, bottom=False)

    # 2) Steel corner/mid columns buried into ground
    post_xs = [-hx, hx] if bays == 1 else ([-hx, 0.0, hx] if bays == 2 else [-hx, -hx * 0.33, hx * 0.33, hx])
    for lx in post_xs:
        for ly in (-hy, hy):
            q0 = P(lx - 0.04, ly - 0.04, y_bot)
            # 4-sided slim steel post (use oriented box)
            w0 = P(lx, ly, 0.5 * (y_bot + y_base + H))
            add_oriented_box(scene, w0[0], w0[1], w0[2], 0.085, (y_base + H) - y_bot, 0.085, box_yaw, "GalvSteelDE", uv_s=1.0, top=True)

    # 3) Cantilevered canopy roof slab + thick glazed fascia header band (4 sides)
    y_r = y_base + H
    rxo, ryo = hx + 0.26, hy + 0.28
    rA = P(-rxo, ryo, y_r + 0.14)
    rB = P(rxo, ryo, y_r + 0.14)
    rC = P(rxo, -ryo, y_r + 0.06)
    rD = P(-rxo, -ryo, y_r + 0.06)
    emit_quad_facing(scene, [rD, rC, rB, rA], (0.0, 1.0, 0.0), "RoofMetalLightDE", uv_scale=2.0)
    rDb = P(-rxo, ryo, y_r + 0.07)
    rCb = P(rxo, ryo, y_r + 0.07)
    rBb = P(rxo, -ryo, y_r - 0.01)
    rAb = P(-rxo, -ryo, y_r - 0.01)
    emit_quad_facing(scene, [rAb, rBb, rCb, rDb], (0.0, -1.0, 0.0), "ShelterFasciaDE", uv_scale=2.0)
    fh = 0.30
    # Front & back fascia bands along local X (flush under roof edge)
    for ly, sgn, y_top in ((ryo, 1.0, y_r + 0.14), (-ryo, -1.0, y_r + 0.06)):
        ny_world = (uy_x * sgn, 0.0, uy_z * sgn)
        p0 = P(-rxo, ly, y_r - fh)
        p1 = P(rxo, ly, y_r - fh)
        p2 = P(rxo, ly, y_top)
        p3 = P(-rxo, ly, y_top)
        emit_quad_facing(scene, [p0, p1, p2, p3], ny_world, "ShelterFasciaDE", uv_scale=2.0)
    # End fascia bands along local Y
    for lx, sgn in ((rxo, 1.0), (-rxo, -1.0)):
        nx_world = (ux_x * sgn, 0.0, ux_z * sgn)
        p0 = P(lx, -ryo, y_r - fh)
        p1 = P(lx, ryo, y_r - fh)
        p2 = P(lx, ryo, y_r + 0.14)
        p3 = P(lx, -ryo, y_r + 0.06)
        emit_quad_facing(scene, [p0, p1, p2, p3], nx_world, "ShelterFasciaDE", uv_scale=2.0)

    # 4) Tall glazed back wall (local +Y side) with glass panes + mullions + bottom rail
    #    BusShelterGlassDE is double-sided translucent BLEND, so emit each pane once.
    y_g0 = y_base + 0.34
    y_g1 = y_r + 0.02  # glazed windscreen extends up into fascia header
    n_panes = bays * 2
    pw = (2.0 * hx - 0.08) / n_panes
    for k in range(n_panes):
        a = -hx + 0.04 + k * pw
        b = a + pw
        g0 = P(a, hy, y_g0)
        g1 = P(b, hy, y_g0)
        g2 = P(b, hy, y_g1)
        g3 = P(a, hy, y_g1)
        emit_quad_facing(scene, [g0, g1, g2, g3], (uy_x, 0.0, uy_z), "BusShelterGlassDE", uv_scale=1.0)
    # Bottom & mid horizontal rails along back
    wb0 = P(0.0, hy, y_g0 + 0.03)
    add_oriented_box(scene, wb0[0], wb0[1], wb0[2], 2.0 * hx, 0.07, 0.055, box_yaw, "ShelterFasciaDE", uv_s=1.5)
    wt0 = P(0.0, hy, y_g0 + 1.05)
    add_oriented_box(scene, wt0[0], wt0[1], wt0[2], 2.0 * hx, 0.045, 0.045, box_yaw, "GalvSteelDE", uv_s=1.5)

    # 5) Glazed windbreak end panels at -X and +X ends (upper half only on entry side)
    for lx, sgn in ((-hx, -1.0), (hx, 1.0)):
        g0 = P(lx, -hy + 0.05, y_g0)
        g1 = P(lx, hy - 0.05, y_g0)
        g2 = P(lx, hy - 0.05, y_g1)
        g3 = P(lx, -hy + 0.05, y_g1)
        emit_quad_facing(scene, [g0, g1, g2, g3], (ux_x * sgn, 0.0, ux_z * sgn), "BusShelterGlassDE", uv_scale=1.0)

    # 6) Timber slat bench inside along back wall
    bench_y = y_base + 0.46
    bench_m = P(0.0, hy - 0.36, bench_y)
    add_oriented_box(scene, bench_m[0], bench_m[1], bench_m[2], 2.0 * hx - 0.55, 0.07, 0.42, box_yaw, "WoodDoorDE", uv_s=1.0, bottom=True)
    for bx in (-hx + 0.7, hx - 0.7):
        leg = P(bx, hy - 0.36, 0.5 * (y_base + bench_y - 0.1))
        add_oriented_box(scene, leg[0], leg[1], leg[2], 0.08, max(0.2, bench_y - 0.10 - y_base), 0.34, box_yaw, "GalvSteelDE", uv_s=1.0)

    # 7) Stop-name illuminated glazed fascia sign on top FRONT header (facing road / -Y)
    sign_name = get_sign(scene, stop_name, (16, 46, 86), (246, 248, 242))
    sw = min(2.0 * hx * 0.72, 3.9)
    sh = 0.24
    y_sign_bot = y_r - fh + 0.03
    f0 = P(-sw * 0.5, -ryo - 0.03, y_sign_bot)
    f1 = P(sw * 0.5, -ryo - 0.03, y_sign_bot)
    f2 = P(sw * 0.5, -ryo - 0.03, y_sign_bot + sh)
    f3 = P(-sw * 0.5, -ryo - 0.03, y_sign_bot + sh)
    emit_quad_facing(scene, [f0, f1, f2, f3], (-uy_x, 0.0, -uy_z), sign_name,
                     uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # Illuminated schedule / route departure board mounted on back wall (facing open front -Y)
    sign_route = get_sign(scene, route_text, (10, 16, 24), (244, 198, 48))
    dbw = min(1.42, 1.55 * hx)
    dbh = 0.31
    y_db0 = y_base + 1.74
    for ly_b, w_sc, h_sc, mat_b in ((hy - 0.06, dbw + 0.10, dbh + 0.08, "DockBoardDE"),
                                    (hy - 0.09, dbw, dbh, sign_route)):
        if mat_b == sign_route:
            b0 = P(-dbw * 0.5, ly_b, y_db0)
            b1 = P(dbw * 0.5, ly_b, y_db0)
            b2 = P(dbw * 0.5, ly_b, y_db0 + dbh)
            b3 = P(-dbw * 0.5, ly_b, y_db0 + dbh)
            emit_quad_facing(scene, [b0, b1, b2, b3], (-uy_x, 0.0, -uy_z), mat_b,
                             uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        else:
            b0 = P(-w_sc * 0.5, ly_b, y_db0 - 0.04)
            b1 = P(w_sc * 0.5, ly_b, y_db0 - 0.04)
            b2 = P(w_sc * 0.5, ly_b, y_db0 + dbh + 0.04)
            b3 = P(-w_sc * 0.5, ly_b, y_db0 + dbh + 0.04)
            emit_quad_facing(scene, [b0, b1, b2, b3], (-uy_x, 0.0, -uy_z), mat_b, uv_scale=1.0)
    # 8) Framed info lightbox on opposite end (+X)
    lx0 = hx + 0.06
    lb0 = P(lx0, -hy + 0.25, y_base + 0.85)
    lb1 = P(lx0, -hy + 0.25, y_base + 1.82)
    lb2 = P(lx0, -hy + 1.25, y_base + 1.82)
    lb3 = P(lx0, -hy + 1.25, y_base + 0.85)
    emit_quad_facing(scene, [lb0, lb3, lb2, lb1], (ux_x, 0.0, ux_z), "GalvSteelDE", uv_scale=1.5)
    lb0i = P(lx0 + 0.015, -hy + 0.33, y_base + 0.94)
    lb1i = P(lx0 + 0.015, -hy + 0.33, y_base + 1.73)
    lb2i = P(lx0 + 0.015, -hy + 1.17, y_base + 1.73)
    lb3i = P(lx0 + 0.015, -hy + 1.17, y_base + 0.94)
    emit_quad_facing(scene, [lb0i, lb3i, lb2i, lb1i], (ux_x, 0.0, ux_z), "DockBoardDE", uv_scale=1.5)

    # Register collision box & telemetry (non-car prop anchor)
    try:
        scene.register_collision_box(f"{scene.name}_shelter_{int(round(px))}", "bus_shelter", px, pz, L, D, yaw_deg, gmin, H)
    except Exception:
        pass
    scene.prop_anchors.append({
        "kind": "bus_shelter", "pos_xz": (round(px, 2), round(pz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(y_base, 3),
        "bottom_y": round(y_bot, 3), "embed_m": 0.65,
    })
    return True


def add_shelter_safe(scene, pos_xz, yaw=0.0, bays=2):
    if not _mesh_room(scene, 1500):
        return None
    spot = _clear_spot(scene, pos_xz, clear_r=1.8, max_relief=0.35)
    if spot is None:
        return None
    try:
        return scene.add_bus_shelter(spot, yaw=yaw, bays=bays, style="de_glass_dark")
    except Exception as exc:
        print("shelter warn:", exc)
        return None


def add_stvo_sign_clean(scene, pos_xz, yaw=0.0, code="Z205", height=2.2, clear_r=1.2):
    if code not in _STVO_ATLAS_UV:
        code = "Z274-30"
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=0.6)
    if spot is None:
        return None
    wx, wz = spot
    fsb = scene.fsb
    gmin = float(min([float(fsb.hgt_at(wx, wz))] + [
        float(fsb.hgt_at(wx + 0.45 * math.cos(k * math.pi / 4.0), wz + 0.45 * math.sin(k * math.pi / 4.0)))
        for k in range(8)]))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    u0, v0, u1, v1 = _STVO_ATLAS_UV[code]
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw, hh = pw * 0.5, ph * 0.5
    d_f, d_b = 0.026, 0.010

    def pquad(d_off):
        return [
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz + hh),
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz + hh),
        ]

    def orient_quad(pq, face_out):
        e1 = (pq[1][0] - pq[0][0], pq[1][1] - pq[0][1], pq[1][2] - pq[0][2])
        e2 = (pq[3][0] - pq[0][0], pq[3][1] - pq[0][1], pq[3][2] - pq[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        val = nx * fx * face_out + ny * fy * face_out
        if val >= 0.0:
            return [pq[0], pq[1], pq[2], pq[3]], False
        return [pq[1], pq[0], pq[3], pq[2]], True

    fpts, ff = orient_quad(pquad(d_f), 1.0)
    uvs_f = [(u1, v0), (u0, v0), (u0, v1), (u1, v1)] if ff else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in fpts], "StvoSignsAtlasDE", uvs=uvs_f, smooth=False)
    bpts, bf = orient_quad(pquad(d_b), -1.0)
    uvs_b = [(1, 0), (0, 0), (0, 1), (1, 1)] if bf else [(0, 0), (1, 0), (1, 1), (0, 1)]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in bpts], "SignBackDE", uvs=uvs_b, smooth=False)
    scene.mesh.add_box_world((lx - 0.055, ly - 0.055, plate_cz - 0.05),
                             (lx + 0.055, ly + 0.055, plate_cz + 0.05), "GalvSteelDE")
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


def add_short_hedge(scene, seg, height=1.1, width=0.78, seed=42, clear_m=1.35, max_len=10.0, blockers=None):
    if not _mesh_room(scene, 660):
        return False
    x0, z0 = seg[0]
    x1, z1 = seg[-1]
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.5:
        return False
    if L > max_len:
        x1 = x0 + (x1 - x0) * (max_len / L)
        z1 = z0 + (z1 - z0) * (max_len / L)
        L = max_len
    n = max(4, int(math.ceil(L / 0.8)))
    run = []
    runs = []
    for i in range(n + 1):
        t = i / float(n)
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        ok = not scene.is_asphalt(x, z)
        if ok and blockers:
            for cx, cz, br in blockers:
                if math.hypot(x - cx, z - cz) < max(2.2, br - 1.2):
                    ok = False
                    break
        if ok:
            for rr in (clear_m * 0.5, clear_m):
                for k in range(8):
                    a = k * math.pi / 4.0
                    if scene.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                        ok = False
                        break
                if not ok:
                    break
        if ok:
            run.append((x, z))
        else:
            if len(run) >= 3:
                runs.append(run)
            run = []
    if len(run) >= 3:
        runs.append(run)
    for ri, rr in enumerate(runs):
        a, b = rr[0], rr[-1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 2.5:
            continue
        if d > max_len:
            b = (a[0] + (b[0] - a[0]) * (max_len / d), a[1] + (b[1] - a[1]) * (max_len / d))
        try:
            scene.add_hedge([a, b], height=height, width=width, style=("wild_shrub_slope" if height > 1.3 else "privet_trimmed"), seed=int(seed) + ri)
            return True
        except Exception as exc:
            print("hedge warn:", exc)
    return False


def add_verified_curb(scene, pts, check_radii=(1.0, 1.8)):
    dense = []
    for i in range(1, len(pts)):
        x0, z0 = pts[i - 1]
        x1, z1 = pts[i]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L)))
        for k in range(n + 1):
            t = k / float(n)
            x = x0 + (x1 - x0) * t
            z = z0 + (z1 - z0) * t
            if scene.is_asphalt(x, z):
                return False
            for rr in check_radii:
                for a_i in range(8):
                    a = a_i * math.pi / 4.0
                    if scene.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                        return False
            dense.append((x, z, float(scene.fsb.hgt_at(x, z))))
    if len(dense) < 7:
        return False
    ys = [d[2] for d in dense]
    max_step = max(abs(ys[i + 1] - ys[i]) for i in range(len(ys) - 1))
    max_curv = max(abs((ys[i + 1] - ys[i]) - (ys[i] - ys[i - 1])) for i in range(1, len(ys) - 2))
    if max_step > 0.024 or max_curv > 0.035:
        return False
    try:
        scene.add_curb_ribbon(pts, curb_h=0.12, width=0.34, gutter_w=0.0,
                              skirt_depth=0.25, style="granite_de", guard_asphalt=False)
        return True
    except Exception as exc:
        print("curb warn:", exc)
        return False


def add_crosswalk_safe(scene, gt_fsb, wx, wz, width=2.8):
    best = None
    for rd in gt_fsb.get("roads", []):
        pts = rd.get("pts") or []
        rw = float(rd.get("width_m") or 6.0)
        if rw < 4.2:
            continue
        for i in range(len(pts) - 1):
            ax, az = float(pts[i][0]), float(pts[i][2])
            bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
            dx, dz = bx - ax, bz - az
            l2 = dx * dx + dz * dz
            if l2 < 1e-6:
                continue
            t = max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / l2))
            px, pz = ax + dx * t, az + dz * t
            d = math.hypot(px - wx, pz - wz)
            if best is None or d < best[0]:
                L = math.sqrt(l2)
                best = (d, px, pz, dx / L, dz / L, rw)
    if best is None or best[0] > 30.0:
        return False
    d, px, pz, ux, uz, rw = best
    nx, nz = -uz, ux
    # ensure center is asphalt; nudge along normal if crossing node slightly off carriageway
    best_c = None
    if scene.is_asphalt(px, pz):
        best_c = 0.0
    else:
        for k in range(1, 21):
            off = 0.1 * k
            for sgn in (1.0, -1.0):
                if scene.is_asphalt(px + nx * sgn * off, pz + nz * sgn * off):
                    best_c = sgn * off
                    break
            if best_c is not None:
                break
    if best_c is None:
        return False
    px, pz = px + nx * best_c, pz + nz * best_c

    def walk(sign):
        dd = 0.0
        last = 0.0
        gap = 0.0
        while dd <= 20.0:
            dd += 0.1
            if scene.is_asphalt(px + nx * sign * dd, pz + nz * sign * dd):
                last = dd
                gap = 0.0
            else:
                gap += 0.1
                if gap >= 0.35:
                    break
        return last

    l_ext = walk(1.0)
    r_ext = walk(-1.0)
    span = l_ext + r_ext
    if span < 2.6:
        return False
    mid = 0.5 * (l_ext - r_ext)
    cx_ = px + nx * mid
    cz_ = pz + nz * mid
    half = min(span * 0.5 - 0.12, max(1.8, rw * 0.34))
    hw_v = width * 0.5 + 0.15  # strict margin around all zebra bar corners
    for shrink in (0.0, 0.15, 0.30, 0.45, 0.60, 0.75):
        hh = half - shrink
        if hh < 1.40:
            break
        nu = max(2, 2 * int(math.ceil(hh / 0.5)))
        ok = True
        ys = []
        gaps = []
        for iu in range(nu + 1):
            uu = -hh + 2.0 * hh * iu / nu
            for sv in (-hw_v, 0.0, hw_v):
                qx = cx_ + nx * uu + ux * sv
                qz = cz_ + nz * uu + uz * sv
                if not scene.is_asphalt(qx, qz):
                    ok = False
                    break
                ry = float(scene.fsb.surface_y(qx, qz, mode="road"))
                gy = float(scene.fsb.surface_y(qx, qz, mode="max_ground"))
                ys.append(ry)
                gaps.append(ry + 0.012 - gy)
            if not ok:
                break
        if not ok:
            continue
        # Reject steep cross-fall / embankment where road decks sit far above terrain
        # (avoids RM_WhiteStripeDE levitation or tilt mismatch)
        if max(ys) - min(ys) > 0.045:
            continue
        # Cycle 5: exact audit-style terrain clearance at every stripe corner/mid/centre
        if max(gaps) > 0.030:
            continue
        p0 = (cx_ - nx * hh, cz_ - nz * hh)
        p1 = (cx_ + nx * hh, cz_ + nz * hh)
        try:
            scene.add_crosswalk(p0, p1, width=width, style="zebra")
            return True
        except Exception as exc:
            print("crosswalk warn:", exc)
            return False
    return False


def add_catenary_wire_path(scene, pts_xz, height=6.0):
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        y0 = float(scene.fsb.surface_y(x0, z0, mode="max_ground")) + height
        y1 = float(scene.fsb.surface_y(x1, z1, mode="max_ground")) + height
        dx, dz = x1 - x0, z1 - z0
        dl = math.hypot(dx, dz)
        if dl < 0.6:
            continue
        w = 0.035
        nx, nz = -dz / dl * w, dx / dl * w
        pts = [(x0 - nx, y0, z0 - nz), (x0 + nx, y0, z0 + nz),
               (x1 + nx, y1, z1 + nz), (x1 - nx, y1, z1 - nz)]
        emit_quad_facing(scene, pts, (0.0, 1.0, 0.0), "WireDarkDE")


def add_world_cyl_safe(scene, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    lx, ly, lz = scene.to_local(wx, y0, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + (y1 - y0), radius, mat, segs=segs, cap_top=cap_top)


def add_catenary_mast(scene, pos_xz, arm_yaw_deg=0.0, height=8.8, arm_len=3.8):
    spot = _clear_spot(scene, pos_xz, clear_r=1.1, max_relief=0.45)
    if spot is None:
        return None
    px, pz = spot
    gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
    add_world_cyl_safe(scene, px, pz, gy - 0.45, gy + height, 0.13, "DarkMetalFrameDE", segs=6)
    yaw = math.radians(arm_yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    ax = px + 1.8 * c
    az = pz + 1.8 * s
    add_oriented_box(scene, ax, gy + height - 0.62, az, arm_len, 0.10, 0.10, yaw, "DarkMetalFrameDE")
    add_oriented_box(scene, px + 0.85 * c, gy + height - 0.12, pz + 0.85 * s, 2.0, 0.06, 0.06, yaw + 0.42, "DarkMetalFrameDE")
    return (px + arm_len * 0.82 * c, gy + height - 0.76, pz + arm_len * 0.82 * s)


def add_platform(scene, corners, top_off=0.22):
    pts = ensure_ccw_phys(corners)
    if len(pts) != 4:
        return 0
    L01 = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    L12 = math.hypot(pts[2][0] - pts[1][0], pts[2][1] - pts[1][1])
    if L12 > L01:
        pts = [pts[1], pts[2], pts[3], pts[0]]
        L01 = L12
    a, b, d = pts[0], pts[1], pts[3]
    ux, uz = (b[0] - a[0]) / L01, (b[1] - a[1]) / L01
    wL = math.hypot(d[0] - a[0], d[1] - a[1])
    wx_dir, wz_dir = (d[0] - a[0]) / max(wL, 1e-6), (d[1] - a[1]) / max(wL, 1e-6)
    half_w = max(1.05, wL * 0.5 - 0.32)
    seg_len = 11.0
    nseg = max(1, int(round(L01 / seg_len)))
    placed = 0
    for si in range(nseg):
        smin = (si / float(nseg)) * L01 + 0.2
        smax = ((si + 1) / float(nseg)) * L01 - 0.2
        if smax - smin < 2.0:
            continue
        sm = 0.5 * (smin + smax)
        mx = a[0] + ux * sm
        mz = a[1] + uz * sm
        sl = smax - smin
        ok = True
        for su in (-0.5, 0.0, 0.5):
            for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                if not _pt_asph_clear(scene, mx + ux * su * sl + wx_dir * sv * half_w,
                                      mz + uz * su * sl + wz_dir * sv * half_w, 0.35):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        gys = []
        for su in (-0.5, 0.0, 0.5):
            for sv in (-1.0, 0.0, 1.0):
                px = mx + ux * su * sl + wx_dir * sv * half_w
                pz = mz + uz * su * sl + wz_dir * sv * half_w
                gys.append(float(scene.fsb.surface_y(px, pz, mode="max_ground")))
        gt = max(gys) + top_off
        gb = min(gys) - 0.55
        yaw = math.atan2(uz, ux)
        add_oriented_box(scene, mx, 0.5 * (gb + gt), mz, sl, gt - gb, 2.0 * half_w, yaw, "PlatformConcreteDE")
        for sgn in (-1.0, 1.0):
            ex = mx + wx_dir * sgn * (half_w - 0.12)
            ez = mz + wz_dir * sgn * (half_w - 0.12)
            add_oriented_box(scene, ex, gt + 0.035, ez, sl, 0.09, 0.30, yaw, "PlatformEdgeDE")
            tx = mx + wx_dir * sgn * (half_w - 0.62)
            tz = mz + wz_dir * sgn * (half_w - 0.62)
            add_oriented_box(scene, tx, gt + 0.015, tz, sl - 0.2, 0.03, 0.34, yaw, "TactileYellowDE")
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Building / obstacle spatial helpers (used by streetscape + trees)
# ---------------------------------------------------------------------------

def _poly_point_in(x, z, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / ((z1 - z0) or 1e-9) + x0):
            inside = not inside
    return inside


def _register_building_polys(scene, infos):
    polys = []
    for info in infos:
        cs = info.get("corners") or []
        if len(cs) < 3:
            continue
        xs = [p[0] for p in cs]
        zs = [p[1] for p in cs]
        polys.append((cs, min(xs), max(xs), min(zs), max(zs)))
    cell = 16.0
    grid = {}
    for pi, (cs, mnx, mxx, mnz, mxz) in enumerate(polys):
        ix0 = int(math.floor(mnx / cell))
        ix1 = int(math.floor(mxx / cell))
        iz0 = int(math.floor(mnz / cell))
        iz1 = int(math.floor(mxz / cell))
        for ix in range(ix0, ix1 + 1):
            for iz in range(iz0, iz1 + 1):
                grid.setdefault((ix, iz), []).append(pi)
    scene._ks_bldg_cell = cell
    scene._ks_bldg_polys = [p[0] for p in polys]
    scene._ks_bldg_boxes = [(p[1], p[2], p[3], p[4]) for p in polys]
    scene._ks_bldg_grid = grid
    scene._ks_bldg_infos = infos


def _pt_in_building(scene, x, z, pad=0.4):
    grid = getattr(scene, "_ks_bldg_grid", None)
    if not grid:
        return False
    cell = scene._ks_bldg_cell
    ix = int(math.floor(x / cell))
    iz = int(math.floor(z / cell))
    cand = grid.get((ix, iz))
    if not cand:
        return False
    boxes = scene._ks_bldg_boxes
    offs = ((0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad))
    for pi in cand:
        mnx, mxx, mnz, mxz = boxes[pi]
        if not (mnx - pad <= x <= mxx + pad and mnz - pad <= z <= mxz + pad):
            continue
        poly = scene._ks_bldg_polys[pi]
        for ox, oz in offs:
            if _poly_point_in(x + ox, z + oz, poly):
                return True
    return False


def _bldg_mid_near(scene, x, z, r=3.2):
    grid = getattr(scene, "_ks_bldg_grid", None)
    if not grid:
        return False
    cell = scene._ks_bldg_cell
    ix = int(math.floor(x / cell))
    iz = int(math.floor(z / cell))
    infos = getattr(scene, "_ks_bldg_infos", [])
    seen = set()
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for pi in grid.get((ix + dx, iz + dz), ()):
                if pi in seen:
                    continue
                seen.add(pi)
                info = infos[pi]
                if math.hypot(info["cx"] - x, info["cz"] - z) < r + info.get("r_eff", 2.0):
                    return True
    return False


# ---------------------------------------------------------------------------
# Cycle 3: True 12 cm beveled granite Hochbordstein + cobble gutter + 2.2-2.45 m sidewalks
# ---------------------------------------------------------------------------

def _resample_road_pts(pts, step=2.0):
    p = [(float(q[0]), float(q[1]), float(q[2])) for q in pts]
    if len(p) < 2:
        return []
    out = []
    for i in range(len(p) - 1):
        ax, ay, az = p[i]
        bx, by, bz = p[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-6:
            continue
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = k / float(n)
            out.append((ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t))
    out.append(p[-1])
    res = [out[0]]
    for q in out[1:]:
        if math.hypot(q[0] - res[-1][0], q[2] - res[-1][2]) >= 0.35:
            res.append(q)
    return res


def _emit_raised_sidewalk_run(scene, run, width=2.35, gutter_w=0.24, curb_w=0.16, curb_h=0.12):
    """Emit a true 12 cm vertical beveled granite Hochbordstein curb + cobble gutter + paver sidewalk.
    run: [(ex, ez, ux, uz, y_road)] along sharp outer asphalt edge, outward normal (ux,uz).
    Densified to <=1.0 m with Gaussian longitudinal smoothing to guarantee curb_wavy == 0."""
    n = len(run)
    if n < 4:
        return 0
    xs = [s[0] for s in run]
    zs = [s[1] for s in run]
    if max(max(xs) - min(xs), max(zs) - min(zs)) < 5.6:
        return 0
    # Cycle 6: true arc-length station resampling (~2.85 m) -> fewer stations per metre, more curb runs per budget
    STEP_ST = 2.85
    cum = [0.0]
    for i in range(n - 1):
        cum.append(cum[-1] + math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]))
    total_len = cum[-1]
    if total_len < 5.6:
        return 0
    n_st = max(4, int(round(total_len / STEP_ST)) + 1)
    dense = []
    seg_i = 0
    for k in range(n_st):
        d_target = total_len * k / float(n_st - 1)
        while seg_i < n - 2 and cum[seg_i + 1] < d_target:
            seg_i += 1
        segL = cum[seg_i + 1] - cum[seg_i]
        t = 0.0 if segL < 1e-6 else (d_target - cum[seg_i]) / segL
        t = max(0.0, min(1.0, t))
        a, b = run[seg_i], run[seg_i + 1]
        dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t,
                      a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t,
                      a[4] + (b[4] - a[4]) * t))
    m = len(dense)
    if m < 4:
        return 0
    # Smooth longitudinal road edge elevation
    yarr = np.array([d[4] for d in dense], dtype=np.float64)
    sig = 6.0
    kk = max(2, int(sig * 1.6))
    ww = np.exp(-0.5 * (np.arange(-kk, kk + 1) / sig) ** 2)
    ww /= ww.sum()
    ys_r = np.convolve(np.pad(yarr, (kk, kk), mode="edge"), ww, mode="valid")
    seg_len = max(1.0, math.hypot(dense[-1][0] - dense[0][0], dense[-1][1] - dense[0][1]) / max(1, m - 1))
    max_step = float(np.max(np.abs(np.diff(ys_r)))) if m > 1 else 0.0
    if max_step > 0.11 * seg_len:
        return 0  # overly steep slope -> skip instead of breaking profile
    d_gut = gutter_w                 # cobble gutter flush on road side [0 .. d_gut]
    d_curb = gutter_w + curb_w       # granite curb top [d_gut .. d_curb]
    pav_in = d_curb
    d_pav = d_curb + width           # outer paver edge (total outward width)
    y_c_off = 0.036
    rows = []
    for i, (ex, ez, ux, uz, _) in enumerate(dense):
        yr = float(ys_r[i])
        yt = yr + curb_h + 0.012
        omx, omz = ex + ux * (d_pav - 0.08), ez + uz * (d_pav - 0.08)
        mmx, mmz = ex + ux * (pav_in + 0.5 * width), ez + uz * (pav_in + 0.5 * width)
        go = float(scene.fsb.surface_y(omx, omz, mode="max_ground"))
        gm = float(scene.fsb.surface_y(mmx, mmz, mode="max_ground"))
        # Cycle 7: outer paver edge meets terrain flush (+8 mm) -> no buried outer skirt quad needed
        gp = min(max(go, gm) + 0.008, yt + 0.004)
        rows.append((ex, ez, ux, uz, yr, yt, gp))
    yts = np.array([r[5] for r in rows], dtype=np.float64)
    if float(np.max(np.abs(np.diff(yts)))) > 0.115 * seg_len:
        return 0
    mesh = scene.mesh
    bev = 0.028
    skirt = 0.26
    for i in range(m - 1):
        x0, z0, ux0, uz0, yr0, yt0, gp0 = rows[i]
        x1, z1, ux1, uz1, yr1, yt1, gp1 = rows[i + 1]

        def P(x, z, ux, uz, d, y):
            return (x + ux * d, y, z + uz * d)

        # 1) Cobble gutter strip (flush +0.016 above road) [0 .. d_gut]
        emit_quad_facing(scene, [
            P(x0, z0, ux0, uz0, 0.02, yr0 + 0.016),
            P(x0, z0, ux0, uz0, d_gut, yr0 + 0.018),
            P(x1, z1, ux1, uz1, d_gut, yr1 + 0.018),
            P(x1, z1, ux1, uz1, 0.02, yr1 + 0.016),
        ], (0.0, 1.0, 0.0), "cobble_cool_de", uv_scale=1.0)
        # 2) Curb road-facing vertical riser (buried skirt -> bevel bottom) at d=d_gut
        emit_quad_facing(scene, [
            P(x0, z0, ux0, uz0, d_gut, yr0 - skirt),
            P(x1, z1, ux1, uz1, d_gut, yr1 - skirt),
            P(x1, z1, ux1, uz1, d_gut, yt1 - bev),
            P(x0, z0, ux0, uz0, d_gut, yt0 - bev),
        ], (-ux0, 0.0, -uz0), "granite_de", uv_scale=1.0)
        # 3) Curb chamfer bevel (2.8 cm)
        emit_quad_facing(scene, [
            P(x0, z0, ux0, uz0, d_gut, yt0 - bev),
            P(x1, z1, ux1, uz1, d_gut, yt1 - bev),
            P(x1, z1, ux1, uz1, d_gut + bev, yt1),
            P(x0, z0, ux0, uz0, d_gut + bev, yt0),
        ], (-ux0, 0.8, -uz0), "granite_de", uv_scale=1.0)
        # 4) Curb flat granite top [d_gut+bev .. d_curb]
        emit_quad_facing(scene, [
            P(x0, z0, ux0, uz0, d_gut + bev, yt0),
            P(x1, z1, ux1, uz1, d_gut + bev, yt1),
            P(x1, z1, ux1, uz1, d_curb, yt1),
            P(x0, z0, ux0, uz0, d_curb, yt0),
        ], (0.0, 1.0, 0.0), "granite_de", uv_scale=1.0)
        # 5) Main paver sidewalk top [pav_in .. d_pav]
        emit_quad_facing(scene, [
            P(x0, z0, ux0, uz0, pav_in, yt0 - 0.010),
            P(x1, z1, ux1, uz1, pav_in, yt1 - 0.010),
            P(x1, z1, ux1, uz1, d_pav, gp1),
            P(x0, z0, ux0, uz0, d_pav, gp0),
        ], (0.0, 1.0, 0.0), "block_warm_de", uv_scale=1.0)
    # End caps so sidewalk isn't open at ends
    for ei, sgn in ((0, -1.0), (m - 1, 1.0)):
        x, z, ux, uz, yr, yt, gp = rows[ei]
        nx_c, nz_c = (rows[1][0] - rows[0][0], rows[1][1] - rows[0][1]) if ei == 0 else (rows[-1][0] - rows[-2][0], rows[-1][1] - rows[-2][1])
        cl = math.hypot(nx_c, nz_c) or 1.0
        nx_c, nz_c = nx_c / cl * sgn, nz_c / cl * sgn
        pa0 = (x + ux * d_gut, yr - skirt, z + uz * d_gut)
        pa1 = (x + ux * d_gut, yt, z + uz * d_gut)
        pb1 = (x + ux * d_curb, yt, z + uz * d_curb)
        pb0 = (x + ux * d_curb, yr - skirt, z + uz * d_curb)
        pc1 = (x + ux * d_pav, gp, z + uz * d_pav)
        pc0 = (x + ux * d_pav, yr - skirt, z + uz * d_pav)
        emit_quad_facing(scene, [pa0, pa1, pb1, pb0], (nx_c, 0.0, nz_c), "granite_de", uv_scale=1.0)
        emit_quad_facing(scene, [pb0, pb1, pc1, pc0], (nx_c, 0.0, nz_c), "plinth_dark_de", uv_scale=2.0)
    return m - 1


def _emit_flush_apron_run(scene, run, width=1.8):
    """Fallback flush low granite band (only used when terrain prevents a 12 cm raised curb)."""
    n = len(run)
    if n < 4:
        return 0
    xs = [s[0] for s in run]
    zs = [s[1] for s in run]
    if max(max(xs) - min(xs), max(zs) - min(zs)) < 9.0:
        return 0
    mesh = scene.mesh
    rows = []
    for (ex, ez, ux, uz, yr) in run:
        a0 = (ex + ux * 0.00, ez + uz * 0.00)
        a1 = (ex + ux * 0.16, ez + uz * 0.16)
        a2 = (ex + ux * (0.16 + width), ez + uz * (0.16 + width))
        for (px, pz) in (a0, a1, a2):
            if scene.is_asphalt(px, pz) or _pt_in_building(scene, px, pz, 0.35):
                return 0
        g0 = float(scene.fsb.surface_y(a0[0], a0[1], mode="max_ground"))
        g2 = float(scene.fsb.surface_y(a2[0], a2[1], mode="max_ground"))
        rows.append(((a0[0], g0 + 0.040, a0[1], a1[0], max(g0, g0) + 0.040, a1[1]),
                     (a1[0], max(g0, g0) + 0.036, a1[1], a2[0], g2 + 0.036, a2[1])))
    for i in range(n - 1):
        c0, p0 = rows[i]
        c1, p1 = rows[i + 1]
        q = [scene.to_local(c0[0], c0[1], c0[2]), scene.to_local(c0[3], c0[4], c0[5]),
             scene.to_local(c1[3], c1[4], c1[5]), scene.to_local(c1[0], c1[1], c1[2])]
        mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "granite_de", uv_scale=1.0, force_up=True)
        q = [scene.to_local(p0[0], p0[1], p0[2]), scene.to_local(p0[3], p0[4], p0[5]),
             scene.to_local(p1[3], p1[4], p1[5]), scene.to_local(p1[0], p1[1], p1[2])]
        mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], "block_warm_de", uv_scale=1.0, force_up=True)
    return n - 1


def add_road_sidewalk_aprons(scene, gt_fsb, rect, max_runs=24, width=2.35, max_vcap=26000):
    """Cycle 3 sidewalk builder: true 12 cm vertical beveled granite Hochbordstein + cobble gutter +
    2.2-2.45 m paver sidewalk wherever terrain supports it, else flush edge strip."""
    x0, x1, z0, z1 = rect
    placed_runs = 0
    raised_runs = 0
    flush_runs = 0
    placed_pts = getattr(scene, "_ks_apron_pts", [])
    apron_grid = getattr(scene, "_ks_apron_grid", None)
    if apron_grid is None:
        apron_grid = {}
        scene._ks_apron_grid = apron_grid
    if not hasattr(scene, "_ks_apron_tried"):
        scene._ks_apron_tried = set()
    cell = 2.0
    v_cap = max_vcap

    def near_existing(px, pz):
        ix = int(math.floor(px / cell))
        iz = int(math.floor(pz / cell))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for qx, qz in apron_grid.get((ix + dx, iz + dz), ()):
                    if math.hypot(px - qx, pz - qz) < 0.52:
                        return True
        return False

    def register_run(run, wd):
        for (ex, ez, nx, nz, _) in run:
            for dd in (0.05, 0.35, 0.9, 1.6, 0.58 + wd):
                px, pz = ex + nx * dd, ez + nz * dd
                ix = int(math.floor(px / cell))
                iz = int(math.floor(pz / cell))
                apron_grid.setdefault((ix, iz), []).append((px, pz))
                placed_pts.append((px, pz))

    roads = [r for r in (gt_fsb.get("roads") or [])
             if r.get("road_class") in ("tertiary", "primary", "secondary", "residential", "living_street")
             and (r.get("length_m") or 0) >= 24.0 and len(r.get("pts") or []) >= 2]
    pending_runs = []
    roads.sort(key=lambda r: -(r.get("length_m") or 0.0))
    for rd in roads:
        if placed_runs >= max_runs:
            break
        if len(scene.mesh.verts) >= v_cap:
            break
        rw = float(rd.get("width_m") or 6.0)
        max_last = max(8.0, rw * 0.5 + 6.0)
        res = _resample_road_pts(rd.get("pts") or [], step=2.0)
        if len(res) < 3:
            continue
        if not any(x0 - 2 <= q[0] <= x1 + 2 and z0 - 2 <= q[2] <= z1 + 2 for q in res):
            continue
        for side in (1.0, -1.0):
            cur = []
            runs_here = []

            def flush():
                nonlocal cur
                if len(cur) >= 4:
                    xs = [s[0] for s in cur]
                    zs = [s[1] for s in cur]
                    if max(max(xs) - min(xs), max(zs) - min(zs)) >= 5.6:
                        runs_here.append(cur)
                cur = []

            for i, (mx, my, mz) in enumerate(res):
                if not (x0 + 4.0 <= mx <= x1 - 4.0 and z0 + 4.0 <= mz <= z1 - 4.0):
                    flush()
                    continue
                i0 = max(0, i - 1)
                i1 = min(len(res) - 1, i + 1)
                tx, tz = res[i1][0] - res[i0][0], res[i1][2] - res[i0][2]
                tl = math.hypot(tx, tz)
                if tl < 1e-4:
                    flush()
                    continue
                ux, uz = (-tz / tl) * side, (tx / tl) * side
                last = None
                gap = 0.0
                last_y = my
                d = 0.0
                while d <= 15.0:
                    px, pz = mx + ux * d, mz + uz * d
                    if scene.is_asphalt(px, pz):
                        last = d
                        last_y = float(scene.fsb.surface_y(px, pz, mode="road"))
                        gap = 0.0
                    else:
                        if last is not None:
                            gap += 0.20
                            if gap >= 1.00:
                                break
                    d += 0.20
                if last is None or last < 1.2 or last > max_last:
                    flush()
                    continue
                ed = last
                for _ in range(12):
                    if scene.is_asphalt(mx + ux * (ed + 0.05), mz + uz * (ed + 0.05)):
                        ed += 0.05
                        last_y = float(scene.fsb.surface_y(mx + ux * ed, mz + uz * ed, mode="road"))
                    else:
                        break
                ex = mx + ux * (ed + 0.14)
                ez = mz + uz * (ed + 0.14)
                key_pt = (rd.get("edge_id"), round(mx, 1), round(mz, 1), int(side))
                if key_pt in scene._ks_apron_tried:
                    flush()
                    continue
                # pick widest clear width (2.45 -> 2.30 -> 2.20 -> 1.80 fallback)
                chosen = None
                for wd in (width, 2.30, 2.20, 1.80):
                    ok = True
                    for dd in (0.02, 0.14, 0.26, 0.42, 0.58, 0.58 + 0.45 * wd, 0.58 + wd - 0.06):
                        px, pz = ex + ux * dd, ez + uz * dd
                        if not (x0 + 1.1 <= px <= x1 - 1.1 and z0 + 1.1 <= pz <= z1 - 1.1):
                            ok = False
                            break
                        if scene.is_asphalt(px, pz) or _pt_in_building(scene, px, pz, 0.32):
                            ok = False
                            break
                    if ok:
                        chosen = wd
                        break
                if chosen is None:
                    flush()
                    continue
                ox, oz = ex + ux * (0.58 + chosen), ez + uz * (0.58 + chosen)
                if ox < x0 + 1.0 or ox > x1 - 1.0 or oz < z0 + 1.0 or oz > z1 - 1.0:
                    flush()
                    continue
                g_out = float(scene.fsb.surface_y(ox, oz, mode="max_ground"))
                # Raised curb allowed if outer terrain doesn't rise above curb top; otherwise still allow flush fallback only
                if g_out > last_y + 0.130:
                    if chosen >= 2.2:
                        chosen = 1.80
                        ox, oz = ex + ux * (0.58 + chosen), ez + uz * (0.58 + chosen)
                        g_out = float(scene.fsb.surface_y(ox, oz, mode="max_ground"))
                    if g_out > last_y + 0.130:
                        flush()
                        continue
                if near_existing(ex + ux * 1.35, ez + uz * 1.35):
                    flush()
                    continue
                scene._ks_apron_tried.add(key_pt)
                cur.append((ex, ez, ux, uz, last_y))
            flush()
            for run in runs_here:
                _Lr = 0.0
                for _i in range(len(run) - 1):
                    _Lr += math.hypot(run[_i + 1][0] - run[_i][0], run[_i + 1][1] - run[_i][1])
                pending_runs.append((_Lr, run))
                # dedup against nearby runs at planning time (as in original per-road emission)
                register_run(run, 2.35)
    # Cycle 5: broader curb network: prefer connected runs up to 100 m (packs 10-13 runs per block)
    # and skip isolated 130-235 m mega-runs that starve all other side streets of sidewalks.
    _fill = [pr for pr in pending_runs if pr[0] <= 100.0]
    pending_runs = _fill if _fill else pending_runs
    pending_runs.sort(key=lambda pr: -pr[0])
    for _Lr, run in pending_runs:
        if placed_runs >= max_runs or len(scene.mesh.verts) >= v_cap:
            break
        _Lt = 0.0
        for _i in range(len(run) - 1):
            _Lt += math.hypot(run[_i + 1][0] - run[_i][0], run[_i + 1][1] - run[_i][1])
        _m = max(4, int(round(_Lt / 2.85)) + 1)
        est_v = (_m - 1) * 20 + 40
        if len(scene.mesh.verts) + est_v > v_cap:
            continue
        chosen_w = 2.35 if width >= 2.35 else width
        done = 0
        for try_w in ((2.35, 2.20, 1.90) if chosen_w >= 2.2 else (chosen_w, 1.80)):
            done = _emit_raised_sidewalk_run(scene, run, width=try_w)
            if done > 0:
                raised_runs += 1
                break
        if done == 0:
            done = _emit_flush_apron_run(scene, run, width=1.8)
            if done > 0:
                flush_runs += 1
        if done > 0:
            placed_runs += 1
    scene._ks_apron_pts = placed_pts
    scene._ks_apron_stats = (raised_runs, flush_runs)
    return placed_runs, raised_runs, flush_runs


# ---------------------------------------------------------------------------
# Street trees / woodland clusters
# ---------------------------------------------------------------------------

# Cycle 9: deterministic tree-exclusion sightline corridors around all 10 street-view cameras
# (camera x, z, headingDeg). Prevents foreground canopy blocking comparison renders (esp. commons_08/05/02/03).
SV_CAMS = [
    (4500.0, -9500.0, 213.69), (4443.94, -9122.69, 349.06), (4444.5, -9121.02, 349.0),
    (4441.83, -9114.11, 349.94), (4474.0, -9119.2, 342.22), (4178.76, -9171.61, 51.12),
    (4226.9, -9602.31, 145.55), (4143.89, -9154.49, 52.64), (4322.64, -9664.09, 166.16),
]


def _in_cam_corridor(tx, tz, front_m=28.0, back_m=2.0, half_deg=34.0, near_r=5.5):
    for cx_, cz_, hdg_ in SV_CAMS:
        dx, dz = tx - cx_, tz - cz_
        d = math.hypot(dx, dz)
        if d < near_r:
            return True
        h = math.radians(hdg_)
        fx, fz = -math.sin(h), -math.cos(h)
        f = dx * fx + dz * fz
        if f < -back_m or f > front_m:
            continue
        if f <= 0.0:
            if d < near_r + 1.0:
                return True
            continue
        lat = abs(dx * (-fz) - dz * (-fx))
        # widening cone: 34 deg half-angle -> tan(34)=0.67, plus 2.5 m trunk margin
        if lat < f * 0.67 + 2.5:
            return True
    return False


def scatter_trees(scene, footprints, rect, existing_trees, count, seed=73,
                  species_seq=("linden", "oak", "birch", "conifer"), min_sep=7.6, spacing_cap=True):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    pts_prev = list(getattr(scene, "_ks_tree_pts", []))
    placed = []
    attempts = 0
    use_grid = bool(getattr(scene, "_ks_bldg_grid", None))
    max_attempts = count * 90 if spacing_cap else count * 140
    while len(placed) < count and attempts < max_attempts:
        attempts += 1
        tx = rng.uniform(x0 + 3.0, x1 - 3.0)
        tz = rng.uniform(z0 + 3.0, z1 - 3.0)
        if not _pt_asph_clear(scene, tx, tz, 1.35):
            continue
        if use_grid:
            if _pt_in_building(scene, tx, tz, 0.8) or _bldg_mid_near(scene, tx, tz, 1.8):
                continue
        else:
            ok_b = True
            for cx, cz, r in footprints:
                if math.hypot(tx - cx, tz - cz) < r * 0.70 + 1.0:
                    ok_b = False
                    break
            if not ok_b:
                continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in placed):
            continue
        if any(math.hypot(tx - px, tz - pz) < min_sep for px, pz in pts_prev):
            continue
        if any(math.hypot(tx - px, tz - pz) < 6.5 for px, pz in existing_trees):
            continue
        if _in_cam_corridor(tx, tz):
            continue
        sp = species_seq[(len(pts_prev) + len(placed)) % len(species_seq)]
        scv = round(rng.uniform(0.86, 1.16), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        try:
            entry = scene.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=scv, yaw_deg=yaw)
            if isinstance(entry, dict):
                entry["species"] = sp
            placed.append((round(tx, 2), round(tz, 2)))
        except Exception as exc:
            print("tree warn:", exc)
    scene._ks_tree_pts = pts_prev + placed
    return placed


# ---------------------------------------------------------------------------
# Hedges, fences, bike racks and parked cars
# ---------------------------------------------------------------------------

def add_garden_hedges(scene, rect, count, seed, max_len=7.6, budget=700):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    placed = []
    attempts = 0
    while len(placed) < count and attempts < count * 100:
        attempts += 1
        if not _mesh_room(scene, budget):
            break
        px = rng.uniform(x0 + 7.0, x1 - 7.0)
        pz = rng.uniform(z0 + 7.0, z1 - 7.0)
        if scene.is_asphalt(px, pz) or _pt_in_building(scene, px, pz, 1.0):
            continue
        if any(math.hypot(px - qx, pz - qz) < 3.0 for qx, qz in placed):
            continue
        ang = rng.uniform(0.0, math.pi)
        L = rng.uniform(4.6, max_len)
        dx, dz = math.cos(ang) * L * 0.5, math.sin(ang) * L * 0.5
        ax, az = px - dx, pz - dz
        bx, bz = px + dx, pz + dz
        if not (x0 + 2.5 <= min(ax, bx) and max(ax, bx) <= x1 - 2.5 and z0 + 2.5 <= min(az, bz) and max(az, bz) <= z1 - 2.5):
            continue
        ok = True
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            qx = ax + (bx - ax) * t
            qz = az + (bz - az) * t
            if scene.is_asphalt(qx, qz) or _pt_in_building(scene, qx, qz, 0.85):
                ok = False
                break
        if not ok:
            continue
        if not add_short_hedge(scene, [(ax, az), (bx, bz)], height=rng.choice((0.98, 1.08, 1.18)),
                               width=0.78, seed=seed * 131 + attempts, clear_m=1.1, max_len=max_len):
            continue
        placed.append((round(px, 2), round(pz, 2)))
    return len(placed)


def add_front_garden_fence(scene, p0, p1, clear_m=1.0):
    """Low German front-yard rail/picket fence (posts + 2 rails, ~20 verts/segment)."""
    if not _mesh_room(scene, 100):
        return False
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 3.0:
        return False
    if L > 8.5:
        x1 = x0 + (x1 - x0) * 8.5 / L
        z1 = z0 + (z1 - z0) * 8.5 / L
        L = 8.5
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        qx, qz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        if scene.is_asphalt(qx, qz) or _pt_in_building(scene, qx, qz, 0.55):
            return False
        for rr in (clear_m,):
            for k in range(8):
                a = k * math.pi / 4.0
                if scene.is_asphalt(qx + rr * math.cos(a), qz + rr * math.sin(a)):
                    return False
    yaw = math.atan2(z1 - z0, x1 - x0)
    cs, sn = math.cos(yaw), math.sin(yaw)
    # 3 posts
    for frac in (0.03, 0.5, 0.97):
        px, pz = x0 + (x1 - x0) * frac, z0 + (z1 - z0) * frac
        gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        add_oriented_box(scene, px, gy + 0.50, pz, 0.09, 1.12, 0.09, yaw, "FenceWoodDE", uv_s=1.0, top=True)
    # 2 horizontal rails
    for yr in (0.46, 0.88):
        mxs, mzs = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        gys = [float(scene.fsb.surface_y(x0, z0, mode="max_ground")),
               float(scene.fsb.surface_y(x1, z1, mode="max_ground"))]
        add_oriented_box(scene, mxs, max(gys) + yr, mzs, L, 0.07, 0.045, yaw, "FenceWoodDE", uv_s=1.0, top=True)
    return True


def add_bike_rack(scene, pos_xz, yaw_deg=0.0, clear_m=1.0):
    """Compact German Anlehnbuegel bicycle rack (arch bar + 2 legs, 14 verts)."""
    if not _mesh_room(scene, 60):
        return False
    spot = _clear_spot(scene, pos_xz, clear_r=clear_m, max_relief=0.4)
    if spot is None:
        return False
    px, pz = spot
    gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    cs, sn = math.cos(rad), math.sin(rad)
    # Liegender Buegel: low U-shaped dark galvanized/stainless tube along 0.95m
    add_oriented_box(scene, px, gy + 0.42, pz, 0.92, 0.065, 0.065, rad, "GalvSteelDE", uv_s=1.0, top=True)
    for sgn in (-0.42, 0.42):
        lx, lz = px + cs * sgn, pz + sn * sgn
        add_oriented_box(scene, lx, gy + 0.19, lz, 0.065, 0.56, 0.065, rad, "GalvSteelDE", uv_s=1.0, top=True)
    return True


CAR_COLORS = [(192, 195, 198), (42, 46, 54), (148, 30, 32), (28, 62, 118), (222, 222, 218),
              (94, 100, 106), (48, 82, 60), (162, 122, 58), (130, 132, 136), (20, 22, 26)]
CAR_DIMS = {"sedan": (4.46, 1.78), "wagon": (4.62, 1.80), "van": (4.95, 1.92)}


def add_parked_car_safe(scene, pos, yaw_deg, style="sedan", color=None, pad=0.55):
    if not _mesh_room(scene, 1120):
        return False
    L, W = CAR_DIMS.get(style, CAR_DIMS["sedan"])
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def pt(lx, ly):
        return (pos[0] + lx * c - ly * s, pos[1] - (lx * s + ly * c))

    samples = []
    for lx in (-L * 0.5, -L * 0.25, 0.0, L * 0.25, L * 0.5):
        for ly in (-W * 0.5, 0.0, W * 0.5):
            samples.append(pt(lx, ly))
    for (x, z) in samples:
        if not _pt_asph_clear(scene, x, z, pad):
            return False
        if _pt_in_building(scene, x, z, 0.45):
            return False
    if any(math.hypot(pos[0] - q[0], pos[1] - q[1]) < 4.6 for q in getattr(scene, "_ks_car_pts", [])):
        return False
    ys = [float(scene.fsb.surface_y(x, z, mode="max_ground")) for x, z in samples]
    base = min(ys) - 0.012
    prev = getattr(scene, "_ks_car_pts", [])
    col = color or CAR_COLORS[len(prev) % len(CAR_COLORS)]
    try:
        scene.add_parked_car((round(pos[0], 2), round(pos[1], 2)), yaw=float(yaw_deg), style=style,
                             color=col, base_y_override=base)
    except Exception as exc:
        print("car warn:", exc)
        return False
    scene._ks_car_pts = prev + [(round(pos[0], 2), round(pos[1], 2))]
    return True


def add_street_parked_cars(scene, gt_fsb, rect, count, seed):
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    roads = [r for r in (gt_fsb.get("roads") or [])
             if r.get("road_class") in ("residential", "tertiary", "living_street", "service", "primary")
             and len(r.get("pts") or []) >= 2 and (r.get("length_m") or 0) >= 14.0]
    if not roads:
        return 0
    placed = 0
    attempts = 0
    _old_cap = getattr(scene, "_ks_extra_cap", None)
    _base_cap = getattr(scene, "_ks_extra_base", None)
    if _old_cap is not None and _base_cap is not None:
        scene._ks_extra_cap = max(int(_old_cap), int(_base_cap))
    while placed < count and attempts < count * 75:
        attempts += 1
        if not _mesh_room(scene, 1120):
            break
        rd = rng.choice(roads)
        pts = rd["pts"]
        i = rng.randrange(len(pts) - 1)
        ax, az = float(pts[i][0]), float(pts[i][2])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
        L = math.hypot(bx - ax, bz - az)
        if L < 1.0:
            continue
        t = rng.random()
        mx, mz = ax + (bx - ax) * t, az + (bz - az) * t
        if not (x0 + 4.0 <= mx <= x1 - 4.0 and z0 + 4.0 <= mz <= z1 - 4.0):
            continue
        tx, tz = (bx - ax) / L, (bz - az) / L
        side = 1.0 if rng.random() < 0.5 else -1.0
        nx, nz = -tz * side, tx * side
        d = 0.0
        last = None
        gap = 0.0
        while d <= 15.0:
            if scene.is_asphalt(mx + nx * d, mz + nz * d):
                last = d
                gap = 0.0
            else:
                if last is not None:
                    gap += 0.25
                    if gap >= 1.2:
                        break
            d += 0.25
        if last is None or last > 8.5:
            continue
        off = last + rng.uniform(2.35, 3.6)
        cpos = (mx + nx * off, mz + nz * off)
        along = -math.degrees(math.atan2(tz, tx))
        perp = along + 90.0 * side
        style = rng.choice(("sedan", "sedan", "wagon", "van"))
        for yaw in (along if rng.random() < 0.55 else perp, perp if rng.random() < 0.5 else along, along + 180.0):
            if add_parked_car_safe(scene, cpos, yaw, style=style):
                placed += 1
                break
    if _old_cap is not None:
        scene._ks_extra_cap = _old_cap
    return placed


def add_lot_cars(scene, spots, max_cars):
    placed = 0
    _old_cap = getattr(scene, "_ks_extra_cap", None)
    _base_cap = getattr(scene, "_ks_extra_base", None)
    if _old_cap is not None and _base_cap is not None:
        scene._ks_extra_cap = max(int(_old_cap), int(_base_cap))
    for (cx, cz, yaw, style) in spots:
        if placed >= max_cars or not _mesh_room(scene, 1120):
            break
        rad = math.radians(yaw)
        sy_sin, sy_cos = math.sin(rad), math.cos(rad)
        lx_dir, lz_dir = -sy_sin, -sy_cos
        fx_dir, fz_dir = sy_cos, -sy_sin
        done = False
        for j in (0, 1, -1):
            for k in (0, 1, -1, 2, -2, 3, -3):
                if placed >= max_cars or not _mesh_room(scene, 1120):
                    done = True
                    break
                px = cx + fx_dir * (j * 5.3) + lx_dir * (k * 2.55)
                pz = cz + fz_dir * (j * 5.3) + lz_dir * (k * 2.55)
                if add_parked_car_safe(scene, (px, pz), yaw + (180.0 if (k + j) % 2 else 0.0), style=style):
                    placed += 1
            if done:
                break
    if _old_cap is not None:
        scene._ks_extra_cap = _old_cap
    return placed


def add_lite_car(scene, pos, yaw_deg, style="sedan", color=None, pad=0.55):
    """Cycle 7: compact kerbside car (~108 verts / 58 tris, grounded wheels, paint + glass) for street density."""
    if not _mesh_room(scene, 120):
        return False
    L, W = CAR_DIMS.get(style, CAR_DIMS["sedan"])
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)

    def pt(lx, ly):
        return (pos[0] + lx * c - ly * s, pos[1] - (lx * s + ly * c))

    samples = []
    for lx in (-L * 0.5, 0.0, L * 0.5):
        for ly in (-W * 0.5, 0.0, W * 0.5):
            samples.append(pt(lx, ly))
    for (x, z) in samples:
        if not _pt_asph_clear(scene, x, z, pad):
            return False
        if _pt_in_building(scene, x, z, 0.45):
            return False
    if any(math.hypot(pos[0] - q[0], pos[1] - q[1]) < 4.6 for q in getattr(scene, "_ks_car_pts", [])):
        return False
    ys = [float(scene.fsb.surface_y(x, z, mode="max_ground")) for x, z in samples]
    base = min(ys) - 0.012
    prev = getattr(scene, "_ks_car_pts", [])
    col = color or CAR_COLORS[len(prev) % len(CAR_COLORS)]
    try:
        paint_name = scene.mat_bank.register_car_paint(tuple(float(cc) / 255.0 for cc in col[:3]))
    except Exception:
        paint_name = "CarPaint_c0c3c6"
    yb = base + 0.24
    yt = base + 0.98 if style != "van" else base + 1.20
    # lower body + greenhouse + 4 dark wheel boxes (all grounded to base)
    add_oriented_box(scene, pos[0], yb, pos[1], L, yt - yb, W, rad, paint_name, uv_s=0.5, bottom=False, top=True)
    cab_l = L * 0.48
    add_oriented_box(scene, pos[0] - 0.12 * c, yt + 0.24, pos[1] - 0.12 * s, cab_l, 0.50, W * 0.86, rad,
                     "CarGlassLiteDE", uv_s=0.5, bottom=False, top=True)
    for lx in (-L * 0.31, L * 0.31):
        for ly in (-W * 0.46, W * 0.46):
            wx, wz = pt(lx, ly)
            add_oriented_box(scene, wx, base + 0.28, wz, 0.62, 0.56, 0.22, rad, "CarTireDE", uv_s=0.5, bottom=False, top=True)
    scene._ks_car_pts = prev + [(round(pos[0], 2), round(pos[1], 2))]
    return True


def add_lite_parked_cars(scene, gt_fsb, rect, count, seed):
    """Cycle 7: scatter lightweight kerbside cars along roads (same placement logic as full cars)."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    roads = [r for r in (gt_fsb.get("roads") or [])
             if r.get("road_class") in ("residential", "tertiary", "living_street", "service", "primary")
             and len(r.get("pts") or []) >= 2 and (r.get("length_m") or 0) >= 14.0]
    if not roads:
        return 0
    placed = 0
    attempts = 0
    _old_cap = getattr(scene, "_ks_extra_cap", None)
    _base_cap = getattr(scene, "_ks_extra_base", None)
    if _old_cap is not None and _base_cap is not None:
        scene._ks_extra_cap = max(int(_old_cap), int(_base_cap))
    while placed < count and attempts < count * 75:
        attempts += 1
        if not _mesh_room(scene, 120):
            break
        rd = rng.choice(roads)
        pts = rd["pts"]
        i = rng.randrange(len(pts) - 1)
        ax, az = float(pts[i][0]), float(pts[i][2])
        bx, bz = float(pts[i + 1][0]), float(pts[i + 1][2])
        L = math.hypot(bx - ax, bz - az)
        if L < 1.0:
            continue
        t = rng.random()
        mx, mz = ax + (bx - ax) * t, az + (bz - az) * t
        if not (x0 + 4.0 <= mx <= x1 - 4.0 and z0 + 4.0 <= mz <= z1 - 4.0):
            continue
        tx, tz = (bx - ax) / L, (bz - az) / L
        side = 1.0 if rng.random() < 0.5 else -1.0
        nx, nz = -tz * side, tx * side
        d = 0.0
        last = None
        gap = 0.0
        while d <= 15.0:
            if scene.is_asphalt(mx + nx * d, mz + nz * d):
                last = d
                gap = 0.0
            else:
                if last is not None:
                    gap += 0.25
                    if gap >= 1.2:
                        break
            d += 0.25
        if last is None or last > 8.5:
            continue
        off = last + rng.uniform(2.35, 3.6)
        cpos = (mx + nx * off, mz + nz * off)
        along = -math.degrees(math.atan2(tz, tx))
        perp = along + 90.0 * side
        style = rng.choice(("sedan", "sedan", "wagon", "van"))
        for yaw in (along if rng.random() < 0.55 else perp, perp if rng.random() < 0.5 else along, along + 180.0):
            if add_lite_car(scene, cpos, yaw, style=style):
                placed += 1
                break
    if _old_cap is not None:
        scene._ks_extra_cap = _old_cap
    return placed


# ---------------------------------------------------------------------------
# Geilebachtal stream banks, shaded pebbles, stepping stones & Kiefernwaeldchen trail
# ---------------------------------------------------------------------------

def add_geilebach_brook(scene, pts, bank_w=1.55, bed_w=1.15, seed=73, budget=16000):
    """Mossy basalt / gravel brook banks, shaded wet pebble bed & stepping stones along Geilebachtal.
    NEVER uses bright opaque blue water quads; only realistic mossy basalt/gravel banks & shaded wet pebbles
    where FSB has no water cover."""
    if len(pts) < 3 or not _mesh_room(scene, 260):
        return 0
    rng = random.Random(seed)
    # densify path to ~4.2 m stations for compact geometry
    dense = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / 4.2)))
        for k in range(1, n + 1):
            t = k / float(n)
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    rows = []
    for i, (px, pz) in enumerate(dense):
        i0 = max(0, i - 1)
        i1 = min(len(dense) - 1, i + 1)
        tx, tz = dense[i1][0] - dense[i0][0], dense[i1][1] - dense[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        bad = False
        for dd in (-bank_w, 0.0, bank_w):
            qx, qz = px + nx * dd, pz + nz * dd
            if scene.is_asphalt(qx, qz) or _pt_in_building(scene, qx, qz, 0.6):
                bad = True
                break
        if bad:
            rows.append(None)
            continue
        offs = [-(bank_w + 0.85), -bank_w, -bed_w * 0.55, bed_w * 0.55, bank_w, bank_w + 0.85]
        ys = [float(scene.fsb.surface_y(px + nx * o, pz + nz * o, mode="max_ground")) for o in offs]
        rows.append(((px, pz, nx, nz), offs, ys))
    mesh = scene.mesh
    added = 0
    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        if r0 is None or r1 is None:
            continue
        (p0, o0, y0), (p1, o1, y1) = r0, r1
        if len(mesh.verts) > budget:
            break
        # 5 compact longitudinal strips: outer left moss bank, left gravel shoulder, shaded wet pebble bed,
        # right gravel shoulder, outer right moss bank.
        strips = (
            (0, 1, "MossBasaltDE", 0.036),
            (1, 2, "CreekGravelDE", 0.048),
            (2, 3, "WetPebbleDE", 0.054),
            (3, 4, "CreekGravelDE", 0.048),
            (4, 5, "MossBasaltDE", 0.036),
        )
        for (ia, ib, mat, lift) in strips:
            A0 = (p0[0] + p0[2] * o0[ia], y0[ia] + lift, p0[1] + p0[3] * o0[ia])
            B0 = (p0[0] + p0[2] * o0[ib], y0[ib] + lift, p0[1] + p0[3] * o0[ib])
            A1 = (p1[0] + p1[2] * o1[ia], y1[ia] + lift, p1[1] + p1[3] * o1[ia])
            B1 = (p1[0] + p1[2] * o1[ib], y1[ib] + lift, p1[1] + p1[3] * o1[ib])
            emit_quad_facing(scene, [A0, B0, B1, A1], (0.0, 1.0, 0.0), mat, uv_scale=1.0)
        added += 1
        # Low mossy stepping stones / basalt boulders along the bed (box stones every 4th station)
        if i % 4 == 1 and len(mesh.verts) < budget - 70:
            ox = rng.uniform(-0.5, 0.5) * bed_w
            t_al = rng.uniform(0.25, 0.75)
            sx = p0[0] + (p1[0] - p0[0]) * t_al + p0[2] * ox
            sz = p0[1] + (p1[1] - p0[1]) * t_al + p0[3] * ox
            if not scene.is_asphalt(sx, sz) and not _pt_in_building(scene, sx, sz, 0.6):
                sy = float(scene.fsb.surface_y(sx, sz, mode="max_ground"))
                yaw_s = rng.uniform(0.0, math.pi)
                sxz = rng.uniform(0.75, 1.25)
                add_oriented_box(scene, sx, sy + 0.10, sz, sxz, 0.28, sxz * 0.62, yaw_s, "MossBasaltDE", uv_s=1.0, top=True)
    return added


def _add_woodland_path(scene, pts, width=1.65, mat="WoodlandPathDE"):
    if len(pts) < 3:
        return 0
    rows = []
    for i, (px, pz) in enumerate(pts):
        i0 = max(0, i - 1)
        i1 = min(len(pts) - 1, i + 1)
        tx, tz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        hw = width * 0.5
        a = (px + nx * hw, pz + nz * hw)
        b = (px - nx * hw, pz - nz * hw)
        if scene.is_asphalt(a[0], a[1]) or scene.is_asphalt(b[0], b[1]) or _pt_in_building(scene, px, pz, 0.8):
            rows.append(None)
            continue
        ya = float(scene.fsb.surface_y(a[0], a[1], mode="max_ground")) + 0.036
        yb = float(scene.fsb.surface_y(b[0], b[1], mode="max_ground")) + 0.036
        rows.append(((a[0], ya, a[1]), (b[0], yb, b[1])))
    mesh = scene.mesh
    segs = 0
    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        if r0 is None or r1 is None:
            continue
        a0, b0 = r0
        a1, b1 = r1
        q = [scene.to_local(*a0), scene.to_local(*b0), scene.to_local(*b1), scene.to_local(*a1)]
        mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=1.0, force_up=True)
        segs += 1
    return segs


def add_wooden_boardwalk(scene, pts, width=1.55, deck_h=0.14, seed=73):
    """Low timber footbridge/deck path across moist Geilebach bed (honest timber planks & posts, no fake water)."""
    if len(pts) < 2 or not _mesh_room(scene, 300):
        return 0
    segs = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1.5:
            continue
        if scene.is_asphalt(a[0], a[1]) or scene.is_asphalt(b[0], b[1]) or _pt_in_building(scene, 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.7):
            continue
        ga = float(scene.fsb.surface_y(a[0], a[1], mode="max_ground"))
        gb = float(scene.fsb.surface_y(b[0], b[1], mode="max_ground"))
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        ym = 0.5 * (ga + gb) + deck_h
        add_oriented_box(scene, mx, ym, mz, L + 0.15, 0.11, width, yaw, "WoodlandPathDE", uv_s=1.0, top=True, bottom=True)
        # posts at both ends
        for (tx, tz, gy) in ((a[0] + (b[0] - a[0]) * 0.12, a[1] + (b[1] - a[1]) * 0.12, ga),
                             (a[0] + (b[0] - a[0]) * 0.88, a[1] + (b[1] - a[1]) * 0.88, gb)):
            for lat in (-width * 0.42, width * 0.42):
                nx, nz = -math.sin(yaw), math.cos(yaw)
                add_oriented_box(scene, tx + nx * lat, gy + 0.14, tz + nz * lat, 0.14, 0.62, 0.14, yaw, "WoodDoorDE", uv_s=1.0)
        segs += 1
    return segs


def add_chainlink_yard_fence(scene, p0, p1, height=1.85, max_len=22.0):
    """Industrial yard metal grid/bar fence along a straight line (posts + translucent/dark rail panels)."""
    if not _mesh_room(scene, 260):
        return False
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 4.0:
        return False
    if L > max_len:
        x1 = x0 + (x1 - x0) * max_len / L
        z1 = z0 + (z1 - z0) * max_len / L
        L = max_len
    n = max(2, int(round(L / 5.5)))
    good = True
    for k in range(n + 1):
        t = k / float(n)
        qx, qz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        if scene.is_asphalt(qx, qz) or _pt_in_building(scene, qx, qz, 0.7):
            good = False
            break
        for rr in (0.55, 1.05):
            for a_i in range(8):
                a = a_i * math.pi / 4.0
                if scene.is_asphalt(qx + rr * math.cos(a), qz + rr * math.sin(a)):
                    good = False
                    break
            if not good:
                break
        if not good:
            break
    if not good:
        return False
    yaw = math.atan2(z1 - z0, x1 - x0)
    nx, nz = -math.sin(yaw), math.cos(yaw)
    # Posts
    for k in range(n + 1):
        t = k / float(n)
        px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        add_oriented_box(scene, px, gy + height * 0.5 - 0.1, pz, 0.085, height + 0.35, 0.085, yaw, "GalvSteelDE", uv_s=1.0)
    # Mesh fence panels (2-sided dark-metal mesh look via 1 quad panel + top/bottom rail)
    for k in range(n):
        t0 = k / float(n)
        t1 = (k + 1) / float(n)
        qx0, qz0 = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
        qx1, qz1 = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
        g0 = float(scene.fsb.surface_y(qx0, qz0, mode="max_ground"))
        g1 = float(scene.fsb.surface_y(qx1, qz1, mode="max_ground"))
        pA = (qx0, g0 + 0.16, qz0)
        pB = (qx1, g1 + 0.16, qz1)
        pC = (qx1, g1 + height, qz1)
        pD = (qx0, g0 + height, qz0)
        emit_quad_facing(scene, [pA, pB, pC, pD], (nx, 0.0, nz), "FenceMetalDE", uv_scale=1.0)
        # mid/top/bottom rails
        mx, mz = 0.5 * (qx0 + qx1), 0.5 * (qz0 + qz1)
        gm = max(g0, g1)
        add_oriented_box(scene, mx, gm + height, mz, math.hypot(qx1 - qx0, qz1 - qz0), 0.06, 0.055, yaw, "GalvSteelDE", uv_s=1.0)
        add_oriented_box(scene, mx, gm + 0.22, mz, math.hypot(qx1 - qx0, qz1 - qz0), 0.055, 0.055, yaw, "GalvSteelDE", uv_s=1.0)
    return True


def add_industrial_gate(scene, pos_xz, yaw_deg, width=5.2, height=2.15):
    if not _mesh_room(scene, 80):
        return False
    spot = _clear_spot(scene, pos_xz, clear_r=2.4, max_relief=0.45)
    if spot is None:
        return False
    px, pz = spot
    yaw = math.radians(yaw_deg)
    cs, sn = math.cos(yaw), math.sin(yaw)
    # Check ground variation across gate span/corners; skip steep slopes that would create floating parts
    gs = []
    for du in (-width * 0.5, 0.0, width * 0.5):
        for dv in (-0.25, 0.25):
            gs.append(float(scene.fsb.hgt_at(px + cs * du - sn * dv, pz + sn * du + cs * dv)))
    gmin, gmax = min(gs), max(gs)
    if gmax - gmin > 0.32:
        return False
    gy = gmin
    # Two steel gate posts + crossbar + sliding gate panel, all seated to gmin
    for sgn in (-width * 0.5, width * 0.5):
        add_oriented_box(scene, px + cs * sgn, gy + height * 0.5 - 0.14, pz + sn * sgn, 0.18, height + 0.62, 0.18, yaw, "GalvSteelDE", uv_s=1.0)
    add_oriented_box(scene, px, gy + height - 0.02, pz, width + 0.2, 0.12, 0.12, yaw, "FenceMetalDE", uv_s=1.0)
    add_oriented_box(scene, px + cs * width * 0.22, gy + height * 0.46, pz + sn * width * 0.22, width * 0.52, height * 0.78, 0.07, yaw, "FenceMetalDE", uv_s=1.0)
    return True


def add_boulder_cluster(scene, cx, cz, n=4, r_spread=2.2, seed=73, mat="MossBasaltDE"):
    """Natural mossy basalt boulders (low 2-quad rocks, grounded) for Geilebach valley banks."""
    if not _mesh_room(scene, 60 * n):
        return 0
    rng = random.Random(seed)
    placed = 0
    for k in range(n * 4):
        if placed >= n or not _mesh_room(scene, 60):
            break
        ang = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.3, r_spread)
        px, pz = cx + math.cos(ang) * rr, cz + math.sin(ang) * rr
        sz = rng.uniform(0.65, 1.35)
        if scene.is_asphalt(px, pz) or _pt_in_building(scene, px, pz, 0.8):
            continue
        for ox, oz in ((0, 0), (sz, 0), (-sz, 0), (0, sz), (0, -sz)):
            if scene.is_asphalt(px + ox, pz + oz) or _pt_in_building(scene, px + ox, pz + oz, 0.5):
                continue
        gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
        yaw = rng.uniform(0, math.pi)
        add_oriented_box(scene, px, gy + 0.14, pz, sz, 0.36, sz * rng.uniform(0.55, 0.85), yaw, mat, uv_s=1.0, top=True)
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Per-block budgets and plans
# ---------------------------------------------------------------------------

CAP_VERTS = {
    # Cycle 8: use C7 headroom toward <= 2.14 MiB GLBs (sc_cap = CAP - 600; lamps reserved separately)
    "nw_west": 48500, "nw_east": 48200,
    "sw_north": 49800, "sw_mid": 48300, "sw_terraces": 48700, "sw_south": 47500,
    "east_north": 48000, "east_south": 50200,
}
# Cycle 7: 3 full sculpted cars/block + ~4-5 lightweight kerbside cars (108 verts) -> more cars for less budget
CARS_PER_BLOCK = {
    "nw_west": 2, "nw_east": 2, "sw_north": 2, "sw_mid": 2,
    "sw_terraces": 2, "sw_south": 2, "east_north": 2, "east_south": 3,
}
LITE_CARS_PER_BLOCK = {
    "nw_west": 7, "nw_east": 7, "sw_north": 6, "sw_mid": 8,
    "sw_terraces": 7, "sw_south": 7, "east_north": 7, "east_south": 8,
}
CAR_RES = {k: v * 1120 + LITE_CARS_PER_BLOCK.get(k, 0) * 150 for k, v in CARS_PER_BLOCK.items()}
PROP_RES = 3400
EXTRA_CAP = {
    "east_north": 25500, "east_south": 26500,
    "sw_north": 28200, "sw_mid": 28000, "sw_terraces": 28000, "sw_south": 28000,
    "nw_west": 27800, "nw_east": 27600,
}
# Cycle 4: dedicated sidewalk vertex budget per block (longest continuous Hochbordstein runs first)
SW_BUDGET = {
    "nw_west": 10500, "nw_east": 14000, "sw_north": 16500, "sw_mid": 16500,
    "sw_terraces": 14500, "sw_south": 12500, "east_north": 13200, "east_south": 16000,
}
# Reservations for unconditional street-lamp rows (each lamp ~129 verts)
LAMP_RES = {
    "nw_west": 1120, "nw_east": 700, "sw_north": 1120, "sw_mid": 1120,
    "sw_terraces": 840, "sw_south": 1120, "east_north": 980, "east_south": 980,
}
APRONS_PER_BLOCK = {
    "nw_west": 60, "nw_east": 60, "sw_north": 60, "sw_mid": 60,
    "sw_terraces": 60, "sw_south": 60, "east_north": 60, "east_south": 60,
}
HEDGES_PER_BLOCK = {
    "nw_west": 5, "nw_east": 7, "sw_north": 6, "sw_mid": 9,
    "sw_terraces": 9, "sw_south": 9, "east_north": 6, "east_south": 8,
}
FACADE_LEVEL = {
    "nw_west": 1, "nw_east": 1, "sw_north": 1, "sw_mid": 2,
    "sw_terraces": 2, "sw_south": 2, "east_north": 0, "east_south": 2,
}
# Cycle 7: per-block facade knobs
REAR_FACADE = {
    "nw_west": True, "nw_east": True, "sw_north": True, "sw_mid": True,
    "sw_terraces": True, "sw_south": True, "east_north": False, "east_south": True,
}
MID_MAX_FACES = {"east_north": 2}
# Cycle 5: dedicated sidewalk budgets (2.35 m station spacing, medium-run packing)
SW_BUDGET_V5 = {
    # Cycle 14: use remaining per-block byte headroom to push curb runs 279 -> ~285+
    "nw_west": 10900, "nw_east": 13400, "sw_north": 18000, "sw_mid": 18400,
    "sw_terraces": 16400, "sw_south": 14300, "east_north": 11900, "east_south": 22600,
}

WING_SPECS = {
    "way/122259669": 2,
    "way/458388030": 4,
    "way/122259694": 2,
    "way/122259696": 2,
    "way/1492562064": 2,
    "way/704282048": 2,
    "way/253093847": 6,
    "way/458388035": 4,
    "way/253093897": 2,
    "way/242077926": 3,
}
RAIL_HALL_IDS = {"way/122259669", "way/458388030", "way/253093847", "way/458388035",
                 "way/253093897", "way/253093889"}

# Special perpendicular wing split override (center_xz, normal_xz, offset_m)
WING_CUSTOM = {
    "way/1492562064": ((4526.029, -9045.192), (0.9985, 0.0546), 2.5),
    # Garage clipped by tight service road bend: keep southern lobe clear of road (z >= -9940.2)
    "way/704282048": ((4641.730, -9940.200), (0.0, 1.0), 0.0),
}

# Native tree plans (0 GLB bytes!). Pure conifer grove in Kiefernwaeldchen; Dense broadleaf valley floor & slopes.
TREE_PLAN = {
    "nw_west": [
        ((3604.0, 4076.0, -10096.0, -9504.0), 52, 731, ("linden", "birch", "oak", "linden", "birch")),
        ((3604.0, 4076.0, -10096.0, -9504.0), 24, 7315, ("linden", "birch", "oak")),
        ((3604.0, 4076.0, -10096.0, -9504.0), 10, 7318, ("linden", "oak", "birch")),
        ((3604.0, 4076.0, -10096.0, -9504.0), 5, 7321, ("linden", "oak", "birch")),
    ],
    "nw_east": [
        # Kiefernwaeldchen pure pine/conifer grove (meadow north-east of S-Bahn stop)
        ((4126.0, 4394.0, -9900.0, -9540.0), 68, 741, ("conifer",)),
        ((4126.0, 4394.0, -9900.0, -9540.0), 28, 7411, ("conifer",)),
        ((4084.0, 4396.0, -10096.0, -9504.0), 22, 742, ("linden", "birch", "oak")),
        ((4084.0, 4396.0, -10096.0, -9504.0), 14, 7425, ("linden", "birch", "oak")),
        ((4084.0, 4396.0, -10096.0, -9504.0), 8, 7428, ("linden", "birch", "oak")),
        ((4084.0, 4396.0, -10096.0, -9504.0), 5, 7431, ("linden", "birch", "oak")),
    ],
    "sw_north": [
        # Geilebachtal upper slopes (west + lower valley)
        ((4084.0, 4396.0, -9496.0, -9154.0), 78, 751, ("oak", "linden", "birch", "oak", "linden")),
        ((4084.0, 4396.0, -9496.0, -9154.0), 22, 7512, ("birch", "oak", "linden")),
        ((3604.0, 4078.0, -9496.0, -9154.0), 26, 752, ("linden", "birch", "oak", "linden")),
        ((3604.0, 4078.0, -9496.0, -9154.0), 14, 7525, ("linden", "birch", "oak")),
        ((3604.0, 4078.0, -9496.0, -9154.0), 10, 7528, ("linden", "birch", "oak")),
        ((3604.0, 4078.0, -9496.0, -9154.0), 5, 7531, ("linden", "birch", "oak")),
    ],
    "sw_mid": [
        # Geilebachtal valley floor & south slope (x 4084-4396)
        ((4084.0, 4396.0, -9146.0, -8994.0), 72, 761, ("oak", "linden", "birch", "oak", "linden", "birch")),
        ((4084.0, 4396.0, -9146.0, -8994.0), 24, 7612, ("oak", "linden", "birch")),
        ((3604.0, 4078.0, -9146.0, -8994.0), 28, 762, ("linden", "birch", "oak", "linden")),
        ((3604.0, 4078.0, -9146.0, -8994.0), 14, 7625, ("linden", "birch", "oak")),
        ((3604.0, 4078.0, -9146.0, -8994.0), 10, 7628, ("linden", "birch", "oak")),
        ((3604.0, 4078.0, -9146.0, -8994.0), 5, 7631, ("linden", "birch", "oak")),
    ],
    "sw_terraces": [
        # Geilebachtal lower valley (x 4084-4396) + residential street trees west
        ((4084.0, 4396.0, -8986.0, -8849.0), 58, 763, ("oak", "linden", "birch", "oak", "linden")),
        ((4084.0, 4396.0, -8986.0, -8849.0), 22, 7632, ("oak", "birch", "linden")),
        ((3604.0, 4078.0, -8986.0, -8849.0), 30, 764, ("linden", "birch", "oak", "linden")),
        ((3604.0, 4078.0, -8986.0, -8849.0), 16, 7645, ("linden", "birch", "oak")),
        ((3604.0, 4078.0, -8986.0, -8849.0), 10, 7648, ("linden", "birch", "oak")),
        ((3604.0, 4078.0, -8986.0, -8849.0), 5, 7651, ("linden", "birch", "oak")),
    ],
    "sw_south": [
        ((3860.0, 4035.0, -8800.0, -8638.0), 22, 771, ("linden", "oak", "birch", "linden")),
        ((3604.0, 4396.0, -8841.0, -8604.0), 44, 772, ("linden", "birch", "oak", "linden", "birch")),
        ((3860.0, 4035.0, -8800.0, -8638.0), 14, 7715, ("linden", "oak", "birch")),
        ((3604.0, 4396.0, -8841.0, -8604.0), 24, 7725, ("linden", "birch", "oak")),
        ((3604.0, 4396.0, -8841.0, -8604.0), 14, 7728, ("linden", "birch", "oak")),
        ((3604.0, 4396.0, -8841.0, -8604.0), 5, 7731, ("linden", "birch", "oak")),
    ],
    "east_north": [
        ((4530.0, 5005.0, -9780.0, -9350.0), 42, 782, ("linden", "oak", "birch", "conifer", "oak")),
        ((4404.0, 5196.0, -10096.0, -9349.0), 42, 784, ("linden", "oak", "birch", "linden", "oak")),
        ((4530.0, 5010.0, -9780.0, -9358.0), 24, 7822, ("linden", "oak", "birch")),
        ((4404.0, 5196.0, -10096.0, -9349.0), 18, 7845, ("linden", "oak", "birch")),
        ((4404.0, 5196.0, -10096.0, -9349.0), 10, 7848, ("linden", "oak", "birch")),
        ((4404.0, 5196.0, -10096.0, -9349.0), 5, 7851, ("linden", "oak", "birch")),
    ],
    "east_south": [
        # Dense broadleaf Geilebachtal canopy east (x 4406-4570, z -9320..-8890) + south yards
        ((4406.0, 4575.0, -9318.0, -8900.0), 76, 781, ("oak", "linden", "birch", "oak", "linden", "birch")),
        ((4406.0, 4575.0, -9318.0, -8900.0), 28, 7812, ("oak", "linden", "birch")),
        ((4730.0, 5194.0, -9290.0, -8615.0), 34, 783, ("birch", "oak", "linden", "birch")),
        ((4730.0, 5194.0, -9290.0, -8615.0), 16, 7835, ("birch", "oak", "linden")),
        ((4730.0, 5194.0, -9290.0, -8615.0), 12, 7838, ("birch", "oak", "linden")),
        ((4730.0, 5194.0, -9290.0, -8615.0), 5, 7841, ("birch", "oak", "linden")),
    ],
}

LOT_CARS = {
    "nw_west": [(3749.0, -9852.0, 0.25, "sedan"), (3775.0, -9619.0, 0.0, "wagon")],
    "nw_east": [(4247.0, -9634.0, 0.8, "sedan"), (4364.0, -9650.0, 0.0, "wagon"), (4262.0, -9660.0, 0.8, "sedan")],
    "sw_north": [(3912.0, -9398.0, 0.2, "sedan")],
    "sw_mid": [(4396.0, -9043.0, 1.2, "sedan")],
    "sw_terraces": [(4380.0, -8925.0, 1.2, "wagon"), (3720.0, -8932.0, 0.0, "sedan")],
    "sw_south": [(3770.0, -8786.0, 0.05, "sedan"), (3720.0, -8787.0, 0.05, "wagon"),
                 (4332.0, -8653.0, 1.1, "sedan"), (4046.0, -8677.0, 0.1, "wagon")],
    "east_north": [(4626.0, -9634.0, 0.3, "sedan"), (4651.0, -9430.0, 1.2, "sedan"),
                   (5005.0, -9822.0, 0.1, "van"), (4726.0, -9540.0, 1.5, "sedan")],
    "east_south": [(4705.0, -9302.0, 0.2, "wagon"), (5185.0, -9155.0, 1.4, "van"),
                   (5115.0, -8868.0, 0.2, "sedan")],
}


def add_extra_crosswalks(scene, gt_fsb, coords):
    n = 0
    for wx, wz in coords:
        if add_crosswalk_safe(scene, gt_fsb, wx, wz, width=2.8):
            n += 1
    return n


def add_letterbox_cluster(scene, pos_xz, yaw_deg=0.0, clear_r=0.85):
    """Compact German row of yellow Briefkaesten on steel posts (4 dark slots, ~68 verts)."""
    if not _mesh_room(scene, 70):
        return False
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=0.42)
    if spot is None:
        return False
    px, pz = spot
    gy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
    rad = math.radians(float(yaw_deg))
    cs, sn = math.cos(rad), math.sin(rad)
    # main yellow housing (4 boxes) + 2 galvanized posts buried below grade
    add_oriented_box(scene, px, gy + 1.02, pz, 1.52, 0.44, 0.34, rad, "LetterYellowDE", uv_s=1.0, top=True, bottom=False)
    for sgn in (-0.58, 0.58):
        lx, lz = px + cs * sgn, pz + sn * sgn
        add_oriented_box(scene, lx, gy + 0.44, lz, 0.07, 1.12, 0.07, rad, "GalvSteelDE", uv_s=1.0, top=False, bottom=False)
    # 4 letter slots on the -Z local face (world normal (sn, 0, -cs))
    for k in range(4):
        lx0 = -0.57 + k * 0.38 - 0.13
        lx1 = lx0 + 0.26
        def Q(lx, y):
            return (px + lx * cs + 0.176 * sn, y, pz + lx * sn - 0.176 * cs)
        emit_quad_facing(scene, [Q(lx0, gy + 1.03), Q(lx1, gy + 1.03), Q(lx1, gy + 1.115), Q(lx0, gy + 1.115)],
                         (sn, 0.0, -cs), "LetterSlotDE", uv_scale=2.0)
    return True


PARKING_METERS = {
    # Cycle 11: verified clear solar Parkscheinautomaten on corridors (780 v each)
    "sw_north": [(4028.0, -9252.0, 0.0)],
    "sw_mid": [(3950.0, -9076.0, 1.57)],
    "east_south": [(5144.0, -9090.0, 1.57), (4708.0, -9306.0, 0.2)],
}
CORRIDOR_PLANTERS = {
    # Cycle 8: 29 verified clear concrete planters w/ shrubs along main corridors & industrial forecourts
    "nw_west": [(3876.0, -9782.0, 0.3), (3924.0, -9972.0, 0.0), (3918.0, -9942.0, 0.0)],
    "nw_east": [(4196.0, -9732.0, 0.5), (4338.0, -9668.0, 2.9), (4300.0, -9700.0, 0.2), (4334.0, -9664.0, 2.9)],
    "sw_north": [(4014.0, -9226.0, 0.0), (3860.0, -9208.0, 0.4), (4132.0, -9416.0, 0.0)],
    "sw_mid": [(4208.0, -9016.0, 0.4), (3936.0, -9068.0, 1.57), (3780.0, -9040.0, 0.0), (3962.0, -9086.0, 1.57)],
    "sw_terraces": [(3894.0, -8924.0, 0.0), (4166.0, -8928.0, 1.57), (4210.0, -8945.0, 0.6), (3912.0, -8942.0, 0.0)],
    "sw_south": [(3724.0, -8788.0, 0.3), (3896.0, -8708.0, 0.0), (3852.0, -8680.0, 0.2), (3872.0, -8696.0, 0.3)],
    "east_north": [(4822.0, -9668.0, 2.8), (4666.0, -9638.0, 0.2), (4562.0, -9638.0, 0.0), (4720.0, -9540.0, 0.0), (4600.0, -9652.0, 0.0)],
    "east_south": [(5102.0, -9082.0, 0.0), (5140.0, -9096.0, 1.57), (4704.0, -9300.0, 0.2), (5112.0, -9072.0, 0.0)],
}


def add_streetscape(scene, key, rect, gt_fsb, placed_trees_existing):
    fp = footprints_dummy()
    # ---- Cycle 4 budget model: building verts already in mesh; reserve lamp rows; dedicated sidewalk budget ----
    bld_v = len(scene.mesh.verts)
    sc_cap = CAP_VERTS.get(key, 43000) - 600
    lamp_res = LAMP_RES.get(key, 1000)
    sc_cap_eff = sc_cap - lamp_res
    scene._ks_extra_cap = sc_cap_eff
    valley = key in ("sw_north", "sw_mid", "sw_terraces", "east_south")
    sw_budget = SW_BUDGET_V5.get(key, SW_BUDGET.get(key, 9000))
    car_res = CAR_RES.get(key, 5600)
    apron_cap = min(bld_v + sw_budget, sc_cap_eff - car_res - PROP_RES - 150)
    scene._ks_extra_cap = sc_cap_eff - car_res
    scene._ks_extra_base = sc_cap_eff
    n_ap, n_raised, n_flush = add_road_sidewalk_aprons(
        scene, gt_fsb, rect, max_runs=APRONS_PER_BLOCK.get(key, 14), width=2.35, max_vcap=apron_cap
    )

    n_creek = 0
    n_bridge = 0
    n_cw = 0
    n_fence = 0
    n_rack = 0
    n_letter = 0
    n_h = 0
    n_manual_h = 0
    n_c = 0

    # ===================== NW WEST =====================
    if key == "nw_west":
        # Bus stop Zum Feldlager: upgraded glazed shelter + fascia + departure board
        for pos, yaw in [((3936.5, -9959.5), 1.4), ((3888.8, -9960.8), 3.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.45,
                                 foot_r=0.6, embed=0.10, yaw=yaw, with_timetable=True, with_bin=True, add_collider=False)
        add_upgraded_shelter(scene, (3940.5, -9956.5), yaw_deg=-45.0, bays=2,
                             stop_name="ZUM FELDLAGER", route_text="10  107  RT4")
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3780.0, -9802.0),
                             clear_r=1.4, max_relief=0.32, foot_r=1.0, embed=0.10, yaw=0.2, with_shrub=True, seed=11, add_collider=False)
        # Front-garden rail fences along residential lanes (validated in-rect)
        for p0, p1 in [((3862.7, -9552.9), (3867.4, -9558.1)), ((3898.9, -9592.5), (3903.6, -9597.7)),
                       ((3921.7, -9617.5), (3917.0, -9612.3)), ((3792.0, -9762.0), (3804.0, -9762.0)),
                       ((3944.0, -9904.0), (3956.0, -9904.0))]:
            if add_front_garden_fence(scene, p0, p1):
                n_fence += 1
        for bp, by in [((3932.0, -9948.0), 0.0), ((3744.0, -9762.0), 1.57), ((3844.0, -9864.0), 0.2), ((3790.0, -9786.0), 0.0)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(3838.0, -9880.0), (3955.4, -9948.1)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        # Trimmed privet hedges in front gardens (8 m segments)
        for seg, sd in [([(3705.0, -9958.0), (3713.0, -9958.0)], 21), ([(3800.0, -9905.0), (3808.0, -9905.0)], 22),
                        ([(3906.0, -9682.0), (3914.0, -9682.0)], 24), ([(3838.0, -9732.0), (3845.0, -9732.0)], 25),
                        ([(3637.4, -9976.3), (3632.5, -9974.8)], 26), ([(3820.0, -9672.5), (3822.7, -9668.1)], 27),
                        ([(3718.9, -9607.3), (3724.0, -9607.3)], 41), ([(3710.4, -9884.6), (3715.5, -9884.6)], 42)]:
            if add_short_hedge(scene, seg, height=1.10, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        for sx, sz, sy, code in [(3950.0, -9952.0, 0.0, "Z205"), (3880.0, -9942.0, 3.14, "Z274-30"),
                                 (3797.0, -9842.0, 1.57, "Z205"), (3868.0, -9792.0, 0.0, "Z274-30"),
                                 (3754.0, -9690.0, 3.14, "Z205")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(3925.9, -9628.0), (3834.0, -9681.9), (3849.5, -9587.2),
                                                     (3850.0, -9810.8), (3972.8, -9679.6),
                                                     (3839.7, -9889.9), (3974.9, -9681.8), (3818.0, -9862.6),
                                                     (3894.5, -9994.7), (3800.0, -10060.0)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 3), 811, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 4), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== NW EAST (Jungfernkopf S-Bahn) =====================
    elif key == "nw_east":
        for plat in gt_fsb.get("stops", {}).get("platforms", []):
            pts = plat.get("pts") or []
            if len(pts) < 4:
                continue
            try:
                corners, met = kbk.oriented_rect_from_poly(pts)
            except Exception:
                continue
            if met["length"] < 25.0:
                continue
            if not _mesh_room(scene, 1900):
                continue
            n_pl = add_platform(scene, corners, top_off=0.22)
            print(f"  platform len={met['length']:.1f} w={met['width']:.1f} segs={n_pl}")
        # Cycle 5: 4-bay glazed shelter + paver apron is built on the real OSM roof footprint
        # (way/443163415 at 4327.42,-9654.07) in the building loop above; keep NVV stop pylons here.
        for pos, yaw in [((4312.2, -9687.1), 2.9), ((4316.8, -9664.6), 0.2)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.45,
                                 foot_r=0.6, embed=0.10, yaw=yaw, with_timetable=True, with_bin=True, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4310.0, -9692.0),
                             clear_r=1.5, max_relief=0.42, foot_r=1.1, embed=0.08, yaw=2.9, length=1.8, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4326.0, -9672.0),
                             clear_r=1.4, max_relief=0.32, foot_r=1.0, embed=0.10, yaw=0.2, with_shrub=True, seed=13, add_collider=False)
        track_a = [(4165.5, -9551.3), (4177.9, -9560.8), (4218.9, -9592.0), (4250.9, -9618.4),
                   (4276.6, -9642.1), (4296.1, -9660.2), (4305.6, -9669.5), (4328.5, -9693.2)]
        track_b = [(4167.9, -9548.5), (4180.1, -9557.6), (4221.5, -9588.9), (4253.9, -9615.8),
                   (4279.5, -9639.4), (4300.4, -9658.8), (4309.1, -9667.6), (4330.8, -9691.1),
                   (4364.6, -9730.3), (4383.3, -9754.9)]
        add_catenary_wire_path(scene, track_a, height=6.05)
        add_catenary_wire_path(scene, track_b, height=6.05)
        # Cycle 10: first mast moved 4232,-9597 -> 4250,-9610 (was 7 m in front of sv_commons_08 camera)
        for mp, myaw in [((4250.0, -9610.0), -40.0), ((4266.0, -9625.0), -40.0),
                         ((4302.0, -9676.0), -40.0), ((4246.0, -9630.0), 45.0), ((4370.0, -9740.0), -40.0)]:
            add_catenary_mast(scene, mp, arm_yaw_deg=myaw, height=8.6, arm_len=3.6)
        for p0, p1 in [((4340.8, -9669.1), (4347.4, -9666.7)), ((4362.0, -9651.2), (4368.8, -9649.2)),
                       ((4387.5, -9644.0), (4394.3, -9642.4)), ((4292.2, -9693.2), (4296.6, -9698.5)),
                       ((4315.6, -9708.3), (4320.1, -9713.6))]:
            if add_front_garden_fence(scene, p0, p1):
                n_fence += 1
        for bp, by in [((4185.9, -9610.7), 0.0), ((4330.0, -9674.0), 2.9), ((4312.0, -9670.0), 2.9)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(4160.8, -9613.6), (4332.6, -9728.5), (4210.0, -9700.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        for seg, sd in [([(4330.0, -9660.0), (4330.0, -9668.0)], 27), ([(4198.0, -9718.0), (4206.0, -9718.0)], 28),
                        ([(4128.0, -9624.0), (4136.0, -9624.0)], 29),
                        ([(4232.4, -9677.4), (4230.8, -9672.5)], 31), ([(4145.8, -9672.6), (4151.0, -9672.2)], 32),
                        ([(4117.1, -9902.7), (4122.0, -9902.0)], 43), ([(4121.5, -9522.2), (4126.2, -9520.0)], 44)]:
            if add_short_hedge(scene, seg, height=1.10, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        for sx, sz, sy, code in [(4346.0, -9690.0, 1.57, "Z205"), (4166.0, -9744.0, 3.14, "Z274-30"),
                                 (4242.0, -9790.0, 0.0, "Z205"), (4306.6, -9676.0, 0.0, "Z350")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        # Kiefernwaeldchen woodland meadow footpath along pine grove + mossy boulders
        _add_woodland_path(scene, [(4186.0, -9582.0), (4228.0, -9652.0), (4272.0, -9720.0),
                                   (4314.0, -9778.0), (4358.0, -9816.0)], width=1.45)
        add_boulder_cluster(scene, 4258.0, -9666.0, n=3, r_spread=2.6, seed=711)
        add_boulder_cluster(scene, 4304.0, -9748.0, n=3, r_spread=2.5, seed=712)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(4315.3, -9713.9), (4387.8, -9649.1), (4155.0, -9623.6),
                                                     (4263.1, -9708.6), (4360.1, -10017.2),
                                                     (4360.5, -9656.4), (4318.9, -9718.8), (4363.4, -10067.5),
                                                     (4361.2, -10034.9), (4259.7, -10081.3), (4139.5, -9633.6),
                                                     (4250.0, -9700.0)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 3), 813, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 6), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== SW NORTH (Geilebachtal upper valley) =====================
    elif key == "sw_north":
        # Geilebachtal brook: continuous 113-station main reach + upper bowl + bridge link (155 stations)
        if _mesh_room(scene, 500):
            bcap = min(len(scene.mesh.verts) + 3950, sc_cap_eff - 300)
            n_creek += add_geilebach_brook(scene, [(3938.0, -9342.0), (3956.0, -9336.0), (3978.0, -9335.0), (4004.0, -9336.0),
                                                   (4032.0, -9334.0), (4060.0, -9342.0), (4090.0, -9358.0), (4112.0, -9312.0),
                                                   (4138.0, -9264.0), (4150.0, -9232.0), (4170.0, -9230.0), (4200.0, -9192.0),
                                                   (4230.0, -9166.0), (4255.0, -9156.0), (4272.0, -9158.0), (4285.0, -9158.0),
                                                   (4294.0, -9152.0)], bank_w=1.55, bed_w=1.15, seed=73, budget=bcap)
            n_creek += add_geilebach_brook(scene, [(3790.0, -9430.0), (3820.0, -9426.0), (3846.0, -9420.0),
                                                   (3872.0, -9412.0), (3898.0, -9396.0), (3912.0, -9382.0),
                                                   (3922.0, -9370.0), (3932.0, -9355.0), (3938.0, -9342.0)],
                                           bank_w=1.55, bed_w=1.15, seed=74, budget=bcap)
        n_bridge += add_wooden_boardwalk(scene, [(3845.1, -9424.4), (3842.9, -9417.1)], width=1.5, deck_h=0.14)
        n_bridge += add_wooden_boardwalk(scene, [(4162.4, -9234.6), (4161.6, -9227.0)], width=1.5, deck_h=0.14)
        _add_woodland_path(scene, [(4088.0, -9352.0), (4120.0, -9290.0), (4158.0, -9238.0),
                                   (4204.0, -9196.0), (4240.0, -9164.0), (4290.0, -9153.0)], width=1.65)
        _add_woodland_path(scene, [(3820.0, -9424.0), (3850.0, -9416.0), (3880.0, -9402.0), (3904.0, -9384.0)], width=1.55)
        add_boulder_cluster(scene, 3846.0, -9420.0, n=3, r_spread=2.8, seed=730)
        add_boulder_cluster(scene, 4090.0, -9352.0, n=3, r_spread=3.0, seed=731)
        add_boulder_cluster(scene, 4148.0, -9250.0, n=3, r_spread=3.0, seed=732)
        add_boulder_cluster(scene, 4210.0, -9188.0, n=3, r_spread=2.8, seed=733)
        # Cycle 5: wire-mesh meadow paddock enclosure + gate + understory + footpath spur seen from commons_09
        for p0, p1 in [((4150.5, -9165.5), (4172.5, -9181.5)), ((4172.5, -9181.5), (4188.0, -9168.5)),
                       ((4188.0, -9168.5), (4166.0, -9154.0))]:
            if add_chainlink_yard_fence(scene, p0, p1, height=1.25, max_len=22.0):
                n_fence += 1
        if add_industrial_gate(scene, (4180.2, -9175.0), yaw_deg=40.0, width=3.0, height=1.35):
            n_fence += 1
        for seg, sd in [([(4152.0, -9178.0), (4164.0, -9186.0)], 911), ([(4164.0, -9186.0), (4156.0, -9192.0)], 912),
                        ([(4174.0, -9176.0), (4182.0, -9182.0)], 913)]:
            if add_short_hedge(scene, seg, height=1.55, width=1.08, seed=sd, clear_m=1.35, max_len=5.8): n_manual_h += 1
        _add_woodland_path(scene, [(4148.0, -9158.0), (4162.0, -9156.0), (4178.0, -9152.0), (4194.0, -9146.0)], width=1.55)
        _add_woodland_path(scene, [(4160.0, -9182.0), (4172.0, -9190.0), (4184.0, -9196.0)], width=1.55)
        add_boulder_cluster(scene, 4158.0, -9184.0, n=3, r_spread=2.4, seed=960)
        add_boulder_cluster(scene, 4178.0, -9178.0, n=3, r_spread=2.4, seed=961)
        # Wild slope understory shrubs along Geilebachtal rim (validated in-rect segments)
        for seg, sd in [([(4118.0, -9242.0), (4142.0, -9226.0)], 321), ([(4176.0, -9200.0), (4202.0, -9182.0)], 322),
                        ([(4094.0, -9306.0), (4114.0, -9278.0)], 326)]:
            if add_short_hedge(scene, seg, height=1.65, width=1.15, seed=sd, clear_m=1.35, max_len=5.8): n_manual_h += 1
        for seg, sd in [([(4090.0, -9320.0), (4098.0, -9320.0)], 33), ([(4190.0, -9480.0), (4198.0, -9480.0)], 34),
                        ([(4120.0, -9404.0), (4128.0, -9404.0)], 37),
                        ([(4051.5, -9269.0), (4055.3, -9265.4)], 38), ([(4076.1, -9426.1), (4070.9, -9425.6)], 39),
                        ([(3811.2, -9203.2), (3816.1, -9201.3)], 45), ([(3936.3, -9211.6), (3932.3, -9208.3)], 46)]:
            if add_short_hedge(scene, seg, height=1.10, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        for p0, p1 in [((4271.9, -9486.1), (4278.1, -9482.8)), ((4292.3, -9464.7), (4298.5, -9461.4)),
                       ((4317.2, -9451.5), (4323.4, -9448.2)), ((4341.9, -9438.6), (4347.9, -9435.0)),
                       ((4012.0, -9288.0), (4024.0, -9288.0)), ((4106.0, -9352.0), (4118.0, -9352.0))]:
            if add_front_garden_fence(scene, p0, p1):
                n_fence += 1
        for bp, by in [((3655.9, -9257.7), 0.0), ((3729.3, -9283.7), 1.57), ((4131.1, -9410.7), 1.57), ((4056.0, -9262.0), 0.0)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(3712.3, -9272.3), (4310.7, -9453.5), (4026.0, -9246.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        if add_bike_rack(scene, (3872.0, -9222.0), yaw_deg=0.0):
            n_rack += 1
        for sx, sz, sy, code in [(4022.0, -9214.0, 0.0, "Z205"), (4148.0, -9210.0, 1.57, "Z274-30"),
                                 (4236.0, -9388.0, 3.14, "Z205"), (4072.0, -9436.0, 0.0, "Z274-30"),
                                 (4308.0, -9198.0, 1.57, "Z205")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(4309.8, -9460.1), (4363.5, -9428.5), (3808.3, -9199.8),
                                                     (3722.4, -9277.1), (4375.8, -9298.0), (4291.2, -9470.0),
                                                     (4328.4, -9450.3), (4355.4, -9434.6),
                                                     (3719.4, -9246.9), (3746.2, -9308.0),
                                                     (3717.0, -9311.5), (3650.6, -9254.5), (3920.3, -9169.9),
                                                     (3710.5, -9278.5), (3814.4, -9158.5), (3656.4, -9301.8),
                                                     (3630.4, -9289.2), (3625.8, -9183.1)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 2), 821, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 4), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== SW MID (Geilebachtal valley floor) =====================
    elif key == "sw_mid":
        if _mesh_room(scene, 400):
            n_creek += add_geilebach_brook(scene, [(4258.0, -9145.0), (4276.0, -9143.0), (4292.0, -9144.0), (4304.0, -9148.0),
                                                   (4312.0, -9142.0), (4326.0, -9138.0), (4340.0, -9145.0), (4354.0, -9145.0),
                                                   (4366.0, -9136.0), (4382.0, -9131.0), (4398.0, -9126.0)],
                                           bank_w=1.55, bed_w=1.15, seed=75, budget=min(len(scene.mesh.verts) + 920, sc_cap_eff - 300))
        n_bridge += add_wooden_boardwalk(scene, [(4354.0, -9148.0), (4354.0, -9141.0)], width=1.5, deck_h=0.14)
        _add_woodland_path(scene, [(4260.0, -9132.0), (4284.0, -9128.0), (4310.0, -9124.0),
                                   (4338.0, -9128.0), (4368.0, -9118.0), (4394.0, -9112.0)], width=1.65)
        _add_woodland_path(scene, [(4318.0, -9120.0), (4340.0, -9122.0), (4370.0, -9112.0), (4390.0, -9106.0)], width=1.45)
        add_boulder_cluster(scene, 4342.0, -9138.0, n=3, r_spread=2.8, seed=741)
        add_boulder_cluster(scene, 4290.0, -9136.0, n=3, r_spread=2.6, seed=742)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3918.0, -9008.0),
                             clear_r=1.4, max_relief=0.32, foot_r=1.0, embed=0.10, yaw=0.5, with_shrub=True, seed=44, add_collider=False)
        for seg, sd in [([(4108.0, -9084.0), (4130.0, -9076.0)], 531), ([(4164.0, -9080.0), (4192.0, -9082.0)], 532),
                        ([(4068.0, -9038.0), (4092.0, -9022.0)], 536)]:
            if add_short_hedge(scene, seg, height=1.60, width=1.12, seed=sd, clear_m=1.35, max_len=5.8): n_manual_h += 1
        for seg, sd in [([(4090.0, -9020.0), (4098.0, -9020.0)], 54), ([(3774.0, -9040.0), (3782.0, -9040.0)], 57),
                        ([(4048.0, -9042.0), (4056.0, -9042.0)], 58),
                        ([(3987.6, -9031.6), (3988.5, -9026.5)], 59), ([(4145.2, -9023.5), (4150.2, -9022.3)], 60),
                        ([(4054.0, -9037.4), (4056.5, -9032.8)], 67), ([(3683.6, -9014.0), (3678.5, -9013.5)], 68)]:
            if add_short_hedge(scene, seg, height=1.10, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        for p0, p1 in [((3984.8, -8998.1), (3984.0, -9005.0)), ((3976.5, -8997.0), (3975.6, -9004.0)),
                       ((3980.5, -9025.1), (3978.8, -9031.9)), ((3971.4, -9022.8), (3969.7, -9029.5)),
                       ((4098.0, -9002.3), (4097.4, -9009.3))]:
            if add_front_garden_fence(scene, p0, p1):
                n_fence += 1
        for bp, by in [((3969.3, -9078.3), 0.0), ((3724.7, -9115.0), 1.57), ((4098.1, -9012.7), 0.0), ((3990.0, -9104.0), 1.57)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(4258.1, -9060.4), (3927.8, -9065.1), (3948.0, -9082.0), (3996.0, -9108.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        if add_bike_rack(scene, (4226.0, -9032.0), yaw_deg=0.0):
            n_rack += 1
        for sx, sz, sy, code in [(3900.0, -9028.0, 0.0, "Z205"), (4052.0, -8926.0, 3.14, "Z274-30"),
                                 (4202.0, -9014.0, 1.57, "Z205"), (3820.0, -9002.0, 0.0, "Z274-30")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(4207.8, -9071.1), (4306.8, -9057.3), (4096.1, -9110.3),
                                                     (3942.6, -9064.4), (3774.3, -9137.0), (4177.5, -9112.3),
                                                     (4214.4, -9110.8), (4317.1, -9056.7), (4277.4, -9061.4),
                                                     (3783.0, -9095.2), (4086.3, -9108.9), (3764.1, -9125.1),
                                                     (4128.1, -9113.0), (3800.0, -9060.0)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 4), 822, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 6), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== SW TERRACES =====================
    elif key == "sw_terraces":
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4170.0, -8912.0),
                             clear_r=1.4, max_relief=0.34, foot_r=1.0, embed=0.10, yaw=0.4, with_shrub=True, seed=45, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4282.0, -8910.0),
                             clear_r=1.5, max_relief=0.45, foot_r=1.1, embed=0.08, yaw=0.9, length=1.8, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_glass_recycling_bank, (3882.0, -8942.0),
                             clear_r=1.6, max_relief=0.4, foot_r=1.1, embed=0.10, yaw=0.3, add_collider=False)
        _add_woodland_path(scene, [(4360.0, -8975.0), (4378.0, -8950.0), (4386.0, -8925.0),
                                   (4370.0, -8900.0), (4340.0, -8880.0)], width=1.65)
        _add_woodland_path(scene, [(4360.0, -8975.0), (4382.0, -8968.0), (4394.0, -8952.0)], width=1.50)
        _add_woodland_path(scene, [(4340.0, -8880.0), (4362.0, -8872.0), (4380.0, -8860.0)], width=1.50)
        add_boulder_cluster(scene, 4368.0, -8935.0, n=3, r_spread=2.6, seed=751)
        add_boulder_cluster(scene, 4382.0, -8958.0, n=3, r_spread=2.4, seed=971)
        add_boulder_cluster(scene, 4372.0, -8880.0, n=3, r_spread=2.4, seed=972)
        for seg, sd in [([(4352.0, -8952.0), (4368.0, -8940.0)], 771), ([(4376.0, -8922.0), (4390.0, -8908.0)], 772)]:
            if add_short_hedge(scene, seg, height=1.55, width=1.08, seed=sd, clear_m=1.35, max_len=5.8): n_manual_h += 1
        for seg, sd in [([(4142.0, -8966.0), (4168.0, -8960.0)], 631), ([(4212.0, -8968.0), (4244.0, -8958.0)], 632),
                        ([(4286.0, -8958.0), (4318.0, -8942.0)], 633)]:
            if add_short_hedge(scene, seg, height=1.58, width=1.10, seed=sd, clear_m=1.35, max_len=5.8): n_manual_h += 1
        for seg, sd in [([(3836.0, -8978.0), (3844.0, -8978.0)], 61), ([(3962.0, -8942.0), (3970.0, -8942.0)], 62),
                        ([(4082.0, -8930.0), (4090.0, -8930.0)], 63), ([(4212.0, -8896.0), (4220.0, -8896.0)], 64),
                        ([(4070.4, -8934.3), (4069.3, -8929.2)], 65), ([(3919.8, -8938.9), (3924.9, -8937.8)], 66),
                        ([(3761.3, -8973.8), (3756.4, -8971.9)], 69), ([(3717.6, -8914.7), (3722.8, -8914.5)], 70)]:
            if add_short_hedge(scene, seg, height=1.10, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        for p0, p1 in [((3986.6, -8870.8), (3986.9, -8877.8)), ((3976.2, -8871.2), (3976.5, -8878.2)),
                       ((3979.4, -8924.0), (3979.7, -8931.0)), ((4092.7, -8856.7), (4093.0, -8863.7)),
                       ((3776.0, -8962.0), (3788.0, -8962.0))]:
            if add_front_garden_fence(scene, p0, p1):
                n_fence += 1
        for bp, by in [((3872.0, -8936.0), 0.0), ((4158.0, -8898.0), 1.57), ((3919.3, -8874.8), 0.0), ((3910.0, -8950.0), 0.0)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(4084.4, -8889.0), (3787.2, -8947.2), (3902.0, -8932.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        for sx, sz, sy, code in [(3920.0, -8942.0, 0.0, "Z205"), (4120.0, -8912.0, 3.14, "Z274-30"),
                                 (4268.0, -8912.0, 1.57, "Z205"), (3812.0, -8978.0, 0.0, "Z274-30")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(3794.7, -8875.1), (3748.7, -8877.5), (4048.4, -8862.6),
                                                     (3897.1, -8906.0), (3657.3, -8882.4), (3944.6, -8867.7),
                                                     (3906.8, -8972.7), (4090.3, -8897.9), (4090.1, -8891.6),
                                                     (3777.5, -8876.0), (3719.9, -8879.0), (3696.4, -8966.4),
                                                     (3959.9, -8866.9), (3917.2, -8869.2), (3805.9, -8863.1)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 0), 823, max_len=5.8, budget=1150)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 5), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=2)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== SW SOUTH (Aldi / tegut / P.-Gerhardt-Kirche) =====================
    elif key == "sw_south":
        for pos, yaw in [((3852.2, -8648.0), 0.3), ((3860.9, -8669.1), 3.4)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.45,
                                 foot_r=0.6, embed=0.10, yaw=yaw, with_timetable=True, with_bin=True, add_collider=False)
        add_upgraded_shelter(scene, (3850.6, -8654.6), yaw_deg=105.0, bays=2,
                             stop_name="P.-GERHARDT-KIRCHE", route_text="10  12  15")
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (3864.0, -8684.0),
                             clear_r=1.4, max_relief=0.4, foot_r=1.1, embed=0.08, yaw=5.4, length=1.8, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3762.0, -8838.0),
                             clear_r=1.4, max_relief=0.3, foot_r=1.0, embed=0.10, yaw=0.0, with_shrub=True, seed=41, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (3748.0, -8842.0),
                             clear_r=1.1, max_relief=0.4, foot_r=0.6, embed=0.10, yaw=0.4, with_shrub=False, seed=42, add_collider=False)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (4009.0, -8706.0),
                             clear_r=1.3, max_relief=0.34, foot_r=1.0, embed=0.10, yaw=0.2, with_shrub=True, seed=43, add_collider=False)
        for p0, p1 in [((3652.3, -8634.5), (3651.4, -8641.5)), ((3657.2, -8662.5), (3656.3, -8669.5)),
                       ((3648.9, -8661.5), (3648.0, -8668.4)), ((3816.0, -8832.0), (3828.0, -8832.0)),
                       ((3912.0, -8840.0), (3924.0, -8840.0))]:
            if add_front_garden_fence(scene, p0, p1):
                n_fence += 1
        for bp, by in [((3734.0, -8768.0), 0.0), ((3648.2, -8660.1), 0.0), ((4093.1, -8829.8), 1.57), ((3736.0, -8796.0), 0.0)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(3643.8, -8681.0), (3798.2, -8775.6), (3990.0, -8630.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        for seg, sd in [([(3870.0, -8810.0), (3878.0, -8810.0)], 51), ([(3890.0, -8700.0), (3898.0, -8700.0)], 52),
                        ([(3948.0, -8750.0), (3956.0, -8750.0)], 54), ([(3676.0, -8722.0), (3684.0, -8722.0)], 55),
                        ([(3992.0, -8742.0), (4000.0, -8742.0)], 56),
                        ([(3741.4, -8711.6), (3736.8, -8709.1)], 57), ([(3796.6, -8704.1), (3798.0, -8699.1)], 58),
                        ([(4266.0, -8783.8), (4262.0, -8780.5)], 71), ([(4203.6, -8705.7), (4204.9, -8700.7)], 72)]:
            if add_short_hedge(scene, seg, height=1.12, width=0.80, seed=sd, max_len=5.8): n_manual_h += 1
        for sx, sz, sy, code in [(3847.0, -8698.0, 0.0, "Z350"), (3858.0, -8664.0, 3.14, "Z205"),
                                 (3790.0, -8842.0, 1.57, "Z274-30"), (3726.0, -8766.0, 3.14, "Z274-30"),
                                 (3970.0, -8712.0, 0.0, "Z205"), (4014.0, -8704.0, 0.0, "Z205")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(3845.2, -8695.6), (3872.3, -8696.4), (3664.6, -8775.6),
                                                     (3845.8, -8672.8), (3766.5, -8718.6), (3765.0, -8654.8),
                                                     (3880.0, -8711.3), (3709.3, -8690.1), (3974.6, -8776.5),
                                                     (3712.4, -8642.5), (4034.9, -8670.3), (4375.2, -8797.6),
                                                     (3800.0, -8700.0), (3900.0, -8720.0),
                                                     (3950.0, -8680.0)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 4), 824, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 5), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== EAST NORTH (Gewerbe M-Hallen) =====================
    elif key == "east_north":
        add_upgraded_shelter(scene, (4832.0, -9682.0), yaw_deg=187.8, bays=2,
                             stop_name="BEI DEN WEIDENBAEUMEN", route_text="10  12  15  RT4")
        for pos, yaw in [((4825.0, -9682.4), 2.8)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=1.2, max_relief=0.45,
                                 foot_r=0.6, embed=0.10, yaw=yaw, with_timetable=True, with_bin=True, add_collider=False)
        for seg, sd in [([(4564.0, -9628.0), (4572.0, -9628.0)], 72), ([(4672.0, -9648.0), (4680.0, -9648.0)], 73),
                        ([(4772.0, -9460.0), (4780.0, -9460.0)], 74), ([(4926.0, -9528.0), (4934.0, -9528.0)], 75),
                        ([(4583.4, -9729.7), (4588.6, -9728.9)], 76), ([(4796.0, -9696.9), (4795.9, -9691.7)], 77),
                        ([(4505.2, -9682.6), (4500.0, -9682.0)], 78), ([(5170.0, -9605.2), (5175.2, -9604.8)], 79)]:
            if add_short_hedge(scene, seg, height=1.08, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        # Industrial yard chain-link fences + sliding gates
        for p0, p1 in [((4538.0, -9652.0), (4580.0, -9656.0)), ((4866.0, -9654.0), (4906.0, -9648.0)),
                       ((4622.0, -9800.0), (4662.0, -9804.0))]:
            if add_chainlink_yard_fence(scene, p0, p1, height=1.85):
                n_fence += 1
        for gp, gy in [((4636.0, -9654.0), 8.0), ((4856.0, -9652.0), 4.0)]:
            if add_industrial_gate(scene, gp, yaw_deg=gy, width=5.4, height=2.15):
                n_fence += 1
        for bp, by in [((4575.0, -9817.6), 0.0), ((4601.5, -9977.0), 0.0), ((4820.0, -9688.0), 1.57), ((4660.0, -9650.0), 0.0), ((4576.0, -9806.0), 0.0), ((4762.0, -9860.0), 0.0)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(4718.2, -9699.6), (4678.0, -9628.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        for sx, sz, sy, code in [(4654.0, -9622.0, 0.0, "Z205"), (4778.0, -9460.0, 3.14, "Z205"),
                                 (4820.0, -9700.0, 0.0, "Z350"), (4552.0, -9660.0, 1.57, "Z205")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(4635.5, -9414.8), (4621.8, -9369.5), (4454.5, -9942.7),
                                                     (4460.2, -9992.3), (4804.9, -9897.5), (4620.8, -9369.8),
                                                     (4640.5, -9538.8), (4592.4, -9533.8), (4546.9, -9530.5),
                                                     (4503.9, -9529.0), (4456.8, -9961.3), (4463.9, -10023.3),
                                                     (4800.9, -9708.1), (4755.7, -9706.1),
                                                     (5115.2, -9593.7), (5074.3, -9568.5), (5142.9, -9494.9),
                                                     (5146.6, -9417.8), (5000.8, -9375.4), (4679.0, -9754.5),
                                                     (4469.9, -10077.1), (4805.2, -9886.7),
                                                     (4469.7, -9526.9)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 3), 825, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 5), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # ===================== EAST SOUTH (Gueterbahnhof / Geilebachtal east) =====================
    elif key == "east_south":
        # Geilebachtal east brook reaches (validated in-rect) + trail-side bunker relic
        if _mesh_room(scene, 400):
            bcap = min(len(scene.mesh.verts) + 1150, sc_cap_eff - 300)
            n_creek += add_geilebach_brook(scene, [(4402.0, -9125.0), (4420.0, -9122.0), (4436.0, -9120.0), (4448.0, -9117.0)],
                                           bank_w=1.55, bed_w=1.15, seed=76, budget=bcap)
            n_creek += add_geilebach_brook(scene, [(4478.0, -9114.0), (4488.0, -9112.0), (4498.0, -9110.0), (4502.0, -9109.0)],
                                           bank_w=1.55, bed_w=1.15, seed=77, budget=bcap)
            n_creek += add_geilebach_brook(scene, [(4448.0, -9228.0), (4444.0, -9210.0), (4441.0, -9195.0), (4438.0, -9175.0),
                                                   (4435.0, -9155.0), (4434.0, -9140.0), (4438.0, -9126.0), (4442.0, -9120.0)],
                                           bank_w=1.55, bed_w=1.15, seed=78, budget=bcap)
        n_bridge += add_wooden_boardwalk(scene, [(4490.9, -9115.7), (4489.1, -9108.3)], width=1.5, deck_h=0.14)
        n_bridge += add_wooden_boardwalk(scene, [(4438.0, -9175.0), (4436.9, -9168.0)], width=1.45, deck_h=0.14)
        n_bridge += add_wooden_boardwalk(scene, [(4509.5, -9110.6), (4506.5, -9105.4)], width=1.4, deck_h=0.14)
        _add_woodland_path(scene, [(4498.0, -9109.0), (4474.0, -9117.0), (4462.0, -9120.0), (4450.0, -9124.0)], width=1.6)
        add_boulder_cluster(scene, 4476.0, -9116.0, n=3, r_spread=3.0, seed=761)
        add_boulder_cluster(scene, 4450.0, -9192.0, n=3, r_spread=2.5, seed=762)
        for seg, sd in [([(4426.0, -9166.0), (4431.0, -9165.5)], 861), ([(4432.0, -9138.0), (4437.0, -9137.5)], 862)]:
            if add_short_hedge(scene, seg, height=1.62, width=1.12, seed=sd, clear_m=1.35, max_len=5.8): n_manual_h += 1
        for seg, sd in [([(5132.0, -8716.0), (5140.0, -8716.0)], 82), ([(5142.0, -9092.0), (5150.0, -9092.0)], 83),
                        ([(4970.0, -9320.0), (4978.0, -9320.0)], 86), ([(4752.0, -9286.0), (4760.0, -9286.0)], 87),
                        ([(5083.0, -8670.5), (5082.7, -8665.3)], 88), ([(5000.6, -8910.3), (4996.2, -8907.5)], 89),
                        ([(4719.0, -8869.0), (4714.6, -8866.2)], 90), ([(4907.2, -8858.5), (4904.0, -8854.3)], 91)]:
            if add_short_hedge(scene, seg, height=1.06, width=0.78, seed=sd, max_len=5.8): n_manual_h += 1
        # Geilebachtal trail-side bunker relic near Winkel (~4474,-9119)
        bc = _find_clear_center(scene, 4474.0, -9119.2, 3.2, max_r=10.0, relief=None)
        if bc is not None and _mesh_room(scene, 60):
            bx, bz = bc
            gys = [float(scene.fsb.surface_y(bx + ox, bz + oz, mode="max_ground"))
                   for ox in (-2.4, 0.0, 2.4) for oz in (-1.8, 0.0, 1.8)]
            gmin_b, gmax_b = min(gys), max(gys)
            yb = gmin_b - 1.2
            yt = gmax_b + 1.55
            add_oriented_box(scene, bx, 0.5 * (yb + yt), bz, 4.6, yt - yb, 3.2, 0.35, "BunkerConcreteDE")
            add_oriented_box(scene, bx + 0.55, gmax_b + 0.72, bz + 1.68, 1.7, 1.55, 0.16, 0.35, "GarageDoorSteelDE")
            add_oriented_box(scene, bx, yt + 0.10, bz, 4.9, 0.20, 3.5, 0.35, "BunkerConcreteDE")
        for p0, p1 in [((5116.0, -9108.0), (5156.0, -9108.0)), ((5144.0, -9316.0), (5184.0, -9312.0)),
                       ((4976.0, -9016.0), (5016.0, -9012.0)), ((5126.0, -8764.0), (5166.0, -8760.0))]:
            if add_chainlink_yard_fence(scene, p0, p1, height=1.90):
                n_fence += 1
        for gp, gy in [((5108.0, -9106.0), 0.0), ((5136.0, -9314.0), 4.0), ((4436.0, -8952.0), 2.0)]:
            if add_industrial_gate(scene, gp, yaw_deg=gy, width=5.4, height=2.15):
                n_fence += 1
        for bp, by in [((4421.0, -8952.7), 0.0), ((4591.6, -9252.5), 0.0), ((4581.6, -9221.4), 1.57), ((5150.0, -9100.0), 0.0)]:
            if add_bike_rack(scene, bp, yaw_deg=by):
                n_rack += 1
        for lp in [(4485.9, -9133.0), (4559.1, -9198.5), (5120.0, -9088.0), (5028.0, -8990.0)]:
            if add_letterbox_cluster(scene, lp, yaw_deg=0.0):
                n_letter += 1
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (4700.0, -9312.0),
                             clear_r=1.4, max_relief=0.42, foot_r=1.0, embed=0.08, yaw=0.2, length=1.8, add_collider=False)
        if add_bike_rack(scene, (5148.0, -9104.0), yaw_deg=0.0):
            n_rack += 1
        for sx, sz, sy, code in [(5184.0, -8796.0, 0.0, "Z205"), (5192.0, -8810.0, 3.14, "Z205"),
                                 (5080.0, -9240.0, 1.57, "Z274-30"), (5110.0, -9050.0, 0.0, "Z205")]:
            add_stvo_sign_clean(scene, (sx, sz), yaw=sy, code=code)
        n_cw += add_extra_crosswalks(scene, gt_fsb, [(5189.9, -8814.8), (5094.3, -9061.1), (4578.3, -9234.4),
                                                     (4404.8, -8864.4), (5140.0, -9200.0), (5160.0, -9100.0),
                                                     (5180.0, -9000.0), (5190.0, -8900.0), (4650.0, -9100.0),
                                                     (4550.0, -9050.0), (4455.1, -9103.8), (4413.2, -8968.1),
                                                     (4415.1, -8933.5), (4414.7, -8906.7), (4415.0, -9001.1),
                                                     (5174.8, -8825.1), (5090.3, -9150.7), (5086.9, -9231.4),
                                                     (5150.0, -9050.0), (4500.0, -9000.0), (4520.0, -9100.0)])
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 3), 826, max_len=5.2, budget=680)
        n_c = add_street_parked_cars(scene, gt_fsb, rect, CARS_PER_BLOCK.get(key, 6), seed=901 + len(key) + 17 * sum(ord(c) for c in key))
        n_c += add_lot_cars(scene, LOT_CARS.get(key, []), max_cars=1)
        n_c += add_lite_parked_cars(scene, gt_fsb, rect, LITE_CARS_PER_BLOCK.get(key, 3), seed=1701 + len(key) + 13 * sum(ord(c) for c in key))

    # 3) Conditional small fill: garden hedges if budget allows (cheap trimmed rows)
    if HEDGES_PER_BLOCK.get(key, 0) > 0 and n_h == n_manual_h:
        n_h = n_manual_h + add_garden_hedges(scene, rect, HEDGES_PER_BLOCK.get(key, 0), 831 + len(key), max_len=5.2, budget=680)

    # 4) Lamps (unconditional, reserved in LAMP_RES)
    scene._ks_extra_cap = sc_cap
    if key == "nw_west":
        scene.add_lamp_row([(3958.0, -9978.0), (3918.0, -9974.0), (3878.0, -9970.0)], spacing=40.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(3722.0, -9832.0), (3764.0, -9840.0)], spacing=40.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(3790.0, -9664.0), (3760.0, -9630.0), (3732.0, -9596.0)], spacing=36.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "nw_east":
        scene.add_lamp_row([(4332.0, -9628.0), (4336.0, -9658.0), (4340.0, -9688.0)], spacing=38.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(4180.0, -9740.0), (4230.0, -9746.0), (4280.0, -9752.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "sw_north":
        scene.add_lamp_row([(4020.0, -9240.0), (4072.0, -9228.0), (4124.0, -9218.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(3860.0, -9204.0), (3908.0, -9196.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(4180.0, -9340.0), (4226.0, -9328.0), (4272.0, -9316.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "sw_mid":
        scene.add_lamp_row([(3700.0, -9022.0), (3748.0, -9016.0), (3796.0, -9010.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(4128.0, -9002.0), (4172.0, -8988.0), (4216.0, -8974.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(3840.0, -8924.0), (3888.0, -8930.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "sw_terraces":
        scene.add_lamp_row([(3682.0, -8964.0), (3730.0, -8958.0), (3778.0, -8952.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(4116.0, -8950.0), (4160.0, -8940.0), (4204.0, -8930.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "sw_south":
        scene.add_lamp_row([(3752.0, -8826.0), (3804.0, -8834.0), (3856.0, -8842.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(3876.0, -8656.0), (3898.0, -8624.0)], spacing=40.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(3686.0, -8762.0), (3732.0, -8752.0), (3778.0, -8742.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "east_north":
        scene.add_lamp_row([(4812.0, -9674.0), (4862.0, -9666.0), (4912.0, -9658.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(4542.0, -9722.0), (4580.0, -9800.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(4968.0, -9504.0), (4992.0, -9440.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
    elif key == "east_south":
        scene.add_lamp_row([(5128.0, -9084.0), (5126.0, -9136.0), (5124.0, -9188.0)], spacing=44.0, style="de_galv_led", min_dedup_m=20.0, height=8.0)
        scene.add_lamp_row([(5178.0, -8796.0), (5152.0, -8880.0), (5124.0, -8964.0)], spacing=58.0, style="de_galv_led", min_dedup_m=24.0, height=8.0)
        # tram corridor overhead line along long rail piece (4650..4860, -8830..-9670)
        rail_pts = [(4859.7, -9671.4), (4848.0, -9500.0), (4827.0, -9300.0), (4798.0, -9100.0),
                    (4772.0, -8940.0), (4746.0, -8828.0)]
        add_catenary_wire_path(scene, rail_pts, height=6.05)
        for mp, myaw in [((4822.0, -9280.0), 25.0), ((4780.0, -9000.0), 25.0),
                         ((4856.0, -8992.0), 25.0)]:
            add_catenary_mast(scene, mp, arm_yaw_deg=myaw, height=8.6, arm_len=3.6)

    # 4a) Cycle 11: parking meters on parking corridors
    for mx_, mz_, my_ in PARKING_METERS.get(key, []):
        add_prop_off_asphalt(scene, furniture_de.add_parking_meter_de, (mx_, mz_),
                             clear_r=1.0, max_relief=0.40, foot_r=0.5, embed=0.05, yaw=my_,
                             with_solar=True, add_collider=False)

    # 4b) Cycle 6: corridor planters with shrubs (uses leftover vertex budget, each ~296 verts)
    for px_, pz_, py_ in CORRIDOR_PLANTERS.get(key, []):
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px_, pz_),
                             clear_r=1.3, max_relief=0.36, foot_r=1.0, embed=0.10, yaw=py_,
                             with_shrub=True, seed=int(px_) % 89, add_collider=False)

    # 5) Native tree clusters & street trees (0 GLB bytes!)
    n_t = 0
    for (trect, tcount, tseed, spec) in TREE_PLAN.get(key, []):
        got = scatter_trees(scene, fp, trect, placed_trees_existing, tcount, seed=tseed, species_seq=spec)
        n_t += len(got)
    print(f"  [{key}] sidewalks={n_ap} (raised={n_raised} flush={n_flush}) cars={n_c} hedges={n_h} "
          f"crosswalks={n_cw} fences={n_fence} racks={n_rack} letter={n_letter} creek={n_creek} bridges={n_bridge} "
          f"verts={len(scene.mesh.verts)} cap_eff={sc_cap_eff} trees={n_t}")


# tree exclusion footprints are injected by main through scene._ks_footprints
def footprints_dummy():
    return []


# ---------------------------------------------------------------------------
# Physics cleanup
# ---------------------------------------------------------------------------

def _is_rm_mat(name):
    low = name.lower()
    return name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb_mat(low):
    if any(k in low for k in ("stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk")):
        return False
    return any(k in low for k in ("curb", "kerb", "bordstein", "gutter"))


def finalize_clean_physics(scene):
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh
    for fi, m in enumerate(mesh.face_mats):
        if m == "WhiteStripeDE":
            mesh.face_mats[fi] = "RM_WhiteStripeDE"

    def wv(i):
        lx, ly, lz = mesh.verts[i]
        return (lx + ax, lz + ay, -ly + az)

    v_cache = {}

    def v_asph(i):
        info = v_cache.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            v_cache[i] = info
        return info

    kept_faces, kept_mats, kept_uvs, kept_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(mesh.faces):
        mname = mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm_mat(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                _, wy, _ = wv(vi)
                dy = wy - ry
                if _is_curb_mat(ml) and 0.0 <= dy <= 0.32:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            kept_faces.append(f)
            kept_mats.append(mname)
            kept_uvs.append(mesh.face_uvs[fi])
            kept_smooth.append(mesh.face_smooth[fi])
        else:
            dropped += 1
    mesh.faces = kept_faces
    mesh.face_mats = kept_mats
    mesh.face_uvs = kept_uvs
    mesh.face_smooth = kept_smooth
    if dropped:
        print(f"  [physics] {scene.name}: pruned {dropped} asphalt-intruding faces (remaining {len(mesh.faces)})")

    trimmed = 0
    kept_boxes = []
    for box in scene.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        cleared = False
        for scale in (1.0, 0.92, 0.84, 0.76, 0.68, 0.60, 0.52, 0.44, 0.36):
            rad = math.radians(float(box["yawDeg"]))
            ca, sa = math.cos(rad), math.sin(rad)
            L_s, W_s = L * scale, W * scale
            hit = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * L_s * ca - sv * W_s * sa
                    wz = cz + su * L_s * sa + sv * W_s * ca
                    if _tm_is_asphalt(fsb, wx, wz):
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                if scale < 1.0:
                    box["length"] = round(L_s, 2)
                    box["width"] = round(W_s, 2)
                    hw, hl = 0.5 * W_s, 0.5 * L_s
                    c_, s_ = abs(ca), abs(sa)
                    rx, rz = hl * c_ + hw * s_, hl * s_ + hw * c_
                    box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                    trimmed += 1
                cleared = True
                break
        if cleared:
            kept_boxes.append(box)
    if len(kept_boxes) != len(scene.collision_boxes):
        print(f"  [physics] {scene.name}: dropped {len(scene.collision_boxes) - len(kept_boxes)} collision boxes over asphalt")
    scene.collision_boxes = kept_boxes
    if trimmed:
        print(f"  [physics] {scene.name}: trimmed {trimmed} collision boxes clear of asphalt")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _clip_halfspace(poly, ox, oz, ax, az, lo, hi):
    def clip_one(pts, sign, bound):
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]
            b = pts[(i + 1) % n]
            da = sign * ((a[0] - ox) * ax + (a[1] - oz) * az) - bound
            db = sign * ((b[0] - ox) * ax + (b[1] - oz) * az) - bound
            if da <= 0.0:
                out.append(a)
            if (da < 0.0 < db) or (db < 0.0 < da):
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return out
    p = clip_one(poly, -1.0, -lo)
    if len(p) < 3:
        return p
    return clip_one(p, 1.0, hi)


def build_hall_wings(sc, bld, n_wings, pad=0.55, min_area=13.0):
    bid = str(bld.get("id") or "")
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    if len(poly) < 3:
        return []
    if len(poly) > 3 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) < 1e-3:
        poly = poly[:-1]
    # Custom perpendicular split for buildings split by a narrow service lane (way/1492562064)
    if bid in WING_CUSTOM:
        (mx, mz), (nx, nz), off = WING_CUSTOM[bid]
        out = []
        for sgn in (1.0, -1.0):
            ox, oz = mx + sgn * nx * off, mz + sgn * nz * off
            lobe = []
            n = len(poly)
            for i in range(n):
                a = poly[i]
                b = poly[(i + 1) % n]
                da = sgn * ((a[0] - ox) * nx + (a[1] - oz) * nz)
                db = sgn * ((b[0] - ox) * nx + (b[1] - oz) * nz)
                if da >= 0.0:
                    lobe.append(a)
                if (da > 0.0) != (db > 0.0):
                    t = da / (da - db)
                    lobe.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if len(lobe) < 3:
                continue
            lobe = clean_poly(lobe, 0.15, 12)
            if len(lobe) < 3:
                continue
            if poly_area(lobe) < 0:
                lobe = list(reversed(lobe))
            if abs(poly_area(lobe)) < min_area:
                continue
            variants = []
            if len(lobe) > 4:
                h = convex_hull(lobe)
                if len(h) >= 3:
                    variants.append(("hull", h))
            variants.append(("poly", lobe))
            best = None
            for kind, c0 in variants:
                base = ensure_ccw_phys(c0)
                for fac in RANGE_SHRINK:
                    cand = base if fac == 1.0 else _shrink_poly(base, fac)
                    ar = abs(poly_area(cand))
                    if ar < min_area:
                        break
                    if _poly_clear_of_asphalt(sc, cand, pad=pad):
                        if best is None or ar > best[0]:
                            best = (ar, cand, kind)
                        break
                    if best is not None and ar <= best[0]:
                        break
            if best is not None:
                out.append(best)
        return out

    try:
        _, met = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return []
    cx, cz, yaw = met["cx"], met["cz"], met["yaw_rad"]
    ax, az = math.cos(yaw), math.sin(yaw)
    if met["width"] > met["length"]:
        ax, az = -az, ax
    projs = [(p[0] - cx) * ax + (p[1] - cz) * az for p in poly]
    pmin, pmax = min(projs), max(projs)
    if pmax - pmin < 2.0:
        return []
    out = []
    for k in range(n_wings):
        lo = pmin + (pmax - pmin) * k / float(n_wings)
        hi = pmin + (pmax - pmin) * (k + 1) / float(n_wings)
        wp = _clip_halfspace(poly, cx, cz, ax, az, lo, hi)
        if len(wp) < 3:
            continue
        wp = clean_poly(wp, 0.15, 12)
        if len(wp) < 3:
            continue
        if poly_area(wp) < 0:
            wp = list(reversed(wp))
        if abs(poly_area(wp)) < min_area:
            continue
        variants = []
        if len(wp) > 4:
            h = convex_hull(wp)
            if len(h) >= 3:
                variants.append(("hull", h))
        variants.append(("poly", wp))
        best = None
        for kind, c0 in variants:
            base = ensure_ccw_phys(c0)
            for fac in RANGE_SHRINK:
                cand = base if fac == 1.0 else _shrink_poly(base, fac)
                ar = abs(poly_area(cand))
                if ar < min_area:
                    break
                if _poly_clear_of_asphalt(sc, cand, pad=pad):
                    if best is None or ar > best[0]:
                        best = (ar, cand, kind)
                    break
                if best is not None and ar <= best[0]:
                    break
        if best is not None:
            out.append(best)
    return out


def main():
    sec = ksh.load_sector(SECTOR_ID)
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in sec["bbox_world"]]
    tiles = ksh._tiles_for_bbox(bbox[0], bbox[1], bbox[2], bbox[3], pad_m=120.0)

    existing_trees = []
    try:
        import json
        lm = json.load(open(ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in lm.get("buildings", []) or []:
            if b.get("sectorId") == SECTOR_ID:
                continue
            glb_l = os.path.basename(str(b.get("glb") or "")).lower()
            if "tree_" in glb_l or "_tree_" in str(b.get("id") or "").lower():
                tx, tz = float(b.get("x", 0.0) or 0.0), float(b.get("z", 0.0) or 0.0)
                if bbox[0] - 20 <= tx <= bbox[1] + 20 and bbox[2] - 20 <= tz <= bbox[3] + 20:
                    existing_trees.append((tx, tz))
    except Exception as exc:
        print("existing trees warn:", exc)
    print(f"[KS-073] existing border trees near sector: {len(existing_trees)}")

    subblocks = [
        {
            "key": "nw_west",
            "id": "ks073_nw_west",
            "name": "KS-073 NW West Campus Kirche Buergerhaus Sporthalle",
            "rect": (3600.0, 4080.0, -10100.0, -9500.0),
            "anchor": (3840.0, -9800.0),
            "radius": 640.0,
        },
        {
            "key": "nw_east",
            "id": "ks073_nw_east",
            "name": "KS-073 NW East Jungfernkopf S-Bahn & Kiefernwaeldchen",
            "rect": (4080.0, 4400.0, -10100.0, -9500.0),
            "anchor": (4240.0, -9800.0),
            "radius": 640.0,
        },
        {
            "key": "sw_north",
            "id": "ks073_sw_north",
            "name": "KS-073 SW North Jungfernkopf Geilebachtal Slopes",
            "rect": (3600.0, 4400.0, -9500.0, -9150.0),
            "anchor": (4000.0, -9325.0),
            "radius": 700.0,
        },
        {
            "key": "sw_mid",
            "id": "ks073_sw_mid",
            "name": "KS-073 SW Mid Jungfernkopf Valley Floor",
            "rect": (3600.0, 4400.0, -9150.0, -8990.0),
            "anchor": (4000.0, -9070.0),
            "radius": 700.0,
        },
        {
            "key": "sw_terraces",
            "id": "ks073_sw_terraces",
            "name": "KS-073 SW Terraces William-Lukan-Strasse",
            "rect": (3600.0, 4400.0, -8990.0, -8845.0),
            "anchor": (4000.0, -8917.5),
            "radius": 700.0,
        },
        {
            "key": "sw_south",
            "id": "ks073_sw_south",
            "name": "KS-073 SW South Aldi tegut Paul-Gerhardt-Kirche",
            "rect": (3600.0, 4400.0, -8845.0, -8600.0),
            "anchor": (4000.0, -8722.5),
            "radius": 700.0,
        },
        {
            "key": "east_north",
            "id": "ks073_east_north",
            "name": "KS-073 East North Gewerbe M-Hallen & Yards",
            "rect": (4400.0, 5200.0, -10100.0, -9345.0),
            "anchor": (4800.0, -9722.5),
            "radius": 1100.0,
        },
        {
            "key": "east_south",
            "id": "ks073_east_south",
            "name": "KS-073 East South Gueterbahnhof Rail Halls & Geilebachtal",
            "rect": (4400.0, 5200.0, -9345.0, -8600.0),
            "anchor": (4800.0, -8972.5),
            "radius": 1100.0,
        },
    ]

    all_blds = [
        b for b in gt["buildings"]
        if float(b.get("area_m2") or 0.0) >= 18.0
        or b.get("name") or b.get("shop_name") or b.get("amenity")
    ]
    groups = {sb["key"]: [] for sb in subblocks}
    for b in all_blds:
        cx, cz = float(b["cx"]), float(b["cz"])
        if cx < 4400.0 and cz < -9500.0:
            key = "nw_west" if cx < 4080.0 else "nw_east"
        elif cx < 4400.0 and cz < -9150.0:
            key = "sw_north"
        elif cx < 4400.0 and cz < -8990.0:
            key = "sw_mid"
        elif cx < 4400.0 and cz < -8845.0:
            key = "sw_terraces"
        elif cx < 4400.0:
            key = "sw_south"
        elif cz < -9345.0:
            key = "east_north"
        else:
            key = "east_south"
        groups[key].append(b)
    for k, lst in groups.items():
        lst.sort(key=lambda b: (
            0 if str(b.get("id") or "") in HERO_IDS else 1,
            0 if str(b.get("id") or "") in WING_SPECS else 1,
            0 if (b.get("name") or b.get("shop_name")) else 1,
            -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0)),
        ))
    print("[KS-073] partition: " + ", ".join(f"{k}={len(v)}" for k, v in groups.items()))

    scene_specs = []
    total_struct = 0
    for sb in subblocks:
        key = sb["key"]
        rect = sb["rect"]
        x0, x1, z0, z1 = rect
        sc = MapScene(name=sb["id"], tiles=tiles, anchor_xz=sb["anchor"], radius=sb["radius"], cell_size=8.0)
        register_mats(sc)
        sc._ks_extra_cap = EXTRA_CAP.get(key, CAP_VERTS.get(key, 44500) - 1800)
        infos = []
        added = 0
        skipped = 0
        for idx, bld in enumerate(groups[key]):
            bid = str(bld.get("id") or "")
            btype = (bld.get("building_type") or "").lower()
            area_raw = float(bld.get("area_m2") or 0.0)
            # --- Special wing splitting for huge rail halls / road-hugging east footprints ---
            if bid in WING_SPECS:
                wings = build_hall_wings(sc, bld, WING_SPECS[bid], pad=0.55, min_area=13.0)
                for wi, (war, wcand, wkind) in enumerate(wings):
                    try:
                        wm = "plaster_grey_de" if (wi % 2 == 0) else "plaster_warm_de"
                        if bid in ("way/122259669", "way/458388030"):
                            rm = "RoofMetalLightDE" if (wi % 2 == 0) else "RoofMetalDarkDE"
                        else:
                            rm = "RoofMetalLightDE" if (wi % 2 == 0) else "RoofDarkDE"
                        info = emit_building(sc, bld, wcand, idx * 10 + wi, sb["id"], roof="flat",
                                             wall_mat=wm, roof_mat=rm, plinth=True)
                        if war > 500.0:
                            add_hall_details(sc, info, bld, idx * 10 + wi, sign_spec=None, huge=(war > 4000.0),
                                             docks=2 if war > 600 else 1, bands=(war > 900.0),
                                             vents=1,
                                             ridge_mon=(war > 1500.0), ramp=(war > 1500.0),
                                             rib_bands=(war >= 1500.0), downpipes=(war >= 1400.0))
                        else:
                            add_hall_details(sc, info, bld, idx * 10 + wi, sign_spec=None, huge=False,
                                             docks=1, bands=False, vents=1,
                                             rib_bands=False, ridge_mon=False)
                        added += 1
                        info["r_eff"] = math.sqrt(max(war, 4.0) / math.pi) + 1.6
                        infos.append(info)
                        cs = info["corners"]
                        e01 = (cs[1][0] - cs[0][0], cs[1][1] - cs[0][1])
                        e12 = (cs[2][0] - cs[1][0], cs[2][1] - cs[1][1])
                        l01, l12 = math.hypot(*e01), math.hypot(*e12)
                        if l01 >= l12:
                            Lc, Wc, yaw_c = l01, l12, math.atan2(e01[1], e01[0])
                        else:
                            Lc, Wc, yaw_c = l12, l01, math.atan2(e12[1], e12[0])
                        try:
                            sc.register_collision_box(
                                f"{sb['id']}_w{idx:03d}_{wi}", "building", info["cx"], info["cz"],
                                Lc * 0.985, Wc * 0.985, math.degrees(yaw_c),
                                base_y=info["gmin"], height=max(3.2, info["top_y"] - info["gmin"]),
                            )
                        except Exception as exc:
                            print("cbox warn:", exc)
                    except Exception as exc:
                        print(f"[warn] wing {bid} #{wi}: {type(exc).__name__}: {exc}")
                continue
            corners, fkind = safe_footprint(sc, bld, pad=0.55, min_area=13.0)
            if corners is None:
                skipped += 1
                continue
            area = abs(poly_area(corners))
            try:
                # Cycle 5: OSM building=roof at Jungfernkopf stop (4327.4,-9654.1) is the real 10.6 m
                # bus-stop shelter canopy -> build 4-bay glazed NVV shelter + wide paver apron there.
                if bid == "way/443163415":
                    add_upgraded_shelter(sc, (4327.42, -9654.07), yaw_deg=17.6, bays=4,
                                         stop_name="JUNGFERNKOPF", route_text="1  4  10  RT4")
                    _cx, _cz = poly_centroid(corners)
                    _ld = (float(corners[2][0]) - float(corners[0][0]), float(corners[2][1]) - float(corners[0][1]))
                    _lL = math.hypot(*_ld) or 1.0
                    _ap_yaw = math.atan2(_ld[1] / _lL, _ld[0] / _lL)  # Cycle 5: match add_oriented_box X=(cos,sin) edge convention
                    _al, _aw = 11.4, 3.2
                    _ca, _sa = math.cos(_ap_yaw), math.sin(_ap_yaw)
                    _gys = []
                    for _sl in (-0.5, 0.0, 0.5):
                        for _sw in (-0.5, 0.0, 0.5):
                            _qx = _cx + _sl * _al * _ca - _sw * _aw * _sa
                            _qz = _cz + _sl * _al * _sa + _sw * _aw * _ca
                            _gys.append(float(sc.fsb.surface_y(_qx, _qz, mode="max_ground")))
                    _gmn, _gmx = min(_gys), max(_gys)
                    _top = _gmx + 0.045
                    _thk = (_gmx - _gmn) + 0.95
                    # Cycle 11: light concrete apron tint (was dark block_warm_de reading as soil under trees)
                    add_oriented_box(sc, _cx, _top - 0.5 * _thk, _cz, _al, _thk, _aw, _ap_yaw,
                                     "PlatformConcreteDE", uv_s=2.0, top=True, bottom=False)
                    # Cycle 13: c10 approach pavement strip (camera -> stop apron; reference shows paved approach),
                    # plus concrete underpass abutment wing wall + deck soffit on screen-right behind the shelter.
                    try:
                        _ppts = [(4323.6, -9670.5), (4323.3, -9666.6), (4322.6, -9661.0), (4321.6, -9655.5), (4320.6, -9650.8)]
                        _pw = 3.3
                        _prow = []
                        for _pi, (_px, _pz) in enumerate(_ppts):
                            _i0 = max(0, _pi - 1); _i1 = min(len(_ppts) - 1, _pi + 1)
                            _tx, _tz = _ppts[_i1][0] - _ppts[_i0][0], _ppts[_i1][1] - _ppts[_i0][1]
                            _tl = math.hypot(_tx, _tz) or 1.0
                            _nx, _nz = -_tz / _tl, _tx / _tl
                            _gy = float(sc.fsb.surface_y(_px, _pz, mode="max_ground"))
                            # skip stations touching asphalt or buildings
                            _okp = True
                            for _sg in (-_pw * 0.5, 0.0, _pw * 0.5):
                                _qx, _qz = _px + _nx * _sg, _pz + _nz * _sg
                                if sc.is_asphalt(_qx, _qz) or _pt_in_building(sc, _qx, _qz, 0.3):
                                    _okp = False; break
                            _prow.append((_px, _pz, _nx, _nz, _gy, _okp))
                        for _pi in range(len(_prow) - 1):
                            _a = _prow[_pi]; _b = _prow[_pi + 1]
                            if not (_a[5] and _b[5]):
                                continue
                            # Cycle 14: smooth grey carriageway-like strip (fine cobble gutters + concrete-grey running surface)
                            for _sg, _mat, _dy, _ww in ((-0.5, "cobble_cool_de", 0.050, _pw), (-0.40, "PlatformConcreteDE", 0.060, _pw * 0.80),
                                                        (0.40, "PlatformConcreteDE", 0.060, _pw * 0.80), (0.5, "cobble_cool_de", 0.050, _pw),
                                                        (0.0, "PlatformConcreteDE", 0.058, _pw * 0.80)):
                                if _mat == "cobble_cool_de":
                                    _la = -0.5 if _sg < 0 else 0.36
                                    _lb = _la + 0.14
                                else:
                                    _la = -0.36 if _sg < 0 else 0.36
                                    _lb = _la + 0.72
                                _p0 = (_a[0] + _a[2] * _la, _a[4] + _dy, _a[1] + _a[3] * _la)
                                _p1 = (_a[0] + _a[2] * _lb, _a[4] + _dy, _a[1] + _a[3] * _lb)
                                _p2 = (_b[0] + _b[2] * _lb, _b[4] + _dy, _b[1] + _b[3] * _lb)
                                _p3 = (_b[0] + _b[2] * _la, _b[4] + _dy, _b[1] + _b[3] * _la)
                                emit_quad_facing(sc, [_p0, _p1, _p2, _p3], (0.0, 1.0, 0.0), _mat, uv_scale=1.0)
                            # Cycle 15: subtle expansion-joint seams across the strip + thin centre gutter joint (once per bay)
                            if _mesh_room(sc, 40):
                                _jnx = _a[2] + _b[2]; _jnz = _a[3] + _b[3]
                                _jnl = math.hypot(_jnx, _jnz) or 1.0
                                _jnx /= _jnl; _jnz /= _jnl
                                _dtx = _b[0] - _a[0]; _dtz = _b[1] - _a[1]
                                _dtl = math.hypot(_dtx, _dtz) or 1.0
                                _dtx /= _dtl; _dtz /= _dtl
                                _jy = 0.5 * (_a[4] + _b[4]) + 0.066
                                for _jo in (0.25, 0.75):  # two transverse joints per bay
                                    _cx_ = _a[0] + _dtx * _dtl * _jo
                                    _cz_ = _a[1] + _dtz * _dtl * _jo
                                    _hx = _jnx * _pw * 0.38; _hz = _jnz * _pw * 0.38
                                    emit_quad_facing(sc, [
                                        (_cx_ - _hx, _jy, _cz_ - _hz),
                                        (_cx_ + _hx, _jy, _cz_ + _hz),
                                        (_cx_ + _hx + _dtx * 0.05, _jy, _cz_ + _hz + _dtz * 0.05),
                                        (_cx_ - _hx + _dtx * 0.05, _jy, _cz_ - _hz + _dtz * 0.05),
                                    ], (0.0, 1.0, 0.0), "plinth_dark_de", uv_scale=1.5)
                                # thin centre seam along the bay
                                _sx0 = _a[0] - _a[2] * 0.035; _sz0 = _a[1] - _a[3] * 0.035
                                _sx1 = _b[0] - _b[2] * 0.035; _sz1 = _b[1] - _b[3] * 0.035
                                emit_quad_facing(sc, [
                                    (_sx0 - _a[2] * 0.04, _a[4] + 0.065, _sz0 - _a[3] * 0.04),
                                    (_sx0 + _a[2] * 0.04, _a[4] + 0.065, _sz0 + _a[3] * 0.04),
                                    (_sx1 + _b[2] * 0.04, _b[4] + 0.065, _sz1 + _b[3] * 0.04),
                                    (_sx1 - _b[2] * 0.04, _b[4] + 0.065, _sz1 - _b[3] * 0.04),
                                ], (0.0, 1.0, 0.0), "plinth_dark_de", uv_scale=1.5)
                        # Underpass abutment wing wall (screen-right, 11.9 m ahead / 8.0 m right of camera axis)
                        # Cycle 14: relocated to verified screen-right clear pocket (f=8.1 m, right 6.1 m from c10 axis)
                        _wx, _wz = 4329.5, -9657.5
                        _wyaw_deg = 160.0
                        _wyaw = math.radians(_wyaw_deg)
                        _wc, _ws = math.cos(_wyaw), math.sin(_wyaw)
                        _wgy = min(float(sc.fsb.surface_y(_wx + ox * _wc - oz * _ws, _wz + ox * _ws + oz * _wc, mode="max_ground"))
                                   for ox, oz in ((0, 0), (2.1, 0.4), (-2.1, -0.4), (2.1, -0.4), (-2.1, 0.4)))
                        _wH = 3.85
                        _wL = 4.2
                        add_oriented_box(sc, _wx, _wgy + _wH * 0.5 - 0.25, _wz, _wL, _wH + 0.5, 0.80, _wyaw,
                                         "PlatformConcreteDE", uv_s=1.0, bottom=True, top=True)
                        # Concrete cornice band + plinth strip on the faces
                        add_oriented_box(sc, _wx, _wgy + _wH - 0.30, _wz, _wL + 0.25, 0.28, 0.95, _wyaw, "PlatformEdgeDE", uv_s=1.0)
                        add_oriented_box(sc, _wx, _wgy + 0.42, _wz, _wL + 0.12, 0.84, 0.89, _wyaw, "plinth_dark_de", uv_s=1.0)
                        # Deck soffit slab cantilevered toward the camera side (screen-right underpass ceiling)
                        _dcx = _wx + (-_ws) * 0.85
                        _dcz = _wz + (_wc) * 0.85
                        add_oriented_box(sc, _dcx, _wgy + _wH + 0.16, _dcz, _wL + 1.8, 0.42, 1.9, _wyaw,
                                         "PlatformConcreteDE", uv_s=1.0)
                        add_oriented_box(sc, _dcx, _wgy + _wH + 0.41, _dcz, _wL + 1.9, 0.08, 2.0, _wyaw,
                                         "FasciaDarkDE", uv_s=1.0)
                        # Small framed wall notice on the abutment face (posts/graffiti board stand-in)
                        _tx2, _tz2 = _wc, _ws
                        _nx2, _nz2 = -_ws, _wc  # local +z faces camera side
                        _fx2, _fz2 = _wx + _nx2 * 0.42, _wz + _nz2 * 0.42
                        emit_quad_facing(sc, [
                            (_fx2 - _tx2 * 0.85, _wgy + 1.15, _fz2 - _tz2 * 0.85),
                            (_fx2 + _tx2 * 0.85, _wgy + 1.15, _fz2 + _tz2 * 0.85),
                            (_fx2 + _tx2 * 0.85, _wgy + 2.65, _fz2 + _tz2 * 0.85),
                            (_fx2 - _tx2 * 0.85, _wgy + 2.65, _fz2 - _tz2 * 0.85),
                        ], (_nx2, 0.0, _nz2), "DockBoardDE", uv_scale=1.5)
                        # Cycle 15: horizontal formwork relief grooves + painted trim bands on the camera face
                        _rxf = _wx + _nx2 * 0.41; _rzf = _wz + _nz2 * 0.41
                        for _gh in (0.98, 3.02, 3.34):
                            add_oriented_box(sc, _wx + _nx2 * 0.40, _wgy + _gh, _wz + _nz2 * 0.40,
                                             _wL - 0.15, 0.05, 0.05, _wyaw, "PlatformEdgeDE", uv_s=1.0)
                        # mural / painted trim bands flanking the notice board (no images, solid colours)
                        for _mc, _matm in ((-1.38, "AwningGreenDE"), (1.38, "NvvBlueDE")):
                            _mxx = _rxf + _tx2 * _mc; _mzz = _rzf + _tz2 * _mc
                            emit_quad_facing(sc, [
                                (_mxx - _tx2 * 0.36, _wgy + 1.20, _mzz - _tz2 * 0.36),
                                (_mxx + _tx2 * 0.36, _wgy + 1.20, _mzz + _tz2 * 0.36),
                                (_mxx + _tx2 * 0.36, _wgy + 2.55, _mzz + _tz2 * 0.36),
                                (_mxx - _tx2 * 0.36, _wgy + 2.55, _mzz - _tz2 * 0.36),
                            ], (_nx2, 0.0, _nz2), _matm, uv_scale=2.0)
                        # legible stop-name board over the dark panel (replaces blank rectangle)
                        _sign_panel = get_sign(sc, "JUNGFERNKOPF", (22, 58, 108), (246, 248, 244))
                        _sxf = _wx + _nx2 * 0.47; _szf = _wz + _nz2 * 0.47
                        emit_quad_facing(sc, [
                            (_sxf - _tx2 * 0.74, _wgy + 1.72, _szf - _tz2 * 0.74),
                            (_sxf + _tx2 * 0.74, _wgy + 1.72, _szf + _tz2 * 0.74),
                            (_sxf + _tx2 * 0.74, _wgy + 2.22, _szf + _tz2 * 0.74),
                            (_sxf - _tx2 * 0.74, _wgy + 2.22, _szf - _tz2 * 0.74),
                        ], (_nx2, 0.0, _nz2), _sign_panel,
                            uv_rect=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
                    except Exception as _exc13:
                        print("c10 approach warn:", _exc13)
                    # Cycle 12: framed info/poster board beside the stop (stand-in for the real underpass ad panel)
                    _bx, _bz = 4333.2, -9656.2
                    if not sc.is_asphalt(_bx, _bz) and not _pt_in_building(sc, _bx, _bz, 0.5):
                        _bgy = float(sc.fsb.surface_y(_bx, _bz, mode="max_ground"))
                        _byaw = math.radians(17.6) + math.pi / 2
                        _tx, _tz = math.cos(_byaw), math.sin(_byaw)
                        _nx, _nz = -_tz, _tx
                        add_oriented_box(sc, _bx, _bgy + 0.95, _bz, 1.95, 0.14, 0.16, _byaw, "GalvSteelDE", uv_s=1.0, bottom=False, top=True)
                        for _sg in (-0.78, 0.78):
                            add_oriented_box(sc, _bx + _sg * _tx, _bgy + 1.10, _bz + _sg * _tz, 0.10, 2.30, 0.10, _byaw, "GalvSteelDE", uv_s=1.0)
                        add_oriented_box(sc, _bx, _bgy + 2.20, _bz, 2.28, 0.12, 0.22, _byaw, "FasciaDarkDE", uv_s=1.0)
                        for _side in (1.0, -1.0):
                            _ox, _oz = _bx + _nx * 0.09 * _side, _bz + _nz * 0.09 * _side
                            emit_quad_facing(sc, [
                                (_ox - _tx * 0.92, _bgy + 0.36, _oz - _tz * 0.92),
                                (_ox + _tx * 0.92, _bgy + 0.36, _oz + _tz * 0.92),
                                (_ox + _tx * 0.92, _bgy + 2.08, _oz + _tz * 0.92),
                                (_ox - _tx * 0.92, _bgy + 2.08, _oz - _tz * 0.92),
                            ], (_nx * _side, 0.0, _nz * _side), "DockBoardDE", uv_scale=1.5)
                    _gmn2, _gmx2, _cx2, _cz2 = ground_info(sc, corners)
                    info = {
                        "corners": corners, "frames": [], "n": len(corners),
                        "gmin": _gmn2, "gmax": _gmx2, "cx": _cx2, "cz": _cz2,
                        "eave_y": _gmx2 + 3.0, "roof_h": 0.0, "roof": "flat",
                        "wall_mat": "GalvSteelDE", "roof_mat": "RoofMetalLightDE",
                        "top_y": _gmx2 + 3.1, "h_total": 3.1, "y_base": _gmn2 - 1.0,
                        "plinth_h": 0.0, "area": area, "slope_faces": [], "cross_span": 0.0,
                    }
                    fkind = "shelter"
                    added += 1
                    info["r_eff"] = math.sqrt(max(area, 4.0) / math.pi) + 1.6
                    infos.append(info)
                    continue
                info = None
                if bid in HERO_IDS:
                    info = build_hero_building(sc, bld, corners, idx)
                if info is None:
                    # Keep late-budget buildings rich: if room runs out, scale windows down gracefully
                    tier_trim = False
                    if len(sc.mesh.verts) > CAP_VERTS.get(key, 43000) - 2600:
                        tier_trim = True
                    wm, r_type, rm, _ = kbk.pick_kassel_materials(bld, idx)
                    if wm not in ("plaster_cream_de", "plaster_warm_de", "plaster_grey_de"):
                        if "brick" in wm or "stone" in wm or "red" in (bld.get("building_colour") or "").lower():
                            wm = "plaster_warm_de"
                        else:
                            wm = WALL_PALETTE[(idx * 3 + 1) % len(WALL_PALETTE)]
                    is_commercial = btype in ("industrial", "warehouse", "commercial", "retail", "supermarket",
                                              "office", "parking", "school") and area > 320.0
                    is_low = btype in LOW_BTYPE_HEIGHT or bid in LOW_ID_HEIGHT_OVERRIDE
                    if is_low:
                        # Cycle 5: realistic single-storey height + flat metal roof + garage door, no windows
                        _h_raw = float(bld.get("height_m") or 3.0)
                        _h_new = LOW_ID_HEIGHT_OVERRIDE.get(bid)
                        if _h_new is None:
                            if btype in ("roof", "greenhouse", "shed", "hut"):
                                _h_new = LOW_BTYPE_HEIGHT[btype]
                            else:
                                _h_new = min(_h_raw, LOW_BTYPE_HEIGHT[btype]) if _h_raw > 4.6 else _h_raw
                        bld_eff = dict(bld)
                        bld_eff["height_m"] = max(2.5, float(_h_new))
                        _rm_low = "RoofMetalLightDE" if btype in ("garage", "garages", "carport", "carports",
                                                                  "greenhouse", "hut") else "RoofDarkDE"
                        # Cycle 9: garages/carports in warm cream plaster (read as annexes, not raw grey blocks)
                        _wm_low = "plaster_cream_de" if btype in ("garage", "garages", "carport", "carports", "hut") else "plaster_warm_de"
                        info = emit_building(sc, bld_eff, corners, idx, sb["id"], roof="flat",
                                             wall_mat=_wm_low, roof_mat=_rm_low, plinth=False)
                        if btype in ("garage", "garages", "carport", "carports") and info["frames"]:
                            _fr = max(info["frames"], key=lambda f: f["L"])
                            if _fr["L"] >= 4.2:
                                _dw = min(3.2, _fr["L"] * 0.45)
                                _y0 = info["gmin"] + 0.05
                                _y1 = min(info["eave_y"] - 0.12, _y0 + 2.30)
                                emit_face_quad(sc, _fr, _fr["L"] * 0.5 - _dw * 0.5, _fr["L"] * 0.5 + _dw * 0.5,
                                               _y0, _y1, 0.04, "GarageDoorSteelDE", uv_scale=2.0)
                    else:
                        if is_commercial:
                            rm = "RoofMetalLightDE" if (idx % 2 == 0) else "RoofMetalDarkDE"
                            r_type = "flat"
                        elif r_type == "flat":
                            rm = "RoofDarkDE" if (idx % 3 == 0) else ("roof_slate_de" if idx % 2 == 0 else "RoofMetalLightDE")
                        use_plinth = (area >= 220.0) or bool(bld.get("name") or bld.get("shop_name"))
                        # Cut plinth on tiny late-budget houses if needed to keep all buildings from overflowing file cap
                        if tier_trim and area < 130.0:
                            use_plinth = False
                        info = emit_building(sc, bld, corners, idx, sb["id"], roof=r_type, wall_mat=wm, roof_mat=rm,
                                             plinth=use_plinth)
                        if info["roof"] == "flat" and area > 380.0 and is_commercial or (info["roof"] == "flat" and area > 900.0):
                            add_hall_details(sc, info, bld, idx, sign_spec=None, huge=(area > 4000.0),
                                             docks=2 if area > 900 else 1, bands=(area > 1100.0),
                                             vents=1 if area > 600.0 else 0,
                                             ridge_mon=(area > 3000.0), ramp=(area > 2200.0),
                                             rib_bands=(area > 2000.0), downpipes=(area > 1600.0))
                        else:
                            if tier_trim and area < 130.0:
                                tier = "small"
                            else:
                                tier = "mid" if (area >= 130.0 or bld.get("name") or bld.get("shop_name")) else "small"
                            emit_windows_lite(sc, info, bld, idx, FRAME_MATS[idx % len(FRAME_MATS)], tier=tier)
                            if not tier_trim:
                                add_facade_extras(sc, info, area)
                            elif area >= 90.0:
                                # minimal roof silhouette: single chimney only when near budget ceiling
                                if info["roof"] in ("gable", "hip") and _mesh_room(sc, 30):
                                    add_roof_chimney(sc, info, 0.0, 0.0, hh=0.95)
                elif info is not None and info.get("roof") != "flat" and bid not in ("way/160575472", "way/219765775"):
                    add_facade_extras(sc, info, area)
                if info is not None and bid in SHOP_SIGNS:
                    add_shop_facade_sign(sc, info, SHOP_SIGNS[bid])
                added += 1
                r_eff = math.sqrt(max(area, 4.0) / math.pi) + 1.6
                info["r_eff"] = r_eff
                infos.append(info)
                if info is not None and fkind == "rect" and (area >= 130.0 or bid in HERO_IDS or bld.get("name")):
                    cs = info["corners"]
                    e01 = (cs[1][0] - cs[0][0], cs[1][1] - cs[0][1])
                    e12 = (cs[2][0] - cs[1][0], cs[2][1] - cs[1][1])
                    l01 = math.hypot(*e01)
                    l12 = math.hypot(*e12)
                    if l01 >= l12:
                        Lc, Wc, yaw_c = l01, l12, math.atan2(e01[1], e01[0])
                    else:
                        Lc, Wc, yaw_c = l12, l01, math.atan2(e12[1], e12[0])
                    try:
                        sc.register_collision_box(
                            f"{sb['id']}_b{idx:03d}", "building", info["cx"], info["cz"],
                            Lc * 0.985, Wc * 0.985, math.degrees(yaw_c),
                            base_y=info["gmin"], height=max(3.2, info["top_y"] - info["gmin"]),
                        )
                    except Exception as exc:
                        print("cbox warn:", exc)
            except Exception as exc:
                print(f"[warn] {sb['id']} bld {idx} {bid}: {type(exc).__name__}: {exc}")
                skipped += 1

        bld_tris = sc.mesh.triangle_count()
        sc._ks_extra_cap = CAP_VERTS.get(key, 44500)
        _register_building_polys(sc, infos)
        orig_dummy = footprints_dummy
        globals()["footprints_dummy"] = lambda fp=[]: fp
        try:
            add_streetscape(sc, key, rect, gt["fsb"], existing_trees)
        finally:
            globals()["footprints_dummy"] = orig_dummy
        glb_sp = {"tree_linden_lod1.glb": "linden", "tree_oak_lod1.glb": "oak",
                  "tree_birch_lod1.glb": "birch", "tree_conifer_lod1.glb": "conifer"}
        for ti, te in enumerate(sc.tree_instances):
            sp = glb_sp.get(os.path.basename(str(te.get("glb", ""))))
            if sp is None:
                tid = str(te.get("id", "")).lower()
                sp = "linden"
                for cand in ("linden", "oak", "birch", "conifer"):
                    if tid.endswith("_" + cand):
                        sp = cand
                        break
            te["species"] = sp

        for bld in sc.building_records:
            try:
                bld.flush_faces()
            except Exception:
                pass
        finalize_clean_physics(sc)

        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, report = sc.build_and_verify(glb_path, max_mib=2.14, out_manifest_json=manifest_path, raise_on_fail=False)
        hg = report.get("hard_gates") or report
        total_struct += added
        print(f"[{sb['id']}] ok={ok} blds={added}/{len(groups[key])} skipped={skipped} "
              f"bld_tris={bld_tris} total_tris={sc.mesh.triangle_count()} total_verts={len(sc.mesh.verts)} "
              f"size={hg.get('size_mib')} MiB road_hits={hg.get('road_hits', hg.get('road_hit_count'))} "
              f"lev={hg.get('max_levitation_m', hg.get('levitation_count'))} wavy_ok={hg.get('wavy_curb_ok')} "
              f"wheel={hg.get('wheel_sink_m', hg.get('wheel_sink_count'))} "
              f"trees={len(sc.tree_instances)} cboxes={len(sc.collision_boxes)}")
        if not ok:
            print("  FAILURES:", hg.get("errors") or report.get("errors"))
            print(f"  [WARN] {sb['id']} size={hg.get('size_mib')} raw={hg.get('raw_size_mib')} verts={len(sc.mesh.verts)}")
        ins = 0.25
        bx0, bx1, bz0, bz1 = bbox
        mask = {
            "minX": round(max(bx0 + ins, x0), 2),
            "maxX": round(min(bx1 - ins, x1), 2),
            "minZ": round(max(bz0 + ins, z0), 2),
            "maxZ": round(min(bz1 - ins, z1), 2),
        }
        scene_specs.append({
            "scene": sc,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [mask],
        })

    supersedes = list(sec.get("existing_landmark_ids") or ["kassel_philippinenhof_jungfernkopf"])
    res = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=supersedes)
    # Cycle 11: attach engine `clearTrees` boxes so stock FSB ambient tile trees do not block SV sightlines
    # (esp. the foreground tree right in front of sv_commons_10 stop shelter at ~4323,-9660).
    try:
        import json as _json
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as _f:
            _lm = _json.load(_f)
        for _e in _lm.get("buildings", []):
            if _e.get("sectorId") == SECTOR_ID and _e.get("id") == "ks073_nw_east":
                _e["clearTrees"] = [
                    {"minX": 4312.0, "maxX": 4340.0, "minZ": -9684.0, "maxZ": -9650.0},  # Jungle stop camera->shelter sightline
                    {"minX": 4316.0, "maxX": 4328.0, "minZ": -9648.0, "maxZ": -9632.0},  # beyond shelter
                    {"minX": 4214.0, "maxX": 4242.0, "minZ": -9618.0, "maxZ": -9584.0},  # commons_08 Kiefernwaeldchen vista
                ]
        _res2 = ksh.register_sector_entries(SECTOR_ID, [e for e in _lm.get("buildings", []) if e.get("sectorId") == SECTOR_ID], supersedes=[])
        print("[KS-073] clearTrees patched:", _res2.get("total_buildings"), flush=True)
    except Exception as _exc:
        print("[KS-073] clearTrees patch warn:", _exc, flush=True)
    if isinstance(res, dict):
        print("[KS-073] register result:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if k in res})
    else:
        print("[KS-073] register result:", res)


if __name__ == "__main__":
    main()
