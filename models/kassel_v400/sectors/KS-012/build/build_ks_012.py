#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-012 -- Wesertor Hafen & Fulda Quay (Tier 1 Hero, Wesertor) Cycle 6 Builder.

Cycle 6 upgrades (reopened hero critique -> bespoke polish):
  A. SE logistics yard slab: PBR concrete/bitumen micro-relief patches reusing embedded
     roof_gravel_de / roof_gravel_warm_de / roof_bitumen_de maps with seamless world-meter UVs.
  B. SE xfQ6 PV solar banks: galvanized module-grid frames (3 cross mullions + spine rail per deck).
  C. NE riverside park: low timber retaining edging (buried posts) along the steeper spur & bend.
  D. Hafenbruecke spandrel colonnade: alternating warm/dark stone column tones + dark base collars
     + alternating capital tones (zero extra vertex cost).
  E. Former Hafenbruecke bus stop (commons_09): relocated bespoke glass shelter + NVV H-sign /
     timetable / bin pylon onto the verified-dry Hafenstrasse sidewalk (prior anchor sat on asphalt
     shoulder and had been silently skipped since Cycle 2).
  F. Hero budget trims (hidden underside faces on parapet/lamp/barge boxes) fund the shelter + pylon;
     denser native riverside trees at the SW Fulda/backwater lawn (sv_commons_03).

Cycle 4 upgrades (8.7 -> >= 9.0 target):
  1. SE harbor logistics yard overhaul: adaptive 4m-cell conforming weathered concrete/asphalt
     yard slab (SE_YARD_CELLS) across the open lots between xfQd, xfQ6 & xfQ8 with buried skirts,
     painted faded bay markings & lane dashes, perimeter bollards, floodlight masts, stacked
     containers, dumpsters/skips, timber crates & pallets, pipe racks.
  2. SE xfQ6 roof break-up: 4 more skylight monitor rows, 8 tilted photovoltaic solar arrays
     (SolarPanelDE / SolarFrameDE), roof access penthouse, catwalk & extended fascia signage.
  3. Hafenbruecke river-level masonry: rusticated stepped pier plinth courses, waterline stain
     bands, deeper voussoir / soffit contrast, projecting cutwater rustication bands.
  4. NE riverside park (Bleichenweg meadow): winding gravel footpath loop, 3 benches, park
     lamps, info board, bollards, 3 wildflower/shrub hedge runs, reed buffer, 4 native trees.
  5. West-bank allotment: timber garden entrance gateway with pitched roof + tool rack/water butt.
  6. Street-level & overview extra diagnostics (SE yard, NE park, bridge river-level, garden).

Strictly ASCII only (zero Cyrillic). Supersedes:
['kassel_barge_ms_fulda', 'kassel_wesertor_hafen'].
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from mapkit import architecture as arch
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-012"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR
TILES = [[415, 385], [416, 385]]
WATER_Y = 133.44        # Fulda surface elevation (datum ONLY; live Sierra Water renders water!)
BARGE_KEEL_Y = 131.77   # below riverbed 133.32 -> 0 levitation
NBR_TREE_XZ = (8102.0, -7136.0)  # neighbor sector KS-013 tree -> keep >= 8m clear


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _register_custom_mats(sc: MapScene) -> None:
    mb = sc.mat_bank
    # Quay masonry, promenade apron & bridge dressed stone (solid mats = tiny size)
    # Cycle 3: deepened weathered dark-grey / warm-sandstone ashlar + waterline staining
    mb.register_solid_mat("QuayStoneDE", (0.135, 0.142, 0.150), roughness=0.88, metallic=0.0, spec=0.18)
    mb.register_solid_mat("QuayCapDE", (0.205, 0.195, 0.180), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("QuayApronDE", (0.185, 0.178, 0.165), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("QuayWaterlineDE", (0.065, 0.078, 0.062), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("QuayCourseDE", (0.095, 0.100, 0.105), roughness=0.90, metallic=0.0, spec=0.14)
    mb.register_solid_mat("RiprapStoneDE", (0.17, 0.165, 0.155), roughness=0.92, metallic=0.0, spec=0.14)
    mb.register_solid_mat("ParapetCopingDarkDE", (0.165, 0.172, 0.180), roughness=0.62, metallic=0.28, spec=0.34)
    mb.register_solid_mat("BridgeStoneDE", (0.225, 0.218, 0.200), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BridgeVoussoirDE", (0.445, 0.400, 0.330), roughness=0.80, metallic=0.0, spec=0.24)
    mb.register_solid_mat("BridgeVoussoirAltDE", (0.305, 0.275, 0.235), roughness=0.84, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BridgeConcreteDE", (0.225, 0.232, 0.228), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("BridgeDarkDE", (0.060, 0.062, 0.068), roughness=0.94, metallic=0.0, spec=0.08)
    mb.register_solid_mat("BridgeSoffitDE", (0.092, 0.090, 0.086), roughness=0.95, metallic=0.0, spec=0.06)
    mb.register_solid_mat("PierStoneDE", (0.175, 0.178, 0.172), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("RailingDarkDE", (0.042, 0.048, 0.055), roughness=0.46, metallic=0.58, spec=0.36)
    # Cycle 3 harbor working-cargo, allotment & rooftop clutter materials
    mb.register_solid_mat("ContainerTealDE", (0.055, 0.265, 0.285), roughness=0.58, metallic=0.28, spec=0.30)
    mb.register_solid_mat("ContainerRustDE", (0.360, 0.145, 0.060), roughness=0.66, metallic=0.24, spec=0.26)
    mb.register_solid_mat("ContainerBlueDE", (0.060, 0.145, 0.300), roughness=0.58, metallic=0.28, spec=0.30)
    mb.register_solid_mat("GravelPileDE", (0.285, 0.265, 0.235), roughness=0.96, metallic=0.0, spec=0.10)
    mb.register_solid_mat("GardenSoilDE", (0.095, 0.075, 0.055), roughness=0.96, metallic=0.0, spec=0.08)
    mb.register_solid_mat("TimberFenceDE", (0.185, 0.135, 0.085), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("SkylightFrameDE", (0.135, 0.140, 0.148), roughness=0.54, metallic=0.40, spec=0.32)
    mb.register_solid_mat("RoofVentSDE", (0.30, 0.31, 0.32), roughness=0.52, metallic=0.45, spec=0.32)
    # Cycle 4: SE harbor yard, solar arrays, park footpath & allotment accents
    mb.register_solid_mat("YardConcreteDE", (0.118, 0.116, 0.111), roughness=0.93, metallic=0.0, spec=0.16)
    mb.register_solid_mat("YardConcreteDarkDE", (0.082, 0.082, 0.080), roughness=0.94, metallic=0.0, spec=0.14)
    mb.register_solid_mat("YardConcreteLightDE", (0.150, 0.146, 0.138), roughness=0.92, metallic=0.0, spec=0.16)
    mb.register_solid_mat("YardAsphaltDE", (0.060, 0.062, 0.064), roughness=0.92, metallic=0.0, spec=0.16)
    mb.register_solid_mat("BayMarkingDE", (0.420, 0.405, 0.345), roughness=0.80, metallic=0.0, spec=0.22)
    mb.register_solid_mat("BayMarkingYellowDE", (0.480, 0.380, 0.115), roughness=0.78, metallic=0.0, spec=0.22)
    mb.register_solid_mat("SolarPanelDE", (0.045, 0.070, 0.145), roughness=0.28, metallic=0.62, spec=0.56)
    mb.register_solid_mat("SolarFrameDE", (0.26, 0.28, 0.31), roughness=0.48, metallic=0.55, spec=0.36)
    mb.register_solid_mat("PathGravelDE", (0.395, 0.360, 0.300), roughness=0.95, metallic=0.0, spec=0.12)
    mb.register_solid_mat("PathEdgeStoneDE", (0.235, 0.225, 0.205), roughness=0.90, metallic=0.0, spec=0.16)
    mb.register_solid_mat("InfoBoardDE", (0.145, 0.225, 0.185), roughness=0.62, metallic=0.20, spec=0.28)
    mb.register_solid_mat("WaterButtDE", (0.075, 0.155, 0.090), roughness=0.58, metallic=0.12, spec=0.28)
    # Barge & marine materials
    mb.register_solid_mat("BargeHullRedDE", (0.30, 0.055, 0.04), roughness=0.55, metallic=0.08, spec=0.30)
    mb.register_solid_mat("BargeHullSteelDE", (0.045, 0.055, 0.068), roughness=0.46, metallic=0.32, spec=0.38)
    mb.register_solid_mat("BargeWhiteDE", (0.78, 0.80, 0.79), roughness=0.42, metallic=0.04, spec=0.36)
    mb.register_solid_mat("BargeDeckDE", (0.14, 0.16, 0.17), roughness=0.72, metallic=0.12, spec=0.24)
    mb.register_solid_mat("BargeGlassDE", (0.025, 0.055, 0.075), roughness=0.08, metallic=0.20, spec=0.84)
    mb.register_solid_mat("BargeYellowDE", (0.72, 0.50, 0.06), roughness=0.50, metallic=0.08, spec=0.32)
    mb.register_solid_mat("BargeOrangeDE", (0.68, 0.19, 0.045), roughness=0.52, metallic=0.06, spec=0.30)
    mb.register_solid_mat("BargeBlueDE", (0.055, 0.19, 0.40), roughness=0.50, metallic=0.08, spec=0.32)
    mb.register_solid_mat("BargeGreenDE", (0.04, 0.28, 0.14), roughness=0.52, metallic=0.06, spec=0.28)
    mb.register_solid_mat("RubberTireDE", (0.025, 0.025, 0.028), roughness=0.88, metallic=0.0, spec=0.14)
    mb.register_solid_mat("MooringRopeDE", (0.38, 0.32, 0.22), roughness=0.92, metallic=0.0, spec=0.12)
    # Harbor crane, dock & warehouse steel
    mb.register_solid_mat("CraneBlueDE", (0.09, 0.20, 0.34), roughness=0.52, metallic=0.36, spec=0.38)
    mb.register_solid_mat("CraneYellowDE", (0.74, 0.52, 0.05), roughness=0.50, metallic=0.14, spec=0.32)
    mb.register_solid_mat("SteelDarkDE", (0.07, 0.075, 0.082), roughness=0.48, metallic=0.55, spec=0.36)
    mb.register_solid_mat("TimberDockDE", (0.24, 0.17, 0.10), roughness=0.86, metallic=0.0, spec=0.16)
    mb.register_solid_mat("TimberPileDE", (0.13, 0.10, 0.075), roughness=0.90, metallic=0.0, spec=0.14)
    mb.register_solid_mat("BoatHullWhiteDE", (0.82, 0.83, 0.82), roughness=0.36, metallic=0.04, spec=0.40)
    mb.register_solid_mat("BoatHullBlueDE", (0.06, 0.16, 0.36), roughness=0.36, metallic=0.05, spec=0.40)
    mb.register_solid_mat("BoatHullRedDE", (0.48, 0.07, 0.05), roughness=0.38, metallic=0.05, spec=0.38)
    mb.register_solid_mat("MastAluDE", (0.52, 0.54, 0.56), roughness=0.34, metallic=0.65, spec=0.46)
    mb.register_solid_mat("SailCreamDE", (0.78, 0.75, 0.66), roughness=0.90, metallic=0.0, spec=0.14)
    mb.register_solid_mat("LampLanternDE", (0.88, 0.80, 0.52), roughness=0.32, metallic=0.05, spec=0.40)
    mb.register_solid_mat("DockCanopyDE", (0.28, 0.31, 0.34), roughness=0.52, metallic=0.35, spec=0.32)
    mb.register_solid_mat("DockConcreteDE", (0.42, 0.41, 0.39), roughness=0.86, metallic=0.0, spec=0.20)
    mb.register_solid_mat("HVACUnitDE", (0.48, 0.50, 0.52), roughness=0.48, metallic=0.42, spec=0.34)
    mb.register_solid_mat("RooftopDarkDE", (0.11, 0.115, 0.12), roughness=0.68, metallic=0.20, spec=0.24)
    # Weathered roof deck PBR specs (Cycle 3: dark bitumen / warm gravel / dark corrugated metal)
    mb._tex_specs.setdefault("roof_gravel_de", {
        "diff": "concrete_wall_006_diff.jpg", "nor": "concrete_wall_006_nor.jpg", "rough": "concrete_wall_006_rough.jpg",
        "tint": (0.78, 0.75, 0.71), "roughness": 0.94, "metallic": 0.0, "nor_strength": 0.60, "max_dim": 256,
    })
    mb._tex_specs.setdefault("roof_gravel_warm_de", {
        "diff": "concrete_wall_006_diff.jpg", "nor": "concrete_wall_006_nor.jpg", "rough": "concrete_wall_006_rough.jpg",
        "tint": (1.02, 0.93, 0.80), "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.58, "max_dim": 256,
    })
    mb._tex_specs.setdefault("roof_bitumen_de", {
        "diff": "concrete_layers_02_diff.jpg", "nor": "concrete_layers_02_nor.jpg", "rough": "concrete_layers_02_rough.jpg",
        "tint": (0.44, 0.42, 0.39), "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.52, "max_dim": 256,
    })
    mb._tex_specs.setdefault("roof_metal_dark_de", {
        "diff": "corrugated_iron_diff.jpg", "nor": "corrugated_iron_nor.jpg", "rough": "corrugated_iron_rough.jpg",
        "tint": (0.31, 0.35, 0.39), "roughness": 0.62, "metallic": 0.32, "nor_strength": 0.72, "max_dim": 256,
    })
    # Deepen slate & clay roof tints so pitched roofs read rich dark weathered tile (never pale grey)
    if "roof_slate_de" in mb._tex_specs:
        mb._tex_specs["roof_slate_de"]["tint"] = (0.56, 0.58, 0.62)
    if "roof_clay_de" in mb._tex_specs:
        mb._tex_specs["roof_clay_de"]["tint"] = (0.80, 0.66, 0.58)
    if "roof_clay_dark_de" not in mb._tex_specs:
        pass


# ==============================================================================
# World-space primitive helpers
# ==============================================================================

def wbox(sc: MapScene, wx0: float, wx1: float, wy0: float, wy1: float, wz0: float, wz1: float, mat: str, uv_scale: float | None = None, skip_bottom: bool = False) -> None:
    lx0, ly0, lz0 = sc.to_local(wx0, wy0, wz0)
    lx1, ly1, lz1 = sc.to_local(wx1, wy1, wz1)
    pmin = (min(lx0, lx1), min(ly0, ly1), min(lz0, lz1))
    pmax = (max(lx0, lx1), max(ly0, ly1), max(lz0, lz1))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def wcyl(sc: MapScene, wx: float, wz: float, y0_world: float, y1_world: float, radius: float, mat: str, segs: int = 12, cap_top: bool = True, cap_bottom: bool = False, uv_scale: float | None = None) -> None:
    """Vertical cylinder given in WORLD Y coordinates."""
    lx, ly, _ = sc.to_local(wx, 0.0, wz)
    z0 = float(y0_world) - sc.anchor_y
    z1 = float(y1_world) - sc.anchor_y
    if z0 > z1:
        z0, z1 = z1, z0
    sc.mesh.add_cylinder_world(lx, ly, z0, z1, radius, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=uv_scale)


def wquad_up(sc: MapScene, p0: tuple[float, float, float], p1: tuple[float, float, float], p2: tuple[float, float, float], p3: tuple[float, float, float], mat: str, uv_scale: float | None = None) -> None:
    q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale, force_up=True)


def wquad_out(sc: MapScene, p0_w: tuple[float, float, float], p1_w: tuple[float, float, float], p2_w: tuple[float, float, float], p3_w: tuple[float, float, float], out_n_wx: float, out_n_wz: float, mat: str, uv_scale: float | None = None, double_sided: bool = False) -> None:
    """Emit a quad in world coords (p0->p1 bottom, p2->p3 top) oriented outward along (out_n_wx, out_n_wz)."""
    q = [sc.to_local(*p) for p in (p0_w, p1_w, p2_w, p3_w)]
    e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
    e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    dot = nx * out_n_wx + ny * (-out_n_wz)
    if dot < 0.0:
        q = [q[0], q[3], q[2], q[1]]
    sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale)
    if double_sided:
        sc.mesh.add_quad_auto_uv(q[1], q[0], q[3], q[2], mat, uv_scale=uv_scale)


def wrot_box(sc: MapScene, cx: float, cy: float, cz: float, length: float, width: float, height: float, yaw_rad: float, mat: str, uv_scale: float | None = None, skip_bottom: bool = False) -> None:
    """Oriented box centered at (cx, cy, cz), length along (cos yaw, sin yaw) in (wx, wz), width along (-sin yaw, cos yaw)."""
    hx, hy, hz = length * 0.5, height * 0.5, width * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    def w2l(dx, dy, dz):
        wx = cx + dx * c - dz * s
        wz = cz + dx * s + dz * c
        return sc.to_local(wx, cy + dy, wz)
    b0 = w2l(-hx, -hy, -hz); b1 = w2l(hx, -hy, -hz); b2 = w2l(hx, -hy, hz); b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz); t1 = w2l(hx, hy, -hz); t2 = w2l(hx, hy, hz); t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale)
    if not skip_bottom:
        sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def wrot_bar(sc: MapScene, p0: tuple[float, float, float], p1: tuple[float, float, float], thickness: float, mat: str, uv_scale: float | None = None) -> None:
    """Rectangular beam between two 3D world points p0 and p1."""
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.hypot(dx, dy, dz)
    if L < 1e-4:
        return
    f = (dx / L, dy / L, dz / L)
    up = (0.0, 1.0, 0.0)
    rx = f[1] * up[2] - f[2] * up[1]
    ry = f[2] * up[0] - f[0] * up[2]
    rz = f[0] * up[1] - f[1] * up[0]
    rlen = math.hypot(rx, ry, rz)
    if rlen < 1e-4:
        rv = (1.0, 0.0, 0.0)
    else:
        rv = (rx / rlen, ry / rlen, rz / rlen)
    uv = (
        f[1] * rv[2] - f[2] * rv[1],
        f[2] * rv[0] - f[0] * rv[2],
        f[0] * rv[1] - f[1] * rv[0],
    )
    ht = thickness * 0.5
    def corner(base, sr, su):
        return (
            base[0] + rv[0] * ht * sr + uv[0] * ht * su,
            base[1] + rv[1] * ht * sr + uv[1] * ht * su,
            base[2] + rv[2] * ht * sr + uv[2] * ht * su,
        )
    def emit_quad(a, b, c, d):
        q = [sc.to_local(*p) for p in (a, b, c, d)]
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        cx = e1[1] * e2[2] - e1[2] * e2[1]
        cy = e1[2] * e2[0] - e1[0] * e2[2]
        cz = e1[0] * e2[1] - e1[1] * e2[0]
        mx = 0.25 * (a[0] + b[0] + c[0] + d[0]) - 0.5 * (x0 + x1)
        my = 0.25 * (a[1] + b[1] + c[1] + d[1]) - 0.5 * (y0 + y1)
        mz = 0.25 * (a[2] + b[2] + c[2] + d[2]) - 0.5 * (z0 + z1)
        if cx * mx + cy * (-mz) + cz * my < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale)
    a0, a1 = corner(p0, -1, -1), corner(p0, 1, -1)
    a2, a3 = corner(p0, 1, 1), corner(p0, -1, 1)
    b0, b1 = corner(p1, -1, -1), corner(p1, 1, -1)
    b2, b3 = corner(p1, 1, 1), corner(p1, -1, 1)
    emit_quad(a0, a1, b1, b0)
    emit_quad(a1, a2, b2, b1)
    emit_quad(a2, a3, b3, b2)
    emit_quad(a3, a0, b0, b3)
    emit_quad(a0, a1, a2, a3)
    emit_quad(b0, b3, b2, b1)


def _emit_box_pts(sc: MapScene, corners_bot: list[tuple[float, float, float]], corners_top: list[tuple[float, float, float]], mat: str, double_sided: bool = True) -> None:
    """Emit a closed prism from 4 bottom and 4 top world points (CCW/CW tolerant)."""
    # Top & bottom quads
    q_top = [sc.to_local(*p) for p in corners_top]
    q_bot = [sc.to_local(*p) for p in corners_bot]
    # top upward
    sc.mesh.add_quad_auto_uv(q_top[0], q_top[3], q_top[2], q_top[1], mat, force_up=True)
    sc.mesh.add_quad_auto_uv(q_bot[0], q_bot[1], q_bot[2], q_bot[3], mat, force_up=True)
    # side faces double-sided for visibility
    for i in range(4):
        j = (i + 1) % 4
        a0, a1 = corners_bot[i], corners_bot[j]
        b0, b1 = corners_top[i], corners_top[j]
        # outward normal approx from center
        cx = 0.25 * sum(p[0] for p in corners_bot + corners_top)
        cz = 0.25 * sum(p[2] for p in corners_bot + corners_top)
        mx = 0.5 * (a0[0] + a1[0])
        mz = 0.5 * (a0[2] + a1[2])
        wquad_out(sc, a0, a1, b1, b0, mx - cx, mz - cz, mat, double_sided=double_sided)


# ==============================================================================
# Cycle 3 core helpers: earcut roofs, compact windows, clipping, rooftop kit
# ==============================================================================

def _area2(poly):
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return s


def _cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _pt_in_tri(p, a, b, c, eps=1e-9):
    return _cross2(a, b, p) <= eps and _cross2(b, c, p) <= eps and _cross2(c, a, p) <= eps


def _earcut(poly, tol=0.25):
    """Simple ear-clipping triangulator for simple polygons in world XZ (handles concave)."""
    pts = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > tol:
            pts.append((x, z))
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < tol:
        pts.pop()
    if len(pts) < 3:
        return []
    if _area2(pts) > 0.0:
        pts = pts[::-1]
    # Strip near-collinear vertices
    changed = True
    while changed and len(pts) > 3:
        changed = False
        n = len(pts)
        for i in range(n):
            a = pts[(i - 1) % n]; b = pts[i]; c = pts[(i + 1) % n]
            if abs(_cross2(a, b, c)) < 1e-7:
                pts.pop(i)
                changed = True
                break
    tris = []
    guard = 0
    while len(pts) > 3 and guard < 3000:
        guard += 1
        n = len(pts)
        found = False
        for i in range(n):
            a = pts[(i - 1) % n]; b = pts[i]; c = pts[(i + 1) % n]
            if _cross2(a, b, c) >= -1e-7:
                continue
            ear = True
            for j in range(n):
                p = pts[j]
                if p == a or p == b or p == c:
                    continue
                if ((abs(p[0] - a[0]) < 1e-7 and abs(p[1] - a[1]) < 1e-7) or
                        (abs(p[0] - b[0]) < 1e-7 and abs(p[1] - b[1]) < 1e-7) or
                        (abs(p[0] - c[0]) < 1e-7 and abs(p[1] - c[1]) < 1e-7)):
                    continue
                if _pt_in_tri(p, a, b, c, -1e-9):
                    ear = False
                    break
            if ear:
                tris.append((a, b, c))
                pts.pop(i)
                found = True
                break
        if not found:
            break
    if len(pts) == 3:
        if _cross2(pts[0], pts[1], pts[2]) < -1e-9:
            tris.append((pts[0], pts[1], pts[2]))
        elif _area2(pts) < 0:
            tris.append((pts[0], pts[1], pts[2]))
    return tris


def _emit_roof_tris(sc: MapScene, tris: list, y_world: float, mat: str, uv_m: float) -> None:
    """Emit roof triangles in world XZ (area2<0 winding -> +Z local normal = up) with world-meter UVs."""
    for tri in tris:
        a, b, c = tri
        if _area2([a, b, c]) > 0.0:
            b, c = c, b
        pa = sc.to_local(a[0], y_world, a[1])
        pb = sc.to_local(b[0], y_world, b[1])
        pc = sc.to_local(c[0], y_world, c[1])
        sc.mesh.add_face(
            [sc.mesh.add_vert(*pa), sc.mesh.add_vert(*pb), sc.mesh.add_vert(*pc)],
            mat,
            uvs=[(a[0] / uv_m, a[1] / uv_m), (b[0] / uv_m, b[1] / uv_m), (c[0] / uv_m, c[1] / uv_m)],
            smooth=False,
        )


def _clip_poly_rect(poly_world: list, x0: float, x1: float, z0: float, z1: float, tol: float = 0.2) -> list[tuple[float, float]]:
    """Sutherland-Hodgman clip of world XZ polygon against axis-aligned rectangle."""
    def clip_edge(pts, inside, inter):
        out = []
        n = len(pts)
        for i in range(n):
            a = pts[i]; b = pts[(i + 1) % n]
            ia = inside(a); ib = inside(b)
            if ia:
                out.append(a)
                if not ib:
                    out.append(inter(a, b))
            elif ib:
                out.append(inter(a, b))
        return out

    def ix(xv):
        return lambda a, b: (xv, a[1] + (b[1] - a[1]) * (xv - a[0]) / (b[0] - a[0] + 1e-12))

    def iz(zv):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (zv - a[1]) / (b[1] - a[1] + 1e-12), zv)

    pts = [(float(p[0]), float(p[1])) for p in poly_world]
    pts = clip_edge(pts, lambda q: q[0] >= x0, ix(x0))
    pts = clip_edge(pts, lambda q: q[0] <= x1, ix(x1))
    pts = clip_edge(pts, lambda q: q[1] >= z0, iz(z0))
    pts = clip_edge(pts, lambda q: q[1] <= z1, iz(z1))
    out = []
    for q in pts:
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > tol:
            out.append((round(q[0], 2), round(q[1], 2)))
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < tol:
        out.pop()
    return out


def _dist_to_poly_edge(x: float, z: float, poly: list[tuple[float, float]]) -> float:
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]; bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        l2 = dx * dx + dz * dz
        if l2 < 1e-6:
            continue
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
        d = math.hypot(x - (ax + t * dx), z - (az + t * dz))
        if d < best:
            best = d
    return best


def _rect_inside_poly(poly: list[tuple[float, float]], cx: float, cz: float, yaw: float, hl: float, hw: float, margin: float = 0.35) -> bool:
    c, s = math.cos(yaw), math.sin(yaw)
    for su in (-hl, 0.0, hl):
        for sv in (-hw, 0.0, hw):
            px = cx + su * c - sv * s
            pz = cz + su * s + sv * c
            if not _pt_in_poly(px, pz, poly):
                return False
            if _dist_to_poly_edge(px, pz, poly) < margin:
                return False
    return True


# --- Cycle 3 flat-roof override (weathered bitumen / gravel decks, crisp dark coping, earcut UVs) ---

def cycle3_flat_roof(self, eave_y, parapet_h=0.55):
    sc = self.scene
    n = self.n_edges
    uv_m = float(sc.mesh.uv_meters) * 1.25
    top_y = eave_y + parapet_h
    deck_y = eave_y + 0.16
    inset = 0.28
    inner_w = []
    for i in range(n):
        fr = self.faces[str(i)]
        frp = self.faces[str((i - 1) % n)]
        px, pz = fr["p0"]
        sx = -(fr["nx"] + frp["nx"]); sz = -(fr["nz"] + frp["nz"])
        sl2 = sx * sx + sz * sz
        if sl2 < 1e-6:
            ix = iz = 0.0
        else:
            k = min(2.8, 2.0 / sl2)
            ix = sx * k * inset
            iz = sz * k * inset
        inner_w.append((px + ix, pz + iz))
    if _area2(inner_w) > 0.0:
        inner_w = inner_w[::-1]

    # Pick authentic weathered roof deck material (never pale concrete_conc / clay tiles on flat roofs)
    deck_mat = str(self.roof_mat)
    if deck_mat not in ("roof_gravel_de", "roof_gravel_warm_de", "roof_bitumen_de", "roof_metal_dark_de"):
        nm = self.name.lower()
        hsh = sum(ord(c) * (idx + 3) for idx, c in enumerate(self.name)) % 100
        if any(k in nm for k in ("warehouse", "hallen", "shed", "garage", "lager", "industrial")):
            deck_mat = "roof_metal_dark_de" if hsh < 38 else "roof_bitumen_de"
        elif hsh < 34:
            deck_mat = "roof_bitumen_de"
        elif hsh < 70:
            deck_mat = "roof_gravel_de"
        else:
            deck_mat = "roof_gravel_warm_de"

    # Parapets, crisp dark projecting coping band, top strip & inner reveal
    for i in range(n):
        fr = self.faces[str(i)]
        arch._emit_face_quad(sc, fr, 0.0, fr["L"], eave_y, top_y - 0.09, 0.14, self.wall_mat)
        arch._emit_face_box(sc, fr, -0.03, fr["L"] + 0.03, top_y - 0.10, top_y + 0.025, 0.10, 0.195, "ParapetCopingDarkDE")
        p0_o = arch._face_pt(fr, 0.0, top_y + 0.025, 0.195)
        p1_o = arch._face_pt(fr, fr["L"], top_y + 0.025, 0.195)
        p0_i = arch._face_pt(fr, 0.0, top_y + 0.025, -inset + 0.02)
        p1_i = arch._face_pt(fr, fr["L"], top_y + 0.025, -inset + 0.02)
        lo0 = sc.to_local(*p0_o); lo1 = sc.to_local(*p1_o)
        li1 = sc.to_local(*p1_i); li0 = sc.to_local(*p0_i)
        e1 = (lo1[0] - lo0[0], lo1[1] - lo0[1])
        e2 = (li0[0] - lo0[0], li0[1] - lo0[1])
        if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
            pts = (lo0, lo1, li1, li0)
        else:
            pts = (lo0, li0, li1, lo1)
        sc.mesh.add_face([sc.mesh.add_vert(*p) for p in pts], "ParapetCopingDarkDE",
                         uvs=[(0, 0), (2, 0), (2, 1), (0, 1)], smooth=False)
        arch._emit_face_quad(sc, fr, -inset + 0.02, fr["L"] + inset - 0.02, deck_y, top_y + 0.025, -inset + 0.02, self.wall_mat)

    tris = _earcut(inner_w)
    exp_area = abs(_area2(inner_w)) * 0.5
    got_area = sum(abs(_area2(list(t))) * 0.5 for t in tris)
    if tris and exp_area > 1.0 and abs(got_area - exp_area) <= 0.04 * exp_area:
        _emit_roof_tris(sc, tris, deck_y, deck_mat, uv_m)
        if exp_area >= 135.0:
            cx = sum(p[0] for p in inner_w) / len(inner_w)
            cz = sum(p[1] for p in inner_w) / len(inner_w)
            alt1 = "roof_bitumen_de" if deck_mat != "roof_bitumen_de" else "roof_gravel_de"
            alt2 = "roof_gravel_warm_de" if deck_mat != "roof_gravel_warm_de" else "roof_metal_dark_de"
            scales = [(0.62, 1.6, -1.2, alt1), (0.44, -2.4, 2.0, alt2)] if exp_area >= 330.0 else [(0.58, 1.2, -0.8, alt1)]
            for s_sc, dx, dz, pm in scales:
                if pm == deck_mat:
                    continue
                pp = [(cx + (p[0] - cx) * s_sc + dx, cz + (p[1] - cz) * s_sc + dz) for p in inner_w]
                if _area2(pp) > 0.0:
                    pp = pp[::-1]
                ptris = _earcut(pp)
                ea = abs(_area2(pp)) * 0.5
                ga = sum(abs(_area2(list(t))) * 0.5 for t in ptris)
                if ptris and ea > 12.0 and abs(ga - ea) <= 0.06 * ea:
                    _emit_roof_tris(sc, ptris, deck_y + 0.015, pm, uv_m)
    else:
        # Fallback fan with world UVs (never constant UVs)
        cx = sum(p[0] for p in inner_w) / n
        cz = sum(p[1] for p in inner_w) / n
        for i in range(n):
            tri = [(cx, cz), inner_w[i], inner_w[(i + 1) % n]]
            if _area2(tri) > 0.0:
                tri = [tri[0], tri[2], tri[1]]
            _emit_roof_tris(sc, [tuple(tri)], deck_y, deck_mat, uv_m)


def _safe_roof_patch_check():
    return None


arch.BuildingHandle._build_flat_roof = cycle3_flat_roof


# --- Cycle 3 compact framed window override for polygon-path buildings (budget + crisp look) ---

def cycle3_window_recessed(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    if width < 0.15 or height < 0.15:
        return
    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5
    y0 = y_bot
    y1 = y_bot + height
    # Outer frame quad (slightly proud of wall, covers aperture lip)
    arch._emit_face_quad(scene, frame, u0 - 0.065, u1 + 0.065, y0 - 0.055, y1 + 0.055, 0.022, frame_mat)
    # Glass pane (proud +0.038, fills aperture)
    arch._emit_face_quad(scene, frame, u0 - 0.015, u1 + 0.015, y0 - 0.015, y1 + 0.015, 0.038, glass_mat,
                         uv_rect=(0.05, 0.05, 0.45, 0.95))
    # Mullions / transom
    if style in ("ribbon", "curtain_wall"):
        nm = max(1, int(round(width / 1.75)))
        mm = "DarkMetalFrameDE" if style == "curtain_wall" else frame_mat
        for k in range(1, nm):
            um = u0 + (u1 - u0) * (k / float(nm))
            arch._emit_face_quad(scene, frame, um - 0.035, um + 0.035, y0, y1, 0.048, mm)
    else:
        um = 0.5 * (u0 + u1)
        arch._emit_face_quad(scene, frame, um - 0.035, um + 0.035, y0, y1, 0.048, frame_mat)
        if height >= 1.35:
            yt = y1 - height * 0.30
            arch._emit_face_quad(scene, frame, u0, u1, yt - 0.03, yt + 0.03, 0.048, frame_mat)
    # Projecting sill (top face upward)
    p_in0 = arch._face_pt(frame, u0 - 0.11, y0 - 0.055, 0.02)
    p_in1 = arch._face_pt(frame, u1 + 0.11, y0 - 0.055, 0.02)
    p_out0 = arch._face_pt(frame, u0 - 0.11, y0 - 0.055, 0.145)
    p_out1 = arch._face_pt(frame, u1 + 0.11, y0 - 0.055, 0.145)
    q = [scene.to_local(*p) for p in (p_in0, p_in1, p_out1, p_out0)]
    scene.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], frame_mat, uv_scale=2.0, force_up=True)
    if railing:
        for frac in (0.06, 0.5, 0.94):
            xu = u0 + (u1 - u0) * frac
            arch._emit_face_quad(scene, frame, xu - 0.02, xu + 0.02, y0 + 0.05, y0 + 0.95, 0.075, "DarkMetalFrameDE")
        arch._emit_face_quad(scene, frame, u0 + 0.02, u1 - 0.02, y0 + 0.92, y0 + 0.98, 0.085, "DarkMetalFrameDE")


arch._emit_window_recessed = cycle3_window_recessed


# --- Cycle 3 lightweight rooftop kit (HVAC, skylight monitors, vents) ---

def _add_skylight_monitor(sc: MapScene, cx: float, cz: float, deck_y: float, yaw: float, length: float = 5.6, width: float = 1.35) -> None:
    wrot_box(sc, cx, deck_y + 0.10, cz, length + 0.28, width + 0.24, 0.24, yaw, "SkylightFrameDE")
    wrot_box(sc, cx, deck_y + 0.32, cz, length, width, 0.34, yaw, "THA7WindowAtlasDE")
    wrot_box(sc, cx, deck_y + 0.54, cz, length + 0.20, width + 0.16, 0.09, yaw, "ParapetCopingDarkDE")
    n_mul = max(2, int(round(length / 1.8)))
    for k in range(1, n_mul):
        off = -length * 0.5 + length * (k / float(n_mul))
        mx = cx + math.cos(yaw) * off
        mz = cz + math.sin(yaw) * off
        wrot_box(sc, mx, deck_y + 0.34, mz, 0.11, width + 0.10, 0.44, yaw, "SkylightFrameDE")


def _add_roof_vent(sc: MapScene, x: float, z: float, deck_y: float, radius: float = 0.36, height: float = 0.95) -> None:
    wcyl(sc, x, z, deck_y - 0.03, deck_y + height, radius, "RoofVentSDE", segs=6, cap_top=True)
    wcyl(sc, x, z, deck_y + height, deck_y + height + 0.12, radius + 0.08, "SkylightFrameDE", segs=6, cap_top=True)


def decorate_flat_roof(sc: MapScene, bh: object, seed: int = 0, light: bool = False) -> None:
    """Add deterministic HVAC units, skylight monitors and vent stacks inside a flat roof footprint."""
    try:
        fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    except Exception:
        return
    if len(fp) < 3:
        return
    area = abs(_area2(fp)) * 0.5
    if area < 100.0:
        return
    cx = sum(p[0] for p in fp) / len(fp)
    cz = sum(p[1] for p in fp) / len(fp)
    deck_y = float(bh.eave_y) + 0.17
    # Principal axis from longest polygon edge
    bi = max(range(len(fp)), key=lambda i: math.hypot(fp[(i + 1) % len(fp)][0] - fp[i][0], fp[(i + 1) % len(fp)][1] - fp[i][1]))
    ex = fp[(bi + 1) % len(fp)][0] - fp[bi][0]
    ez = fp[(bi + 1) % len(fp)][1] - fp[bi][1]
    el = math.hypot(ex, ez) or 1.0
    ux, uz = ex / el, ez / el
    yaw = math.atan2(uz, ux)
    rng = random.Random(int(seed) * 131 + 7)
    # Extents in (u, v) relative to centroid
    us = [(p[0] - cx) * ux + (p[1] - cz) * uz for p in fp]
    vs = [(p[0] - cx) * (-uz) + (p[1] - cz) * ux for p in fp]
    u0, u1 = min(us) + 2.4, max(us) - 2.4
    v0, v1 = min(vs) + 2.2, max(vs) - 2.2
    if u1 - u0 < 3.0 or v1 - v0 < 2.2:
        return
    # Light pack for medium roofs; rich pack for large roofs
    n_sky = 0 if light else (2 if area >= 420 else (1 if area >= 190 else 0))
    n_hvac = 1 if (light or area < 230) else (2 if area < 600 else 3)
    n_vent = 2 if area < 230 else 3

    def place(obj_kind, u, v):
        px = cx + u * ux - v * uz
        pz = cz + u * uz + v * ux
        if obj_kind == "sky":
            L, W = (5.4, 1.35) if area >= 380 else (4.2, 1.25)
            if _rect_inside_poly(fp, px, pz, yaw, L * 0.5 + 0.25, W * 0.5 + 0.25, 0.35):
                _add_skylight_monitor(sc, px, pz, deck_y, yaw, length=L, width=W)
                return True
        elif obj_kind == "hvac":
            L, W, H = (3.2, 2.0, 1.45) if area >= 380 else (2.6, 1.7, 1.25)
            if _rect_inside_poly(fp, px, pz, yaw, L * 0.5 + 0.3, W * 0.5 + 0.3, 0.35):
                _add_rooftop_hvac(sc, px, pz, deck_y, yaw, length=L, width=W, height=H)
                return True
        else:
            if _rect_inside_poly(fp, px, pz, yaw, 0.55, 0.55, 0.3):
                _add_roof_vent(sc, px, pz, deck_y, radius=0.34 if area < 380 else 0.42, height=0.85 if area < 380 else 1.15)
                return True
        return False

    # Skylight monitors along spine (v=0)
    placed_s = 0
    for k in range(n_sky):
        f = (k + 0.5) / float(n_sky)
        u = u0 + (u1 - u0) * f
        for dv in (0.0, (v1 - v0) * 0.30, -(v1 - v0) * 0.30):
            if place("sky", u, dv):
                placed_s += 1
                break
    # HVAC units clustered toward ends / corners
    hv_fracs = [0.20, 0.80, 0.50][:n_hvac]
    hv_vs = [0.0, (v1 - v0) * 0.46, -(v1 - v0) * 0.46]
    hv_placed = 0
    for k in range(n_hvac):
        u = u0 + (u1 - u0) * hv_fracs[k] + rng.uniform(-0.8, 0.8)
        for dv in (hv_vs[k % 3], 0.0, -hv_vs[k % 3], (v1 - v0) * 0.3, -(v1 - v0) * 0.3):
            if place("hvac", u, dv):
                hv_placed += 1
                break
    # Roof vents
    v_placed = 0
    for k in range(n_vent):
        f = (k + 0.5) / float(n_vent)
        u = u0 + (u1 - u0) * f + rng.uniform(-1.2, 1.2)
        v = rng.uniform(v0 + 0.4, v1 - 0.4) if v1 - v0 > 1.2 else 0.0
        if place("vent", u, v):
            v_placed += 1


# --- 4-sided open bar (8 tris) for ladders, rungs, fence rails ---

def wbar4(sc: MapScene, p0: tuple[float, float, float], p1: tuple[float, float, float], thickness: float, mat: str, uv_scale: float | None = None) -> None:
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.hypot(dx, dy, dz)
    if L < 1e-4:
        return
    f = (dx / L, dy / L, dz / L)
    up = (0.0, 1.0, 0.0)
    rx = f[1] * up[2] - f[2] * up[1]
    ry = f[2] * up[0] - f[0] * up[2]
    rz = f[0] * up[1] - f[1] * up[0]
    rlen = math.hypot(rx, ry, rz)
    rv = (1.0, 0.0, 0.0) if rlen < 1e-4 else (rx / rlen, ry / rlen, rz / rlen)
    uv = (
        f[1] * rv[2] - f[2] * rv[1],
        f[2] * rv[0] - f[0] * rv[2],
        f[0] * rv[1] - f[1] * rv[0],
    )
    ht = thickness * 0.5

    def corner(base, sr, su):
        return (
            base[0] + rv[0] * ht * sr + uv[0] * ht * su,
            base[1] + rv[1] * ht * sr + uv[1] * ht * su,
            base[2] + rv[2] * ht * sr + uv[2] * ht * su,
        )

    def emit_quad(a, b, c, d):
        q = [sc.to_local(*p) for p in (a, b, c, d)]
        e1 = (q[1][0] - q[0][0], q[1][1] - q[0][1], q[1][2] - q[0][2])
        e2 = (q[2][0] - q[0][0], q[2][1] - q[0][1], q[2][2] - q[0][2])
        cx = e1[1] * e2[2] - e1[2] * e2[1]
        cy = e1[2] * e2[0] - e1[0] * e2[2]
        cz = e1[0] * e2[1] - e1[1] * e2[0]
        mx = 0.25 * (a[0] + b[0] + c[0] + d[0]) - 0.5 * (x0 + x1)
        my = 0.25 * (a[1] + b[1] + c[1] + d[1]) - 0.5 * (y0 + y1)
        mz = 0.25 * (a[2] + b[2] + c[2] + d[2]) - 0.5 * (z0 + z1)
        if cx * mx + cy * (-mz) + cz * my < 0.0:
            q = [q[0], q[3], q[2], q[1]]
        sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat, uv_scale=uv_scale)

    a0, a1 = corner(p0, -1, -1), corner(p0, 1, -1)
    a2, a3 = corner(p0, 1, 1), corner(p0, -1, 1)
    b0, b1 = corner(p1, -1, -1), corner(p1, 1, -1)
    b2, b3 = corner(p1, 1, 1), corner(p1, -1, 1)
    emit_quad(a0, a1, b1, b0)
    emit_quad(a1, a2, b2, b1)
    emit_quad(a2, a3, b3, b2)
    emit_quad(a3, a0, b0, b3)


# ==============================================================================
# Hero 1: MS Fulda -- 52m German Inland River Cargo Barge
# ==============================================================================

def add_ms_fulda_barge(sc: MapScene, cx: float = 8138.0, cz: float = -7292.0, yaw_deg: float = -22.0) -> None:
    """Bespoke 52m x 8.8m river cargo barge moored on the Fulda (live Sierra Water)."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    ux, uz = c, s
    vx, vz = -s, c

    def wp(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (cx + lx * ux + lz * vx, ly, cz + lx * uz + lz * vz)

    def lbox(lx0: float, lx1: float, ly0: float, ly1: float, lz0: float, lz1: float, mat: str, uv_scale: float | None = None, extend_to_keel: bool = False, skip_bottom: bool = False) -> None:
        mx = 0.5 * (lx0 + lx1)
        mz = 0.5 * (lz0 + lz1)
        ln = abs(lx1 - lx0)
        wd = abs(lz1 - lz0)
        y_a = BARGE_KEEL_Y if extend_to_keel else min(ly0, ly1)
        y_b = max(ly0, ly1)
        ht = abs(y_b - y_a)
        p = wp(mx, 0.5 * (y_a + y_b), mz)
        wrot_box(sc, p[0], p[1], p[2], ln, wd, ht, yaw, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)

    def lcyl(lx: float, lz: float, y0: float, y1: float, r: float, mat: str, segs: int = 10, cap_top: bool = True) -> None:
        wx, _, wz = wp(lx, 0.0, lz)
        wcyl(sc, wx, wz, y0, y1, r, mat, segs=segs, cap_top=cap_top)

    # --- 1. Lofted steel hull ---
    stations = [
        (-26.0, 0.72, -0.15),
        (-22.0, 0.96, 0.05),
        (-12.0, 1.00, 0.12),
        (0.0,   1.00, 0.14),
        (12.0,  1.00, 0.14),
        (21.0,  0.90, 0.12),
        (25.0,  0.56, 0.08),
        (26.0,  0.16, 0.02),
    ]

    def section_pts(xl: float, shrink: float, sheer: float):
        HW = 4.40 * shrink
        freeboard = 1.98 + sheer
        y_keel = BARGE_KEEL_Y
        y_bilge = 132.15
        y_wl = WATER_Y - 0.02
        y_mid = WATER_Y + freeboard * 0.62
        y_top = WATER_Y + freeboard
        return [
            (xl, y_keel, 0.0),
            (xl, y_bilge, HW * 0.62),
            (xl, y_wl, HW * 0.94),
            (xl, y_mid, HW * 1.00),
            (xl, y_top, HW * 0.96),
        ]

    profiles = [section_pts(xl, sh, sheer) for (xl, sh, sheer) in stations]
    for i in range(len(stations) - 1):
        pA = profiles[i]
        pB = profiles[i + 1]
        for k in range(4):
            a0, a1 = pA[k], pA[k + 1]
            b0, b1 = pB[k], pB[k + 1]
            mat = "BargeHullRedDE" if k == 0 else ("BargeHullSteelDE" if k == 1 else "BargeWhiteDE")
            q0 = (a0[0], a0[1], a0[2]); q1 = (b0[0], b0[1], b0[2]); q2 = (b1[0], b1[1], b1[2]); q3 = (a1[0], a1[1], a1[2])
            pts_w = [wp(*p) for p in (q0, q1, q2, q3)]
            wquad_out(sc, pts_w[0], pts_w[1], pts_w[2], pts_w[3], vx, vz, mat)
            q0p = (a0[0], a0[1], -a0[2]); q1p = (b0[0], b0[1], -b0[2]); q2p = (b1[0], b1[1], -b1[2]); q3p = (a1[0], a1[1], -a1[2])
            pts_p = [wp(*p) for p in (q0p, q1p, q2p, q3p)]
            wquad_out(sc, pts_p[0], pts_p[1], pts_p[2], pts_p[3], -vx, -vz, mat)

    for prof, xl in ((profiles[0], -26.0), (profiles[-1], 26.0)):
        for sgn in (-1.0, 1.0):
            for k in range(4):
                z0 = prof[k][2] * sgn; z1 = prof[k + 1][2] * sgn
                y0 = prof[k][1]; y1 = prof[k + 1][1]
                if abs(z0) < 0.01 and abs(z1) < 0.01:
                    continue
                mat = "BargeHullRedDE" if k < 2 else "BargeWhiteDE"
                p0 = wp(xl, y0, 0.0 if k == 0 else z0)
                p1 = wp(xl, y1, z1)
                if k == 0:
                    q = [sc.to_local(*p) for p in (wp(xl, y0, 0.0), wp(xl, y1, z1), wp(xl, prof[k + 1][1], 0.0))]
                    sc.mesh.add_tri_world(q[0], q[1], q[2], mat)
                    sc.mesh.add_tri_world(q[0], q[2], q[1], mat)
                else:
                    p2 = wp(xl, y1, z1)
                    p3 = wp(xl, y0, z0)
                    q = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
                    sc.mesh.add_quad_auto_uv(q[0], q[1], q[2], q[3], mat)
                    sc.mesh.add_quad_auto_uv(q[3], q[2], q[1], q[0], mat)

    deck_y = WATER_Y + 1.94
    for i in range(0, len(stations) - 1):
        xa = stations[i][0]; xb = stations[i + 1][0]
        wa = 4.40 * stations[i][1] * 0.93
        wb = 4.40 * stations[i + 1][1] * 0.93
        wquad_up(sc, wp(xa, deck_y, -wa), wp(xb, deck_y, -wb), wp(xb, deck_y, wb), wp(xa, deck_y, wa), "BargeDeckDE", uv_scale=0.5)

    # Cargo hold coaming walls (hidden undersides skipped)
    lbox(-11.5, 10.0, deck_y, deck_y + 0.55, 2.55, 2.80, "BargeWhiteDE", skip_bottom=True)
    lbox(-11.5, 10.0, deck_y, deck_y + 0.55, -2.80, -2.55, "BargeWhiteDE", skip_bottom=True)
    lbox(-11.5, -11.25, deck_y, deck_y + 0.55, -2.55, 2.55, "BargeWhiteDE", skip_bottom=True)
    lbox(9.75, 10.0, deck_y, deck_y + 0.55, -2.55, 2.55, "BargeWhiteDE", skip_bottom=True)
    lbox(-11.25, 9.75, deck_y + 0.02, deck_y + 0.14, -2.52, 2.52, "BargeHullSteelDE")

    # Stacked cargo containers + corrugated ribs (extended down to keel -> grounded inside hull)
    container_specs = [
        (-9.5, -0.2, 0.0, "BargeHullRedDE"),
        (-4.2, -0.3, 0.0, "BargeBlueDE"),
        (0.8,  -0.2, 0.0, "BargeGreenDE"),
        (5.8,  -0.3, 0.0, "BargeOrangeDE"),
        (-7.0, -0.3, 1.0, "BargeYellowDE"),
        (-1.6, -0.2, 1.0, "BargeWhiteDE"),
        (3.8,  -0.2, 1.0, "BargeBlueDE"),
    ]
    for lx_c, lz_c, tier, cmat in container_specs:
        cy_top = deck_y + 0.14 + tier * 2.58 + 2.54
        lbox(lx_c - 2.4, lx_c + 2.4, BARGE_KEEL_Y, cy_top, lz_c - 1.15, lz_c + 1.15, cmat, uv_scale=0.4, skip_bottom=True)
        for rk in (-1.8, 0.0, 1.8):
            lbox(lx_c + rk - 0.07, lx_c + rk + 0.07, BARGE_KEEL_Y, cy_top - 0.06, lz_c - 1.19, lz_c + 1.19, "BargeHullSteelDE", skip_bottom=True)

    # --- 2. Stern superstructure & wheelhouse ---
    lbox(-22.6, -14.2, BARGE_KEEL_Y, deck_y + 2.65, -2.75, 2.75, "BargeWhiteDE", uv_scale=0.5, skip_bottom=True)
    lbox(-22.8, -14.0, deck_y + 2.65, deck_y + 2.90, -2.92, 2.92, "BargeDeckDE", uv_scale=0.5)
    for sgn in (-1.0, 1.0):
        for wx_l in (-21.0, -19.2, -17.4, -15.6):
            lbox(wx_l - 0.52, wx_l + 0.52, deck_y + 1.28, deck_y + 2.05, sgn * 2.74, sgn * 2.82, "BargeGlassDE")
            lbox(wx_l - 0.62, wx_l + 0.62, deck_y + 2.05, deck_y + 2.14, sgn * 2.74, sgn * 2.84, "BargeHullSteelDE")
        for wx_l in (-22.0, -13.2, -11.8):
            p = wp(wx_l, deck_y + 1.50, sgn * 2.79)
            wrot_box(sc, p[0], p[1], p[2], 0.44, 0.06, 0.44, yaw, "BargeGlassDE")

    wh_y0 = deck_y + 2.90
    lbox(-20.2, -15.6, BARGE_KEEL_Y, wh_y0 + 2.42, -2.35, 2.35, "BargeWhiteDE", uv_scale=0.5, skip_bottom=True)
    lbox(-20.6, -14.9, wh_y0 + 2.42, wh_y0 + 2.66, -2.68, 2.68, "BargeDeckDE", uv_scale=0.5)
    for sgn in (-1.0, 1.0):
        for wx_l in (-19.5, -18.1, -16.7, -16.25):
            lbox(wx_l - 0.46, wx_l + 0.46, wh_y0 + 1.02, wh_y0 + 1.92, sgn * 2.34, sgn * 2.42, "BargeGlassDE")
        for wx_l in (-21.2, -15.0):
            lbox(wx_l - 0.28, wx_l + 0.28, deck_y + 0.82, deck_y + 1.36, sgn * 2.74, sgn * 2.84, "BargeOrangeDE")
    lbox(-15.65, -15.55, wh_y0 + 1.02, wh_y0 + 1.92, -2.05, -0.15, "BargeGlassDE")
    lbox(-15.65, -15.55, wh_y0 + 1.02, wh_y0 + 1.92, 0.15, 2.05, "BargeGlassDE")

    # Mast column + derrick cargo boom on foredeck
    mast_y0 = wh_y0 + 2.66
    lcyl(-17.8, 0.0, BARGE_KEEL_Y, mast_y0 + 5.6, 0.14, "BargeWhiteDE", segs=8)
    lbox(-18.9, -16.7, wh_y0 + 2.66, wh_y0 + 2.86, -0.09, 0.09, "BargeWhiteDE")
    lbox(-18.4, -17.2, wh_y0 + 2.86, wh_y0 + 3.16, -0.12, 0.12, "BargeWhiteDE")
    lbox(-16.2, -15.1, wh_y0 + 2.66, wh_y0 + 4.75, -0.55, 0.55, "BargeYellowDE")
    lbox(-16.24, -15.06, wh_y0 + 3.72, wh_y0 + 4.02, -0.59, 0.59, "BargeHullSteelDE")
    lbox(-16.32, -14.98, wh_y0 + 4.75, wh_y0 + 4.92, -0.63, 0.63, "BargeHullSteelDE")
    lbox(-15.60, -15.48, wh_y0 + 2.05, wh_y0 + 2.55, -0.25, 0.25, "BargeBlueDE")
    lbox(-15.66, -15.56, wh_y0 + 2.13, wh_y0 + 2.47, -0.17, 0.17, "BargeWhiteDE")
    # Derrick boom from mast base up-angled over cargo hold
    lcyl(11.4, 0.0, BARGE_KEEL_Y, deck_y + 3.4, 0.16, "BargeHullSteelDE", segs=8)
    wrot_bar(sc, wp(11.4, deck_y + 2.8, 0.0), wp(-4.0, deck_y + 6.6, 0.0), 0.16, "BargeWhiteDE")
    wrot_bar(sc, wp(11.4, deck_y + 3.3, 0.0), wp(11.4, deck_y + 2.8, 0.0), 0.07, "SteelDarkDE")
    wrot_bar(sc, wp(11.4, deck_y + 3.3, 0.0), wp(-17.8, mast_y0 + 5.4, 0.0), 0.05, "SteelDarkDE")
    wrot_bar(sc, wp(-4.0, deck_y + 6.6, 0.0), wp(-4.0, deck_y + 2.2, 0.0), 0.045, "SteelDarkDE")

    # --- 3. Bow foredeck: anchor winch, bollards, rails ---
    bow_y = WATER_Y + 2.02
    lbox(11.8, 13.4, bow_y + 0.52, bow_y + 1.05, -1.05, 1.05, "BargeDeckDE")
    lcyl(12.6, -0.55, bow_y + 1.05, bow_y + 1.55, 0.36, "BargeHullSteelDE", segs=10)
    lcyl(12.6, 0.55, bow_y + 1.05, bow_y + 1.55, 0.36, "BargeHullSteelDE", segs=10)
    for wx_l in (14.5, 18.5, 22.0):
        for sgn in (-1.0, 1.0):
            w_l = 3.4 if wx_l < 20 else (2.5 if wx_l < 23 else 1.2)
            lbox(wx_l - 0.14, wx_l + 0.14, bow_y, bow_y + 0.58, sgn * w_l - 0.14, sgn * w_l + 0.14, "SteelDarkDE")
    for sgn in (-1.0, 1.0):
        wrot_bar(sc, wp(14.2, bow_y + 1.05, sgn * 3.45), wp(21.8, bow_y + 1.10, sgn * 2.25), 0.06, "BargeWhiteDE")
        wrot_bar(sc, wp(21.8, bow_y + 1.10, sgn * 2.25), wp(25.0, bow_y + 0.92, sgn * 0.80), 0.06, "BargeWhiteDE")
    for sgn in (-1.0, 1.0):
        for rl in (-25.6, -24.4, -23.2):
            lbox(rl - 0.07, rl + 0.07, deck_y, deck_y + 1.0, sgn * 2.65 - 0.07, sgn * 2.65 + 0.07, "BargeWhiteDE")
        wrot_bar(sc, wp(-25.8, deck_y + 1.0, sgn * 2.65), wp(-22.8, deck_y + 1.0, sgn * 2.65), 0.06, "BargeWhiteDE")
    for wx_l in (-20.0, -14.0, -8.0, -2.0, 4.0, 10.0, 16.0):
        for sgn in (-1.0, 1.0):
            sh_w = 4.4 * (0.92 if wx_l > 12 or wx_l < -18 else 1.0)
            lbox(wx_l - 0.45, wx_l + 0.45, WATER_Y + 1.05, WATER_Y + 1.75, sgn * (sh_w + 0.04), sgn * (sh_w + 0.28), "RubberTireDE")
    for wx_l, wy_d in [(-24.2, deck_y), (13.8, bow_y), (21.0, bow_y - 0.1), (24.0, bow_y - 0.3)]:
        for sgn in (-1.0, 1.0):
            lbox(wx_l - 0.16, wx_l + 0.16, wy_d, wy_d + 0.52, sgn * 1.65 - 0.16, sgn * 1.65 + 0.16, "SteelDarkDE")
    lbox(-26.5, -25.4, 131.95, 133.45, -0.10, 0.10, "BargeHullRedDE")
    lbox(-25.9, -25.2, 132.55, 133.35, -0.75, 0.75, "BargeHullRedDE")

    # Mooring hawsers from stern & bow to nearby quay bollards
    wrot_bar(sc, wp(-25.5, deck_y + 0.35, -2.9), (8094.0, 135.90, -7310.5), 0.045, "MooringRopeDE")
    wrot_bar(sc, wp(24.5, bow_y - 0.3, 1.4), (8180.0, 135.70, -7281.0), 0.045, "MooringRopeDE")


# ==============================================================================
# Hero 2: Hafenbruecke -- TRUE OPEN MASONRY SEGMENTAL ARCH BRIDGE
# ==============================================================================

def _bridge_center_x(z: float) -> float:
    return 7961.5 + (z + 7290.0) * 0.254


def add_hafenbruecke(sc: MapScene) -> None:
    """Open 3-span masonry segmental arch bridge across the Fulda:
    - cutwater piers + abutments with springer imposts
    - open parabolic/segmental arch barrels (hollow underneath, shadowed soffit)
    - projecting radial voussoir rings & keystones on both outer elevations
    - open spandrel colonnades (daylight gaps between stone columns)
    - shallow deck deck-slab (top 139.42 below FSB asphalt 139.87+)
    - continuous stone parapet balustrades, pilaster piers & heritage lanterns.
    """
    z_north = -7292.0
    z_south = -7166.0
    zs_piers = [-7272.0, -7246.0, -7222.0, -7194.0]
    ux, uz = 0.2460, 0.9693
    vx, vz = 0.9693, -0.2460
    yaw_br = math.atan2(uz, ux)

    # Arch span parameters
    W_PIER = 22.8       # inside/down to wing piers
    W_ARCH = 22.6       # arch barrel width (s in [-11.3, +11.3], strictly inside asphalt edge 11.5..12.5)
    W_DECK = 22.8       # deck slab under road
    DECK_BOT = 139.08
    DECK_TOP = 139.42   # verified <= min road_y - 0.45 (no road_hits!)
    OFF_RING = 14.45    # verified >= 12.5 max bridge asphalt |s| + 0.62 parapet + lamp inward arm clearance (0 asphalt hits)
    Y_SPRING = 133.75
    Y_RISE = 2.95
    T_RING = 0.72

    # --- 1. Cutwater piers, abutments & springer imposts ---
    for pi, zp in enumerate(zs_piers):
        cxp = _bridge_center_x(zp)
        if pi in (1, 2):
            base_y = 132.15
            top_y = 139.40
            # Main pier shaft
            wrot_box(sc, cxp, 0.5 * (base_y + top_y), zp, 4.6, W_PIER, top_y - base_y, yaw_br, "PierStoneDE", uv_scale=0.35)
            # Cycle 4: rusticated plinth base courses (stepped projecting ashlar bands + waterline stain)
            wrot_box(sc, cxp, 0.5 * (132.15 + 135.0), zp, 5.15, W_PIER + 0.55, 135.0 - 132.15, yaw_br, "QuayStoneDE", uv_scale=0.35)
            # Dark waterline algae/silt band wrapping the pier base at live water datum
            wrot_box(sc, cxp, 133.72, zp, 5.28, W_PIER + 0.68, 0.62, yaw_br, "QuayWaterlineDE", uv_scale=0.5, skip_bottom=True)
            # 4 projecting rusticated stone courses between waterline and springline
            for k_c, yc_ in enumerate((134.34, 134.66, 135.02, 135.38)):
                proj = 0.16 if (k_c % 2 == 0) else 0.06
                wrot_box(sc, cxp, yc_, zp, 4.86 + proj, W_PIER + 0.56 + proj * 2.0, 0.24, yaw_br, "QuayCourseDE" if k_c % 2 else "QuayStoneDE", uv_scale=0.5, skip_bottom=True)
            # Vertical rustication pilaster strips on pier sides (visual relief from water-level view)
            for su_ in (-1.35, 0.0, 1.35):
                for sv_ in (-1.0, 1.0):
                    wrot_box(sc, cxp + su_ * (0.2460) - sv_ * (W_PIER * 0.5 + 0.10) * (0.9693),
                             0.5 * (135.2 + Y_SPRING + 0.2),
                             zp + su_ * (0.9693) + sv_ * (W_PIER * 0.5 + 0.10) * (0.2460),
                             0.46, 0.26, (Y_SPRING + 0.2) - 135.2, yaw_br, "QuayStoneDE", uv_scale=0.5, skip_bottom=True)
            # Springer impost collar at arch springline
            wrot_box(sc, cxp, Y_SPRING + 0.12, zp, 5.2, W_ARCH + 0.35, 0.34, yaw_br, "BridgeStoneDE", uv_scale=0.4)
            # Cutwaters upstream & downstream (pointed prow + pitched cap)
            for sgn in (-1.0, 1.0):
                ax = cxp + sgn * ux * 2.3
                az = zp + sgn * uz * 2.3
                tipx = cxp + sgn * ux * 5.4
                tipz = zp + sgn * uz * 5.4
                lx0, lz0 = ax - vx * 2.15, az - vz * 2.15
                lx1, lz1 = ax + vx * 2.15, az + vz * 2.15
                for y_a, y_b, mat in ((132.15, 134.4, "PierStoneDE"), (134.4, 138.2, "BridgeStoneDE")):
                    wquad_out(sc, (lx0, y_a, lz0), (tipx, y_a, tipz), (tipx, y_b, tipz), (lx0, y_b, lz0), -vx, -vz, mat, double_sided=True)
                    wquad_out(sc, (lx1, y_a, lz1), (tipx, y_a, tipz), (tipx, y_b, tipz), (lx1, y_b, lz1), vx, vz, mat, double_sided=True)
                # Cycle 4: dark waterline stain & horizontal rustication reveals wrapping the cutwater prow
                for y_st0, y_st1, m_st in ((133.42, 133.98, "QuayWaterlineDE"), (134.56, 134.78, "QuayCourseDE"), (135.68, 135.88, "QuayCourseDE")):
                    wquad_out(sc, (lx0, y_st0, lz0), (tipx, y_st0, tipz), (tipx, y_st1, tipz), (lx0, y_st1, lz0), -vx, -vz, m_st, double_sided=True)
                    wquad_out(sc, (lx1, y_st0, lz1), (tipx, y_st0, tipz), (tipx, y_st1, tipz), (lx1, y_st1, lz1), vx, vz, m_st, double_sided=True)
                # Sloped cutwater stone cap (from y=138.2 at face rising to 139.4 at tip)
                wquad_up(sc, (lx0, 138.2, lz0), (lx1, 138.2, lz1), (tipx, 139.4, tipz), (tipx, 139.4, tipz), "QuayCapDE")
                wquad_up(sc, (lx0, 138.2, lz0), (tipx, 139.4, tipz), (tipx, 139.4, tipz), (lx1, 138.2, lz1), "QuayCapDE")
                wrot_box(sc, 0.5 * (ax + tipx), 138.95, 0.5 * (az + tipz), 3.3, 4.3, 0.16, yaw_br, "QuayCapDE")
            # Pier cap stone
            wrot_box(sc, cxp, 139.46, zp, 5.4, W_PIER + 0.45, 0.14, yaw_br, "QuayCapDE", uv_scale=0.4)
        else:
            gy_p = sc.ground_y(cxp, zp)
            base_y = min(gy_p, 136.0) - 2.6
            top_y = 139.40
            wrot_box(sc, cxp, 0.5 * (base_y + 139.12), zp, 8.0, W_PIER + 0.4, 139.12 - base_y, yaw_br, "QuayStoneDE", uv_scale=0.35)
            wrot_box(sc, cxp, 139.18, zp, 8.4, W_PIER + 0.6, 0.14, yaw_br, "QuayCapDE", uv_scale=0.4)
            # Abutment springer impost
            wrot_box(sc, cxp, Y_SPRING + 0.12, zp + (2.9 if pi == 0 else -2.9), 1.6, W_ARCH + 0.3, 0.36, yaw_br, "BridgeStoneDE")

    # --- 2. Three OPEN SEGMENTAL ARCH SPANS ---
    span_pairs = [(zs_piers[0], zs_piers[1]), (zs_piers[1], zs_piers[2]), (zs_piers[2], zs_piers[3])]

    def arch_y(z: float, za: float, zb: float) -> float:
        zc = 0.5 * (za + zb)
        half = 0.5 * (zb - za)
        t = max(-1.0, min(1.0, (z - zc) / half))
        return Y_SPRING + Y_RISE * (1.0 - t * t)

    for si, (za, zb) in enumerate(span_pairs):
        nseg = 12
        # Arch barrel ring segments (open underneath!)
        for i in range(nseg):
            z0 = za + (zb - za) * (i / nseg)
            z1 = za + (zb - za) * ((i + 1) / nseg)
            c0 = _bridge_center_x(z0)
            c1 = _bridge_center_x(z1)
            a0 = arch_y(z0, za, zb)
            a1 = arch_y(z1, za, zb)
            # Outer barrel ring (stone/concrete) from intrados to extrados
            b0, b1 = a0, a0 + T_RING
            t0, t1 = a1, a1 + T_RING
            hw = W_ARCH * 0.5
            # 4 corners on each face (left s=-hw, right s=+hw)
            # Bottom (soffit - dark shadowed underside) - emit double-sided
            p00 = (c0 - hw * vx, a0, z0 - hw * vz)
            p01 = (c0 + hw * vx, a0, z0 + hw * vz)
            p10 = (c1 - hw * vx, a1, z1 - hw * vz)
            p11 = (c1 + hw * vx, a1, z1 + hw * vz)
            # Top of arch ring (extrados)
            q00 = (c0 - hw * vx, b0, z0 - hw * vz)
            q01 = (c0 + hw * vx, b0, z0 + hw * vz)
            q10 = (c1 - hw * vx, b1, z1 - hw * vz)
            q11 = (c1 + hw * vx, b1, z1 + hw * vz)
            # Emit closed arch ring segment faces (single-sided, outward-oriented -> compact)
            wquad_out(sc, p00, p10, p11, p01, 0.0, 1.0, "BridgeConcreteDE", double_sided=True)
            wquad_out(sc, q00, q10, q11, q01, 0.0, -1.0, "BridgeConcreteDE")
            wquad_out(sc, p00, q00, q10, p10, -vx, -vz, "BridgeStoneDE")
            wquad_out(sc, p01, q01, q11, p11, vx, vz, "BridgeStoneDE")

        # Outer projecting VOUSSOIR RING + KEYSTONE on both outer elevations (s=+/-OFF_RING)
        nv = 12
        for side in (-1.0, 1.0):
            for i in range(nv):
                z0 = za + 0.5 + (zb - za - 1.0) * (i / nv)
                z1 = za + 0.5 + (zb - za - 1.0) * ((i + 1) / nv)
                a0 = arch_y(z0, za, zb)
                a1 = arch_y(z1, za, zb)
                # radial depth 0.95m projecting below intrados by 0.30 & above extrados by 0.25
                is_key = (i == nv // 2)
                ext_lo = 0.28 if not is_key else 0.50
                ext_hi = T_RING + 0.20 if not is_key else T_RING + 0.48
                w_out = 0.58 if not is_key else 0.82
                hw_s = w_out * 0.5
                s_c = side * OFF_RING
                # 4 corners at z0, z1 offset along s_c+/-hw_s
                # inner face center line
                cx0, cz0 = _bridge_center_x(z0) + s_c * vx, z0 + s_c * vz
                cx1, cz1 = _bridge_center_x(z1) + s_c * vx, z1 + s_c * vz
                # radial outward direction (approx perpendicular to tangent of arch curve)
                dz = z1 - z0
                dy = a1 - a0
                dlen = math.hypot(dz * uz, dy) or 1.0
                # unit radial normal in (z,y) plane pointing outward from water (downward/away from arch center)
                nz_r = dy / dlen * 0.35
                ny_r = -abs(dz) / dlen
                # Fix sign so ny_r < 0 (points downward toward intrados)
                ny_r = -abs(dz) / dlen
                nz_r = (dy / dlen) * (1.0 if dz < 0 else -1.0)
                pz0_in = z0 - nz_r * ext_lo; py0_in = a0 + ny_r * ext_lo
                pz1_in = z1 - nz_r * ext_lo; py1_in = a1 + ny_r * ext_lo
                pz0_out = z0 + nz_r * ext_hi; py0_out = a0 + ny_r * ext_hi
                pz1_out = z1 + nz_r * ext_hi; py1_out = a1 + ny_r * ext_hi
                # 8 corners of voussoir block
                lx_i0 = cx0 - hw_s * vx; lz_i0 = cz0 - hw_s * vz
                lx_i1 = cx1 - hw_s * vx; lz_i1 = cz1 - hw_s * vz
                rx_i0 = cx0 + hw_s * vx; rz_i0 = cz0 + hw_s * vz
                rx_i1 = cx1 + hw_s * vx; rz_i1 = cz1 + hw_s * vz
                # Faces: outer elevation (along s_c) + inner elevation + intrados + extrados + joints
                v_mat = "BridgeVoussoirDE" if (is_key or i % 2 == 0) else "BridgeVoussoirAltDE"
                wquad_out(sc, (lx_i0, py0_in, lz_i0), (lx_i1, py1_in, lz_i1), (lx_i1, py1_out, lz_i1), (lx_i0, py0_out, lz_i0), side * vx, side * vz, v_mat)
                wquad_out(sc, (rx_i0, py0_in, rz_i0), (rx_i1, py1_in, rz_i1), (rx_i1, py1_out, rz_i1), (rx_i0, py0_out, rz_i0), -side * vx, -side * vz, "BridgeStoneDE")
                wquad_out(sc, (lx_i0, py0_in, lz_i0), (rx_i0, py0_in, rz_i0), (rx_i1, py1_in, rz_i1), (lx_i1, py1_in, lz_i1), 0.0, 1.0, "BridgeStoneDE", double_sided=True)
                wquad_out(sc, (lx_i0, py0_out, lz_i0), (rx_i0, py0_out, rz_i0), (rx_i1, py1_out, rz_i1), (lx_i1, py1_out, lz_i1), 0.0, -1.0, "BridgeStoneDE")

        # --- 3. OPEN SPANDREL COLONNADES & DECORATIVE SPANDREL ARCH RIBS ---
        # Outer spandrel wall piers at s=+/-OFF_RING (outside asphalt), leaving true open gaps
        # Top cornice beam under parapet
        for side in (-1.0, 1.0):
            s_c = side * OFF_RING
            # Spandrel top cornice beam continuous along span
            cx_m = _bridge_center_x(0.5 * (za + zb)) + s_c * vx
            cz_m = 0.5 * (za + zb) + s_c * vz
            span_len = (zb - za) * uz
            wrot_box(sc, cx_m, 139.04, cz_m, span_len + 0.4, 0.58, 0.34, yaw_br, "BridgeStoneDE")
            # 5 open-spandrel stone columns per side per span from arch extrados to deck beam
            ncol = 5
            for ci in range(ncol):
                frac = (ci + 0.5) / ncol
                zc = za + (zb - za) * frac
                ay = arch_y(zc, za, zb) + T_RING
                col_bot = max(ay - 0.18, 133.80)
                col_top = 138.90
                if col_top - col_bot < 0.35:
                    continue
                cxc = _bridge_center_x(zc) + s_c * vx
                czc = zc + s_c * vz
                # Column shaft (Cycle 6: alternating warm/dark ashlar tones across the open colonnade)
                alt_col = ((si + ci) % 2 == 0)
                wrot_box(sc, cxc, 0.5 * (col_bot + col_top), czc, 0.95, 0.56, col_top - col_bot, yaw_br, "BridgeVoussoirAltDE" if alt_col else "BridgeVoussoirDE", skip_bottom=True)
                # Capital & dark base collar (alternating light/dark capitals for deeper colonnade rhythm)
                wrot_box(sc, cxc, col_top - 0.16, czc, 1.25, 0.68, 0.22, yaw_br, "QuayCapDE" if alt_col else "BridgeStoneDE", skip_bottom=True)
                wrot_box(sc, cxc, col_bot + 0.22, czc, 1.15, 0.64, 0.18, yaw_br, "QuayCourseDE" if alt_col else "BridgeStoneDE", skip_bottom=True)
            # Small internal spandrel relieving arch ribs between outer columns (visual depth)
            for ci in range(2):
                zc = za + (zb - za) * (0.28 + 0.44 * ci)
                ay = arch_y(zc, za, zb) + T_RING
                # inner spandrel wall segment (short, at s=+/-5.8 inside deck)
                s_in = side * 5.8
                cxi = _bridge_center_x(zc) + s_in * vx
                czi = zc + s_in * vz
                wrot_box(sc, cxi, 0.5 * (max(ay - 0.1, 134.0) + 139.0), czi, 0.7, 0.42, max(0.3, 139.0 - max(ay - 0.1, 134.0)), yaw_br, "BridgeConcreteDE")

        # Shallow deck slab carrying the FSB road (top 139.42, strictly below asphalt)
        zc_s = 0.5 * (za + zb)
        ccx = _bridge_center_x(zc_s)
        span_l = (zb - za) * uz
        wrot_box(sc, ccx, 0.5 * (DECK_BOT + DECK_TOP), zc_s, span_l + 2.6, W_DECK, DECK_TOP - DECK_BOT, yaw_br, "BridgeConcreteDE")
        # Deck underside shadow box (narrower, gives depth)
        wrot_box(sc, ccx, DECK_BOT - 0.12, zc_s, span_l + 1.2, W_DECK - 3.0, 0.24, yaw_br, "BridgeDarkDE")

    # --- 4. Continuous stone parapet balustrades + pilaster piers (outside asphalt) ---
    y_par_bot = 139.14
    y_par_top = 141.28
    n_p = 18

    def par_pt(z: float, side: int) -> tuple[float, float]:
        cx = _bridge_center_x(z)
        return (cx + side * OFF_RING * vx, z + side * OFF_RING * vz)

    for side in (-1, 1):
        for i in range(n_p):
            za = z_north + (z_south - z_north) * i / n_p
            zb = z_north + (z_south - z_north) * (i + 1) / n_p
            xa, zpa = par_pt(za, side); xb, zpb = par_pt(zb, side)
            ang = math.atan2(zpb - zpa, xb - xa)
            segL = math.hypot(xb - xa, zpb - zpa)
            xc = 0.5 * (xa + xb); zc = 0.5 * (zpa + zpb)
            # Recessed balustrade wall core (skip hidden underside faces -> Cycle 6 hero budget)
            wrot_box(sc, xc, 0.5 * (y_par_bot + y_par_top), zc, segL + 0.04, 0.54, y_par_top - y_par_bot, ang, "BridgeStoneDE", uv_scale=0.35, skip_bottom=True)
            # Projecting plinth & top coping rails (gives carved panel relief)
            wrot_box(sc, xc, y_par_bot + 0.12, zc, segL + 0.04, 0.64, 0.24, ang, "QuayCapDE", uv_scale=0.5, skip_bottom=True)
            wrot_box(sc, xc, y_par_top + 0.10, zc, segL + 0.05, 0.68, 0.20, ang, "QuayCapDE", uv_scale=0.5, skip_bottom=True)
            # Projecting pilaster pier every 3 panels
            if i % 3 == 0:
                wrot_box(sc, xa, y_par_top - 0.62, zpa, 0.76, 0.72, 1.42, yaw_br, "BridgeVoussoirDE", skip_bottom=True)
                wrot_box(sc, xa, y_par_top + 0.14, zpa, 0.86, 0.82, 0.18, yaw_br, "QuayCapDE", skip_bottom=True)
                wrot_box(sc, xa, y_par_top + 0.32, zpa, 0.56, 0.56, 0.20, yaw_br, "QuayCapDE", skip_bottom=True)
        # End terminal pier blocks
        for ze in (z_north + 0.4, z_south - 0.4):
            xe, zpe = par_pt(ze, side)
            wrot_box(sc, xe, y_par_top - 0.45, zpe, 1.0, 0.80, 1.75, yaw_br, "BridgeVoussoirDE", skip_bottom=True)
            wrot_box(sc, xe, y_par_top + 0.52, zpe, 1.12, 0.92, 0.22, yaw_br, "QuayCapDE", skip_bottom=True)

    # --- 5. Heritage bridge lamp posts mounted on parapet pilaster piers ---
    lamp_zs = [-7278.0, -7258.0, -7238.0, -7218.0, -7198.0, -7178.0]
    for zl in lamp_zs:
        for side in (-1, 1):
            xl, zpl = par_pt(zl, side)
            y_base = y_par_top + 0.05
            wrot_box(sc, xl, y_base + 0.42, zpl, 0.36, 0.36, 0.84, yaw_br, "BridgeStoneDE", skip_bottom=True)
            wrot_box(sc, xl, y_base + 2.05, zpl, 0.20, 0.20, 2.45, yaw_br, "SteelDarkDE", skip_bottom=True)
            arm_dir = -1.0 if side > 0 else 1.0
            arm_len = 0.46
            lx_head = xl + arm_dir * arm_len * vx
            lz_head = zpl + arm_dir * arm_len * vz
            wrot_box(sc, lx_head - arm_dir * 0.23 * vx, y_base + 3.22, lz_head - arm_dir * 0.23 * vz, 0.10, 0.46, 0.10, yaw_br, "SteelDarkDE")
            wrot_box(sc, lx_head, y_base + 2.98, lz_head, 0.38, 0.38, 0.14, yaw_br, "SteelDarkDE", skip_bottom=True)
            wrot_box(sc, lx_head, y_base + 3.19, lz_head, 0.30, 0.30, 0.34, yaw_br, "LampLanternDE", skip_bottom=True)
            wrot_box(sc, lx_head, y_base + 3.42, lz_head, 0.40, 0.40, 0.12, yaw_br, "SteelDarkDE", skip_bottom=True)


# ==============================================================================
# Hero 3: Quay promenade, railings, bollards, reeds, harbor crane, boats, pier
# ==============================================================================

def _dress_quay_wall(sc: MapScene, mx: float, mz: float, nx: float, nz: float, L: float, ang: float, bottom_y: float, y_top: float, water_face_off: float, wall_w: float) -> None:
    """Weathered quay wall face dressing on the water side: dark waterline algae stain band,
    two proud ashlar string-course bands and light-block seam relief."""
    # Waterline staining band (dark wet algae / silt near live water datum 133.44)
    wl_h = max(0.55, min(1.15, 133.96 - bottom_y))
    yc_wl = bottom_y + wl_h * 0.5
    wrot_box(sc, mx - nx * (water_face_off + 0.018), yc_wl, mz - nz * (water_face_off + 0.018), L + 0.30, 0.06, wl_h, ang, "QuayWaterlineDE", uv_scale=0.5, skip_bottom=True)
    # Ashlar horizontal damping courses below promenade cap
    span = max(0.4, (y_top - 0.15) - (bottom_y + wl_h))
    if span > 0.7:
        for k, frac in enumerate((0.30, 0.68)):
            yc = (bottom_y + wl_h) + span * frac
            wrot_box(sc, mx - nx * (water_face_off + 0.020), yc, mz - nz * (water_face_off + 0.020), L + 0.30, 0.055, 0.15, ang, "QuayCourseDE", uv_scale=0.5, skip_bottom=True)
    # Under-coping shadow reveal band
    wrot_box(sc, mx - nx * (water_face_off + 0.022), y_top - 0.055, mz - nz * (water_face_off + 0.022), L + 0.30, 0.06, 0.10, ang, "QuayCourseDE", uv_scale=0.5, skip_bottom=True)


def add_bank_promenade(sc: MapScene, pts_water_edge: list[tuple[float, float]], apron_w: float = 2.35, top_h: float = 0.30, bottom_y: float = 132.45, wall_w: float = 0.80, with_rail: bool = True, with_bollards: bool = True, with_piles: bool = True, name_tag: str = "") -> None:
    """Continuous dressed stone quay wall + stone promenade apron + dark metal railing + bollards + fender piles."""
    n = len(pts_water_edge)
    for i in range(n - 1):
        x0, z0 = pts_water_edge[i]
        x1, z1 = pts_water_edge[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ang = math.atan2(dz, dx)
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        # Segment normal (-dz, dx)
        nx, nz = -dz / L, dx / L
        # Determine which side is dry (higher terrain)
        g_p = sc.ground_y(mx + nx * 2.5, mz + nz * 2.5)
        g_m = sc.ground_y(mx - nx * 2.5, mz - nz * 2.5)
        if g_m > g_p:
            nx, nz = -nx, -nz
            g_dry = g_m
        else:
            g_dry = g_p
        # Skip segment if dry side is asphalt or very low/water
        apron_probe = (mx + nx * 1.1, mz + nz * 1.1)
        outer_probe = (mx + nx * (0.5 + apron_w * 0.85), mz + nz * (0.5 + apron_w * 0.85))
        if sc.is_asphalt(*apron_probe) or sc.fsb.has_asphalt(*apron_probe) or sc.is_asphalt(*outer_probe) or sc.fsb.has_asphalt(*outer_probe):
            # fallback: just wall + cap, no apron inward
            y_top = min(max(g_dry + top_h, WATER_Y + 1.15), 138.2)
            wrot_box(sc, mx, 0.5 * (bottom_y + y_top), mz, L + 0.3, wall_w, y_top - bottom_y, ang, "QuayStoneDE", uv_scale=0.35)
            wrot_box(sc, mx, y_top + 0.10, mz, L + 0.35, wall_w + 0.22, 0.22, ang, "QuayCapDE", uv_scale=0.5)
            _dress_quay_wall(sc, mx, mz, nx, nz, L, ang, bottom_y, y_top, wall_w * 0.5, wall_w)
            continue
        g_apron = max(sc.ground_y(apron_probe[0], apron_probe[1]), sc.ground_y(outer_probe[0], outer_probe[1]), WATER_Y + 1.10)
        y_top = g_apron + 0.12
        # 1. Quay wall (extending slightly into water)
        wrot_box(sc, mx - nx * 0.22, 0.5 * (bottom_y + y_top), mz - nz * 0.22, L + 0.32, wall_w, y_top - bottom_y, ang, "QuayStoneDE", uv_scale=0.35, skip_bottom=True)
        # Wall coping cap
        wrot_box(sc, mx - nx * 0.15, y_top + 0.08, mz - nz * 0.15, L + 0.36, wall_w + 0.24, 0.20, ang, "QuayCapDE", uv_scale=0.5, skip_bottom=True)
        # Cycle 3: weathered waterline stain + ashlar courses on water-facing wall face (offset 0.22 + wall_w/2)
        _dress_quay_wall(sc, mx - nx * 0.22, mz - nz * 0.22, nx, nz, L, ang, bottom_y, y_top, wall_w * 0.5, wall_w)
        # 2. Dressed stone promenade apron (sloping top from wall to outer edge, deep buried skirt)
        ap_off = 0.42 + apron_w * 0.5
        ap_top_y = y_top + 0.02
        ap_bot_y = min(bottom_y + 0.2, g_dry - 1.2)
        wrot_box(sc, mx + nx * ap_off, 0.5 * (ap_bot_y + ap_top_y), mz + nz * ap_off, L + 0.25, apron_w, ap_top_y - ap_bot_y, ang, "QuayApronDE", uv_scale=0.6, skip_bottom=True)
        # Subtle outer curb strip of apron
        wrot_box(sc, mx + nx * (0.48 + apron_w), 0.5 * (ap_bot_y + ap_top_y + 0.05), mz + nz * (0.48 + apron_w), L + 0.25, 0.22, (ap_top_y + 0.05) - ap_bot_y, ang, "QuayCapDE", uv_scale=0.5, skip_bottom=True)

        # 3. Dark metal riverfront railing along water edge of apron
        if with_rail and L >= 3.0:
            rail_off = 0.62
            rx0, rz0 = x0 + nx * rail_off, z0 + nz * rail_off
            rx1, rz1 = x1 + nx * rail_off, z1 + nz * rail_off
            y_rb = ap_top_y
            n_posts = max(2, int(round(L / 3.4)) + 1)
            for k in range(n_posts):
                t = k / (n_posts - 1)
                px = rx0 + (rx1 - rx0) * t
                pz = rz0 + (rz1 - rz0) * t
                wcyl(sc, px, pz, min(y_rb, sc.ground_y(px, pz)) - 0.45, y_rb + 1.02, 0.038, "RailingDarkDE", segs=5, cap_top=False)
            # Continuous horizontal rails (length >= 3m -> wire-exempt)
            wrot_bar(sc, (rx0, y_rb + 0.98, rz0), (rx1, y_rb + 0.98, rz1), 0.065, "RailingDarkDE")
            wrot_bar(sc, (rx0, y_rb + 0.56, rz0), (rx1, y_rb + 0.56, rz1), 0.042, "RailingDarkDE")
            wrot_bar(sc, (rx0, y_rb + 0.16, rz0), (rx1, y_rb + 0.16, rz1), 0.042, "RailingDarkDE")

        # 4. Dense cast-iron mooring bollards & timber fender piles
        n_b = max(1, int(round(L / 10.5)))
        for k in range(n_b):
            t = (k + 0.5) / n_b
            bx = x0 + dx * t + nx * 0.98
            bz = z0 + dz * t + nz * 0.98
            if not sc.is_asphalt(bx, bz):
                by = max(y_top, sc.ground_y(bx, bz))
                wcyl(sc, bx, bz, min(by, sc.ground_y(bx, bz)) - 0.35, by + 0.56, 0.16, "SteelDarkDE", segs=8, cap_top=True)
                wcyl(sc, bx, bz, by - 0.25, by + 0.40, 0.24, "SteelDarkDE", segs=8, cap_top=True)
        if with_piles:
            n_p = max(1, int(round(L / 11.5)))
            for k in range(n_p):
                t = (k + 0.4) / n_p
                tx = x0 + dx * t - nx * 0.62
                tz = z0 + dz * t - nz * 0.62
                if sc.ground_y(tx, tz) < WATER_Y + 0.8:
                    wcyl(sc, tx, tz, 132.10, WATER_Y + 1.12, 0.14, "TimberPileDE", segs=7, cap_top=True)


def add_river_stairs(sc: MapScene, wx: float, wz: float, dir_x: float, dir_z: float, width: float = 2.8, n_steps: int = 9) -> None:
    """Stepped dressed-stone river access stairs descending into the Fulda."""
    L = math.hypot(dir_x, dir_z)
    ux, uz = dir_x / L, dir_z / L
    vx, vz = -uz, ux
    y_top = max(sc.ground_y(wx, wz), WATER_Y + 1.25) + 0.10
    step_h = 0.17
    step_d = 0.42
    for i in range(n_steps):
        y_st = y_top - i * step_h
        if y_st < WATER_Y - 0.25:
            break
        cx = wx + ux * (i * step_d + step_d * 0.5)
        cz = wz + uz * (i * step_d + step_d * 0.5)
        hw = width * 0.5
        # Step block from below water to step top
        ang = math.atan2(uz, ux)
        wrot_box(sc, cx, 0.5 * (132.15 + y_st), cz, step_d + 0.04, width, y_st - 132.15, ang, "QuayApronDE" if i % 2 == 0 else "BridgeStoneDE", uv_scale=0.5)
    # Flanking stone cheek walls
    for sgn in (-1.0, 1.0):
        cx = wx + ux * (n_steps * step_d * 0.5) + sgn * vx * (width * 0.5 + 0.22)
        cz = wz + uz * (n_steps * step_d * 0.5) + sgn * vz * (width * 0.5 + 0.22)
        ang = math.atan2(uz, ux)
        wrot_box(sc, cx, 0.5 * (132.30 + y_top + 0.25), cz, n_steps * step_d + 0.4, 0.42, (y_top + 0.25) - 132.30, ang, "QuayStoneDE", uv_scale=0.45)
        wrot_box(sc, cx, y_top + 0.32, cz, n_steps * step_d + 0.48, 0.52, 0.14, ang, "QuayCapDE", uv_scale=0.5)


def add_bank_reeds_safe(sc: MapScene, pts_xz: list[tuple[float, float]], height: float = 1.45, width: float = 1.10, seed: int = 555, min_y: float = 134.0, max_y: float = 135.9, seg_step: float = 2.4) -> int:
    """Organic alphaMode=MASK reed & grass clumps using compact multi-angle foliage cards
    (BotanicalLeafMaskDE / BotanicalLeafDarkDE), strictly off asphalt & grounded at bank waterline.
    """
    if len(pts_xz) < 2:
        return 0
    rng = random.Random(int(seed))
    stations = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.4:
            continue
        n = max(1, int(math.ceil(L / seg_step)))
        for k in range(n):
            t = (k + 0.5) / n
            wx = x0 + dx * t; wz = z0 + dz * t
            if sc.is_asphalt(wx, wz) or sc.fsb.has_asphalt(wx, wz):
                continue
            gy = sc.ground_y(wx, wz)
            if min_y <= gy <= max_y:
                stations.append((wx, wz, gy, math.atan2(dz, dx)))
    placed = 0
    for si, (wx, wz, gy, seg_ang) in enumerate(stations):
        h_cur = min(1.75, max(0.85, height * rng.uniform(0.85, 1.15)))
        w_cur = min(1.45, max(0.80, width * rng.uniform(0.88, 1.12)))
        top_y = max(gy, WATER_Y) + h_cur
        bot_y = max(WATER_Y - 0.04, top_y - 2.10)
        # Ensure connected to bank/ground: bottom at min(gy, WATER_Y) - 0.15 if on bank
        bot_y = min(bot_y, max(WATER_Y - 0.10, min(gy, WATER_Y) - 0.25))
        top_y = max(top_y, bot_y + 1.35)
        dy = min(2.12, top_y - bot_y)
        mid_y = 0.5 * (bot_y + top_y)
        base_ang = seg_ang + rng.uniform(-0.35, 0.35)

        def emit(px_w, py_w, pz_w, u_w, v_w, hu, hv, mat):
            cl = sc.to_local(px_w, py_w, pz_w)
            ul = (u_w[0], -u_w[2], u_w[1])
            vl = (v_w[0], -v_w[2], v_w[1])
            sc.add_foliage_card(cl, ul, vl, hu, hv, mat_name=mat)

        # Compact multi-angle crossed reed cards (NO opaque core)
        for ci, (a_off, mat, h_frac, hu_frac) in enumerate([
            (0.0, "BotanicalLeafDarkDE", 0.98, 0.48),
            (1.18, "BotanicalLeafMaskDE", 0.92, 0.48),
        ]):
            ang = base_ang + a_off + rng.uniform(-0.18, 0.18)
            hx, hz = math.cos(ang), math.sin(ang)
            emit(wx, mid_y, wz, (hx, 0.0, hz), (0.0, 1.0, 0.0), w_cur * hu_frac, 0.5 * dy * h_frac, mat)
        # Leaning reed blade card
        ang_d = base_ang + math.pi * 0.5 + rng.uniform(-0.25, 0.25)
        hx, hz = math.cos(ang_d), math.sin(ang_d)
        emit(wx, mid_y, wz, (hx, 0.0, hz), (0.14 * hx, 0.99, 0.14 * hz), 0.36 * w_cur, 0.5 * dy, "BotanicalLeafMaskDE")
        placed += 1
    return placed


def add_grass_verge_hedges(sc: MapScene, pts_xz: list[tuple[float, float]], style: str = "wild_shrub_slope", height: float = 0.95, width: float = 0.95, seed: int = 88) -> None:
    """Organic alphaMode=MASK low grass/shrub verge via add_hedge (audit-cleared, no core strings)."""
    if len(pts_xz) < 2:
        return
    # Verify all points dry, off-asphalt, inside sector
    for p in pts_xz:
        if sc.is_asphalt(p[0], p[1]) or sc.fsb.has_asphalt(p[0], p[1]) or sc.ground_y(p[0], p[1]) < 135.0:
            return
    try:
        sc.add_hedge(pts_xz, height=height, width=width, style=style, seed=seed)
    except Exception as exc:
        print(f"[KS-012] hedge skip: {exc}")


def add_harbor_crane(sc: MapScene, wx: float, wz: float, yaw_deg: float = 18.0) -> None:
    """Historic Wesertor Hafen steel portal slewing crane."""
    gy = sc.ground_y(wx, wz)
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)

    def loc(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (wx + lx * c - lz * s, gy + ly, wz + lx * s + lz * c)

    def cbox(lx0, lx1, ly0, ly1, lz0, lz1, mat, uv_scale=None):
        p = loc(0.5 * (lx0 + lx1), 0.5 * (ly0 + ly1), 0.5 * (lz0 + lz1))
        wrot_box(sc, p[0], p[1], p[2], abs(lx1 - lx0), abs(lz1 - lz0), abs(ly1 - ly0), yaw, mat, uv_scale=uv_scale)

    # Masonry plinth foundation (buried -0.8m)
    cbox(-2.5, 2.5, -0.8, 0.55, -2.5, 2.5, "QuayCapDE", uv_scale=0.5)
    # Portal legs continuous into ground
    for lx in (-1.8, 1.8):
        for lz in (-1.8, 1.8):
            cbox(lx - 0.22, lx + 0.22, -0.6, 3.55, lz - 0.22, lz + 0.22, "CraneBlueDE")
    cbox(-2.2, 2.2, 3.1, 3.55, -2.2, 2.2, "CraneBlueDE")
    cbox(-1.45, 1.45, 3.55, 4.0, -1.45, 1.45, "QuayCapDE")
    cbox(-1.15, 1.15, 4.0, 6.8, -0.75, 1.35, "CraneYellowDE")
    cbox(1.15, 1.20, 5.15, 6.45, -0.50, 1.10, "BargeGlassDE")
    cbox(-0.82, 0.82, 5.15, 6.45, 1.35, 1.40, "BargeGlassDE")
    # Operator cab guard railing & access ladder
    for k in range(3):
        wrot_bar(sc, loc(-1.12, 4.15 + k * 0.30, -0.72), loc(-1.12, 4.15 + k * 0.30, 1.32), 0.035, "SteelDarkDE")
    for k in range(7):
        wrot_bar(sc, loc(1.38, 0.6 + k * 0.48, -0.45), loc(1.38, 0.6 + k * 0.48, 0.45), 0.04, "CraneYellowDE")
    wrot_bar(sc, loc(1.38, 0.4, -0.45), loc(1.38, 3.9, -0.45), 0.05, "CraneYellowDE")
    wrot_bar(sc, loc(1.38, 0.4, 0.45), loc(1.38, 3.9, 0.45), 0.05, "CraneYellowDE")

    ty0, ty1 = 4.0, 13.6
    for lx in (-0.75, 0.75):
        for lz in (-0.75, 0.75):
            cbox(lx - 0.12, lx + 0.12, 3.55, ty1, lz - 0.12, lz + 0.12, "CraneBlueDE")
    for step in range(6):
        yy = ty0 + 0.8 + step * 1.32
        cbox(-0.78, 0.78, yy - 0.06, yy + 0.06, -0.78, -0.64, "CraneBlueDE")
        cbox(-0.78, 0.78, yy - 0.06, yy + 0.06, 0.64, 0.78, "CraneBlueDE")
        cbox(-0.78, -0.64, yy - 0.06, yy + 0.06, -0.78, 0.78, "CraneBlueDE")
        cbox(0.64, 0.78, yy - 0.06, yy + 0.06, -0.78, 0.78, "CraneBlueDE")
        if step < 5:
            for lz_s in (-0.71, 0.71):
                wrot_bar(sc, loc(-0.72, yy, lz_s), loc(0.72, yy + 1.28, lz_s), 0.09, "CraneBlueDE")
                wrot_bar(sc, loc(0.72, yy, lz_s), loc(-0.72, yy + 1.28, lz_s), 0.09, "CraneBlueDE")
    cbox(-3.6, -0.85, 8.8, 11.4, -1.05, 1.05, "CraneBlueDE")
    cbox(-4.4, -3.4, 8.9, 11.6, -0.95, 0.95, "SteelDarkDE")
    p_top_l = loc(-0.4, 17.2, 0.0)
    for zp in (-0.68, 0.68):
        wrot_bar(sc, loc(-0.72, 13.5, zp), p_top_l, 0.14, "CraneBlueDE")
        wrot_bar(sc, loc(0.72, 13.5, zp), p_top_l, 0.12, "CraneBlueDE")
    cbox(-0.75, -0.05, 16.85, 17.25, -0.42, 0.42, "CraneYellowDE")
    jib_root = loc(0.8, 12.9, 0.0)
    jib_tip = loc(12.8, 16.2, 2.2)
    for dy, dz in ((0.55, 0.42), (-0.55, 0.42), (0.55, -0.42), (-0.55, -0.42)):
        wrot_bar(sc, (jib_root[0], jib_root[1] + dy, jib_root[2] + dz), (jib_tip[0], jib_tip[1] + dy, jib_tip[2] + dz), 0.14, "CraneYellowDE")
    n_j = 5
    for k in range(n_j):
        t0 = k / n_j; t1 = (k + 1) / n_j
        a0 = (jib_root[0] + (jib_tip[0] - jib_root[0]) * t0, jib_root[1] + (jib_tip[1] - jib_root[1]) * t0, jib_root[2] + (jib_tip[2] - jib_root[2]) * t0)
        a1 = (jib_root[0] + (jib_tip[0] - jib_root[0]) * t1, jib_root[1] + (jib_tip[1] - jib_root[1]) * t1, jib_root[2] + (jib_tip[2] - jib_root[2]) * t1)
        for d in (-0.45, 0.45):
            wrot_bar(sc, (a0[0], a0[1] + d, a0[2] + 0.38), (a1[0], a1[1] + d, a1[2] + 0.38), 0.09, "CraneBlueDE")
            wrot_bar(sc, (a0[0], a0[1] + d, a0[2] - 0.38), (a1[0], a1[1] + d, a1[2] - 0.38), 0.09, "CraneBlueDE")
        wrot_bar(sc, (a0[0], a0[1] - 0.5, a0[2] + 0.4), (a1[0], a1[1] + 0.5, a1[2] + 0.4), 0.08, "CraneBlueDE")
        wrot_bar(sc, (a0[0], a0[1] - 0.5, a0[2] - 0.4), (a1[0], a1[1] + 0.5, a1[2] - 0.4), 0.08, "CraneBlueDE")
    wrot_bar(sc, p_top_l, (jib_tip[0], jib_tip[1] + 0.55, jib_tip[2] + 0.42), 0.06, "SteelDarkDE")
    wrot_bar(sc, p_top_l, (jib_tip[0], jib_tip[1] - 0.55, jib_tip[2] - 0.42), 0.06, "SteelDarkDE")
    wrot_bar(sc, p_top_l, loc(-3.6, 11.3, 0.0), 0.07, "SteelDarkDE")
    hook_top = (jib_tip[0], jib_tip[1] - 0.45, jib_tip[2])
    hook_bot = (jib_tip[0] - 0.3, jib_tip[1] - 7.6, jib_tip[2])
    wrot_bar(sc, (hook_top[0], hook_top[1], hook_top[2] + 0.08), hook_bot, 0.045, "SteelDarkDE")
    wrot_bar(sc, (hook_top[0], hook_top[1], hook_top[2] - 0.08), hook_bot, 0.045, "SteelDarkDE")
    wrot_box(sc, hook_bot[0], hook_bot[1] - 0.30, hook_bot[2], 0.55, 0.34, 0.55, 0.0, "CraneYellowDE")
    hx, hy, hz = hook_bot[0], hook_bot[1] - 0.95, hook_bot[2]
    wrot_box(sc, hx, hy, hz, 0.12, 0.12, 0.55, 0.0, "SteelDarkDE")
    wrot_box(sc, hx + 0.18, hy - 0.25, hz, 0.36, 0.10, 0.14, 0.0, "SteelDarkDE")


def add_small_boat(sc: MapScene, cx: float, cz: float, yaw_deg: float = 0.0, length: float = 8.2, beam: float = 2.5, hull_mat: str = "BoatHullWhiteDE", cabin: bool = True, mast_h: float = 0.0, sail: bool = False) -> None:
    """Bespoke small river launch or sailboat floating on live Sierra Water; keel below bed."""
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    ux, uz = c, s
    vx, vz = -s, c

    def wp(lx, ly, lz):
        return (cx + lx * ux + lz * vx, ly, cz + lx * uz + lz * vz)

    def lbox(lx0, lx1, ly0, ly1, lz0, lz1, mat, uv_scale=None, extend=False):
        mx = 0.5 * (lx0 + lx1); mz = 0.5 * (lz0 + lz1)
        y_a = WATER_Y - 0.95 if extend else min(ly0, ly1)
        y_b = max(ly0, ly1)
        p = wp(mx, 0.5 * (y_a + y_b), mz)
        wrot_box(sc, p[0], p[1], p[2], abs(lx1 - lx0), abs(lz1 - lz0), abs(y_b - y_a), yaw, mat, uv_scale=uv_scale)

    HL = length * 0.5
    HB = beam * 0.5
    y_wl = WATER_Y + 0.28
    y_deck = WATER_Y + 0.68
    stations = [
        (-HL, 0.42, y_deck + 0.06),
        (-HL * 0.55, 0.94, y_deck + 0.04),
        (0.0, 1.0, y_deck),
        (HL * 0.55, 0.90, y_deck + 0.05),
        (HL * 0.90, 0.42, y_deck + 0.14),
        (HL, 0.06, y_deck + 0.20),
    ]
    def prof(xl, sh, ytop):
        return [(xl, WATER_Y - 0.90, 0.0), (xl, y_wl, HB * sh * 0.88), (xl, ytop, HB * sh)]
    P = [prof(*st) for st in stations]
    for i in range(len(stations) - 1):
        A, B = P[i], P[i + 1]
        for sgn in (-1.0, 1.0):
            for k, mat in ((0, "BargeHullRedDE"), (1, hull_mat)):
                a0, a1 = A[k], A[k + 1]
                b0, b1 = B[k], B[k + 1]
                p0 = wp(a0[0], a0[1], sgn * a0[2])
                p1 = wp(b0[0], b0[1], sgn * b0[2])
                p2 = wp(b1[0], b1[1], sgn * b1[2])
                p3 = wp(a1[0], a1[1], sgn * a1[2])
                wquad_out(sc, p0, p1, p2, p3, sgn * vx, sgn * vz, mat)
    wquad_up(sc, wp(-HL * 0.95, y_deck + 0.03, -HB * 0.82), wp(HL * 0.85, y_deck + 0.05, -HB * 0.42), wp(HL * 0.85, y_deck + 0.05, HB * 0.42), wp(-HL * 0.95, y_deck + 0.03, HB * 0.82), "BargeDeckDE", uv_scale=0.6)
    lbox(-HL - 0.04, -HL + 0.10, WATER_Y - 0.75, y_deck + 0.06, -HB * 0.40, HB * 0.40, hull_mat)
    for sgn in (-1.0, 1.0):
        lbox(-HL * 0.8, HL * 0.55, y_deck - 0.06, y_deck + 0.10, sgn * HB * 0.96 - 0.09, sgn * HB * 0.96 + 0.09, "TimberDockDE")
    if cabin:
        lbox(-HL * 0.55, HL * 0.18, WATER_Y - 0.90, y_deck + 1.28, -HB * 0.72, HB * 0.72, hull_mat, uv_scale=0.5, extend=True)
        lbox(-HL * 0.58, HL * 0.22, y_deck + 1.28, y_deck + 1.42, -HB * 0.78, HB * 0.78, "BargeDeckDE", uv_scale=0.5)
        for wx_l in (-HL * 0.40, -HL * 0.14, HL * 0.06):
            for sgn in (-1.0, 1.0):
                lbox(wx_l - 0.42, wx_l + 0.42, y_deck + 0.62, y_deck + 1.12, sgn * HB * 0.72 - 0.03, sgn * HB * 0.72 + 0.03, "BargeGlassDE")
        lbox(HL * 0.18, HL * 0.22, y_deck + 0.60, y_deck + 1.12, -HB * 0.56, HB * 0.56, "BargeGlassDE")
        for sgn in (-1.0, 1.0):
            lbox(-HL * 0.58, HL * 0.20, y_deck + 1.42, y_deck + 1.84, sgn * HB * 0.74 - 0.03, sgn * HB * 0.74 + 0.03, "MastAluDE")
    if mast_h > 0.5:
        p = wp(0.0, (WATER_Y - 0.95 + y_deck + mast_h) * 0.5, 0.0)
        wrot_box(sc, p[0], p[1], p[2], 0.14, 0.14, (y_deck + mast_h) - (WATER_Y - 0.95), yaw, "MastAluDE")
        if sail:
            p_b = wp(-HL * 0.32, y_deck + 1.45, 0.0)
            wrot_box(sc, p_b[0], p_b[1], p_b[2], HL * 0.68, 0.10, 0.12, yaw, "MastAluDE")
            p_s = wp(-HL * 0.32, y_deck + 1.56, 0.0)
            wrot_box(sc, p_s[0], p_s[1], p_s[2], HL * 0.64, 0.20, 0.18, yaw, "SailCreamDE")
            wrot_bar(sc, wp(0.0, y_deck + mast_h - 0.3, 0.0), wp(HL * 0.94, y_deck + 0.25, 0.0), 0.035, "SteelDarkDE")
            wrot_bar(sc, wp(0.0, y_deck + mast_h - 0.3, 0.0), wp(-HL * 0.94, y_deck + 0.15, 0.0), 0.035, "SteelDarkDE")


def add_yacht_club_pier(sc: MapScene, bank_x: float = 8288.0, bank_z: float = -7304.0, out_x: float = 8254.0, out_z: float = -7320.0) -> None:
    """Yacht Club Kassel timber jetty supported on driven pilings, with railings, gangway & lifebuoy station."""
    dx = out_x - bank_x; dz = out_z - bank_z
    L = math.hypot(dx, dz)
    ang = math.atan2(dz, dx)
    deck_y = WATER_Y + 0.72
    n_seg = 5
    for i in range(n_seg):
        t0 = i / n_seg; t1 = (i + 1) / n_seg
        x0 = bank_x + dx * t0; z0 = bank_z + dz * t0
        x1 = bank_x + dx * t1; z1 = bank_z + dz * t1
        xc, zc = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        sl = math.hypot(x1 - x0, z1 - z0)
        wrot_box(sc, xc, deck_y, zc, sl + 0.06, 2.6, 0.22, ang, "TimberDockDE", uv_scale=0.5)
        for off in (-0.85, 0.85):
            ox = xc - math.sin(ang) * off; oz = zc + math.cos(ang) * off
            wrot_box(sc, ox, 0.5 * (deck_y - 0.30 + 132.15), oz, sl + 0.06, 0.24, (deck_y - 0.10) - 132.15, ang, "TimberPileDE", uv_scale=0.5)
    n_pil = 7
    for i in range(n_pil):
        t = i / (n_pil - 1)
        px = bank_x + dx * t; pz = bank_z + dz * t
        for off in (-1.10, 1.10):
            ox = px - math.sin(ang) * off
            oz = pz + math.cos(ang) * off
            wcyl(sc, ox, oz, 132.20, deck_y + 0.32, 0.15, "TimberPileDE", segs=8, cap_top=True)
    # Outer dock platform
    px_c = out_x + math.cos(ang) * 2.4
    pz_c = out_z + math.sin(ang) * 2.4
    wrot_box(sc, px_c, deck_y, pz_c, 5.2, 3.6, 0.24, ang, "TimberDockDE", uv_scale=0.5)
    for off in (-1.2, 1.2):
        ox = px_c - math.sin(ang) * off
        oz = pz_c + math.cos(ang) * off
        wrot_box(sc, ox, 0.5 * (deck_y - 0.1 + 132.15), oz, 5.1, 0.24, (deck_y - 0.1) - 132.15, ang, "TimberPileDE", uv_scale=0.5)
    for ox_off, oz_off in ((2.2, -1.5), (2.6, 1.5)):
        px = px_c - math.sin(ang) * ox_off
        pz = pz_c + math.cos(ang) * ox_off
        wcyl(sc, px, pz, 132.20, deck_y + 0.38, 0.15, "TimberPileDE", segs=8, cap_top=True)
    # Dock shelter (grounded to riverbed pillar + attached roof)
    sx, sz = bank_x + dx * 0.55, bank_z + dz * 0.55
    wrot_box(sc, sx, 0.5 * (132.15 + deck_y + 2.30), sz, 3.2, 2.1, (deck_y + 2.30) - 132.15, ang, "TimberDockDE")
    wrot_box(sc, sx, deck_y + 2.38, sz, 3.7, 2.6, 0.18, ang, "BargeWhiteDE", uv_scale=0.5)
    # Timber gangway ramp from shore bank to pier root
    gx0, gz0 = 8272.0, -7308.0
    gx1, gz1 = 8263.0, -7311.5
    wrot_bar(sc, (gx0, sc.ground_y(gx0, gz0) + 0.10, gz0), (gx1, deck_y + 0.04, gz1), 0.22, "TimberDockDE")
    # Handrails on both sides of pier + lifebuoy post at outer end
    for side in (-1.0, 1.0):
        off_r = side * 1.22
        rx0 = bank_x - math.sin(ang) * off_r; rz0 = bank_z + math.cos(ang) * off_r
        rx1 = out_x - math.sin(ang) * off_r; rz1 = out_z + math.cos(ang) * off_r
        for i in range(6):
            t = i / 5.0
            ox = rx0 + (rx1 - rx0) * t
            oz = rz0 + (rz1 - rz0) * t
            wcyl(sc, ox, oz, deck_y - 0.15, deck_y + 0.95, 0.042, "RailingDarkDE", segs=6, cap_top=True)
        wrot_bar(sc, (rx0, deck_y + 0.92, rz0), (rx1, deck_y + 0.92, rz1), 0.055, "RailingDarkDE")
        wrot_bar(sc, (rx0, deck_y + 0.50, rz0), (rx1, deck_y + 0.50, rz1), 0.038, "RailingDarkDE")
    # Lifebuoy post + orange ring on outer platform
    lbx, lbz = px_c - math.cos(ang) * 2.1, pz_c - math.sin(ang) * 2.1
    wcyl(sc, lbx, lbz, 132.40, deck_y + 1.45, 0.055, "RailingDarkDE", segs=8, cap_top=True)
    wrot_box(sc, lbx + math.sin(ang) * 0.08, deck_y + 1.15, lbz - math.cos(ang) * 0.08, 0.72, 0.10, 0.72, ang, "BargeOrangeDE")


# ==============================================================================
# Cycle 3 working-harbor, quay ladders, riprap & allotment garden details
# ==============================================================================

def add_mooring_ladder(sc: MapScene, wx: float, wz: float, nx_out: float, nz_out: float, top_y: float | None = None, bot_y: float = 132.55) -> None:
    """Recessed steel quay mooring ladder on the water-facing side of a stone quay wall.
    (wx, wz) is the dry bank top point; (nx_out, nz_out) points outward toward the water."""
    if top_y is None:
        top_y = max(sc.ground_y(wx, wz), WATER_Y + 1.0) + 0.04
    tx, tz = -nz_out, nx_out
    ang = math.atan2(nz_out, nx_out) + math.pi * 0.5  # along tangent
    # Dark recessed cheek frame proud of wall face
    face_off = 0.62
    fx = wx + nx_out * face_off
    fz = wz + nz_out * face_off
    wrot_box(sc, fx + nx_out * 0.03, 0.5 * (bot_y + top_y + 0.06), fz + nz_out * 0.03, 1.04, 0.16, (top_y + 0.06) - bot_y, ang, "BridgeDarkDE", uv_scale=0.6, skip_bottom=True)
    # Twin vertical steel side rails
    rail_top = top_y + 0.86
    for sgn in (-1.0, 1.0):
        rx = fx + tx * sgn * 0.27 + nx_out * 0.12
        rz = fz + tz * sgn * 0.27 + nz_out * 0.12
        wbar4(sc, (rx, bot_y, rz), (rx, rail_top, rz), 0.075, "SteelDarkDE", uv_scale=0.6)
    # Rungs every 0.32 m
    n_r = max(4, int((rail_top - 0.15 - (bot_y + 0.25)) / 0.44))
    for k in range(n_r):
        ry = bot_y + 0.30 + k * 0.44
        if ry > top_y + 0.20:
            break
        ax = fx - tx * 0.27 + nx_out * 0.12
        az = fz - tz * 0.27 + nz_out * 0.12
        bx = fx + tx * 0.27 + nx_out * 0.12
        bz = fz + tz * 0.27 + nz_out * 0.12
        wbar4(sc, (ax, ry, az), (bx, ry, bz), 0.055, "SteelDarkDE", uv_scale=0.6)
    # Curved grab-hoop handrails rising above promenade apron
    for sgn in (-1.0, 1.0):
        rx = fx + tx * sgn * 0.27 + nx_out * 0.12
        rz = fz + tz * sgn * 0.27 + nz_out * 0.12
        wbar4(sc, (rx, top_y + 0.06, rz), (rx + nx_out * 0.14, top_y + 0.64, rz + nz_out * 0.14), 0.06, "SteelDarkDE")
        wbar4(sc, (rx + nx_out * 0.14, top_y + 0.64, rz + nz_out * 0.14), (rx + nx_out * 0.56, top_y + 0.82, rz + nz_out * 0.56), 0.06, "SteelDarkDE")
        wbar4(sc, (rx + nx_out * 0.56, top_y + 0.82, rz + nz_out * 0.56), (rx + nx_out * 0.82, top_y + 0.06, rz + nz_out * 0.82), 0.06, "SteelDarkDE")


def add_riprap_stones(sc: MapScene, pts_xz: list[tuple[float, float]], seed: int = 321, every: float = 2.6, size: float = 0.95) -> int:
    """Scattered angular riprap revetment boulders at the waterline / grass bank transition."""
    rng = random.Random(int(seed))
    placed = 0
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        n = max(1, int(math.ceil(L / every)))
        for k in range(n):
            t = (k + 0.5) / n
            wx = x0 + dx * t + rng.uniform(-0.35, 0.35)
            wz = z0 + dz * t + rng.uniform(-0.35, 0.35)
            gy = sc.ground_y(wx, wz)
            if gy < 133.55 or gy > 135.75:
                continue
            if sc.is_asphalt(wx, wz) or sc.fsb.has_asphalt(wx, wz):
                continue
            w_sz = size * rng.uniform(0.72, 1.18)
            h_sz = w_sz * rng.uniform(0.55, 0.78)
            y_bot = max(132.55, min(gy, 133.9) - 0.95)
            y_top = max(gy + 0.12, 133.62) + h_sz * 0.45
            yaw = rng.uniform(0.0, math.pi)
            wrot_box(sc, wx, 0.5 * (y_bot + y_top), wz, w_sz * rng.uniform(1.0, 1.55), w_sz * rng.uniform(0.75, 1.05), y_top - y_bot, yaw, "RiprapStoneDE", uv_scale=0.6, skip_bottom=True)
            placed += 1
    return placed


def add_crane_tracks(sc: MapScene, cx: float, cz: float, yaw_deg: float = 18.0, half_len: float = 8.0) -> None:
    """Harbor portal-crane sleeper track: timber/concrete sleepers half-buried in quay yard,
    twin steel rails and yellow/blue end buffer stops."""
    yaw = math.radians(yaw_deg)
    ux, uz = math.cos(yaw), math.sin(yaw)
    vx, vz = -uz, ux
    # Highest ground along rail centre line -> flat datum for rails
    ys = []
    for k in range(-4, 5):
        t = half_len * k / 4.0
        ys.append(sc.ground_y(cx + ux * t, cz + uz * t))
    y_base = max(ys) + 0.015
    n_ties = 17
    for i in range(n_ties):
        t = -half_len + (2.0 * half_len) * (i / float(n_ties - 1))
        px = cx + ux * t
        pz = cz + uz * t
        gy = sc.ground_y(px, pz)
        top = y_base + 0.09
        bot = min(gy - 0.55, top - 1.0)
        wrot_box(sc, px, 0.5 * (bot + top), pz, 0.28, 2.55, top - bot, yaw, "TimberPileDE", uv_scale=0.6, skip_bottom=True)
    # Twin steel rails (gauge 3.70 m)
    for lat in (-1.85, 1.85):
        rx = cx + vx * lat
        rz = cz + vz * lat
        wrot_box(sc, rx, y_base + 0.20, rz, 2.0 * half_len + 0.5, 0.12, 0.15, yaw, "SteelDarkDE", uv_scale=0.6)
        wrot_box(sc, rx, y_base + 0.115, rz, 2.0 * half_len + 0.5, 0.20, 0.055, yaw, "SteelDarkDE", uv_scale=0.6)
    # Buffer stops at both ends
    for sgn in (-1.0, 1.0):
        tx = cx + ux * sgn * (half_len + 0.55)
        tz = cz + uz * sgn * (half_len + 0.55)
        gy = sc.ground_y(tx, tz)
        for lat in (-1.85, 1.85):
            px = tx + vx * lat
            pz = tz + vz * lat
            wrot_box(sc, px, 0.5 * (gy - 0.45 + y_base + 0.95), pz, 0.30, 0.30, (y_base + 0.95) - (gy - 0.45), yaw, "CraneBlueDE", uv_scale=0.6, skip_bottom=True)
            wrot_box(sc, px, y_base + 0.72, pz, 0.56, 0.54, 0.28, yaw, "CraneYellowDE", uv_scale=0.6)
        wrot_box(sc, tx, y_base + 0.42, tz, 0.24, 4.1, 0.22, yaw, "CraneBlueDE", uv_scale=0.6)
        wrot_box(sc, tx - ux * sgn * 0.10, y_base + 0.55, tz - uz * sgn * 0.10, 0.16, 3.9, 0.42, yaw, "CraneYellowDE", uv_scale=0.6)


def _add_corrugated_container(sc: MapScene, cx: float, cz: float, yaw: float, length: float, width: float, height: float, mat: str, stack_levels: int = 1, tier_dy: float = 2.58, lite: bool = False) -> None:
    gy = sc.ground_y(cx, cz)
    y_bot = min(gy - 0.35, gy - 0.3)
    for lvl in range(stack_levels):
        y0 = gy - 0.12 if lvl == 0 else gy + 0.12 + (lvl - 1) * tier_dy + 2.52
        y1 = gy + 0.12 + lvl * tier_dy + 2.52
        if lvl == 0:
            y0 = y_bot
        h = y1 - y0
        wrot_box(sc, cx, 0.5 * (y0 + y1), cz, length, width, h, yaw, mat, uv_scale=0.5)
        # Corner posts
        c, s = math.cos(yaw), math.sin(yaw)
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                px = cx + sx * (length * 0.5 - 0.08) * c - sz * (width * 0.5 + 0.02) * s
                pz = cz + sx * (length * 0.5 - 0.08) * s + sz * (width * 0.5 + 0.02) * c
                wrot_box(sc, px, 0.5 * (y0 + y1), pz, 0.16, 0.10, h, yaw, "SteelDarkDE", uv_scale=0.6)
        # Corrugated side ribs (4 per long side; lite=2 per side for dense yard stacks)
        rib_ks = (-1, 1) if lite else (-1, 0, 1)
        for sz in (-1.0, 1.0):
            for k in rib_ks:
                off = k * length * 0.28
                px = cx + off * c - sz * (width * 0.5 + 0.045) * s
                pz = cz + off * s + sz * (width * 0.5 + 0.045) * c
                wrot_box(sc, px, 0.5 * (y0 + y1), pz, 0.14, 0.08, h * 0.92, yaw, "SteelDarkDE", uv_scale=0.6)


def add_harbor_cargo_yard(sc: MapScene) -> None:
    """Stacked corrugated cargo containers, timber stacks, gravel mound, crates, cable reels & cast-iron mooring cleats."""
    # 1. Stacked containers (two high) & single container
    _add_corrugated_container(sc, 8074.0, -7306.5, math.radians(8.0), 6.06, 2.44, 2.6, "ContainerTealDE", stack_levels=2, tier_dy=2.56)
    _add_corrugated_container(sc, 8064.5, -7310.2, math.radians(8.0), 6.06, 2.44, 2.6, "ContainerRustDE", stack_levels=1)
    _add_corrugated_container(sc, 8081.5, -7300.5, math.radians(74.0), 5.4, 2.30, 2.5, "ContainerBlueDE", stack_levels=1)
    # 2. Timber stack (3 layered plank packs on bearers)
    tx, tz = 8070.0, -7304.0
    yaw_t = math.radians(5.0)
    gy_t = sc.ground_y(tx, tz)
    wrot_box(sc, tx, gy_t + 0.05, tz, 3.85, 1.35, 0.18, yaw_t, "SteelDarkDE", uv_scale=0.6)
    for lvl in range(3):
        wrot_box(sc, tx + (lvl - 1) * 0.04, gy_t + 0.14 + lvl * 0.36 + 0.16, tz, 3.75 - lvl * 0.12, 1.28 - lvl * 0.05, 0.32, yaw_t, "TimberDockDE", uv_scale=0.5)
        for k in range(-2, 3):
            c, s = math.cos(yaw_t), math.sin(yaw_t)
            px = tx + k * 0.68 * c
            pz = tz + k * 0.68 * s
            wrot_box(sc, px, gy_t + 0.14 + lvl * 0.36 + 0.16, pz, 0.06, 1.30 - lvl * 0.05, 0.33, yaw_t, "TimberPileDE", uv_scale=0.6)
    # 3. Gravel mound (truncated stepped pyramid)
    gx, gz = 8078.2, -7305.6
    gy_g = sc.ground_y(gx, gz)
    yaw_g = math.radians(14.0)
    tiers = ((3.8, 3.4, 0.0, 0.72), (2.7, 2.3, 0.72, 1.38), (1.5, 1.25, 1.38, 1.92))
    y_bot_g = gy_g - 0.40
    for li, (ll, lw, ya, yb) in enumerate(tiers):
        y0 = y_bot_g if li == 0 else gy_g + ya
        y1 = gy_g + yb
        wrot_box(sc, gx, 0.5 * (y0 + y1), gz, ll, lw, y1 - y0, yaw_g + li * 0.05, "GravelPileDE", uv_scale=0.7, skip_bottom=(li > 0))
    # 4. Cargo crates & pallet boxes
    for cx, cz, yaw_deg, L, W, H, mat in (
        (8054.0, -7318.5, 20.0, 2.4, 1.65, 1.35, "TimberDockDE"),
        (8052.4, -7316.6, 12.0, 1.35, 1.15, 1.05, "TimberPileDE"),
        (8064.0, -7321.5, -8.0, 2.9, 2.5, 1.25, "ContainerBlueDE"),
        (8065.9, -7322.9, 6.0, 1.4, 1.15, 0.95, "TimberDockDE"),
    ):
        gy_c = sc.ground_y(cx, cz)
        y0 = gy_c - 0.35
        y1 = gy_c + H
        wrot_box(sc, cx, 0.5 * (y0 + y1), cz, L, W, y1 - y0, math.radians(yaw_deg), mat, uv_scale=0.6, skip_bottom=True)
        wrot_box(sc, cx, y1 + 0.03, cz, L + 0.08, W + 0.08, 0.08, math.radians(yaw_deg), "SteelDarkDE", uv_scale=0.6)
    # 5. Cable reels (timber drum flanges) at dry quay yard spots
    for rx, rz, rad in ((8051.0, -7324.0, 0.72), (8049.0, -7327.0, 0.66)):
        gy_r = sc.ground_y(rx, rz)
        ang_r = math.radians(28.0 if rad > 0.7 else 34.0)
        for off in (-0.32, 0.32):
            px = rx + math.cos(ang_r) * off
            pz = rz + math.sin(ang_r) * off
            # flange as vertical disc (cylinder along horizontal axis via rotated thin box + hub)
            wrot_box(sc, px, gy_r + rad * 0.72, pz, 0.10, rad * 2.0, rad * 2.0, ang_r, "TimberDockDE", uv_scale=0.6)
        wrot_box(sc, rx, gy_r + rad * 0.72, rz, 0.84, rad * 1.05, rad * 1.05, ang_r, "SteelDarkDE", uv_scale=0.6)
    # 6. Cast-iron mooring cleats / double-horn bitts along the quay edge
    for ci, (bx, bz) in enumerate(((8052.0, -7292.0), (8078.0, -7302.0), (8110.0, -7316.0), (8138.0, -7328.0), (8030.0, -7304.0), (8158.0, -7332.0))):
        if sc.is_asphalt(bx, bz) or sc.fsb.has_asphalt(bx, bz):
            continue
        by = max(sc.ground_y(bx, bz), WATER_Y + 1.05)
        yaw_c = ci * 19.0
        # Base plate, bollard post & twin horizontal horns
        wrot_box(sc, bx, by + 0.045, bz, 0.52, 0.42, 0.09, math.radians(yaw_c), "SteelDarkDE", uv_scale=0.8)
        wrot_box(sc, bx, by + 0.24, bz, 0.25, 0.25, 0.50, math.radians(yaw_c), "SteelDarkDE", uv_scale=0.8)
        wrot_box(sc, bx, by + 0.44, bz, 0.88, 0.14, 0.14, math.radians(yaw_c), "SteelDarkDE", uv_scale=0.8)
        for sgn in (-1.0, 1.0):
            px = bx + math.cos(math.radians(yaw_c)) * sgn * 0.40
            pz = bz + math.sin(math.radians(yaw_c)) * sgn * 0.40
            wrot_box(sc, px, by + 0.37, pz, 0.15, 0.15, 0.20, math.radians(yaw_c), "SteelDarkDE", uv_scale=0.8)


def add_allotment_garden(sc: MapScene) -> None:
    """West-bank Schrebergarten allotment peninsula: timber-edged raised beds with crops,
    timber garden sheds, post-rail fence enclosure and winding gravel path."""
    # 1. Raised beds: timber kerb box + dark soil top + crop foliage cards
    beds = [
        (7876.0, -7308.0, 25.0, 2.9, 1.55),
        (7894.0, -7318.0, -15.0, 2.8, 1.5),
        (7906.0, -7327.0, 40.0, 2.8, 1.55),
        (7888.0, -7342.0, 75.0, 2.9, 1.5),
        (7904.0, -7338.0, 5.0, 2.7, 1.45),
    ]
    rng = random.Random(737)
    for bi, (bx, bz, yaw_deg, L, W) in enumerate(beds):
        if sc.is_asphalt(bx, bz) or sc.fsb.has_asphalt(bx, bz):
            continue
        yaw = math.radians(yaw_deg)
        c, s = math.cos(yaw), math.sin(yaw)
        gy = sc.ground_y(bx, bz)
        # sample corners for varying ground
        gys = [gy]
        for su in (-L * 0.5, L * 0.5):
            for sv in (-W * 0.5, W * 0.5):
                px = bx + su * c - sv * s
                pz = bz + su * s + sv * c
                if not (sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz)):
                    gys.append(sc.ground_y(px, pz))
        gy_min = min(gys)
        top_y = max(gys) + 0.24
        y0 = gy_min - 0.45
        h = top_y - y0
        # 4 timber kerb boards
        for sv in (-W * 0.5, W * 0.5):
            px = bx - sv * s
            pz = bz + sv * c
            wrot_box(sc, px, 0.5 * (y0 + top_y), pz, L + 0.16, 0.13, h, yaw, "TimberFenceDE", uv_scale=0.6, skip_bottom=True)
        for su in (-L * 0.5, L * 0.5):
            px = bx + su * c
            pz = bz + su * s
            wrot_box(sc, px, 0.5 * (y0 + top_y), pz, 0.13, W + 0.16, h, yaw, "TimberFenceDE", uv_scale=0.6, skip_bottom=True)
        # Dark soil bed top
        wrot_box(sc, bx, top_y - 0.05, bz, L - 0.12, W - 0.12, 0.10, yaw, "GardenSoilDE", uv_scale=0.6)
        # Crop foliage cards (3 rows along bed)
        for ri in range(3):
            su = -L * 0.32 + ri * L * 0.32
            for k in range(2):
                px = bx + su * c + rng.uniform(-0.12, 0.12)
                pz = bz + su * s + rng.uniform(-0.12, 0.12)
                a1 = yaw + k * 1.25 + rng.uniform(-0.25, 0.25)
                hx, hz = math.cos(a1), math.sin(a1)
                ch = top_y + 0.42
                cl = sc.to_local(px, ch, pz)
                mat = "BotanicalLeafMaskDE" if (ri + k + bi) % 2 == 0 else "BotanicalLeafDarkDE"
                sc.add_foliage_card(cl, (hx, 0.0, hz), (0.08 * hx, 0.996, 0.08 * hz), 0.46, 0.40, mat_name=mat)
    # 2. Timber garden sheds
    sheds = [
        (7872.0, -7312.0, 18.0, 1.65, 1.35, 1.95),
        (7888.0, -7322.0, -12.0, 1.7, 1.3, 2.0),
        (7902.0, -7332.0, 32.0, 1.6, 1.35, 1.9),
        (7882.0, -7348.0, 8.0, 1.75, 1.35, 2.0),
        (7912.0, -7344.0, -22.0, 1.6, 1.3, 1.92),
    ]
    for sx, sz, yaw_deg, L, W, H in sheds:
        if sc.is_asphalt(sx, sz) or sc.fsb.has_asphalt(sx, sz):
            continue
        yaw = math.radians(yaw_deg)
        gy = sc.ground_y(sx, sz)
        y0 = gy - 0.45
        y1 = gy + H
        # Timber board walls (main hut)
        wrot_box(sc, sx, 0.5 * (y0 + y1), sz, L, W, y1 - y0, yaw, "TimberDockDE", uv_scale=0.5, skip_bottom=True)
        # Corner trim posts
        c, s = math.cos(yaw), math.sin(yaw)
        for su in (-L * 0.5, L * 0.5):
            for sv in (-W * 0.5, W * 0.5):
                px = sx + su * c - sv * s
                pz = sz + su * s + sv * c
                wrot_box(sc, px, 0.5 * (y0 + y1), pz, 0.09, 0.09, y1 - y0, yaw, "TimberFenceDE", uv_scale=0.6, skip_bottom=True)
        # Door (front, along +v side)
        dx = sx - (W * 0.5 + 0.03) * s
        dz = sz + (W * 0.5 + 0.03) * c
        wrot_box(sc, dx, gy + 0.93, dz, 0.78, 0.06, 1.78, yaw, "TimberFenceDE", uv_scale=0.6)
        wrot_box(sc, dx - 0.07 * s, gy + 0.93, dz + 0.07 * c, 0.06, 0.08, 0.08, yaw, "SteelDarkDE")
        # Mono-pitch metal roof (thin slab sloped via two step boxes)
        wrot_box(sc, sx, y1 + 0.10, sz, L + 0.36, W + 0.42, 0.10, yaw, "roof_metal_dark_de", uv_scale=0.5)
        wrot_box(sc, sx + 0.12 * c, y1 + 0.26, sz + 0.12 * s, L + 0.24, W + 0.18, 0.09, yaw, "roof_metal_dark_de", uv_scale=0.5)
        wrot_box(sc, sx - 0.12 * c, y1 + 0.03, sz - 0.12 * s, L + 0.40, 0.08, 0.16, yaw, "SteelDarkDE", uv_scale=0.6)
    # 3. Post-and-rail timber fence enclosure around allotment
    fence_pts = [(7866.0, -7300.0), (7878.0, -7297.0), (7892.0, -7296.0), (7904.0, -7298.0), (7914.0, -7302.0),
                 (7919.0, -7314.0), (7920.0, -7326.0), (7914.0, -7338.0), (7902.0, -7348.0), (7888.0, -7352.0),
                 (7874.0, -7346.0), (7862.0, -7330.0), (7868.0, -7314.0), (7866.0, -7300.0)]
    for i in range(len(fence_pts) - 1):
        x0, z0 = fence_pts[i]; x1, z1 = fence_pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        sl = math.hypot(dx, dz)
        if sl < 0.5:
            continue
        nseg = max(1, int(round(sl / 2.6)))
        # rails
        for frac in (0.36, 0.74):
            a_gy = sc.ground_y(x0, z0); b_gy = sc.ground_y(x1, z1)
            if sc.is_asphalt(x0, z0) or sc.is_asphalt(x1, z1) or sc.fsb.has_asphalt(x0, z0) or sc.fsb.has_asphalt(x1, z1):
                continue
            wbar4(sc, (x0, a_gy + 0.56 + frac * 0.42, z0), (x1, b_gy + 0.56 + frac * 0.42, z1), 0.055, "TimberFenceDE", uv_scale=0.6)
        for k in range(nseg + (1 if i == len(fence_pts) - 2 else 0)):
            t = k / float(nseg)
            px = x0 + dx * t; pz = z0 + dz * t
            if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz):
                continue
            gy = sc.ground_y(px, pz)
            wrot_box(sc, px, 0.5 * (gy - 0.45 + gy + 1.16), pz, 0.10, 0.10, 1.61, math.radians(10.0 + (i * 17 + k * 31) % 40 - 20.0), "TimberFenceDE", uv_scale=0.6, skip_bottom=True)
    # 4. Winding gravel allotment path ribbon (grounded with buried skirt)
    path_pts = [(7870.0, -7306.0), (7880.0, -7309.0), (7890.0, -7313.0), (7900.0, -7317.0), (7908.0, -7322.0),
                (7908.0, -7330.0), (7898.0, -7336.0), (7888.0, -7340.0), (7878.0, -7344.0)]
    pw = 0.92
    for i in range(len(path_pts) - 1):
        x0, z0 = path_pts[i]; x1, z1 = path_pts[i + 1]
        dx, dz = x1 - x0, z1 - z0
        sl = math.hypot(dx, dz)
        if sl < 0.3:
            continue
        nx, nz = -dz / sl, dx / sl
        segs = max(1, int(math.ceil(sl / 1.8)))
        for k in range(segs):
            t0 = k / float(segs); t1 = (k + 1) / float(segs)
            ax = x0 + dx * t0; az = z0 + dz * t0
            bx = x0 + dx * t1; bz = z0 + dz * t1
            # skip segments touching asphalt
            if any(sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz)
                   for px, pz in ((ax, az), (bx, bz), (ax + nx * pw, az + nz * pw), (ax - nx * pw, az - nz * pw), (bx + nx * pw, bz + nz * pw), (bx - nx * pw, bz - nz * pw))):
                continue
            ay = max(sc.ground_y(ax, az), 134.82) + 0.055
            by = max(sc.ground_y(bx, bz), 134.82) + 0.055
            l_a = (ax + nx * pw, ay, az + nz * pw); r_a = (ax - nx * pw, ay, az - nz * pw)
            l_b = (bx + nx * pw, by, bz + nz * pw); r_b = (bx - nx * pw, by, bz - nz * pw)
            wquad_up(sc, l_a, l_b, r_b, r_a, "QuayApronDE", uv_scale=0.8)
            # side skirts buried
            ay0 = ay - 0.34; by0 = by - 0.34
            wquad_out(sc, (l_a[0], ay0, l_a[2]), (l_b[0], by0, l_b[2]), l_b, l_a, nx, nz, "QuayStoneDE", uv_scale=0.7)
            wquad_out(sc, (r_a[0], ay0, r_a[2]), (r_b[0], by0, r_b[2]), r_b, r_a, -nx, -nz, "QuayStoneDE", uv_scale=0.7)
    # 5. Cycle 5: timber garden entrance gateway (pitched mini-roof arch) shifted 1.5m along path, aligned to path
    gx0, gz0 = 7871.44, -7306.43
    gy_e0 = sc.ground_y(gx0, gz0)
    yaw_g = math.atan2(-3.0, 10.0)  # true path direction (7870,-7306)->(7880,-7309)
    # Two stout timber gateposts with stone footings (perpendicular to path)
    for sgn in (-0.92, 0.92):
        lg = math.hypot(10.0, 3.0)
        nx_p, nz_p = 3.0 / lg, 10.0 / lg
        px = gx0 + nx_p * sgn * 1.02; pz = gz0 + nz_p * sgn * 1.02
        gy_p = sc.ground_y(px, pz)
        if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz):
            continue
        wrot_box(sc, px, gy_p + 0.09, pz, 0.34, 0.34, 0.42, yaw_g, "DockConcreteDE", skip_bottom=True)
        wrot_box(sc, px, 0.5 * (gy_p - 0.35 + gy_p + 2.36), pz, 0.19, 0.19, 2.71, yaw_g, "TimberFenceDE", skip_bottom=True)
        wrot_box(sc, px, gy_p + 2.30, pz, 0.36, 0.36, 0.13, yaw_g, "TimberPileDE")
    # Pitched cross-beam & shingle mini-roof spanning gate (perpendicular to path direction)
    yaw_gp = yaw_g + math.pi * 0.5
    wrot_box(sc, gx0, gy_e0 + 2.50, gz0, 2.42, 0.16, 0.16, yaw_gp, "TimberFenceDE")
    wrot_box(sc, gx0, gy_e0 + 2.66, gz0, 2.68, 1.05, 0.12, yaw_gp, "roof_metal_dark_de", uv_scale=0.6)
    wrot_box(sc, gx0 + 0.0, gy_e0 + 2.86, gz0, 2.40, 0.72, 0.10, yaw_gp, "roof_metal_dark_de", uv_scale=0.6)
    wrot_box(sc, gx0, gy_e0 + 2.98, gz0, 2.52, 0.10, 0.10, yaw_gp, "SteelDarkDE")
    # Carved name plank over gate
    wrot_box(sc, gx0, gy_e0 + 2.22, gz0, 1.52, 0.08, 0.30, yaw_gp, "TimberPileDE", uv_scale=0.7)
    # Water butt (green plastic barrel) beside shed at (7889.2,-7323.6)
    wb_x, wb_z = 7889.6, -7323.4
    if not (sc.is_asphalt(wb_x, wb_z) or sc.fsb.has_asphalt(wb_x, wb_z)):
        gy_w = sc.ground_y(wb_x, wb_z)
        wcyl(sc, wb_x, wb_z, gy_w - 0.15, gy_w + 1.08, 0.34, "WaterButtDE", segs=10, cap_top=True)
        wcyl(sc, wb_x, wb_z, gy_w - 0.22, gy_w + 0.06, 0.40, "DockConcreteDE", segs=10, cap_top=True)
    # Timber tool rack / potting bench near shed at (7903.6,-7333.6)
    tx_r, tz_r = 7903.2, -7334.2
    if not (sc.is_asphalt(tx_r, tz_r) or sc.fsb.has_asphalt(tx_r, tz_r)):
        gy_r = sc.ground_y(tx_r, tz_r)
        wrot_box(sc, tx_r, gy_r + 0.78, tz_r, 1.7, 0.58, 0.09, yaw_g + 0.5, "TimberDockDE", uv_scale=0.6)
        for sgn in (-0.72, 0.72):
            wrot_box(sc, tx_r + math.cos(yaw_g + 0.5) * sgn, gy_r + 0.42, tz_r + math.sin(yaw_g + 0.5) * sgn, 0.10, 0.52, 0.84, yaw_g + 0.5, "TimberFenceDE", skip_bottom=True)
        # Back rail holding rake & spade handles
        wrot_box(sc, tx_r - 0.0, gy_r + 1.28, tz_r + 0.20, 1.65, 0.08, 0.08, yaw_g + 0.5, "TimberFenceDE")
        wrot_bar(sc, (tx_r + 0.45, gy_r + 0.82, tz_r - 0.05), (tx_r + 0.58, gy_r + 1.92, tz_r + 0.10), 0.045, "TimberFenceDE")
        wrot_bar(sc, (tx_r - 0.38, gy_r + 0.82, tz_r - 0.02), (tx_r - 0.30, gy_r + 1.82, tz_r + 0.12), 0.045, "SteelDarkDE")


# ==============================================================================
# Cycle 3 FSB building shells for native gaps (F#04, F#28, F#35, F#36)
# ==============================================================================

def _add_fsb_shell(sc: MapScene, fsb_rec: dict, wall_mat: str, roof_type: str, roof_mat: str, win_style: str, height_m: float, bbox: list[float], name: str, bays_cap: int = 4, bay_step: float = 4.8) -> object:
    poly = _clip_poly_rect(fsb_rec["poly"], bbox[0] + 0.25, bbox[1] - 0.25, bbox[2] + 0.25, bbox[3] - 0.25)
    if len(poly) < 3:
        return None
    b = {"polygon_world": poly, "height_m": height_m, "id": name}
    return _add_poly_building(sc, b, 900 + int(fsb_rec["idx"]), roof_type, roof_mat, wall_mat, win_style, with_shop=False, bays_cap=bays_cap, bay_step=bay_step)


# ==============================================================================
# SE Hero: Harbor Warehouses Articulation (xfQ6 6493m2 & xfQd 575m2)
# ==============================================================================

def _pt_in_poly(x: float, z: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]; x1, z1 = poly[(i + 1) % n]
        if ((z0 > z) != (z1 > z)) and (x < (x1 - x0) * (z - z0) / (z1 - z0 + 1e-12) + x0):
            inside = not inside
    return inside


def _add_rooftop_hvac(sc: MapScene, cx: float, cz: float, base_y: float, yaw: float, length: float = 3.6, width: float = 2.2, height: float = 1.55) -> None:
    """Industrial rooftop air-handling unit with dark frame, louver slats & twin circular fan cowls."""
    # Base rail & main plenum box (sunk 0.18m into roof slab -> zero gap)
    wrot_box(sc, cx, base_y - 0.08, cz, length + 0.25, width + 0.25, 0.20, yaw, "RooftopDarkDE")
    wrot_box(sc, cx, base_y + height * 0.5, cz, length, width, height, yaw, "HVACUnitDE")
    # Dark louver bands on sides
    c, s = math.cos(yaw), math.sin(yaw)
    wrot_box(sc, cx, base_y + height * 0.55, cz, length + 0.06, width + 0.06, 0.42, yaw, "RooftopDarkDE")
    wrot_box(sc, cx, base_y + height + 0.08, cz, length * 0.92, width * 0.92, 0.16, yaw, "SteelDarkDE")
    # Twin fan cowls on top
    for off in (-length * 0.24, length * 0.24):
        fx = cx + c * off; fz = cz + s * off
        wcyl(sc, fx, fz, base_y + height + 0.14, base_y + height + 0.42, min(width, length) * 0.28, "SteelDarkDE", segs=12, cap_top=True)


def add_se_harbor_warehouse_details(sc: MapScene, wh_handles: dict[str, object], groups_se: list[dict], bbox: list[float]) -> None:
    """Add brick pilasters, stringcourses, loading docks, non-emissive roller doors, canopies,
    rooftop HVAC, skylights, exhaust stacks & conduit runs to SE harbor warehouses."""
    # --- 1. Massive 6493m2 SE warehouse (xfQ6) ---
    bh = wh_handles.get("xfQ6")
    if bh is not None:
        wh_poly = _clip_poly_rect([(8285.97, -7242.4), (8308.41, -7225.93), (8314.26, -7233.87), (8377.08, -7187.77),
                                   (8354.41, -7157.05), (8319.67, -7182.54), (8307.28, -7165.73), (8256.76, -7202.8),
                                   (8277.55, -7230.98)], bbox[0] + 0.25, bbox[1] - 0.25, bbox[2] + 0.25, bbox[3] - 0.25)
        n_e = len(wh_poly)
        cx_c = sum(p[0] for p in wh_poly) / float(n_e)
        cz_c = sum(p[1] for p in wh_poly) / float(n_e)
        gy_wh = min(sc.ground_y(px, pz) for px, pz in wh_poly)
        # eave_y / roof height from BuildingHandle (verified eave_y=157.55, inner roof=157.71, parapet top=158.10)
        eave_y = float(bh.eave_y)
        roof_top = eave_y + 0.55
        roof_in = eave_y + 0.16
        # --- A. Brick pilasters & horizontal stone stringcourses on outer walls ---
        for ei in range(n_e):
            x0, z0 = wh_poly[ei]; x1, z1 = wh_poly[(ei + 1) % n_e]
            L = math.hypot(x1 - x0, z1 - z0)
            if L < 4.0:
                continue
            nx, nz = (z1 - z0) / L, -(x1 - x0) / L
            if (0.5 * (x0 + x1) - cx_c) * nx + (0.5 * (z0 + z1) - cz_c) * nz < 0.0:
                nx, nz = -nx, -nz
            yaw_e = math.atan2(z1 - z0, x1 - x0)
            # Brick pilasters every ~9.5m along outer wall projecting 0.22m
            n_pil = max(2, int(round(L / 9.5)) + 1)
            for k in range(n_pil):
                t = k / (n_pil - 1) if n_pil > 1 else 0.5
                px = x0 + (x1 - x0) * t + nx * 0.14
                pz = z0 + (z1 - z0) * t + nz * 0.14
                if _pt_in_poly(px, pz, wh_poly):
                    px -= nx * 0.28; pz -= nz * 0.28
                wrot_box(sc, px, 0.5 * (gy_wh + eave_y), pz, 0.72, 0.34, eave_y - gy_wh + 0.6, yaw_e, "brick_red_de")
            # Stone stringcourse bands at upper & mid elevations
            for y_band in (gy_wh + 5.15, eave_y - 0.55):
                bx = 0.5 * (x0 + x1) + nx * 0.09
                bz = 0.5 * (z0 + z1) + nz * 0.09
                wrot_box(sc, bx, y_band, bz, L - 0.3, 0.24, 0.32, yaw_e, "concrete_conc")
            # Parapet coping strip along roof edge
            bx = 0.5 * (x0 + x1) + nx * 0.02
            bz = 0.5 * (z0 + z1) + nz * 0.02
            wrot_box(sc, bx, roof_top + 0.05, bz, L, 0.66, 0.14, yaw_e, "ParapetCopingDarkDE")

        # --- B. Loading docks, sectional steel roller doors & canopies ---
        # Edge 0 (NW face, L=27.8, faces Kontorhaus/Hafenstrasse) & Edge 6 (SW face, L=62.7, faces Hafenstrasse)
        # Since wh_poly is clipped (9 vertices, edge 3 shortened), iterate every long edge and test dry ground.
        edge_len_order = sorted(range(n_e), key=lambda i: -math.hypot(wh_poly[(i + 1) % n_e][0] - wh_poly[i][0], wh_poly[(i + 1) % n_e][1] - wh_poly[i][1]))
        dock_coords = []
        # First pass: anchored docks on NW (edge 0) and SW (the 62.7m edge) as in Cycle 2
        for ei, tf in ((0, 0.28), (0, 0.70), (6, 0.22), (6, 0.42), (2, 0.18), (2, 0.46)):
            if ei >= n_e:
                continue
            x0, z0 = wh_poly[ei]; x1, z1 = wh_poly[(ei + 1) % n_e]
            L = math.hypot(x1 - x0, z1 - z0)
            if L < 9.0:
                continue
            nx, nz = (z1 - z0) / L, -(x1 - x0) / L
            if (0.5 * (x0 + x1) - cx_c) * nx + (0.5 * (z0 + z1) - cz_c) * nz < 0.0:
                nx, nz = -nx, -nz
            yaw_e = math.atan2(z1 - z0, x1 - x0)
            wx = x0 + (x1 - x0) * tf
            wz = z0 + (z1 - z0) * tf
            # Dry check at dock footprint + door approach
            dry_ok = True
            for dd in (0.6, 1.6, 2.6):
                for off_l in (-1.6, 0.0, 1.6):
                    qx = wx + nx * dd + math.cos(yaw_e) * off_l
                    qz = wz + nz * dd + math.sin(yaw_e) * off_l
                    if sc.is_asphalt(qx, qz) or sc.fsb.has_asphalt(qx, qz):
                        dry_ok = False
            if not dry_ok:
                continue
            depth = 2.4
            door_w = 4.2 if ei in (0, 6) else 3.8
            gy_d = max(WATER_Y + 1.0, sc.ground_y(wx + nx * 1.5, wz + nz * 1.5))
            dock_h = 0.95
            dock_top = gy_d + dock_h
            # Loading dock concrete platform (extends down to gy_d-0.9 -> grounded)
            dx_p = wx + nx * (depth * 0.5 + 0.08)
            dz_p = wz + nz * (depth * 0.5 + 0.08)
            wrot_box(sc, dx_p, 0.5 * (gy_d - 0.95 + dock_top), dz_p, door_w + 1.6, depth, dock_top - (gy_d - 0.95), yaw_e, "DockConcreteDE")
            # Steel edge guard
            wrot_box(sc, wx + nx * (depth * 0.92), dock_top - 0.06, wz + nz * (depth * 0.92), door_w + 1.65, 0.18, 0.16, yaw_e, "SteelDarkDE")
            # Rubber/yellow corner dock bumpers
            for off_l in (-door_w * 0.42, door_w * 0.42):
                bx = dx_p - nx * (depth * 0.5 - 0.1) + math.cos(yaw_e) * off_l
                bz = dz_p - nz * (depth * 0.5 - 0.1) + math.sin(yaw_e) * off_l
                wrot_box(sc, bx, dock_top + 0.16, bz, 0.28, 0.22, 0.32, yaw_e, "CraneYellowDE")
            # Recessed sectional steel roller door (GarageDoorSteelDE - non-emissive!) on warehouse wall
            door_y0 = dock_top - 0.15
            door_h = 3.85
            door_cx = wx + nx * 0.14
            door_cz = wz + nz * 0.14
            wrot_box(sc, door_cx, door_y0 + door_h * 0.5, door_cz, door_w, 0.26, door_h, yaw_e, "GarageDoorSteelDE")
            # Dark steel door surround / roll-box lintel & guide rails
            wrot_box(sc, door_cx + nx * 0.05, door_y0 + door_h + 0.22, door_cz + nz * 0.05, door_w + 0.85, 0.48, 0.56, yaw_e, "SteelDarkDE")
            for off_l in (-door_w * 0.5 - 0.16, door_w * 0.5 + 0.16):
                gx = door_cx + math.cos(yaw_e) * off_l + nx * 0.04
                gz = door_cz + math.sin(yaw_e) * off_l + nz * 0.04
                wrot_box(sc, gx, door_y0 + door_h * 0.5, gz, 0.22, 0.38, door_h + 0.2, yaw_e, "SteelDarkDE")
            # Cantilevered steel loading canopy above roller door
            can_x = wx + nx * 1.55
            can_z = wz + nz * 1.55
            wrot_box(sc, can_x, door_y0 + door_h + 0.72, can_z, door_w + 1.8, 2.9, 0.16, yaw_e, "DockCanopyDE")
            wrot_box(sc, can_x - nx * 1.25, door_y0 + door_h + 0.54, can_z - nz * 1.25, door_w + 1.8, 0.24, 0.26, yaw_e, "SteelDarkDE")
            for off_l in (-door_w * 0.44, door_w * 0.44):
                rx = wx + math.cos(yaw_e) * off_l
                rz = wz + math.sin(yaw_e) * off_l
                wrot_bar(sc, (rx + nx * 2.8, door_y0 + door_h + 0.72, rz + nz * 2.8),
                         (rx, door_y0 + door_h + 1.95, rz), 0.055, "SteelDarkDE")

        # --- B2. Weathered loading dock forecourt portico on far SE gable + roof pipe rack ---
        # --- C. Rooftop HVAC units, skylight monitors, exhaust stacks & conduit runs on xfQ6 ---
        # Spine along warehouse long axis: centroid + t*(0.806, 0.592)
        hvac_pts = [
            (8296.0, -7213.0, 0.65), (8305.0, -7206.0, 0.65), (8313.0, -7200.0, 0.65),
            (8323.0, -7194.0, 0.65), (8333.0, -7186.5, 0.65), (8342.5, -7179.5, 0.65),
        ]
        for hx, hz, yawh in hvac_pts:
            _add_rooftop_hvac(sc, hx, hz, roof_in, yawh, length=3.8, width=2.3, height=1.55)
        for hx, hz in ((8290.0, -7206.0), (8310.5, -7190.0)):
            _add_rooftop_hvac(sc, hx, hz, roof_in, 0.65, length=2.8, width=1.9, height=1.25)
        skylights = [
            (8294.0, -7202.0, 0.65, 7.2, 1.55, 0.48),
            (8309.0, -7191.0, 0.65, 8.4, 1.65, 0.52),
            (8325.0, -7179.0, 0.65, 7.6, 1.55, 0.48),
            (8339.0, -7170.0, 0.65, 5.8, 1.45, 0.46),
        ]
        for sx, sz, yaw_s, sl, sw, sh in skylights:
            _add_skylight_monitor(sc, sx, sz, roof_in, yaw_s, length=sl, width=sw)
        for fx, fz, fr, fh in ((8288.0, -7216.0, 0.55, 3.4), (8304.0, -7201.0, 0.62, 4.1), (8336.0, -7178.0, 0.50, 3.2)):
            wcyl(sc, fx, fz, roof_in - 0.15, roof_in + fh, fr, "brick_red_de", segs=12, cap_top=False)
            wcyl(sc, fx, fz, roof_in + fh, roof_in + fh + 0.28, fr + 0.10, "SteelDarkDE", segs=12, cap_top=True)
            wcyl(sc, fx, fz, roof_in + fh - 0.22, roof_in + fh - 0.12, fr + 0.14, "RooftopDarkDE", segs=12, cap_top=True)
        wrot_bar(sc, (8287.0, roof_in + 0.26, -7216.0), (8344.0, roof_in + 0.26, -7176.0), 0.14, "SteelDarkDE")
        for bx0, bz0, bx1, bz1 in ((8292.0, -7211.0, 8294.0, -7202.0), (8308.0, -7200.0, 8311.0, -7190.0), (8324.0, -7188.0, 8327.0, -7178.0)):
            wrot_bar(sc, (bx0, roof_in + 0.22, bz0), (bx1, roof_in + 0.22, bz1), 0.10, "SteelDarkDE")

        # --- Cycle 4: extra skylight rows, tilted photovoltaic solar arrays & roof access penthouse ---
        for sx, sz, yaw_s, sl, sw in (
            (8272.0, -7212.0, 0.634, 6.6, 1.48),
            (8288.0, -7236.0, 0.634, 5.8, 1.42),
        ):
            _add_skylight_monitor(sc, sx, sz, roof_in, yaw_s, length=sl, width=sw)
        # Solar banks: each bank = tilted dark-blue PV panels on galvanized A-frame supports
        for (px, pz) in ((8280.0, -7200.0), (8328.0, -7204.0), (8296.0, -7220.0), (8304.0, -7224.0),
                         (8312.0, -7216.0), (8320.0, -7212.0), (8328.0, -7216.0), (8336.0, -7208.0)):
            # frame rails
            wrot_box(sc, px, roof_in + 0.16, pz, 4.6, 0.14, 0.18, 0.634, "SolarFrameDE")
            wrot_box(sc, px, roof_in + 0.16, pz, 0.14, 2.2, 0.18, 0.634, "SolarFrameDE")
            # tilted PV panel deck (3 segmented panels stepping up toward SE)
            wrot_box(sc, px - 0.10, roof_in + 0.52, pz + 0.14, 4.4, 0.84, 0.09, 0.634, "SolarPanelDE")
            wrot_box(sc, px + 0.16, roof_in + 0.70, pz - 0.36, 4.4, 0.84, 0.09, 0.634, "SolarPanelDE")
            wrot_box(sc, px + 0.42, roof_in + 0.88, pz - 0.86, 4.4, 0.84, 0.09, 0.634, "SolarPanelDE")
            # Cycle 6: galvanized PV module-grid frames (3 cross mullions + longitudinal spine per tilted deck)
            for (dx_d, dz_d, y_d) in ((-0.10, 0.14, 0.52), (0.16, -0.36, 0.70), (0.42, -0.86, 0.88)):
                for su_m in (-1.47, 0.0, 1.47):
                    wrot_box(sc, px + dx_d + math.cos(0.634) * su_m, roof_in + y_d + 0.058, pz + dz_d + math.sin(0.634) * su_m,
                             0.065, 0.86, 0.036, 0.634, "SolarFrameDE", skip_bottom=True)
                wrot_box(sc, px + dx_d, roof_in + y_d + 0.059, pz + dz_d, 4.42, 0.055, 0.038, 0.634, "SolarFrameDE", skip_bottom=True)
            for sgn in (-1.6, 0.0, 1.6):
                wrot_box(sc, px + math.cos(0.634) * sgn - 0.0, roof_in + 0.46, pz + math.sin(0.634) * sgn, 0.10, 0.12, 0.72, 0.634, "SolarFrameDE")
        # Roof access penthouse & stair bulkhead near east end
        wrot_box(sc, 8332.0, roof_in + 1.25, -7180.0, 3.5, 2.9, 2.50, 0.634, "plaster_grey_de", uv_scale=0.7)
        wrot_box(sc, 8332.0, roof_in + 2.56, -7180.0, 3.8, 3.2, 0.16, 0.634, "ParapetCopingDarkDE")
        wrot_box(sc, 8330.5, roof_in + 1.05, -7178.8, 0.95, 0.12, 2.05, 0.634, "SteelDarkDE")
        # Rooftop catwalk between HVAC spine and skylight rows
        wrot_bar(sc, (8292.0, roof_in + 0.11, -7228.0), (8332.0, roof_in + 0.11, -7200.0), 0.9, "SkylightFrameDE")

    # --- 2. Secondary industrial hall xfQd (clipped polygon ~1016 m2, target eave 145.46) ---
    bh2 = wh_handles.get("xfQd")
    if bh2 is not None:
        qd_poly = _clip_poly_rect([(8198.15, -7205.17), (8233.47, -7148.65), (8218.96, -7139.63), (8183.64, -7196.15)],
                                  bbox[0] + 0.25, bbox[1] - 0.25, bbox[2] + 0.25, bbox[3] - 0.25)
        n_q = len(qd_poly)
        cx2 = sum(p[0] for p in qd_poly) / float(n_q)
        cz2 = sum(p[1] for p in qd_poly) / float(n_q)
        gy_q = min(sc.ground_y(px, pz) for px, pz in qd_poly)
        eave_q = float(bh2.eave_y)
        roof_in_q = eave_q + 0.16
        roof_top_q = eave_q + 0.55
        # Long edges of the clipped quadrilateral: find two longest opposite edges
        elens = [(math.hypot(qd_poly[(i + 1) % n_q][0] - qd_poly[i][0], qd_poly[(i + 1) % n_q][1] - qd_poly[i][1]), i) for i in range(n_q)]
        elens.sort(reverse=True)
        long_edges = [ei for (L_e, ei) in elens if L_e >= 22.0 and abs(qd_poly[ei][0] - qd_poly[(ei + 1) % n_q][0]) + abs(qd_poly[ei][1] - qd_poly[(ei + 1) % n_q][1]) > 0.0]
        # Pick edges facing outward along the hall long axis (dedupe opposite side)
        used_dirs = []
        sel_edges = []
        for ei in long_edges:
            x0, z0 = qd_poly[ei]; x1, z1 = qd_poly[(ei + 1) % n_q]
            L_e = math.hypot(x1 - x0, z1 - z0)
            nx, nz = (z1 - z0) / L_e, -(x1 - x0) / L_e
            if (0.5 * (x0 + x1) - cx2) * nx + (0.5 * (z0 + z1) - cz2) * nz < 0.0:
                nx, nz = -nx, -nz
            ax, az = (x1 - x0) / L_e, (z1 - z0) / L_e
            dup = False
            for (px_d, pz_d) in used_dirs:
                if abs(ax * px_d + az * pz_d) > 0.85 and (nx * px_d + nz * pz_d) < -0.5:
                    dup = True
            if dup:
                continue
            used_dirs.append((ax, az))
            sel_edges.append((ei, nx, nz, L_e))
        for ei, nx, nz, L_e in sel_edges:
            x0, z0 = qd_poly[ei]; x1, z1 = qd_poly[(ei + 1) % n_q]
            yaw_e = math.atan2(z1 - z0, x1 - x0)
            # Pilasters every 8.3m
            n_pil = max(2, int(round(L_e / 8.3)) + 1)
            for k in range(n_pil):
                t = k / float(n_pil - 1)
                px = x0 + (x1 - x0) * t + nx * 0.12
                pz = z0 + (z1 - z0) * t + nz * 0.12
                if _pt_in_poly(px, pz, qd_poly):
                    px -= nx * 0.24; pz -= nz * 0.24
                wrot_box(sc, px, 0.5 * (gy_q - 0.5 + eave_q), pz, 0.55, 0.28, eave_q - (gy_q - 0.5), yaw_e, "brick_red_de")
            # Coping strip
            wrot_box(sc, 0.5 * (x0 + x1) + nx * 0.02, roof_top_q + 0.04, 0.5 * (z0 + z1) + nz * 0.02, L_e, 0.60, 0.14, yaw_e, "ParapetCopingDarkDE")
            # 3 sectional steel roller doors + small canopies per long edge (skip any over asphalt)
            for tf in (0.22, 0.5, 0.78):
                wx = x0 + (x1 - x0) * tf
                wz = z0 + (z1 - z0) * tf
                dry_ok = True
                for dd in (0.5, 1.2, 2.0):
                    for off_l in (-1.9, 0.0, 1.9):
                        qx = wx + nx * dd + math.cos(yaw_e) * off_l
                        qz = wz + nz * dd + math.sin(yaw_e) * off_l
                        if sc.is_asphalt(qx, qz) or sc.fsb.has_asphalt(qx, qz):
                            dry_ok = False
                if not dry_ok:
                    continue
                gyd = sc.ground_y(wx + nx * 0.8, wz + nz * 0.8)
                wrot_box(sc, wx + nx * 0.15, gyd + 1.75, wz + nz * 0.15, 3.5, 0.24, 3.4, yaw_e, "GarageDoorSteelDE")
                wrot_box(sc, wx + nx * 0.18, gyd + 3.66, wz + nz * 0.18, 4.2, 0.42, 0.42, yaw_e, "SteelDarkDE")
                for off_l in (-1.92, 1.92):
                    gx = wx + nx * 0.15 + math.cos(yaw_e) * off_l
                    gz = wz + nz * 0.15 + math.sin(yaw_e) * off_l
                    wrot_box(sc, gx, gyd + 1.75, gz, 0.20, 0.34, 3.5, yaw_e, "SteelDarkDE")
                wrot_box(sc, wx + nx * 0.85, gyd + 3.92, wz + nz * 0.85, 4.4, 1.65, 0.12, yaw_e, "DockCanopyDE")
        # Rooftop HVAC + skylights + vents on xfQd (aligned to clipped hall long axis)
        # long unit vector approx from edge 0 (8183.64,-7196.14)->(8212.32,-7150.25)
        ux_q, uz_q = 0.5104, 0.8599
        for t_sk in (-12.0, 0.0, 12.0):
            sx = cx2 + ux_q * t_sk
            sz = cz2 + uz_q * t_sk
            yaw_q = math.atan2(uz_q, ux_q)
            _add_skylight_monitor(sc, sx, sz, roof_in_q, yaw_q, length=4.6, width=1.25)
        _add_rooftop_hvac(sc, cx2 + ux_q * 14.0, cz2 + uz_q * 14.0 + 1.2, roof_in_q, math.atan2(uz_q, ux_q), length=2.5, width=1.7, height=1.15)
        _add_rooftop_hvac(sc, cx2 - ux_q * 14.0, cz2 - uz_q * 14.0 - 1.2, roof_in_q, math.atan2(uz_q, ux_q), length=2.5, width=1.7, height=1.15)
        _add_roof_vent(sc, cx2 + 3.0, cz2 + 4.5, roof_in_q, radius=0.38, height=1.10)

    # --- 3. Bauteilboerse shed xfQ5 & small industrial sheds: skylight/roof vents ---
    for b in groups_se:
        bid = str(b.get("id") or "")
        if bid in ("Building_DEHE06180000xfQ5", "Building_DEHE06180000xfBN", "Building_DEHE06180000xfCC"):
            bh_s = wh_handles.get(bid)
            if bh_s is None:
                continue
            eave_b = float(bh_s.eave_y)
            roof_b = eave_b + 0.17
            bx0, bz0 = float(b["cx"]), float(b["cz"])
            wrot_box(sc, bx0, roof_b + 0.34, bz0, 1.5, 1.1, 0.70, 0.4, "HVACUnitDE")
            wrot_box(sc, bx0, roof_b + 0.74, bz0, 1.7, 1.3, 0.12, 0.4, "SkylightFrameDE")



# ==============================================================================
# Cycle 4 helpers: SE yard slab, park footpath, solar panels, bridge pier rustication
# ==============================================================================

# Open-lot valid 4m cells (x, z) inside SE harbor yard (off GM_ASPHALT, off building footprints, inside bbox)
SE_YARD_CELLS = [
    (8192, -7258), (8196, -7258), (8200, -7258), (8204, -7258), (8208, -7258), (8212, -7258),
    (8216, -7258), (8220, -7258), (8228, -7258), (8232, -7258), (8236, -7258), (8240, -7258),
    (8308, -7258), (8312, -7258), (8316, -7258), (8320, -7258), (8324, -7258), (8192, -7254),
    (8196, -7254), (8200, -7254), (8204, -7254), (8208, -7254), (8212, -7254), (8216, -7254),
    (8220, -7254), (8224, -7254), (8228, -7254), (8232, -7254), (8236, -7254), (8312, -7254),
    (8316, -7254), (8320, -7254), (8324, -7254), (8192, -7250), (8196, -7250), (8200, -7250),
    (8204, -7250), (8216, -7250), (8220, -7250), (8224, -7250), (8228, -7250), (8296, -7250),
    (8320, -7250), (8324, -7250), (8192, -7246), (8196, -7246), (8200, -7246), (8208, -7246),
    (8212, -7246), (8216, -7246), (8220, -7246), (8224, -7246), (8296, -7246), (8300, -7246),
    (8324, -7246), (8192, -7242), (8196, -7242), (8200, -7242), (8204, -7242), (8208, -7242),
    (8212, -7242), (8216, -7242), (8240, -7242), (8244, -7242), (8248, -7242), (8296, -7242),
    (8300, -7242), (8304, -7242), (8308, -7242), (8196, -7238), (8200, -7238), (8204, -7238),
    (8208, -7238), (8244, -7238), (8248, -7238), (8252, -7238), (8268, -7238), (8272, -7238),
    (8300, -7238), (8304, -7238), (8308, -7238), (8192, -7234), (8196, -7234), (8200, -7234),
    (8204, -7234), (8248, -7234), (8252, -7234), (8264, -7234), (8268, -7234), (8272, -7234),
    (8304, -7234), (8192, -7230), (8196, -7230), (8248, -7230), (8252, -7230), (8256, -7230),
    (8260, -7230), (8264, -7230), (8268, -7230), (8192, -7226), (8244, -7226), (8248, -7226),
    (8252, -7226), (8256, -7226), (8260, -7226), (8264, -7226), (8208, -7222), (8212, -7222),
    (8216, -7222), (8236, -7222), (8240, -7222), (8244, -7222), (8248, -7222), (8252, -7222),
    (8256, -7222), (8260, -7222), (8204, -7218), (8208, -7218), (8212, -7218), (8216, -7218),
    (8220, -7218), (8240, -7218), (8244, -7218), (8248, -7218), (8252, -7218), (8256, -7218),
    (8260, -7218), (8196, -7214), (8200, -7214), (8204, -7214), (8208, -7214), (8212, -7214),
    (8216, -7214), (8220, -7214), (8224, -7214), (8244, -7214), (8248, -7214), (8252, -7214),
    (8256, -7214), (8192, -7210), (8196, -7210), (8200, -7210), (8204, -7210), (8208, -7210),
    (8212, -7210), (8216, -7210), (8220, -7210), (8224, -7210), (8228, -7210), (8252, -7210),
    (8204, -7206), (8208, -7206), (8212, -7206), (8216, -7206), (8224, -7206), (8228, -7206),
    (8232, -7206), (8236, -7206), (8204, -7202), (8208, -7202), (8212, -7202), (8216, -7202),
    (8224, -7202), (8228, -7202), (8232, -7202), (8236, -7202), (8240, -7202), (8208, -7198),
    (8212, -7198), (8216, -7198), (8220, -7198), (8228, -7198), (8232, -7198), (8236, -7198),
    (8240, -7198), (8244, -7198), (8208, -7194), (8212, -7194), (8216, -7194), (8220, -7194),
    (8224, -7194), (8228, -7194), (8240, -7194), (8244, -7194), (8248, -7194), (8212, -7190),
    (8216, -7190), (8220, -7190), (8224, -7190), (8228, -7190), (8232, -7190), (8244, -7190),
    (8248, -7190), (8252, -7190), (8256, -7190), (8216, -7186), (8220, -7186), (8224, -7186),
    (8228, -7186), (8232, -7186), (8236, -7186), (8248, -7186), (8252, -7186), (8256, -7186),
    (8260, -7186), (8216, -7182), (8220, -7182), (8224, -7182), (8228, -7182), (8232, -7182),
    (8236, -7182), (8240, -7182), (8248, -7182), (8256, -7182), (8260, -7182), (8264, -7182),
    (8220, -7178), (8224, -7178), (8228, -7178), (8232, -7178), (8236, -7178), (8240, -7178),
    (8244, -7178), (8260, -7178), (8264, -7178), (8268, -7178), (8272, -7178), (8224, -7174),
    (8228, -7174), (8232, -7174), (8236, -7174), (8240, -7174), (8244, -7174), (8248, -7174),
    (8252, -7174), (8264, -7174), (8268, -7174), (8272, -7174), (8276, -7174), (8316, -7174),
    (8320, -7174), (8224, -7170), (8228, -7170), (8232, -7170), (8236, -7170), (8240, -7170),
    (8244, -7170), (8248, -7170), (8252, -7170), (8256, -7170), (8268, -7170), (8272, -7170),
    (8276, -7170), (8280, -7170), (8312, -7170), (8316, -7170), (8320, -7170), (8228, -7166),
    (8232, -7166), (8236, -7166), (8240, -7166), (8244, -7166), (8248, -7166), (8252, -7166),
    (8256, -7166), (8260, -7166), (8264, -7166), (8268, -7166), (8272, -7166), (8276, -7166),
    (8280, -7166), (8284, -7166), (8288, -7166), (8316, -7166), (8320, -7166), (8324, -7166),
    (8228, -7162), (8232, -7162), (8236, -7162), (8244, -7162), (8248, -7162), (8252, -7162),
    (8256, -7162), (8260, -7162), (8268, -7162), (8272, -7162), (8276, -7162), (8280, -7162),
    (8284, -7162), (8288, -7162), (8292, -7162), (8296, -7162), (8316, -7162), (8320, -7162),
    (8324, -7162), (8240, -7158), (8244, -7158), (8248, -7158), (8252, -7158), (8256, -7158),
    (8264, -7158), (8268, -7158), (8272, -7158), (8276, -7158), (8280, -7158), (8284, -7158),
    (8288, -7158), (8292, -7158), (8296, -7158), (8300, -7158), (8304, -7158), (8308, -7158),
    (8316, -7158), (8320, -7158), (8324, -7158), (8236, -7154), (8240, -7154), (8244, -7154),
    (8248, -7154), (8252, -7154), (8256, -7154), (8260, -7154), (8264, -7154), (8268, -7154),
    (8272, -7154), (8276, -7154), (8280, -7154), (8284, -7154), (8288, -7154), (8292, -7154),
    (8296, -7154), (8300, -7154), (8304, -7154), (8308, -7154), (8312, -7154), (8316, -7154),
    (8320, -7154), (8324, -7154),
]


def _cell_key(x: float, z: float) -> tuple[int, int]:
    return (int(8192 + 4 * math.floor((x - 8192) / 4.0)), int(-7258 + 4 * math.floor((z + 7258) / 4.0)))


def in_se_yard_slab(x: float, z: float) -> bool:
    return _cell_key(x, z) in _SE_YARD_CELL_SET


_SE_YARD_CELL_SET = set((int(c[0]), int(c[1])) for c in SE_YARD_CELLS)


def _slab_dev_ok(sc: MapScene, x0: float, x1: float, z0: float, z1: float, tol: float = 0.075) -> bool:
    g00 = sc.ground_y(x0, z0); g10 = sc.ground_y(x1, z0); g11 = sc.ground_y(x1, z1); g01 = sc.ground_y(x0, z1)
    if max(g00, g10, g11, g01) - min(g00, g10, g11, g01) > 0.45:
        return False
    for iu in (1, 2, 3):
        for iv in (1, 2, 3):
            fx = iu / 4.0; fz = iv / 4.0
            b = (g00 * (1 - fx) + g10 * fx) * (1 - fz) + (g01 * (1 - fx) + g11 * fx) * fz
            if abs(sc.ground_y(x0 + (x1 - x0) * fx, z0 + (z1 - z0) * fz) - b) > tol:
                return False
    return True


def _emit_slab_quad(sc: MapScene, x0: float, x1: float, z0: float, z1: float, mat: str, top_off: float = 0.055, deck_drop: float = 0.16, skirt_drop: float = 1.25) -> None:
    """Conforming concrete yard slab quad: deck sits top_off above local terrain at all 4 corners,
    with perimeter skirt dropped skirt_drop below lowest corner (buried -> zero levitation)."""
    g00 = sc.ground_y(x0, z0); g10 = sc.ground_y(x1, z0); g11 = sc.ground_y(x1, z1); g01 = sc.ground_y(x0, z1)
    # Flat-ish tilted deck at corners +0.055 (subdivide passed in if needed). Midpoints conform via extra fan for bigger quads
    y00 = g00 + top_off; y10 = g10 + top_off; y11 = g11 + top_off; y01 = g01 + top_off
    wquad_up(sc, (x0, y00, z0), (x1, y10, z0), (x1, y11, z1), (x0, y01, z1), mat, uv_scale=0.5)
    # Skirt quads along all 4 edges (soil-stained darker concrete) buried below min ground
    yb = min(g00, g10, g11, g01) - skirt_drop
    s_mat = "YardConcreteDarkDE"
    wquad_out(sc, (x0, yb, z0), (x1, yb, z0), (x1, y10, z0), (x0, y00, z0), 0.0, -1.0, s_mat, uv_scale=0.6)
    wquad_out(sc, (x1, yb, z0), (x1, yb, z1), (x1, y11, z1), (x1, y10, z0), 1.0, 0.0, s_mat, uv_scale=0.6)
    wquad_out(sc, (x1, yb, z1), (x0, yb, z1), (x0, y01, z1), (x1, y11, z1), 0.0, 1.0, s_mat, uv_scale=0.6)
    wquad_out(sc, (x0, yb, z1), (x0, yb, z0), (x0, y00, z0), (x0, y01, z1), -1.0, 0.0, s_mat, uv_scale=0.6)


_PBR_SLAB_MATS = ("roof_gravel_de", "roof_gravel_warm_de", "roof_bitumen_de")


def _emit_slab_quad_noskirt(sc: MapScene, x0: float, x1: float, z0: float, z1: float, mat: str, top_off: float = 0.055) -> None:
    g00 = sc.ground_y(x0, z0); g10 = sc.ground_y(x1, z0); g11 = sc.ground_y(x1, z1); g01 = sc.ground_y(x0, z1)
    if mat in _PBR_SLAB_MATS:
        # Cycle 6: world-meter tiled UVs across 4m cells -> seamless PBR concrete/bitumen micro-relief (0 new images)
        uv_m = 3.6
        pa = sc.to_local(x0, g01 + top_off, z1); pb = sc.to_local(x1, g11 + top_off, z1)
        pc = sc.to_local(x1, g10 + top_off, z0); pd = sc.to_local(x0, g00 + top_off, z0)
        sc.mesh.add_face(
            [sc.mesh.add_vert(*p) for p in (pa, pb, pc, pd)], mat,
            uvs=[(x0 / uv_m, z1 / uv_m), (x1 / uv_m, z1 / uv_m), (x1 / uv_m, z0 / uv_m), (x0 / uv_m, z0 / uv_m)],
            smooth=False,
        )
        return
    wquad_up(sc, (x0, g00 + top_off, z0), (x1, g10 + top_off, z0), (x1, g11 + top_off, z1), (x0, g01 + top_off, z1), mat, uv_scale=0.5)


def _emit_paving_ribbon(sc: MapScene, pts_xz: list[tuple[float, float]], width: float = 1.55, mat: str = "PathGravelDE", edge_mat: str = "PathEdgeStoneDE", off_h: float = 0.055, edge_w: float = 0.20, seg_len: float = 2.4, skirt: float = 0.55) -> int:
    """Grounded ribbon path with edge borders and buried skirts along polyline (strictly off asphalt)."""
    placed = 0
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        tx, tz = dx / L, dz / L
        nx, nz = -tz, tx
        n = max(1, int(math.ceil(L / seg_len)))
        for k in range(n):
            t0 = k / float(n); t1 = (k + 1) / float(n)
            ax = x0 + dx * t0; az = z0 + dz * t0
            bx = x0 + dx * t1; bz = z0 + dz * t1
            # all 6 boundary points must be dry & off asphalt
            ok = True
            for px, pz in ((ax, az), (bx, bz), (ax + nx * (width * 0.5 + edge_w), az + nz * (width * 0.5 + edge_w)),
                           (ax - nx * (width * 0.5 + edge_w), az - nz * (width * 0.5 + edge_w)),
                           (bx + nx * (width * 0.5 + edge_w), bz + nz * (width * 0.5 + edge_w)),
                           (bx - nx * (width * 0.5 + edge_w), bz - nz * (width * 0.5 + edge_w))):
                if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz) or sc.ground_y(px, pz) < 134.9:
                    ok = False
                    break
            if not ok:
                continue
            y_a = sc.ground_y(ax, az) + off_h; y_b = sc.ground_y(bx, bz) + off_h
            hw = width * 0.5
            # inner gravel ribbon
            la = (ax + nx * hw, y_a, az + nz * hw); ra = (ax - nx * hw, y_a, az - nz * hw)
            lb = (bx + nx * hw, y_b, bz + nz * hw); rb = (bx - nx * hw, y_b, bz - nz * hw)
            wquad_up(sc, la, lb, rb, ra, mat, uv_scale=0.7)
            # edge stone borders both sides (slightly raised)
            for sgn, e_src, e_dst in ((1.0, hw, hw + edge_w), (-1.0, -hw, -(hw + edge_w))):
                ea = (ax + nx * e_src * sgn, y_a + 0.018, az + nz * e_src * sgn)
                eb = (bx + nx * e_src * sgn, y_b + 0.018, bz + nz * e_src * sgn)
                fa = (ax + nx * e_dst * sgn, y_a + 0.018, az + nz * e_dst * sgn)
                fb = (bx + nx * e_dst * sgn, y_b + 0.018, bz + nz * e_dst * sgn)
                wquad_up(sc, ea, eb, fb, fa, edge_mat, uv_scale=0.8)
            # outer buried skirt + end cap skirt at ends of polyline
            ya_s = y_a - skirt; yb_s = y_b - skirt
            wquad_out(sc, (la[0], ya_s, la[2]), (lb[0], yb_s, lb[2]), lb, la, nx, nz, edge_mat, uv_scale=0.7)
            wquad_out(sc, (ra[0], ya_s, ra[2]), (rb[0], yb_s, rb[2]), rb, ra, -nx, -nz, edge_mat, uv_scale=0.7)
            if k == 0:
                wquad_out(sc, (ra[0], ya_s, ra[2]), (la[0], ya_s, la[2]), la, ra, -tx, -tz, edge_mat, uv_scale=0.7)
            if k == n - 1:
                wquad_out(sc, (lb[0], yb_s, lb[2]), (rb[0], yb_s, rb[2]), rb, lb, tx, tz, edge_mat, uv_scale=0.7)
            placed += 1
    return placed


def _emit_skirt_seg(sc: MapScene, kind: int, line: float, a: float, b: float, nx: float, nz: float) -> int:
    segs = max(1, int(math.ceil((b - a) / 6.0)))
    for k in range(segs):
        t0 = a + (b - a) * k / segs; t1 = a + (b - a) * (k + 1) / segs
        if kind == 0:
            x0, z0, x1, z1 = t0, line, t1, line
        else:
            x0, z0, x1, z1 = line, t0, line, t1
        y0 = sc.ground_y(x0, z0); y1 = sc.ground_y(x1, z1)
        yb = min(y0, y1) - 1.25
        wquad_out(sc, (x0, yb, z0), (x1, yb, z1), (x1, y1 + 0.05, z1), (x0, y0 + 0.05, z0), nx, nz, "YardConcreteDarkDE", uv_scale=0.7)
    return 1


def _emit_se_yard_skirt(sc: MapScene) -> int:
    """Merged perimeter skirt along SE_YARD_CELLS boundary (buried 1.25 m below lowest corner)."""
    from collections import defaultdict
    cells = _SE_YARD_CELL_SET
    edges = []
    for (x, z) in cells:
        if (x, z - 4) not in cells:
            edges.append((0, z, x, x + 4, 0.0, -1.0))
        if (x + 4, z) not in cells:
            edges.append((1, x + 4, z, z + 4, 1.0, 0.0))
        if (x, z + 4) not in cells:
            edges.append((0, z + 4, x + 4, x, 0.0, 1.0))
        if (x - 4, z) not in cells:
            edges.append((1, x, z + 4, z, -1.0, 0.0))
    lines = defaultdict(list)
    for (kind, line, a, b, nx, nz) in edges:
        lines[(kind, round(line, 1), nx, nz)].append([min(a, b), max(a, b)])
    count = 0
    for (kind, line, nx, nz), lst in lines.items():
        lst.sort()
        cur = None
        for lo, hi in lst:
            if cur is not None and abs(lo - cur[1]) < 1e-6:
                cur[1] = hi
            else:
                if cur is not None:
                    count += _emit_skirt_seg(sc, kind, line, cur[0], cur[1], nx, nz)
                cur = [lo, hi]
        if cur is not None:
            count += _emit_skirt_seg(sc, kind, line, cur[0], cur[1], nx, nz)
    return count


def _add_flood_mast(sc: MapScene, x: float, z: float, height: float = 9.0, yaw: float = 0.0) -> None:
    """Galvanized harbor yard high-mast floodlight pole with concrete plinth and LED flood head."""
    gy = sc.ground_y(x, z)
    # Concrete footing (buried)
    wrot_box(sc, x, gy + 0.22, z, 0.95, 0.95, 0.75, yaw, "DockConcreteDE", uv_scale=0.7)
    # Galvanized tapered mast
    wcyl(sc, x, z, gy + 0.30, gy + height, 0.14, "GalvSteelDE", segs=8, cap_top=True)
    wcyl(sc, x, z, gy + 0.30, gy + 1.15, 0.22, "SteelDarkDE", segs=8, cap_top=False)
    c, s = math.cos(yaw), math.sin(yaw)
    # Cross-arm & twin LED floodlight heads
    wrot_box(sc, x, gy + height - 0.18, z, 2.0, 0.16, 0.16, yaw, "SteelDarkDE")
    for sgn in (-1.0, 1.0):
        hx = x + c * sgn * 0.85; hz = z + s * sgn * 0.85
        wrot_box(sc, hx, gy + height - 0.05, hz, 0.72, 0.42, 0.32, yaw, "HVACUnitDE")
        wrot_box(sc, hx + s * 0.15, gy + height - 0.05, hz - c * 0.15, 0.56, 0.14, 0.24, yaw, "BargeGlassDE")


def _add_dumpster(sc: MapScene, cx: float, cz: float, yaw: float, L: float = 2.6, W: float = 1.5, mat: str = "ContainerBlueDE") -> None:
    gy = sc.ground_y(cx, cz)
    # Concrete pad (thin)
    wrot_box(sc, cx, gy + 0.04, cz, L + 0.9, W + 0.8, 0.22, yaw, "DockConcreteDE", uv_scale=0.8, skip_bottom=True)
    y0 = gy + 0.10
    # Sloped skip body (lower + upper tiers)
    wrot_box(sc, cx, y0 + 0.58, cz, L, W, 1.16, yaw, mat, uv_scale=0.5, skip_bottom=True)
    wrot_box(sc, cx, y0 + 1.22, cz, L + 0.14, W + 0.12, 0.16, yaw, "SteelDarkDE", uv_scale=0.6)
    # Ribbed side rails + lid hump
    wrot_box(sc, cx, y0 + 1.36, cz, L * 0.78, W * 0.72, 0.16, yaw, mat, uv_scale=0.5)
    c, s = math.cos(yaw), math.sin(yaw)
    for su in (-L * 0.30, L * 0.30):
        for sv in (-1.0, 1.0):
            px = cx + su * c - sv * (W * 0.5 + 0.03) * s
            pz = cz + su * s + sv * (W * 0.5 + 0.03) * c
            wrot_box(sc, px, y0 + 0.60, pz, 0.12, 0.07, 1.06, yaw, "SteelDarkDE")
    # Forklift pockets
    for su in (-L * 0.3, L * 0.3):
        wrot_box(sc, cx + su * c, y0 + 0.30, cz + su * s, 0.55, W + 0.10, 0.16, yaw, "SteelDarkDE")


def _add_timber_crate(sc: MapScene, cx: float, cz: float, yaw: float, L: float, W: float, H: float, mat: str = "TimberDockDE") -> None:
    gy = sc.ground_y(cx, cz)
    y0 = gy - 0.25; y1 = gy + H
    wrot_box(sc, cx, 0.5 * (y0 + y1), cz, L, W, y1 - y0, yaw, mat, uv_scale=0.6, skip_bottom=True)
    wrot_box(sc, cx, y1 + 0.035, cz, L + 0.08, W + 0.08, 0.09, yaw, "SteelDarkDE")
    # Edge battens
    c, s = math.cos(yaw), math.sin(yaw)
    for su in (-L * 0.5, L * 0.5):
        wrot_box(sc, cx + su * c, gy + H * 0.5, cz + su * s, 0.08, W + 0.06, H, yaw, "TimberFenceDE")
    for sv in (-W * 0.5, W * 0.5):
        wrot_box(sc, cx - sv * s, gy + H * 0.5, cz + sv * c, L + 0.06, 0.08, H, yaw, "TimberFenceDE")
    # top slat cross-brace
    wrot_box(sc, cx, y1 - 0.10, cz, L * 0.9, W + 0.08, 0.07, yaw, "TimberFenceDE")


def _add_pipe_rack(sc: MapScene, cx: float, cz: float, yaw: float, L: float = 5.0, W: float = 1.3) -> None:
    gy = sc.ground_y(cx, cz)
    c, s = math.cos(yaw), math.sin(yaw)
    # Steel A-frames
    for su in (-L * 0.42, 0.0, L * 0.42):
        px = cx + su * c; pz = cz + su * s
        for sv in (-W * 0.42, W * 0.42):
            wrot_box(sc, px - sv * s, gy + 0.62, pz + sv * c, 0.14, 0.14, 1.44, yaw, "SteelDarkDE", skip_bottom=True)
        wrot_box(sc, px, gy + 1.30, pz, 0.16, W + 0.35, 0.16, yaw, "SteelDarkDE")
        wrot_box(sc, px, gy + 0.42, pz, 0.12, W + 0.1, 0.12, yaw, "SteelDarkDE")
    # Stacked steel pipes / timber beams
    for k, (lv, off) in enumerate(((1.42, -0.32), (1.42, 0.0), (1.72, -0.16), (1.72, 0.16))):
        wrot_box(sc, cx, gy + lv, cz - off * s, L + 0.3, 0.26, 0.26, yaw, "SteelDarkDE" if k % 2 == 0 else "ContainerRustDE")


def add_se_yard_slab_and_props(sc: MapScene) -> None:
    """Weathered harbor logistics yard over all open SE lots: adaptive conforming concrete slab,
    merged buried perimeter skirt, faded bay markings, floodlight masts, containers, dumpsters,
    timber crates/pallets & pipe racks."""
    # 1. Adaptive slab quads: 4m cell -> single / 2-split / 4-split to follow terrain within ~0.10 m
    def _yard_patch_mat(cx: float, cz: float) -> str:
        # Irregular 8m x 8m weathered yard patches (deterministic hash, never checkerboard).
        # Cycle 6: ~56% carry embedded PBR concrete/bitumen normal+roughness maps (world-UV tiled, 0 new images).
        h = ((int((cx - 8192) // 8) + 11) * 73856093) ^ ((int((cz + 7258) // 8) + 17) * 19349663)
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        r = h % 100
        if r < 14:
            return "roof_bitumen_de"       # dark damp asphalt repair patch (PBR)
        if r < 50:
            return "roof_gravel_de"        # weathered concrete slab patch (PBR normal/rough)
        if r < 56:
            return "roof_gravel_warm_de"   # warm sandy aggregate patch (PBR)
        if r < 68:
            return "YardConcreteDarkDE"
        if r < 82:
            return "YardConcreteLightDE"
        return "YardConcreteDE"

    n_q = 0
    for (cx, cz) in SE_YARD_CELLS:
        cmat = _yard_patch_mat(cx, cz)
        if _slab_dev_ok(sc, cx, cx + 4.0, cz, cz + 4.0, 0.075):
            _emit_slab_quad_noskirt(sc, cx, cx + 4.0, cz, cz + 4.0, cmat)
            n_q += 1
        else:
            xm = cx + 2.0; zm = cz + 2.0
            if _slab_dev_ok(sc, cx, cx + 4.0, cz, zm, 0.095) and _slab_dev_ok(sc, cx, cx + 4.0, zm, cz + 4.0, 0.095):
                _emit_slab_quad_noskirt(sc, cx, cx + 4.0, cz, zm, cmat)
                _emit_slab_quad_noskirt(sc, cx, cx + 4.0, zm, cz + 4.0, cmat)
                n_q += 2
            else:
                for (a, b, c, d) in ((cx, xm, cz, zm), (xm, cx + 4.0, cz, zm), (cx, xm, zm, cz + 4.0), (xm, cx + 4.0, zm, cz + 4.0)):
                    _emit_slab_quad_noskirt(sc, a, b, c, d, cmat)
                n_q += 4
    n_sk = _emit_se_yard_skirt(sc)
    print(f"[KS-012] SE yard slab quads={n_q} skirt_segs={n_sk}", flush=True)

    # 2. Faded painted harbor bay markings & lane dashes (thin solid strips 0.03m above slab top)
    yaw_h = math.atan2(0.592, 0.806)
    perp = yaw_h + math.pi * 0.5

    def cell_ok(x: float, z: float) -> bool:
        return _cell_key(x, z) in _SE_YARD_CELL_SET

    def mark_rect(cx: float, cz: float, yaw: float, L: float, W: float, mat: str = "BayMarkingDE") -> bool:
        c, s = math.cos(yaw), math.sin(yaw)
        pts = [(cx + fx * L * 0.5 * c - fz * W * 0.5 * s, cz + fx * L * 0.5 * s + fz * W * 0.5 * c) for fx in (-1.0, 0.0, 1.0) for fz in (-1.0, 0.0, 1.0)]
        if not all(cell_ok(px, pz) for px, pz in pts):
            return False
        ys = [sc.ground_y(px, pz) + 0.072 for px, pz in pts]
        wquad_up(sc, (pts[0][0], ys[0], pts[0][1]), (pts[2][0], ys[2], pts[2][1]),
                 (pts[8][0], ys[8], pts[8][1]), (pts[6][0], ys[6], pts[6][1]), mat, uv_scale=1.0)
        return True

    n_mark = 0
    # Bay divider ticks (perpendicular to hall axis) in the main yard & west pocket
    for (mx, mz, mat) in (
        (8258.0, -7188.0, "BayMarkingDE"), (8236.0, -7200.0, "BayMarkingDE"), (8228.0, -7206.0, "BayMarkingDE"),
        (8254.0, -7194.0, "BayMarkingDE"), (8264.0, -7186.0, "BayMarkingDE"), (8272.0, -7180.0, "BayMarkingYellowDE"),
        (8280.0, -7174.0, "BayMarkingDE"), (8290.0, -7168.0, "BayMarkingDE"), (8300.0, -7162.0, "BayMarkingDE"),
        (8248.0, -7204.0, "BayMarkingDE"), (8240.0, -7210.0, "BayMarkingDE"), (8222.0, -7214.0, "BayMarkingDE"),
    ):
        for yw_t in (perp, yaw_h):
            if mark_rect(mx, mz, yw_t, 2.2, 0.16, mat):
                n_mark += 1
                break
    # Lane boundary dashes along the internal yard haul road (parallel to xfQ6 frontage)
    for k in range(0, 9):
        f = k / 8.0
        dx_ = 8246.0 + 56.0 * f
        dz_ = -7198.0 + 40.0 * f
        for off in (0.0,):
            if mark_rect(dx_, dz_, yaw_h, 2.2, 0.15, "BayMarkingDE"):
                n_mark += 1
    # Painted hatched keep-clear box near the xfQd loading forecourt (west pocket)
    for k in range(-2, 3):
        if mark_rect(8222.0 + k * 0.85, -7209.0 - k * 0.55, yaw_h + math.radians(45.0), 2.0, 0.15, "BayMarkingYellowDE"):
            n_mark += 1
    print(f"[KS-012] SE yard painted markings={n_mark}", flush=True)

    # 3. Working harbor yard clutter: stacked containers, dumpsters, crates/pallets, pipe racks, floodlight masts
    _add_corrugated_container(sc, 8224.0, -7208.0, yaw_h, 6.06, 2.44, 2.6, "ContainerTealDE", stack_levels=2, tier_dy=2.56, lite=True)
    _add_corrugated_container(sc, 8212.0, -7214.0, yaw_h, 6.06, 2.44, 2.6, "ContainerRustDE", stack_levels=1, lite=True)
    _add_corrugated_container(sc, 8252.0, -7220.0, yaw_h, 6.06, 2.44, 2.6, "ContainerBlueDE", stack_levels=2, tier_dy=2.56, lite=True)
    _add_corrugated_container(sc, 8248.0, -7238.0, yaw_h, 5.6, 2.40, 2.55, "ContainerTealDE", stack_levels=1, lite=True)
    # Dumpsters/skips
    for (dx_, dz_, mat) in ((8236.0, -7198.0, "ContainerBlueDE"), (8250.0, -7186.0, "ContainerTealDE"),
                            (8244.0, -7192.0, "ContainerRustDE"), (8258.0, -7182.0, "ContainerBlueDE"),
                            (8238.0, -7204.0, "ContainerTealDE"), (8228.0, -7200.0, "ContainerRustDE")):
        _add_dumpster(sc, dx_, dz_, yaw_h + (0.06 if (int(dx_ * 3) % 2 == 0) else -0.05), 2.6, 1.5, mat)
    # Timber crates, pallets & pipe racks
    for (kx, kz, yw_k, L, W, H, mat) in (
        (8262.0, -7184.0, yaw_h, 2.2, 1.6, 1.35, "TimberDockDE"),
        (8294.0, -7160.0, yaw_h, 2.2, 1.6, 1.25, "TimberDockDE"),
        (8318.0, -7156.0, yaw_h, 2.2, 1.6, 1.30, "TimberPileDE"),
        (8256.0, -7188.0, 0.0, 1.6, 1.2, 1.10, "TimberDockDE"),
        (8272.0, -7176.0, yaw_h, 1.4, 1.4, 0.95, "TimberPileDE"),
        (8288.0, -7164.0, yaw_h, 1.4, 1.4, 1.05, "TimberDockDE"),
        (8220.0, -7216.0, yaw_h, 1.4, 1.4, 0.92, "TimberPileDE"),
        (8216.0, -7196.0, yaw_h, 1.4, 1.4, 1.00, "TimberDockDE"),
        (8200.0, -7240.0, yaw_h, 2.2, 1.6, 1.25, "TimberDockDE"),
    ):
        _add_timber_crate(sc, kx, kz, yw_k, L, W, H, mat)
    _add_pipe_rack(sc, 8240.0, -7200.0, yaw_h, 5.0, 1.3)
    _add_pipe_rack(sc, 8204.0, -7252.0, yaw_h, 5.0, 1.3)
    # High-mast floodlights
    for (mx, mz, yw_m) in ((8246.0, -7236.0, 0.6), (8262.0, -7224.0, 0.7), (8298.0, -7158.0, 0.8)):
        _add_flood_mast(sc, mx, mz, height=9.2, yaw=yw_m)
    # Perimeter safety bollards around the main container cluster
    for bi, (bx, bz) in enumerate(((8220.0, -7203.0), (8228.0, -7204.0), (8238.0, -7213.0), (8256.0, -7226.0), (8246.0, -7228.0), (8244.0, -7188.0), (8266.0, -7178.0), (8310.0, -7157.0))):
        if cell_ok(bx, bz) and not (sc.is_asphalt(bx, bz) or sc.fsb.has_asphalt(bx, bz)):
            _safe_bollard(sc, (bx, bz), yaw=bi * 0.5)


# ==============================================================================
# Sub-block build orchestration
# ==============================================================================

def _dedupe_buildings(blds: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for b in blds:
        poly = [(round(float(p[0])), round(float(p[1]))) for p in b["polygon_world"]]
        key = tuple(sorted(poly))
        groups.setdefault(key, []).append(b)
    kept: list[dict] = []
    for key, arr in groups.items():
        arr.sort(key=lambda x: (bool(x.get("name") or x.get("shop_name")), float(x.get("height_m") or 0.0)), reverse=True)
        kept.append(arr[0])
    return kept


def _dedupe_poly(poly_world: list, tol: float = 0.45) -> list[tuple[float, float]]:
    pts = [(float(p[0]), float(p[1])) for p in poly_world]
    ded = []
    for p in pts:
        if not ded or math.hypot(p[0] - ded[-1][0], p[1] - ded[-1][1]) > tol:
            ded.append(p)
    if len(ded) > 2 and math.hypot(ded[0][0] - ded[-1][0], ded[0][1] - ded[-1][1]) < tol:
        ded.pop()
    return ded


def _rough_obb(poly: list[tuple[float, float]]) -> dict:
    n = len(poly)
    best = None
    for i in range(n):
        dx = poly[(i + 1) % n][0] - poly[i][0]
        dz = poly[(i + 1) % n][1] - poly[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [p[0] * ux + p[1] * uz for p in poly]
        pv = [p[0] * vx + p[1] * vz for p in poly]
        u0, u1 = min(pu), max(pu); v0, v1 = min(pv), max(pv)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best["area"]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx; cz = uc * uz + vc * vz
            if u1 - u0 >= v1 - v0:
                yaw = math.degrees(math.atan2(uz, ux))
                best = {"area": area, "cx": cx, "cz": cz, "length": u1 - u0, "width": v1 - v0, "yaw": yaw}
            else:
                yaw = math.degrees(math.atan2(vz, vx))
                best = {"area": area, "cx": cx, "cz": cz, "length": v1 - v0, "width": u1 - u0, "yaw": yaw}
    return best or {"area": 0.0, "cx": poly[0][0], "cz": poly[0][1], "length": 1.0, "width": 1.0, "yaw": 0.0}


def _obb_clear_of_asphalt(sc: MapScene, bo: dict) -> bool:
    rad = math.radians(bo["yaw"]); ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = bo["cx"] + su * bo["length"] * ca - sv * bo["width"] * sa
            wz = bo["cz"] + su * bo["length"] * sa + sv * bo["width"] * ca
            if sc.is_asphalt(wx, wz) or sc.fsb.has_asphalt(wx, wz):
                return False
    return True


def _register_poly_colliders(sc: MapScene, bh: object, poly: list[tuple[float, float]], base_y: float, height: float) -> None:
    """Register OBB collider when its sampled footprint is strictly off asphalt; for large concave
    footprints fall back to wings of edge-aligned boxes verified inside the footprint."""
    bo = _rough_obb(poly)
    if _obb_clear_of_asphalt(sc, bo):
        sc.register_collision_box(
            box_id=bh.name, kind="building", cx=bo["cx"], cz=bo["cz"],
            length=bo["length"], width=bo["width"], yaw_deg=bo["yaw"],
            base_y=base_y, height=height, footprint_xz=[list(p) for p in poly],
        )
        return
    n = len(poly)
    placed = 0
    # Interior grid of small verified collider boxes (well inside concave footprint, never over roads)
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    step = 6.0
    gx = min(xs) + step * 0.5
    while gx < max(xs):
        gz = min(zs) + step * 0.5
        while gz < max(zs):
            ok = True
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    px = gx + su * step; pz = gz + sv * step
                    if (not _pt_in_poly(px, pz, poly)) or _dist_to_poly_edge(px, pz, poly) < 0.85:
                        ok = False; break
                    if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz):
                        ok = False; break
                if not ok:
                    break
            if ok:
                sc.register_collision_box(
                    box_id=f"{bh.name}_c{placed}", kind="building", cx=gx, cz=gz,
                    length=step, width=step, yaw_deg=0.0,
                    base_y=base_y, height=height, footprint_xz=None,
                )
                placed += 1
            gz += step
        gx += step


def _add_poly_building(sc: MapScene, b: dict, idx: int, roof_type: str, roof_mat: str, wall_mat: str, win_style: str, with_shop: bool = False, bays_cap: int = 8, bay_step: float = 4.6, clip_bbox: list[float] | None = None) -> object:
    """Build a true multi-vertex polygon building (flat roofs use earcut UV decks + rooftop kit)."""
    poly_in = b["polygon_world"]
    if clip_bbox is not None:
        poly_in = _clip_poly_rect(poly_in, clip_bbox[0] + 0.25, clip_bbox[1] - 0.25, clip_bbox[2] + 0.25, clip_bbox[3] - 0.25)
    ded = _dedupe_poly(poly_in)
    if len(ded) < 3:
        return None
    area_eff = abs(_area2(ded)) * 0.5
    if area_eff < 8.0:
        return None
    h_total = float(b.get("height_m") or 10.0)
    roof_allow = 2.6 if roof_type in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(10, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))
    safe_nm = "".join(ch if ch.isalnum() else "_" for ch in (b.get("id") or f"b{idx}")[-18:])
    bh = None
    for _try in range(3):
        try:
            bh = sc.add_building(
                ded, floors=floors, floor_h=floor_h, roof=roof_type, roof_mat=roof_mat, wall_mat=wall_mat,
                plinth_h=0.65, mask=False, collider=False, name=f"bp_{idx:02d}_{safe_nm}",
            )
            break
        except Exception as exc:
            print(f"[KS-012] poly bld {idx} ({safe_nm}) inset retry: {exc}")
            # shrink slightly toward centroid to clear any tight corner
            cx = sum(p[0] for p in ded) / len(ded)
            cz = sum(p[1] for p in ded) / len(ded)
            s = 0.94 - 0.04 * _try
            ded = [(cx + (p[0] - cx) * s, cz + (p[1] - cz) * s) for p in ded]
    if bh is None:
        return None
    # Register road-safe colliders (OBB when clear, else wing boxes inside concave footprint)
    _register_poly_colliders(
        sc, bh, [(float(p[0]), float(p[1])) for p in bh.footprint],
        float(bh.ground_y_min),
        float(bh.plinth_h + bh.floors * bh.floor_h + bh.roof_h),
    )
    n_edges = bh.n_edges
    longest_i = max(range(n_edges), key=lambda i: bh.faces[str(i)]["L"])
    for i in range(n_edges):
        L = float(bh.faces[str(i)]["L"])
        if L < 3.0:
            continue
        bays = max(1, min(bays_cap, int(round(L / bay_step))))
        bh.add_window_grid(str(i), floors=floors, bays=bays, style=win_style, recess=0.10)
        if with_shop and i == longest_i and floors >= 2 and L >= 6.5:
            bh.add_shopfront(str(i), ground_h=min(floor_h + 0.35, 3.65), sign_text=None)
    bh.flush_faces()
    if roof_type == "flat":
        decorate_flat_roof(sc, bh, seed=idx, light=(area_eff < 140.0))
    return bh


# Cycle 3: force true full-polygon construction for major halls & big low blocks (bypasses OBB shrink)
FORCE_POLY_IDS = {"xfQ6", "xfQd", "xfQa", "xfQ8", "xfQ5", "xfsZ", "xfCC", "xfv4", "xfCJ", "xfvD", "xfwX"}
# Cycle 3: eave-height overrides (OSM storey tags underestimate native FSB eaves -> pale exposed shells)
HEIGHT_OVERRIDES = {
    "xfwX": 9.7, "xfuy": 9.7, "xfvQ": 9.8, "xfvD": 9.8, "xftC": 9.7, "i52i": 10.0, "jDXO": 9.8,
    "xfBN": 8.1, "xfPZ": 7.9, "xfQ0": 8.5, "xfPW": 8.2, "xfCC": 8.7, "xfCD": 8.5, "xfCE": 8.2,
    "xfmd": 9.7, "xftH": 9.7, "xftn": 9.7, "xfuY": 11.0, "xftA": 9.7, "xfQ9": 12.6, "xfQd": 8.4,
    "xfQx": 9.5, "xfQu": 9.8, "xhM0": 8.4, "xfQ8": 8.4, "xfQa": 8.2, "xfsZ": 22.0, "xfxr": 10.8,
    "Zl4Z": 9.7, "xfQi": 11.6, "xfPT": 12.6, "xfmd": 9.7,
}


def _add_bld(sc: MapScene, b: dict, bbox: list[float], idx: int, overrides: dict | None = None) -> tuple[object, str]:
    """Add a building; returns (handle, route) where route is 'poly' or 'rect' (or 'none')."""
    ov = overrides or {}
    bid_l = str(b.get("id") or "")
    for _k, _hv in HEIGHT_OVERRIDES.items():
        if bid_l.endswith(_k):
            b = dict(b)
            b["height_m"] = max(float(b.get("height_m") or 0.0), float(_hv))
            break
    rshp = (b.get("roof_shape") or "").lower()
    npts = len(_dedupe_poly(b["polygon_world"]))
    raw_corners, met = kbk.oriented_rect_from_poly(b["polygon_world"])
    ratio = met["area"] / max(1.0, float(b.get("area_m2") or 1.0))
    area = float(b.get("area_m2") or 0.0)
    force_poly = any(bid_l.endswith(t) for t in FORCE_POLY_IDS)
    if force_poly:
        _fp = _clip_poly_rect(b["polygon_world"], bbox[0] + 0.25, bbox[1] - 0.25, bbox[2] + 0.25, bbox[3] - 0.25)
        if len(_fp) < 3:
            force_poly = False
        else:
            for _i in range(len(_fp)):
                _a = _fp[_i]; _b = _fp[(_i + 1) % len(_fp)]
                for _q in (_a, (0.5 * (_a[0] + _b[0]), 0.5 * (_a[1] + _b[1])), _b):
                    if sc.is_asphalt(_q[0], _q[1]) or sc.fsb.has_asphalt(_q[0], _q[1]):
                        force_poly = False
                        break
                if not force_poly:
                    break
    if force_poly or (npts > 4 and ratio > 1.35 and area > 25.0):
        w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(b, idx)
        w_mat = ov.get("wall_mat") or w_mat
        r_type = ov.get("roof") or r_type
        r_mat = ov.get("roof_mat") or r_mat
        w_sty = ov.get("win_style") or w_sty
        if r_type != "flat" and npts != 4:
            r_type = "flat"
        if force_poly and r_type != "flat":
            r_type = "flat" if area > 250.0 else r_type
        # Compact bay cap on very large multi-gon footprints to keep GLBs <= 3.45 MiB while adding rich hero detail
        bays_cap = 2 if area > 2000.0 else (3 if area > 800.0 else (4 if area > 400.0 else 8))
        bay_step = 7.2 if area > 2000.0 else (6.0 if area > 800.0 else (5.8 if area > 400.0 else 4.6))
        bh = _add_poly_building(sc, b, idx, r_type, r_mat, w_mat, w_sty, with_shop=bool(ov.get("with_shopfront")),
                                bays_cap=bays_cap, bay_step=bay_step, clip_bbox=bbox)
        if bh is not None:
            return bh, "poly"

    roof_ov = ov.get("roof")
    if roof_ov is None:
        if "saltbox" in rshp or "gambrel" in rshp or "gable" in rshp or "hip" in rshp:
            if "hip" in rshp or "pyramidal" in rshp:
                roof_ov = "hip"
            elif b["height_m"] < 24.5:
                roof_ov = "gable"
    kw = {}
    if roof_ov:
        kw["roof"] = roof_ov
    if ov.get("wall_mat"):
        kw["wall_mat"] = ov["wall_mat"]
    if ov.get("roof_mat"):
        kw["roof_mat"] = ov["roof_mat"]
    if ov.get("win_style"):
        kw["win_style"] = ov["win_style"]
    if ov.get("with_shopfront") is not None:
        kw["with_shopfront"] = ov["with_shopfront"]
    if ov.get("with_balconies") is not None:
        kw["with_balconies"] = ov["with_balconies"]
    try:
        bh = kbk.add_lod2_building(sc, b, bbox, idx=idx, **kw)
    except Exception as exc:
        print(f"[KS-012] wbld {idx} failed with overrides ({exc}), retrying default...")
        bh = kbk.add_lod2_building(sc, b, bbox, idx=idx)
    if bh is not None and str(getattr(bh, "roof", "flat")) == "flat":
        decorate_flat_roof(sc, bh, seed=idx, light=(area < 140.0))
    return bh, ("rect" if bh is not None else "none")


def _point_safe(sc: MapScene, wx: float, wz: float, clear_r: float = 2.0, min_gy: float = 134.8) -> bool:
    if sc.is_asphalt(wx, wz) or sc.ground_y(wx, wz) < min_gy:
        return False
    ri = int(clear_r)
    for dx in range(-ri, ri + 1):
        for dz in range(-ri, ri + 1):
            if dx * dx + dz * dz <= clear_r * clear_r:
                if sc.is_asphalt(wx + dx, wz + dz) or sc.fsb.has_asphalt(wx + dx, wz + dz):
                    return False
    return True


class TreePlacer:
    """Deterministic native tree placement with global >= 6.9m separation & building avoidance."""
    def __init__(self, sc: MapScene, bld_polys: list[list[tuple[float, float]]], key: str):
        self.sc = sc
        self.key = key
        self.bld_polys = bld_polys
        self.placed: list[tuple[float, float]] = []
        self.count = 0

    def _near_building(self, x: float, z: float, margin: float = 1.7) -> bool:
        for bp in self.bld_polys:
            xs = [p[0] for p in bp]; zs = [p[1] for p in bp]
            if x < min(xs) - margin or x > max(xs) + margin or z < min(zs) - margin or z > max(zs) + margin:
                continue
            if _pt_in_poly(x, z, bp):
                return True
            n = len(bp)
            for i in range(n):
                ax, az = bp[i]; bx, bz = bp[(i + 1) % n]
                dx, dz = bx - ax, bz - az
                l2 = dx * dx + dz * dz
                if l2 < 1e-6:
                    continue
                t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / l2))
                if math.hypot(x - (ax + t * dx), z - (az + t * dz)) < margin:
                    return True
        return False

    def add(self, x: float, z: float, species: str = "linden", scale: float = 1.0, yaw_deg: float | None = None, min_sep: float = 6.9) -> bool:
        if x < 7854.0 or x > 8346.0 or z < -7476.0 or z > -7154.0:
            return False
        if math.hypot(x - NBR_TREE_XZ[0], z - NBR_TREE_XZ[1]) < 8.0:
            return False
        if math.hypot(x - 8092.0, z + 7314.0) < 6.5:
            return False
        if 8308.0 <= x <= 8328.0 and -7318.0 <= z <= -7282.0:
            return False  # Yacht Club pier & sheds
        if 8265.0 <= x <= 8330.0 and -7265.0 <= z <= -7235.0:
            return False  # loading dock zone
        if not _point_safe(self.sc, x, z, clear_r=2.0, min_gy=135.2):
            return False
        if self.key == "se" and in_se_yard_slab(x, z):
            return False  # keep SE concrete logistics yard clear of trees/containers
        if self._near_building(x, z, 1.8):
            return False
        if any(math.hypot(x - px, z - pz) < min_sep for px, pz in self.placed):
            return False
        self.sc.add_tree((x, z), species=species, scale=scale, yaw_deg=yaw_deg if yaw_deg is not None else (self.count * 53.0) % 360.0)
        self.placed.append((x, z))
        self.count += 1
        return True

    def add_avenue(self, pts: list[tuple[float, float]], species: str = "linden", scale: float = 1.02, min_sep: float = 7.2) -> int:
        n0 = self.count
        for i, (x, z) in enumerate(pts):
            sp = species if (self.count % 4 != 3) else "oak"
            # Alternate linden & oak/ash (native oak/birch) with slight scale variation
            sca = scale * (0.96 + 0.07 * ((self.count * 7) % 5) / 4.0)
            self.add(x, z, species=sp, scale=sca, min_sep=min_sep)
        return self.count - n0

    def fill_area(self, x_min: float, x_max: float, z_min: float, z_max: float, target: int, seed: int = 1202, step: float = 7.5) -> int:
        if self.count >= target:
            return 0
        n0 = self.count
        cands = []
        rng = random.Random(seed)
        if self.key == "hero":
            # Avoid bridge deck & river water
            pass
        for x in range(int(x_min), int(x_max) + 1, int(step)):
            for z in range(int(z_min), int(z_max) + 1, int(step)):
                cands.append((float(x), float(z)))
        rng.shuffle(cands)
        for x, z in cands:
            if self.count >= target:
                break
            # Skip steep bridge area / low water
            if self.sc.ground_y(x, z) < 135.4:
                continue
            sp = ("linden", "linden", "oak", "linden", "birch")[self.count % 5]
            sca = 0.98 + 0.08 * ((self.count * 3) % 4) / 3.0
            self.add(x, z, species=sp, scale=sca, min_sep=7.0)
        return self.count - n0


def _hard_off_asphalt(sc: MapScene, x: float, z: float, rad: float = 0.95) -> bool:
    """Strict check: no GM_ASPHALT triangles (is_asphalt or hits_at mat 0) within radius rad."""
    for dx in (-rad, 0.0, rad):
        for dz in (-rad, 0.0, rad):
            px, pz = x + dx, z + dz
            if sc.is_asphalt(px, pz) or sc.fsb.has_asphalt(px, pz):
                return False
            hits = sc.fsb.hits_at(px, pz)
            if any(str(m) in ("0", "GM_ASPHALT") for m, _, _ in hits):
                return False
    return True


def add_clean_sidewalk(sc: MapScene, pts_xz: list[tuple[float, float]], width: float = 1.80, paver: str = "concrete_block_de", curb_w: float = 0.18, curb_h: float = 0.14) -> int:
    """Smooth grounded sidewalk ribbon + granite curb strictly off GM_ASPHALT.
    Splits pt list into clean contiguous runs (trimming any station over asphalt/junction),
    smooths curb elevation so curb_wavy == 0, and uses non-cobble paver so wheel_sink == 0.
    Returns number of segments placed.
    """
    # Resample polyline every ~4m
    if len(pts_xz) < 2:
        return 0
    dense = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]; x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 4.0)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            dense.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))

    # Compute outward normals at each resampled station
    stations = []
    for i, (wx, wz) in enumerate(dense):
        i0 = max(0, i - 1); i1 = min(len(dense) - 1, i + 1)
        tx = dense[i1][0] - dense[i0][0]; tz = dense[i1][1] - dense[i0][1]
        tl = math.hypot(tx, tz)
        if tl < 1e-4:
            continue
        nx, nz = -tz / tl, tx / tl
        # Check strip half-width + curb margin all off asphalt
        ok = True
        for d in (-width * 0.52, -width * 0.25, 0.0, width * 0.25, width * 0.52):
            if not _hard_off_asphalt(sc, wx + nx * d, wz + nz * d, rad=0.55):
                ok = False
                break
        gy = sc.ground_y(wx, wz)
        if gy < 134.95:
            ok = False
        stations.append((wx, wz, nx, nz, gy, ok))

    # Extract contiguous clean runs (min 2 stations)
    runs = []
    cur = []
    for st in stations:
        if st[5]:
            cur.append(st)
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)

    seg_count = 0
    for run in runs:
        n = len(run)
        # Smooth y_top profile along run (3-pass box filter) to keep curb smooth
        ys_raw = [st[4] for st in run]
        y_sm = list(ys_raw)
        for _ in range(3):
            y_next = list(y_sm)
            for i in range(1, n - 1):
                y_next[i] = 0.25 * y_sm[i - 1] + 0.5 * y_sm[i] + 0.25 * y_sm[i + 1]
            y_sm = y_next
        # Ensure y_sm >= gy + 0.06 (never buried below terrain)
        y_top = [max(y_sm[i], ys_raw[i] + 0.06) for i in range(n)]
        # Limit step between consecutive y_top to <= 0.03m
        for _ in range(2):
            for i in range(1, n):
                if y_top[i] - y_top[i - 1] > 0.028:
                    y_top[i] = y_top[i - 1] + 0.028
                elif y_top[i - 1] - y_top[i] > 0.028:
                    y_top[i] = y_top[i - 1] - 0.028
        # Re-enforce >= gy + 0.04 after clamping
        y_top = [max(y_top[i], ys_raw[i] + 0.04) for i in range(n)]

        def pt_lr(i, off):
            wx, wz, nx, nz, gy, _ = run[i]
            return (wx + nx * off, y_top[i], wz + nz * off)

        def skirt_y(i):
            return min(ys_raw[max(0, i - 1)], ys_raw[i], ys_raw[min(n - 1, i + 1)]) - 0.65

        # Build continuous strip quads along run
        hw = width * 0.5
        for i in range(n - 1):
            wx0, wz0, nx0, nz0, _, _ = run[i]
            wx1, wz1, nx1, nz1, _, _ = run[i + 1]
            dx = wx1 - wx0; dz = wz1 - wz0
            sl = math.hypot(dx, dz)
            if sl < 0.4:
                continue
            tx, tz = dx / sl, dz / sl
            # Emit 3 longitudinal bands: inner curb (road side, -n), paver body, outer skirt
            # Top paver quad (from -hw+curb_w to +hw)
            p_a = pt_lr(i, -hw + curb_w); p_b = pt_lr(i + 1, -hw + curb_w)
            p_c = pt_lr(i + 1, hw); p_d = pt_lr(i, hw)
            wquad_up(sc, p_a, p_b, p_c, p_d, paver, uv_scale=1.0)
            # Top curb quad (-hw to -hw+curb_w) raised slightly (+0.015)
            c_a = (pt_lr(i, -hw)[0], y_top[i] + 0.015, pt_lr(i, -hw)[2])
            c_b = (pt_lr(i + 1, -hw)[0], y_top[i + 1] + 0.015, pt_lr(i + 1, -hw)[2])
            c_c = (pt_lr(i + 1, -hw + curb_w)[0], y_top[i + 1] + 0.015, pt_lr(i + 1, -hw + curb_w)[2])
            c_d = (pt_lr(i, -hw + curb_w)[0], y_top[i] + 0.015, pt_lr(i, -hw + curb_w)[2])
            wquad_up(sc, c_a, c_b, c_c, c_d, "granite_de", uv_scale=1.0)
            # Curb road-facing vertical riser + buried skirt
            sy0, sy1 = skirt_y(i), skirt_y(i + 1)
            r_b0 = (pt_lr(i, -hw)[0], sy0, pt_lr(i, -hw)[2])
            r_b1 = (pt_lr(i + 1, -hw)[0], sy1, pt_lr(i + 1, -hw)[2])
            wquad_out(sc, r_b0, r_b1, c_b, c_a, -nx0, -nz0, "granite_de", uv_scale=1.0)
            # Outer paver edge riser (buried skirt)
            o_t0 = pt_lr(i, hw); o_t1 = pt_lr(i + 1, hw)
            o_b0 = (o_t0[0], sy0, o_t0[2]); o_b1 = (o_t1[0], sy1, o_t1[2])
            wquad_out(sc, o_b0, o_b1, o_t1, o_t0, nx0, nz0, paver, uv_scale=1.0)
            seg_count += 1
    return seg_count


def _add_sidewalk_from_fsb(sc: MapScene, fsb: dict, specs: list[tuple[int, int, float]]) -> int:
    """Add smooth grounded sidewalk + granite curb along FSB road shoulders strictly off GM_ASPHALT."""
    roads_by_id = {int(r["edge_id"]): r for r in fsb.get("roads", [])}
    placed = 0
    for eid_e, side, width in specs:
        r = roads_by_id.get(eid_e)
        if not r or len(r.get("pts", [])) < 2:
            continue
        cpts = [(float(p[0]), float(p[2])) for p in r["pts"]]
        # Offset centerline to road shoulder at w_half + 1.55m on requested side
        off_d = float(r.get("width_m") or 6.0) * 0.5 + 1.65
        # If explicit side==2, add both sides
        sides = (1, -1) if side == 2 else (side,)
        for sd in sides:
            opt = []
            n = len(cpts)
            for i in range(n):
                i0 = max(0, i - 1); i1 = min(n - 1, i + 1)
                tx = cpts[i1][0] - cpts[i0][0]; tz = cpts[i1][1] - cpts[i0][1]
                tl = math.hypot(tx, tz) or 1.0
                nx, nz = -tz / tl, tx / tl
                # Check dry side: road interior is toward -sd*n; shoulder is toward +sd*n
                opt.append((cpts[i][0] + sd * nx * off_d, cpts[i][1] + sd * nz * off_d))
            try:
                placed += add_clean_sidewalk(sc, opt, width=width, paver="concrete_block_de")
            except Exception as exc:
                print(f"[KS-012] clean sidewalk skip edge={eid_e} side={sd}: {exc}")
    return placed


def _safe_bench(sc: MapScene, pos: tuple[float, float], yaw: float = 0.0) -> bool:
    wx, wz = pos
    if _point_safe(sc, wx, wz, clear_r=2.0, min_gy=134.8):
        try:
            furniture_de.add_german_park_bench(sc, (wx, wz), yaw=yaw, length=1.8)
            return True
        except Exception as exc:
            print(f"[KS-012] bench skip {pos}: {exc}")
    return False


def _safe_bollard(sc: MapScene, pos: tuple[float, float], yaw: float = 0.0) -> bool:
    wx, wz = pos
    if _point_safe(sc, wx, wz, clear_r=1.5, min_gy=134.8):
        try:
            furniture_de.add_stvo_bollard(sc, (wx, wz), yaw=yaw, style="drop_post")
            return True
        except Exception as exc:
            print(f"[KS-012] bollard skip {pos}: {exc}")
    return False


def _safe_planter(sc: MapScene, pos: tuple[float, float], yaw: float = 0.0, seed: int = 1) -> bool:
    wx, wz = pos
    if _point_safe(sc, wx, wz, clear_r=2.2, min_gy=135.0):
        try:
            furniture_de.add_hex_concrete_planter(sc, (wx, wz), yaw=yaw, with_shrub=True, seed=seed)
            return True
        except Exception as exc:
            print(f"[KS-012] planter skip {pos}: {exc}")
    return False


def _safe_lamp_row(sc: MapScene, pts: list[tuple[float, float]], spacing: float = 36.0, height: float = 8.0) -> int:
    placed = 0
    for x, z in pts:
        if 7930.0 <= x <= 8012.0 and -7305.0 <= z <= -7165.0:
            continue
        if _point_safe(sc, x, z, clear_r=2.8, min_gy=135.0):
            try:
                placed += int(sc.add_lamp_row([(x, z)], spacing=40.0, style="de_galv_led", min_dedup_m=15.0, height=height))
            except Exception as exc:
                print(f"[KS-012] lamp skip {(x, z)}: {exc}")
    return placed


def _safe_curb(sc: MapScene, pts: list[tuple[float, float]]) -> bool:
    if not all(_point_safe(sc, x, z, clear_r=0.6, min_gy=135.0) for x, z in pts):
        return False
    try:
        sc.add_curb_ribbon(pts, curb_h=0.12, width=0.18, skirt_depth=0.30, style="granite_de", guard_asphalt=True)
        return True
    except Exception as exc:
        print(f"[KS-012] curb skip: {exc}")
        return False


def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    fsb = gt["fsb"]
    blds = _dedupe_buildings(gt["buildings"])
    print(f"[KS-012] Deduped buildings: {len(gt['buildings'])} -> {len(blds)}", flush=True)

    all_polys = [_dedupe_poly(b["polygon_world"]) for b in gt["buildings"] if len(_dedupe_poly(b["polygon_world"])) >= 3]
    # Cycle 3: include FSB gap-shell footprints in tree/building avoidance list
    for _fi in (4, 28, 35, 36):
        if _fi < len(fsb.get("buildings", [])):
            _fp = _clip_poly_rect(fsb["buildings"][_fi]["poly"], bbox[0] + 0.25, bbox[1] - 0.25, bbox[2] + 0.25, bbox[3] - 0.25)
            if len(_fp) >= 3:
                all_polys.append(_fp)

    def assign(b: dict) -> str:
        x, z = b["cx"], b["cz"]
        if z >= -7372.0 and x < 8175.0:
            return "hero"
        if z < -7372.0 and x < 8112.0:
            return "nw"
        if z < -7372.0:
            return "ne"
        return "se"

    groups = {"hero": [], "nw": [], "ne": [], "se": []}
    for b in blds:
        groups[assign(b)].append(b)
    for k in groups:
        print(f"[KS-012] group {k}: {len(groups[k])} buildings", flush=True)

    specs_cfg = [
        ("hero", "ks012_hafen_quay", "KS-012 Wesertor Hafen Quay & MS Fulda Hero",
         (7965.0, -7260.0), 380.0,
         [{"minX": 7850.25, "maxX": 8175.0, "minZ": -7372.0, "maxZ": -7150.25}]),
        ("nw", "ks012_wesertor_nw", "KS-012 Wesertor North-West Blocks",
         (7985.0, -7425.0), 340.0,
         [{"minX": 7850.25, "maxX": 8112.0, "minZ": -7480.25, "maxZ": -7372.0}]),
        ("ne", "ks012_wesertor_ne", "KS-012 Wesertor North-East Blocks",
         (8235.0, -7425.0), 360.0,
         [{"minX": 8112.0, "maxX": 8350.25, "minZ": -7480.25, "maxZ": -7372.0}]),
        ("se", "ks012_werkhof_se", "KS-012 Wesertor Werkhof & Yacht Club South-East",
         (8265.0, -7260.0), 380.0,
         [{"minX": 8175.0, "maxX": 8350.25, "minZ": -7372.0, "maxZ": -7150.25}]),
    ]

    built_specs = []
    total_trees = 0
    route_counts: dict[str, int] = {}
    for key, eid, ename, anchor_xz, radius, extra_masks in specs_cfg:
        print(f"[KS-012] Building {key} ({len(groups[key])} buildings)...", flush=True)
        sc = MapScene(name=eid, tiles=TILES, anchor_xz=anchor_xz, radius=radius)
        _register_custom_mats(sc)
        tp = TreePlacer(sc, all_polys, key)
        wh_handles: dict[str, object] = {}

        for i, b in enumerate(groups[key]):
            ov = {}
            nm = (b.get("name") or "").lower()
            bt = (b.get("building_type") or "").lower()
            if nm == "kontorhaus":
                ov = {"roof": "gable", "roof_mat": "roof_slate_de", "wall_mat": "brick_red_de", "with_shopfront": True}
            elif "yacht club" in nm:
                ov = {"roof": "gable", "roof_mat": "roof_slate_de", "wall_mat": "plaster_warm_de"}
            elif bt == "warehouse":
                ov = {"roof": "flat", "wall_mat": "brick_red_de", "roof_mat": "roof_bitumen_de", "win_style": "ribbon"}
            elif bt == "school":
                ov = {"roof": "flat", "wall_mat": "plaster_warm_de", "roof_mat": "roof_gravel_de"}
            bh, route = _add_bld(sc, b, bbox, i, ov)
            route_counts[route] = route_counts.get(route, 0) + 1
            bid = str(b.get("id") or "")
            for suf in ("xfQ6", "xfQd", "xfQ5", "xfBN", "xfCC"):
                if bid.endswith(suf) and bh is not None:
                    wh_handles[suf] = bh
            if bh is None:
                print(f"[KS-012] {key} bld {bid[-10:]} skipped (route={route})", flush=True)

        # --- Cycle 3: cover native FSB building gaps with bespoke mapkit shells ---
        fsb_list = fsb.get("buildings", [])
        if key == "nw":
            # F#04 (native 137 m2 6-pt apartment/barn at west edge, eave_h 11.83)
            if len(fsb_list) > 4:
                _add_fsb_shell(sc, fsb_list[4], "plaster_cream_de", "gable", "roof_clay_de", "casement_de", 13.2, bbox, "fsb_gap_04", bays_cap=4, bay_step=4.4)
        elif key == "hero":
            # F#28 (native 146 m2 7-pt industrial/workshop shed, target eave 145.46)
            if len(fsb_list) > 28:
                _add_fsb_shell(sc, fsb_list[28], "plaster_grey_de", "flat", "roof_bitumen_de", "ribbon", 8.45, bbox, "fsb_gap_28", bays_cap=3, bay_step=5.2)
        elif key == "se":
            # F#35 & F#36 native outbuildings at SE edge (eave 144.01)
            if len(fsb_list) > 36:
                _add_fsb_shell(sc, fsb_list[36], "plaster_warm_de", "gable", "roof_slate_de", "casement_de", 6.6, bbox, "fsb_gap_36", bays_cap=3, bay_step=4.4)
                _add_fsb_shell(sc, fsb_list[35], "plaster_cream_de", "gable", "roof_clay_de", "casement_de", 6.6, bbox, "fsb_gap_35", bays_cap=2, bay_step=4.4)

        if key == "hero":
            # --- NO water quads: native FSB COVER_WATER -> live Sierra Water Engine! ---
            # 1. Continuous quay promenades, stone aprons, dark-metal railings, bollards & fender piles
            bank_a_hero = [(8014.0, -7275.5), (8028.0, -7279.0), (8046.0, -7287.0), (8070.0, -7299.0),
                           (8094.0, -7309.0), (8118.0, -7321.0), (8142.0, -7325.0), (8166.0, -7335.0), (8173.0, -7336.8)]
            add_bank_promenade(sc, bank_a_hero, apron_w=2.35, top_h=0.28, bottom_y=132.40, with_rail=True)
            bank_b_hero = [(8050.0, -7224.0), (8072.0, -7235.0), (8096.0, -7247.0), (8120.0, -7261.0),
                           (8144.0, -7271.0), (8172.0, -7279.5)]
            add_bank_promenade(sc, bank_b_hero, apron_w=2.35, top_h=0.28, bottom_y=132.40, with_rail=True)
            bank_b_sw = [(7944.0, -7185.0), (7932.0, -7183.0), (7920.0, -7179.0), (7908.0, -7177.0),
                         (7896.0, -7175.0), (7884.0, -7174.0), (7872.0, -7175.0), (7856.0, -7172.0)]
            add_bank_promenade(sc, bank_b_sw, apron_w=1.85, top_h=0.28, bottom_y=132.40, with_rail=True)
            bank_a_sw = [(7944.0, -7255.0), (7936.0, -7259.0), (7926.0, -7264.0)]
            add_bank_promenade(sc, bank_a_sw, apron_w=1.35, top_h=0.25, bottom_y=132.40, with_rail=False)

            # Stepped dressed-stone river access stairs into live Sierra Water
            add_river_stairs(sc, 8106.0, -7316.0, -0.45, 0.89, width=2.8, n_steps=10)
            add_river_stairs(sc, 8070.0, -7235.0, 0.55, 0.83, width=2.6, n_steps=10)

            # Organic alphaMASK reed/grass bank verges along waterline (no opaque cores)
            add_bank_reeds_safe(sc, [(8016, -7271), (8044, -7283), (8068, -7295), (8114, -7317), (8164, -7332)],
                                height=1.45, width=1.10, seed=551, min_y=134.2, max_y=135.85)
            add_bank_reeds_safe(sc, [(8060, -7228), (8094, -7244), (8138, -7266), (8166, -7277)],
                                height=1.40, width=1.05, seed=552, min_y=134.2, max_y=135.85)
            add_bank_reeds_safe(sc, [(7938, -7189), (7894, -7180), (7858, -7177)],
                                height=1.35, width=1.00, seed=553, min_y=134.2, max_y=135.65)
            # Cycle 3: fuller SW cove backwater reed beds + smooth riprap revetment transitions
            add_bank_reeds_safe(sc, [(7934, -7258), (7908, -7266), (7882, -7272), (7860, -7274)],
                                height=1.42, width=1.12, seed=556, min_y=133.6, max_y=136.0, seg_step=2.0)
            add_bank_reeds_safe(sc, [(7926, -7188), (7890, -7180), (7854, -7173)],
                                height=1.38, width=1.05, seed=557, min_y=133.6, max_y=136.0, seg_step=2.0)
            add_riprap_stones(sc, [(7918, -7268), (7902, -7271), (7886, -7274), (7872, -7274)], seed=361, every=2.2)
            add_riprap_stones(sc, [(7890, -7180), (7908, -7183), (7926, -7188)], seed=362, every=2.2)
            # Cycle 3: recessed steel mooring ladders along the working quay wall (bank A & bank B)
            for lx, lz, lnx, lnz in (
                (8021.0, -7277.2, -0.24, -0.97), (8037.0, -7283.0, -0.41, -0.91),
                (8058.0, -7293.0, -0.47, -0.88), (8082.0, -7304.0, -0.47, -0.88),
                (8106.0, -7315.0, -0.45, -0.89), (8130.0, -7323.0, -0.42, -0.91),
                (8154.0, -7330.0, -0.38, -0.92), (8169.5, -7335.9, -0.72, -0.69),
                (8061.0, -7229.5, 0.45, 0.89), (8084.0, -7241.0, 0.47, 0.88),
                (8108.0, -7254.0, 0.47, 0.88), (8132.0, -7266.0, 0.44, 0.90),
                (8158.0, -7275.2, 0.29, 0.96),
                (7938.0, -7184.0, 0.10, 1.00), (7926.0, -7181.0, 0.12, 0.99),
                (7914.0, -7178.0, 0.15, 0.99), (7902.0, -7176.0, 0.16, 0.99),
                (7890.0, -7174.5, 0.14, 0.99), (7878.0, -7174.5, 0.02, 1.00),
                (7864.0, -7173.5, 0.22, 0.98),
            ):
                if not (sc.is_asphalt(lx, lz) or sc.fsb.has_asphalt(lx, lz)):
                    add_mooring_ladder(sc, lx, lz, lnx, lnz, bot_y=132.60)

            # 2. Historic Wesertor Hafen portal crane, sleeper tracks & MS Fulda cargo barge
            add_harbor_crane(sc, 8092.0, -7314.0, yaw_deg=18.0)
            add_crane_tracks(sc, 8092.0, -7314.0, yaw_deg=18.0, half_len=8.0)
            add_harbor_cargo_yard(sc)
            add_allotment_garden(sc)
            add_ms_fulda_barge(sc, cx=8138.0, cz=-7292.0, yaw_deg=-22.0)

            # 3. Hafenbruecke open masonry segmental arch bridge
            add_hafenbruecke(sc)

            # 4. Moored small launches on deep water
            add_small_boat(sc, 8110.0, -7300.0, yaw_deg=68.0, length=9.4, beam=2.8, hull_mat="BoatHullBlueDE", cabin=True, mast_h=0.0)
            add_small_boat(sc, 8168.0, -7318.0, yaw_deg=56.0, length=7.6, beam=2.5, hull_mat="BoatHullWhiteDE", cabin=True, mast_h=0.0)
            add_small_boat(sc, 7940.0, -7226.0, yaw_deg=34.0, length=7.6, beam=2.4, hull_mat="BoatHullRedDE", cabin=False, mast_h=0.0)

            # 5. Continuous Hafenstrasse / Unterneustadt sidewalks along audit-safe FSB edges
            n_sw = _add_sidewalk_from_fsb(sc, fsb, [
                (68192, 1, 2.0),
                (8472, 1, 2.0), (8472, -1, 2.0),
                (39122, 1, 1.9),
                (32350, 1, 2.0),
                (87787, 1, 1.9),
                (33397, 1, 2.0), (33397, -1, 2.0),
                (32636, 1, 2.0),
            ])
            print(f"[KS-012] hero sidewalks placed={n_sw}", flush=True)

            # 6. Former Hafenbruecke bus stop (commons_09): bespoke glass shelter + NVV H-sign/timetable pylon.
            # Cycle 6: relocated onto the verified-dry Hafenstrasse sidewalk (edge 8472 west shoulder, off=6.9m),
            # open front facing the carriageway, length along road tangent (yaw 37.67 deg). The former anchor
            # (8096,-7150) sat on the GM_ASPHALT shoulder and had been silently skipped since Cycle 2.
            sh_x, sh_z, sh_yaw = 8104.81, -7160.96, 37.67
            def _shelter_site_dry() -> bool:
                rad_s = math.radians(sh_yaw); cs_, ss_ = math.cos(rad_s), math.sin(rad_s)
                for lx_ in (-2.95, -1.5, 0.0, 1.5, 2.95):
                    for ly_ in (-1.25, -0.6, 0.0, 0.6, 1.1):
                        wx_ = sh_x + lx_ * cs_ - ly_ * ss_
                        wz_ = sh_z - (lx_ * ss_ + ly_ * cs_)
                        if sc.is_asphalt(wx_, wz_) or sc.fsb.has_asphalt(wx_, wz_) or sc.ground_y(wx_, wz_) < 137.5:
                            return False
                return True
            if _shelter_site_dry():
                sc.add_bus_shelter((sh_x, sh_z), yaw=sh_yaw, bays=2, style="de_glass_dark")
                px_n, pz_n = 8101.96, -7158.76
                if not (sc.is_asphalt(px_n, pz_n) or sc.fsb.has_asphalt(px_n, pz_n)):
                    try:
                        furniture_de.add_nvv_stop_pylon(sc, (px_n, pz_n), yaw=135.0, with_timetable=True, with_bin=True)
                    except Exception as exc:
                        print(f"[KS-012] nvv pylon skip: {exc}")
                print(f"[KS-012] hero bus shelter placed at ({sh_x},{sh_z}) yaw={sh_yaw} + NVV pylon at ({px_n},{pz_n})", flush=True)
            else:
                print("[KS-012] WARNING: bus shelter site failed dry check", flush=True)
            _safe_bench(sc, (7894.3, -7367.0), yaw=1.2)
            _safe_bench(sc, (8039.4, -7409.4), yaw=0.2)
            _safe_bench(sc, (8033.7, -7404.0), yaw=0.2)
            _safe_bench(sc, (8082.0, -7154.0), yaw=0.5)
            for bi, (bx, bz) in enumerate([(8108.0, -7310.0), (8098.0, -7302.0), (8054.0, -7300.0),
                                           (8038.0, -7292.0), (8022.0, -7284.0), (8096.0, -7147.0), (8104.0, -7152.0)]):
                _safe_bollard(sc, (bx, bz), yaw=bi * 0.5)
            _safe_planter(sc, (7936.0, -7300.0), seed=11)
            _safe_planter(sc, (8020.0, -7166.0), seed=12)
            _safe_planter(sc, (8120.0, -7348.0), seed=13)

            # 7. (Crosswalks omitted: WhiteStripeDE non-RM markings trigger road_hit gate)

            # 8. Organic alphaMASK shrub/grass verge strips on dry riverside bank
            add_grass_verge_hedges(sc, [(7888.0, -7352.0), (7904.0, -7344.0), (7918.0, -7334.0)], seed=101)
            add_grass_verge_hedges(sc, [(8040.0, -7364.0), (8056.0, -7358.0), (8072.0, -7350.0)], seed=102)

            # 9. Lamps
            _safe_lamp_row(sc, [(8096.0, -7336.0), (8066.0, -7318.0), (8092.0, -7352.0), (8016.0, -7394.0),
                                (8048.0, -7418.0), (7904.0, -7338.0)], spacing=34.0, height=7.6)

            # 10. Lush native trees along Wesertor riverbank, Schuetzenstrasse & parks (target ~30)
            tp.add_avenue([(8098.0, -7354.0), (8088.0, -7342.0), (8078.0, -7330.0), (8068.0, -7318.0),
                           (8058.0, -7306.0), (8044.0, -7308.0), (8032.0, -7318.0)], "linden", 1.06)
            tp.add_avenue([(8136.0, -7344.0), (8144.0, -7354.0), (8152.0, -7364.0), (8122.0, -7356.0),
                           (8112.0, -7366.0), (8102.0, -7370.0)], "linden", 1.04)
            tp.add_avenue([(7864.0, -7326.0), (7878.0, -7336.0), (7892.0, -7346.0), (7906.0, -7356.0),
                           (7920.0, -7366.0), (7934.0, -7362.0)], "linden", 1.04)
            tp.add_avenue([(7976.0, -7376.0), (7990.0, -7384.0), (8004.0, -7392.0), (8018.0, -7400.0),
                           (8032.0, -7408.0), (8050.0, -7410.0)], "linden", 1.02)
            tp.add_avenue([(8084.0, -7162.0), (8074.0, -7172.0), (8062.0, -7182.0), (8050.0, -7194.0),
                           (8038.0, -7206.0), (8060.0, -7196.0), (8080.0, -7182.0)], "linden", 1.02)
            tp.fill_area(7862, 8168, -7368, -7158, 31, seed=1202, step=7.0)
            # Cycle 3: denser hero riverside native linden/oak/birch rows & parks (all dry, guarded)
            for tx, tz, tsp, tsc in (
                (8140.0, -7332.0, "linden", 1.04), (8088.0, -7328.0, "oak", 1.00),
                (8080.0, -7338.0, "linden", 1.02), (8108.0, -7346.0, "birch", 1.03),
                (8148.0, -7356.0, "linden", 1.05), (8128.0, -7356.0, "oak", 1.00),
                (8024.0, -7346.0, "linden", 1.04), (8008.0, -7358.0, "linden", 1.02),
                (8132.0, -7324.0, "birch", 0.98), (8078.0, -7310.0, "linden", 1.02),
                (8070.0, -7318.0, "oak", 1.00), (8098.0, -7332.0, "linden", 1.03),
                (8110.0, -7330.0, "linden", 1.02), (8128.0, -7332.0, "oak", 1.00),
            ):
                tp.add(tx, tz, species=tsp, scale=tsc, min_sep=6.9)
            # Cycle 6: denser native riverside trees on the SW Fulda/backwater bend lawn (sv_commons_03 view)
            for tx, tz, tsp, tsc in (
                (8022.0, -7278.0, "linden", 1.03), (8026.0, -7282.0, "oak", 1.00),
                (8032.0, -7288.0, "linden", 1.04), (8016.0, -7292.0, "birch", 0.99),
                (8014.0, -7296.0, "linden", 1.02), (8034.0, -7300.0, "oak", 1.01),
            ):
                tp.add(tx, tz, species=tsp, scale=tsc, min_sep=6.9)
            print(f"[KS-012] hero native trees={tp.count}", flush=True)

        elif key == "nw":
            n_sw = _add_sidewalk_from_fsb(sc, fsb, [
                (29334, 1, 2.0),
                (100141, 1, 2.0),
                (51944, 1, 2.0),
                (39193, 1, 1.9),
                (39284, 1, 2.0), (39284, -1, 2.0),
                (18065, 1, 1.9),
                (18060, 1, 1.9),
                (18357, 1, 1.8),
            ])
            print(f"[KS-012] nw sidewalks placed={n_sw}", flush=True)

            _safe_bench(sc, (7967.1, -7407.1), yaw=0.3)
            _safe_bench(sc, (8021.2, -7424.2), yaw=0.8)
            _safe_bench(sc, (7938.0, -7438.0), yaw=0.4)
            if _point_safe(sc, 7970.0, -7404.0, clear_r=3.5, min_gy=135.0):
                try:
                    furniture_de.add_glass_recycling_bank(sc, (7970.0, -7404.0), yaw=0.2)
                except Exception as exc:
                    print(f"[KS-012] recycling bank skip: {exc}")
            if _point_safe(sc, 7994.0, -7420.0, clear_r=2.0, min_gy=135.0):
                try:
                    furniture_de.add_deutsche_post_box(sc, (7994.0, -7420.0), yaw=0.3)
                except Exception as exc:
                    print(f"[KS-012] postbox nw skip: {exc}")
            _safe_planter(sc, (7986.0, -7412.0), seed=21)
            _safe_planter(sc, (8010.0, -7430.0), seed=22)
            for bi, (bx, bz) in enumerate([(7956.0, -7418.0), (7978.0, -7426.0), (8006.0, -7434.0), (7932.0, -7428.0)]):
                _safe_bollard(sc, (bx, bz), yaw=bi * 0.6)
            _safe_lamp_row(sc, [(7948.0, -7416.0), (7988.0, -7424.0), (8034.0, -7436.0), (8078.0, -7450.0), (7952.0, -7454.0)], spacing=36.0, height=8.0)
            add_grass_verge_hedges(sc, [(7956.0, -7432.0), (7968.0, -7438.0), (7982.0, -7446.0)], seed=201)
            add_grass_verge_hedges(sc, [(7988.0, -7462.0), (8004.0, -7470.0), (8022.0, -7476.0)], seed=202)
            add_grass_verge_hedges(sc, [(7882.0, -7442.0), (7896.0, -7448.0), (7908.0, -7452.0)], seed=203)
            # (Crosswalks omitted: WhiteStripeDE non-RM markings trigger road_hit gate)
            # Lush native linden avenues along Schuetzenstrasse, Erlenstrasse & Unterneustaedter Schule (target ~29)
            tp.add_avenue([(7944.0, -7434.0), (7956.0, -7440.0), (7968.0, -7446.0), (7980.0, -7452.0),
                           (7992.0, -7458.0), (8004.0, -7464.0)], "linden", 1.04)
            tp.add_avenue([(8010.0, -7464.0), (8022.0, -7458.0), (8034.0, -7452.0), (8046.0, -7446.0),
                           (8058.0, -7440.0), (8070.0, -7434.0)], "linden", 1.04)
            tp.add_avenue([(7872.0, -7452.0), (7884.0, -7460.0), (7896.0, -7468.0), (7908.0, -7472.0),
                           (7920.0, -7468.0), (7934.0, -7462.0)], "linden", 1.04)
            tp.add_avenue([(8032.0, -7400.0), (8044.0, -7408.0), (8056.0, -7416.0), (8068.0, -7424.0),
                           (8080.0, -7432.0), (8088.0, -7444.0)], "linden", 1.02)
            tp.fill_area(7860, 8108, -7474, -7376, 30, seed=2202, step=7.0)
            print(f"[KS-012] nw native trees={tp.count}", flush=True)

        elif key == "ne":
            # --- NO water quads: native FSB COVER_WATER -> live Sierra Water Engine! ---
            ne_bank = [(8330.0, -7409.0), (8318.0, -7400.0), (8294.0, -7385.0), (8268.0, -7373.5)]
            add_bank_promenade(sc, ne_bank, apron_w=2.1, top_h=0.28, bottom_y=132.40, with_rail=True)
            add_bank_reeds_safe(sc, [(8316, -7396), (8290, -7381), (8268, -7368)], height=1.45, width=1.10, seed=561, min_y=134.0, max_y=135.75)
            # Cycle 3: NE bend reed beds + riprap stones
            add_bank_reeds_safe(sc, [(8338, -7416), (8326, -7408), (8312, -7398), (8298, -7390), (8282, -7381)],
                                height=1.42, width=1.08, seed=562, min_y=134.0, max_y=135.9, seg_step=2.1)
            add_riprap_stones(sc, [(8332, -7406), (8318, -7398), (8304, -7388), (8290, -7380), (8310, -7402)], seed=371, every=2.3)
            # Cycle 3: NE bank mooring ladders
            for lx, lz, lnx, lnz in (
                (8324.0, -7404.5, 0.72, 0.69), (8306.0, -7392.5, 0.62, 0.78),
                (8281.0, -7379.2, 0.56, 0.83),
            ):
                if not (sc.is_asphalt(lx, lz) or sc.fsb.has_asphalt(lx, lz)):
                    add_mooring_ladder(sc, lx, lz, lnx, lnz, bot_y=132.60)

            # Cycle 4: NE riverside park meadow (winding gravel footpath loop, benches, lamps, info board, hedges, orchard trees)
            ne_path_main = [(8328.0, -7412.0), (8330.0, -7422.0), (8322.0, -7432.0), (8316.0, -7442.0), (8304.0, -7444.0),
                            (8294.0, -7438.0), (8290.0, -7428.0), (8292.0, -7418.0), (8290.0, -7410.0), (8286.0, -7402.0)]
            n_path = _emit_paving_ribbon(sc, ne_path_main, width=1.55, mat="PathGravelDE", edge_mat="PathEdgeStoneDE", off_h=0.055, edge_w=0.20, seg_len=2.4, skirt=0.55)
            ne_path_spur = [(8316.0, -7442.0), (8310.0, -7449.0), (8302.0, -7450.0)]
            n_path += _emit_paving_ribbon(sc, ne_path_spur, width=1.35, mat="PathGravelDE", edge_mat="PathEdgeStoneDE", off_h=0.055, edge_w=0.18, seg_len=2.2, skirt=0.55)
            print(f"[KS-012] ne park path segments={n_path}", flush=True)
            # Cycle 5: stone finish pads & boulders at the NE bend path ends
            for (fx_, fz_, yaw_f, fl_, fw_) in ((8328.6, -7410.4, 0.65, 1.7, 1.15), (8285.0, -7400.6, 1.20, 1.6, 1.10), (8302.6, -7451.2, 0.35, 1.55, 1.10)):
                if not (sc.is_asphalt(fx_, fz_) or sc.fsb.has_asphalt(fx_, fz_)) and sc.ground_y(fx_, fz_) > 135.0:
                    gyf = sc.ground_y(fx_, fz_)
                    wrot_box(sc, fx_, gyf + 0.06, fz_, fl_, fw_, 0.26, yaw_f, "PathEdgeStoneDE", uv_scale=0.7, skip_bottom=True)
                    wrot_box(sc, fx_, gyf + 0.20, fz_, fl_ - 0.28, fw_ - 0.24, 0.10, yaw_f, "QuayApronDE", uv_scale=0.8, skip_bottom=True)
            for (bx_, bz_, byaw, bsz) in ((8330.6, -7408.9, 0.4, 0.85), (8326.2, -7412.6, 1.1, 0.72), (8283.2, -7399.9, 0.9, 0.80), (8286.8, -7401.6, 0.2, 0.66), (8303.8, -7452.4, 1.3, 0.82), (8301.2, -7449.9, 0.7, 0.68)):
                if not (sc.is_asphalt(bx_, bz_) or sc.fsb.has_asphalt(bx_, bz_)) and sc.ground_y(bx_, bz_) > 135.0:
                    gyb = sc.ground_y(bx_, bz_)
                    wrot_box(sc, bx_, gyb + 0.16, bz_, bsz * 1.35, bsz, 0.66, byaw, "RiprapStoneDE", uv_scale=0.6, skip_bottom=True)
            # Cycle 6: low timber retaining edging along the steeper NE park spur & bend (buried posts, skip_bottom)
            n_edge = 0
            for (pA, pB, hw_off) in (
                ((8316.0, -7442.0), (8310.0, -7449.0), 0.94),
                ((8310.0, -7449.0), (8302.0, -7450.0), 0.94),
                ((8322.0, -7432.0), (8316.0, -7442.0), 1.06),
                ((8304.0, -7444.0), (8294.0, -7438.0), 1.06),
            ):
                xa_e, za_e = pA; xb_e, zb_e = pB
                Ls_e = math.hypot(xb_e - xa_e, zb_e - za_e)
                if Ls_e < 1.0:
                    continue
                txs, tzs = (xb_e - xa_e) / Ls_e, (zb_e - za_e) / Ls_e
                nxs, nzs = -tzs, txs
                mxs, mzs = 0.5 * (xa_e + xb_e), 0.5 * (za_e + zb_e)
                gp_e = sc.ground_y(mxs + nxs * (hw_off + 0.30), mzs + nzs * (hw_off + 0.30))
                gm_e = sc.ground_y(mxs - nxs * (hw_off + 0.30), mzs - nzs * (hw_off + 0.30))
                sgn_u = 1.0 if gp_e >= gm_e else -1.0
                nsb_e = int(max(1, round(Ls_e / 1.55)))
                for k_e in range(nsb_e):
                    t0_e = k_e / float(nsb_e); t1_e = (k_e + 1) / float(nsb_e)
                    ax_e = xa_e + (xb_e - xa_e) * t0_e + nxs * sgn_u * hw_off
                    az_e = za_e + (zb_e - za_e) * t0_e + nzs * sgn_u * hw_off
                    bx_e = xa_e + (xb_e - xa_e) * t1_e + nxs * sgn_u * hw_off
                    bz_e = za_e + (zb_e - za_e) * t1_e + nzs * sgn_u * hw_off
                    if any(sc.is_asphalt(qx, qz) or sc.fsb.has_asphalt(qx, qz) for qx, qz in ((ax_e, az_e), (bx_e, bz_e))):
                        continue
                    cxp_e, czp_e = 0.5 * (ax_e + bx_e), 0.5 * (az_e + bz_e)
                    gy_e = sc.ground_y(cxp_e, czp_e)
                    if gy_e < 135.0:
                        continue
                    ya_e = sc.ground_y(ax_e, az_e); yb_e = sc.ground_y(bx_e, bz_e)
                    y_hi_e = max(ya_e, yb_e)
                    seglen_e = math.hypot(bx_e - ax_e, bz_e - az_e)
                    yaw_e2 = math.atan2(bz_e - az_e, bx_e - ax_e)
                    # low timber board: 0.40m buried at low end, 0.20-0.45m proud at high end (0 levitation)
                    wrot_box(sc, cxp_e, y_hi_e + 0.03, czp_e, seglen_e + 0.06, 0.13, 0.86, yaw_e2, "TimberFenceDE", uv_scale=0.6, skip_bottom=True)
                    if k_e == 0 or k_e == nsb_e - 1:
                        wrot_box(sc, ax_e, ya_e + 0.06, az_e, 0.12, 0.12, 0.96, yaw_e2, "TimberPileDE", uv_scale=0.6, skip_bottom=True)
                    n_edge += 1
            print(f"[KS-012] ne park retaining beams={n_edge}", flush=True)
            add_bank_reeds_safe(sc, [(8332, -7406), (8316, -7396), (8296, -7385), (8278, -7375)],
                                height=1.42, width=1.06, seed=563, min_y=134.2, max_y=135.9, seg_step=2.2)
            _safe_bench(sc, (8302.0, -7428.0), yaw=1.04)
            _safe_bench(sc, (8324.0, -7426.0), yaw=0.78)
            _safe_bench(sc, (8294.0, -7410.0), yaw=1.25)
            _safe_lamp_row(sc, [(8326.0, -7416.0), (8288.0, -7420.0), (8306.0, -7452.0)], spacing=30.0, height=4.2)
            for bi, (bx, bz) in enumerate([(8324.0, -7410.0), (8330.0, -7426.0), (8312.0, -7440.0)]):
                _safe_bollard(sc, (bx, bz), yaw=bi * 0.5)
            # Park info board (double timber post + green enamel board)
            ix_, iz_ = 8308.0, -7434.0
            if not (sc.is_asphalt(ix_, iz_) or sc.fsb.has_asphalt(ix_, iz_)):
                gy_i = sc.ground_y(ix_, iz_)
                for sx_i in (-0.62, 0.62):
                    wrot_box(sc, ix_ + sx_i, gy_i + 0.85, iz_, 0.10, 0.10, 2.0, 0.634, "TimberFenceDE", skip_bottom=True)
                wrot_box(sc, ix_, gy_i + 1.48, iz_, 1.42, 0.09, 0.92, 0.634, "InfoBoardDE")
                wrot_box(sc, ix_, gy_i + 2.02, iz_, 1.56, 0.16, 0.10, 0.634, "TimberPileDE")
            add_grass_verge_hedges(sc, [(8328.0, -7438.0), (8324.0, -7447.0), (8320.0, -7455.0)], height=1.05, width=1.05, seed=311)
            add_grass_verge_hedges(sc, [(8270.0, -7396.0), (8278.0, -7404.0), (8286.0, -7412.0)], height=0.95, width=0.95, seed=312)
            add_grass_verge_hedges(sc, [(8326.0, -7430.0), (8330.0, -7440.0)], height=1.0, width=0.95, seed=313)

            n_sw = _add_sidewalk_from_fsb(sc, fsb, [
                (89568, 1, 2.0), (89568, -1, 2.0),
                (89567, 1, 2.0), (89567, -1, 2.0),
                (68191, 1, 1.9), (68191, -1, 1.9),
                (68194, 1, 1.9), (68194, -1, 1.9),
                (68193, 1, 1.9), (68193, -1, 1.9),
            ])
            print(f"[KS-012] ne sidewalks placed={n_sw}", flush=True)

            _safe_lamp_row(sc, [(8140.0, -7410.0), (8216.0, -7424.0), (8258.0, -7432.0), (8296.0, -7444.0), (8270.0, -7466.0), (8144.0, -7472.0)], spacing=36.0, height=8.0)
            add_grass_verge_hedges(sc, [(8140.0, -7434.0), (8158.0, -7438.0), (8174.0, -7442.0)], seed=301)
            add_grass_verge_hedges(sc, [(8188.0, -7468.0), (8208.0, -7472.0), (8228.0, -7474.0)], seed=302)
            add_grass_verge_hedges(sc, [(8118.0, -7456.0), (8126.0, -7470.0)], seed=303)
            _safe_bench(sc, (8192.0, -7422.0), yaw=0.6)
            _safe_bench(sc, (8158.0, -7446.0), yaw=0.2)
            _safe_bench(sc, (8252.0, -7448.0), yaw=0.9)
            _safe_planter(sc, (8174.0, -7446.0), seed=31)
            _safe_planter(sc, (8216.0, -7458.0), seed=32)
            for bi, (bx, bz) in enumerate([(8150.0, -7442.0), (8180.0, -7452.0), (8214.0, -7464.0), (8248.0, -7470.0)]):
                _safe_bollard(sc, (bx, bz), yaw=bi * 0.5)

            # Lush native linden/oak avenues along Bleichenweg & NE river blocks (target ~30)
            tp.add_avenue([(8134.0, -7424.0), (8150.0, -7430.0), (8166.0, -7436.0), (8182.0, -7442.0),
                           (8198.0, -7448.0), (8214.0, -7454.0), (8230.0, -7460.0), (8246.0, -7466.0)], "linden", 1.06)
            tp.add_avenue([(8148.0, -7452.0), (8166.0, -7458.0), (8184.0, -7464.0), (8202.0, -7468.0),
                           (8220.0, -7470.0), (8238.0, -7472.0)], "linden", 1.04)
            tp.add_avenue([(8262.0, -7424.0), (8278.0, -7434.0), (8294.0, -7444.0), (8310.0, -7454.0),
                           (8326.0, -7464.0), (8338.0, -7472.0)], "linden", 1.04)
            tp.add_avenue([(8264.0, -7456.0), (8282.0, -7464.0), (8300.0, -7472.0), (8318.0, -7474.0)], "oak", 1.02)
            tp.add_avenue([(8132.0, -7384.0), (8144.0, -7394.0), (8156.0, -7404.0), (8132.0, -7400.0)], "linden", 1.02)
            tp.fill_area(8118, 8342, -7474, -7378, 31, seed=3202, step=7.0)
            # Cycle 3: extra NE riverside trees
            for tx, tz, tsp, tsc in (
                (8312.0, -7414.0, "oak", 1.02), (8298.0, -7422.0, "linden", 1.03),
                (8284.0, -7430.0, "birch", 0.98), (8270.0, -7436.0, "linden", 1.02),
                (8300.0, -7416.0, "linden", 1.0),
                (8328.0, -7426.0, "oak", 1.00), (8322.0, -7454.0, "linden", 1.02),
                (8328.0, -7460.0, "birch", 0.97), (8316.0, -7444.0, "oak", 0.99),
                (8292.0, -7426.0, "linden", 1.01),
            ):
                tp.add(tx, tz, species=tsp, scale=tsc, min_sep=6.9)
            print(f"[KS-012] ne native trees={tp.count}", flush=True)

        elif key == "se":
            # --- NO water quads: native FSB COVER_WATER -> live Sierra Water Engine! ---
            # Bank A (upper bank) in SE: from z=-7371.5 down to x=8176,-7337
            bank_a_se = [(8268.0, -7371.5), (8250.0, -7363.0), (8238.0, -7357.0), (8226.0, -7353.0),
                         (8214.0, -7349.0), (8202.0, -7345.0), (8190.0, -7339.0), (8177.0, -7337.0)]
            add_bank_promenade(sc, bank_a_se, apron_w=2.25, top_h=0.28, bottom_y=132.40, with_rail=True)
            # Bank B (lower bank) in SE: from SE corner to Hero boundary
            bank_b_se = [(8342.0, -7355.0), (8324.0, -7340.0), (8304.0, -7325.0), (8270.0, -7310.0),
                         (8230.0, -7295.0), (8194.0, -7284.0), (8177.0, -7280.5)]
            add_bank_promenade(sc, bank_b_se, apron_w=2.35, top_h=0.28, bottom_y=132.40, with_rail=True, with_bollards=True)
            add_bank_reeds_safe(sc, [(8330, -7345), (8294, -7320), (8254, -7303), (8212, -7288), (8182, -7280)],
                                height=1.45, width=1.10, seed=571, min_y=134.2, max_y=135.85)
            add_bank_reeds_safe(sc, [(8250, -7359), (8214, -7347), (8186, -7337)],
                                height=1.40, width=1.05, seed=572, min_y=134.2, max_y=135.80)
            add_river_stairs(sc, 8206.0, -7282.0, -0.55, -0.83, width=2.6, n_steps=10)
            # Cycle 3: recessed mooring ladders along SE quay walls (bank A & bank B)
            for lx, lz, lnx, lnz in (
                (8259.0, -7367.2, -0.17, -0.99), (8244.0, -7360.0, -0.54, -0.84),
                (8232.0, -7355.0, -0.50, -0.87), (8220.0, -7351.0, -0.47, -0.88),
                (8208.0, -7347.0, -0.48, -0.88), (8196.0, -7342.0, -0.38, -0.92),
                (8183.5, -7338.0, -0.32, -0.95),
                (8333.0, -7347.5, 0.50, 0.87), (8314.0, -7332.5, 0.60, 0.80),
                (8287.0, -7317.5, 0.60, 0.80), (8250.0, -7302.5, 0.45, 0.89),
                (8212.0, -7289.5, 0.45, 0.89), (8185.5, -7282.2, 0.48, 0.88),
            ):
                if not (sc.is_asphalt(lx, lz) or sc.fsb.has_asphalt(lx, lz)):
                    add_mooring_ladder(sc, lx, lz, lnx, lnz, bot_y=132.60)

            # Yacht Club Kassel pier & moored sailboats / launches (floating on live Sierra Water)
            add_yacht_club_pier(sc, bank_x=8288.0, bank_z=-7304.0, out_x=8254.0, out_z=-7320.0)
            add_small_boat(sc, 8246.0, -7326.0, yaw_deg=-24.0, length=8.6, beam=2.6, hull_mat="BoatHullWhiteDE", cabin=True, mast_h=9.2, sail=True)
            add_small_boat(sc, 8236.0, -7324.0, yaw_deg=-20.0, length=7.6, beam=2.4, hull_mat="BoatHullBlueDE", cabin=False, mast_h=8.4, sail=True)
            add_small_boat(sc, 8252.0, -7332.0, yaw_deg=-26.0, length=6.8, beam=2.3, hull_mat="BoatHullWhiteDE", cabin=True, mast_h=0.0)
            add_small_boat(sc, 8226.0, -7320.0, yaw_deg=-22.0, length=9.0, beam=2.8, hull_mat="BoatHullWhiteDE", cabin=True, mast_h=0.0)
            # Mooring lines from Yacht Club sailboats to pier edge
            wrot_bar(sc, (8246.0, WATER_Y + 0.88, -7326.0), (8254.0, WATER_Y + 0.84, -7320.0), 0.035, "MooringRopeDE")
            wrot_bar(sc, (8236.0, WATER_Y + 0.88, -7324.0), (8254.0, WATER_Y + 0.84, -7321.5), 0.035, "MooringRopeDE")

            # Cycle 4: SE harbor logistics yard weathered concrete slab, painted markings & working props
            add_se_yard_slab_and_props(sc)

            # SE Harbor Warehouses bespoke articulation (xfQ6 & xfQd loading docks, roller doors, HVAC, skylights)
            add_se_harbor_warehouse_details(sc, wh_handles, groups["se"], bbox)

            # Hafenstrasse / Erlenstrasse continuous sidewalks (audit-safe FSB edges)
            n_sw = _add_sidewalk_from_fsb(sc, fsb, [
                (95913, 1, 2.0), (95913, -1, 2.0),
                (106605, 1, 2.0), (106605, -1, 2.0),
                (42101, 1, 1.9),
                (8468, 1, 2.0), (8468, -1, 2.0),
                (8469, 1, 2.0), (8469, -1, 2.0),
                (106606, 1, 1.9),
                (69404, 1, 1.9),
            ])
            print(f"[KS-012] se sidewalks placed={n_sw}", flush=True)

            _safe_bench(sc, (8263.5, -7235.1), yaw=-0.8)
            _safe_bench(sc, (8216.0, -7268.0), yaw=0.3)
            _safe_bench(sc, (8310.0, -7328.0), yaw=0.8)
            for bi, (bx, bz) in enumerate([(8258.0, -7294.0), (8238.0, -7288.0), (8218.0, -7282.0),
                                           (8296.0, -7312.0), (8314.0, -7326.0), (8286.0, -7245.0), (8262.0, -7232.0)]):
                _safe_bollard(sc, (bx, bz), yaw=bi * 0.6)
            _safe_planter(sc, (8282.0, -7222.0), seed=41)
            _safe_planter(sc, (8302.0, -7244.0), seed=42)
            _safe_planter(sc, (8234.0, -7264.0), seed=43)
            if _point_safe(sc, 8204.0, -7228.0, clear_r=2.0, min_gy=135.0):
                try:
                    furniture_de.add_deutsche_post_box(sc, (8204.0, -7228.0), yaw=0.4)
                except Exception as exc:
                    print(f"[KS-012] postbox se skip: {exc}")
            add_grass_verge_hedges(sc, [(8196.0, -7264.0), (8212.0, -7272.0), (8228.0, -7280.0)], seed=401)
            add_grass_verge_hedges(sc, [(8306.0, -7272.0), (8318.0, -7282.0), (8328.0, -7292.0)], seed=402)
            _safe_lamp_row(sc, [(8254.0, -7284.0), (8224.0, -7270.0), (8274.0, -7242.0), (8304.0, -7266.0),
                                (8292.0, -7210.0), (8240.0, -7196.0)], spacing=36.0, height=8.0)

            # Lush native linden/oak/birch avenue along Hafenstrasse & SE quay (target ~32)
            tp.add_avenue([(8296.0, -7344.0), (8290.0, -7332.0), (8284.0, -7320.0), (8278.0, -7308.0),
                           (8268.0, -7296.0), (8252.0, -7288.0), (8236.0, -7278.0), (8220.0, -7266.0)], "linden", 1.06)
            tp.add_avenue([(8322.0, -7352.0), (8332.0, -7340.0), (8338.0, -7326.0), (8328.0, -7314.0),
                           (8316.0, -7302.0), (8300.0, -7292.0)], "linden", 1.04)
            tp.add_avenue([(8204.0, -7260.0), (8210.0, -7246.0), (8214.0, -7232.0), (8216.0, -7218.0),
                           (8212.0, -7204.0), (8206.0, -7192.0), (8222.0, -7186.0)], "linden", 1.04)
            tp.add_avenue([(8246.0, -7224.0), (8260.0, -7212.0), (8278.0, -7222.0), (8292.0, -7234.0),
                           (8302.0, -7248.0), (8314.0, -7258.0)], "linden", 1.02)
            tp.add_avenue([(8254.0, -7180.0), (8274.0, -7164.0), (8292.0, -7176.0), (8310.0, -7186.0)], "linden", 1.02)
            tp.fill_area(8182, 8342, -7368, -7158, 33, seed=4202, step=7.2)
            # Cycle 3: extra SE quay & riverside linden/oak/birch rows
            for tx, tz, tsp, tsc in (
                (8188.0, -7350.0, "linden", 1.03), (8198.0, -7356.0, "oak", 1.00),
                (8214.0, -7360.0, "linden", 1.04), (8230.0, -7368.0, "birch", 0.98),
                (8236.0, -7358.0, "linden", 1.03), (8246.0, -7364.0, "oak", 1.00),
                (8256.0, -7370.0, "linden", 1.04), (8266.0, -7374.0, "birch", 0.98),
                (8190.0, -7346.0, "linden", 1.02),
            ):
                tp.add(tx, tz, species=tsp, scale=tsc, min_sep=6.9)
            print(f"[KS-012] se native trees={tp.count}", flush=True)

        glb = _glb_path(eid)
        print(f"[KS-012] Exporting {glb} ...", flush=True)
        ok, rep = sc.build_and_verify(glb, max_mib=3.45, raise_on_fail=False)
        n_trees = len(rep.get("tree_instances", []))
        total_trees += n_trees
        print(f"[KS-012] {eid}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('triangles') or rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation_m')} sink={rep.get('wheel_sink_m')} cw={rep.get('wavy_curb_ok')} trees={n_trees} routes={route_counts}", flush=True)
        if not ok:
            print(f"[KS-012] WARNING: {eid}: {rep.get('issues') or rep.get('errors')}", flush=True)
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep,
            "extra_masks": extra_masks,
        })

    print(f"[KS-012] Total native trees requested={total_trees}. Registering all 4 sub-block scenes atomically...", flush=True)
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    print("[KS-012] Registration result:", {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded", "registered_ids")} if isinstance(res, dict) else res, flush=True)


if __name__ == "__main__":
    build_all()
