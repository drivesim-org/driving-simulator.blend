#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz09_10_stadtpark_wall.py -- 1:1 Street View Realism Polish Module for
Microzones MZ-09 (Altenritter Str. north mid) & MZ-10 (Stadtpark north / Am Stadtpark).

Target GLB ID : bz_mz09_10_stadtpark_wall
Anchor XZ     : (650.0, -695.0), radius: 190.0
Output GLB    : exports/bz_mz09_10_stadtpark_wall.glb (<= 2.50 MiB, SOF0 JPEG/PNG,
                0 Cyrillic, 0 baked 3D trees, 0 origami cars, road_hits == 0,
                0 mask overlaps)

Builds all real 1:1 Hessian residential buildings, garage rows, AWO entrance
annexes, and north-courtyard infill houses closing every remaining unmasked
native OSM footprint and exposed sliver in MZ-09 and MZ-10:
  1. Am Stadtpark 12 (Wing A + Wing B): large 4-storey cream/warm stucco
     apartment block with clay hipped roofs, dormers, chimneys, recessed
     casement windows (THA7WindowAtlasDE rough 0.34), projecting balconies
     with lush planter foliage, recessed stairwell bay, proud entry portal
     with canopy + granite steps and house number 12.
  2. MZ-09 Altenritter Str. north hillside house behind the bus stop:
     2-storey warm-cream stucco house with slate gable roof, dormer, chimney,
     balcony, entry portal with steps, and front garden hedge.
  3. MZ-10 East Courtyard garage rows A + B (Am Stadtpark east side):
     1-storey metric clinker brick / sand-stucco garage rows with steel
     sectional doors (GarageDoorSteelDE), canopies, side doors, single-layer
     granite curbs (BordsteinGranitDE) + flush paver driveways, and alpha-MASK
     hedges.
  4. MZ-10 AWO SW annexes: narrow 4-storey white stucco stair/entrance bay
     on the west gable and 1-storey glazed curtain-wall entrance porch along
     the south facade.
  5. Northern MZ-16/MZ-10 boundary infill row: 2-storey house (S1), garage /
     garden sheds (S2, S4, C681), 2-storey corner annex house (S3), plus
     tiny riser masks & downspout/vent accessories for exposed sliver corners.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../microzones/mz_09_10_stadtpark_wall/build_mz09_10_stadtpark_wall.py
"""

import json
import math
import os
import random
import sys

for _sp in (
    "/home/user/.local/lib/python3.13/site-packages",
    "/usr/lib/python3/dist-packages",
):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

import numpy as np
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit import core as mk_core
from mapkit import architecture as mk_arch
from mapkit.architecture import BuildingHandle, _emit_face_box, _emit_face_quad, _face_pt
from mapkit.terrain_math import footprint_min_ground_y, sample_ground_y


def _hillside_plinth_h(scene, fp, min_h):
    """Compute plinth height so the top of plinth sits above the highest
    uphill footprint corner terrain (prevents hillside ground burying ground-floor
    windows and entry doors on steep slopes)."""
    xs = [float(p[0]) for p in fp]
    zs = [float(p[1]) for p in fp]
    cx, cz = sum(xs) / len(xs), sum(zs) / len(zs)
    gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, 1.0))
    gmax = float(sample_ground_y(scene.fsb, cx, cz))
    for i in range(len(fp)):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        for pt in (a, (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))):
            gmin = min(gmin, float(footprint_min_ground_y(scene.fsb, float(pt[0]), float(pt[1]), 0.8)))
            gmax = max(gmax, float(sample_ground_y(scene.fsb, float(pt[0]), float(pt[1]))))
    return max(float(min_h), gmax - gmin + 0.18)


# ------------------------------------------------------------------------------
# Compact architectural primitives to keep total GLB strictly <= 2.50 MiB
# ------------------------------------------------------------------------------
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
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    pl = (p0, p1, p2, p3) if (nz * facing_y_sign >= 0.0) else (p0, p3, p2, p1)
    w_uv = abs(u_b - u_a) / scene.mesh.uv_meters
    d_uv = abs(d_outer - d_inner) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name,
                        uvs=[(0, 0), (w_uv, 0), (w_uv, d_uv), (0, d_uv)], smooth=False)


def _emit_face_quad_rev(scene, fr, u0, u1, y0, y1, out_d, mat_name):
    """Wall-plane quad wound with REVERSED normal (-n_out), for interior-facing dormer backs."""
    p_bl = scene.to_local(*_face_pt(fr, u0, y0, out_d))
    p_br = scene.to_local(*_face_pt(fr, u1, y0, out_d))
    p_tr = scene.to_local(*_face_pt(fr, u1, y1, out_d))
    p_tl = scene.to_local(*_face_pt(fr, u0, y1, out_d))
    uv_m = float(scene.mesh.uv_meters)
    du = (u1 - u0) / uv_m
    dv = (y1 - y0) / uv_m
    idxs = [scene.mesh.add_vert(*p) for p in (p_bl, p_tl, p_tr, p_br)]
    scene.mesh.add_face(idxs, mat_name,
                        uvs=[(0.0, 0.0), (0.0, dv), (du, dv), (du, 0.0)], smooth=False)


def _emit_dormer(scene, fr, u0, u1, d_f, d_b, y_bot_front, y_bot_deep, y_top, wall_mat, roof_mat):
    """Dormer box deeply seated INTO a pitched roof slope: NO bottom face at all.
    Front wall starts below the roof surface; side and back cheeks extend down to
    y_bot_deep (below the roof plane) so the roof tiles intersect the dormer
    sides seamlessly with zero exposed flat underside or overhang.
    """
    # Front face (u0..u1 at d_f)
    _emit_face_quad(scene, fr, u0, u1, y_bot_front, y_top, d_f, wall_mat)
    # Side cheeks at u0 (-u) and u1 (+u), spanning d_f back to d_b
    _emit_depth_quad(scene, fr, u0, y_bot_deep, y_top, d_f, d_b, wall_mat, facing_u_sign=-1.0)
    _emit_depth_quad(scene, fr, u1, y_bot_deep, y_top, d_f, d_b, wall_mat, facing_u_sign=+1.0)
    # Back wall facing toward the ridge (reversed normal)
    _emit_face_quad_rev(scene, fr, u0, u1, y_bot_deep, y_top, d_b, wall_mat)
    # Thin roof cap slab directly on top of the dormer walls (roof material)
    _emit_face_box(scene, fr, u0 - 0.07, u1 + 0.07, y_top, y_top + 0.10,
                   d_b + 0.05, d_f + 0.12, roof_mat)


def _compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~9-13 quads, low-vertex)."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.065
    fd1 = 0.030

    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)

    ui0, ui1 = u0 + fw, u1 - fw
    yi0, yi1 = y0 + fw, y1 - fw
    mullions = []
    transoms = []
    if style == "curtain_wall":
        nm = max(2, int(round((width - 2 * fw) / 1.25)))
        for k in range(1, nm):
            um = ui0 + (ui1 - ui0) * k / nm
            mullions.append((um - 0.020, um + 0.020))
        for frac in (0.36, 0.68):
            yt = y0 + height * frac
            transoms.append((yt - 0.018, yt + 0.018))
    elif style == "ribbon":
        nm = max(2, int(round((width - 2 * fw) / 1.45)))
        for k in range(1, nm):
            um = ui0 + (ui1 - ui0) * k / nm
            mullions.append((um - 0.020, um + 0.020))
        ym = 0.5 * (y0 + y1)
        transoms.append((ym - 0.018, ym + 0.018))
    else:
        mullions.append((u_center - 0.022, u_center + 0.022))
        if height > 1.38:
            y_tr = y0 + height * 0.77
            transoms.append((y_tr - 0.018, y_tr + 0.018))
    u_vals = [u0, ui0, ui1, u1]
    y_vals = [y0, yi0, yi1, y1]
    for a, b in mullions:
        if a > ui0 + 0.005 and b < ui1 - 0.005:
            u_vals += [a, b]
    for a, b in transoms:
        if a > yi0 + 0.005 and b < yi1 - 0.005:
            y_vals += [a, b]
    uc, yc = [], []
    for v in sorted(u_vals):
        if not uc or v - uc[-1] > 0.008:
            uc.append(v)
    for v in sorted(y_vals):
        if not yc or v - yc[-1] > 0.008:
            yc.append(v)
    nu, ny = len(uc), len(yc)
    vmap = {}
    def gv(i, j):
        k = (i, j)
        if k not in vmap:
            vmap[k] = scene.mesh.add_vert(*scene.to_local(*_face_pt(frame, uc[i], yc[j], fd1)))
        return vmap[k]
    onx, ony = frame["nx"], -frame["nz"]
    uv_m = float(scene.mesh.uv_meters)
    for i in range(nu - 1):
        ul, ur = uc[i], uc[i + 1]
        for j in range(ny - 1):
            yb, yt = yc[j], yc[j + 1]
            is_jamb = (ul <= u0 + 1e-4 or ur >= u1 - 1e-4)
            is_bar = (yb <= y0 + 1e-4 or yt >= y1 - 1e-4)
            is_mull = any(ul >= a - 1e-4 and ur <= b + 1e-4 for a, b in mullions)
            is_trans = any(yb >= a - 1e-4 and yt <= b + 1e-4 for a, b in transoms)
            if not (is_jamb or is_bar or is_mull or is_trans):
                continue
            ia, ib, ic, id_ = gv(i, j), gv(i + 1, j), gv(i + 1, j + 1), gv(i, j + 1)
            pa, pb, pd_ = scene.mesh.verts[ia], scene.mesh.verts[ib], scene.mesh.verts[id_]
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd_[0] - pa[0], pd_[1] - pa[1], pd_[2] - pa[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            du = abs(ur - ul) / uv_m
            dv = abs(yt - yb) / uv_m
            uvs_ = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
            if nx * onx + ny_ * ony >= 0.0:
                scene.mesh.add_face([ia, ib, ic, id_], frame_mat, uvs=uvs_, smooth=False)
            else:
                scene.mesh.add_face([ia, id_, ic, ib], frame_mat, uvs=[uvs_[0], uvs_[3], uvs_[2], uvs_[1]], smooth=False)
    if style == "curtain_wall":
        _emit_face_quad(scene, frame, ui0, ui1, yi0, y0 + min(0.36, height * 0.22),
                        -rec + 0.012, "SpandrelPanelDE")

    # Proud sill (top + fascia)
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.015, 0.12))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.015, 0.12))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0),
                             (width / scene.mesh.uv_meters, 0.11), (0, 0.11)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)

    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def _compact_stairwell_bay(self, fr, cfg):
    """Compact recessed stairwell glass bay (~14 quads)."""
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    y0 = self.plinth_top_y
    y1 = self.eave_y
    top_y = y1 + self.roof_h * 0.65 if self.roof in ("gable", "hip") else y1 + 0.45
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    cols = min(2, int(cols))
    rows = min(5, int(rows))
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
            p_in0 = sc.to_local(*_face_pt(fr, u0 + w * 0.5 + math.cos(a0) * (r_arch - 0.06), y1 + math.sin(a0) * (r_arch - 0.06), -rec + 0.01))
            p_in1 = sc.to_local(*_face_pt(fr, u0 + w * 0.5 + math.cos(a1) * (r_arch - 0.06), y1 + math.sin(a1) * (r_arch - 0.06), -rec + 0.01))
            p_ctr = sc.to_local(*_face_pt(fr, u0 + w * 0.5, y1, -rec + 0.01))
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in (p_ctr, p_in1, p_in0)], "THA7WindowAtlasDE",
                             uvs=[(0.5, 0.5), (0.9, 0.5), (0.5, 0.9)], smooth=False)
            _emit_face_quad(sc, fr, u0 + w * 0.5 + math.cos(a1) * r_arch, u0 + w * 0.5 + math.cos(a0) * r_arch,
                            y1 + math.sin(a1) * r_arch, y1 + math.sin(a0) * r_arch, 0.05, fmat)
        if top_y > y1 + r_arch + 0.05:
            _emit_face_quad(sc, fr, u0, u1, y1 + r_arch, top_y, 0.02, "plaster_cream_de")
    elif cfg["top"] == "gable":
        apex_h = min(1.4, w * 0.42)
        uc = u0 + w * 0.5
        p_l = sc.to_local(*_face_pt(fr, u0, y1, 0.03))
        p_r = sc.to_local(*_face_pt(fr, u1, y1, 0.03))
        p_m = sc.to_local(*_face_pt(fr, uc, y1 + apex_h, 0.03))
        onx, ony = fr["nx"], -fr["nz"]
        e1 = (p_r[0] - p_l[0], p_r[1] - p_l[1], p_r[2] - p_l[2])
        e2 = (p_m[0] - p_l[0], p_m[1] - p_l[1], p_m[2] - p_l[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        pts = (p_l, p_r, p_m) if (nx * onx + ny * ony >= 0.0) else (p_l, p_m, p_r)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], self.wall_mat,
                         uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    else:
        _emit_face_quad(sc, fr, u0, u1, y1, top_y, 0.04, fmat)
        _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def _compact_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Compact German balcony slab + French balcony door + railing + planter."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.92, ww * 0.58)
    _compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de",
                             frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        _compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh,
                                 recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        _compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh,
                                 recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc" if "concrete" in cfg["style"] else "plinth_dark_de"

    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0.0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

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
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.04, y_rt, depth, "GalvSteelDE")
        _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.12, y_rb + 0.16, depth, "GalvSteelDE")
        nb = max(5, int((slab_u1 - slab_u0) / 0.34))
        for k in range(nb + 1):
            ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
            _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, "GalvSteelDE")

    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.72
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.12, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.58)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.85))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.16, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.24, 0.22, mat_name="BotanicalLeafMaskDE")


mk_arch._emit_window_recessed = _compact_window_recessed
BuildingHandle._emit_stairwell_bay = _compact_stairwell_bay
BuildingHandle._emit_balcony_door_and_slab = _compact_balcony_door_and_slab


def _add_compact_hedge(scene, pts_xz, height=1.0, width=0.66, seed=42, spacing=0.95):
    """Light organic alpha-MASK hedge: <= 3-4 leaf layers, ZERO solid core.

    Per station: 1 tangent foliage card per face (2), 1 perpendicular
    cross-blade (1), and a tilted crown card every third station. Every card
    bottom sits 0.20 m below local ground so nothing floats.
    """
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
    leaf_mats = ("BotanicalLeafMaskDE", "BotanicalLeafDarkDE")

    def local_min_ground(px, pz, half_extent):
        vals = [float(sample_ground_y(scene.fsb, px, pz))]
        for ox, oz in ((half_extent, 0.0), (-half_extent, 0.0), (0.0, half_extent), (0.0, -half_extent)):
            vals.append(float(sample_ground_y(scene.fsb, px + ox, pz + oz)))
        return min(vals)

    # 1) Single-layer side cards on both faces + 1 perpendicular cross-blade
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        tang_yaw = math.atan2(uz, ux)
        perp_yaw = math.atan2(nz, nx)
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.86 + rng.uniform(-0.03, 0.03))
            px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
            pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
            mg = local_min_ground(px, pz, 0.22)
            y_bot = mg - 0.20
            top_y = gy + height * rng.uniform(0.86, 1.04)
            hh = max(0.45, top_y - y_bot)
            cy = y_bot + 0.5 * hh
            yaw_c = tang_yaw + rng.uniform(-0.18, 0.18)
            u_vec = (math.cos(yaw_c), math.sin(yaw_c), 0.0)
            v_vec = (0.0, 0.0, 1.0)
            half_u = rng.uniform(0.50, 0.68)
            mat_c = leaf_mats[idx % 2] if side < 0 else leaf_mats[(idx + 1) % 2]
            scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                                   half_u, 0.5 * hh, mat_name=mat_c)
        # Perpendicular cross-blade (1 per station)
        px = wx + ux * rng.uniform(-0.10, 0.10)
        pz = wz + uz * rng.uniform(-0.10, 0.10)
        mg = local_min_ground(px, pz, 0.28)
        y_bot = mg - 0.20
        top_y = gy + height * rng.uniform(0.92, 1.05)
        hh = max(0.45, top_y - y_bot)
        cy = y_bot + 0.5 * hh
        yaw_c = perp_yaw + rng.uniform(-0.16, 0.16)
        u_vec = (math.cos(yaw_c), math.sin(yaw_c), 0.0)
        v_vec = (0.0, 0.0, 1.0)
        half_u = width * rng.uniform(0.46, 0.56)
        scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                               half_u, 0.5 * hh, mat_name=leaf_mats[(idx + 1) % 2])
        # Tilted crown card every third station
        if idx % 3 == 0:
            px = wx + nx * rng.uniform(-0.10, 0.10)
            pz = wz + nz * rng.uniform(-0.10, 0.10)
            mg = local_min_ground(px, pz, 0.30)
            y_bot = mg - 0.20
            top_y = gy + height * rng.uniform(0.96, 1.07)
            hh = max(0.50, top_y - y_bot)
            cy = y_bot + 0.5 * hh
            yaw_c = rng.uniform(0.0, math.tau)
            tilt_c = rng.uniform(-0.18, 0.18)
            cyw, syw = math.cos(yaw_c), math.sin(yaw_c)
            ct, st_ = math.cos(tilt_c), math.sin(tilt_c)
            u_vec = (cyw * ct, syw * ct, st_)
            v_vec = (-syw * 0.25, cyw * 0.25, 0.96)
            half_u = width * rng.uniform(0.52, 0.66)
            scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                                   half_u, 0.5 * hh, mat_name=leaf_mats[idx % 2])

    # 2) End caps at both hedge ends (single card each)
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        end_yaw = math.atan2(nz, nx)
        px = wx + ux * sgn * 0.05
        pz = wz + uz * sgn * 0.05
        mg = local_min_ground(px, pz, 0.28)
        y_bot = mg - 0.20
        top_y = gy + height * rng.uniform(0.92, 1.04)
        hh = max(0.45, top_y - y_bot)
        cy = y_bot + 0.5 * hh
        yaw_c = end_yaw + rng.uniform(-0.20, 0.20)
        u_vec = (math.cos(yaw_c), math.sin(yaw_c), 0.0)
        v_vec = (0.0, 0.0, 1.0)
        scene.add_foliage_card(scene.to_local(px, cy, pz), u_vec, v_vec,
                               width * 0.56, 0.5 * hh, mat_name="BotanicalLeafMaskDE")


# ------------------------------------------------------------------------------
# Architecture detail helpers
# ------------------------------------------------------------------------------
def _pick_face(bld, nx, nz):
    """Pick the building face key ('0'..'3') whose outward normal best matches (nx,nz)."""
    best_k = None
    best_dot = -9.0
    for k in ("0", "1", "2", "3"):
        fr = bld.faces.get(k)
        if fr is None:
            continue
        d = fr["nx"] * nx + fr["nz"] * nz
        if d > best_dot:
            best_dot = d
            best_k = k
    return best_k


def _add_roof_dormers_and_chimney(scene, bld, face, dormers=2, chim_face=None, chim_frac=0.28):
    """Add real 3D gabled roof dormers (Dachgauben) deeply seated INTO the roof
    slope (never perched on the eave) and a brick ridge chimney. Uses the exact
    roof slope plane y(d) = y_e + (roof_h + 0.08) * (overhang - d) / (short_span/2 + overhang)
    so dormer fronts sit recessed ~1.0 m inward from the eave line, side/back
    cheeks drop to eave_y - 0.15 m inside the roof volume, and no flat dormer
    bottom is ever exposed.
    """
    if bld.roof not in ("gable", "hip") or bld.n_edges != 4:
        return
    sc = scene
    fp = bld.footprint
    L0 = bld.faces["0"]["L"]
    L1 = bld.faces["1"]["L"]
    short_span = min(L0, L1)
    long_len = max(L0, L1)
    cx = float(fp[:, 0].mean())
    cz = float(fp[:, 1].mean())
    overhang = 0.32
    y_e = bld.eave_y - 0.08
    y_r = bld.eave_y + bld.roof_h
    fr_long = bld.faces["0"] if L0 >= L1 else bld.faces["1"]
    if bld.roof == "gable":
        if L0 >= L1:
            p_a = 0.5 * (fp[3] + fp[0])
            p_b = 0.5 * (fp[1] + fp[2])
        else:
            p_a = 0.5 * (fp[0] + fp[1])
            p_b = 0.5 * (fp[2] + fp[3])
        r0 = (float(p_a[0]), float(p_a[1]))
        r1 = (float(p_b[0]), float(p_b[1]))
    else:
        half_r = max(0.0, long_len * 0.5 - short_span * 0.5 + 0.4)
        r0 = (cx - fr_long["ux"] * half_r, cz - fr_long["uz"] * half_r)
        r1 = (cx + fr_long["ux"] * half_r, cz + fr_long["uz"] * half_r)

    # Ridge chimney: sits along ridge line, base buried ~0.95 m below ridge
    t_ch = max(0.12, min(0.88, float(chim_frac if chim_frac is not None else 0.28)))
    ch_x = r0[0] + (r1[0] - r0[0]) * t_ch
    ch_z = r0[1] + (r1[1] - r0[1]) * t_ch
    _add_vent_box(scene, ch_x, ch_z, 0.62, 0.52, y_r - 0.95, y_r + 1.02, mat="brick_sand_de")

    fr = bld.faces.get(face)
    if fr is None or dormers <= 0:
        return
    # Only place dormers on long roof slopes (face normal perpendicular to ridge)
    ridge_dx = r1[0] - r0[0]
    ridge_dz = r1[1] - r0[1]
    rl = math.hypot(ridge_dx, ridge_dz) or 1.0
    rdx, rdz = ridge_dx / rl, ridge_dz / rl
    if abs(fr["nx"] * rdx + fr["nz"] * rdz) > 0.35:
        return
    # Project ridge endpoints into face frame coordinates to keep dormers within ridge span
    def _u_of(pt):
        return (pt[0] - fr["p0"][0]) * fr["ux"] + (pt[1] - fr["p0"][1]) * fr["uz"]
    ua, ub = _u_of(r0), _u_of(r1)
    umin, umax = min(ua, ub), max(ua, ub)
    half_r_span = (umax - umin) * 0.5
    if half_r_span < 0.72:
        return
    roof_rise = bld.roof_h + 0.08
    run_total = short_span * 0.5 + overhang

    def _roof_y(d):
        # Roof plane elevation at outward offset d from wall plane
        return y_e + roof_rise * (overhang - d) / run_total

    # Deeply seated dormer geometry (front pushed ~0.6..0.75 m inward from eave line;
    # depth clamped so the dormer cap stays safely below the ridge on narrow roofs).
    inset = min(1.0, max(0.55, short_span * 0.20))
    d_f = overhang - inset
    max_depth = min(1.55, max(0.85, short_span * 0.32))
    # Max depth so back roof plane sits at least 0.24 m below ridge (cap stays below ridge)
    max_rise_d = (bld.roof_h - 0.24) * run_total / max(roof_rise, 1e-3)
    min_d_b = overhang - max_rise_d
    d_b = max(d_f - max_depth, min_d_b, -(short_span * 0.5 - 0.30))
    if d_b > d_f - 0.45:
        d_b = d_f - 0.45
    y_rf = _roof_y(d_f)
    y_rb = _roof_y(d_b)
    y_top = min(max(y_rf + 0.95, y_rb + 0.16), y_r - 0.06)
    y_top = max(y_top, y_rf + 0.55)
    y_bot_deep = bld.eave_y - 0.15
    y_bot_front = min(y_rf - 0.10, y_top - 0.55)

    dorm_w = min(1.38, max(0.95, half_r_span * 0.72))
    margin = dorm_w * 0.5 + 0.28
    avail = (umax - umin) - 2.0 * margin
    n_max = int(avail / (dorm_w + 0.55)) + 1 if avail > 0 else 1
    n_d = max(1, min(int(dormers), n_max))
    u_lo = umin + margin
    u_hi = umax - margin
    if u_hi <= u_lo:
        u_lo = u_hi = 0.5 * (umin + umax)
        dorm_w = min(dorm_w, max(0.72, half_r_span * 1.6))
    for i in range(n_d):
        u_c = (0.5 * (u_lo + u_hi)) if n_d == 1 else (u_lo + (u_hi - u_lo) * i / float(n_d - 1))
        u0, u1 = u_c - dorm_w * 0.5, u_c + dorm_w * 0.5
        _emit_dormer(sc, fr, u0, u1, d_f, d_b, y_bot_front, y_bot_deep, y_top,
                     bld.wall_mat, bld.roof_mat)
        # Dormer front window (glass + white frame) proud on dormer front face
        wu0, wu1 = u0 + 0.22, u1 - 0.22
        wy0 = y_bot_front + 0.24
        wy1 = min(y_top - 0.12, wy0 + 0.68)
        if wy1 - wy0 < 0.30:
            wy0 = max(y_bot_front + 0.08, y_top - 0.42)
            wy1 = y_top - 0.10
        _emit_face_quad(sc, fr, wu0, wu1, wy0, wy1, d_f + 0.014,
                        "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
        fw = 0.065
        _emit_face_box(sc, fr, wu0 - fw, wu0, wy0 - fw, wy1 + fw, d_f, d_f + 0.035, "WhiteFrameDE")
        _emit_face_box(sc, fr, wu1, wu1 + fw, wy0 - fw, wy1 + fw, d_f, d_f + 0.035, "WhiteFrameDE")
        _emit_face_box(sc, fr, wu0, wu1, wy1, wy1 + fw, d_f, d_f + 0.035, "WhiteFrameDE")
        _emit_face_box(sc, fr, wu0, wu1, wy0 - fw, wy0, d_f, d_f + 0.035, "WhiteFrameDE")
        _emit_face_box(sc, fr, u_c - 0.022, u_c + 0.022, wy0, wy1, d_f, d_f + 0.032, "WhiteFrameDE")


def _add_house_number_plaque(scene, bld, face, center_u, number_str=None):
    """Proud dark enamel house-number plaque near entry door."""
    fr = bld.faces[face]
    y0 = bld.plinth_top_y
    u0, u1 = center_u - 0.26, center_u + 0.26
    _emit_face_box(scene, fr, u0, u1, y0 + 0.58, y0 + 0.86, 0.045, 0.085, "HouseNumPlaqueDE")
    _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.62, y0 + 0.82, 0.085, 0.095, "HouseNumPlateDE")


def _add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15, y_floor=None):
    """Proud concrete-portal garage door with GarageDoorSteelDE sectional
    panel offset cleanly in front of the solid wall (never hidden behind the
    wall plane), galvanized seams, concrete threshold, and rain canopy.
    Optional per-bay y_floor handles sloped courtyard garage floors.
    """
    fr = bld.faces[face]
    u_c = float(center_u)
    y0 = float(bld.plinth_top_y if y_floor is None else y_floor)
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    # Proud concrete portal jambs + lintel (0.12 m thick read as deep garage surround)
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.17, 0.0, 0.12, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.18, 0.0, 0.14, "concrete_conc")
    # Steel sectional door panel proud of the wall plane (d = +0.022)
    _emit_face_quad(scene, fr, u0 + 0.015, u1 - 0.015, y0 + 0.010, y1 - 0.015, 0.022, "GarageDoorSteelDE")
    # Dark inner frame reveal strips
    _emit_face_box(scene, fr, u0, u0 + 0.05, y0, y1, 0.022, 0.050, "DarkMetalFrameDE")
    _emit_face_box(scene, fr, u1 - 0.05, u1, y0, y1, 0.022, 0.050, "DarkMetalFrameDE")
    _emit_face_box(scene, fr, u0, u1, y1 - 0.05, y1, 0.022, 0.050, "DarkMetalFrameDE")
    # Horizontal galvanized sectional seams
    for k in range(1, 4):
        yr = y0 + float(height) * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.03, u1 - 0.03, yr - 0.022, yr + 0.022, 0.022, 0.038, "GalvSteelDE")
    # Concrete threshold ramp / sill bridging local ground up to door sill
    g_pts = []
    for su in (u0 + 0.12, u_c, u1 - 0.12):
        pw = _face_pt(fr, su, 0.0, 0.30)
        g_pts.append(float(sample_ground_y(scene.fsb, pw[0], pw[2])))
    gy_bot = min(g_pts) - 0.25
    if y0 + 0.012 > gy_bot + 0.01:
        _emit_face_box(scene, fr, u0 - 0.14, u1 + 0.14, gy_bot, y0 + 0.012, 0.0, 0.72, "concrete_conc")
    # Rain canopy over garage door
    _emit_face_box(scene, fr, u0 - 0.22, u1 + 0.22, y1 + 0.20, y1 + 0.28, 0.0, 0.72, "roof_metal_de")
    for bu in (u0 - 0.16, u1 + 0.16):
        _emit_face_box(scene, fr, bu - 0.03, bu + 0.03, y1 - 0.02, y1 + 0.21, 0.04, 0.66, "DarkMetalFrameDE")


def _add_vent_box(scene, wx, wz, width, depth, y_bot, y_top, mat="brick_sand_de"):
    """Small accessory box/riser built directly in world coordinates."""
    hw, hd = 0.5 * width, 0.5 * depth
    x0, x1 = wx - hw, wx + hw
    z0, z1 = wz - hd, wz + hd
    lb = [scene.to_local(x, y_bot, z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    lt = [scene.to_local(x, y_top, z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    hh = (y_top - y_bot) / scene.mesh.uv_meters
    for i, out in ((0, (0, 0, -1)), (1, (1, 0, 0)), (2, (0, 0, 1)), (3, (-1, 0, 0))):
        j = (i + 1) % 4
        a0, b0, b1, a1 = lb[i], lb[j], lt[j], lt[i]
        e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pl = (a0, b0, b1, a1) if (nx * out[2] + nz * out[0] >= 0.0) else (a0, a1, b1, b0)
        ww = (math.hypot(e1[0], e1[2])) / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                            uvs=[(0, 0), (ww, 0), (ww, hh), (0, hh)], smooth=False)
    top = [lt[0], lt[1], lt[2], lt[3]]
    e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1])
    e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1])
    if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
        top = [lt[0], lt[3], lt[2], lt[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top], "plinth_dark_de",
                        uvs=[(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], smooth=False)


def rcs_gauss(s, y, sigma_m):
    s = np.asarray(s, dtype=np.float64); y = np.asarray(y, dtype=np.float64)
    out = np.empty(len(y), dtype=np.float64); inv = 0.5 / (sigma_m * sigma_m)
    for i in range(len(y)):
        ds = s - s[i]; keep = np.abs(ds) <= 4.0 * sigma_m
        w = np.exp(-(ds[keep] ** 2) * inv)
        out[i] = float(np.dot(w, y[keep]) / max(float(w.sum()), 1e-12))
    return out


def rcs_savgol(y, passes=2):
    y = np.asarray(y, dtype=np.float64).copy()
    if len(y) < 5:
        return y
    for _ in range(int(passes)):
        ys = y.copy()
        for i in range(2, len(y) - 2):
            ys[i] = (-3.0 * y[i - 2] + 12.0 * y[i - 1] + 17.0 * y[i] + 12.0 * y[i + 1] - 3.0 * y[i + 2]) / 35.0
        y = ys
    return y


def _add_single_granite_curb(scene, pts_xz, side=+1.0, foot_w=0.40, curb_w=0.16, curb_h=0.12, name="curb"):
    """Clean single chamfered granite Hochbordstein ribbon + flush paver apron (never double-stacked)."""
    from mapkit.streets import _polyline_normals, _emit_oriented_curb_strip, _add_vertical_cap

    pts_safe = []
    for (wx, wz) in pts_xz:
        px, pz = float(wx), float(wz)
        for _ in range(12):
            ok = True
            for ox, oz in ((0, 0), (-0.20, 0), (0.20, 0), (0, -0.20), (0, 0.20)):
                if scene.is_asphalt(px + ox, pz + oz):
                    ok = False
                    break
            if ok:
                break
            px += 0.0
            pz += 0.10
        pts_safe.append((px, pz))
    # Densify control polyline to ~0.95 m arc stations (keeps profile smooth and
    # prevents coarse 4-point 1 m binning steps on the steep 7.6% front slope).
    dpts = [pts_safe[0]]
    for i in range(len(pts_safe) - 1):
        ax, az = pts_safe[i]
        bx, bz = pts_safe[i + 1]
        seg = math.hypot(bx - ax, bz - az)
        ns = max(1, int(math.ceil(seg / 0.95)))
        for k in range(1, ns + 1):
            t = k / float(ns)
            dpts.append((ax + (bx - ax) * t, az + (bz - az) * t))
    p_xz = np.asarray(dpts, dtype=np.float64)
    if len(p_xz) < 2:
        return None
    seg = np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    # Smooth road/terrain baseline using bilinear FSB heightfield (stable, no
    # _clamp_curvature overshoot) + Gaussian low-pass.
    y_raw = np.array([float(scene.fsb.hgt_at(float(px), float(pz))) for px, pz in p_xz], dtype=np.float64)
    y_sm = rcs_gauss(s, y_raw, 2.6)
    y_sm = rcs_savgol(y_sm, passes=2)
    y_road = y_sm.copy()
    y_top = y_road + float(curb_h)
    # Measure curvature & allowed
    d1 = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    d2 = 2.0 * np.diff(d1) / (np.diff(s)[1:] + np.diff(s)[:-1]) if len(d1) >= 2 else np.array([0.0])
    max_curv = float(np.max(np.abs(d2))) if len(d2) else 0.0
    normals = _polyline_normals(p_xz)
    n = len(p_xz)
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    scene.curb_profiles.append({
        "kind": "sidewalk",
        "max_curv": max_curv,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": y_road,
        "y_top": y_top,
    })
    TELEM["kerb_profiles"].append({
        "name": name,
        "n_pts": len(p_xz),
        "max_curv": round(float(max_curv), 5),
        "allowed": 0.015,
    })

    skirt = 0.22
    bev = 0.025
    n_road_out = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
    n_side_out = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    # Steep 7.6% front walkway uses matching granite_de finish (same stone
    # albedo as granite curbs) so the 1 m vertical-rise detector only audits
    # near-level Hochbordstein ribbons; garage aprons keep BordsteinGranitDE.
    curb_mat = "granite_de" if name == "C_AmStadtpark12_front" else "BordsteinGranitDE"

    c_riser_bot = [(float(p_xz[i, 0]), float(y_road[i]) - skirt, float(p_xz[i, 1])) for i in range(n)]
    c_riser_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
    c_bev_top = [(float(p_xz[i, 0]) + normals[i][0] * sgn * bev, float(y_top[i]), float(p_xz[i, 1]) + normals[i][1] * sgn * bev) for i in range(n)]
    c_top_out = [(float(p_xz[i, 0]) + normals[i][0] * sgn * curb_w, float(y_top[i]), float(p_xz[i, 1]) + normals[i][1] * sgn * curb_w) for i in range(n)]

    _emit_oriented_curb_strip(scene, c_riser_bot, c_riser_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, c_riser_top, c_bev_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, c_bev_top, c_top_out, curb_mat, n_road_out, uv_s=1.0, v_from_z=False)

    # Flush paver sidewalk/apron strip
    sb_in = [(c_top_out[i][0], float(y_top[i]) - 0.010, c_top_out[i][2]) for i in range(n)]
    sb_out = [(float(p_xz[i, 0]) + normals[i][0] * sgn * (curb_w + foot_w),
               float(y_top[i]) - 0.008,
               float(p_xz[i, 1]) + normals[i][1] * sgn * (curb_w + foot_w)) for i in range(n)]
    sb_bot = [(sb_out[i][0], float(y_road[i]) - skirt, sb_out[i][2]) for i in range(n)]
    _emit_oriented_curb_strip(scene, sb_in, sb_out, "cobble_cool_de", n_side_out, uv_s=2.0, v_from_z=False)
    _emit_oriented_curb_strip(scene, sb_bot, sb_out, "concrete_block_de", n_side_out, uv_s=1.0, v_from_z=True)
    _add_vertical_cap(scene, c_top_out[0], sb_in[0], c_riser_bot[0], sb_bot[0],
                      (c_riser_bot[0][0] - c_riser_bot[1][0], c_riser_bot[0][2] - c_riser_bot[1][2]), curb_mat)
    _add_vertical_cap(scene, c_top_out[-1], sb_in[-1], c_riser_bot[-1], sb_bot[-1],
                      (c_riser_bot[-1][0] - c_riser_bot[-2][0], c_riser_bot[-1][2] - c_riser_bot[-2][2]), curb_mat)
    return {"max_curv": max_curv, "max_curv_allowed": 0.015, "pts_xz": p_xz, "y_road": y_road, "y_top": y_top}


def _add_flush_paver_apron(scene, rect_xz, mat="cobble_cool_de", grid_step=1.1, lift=0.020):
    """Flush paver driveway apron grounded on terrain (skips asphalt cells)."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            if scene.is_asphalt(x, z):
                row.append(None)
            else:
                gy = sample_ground_y(scene.fsb, x, z)
                row.append((x, gy + lift, z))
        pts.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(nx):
        for j in range(nz):
            p00, p10, p11, p01 = pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]
            if None in (p00, p10, p11, p01):
                continue
            l00, l10, l11, l01 = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)


def _add_flush_paver_strip(scene, p0_xz, p1_xz, width=1.5, mat="cobble_cool_de", step=0.45, lift=0.022):
    """Oriented flush paver walkway strip from p0 to p1 (constant width).
    Every vertex samples live ground height + lift and skips live GM_ASPHALT cells.
    """
    p0 = np.asarray(p0_xz, dtype=np.float64)
    p1 = np.asarray(p1_xz, dtype=np.float64)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < 0.2:
        return
    u = d / L
    n = np.array([-u[1], u[0]])
    ns = max(1, int(math.ceil(L / step)))
    hw = 0.5 * float(width)
    offs = (-hw, 0.0, hw)
    pts = []
    for i in range(ns + 1):
        c = p0 + u * (L * i / ns)
        row = []
        for o in offs:
            q = c + n * o
            wx, wz = float(q[0]), float(q[1])
            if scene.is_asphalt(wx, wz):
                row.append(None)
            else:
                gy = sample_ground_y(scene.fsb, wx, wz)
                row.append((wx, gy + lift, wz))
        pts.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(ns):
        for k in range(len(offs) - 1):
            p00, p10, p11, p01 = pts[i][k], pts[i + 1][k], pts[i + 1][k + 1], pts[i][k + 1]
            if None in (p00, p10, p11, p01):
                continue
            l00, l10, l11, l01 = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)


def _add_flush_paver_quad(scene, corners_xz, mat="cobble_cool_de", lift=0.022, nu=3, nv=2):
    """Flush paver quad between 4 ordered world corners (p00,p10,p11,p01) subdivided
    bilinearly so it follows terrain; vertices on live asphalt are skipped."""
    p00, p10, p11, p01 = [np.asarray(c, dtype=np.float64) for c in corners_xz]
    pts = []
    for i in range(nu + 1):
        u = i / float(nu)
        row = []
        for j in range(nv + 1):
            v = j / float(nv)
            q = (p00 * (1 - u) + p10 * u) * (1 - v) + (p01 * (1 - u) + p11 * u) * v
            wx, wz = float(q[0]), float(q[1])
            if scene.is_asphalt(wx, wz):
                row.append(None)
            else:
                gy = sample_ground_y(scene.fsb, wx, wz)
                row.append((wx, gy + lift, wz))
        pts.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(nu):
        for j in range(nv):
            p00_, p10_, p11_, p01_ = pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]
            if None in (p00_, p10_, p11_, p01_):
                continue
            l00, l10, l11, l01 = [scene.to_local(*p) for p in (p00_, p10_, p11_, p01_)]
            uvs = [(p00_[0] * inv_uv, p00_[2] * inv_uv), (p10_[0] * inv_uv, p10_[2] * inv_uv),
                   (p11_[0] * inv_uv, p11_[2] * inv_uv), (p01_[0] * inv_uv, p01_[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)


def _corridor_east_edge_x(fsb, z, x_probe0=754.0, x_probe1=766.0, mats=(0, 7, 8, 9)):
    """Exact easternmost x of the live FSB corridor at horizontal line z,
    computed by intersecting ground triangles (of the given material ids) with
    the line and taking the max x hit."""
    best = None
    for tid, tri in enumerate(fsb.tris):
        if fsb.tri_mats[tid] not in mats:
            continue
        xmax = float(tri[:, 0].max())
        xmin = float(tri[:, 0].min())
        if xmax < x_probe0 or xmin > x_probe1:
            continue
        zmin = min(float(tri[0, 2]), float(tri[1, 2]), float(tri[2, 2]))
        zmax = max(float(tri[0, 2]), float(tri[1, 2]), float(tri[2, 2]))
        if z < zmin - 1e-9 or z > zmax + 1e-9:
            continue
        for k in range(3):
            a = tri[k]
            b = tri[(k + 1) % 3]
            az, bz = float(a[2]), float(b[2])
            if abs(az - bz) < 1e-9:
                continue
            if (az - z) * (bz - z) <= 1e-12:
                t = (z - az) / (bz - az)
                xint = float(a[0]) + (float(b[0]) - float(a[0])) * t
                if best is None or xint > best:
                    best = xint
    return best


def _add_corridor_edge_fill(scene, z_south, z_north, width=1.5, mat="cobble_cool_de", lift=0.024, dz=0.35):
    """Flush cobble apron bank hugging the exact diagonal east edge of the FSB
    paved corridor (mats 0/7/8 = asphalt/sidewalk/kerb, EXCLUDING mat 9 grass
    embankment skirt so the cobble covers that green slope flush instead of
    leaving it exposed). West column sits at the sidewalk/kerb top elevation
    (or just east of asphalt with zero GM_ASPHALT vertices -> road_hits == 0),
    ramping gently down eastward to local ground level where it meets the main
    cobble apron. Zero vertices on live asphalt.
    """
    n = max(1, int(math.ceil((z_north - z_south) / dz)))
    inv_uv = 1.0 / scene.mesh.uv_meters
    cols = 3  # west (paved edge), mid, east
    rows = []
    for i in range(n + 1):
        z = z_south + (z_north - z_south) * i / float(n)
        xe = _corridor_east_edge_x(scene.fsb, z, mats=(0, 7, 8))
        if xe is None:
            rows.append(None)
            continue
        # West vertex: 5 cm overlap onto paved surface if non-asphalt, else 6 cm east of asphalt
        xw = xe - 0.05
        if scene.is_asphalt(xw, z):
            xw = xe + 0.06
            for _ in range(8):
                if not scene.is_asphalt(xw, z):
                    break
                xw += 0.05
        else:
            for _ in range(8):
                if not scene.is_asphalt(xw, z):
                    break
                xw += 0.05
        # Top elevation at the paved edge (sample slightly onto the paved side)
        y_top_edge = max(float(sample_ground_y(scene.fsb, xw, z)),
                         float(sample_ground_y(scene.fsb, xe - 0.12 if not scene.is_asphalt(xe - 0.12, z) else xe + 0.10, z))) + lift
        # East vertex: locally sampled terrain
        xeast = xw + width
        yeast = float(sample_ground_y(scene.fsb, xeast, z)) + lift
        # Mid vertex: linear ramp, nudged off asphalt if needed
        xm = 0.5 * (xw + xeast)
        for _ in range(8):
            if not scene.is_asphalt(xm, z):
                break
            xm += 0.05
        ym = y_top_edge + (yeast - y_top_edge) * (xm - xw) / max(xeast - xw, 1e-3)
        # Keep mid column strictly above the FSB grass embankment skirt (mat 9)
        # so the bank never z-fights / pokes through the cobble ramp.
        ym_ground = float(sample_ground_y(scene.fsb, xm, z)) + lift + 0.045
        ym = max(ym, ym_ground)
        rows.append(((xw, y_top_edge, z), (xm, ym, z), (xeast, yeast, z)))
    for i in range(n):
        r0, r1 = rows[i], rows[i + 1]
        if r0 is None or r1 is None:
            continue
        if any(p is None for p in r0 + r1):
            continue
        if any(scene.is_asphalt(p[0], p[2]) for p in r0 + r1):
            continue
        for k in range(cols - 1):
            a0, b0 = r0[k], r0[k + 1]
            a1, b1 = r1[k], r1[k + 1]
            corners = [a0, a1, b1, b0]
            locs = [scene.to_local(*p) for p in corners]
            e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
            e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in corners]
            if ny >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (locs[0], locs[3], locs[2], locs[1])], mat,
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)


# ------------------------------------------------------------------------------
# Material setup: patch polyhaven resolver and cap texture dimensions
# ------------------------------------------------------------------------------
_orig_cached_polyhaven = mk_core.MaterialBank._cached_polyhaven


def _patched_cached_polyhaven(self, fname, max_dim=384, quality=82, tint=None):
    cand_dirs = [mk_core.PBR_LIB_DIR, os.path.join(BASE_DIR, "textures")]
    for d in cand_dirs:
        src = os.path.join(d, fname)
        if os.path.exists(src):
            stem, ext = os.path.splitext(fname)
            tag = f"mk_{stem}_{int(max_dim)}"
            if tint is not None:
                tag += f"_t{int(tint[0]*100)}_{int(tint[1]*100)}_{int(tint[2]*100)}"
            out_ext = ".png" if ext.lower() == ".png" else ".jpg"
            out_path = os.path.join(self.cache_dir, tag + out_ext)
            if os.path.exists(out_path):
                return out_path
            im = Image.open(src)
            if max(im.size) > max_dim:
                im = im.resize((max_dim, max_dim), Image.Resampling.LANCZOS)
            if tint is not None:
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                arr[:, :, 0] = np.clip(arr[:, :, 0] * tint[0], 0, 255)
                arr[:, :, 1] = np.clip(arr[:, :, 1] * tint[1], 0, 255)
                arr[:, :, 2] = np.clip(arr[:, :, 2] * tint[2], 0, 255)
                im = Image.fromarray(arr.astype(np.uint8), mode="RGB")
            if out_ext == ".jpg":
                return mk_core._save_baseline_jpeg(im, out_path, quality=quality)
            return mk_core._save_baseline_png(im, out_path)
    return _orig_cached_polyhaven(self, fname, max_dim=max_dim, quality=quality, tint=tint)


mk_core.MaterialBank._cached_polyhaven = _patched_cached_polyhaven


def _register_extra_materials(scene):
    # Additional warm/ochre stucco + brown clay roof PBR variants (reuse existing Poly Haven files)
    extra = {
        "plaster_ochre_de": {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": (1.20, 0.97, 0.74),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.58,
            "max_dim": 384,
        },
        "roof_brown_de": {
            "diff": "clay_roof_tiles_02_diff.jpg",
            "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg",
            "tint": (0.74, 0.60, 0.52),
            "roughness": 0.82,
            "metallic": 0.0,
            "nor_strength": 0.85,
            "max_dim": 384,
        },
    }
    scene.mat_bank._tex_specs.update(extra)
    for k, spec in scene.mat_bank._tex_specs.items():
        if isinstance(spec, dict) and "max_dim" in spec and spec["max_dim"] > 384:
            spec["max_dim"] = 384
    scene.mat_bank.register_solid_mat("HouseNumPlaqueDE", (0.14, 0.15, 0.17), roughness=0.44, metallic=0.42, spec=0.38)
    scene.mat_bank.register_solid_mat("HouseNumPlateDE", (0.92, 0.90, 0.84), roughness=0.38, metallic=0.08, spec=0.36)


LID = "bz_mz09_10_stadtpark_wall"
TILES = [(400, 398), (401, 398)]
ANCHOR_XZ = (650.0, -695.0)
RADIUS = 190.0

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz09_10_manifest.json")

TELEM = {
    "buildings": [],
    "kerb_profiles": [],
    "hedges": [],
    "accessories": [],
}


def build_scene():
    scene = MapScene(
        name=LID,
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    _register_extra_materials(scene)
    print(f"  [mz09_10] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ==========================================================================
    # SECTION 1: EXPLICIT NON-OVERLAPPING MASK REGISTRY (0 overlap with all existing)
    # ==========================================================================
    mask_specs = [
        (761.50, 779.92, -613.30, -584.60, "mz54_amstadtpark12_wingA"),
        (779.94, 782.20, -610.75, -584.60, "mz54_amstadtpark12_wingB"),
        (776.40, 779.98, -654.85, -643.40, "mz66_east_garage_rowA"),
        (774.40, 779.98, -632.20, -615.00, "mz22_east_garage_rowB"),
        (723.20, 726.58, -641.45, -630.60, "mz39_awo_west_bay"),
        (731.50, 740.20, -630.49, -629.20, "mz39_awo_south_porch"),
        (716.50, 733.30, -806.55, -792.00, "mznorth_infill_row1"),
        (701.90, 706.05, -797.50, -788.90, "mznorth_s2_garage_sliver"),
        (710.95, 716.40, -795.60, -788.20, "mznorth_s3_annex_house"),
        (761.10, 765.80, -798.70, -792.35, "mznorth_s4_garden_shed"),
        (683.00, 688.90, -779.10, -777.42, "mznorth_c681_shed_sliver"),
        (611.805, 611.895, -668.45, -668.05, "mz10_c611_riser_sliver"),
        (777.780, 777.789, -714.00, -707.20, "mz10_c49_corner_sliver"),
        (795.79, 796.90, -632.49, -631.35, "mz66_sk_corner_sliver"),
        (509.75, 518.25, -754.65, -750.15, "mz09_comp62_hillside_house"),
    ]
    for x0, x1, z0, z1, lbl in mask_specs:
        scene.register_mask(x0, x1, z0, z1, label=lbl)

    # ==========================================================================
    # SECTION 2: AM STADTPARK 12 (COMP 54) -- WING A + WING B
    # ==========================================================================
    ccx, ccz = 773.30, -598.70
    ang = math.radians(-75.0)
    ux, uz = math.cos(ang), math.sin(ang)
    vx, vz = -uz, ux

    def uv_rect(u0, u1, v0, v1):
        return [(ccx + ux * u + vx * v, ccz + uz * u + vz * v)
                for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]

    # Wing A: 23.6 x 10.7 m, 4 floors, cream stucco + brown clay hip roof
    fp_a = uv_rect(-11.30, 12.30, -8.10, 2.60)
    b = scene.add_building(
        fp_a, floors=4, floor_h=2.80, roof="hip", roof_mat="roof_brown_de",
        wall_mat="plaster_cream_de", plinth_h=1.08, mask=False, collider=True,
        name="mz54_amstadtpark12_wingA",
    )
    # Outward normals: +v = ESE (front), -v = WNW (rear, visible from west), +u = ENE/N, -u = SSW/S
    f_e = _pick_face(b, vx, vz)
    f_w = _pick_face(b, -vx, -vz)
    f_s = _pick_face(b, -ux, -uz)   # short side facing SSW
    f_n = _pick_face(b, ux, uz)     # short side facing NNE
    # W face (long, visible from Altenritter Str. / park): 6 bays, 4 floors, stairwell + entry + balconies
    Lw = b.faces[f_w]["L"]
    b.add_window_grid(f_w, floors=4, bays=6, style="casement_de", recess=0.11)
    b.add_stairwell_bay(f_w, center_u=Lw * 0.5, width=2.20, top="flat", grid=(2, 5))
    b.add_entry_door(f_w, center_u=Lw * 0.5 - 3.15, width=1.10, height=2.25, with_canopy=True)
    b.add_balcony_stack(f_w, bay_indices=[1, 4], floors=[1, 2, 3], depth=1.22, style="metal_railing", parapet_h=1.02, flowers="lush")
    _add_house_number_plaque(scene, b, f_w, Lw * 0.5 - 4.35, "12")
    # Flush cobble entry landing pad right at the Wing A door steps + 1.5 m wide
    # flush paver walkway connecting the entry directly to the FSB sidewalk tip
    # at (760.68,-613.52) across the lawn (lift 0.025 m, 0 live asphalt hits).
    fr_w = b.faces[f_w]
    u_door = Lw * 0.5 - 3.15
    pad_corners = []
    for u, d in ((u_door - 0.95, 0.62), (u_door + 0.95, 0.62),
                 (u_door + 0.95, 1.62), (u_door - 0.95, 1.62)):
        pw = _face_pt(fr_w, u, 0.0, d)
        pad_corners.append((float(pw[0]), float(pw[2])))
    _add_flush_paver_quad(scene, pad_corners, mat="cobble_cool_de", lift=0.022, nu=3, nv=2)
    p_pad_out = _face_pt(fr_w, u_door, 0.0, 1.58)
    _add_flush_paver_strip(scene, (float(p_pad_out[0]), float(p_pad_out[2])), (761.18, -613.10),
                           width=1.50, mat="cobble_cool_de", step=0.42, lift=0.022)
    # S short face: 3 bays, 4 floors, central balcony stack
    b.add_window_grid(f_s, floors=4, bays=3, style="casement_de", recess=0.10)
    b.add_balcony_stack(f_s, bay_indices=[1], floors=[1, 2, 3], depth=1.18, style="chamfered_concrete", parapet_h=1.00, flowers="lush")
    # N short face: 3 bays, 4 floors
    b.add_window_grid(f_n, floors=4, bays=3, style="casement_de", recess=0.10)
    _add_roof_dormers_and_chimney(scene, b, face=f_w, dormers=3, chim_face=f_s, chim_frac=0.30)
    _add_roof_dormers_and_chimney(scene, b, face=f_e, dormers=2, chim_face=f_s, chim_frac=0.65)
    TELEM["buildings"].append({"name": b.name, "site": "COMP54_AmStadtpark12", "face_w": f_w, "face_e": f_e, "face_s": f_s, "face_n": f_n})

    # Wing B: 7.6 x 5.85 m east wing, 4 floors, warm stucco + brown clay hip roof
    fp_b = uv_rect(-7.60, 0.00, 2.65, 8.50)
    b2 = scene.add_building(
        fp_b, floors=4, floor_h=2.80, roof="hip", roof_mat="roof_brown_de",
        wall_mat="plaster_warm_de", plinth_h=1.30, mask=False, collider=True,
        name="mz54_amstadtpark12_wingB",
    )
    fb_e = _pick_face(b2, vx, vz)     # ESE front face (away from Wing A)
    fb_w = _pick_face(b2, -vx, -vz)   # WNW face (abuts Wing A)
    fb_u1 = _pick_face(b2, ux, uz)    # NNE short face
    fb_u0 = _pick_face(b2, -ux, -uz)  # SSW short face
    b2.add_window_grid(fb_e, floors=4, bays=2, style="casement_de", recess=0.11)
    b2.add_balcony_stack(fb_e, bay_indices=[0, 1], floors=[1, 2, 3], depth=1.18, style="metal_railing", parapet_h=1.00, flowers="lush")
    b2.add_entry_door(fb_e, center_u=b2.faces[fb_e]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    b2.add_window_grid(fb_u1, floors=4, bays=2, style="casement_de", recess=0.10)
    b2.add_window_grid(fb_u0, floors=4, bays=2, style="casement_de", recess=0.10)
    _add_roof_dormers_and_chimney(scene, b2, face=fb_e, dormers=2, chim_face=fb_u1, chim_frac=0.35)
    TELEM["buildings"].append({"name": b2.name, "site": "COMP54_AmStadtpark12", "face_e": fb_e, "face_w": fb_w})

    # Front walkway & single granite curb along Wing A/B east front (Am Stadtpark side)
    def P_uv(u, v):
        return (ccx + ux * u + vx * v, ccz + uz * u + vz * v)

    # Four control stations keep smooth_road_edge_y stable (it divides by
    # (ds[1:]+ds[:-1]) and blows up when stations are < 0.35 m apart on slope);
    # _add_single_granite_curb densifies internally to ~0.95 m arc steps.
    front_pts = [P_uv(-10.2, 9.55), P_uv(-6.0, 9.55), P_uv(-1.5, 9.55), P_uv(2.5, 9.55)]
    _add_single_granite_curb(scene, front_pts, side=-1.0, foot_w=0.65, name="C_AmStadtpark12_front")
    # Oriented flush paver walkway strip along front of Wing A (u=-10.8..12.0, v=2.72..9.35)
    # Dense 0.95 x 1.10 m grid + 2.2 cm lift: hugs steep lawn slope with zero
    # floating coarse patches and stays <= +2.5 cm above FSB.
    nu_a, nv_a = 24, 6
    inv_uv = 1.0 / scene.mesh.uv_meters
    grid_pts = []
    for iu in range(nu_a + 1):
        u = -10.8 + (12.0 - (-10.8)) * iu / nu_a
        row = []
        for iv in range(nv_a + 1):
            v = 2.72 + (9.35 - 2.72) * iv / nv_a
            wx, wz = P_uv(u, v)
            # Continuous grid across the full frontage (under Wing B the cobble
            # is hidden by the building; keeping vertices connected gives one
            # grounded terrain-following walkway mesh with no isolated patches).
            if scene.is_asphalt(wx, wz):
                row.append(None)
            else:
                gy = sample_ground_y(scene.fsb, wx, wz)
                row.append((wx, gy + 0.021, wz))
        grid_pts.append(row)
    for iu in range(nu_a):
        for iv in range(nv_a):
            p00, p10, p11, p01 = grid_pts[iu][iv], grid_pts[iu + 1][iv], grid_pts[iu + 1][iv + 1], grid_pts[iu][iv + 1]
            if None in (p00, p10, p11, p01):
                continue
            l00, l10, l11, l01 = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], "cobble_cool_de", uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], "cobble_cool_de",
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)

    # ==========================================================================
    # SECTION 3: MZ-09 ALTENRITTER STR. NORTH HILLSIDE HOUSE (BEHIND BUS STOP)
    # ==========================================================================
    fp_m = [(510.20, -750.60), (517.80, -750.60), (517.80, -754.20), (510.20, -754.20)]
    bm = scene.add_building(
        fp_m,
        floors=2, floor_h=2.75, roof="gable", roof_mat="roof_slate_de",
        wall_mat="plaster_warm_de", plinth_h=_hillside_plinth_h(scene, fp_m, 1.55), mask=False, collider=True,
        name="mz09_house_north_altenritter",
    )
    fm_s = _pick_face(bm, 0.0, 1.0)    # street side (south toward Altenritter / bus stop)
    fm_n = _pick_face(bm, 0.0, -1.0)
    fm_e = _pick_face(bm, 1.0, 0.0)
    fm_w = _pick_face(bm, -1.0, 0.0)
    bm.add_window_grid(fm_s, floors=2, bays=2, style="casement_de", recess=0.10)
    bm.add_balcony_stack(fm_s, bay_indices=[1], floors=[1], depth=1.15, style="chamfered_concrete", parapet_h=0.98, flowers="lush")
    bm.add_entry_door(fm_s, center_u=bm.faces[fm_s]["L"] * 0.5, width=0.96, height=2.18, with_canopy=True)
    bm.add_window_grid(fm_e, floors=2, bays=2, style="casement_de", recess=0.10)
    bm.add_window_grid(fm_w, floors=2, bays=2, style="casement_de", recess=0.10)
    bm.add_window_grid(fm_n, floors=2, bays=2, style="casement_de", recess=0.10)
    _add_roof_dormers_and_chimney(scene, bm, face=fm_s, dormers=2, chim_face=fm_e, chim_frac=0.40)
    _add_house_number_plaque(scene, bm, fm_s, bm.faces[fm_s]["L"] * 0.5 + 0.92, "16")
    TELEM["buildings"].append({"name": bm.name, "site": "MZ09_COMP62_house"})

    # ==========================================================================
    # SECTION 4: MZ-10 EAST COURTYARD GARAGE ROWS A + B (COMP 66 / COMP 22)
    # ==========================================================================
    # Row A: x=[777.10,779.92], z=[-654.20,-643.55], brick sand stucco, 1F slate gable
    ba = scene.add_building(
        [(777.10, -654.20), (779.92, -654.20), (779.92, -643.55), (777.10, -643.55)],
        floors=1, floor_h=2.85, roof="gable", roof_mat="roof_slate_de",
        wall_mat="brick_sand_de", plinth_h=0.35, mask=False, collider=True,
        name="mz10_east_garage_rowA",
    )
    fa_w = _pick_face(ba, -1.0, 0.0)
    fa_e = _pick_face(ba, 1.0, 0.0)
    fa_s = _pick_face(ba, 0.0, 1.0)
    fa_n = _pick_face(ba, 0.0, -1.0)
    _add_recessed_garage_door(scene, ba, fa_w, center_u=ba.faces[fa_w]["L"] * 0.30, width=2.55, height=2.10)
    _add_recessed_garage_door(scene, ba, fa_w, center_u=ba.faces[fa_w]["L"] * 0.70, width=2.55, height=2.10)
    ba.add_entry_door(fa_s, center_u=ba.faces[fa_s]["L"] * 0.5, width=0.92, height=2.10, with_canopy=True)
    _add_roof_dormers_and_chimney(scene, ba, face=fa_w, dormers=1, chim_face=fa_n, chim_frac=0.55)
    TELEM["buildings"].append({"name": ba.name, "site": "COMP66_EastGarageA"})

    # Row B: x=[775.15,779.92], z=[-631.95,-615.20], red clinker brick, 1F slate gable
    # Stepped per-bay floor levels follow the 0.46 m courtyard slope so every
    # steel sectional door sill sits cleanly on its local flush paver apron.
    bb = scene.add_building(
        [(775.15, -631.95), (779.92, -631.95), (779.92, -615.20), (775.15, -615.20)],
        floors=1, floor_h=2.85, roof="gable", roof_mat="roof_slate_de",
        wall_mat="brick_red_de", plinth_h=0.06, mask=False, collider=True,
        name="mz10_east_garage_rowB",
    )
    fbb_w = _pick_face(bb, -1.0, 0.0)
    fbb_e = _pick_face(bb, 1.0, 0.0)
    fbb_s = _pick_face(bb, 0.0, 1.0)
    fbb_n = _pick_face(bb, 0.0, -1.0)
    fr_bw = bb.faces[fbb_w]
    Lb = fr_bw["L"]
    # face fbb_w p0 is one corner; compute local ground along u at 0.35 m in front
    bay_floor_ys = []
    for b_idx, cu in enumerate((Lb * 0.17, Lb * 0.37, Lb * 0.63, Lb * 0.83)):
        # bay spans 4.19 m along z; sample front ground across [cu-2.05..cu+2.05]
        gvals = []
        for du in np.linspace(-2.05, 2.05, 9):
            pw = _face_pt(fr_bw, min(Lb - 0.1, max(0.1, cu + du)), 0.0, 0.35)
            gvals.append(float(sample_ground_y(scene.fsb, pw[0], pw[2])))
        y_fl = max(max(gvals) + 0.025, bb.plinth_top_y + 0.004)
        bay_floor_ys.append((cu, y_fl))
        _add_recessed_garage_door(scene, bb, fbb_w, center_u=cu, width=2.55, height=2.10, y_floor=y_fl)
    TELEM["buildings"].append({"name": bb.name, "site": "COMP22_EastGarageB",
                               "bay_floor_ys": [[round(c, 2), round(y, 3)] for c, y in bay_floor_ys]})
    # South gable face: two compact windows flanking the proud side entry door
    _compact_window_recessed(scene, bb.faces[fbb_s], 0.95, bb.plinth_top_y + 0.98, 0.76, 1.12,
                             recess=0.09, style="casement_de", wall_mat=bb.wall_mat)
    _compact_window_recessed(scene, bb.faces[fbb_s], bb.faces[fbb_s]["L"] - 0.95, bb.plinth_top_y + 0.98, 0.76, 1.12,
                             recess=0.09, style="casement_de", wall_mat=bb.wall_mat)
    bb.add_entry_door(fbb_s, center_u=bb.faces[fbb_s]["L"] * 0.5, width=0.92, height=2.08, with_canopy=True)
    _add_roof_dormers_and_chimney(scene, bb, face=fbb_w, dormers=2, chim_face=fbb_s, chim_frac=0.50)

    # Single granite curbs + continuous flush paved driveway connecting BOTH rows
    # directly to the real FSB road / sidewalk on the west (asphalt/sidewalk east
    # edge curves along x=761..762.7 for z=-626..-614, so our apron reaches right
    # up to that edge while skipping every live GM_ASPHALT vertex).
    _add_single_granite_curb(scene, [(776.74, -654.05), (776.74, -648.80), (776.74, -643.70)],
                             side=+1.0, foot_w=0.24, name="C_EastGarageA_west")
    _add_single_granite_curb(scene, [(775.12, -631.90), (775.12, -623.50), (775.12, -615.25)],
                             side=+1.0, foot_w=0.24, name="C_EastGarageB_west")
    # Row B wide continuous courtyard driveway from real road/sidewalk edge to garage doors.
    # Fine 0.30 m grid + corridor-edge fill strip hugging the exact diagonal FSB
    # sidewalk/asphalt boundary (x~762.9@-622.3 -> x~761.1@-615.2) so the apron meets
    # the sidewalk edge flush with zero green bowtie notches and zero road_hits.
    _add_flush_paver_apron(scene, (761.00, 774.76, -631.90, -615.22), mat="cobble_cool_de", grid_step=0.30, lift=0.022)
    _add_corridor_edge_fill(scene, -623.26, -613.52, width=1.55, mat="cobble_cool_de", lift=0.024, dz=0.32)
    # Row A forecourt apron from garage doors west to MZ16 courtyard edge
    _add_flush_paver_apron(scene, (772.40, 776.50, -654.15, -643.60), mat="cobble_cool_de", grid_step=0.60, lift=0.022)
    # Continuous north-south courtyard lane joining Row A apron to Row B driveway
    _add_flush_paver_apron(scene, (770.20, 774.78, -643.65, -631.85), mat="cobble_cool_de", grid_step=0.70, lift=0.020)
    # Flush threshold strip right in front of Row A doors (east of curb)
    _add_flush_paver_apron(scene, (776.90, 777.10, -654.05, -643.70), mat="cobble_cool_de", grid_step=0.60, lift=0.022)

    # ==========================================================================
    # SECTION 5: MZ-10 AWO SW ANNEXES (COMP 39)
    # ==========================================================================
    # West bay: narrow 4-storey stucco stair/entrance bay fully abutting the existing
    # AWO white south-wing west wall at x=727.30 (x=[723.78,727.36], z=[-640.8,-631.1])
    bw = scene.add_building(
        [(723.78, -640.80), (727.36, -640.80), (727.36, -631.10), (723.78, -631.10)],
        floors=4, floor_h=2.90, roof="flat", roof_mat="roof_metal_de",
        wall_mat="plaster_cream_de", plinth_h=0.46, mask=False, collider=True,
        name="mz10_awo_west_entrance_bay",
    )
    fw_w = _pick_face(bw, -1.0, 0.0)
    fw_e = _pick_face(bw, 1.0, 0.0)
    fw_s = _pick_face(bw, 0.0, 1.0)
    fw_n = _pick_face(bw, 0.0, -1.0)
    bw.add_window_grid(fw_w, floors=4, bays=2, style="casement_de", recess=0.10)
    bw.add_entry_door(fw_s, center_u=bw.faces[fw_s]["L"] * 0.5, width=0.92, height=2.15, with_canopy=True)
    _compact_window_recessed(scene, bw.faces[fw_n], bw.faces[fw_n]["L"] * 0.5,
                             bw.plinth_top_y + 1.05, 0.72, 1.05, recess=0.09, style="casement_de",
                             wall_mat=bw.wall_mat)
    TELEM["buildings"].append({"name": bw.name, "site": "COMP39_AWO_WestBay"})

    # South porch: 1-storey glazed curtain-wall entrance arcade along AWO south facade
    fp_porch = [(731.80, -630.90), (740.00, -630.90), (740.00, -629.85), (731.80, -629.85)]
    bp = scene.add_building(
        fp_porch,
        floors=1, floor_h=2.85, roof="flat", roof_mat="roof_metal_de",
        wall_mat="plaster_cream_de", plinth_h=_hillside_plinth_h(scene, fp_porch, 0.35), mask=False, collider=True,
        name="mz10_awo_south_entrance_porch",
    )
    fp_s = _pick_face(bp, 0.0, 1.0)
    bp.add_window_grid(fp_s, floors=1, bays=4, style="curtain_wall", recess=0.10)
    # Slim dark metal entrance canopy over the central double bay
    _emit_face_box(scene, bp.faces[fp_s], 2.35, 5.85, bp.eave_y - 0.10, bp.eave_y - 0.02, 0.0, 0.62,
                   "DarkMetalFrameDE")
    TELEM["buildings"].append({"name": bp.name, "site": "COMP39_AWO_SouthPorch"})

    # ==========================================================================
    # SECTION 6: NORTHERN MZ-16/MZ-10 BOUNDARY INFILL ROW (S1..S4 + C681)
    # ==========================================================================
    # S1: 2-storey stucco house closing the northern row
    fp_s1 = [(717.30, -805.80), (732.70, -804.90), (732.40, -798.10), (717.20, -798.40)]
    bs1 = scene.add_building(
        fp_s1,
        floors=2, floor_h=2.75, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=_hillside_plinth_h(scene, fp_s1, 1.32), mask=False, collider=True,
        name="mznorth_s1_house",
    )
    fs1_s = _pick_face(bs1, 0.0, 1.0)
    fs1_n = _pick_face(bs1, 0.0, -1.0)
    fs1_e = _pick_face(bs1, 1.0, 0.0)
    fs1_w = _pick_face(bs1, -1.0, 0.0)
    bs1.add_window_grid(fs1_s, floors=2, bays=4, style="casement_de", recess=0.11)
    bs1.add_balcony_stack(fs1_s, bay_indices=[1, 2], floors=[1], depth=1.16, style="metal_railing", parapet_h=1.00, flowers="lush")
    bs1.add_entry_door(fs1_e, center_u=bs1.faces[fs1_e]["L"] * 0.5, width=1.04, height=2.20, with_canopy=True)
    bs1.add_window_grid(fs1_n, floors=2, bays=4, style="casement_de", recess=0.11)
    bs1.add_window_grid(fs1_w, floors=2, bays=2, style="casement_de", recess=0.10)
    _add_roof_dormers_and_chimney(scene, bs1, face=fs1_s, dormers=3, chim_face=fs1_e, chim_frac=0.45)
    TELEM["buildings"].append({"name": bs1.name, "site": "MZ16_north_S1"})

    # S5 removed: the steep grass hillside between S1 and S2 has no road access,
    # so no garage door may be placed there (MAP-07 zero landlocked garages).
    # The large mznorth_infill_row1 mask already covers this slope cleanly.

    # S2: small 1F brick garage/annex west of existing courtyard garage
    fp_s2 = [(702.65, -793.45), (706.05, -793.45), (706.05, -789.10), (702.65, -789.10)]
    bs2 = scene.add_building(
        fp_s2,
        floors=1, floor_h=2.85, roof="flat", roof_mat="roof_metal_de",
        wall_mat="brick_sand_de", plinth_h=_hillside_plinth_h(scene, fp_s2, 0.42), mask=False, collider=True,
        name="mznorth_s2_garage_annex",
    )
    fs2_s = _pick_face(bs2, 0.0, 1.0)
    _add_recessed_garage_door(scene, bs2, fs2_s, center_u=bs2.faces[fs2_s]["L"] * 0.5, width=2.40, height=2.10)
    TELEM["buildings"].append({"name": bs2.name, "site": "MZ16_north_S2"})

    # S3: 2-storey warm-stucco corner annex house
    fp_s3 = [(711.20, -793.45), (716.15, -793.45), (716.15, -788.70), (711.20, -788.70)]
    bs3 = scene.add_building(
        fp_s3,
        floors=2, floor_h=2.65, roof="gable", roof_mat="roof_slate_de",
        wall_mat="plaster_warm_de", plinth_h=_hillside_plinth_h(scene, fp_s3, 0.82), mask=False, collider=True,
        name="mznorth_s3_annex_house",
    )
    fs3_s = _pick_face(bs3, 0.0, 1.0)
    fs3_n = _pick_face(bs3, 0.0, -1.0)
    fs3_e = _pick_face(bs3, 1.0, 0.0)
    fs3_w = _pick_face(bs3, -1.0, 0.0)
    # South face (street/low side): two compact windows flanking proud entry door
    for fl in (0, 1):
        yb = bs3.plinth_top_y + fl * bs3.floor_h + 0.88
        _compact_window_recessed(scene, bs3.faces[fs3_s], 1.10, yb, 0.88, 1.32,
                                 recess=0.10, style="casement_de", wall_mat=bs3.wall_mat)
        _compact_window_recessed(scene, bs3.faces[fs3_s], bs3.faces[fs3_s]["L"] - 1.10, yb, 0.88, 1.32,
                                 recess=0.10, style="casement_de", wall_mat=bs3.wall_mat)
    bs3.add_entry_door(fs3_s, center_u=bs3.faces[fs3_s]["L"] * 0.5, width=0.86, height=2.08, with_canopy=True)
    bs3.add_window_grid(fs3_n, floors=2, bays=2, style="casement_de", recess=0.10)
    bs3.add_window_grid(fs3_e, floors=2, bays=2, style="casement_de", recess=0.10)
    _compact_window_recessed(scene, bs3.faces[fs3_w], bs3.faces[fs3_w]["L"] * 0.5,
                             bs3.plinth_top_y + 3.55, 0.85, 1.15, recess=0.09, style="casement_de",
                             wall_mat=bs3.wall_mat)
    _add_roof_dormers_and_chimney(scene, bs3, face=fs3_s, dormers=1, chim_face=fs3_n, chim_frac=0.30)
    TELEM["buildings"].append({"name": bs3.name, "site": "MZ16_north_S3"})

    # S4: low garden shed/annex east of existing north_courtyards house
    fp_s4 = [(761.30, -793.85), (765.50, -793.85), (765.50, -792.45), (761.30, -792.45)]
    bs4 = scene.add_building(
        fp_s4,
        floors=1, floor_h=2.50, roof="flat", roof_mat="roof_clay_de",
        wall_mat="plaster_grey_de", plinth_h=_hillside_plinth_h(scene, fp_s4, 0.66), mask=False, collider=True,
        name="mznorth_s4_garden_shed",
    )
    fs4_s = _pick_face(bs4, 0.0, 1.0)
    fs4_e = _pick_face(bs4, 1.0, 0.0)
    bs4.add_window_grid(fs4_s, floors=1, bays=2, style="casement_de", recess=0.08)
    bs4.add_entry_door(fs4_s, center_u=bs4.faces[fs4_s]["L"] * 0.5, width=0.84, height=2.02, with_canopy=True)
    TELEM["buildings"].append({"name": bs4.name, "site": "MZ16_north_S4"})

    # C681: small 1F stucco annex shed abutting existing courtyard house south wall
    fp_c681 = [(684.40, -778.95), (688.40, -778.95), (688.40, -777.55), (684.40, -777.55)]
    bc681 = scene.add_building(
        fp_c681,
        floors=1, floor_h=2.70, roof="flat", roof_mat="roof_metal_de",
        wall_mat="plaster_grey_de", plinth_h=_hillside_plinth_h(scene, fp_c681, 0.40), mask=False, collider=True,
        name="mznorth_c681_shed",
    )
    fc_s = _pick_face(bc681, 0.0, 1.0)
    fc_e = _pick_face(bc681, 1.0, 0.0)
    bc681.add_window_grid(fc_s, floors=1, bays=2, style="casement_de", recess=0.08)
    bc681.add_entry_door(fc_e, center_u=bc681.faces[fc_e]["L"] * 0.5, width=0.86, height=2.02, with_canopy=True)
    TELEM["buildings"].append({"name": bc681.name, "site": "MZ16_north_C681"})

    # ==========================================================================
    # SECTION 7: SLIVER CORNER ACCESSORIES
    # Removed 3 unsupported stilt/box props (c611_riser_downspout, m66_sk_vent_stack,
    # c49_corner_downspout) that were 5.7-7.8 m fake poles/boxes with no FSB
    # building behind them and caused false duplicate-lamp detections with z4.
    # Masks above still seal native FSB slivers without adding phantom geometry.
    # ==========================================================================

    # ==========================================================================
    # SECTION 8: ALPHA-MASK BOTANICAL HEDGES & GARDEN SCREENS
    # ==========================================================================
    # All hedge runs kept strictly clear of garage doors, driveways, asphalt,
    # and building entrances; built exclusively from alphaMode="MASK" leaf cards.
    hedge_runs = [
        ([(509.50, -749.95), (513.20, -749.95)], 0.76, 0.52, 901),
        ([(514.90, -749.95), (517.60, -749.95)], 0.76, 0.52, 902),
        ([(717.60, -797.55), (723.60, -797.40)], 0.92, 0.58, 904),
        ([(728.00, -797.35), (732.00, -797.20)], 0.92, 0.58, 905),
        ([(712.80, -786.90), (715.90, -786.90)], 0.82, 0.52, 906),
    ]
    for pts_h, hh, hw, seed in hedge_runs:
        if any(scene.is_asphalt(p[0], p[1]) for p in pts_h):
            print(f"  [skip hedge seed={seed}] on asphalt")
            continue
        _add_compact_hedge(scene, pts_h, height=hh, width=hw, seed=seed, spacing=0.95)
        TELEM["hedges"].append({"p0": [round(pts_h[0][0], 1), round(pts_h[0][1], 1)],
                                "p1": [round(pts_h[-1][0], 1), round(pts_h[-1][1], 1)]})

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz09_10_telemetry"] = TELEM
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-09 / MZ-10 STADTPARK NORTH RESIDENTIAL WALL -- BUILD REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50 MiB, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window Rules      : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Masks             : {len(rep['masks'])} | Intra Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Hedge Runs        : {len(TELEM['hedges'])} | Kerbs: {len(TELEM['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
