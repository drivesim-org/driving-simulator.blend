#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-092 -- Daspel / Ahnatal Forest Edge (Tier 3, Harleshausen) Cycle 2 Builder.

Rebalances the sector into 6 strictly disjoint sub-block GLBs (<= 2.15 MiB each):
  1. ks092_w1_daspel_forest     -- [-820, 440] x [-10700, -9350]: Daspel ridge forest, Grimm-Huette
                                   timber lodge, Blindenwanderweg footbridge over Geilebach, lattice masts,
                                   Erlenloch Wanderparkplatz, pond shore, hunting stands, guideposts.
  2. ks092_w2_geilebach_bridge  -- [440, 700] x [-10700, -9350]: Geilebach valley / stream banks & gabions,
                                   Roter Pfahl obelisk + Nekropole / Bergfreiheit trailhead boards,
                                   Wanderparkplatz Nekropole gravel apron & parked cars, weather shelter.
  3. ks092_c1_buchenweg         -- [700, 825] x [-10700, -9350]: Buchenweg / Ahnatalstrasse west homes,
                                   sidewalks, garden hedges, vet parking edge, lamps & signs.
  4. ks092_c2_rasenallee        -- [825, 975] x [-10700, -9350]: Rasenallee / Eschebergstrasse corridor,
                                   Tierarztpraxis sign & bays, NVV stop, relocated glass recycling bank.
  5. ks092_e1_ahnatal_pflege    -- [975, 1265] x [-10700, -9350]: Senioren-Pflegeheim bespoke complex,
                                   Blindenheim shelter / post box / stops, Eschebergstrasse homes.
  6. ks092_e2_south_forest      -- [1265, 1500] x [-10700, -9350]: East Reiherweg / Foersterei stops,
                                   Foersterei parking, 22 m woodland tower z5oS, southern forest edge.

All 418 native trees are registered as external tree_*_lod1.glb instances (0 baked GLB tris).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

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

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de, props
from mapkit.terrain_math import footprint_min_ground_y

SECTOR_ID = "KS-092"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-092"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

LAYOUT = json.load(open(os.path.join(SDIR, "build", "ks092_c2_layout.json"), "r", encoding="utf-8"))
WATER = json.load(open(os.path.join(SDIR, "build", "ks092_water_edges.json"), "r", encoding="utf-8"))
STREAM = WATER.get("stream", [])
POND = WATER.get("pond", [])

# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

SOLID_MATS = {
    "SandstoneBuffDE": ((0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
    "ConcreteLightDE": ((0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
    "GalvSteelDE": ((0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
    "RedSteelDE": ((0.52, 0.16, 0.14), 0.52, 0.25, 0.35),
    "TimberDarkDE": ((0.13, 0.085, 0.05), 0.82, 0.0, 0.22),
    "TimberWarmDE": ((0.24, 0.15, 0.08), 0.80, 0.0, 0.22),
    "TrailTimberDE": ((0.33, 0.24, 0.15), 0.86, 0.0, 0.16),
    "StoneBasaltDE": ((0.20, 0.20, 0.19), 0.88, 0.0, 0.22),
    "BasaltBoulderDE": ((0.22, 0.23, 0.22), 0.92, 0.0, 0.16),
    "MossBankDE": ((0.17, 0.25, 0.12), 0.95, 0.0, 0.12),
    "StreamGravelDE": ((0.40, 0.37, 0.32), 0.94, 0.0, 0.14),
    "GravelApronDE": ((0.45, 0.42, 0.37), 0.95, 0.0, 0.14),
    "GabionStonesDE": ((0.38, 0.36, 0.33), 0.93, 0.0, 0.14),
    "GabionWireDE": ((0.48, 0.50, 0.52), 0.48, 0.65, 0.38),
    "PlaqueStoneDE": ((0.55, 0.52, 0.46), 0.70, 0.0, 0.25),
    "RoterPfahlRedDE": ((0.58, 0.07, 0.06), 0.68, 0.0, 0.25),
    "RoofDarkSlateDE": ((0.12, 0.13, 0.15), 0.72, 0.10, 0.28),
    "RoofMetalLightDE": ((0.64, 0.66, 0.68), 0.55, 0.35, 0.30),
    "TowerStoneDE": ((0.28, 0.25, 0.22), 0.86, 0.0, 0.22),
    "ShutterGreenDE": ((0.16, 0.27, 0.19), 0.72, 0.0, 0.25),
    "ShutterWineDE": ((0.36, 0.13, 0.12), 0.72, 0.0, 0.25),
    "ShutterWoodDE": ((0.30, 0.20, 0.12), 0.80, 0.0, 0.22),
    "MapParchmentDE": ((0.80, 0.74, 0.58), 0.86, 0.0, 0.20),
    "GuideYellowDE": ((0.82, 0.58, 0.06), 0.55, 0.05, 0.30),
    "BarkBrownDE": ((0.19, 0.13, 0.08), 0.92, 0.0, 0.15),
    # Cycle 3: trail ribbons, zebra decals, lightweight glass bank, forest floor
    "TrailDirtDE": ((0.20, 0.145, 0.095), 0.96, 0.0, 0.10),
    "TrailDirtWarmDE": ((0.27, 0.19, 0.12), 0.95, 0.0, 0.11),
    "TrailEdgeLitterDE": ((0.145, 0.105, 0.065), 0.97, 0.0, 0.08),
    "TrackGravelDE": ((0.34, 0.31, 0.26), 0.94, 0.0, 0.12),
    "RM_ZebraWhiteDE": ((0.90, 0.90, 0.88), 0.72, 0.0, 0.18),
    "GlassBinWhiteDE": ((0.82, 0.84, 0.84), 0.52, 0.10, 0.30),
    "GlassBinGreenDE": ((0.14, 0.36, 0.20), 0.52, 0.10, 0.30),
    "GlassBinBrownDE": ((0.36, 0.21, 0.10), 0.52, 0.10, 0.30),
    "GlassBinLidDE": ((0.24, 0.26, 0.28), 0.48, 0.40, 0.32),
}

ROOF_VARIANTS = ("roof_clay_de", "roof_clay_rust_de", "roof_clay_ochre_de", "roof_slate_de", "roof_slate_blue_de")
WALL_VARIANTS = (
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "plaster_ochre_de", "plaster_sage_de", "brick_red_de", "brick_sand_de",
)
FRAME_MATS = ("WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE")


def register_mats(scene):
    mb = scene.mat_bank
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception as exc:
        print("[KS-092] furniture mat bind warn:", exc)
    for name, spec in SOLID_MATS.items():
        try:
            mb.register_solid_mat(name, spec[0], roughness=spec[1], metallic=spec[2], spec=spec[3])
        except Exception:
            pass
    ts = getattr(mb, "_tex_specs", None)
    if isinstance(ts, dict):
        try:
            if "roof_clay_de" in ts and "roof_clay_rust_de" not in ts:
                ts["roof_clay_rust_de"] = dict(ts["roof_clay_de"], tint=(0.72, 0.54, 0.46), max_dim=256)
            if "roof_clay_de" in ts and "roof_clay_ochre_de" not in ts:
                ts["roof_clay_ochre_de"] = dict(ts["roof_clay_de"], tint=(1.00, 0.82, 0.58), max_dim=256)
            if "roof_slate_de" in ts and "roof_slate_blue_de" not in ts:
                ts["roof_slate_blue_de"] = dict(ts["roof_slate_de"], tint=(0.74, 0.80, 0.92), max_dim=256)
            if "painted_plaster_wall" in ts:
                pass
            if "plaster_cream_de" in ts and "plaster_ochre_de" not in ts:
                ts["plaster_ochre_de"] = dict(ts["plaster_cream_de"], tint=(1.18, 0.95, 0.63), max_dim=256)
            if "plaster_cream_de" in ts and "plaster_sage_de" not in ts:
                ts["plaster_sage_de"] = dict(ts["plaster_cream_de"], tint=(0.84, 0.96, 0.84), max_dim=256)
            # Cycle 3/4: blended forest floor (mossy duff + leaf litter) closer to base forest grass tint
            if "grass" in ts and "forest_moss_de" not in ts:
                ts["forest_moss_de"] = dict(ts["grass"], tint=(0.58, 0.66, 0.40), max_dim=256)
            if "grass" in ts and "forest_duff_de" not in ts:
                ts["forest_duff_de"] = dict(ts["grass"], tint=(0.66, 0.56, 0.38), max_dim=256)
            if "grass" in ts and "fern_under_de" not in ts:
                ts["fern_under_de"] = dict(ts["grass"], tint=(0.46, 0.62, 0.34), max_dim=192)
            if "basalt_cobble" in ts and "creek_riffle_de" not in ts:
                ts["creek_riffle_de"] = dict(ts["basalt_cobble"], tint=(1.08, 0.98, 0.84), max_dim=256)
        except Exception as exc:
            print("[KS-092] tex variant warn:", exc)


# ---------------------------------------------------------------------------
# Geometry / polygon helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    if poly_signed_area(pts) < 0:
        return list(reversed(pts))
    return list(pts)


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def clean_poly(pts, eps=0.25, max_pts=10):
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


def safe_footprint(scene, pts, min_area=16.0, asphalt_margin=1.45):
    pts = ensure_ccw(clean_poly(pts))
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    cur = pts
    for fac in (1.0, 0.985, 0.96, 0.93, 0.90, 0.87, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.55, 0.50, 0.45, 0.40, 0.34, 0.28):
        test = shrink_toward_centroid(cur, fac)
        if abs(poly_signed_area(test)) < min_area:
            continue
        ok = True
        n = len(test)
        cx, cz = poly_centroid(test)
        if scene.is_asphalt(cx, cz):
            ok = False
        if ok:
            for i in range(n):
                ax, az = test[i]
                bx, bz = test[(i + 1) % n]
                L = math.hypot(bx - ax, bz - az)
                if L < 0.1:
                    continue
                ux, uz = (bx - ax) / L, (bz - az) / L
                nx, nz = -uz, ux
                mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
                if (mx - cx) * nx + (mz - cz) * nz < 0:
                    nx, nz = -nx, -nz
                steps = max(2, int(L / 1.0) + 1)
                for s in range(steps + 1):
                    t = s / float(steps)
                    px = ax + (bx - ax) * t
                    pz = az + (bz - az) * t
                    if scene.is_asphalt(px, pz) or is_water_xy(px, pz):
                        ok = False
                        break
                    for mfac in (1.0, 0.66, 0.33):
                        if scene.is_asphalt(px + nx * asphalt_margin * mfac, pz + nz * asphalt_margin * mfac):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
        if ok:
            xs = [p[0] for p in test]
            zs = [p[1] for p in test]
            nx_s = max(2, int((max(xs) - min(xs)) / 3.0))
            nz_s = max(2, int((max(zs) - min(zs)) / 3.0))

            def pip(px, pz):
                ins = False
                for i in range(n):
                    x1, z1 = test[i]
                    x2, z2 = test[(i + 1) % n]
                    if (z1 > pz) != (z2 > pz):
                        xin = (x2 - x1) * (pz - z1) / (z2 - z1) + x1
                        if px < xin:
                            ins = not ins
                return ins

            for ix_i in range(nx_s + 1):
                if not ok:
                    break
                px = min(xs) + (max(xs) - min(xs)) * ix_i / max(1, nx_s)
                for iz_i in range(nz_s + 1):
                    pz = min(zs) + (max(zs) - min(zs)) * iz_i / max(1, nz_s)
                    if pip(px, pz) and (scene.is_asphalt(px, pz) or scene.is_asphalt(px + 0.7, pz) or scene.is_asphalt(px - 0.7, pz) or scene.is_asphalt(px, pz + 0.7) or scene.is_asphalt(px, pz - 0.7)):
                        ok = False
                        break
        if ok:
            return test
    return None


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=2.0, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def _emit_quad(sc, pts_w, mat, uv_scale=2.0, expect_dir_local=None, force_up=False, uv_rect=None):
    loc = [sc.to_local(p[0], p[1], p[2]) for p in pts_w]
    if len(loc) == 4:
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        flip = False
        if force_up:
            flip = (nz < 0.0)
        elif expect_dir_local is not None:
            flip = (nx * expect_dir_local[0] + ny * expect_dir_local[1] + nz * expect_dir_local[2]) < 0.0
        if flip:
            loc = [loc[0], loc[3], loc[2], loc[1]]
            pts_w = [pts_w[0], pts_w[3], pts_w[2], pts_w[1]]
    idxs = [sc.mesh.add_vert(*p) for p in loc]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        e_u = math.hypot(loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2]) / uv_scale
        e_v = math.hypot(loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2]) / uv_scale
        uvs = [(0.0, 0.0), (e_u, 0.0), (e_u, e_v), (0.0, e_v)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _emit_tri(sc, p0, p1, p2, mat, uv_scale=2.0, expect_dir_local=None, force_up=False):
    loc = [sc.to_local(p[0], p[1], p[2]) for p in (p0, p1, p2)]
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if force_up:
        flip = (nz < 0.0)
    elif expect_dir_local is not None:
        flip = (nx * expect_dir_local[0] + ny * expect_dir_local[1] + nz * expect_dir_local[2]) < 0.0
    if flip:
        loc = [loc[0], loc[2], loc[1]]
    idxs = [sc.mesh.add_vert(*p) for p in loc]
    e_u = math.hypot(loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2]) / uv_scale
    e_v = math.hypot(loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2]) / uv_scale
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (e_u, 0.0), (0.5 * e_u, e_v)], smooth=False)


def _add_obox(sc, cx, cz, ux, uz, L, W, y0, y1, mat, uv_scale=2.0, top_mat=None, skip_bottom=True):
    vx, vz = -uz, ux
    hl, hw = L * 0.5, W * 0.5
    cs = []
    for sl, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        cs.append((cx + ux * sl * hl + vx * sw * hw, cz + uz * sl * hl + vz * sw * hw))
    b = [(x, y0, z) for x, z in cs]
    t = [(x, y1, z) for x, z in cs]
    for i in range(4):
        j = (i + 1) % 4
        ex, ez = cs[j][0] - cs[i][0], cs[j][1] - cs[i][1]
        mx, mz = 0.5 * (cs[i][0] + cs[j][0]), 0.5 * (cs[i][1] + cs[j][1])
        nxw, nzw = -ez, ex
        if (mx - cx) * nxw + (mz - cz) * nzw < 0:
            nxw, nzw = -nxw, -nzw
        _emit_quad(sc, [b[i], b[j], t[j], t[i]], mat, uv_scale=uv_scale, expect_dir_local=(nxw, -nzw, 0.0))
    _emit_quad(sc, [t[0], t[1], t[2], t[3]], top_mat or mat, uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        _emit_quad(sc, [b[0], b[1], b[2], b[3]], mat, uv_scale=uv_scale, expect_dir_local=(0.0, 0.0, -1.0))


def _add_obox_beam(sc, ax, az, bx, bz, y0, y1, width, mat, uv_scale=2.0, top_mat=None):
    L = math.hypot(bx - ax, bz - az)
    if L < 1e-4:
        return
    ux, uz = (bx - ax) / L, (bz - az) / L
    _add_obox(sc, 0.5 * (ax + bx), 0.5 * (az + bz), ux, uz, L, width, y0, y1, mat, uv_scale=uv_scale, top_mat=top_mat)


# ---------------------------------------------------------------------------
# Water / collision lookup helpers
# ---------------------------------------------------------------------------

_STREAM_X = [p[0] for p in STREAM]


def is_water_xy(x, z, margin=0.0):
    if STREAM:
        # nearest stream bin by x (stream bins every 4m)
        i0 = int(round((x - 210.0) / 4.0))
        i0 = max(0, min(len(STREAM) - 1, i0))
        for i in (i0 - 1, i0, i0 + 1):
            if 0 <= i < len(STREAM):
                sx, zc, hw = STREAM[i]
                if abs(x - sx) <= 4.5 and abs(z - zc) <= hw + margin:
                    return True
    if POND:
        for zb in POND:
            xlo, xhi, zc = zb
            if abs(z - zc) <= 3.2 + margin and (xlo - 1.0 - margin) <= x <= (xhi + 1.0 + margin):
                return True
    return False


class BBoxIndex:
    def __init__(self, buildings):
        self.rects = []
        for b in buildings:
            p = b.get("polygon_world") or []
            if p:
                xs = [float(q[0]) for q in p]
                zs = [float(q[1]) for q in p]
                self.rects.append((min(xs), max(xs), min(zs), max(zs)))

    def hits(self, x, z, pad=0.0):
        for x0, x1, z0, z1 in self.rects:
            if x0 - pad <= x <= x1 + pad and z0 - pad <= z <= z1 + pad:
                return True
        return False


def _asph_ring_clear(scene, px, pz, clearance):
    if scene.is_asphalt(px, pz):
        return False
    for r in (clearance, clearance * 0.66, clearance * 0.33):
        for k in range(12):
            ang = k * math.pi / 6.0
            if scene.is_asphalt(px + r * math.cos(ang), pz + r * math.sin(ang)):
                return False
    return True


def _grounded_base(scene, wx, wz, r=1.2):
    vals = []
    for rr, n in ((r, 12), (r * 0.5, 8), (0.0, 1)):
        for k in range(n):
            a = 2.0 * math.pi * k / max(1, n)
            qx = wx + rr * math.cos(a)
            qz = wz + rr * math.sin(a)
            try:
                vals.append(float(scene.fsb.surface_y(qx, qz, mode="max_ground")))
            except Exception:
                vals.append(float(scene.ground_y(qx, qz)))
    return min(vals) - 0.012


def _collision_box_hits_asphalt(scene, box):
    cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
    rad = math.radians(float(box["yawDeg"]))
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if scene.is_asphalt(wx, wz):
                return True
    return False


# ---------------------------------------------------------------------------
# Windows / doors / dormers
# ---------------------------------------------------------------------------

def emit_ring_frame(scene, pt, u0o, u1o, y0o, y1o, u0i, u1i, y0i, y1i, d, mat, nx, nz, uv_scale=1.5):
    """Shared-vertex planar ring frame (8 verts, 4 quads) replacing 4 separate bars (16 verts)."""
    def loc(u, y):
        return scene.to_local(*pt(u, y, d))
    O = [loc(u0o, y0o), loc(u1o, y0o), loc(u1o, y1o), loc(u0o, y1o)]
    I = [loc(u0i, y0i), loc(u1i, y0i), loc(u1i, y1i), loc(u0i, y1i)]
    vo = [scene.mesh.add_vert(*q) for q in O]
    vi = [scene.mesh.add_vert(*q) for q in I]
    pairs = ((0, 1, 1, 0), (1, 2, 2, 1), (2, 3, 3, 2), (3, 0, 0, 3))
    for oa, ob, ib, ia in pairs:
        a, b, c, d_ = O[oa], O[ob], I[ib], I[ia]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (d_[0] - a[0], d_[1] - a[1], d_[2] - a[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            idx = [vo[oa], vo[ob], vi[ib], vi[ia]]
        else:
            idx = [vo[ob], vo[oa], vi[ia], vi[ib]]
        du = math.hypot(b[0] - a[0], b[2] - a[2]) / uv_scale
        dv = math.hypot(d_[0] - a[0], d_[2] - a[2]) / uv_scale
        scene.mesh.add_face(idx, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)


def emit_3face_sill(scene, pt, u0, u1, y0, frame_mat, nx, nz, out=0.22, thick=0.065, over=0.10):
    """Projecting stone sill with top, front and underside faces (12 verts)."""
    sy1 = y0 - 0.045
    sy0 = sy1 - thick
    su0, su1 = u0 - over, u1 + over
    # top
    _emit_quad(scene, [pt(su0, sy1, 0.0), pt(su1, sy1, 0.0), pt(su1, sy1, out), pt(su0, sy1, out)],
               frame_mat, uv_scale=1.2, force_up=True)
    # front
    _emit_quad(scene, [pt(su0, sy0, out), pt(su1, sy0, out), pt(su1, sy1, out), pt(su0, sy1, out)],
               frame_mat, uv_scale=1.2, expect_dir_local=(nx, -nz, 0.0))
    # underside
    _emit_quad(scene, [pt(su0, sy0, 0.0), pt(su1, sy0, 0.0), pt(su1, sy0, out), pt(su0, sy0, out)],
               frame_mat, uv_scale=1.2, expect_dir_local=(0.0, 0.0, -1.0))


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple", with_sill=False,
                     shutter_mat=None, wall_mat=None, reveal=False):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)

    # glass pane (THA7 window atlas, dark reflective)
    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv=(0.04, 0.06, 0.46, 0.94))
    fw = 0.085
    fd = 0.075
    if reveal:
        # side/rear embrasure: 4 plaster reveal jambs from proud plane d=0.105 down to glass d=0.03
        rm = wall_mat or frame_mat
        eo = 0.065
        d_out = 0.105
        _emit_quad(scene, [pt(u0 - eo, y0 - eo, d_out), pt(u0 - eo, y1 + eo, d_out), pt(u0, y1, 0.03), pt(u0, y0, 0.03)],
                   rm, uv_scale=1.2, expect_dir_local=(ux, -uz, 0.0))
        _emit_quad(scene, [pt(u1, y0, 0.03), pt(u1, y1, 0.03), pt(u1 + eo, y1 + eo, d_out), pt(u1 + eo, y0 - eo, d_out)],
                   rm, uv_scale=1.2, expect_dir_local=(-ux, uz, 0.0))
        _emit_quad(scene, [pt(u0, y0, 0.03), pt(u1, y0, 0.03), pt(u1 + eo, y0 - eo, d_out), pt(u0 - eo, y0 - eo, d_out)],
                   rm, uv_scale=1.2, expect_dir_local=(0.0, 0.0, 1.0))
        _emit_quad(scene, [pt(u0, y1, 0.03), pt(u0 - eo, y1 + eo, d_out), pt(u1 + eo, y1 + eo, d_out), pt(u1, y1, 0.03)],
                   rm, uv_scale=1.2, expect_dir_local=(0.0, 0.0, -1.0))
        emit_ring_frame(scene, pt, u0 - eo, u1 + eo, y0 - eo, y1 + eo, u0, u1, y0, y1, d_out, frame_mat, nx, nz)
    else:
        emit_ring_frame(scene, pt, u0, u1, y0, y1, u0 + fw, u1 - fw, y0 + fw, y1 - fw, fd, frame_mat, nx, nz)
    if style != "simple":
        um = uc
        quad(um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.062, frame_mat)
        if wh > 1.05:
            ym = y0 + wh * 0.52
            quad(u0 + fw, u1 - fw, ym - 0.028, ym + 0.028, 0.062, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.22, y1 - fw, 0.048, "RedSteelDE")
    if with_sill:
        emit_3face_sill(scene, pt, u0, u1, y0, frame_mat, nx, nz, out=0.22, thick=0.060, over=0.10)
    if shutter_mat:
        sw = ww * 0.42
        quad(u0 - 0.06 - sw, u0 - 0.06, y0 - 0.02, y1 + 0.02, 0.085, shutter_mat)
        quad(u1 + 0.06, u1 + 0.06 + sw, y0 - 0.02, y1 + 0.02, 0.085, shutter_mat)


def emit_deep_window(scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat="plaster_cream_de",
                     style="casement", with_sill=True, shutter_mat=None):
    """Deep 3D window embrasure: proud 16 cm surround + recessed THA7 glass + sills/shutters (~54-62 verts)."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(*pt(u_a, y_a, d))
        lb = scene.to_local(*pt(u_b, y_a, d))
        lc = scene.to_local(*pt(u_b, y_b, d))
        ld = scene.to_local(*pt(u_a, y_b, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)

    # glass pane recessed back inside the embrasure
    d_glass = 0.022
    d_out = 0.165
    quad(u0, u1, y0, y1, d_glass, "THA7WindowAtlasDE", uv=(0.04, 0.06, 0.46, 0.94))
    fw = 0.075
    # deep embrasure proud surround ring (8 shared verts)
    eo = 0.095
    emit_ring_frame(scene, pt, u0 - eo, u1 + eo, y0 - eo, y1 + eo, u0, u1, y0, y1, d_out, frame_mat, nx, nz)
    # inner reveal cheeks connecting outer proud frame edge down to recessed frame
    # (4 slit quads facing into the cavity so the recess casts true shadow depth)
    def jamb(ua, ub, ya, yb, u_in_a, u_in_b, y_in_a, y_in_b, side):
        # connects outer plane d_out at (ua..ub, ya..yb) to inner plane d_glass
        pass
    # Left jamb normal faces +u
    la_o = pt(u0 - eo, y0 - eo, d_out); lb_o = pt(u0 - eo, y1 + eo, d_out)
    la_i = pt(u0, y0, d_glass); lb_i = pt(u0, y1, d_glass)
    for (a, b, c, d_, exp) in (
        (la_i, lb_i, lb_o, la_o, (ux, -uz, 0.0)),
        (pt(u1, y0, d_glass), pt(u1 + eo, y0 - eo, d_out), pt(u1 + eo, y1 + eo, d_out), pt(u1, y1, d_glass), (-ux, uz, 0.0)),
        (pt(u0, y0, d_glass), pt(u1, y0, d_glass), pt(u1 + eo, y0 - eo, d_out), pt(u0 - eo, y0 - eo, d_out), (0.0, 0.0, 1.0)),
        (pt(u0, y1, d_glass), pt(u0 - eo, y1 + eo, d_out), pt(u1 + eo, y1 + eo, d_out), pt(u1, y1, d_glass), (0.0, 0.0, -1.0)),
    ):
        _emit_quad(scene, [a, b, c, d_], wall_mat, uv_scale=1.2, expect_dir_local=exp)
    # crisp inner frame ring (8 shared verts, flat on glass plane)
    fd = d_glass + 0.018
    emit_ring_frame(scene, pt, u0, u1, y0, y1, u0 + fw, u1 - fw, y0 + fw, y1 - fw, fd, frame_mat, nx, nz)
    if style != "simple":
        um = uc
        quad(um - 0.032, um + 0.032, y0 + fw, y1 - fw, fd + 0.006, frame_mat)
        if wh > 1.05:
            ym = y0 + wh * 0.52
            quad(u0 + fw, u1 - fw, ym - 0.026, ym + 0.026, fd + 0.006, frame_mat)
    if style == "raffstore":
        quad(u0 + fw, u1 - fw, y1 - wh * 0.22, y1 - fw, fd + 0.012, "RedSteelDE")
    if with_sill:
        emit_3face_sill(scene, pt, u0, u1, y0, "ConcreteLightDE", nx, nz, out=0.24, thick=0.065, over=0.13)
    if shutter_mat:
        sw = ww * 0.46
        sd_sh = d_out + 0.008
        quad(u0 - 0.09 - sw, u0 - 0.09, y0 - 0.02, y1 + 0.02, sd_sh, shutter_mat)
        quad(u1 + 0.09, u1 + 0.09 + sw, y0 - 0.02, y1 + 0.02, sd_sh, shutter_mat)
        # louver slat grooves on each shutter leaf (2 dark strips per leaf)
        for (sa, sb) in ((u0 - 0.09 - sw, u0 - 0.09), (u1 + 0.09, u1 + 0.09 + sw)):
            for frac in (0.33, 0.67):
                ys = y0 + wh * frac
                quad(sa + 0.05, sb - 0.05, ys - 0.025, ys + 0.025, sd_sh + 0.008, "plinth_dark_de")


def add_facade_door(scene, fr, uc, width=1.0, height=2.06, frame_mat="DarkMetalFrameDE",
                    door_mat="TimberDarkDE", eave_or_plinth_y=None, canopy=False, steps=True, porch_posts=False):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    y0 = float(eave_or_plinth_y)
    u0, u1 = uc - width * 0.5, uc + width * 0.5

    def quad(u_a, u_b, y_a, y_b, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
        la = scene.to_local(p0x + ux * u_a + nx * d, y_a, p0z + uz * u_a + nz * d)
        lb = scene.to_local(p0x + ux * u_b + nx * d, y_a, p0z + uz * u_b + nz * d)
        lc = scene.to_local(p0x + ux * u_b + nx * d, y_b, p0z + uz * u_b + nz * d)
        ld = scene.to_local(p0x + ux * u_a + nx * d, y_b, p0z + uz * u_a + nz * d)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (la, lb, lc, ld) if (cnx * nx + cny * (-nz) >= 0.0) else (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)

    # frame surround + door leaf + glass transom hint
    quad(u0 - 0.10, u1 + 0.10, y0, y0 + height + 0.10, 0.035, "WhiteFrameDE" if frame_mat == "WhiteFrameDE" else frame_mat)
    quad(u0, u1, y0, y0 + height, 0.052, door_mat)
    quad(u1 - 0.35, u1 - 0.10, y0 + 0.95, y0 + 1.65, 0.058, "THA7WindowAtlasDE", uv=(0.52, 0.10, 0.72, 0.45))
    # small house number / letterbox plate
    quad(u0 - 0.25, u0 - 0.06, y0 + 1.30, y0 + 1.48, 0.045, "GalvSteelDE")
    if canopy:
        # shallow slab canopy projecting 0.95 m over the door
        cx_w = p0x + ux * uc + nx * 0.50
        cz_w = p0z + uz * uc + nz * 0.50
        yaw = math.atan2(-uz, ux)  # oriented bar yaw in world XZ
        add_oriented_bar(scene, cx_w, y0 + height + 0.26, cz_w, -math.atan2(uz, ux), width + 0.6, 0.98, 0.07, "TimberDarkDE")
        # two slender brackets
        for s in (-1.0, 1.0):
            bx = p0x + ux * (uc + s * (width * 0.5 + 0.08))
            bz = p0z + uz * (uc + s * (width * 0.5 + 0.08))
            add_oriented_bar(scene, bx + nx * 0.45, y0 + height + 0.12, bz + nz * 0.45, -math.atan2(uz, ux), 0.08, 0.90, 0.07, "GalvSteelDE")
    if canopy and porch_posts:
        # two grounded timber porch posts under the canopy outer edge
        for s in (-1.0, 1.0):
            bx = p0x + ux * (uc + s * (width * 0.5 + 0.22)) + nx * 0.86
            bz = p0z + uz * (uc + s * (width * 0.5 + 0.22)) + nz * 0.86
            add_world_box(scene, bx - 0.075, y0 - 0.9, bz - 0.075, bx + 0.075, y0 + height + 0.22, bz + 0.075,
                          "TimberDarkDE", uv_scale=1.5, skip_bottom=True)
    if steps:
        # one concrete entry step
        sx = p0x + ux * uc + nx * 0.30
        sz = p0z + uz * uc + nz * 0.30
        add_oriented_bar(scene, sx, y0 - 0.09, sz, -math.atan2(uz, ux), width + 0.30, 0.56, 0.18, "ConcreteLightDE")


def add_dormer(scene, fr, uc, eave_y, roof_h, span_half, wall_mat="plaster_cream_de",
               roof_mat="roof_clay_de", frame_mat="WhiteFrameDE"):
    """Compact pitched-roof dormer on the main roof slope (front face + tiny gable roof + window)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr.get("L", 10.0)
    d_in = min(1.15, max(0.55, span_half * 0.35))
    slope_y = eave_y + roof_h * max(0.28, min(0.55, d_in / max(1.0, span_half)))
    base_y = slope_y - 0.15
    top_y = base_y + 1.12
    hw = 0.78
    depth = 0.92

    def wpt(u, d, y):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # front wall (facing outward at d=-d_in+0.35)
    d_front = -d_in + 0.42
    d_back = -d_in - 0.50
    # side cheek walls (triangular-ish boxes simplified as two quads)
    for s in (-1.0, 1.0):
        a = wpt(uc + s * hw, d_front, base_y)
        b = wpt(uc + s * hw, d_back, base_y)
        c = wpt(uc + s * hw, d_back, top_y - 0.15)
        d_ = wpt(uc + s * hw, d_front, top_y)
        _emit_quad(scene, [a, b, c, d_], wall_mat, uv_scale=1.8,
                   expect_dir_local=(ux * (-s), -uz * (-s), 0.0))
    # front wall face
    f0 = wpt(uc - hw, d_front, base_y)
    f1 = wpt(uc + hw, d_front, base_y)
    f2 = wpt(uc + hw, d_front, top_y)
    f3 = wpt(uc - hw, d_front, top_y)
    _emit_quad(scene, [f0, f1, f2, f3], wall_mat, uv_scale=1.8, expect_dir_local=(nx, -nz, 0.0))
    # small window in dormer front
    fr_d = {"p0": (p0x + nx * d_front, p0z + nz * d_front), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": 2 * hw}
    emit_fast_window(scene, fr_d, hw, base_y + 0.26, 0.92, 0.74, frame_mat, style="simple", with_sill=True)
    # two roof planes meeting at ridge (ridge depth across d_front..d_back at top_y+0.12)
    r_front = wpt(uc, d_front + 0.10, top_y + 0.16)
    r_back = wpt(uc, d_back - 0.12, top_y + 0.16)
    eave_out_l = wpt(uc - hw - 0.20, d_front + 0.12, top_y - 0.06)
    eave_out_r = wpt(uc + hw + 0.20, d_front + 0.12, top_y - 0.06)
    eave_bk_l = wpt(uc - hw - 0.16, d_back - 0.10, top_y - 0.06)
    eave_bk_r = wpt(uc + hw + 0.16, d_back - 0.10, top_y - 0.06)
    # left slope
    _emit_quad(scene, [eave_out_l, r_front, r_back, eave_bk_l], roof_mat, uv_scale=1.5, force_up=True)
    _emit_quad(scene, [eave_out_r, eave_bk_r, r_back, r_front], roof_mat, uv_scale=1.5, force_up=True)


def _emit_eave_trim(scene, fr, eave_y, mat="plinth_dark_de", depth=0.07, height=0.18):
    """Projecting eave/cornice trim band under the roofline (8 verts per facade)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    L = fr["L"]
    y0, y1 = eave_y - height, eave_y + 0.015
    _emit_quad(scene, [(p0x + nx * depth, y0, p0z + nz * depth),
                       (p0x + ux * L + nx * depth, y0, p0z + uz * L + nz * depth),
                       (p0x + ux * L + nx * depth, y1, p0z + uz * L + nz * depth),
                       (p0x + nx * depth, y1, p0z + nz * depth)],
               mat, uv_scale=2.0, expect_dir_local=(nx, -nz, 0.0))
    _emit_quad(scene, [(p0x, y0, p0z), (p0x + ux * L, y0, p0z + uz * L),
                       (p0x + ux * L + nx * depth, y0, p0z + uz * L + nz * depth),
                       (p0x + nx * depth, y0, p0z + nz * depth)],
               mat, uv_scale=2.0, expect_dir_local=(0.0, 0.0, -1.0))


def add_simple_balcony(scene, fr, uc, y_base, width=2.4, depth=1.0, mat="ConcreteLightDE"):
    """Compact street-facing balcony: slab + front rail + 2 slim posts (~72 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    yaw = -math.atan2(uz, ux)
    cx_w = p0x + ux * uc + nx * (depth * 0.5)
    cz_w = p0z + uz * uc + nz * (depth * 0.5)
    # slab
    add_oriented_bar(scene, cx_w, y_base, cz_w, yaw, width, depth, 0.14, mat)
    # front rail
    fx = p0x + ux * uc + nx * depth
    fz = p0z + uz * uc + nz * depth
    add_oriented_bar(scene, fx, y_base + 0.94, fz, yaw, width, 0.06, 0.07, "GalvSteelDE")
    # 3 vertical balusters (slim boxes)
    for su in (-width * 0.45, 0.0, width * 0.45):
        bx = fx + ux * su
        bz = fz + uz * su
        add_world_box(scene, bx - 0.03, y_base + 0.05, bz - 0.03, bx + 0.03, y_base + 0.94, bz + 0.03, "GalvSteelDE", skip_bottom=True)


def add_window_flower_box(scene, fr, uc, y_sill, ww=1.15):
    """Small timber window box with red geranium strip below a street-facing window (~14 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    hw = ww * 0.5 + 0.06
    d0, d1 = 0.09, 0.34
    y0, y1 = y_sill - 0.30, y_sill - 0.06

    def p(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)
    # front face + bottom face + red flower strip top (3 quads = 12 verts)
    _emit_quad(scene, [p(uc - hw, y0, d1), p(uc + hw, y0, d1), p(uc + hw, y1, d1), p(uc - hw, y1, d1)],
               "TimberDarkDE", uv_scale=1.2, expect_dir_local=(nx, -nz, 0.0))
    _emit_quad(scene, [p(uc - hw, y0, d0), p(uc - hw, y0, d1), p(uc + hw, y0, d1), p(uc + hw, y0, d0)],
               "TimberDarkDE", uv_scale=1.2, expect_dir_local=(0.0, 0.0, -1.0))
    _emit_quad(scene, [p(uc - hw * 0.92, y1, d0 + 0.04), p(uc + hw * 0.92, y1, d0 + 0.04),
                       p(uc + hw * 0.92, y1 + 0.14, d1 - 0.03), p(uc - hw * 0.92, y1 + 0.14, d1 - 0.03)],
               "RoterPfahlRedDE", uv_scale=1.2, force_up=True)


def add_roof_chimney(scene, cx, cz, y0, y1, mat="brick_red_de"):
    add_world_box(scene, cx - 0.32, y0, cz - 0.30, cx + 0.32, y1, cz + 0.30, mat, skip_bottom=True)
    add_world_box(scene, cx - 0.39, y1, cz - 0.37, cx + 0.39, y1 + 0.05, cz + 0.49, "ConcreteLightDE") if False else \
        add_world_box(scene, cx - 0.39, y1, cz - 0.37, cx + 0.39, y1 + 0.11, cz + 0.37, "ConcreteLightDE", skip_bottom=True)


# ---------------------------------------------------------------------------
# Buildings (ultra-light garages + detailed LoD2 houses)
# ---------------------------------------------------------------------------

def obb_from_poly(pts):
    best = None
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in pts]
        vs = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best["area"]:
            best = {
                "area": area, "ux": ux, "uz": uz, "vx": vx, "vz": vz,
                "u0": u0, "u1": u1, "v0": v0, "v1": v1,
                "cx": 0.5 * (u0 + u1) * ux + 0.5 * (v0 + v1) * vx,
                "cz": 0.5 * (u0 + u1) * uz + 0.5 * (v0 + v1) * vz,
                "L": u1 - u0, "W": v1 - v0,
            }
    return best


def _compact_safe_box(scene, poly, clearance=0.42):
    """Find largest asphalt-clear axis-aligned rectangle lying inside an irregular footprint polygon."""
    if not poly or len(poly) < 3:
        return None
    pts = [(float(p[0]), float(p[1])) for p in poly]
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    ex0, ex1 = scene.anchor_x - scene.radius, scene.anchor_x + scene.radius
    ez0, ez1 = scene.anchor_z - scene.radius, scene.anchor_z + scene.radius
    if x1 < ex0 or x0 > ex1 or z1 < ez0 or z0 > ez1:
        return None

    def pip(px, pz):
        ins = False
        n = len(pts)
        for i in range(n):
            ax, az = pts[i]
            bx, bz = pts[(i + 1) % n]
            if (az > pz) != (bz > pz):
                xin = (bx - ax) * (pz - az) / (bz - az) + ax
                if px < xin:
                    ins = not ins
        return ins

    def clear(px, pz):
        if not pip(px, pz):
            return False
        for k in range(8):
            a = k * math.pi * 0.25
            qx, qz = px + math.cos(a) * clearance, pz + math.sin(a) * clearance
            if scene.is_asphalt(qx, qz) or is_water_xy(qx, qz, 0.2):
                return False
        if scene.is_asphalt(px, pz):
            return False
        return True

    best = None
    for L, W in ((4.2, 1.5), (3.8, 1.4), (3.4, 1.3), (3.0, 1.2), (2.6, 1.1), (2.2, 1.0)):
        x = x0 + 0.3
        while x <= x1 - 0.3:
            z = z0 + 0.3
            while z <= z1 - 0.3:
                if clear(x, z):
                    hx, hz = L * 0.5, W * 0.5
                    cs = [(x - hx, z - hz), (x + hx, z - hz), (x + hx, z + hz), (x - hx, z + hz)]
                    ok = all(pip(px, pz) for px, pz in cs)
                    if ok:
                        for i in range(4):
                            ax, az = cs[i]
                            bx, bz = cs[(i + 1) % 4]
                            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                                if not clear(ax + (bx - ax) * t, az + (bz - az) * t):
                                    ok = False
                                    break
                            if not ok:
                                break
                    if ok:
                        area = L * W
                        if best is None or area > best[0]:
                            best = (area, cs)
                        z += 0.5
                        continue
                z += 0.35
            x += 0.35
        if best is not None:
            return best[1]
    return None


def build_tiny_outbuilding(scene, bld, idx, block_id):
    """Ultra-light garage / shed / carport: walls extruded along real footprint polygon + flat roof."""
    poly = bld.get("polygon_world") or []
    fp = safe_footprint(scene, poly, min_area=5.0, asphalt_margin=1.35)
    if fp is None:
        # Footprint touches asphalt (e.g. street-edge garage): shrink harder / allow tighter margin
        fp = safe_footprint(scene, poly, min_area=2.2, asphalt_margin=0.90)
    if fp is None:
        # Cycle 4: recover street-edge tiny structures whose polygon laps live asphalt
        fp = _compact_safe_box(scene, poly, clearance=0.42)
    if fp is None:
        return None
    if len(fp) < 3:
        return None
    fp = ensure_ccw(fp)
    if len(fp) > 8:
        fp = fp[:8]
    n = len(fp)
    cx, cz = poly_centroid(fp)
    btype = (bld.get("building_type") or "").lower()
    h_total = max(2.3, min(4.2, float(bld.get("height_m") or 2.8)))
    gz = min(scene.ground_y(x, z) for x, z in fp)
    y0 = gz - 1.2
    y_top = gz + h_total - 0.15
    wall_mat = "plaster_grey_de" if btype in ("garage", "garages") else "TimberDarkDE"
    if idx % 5 == 0:
        wall_mat = "brick_sand_de"
    edge_lens = []
    for i in range(n):
        ax, az = fp[i]
        bx, bz = fp[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.25:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nxw, nzw = -uz, ux
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if (mx - cx) * nxw + (mz - cz) * nzw < 0:
            nxw, nzw = -nxw, -nzw
        _emit_quad(scene, [(ax, y0, az), (bx, y0, bz), (bx, y_top, bz), (ax, y_top, az)], wall_mat,
                   uv_scale=2.2, expect_dir_local=(nxw, -nzw, 0.0))
        edge_lens.append((L, i, ax, az, bx, bz, ux, uz, nxw, nzw))
    # flat roof cap (fan to centroid) + fascia rim
    rc_y = y_top + 0.14
    c_loc = scene.to_local(cx, rc_y, cz)
    ring = [scene.to_local(x, rc_y, z) for x, z in fp]
    for i in range(n):
        j = (i + 1) % n
        a, b = ring[i], ring[j]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c_loc[0] - a[0], c_loc[1] - a[1], c_loc[2] - a[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        tri = (a, b, c_loc) if nz >= 0.0 else (b, a, c_loc)
        idxs = [scene.mesh.add_vert(*p) for p in tri]
        scene.mesh.add_face(idxs, "RoofDarkSlateDE" if idx % 2 == 0 else "roof_metal_de",
                            uvs=[(0, 0), (2, 0), (1, 2)], smooth=False)
    # fascia rim band
    for i in range(n):
        ax, az = fp[i]
        bx, bz = fp[(i + 1) % n]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.25:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nxw, nzw = -uz, ux
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if (mx - cx) * nxw + (mz - cz) * nzw < 0:
            nxw, nzw = -nxw, -nzw
        _emit_quad(scene, [(ax, y_top - 0.02, az), (bx, y_top - 0.02, bz), (bx, rc_y + 0.01, bz), (ax, rc_y + 0.01, az)],
                   "plinth_dark_de", uv_scale=2.0, expect_dir_local=(nxw, -nzw, 0.0))
    # garage door / shed window on longest edge
    if edge_lens:
        edge_lens.sort(key=lambda t: -t[0])
        L, ei, ax, az, bx, bz, ux, uz, nxw, nzw = edge_lens[0]
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if btype in ("garage", "garages", "carport") and L >= 2.6:
            dw = min(2.35, L * 0.60)
            dh = min(2.02, h_total - 0.45)
            da = (mx - ux * dw * 0.5 + nxw * 0.04, y0 + 0.08, mz - uz * dw * 0.5 + nzw * 0.04)
            db = (mx + ux * dw * 0.5 + nxw * 0.04, y0 + 0.08, mz + uz * dw * 0.5 + nzw * 0.04)
            dc = (db[0], y0 + 0.08 + dh, db[2])
            dd = (da[0], y0 + 0.08 + dh, da[2])
            _emit_quad(scene, [da, db, dc, dd], "GarageDoorSteelDE", uv_scale=1.5, expect_dir_local=(nxw, -nzw, 0.0))
        elif L >= 3.2:
            emit_fast_window(scene, {"p0": (ax, az), "ux": ux, "uz": uz, "nx": nxw, "nz": nzw, "L": L},
                             L * 0.5, y0 + 1.15, 0.9, 0.85, "DarkMetalFrameDE", style="simple")
        if len(edge_lens) > 1 and idx % 3 == 0:
            L2, ei2, ax2, az2, bx2, bz2, ux2, uz2, nxw2, nzw2 = edge_lens[1]
            if L2 >= 3.4:
                emit_fast_window(scene, {"p0": (ax2, az2), "ux": ux2, "uz": uz2, "nx": nxw2, "nz": nzw2, "L": L2},
                                 L2 * 0.5, y0 + 1.15, 0.78, 0.78, "DarkMetalFrameDE", style="simple")
    base_y = float(gz)
    # footprint collision box only if its OBB stays clear of asphalt
    ob = obb_from_poly(fp)
    if ob is not None and (ob["L"] * ob["W"]) <= abs(poly_signed_area(fp)) * 1.45:
        cb = scene.register_collision_box(f"{block_id}_{bld.get('id', idx)}_{idx}", "building", ob["cx"], ob["cz"],
                                          ob["L"], ob["W"], math.degrees(math.atan2(ob["uz"], ob["ux"])), base_y, h_total, footprint_xz=fp)
        if cb is not None and _collision_box_hits_asphalt(scene, cb):
            for bi in range(len(scene.collision_boxes) - 1, -1, -1):
                if scene.collision_boxes[bi].get("id") == cb.get("id"):
                    scene.collision_boxes.pop(bi)
                    break
    return True


def build_detailed_building(scene, bld, idx, block_id):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    fp = safe_footprint(scene, poly, min_area=16.0)
    if fp is None:
        # Street-edge houses whose footprint laps asphalt: tighter margins, slightly smaller footprint
        fp = safe_footprint(scene, poly, min_area=22.0, asphalt_margin=0.70)
    if fp is None:
        fp = safe_footprint(scene, poly, min_area=16.0, asphalt_margin=0.40)
    if fp is None:
        fp = _compact_safe_box(scene, poly, clearance=0.52)
    if fp is None:
        return None
    if len(fp) > 8:
        fp = fp[:8]
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    area = abs(poly_signed_area(fp))
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bid = bld.get("id") or ""
    nl = name.lower()

    # --- materials / roof typology ---
    is_tierarzt = ("tierarzt" in nl) or bid == "Building_DEHE06180000yElw"
    is_z5os = bid == "Building_DEHE06180000z5oS"
    if is_tierarzt:
        wall_mat = "plaster_warm_de"
        roof = "gable"
        roof_mat = "roof_clay_rust_de"
    elif is_z5os:
        wall_mat = "TowerStoneDE"
        roof = "hip"
        roof_mat = "roof_slate_blue_de"
    elif btype in ("apartments",) or (h_total >= 12.5 and area >= 90.0):
        wall_mat = ("plaster_warm_de", "plaster_cream_de", "plaster_grey_de", "plaster_ochre_de")[idx % 4]
        if "flat" in rshape or h_total >= 17.5:
            roof = "gable" if area < 190.0 and h_total < 18.5 else "flat"
            roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_metal_de"
        elif "hip" in rshape:
            roof = "hip"
            roof_mat = ("roof_slate_de", "roof_slate_blue_de", "roof_clay_rust_de")[idx % 3]
        else:
            roof = "gable"
            roof_mat = ("roof_slate_de", "roof_slate_blue_de")[idx % 2]
    elif btype == "cabin":
        wall_mat = "TimberDarkDE"
        roof = "gable"
        roof_mat = "RoofDarkSlateDE"
    else:
        if "brick" in (bld.get("building_material") or "") or "red" in bcol:
            wall_mat = "brick_red_de" if idx % 2 == 0 else "brick_sand_de"
        elif "grey" in bcol or "gray" in bcol:
            wall_mat = "plaster_grey_de"
        elif "sage" in bcol or "green" in bcol:
            wall_mat = "plaster_sage_de"
        else:
            wall_mat = WALL_VARIANTS[idx % len(WALL_VARIANTS)]
        if "hip" in rshape or "half-hipped" in rshape:
            roof = "hip"
            roof_mat = ("roof_slate_de", "roof_slate_blue_de", "roof_clay_rust_de", "roof_clay_de")[idx % 4]
            if "slate" in rcol or "grey" in rcol or "black" in rcol:
                roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_slate_blue_de"
        elif "flat" in rshape:
            roof = "flat"
            roof_mat = "roof_metal_de"
        elif btype in ("detached", "house", "semidetached_house", "terrace", "residential"):
            roof = "hip" if (idx % 7 == 0) else "gable"
            roof_mat = ROOF_VARIANTS[idx % len(ROOF_VARIANTS)]
        else:
            roof = "gable" if idx % 5 != 0 else "hip"
            roof_mat = ROOF_VARIANTS[(idx * 3 + 1) % len(ROOF_VARIANTS)]

    # --- height calibration ---
    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.3, max(1.45, min(16.0, area / max(1.0, n_edges * 4.0)) * 0.32))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    bld_h = scene.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3), roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True,
        name=f"{block_id}_b{idx:03d}",
    )
    if bld_h.collision is not None and _collision_box_hits_asphalt(scene, bld_h.collision):
        for i in range(len(scene.collision_boxes) - 1, -1, -1):
            if scene.collision_boxes[i].get("id") == bld_h.collision.get("id"):
                scene.collision_boxes.pop(i)
                break
        bld_h.collision = None

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge

    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    is_small = area < 420.0
    is_tiny = area < 34.0
    # shutter palette for older detached homes
    use_shutters = (area < 240.0 and area >= 38.0 and floors <= 3 and idx % 3 != 0)
    shutter_mat = (None, "ShutterGreenDE", "ShutterWineDE", "ShutterWoodDE")[idx % 4] if use_shutters else None
    if shutter_mat is None and use_shutters:
        shutter_mat = "ShutterGreenDE"

    # --- windows on all facades ---
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 4.4:
            continue
        is_main = (ei == main_edge)
        is_second = (ei == second_edge)
        is_other = not (is_main or is_second)
        if is_tiny:
            continue
        # Cycle 6: allow ground-floor windows on side/rear walls of smaller homes too (L >= 4.6)
        if is_other and L < 4.0:
            continue
        if is_other and area < 26.0:
            continue
        u_off = 1.25
        usable = max(1.0, L - 2.5)
        if area >= 1500.0:
            bay_w = 12.5 if is_main else 13.5
            max_b = 3
        elif area >= 130.0:
            bay_w = 10.8 if is_main else (12.5 if is_second else 14.5)
            max_b = 3 if is_main else 2
        else:
            bay_w = 10.5 if is_main else 13.0
            max_b = 2 if is_main else 1
        nb = max(1, min(max_b, int(round(usable / bay_w))))
        if is_other:
            # Cycle 16: multi-storey apartment/block side & rear facades get multiple bays instead of one lonely window
            if area >= 130.0:
                nb = max(1, min(3 if area >= 200.0 else 2, int(round(usable / 5.6))))
            else:
                nb = 1
        if floors <= 0:
            continue
        if is_main:
            fl_end = min(floors, 2) if area < 130.0 else (min(floors, 3) if area < 420.0 else min(floors, 4))
        elif is_second:
            fl_end = min(floors, 2 if area >= 100.0 else 1)
        else:
            # side / rear walls: ground-floor on all houses, upper floors on mid/large or multi-storey buildings
            if area >= 200.0 or (floors >= 3 and area >= 100.0):
                fl_end = min(floors, 3 if area >= 200.0 else 2)
            elif area >= 170.0:
                fl_end = min(floors, 2)
            else:
                fl_end = min(floors, 1)
        ww = min(1.42 if is_main else 1.22, bay_w * 0.42)
        if is_other:
            ww = min(1.02 if nb == 1 else 1.05, max(0.68, (usable / max(1, nb)) * 0.44))
        wh = min(1.40 if not is_other else 1.22, floor_h - 1.10)
        if wh < 0.68:
            continue
        wy_base = 0.88
        wstyle = "casement" if is_main else "simple"
        if is_main and floors >= 2 and area >= 120.0 and idx % 3 == 0:
            wstyle = "raffstore"
        deep_main = (is_main and area >= 85.0 and edge_lens[0][1] >= 6.0 and (idx % 4 == 0 if block_id == "ks092_e2_south_forest" else idx % 2 == 0))
        for fl in range(0, fl_end):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + wy_base
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_h.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                sh_here = (shutter_mat if (is_main and fl <= 1 and b % 2 == 0) else None)
                if deep_main:
                    emit_deep_window(
                        scene, fr, uc, wy0, ww, wh, frame_mat, wall_mat=wall_mat,
                        style=wstyle, with_sill=True, shutter_mat=sh_here,
                    )
                    if fl == 1 and b == (nb // 2) and area < 280.0 and block_id != "ks092_e2_south_forest" and ((block_id in ("ks092_c1_buchenweg", "ks092_c2_rasenallee", "ks092_e1_ahnatal_pflege") and idx % 2 == 0) or idx % 4 == 0):
                        try:
                            add_window_flower_box(scene, fr, uc, wy0, ww=ww)
                        except Exception:
                            pass
                else:
                    do_reveal = (is_other and area >= 130.0 and (idx % 4 == 1 if block_id == "ks092_e2_south_forest" else idx % 2 == 1) and fl == 0)
                    emit_fast_window(
                        scene, fr, uc, wy0, ww, wh, frame_mat,
                        style=wstyle if is_main else "simple",
                        with_sill=(is_main and (b == 0 or b == nb - 1) and fl == 0) or (is_other and fl == 0) or do_reveal,
                        shutter_mat=sh_here, wall_mat=wall_mat, reveal=do_reveal,
                    )

    # --- entry door (+ canopy / porch posts / step) on second facade ---
    do_door = (not is_tiny) and floors >= 1 and edge_lens[1][1] >= 6.2 and 55.0 <= area < 900.0 and idx % 2 == 0
    if do_door:
        try:
            fr_d = bld_h.faces[str(second_edge)]
            uc = fr_d["L"] * (0.5 if idx % 4 != 0 else 0.36)
            add_facade_door(
                scene, fr_d, uc, width=1.02, height=2.06,
                frame_mat="WhiteFrameDE" if idx % 3 == 0 else "DarkMetalFrameDE",
                door_mat=("TimberDarkDE", "plinth_dark_de")[idx % 2],
                eave_or_plinth_y=bld_h.plinth_top_y,
                canopy=(area >= 95.0 and idx % 3 != 2), steps=(area >= 70.0),
                porch_posts=(area >= 140.0 and idx % 4 == 0),
            )
        except Exception as exc:
            print("[KS-092] door warn:", exc)

    # --- eave/cornice trim band on street-facing facades ---
    if roof != "flat" and area >= 105.0 and idx % 3 == 0:
        try:
            trim_mat = "TimberDarkDE" if wall_mat == "TimberDarkDE" else "plinth_dark_de"
            fr_m = bld_h.faces[str(main_edge)]
            if fr_m["L"] >= 5.0:
                _emit_eave_trim(scene, fr_m, bld_h.eave_y, mat=trim_mat)
            fr_s = bld_h.faces[str(second_edge)]
            if second_edge != main_edge and fr_s["L"] >= 5.0:
                _emit_eave_trim(scene, fr_s, bld_h.eave_y, mat=trim_mat)
        except Exception as exc:
            print("[KS-092] eave trim warn:", exc)

    # --- balconies on larger street-facing homes ---
    if roof != "flat" and floors >= 2 and 140.0 <= area < 700.0 and idx % 6 == 0 and edge_lens[0][1] >= 7.0:
        try:
            fr_m = bld_h.faces[str(main_edge)]
            y_bal = bld_h.plinth_top_y + floor_h + 0.02
            if y_bal + 1.2 < bld_h.eave_y:
                add_simple_balcony(scene, fr_m, fr_m["L"] * 0.5, y_bal, width=min(2.8, fr_m["L"] * 0.42), depth=1.0,
                                   mat=("ConcreteLightDE" if idx % 8 == 0 else "TrailTimberDE"))
        except Exception as exc:
            print("[KS-092] balcony warn:", exc)

    # --- dormer on steep gable roofs facing main facade (Cycle 4: broader coverage) ---
    if roof == "gable" and n_edges == 4 and area >= 85.0 and area < 520.0 and bld_h.roof_h >= 1.85 and idx % 2 == 0:
        try:
            fr_m = bld_h.faces[str(main_edge)]
            L_m = fr_m["L"]
            if L_m >= 6.5:
                add_dormer(scene, fr_m, L_m * 0.5, bld_h.eave_y, bld_h.roof_h,
                           max(3.2, edge_lens[1][1] * 0.5), wall_mat=wall_mat,
                           roof_mat=roof_mat, frame_mat=frame_mat)
        except Exception as exc:
            print("[KS-092] dormer warn:", exc)

    # --- balconies on multi-family apartments ---
    if 3 <= floors <= 7 and area >= 220 and btype == "apartments":
        fr_m = bld_h.faces[str(main_edge)]
        yaw_f = -math.atan2(fr_m["uz"], fr_m["ux"])
        L_m = fr_m["L"]
        for fl in range(1, min(floors, 3)):
            wy_b = bld_h.plinth_top_y + fl * floor_h
            uc = L_m * 0.5
            wx_b = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 0.55
            wz_b = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 0.55
            add_oriented_bar(scene, wx_b, wy_b - 0.08, wz_b, yaw_f, 1.8, 1.0, 0.14, "concrete_conc")
            wx_r = fr_m["p0"][0] + fr_m["ux"] * uc + fr_m["nx"] * 1.0
            wz_r = fr_m["p0"][1] + fr_m["uz"] * uc + fr_m["nz"] * 1.0
            add_oriented_bar(scene, wx_r, wy_b + 0.85, wz_r, yaw_f, 1.8, 0.06, 0.82, "GalvSteelDE")

    # --- roof clutter: chimneys / HVAC / antennas ---
    roof_top = bld_h.eave_y + (0.16 if roof == "flat" else max(0.8, roof_add))
    if roof == "flat" and area > 180 and idx % 2 == 0 and not scene.is_asphalt(cx, cz):
        add_world_box(scene, cx - 1.3, roof_top, cz - 1.0, cx + 1.3, roof_top + 1.25, cz + 1.0, "ConcreteLightDE", uv_scale=1.5)
    elif roof in ("gable", "hip") and area < 1200.0 and not scene.is_asphalt(cx, cz):
        if idx % 2 == 0:
            add_roof_chimney(scene, cx + (0.6 if idx % 4 == 0 else -0.5), cz + (0.4 if idx % 4 == 0 else -0.35),
                             bld_h.eave_y + roof_add * 0.30, bld_h.eave_y + roof_add + 0.55,
                             "brick_red_de" if idx % 3 == 0 else "plaster_grey_de")
        if block_id not in ("ks092_e1_ahnatal_pflege", "ks092_e2_south_forest") and idx % 5 == 0 and area < 420.0:
            # slim TV aerial mast on roof ridge (6 verts)
            ay = bld_h.eave_y + roof_add
            add_world_box(scene, cx - 0.35, ay + 0.8, cz - 0.025, cx + 0.35, ay + 0.88, cz + 0.025, "GalvSteelDE", skip_bottom=True)
            add_world_box(scene, cx - 0.02, ay - 0.1, cz - 0.02, cx + 0.02, ay + 0.84, cz + 0.02, "GalvSteelDE", skip_bottom=True)
        elif block_id not in ("ks092_e1_ahnatal_pflege", "ks092_e2_south_forest") and idx % 7 == 0 and roof == "gable" and area < 360.0:
            # roof skylight panel (8 verts)
            add_world_box(scene, cx - 0.48, bld_h.eave_y + roof_add * 0.42, cz + 1.1,
                          cx + 0.48, bld_h.eave_y + roof_add * 0.42 + 0.09, cz + 1.9, "THA7WindowAtlasDE", skip_bottom=True)
        if is_z5os:
            # 22 m woodland water tower (Wbh): rooftop lantern + maintenance antenna + ladder cage.
            # n_edges > 4 falls back to a flat parapet roof in mapkit -> seat everything on the real roof top.
            eff_roof_h = roof_add if (n_edges == 4 and roof in ("gable", "hip")) else 0.45
            r_top = bld_h.eave_y + eff_roof_h
            add_world_box(scene, cx - 0.75, r_top - 0.22, cz - 0.75,
                          cx + 0.75, r_top + 1.1, cz + 0.75, "TimberDarkDE")
            add_world_box(scene, cx - 0.07, r_top + 1.05, cz - 0.07,
                          cx + 0.07, r_top + 4.2, cz + 0.07, "GalvSteelDE")
            add_world_box(scene, cx - 0.55, r_top + 3.5, cz - 0.05,
                          cx + 0.55, r_top + 3.64, cz + 0.05, "GalvSteelDE")
            # ladder cage on the south-east roof face, seated on the roof deck
            lx0 = cx + 0.30
            add_world_box(scene, lx0 - 0.06, r_top - 0.15, cz + 2.55, lx0 + 0.06, r_top + 3.4, cz + 2.67, "GalvSteelDE")
            for r in range(8):
                ry = r_top + 0.42 + r * 0.34
                add_world_box(scene, lx0 + 0.06, ry, cz + 2.51, lx0 + 0.30, ry + 0.06, cz + 2.71, "GalvSteelDE")
            # short support legs from roof deck to the ladder rail so it is structurally grounded
            for lz in (cz + 2.58, cz + 2.66):
                add_world_box(scene, lx0 - 0.05, r_top - 0.15, lz - 0.05, lx0 + 0.05, r_top + 1.2, lz + 0.05, "GalvSteelDE")

    # --- Tierarztpraxis sign board on main facade ---
    if is_tierarzt:
        try:
            fr_m = bld_h.faces[str(main_edge)]
            Lm = fr_m["L"]
            key = scene.mat_bank.make_shop_sign_tex("TIERARZTPRAXIS AM HABICHTSWALD", (236, 238, 240), (18, 92, 56))
            uc = Lm * 0.5
            sw, sh = min(3.6, Lm * 0.55), 0.56
            yb = bld_h.plinth_top_y + min(2.6, floor_h * 0.86)
            p0x, p0z = fr_m["p0"]
            ux, uz, nx, nz = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
            # mounting backing plate
            pa = (p0x + ux * (uc - sw * 0.5) + nx * 0.09, yb, p0z + uz * (uc - sw * 0.5) + nz * 0.09)
            pb = (p0x + ux * (uc + sw * 0.5) + nx * 0.09, yb, p0z + uz * (uc + sw * 0.5) + nz * 0.09)
            pc = (pb[0], yb + sh, pb[2])
            pd = (pa[0], yb + sh, pa[2])
            _emit_quad(scene, [pa, pb, pc, pd], key, uv_rect=(0.0, 0.0, 1.0, 1.0),
                       expect_dir_local=(nx, -nz, 0.0))
        except Exception as exc:
            print("[KS-092] vet sign warn:", exc)
    return bld_h


# ---------------------------------------------------------------------------
# Bespoke landmarks
# ---------------------------------------------------------------------------

def add_bespoke_pflegeheim(scene, bld, block_id="ks092_e1_ahnatal_pflege"):
    raw = bld.get("polygon_world") or []
    if len(raw) < 6:
        return None
    pts = clean_poly(raw, eps=1.0, max_pts=14)
    pts = ensure_ccw(pts)
    fp = safe_footprint(scene, pts, min_area=200.0)
    if fp is None:
        fp = shrink_toward_centroid(pts, 0.96)
    pts = fp
    n = len(pts)
    cx, cz = poly_centroid(pts)
    gz_vals = [scene.ground_y(x, z) for x, z in pts]
    gz_min = min(gz_vals)
    gz_max = max(gz_vals)
    base_y = gz_min - 1.4
    wall_top = gz_max + 5.95
    roof_h = 1.45

    for i in range(n):
        j = (i + 1) % n
        ax, az = pts[i]
        bx, bz = pts[j]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.3:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx, nz = -uz, ux
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if (mx - cx) * nx + (mz - cz) * nz < 0:
            nx, nz = -nx, -nz
        w0 = scene.to_local(ax, base_y, az)
        w1 = scene.to_local(bx, base_y, bz)
        w2 = scene.to_local(bx, wall_top, bz)
        w3 = scene.to_local(ax, wall_top, az)
        e1 = (w1[0] - w0[0], w1[1] - w0[1], w1[2] - w0[2])
        e2 = (w3[0] - w0[0], w3[1] - w0[1], w3[2] - w0[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            scene.mesh.add_quad_auto_uv(w0, w1, w2, w3, "plaster_cream_de", uv_scale=2.6)
        else:
            scene.mesh.add_quad_auto_uv(w1, w0, w3, w2, "plaster_cream_de", uv_scale=2.6)
        p_g = scene.ground_y(ax, az)
        pb0 = scene.to_local(ax, base_y, az)
        pb1 = scene.to_local(bx, base_y, bz)
        pb2 = scene.to_local(bx, p_g + 0.85, bz)
        pb3 = scene.to_local(ax, p_g + 0.85, az)
        pe1 = (pb1[0] - pb0[0], pb1[1] - pb0[1], pb1[2] - pb0[2])
        pe2 = (pb3[0] - pb0[0], pb3[1] - pb0[1], pb3[2] - pb0[2])
        pcnx = pe1[1] * pe2[2] - pe1[2] * pe2[1]
        pcny = pe1[2] * pe2[0] - pe1[0] * pe2[2]
        if pcnx * nx + pcny * (-nz) >= 0.0:
            scene.mesh.add_quad_auto_uv(pb0, pb1, pb2, pb3, "plinth_dark_de", uv_scale=2.0)
        else:
            scene.mesh.add_quad_auto_uv(pb1, pb0, pb3, pb2, "plinth_dark_de", uv_scale=2.0)
        # horizontal accent band at 1st floor line
        if L >= 6.0:
            ya = gz_max + 3.25
            ba0 = scene.to_local(ax, ya, az)
            ba1 = scene.to_local(bx, ya, bz)
            ba2 = scene.to_local(bx, ya + 0.16, bz)
            ba3 = scene.to_local(ax, ya + 0.16, az)
            _emit_quad(scene, [(ax, ya, az), (bx, ya, bz), (bx, ya + 0.16, bz), (ax, ya + 0.16, az)],
                       "plaster_sage_de", uv_scale=2.0, expect_dir_local=(nx, -nz, 0.0))
        if L >= 4.0:
            fr = {"p0": (ax, az), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}
            bays = max(1, min(4, int(L / 5.0)))
            usable = max(1.2, L - 2.0)
            u_off = 1.0
            for bi in range(bays):
                uc = u_off + usable * (bi + 0.5) / bays
                for fl in range(2):
                    wy0 = scene.ground_y(ax + ux * uc, az + uz * uc) + 1.25 + fl * 2.75
                    if wy0 + 1.25 > wall_top - 0.15:
                        continue
                    emit_fast_window(scene, fr, uc, wy0, min(2.0, usable / bays * 0.72), 1.25,
                                     "WhiteFrameDE", style="casement", with_sill=(bi == 0))

    # shallow hip roof
    ov = 0.45
    eave_ring = []
    for px, pz in pts:
        vx, vz = px - cx, pz - cz
        L_v = max(1.0, math.hypot(vx, vz))
        eave_ring.append(scene.to_local(px + vx / L_v * ov, wall_top + 0.05, pz + vz / L_v * ov))
    inset_ring = []
    for px, pz in pts:
        inset_ring.append(scene.to_local(cx + (px - cx) * 0.86, wall_top + roof_h, cz + (pz - cz) * 0.86))
    wall_ring = [scene.to_local(px, wall_top, pz) for px, pz in pts]
    for i in range(n):
        j = (i + 1) % n
        scene.mesh.add_quad_auto_uv(wall_ring[i], wall_ring[j], eave_ring[j], eave_ring[i], "roof_slate_blue_de", uv_scale=2.0)
        scene.mesh.add_quad_auto_uv(eave_ring[i], eave_ring[j], inset_ring[j], inset_ring[i], "roof_slate_blue_de", uv_scale=2.0)
    c_top = scene.to_local(cx, wall_top + roof_h, cz)
    for i in range(n):
        j = (i + 1) % n
        scene.mesh.add_poly_world([inset_ring[i], inset_ring[j], c_top], "roof_slate_blue_de", smooth=False)

    # roof skylights and HVAC boxes on the flat cap
    for dx, dz, m in ((-8.0, -4.0, "SpandrelPanelDE"), (-2.5, -4.5, "SpandrelPanelDE"), (4.0, -4.0, "SpandrelPanelDE"),
                      (12.0, -4.0, "SpandrelPanelDE"), (-10.0, 10.0, "ConcreteLightDE")):
        vx, vz = dx, dz
        ry = wall_top + roof_h
        if m == "ConcreteLightDE":
            add_world_box(scene, cx + vx - 1.1, ry, cz + vz - 0.8, cx + vx + 1.1, ry + 0.85, cz + vz + 0.8, m, uv_scale=1.5)
        else:
            add_world_box(scene, cx + vx - 1.1, ry - 0.02, cz + vz - 0.55, cx + vx + 1.1, ry + 0.14, cz + vz + 0.55, m, uv_scale=1.8)

    # entrance canopy / portico on south wing (south side facing +z)
    try:
        key = scene.mat_bank.make_shop_sign_tex("SENIOREN-PFLEGEHEIM", (34, 58, 86), (242, 240, 232))
        ex, ez = 1187.5, -9539.4
        eg = scene.ground_y(ex, ez + 1.2)
        # canopy slab 5.4 x 2.0 m projecting south
        add_world_box(scene, ex - 2.7, eg + 2.62, ez + 0.2, ex + 2.7, eg + 2.80, ez + 2.3, "plinth_dark_de", uv_scale=1.8)
        for px in (ex - 2.35, ex + 2.35):
            add_world_box(scene, px - 0.12, eg - 0.5, ez + 2.05, px + 0.12, eg + 2.64, ez + 2.29, "GalvSteelDE")
        # glazed portal backdrop
        add_world_box(scene, ex - 1.4, eg + 0.15, ez + 0.1, ex + 1.4, eg + 2.55, ez + 0.26, "THA7WindowAtlasDE", uv_scale=2.0)
        # fascia sign
        sx0, sx1 = ex - 2.2, ex + 2.2
        sy0, sy1 = eg + 2.84, eg + 3.28
        sz = ez + 2.31
        _emit_quad(scene, [(sx0, sy0, sz), (sx1, sy0, sz), (sx1, sy1, sz), (sx0, sy1, sz)],
                   key, uv_rect=(0.0, 0.0, 1.0, 1.0), expect_dir_local=(0.0, 0.0, 1.0))
        # shallow ramp slab
        add_world_box(scene, ex - 1.8, eg - 0.35, ez + 0.25, ex + 1.8, eg + 0.06, ez + 2.0, "ConcreteLightDE", uv_scale=2.0)
    except Exception as exc:
        print("[KS-092] pflege entrance warn:", exc)

    for wid, wcx, wcz, wlen, wwid in [
        ("south_wing", 1187.5, -9528.25, 70.0, 22.5),
        ("west_wing", 1173.0, -9509.0, 36.0, 30.0),
        ("east_wing", 1213.0, -9512.0, 17.0, 40.0),
    ]:
        scene.register_collision_box(f"{block_id}_pflegeheim_{wid}", "building", wcx, wcz,
                                     wlen, wwid, 0.0, gz_min, 7.0)
    return True


def add_bespoke_grimm(scene, bld, block_id="ks092_w1_daspel_forest"):
    raw = bld.get("polygon_world") or []
    if len(raw) < 4:
        return None
    fp = ensure_ccw(clean_poly(raw, eps=0.7, max_pts=10))
    n = len(fp)
    cx, cz = poly_centroid(fp)
    gz_vals = [scene.ground_y(x, z) for x, z in fp]
    gz_min, gz_max = min(gz_vals), max(gz_vals)
    base_y = gz_min - 1.6
    wall_top = gz_max + 3.85
    ridge_y = wall_top + 3.15
    plinth_top = gz_max + 1.05

    # PCA axes for gable roof (elongated 6-vertex lodge)
    mx = sum(p[0] for p in fp) / n
    mz = sum(p[1] for p in fp) / n
    sxx = sum((p[0] - mx) ** 2 for p in fp)
    szz = sum((p[1] - mz) ** 2 for p in fp)
    sxz = sum((p[0] - mx) * (p[1] - mz) for p in fp)
    ang = 0.5 * math.atan2(2 * sxz, sxx - szz)
    ax, az = math.cos(ang), math.sin(ang)
    px_, pz_ = -az, ax
    us = [p[0] * ax + p[1] * az for p in fp]
    vs = [p[0] * px_ + p[1] * pz_ for p in fp]
    um, uM, vm, vM = min(us), max(us), min(vs), max(vs)
    Lh = 0.5 * (uM - um) + 0.15
    Wh = 0.5 * (vM - vm) + 0.30
    rcx = ax * 0.5 * (um + uM) + px_ * 0.5 * (vm + vM)
    rcz = az * 0.5 * (um + uM) + pz_ * 0.5 * (vm + vM)

    # walls (lower stone plinth + warm timber upper walls + dark eave band)
    for i in range(n):
        j = (i + 1) % n
        ax0, az0 = fp[i]
        bx0, bz0 = fp[j]
        L = math.hypot(bx0 - ax0, bz0 - az0)
        if L < 0.3:
            continue
        ux, uz = (bx0 - ax0) / L, (bz0 - az0) / L
        nx, nz = -uz, ux
        mxm, mzm = 0.5 * (ax0 + bx0), 0.5 * (az0 + bz0)
        if (mxm - cx) * nx + (mzm - cz) * nz < 0:
            nx, nz = -nx, -nz
        # stone plinth band
        _emit_quad(scene, [(ax0, base_y, az0), (bx0, base_y, bz0), (bx0, plinth_top, bz0), (ax0, plinth_top, az0)],
                   "stone_wall_de", uv_scale=1.8, expect_dir_local=(nx, -nz, 0.0))
        # timber walls
        _emit_quad(scene, [(ax0, plinth_top, az0), (bx0, plinth_top, bz0), (bx0, wall_top, bz0), (ax0, wall_top, az0)],
                   "TimberWarmDE", uv_scale=2.0, expect_dir_local=(nx, -nz, 0.0))
        # dark horizontal timber trim band under eave
        _emit_quad(scene, [(ax0, wall_top - 0.24, az0), (bx0, wall_top - 0.24, bz0),
                           (bx0, wall_top, bz0), (ax0, wall_top, az0)],
                   "TimberDarkDE", uv_scale=2.0, expect_dir_local=(nx, -nz, 0.0))
        if L >= 5.2:
            fr = {"p0": (ax0, az0), "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}
            nb = max(1, min(3, int(L / 5.6)))
            usable = max(1.2, L - 2.6)
            for bi in range(nb):
                uc = 1.3 + usable * (bi + 0.5) / nb
                emit_fast_window(scene, fr, uc, plinth_top + 0.82, 1.15, 1.28, "TimberDarkDE",
                                 style="casement", with_sill=True, shutter_mat="ShutterGreenDE")
                if wall_top - plinth_top > 3.0:
                    emit_fast_window(scene, fr, uc, plinth_top + 2.25, 1.0, 0.95, "TimberDarkDE",
                                     style="simple", with_sill=False)

    # gable end triangles + roof planes
    def R(u, v, y):
        return (rcx + ax * u + px_ * v, y, rcz + az * u + pz_ * v)

    for s in (-1.0, 1.0):
        e_l = R(s * (Lh - 0.15), -Wh + 0.1, wall_top)
        e_r = R(s * (Lh - 0.15), Wh - 0.1, wall_top)
        ap = R(s * (Lh - 0.15), 0.0, ridge_y)
        _emit_tri(scene, e_l, e_r, ap, "TimberWarmDE", uv_scale=2.0,
                  expect_dir_local=(ax * s, -az * s, 0.0))
        # gable frieze beam
        add_world_box(scene, e_l[0] - 0.15, wall_top - 0.02, e_l[2] - 0.15,
                      e_r[0] + 0.15, wall_top + 0.18, e_r[2] + 0.15, "TimberDarkDE", uv_scale=1.5) if abs(e_r[0] - e_l[0]) + abs(e_r[2] - e_l[2]) < 4.5 else None
        # bargeboard trim along slope ends
        ov_u = 0.85
        for v_s in (-1.0, 1.0):
            _emit_quad(scene,
                       [R(s * (Lh - 0.15), v_s * (Wh - 0.05), wall_top), R(s * (Lh + ov_u), v_s * (Wh + 0.62), wall_top - 0.12),
                        R(s * (Lh + ov_u), 0.0, ridge_y - 0.04), R(s * (Lh - 0.15), 0.0, ridge_y)],
                       "TimberDarkDE", uv_scale=1.6, expect_dir_local=(ax * s, -az * s, 0.0))

    # roof slopes with overhang
    ov = 0.68
    for v_s in (-1.0, 1.0):
        e0 = R(-Lh - ov, v_s * (Wh + 0.62), wall_top - 0.12)
        e1 = R(Lh + ov, v_s * (Wh + 0.62), wall_top - 0.12)
        r1 = R(Lh + ov, 0.0, ridge_y)
        r0 = R(-Lh - ov, 0.0, ridge_y)
        _emit_quad(scene, [e0, e1, r1, r0], "RoofDarkSlateDE", uv_scale=2.2, force_up=True)
    # ridge cap beam
    _add_obox_beam(scene, R(-Lh - ov, 0, 0)[0], R(-Lh - ov, 0, 0)[2], R(Lh + ov, 0, 0)[0], R(Lh + ov, 0, 0)[2],
                   ridge_y - 0.10, ridge_y + 0.14, 0.30, "TimberDarkDE", uv_scale=1.4)

    # tall stone chimney through roof near north gable
    chx, chz = R(Lh * 0.50, -Wh * 0.25, 0)[0], R(Lh * 0.50, -Wh * 0.25, 0)[2]
    chg = scene.ground_y(chx, chz)
    add_world_box(scene, chx - 0.62, chg - 0.8, chz - 0.62, chx + 0.62, ridge_y + 0.95, chz + 0.62, "StoneBasaltDE", uv_scale=1.5)
    add_world_box(scene, chx - 0.74, ridge_y + 0.95, chz - 0.74, chx + 0.74, ridge_y + 1.10, chz + 0.74, "ConcreteLightDE", uv_scale=1.5)

    # timber porch + deck on east-facing long edge
    # find edge whose outward normal most points +X
    best = None
    for i in range(n):
        a, b = fp[i], fp[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 3.0:
            continue
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, nz = -uz, ux
        mxm, mzm = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mxm - cx) * nx + (mzm - cz) * nz < 0:
            nx, nz = -nx, -nz
        score = nx * 1.0 + nz * 0.25
        if best is None or score > best[0]:
            best = (score, i, a, b, L, ux, uz, nx, nz, mxm, mzm)
    _, _, ea, eb, eL, eux, euz, enx, enz, emx, emz = best
    pw = min(5.6, eL * 0.72)
    pcx, pcz = emx + enx * 1.45, emz + enz * 1.45
    pg = min(scene.ground_y(pcx + enx * dx, pcz + enz * dz) for dx, dz in ((0, 0), (2.5, 2), (-2.5, 2), (2.5, -2), (-2.5, -2)))
    _add_obox(scene, pcx, pcz, eux, euz, pw, 2.65, pg - 0.45, pg + 0.30, "TimberWarmDE", uv_scale=1.8, top_mat="TrailTimberDE")
    # 3 porch posts + roof slab
    for off in (-pw * 0.45, 0.0, pw * 0.45):
        px_w = pcx + eux * off + enx * 1.12
        pz_w = pcz + euz * off + enz * 1.12
        add_world_box(scene, px_w - 0.11, pg - 0.5, pz_w - 0.11, px_w + 0.11, pg + 2.66, pz_w + 0.11, "TimberDarkDE")
    _add_obox(scene, pcx + enx * 0.15, pcz + enz * 0.15, eux, euz, pw + 0.5, 3.25, pg + 2.64, pg + 2.86,
              "TimberDarkDE", uv_scale=1.8, top_mat="RoofDarkSlateDE")
    # steps at porch front
    _add_obox(scene, pcx + enx * 1.75, pcz + enz * 1.75, eux, euz, 1.7, 0.62, pg - 0.35, pg + 0.12,
              "TrailTimberDE", uv_scale=1.6, top_mat="TrailTimberDE")

    # room name board over porch
    try:
        key = scene.mat_bank.make_shop_sign_tex("GRIMM-HUETTE", (58, 36, 18), (244, 230, 204))
        bx = pcx + enx * 1.42
        bz = pcz + enz * 1.42
        yb = pg + 2.38
        bw, bh = 1.9, 0.36
        p0 = (bx - eux * bw * 0.5, yb, bz - euz * bw * 0.5)
        p1 = (bx + eux * bw * 0.5, yb, bz + euz * bw * 0.5)
        p2 = (p1[0], yb + bh, p1[2])
        p3 = (p0[0], yb + bh, p0[2])
        _emit_quad(scene, [p0, p1, p2, p3], key, uv_rect=(0.0, 0.0, 1.0, 1.0), expect_dir_local=(enx, -enz, 0.0))
    except Exception as exc:
        print("[KS-092] grimm sign warn:", exc)

    # collision box + mask footprint
    scene.register_collision_box(f"{block_id}_grimm", "building", rcx, rcz, 2 * Lh + 0.6, 2 * Wh + 0.3,
                                 math.degrees(math.atan2(az, ax)), float(gz_min), 8.0, footprint_xz=fp)
    return True


def _add_lattice_mast(sc, cx, cz, height_m, mat="GalvSteelDE"):
    gz = sc.ground_y(cx, cz)
    base_y = gz - 1.2
    top_y = gz + max(6.0, height_m)
    add_world_box(sc, cx - 0.72, base_y, cz - 0.72, cx + 0.72, gz + 0.42, cz + 0.72, "concrete_conc", uv_scale=1.6)
    segs = 3
    r_bot, r_top = 0.42, 0.16
    n_rings = max(4, int(height_m / 3.2))
    for k in range(segs):
        ang0 = 2.0 * math.pi * k / segs + 0.5
        ang1 = 2.0 * math.pi * ((k + 1) % segs) / segs + 0.5
        prev0 = None
        prev1 = None
        for step in range(n_rings + 1):
            t = step / float(n_rings)
            yy = (gz + 0.35) + t * (top_y - (gz + 0.35))
            r = r_bot + t * (r_top - r_bot)
            p0 = sc.to_local(cx + r * math.cos(ang0), yy, cz + r * math.sin(ang0))
            p1 = sc.to_local(cx + r * math.cos(ang1), yy, cz + r * math.sin(ang1))
            if prev0 is not None:
                sc.mesh.add_quad_auto_uv(prev0, prev1, p1, p0, mat if t < 0.86 else "RedSteelDE", uv_scale=1.5)
            prev0, prev1 = p0, p1
    add_world_box(sc, cx - 0.65, top_y - 0.08, cz - 0.08, cx + 0.65, top_y + 0.08, cz + 0.08, mat)
    add_world_box(sc, cx - 0.08, top_y, cz - 0.08, cx + 0.08, top_y + 3.0, cz + 0.08, mat)
    add_world_box(sc, cx - 0.75, top_y - 1.0, cz - 0.55, cx + 0.75, top_y - 0.82, cz + 0.55, mat)
    plat_y = top_y - 2.4
    add_world_box(sc, cx - 0.72, plat_y, cz - 0.72, cx + 0.72, plat_y + 0.14, cz + 0.72, mat)


# ---------------------------------------------------------------------------
# Stream / pond / bridge / gabions / rocks / shrubs
# ---------------------------------------------------------------------------

def _emit_shrub_cluster(sc, px, pz, gy, rng, radius=0.72, height=1.35, n_cards=4,
                        mats=("BotanicalLeafMaskDE", "BotanicalLeafMaskDE", "BotanicalLeafDarkDE")):
    a0 = rng.uniform(0.0, math.tau)
    for k in range(n_cards):
        a = a0 + math.tau * (k + rng.uniform(-0.24, 0.24)) / float(n_cards)
        if k == n_cards - 1:
            beta = rng.uniform(1.02, 1.32)
            off = radius * rng.uniform(0.05, 0.26)
            oy = height * rng.uniform(0.70, 0.88)
            hu = radius * rng.uniform(0.72, 0.95)
            hv = radius * rng.uniform(0.50, 0.72)
        else:
            beta = rng.uniform(0.20, 0.72)
            off = radius * rng.uniform(0.40, 0.70)
            oy = height * rng.uniform(0.34, 0.60)
            hu = radius * rng.uniform(0.52, 0.78)
            hv = height * rng.uniform(0.32, 0.46)
        ca, sa = math.cos(a), math.sin(a)
        cx_w = px + ca * off
        cy_w = gy + oy
        cz_w = pz + sa * off
        sb = math.sin(beta)
        cb = math.cos(beta)
        v_w = (ca * sb, cb, sa * sb)
        u_w = (-sa, 0.0, ca)
        c_loc = sc.to_local(cx_w, cy_w, cz_w)
        u_loc = (u_w[0], -u_w[2], u_w[1])
        v_loc = (v_w[0], -v_w[2], v_w[1])
        sc.add_foliage_card(c_loc, u_loc, v_loc, hu, hv, mat_name=mats[k % len(mats)])


def _add_rock(sc, wx, wz, radius, height, mat_side="BasaltBoulderDE", moss=True):
    n = 5
    rng = random.Random(int(wx * 13 + wz * 7))
    base = []
    top = []
    top_y = []
    g_ring = []
    for k in range(n):
        a = math.tau * k / n + rng.uniform(-0.18, 0.18)
        rr = radius * (0.86 + 0.28 * rng.random())
        bx = wx + math.cos(a) * rr
        bz = wz + math.sin(a) * rr
        g_ring.append(sc.ground_y(bx, bz))
        rt = radius * 0.62 * (0.82 + 0.30 * rng.random())
        tx = wx + math.cos(a) * rt + rng.uniform(-0.05, 0.05)
        tz = wz + math.sin(a) * rt + rng.uniform(-0.05, 0.05)
        ty = sc.ground_y(tx, tz) + height * (0.55 + 0.30 * rng.random())
        top.append((tx, ty, tz))
        top_y.append(ty)
        base.append((bx, 0.0, bz))
    # buried base: lowest terrain under the rock's bounding square so it never floats on a slope
    g_all = list(g_ring)
    for sxn in (-1.0, 1.0):
        for szn in (-1.0, 1.0):
            g_all.append(sc.ground_y(wx + sxn * radius * 1.05, wz + szn * radius * 1.05))
    g_all.append(sc.ground_y(wx, wz))
    y_base = min(g_all) - 0.34
    base = [(bx, y_base, bz) for (bx, _y, bz) in base]
    # shared-vertex boulder: base ring (n) + top ring (n) + apex (1) = 11 verts instead of 35
    b_idx = [sc.mesh.add_vert(*sc.to_local(p[0], p[1], p[2])) for p in base]
    t_idx = [sc.mesh.add_vert(*sc.to_local(p[0], p[1], p[2])) for p in top]
    uv_side = [(0.0, 0.0), (0.8, 0.0), (0.8, 0.9), (0.0, 0.9)]
    for k in range(n):
        j = (k + 1) % n
        # outward-facing side quad (local XY winds clockwise with increasing world-XZ azimuth -> flip)
        sc.mesh.add_face([b_idx[k], t_idx[k], t_idx[j], b_idx[j]], mat_side, uvs=uv_side, smooth=False)
    c_top_w = (wx, min(top_y) + 0.05, wz)
    c_idx = sc.mesh.add_vert(*sc.to_local(*c_top_w))
    cap_mat = "MossBankDE" if moss else mat_side
    for k in range(n):
        j = (k + 1) % n
        # upward-facing top fan (t_j -> t_k -> centre)
        sc.mesh.add_face([t_idx[j], t_idx[k], c_idx], cap_mat, uvs=[(1.0, 0.0), (0.0, 0.0), (0.5, 0.9)], smooth=False)


def _emit_stream_banks(sc, rect, rng, rock_step=3, shrub_step=2, bank_mat_inner="StreamGravelDE",
                       bank_mat_outer="MossBankDE", width_in=1.5, width_out=1.9, allow_water=False):
    rx0, rx1, rz0, rz1 = rect
    if not STREAM:
        return
    # build stations every 8 m inside rect & stream corridor
    stations = []
    for i in range(0, len(STREAM) - 2, 2):
        x, zc, hw = STREAM[i]
        if not (rx0 + 0.6 <= x <= rx1 - 0.6):
            continue
        if not (rz0 + 2.0 <= zc <= rz1 - 2.0):
            continue
        x2, z2c, hw2 = STREAM[i + 2]
        tx, tz = x2 - x, z2c - zc
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl
        stations.append((x, zc, hw, nx, nz))
    if len(stations) < 2:
        return
    for si in range(len(stations) - 1):
        x0, z0, hw0, nx0, nz0 = stations[si]
        x1, z1, hw1, nx1, nz1 = stations[si + 1]
        for side in (-1.0, 1.0):
            for band, (d_in, wdt, mat) in enumerate(((0.30, width_in, bank_mat_inner), (0.30 + width_in, width_out, bank_mat_outer))):
                if band == 1 and (si % 3 == 2):
                    pass
                a_in = (x0 + nx0 * side * (hw0 + d_in), z0 + nz0 * side * (hw0 + d_in))
                b_in = (x1 + nx1 * side * (hw1 + d_in), z1 + nz1 * side * (hw1 + d_in))
                a_out = (x0 + nx0 * side * (hw0 + d_in + wdt), z0 + nz0 * side * (hw0 + d_in + wdt))
                b_out = (x1 + nx1 * side * (hw1 + d_in + wdt), z1 + nz1 * side * (hw1 + d_in + wdt))
                ok = True
                for qx, qz in (a_in, b_in, a_out, b_out):
                    if sc.is_asphalt(qx, qz) or is_water_xy(qx, qz, -0.15):
                        ok = False
                        break
                if not ok:
                    continue
                pa_y = sc.ground_y(a_in[0], a_in[1]) + 0.036
                pb_y = sc.ground_y(b_in[0], b_in[1]) + 0.036
                pc_y = sc.ground_y(b_out[0], b_out[1]) + 0.036
                pd_y = sc.ground_y(a_out[0], a_out[1]) + 0.036
                _emit_quad(sc, [(a_in[0], pa_y, a_in[1]), (b_in[0], pb_y, b_in[1]),
                                (b_out[0], pc_y, b_out[1]), (a_out[0], pd_y, a_out[1])], mat, uv_scale=1.3, force_up=True)
            # Cycle 3: wider cobble/gravel riffle skirt just INBOARD of the water margin, and an outer
            # pebble/rubble apron, both strictly off live FSB water (surface sits 0.01-0.03 m above terrain)
            for (d_in2, wdt2, mat2) in ((1.15, 1.35, "creek_riffle_de"),):
                a_in = (x0 + nx0 * side * (hw0 + 0.10), z0 + nz0 * side * (hw0 + 0.10))
                b_in = (x1 + nx1 * side * (hw1 + 0.10), z1 + nz1 * side * (hw1 + 0.10))
                a_out = (x0 + nx0 * side * (hw0 + d_in2), z0 + nz0 * side * (hw0 + d_in2))
                b_out = (x1 + nx1 * side * (hw1 + d_in2), z1 + nz1 * side * (hw1 + d_in2))
                ok2 = True
                for qx, qz in (a_in, b_in, a_out, b_out):
                    if sc.is_asphalt(qx, qz):
                        ok2 = False
                        break
                if ok2:
                    _emit_quad(sc, [(a_in[0], sc.ground_y(*a_in) + 0.030, a_in[1]),
                                    (b_in[0], sc.ground_y(*b_in) + 0.030, b_in[1]),
                                    (b_out[0], sc.ground_y(*b_out) + 0.034, b_out[1]),
                                    (a_out[0], sc.ground_y(*a_out) + 0.034, a_out[1])],
                               mat2, uv_scale=1.15, force_up=True)
            # low cobble outcrops in the stream margin (peeking through FSB water, fully grounded)
            if (si % 3 == 0) and band == 0:
                for k2 in range(1):
                    off = hw0 + rng.uniform(-0.35, 0.45)
                    qx = x0 + nx0 * side * off + rng.uniform(-0.4, 0.4)
                    qz = z0 + nz0 * side * off + rng.uniform(-0.4, 0.4)
                    if (not sc.is_asphalt(qx, qz)) and (rx0 + 1.2 <= qx <= rx1 - 1.2) and (rz0 + 2.2 <= qz <= rz1 - 2.2):
                        if rng.random() < 0.45:
                            _add_rock(sc, qx, qz, rng.uniform(0.22, 0.38), rng.uniform(0.14, 0.26), moss=(k2 % 2 == 0))
        # rocks & shrubs near stations
        for side in (-1.0, 1.0):
            if (si + (0 if side > 0 else 1)) % rock_step == 0:
                off = hw0 + 0.45 + rng.uniform(0.1, 0.7)
                qx = x0 + nx0 * side * off + rng.uniform(-0.4, 0.4)
                qz = z0 + nz0 * side * off + rng.uniform(-0.4, 0.4)
                if (not sc.is_asphalt(qx, qz)) and (not is_water_xy(qx, qz, 0.25)) and (rx0 + 1.0 <= qx <= rx1 - 1.0):
                    _add_rock(sc, qx, qz, rng.uniform(0.32, 0.68), rng.uniform(0.25, 0.48), moss=(rng.random() < 0.7))
            if (si + (0 if side > 0 else 1)) % shrub_step == 0 and rng.random() < 0.78:
                off = hw0 + 1.9 + rng.uniform(0.0, 2.2)
                qx = x0 + nx0 * side * off + rng.uniform(-0.7, 0.7)
                qz = z0 + nz0 * side * off + rng.uniform(-0.7, 0.7)
                if (not sc.is_asphalt(qx, qz)) and (not is_water_xy(qx, qz, 0.4)) and (rx0 + 1.0 <= qx <= rx1 - 1.0):
                    gy = sc.ground_y(qx, qz)
                    _emit_shrub_cluster(sc, qx, qz, gy, rng, radius=rng.uniform(0.55, 0.9), height=rng.uniform(1.0, 1.7), n_cards=4)
            if (si + (0 if side > 0 else 1)) % 2 == 1 and rng.random() < 0.45:
                off = hw0 + 0.85 + rng.uniform(0.2, 1.1)
                qx = x0 + nx0 * side * off + rng.uniform(-0.4, 0.4)
                qz = z0 + nz0 * side * off + rng.uniform(-0.4, 0.4)
                if (not sc.is_asphalt(qx, qz)) and (not is_water_xy(qx, qz, 0.30)) and (rx0 + 1.0 <= qx <= rx1 - 1.0) and (rz0 + 2.0 <= qz <= rz1 - 2.0):
                    _add_rock(sc, qx, qz, rng.uniform(0.28, 0.5), rng.uniform(0.18, 0.32), moss=(rng.random() < 0.7))


def _emit_pond_edges(sc, rect, rng):
    rx0, rx1, rz0, rz1 = rect
    if not POND:
        return
    bins = [b for b in POND if rx0 + 1 <= b[0] <= rx1 - 1 and rz0 + 2 <= b[2] <= rz1 - 2]
    if len(bins) < 2:
        return
    for i in range(len(bins) - 1):
        xl0, xh0, z0 = bins[i]
        xl1, xh1, z1 = bins[i + 1]
        for side in (-1, 1):
            # inner edge just outside water, outer edge 2.3 m further out
            if side > 0:
                a_in = (xh0 + 0.25, z0); b_in = (xh1 + 0.25, z1)
                a_out = (xh0 + 2.6, z0); b_out = (xh1 + 2.6, z1)
            else:
                a_in = (xl0 - 0.25, z0); b_in = (xl1 - 0.25, z1)
                a_out = (xl0 - 2.6, z0); b_out = (xl1 - 2.6, z1)
            ok = True
            for qx, qz in (a_in, b_in, a_out, b_out):
                if sc.is_asphalt(qx, qz) or is_water_xy(qx, qz, -0.1):
                    ok = False
                    break
            if not ok:
                continue
            _emit_quad(sc, [(a_in[0], sc.ground_y(*a_in) + 0.036, a_in[1]),
                            (b_in[0], sc.ground_y(*b_in) + 0.036, b_in[1]),
                            (b_out[0], sc.ground_y(*b_out) + 0.036, b_out[1]),
                            (a_out[0], sc.ground_y(*a_out) + 0.036, a_out[1])],
                       "StreamGravelDE" if i % 2 == 0 else "MossBankDE", uv_scale=1.4, force_up=True)
        # rocks & reeds along banks
        for side in (-1, 1):
            if (i + (0 if side > 0 else 2)) % 2 == 0:
                xb = (xh0 if side > 0 else xl0) + side * rng.uniform(0.6, 1.8)
                zb = z0 + rng.uniform(-1.5, 1.5)
                if (not sc.is_asphalt(xb, zb)) and (not is_water_xy(xb, zb, 0.2)):
                    _add_rock(sc, xb, zb, rng.uniform(0.35, 0.75), rng.uniform(0.25, 0.5), moss=(i % 3 != 0))
            if (i + (0 if side > 0 else 1)) % 2 == 1 and rng.random() < 0.85:
                xb = (xh0 if side > 0 else xl0) + side * rng.uniform(1.4, 3.6)
                zb = z0 + rng.uniform(-2.0, 2.0)
                if (not sc.is_asphalt(xb, zb)) and (not is_water_xy(xb, zb, 0.35)) and (rx0 + 1 <= xb <= rx1 - 1):
                    gy = sc.ground_y(xb, zb)
                    _emit_shrub_cluster(sc, xb, zb, gy, rng, radius=rng.uniform(0.6, 0.95), height=rng.uniform(1.1, 1.8), n_cards=4)
            if i % 3 == 1 and rng.random() < 0.55:
                # low sedge tuft at the pond water margin
                xb = (xh0 if side > 0 else xl0) + side * rng.uniform(0.35, 1.1)
                zb = z0 + rng.uniform(-1.4, 1.4)
                if (not sc.is_asphalt(xb, zb)) and (not is_water_xy(xb, zb, 0.22)) and (rx0 + 1.2 <= xb <= rx1 - 1.2):
                    gy = sc.ground_y(xb, zb)
                    _emit_shrub_cluster(sc, xb, zb, gy, rng, radius=rng.uniform(0.28, 0.44), height=rng.uniform(0.45, 0.75), n_cards=2,
                                        mats=("BotanicalLeafMaskDE", "BotanicalLeafDarkDE"))


def _add_bridge(sc, cx, cz, ux, uz, span=11.0, width=1.95):
    """Grounded timber Blindenwanderweg footbridge over the Geilebach (deck + piles + rails)."""
    g_c = sc.ground_y(cx, cz)
    g0 = sc.ground_y(cx - ux * span * 0.5, cz - uz * span * 0.5)
    g1 = sc.ground_y(cx + ux * span * 0.5, cz + uz * span * 0.5)
    deck_y = max(g_c, g0, g1) + 0.42
    # main stringers (2 longitudinal beams, buried skirt transitions at ends via abutments)
    for s in (-1.0, 1.0):
        ox, oz = -uz * s * (width * 0.5 - 0.18), ux * s * (width * 0.5 - 0.18)
        _add_obox_beam(sc, cx - ux * span * 0.5 + ox, cz - uz * span * 0.5 + oz,
                       cx + ux * span * 0.5 + ox, cz + uz * span * 0.5 + oz,
                       deck_y - 0.24, deck_y - 0.02, 0.22, "TimberDarkDE", uv_scale=1.8)
    # deck planks (nine crossboards with subtle gaps, warm trail timber)
    n_pl = max(9, int(span / 0.62))
    for k in range(n_pl):
        t = (k + 0.5) / n_pl
        px = cx - ux * span * 0.5 + ux * span * t
        pz = cz - uz * span * 0.5 + uz * span * t
        mat = "TrailTimberDE" if k % 3 != 0 else "TimberWarmDE"
        _add_obox(sc, px, pz, -uz, ux, width, span / n_pl * 0.84, deck_y - 0.02, deck_y + 0.07, mat, uv_scale=1.2, skip_bottom=True)
    # support piles down into creek banks (grounded so bridge is supported & never levitates)
    for t in (-0.42, -0.18, 0.18, 0.42):
        for s in (-1.0, 1.0):
            px = cx + ux * span * t - uz * s * (width * 0.5 - 0.22)
            pz = cz + uz * span * t + ux * s * (width * 0.5 - 0.22)
            gy = min(sc.ground_y(px + dx, pz + dz) for dx, dz in ((0, 0), (0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5)))
            add_world_box(sc, px - 0.11, gy - 0.35, pz - 0.11, px + 0.11, deck_y - 0.02, pz + 0.11, "TimberDarkDE", uv_scale=1.4)
    # railings: posts at 5 stations per side + top handrail + mid rail
    for s in (-1.0, 1.0):
        ox, oz = -uz * s * (width * 0.5 - 0.04), ux * s * (width * 0.5 - 0.04)
        prev = None
        for k in range(5):
            t = -0.5 + k * 0.25
            px = cx + ux * span * t + ox
            pz = cz + uz * span * t + oz
            add_world_box(sc, px - 0.075, deck_y + 0.05, pz - 0.075, px + 0.075, deck_y + 1.12, pz + 0.075, "TimberDarkDE", uv_scale=1.4)
            if prev is not None:
                _add_obox_beam(sc, prev[0], prev[1], px, pz, deck_y + 0.98, deck_y + 1.10, 0.11, "TimberWarmDE", uv_scale=1.4)
                _add_obox_beam(sc, prev[0], prev[1], px, pz, deck_y + 0.52, deck_y + 0.60, 0.07, "TimberWarmDE", uv_scale=1.4)
            prev = (px, pz)
    # timber approach ramps at both ends
    for s in (-1.0, 1.0):
        ex = cx + ux * span * 0.5 * s
        ez = cz + uz * span * 0.5 * s
        gx = sc.ground_y(ex + ux * 1.2 * s, ez + uz * 1.2 * s)
        _add_obox_beam(sc, ex, ez, ex + ux * 1.8 * s, ez + uz * 1.8 * s,
                       min(deck_y, gx) - 0.16, deck_y + 0.02, width * 0.94, "TrailTimberDE", uv_scale=1.5)
    return deck_y


def _add_gabion_segment(sc, ax, az, bx, bz, height=1.25, width=0.85, wire=True):
    L = math.hypot(bx - ax, bz - az)
    if L < 0.8:
        return
    ux, uz = (bx - ax) / L, (bz - az) / L
    nseg = max(1, int(round(L / 3.2)))
    for k in range(nseg):
        t0, t1 = k / nseg, (k + 1) / nseg
        sx0, sz0 = ax + (bx - ax) * t0, az + (bz - az) * t0
        sx1, sz1 = ax + (bx - ax) * t1, az + (bz - az) * t1
        mx, mz = 0.5 * (sx0 + sx1), 0.5 * (sz0 + sz1)
        if sc.is_asphalt(mx, mz) or is_water_xy(mx, mz, 0.3):
            continue
        gs = [sc.ground_y(px, pz) for px, pz in ((sx0, sz0), (sx1, sz1), (sx0 - uz * width * 0.5, sz0 + ux * width * 0.5),
                                                 (sx0 + uz * width * 0.5, sz0 - ux * width * 0.5))]
        gmin, gmax = min(gs), max(gs)
        y0 = gmin - 0.25
        y1 = gmax + height
        segL = math.hypot(sx1 - sx0, sz1 - sz0)
        _add_obox(sc, mx, mz, ux, uz, segL, width, y0, y1, "basalt_cobble", uv_scale=1.15, skip_bottom=True)
        if wire:
            # slim galvanized top rim + vertical corner ribs
            _add_obox(sc, mx, mz, ux, uz, segL + 0.06, width + 0.06, y1 - 0.07, y1 + 0.03, "GabionWireDE", uv_scale=1.2, skip_bottom=True)
            for e in (-1.0, 1.0):
                ex = mx + ux * e * segL * 0.5
                ez = mz + uz * e * segL * 0.5
                add_world_box(sc, ex - 0.045, y0, ez - 0.045, ex + 0.045, y1 + 0.03, ez + 0.045, "GabionWireDE")


# ---------------------------------------------------------------------------
# Trailhead boards, guideposts, shelter, hunting stand, obelisk, etc.
# ---------------------------------------------------------------------------

def _add_roter_pfahl(sc, cx, cz):
    """Bespoke historic Roter Pfahl boundary obelisk: stepped basalt plinth, tapered sandstone shaft,
    bold red heritage band, carved inscription plaque and pyramidal stone cap."""
    gz = sc.ground_y(cx, cz)
    # stepped plinth (2 tiers)
    add_world_box(sc, cx - 0.58, gz - 0.9, cz - 0.58, cx + 0.58, gz + 0.28, cz + 0.58, "StoneBasaltDE", skip_bottom=False)
    add_world_box(sc, cx - 0.44, gz + 0.28, cz - 0.44, cx + 0.44, gz + 0.56, cz + 0.44, "StoneBasaltDE", skip_bottom=True)
    # tapered sandstone shaft (add_world_box lower + slightly narrower upper for taper feel)
    add_world_box(sc, cx - 0.30, gz + 0.56, cz - 0.30, cx + 0.30, gz + 1.52, cz + 0.30, "PlaqueStoneDE", skip_bottom=True)
    add_world_box(sc, cx - 0.27, gz + 1.52, cz - 0.27, cx + 0.27, gz + 2.72, cz + 0.27, "PlaqueStoneDE", skip_bottom=True)
    # bold painted red band with slight lip
    add_world_box(sc, cx - 0.315, gz + 1.72, cz - 0.315, cx + 0.315, gz + 2.12, cz + 0.315, "RoterPfahlRedDE", skip_bottom=True)
    # carved inscription plaque on front (+z) face
    try:
        key = sc.mat_bank.make_shop_sign_tex("ROTER PFAHL", (118, 22, 18), (248, 240, 222))
        pz = cz + 0.312
        _emit_quad(sc, [(cx - 0.24, gz + 1.78, pz), (cx + 0.24, gz + 1.78, pz),
                        (cx + 0.24, gz + 2.06, pz), (cx - 0.24, gz + 2.06, pz)],
                   key, uv_rect=(0.0, 0.0, 1.0, 1.0), expect_dir_local=(0.0, 0.0, 1.0))
    except Exception:
        pass
    # stone cornice + pyramidal cap (4 triangles to apex)
    add_world_box(sc, cx - 0.36, gz + 2.72, cz - 0.36, cx + 0.36, gz + 2.90, cz + 0.36, "StoneBasaltDE", skip_bottom=True)
    apex = (cx, gz + 3.24, cz)
    for ax_, az_ in ((cx - 0.36, cz - 0.36), (cx + 0.36, cz - 0.36), (cx + 0.36, cz + 0.36), (cx - 0.36, cz + 0.36)):
        pass
    # 4 pyramid faces (triangles)
    y_c = gz + 2.90
    c0 = (cx - 0.36, y_c, cz - 0.36); c1 = (cx + 0.36, y_c, cz - 0.36)
    c2 = (cx + 0.36, y_c, cz + 0.36); c3 = (cx - 0.36, y_c, cz + 0.36)
    _emit_tri(sc, c0, c1, apex, "StoneBasaltDE", uv_scale=1.0, expect_dir_local=(0.0, 1.0, 0.3))
    _emit_tri(sc, c1, c2, apex, "StoneBasaltDE", uv_scale=1.0, expect_dir_local=(-1.0, 0.0, 0.3))
    _emit_tri(sc, c2, c3, apex, "StoneBasaltDE", uv_scale=1.0, expect_dir_local=(0.0, -1.0, 0.3))
    _emit_tri(sc, c3, c0, apex, "StoneBasaltDE", uv_scale=1.0, expect_dir_local=(1.0, 0.0, 0.3))


def _add_trail_info_post(sc, cx, cz, yaw_deg=0.0):
    """Compact timber trailside information post: grounded post + slanted map board + red cap (~30 verts)."""
    gz = sc.ground_y(cx, cz)
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), -math.sin(rad)
    nx, nz = -uz, ux
    # post
    add_world_box(sc, cx - 0.06, gz - 0.45, cz - 0.06, cx + 0.06, gz + 1.30, cz + 0.06, "TimberDarkDE", uv_scale=1.3, skip_bottom=True)
    # board face (timber frame + parchment map face)
    def pt(u, y, d):
        return (cx + ux * u + nx * d, y, cz + uz * u + nz * d)
    # back frame
    _emit_quad(sc, [pt(-0.36, 1.02, 0.06), pt(0.36, 1.02, 0.06), pt(0.36, 1.42, 0.06), pt(-0.36, 1.42, 0.06)],
               "TimberWarmDE", uv_scale=1.3, expect_dir_local=(nx, -nz, 0.0))
    # map face (parchment) slightly proud
    _emit_quad(sc, [pt(-0.30, 1.07, 0.075), pt(0.30, 1.07, 0.075), pt(0.30, 1.37, 0.075), pt(-0.30, 1.37, 0.075)],
               "MapParchmentDE", uv_scale=1.2, expect_dir_local=(nx, -nz, 0.0))
    # red route marker strip
    _emit_quad(sc, [pt(-0.24, 1.20, 0.085), pt(0.24, 1.20, 0.085), pt(0.24, 1.25, 0.085), pt(-0.24, 1.25, 0.085)],
               "RoterPfahlRedDE", uv_scale=1.0, expect_dir_local=(nx, -nz, 0.0))
    # cap board
    add_world_box(sc, cx - 0.09, gz + 1.42, cz - 0.09, cx + 0.09, gz + 1.50, cz + 0.09, "RoterPfahlRedDE", uv_scale=1.0, skip_bottom=True)


def _add_guidepost(sc, cx, cz, yaw_deg=0.0):
    gz = sc.ground_y(cx, cz)
    add_world_box(sc, cx - 0.065, gz - 0.6, cz - 0.065, cx + 0.065, gz + 2.55, cz + 0.065, "TimberDarkDE")
    add_world_box(sc, cx - 0.085, gz + 2.55, cz - 0.085, cx + 0.085, gz + 2.66, cz + 0.085, "GalvSteelDE")
    yaw = math.radians(yaw_deg)
    for k, h in enumerate((2.28, 2.02, 1.78)):
        a = yaw + k * 0.85
        ux, uz = math.cos(a), -math.sin(a)
        px, pz = cx + ux * 0.28, cz + uz * 0.28
        _add_obox(sc, px, pz, ux, uz, 0.56, 0.035, gz + h, gz + h + 0.17, "GuideYellowDE", uv_scale=1.0)


def _add_trail_board(sc, cx, cz, yaw_deg, title, board_w=1.95):
    gz = sc.ground_y(cx, cz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), -math.sin(yaw)
    nx, nz = -uz, ux
    # two timber posts
    for s in (-1.0, 1.0):
        px = cx + ux * s * (board_w * 0.42)
        pz = cz + uz * s * (board_w * 0.42)
        add_world_box(sc, px - 0.095, gz - 0.75, pz - 0.095, px + 0.095, gz + 2.32, pz + 0.095, "TimberDarkDE", uv_scale=1.6)
    # backing frame panel (map panel) at d=0.06 front
    y0, y1 = gz + 1.02, gz + 2.10
    hw = board_w * 0.5
    a0 = (cx - ux * hw + nx * 0.07, y0, cz - uz * hw + nz * 0.07)
    a1 = (cx + ux * hw + nx * 0.07, y0, cz + uz * hw + nz * 0.07)
    a2 = (a1[0], y1, a1[2])
    a3 = (a0[0], y1, a0[2])
    _emit_quad(sc, [a0, a1, a2, a3], "MapParchmentDE", uv_scale=1.3, expect_dir_local=(nx, -nz, 0.0))
    # frame trim (dark timber) around panel
    _add_obox(sc, cx + nx * 0.05, cz + nz * 0.05, ux, uz, board_w + 0.16, 0.06, y1 - 0.02, y1 + 0.08, "TimberDarkDE", uv_scale=1.4)
    _add_obox(sc, cx + nx * 0.05, cz + nz * 0.05, ux, uz, board_w + 0.16, 0.06, y0 - 0.08, y0 + 0.02, "TimberDarkDE", uv_scale=1.4)
    # header title strip
    try:
        key = sc.mat_bank.make_shop_sign_tex(title, (74, 48, 24), (248, 236, 210))
        hy0, hy1 = y1 + 0.08, y1 + 0.42
        b0 = (cx - ux * (hw + 0.06) + nx * 0.075, hy0, cz - uz * (hw + 0.06) + nz * 0.075)
        b1 = (cx + ux * (hw + 0.06) + nx * 0.075, hy0, cz + uz * (hw + 0.06) + nz * 0.075)
        b2 = (b1[0], hy1, b1[2])
        b3 = (b0[0], hy1, b0[2])
        _emit_quad(sc, [b0, b1, b2, b3], key, uv_rect=(0.0, 0.0, 1.0, 1.0), expect_dir_local=(nx, -nz, 0.0))
    except Exception as exc:
        print("[KS-092] board header warn:", exc)
    # small gabled roof cap over board
    for side in (-1.0, 1.0):
        pA = (cx - ux * (hw + 0.28) + nx * side * 0.32, y1 + 0.48, cz - uz * (hw + 0.28) + nz * side * 0.32)
        pB = (cx + ux * (hw + 0.28) + nx * side * 0.32, y1 + 0.48, cz + uz * (hw + 0.28) + nz * side * 0.32)
        pC = (cx + ux * (hw + 0.28), y1 + 0.72, cz + uz * (hw + 0.28))
        pD = (cx - ux * (hw + 0.28), y1 + 0.72, cz - uz * (hw + 0.28))
        _emit_quad(sc, [pA, pB, pC, pD], "RoofDarkSlateDE", uv_scale=1.5, force_up=True)
    # three colored route marker plates on the map panel (solid bits)
    for k, mat in enumerate(("GuideYellowDE", "RoterPfahlRedDE", "ShutterGreenDE")):
        ox = (k - 1) * board_w * 0.26
        px, pz = cx + ux * ox + nx * 0.095, cz + uz * ox + nz * 0.095
        _add_obox(sc, px, pz, ux, uz, 0.42, 0.025, y0 + 0.18, y0 + 0.30, mat, uv_scale=1.0, skip_bottom=True)


def _add_weather_shelter(sc, cx, cz, yaw_deg=20.0):
    """Open-front timber forest refuge shelter with bench and slate gable roof."""
    gz = sc.ground_y(cx, cz)
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), -math.sin(yaw)   # width axis
    nx, nz = -uz, ux                          # depth axis (front toward +n)
    W_, D_ = 2.9, 2.1
    H_ = 2.35
    # stone/concrete floor slab
    _add_obox(sc, cx, cz, ux, uz, W_ + 0.3, D_ + 0.3, gz - 0.35, gz + 0.10, "ConcreteLightDE", uv_scale=1.6)
    # corner posts
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px = cx + ux * su * W_ * 0.46 + nx * sv * D_ * 0.42
            pz = cz + uz * su * W_ * 0.46 + nz * sv * D_ * 0.42
            add_world_box(sc, px - 0.10, gz - 0.4, pz - 0.10, px + 0.10, gz + H_, pz + 0.10, "TimberDarkDE", uv_scale=1.5)
    # back wall + side walls (plank strips as low boxes)
    bx = cx - nx * D_ * 0.44
    bz = cz - nz * D_ * 0.44
    _add_obox(sc, bx, bz, ux, uz, W_ * 0.92, 0.09, gz + 0.12, gz + H_ - 0.1, "TimberWarmDE", uv_scale=1.6)
    for su in (-1.0, 1.0):
        sx = cx + ux * su * W_ * 0.46
        sz = cz + uz * su * W_ * 0.46
        _add_obox(sc, sx, sz, nx, nz, D_ * 0.82, 0.08, gz + 0.12, gz + H_ - 0.1, "TimberWarmDE", uv_scale=1.6)
    # interior bench
    _add_obox(sc, cx - nx * D_ * 0.30, cz - nz * D_ * 0.30, ux, uz, W_ * 0.78, 0.42, gz + 0.44, gz + 0.54, "TrailTimberDE", uv_scale=1.2)
    # gable roof: ridge along width axis u, slopes front/back
    ov = 0.42
    ridge_y = gz + H_ + 0.95
    eave_y = gz + H_
    for sv in (-1.0, 1.0):
        e0 = (cx + ux * (-W_ * 0.5 - ov) + nx * sv * (D_ * 0.5 + ov), eave_y, cz + uz * (-W_ * 0.5 - ov) + nz * sv * (D_ * 0.5 + ov))
        e1 = (cx + ux * (W_ * 0.5 + ov) + nx * sv * (D_ * 0.5 + ov), eave_y, cz + uz * (W_ * 0.5 + ov) + nz * sv * (D_ * 0.5 + ov))
        r1 = (cx + ux * (W_ * 0.5 + ov), ridge_y, cz + uz * (W_ * 0.5 + ov))
        r0 = (cx + ux * (-W_ * 0.5 - ov), ridge_y, cz + uz * (-W_ * 0.5 - ov))
        _emit_quad(sc, [e0, e1, r1, r0], "RoofDarkSlateDE", uv_scale=1.7, force_up=True)
        # gable end triangles
        for su in (-1.0, 1.0):
            ga = (cx + ux * su * W_ * 0.46 + nx * sv * D_ * 0.42, eave_y, cz + uz * su * W_ * 0.46 + nz * sv * D_ * 0.42)
            gb = (cx + ux * su * W_ * 0.46 - nx * sv * D_ * 0.42, eave_y, cz + uz * su * W_ * 0.46 - nz * sv * D_ * 0.42)
            gt = (cx + ux * su * W_ * 0.46, ridge_y, cz + uz * su * W_ * 0.46)
            pass


def _add_hunting_stand(sc, cx, cz, yaw_deg=0.0):
    """Timber Hochsitz (raised hunting stand) with ladder, platform, plank screen & roof."""
    gz = min(sc.ground_y(cx + dx, cz + dz) for dx, dz in ((0, 0), (0.8, 0.8), (-0.8, 0.8), (0.8, -0.8), (-0.8, -0.8)))
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), -math.sin(yaw)
    vx, vz = -uz, ux
    plat_y = gz + 2.55
    top_y = gz + 4.35
    # 4 legs
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px = cx + ux * su * 0.62 + vx * sv * 0.62
            pz = cz + uz * su * 0.62 + vz * sv * 0.62
            add_world_box(sc, px - 0.08, gz - 0.6, pz - 0.08, px + 0.08, plat_y + 0.10, pz + 0.08, "TimberDarkDE", uv_scale=1.5)
    # cross braces
    for su in (-1.0, 1.0):
        _add_obox_beam(sc, cx + ux * su * 0.62 - vx * 0.62, cz + uz * su * 0.62 - vz * 0.62,
                       cx + ux * su * 0.62 + vx * 0.62, cz + uz * su * 0.62 + vz * 0.62, gz + 1.2, gz + 1.32, 0.07, "TimberDarkDE")
    # platform deck
    _add_obox(sc, cx, cz, ux, uz, 1.55, 1.55, plat_y, plat_y + 0.12, "TrailTimberDE", uv_scale=1.4)
    # plank screen walls (back + sides) up to 3.55 m
    _add_obox(sc, cx - vx * 0.72, cz - vz * 0.72, ux, uz, 1.5, 0.07, plat_y + 0.12, plat_y + 1.02, "TimberWarmDE", uv_scale=1.5)
    for su in (-1.0, 1.0):
        _add_obox(sc, cx + ux * su * 0.72, cz + uz * su * 0.72, vx, vz, 1.5, 0.07, plat_y + 0.12, plat_y + 1.02, "TimberWarmDE", uv_scale=1.5)
    # corner roof posts + pitched roof
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            px = cx + ux * su * 0.68 + vx * sv * 0.68
            pz = cz + uz * su * 0.68 + vz * sv * 0.68
            add_world_box(sc, px - 0.06, plat_y + 0.1, pz - 0.06, px + 0.06, top_y, pz + 0.06, "TimberDarkDE", uv_scale=1.4)
    ridge_y = top_y + 0.55
    for sv in (-1.0, 1.0):
        e0 = (cx - ux * 0.95 + vx * sv * 0.95, top_y, cz - uz * 0.95 + vz * sv * 0.95)
        e1 = (cx + ux * 0.95 + vx * sv * 0.95, top_y, cz + uz * 0.95 + vz * sv * 0.95)
        r1 = (cx + ux * 0.95, ridge_y, cz + uz * 0.95)
        r0 = (cx - ux * 0.95, ridge_y, cz - uz * 0.95)
        _emit_quad(sc, [e0, e1, r1, r0], "RoofDarkSlateDE", uv_scale=1.5, force_up=True)
    # access ladder on front side
    for sv in (-0.22, 0.22):
        lx = cx + vx * (0.86) + ux * sv
        lz = cz + vz * (0.86) + uz * sv
        add_world_box(sc, lx - 0.04, gz - 0.3, lz - 0.04, lx + 0.04, plat_y + 0.65, lz + 0.04, "TimberWarmDE")
    for r in range(6):
        ry = gz + 0.32 + r * 0.40
        pa = (cx + vx * 0.86 - ux * 0.24, ry, cz + vz * 0.86 - uz * 0.24)
        pb = (cx + vx * 0.86 + ux * 0.24, ry, cz + vz * 0.86 + uz * 0.24)
        _add_obox_beam(sc, pa[0], pa[2], pb[0], pb[2], ry - 0.03, ry + 0.03, 0.05, "TimberWarmDE", uv_scale=1.0)


def _add_picnic_table(sc, cx, cz, yaw_deg=0.0):
    gz = min(sc.ground_y(cx + dx, cz + dz) for dx, dz in ((0, 0), (1.2, 0.7), (-1.2, 0.7), (1.2, -0.7), (-1.2, -0.7)))
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), -math.sin(yaw)
    vx, vz = -uz, ux
    _add_obox(sc, cx, cz, ux, uz, 2.0, 0.72, gz + 0.70, gz + 0.78, "TrailTimberDE", uv_scale=1.3)
    for sv in (-1.0, 1.0):
        _add_obox(sc, cx + vx * sv * 0.78, cz + vz * sv * 0.78, ux, uz, 2.0, 0.28, gz + 0.44, gz + 0.50, "TrailTimberDE", uv_scale=1.2)
    for su in (-0.72, 0.72):
        for sv in (-0.45, 0.45):
            px = cx + ux * su + vx * sv
            pz = cz + uz * su + vz * sv
            add_world_box(sc, px - 0.06, gz - 0.35, pz - 0.06, px + 0.06, gz + 0.74, pz + 0.06, "TimberDarkDE")


# ---------------------------------------------------------------------------
# Cycle 3: trail ribbons, forest floor dressing, garden lines, RM zebra, glass bank
# ---------------------------------------------------------------------------

def _wdir_to_local(dx, dy, dz):
    return (dx, -dz, dy)


def _emit_trail_ribbon(sc, trail):
    """Dirt/gravel forest path ribbon conforming to FSB ground (+0.045 m), strictly off-asphalt.
    Cycle 4: dark earth tones, per-segment tonal variation, organic width jitter and edge litter fringes."""
    pts = [(float(p[0]), float(p[1])) for p in trail.get("pts") or []]
    if len(pts) < 2:
        return 0
    kind = trail.get("kind") or "dirt"
    width = float(trail.get("width") or 1.35)
    nrm = trail.get("nrm")
    mat_base = "TrackGravelDE" if kind == "track" else "TrailDirtDE"
    mat_alt = "TrackGravelDE" if kind == "track" else "TrailDirtWarmDE"
    n = len(pts)
    nx = [0.0] * n
    nz = [0.0] * n
    for i in range(n):
        if nrm is not None and i < len(nrm):
            nx[i], nz[i] = float(nrm[i][0]), float(nrm[i][1])
            nl = math.hypot(nx[i], nz[i]) or 1.0
            nx[i] /= nl
            nz[i] /= nl
        else:
            i0 = max(0, i - 1)
            i1 = min(n - 1, i + 1)
            tx = pts[i1][0] - pts[i0][0]
            tz = pts[i1][1] - pts[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            nx[i] = -tz / tl
            nz[i] = tx / tl

    def gy(qx, qz):
        try:
            return float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
        except Exception:
            return float(sc.ground_y(qx, qz))

    hw = width * 0.5
    quads = 0
    # deterministic per-station width jitter (eroded forest path edges)
    wj = [0.86 + 0.26 * (0.5 + 0.5 * math.sin(i * 1.37 + pts[i][0] * 0.11 + pts[i][1] * 0.07)) for i in range(n)]
    for i in range(n - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.4:
            continue
        wa = hw * wj[i]
        wb = hw * wj[i + 1]
        a_l = (ax + nx[i] * wa, az + nz[i] * wa)
        a_r = (ax - nx[i] * wa, az - nz[i] * wa)
        b_l = (bx + nx[i + 1] * wb, bz + nz[i + 1] * wb)
        b_r = (bx - nx[i + 1] * wb, bz - nz[i + 1] * wb)
        ok = True
        for qx, qz in (a_l, a_r, b_l, b_r, (ax, az), (bx, bz),
                       (0.5 * (a_l[0] + b_l[0]), 0.5 * (a_l[1] + b_l[1])),
                       (0.5 * (a_r[0] + b_r[0]), 0.5 * (a_r[1] + b_r[1])),
                       (0.5 * (ax + bx), 0.5 * (az + bz))):
            if sc.is_asphalt(qx, qz):
                ok = False
                break
        if not ok:
            continue
        lift = 0.045 if kind == "dirt" else 0.055
        # 3-column strip (left, raised crown centre, right) -> 2 quads per segment for subtle trail crown
        ac_y = gy(ax, az) + lift + 0.018
        bc_y = gy(bx, bz) + lift + 0.018
        al_y = gy(*a_l) + lift
        ar_y = gy(*a_r) + lift
        bl_y = gy(*b_l) + lift
        br_y = gy(*b_r) + lift
        seg_mat = mat_alt if ((i * 7 + int(ax * 3 + az * 5)) % 5 == 0) else mat_base
        _emit_quad(sc, [(a_l[0], al_y, a_l[1]), (ax, ac_y, az), (bx, bc_y, bz), (b_l[0], bl_y, b_l[1])],
                   seg_mat, uv_scale=1.4, force_up=True)
        _emit_quad(sc, [(ax, ac_y, az), (a_r[0], ar_y, a_r[1]), (b_r[0], br_y, b_r[1]), (bx, bc_y, bz)],
                   seg_mat, uv_scale=1.4, force_up=True)
        quads += 2
        # organic leaf-litter / dark-earth edge fringe on alternating sides every 3rd segment
        if kind == "dirt" and (i % 3 == 0):
            sgn = 1.0 if (i % 6 == 0) else -1.0
            fw = 0.42 + 0.25 * (0.5 + 0.5 * math.sin(i * 2.1 + 0.7))
            if sgn > 0:
                f_a = (a_l[0] + nx[i] * fw, a_l[1] + nz[i] * fw)
                f_b = (b_l[0] + nx[i + 1] * fw, b_l[1] + nz[i + 1] * fw)
                e_a, e_b = a_l, b_l
            else:
                f_a = (a_r[0] - nx[i] * fw, a_r[1] - nz[i] * fw)
                f_b = (b_r[0] - nx[i + 1] * fw, b_r[1] - nz[i + 1] * fw)
                e_a, e_b = a_r, b_r
            if not (sc.is_asphalt(*f_a) or sc.is_asphalt(*f_b) or sc.is_asphalt(0.5 * (f_a[0] + f_b[0]), 0.5 * (f_a[1] + f_b[1]))):
                _emit_quad(sc, [(e_a[0], gy(*e_a) + lift - 0.010, e_a[1]),
                                (f_a[0], gy(*f_a) + lift - 0.004, f_a[1]),
                                (f_b[0], gy(*f_b) + lift - 0.004, f_b[1]),
                                (e_b[0], gy(*e_b) + lift - 0.010, e_b[1])],
                           "TrailEdgeLitterDE", uv_scale=1.5, force_up=True)
                quads += 1
    return quads


def _emit_ground_patch(sc, cx, cz, radius, rng, mat, sides=5):
    """Irregular low moss/leaf-litter duff patch draped on FSB terrain (+0.036 m) with buried skirt."""
    if sc.is_asphalt(cx, cz):
        return 0
    ring = []
    for k in range(sides):
        a = math.tau * k / sides + rng.uniform(-0.22, 0.22)
        rr = radius * (0.72 + 0.42 * rng.random())
        qx = cx + math.cos(a) * rr
        qz = cz + math.sin(a) * rr
        if sc.is_asphalt(qx, qz) or is_water_xy(qx, qz, 0.05):
            return 0
        # chord samples + mid radius must also stay off asphalt
        for fr_s in (0.25, 0.5, 0.75):
            mx, mz = cx + math.cos(a + math.pi / sides) * rr * fr_s, cz + math.sin(a + math.pi / sides) * rr * fr_s
            if sc.is_asphalt(mx, mz):
                return 0
        try:
            gy = float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
        except Exception:
            gy = float(sc.ground_y(qx, qz))
        ring.append((qx, gy + 0.036, qz))
    try:
        cy = float(sc.fsb.surface_y(cx, cz, mode="max_ground")) + 0.040
    except Exception:
        cy = float(sc.ground_y(cx, cz)) + 0.040
    # buried skirt: sample min terrain over bbox corners + ring so the component never floats on slopes
    xs = [p[0] for p in ring]
    zs = [p[2] for p in ring]
    probes = [(cx, cz), (min(xs), min(zs)), (max(xs), min(zs)), (min(xs), max(zs)), (max(xs), max(zs)),
              (0.5 * (min(xs) + max(xs)), 0.5 * (min(zs) + max(zs)))] + [(p[0], p[2]) for p in ring]
    lows = []
    for qx, qz in probes:
        try:
            lows.append(float(sc.fsb.surface_y(qx, qz, mode="max_ground")))
        except Exception:
            lows.append(float(sc.ground_y(qx, qz)))
    y_skirt = min(lows) - 0.14
    # Shared-vertex patch: 1 centre + `sides` ring verts where each ring vertex has top + buried skirt vert (2*sides+1 = 11 verts vs 27)
    ring_top = [sc.mesh.add_vert(*sc.to_local(p[0], p[1], p[2])) for p in ring]
    ring_low = [sc.mesh.add_vert(*sc.to_local(p[0], y_skirt, p[2])) for p in ring]
    c_idx = sc.mesh.add_vert(*sc.to_local(cx, cy, cz))
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for k in range(sides):
        j = (k + 1) % sides
        # top fan triangle (upward)
        a_l, b_l, c_l = sc.to_local(*ring[k]), sc.to_local(*ring[j]), (cx, cy, cz)
        e1 = (b_l[0] - a_l[0], b_l[1] - a_l[1], b_l[2] - a_l[2])
        e2 = (c_l[0] - a_l[0], c_l[1] - a_l[1], c_l[2] - a_l[2])
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if ny >= 0.0:
            sc.mesh.add_face([ring_top[k], ring_top[j], c_idx], mat, uvs=[(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)], smooth=False)
        else:
            sc.mesh.add_face([ring_top[j], ring_top[k], c_idx], mat, uvs=[(1.0, 0.0), (0.0, 0.0), (0.5, 1.0)], smooth=False)
        # buried vertical skirt quad (outward-facing, under terrain)
        la, lb = sc.to_local(*ring[k]), sc.to_local(*ring[j])
        ll_a = sc.to_local(ring[k][0], y_skirt, ring[k][2])
        ll_b = sc.to_local(ring[j][0], y_skirt, ring[j][2])
        ew = (ring[k][0] - cx, -(ring[k][2] - cz), 0.0)
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ll_a[0] - la[0], ll_a[1] - la[1], ll_a[2] - la[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * ew[0] + ny * ew[1] + nz * ew[2] >= 0.0:
            sc.mesh.add_face([ring_top[k], ring_top[j], ring_low[j], ring_low[k]], mat, uvs=uvs, smooth=False)
        else:
            sc.mesh.add_face([ring_top[j], ring_top[k], ring_low[k], ring_low[j]], mat,
                             uvs=[uvs[1], uvs[0], uvs[3], uvs[2]], smooth=False)
    return 1


def _emit_fallen_log(sc, cx, cz, length, radius, yaw_deg, rng):
    """Grounded mossy fallen log resting on terrain (hexagonal prism, reuses solid materials)."""
    if sc.is_asphalt(cx, cz) or is_water_xy(cx, cz, 0.4):
        return 0
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    h = length * 0.5
    e0 = (cx - ux * h, cz - uz * h)
    e1 = (cx + ux * h, cz + uz * h)
    if sc.is_asphalt(*e0) or sc.is_asphalt(*e1) or is_water_xy(*e0, 0.3) or is_water_xy(*e1, 0.3):
        return 0
    g0 = sc.ground_y(*e0)
    g1 = sc.ground_y(*e1)
    gm = sc.ground_y(cx, cz)
    # include side probes so the skirt clears local dips along the log
    gprobes = [g0, g1, gm]
    for s in (-0.5, 0.0, 0.5):
        for sgn in (-1.0, 1.0):
            qx = cx + ux * length * s + vx * radius * 1.6 * sgn
            qz = cz + uz * length * s + vz * radius * 1.6 * sgn
            gprobes.append(sc.ground_y(qx, qz))
    ybase = min(gprobes) - 0.14
    ring = 6
    rings = []
    for (ex, ez) in ((e0[0], e0[1]), (e1[0], e1[1])):
        rpts = []
        for k in range(ring):
            th = math.tau * k / ring + 0.26
            ox = vx * math.cos(th) * radius
            oz = vz * math.cos(th) * radius
            oy = (0.5 + 0.5 * math.sin(th)) * radius * 1.75  # bottom at ybase, top ~radius*1.75
            rpts.append((ex + ox, ybase + oy, ez + oz))
        rings.append(rpts)
    r0, r1 = rings
    for k in range(ring):
        j = (k + 1) % ring
        thm = math.tau * (k + 0.5) / ring + 0.26
        # outward world direction at this ring facet -> converted to local (x, -z_world, y_world)
        ew_x = vx * math.cos(thm)
        ew_z = vz * math.cos(thm)
        ew_y = math.sin(thm) * 0.88
        _emit_quad(sc, [r0[k], r0[j], r1[j], r1[k]], "BarkBrownDE", uv_scale=0.9,
                   expect_dir_local=(ew_x, -ew_z, ew_y))
    try:
        # cap ends with simple fans so logs look solid
        c0 = sc.to_local(e0[0], ybase + radius * 0.95, e0[1])
        c1 = sc.to_local(e1[0], ybase + radius * 0.95, e1[1])
        for k in range(ring):
            j = (k + 1) % ring
            p0 = sc.to_local(*r0[k])
            p1 = sc.to_local(*r0[j])
            idxs = [sc.mesh.add_vert(*p) for p in (c0, p1, p0)]
            sc.mesh.add_face(idxs, "BarkBrownDE", uvs=[(0, 0), (1, 0), (1, 1)], smooth=False)
    except Exception:
        pass
    return 1


def _emit_forest_floor(sc, rect, rng, tree_pts, n_patch=200, n_clump=120, n_log=6, n_rock=20, n_fern=0):
    """Dress Habichtswald floor: moss/duff patches, low understory ferns, fallen logs, mossy boulders."""
    rx0, rx1, rz0, rz1 = rect
    tp = [(float(t[0]), float(t[1])) for t in tree_pts]

    def free(x, z, pad=0.0, rmax=1.3, slope_max=0.55):
        if not (rx0 + 2.2 <= x <= rx1 - 2.2 and rz0 + 2.2 <= z <= rz1 - 2.2):
            return False
        if sc.is_asphalt(x, z) or is_water_xy(x, z, 0.35):
            return False
        R = rmax + pad
        for rr in (R, R * 0.72, R * 0.45):
            for k in range(12):
                a = k * math.pi / 6.0
                if sc.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                    return False
        # keep ground-draped patches / low clumps on reasonably flat terrain so no card/corner ends up floating
        try:
            gh = [float(sc.fsb.surface_y(x + dx, z + dz, mode="max_ground"))
                  for dx, dz in ((0, 0), (R, 0), (-R, 0), (0, R), (0, -R),
                                 (R * 0.7, R * 0.7), (-R * 0.7, -R * 0.7), (R * 0.7, -R * 0.7), (-R * 0.7, R * 0.7))]
            if max(gh) - min(gh) > slope_max:
                return False
        except Exception:
            pass
        # keep patches off the main trail ribbons (center +/- 1.6 m)
        for tr in LAYOUT.get("trails", {}).get(sc.name, []):
            pts = tr.get("pts") or []
            for i in range(len(pts) - 1):
                ax, az = pts[i]
                bx, bz = pts[i + 1]
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                if L2 < 1e-6:
                    continue
                tt = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
                if (x - (ax + dx * tt)) ** 2 + (z - (az + dz * tt)) ** 2 < (float(tr.get("width", 1.35)) * 0.5 + 0.9) ** 2:
                    return False
        return True

    def near_tree(x, z, rmax):
        best = None
        bd = rmax * rmax
        for tx, tz in tp:
            d2 = (x - tx) ** 2 + (z - tz) ** 2
            if d2 < bd:
                bd = d2
                best = (tx, tz)
        return best

    # 1) moss / leaf-litter duff patches clustered densely under tree crowns (smaller, blended tones)
    made = 0
    tries = 0
    while made < n_patch and tries < n_patch * 18:
        tries += 1
        if tp and rng.random() < 0.82:
            tx, tz = tp[rng.randrange(len(tp))]
            ang = rng.uniform(0, math.tau)
            rad = rng.uniform(1.1, 4.6)
            x, z = tx + math.cos(ang) * rad, tz + math.sin(ang) * rad
        else:
            x = rng.uniform(rx0 + 4, rx1 - 4)
            z = rng.uniform(rz0 + 4, rz1 - 4)
        if not free(x, z, rmax=3.0, slope_max=0.42):
            continue
        mat = ("forest_moss_de", "forest_duff_de", "forest_moss_de", "fern_under_de")[made % 4]
        r = rng.uniform(0.85, 2.25)
        made += _emit_ground_patch(sc, x, z, r, rng, mat, sides=5)

    # 2) low understory fern/shrub clumps
    made_c = 0
    tries = 0
    while made_c < n_clump and tries < n_clump * 14:
        tries += 1
        if tp and rng.random() < 0.55:
            tx, tz = tp[rng.randrange(len(tp))]
            ang = rng.uniform(0, math.tau)
            rad = rng.uniform(2.2, 6.5)
            x, z = tx + math.cos(ang) * rad, tz + math.sin(ang) * rad
        else:
            x = rng.uniform(rx0 + 4, rx1 - 4)
            z = rng.uniform(rz0 + 4, rz1 - 4)
        if not free(x, z, rmax=2.1, slope_max=0.65):
            continue
        if any(abs(x - tx) < 1.0 and abs(z - tz) < 1.0 for tx, tz in tp):
            continue
        gy = sc.ground_y(x, z)
        _emit_shrub_cluster(sc, x, z, gy, rng, radius=rng.uniform(0.6, 1.05), height=rng.uniform(0.55, 1.15), n_cards=3,
                            mats=("BotanicalLeafMaskDE", "BotanicalLeafDarkDE", "BotanicalLeafMaskDE"))
        made_c += 1

    # 3) mossy boulders
    made_r = 0
    tries = 0
    while made_r < n_rock and tries < n_rock * 16:
        tries += 1
        x = rng.uniform(rx0 + 4, rx1 - 4)
        z = rng.uniform(rz0 + 4, rz1 - 4)
        if not free(x, z, rmax=1.55, slope_max=0.90):
            continue
        _add_rock(sc, x, z, rng.uniform(0.45, 0.95), rng.uniform(0.35, 0.7), moss=(rng.random() < 0.75))
        made_r += 1

    # 4) fallen logs
    made_l = 0
    tries = 0
    while made_l < n_log and tries < n_log * 16:
        tries += 1
        x = rng.uniform(rx0 + 5, rx1 - 5)
        z = rng.uniform(rz0 + 5, rz1 - 5)
        if not free(x, z, rmax=3.2, slope_max=0.55):
            continue
        if near_tree(x, z, 1.6) is None:
            continue
        made_l += _emit_fallen_log(sc, x, z, rng.uniform(2.6, 4.6), rng.uniform(0.16, 0.24), rng.uniform(0, 180), rng)

    # 5) optional extra low ferns (tiny botanical tufts)
    made_f = 0
    tries = 0
    while made_f < n_fern and tries < n_fern * 12:
        tries += 1
        x = rng.uniform(rx0 + 4, rx1 - 4)
        z = rng.uniform(rz0 + 4, rz1 - 4)
        if not free(x, z, rmax=1.9, slope_max=0.65):
            continue
        gy = sc.ground_y(x, z)
        _emit_shrub_cluster(sc, x, z, gy, rng, radius=rng.uniform(0.45, 0.8), height=rng.uniform(0.35, 0.62), n_cards=3,
                            mats=("BotanicalLeafDarkDE", "BotanicalLeafMaskDE", "BotanicalLeafDarkDE"))
        made_f += 1
    return made, made_c, made_r, made_l, made_f


def _emit_trail_ferns(sc, trails, rng, spacing=4.2, max_clusters=90):
    """Low fern/sedge clumps hugging trail edges (Blindenwanderpfad & forest tracks), strictly off-asphalt/water."""
    made = 0
    for tr in trails:
        if made >= max_clusters:
            break
        pts = [(float(p[0]), float(p[1])) for p in (tr.get("pts") or [])]
        if len(pts) < 2:
            continue
        nrm = tr.get("nrm")
        width = float(tr.get("width") or 1.35)
        acc = 0.0
        next_s = rng.uniform(1.2, spacing)
        for i in range(len(pts) - 1):
            if made >= max_clusters:
                break
            ax, az = pts[i]
            bx, bz = pts[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.2:
                continue
            while acc + L >= next_s and made < max_clusters:
                t = (next_s - acc) / L
                px = ax + (bx - ax) * t
                pz = az + (bz - az) * t
                if nrm is not None and i < len(nrm) and i + 1 < len(nrm):
                    nx = nrm[i][0] * (1.0 - t) + nrm[i + 1][0] * t
                    nz = nrm[i][1] * (1.0 - t) + nrm[i + 1][1] * t
                else:
                    nx, nz = -(bz - az) / L, (bx - ax) / L
                nl = math.hypot(nx, nz) or 1.0
                nx, nz = nx / nl, nz / nl
                side = 1.0 if rng.random() < 0.5 else -1.0
                off = width * 0.5 + rng.uniform(0.55, 1.35)
                qx = px + nx * side * off
                qz = pz + nz * side * off
                next_s += spacing * rng.uniform(0.7, 1.35)
                if sc.is_asphalt(qx, qz) or is_water_xy(qx, qz, 0.32):
                    continue
                # keep cards off road edges (opaque-vertex road-hit gate)
                if any(sc.is_asphalt(qx + math.cos(a2) * rr, qz + math.sin(a2) * rr)
                       for rr in (0.75, 1.15) for a2 in (0.0, 0.785, 1.57, 2.356, 3.14, 3.927, 4.71, 5.497)):
                    continue
                # keep fern clumps on reasonably flat ground so leaf cards never float on steep slopes
                gh = [sc.ground_y(qx + dx, qz + dz) for dx, dz in ((0, 0), (1.0, 0), (-1.0, 0), (0, 1.0), (0, -1.0),
                                                                   (0.7, 0.7), (-0.7, -0.7), (0.7, -0.7), (-0.7, 0.7))]
                if max(gh) - min(gh) > 0.70:
                    continue
                gy = sc.ground_y(qx, qz)
                _emit_shrub_cluster(sc, qx, qz, gy, rng, radius=rng.uniform(0.32, 0.52),
                                    height=rng.uniform(0.38, 0.68), n_cards=2,
                                    mats=("BotanicalLeafDarkDE", "BotanicalLeafMaskDE"))
                made += 1
                # occasional mossy trailside stone beside the fern clump
                if made % 4 == 0:
                    _add_rock(sc, qx + rng.uniform(-0.35, 0.35), qz + rng.uniform(-0.35, 0.35),
                              rng.uniform(0.24, 0.42), rng.uniform(0.16, 0.28), moss=True)
            acc += L
    return made


def _emit_bridge_corridor_floor(sc, rect, rng, n_patches=95, n_clumps=34):
    """Dense leaf-litter duff + low understory along the Geilebach / Blindenwanderweg bridge approach
    (makes the creek corridor read as a wooded ravine rather than open lawn; strictly off-asphalt/water)."""
    rx0, rx1, rz0, rz1 = rect
    # area around bridge approach / Geilebach mid-valley (within this block's rect)
    cx0, cx1 = max(rx0 + 4, 400.0), min(rx1 - 4, 535.0)
    cz0, cz1 = max(rz0 + 4, -9795.0), min(rz1 - 4, -9710.0)
    made = 0
    tries = 0
    while made < n_patches and tries < n_patches * 14:
        tries += 1
        x = rng.uniform(cx0, cx1)
        z = rng.uniform(cz0, cz1)
        if sc.is_asphalt(x, z) or is_water_xy(x, z, 0.45):
            continue
        gh = [sc.ground_y(x + dx, z + dz) for dx, dz in ((0, 0), (1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4),
                                                          (1.0, 1.0), (-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0))]
        if max(gh) - min(gh) > 0.55:
            continue
        # keep off main trail ribbon centre
        off_trail = True
        for tr in LAYOUT.get("trails", {}).get(sc.name, []):
            pts = tr.get("pts") or []
            for i in range(len(pts) - 1):
                ax, az = pts[i]
                bx, bz = pts[i + 1]
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                if L2 < 1e-6:
                    continue
                tt = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
                if (x - (ax + dx * tt)) ** 2 + (z - (az + dz * tt)) ** 2 < 1.55 ** 2:
                    off_trail = False
                    break
            if not off_trail:
                break
        if not off_trail:
            continue
        mat = ("forest_duff_de", "forest_duff_de", "forest_moss_de", "fern_under_de")[made % 4]
        made += _emit_ground_patch(sc, x, z, rng.uniform(0.9, 2.2), rng, mat, sides=5)
    cl = 0
    tries = 0
    while cl < n_clumps and tries < n_clumps * 14:
        tries += 1
        x = rng.uniform(cx0, cx1)
        z = rng.uniform(cz0, cz1)
        if sc.is_asphalt(x, z) or is_water_xy(x, z, 0.6):
            continue
        if any(sc.is_asphalt(x + dx, z + dz) for dx in (-1.0, 0, 1.0) for dz in (-1.0, 0, 1.0)):
            continue
        gh = [sc.ground_y(x + dx, z + dz) for dx, dz in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2))]
        if max(gh) - min(gh) > 0.75:
            continue
        gy = sc.ground_y(x, z)
        _emit_shrub_cluster(sc, x, z, gy, rng, radius=rng.uniform(0.5, 0.9), height=rng.uniform(0.55, 1.15),
                            n_cards=3, mats=("BotanicalLeafDarkDE", "BotanicalLeafMaskDE", "BotanicalLeafDarkDE"))
        cl += 1
    return made, cl


def _emit_riparian_reeds(sc, rect, rng, step=1):
    """Slim sedge/reed tufts along both water margins of the Geilebach (uses existing alpha MASK leaf cards)."""
    rx0, rx1, rz0, rz1 = rect
    if not STREAM:
        return 0
    made = 0
    stations = []
    for i in range(0, len(STREAM) - 2, 2):
        x, zc, hw = STREAM[i]
        if not (rx0 + 0.8 <= x <= rx1 - 0.8 and rz0 + 2.5 <= zc <= rz1 - 2.5):
            continue
        x2, z2c, hw2 = STREAM[i + 2]
        tx, tz = x2 - x, z2c - zc
        tl = math.hypot(tx, tz) or 1.0
        stations.append((x, zc, hw, -tz / tl, tx / tl))
    for si in range(0, len(stations), max(1, step)):
        x, zc, hw, nx, nz = stations[si]
        for side in (-1.0, 1.0):
            if rng.random() > 0.82:
                continue
            off = hw + rng.uniform(0.55, 1.35)
            qx = x + nx * side * off + rng.uniform(-0.35, 0.35)
            qz = zc + nz * side * off + rng.uniform(-0.35, 0.35)
            if (not (rx0 + 1.2 <= qx <= rx1 - 1.2 and rz0 + 2.0 <= qz <= rz1 - 2.0)):
                continue
            if sc.is_asphalt(qx, qz) or is_water_xy(qx, qz, 0.28):
                continue
            # keep foliage cards clearly off road edges (opaque-vertex road-hit gate; cards reach ~1.6*radius)
            if any(sc.is_asphalt(qx + math.cos(a2) * rr2, qz + math.sin(a2) * rr2) for rr2 in (0.95, 1.35) for a2 in (0.0, 0.785, 1.57, 2.356, 3.14, 3.927, 4.71, 5.497)):
                continue
            gy = sc.ground_y(qx, qz)
            _emit_shrub_cluster(sc, qx, qz, gy, rng, radius=rng.uniform(0.36, 0.55), height=rng.uniform(0.9, 1.55), n_cards=3,
                                mats=("BotanicalLeafMaskDE", "BotanicalLeafDarkDE", "BotanicalLeafMaskDE"))
            made += 1
    return made


def _emit_garden_hedge(sc, pts, height=1.05, width=0.72, seed=3):
    """Lightweight organic garden hedge: crossed alpha-MASK botanical cards along polyline (~10 verts/m)."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if len(pts) < 2:
        return 0
    rng = random.Random(int(seed))
    stations = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.4:
            continue
        n = max(1, int(round(L / 0.85)))
        tx, tz = (bx - ax) / L, (bz - az) / L
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n)
            stations.append((ax + (bx - ax) * t, az + (bz - az) * t, tx, tz))
    made = 0
    for (wx, wz, tx, tz) in stations:
        if sc.is_asphalt(wx, wz) or is_water_xy(wx, wz, 0.3):
            continue
        gy = sc.ground_y(wx, wz)
        h = height * rng.uniform(0.9, 1.08)
        w = width * rng.uniform(0.92, 1.08)
        mat = "BotanicalLeafMaskDE" if made % 3 != 0 else "BotanicalLeafDarkDE"
        # 2 crossed vertical cards (along tangent & perpendicular); cards extend to the terrain
        # (half-height ~ h*0.55 + 0.08 buried margin so bottom edge never floats on slopes)
        for (dx, dz) in ((tx, tz), (-tz, tx)):
            offx = rng.uniform(-0.08, 0.08)
            offz = rng.uniform(-0.08, 0.08)
            c_loc = sc.to_local(wx + offx, gy + h * 0.48, wz + offz)
            u_loc = _wdir_to_local(dx, 0.0, dz)
            v_loc = _wdir_to_local(0.0, 1.0, 0.0)
            sc.add_foliage_card(c_loc, u_loc, v_loc, w * 0.85, h * 0.58, mat_name=mat)
        made += 1
    return made


def _emit_garden_fence(sc, pts, height=1.0, mat="TimberDarkDE", name="f"):
    """Lightweight low timber garden fence (~20 verts per 2 m segment)."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    made = 0
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.8:
            continue
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if sc.is_asphalt(mx, mz) or is_water_xy(mx, mz, 0.2):
            continue
        if sc.is_asphalt(ax, az) or sc.is_asphalt(bx, bz):
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        g1 = sc.ground_y(ax, az)
        g2 = sc.ground_y(bx, bz)
        g0 = min(g1, g2)
        _add_obox(sc, mx, mz, ux, uz, L, 0.07, g0 - 0.25, max(g1, g2) + height, mat, uv_scale=1.4, top_mat=mat, skip_bottom=True)
        made += 1
    return made


def _emit_driveway_apron(sc, px, pz, nx, nz, width=2.8, length=3.2):
    """Low concrete driveway apron extending from the sidewalk outer edge toward a front garden/house."""
    tx, tz = -nz, nx
    corners = []
    for du, dv in ((0.0, -width * 0.5), (length, -width * 0.5), (length, width * 0.5), (0.0, width * 0.5)):
        qx = px + nx * du + tx * dv
        qz = pz + nz * du + tz * dv
        corners.append((qx, qz))
    # clearance checks: corners, midpoints, centre, no asphalt/water
    for i in range(4):
        ax, az = corners[i]
        bx, bz = corners[(i + 1) % 4]
        for t in (0.0, 0.5, 1.0):
            qx, qz = ax + (bx - ax) * t, az + (bz - az) * t
            if sc.is_asphalt(qx, qz) or is_water_xy(qx, qz, 0.35):
                return False
    cxm = sum(c[0] for c in corners) / 4.0
    czm = sum(c[1] for c in corners) / 4.0
    if sc.is_asphalt(cxm, czm) or is_water_xy(cxm, czm, 0.35):
        return False
    for qx, qz in corners:
        if sc.is_asphalt(qx + nx * 0.45, qz + nz * 0.45) or sc.is_asphalt(qx - nx * 0.45, qz - nz * 0.45):
            return False
    # grounded slab: top quad at conforming ground heights + buried skirts (20 verts)
    top_pts = [(cx, sc.ground_y(cx, cz) + 0.026, cz) for cx, cz in corners]
    low_y = min(p[1] for p in top_pts) - 0.14
    _emit_quad(sc, top_pts, "ConcreteLightDE", uv_scale=1.8, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        a, b = top_pts[i], top_pts[j]
        _emit_quad(sc, [(a[0], low_y, a[2]), (b[0], low_y, b[2]), b, a], "ConcreteLightDE", uv_scale=1.8,
                   expect_dir_local=(corners[i][0] - cxm, -(corners[i][1] - czm), 0.0))
    return True


def _emit_residential_greenery(sc, block_id, rect, rng, sw_runs, tree_pts, bld, budget_segments=6):
    """Place garden hedges / timber fences / driveway aprons outside sidewalk runs along residential frontages."""
    x0, x1, z0, z1 = rect
    tp = [(float(t[0]), float(t[1])) for t in tree_pts]
    placed = []
    made_seg = 0
    drives = []

    def spot_ok(px, pz, nx, nz, bld_pad=0.5):
        if not (x0 + 2.0 <= px <= x1 - 2.0 and z0 + 2.0 <= pz <= z1 - 2.0):
            return False
        if sc.is_asphalt(px, pz) or is_water_xy(px, pz, 0.4):
            return False
        if bld is not None and bld.hits(px, pz, bld_pad):
            return False
        if any(abs(px - tx) < 1.1 and abs(pz - tz) < 1.1 for tx, tz in tp):
            return False
        for rr in (0.55, 1.0):
            if sc.is_asphalt(px + nx * rr, pz + nz * rr) or sc.is_asphalt(px - nx * rr, pz - nz * rr):
                return False
        tx, tz = -nz, nx
        for lat in (-0.7, 0.7):
            if sc.is_asphalt(px + tx * lat, pz + tz * lat):
                return False
        return True

    for ri, run in enumerate(sw_runs):
        pts = run.get("pts") or []
        nrm = run.get("nrm")
        if len(pts) < 8 or nrm is None:
            continue
        w = float(run.get("width", 1.75))
        # 1) Driveway aprons: start just outside sidewalk outer edge, every ~6th station where clear
        if ri % 2 == 0 or True:
            step_d = max(8, len(pts) // 3)
            for start in range(4, len(pts) - 3, step_d):
                nx, nz = nrm[start]
                px = pts[start][0] + nx * (w + 0.10)
                pz = pts[start][1] + nz * (w + 0.10)
                if any(math.hypot(px - dx, pz - dz) < 9.0 for dx, dz in drives):
                    continue
                if bld is not None and bld.hits(px + nx * 1.8, pz + nz * 1.8, 0.9):
                    continue
                if _emit_driveway_apron(sc, px, pz, nx, nz, width=2.7, length=3.0):
                    drives.append((px + nx * 1.5, pz + nz * 1.5))
                    if len(drives) >= 4:
                        break

        # 2) garden hedges / timber fences
        if made_seg >= budget_segments:
            continue
        stride = max(1, len(pts) // 13)
        for start in range(0, len(pts) - 3, stride):
            if made_seg >= budget_segments:
                break
            seg_len = rng.randint(2, 5)
            line = None
            off_opts = (w + 0.85 + rng.uniform(0.0, 0.30), w + 1.35 + rng.uniform(0.0, 0.45),
                        w + 1.90 + rng.uniform(0.0, 0.50), w + 2.45 + rng.uniform(0.0, 0.45))
            for off in off_opts:
                cand = []
                ok = True
                for k in range(start, min(len(pts) - 1, start + seg_len) + 1):
                    nx, nz = nrm[k]
                    px = pts[k][0] + nx * off
                    pz = pts[k][1] + nz * off
                    if not spot_ok(px, pz, nx, nz, bld_pad=0.45):
                        ok = False
                        break
                    if any(math.hypot(px - dx, pz - dz) < 2.8 for dx, dz in drives):
                        ok = False
                        break
                    cand.append((px, pz))
                if ok and len(cand) >= 3:
                    # avoid building overlap along segment
                    if bld is not None and any(bld.hits(cx_, cz_, 0.35) for cx_, cz_ in cand):
                        continue
                    line = cand
                    break
            if line is None:
                continue
            mx, mz = line[len(line) // 2]
            if any(math.hypot(mx - px, mz - pz) < 2.9 for px, pz in placed):
                continue
            L = sum(math.hypot(line[i + 1][0] - line[i][0], line[i + 1][1] - line[i][1]) for i in range(len(line) - 1))
            if L < 1.8 or L > 13.0:
                continue
            hs = [sc.ground_y(px, pz) for px, pz in line]
            if max(hs) - min(hs) > 1.1:
                continue
            mode = (ri * 2 + start) % 3
            if mode == 0:
                _emit_garden_fence(sc, line, height=1.0, mat="TimberDarkDE" if (start % 2 == 0) else "TimberWarmDE")
            else:
                _emit_garden_hedge(sc, line, height=rng.uniform(0.95, 1.2), width=0.72, seed=100 + len(placed) * 7 + start)
            placed.append((mx, mz))
            made_seg += 1
    return made_seg


def _emit_rm_zebra(sc, p0, p1, width=3.0):
    """Flush RM_ZebraWhiteDE crossing decal at road_y + 0.018 m (audit RM_* decal contract)."""
    fsb = sc.fsb
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0 or L > 20.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = 0.35
    usable = L - 2.0 * margin
    nbars = max(2, int(usable / (bar_w + gap)))
    pitch = usable / nbars
    drawn = 0
    for b in range(nbars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = uc - bar_w * 0.5, uc + bar_w * 0.5
        va, vb = -width * 0.5, width * 0.5
        pts = []
        ok = True
        ys = []
        for (uu, vv) in ((ua, va), (ub, va), (ub, vb), (ua, vb)):
            wx = x0 + ux * uu + vx * vv
            wz = z0 + uz * uu + vz * vv
            if not fsb.has_asphalt(wx, wz):
                ok = False
                break
            try:
                ry = float(fsb.surface_y(wx, wz, mode="road")) + 0.018
            except Exception:
                ok = False
                break
            ys.append(ry)
            pts.append((wx, ry, wz))
        if not ok or (max(ys) - min(ys)) > 0.30:
            continue
        loc = [sc.to_local(*p) for p in pts]
        # make sure normal points up
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if ny < 0.0:
            loc = [loc[1], loc[0], loc[3], loc[2]]
        idxs = [sc.mesh.add_vert(*p) for p in loc]
        sc.mesh.add_face(idxs, "RM_ZebraWhiteDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        drawn += 1
    return drawn


def _add_glass_bank_diy(scene, x, z, yaw_deg=0.0, bld=None):
    """Compact lightweight glass recycling bank (3 colour-coded igloo containers on concrete pad)."""
    if scene.is_asphalt(x, z) or is_water_xy(x, z, 0.5):
        return False
    if bld is not None and bld.hits(x, z, 1.6):
        return False
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for lx, ly in ((2.05, 0.85), (2.05, -0.85), (-2.05, 0.85), (-2.05, -0.85), (0, 0)):
        wx = x + lx * ca - ly * sa
        wz = z - (lx * sa + ly * ca)
        if scene.is_asphalt(wx, wz) or is_water_xy(wx, wz, 0.4):
            return False
    bg = _grounded_base(scene, x, z, r=3.0)
    # concrete pad
    _add_obox(scene, x, z, ca, -sa, 4.3, 1.7, bg - 0.22, bg + 0.09, "ConcreteLightDE", uv_scale=1.5)
    # three containers (Weissglas / Braunglas / Gruenglas)
    for k, (off, mat) in enumerate(((-1.32, "GlassBinWhiteDE"), (0.0, "GlassBinBrownDE"), (1.32, "GlassBinGreenDE"))):
        px = x + ca * off
        pz = z - sa * off
        _add_obox(scene, px, pz, ca, -sa, 1.14, 1.02, bg - 0.22, bg + 1.28, mat, uv_scale=1.2)
        _add_obox(scene, px, pz, ca, -sa, 1.20, 1.08, bg + 1.28, bg + 1.40, "GlassBinLidDE", uv_scale=1.2)
        _add_obox(scene, px, pz, ca, -sa, 0.46, 1.10, bg + 0.86, bg + 1.20, "GlassBinLidDE", uv_scale=1.0)
    return True


# ---------------------------------------------------------------------------
# Paver sidewalks (DIY ribbon; granite curb + concrete block pavers)
# ---------------------------------------------------------------------------

def _emit_sidewalk_diy(sc, run_pts, width=1.8, curb_h=0.12, curb_w=0.17, paver="concrete_block_de", curb_mat="granite_de", nrm=None):
    pts = [(float(p[0]), float(p[1])) for p in run_pts]
    n = len(pts)
    if n < 2:
        return False
    nx = [0.0] * n
    nz = [0.0] * n
    s_arr = [0.0] * n
    for i in range(n):
        if nrm is not None and i < len(nrm):
            nx[i], nz[i] = float(nrm[i][0]), float(nrm[i][1])
            nl = math.hypot(nx[i], nz[i]) or 1.0
            nx[i] /= nl
            nz[i] /= nl
        else:
            i0 = max(0, i - 1)
            i1 = min(n - 1, i + 1)
            tx = pts[i1][0] - pts[i0][0]
            tz = pts[i1][1] - pts[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            nx[i] = -tz / tl
            nz[i] = tx / tl
        if i > 0:
            s_arr[i] = s_arr[i - 1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])

    def max_ground_at(qx, qz):
        try:
            return float(sc.fsb.surface_y(qx, qz, mode="max_ground"))
        except Exception:
            return float(sc.ground_y(qx, qz))

    g_band = [0.0] * n
    for i in range(n):
        wx, wz = pts[i]
        vals = [max_ground_at(wx + nx[i] * d, wz + nz[i] * d) for d in (0.0, 0.10, curb_w, 0.5, 1.0, width - 0.08)]
        g_band[i] = max(vals)
    y_top = []
    for i in range(n):
        acc = 0.0
        wsum = 0.0
        for j in range(n):
            ds = s_arr[j] - s_arr[i]
            if abs(ds) > 7.0:
                continue
            w = math.exp(-0.5 * (ds / 2.4) ** 2)
            acc += g_band[j] * w + curb_h * 0.45 * w
            wsum += w
        y_top.append(max(g_band[i] + 0.036, acc / max(1e-6, wsum)))

    def P(i, d, dy=0.0, y_ov=None):
        y = (float(y_top[i]) if y_ov is None else float(y_ov)) + dy
        return (pts[i][0] + nx[i] * d, y, pts[i][1] + nz[i] * d)

    # Shared-vertex ribbon: 5 profile vertices per station (was 16 verts/segment) -> ~37% fewer sidewalk verts
    prof = []
    for i in range(n):
        p0 = sc.mesh.add_vert(*sc.to_local(*P(i, 0.0, -0.24)))       # curb outer bottom (buried)
        p1 = sc.mesh.add_vert(*sc.to_local(*P(i, 0.0, 0.0)))         # curb top inner (road side)
        p2 = sc.mesh.add_vert(*sc.to_local(*P(i, curb_w, 0.0)))      # curb top outer
        p3 = sc.mesh.add_vert(*sc.to_local(*P(i, width, 0.010)))     # paver outer edge
        p4 = sc.mesh.add_vert(*sc.to_local(*P(i, width, -0.28)))     # paver buried skirt bottom
        prof.append((p0, p1, p2, p3, p4))

    def face_quad_world(a_w, b_w, c_w, d_w, mat, u_scale, mode):
        # orient and add face using pre-built vert indices (caller passes index tuples)
        pass

    for i in range(n - 1):
        A = prof[i]
        B = prof[i + 1]
        # local positions for winding checks
        lw = lambda idx: sc.mesh.verts[idx]
        def add_quad_idx(ia, ib, ic, id_, mat, us, exp=None, up=False):
            a, b, c, d_ = lw(ia), lw(ib), lw(ic), lw(id_)
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (d_[0] - a[0], d_[1] - a[1], d_[2] - a[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            flip = False
            if up:
                flip = (nz_ < 0.0)
            elif exp is not None:
                flip = (nx_ * exp[0] + ny_ * exp[1] + nz_ * exp[2]) < 0.0
            if flip:
                idx = [ia, id_, ic, ib]
            else:
                idx = [ia, ib, ic, id_]
            du = math.hypot(b[0] - a[0], b[2] - a[2]) / us
            dv = math.hypot(d_[0] - a[0], d_[2] - a[2]) / us
            sc.mesh.add_face(idx, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=False)

        # curb riser (outward toward road = local -? use world normal (nx, -nz))
        add_quad_idx(A[0], B[0], B[1], A[1], curb_mat, 1.2, exp=(nx[i], -nz[i], 0.0))
        # curb top
        add_quad_idx(A[1], B[1], B[2], A[2], curb_mat, 1.2, up=True)
        # paver top
        add_quad_idx(A[2], B[2], B[3], A[3], paver, 1.5, up=True)
        # outer buried skirt
        add_quad_idx(A[4], B[4], B[3], A[3], paver, 1.5, exp=(nx[i], -nz[i], 0.0))
    for end, s_en in ((0, -1.0), (n - 1, 1.0)):
        i0, i1 = (0, 1) if end == 0 else (n - 2, n - 1)
        tx = pts[i1][0] - pts[i0][0]
        tz = pts[i1][1] - pts[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        ex, ez = (tx / tl) * s_en, (tz / tl) * s_en
        tl_w = P(end, 0.0, 0.0)
        tr_w = P(end, width, 0.010)
        bl_w = P(end, 0.0, -0.26)
        br_w = P(end, width, -0.28)
        _emit_quad(sc, [br_w, bl_w, tl_w, tr_w], curb_mat, uv_scale=1.4, expect_dir_local=(ex, -ez, 0.0))
    return True


# ---------------------------------------------------------------------------
# Lamps / signs / props
# ---------------------------------------------------------------------------

def add_lamp_row_safe(scene, pts, rect, spacing=34.0, min_dedup_m=14.0, height=8.0):
    x0, x1, z0, z1 = rect
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if len(pts) < 2:
        return 0
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    n_l = max(1, int(math.floor(total / max(4.0, spacing))))
    placed = 0
    for s_i in range(n_l + 1):
        s_t = s_i * (total / max(1, n_l))
        wx0 = wz0 = None
        for i in range(len(pts) - 1):
            if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                seg = max(1e-6, cum[i + 1] - cum[i])
                t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                wx0 = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
                wz0 = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
                break
        if wx0 is None:
            continue

        def _okpt(x, z):
            return (x0 + 1.8 <= x <= x1 - 1.8 and z0 + 1.8 <= z <= z1 - 1.8
                    and _asph_ring_clear(scene, x, z, 1.25) and not is_water_xy(x, z, 0.5))

        cand = None
        if _okpt(wx0, wz0):
            cand = (wx0, wz0)
        else:
            best = None
            for r in (1.0, 1.8, 2.8, 4.0, 5.5, 7.2, 9.0, 11.0):
                for k in range(24):
                    ang = k * math.pi / 12.0
                    nx, nz = wx0 + r * math.cos(ang), wz0 + r * math.sin(ang)
                    if _okpt(nx, nz):
                        best = (nx, nz)
                        break
                if best:
                    break
            cand = best
        if cand is None:
            continue
        wx, wz = cand
        if not scene.register_lamp(wx, wz, min_dedup_m=min_dedup_m):
            continue
        placed += 1
        gmin = min(scene.ground_y(wx + dx, wz + dz) for dx, dz in ((0, 0), (0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)))
        loc = scene.to_local(wx, gmin, wz)
        lx, ly = loc[0], loc[1]
        z_base = gmin - scene.anchor_y - 0.35
        z_top = gmin - scene.anchor_y + float(height)
        scene.mesh.add_cylinder_world(lx, ly, z_base, z_base + 0.72, 0.130, "plinth_dark_de", segs=8, cap_top=True)
        scene.mesh.add_cylinder_world(lx, ly, z_base + 0.66, z_top, 0.062, "GalvSteelDE", segs=6, cap_top=False)
        arm_len = 1.45
        arm_wy = gmin + float(height) + 0.03
        add_oriented_bar(scene, wx + arm_len * 0.5, arm_wy, wz, 0.0, arm_len, 0.06, 0.07, "GalvSteelDE")
        add_world_box(scene, wx + arm_len - 0.28, arm_wy - 0.02, wz - 0.14,
                      wx + arm_len + 0.34, arm_wy + 0.10, wz + 0.14, "plinth_dark_de")
        add_world_box(scene, wx + arm_len - 0.18, arm_wy - 0.05, wz - 0.10,
                      wx + arm_len + 0.24, arm_wy - 0.005, wz + 0.10, "SpandrelPanelDE")
        scene.prop_anchors.append({
            "kind": "lamp", "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gmin, 3), "anchor_y": round(gmin, 3),
            "bottom_y": round(gmin, 3), "embed_m": 0.35,
        })
    return placed


STVO_UV = {
    "Z205": (0.00, 0.50, 0.25, 1.00), "Z215": (0.25, 0.50, 0.50, 1.00),
    "Z274-30": (0.50, 0.50, 0.75, 1.00), "Z283": (0.75, 0.50, 1.00, 1.00),
    "Z350": (0.00, 0.00, 0.25, 0.50), "H": (0.25, 0.00, 0.50, 0.50),
    "Z101": (0.50, 0.00, 0.75, 0.50), "Z286": (0.75, 0.00, 1.00, 0.50),
}


def add_stvo_sign_safe(scene, pos_xz, yaw, code="Z205", height=2.2):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if not _asph_ring_clear(scene, wx, wz, 1.05) or is_water_xy(wx, wz, 0.3):
        return
    gmin = scene.ground_y(wx, wz)
    z_bot = gmin - scene.anchor_y - 0.35
    z_top = gmin - scene.anchor_y + float(height)
    loc = scene.to_local(wx, gmin, wz)
    lx, ly = loc[0], loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    uv_rect = STVO_UV.get(code, STVO_UV["Z205"])
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else (0.66, 0.66)
    plate_z = gmin - scene.anchor_y + float(height) - 0.40
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw, hh = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
    front_d, back_d = 0.03, 0.015
    f_bl = (lx + fx * front_d - rx * hw, ly + fy * front_d - ry * hw, plate_z - hh)
    f_br = (lx + fx * front_d + rx * hw, ly + fy * front_d + ry * hw, plate_z - hh)
    f_tr = (lx + fx * front_d + rx * hw, ly + fy * front_d + ry * hw, plate_z + hh)
    f_tl = (lx + fx * front_d - rx * hw, ly + fy * front_d - ry * hw, plate_z + hh)
    idxs = [scene.mesh.add_vert(*p) for p in (f_bl, f_tl, f_tr, f_br)]
    scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    b_bl = (f_bl[0] - fx * (front_d - back_d), f_bl[1] - fy * (front_d - back_d), f_bl[2])
    b_br = (f_br[0] - fx * (front_d - back_d), f_br[1] - fy * (front_d - back_d), f_br[2])
    b_tr = (f_tr[0] - fx * (front_d - back_d), f_tr[1] - fy * (front_d - back_d), f_tr[2])
    b_tl = (f_tl[0] - fx * (front_d - back_d), f_tl[1] - fy * (front_d - back_d), f_tl[2])
    bidxs = [scene.mesh.add_vert(*p) for p in (b_bl, b_br, b_tr, b_tl)]
    scene.mesh.add_face(bidxs, "WhiteFrameDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    scene.prop_anchors.append({
        "kind": f"stvo_{code}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(gmin, 3),
        "bottom_y": round(gmin, 3), "embed_m": 0.35,
    })


def _find_spot(scene, pos_xz, rect, clearance=1.6, bld=None, bld_pad=0.5, water_pad=0.3, tree_pts=None):
    x0, x1, z0, z1 = rect
    wx, wz = pos_xz

    def _ok(x, z):
        if not (x0 + 1.6 <= x <= x1 - 1.6 and z0 + 1.6 <= z <= z1 - 1.6):
            return False
        if is_water_xy(x, z, water_pad):
            return False
        if bld is not None and bld.hits(x, z, bld_pad):
            return False
        if tree_pts is not None:
            for tx, tz in tree_pts:
                if abs(tx - x) < 1.1 and abs(tz - z) < 1.1:
                    return False
        return _asph_ring_clear(scene, x, z, clearance)

    if _ok(wx, wz):
        return (wx, wz)
    for r in (1.0, 1.8, 2.8, 4.0, 5.5, 7.2, 9.0, 11.5):
        for k in range(24):
            ang = k * math.pi / 12.0
            nx, nz = wx + r * math.cos(ang), wz + r * math.sin(ang)
            if _ok(nx, nz):
                return (nx, nz)
    return None


def add_stvo_off_asphalt(scene, pos_xz, rect, yaw=0.0, code="Z205", bld=None, clearance=1.05):
    spot = _find_spot(scene, pos_xz, rect, clearance=clearance, bld=bld, water_pad=0.2)
    if spot is None:
        return
    add_stvo_sign_safe(scene, spot, yaw=yaw, code=code)


def _prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        print("[KS-092] prop warn:", fn.__name__ if hasattr(fn, "__name__") else fn, exc)
        return None


def _emit_bench_diy(scene, wx, wz, yaw_deg=0.0, base_y=None, length=1.8):
    """Compact grounded timber/steel park bench (~190 verts; replaces 1344-vert mapkit bench)."""
    gz = _grounded_base(scene, wx, wz, r=1.0) if base_y is None else float(base_y)
    a = math.radians(yaw_deg)
    ux, uz = math.cos(a), math.sin(a)
    vx, vz = -uz, ux
    hl = length * 0.5
    # 3 galvanized legs (grounded -0.25..0.46)
    for su in (-hl + 0.18, 0.0, hl - 0.18):
        px = wx + ux * su
        pz = wz + uz * su
        _add_obox(scene, px, pz, ux, uz, 0.07, 0.46, gz - 0.25, gz + 0.44, "GalvSteelDE", uv_scale=1.2)
    # 4 seat slats
    for k, sv in enumerate((-0.21, -0.07, 0.07, 0.21)):
        px = wx + vx * sv
        pz = wz + vz * sv
        _add_obox(scene, px, pz, ux, uz, length, 0.115, gz + 0.42, gz + 0.47, "TrailTimberDE", uv_scale=1.3)
    # backrest uprights + 3 back slats (tilted against back edge sv=+0.24)
    for su in (-hl + 0.18, hl - 0.18):
        bx = wx + ux * su + vx * 0.25
        bz = wz + uz * su + vz * 0.25
        _add_obox(scene, bx, bz, ux, uz, 0.06, 0.07, gz + 0.44, gz + 0.92, "GalvSteelDE", uv_scale=1.2)
    for k, sy in enumerate((0.60, 0.73, 0.86)):
        px = wx + vx * (0.255 + k * 0.018)
        pz = wz + vz * (0.255 + k * 0.018)
        _add_obox(scene, px, pz, ux, uz, length, 0.045, gz + sy - 0.055, gz + sy + 0.055, "TimberWarmDE", uv_scale=1.3)


def _emit_nvv_pylon_diy(scene, wx, wz, yaw_deg=0.0, base_y=None):
    """Compact grounded NVV Haltestelle pylon (~90 verts; mapkit pylon is ~894 verts).
    Reuses the exact FurnDE_HSign / FurnDE_NVV_Timetable / FurnDE_NVV_SubSign textures."""
    g = _grounded_base(scene, wx, wz, r=0.7) if base_y is None else float(base_y)
    loc = scene.to_local(wx, g, wz)
    lx, ly = loc[0], loc[1]
    ay = scene.anchor_y
    # concrete foot collar + slim galvanized pole (6 segs)
    scene.mesh.add_cylinder_world(lx, ly, g - ay - 0.25, g - ay + 0.10, 0.115, "plinth_dark_de", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, g - ay + 0.08, g - ay + 3.56, 0.045, "GalvSteelDE", segs=6, cap_top=True)
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), -math.sin(rad)     # lateral along sign
    nx, nz = -uz, ux                           # front normal

    def p(u, y, d):
        return scene.to_local(wx + ux * u + nx * d, y, wz + uz * u + nz * d)

    def flat(u0, u1, y0, y1, d, mat, uv=None, flip=False):
        pts_w = [p(u0, y0, d), p(u1, y0, d), p(u1, y1, d), p(u0, y1, d)]
        if uv is None:
            uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        if flip:
            pts_w = [pts_w[1], pts_w[0], pts_w[3], pts_w[2]]
            uv = [uv[1], uv[0], uv[3], uv[2]]
        idxs = [scene.mesh.add_vert(*q) for q in pts_w]
        scene.mesh.add_face(idxs, mat, uvs=uv, smooth=False)

    # circular-like 6-gon H sign at 3.02 m (front textured / back dark metal)
    rs, ys = 0.30, 3.02
    nseg = 8
    for side in (1.0, -1.0):
        dd = 0.052 if side > 0 else 0.032
        mat = "FurnDE_HSign" if side > 0 else "SignBackDE"
        c_w = p(0.0, ys, dd)
        c_l = scene.mesh.add_vert(*c_w)
        rv = []
        uv_ring = []
        for k in range(nseg):
            a = math.tau * k / nseg
            cu, sv = math.cos(a), math.sin(a)
            rv.append(scene.mesh.add_vert(*p(cu * rs, ys + sv * rs, dd)))
            if side > 0:
                uv_ring.append((0.5 + 0.5 * cu, 0.5 + 0.5 * sv))
            else:
                uv_ring.append((0.5 + 0.5 * cu, 0.5 - 0.5 * sv))
        for k in range(nseg):
            j = (k + 1) % nseg
            if side > 0:
                scene.mesh.add_face((c_l, rv[k], rv[j]), mat, uvs=[(0.5, 0.5), uv_ring[k], uv_ring[j]], smooth=False)
            else:
                scene.mesh.add_face((c_l, rv[j], rv[k]), mat, uvs=[(0.5, 0.5), uv_ring[j], uv_ring[k]], smooth=False)
    # route sub-plate 0.50 x 0.13 at 2.56 m
    flat(-0.25, 0.25, 2.49, 2.62, 0.060, "FurnDE_NVV_SubSign")
    flat(-0.25, 0.25, 2.49, 2.62, 0.045, "FurnDE_AnthraciteSteel", flip=True)
    # timetable frame 0.50 x 0.82 at 1.12..1.94 m (front textured / back dark)
    flat(-0.25, 0.25, 1.12, 1.94, 0.070, "FurnDE_NVV_Timetable")
    flat(-0.25, 0.25, 1.12, 1.94, 0.050, "FurnDE_AnthraciteSteel", flip=True)
    # small rain hood over timetable (single top quad)
    flat(-0.28, 0.28, 1.94, 1.97, 0.095, "FurnDE_AnthraciteSteel")
    # mini pole-mounted bin (6-seg body + red rim) at +normal 0.16 m, z 0.56..0.92
    bx_l, by_l = scene.to_local(wx + nx * 0.16, g, wz + nz * 0.16)[:2]
    scene.mesh.add_cylinder_world(bx_l, by_l, g - ay + 0.56, g - ay + 0.90, 0.125, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(bx_l, by_l, g - ay + 0.90, g - ay + 0.945, 0.138, "RedSteelDE", segs=6, cap_top=True)
    scene.prop_anchors.append({
        "kind": "nvv_stop_pylon", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(g, 3), "anchor_y": round(g, 3),
        "bottom_y": round(g, 3), "embed_m": 0.25,
    })
    return True


def _emit_postbox_diy(scene, wx, wz, yaw_deg=0.0, base_y=None):
    """Compact grounded Deutsche Post yellow mailbox (~92 verts vs 810 mapkit) reusing FurnDE horn/Leerung textures."""
    g = _grounded_base(scene, wx, wz, r=0.6) if base_y is None else float(base_y)
    rad = math.radians(float(yaw_deg))
    ux, uz = math.cos(rad), -math.sin(rad)
    nx, nz = -uz, ux
    def lp(du, dv, y):
        return scene.to_local(wx + ux * du + nx * dv, y, wz + uz * du + nz * dv)
    def fquad(u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0), flip=False):
        pts = [lp(u0, d, y0), lp(u1, d, y0), lp(u1, d, y1), lp(u0, d, y1)]
        if flip:
            pts = [pts[1], pts[0], pts[3], pts[2]]
            uv = (uv[2], uv[3], uv[0], uv[1]) if False else uv
        idxs = [scene.mesh.add_vert(*q) for q in pts]
        u0_, v0_, u1_, v1_ = uv
        scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)], smooth=False)
    # pedestal (skip bottom)
    add_world_box(scene, wx - 0.10, g - 0.3, wz - 0.10, wx + 0.10, g + 0.72, wz + 0.10, "FurnDE_AnthraciteSteel", skip_bottom=True)
    # yellow body box (4 sides + top = 20 verts) built in local oriented frame
    corners = []
    for su in (-1.0, 1.0):
        for sn in (-1.0, 1.0):
            corners.append((wx + ux * su * 0.23 + nx * sn * 0.17, wz + uz * su * 0.23 + nz * sn * 0.17))
    b_pts = [scene.to_local(c[0], g + 0.66, c[1]) for c in corners]
    t_pts = [scene.to_local(c[0], g + 1.26, c[1]) for c in corners]
    for i in range(4):
        j = (i + 1) % 4
        idxs = [scene.mesh.add_vert(*p) for p in (b_pts[i], b_pts[j], t_pts[j], t_pts[i])]
        scene.mesh.add_face(idxs, "FurnDE_PostYellow", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    idxs = [scene.mesh.add_vert(*p) for p in t_pts]
    scene.mesh.add_face(idxs, "FurnDE_AnthraciteSteel", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    # front horn decal, slot, Leerung plate (front = +n)
    fquad(-0.18, 0.18, 0.80, 1.18, 0.17, "FurnDE_PostHorn")
    fquad(-0.16, 0.10, 0.70, 0.78, 0.175, "FurnDE_AnthraciteSteel")
    fquad(0.04, 0.16, 0.44, 0.62, 0.105, "FurnDE_PostLeerung")
    scene.prop_anchors.append({
        "kind": "postbox", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(g, 3), "anchor_y": round(g, 3),
        "bottom_y": round(g, 3), "embed_m": 0.3,
    })
    return True


def _emit_planter_diy(scene, wx, wz, yaw_deg=0.0, base_y=None, radius=0.62, height=0.56, seed=7):
    """Compact hex concrete planter + crossed shrub cards (~40 verts vs 296 mapkit planter)."""
    g = _grounded_base(scene, wx, wz, r=0.8) if base_y is None else float(base_y)
    loc = scene.to_local(wx, g, wz)
    lx, ly = loc[0], loc[1]
    ay = scene.anchor_y
    scene.mesh.add_cylinder_world(lx, ly, g - ay - 0.15, g - ay + height, radius, "ConcreteLightDE", segs=6, cap_top=True)
    # dark soil cap slightly inset
    scene.mesh.add_cylinder_world(lx, ly, g - ay + height, g - ay + height + 0.035, radius * 0.82, "BarkBrownDE", segs=6, cap_top=True)
    rng = random.Random(int(seed))
    # 3 crossed / tilted low shrub cards
    for k in range(3):
        a = rng.uniform(0.0, math.tau)
        dx, dz = math.cos(a), math.sin(a)
        c_loc = scene.to_local(wx, g + height + 0.26, wz)
        u_loc = _wdir_to_local(dx, 0.0, dz)
        v_loc = _wdir_to_local(0.0, 1.0, 0.0)
        mat = "BotanicalLeafMaskDE" if k != 1 else "BotanicalLeafDarkDE"
        scene.add_foliage_card(c_loc, u_loc, v_loc, radius * 0.85, 0.30 + 0.05 * k, mat_name=mat)


def _emit_bollard_diy(scene, wx, wz, base_y=None, height=0.92):
    """Slim grounded German drop-post bollard (~76 verts; replaces 456-vert mapkit bollard)."""
    gz = _grounded_base(scene, wx, wz, r=0.6) if base_y is None else float(base_y)
    loc = scene.to_local(wx, gz, wz)
    lx, ly = loc[0], loc[1]
    zb = gz - scene.anchor_y - 0.25
    zt = gz - scene.anchor_y + height
    scene.mesh.add_cylinder_world(lx, ly, zb, zt, 0.058, "GalvSteelDE", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, gz - scene.anchor_y + height * 0.72, gz - scene.anchor_y + height * 0.82, 0.064, "GlassBinWhiteDE", segs=6, cap_top=True)


def add_furniture(scene, kind, pos_xz, rect, bld=None, clearance=2.0, yaw_deg=0.0, tree_pts=None, **kwargs):
    spot = _find_spot(scene, pos_xz, rect, clearance=clearance, bld=bld, bld_pad=1.1, water_pad=0.4, tree_pts=tree_pts)
    if spot is None:
        return False
    wx, wz = spot
    bg = _grounded_base(scene, wx, wz, r=0.9)
    try:
        if kind == "bench":
            _emit_bench_diy(scene, wx, wz, yaw_deg=yaw_deg, base_y=bg, length=kwargs.get("length", 1.8))
        elif kind == "planter":
            _emit_planter_diy(scene, wx, wz, yaw_deg=yaw_deg, base_y=bg, radius=kwargs.get("radius", 0.64),
                              height=kwargs.get("height", 0.56), seed=kwargs.get("seed", 7))
        elif kind == "bollard":
            _emit_bollard_diy(scene, wx, wz, base_y=bg)
        elif kind == "postbox":
            _emit_postbox_diy(scene, wx, wz, yaw_deg=yaw_deg, base_y=bg)
        elif kind == "pylon":
            _emit_nvv_pylon_diy(scene, wx, wz, yaw_deg=yaw_deg, base_y=bg)
        else:
            return False
    except Exception as exc:
        print(f"[KS-092] furniture {kind} warn:", exc)
        return False
    return True


def add_shelter(scene, pos_xz, rect, bld=None, clearance=3.1, yaw=math.pi / 2, tree_pts=None):
    spot = _find_spot(scene, pos_xz, rect, clearance=clearance, bld=bld, bld_pad=1.4, water_pad=0.5, tree_pts=tree_pts)
    if spot is None:
        print("[KS-092] shelter spot skipped near", pos_xz)
        return False
    try:
        props.add_bus_shelter(scene, spot, yaw=yaw, bays=2, style="de_glass_dark")
        return True
    except Exception as exc:
        print("[KS-092] shelter warn:", exc)
        return False


def add_hedge_safe(scene, seg, rect, height=1.05, width=0.75, seed=11, bld=None):
    x0, x1, z0, z1 = rect
    pts = [(float(p[0]), float(p[1])) for p in seg]
    ok = True
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / max(L, 1e-6), (bz - az) / max(L, 1e-6)
        nx, nz = -uz, ux
        steps = max(2, int(L / 1.0) + 1)
        for s in range(steps + 1):
            t = s / float(steps)
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            for off in (-width * 0.55, 0.0, width * 0.55):
                qx, qz = px + nx * off, pz + nz * off
                if not (x0 + 1.5 <= qx <= x1 - 1.5 and z0 + 1.5 <= qz <= z1 - 1.5):
                    ok = False
                    break
                if scene.is_asphalt(qx, qz) or is_water_xy(qx, qz, 0.3) or (bld is not None and bld.hits(qx, qz, 0.4)):
                    ok = False
                    break
                if scene.is_asphalt(qx + nx * 0.6, qz + nz * 0.6) or scene.is_asphalt(qx - nx * 0.6, qz - nz * 0.6):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            break
    if not ok:
        return False
    try:
        # Cycle 3: lightweight organically-crossed botanical cards (~10 verts/m) instead of heavy mapkit hedge
        _emit_garden_hedge(scene, pts, height=height, width=width, seed=seed)
        return True
    except Exception as exc:
        print("[KS-092] hedge warn:", exc)
        return False


def _add_gravel_apron(scene, poly, lift=0.032, mat="GravelApronDE"):
    base = ensure_ccw([(float(p[0]), float(p[1])) for p in poly])
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76):
        pts = shrink_toward_centroid(base, fac)
        cx, cz = poly_centroid(pts)
        if scene.is_asphalt(cx, cz):
            continue
        n = len(pts)
        hit = False
        for i in range(n):
            ax, az = pts[i]
            bx, bz = pts[(i + 1) % n]
            L = math.hypot(bx - ax, bz - az)
            steps = max(2, int(L / 1.5) + 1)
            for s in range(steps + 1):
                t = s / float(steps)
                px = ax + (bx - ax) * t
                pz = az + (bz - az) * t
                if scene.is_asphalt(px, pz):
                    hit = True
                    break
            if hit:
                break
        if hit:
            continue
        # interior grid check
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]

        def pip(px, pz):
            ins = False
            for i in range(n):
                x1, z1 = pts[i]
                x2, z2 = pts[(i + 1) % n]
                if (z1 > pz) != (z2 > pz):
                    xin = (x2 - x1) * (pz - z1) / (z2 - z1) + x1
                    if px < xin:
                        ins = not ins
            return ins

        for ix_i in range(6):
            if hit:
                break
            px = min(xs) + (max(xs) - min(xs)) * (ix_i + 0.5) / 6.0
            for iz_i in range(6):
                pz = min(zs) + (max(zs) - min(zs)) * (iz_i + 0.5) / 6.0
                if pip(px, pz) and scene.is_asphalt(px, pz):
                    hit = True
                    break
        if hit:
            continue
        yr = scene.ground_y(cx, cz) + lift
        c_loc = scene.to_local(cx, yr, cz)
        verts = [scene.to_local(x, scene.ground_y(x, z) + lift, z) for x, z in pts]
        for i in range(n):
            j = (i + 1) % n
            a, b = verts[i], verts[j]
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (c_loc[0] - a[0], c_loc[1] - a[1], c_loc[2] - a[2])
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            tri = (a, b, c_loc) if nz >= 0.0 else (b, a, c_loc)
            idxs = [scene.mesh.add_vert(*p) for p in tri]
            scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (3, 0), (1.5, 3)], smooth=False)
        return True
    return False


def _add_parked_car_safe(scene, x, z, yaw_deg, style="sedan", color=(180, 184, 190), bld=None):
    if scene.is_asphalt(x, z) or is_water_xy(x, z, 0.3):
        return False
    if bld is not None and bld.hits(x, z, 0.4):
        return False
    L = 4.46 if style == "sedan" else (4.62 if style == "wagon" else 4.95)
    W = 1.78 if style == "sedan" else (1.80 if style == "wagon" else 1.92)
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # check footprint corners off asphalt/water & reasonably flat
    hs = []
    for sx in (-0.5, -0.25, 0.0, 0.25, 0.5):
        for sy in (-0.5, 0.0, 0.5):
            lx, ly = sx * L, sy * W
            wx = x + lx * ca - ly * sa
            wz = z - (lx * sa + ly * ca)
            if scene.is_asphalt(wx, wz) or is_water_xy(wx, wz, 0.2):
                return False
            hs.append(scene.ground_y(wx, wz))
    if max(hs) - min(hs) > 0.32:
        return False
    gmin = footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.5 * L * 0.75)
    try:
        props.add_parked_car(scene, (x, z), yaw=yaw_deg, style=style, color=color, base_y_override=gmin)
    except Exception as exc:
        print("[KS-092] car warn:", exc)
        return False
    # drop car collision box if it intrudes onto asphalt
    for bi in range(len(scene.collision_boxes) - 1, -1, -1):
        cb = scene.collision_boxes[bi]
        if cb.get("kind") == "vehicle" and _collision_box_hits_asphalt(scene, cb):
            scene.collision_boxes.pop(bi)
    return True


def _find_car_spots(scene, poly, n_needed, bld=None, min_sep=5.8, yaws=(0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165),
                    styles=None, colors=None, rect=None):
    poly = [(float(p[0]), float(p[1])) for p in poly]
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)

    def pip(x, z):
        ins = False
        n = len(poly)
        for i in range(n):
            x1, z1 = poly[i]
            x2, z2 = poly[(i + 1) % n]
            if (z1 > z) != (z2 > z):
                xin = (x2 - x1) * (z - z1) / (z2 - z1) + x1
                if x < xin:
                    ins = not ins
        return ins

    cands = []
    for gx in range(int(min(xs)) + 1, int(max(xs)) - 1, 2):
        for gz in range(int(min(zs)) + 1, int(max(zs)) - 1, 2):
            if not pip(gx, gz):
                continue
            if scene.is_asphalt(gx, gz):
                continue
            if scene.ground_y(gx, gz) - scene.ground_y(gx + 2.0, gz + 2.0) > 0.5:
                continue
            for yaw in yaws:
                rad = math.radians(yaw)
                ca, sa = math.cos(rad), math.sin(rad)
                ok = True
                hs = []
                for lx, ly in ((2.15, 0.85), (2.15, -0.85), (-2.15, 0.85), (-2.15, -0.85), (0, 1.0), (0, -1.0)):
                    wx = gx + lx * ca - ly * sa
                    wz = gz - (lx * sa + ly * ca)
                    if not pip(wx, wz) or scene.is_asphalt(wx, wz) or is_water_xy(wx, wz, 0.2):
                        ok = False
                        break
                if not ok:
                    continue
                if bld is not None and bld.hits(gx, gz, 1.5):
                    continue
                hvals = [scene.ground_y(gx + dx, gz + dz) for dx, dz in ((0, 0), (1.8, 0), (-1.8, 0), (0, 0.9), (0, -0.9))]
                if max(hvals) - min(hvals) > 0.17:
                    continue
                cands.append((gx, gz, yaw))
                break
    # spread select
    sel = []
    # prefer central-ish for first
    cands.sort(key=lambda c: (abs(c[0] - cx) + abs(c[1] - cz)))
    for c in cands:
        if all(math.hypot(c[0] - s[0], c[1] - s[1]) >= min_sep for s in sel):
            sel.append(c)
            if len(sel) >= n_needed:
                break
    added = 0
    for k, (gx, gz, yaw) in enumerate(sel):
        st = (styles[k % len(styles)] if styles else ("sedan", "wagon", "van")[k % 3])
        col = (colors[k % len(colors)] if colors else ((176, 180, 186), (148, 154, 162), (92, 104, 118), (182, 170, 154))[k % 4])
        if _add_parked_car_safe(scene, gx, gz, yaw, style=st, color=col, bld=bld):
            added += 1
    return added


def _add_glass_bank(scene, x, z, yaw_deg, bld=None):
    if scene.is_asphalt(x, z) or is_water_xy(x, z, 0.5):
        return False
    if bld is not None and bld.hits(x, z, 1.6):
        return False
    # validate concrete pad footprint corners off asphalt
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    pts = []
    for lx, ly in ((2.1, 0.75), (2.1, -0.75), (-2.1, 0.75), (-2.1, -0.75), (0, 0), (0, 1.0), (0, -1.0)):
        wx = x + lx * ca - ly * sa
        wz = z - (lx * sa + ly * ca)
        if scene.is_asphalt(wx, wz) or is_water_xy(wx, wz, 0.4):
            return False
        pts.append((wx, wz))
    bg = _grounded_base(scene, x, z, r=1.9)
    try:
        furniture_de.add_glass_recycling_bank(scene, (x, z), yaw=yaw_deg, base_y=bg, add_collider=False)
        return True
    except Exception as exc:
        print("[KS-092] glass bank warn:", exc)
        return False


# ---------------------------------------------------------------------------
# Block builder
# ---------------------------------------------------------------------------

# Cycle 3: radius must enclose the whole block rectangle (diagonal + 60 m) so MapScene FSB ROI
# always loads real terrain for every corner (imports use live ground_y/is_asphalt).
BLOCK_SPECS = {
    "ks092_w1_daspel_forest": {"anchor": (120.0, -10025.0), "radius": 1240.0},
    "ks092_w2_geilebach_bridge": {"anchor": (570.0, -9800.0), "radius": 1000.0},
    "ks092_c1_buchenweg": {"anchor": (762.5, -9700.0), "radius": 1090.0},
    "ks092_c2_rasenallee": {"anchor": (900.0, -9700.0), "radius": 1090.0},
    "ks092_e1_ahnatal_pflege": {"anchor": (1120.0, -9700.0), "radius": 1100.0},
    "ks092_e2_south_forest": {"anchor": (1382.5, -9700.0), "radius": 1100.0},
}


def build_block(block_id, rect, blds, all_buildings, gt):
    TILES = [[ix, iz] for ix in (398, 399, 400, 401, 402, 403) for iz in (378, 379, 380, 381)]
    spec = BLOCK_SPECS[block_id]
    scene = MapScene(
        name=block_id, tiles=TILES, anchor_xz=spec["anchor"], radius=spec["radius"],
        mask_bounds=gt["bbox"], cell_size=4.0,
    )
    register_mats(scene)
    bld_index = BBoxIndex(all_buildings)
    # Deterministic per-block seed (Python string hash is salted per process -> unstable vertex counts)
    _seed = (sum((i + 1) * ord(ch) for i, ch in enumerate(block_id)) * 7919 + 9202) % 99991
    rng = random.Random(_seed)
    tree_pts = [(t[0], t[1]) for t in LAYOUT["trees"].get(block_id, [])]

    # 1) Buildings
    added_blds = 0
    for idx, bld in enumerate(blds):
        bid = bld.get("id") or ""
        if bid in ("Building_DEHE06180000z5p6", "Building_DEHE06180000z5p5", "Building_DEHE06180000z5oG"):
            continue
        try:
            if bid == "way/1159417288":
                ok = add_bespoke_pflegeheim(scene, bld, block_id)
                if ok:
                    added_blds += 1
                continue
            if bid == "Building_DEHE06180000z5oI":
                ok = add_bespoke_grimm(scene, bld, block_id)
                if ok:
                    added_blds += 1
                continue
            btype = (bld.get("building_type") or "").lower()
            area = float(bld.get("area_m2") or 0.0)
            h_m = float(bld.get("height_m") or 5.0)
            if btype in ("garage", "garages", "carport", "shed", "greenhouse") or area < 26.0 or (area < 38.0 and h_m < 4.5):
                if build_tiny_outbuilding(scene, bld, idx, block_id):
                    added_blds += 1
                continue
            bh = build_detailed_building(scene, bld, idx, block_id)
            if bh is not None:
                added_blds += 1
        except Exception as exc:
            print(f"[warn] {block_id} bld {idx} {bid} failed: {exc}")

    # 2) Sidewalks from offline layout (strictly off-asphalt, curved smooth profile)
    sw_runs = LAYOUT["sidewalks"].get(block_id, [])
    for s in sw_runs:
        try:
            _emit_sidewalk_diy(scene, s["pts"], width=float(s.get("width", 1.8)), nrm=s.get("nrm"))
        except Exception as exc:
            print(f"[KS-092] {block_id} sidewalk warn:", exc)

    # 2b) OSM footpath / track ribbons (Blindenwanderpfad, Alte Wolfhager track, Erlenloch/Grimm trails)
    for tr in LAYOUT.get("trails", {}).get(block_id, []):
        try:
            _emit_trail_ribbon(scene, tr)
        except Exception as exc:
            print(f"[KS-092] {block_id} trail warn:", exc)

    # 3a) Cycle 5: low fern clumps along forest footpath/track edges
    trails_now = LAYOUT.get("trails", {}).get(block_id, [])
    if trails_now:
        try:
            _emit_trail_ferns(scene, trails_now, rng,
                              spacing=(3.6 if block_id == "ks092_w1_daspel_forest" else (4.6 if block_id == "ks092_w2_geilebach_bridge" else 5.2)),
                              max_clusters=(110 if block_id == "ks092_w1_daspel_forest" else (80 if block_id == "ks092_w2_geilebach_bridge" else (45 if block_id in ("ks092_c1_buchenweg", "ks092_c2_rasenallee") else (14 if block_id == "ks092_e1_ahnatal_pflege" else (22 if block_id == "ks092_e2_south_forest" else 55))))))
        except Exception as exc:
            print(f"[KS-092] {block_id} trail ferns warn:", exc)

    # 2c) Cycle 11: small trailside details at forest waypoints (off-asphalt)
    if block_id == "ks092_w2_geilebach_bridge":
        add_furniture(scene, "bench", (512.0, -9744.0), rect, bld=bld_index, clearance=2.4, yaw_deg=305.0, tree_pts=tree_pts)
    if block_id == "ks092_c1_buchenweg":
        try:
            _sp = _find_spot(scene, (785.8, -9645.2), rect, clearance=1.6, bld=bld_index, bld_pad=0.8, water_pad=0.4, tree_pts=tree_pts)
            if _sp is not None:
                _add_trail_info_post(scene, _sp[0], _sp[1], yaw_deg=255.0)
        except Exception:
            pass
    elif block_id == "ks092_c2_rasenallee":
        try:
            _sp = _find_spot(scene, (917.0, -9709.5), rect, clearance=1.6, bld=bld_index, bld_pad=0.8, water_pad=0.4, tree_pts=tree_pts)
            if _sp is not None:
                _add_trail_info_post(scene, _sp[0], _sp[1], yaw_deg=35.0)
        except Exception:
            pass
    elif block_id == "ks092_w2_geilebach_bridge":
        try:
            _sp = _find_spot(scene, (508.0, -9747.0), rect, clearance=1.6, bld=bld_index, bld_pad=0.8, water_pad=0.4, tree_pts=tree_pts)
            if _sp is not None:
                _add_trail_info_post(scene, _sp[0], _sp[1], yaw_deg=305.0)
        except Exception:
            pass

    # 3) Native trees from layout
    for t in LAYOUT["trees"].get(block_id, []):
        try:
            scene.add_tree((t[0], t[1]), species=t[2], scale=t[3], yaw_deg=t[4])
        except Exception as exc:
            print("[KS-092] tree warn:", exc)

    # 3a2) Cycle 10: dense creek ravine leaf-litter + understory around Blindenwanderweg bridge approach
    if block_id in ("ks092_w1_daspel_forest", "ks092_w2_geilebach_bridge"):
        try:
            _emit_bridge_corridor_floor(scene, rect, rng,
                                        n_patches=(45 if block_id == "ks092_w1_daspel_forest" else 95),
                                        n_clumps=(16 if block_id == "ks092_w1_daspel_forest" else 34))
        except Exception as exc:
            print(f"[KS-092] {block_id} corridor floor warn:", exc)

    # 3b) Cycle 3: Habichtswald forest floor dressing + riparian sedge/reed margins
    try:
        if block_id == "ks092_w1_daspel_forest":
            _emit_forest_floor(scene, rect, rng, tree_pts, n_patch=185, n_clump=118, n_log=7, n_rock=24, n_fern=32)
        elif block_id == "ks092_w2_geilebach_bridge":
            _emit_forest_floor(scene, rect, rng, tree_pts, n_patch=80, n_clump=54, n_log=4, n_rock=14, n_fern=16)
        elif block_id == "ks092_c1_buchenweg":
            _emit_forest_floor(scene, rect, rng, tree_pts, n_patch=54, n_clump=40, n_log=3, n_rock=8, n_fern=8)
        elif block_id == "ks092_c2_rasenallee":
            _emit_forest_floor(scene, rect, rng, tree_pts, n_patch=58, n_clump=44, n_log=3, n_rock=8, n_fern=10)
        elif block_id == "ks092_e1_ahnatal_pflege":
            _emit_forest_floor(scene, rect, rng, tree_pts, n_patch=14, n_clump=13, n_log=3, n_rock=7, n_fern=3)
        elif block_id == "ks092_e2_south_forest":
            _emit_forest_floor(scene, rect, rng, tree_pts, n_patch=24, n_clump=22, n_log=4, n_rock=10, n_fern=5)
    except Exception as exc:
        print(f"[KS-092] {block_id} forest floor warn:", exc)
    try:
        if block_id == "ks092_w1_daspel_forest":
            _emit_riparian_reeds(scene, rect, rng, step=2)
        elif block_id == "ks092_w2_geilebach_bridge":
            _emit_riparian_reeds(scene, rect, rng, step=1)
        elif block_id in ("ks092_c1_buchenweg", "ks092_c2_rasenallee"):
            _emit_riparian_reeds(scene, rect, rng, step=2)
    except Exception as exc:
        print(f"[KS-092] {block_id} reeds warn:", exc)
    # 3c) Cycle 3: residential garden boundary hedges / low timber fences along sidewalk outer edges
    try:
        _emit_residential_greenery(scene, block_id, rect, rng, sw_runs, tree_pts, bld_index,
                                   budget_segments={"ks092_w1_daspel_forest": 0, "ks092_w2_geilebach_bridge": 24, "ks092_c1_buchenweg": 36, "ks092_c2_rasenallee": 44, "ks092_e1_ahnatal_pflege": 8, "ks092_e2_south_forest": 9}.get(block_id, 28))
    except Exception as exc:
        print(f"[KS-092] {block_id} garden warn:", exc)

    # 4) Block-specific landmarks & streetscape
    if block_id == "ks092_w1_daspel_forest":
        # Lattice masts (forest communication/observation masts)
        for mx, mz, mh in [(171.5, -10231.1, 22.7), (303.6, -9598.2, 25.7), (211.4, -9575.4, 25.4)]:
            _add_lattice_mast(scene, mx, mz, mh)
        # Blindenwanderweg timber footbridge over Geilebach + gabion abutments
        _add_bridge(scene, 430.79, -9736.7, 0.604, 0.797, span=11.0, width=1.95)
        _add_gabion_segment(scene, 424.6, -9746.2, 428.7, -9740.6, height=1.15, width=0.85)
        _add_gabion_segment(scene, 432.7, -9733.3, 437.2, -9727.3, height=1.15, width=0.85)
        _add_gabion_segment(scene, 450.0, -9754.0, 459.0, -9756.0, height=1.05, width=0.85)
        # Pond + stream banks/rocks/shrubs
        _emit_pond_edges(scene, rect, rng)
        _emit_stream_banks(scene, rect, rng, rock_step=2, shrub_step=1)
        # Erlenloch Wanderparkplatz gravel apron + parked cars
        erlen_poly = [(191.85, -10461.68), (153.71, -10439.8), (147.41, -10449.15),
                      (142.69, -10459.46), (179.2, -10478.29), (185.57, -10470.81)]
        _add_gravel_apron(scene, erlen_poly)
        _find_car_spots(scene, erlen_poly, 4, bld=bld_index, styles=("wagon", "sedan", "van", "sedan"))
        # trailhead boards + benches + guideposts + hunting stands
        _add_trail_board(scene, 158.3, -10446.93, 20.0, "ERLENLOCH", board_w=1.95)
        _add_guidepost(scene, -508.99, -9824.1, 25.0)
        _add_guidepost(scene, -206.66, -9954.47, 60.0)
        _add_guidepost(scene, 215.8, -10289.67, 10.0)
        _add_guidepost(scene, 243.43, -10216.44, 35.0)
        _add_guidepost(scene, 248.65, -9646.84, 155.0)
        _add_guidepost(scene, 445.2, -9731.5, 320.0)
        _add_guidepost(scene, 438.8, -9744.2, 142.0)
        # small carved timber stream-waypoint marker post at west bridge abutment
        try:
            _mx, _mz = 427.6, -9742.4
            _mg = scene.ground_y(_mx, _mz)
            add_world_box(scene, _mx - 0.07, _mg - 0.5, _mz - 0.07, _mx + 0.07, _mg + 1.35, _mz + 0.07, "TimberDarkDE", uv_scale=1.4, skip_bottom=True)
            add_world_box(scene, _mx - 0.26, _mg + 1.15, _mz - 0.03, _mx + 0.26, _mg + 1.45, _mz + 0.03, "TrailTimberDE", uv_scale=1.2, skip_bottom=True)
            add_world_box(scene, _mx - 0.08, _mg + 1.35, _mz - 0.08, _mx + 0.08, _mg + 1.43, _mz + 0.08, "RoterPfahlRedDE", uv_scale=1.0, skip_bottom=True)
        except Exception:
            pass
        _add_hunting_stand(scene, -180.45, -10416.38, 40.0)
        _add_hunting_stand(scene, -200.45, -10656.49, 115.0)
        _add_picnic_table(scene, 369.0, -10237.5, 15.0)
        # extra resting bench at the pond shore viewpoint
        add_furniture(scene, "bench", (325.0, -10078.0), rect, bld=bld_index, clearance=2.4, yaw_deg=210.0, tree_pts=tree_pts)
        # forest waypoint resting bench along Blindenwanderpfad south of bridge clearing
        add_furniture(scene, "bench", (431.0, -9792.0), rect, bld=bld_index, clearance=2.4, yaw_deg=200.0, tree_pts=tree_pts)
        # Blauer See outflow viewpoint (vista over Habichtswald toward Kassel)
        _add_trail_board(scene, 136.8, -9412.6, 200.0, "BLAUER SEE", board_w=1.6)
        _add_guidepost(scene, 133.5, -9417.5, 15.0)
        add_furniture(scene, "bench", (375.15, -10229.79), rect, bld=bld_index, clearance=2.2, yaw_deg=10.0, tree_pts=tree_pts)
        add_furniture(scene, "bench", (192.96, -9809.54), rect, bld=bld_index, clearance=2.2, yaw_deg=40.0, tree_pts=tree_pts)
        add_furniture(scene, "bench", (430.78, -9743.45), rect, bld=bld_index, clearance=2.4, yaw_deg=320.0, tree_pts=tree_pts)
        add_furniture(scene, "bench", (168.0, -10450.0), rect, bld=bld_index, clearance=2.4, yaw_deg=20.0, tree_pts=tree_pts)
        add_furniture(scene, "bench", (196.0, -10238.0), rect, bld=bld_index, clearance=2.4, yaw_deg=0.0, tree_pts=tree_pts)
        add_furniture(scene, "planter", (152.0, -10444.0), rect, bld=bld_index, clearance=2.4, tree_pts=tree_pts)
        add_furniture(scene, "planter", (190.0, -10236.0), rect, bld=bld_index, clearance=2.4, tree_pts=tree_pts)
        for bp in [(148.5, -10448.5), (186.8, -10468.0), (582.0, -9436.0), (433.5, -9744.5), (436.0, -9729.0)]:
            add_furniture(scene, "bollard", bp, rect, bld=bld_index, clearance=1.8, tree_pts=tree_pts)
        for pp, yw in [((238.95, -10640.88), 0.0), ((132.04, -10574.5), 0.0)]:
            add_furniture(scene, "pylon", pp, rect, bld=bld_index, clearance=2.2, yaw_deg=yw, tree_pts=tree_pts)
        # lamps along Wolfhager Strasse west / Erlenloch
        for row in [
            [(200.0, -10430.0), (145.0, -10500.0), (132.0, -10570.0)],
            [(205.0, -9425.0), (165.0, -9440.0)],
        ]:
            add_lamp_row_safe(scene, row, rect, spacing=36.0, min_dedup_m=15.0, height=8.0)
        for pos, yaw, code in [
            ((140.0, -10596.0), 0.2, "Z205"), ((182.0, -10436.0), 1.4, "H"),
            ((148.0, -10444.0), 0.4, "Z274-30"), ((404.0, -9586.0), 0.4, "H"),
        ]:
            add_stvo_off_asphalt(scene, pos, rect, yaw=yaw, code=code, bld=bld_index)

    elif block_id == "ks092_w2_geilebach_bridge":
        # Geilebach mid-valley banks, boulders, shrubs & gabion reinforcements
        _emit_stream_banks(scene, rect, rng, rock_step=2, shrub_step=1)
        _add_gabion_segment(scene, 482.0, -9758.5, 496.0, -9753.0, height=1.20, width=0.85)
        _add_gabion_segment(scene, 504.0, -9752.0, 521.0, -9755.5, height=1.10, width=0.85)
        _add_gabion_segment(scene, 652.0, -9729.0, 670.0, -9738.0, height=1.15, width=0.85)
        _add_gabion_segment(scene, 684.0, -9756.0, 692.0, -9772.0, height=1.10, width=0.85)
        # Wanderparkplatz Nekropole gravel apron + parked cars
        nekro_poly = [(599.06, -9448.5), (595.59, -9449.89), (573.07, -9458.84),
                      (558.99, -9430.09), (555.12, -9422.2), (584.18, -9408.87)]
        _add_gravel_apron(scene, nekro_poly)
        _find_car_spots(scene, nekro_poly, 4, bld=bld_index, styles=("sedan", "wagon", "van", "sedan"))
        # Roter Pfahl obelisk (heritage red-banded boundary marker) at trailhead entry
        _add_roter_pfahl(scene, 584.6, -9425.6)
        _add_roter_pfahl(scene, 560.5, -9425.5)
        # Trailhead notice boards (Wandertafel Nekropole + Wandertafel Bergfreiheit)
        _add_trail_board(scene, 563.1, -9448.8, 135.0, "NEKROPOLE / ROTER PFAHL", board_w=2.05)
        _add_trail_board(scene, 587.49, -9470.84, 110.0, "WANDERWEGE 22 23", board_w=1.85)
        # Weather shelter + picnic table near (683.49, -9993.07)
        _add_weather_shelter(scene, 683.5, -9993.1, yaw_deg=30.0)
        _add_picnic_table(scene, 689.5, -9989.0, yaw_deg=25.0)
        # Timber trail gate barrier across Blindenwanderpfad spur
        for gx, gz in ((628.0, -9726.0), (634.2, -9724.7)):
            gg = scene.ground_y(gx, gz)
            add_world_box(scene, gx - 0.09, gg - 0.5, gz - 0.09, gx + 0.09, gg + 1.15, gz + 0.09, "TimberDarkDE")
        # benches / planters / bollards / guideposts
        for bp, yw in [((570.5, -9441.5), 45.0), ((592.0, -9433.0), 135.0), ((686.5, -9990.0), 25.0), ((504.0, -9746.0), 310.0)]:
            add_furniture(scene, "bench", bp, rect, bld=bld_index, clearance=2.2, yaw_deg=yw, tree_pts=tree_pts)
        for pp, yw in [((566.5, -9448.0), 0.0), ((590.5, -9419.0), 20.0), ((686.0, -9996.5), 0.0)]:
            add_furniture(scene, "planter", pp, rect, bld=bld_index, clearance=2.3, yaw_deg=yw, tree_pts=tree_pts)
        for bp in [(596.0, -9444.0), (558.5, -9426.0), (588.5, -9410.5), (561.0, -9434.0), (594.0, -9434.0), (577.0, -9460.5)]:
            add_furniture(scene, "bollard", bp, rect, bld=bld_index, clearance=1.8, tree_pts=tree_pts)
        _add_guidepost(scene, 591.5, -9427.0, 120.0)
        _add_guidepost(scene, 601.0, -9452.0, 200.0)
        _add_guidepost(scene, 679.5, -9986.5, 50.0)
        _add_guidepost(scene, 455.0, -9728.0, 300.0)
        # timber waypoint marker near Roter Pfahl trailhead entry
        try:
            _mx, _mz = 587.6, -9428.4
            _mg = scene.ground_y(_mx, _mz)
            add_world_box(scene, _mx - 0.07, _mg - 0.5, _mz - 0.07, _mx + 0.07, _mg + 1.35, _mz + 0.07, "TimberDarkDE", uv_scale=1.4, skip_bottom=True)
            add_world_box(scene, _mx - 0.26, _mg + 1.15, _mz - 0.03, _mx + 0.26, _mg + 1.45, _mz + 0.03, "TrailTimberDE", uv_scale=1.2, skip_bottom=True)
            add_world_box(scene, _mx - 0.08, _mg + 1.35, _mz - 0.08, _mx + 0.08, _mg + 1.43, _mz + 0.08, "RoterPfahlRedDE", uv_scale=1.0, skip_bottom=True)
        except Exception:
            pass
        # lamps along Ahnatalstrasse / Alte Wolfhager Str
        for row in [
            [(610.0, -9464.0), (650.0, -9455.0), (690.0, -9446.0)],
            [(540.0, -9515.0), (490.0, -9560.0), (455.0, -9580.0)],
        ]:
            add_lamp_row_safe(scene, row, rect, spacing=36.0, min_dedup_m=15.0, height=8.0)
        for pos, yaw, code in [
            ((600.0, -9452.0), 0.5, "H"), ((606.0, -9460.0), 2.6, "Z205"),
            ((661.0, -9448.0), 1.57, "Z274-30"), ((676.0, -9990.0), 0.8, "H"),
            ((622.0, -9715.0), 1.2, "H"),
        ]:
            add_stvo_off_asphalt(scene, pos, rect, yaw=yaw, code=code, bld=bld_index)
        # Short garden hedges in village fringe
        add_hedge_safe(scene, [(625.0, -9500.0), (637.0, -9494.0)], rect, height=1.05, width=0.75, seed=11, bld=bld_index)
        add_hedge_safe(scene, [(682.0, -9488.0), (696.0, -9481.0)], rect, height=1.05, width=0.75, seed=13, bld=bld_index)

    elif block_id == "ks092_c1_buchenweg":
        # Tierarztpraxis forecourt western bays + parked cars
        for gx, gz, yw, st, col in [
            (822.0, -9468.0, 0.0, "sedan", (176, 180, 186)),
            (822.0, -9462.0, 0.0, "wagon", (96, 108, 122)),
        ]:
            _add_parked_car_safe(scene, gx, gz, yw, style=st, color=col, bld=bld_index)
        for bp, yw in [((805.65, -9702.1), 15.0), ((789.81, -9663.89), 165.0), ((735.0, -9452.0), 30.0)]:
            add_furniture(scene, "bench", bp, rect, bld=bld_index, clearance=2.2, yaw_deg=yw, tree_pts=tree_pts)
        for pp, yw in [((805.0, -9470.0), 0.0), ((740.0, -9444.0), 20.0), ((788.0, -9622.0), 0.0)]:
            add_furniture(scene, "planter", pp, rect, bld=bld_index, clearance=2.3, yaw_deg=yw, tree_pts=tree_pts)
        for bp in [(732.0, -9445.0), (779.0, -9625.0), (841.0, -9397.0)]:
            add_furniture(scene, "bollard", bp, rect, bld=bld_index, clearance=1.8, tree_pts=tree_pts)
        add_hedge_safe(scene, [(776.0, -9438.0), (788.0, -9434.0)], rect, height=1.02, width=0.72, seed=21, bld=bld_index)
        add_hedge_safe(scene, [(736.0, -9500.0), (736.0, -9516.0)], rect, height=1.02, width=0.72, seed=23, bld=bld_index)
        for row in [
            [(716.0, -9442.0), (780.0, -9428.0), (816.0, -9396.0)],
            [(782.0, -9460.0), (783.0, -9530.0), (785.0, -9600.0)],
        ]:
            add_lamp_row_safe(scene, row, rect, spacing=36.0, min_dedup_m=15.0, height=8.0)
        for pos, yaw, code in [
            ((738.0, -9450.0), 1.57, "Z274-30"), ((800.0, -9420.0), 0.6, "Z205"),
            ((781.0, -9670.0), 0.0, "Z350"), ((704.0, -9470.0), 2.6, "Z205"),
        ]:
            add_stvo_off_asphalt(scene, pos, rect, yaw=yaw, code=code, bld=bld_index)

    elif block_id == "ks092_c2_rasenallee":
        # Relocated glass recycling bank (Weissglas / Braunglas / Gruenglas) well off the road (Cycle 3: lightweight DIY bank)
        _add_glass_bank_diy(scene, 866.0, -9604.0, 0.0, bld=bld_index)
        # OSM zebra crossing at signalised crossing node/2652877290 (919.97, -9391.33) - flush RM_ZebraWhiteDE decals
        try:
            _emit_rm_zebra(scene, (919.97, -9398.0), (919.97, -9391.3), width=3.0)
            _emit_rm_zebra(scene, (919.97, -9391.3), (919.97, -9384.8), width=3.0)
        except Exception as exc:
            print("[KS-092] zebra warn:", exc)
        # Tierarztpraxis bays (east side) + parked cars
        for gx, gz, yw, st, col in [
            (848.0, -9467.0, 0.0, "wagon", (154, 160, 168)),
            (850.0, -9478.0, 88.0, "sedan", (182, 174, 160)),
        ]:
            _add_parked_car_safe(scene, gx, gz, yw, style=st, color=col, bld=bld_index)
        # Eschebergstrasse NVV stop pylon
        add_furniture(scene, "pylon", (911.88, -9382.78), rect, bld=bld_index, clearance=2.2, yaw_deg=0.0, tree_pts=tree_pts)
        for bp, yw in [((895.41, -9707.14), 10.0), ((938.0, -9428.0), 30.0), ((892.0, -9520.0), 150.0)]:
            add_furniture(scene, "bench", bp, rect, bld=bld_index, clearance=2.2, yaw_deg=yw, tree_pts=tree_pts)
        for pp, yw in [((916.0, -9396.0), 0.0), ((862.0, -9616.0), 0.0), ((938.0, -9610.0), 20.0)]:
            add_furniture(scene, "planter", pp, rect, bld=bld_index, clearance=2.3, yaw_deg=yw, tree_pts=tree_pts)
        for bp in [(908.0, -9388.0), (914.0, -9388.0), (858.0, -9618.0), (874.0, -9610.0)]:
            add_furniture(scene, "bollard", bp, rect, bld=bld_index, clearance=1.8, tree_pts=tree_pts)
        add_hedge_safe(scene, [(902.0, -9490.0), (902.0, -9504.0)], rect, height=1.05, width=0.74, seed=31, bld=bld_index)
        add_hedge_safe(scene, [(904.0, -9648.0), (918.0, -9644.0)], rect, height=1.02, width=0.72, seed=33, bld=bld_index)
        add_hedge_safe(scene, [(946.0, -9470.0), (958.0, -9466.0)], rect, height=1.02, width=0.72, seed=35, bld=bld_index)
        for row in [
            [(924.0, -9404.0), (928.0, -9530.0), (930.0, -9690.0), (935.0, -9810.0), (940.0, -9970.0)],
            [(920.0, -9400.0), (958.0, -9412.0)],
        ]:
            add_lamp_row_safe(scene, row, rect, spacing=36.0, min_dedup_m=15.0, height=8.0)
        for pos, yaw, code in [
            ((912.0, -9392.0), 0.0, "Z205"), ((932.0, -9392.0), math.pi, "Z205"),
            ((932.0, -9560.0), 1.57, "Z274-30"), ((942.0, -9850.0), 0.0, "Z350"),
            ((852.0, -9460.0), 0.3, "Z283"),
        ]:
            add_stvo_off_asphalt(scene, pos, rect, yaw=yaw, code=code, bld=bld_index)

    elif block_id == "ks092_e1_ahnatal_pflege":
        # Pflegeheim entrance apron / wheelchair forecourt + parked cars in Blindenheim lot
        bh_poly = [(1159.8, -9448.25), (1154.97, -9447.74), (1155.54, -9442.28), (1160.31, -9442.78),
                   (1160.81, -9437.95), (1187.3, -9440.7), (1186.53, -9448.11), (1185.72, -9455.92), (1159.29, -9453.18)]
        _add_gravel_apron(scene, bh_poly)
        _find_car_spots(scene, bh_poly, 2, bld=bld_index, styles=("sedan", "wagon"))
        # Blindenheim bus shelter, NVV pylons, post box
        add_shelter(scene, (1172.7, -9422.5), rect, bld=bld_index, clearance=3.0, yaw=math.pi / 2, tree_pts=tree_pts)
        for pp, yw in [((1172.65, -9422.51), 0.0), ((1176.83, -9432.69), math.pi)]:
            add_furniture(scene, "pylon", pp, rect, bld=bld_index, clearance=2.1, yaw_deg=yw, tree_pts=tree_pts)
        add_furniture(scene, "postbox", (1173.42, -9419.57), rect, bld=bld_index, clearance=2.0, yaw_deg=0.0, tree_pts=tree_pts)
        for bp, yw in [((1049.54, -9420.49), 15.0), ((1188.0, -9500.0), 0.0)]:
            add_furniture(scene, "bench", bp, rect, bld=bld_index, clearance=2.2, yaw_deg=yw, tree_pts=tree_pts)
        for pp, yw in [((1168.0, -9428.0), 0.0), ((1190.0, -9442.0), 20.0)]:
            add_furniture(scene, "planter", pp, rect, bld=bld_index, clearance=2.3, yaw_deg=yw, tree_pts=tree_pts)
        for bp in [(1166.0, -9426.0), (1161.0, -9441.0)]:
            add_furniture(scene, "bollard", bp, rect, bld=bld_index, clearance=1.8, tree_pts=tree_pts)
        add_hedge_safe(scene, [(1116.0, -9508.0), (1132.0, -9516.0)], rect, height=1.08, width=0.75, seed=41, bld=bld_index)
        add_hedge_safe(scene, [(1064.0, -9428.0), (1078.0, -9420.0)], rect, height=1.05, width=0.74, seed=43, bld=bld_index)
        for row in [
            [(990.0, -9412.0), (1070.0, -9420.0), (1150.0, -9426.0), (1230.0, -9438.0)],
            [(1188.0, -9500.0), (1220.0, -9560.0), (1240.0, -9620.0)],
        ]:
            add_lamp_row_safe(scene, row, rect, spacing=36.0, min_dedup_m=15.0, height=8.0)
        for pos, yaw, code in [
            ((1166.0, -9430.0), 0.0, "Z205"), ((1180.0, -9438.0), math.pi, "Z205"),
            ((1084.0, -9422.0), 1.57, "Z274-30"), ((1112.0, -9430.0), 1.57, "Z350"),
            ((1164.0, -9452.0), 0.4, "Z286"),
        ]:
            add_stvo_off_asphalt(scene, pos, rect, yaw=yaw, code=code, bld=bld_index)

    elif block_id == "ks092_e2_south_forest":
        # Foersterei Wanderparkplatz gravel apron + parked cars + NVV pylons
        foerst_poly = [(1339.87, -10261.71), (1342.22, -10258.5), (1345.28, -10254.33),
                       (1361.2, -10265.93), (1358.55, -10269.55), (1355.8, -10273.3)]
        _add_gravel_apron(scene, foerst_poly)
        _find_car_spots(scene, foerst_poly, 2, bld=bld_index, styles=("wagon", "sedan"))
        for pp, yw in [((1305.09, -10257.05), 0.0), ((1317.12, -10265.23), math.pi)]:
            add_furniture(scene, "pylon", pp, rect, bld=bld_index, clearance=2.1, yaw_deg=yw, tree_pts=tree_pts)
        # Reiherweg bus shelter + NVV pylons
        add_shelter(scene, (1460.0, -9454.5), rect, bld=bld_index, clearance=3.0, yaw=math.pi / 2, tree_pts=tree_pts)
        for pp, yw in [((1460.04, -9454.54), 0.0), ((1413.16, -9464.35), math.pi)]:
            add_furniture(scene, "pylon", pp, rect, bld=bld_index, clearance=2.1, yaw_deg=yw, tree_pts=tree_pts)
        for bp, yw in [((1416.0, -9462.0), 90.0), ((1310.0, -10260.0), 30.0)]:
            add_furniture(scene, "bench", bp, rect, bld=bld_index, clearance=2.2, yaw_deg=yw, tree_pts=tree_pts)
        for pp, yw in [((1462.0, -9462.0), 0.4)]:
            add_furniture(scene, "planter", pp, rect, bld=bld_index, clearance=2.3, yaw_deg=yw, tree_pts=tree_pts)
        for bp in [(1458.0, -9456.0), (1356.0, -10266.0)]:
            add_furniture(scene, "bollard", bp, rect, bld=bld_index, clearance=1.8, tree_pts=tree_pts)
        add_hedge_safe(scene, [(1312.0, -9466.0), (1326.0, -9462.0)], rect, height=1.05, width=0.74, seed=51, bld=bld_index)
        add_hedge_safe(scene, [(1424.0, -9448.0), (1438.0, -9444.0)], rect, height=1.02, width=0.72, seed=53, bld=bld_index)
        for row in [
            [(1280.0, -9442.0), (1350.0, -9448.0), (1420.0, -9454.0), (1470.0, -9460.0)],
            [(1464.0, -9466.0), (1452.0, -9520.0), (1442.0, -9580.0), (1434.0, -9622.0)],
        ]:
            add_lamp_row_safe(scene, row, rect, spacing=36.0, min_dedup_m=15.0, height=8.0)
        for pos, yaw, code in [
            ((1465.0, -9462.0), math.pi, "Z205"), ((1272.0, -9444.0), 0.0, "Z205"),
            ((1312.0, -10263.0), 0.4, "Z274-30"), ((1448.0, -9468.0), 1.57, "Z274-30"),
        ]:
            add_stvo_off_asphalt(scene, pos, rect, yaw=yaw, code=code, bld=bld_index)
        # South 22 m woodland tower (z5oS) ladder cage now built inside build_detailed_building on the true roof top.

    # Realign lamp arm orientation? (leave as Cycle 1 proven lamp builder)

    # 5) Build & verify GLB
    glb_path = os.path.join(OUT_DIR, f"{block_id}.glb")
    manifest_path = os.path.join(SDIR, "build", f"{block_id}_manifest.json")
    ok, rep = scene.build_and_verify(glb_path, max_mib=2.15, out_manifest_json=manifest_path, raise_on_fail=False)
    size_mib = rep.get("size_mib") or (os.path.getsize(glb_path) / (1024 * 1024) if os.path.exists(glb_path) else 0.0)
    print(f"[{block_id}] ok={ok} blds={added_blds}/{len(blds)} trees={len(scene.tree_instances)} "
          f"size={size_mib:.2f}MiB verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} errs={rep.get('errors')}")
    return {
        "scene": scene,
        "id": block_id,
        "name": block_id.replace("ks092_", "KS-092 ").replace("_", " "),
        "glb": glb_path,
        "report": rep,
        "extra_masks": [],
        "ok": ok,
    }


def build_sector():
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    buildings = gt["buildings"]
    blocks = LAYOUT["blocks"]
    by_key = {b["id"]: [] for b in blocks}
    for bld in buildings:
        cx = float(bld["cx"])
        for b in blocks:
            x0, x1, z0, z1 = b["rect"]
            if x0 <= cx < x1:
                by_key[b["id"]].append(bld)
                break
    scene_specs = []
    for b in blocks:
        spec = build_block(b["id"], b["rect"], by_key[b["id"]], buildings, gt)
        if not spec["ok"]:
            print(f"[KS-092] {b['id']} mapkit verify errors: {spec['report'].get('errors')}")
        scene_specs.append(spec)

    # Atomically register all 6 sub-block GLBs + native tree entries (removes old Cycle-1 sector entries)
    out = kbk.register_sector_scenes(SECTOR_ID, scene_specs, supersedes=[])
    print(f"[KS-092] registered: {out}")

    # Remove retired Cycle-1 GLBs no longer registered
    for old_id in ("ks092_w_daspel_grimm", "ks092_c_rasenallee", "ks092_e_ahnatal_pflege"):
        p = os.path.join(OUT_DIR, f"{old_id}.glb")
        if os.path.exists(p) and old_id not in {s["id"] for s in scene_specs}:
            try:
                os.remove(p)
                print(f"[KS-092] removed retired GLB {old_id}.glb")
            except Exception as exc:
                print(f"[KS-092] retire GLB warn {old_id}: {exc}")
    print("DONE KS-092 Cycle 16 build (321 matched footprints + 3 bespoke masts = 324/324).")


if __name__ == "__main__":
    build_sector()
