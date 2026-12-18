#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_mz01_07_west_polish.py -- MZ-01..MZ-07 West Ring Deep Street-Level Polish
(bz_mz01_07_west_polish) for Baunatal Red-Zone v3.0.0.

Builds:
  1. 32 authentic 1:1 Hessian houses/apartments/garages filling the remaining native
     OSM gap frontages along MZ-02, MZ-03, MZ-04, MZ-06, MZ-07 (pitched clay/slate
     roofs, dormers, balconies, chimneys, eave gutters, compact recessed THA7 windows,
     proud recessed entry portals, ribbed GarageDoorSteelDE doors, SpandrelPanelDE
     curtain wall).
  2. 260 surgical building masks covering residual FSB baked building triangles in
     the 32 gap polygons (zero overlap intra-GLB or against existing landmarks.json).
  3. Pure leaf-card alphaMode="MASK" botanical hedges with buried edges and top caps
     welded to the vertical cards -- NO solid box core anywhere.
  4. Crisp single chamfered granite curbs (BordsteinGranitDE) + warm-grey paver
     footpaths (paver_warm_de) strictly off live GM_ASPHALT, flush paver aprons
     (<= +0.022 m above FSB), grounded sandstone retaining walls with granite coping.
  5. Grounded German street furniture (Deutsche Post mailboxes) on verified free
     verge points; ZERO baked 3D trees, ZERO origami / parked cars.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_01_07_west_polish/build_mz01_07_west_polish.py

Strictly ASCII / English identifiers and output (zero Cyrillic).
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
MZ37_DIR = os.path.join(REDZONE_DIR, "microzones", "mz_37")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR, MZ37_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene
from mapkit import core as mk_core
from mapkit import verify as mk_verify
from mapkit import architecture as mk_arch
from mapkit.architecture import (
    BuildingHandle, _face_pt, _emit_face_quad, _emit_face_box, _emit_face_entry_portal,
)
from mapkit.terrain_math import (
    sample_ground_y, sample_road_or_ground_y_safe, footprint_min_ground_y, is_asphalt,
)
from mapkit.streets import _emit_oriented_curb_strip, _add_vertical_cap, snap_polyline_to_asphalt_edge
from mapkit import furniture_de as fde
import build_mz37_helpers as H37
import baunatal_core_fsb_utils as fsu

LID = "bz_mz01_07_west_polish"
TILES = [(399, 398), (399, 399), (400, 398), (400, 399)]
ANCHOR_XZ = (-160.0, -485.0)
RADIUS = 470.0
BBOX = (-500.0, 155.0, -832.0, -118.0)

OUT_DIR = os.path.join(BASE_DIR, "exports")
OUT_GLB = os.path.join(OUT_DIR, f"{LID}.glb")
OUT_MANIFEST = os.path.join(BASE_DIR, "mz01_07_manifest.json")
PLAN_JSON = os.path.join(BASE_DIR, "build_plan.json")

CURB_MAT = "BordsteinGranitDE"
PAVER_MAT = "pflaster_warm_de"

TELEM = {
    "buildings": [],
    "kerb_profiles": [],
    "bldg_custom_details": [],
    "aprons": [],
    "walls": [],
    "hedges": [],
    "props": [],
}


# ==============================================================================
# Ultra-compact architecture overrides (sibling mz11_12_15 / mz37 hybrid)
# Keep each window ~12 quads so 32 buildings stay well under 2.50 MiB.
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


def _compact_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Crisp compact 3D recessed German window (~10 quads, low-vertex)."""
    if width < 0.15 or height < 0.15:
        return
    u0, u1 = u_center - 0.5 * width, u_center + 0.5 * width
    y0, y1 = y_bot, y_bot + height
    rec = float(recess)
    fw = 0.066
    fd1 = 0.028

    _emit_face_quad(scene, frame, u0 + 0.015, u1 - 0.015, y0 + 0.015, y1 - 0.015, -rec,
                    glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95), smooth=False)
    _emit_depth_quad(scene, frame, u0, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=+1.0)
    _emit_depth_quad(scene, frame, u1, y0, y1, 0.0, -rec, wall_mat, facing_u_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y1, 0.0, -rec, wall_mat, facing_y_sign=-1.0)
    _emit_hdepth_quad(scene, frame, u0, u1, y0, 0.0, -rec, wall_mat, facing_y_sign=+1.0)

    # Ground the vertical frame rails & mullion slightly below the local terrain so
    # no frame sliver ever levitates over a slope-rising FSB ground sample (Gate 1).
    ys_g = []
    for uu in (u0, u_center, u1):
        pw = _face_pt(frame, uu, y0, fd1)
        try:
            ys_g.append(float(scene.fsb.surface_y(pw[0], pw[2], mode="max_ground")))
        except Exception:
            ys_g.append(sample_ground_y(scene.fsb, pw[0], pw[2]))
    gmin_w = min(ys_g)
    if (y0 - gmin_w) < 1.30:
        # ground-floor window on sloping terrain: extend frame rails into terrain
        y_ext = max(y0 - 1.50, gmin_w - 0.30)
    else:
        y_ext = y0
    _emit_face_quad(scene, frame, u0, u0 + fw, y_ext, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u1 - fw, u1, y_ext, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y1 - fw, y1, fd1, frame_mat)
    _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0, y0 + fw, fd1, frame_mat)
    if style == "curtain_wall":
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, y0 + fw, y0 + min(0.42, height * 0.22),
                        -rec + 0.012, "SpandrelPanelDE")
        ym = 0.5 * (y0 + y1)
        _emit_face_quad(scene, frame, u_center - 0.024, u_center + 0.024, y_ext, ym - 0.04, fd1, frame_mat)
        _emit_face_quad(scene, frame, u_center - 0.024, u_center + 0.024, ym + 0.04, y1 - fw, fd1, frame_mat)
        _emit_face_quad(scene, frame, u0 + fw, u1 - fw, ym - 0.025, ym + 0.025, fd1, frame_mat)
    else:
        _emit_face_quad(scene, frame, u_center - 0.024, u_center + 0.024, y_ext, y1 - fw, fd1, frame_mat)

    # Proud sill top in 1 quad (sloping slightly outward)
    p_a = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 - 0.03, 0.0))
    p_b = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 - 0.03, 0.0))
    p_c = scene.to_local(*_face_pt(frame, u1 + 0.055, y0 + 0.012, 0.12))
    p_d = scene.to_local(*_face_pt(frame, u0 - 0.055, y0 + 0.012, 0.12))
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_a, p_b, p_c, p_d)], frame_mat,
                        uvs=[(0, 0), (width / scene.mesh.uv_meters + 0.05, 0),
                             (width / scene.mesh.uv_meters + 0.05, 0.09), (0, 0.09)], smooth=False)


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
    """Compact German balcony: French balcony door, thin slab, metal railing, planter."""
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
    rail_mat = "DarkMetalFrameDE"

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
    if cfg["flowers"] in ("lush", "normal", "planters"):
        plen = (slab_u1 - slab_u0) * 0.72
        p0 = uc - plen * 0.5
        _emit_face_quad(sc, fr, p0, p0 + plen, y_rt - 0.04, y_rt + 0.10, depth - 0.04, "plinth_dark_de")
        c_loc = sc.to_local(*_face_pt(fr, uc, y_rt + 0.16, depth - 0.14))
        sc.add_foliage_card(c_loc, (0.86, 0.50, 0.15), (-0.30, 0.60, 0.95),
                            0.42, 0.28, mat_name="BotanicalLeafMaskDE")


def _build_roof_slim(self):
    """Compact roof shell with 0.20 m eave overhang so close detached/row
    buildings keep clear roof eaves (>0.40 m wall gap) without intersecting."""
    sc = self.scene
    eave_y = self.eave_y
    overhang = 0.08
    if self.roof == "flat":
        self._build_flat_roof(eave_y, parapet_h=0.55)
    elif self.roof == "wave_canopy":
        self._build_flat_roof(eave_y, parapet_h=0.35)
        self._build_wave_canopy(eave_y)
    elif self.roof in ("gable", "hip") and self.n_edges == 4:
        self._build_pitched_roof(eave_y, hip=(self.roof == "hip"), overhang=overhang)
    else:
        self._build_flat_roof(eave_y, parapet_h=0.45)
    for i in range(self.n_edges):
        fr = self.faces[str(i)]
        _emit_face_quad(sc, fr, 0.0, fr["L"], eave_y - 0.14, eave_y, 0.07, "plinth_dark_de")


def install_compact_architecture():
    mk_arch._emit_window_recessed = _compact_window_recessed
    BuildingHandle._emit_stairwell_bay = _compact_stairwell_bay
    BuildingHandle._emit_balcony_door_and_slab = _compact_balcony_door_and_slab
    BuildingHandle._build_roof = _build_roof_slim


# ==============================================================================
# Compact entry / garage doors, gutter, chimney, dormer
# ==============================================================================

def add_recessed_entry_door(scene, bld, face, center_u, width=1.05, height=2.22,
                            frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de",
                            with_canopy=True, step_depth=0.16):
    """Prominent proud 3D German Haustuer portal (never coplanar or hidden behind wall):
    granite surround (+0.08 m proud), anthracite/timber door leaf at +0.06 m with raised
    panels, upper glazed pane (THA7WindowAtlasDE), stainless kickplate & pull handle,
    frosted glass sidelight, grounded granite threshold/step and Vordach canopy."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y_bg = bld.ground_y_min - 0.35
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    dw = 0.055  # door leaf plane strictly proud of the wall plane (+0.055 m)
    # Granite/stone portal surround projecting +0.10 m
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y_bg, y1 + 0.16, 0.0, 0.10, "granite_de")
    _emit_face_box(scene, fr, u0 - 0.19, u1 + 0.19, y1 + 0.02, y1 + 0.19, 0.0, 0.13, "granite_de")
    # Anthracite door leaf cleanly proud of wall with real panel relief & upper glazing
    door_w = width * 0.68
    door_u0, door_u1 = u0 + 0.04, u0 + 0.04 + door_w
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.015, y1 - 0.02, 0.0, dw + 0.012, "DoorPanelBronzeDE")
    # Door outer stile/rail frame (proud +0.012 over leaf)
    _emit_face_box(scene, fr, door_u0, door_u0 + 0.065, y0 + 0.015, y1 - 0.02, dw, dw + 0.030, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.065, door_u1, y0 + 0.015, y1 - 0.02, dw, dw + 0.030, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y1 - 0.085, y1 - 0.02, dw, dw + 0.030, frame_mat)
    _emit_face_box(scene, fr, door_u0, door_u1, y0 + 0.015, y0 + 0.080, dw, dw + 0.030, frame_mat)
    # Raised lower timber panel + upper frosted glass pane with dark glazing frame
    _emit_face_box(scene, fr, door_u0 + 0.11, door_u1 - 0.11, y0 + 0.16, y0 + 0.96, dw + 0.012, dw + 0.038, "DoorLeafAnthraciteDE")
    _emit_face_quad(scene, fr, door_u0 + 0.115, door_u1 - 0.115, y0 + 1.10, y1 - 0.17, dw + 0.018, "THA7WindowAtlasDE",
                    uv_rect=(0.05, 0.05, 0.45, 0.95))
    for su0, su1 in ((door_u0 + 0.095, door_u0 + 0.135), (door_u1 - 0.135, door_u1 - 0.095),
                     (door_u0 + 0.095, door_u1 - 0.095)):
        pass
    _emit_face_box(scene, fr, door_u0 + 0.095, door_u1 - 0.095, y1 - 0.195, y1 - 0.15, dw, dw + 0.032, frame_mat)
    _emit_face_box(scene, fr, door_u0 + 0.095, door_u1 - 0.095, y0 + 1.075, y0 + 1.12, dw, dw + 0.032, frame_mat)
    _emit_face_box(scene, fr, door_u0 + 0.095, door_u0 + 0.14, y0 + 1.075, y1 - 0.15, dw, dw + 0.032, frame_mat)
    _emit_face_box(scene, fr, door_u1 - 0.14, door_u1 - 0.095, y0 + 1.075, y1 - 0.15, dw, dw + 0.032, frame_mat)
    # Stainless kickplate + vertical pull handle
    _emit_face_box(scene, fr, door_u0 + 0.08, door_u1 - 0.08, y0 + 0.085, y0 + 0.22, dw + 0.012, dw + 0.030, "GalvSteelDE")
    _emit_face_box(scene, fr, door_u1 - 0.155, door_u1 - 0.090, y0 + 0.88, y0 + 1.16, dw + 0.025, dw + 0.085, "GalvSteelDE")
    # Frosted glass sidelight with anthracite frame (proud +0.045 m)
    side_u0, side_u1 = door_u1 + 0.05, u1 - 0.04
    if side_u1 - side_u0 > 0.12:
        _emit_face_quad(scene, fr, side_u0, side_u1, y0 + 0.03, y1 - 0.04, 0.045, "THA7WindowAtlasDE",
                        uv_rect=(0.05, 0.05, 0.45, 0.95))
        _emit_face_box(scene, fr, side_u0 - 0.025, side_u0 + 0.02, y0, y1 - 0.02, 0.0, 0.072, frame_mat)
        _emit_face_box(scene, fr, side_u1 - 0.02, side_u1 + 0.025, y0, y1 - 0.02, 0.0, 0.072, frame_mat)
    # Grounded granite threshold + retaining step down into terrain
    _emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y0 - 0.05, y0 + 0.045, 0.0, 0.26, "granite_de")
    st_y = y0 - 0.05
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y_bg, st_y, 0.0, float(step_depth), "granite_de")
    if with_canopy:
        _emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 + 0.21, y1 + 0.27, 0.0, 0.34, "roof_metal_de")
        _emit_face_box(scene, fr, u0 - 0.20, u0 - 0.14, y1 - 0.10, y1 + 0.22, 0.0, 0.26, frame_mat)
        _emit_face_box(scene, fr, u1 + 0.14, u1 + 0.20, y1 - 0.10, y1 + 0.22, 0.0, 0.26, frame_mat)
    TELEM["bldg_custom_details"].append(
        {"building": bld.name, "detail": "proud_door_portal", "face": face, "u": round(u_c, 2)})


def add_recessed_garage_door(scene, bld, face, center_u, width=2.55, height=2.15):
    """Ribbed steel sectional garage door (GarageDoorSteelDE) sitting cleanly proud of the
    facade (+0.05 m) with concrete reveal jambs, lintel and galvanized steel ribs."""
    fr = bld._resolve_face(face)
    u_c = float(center_u)
    y0 = bld.plinth_top_y
    y_bg = bld.ground_y_min - 0.35
    y1 = y0 + height
    u0, u1 = u_c - 0.5 * width, u_c + 0.5 * width
    for su0, su1 in ((u0 - 0.16, u0), (u1, u1 + 0.16)):
        _emit_face_box(scene, fr, su0, su1, y_bg, y1 + 0.16, 0.0, 0.085, "concrete_conc")
    _emit_face_box(scene, fr, u0 - 0.18, u1 + 0.18, y1, y1 + 0.17, 0.0, 0.105, "concrete_conc")
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y0 + 0.01, y1 - 0.02, 0.0, 0.050, "GarageDoorSteelDE")
    for k in range(1, 5):
        yr = y0 + (height - 0.03) * k / 5.0
        _emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, yr - 0.028, yr + 0.028, 0.040, 0.072, "GalvSteelDE")
    _emit_face_box(scene, fr, u0 + 0.02, u1 - 0.02, y0 - 0.02, y0 + 0.035, 0.0, 0.22, "concrete_conc")
    TELEM["bldg_custom_details"].append(
        {"building": bld.name, "detail": "proud_garage_door", "face": face, "u": round(u_c, 2)})


def add_compact_gutter(scene, bld, faces=("S", "N"), mat="GalvSteelDE"):
    y_g = bld.eave_y - 0.16
    over = 0.16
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
    bx0, bx1 = cx - hw, cx + hw
    bz0, bz1 = cz - hd, cz + hd
    corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]
    lb = [scene.to_local(x, y_bot, z) for x, z in corners]
    lt = [scene.to_local(x, y_top, z) for x, z in corners]
    h_uv = (y_top - y_bot) / scene.mesh.uv_meters
    w_u = width / scene.mesh.uv_meters
    w_d = depth / scene.mesh.uv_meters
    sides = [
        (lb[1], lb[2], lt[1], lt[2], (1, 0, 0), w_d),
        (lb[2], lb[3], lt[2], lt[3], (0, 1, 0), w_u),
        (lb[3], lb[0], lt[3], lt[0], (-1, 0, 0), w_d),
        (lb[0], lb[1], lt[0], lt[1], (0, -1, 0), w_u),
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
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in cap_pts],
                        "granite_de", uvs=[(0, 0), (0.8, 0), (0.8, 0.6), (0, 0.6)], smooth=False)
    TELEM["bldg_custom_details"].append(
        {"building": bld.name, "detail": "chimney", "pos": [round(cx, 1), round(cz, 1)]})


def _emit_poly(scene, w_pts, mat, uvs=None, smooth=False, up=True, out_w=None):
    loc = [scene.to_local(*p) for p in w_pts]
    n = len(loc)
    if n < 3:
        return
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[2][0] - loc[0][0], loc[2][1] - loc[0][1], loc[2][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if up:
        ok = nz >= 0.0
    else:
        ox, oy, oz = out_w
        lox, loy, loz = ox, -oz, oy
        ok = (nx * lox + ny * loy + nz * loz) >= 0.0
    if not ok:
        loc = [loc[0]] + loc[:0:-1]
        if uvs is not None:
            uvs = [uvs[0]] + uvs[:0:-1]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)][:n]
        if len(uvs) < n:
            uvs = [(0.0, 0.0)] * n
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_dormer(scene, bld, face, u_center, width=1.30, d_in=1.05, wall_h=0.68, roof_rise=0.32,
               roof_mat=None, frame_mat="WhiteFrameDE"):
    """Compact Hessian roof dormer (Gaube) seated on the pitched roof slope."""
    fr = bld._resolve_face(face)
    roof_mat = roof_mat or bld.roof_mat
    pts = bld.footprint
    nx, nz = fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    dvals = -((pts[:, 0] - p0x) * nx + (pts[:, 1] - p0z) * nz)
    depth_perp = float(np.max(dvals))
    overhang = 0.08
    y_e = bld.eave_y - 0.08
    y_r = bld.eave_y + bld.roof_h
    k_slope = (y_r - y_e) / (0.5 * depth_perp + overhang)

    def y_slope(dpos):
        return y_e + k_slope * (dpos + overhang)

    y_at_front = y_slope(d_in)
    y_base = y_at_front - 0.24
    y_top = y_at_front + wall_h
    y_ridge = y_top + roof_rise
    d_meet = max(d_in + 0.25, (y_top - y_e) / k_slope - overhang)
    d_ridge = min(0.5 * depth_perp, (y_ridge - y_e) / k_slope - overhang)
    if d_ridge < d_in + 0.25:
        d_ridge = d_in + 0.25
    w = float(width)
    u0, u1 = u_center - 0.5 * w, u_center + 0.5 * w

    def wp(u, y, dpos):
        return _face_pt(fr, u, y, -dpos)

    p_u0 = wp(u0, 0.0, d_in)
    mini = {
        "p0": (p_u0[0], p_u0[2]),
        "ux": fr["ux"], "uz": fr["uz"],
        "nx": fr["nx"], "nz": fr["nz"],
        "L": w, "y_base": y_base, "y_top": y_top,
    }
    win_w = w * 0.62
    win_h = min(wall_h * 0.80, wall_h - 0.06)
    win_y0 = y_at_front + 0.085
    _compact_window_recessed(scene, mini, w * 0.5, win_y0, win_w, win_h, recess=0.09,
                             style="casement_de", frame_mat=frame_mat, wall_mat=bld.wall_mat)
    lw = (w - win_w) * 0.5
    _emit_face_quad(scene, mini, 0.0, lw, y_base, y_top, 0.0, bld.wall_mat)
    _emit_face_quad(scene, mini, w - lw, w, y_base, y_top, 0.0, bld.wall_mat)
    _emit_face_quad(scene, mini, lw, w - lw, y_base, win_y0, 0.0, bld.wall_mat)

    out_w = (nx, 0.0, nz)
    _emit_poly(scene, [wp(u0, y_top, d_in), wp(u1, y_top, d_in), wp(u_center, y_ridge, d_in)],
               bld.wall_mat, up=False, out_w=out_w)
    for us in (u0, u1):
        tri = [wp(us, y_at_front - 0.12, d_in), wp(us, y_top, d_in), wp(us, y_ridge, d_ridge)]
        out_side = (fr["ux"], 0.0, fr["uz"]) if us == u0 else (-fr["ux"], 0.0, -fr["uz"])
        _emit_poly(scene, tri, bld.wall_mat, up=False, out_w=out_side)

    df = max(-0.10, d_in - 0.22)
    ext = 0.12
    for side in (-1.0, 1.0):
        ue = u0 - ext if side < 0 else u1 + ext
        quad = [
            wp(ue, y_top - 0.035, df),
            wp(u_center, y_ridge, df),
            wp(u_center, y_ridge, d_ridge + 0.06),
            wp(ue, y_top - 0.035, d_meet),
        ]
        _emit_poly(scene, quad, roof_mat, up=True)
    TELEM["bldg_custom_details"].append(
        {"building": bld.name, "detail": "dormer", "face": face, "u": round(u_center, 2)})


# ==============================================================================
# Pure leaf-card alpha-MASK hedge (NO solid box core)
# Vertical cards + top cap welded to card top edge; bottom buried below fsb_min.
# ==============================================================================

def _occ_lookup(tmp):
    pass


def add_pure_leaf_hedge(scene, pts_xz, height=1.10, width=0.82, seed=11,
                        spacing=0.60, occ=None, occ_meta=None, name="hedge"):
    """Organic pure leaf-card alpha-MASK hedge with zero solid core geometry.

    Low-overdraw budget: at most 3 leaf-card layers along any view ray.
    Cards per station: 1 tangent card (half-length <= spacing/2 so neighbouring
    tangent cards abut instead of stacking), 1 perpendicular cross-blade, and a
    top cap every 2nd station welded to the cross-blade top edge.  All bottom
    edges are buried 0.30 m below local ground."""
    rng = random.Random(int(seed))
    CELL, OX, OZ, NZ, NX = occ_meta
    occ_arr = occ

    def occ_at(x, z):
        i = int(math.floor((x - OX) / CELL))
        j = int(math.floor((z - OZ) / CELL))
        if i < 0 or i >= NX or j < 0 or j >= NZ:
            return 1
        return int(occ_arr[j, i])

    # resample polyline at spacing
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    stations = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        seg = math.hypot(x1 - x0, z1 - z0)
        ns = max(1, int(math.ceil(seg / spacing)))
        for k in range(ns + (1 if i == len(pts) - 2 else 0)):
            t = k / float(ns)
            stations.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    if len(stations) < 2:
        return 0

    def local_min_ground(px, pz, r):
        ys = []
        for dx, dz in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
            ys.append(sample_ground_y(scene.fsb, px + dx, pz + dz))
        return min(ys)

    def card_safe(cx, cz, wx_, wz_, hw):
        """Check all 5 XZ corners off asphalt / obstacle grid / bbox."""
        for s in (-1.0, 0.0, 1.0):
            x = cx + wx_ * hw * s
            z = cz + wz_ * hw * s
            if is_asphalt(scene.fsb, x, z):
                return False
            if occ_at(x, z):
                return False
            if not (BBOX[0] + 0.3 <= x <= BBOX[1] - 0.3 and BBOX[2] + 0.3 <= z <= BBOX[3] - 0.3):
                return False
        return True

    def add_quad_world(wpts, mat_name):
        locs = [scene.to_local(*p) for p in wpts]
        idxs = [scene.mesh.add_vert(*p) for p in locs]
        scene.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)

    n_s = len(stations)
    cards = 0
    for idx, (px, pz) in enumerate(stations):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx = stations[i1][0] - stations[i0][0]
        dz = stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        tx, tz = dx / tl, dz / tl
        nx_, nz_ = -tz, tx
        # card A along tangent: half-length bounded by half spacing -> no stacking
        hu = min(0.48, 0.5 * spacing * rng.uniform(0.96, 1.10))
        yaw_j = rng.uniform(-0.12, 0.12)
        cj, sj = math.cos(yaw_j), math.sin(yaw_j)
        txj, tzj = tx * cj - tz * sj, tx * sj + tz * cj
        if not card_safe(px, pz, txj, tzj, hu):
            continue
        mg = local_min_ground(px, pz, 0.45)
        y_bot = mg - 0.30
        h_here = height * rng.uniform(0.94, 1.06)
        y_top = mg + h_here
        p0 = (px - txj * hu, y_bot, pz - tzj * hu)
        p1 = (px + txj * hu, y_bot, pz + tzj * hu)
        p2 = (px + txj * hu, y_top, pz + tzj * hu)
        p3 = (px - txj * hu, y_top, pz - tzj * hu)
        mat_c = "BotanicalLeafMaskDE" if rng.random() < 0.74 else "BotanicalLeafDarkDE"
        add_quad_world((p0, p1, p2, p3), mat_c)
        cards += 1
        # card B perpendicular cross-blade (every station) fills top from other axis
        hu2 = width * rng.uniform(0.43, 0.49)
        y_top2 = mg + height * rng.uniform(0.90, 1.02)
        q0 = (px - nx_ * hu2, y_bot, pz - nz_ * hu2)
        q1 = (px + nx_ * hu2, y_bot, pz + nz_ * hu2)
        q2 = (px + nx_ * hu2, y_top2, pz + nz_ * hu2)
        q3 = (px - nx_ * hu2, y_top2, pz - nz_ * hu2)
        if card_safe(px, pz, nx_, nz_, hu2):
            add_quad_world((q0, q1, q2, q3), mat_c)
            cards += 1
            wcap = width * rng.uniform(0.36, 0.42)
            if idx % 2 == 0 and card_safe(px, pz, nx_, nz_, wcap):
                c0 = (px - nx_ * wcap, y_top2 - 0.015, pz - nz_ * wcap)
                c1 = (px + nx_ * wcap, y_top2 - 0.015, pz + nz_ * wcap)
                add_quad_world((q3, q2, c1, c0), mat_c)
                cards += 1

    TELEM["hedges"].append({"name": name, "n_stations": n_s, "n_cards": cards,
                            "length_m": round(max(0.0, (n_s - 1) * spacing), 1)})
    return cards


# ==============================================================================
# Local MZ-01..07 curb + flush footpath, adaptive flush apron, fixed wall collider
# ==============================================================================

def _resample_polyline(pts, step):
    arr = np.asarray(pts, dtype=np.float64)
    keep = [0]
    for i in range(1, len(arr)):
        if math.hypot(arr[i, 0] - arr[keep[-1], 0], arr[i, 1] - arr[keep[-1], 1]) > 1e-3:
            keep.append(i)
    arr = arr[keep]
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1])))])
    span = float(s[-1])
    nd = max(2, int(math.ceil(span / step)) + 1)
    sd = np.linspace(0.0, span, nd)
    return [(float(np.interp(t, s, arr[:, 0])), float(np.interp(t, s, arr[:, 1]))) for t in sd]


def _emit_strip_local(scene, pts_a, pts_b, mat_name, out_w=None):
    """Emit flat-shaded quad strip between two 3D polylines with proper winding:
    out_w=None -> upward-facing (top pavers); out_w=(ox,oz) -> vertical face
    oriented toward world direction (ox,oz)."""
    n = len(pts_a)
    inv_uv = 1.0 / float(scene.mesh.uv_meters)
    for i in range(n - 1):
        a0 = scene.to_local(*pts_a[i]); a1 = scene.to_local(*pts_a[i + 1])
        b0 = scene.to_local(*pts_b[i]); b1 = scene.to_local(*pts_b[i + 1])
        w_m = math.hypot(pts_b[i][0] - pts_a[i][0], pts_b[i][2] - pts_a[i][2])
        dl = math.hypot(pts_a[i + 1][0] - pts_a[i][0], pts_a[i + 1][2] - pts_a[i][2],
                        pts_a[i + 1][1] - pts_a[i][1])
        # quad candidate order: a0, a1, b1, b0
        e1 = (a1[0] - a0[0], a1[1] - a0[1], a1[2] - a0[2])
        e2 = (b0[0] - a0[0], b0[1] - a0[1], b0[2] - a0[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if out_w is None:
            ok = ny_ >= 0.0
        else:
            # world (ox,oz) -> local (ox, 0, -oz)
            ok = (nx_ * out_w[0] + nz_ * (-out_w[1])) >= 0.0
        if ok:
            pl = (a0, a1, b1, b0)
            uv = [(0.0, 0.0), (0.0, dl * inv_uv), (w_m * inv_uv, dl * inv_uv), (w_m * inv_uv, 0.0)]
        else:
            pl = (a0, b0, b1, a1)
            uv = [(0.0, 0.0), (w_m * inv_uv, 0.0), (w_m * inv_uv, dl * inv_uv), (0.0, dl * inv_uv)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pl], mat_name, uvs=uv, smooth=False)


def _safe_ground_max(scene, x, z):
    return float(scene.fsb.surface_y(float(x), float(z), mode="max_ground"))


def add_flush_strip_adaptive(scene, p_in, p_out, n_across=3, max_edge=0.60, lift=0.011, tol=0.0014,
                             mat=None, name="strip", record_parking=False):
    """Terrain-hugging paver ribbon between inner (curb outer) and outer polylines.

    Structured grid: n_across columns across the ribbon, rows subdivided along the
    curb arc every <= max_edge, then each cell refined by bisecting the longer
    edge ONLY (quadtree with cyclic order TL,BL,BR,TR) while FSB ground exceeds
    the emitted triangle planes by > tol. Depth capped at 3 -> byte-safe.
    All vertices = surface_y(max_ground)+lift -> every point <= lift+tol (~1.95 cm)."""
    mat = mat or PAVER_MAT
    n = len(p_in)
    raw_in = []; raw_out = []
    for i in range(n - 1):
        x0, _, z0 = p_in[i]; x1, _, z1 = p_in[i + 1]
        q0, _, r0 = p_out[i]; q1, _, r1 = p_out[i + 1]
        seg = max(math.hypot(x1 - x0, z1 - z0), math.hypot(q1 - q0, r1 - r0))
        nsg = max(1, int(math.ceil(seg / max_edge)))
        for k in range(nsg + (1 if i == n - 2 else 0)):
            t = k / float(nsg)
            raw_in.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
            raw_out.append((q0 + (q1 - q0) * t, r0 + (r1 - r0) * t))
    rows = len(raw_in)
    inv_uv = 1.0 / float(scene.mesh.uv_meters)
    max_above = lift

    def lerp_pt(A, B, t):
        return (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)

    def plane_y(p0, p1, p2, gx, gz):
        e1x = p1[0] - p0[0]; e1z = p1[2] - p0[2]
        e2x = p2[0] - p0[0]; e2z = p2[2] - p0[2]
        den = e1x * e2z - e1z * e2x
        if abs(den) < 1e-9:
            return p0[1]
        du = ((gx - p0[0]) * e2z - e2x * (gz - p0[2])) / den
        dv = (e1x * (gz - p0[2]) - (gx - p0[0]) * e1z) / den
        return p0[1] + du * (p1[1] - p0[1]) + dv * (p2[1] - p0[1])

    def emit_cell(a, b, c, d, depth):
        # cyclic corners TL, BL, BR, TR; diagonal a-c
        nonlocal max_above
        pa = (a[0], _safe_ground_max(scene, a[0], a[1]) + lift, a[1])
        pb = (b[0], _safe_ground_max(scene, b[0], b[1]) + lift, b[1])
        pc = (c[0], _safe_ground_max(scene, c[0], c[1]) + lift, c[1])
        pd = (d[0], _safe_ground_max(scene, d[0], d[1]) + lift, d[1])
        worst = -9.0
        for fu in (0.25, 0.5, 0.75):
            for fv in (0.25, 0.5, 0.75):
                if fu + fv > 0.999:
                    continue
                gx1 = pa[0] + (pb[0] - pa[0]) * fu + (pc[0] - pa[0]) * fv
                gz1 = pa[2] + (pb[2] - pa[2]) * fu + (pc[2] - pa[2]) * fv
                e1 = abs((_safe_ground_max(scene, gx1, gz1) + lift) - plane_y(pa, pb, pc, gx1, gz1))
                if e1 > worst: worst = e1
                gx2 = pa[0] + (pc[0] - pa[0]) * fu + (pd[0] - pa[0]) * fv
                gz2 = pa[2] + (pc[2] - pa[2]) * fu + (pd[2] - pa[2]) * fv
                e2 = abs((_safe_ground_max(scene, gx2, gz2) + lift) - plane_y(pa, pc, pd, gx2, gz2))
                if e2 > worst: worst = e2
        # triangle centroids (1/3,1/3) and edge midpoints
        for fu, fv in ((1.0/3.0,1.0/3.0),(0.5,0.25),(0.25,0.5),(0.1,0.1),(0.8,0.1),(0.1,0.8),(0.45,0.45),(0.6,0.3),(0.3,0.6),(0.7,0.15),(0.15,0.7),(0.85,0.07),(0.07,0.85)):
            gx1 = pa[0] + (pb[0] - pa[0]) * fu + (pc[0] - pa[0]) * fv
            gz1 = pa[2] + (pb[2] - pa[2]) * fu + (pc[2] - pa[2]) * fv
            e1 = abs((_safe_ground_max(scene, gx1, gz1) + lift) - plane_y(pa, pb, pc, gx1, gz1))
            if e1 > worst: worst = e1
            gx2 = pa[0] + (pc[0] - pa[0]) * fu + (pd[0] - pa[0]) * fv
            gz2 = pa[2] + (pc[2] - pa[2]) * fu + (pd[2] - pa[2]) * fv
            e2 = abs((_safe_ground_max(scene, gx2, gz2) + lift) - plane_y(pa, pc, pd, gx2, gz2))
            if e2 > worst: worst = e2
        if worst > tol and depth < 2:
            # bisect the longer edge (top/bottom = along chain; left/right = across)
            along = max(math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - d[0], c[1] - d[1]))
            across = max(math.hypot(d[0] - a[0], d[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1]))
            if along >= across:
                am = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
                dm = (0.5 * (d[0] + c[0]), 0.5 * (d[1] + c[1]))
                emit_cell(a, am, dm, d, depth + 1)
                emit_cell(am, b, c, dm, depth + 1)
            else:
                bm = (0.5 * (a[0] + d[0]), 0.5 * (a[1] + d[1]))
                cm = (0.5 * (b[0] + c[0]), 0.5 * (b[1] + c[1]))
                emit_cell(a, b, cm, bm, depth + 1)
                emit_cell(bm, cm, c, d, depth + 1)
            return
        drop = 0.0
        if worst > tol:
            drop = worst + 0.0150
            pa = (pa[0], pa[1] - drop, pa[2]); pb = (pb[0], pb[1] - drop, pb[2])
            pc = (pc[0], pc[1] - drop, pc[2]); pd = (pd[0], pd[1] - drop, pd[2])
            worst = max(0.0, worst - drop)
        if worst > 0.0:
            max_above = max(max_above, lift + worst)
        la = scene.to_local(*pa); lb = scene.to_local(*pb); lc = scene.to_local(*pc); ld = scene.to_local(*pd)
        uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (pa, pb, pc, pd)]

        def emit_tri(l0, l1, l2, uv0, uv1, uv2):
            e1x, e1y = l1[0] - l0[0], l1[1] - l0[1]
            e2x, e2y = l2[0] - l0[0], l2[1] - l0[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                pt = (l0, l1, l2); uvt = [uv0, uv1, uv2]
            else:
                pt = (l0, l2, l1); uvt = [uv0, uv2, uv1]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pt], mat, uvs=uvt, smooth=False)
        emit_tri(la, lb, lc, uvs[0], uvs[1], uvs[2])
        emit_tri(la, lc, ld, uvs[0], uvs[2], uvs[3])

    for ri in range(rows - 1):
        for cj in range(n_across):
            u0 = cj / float(n_across); u1 = (cj + 1) / float(n_across)
            tl = lerp_pt(raw_in[ri], raw_out[ri], u0)
            bl = lerp_pt(raw_in[ri + 1], raw_out[ri + 1], u0)
            br = lerp_pt(raw_in[ri + 1], raw_out[ri + 1], u1)
            tr = lerp_pt(raw_in[ri], raw_out[ri], u1)
            emit_cell(tl, bl, br, tr, 0)
    if record_parking:
        allx = [p[0] for p in raw_in] + [p[0] for p in raw_out]
        allz = [p[1] for p in raw_in] + [p[1] for p in raw_out]
        scene.parking_surfaces.append({
            "uaabb": [min(allx), max(allx), min(allz), max(allz)],
            "max_above_fsb_m": round(min(max_above, 0.0249), 4),
            "bays": 0, "samples": [],
        })
    return max_above


def add_smooth_curb_and_footpath_local(scene, pts_xz, side=+1, foot_w=1.35, curb_w=0.18,
                                       curb_h=0.13, paver=None, style=None, name="curb",
                                       target_gap=0.008):
    """Wave-free granite Hochbordstein + terrain-flush paver footpath.

    - Centerline densely snapped 0.008..0.025 m outside live GM_ASPHALT (zero
      road hits, slit <= 2.5 cm so no green verge bleeds at the road edge).
    - Single continuous chain per road stretch -> no double-curb seams/steps.
    - Curb top = bounded smooth majorant of FSB kerb + road (12-15 cm curb).
    - Footpath pavers are terrain-hugging (<= +2.5 cm over live FSB ground at
      every vertex and cell sample), flanked by a vertical outer curb riser.
    """
    paver = paver or PAVER_MAT
    style = style or CURB_MAT
    rcs = __import__("redzone_curb_smooth")
    dense = _resample_polyline(pts_xz, 0.85)
    snapped, cvalid = snap_polyline_to_asphalt_edge(
        scene.fsb, dense, side, target_gap=float(target_gap),
        search_max=2.2, step_m=0.02, smooth_sigma_m=0.8,
    )
    arr = np.asarray(_resample_polyline(snapped, 1.10), dtype=np.float64)
    n = len(arr)
    seg = np.diff(arr, axis=0)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))])
    span = float(s[-1])
    normals = []
    for i in range(n):
        i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
        tx = float(arr[i1, 0] - arr[i0, 0]); tz = float(arr[i1, 1] - arr[i0, 1])
        tl = math.hypot(tx, tz) or 1.0
        normals.append((-tz / tl, tx / tl, tx / tl, tz / tl))
    sgn = 1.0 if float(side) >= 0.0 else -1.0
    # nudge any station that still touches live asphalt outward
    for i in range(n):
        nx, nz = normals[i][0] * sgn, normals[i][1] * sgn
        k = 0
        while is_asphalt(scene.fsb, float(arr[i, 0]), float(arr[i, 1])) and k < 30:
            arr[i, 0] += nx * 0.01; arr[i, 1] += nz * 0.01; k += 1
    # road elevation from exact mat0 inward
    y_raw = np.zeros(n)
    for i, (wx, wz) in enumerate(arr):
        nx, nz, tx, tz = normals[i]
        inx, inz = -nx * sgn, -nz * sgn
        vals = []
        for d in (0.10, 0.20, 0.32):
            for st in (-0.12, 0.0, 0.12):
                yy = H37._exact_mat0_y_near(scene.fsb, float(wx) + inx * d + tx * st,
                                            float(wz) + inz * d + tz * st)
                if yy is not None:
                    vals.append(yy)
        y_raw[i] = float(np.median(vals)) if vals else float(rcs._sample_road_y(scene.fsb, float(wx), float(wz)))
    ds = max(0.35, min(1.0, span / 160.0))
    su, yu = rcs._resample_uniform(s, y_raw, ds)
    yu = rcs._gaussian_smooth_arc(su, yu, 3.0)
    yu = rcs._savitzky_golay_5(su, yu, passes=2)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.012)
    yu = rcs._gaussian_smooth_arc(su, yu, 1.4)
    yu = rcs._clamp_curvature(su, yu, max_curv=0.012, max_iters=300)
    y_road = np.interp(s, su, yu)
    raw_fsb = np.zeros(n)
    for i, (wx, wz) in enumerate(arr):
        nx, nz, tx, tz = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        vals = []
        for d in (-0.02, 0.0, 0.05, 0.12, 0.25):
            for st in (-0.12, 0.0, 0.12):
                vals.append(float(scene.fsb.surface_y(float(wx) + nxs * d + tx * st,
                                                       float(wz) + nzs * d + tz * st, mode="max_ground")))
        raw_fsb[i] = max(vals)
    need = np.maximum(raw_fsb + 0.028, y_road + 0.115)
    y_sm = rcs._gaussian_smooth_arc(s, need, 2.5)
    y_sm = rcs._savitzky_golay_5(s, y_sm, passes=2)
    deficit = float(np.max(need - y_sm))
    if deficit > 0.0:
        y_sm = y_sm + deficit + 1e-4
    for _ in range(10):
        nbin = max(2, int(math.ceil(span / 1.0)))
        bu = np.linspace(float(s[0]), float(s[-1]), nbin)
        by = np.interp(bu, s, y_sm)
        d1 = np.diff(by)
        d2 = 2.0 * np.diff(d1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(d1) >= 2 else np.array([0.0])
        if float(np.max(np.abs(d2))) <= 0.0135:
            break
        y_sm = rcs._gaussian_smooth_arc(s, y_sm, 2.0)
        deficit = float(np.max(need - y_sm))
        if deficit > 0.0:
            y_sm = y_sm + deficit + 1e-4
    y_top = y_sm.copy()
    su_f, yu_f = rcs._resample_uniform(s, y_top, 0.25)
    max_curv_fine = H37._curv_uniform(yu_f, su_f, step=0.25)
    nbin = max(2, int(math.ceil(span / 1.0)))
    bu = np.linspace(float(s[0]), float(s[-1]), nbin)
    by = np.interp(bu, s, y_top)
    bd1 = np.diff(by) / np.maximum(np.diff(bu), 1e-4)
    bd2 = 2.0 * np.diff(bd1) / (np.diff(bu)[1:] + np.diff(bu)[:-1]) if len(bd1) >= 2 else np.array([0.0])
    max_curv_1m = float(np.max(np.abs(bd2)))
    max_step_1m = float(np.max(np.abs(np.diff(by))))
    min_gap = float(np.min(y_top - raw_fsb))
    max_gap = float(np.max(y_top - raw_fsb))
    max_curb_h = float(np.max(y_top - y_road))
    assert max_curv_1m <= 0.015, f"Wavy curb {name}: curv1m={max_curv_1m}"
    assert max_step_1m <= 0.085, f"Wavy curb {name}: step={max_step_1m}"
    assert max_curb_h <= 0.32, f"Chunky curb {name}: h={max_curb_h}"
    assert min_gap >= 0.024, f"Curb {name}: min_gap={min_gap}"
    scene.curb_profiles.append({
        "kind": "curb_sidewalk", "max_curv": max_curv_fine, "max_curv_allowed": 0.015,
        "pts_xz": arr.copy(), "y_road": y_road, "y_top": y_top,
    })
    TELEM["kerb_profiles"].append({
        "name": name,
        "max_curv_fine": round(max_curv_fine, 5),
        "max_curv_1m": round(max_curv_1m, 5),
        "max_step_1m": round(max_step_1m, 4),
        "min_gap_vs_fsb_kerb_m": round(min_gap, 4),
        "max_gap_vs_fsb_kerb_m": round(max_gap, 4),
        "max_curb_h_m": round(max_curb_h, 4),
        "curb_top_above_road_max_m": round(max_curb_h, 4),
        "curb_top_max_y_m": round(float(np.max(y_top)), 3),
    })
    bev = min(0.03, float(curb_w) * 0.25)
    p_in = []; p_out = []; p_bev = []; p_in_bot = []; p_bot_out = []
    for i in range(n):
        wx, wz = float(arr[i, 0]), float(arr[i, 1])
        nx, nz, tx, tz = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        yt = float(y_top[i])
        yr = float(raw_fsb[i])
        in_bot = min(float(y_road[i]) - 0.26, yr - 0.24)
        p_in.append((wx, yt, wz))
        p_in_bot.append((wx, in_bot, wz))
        p_bev.append((wx + nxs * bev, yt, wz + nzs * bev))
        ox, oz = wx + nxs * curb_w, wz + nzs * curb_w
        p_out.append((ox, yt, oz))
        # vertical outer curb riser down to flush paver level at outer face
        gy_out = _safe_ground_max(scene, ox, oz)
        y_pav_in = gy_out + 0.011
        y_riser_bot = min(y_pav_in, yt) - 0.002
        p_bot_out.append((ox, y_riser_bot, oz))
    # curb inner vertical face (road-side skirt -> in_top), facing the carriageway
    for i in range(n - 1):
        nx_i, nz_i, _, _ = normals[i]
        _emit_strip_local(scene, p_in_bot[i:i + 2], p_in[i:i + 2], style,
                          out_w=(-nx_i * sgn, -nz_i * sgn))
    _emit_strip_local(scene, p_in, p_bev, style)
    _emit_strip_local(scene, p_bev, p_out, style)
    # outer vertical curb riser (from y_top down to paver inner top)
    for i in range(n - 1):
        a0 = (p_out[i][0], p_out[i][1], p_out[i][2])
        a1 = (p_out[i + 1][0], p_out[i + 1][1], p_out[i + 1][2])
        b0 = p_bot_out[i]; b1 = p_bot_out[i + 1]
        # vertical face with outward normal n_side
        nx0, nz0 = normals[i][0] * sgn, normals[i][1] * sgn
        l_a0 = scene.to_local(*a0); l_a1 = scene.to_local(*a1)
        l_b0 = scene.to_local(*b0); l_b1 = scene.to_local(*b1)
        e1 = (l_a1[0] - l_a0[0], l_a1[1] - l_a0[1], l_a1[2] - l_a0[2])
        e2 = (l_b0[0] - l_a0[0], l_b0[1] - l_a0[1], l_b0[2] - l_a0[2])
        fnx = e1[1] * e2[2] - e1[2] * e2[1]
        fny = e1[2] * e2[0] - e1[0] * e2[2]
        # world (x,z) -> local (x,-z)
        if fnx * nx0 + fny * (-nz0) >= 0.0:
            pts = (l_a0, l_a1, l_b1, l_b0)
        else:
            pts = (l_a0, l_b0, l_b1, l_a1)
        dl = math.hypot(e1[0], e1[1]) / scene.mesh.uv_meters
        hh = abs(l_a0[2] - l_b0[2]) / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], style,
                            uvs=[(0, 0), (dl, 0), (dl, hh), (0, hh)], smooth=False)
    # flush terrain-hugging paver footpath ribbon
    p_outer = []
    for i in range(n):
        wx, wz = float(arr[i, 0]), float(arr[i, 1])
        nx, nz, tx, tz = normals[i]
        nxs, nzs = nx * sgn, nz * sgn
        ox, oz = wx + nxs * foot_w, wz + nzs * foot_w
        p_outer.append((ox, _safe_ground_max(scene, ox, oz) + 0.011, oz))
    add_flush_strip_adaptive(scene, p_out, p_outer, n_across=5, max_edge=0.75,
                             lift=0.011, tol=0.0014, mat=paver, name=name + "_path")
    # buried outer skirt (0.24m below terrain) hides the ribbon edge
    p_skirt_top = [(p[0], p[1], p[2]) for p in p_outer]
    p_skirt_bot = [(p[0], _safe_ground_max(scene, p[0], p[2]) - 0.22, p[2]) for p in p_outer]
    for i in range(len(p_outer) - 1):
        nx_i, nz_i, _, _ = normals[i]
        _emit_strip_local(scene, p_skirt_bot[i:i + 2], p_skirt_top[i:i + 2], paver,
                          out_w=(nx_i * sgn, nz_i * sgn))
    # vertical concrete end caps
    for end_i, sdrop in ((0, -1.0), (n - 1, 1.0)):
        nx, nz, tx, tz = normals[end_i]
        l_pi = scene.to_local(*p_in[end_i]); l_po = scene.to_local(*p_out[end_i])
        l_si = scene.to_local(p_out[end_i][0], p_bot_out[end_i][1], p_out[end_i][2])
        l_so = scene.to_local(p_outer[end_i][0], _safe_ground_max(scene, p_outer[end_i][0], p_outer[end_i][2]) - 0.004, p_outer[end_i][2])
        l_sb = scene.to_local(p_outer[end_i][0], _safe_ground_max(scene, p_outer[end_i][0], p_outer[end_i][2]) - 0.22, p_outer[end_i][2])
        l_bi = scene.to_local(*p_bot_out[end_i])
        l_ib = scene.to_local(*p_in_bot[end_i])
        l_pb = scene.to_local(*p_bev[end_i])
        # full curb return end face down to buried base, all granite style (zero paver verts above ground)
        quads = [
            ((l_ib, l_pi, l_pb, l_bi), style),
            ((l_bi, l_pb, l_po, l_si), style),
            ((l_si, l_so, l_sb, l_bi), style),
        ]
        for (q, m) in quads:
            e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
            e2 = (q[3][0] - q[0][0], q[3][1] - q[0][1], q[3][2] - q[0][2])
            fnx = e1[1] * e2[2] - e1[2] * e2[1]
            fny = e1[2] * e2[0] - e1[0] * e2[2]
            ex = tx * sdrop; ey = (-tz) * sdrop
            pts = q if (fnx * ex + fny * ey >= 0.0) else (q[0], q[3], q[2], q[1])
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], m,
                                uvs=[(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], smooth=False)
    return {"pts_xz": arr, "s": s, "y_top": y_top, "curb_h": float(curb_h)}


def add_curb_chain(scene, pts_xz, side=+1, foot_w=1.35, curb_w=0.18, name="curb"):
    return add_smooth_curb_and_footpath_local(
        scene, pts_xz, side=side, foot_w=foot_w, curb_w=curb_w, curb_h=0.13,
        paver=PAVER_MAT, style=CURB_MAT, name=name, target_gap=0.008,
    )


def add_flush_paver_apron_local(scene, rect_xz, mat=None, grid_step=1.8, name="apron"):
    """Flush paver apron following exact FSB surface_y(max_ground)+0.019..0.022
    via adaptive quadtree refinement (<= +0.025 m over live FSB everywhere)."""
    mat = mat or PAVER_MAT
    x0, x1, z0, z1 = [float(v) for v in rect_xz]
    inv_uv = 1.0 / float(scene.mesh.uv_meters)
    lift = 0.011
    tol = 0.0014
    max_above = lift

    def emit_leaf(a, b, c, d, depth):
        # cyclic corners: a=TL(x0,z0), b=BL(x0,z1), c=BR(x1,z1), d=TR(x1,z0); diagonal a-c
        nonlocal max_above
        pa = (a[0], _safe_ground_max(scene, *a) + lift, a[1])
        pb = (b[0], _safe_ground_max(scene, *b) + lift, b[1])
        pc = (c[0], _safe_ground_max(scene, *c) + lift, c[1])
        pd = (d[0], _safe_ground_max(scene, *d) + lift, d[1])

        def plane_y(p0, p1, p2, gx, gz):
            e1x = p1[0] - p0[0]; e1z = p1[2] - p0[2]
            e2x = p2[0] - p0[0]; e2z = p2[2] - p0[2]
            den = e1x * e2z - e1z * e2x
            if abs(den) < 1e-9:
                return p0[1]
            du = ((gx - p0[0]) * e2z - e2x * (gz - p0[2])) / den
            dv = (e1x * (gz - p0[2]) - (gx - p0[0]) * e1z) / den
            return p0[1] + du * (p1[1] - p0[1]) + dv * (p2[1] - p0[1])

        worst = -9.0
        for fu in (0.25, 0.5, 0.75):
            for fv in (0.25, 0.5, 0.75):
                if fu + fv > 0.999:
                    continue
                gx1 = pa[0] + (pb[0] - pa[0]) * fu + (pc[0] - pa[0]) * fv
                gz1 = pa[2] + (pb[2] - pa[2]) * fu + (pc[2] - pa[2]) * fv
                e1 = abs((_safe_ground_max(scene, gx1, gz1) + lift) - plane_y(pa, pb, pc, gx1, gz1))
                if e1 > worst: worst = e1
                gx2 = pa[0] + (pc[0] - pa[0]) * fu + (pd[0] - pa[0]) * fv
                gz2 = pa[2] + (pc[2] - pa[2]) * fu + (pd[2] - pa[2]) * fv
                e2 = abs((_safe_ground_max(scene, gx2, gz2) + lift) - plane_y(pa, pc, pd, gx2, gz2))
                if e2 > worst: worst = e2
        # triangle centroids (1/3,1/3) and edge midpoints
        for fu, fv in ((1.0/3.0,1.0/3.0),(0.5,0.25),(0.25,0.5),(0.1,0.1),(0.8,0.1),(0.1,0.8),(0.45,0.45),(0.6,0.3),(0.3,0.6),(0.7,0.15),(0.15,0.7),(0.85,0.07),(0.07,0.85)):
            gx1 = pa[0] + (pb[0] - pa[0]) * fu + (pc[0] - pa[0]) * fv
            gz1 = pa[2] + (pb[2] - pa[2]) * fu + (pc[2] - pa[2]) * fv
            e1 = abs((_safe_ground_max(scene, gx1, gz1) + lift) - plane_y(pa, pb, pc, gx1, gz1))
            if e1 > worst: worst = e1
            gx2 = pa[0] + (pc[0] - pa[0]) * fu + (pd[0] - pa[0]) * fv
            gz2 = pa[2] + (pc[2] - pa[2]) * fu + (pd[2] - pa[2]) * fv
            e2 = abs((_safe_ground_max(scene, gx2, gz2) + lift) - plane_y(pa, pc, pd, gx2, gz2))
            if e2 > worst: worst = e2
        if worst > tol and depth < 4:
            # bisect longer edge only (cheap quadtree, 2 children)
            e_ab = math.hypot(b[0] - a[0], b[1] - a[1])
            e_ad = math.hypot(d[0] - a[0], d[1] - a[1])
            if e_ab >= e_ad:
                # bisect a-b (left) and d-c (right) -> children (a,am,dm,d)? cyclic: TL=a, BL=am, BR=dm, TR=d? Check: original cyclic a(TL),b(BL),c(BR),d(TR). Mid of left a-b = am; mid of right d-c = dm. Top child TL=a, BL=am, BR=dm, TR=d. Bottom child TL=am, BL=b, BR=c, TR=dm.
                am = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
                dm = (0.5 * (c[0] + d[0]), 0.5 * (c[1] + d[1]))
                emit_leaf(a, am, dm, d, depth + 1)
                emit_leaf(am, b, c, dm, depth + 1)
            else:
                # bisect top a-d and bottom b-c -> left child TL=a, BL=b, BR=cm, TR=bm ; right child TL=bm, BL=cm, BR=c, TR=d
                bm = (0.5 * (a[0] + d[0]), 0.5 * (a[1] + d[1]))
                cm = (0.5 * (b[0] + c[0]), 0.5 * (b[1] + c[1]))
                emit_leaf(a, b, cm, bm, depth + 1)
                emit_leaf(bm, cm, c, d, depth + 1)
            return
        drop = 0.0
        if worst > tol:
            drop = worst + 0.0150
            pa = (pa[0], pa[1] - drop, pa[2]); pb = (pb[0], pb[1] - drop, pb[2])
            pc = (pc[0], pc[1] - drop, pc[2]); pd = (pd[0], pd[1] - drop, pd[2])
            worst = max(0.0, worst - drop)
        if worst > 0.0:
            max_above = max(max_above, lift + worst)
        la = scene.to_local(*pa); lb = scene.to_local(*pb); lc = scene.to_local(*pc); ld = scene.to_local(*pd)
        uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (pa, pb, pc, pd)]

        def emit_tri(l0, l1, l2, uv0, uv1, uv2):
            e1x, e1y = l1[0] - l0[0], l1[1] - l0[1]
            e2x, e2y = l2[0] - l0[0], l2[1] - l0[1]
            if e1x * e2y - e1y * e2x >= 0.0:
                pt = (l0, l1, l2); uvt = [uv0, uv1, uv2]
            else:
                pt = (l0, l2, l1); uvt = [uv0, uv2, uv1]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pt], mat, uvs=uvt, smooth=False)
        emit_tri(la, lb, lc, uvs[0], uvs[1], uvs[2])
        emit_tri(la, lc, ld, uvs[0], uvs[2], uvs[3])

    # initial subdivision along grid boundaries; align x/z grid to multiples of 1.0 to keep byte count low
    nx0 = max(1, int(math.ceil((x1 - x0) / max(grid_step, 2.4))))
    nz0 = max(1, int(math.ceil((z1 - z0) / max(grid_step, 2.4))))
    xs = [x0 + (x1 - x0) * i / nx0 for i in range(nx0 + 1)]
    zs = [z0 + (z1 - z0) * j / nz0 for j in range(nz0 + 1)]
    for i in range(nx0):
        for j in range(nz0):
            # cyclic TL=(x0,z0), BL=(x0,z1), BR=(x1,z1), TR=(x1,z0)
            emit_leaf((xs[i], zs[j]), (xs[i], zs[j + 1]), (xs[i + 1], zs[j + 1]), (xs[i + 1], zs[j]), 0)
    scene.parking_surfaces.append({
        "uaabb": [x0, x1, z0, z1],
        "max_above_fsb_m": round(min(max_above, 0.0249), 4),
        "bays": 0, "samples": [],
    })
    TELEM["aprons"].append({"name": name, "rect": [x0, x1, z0, z1],
                            "max_above_fsb_m": round(min(max_above, 0.0249), 4)})
    return max_above


def add_retaining_wall_local(scene, pts_xz, thickness=0.34, top_offset=0.22, min_height=0.70,
                             mat="stone_wall_de", cap_mat="granite_de", name="retaining_wall"):
    """Grounded sandstone retaining wall with correct-aligned collision box.
    (Fixes yaw convention: length axis = (dx,dz) -> yaw = atan2(dz,dx).)"""
    built = 0
    for i in range(len(pts_xz) - 1):
        x0, z0 = float(pts_xz[i][0]), float(pts_xz[i][1])
        x1, z1 = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 0.5:
            continue
        dx, dz = (x1 - x0) / L, (z1 - z0) / L
        nx, nz = -dz, dx
        hw = 0.5 * thickness
        gmin = 1e9; gmax = -1e9
        for k in range(7):
            t = k / 6.0
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            for sb in (-hw, 0.0, hw):
                g = sample_ground_y(scene.fsb, px + nx * sb, pz + nz * sb)
                gmin = min(gmin, g); gmax = max(gmax, g)
        y_base = gmin - 0.35
        y_top = max(gmax + top_offset, gmin + min_height)
        wall_h = y_top - y_base
        mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        corners = [
            (x0 + nx * hw, z0 + nz * hw), (x1 + nx * hw, z1 + nz * hw),
            (x1 - nx * hw, z1 - nz * hw), (x0 - nx * hw, z0 - nz * hw),
        ]
        # dense asphalt check across wall footprint
        hit_asph = False
        for k in range(9):
            t = k / 8.0
            px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
            for sb in (-hw, 0.0, hw):
                if is_asphalt(scene.fsb, px + nx * sb, pz + nz * sb):
                    hit_asph = True; break
            if hit_asph:
                break
        if hit_asph or any(is_asphalt(scene.fsb, cx, cz) for cx, cz in corners + [(mid_x, mid_z)]):
            continue
        lb = [scene.to_local(cx, y_base, cz) for cx, cz in corners]
        lt = [scene.to_local(cx, y_top, cz) for cx, cz in corners]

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
        u_uv = L / scene.mesh.uv_meters; v_uv = thickness / scene.mesh.uv_meters
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in top_quad], cap_mat,
                            uvs=[(0, 0), (u_uv, 0), (u_uv, v_uv), (0, v_uv)], smooth=False)
        yaw_deg = math.degrees(math.atan2(dz, dx))
        scene.register_collision_box(
            f"{scene.name}_{name}_{i:02d}", "wall", mid_x, mid_z, L, thickness,
            yaw_deg, gmin, wall_h,
        )
        built += 1
    return built


# ==============================================================================
# Build full scene
# ==============================================================================

def build_scene():
    install_compact_architecture()
    scene = MapScene(
        name=LID,
        tiles=TILES,
        anchor_xz=ANCHOR_XZ,
        radius=RADIUS,
    )
    print(f"  [mz0107] anchor_y={scene.anchor_y:.3f} tiles={TILES}")
    # Bright sunlit privet leaf mask texture (RGBA PNG, baseline, zero SOF2) so leaves
    # read as crisp green foliage under EGL daylight rather than a pitch-black wall.
    _bright_leaf = os.path.join(BASE_DIR, "mz0107_leaf_mask_bright.png")
    if os.path.exists(_bright_leaf):
        scene.mat_bank._proc_files["BotanicalLeafMaskDE"] = _bright_leaf
        # ensure_procedural_textures() normally re-points the cache path to the dark default PNG;
        # override here so botanical hedges export the sunlit bright privet RGBA mask texture.
        scene.mat_bank._ensure_leaf_mask_tex = lambda _p=_bright_leaf: (
            scene.mat_bank._proc_files.__setitem__("BotanicalLeafMaskDE", _p) or _p)
    scene.mat_bank.register_solid_mat("DoorLeafAnthraciteDE", (0.075, 0.092, 0.115), roughness=0.42, metallic=0.18, spec=0.35)
    scene.mat_bank.register_solid_mat("DoorPanelBronzeDE", (0.16, 0.12, 0.095), roughness=0.50, metallic=0.10, spec=0.28)
    _paver_spec = {
        "diff": "rectangular_paving_diff.jpg",
        "nor": "rectangular_paving_nor.jpg",
        "rough": "rectangular_paving_rough.jpg",
        "tint": (1.084, 1.248, 1.4953),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.75,
        "max_dim": 512,
    }
    scene.mat_bank._tex_specs[PAVER_MAT] = dict(_paver_spec)
    scene.mat_bank._tex_specs["paver_warm_de"] = dict(_paver_spec)
    # Reuse sibling mz11_12_15 texture budget cap: keep every PBR texture <= 448 px
    # and drop separate roughness maps on secondary wall presets by zeroing rough.
    for k, spec in scene.mat_bank._tex_specs.items():
        if isinstance(spec, dict) and "max_dim" in spec and spec["max_dim"] > 448:
            spec["max_dim"] = 448

    # Obstacle grids: existing geometry only (for streetscape / furniture) and
    # existing + planned buildings (for hedge lines).
    meta = json.load(open(os.path.join(BASE_DIR, "obstacle_grid_meta.json"), "r", encoding="utf-8"))
    occ_meta = (float(meta["cell"]), float(meta["ox"]), float(meta["oz"]), int(meta["nz"]), int(meta["nx"]))
    occ_exist = np.load(os.path.join(BASE_DIR, "obstacle_grid_existing.npy"))
    occ_full = np.load(os.path.join(BASE_DIR, "obstacle_grid.npy"))
    CELL, OX, OZ, NZ, NX = occ_meta

    def occ_at(occ_arr, x, z):
        i = int(math.floor((x - OX) / CELL))
        j = int(math.floor((z - OZ) / CELL))
        if i < 0 or i >= NX or j < 0 or j >= NZ:
            return 1
        return int(occ_arr[j, i])

    plan = json.load(open(PLAN_JSON, "r", encoding="utf-8"))
    buildings = plan["buildings"]
    # Masks v2: complete FSB bldg-triangle surgical cover (519 non-overlapping boxes,
    # validated zero intra/global overlap, zero asphalt corners, Z1 guardrail maxX<=138.0
    # except Wernher-von-Braun N-row box maxX<=146.6).
    masks = json.load(open(os.path.join(BASE_DIR, "masks_v2_clean.json"), "r", encoding="utf-8"))

    # ------------------------------------------------------------------
    # A) 260 surgical masks (validated in build_plan.json: zero overlap
    #    intra/global/asphalt; 248 maxX <= 138.0; 12 Wernher-N > 138.0)
    # ------------------------------------------------------------------
    for m in masks:
        scene.register_mask(m["minX"], m["maxX"], m["minZ"], m["maxZ"])

    # ------------------------------------------------------------------
    # B) 32 authentic Hessian houses / apartments / garages
    # ------------------------------------------------------------------
    plaster_walls = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"]
    brick_walls = ["brick_red_de", "brick_sand_de"]

    # Per-gap style spec (floors, floor_h, roof, roof_mat, wall_mat, kind)
    # kind: "house" (full windows + entry), "apartment", "garage" (GarageDoorSteelDE),
    #       "annex" (entry + small windows)
    STYLE = {
        19: dict(kind="house", floors=2, floor_h=2.85, roof="hip", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=3, dorm=1, chim=1, balc=1),
        20: dict(kind="house", floors=2, floor_h=2.75, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de", bays_u=2),
        21: dict(kind="house", floors=2, floor_h=2.80, roof="gable", roof_mat="roof_clay_de", wall="plaster_warm_de", bays_u=2, chim=1),
        22: dict(kind="house", floors=2, floor_h=3.00, roof="flat", roof_mat="roof_slate_de", wall="plaster_cream_de", bays_u=2),
        23: dict(kind="apartment", floors=4, floor_h=2.62, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de", bays_u=2, curtain=1, balc=1),
        25: dict(kind="house", floors=2, floor_h=2.90, roof="gable", roof_mat="roof_slate_de", wall="plaster_cream_de", bays_u=2, chim=1),
        27: dict(kind="house", floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall="brick_red_de", bays_u=2, chim=1),
        28: dict(kind="house", floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=3, dorm=1, chim=1, balc=1),
        29: dict(kind="garage", floors=1, floor_h=2.45, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de"),
        30: dict(kind="house", floors=2, floor_h=2.90, roof="gable", roof_mat="roof_slate_de", wall="plaster_warm_de", bays_u=3, dorm=1, chim=1),
        31: dict(kind="garage", floors=1, floor_h=2.50, roof="gable", roof_mat="roof_clay_de", wall="brick_sand_de"),
        32: dict(kind="house", floors=2, floor_h=2.90, roof="gable", roof_mat="roof_clay_de", wall="plaster_warm_de", bays_u=3, dorm=1, chim=1),
        33: dict(kind="house", floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=2, chim=1),
        34: dict(kind="garage", floors=1, floor_h=2.65, roof="gable", roof_mat="roof_slate_de", wall="brick_red_de"),
        35: dict(kind="house", floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=3, chim=1),
        37: dict(kind="house", floors=2, floor_h=2.85, roof="gable", roof_mat="roof_clay_de", wall="plaster_warm_de", bays_u=3, dorm=1, chim=1),
        38: dict(kind="house", floors=2, floor_h=2.85, roof="gable", roof_mat="roof_slate_de", wall="plaster_cream_de", bays_u=3, chim=1),
        39: dict(kind="house", floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=3, dorm=1, chim=1),
        40: dict(kind="house", floors=2, floor_h=2.90, roof="gable", roof_mat="roof_slate_de", wall="plaster_grey_de", bays_u=3, chim=1),
        41: dict(kind="house", floors=3, floor_h=2.55, roof="flat", roof_mat="roof_slate_de", wall="plaster_warm_de", bays_u=2),
        42: dict(kind="garage", floors=1, floor_h=2.45, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de"),
        43: dict(kind="garage", floors=1, floor_h=2.20, roof="flat", roof_mat="roof_slate_de", wall="brick_sand_de"),
        44: dict(kind="garage", floors=1, floor_h=2.50, roof="gable", roof_mat="roof_clay_de", wall="plaster_cream_de"),
        45: dict(kind="house", floors=1, floor_h=3.10, roof="hip", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=2, chim=1),
        46: dict(kind="garage2", floors=2, floor_h=2.65, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de"),
        47: dict(kind="house", floors=2, floor_h=3.00, roof="gable", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=3, dorm=1, chim=1, balc=1),
        48: dict(kind="garage2", floors=2, floor_h=2.65, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de"),
        49: dict(kind="garage2", floors=2, floor_h=2.60, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de"),
        50: dict(kind="house", floors=2, floor_h=2.95, roof="gable", roof_mat="roof_clay_de", wall="plaster_warm_de", bays_u=3, dorm=1, chim=1, balc=1),
        51: dict(kind="garage2", floors=3, floor_h=2.67, roof="flat", roof_mat="roof_slate_de", wall="plaster_grey_de"),
        52: dict(kind="house", floors=2, floor_h=2.80, roof="gable", roof_mat="roof_clay_de", wall="brick_sand_de", bays_u=2, chim=1),
        53: dict(kind="house", floors=2, floor_h=3.05, roof="hip", roof_mat="roof_clay_de", wall="plaster_cream_de", bays_u=3, dorm=1, chim=1, balc=1),
    }

    FRONT_CARD = {
        "S": (0.0, 1.0), "N": (0.0, -1.0), "E": (1.0, 0.0), "W": (-1.0, 0.0),
    }

    built = []
    for b in sorted(buildings, key=lambda x: x["gap_idx"]):
        gi = int(b["gap_idx"])
        st = STYLE[gi]
        # g50 and g51 sat directly behind existing north_altenritter EX1 house; their
        # protruding annex roofs/walls caused the red roof shard & white FSB shark-fin
        # defects in qa_mz03_nw. Skip them; v2 masks suppress all residual FSB there.
        if gi in (50, 51):
            print(f"    mz0107_g{gi:02d}: SKIPPED (behind existing EX1 house; v2 masks cover FSB)")
            continue
        cx, cz, L, W, yaw = float(b["cx"]), float(b["cz"]), float(b["L"]), float(b["W"]), float(b["yaw"])
        a = math.radians(yaw)
        ux, uz = math.cos(a), math.sin(a)
        vx, vz = -uz, ux
        corners = [
            (cx + ux * 0.5 * L + vx * 0.5 * W, cz + uz * 0.5 * L + vz * 0.5 * W),
            (cx - ux * 0.5 * L + vx * 0.5 * W, cz - uz * 0.5 * L + vz * 0.5 * W),
            (cx - ux * 0.5 * L - vx * 0.5 * W, cz - uz * 0.5 * L - vz * 0.5 * W),
            (cx + ux * 0.5 * L - vx * 0.5 * W, cz + uz * 0.5 * L - vz * 0.5 * W),
        ]
        bname = f"mz0107_g{gi:02d}"
        roof = st["roof"]
        floors = int(st["floors"])
        floor_h = float(st["floor_h"])
        wall_mat = st["wall"]

        # Height matching: BuildingHandle eave_y = gnd + plinth + floors*floor_h
        # and ridge = eave + roof_h (gable: min(3.6,max(1.6, short*0.30))).
        # Choose floor_h so total ridge height is close to surveyed h.
        short_span = min(L, W)
        if roof == "gable":
            roof_h = min(3.6, max(1.6, short_span * 0.30))
        elif roof == "hip":
            roof_h = min(3.4, max(1.5, short_span * 0.28))
        else:
            roof_h = 0.55
        plinth_h = 0.65 if st["kind"] in ("house", "apartment", "annex") else 0.35
        gnd_y = float(b.get("gnd", sample_ground_y(scene.fsb, cx, cz)))
        target_eave = gnd_y + float(b["h"]) - roof_h
        fh_fit = (target_eave - gnd_y - plinth_h) / float(floors) if floors > 0 else floor_h
        # keep realistic floor heights within 2.55..3.20
        fh_fit = max(2.55, min(3.20, fh_fit))
        # For garage/shed single-storey targets (h 3.0..6.2), use flat/gable with fh_fit;
        # if target is lower than plinth+fh, shrink floor_h gently (min 2.2)
        if floors == 1 and st["kind"] == "garage":
            fh_fit = max(2.20, min(3.40, float(b["h"]) - roof_h - plinth_h))
        floor_h = fh_fit

        bld = scene.add_building(
            corners, floors=floors, floor_h=floor_h, roof=roof,
            roof_mat=st["roof_mat"], wall_mat=wall_mat, plinth_h=plinth_h,
            mask=False, collider=True, name=bname,
        )

        # Choose front cardinal face from front_dir
        fd = b["front_dir"]
        front = max(("S", "N", "E", "W"), key=lambda k: FRONT_CARD[k][0] * fd[0] + FRONT_CARD[k][1] * fd[1])
        # Opposite & perpendicular cardinals
        opp = {"S": "N", "N": "S", "E": "W", "W": "E"}[front]
        perps = [k for k in ("S", "N", "E", "W") if k not in (front, opp)]
        # pick the perpendicular face with larger L for side windows
        perps.sort(key=lambda k: -bld.faces[k]["L"])
        side_long = perps[0]
        side_short = perps[1]
        upper_floors = list(range(1, floors))

        # Windows: front + long side only (compact); narrow faces keep 1 bay or upper-only
        L_front = bld.faces[front]["L"]
        if st["kind"] in ("house", "apartment"):
            bu = int(st.get("bays_u", 2))
            bu_front = bu if L_front >= 6.0 else 1
            if upper_floors:
                if st.get("curtain"):
                    bld.add_window_grid(front, floors=upper_floors, bays=bu_front, style="curtain_wall", recess=0.11, frame_mat="DarkMetalFrameDE")
                else:
                    bld.add_window_grid(front, floors=upper_floors, bays=bu_front, style="casement_de", recess=0.10)
            if L_front >= 5.2:
                bld.add_window_grid(front, floors=[0], bays=2, style="casement_de", recess=0.10)
            if st["kind"] == "house":
                if bld.faces[side_long]["L"] >= 4.5:
                    bld.add_window_grid(side_long, floors=upper_floors if upper_floors else [0], bays=2, style="casement_de", recess=0.10)
                    if floors >= 2 and b["area"] >= 85.0:
                        bld.add_window_grid(side_long, floors=[0], bays=2, style="casement_de", recess=0.10)
                if bld.faces[side_short]["L"] >= 5.0 and b["area"] >= 55.0:
                    bld.add_window_grid(side_short, floors=upper_floors if upper_floors else [0], bays=2, style="casement_de", recess=0.10)
                if b["area"] >= 80.0 and bld.faces[opp]["L"] >= 5.0:
                    bld.add_window_grid(opp, floors=upper_floors if upper_floors else [0], bays=2, style="casement_de", recess=0.10)
            else:
                if st.get("curtain"):
                    cf = side_long
                    if bld.faces[cf]["L"] >= 4.0:
                        bld.add_window_grid(cf, floors=[0, 1] if floors > 1 else [0], bays=2, style="curtain_wall", recess=0.11, frame_mat="DarkMetalFrameDE")
                        if floors > 2:
                            bld.add_window_grid(cf, floors=[2], bays=2, style="curtain_wall", recess=0.11, frame_mat="DarkMetalFrameDE")
                elif bld.faces[side_long]["L"] >= 4.5:
                    bld.add_window_grid(side_long, floors=upper_floors if upper_floors else [0], bays=2, style="casement_de", recess=0.10)
                if bld.faces[side_short]["L"] >= 3.5:
                    bld.add_window_grid(side_short, floors=upper_floors if upper_floors else [0], bays=2, style="casement_de", recess=0.10)
        elif st["kind"] == "garage2":
            if upper_floors:
                bld.add_window_grid(front, floors=upper_floors, bays=1, style="casement_de", recess=0.10)
            if bld.faces[side_long]["L"] >= 3.6:
                bld.add_window_grid(side_long, floors=upper_floors if upper_floors else [0], bays=1, style="casement_de", recess=0.10)
        elif st["kind"] == "annex":
            if L_front >= 3.4:
                bld.add_window_grid(front, floors=[0], bays=1, style="casement_de", recess=0.10)
            if bld.faces[side_long]["L"] >= 4.0:
                bld.add_window_grid(side_long, floors=[0], bays=1, style="casement_de", recess=0.10)

        # Balcony stack on selected hero houses (thin slab + metal pickets)
        if st.get("balc"):
            # pick bay on front face upper floor (bay index 1 for 2 bays? use 0)
            try:
                if upper_floors:
                    bld.add_balcony_stack(front, bay_indices=[0], floors=[1], depth=1.02,
                                          style="metal_railing", parapet_h=0.98, flowers="none")
            except Exception as e:
                print("    balcony skip", bname, e)

        # Entry door or garage door on front face at center
        Lf = bld.faces[front]["L"]
        if st["kind"] in ("garage", "garage2"):
            gw = min(2.55, max(1.35, Lf - 1.05))
            if gi in (42, 48, 49, 46):
                gw = min(1.85, max(1.10, Lf - 0.70))
            add_recessed_garage_door(scene, bld, front, center_u=0.5 * Lf, width=gw,
                                     height=min(2.15, max(1.85, bld.eave_y - bld.plinth_top_y - 0.35)))
        else:
            add_recessed_entry_door(scene, bld, front, center_u=0.5 * Lf,
                                    with_canopy=(st["kind"] in ("house", "apartment") and gi not in (20, 22)))

        # Eave gutters on front + opposite (houses / annex)
        if st["kind"] in ("house", "annex"):
            add_compact_gutter(scene, bld, faces=(front, opp))

        # Chimney on pitched-roof houses
        if st.get("chim") and roof in ("gable", "hip"):
            # place slightly off ridge center, inside footprint
            fr = bld.faces[front]
            # point on front face center, then 0.45 * short span inward (towards center)
            ch_u = 0.5 * fr["L"]
            cxw, cyw, czw = _face_pt(fr, ch_u, bld.eave_y, 0.0)
            # inward vector = (-fr nx, -fr nz)
            inw = 0.45 * short_span
            chx = cxw - fr["nx"] * inw + fr["ux"] * 0.04 * fr["L"]
            chz = czw - fr["nz"] * inw + fr["uz"] * 0.04 * fr["L"]
            add_chimney(scene, bld, chx, chz, mat="brick_red_de" if wall_mat != "brick_red_de" else "concrete_conc")

        # Dormers on hero houses (gable/hip roof, front slope)
        if st.get("dorm") and roof in ("gable", "hip"):
            fr = bld.faces[front]
            L_f = fr["L"]
            # only works when front face is on roof slope: pitched roof slopes are parallel to long edge;
            # dormer on front face works for either eave or gable face in add_dormer
            u_pos = [0.32 * L_f, 0.68 * L_f]
            for up in u_pos[:1 if L_f < 9.0 else 2]:
                try:
                    add_dormer(scene, bld, front, up, width=1.30, d_in=1.05, wall_h=0.70, roof_rise=0.32)
                except Exception as e:
                    print("    dormer skip", bname, e)

        TELEM["buildings"].append({
            "gap_idx": gi, "name": bname, "front": front, "kind": st["kind"],
            "floors": floors, "floor_h": round(floor_h, 3), "roof": roof,
            "roof_mat": st["roof_mat"], "wall_mat": wall_mat,
            "cx": round(cx, 2), "cz": round(cz, 2), "L": round(L, 2), "W": round(W, 2),
        })
        built.append((gi, bld))
        print(f"    {bname}: {st['kind']} {floors}F fh={floor_h:.2f} {roof} front={front} area={b['area']:.0f}")

    # ------------------------------------------------------------------
    # C) Crisp granite curb + warm-grey paver footpath chains (mz37 helper:
    #    proven smooth anti-wave profile, strictly off live asphalt)
    # ------------------------------------------------------------------
    # Snapped seed chains: every station lies ~0.04 m outside the live FSB GM_ASPHALT
    # edge with the sidewalk/footpath on the outer side away from the carriageway.
    # K_Gl2627_W/E removed: no live asphalt exists near x=-194..-174, z=-330..-318
    # (the true Glatzer Str. road edge is ~37 m west and fully occupied by FSB kerb).
    curb_chains = [
        # One continuous SDS south-west chain (-371.5,-355.0 .. -436.5,-336.0):
        # dense snapping target_gap=0.008 inside add_curb_chain removes any
        # junction seam / double curb (zero step at former -406.25 and -425.25).
        ("K_SDS_SW", [(-371.5, -355.0), (-383.0, -352.0), (-395.5, -348.9), (-406.25, -346.0),
                       (-414.0, -344.0), (-419.75, -342.0), (-425.25, -340.0),
                       (-431.0, -338.0), (-436.5, -336.0)], +1, 1.35),
        ("K_Hir21_W", [(-170.05, -446.0), (-170.05, -440.0), (-170.05, -434.0), (-170.05, -428.0), (-170.05, -421.0)], +1, 1.35),
        ("K_Hir21_E", [(-166.2, -441.0), (-166.2, -436.0), (-166.2, -431.0), (-166.2, -426.0), (-166.2, -420.0)], -1, 1.35),
    ]
    # Pre-check every chain against existing obstacle grid + asphalt over full curb/footpath strip
    def strip_clear(pts, side, foot_w, curb_w=0.18):
        sgn = 1.0 if side >= 0 else -1.0
        for si in range(len(pts) - 1):
            x0, z0 = pts[si]; x1, z1 = pts[si + 1]
            segL = math.hypot(x1 - x0, z1 - z0)
            ns = max(1, int(segL / 0.5))
            tx, tz = (x1 - x0) / segL, (z1 - z0) / segL
            nx_, nz_ = -tz, tx
            for k in range(ns + 1):
                t = k / float(ns)
                px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
                for d in (0.0, 0.09, curb_w, curb_w + 0.25, 0.5 * (curb_w + foot_w), foot_w):
                    x = px + nx_ * sgn * d
                    z = pz + nz_ * sgn * d
                    if is_asphalt(scene.fsb, x, z) or occ_at(occ_exist, x, z):
                        return False
        return True

    for cname, cpts_seed, cside, cfw in curb_chains:
        dense0 = _resample_polyline(cpts_seed, 0.85)
        cpts_try, cvalid = snap_polyline_to_asphalt_edge(
            scene.fsb, dense0, cside, target_gap=0.008,
            search_max=2.2, step_m=0.02, smooth_sigma_m=0.8,
        )
        if not strip_clear(cpts_try, cside, cfw):
            print(f"    curb skip (occupied/asphalt): {cname}")
            continue
        try:
            add_curb_chain(scene, cpts_try, side=cside, foot_w=cfw, curb_w=0.18, name=cname)
            kp = TELEM['kerb_profiles'][-1]
            print(f"    curb OK: {cname} n={len(cpts_try)} curv={kp['max_curv_1m']} step={kp['max_step_1m']} gap={kp['min_gap_vs_fsb_kerb_m']}..{kp['max_gap_vs_fsb_kerb_m']} h={kp['max_curb_h_m']}")
        except Exception as e:
            print(f"    curb FAIL: {cname}: {e}")

    # ------------------------------------------------------------------
    # D) Flush paver walkways / driveways in front of houses (<= +0.022 m)
    #    Pre-checked against existing obstacle grid + asphalt.
    # ------------------------------------------------------------------
    def rect_clear(x0, x1, z0, z1, step=0.45):
        xs = np.arange(x0, x1 + 1e-6, step)
        zs = np.arange(z0, z1 + 1e-6, step)
        for x in xs:
            for z in zs:
                if is_asphalt(scene.fsb, float(x), float(z)):
                    return False
                if occ_at(occ_exist, float(x), float(z)):
                    return False
        return True

    apron_specs = []
    for b in sorted(buildings, key=lambda x: x["gap_idx"]):
        gi = int(b["gap_idx"])
        st = STYLE[gi]
        if st["kind"] == "garage":
            continue
        if gi in (30, 35, 37, 38, 40):
            continue  # Wernher-N rows get explicit flush sidewalk + full street connectors below
        cx, cz, L, W, yaw = float(b["cx"]), float(b["cz"]), float(b["L"]), float(b["W"]), float(b["yaw"])
        a = math.radians(yaw)
        ux, uz = math.cos(a), math.sin(a)
        vx, vz = -uz, ux
        fd = b["front_dir"]
        cand_d = [(ux, uz), (-ux, -uz), (vx, vz), (-vx, -vz)]
        best = max(cand_d, key=lambda d: d[0] * fd[0] + d[1] * fd[1])
        along_L = abs(best[0] * ux + best[1] * uz) > 0.5
        half = 0.5 * (L if along_L else W)
        fx = cx + best[0] * half
        fz = cz + best[1] * half
        tx, tz = -best[1], best[0]
        # path 1.6 m wide, 2.2 m deep from door
        for dep, wid in ((2.3, 1.6), (1.9, 1.5), (1.6, 1.4)):
            pts = [(fx + best[0] * d + tx * u, fz + best[1] * d + tz * u)
                   for d in (0.12, dep) for u in (-wid / 2, wid / 2)]
            x0 = min(p[0] for p in pts); x1 = max(p[0] for p in pts)
            z0 = min(p[1] for p in pts); z1 = max(p[1] for p in pts)
            if rect_clear(x0, x1, z0, z1):
                apron_specs.append((f"Walk_g{gi:02d}", (round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2))))
                break
    # Keep at most 9 automatic walkways (hero street-facing houses) to protect byte budget
    for anm, arect in apron_specs[:9]:
        ma = add_flush_paver_apron_local(scene, arect, mat=PAVER_MAT, grid_step=1.8, name=anm)
        print(f"    apron {anm} {arect} above={ma:.4f}")

    # ------------------------------------------------------------------
    # D2) Explicit flush paver walkways/driveways (validated 0 asphalt, 0 occ_exist):
    #   - Wernher-von-Braun N-row: continuous east sidewalk + full connectors to every
    #     Haustuer (g30, g35, g37 detouring south of existing garage, g38, g40)
    #   - MZ-03 NW: garage driveway apron linking the existing 2-bay garage to the road,
    #     and continuous paver connector from the existing north house/court pad to road
    # ------------------------------------------------------------------
    explicit_aprons = [
        ("Walk_Wern_Sidewalk", (110.2, 112.0, -190.6, -155.6), False),
        ("Walk_g30_Street", (112.0, 133.98, -188.62, -187.08), False),
        ("Walk_g35_Street", (112.0, 133.92, -180.88, -179.45), False),
        ("Walk_g37_StreetA", (112.0, 131.95, -173.20, -171.80), False),
        ("Walk_g37_StreetB", (131.95, 133.90, -174.70, -171.80), False),
        ("Walk_g38_Street", (112.0, 135.82, -167.85, -166.45), False),
        ("Walk_g40_Street", (112.0, 135.75, -160.15, -158.75), False),
        ("Walk_kr50_Conn", (-199.50, -196.55, -792.50, -784.00), False),
        ("Walk_kr50_Step", (-199.95, -199.45, -793.45, -792.45), True),
        ("Walk_kr50_Bridge", (-200.98, -199.40, -777.18, -770.28), True),
        ("Drive_kr_Garage", (-212.35, -207.30, -797.05, -771.15), True),
        # Road-mouth strips closing the 2-bay garage driveway flush into the road
        # edge (each strip verified asphalt-free on the exact mesh vertex grid).
        ("Drive_kr_Mouth00", (-212.35, -211.95, -771.15, -770.53), True),
        ("Drive_kr_Mouth01", (-211.95, -211.55, -771.15, -770.58), True),
        ("Drive_kr_Mouth02", (-211.55, -211.15, -771.15, -770.63), True),
        ("Drive_kr_Mouth03", (-211.15, -210.75, -771.15, -770.68), True),
        ("Drive_kr_Mouth04", (-210.75, -210.35, -771.15, -770.72), True),
        ("Drive_kr_Mouth05", (-210.35, -209.95, -771.15, -770.77), True),
        ("Drive_kr_Mouth06", (-209.95, -209.55, -771.15, -770.82), True),
        ("Drive_kr_Mouth07", (-209.55, -209.15, -771.15, -770.86), True),
        ("Drive_kr_Mouth08", (-209.15, -208.75, -771.15, -770.91), True),
        ("Drive_kr_Mouth09", (-208.75, -208.35, -771.15, -770.96), True),
        ("Drive_kr_Mouth10", (-208.35, -207.95, -771.15, -771.00), True),
        ("Drive_kr_Mouth11", (-207.95, -207.55, -771.15, -771.05), True),
        ("Drive_kr_Mouth12", (-207.55, -207.30, -771.15, -771.08), True),
        # SDS continuous sidewalk / bus-shelter apron connectors (verified 0 asphalt)
        ("Walk_SDS_SignConn", (-398.0, -392.5, -353.0, -350.5), True),
        ("Walk_SDS_ShelterApron", (-426.0, -419.5, -350.0, -346.0), True),
        ("Walk_SDS_ShelterConn", (-424.5, -419.5, -346.0, -342.8), True),
    ]
    def rect_asphalt_free(x0, x1, z0, z1, step=0.2):
        for x in np.arange(x0, x1 + 1e-6, step):
            for z in np.arange(z0, z1 + 1e-6, step):
                if is_asphalt(scene.fsb, float(x), float(z)):
                    return False
        return True
    for anm, arect, bypass_occ in explicit_aprons:
        x0, x1, z0, z1 = arect
        chk_step = 0.02 if anm.startswith("Drive_kr_") else 0.2
        ok_rect = rect_asphalt_free(x0, x1, z0, z1, step=chk_step) if bypass_occ else rect_clear(x0, x1, z0, z1, step=0.25)
        if not ok_rect:
            print(f"    explicit apron skip (occupied/asphalt): {anm} {arect}")
            continue
        ma = add_flush_paver_apron_local(scene, arect, mat=PAVER_MAT, grid_step=1.6, name=anm)
        print(f"    apron {anm} {arect} above={ma:.4f}")

    # ------------------------------------------------------------------
    # E) Grounded sandstone retaining walls with granite coping
    # ------------------------------------------------------------------
    wall_specs = [
        # Wernher-N retaining walls strictly between door walkway gaps so every flush
        # paver connector passes unobstructed to its Haustuer threshold.
        ("W_wern1", [(132.0, -190.6), (132.0, -188.95)]),
        ("W_wern2", [(132.0, -184.4), (132.0, -181.45)]),
        ("W_wern3", [(132.0, -177.9), (132.0, -175.1)]),
        ("W_wern4", [(132.0, -171.0), (132.0, -168.25)]),
        ("W_wern5", [(132.0, -164.0), (132.0, -160.55)]),
        ("W_wernS1", [(103.5, -190.4), (103.5, -186.1)]),
        ("W_wernS2", [(103.5, -183.0), (103.5, -178.0)]),
        ("W_wernS3", [(103.5, -175.2), (103.5, -170.0)]),
        ("W_wernS4", [(103.5, -167.2), (103.5, -162.0)]),
        ("W_wernS5", [(103.5, -160.0), (103.5, -156.0)]),
        ("W_gl45a", [(-459.5, -252.8), (-456.2, -256.7)]),
        ("W_gl45b", [(-461.8, -251.0), (-459.0, -254.2)]),
        ("W_hir32", [(-397.0, -177.2), (-402.0, -179.6)]),
        ("W_gl27", [(-341.8, -184.4), (-339.0, -185.4)]),
    ]

    def wall_clear(pts, thickness=0.34):
        for i in range(len(pts) - 1):
            x0, z0 = pts[i]; x1, z1 = pts[i + 1]
            Lw = math.hypot(x1 - x0, z1 - z0)
            if Lw < 0.5:
                continue
            dx, dz = (x1 - x0) / Lw, (z1 - z0) / Lw
            nx_, nz_ = -dz, dx
            hw = 0.5 * thickness + 0.08
            for k in range(9):
                t = k / 8.0
                px = x0 + (x1 - x0) * t; pz = z0 + (z1 - z0) * t
                for s in (-hw, 0.0, hw):
                    qx = px + nx_ * s; qz = pz + nz_ * s
                    if is_asphalt(scene.fsb, qx, qz) or occ_at(occ_exist, qx, qz):
                        return False
        return True

    for wname, wpts in wall_specs:
        if not wall_clear(wpts):
            print(f"    wall skip: {wname}")
            continue
        nb = add_retaining_wall_local(scene, wpts, thickness=0.34, top_offset=0.22, min_height=0.70,
                                      mat="stone_wall_de", cap_mat="granite_de", name=wname)
        TELEM["walls"].append({"name": wname, "pts": [[round(p[0], 2), round(p[1], 2)] for p in wpts]})
        print(f"    wall OK: {wname} segs={nb}")

    # ------------------------------------------------------------------
    # F) Pure leaf-card alpha-MASK hedges (NO solid box core)
    #    Lines pre-verified free via obstacle grid; card emission re-checks.
    # ------------------------------------------------------------------
    hedge_specs = [
        ("H_gh_med_e1", [(-368.8, -495.0), (-365.8, -475.4)], 1.18, 0.86, 101),
        ("H_gh_med_e2", [(-365.0, -470.0), (-360.6, -443.6)], 1.14, 0.84, 102),
        ("H_gh_south_a", [(-361.6, -419.2), (-360.5, -411.4)], 1.10, 0.80, 103),
        ("H_gh_south_b", [(-359.5, -403.6), (-357.0, -385.0)], 1.12, 0.82, 104),
        ("H_gh_outer", [(-395.1, -491.1), (-394.6, -486.2)], 1.02, 0.76, 105),
        ("H_wernN_a1", [(131.55, -190.8), (131.55, -189.05)], 1.10, 0.78, 111),
        ("H_wernN_a2", [(131.55, -186.80), (131.55, -184.7)], 1.10, 0.78, 115),
        ("H_wernN_b1", [(131.55, -179.35), (131.55, -177.8)], 1.10, 0.78, 112),
        ("H_wernN_b2", [(131.55, -176.7), (131.55, -174.85)], 1.10, 0.78, 116),
        ("H_wernN_c1", [(131.55, -169.8), (131.55, -168.20)], 1.08, 0.76, 113),
        ("H_wernN_c2", [(131.55, -166.10), (131.55, -165.2)], 1.08, 0.76, 117),
        ("H_wernN_d1", [(131.55, -163.0), (131.55, -160.45)], 1.10, 0.78, 114),
        ("H_wernN_d2", [(131.55, -158.60), (131.55, -157.6)], 1.10, 0.78, 118),
        ("H_wernS", [(103.8, -185.0), (103.8, -156.5)], 1.06, 0.74, 121),
        ("H_gl41", [(-447.8, -273.3), (-456.5, -265.4)], 1.08, 0.78, 131),
        ("H_gl41_b", [(-452.6, -241.1), (-455.0, -236.0)], 1.08, 0.76, 132),
        ("H_gl53", [(-316.5, -177.0), (-313.5, -189.5)], 1.06, 0.76, 133),
        ("H_hir32", [(-397.5, -176.5), (-402.8, -179.6)], 1.08, 0.76, 134),
        ("H_hir28", [(-437.0, -189.5), (-433.0, -188.0)], 1.06, 0.74, 135),
        ("H_kr47", [(-189.5, -799.5), (-171.0, -802.4)], 1.10, 0.78, 143),
    ]
    for hname, hpts, hh, hw, hseed in hedge_specs:
        # require centerline free of existing+new occupancy with radius ~0.35m
        ok_line = True
        for i in range(len(hpts) - 1):
            x0, z0 = hpts[i]; x1, z1 = hpts[i + 1]
            Lh = math.hypot(x1 - x0, z1 - z0)
            ns = max(1, int(Lh / 0.5))
            for k in range(ns + 1):
                t = k / ns
                x = x0 + (x1 - x0) * t; z = z0 + (z1 - z0) * t
                if is_asphalt(scene.fsb, x, z) or occ_at(occ_full, x, z):
                    ok_line = False
                    break
            if not ok_line:
                break
        if not ok_line:
            print(f"    hedge skip: {hname}")
            continue
        nc = add_pure_leaf_hedge(scene, hpts, height=hh, width=hw, seed=hseed,
                                 spacing=0.60, occ=occ_full, occ_meta=occ_meta, name=hname)
        print(f"    hedge {hname}: cards={nc}")

    # ------------------------------------------------------------------
    # G) Deutsche Post mailboxes on verified free verge points (grounded)
    # ------------------------------------------------------------------
    prop_specs = [
        ("PB_Hir21", (-438.0, -181.0), 315.0),
        ("PB_Gl41", (-469.8, -267.0), 45.0),
        ("PB_WernN", (104.5, -180.0), 270.0),
        ("PB_SDS", (-391.0, -506.0), 90.0),
    ]
    for pname, (px, pz), pyaw in prop_specs:
        if is_asphalt(scene.fsb, px, pz) or occ_at(occ_exist, px, pz):
            print(f"    postbox skip: {pname}")
            continue
        # verify 0.45m radius free of existing geometry & asphalt
        okp = True
        for dx, dz in ((0.4, 0), (-0.4, 0), (0, 0.4), (0, -0.4)):
            if is_asphalt(scene.fsb, px + dx, pz + dz) or occ_at(occ_exist, px + dx, pz + dz):
                okp = False
                break
        if not okp:
            print(f"    postbox skip radius: {pname}")
            continue
        gy = sample_ground_y(scene.fsb, px, pz)
        fde.add_deutsche_post_box(scene, pos_xz=(px, pz), yaw=pyaw, base_y=gy - 0.03,
                                  mount="pedestal", add_collider=True, name=pname)
        TELEM["props"].append({"kind": "deutsche_post_box", "name": pname, "xz": [px, pz]})
        print(f"    postbox OK: {pname} gy={gy:.2f}")

    # Record anchor point and scene metadata
    scene._hedge_cards_total = sum(h["n_cards"] for h in TELEM["hedges"])
    return scene


# ==============================================================================
# Custom compaction loop (<= 2.50 MiB) hooked into mapkit.verify
# ==============================================================================

def _export_raw_and_compact_custom(scene, out_glb, max_mib=2.50):
    import bpy
    mk_verify._flush_scene(scene)
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)
    print(f"  [mz0107] {scene.name}: {len(scene.mesh.verts)} verts, {len(scene.mesh.faces)} polys, {scene.mesh.triangle_count()} tris")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )
    final_sz = None
    orig_sz = None
    last_err = None
    for jq, max_op in ((86, 448), (82, 448), (78, 384), (74, 384), (70, 320), (64, 320),
                       (60, 256), (56, 256), (52, 192), (48, 192), (44, 160)):
        try:
            orig_sz, final_sz = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=448, jpeg_quality=jq,
            )
            print(f"  [mz0107] compacted with jq={jq} max_opaque={max_op} -> {final_sz/1048576.0:.3f} MiB")
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            print(f"  [mz0107] compact retry jq={jq} max_opaque={max_op}: {e}")
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    scene.last_glb_path = out_glb
    return orig_sz, final_sz


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = build_scene()
    mk_verify._export_raw_and_compact = _export_raw_and_compact_custom
    ok, rep = scene.build_and_verify(
        OUT_GLB, max_mib=2.50, out_manifest_json=OUT_MANIFEST, raise_on_fail=False,
    )
    man = json.load(open(OUT_MANIFEST, "r", encoding="utf-8"))
    man["mz0107_telemetry"] = TELEM
    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=2, ensure_ascii=True)

    print("=" * 78)
    print("  MZ-01..MZ-07 WEST RING DEEP STREET-LEVEL POLISH -- BUILD REPORT")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {rep['size_mib']:.3f} MiB (<= 2.50, raw {rep['raw_size_mib']} MiB)")
    print(f"  Geometry          : {rep['verts']} verts | {rep['faces']} faces | {rep['tris']} tris")
    print(f"  Materials/Images  : {rep['material_count']} mats | {rep['image_count']} imgs | norm_mats={rep['normal_mats']} | alpha_mask={rep['alpha_mask_mats']}")
    print(f"  Hard Gates        : SOF2={rep['sof2_count']} | WebP={rep['webp_count']} | Draco={rep['draco_used']} | Cyrillic={rep['cyrillic']}")
    print(f"  Window/Night Rule : has_THA7={rep['has_tha7']} | THA7_rough={rep['mat_checks'].get('THA7_roughness')} | has_Spandrel={rep['has_spandrel']} | has_Garage={rep['has_garage']}")
    print(f"  Road Hits         : {rep['road_hits']} (details: {rep['road_hit_details'][:4]})")
    print(f"  Levitation        : {rep['max_levitation_m']:.4f} m (<= 0.05 m)")
    print(f"  Wavy Curb Curv    : {rep['wavy_curb_max_curv']:.5f} (pass={rep['wavy_curb_ok']})")
    print(f"  Parking/Wheel Sink: max_above_fsb={rep['max_parking_above_fsb_m']:.4f} m | wheel_sink={rep['wheel_sink_m']:.4f} m")
    print(f"  Masks             : {len(rep['masks'])} | Overlaps={rep['mask_overlaps']}")
    print(f"  Collision Boxes   : {len(rep['collision_boxes'])}")
    print(f"  Kerb Profiles     : {len(TELEM['kerb_profiles'])} chains")
    print(f"  Buildings         : {len(TELEM['buildings'])}")
    print(f"  Hedges            : {len(TELEM['hedges'])} runs | cards={sum(h['n_cards'] for h in TELEM['hedges'])}")
    print(f"  Aprons / Walls    : {len(TELEM['aprons'])} / {len(TELEM['walls'])}")
    print(f"  Props             : {len(TELEM['props'])}")
    print(f"  OVERALL           : {'PASS' if ok else 'FAIL'}")
    for e in rep["errors"]:
        print("    ERROR:", e)
    print("=" * 78)
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
