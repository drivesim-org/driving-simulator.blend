#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz42_48.py -- 1:1 German Neighborhood Detail Builder for South Perimeter Ring:
  MZ-42, MZ-43, MZ-44, MZ-47, MZ-48 (outer southern Z7 microzones).

Replaces unmasked native OSM street-front houses & residential blocks along
Beethovenstrasse, Mozartstrasse, Kirchbaunaer South, Wagnerstrasse, Haydnstrasse,
Duererstrasse, and Kollwitzstrasse with 12 detailed 1:1 German homes & apartment
blocks (varied warm plaster & metric brick PBR, pitched tiled roofs, gables, hips,
dormers, ridge chimneys, flush eave gutters & downspouts, recessed framed windows
with THA7WindowAtlasDE, stairwell glass bays with SpandrelPanelDE, thin 0.16m
balconies with picket railings & botanical planter cards, proud/ recessed German
entry portals with stone steps & Vordach canopies, GarageDoorSteelDE sectional
garage doors, connected flush paver walkways/driveways, clean anti-wave granite
curbs, timber garden fences, and dense organic alphaMode="MASK" leaf-card hedges).

Hard boundaries:
  - ZERO geometry and ZERO masks inside SACRED THA 5-7 box wx[720..880], wz[130..240].
  - All masks verified non-overlapping against live landmarks.json; masks=[] fallback
    disabled (12 explicit validated mask boxes, each strictly outside all other masks).
  - Strictly ASCII / English identifiers and output (zero Cyrillic).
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

from mapkit import MapScene
from mapkit.architecture import _face_pt, _emit_face_quad, _emit_face_box
from mapkit.terrain_math import (
    sample_ground_y, sample_road_or_ground_y_safe, is_asphalt,
    footprint_min_ground_y, ground_prop_safely,
)
import redzone_curb_smooth as rcs

TILES = [(401, 399), (401, 400), (402, 399), (402, 400)]
ANCHOR_XZ = (800.0, 260.0)
RADIUS = 420.0
OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, "bz_mz42_48_south_ring.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz42_48_manifest.json")

TELEMETRY = {
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "parking_aprons": [],
    "fences": [],
    "hedges": [],
}


# ==============================================================================
# Material setup (varied plaster / brick PBR tints + timber fence solid)
# ==============================================================================

def setup_materials(scene):
    mb = scene.mat_bank
    # Varied German neighborhood plaster & metric brick tints (all backed by Poly Haven PBR)
    mb._tex_specs["plaster_cream_warm_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.26, 1.19, 1.00),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 512,
    }
    mb._tex_specs["plaster_peach_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.24, 1.04, 0.88),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 512,
    }
    mb._tex_specs["plaster_ochre_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (1.16, 1.09, 0.82),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 512,
    }
    mb._tex_specs["plaster_sage_de"] = {
        "diff": "painted_plaster_wall_diff.jpg", "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg", "tint": (0.92, 1.03, 0.92),
        "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.55, "max_dim": 512,
    }
    mb._tex_specs["brick_red_warm_de"] = {
        "diff": "red_brick_03_diff.jpg", "nor": "red_brick_03_nor.jpg",
        "rough": "red_brick_03_rough.jpg", "tint": (1.00, 0.86, 0.78),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.80, "max_dim": 512,
    }
    mb._tex_specs["brick_sand_warm_de"] = {
        "diff": "brick_wall_001_diff.jpg", "nor": "brick_wall_001_nor.jpg",
        "rough": "brick_wall_001_rough.jpg", "tint": (1.03, 0.95, 0.84),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.78, "max_dim": 512,
    }
    # Custom timber fence solid material (warm weathered larch / spruce)
    mb.register_solid_mat("TimberFenceWarmDE", (0.31, 0.21, 0.12), 0.84, 0.0, 0.20)
    mb.register_solid_mat("TimberFenceDarkDE", (0.24, 0.16, 0.09), 0.86, 0.0, 0.18)


# ==============================================================================
# Compact architecture monkey-patches (reuse MZ-37 compact helpers for 2.50 MiB budget)
# ==============================================================================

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


def compact_window_recessed(scene, frame, u_center, y_bot, width, height,
                            recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
                            glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de"):
    """Compact recessed THA7 window: 1 glass quad, 3 reveals, slim frame, sill, center mullion."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.060
    fd1 = 0.026
    _emit_face_quad(scene, frame, u0 + 0.012, u1 - 0.012, y0 + 0.012, y1 - 0.012, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_face_quad(scene, frame, u0, u0 + fw, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y0, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    if style == "curtain_wall":
        nm = max(1, int(round((width - 2 * fw) / 1.8)))
        for k in range(1, nm + 1):
            um = u0 + fw + (width - 2 * fw) * k / (nm + 1)
            _emit_face_quad(scene, frame, um - 0.022, um + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        yt = y0 + height * 0.52
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, yt - 0.020, yt + 0.020, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.38, height * 0.22), -rec + 0.012, "SpandrelPanelDE")
    elif style == "ribbon":
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.020, ym + 0.020, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.022, u_center + 0.022, y0 + fw, y1 - fw, fd1, frame_mat)
        if height > 1.56:
            ytr = y0 + fw + (height - 2 * fw) * 0.76
            _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ytr - 0.018, ytr + 0.018, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 - 0.055, u1 + 0.055, y0 - 0.045, y0 + 0.025, 0.13, frame_mat)
    if railing:
        _emit_face_quad(scene, frame, u0 + 0.05, u1 - 0.05, y0 + 0.86, y0 + 0.92, 0.04, "GalvSteelDE")
        for frac in (0.33, 0.67):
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
        # Non-emissive SpandrelPanelDE band beneath stair landings
        _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.24, ly + min(0.62, self.floor_h * 0.30), -rec + 0.018, "SpandrelPanelDE")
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
    """Compact German balcony: recessed wide French door, 0.16m slab, slender metallic pickets."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    dw = max(0.90, ww - 0.16)
    compact_window_recessed(sc, fr, uc, dy0, dw, dh, recess=0.10, style="ribbon", frame_mat=fmat, wall_mat=self.wall_mat)
    _emit_face_quad(sc, fr, uc - 0.025, uc + 0.025, dy0 + 0.06, dy0 + dh - 0.06, 0.03, fmat)
    depth = float(cfg["depth"])
    slab_w = ww + 0.50
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.06
    slab_mat = "concrete_conc"
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - 0.16, floor_y, depth, slab_mat)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - 0.16, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.04, y_rt, depth, "GalvSteelDE")
    _emit_depth_quad(sc, fr, slab_u0, y_rb, y_rt, depth - 0.03, depth, "GalvSteelDE", facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, y_rb, y_rt, depth - 0.03, depth, "GalvSteelDE", facing_u_sign=-1.0)
    nb = max(4, int((slab_u1 - slab_u0) / 0.58))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        _emit_face_quad(sc, fr, ub - 0.014, ub + 0.014, y_rb, y_rt, depth, "GalvSteelDE")
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.60
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        for k in range(2):
            uf = p0 + 0.14 + (plen - 0.28) * k
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.14, depth - 0.14))
            yaw_c = k * 1.1
            sc.add_foliage_card(c_loc, (math.cos(yaw_c), math.sin(yaw_c), 0.15),
                                (-math.sin(yaw_c) * 0.6, math.cos(yaw_c) * 0.6, 0.95),
                                0.26, 0.24, mat_name="BotanicalLeafMaskDE")


def install_compact_architecture():
    import mapkit.architecture as mk_arch
    from mapkit.architecture import BuildingHandle
    mk_arch._emit_window_recessed = compact_window_recessed
    BuildingHandle._emit_stairwell_bay = compact_emit_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = compact_emit_balcony_door_and_slab


# ==============================================================================
# Architectural detail helpers (door, garage, gutter, chimney, dormer, fence)
# ==============================================================================

def add_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                   frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True):
    """Proud German Haustuer portal + granite surround + stone step + Vordach canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    dw = 0.042
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y0, y1 + 0.14, 0.0, 0.11, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.19, 0.0, 0.14, "granite_de")
    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    _emit_face_box(scene, fr, door_u0, door_u0 + 0.05, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.05, door_u1, y0 + 0.02, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y1 - 0.07, y1 - 0.02, dw, dw + 0.028, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.02, y0 + 0.07, dw, dw + 0.028, frame_mat)
    for fy0, fy1 in ((y0 + 0.18, y0 + 0.98), (y0 + 1.12, y1 - 0.18)):
        _emit_face_box(scene, fr, door_u0 + 0.12, door_u1 - 0.12, fy0, fy1, dw, dw + 0.032, frame_mat)
    # Stainless handle + kickplate
    _emit_face_box(scene, fr, door_u1 - 0.16, door_u1 - 0.09, y0 + 0.88, y0 + 1.18, dw + 0.020, dw + 0.08, "GalvSteelDE")
    _emit_face_box(scene, fr, door_u0 + 0.08, door_u1 - 0.08, y0 + 0.07, y0 + 0.22, dw + 0.006, dw + 0.022, "GalvSteelDE")
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, -0.05, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_depth_quad(scene, fr, side_u0, y0 + 0.02, y1 - 0.02, 0.0, -0.05, "granite_de", facing_u_sign=+1.0)
        _emit_depth_quad(scene, fr, side_u1, y0 + 0.02, y1 - 0.02, 0.0, -0.05, "granite_de", facing_u_sign=-1.0)
        _emit_hdepth_quad(scene, fr, side_u0, side_u1, y1 - 0.02, 0.0, -0.05, "granite_de", facing_y_sign=-1.0)
    # Threshold + grounded stone steps
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.05, y0 + 0.045, 0.0, 0.26, "granite_de")
    gy_base = float(getattr(bld, "ground_y_min", y0 - 0.5)) - 0.30
    for step_i, (dz0, dz1, dy) in enumerate(((0.04, 0.34, -0.14), (0.34, 0.64, -0.28))):
        if y0 + dy > gy_base + 0.02:
            _emit_face_box(scene, fr, u0 - 0.16 - 0.12 * step_i, u1 + 0.16 + 0.12 * step_i,
                           gy_base, y0 + dy, dz0, dz1, "granite_de")
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.20, y1 + 0.28, 0.0, 0.95, "roof_metal_de")
        for bu in (u0 - 0.18, u1 + 0.18):
            _emit_face_box(scene, fr, bu - 0.035, bu + 0.035, y1 - 0.12, y1 + 0.22, 0.05, 0.80, frame_mat)
    TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "entry_door", "face": face, "u": round(u_c, 2)})


def add_garage_door(scene, bld, face, center_u, width=2.45, height=2.12):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) with concrete reveal."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.05, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec + 0.01, -rec + 0.035, "GalvSteelDE")
    TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "garage_door", "face": face, "u": round(u_c, 2)})


def add_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    y_g = bld.eave_y - 0.16
    over = 0.39
    for fn in faces:
        fr = bld.faces.get(fn)
        if fr is None:
            continue
        L = fr["L"]
        _emit_face_quad(scene, fr, 0.08, L - 0.08, y_g - 0.085, y_g + 0.02, over, mat)
        _emit_hdepth_quad(scene, fr, 0.08, L - 0.08, y_g + 0.02, over - 0.11, over, mat, facing_y_sign=+1.0)


def add_chimney(scene, bld, cx, cz, width=0.62, depth=0.50, above_ridge=1.05, mat="brick_red_de"):
    y_eave = bld.eave_y
    y_ridge = y_eave + bld.roof_h
    y_bot = y_ridge - 0.65
    y_top = y_ridge + above_ridge
    hw, hd = 0.5 * width, 0.5 * depth
    bx0, bx1, bz0, bz1 = cx - hw, cx + hw, cz - hd, cz + hd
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
    ]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in cap_pts], "granite_de",
                        uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    for ox in (-0.14, 0.14):
        c_loc = scene.to_local(cx + ox, y_top + 0.08, cz)
        scene.mesh.add_cylinder_world(c_loc[0], c_loc[1], c_loc[2], c_loc[2] + 0.42, 0.095, "roof_clay_de", segs=6, cap_top=True)
    TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def add_roof_dormer(scene, bld, face, center_u, width=1.35, height=1.00, roof_mat="roof_slate_de",
                    wall_mat="plaster_cream_de", frame_mat="WhiteFrameDE"):
    """Clean compact German roof dormer (Dachgaube): front gable wall, side cheeks, pitched mini-roof, recessed window."""
    fr = bld._resolve_face(face)
    roof_h = float(bld.roof_h)
    if roof_h < 1.2:
        return
    n = bld.n_edges
    if n != 4:
        return
    idx = None
    for k in range(4):
        if bld.faces[str(k)] is fr:
            idx = k
            break
    if idx is None:
        return
    adj1 = float(bld.faces[str((idx + 1) % 4)]["L"])
    adj3 = float(bld.faces[str((idx + 3) % 4)]["L"])
    D = max(5.0, 0.5 * (adj1 + adj3))
    d_f = 0.44
    d_eave = 0.32
    y_eave = float(bld.eave_y) - 0.08

    def y_main_roof(d):
        t = (d_eave - d) / max(0.5 * D + d_eave, 1.0)
        t = max(-0.2, min(1.2, t))
        return y_eave + (roof_h + 0.08) * t

    y_base = float(y_main_roof(d_f)) - 0.04
    u0 = max(0.35, float(center_u) - 0.5 * float(width))
    u1 = min(float(fr["L"]) - 0.35, float(center_u) + 0.5 * float(width))
    if u1 - u0 < 0.7:
        return
    uc = 0.5 * (u0 + u1)
    y_top = y_base + float(height)
    # Front wall of dormer (proud of the main wall plane)
    _emit_face_quad(scene, fr, u0, u1, y_base, y_top, d_f, wall_mat)
    # Front gable pediment triangle
    pl = _face_pt(fr, u0, y_top, d_f)
    pr = _face_pt(fr, u1, y_top, d_f)
    ped = _face_pt(fr, uc, y_top + 0.30, d_f)
    l0, l1, l2 = scene.to_local(*pl), scene.to_local(*pr), scene.to_local(*ped)
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
    fnx = e1[1] * e2[2] - e1[2] * e2[1]
    fny = e1[2] * e2[0] - e1[0] * e2[2]
    ox, oy = fr["nx"], -fr["nz"]
    tri_pts = (l0, l1, l2) if (fnx * ox + fny * oy >= 0.0) else (l0, l2, l1)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in tri_pts], wall_mat,
                        uvs=[(0, 0), (1, 0), (0.5, 0.8)], smooth=False)
    # Depth of dormer body: bury the back edge into the rising main roof
    y_meet = y_top + 0.08
    t_meet = (y_meet - y_eave) / (roof_h + 0.08)
    d_meet = d_eave - t_meet * (d_eave + 0.5 * D)
    # clamp inside roof before ridge
    d_min = -0.48 * D
    d_back = max(d_min, min(d_f - 0.80, d_meet - 0.25))
    # Side cheek walls (vertical, bottom buried in roof)
    y_cheek_bot = y_base - 0.55
    for uu, sgn in ((u0, +1.0), (u1, -1.0)):
        a_b = _face_pt(fr, uu, y_cheek_bot, d_f)
        b_b = _face_pt(fr, uu, y_cheek_bot, d_back)
        b_t = _face_pt(fr, uu, y_top + 0.02, d_back)
        a_t = _face_pt(fr, uu, y_top + 0.02, d_f)
        la, lb, lc, ld = [scene.to_local(*p) for p in (a_b, b_b, b_t, a_t)]
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        ex = fr["ux"] * sgn
        ey = -fr["uz"] * sgn
        pts = (la, lb, lc, ld) if (fnx * ex + fny * ey >= 0.0) else (la, ld, lc, lb)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], wall_mat,
                            uvs=[(0, 0), (1.6, 0), (1.6, 1.2), (0, 1.2)], smooth=False)

    def add_roof_quad(p0, p1, p2, p3, mat):
        locs = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        pts = (locs[0], locs[1], locs[2], locs[3]) if nz >= 0.0 else (locs[0], locs[3], locs[2], locs[1])
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], mat,
                            uvs=[(0, 0), (0.9, 0), (0.9, 1.2), (0, 1.2)], smooth=False)

    r_f = _face_pt(fr, uc, y_top + 0.36, d_f - 0.10)
    r_b = _face_pt(fr, uc, y_top + 0.36, d_back)
    fl = _face_pt(fr, u0 - 0.10, y_top + 0.08, d_f - 0.10)
    frr = _face_pt(fr, u1 + 0.10, y_top + 0.08, d_f - 0.10)
    bl = _face_pt(fr, u0 - 0.10, y_top + 0.08, d_back)
    br = _face_pt(fr, u1 + 0.10, y_top + 0.08, d_back)
    add_roof_quad(fl, r_f, r_b, bl, roof_mat)
    add_roof_quad(r_f, frr, br, r_b, roof_mat)
    # Recessed dormer window (positioned on the proud front plane d_f)
    ww = max(0.55, min(0.95, (u1 - u0) - 0.36))
    wh = max(0.55, float(height) - 0.34)
    wx0, wx1 = uc - 0.5 * ww, uc + 0.5 * ww
    wy0, wy1 = y_base + 0.14, y_base + 0.14 + wh
    rec = 0.09
    _emit_face_quad(scene, fr, wx0 + 0.01, wx1 - 0.01, wy0 + 0.01, wy1 - 0.01, d_f - rec,
                    "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, fr, wx0, wy0, wy1, d_f, d_f - rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, fr, wx1, wy0, wy1, d_f, d_f - rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, fr, wx0, wx1, wy1, d_f, d_f - rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, fr, wx0, wx1, wy0, d_f, d_f - rec, "granite_de", facing_y_sign=+1.0)
    fw = 0.060
    fd = d_f + 0.024
    _emit_face_quad(scene, fr, wx0, wx0 + fw, wy0, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx1 - fw, wx1, wy0, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, wy1 - fw, wy1, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 + fw, wx1 - fw, wy0, wy0 + fw, fd, frame_mat)
    um = 0.5 * (wx0 + wx1)
    _emit_face_quad(scene, fr, um - 0.020, um + 0.020, wy0 + fw, wy1 - fw, fd, frame_mat)
    _emit_face_quad(scene, fr, wx0 - 0.055, wx1 + 0.055, wy0 - 0.045, wy0 + 0.022, d_f + 0.11, "granite_de")
    TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "dormer", "face": face, "u": round(uc, 2)})


# ==============================================================================
# Curb, paver apron & walkway helpers (anti-wave, asphalt-guarded)
# ==============================================================================

def _rendered_ground_y_near(fsb, wx, wz):
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] == 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def _exact_mat0_y_near(fsb, wx, wz):
    cell = float(getattr(fsb, "cell_size", 4.0))
    cx = int(math.floor(wx / cell))
    cz = int(math.floor(wz / cell))
    best = None
    grid = getattr(fsb, "grid", None)
    if grid is None:
        return None
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for tid in grid.get((cx + dx, cz + dz), ()):
                if fsb.tri_mats[tid] != 0:
                    continue
                y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
                if y is not None and (best is None or y > best):
                    best = float(y)
    return best


def add_smooth_curb_and_footpath(scene, pts_xz, side=+1, foot_w=1.50, curb_w=0.18, curb_h=0.13,
                                 paver="paver_warm_grey_de", style="granite_de", kerb_clear=0.030, name="curb"):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    arr = np.asarray(pts, dtype=np.float64)
    keep = [0]
    for i in range(1, len(arr)):
        if math.hypot(arr[i, 0] - arr[keep[-1], 0], arr[i, 1] - arr[keep[-1], 1]) > 0.05:
            keep.append(i)
    arr = arr[keep]
    seg0 = np.diff(arr, axis=0)
    sl0 = np.hypot(seg0[:, 0], seg0[:, 1])
    s0 = np.concatenate([[0.0], np.cumsum(sl0)])
    span0 = float(s0[-1])
    nd = max(2, int(math.ceil(span0 / 1.8)) + 1) if span0 > 1e-3 else 2
    sd = np.linspace(0.0, span0, nd)
    p_xz = np.column_stack([np.interp(sd, s0, arr[:, 0]), np.interp(sd, s0, arr[:, 1])])
    seg = np.diff(p_xz, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    span = float(s[-1])
    n = len(p_xz)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = float(p_xz[i1, 0] - p_xz[i0, 0]); tz = float(p_xz[i1, 1] - p_xz[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        tx /= tl; tz /= tl
        normals.append((-tz, tx, tx, tz))
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    for i in range(n):
        if is_asphalt(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1])):
            nx, nz, _, _ = normals[i]
            for step in (0.08, 0.16, 0.26, 0.40):
                qx = float(p_xz[i, 0]) + nx * sgn * step
                qz = float(p_xz[i, 1]) + nz * sgn * step
                if not is_asphalt(scene.fsb, qx, qz):
                    p_xz[i, 0] = qx; p_xz[i, 1] = qz
                    break
    on_asph = [i for i in range(n) if is_asphalt(scene.fsb, float(p_xz[i, 0]), float(p_xz[i, 1]))]
    assert len(on_asph) == 0, f"Curb {name} centerline hits live asphalt at {len(on_asph)} stations"
    y_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        inx, inz = -nx * sgn, -nz * sgn
        vals = []
        for d in (0.12, 0.22):
            for st in (-0.12, 0.0, 0.12):
                yy = _exact_mat0_y_near(scene.fsb, float(wx) + inx * d + tx * st, float(wz) + inz * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        y_raw[i] = float(np.median(vals)) if vals else float(rcs._sample_road_y(scene.fsb, float(wx), float(wz)))
    ds = max(0.35, min(1.0, span / 140.0))
    su, yu = rcs._resample_uniform(s, y_raw, ds)
    yu = rcs._gaussian_smooth_arc(su, yu, 3.5)
    yu = rcs._savitzky_golay_5(su, yu, passes=2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015)
    yu = rcs._gaussian_smooth_arc(su, yu, 1.4)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.015, max_iters=300)
    y_road_sm = np.interp(s, su, yu)
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(p_xz):
        nx, nz, tx, tz = normals[i]
        vals = []
        for d in (-0.04, 0.0, 0.04, 0.08):
            for st in (-0.12, 0.0, 0.12):
                yy = _rendered_ground_y_near(scene.fsb, float(wx) + nx * sgn * d + tx * st, float(wz) + nz * sgn * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        raw_fsb[i] = float(max(vals)) if vals else float(y_road_sm[i]) + 0.115
    need = np.maximum(raw_fsb + 0.026, y_road_sm + 0.122)
    y_sm = rcs._gaussian_smooth_arc(s, need, 3.0)
    y_sm = rcs._savitzky_golay_5(s, y_sm, passes=2)
    deficit = float(np.max(need - y_sm))
    if deficit > 0.0:
        y_sm = y_sm + deficit + 1e-4
    for _ in range(8):
        nbin0 = max(2, int(math.ceil(span / 1.0)))
        bu0 = np.linspace(float(s[0]), float(s[-1]), nbin0)
        by0 = np.interp(bu0, s, y_sm)
        d1_0 = np.diff(by0)
        d2_0 = 2.0 * np.diff(d1_0) / (np.diff(bu0)[1:] + np.diff(bu0)[:-1]) if len(d1_0) >= 2 else np.array([0.0])
        if float(np.max(np.abs(d2_0))) if len(d2_0) else 0.0 <= 0.0135:
            break
        y_sm = rcs._gaussian_smooth_arc(s, y_sm, 2.2)
        deficit = float(np.max(need - y_sm))
        if deficit > 0.0:
            y_sm = y_sm + deficit + 1e-4
    y_top = y_sm.copy()
    nbin = max(2, int(math.ceil(span / 1.0)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_curb_h = float(np.max(y_top - y_road_sm))
    scene.curb_profiles.append({
        "kind": "curb_sidewalk", "max_curv": max_curv_1m, "max_curv_allowed": 0.015,
        "pts_xz": p_xz, "y_road": y_road_sm, "y_top": y_top,
    })
    TELEMETRY["kerb_profiles"].append({
        "name": name, "max_curv_1m": round(max_curv_1m, 5), "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4), "max_curb_h_m": round(max_curb_h, 4),
    })
    def emit_strip(pa, pb, mat_name):
        for i in range(n - 1):
            a0 = scene.to_local(*pa[i]); a1 = scene.to_local(*pa[i + 1])
            b0 = scene.to_local(*pb[i]); b1 = scene.to_local(*pb[i + 1])
            w_m = math.hypot(pb[i][0] - pa[i][0], pb[i][2] - pa[i][2])
            dl = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
            e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                pl = (a0, a1, b1, b0); uv = [(0, 0), (0, dl / scene.mesh.uv_meters), (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters), (w_m / scene.mesh.uv_meters, 0)]
            else:
                pl = (a0, b0, b1, a1); uv = [(0, 0), (w_m / scene.mesh.uv_meters, 0), (w_m / scene.mesh.uv_meters, dl / scene.mesh.uv_meters), (0, dl / scene.mesh.uv_meters)]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name, uvs=uv, smooth=False)
    curb_in, curb_out, in_bot, sw_o1, sw_out, sw_bot = [], [], [], [], [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz, _, _ = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i]); yb = float(raw_fsb[i] - 0.24)
        ox, oz = wx + nxs * foot_w, wz + nzs * foot_w
        g_out = _rendered_ground_y_near(scene.fsb, ox, oz)
        if g_out is None:
            g_out = float(scene.fsb.hgt_at(ox, oz))
        y_sw_out = min(yt - 0.006, max(g_out + 0.020, yt - 0.32))
        y_sw_bot = min(g_out, float(raw_fsb[i])) - 0.24
        curb_in.append((wx, yt, wz))
        curb_out.append((wx + nxs * curb_w, yt, wz + nzs * curb_w))
        in_bot.append((wx, float(raw_fsb[i] - 0.20), wz))
        sw_o1.append((wx + nxs * curb_w, yt - 0.012, wz + nzs * curb_w))
        sw_out.append((ox, y_sw_out, oz))
        sw_bot.append((ox, y_sw_bot, oz))
    emit_strip(curb_in, curb_out, style)
    for i in range(n - 1):
        t0 = scene.to_local(*curb_in[i]); t1 = scene.to_local(*curb_in[i + 1])
        b0 = scene.to_local(*in_bot[i]); b1 = scene.to_local(*in_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = -nx * sgn, nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2]); e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pf = (t0, t1, b1, b0); uv = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pf = (t0, b0, b1, t1); uv = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pf], style, uvs=uv, smooth=False)
    emit_strip(sw_o1, sw_out, paver)
    for i in range(n - 1):
        t0 = scene.to_local(*sw_out[i]); t1 = scene.to_local(*sw_out[i + 1])
        b0 = scene.to_local(*sw_bot[i]); b1 = scene.to_local(*sw_bot[i + 1])
        dl = math.hypot(t1[0] - t0[0], t1[1] - t0[1]) / scene.mesh.uv_meters
        hh = abs(t0[2] - b0[2]) / scene.mesh.uv_meters
        nx, nz, _, _ = normals[i]
        ox, oy = nx * sgn, -nz * sgn
        e1 = (t1[0] - t0[0], t1[1] - t0[1], t1[2] - t0[2]); e2 = (b0[0] - t0[0], b0[1] - t0[1], b0[2] - t0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
        if fnx * ox + fny * oy >= 0.0:
            pf = (t0, t1, b1, b0); uv = [(0, 0), (dl, 0), (dl, hh), (0, hh)]
        else:
            pf = (t0, b0, b1, t1); uv = [(0, 0), (0, hh), (dl, hh), (dl, 0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pf], paver, uvs=uv, smooth=False)
    return {"pts_xz": p_xz, "y_top": y_top}


def add_flush_paver_apron(scene, rect_xz, mat="paver_warm_grey_de", grid_step=1.8, name="apron"):
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            gy = sample_road_or_ground_y_safe(scene.fsb, x, z)
            row.append((x, gy + 0.022, z))
        pts.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(nx):
        for j in range(nz):
            p00, p10, p11, p01 = pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]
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
    for i in range(nx + 1):
        for j in range(nz + 1):
            p = pts[i][j]
            gy = sample_road_or_ground_y_safe(scene.fsb, p[0], p[2])
            max_above = max(max_above, p[1] - gy)
    scene.parking_surfaces.append({"uaabb": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4), "bays": 0, "samples": []})
    TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


def add_walkway_strip(scene, pts_xz, width=1.15, mat="concrete_block_de", name="walk"):
    """Connected flush concrete-block footpath from door/garage apron to street side; strictly off asphalt."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    arr = np.asarray(pts, dtype=np.float64)
    seg = np.diff(arr, axis=0)
    sl = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(sl)])
    span = float(s[-1])
    if span < 0.3:
        return
    nd = max(2, int(math.ceil(span / 1.4)) + 1)
    sd = np.linspace(0.0, span, nd)
    px = np.interp(sd, s, arr[:, 0]); pz = np.interp(sd, s, arr[:, 1])
    p_xz = np.column_stack([px, pz])
    n = len(p_xz)
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = p_xz[i1, 0] - p_xz[i0, 0]; tz = p_xz[i1, 1] - p_xz[i0, 1]
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl))
    # If any station on asphalt, skip whole walkway (guarded clear)
    for wx, wz in p_xz:
        if is_asphalt(scene.fsb, float(wx), float(wz)):
            return
    hw = 0.5 * float(width)
    left, right = [], []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i]
        gl = sample_road_or_ground_y_safe(scene.fsb, wx + nx * hw, wz + nz * hw) + 0.024
        gr = sample_road_or_ground_y_safe(scene.fsb, wx - nx * hw, wz - nz * hw) + 0.024
        left.append((wx + nx * hw, gl, wz + nz * hw))
        right.append((wx - nx * hw, gr, wz - nz * hw))
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    for i in range(n - 1):
        a0 = scene.to_local(*left[i]); a1 = scene.to_local(*left[i + 1])
        b0 = scene.to_local(*right[i]); b1 = scene.to_local(*right[i + 1])
        uvs = [(p_xz[i, 0] * inv_uv, p_xz[i, 1] * inv_uv), (p_xz[i + 1, 0] * inv_uv, p_xz[i + 1, 1] * inv_uv),
               (p_xz[i + 1, 0] * inv_uv, p_xz[i + 1, 1] * inv_uv), (p_xz[i, 0] * inv_uv, p_xz[i, 1] * inv_uv)]
        e1x, e1y = a1[0] - a0[0], a1[1] - a0[1]
        e2x, e2y = b0[0] - a0[0], b0[1] - a0[1]
        if e1x * e2y - e1y * e2x >= 0.0:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a0, a1, b1, b0)], mat, uvs=uvs, smooth=True)
        else:
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (a0, b0, b1, a1)], mat,
                                uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
        for pt in (left[i], left[i + 1], right[i], right[i + 1]):
            gy = sample_road_or_ground_y_safe(scene.fsb, pt[0], pt[2])
            max_above = max(max_above, pt[1] - gy)
    scene.parking_surfaces.append({
        "uaabb": [float(p_xz[:, 0].min()), float(p_xz[:, 0].max()), float(p_xz[:, 1].min()), float(p_xz[:, 1].max())],
        "max_above_fsb_m": round(max_above, 4), "bays": 0, "samples": [],
    })
    TELEMETRY["parking_aprons"].append({"name": name, "max_above_fsb_m": round(max_above, 4)})


# ==============================================================================
# Timber garden fence (grounded posts + horizontal rails + slats; off asphalt)
# ==============================================================================

def add_timber_fence(scene, pts_xz, height=1.25, mat="TimberFenceWarmDE", post_mat="TimberFenceDarkDE",
                     post_spacing=2.1, name="fence"):
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        ux, uz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -uz, ux
        n_post = max(2, int(round(L / post_spacing)) + 1)
        # Check centerline + 0.25m normal offsets strictly off asphalt
        bad = False
        for k in range(21):
            t = k / 20.0
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for s in (-0.22, 0.0, 0.22):
                if is_asphalt(scene.fsb, px + nx * s, pz + nz * s):
                    bad = True; break
            if bad: break
        if bad:
            continue
        # Posts
        for k in range(n_post):
            t = k / (n_post - 1.0)
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            gy = sample_ground_y(scene.fsb, px, pz)
            yb = gy - 0.22
            yt = gy + height + 0.10
            c_loc = scene.to_local(px, yb, pz)
            z_bot = c_loc[2]
            z_top = scene.to_local(px, yt, pz)[2]
            scene.mesh.add_box_world(
                (c_loc[0] - 0.055, c_loc[1] - 0.055, z_bot),
                (c_loc[0] + 0.055, c_loc[1] + 0.055, z_top),
                post_mat, uv_scale=0.6, skip_bottom=True,
            )
        # Horizontal rails (2) + vertical slat boards between posts
        for br_i in range(n_post - 1):
            ta = br_i / (n_post - 1.0); tb = (br_i + 1) / (n_post - 1.0)
            ax, az = x0 + (x1 - x0) * ta, z0 + (z1 - z0) * ta
            bx, bz = x0 + (x1 - x0) * tb, z0 + (z1 - z0) * tb
            gya = sample_ground_y(scene.fsb, ax, az); gyb = sample_ground_y(scene.fsb, bx, bz)
            # Build segmented rails & boards along the span (follows ground)
            n_slats = max(2, int(round(math.hypot(bx - ax, bz - az) / 0.24)))
            for si in range(n_slats):
                fa = ta + (tb - ta) * (si / n_slats)
                fb = ta + (tb - ta) * ((si + 0.78) / n_slats)
                sx0, sz0 = x0 + (x1 - x0) * fa, z0 + (z1 - z0) * fa
                sx1, sz1 = x0 + (x1 - x0) * fb, z0 + (z1 - z0) * fb
                g0 = sample_ground_y(scene.fsb, sx0, sz0)
                g1 = sample_ground_y(scene.fsb, sx1, sz1)
                hd = 0.030
                # vertical slat quad (both faces)
                for side_n, mat_use in ((1.0, mat), (-1.0, mat)):
                    p_px = nx * hd * side_n; p_pz = nz * hd * side_n
                    w0_b = (sx0 + p_px, g0 + 0.10, sz0 + p_pz)
                    w1_b = (sx1 + p_px, g1 + 0.10, sz1 + p_pz)
                    w1_t = (sx1 + p_px, g1 + height - 0.06, sz1 + p_pz)
                    w0_t = (sx0 + p_px, g0 + height - 0.06, sz0 + p_pz)
                    l0b = scene.to_local(*w0_b); l1b = scene.to_local(*w1_b)
                    l1t = scene.to_local(*w1_t); l0t = scene.to_local(*w0_t)
                    e1 = (l1b[0] - l0b[0], l1b[1] - l0b[1], l1b[2] - l0b[2])
                    e2 = (l0t[0] - l0b[0], l0t[1] - l0b[1], l0t[2] - l0b[2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]
                    fny = e1[2] * e2[0] - e1[0] * e2[2]
                    exp_x = nx * side_n; exp_y = -nz * side_n
                    pts_l = (l0b, l1b, l1t, l0t) if (fnx * exp_x + fny * exp_y >= 0.0) else (l0b, l0t, l1t, l1b)
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], mat_use,
                                        uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)
            # Horizontal rails at 0.35 and 0.95 m height (2 thin boxes/faces facing both sides)
            for hr in (0.32, 0.90):
                ya = gya + hr * height; yb = gyb + hr * height
                for side_n in (1.0, -1.0):
                    p_px = nx * 0.032 * side_n; p_pz = nz * 0.032 * side_n
                    q0 = scene.to_local(ax + p_px, ya, az + p_pz)
                    q1 = scene.to_local(bx + p_px, yb, bz + p_pz)
                    q2 = scene.to_local(bx + p_px, yb + 0.08, bz + p_pz)
                    q3 = scene.to_local(ax + p_px, ya + 0.08, az + p_pz)
                    e1 = (q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])
                    e2 = (q3[0] - q0[0], q3[1] - q0[1], q3[2] - q0[2])
                    fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
                    exp_x = nx * side_n; exp_y = -nz * side_n
                    ql = (q0, q1, q2, q3) if (fnx * exp_x + fny * exp_y >= 0.0) else (q0, q3, q2, q1)
                    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in ql], post_mat,
                                        uvs=[(0, 0), (L * 0.5, 0), (L * 0.5, 0.05), (0, 0.05)], smooth=False)
    TELEMETRY["fences"].append({"name": name, "segments": len(pts) - 1, "height": height})


def add_hedge_row(scene, pts_xz, height=1.15, width=0.80, seed=42):
    """Organic alpha-MASK leaf-card hedge (mapkit add_hedge) guarded strictly off live asphalt."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    safe = []
    for x, z in pts:
        if not is_asphalt(scene.fsb, x, z):
            safe.append((x, z))
    if len(safe) < 2:
        return
    # Split into contiguous safe runs so no card/core vertex hits asphalt
    runs, cur = [], [safe[0]]
    for p in safe[1:]:
        prev = cur[-1]
        # check midpoint & offset 0.45m normal
        mx, mz = 0.5 * (prev[0] + p[0]), 0.5 * (prev[1] + p[1])
        dx, dz = p[0] - prev[0], p[1] - prev[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        ok = True
        for s in (-0.45, 0.0, 0.45):
            for t in (0.0, 0.5, 1.0):
                qx = prev[0] + (p[0] - prev[0]) * t + nx * s
                qz = prev[1] + (p[1] - prev[1]) * t + nz * s
                if is_asphalt(scene.fsb, qx, qz):
                    ok = False; break
            if not ok: break
        if ok and math.hypot(dx, dz) < 12.0:
            cur.append(p)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = [p]
    if len(cur) >= 2:
        runs.append(cur)
    for ri, run in enumerate(runs):
        scene.add_hedge(run, height=height, width=width, style="privet_trimmed", seed=int(seed) + ri * 17)
    TELEMETRY["hedges"].append({"seed": seed, "runs": len(runs), "height": height, "width": width})


# ==============================================================================
# Building wrapper for German neighborhood homes & apartment blocks
# ==============================================================================

def add_german_building(
    scene, name, footprint_xz, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
    windows_cfg, door_spec, chimneys=(), dormers=(), gutters=("S", "N"),
    stairwell=None, balconies=(), garages=(), plinth_mat=None, mask_override=None,
):
    """Build one detailed German building with explicit footprints/faces/windows/doors/details."""
    use_auto_mask = mask_override is None
    bld = scene.add_building(
        footprint_xz, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
        wall_mat=wall_mat, plinth_h=plinth_h, mask=use_auto_mask, collider=True, name=name,
    )
    if mask_override is not None:
        for k, (x0, x1, z0, z1) in enumerate(mask_override, start=1):
            scene.register_mask(x0, x1, z0, z1, label=f"{name}_m{k}")
    if plinth_mat:
        bld.plinth_mat = plinth_mat
    for (face, fl, bays, style, rec, fmat) in windows_cfg:
        bld.add_window_grid(face, floors=fl, bays=bays, style=style, recess=rec, frame_mat=fmat)
    if stairwell is not None:
        bld.add_stairwell_bay(stairwell["face"], center_u=stairwell["u"], width=stairwell.get("width", 2.35),
                              top=stairwell.get("top", "semicircular_arch"), grid=stairwell.get("grid", (3, 8)),
                              frame_mat=stairwell.get("frame_mat", "WhiteFrameDE"))
    for bc in balconies:
        bld.add_balcony_stack(bc["face"], bay_indices=bc["bays"], floors=bc["floors"],
                              depth=bc.get("depth", 1.05), style=bc.get("style", "metal_railing"),
                              parapet_h=bc.get("parapet_h", 0.98), flowers=bc.get("flowers", "lush"))
    for dspec in door_spec:
        add_entry_door(scene, bld, dspec[0], dspec[1], width=dspec[2] if len(dspec) > 2 else 1.05,
                       with_canopy=dspec[3] if len(dspec) > 3 else True)
    for gspec in garages:
        add_garage_door(scene, bld, gspec[0], gspec[1], width=gspec[2] if len(gspec) > 2 else 2.45)
    if gutters:
        add_gutter(scene, bld, faces=gutters)
    for (cx, cz, cmat) in chimneys:
        add_chimney(scene, bld, cx, cz, mat=cmat)
    for dm in dormers:
        add_roof_dormer(scene, bld, dm[0], dm[1], width=dm[2], height=dm[3],
                        roof_mat=dm[4] if len(dm) > 4 else roof_mat,
                        wall_mat=dm[5] if len(dm) > 5 else wall_mat)
    return bld


def _pt_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-18) + x0):
            inside = not inside
    return inside


def _pt_in_any_poly(x, z, polys):
    for p in polys:
        if _pt_in_poly(x, z, p):
            return True
    return False


def _rect_off_asphalt_and_polys(fsb, rect, polys, step=0.32):
    x0, x1, z0, z1 = rect
    nx = max(2, int(math.ceil((x1 - x0) / step)))
    nz = max(2, int(math.ceil((z1 - z0) / step)))
    for i in range(nx + 1):
        for j in range(nz + 1):
            x = x0 + (x1 - x0) * i / nx
            z = z0 + (z1 - z0) * j / nz
            if is_asphalt(fsb, x, z) or _pt_in_any_poly(x, z, polys):
                return False
    return True


def _strip_clear(fsb, pts, width, polys, step=0.35):
    arr = np.asarray(pts, dtype=np.float64)
    seg = np.diff(arr, axis=0)
    sl = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(sl)])
    span = float(s[-1])
    if span < 0.3:
        return False
    nd = max(2, int(math.ceil(span / step)) + 1)
    sd = np.linspace(0.0, span, nd)
    px = np.interp(sd, s, arr[:, 0]); pz = np.interp(sd, s, arr[:, 1])
    p_xz = np.column_stack([px, pz])
    n = len(p_xz)
    hw = 0.5 * float(width) + 0.06
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = p_xz[i1, 0] - p_xz[i0, 0]; tz = p_xz[i1, 1] - p_xz[i0, 1]
        tl = math.hypot(tx, tz) or 1.0
        nx_, nz_ = -tz / tl, tx / tl
        for off in (-hw, 0.0, hw):
            qx = p_xz[i, 0] + nx_ * off
            qz = p_xz[i, 1] + nz_ * off
            if is_asphalt(fsb, float(qx), float(qz)) or _pt_in_any_poly(float(qx), float(qz), polys):
                return False
    return True


def _fence_clear(fsb, pts, polys, half=0.28):
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        ux, uz = (x1 - x0) / L, (z1 - z0) / L
        nx_, nz_ = -uz, ux
        for k in range(21):
            t = k / 20.0
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for off in (-half, 0.0, half):
                qx = px + nx_ * off; qz = pz + nz_ * off
                if is_asphalt(fsb, qx, qz) or _pt_in_any_poly(qx, qz, polys):
                    return False
    return True


def _hedge_clear(fsb, pts, polys, half=0.50):
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]; x1, z1 = pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.4:
            continue
        ux, uz = (x1 - x0) / L, (z1 - z0) / L
        nx_, nz_ = -uz, ux
        for k in range(17):
            t = k / 16.0
            px, pz = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            for off in (-half, 0.0, half):
                qx = px + nx_ * off; qz = pz + nz_ * off
                if is_asphalt(fsb, qx, qz) or _pt_in_any_poly(qx, qz, polys):
                    return False
    return True


def _add_connected_pavement(scene, bld, face, center_u, width, out_start, out_end, mat, name, polys):
    fr = bld._resolve_face(face)
    p_in = _face_pt(fr, center_u, bld.plinth_top_y, out_start)
    p_out = _face_pt(fr, center_u, bld.plinth_top_y, out_end)
    pts = [(p_in[0], p_in[2]), (p_out[0], p_out[2])]
    if not _strip_clear(scene.fsb, pts, width, polys):
        return False
    add_walkway_strip(scene, pts, width=width, mat=mat, name=name)
    return True


# ==============================================================================
# Scene construction
# ==============================================================================

def build_scene():
    install_compact_architecture()
    scene = MapScene(name="bz_mz42_48_south_ring", tiles=TILES, anchor_xz=ANCHOR_XZ, radius=RADIUS)
    setup_materials(scene)
    # Warm-grey German paver material (same proven tint as MZ-37)
    scene.mat_bank._tex_specs["paver_warm_grey_de"] = {
        "diff": "rectangular_paving_diff.jpg", "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg", "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.75, "max_dim": 512,
    }
    print(f"  [mz42_48] anchor_y={scene.anchor_y:.3f} radius={RADIUS} tiles={TILES}")

    # ------------------------------------------------------------------
    # Building footprints (validation reference set)
    # ------------------------------------------------------------------
    BPOLYS = {
        "wagner1": [(537.5, 316.85), (543.15, 319.45), (539.35, 327.45), (534.0, 325.45)],
        "wagner2": [(539.95, 327.6), (543.85, 319.55), (550.35, 321.05), (545.34, 330.3)],
        "wagner4": [(545.34, 330.3), (549.88, 322.44), (554.64, 324.8), (550.0, 334.44)],
        "wagner6": [(555.7, 337.18), (550.0, 334.44), (554.64, 324.8), (559.6, 327.55)],
        "wagner4r": [(553.55, 315.60), (549.20, 313.40), (550.15, 311.05), (554.50, 313.05)],
        "wagner6b": [(554.4, 337.95), (559.3, 337.95), (559.3, 342.15), (554.4, 342.15)],
        "beeth_north": [(646.2, 240.6), (659.8, 240.6), (659.8, 257.2), (646.2, 257.2)],
        "north_duerer": [(640.4, 149.4), (649.8, 149.4), (649.8, 159.6), (640.4, 159.6)],
        "duerer_house": [(705.2, 151.7), (718.4, 151.7), (718.4, 159.6), (705.2, 159.6)],
        "kollwitz_corner": [(633.2, 170.5), (644.3, 170.5), (644.3, 181.3), (633.2, 181.3)],
        "kollwitz_south": [(612.7, 182.2), (623.3, 182.2), (623.3, 191.0), (612.7, 191.0)],
        "haydn20": [(722.4, 361.2), (730.4, 346.3), (734.9, 348.6), (726.4, 364.0)],
        "mozart_corner": [(1030.2, 167.2), (1046.3, 167.2), (1046.3, 179.8), (1030.2, 179.8)],
        "kirchbauner_north": [(1016.2, 168.4), (1026.4, 168.4), (1026.4, 179.2), (1016.2, 179.2)],
        "mozart7_west": [(1004.2, 244.2), (1020.8, 244.2), (1020.8, 257.3), (1004.2, 257.3)],
        "mozart_south": [(1004.7, 260.7), (1018.3, 260.7), (1018.3, 273.3), (1004.7, 273.3)],
    }
    POLYS = list(BPOLYS.values())

    # ------------------------------------------------------------------
    # A) Flush paver aprons & connected pavements/driveways (guarded off
    #    live asphalt and outside building footprints; <= +0.024 m FSB)
    # ------------------------------------------------------------------
    apron_specs = [
        ("A_Beeth_N_court", (646.5, 659.5, 258.0, 262.5)),
        ("A_Beeth_S_court", (646.5, 659.5, 235.2, 239.8)),
        ("A_Duerer_S_court", (705.8, 717.8, 160.3, 163.2)),
        ("A_KollwitzC_S_court", (634.0, 643.5, 181.8, 184.2)),
        ("A_KollwitzS_S_court", (613.3, 622.7, 191.5, 193.8)),
        ("A_Mozart_S_court", (1004.8, 1018.2, 273.8, 277.8)),
        ("A_MozartCorner_S_court", (1030.5, 1045.5, 180.4, 183.8)),
        ("A_Haydn_E_court", (735.5, 740.0, 353.5, 359.2)),
        ("A_Wagner2_S_court", (541.0, 544.5, 330.2, 332.8)),
    ]
    for aname, arect in apron_specs:
        if _rect_off_asphalt_and_polys(scene.fsb, arect, POLYS):
            add_flush_paver_apron(scene, arect, mat="paver_warm_grey_de", name=aname)
        else:
            print("  [mz42_48] apron skipped (asphalt/poly):", aname, arect)

    # Connected concrete-block footpaths along Wagnerstrasse verge (clean, anti-wave, off asphalt)
    w_fp = [(574.4, 320.0), (575.3, 322.0), (576.2, 324.0), (577.1, 326.0), (578.0, 328.0),
            (578.9, 330.0), (579.8, 332.0), (580.8, 334.0), (581.7, 336.0), (582.6, 338.0),
            (583.5, 340.0), (584.4, 342.0)]
    e_fp = [(581.8, 320.0), (582.7, 322.0), (583.6, 324.0), (584.5, 326.0), (585.4, 328.0),
            (586.4, 330.0), (587.3, 332.0), (588.2, 334.0), (589.1, 336.0), (590.0, 338.0),
            (590.9, 340.0), (591.8, 342.0)]
    if _strip_clear(scene.fsb, w_fp, 1.05, POLYS):
        add_walkway_strip(scene, w_fp, width=1.05, mat="concrete_block_de", name="W_Wagner_W_foot")
    else:
        print("  [mz42_48] walkway skipped: W_Wagner_W_foot")
    if _strip_clear(scene.fsb, e_fp, 1.05, POLYS):
        add_walkway_strip(scene, e_fp, width=1.05, mat="concrete_block_de", name="W_Wagner_E_foot")
    else:
        print("  [mz42_48] walkway skipped: W_Wagner_E_foot")
    # Connected concrete-block footpath linking Wagnerstrasse west footpath to Wagner row
    if _strip_clear(scene.fsb, [(578.0, 331.2), (561.2, 331.2)], 1.30, POLYS):
        add_walkway_strip(scene, [(578.0, 331.2), (561.2, 331.2)], width=1.30,
                          mat="concrete_block_de", name="W_Wagner_court_link")
    else:
        print("  [mz42_48] walkway skipped: W_Wagner_court_link")

    # ------------------------------------------------------------------
    # C) 16 Detailed 1:1 German Residential Buildings
    #    20 exact disjoint mask boxes (validated vs live landmarks.json)
    # ------------------------------------------------------------------
    BLDS = {}

    # ===== MZ-42: Wagnerstrasse row (6 buildings incl. small brick garage) =====
    BLDS["mz4248_wagner1"] = add_german_building(
        scene, "mz4248_wagner1",
        BPOLYS["wagner1"],
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de", plinth_h=0.66,
        windows_cfg=[
            ("S", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 2.85, 1.02, True)],
        garages=[("W", 4.6, 2.20)],
        chimneys=[(538.4, 322.3, "brick_red_de")],
        dormers=[("E", 4.4, 1.25, 0.95)],
        gutters=("E", "W"),
        mask_override=[(532.50, 539.50, 316.55, 330.20)],
    )
    BLDS["mz4248_wagner2"] = add_german_building(
        scene, "mz4248_wagner2",
        BPOLYS["wagner2"],
        floors=2, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.65,
        windows_cfg=[
            ("S", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.0, 1.02, True)],
        garages=[("W", 4.3, 2.20)],
        chimneys=[(544.9, 324.6, "brick_red_de")],
        dormers=[("E", 5.0, 1.20, 0.92)],
        gutters=("E", "W"),
        mask_override=[(539.50, 545.20, 316.55, 336.60)],
    )
    BLDS["mz4248_wagner4"] = add_german_building(
        scene, "mz4248_wagner4",
        BPOLYS["wagner4"],
        floors=2, floor_h=2.92, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_peach_de", plinth_h=0.65,
        windows_cfg=[
            ("S", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.1, 1.02, True)],
        garages=[("E", 5.3, 2.30)],
        chimneys=[(550.0, 328.0, "brick_red_de")],
        dormers=[("E", 5.3, 1.20, 0.92)],
        gutters=("E", "W"),
        mask_override=[(545.20, 549.80, 311.00, 336.60)],
    )
    BLDS["mz4248_wagner6"] = add_german_building(
        scene, "mz4248_wagner6",
        BPOLYS["wagner6"],
        floors=3, floor_h=2.88, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_ochre_de", plinth_h=0.70,
        windows_cfg=[
            ("S", [0, 1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.1, 1.04, True)],
        stairwell={"face": "E", "u": 4.6, "width": 2.30, "top": "semicircular_arch", "grid": (3, 7)},
        balconies=[{"face": "S", "bays": [0], "floors": [1, 2], "depth": 1.10, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 4.0, 2.30)],
        chimneys=[(555.0, 331.0, "brick_sand_de")],
        gutters=("E", "W"),
        mask_override=[
            (549.80, 550.95, 310.76, 337.60),
            (550.96, 555.00, 310.75, 319.99),
            (550.96, 560.00, 320.00, 342.62),
            (560.06, 565.00, 327.60, 330.50),
        ],
    )
    BLDS["mz4248_wagner4r"] = add_german_building(
        scene, "mz4248_wagner4r",
        BPOLYS["wagner4r"],
        floors=1, floor_h=2.55, roof="flat", roof_mat="roof_slate_de", wall_mat="brick_sand_de", plinth_h=0.40,
        windows_cfg=[("N", [0], 1, "casement_de", 0.08, "WhiteFrameDE"), ("W", [0], 1, "casement_de", 0.08, "WhiteFrameDE")],
        door_spec=[("E", 1.3, 0.92, False)],
        garages=[("S", 2.1, 2.15)],
        gutters=(),
        dormers=(),
        mask_override=[(549.80, 550.95, 308.30, 310.75), (555.01, 556.40, 310.90, 313.75)],
    )
    BLDS["mz4248_wagner6b_south"] = add_german_building(
        scene, "mz4248_wagner6b_south",
        BPOLYS["wagner6b"],
        floors=2, floor_h=2.88, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de", plinth_h=0.62,
        windows_cfg=[
            ("S", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("N", 2.45, 0.98, True)],
        chimneys=[(556.9, 340.1, "brick_red_de")],
        dormers=[("N", 2.45, 1.15, 0.88)],
        gutters=("S", "N"),
        mask_override=[],
    )

    # ===== MZ-42 / MZ-44: Beethovenstrasse block =====
    BLDS["mz4248_beeth_north_apt"] = add_german_building(
        scene, "mz4248_beeth_north_apt",
        BPOLYS["beeth_north"],
        floors=4, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de", plinth_h=0.75,
        windows_cfg=[
            ("S", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 6.5, 1.08, True), ("N", 6.5, 1.05, True)],
        stairwell={"face": "S", "u": 8.5, "width": 2.40, "top": "semicircular_arch", "grid": (3, 9)},
        balconies=[{"face": "N", "bays": [2], "floors": [1, 2, 3], "depth": 1.15, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.2, 2.35)],
        chimneys=[(653.0, 248.9, "brick_red_de")],
        dormers=[("E", 4.2, 1.35, 1.05), ("E", 11.8, 1.35, 1.05)],
        gutters=("E", "W"),
    )

    # ===== MZ-43: Duererstrasse & Kollwitzstrasse blocks / houses =====
    BLDS["mz4248_mz43_north_duerer_apt"] = add_german_building(
        scene, "mz4248_mz43_north_duerer_apt",
        BPOLYS["north_duerer"],
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="brick_sand_warm_de", plinth_h=0.68,
        windows_cfg=[
            ("S", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 4.7, 1.03, True)],
        stairwell={"face": "S", "u": 2.8, "width": 2.25, "top": "semicircular_arch", "grid": (3, 7)},
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.0, 2.30)],
        chimneys=[(645.1, 154.5, "brick_red_de")],
        dormers=[("E", 5.1, 1.20, 0.92)],
        gutters=("E", "W"),
        mask_override=[(638.55, 649.95, 149.25, 159.75)],
    )
    BLDS["mz4248_mz43_duerer_house"] = add_german_building(
        scene, "mz4248_mz43_duerer_house",
        BPOLYS["duerer_house"],
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_grey_de", plinth_h=0.68,
        windows_cfg=[
            ("S", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 6.6, 1.05, True)],
        stairwell={"face": "S", "u": 4.2, "width": 2.30, "top": "semicircular_arch", "grid": (3, 8)},
        balconies=[{"face": "S", "bays": [2], "floors": [1, 2], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 3.95, 2.35)],
        chimneys=[(711.8, 155.6, "brick_red_de")],
        dormers=[("N", 6.6, 1.30, 0.98)],
        gutters=("S", "N"),
    )
    BLDS["mz4248_mz43_kollwitz_corner"] = add_german_building(
        scene, "mz4248_mz43_kollwitz_corner",
        BPOLYS["kollwitz_corner"],
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.68,
        windows_cfg=[
            ("S", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.6, 1.04, True), ("E", 2.2, 1.02, False)],
        stairwell={"face": "E", "u": 6.2, "width": 2.35, "top": "semicircular_arch", "grid": (3, 8)},
        balconies=[{"face": "S", "bays": [0], "floors": [1, 2], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 5.0, 2.35)],
        chimneys=[(638.7, 175.8, "brick_sand_de")],
        dormers=[("S", 5.6, 1.25, 0.95)],
        gutters=("S", "N"),
    )
    BLDS["mz4248_mz43_kollwitz_south"] = add_german_building(
        scene, "mz4248_mz43_kollwitz_south",
        BPOLYS["kollwitz_south"],
        floors=2, floor_h=2.92, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_peach_de", plinth_h=0.65,
        windows_cfg=[
            ("S", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.5, 1.02, True)],
        balconies=[{"face": "S", "bays": [1], "floors": [1], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.5, 2.25)],
        chimneys=[(618.0, 186.6, "brick_red_de")],
        dormers=[("S", 5.3, 1.20, 0.90)],
        gutters=("S", "N"),
    )

    # ===== MZ-44: Haydnstrasse 20 =====
    BLDS["mz4248_haydn20"] = add_german_building(
        scene, "mz4248_haydn20",
        BPOLYS["haydn20"],
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_ochre_de", plinth_h=0.70,
        windows_cfg=[
            ("S", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("E", 7.2, 1.05, True)],
        stairwell={"face": "E", "u": 4.2, "width": 2.35, "top": "semicircular_arch", "grid": (3, 8)},
        balconies=[{"face": "E", "bays": [2], "floors": [1, 2], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("N", 2.6, 2.10)],
        chimneys=[(728.5, 355.0, "brick_red_de")],
        dormers=[("E", 7.2, 1.25, 0.95)],
        gutters=("E", "W"),
    )

    # ===== MZ-47: Mozartstrasse corner & Kirchbaunaer north houses =====
    BLDS["mz4248_mozart_corner_house"] = add_german_building(
        scene, "mz4248_mozart_corner_house",
        BPOLYS["mozart_corner"],
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de", plinth_h=0.70,
        windows_cfg=[
            ("S", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 8.2, 1.06, True), ("W", 6.0, 1.02, False)],
        stairwell={"face": "S", "u": 4.6, "width": 2.40, "top": "semicircular_arch", "grid": (3, 8)},
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 1.10, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 3.5, 2.35)],
        chimneys=[(1038.0, 173.5, "brick_sand_de")],
        gutters=("S", "N"),
    )
    BLDS["mz4248_mz47_kirchbaunaer_north"] = add_german_building(
        scene, "mz4248_mz47_kirchbaunaer_north",
        BPOLYS["kirchbauner_north"],
        floors=2, floor_h=2.92, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.65,
        windows_cfg=[
            ("S", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.4, 1.02, True)],
        balconies=[{"face": "S", "bays": [1], "floors": [1], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.8, 2.25)],
        chimneys=[(1021.3, 173.8, "brick_sand_de")],
        dormers=(),
        gutters=("S", "N"),
    )

    # ===== MZ-48: Mozartstrasse 7 west block & south house =====
    BLDS["mz4248_mozart7_west_block"] = add_german_building(
        scene, "mz4248_mozart7_west_block",
        BPOLYS["mozart7_west"],
        floors=4, floor_h=2.88, roof="flat", roof_mat="roof_slate_de", wall_mat="plaster_sage_de", plinth_h=0.72,
        windows_cfg=[
            ("S", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [0, 1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 4.15, 1.08, True), ("N", 8.3, 1.05, False)],
        stairwell={"face": "S", "u": 8.5, "width": 2.40, "top": "flat", "grid": (3, 9)},
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2, 3], "depth": 1.15, "style": "metal_railing", "flowers": "lush"}],
        garages=[("N", 4.15, 2.20)],
        chimneys=(),
        gutters=("S", "N"),
    )
    BLDS["mz4248_mozart_south_house"] = add_german_building(
        scene, "mz4248_mozart_south_house",
        BPOLYS["mozart_south"],
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_peach_de", plinth_h=0.68,
        windows_cfg=[
            ("S", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 6.7, 1.04, True), ("N", 6.7, 1.02, False)],
        stairwell={"face": "N", "u": 4.2, "width": 2.30, "top": "semicircular_arch", "grid": (3, 8)},
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 1.08, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.2, 2.35)],
        chimneys=[(1011.5, 267.0, "brick_red_de")],
        dormers=[("S", 6.7, 1.30, 0.98)],
        gutters=("S", "N"),
    )

    # 20th disjoint mask box: covers remaining native FSB building triangles near x=1137..1144
    scene.register_mask(1136.00, 1147.50, 245.05, 247.40, label="mz4248_mz48_east_cover")

    # ------------------------------------------------------------------
    # Connected concrete-block walkways & garage driveways (auto from doors/garages)
    # ------------------------------------------------------------------
    door_conns = [
        ("mz4248_wagner1", "S", 2.85, 1.05),
        ("mz4248_wagner2", "S", 3.0, 1.05),
        ("mz4248_wagner4", "S", 3.1, 1.05),
        ("mz4248_wagner6", "S", 3.1, 1.05),
        ("mz4248_wagner4r", "E", 1.3, 0.95),
        ("mz4248_wagner6b_south", "N", 2.45, 1.00),
        ("mz4248_beeth_north_apt", "S", 6.5, 1.20),
        ("mz4248_beeth_north_apt", "N", 6.5, 1.20),
        ("mz4248_mz43_north_duerer_apt", "S", 4.7, 1.10),
        ("mz4248_mz43_duerer_house", "S", 6.6, 1.15),
        ("mz4248_mz43_kollwitz_corner", "S", 3.6, 1.10),
        ("mz4248_mz43_kollwitz_corner", "E", 2.2, 1.05),
        ("mz4248_mz43_kollwitz_south", "S", 3.5, 1.10),
        ("mz4248_haydn20", "E", 7.2, 1.15),
        ("mz4248_mozart_corner_house", "S", 8.2, 1.15),
        ("mz4248_mozart_corner_house", "W", 6.0, 1.10),
        ("mz4248_mz47_kirchbaunaer_north", "S", 3.4, 1.10),
        ("mz4248_mozart7_west_block", "S", 4.15, 1.15),
        ("mz4248_mozart7_west_block", "N", 8.3, 1.15),
        ("mz4248_mozart_south_house", "S", 6.7, 1.15),
        ("mz4248_mozart_south_house", "N", 6.7, 1.10),
    ]
    for bname, face, u_c, w_walk in door_conns:
        ok = _add_connected_pavement(scene, BLDS[bname], face, u_c, w_walk, 0.62, 2.75,
                                     "concrete_block_de", f"W_{bname}_{face}", POLYS)
        if not ok:
            print("  [mz42_48] door walkway skipped (asphalt/poly):", bname, face)
    gar_conns = [
        ("mz4248_wagner1", "W", 4.6, 2.35),
        ("mz4248_wagner2", "W", 4.3, 2.35),
        ("mz4248_wagner4", "E", 5.3, 2.45),
        ("mz4248_wagner6", "W", 4.0, 2.45),
        ("mz4248_wagner4r", "S", 2.1, 2.30),
        ("mz4248_beeth_north_apt", "E", 4.2, 2.50),
        ("mz4248_mz43_north_duerer_apt", "E", 4.0, 2.45),
        ("mz4248_mz43_duerer_house", "W", 3.95, 2.50),
        ("mz4248_mz43_kollwitz_corner", "W", 5.0, 2.50),
        ("mz4248_mz43_kollwitz_south", "E", 4.5, 2.40),
        ("mz4248_haydn20", "N", 2.6, 2.25),
        ("mz4248_mozart_corner_house", "W", 3.5, 2.50),
        ("mz4248_mz47_kirchbaunaer_north", "E", 4.8, 2.40),
        ("mz4248_mozart7_west_block", "N", 4.15, 2.40),
        ("mz4248_mozart_south_house", "E", 4.2, 2.50),
    ]
    for bname, face, u_c, w_drv in gar_conns:
        ok = _add_connected_pavement(scene, BLDS[bname], face, u_c, w_drv, 0.72, 3.80,
                                     "paver_warm_grey_de", f"D_{bname}_{face}", POLYS)
        if not ok:
            print("  [mz42_48] garage driveway skipped (asphalt/poly):", bname, face)

    # ------------------------------------------------------------------
    # D) Dense organic alpha-MASK leaf-card hedges along front gardens
    #    and courtyard boundaries (guarded off asphalt & polygons)
    # ------------------------------------------------------------------
    hedge_specs = [
        ("H_Wagner_S", [(535.0, 329.7), (539.8, 331.4), (545.0, 332.7)], 1.15, 0.78, 4201),
        ("H_Wagner6b_S", [(555.0, 343.25), (559.4, 343.25)], 1.10, 0.75, 4202),
        ("H_Wagner_N", [(538.2, 315.8), (543.4, 318.0)], 1.12, 0.76, 4203),
        ("H_Wagner4_6_S", [(549.0, 336.8), (553.2, 338.6)], 1.10, 0.75, 4204),
        ("H_Beeth_S", [(646.4, 258.35), (659.4, 258.35)], 1.12, 0.78, 4205),
        ("H_Beeth_N", [(646.0, 239.4), (660.0, 239.4)], 1.08, 0.76, 4206),
        ("H_Duerer_S", [(705.4, 160.6), (718.2, 160.6)], 1.10, 0.76, 4207),
        ("H_KollwitzC_S", [(633.6, 182.35), (644.0, 182.35)], 1.08, 0.75, 4208),
        ("H_KollwitzS_S", [(612.7, 192.05), (623.2, 192.05)], 1.05, 0.74, 4209),
        ("H_Haydn_E", [(735.8, 349.2), (728.2, 364.2), (726.4, 366.0)], 1.12, 0.78, 4210),
        ("H_MozartCorner_S", [(1030.6, 180.9), (1045.9, 180.9)], 1.12, 0.78, 4211),
        ("H_Mozart7_S", [(1004.7, 258.4), (1020.4, 258.4)], 1.10, 0.76, 4212),
        ("H_MozartS_S", [(1004.9, 274.5), (1018.2, 274.5)], 1.08, 0.75, 4213),
        ("H_KirchS_N", [(1016.5, 167.4), (1026.2, 167.4)], 1.05, 0.72, 4214),
        ("H_KirchS_S", [(1016.5, 180.4), (1026.2, 180.4)], 1.05, 0.72, 4215),
    ]
    for hname, hpts, hh, hw, hseed in hedge_specs:
        if _hedge_clear(scene.fsb, hpts, POLYS):
            add_hedge_row(scene, hpts, height=hh, width=hw, seed=hseed)
        else:
            print("  [mz42_48] hedge skipped (asphalt/poly):", hname, hpts)

    # ------------------------------------------------------------------
    # E) Grounded timber garden fences on selected rear/side parcel edges
    # ------------------------------------------------------------------
    fence_specs = [
        ("F_Wagner1_W", [(536.9, 316.4), (533.4, 325.0)], 1.24),
        ("F_Wagner6_E", [(556.6, 337.5), (560.3, 328.1)], 1.24),
        ("F_Wagner6b_W", [(553.8, 338.6), (553.8, 341.9)], 1.22),
        ("F_BeethN_W", [(645.8, 241.0), (645.8, 256.6)], 1.30),
        ("F_Duerer_W", [(704.6, 152.2), (704.6, 159.2)], 1.25),
        ("F_Kollwitz_N", [(635.2, 169.8), (643.8, 169.8)], 1.25),
        ("F_Haydn_S", [(722.2, 362.0), (726.2, 365.4)], 1.20),
        ("F_MozartCorner_W", [(1029.8, 167.5), (1029.8, 179.5)], 1.28),
        ("F_Mozart7_W", [(1003.8, 245.0), (1003.8, 256.5)], 1.25),
    ]
    for fname, fpts, fh in fence_specs:
        if _fence_clear(scene.fsb, fpts, POLYS):
            add_timber_fence(scene, fpts, height=fh, name=fname)
        else:
            print("  [mz42_48] fence skipped (asphalt/poly):", fname, fpts)

    # ------------------------------------------------------------------
    # F) Grounded German streetlamps on road verges (min sep >= 11m)
    #    + StVO signs guarded off asphalt & polygons
    # ------------------------------------------------------------------
    for lx, lz in [
        (544.2, 332.8), (558.8, 339.2),
        (646.8, 235.4), (660.6, 233.8),
        (703.8, 161.6), (629.2, 183.8), (609.4, 192.2),
        (736.2, 352.2), (1028.6, 182.8),
        (1002.2, 242.6), (1002.6, 275.2),
    ]:
        if is_asphalt(scene.fsb, lx, lz) or _pt_in_any_poly(lx, lz, POLYS):
            print("  [mz42_48] lamp skipped:", (lx, lz))
            continue
        if not scene.register_lamp(lx, lz, min_dedup_m=11.0):
            raise RuntimeError(f"Lamp dedup hit at ({lx}, {lz})")
        gmin = footprint_min_ground_y(scene.fsb, lx, lz, footprint_r=0.55)
        anchor_y = ground_prop_safely(scene.fsb, lx, lz, footprint_r=0.55, embed_m=0.28)
        z_bot = anchor_y - scene.anchor_y
        z_top = (gmin - scene.anchor_y) + 7.6
        c_loc = scene.to_local(lx, anchor_y, lz)
        ux, uy = c_loc[0], c_loc[1]
        scene.mesh.add_cylinder_world(ux, uy, z_bot, z_bot + 0.50, 0.130, "plinth_dark_de", segs=10, cap_top=True)
        scene.mesh.add_cylinder_world(ux, uy, z_bot + 0.42, z_top, 0.066, "GalvSteelDE", segs=10, cap_top=False)
        scene.mesh.add_box_world((ux - 0.45, uy - 0.12, z_top - 0.08), (ux + 0.45, uy + 0.12, z_top + 0.03),
                                 "GalvSteelDE", uv_scale=0.5, skip_bottom=True)
        scene.prop_anchors.append({
            "kind": "lamp", "pos_xz": (round(lx, 2), round(lz, 2)),
            "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3), "embed_m": 0.28,
        })

    for sx, sz, syaw, scode in [
        (541.0, 334.4, 180.0, "Z274-30"),
        (657.8, 232.6, 180.0, "Z274-30"),
        (625.0, 185.4, 0.0, "Z274-30"),
        (739.8, 351.0, 90.0, "Z274-30"),
        (1001.6, 274.8, 270.0, "Z274-30"),
    ]:
        if is_asphalt(scene.fsb, sx, sz) or _pt_in_any_poly(sx, sz, POLYS):
            print("  [mz42_48] sign skipped:", (sx, sz))
            continue
        scene.add_stvo_sign((sx, sz), yaw=syaw, code=scode, height=2.25)

    # ------------------------------------------------------------------
    # G) Native LOD1 tree instances (mz4248_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((533.2, 323.5), "linden", 0.72, 20.0),
        ((536.0, 330.6), "linden", 0.70, 80.0),
        ((546.8, 336.0), "oak", 0.68, 140.0),
        ((556.5, 309.2), "oak", 0.70, 110.0),
        ((553.5, 317.3), "birch", 0.68, 200.0),
        ((558.6, 343.0), "linden", 0.72, 260.0),
        ((532.7, 315.8), "birch", 0.70, 320.0),
        ((645.0, 262.6), "linden", 0.74, 210.0),
        ((661.4, 244.0), "birch", 0.70, 300.0),
        ((648.2, 237.2), "oak", 0.72, 50.0),
        ((721.0, 160.8), "linden", 0.74, 150.0),
        ((631.8, 184.6), "birch", 0.70, 240.0),
        ((610.6, 194.4), "linden", 0.72, 40.0),
        ((738.6, 360.2), "oak", 0.74, 130.0),
        ((1048.6, 168.4), "linden", 0.74, 220.0),
        ((1001.8, 259.8), "birch", 0.70, 310.0),
        ((1002.2, 278.2), "linden", 0.72, 80.0),
    ]
    ti = 0
    for (pt, sp, sc, yw) in tree_specs:
        if is_asphalt(scene.fsb, pt[0], pt[1]) or _pt_in_any_poly(pt[0], pt[1], POLYS):
            print("  [mz42_48] skip tree (asphalt/poly):", pt)
            continue
        ti += 1
        tid = f"mz4248_tree_{ti:02d}_{sp}"
        scene.register_tree(tid, pt[0], pt[1], species=sp, scale=sc, yaw_deg=yw, y_offset=-0.06)

    return scene


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    ok, rep = scene.build_and_verify(OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False)
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz42_48_telemetry"] = TELEMETRY
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)
    print("=" * 78)
    print("  MZ-42/43/44/47/48 SOUTH PERIMETER RING -- BUILD & HARD-GATE REPORT")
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
    print(f"  Kerb Profiles     : {json.dumps(TELEMETRY['kerb_profiles'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
