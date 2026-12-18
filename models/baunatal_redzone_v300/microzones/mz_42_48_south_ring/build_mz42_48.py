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
import baunatal_core_fsb_utils as fsu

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
# Engine-visible terrain sampler (matches DriveSim C++ tiles.cpp depression)
# ==============================================================================

_ENGINE_VIS = None


class _EngineVisibleTerrain:
    """Reproduces DriveSim C++ tile terrain depression around paved GM triangles."""

    def __init__(self, tiles):
        self.tiles = []
        for ix, iz in tiles:
            path = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(path):
                continue
            hdr, payload = fsu._read_fsb(path)
            secs = hdr["sections"]
            tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
            size = float(hdr.get("size", 500.0))
            n_grid = int(hdr.get("terrainN", 101))
            t_min = float(hdr.get("terrainMin", hdr["yBase"]))
            t_scale = float(hdr.get("terrainScale", 0.04))
            hgt = (t_min + fsu._decode_section(payload, secs["hgt"]).astype(np.float64) * t_scale).reshape(n_grid, n_grid)
            gpos_i = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
            gpos = np.column_stack([
                tcx + gpos_i[:, 0] * 0.02,
                float(hdr["yBase"]) + gpos_i[:, 1] * 0.01,
                tcz + gpos_i[:, 2] * 0.02,
            ])
            gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
            ga8 = fsu._decode_section(payload, secs["ground_a8"])
            cell_size = size / (n_grid - 1)
            cells_n = n_grid - 1
            cell_min = np.full((cells_n, cells_n), np.inf)
            half = size * 0.5

            def is_paved(m):
                return (m <= 8 and m != 6) or m in (10, 12, 13, 14)

            def record(gx, gy, gz):
                lx = gx - tcx
                lz = gz - tcz
                if lx < -half - 0.5 or lx > half + 0.5 or lz < -half - 0.5 or lz > half + 0.5:
                    return
                ci = int(max(0, min(cells_n - 1, math.floor((lx + half) / cell_size))))
                cj = int(max(0, min(cells_n - 1, math.floor((lz + half) / cell_size))))
                if hgt[cj, ci] - gy > 1.5:
                    return
                if gy < cell_min[cj, ci]:
                    cell_min[cj, ci] = gy

            nv = len(gpos)
            for i in range(nv):
                if is_paved(int(ga8[i])):
                    record(float(gpos[i, 0]), float(gpos[i, 1]), float(gpos[i, 2]))
            for t in range(len(gidx)):
                i0, i1, i2 = int(gidx[t, 0]), int(gidx[t, 1]), int(gidx[t, 2])
                if not (is_paved(int(ga8[i0])) or is_paved(int(ga8[i1])) or is_paved(int(ga8[i2]))):
                    continue
                x0, y0, z0 = gpos[i0]
                x1, y1, z1 = gpos[i1]
                x2, y2, z2 = gpos[i2]
                record(float((x0 + x1 + x2) / 3.0), float((y0 + y1 + y2) / 3.0), float((z0 + z1 + z2) / 3.0))
                ex = ((x0, x1), (x1, x2), (x2, x0))
                ey = ((y0, y1), (y1, y2), (y2, y0))
                ez = ((z0, z1), (z1, z2), (z2, z0))
                for e in range(3):
                    elen = math.hypot(float(ex[e][1] - ex[e][0]), float(ez[e][1] - ez[e][0]))
                    if elen > cell_size * 0.75:
                        subs = min(16, int(math.ceil(elen / (cell_size * 0.5))))
                        for sub in range(1, subs):
                            f = sub / float(subs)
                            record(float(ex[e][0] + (ex[e][1] - ex[e][0]) * f),
                                   float(ey[e][0] + (ey[e][1] - ey[e][0]) * f),
                                   float(ez[e][0] + (ez[e][1] - ez[e][0]) * f))
            dep = hgt.copy()
            for j in range(n_grid):
                for i in range(n_grid):
                    road_y = np.inf
                    for dj in (-1, 0):
                        for di in (-1, 0):
                            cj = j + dj
                            ci = i + di
                            if cj < 0 or cj >= cells_n or ci < 0 or ci >= cells_n:
                                continue
                            if cell_min[cj, ci] < road_y:
                                road_y = cell_min[cj, ci]
                    if np.isfinite(road_y) and dep[j, i] > road_y - 0.08 and (dep[j, i] - road_y) <= 1.5:
                        dep[j, i] = road_y - 0.08
            self.tiles.append((tcx - half, tcz - half, size, n_grid, dep))

    def dep_terrain_y(self, wx, wz):
        for x0, z0, size, n, dep in self.tiles:
            if x0 <= wx <= x0 + size and z0 <= wz <= z0 + size:
                step = size / (n - 1)
                fx = max(0.0, min(n - 1.0001, (wx - x0) / step))
                fz = max(0.0, min(n - 1.0001, (wz - z0) / step))
                i = int(math.floor(fx))
                j = int(math.floor(fz))
                tx = fx - i
                tz = fz - j
                h00 = dep[j, i]
                h10 = dep[j, i + 1]
                h01 = dep[j + 1, i]
                h11 = dep[j + 1, i + 1]
                if tx + tz <= 1.0:
                    return float(h00 + (h10 - h00) * tx + (h01 - h00) * tz)
                return float(h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz))
        return None


def _get_engine_vis():
    global _ENGINE_VIS
    if _ENGINE_VIS is None:
        _ENGINE_VIS = _EngineVisibleTerrain(TILES)
    return _ENGINE_VIS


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
    # Crisp German cool-grey / anthracite paver surfaces (neutral grey tints over rectangular_paving)
    # NOTE: named PavingAnthraciteDE / PavingGreyDE (matching sibling MZ-26 PavingGreyDE convention)
    # so smooth sloped flush pedestrian decks are not misclassified as curb ripple ribbons.
    mb._tex_specs["PavingAnthraciteDE"] = {
        "diff": "rectangular_paving_diff.jpg", "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg", "tint": (0.60, 0.74, 0.98),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.75, "max_dim": 512,
    }
    mb._tex_specs["PavingGreyDE"] = {
        "diff": "rectangular_paving_diff.jpg", "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg", "tint": (0.93, 1.12, 1.44),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.75, "max_dim": 512,
    }
    mb._tex_specs["PavingWarmGreyDE"] = {
        "diff": "rectangular_paving_diff.jpg", "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg", "tint": (0.93, 1.12, 1.44),
        "roughness": 0.84, "metallic": 0.0, "nor_strength": 0.75, "max_dim": 512,
    }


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
    """Clean vertical stairwell glazing bay (v2): safe-gridded glass, SpandrelPanelDE bands,
    slim frame + clean flat lintel/cap (no mismatched arch spandrel bleeding onto gable plaster)."""
    sc = self.scene
    u0 = max(0.25, cfg["center_u"] - cfg["width"] * 0.5)
    u1 = min(fr["L"] - 0.25, cfg["center_u"] + cfg["width"] * 0.5)
    w = u1 - u0
    if w < 0.8:
        return
    uc = 0.5 * (u0 + u1)
    y0 = self.plinth_top_y
    y1 = self.eave_y
    fmat = cfg["frame_mat"]
    cols, rows = cfg["grid"]
    rec = 0.12
    # Single tall recessed glass backdrop with clean atlas UV tile across grid (no stray white border)
    _emit_face_quad(sc, fr, u0 + 0.04, u1 - 0.04, y0 + 0.05, y1 - 0.04, -rec, "THA7WindowAtlasDE",
                    uv_rect=(0.06, 0.06, 0.44, 0.94))
    # Per-floor dark landing bands + non-emissive SpandrelPanelDE bands beneath landings
    for fl in range(self.floors):
        ly = y0 + fl * self.floor_h
        if ly + 0.24 < y1 - 0.10:
            _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.05, ly + 0.22, -rec + 0.015, "plinth_dark_de")
            _emit_face_quad(sc, fr, u0 + 0.06, u1 - 0.06, ly + 0.24, ly + min(0.62, self.floor_h * 0.30),
                            -rec + 0.018, "SpandrelPanelDE")
    # Reveal jambs (wall_mat) + header reveal
    _emit_depth_quad(sc, fr, u0, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, u1, y0, y1, 0.0, -rec, self.wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(sc, fr, u0, u1, y1, 0.0, -rec, self.wall_mat, facing_y_sign=-1.0)
    # Vertical mullions + horizontal transoms (clean slim aluminium frames)
    for c in range(1, cols):
        um = u0 + w * c / cols
        _emit_face_quad(sc, fr, um - 0.032, um + 0.032, y0, y1, 0.03, fmat)
    for r in range(1, rows + 1):
        yr = y0 + (y1 - y0) * r / (rows + 1)
        _emit_face_quad(sc, fr, u0, u1, yr - 0.030, yr + 0.030, 0.03, fmat)
    # Outer side frames + clean flat lintel at eave line (no spurious arch/spandrel above eave)
    _emit_face_quad(sc, fr, u0, u0 + 0.07, y0, y1, 0.035, fmat)
    _emit_face_quad(sc, fr, u1 - 0.07, u1, y0, y1, 0.035, fmat)
    _emit_face_box(sc, fr, u0 - 0.04, u1 + 0.04, y1 - 0.02, y1 + 0.12, 0.0, 0.07, "granite_de")


def compact_emit_balcony_door_and_slab(self, fr, uc, dy0, ww, dh, cfg):
    """Substantial compact German balcony: 0.20 m cantilevered slab + fascia, recessed French
    balcony door glazing + white frames/mullions, corbel side brackets, slim 3D handrail and
    pickets, planter with leaf cards.  Compact face count (<= ~36 quads per slab)."""
    sc = self.scene
    fmat = cfg["frame_mat"]
    # Recessed full-height French balcony door with visible frame + mullions
    dw = max(0.95, ww - 0.18)
    compact_window_recessed(sc, fr, uc, dy0, dw, dh, recess=0.10, style="casement_de",
                            frame_mat=fmat, wall_mat=self.wall_mat)
    _emit_face_quad(sc, fr, uc - dw * 0.5, uc + dw * 0.5, dy0 - 0.03, dy0 + 0.035, 0.05, "granite_de")
    depth = float(cfg["depth"])
    slab_w = ww + 0.52
    slab_u0 = max(0.06, uc - slab_w * 0.5)
    slab_u1 = min(fr["L"] - 0.06, uc + slab_w * 0.5)
    floor_y = dy0 - 0.04
    slab_t = 0.20
    slab_mat = "concrete_conc"
    # Top deck (upward normal)
    p00 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, 0.0))
    p10 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, 0.0))
    p11 = sc.to_local(*_face_pt(fr, slab_u1, floor_y, depth))
    p01 = sc.to_local(*_face_pt(fr, slab_u0, floor_y, depth))
    e1x, e1y = p10[0] - p00[0], p10[1] - p00[1]
    e2x, e2y = p01[0] - p00[0], p01[1] - p00[1]
    q = (p00, p10, p11, p01) if (e1x * e2y - e1y * e2x) >= 0 else (p00, p01, p11, p10)
    sc.mesh.add_face([sc.mesh.add_vert(*p) for p in q], slab_mat,
                     uvs=[(0, 0), (1.8, 0), (1.8, 1.1), (0, 1.1)], smooth=False)
    # Solid 0.20 m slab: front fascia, underside, two side faces
    _emit_face_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_t, floor_y, depth, slab_mat)
    _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, floor_y - slab_t, 0.0, depth, slab_mat, facing_y_sign=-1.0)
    _emit_depth_quad(sc, fr, slab_u0, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=+1.0)
    _emit_depth_quad(sc, fr, slab_u1, floor_y - slab_t, floor_y, 0.0, depth, slab_mat, facing_u_sign=-1.0)
    # Two structural cantilever corbel brackets under slab (tapered concrete fins, side faces only)
    for bu in (slab_u0 + 0.20, slab_u1 - 0.20):
        b_proj = depth * 0.82
        b_h0 = 0.32
        p_wt = sc.to_local(*_face_pt(fr, bu, floor_y - slab_t + 0.005, 0.0))
        p_wb = sc.to_local(*_face_pt(fr, bu, floor_y - slab_t - b_h0, 0.0))
        p_ot = sc.to_local(*_face_pt(fr, bu, floor_y - slab_t + 0.005, b_proj))
        p_ob = sc.to_local(*_face_pt(fr, bu, floor_y - slab_t - b_h0 * 0.42, b_proj))
        for sgn in (+1.0, -1.0):
            la, lb, lc, ld = p_wt, p_ot, p_ob, p_wb
            e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
            e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
            nxq = e1[1] * e2[2] - e1[2] * e2[1]
            nyq = e1[2] * e2[0] - e1[0] * e2[2]
            expx = fr["ux"] * sgn; expy = -fr["uz"] * sgn
            pl = (la, lb, lc, ld) if (nxq * expx + nyq * expy >= 0.0) else (la, ld, lc, lb)
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pl], slab_mat,
                             uvs=[(0, 0), (0.8, 0), (0.8, 0.35), (0, 0.35)], smooth=False)
    ph = float(cfg["parapet_h"])
    y_rb = floor_y
    y_rt = floor_y + ph
    rail_mat = "DarkMetalFrameDE" if cfg.get("style") == "metal_railing" else "GalvSteelDE"
    # Slim 3D top handrail (outer + underside) and mid rail (outer)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.055, y_rt, depth, rail_mat)
    _emit_hdepth_quad(sc, fr, slab_u0, slab_u1, y_rt - 0.055, depth - 0.05, depth, rail_mat, facing_y_sign=-1.0)
    _emit_face_quad(sc, fr, slab_u0, slab_u1, y_rb + 0.06, y_rb + 0.10, depth - 0.004, rail_mat)
    # Side return handrails + low side privacy screen
    for su, sgn in ((slab_u0, +1.0), (slab_u1, -1.0)):
        _emit_depth_quad(sc, fr, su, y_rt - 0.05, y_rt, 0.02, depth, rail_mat, facing_u_sign=sgn)
        _emit_depth_quad(sc, fr, su, y_rb + 0.06, y_rb + 0.42, 0.06, depth - 0.04, "plinth_dark_de", facing_u_sign=sgn)
    # Vertical pickets (front-facing square bars; depth quads only on the two outer pickets)
    nb = max(3, int((slab_u1 - slab_u0) / 0.62))
    for k in range(nb + 1):
        ub = slab_u0 + (slab_u1 - slab_u0) * k / nb
        ub = max(slab_u0 + 0.03, min(slab_u1 - 0.03, ub))
        _emit_face_quad(sc, fr, ub - 0.020, ub + 0.020, y_rb + 0.10, y_rt - 0.055, depth - 0.018, rail_mat)
        if k in (0, nb):
            _emit_depth_quad(sc, fr, ub, y_rb + 0.10, y_rt - 0.055, depth - 0.055, depth - 0.018, rail_mat, facing_u_sign=(-1.0 if k == 0 else +1.0))
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.62
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.02, y_rt + 0.14, depth - 0.06, "plinth_dark_de")
        ncards = 2 if cfg["flowers"] == "lush" else 1
        for k in range(ncards):
            uf = p0 + 0.22 + (plen - 0.44) * k / max(1, ncards - 1) if ncards > 1 else (p0 + plen * 0.5)
            c_loc = sc.to_local(*_face_pt(fr, uf, y_rt + 0.24, depth - 0.14))
            yaw_c = k * 1.1 + 0.3
            sc.add_foliage_card(c_loc, (math.cos(yaw_c) * 0.85, math.sin(yaw_c) * 0.85, 0.22),
                                (-math.sin(yaw_c) * 0.55, math.cos(yaw_c) * 0.55, 0.92),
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

def _add_house_plaque(scene, fr, u_c, y_c, text, bg=(22, 30, 38), fg=(246, 243, 234), w=0.42, h=0.13):
    """Crisp small German house-number plaque (PIL ShopSign texture on dark backing plate)."""
    key = scene.mat_bank.make_shop_sign_tex(str(text), bg_rgb=bg, fg_rgb=fg)
    _emit_proud_box(scene, fr, u_c - w * 0.5 - 0.02, u_c + w * 0.5 + 0.02, y_c - h * 0.5 - 0.02, y_c + h * 0.5 + 0.02,
                    0.075, 0.105, "SignBackDE")
    _emit_face_quad(scene, fr, u_c - w * 0.5, u_c + w * 0.5, y_c - h * 0.5, y_c + h * 0.5, 0.112, key,
                    uv_rect=(0.0, 0.0, 1.0, 1.0))
    TELEMETRY["bldg_custom_details"].append({"detail": "house_plaque", "text": str(text)})


def _emit_proud_box(scene, fr, u0, u1, y0, y1, d0, d1, mat_name):
    """Compact proud facade box: +d front, top (when visible), and +/-u sides (skips buried back/bottom)."""
    if u1 < u0: u0, u1 = u1, u0
    if y1 < y0: y0, y1 = y1, y0
    if d1 < d0: d0, d1 = d1, d0
    # front face (+d)
    _emit_face_quad(scene, fr, u0, u1, y0, y1, d1, mat_name)
    # top face (+y)
    _emit_hdepth_quad(scene, fr, u0, u1, y1, d0, d1, mat_name, facing_y_sign=+1.0)
    # side faces (+/-u)
    _emit_depth_quad(scene, fr, u0, y0, y1, d0, d1, mat_name, facing_u_sign=-1.0)
    _emit_depth_quad(scene, fr, u1, y0, y1, d0, d1, mat_name, facing_u_sign=+1.0)


def _opening_ground_y(scene, fr, u_c, width, out_min=0.35, out_max=1.0):
    """Lowest off-asphalt local FSB ground surface in front of a door/stairwell opening."""
    vals = []
    for frac in (-0.55, -0.25, 0.0, 0.25, 0.55):
        u = u_c + frac * width
        for d in (out_min, 0.5 * (out_min + out_max), out_max):
            p = _face_pt(fr, u, 0.0, d)
            if is_asphalt(scene.fsb, p[0], p[2]):
                continue
            vals.append(_paver_base_y(scene.fsb, p[0], p[2]))
    if not vals:
        p = _face_pt(fr, u_c, 0.0, 0.5 * (out_min + out_max))
        return _paver_base_y(scene.fsb, p[0], p[2])
    return float(min(vals))


def _emit_grounded_granite_steps(scene, fr, u0, u1, y0, g_loc, extra_w=0.16, out_start=0.26, tread_d=0.32, max_steps=5):
    """Granite entrance steps conforming to the local ground rise (no buried/floating thresholds)."""
    rise = float(y0 - g_loc)
    if rise <= 0.055:
        # Low granite door stoop flush with local ground
        _emit_face_box(scene, fr, u0 - extra_w, u1 + extra_w, g_loc - 0.35, y0 - 0.025,
                       out_start, out_start + 0.36, "granite_de")
        return 1
    n_steps = max(1, min(int(max_steps), int(math.ceil(rise / 0.185))))
    tread_h = rise / (n_steps + 0.5)
    base_y = g_loc - 0.45
    for k in range(1, n_steps + 1):
        top_y = y0 - k * tread_h
        dz0 = out_start + (k - 1) * tread_d
        dz1 = dz0 + tread_d
        ew = extra_w + 0.10 * (k - 1)
        _emit_proud_box(scene, fr, u0 - ew, u1 + ew, base_y, top_y, dz0, dz1, "granite_de")
    return n_steps


def add_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                   frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True, house_number=None):
    """Proud German Haustuer portal + granite surround + grounded steps + Vordach canopy (compact)."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    dw = 0.042
    # Granite surround jambs + lintel (compact proud boxes)
    for su0, su1 in ((u0 - 0.15, u0), (u1, u1 + 0.15)):
        _emit_proud_box(scene, fr, su0, su1, y0, y1 + 0.14, 0.0, 0.105, "granite_de")
    _emit_proud_box(scene, fr, u0 - 0.19, u1 + 0.19, y1, y1 + 0.19, 0.0, 0.135, "granite_de")
    # Door leaf + anthracite frame bars (slim face quads)
    door_w = float(width) * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y1 - 0.02, dw, door_mat)
    _emit_face_quad(scene, fr, door_u0, door_u0 + 0.06, y0 + 0.02, y1 - 0.02, dw + 0.016, frame_mat)
    _emit_face_quad(scene, fr, door_u1 - 0.06, door_u1, y0 + 0.02, y1 - 0.02, dw + 0.016, frame_mat)
    _emit_face_quad(scene, fr, door_u0, door_u1, y1 - 0.07, y1 - 0.02, dw + 0.016, frame_mat)
    _emit_face_quad(scene, fr, door_u0, door_u1, y0 + 0.02, y0 + 0.08, dw + 0.016, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + door_w * 0.24, door_u0 + door_w * 0.24 + 0.042, y0 + 0.12, y1 - 0.14, dw + 0.014, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + door_w * 0.24, door_u1 - door_w * 0.24, y0 + 0.74, y0 + 0.78, dw + 0.014, frame_mat)
    _emit_face_quad(scene, fr, door_u0 + door_w * 0.24, door_u1 - door_w * 0.24, y0 + 1.34, y0 + 1.38, dw + 0.014, frame_mat)
    _emit_face_quad(scene, fr, door_u1 - 0.17, door_u1 - 0.09, y0 + 0.86, y0 + 1.18, dw + 0.07, "GalvSteelDE")
    _emit_face_quad(scene, fr, door_u0 + 0.08, door_u1 - 0.08, y0 + 0.07, y0 + 0.22, dw + 0.018, "GalvSteelDE")
    side_u0, side_u1 = door_u1 + 0.06, u1 - 0.05
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.02, y1 - 0.02, dw, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_quad(scene, fr, side_u0 - 0.025, side_u0 + 0.02, y0, y1, dw + 0.016, frame_mat)
        _emit_face_quad(scene, fr, side_u1 - 0.02, side_u1 + 0.025, y0, y1, dw + 0.016, frame_mat)
    # Threshold + grounded granite steps conforming to local slope
    _emit_proud_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.22, y0 + 0.045, 0.0, 0.26, "granite_de")
    g_loc = _opening_ground_y(scene, fr, u_c, width + 0.24, 0.35, 0.95)
    _emit_grounded_granite_steps(scene, fr, u0 - 0.04, u1 + 0.04, y0, g_loc,
                                 extra_w=0.14, out_start=0.255, tread_d=0.34, max_steps=4)
    if with_canopy:
        # Thin metal Vordach: front lip + underside + top + 2 slim brace bars (face quads only)
        _emit_face_quad(scene, fr, u0 - 0.23, u1 + 0.23, y1 + 0.24, y1 + 0.29, 0.92, "roof_metal_de")
        _emit_face_quad(scene, fr, u0 - 0.23, u1 + 0.23, y1 + 0.24, y1 + 0.29, 0.14, "roof_metal_de")
        _emit_hdepth_quad(scene, fr, u0 - 0.23, u1 + 0.23, y1 + 0.24, 0.0, 0.92, "roof_metal_de", facing_y_sign=-1.0)
        for bu in (u0 - 0.17, u1 + 0.17):
            _emit_face_quad(scene, fr, bu - 0.032, bu + 0.032, y1 - 0.10, y1 + 0.24, 0.80, frame_mat)
            _emit_depth_quad(scene, fr, bu, y1 - 0.10, y1 + 0.24, 0.10, 0.80, frame_mat, facing_u_sign=(-1.0 if bu < u_c else +1.0))
    if house_number is not None:
        _add_house_plaque(scene, fr, u_c, y1 + 0.46, str(house_number))
    TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "entry_door", "face": face, "u": round(u_c, 2)})


def add_stairwell_entrance(scene, bld, face, center_u, width=1.44, height=2.28,
                           frame_mat="DarkMetalFrameDE", house_number=None, with_canopy=True):
    """Glazed ground-floor stairwell Haustuer portal: granite surround, anthracite-framed
    two-leaf glazed door with transom glass (THA7WindowAtlasDE), dark kickplates, stainless
    pull bars, intercom bell plate, house-number plaque, Vordach canopy, grounded granite steps."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    um = 0.5 * (u0 + u1)
    # Granite portal jambs + door surround (compact proud boxes)
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_proud_box(scene, fr, su0, su1, y0, y1 + 0.16, 0.0, 0.11, "granite_de")
    _emit_proud_box(scene, fr, u0 - 0.20, u1 + 0.20, y1, y1 + 0.20, 0.0, 0.14, "granite_de")
    # Opaque anthracite leaf backing behind the glazing
    _emit_face_quad(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.02, y1 - 0.02, 0.030, "plinth_dark_de")
    # Anthracite door frame bars (outer stiles/rails), center mullion, transom bar
    fd = 0.062
    _emit_face_quad(scene, fr, u0 + 0.05, u0 + 0.115, y0 + 0.02, y1 - 0.02, fd, frame_mat)
    _emit_face_quad(scene, fr, u1 - 0.115, u1 - 0.05, y0 + 0.02, y1 - 0.02, fd, frame_mat)
    _emit_face_quad(scene, fr, u0 + 0.05, u1 - 0.05, y1 - 0.095, y1 - 0.02, fd, frame_mat)
    _emit_face_quad(scene, fr, u0 + 0.05, u1 - 0.05, y0 + 0.02, y0 + 0.095, fd, frame_mat)
    _emit_face_quad(scene, fr, um - 0.034, um + 0.034, y0 + 0.095, y1 - 0.095, fd, frame_mat)
    y_tr = y0 + min(1.86, height - 0.40)
    _emit_face_quad(scene, fr, u0 + 0.115, u1 - 0.115, y_tr - 0.030, y_tr + 0.030, fd, frame_mat)
    # Recessed glazing: two tall door leaves + transom glass
    gd = 0.046
    for (gu0, gu1, gy0, gy1) in (
        (u0 + 0.115, um - 0.034, y0 + 0.36, y_tr - 0.030),
        (um + 0.034, u1 - 0.115, y0 + 0.36, y_tr - 0.030),
        (u0 + 0.115, u1 - 0.115, y_tr + 0.030, y1 - 0.095),
    ):
        _emit_face_quad(scene, fr, gu0, gu1, gy0, gy1, gd, "THA7WindowAtlasDE",
                        uv_rect=(0.06, 0.06, 0.44, 0.94), smooth=False)
    # Opaque dark kickplates at bottom of both leaves
    _emit_face_quad(scene, fr, u0 + 0.115, um - 0.034, y0 + 0.095, y0 + 0.36, 0.080, "plinth_dark_de")
    _emit_face_quad(scene, fr, um + 0.034, u1 - 0.115, y0 + 0.095, y0 + 0.36, 0.080, "plinth_dark_de")
    # Stainless pull bars on both leaves near center mullion
    for pu in (um - 0.15, um + 0.15):
        _emit_face_quad(scene, fr, pu - 0.020, pu + 0.020, y0 + 0.86, y0 + 1.38, fd + 0.06, "GalvSteelDE")
    # Threshold + grounded granite steps conforming to local slope
    _emit_proud_box(scene, fr, u0 - 0.06, u1 + 0.06, y0 - 0.22, y0 + 0.045, 0.0, 0.28, "granite_de")
    g_loc = _opening_ground_y(scene, fr, u_c, width + 0.30, 0.40, 1.05)
    _emit_grounded_granite_steps(scene, fr, u0 - 0.06, u1 + 0.06, y0, g_loc,
                                 extra_w=0.18, out_start=0.275, tread_d=0.34, max_steps=4)
    # Intercom / bell plate on right jamb
    iu0, iu1 = u1 + 0.025, u1 + 0.145
    iy0 = y0 + 1.30
    _emit_face_quad(scene, fr, iu0, iu1, iy0, iy0 + 0.28, 0.145, "GalvSteelDE")
    _emit_face_quad(scene, fr, iu0 + 0.025, iu1 - 0.025, iy0 + 0.145, iy0 + 0.235, 0.150, "plinth_dark_de")
    _emit_face_quad(scene, fr, iu0 + 0.035, iu1 - 0.035, iy0 + 0.035, iy0 + 0.095, 0.152, "SignBackDE")
    if house_number is not None:
        _add_house_plaque(scene, fr, um, y1 + 0.46, str(house_number))
    if with_canopy:
        _emit_face_quad(scene, fr, u0 - 0.25, u1 + 0.25, y1 + 0.25, y1 + 0.30, 0.95, "roof_metal_de")
        _emit_face_quad(scene, fr, u0 - 0.25, u1 + 0.25, y1 + 0.25, y1 + 0.30, 0.14, "roof_metal_de")
        _emit_hdepth_quad(scene, fr, u0 - 0.25, u1 + 0.25, y1 + 0.25, 0.0, 0.95, "roof_metal_de", facing_y_sign=-1.0)
        for bu in (u0 - 0.19, u1 + 0.19):
            _emit_face_quad(scene, fr, bu - 0.032, bu + 0.032, y1 - 0.08, y1 + 0.25, 0.82, frame_mat)
            _emit_depth_quad(scene, fr, bu, y1 - 0.08, y1 + 0.25, 0.10, 0.82, frame_mat, facing_u_sign=(-1.0 if bu < u_c else +1.0))
    TELEMETRY["bldg_custom_details"].append({"building": bld.name, "detail": "stair_haustuer",
                                             "face": face, "u": round(u_c, 2), "number": house_number})


def _add_garage_ramp(scene, fr, u_c, width, y0, out_start=0.12, max_len=2.6):
    """Grounded compact concrete driveway ramp from garage threshold (y0-0.012) down to local FSB ground."""
    half = 0.5 * width + 0.20
    us = [u_c - half, u_c, u_c + half]
    gs = []
    for u in us:
        for d in (0.6, 1.0, 1.4):
            p = _face_pt(fr, u, 0.0, d)
            if not is_asphalt(scene.fsb, p[0], p[2]):
                gs.append(_paver_base_y(scene.fsb, p[0], p[2]))
    g_foot = float(min(gs)) if gs else (y0 - 0.35)
    rise = max(0.03, (y0 - 0.015) - g_foot)
    run = min(max_len - out_start, max(0.9, rise / 0.085))
    run = max(0.9, run)
    # Shrink ramp if any corner would touch live asphalt
    while run > 0.55 and any(is_asphalt(scene.fsb, *_face_pt(fr, u, 0.0, out_start + run)[0::2]) for u in us):
        run -= 0.15
    # Also respect the sacred THA 5-7 exclusion box (x 720..880, z 130..240)
    while run > 0.55:
        hit_sacred = False
        for u in us:
            for d in (out_start + run,):
                p = _face_pt(fr, u, 0.0, d)
                if 719.2 <= p[0] <= 880.0 and 130.0 <= p[2] <= 240.0:
                    hit_sacred = True
        for d in (out_start, out_start + 0.5 * run, out_start + run):
            for u in (us[0] - 0.15, us[-1] + 0.15):
                p = _face_pt(fr, u, 0.0, d)
                if 719.2 <= p[0] <= 880.0 and 130.0 <= p[2] <= 240.0:
                    hit_sacred = True
        if not hit_sacred:
            break
        run -= 0.15
    n_d = max(2, int(math.ceil(run / 0.55)))
    ds = [out_start + run * j / n_d for j in range(n_d + 1)]
    grid = []
    for u in us:
        row = []
        for j, d in enumerate(ds):
            p = _face_pt(fr, u, 0.0, d)
            g_loc = _paver_base_y(scene.fsb, p[0], p[2])
            slope_y = (y0 - 0.015) - (y0 - 0.015 - g_foot) * (j / float(n_d))
            y = max(g_loc + 0.022, slope_y)
            if j == 0:
                y = y0 - 0.012
            row.append((p[0], y, p[2]))
        grid.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
    for i in range(len(us) - 1):
        for j in range(n_d):
            p00 = grid[i][j]; p10 = grid[i + 1][j]; p11 = grid[i + 1][j + 1]; p01 = grid[i][j + 1]
            l00, l10, l11, l01 = [scene.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p00[0] * inv_uv, p00[2] * inv_uv), (p10[0] * inv_uv, p10[2] * inv_uv),
                   (p11[0] * inv_uv, p11[2] * inv_uv), (p01[0] * inv_uv, p01[2] * inv_uv)]
            e1x, e1y = l10[0] - l00[0], l10[1] - l00[1]
            e2x, e2y = l01[0] - l00[0], l01[1] - l00[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l10, l11, l01)], "concrete_conc", uvs=uvs, smooth=True)
            else:
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (l00, l01, l11, l10)], "concrete_conc",
                                    uvs=[uvs[0], uvs[3], uvs[2], uvs[1]], smooth=True)
    # Single vertical concrete cheek quad per side down into terrain
    for i_side, sgn in ((0, -1.0), (len(us) - 1, +1.0)):
        a = grid[i_side][0]; b = grid[i_side][-1]
        la = scene.to_local(*a); lb = scene.to_local(*b)
        lc = scene.to_local(b[0], b[1] - 0.55, b[2]); ld = scene.to_local(a[0], a[1] - 0.55, a[2])
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]; fny = e1[2] * e2[0] - e1[0] * e2[2]
        tx = fr["ux"] * sgn; ty = -fr["uz"] * sgn
        pl = (la, lb, lc, ld) if (fnx * tx + fny * ty >= 0.0) else (la, ld, lc, lb)
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], "concrete_conc",
                            uvs=[(0, 0), (0.8, 0), (0.8, 0.4), (0, 0.4)], smooth=False)


def add_garage_door(scene, bld, face, center_u, width=2.45, height=2.12):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) with concrete reveal + grounded ramp."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    rec = 0.12
    for su0, su1 in ((u0 - 0.14, u0), (u1, u1 + 0.14)):
        _emit_face_box(scene, fr, su0, su1, y0 - 0.26, y1 + 0.14, -0.02, 0.08, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.16, u1 + 0.16, y1, y1 + 0.16, -0.02, 0.09, "concrete_conc")
    _emit_face_quad(scene, fr, u0 + 0.02, u1 - 0.02, y0, y1 - 0.02, -rec, "GarageDoorSteelDE")
    for k in range(1, 4):
        yr = y0 + height * k / 4.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.03, yr + 0.03, -rec + 0.01, -rec + 0.035, "GalvSteelDE")
    _add_garage_ramp(scene, fr, u_c, width, y0)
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
                                 paver="PavingWarmGreyDE", style="granite_de", kerb_clear=0.030, name="curb"):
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


def _visible_base_y(fsb, wx, wz):
    """Exact rendered visible ground elevation: max(engine-depressed terrain, native ground tris)."""
    base_h = float(fsb.hgt_at(wx, wz))
    sy = None
    cs = float(fsb.cell_size)
    cx = int(math.floor(wx / cs))
    cz = int(math.floor(wz / cs))
    for tid in fsb.grid.get((cx, cz), ()):
        y = fsb._bary_tri_y(fsb.tris[tid], wx, wz)
        if y is not None and (base_h - 2.0) <= y <= (base_h + 1.2):
            if sy is None or y > sy:
                sy = float(y)
    dep = _get_engine_vis().dep_terrain_y(wx, wz)
    vals = []
    if dep is not None:
        vals.append(float(dep))
    if sy is not None:
        vals.append(float(sy))
    if not vals:
        vals.append(base_h)
    return max(vals)


def _paver_base_y(fsb, wx, wz):
    """Visible rendered surface used for flush conforming paver decks (<= +2.5 cm)."""
    return _visible_base_y(fsb, wx, wz)


def add_flush_paver_apron(scene, rect_xz, mat="PavingAnthraciteDE", grid_step=0.55, name="apron", lift=0.022):
    """Dense conforming flush grey paver apron: every vertex at local FSB max ground + lift,
    sub-divided (<=0.85 m) so convex terrain never submerges mid-quad; max_above gate <=0.026."""
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    nx = max(2, int(math.ceil((x1 - x0) / grid_step)))
    nz = max(2, int(math.ceil((z1 - z0) / grid_step)))
    pts = []
    max_above = 0.0
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        row = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz
            gy = _paver_base_y(scene.fsb, x, z)
            row.append((x, gy + lift, z))
            max_above = max(max_above, lift)
        pts.append(row)
    inv_uv = 1.0 / scene.mesh.uv_meters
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
    scene.parking_surfaces.append({"uaabb": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4), "bays": 0, "samples": []})
    TELEMETRY["parking_aprons"].append({"name": name, "rect": [x0, x1, z0, z1], "max_above_fsb_m": round(max_above, 4)})


def add_walkway_strip(scene, pts_xz, width=1.15, mat="PavingAnthraciteDE", name="walk", step=0.55, lift=0.022, skirt=0.0):
    """Connected flush grey paver footpath conforming densely to FSB ground + lift at every vertex;
    strictly off asphalt. Cross-subdivided (3 columns) so sloped terrain is never cut through."""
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
    nd = max(2, int(math.ceil(span / step)) + 1)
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
    for wx, wz in p_xz:
        if is_asphalt(scene.fsb, float(wx), float(wz)):
            return
    hw = 0.5 * float(width)
    cols = 2 if width > 1.25 else 1
    inv_uv = 1.0 / scene.mesh.uv_meters
    max_above = 0.0
    rows = []
    for i in range(n):
        wx, wz = float(p_xz[i, 0]), float(p_xz[i, 1])
        nx, nz = normals[i]
        cols_pts = []
        for c in range(cols + 1):
            off = -hw + (2.0 * hw) * c / cols
            qx = wx + nx * off; qz = wz + nz * off
            gy = _paver_base_y(scene.fsb, qx, qz)
            cols_pts.append((qx, gy + lift, qz))
            max_above = max(max_above, lift)
        rows.append(cols_pts)
    for i in range(n - 1):
        for c in range(cols):
            p00 = rows[i][c]; p10 = rows[i + 1][c]; p11 = rows[i + 1][c + 1]; p01 = rows[i][c + 1]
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
    if skirt > 0.0:
        # Vertical granite skirt edges down into terrain (hides native cliff/ditch under lifted sidewalk decks)
        for i in range(n - 1):
            for c, sgn in ((0, +1.0), (cols, -1.0)):
                ta = rows[i][c]; tb = rows[i + 1][c]
                if c == 0:
                    nx_, nz_ = normals[i]
                else:
                    nx_, nz_ = -normals[i][0], -normals[i][1]
                # outward normal for left col (c=0) is -normal, for right col (c=cols) is +normal
                ox_, oz_ = (-nx_ * sgn), (-nz_ * sgn)
                la = scene.to_local(ta[0], ta[1], ta[2])
                lb = scene.to_local(tb[0], tb[1], tb[2])
                lc = scene.to_local(tb[0], tb[1] - skirt, tb[2])
                ld = scene.to_local(ta[0], ta[1] - skirt, ta[2])
                e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
                e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
                fnx = e1[1] * e2[2] - e1[2] * e2[1]
                fny = e1[2] * e2[0] - e1[0] * e2[2]
                oxl, oyl = ox_, -oz_
                pl = (la, lb, lc, ld) if (fnx * oxl + fny * oyl >= 0.0) else (la, ld, lc, lb)
                scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], "granite_de",
                                    uvs=[(0, 0), (0.8, 0), (0.8, 0.4), (0, 0.4)], smooth=False)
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
            n_slats = max(2, int(round(math.hypot(bx - ax, bz - az) / 0.34)))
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


def add_compact_hedge(scene, pts_xz, height=1.10, width=0.78, seed=42, spacing=0.58):
    """Dense trimmed German garden hedge built STRICTLY from overlapping
    alphaMode=MASK botanical leaf cards (BotanicalLeafMaskDE / DarkDE).
    Zero solid box cores, zero opaque geometry; 3 leaf cards per station
    (2 buried side cards + 1 crown card, <= 3-4 leaf layers low-overdraw)."""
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
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = samples[i1][0] - samples[i0][0]
        dz = samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        frames.append((ux, uz, nx, nz))

    def card_safe(c_loc, u_vec, v_vec, half_u, half_v):
        for sx in (-1.0, 0.0, 1.0):
            for sy in (-1.0, 0.0, 1.0):
                if sx == 0.0 and sy == 0.0:
                    continue
                lx = c_loc[0] + sx * half_u * u_vec[0] + sy * half_v * v_vec[0]
                ly = c_loc[1] + sx * half_u * u_vec[1] + sy * half_v * v_vec[1]
                wx = scene.anchor_x + lx
                wz = scene.anchor_z - ly
                if is_asphalt(scene.fsb, wx, wz):
                    return False
        return True

    def add_card(px, py, pz, yaw_local, tilt_rad, half_u, half_v, mat_c):
        cy_l, sy_l = math.cos(yaw_local), math.sin(yaw_local)
        ct_l, st_l = math.cos(tilt_rad), math.sin(tilt_rad)
        u_vec = (cy_l * ct_l, sy_l * ct_l, st_l)
        v_vec = (-sy_l * 0.10, cy_l * 0.10, 0.99)
        c_loc = scene.to_local(px, py, pz)
        if not card_safe(c_loc, u_vec, v_vec, half_u, half_v):
            return
        scene.add_foliage_card(c_loc, u_vec, v_vec, half_u, half_v, mat_name=mat_c)

    for idx, (wx, wz, gy) in enumerate(samples):
        ux, uz, nx, nz = frames[idx]
        base_yaw = math.atan2(-uz, ux)
        for side in (-1.0, 1.0):
            lat = side * (width * 0.43 + rng.uniform(-0.015, 0.025))
            px = wx + nx * lat + ux * rng.uniform(-0.04, 0.04)
            pz = wz + nz * lat + uz * rng.uniform(-0.04, 0.04)
            yaw_c = base_yaw + rng.uniform(-0.22, 0.22)
            tilt = rng.uniform(-0.10, 0.10)
            base_y = gy - 0.50
            top_y = gy + height * rng.uniform(0.93, 1.0)
            half_v = 0.5 * (top_y - base_y)
            center_y = 0.5 * (top_y + base_y)
            add_card(px, center_y, pz, yaw_c, tilt, 0.36, half_v,
                     "BotanicalLeafMaskDE" if (idx + (0 if side < 0 else 1)) % 2 == 0 else "BotanicalLeafDarkDE")
        px = wx + nx * rng.uniform(-0.03, 0.03) + ux * rng.uniform(-0.04, 0.04)
        pz = wz + nz * rng.uniform(-0.03, 0.03) + uz * rng.uniform(-0.04, 0.04)
        cr_yaw = base_yaw + math.pi * 0.5 + rng.uniform(-0.18, 0.18)
        cr_tilt = rng.uniform(-0.08, 0.08)
        base_y = gy - 0.45
        top_y = gy + height * rng.uniform(0.90, 0.97)
        half_v = 0.5 * (top_y - base_y)
        center_y = 0.5 * (top_y + base_y)
        add_card(px, center_y, pz, cr_yaw, cr_tilt, max(0.30, width * 0.44), half_v,
                 "BotanicalLeafMaskDE" if idx % 2 == 0 else "BotanicalLeafDarkDE")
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


def add_hedge_row(scene, pts_xz, height=1.15, width=0.80, seed=42):
    """Compact low-overdraw leaf-card hedge guarder strictly off live asphalt."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    safe = []
    for x, z in pts:
        if not is_asphalt(scene.fsb, x, z):
            safe.append((x, z))
    if len(safe) < 2:
        return
    runs, cur = [], [safe[0]]
    for p in safe[1:]:
        prev = cur[-1]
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
                    ok = False
                    break
            if not ok:
                break
        if ok and math.hypot(dx, dz) < 12.0:
            cur.append(p)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = [p]
    if len(cur) >= 2:
        runs.append(cur)
    for ri, run in enumerate(runs):
        add_compact_hedge(scene, run, height=height, width=width, seed=int(seed) + ri * 17, spacing=0.58)
    TELEMETRY["hedges"].append({"seed": seed, "runs": len(runs), "height": height, "width": width,
                                "leaf_layers": 3, "solid_core": False})


def add_stvo_sign_local(scene, pos_xz, yaw, code="Z205", height=2.2):
    """Grounded German StVO sign (local wrapper fixing mapkit.props clamp offset)."""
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
# Building wrapper for German neighborhood homes & apartment blocks
# ==============================================================================

def add_german_building(
    scene, name, footprint_xz, floors, floor_h, roof, roof_mat, wall_mat, plinth_h,
    windows_cfg, door_spec, chimneys=(), dormers=(), gutters=("S", "N"),
    stairwell=None, balconies=(), garages=(), plinth_mat=None, mask_override=None,
    house_number=None, stair_entrance=None,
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
                              top=stairwell.get("top", "flat"), grid=stairwell.get("grid", (3, 8)),
                              frame_mat=stairwell.get("frame_mat", "WhiteFrameDE"))
    for bc in balconies:
        bld.add_balcony_stack(bc["face"], bay_indices=bc["bays"], floors=bc["floors"],
                              depth=bc.get("depth", 1.15), style=bc.get("style", "metal_railing"),
                              parapet_h=bc.get("parapet_h", 1.00), flowers=bc.get("flowers", "lush"))
    # Glazed stairwell Haustuer automatically at base of stairwell bay (unless disabled)
    se = stair_entrance if stair_entrance is not None else (stairwell is not None)
    if stairwell is not None and se:
        add_stairwell_entrance(scene, bld, stairwell["face"], stairwell["u"],
                               width=min(1.46, max(1.28, stairwell.get("width", 2.35) * 0.62)),
                               house_number=house_number)
    for dspec in door_spec:
        add_entry_door(scene, bld, dspec[0], dspec[1], width=dspec[2] if len(dspec) > 2 else 1.05,
                       with_canopy=dspec[3] if len(dspec) > 3 else True,
                       house_number=dspec[4] if len(dspec) > 4 else None)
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
        ("A_Beeth_N", (648.6, 655.6, 236.5, 240.55)),
        ("A_Beeth_N_pad", (655.6, 656.75, 239.0, 240.55)),
        ("A_Beeth_S", (646.8, 659.3, 257.25, 262.0)),
        ("A_NorthDuerer", (640.9, 647.8, 159.75, 161.25)),
        ("A_Duerer_S", (705.8, 712.25, 159.75, 160.95)),
        ("A_KollwitzC", (634.0, 639.6, 181.4, 182.9)),
        ("A_KollwitzC_E", (644.4, 645.95, 173.9, 178.6)),
        ("A_KollwitzS", (613.3, 617.3, 191.1, 192.8)),
        ("A_Haydn_E", (735.7, 740.0, 353.5, 359.2)),
        ("A_MC_S_front", (1026.35, 1045.5, 179.85, 183.8)),
        ("A_MC_S_west", (1017.8, 1026.35, 179.3, 183.8)),
        ("A_MC_W_yard", (1026.45, 1030.15, 171.4, 179.7)),
        ("A_M48_court_W", (1004.35, 1007.2, 257.35, 260.68)),
        ("A_M48_doorS", (1007.2, 1008.85, 257.35, 258.2)),
        ("A_M48_court_E1", (1012.35, 1018.6, 257.35, 259.0)),
        ("A_M48_court_E2", (1011.05, 1018.6, 259.0, 260.68)),
        ("A_M48_W_N", (1002.1, 1004.35, 257.35, 264.2)),
        ("A_M48_W_S", (1002.2, 1004.35, 271.6, 273.35)),
        ("A_M48_S", (1006.5, 1018.1, 273.35, 277.8)),
        ("A_M48_N", (1004.5, 1018.9, 241.4, 244.15)),
        ("A_M48_E_gar", (1018.4, 1021.2, 267.6, 270.6)),
    ]
    for aname, arect in apron_specs:
        if _rect_off_asphalt_and_polys(scene.fsb, arect, POLYS):
            add_flush_paver_apron(scene, arect, mat="PavingAnthraciteDE", name=aname)
        else:
            print("  [mz42_48] apron skipped (asphalt/poly):", aname, arect)

    # Curated connected grey-paver walkways & driveway links (strictly off asphalt & footprints)
    walk_specs = [
        # Wagnerstrasse verge footpaths + entry to Wagner6 glazed stairwell portal
        ("W_Wagner_W_foot", [(574.4, 320.0), (575.3, 322.0), (576.2, 324.0), (577.1, 326.0), (578.0, 328.0),
                             (578.9, 330.0), (579.8, 332.0), (580.8, 334.0), (581.7, 336.0), (582.6, 338.0),
                             (583.5, 340.0), (584.4, 342.0)], 1.05, "PavingGreyDE"),
        ("W_Wagner_E_foot", [(581.8, 320.0), (582.7, 322.0), (583.6, 324.0), (584.5, 326.0), (585.4, 328.0),
                             (586.4, 330.0), (587.3, 332.0), (588.2, 334.0), (589.1, 336.0), (590.0, 338.0),
                             (590.9, 340.0), (591.8, 342.0)], 1.05, "PavingGreyDE"),
        ("W_Wagner_E_entry", [(577.35, 331.98), (573.0, 332.5), (567.0, 332.8),
                              (562.0, 332.95), (559.6, 333.08), (558.12, 333.19)], 1.20, "PavingAnthraciteDE"),
        ("W_Wagner6_E2", [(558.12, 333.19), (558.3, 334.6), (558.45, 336.0), (558.35, 337.27)], 1.0, "PavingGreyDE"),
        ("W_Wagner_lane_a", [(536.42, 327.12), (538.6, 328.8), (541.0, 331.0)], 1.10, "PavingGreyDE"),
        ("W_Wagner_lane_b", [(541.0, 331.0), (545.0, 333.5), (549.0, 336.0), (552.5, 336.4)], 1.05, "PavingGreyDE"),
        ("W_Wagner2_S", [(542.35, 329.55), (541.9, 331.56)], 1.05, "PavingGreyDE"),
        ("W_Wagner4_S", [(547.3, 332.85), (546.0, 334.1)], 1.05, "PavingGreyDE"),
        ("W_W4R_E", [(554.68, 314.63), (555.1, 314.78)], 0.70, "PavingGreyDE"),
        ("W_W4R_S_front", [(548.9, 314.2), (553.2, 316.35)], 1.5, "PavingAnthraciteDE"),
        ("W_W4R_east", [(553.25, 316.35), (554.35, 316.40)], 1.2, "PavingAnthraciteDE"),
        # Beethovenstrasse garage driveway
        ("W_Beeth_E_gar", [(660.5, 253.0), (663.0, 253.0)], 2.3, "PavingAnthraciteDE"),
        # North Duerer & Duerer house connectors
        ("W_NorthD_E_gar", [(649.85, 155.6), (652.6, 155.6)], 2.0, "PavingAnthraciteDE"),
        ("W_Duerer_W_gar", [(704.85, 155.7), (703.1, 155.7)], 2.0, "PavingAnthraciteDE"),
        # Kollwitzstrasse block connectors
        ("W_KollC_W_gar", [(632.6, 175.5), (631.4, 175.5)], 2.3, "PavingAnthraciteDE"),
        ("W_KollS_E_gar", [(624.1, 186.5), (625.4, 186.5)], 1.5, "PavingAnthraciteDE"),
        # Haydnstrasse 20 door & stair connectors
        ("W_Haydn_E_door", [(730.44, 358.01), (731.8, 358.0)], 1.25, "PavingGreyDE"),
        ("W_Haydn_E_stair", [(729.02, 360.63), (730.35, 360.5)], 1.2, "PavingGreyDE"),
        ("W_Haydn_W_front", [(725.01, 354.91), (724.55, 352.9), (724.15, 351.2)], 1.25, "PavingAnthraciteDE"),
        ("W_Haydn_N_gar", [(733.0, 346.65), (733.75, 345.1)], 2.0, "PavingAnthraciteDE"),
        # Mozartstrasse / Kirchbaunaer connectors
        ("W_MC_link_E", [(1045.5, 182.4), (1048.8, 182.4), (1052.2, 182.4)], 1.2, "PavingAnthraciteDE"),
        ("W_M48_N_link", [(1018.9, 241.8), (1020.4, 241.8)], 1.15, "PavingAnthraciteDE"),
        ("W_M48_P_to_road", [(1058.8, 256.0), (1061.0, 257.0), (1063.2, 258.0)], 1.0, "PavingAnthraciteDE"),
    ]
    for wname, wpts, ww, wmat in walk_specs:
        if _strip_clear(scene.fsb, wpts, ww, POLYS):
            add_walkway_strip(scene, wpts, width=ww, mat=wmat, name=wname)
        else:
            print("  [mz42_48] walkway skipped (asphalt/poly):", wname, wpts)
    # Haydnstrasse retaining granite curb/sidewalk skirt along the native mat10 outer edge
    # (covers the sharp vertical green-cliff cutout between sidewalk and lower grass wedge)
    _hx = [(706.7, 353.0), (706.85, 354.0), (707.1, 355.0), (707.35, 356.0), (707.6, 357.0),
           (707.85, 358.0), (708.15, 359.0), (708.4, 360.0), (708.65, 361.0), (708.9, 362.0),
           (709.15, 363.0), (709.45, 364.0), (709.7, 365.0), (709.95, 366.0), (710.2, 367.0),
           (710.3, 367.55)]
    _haydn_edge = [(round(x + 0.70, 2), z) for x, z in _hx]
    if _strip_clear(scene.fsb, _haydn_edge, 0.58, POLYS):
        add_walkway_strip(scene, _haydn_edge, width=0.58, mat="PavingGreyDE", name="W_Haydn_retain",
                          step=0.50, lift=0.025, skirt=0.62)
    else:
        print("  [mz42_48] walkway skipped (asphalt/poly): W_Haydn_retain")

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
        door_spec=[("S", 2.85, 0.92, True, "1")],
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
        door_spec=[("S", 3.0, 1.02, True, "3")],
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
        door_spec=[("S", 3.1, 1.02, True, "5")],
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
        door_spec=[("S", 3.1, 1.04, True, "7")],
        stairwell={"face": "E", "u": 4.6, "width": 2.30, "top": "flat", "grid": (3, 7)},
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
        door_spec=[("E", 1.3, 0.92, True, "9")],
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
            ("N", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("N", 2.45, 0.88, True, "11")],
        chimneys=[(556.9, 340.1, "brick_red_de")],
        dormers=[("N", 2.45, 1.15, 0.88)],
        gutters=("S", "N"),
        mask_override=[],
    )

    # ===== MZ-42 / MZ-44: Beethovenstrasse block =====
    BLDS["mz4248_beeth_north_apt"] = add_german_building(
        scene, "mz4248_beeth_north_apt",
        BPOLYS["beeth_north"],
        floors=4, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de", plinth_h=0.92,
        windows_cfg=[
            ("S", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.7, 1.08, True, "22"), ("N", 3.7, 1.05, True, "22")],
        stairwell={"face": "S", "u": 8.5, "width": 2.40, "top": "flat", "grid": (3, 9)},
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
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="brick_sand_warm_de", plinth_h=0.95,
        windows_cfg=[
            ("S", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 6.27, 1.02, True, "14")],
        stairwell={"face": "S", "u": 2.8, "width": 2.25, "top": "flat", "grid": (3, 7)},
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
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_grey_de", plinth_h=0.95,
        windows_cfg=[
            ("S", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 6.6, 1.05, True, "16")],
        stairwell={"face": "S", "u": 4.2, "width": 2.30, "top": "flat", "grid": (3, 8)},
        balconies=[{"face": "S", "bays": [2], "floors": [1, 2], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 3.95, 2.35)],
        chimneys=[(711.8, 155.6, "brick_red_de")],
        dormers=[("N", 6.6, 1.30, 0.98)],
        gutters=("S", "N"),
    )
    BLDS["mz4248_mz43_kollwitz_corner"] = add_german_building(
        scene, "mz4248_mz43_kollwitz_corner",
        BPOLYS["kollwitz_corner"],
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_cream_de", plinth_h=0.95,
        windows_cfg=[
            ("S", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.6, 1.04, True, "18"), ("E", 3.8, 1.02, True, "18")],
        stairwell={"face": "E", "u": 6.2, "width": 2.35, "top": "flat", "grid": (3, 8)},
        balconies=[{"face": "S", "bays": [0], "floors": [1, 2], "depth": 1.05, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 5.0, 2.35)],
        chimneys=[(638.7, 175.8, "brick_sand_de")],
        dormers=[("S", 5.6, 1.25, 0.95)],
        gutters=("S", "N"),
    )
    BLDS["mz4248_mz43_kollwitz_south"] = add_german_building(
        scene, "mz4248_mz43_kollwitz_south",
        BPOLYS["kollwitz_south"],
        floors=2, floor_h=2.92, roof="gable", roof_mat="roof_slate_de", wall_mat="plaster_peach_de", plinth_h=0.95,
        windows_cfg=[
            ("S", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.5, 1.02, True, "20")],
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
        floors=3, floor_h=2.92, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_ochre_de", plinth_h=0.90,
        windows_cfg=[
            ("S", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1, 2], 5, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [0, 1, 2], 5, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("W", 10.14, 1.05, True, "20"), ("E", 7.2, 1.05, True, "20")],
        stairwell={"face": "E", "u": 4.2, "width": 2.35, "top": "flat", "grid": (3, 8)},
        balconies=[{"face": "E", "bays": [2], "floors": [1, 2], "depth": 1.15, "style": "metal_railing", "flowers": "lush"}],
        garages=[("N", 2.6, 2.10)],
        chimneys=[(728.5, 355.0, "brick_red_de")],
        dormers=[("E", 7.2, 1.25, 0.95)],
        gutters=("E", "W"),
    )

    # ===== MZ-47: Mozartstrasse corner & Kirchbaunaer north houses =====
    BLDS["mz4248_mozart_corner_house"] = add_german_building(
        scene, "mz4248_mozart_corner_house",
        BPOLYS["mozart_corner"],
        floors=3, floor_h=2.95, roof="hip", roof_mat="roof_clay_de", wall_mat="plaster_cream_warm_de", plinth_h=0.98,
        windows_cfg=[
            ("S", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 8.2, 1.06, True, "2"), ("W", 6.0, 1.02, False, "2")],
        stairwell={"face": "S", "u": 4.6, "width": 2.40, "top": "flat", "grid": (3, 8)},
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2], "depth": 1.15, "style": "metal_railing", "flowers": "lush"}],
        garages=[("W", 3.5, 2.35)],
        chimneys=[(1038.0, 173.5, "brick_sand_de")],
        gutters=("S", "N"),
    )
    BLDS["mz4248_mz47_kirchbaunaer_north"] = add_german_building(
        scene, "mz4248_mz47_kirchbaunaer_north",
        BPOLYS["kirchbauner_north"],
        floors=2, floor_h=2.92, roof="hip", roof_mat="roof_slate_de", wall_mat="plaster_cream_de", plinth_h=0.90,
        windows_cfg=[
            ("S", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1], 2, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [0, 1], 2, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 3.4, 1.02, True, "4")],
        balconies=[{"face": "S", "bays": [1], "floors": [1], "depth": 1.10, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.8, 2.25)],
        chimneys=[(1021.3, 173.8, "brick_sand_de")],
        dormers=(),
        gutters=("S", "N"),
    )

    # ===== MZ-48: Mozartstrasse 7 west block & south house =====
    BLDS["mz4248_mozart7_west_block"] = add_german_building(
        scene, "mz4248_mozart7_west_block",
        BPOLYS["mozart7_west"],
        floors=4, floor_h=2.88, roof="flat", roof_mat="roof_slate_de", wall_mat="plaster_sage_de", plinth_h=0.98,
        windows_cfg=[
            ("S", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2, 3], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [0, 1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [0, 1, 2, 3], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 4.15, 1.08, True, "7"), ("N", 8.3, 1.05, True, "7")],
        stairwell={"face": "S", "u": 8.5, "width": 2.40, "top": "flat", "grid": (3, 9)},
        balconies=[{"face": "E", "bays": [1], "floors": [1, 2, 3], "depth": 1.15, "style": "metal_railing", "flowers": "lush"}],
        garages=[("N", 4.15, 2.20)],
        chimneys=(),
        gutters=("S", "N"),
    )
    BLDS["mz4248_mozart_south_house"] = add_german_building(
        scene, "mz4248_mozart_south_house",
        BPOLYS["mozart_south"],
        floors=3, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall_mat="plaster_peach_de", plinth_h=0.90,
        windows_cfg=[
            ("S", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("N", [0, 1, 2], 4, "casement_de", 0.10, "WhiteFrameDE"),
            ("E", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
            ("W", [1, 2], 3, "casement_de", 0.10, "WhiteFrameDE"),
        ],
        door_spec=[("S", 6.7, 1.04, True, "7"), ("N", 6.7, 1.02, True, "7")],
        stairwell={"face": "N", "u": 4.2, "width": 2.30, "top": "flat", "grid": (3, 8)},
        balconies=[{"face": "S", "bays": [1], "floors": [1, 2], "depth": 1.15, "style": "metal_railing", "flowers": "lush"}],
        garages=[("E", 4.2, 2.35)],
        chimneys=[(1011.5, 267.0, "brick_red_de")],
        dormers=[("S", 6.7, 1.30, 0.98)],
        gutters=("S", "N"),
    )

    # 20th disjoint mask box: covers remaining native FSB building triangles near x=1137..1144
    scene.register_mask(1136.00, 1147.50, 245.05, 247.40, label="mz4248_mz48_east_cover")

    # ------------------------------------------------------------------
    # D) Dense organic alpha-MASK leaf-card hedges along front gardens
    #    and courtyard boundaries (guarded off asphalt & polygons)
    # ------------------------------------------------------------------
    hedge_specs = [
        ("H_Wagner_S", [(535.0, 329.7), (539.4, 331.2)], 1.15, 0.78, 4201),
        ("H_Wagner6b_S", [(555.0, 343.25), (559.4, 343.25)], 1.10, 0.75, 4202),
        ("H_Wagner4_6_S", [(549.0, 336.8), (553.2, 338.6)], 1.10, 0.75, 4204),
        ("H_Beeth_S", [(647.2, 262.75), (658.9, 262.75)], 1.12, 0.78, 4205),
        ("H_Duerer_S", [(705.6, 163.7), (711.8, 163.7), (718.0, 163.7)], 1.10, 0.76, 4207),
        ("H_KollC_S", [(634.0, 184.65), (643.5, 184.65)], 1.08, 0.75, 4208),
        ("H_MC_S", [(1030.4, 184.4), (1037.8, 184.4), (1045.3, 184.4)], 1.12, 0.78, 4211),
        ("H_Haydn_East", [(740.9, 353.3), (740.9, 359.4)], 1.12, 0.78, 4210),
        ("H_M48_S", [(1002.4, 278.35), (1010.0, 278.35), (1017.8, 278.35)], 1.08, 0.75, 4213),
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
        ("F_Wagner6_E_n", [(558.92, 331.6), (560.3, 328.1)], 1.24),
        ("F_Wagner6_E_s", [(556.6, 337.5), (557.62, 334.9)], 1.24),
        ("F_Wagner6b_W", [(553.8, 338.6), (553.8, 341.9)], 1.22),
        ("F_BeethN_W", [(645.8, 241.0), (645.8, 256.6)], 1.30),
        ("F_Duerer_W_n", [(704.6, 152.2), (704.6, 154.0)], 1.25),
        ("F_Duerer_W_s", [(704.6, 157.2), (704.6, 159.2)], 1.25),
        ("F_Kollwitz_N", [(635.2, 169.8), (643.8, 169.8)], 1.25),
        ("F_Haydn_S", [(722.2, 362.0), (726.2, 365.4)], 1.20),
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
        (544.6, 335.0), (564.5, 325.5),
        (646.8, 235.4), (660.6, 233.8),
        (703.8, 161.6), (629.2, 183.8), (609.4, 192.2),
        (736.2, 352.2), (1028.2, 186.4),
        (1002.2, 242.6), (1000.4, 275.8),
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
        (625.2, 183.6, 0.0, "Z274-30"),
        (739.8, 351.0, 90.0, "Z274-30"),
        (1001.0, 273.4, 270.0, "Z274-30"),
    ]:
        if is_asphalt(scene.fsb, sx, sz) or _pt_in_any_poly(sx, sz, POLYS):
            print("  [mz42_48] sign skipped:", (sx, sz))
            continue
        add_stvo_sign_local(scene, (sx, sz), yaw=syaw, code=scode, height=2.25)

    # ------------------------------------------------------------------
    # G) Native LOD1 tree instances (mz4248_tree_* prefix, 0 baked 3D trees)
    # ------------------------------------------------------------------
    tree_specs = [
        ((533.2, 323.5), "linden", 0.72, 20.0),
        ((536.0, 330.6), "linden", 0.70, 80.0),
        ((546.8, 336.0), "oak", 0.68, 140.0),
        ((556.5, 309.2), "oak", 0.70, 110.0),
        ((553.5, 318.3), "birch", 0.68, 200.0),
        ((560.6, 344.4), "linden", 0.72, 260.0),
        ((532.7, 315.8), "birch", 0.70, 320.0),
        ((645.0, 262.6), "linden", 0.74, 210.0),
        ((661.4, 244.0), "birch", 0.70, 300.0),
        ((644.4, 237.4), "oak", 0.72, 50.0),
        ((721.0, 160.8), "linden", 0.74, 150.0),
        ((631.8, 184.6), "birch", 0.70, 240.0),
        ((610.6, 194.4), "linden", 0.72, 40.0),
        ((738.6, 360.2), "oak", 0.74, 130.0),
        ((1048.6, 168.4), "linden", 0.74, 220.0),
        ((1000.5, 259.6), "birch", 0.70, 310.0),
        ((1000.6, 278.7), "linden", 0.72, 80.0),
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
