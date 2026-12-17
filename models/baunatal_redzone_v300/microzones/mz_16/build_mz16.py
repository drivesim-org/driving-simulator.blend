#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz16.py -- High-precision 1:1 Microzone MZ-16
(Altenritter Str. North Courtyards & Residential Corridor,
wx in [645, 900], wz in [-805, -640], center 51.259122, 9.412416, 508 m public road).

Models MZ-16 from exact FSB tile 401_398 kerb/asphalt geometry and mz16_layout.json:
  - Wave-free granite curbs + muted warm-grey concrete paver sidewalks
    (redzone_curb_smooth.py, strictly fsb_kerb + 0.03 m, |d2y/ds2| <= 0.015 1/m)
  - 16 Hessian multi-family/single-family houses + 4 private garages on strictly
    free, non-overlapping, in-RedZoneMask ground (THA7WindowAtlasDE windows,
    thin steel-railing balconies, recessed entry portals, ribbed GarageDoorSteelDE,
    gable/hip clay & slate roofs, rainwater downspouts, chimneys)
  - Connected entry walkways, sandstone retaining walls with granite coping,
    grounded timber garden fences, dense continuous alpha-MASK hedges
  - Road-verge German streetlamps (min sep >= 14 m) and StVO signs
  - Native tree_instances with prefix mz16_tree_* (strictly 0 baked 3D trees,
    0 parked cars), strictly <= 2.50 MiB, baseline SOF0 JPEG/PNG only,
    0 SOF2, 0 WebP, 0 Draco, 0 Cyrillic.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_16/build_mz16.py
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

import redzone_common as rc
import redzone_curb_smooth as rcs
from mapkit import MapScene
from mapkit.terrain_math import (
    sample_ground_y,
    sample_road_or_ground_y_safe,
    footprint_min_ground_y,
    is_asphalt,
)
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box, _ensure_ccw_xz, _emit_face_entry_portal
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap, snap_polyline_to_asphalt_edge

TILES = [(401, 398)]
ANCHOR_XZ = (777.5, -721.7)
RADIUS = 165.0
BBOX = (645.0, 900.0, -805.0, -640.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz16_altenritter_north_detail.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz16_manifest.json")
LAYOUT_JSON = os.path.join(BASE_DIR, "mz16_layout.json")
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz16"

MZ16_TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "hedges": [],
    "fences": [],
    "walls": [],
    "walkways": [],
    "signs": [],
    "lamps": [],
}


def _curv_uniform(y_arr, sig_arr, step=0.25):
    nu = np.linspace(float(sig_arr[0]), float(sig_arr[-1]),
                     max(4, int((float(sig_arr[-1] - sig_arr[0])) / step) + 1))
    ny = np.interp(nu, sig_arr, y_arr)
    d1n = np.diff(ny) / np.maximum(np.diff(nu), 1e-4)
    if len(d1n) >= 2:
        d2n = 2.0 * np.diff(d1n) / (np.diff(nu)[1:] + np.diff(nu)[:-1])
        return float(np.max(np.abs(d2n)))
    return 0.0


def add_smooth_curb_and_footpath(
    scene, pts_xz, side=+1, foot_w=1.45, curb_w=0.18, curb_h=0.13,
    paver="concrete_block_de", style="BordsteinGranitDE", kerb_clear=0.036, name="curb",
):
    """Build wave-free real 3D beveled Hochbordstein granite kerb + warm-grey paver
    footpath along pts_xz (MAP-01, MAP-07).
    - BordsteinGranitDE PBR with metric (s_along, z_up) UVs: 1.0 m joints clean.
    - y_top strictly +0.036..+0.046 m above raw FSB sidewalk (zero Z-fighting);
      bounded profile with curvature <= 0.015 1/m and step <= 0.04 m.
    - Buried road-side & outer skirts (-0.26 m) eliminate levitation/gaps.
    """
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        raise ValueError(f"Curb {name} requires >= 2 points")
    p0 = np.asarray(pts, dtype=np.float64)
    seg0 = np.diff(p0, axis=0)
    sl0 = np.hypot(seg0[:, 0], seg0[:, 1])
    s0 = np.concatenate([[0.0], np.cumsum(sl0)])
    span0 = float(s0[-1])
    if span0 > 1e-3:
        nd = max(2, int(math.ceil(span0 / 1.0)) + 1)
        sd = np.linspace(0.0, span0, nd)
        p_xz = np.column_stack([np.interp(sd, s0, p0[:, 0]), np.interp(sd, s0, p0[:, 1])])
    else:
        p_xz = p0.copy()
    n = len(p_xz)
    # Snap dense stations directly onto the live GM_ASPHALT kerb boundary
    # (18 mm outside the exact mat==0 polygon edge) so our single granite
    # Hochbordstein fully encapsulates the native FSB kerb line with zero
    # parallel second curb and road_hits == 0.
    snapped, _ = snap_polyline_to_asphalt_edge(
        scene.fsb, [(float(x), float(z)) for x, z in p_xz],
        side=float(side), target_gap=0.008, search_max=2.2, smooth_sigma_m=2.2,
    )
    p_xz = np.asarray(snapped, dtype=np.float64)
    n = len(p_xz)
    seg = np.diff(p_xz, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0]); tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))
    sgn = 1.0 if float(side) >= 0.0 else -1.0

    # Max FSB ground height across the full curb + footpath cross-section band
    raw_fsb = np.zeros(n)
    road_near = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        wy_here = float(scene.fsb.hgt_at(float(wx), float(wz)))
        vals = []
        for d in (0.0, 0.05, 0.12, 0.30, 0.65, 1.0, float(foot_w), float(foot_w) + 0.20):
            for stv in (-0.15, 0.0, 0.15):
                px = float(wx) + nx * sgn * d + tx * stv
                pz = float(wz) + nz * sgn * d + tz * stv
                yy = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
                if yy > wy_here + 75.0:
                    yy = wy_here
                vals.append(yy)
        raw_fsb[i] = max(vals)
        try:
            # sample true road surface just inside the carriageway (12 cm on asphalt)
            rx = float(wx) - nx * sgn * 0.12
            rz = float(wz) - nz * sgn * 0.12
            road_near[i] = float(scene.fsb.surface_y(rx, rz, mode="road"))
        except Exception:
            road_near[i] = raw_fsb[i]

    # Median-of-5 despike, smooth road/ground profile, curvature clamp, then rigid
    # upward shift so every station is strictly >= raw_fsb + kerb_clear (zero Z-fighting)
    # while keeping curvature <= 0.0125 1/m (never wavy, never oscillating).
    raw_med = raw_fsb.copy()
    if n >= 5:
        for i in range(2, n - 2):
            raw_med[i] = float(np.median(raw_fsb[i - 2 : i + 3]))
    y_prof = rcs._gaussian_smooth_arc(s, raw_med, 2.0)
    y_prof = rcs._savitzky_golay_5(s, y_prof, passes=2)
    y_prof = rcs._clamp_curvature(s, y_prof, max_curv=0.0125, max_iters=800)
    need = raw_fsb + float(kerb_clear)
    shift = float(np.max(need - y_prof))
    if shift > 0.0:
        y_prof = y_prof + shift + 0.0015
    y_top = np.maximum(y_prof, need)
    y_lo = raw_fsb + float(kerb_clear)
    y_hi = y_top.copy()
    y_top = np.clip(y_top, y_lo, y_hi)

    d1 = np.diff(y_top) / np.maximum(np.diff(s), 1e-4)
    if len(d1) >= 2:
        max_curv_fine = float(np.max(np.abs(2.0 * np.diff(d1) / (np.diff(s)[1:] + np.diff(s)[:-1]))))
    else:
        max_curv_fine = 0.0
    nbin = max(2, int(math.ceil(float(s[-1]) / 1.0)))
    bu = np.linspace(0.0, float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))

    scene.curb_profiles.append({
        "kind": "curb_sidewalk",
        "max_curv": max_curv_fine,
        "max_curv_allowed": 0.015,
        "pts_xz": p_xz,
        "y_road": np.minimum(road_near, y_top - 0.08),
        "y_top": y_top,
    })
    MZ16_TELEMETRY["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
    })
    assert max_curv_fine <= 0.015 and max_curv_1m <= 0.015, f"Wavy curb {name}: curv={max_curv_fine}/{max_curv_1m}"
    assert max_step_1m <= 0.12, f"Wavy curb {name}: step={max_step_1m}"
    assert min_gap >= 0.035, f"Curb {name} below fsb_sidewalk+0.035: {min_gap}"

    bev = min(0.03, float(curb_w) * 0.25)
    n_side = [(normals[i][0] * sgn, normals[i][1] * sgn) for i in range(n)]
    n_road = [(-normals[i][0] * sgn, -normals[i][1] * sgn) for i in range(n)]
    in_bot = [(float(p_xz[i, 0]), min(float(road_near[i]), float(y_top[i]) - float(curb_h)) - 0.26,
               float(p_xz[i, 1])) for i in range(n)]
    in_top = [(float(p_xz[i, 0]), float(y_top[i]) - bev, float(p_xz[i, 1])) for i in range(n)]
    bev_top = [(float(p_xz[i, 0]) + n_side[i][0] * bev, float(y_top[i]),
                float(p_xz[i, 1]) + n_side[i][1] * bev) for i in range(n)]
    curb_out = [(float(p_xz[i, 0]) + n_side[i][0] * curb_w, float(y_top[i]),
                 float(p_xz[i, 1]) + n_side[i][1] * curb_w) for i in range(n)]
    sw_out = [(float(p_xz[i, 0]) + n_side[i][0] * foot_w, float(y_top[i]) + 0.008,
               float(p_xz[i, 1]) + n_side[i][1] * foot_w) for i in range(n)]
    sw_bot = [(sw_out[i][0], min(float(road_near[i]), float(y_top[i]) - float(curb_h)) - 0.26, sw_out[i][2])
              for i in range(n)]

    _emit_oriented_curb_strip(scene, in_bot, in_top, "BordsteinGranitDE", n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, in_top, bev_top, "BordsteinGranitDE", n_road, uv_s=1.0, v_from_z=True)
    _emit_oriented_curb_strip(scene, bev_top, curb_out, "BordsteinGranitDE", n_road, uv_s=1.0, v_from_z=False)
    _emit_oriented_curb_strip(scene, curb_out, sw_out, paver, n_side, uv_s=float(scene.mesh.uv_meters), v_from_z=False)
    _emit_oriented_curb_strip(scene, sw_bot, sw_out, paver, n_side, uv_s=float(scene.mesh.uv_meters), v_from_z=True)

    _add_vertical_cap(scene, curb_out[0], sw_out[0], in_bot[0], sw_bot[0],
                      (-(p_xz[1, 0] - p_xz[0, 0]), -(p_xz[1, 1] - p_xz[0, 1])), "BordsteinGranitDE")
    _add_vertical_cap(scene, curb_out[-1], sw_out[-1], in_bot[-1], sw_bot[-1],
                      (p_xz[-1, 0] - p_xz[-2, 0], p_xz[-1, 1] - p_xz[-2, 1]), "BordsteinGranitDE")
    return {"pts_xz": p_xz, "s": s, "y_top": y_top, "curb_h": float(curb_h)}


def compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~14 quads = 28 tris)."""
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
                        uvs=[(0, 0), (width / scene.mesh.uv_meters, 0),
                             (width / scene.mesh.uv_meters, 0.12), (0, 0.12)], smooth=False)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.04, y0 + 0.015, 0.05, frame_mat)

    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.25, 0.5, 0.75):
            um = u0 + width * frac
            _emit_face_quad(scene, frame, um - 0.02, um + 0.02, y0, y0 + 0.88, 0.04, "GalvSteelDE")


def compact_emit_stairwell_bay(self, fr, cfg):
    """Compact stairwell glass bay (~24 quads)."""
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
    _emit_face_quad(sc, fr, u0 - 0.02, u1 + 0.02, top_y, top_y + 0.06, 0.06, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """
    Thin German balcony slab (0.16 m) with slender vertical anthracite/white metal
    picket railings (no clunky concrete tubs) + recessed French balcony door.
    """
    sc = self.scene
    fmat = cfg["frame_mat"]
    door_w = min(0.92, ww * 0.58)
    compact_window_recessed(sc, fr, uc, dy0, door_w, dh, recess=0.10, style="casement_de",
                            frame_mat=fmat, wall_mat=self.wall_mat)
    flank_w = (ww - door_w) * 0.5 - 0.06
    if flank_w > 0.16:
        compact_window_recessed(sc, fr, uc - door_w * 0.5 - 0.06 - flank_w * 0.5, dy0, flank_w, dh,
                                recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)
        compact_window_recessed(sc, fr, uc + door_w * 0.5 + 0.06 + flank_w * 0.5, dy0, flank_w, dh,
                                recess=0.10, style="casement_de", frame_mat=fmat, wall_mat=self.wall_mat)

    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "plinth_dark_de"
    rail_mat = "DarkMetalFrameDE" if "steel" in cfg["style"] or "anthracite" in cfg["style"] else "GalvSteelDE"

    # Thin 0.16 m slab (top, bottom, front fascia, 2 side edges)
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 0.9), (0, 0.9)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)

    # Slender vertical metal picket railing
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    # Top handrail + lower rail
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.035, y_rt, depth, rail_mat)
    _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt, depth - 0.035, depth, rail_mat, facing_y_sign=+1.0)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.10, y_rb + 0.13, depth, rail_mat)
    # End posts
    for u_post in (slab_u0 + 0.015, slab_u1 - 0.015):
        _emit_face_quad(sc, fr, u_post - 0.02, u_post + 0.02, y_rb, y_rt, depth, rail_mat)
    _emit_depth_quad(sc, fr, slab_u0 + 0.015, y_rb, y_rt, 0.0, depth, rail_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1 - 0.015, y_rb, y_rt, 0.0, depth, rail_mat, facing_u_sign=-1.0)
    # Picket balusters every 0.22 m
    nb = max(6, int((slab_u1 - slab_u0) / 0.22))
    for k in range(1, nb):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_quad(sc, fr, ub - 0.011, ub + 0.011, y_rb, y_rt, depth, rail_mat)

    # Lush window-box planter strips on top of rail
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.76
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        nc = max(3, int(plen / 0.60)) if cfg["flowers"] == "lush" else max(2, int(plen / 0.85))
        for k in range(nc):
            uf = p0 + 0.12 + (plen - 0.24) * k / max(1, nc - 1)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.14, depth - 0.14))
            yaw_c = k * 0.7
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.24, 0.22, mat_name="BotanicalLeafMaskDE")


def _emit_depth_quad(scene, fr, u_a, y_a, y_b, d_outer, d_inner, mat_name, facing_u_sign=1.0):
    pa = scene.to_local(*_face_pt(fr, u_a, y_a, d_outer))
    pb = scene.to_local(*_face_pt(fr, u_a, y_b, d_outer))
    pc = scene.to_local(*_face_pt(fr, u_a, y_b, d_inner))
    pd = scene.to_local(*_face_pt(fr, u_a, y_a, d_inner))
    e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
    e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]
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


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    """Eave gutter strip + rainwater downspout pipe down to buried plinth."""
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)
        # Downspout at 0.16 and 0.84 along face (buried into plinth/gmin)
        for frac in (0.14, 0.84):
            u = L * frac
            _emit_face_quad(scene, fr, u - 0.045, u + 0.045, bld.plinth_top_y - 0.35, y_g - 0.02, over - 0.12, mat)
            _emit_depth_quad(scene, fr, u - 0.045, bld.plinth_top_y - 0.35, y_g - 0.02, 0.0, over - 0.12, mat, facing_u_sign=+1.0)
            _emit_depth_quad(scene, fr, u + 0.045, bld.plinth_top_y - 0.35, y_g - 0.02, 0.0, over - 0.12, mat, facing_u_sign=-1.0)


def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    """Tiled-roof ridge chimney with sandstone cap & twin clay flue pots."""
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
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a, d, c, b)], "granite_de",
                            uvs=[(0, 0), (0, 0.2), (1, 0.2), (1, 0)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=10, cap_top=True)
    MZ16_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True):
    """Proud visible 3D German Haustuer portal (MAP-03): granite surround +0.11 m,
    dark door panel +0.042 m proud, raised panels, aluminum kickplate, stainless
    pull handle, frosted glass sidelight, grounded steps and Vordach canopy."""
    _emit_face_entry_portal(
        scene, bld, face, center_u=center_u, width=width, height=height,
        frame_mat=frame_mat, door_mat=door_mat, with_canopy=with_canopy,
        portal_mat="granite_de",
    )
    MZ16_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "entry_portal", "face": face, "u": round(float(center_u), 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) proud in concrete surround."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    dw = 0.030
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, 0.0, 0.085, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, 0.0, 0.095, "concrete_conc")
    gy_low = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.45
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, gy_low, y1 - 0.02, dw, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, dw, dw + 0.022, "GalvSteelDE")
    MZ16_TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def add_compact_hedge(scene, pts_xz, height=1.15, width=0.82, seed=42, spacing=0.95):
    """Dense continuous organic alpha-MASK botanical hedge with buried core (0 sawtooth gaps, 0 levitation)."""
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
    core_w = width * 0.56
    core_mat = "BotanicalLeafDarkDE"
    core_rows = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        hl = 0.5 * core_w
        yb = gy - 0.18
        yt = gy + height * 0.78
        la = scene.to_local(wx + nx * hl, yb, wz + nz * hl)
        lb = scene.to_local(wx - nx * hl, yb, wz - nz * hl)
        lc = scene.to_local(wx - nx * hl * 0.80, yt, wz - nz * hl * 0.80)
        ld = scene.to_local(wx + nx * hl * 0.80, yt, wz + nz * hl * 0.80)
        core_rows.append((la, lb, lc, ld))
    for i in range(n_s - 1):
        a0, b0, c0, d0 = core_rows[i]
        a1, b1, c1, d1 = core_rows[i + 1]
        for pa0, pb0, pa1, pb1 in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pa0, pa1, pb1, pb0)],
                                core_mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)

    card_sz = 0.66
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        gfloor = max(float(scene.fsb.surface_y(wx, wz, mode="max_ground")),
                     max(float(scene.fsb.surface_y(wx + ox, wz + oz, mode="max_ground"))
                         for ox, oz in ((0.35, 0.35), (-0.35, 0.35), (0.35, -0.35), (-0.35, -0.35))))
        base_y = min(gy, gfloor) - 0.55
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * 0.90 + rng.uniform(-0.04, 0.05))
            px = wx + nx * lat + ux * rng.uniform(-0.08, 0.08)
            pz = wz + nz * lat + uz * rng.uniform(-0.08, 0.08)
            yaw_c = math.atan2(uz, ux) + side * 0.35 + rng.uniform(-0.35, 0.35)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            top_y = gy + height * rng.uniform(0.84, 1.00)
            center_y = 0.5 * (top_y + base_y)
            half_v = 0.5 * (top_y - base_y)
            mat_c = "BotanicalLeafMaskDE" if ((idx + int(side)) % 2 == 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(scene.to_local(px, center_y, pz), (cy, sy, 0.0), (0.0, 0.0, 1.0),
                                   card_sz * 0.62, half_v, mat_name=mat_c)
        px = wx + nx * rng.uniform(-0.08, 0.08)
        pz = wz + nz * rng.uniform(-0.08, 0.08)
        yaw_c = rng.uniform(0.0, math.tau)
        cy, sy = math.cos(yaw_c), math.sin(yaw_c)
        top_y2 = gy + height * rng.uniform(0.92, 1.06)
        center_y2 = 0.5 * (top_y2 + base_y)
        half_v2 = 0.5 * (top_y2 - base_y)
        scene.add_foliage_card(scene.to_local(px, center_y2, pz), (cy, sy, 0.0), (0.0, 0.0, 1.0),
                               card_sz * 0.58, half_v2, mat_name="BotanicalLeafMaskDE")
    for idx, sgn in ((0, -1.0), (n_s - 1, 1.0)):
        wx, wz, gy = samples[idx]
        i0 = max(0, idx - 1); i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]; dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        gfloor = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
        base_y = min(gy, gfloor) - 0.55
        for ih in (0.45, 0.85):
            ex = wx + ux * sgn * 0.10
            ez = wz + uz * sgn * 0.10
            top_y = gy + height * ih + 0.12
            yaw_c = math.atan2(-uz * sgn, ux * sgn) + rng.uniform(-0.35, 0.35)
            cy, sy = math.cos(yaw_c), math.sin(yaw_c)
            center_y = 0.5 * (top_y + base_y)
            half_v = 0.5 * (top_y - base_y)
            scene.add_foliage_card(scene.to_local(ex, center_y, ez), (cy, sy, 0.0), (0.0, 0.0, 1.0),
                                   card_sz * 0.55, half_v, mat_name="BotanicalLeafMaskDE")


def add_retaining_wall(scene, pts_xz, thickness=0.42, top_offset=0.26, min_height=0.85,
                       mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall", rz_mask=None):
    """Grounded sandstone retaining wall with granite coping along free terrain slope."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.8:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        gmin = 1e9; gmax = -1e9
        for k in range(7):
            t = k / 6.0
            px = x0 + (x1 - x0) * t
            pz = z0 + (z1 - z0) * t
            for s in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * s, pz + nz * s)
                gmin = min(gmin, g); gmax = max(gmax, g)
        y_base = gmin - 0.35
        y_top = max(gmax + top_offset, gmin + min_height)
        wall_h = y_top - y_base
        yaw_deg = math.degrees(math.atan2(dx, dz))
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        corners = [
            (x0 + nx * hw, z0 + nz * hw), (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw), (x0 - nx * hw, z0 - nz * hw),
        ]
        pts_check = corners + [(mid_x, mid_z)]
        bad = any(is_asphalt(scene.fsb, cx, cz) for cx, cz in pts_check)
        if not bad and rz_mask is not None:
            bad = any((not rz_mask.contains(cx, cz)) or not (BBOX[0]+0.6 <= cx <= BBOX[1]-0.6 and BBOX[2]+0.6 <= cz <= BBOX[3]-0.6) for cx, cz in pts_check)
        if bad:
            print(f"  [mz16] SKIP retaining wall {name}_{i} (not strictly free)")
            continue
        b_pts = [(cx, y_base, cz) for cx, cz in corners]
        t_pts = [(cx, y_top, cz) for cx, cz in corners]
        lb = [scene.to_local(*p) for p in b_pts]
        lt = [scene.to_local(*p) for p in t_pts]

        def emit_side(a0, b0, a1, b1, out2):
            e1 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
            e2 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
            pl = (a0, b0, b1, a1) if (fnx * out2[0] + fny * out2[1] >= 0.0) else (a0, a1, b1, b0)
            u_len = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
            v_len = max(0.2, wall_h / scene.mesh.uv_meters)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                                uvs=[(0, 0), (u_len, 0), (u_len, v_len), (0, v_len)], smooth=False)

        lnx, lny = nx, -nz
        emit_side(lb[0], lb[1], lt[0], lt[1], (lnx, lny))
        emit_side(lb[3], lb[2], lt[3], lt[2], (-lnx, -lny))
        emit_side(lb[0], lb[3], lt[0], lt[3], (-dx, dz))
        emit_side(lb[1], lb[2], lt[1], lt[2], (dx, -dz))
        top_quad = [lt[0], lt[1], lt[2], lt[3]]
        e1 = (lt[1][0] - lt[0][0], lt[1][1] - lt[0][1], 0.0)
        e2 = (lt[3][0] - lt[0][0], lt[3][1] - lt[0][1], 0.0)
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            top_quad = [lt[0], lt[3], lt[2], lt[1]]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (L / scene.mesh.uv_meters, 0), (L / scene.mesh.uv_meters, thickness / scene.mesh.uv_meters), (0, thickness / scene.mesh.uv_meters)], smooth=False)
        MZ16_TELEMETRY["walls"].append({"name": name, "seg": i, "pos": [round(mid_x, 1), round(mid_z, 1)], "h": round(wall_h, 2)})


def add_entry_walkway(scene, bld, face, door_u, length=12.0, width=1.15, mat="concrete_block_de", name="walkway"):
    """Grounded paver entry walkway connecting front steps to garden/sidewalk (buried -0.25m skirt).
    Validates all stations strictly free of asphalt, existing masks, and outside bbox/mask;
    truncates cleanly at the last free station to guarantee zero road/mask intrusion."""
    fr = bld._resolve_face(face)
    rz_mask = rc.RedZoneMask()
    lm = json.load(open(rc.LANDMARKS_JSON, "r", encoding="utf-8"))
    ov_masks = []
    for b in lm.get("buildings", []):
        for mm in ([b["mask"]] if b.get("mask") else []) + b.get("masks", []):
            if mm["maxX"] > BBOX[0] and mm["minX"] < BBOX[1] and mm["maxZ"] > BBOX[2] and mm["minZ"] < BBOX[3]:
                ov_masks.append((float(mm["minX"]), float(mm["maxX"]), float(mm["minZ"]), float(mm["maxZ"])))
    u0, u1 = door_u - 0.5 * width, door_u + 0.5 * width

    def pt_free(wx, wz):
        if not (BBOX[0] + 0.5 <= wx <= BBOX[1] - 0.5 and BBOX[2] + 0.5 <= wz <= BBOX[3] - 0.5):
            return False
        if not rz_mask.contains(wx, wz):
            return False
        for x0, x1, z0, z1 in ov_masks:
            if x0 - 0.1 <= wx <= x1 + 0.1 and z0 - 0.1 <= wz <= z1 + 0.1:
                return False
        if is_asphalt(scene.fsb, wx, wz):
            return False
        # Stop cleanly before the granite curb + paver sidewalk band (1.65 m from curb line)
        for cp in scene.curb_profiles:
            cpts = cp.get("pts_xz")
            if cpts is None or len(cpts) < 2:
                continue
            for j in range(len(cpts) - 1):
                ax, az = float(cpts[j][0]), float(cpts[j][1])
                bx, bz = float(cpts[j + 1][0]), float(cpts[j + 1][1])
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz
                t = 0.0 if l2 < 1e-9 else max(0.0, min(1.0, ((wx - ax) * dx + (wz - az) * dz) / l2))
                qx, qz = ax + t * dx, az + t * dz
                if math.hypot(wx - qx, wz - qz) < 1.67:
                    return False
        return True

    # Determine longest safe length <= requested length (min 1.2m, step 0.10m)
    safe_len = 0.0
    for d in np.arange(1.1, length + 1e-6, 0.10):
        pa = _face_pt(fr, u0, bld.ground_y_min, float(d))
        pb = _face_pt(fr, u1, bld.ground_y_min, float(d))
        if pt_free(pa[0], pa[2]) and pt_free(pb[0], pb[2]):
            safe_len = float(d)
        else:
            break
    if safe_len < 1.1:
        return
    length = safe_len
    n_seg = max(2, int(math.ceil((length - 0.5) / 0.85)))
    cols_top = []
    for k in range(n_seg + 1):
        d = 0.45 + (length - 0.45) * k / n_seg
        pa = _face_pt(fr, u0, bld.ground_y_min, d)
        pb = _face_pt(fr, u1, bld.ground_y_min, d)
        ga = sample_ground_y(scene.fsb, pa[0], pa[2])
        gb = sample_ground_y(scene.fsb, pb[0], pb[2])
        yt = max(ga, gb) + 0.036
        cols_top.append((scene.to_local(pa[0], yt, pa[2]), scene.to_local(pb[0], yt, pb[2]),
                         scene.to_local(pa[0], min(ga, gb) - 0.25, pa[2]),
                         scene.to_local(pb[0], min(ga, gb) - 0.25, pb[2])))
    for k in range(n_seg):
        a0, b0, ab0, bb0 = cols_top[k]
        a1, b1, ab1, bb1 = cols_top[k + 1]
        dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1]) / scene.mesh.uv_meters
        wu = math.hypot(b0[0] - a0[0], b0[1] - a0[1]) / scene.mesh.uv_meters
        hh = abs(a0[2] - ab0[2]) / scene.mesh.uv_meters
        e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        top_pl = (a0, a1, b1, b0) if nz >= 0 else (a0, b0, b1, a1)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_pl], mat,
                            uvs=[(0, 0), (dl, 0), (dl, wu), (0, wu)], smooth=False)
        for pa, pb, pab, pbb in ((a0, a1, ab0, ab1), (b0, b1, bb0, bb1)):
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pa, pb, pbb, pab)], mat,
                                uvs=[(0, 0), (dl, 0), (dl, hh), (0, hh)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (pa, pab, pbb, pb)], mat,
                                uvs=[(0, 0), (0, hh), (dl, hh), (dl, 0)], smooth=False)
    # End cap buried to -0.25m
    a1, b1, ab1, bb1 = cols_top[-1]
    hh = abs(a1[2] - ab1[2]) / scene.mesh.uv_meters
    wu = math.hypot(b1[0] - a1[0], b1[1] - a1[1]) / scene.mesh.uv_meters
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a1, b1, bb1, ab1)], mat,
                        uvs=[(0, 0), (wu, 0), (wu, hh), (0, hh)], smooth=False)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a1, ab1, bb1, b1)], mat,
                        uvs=[(0, 0), (0, hh), (wu, hh), (wu, 0)], smooth=False)
    MZ16_TELEMETRY["walkways"].append({"name": name, "building": bld.name, "face": face, "u": round(door_u, 2), "len": round(length, 2)})


def add_wooden_fence(scene, pts_xz, height=1.20, post_spacing=1.9, mat="TimberFenceDE", name="fence"):
    """Grounded Hessian timber garden fence with buried posts (-0.55m) and two horizontal rails."""
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        n_posts = max(2, int(math.ceil(L / post_spacing)) + 1)
        for k in range(n_posts):
            t = k / float(n_posts - 1)
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            if is_asphalt(scene.fsb, px, pz):
                return
            gy = sample_ground_y(scene.fsb, px, pz)
            y0 = gy - 0.55; y1 = gy + height + 0.06
            hw = 0.045
            c = [(px - hw, pz - hw), (px + hw, pz - hw), (px + hw, pz + hw), (px - hw, pz + hw)]
            y_rings = [y0]
            for yf in (0.28, 0.78):
                y_rings.append(float(gy + height * yf - 0.055))
                y_rings.append(float(gy + height * yf + 0.055))
            y_rings.append(y1)
            rings = [[scene.to_local(cx, yy, cz) for cx, cz in c] for yy in y_rings]
            for side in range(4):
                j = (side + 1) % 4
                mxp = 0.5 * (c[side][0] + c[j][0]) - px
                mzp = 0.5 * (c[side][1] + c[j][1]) - pz
                for ri in range(len(rings) - 1):
                    lb = rings[ri]; lt = rings[ri + 1]
                    e1 = (lb[j][0] - lb[side][0], lb[j][1] - lb[side][1], lb[j][2] - lb[side][2])
                    e2 = (lt[side][0] - lb[side][0], lt[side][1] - lb[side][1], lt[side][2] - lb[side][2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
                    pl = (lb[side], lb[j], lt[j], lt[side]) if (fnx * mxp + fny * (-mzp) >= 0.0) else (lb[side], lt[side], lt[j], lb[j])
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat,
                                        uvs=[(0, 0), (0.1, 0), (0.1, 0.8), (0, 0.8)], smooth=False)
            lt_top = rings[-1]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (lt_top[0], lt_top[1], lt_top[2], lt_top[3])], mat,
                                uvs=[(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], smooth=False)
        # Horizontal rails + slats
        for y_frac in (0.28, 0.78):
            g0 = sample_ground_y(scene.fsb, x0, z0); g1 = sample_ground_y(scene.fsb, x1, z1)
            ya0, ya1 = g0 + height * y_frac - 0.055, g0 + height * y_frac + 0.055
            yb0, yb1 = g1 + height * y_frac - 0.055, g1 + height * y_frac + 0.055
            thick = 0.03
            q00 = scene.to_local(x0 + nx * thick, ya0, z0 + nz * thick)
            q01 = scene.to_local(x1 + nx * thick, yb0, z1 + nz * thick)
            q02 = scene.to_local(x1 + nx * thick, yb1, z1 + nz * thick)
            q03 = scene.to_local(x0 + nx * thick, ya1, z0 + nz * thick)
            q10 = scene.to_local(x0 - nx * thick, ya0, z0 - nz * thick)
            q11 = scene.to_local(x1 - nx * thick, yb0, z1 - nz * thick)
            q12 = scene.to_local(x1 - nx * thick, yb1, z1 - nz * thick)
            q13 = scene.to_local(x0 - nx * thick, ya1, z0 - nz * thick)
            ul = L / scene.mesh.uv_meters
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (q00, q01, q02, q03)], mat,
                                uvs=[(0, 0), (ul, 0), (ul, 0.05), (0, 0.05)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (q10, q13, q12, q11)], mat,
                                uvs=[(0, 0), (0, 0.05), (ul, 0.05), (ul, 0)], smooth=False)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (q03, q02, q12, q13)], mat,
                                uvs=[(0, 0), (ul, 0), (ul, 0.05), (0, 0.05)], smooth=False)
        n_boards = max(2, int(L / 0.24))
        for kb in range(n_boards):
            tb = (kb + 0.5) / n_boards
            bx = x0 + (x1 - x0) * tb; bz = z0 + (z1 - z0) * tb
            gy = sample_ground_y(scene.fsb, bx, bz)
            bt = gy + height - 0.08; bb = gy - 0.12
            w = 0.075
            p0 = scene.to_local(bx - dx * w - nx * 0.014, bb, bz - dz * w - nz * 0.014)
            p1 = scene.to_local(bx + dx * w - nx * 0.014, bb, bz + dz * w - nz * 0.014)
            p2 = scene.to_local(bx + dx * w - nx * 0.014, bt, bz + dz * w - nz * 0.014)
            p3 = scene.to_local(bx - dx * w - nx * 0.014, bt, bz - dz * w - nz * 0.014)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], mat,
                                uvs=[(0, 0), (0.1, 0), (0.1, 0.5), (0, 0.5)], smooth=False)
            p4 = scene.to_local(bx - dx * w + nx * 0.014, bb, bz - dz * w + nz * 0.014)
            p5 = scene.to_local(bx + dx * w + nx * 0.014, bb, bz + dz * w + nz * 0.014)
            p6 = scene.to_local(bx + dx * w + nx * 0.014, bt, bz + dz * w + nz * 0.014)
            p7 = scene.to_local(bx - dx * w + nx * 0.014, bt, bz - dz * w + nz * 0.014)
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p4, p7, p6, p5)], mat,
                                uvs=[(0, 0), (0, 0.5), (0.1, 0.5), (0.1, 0)], smooth=False)
    MZ16_TELEMETRY["fences"].append({"name": name, "pts": pts_xz})


def _mat_at_pt(ts, x, z):
    cell = float(ts.cell_size)
    cx = int(math.floor(x / cell)); cz = int(math.floor(z / cell))
    for tid in ts.grid.get((cx, cz), ()):
        if ts._bary_tri_y(ts.tris[tid], x, z) is not None:
            return int(ts.tri_mats[tid])
    return -1


def build_scene():
    install_compact_architecture()
    layout = json.load(open(LAYOUT_JSON, "r", encoding="utf-8"))
    scene = MapScene(
        name="bz_mz16_altenritter_north_detail",
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    scene.mat_bank.register_solid_mat("TimberFenceDE", (0.23, 0.14, 0.08), roughness=0.86, metallic=0.0, spec=0.15)
    rz_mask = rc.RedZoneMask()
    print(f"  [mz16] anchor_y={scene.anchor_y:.3f}  tiles={TILES}")

    # ------------------------------------------------------------------
    # A) Wave-free granite curbs + muted warm-grey paver sidewalks
    # ------------------------------------------------------------------
    for cc in layout["curb_chains"]:
        pts = [tuple(p) for p in cc["pts_xz"]]
        # Pre-verify every coarse station lies strictly outside live GM_ASPHALT;
        # final exact snap to the mat==0 boundary happens inside
        # add_smooth_curb_and_footpath so the granite curb encapsulates the native kerb.
        clean_pts = []
        for i, (px, pz) in enumerate(pts):
            i0 = max(0, i - 1); i1 = min(len(pts) - 1, i + 1)
            tx = pts[i1][0] - pts[i0][0]; tz = pts[i1][1] - pts[i0][1]
            tl = math.hypot(tx, tz) or 1.0
            nx, nz = (-tz / tl) * float(cc["side"]), (tx / tl) * float(cc["side"])
            qx, qz = px, pz
            for _ in range(12):
                if not is_asphalt(scene.fsb, qx, qz):
                    break
                qx += nx * 0.05; qz += nz * 0.05
            clean_pts.append((qx, qz))
        add_smooth_curb_and_footpath(
            scene, clean_pts, side=cc["side"], foot_w=cc.get("foot_w", 1.45),
            curb_w=cc.get("curb_w", 0.18), curb_h=cc.get("curb_h", 0.13),
            paver="concrete_block_de", style="granite_de", kerb_clear=0.036, name=cc["name"],
        )

    # ------------------------------------------------------------------
    # B) 16 Hessian houses + 4 private garages on verified free plots
    # ------------------------------------------------------------------
    bld_handles = {}
    for bsp in layout["buildings"]:
        nm = bsp["name"]
        x0, x1, z0, z1 = bsp["x0"], bsp["x1"], bsp["z0"], bsp["z1"]
        fp = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        is_garage = (bsp["roof"] == "flat")
        plinth_h = 0.18 if is_garage else 0.72
        bld = scene.add_building(
            fp, floors=bsp["floors"], floor_h=bsp["floor_h"], roof=bsp["roof"],
            roof_mat=bsp["roof_mat"], wall_mat=bsp["wall_mat"], plinth_h=plinth_h,
            mask=True, collider=True, name=nm,
        )
        bld_handles[nm] = bld
        feat = bsp["features"]
        if is_garage:
            add_recessed_garage_door(scene, bld, bsp["front_face"], center_u=feat["door_u"], width=2.45, height=2.05)
            continue

        # Houses: recessed windows, slim-steel balconies, entry portal, gutter/downspouts, chimney
        ff = bsp["front_face"]
        other_faces = [fn for fn in ("S", "N", "E", "W") if fn != ff]
        bld.add_window_grid(ff, floors=[1], bays=feat["bays_up"], style="casement_de", recess=0.10)
        if feat["bays_gnd"] >= 2:
            bld.add_window_grid(ff, floors=[0], bays=feat["bays_gnd"], style="casement_de", recess=0.10)
        for fn in other_faces:
            bld.add_window_grid(fn, floors=[0, 1], bays=min(2, feat["side_bays"]), style="casement_de", recess=0.10)
        # Optional slim steel-railing balcony on front face (replaces window slot cleanly)
        if feat.get("balcony"):
            bay_idx = max(0, feat["bays_up"] // 2)
            bld.add_balcony_stack(ff, bay_indices=[bay_idx], floors=[1], depth=1.18,
                                  style="steel_railing", parapet_h=1.02, flowers="lush")
        add_recessed_entry_door(scene, bld, ff, center_u=feat["door_u"], with_canopy=True)
        add_compact_gutter(scene, bld, faces=tuple(feat.get("gutter", ("N", "S"))))
        if "chim" in feat and bsp["roof"] in ("gable", "hip"):
            add_chimney(scene, bld, feat["chim"][0], feat["chim"][1])
        # Connected entry walkway from front steps toward garden/street
        add_entry_walkway(scene, bld, ff, feat["door_u"], length=12.0, width=1.15,
                          mat="concrete_block_de", name=f"{nm}_walk")

    # ------------------------------------------------------------------
    # C) Sandstone retaining walls with granite coping along sloped plots
    # ------------------------------------------------------------------
    wall_specs = [
        ("rw_west_A_front", [(659.0, -713.2), (668.5, -713.2)]),
        ("rw_west_B_front", [(685.0, -708.8), (694.5, -708.8)]),
        ("rw_east_garden_front", [(865.5, -693.2), (875.5, -693.2)]),
        ("rw_east_south_front", [(870.5, -658.2), (881.0, -658.2)]),
        ("rw_east_corner_front", [(838.0, -667.2), (849.5, -667.2)]),
        ("rw_upper_villa_walk", [(819.0, -714.2), (824.0, -714.2)]),
    ]
    for wnm, wpts in wall_specs:
        add_retaining_wall(scene, wpts, thickness=0.42, top_offset=0.25, min_height=0.85,
                           mat="stone_wall_de", cap_mat="granite_de", name=wnm, rz_mask=rz_mask)

    # ------------------------------------------------------------------
    # D) Continuous organic alpha-MASK hedges (validated strictly free)
    # ------------------------------------------------------------------
    hedge_specs = [
        ("hedge_central_east", [(785.5, -695.5), (786.2, -686.5)], 1.15, 0.80, 501),
        ("hedge_central_west", [(756.2, -664.0), (755.8, -653.5)], 1.10, 0.78, 502),
        ("hedge_central_south", [(755.6, -643.0), (766.5, -642.6)], 1.10, 0.78, 503),
        ("hedge_east_south_north", [(868.5, -658.8), (879.5, -658.8)], 1.12, 0.78, 504),
        ("hedge_east_far_south", [(884.2, -658.8), (895.5, -658.8)], 1.08, 0.76, 505),
        ("hedge_upper_villa_e", [(826.5, -723.0), (826.5, -716.5)], 1.12, 0.78, 506),
        ("hedge_nord_west_e", [(681.5, -760.0), (681.5, -753.5)], 1.12, 0.78, 507),
        ("hedge_nord_mid_s", [(744.5, -751.8), (753.5, -751.8)], 1.10, 0.76, 508),
        ("hedge_ne_terrace_s", [(798.2, -739.2), (808.5, -739.2)], 1.10, 0.76, 509),
        ("hedge_west_D_north", [(696.5, -667.8), (708.2, -667.8)], 1.08, 0.76, 510),
        ("hedge_east_garden_s", [(852.2, -678.0), (852.2, -669.5)], 1.10, 0.76, 511),
    ]
    for hnm, hpts, hh, hw, hseed in hedge_specs:
        # Verify all stations strictly free of road/pavement/existing masks
        ok_h = True
        for i in range(len(hpts) - 1):
            x0, z0 = hpts[i]; x1, z1 = hpts[i + 1]
            nst = max(1, int(math.ceil(math.hypot(x1 - x0, z1 - z0) / 0.6)))
            for k in range(nst + 1):
                t = k / float(nst)
                wx, wz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
                if not (BBOX[0] + 0.6 <= wx <= BBOX[1] - 0.6 and BBOX[2] + 0.6 <= wz <= BBOX[3] - 0.6):
                    ok_h = False; break
                if not rz_mask.contains(wx, wz):
                    ok_h = False; break
                if _mat_at_pt(scene.fsb, wx, wz) in (0, 7, 8):
                    ok_h = False; break
            if not ok_h:
                break
        if ok_h:
            add_compact_hedge(scene, hpts, height=hh, width=hw, seed=hseed, spacing=0.95)
            MZ16_TELEMETRY["hedges"].append({"name": hnm, "pts": hpts})
        else:
            print(f"  [mz16] SKIP hedge {hnm} (not strictly free)")

    # ------------------------------------------------------------------
    # E) Grounded timber garden fences along free courtyards
    # ------------------------------------------------------------------
    fence_specs = [
        ("fence_central_west", [(756.0, -693.2), (756.0, -683.6)], 1.18),
        ("fence_central_east_gate", [(779.2, -698.5), (790.0, -697.5)], 1.22),
        ("fence_nord_terrace_e", [(681.0, -752.8), (681.0, -760.4)], 1.18),
        ("fence_east_garden_north", [(837.0, -679.0), (849.5, -679.0)], 1.18),
        ("fence_east_south_gate", [(882.4, -668.0), (882.4, -659.8)], 1.18),
    ]
    for fnm, fpts, fh in fence_specs:
        ok_f = True
        for x, z in fpts:
            if not rz_mask.contains(x, z) or _mat_at_pt(scene.fsb, x, z) in (0, 7, 8):
                ok_f = False
        if ok_f:
            add_wooden_fence(scene, fpts, height=fh, post_spacing=1.8, mat="TimberFenceDE", name=fnm)
        else:
            print(f"  [mz16] SKIP fence {fnm} (not strictly free)")

    # ------------------------------------------------------------------
    # F) Road-verge German StVO signs & streetlamps (road verges only!)
    # ------------------------------------------------------------------
    for sx, sz, syaw, scode in layout["signs"]:
        if not is_asphalt(scene.fsb, sx, sz):
            scene.add_stvo_sign((sx, sz), yaw=syaw, code=scode, height=2.30)
            MZ16_TELEMETRY["signs"].append({"pos": [sx, sz], "code": scode})

    import mapkit.props as _mprops
    _orig_gp = _mprops.ground_prop_safely

    def _gp_deep(ts, wx, wz, footprint_r=0.55, embed_m=0.28):
        return float(_orig_gp(ts, wx, wz, footprint_r=footprint_r, embed_m=embed_m)) - 0.25

    _mprops.ground_prop_safely = _gp_deep
    try:
        for lp in layout["lamps"]:
            if is_asphalt(scene.fsb, lp[0], lp[1]):
                continue
            scene.add_lamp_row([tuple(lp)], spacing=30.0, style="de_galv_led", min_dedup_m=11.0)
            MZ16_TELEMETRY["lamps"].append([lp[0], lp[1]])
    finally:
        _mprops.ground_prop_safely = _orig_gp

    # ------------------------------------------------------------------
    # G) Native Tree Instances (prefix mz16_tree_*, 0 baked 3D trees)
    # ------------------------------------------------------------------
    for te in layout["trees"]:
        wx, wz = float(te["x"]), float(te["z"])
        if is_asphalt(scene.fsb, wx, wz):
            continue
        tid = te["id"]
        assert tid.startswith("mz16_tree_"), f"Bad tree id prefix: {tid}"
        if tid == "mz16_tree_02_broadleaf":
            # Neighbouring north_courtyards concrete pad (y top up to 212.504)
            # covers this tree location; lift tree, granite Baumscheibe frame and
            # dark soil bed above that pad so the pit is clearly visible (MAP-07).
            scene.register_tree(tid, wx, wz, species=te["species"], scale=te["scale"],
                                yaw_deg=te["yawDeg"], y_offset=0.47)
            scene.add_tree_pit_baumscheibe(
                wx, wz, size=1.50, edge_w=0.12, frame_mat="BordsteinGranitDE",
                base_y=212.504, pad_lift=0.036, soil_lift=0.026, skirt_depth=0.45,
            )
        else:
            scene.register_tree(tid, wx, wz, species=te["species"], scale=te["scale"],
                                yaw_deg=te["yawDeg"], y_offset=te.get("yOffset", -0.06))
            # Proper recessed soil/mulch Baumscheibe with flush granite edge around urban tree
            scene.add_tree_pit_baumscheibe(wx, wz, size=1.50, edge_w=0.12, frame_mat="BordsteinGranitDE")

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(QA_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz16_telemetry"] = MZ16_TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-16 ALTENRITTER NORTH COURTYARDS & RESIDENTIAL CORRIDOR -- HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(MZ16_TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
