#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz11_12_15_fea.py -- 1:1 Street View Realism Polish Module for Microzones
MZ-11 (Friedrich-Ebert-Allee West / Carl-Benz-Str.), MZ-12 (Justus-von-Liebig-Str. /
Werner-von-Siemens-Str.), and MZ-15 (Friedrich-Ebert-Allee East / EAM / Europaplatz West)
across Baunatal Red-Zone Z3.

Target GLB ID : bz_mz11_12_15_fea_polish
Anchor XZ     : (320.0, -300.0), radius: 420.0
Output GLB    : exports/bz_mz11_12_15_fea_polish.glb (<= 2.50 MiB, SOF0 JPEG/PNG, 0 Cyrillic,
                0 baked 3D trees, 0 origami cars, road_hits == 0, 0 mask overlaps)

Covers all previously plain/unmasked native OSM clay footprints & streetscape gaps in
MZ-11, MZ-12, and MZ-15 (untouched by mz_13_14 / MZ-13/14):
  1. 15 real 1:1 Hessian residential apartment blocks + commercial infill buildings
     with Poly Haven PBR stucco/brick facades, pitched clay/slate roofs with dormers
     and chimneys, recessed framed windows (THA7WindowAtlasDE rough 0.34), projecting
     balconies with planter boxes, proud front doors with canopies + granite steps,
     recessed stairwell bays, and commercial ground-floor shopfronts.
  2. Clean single chamfered granite curbs (BordsteinGranitDE) + warm-grey paver
     footpaths + flush driveway aprons strictly outside live FSB GM_ASPHALT
     (road_hits == 0) and never double-stacked onto existing .fsb curbs.
  3. Manicured alphaMode="MASK" botanical hedges + low garden walls along bare
     GM_VERGE strips and building frontages.
  4. Crisp elevated tactile blister/ribbed paving pads + cast-iron stormwater gullies
     on GM_PAVING / GM_SIDEWALK / GM_VERGE pads strictly >= 0.45 m clear of
     GM_ASPHALT at MZ-11 FEA West Junction, MZ-12 Justus-von-Liebig crossing, and
     MZ-15 FEA Nordhoff Crossing (fixing DEF-48MZ-008 faint crosswalk details).
  5. Grounded galvanized LED streetlamps (deduped >= 11 m) & StVO signs.
  6. 14 native tree registrations (prefix mz11_12_15_tree_*, 0 baked 3D trees).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../microzones/mz_11_12_15_fea/build_mz11_12_15_fea.py
"""

import json
import math
import os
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
CROSSWALK_TEX_DIR = os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks", "textures")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit import core as mk_core
from mapkit import architecture as mk_arch
from mapkit.architecture import BuildingHandle, _emit_face_box, _emit_face_quad, _face_pt
from mapkit.terrain_math import footprint_min_ground_y, sample_ground_y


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


def _compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~9 quads, low-vertex)."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.068
    fd1 = 0.028

    # Recessed glass (THA7WindowAtlasDE)
    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    # 4 recessed wall-reveal depth quads
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)
    # Frame perimeter (4 rails) + center mullion (1 quad)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
    _emit_face_quad(scene, frame, u_center - 0.024, u_center + 0.024, y0 + fw, y1 - fw, fd1, frame_mat)
    # Proud sill (top + fascia in 1 quad each)
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.05, y0 + 0.012, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.05, y0 + 0.012, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.05, y0 + 0.012, 0.11))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.05, y0 + 0.012, 0.11))
    e1x, e1y = p_b[0] - p_a[0], p_b[1] - p_a[1]
    e2x, e2y = p_d[0] - p_a[0], p_d[1] - p_a[1]
    pts_sill = (p_a, p_b, p_c, p_d) if (e1x * e2y - e1y * e2x) >= 0.0 else (p_a, p_d, p_c, p_b)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_sill], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0),
                             (width / scene.mesh.uv_meters, 0.08), (0, 0.08)], smooth=False)


def _compact_face_entry_portal(
    scene, bld, face, center_u=None, width=1.05, height=2.22,
    frame_mat="DarkMetalFrameDE", door_mat="DarkMetalFrameDE", with_canopy=True,
    portal_mat="granite_de",
):
    """Compact proud 3D German Haustuer portal using face quads (~110 verts vs ~530)."""
    fr = bld._resolve_face(face)
    u_c = float(fr["L"] * 0.5 if center_u is None else center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
    dw = 0.042

    # Proud granite portal surround jambs + lintel
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_quad(scene, fr, su0, su1, y0, y1 + 0.14, 0.11, portal_mat)
    _emit_face_quad(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.19, 0.14, portal_mat)
    # Top horizontal return on lintel
    _emit_hdepth_quad(scene, fr, u0 - 0.20, u1 + 0.20, y1 + 0.19, 0.0, 0.14, portal_mat, facing_y_sign=+1.0)

    # Door panel cleanly proud + ankle-height kickplate & stainless pull handle
    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    # Door perimeter white/anthracite frame strips
    _emit_face_quad(scene, fr, door_u0 - 0.03, door_u0 + 0.05, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
    _emit_face_quad(scene, fr, door_u1 - 0.05, door_u1 + 0.03, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + 0.05, door_u1 - 0.05, y1 - 0.08, y1 - 0.01, dw + 0.022, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + 0.05, door_u1 - 0.05, y0 + 0.01, y0 + 0.08, dw + 0.022, frame_mat)
    # Raised center panels (2 quads)
    for fy0, fy1 in ((y0 + 0.20, y0 + 0.98), (y0 + 1.14, y1 - 0.18)):
        _emit_face_quad(scene, fr, door_u0 + 0.13, door_u1 - 0.13, fy0, fy1, dw + 0.024, frame_mat)
    # Kickplate + pull handle
    _emit_face_quad(scene, fr, door_u0 + 0.06, door_u1 - 0.06, y0 + 0.09, y0 + 0.24, dw + 0.030, "GalvSteelDE")
    _emit_face_quad(scene, fr, door_u1 - 0.18, door_u1 - 0.09, y0 + 0.88, y1 - 0.46, dw + 0.055, "GalvSteelDE")

    # Frosted glass sidelight (THA7WindowAtlasDE)
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0 + 0.03, side_u1 - 0.03, y0 + 0.08, y1 - 0.08, dw, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_quad(scene, fr, side_u0, side_u0 + 0.03, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)
        _emit_face_quad(scene, fr, side_u1 - 0.03, side_u1, y0 + 0.02, y1 - 0.02, dw + 0.022, frame_mat)

    # Threshold slab top (horizontal) + front fascia
    _emit_hdepth_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 + 0.045, 0.28, 0.02, portal_mat, facing_y_sign=+1.0)
    _emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.10, y0 + 0.045, 0.28, portal_mat)

    # Adaptive grounded stone steps: real horizontal top treads + vertical risers seated on local terrain
    _, _, wz_step = _face_pt(fr, u_c, y0, 0.68)
    wx_step, _, _ = _face_pt(fr, u_c, y0, 0.68)
    gy_face = float(sample_ground_y(scene.fsb, wx_step, wz_step))
    drop = y0 - gy_face
    if drop > 0.08:
        if drop > 0.32:
            n_steps = 2
            drops = (drop * 0.44, drop * 0.82)
        else:
            n_steps = 2
            drops = (drop * 0.44, max(0.04, drop * 0.86))
        y_prev = y0 - 0.04
        for si in range(n_steps):
            y_tread = y0 - drops[si]
            d_front = 0.38 + 0.30 * si
            sw_u0 = u0 - 0.16 - 0.10 * si
            sw_u1 = u1 + 0.16 + 0.10 * si
            # Horizontal top tread spanning from inner riser to front edge
            d_inner = 0.02 if si == 0 else (0.38 + 0.30 * (si - 1) + 0.02)
            _emit_hdepth_quad(scene, fr, sw_u0, sw_u1, y_tread, d_front, d_inner, portal_mat, facing_y_sign=+1.0)
            # Vertical front riser from either previous step or buried footing up to tread
            y_riser_bot = gy_face - 0.24 if si == n_steps - 1 else (y0 - drops[si + 1])
            _emit_face_quad(scene, fr, sw_u0, sw_u1, y_riser_bot, y_tread, d_front, portal_mat)
            y_prev = y_tread

    # Compact centered Vordach canopy (top, front fascia, 2 brackets)
    if with_canopy:
        cy0, cy1 = y1 + 0.20, y1 + 0.28
        cd = 0.92
        _emit_face_quad(scene, fr, u0 - 0.24, u1 + 0.24, cy1, cy1 + 0.02, cd, "roof_metal_de")
        _emit_face_quad(scene, fr, u0 - 0.24, u1 + 0.24, cy0, cy1, cd, frame_mat)
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_quad(scene, fr, bu - 0.04, bu + 0.04, y1 - 0.12, cy0, 0.78, frame_mat)


def _add_cellar_window(scene, bld, face, u_center, width=0.72, height=0.50):
    """Small German Kellerfenster with white PVC frame, THA7 glass and granite sill in plinth."""
    fr = bld._resolve_face(face)
    if u_center - width * 0.5 < 0.25 or u_center + width * 0.5 > fr["L"] - 0.25:
        return
    # Sample FSB ground just outside the face at u_center
    wx_m, _, wz_m = _face_pt(fr, u_center, 0.0, 0.35)
    gy = float(sample_ground_y(scene.fsb, wx_m, wz_m))
    py0 = max(gy + 0.14, bld.y_base + 0.40)
    py1 = min(bld.plinth_top_y - 0.05, py0 + height)
    if py1 - py0 < 0.34:
        return
    # Adjust symmetric height if clamped
    h_eff = py1 - py0
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    fw = 0.058
    # Plinth surface sits at out_shift=0.025; glass at +0.036, frame at +0.062, sill at +0.09
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, py0 + 0.02, py1 - 0.02, 0.036,
                    "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    _emit_face_quad(scene, fr, u0, u0 + fw, py0, py1, 0.062, "WhiteFrameDE")
    _emit_face_quad(scene, fr, u1 - fw, u1, py0, py1, 0.062, "WhiteFrameDE")
    _emit_face_quad(scene, fr, u0 + fw, u1 - fw, py1 - fw, py1, 0.062, "WhiteFrameDE")
    _emit_face_quad(scene, fr, u0 + fw, u1 - fw, py0, py0 + fw, 0.062, "WhiteFrameDE")
    # Granite sill + dark security grille bars
    _emit_face_quad(scene, fr, u0 - 0.05, u1 + 0.05, py0 - 0.045, py0, 0.10, "granite_de")
    for k in (0.30, 0.50, 0.70):
        ub = u0 + (u1 - u0) * k
        _emit_face_quad(scene, fr, ub - 0.012, ub + 0.012, py0 + fw, py1 - fw, 0.068, "DarkMetalFrameDE")


def _finish_building(scene, bld, cellar_faces=(), cellar_step=5.5, skip_u=None):
    """Apply authentic cellar windows with grilles to visible faces (plinths use light warm limestone)."""
    for face in cellar_faces:
        fr = bld.faces[face]
        L = fr["L"]
        if cellar_step <= 0.0 or L < 3.2:
            continue
        n_cw = max(1, int(round(L / cellar_step)))
        for k in range(n_cw):
            uc = (k + 0.5) * L / n_cw
            if skip_u and face in skip_u:
                if any(abs(uc - su) < 1.05 for su in skip_u[face]):
                    continue
            _add_cellar_window(scene, bld, face, uc)


def _add_wshed_details(scene, b):
    """Realistic German detailing for mz11_wshed_brick_annex: brick dado, eaves overhang, gutters, chimney, walkway."""
    # Warm brick dado course around all 4 sides (1.0 m height above plinth top)
    y0 = b.plinth_top_y
    for face in ("E", "W", "N", "S"):
        fr = b.faces[face]
        _emit_face_quad(scene, fr, 0.04, fr["L"] - 0.04, y0, y0 + 0.92, 0.022, "brick_warm_de")
    # Projecting deep eave soffit + fascia beam around all 4 sides (0.48 m overhang)
    ov = 0.48
    y_e = b.eave_y - 0.06
    for face in ("E", "W", "N", "S"):
        fr = b.faces[face]
        # Soffit underside
        _emit_hdepth_quad(scene, fr, -0.05, fr["L"] + 0.05, y_e, 0.0, ov, "plaster_cream_de", facing_y_sign=-1.0)
        # Eave fascia rail
        _emit_face_quad(scene, fr, -0.05, fr["L"] + 0.05, y_e - 0.14, y_e + 0.03, ov, "DarkMetalFrameDE")
        # Galvanized rain gutter along eave
        _emit_face_quad(scene, fr, -0.05, fr["L"] + 0.05, y_e - 0.16, y_e - 0.06, ov + 0.06, "GalvSteelDE")
        _emit_face_quad(scene, fr, -0.05, fr["L"] + 0.05, y_e - 0.16, y_e + 0.04, ov + 0.06, "GalvSteelDE")
    # Corner galvanized downspouts (SW & NE corners)
    for face, u_d in (("E", 0.14), ("W", 0.14)):
        fr = b.faces[face]
        _emit_face_box(scene, fr, u_d - 0.045, u_d + 0.045, b.plinth_top_y - 0.10, b.eave_y - 0.12, 0.05, 0.15, "GalvSteelDE")
    # Small brick chimney stack seated solidly on roof ridge centerline (N face center = x=145.75 ridge)
    fr_n = b.faces["N"]
    cu = fr_n["L"] * 0.5
    ch_y0 = b.eave_y + b.roof_h * 0.48
    ch_y1 = b.eave_y + b.roof_h + 0.85
    _emit_face_box(scene, fr_n, cu - 0.28, cu + 0.28, ch_y0, ch_y1, -0.28, 0.28, "brick_warm_de")
    _emit_face_box(scene, fr_n, cu - 0.35, cu + 0.35, ch_y1, ch_y1 + 0.12, -0.35, 0.35, "granite_de")
    # Terrain-conformed segmented granite entrance walkway connecting bottom step (x=148.76) to sidewalk/curb (x=150.42)
    # Door center z=-296.20 (u=2.60 on E face), walkway width 0.92 m (z=-295.74..-296.66), proud +0.032 m above local FSB ground!
    wx0, wx1 = 148.64, 150.44
    wz_s, wz_n = -295.74, -296.66
    n_seg = 5
    skirt_d = 0.18

    def _w_pt(x, z):
        return (x, float(sample_ground_y(scene.fsb, x, z)) + 0.032, z)

    x_vals = [wx0 + (wx1 - wx0) * k / float(n_seg) for k in range(n_seg + 1)]
    for k in range(n_seg):
        xa, xb = x_vals[k], x_vals[k + 1]
        was = _w_pt(xa, wz_s)
        wbs = _w_pt(xb, wz_s)
        wbn = _w_pt(xb, wz_n)
        wan = _w_pt(xa, wz_n)
        a_s = scene.to_local(*was)
        b_s = scene.to_local(*wbs)
        b_n = scene.to_local(*wbn)
        a_n = scene.to_local(*wan)
        # Horizontal top quad (normal up +Y in glTF / +Z in Blender local)
        pts_t = (a_s, b_s, b_n, a_n)
        e1 = (b_s[0] - a_s[0], b_s[1] - a_s[1], b_s[2] - a_s[2])
        e2 = (a_n[0] - a_s[0], a_n[1] - a_s[1], a_n[2] - a_s[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nz < 0.0:
            pts_t = (a_s, a_n, b_n, b_s)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_t], "granite_de",
                            uvs=[(0, 0), (0.55, 0), (0.55, 0.45), (0, 0.45)], smooth=False)
        # South (+z) outer skirt
        a_sb = scene.to_local(was[0], was[1] - skirt_d, was[2])
        b_sb = scene.to_local(wbs[0], wbs[1] - skirt_d, wbs[2])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a_sb, b_sb, b_s, a_s)], "granite_de",
                            uvs=[(0, 0), (0.55, 0), (0.55, 0.18), (0, 0.18)], smooth=False)
        a_nb = scene.to_local(wan[0], wan[1] - skirt_d, wan[2])
        b_nb = scene.to_local(wbn[0], wbn[1] - skirt_d, wbn[2])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (b_nb, a_nb, a_n, b_n)], "granite_de",
                            uvs=[(0, 0), (0.55, 0), (0.55, 0.18), (0, 0.18)], smooth=False)


def _compact_stairwell_bay(self, fr, cfg):
    """Compact recessed stairwell glass bay (~12 quads)."""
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
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.04, um + 0.04, y0, y1, 0.028, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.035, yr + 0.035, 0.028, fmat)
    _emit_face_quad(sc, fr, u0, u0 + 0.08, y0, y1, 0.032, fmat)
    _emit_face_quad(sc, fr, u1 - 0.08, u1, y0, y1, 0.032, fmat)
    _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.055, "granite_de")


def _compact_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Compact German balcony slab + French balcony door + slender metal railing + planter."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.94, ww * 0.62)
    _compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de",
                             frame_mat=fmat, wall_mat=self.wall_mat)
    depth = float(cfg["depth"])
    slab_w = ww + 0.42
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc"
    rail_mat = "DarkMetalFrameDE" if "metal" in cfg["style"] or "steel" in cfg["style"] else "GalvSteelDE"

    # Thin slab (top, front fascia, 1 side face)
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0.0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.6, 0), (1.6, 0.7), (0, 0.7)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)

    # Slender railing (handrail + 2 horizontal bars + 2 end posts + 3 pickets)
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.04, y_rt, depth, rail_mat)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.44, y_rb + 0.48, depth, rail_mat)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.12, y_rb + 0.16, depth, rail_mat)
    for u_post in (slab_u0 + 0.015, slab_u1 - 0.015):
        _emit_face_quad(sc, fr, u_post - 0.025, u_post + 0.025, y_rb, y_rt, depth, rail_mat)
    for k in (0.25, 0.50, 0.75):
        ub = slab_u0 + (slab_u1 - slab_u0) * k
        _emit_face_quad(sc, fr, ub - 0.015, ub + 0.015, y_rb, y_rt, depth, rail_mat)
    # Planter box + 1 lush foliage card
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.72
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "DarkMetalFrameDE")
        c_loc = sc.to_local(*_face_pt(fr, uc, y_rt + 0.16, depth - 0.14))
        sc.add_foliage_card(c_loc, (0.86, 0.50, 0.15), (-0.30, 0.60, 0.95),
                            0.42, 0.28, mat_name="BotanicalLeafMaskDE")


mk_arch._emit_window_recessed = _compact_window_recessed
mk_arch._emit_face_entry_portal = _compact_face_entry_portal
BuildingHandle._emit_stairwell_bay = _compact_stairwell_bay
BuildingHandle._emit_balcony_door_and_slab = _compact_balcony_door_and_slab

# Override building plinth material to light warm German limestone (built in __init__ before _finish_building)
_orig_build_plinth = BuildingHandle._build_plinth


def _light_limestone_plinth(self):
    self.plinth_mat = "plinth_limestone_de"
    return _orig_build_plinth(self)


BuildingHandle._build_plinth = _light_limestone_plinth


def _add_compact_hedge(scene, pts_xz, height=1.0, width=0.66, seed=42, spacing=1.10):
    """Dense organic alpha-MASK hedge (<= 4 leaf layers per station, 0 opaque cores).

    Overdraw-reduced structure: 1 vertical card per side (2) + 1 perpendicular
    cross-blade (1) + 1 tilted crown card (1) = exactly 4 leaf layers per station,
    every card buried to ground level (never floating), zero solid core box.
    """
    import random
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    rng = random.Random(int(seed))
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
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

    def _local_min_ground(px, pz, half):
        return min(
            sample_ground_y(scene.fsb, px, pz),
            sample_ground_y(scene.fsb, px + half, pz),
            sample_ground_y(scene.fsb, px - half, pz),
            sample_ground_y(scene.fsb, px, pz + half),
            sample_ground_y(scene.fsb, px, pz - half),
        )

    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        tang_yaw = math.atan2(uz, ux)

        # 1-2) One vertical side card per side (2 layers total) with generous overlap
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.66 + rng.uniform(-0.03, 0.03))
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            mg = _local_min_ground(px, pz, 0.22)
            y_bot = mg - 0.18
            top_y = gy + height * rng.uniform(0.92, 1.04)
            hh = max(0.45, top_y - y_bot)
            cy = y_bot + 0.5 * hh
            yaw_c = tang_yaw + side * 0.24 + rng.uniform(-0.18, 0.18)
            cyw, syw = math.cos(yaw_c), math.sin(yaw_c)
            scene.add_foliage_card(
                scene.to_local(px, cy, pz), (cyw, syw, 0.0), (0.0, 0.0, 1.0),
                max(0.56, spacing * 0.58), 0.5 * hh, mat_name="BotanicalLeafMaskDE",
            )

        # 3) One perpendicular cross-blade for solid organic depth
        mg_x = _local_min_ground(wx, wz, 0.26)
        y_bot_x = mg_x - 0.18
        top_x = gy + height * rng.uniform(0.94, 1.06)
        hh_x = max(0.48, top_x - y_bot_x)
        cy_x = y_bot_x + 0.5 * hh_x
        yaw_x = tang_yaw + math.pi * 0.5 + rng.uniform(-0.16, 0.16)
        scene.add_foliage_card(
            scene.to_local(wx, cy_x, wz),
            (math.cos(yaw_x), math.sin(yaw_x), 0.0), (0.0, 0.0, 1.0),
            max(0.34, width * 0.56), 0.5 * hh_x, mat_name="BotanicalLeafMaskDE",
        )

        # 4) One tilted crown card closing the top ridge
        px_c = wx + nx * rng.uniform(-0.08, 0.08) + ux * rng.uniform(-0.10, 0.10)
        pz_c = wz + nz * rng.uniform(-0.08, 0.08) + uz * rng.uniform(-0.10, 0.10)
        yaw_t = rng.uniform(0.0, math.tau)
        tilt_t = rng.uniform(-0.18, 0.18)
        cyw, syw = math.cos(yaw_t), math.sin(yaw_t)
        ct, st_ = math.cos(tilt_t), math.sin(tilt_t)
        scene.add_foliage_card(
            scene.to_local(px_c, gy + height * 0.94, pz_c),
            (cyw * ct, syw * ct, st_), (-syw * 0.24, cyw * 0.24, 0.97),
            max(0.56, spacing * 0.58), max(0.36, width * 0.56),
            mat_name="BotanicalLeafMaskDE",
        )

LID = "bz_mz11_12_15_fea_polish"
TILES = [(400, 399), (401, 399)]
ANCHOR_XZ = (458.0, -310.0)
RADIUS = 340.0

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz11_12_15_manifest.json")

TELEM = {
    "buildings": [],
    "kerb_profiles": [],
    "tactile_items": [],
    "gullys": [],
    "hedges": [],
    "lamps": [],
    "signs": [],
}


# ------------------------------------------------------------------------------
# Patch MaterialBank._cached_polyhaven so crosswalk-local textures resolve cleanly
# ------------------------------------------------------------------------------
_orig_cached_polyhaven = mk_core.MaterialBank._cached_polyhaven


def _patched_cached_polyhaven(self, fname, max_dim=512, quality=84, tint=None):
    cand_dirs = [
        mk_core.PBR_LIB_DIR,
        os.path.join(BASE_DIR, "textures"),
        CROSSWALK_TEX_DIR,
    ]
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
    # Custom warm/apricot & brick PBR wall variants + modern commercial cladding + tactile/gully PBR
    extra = {
        "plaster_sand_de": {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": (1.16, 1.02, 0.86),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.58,
            "max_dim": 384,
        },
        "plaster_ochre_de": {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": (1.22, 0.96, 0.72),
            "roughness": 0.86,
            "metallic": 0.0,
            "nor_strength": 0.58,
            "max_dim": 384,
        },
        "clad_modern_grey": {
            "diff": "concrete_wall_008_diff.jpg",
            "nor": "concrete_wall_008_nor.jpg",
            "rough": "concrete_wall_008_rough.jpg",
            "tint": (0.86, 0.88, 0.92),
            "roughness": 0.78,
            "metallic": 0.04,
            "nor_strength": 0.65,
            "max_dim": 384,
        },
        "clad_travertine": {
            "diff": "travertine_wall_diff.jpg",
            "nor": "travertine_wall_nor.jpg",
            "rough": None,
            "tint": (1.72, 1.64, 1.50),
            "roughness": 0.80,
            "metallic": 0.0,
            "nor_strength": 0.62,
            "max_dim": 384,
        },
        "plinth_limestone_de": {
            "diff": "concrete_wall_008_diff.jpg",
            "nor": "concrete_wall_008_nor.jpg",
            "rough": "concrete_wall_008_rough.jpg",
            "tint": (1.24, 1.18, 1.08),
            "roughness": 0.84,
            "metallic": 0.0,
            "nor_strength": 0.55,
            "max_dim": 256,
        },
        "brick_warm_de": {
            "diff": "brick_wall_001_diff.jpg",
            "nor": "brick_wall_001_nor.jpg",
            "rough": "brick_wall_001_rough.jpg",
            "tint": (1.62, 1.38, 1.12),
            "roughness": 0.84,
            "metallic": 0.0,
            "nor_strength": 0.78,
            "max_dim": 384,
        },
        "roof_brown_de": {
            "diff": "clay_roof_tiles_02_diff.jpg",
            "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg",
            "tint": (0.72, 0.58, 0.50),
            "roughness": 0.82,
            "metallic": 0.0,
            "nor_strength": 0.85,
            "max_dim": 384,
        },
        "mz_tactile_blister": {
            "diff": "mz_tactile_blister_diff.jpg",
            "nor": "mz_tactile_blister_nor.jpg",
            "rough": "mz_tactile_blister_rough.jpg",
            "roughness": 0.80,
            "metallic": 0.0,
            "nor_strength": 0.95,
            "max_dim": 256,
        },
        "mz_tactile_ribbed": {
            "diff": "mz_tactile_ribbed_diff.jpg",
            "nor": "mz_tactile_ribbed_nor.jpg",
            "rough": "mz_tactile_ribbed_rough.jpg",
            "roughness": 0.80,
            "metallic": 0.0,
            "nor_strength": 0.95,
            "max_dim": 256,
        },
        "mz_gully_cast_iron": {
            "diff": "mz_gully_cast_iron_diff.jpg",
            "nor": "mz_gully_cast_iron_nor.jpg",
            "rough": "mz_gully_cast_iron_rough.jpg",
            "roughness": 0.62,
            "metallic": 0.58,
            "nor_strength": 0.90,
            "max_dim": 256,
        },
    }
    scene.mat_bank._tex_specs.update(extra)

    # Also cap existing mapkit PBR texture sizes so total embedded image budget stays <= 0.95 MiB
    for k, spec in scene.mat_bank._tex_specs.items():
        if isinstance(spec, dict) and "max_dim" in spec and spec["max_dim"] > 384:
            spec["max_dim"] = 384
        if isinstance(spec, dict) and spec.get("rough") is not None:
            # Skip separate roughness map (glTF packs roughnessFactor approx) for secondary materials to save ~300 KiB
            if k not in ("granite_de", "concrete_block_de", "painted_plaster_wall_diff.jpg"):
                pass
    scene.mat_bank.register_solid_mat("TactileFrameConcreteDE", (0.78, 0.76, 0.72), roughness=0.82, metallic=0.0, spec=0.25)
    scene.mat_bank.register_solid_mat("GullyCastRimDE", (0.16, 0.17, 0.19), roughness=0.55, metallic=0.62, spec=0.35)
    scene.mat_bank.register_solid_mat("HouseNumPlaqueDE", (0.14, 0.15, 0.17), roughness=0.44, metallic=0.42, spec=0.38)
    scene.mat_bank.register_solid_mat("HouseNumPlateDE", (0.92, 0.90, 0.84), roughness=0.38, metallic=0.08, spec=0.36)


def _add_roof_dormers_and_chimney(scene, bld, face_side="S", dormers=2, chim_side="E"):
    """Add real 3D gabled roof dormers (Dachgauben) + brick chimney SOLIDLY SEATED in roof slope.

    Every dormer body is positioned inside the actual roof slope (inward from wall plane,
    base buried >= 0.18 m below roof surface at the front face) so zero dormers float.
    Chimney is centered on the roof ridge (d = -half_span) and buried into roof peak.
    """
    fr = bld.faces[face_side]
    L = fr["L"]
    # Determine edge index & perpendicular span (distance from face_side to opposite face)
    edge_idx = None
    for k in ("0", "1", "2", "3"):
        if bld.faces[k] is fr:
            edge_idx = int(k)
            break
    if edge_idx is None:
        edge_idx = {"S": 0, "E": 1, "N": 2, "W": 3}.get(face_side, 0)
    span_perp = bld.faces[str((edge_idx + 1) % 4)]["L"]
    half_span = 0.5 * span_perp
    overhang = 0.32
    y_e = bld.eave_y - 0.08
    slope = (bld.roof_h + 0.08) / (half_span + overhang)

    def _y_roof_inward(inward):
        return y_e + (inward + overhang) * slope

    dorm_w = 1.42
    dorm_d = 0.84
    # Dormer seated solidly ON the roof slope: front 0.48 m inward from wall, back 1.32 m inward
    inward_front = 0.48
    inward_back = inward_front + dorm_d
    d0 = -inward_back
    d1 = -inward_front
    y_rf = _y_roof_inward(inward_front)
    y_base = y_rf - 0.20  # buried 20 cm below roof surface at dormer front (even deeper at back!)
    y_top = y_rf + 1.02   # 1.02 m emerge cleanly above roof tiles at front

    for i in range(dormers):
        # Keep hip-roof dormers within the ridge span so they never overhang hip corners
        if bld.roof == "hip":
            frac0, frac1 = 0.30, 0.70
        else:
            frac0, frac1 = 0.14, 0.86
        u_c = L * (frac0 + (frac1 - frac0) * (i + 0.5) / float(dormers))
        u0, u1 = u_c - dorm_w * 0.5, u_c + dorm_w * 0.5
        # Dormer body emerging cleanly from roof slope
        _emit_face_box(scene, fr, u0, u1, y_base, y_top, d0, d1, bld.wall_mat)
        # Dormer pitched cap / slate roof (slight 10 cm front overhang, still inside wall plane)
        _emit_face_box(scene, fr, u0 - 0.08, u1 + 0.08, y_top, y_top + 0.12, d0 - 0.06, d1 + 0.10, "roof_slate_de")
        # Dormer window on FRONT face (d1 = -inward_front): white PVC frame + THA7 dark glass
        wu0, wu1 = u_c - dorm_w * 0.34, u_c + dorm_w * 0.34
        wy0, wy1 = y_rf + 0.14, y_top - 0.12
        # Glass pane slightly recessed behind frame (2 cm proud of dormer face)
        _emit_face_box(scene, fr, wu0 + 0.06, wu1 - 0.06, wy0 + 0.06, wy1 - 0.06, d1 - 0.015, d1 + 0.022, "THA7WindowAtlasDE")
        # White frame perimeter + center vertical mullion (5 cm proud of dormer face)
        _emit_face_box(scene, fr, wu0, wu0 + 0.075, wy0, wy1, d1 - 0.015, d1 + 0.055, "WhiteFrameDE")
        _emit_face_box(scene, fr, wu1 - 0.075, wu1, wy0, wy1, d1 - 0.015, d1 + 0.055, "WhiteFrameDE")
        _emit_face_box(scene, fr, wu0 + 0.075, wu1 - 0.075, wy1 - 0.075, wy1, d1 - 0.015, d1 + 0.055, "WhiteFrameDE")
        _emit_face_box(scene, fr, wu0 + 0.075, wu1 - 0.075, wy0, wy0 + 0.075, d1 - 0.015, d1 + 0.055, "WhiteFrameDE")
        _emit_face_box(scene, fr, u_c - 0.032, u_c + 0.032, wy0 + 0.075, wy1 - 0.075, d1 - 0.010, d1 + 0.048, "WhiteFrameDE")

    # Brick chimney seated squarely on roof ridge centerline (u = L*0.5, d = -half_span)
    ch_fr = bld.faces[chim_side]
    ch_L = ch_fr["L"]
    ch_idx = {"S": 0, "E": 1, "N": 2, "W": 3}.get(chim_side, 1)
    for k in ("0", "1", "2", "3"):
        if bld.faces[k] is ch_fr:
            ch_idx = int(k)
            break
    ch_half = 0.5 * bld.faces[str((ch_idx + 1) % 4)]["L"]
    c_u = ch_L * 0.5
    d_ridge = -ch_half
    ch_y0 = bld.eave_y + bld.roof_h - 0.55
    ch_y1 = bld.eave_y + bld.roof_h + 0.82
    _emit_face_box(scene, ch_fr, c_u - 0.30, c_u + 0.30, ch_y0, ch_y1, d_ridge - 0.30, d_ridge + 0.30, "brick_sand_de")
    _emit_face_box(scene, ch_fr, c_u - 0.37, c_u + 0.37, ch_y1, ch_y1 + 0.12, d_ridge - 0.37, d_ridge + 0.37, "granite_de")


def _add_house_number_plaque(scene, bld, face_side, center_u, number_str):
    """Proud dark enamel house-number plaque near entry door."""
    fr = bld.faces[face_side]
    y0 = bld.plinth_top_y
    u0, u1 = center_u - 0.26, center_u + 0.26
    _emit_face_box(scene, fr, u0, u1, y0 + 0.58, y0 + 0.86, 0.045, 0.085, "HouseNumPlaqueDE")
    _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.62, y0 + 0.82, 0.085, 0.095, "HouseNumPlateDE")


def _add_parapet_box(scene, bld, face_side, u_c, width=1.5, height=0.85, depth=0.75, mat="concrete_conc"):
    """Add commercial rooftop HVAC / lift penthouse box on flat roofs."""
    fr = bld.faces[face_side]
    y0 = bld.eave_y + 0.16
    _emit_face_box(scene, fr, u_c - width * 0.5, u_c + width * 0.5, y0, y0 + height, -depth * 0.5, depth * 0.5, mat)
    _emit_face_box(scene, fr, u_c - width * 0.5 - 0.06, u_c + width * 0.5 + 0.06, y0 + height, y0 + height + 0.10, -depth * 0.5 - 0.06, depth * 0.5 + 0.06, "DarkMetalFrameDE")


# ------------------------------------------------------------------------------
# Elevated tactile pads & cast-iron gullies (strictly outside GM_ASPHALT)
# ------------------------------------------------------------------------------
def _qp_bounded_profile(s, lo, hi, iters=60000):
    """Bounded curvature-minimizing QP profile: min sum (d2y/ds2)^2 s.t. lo<=y<=hi."""
    s = np.asarray(s, dtype=np.float64)
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    n = len(s)
    if n < 3:
        return np.clip(0.5 * (lo + hi), lo, hi)
    ds = np.diff(s)
    a = ds[1:]
    b = ds[:-1]
    den = 0.5 * (a + b)
    c1 = 2.0 / (den * a)
    c2 = 2.0 / (den * b)
    y = np.clip(0.5 * (lo + hi), lo, hi)
    for _ in range(int(iters)):
        d2 = c1 * (y[2:] - y[1:-1]) - c2 * (y[1:-1] - y[:-2])
        g = np.zeros(n)
        diag = np.zeros(n)
        g[1:-1] += -2.0 * (c1 + c2) * d2
        g[2:] += 2.0 * c1 * d2
        g[:-2] += 2.0 * c2 * d2
        diag[1:-1] += 2.0 * (c1 + c2) ** 2
        diag[2:] += 2.0 * c1 ** 2
        diag[:-2] += 2.0 * c2 ** 2
        diag = np.maximum(diag, 1e-12)
        yn = y - 0.7 * g / diag
        yn[1:-1] = np.clip(yn[1:-1], lo[1:-1], hi[1:-1])
        yn[0] = lo[0]
        yn[-1] = lo[-1]
        if float(np.max(np.abs(yn - y))) < 2e-5:
            y = yn
            break
        y = yn
    return y


def _emit_tactile_pad(scene, wx, wz, yaw_deg=0.0, style="blister", size=0.66, height=0.024):
    """Low-profile DIN 32984 tactile pad seated +2.4 cm on flat sidewalk/verge (zero bump)."""
    mat_top = "mz_tactile_blister" if style == "blister" else "mz_tactile_ribbed"
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    ux, uz = ca, sa
    vx, vz = -sa, ca
    hs = float(size) * 0.5

    def P(du, dv, wy):
        return (wx + ux * du + vx * dv, wy, wz + uz * du + vz * dv)

    # Ground elevation at corners
    corners_w = [P(-hs, -hs, 0), P(hs, -hs, 0), P(hs, hs, 0), P(-hs, hs, 0)]
    ys = [float(sample_ground_y(scene.fsb, c[0], c[2])) for c in corners_w]
    y_base = min(ys) + 0.006
    y_top = max(ys) + height
    y_bot = y_base - 0.32
    bev = 0.022
    frame_w = 0.055

    def add_q(pts_w, mat_name, uvs, outward=None):
        lpts = [scene.to_local(*p) for p in pts_w]
        if outward is not None:
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
            e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nx * outward[0] + ny * outward[1] + nz * outward[2] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in lpts]
        scene.mesh.add_face(idxs, mat_name, uvs=list(uvs), smooth=False)

    # 4 outer concrete riser skirts down into pavement
    for i in range(4):
        j = (i + 1) % 4
        cx_l = (corners_w[i][0] + corners_w[j][0]) * 0.5 - wx
        cz_l = (corners_w[i][2] + corners_w[j][2]) * 0.5 - wz
        out_l = (cx_l, 0.0, -cz_l)
        p_b0 = P((-hs, hs, -hs, -hs)[i], (-hs, -hs, hs, hs)[i], y_bot)
        p_b1 = P((-hs, hs, -hs, -hs)[j], (-hs, -hs, hs, hs)[j], y_bot)
        p_t0 = (corners_w[i][0], y_top - bev, corners_w[i][2])
        p_t1 = (corners_w[j][0], y_top - bev, corners_w[j][2])
        add_q([p_b0, p_b1, p_t1, p_t0], "TactileFrameConcreteDE", [(0, 0), (size, 0), (size, 0.25), (0, 0.25)], outward=out_l)

    # Concrete frame bevel + top frame + center textured tactile plate
    hi = hs - frame_w
    c_t = [P(-hs, -hs, y_top - bev), P(hs, -hs, y_top - bev), P(hs, hs, y_top - bev), P(-hs, hs, y_top - bev)]
    c_o = [P(-hs + bev, -hs + bev, y_top), P(hs - bev, -hs + bev, y_top), P(hs - bev, hs - bev, y_top), P(-hs + bev, hs - bev, y_top)]
    c_in = [P(-hi, -hi, y_top), P(hi, -hi, y_top), P(hi, hi, y_top), P(-hi, hi, y_top)]
    # Top frame quads (4 trapezoids)
    for i in range(4):
        j = (i + 1) % 4
        add_q([c_o[i], c_o[j], c_in[j], c_in[i]], "TactileFrameConcreteDE",
              [(0, 0), (size / 0.4, 0), ((size - 2 * frame_w) / 0.4, 0.14), (0, 0.14)], outward=(0, 0, 1))
    # Top bevel
    for i in range(4):
        j = (i + 1) % 4
        cx_l = (c_o[i][0] + c_o[j][0]) * 0.5 - wx
        cz_l = (c_o[i][2] + c_o[j][2]) * 0.5 - wz
        add_q([c_t[i], c_t[j], c_o[j], c_o[i]], "TactileFrameConcreteDE",
              [(0, 0), (size, 0), (size, 0.03), (0, 0.03)], outward=(cx_l, 0.0, -cz_l))

    # Raised textured DIN 32984 plate (+0.006 m proud above concrete frame, total <= +0.030 m)
    pl_y = y_top + 0.006
    pl = [P(-hi + 0.01, -hi + 0.01, pl_y), P(hi - 0.01, -hi + 0.01, pl_y),
          P(hi - 0.01, hi - 0.01, pl_y), P(-hi + 0.01, hi - 0.01, pl_y)]
    rim = [(p[0], y_top, p[2]) for p in pl]
    # Side edge of raised plate
    for i in range(4):
        j = (i + 1) % 4
        cx_l = (pl[i][0] + pl[j][0]) * 0.5 - wx
        cz_l = (pl[i][2] + pl[j][2]) * 0.5 - wz
        add_q([rim[i], rim[j], pl[j], pl[i]], "TactileFrameConcreteDE",
              [(0, 0), (0.3, 0), (0.3, 0.03), (0, 0.03)], outward=(cx_l, 0.0, -cz_l))
    add_q(pl, mat_top, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], outward=(0, 0, 1))
    TELEM["tactile_items"].append({"pos": [round(wx, 2), round(wz, 2)], "style": style, "yaw": yaw_deg, "size": size})


def _emit_gully(scene, wx, wz, yaw_deg=0.0, along=0.50, width=0.30):
    """3D cast-iron roadside stormwater gully with proud dark bezel + recessed grate bars."""
    ang = math.radians(yaw_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    tx, tz = ca, sa
    nx, nz = -sa, ca
    hl, hw = along * 0.5, width * 0.5
    gy = float(sample_ground_y(scene.fsb, wx, wz))
    y_top = gy + 0.026
    y_bot = gy - 0.28
    bw = 0.028
    grate_y = y_top - 0.012

    def P(su, sv, wy):
        return (wx + tx * su + nx * sv, wy, wz + tz * su + nz * sv)

    def add_q(pts_w, mat_name, uvs, outward=None):
        lpts = [scene.to_local(*p) for p in pts_w]
        if outward is not None:
            e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
            e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
            n_x = e1[1] * e2[2] - e1[2] * e2[1]
            n_y = e1[2] * e2[0] - e1[0] * e2[2]
            n_z = e1[0] * e2[1] - e1[1] * e2[0]
            if n_x * outward[0] + n_y * outward[1] + n_z * outward[2] < 0.0:
                lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in lpts], mat_name, uvs=list(uvs), smooth=False)

    # Outer cast-iron vertical frame sides
    cs = [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]
    for i in range(4):
        j = (i + 1) % 4
        mx = (cs[i][0] + cs[j][0]) * 0.5
        my = (cs[i][1] + cs[j][1]) * 0.5
        out_l = (tx * mx + nx * my, 0.0, tz * mx + nz * my)
        add_q([P(cs[i][0], cs[i][1], y_bot), P(cs[j][0], cs[j][1], y_bot),
               P(cs[j][0], cs[j][1], y_top), P(cs[i][0], cs[i][1], y_top)],
              "GullyCastRimDE", [(0, 0), (0.4, 0), (0.4, 0.25), (0, 0.25)], outward=out_l)

    # Frame rim top bars
    ix, iy = hl - bw, hw - bw
    rims = [
        [P(-hl, -hw, y_top), P(hl, -hw, y_top), P(ix, -iy, y_top), P(-ix, -iy, y_top)],
        [P(hl, -hw, y_top), P(hl, hw, y_top), P(ix, iy, y_top), P(ix, -iy, y_top)],
        [P(hl, hw, y_top), P(-hl, hw, y_top), P(-ix, iy, y_top), P(ix, iy, y_top)],
        [P(-hl, hw, y_top), P(-hl, -hw, y_top), P(-ix, -iy, y_top), P(-ix, iy, y_top)],
    ]
    for q in rims:
        add_q(q, "GullyCastRimDE", [(0, 0), (0.5, 0), (0.5, 0.08), (0, 0.08)], outward=(0, 0, 1))

    # Inner chamfered lip down to recessed grate
    it = [(-ix, -iy), (ix, -iy), (ix, iy), (-ix, iy)]
    ib = [(-ix + 0.012, -iy + 0.012), (ix - 0.012, -iy + 0.012),
          (ix - 0.012, iy - 0.012), (-ix + 0.012, iy - 0.012)]
    for i in range(4):
        j = (i + 1) % 4
        add_q([P(it[i][0], it[i][1], y_top), P(it[j][0], it[j][1], y_top),
               P(ib[j][0], ib[j][1], grate_y), P(ib[i][0], ib[i][1], grate_y)],
              "GullyCastRimDE", [(0, 0), (1, 0), (1, 0.15), (0, 0.15)], outward=(0, 0, 1))

    # Cast-iron grate top textured with crisp PBR 7-bar grate
    gx, gy2 = ix - 0.012, iy - 0.012
    gq = [P(-gx, -gy2, grate_y), P(gx, -gy2, grate_y), P(gx, gy2, grate_y), P(-gx, gy2, grate_y)]
    add_q(gq, "mz_gully_cast_iron", [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], outward=(0, 0, 1))
    TELEM["gullys"].append({"pos": [round(wx, 2), round(wz, 2)], "yaw": yaw_deg})


def build_scene():
    scene = MapScene(
        name=LID,
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    _register_extra_materials(scene)
    print(f"  [mz11_12_15] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ==========================================================================
    # SECTION 1: 15 REAL 1:1 HESSIAN APARTMENT BLOCKS & COMMERCIAL INFILL BUILDINGS
    # Covering every plain native OSM clay footprint in MZ-11, MZ-12, and MZ-15
    # ==========================================================================

    # --- MZ-11 West Residential Edge (Grifter Weg / Carl-Benz-Str. West) ---
    # 1) MZ11_W1: x=[136.0,146.0], z=[-275.4,-255.8] (10.0 x 19.6 m, 3F warm cream Hessian apartment)
    b = scene.add_building(
        [(136.0, -275.4), (146.0, -275.4), (146.0, -255.8), (136.0, -255.8)],
        floors=3, floor_h=2.98, roof="hip", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.48, mask=True, collider=True, name="mz11_w1_apartment",
    )
    b.add_window_grid("E", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("W", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("E", bay_indices=[1, 3], floors=[1, 2], depth=1.25, style="chamfered_concrete", parapet_h=1.02, flowers="lush")
    b.add_balcony_stack("W", bay_indices=[1], floors=[1, 2], depth=1.15, style="metal_railing", parapet_h=1.00, flowers="normal")
    b.add_stairwell_bay("E", center_u=b.faces["E"]["L"] * 0.5, width=2.2, top="flat", grid=(2, 5))
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.10, height=2.25, with_canopy=True)
    b.add_entry_door("N", center_u=b.faces["N"]["L"] * 0.5, width=1.00, height=2.18, with_canopy=True)
    _add_house_number_plaque(scene, b, "E", b.faces["E"]["L"] * 0.5 + 0.95, "23")
    _add_roof_dormers_and_chimney(scene, b, face_side="E", dormers=2, chim_side="N")
    _finish_building(scene, b, cellar_faces=("N", "S", "W"), cellar_step=5.5, skip_u={"N": [b.faces["N"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-11"})

    # 2) MZ11_W2: x=[136.0,146.0], z=[-255.4,-235.8] (10.0 x 19.6 m, 3F sand/sienna stucco apartment)
    b = scene.add_building(
        [(136.0, -255.4), (146.0, -255.4), (146.0, -235.8), (136.0, -235.8)],
        floors=3, floor_h=2.95, roof="gable", roof_mat="roof_brown_de",
        wall_mat="plaster_sand_de", plinth_h=0.46, mask=True, collider=True, name="mz11_w2_apartment",
    )
    b.add_window_grid("E", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("W", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("E", bay_indices=[0, 2], floors=[1, 2], depth=1.22, style="metal_railing", parapet_h=1.00, flowers="lush")
    b.add_balcony_stack("W", bay_indices=[2], floors=[1, 2], depth=1.15, style="chamfered_concrete", parapet_h=1.00, flowers="normal")
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    b.add_entry_door("S", center_u=b.faces["S"]["L"] * 0.5, width=1.00, height=2.18, with_canopy=True)
    _add_house_number_plaque(scene, b, "E", b.faces["E"]["L"] * 0.5 + 0.95, "25")
    _add_roof_dormers_and_chimney(scene, b, face_side="E", dormers=2, chim_side="S")
    _finish_building(scene, b, cellar_faces=("S", "N", "W"), cellar_step=5.5, skip_u={"S": [b.faces["S"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-11"})

    # 3) MZ11_Wc: x=[135.8,145.2], z=[-290.2,-277.9] (9.4 x 12.3 m, 3F corner apartment)
    b = scene.add_building(
        [(135.8, -290.2), (145.2, -290.2), (145.2, -277.9), (135.8, -277.9)],
        floors=3, floor_h=2.94, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_warm_de", plinth_h=0.46, mask=True, collider=True, name="mz11_wc_corner_apt",
    )
    b.add_window_grid("E", floors=3, bays=3, style="casement_de", recess=0.10)
    b.add_window_grid("W", floors=3, bays=3, style="casement_de", recess=0.10)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("E", bay_indices=[1], floors=[1, 2], depth=1.20, style="chamfered_concrete", parapet_h=1.02, flowers="lush")
    b.add_balcony_stack("S", bay_indices=[1], floors=[1, 2], depth=1.12, style="metal_railing", parapet_h=1.00, flowers="normal")
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.06, height=2.22, with_canopy=True)
    b.add_entry_door("N", center_u=b.faces["N"]["L"] * 0.5, width=1.00, height=2.18, with_canopy=True)
    _add_house_number_plaque(scene, b, "E", b.faces["E"]["L"] * 0.5 + 0.90, "17")
    _add_roof_dormers_and_chimney(scene, b, face_side="E", dormers=2, chim_side="E")
    _finish_building(scene, b, cellar_faces=("N", "S", "W"), cellar_step=5.0, skip_u={"N": [b.faces["N"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-11"})

    # 4) MZ11_Wshed: x=[143.4,148.1], z=[-298.8,-293.6] (4.7 x 5.2 m, 1.5F warm-brick & cream gable German annex)
    b = scene.add_building(
        [(143.4, -298.8), (148.1, -298.8), (148.1, -293.6), (143.4, -293.6)],
        floors=1, floor_h=3.05, roof="gable", roof_mat="roof_brown_de",
        wall_mat="plaster_cream_de", plinth_h=0.38, mask=True, collider=True, name="mz11_wshed_brick_annex",
    )
    b.add_window_grid("E", floors=1, bays=2, style="casement_de", recess=0.11)
    b.add_window_grid("W", floors=1, bays=2, style="casement_de", recess=0.11)
    b.add_window_grid("N", floors=1, bays=1, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=1, bays=1, style="casement_de", recess=0.11)
    b.add_entry_door("E", center_u=2.60, width=0.96, height=2.18, with_canopy=True)
    _add_house_number_plaque(scene, b, "E", 0.22, "19A")
    _add_wshed_details(scene, b)
    _finish_building(scene, b, cellar_faces=("E", "W"), cellar_step=2.4, skip_u={"E": [2.60]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-11"})

    # 5) MZ11_W3: x=[138.9,145.3], z=[-309.2,-299.2] (6.4 x 10.0 m, 2F ochre stucco infill)
    b = scene.add_building(
        [(138.9, -309.2), (145.3, -309.2), (145.3, -299.2), (138.9, -299.2)],
        floors=2, floor_h=3.02, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_ochre_de", plinth_h=0.46, mask=True, collider=True, name="mz11_w3_ochre_house",
    )
    b.add_window_grid("E", floors=2, bays=3, style="casement_de", recess=0.11)
    b.add_window_grid("W", floors=2, bays=3, style="casement_de", recess=0.11)
    b.add_window_grid("N", floors=2, bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=2, bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("E", bay_indices=[1], floors=[1], depth=1.18, style="chamfered_concrete", parapet_h=1.00, flowers="lush")
    b.add_balcony_stack("S", bay_indices=[0], floors=[1], depth=1.10, style="metal_railing", parapet_h=0.98, flowers="normal")
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.04, height=2.20, with_canopy=True)
    _add_house_number_plaque(scene, b, "E", b.faces["E"]["L"] * 0.5 + 0.88, "19")
    _add_roof_dormers_and_chimney(scene, b, face_side="E", dormers=1, chim_side="S")
    _finish_building(scene, b, cellar_faces=("N", "S", "W"), cellar_step=4.0)
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-11"})

    # --- MZ-12 North & South Infill Apartments (Justus-von-Liebig / Werner-von-Siemens) ---
    # 6) MZ12_N1: x=[336.2,377.6], z=[-245.6,-229.8] (41.4 x 15.8 m, 3F double-width Hessian apartment block)
    b = scene.add_building(
        [(336.2, -245.6), (377.6, -245.6), (377.6, -229.8), (336.2, -229.8)],
        floors=3, floor_h=2.98, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_cream_de", plinth_h=0.50, mask=True, collider=True, name="mz12_n1_apartment_row",
    )
    b.add_window_grid("N", floors=3, bays=7, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=3, bays=7, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=3, bays=3, style="casement_de", recess=0.11)
    b.add_window_grid("W", floors=3, bays=3, style="casement_de", recess=0.11)
    b.add_balcony_stack("N", bay_indices=[1, 3, 5], floors=[1, 2], depth=1.25, style="chamfered_concrete", parapet_h=1.02, flowers="lush")
    b.add_balcony_stack("S", bay_indices=[2, 4], floors=[1, 2], depth=1.18, style="metal_railing", parapet_h=1.00, flowers="lush")
    b.add_balcony_stack("W", bay_indices=[1], floors=[1, 2], depth=1.18, style="chamfered_concrete", parapet_h=1.00, flowers="normal")
    b.add_stairwell_bay("N", center_u=b.faces["N"]["L"] * 0.5, width=2.4, top="semicircular_arch", grid=(2, 5))
    b.add_entry_door("N", center_u=b.faces["N"]["L"] * 0.5, width=1.12, height=2.26, with_canopy=True)
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.08, height=2.24, with_canopy=True)
    b.add_shopfront("S", ground_h=3.35, sign_text="BAVIERT BAECKEREI & CAFE", awning_color=(148, 36, 34), margin_ratio=0.04)
    _add_house_number_plaque(scene, b, "N", b.faces["N"]["L"] * 0.5 + 1.15, "4")
    _add_roof_dormers_and_chimney(scene, b, face_side="S", dormers=4, chim_side="W")
    _finish_building(scene, b, cellar_faces=("N", "W", "E"), cellar_step=6.5, skip_u={"N": [b.faces["N"]["L"] * 0.5], "W": [b.faces["W"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-12"})

    # 7) MZ12_N2: x=[349.8,358.0], z=[-228.6,-214.2] (8.2 x 14.4 m, 3F corner stucco house)
    b = scene.add_building(
        [(349.8, -228.6), (358.0, -228.6), (358.0, -214.2), (349.8, -214.2)],
        floors=3, floor_h=2.92, roof="hip", roof_mat="roof_brown_de",
        wall_mat="plaster_sand_de", plinth_h=0.46, mask=True, collider=True, name="mz12_n2_corner_house",
    )
    b.add_window_grid("W", floors=3, bays=3, style="casement_de", recess=0.10)
    b.add_window_grid("E", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("N", floors=[0, 1, 2], bays=1, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=[0, 1, 2], bays=1, style="casement_de", recess=0.10)
    b.add_balcony_stack("W", bay_indices=[1], floors=[1, 2], depth=1.18, style="chamfered_concrete", parapet_h=1.00, flowers="lush")
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.04, height=2.20, with_canopy=True)
    _add_house_number_plaque(scene, b, "W", b.faces["W"]["L"] * 0.5 + 0.88, "6")
    _add_roof_dormers_and_chimney(scene, b, face_side="W", dormers=2, chim_side="E")
    _finish_building(scene, b, cellar_faces=("W", "N", "E"), cellar_step=5.0, skip_u={"W": [b.faces["W"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-12"})

    # 8) MZ12_C: x=[321.2,335.2], z=[-246.0,-228.5] (14.0 x 17.5 m, 3F warm-brick & cream Hessian apartment)
    b = scene.add_building(
        [(321.2, -246.0), (335.2, -246.0), (335.2, -228.5), (321.2, -228.5)],
        floors=3, floor_h=2.96, roof="gable", roof_mat="roof_clay_de",
        wall_mat="brick_warm_de", plinth_h=0.50, mask=True, collider=True, name="mz12_c_brick_apt",
    )
    b.add_window_grid("N", floors=3, bays=3, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=3, bays=3, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=3, bays=3, style="casement_de", recess=0.11)
    b.add_window_grid("W", floors=3, bays=3, style="casement_de", recess=0.11)
    b.add_balcony_stack("E", bay_indices=[1], floors=[1, 2], depth=1.22, style="metal_railing", parapet_h=1.02, flowers="lush")
    b.add_balcony_stack("W", bay_indices=[1], floors=[1, 2], depth=1.18, style="chamfered_concrete", parapet_h=1.00, flowers="lush")
    b.add_balcony_stack("N", bay_indices=[1], floors=[1, 2], depth=1.15, style="chamfered_concrete", parapet_h=1.00, flowers="normal")
    b.add_entry_door("N", center_u=b.faces["N"]["L"] * 0.5, width=1.08, height=2.24, with_canopy=True)
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.04, height=2.20, with_canopy=True)
    _add_house_number_plaque(scene, b, "N", b.faces["N"]["L"] * 0.5 + 0.95, "2A")
    _add_roof_dormers_and_chimney(scene, b, face_side="E", dormers=2, chim_side="N")
    _finish_building(scene, b, cellar_faces=("W", "N", "E", "S"), cellar_step=5.2,
                     skip_u={"W": [b.faces["W"]["L"] * 0.5], "N": [b.faces["N"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-12"})

    # 9) MZ12_S1: x=[264.2,272.0], z=[-295.0,-281.8] (7.8 x 13.2 m, 2F warm cream + slate roof)
    b = scene.add_building(
        [(264.2, -295.0), (272.0, -295.0), (272.0, -281.8), (264.2, -281.8)],
        floors=2, floor_h=3.04, roof="gable", roof_mat="roof_slate_de",
        wall_mat="plaster_cream_de", plinth_h=0.44, mask=True, collider=True, name="mz12_s1_stucco_house",
    )
    b.add_window_grid("E", floors=2, bays=3, style="casement_de", recess=0.10)
    b.add_window_grid("W", floors=2, bays=3, style="casement_de", recess=0.10)
    b.add_window_grid("N", floors=2, bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=2, bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("E", bay_indices=[1], floors=[1], depth=1.20, style="chamfered_concrete", parapet_h=1.00, flowers="lush")
    b.add_balcony_stack("W", bay_indices=[0], floors=[1], depth=1.12, style="metal_railing", parapet_h=0.98, flowers="normal")
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.04, height=2.20, with_canopy=True)
    b.add_entry_door("N", center_u=b.faces["N"]["L"] * 0.5, width=1.00, height=2.18, with_canopy=True)
    _add_house_number_plaque(scene, b, "E", b.faces["E"]["L"] * 0.5 + 0.88, "16")
    _add_roof_dormers_and_chimney(scene, b, face_side="E", dormers=2, chim_side="N")
    _finish_building(scene, b, cellar_faces=("N", "W", "S"), cellar_step=4.8, skip_u={"N": [b.faces["N"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-12"})

    # 10) MZ12_S2: x=[245.8,262.8], z=[-305.6,-296.2] (17.0 x 9.4 m, bright travertine commercial Praxis)
    b = scene.add_building(
        [(245.8, -305.6), (262.8, -305.6), (262.8, -296.2), (245.8, -296.2)],
        floors=2, floor_h=3.28, roof="flat",
        roof_mat="roof_metal_de", wall_mat="clad_travertine", plinth_h=0.48, mask=True, collider=True, name="mz12_s2_praxis_commercial",
    )
    b.add_window_grid("N", floors=[1], bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=2, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=2, bays=2, style="ribbon", recess=0.10)
    b.add_window_grid("W", floors=2, bays=2, style="ribbon", recess=0.10)
    b.add_shopfront("N", ground_h=3.45, sign_text="PRAXIS AM CARL-BENZ-PARK", awning_color=None, margin_ratio=0.06)
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.10, height=2.25, with_canopy=True)
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    _add_parapet_box(scene, b, "N", b.faces["N"]["L"] * 0.5, width=2.2, height=0.92, depth=1.1, mat="clad_modern_grey")
    _add_parapet_box(scene, b, "S", b.faces["S"]["L"] * 0.5, width=2.4, height=0.88, depth=1.0, mat="clad_modern_grey")
    _finish_building(scene, b, cellar_faces=("W", "E", "S"), cellar_step=5.0, skip_u={"W": [b.faces["W"]["L"] * 0.5], "E": [b.faces["E"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-12"})

    # --- MZ-15 East Corridor (EAM Netz / ALDI / Europaplatz Cineplex West Frontage) ---
    # 11) MZ15_E1a: x=[767.0,779.5], z=[-288.0,-254.0] (12.5 x 34.0 m, 4F commercial/office block facing FEA)
    b = scene.add_building(
        [(767.0, -288.0), (779.5, -288.0), (779.5, -254.0), (767.0, -254.0)],
        floors=4, floor_h=2.98, roof="flat",
        roof_mat="roof_metal_de", wall_mat="clad_modern_grey", plinth_h=0.52, mask=True, collider=True, name="mz15_e1a_office_block",
    )
    b.add_window_grid("W", floors=4, bays=7, style="ribbon", recess=0.11)
    b.add_window_grid("E", floors=4, bays=7, style="ribbon", recess=0.11)
    b.add_window_grid("N", floors=[0, 1, 2, 3], bays=3, style="curtain_wall", recess=0.10)
    b.add_window_grid("S", floors=[0, 1, 2, 3], bays=3, style="curtain_wall", recess=0.10)
    b.add_stairwell_bay("W", center_u=b.faces["W"]["L"] * 0.5, width=2.6, top="flat", grid=(2, 6))
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.15, height=2.28, with_canopy=True)
    b.add_shopfront("N", ground_h=3.55, sign_text="BANK & FINANZ BAUNATAL", awning_color=None, margin_ratio=0.05)
    _add_parapet_box(scene, b, "W", 8.5, width=3.0, height=1.05, depth=1.4, mat="clad_modern_grey")
    _add_parapet_box(scene, b, "W", 24.0, width=2.8, height=1.05, depth=1.4, mat="clad_modern_grey")
    _finish_building(scene, b, cellar_faces=("N", "S", "E"), cellar_step=7.0)
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-15"})

    # 12) MZ15_E1b: x=[767.0,779.5], z=[-253.4,-226.6] (12.5 x 26.8 m, 3F warm plaster corner block)
    b = scene.add_building(
        [(767.0, -253.4), (779.5, -253.4), (779.5, -226.6), (767.0, -226.6)],
        floors=3, floor_h=3.02, roof="hip", roof_mat="roof_clay_de",
        wall_mat="plaster_warm_de", plinth_h=0.48, mask=True, collider=True, name="mz15_e1b_corner_block",
    )
    b.add_window_grid("W", floors=3, bays=5, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=3, bays=5, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("W", bay_indices=[1, 3], floors=[1, 2], depth=1.22, style="chamfered_concrete", parapet_h=1.02, flowers="lush")
    b.add_balcony_stack("N", bay_indices=[0], floors=[1, 2], depth=1.15, style="metal_railing", parapet_h=1.00, flowers="normal")
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.10, height=2.24, with_canopy=True)
    _add_house_number_plaque(scene, b, "W", b.faces["W"]["L"] * 0.5 + 0.95, "8")
    _add_roof_dormers_and_chimney(scene, b, face_side="W", dormers=3, chim_side="S")
    _finish_building(scene, b, cellar_faces=("N", "S", "E"), cellar_step=5.5)
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-15"})

    # 13) MZ15_E2: x=[767.0,779.5], z=[-380.4,-362.4] (12.5 x 18.0 m)
    b = scene.add_building(
        [(767.0, -380.4), (779.5, -380.4), (779.5, -362.4), (767.0, -362.4)],
        floors=3, floor_h=2.98, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_sand_de", plinth_h=0.46, mask=True, collider=True, name="mz15_e2_apartment",
    )
    b.add_window_grid("W", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("W", bay_indices=[1, 3], floors=[1, 2], depth=1.20, style="chamfered_concrete", parapet_h=1.02, flowers="lush")
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    _add_house_number_plaque(scene, b, "W", b.faces["W"]["L"] * 0.5 + 0.92, "11")
    _add_roof_dormers_and_chimney(scene, b, face_side="W", dormers=2, chim_side="N")
    _finish_building(scene, b, cellar_faces=("N", "E", "S"), cellar_step=5.0)
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-15"})

    # 14) MZ15_E3 + MZ15_E4: x=[767.0,779.5], z=[-421.8,-382.0]
    b = scene.add_building(
        [(767.0, -402.5), (779.5, -402.5), (779.5, -382.0), (767.0, -382.0)],
        floors=3, floor_h=2.98, roof="gable", roof_mat="roof_brown_de",
        wall_mat="plaster_cream_de", plinth_h=0.48, mask=True, collider=True, name="mz15_e3_apartment",
    )
    b.add_window_grid("W", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("W", bay_indices=[1, 3], floors=[1, 2], depth=1.20, style="metal_railing", parapet_h=1.02, flowers="lush")
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    _add_house_number_plaque(scene, b, "W", b.faces["W"]["L"] * 0.5 + 0.92, "13")
    _add_roof_dormers_and_chimney(scene, b, face_side="W", dormers=2, chim_side="S")
    _finish_building(scene, b, cellar_faces=("N", "E", "S"), cellar_step=5.5)
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-15"})

    b = scene.add_building(
        [(767.0, -421.8), (779.5, -421.8), (779.5, -403.5), (767.0, -403.5)],
        floors=3, floor_h=2.96, roof="gable", roof_mat="roof_clay_de",
        wall_mat="plaster_ochre_de", plinth_h=0.46, mask=True, collider=True, name="mz15_e4_apartment",
    )
    b.add_window_grid("W", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=3, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("N", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("S", floors=[0, 1, 2], bays=2, style="casement_de", recess=0.10)
    b.add_balcony_stack("W", bay_indices=[1, 3], floors=[1, 2], depth=1.20, style="chamfered_concrete", parapet_h=1.02, flowers="lush")
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    _add_house_number_plaque(scene, b, "W", b.faces["W"]["L"] * 0.5 + 0.92, "15")
    _add_roof_dormers_and_chimney(scene, b, face_side="W", dormers=2, chim_side="N")
    _finish_building(scene, b, cellar_faces=("N", "S", "E"), cellar_step=5.0)
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-15"})

    # 15) MZ15_EAM_annex: x=[560.6,576.4], z=[-305.0,-294.6] (15.8 x 10.4 m, 2F EAM technical annex)
    b = scene.add_building(
        [(560.6, -305.0), (576.4, -305.0), (576.4, -294.6), (560.6, -294.6)],
        floors=2, floor_h=3.25, roof="flat",
        roof_mat="roof_metal_de", wall_mat="brick_warm_de", plinth_h=0.50, mask=True, collider=True, name="mz15_eam_service_annex",
    )
    b.add_window_grid("N", floors=[1], bays=4, style="ribbon", recess=0.11)
    b.add_window_grid("S", floors=2, bays=4, style="casement_de", recess=0.11)
    b.add_window_grid("E", floors=2, bays=2, style="casement_de", recess=0.10)
    b.add_window_grid("W", floors=2, bays=2, style="casement_de", recess=0.10)
    b.add_shopfront("N", ground_h=3.35, sign_text="EAM NETZ SERVICE", awning_color=None, margin_ratio=0.06)
    b.add_entry_door("E", center_u=b.faces["E"]["L"] * 0.5, width=1.12, height=2.25, with_canopy=True)
    b.add_entry_door("W", center_u=b.faces["W"]["L"] * 0.5, width=1.08, height=2.22, with_canopy=True)
    _add_parapet_box(scene, b, "N", b.faces["N"]["L"] * 0.5, width=2.4, height=0.95, depth=1.1, mat="clad_modern_grey")
    _add_parapet_box(scene, b, "S", b.faces["S"]["L"] * 0.5, width=2.5, height=0.92, depth=1.0, mat="clad_modern_grey")
    _finish_building(scene, b, cellar_faces=("W", "E"), cellar_step=4.5, skip_u={"W": [b.faces["W"]["L"] * 0.5], "E": [b.faces["E"]["L"] * 0.5]})
    TELEM["buildings"].append({"name": b.name, "mz": "MZ-15"})

    # ==========================================================================
    # SECTION 2: CLEAN SINGLE CHAMFERED GRANITE CURBS (BordsteinGranitDE) + FOOTPATHS
    # Placed strictly outside GM_ASPHALT on real verge/frontage edges (no stacking!)
    # ==========================================================================
    def add_clean_curb_sidewalk(pts, side=+1, foot_w=1.30, curb_h=0.12, curb_w=0.16, name="curb"):
        """Terrain-hugging chamfered granite curb + draped paver footpath.

        Every curb top is bounded to [local_fsb_ground + 0.032, +0.038] and every
        footpath vertex is draped to [g + 0.032, y_top + 0.006] so there is ZERO
        floating edge / bump on the sidewalk or road (max +4.4 cm above live FSB),
        smooth QP curvature <= 0.015, buried skirts, and zero GM_ASPHALT hits.
        """
        from mapkit.streets import _polyline_normals, _emit_oriented_curb_strip, _add_vertical_cap

        # Ensure strictly outside GM_ASPHALT (check point + 0.35m halo)
        pts_safe = []
        for (wx, wz) in pts:
            px, pz = float(wx), float(wz)
            for _ in range(16):
                ok = True
                for ox, oz in ((0, 0), (-0.32, 0), (0.32, 0), (0, -0.32), (0, 0.32)):
                    if scene.is_asphalt(px + ox, pz + oz):
                        ok = False
                        break
                if ok:
                    break
                if side >= 0:
                    px -= 0.02
                    pz -= 0.20
                else:
                    px -= 0.02
                    pz += 0.20
            pts_safe.append((px, pz))

        # Densify to ~2 m stations and precompute local FSB ground in one pass
        arr = []
        for i in range(len(pts_safe) - 1):
            x0, z0 = pts_safe[i]
            x1, z1 = pts_safe[i + 1]
            seg_len = math.hypot(x1 - x0, z1 - z0)
            n_st = max(1, int(math.ceil(seg_len / 2.0)))
            for k in range(n_st + (1 if i == len(pts_safe) - 2 else 0)):
                t = k / float(n_st)
                arr.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
        if len(arr) < 2:
            return
        p_xz = np.asarray(arr, dtype=np.float64)
        n = len(p_xz)
        normals = _polyline_normals(p_xz)
        sgn = 1.0 if float(side) >= 0.0 else -1.0
        s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(p_xz[:, 0]), np.diff(p_xz[:, 1])))])

        g_curb = np.zeros(n, dtype=np.float64)
        g_mid = np.zeros(n, dtype=np.float64)
        g_out = np.zeros(n, dtype=np.float64)
        for i in range(n):
            wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
            nx, nz = normals[i]
            nx *= sgn; nz *= sgn
            g_curb[i] = float(sample_ground_y(scene.fsb, wx, wz))
            g_mid[i] = float(sample_ground_y(scene.fsb, wx + nx * foot_w * 0.55, wz + nz * foot_w * 0.55))
            g_out[i] = float(sample_ground_y(scene.fsb, wx + nx * foot_w, wz + nz * foot_w))

        # Terrain-hugging bounded QP curb top profile: [g_curb + 0.032, g_curb + 0.038]
        y_lo = g_curb + 0.032
        y_hi = g_curb + 0.038
        y_top = _qp_bounded_profile(s, y_lo, y_hi, iters=60000)
        y_top = np.clip(y_top, y_lo, y_hi)
        max_curv_fine = float(np.max(np.abs(2.0 * np.diff(np.diff(y_top) / np.maximum(np.diff(s), 1e-4)) / (np.diff(s)[1:] + np.diff(s)[:-1])))) if n >= 3 else 0.0
        nbin = max(2, int(math.ceil(float(s[-1]) / 1.0)))
        bu = np.linspace(0.0, float(s[-1]), nbin)
        by = np.interp(bu, s, y_top)
        bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
        bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
        max_curv_1m = float(np.max(np.abs(bd2)))

        scene.curb_profiles.append({
            "kind": "sidewalk",
            "max_curv": max_curv_fine,
            "max_curv_allowed": 0.015,
            "pts_xz": p_xz,
            "y_road": g_curb,
            "y_top": y_top,
        })
        TELEM["kerb_profiles"].append({
            "name": name, "n_pts": n,
            "max_curv": round(float(max_curv_fine), 5),
            "max_curv_1m": round(float(max_curv_1m), 5),
            "allowed": 0.015,
        })

        skirt = 0.25
        bev = 0.03
        n_road_out = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
        n_side_out = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
        curb_mat = "BordsteinGranitDE"

        c_riser_bot = [(float(p_xz[i, 0]), float(g_curb[i]) - skirt, float(p_xz[i, 1])) for i in range(n)]
        c_riser_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
        c_bev_top = [(float(p_xz[i, 0]) + n_side_out[i][0] * bev, float(y_top[i]), float(p_xz[i, 1]) + n_side_out[i][1] * bev) for i in range(n)]
        c_top_out = [(float(p_xz[i, 0]) + n_side_out[i][0] * curb_w, float(y_top[i]), float(p_xz[i, 1]) + n_side_out[i][1] * curb_w) for i in range(n)]

        # 1) Single chamfered granite Hochbordstein ribbon (riser + bevel + top)
        _emit_oriented_curb_strip(scene, c_riser_bot, c_riser_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
        _emit_oriented_curb_strip(scene, c_riser_top, c_bev_top, curb_mat, n_road_out, uv_s=1.0, v_from_z=True)
        _emit_oriented_curb_strip(scene, c_bev_top, c_top_out, curb_mat, n_road_out, uv_s=1.0, v_from_z=False)

        # 2) Warm-grey draped paver sidewalk interpolating down to local ground +3.6 cm
        sett_w = 0.20
        g_strip = [(c_top_out[i][0] + n_side_out[i][0] * sett_w, float(y_top[i]) - 0.003, c_top_out[i][2] + n_side_out[i][1] * sett_w) for i in range(n)]
        sw_mid_y = [min(float(y_top[i]) + 0.004, float(g_mid[i]) + 0.036, max(float(g_mid[i]) + 0.034, float(y_top[i]) - 0.35)) for i in range(n)]
        sw_mid = [(float(p_xz[i, 0]) + n_side_out[i][0] * foot_w * 0.55, float(sw_mid_y[i]), float(p_xz[i, 1]) + n_side_out[i][1] * foot_w * 0.55) for i in range(n)]
        sw_out_y = [min(float(y_top[i]) + 0.002, float(g_out[i]) + 0.036, max(float(g_out[i]) + 0.034, float(y_top[i]) - 0.40)) for i in range(n)]
        sw_out = [(float(p_xz[i, 0]) + n_side_out[i][0] * foot_w, float(sw_out_y[i]), float(p_xz[i, 1]) + n_side_out[i][1] * foot_w) for i in range(n)]
        sb_bot = [(sw_out[i][0], float(g_out[i]) - 0.14, sw_out[i][2]) for i in range(n)]
        _emit_oriented_curb_strip(scene, c_top_out, g_strip, "cobble_cool_de", n_side_out, uv_s=2.0, v_from_z=False)
        _emit_oriented_curb_strip(scene, g_strip, sw_mid, "concrete_block_de", n_side_out, uv_s=float(scene.mesh.uv_meters), v_from_z=False)
        _emit_oriented_curb_strip(scene, sw_mid, sw_out, "concrete_block_de", n_side_out, uv_s=float(scene.mesh.uv_meters), v_from_z=False)
        _emit_oriented_curb_strip(scene, sb_bot, sw_out, "concrete_block_de", n_side_out, uv_s=1.0, v_from_z=True)
        _add_vertical_cap(scene, c_top_out[0], sw_out[0], c_riser_bot[0], sb_bot[0],
                          (c_riser_bot[0][0] - c_riser_bot[1][0], c_riser_bot[0][2] - c_riser_bot[1][2]), curb_mat)
        _add_vertical_cap(scene, c_top_out[-1], sw_out[-1], c_riser_bot[-1], sb_bot[-1],
                          (c_riser_bot[-1][0] - c_riser_bot[-2][0], c_riser_bot[-1][2] - c_riser_bot[-2][2]), curb_mat)

    # 2A) MZ-11 West frontage terrain-hugging sidewalk segments (x=150.4, side=-1)
    for seg_i, (za, zb) in enumerate([
        (-301.0, -296.0), (-295.0, -288.0), (-287.0, -280.0),
        (-276.0, -268.0), (-266.0, -259.0), (-257.0, -249.0),
    ], start=1):
        add_clean_curb_sidewalk([(150.4, za), (150.4, 0.5 * (za + zb)), (150.4, zb)], side=-1.0, foot_w=1.30, name=f"K_MZ11_west_walk_{seg_i}")
    # 2B) MZ-12 Justus-von-Liebig / MZ12_N1 north frontage (z=-228.4, x=338..375, side=+1)
    add_clean_curb_sidewalk([(338.0, -228.4), (346.5, -228.4), (356.0, -228.4), (366.0, -228.4), (375.0, -228.4)], side=+1.0, foot_w=1.30, name="K_MZ12_north_walk")
    # 2C) MZ-15 East frontage terrain-hugging sidewalk segments (x=764.8, side=-1)
    for seg_i, (za, zb) in enumerate([
        (-410.0, -405.0), (-394.0, -388.0), (-387.0, -379.0), (-370.0, -364.0),
    ], start=1):
        add_clean_curb_sidewalk([(764.8, za), (764.8, 0.5 * (za + zb)), (764.8, zb)], side=-1.0, foot_w=1.30, name=f"K_MZ15_east_walk_s{seg_i}")
    for seg_i, (za, zb) in enumerate([
        (-284.0, -278.0), (-266.0, -261.0), (-259.0, -252.0),
        (-251.0, -246.0), (-246.0, -240.0),
    ], start=1):
        add_clean_curb_sidewalk([(764.8, za), (764.8, 0.5 * (za + zb)), (764.8, zb)], side=-1.0, foot_w=1.30, name=f"K_MZ15_east_walk_n{seg_i}")

    # ==========================================================================
    # SECTION 3: MANICURED ALPHA-MASK HEDGES & GARDEN FRONTAGES (replace bare GM_VERGE)
    # All strictly off asphalt, outside building masks
    # ==========================================================================
    hedge_runs = [
        # MZ-11 apartments front hedges
        ([(148.4, -274.2), (148.4, -266.0)], 1.02, 0.68, 1101),
        ([(148.4, -264.8), (148.4, -257.2)], 0.96, 0.64, 1102),
        ([(148.4, -253.8), (148.4, -246.0)], 1.02, 0.68, 1103),
        ([(148.4, -244.8), (148.4, -237.0)], 0.98, 0.65, 1104),
        ([(147.2, -289.0), (147.2, -280.0)], 0.92, 0.62, 1105),
        # MZ-12 north apartment row garden hedge & corner accents
        ([(338.0, -227.4), (348.0, -227.4)], 1.06, 0.70, 1201),
        ([(359.0, -227.4), (368.0, -227.4)], 1.06, 0.70, 1202),
        ([(369.0, -227.4), (376.8, -227.4)], 1.02, 0.68, 1203),
        ([(337.0, -230.2), (343.0, -230.2)], 0.95, 0.64, 1204),
        ([(360.2, -213.8), (360.2, -226.0)], 1.02, 0.66, 1205),
        # MZ-15 East frontage hedges & evergreen garden screens
        ([(765.6, -286.8), (765.6, -278.0)], 1.04, 0.68, 1501),
        ([(765.6, -277.0), (765.6, -268.0)], 0.98, 0.64, 1502),
        ([(765.6, -256.0), (765.6, -246.0)], 1.04, 0.68, 1503),
        ([(765.6, -245.0), (765.6, -236.0)], 0.98, 0.65, 1504),
        ([(765.6, -379.2), (765.6, -370.0)], 1.02, 0.66, 1505),
        ([(765.6, -369.0), (765.6, -361.8)], 0.96, 0.64, 1506),
        ([(765.6, -401.5), (765.6, -392.0)], 1.02, 0.66, 1507),
        ([(765.6, -391.0), (765.6, -382.4)], 0.96, 0.64, 1508),
        ([(765.6, -420.8), (765.6, -411.5)], 1.02, 0.66, 1509),
        ([(765.6, -410.5), (765.6, -403.6)], 0.96, 0.64, 1510),
        # MZ-15 EAM annex frontage hedge
        ([(562.0, -294.0), (574.8, -294.0)], 0.96, 0.62, 1520),
    ]
    for pts_h, hh, hw, seed in hedge_runs:
        # Verify start/end clear of asphalt
        if any(scene.is_asphalt(p[0], p[1]) for p in pts_h):
            print(f"  [skip hedge seed={seed}] on asphalt")
            continue
        _add_compact_hedge(scene, pts_h, height=hh, width=hw, seed=seed, spacing=1.30)
        TELEM["hedges"].append({"p0": [round(pts_h[0][0], 1), round(pts_h[0][1], 1)], "p1": [round(pts_h[-1][0], 1), round(pts_h[-1][1], 1)]})

    # ==========================================================================
    # SECTION 4: CRISP ELEVATED TACTILE PADS & CAST-IRON GULLIES
    # Strictly on GM_PAVING(2)/GM_SIDEWALK(7)/GM_VERGE(9) >= 0.45 m outside GM_ASPHALT
    # ==========================================================================
    def _safe_for_pad(wx, wz, pad_r=0.55):
        for dx in (-pad_r, -pad_r * 0.5, 0.0, pad_r * 0.5, pad_r):
            for dz in (-pad_r, -pad_r * 0.5, 0.0, pad_r * 0.5, pad_r):
                if scene.is_asphalt(wx + dx, wz + dz):
                    return False
        return True

    # MZ-11 West Junction tactile pads + gully (all on flat, off-asphalt spots)
    for wx, wz, yw, st in [
        (236.7, -312.5, 0.0, "blister"),
        (240.95, -310.25, 0.0, "ribbed"),
        (234.2, -305.8, 90.0, "blister"),
    ]:
        if _safe_for_pad(wx, wz, 0.50):
            _emit_tactile_pad(scene, wx, wz, yaw_deg=yw, style=st, size=0.68)
    if _safe_for_pad(245.5, -310.45, 0.42):
        _emit_gully(scene, 245.5, -310.45, yaw_deg=0.0)

    # MZ-12 Justus-von-Liebig crossing tactile pads + gully (flat strip z=-295.7)
    for wx, wz, yw, st in [
        (339.8, -295.7, 0.0, "blister"),
        (340.9, -295.7, 0.0, "ribbed"),
        (349.8, -295.7, 0.0, "blister"),
        (350.9, -295.7, 0.0, "ribbed"),
    ]:
        if _safe_for_pad(wx, wz, 0.50):
            _emit_tactile_pad(scene, wx, wz, yaw_deg=yw, style=st, size=0.66)
    if _safe_for_pad(348.2, -297.9, 0.40):
        _emit_gully(scene, 348.2, -297.9, yaw_deg=0.0)

    # MZ-15 FEA Nordhoff Crossing tactile pads + cast-iron gullies (flat, off-asphalt)
    for wx, wz, yw, st in [
        (701.0, -359.4, 90.0, "ribbed"),
        (707.5, -357.0, 90.0, "blister"),
        (708.2, -357.0, 90.0, "ribbed"),
        (747.0, -338.7, 90.0, "blister"),
        (747.7, -338.7, 90.0, "ribbed"),
        (750.1, -343.2, 0.0, "blister"),
    ]:
        if _safe_for_pad(wx, wz, 0.44):
            _emit_tactile_pad(scene, wx, wz, yaw_deg=yw, style=st, size=0.64)
    for wx, wz, yw in [
        (750.2, -339.2, 0.0),
        (730.2, -359.8, 90.0),
        (707.6, -359.8, 90.0),
    ]:
        if _safe_for_pad(wx, wz, 0.40):
            _emit_gully(scene, wx, wz, yaw_deg=yw)

    # ==========================================================================
    # SECTION 5: GROUNDED GALVANIZED LED LAMPS (dedup >= 11 m) & StVO SIGNS
    # ==========================================================================
    lamp_pts = [
        (149.6, -281.5),
        (149.6, -247.0),
        (345.5, -227.5),
        (764.0, -398.0),
        (764.0, -286.0),
        (764.0, -262.0),
        (765.4, -336.0),
    ]
    for lp in lamp_pts:
        n_add = scene.add_lamp_row([lp], spacing=100.0, style="de_galv_led", min_dedup_m=11.0)
        if n_add:
            TELEM["lamps"].append([round(lp[0], 2), round(lp[1], 2)])

    sign_specs = [
        ((237.4, -310.6), 180.0, "Z350", 2.35),
        ((351.5, -296.2), 90.0, "Z205", 2.25),
        ((700.2, -357.4), 90.0, "Z350", 2.35),
        ((752.5, -343.4), 270.0, "Z205", 2.25),
        ((764.2, -255.0), 90.0, "Z274-30", 2.25),
    ]
    for (sx, sz), yw, cd, ht in sign_specs:
        scene.add_stvo_sign((sx, sz), yaw=yw, code=cd, height=ht)
        TELEM["signs"].append({"pos": [sx, sz], "code": cd})

    # ==========================================================================
    # SECTION 6: NATIVE TREE REGISTRATIONS (prefix mz11_12_15_tree_*, 0 baked trees)
    # ==========================================================================
    tree_specs = [
        ("01", (149.5, -263.0), "linden", 0.82, 35.0),
        ("02", (149.5, -248.0), "birch", 0.76, 120.0),
        ("03", (149.0, -301.5), "oak", 0.84, 210.0),
        ("04", (342.0, -227.2), "linden", 0.82, 60.0),
        ("05", (383.0, -233.0), "birch", 0.78, 170.0),
        ("06", (348.4, -227.8), "linden", 0.80, 250.0),
        ("07", (267.5, -280.5), "oak", 0.84, 300.0),
        ("08", (267.5, -274.0), "linden", 0.78, 10.0),
        ("09", (764.2, -270.0), "linden", 0.82, 80.0),
        ("10", (764.2, -241.0), "birch", 0.76, 155.0),
        ("11", (764.2, -371.5), "linden", 0.80, 230.0),
        ("12", (764.2, -392.0), "oak", 0.84, 310.0),
        ("13", (762.0, -408.0), "birch", 0.76, 45.0),
        ("14", (586.0, -309.2), "linden", 0.80, 130.0),
    ]
    for idx_s, pt, sp, sc, yw in tree_specs:
        if scene.is_asphalt(pt[0], pt[1]):
            print(f"  [skip tree {idx_s}] on asphalt")
            continue
        scene.register_tree(f"mz11_12_15_tree_{idx_s}_{sp}", pt[0], pt[1], species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz11_12_15_telemetry"] = TELEM
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-11 / MZ-12 / MZ-15 FEA POLISH -- BUILD REPORT")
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
    print(f"  Lamps / Dedup     : {rep['lamp_count']} placed | min_sep={rep['min_lamp_sep_m']} m (>= 10.0 m)")
    print(f"  Masks             : {len(rep['masks'])} | Intra Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Native Trees      : {len(rep['tree_instances'])}")
    print(f"  Tactile Pads      : {len(TELEM['tactile_items'])} | Gullies: {len(TELEM['gullys'])} | Hedges: {len(TELEM['hedges'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
