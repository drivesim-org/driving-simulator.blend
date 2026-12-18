#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz27_30.py -- High-precision 1:1 Microzone MZ-27 & MZ-30 East Gateway &
Roundabout Approach (wx in [1060, 1250], wz in [-505, -310], anchor 1156.0, -412.0).

Builds the eastern entrance into Baunatal approaching the Hotel Scirocco
roundabout along Heinrich-Nordhoff-Str. / Birkenallee / Lohweg:
  - 19 detailed Hessian residential & commercial buildings (THA7WindowAtlasDE
    recessed windows, pitched clay/slate roofs, chimneys, compact gutters,
    recessed entry doors with stone portals & canopies, recessed steel
    sectional garage doors GarageDoorSteelDE, SpandrelPanelDE glazing,
    thin balconies with galvanized picket / concrete parapet railings,
    PIL shopfronts: APOTHEKE AM SIROCCO, BAECKEREI NORDHOFF, NIMET MARKT,
    PRAXIS AM LOHWEG).
  - 2 crisp single light-grey BordsteinGranitDE kerb runs flush to the live
    GM_ASPHALT edge on the grass-verge street sections (K1, K4); native .fsb
    GM_SIDEWALK kerbs/sidewalks on K7/K8/K10 stay untouched (zero double curbs).
  - Flush cobbled entry walkways and full-length street-connected garage
    driveways (<= +0.022 m over FSB, clipped off live GM_ASPHALT).
  - Low sandstone garden walls with light-grey granite coping (buried skirt).
  - Dense organic alphaMode=MASK botanical hedges (strictly leaf cards, zero
    solid block cores).
  - Detailed warm Hessian corner facade overlay hiding the blank Z4 b118 wall.
  - 11 grounded German streetlamps (deduped >= 10 m) and 6 StVO signs.
  - 12 native mz27_30_tree_* manifest tree instances (0 baked 3D trees in GLB).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_27_30_east_gateway/build_mz27_30.py

Strictly ASCII / English identifiers and output (zero Cyrillic).
"""

import json
import math
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz

TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
ANCHOR_XZ = (1156.0, -412.0)
RADIUS = 230.0
BBOX = (1060.0, 1250.0, -505.0, -310.0)
FACE_IDX = {"S": 0, "E": 1, "N": 2, "W": 3}

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz27_30_east_gateway.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz27_30_manifest.json")

MZ27_30_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
    "garage_driveways": [],
    "curbs": [],
    "walls": [],
    "hedges": [],
    "lamps": [],
    "signs": [],
    "trees": [],
}


# ==============================================================================
# 1. Crisp Single Light-Grey Granite Kerb (flush at live GM_ASPHALT edge)
# ==============================================================================

def _build_exact_asph_index(ts, cs=2.0):
    """Exact live GM_ASPHALT (mat == 0) triangle index matching register_mz27_30.py."""
    asph_tris = []
    asph_grid = {}
    for i, m in enumerate(ts.tri_mats):
        if m != 0:
            continue
        tri = np.asarray(ts.tris[i], dtype=np.float64)
        tid = len(asph_tris)
        asph_tris.append(tri)
        cx0 = int(math.floor(float(tri[:, 0].min()) / cs))
        cx1 = int(math.floor(float(tri[:, 0].max()) / cs))
        cz0 = int(math.floor(float(tri[:, 2].min()) / cs))
        cz1 = int(math.floor(float(tri[:, 2].max()) / cs))
        for cx in range(cx0, cx1 + 1):
            for cz in range(cz0, cz1 + 1):
                asph_grid.setdefault((cx, cz), []).append(tid)

    def on_asph(wx, wz):
        cx = int(math.floor(wx / cs))
        cz = int(math.floor(wz / cs))
        for tid in asph_grid.get((cx, cz), ()):
            tri = asph_tris[tid]
            x0, z0 = tri[0, 0], tri[0, 2]
            x1, z1 = tri[1, 0], tri[1, 2]
            x2, z2 = tri[2, 0], tri[2, 2]
            den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
            if abs(den) < 1e-8:
                continue
            w0 = ((z1 - z2) * (wx - x2) + (x2 - x1) * (wz - z2)) / den
            w1 = ((z2 - z0) * (wx - x2) + (x0 - x2) * (wz - z2)) / den
            w2 = 1.0 - w0 - w1
            if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                return True
        return False

    def asph_y(wx, wz):
        cx = int(math.floor(wx / cs))
        cz = int(math.floor(wz / cs))
        ys = []
        for tid in asph_grid.get((cx, cz), ()):
            y = ts._bary_tri_y(ts.tris[tid], wx, wz)
            if y is not None:
                ys.append(float(y))
        if ys:
            return max(ys)
        return None

    return on_asph, asph_y


def _emit_world_poly(scene, pts_w, mat_name, out_hint=None, uvs=None, smooth=False):
    """Emit a world-space 3/4-gon with optional outward normal hint and UVs."""
    lpts = [scene.to_local(*p) for p in pts_w]
    n = len(lpts)
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    flip = False
    if out_hint is not None:
        lh = (out_hint[0], -out_hint[2], out_hint[1])
        if fn[0] * lh[0] + fn[1] * lh[1] + fn[2] * lh[2] < 0.0:
            flip = True
    if uvs is None:
        if n == 3:
            uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
        else:
            uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if flip:
        lpts = [lpts[0]] + list(reversed(lpts[1:]))
        uvs = [uvs[0]] + list(reversed(uvs[1:]))
    idxs = [scene.mesh.add_vert(*p) for p in lpts]
    scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=smooth)


def add_single_granite_kerb(scene, pts_xz, side=+1, curb_w=0.16, curb_h=0.125, name="kerb"):
    """Single crisp light-grey BordsteinGranitDE kerb flush at the live asphalt edge.

    NO extra outward footpath slab, NO brown stone, NO deep dark skirt. The kerb
    top sits exactly curb_h above the local GM_ASPHALT edge elevation (linear
    anti-wave fit, curvature ~0). Only for street edges with native GM_VERGE
    (green slope) and no native GM_SIDEWALK.
    """
    ts = scene.fsb
    on_asph, asph_y = _build_exact_asph_index(ts)
    pts_raw = [np.array([float(p[0]), float(p[1])], dtype=np.float64) for p in pts_xz]
    n = len(pts_raw)
    assert n >= 2, f"Kerb {name} needs >= 2 points"
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    inner = []
    norms = []
    y_road_raw = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx = pts_raw[i1][0] - pts_raw[i0][0]
        dz = pts_raw[i1][1] - pts_raw[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        # left normal (-tz, tx) * sgn = outward away from road
        ox, oz = -tz * sgn, tx * sgn
        p = pts_raw[i].copy()
        # Guarantee the inner edge lies strictly off GM_ASPHALT (tiny outward shift)
        for _ in range(30):
            if not on_asph(float(p[0]), float(p[1])) and not on_asph(float(p[0] + ox * 0.02), float(p[1] + oz * 0.02)):
                break
            p[0] += ox * 0.01
            p[1] += oz * 0.01
        inner.append(p)
        norms.append((ox, oz, tx, tz))
        # Find exact local asphalt edge elevation by stepping inward from the kerb inner edge
        yr = None
        for k in range(1, 60):
            dd = 0.02 * k
            px = float(p[0]) - ox * dd
            pz = float(p[1]) - oz * dd
            if on_asph(px, pz):
                yv = asph_y(px - ox * 0.03, pz - oz * 0.03)
                if yv is None:
                    yv = asph_y(px, pz)
                if yv is not None:
                    yr = yv
                    break
        if yr is None:
            yr = float(sample_road_or_ground_y_safe(ts, float(p[0]) - ox * 0.35, float(p[1]) - oz * 0.35))
        y_road_raw.append(yr)

    inner_np = np.array(inner)
    s = np.zeros(n)
    for i in range(1, n):
        s[i] = s[i - 1] + float(np.linalg.norm(inner_np[i] - inner_np[i - 1]))
    y_road_raw_np = np.array(y_road_raw)
    # Linear anti-wave fit (zero curvature; genuine road edge is planar here)
    b, a = np.polyfit(s, y_road_raw_np, 1)
    y_road_sm = a + b * s
    resid = float(np.max(np.abs(y_road_sm - y_road_raw_np)))
    assert resid < 0.035, f"Kerb {name} road-edge residual {resid:.3f} m too large"
    y_top = y_road_sm + curb_h

    # Compare kerb top against underlying native FSB surface
    raw_fsb = []
    for i in range(n):
        ox, oz, tx, tz = norms[i]
        p = inner[i]
        vals = []
        for dd in (0.0, 0.08, curb_w):
            for st in (-0.15, 0.0, 0.15):
                px = float(p[0]) + ox * dd + tx * st
                pz = float(p[1]) + oz * dd + tz * st
                vals.append(float(ts.surface_y(px, pz, mode="max_ground")))
        raw_fsb.append(max(vals))
    raw_fsb = np.array(raw_fsb)
    min_gap = float(np.min(y_top - raw_fsb))
    assert min_gap >= 0.030, f"Kerb {name} top below fsb_kerb +0.03: {min_gap:.3f}"
    max_step_1m = float(np.max(np.abs(np.diff(y_top))))
    max_curv_1m = 0.0
    assert max_step_1m <= 0.04, f"Kerb {name} wavy step {max_step_1m:.3f}"

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": 0.0,
        "max_curv_allowed": 0.015,
        "pts_xz": inner_np,
        "y_road": y_road_sm,
        "y_top": y_top,
    })
    MZ27_30_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": 0.0,
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "curb_above_road_m_min": round(float(np.min(y_top - y_road_sm)), 3),
        "curb_above_road_m_max": round(float(np.max(y_top - y_road_sm)), 3),
        "road_edge_residual_m": round(resid, 4),
    })
    MZ27_30_TELEMETRY["curbs"].append({
        "name": name, "style": "BordsteinGranitDE", "width_m": curb_w, "height_m": curb_h,
        "points": n, "footpath": False,
    })

    uv_m = 1.0  # BordsteinGranitDE 1.0 m tile along U (vertical stone joints every 1 m)

    def emit_strip(a_pts, b_pts, mat_name, face_hint, v_from_y=True):
        for i in range(n - 1):
            a0w, a1w = a_pts[i], a_pts[i + 1]
            b0w, b1w = b_pts[i], b_pts[i + 1]
            e1w = (a1w[0] - a0w[0], a1w[1] - a0w[1], a1w[2] - a0w[2])
            e2w = (b0w[0] - a0w[0], b0w[1] - a0w[1], b0w[2] - a0w[2])
            # world normal hint: cross product in XZ plane needs local coords, use generic emitter
            if v_from_y:
                u0v, u1v = s[i] / uv_m, s[i + 1] / uv_m
                va0, va1 = a0w[1] / uv_m, a1w[1] / uv_m
                vb0, vb1 = b0w[1] / uv_m, b1w[1] / uv_m
                uvs = [(u0v, va0), (u1v, va1), (u1v, vb1), (u0v, vb0)]
            else:
                u0v, u1v = s[i] / uv_m, s[i + 1] / uv_m
                v0, v1 = 0.0, curb_w / uv_m
                uvs = [(u0v, v0), (u1v, v0), (u1v, v1), (u0v, v1)]
            _emit_world_poly(scene, [a0w, a1w, b1w, b0w], mat_name, out_hint=face_hint, uvs=uvs, smooth=False)

    # Build kerb geometry (16 cm wide single light-grey granite block)
    top_in, top_out, in_bot, out_bot = [], [], [], []
    # natural face normals per station
    for i in range(n):
        ox, oz, tx, tz = norms[i]
        p = inner[i]
        yt = float(y_top[i])
        g_in = float(sample_ground_y(ts, float(p[0]), float(p[1])))
        g_out = float(sample_ground_y(ts, float(p[0] + ox * curb_w), float(p[1] + oz * curb_w)))
        yb_in = min(g_in - 0.08, yt - curb_h - 0.05)
        yb_out = min(g_out - 0.08, yt - curb_h - 0.05)
        top_in.append((float(p[0]), yt, float(p[1])))
        top_out.append((float(p[0] + ox * curb_w), yt, float(p[1] + oz * curb_w)))
        in_bot.append((float(p[0]), yb_in, float(p[1])))
        out_bot.append((float(p[0] + ox * curb_w), yb_out, float(p[1] + oz * curb_w)))

    for i in range(n - 1):
        ox, oz, tx, tz = norms[i]
        # top face (upward)
        _emit_world_poly(
            scene, [top_in[i], top_in[i + 1], top_out[i + 1], top_out[i]],
            "BordsteinGranitDE", out_hint=(0.0, 1.0, 0.0),
            uvs=[(s[i] / uv_m, 0.0), (s[i + 1] / uv_m, 0.0),
                 (s[i + 1] / uv_m, curb_w / uv_m), (s[i] / uv_m, curb_w / uv_m)],
            smooth=False,
        )
        # road-facing inner riser
        _emit_world_poly(
            scene, [in_bot[i], in_bot[i + 1], top_in[i + 1], top_in[i]],
            "BordsteinGranitDE", out_hint=(-ox, 0.0, -oz),
            uvs=[(s[i] / uv_m, in_bot[i][1] / uv_m), (s[i + 1] / uv_m, in_bot[i + 1][1] / uv_m),
                 (s[i + 1] / uv_m, top_in[i + 1][1] / uv_m), (s[i] / uv_m, top_in[i][1] / uv_m)],
            smooth=False,
        )
        # outer riser (toward verge)
        _emit_world_poly(
            scene, [out_bot[i], out_bot[i + 1], top_out[i + 1], top_out[i]],
            "BordsteinGranitDE", out_hint=(ox, 0.0, oz),
            uvs=[(s[i] / uv_m, out_bot[i][1] / uv_m), (s[i + 1] / uv_m, out_bot[i + 1][1] / uv_m),
                 (s[i + 1] / uv_m, top_out[i + 1][1] / uv_m), (s[i] / uv_m, top_out[i][1] / uv_m)],
            smooth=False,
        )
    # two end caps
    for ei, tdir in ((0, -1.0), (n - 1, 1.0)):
        ox, oz, tx, tz = norms[ei]
        cap_hint = (-tx * tdir, 0.0, -tz * tdir)
        _emit_world_poly(
            scene, [in_bot[ei], out_bot[ei], top_out[ei], top_in[ei]],
            "BordsteinGranitDE", out_hint=cap_hint,
            uvs=[(0.0, 0.0), (curb_w / uv_m, 0.0), (curb_w / uv_m, (top_out[ei][1] - out_bot[ei][1]) / uv_m),
                 (0.0, (top_in[ei][1] - in_bot[ei][1]) / uv_m)],
            smooth=False,
        )
    print(f"  [mz27_30] kerb {name}: n={n} resid={resid:.4f} step={max_step_1m:.4f} gap={min_gap:.3f} top={np.min(y_top):.2f}..{np.max(y_top):.2f}")
    return {"pts_xz": inner_np, "y_top": y_top, "y_road": y_road_sm}


# ==============================================================================
# 2. Low Sandstone Garden Retaining Wall (buried skirt, collider)
# ==============================================================================

def add_retaining_wall(scene, pts_xz, thickness=0.34, top_offset=0.22, min_height=0.70,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall"):
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        gmin = 1e9
        gmax = -1e9
        for k in range(7):
            t = k / 6.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g)
                gmax = max(gmax, g)
        y_base = gmin - 0.35
        y_top = max(gmax + top_offset, gmin + min_height)
        wall_h = y_top - y_base
        yaw_deg = math.degrees(math.atan2(dx, dz))
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

        corners = [
            (x0 + nx * hw, z0 + nz * hw),
            (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw),
            (x0 - nx * hw, z0 - nz * hw),
        ]
        if any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            print(f"  [mz27_30] skip wall {name}_{i:02d} (asphalt guard)")
            continue

        b_pts = [(cx, y_base, cz) for cx, cz in corners]
        t_pts = [(cx, y_top, cz) for cx, cz in corners]
        lb = [scene.to_local(*p) for p in b_pts]
        lt = [scene.to_local(*p) for p in t_pts]

        def emit_side(a0, b0, a1, b1, out2, mat_name):
            e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            pl = (a0, b0, b1, a1) if (fnx * out2[0] + fny * out2[1] >= 0.0) else (a0, a1, b1, b0)
            u_len = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
            v_len = max(0.2, wall_h / scene.mesh.uv_meters)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        lnx, lny = nx, -nz
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny), mat)
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny), mat)
        ltx, lty = -dx, dz
        emit_side(lb[0], lb[3], lt[0], lt[3], (-ltx, -lty), mat)
        emit_side(lb[1], lb[2], lt[1], lt[2], (ltx, lty), mat)

        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        u_uv = L / scene.mesh.uv_meters
        v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)

        rad = math.radians(yaw_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        ok_box = True
        for su in (-0.45, 0.0, 0.45):
            for sv in (-0.45, 0.0, 0.45):
                sx = mid_x + su * L * ca - sv * thickness * sa
                sz = mid_z + su * L * sa + sv * thickness * ca
                if is_asphalt(scene.fsb, sx, sz):
                    ok_box = False
                    break
            if not ok_box:
                break
        if ok_box:
            scene.register_collision_box(
                f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
                yaw_deg, gmin, wall_h,
            )
            MZ27_30_TELEMETRY["walls"].append({"name": f"{name}_{i:02d}", "len": round(L, 2)})


# ==============================================================================
# 3. Flush Cobble Walkway / Driveway / Parking Apron (<= +0.022 m above FSB)
# ==============================================================================

def add_oriented_apron(scene, p0_xz, p1_xz, width=1.35, mat="cobble_cool_de", name="walkway", step=1.5):
    """Oriented rectangular flush cobble apron from p0 to p1 with width `width`."""
    x0, z0 = float(p0_xz[0]), float(p0_xz[1])
    x1, z1 = float(p1_xz[0]), float(p1_xz[1])
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.3:
        return
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    nx, nz = -uz, ux
    hw = 0.5 * width
    nu = max(2, int(math.ceil(L / step)))
    nv = max(1, int(math.ceil(width / step)))
    grid = []
    for i in range(nu + 1):
        t = i / nu
        row = []
        for j in range(nv + 1):
            s = -hw + width * j / nv
            wx = x0 + (x1 - x0) * t + nx * s
            wz = z0 + (z1 - z0) * t + nz * s
            gy = sample_road_or_ground_y_safe(scene.fsb, wx, wz)
            row.append((wx, gy + 0.022, wz))
        grid.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nu):
        for j in range(nv):
            p00, p10 = grid[i][j], grid[i + 1][j]
            p11, p01 = grid[i + 1][j + 1], grid[i][j + 1]
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [
                (p00[0] * inv_uv, p00[2] * inv_uv),
                (p10[0] * inv_uv, p10[2] * inv_uv),
                (p11[0] * inv_uv, p11[2] * inv_uv),
                (p01[0] * inv_uv, p01[2] * inv_uv),
            ]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    for row in grid:
        for p in row:
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    xs = [p[0] for row in grid for p in row]
    zs = [p[2] for row in grid for p in row]
    scene.parking_surfaces.append({
        "uaabb": [min(xs), max(xs), min(zs), max(zs)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    MZ27_30_TELEMETRY["parking_aprons"].append({
        "name": name,
        "rect": [round(min(xs), 2), round(max(xs), 2), round(min(zs), 2), round(max(zs), 2)],
        "max_above_fsb_m": round(max_above, 4),
    })


def add_driveway_apron(scene, house_name, cx, cz, L, W, face, u_center, width=2.70,
                       mat="cobble_cool_de", on_asph=None, name="driveway"):
    """Flush cobble garage driveway from the wall threshold all the way to the live asphalt edge.

    Grid columns are clipped per lateral column to stop 0.22 m before live GM_ASPHALT
    (slant-following end), every vertex is strictly off asphalt and +0.022 m over FSB.
    """
    if on_asph is None:
        on_asph, _ = _build_exact_asph_index(scene.fsb)
    hl, hw = 0.5 * L, 0.5 * W
    fp = [(cx - hl, cz + hw), (cx + hl, cz + hw), (cx + hl, cz - hw), (cx - hl, cz - hw)]
    idx = FACE_IDX[face]
    p0, p1 = fp[idx], fp[(idx + 1) % 4]
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    Lh = math.hypot(dx, dz)
    ux, uz = dx / Lh, dz / Lh
    nx, nz = -uz, ux
    u_c = float(u_center)
    d0 = 0.06
    nv = 4
    stops = []
    first_asph = []
    for j in range(nv + 1):
        s_j = -0.5 * width + width * j / float(nv)
        fx = p0[0] + ux * (u_c + s_j)
        fz = p0[1] + uz * (u_c + s_j)
        fa = None
        for k in range(1, 400):
            dd = 0.04 * k
            if on_asph(fx + nx * dd, fz + nz * dd):
                fa = dd
                break
        assert fa is not None, f"Driveway {name}: no asphalt within 16 m along column {j}"
        stop = max(d0 + 0.55, fa - 0.22)
        # Guarantee final vertex strictly off asphalt (with 2 cm outward guard)
        while stop > d0 + 0.4 and on_asph(fx + nx * stop, fz + nz * stop):
            stop -= 0.04
        if on_asph(fx + nx * stop, fz + nz * stop):
            stop = max(d0 + 0.35, stop - 0.12)
        assert not on_asph(fx + nx * stop, fz + nz * stop), f"Driveway {name}: clipped vertex still on asphalt col {j}"
        stops.append(stop)
        first_asph.append(fa)
    d_max_avg = float(np.mean(stops))
    nu = max(3, int(math.ceil(d_max_avg / 0.85)))
    grid = []
    for i in range(nu + 1):
        t = i / float(nu)
        row = []
        for j in range(nv + 1):
            s_j = -0.5 * width + width * j / float(nv)
            dd = d0 + t * (stops[j] - d0)
            wx = p0[0] + ux * (u_c + s_j) + nx * dd
            wz = p0[1] + uz * (u_c + s_j) + nz * dd
            assert not on_asph(wx, wz), f"Driveway {name}: grid vertex on asphalt ({wx:.2f},{wz:.2f})"
            gy = sample_road_or_ground_y_safe(scene.fsb, wx, wz)
            row.append((wx, gy + 0.022, wz))
        grid.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nu):
        for j in range(nv):
            p00, p10 = grid[i][j], grid[i + 1][j]
            p11, p01 = grid[i + 1][j + 1], grid[i][j + 1]
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [
                (p00[0] * inv_uv, p00[2] * inv_uv),
                (p10[0] * inv_uv, p10[2] * inv_uv),
                (p11[0] * inv_uv, p11[2] * inv_uv),
                (p01[0] * inv_uv, p01[2] * inv_uv),
            ]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    for row in grid:
        for p in row:
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    xs = [p[0] for row in grid for p in row]
    zs = [p[2] for row in grid for p in row]
    edge_gap = min(first_asph[j] - stops[j] for j in range(nv + 1))
    scene.parking_surfaces.append({
        "uaabb": [min(xs), max(xs), min(zs), max(zs)],
        "max_above_fsb_m": round(max_above, 4),
        "bays": 0,
        "samples": [],
    })
    rec = {
        "name": name,
        "house": house_name,
        "face": face,
        "u": round(u_c, 2),
        "stops_m": [round(sv, 2) for sv in stops],
        "edge_gap_to_asphalt_m": round(edge_gap, 3),
        "connected": bool(edge_gap <= 0.35),
        "max_above_fsb_m": round(max_above, 4),
    }
    MZ27_30_TELEMETRY["parking_aprons"].append(rec)
    MZ27_30_TELEMETRY.setdefault("garage_driveways", []).append(rec)
    assert edge_gap <= 0.30, f"Driveway {name} not connected to asphalt: gap={edge_gap:.2f}"
    return rec


def build_corner_facade_overlay(scene):
    """Detailed warm 3-storey Hessian corner house facade + clay roof in front of
    the blank Z4 z4_b118 SE wall (MZ-30 corner visible in qa_mz30_west.jpg).

    Emits pure mesh geometry only (NO mask, NO collider): mask_overlaps stays 0.
    """
    on_asph, _ = _build_exact_asph_index(scene.fsb)
    n = np.array([0.45001148, -0.89302277]); n /= np.linalg.norm(n)
    t = np.array([0.89302277, 0.45001148]); t /= np.linalg.norm(t)
    u_dir = -t
    B = np.array([1189.81, -424.2])
    A = np.array([1171.06, -433.65])
    P0 = B + n * 2.90 + t * 1.80
    L = 19.6
    D = 8.0
    P1 = P0 + u_dir * L
    P0b = P0 - n * D
    P1b = P1 - n * D
    fr = {
        "p0": (float(P0[0]), float(P0[1])),
        "ux": float(u_dir[0]), "uz": float(u_dir[1]),
        "nx": float(n[0]), "nz": float(n[1]),
        "L": L,
    }
    wall_mat = "plaster_warm_de"
    # Granite trim is internal decorative masonry: use granite_de (non-curb name)
    # so the wavy-curb auditor never misclassifies stair/balcony trims as kerbs.
    trim_mat = "granite_de"
    y_base = 202.40
    y_pl = 204.60
    floors, floor_h = 3, 2.95
    y_eave = y_pl + floors * floor_h  # 213.45
    roof_h = 2.30
    y_ridge = y_eave + roof_h  # 215.75
    bay_w = L / 5.0
    win_w, win_h = 1.55, 1.50
    win_centers = [(b + 0.5) * bay_w for b in range(5)]
    door_u = win_centers[2]
    door_w, door_h = 1.25, 2.28
    door_y0, door_y1 = y_pl, y_pl + door_h
    openings = []
    windows = []
    for fl in range(floors):
        sill = y_pl + fl * floor_h + 0.82
        for b, uc in enumerate(win_centers):
            if fl == 0 and b == 2:
                continue
            railing = (b == 2 and fl >= 1)
            windows.append((uc, sill, fl, b, railing))
            openings.append((uc - 0.5 * win_w, uc + 0.5 * win_w, sill, sill + win_h))
    openings.append((door_u - 0.5 * door_w, door_u + 0.5 * door_w, door_y0, door_y1))

    # --- Wall plane cut around openings ---
    u_edges = {0.0, L}
    for (a, b, _y0, _y1) in openings:
        u_edges.add(max(0.0, min(L, a)))
        u_edges.add(max(0.0, min(L, b)))
    u_sorted = sorted(u_edges)
    u_clean = [u_sorted[0]]
    for ue in u_sorted[1:]:
        if ue - u_clean[-1] > 0.03:
            u_clean.append(ue)
    if L - u_clean[-1] > 0.03:
        u_clean.append(L)
    else:
        u_clean[-1] = L
    for ui in range(len(u_clean) - 1):
        ua, ub = u_clean[ui], u_clean[ui + 1]
        mid = 0.5 * (ua + ub)
        spans = []
        for (oa, ob, oy0, oy1) in openings:
            if ob > ua + 0.01 and oa < ub - 0.01:
                spans.append((oy0, oy1))
        spans.sort()
        merged = []
        for ya, yb in spans:
            if not merged or ya > merged[-1][1] + 0.01:
                merged.append([ya, yb])
            else:
                merged[-1][1] = max(merged[-1][1], yb)
        cur = y_pl
        for ya, yb in merged:
            if ya > cur + 0.005:
                _emit_face_quad(scene, fr, ua, ub, cur, ya, 0.0, wall_mat)
            cur = max(cur, yb)
        if y_eave > cur + 0.005:
            _emit_face_quad(scene, fr, ua, ub, cur, y_eave, 0.0, wall_mat)

    # --- Plinth band (grounded below terrain) ---
    _emit_face_quad(scene, fr, 0.0, L, y_base, y_pl, 0.035, "plinth_dark_de")

    # --- Windows (real recessed openings with frames, sills, shutters) ---
    for (uc, sill, fl, b, railing) in windows:
        compact_window_recessed(
            scene, fr, uc, sill, win_w, win_h, recess=0.14, style="casement_de",
            frame_mat="WhiteFrameDE", glass_mat="THA7WindowAtlasDE",
            railing=railing, wall_mat=wall_mat,
        )
        # Paired Hessian timber shutters flanking each window (lean single quads)
        if not railing:
            for sgn_s in (-1.0, 1.0):
                su_c = uc + sgn_s * (0.5 * win_w + 0.24)
                _emit_face_quad(scene, fr, su_c - 0.175, su_c + 0.175, sill + 0.03, sill + win_h - 0.03,
                                0.060, "ShutterGreenDE")

    # --- Ground-floor entrance portal + door leaf + steps ---
    du0, du1 = door_u - 0.5 * door_w, door_u + 0.5 * door_w
    dw_u0, dw_u1 = door_u - 0.45, door_u + 0.45
    for su0, su1 in ((du0 - 0.20, du0), (du1, du1 + 0.20)):
        _emit_face_box(scene, fr, su0, su1, y_pl, door_y1 + 0.20, 0.0, 0.125, trim_mat)
    _emit_face_box(scene, fr, du0 - 0.22, du1 + 0.22, door_y1, door_y1 + 0.22, 0.0, 0.140, trim_mat)
    _emit_face_quad(scene, fr, du0 + 0.02, du1 - 0.02, y_pl + 0.03, door_y1 - 0.02, 0.050, "PortalAnthraciteDE")
    _emit_face_quad(scene, fr, dw_u0, dw_u1, y_pl + 0.12, door_y1 - 0.05, 0.058, "DoorAnthraciteDE")
    _emit_face_quad(scene, fr, door_u - 0.12, door_u + 0.12, y_pl + 1.05, door_y1 - 0.22, 0.066, "DoorFrostGlassDE")
    for fu0, fu1 in ((dw_u0, dw_u0 + 0.05), (dw_u1 - 0.05, dw_u1)):
        _emit_face_box(scene, fr, fu0, fu1, y_pl + 0.05, door_y1 - 0.02, 0.050, 0.085, "DarkMetalFrameDE")
    _emit_face_box(scene, fr, dw_u0, dw_u1, door_y1 - 0.08, door_y1 - 0.02, 0.050, 0.085, "DarkMetalFrameDE")
    _emit_face_box(scene, fr, dw_u0 + 0.10, dw_u1 - 0.10, y_pl + 0.16, y_pl + 0.44, 0.062, 0.078, "BrushedSteelDE")
    _emit_face_box(scene, fr, dw_u1 - 0.17, dw_u1 - 0.09, y_pl + 0.86, y_pl + 1.32, 0.062, 0.115, "BrushedSteelDE")
    # Threshold + canopy
    _emit_face_box(scene, fr, du0 - 0.06, du1 + 0.06, y_pl - 0.06, y_pl + 0.055, 0.0, 0.32, trim_mat)
    cw = 0.5 * door_w + 0.36
    _emit_face_box(scene, fr, door_u - cw, door_u + cw, door_y1 + 0.24, door_y1 + 0.33, 0.0, 1.10, "roof_metal_de")
    _emit_face_box(scene, fr, door_u - cw - 0.02, door_u + cw + 0.02, door_y1 + 0.33, door_y1 + 0.37, 0.0, 1.14, "PortalAnthraciteDE")
    for bu in (door_u - cw + 0.16, door_u + cw - 0.16):
        _emit_face_box(scene, fr, bu - 0.04, bu + 0.04, door_y1 - 0.05, door_y1 + 0.26, 0.06, 0.98, "PortalAnthraciteDE")
    # Forecourt local elevation under entrance
    fr_wx, fr_wz = _face_pt(fr, door_u, 0.0, 0.45)[0], _face_pt(fr, door_u, 0.0, 0.45)[2]
    fc_y = sample_road_or_ground_y_safe(scene.fsb, fr_wx, fr_wz) + 0.022
    step_drop = max(0.24, y_pl - fc_y)
    n_steps = max(2, int(math.ceil((step_drop - 0.06) / 0.16)))
    for si in range(n_steps):
        dz0 = 0.30 + 0.27 * si
        dz1 = dz0 + 0.27
        top_y = y_pl - 0.16 * (si + 1)
        if si == n_steps - 1:
            top_y = fc_y + 0.03
        _emit_face_box(scene, fr, du0 - 0.24, du1 + 0.24, y_base, top_y, dz0, dz1, trim_mat)

    # --- Architectural trim: corner pilasters, string courses, cornice ---
    for (pa, pb) in ((0.02, 0.30), (L - 0.30, L - 0.02)):
        _emit_face_quad(scene, fr, pa, pb, y_pl, y_eave - 0.22, 0.045, trim_mat)
    for fl in (1, 2):
        yb = y_pl + fl * floor_h
        _emit_face_quad(scene, fr, 0.0, L, yb - 0.055, yb + 0.055, 0.050, trim_mat)
    _emit_face_quad(scene, fr, 0.0, L, y_eave - 0.22, y_eave, 0.075, trim_mat)

    # --- Side walls + back wall (simple solid shell so overlay is watertight) ---
    def emit_wall_quad(w0, w1, y0, y1, hint, mat=wall_mat, uv_scale=None):
        p0w = (w0[0], y0, w0[1]); p1w = (w1[0], y0, w1[1])
        p2w = (w1[0], y1, w1[1]); p3w = (w0[0], y1, w0[1])
        wl = math.hypot(w1[0] - w0[0], w1[1] - w0[1]) / (uv_scale or scene.mesh.uv_meters)
        hl = (y1 - y0) / (uv_scale or scene.mesh.uv_meters)
        _emit_world_poly(scene, [p0w, p1w, p2w, p3w], mat, out_hint=hint,
                         uvs=[(0, 0), (wl, 0), (wl, hl), (0, hl)], smooth=False)

    # u=0 end (P0 -> P0b, visible from camera)
    emit_wall_quad((P0[0], P0[1]), (P0b[0], P0b[1]), y_base, y_pl, (-u_dir[0], 0.0, -u_dir[1]), "plinth_dark_de")
    emit_wall_quad((P0[0], P0[1]), (P0b[0], P0b[1]), y_pl, y_eave, (-u_dir[0], 0.0, -u_dir[1]), wall_mat)
    # u=L end + back wall
    emit_wall_quad((P1[0], P1[1]), (P1b[0], P1b[1]), y_base, y_eave, (u_dir[0], 0.0, u_dir[1]), wall_mat)
    emit_wall_quad((P0b[0], P0b[1]), (P1b[0], P1b[1]), y_base, y_eave, (-n[0], 0.0, -n[1]), wall_mat)

    # --- Gable triangles at both ends ---
    def gable_tri(base_front, base_back, hint):
        mid_d = 0.5 * (base_front + base_back)
        apex = mid_d - n * 0.0
        p_l = (base_front[0], y_eave, base_front[1])
        p_r = (base_back[0], y_eave, base_back[1])
        p_m = (mid_d[0], y_ridge, mid_d[1])
        _emit_world_poly(scene, [p_l, p_r, p_m], wall_mat, out_hint=hint, smooth=False)
    gable_tri(P0, P0b, (-u_dir[0], 0.0, -u_dir[1]))
    gable_tri(P1, P1b, (u_dir[0], 0.0, u_dir[1]))

    # --- Warm terracotta clay gable roof (ridge parallel to facade) ---
    over_f = 0.45
    over_b = 0.42
    over_s = 0.38
    eave_y_roof = y_eave - 0.10
    front_e0 = P0 + n * over_f - u_dir * over_s
    front_e1 = P1 + n * over_f + u_dir * over_s
    back_e0 = P0b - n * over_b - u_dir * over_s
    back_e1 = P1b - n * over_b + u_dir * over_s
    ridge0 = P0 - n * (D * 0.5) - u_dir * over_s
    ridge1 = P1 - n * (D * 0.5) + u_dir * over_s
    roof_uv_m = 2.0
    def roof_quad(a_xz, b_xz, r1_xz, r0_xz, hint):
        pa = (a_xz[0], eave_y_roof, a_xz[1])
        pb = (b_xz[0], eave_y_roof, b_xz[1])
        pc = (r1_xz[0], y_ridge, r1_xz[1])
        pd = (r0_xz[0], y_ridge, r0_xz[1])
        w_l = math.hypot(pb[0] - pa[0], pb[2] - pa[2]) / roof_uv_m
        slope_l = math.hypot(math.hypot(pa[0] - pd[0], pa[2] - pd[2]), y_ridge - eave_y_roof) / roof_uv_m
        _emit_world_poly(scene, [pa, pb, pc, pd], "roof_clay_de", out_hint=hint,
                         uvs=[(0, 0), (w_l, 0), (w_l, slope_l), (0, slope_l)], smooth=False)
    front_hint = (float(n[0]) * roof_h, 4.45, float(n[1]) * roof_h)
    back_hint = (-float(n[0]) * roof_h, 4.45, -float(n[1]) * roof_h)
    roof_quad(front_e0, front_e1, ridge1, ridge0, front_hint)
    roof_quad(back_e0, back_e1, ridge0, ridge1, back_hint)
    # Eave fascia + rain gutter along front eave
    eave_edge0 = P0 + n * over_f
    eave_edge1 = P1 + n * over_f
    emit_wall_quad((eave_edge0[0], eave_edge0[1]), (eave_edge1[0], eave_edge1[1]), y_eave - 0.24, y_eave - 0.04,
                   (float(n[0]), 0.0, float(n[1])), "plaster_cream_de")
    gut_d0 = P0 + n * (over_f + 0.09)
    gut_d1 = P1 + n * (over_f + 0.09)
    emit_wall_quad((gut_d0[0], gut_d0[1]), (gut_d1[0], gut_d1[1]), y_eave - 0.36, y_eave - 0.23,
                   (float(n[0]), 0.0, float(n[1])), "GalvSteelDE")
    # Ridge cap
    ridge_mid0 = P0 - n * (D * 0.5) - u_dir * over_s
    ridge_mid1 = P1 - n * (D * 0.5) + u_dir * over_s
    for side_n in (front_hint, back_hint):
        top_y = y_ridge + 0.06
        r_a = (ridge_mid0 + n * 0.10,)
        emit_wall_quad((ridge_mid0[0] + n[0] * 0.08, ridge_mid0[1] + n[1] * 0.08),
                       (ridge_mid1[0] + n[0] * 0.08, ridge_mid1[1] + n[1] * 0.08),
                       y_ridge - 0.05, top_y, side_n, "roof_clay_de")
    # Downspouts at both corners (buried below FSB along the sloped terrain so
    # the elevation/plinth/downspout component is anchored with zero gap)
    for pt in (P0 + n * (over_f + 0.04) - u_dir * 0.18, P1 + n * (over_f + 0.04) + u_dir * 0.18):
        gy_ds = sample_road_or_ground_y_safe(scene.fsb, float(pt[0]), float(pt[1]))
        lc = scene.to_local(pt[0], min(y_pl - 0.15, gy_ds - 0.45), pt[1])
        zt = scene.to_local(pt[0], y_eave - 0.28, pt[1])[2]
        scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2], zt, 0.052, "GalvSteelDE", segs=8, cap_top=False)
    # Two brick chimneys on the ridge
    for u_ch, h_ch in ((L * 0.24, 1.05), (L * 0.74, 1.15)):
        pc = P0 + u_dir * u_ch - n * (D * 0.5)
        ch_w, ch_d = 0.58, 0.52
        # axis-aligned box approx (chimney rotated slightly; use oriented world quads)
        for ox_c, oz_c in ((ch_w, 0),):
            pass
        corners = [
            (pc[0] - ch_w * 0.5 * abs(u_dir[0]) - ch_d * 0.5 * abs(n[0]), pc[1] - ch_w * 0.5 * abs(u_dir[1]) - ch_d * 0.5 * abs(n[1])),
            (pc[0] + ch_w * 0.5 * abs(u_dir[0]) + ch_d * 0.5 * abs(n[0]), pc[1] + ch_w * 0.5 * abs(u_dir[1]) + ch_d * 0.5 * abs(n[1])),
        ]
        x0, z0 = pc[0] - 0.30, pc[1] - 0.28
        x1, z1 = pc[0] + 0.30, pc[1] + 0.28
        yb_c = y_ridge - 0.55
        yt_c = y_ridge + h_ch
        cpts_b = [(x0, yb_c, z0), (x1, yb_c, z0), (x1, yb_c, z1), (x0, yb_c, z1)]
        cpts_t = [(x0, yt_c, z0), (x1, yt_c, z0), (x1, yt_c, z1), (x0, yt_c, z1)]
        uv_m = 2.0
        for k in range(4):
            a0 = cpts_b[k]; b0 = cpts_b[(k + 1) % 4]
            a1 = cpts_t[k]; b1 = cpts_t[(k + 1) % 4]
            mx = 0.25 * (a0[0] + b0[0] + a1[0] + b1[0])
            mz = 0.25 * (a0[2] + b0[2] + a1[2] + b1[2])
            _emit_world_poly(scene, [a0, b0, b1, a1], "brick_red_de",
                             out_hint=(mx - pc[0], 0.0, mz - pc[1]),
                             uvs=[(0, 0), (0.3, 0), (0.3, (yt_c - yb_c) / uv_m), (0, (yt_c - yb_c) / uv_m)], smooth=False)
        cap0 = (x0 - 0.06, yt_c + 0.07, z0 - 0.06)
        cap1 = (x1 + 0.06, yt_c + 0.07, z0 - 0.06)
        cap2 = (x1 + 0.06, yt_c + 0.07, z1 + 0.06)
        cap3 = (x0 - 0.06, yt_c + 0.07, z1 + 0.06)
        _emit_world_poly(scene, [cap0, cap1, cap2, cap3], trim_mat, out_hint=(0, 1, 0), smooth=False)
        lc = scene.to_local(pc[0], yt_c + 0.07, pc[1])
        scene.mesh.add_cylinder_world(lc[0], lc[1], lc[2], lc[2] + 0.36, 0.095, "roof_clay_de", segs=6, cap_top=True)

    # --- Flush cobble forecourt in front of the facade (grounded, <= +0.022 m) ---
    u0_f, u1_f = -0.5, L + 0.5
    d0_f, d1_f = 0.08, 2.65
    nu_f = 10
    nv_f = 2
    inv_uv = 1.0 / scene.mesh.uv_meters
    grid = []
    max_above_fc = 0.0
    for i in range(nu_f + 1):
        t_u = i / float(nu_f)
        u = u0_f + (u1_f - u0_f) * t_u
        row = []
        for j in range(nv_f + 1):
            d = d0_f + (d1_f - d0_f) * j / float(nv_f)
            pt = P0 + u_dir * u + n * d
            assert not on_asph(float(pt[0]), float(pt[1])), "overlay forecourt on asphalt"
            gy = sample_road_or_ground_y_safe(scene.fsb, float(pt[0]), float(pt[1]))
            row.append((float(pt[0]), gy + 0.022, float(pt[1])))
        grid.append(row)
    for i in range(nu_f):
        for j in range(nv_f):
            p00, p10 = grid[i][j], grid[i + 1][j]
            p11, p01 = grid[i + 1][j + 1], grid[i][j + 1]
            l00 = scene.to_local(*p00); l10 = scene.to_local(*p10)
            l11 = scene.to_local(*p11); l01 = scene.to_local(*p01)
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], "cobble_cool_de", uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], "cobble_cool_de",
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    for row in grid:
        for p in row:
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above_fc = max(max_above_fc, p[1] - gy)
    xs = [p[0] for row in grid for p in row]
    zs = [p[2] for row in grid for p in row]
    scene.parking_surfaces.append({
        "uaabb": [min(xs), max(xs), min(zs), max(zs)],
        "max_above_fsb_m": round(max_above_fc, 4),
        "bays": 0,
        "samples": [],
    })
    MZ27_30_TELEMETRY["bldg_custom_details"].append({
        "detail": "corner_facade_overlay",
        "front_plane_offset": round(float(P0[0] * n[0] + P0[1] * n[1]), 3),
        "length_m": L, "depth_m": D, "floors": floors, "windows": len(windows),
        "forecourt_max_above_m": round(max_above_fc, 4),
        "mask_registered": False,
    })
    print(f"  [mz27_30] corner overlay: P0=({P0[0]:.2f},{P0[1]:.2f}) P1=({P1[0]:.2f},{P1[1]:.2f}) L={L} windows={len(windows)} eave={y_eave:.2f} ridge={y_ridge:.2f}")


# ==============================================================================
# 4. Hessian Architectural Detail Helpers
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]
    lb = [scene.to_local(x, y_bot, z) for x, z in corners]
    lt = [scene.to_local(x, y_top, z) for x, z in corners]
    h_uv = (y_top - y_bot) / scene.mesh.uv_meters
    w_u = width / scene.mesh.uv_meters
    w_d = depth / scene.mesh.uv_meters
    sides = [
        (lb[0], lb[1], lt[0], lt[1], (0, -1, 0), w_u),
        (lb[1], lb[2], lt[1], lt[2], (1, 0, 0), w_d),
        (lb[2], lb[3], lt[2], lt[3], (0, 1, 0), w_u),
        (lb[3], lb[0], lt[3], lt[0], (-1, 0, 0), w_d),
    ]
    for a0, b0, a1, b1, out_vec, uw in sides:
        e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        fnz = e1[0] * e2[1] - e1[1] * e2[0]
        pl = (a0, b0, b1, a1) if (fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0) else (a0, a1, b1, b0)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (uw, 0), (uw, h_uv), (0, h_uv)], smooth=False)
    cap_pts = [
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top + 0.08, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top, bz0 - 0.06),
        scene.to_local(bx1 + 0.06, y_top, bz1 + 0.06),
        scene.to_local(bx0 - 0.06, y_top, bz1 + 0.06),
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (cap_pts[0], cap_pts[1], cap_pts[2], cap_pts[3])],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for i in range(4):
        j = (i + 1) % 4
        a, b, c, d = cap_pts[i], cap_pts[j], cap_pts[j + 4], cap_pts[i + 4]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, b, c, d)], "granite_de",
                            uvs=[(0, 0), (1, 0), (1, 0.2), (0, 0.2)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=6, cap_top=True)
    MZ27_30_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    tx, ty = fr["ux"], -fr["uz"]
    pl = (pa, pb, pc, pd) if (nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0) else (pa, pd, pc, pb)
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    h_uv = abs(y_b - y_a) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (h_uv, 0), (h_uv, d_uv), (0, d_uv)], smooth=False)


def _emit_hdepth_quad(scene, fr, u_a, u_b, y_c, d_outer, d_inner, mat_name, facing_y_sign=1.0):
    p0 = scene.to_local(*_face_pt(fr, u_a, y_c, d_outer))
    p1 = scene.to_local(*_face_pt(fr, u_b, y_c, d_outer))
    p2 = scene.to_local(*_face_pt(fr, u_b, y_c, d_inner))
    p3 = scene.to_local(*_face_pt(fr, u_a, y_c, d_inner))
    e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pl = (p0, p1, p2, p3) if (nz * facing_y_sign >= 0.0) else (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)
        for frac in (0.14, 0.84):
            u = L * frac
            _emit_face_quad(scene, fr, u - 0.04, u + 0.04, y_g - 0.13, y_g + 0.02, over + 0.02, mat)


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.062
    fd1 = 0.03

    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, yt - 0.020, yt + 0.020, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = u0 + fw + (width - 2 * fw) * k / nm
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.020, ym + 0.020, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        # Split the head frame into two quads meeting at u_center so the center
        # mullion top vertex welds to the grounded outer frame/wall component
        # (prevents the 4-vertex mullion from becoming a standalone floating comp).
        _emit_face_quad(scene, frame, u0 + fw, u_center, y1 - fw, y1, fd1, frame_mat)
        _emit_face_quad(scene, frame, u_center, u1 - fw, y1 - fw, y1, fd1, frame_mat)
        if height > 1.74:
            y_tr = y0 + height * 0.77
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y_tr - 0.018, y_tr + 0.018, fd1, frame_mat)

    sill_out = 0.13
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, sill_out))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, sill_out))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0), (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)

    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12

    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE")
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.035, um + 0.035, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.032, yr + 0.032, 0.03, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
    if cfg["top"] == "semicircular_arch":
        r_arch = w * 0.5
        n_arc = 6
        for k in range(n_arc):
            a0 = math.pi * k / n_arc
            a1 = math.pi * (k + 1) / n_arc
            p_in0 = sc.to_local(*_face_pt(fr, uc + math.cos(a0) * (r_arch - 0.06), y1 + math.sin(a0) * (r_arch - 0.06), -rec + 0.01))
            p_in1 = sc.to_local(*_face_pt(fr, uc + math.cos(a1) * (r_arch - 0.06), y1 + math.sin(a1) * (r_arch - 0.06), -rec + 0.01))
            p_ctr = sc.to_local(*_face_pt(fr, uc, y1, -rec + 0.01))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_ctr, p_in1, p_in0)], "THA7WindowAtlasDE",
                             uvs=[(0.5, 0.5), (0.9, 0.5), (0.5, 0.9)], smooth=False)
            _emit_face_quad(sc, fr, uc + math.cos(a1) * r_arch, uc + math.cos(a0) * r_arch,
                            y1 + math.sin(a1) * r_arch, y1 + math.sin(a0) * r_arch, 0.05, fmat)
        if top_y > y1 + r_arch + 0.05:
            _emit_face_quad(sc, fr, u0, u1, y1 + r_arch, top_y, 0.02, "plaster_cream_de")
    elif cfg["top"] == "gable":
        apex_h = min(1.4, w * 0.42)
        p_l = sc.to_local(*_face_pt(fr, u0, y1, 0.03))
        p_r = sc.to_local(*_face_pt(fr, u1, y1, 0.03))
        p_m = sc.to_local(*_face_pt(fr, uc, y1 + apex_h, 0.03))
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_l, p_r, p_m)], self.wall_mat,
                         uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.92, ww * 0.58)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh, recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc" if "concrete" in cfg["style"] else "plinth_dark_de"

    slab_thick = 0.16
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_thick, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_thick, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_thick, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_thick - 0.11, floor_y - slab_thick, depth - 0.10, slab_mat)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_thick, floor_y - slab_thick + 0.02, depth + 0.008, "granite_de")

    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    if cfg["style"] == "chamfered_concrete":
        pw = 0.12
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb, y_rt, depth - pw, slab_mat)
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt, y_rt + 0.04, depth - pw - 0.015, "granite_de")
        _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt + 0.04, depth - pw - 0.015, depth, "granite_de", facing_y_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=-1.0)
    else:
        d_out = depth + 0.015
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.045, y_rt, d_out, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.14, d_out, "GalvSteelDE")
        nb = max(4, int(round((slab_u1 - slab_u0) / 0.24)))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.011, ub + 0.011, y_rb, y_rt, d_out, "GalvSteelDE")
        for side_u, sgn in ((slab_u0, -1.0), (slab_u1, 1.0)):
            def side_quad(d0, d1, ya, yb, matn="GalvSteelDE"):
                a = sc.to_local(*_face_pt(fr, side_u, ya, d0))
                b = sc.to_local(*_face_pt(fr, side_u, ya, d1))
                c = sc.to_local(*_face_pt(fr, side_u, yb, d1))
                d = sc.to_local(*_face_pt(fr, side_u, yb, d0))
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
                nx = e1[1] * e2[2] - e1[2] * e2[1]
                ny = e1[2] * e2[0] - e1[0] * e2[2]
                tx, ty = fr["ux"], -fr["uz"]
                pts = (a, b, c, d) if (nx * tx * sgn + ny * ty * sgn >= 0.0) else (a, d, c, b)
                sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], matn,
                                 uvs=[(0, 0), (0.6, 0), (0.6, 0.6), (0, 0.6)], smooth=False)
            side_quad(0.06, depth, y_rt - 0.045, y_rt)
            side_quad(0.06, depth, y_rb + 0.10, y_rb + 0.14)
            nd = max(3, int(round((depth - 0.06) / 0.26)))
            for k in range(nd + 1):
                dd = 0.06 + (depth - 0.06) * k / nd
                side_quad(dd, dd + 0.016, y_rb, y_rt)

    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.66
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.60)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.85))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.14, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15), (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.22, 0.20, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat=None,
                            with_canopy=True, timber=False):
    """Crisp German entry portal + light-grey stone surround + recessed leaf + canopy
    with a full flight of stone steps descending to the local ground level."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    d_face = 0.025
    d_leaf = 0.045
    d_trim = 0.065
    d_port = 0.11
    portal_mat = "PortalAnthraciteDE"
    leaf_mat = "DoorTimberDE" if timber else "DoorAnthraciteDE"
    trim_mat = "granite_de"

    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.18, 0.0, d_port, trim_mat)
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, d_port + 0.015, trim_mat)
    _emit_face_box(scene, fr, u0 - 0.05, u1 + 0.05, y0 - 0.05, y0 + 0.045, 0.0, 0.26, trim_mat)

    _emit_face_quad(scene, fr, u0, u1, y0 + 0.03, y1 - 0.01, d_face, portal_mat)

    leaf_u0, leaf_u1 = u0 + 0.045, u1 - 0.045
    _emit_face_quad(scene, fr, leaf_u0, leaf_u1, y0 + 0.145, y1 - 0.045, d_leaf, leaf_mat)
    ins_u0, ins_u1 = u_c - 0.115, u_c + 0.115
    _emit_face_quad(scene, fr, ins_u0, ins_u1, y0 + 1.02, y0 + 2.00, d_leaf + 0.008, "DoorFrostGlassDE")
    for fu0, fu1 in ((ins_u0 - 0.032, ins_u0), (ins_u1, ins_u1 + 0.032)):
        _emit_face_quad(scene, fr, fu0, fu1, y0 + 0.99, y0 + 2.03, d_leaf + 0.012, "DarkMetalFrameDE")
    for fy0, fy1 in ((y0 + 0.99, y0 + 1.02), (y0 + 2.00, y0 + 2.03)):
        _emit_face_quad(scene, fr, ins_u0 - 0.032, ins_u1 + 0.032, fy0, fy1, d_leaf + 0.012, "DarkMetalFrameDE")
    _emit_face_quad(scene, fr, leaf_u0 + 0.035, leaf_u1 - 0.035, y0 + 0.21, y0 + 0.47, d_leaf + 0.010, "BrushedSteelDE")
    h_u = leaf_u1 - 0.165
    _emit_face_box(scene, fr, h_u - 0.022, h_u + 0.022, y0 + 0.88, y0 + 1.34, d_leaf + 0.005, d_leaf + 0.072, "BrushedSteelDE")

    for fu0, fu1 in ((u0, u0 + 0.045), (u1 - 0.045, u1)):
        _emit_face_box(scene, fr, fu0, fu1, y0 + 0.04, y1, d_face, d_trim + 0.015, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.045, y1, d_face, d_trim + 0.015, frame_mat)

    side_u0, side_u1 = leaf_u1 + 0.035, u1 - 0.025
    if side_u1 - side_u0 > 0.11:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.20, y1 - 0.12, d_leaf, "DoorFrostGlassDE")

    # Compact flight of light-grey stone steps grounded into the terrain (max 3 steps / 1.05 m)
    gy_base = float(getattr(bld, "ground_y_min", y0 - 0.5))
    door_drop = min(0.48, max(0.10, y0 - gy_base))
    n_steps = max(2, min(3, int(math.ceil((door_drop - 0.10) / 0.16))))
    for step_i in range(n_steps):
        dz0 = 0.24 + 0.27 * step_i
        dz1 = dz0 + 0.27
        y_top_s = y0 - 0.16 * (step_i + 1)
        if step_i == n_steps - 1:
            y_top_s = gy_base + 0.05
        _emit_face_box(scene, fr, u0 - 0.22 - 0.06 * step_i, u1 + 0.22 + 0.06 * step_i,
                       gy_base - 0.35, y_top_s, dz0, dz1, trim_mat)

    if with_canopy:
        cw = width * 0.5 + 0.34
        cy0, cy1 = y1 + 0.22, y1 + 0.30
        _emit_face_box(scene, fr, u_c - cw, u_c + cw, cy0, cy1, 0.0, 1.04, "roof_metal_de")
        _emit_face_box(scene, fr, u_c - cw - 0.02, u_c + cw + 0.02, cy1, cy1 + 0.035, 0.0, 1.07, "PortalAnthraciteDE")
        for bu in (u_c - cw + 0.16, u_c + cw - 0.16):
            _emit_face_box(scene, fr, bu - 0.040, bu + 0.040, y1 - 0.26, cy0 + 0.02, 0.04, 0.92, "PortalAnthraciteDE")
    MZ27_30_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "recessed_door", "face": face, "u": round(u_c, 2),
        "style": ("timber" if timber else "anthracite"), "steps": n_steps,
    })


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Street-level ribbed steel sectional garage door (GarageDoorSteelDE) with
    light-grey concrete/stone reveal, flush threshold onto the cobble driveway."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    # Sill at local ground/apron level so the garage opens flush onto its driveway
    wx_c, _wy_c, wz_c = _face_pt(fr, u_c, 0.0, 0.30)
    gy_local = float(sample_ground_y(scene.fsb, wx_c, wz_c))
    y0 = min(bld.plinth_top_y - 0.05, gy_local + 0.032)
    y_bg = bld.ground_y_min - 0.35
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    d_panel = 0.040
    d_rib = 0.058
    d_port = 0.125
    trim_mat = "granite_de"
    for su0, su1 in ((u0 - 0.18, u0), (u1, u1 + 0.18)):
        _emit_face_box(scene, fr, su0, su1, y_bg, y1 + 0.20, 0.0, d_port, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, d_port + 0.015, trim_mat)
    _emit_face_quad(scene, fr, u0, u1, y0, y1, 0.030, "PortalAnthraciteDE")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0 + 0.02, y1 - 0.02, d_panel, "GarageDoorSteelDE",
                    uv_rect=(0.0, 0.0, 1.0, 1.0))
    for k in range(1, 5):
        yr = y0 + height * k / 4.0
        _emit_face_quad(scene, fr, u0 + 0.035, u1 - 0.035, yr - 0.032, yr + 0.032, d_rib, "GalvSteelDE")
    _emit_face_box(scene, fr, u0 - 0.02, u1 + 0.02, y0 - 0.05, y0 + 0.050, 0.0, 0.20, trim_mat)
    _emit_face_quad(scene, fr, u_c - 0.13, u_c + 0.13, y0 + 0.32, y0 + 0.38, d_rib + 0.020, "BrushedSteelDE")
    MZ27_30_TELEMETRY["bldg_custom_details"].append({
        "building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2),
        "sill_y": round(y0, 3), "ground_y": round(gy_local, 3),
    })


def add_compact_hedge(scene, pts_xz, height=0.96, width=0.58, seed=42, spacing=0.52):
    """Dense trimmed German garden hedge built STRICTLY from overlapping
    alphaMode=MASK botanical leaf cards (BotanicalLeafMaskDE / DarkDE).
    Zero solid box cores, zero opaque geometry; 3 leaf cards per station
    (<= 3-4 leaf layers low-overdraw)."""
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, wx, wz)
            samples.append((wx, wz, gy))
    if len(samples) < 2:
        return
    n_s = len(samples)
    frames = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        frames.append((ux, uz, nx, nz))

    def add_card(px, py, pz, yaw_local, tilt_rad, half_u, half_v, mat_c):
        cy_l, sy_l = math.cos(yaw_local), math.sin(yaw_local)
        ct_l, st_l = math.cos(tilt_rad), math.sin(tilt_rad)
        u_vec = (cy_l * ct_l, sy_l * ct_l, st_l)
        v_vec = (-sy_l * 0.10, cy_l * 0.10, 0.99)
        scene.add_foliage_card(scene.to_local(px, py, pz), u_vec, v_vec, half_u, half_v, mat_name=mat_c)

    choose_mats = ("BotanicalLeafMaskDE", "BotanicalLeafMaskDE", "BotanicalLeafDarkDE")
    for idx, (wx, wz, gy) in enumerate(samples):
        ux, uz, nx, nz = frames[idx]
        # local tangent yaw in Blender XY plane (local X east, local Y north = -world Z)
        base_yaw = math.atan2(-uz, ux)
        # Buried skirt card spanning full hedge height on each side (2 vertical
        # cards per station, low overdraw, grounded down to gy - 0.50 m).
        for side in (-1.0, 1.0):
            lat = side * (width * 0.43 + rng.uniform(-0.015, 0.025))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            yaw_c = base_yaw + rng.uniform(-0.22, 0.22)
            tilt = rng.uniform(-0.10, 0.10)
            cy_l, sy_l = math.cos(yaw_c), math.sin(yaw_c)
            ct_l, st_l = math.cos(tilt), math.sin(tilt)
            # card center anchored at ground so lower half is buried below FSB
            base_y = gy - 0.50
            top_y = gy + height * rng.uniform(0.93, 1.0)
            half_v = 0.5 * (top_y - base_y)
            center_y = 0.5 * (top_y + base_y)
            add_card(px, center_y, pz, yaw_c, tilt, 0.36, half_v,
                     "BotanicalLeafMaskDE" if (idx + (0 if side < 0 else 1)) % 2 == 0 else "BotanicalLeafDarkDE")
        # Single tilted crown card per station
        px = wx + ux * rng.uniform(-0.06, 0.06) + nx * rng.uniform(-0.03, 0.03)
        pz = wz + uz * rng.uniform(-0.06, 0.06) + nz * rng.uniform(-0.03, 0.03)
        py = gy + height - 0.04 + rng.uniform(-0.02, 0.02)
        cr_yaw = rng.uniform(0.0, math.tau)
        cy_l, sy_l = math.cos(cr_yaw), math.sin(cr_yaw)
        scene.add_foliage_card(
            scene.to_local(px, py, pz),
            (cy_l, sy_l, 0.08), (-sy_l * 0.88, cy_l * 0.88, 0.08), 0.34, 0.24,
            mat_name="BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE",
        )
    # End caps: single grounded vertical card at each end of the run
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        ux, uz, nx, nz = frames[idx]
        end_yaw = math.atan2(-uz, ux) + math.pi * 0.5
        ex = wx + ux * sgn * 0.05
        ez = wz + uz * sgn * 0.05
        base_y = gy - 0.50
        top_y = gy + height * 0.97
        half_v = 0.5 * (top_y - base_y)
        center_y = 0.5 * (top_y + base_y)
        add_card(ex, center_y, ez, end_yaw + rng.uniform(-0.15, 0.15),
                 rng.uniform(-0.10, 0.10), 0.33, half_v, "BotanicalLeafMaskDE")


def add_stvo_sign_local(scene, pos_xz, yaw, code="Z205", height=2.2):
    """Grounded German StVO sign (local wrapper fixing mapkit.props clamp offset).

    mapkit.props.add_stvo_sign placed mounting clamps relative to anchor_y while
    passing a plate_cz relative to scene.anchor_y, leaving two small GalvSteelDE
    clamp boxes floating ~3 m above the pole. This local implementation emits
    the exact same grounded pole + atlas plate + back plate + rim, with clamps
    at the true plate heights (scene-anchor coordinates).
    """
    from mapkit.props import _nudge_off_asphalt_xy, _add_oriented_box_world, STVO_ATLAS_UV
    from mapkit.terrain_math import ground_prop_safely
    wx, wz = _nudge_off_asphalt_xy(scene, float(pos_xz[0]), float(pos_xz[1]))
    height = float(height)
    gmin = footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.45)
    anchor_y = ground_prop_safely(scene.fsb, wx, wz, footprint_r=0.45, embed_m=0.24)
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=10, cap_top=True)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code in ("Z350",):
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        raise ValueError(f"Unknown StVO sign code: {code}")
    plate_cy = height - 0.40
    plate_cz = z_g + plate_cy
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    front_d = 0.025
    back_d = 0.008
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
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
    for a_f, b_f, a_b, b_b in (
        (p_f[0], p_f[1], p_b[0], p_b[1]),
        (p_f[1], p_f[2], p_b[1], p_b[2]),
        (p_f[2], p_f[3], p_b[2], p_b[3]),
        (p_f[3], p_f[0], p_b[3], p_b[0]),
    ):
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_f, b_f, b_b, a_b)], "SignBackDE", smooth=False)
    # Two stainless mounting clamps at true plate heights (scene-anchor coords)
    for dz in (-0.16, 0.16):
        _add_oriented_box_world(
            scene, wx, wz, scene.anchor_y, 0.0, 0.0, 0.0,
            plate_cz + dz - 0.02, plate_cz + dz + 0.02, 0.07, 0.07, "GalvSteelDE",
        )
    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


# ==============================================================================
# 5. Native Tree Registration with mz27_30_tree_* Prefix
# ==============================================================================

def add_mz27_30_tree(scene, idx, pos_xz, species="linden", scale=0.84, yaw_deg=0.0, y_offset=-0.06):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    if is_asphalt(scene.fsb, wx, wz):
        raise RuntimeError(f"Tree {idx} placed on live asphalt: ({wx}, {wz})")
    tid = f"mz27_30_tree_{idx:02d}_{species}"
    rec = scene.register_tree(tid, wx, wz, species=species, scale=scale, yaw_deg=yaw_deg, y_offset=y_offset)
    MZ27_30_TELEMETRY["trees"].append({"id": tid, "pos": [round(wx, 2), round(wz, 2)], "species": species})
    return rec


# ==============================================================================
# 6. Build Full MZ-27 & MZ-30 Scene
# ==============================================================================

def footprint_rect(cx, cz, L, W):
    """Physical-CCW world XZ rectangle for yaw=0 house (L along X, W along Z)."""
    hl, hw = 0.5 * L, 0.5 * W
    return [(cx - hl, cz + hw), (cx + hl, cz + hw), (cx + hl, cz - hw), (cx - hl, cz - hw)]


def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name="bz_mz27_30_east_gateway",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz27_30] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    scene.mat_bank.register_solid_mat("PortalAnthraciteDE", (0.075, 0.080, 0.092), 0.66, 0.05, 0.26)
    scene.mat_bank.register_solid_mat("DoorAnthraciteDE", (0.028, 0.032, 0.040), 0.40, 0.18, 0.40)
    scene.mat_bank.register_solid_mat("DoorTimberDE", (0.165, 0.078, 0.036), 0.56, 0.0, 0.24)
    scene.mat_bank.register_solid_mat("DoorFrostGlassDE", (0.32, 0.40, 0.44), 0.22, 0.08, 0.58)
    scene.mat_bank.register_solid_mat("BrushedSteelDE", (0.62, 0.64, 0.68), 0.28, 0.82, 0.52)
    scene.mat_bank.register_solid_mat("ShutterGreenDE", (0.042, 0.098, 0.055), 0.62, 0.0, 0.24)
    # NOTE: no HedgeCoreDE solid core material -- hedges are pure alphaMode=MASK leaf cards.
    # Bright sunlit privet leaf mask texture so hedges read as crisp green foliage
    # under EGL daylight rather than dark blobs (baseline RGBA PNG, zero SOF2).
    _bright_leaf = os.path.join(BASE_DIR, "mz2730_leaf_mask_bright.png")
    if os.path.exists(_bright_leaf):
        scene.mat_bank._proc_files["BotanicalLeafMaskDE"] = _bright_leaf
        scene.mat_bank._ensure_leaf_mask_tex = lambda _p=_bright_leaf: (
            scene.mat_bank._proc_files.__setitem__("BotanicalLeafMaskDE", _p) or _p)

    # ------------------------------------------------------------------
    # A) Crisp SINGLE Light-Grey Granite Kerbs (BordsteinGranitDE)
    #    Only K1 and K4 (MZ-27 eastern edge grass verge, no native
    #    GM_SIDEWALK). K7/K8/K10 keep the untouched native .fsb grey
    #    GM_SIDEWALK kerbs (zero double curb). K2 median strip removed.
    #    Chain points run south->north (z increasing): side=-1 => East.
    # ------------------------------------------------------------------
    KERB_CHAINS = [
        ("K1_MZ27_East_1105", -1.0, [
            (1105.66, -443.0), (1105.41, -442.0), (1105.16, -441.0), (1104.96, -440.0),
            (1104.71, -439.0), (1104.46, -438.0), (1104.26, -437.0), (1104.01, -436.0),
            (1103.76, -435.0), (1103.51, -434.0), (1103.31, -433.0), (1103.16, -432.5),
        ]),
        ("K4_MZ27_NEast_1096", -1.0, [
            (1096.36, -456.0), (1096.26, -455.0), (1096.16, -454.0), (1096.06, -453.0),
            (1095.96, -452.0), (1095.81, -451.0), (1095.71, -450.0), (1095.61, -449.0),
            (1095.51, -448.0), (1095.41, -447.0), (1095.26, -446.0), (1095.16, -445.0),
            (1095.06, -444.0),
        ]),
    ]
    for cname, side_arg, pts in KERB_CHAINS:
        add_single_granite_kerb(scene, pts, side=side_arg, curb_w=0.16, curb_h=0.125, name=cname)

    # ------------------------------------------------------------------
    # B) 19 Detailed Hessian Residential & Commercial Buildings
    # ------------------------------------------------------------------
    HOUSES = {
        "m27_s1_ost":     (1119.5, -350.5, 13.5, 8.2),
        "m27_s2_mitte":   (1100.0, -362.5, 11.0, 8.0),
        "m27_w0_round":   (1066.2, -406.5, 10.0, 7.0),
        "m27_w1_garten":  (1081.5, -454.0,  8.5, 8.0),
        "m27_w2_remise":  (1088.0, -470.0,  6.0, 8.0),
        "m27_c1_insel_n": (1114.0, -448.0,  9.5, 6.5),
        "m27_c1_insel_s": (1112.0, -438.0,  9.0, 6.2),
        "m27_c2_sued":    (1109.0, -374.5, 11.0, 6.2),
        "m27_c3_mitte":   (1119.5, -394.3, 11.0, 7.5),
        "m27_c4_ost":     (1134.0, -410.0,  9.5, 7.2),
        "m27_c5_extra":   (1131.5, -418.5, 12.0, 8.0),
        "m27_n1_nord":    (1096.5, -495.5, 12.0, 8.0),
        "m27_n2_alt":     (1123.0, -471.0, 11.0, 7.5),
        "m30_sw1_wohn":   (1158.0, -453.5, 11.0, 4.8),
        "m30_sw2_wohn":   (1191.0, -449.0, 11.0, 5.6),
        "m30_w1_nord":    (1158.0, -387.5,  9.5, 5.0),
        "m30_n_garten":   (1161.5, -367.5,  9.0, 4.8),
        "m30_mid_infill": (1163.0, -439.5, 11.0, 4.8),
        "m30_eck_infill": (1177.5, -437.5,  8.5, 4.8),
    }

    def face_point(name, face, u, d=0.0):
        cx, cz, L, W = HOUSES[name]
        fp = footprint_rect(cx, cz, L, W)
        idx = FACE_IDX[face]
        p0, p1 = fp[idx], fp[(idx + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        Lh = math.hypot(dx, dz)
        ux, uz = dx / Lh, dz / Lh
        nx, nz = -uz, ux
        return (p0[0] + ux * u + nx * d, p0[1] + uz * u + nz * d)

    def _face_len(key, fn):
        cx, cz, L, W = HOUSES[key]
        return L if fn in ("S", "N") else W

    def choose_window_bays(Lf, preferred, occ, min_ww=0.85):
        """Pick a bay count in 1..6 so every window clears fixed door/garage/stair intervals."""
        best = None
        for nb in range(1, 7):
            ww = min(Lf / nb * 0.56, 1.55)
            if ww < min_ww:
                continue
            ok = True
            for b in range(nb):
                uc = (b + 0.5) * Lf / nb
                w0, w1 = uc - 0.5 * ww, uc + 0.5 * ww
                if w0 < 0.22 or w1 > Lf - 0.22:
                    ok = False
                    break
                for (oa, ob) in occ:
                    if w0 < ob + 0.05 and w1 > oa - 0.05:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                score = abs(nb - preferred)
                if best is None or score < best[0] or (score == best[0] and nb > best[1]):
                    best = (score, nb)
        return None if best is None else best[1]

    def make_house(
        key, name, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
        front_face, front_bays_upper, front_bays_ground, side_bays,
        door_face=None, door_u=None, door_timber=False, door_canopy=True,
        chim_inside=(-1.2, 0.0), gutter_faces=("S", "N"),
        stair_face=None, stair_u=None, stair_top="semicircular_arch", stair_grid=(2, 7),
        balcony_face=None, balcony_bays=(), balcony_floors=(), balcony_depth=0.92,
        balcony_style="chamfered_concrete",
        garage_face=None, garage_u=None,
        shop_face=None, shop_text=None, shop_awning=None, shop_bg=(26, 32, 40),
    ):
        cx, cz, L, W = HOUSES[key]
        fp = footprint_rect(cx, cz, L, W)
        bld = scene.add_building(
            fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=plinth_h, mask=True, collider=True, name=name,
        )
        upper_floors = list(range(1, floors))
        df = door_face if door_face is not None else front_face
        dfr = bld._resolve_face(df)
        du = dfr["L"] * 0.5 if door_u is None else float(door_u)
        if garage_face is not None:
            gfr = bld._resolve_face(garage_face)
            gu = gfr["L"] * 0.5 if garage_u is None else float(garage_u)
        else:
            gu = None
        if stair_face is not None:
            sfr = bld._resolve_face(stair_face)
            su = sfr["L"] * 0.5 if stair_u is None else float(stair_u)
        else:
            su = None

        # ALL windows are registered through bld.add_window_grid so architecture
        # cuts true recessed wall openings around every single window (never occluded).
        for fn in ("S", "E", "N", "W"):
            fr = bld._resolve_face(fn)
            Lf = fr["L"]
            is_front = (fn == front_face)
            is_shop = (fn == shop_face)
            is_stair = (fn == stair_face)
            is_garage = (fn == garage_face)
            is_balcony = (fn == balcony_face)
            # --- Upper floors ---
            if upper_floors:
                if is_front:
                    nb_u = int(front_bays_upper)
                elif is_balcony:
                    nb_u = 3 if Lf >= 5.5 else 2
                elif is_stair:
                    nb_u = 4 if Lf >= 7.3 else (3 if Lf >= 5.0 else 2)
                elif is_garage:
                    nb_u = 2
                elif is_shop:
                    nb_u = max(2, int(side_bays))
                else:
                    nb_u = 2
                bld.add_window_grid(fn, floors=upper_floors, bays=nb_u, style="casement_de", recess=0.10)
            # --- Ground floor windows on free faces ---
            if is_shop or is_stair or is_garage:
                continue
            occ = []
            if df == fn:
                occ.append((du - 0.68, du + 0.68))
            if is_front:
                pref_g = int(front_bays_ground) if int(front_bays_ground) > 0 else 0
                if pref_g <= 0:
                    continue
            elif is_balcony:
                pref_g = 3 if Lf >= 7.5 else 2
            else:
                pref_g = 3 if Lf >= 7.5 else (2 if Lf >= 4.5 else 1)
            nb_g = choose_window_bays(Lf, pref_g, occ, min_ww=0.85)
            if nb_g is not None:
                bld.add_window_grid(fn, floors=[0], bays=nb_g, style="casement_de", recess=0.10)

        if shop_face is not None:
            sign_key = scene.mat_bank.make_shop_sign_tex(shop_text, bg_rgb=shop_bg, fg_rgb=(246, 244, 238))
            bld.add_shopfront(shop_face, ground_h=3.15, sign_text=shop_text, awning_color=shop_awning,
                              glass_style="reflective_interior", frame_mat="DarkMetalFrameDE", margin_ratio=0.07)

        if stair_face is not None:
            bld.add_stairwell_bay(stair_face, center_u=su, width=2.05, top=stair_top, grid=stair_grid)

        if balcony_face is not None and balcony_bays and balcony_floors:
            bld.add_balcony_stack(
                balcony_face, bay_indices=list(balcony_bays), floors=list(balcony_floors),
                depth=balcony_depth, style=balcony_style, parapet_h=1.00, flowers="normal",
            )

        if garage_face is not None:
            add_recessed_garage_door(scene, bld, garage_face, center_u=gu)

        add_recessed_entry_door(scene, bld, df, center_u=du, with_canopy=door_canopy, timber=door_timber)

        gfaces = ("S", "E", "N", "W") if roof == "hip" else ("S", "N")
        add_compact_gutter(scene, bld, faces=gfaces)

        if roof in ("gable", "hip"):
            mcx = cx + chim_inside[0]
            mcz = cz + chim_inside[1]
            add_chimney(scene, bld, mcx, mcz)
        return bld

    # --- MZ-27 houses (13) ---
    make_house(
        "m27_s1_ost", "mz27_s1_ost_apotheke", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="N", front_bays_upper=4, front_bays_ground=0, side_bays=2,
        shop_face="N", shop_text="APOTHEKE AM SIROCCO", shop_awning=(28, 92, 54), shop_bg=(22, 84, 52),
        door_face="W", door_u=4.10,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.92,
        balcony_style="metal_picket", chim_inside=(-1.8, 0.0),
    )
    make_house(
        "m27_s2_mitte", "mz27_s2_mitte_baeckerei", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        shop_face="N", shop_text="BAECKEREI NORDHOFF", shop_awning=None, shop_bg=(86, 42, 24),
        door_face="S", door_u=5.50, door_timber=True,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="W", garage_u=4.00, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m27_w0_round", "mz27_w0_round_nimet_markt", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        shop_face="E", shop_text="NIMET MARKT", shop_awning=(148, 36, 34), shop_bg=(148, 36, 34),
        door_face="W", door_u=4.00,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", chim_inside=(-1.8, 0.0),
    )
    make_house(
        "m27_w1_garten", "mz27_w1_gartenhaus", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=0, side_bays=2,
        door_face="E", door_u=4.25, door_timber=True,
        balcony_face="S", balcony_bays=(0,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=1.90, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m27_w2_remise", "mz27_w2_remise", floors=2, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="E", front_bays_upper=2, front_bays_ground=0, side_bays=2,
        door_face="N", door_u=3.00,
        balcony_face="S", balcony_bays=(0,), balcony_floors=(1,), balcony_depth=0.88,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=4.00, chim_inside=(-0.8, 0.0),
    )
    make_house(
        "m27_c1_insel_n", "mz27_c1_insel_nord", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="W", door_u=3.25,
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.92,
        balcony_style="metal_picket", garage_face="E", garage_u=3.25, chim_inside=(-1.3, 0.0),
    )
    make_house(
        "m27_c1_insel_s", "mz27_c1_insel_sued", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="W", door_u=3.10,
        balcony_face="W", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=3.10, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m27_c2_sued", "mz27_c2_sued", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="N", door_u=5.50,
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="S", stair_u=5.50, stair_top="gable", stair_grid=(2, 6),
        garage_face="W", garage_u=3.10, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m27_c3_mitte", "mz27_c3_mitte", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="W", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="W", door_u=4.35,
        balcony_face="E", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="metal_picket", garage_face="W", garage_u=1.45, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m27_c4_ost", "mz27_c4_ost", floors=3, floor_h=2.85, roof="hip",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="W", door_u=5.60,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="W", garage_u=1.75, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m27_c5_extra", "mz27_c5_extra", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="brick_sand_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="N", door_u=6.00,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.92,
        balcony_style="metal_picket", garage_face="W", garage_u=3.80, chim_inside=(-1.6, 0.0),
    )
    make_house(
        "m27_n1_nord", "mz27_n1_nord", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=3,
        door_face="S", door_u=6.00,
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="W", garage_u=6.20, chim_inside=(-1.5, 0.0),
    )
    make_house(
        "m27_n2_alt", "mz27_n2_alt", floors=2, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="E", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="E", door_u=3.75,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="W", stair_u=2.50, stair_top="semicircular_arch", stair_grid=(2, 7),
        garage_face="S", garage_u=5.50, chim_inside=(-1.3, 0.0),
    )

    # --- MZ-30 houses (6) ---
    make_house(
        "m30_sw1_wohn", "mz30_sw1_praxis", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=4, front_bays_ground=0, side_bays=2,
        shop_face="S", shop_text="PRAXIS AM LOHWEG", shop_awning=None, shop_bg=(26, 64, 108),
        door_face="E", door_u=2.40,
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", chim_inside=(-1.5, 0.0),
    )
    make_house(
        "m30_sw2_wohn", "mz30_sw2_wohn", floors=3, floor_h=2.85, roof="gable",
        roof_mat="roof_slate_de", wall_mat="brick_red_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=5.50,
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1, 2), balcony_depth=0.90,
        balcony_style="chamfered_concrete", stair_face="W", stair_u=2.80, stair_top="semicircular_arch", stair_grid=(2, 8),
        garage_face="E", garage_u=2.80, chim_inside=(-1.5, 0.0),
    )
    make_house(
        "m30_w1_nord", "mz30_w1_nord", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=4.75,
        balcony_face="N", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=2.50, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m30_n_garten", "mz30_n_garten", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=4.50,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="E", garage_u=2.40, chim_inside=(-1.2, 0.0),
    )
    make_house(
        "m30_mid_infill", "mz30_mid_infill", floors=2, floor_h=2.95, roof="gable",
        roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.85,
        front_face="S", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="S", door_u=5.50,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=5.45, chim_inside=(-1.4, 0.0),
    )
    make_house(
        "m30_eck_infill", "mz30_eck_infill", floors=2, floor_h=2.95, roof="hip",
        roof_mat="roof_slate_de", wall_mat="plaster_warm_de", plinth_h=0.85,
        front_face="N", front_bays_upper=3, front_bays_ground=2, side_bays=2,
        door_face="N", door_u=4.25,
        balcony_face="S", balcony_bays=(1,), balcony_floors=(1,), balcony_depth=0.90,
        balcony_style="chamfered_concrete", garage_face="N", garage_u=1.60, chim_inside=(-1.0, 0.0),
    )

    # ------------------------------------------------------------------
    # C) Connected Flush Cobble Walkways & Full-Length Garage Driveways
    # ------------------------------------------------------------------
    def add_face_patch(name, house, face, u0, u1, d0, d1, mat="cobble_cool_de"):
        d_mid = 0.5 * (d0 + d1)
        p0 = face_point(house, face, u0, d_mid)
        p1 = face_point(house, face, u1, d_mid)
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        dx, dz = (p1[0] - p0[0]) / max(L, 1e-6), (p1[1] - p0[1]) / max(L, 1e-6)
        nx, nz = -dz, dx
        wd = d1 - d0
        for k in range(int(L / 0.3) + 1):
            t = k / max(1, int(L / 0.3))
            for s in (-wd * 0.5, 0.0, wd * 0.5):
                px = p0[0] + (p1[0] - p0[0]) * t + nx * s
                pz = p0[1] + (p1[1] - p0[1]) * t + nz * s
                if is_asphalt(scene.fsb, px, pz):
                    print(f"  [mz27_30] skip patch {name} (asphalt guard)")
                    return
        add_oriented_apron(scene, p0, p1, width=wd, mat=mat, name=name, step=1.5)

    door_walks = [
        ("WK_s1_W", "m27_s1_ost", "W", 3.50, 4.70, 0.08, 2.00),
        ("WK_s2_S", "m27_s2_mitte", "S", 4.90, 6.10, 0.08, 1.50),
        ("WK_w0_W", "m27_w0_round", "W", 3.40, 4.60, 0.08, 1.05),
        ("WK_w1_E", "m27_w1_garten", "E", 3.65, 4.85, 0.08, 1.20),
        ("WK_w2_N", "m27_w2_remise", "N", 2.40, 3.60, 0.08, 1.60),
        ("WK_c1n_W", "m27_c1_insel_n", "W", 2.65, 3.85, 0.08, 1.50),
        ("WK_c1s_W", "m27_c1_insel_s", "W", 2.50, 3.70, 0.08, 1.50),
        ("WK_c2_N", "m27_c2_sued", "N", 4.90, 6.10, 0.08, 1.80),
        ("WK_c3_W", "m27_c3_mitte", "W", 3.75, 4.95, 0.08, 1.00),
        ("WK_c4_W", "m27_c4_ost", "W", 5.00, 6.20, 0.08, 1.80),
        ("WK_c5_N", "m27_c5_extra", "N", 5.40, 6.60, 0.08, 1.40),
        ("WK_n1_S", "m27_n1_nord", "S", 5.40, 6.60, 0.08, 1.10),
        ("WK_n2_E", "m27_n2_alt", "E", 3.15, 4.35, 0.08, 1.50),
        ("WK_sw1_E", "m30_sw1_wohn", "E", 1.80, 3.00, 0.08, 1.80),
        ("WK_sw2_S", "m30_sw2_wohn", "S", 4.90, 6.10, 0.08, 1.20),
        ("WK_w1n_S", "m30_w1_nord", "S", 4.15, 5.35, 0.08, 1.20),
        ("WK_ng_N", "m30_n_garten", "N", 3.90, 5.10, 0.08, 1.20),
        ("WK_mid_S", "m30_mid_infill", "S", 4.90, 6.10, 0.08, 1.20),
        ("WK_eck_N", "m30_eck_infill", "N", 3.65, 4.85, 0.08, 1.00),
    ]
    for nm, hn, fc, u0, u1, d0, d1 in door_walks:
        add_face_patch(nm, hn, fc, u0, u1, d0, d1)

    on_asph_idx, _ = _build_exact_asph_index(scene.fsb)
    garage_specs = [
        ("DRV_s2_W", "m27_s2_mitte", "W", 4.00),
        ("DRV_w1_E", "m27_w1_garten", "E", 1.90),
        ("DRV_w2_E", "m27_w2_remise", "E", 4.00),
        ("DRV_c1n_E", "m27_c1_insel_n", "E", 3.25),
        ("DRV_c1s_E", "m27_c1_insel_s", "E", 3.10),
        ("DRV_c2_W", "m27_c2_sued", "W", 3.10),
        ("DRV_c3_W", "m27_c3_mitte", "W", 1.45),
        ("DRV_c4_W", "m27_c4_ost", "W", 1.75),
        ("DRV_c5_W", "m27_c5_extra", "W", 3.80),
        ("DRV_n1_W", "m27_n1_nord", "W", 6.20),
        ("DRV_n2_S", "m27_n2_alt", "S", 5.50),
        ("DRV_sw2_E", "m30_sw2_wohn", "E", 2.80),
        ("DRV_w1n_E", "m30_w1_nord", "E", 2.50),
        ("DRV_ng_E", "m30_n_garten", "E", 2.40),
        ("DRV_mid_N", "m30_mid_infill", "N", 5.45),
        ("DRV_eck_N", "m30_eck_infill", "N", 1.60),
    ]
    for nm, hn, fc, gu in garage_specs:
        cx, cz, L, W = HOUSES[hn]
        add_driveway_apron(scene, hn, cx, cz, L, W, fc, gu, width=2.70,
                           mat="cobble_cool_de", on_asph=on_asph_idx, name=nm)

    # ------------------------------------------------------------------
    # C2) Detailed Warm Hessian Corner Facade Overlay (in front of blank
    #     Z4 z4_b118 SE wall visible in qa_mz30_west.jpg; zero mask/collider)
    # ------------------------------------------------------------------
    build_corner_facade_overlay(scene)

    # ------------------------------------------------------------------
    # D) Low Sandstone Garden Walls (grounded, buried skirt, colliders)
    # ------------------------------------------------------------------
    wall_runs = [
        ("wall_s1_garden", [(1112.75, -344.2), (1126.25, -344.2)]),
        ("wall_s2_front", [(1096.0, -368.2), (1105.5, -368.2)]),
        ("wall_w0_s", [(1062.0, -402.3), (1073.0, -402.3)]),
        ("wall_w1_s", [(1076.8, -447.8), (1085.8, -447.8)]),
        ("wall_w2_w", [(1083.3, -474.5), (1083.3, -466.0)]),
        ("wall_c1n_s", [(1109.25, -442.6), (1118.75, -442.6)]),
        ("wall_c2_s", [(1103.5, -369.2), (1114.5, -369.2)]),
        ("wall_n2_n", [(1117.5, -476.4), (1128.5, -476.4)]),
        ("wall_w1n_s", [(1154.75, -383.3), (1162.75, -383.3)]),
    ]
    for wname, wpts in wall_runs:
        add_retaining_wall(scene, wpts, thickness=0.34, top_offset=0.22, min_height=0.70, name=wname)

    # ------------------------------------------------------------------
    # E) Dense Organic Alpha-MASK Botanical Hedges (0 solid cores, <=3-4 leaf layers)
    #    Trimmed/relocated so NO garage driveway passes through a hedge.
    # ------------------------------------------------------------------
    hedge_runs = [
        ("hedge_s1_n", [(1112.75, -356.8), (1126.25, -356.8)], 411),
        ("hedge_s2_e", [(1107.7, -366.5), (1107.7, -358.5)], 412),
        ("hedge_w0_n", [(1062.75, -414.2), (1074.75, -414.2)], 413),
        ("hedge_w1_e", [(1087.5, -457.8), (1087.5, -454.4)], 414),
        ("hedge_w2_e", [(1084.4, -474.0), (1084.4, -467.0)], 415),
        ("hedge_c1n_n", [(1109.25, -453.4), (1118.75, -453.4)], 416),
        ("hedge_c2_e", [(1116.7, -376.6), (1116.7, -371.6)], 417),
        ("hedge_c3_e", [(1127.2, -397.55), (1127.2, -390.55)], 418),
        ("hedge_n2_s", [(1126.2, -465.6), (1128.6, -465.6)], 419),
        ("hedge_ng_s", [(1157.5, -363.4), (1166.0, -363.4)], 420),
        ("hedge_w1n_n", [(1153.25, -392.2), (1159.75, -392.2)], 421),
    ]
    for hname, hpts, hseed in hedge_runs:
        add_compact_hedge(scene, hpts, height=0.96, width=0.56, seed=hseed, spacing=0.62)
        MZ27_30_TELEMETRY["hedges"].append({"name": hname, "len": round(math.hypot(hpts[-1][0] - hpts[0][0], hpts[-1][1] - hpts[0][1]), 1)})

    # ------------------------------------------------------------------
    # F) Grounded German Streetlamps (deduped >= 10.0 m, buried deep on slopes)
    # ------------------------------------------------------------------
    lamp_pts = [
        (1087.5, -494.5), (1096.5, -489.5), (1115.5, -471.5),
        (1086.5, -459.5), (1107.5, -454.5), (1162.5, -492.5), (1205.5, -465.5),
        (1221.0, -469.5), (1198.5, -481.5), (1144.5, -494.5),
    ]
    import mapkit.props as _mprops
    _orig_gp = _mprops.ground_prop_safely
    def _gp_deep(ts, wx, wz, footprint_r=0.55, embed_m=0.28):
        return float(_orig_gp(ts, wx, wz, footprint_r=footprint_r, embed_m=embed_m)) - 0.25
    _mprops.ground_prop_safely = _gp_deep
    try:
        for lp in lamp_pts:
            scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=10.0, height=8.2)
            MZ27_30_TELEMETRY["lamps"].append([lp[0], lp[1]])
    finally:
        _mprops.ground_prop_safely = _orig_gp

    # ------------------------------------------------------------------
    # G) StVO Signs on Free Sidewalk / Verge
    # ------------------------------------------------------------------
    sign_specs = [
        ((1098.5, -446.0), 90.0, "Z205"),
        ((1104.5, -436.0), 90.0, "Z274-30"),
        ((1128.5, -441.5), 270.0, "Z215"),
        ((1200.0, -449.5), 0.0, "Z274-30"),
        ((1193.5, -424.5), 270.0, "Z205"),
        ((1179.5, -392.0), 180.0, "Z283"),
    ]
    for spos, syaw, scode in sign_specs:
        add_stvo_sign_local(scene, spos, syaw, code=scode, height=2.25)
        MZ27_30_TELEMETRY["signs"].append({"pos": [spos[0], spos[1]], "yaw": syaw, "code": scode})

    # ------------------------------------------------------------------
    # H) Native Tree Instances (mz27_30_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((1170.5, -344.5), "linden", 0.86, 25.0),
        ((1174.5, -357.5), "oak", 0.84, 115.0),
        ((1187.5, -388.5), "broadleaf", 0.84, 210.0),
        ((1183.5, -377.5), "linden", 0.82, 310.0),
        ((1217.5, -449.5), "birch", 0.86, 65.0),
        ((1191.5, -397.5), "oak", 0.82, 160.0),
        ((1149.5, -369.5), "linden", 0.86, 240.0),
        ((1084.5, -460.5), "birch", 0.84, 15.0),
        ((1077.5, -447.5), "oak", 0.82, 95.0),
        ((1072.5, -436.5), "linden", 0.84, 185.0),
        ((1122.5, -342.5), "broadleaf", 0.84, 275.0),
        ((1098.0, -350.0), "linden", 0.84, 345.0),
    ]
    for ti, (pt, sp, sc, yw) in enumerate(tree_specs, start=1):
        add_mz27_30_tree(scene, ti, pt, species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz27_30_telemetry"] = MZ27_30_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-27 & MZ-30 EAST GATEWAY -- BUILD & HARD-GATE REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(MZ27_30_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
