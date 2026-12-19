#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz26.py -- High-precision 1:1 Microzone MZ-26 (Altenbauna North 4-way Junctions,
wx in [1015, 1150], wz in [-680, -595], center 51.258207, 9.416986).

Builds 9 detailed Hessian hillside/corner houses, wave-free granite curbs and
warm-grey paver footpaths along uncovered live FSB road edges, junction
fillet curves, dropped-kerb sidewalk ramps, cast-iron drainage gullies,
sandstone retaining wall + hillside stairs + connected house walkways,
organic alpha-MASK hedges, wooden/picket yard fences, Pilzleuchte streetlamps,
StVO carriageway signs, and 11 native tree_* manifest instances (prefix
mz26_tree_*). Strictly 0 baked 3D trees in GLB, 0 Cyrillic, <= 2.5 MiB.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_26/build_mz26.py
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

import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz, BuildingHandle
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
import mapkit.architecture as mk_arch

TILES = [(402, 398)]
ANCHOR_XZ = (1097.0, -621.7)
RADIUS = 160.0
BBOX = (1015.0, 1150.0, -680.0, -595.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz26_altenbauna_njunc.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz26_manifest.json")
LAYOUT_JSON = os.path.join(BASE_DIR, "mz26_layout.json")

TELEMETRY = {
    "kerb_profiles": [],
    "houses": [],
    "walkways": [],
    "retaining_walls": [],
    "gullies": [],
    "ramps": [],
    "hedges": [],
    "fences": [],
}


# ==============================================================================
# 0. Compact Architecture Patch (matches MZ-24 deployment budget, all THA7 rules)
# ==============================================================================

def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    tx, ty = fr["ux"], -fr["uz"]
    if nx * tx * facing_u_sign + ny * ty * facing_u_sign >= 0.0:
        pl = (pa, pb, pc, pd)
    else:
        pl = (pa, pd, pc, pb)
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
    if nz * facing_y_sign >= 0.0:
        pl = (p0, p1, p2, p3)
    else:
        pl = (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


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
    fd0, fd1 = -0.03, 0.03
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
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
        if height > 1.38:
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
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)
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
        n_arc = 8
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
    slab_t = 0.16
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_t, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    if cfg["style"] == "chamfered_concrete":
        pw = 0.14
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb, y_rt, depth - pw, slab_mat)
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt, y_rt + 0.045, depth - pw - 0.02, "granite_de")
        _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt + 0.045, depth - pw - 0.02, depth, "granite_de", facing_y_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=+1.0)
        _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, 0.0, depth - 0.02, slab_mat, facing_u_sign=-1.0)
    else:
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.035, y_rt, depth, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.13, depth, "GalvSteelDE")
        nb = max(6, int((slab_u1 - slab_u0) / 0.22))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.014, ub + 0.014, y_rb, y_rt, depth, "GalvSteelDE")
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.62
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.62))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.16, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.22, 0.20, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


# ==============================================================================
# 1. Geometry & FSB helpers
# ==============================================================================

def validate_pt_off_asphalt(scene, x, z, margin=0.06):
    return (not is_asphalt(scene.fsb, x, z) and
            not is_asphalt(scene.fsb, x - margin, z) and
            not is_asphalt(scene.fsb, x + margin, z) and
            not is_asphalt(scene.fsb, x, z - margin) and
            not is_asphalt(scene.fsb, x, z + margin))


def push_off_asphalt(scene, px, pz, ox, oz, min_clear=0.10, max_push=0.8):
    """Push point outward along (ox, oz) until exact FSB is_asphalt is clear."""
    for d in np.arange(0.0, max_push + 1e-6, 0.05):
        x = px + ox * d
        z = pz + oz * d
        if (not is_asphalt(scene.fsb, x, z) and
                not is_asphalt(scene.fsb, x - ox * min_clear, z - oz * min_clear) and
                not is_asphalt(scene.fsb, x + 0.04, z) and
                not is_asphalt(scene.fsb, x - 0.04, z) and
                not is_asphalt(scene.fsb, x, z + 0.04) and
                not is_asphalt(scene.fsb, x, z - 0.04)):
            return float(x), float(z), float(d)
    return float(px + ox * max_push), float(pz + oz * max_push), float(max_push)


def resample_polyline(pts, step):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        d = math.hypot(x1 - x0, z1 - z0)
        if d < 1e-9:
            continue
        n = max(1, int(math.ceil(d / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    return out


def chaikin_polyline(pts, closed=False, iterations=1):
    p = list(pts)
    for _ in range(iterations):
        if closed:
            q = []
            n = len(p)
            for i in range(n):
                a = p[i]
                b = p[(i + 1) % n]
                q.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
                q.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
            p = q
        else:
            q = [p[0]]
            for i in range(len(p) - 1):
                a = p[i]
                b = p[i + 1]
                q.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
                q.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
            q.append(p[-1])
            p = q
    return p


def emit_quad_oriented(scene, p0w, p1w, p2w, p3w, mat_name, expect_dir_local, uvs=None, smooth=False):
    q = [scene.to_local(*p) for p in (p0w, p1w, p2w, p3w)]
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    dot = nx * expect_dir_local[0] + ny * expect_dir_local[1] + nz * expect_dir_local[2]
    if dot >= 0.0:
        pts = q
    else:
        pts = (q[0], q[3], q[2], q[1])
        if uvs is not None:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat_name, uvs=uvs, smooth=smooth)


def smooth_series(s, y, sigma_m):
    """Arc-length Gaussian smoothing."""
    inv2s2 = 0.5 / max(1e-4, sigma_m * sigma_m)
    out = np.empty_like(y)
    for i in range(len(s)):
        ds = s - s[i]
        w = np.exp(-(ds * ds) * inv2s2)
        keep = np.abs(ds) <= 3.5 * sigma_m
        out[i] = float(np.dot(w[keep], y[keep]) / max(float(w[keep].sum()), 1e-12))
    return out


# ==============================================================================
# 2. Anti-wave Curb + Sidewalk Builder with realistic 12-14cm profile
# ==============================================================================

def _exact_fsb_hits(scene, x, z):
    fs = scene.fsb
    cx = int(math.floor(x / fs.cell_size))
    cz = int(math.floor(z / fs.cell_size))
    out = []
    for tid in fs.grid.get((cx, cz), ()):
        y = fs._bary_tri_y(fs.tris[tid], x, z)
        if y is not None:
            out.append((int(fs.tri_mats[tid]), float(y)))
    return out


def _exact_fsb_surface(scene, x, z):
    hs = _exact_fsb_hits(scene, x, z)
    if not hs:
        return float(scene.fsb.hgt_at(x, z))
    return max(y for m, y in hs)


def _closest_y_on_tri(tri, x, z):
    x0, z0 = float(tri[0, 0]), float(tri[0, 2])
    x1, z1 = float(tri[1, 0]), float(tri[1, 2])
    x2, z2 = float(tri[2, 0]), float(tri[2, 2])
    y0, y1, y2 = float(tri[0, 1]), float(tri[1, 1]), float(tri[2, 1])
    den = (z1 - z2) * (x0 - x2) + (x2 - x1) * (z0 - z2)
    if abs(den) < 1e-9:
        return None, 1e9
    w0 = ((z1 - z2) * (x - x2) + (x2 - x1) * (z - z2)) / den
    w1 = ((z2 - z0) * (x - x2) + (x0 - x2) * (z - z2)) / den
    w2 = 1.0 - w0 - w1
    if w0 >= -1e-6 and w1 >= -1e-6 and w2 >= -1e-6:
        return w0 * y0 + w1 * y1 + w2 * y2, 0.0
    best = None
    bd = 1e9
    pts = [(x0, z0, y0), (x1, z1, y1), (x2, z2, y2)]
    for a, b in ((0, 1), (1, 2), (2, 0)):
        ax, az, ay = pts[a]
        bx, bz, by = pts[b]
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-12)))
        px, pz = ax + dx * t, az + dz * t
        d = math.hypot(x - px, z - pz)
        if d < bd:
            bd = d
            best = (ay + (by - ay) * t, d)
    return best


def _nearest_asphalt_y(scene, x, z, max_r=3.0):
    fs = scene.fsb
    best = None
    bd = 1e9
    cx0 = int(math.floor((x - max_r) / fs.cell_size))
    cx1 = int(math.floor((x + max_r) / fs.cell_size))
    cz0 = int(math.floor((z - max_r) / fs.cell_size))
    cz1 = int(math.floor((z + max_r) / fs.cell_size))
    seen = set()
    for cx in range(cx0, cx1 + 1):
        for cz in range(cz0, cz1 + 1):
            for tid in fs.grid.get((cx, cz), ()):
                if tid in seen:
                    continue
                seen.add(tid)
                if fs.tri_mats[tid] != 0:
                    continue
                tri = fs.tris[tid]
                if tri[:, 0].max() < x - max_r or tri[:, 0].min() > x + max_r:
                    continue
                if tri[:, 2].max() < z - max_r or tri[:, 2].min() > z + max_r:
                    continue
                yy, d = _closest_y_on_tri(tri, x, z)
                if yy is not None and d < bd:
                    bd = d
                    best = yy
    return best, bd


def split_curb_run_pts(scene, pts, step=0.25):
    """Split a polyline wherever a segment would cross live GM_ASPHALT."""
    cur = [tuple(map(float, pts[0][:2]))]
    segs = []
    for i in range(len(pts) - 1):
        x0, z0 = float(pts[i][0]), float(pts[i][1])
        x1, z1 = float(pts[i + 1][0]), float(pts[i + 1][1])
        d = math.hypot(x1 - x0, z1 - z0)
        if d < 1e-6:
            continue
        n = max(1, int(math.ceil(d / step)))
        hit = False
        for k in range(n + 1):
            t = k / float(n)
            if is_asphalt(scene.fsb, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t):
                hit = True
                break
        if hit:
            if len(cur) >= 2:
                segs.append(cur)
            cur = [(x1, z1)]
        else:
            cur.append((x1, z1))
    if len(cur) >= 2:
        segs.append(cur)
    return segs


def robust_outward_normals(scene, pts):
    """Multi-probe asphalt voting outward normals with temporal sign continuity."""
    n = len(pts)
    nxs, nzs, scs = [], [], []
    for i in range(n):
        ip, inx = max(0, i - 1), min(n - 1, i + 1)
        tx = pts[inx][0] - pts[ip][0]
        tz = pts[inx][1] - pts[ip][1]
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl
        tz /= tl
        nx, nz = -tz, tx
        sp = sm = 0
        for d in (0.35, 0.6, 0.9, 1.25, 1.6, 2.0):
            if is_asphalt(scene.fsb, pts[i][0] + nx * d, pts[i][1] + nz * d):
                sp += 1
            if is_asphalt(scene.fsb, pts[i][0] - nx * d, pts[i][1] - nz * d):
                sm += 1
        scs.append((sm - sp) / float(sp + sm) if (sp + sm) > 0 else 0.0)
        nxs.append(nx)
        nzs.append(nz)
    out = []
    prev = None
    for i in range(n):
        sv = scs[i]
        if prev is None:
            if abs(sv) < 1e-9:
                for j in range(i + 1, n):
                    if abs(scs[j]) > 1e-9:
                        sv = scs[j]
                        break
            sgn = 1.0 if sv >= 0.0 else -1.0
        else:
            sgn = prev if abs(sv) < 0.25 else (1.0 if sv > 0.0 else -1.0)
        out.append((nxs[i] * sgn, nzs[i] * sgn, nxs[i], nzs[i], scs[i]))
        prev = sgn
    return out


def _measure_curb_profile(s, y):
    nbin = max(3, int(math.ceil(float(s[-1] - s[0]) / 1.0)) + 1)
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    d1 = np.diff(y) / np.maximum(np.diff(s), 1e-4)
    if len(d1) >= 2:
        d2 = 2.0 * np.diff(d1) / (np.diff(s)[1:] + np.diff(s)[:-1])
        max_curv_fine = float(np.max(np.abs(d2)))
    else:
        max_curv_fine = 0.0
    return max_curv_1m, max_curv_fine, max_step_1m


def _smooth_road_base(s, y):
    y = rcs._gaussian_smooth_arc(s, y, 2.8)
    y = rcs._savitzky_golay_5(s, y, passes=2)
    sig = 2.8
    for _ in range(60):
        c1, cf, st = _measure_curb_profile(s, y)
        if c1 <= 0.008 and cf <= 0.010 and st <= 0.025:
            break
        sig = min(18.0, sig * 1.15)
        y = rcs._gaussian_smooth_arc(s, y, sig)
    return y


def build_curb_run(scene, run, closed=False):
    name = run.get("part_id") or run["id"]
    parent_id = run["id"]
    foot_w = float(run["foot_w"])
    raw_pts = [tuple(map(float, p[:2])) for p in run["pts"]]
    if closed:
        pts_s = chaikin_polyline(raw_pts, closed=True, iterations=1)
        pts_s = resample_polyline(pts_s + [pts_s[0]], 0.75)[:-1]
    else:
        pts_s = chaikin_polyline(raw_pts, closed=False, iterations=1)
        pts_s = resample_polyline(pts_s, 0.80)
    n = len(pts_s)
    if n < 3:
        return None

    # Robust outward normals and push stations off live asphalt
    out0 = robust_outward_normals(scene, pts_s)
    pts_adj = []
    max_push_used = 0.0
    for i in range(n):
        px, pz = pts_s[i]
        ox, oz = out0[i][0], out0[i][1]
        x, z, dp = push_off_asphalt(scene, px, pz, ox, oz, min_clear=0.075, max_push=0.90)
        max_push_used = max(max_push_used, dp)
        pts_adj.append((x, z))
    out3 = robust_outward_normals(scene, pts_adj)
    n = len(pts_adj)
    pts_np = np.array(pts_adj, dtype=np.float64)
    s_in = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(pts_np[:, 0]), np.diff(pts_np[:, 1])))])
    if closed:
        s_in = np.concatenate([s_in, [s_in[-1] + math.hypot(pts_np[0, 0] - pts_np[-1, 0], pts_np[0, 1] - pts_np[-1, 1])]])

    # Sample exact FSB road elevation and kerb reference band
    road = np.zeros(n)
    kraw = np.zeros(n)
    for i, (x, z) in enumerate(pts_adj):
        ip, inx = max(0, i - 1), min(n - 1, i + 1)
        tx = pts_adj[inx][0] - pts_adj[ip][0]
        tz = pts_adj[inx][1] - pts_adj[ip][1]
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl
        tz /= tl
        ox, oz = out3[i][0], out3[i][1]
        yr, _ = _nearest_asphalt_y(scene, x, z, 3.0)
        h0 = float(scene.fsb.hgt_at(x, z))
        if yr is None:
            yr = h0
        yr = min(max(yr, h0 - 0.6), h0 + 1.0)
        road[i] = yr
        kv = []
        for d in (0.02, 0.08, 0.15, 0.22):
            for t in (-0.14, 0.0, 0.14):
                px, pz = x + ox * d + tx * t, z + oz * d + tz * t
                hs = [y for m, y in _exact_fsb_hits(scene, px, pz) if m != 0]
                if hs:
                    kv.append(max(hs))
        kraw[i] = float(np.median(kv)) if kv else (yr + 0.12)

    yroad = _smooth_road_base(s_in, road)

    # Smoothed kerb reference (relative to road) clipped to realistic 12-15 cm German kerb delta
    raw_d = kraw - yroad
    kd = np.clip(raw_d, 0.088, 0.130)
    if n >= 5:
        km = kd.copy()
        for i in range(1, n - 1):
            km[i] = float(np.median(kd[i - 1 : i + 2]))
        kd = km
    ks0 = yroad + rcs._gaussian_smooth_arc(s_in, kd, 2.4)

    # Tube projection: y in [ks0+0.025, ks0+0.035] and >= road+0.122; anti-wave fine curvature <= 0.015
    floor = np.maximum(ks0 + 0.025, yroad + 0.122)
    ceil = np.maximum(ks0 + 0.035, floor)
    y_top = 0.5 * (floor + ceil)
    sig = 1.6
    for it in range(220):
        yn = rcs._gaussian_smooth_arc(s_in, y_top, sig)
        yn = rcs._savitzky_golay_5(s_in, yn, passes=2)
        yn = np.minimum(np.maximum(yn, floor), ceil)
        delta = float(np.max(np.abs(yn - y_top)))
        y_top = yn
        if delta < 5e-5 and it > 8:
            break
    # Guarantee strict curvature bound by gentle smoothing while staying in tube
    for _ in range(30):
        c1, cf, st = _measure_curb_profile(s_in, y_top)
        if c1 <= 0.0130 and cf <= 0.0145 and st <= 0.035:
            break
        sig = min(8.0, sig * 1.12)
        yn = rcs._gaussian_smooth_arc(s_in, y_top, sig)
        yn = rcs._savitzky_golay_5(s_in, yn, passes=2)
        y_top = np.minimum(np.maximum(yn, floor), ceil)
    max_curv_1m, max_curv_fine, max_step_1m = _measure_curb_profile(s_in, y_top)
    min_gap = float(np.min(y_top - ks0))
    max_gap = float(np.max(y_top - ks0))
    max_curb_h = float(np.max(y_top - yroad))
    # Recompute exact kerb/ground widths using the finalized top
    p_xz = pts_np
    out_pts = []
    for i in range(n):
        ip, inx = max(0, i - 1), min(n - 1, i + 1)
        tx = float(pts_np[inx, 0] - pts_np[ip, 0])
        tz = float(pts_np[inx, 1] - pts_np[ip, 1])
        tl = math.hypot(tx, tz) or 1.0
        out_pts.append((tx / tl, tz / tl, out3[i][0], out3[i][1]))
    y_road = y_top - 0.132

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max(max_curv_fine, 0.0001),
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": y_top - 0.132,
        "y_top": y_top,
    })
    TELEMETRY["kerb_profiles"].append({
        "name": name,
        "parent": parent_id,
        "len_m": round(float(s_in[-1]), 1),
        "pts": int(len(p_xz)),
        "foot_w": round(foot_w, 2),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_curv_fine": round(max_curv_fine, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
        "max_curb_h_m": round(max_curb_h, 4),
        "push_off_asphalt_max_m": round(max_push_used, 2),
    })

    curb_w = 0.16
    curb_h_mat = "granite_de"
    paver_mat = "PavingGreyDE"
    n2 = len(p_xz)

    # Local FSB outer ground band for buried outer skirt
    raw_ground_foot = np.zeros(n2)
    for i in range(n2):
        x, z = float(p_xz[i, 0]), float(p_xz[i, 1])
        tx, tz, ox, oz = out_pts[i]
        gv = []
        for d in (0.18, 0.16 + foot_w * 0.5, 0.16 + foot_w):
            for t in (-0.18, 0.0, 0.18):
                gv.append(_exact_fsb_surface(scene, x + ox * d + tx * t, z + oz * d + tz * t))
        # Use minimum outer-band ground minus skirt depth for guaranteed buried outer skirt
        raw_ground_foot[i] = min(gv) - 0.02

    def pt_w(i, d, y):
        x, z = float(p_xz[i, 0]), float(p_xz[i, 1])
        tx, tz, ox, oz = out_pts[i]
        return (x + ox * d, float(y), z + oz * d)

    curb_in_top, curb_out_top, curb_in_bot = [], [], []
    sw_out_top, sw_out_bot = [], []
    for i in range(n2):
        yt = float(y_top[i])
        yb_in = min(float(y_road[i]) - 0.28, float(ks0[i]) - 0.32)
        yb_out = float(raw_ground_foot[i]) - 0.28
        curb_in_top.append(pt_w(i, 0.0, yt))
        curb_out_top.append(pt_w(i, curb_w, yt))
        curb_in_bot.append(pt_w(i, 0.0, yb_in))
        sw_out_top.append(pt_w(i, curb_w + foot_w, yt + 0.012))
        sw_out_bot.append(pt_w(i, curb_w + foot_w, yb_out))

    def emit_strip(a_pts, b_pts, mat, force_up=True, uv_m=2.0):
        for i in range(n2 - 1):
            a0, a1 = a_pts[i], a_pts[i + 1]
            b0, b1 = b_pts[i], b_pts[i + 1]
            for p in (a0, a1, b0, b1):
                if is_asphalt(scene.fsb, p[0], p[2]):
                    raise RuntimeError(f"Curb {name} vertex on live asphalt at ({p[0]:.2f},{p[2]:.2f})")
            w_m = math.hypot(b0[0] - a0[0], b0[2] - a0[2]) / uv_m
            dl = math.hypot(scene.to_local(*a1)[0] - scene.to_local(*a0)[0], scene.to_local(*a1)[1] - scene.to_local(*a0)[1]) / uv_m
            if force_up:
                locs = [scene.to_local(*p) for p in (a0, a1, b1, b0)]
                e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
                e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
                if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                    pts_l = locs
                    uvs = [(0, 0), (0, dl), (w_m, dl), (w_m, 0)]
                else:
                    pts_l = (locs[0], locs[3], locs[2], locs[1])
                    uvs = [(0, 0), (w_m, 0), (w_m, dl), (0, dl)]
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)

    emit_strip(curb_in_top, curb_out_top, curb_h_mat)
    # Road-side curb riser oriented toward road (-outward)
    for i in range(n2 - 1):
        tx, tz, ox, oz = out_pts[i]
        p0w, p1w, p2w, p3w = curb_in_top[i], curb_in_top[i + 1], curb_in_bot[i + 1], curb_in_bot[i]
        locs = [scene.to_local(*p) for p in (p0w, p1w, p2w, p3w)]
        out_l = (-ox, oz)
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        dl = math.hypot(locs[1][0] - locs[0][0], locs[1][1] - locs[0][1]) / 2.0
        hh = abs(locs[0][2] - locs[3][2]) / 2.0
        if nx * out_l[0] + ny * out_l[1] >= 0.0:
            pts_l = locs
            uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pts_l = (locs[0], locs[3], locs[2], locs[1])
            uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], curb_h_mat, uvs=uvs, smooth=False)

    if foot_w > 0.05:
        emit_strip(curb_out_top, sw_out_top, paver_mat)
        for i in range(n2 - 1):
            tx, tz, ox, oz = out_pts[i]
            p0w, p1w, p2w, p3w = sw_out_top[i], sw_out_top[i + 1], sw_out_bot[i + 1], sw_out_bot[i]
            locs = [scene.to_local(*p) for p in (p0w, p1w, p2w, p3w)]
            out_l = (ox, -oz)
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            dl = math.hypot(locs[1][0] - locs[0][0], locs[1][1] - locs[0][1]) / 2.0
            hh = abs(locs[0][2] - locs[3][2]) / 2.0
            if nx * out_l[0] + ny * out_l[1] >= 0.0:
                pts_l = locs
                uvs = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
            else:
                pts_l = (locs[0], locs[3], locs[2], locs[1])
                uvs = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], paver_mat, uvs=uvs, smooth=False)

    # End caps for open runs
    if not closed:
        for end_i, sgn_t in ((0, -1.0), (n2 - 1, 1.0)):
            tx, tz, ox, oz = out_pts[end_i]
            out_w = (-tx * sgn_t, -tz * sgn_t)
            p_a = curb_in_top[end_i]
            p_c = sw_out_top[end_i] if foot_w > 0.05 else curb_out_top[end_i]
            yb = min(curb_in_bot[end_i][1], sw_out_bot[end_i][1]) if foot_w > 0.05 else curb_in_bot[end_i][1]
            p_a_b = (p_a[0], yb, p_a[2])
            p_c_b = (p_c[0], yb, p_c[2])
            locs = [scene.to_local(*p) for p in (p_a, p_c, p_c_b, p_a_b)]
            expect = (out_w[0], -out_w[1], 0.0)
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if nx * expect[0] + ny * expect[1] >= 0.0:
                pts_l = locs
            else:
                pts_l = (locs[0], locs[3], locs[2], locs[1])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], paver_mat,
                                uvs=[(0, 0), (1, 0), (1, 0.5), (0, 0.5)], smooth=False)

    return {
        "id": name,
        "parent_id": parent_id,
        "run_key": parent_id if name == parent_id else f"{parent_id}#{name}",
        "closed": closed,
        "foot_w": foot_w,
        "pts": [[round(float(p_xz[i, 0]), 3), round(float(p_xz[i, 1]), 3)] for i in range(n2)],
        "out": [[round(out_pts[i][2], 4), round(out_pts[i][3], 4)] for i in range(n2)],
        "y_top": [round(float(v), 3) for v in y_top],
        "y_road": [round(float(v), 3) for v in y_road],
        "s": [round(float(v), 3) for v in s_in],
    }


# ==============================================================================
# 3. Architectural detail helpers (doors, garages, chimneys, gutters)
# ==============================================================================

def add_chimney(scene, bld, cx, cz, width=0.60, depth=0.48, above_ridge=1.05, mat="concrete_conc"):
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.70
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
        if fnx * out_vec[0] + fny * out_vec[1] + fnz * out_vec[2] >= 0:
            pl = (a0, b0, b1, a1)
        else:
            pl = (a0, a1, b1, b0)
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
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.38, 0.09, "roof_clay_de", segs=8, cap_top=True)


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True):
    fr = bld._resolve_face(face)
    L = fr["L"]
    u_c = max(width * 0.5 + 0.25, min(L - width * 0.5 - 0.25, float(center_u)))
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.18
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, -0.02, 0.09, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.18, -0.02, 0.11, "granite_de")
    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, -rec + 0.01, door_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, -rec + 0.01, -rec + 0.045, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.08, y0 + 0.92, y0 + 1.16, -rec + 0.02, -rec + 0.09, "GalvSteelDE")
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -rec + 0.015, "THA7WindowAtlasDE")
        _emit_face_box(scene, fr, side_u0 - 0.03, side_u0 + 0.02, y0, y1, -rec, 0.03, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.03, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u0 + 0.04, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u1 - 0.04, u1, y0, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, -rec, 0.03, frame_mat)
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.04, y0 + 0.045, -rec - 0.02, 0.24, "granite_de")
    # Grounded hillside entry steps descending outward to actual local FSB terrain
    gx0 = fr["p0"][0] + fr["ux"] * u_c
    gz0 = fr["p0"][1] + fr["uz"] * u_c
    g_far = sample_ground_y(scene.fsb, gx0 + fr["nx"] * 1.6, gz0 + fr["nz"] * 1.6)
    g_near = sample_ground_y(scene.fsb, gx0 + fr["nx"] * 0.4, gz0 + fr["nz"] * 0.4)
    g_loc = min(g_far, g_near)
    drop = max(0.10, y0 - g_loc)
    n_steps = max(2, min(6, int(math.ceil(drop / 0.20))))
    step_run = 0.28
    rise = drop / n_steps
    for step_i in range(n_steps):
        d0 = 0.06 + step_i * step_run
        d1 = d0 + step_run + (0.04 if step_i == n_steps - 1 else 0.0)
        top_y = y0 - (step_i + 1) * rise + 0.02
        bot_y = min(g_loc - 0.40, g_far - 0.35)
        _emit_face_box(scene, fr, u0 - 0.18 - 0.05 * (n_steps - 1 - step_i), u1 + 0.18 + 0.05 * (n_steps - 1 - step_i),
                       bot_y, top_y, d0, d1, "granite_de")
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.03, bu + 0.03, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    return u_c


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    fr = bld._resolve_face(face)
    L = fr["L"]
    u_c = max(width * 0.5 + 0.35, min(L - width * 0.5 - 0.35, float(center_u)))
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    y_embed = float(getattr(bld, "ground_y_min", y0 - 0.6)) - 0.35
    y_jamb_bot = min(y0 - 0.05, y_embed)
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y_jamb_bot, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec - 0.012, -rec + 0.006, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec - 0.01, -rec + 0.02, "GalvSteelDE")
    for st_u0, st_u1 in ((u0 + 0.04, u0 + 0.12), (u1 - 0.12, u1 - 0.04)):
        _emit_face_box(scene, fr, st_u0, st_u1, y_jamb_bot, y1 - 0.02, -rec - 0.02, -rec + 0.012, "GalvSteelDE")
    # Grounded sloped concrete driveway apron from garage threshold down to local terrain
    gx0 = fr["p0"][0] + fr["ux"] * u_c
    gz0 = fr["p0"][1] + fr["uz"] * u_c
    d_ramp = 2.6
    y_out = sample_ground_y(scene.fsb, gx0 + fr["nx"] * d_ramp, gz0 + fr["nz"] * d_ramp) + 0.04
    y_in = y0 - 0.02
    y_bot = min(y_out, y0 - 1.2) - 0.35
    # top surface sloped quad
    p0 = scene.to_local(*_face_pt(fr, u0 - 0.20, y_in, 0.02))
    p1 = scene.to_local(*_face_pt(fr, u1 + 0.20, y_in, 0.02))
    p2 = scene.to_local(*_face_pt(fr, u1 + 0.28, y_out, d_ramp))
    p3 = scene.to_local(*_face_pt(fr, u0 - 0.28, y_out, d_ramp))
    e1 = (p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2])
    e2 = (p3[0]-p0[0], p3[1]-p0[1], p3[2]-p0[2])
    nx = e1[1]*e2[2]-e1[2]*e2[1]; ny = e1[2]*e2[0]-e1[0]*e2[2]
    pl = (p0, p1, p2, p3) if ny >= 0.0 else (p0, p3, p2, p1)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], "concrete_conc",
                        uvs=[(0, 0), (1.6, 0), (1.6, 1.4), (0, 1.4)], smooth=False)
    # buried front toe + side cheeks
    tb = scene.to_local(*_face_pt(fr, u0 - 0.28, y_bot, d_ramp))
    tc = scene.to_local(*_face_pt(fr, u1 + 0.28, y_bot, d_ramp))
    for a, b, c, d in ((p3, p2, tc, tb), (p0, tb, scene.to_local(*_face_pt(fr, u0 - 0.20, y_bot, 0.02)), scene.to_local(*_face_pt(fr, u0 - 0.20, y_in, 0.02))) if False else (p0, p3, tb, scene.to_local(*_face_pt(fr, u0 - 0.20, y_bot, 0.02)))):
        q = [a, b, c, d]
        ee1 = (q[1][0]-q[0][0], q[1][1]-q[0][1], q[1][2]-q[0][2])
        ee2 = (q[2][0]-q[0][0], q[2][1]-q[0][1], q[2][2]-q[0][2])
        fn = (ee1[1]*ee2[2]-ee1[2]*ee2[1], ee1[2]*ee2[0]-ee1[0]*ee2[2], ee1[0]*ee2[1]-ee1[1]*ee2[0])
        cx = 0.5*(q[0][0]+q[2][0]) - 0.5*(p0[0]+p2[0]); cy = 0.5*(q[0][1]+q[2][1]) - 0.5*(p0[1]+p2[1]); cz = 0.5*(q[0][2]+q[2][2]) - 0.5*(p0[2]+p2[2])
        ptsq = q if (fn[0]*cx + fn[1]*cy + fn[2]*cz) >= 0.0 else (q[0], q[3], q[2], q[1])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in ptsq], "concrete_conc",
                            uvs=[(0, 0), (1.2, 0), (1.2, 0.6), (0, 0.6)], smooth=False)
    # right side cheek
    q = [p1, scene.to_local(*_face_pt(fr, u1 + 0.20, y_bot, 0.02)), tc, p2]
    ee1 = (q[1][0]-q[0][0], q[1][1]-q[0][1], q[1][2]-q[0][2])
    ee2 = (q[2][0]-q[0][0], q[2][1]-q[0][1], q[2][2]-q[0][2])
    fn = (ee1[1]*ee2[2]-ee1[2]*ee2[1], ee1[2]*ee2[0]-ee1[0]*ee2[2], ee1[0]*ee2[1]-ee1[1]*ee2[0])
    cx = 0.5*(q[0][0]+q[2][0]) - 0.5*(p0[0]+p2[0]); cy = 0.5*(q[0][1]+q[2][1]) - 0.5*(p0[1]+p2[1]); cz = 0.5*(q[0][2]+q[2][2]) - 0.5*(p0[2]+p2[2])
    ptsq = q if (fn[0]*cx + fn[1]*cy + fn[2]*cz) >= 0.0 else (q[0], q[3], q[2], q[1])
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in ptsq], "concrete_conc",
                        uvs=[(0, 0), (1.2, 0), (1.2, 0.6), (0, 0.6)], smooth=False)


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


def compute_mapkit_gmin(fsb, corners, cx, cz):
    gmin = float(footprint_min_ground_y(fsb, cx, cz, footprint_r=1.0))
    pts = list(corners) + [(cx, cz)]
    for i in range(len(corners)):
        a = corners[i]
        b = corners[(i + 1) % len(corners)]
        pts.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    for px, pz in pts:
        gy = float(footprint_min_ground_y(fsb, px, pz, footprint_r=0.8))
        if gy < gmin:
            gmin = gy
    return gmin


def build_house(scene, h):
    x0, x1, z0, z1 = [float(v) for v in h["rect"]]
    fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    corners = fp
    gmin = compute_mapkit_gmin(scene.fsb, corners, cx, cz)
    samp_gs = [(cx, cz)]
    for i in range(4):
        a, b = fp[i], fp[(i + 1) % 4]
        samp_gs.append(a)
        samp_gs.append((0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    max_h = max(float(sample_ground_y(scene.fsb, float(px), float(pz))) for px, pz in samp_gs)
    plinth_h = max(0.80, round(max_h + 0.12 - gmin, 2))
    bld = scene.add_building(
        fp, floors=int(h["floors"]), floor_h=float(h["floor_h"]), roof=h["roof"],
        roof_mat=h["roof_mat"], wall_mat=h["wall_mat"], plinth_h=plinth_h,
        mask=True, collider=True, name=h["name"],
    )
    floors = int(h["floors"])
    upper = list(range(1, floors))
    front = h["front_face"]
    style_front = h.get("front_style", "casement_de")
    if upper:
        bld.add_window_grid(front, floors=upper, bays=int(h["upper_bays"]), style=style_front, recess=0.10)
    if int(h.get("ground_bays", 2)) >= 2:
        bld.add_window_grid(front, floors=[0], bays=int(h["ground_bays"]), style="casement_de", recess=0.10)
    garage = h.get("garage")
    for fn in ("S", "N", "E", "W"):
        if fn == front:
            continue
        bays = int(h["side_bays"]) if fn in ("E", "W") else max(2, int(h.get("back_upper_bays", 2)))
        if garage is not None and garage["face"] == fn:
            if upper:
                bld.add_window_grid(fn, floors=upper, bays=bays, style="casement_de", recess=0.10)
        else:
            bld.add_window_grid(fn, floors=list(range(floors)), bays=bays, style="casement_de", recess=0.10)
    stair = h.get("stair")
    if stair is not None:
        fr_s = bld._resolve_face(stair["face"])
        su = fr_s["L"] * float(stair.get("u_frac", 0.5))
        bld.add_stairwell_bay(stair["face"], center_u=su, width=float(stair.get("width", 2.25)),
                              top=stair.get("top", "semicircular_arch"), grid=(3, 8))
    balc = h.get("balcony")
    if balc is not None:
        bld.add_balcony_stack(balc["face"], bay_indices=list(balc["bay_indices"]),
                              floors=list(balc["floors"]), depth=float(balc.get("depth", 1.0)),
                              style=balc.get("style", "chamfered_concrete"),
                              parapet_h=float(balc.get("parapet_h", 1.0)), flowers=balc.get("flowers", "lush"))
    if garage is not None:
        add_recessed_garage_door(scene, bld, garage["face"], garage["u"],
                                 width=float(garage.get("width", 2.55)), height=float(garage.get("height", 2.15)))
    door_u = float(h.get("door_u", bld.faces[front]["L"] * 0.5))
    door_u_used = add_recessed_entry_door(scene, bld, front, door_u, with_canopy=h.get("door_canopy", True))
    add_compact_gutter(scene, bld, faces=tuple(h.get("gutter", ("S", "N"))))
    if h["roof"] in ("gable", "hip"):
        cf = h.get("chim_frac", [0.5, 0.5])
        add_chimney(scene, bld, x0 + (x1 - x0) * cf[0], z0 + (z1 - z0) * cf[1], mat="concrete_conc")
    fr_front = bld._resolve_face(front)
    door_pt = _face_pt(fr_front, door_u_used, bld.plinth_top_y, 0.02)
    TELEMETRY["houses"].append({
        "name": h["name"], "rect": h["rect"], "plinth_h": plinth_h,
        "gmin": round(gmin, 3), "plinth_top_y": round(bld.plinth_top_y, 3),
        "eave_y": round(bld.eave_y, 3), "roof_h": round(bld.roof_h, 3),
        "front_face": front, "door_xz": [round(door_pt[0], 2), round(door_pt[2], 2)],
    })
    return bld, door_pt, gmin


# ==============================================================================
# 4. Walkways, stairs, retaining walls, hedges, fences, gullies, ramps
# ==============================================================================

def add_paver_path(scene, center_pts, width=1.05, mat="PavingGreyDE", step=0.55, skirt=0.22, name="walk"):
    """Continuous sloped ground-hugging paver path strip with segmented skirts (zero floating mats)."""
    dense = resample_polyline([tuple(map(float, p[:2])) for p in center_pts], step)
    n = len(dense)
    if n < 2:
        return
    normals = []
    for i in range(n):
        ip, inx = max(0, i - 1), min(n - 1, i + 1)
        tx = dense[inx][0] - dense[ip][0]
        tz = dense[inx][1] - dense[ip][1]
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl))
    hw = 0.5 * width
    # Sample ground elevations along left/center/right
    L_g, C_g, R_g = [], [], []
    for i, (x, z) in enumerate(dense):
        nx, nz = normals[i]
        for t in (-hw, -hw * 0.5, 0.0, hw * 0.5, hw):
            px, pz = x + nx * t, z + nz * t
            if is_asphalt(scene.fsb, px, pz):
                raise RuntimeError(f"Walkway {name} on asphalt at ({px:.2f},{pz:.2f})")
        lx, lz = x + nx * hw, z + nz * hw
        rx, rz = x - nx * hw, z - nz * hw
        L_g.append((lx, sample_ground_y(scene.fsb, lx, lz), lz))
        C_g.append((x, sample_ground_y(scene.fsb, x, z), z))
        R_g.append((rx, sample_ground_y(scene.fsb, rx, rz), rz))
    L_y = [p[1] for p in L_g]
    C_y = [p[1] for p in C_g]
    R_y = [p[1] for p in R_g]

    def top_pt(i, side):
        if side == -1:
            x, gy, z = L_g[i]
        elif side == 0:
            x, gy, z = C_g[i]
        else:
            x, gy, z = R_g[i]
        # Smooth majorized path elevation following terrain linearly (no floating mats)
        return (x, gy + 0.022, z)

    seg_tris = []
    for i in range(n - 1):
        la, ca, ra = top_pt(i, -1), top_pt(i, 0), top_pt(i, 1)
        lb, cb, rb = top_pt(i + 1, -1), top_pt(i + 1, 0), top_pt(i + 1, 1)
        for a, b, c, d in ((la, ca, cb, lb), (ca, ra, rb, cb)):
            locs = [scene.to_local(*p) for p in (a, b, c, d)]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
            e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
            # force upward normal in local z (local z is up)
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            pts_l = locs if nz >= 0.0 else (locs[0], locs[3], locs[2], locs[1])
            uvs = [(0, 0), (width * 0.5 / 2.0, 0), (width * 0.5 / 2.0, step / 2.0), (0, step / 2.0)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], mat, uvs=uvs, smooth=False)
        # Left/right side skirts going down below local ground (per segment, buried)
        for side_a, side_b, nsign in ((la, lb, 1.0), (ra, rb, -1.0)):
            nx, nz = normals[i]
            xa, ya, za = side_a
            xb, yb, zb = side_b
            da = (xa, ya - max(0.28, skirt + 0.10), za)
            db = (xb, yb - max(0.28, skirt + 0.10), zb)
            locs = [scene.to_local(*p) for p in (side_a, side_b, db, da)]
            out_l = (nx * nsign, -nz * nsign)
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
            e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            pts_l = locs if (fnx * out_l[0] + fny * out_l[1]) >= 0.0 else (locs[0], locs[3], locs[2], locs[1])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], mat,
                                uvs=[(0, 0), (step / 2.0, 0), (step / 2.0, 0.25), (0, 0.25)], smooth=False)
    TELEMETRY["walkways"].append({"name": name, "pts": [[round(x, 2), round(z, 2)] for x, z in dense]})
    return


def add_garden_stairs(scene, p_top, p_bot, width=1.10, step_run=0.42, name="stairs"):
    """Grounded hillside stair flight between two world XZ points (p_top -> p_bot)."""
    x0, z0 = float(p_top[0]), float(p_top[1])
    x1, z1 = float(p_bot[0]), float(p_bot[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.8:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    hw = 0.5 * width
    y_top = sample_ground_y(scene.fsb, x0, z0) + 0.04
    y_bot = sample_ground_y(scene.fsb, x1, z1) + 0.03
    drop = y_top - y_bot
    n_steps = max(2, int(round(drop / 0.17)))
    rise = drop / n_steps
    run = L / n_steps
    mat = "granite_de"
    for i in range(n_steps):
        sx0 = i * run
        sx1 = min(L, (i + 1) * run + 0.03)
        sy = y_top - i * rise
        yb = sy - rise - 0.45
        # 4 corners of tread
        c = [
            (x0 + ux * sx0 + nx * hw, sy, z0 + uz * sx0 + nz * hw),
            (x0 + ux * sx1 + nx * hw, sy, z0 + uz * sx1 + nz * hw),
            (x0 + ux * sx1 - nx * hw, sy, z0 + uz * sx1 - nz * hw),
            (x0 + ux * sx0 - nx * hw, sy, z0 + uz * sx0 - nz * hw),
        ]
        # tread top quad
        locs = [scene.to_local(*p) for p in c]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts_l = locs
        else:
            pts_l = (locs[0], locs[3], locs[2], locs[1])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], mat,
                            uvs=[(0, 0), (0.6, 0), (0.6, 0.3), (0, 0.3)], smooth=False)
        # riser at front edge sx0 facing uphill (-u)
        b0w = (c[0][0], sy - rise, c[0][2])
        b3w = (c[3][0], sy - rise, c[3][2])
        emit_quad_oriented(scene, c[0], c[3], b3w, b0w, mat, (ux, -uz, 0.0),
                           uvs=[(0, 0), (width / 2, 0), (width / 2, 0.25), (0, 0.25)])
        # side cheek faces (merge buried to yb)
        for sgn, pair in ((1.0, (c[0], c[1])), (-1.0, (c[3], c[2]))):
            side_out = (nx * sgn, -nz * sgn)
            p_a, p_b = pair
            p_a_b = (p_a[0], yb, p_a[2])
            p_b_b = (p_b[0], yb, p_b[2])
            emit_quad_oriented(scene, p_a, p_b, p_b_b, p_a_b, mat, (side_out[0], side_out[1], 0.0),
                               uvs=[(0, 0), (run / 2, 0), (run / 2, 0.8), (0, 0.8)])
    # Bottom landing apron grounded into terrain (prevents floating stair foot)
    lx0, lz0 = x1 - ux * 0.05, z1 - uz * 0.05
    lx1, lz1 = x1 + ux * 0.45, z1 + uz * 0.45
    lc = [
        (lx0 + nx * hw, y_bot + 0.01, lz0 + nz * hw),
        (lx1 + nx * hw, y_bot - 0.02, lz1 + nz * hw),
        (lx1 - nx * hw, y_bot - 0.02, lz1 - nz * hw),
        (lx0 - nx * hw, y_bot + 0.01, lz0 - nz * hw),
    ]
    ll = [scene.to_local(*p) for p in lc]
    ee1 = (ll[1][0] - ll[0][0], ll[1][1] - ll[0][1])
    ee2 = (ll[3][0] - ll[0][0], ll[3][1] - ll[0][1])
    lp = ll if (ee1[0] * ee2[1] - ee1[1] * ee2[0]) >= 0.0 else (ll[0], ll[3], ll[2], ll[1])
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lp], mat, uvs=[(0, 0), (0.4, 0), (0.4, 0.5), (0, 0.5)], smooth=False)
    TELEMETRY["walkways"].append({"name": name, "stairs": True, "steps": n_steps,
                                  "drop": round(drop, 2), "pts": [[round(x0, 2), round(z0, 2)], [round(x1, 2), round(z1, 2)]]})


def add_retaining_wall_ribbon(scene, x_start, x_end, z_center, thickness=0.46, name="wall"):
    """Continuous smooth sandstone retaining wall along X at z_center with granite coping."""
    step = 1.0
    xs = np.arange(x_start, x_end + 1e-6, step)
    n = len(xs)
    hw = 0.5 * thickness
    raw_top = np.zeros(n)
    raw_bot = np.zeros(n)
    for i, x in enumerate(xs):
        # north/plateau side z_center - 0.9 .. -0.1 ; south/slope side z_center + 0.1 .. +1.2
        north = []
        south = []
        for dz in (-0.85, -0.45, -0.15, 0.0):
            north.append(sample_ground_y(scene.fsb, float(x), z_center + dz))
        for dz in (0.0, 0.35, 0.75, 1.15):
            south.append(sample_ground_y(scene.fsb, float(x), z_center + dz))
        raw_top[i] = max(north)
        raw_bot[i] = min(south + north)
    s_acc = np.arange(n, dtype=np.float64) * step
    y_top = smooth_series(s_acc, raw_top + 0.16, 3.0)
    y_top = np.maximum(y_top, raw_top + 0.08)
    y_bot = np.minimum(smooth_series(s_acc, raw_bot - 0.35, 2.0), raw_bot - 0.25)

    def emit_face(a0, a1, b0, b1, mat, expect, uvs):
        emit_quad_oriented(scene, a0, a1, b1, b0, mat, expect, uvs=uvs)

    for i in range(n - 1):
        x0, x1 = float(xs[i]), float(xs[i + 1])
        # validate all corners off asphalt
        for px, pz in ((x0, z_center - hw), (x1, z_center - hw), (x0, z_center + hw), (x1, z_center + hw)):
            if is_asphalt(scene.fsb, px, pz):
                raise RuntimeError(f"Retaining wall {name} on asphalt at ({px},{pz})")
        # North face (facing -Z north)
        emit_face((x0, float(y_bot[i]), z_center - hw), (x1, float(y_bot[i + 1]), z_center - hw),
                  (x0, float(y_top[i]), z_center - hw), (x1, float(y_top[i + 1]), z_center - hw),
                  "stone_wall_de", (0.0, 1.0, 0.0), [(0, 0), (0.5, 0), (0.5, 1.2), (0, 1.2)])
        # South face (facing +Z south)
        emit_face((x0, float(y_bot[i]), z_center + hw), (x1, float(y_bot[i + 1]), z_center + hw),
                  (x0, float(y_top[i]), z_center + hw), (x1, float(y_top[i + 1]), z_center + hw),
                  "stone_wall_de", (0.0, -1.0, 0.0), [(0, 0), (0.5, 0), (0.5, 1.2), (0, 1.2)])
        # Granite coping top strip
        emit_quad_oriented(scene,
                           (x0, float(y_top[i]) + 0.06, z_center - hw - 0.04),
                           (x1, float(y_top[i + 1]) + 0.06, z_center - hw - 0.04),
                           (x1, float(y_top[i + 1]) + 0.06, z_center + hw + 0.04),
                           (x0, float(y_top[i]) + 0.06, z_center + hw + 0.04),
                           "granite_de", (0.0, 0.0, 1.0),
                           uvs=[(0, 0), (0.5, 0), (0.5, 0.25), (0, 0.25)])
        # Front lip of coping (north + south)
        for dz, sgn in ((z_center - hw - 0.04, 1.0), (z_center + hw + 0.04, -1.0)):
            p0 = (x0, float(y_top[i]), dz)
            p1 = (x1, float(y_top[i + 1]), dz)
            p2 = (x1, float(y_top[i + 1]) + 0.06, dz)
            p3 = (x0, float(y_top[i]) + 0.06, dz)
            emit_quad_oriented(scene, p0, p1, p2, p3, "granite_de", (0.0, sgn, 0.0),
                               uvs=[(0, 0), (0.5, 0), (0.5, 0.04), (0, 0.04)])
    # End caps
    for xi, dirx in ((float(xs[0]), -1.0), (float(xs[-1]), 1.0)):
        idx = 0 if dirx < 0 else n - 1
        emit_quad_oriented(scene,
                           (xi, float(y_bot[idx]), z_center - hw),
                           (xi, float(y_bot[idx]), z_center + hw),
                           (xi, float(y_top[idx]), z_center + hw),
                           (xi, float(y_top[idx]), z_center - hw),
                           "stone_wall_de", (dirx, 0.0, 0.0),
                           uvs=[(0, 0), (0.5, 0), (0.5, 1.2), (0, 1.2)])
    # Collision boxes subdivided every ~15 m
    seg_len = 15.0
    nseg = max(1, int(math.ceil((x_end - x_start) / seg_len)))
    for k in range(nseg):
        xa = x_start + (x_end - x_start) * k / nseg
        xb = x_start + (x_end - x_start) * (k + 1) / nseg
        xm = 0.5 * (xa + xb)
        L = xb - xa
        # sample heights at xm
        t_idx = int(round((xm - x_start) / step))
        t_idx = max(0, min(n - 1, t_idx))
        yb = float(y_bot[t_idx])
        ht = float(y_top[t_idx]) - yb + 0.06
        ok_box = True
        rad = 0.0
        ca, sa = 1.0, 0.0
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                sx = xm + su * L
                sz = z_center + sv * thickness
                if is_asphalt(scene.fsb, sx, sz):
                    ok_box = False
        if ok_box:
            scene.register_collision_box(f"{scene.name}_{name}_{k:02d}", "wall",
                                         xm, z_center, L, thickness, 0.0, yb, ht)
    TELEMETRY["retaining_walls"].append({
        "name": name, "x": [x_start, x_end], "z": z_center,
        "top_range": [round(float(y_top.min()), 2), round(float(y_top.max()), 2)],
        "bot_range": [round(float(y_bot.min()), 2), round(float(y_bot.max()), 2)],
    })


def add_compact_hedge(scene, pts_xz, height=1.15, width=0.82, seed=42, spacing=1.15, name="hedge"):
    """Compact trimmed hedge: 4 alpha-MASK leaf card layers per station (2 sides + 1 cross + 1 crown),
    zero opaque cores, every card buried 0.35 m below the lowest local ground."""
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    spacing = min(float(spacing), 0.78)
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, z1 - z0)
        if seg_len < 1e-4:
            continue
        n_st = max(1, int(math.ceil(seg_len / spacing)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, wx, wz):
                raise RuntimeError(f"Hedge {name} on asphalt ({wx},{wz})")
            gy = sample_ground_y(scene.fsb, wx, wz)
            gmin = gy
            for ox in (-0.75, -0.375, 0.0, 0.375, 0.75):
                for oz in (-0.75, -0.375, 0.0, 0.375, 0.75):
                    gmin = min(gmin, float(sample_ground_y(scene.fsb, wx + ox, wz + oz)))
            samples.append((wx, wz, gy, gmin))
    if len(samples) < 2:
        return
    n_s = len(samples)

    def add_vertical_card(px, y_bot, y_top, pz, dir_local, half_u, mat_c):
        py_c = 0.5 * (y_bot + y_top)
        hv = 0.5 * (y_top - y_bot)
        ux_l, uy_l = dir_local
        scene.add_foliage_card(scene.to_local(px, py_c, pz),
                               (ux_l, uy_l, 0.0), (0.0, 0.0, 1.0),
                               half_u, hv, mat_name=mat_c)

    half_u_side = max(0.44, 0.64 * spacing)
    for idx, (wx, wz, gy, gmin) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        # Local horizontal (X East, Y North=-Z South) directions
        tan_l = (ux, -uz)
        nor_l = (nx, -nz)
        y_bot = gmin - 0.35
        y_top = gy + height + 0.03
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.86 + rng.uniform(-0.02, 0.02))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            ang = rng.uniform(-0.14, 0.14)
            ca, sa = math.cos(ang), math.sin(ang)
            dir_l = (tan_l[0] * ca - tan_l[1] * sa, tan_l[0] * sa + tan_l[1] * ca)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 2 == 0) else "BotanicalLeafDarkDE"
            add_vertical_card(px, y_bot, y_top, pz, dir_l, half_u_side, mat_c)
        # Internal perpendicular cross card
        px = wx + nx * rng.uniform(-0.02, 0.02)
        pz = wz + nz * rng.uniform(-0.02, 0.02)
        ang = rng.uniform(-0.12, 0.12)
        ca, sa = math.cos(ang), math.sin(ang)
        dir_l = (nor_l[0] * ca - nor_l[1] * sa, nor_l[0] * sa + nor_l[1] * ca)
        add_vertical_card(px, y_bot, y_top, pz, dir_l,
                          max(0.32, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
        # Second grounded diagonal cross card (adds crown density without horizontal floaters)
        ang2 = 0.785398 + rng.uniform(-0.18, 0.18)
        c2, s2 = math.cos(ang2), math.sin(ang2)
        dir2 = (tan_l[0] * c2 - nor_l[1] * s2 if False else (tan_l[0] * c2 - tan_l[1] * s2 + nor_l[0] * s2 * 0.0),
                tan_l[0] * s2 + tan_l[1] * c2)
        # diagonal between tangent and normal
        dg = (tan_l[0] + nor_l[0], tan_l[1] + nor_l[1])
        dl = math.hypot(dg[0], dg[1]) or 1.0
        add_vertical_card(px, y_bot, y_top + 0.02, pz, (dg[0] / dl, dg[1] / dl),
                          max(0.30, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
    # End caps: single full-height upright card per end
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy, gmin = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        ex = wx + ux * sgn * 0.06
        ez = wz + uz * sgn * 0.06
        add_vertical_card(ex, gmin - 0.35, gy + height + 0.03, ez, (nx, -nz),
                          max(0.32, 0.5 * width * 0.72),
                          "BotanicalLeafMaskDE")
    TELEMETRY["hedges"].append({"name": name, "height": height, "width": width, "stations": n_s, "card_only": True})


def add_yard_fence(scene, pts_xz, height=1.45, style="wood_vert", mat="GardenWoodDE", name="fence"):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.3:
            continue
        ux, uz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -uz, ux
        n_bay = max(1, int(math.ceil(L / 2.0)))
        for b in range(n_bay):
            t0 = b / n_bay
            t1 = (b + 1) / n_bay
            bx0, bz0 = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
            bx1, bz1 = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
            seg_l = math.hypot(bx1 - bx0, bz1 - bz0)
            gs = []
            for tt in (0.0, 0.25, 0.5, 0.75, 1.0):
                px = bx0 + (bx1 - bx0) * tt
                pz = bz0 + (bz1 - bz0) * tt
                if is_asphalt(scene.fsb, px, pz):
                    raise RuntimeError(f"Fence {name} on asphalt at ({px},{pz})")
                gs.append(sample_ground_y(scene.fsb, px, pz))
            gmin, gmax = min(gs), max(gs)
            yb = gmin - 0.32
            yt = gmax + height
            post_w = 0.09
            # Post at bay start grounded
            px0 = (bx0 + nx * post_w * 0.5, bz0 + nz * post_w * 0.5)
            px1 = (bx0 - nx * post_w * 0.5, bz0 - nz * post_w * 0.5)
            # helper oriented box along bay
            def box_seg(t_a, t_b, y_a, y_b, half_w, mat_b):
                ax = bx0 + (bx1 - bx0) * t_a
                az = bz0 + (bz1 - bz0) * t_a
                bx = bx0 + (bx1 - bx0) * t_b
                bz = bz0 + (bz1 - bz0) * t_b
                # 4 corners in XZ
                ca = [(ax + nx * half_w, az + nz * half_w), (bx + nx * half_w, bz + nz * half_w),
                      (bx - nx * half_w, bz - nz * half_w), (ax - nx * half_w, az - nz * half_w)]
                y_lo, y_hi = min(y_a, y_b), max(y_a, y_b)
                if y_hi - y_lo < 1e-3:
                    return
                # vertical faces (2 visible faces + ends) + top
                for k in range(4):
                    pa = ca[k]
                    pb = ca[(k + 1) % 4]
                    p0 = (pa[0], y_lo, pa[1])
                    p1 = (pb[0], y_lo, pb[1])
                    p2 = (pb[0], y_hi, pb[1])
                    p3 = (pa[0], y_hi, pa[1])
                    # outward normal approx from center
                    cx_b = 0.5 * (ax + bx)
                    cz_b = 0.5 * (az + bz)
                    mx = 0.5 * (pa[0] + pb[0])
                    mz = 0.5 * (pa[1] + pb[1])
                    ex = mx - cx_b
                    ez = mz - cz_b
                    emit_quad_oriented(scene, p0, p1, p2, p3, mat_b, (ex, -ez, 0.0),
                                       uvs=[(0, 0), (seg_l / 2, 0), (seg_l / 2, (y_hi - y_lo) / 2), (0, (y_hi - y_lo) / 2)])
                # top cap
                emit_quad_oriented(scene, (ca[0][0], y_hi, ca[0][1]), (ca[1][0], y_hi, ca[1][1]),
                                   (ca[2][0], y_hi, ca[2][1]), (ca[3][0], y_hi, ca[3][1]),
                                   mat_b, (0.0, 0.0, 1.0),
                                   uvs=[(0, 0), (seg_l / 2, 0), (seg_l / 2, half_w), (0, half_w)])

            if style == "wood_vert":
                # Privacy boards 0.06 thick from yb to yt for bay (overlapping 10%), post at bay start:
                n_pl = max(2, int(round(seg_l / 0.28)))
                for pk in range(n_pl):
                    ta = pk / n_pl
                    tb = (pk + 0.90) / n_pl
                    box_seg(ta, tb, yb, yt, 0.03, mat)
                # Post at bay start:
                box_seg(0.0, 0.055 / max(seg_l, 0.1), yb, yt + 0.08, 0.055, mat)
            else:
                # Slender metal picket railing: posts + 2 rails + grounded pickets
                for xr in (0.0, 1.0):
                    t_p = min(1.0, 0.04 / max(seg_l, 0.1)) if xr == 0.0 else 1.0 - min(1.0, 0.04 / max(seg_l, 0.1))
                    box_seg(t_p - 0.02, t_p + 0.02, yb, gmax + height + 0.04, 0.035, "plinth_dark_de")
                box_seg(0.0, 1.0, gmax + height - 0.03, gmax + height + 0.02, 0.022, mat)
                box_seg(0.0, 1.0, gmax + height * 0.42, gmax + height * 0.42 + 0.035, 0.020, mat)
                n_pk = max(4, int(seg_l / 0.20))
                for pk in range(1, n_pk):
                    t_pk = pk / n_pk
                    box_seg(t_pk - 0.006, t_pk + 0.006, yb, gmax + height, 0.012, mat)
            # end post at last bay end:
            if b == n_bay - 1:
                box_seg(1.0 - 0.055 / max(seg_l, 0.1), 1.0, yb, yt + 0.08, 0.055, "plinth_dark_de" if style != "wood_vert" else mat)
    TELEMETRY["fences"].append({"name": name, "style": style, "len_m": round(sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)), 1)})


def add_gully_grate(scene, curb_data, idx, name):
    pts = curb_data["pts"]
    out = curb_data["out"]
    y_top = curb_data["y_top"]
    x, z = pts[idx]
    ox, oz = out[idx]
    ip, inx = max(0, idx - 1), min(len(pts) - 1, idx + 1)
    tx = pts[inx][0] - pts[ip][0]
    tz = pts[inx][1] - pts[ip][1]
    tl = math.hypot(tx, tz) or 1.0
    tx, tz = tx / tl, tz / tl
    yt = float(y_top[idx]) + 0.003
    hw_t, hw_o = 0.18, 0.075
    d_c = 0.082  # sits on 16 cm curb top / gutter edge, never on asphalt
    c0 = (x + tx * (-hw_t) + ox * (d_c - hw_o), yt, z + tz * (-hw_t) + oz * (d_c - hw_o))
    c1 = (x + tx * hw_t + ox * (d_c - hw_o), yt, z + tz * hw_t + oz * (d_c - hw_o))
    c2 = (x + tx * hw_t + ox * (d_c + hw_o), yt, z + tz * hw_t + oz * (d_c + hw_o))
    c3 = (x + tx * (-hw_t) + ox * (d_c + hw_o), yt, z + tz * (-hw_t) + oz * (d_c + hw_o))
    for p in (c0, c1, c2, c3):
        if is_asphalt(scene.fsb, p[0], p[2]):
            return False
    emit_quad_oriented(scene, c0, c1, c2, c3, "CastIronGullyDE", (0.0, 0.0, 1.0))
    # 3 raised grate cross bars
    for k in (-0.10, 0.0, 0.10):
        b0 = (x + tx * (k - 0.022) + ox * (d_c - hw_o * 0.85), yt + 0.006, z + tz * (k - 0.022) + oz * (d_c - hw_o * 0.85))
        b1 = (x + tx * (k + 0.022) + ox * (d_c - hw_o * 0.85), yt + 0.006, z + tz * (k + 0.022) + oz * (d_c - hw_o * 0.85))
        b2 = (x + tx * (k + 0.022) + ox * (d_c + hw_o * 0.85), yt + 0.006, z + tz * (k + 0.022) + oz * (d_c + hw_o * 0.85))
        b3 = (x + tx * (k - 0.022) + ox * (d_c + hw_o * 0.85), yt + 0.006, z + tz * (k - 0.022) + oz * (d_c + hw_o * 0.85))
        emit_quad_oriented(scene, b0, b1, b2, b3, "GalvSteelDE", (0.0, 0.0, 1.0))
    TELEMETRY["gullies"].append({"name": name, "pos": [round(x, 2), round(z, 2)], "run": curb_data["id"]})
    return True


def add_tactile_ramp(scene, curb_data, idx, name):
    pts = curb_data["pts"]
    out = curb_data["out"]
    y_top = curb_data["y_top"]
    foot_w = curb_data["foot_w"]
    x, z = pts[idx]
    ox, oz = out[idx]
    ip, inx = max(0, idx - 1), min(len(pts) - 1, idx + 1)
    tx = pts[inx][0] - pts[ip][0]
    tz = pts[inx][1] - pts[ip][1]
    tl = math.hypot(tx, tz) or 1.0
    tx, tz = tx / tl, tz / tl
    w_half = 0.78
    d0 = 0.14
    d1 = min(0.16 + max(0.4, foot_w), 1.05)
    yt0 = float(y_top[idx]) + 0.006
    yt1 = float(y_top[idx]) + 0.026
    # Wedge ramp slab from curb top slightly up to sidewalk height (thin 2 cm drop pad)
    c0 = (x - tx * w_half + ox * d0, yt0, z - tz * w_half + oz * d0)
    c1 = (x + tx * w_half + ox * d0, yt0, z + tz * w_half + oz * d0)
    c2 = (x + tx * w_half + ox * d1, yt1, z + tz * w_half + oz * d1)
    c3 = (x - tx * w_half + ox * d1, yt1, z - tz * w_half + oz * d1)
    for p in (c0, c1, c2, c3):
        if is_asphalt(scene.fsb, p[0], p[2]):
            return False
    emit_quad_oriented(scene, c0, c1, c2, c3, "concrete_conc", (0.0, 0.0, 1.0),
                       uvs=[(0, 0), (1.5, 0), (1.5, 0.8), (0, 0.8)])
    # Front lip facing road (-outward)
    emit_quad_oriented(scene, (c0[0], yt0 - 0.02, c0[2]), (c1[0], yt0 - 0.02, c1[2]), c1, c0,
                       "concrete_conc", (-ox, oz, 0.0), uvs=[(0, 0), (1.5, 0), (1.5, 0.04), (0, 0.04)])
    # Side cheek lips (world -tangent on c0/c3 side, +tangent on c1/c2 side)
    for (a, b), sgn_t in (((c0, c3), -1.0), ((c1, c2), 1.0)):
        emit_quad_oriented(scene, (a[0], a[1] - 0.02, a[2]), (b[0], b[1] - 0.02, b[2]), b, a,
                           "concrete_conc", (tx * sgn_t, -tz * sgn_t, 0.0),
                           uvs=[(0, 0), (0.8, 0), (0.8, 0.04), (0, 0.04)])
    # Tactile warning pad strip at outer end (light beige, with dark raised stud bars)
    td0 = max(d0 + 0.20, d1 - 0.42)
    td1 = d1 - 0.02
    ytd = yt1 + 0.006
    t0 = (x - tx * w_half * 0.92 + ox * td0, ytd, z - tz * w_half * 0.92 + oz * td0)
    t1 = (x + tx * w_half * 0.92 + ox * td0, ytd, z + tz * w_half * 0.92 + oz * td0)
    t2 = (x + tx * w_half * 0.92 + ox * td1, ytd, z + tz * w_half * 0.92 + oz * td1)
    t3 = (x - tx * w_half * 0.92 + ox * td1, ytd, z - tz * w_half * 0.92 + oz * td1)
    emit_quad_oriented(scene, t0, t1, t2, t3, "TactilePadDE", (0.0, 0.0, 1.0))
    TELEMETRY["ramps"].append({"name": name, "pos": [round(x, 2), round(z, 2)], "run": curb_data["id"]})
    return True


# ==============================================================================
# 5. Main Scene Assembly
# ==============================================================================

def build_scene():
    install_compact_architecture()
    layout = json.load(open(LAYOUT_JSON, "r", encoding="ascii"))
    scene = MapScene(name="bz_mz26_altenbauna_njunc", tiles=TILES, anchor_xz=ANCHOR_XZ, radius=RADIUS)
    print(f"  [mz26] anchor_y={scene.anchor_y:.3f} tiles={TILES} radius={RADIUS}")

    # Custom materials & budget-friendly texture sizing
    mb = scene.mat_bank
    mb.register_solid_mat("CastIronGullyDE", (0.085, 0.090, 0.096), 0.55, 0.65, 0.35)
    mb.register_solid_mat("TactilePadDE", (0.58, 0.56, 0.50), 0.78, 0.0, 0.20)
    mb.register_solid_mat("GardenWoodDE", (0.22, 0.145, 0.085), 0.80, 0.0, 0.22)
    mb._tex_specs["PavingGreyDE"] = {
        "diff": "precast_stone_paving_diff.jpg",
        "nor": "precast_stone_paving_nor.jpg",
        "tint": (1.20, 1.32, 1.58),
        "roughness": 0.86,
        "metallic": 0.0,
        "nor_strength": 0.55,
        "max_dim": 320,
    }
    # Keep texture dimensions lean for <= 2.5 MiB hard budget
    mb._tex_specs["granite_de"]["tint"] = (1.05, 1.14, 1.28)
    dim_override = {
        "granite_de": 320, "plaster_cream_de": 320, "plaster_warm_de": 320,
        "plaster_grey_de": 320, "roof_clay_de": 320, "roof_slate_de": 320,
        "roof_metal_de": 192, "plinth_dark_de": 192, "concrete_conc": 256,
        "stone_wall_de": 256,
    }
    for k, md in dim_override.items():
        if k in mb._tex_specs:
            mb._tex_specs[k]["max_dim"] = md

    # ------------------------------------------------------------------
    # A) Houses (9 hillside / corner houses on verified free plots)
    # ------------------------------------------------------------------
    built_houses = []
    for h in layout["houses"]:
        # Per-house overrides for S1 front orientation toward south road
        hh = dict(h)
        if hh["name"] == "mz26_house_s1_parkblick":
            hh["rect"] = [1073.5, 1083.3, -617.0, -609.0]
            hh["front_face"] = "S"
            hh["garage"] = None
            hh["balcony"] = {"face": "S", "bay_indices": [0], "floors": [1], "depth": 0.95, "style": "metal_railing"}
            hh["door_u"] = 4.2
            hh["gutter"] = ["S", "N"]
        if hh["name"] == "mz26_house_nw4_am_haeng":
            hh["door_u"] = 2.05
            hh["garage"] = {"face": "S", "u": 6.75, "width": 2.55, "height": 2.15}
        if hh["name"] == "mz26_house_nw3_kastanie":
            hh["balcony"] = {"face": "S", "bay_indices": [2], "floors": [1], "depth": 0.80, "style": "metal_railing"}
        if hh["name"] == "mz26_house_nw1_bergblick":
            hh["balcony"] = {"face": "S", "bay_indices": [0], "floors": [1], "depth": 0.95, "style": "chamfered_concrete"}
        if hh["name"] == "mz26_house_nw5_terrasse":
            hh["balcony"] = {"face": "S", "bay_indices": [1], "floors": [1], "depth": 1.00, "style": "chamfered_concrete"}
        if hh["name"] == "mz26_house_sw_eckhaus":
            hh["balcony"] = {"face": "E", "bay_indices": [1], "floors": [1], "depth": 1.05, "style": "chamfered_concrete"}
        if hh["name"] == "mz26_house_s2_erlenblick":
            hh["balcony"] = None
        built_houses.append((hh, build_house(scene, hh)))
    print(f"  [mz26] built {len(built_houses)} houses")

    # ------------------------------------------------------------------
    # B) Retaining wall + hillside stairs + plateau walkway (NW terrace)
    # ------------------------------------------------------------------
    add_retaining_wall_ribbon(scene, 1018.3, 1069.0, -664.75, thickness=0.46, name="nw_terrace_wall")

    # Plateau front walkway along z = -665.75 south of houses H1..H4
    add_paver_path(scene, [(1018.4, -665.75), (1068.8, -665.75)], width=0.90,
                   mat="PavingGreyDE", step=0.65, skirt=0.22, name="nw_plateau_walkway")
    # Connect each NW front door to plateau walkway with short paths
    for hh, (bld, door_pt, gmin) in built_houses:
        if hh["name"].startswith("mz26_house_nw1") or hh["name"].startswith("mz26_house_nw2") \
                or hh["name"].startswith("mz26_house_nw3") or hh["name"].startswith("mz26_house_nw4"):
            dx, dz = float(door_pt[0]), float(door_pt[2])
            z_walk = -665.75
            z_start = dz + 1.24
            if z_walk - z_start > 0.12:
                add_paver_path(scene, [(dx, z_start), (dx, z_walk)], width=1.02,
                               mat="PavingGreyDE", step=0.30, skirt=0.22, name=f"{hh['name']}_conn")

    # Hillside stair flight connecting plateau walkway down to L2_R10 sidewalk at x~1031
    # Top at plateau z=-666.1, bottom at foot path z=-656.3 (check terrain heights)
    add_garden_stairs(scene, (1031.2, -666.2), (1031.2, -657.0), width=1.10, name="nw_stairs_east")

    # ------------------------------------------------------------------
    # C) Curbs & Sidewalks along uncovered FSB road boundary arcs
    # ------------------------------------------------------------------
    built_curbs = {}
    built_curbs_by_parent = {}
    for run in layout["curb_runs"]:
        rid = run["id"]
        if rid in ("L2_R1",):  # foot=0 degraded tiny piece; skip
            continue
        parts = split_curb_run_pts(scene, run["pts"])
        if not parts:
            continue
        for pi, part_pts in enumerate(parts):
            prun = dict(run)
            prun["pts"] = part_pts
            if len(parts) > 1:
                prun["part_id"] = f"{rid}_p{pi}"
            try:
                cd = build_curb_run(scene, prun, closed=False)
            except RuntimeError as e:
                print(f"  [mz26][WARN] curb {rid}_p{pi} failed strict guard: {e}; skipping")
                continue
            if cd is not None:
                key = cd["run_key"]
                built_curbs[key] = cd
                built_curbs_by_parent.setdefault(rid, []).append(cd)
                print(f"  [mz26] curb {key}: len={cd['s'][-1]:.1f}m pts={len(cd['pts'])} foot={cd['foot_w']:.2f} h_max={TELEMETRY['kerb_profiles'][-1]['max_curb_h_m']:.3f} gap=[{TELEMETRY['kerb_profiles'][-1]['min_gap_vs_fsb_kerb_m']:.3f},{TELEMETRY['kerb_profiles'][-1]['max_gap_vs_fsb_kerb_m']:.3f}] curv={TELEMETRY['kerb_profiles'][-1]['max_curv_fine']:.4f}")

    # ------------------------------------------------------------------
    # D) Sidewalk ramps and cast-iron drainage gullies
    # ------------------------------------------------------------------
    for rs in layout["ramp_specs"]:
        rid = rs["run_id"]
        cds = built_curbs_by_parent.get(rid, [])
        if not cds:
            continue
        cd = max(cds, key=lambda c: c["s"][-1])
        idx = min(len(cd["pts"]) - 1, max(0, int(round(rs["pt_idx"] / max(1, len(rs["pt"]) - 1) * (len(cd["pts"]) - 1)))))
        # Better: find closest station to rs["pt"]
        tx, tz = rs["pt"]
        idx = min(range(len(cd["pts"])), key=lambda k: (cd["pts"][k][0] - tx) ** 2 + (cd["pts"][k][1] - tz) ** 2)
        if cd["foot_w"] >= 0.35:
            add_tactile_ramp(scene, cd, idx, f"ramp_j{rs['junc_idx']}_{rid}")
    # Gullies every ~24 m on long runs
    for rid, cd in built_curbs.items():
        total_s = cd["s"][-1]
        if total_s < 16.0:
            continue
        n_g = max(1, int(total_s // 24.0))
        for k in range(n_g):
            target_s = 8.0 + k * (total_s - 12.0) / max(1, n_g - 0.01) if n_g == 1 else 6.0 + k * (total_s - 12.0) / max(1, n_g - 1)
            idx = int(np.argmin(np.abs(np.array(cd["s"]) - target_s)))
            add_gully_grate(scene, cd, idx, f"gully_{rid}_{k}")

    # ------------------------------------------------------------------
    # E) Connected house walkways for S/SW/NW5/NW6 houses
    # ------------------------------------------------------------------
    def nearest_curb_sidewalk_point(x, z, curb_ids=None, max_dist=12.0, inside_frac=0.72):
        best = None
        for pid, cds in built_curbs_by_parent.items():
            if curb_ids is not None and pid not in curb_ids:
                continue
            for cd in cds:
                fw = cd["foot_w"]
                if fw < 0.5:
                    continue
                for k, (px, pz) in enumerate(cd["pts"]):
                    ox, oz = cd["out"][k]
                    off = 0.16 + fw * inside_frac
                    qx, qz = px + ox * off, pz + oz * off
                    d = math.hypot(qx - x, qz - z)
                    if d < max_dist and (best is None or d < best[0]):
                        best = (d, qx, qz, pid)
        return best

    for hh, (bld, door_pt, gmin) in built_houses:
        nm = hh["name"]
        dx, dz = float(door_pt[0]), float(door_pt[2])
        fr = bld._resolve_face(hh["front_face"])
        outx, outz = fr["nx"], fr["nz"]
        if nm.startswith("mz26_house_nw5") or nm.startswith("mz26_house_nw6"):
            # Hillside: stairs or sloped path down to L2_R10 sidewalk north side
            tgt = nearest_curb_sidewalk_point(dx, dz, curb_ids=["L2_R10"], max_dist=14.0)
            if tgt:
                _, qx, qz, rid = tgt
                # start at door threshold edge (2.6m outward? door bottom step reaches 0.64m out)
                p0 = (dx + outx * 0.72, dz + outz * 0.72)
                p1 = (qx, qz)
                dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                drop = sample_ground_y(scene.fsb, p0[0], p0[1]) - sample_ground_y(scene.fsb, p1[0], p1[1])
                if dist > 0.8 and drop > 0.75:
                    add_garden_stairs(scene, p0, p1, width=1.10, name=f"{nm}_garden_stairs")
                else:
                    add_paver_path(scene, [p0, p1], width=1.05, mat="PavingGreyDE", step=0.50, skirt=0.24, name=f"{nm}_walkway")
        elif nm.startswith("mz26_house_sw"):
            qx, qz = dx + outx * 2.05, dz  # connect to L6_R0 west sidewalk outer edge
            # aim at nearest point on L6_R0 sidewalk
            tgt = nearest_curb_sidewalk_point(dx, dz, curb_ids=["L6_R0"], max_dist=6.0, inside_frac=0.55)
            if tgt:
                _, qx, qz, rid = tgt
                add_paver_path(scene, [(dx + outx * 0.68, dz), (qx, qz)], width=1.08,
                               mat="PavingGreyDE", step=0.45, skirt=0.22, name=f"{nm}_walkway")
            # fence along south boundary of SW yard
            add_yard_fence(scene, [(1020.3, -597.4), (1029.8, -597.4)], height=1.45, style="wood_vert",
                           mat="GardenWoodDE", name="fence_sw_south")
        elif nm.startswith("mz26_house_s1"):
            # Short path from door south to L7_R6 sidewalk
            tgt = nearest_curb_sidewalk_point(dx, dz, curb_ids=["L7_R6", "L7_R0"], max_dist=8.0, inside_frac=0.70)
            if tgt:
                _, qx, qz, rid = tgt
                add_paver_path(scene, [(dx, dz + 0.68), (qx, qz)], width=1.06, mat="PavingGreyDE",
                               step=0.42, skirt=0.20, name=f"{nm}_walkway")
        elif nm.startswith("mz26_house_s2"):
            tgt = nearest_curb_sidewalk_point(dx, dz, curb_ids=["L7_R0", "L7_R6", "L7_R1"], max_dist=6.0, inside_frac=0.55)
            if tgt:
                _, qx, qz, rid = tgt
                add_paver_path(scene, [(dx, dz + 0.68), (qx, qz)], width=1.06, mat="PavingGreyDE",
                               step=0.40, skirt=0.20, name=f"{nm}_walkway")

    # ------------------------------------------------------------------
    # F) Hedges & yard fences
    # ------------------------------------------------------------------
    for hi, hd in enumerate(layout["hedges"]):
        add_compact_hedge(scene, hd["pts"], height=hd["height"], width=hd["width"],
                          seed=hd.get("seed", 2600 + hi), spacing=hd.get("spacing", 1.15), name=f"hedge_{hi}")
    # Add continuous front gardens hedges near new houses (validated free)
    extra_hedges = [
        ([], None),
    ]
    for fi, fc in enumerate(layout["fences"]):
        pts = fc["pts"]
        # Fix S1 north fence to clear S1 building mask (z=-617.8 behind north wall)
        if fi == 5:
            pts = [[1074.0, -617.75], [1084.0, -617.75]]
        add_yard_fence(scene, pts, height=fc["height"], style=fc["style"], mat=fc.get("mat", "GardenWoodDE"),
                       name=f"fence_{fi}")

    # ------------------------------------------------------------------
    # G) Street furniture: lamps & StVO signs
    # ------------------------------------------------------------------
    for li, (lx, lz) in enumerate(layout["lamps"]):
        lx, lz = float(lx), float(lz)
        # Relocate the SE-corner lamp away from legacy Z4 lamps (>= 12 m separation)
        if abs(lx - 1128.75) < 0.2 and abs(lz + 669.72) < 0.2:
            lx, lz = 1121.0, -671.0
        if is_asphalt(scene.fsb, lx, lz):
            raise RuntimeError(f"Lamp {li} on asphalt ({lx},{lz})")
        scene.add_lamp_row([(lx, lz)], spacing=15.0, style="pilzleuchte",
                           min_dedup_m=11.0, height=6.8)
    for si, sg in enumerate(layout["signs"]):
        sx, sz = sg["pos"]
        if is_asphalt(scene.fsb, sx, sz):
            raise RuntimeError(f"Sign {si} on asphalt ({sx},{sz})")
        scene.add_stvo_sign((float(sx), float(sz)), yaw=float(sg["yaw"]), code=sg["code"], height=float(sg["height"]))

    # ------------------------------------------------------------------
    # H) Native tree registrations (mz26_tree_* prefix, ZERO baked 3D trees)
    # ------------------------------------------------------------------
    for ti, td in enumerate(layout["trees"], start=1):
        tx, tz = td["pos"]
        if is_asphalt(scene.fsb, tx, tz):
            raise RuntimeError(f"Tree {ti} on asphalt ({tx},{tz})")
        tid = f"mz26_tree_{ti:02d}_{td['species']}"
        scene.register_tree(tid, float(tx), float(tz), species=td["species"],
                            scale=float(td["scale"]), yaw_deg=float(td["yaw"]), y_offset=-0.07)

    return scene


def _normalize_collision_boxes(boxes):
    out = []
    for bx in boxes:
        b = dict(bx)
        cx = round(float(b["cx"]), 2); cz = round(float(b["cz"]), 2)
        L = round(float(b["length"]), 2); W = round(float(b["width"]), 2)
        yaw = round(float(b.get("yawDeg", 0.0)), 2)
        rad = math.radians(yaw)
        ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
        rx = 0.5 * L * ca + 0.5 * W * sa
        rz = 0.5 * L * sa + 0.5 * W * ca
        aabb = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
        b["cx"] = cx; b["cz"] = cz; b["length"] = L; b["width"] = W; b["yawDeg"] = yaw
        b["aabb"] = aabb
        b["footprint_xz"] = [[aabb[0], aabb[3]], [aabb[1], aabb[3]], [aabb[1], aabb[2]], [aabb[0], aabb[2]]]
        out.append(b)
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    scene.collision_boxes = _normalize_collision_boxes(scene.collision_boxes)
    ok, rep = scene.build_and_verify(OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False)
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz26_telemetry"] = TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    # Write collision boxes JSON for red-zone collision master
    coll_path = os.path.join(REDZONE_DIR, "collision_boxes", "mz26_collisions.json")
    os.makedirs(os.path.dirname(coll_path), exist_ok=True)
    cdata = {
        "zone": "MZ-26",
        "zone_id": "bz_mz26_altenbauna_njunc",
        "anchor_xz": [scene.anchor_x, scene.anchor_z],
        "anchor_y": round(scene.anchor_y, 3),
        "count": len(scene.collision_boxes),
        "boxes": scene.collision_boxes,
    }
    with open(coll_path, "w", encoding="ascii") as f:
        json.dump(cdata, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-26 ALTENBAUNA NORTH 4-WAY JUNCTIONS -- BUILD & HARD-GATE REPORT")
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
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])} -> {coll_path}")
    print(f"  Native Trees      : {len(rep['tree_instances'])} ({[t['id'] for t in rep['tree_instances'][:3]]}...)")
    print(f"  Kerb Profiles     : {json.dumps(TELEMETRY['kerb_profiles'][:4])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
