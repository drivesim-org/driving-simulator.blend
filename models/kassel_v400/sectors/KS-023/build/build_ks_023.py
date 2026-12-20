#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-023 -- Loewenburg & Bergpark West (Tier 1 Hero UNESCO World Heritage)
Cycle 1 Builder (v2, fixed terrain sampler, winding, welding & groundAnchor):
  Builds 4 strictly disjoint logical sub-block GLBs (<= 3.45 MiB each):
  1. ks023_loewenburg_hero.glb       -- Loewenburg romantic medieval-revival tuffstone castle:
                                        restored tall square Bergfried keep with steep slate spire,
                                        L-shaped Palas halls, Gothic tracery chapel + ridge flèche,
                                        twin-tower gatehouse, arched bridge & dry moat, crenellated
                                        curtain walls, round corner bastion towers, cobbled courtyard.
  2. ks023_aqueduct_waterfall.glb    -- Roman Aquaedukt arcade (9 tall semicircular arches),
                                        Steinhoefel Wasserfall cascading rock terrace, Teufelsbruecke
                                        stone arch bridge, Plutogrotte vaulted grotto, Cestiuspyramide,
                                        Grabmal des Vergil, Eremitage des Sokrates, paths & trees.
  3. ks023_bergpark_west.glb         -- Western meadow & forested ridge: OSM footpaths, mossy
                                        sandstone boundary walls, organic hedges, benches, lamps,
                                        and dense native tree_oak/linden/conifer groves.
  4. ks023_apolloberg_midpark.glb    -- Central knoll with Apollotempel circular colonnade
                                        rotunda, Neuer Burgweg scenic avenue, hedges, benches,
                                        lamps, trees.

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py / drivesim-run blender.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-023"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"
for _p in (
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from baunatal_core_fsb_utils import FSBSurfaceSampler
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

TILES = [(400, 385), (400, 386), (400, 387), (401, 385), (401, 386), (401, 387)]
SECTOR_BBOX = [0.0, 600.0, -7100.0, -6400.0]
SUPERSEDES = ["kassel_loewenburg_bergpark"]

OSM_PATH = os.path.join(SECTOR_DIR, "refs", "osm_ground_truth.json")
OSM = json.load(open(OSM_PATH, "r", encoding="utf-8"))


# ==============================================================================
# Material registration & scene construction
# ==============================================================================

def register_custom_mats(sc: MapScene):
    mb = sc.mat_bank
    # --- Cycle 6: Warm buff/taupe limestone-tuff for Loewenburg (subtle warmth, not orange), weathered grey-buff basalt, blue-white water ---
    pbr_recipes = {
        # Loewenburg walls: warm buff/taupe weathered Habichtswald limestone-tuff
        "LoewTuffWallDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (1.07, 1.02, 0.93),
            "roughness": 0.92, "metallic": 0.0, "nor_strength": 0.98, "max_dim": 512,
        },
        # Mid-tone warm buff-taupe tuff for outer curtain walls, bastions & retaining terraces
        "LoewTuffMidDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (1.08, 1.03, 0.94),
            "roughness": 0.91, "metallic": 0.0, "nor_strength": 0.94, "max_dim": 512,
        },
        # Dressed pale-buff sandstone trim for quoins, cornices, merlons, window surrounds
        "LoewTuffTrimDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (1.14, 1.09, 0.99),
            "roughness": 0.88, "metallic": 0.0, "nor_strength": 0.86, "max_dim": 512,
        },
        # Warm lit aged-tuff vaulted interior for Plutogrotte niches
        "LoewTuffVaultDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (0.98, 0.91, 0.82),
            "roughness": 0.91, "metallic": 0.0, "nor_strength": 0.88, "max_dim": 512,
        },
        # Weathered warm-grey/buff tuff retaining wall around SW moat approach
        "ParkWallTuffDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (1.06, 1.01, 0.93),
            "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.94, "max_dim": 256,
        },
        # Dark weathered slate roof for Palas & Chapel
        "LoewRoofSlateDE": {
            "diff": "roof_slates_02_diff.jpg",
            "nor": "roof_slates_02_nor.jpg",
            "rough": None,
            "tint": (0.42, 0.41, 0.43),  # Cycle 8 lift weathered slate so south roof plane reads blue-grey not black
            "roughness": 0.72, "metallic": 0.05, "nor_strength": 0.88, "max_dim": 512,
        },
        # Cycle 5/6: Weathered grey-buff Habichtswald basalt-tuff ashlar for Aquaedukt & Teufelsbruecke
        "AqueductStoneDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (1.07, 1.05, 1.01),
            "roughness": 0.92, "metallic": 0.0, "nor_strength": 0.96, "max_dim": 512,
        },
        # Cycle 5: Mid grey-buff tonal variation ashlar (alternating bays & upper plinth courses)
        "AqueductStoneMidDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (0.90, 0.89, 0.87),
            "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.96, "max_dim": 512,
        },
        # Cycle 5: Mossy weathered waterline basalt-tuff for pier footing bases
        "AqueductMossDE": {
            "diff": "concrete_layers_02_diff.jpg",
            "nor": "concrete_layers_02_nor.jpg",
            "rough": "concrete_layers_02_rough.jpg",
            "tint": (0.78, 0.90, 0.76),
            "roughness": 0.94, "metallic": 0.0, "nor_strength": 0.96, "max_dim": 512,
        },
        # Roman Aquaedukt arch intrados (receives ambient sky/bounce light cleanly, warm shaded stone)
        "AqueductIntradosDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (0.66, 0.64, 0.60),
            "roughness": 0.94, "metallic": 0.0, "nor_strength": 0.94, "max_dim": 512,
        },
        # Deep-contrast rough-tuff Teufelsbruecke arch intrados
        "TeufelIntradosDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (1.04, 0.99, 0.90),  # Cycle 9 lifted soffit bounce
            "roughness": 0.94, "metallic": 0.0, "nor_strength": 0.95, "max_dim": 512,
        },
        # Cycle 5: Red clay-tile roof & warm plaster for the red-roofed Kavalierhaus / gate lodge at Loewenburg foot
        "KarClayRoofDE": {
            "diff": "clay_roof_tiles_02_diff.jpg",
            "nor": "clay_roof_tiles_02_nor.jpg",
            "rough": "clay_roof_tiles_02_rough.jpg",
            "tint": (0.90, 0.84, 0.80),
            "roughness": 0.86, "metallic": 0.0, "nor_strength": 0.90, "max_dim": 256,
        },
        "KarPlasterDE": {
            "diff": "painted_plaster_wall_diff.jpg",
            "nor": "painted_plaster_wall_nor.jpg",
            "rough": "painted_plaster_wall_rough.jpg",
            "tint": (0.92, 0.88, 0.82),
            "roughness": 0.90, "metallic": 0.0, "nor_strength": 0.72, "max_dim": 256,
        },
        # Cycle 4/5: Cool weathered grey-ochre basalt rock formations (NOT chocolate brown boxes!)
        "RockGorgeDE": {
            "diff": "concrete_wall_006_diff.jpg",
            "nor": "concrete_wall_006_nor.jpg",
            "rough": "concrete_wall_006_rough.jpg",
            "tint": (1.63, 1.75, 1.89),  # Cycle 9 lift for shaded gorge faces   # Cycle 5 lift: sunlit cool weathered grey basalt (~RGB 0.50,0.48,0.45 sRGB)
            "roughness": 0.92, "metallic": 0.0, "nor_strength": 1.0, "max_dim": 512,
        },
        "RockGorgeLightDE": {
            "diff": "concrete_layers_02_diff.jpg",
            "nor": "concrete_layers_02_nor.jpg",
            "rough": "concrete_layers_02_rough.jpg",
            "tint": (1.29, 1.25, 1.18),   # sunlit weathered grey-ochre basalt (Cycle 9 lift)
            "roughness": 0.90, "metallic": 0.0, "nor_strength": 0.96, "max_dim": 512,
        },
        "RockBasaltDarkDE": {
            "diff": "concrete_wall_006_diff.jpg",
            "nor": "concrete_wall_006_nor.jpg",
            "rough": "concrete_wall_006_rough.jpg",
            "tint": (1.37, 1.47, 1.58),  # Cycle 9 lift: cool wet basalt riverbed & splash shelves
            "roughness": 0.86, "metallic": 0.0, "nor_strength": 1.0, "max_dim": 512,
        },
        "RockMossBasaltDE": {
            "diff": "concrete_layers_02_diff.jpg",
            "nor": "concrete_layers_02_nor.jpg",
            "rough": "concrete_layers_02_rough.jpg",
            "tint": (0.98, 1.13, 0.90),   # Cycle 9 lifted mossy cool-grey basalt
            "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.94, "max_dim": 512,
        },
        # Historic mossy park sandstone wall
        "ParkWallMossDE": {
            "diff": "sandstone_blocks_05_diff.jpg",
            "nor": "sandstone_blocks_05_nor.jpg",
            "rough": "sandstone_blocks_05_rough.jpg",
            "tint": (0.44, 0.48, 0.39),
            "roughness": 0.93, "metallic": 0.0, "nor_strength": 0.90, "max_dim": 256,
        },
    }
    mb._tex_specs.update(pbr_recipes)

    mats = [
        ("LoewTuffDarkDE",   (0.042, 0.038, 0.033), 0.95, 0.0, 0.12), # deep recess / shadowed niche
        ("LoewTuffShadowDE", (0.125, 0.110, 0.095), 0.94, 0.0, 0.14), # machicolation / under-arch (lifted warm shadow)
        ("PlutoDoorwayDE",   (0.175, 0.155, 0.135), 0.92, 0.0, 0.12), # Plutogrotte inner doorway recess (legible warm stone)
        ("LoewSlateDarkDE",  (0.058, 0.066, 0.080), 0.66, 0.05, 0.30), # Cycle 8 lifted dark weathered slate spire
        ("LoewSlateRidgeDE", (0.070, 0.078, 0.090), 0.62, 0.08, 0.34), # slate ridge caps / finials
        ("LoewSlateWeatherDE",(0.110, 0.118, 0.130), 0.76, 0.03, 0.26), # weathered lighter slate stringcourses
        ("LoewGoldFinialDE", (0.520, 0.380, 0.090), 0.36, 0.68, 0.50), # gilded finial / weathervane
        ("LoewWindowGlowDE", (0.044, 0.040, 0.032), 0.35, 0.05, 0.35), # leaded stained-glass fill
        ("LoewHeraldRedDE",  (0.360, 0.032, 0.028), 0.84, 0.0, 0.18),  # Hessian heraldic banner red
        ("LoewHeraldWhiteDE",(0.640, 0.610, 0.550), 0.86, 0.0, 0.18),  # banner white
        ("AqueductStoneDK",  (0.120, 0.128, 0.140), 0.94, 0.0, 0.16),  # weathered cool grey-buff tuff dark (specus / shadowed base)
        ("RockWetDarkDE",    (0.31, 0.325, 0.345), 0.40, 0.04, 0.58),  # Cycle 9 lifted wet cool-grey basalt ledges
        ("WaterFallDE",      (0.58, 0.72, 0.82), 0.16, 0.04, 0.58),   # cascading blue-white water sheet
        ("WaterFallFrothDE", (0.86, 0.92, 0.95), 0.28, 0.03, 0.52),   # white froth crests & foam arcs
        ("WaterFallBlueDE",  (0.34, 0.56, 0.70), 0.12, 0.06, 0.68),   # deeper blue-teal water flow
        ("WaterSplashDE",    (0.86, 0.92, 0.95), 0.28, 0.03, 0.50),   # froth foam accent
        ("WaterMistDE",      (0.72, 0.80, 0.84), 0.86, 0.00, 0.22),   # soft pale mist accent
        ("WaterPoolDE",      (0.045, 0.135, 0.165), 0.06, 0.08, 0.80), # cool blue-green plunge pool
        ("ParkGravelDE",     (0.175, 0.152, 0.122), 0.94, 0.0, 0.14), # historic park gravel path
        ("TravertineLightDE",(0.395, 0.360, 0.305), 0.86, 0.0, 0.22), # Cestius/Vergil/Apollo stone
        ("TravertineWarmDE", (0.340, 0.310, 0.265), 0.88, 0.0, 0.20), # weathered Roman travertine bands
        ("DarkIronDE",       (0.024, 0.026, 0.030), 0.46, 0.70, 0.30), # iron gates / portcullis
        ("ValleyPlasterDE",  (0.95, 0.84, 0.68), 0.90, 0.0, 0.22), # sunlit pale valley-house plaster (distant c01 roofs)
    ]
    for name, rgb, rough, metal, spec in mats:
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)


def make_scene(name: str, anchor_xz, radius: float) -> MapScene:
    """Create a MapScene with an UNCLAMPED sector-wide FSB sampler so terrain queries are exact everywhere."""
    sc = MapScene(name=name, tiles=TILES, anchor_xz=anchor_xz, radius=radius)
    register_custom_mats(sc)
    sc.fsb = FSBSurfaceSampler(TILES, sc.anchor_x, sc.anchor_z, roi=None, cell_size=4.0)
    return sc


# ==============================================================================
# Low-level world-space mesh helpers (robust outward winding + UVs)
# ==============================================================================

def _pt_l(sc: MapScene, wx: float, wy: float, wz: float):
    return sc.to_local(wx, wy, wz)


def _loc_dir(dx: float, dy: float, dz: float):
    return (dx, -dz, dy)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def add_quad_out(sc: MapScene, p0, p1, p2, p3, mat: str, out_w, uv_scale=None, smooth=False):
    """World-space quad whose normal is guaranteed to face `out_w` (world direction vector)."""
    a = _pt_l(sc, *p0)
    b = _pt_l(sc, *p1)
    c = _pt_l(sc, *p2)
    d = _pt_l(sc, *p3)
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = _cross(e1, e2)
    ol = _loc_dir(*out_w)
    if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
        b, d = d, b
    sc.mesh.add_quad_auto_uv(a, b, c, d, mat, uv_scale=uv_scale, smooth=smooth, force_up=False)


def add_tri_out(sc: MapScene, p0, p1, p2, mat: str, out_w, smooth=False):
    """World-space triangle whose normal is guaranteed to face `out_w`."""
    a = _pt_l(sc, *p0)
    b = _pt_l(sc, *p1)
    c = _pt_l(sc, *p2)
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = _cross(e1, e2)
    ol = _loc_dir(*out_w)
    if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] < 0.0:
        b, c = c, b
    l1 = math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2) / 2.0
    l2 = math.sqrt((c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2 + (c[2] - a[2]) ** 2) / 2.0
    sc.mesh.add_tri_world(a, b, c, mat, uvs=[(0.0, 0.0), (l1, 0.0), (0.0, l2)], smooth=smooth)


def add_box_w(sc: MapScene, cx: float, cz: float, w: float, d: float, y0: float, y1: float,
              mat: str, yaw_deg: float = 0.0, uv_scale=None, skip_bottom: bool = True):
    """Oriented world box with guaranteed outward side faces."""
    if y1 <= y0:
        return
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    hw, hd = w * 0.5, d * 0.5
    corners = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    wc = [(cx + lx * ca + lz * sa, cz - lx * sa + lz * ca) for (lx, lz) in corners]

    # Top & bottom
    p_top = [(x, y1, z) for (x, z) in wc]
    sc.mesh.add_quad_auto_uv(_pt_l(sc, *p_top[0]), _pt_l(sc, *p_top[1]),
                             _pt_l(sc, *p_top[2]), _pt_l(sc, *p_top[3]), mat,
                             uv_scale=uv_scale, force_up=True)
    if not skip_bottom:
        p_bot = [(x, y0, z) for (x, z) in wc]
        sc.mesh.add_quad_auto_uv(_pt_l(sc, *p_bot[0]), _pt_l(sc, *p_bot[1]),
                                 _pt_l(sc, *p_bot[2]), _pt_l(sc, *p_bot[3]), mat,
                                 uv_scale=uv_scale, force_up=False)

    # 4 side faces with explicit outward horizontal direction from box center
    for i in range(4):
        j = (i + 1) % 4
        (x0, z0), (x1, z1) = wc[i], wc[j]
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        out_w = (mx - cx, 0.0, mz - cz)
        if abs(out_w[0]) < 1e-6 and abs(out_w[2]) < 1e-6:
            out_w = (x0 - cx, 0.0, z0 - cz)
        add_quad_out(sc,
                     (x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0),
                     mat, out_w, uv_scale=uv_scale)


def add_prism_w(sc: MapScene, poly_xz, y_bot_fn, y_top_fn, mat: str,
                cap_top: bool = True, uv_scale=None, top_mat=None):
    """Extrude a world XZ polygon; outward normals guaranteed."""
    pts = [(float(p[0]), float(p[1])) for p in poly_xz]
    if len(pts) < 3:
        return
    area = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        area += x0 * z1 - x1 * z0
    # Need CCW in local XY => area_world < 0
    if area > 0.0:
        pts = list(reversed(pts))
    n = len(pts)
    bv = [_pt_l(sc, x, y_bot_fn(x, z), z) for (x, z) in pts]
    tv = [_pt_l(sc, x, y_top_fn(x, z), z) for (x, z) in pts]
    # centroid for outward check
    cwx = sum(p[0] for p in pts) / n
    cwz = sum(p[1] for p in pts) / n
    for i in range(n):
        j = (i + 1) % n
        # local normal cross
        e1 = (bv[j][0] - bv[i][0], bv[j][1] - bv[i][1], bv[j][2] - bv[i][2])
        e2 = (tv[j][0] - bv[i][0], tv[j][1] - bv[i][1], tv[j][2] - bv[i][2])
        nn = _cross(e1, e2)
        # desired outward: midpoint of edge minus polygon centroid in world (dx, 0, dz)
        wx0, wz0 = pts[i]
        wx1, wz1 = pts[j]
        out_w = (0.5 * (wx0 + wx1) - cwx, 0.0, 0.5 * (wz0 + wz1) - cwz)
        ol = _loc_dir(*out_w)
        if nn[0] * ol[0] + nn[1] * ol[1] + nn[2] * ol[2] < 0.0:
            sc.mesh.add_quad_auto_uv(tv[i], tv[j], bv[j], bv[i], mat, uv_scale=uv_scale)
        else:
            sc.mesh.add_quad_auto_uv(bv[i], bv[j], tv[j], tv[i], mat, uv_scale=uv_scale)
    if cap_top:
        cx = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        cy = y_top_fn(cx, cz)
        cm = top_mat or mat
        c_l = _pt_l(sc, cx, cy, cz)
        # Ensure +Z winding using cross check
        for i in range(n):
            j = (i + 1) % n
            e1 = (tv[i][0] - c_l[0], tv[i][1] - c_l[1], tv[i][2] - c_l[2])
            e2 = (tv[j][0] - c_l[0], tv[j][1] - c_l[1], tv[j][2] - c_l[2])
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            l1 = math.sqrt(e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2) / 2.0
            l2 = math.sqrt(e2[0] ** 2 + e2[1] ** 2 + e2[2] ** 2) / 2.0
            if nz >= 0.0:
                sc.mesh.add_tri_world(c_l, tv[i], tv[j], cm, uvs=[(0.5, 0.5), (l1, 0.0), (0.0, l2)])
            else:
                sc.mesh.add_tri_world(c_l, tv[j], tv[i], cm, uvs=[(0.5, 0.5), (l2, 0.0), (0.0, l1)])


def add_cylinder_w(sc: MapScene, cx: float, cz: float, y0: float, y1: float, radius: float,
                   mat: str, segs: int = 18, cap_top: bool = True, cap_bottom: bool = False):
    pb = _pt_l(sc, cx, y0, cz)
    sc.mesh.add_cylinder_world(pb[0], pb[1], pb[2], pb[2] + (y1 - y0), radius, mat, segs=segs,
                               cap_top=cap_top, cap_bottom=cap_bottom)


def add_crenellated_wall_w(sc: MapScene, p0_xz, p1_xz, wall_h: float, thickness: float,
                           mat_wall: str = "stone_wall_de", mat_trim: str = "LoewTuffTrimDE",
                           mat_dark: str = "LoewTuffShadowDE",
                           merlon_w: float = 1.05, gap_w: float = 0.85, merlon_h: float = 1.05,
                           skirt: float = 2.8, base_lift: float = 0.0, machicolation: bool = False,
                           low_wall: bool = False):
    """Crenellated curtain wall (or low park stone wall) from p0_xz to p1_xz with buried skirt."""
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    nseg = max(1, int(round(L / 12.0)))
    for s in range(nseg):
        t0, t1 = s / nseg, (s + 1) / nseg
        ax, az = x0 + dx * t0, z0 + dz * t0
        bx, bz = x0 + dx * t1, z0 + dz * t1
        g0, g1 = sc.ground_y(ax, az), sc.ground_y(bx, bz)
        gmin = min(g0, g1)
        y_base = gmin - skirt
        y_top = max(g0, g1) + wall_h + base_lift
        hw = thickness * 0.5
        seg_len = math.hypot(bx - ax, bz - az)
        c = [
            (ax + nx * hw, az + nz * hw),
            (bx + nx * hw, bz + nz * hw),
            (bx - nx * hw, bz - nz * hw),
            (ax - nx * hw, az - nz * hw),
        ]
        add_prism_w(sc, c, lambda x, z: y_base, lambda x, z: y_top, mat_wall, cap_top=True)
        # Stone coping course
        add_prism_w(
            sc,
            [
                (ax + nx * (hw + 0.07), az + nz * (hw + 0.07)),
                (bx + nx * (hw + 0.07), bz + nz * (hw + 0.07)),
                (bx - nx * (hw + 0.07), bz - nz * (hw + 0.07)),
                (ax - nx * (hw + 0.07), az - nz * (hw + 0.07)),
            ],
            lambda x, z: y_top - 0.12,
            lambda x, z: y_top + 0.10,
            mat_trim,
            cap_top=True,
        )
        if machicolation:
            bay_yaw = math.degrees(math.atan2(-uz, ux))
            for sgn in (1.0, -1.0):
                # Overhanging machicolation parapet gallery on both faces
                add_prism_w(
                    sc,
                    [
                        (ax + nx * sgn * (hw + 0.44), az + nz * sgn * (hw + 0.44)),
                        (bx + nx * sgn * (hw + 0.44), bz + nz * sgn * (hw + 0.44)),
                        (bx + nx * sgn * (hw - 0.02), bz + nz * sgn * (hw - 0.02)),
                        (ax + nx * sgn * (hw - 0.02), az + nz * sgn * (hw - 0.02)),
                    ],
                    lambda x, z: y_top - 0.96,
                    lambda x, z: y_top - 0.68,
                    mat_dark,
                    cap_top=False,
                )
            # Rhythmic protruding machicolation corbel brackets
            n_corb = max(1, int(round(seg_len / 1.65)))
            for c_i in range(n_corb):
                tc = (c_i + 0.5) / n_corb
                cx_c = ax + (bx - ax) * tc
                cz_c = az + (bz - az) * tc
                for sgn in (1.0, -1.0):
                    add_box_w(
                        sc,
                        cx_c + nx * sgn * (hw + 0.26),
                        cz_c + nz * sgn * (hw + 0.26),
                        0.36, 0.58, y_top - 1.44, y_top - 0.94,
                        mat_trim, yaw_deg=bay_yaw,
                    )
        if low_wall:
            continue
        step = merlon_w + gap_w
        n_m = max(1, int(round(seg_len / step)))
        mw = min(merlon_w, (seg_len / n_m) * 0.58)
        for m in range(n_m):
            tm = (m + 0.5) / n_m
            mx, mz = ax + (bx - ax) * tm, az + (bz - az) * tm
            mc = [
                (mx - ux * mw * 0.5 + nx * hw, mz - uz * mw * 0.5 + nz * hw),
                (mx + ux * mw * 0.5 + nx * hw, mz + uz * mw * 0.5 + nz * hw),
                (mx + ux * mw * 0.5 - nx * hw, mz + uz * mw * 0.5 - nz * hw),
                (mx - ux * mw * 0.5 - nx * hw, mz - uz * mw * 0.5 - nz * hw),
            ]
            add_prism_w(
                sc, mc,
                lambda x, z, yt=y_top: yt + 0.08,
                lambda x, z, yt=y_top: yt + merlon_h,
                mat_wall, cap_top=True,
            )


def add_gable_roof_w(sc: MapScene, cx: float, cz: float, w: float, d: float,
                     y_eave: float, rise: float, ridge_axis: str = "x",
                     mat_roof: str = "LoewRoofSlateDE", mat_wall: str = "LoewTuffWallDE",
                     y_gable_base: float | None = None, overhang: float = 0.40, yaw_deg: float = 0.0):
    """Gabled roof + gable-end triangles with outward winding."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def L2W(lx, lz):
        return (cx + lx * ca + lz * sa, cz - lx * sa + lz * ca)

    yg = y_eave - 0.05 if y_gable_base is None else y_gable_base
    hw, hd = w * 0.5, d * 0.5
    oh = overhang
    yR = y_eave + rise
    if ridge_axis == "x":
        # +lz slope (out = +lz, +up)
        p_bl = L2W(-hw - oh, hd + oh); p_br = L2W(hw + oh, hd + oh)
        p_tr = L2W(hw + oh, 0.0); p_tl = L2W(-hw - oh, 0.0)
        add_quad_out(sc, (p_bl[0], y_eave, p_bl[1]), (p_br[0], y_eave, p_br[1]),
                     (p_tr[0], yR, p_tr[1]), (p_tl[0], yR, p_tl[1]), mat_roof, (sa, 0.80, ca))
        # -lz slope
        p_fr_l = L2W(-hw - oh, -hd - oh); p_fr_r = L2W(hw + oh, -hd - oh)
        p_tl2 = L2W(-hw - oh, 0.0); p_tr2 = L2W(hw + oh, 0.0)
        add_quad_out(sc, (p_tl2[0], yR, p_tl2[1]), (p_tr2[0], yR, p_tr2[1]),
                     (p_fr_r[0], y_eave, p_fr_r[1]), (p_fr_l[0], y_eave, p_fr_l[1]),
                     mat_roof, (-sa, 0.80, -ca))
        # Gable ends at +/- lx
        gL0 = L2W(-hw, hd); gL1 = L2W(-hw, -hd); gLt = L2W(-hw, 0.0)
        add_tri_out(sc, (gL0[0], yg, gL0[1]), (gL1[0], yg, gL1[1]), (gLt[0], yR, gLt[1]), mat_wall, (-ca, 0.0, sa))
        gR0 = L2W(hw, hd); gR1 = L2W(hw, -hd); gRt = L2W(hw, 0.0)
        add_tri_out(sc, (gR1[0], yg, gR1[1]), (gR0[0], yg, gR0[1]), (gRt[0], yR, gRt[1]), mat_wall, (ca, 0.0, -sa))
        # Ridge cap bar
        rL = L2W(-hw - oh, 0.0); rR = L2W(hw + oh, 0.0)
        rm_x, rm_z = (rL[0] + rR[0]) * 0.5, (rL[1] + rR[1]) * 0.5
        add_box_w(sc, rm_x, rm_z, w + 2 * oh, 0.28, yR - 0.06, yR + 0.12, "LoewSlateRidgeDE", yaw_deg=yaw_deg)
    else:
        # ridge along local lz; slopes face +/-lx
        p_s = L2W(0.0, hd + oh); p_n = L2W(0.0, -hd - oh)
        p_sl_l = L2W(-hw - oh, hd + oh); p_sl_r = L2W(hw + oh, hd + oh)
        p_nl_l = L2W(-hw - oh, -hd - oh); p_nl_r = L2W(hw + oh, -hd - oh)
        # +lx slope
        add_quad_out(sc, (p_s[0], yR, p_s[1]), (p_n[0], yR, p_n[1]),
                     (p_nl_r[0], y_eave, p_nl_r[1]), (p_sl_r[0], y_eave, p_sl_r[1]),
                     mat_roof, (ca, 0.80, -sa))
        # -lx slope
        add_quad_out(sc, (p_n[0], yR, p_n[1]), (p_s[0], yR, p_s[1]),
                     (p_sl_l[0], y_eave, p_sl_l[1]), (p_nl_l[0], y_eave, p_nl_l[1]),
                     mat_roof, (-ca, 0.80, sa))
        # Gable ends at +/- lz
        gS0 = L2W(-hw, hd); gS1 = L2W(hw, hd); gSt = L2W(0.0, hd)
        add_tri_out(sc, (gS0[0], yg, gS0[1]), (gS1[0], yg, gS1[1]), (gSt[0], yR, gSt[1]), mat_wall, (sa, 0.0, ca))
        gN0 = L2W(-hw, -hd); gN1 = L2W(hw, -hd); gNt = L2W(0.0, -hd)
        add_tri_out(sc, (gN1[0], yg, gN1[1]), (gN0[0], yg, gN0[1]), (gNt[0], yR, gNt[1]), mat_wall, (-sa, 0.0, -ca))
        rN = L2W(0.0, -hd - oh); rS = L2W(0.0, hd + oh)
        rm_x, rm_z = (rN[0] + rS[0]) * 0.5, (rN[1] + rS[1]) * 0.5
        add_box_w(sc, rm_x, rm_z, 0.28, d + 2 * oh, yR - 0.06, yR + 0.12, "LoewSlateRidgeDE", yaw_deg=yaw_deg)


def add_pyramid_spire_w(sc: MapScene, cx: float, cz: float, rx: float, rz: float,
                        y_base: float, y_apex: float, mat: str, yaw_deg: float = 0.0,
                        finial_top: bool = True, mat_finial: str = "LoewGoldFinialDE"):
    """4-sided steep pyramidal spire with welded gilded finial (single connected component)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    corners = [(-rx, -rz), (rx, -rz), (rx, rz), (-rx, rz)]
    wc = [(cx + lx * ca + lz * sa, cz - lx * sa + lz * ca) for (lx, lz) in corners]
    apex = (cx, y_apex, cz)
    for i in range(4):
        j = (i + 1) % 4
        x0, z0 = wc[i]
        x1, z1 = wc[j]
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        add_tri_out(sc, (x0, y_base, z0), (x1, y_base, z1), apex, mat, (mx - cx, 0.8 * (y_apex - y_base), mz - cz))
    if finial_top:
        # Pole bottom at exact apex -> welded with spire apex; ball bottom center at pole top -> welded
        p_b = _pt_l(sc, cx, y_apex, cz)
        p_t = _pt_l(sc, cx, y_apex + 2.05, cz)
        sc.mesh.add_cylinder_world(p_b[0], p_b[1], p_b[2], p_t[2], 0.06, mat_finial,
                                   segs=8, cap_top=True, cap_bottom=True)
        b_b = _pt_l(sc, cx, y_apex + 2.05, cz)
        b_t = _pt_l(sc, cx, y_apex + 2.60, cz)
        sc.mesh.add_cylinder_world(b_b[0], b_b[1], b_b[2], b_t[2], 0.23, mat_finial,
                                   segs=10, cap_top=True, cap_bottom=True)


def add_cone_roof_w(sc: MapScene, cx: float, cz: float, radius: float, y_base: float,
                    height: float, mat: str, segs: int = 16, finial: bool = True):
    """Smooth conical slate tower roof with welded gilded finial."""
    ring = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        wx = cx + math.cos(ang) * radius
        wz = cz + math.sin(ang) * radius
        ring.append((sc.mesh.add_vert(*_pt_l(sc, wx, y_base, wz)), wx, wz))
    apex_l = _pt_l(sc, cx, y_base + height, cz)
    apex_idx = sc.mesh.add_vert(*apex_l)
    circ = 2.0 * math.pi * radius / 2.0
    for i in range(segs):
        j = (i + 1) % segs
        vi, wxi, wzi = ring[i]
        vj, wxj, wzj = ring[j]
        # local verts for winding check
        li = sc.mesh.verts[vi]
        lj = sc.mesh.verts[vj]
        e1 = (lj[0] - li[0], lj[1] - li[1], lj[2] - li[2])
        e2 = (apex_l[0] - li[0], apex_l[1] - li[1], apex_l[2] - li[2])
        n = _cross(e1, e2)
        out_w = (0.5 * (wxi + wxj) - cx, 0.5 * height, 0.5 * (wzi + wzj) - cz)
        ol = _loc_dir(*out_w)
        u0 = circ * i / segs
        u1 = circ * (i + 1) / segs
        uvs = [(u0, 0.0), (u1, 0.0), ((u0 + u1) * 0.5, height / 2.0)]
        if n[0] * ol[0] + n[1] * ol[1] + n[2] * ol[2] >= 0.0:
            sc.mesh.add_face((vi, vj, apex_idx), mat, uvs=uvs, smooth=True)
        else:
            sc.mesh.add_face((vj, vi, apex_idx), mat, uvs=[uvs[1], uvs[0], uvs[2]], smooth=True)
    if finial:
        p_b = _pt_l(sc, cx, y_base + height, cz)
        p_t = _pt_l(sc, cx, y_base + height + 1.45, cz)
        sc.mesh.add_cylinder_world(p_b[0], p_b[1], p_b[2], p_t[2], 0.055, "LoewGoldFinialDE",
                                   segs=8, cap_top=True, cap_bottom=True)
        b_b = _pt_l(sc, cx, y_base + height + 1.45, cz)
        b_t = _pt_l(sc, cx, y_base + height + 1.95, cz)
        sc.mesh.add_cylinder_world(b_b[0], b_b[1], b_b[2], b_t[2], 0.21, "LoewGoldFinialDE",
                                   segs=10, cap_top=True, cap_bottom=True)


def add_round_tower_w(sc: MapScene, cx: float, cz: float, radius: float, y_top: float,
                      roof_h: float = 0.0, mat_wall: str = "LoewTuffWallDE",
                      mat_trim: str = "LoewTuffTrimDE", mat_roof: str = "LoewRoofSlateDE",
                      skirt: float = 3.2, segs: int = 16, slit_windows: int = 3,
                      corbel: bool = True, finial: bool = True):
    gy = sc.ground_y(cx, cz)
    y_bot = gy - skirt
    add_cylinder_w(sc, cx, cz, y_bot, y_top, radius, mat_wall, segs=segs, cap_top=True)
    if corbel:
        add_cylinder_w(sc, cx, cz, y_top - 0.55, y_top - 0.10, radius + 0.34, mat_trim, segs=segs, cap_top=True)
        add_cylinder_w(sc, cx, cz, y_top - 0.10, y_top + 0.22, radius + 0.42, mat_trim, segs=segs, cap_top=True)
    if roof_h > 0.05:
        # radius +0.48 vs corbel top +0.42 (0.06 < 0.15 weld cell) => cone welded to corbel
        add_cone_roof_w(sc, cx, cz, radius + 0.48, y_top + 0.22, roof_h, mat_roof, segs=segs, finial=finial)
    for i in range(slit_windows):
        ang = math.radians(35 + i * (360.0 / max(1, slit_windows)))
        wx = cx + math.cos(ang) * (radius + 0.04)
        wz = cz + math.sin(ang) * (radius + 0.04)
        yaw = math.degrees(math.atan2(-math.sin(ang), math.cos(ang)))
        add_box_w(sc, wx, wz, 0.14, 0.62, y_top - 3.8, y_top - 1.3, "LoewTuffDarkDE", yaw_deg=yaw, skip_bottom=True)


def add_gothic_cross_finial_w(sc: MapScene, cx: float, cz: float, y_base: float, height: float,
                              yaw_deg: float = 0.0, mat: str = "LoewTuffTrimDE"):
    """Carved stone Gothic gable cross-finial / ridge fleuron welded at gable apex."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # Central square pier + short cross arm + stepped base
    add_box_w(sc, cx, cz, 0.34, 0.34, y_base - 0.15, y_base + 0.42, mat, yaw_deg=yaw_deg)
    add_box_w(sc, cx, cz, 0.20, 0.20, y_base + 0.42, y_base + height, mat, yaw_deg=yaw_deg)
    add_box_w(sc, cx, cz, 0.86, 0.18, y_base + height * 0.62, y_base + height * 0.62 + 0.20, mat, yaw_deg=yaw_deg)
    add_box_w(sc, cx, cz, 0.30, 0.30, y_base + height + 0.08, y_base + height + 0.36, "LoewSlateRidgeDE", yaw_deg=yaw_deg)


def add_gothic_hood_mold_w(sc: MapScene, cx: float, cz: float, y_top: float, width: float,
                           yaw_deg: float = 0.0, height: float = 0.72, mat: str = "LoewTuffTrimDE",
                           thickness: float = 0.24):
    """Protruding carved stone pointed gablet / hood mold with crocket cap & inner dark tympanum."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = sa, ca
    tx, tz = ca, -sa
    hw = width * 0.5
    # Outer stone gablet triangle (proud of dormer/roof face)
    add_tri_out(
        sc,
        (cx - tx * hw + nx * (thickness + 0.10), y_top, cz - tz * hw + nz * (thickness + 0.10)),
        (cx + tx * hw + nx * (thickness + 0.10), y_top, cz + tz * hw + nz * (thickness + 0.10)),
        (cx + nx * (thickness + 0.10), y_top + height, cz + nz * (thickness + 0.10)),
        mat, (nx, 0.25, nz),
    )
    # Inner recessed dark tympanum triangle slightly inset
    add_tri_out(
        sc,
        (cx - tx * (hw * 0.66) + nx * (thickness + 0.14), y_top + 0.10, cz - tz * (hw * 0.66) + nz * (thickness + 0.14)),
        (cx + tx * (hw * 0.66) + nx * (thickness + 0.14), y_top + 0.10, cz + tz * (hw * 0.66) + nz * (thickness + 0.14)),
        (cx + nx * (thickness + 0.14), y_top + height * 0.74, cz + nz * (thickness + 0.14)),
        "LoewTuffShadowDE", (nx, 0.25, nz),
    )
    # Sloped left & right gablet stone coping strips
    slope_l = math.hypot(hw, height)
    ang_l = math.degrees(math.atan2(height, hw))
    # Left raking coping
    lx_m = cx - tx * (hw * 0.5) + nx * (thickness + 0.16)
    lz_m = cz - tz * (hw * 0.5) + nz * (thickness + 0.16)
    add_quad_out(
        sc,
        (cx - tx * hw + nx * (thickness + 0.14), y_top - 0.10, cz - tz * hw + nz * (thickness + 0.14)),
        (cx + nx * (thickness + 0.14) + tx * 0.10, y_top + height - 0.06, cz + nz * (thickness + 0.14) + tz * 0.10),
        (cx + nx * (thickness + 0.34) + tx * 0.10, y_top + height + 0.06, cz + nz * (thickness + 0.34) + tz * 0.10),
        (cx - tx * hw + nx * (thickness + 0.34), y_top + 0.04, cz - tz * hw + nz * (thickness + 0.34)),
        mat, (nx, 0.45, nz),
    )
    # Right raking coping
    add_quad_out(
        sc,
        (cx + tx * hw + nx * (thickness + 0.14), y_top - 0.10, cz + tz * hw + nz * (thickness + 0.14)),
        (cx - nx * (thickness + 0.34) - tx * 0.10, y_top + height + 0.06, cz - nz * (thickness + 0.34) - tz * 0.10),
        (cx - nx * (thickness + 0.14) - tx * 0.10, y_top + height - 0.06, cz - nz * (thickness + 0.14) - tz * 0.10),
        (cx + tx * hw + nx * (thickness + 0.34), y_top + 0.04, cz + tz * hw + nz * (thickness + 0.34)),
        mat, (nx, 0.45, nz),
    )
    # Apex crocket bud / finial
    add_box_w(sc, cx + nx * (thickness + 0.18), cz + nz * (thickness + 0.18),
              0.20, 0.24, y_top + height - 0.04, y_top + height + 0.32, "LoewSlateRidgeDE", yaw_deg=yaw_deg)


def add_gothic_window_w(sc: MapScene, cx: float, cz: float, y_bot: float, y_top: float,
                        width: float, yaw_deg: float, pointed: bool = True,
                        mullions: int = 2, depth: float = 0.22):
    """Deeply recessed Gothic / tracery window on a facade with stone surround, dark reveal, glass & mullions."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    nx, nz = sa, ca
    h = y_top - y_bot
    # Outer recessed reveal frame (dark)
    add_box_w(sc, cx, cz, width + 0.34, depth, y_bot - 0.12, y_top + 0.22, "LoewTuffDarkDE", yaw_deg=yaw_deg)
    # Glass panel slightly inset
    gx, gz = cx + nx * 0.05, cz + nz * 0.05
    add_box_w(sc, gx, gz, width, depth * 0.6, y_bot + 0.08, y_top - 0.12, "LoewWindowGlowDE", yaw_deg=yaw_deg)
    # Lighter stone tracery surround
    add_box_w(sc, cx + nx * 0.08, cz + nz * 0.08, width + 0.58, depth * 1.15, y_bot - 0.22, y_bot, "LoewTuffTrimDE", yaw_deg=yaw_deg)
    add_box_w(sc, cx - ca * (width * 0.5 + 0.10) + nx * 0.08, cz + sa * (width * 0.5 + 0.10) + nz * 0.08,
              0.24, depth * 1.1, y_bot - 0.18, y_top + 0.26, "LoewTuffTrimDE", yaw_deg=yaw_deg)
    add_box_w(sc, cx + ca * (width * 0.5 + 0.10) + nx * 0.08, cz - sa * (width * 0.5 + 0.10) + nz * 0.08,
              0.24, depth * 1.1, y_bot - 0.18, y_top + 0.26, "LoewTuffTrimDE", yaw_deg=yaw_deg)
    # Mullions
    for m in range(mullions):
        u = (m + 1.0) / (mullions + 1.0) - 0.5
        mx = cx + ca * (width * u) + nx * 0.11
        mz = cz - sa * (width * u) + nz * 0.11
        add_box_w(sc, mx, mz, 0.13, depth * 0.75, y_bot, y_top, "DarkMetalFrameDE", yaw_deg=yaw_deg)
    # Transoms
    for frac in ((0.45, 0.72) if h > 2.6 else (0.58,)):
        ty = y_bot + h * frac
        add_box_w(sc, cx + nx * 0.11, cz + nz * 0.11, width + 0.06, depth * 0.75, ty - 0.07, ty + 0.07,
                  "DarkMetalFrameDE", yaw_deg=yaw_deg)
    # Pointed Gothic hood molding
    if pointed:
        add_tri_out(
            sc,
            (cx - ca * (width * 0.5 + 0.22) + nx * 0.16, y_top + 0.20, cz + sa * (width * 0.5 + 0.22) + nz * 0.16),
            (cx + ca * (width * 0.5 + 0.22) + nx * 0.16, y_top + 0.20, cz - sa * (width * 0.5 + 0.22) + nz * 0.16),
            (cx + nx * 0.16, y_top + 0.20 + width * 0.48, cz + nz * 0.16),
            "LoewTuffTrimDE", (nx, 0.0, nz),
        )


# ==============================================================================
# SUB-BLOCK 1: LOEWENBURG CASTLE HERO
# ==============================================================================

def build_loewenburg_hero():
    # Cycle 5: radius 145m (was 95m) so effR=166.75m at 1.15x keeps the whole Loewenburg loaded from
    # sv_commons_06 (116.8m from anchor) and all surrounding meadow viewpoints (was culled at 109.25m!).
    sc = make_scene("ks023_loewenburg_hero", (490.0, -6536.0), 145.0)
    M_TUFF = "LoewTuffWallDE"
    M_TUFF_MID = "LoewTuffMidDE"
    M_TRIM = "LoewTuffTrimDE"
    M_DARK = "LoewTuffDarkDE"
    M_SHAD = "LoewTuffShadowDE"
    M_SLATE = "LoewRoofSlateDE"
    M_SPIRE = "LoewSlateDarkDE"

    # --- 1. Restored Tall Square Bergfried Keep (~(499, -6538.5)) ---
    kx, kz = 499.0, -6538.5
    kgy = sc.ground_y(kx, kz)
    k_hw = 5.6
    k_yb = kgy - 3.2
    k_yeave = kgy + 29.2
    add_box_w(sc, kx, kz, k_hw * 2, k_hw * 2, k_yb, k_yeave, M_TUFF, yaw_deg=4.0, skip_bottom=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_box_w(sc, kx + sx * (k_hw - 0.15), kz + sz * (k_hw - 0.15), 1.55, 1.55,
                      k_yb, k_yeave - 1.5, M_TRIM, yaw_deg=4.0)
    for yb in (kgy + 10.5, kgy + 20.0, k_yeave - 0.65):
        add_box_w(sc, kx, kz, k_hw * 2 + 0.30, k_hw * 2 + 0.30, yb, yb + 0.42, M_TRIM, yaw_deg=4.0)
    add_box_w(sc, kx, kz, k_hw * 2 + 1.35, k_hw * 2 + 1.35, k_yeave - 0.95, k_yeave - 0.30, M_SHAD, yaw_deg=4.0)
    add_box_w(sc, kx, kz, k_hw * 2 + 1.65, k_hw * 2 + 1.65, k_yeave - 0.30, k_yeave + 0.25, M_TRIM, yaw_deg=4.0)
    for side in range(4):
        ang = side * 90.0 + 4.0
        rad = math.radians(ang)
        cx_n, cz_n = math.sin(rad), math.cos(rad)
        tx_n, tz_n = math.cos(rad), -math.sin(rad)
        for m in (-2, -1, 0, 1, 2):
            off = m * 2.55
            mx = kx + cx_n * (k_hw + 0.68) + tx_n * off
            mz = kz + cz_n * (k_hw + 0.68) + tz_n * off
            add_box_w(sc, mx, mz, 2.55, 0.55, k_yeave + 0.25, k_yeave + 1.38, M_TUFF, yaw_deg=ang)
    # Steep slate spire + welded finial, base within 1m of keep box top (k_yeave)
    add_pyramid_spire_w(sc, kx, kz, k_hw + 0.35, k_hw + 0.35, k_yeave + 0.20, k_yeave + 14.3, M_SPIRE,
                        yaw_deg=4.0, finial_top=True)
    # Cycle 3: slate weathering stringcourse rings + 4 corner hip-rib trims + belfry lucarnes on keep spire
    sp_y0, sp_y1 = k_yeave + 0.20, k_yeave + 14.3
    sp_span = sp_y1 - sp_y0
    sp_hw0 = k_hw + 0.35
    for f_band in (0.22, 0.46, 0.68, 0.84):
        yb = sp_y0 + sp_span * f_band
        hwb = sp_hw0 * (1.0 - f_band) + 0.10
        add_box_w(sc, kx, kz, hwb * 2.0, hwb * 2.0, yb - 0.15, yb + 0.15,
                  "LoewSlateWeatherDE", yaw_deg=4.0)
    # 4 corner hip-ribs running from spire base corners toward apex
    rad_k = math.radians(4.0)
    cak, sak = math.cos(rad_k), math.sin(rad_k)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            bx = kx + (sx * (sp_hw0 + 0.04)) * cak + (sz * (sp_hw0 + 0.04)) * sak
            bz = kz - (sx * (sp_hw0 + 0.04)) * sak + (sz * (sp_hw0 + 0.04)) * cak
            add_quad_out(
                sc,
                (bx, sp_y0 + 0.05, bz),
                (kx + sx * 0.35, sp_y1 - sp_span * 0.25, kz + sz * 0.35),
                (kx + sx * 0.62 * cak + sz * 0.62 * sak, sp_y1 - sp_span * 0.25, kz - sx * 0.62 * sak + sz * 0.62 * cak),
                (bx + sx * 0.34 * cak + sz * 0.34 * sak, sp_y0 + 0.05, bz - sx * 0.34 * sak + sz * 0.34 * cak),
                "LoewSlateWeatherDE", (sx * cak + sz * sak, 0.35, -sx * sak + sz * cak),
            )
    # 4 small pointed belfry lucarnes on lower spire faces (gives rich East-facing keep silhouette)
    for side in range(4):
        ang = side * 90.0 + 4.0
        rad_l = math.radians(ang)
        nx_l, nz_l = math.sin(rad_l), math.cos(rad_l)
        tx_l, tz_l = math.cos(rad_l), -math.sin(rad_l)
        f_l = 0.30
        y_l = sp_y0 + sp_span * f_l
        hw_l = sp_hw0 * (1.0 - f_l)
        lx_c = kx + nx_l * (hw_l - 0.35)
        lz_c = kz + nz_l * (hw_l - 0.35)
        add_box_w(sc, lx_c, lz_c, 1.15, 0.95, y_l - 0.55, y_l + 0.95, "LoewSlateWeatherDE", yaw_deg=ang)
        add_box_w(sc, kx + nx_l * (hw_l + 0.08), kz + nz_l * (hw_l + 0.08), 0.62, 0.24, y_l - 0.20, y_l + 0.72,
                  "LoewTuffDarkDE", yaw_deg=ang)
        add_gothic_hood_mold_w(sc, kx + nx_l * (hw_l - 0.10), kz + nz_l * (hw_l - 0.10),
                               y_l + 0.88, 1.28, yaw_deg=ang, height=0.72, thickness=0.20)
        # Tiny gilded fleuron at lucarne gable peak
        add_box_w(sc, kx + nx_l * (hw_l + 0.10), kz + nz_l * (hw_l + 0.10), 0.10, 0.10,
                  y_l + 1.55, y_l + 2.15, "LoewGoldFinialDE", yaw_deg=ang)
    # Four slender corner bartizan pinnacles welded to keep box top
    for sx in (-1, 1):
        for sz in (-1, 1):
            bx_c = kx + sx * (k_hw + 0.35)
            bz_c = kz + sz * (k_hw + 0.35)
            add_cylinder_w(sc, bx_c, bz_c, k_yeave, k_yeave + 1.9, 0.52, M_TRIM, segs=8, cap_top=True)
            add_cone_roof_w(sc, bx_c, bz_c, 0.59, k_yeave + 1.9, 2.55, M_SPIRE, segs=8, finial=False)
    # Keep windows
    for side in range(4):
        ang = side * 90.0
        rad = math.radians(ang + 4.0)
        nx, nz = math.sin(rad), math.cos(rad)
        for (yy, wh, ww) in [(kgy + 15.8, 2.5, 1.15), (kgy + 22.0, 2.1, 1.05), (kgy + 6.0, 2.8, 1.35)]:
            wx = kx + nx * (k_hw + 0.06)
            wz = kz + nz * (k_hw + 0.06)
            add_gothic_window_w(sc, wx, wz, yy, yy + wh, ww, yaw_deg=ang + 4.0, pointed=True, mullions=1, depth=0.24)
    add_box_w(sc, kx - 2.1, kz + k_hw + 0.08, 2.4, 0.42, kgy, kgy + 4.1, M_TRIM, yaw_deg=0.0)
    add_box_w(sc, kx - 2.1, kz + k_hw + 0.18, 1.8, 0.30, kgy, kgy + 3.5, "LoewTuffDarkDE", yaw_deg=0.0)

    # --- 2. Palas (Main L-shaped Gothic Revival Residential Wing) ---
    p1 = [(476.5, -6558.2), (506.5, -6555.4), (506.3, -6547.0), (476.3, -6549.8)]
    p1_gy = min(sc.ground_y(x, z) for x, z in p1)
    p1_eave = p1_gy + 14.2
    add_prism_w(sc, p1, lambda x, z: p1_gy - 3.4, lambda x, z: p1_eave, M_TUFF)
    add_gable_roof_w(sc, 491.4, -6552.6, 30.6, 8.2, p1_eave, 5.8, ridge_axis="x", mat_roof=M_SLATE,
                     mat_wall=M_TUFF, y_gable_base=p1_eave, overhang=0.45, yaw_deg=5.0)
    # Dormers: box bottom at p1_eave+0.65 (attached to Palas body), pointed steep slate roof + carved Gothic hood mold & cross-finial!
    rad5 = math.radians(5.0)
    for dx in (-9.0, -2.0, 5.5, 10.5):
        wx = 491.4 + dx * math.cos(rad5) + 2.5 * math.sin(rad5)
        wz = -6552.6 - dx * math.sin(rad5) + 2.5 * math.cos(rad5)
        add_box_w(sc, wx, wz, 2.1, 1.8, p1_eave + 0.65, p1_eave + 2.75, M_TUFF, yaw_deg=5.0)
        # Recessed dark dormer lancet window + stone dressings facing south (+z)
        add_box_w(sc, wx + 2.48 * math.sin(rad5), wz + 2.48 * math.cos(rad5), 0.95, 0.18,
                  p1_eave + 1.15, p1_eave + 2.45, "LoewTuffDarkDE", yaw_deg=5.0)
        add_box_w(sc, wx + 2.56 * math.sin(rad5), wz + 2.56 * math.cos(rad5), 1.15, 0.16,
                  p1_eave + 1.02, p1_eave + 1.18, M_TRIM, yaw_deg=5.0)
        # Steep pointed slate dormer roof (pyramid matching 1.05 x 0.90 box top)
        add_pyramid_spire_w(sc, wx, wz, 1.05, 0.90, p1_eave + 2.75, p1_eave + 4.15, M_SPIRE,
                            yaw_deg=5.0, finial_top=False)
        # Carved pointed stone hood mold gablet projecting over dormer front (south face)
        hx_m = wx + 0.92 * math.sin(rad5)
        hz_m = wz + 0.92 * math.cos(rad5)
        add_gothic_hood_mold_w(sc, hx_m, hz_m, p1_eave + 2.70, 2.25, yaw_deg=5.0, height=0.98,
                               thickness=0.16, mat=M_TRIM)
        # Delicate carved stone gable cross-finial rising above each dormer peak
        add_gothic_cross_finial_w(sc, wx + 0.50 * math.sin(rad5), wz + 0.50 * math.cos(rad5),
                                  p1_eave + 3.92, 0.86, yaw_deg=5.0, mat=M_TRIM)
    # Carved Gothic gable cross-finials on Palas south wing gable peaks
    for (fx, fz, fy, fyaw) in [
        (491.4 - 15.55 * math.cos(rad5), -6552.6 + 15.55 * math.sin(rad5), p1_eave + 5.45, 5.0),
        (491.4 + 15.55 * math.cos(rad5), -6552.6 - 15.55 * math.sin(rad5), p1_eave + 5.45, 5.0),
    ]:
        add_gothic_cross_finial_w(sc, fx, fz, fy, 1.25, yaw_deg=fyaw, mat=M_TRIM)
    # Additional pointed hood molds over upper Palas south gothic windows for deeper carved shadow rhythm
    for i in range(7):
        u = -12.6 + i * 4.2
        wx = 491.4 + u * math.cos(rad5) + 4.34 * math.sin(rad5)
        wz = -6552.6 - u * math.sin(rad5) + 4.34 * math.cos(rad5)
        add_gothic_hood_mold_w(sc, wx, wz, p1_gy + 11.65, 2.35, yaw_deg=5.0, height=0.78,
                               thickness=0.10, mat=M_TRIM)
    # Chimneys: shaft embedded to p1_eave-0.5 (attached), cap welded at shaft top (same y, width diff 0.17 -> 0.12 dist)
    for cx_p in (481.0, 496.0, 504.0):
        wz = -6552.6 - (cx_p - 491.4) * math.sin(rad5)
        add_box_w(sc, cx_p, wz, 1.15, 1.15, p1_eave - 0.5, p1_eave + 7.8, M_TUFF, yaw_deg=5.0)
        add_box_w(sc, cx_p, wz, 1.32, 1.32, p1_eave + 7.8, p1_eave + 8.15, M_TRIM, yaw_deg=5.0)
    # Tall Gothic tracery windows along South Palas outer facade (+lz)
    for i in range(7):
        u = -12.6 + i * 4.2
        wx = 491.4 + u * math.cos(rad5) + 4.08 * math.sin(rad5)
        wz = -6552.6 - u * math.sin(rad5) + 4.08 * math.cos(rad5)
        for (yb, yt, ww) in [(p1_gy + 2.4, p1_gy + 6.2, 1.9), (p1_gy + 8.2, p1_gy + 11.8, 1.9)]:
            add_gothic_window_w(sc, wx, wz, yb, yt, ww, yaw_deg=5.0, pointed=True, mullions=2, depth=0.26)
    # North facade (+inner courtyard)
    for i in range(6):
        u = -11.2 + i * 4.4
        wx = 491.4 + u * math.cos(rad5) - 4.08 * math.sin(rad5)
        wz = -6552.6 - u * math.sin(rad5) - 4.08 * math.cos(rad5)
        for (yb, yt) in [(p1_gy + 2.6, p1_gy + 6.0), (p1_gy + 8.3, p1_gy + 11.6)]:
            add_gothic_window_w(sc, wx, wz, yb, yt, 1.65, yaw_deg=185.0, pointed=True, mullions=1, depth=0.24)
    # Buttress piers along south facade
    for i in range(8):
        u = -14.8 + i * 4.2
        wx = 491.4 + u * math.cos(rad5) + 4.44 * math.sin(rad5)
        wz = -6552.6 - u * math.sin(rad5) + 4.44 * math.cos(rad5)
        add_box_w(sc, wx, wz, 0.85, 0.72, p1_gy - 3.0, p1_eave - 1.0, M_TRIM, yaw_deg=5.0)

    # East Wing Block B
    p2 = [(505.8, -6546.8), (516.2, -6545.8), (517.2, -6516.8), (506.2, -6515.5)]
    p2_gy = min(sc.ground_y(x, z) for x, z in p2)
    p2_eave = p2_gy + 14.8
    add_prism_w(sc, p2, lambda x, z: p2_gy - 4.2, lambda x, z: p2_eave, M_TUFF)
    add_gable_roof_w(sc, 511.3, -6531.2, 10.6, 30.2, p2_eave, 5.2, ridge_axis="z", mat_roof=M_SLATE,
                     mat_wall=M_TUFF, y_gable_base=p2_eave, overhang=0.42, yaw_deg=2.0)
    for i in range(5):
        wz = -6543.0 + i * 5.6
        for (yb, yt) in [(p2_gy + 2.5, p2_gy + 5.9), (p2_gy + 8.0, p2_gy + 11.4)]:
            add_gothic_window_w(sc, 516.46, wz, yb, yt, 1.55, yaw_deg=92.0, pointed=True, mullions=1, depth=0.24)
            add_gothic_window_w(sc, 505.94, wz, yb, yt, 1.45, yaw_deg=272.0, pointed=True, mullions=1, depth=0.24)
    # Massive battered east retaining terrace wall below East Wing
    add_box_w(sc, 520.2, -6532.0, 2.2, 31.0, p2_gy - 6.2, p2_gy + 4.2, M_TUFF, yaw_deg=2.0)
    for bz_i in range(5):
        add_box_w(sc, 521.8, -6544.0 + bz_i * 6.5, 1.8, 1.5, p2_gy - 6.8, p2_gy + 3.6, M_TRIM, yaw_deg=2.0)

    # --- 3. North Wing & Gothic Chapel with ground-up ridge turret + flèche ---
    p3 = [(478.2, -6525.2), (504.6, -6524.0), (505.2, -6511.5), (478.8, -6512.6)]
    p3_gy = min(sc.ground_y(x, z) for x, z in p3)
    p3_eave = p3_gy + 14.2
    add_prism_w(sc, p3, lambda x, z: p3_gy - 3.2, lambda x, z: p3_eave, M_TUFF)
    add_gable_roof_w(sc, 491.7, -6518.3, 26.6, 12.2, p3_eave, 6.2, ridge_axis="x", mat_roof=M_SLATE,
                     mat_wall=M_TUFF, y_gable_base=p3_eave, overhang=0.45, yaw_deg=2.5)
    for i in range(5):
        wx = 482.0 + i * 4.8
        add_gothic_window_w(sc, wx, -6524.60, p3_gy + 3.0, p3_gy + 11.8, 2.1, yaw_deg=182.5, pointed=True, mullions=2, depth=0.26)
        add_gothic_window_w(sc, wx, -6512.10, p3_gy + 3.0, p3_gy + 11.8, 2.0, yaw_deg=2.5, pointed=True, mullions=2, depth=0.26)
    for i in range(6):
        wx = 480.0 + i * 4.8
        add_box_w(sc, wx, -6525.15, 0.88, 0.85, p3_gy - 3.0, p3_eave + 1.4, M_TRIM, yaw_deg=2.5)
        add_pyramid_spire_w(sc, wx, -6525.15, 0.44, 0.42, p3_eave + 1.4, p3_eave + 2.65, M_TRIM,
                            yaw_deg=2.5, finial_top=False)
    add_gothic_window_w(sc, 478.30, -6518.8, p3_gy + 6.5, p3_gy + 13.2, 2.4, yaw_deg=272.5, pointed=True, mullions=2, depth=0.26)
    # Ground-up ridge turret (inside chapel body hidden below roof) + flèche spire
    add_box_w(sc, 491.7, -6518.3, 1.85, 1.85, p3_gy - 3.2, p3_eave + 8.6, M_TUFF, yaw_deg=2.5)
    add_box_w(sc, 491.7, -6518.3, 2.15, 2.15, p3_eave + 8.45, p3_eave + 8.72, M_TRIM, yaw_deg=2.5)
    # Spire base matches turret box top corners (half 1.075 x 1.075? use 1.075 to weld to box top)
    add_pyramid_spire_w(sc, 491.7, -6518.3, 1.075, 1.075, p3_eave + 8.6, p3_eave + 13.0, M_SPIRE,
                        yaw_deg=2.5, finial_top=True)
    # Carved Gothic cross-finials on Chapel gable peaks & ridge fleurons + East Wing gable peaks & ridge
    for (fx, fz, fy, fyaw) in [
        (491.7 - 13.55, -6518.3, p3_eave + 5.90, 2.5),
        (491.7 + 13.55, -6518.3, p3_eave + 5.90, 2.5),
        (511.3, -6531.2 - 15.30, p2_eave + 4.95, 92.0),
        (511.3, -6531.2 + 15.30, p2_eave + 4.95, 92.0),
    ]:
        add_gothic_cross_finial_w(sc, fx, fz, fy, 1.22, yaw_deg=fyaw, mat=M_TRIM)
    for cx_r in (481.0, 486.5, 497.0, 502.5):
        add_gothic_cross_finial_w(sc, cx_r, -6518.3, p3_eave + 6.10, 0.78, yaw_deg=2.5, mat=M_TRIM)
    for cz_r in (-6541.0, -6535.5, -6527.0, -6521.5):
        add_gothic_cross_finial_w(sc, 511.3, cz_r, p2_eave + 5.05, 0.72, yaw_deg=92.0, mat=M_TRIM)

    # --- 4. Twin-Tower Gatehouse & Arched Bridge / Dry Moat ---
    gx, gz = 459.5, -6556.0
    ggy = sc.ground_y(gx, gz)
    g_yaw = 32.0
    add_box_w(sc, gx, gz, 12.8, 3.8, ggy - 3.4, ggy + 10.8, M_TUFF, yaw_deg=g_yaw)
    add_box_w(sc, gx, gz, 13.2, 4.2, ggy + 10.8, ggy + 11.15, M_TRIM, yaw_deg=g_yaw)
    rad_g = math.radians(g_yaw)
    n_gx, n_gz = math.sin(rad_g), math.cos(rad_g)
    t_gx, t_gz = math.cos(rad_g), -math.sin(rad_g)
    px_g = gx - n_gx * 2.0
    pz_g = gz - n_gz * 2.0
    add_box_w(sc, px_g, pz_g, 5.2, 0.45, ggy - 0.2, ggy + 5.8, M_TRIM, yaw_deg=g_yaw)
    add_box_w(sc, px_g - n_gx * 0.12, pz_g - n_gz * 0.12, 4.0, 0.42, ggy, ggy + 4.9, M_DARK, yaw_deg=g_yaw)
    add_tri_out(
        sc,
        (px_g - t_gx * 2.7 - n_gx * 0.22, ggy + 5.8, pz_g - t_gz * 2.7 - n_gz * 0.22),
        (px_g + t_gx * 2.7 - n_gx * 0.22, ggy + 5.8, pz_g + t_gz * 2.7 - n_gz * 0.22),
        (px_g - n_gx * 0.22, ggy + 8.6, pz_g - n_gz * 0.22),
        M_TRIM, (-n_gx, 0.0, -n_gz),
    )
    for bar in (-1.2, -0.4, 0.4, 1.2):
        bx = px_g + t_gx * bar - n_gx * 0.28
        bz = pz_g + t_gz * bar - n_gz * 0.28
        add_box_w(sc, bx, bz, 0.12, 0.12, ggy + 3.8, ggy + 5.2, "DarkIronDE", yaw_deg=g_yaw)
    t1x, t1z = gx - t_gx * 5.6, gz - t_gz * 5.6
    t2x, t2z = gx + t_gx * 5.6, gz + t_gz * 5.6
    add_round_tower_w(sc, t1x, t1z, 3.15, ggy + 15.8, roof_h=6.2, mat_wall=M_TUFF, mat_trim=M_TRIM, mat_roof=M_SPIRE, skirt=3.4, segs=16, slit_windows=4)
    add_round_tower_w(sc, t2x, t2z, 3.15, ggy + 15.2, roof_h=5.8, mat_wall=M_TUFF, mat_trim=M_TRIM, mat_roof=M_SPIRE, skirt=3.4, segs=16, slit_windows=4)
    for m in (-2, -1, 0, 1, 2):
        mx = gx + t_gx * (m * 2.5) + n_gx * 1.9
        mz = gz + t_gz * (m * 2.5) + n_gz * 1.9
        if abs(m) >= 1:
            add_gothic_window_w(sc, mx, mz, ggy + 6.4, ggy + 9.2, 1.0, yaw_deg=g_yaw, pointed=True, mullions=0, depth=0.22)

    # Arched Bridge & Dry Moat -> 15 m span from (459.5,-6556) along (-0.53,-0.85) to (451.5,-6569.0)
    br0x, br0z = gx - n_gx * 1.9, gz - n_gz * 1.9
    br1x, br1z = 449.8, -6568.8
    br_mx, br_mz = (br0x + br1x) * 0.5, (br0z + br1z) * 0.5
    br_dx, br_dz = br1x - br0x, br1z - br0z
    br_len = math.hypot(br_dx, br_dz)
    br_ux, br_uz = br_dx / br_len, br_dz / br_len
    br_nx, br_nz = -br_uz, br_ux
    br_yaw = math.degrees(math.atan2(-br_uz, br_ux))
    b_deck_y = ggy + 0.25
    add_box_w(sc, br_mx, br_mz, br_len + 1.4, 5.0, b_deck_y - 0.55, b_deck_y, "granite_de", yaw_deg=br_yaw)
    for side in (-1, 1):
        ppx = br_mx + br_nx * (side * 2.42)
        ppz = br_mz + br_nz * (side * 2.42)
        add_box_w(sc, ppx, ppz, br_len + 1.2, 0.62, b_deck_y, b_deck_y + 1.18, M_TUFF, yaw_deg=br_yaw)
        add_box_w(sc, ppx, ppz, br_len + 1.3, 0.78, b_deck_y + 1.18, b_deck_y + 1.32, M_TRIM, yaw_deg=br_yaw)
    add_box_w(sc, br_mx, br_mz, br_len, 5.2, b_deck_y - 5.2, b_deck_y - 0.55, M_DARK, yaw_deg=br_yaw)
    moat_cx, moat_cz = br1x - n_gx * 2.2, br1z - n_gz * 2.2
    m_gy = sc.ground_y(moat_cx, moat_cz)
    add_box_w(sc, moat_cx, moat_cz, 10.8, 2.2, m_gy - 3.2, b_deck_y + 0.55, M_TUFF, yaw_deg=g_yaw)
    add_box_w(sc, moat_cx, moat_cz, 11.2, 2.5, b_deck_y + 0.55, b_deck_y + 0.90, M_TRIM, yaw_deg=g_yaw)
    for st in range(6):
        tx = moat_cx - n_gx * (st * 1.05)
        tz = moat_cz - n_gz * (st * 1.05)
        s_gy = sc.ground_y(tx, tz)
        add_box_w(sc, tx, tz, 4.9, 1.35, min(s_gy - 1.2, b_deck_y - 0.2 - st * 0.22), b_deck_y + 0.22 - st * 0.22,
                  "granite_de", yaw_deg=g_yaw)
    # Guardhouse hut (strictly off GM_ASPHALT)
    gh_gy = sc.ground_y(451.2, -6544.8)
    add_box_w(sc, 451.2, -6544.8, 3.6, 3.0, gh_gy - 2.6, gh_gy + 5.2, M_TUFF, yaw_deg=28.0)
    add_gable_roof_w(sc, 451.2, -6544.8, 3.6, 3.0, gh_gy + 5.2, 1.8, ridge_axis="x", mat_roof=M_SPIRE,
                     mat_wall=M_TUFF, overhang=0.28, yaw_deg=28.0)
    # Cycle 4: Curved weathered grey-tuff low retaining wall framing the SW moat approach (replaces stray white stock wall)
    sw_wall_pts = [(457.5, -6585.5), (466.5, -6583.2), (475.5, -6580.8), (482.8, -6576.5), (487.2, -6570.2)]
    for w_i in range(len(sw_wall_pts) - 1):
        p_a, p_b = sw_wall_pts[w_i], sw_wall_pts[w_i + 1]
        add_crenellated_wall_w(sc, p_a, p_b, wall_h=1.15, thickness=0.78,
                               mat_wall="ParkWallTuffDE", mat_trim=M_TRIM, mat_dark=M_SHAD,
                               skirt=2.4, low_wall=True)
        # Weathered tuff coping cap
        dxw, dzw = p_b[0] - p_a[0], p_b[1] - p_a[1]
        Lw = math.hypot(dxw, dzw)
        mx_w, mz_w = 0.5 * (p_a[0] + p_b[0]), 0.5 * (p_a[1] + p_b[1])
        yaw_w = math.degrees(math.atan2(-dzw / Lw, dxw / Lw))
        gy_w = max(sc.ground_y(*p_a), sc.ground_y(*p_b)) + 1.15
        add_box_w(sc, mx_w, mz_w, Lw + 0.10, 0.92, gy_w - 0.02, gy_w + 0.18, M_TRIM, yaw_deg=yaw_w)

    # --- 5. Corner Bastion Towers & Crenellated Curtain Walls (snapped cleanly to tower ring) ---
    sw_tx, sw_tz = 464.5, -6563.2
    se_tx, se_tz = 510.8, -6558.2
    e_tx, e_tz = 517.2, -6529.0
    nx_t, nz_t = 506.6, -6515.3
    nwx, nwz = 471.8, -6522.1
    wm_x, wm_z = 469.6, -6538.6
    add_round_tower_w(sc, sw_tx, sw_tz, 3.45, sc.ground_y(sw_tx, sw_tz) + 12.2, roof_h=5.4, mat_wall=M_TUFF, mat_trim=M_TRIM, mat_roof=M_SPIRE, skirt=3.4, segs=14, slit_windows=3)
    add_round_tower_w(sc, se_tx, se_tz, 3.65, sc.ground_y(se_tx, se_tz) + 13.2, roof_h=5.6, mat_wall=M_TUFF, mat_trim=M_TRIM, mat_roof=M_SPIRE, skirt=4.6, segs=14, slit_windows=4)
    add_round_tower_w(sc, e_tx, e_tz, 3.55, sc.ground_y(e_tx, e_tz) + 12.0, roof_h=5.2, mat_wall=M_TUFF, mat_trim=M_TRIM, mat_roof=M_SPIRE, skirt=5.2, segs=14, slit_windows=4)
    add_round_tower_w(sc, wm_x, wm_z, 2.85, sc.ground_y(wm_x, wm_z) + 10.4, roof_h=4.6, mat_wall=M_TUFF, mat_trim=M_TRIM, mat_roof=M_SPIRE, skirt=3.4, segs=14, slit_windows=3)
    # NE Square Bastion Tower
    n_gy = sc.ground_y(nx_t, nz_t)
    add_box_w(sc, nx_t, nz_t, 6.0, 6.0, n_gy - 3.0, n_gy + 16.2, M_TUFF, yaw_deg=3.0)
    add_box_w(sc, nx_t, nz_t, 6.5, 6.5, n_gy + 15.7, n_gy + 16.5, M_TRIM, yaw_deg=3.0)
    add_pyramid_spire_w(sc, nx_t, nz_t, 3.0, 3.0, n_gy + 16.2, n_gy + 22.0, M_SPIRE, yaw_deg=3.0, finial_top=True)
    # NW Bastion Tower
    nw_gy = sc.ground_y(nwx, nwz)
    add_box_w(sc, nwx, nwz, 5.6, 5.6, nw_gy - 3.0, nw_gy + 13.8, M_TUFF, yaw_deg=8.0)
    add_box_w(sc, nwx, nwz, 6.1, 6.1, nw_gy + 13.4, nw_gy + 14.1, M_TRIM, yaw_deg=8.0)
    add_pyramid_spire_w(sc, nwx, nwz, 2.8, 2.8, nw_gy + 13.8, nw_gy + 18.8, M_SPIRE, yaw_deg=8.0, finial_top=True)

    # Closed, snapped curtain-wall ring: every endpoint sits at a bastion/turret center
    curtain_segs = [
        # Gatehouse twin tower t2 -> SW corner tower
        ((t2x, t2z), (sw_tx, sw_tz)),
        # South curtain wall: SW tower -> SE tower (passes behind Palas south wing)
        ((sw_tx, sw_tz), (se_tx, se_tz)),
        # East curtain wall: SE tower -> East round tower
        ((se_tx, se_tz), (e_tx, e_tz)),
        # NE curtain wall: East round tower -> NE square bastion
        ((e_tx, e_tz), (nx_t, nz_t)),
        # North rear curtain wall behind Gothic Chapel: NE bastion -> NE chapel corner -> NW bastion
        ((nx_t, nz_t), (504.4, -6510.2)),
        ((504.4, -6510.2), (479.2, -6510.8)),
        ((479.2, -6510.8), (nwx, nwz)),
        # West curtain wall: NW bastion -> West mid turret -> Gatehouse tower t1
        ((nwx, nwz), (wm_x, wm_z)),
        ((wm_x, wm_z), (t1x, t1z)),
    ]
    for p0, p1 in curtain_segs:
        add_crenellated_wall_w(sc, p0, p1, wall_h=8.4, thickness=1.65, mat_wall=M_TUFF_MID, mat_trim=M_TRIM,
                               mat_dark=M_SHAD, merlon_w=1.15, gap_w=0.88, merlon_h=1.05, skirt=3.2, machicolation=True)
    add_crenellated_wall_w(sc, (476.5, -6529.0), (505.5, -6525.8), wall_h=7.6, thickness=1.35,
                           mat_wall=M_TUFF_MID, mat_trim=M_TRIM, merlon_w=1.0, gap_w=0.8, merlon_h=0.95, skirt=2.8)
    # Continuous wall-walk parapet string-course along top of south & east curtain walls
    for p0, p1 in curtain_segs[1:4]:
        mx_w, mz_w = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        dx_w, dz_w = p1[0] - p0[0], p1[1] - p0[1]
        L_w = math.hypot(dx_w, dz_w)
        yaw_w = math.degrees(math.atan2(-dz_w / L_w, dx_w / L_w))
        gy_w = max(sc.ground_y(p0[0], p0[1]), sc.ground_y(p1[0], p1[1]))
        add_box_w(sc, mx_w, mz_w, L_w, 2.15, gy_w + 8.48, gy_w + 8.72, M_SHAD, yaw_deg=yaw_w)

    # --- 6. Inner Castle Courtyard ---
    c_poly = [(476.8, -6547.8), (505.5, -6546.2), (504.8, -6525.6), (478.0, -6526.2)]
    c_gy = max(sc.ground_y(x, z) for x, z in c_poly) + 0.10
    add_prism_w(sc, c_poly, lambda x, z: c_gy - 1.8, lambda x, z: c_gy + 0.08, "cobble_cool_de", cap_top=True)
    add_cylinder_w(sc, 488.5, -6535.5, c_gy - 1.0, c_gy + 1.05, 1.45, M_TRIM, segs=14, cap_top=True)
    add_cylinder_w(sc, 488.5, -6535.5, c_gy + 1.05, c_gy + 2.45, 0.92, M_TUFF, segs=12, cap_top=False)
    for sx, sz in [(-0.95, -0.95), (0.95, -0.95), (0.95, 0.95), (-0.95, 0.95)]:
        add_box_w(sc, 488.5 + sx, -6535.5 + sz, 0.16, 0.16, c_gy + 2.3, c_gy + 3.6, "DarkMetalFrameDE")
    add_pyramid_spire_w(sc, 488.5, -6535.5, 1.35, 1.35, c_gy + 3.6, c_gy + 5.05, M_SPIRE, finial_top=False)
    for st in range(6):
        sx_s = 471.5 + st * 1.15
        sz_s = -6548.0 - st * 0.15
        add_box_w(sc, sx_s, sz_s, 1.25, 4.4, c_gy - 1.2, c_gy + 0.12 + st * 0.14, "granite_de", yaw_deg=4.0)
    for (lx, lz) in [(480.5, -6544.0), (499.5, -6542.5), (483.5, -6529.5)]:
        add_box_w(sc, lx, lz, 0.14, 0.14, c_gy - 0.5, c_gy + 3.3, "DarkMetalFrameDE")
        add_box_w(sc, lx, lz, 0.42, 0.42, c_gy + 3.3, c_gy + 3.75, "LoewWindowGlowDE")
    # Heraldic hanging banners on Palas courtyard facade & chapel flank
    for (bx_h, bz_h, byaw_h, bmat_h) in [
        (484.2, -6548.45, 5.0, "LoewHeraldRedDE"),
        (492.5, -6547.75, 5.0, "LoewHeraldWhiteDE"),
        (500.2, -6547.05, 5.0, "LoewHeraldRedDE"),
        (481.0, -6524.85, 182.5, "LoewHeraldRedDE"),
        (496.0, -6524.15, 182.5, "LoewHeraldWhiteDE"),
    ]:
        add_box_w(sc, bx_h, bz_h, 0.72, 0.08, p1_eave - 6.2, p1_eave - 1.2, bmat_h, yaw_deg=byaw_h)
        add_box_w(sc, bx_h, bz_h, 0.96, 0.14, p1_eave - 6.35, p1_eave - 6.15, "LoewGoldFinialDE", yaw_deg=byaw_h)
    for bx, bz, byaw in [(482.5, -6542.5, 28.0), (497.5, -6541.2, 205.0)]:
        by = min(sc.ground_y(bx + dx, bz + dz) for dx in (-0.8, 0, 0.8) for dz in (-0.3, 0.3)) - 0.10
        furniture_de.add_german_park_bench(sc, (bx, bz), base_y=by, yaw=byaw, length=1.8)

    # --- 7. Outer slope trees ---
    # Cycle 6: re-seated framing trees for sv_commons_06 / sv_commons_10.
    # - Left-edge deciduous framing kept at c06 x 0.00-0.20.
    # - Right-hand autumn ridge wall now uses native conifer (olive/ochre-brown foliage) instead of bright green
    #   forest trees; the tall 2.0-scale spruce at (471,-6505) matches the ref c06 x~0.72 / c10 x~0.91 conical spruce.
    # - Removed the three large conifers/linden at (444,-6527), (450,-6521), (462,-6518) that walled off the right half
    #   of sv_commons_10; c10 right side x > 0.80 is now open to sky above low ridge spruces.
    tree_pts = [
        # Left-edge framing (c06 x 0.00-0.20, behind/left of foreground hedge)
        (442.0, -6578.0, "linden", 1.05), (439.5, -6568.0, "linden", 1.05),
        (436.0, -6588.0, "oak", 1.05), (444.0, -6596.0, "linden", 1.0), (448.0, -6580.0, "oak", 1.1),
        # Right-hand autumn golden-beech wall bordering east ridge (c06 x 0.63-1.00, c10 right edge only)
        # Uses sector-owned recoloured beech GLB (ks023_tree_autumn_beech_lod1.glb) for authentic olive/ochre-brown
        # late-summer beech foliage matching sv_commons_06, replacing native green forest trees & dark conifers.
        (465.0, -6492.0, "autumn_beech", 1.85), (488.0, -6482.0, "autumn_beech", 1.95),
        (496.0, -6466.0, "autumn_beech", 2.15),
        # Cycle 8/9: c10-only right-edge ridge trees use cool grey-green variant (ks023_tree_cool_beech_lod1.glb);
        # these 3 sit at c06 x < 0.75 (left of the amber c06 wall) so they cool c10 without greening c06.
        (502.0, -6490.0, "cool_beech", 1.95), (518.0, -6496.0, "cool_beech", 1.85),
        (508.0, -6474.0, "autumn_beech", 2.00), (524.0, -6462.0, "autumn_beech", 2.15),
        (438.0, -6502.0, "autumn_beech", 1.55), (458.0, -6490.0, "autumn_beech", 1.65),
        (436.0, -6510.0, "autumn_beech", 1.55), (465.0, -6485.0, "autumn_beech", 1.65),
        (498.0, -6495.0, "cool_beech", 1.70), (466.0, -6499.0, "autumn_beech", 1.75),
        # Tall eastern-ridge spruce: relocated (471,-6505)->(480,-6493) so it stays in c06 at x~.75 (ref x~.72)
        # but leaves the c10 right-hand frame clear for the cool grey-green ridge crowns
        (480.0, -6493.0, "conifer", 1.80),
        # Low ridge trees left of the autumn wall
        (528.0, -6510.0, "conifer", 1.10), (529.0, -6560.0, "oak", 1.15),
        (533.0, -6535.0, "linden", 1.00), (539.0, -6548.0, "conifer", 1.00), (426.0, -6602.0, "oak", 1.15),
    ]

    for tp in tree_pts:
        tx, tz, sp, sca = tp[0], tp[1], tp[2], tp[3]
        # Cycle 5: per-tree load radius so all framing trees stay loaded from sv_commons_06 (375.06,-6556.05)
        # and sv_commons_10 (405.69,-6538.53) without bloating active landmark count elsewhere.
        trad = tp[4] if len(tp) > 4 else round(math.hypot(tx - 375.06, tz + 6556.05) + 16.0, 1)
        if sp in ("autumn_beech", "cool_beech"):
            # MapScene.add_tree only knows native species; register placeholder then tag the sector-owned beech GLB
            sc.add_tree((tx, tz), species="broadleaf", scale=sca, yaw_deg=(tx * 37.0) % 360.0)
            sc.tree_instances[-1]["species"] = sp
            sc.tree_instances[-1]["glb"] = f"tree_{sp}_lod1.glb"
        else:
            sc.add_tree((tx, tz), species=sp, scale=sca, yaw_deg=(tx * 37.0) % 360.0)
        sc.tree_instances[-1]["radius"] = trad

    # --- 7b. Cycle 5: South meadow foreground (visible in real sv_commons_06) ---
    # Low weathered Habichtswald tuff retaining wall crowned by a clipped dark-green beech hedge,
    # curving across the meadow (c06 screen x 0.11 -> 1.0, base y ~0.73, hedge top y ~0.63),
    # plus the historic curved gravel walk sweeping across the bottom of frame (c06 y ~0.84-0.86).
    fg_wall_pts = [(410.0, -6563.4), (405.8, -6558.2), (401.9, -6553.7), (398.1, -6550.0),
                   (394.4, -6546.7), (391.3, -6544.2), (388.8, -6542.5)]
    for w_i in range(len(fg_wall_pts) - 1):
        p_a, p_b = fg_wall_pts[w_i], fg_wall_pts[w_i + 1]
        add_crenellated_wall_w(sc, p_a, p_b, wall_h=0.52, thickness=0.62,
                               mat_wall="ParkWallTuffDE", mat_trim=M_TRIM, mat_dark=M_SHAD,
                               skirt=1.8, low_wall=True)
    sc.add_hedge([(409.9, -6562.9), (405.7, -6557.7), (401.8, -6553.2), (398.0, -6549.5),
                  (394.3, -6546.2), (391.2, -6543.7), (388.9, -6542.1)],
                 height=1.02, width=1.05, style="privet_trimmed", seed=41)
    # Low tuff marker stones & clipped shrub accents along the low wall (c06 left foreground x 0.14-0.32)
    for (mk_x, mk_z, mk_h) in [(410.5, -6564.1, 0.46), (408.3, -6561.4, 0.40), (404.0, -6556.0, 0.38)]:
        mk_gy = sc.ground_y(mk_x, mk_z)
        add_box_w(sc, mk_x, mk_z, 0.46, 0.36, mk_gy - 0.4, mk_gy + mk_h, M_TRIM, yaw_deg=48.0)
    # Curved gravel path across the south lawn foreground (c06 bottom band)
    add_gravel_path_w(sc, [(393.0, -6561.6), (390.3, -6558.6), (388.2, -6556.0), (386.4, -6553.6),
                           (385.0, -6551.6), (383.9, -6549.8), (383.0, -6548.3)],
                      width=2.1, mat="ParkGravelDE", lift=0.02)
    #Gradual lawn path approach in the immediate foreground of sv_commons_10 (bottom band y ~0.88)
    add_gravel_path_w(sc, [(424.4, -6545.7), (423.0, -6542.8), (421.9, -6540.3), (420.8, -6538.0),
                           (419.8, -6536.0), (419.3, -6534.2), (418.6, -6532.5)],
                      width=2.2, mat="ParkGravelDE", lift=0.02)
    # Clipped beech hedge belt hugging the foot of the south curtain wall (seen below the castle base in c06/c10)
    sc.add_hedge([(470.0, -6562.4), (481.5, -6561.1), (493.0, -6559.9), (504.5, -6558.6), (516.0, -6557.4)],
                 height=2.6, width=1.25, style="privet_trimmed", seed=47)
    # Smaller ornamental tree clump at the clearing's SW corner (c06 x 0.36-0.45, in front of castle foot)
    sc.add_hedge([(453.0, -6551.0), (456.0, -6548.8), (458.5, -6546.8)], height=1.9, width=1.1, style="wild_shrub_slope", seed=53)

    # --- 7c. Cycle 5: Red-roofed Kavalierhaus / gate lodge nestled at the castle foot ---
    # Small plastered service lodge with steep red clay-tile roof (visible below the west curtain wall in c06/c10).
    kv_x, kv_z = 463.4, -6534.0
    kv_gy = sc.ground_y(kv_x, kv_z)
    kv_yaw = 12.0
    add_box_w(sc, kv_x, kv_z, 6.8, 5.4, kv_gy - 2.4, kv_gy + 4.1, "KarPlasterDE", yaw_deg=kv_yaw)
    # Weathered tuff plinth course & stone corner quoins
    add_box_w(sc, kv_x, kv_z, 7.0, 5.6, kv_gy - 2.4, kv_gy + 0.55, M_TUFF_MID, yaw_deg=kv_yaw)
    add_gable_roof_w(sc, kv_x, kv_z, 6.8, 5.4, kv_gy + 4.1, 2.55, ridge_axis="x", mat_roof="KarClayRoofDE",
                     mat_wall="KarPlasterDE", overhang=0.38, yaw_deg=kv_yaw)
    # Stone chimney stack
    add_box_w(sc, kv_x + 1.9, kv_z - 0.5, 0.78, 0.78, kv_gy + 4.0, kv_gy + 7.55, M_TUFF_MID, yaw_deg=kv_yaw)
    add_box_w(sc, kv_x + 1.9, kv_z - 0.5, 0.94, 0.94, kv_gy + 7.55, kv_gy + 7.82, M_TRIM, yaw_deg=kv_yaw)
    # Small dark-framed windows on the south & west plaster facades
    for (wx_k, wz_k, wyaw_k) in [(461.4, -6537.0, 12.0), (464.9, -6536.25, 12.0), (460.0, -6534.9, 282.0)]:
        add_box_w(sc, wx_k, wz_k, 0.72, 0.30, kv_gy + 1.85, kv_gy + 3.25, M_DARK, yaw_deg=wyaw_k)
        add_box_w(sc, wx_k, wz_k, 0.52, 0.22, kv_gy + 1.98, kv_gy + 3.12, "LoewWindowGlowDE", yaw_deg=wyaw_k)
        add_box_w(sc, wx_k, wz_k, 0.98, 0.40, kv_gy + 1.68, kv_gy + 1.84, M_TRIM, yaw_deg=wyaw_k)
    # Rusticated garden gate piers & low tuff wall linking lodge to the meadow
    for gp_t in (0.0, 0.5):
        gpx = 460.2 - 2.0 * gp_t
        gpz = -6537.4 - 0.55 * gp_t
        gpg = sc.ground_y(gpx, gpz)
        add_box_w(sc, gpx, gpz, 0.62, 0.62, gpg - 0.6, gpg + 1.85, M_TRIM, yaw_deg=kv_yaw)
        add_box_w(sc, gpx, gpz, 0.82, 0.82, gpg + 1.85, gpg + 2.08, M_TUFF_MID, yaw_deg=kv_yaw)
    add_crenellated_wall_w(sc, (460.2, -6537.4), (457.8, -6538.0), wall_h=0.95, thickness=0.55,
                           mat_wall="ParkWallTuffDE", mat_trim=M_TRIM, mat_dark=M_SHAD,
                           skirt=1.8, low_wall=True)

    # --- 8. Collision boxes & masks ---
    sc.register_collision_box("loew_keep", "tower", kx, kz, 12.5, 12.5, 4.0, k_yb, (k_yeave - k_yb) + 14.0)
    sc.register_collision_box("loew_palas_south", "building", 491.4, -6552.6, 31.0, 9.0, 5.0, p1_gy - 3.4, (p1_eave - p1_gy) + 8.5)
    sc.register_collision_box("loew_palas_east", "building", 511.3, -6531.2, 30.6, 10.8, 2.0, p2_gy - 4.2, (p2_eave - p2_gy) + 8.5)
    sc.register_collision_box("loew_chapel", "building", 491.7, -6518.3, 27.0, 12.6, 2.5, p3_gy - 3.2, (p3_eave - p3_gy) + 13.0)
    sc.register_collision_box("loew_gatehouse", "building", gx, gz, 13.2, 4.2, g_yaw, ggy - 3.4, 12.0)
    sc.register_collision_box("loew_tower_w", "tower", t1x, t1z, 6.4, 6.4, 0.0, ggy - 3.4, 22.0)
    sc.register_collision_box("loew_tower_e", "tower", t2x, t2z, 6.4, 6.4, 0.0, ggy - 3.4, 21.5)
    sc.register_collision_box("loew_bridge", "structure", br_mx, br_mz, 5.2, br_len + 1.2, br_yaw, b_deck_y - 5.2, 6.8)
    sc.register_collision_box("loew_tower_se", "tower", 510.8, -6558.2, 7.4, 7.4, 0.0, sc.ground_y(510.8, -6558.2) - 4.6, 22.6)
    sc.register_collision_box("loew_tower_east", "tower", 517.2, -6529.0, 7.2, 7.2, 0.0, sc.ground_y(517.2, -6529.0) - 5.2, 22.5)
    sc.register_collision_box("loew_tower_ne", "tower", nx_t, nz_t, 6.2, 6.2, 3.0, n_gy - 3.0, 22.8)
    sc.register_collision_box("loew_tower_nw", "tower", nwx, nwz, 5.8, 5.8, 8.0, nw_gy - 3.0, 19.6)
    sc.register_collision_box("loew_kavalierhaus", "building", kv_x, kv_z, 6.8, 5.4, kv_yaw, kv_gy - 2.4, 7.2)

    # Cycle 5: mask extended west to x=392 to cover foreground hedge/wall/paths & Kavalierhaus (still disjoint from
    # apolloberg [212,558,-6784,-6592] via 4 m gap z -6588..-6592 and from bergpark_west maxX=208).
    sc.register_mask(392.0, 544.0, -6588.0, -6484.0, "loewenburg_castle")
    out_glb = os.path.join(LANDMARKS_DIR, "ks023_loewenburg_hero.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks023_loewenburg_hero_manifest.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB1 loewenburg_hero] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}", flush=True)
    return sc, rep, out_glb, "ks023_loewenburg_hero", "KS-023 Loewenburg Castle Hero (UNESCO Bergpark)"


# ==============================================================================
# SUB-BLOCK 2: AQUAEDUKT, STEINHOEFER WASSERFALL, TEUFELSBRUECKE, GROTTO, MONUMENTS
# ==============================================================================

def add_arch_bay_w(sc: MapScene, p0_xz, p1_xz, y_top: float, thickness: float,
                   arch_rise: float = 3.8, spandrel_h: float = 2.1, pier_w: float = 2.55,
                   mat: str = "AqueductStoneDE", mat_trim: str = "LoewTuffTrimDE",
                   n_voussoirs: int = 10, mat_intrados: str = "AqueductIntradosDE",
                   rubblize_parapet: bool = False):
    """Single open Roman arch bay between pier centers p0_xz and p1_xz (outward faces, intrados soffit, voussoir ring)."""
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    dx, dz = x1 - x0, z1 - z0
    span = math.hypot(dx, dz)
    if span < 1.0:
        return
    ux, uz = dx / span, dz / span
    nx, nz = -uz, ux
    hw = thickness * 0.5
    mid_x, mid_z = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    y_crown = y_top - spandrel_h
    y_spring = y_crown - arch_rise
    rad = max(0.5, (span - pier_w) * 0.5)

    def P(u, y, side):
        return (mid_x + ux * u + nx * side * hw, y, mid_z + uz * u + nz * side * hw)

    # Arch curve points (u from -rad to +rad)
    arc = []
    for i in range(n_voussoirs + 1):
        ang = math.pi * (1.0 - i / n_voussoirs)  # pi -> 0
        u = math.cos(ang) * rad
        y = y_spring + math.sin(ang) * arch_rise
        arc.append((u, y))
    # Front & back spandrel faces (with proud stone voussoir ring band)
    for side in (-1.0, 1.0):
        out_w = (nx * side, 0.0, nz * side)
        for i in range(n_voussoirs):
            u0, y0 = arc[i]
            u1, y1 = arc[i + 1]
            add_quad_out(sc, P(u0, y0, side), P(u1, y1, side), P(u1, y_top, side), P(u0, y_top, side),
                         mat, out_w)
            # Proud voussoir stone ring (r+0.78)
            a0 = math.pi * (1.0 - i / n_voussoirs)
            a1 = math.pi * (1.0 - (i + 1) / n_voussoirs)
            r_out = 0.78
            u0o, y0o = math.cos(a0) * (rad + r_out), y_spring + math.sin(a0) * (arch_rise + r_out)
            u1o, y1o = math.cos(a1) * (rad + r_out), y_spring + math.sin(a1) * (arch_rise + r_out)
            add_quad_out(sc, P(u0, y0, side), P(u0o, y0o, side), P(u1o, y1o, side), P(u1, y1, side),
                         mat_trim, out_w)
        # Intrados soffit (underside cylinder connecting front & back faces).
        # Inward normal toward arch center (mid_x, y_spring, mid_z) & downward -> faces opening/sky bounce.
        for i in range(n_voussoirs):
            u0, y0 = arc[i]
            u1, y1 = arc[i + 1]
            mx_u, my_u = 0.5 * (u0 + u1), 0.5 * (y0 + y1)
            # Vector strictly from soffit midpoint toward arch springing center (inward + downward)
            out_sof = (-ux * mx_u, -(my_u - y_spring + 0.55), -uz * mx_u)
            # Build quad explicitly in world and verify geometric face normal aligns with out_sof
            q0, q1, q2, q3 = P(u0, y0, -1.0), P(u1, y1, -1.0), P(u1, y1, 1.0), P(u0, y0, 1.0)
            l0, l1, l2, l3 = _pt_l(sc, *q0), _pt_l(sc, *q1), _pt_l(sc, *q2), _pt_l(sc, *q3)
            e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
            e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
            fn = _cross(e1, e2)
            od = _loc_dir(*out_sof)
            if fn[0] * od[0] + fn[1] * od[1] + fn[2] * od[2] < 0.0:
                # swap vertex order so front face points into opening (toward sky/camera!)
                sc.mesh.add_quad_auto_uv(l0, l3, l2, l1, mat_intrados)
            else:
                sc.mesh.add_quad_auto_uv(l0, l1, l2, l3, mat_intrados)
        # Inner arch ring transverse keystone band(center) and springer corbel blocks along front edges
        keystone_u = 0.0
        ks_y = y_spring + arch_rise
        kx_s = mid_x + nx * side * (hw + 0.10)
        kz_s = mid_z + nz * side * (hw + 0.10)
        add_box_w(sc, kx_s, kz_s, 0.72, 0.34, ks_y - 0.30, ks_y + 1.05,
                  mat_trim, yaw_deg=math.degrees(math.atan2(-uz, ux)))
        # Molded archivolt impost string-course along bay top + recessed frieze groove
        add_box_w(sc, mid_x + nx * side * (hw + 0.16), mid_z + nz * side * (hw + 0.16),
                  span * 0.98, 0.20, y_top - 0.52, y_top - 0.26, mat_trim, yaw_deg=math.degrees(math.atan2(-uz, ux)))
    # Cornice course along bay top + parapet trough walls
    bay_span = span
    bay_yaw = math.degrees(math.atan2(-uz, ux))
    add_box_w(sc, mid_x, mid_z, bay_span + 0.15, thickness + 0.62, y_top - 0.26, y_top + 0.18, mat_trim, yaw_deg=bay_yaw)
    for side in (-1.0, 1.0):
        tx = mid_x + nx * side * (hw - 0.10)
        tz = mid_z + nz * side * (hw - 0.10)
        add_box_w(sc, tx, tz, bay_span + 0.10, 0.42, y_top + 0.16, y_top + 1.15, mat, yaw_deg=bay_yaw)
        # Specus water-trough inner shadow lip & channel water ribbon along top of Aquaedukt
        add_box_w(sc, mid_x + nx * side * (hw - 0.42), mid_z + nz * side * (hw - 0.42),
                  bay_span * 0.98, 0.16, y_top + 0.18, y_top + 0.42, mat_trim, yaw_deg=bay_yaw)


def add_stepped_rock_w(sc: MapScene, cx: float, cz: float, w: float, d: float, y_top: float,
                       mat: str, yaw_deg: float, skirt_above_min: float = 3.2):
    """Legacy box helper kept for non-hero retaining ledges."""
    corners = [(-w * 0.5, -d * 0.5), (w * 0.5, -d * 0.5), (w * 0.5, d * 0.5), (-w * 0.5, d * 0.5)]
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ys = [sc.ground_y(cx + lx * ca + lz * sa, cz - lx * sa + lz * ca) for lx, lz in corners]
    y_bot = min(ys) - skirt_above_min
    if y_bot >= y_top - 0.1:
        y_bot = y_top - 0.6
    add_box_w(sc, cx, cz, w, d, y_bot, y_top, mat, yaw_deg=yaw_deg)


def add_sculpted_rock_w(sc: MapScene, cx: float, cz: float, w: float, d: float, y_top: float,
                        mat: str, yaw_deg: float = 0.0, seed: int = 0,
                        skirt: float = 3.8, taper: float = 0.58, n_sides: int = 7):
    """Cycle 4: Organic multi-faceted irregular sculpted basalt rock formation / terraced slab.
    No rectangular boxes: irregular polygonal footprint + tapered mid tier + slanted ridge crest,
    all buried deeply into terrain so levitation == 0."""
    corners = [(-w * 0.5, -d * 0.5), (w * 0.5, -d * 0.5), (w * 0.5, d * 0.5), (-w * 0.5, d * 0.5)]
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ys = [sc.ground_y(cx + lx * ca + lz * sa, cz - lx * sa + lz * ca) for lx, lz in corners]
    gy_c = sc.ground_y(cx, cz)
    y_min = min(min(ys), gy_c)
    y_bot = y_min - skirt
    height = max(0.8, y_top - y_min)
    if y_top < y_bot + 1.0:
        y_top = y_bot + 1.0
        height = y_top - y_min

    # Deterministic pseudo-random helper per seed
    def rnd(k):
        v = math.sin((seed * 37.13 + k * 91.73 + 1.234) * 12.9898) * 43758.5453
        return v - math.floor(v)

    # Build 2 stacked irregular polygonal tiers (base -> mid) + slanted faceted top crest
    # Angles around ellipse with jitter; local X along width, local Y along depth
    def make_ring(rx, ry, y_lvl, y_jit, rot, phase):
        pts = []
        for i in range(n_sides):
            ang = 2.0 * math.pi * i / n_sides + rot + (rnd(phase + i * 3.1) - 0.5) * 0.34
            rr = 0.80 + 0.34 * rnd(phase + i * 5.7 + 11.0)
            lx = math.cos(ang) * rx * rr
            ly = math.sin(ang) * ry * rr
            wx = cx + lx * ca + ly * sa
            wz = cz - lx * sa + ly * ca
            wy = y_lvl + (rnd(phase + i * 7.3 + 23.0) - 0.45) * y_jit
            pts.append((wx, wy, wz))
        return pts

    # Base ring at y_bot, wider
    r_base = make_ring(w * 0.50, d * 0.50, y_bot, 0.0, 0.0, 1.0)
    # Mid terrace ring (tapered)
    y_mid = y_bot + (y_top - y_bot) * 0.50
    r_mid = make_ring(w * 0.50 * 1.06, d * 0.50 * 1.06, y_mid, height * 0.10, 0.14, 17.0)
    # Upper crest ring (narrower, tilted)
    r_top = make_ring(w * 0.50 * 0.86, d * 0.50 * 0.86, y_top - height * 0.14, height * 0.08, 0.26, 37.0)

    # Slight directional skip for more natural asymmetric quarry/basalt ledges
    tilt_x = (rnd(seed * 2.3 + 3.0) - 0.5) * height * 0.22
    tilt_z = (rnd(seed * 3.7 + 7.0) - 0.5) * height * 0.22
    r_top = [(x + tilt_x, y, z + tilt_z) for (x, y, z) in r_top]
    apex = (cx + tilt_x * 1.15, y_top + height * 0.06, cz + tilt_z * 1.15)

    # Connect rings with outward-facing quads
    def bridge(ra, rb, y_center_hint):
        for i in range(n_sides):
            j = (i + 1) % n_sides
            p0, p1 = ra[i], ra[j]
            p2, p3 = rb[j], rb[i]
            mx = 0.25 * (p0[0] + p1[0] + p2[0] + p3[0]) - cx
            mz = 0.25 * (p0[2] + p1[2] + p2[2] + p3[2]) - cz
            add_quad_out(sc, p0, p1, p2, p3, mat, (mx, 0.25, mz))

    bridge(r_base, r_mid, y_mid)
    bridge(r_mid, r_top, y_top)
    # Slanted multi-faceted rock crest cap from upper ring to asymmetric apex
    for i in range(n_sides):
        j = (i + 1) % n_sides
        p0, p1 = r_top[i], r_top[j]
        mx = 0.5 * (p0[0] + p1[0]) - cx
        mz = 0.5 * (p0[2] + p1[2]) - cz
        add_tri_out(sc, p0, p1, apex, mat, (mx, 1.0, mz))
    return apex[1]


def add_draped_water_chute(sc: MapScene, p_top, p_bot, w_top: float, w_bot: float,
                           side_dir, mat_sheet: str = "WaterFallDE",
                           mat_froth: str = "WaterFallFrothDE",
                           mat_core: str = "WaterFallBlueDE",
                           bow_out: float = 0.35, n_segs: int = 5):
    """Cycle 4: Smooth curved multi-segment water sheet draping over rock ledges into a basin.
    p_top=(x,y,z) at upper rock lip, p_bot=(x,y,z) at plunge step. `side_dir`=(sx,sz) lateral unit vector."""
    sx, sz = side_dir
    slen = math.hypot(sx, sz)
    if slen < 1e-6:
        sx, sz, slen = 1.0, 0.0, 1.0
    sx, sz = sx / slen, sz / slen
    dx, dy, dz = p_bot[0] - p_top[0], p_bot[1] - p_top[1], p_bot[2] - p_top[2]
    L = math.hypot(dx, dy, dz)
    if L < 0.2:
        return
    # Horizontal downstream unit vector (flow direction)
    hL = max(0.1, math.hypot(dx, dz))
    fx, fz = dx / hL, dz / hL

    def sample_center(t):
        # Parabolic curve: starts nearly flat over the top lip, bows gently over the ledge, drops to p_bot
        x = p_top[0] + dx * t
        z = p_top[2] + dz * t
        # y follows a gravity-like curve: slow drop near lip (t^1.5), steeper mid, flattening at splash
        y = p_top[1] + dy * (t ** 1.28)
        # Slight outward bow perpendicular to flow at mid-height
        bow = math.sin(math.pi * t) * bow_out
        x += fx * bow
        z += fz * bow
        return (x, y, z)

    def width_at(t):
        return w_top + (w_bot - w_top) * (t ** 0.85)

    # Build 3 lateral columns (left edge, center, right edge) per station so sheet curves across width
    stations = []
    for k in range(n_segs + 1):
        t = k / n_segs
        cx_, cy_, cz_ = sample_center(t)
        hw = width_at(t) * 0.5
        # Gentle lateral lip curvature (edges slightly lower than center near top, wrapping rock)
        edge_drop = 0.08 * math.sin(math.pi * t)
        # Two edge points + center + two mid points
        l_edge = (cx_ - sx * hw, cy_ - edge_drop, cz_ - sz * hw)
        l_mid  = (cx_ - sx * hw * 0.48, cy_ - edge_drop * 0.25 + 0.03, cz_ - sz * hw * 0.48)
        mid    = (cx_, cy_ + 0.04, cz_)
        r_mid  = (cx_ + sx * hw * 0.48, cy_ - edge_drop * 0.25 + 0.03, cz_ + sz * hw * 0.48)
        r_edge = (cx_ + sx * hw, cy_ - edge_drop, cz_ + sz * hw)
        stations.append((l_edge, l_mid, mid, r_mid, r_edge))

    for k in range(n_segs):
        st0, st1 = stations[k], stations[k + 1]
        t_mid = (k + 0.5) / n_segs
        # Outward direction = flow normal + upward
        out_w = (fx * 0.55 + sx * 0.05, 0.85, fz * 0.55 + sz * 0.05)
        # Main blue-white water sheet across 4 sub-quads
        for c in range(4):
            p0, p1 = st0[c], st0[c + 1]
            p2, p3 = st1[c + 1], st1[c]
            mat_use = mat_sheet
            if c == 1:  # central core strip slightly deeper blue-teal at mid-drop
                mat_use = mat_core if 0.18 < t_mid < 0.85 else mat_sheet
            add_quad_out(sc, p0, p1, p2, p3, mat_use, out_w)
        # Bright froth crest rolling over the upper lip edge
        if k == 0:
            c0 = sample_center(0.0)
            hw0 = w_top * 0.5
            # low rounded froth lip flow (smooth horizontal/curved, no stiff vertical card!)
            f_c = (c0[0] - fx * 0.18, c0[1] + 0.09, c0[2] - fz * 0.18)
            add_quad_out(
                sc,
                (c0[0] - sx * hw0, c0[1] - 0.02, c0[2] - sz * hw0),
                (c0[0] + sx * hw0, c0[1] - 0.02, c0[2] + sz * hw0),
                (f_c[0] + sx * hw0 * 0.88, f_c[1] + 0.04, f_c[2] + sz * hw0 * 0.88),
                (f_c[0] - sx * hw0 * 0.88, f_c[1] + 0.04, f_c[2] - sz * hw0 * 0.88),
                mat_froth, (0.0, 1.0, 0.0),
            )
        # Foamy splash/froth arc at bottom impact into pool (low outward-sloping saucer lip, NOT vertical sheet!)
        if k == n_segs - 1:
            cb = sample_center(1.0)
            hwb = w_bot * 0.5
            # Curved frothy rim fan spreading gently forward/downward into pool
            p_l0 = (cb[0] - sx * hwb * 1.08, cb[1] + 0.05, cb[2] - sz * hwb * 1.08)
            p_r0 = (cb[0] + sx * hwb * 1.08, cb[1] + 0.05, cb[2] + sz * hwb * 1.08)
            p_r1 = (cb[0] + fx * 1.15 + sx * hwb * 1.30, cb[1] - 0.04, cb[2] + fz * 1.15 + sz * hwb * 1.30)
            p_l1 = (cb[0] + fx * 1.15 - sx * hwb * 1.30, cb[1] - 0.04, cb[2] + fz * 1.15 - sz * hwb * 1.30)
            add_quad_out(sc, p_l0, p_r0, p_r1, p_l1, mat_froth, (fx * 0.2, 1.0, fz * 0.2))


def add_draped_stream_ribbon(sc: MapScene, pts_xz, width: float, lift: float = 0.14,
                             mat: str = "WaterFallDE", mat_core: str = "WaterFallFrothDE"):
    """Smooth terrain-draped curved stream/water ribbon along a polyline (no rectangular boxes)."""
    if len(pts_xz) < 2:
        return
    n = len(pts_xz)
    left_pts, right_pts, mid_pts = [], [], []
    for i in range(n):
        x, z = pts_xz[i]
        if i == 0:
            dx, dz = pts_xz[1][0] - x, pts_xz[1][1] - z
        elif i == n - 1:
            dx, dz = x - pts_xz[i - 1][0], z - pts_xz[i - 1][1]
        else:
            dx, dz = pts_xz[i + 1][0] - pts_xz[i - 1][0], pts_xz[i + 1][1] - pts_xz[i - 1][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            dx, dz, L = 1.0, 0.0, 1.0
        nx, nz = -dz / L, dx / L
        # Slight width taper along stream
        hw = width * 0.5 * (0.92 + 0.16 * math.sin(i * 1.7))
        lx, lz = x + nx * hw, z + nz * hw
        rx, rz = x - nx * hw, z - nz * hw
        left_pts.append((lx, sc.ground_y(lx, lz) + lift, lz))
        right_pts.append((rx, sc.ground_y(rx, rz) + lift, rz))
        mid_pts.append((x, sc.ground_y(x, z) + lift + 0.03, z))
    for i in range(n - 1):
        l0, l1 = left_pts[i], left_pts[i + 1]
        r0, r1 = right_pts[i], right_pts[i + 1]
        m0, m1 = mid_pts[i], mid_pts[i + 1]
        # outer left flow
        add_quad_out(sc, l0, m0, m1, l1, mat, (0.0, 1.0, 0.0))
        # central froth/white core
        ml0 = (0.5 * (l0[0] + m0[0]), 0.5 * (l0[1] + m0[1]) + 0.02, 0.5 * (l0[2] + m0[2]))
        mr0 = (0.5 * (m0[0] + r0[0]), 0.5 * (m0[1] + r0[1]) + 0.02, 0.5 * (m0[2] + r0[2]))
        ml1 = (0.5 * (l1[0] + m1[0]), 0.5 * (l1[1] + m1[1]) + 0.02, 0.5 * (l1[2] + m1[2]))
        mr1 = (0.5 * (m1[0] + r1[0]), 0.5 * (m1[1] + r1[1]) + 0.02, 0.5 * (m1[2] + r1[2]))
        add_quad_out(sc, ml0, m0, m1, ml1, mat_core, (0.0, 1.0, 0.0))
        add_quad_out(sc, m0, mr0, mr1, m1, mat_core, (0.0, 1.0, 0.0))
        # right flow
        add_quad_out(sc, m0, r0, r1, m1, mat, (0.0, 1.0, 0.0))


def build_aqueduct_waterfall():
    # Cycle 4: radius 250m ensures effR=287m (at high quality 1.15x) so Aquaedukt cameras at (580,-7035)
    # and east spillway (591,-7030) always keep this GLB loaded!
    sc = make_scene("ks023_aqueduct_waterfall", (375.0, -6960.0), 255.0)
    M_AQ = "AqueductStoneDE"
    M_AQD = "AqueductStoneDK"
    M_TRIM = "LoewTuffTrimDE"
    M_ROCK = "RockGorgeDE"
    M_ROCKL = "RockGorgeLightDE"
    M_FOAM = "WaterFallDE"
    M_POOL = "WaterPoolDE"

    # --- 1. ROMAN AQUAEDUKT (10 tall open semicircular arches reconciled to real north-edge alignment near KS-022 border) ---
    # Cycle 3: Aligned to real Kassel Aquaedukt line running along x 516.5 -> 594.5, z -7085 -> -7065
    # (continuation of real site at (626,-7059) across KS-022 border; strictly inside KS-023 bbox with
    # >5m clearance from x=600 boundary and >10m from north edge z=-7100, zero overlap with KS-022 masks).
    aq_start = (516.5, -7085.0)
    aq_end = (594.5, -7065.0)
    n_bays = 10
    dx_aq = (aq_end[0] - aq_start[0]) / n_bays
    dz_aq = (aq_end[1] - aq_start[1]) / n_bays
    aq_span = math.hypot(dx_aq, dz_aq)
    aq_ux, aq_uz = dx_aq / aq_span, dz_aq / aq_span
    aq_yaw = math.degrees(math.atan2(-aq_uz, aq_ux))
    pier_pts = [(aq_start[0] + dx_aq * i, aq_start[1] + dz_aq * i) for i in range(n_bays + 1)]

    def aq_top_y(frac):
        # High, nearly level Roman water-channel grade following hillside crest (314.8 m west -> 312.4 m east)
        return 314.8 - frac * 2.4

    for i, (px, pz) in enumerate(pier_pts):
        frac = i / n_bays
        gy_p = sc.ground_y(px, pz)
        y_top_p = aq_top_y(frac)
        y_bot_p = min(gy_p - 3.4, 296.5)
        mat_pier = M_AQ if i % 3 != 1 else "AqueductStoneMidDE"
        # Slimmer tall Roman ashlar pier (width along deck 1.68 m, thickness 2.75 m)
        add_box_w(sc, px, pz, 1.68, 2.75, y_bot_p, y_top_p + 0.08, mat_pier, yaw_deg=aq_yaw)
        # Cycle 5: Stepped, chamfered rusticated stone plinth footing grounded into hillside/streambed
        # (replaces the old flat dark-grey cube). Lower mossy waterline course -> stepped mid ashlar course
        # -> chamfered upper impost slab -> carved corner chamfer buttresses -> irregular moss-basalt boulder skirts.
        add_box_w(sc, px, pz, 2.66, 3.56, y_bot_p - 0.4, gy_p + 0.42, "AqueductMossDE", yaw_deg=aq_yaw)
        add_box_w(sc, px, pz, 2.42, 3.34, gy_p + 0.42, gy_p + 0.92, "AqueductStoneMidDE", yaw_deg=aq_yaw)
        add_box_w(sc, px, pz, 2.12, 3.06, gy_p + 0.92, gy_p + 1.42, M_AQ, yaw_deg=aq_yaw)
        add_box_w(sc, px, pz, 1.90, 2.86, gy_p + 1.42, gy_p + 1.60, M_TRIM, yaw_deg=aq_yaw)
        for c_sx in (-1.0, 1.0):
            for c_sz in (-1.0, 1.0):
                # 45-degree chamfered corner quoins on the stepped plinth (rotated 45 deg about plinth corner)
                lx_q = px + c_sx * 1.00 * math.cos(math.radians(aq_yaw)) + c_sz * 1.44 * math.sin(math.radians(aq_yaw))
                lz_q = pz - c_sx * 1.00 * math.sin(math.radians(aq_yaw)) + c_sz * 1.44 * math.cos(math.radians(aq_yaw))
                add_box_w(sc, lx_q, lz_q, 0.72, 0.72, gy_p + 0.30, gy_p + 1.50, "AqueductStoneMidDE",
                          yaw_deg=aq_yaw + 45.0)
        for (ox, oz, sw_sk, sd_sk, sseed, smat) in (
            (-1.06, 0.05, 1.9, 2.5, 1101 + i * 17, "RockMossBasaltDE"),
            (1.02, -0.15, 1.8, 2.3, 1123 + i * 19, M_ROCK),
            (0.10, -1.50, 2.4, 1.7, 1147 + i * 23, "RockMossBasaltDE"),
            (-0.05, 1.50, 2.3, 1.7, 1171 + i * 29, M_ROCKL),
        ):
            add_sculpted_rock_w(sc, px + ox, pz + oz, sw_sk, sd_sk, gy_p + 0.62 + 0.18 * ((i + int(abs(ox) * 10)) % 3),
                                smat if i % 2 == 0 else (M_ROCK if smat == "RockMossBasaltDE" else smat),
                                yaw_deg=aq_yaw + 16.0 * i, seed=sseed, skirt=3.4, n_sides=6)
        # Pilaster impost capital band at springing level
        y_spring_p = y_top_p - 2.32 - 4.90
        add_box_w(sc, px, pz, 2.14, 3.15, y_spring_p - 0.34, y_spring_p + 0.08, M_TRIM, yaw_deg=aq_yaw)
        # Pier buttress rib halfway up
        add_box_w(sc, px, pz, 1.38, 3.02, gy_p + 3.0, y_spring_p - 0.6,
                  M_AQ if i % 2 == 0 else "AqueductStoneMidDE", yaw_deg=aq_yaw)
    # Continuous water-channel trough (specus) along the entire top deck
    add_box_w(sc, 0.5 * (aq_start[0] + aq_end[0]), 0.5 * (aq_start[1] + aq_end[1]),
              aq_span * (n_bays + 0.25), 2.55, 313.9, 311.8, M_AQD, yaw_deg=aq_yaw)
    for i in range(n_bays):
        frac = (i + 0.5) / n_bays
        y_top = aq_top_y(frac)
        # Cycle 5: subtle block tonal variation - alternate weathered light grey-buff & mid grey-buff ashlar bays
        add_arch_bay_w(sc, pier_pts[i], pier_pts[i + 1], y_top=y_top, thickness=2.55,
                       arch_rise=4.90, spandrel_h=2.32, pier_w=1.68,
                       mat=(M_AQ if i % 2 == 0 else "AqueductStoneMidDE"), mat_trim=M_TRIM, n_voussoirs=12,
                       mat_intrados="AqueductIntradosDE")
    # East spillway outlet cascade & spillway spout stepping gently down the eastern slope
    aq_ex, aq_ez = aq_end
    sp_gy = sc.ground_y(aq_ex + 1.8, aq_ez - 1.5)
    add_box_w(sc, aq_ex + 2.4, aq_ez - 2.0, 5.8, 4.2, sp_gy - 3.0, aq_top_y(1.0) - 0.6, M_AQD, yaw_deg=aq_yaw)
    add_box_w(sc, aq_ex + 3.8, aq_ez - 2.8, 2.3, 2.7, sp_gy - 1.8, aq_top_y(1.0) - 2.4, M_AQ, yaw_deg=aq_yaw)
    # Spillway white-water cascade tumbling down eastern grotto chute from (594,-7065) toward (584,-7040)
    # Cycle 4: smooth draped curved multi-segment water chutes + sculpted basalt flanking rocks (no rectangular boxes!)
    sp_pts = [(593.5, -7063.3), (592.0, -7060.0), (590.2, -7056.6), (588.2, -7053.0), (586.0, -7049.4), (583.4, -7045.6)]
    for k in range(len(sp_pts) - 1):
        cx0, cz0 = sp_pts[k]
        cx1, cz1 = sp_pts[k + 1]
        sgy0 = sc.ground_y(cx0, cz0)
        sgy1 = sc.ground_y(cx1, cz1)
        top0 = max(sgy0 + 1.2, aq_top_y(1.0) - 1.4 - k * 0.90)
        top1 = max(sgy1 + 0.7, aq_top_y(1.0) - 2.3 - k * 0.90)
        add_draped_water_chute(
            sc, (cx0, top0, cz0), (cx1, top1, cz1), w_top=3.6, w_bot=4.1,
            side_dir=(0.92, 0.38), mat_sheet=M_FOAM, mat_froth="WaterFallFrothDE",
            mat_core="WaterFallBlueDE", bow_out=0.28, n_segs=3,
        )
        add_sculpted_rock_w(sc, cx0 + 2.5, cz0 - 1.0, 4.0, 2.9, top0 - 0.25, M_ROCKL,
                            yaw_deg=26.0 + k * 11.0, seed=1501 + k * 17, skirt=3.2, n_sides=6)
        add_sculpted_rock_w(sc, cx0 - 2.3, cz0 + 1.0, 3.6, 2.7, top0 - 0.1, "RockMossBasaltDE",
                            yaw_deg=-18.0 + k * 13.0, seed=1531 + k * 19, skirt=3.2, n_sides=6)
    # Western approach embankment & channel headwall (connecting along ridge from (484,-7092.5) to (516.5,-7085))
    aqw_gy = sc.ground_y(aq_start[0] - 2.0, aq_start[1])
    add_box_w(sc, aq_start[0] - 2.2, aq_start[1] - 0.4, 5.2, 4.4, aqw_gy - 3.5, aq_top_y(0.0) + 0.12, M_AQ, yaw_deg=aq_yaw)
    add_box_w(sc, aq_start[0] - 2.2, aq_start[1] - 0.4, 5.7, 4.9, aq_top_y(0.0) + 0.12, aq_top_y(0.0) + 0.42, M_TRIM, yaw_deg=aq_yaw)
    # Stepped stone headwall embankment linking ridge crest to west pier
    for k_e in range(4):
        t_e = (k_e + 0.5) / 4.0
        ex = 484.0 + (515.5 - 484.0) * t_e
        ez = -7092.0 + (-7085.4 + 7092.0) * t_e
        egy = sc.ground_y(ex, ez)
        eyt = aq_top_y(0.0) - 0.4 - (1.0 - t_e) * 1.4
        add_box_w(sc, ex, ez, 8.2, 3.2, egy - 3.6, max(egy + 1.8, eyt), M_AQ, yaw_deg=aq_yaw)
        if k_e % 2 == 0:
            add_box_w(sc, ex, ez, 8.6, 3.7, max(egy + 1.2, eyt - 0.2), max(egy + 2.1, eyt + 0.35), M_TRIM, yaw_deg=aq_yaw)

    # --- 2. STEINHOEFER WASSERFALL (Cycle 4: Organic sculpted cool-grey/mossy basalt formations + smooth draped cascading water chutes) ---
    # Build a multi-tier continuous weathered cool-grey/mossy basalt gorge from ~(378,-6994) gy 337.1
    # down to a softly rippled stone-rimmed plunge pool ~(409.5,-7043) gy 333.1.
    # NO rectangular box boulders and NO stiff vertical/mist paper quads: every rock is a multi-faceted
    # displaced polyhedral basalt ledge; every cascade is a smooth curved multi-segment water sheet draping
    # over the stepped basalt sill into a frothy plunge pool.
    wf_chute = [
        (378.0, -6994.0, 11.2, 6.8, 339.4, 337.1),
        (382.0, -6999.4, 12.0, 7.2, 338.8, 336.5),
        (386.4, -7005.0, 12.8, 7.6, 338.1, 335.9),
        (390.8, -7010.8, 13.6, 8.0, 337.4, 335.3),
        (395.4, -7016.8, 14.2, 8.2, 336.5, 334.8),
        (400.0, -7022.8, 14.8, 8.4, 335.6, 334.2),
        (404.8, -7029.0, 15.4, 8.6, 335.0, 333.8),
        (409.5, -7035.6, 16.0, 9.0, 334.4, 333.6),
    ]
    # Sculpted irregular basalt ravine walls & terraced basalt columns (no boxes!)
    for idx, (rx, rz, rw, rd, ry_top, gy_i) in enumerate(wf_chute):
        t_frac = idx / (len(wf_chute) - 1)
        # Left & right canyon wall buttresses - cool weathered basalt with mossy alternates
        m_left = "RockGorgeLightDE" if idx % 2 == 0 else "RockMossBasaltDE"
        m_right = "RockGorgeDE" if idx % 2 == 0 else "RockGorgeLightDE"
        # Cycle 9: more faceted, tapered basalt masses (taper 0.44-0.50) instead of monolithic slabs
        add_sculpted_rock_w(sc, rx - rw * 0.40, rz + rd * 0.08, rw * 0.44, rd * 1.02,
                            ry_top + 1.45, m_left, yaw_deg=32.0 + idx * 7.0, seed=101 + idx * 13, skirt=4.2,
                            taper=0.46, n_sides=8)
        add_sculpted_rock_w(sc, rx + rw * 0.40, rz - rd * 0.10, rw * 0.46, rd * 1.02,
                            ry_top + 1.25, m_right, yaw_deg=38.0 + idx * 9.0, seed=151 + idx * 17, skirt=4.2,
                            taper=0.48, n_sides=8)
        # Stepped terraced basalt sill across the chute bed (water drapes over these!)
        m_sill = "RockBasaltDarkDE" if idx % 2 == 0 else "RockWetDarkDE"
        add_sculpted_rock_w(sc, rx - 0.6, rz + 0.4, rw * 0.46, rd * 0.74,
                            ry_top - 0.22, m_sill, yaw_deg=26.0 + idx * 11.0, seed=203 + idx * 19, skirt=3.6,
                            taper=0.52, n_sides=7)
        # Flanking jagged basalt column crags (varied angles & cool grey/ochre/mossy tones)
        if idx % 2 == 0:
            add_sculpted_rock_w(sc, rx - rw * 0.64, rz - 0.7, rw * 0.32, rd * 0.70,
                                ry_top + 1.95, "RockGorgeLightDE", yaw_deg=18.0 + idx * 8.0,
                                seed=251 + idx * 23, skirt=4.5, taper=0.42, n_sides=6)
            add_sculpted_rock_w(sc, rx + rw * 0.66, rz + 1.1, rw * 0.30, rd * 0.68,
                                ry_top + 1.70, "RockMossBasaltDE", yaw_deg=54.0 + idx * 5.0,
                                seed=307 + idx * 29, skirt=4.5, taper=0.42, n_sides=6)
        else:
            add_sculpted_rock_w(sc, rx + rw * 0.52, rz + rd * 0.25, rw * 0.27, rd * 0.58,
                                ry_top + 1.10, "RockGorgeLightDE" if idx % 4 == 1 else "RockMossBasaltDE",
                                yaw_deg=42.0, seed=353 + idx * 31, skirt=3.8, taper=0.44, n_sides=6)
    # Smooth curved cascading water chutes draping OVER each basalt sill into the next basin
    ribbon_hw = 2.45
    for idx in range(len(wf_chute) - 1):
        x0, z0, w0, d0, y0_top, g0 = wf_chute[idx]
        x1, z1, w1, d1, y1_top, g1 = wf_chute[idx + 1]
        dx_r, dz_r = x1 - x0, z1 - z0
        L_r = math.hypot(dx_r, dz_r)
        ux_r, uz_r = dx_r / L_r, dz_r / L_r
        nx_r, nz_r = -uz_r, ux_r  # lateral across chute
        # Upper lip elevation & lower plunge step elevation
        y_c0 = max(sc.ground_y(x0, z0) + 0.55, y0_top + 0.42)
        y_c1 = max(sc.ground_y(x1, z1) + 0.38, y1_top + 0.10)
        p_top = (x0 - nx_r * 0.35 * (1 if idx % 2 == 0 else -1), y_c0, z0 - nz_r * 0.35 * (1 if idx % 2 == 0 else -1))
        p_bot = (x1, y_c1, z1)
        add_draped_water_chute(sc, p_top, p_bot, w_top=ribbon_hw * 1.92, w_bot=ribbon_hw * 2.05,
                               side_dir=(nx_r, nz_r), mat_sheet=M_FOAM,
                               mat_froth="WaterFallFrothDE", mat_core="WaterFallBlueDE",
                               bow_out=0.32 + 0.12 * (idx % 3), n_segs=5)
        # Secondary narrow white-water braid sliding off one rock shoulder
        off_b = ribbon_hw * 1.05 * (1 if idx % 2 == 0 else -1)
        pb_top = (x0 + nx_r * off_b, y_c0 - 0.18, z0 + nz_r * off_b)
        pb_bot = (x1 + nx_r * off_b * 0.82, y_c1 - 0.12, z1 + nz_r * off_b * 0.82)
        # Lateral unit vector perpendicular to the braid flow for width
        bdx, bdz = pb_bot[0] - pb_top[0], pb_bot[2] - pb_top[2]
        bL = max(0.1, math.hypot(bdx, bdz))
        add_draped_water_chute(sc, pb_top, pb_bot, w_top=1.15, w_bot=1.65,
                               side_dir=(-bdz / bL, bdx / bL), mat_sheet=M_FOAM,
                               mat_froth="WaterFallFrothDE", mat_core="WaterFallBlueDE",
                               bow_out=0.16, n_segs=3)
        # Protruding glossy wet basalt rock shelf piercing the main chute so the cascade splits naturally
        mx_l = 0.5 * (x0 + x1)
        mz_l = 0.5 * (z0 + z1)
        my_l = 0.5 * (y_c0 + y_c1)
        add_sculpted_rock_w(sc, mx_l - nx_r * 0.65, mz_l - nz_r * 0.65, 2.9, 2.0,
                            my_l + 0.44, "RockWetDarkDE", yaw_deg=24.0 + idx * 13.0,
                            seed=401 + idx * 37, skirt=2.6, taper=0.44, n_sides=6)
        add_sculpted_rock_w(sc, mx_l + nx_r * 1.65, mz_l + nz_r * 1.65, 2.3, 1.7,
                            my_l + 0.26, "RockGorgeLightDE", yaw_deg=32.0 + idx * 11.0,
                            seed=433 + idx * 41, skirt=2.4, taper=0.45, n_sides=6)
        add_sculpted_rock_w(sc, mx_l - nx_r * 2.25, mz_l - nz_r * 2.25, 2.2, 1.6,
                            my_l + 0.32, "RockMossBasaltDE", yaw_deg=19.0 + idx * 9.0,
                            seed=461 + idx * 43, skirt=2.5, taper=0.45, n_sides=6)
        # Cycle 5: two stepped wet-basalt intermediate splash shelves under the main chute (water splits over them
        # and rebounds in white froth - adds micro-detail & wet highlights to the cascade)
        add_sculpted_rock_w(sc, mx_l - nx_r * 1.10, mz_l - nz_r * 1.10, 1.65, 1.30,
                            my_l + 0.26, "RockWetDarkDE", yaw_deg=14.0 + idx * 17.0,
                            seed=471 + idx * 47, skirt=2.2, taper=0.46, n_sides=6)
        add_sculpted_rock_w(sc, mx_l + nx_r * 0.42, mz_l + nz_r * 0.42, 1.40, 1.15,
                            my_l + 0.14, "RockBasaltDarkDE", yaw_deg=38.0 + idx * 11.0,
                            seed=491 + idx * 53, skirt=2.2, taper=0.46, n_sides=6)

    # --- Cycle 4: Supplementary Steinhöfer Wasserfall sculpted basalt brook visible directly from commons_09 camera ---
    # Camera (308.2,-6982.5, eye +2.2m) looks SOUTH (+z). Keep lens ray 100% clear and place low cool-grey
    # sculpted basalt boulder cascade on the RIGHT third (x 303.8..307.4, z -6974..-6962).
    # Cycle 9c: tight, terrain-hugging wet-basalt stair cascade descending from the hillside (z -6967.6, gy 343.4)
    # straight toward the foreground pond (z -6980.2, gy 340.7), right of the camera axis. Stones sit only
    # 0.1-0.3 m proud of the FSB slope (no tall pedestals) with white-water sheets pouring between each step.
    wf_side = [
        (306.9, -6967.4), (306.6, -6969.0), (306.4, -6970.6), (306.2, -6972.2),
        (305.9, -6973.8), (305.6, -6975.4), (305.4, -6977.0), (305.2, -6978.6),
    ]
    for idx_s, (sx_w, sz_w) in enumerate(wf_side):
        gy_w = sc.ground_y(sx_w, sz_w)
        t_s = idx_s / (len(wf_side) - 1)
        jl = 0.16 * math.sin(idx_s * 2.1 + 0.4)
        jr = 0.18 * math.cos(idx_s * 1.7 + 0.9)
        # Cycle 9d: wide, low overlapping riffle ledges spanning the whole gully (x ~303.4..309.2) so the
        # cascade reads as a continuous rocky rapid flowing over wet stepped basalt into the basin, not
        # isolated boulders standing in open water. Tops only 0.05-0.25 m proud of the FSB slope.
        add_sculpted_rock_w(sc, sx_w - 2.35 + jl, sz_w + 0.10, 2.55 + 0.30 * t_s, 1.92,
                            gy_w + 0.12 + 0.08 * jl, "RockGorgeLightDE" if idx_s % 3 != 1 else "RockMossBasaltDE",
                            yaw_deg=14.0 + idx_s * 23.0, seed=501 + idx_s * 17, skirt=1.9, taper=0.44, n_sides=7)
        add_sculpted_rock_w(sc, sx_w + 0.04 - jl * 0.5, sz_w - 0.30, 2.70 + 0.34 * t_s, 1.78,
                            gy_w + 0.16 + 0.06 * jr, "RockWetDarkDE" if idx_s % 2 == 0 else "RockBasaltDarkDE",
                            yaw_deg=31.0 + idx_s * 29.0, seed=577 + idx_s * 23, skirt=1.8, taper=0.46, n_sides=7)
        add_sculpted_rock_w(sc, sx_w + 2.42 + jr, sz_w + 0.24, 2.48 + 0.32 * t_s, 1.86,
                            gy_w + 0.10 + 0.07 * jr, "RockGorgeLightDE" if idx_s % 3 != 2 else "RockMossBasaltDE",
                            yaw_deg=44.0 + idx_s * 19.0, seed=541 + idx_s * 19, skirt=1.9, taper=0.44, n_sides=7)
        # smaller broken toe stones at the lip of each step
        add_sculpted_rock_w(sc, sx_w - 1.15 + jr, sz_w - 0.95, 1.05, 0.94,
                            gy_w - 0.04, "RockGorgeLightDE" if idx_s % 2 == 0 else "RockWetDarkDE",
                            yaw_deg=58.0 + idx_s * 27.0, seed=593 + idx_s * 29, skirt=1.5, taper=0.42, n_sides=6)
        add_sculpted_rock_w(sc, sx_w + 1.28 - jl, sz_w - 0.98, 1.12, 0.98,
                            gy_w - 0.06, "RockGorgeDE" if idx_s % 2 == 0 else "RockMossBasaltDE",
                            yaw_deg=36.0 + idx_s * 31.0, seed=613 + idx_s * 31, skirt=1.5, taper=0.42, n_sides=6)
        # frothy white water splitting across the middle of the step into two braids
        if idx_s < len(wf_side) - 1:
            nx_w, nz_w = wf_side[idx_s + 1]
            ngy_w = sc.ground_y(nx_w, nz_w)
            wxoff = 0.22 * math.sin(idx_s * 1.9)
            add_draped_water_chute(
                sc,
                (sx_w + wxoff - 0.10, gy_w + 0.07, sz_w - 0.32),
                (nx_w - wxoff + 0.10, ngy_w + 0.03, nz_w + 0.28),
                w_top=1.85 + 0.16 * t_s, w_bot=2.25 + 0.20 * t_s, side_dir=(1.0, 0.0),
                mat_sheet=M_FOAM, mat_froth="WaterFallFrothDE", mat_core="WaterFallBlueDE",
                bow_out=0.24, n_segs=3,
            )
            add_draped_water_chute(
                sc,
                (sx_w + 1.55 - wxoff, gy_w + 0.02, sz_w - 0.20),
                (nx_w + 1.68 + wxoff, ngy_w - 0.02, nz_w + 0.20),
                w_top=0.95 + 0.12 * t_s, w_bot=1.18 + 0.14 * t_s, side_dir=(1.0, 0.0),
                mat_sheet=M_FOAM, mat_froth="WaterFallFrothDE", mat_core="WaterFallBlueDE",
                bow_out=0.12, n_segs=2,
            )
        else:
            add_draped_water_chute(
                sc,
                (sx_w - 0.05, gy_w + 0.05, sz_w - 0.15),
                (sx_w + 0.15, 340.72, sz_w - 0.95),
                w_top=2.25, w_bot=2.70, side_dir=(1.0, 0.0),
                mat_sheet="WaterFallFrothDE", mat_froth="WaterFallFrothDE", mat_core="WaterFallBlueDE",
                bow_out=0.18, n_segs=2,
            )

    # --- Softly rippled stone-rimmed plunge pool & concentric foam ripples at base of cascade ---
    pool_cx, pool_cz = 409.5, -7043.0
    pool_gy = sc.ground_y(pool_cx, pool_cz)
    pool_y = pool_gy + 0.34
    # Concentric polygonal gently-rippled water disc (no rectangular box!)
    n_ring = 22
    for r_i, (rx_p, rz_p, ry_off, rmat) in enumerate([
        (9.2, 5.6, 0.00, M_POOL),
        (7.4, 4.4, 0.025, "WaterPoolDE"),
        (5.0, 3.0, 0.045, "WaterFallBlueDE"),
        (2.7, 1.7, 0.065, "WaterFallDE"),
    ]):
        ring_pts = []
        for k in range(n_ring):
            ang = 2.0 * math.pi * k / n_ring
            # Subtle organic shoreline irregularity + concentric ripples
            wob = 1.0 + 0.07 * math.sin(k * 2.0 + r_i * 1.3) + 0.04 * math.cos(k * 3.0)
            rx_l = pool_cx + math.cos(ang) * rx_p * wob
            rz_l = pool_cz + math.sin(ang) * rz_p * wob
            ry_l = pool_y + ry_off + 0.015 * math.sin(k * 4.0)
            ring_pts.append(_pt_l(sc, rx_l, ry_l, rz_l))
        c_l = _pt_l(sc, pool_cx, pool_y + ry_off + 0.012, pool_cz)
        for k in range(n_ring):
            k2 = (k + 1) % n_ring
            # sky-facing winding
            p_a, p_b = ring_pts[k], ring_pts[k2]
            v1 = (p_a[0] - c_l[0], p_a[1] - c_l[1], p_a[2] - c_l[2])
            v2 = (p_b[0] - c_l[0], p_b[1] - c_l[1], p_b[2] - c_l[2])
            # up in local is +Z
            if v1[0] * v2[1] - v1[1] * v2[0] > 0:
                sc.mesh.add_tri_world(c_l, p_a, p_b, rmat, uvs=[(0.5, 0.5), (1.0, 0.0), (0.0, 1.0)], smooth=True)
            else:
                sc.mesh.add_tri_world(c_l, p_b, p_a, rmat, uvs=[(0.5, 0.5), (0.0, 1.0), (1.0, 0.0)], smooth=True)
    # Concentric white foam ripple rings around splash impact point
    splash_cx, splash_cz = 408.6, -7040.2
    for r_fo, rw_fo, rmat_fo in [(2.3, 0.55, "WaterFallFrothDE"), (3.4, 0.36, "WaterFallDE"), (4.6, 0.24, "WaterFallFrothDE")]:
        for k in range(18):
            a0 = 2.0 * math.pi * k / 18
            a1 = 2.0 * math.pi * (k + 1) / 18
            p0 = (splash_cx + math.cos(a0) * (r_fo - rw_fo * 0.5), pool_y + 0.075, splash_cz + math.sin(a0) * (r_fo - rw_fo * 0.5) * 0.68)
            p1 = (splash_cx + math.cos(a1) * (r_fo - rw_fo * 0.5), pool_y + 0.075, splash_cz + math.sin(a1) * (r_fo - rw_fo * 0.5) * 0.68)
            p2 = (splash_cx + math.cos(a1) * (r_fo + rw_fo * 0.5), pool_y + 0.072, splash_cz + math.sin(a1) * (r_fo + rw_fo * 0.5) * 0.68)
            p3 = (splash_cx + math.cos(a0) * (r_fo + rw_fo * 0.5), pool_y + 0.072, splash_cz + math.sin(a0) * (r_fo + rw_fo * 0.5) * 0.68)
            # Skip occasional segments so ripple rings read as broken organic foam, not rigid circles
            if (k + int(r_fo * 10)) % 5 == 0:
                continue
            add_quad_out(sc, p0, p1, p2, p3, rmat_fo, (0.0, 1.0, 0.0))
    # Irregular sculpted cool-grey basalt boulder rim ringing the plunge pool
    pool_rim = [
        (400.5, -7042.2, 5.0, 3.4, pool_gy + 1.95, "RockGorgeLightDE"),
        (418.2, -7045.5, 5.2, 3.6, pool_gy + 2.15, "RockGorgeDE"),
        (409.0, -7049.2, 6.2, 3.2, pool_gy + 1.55, "RockGorgeLightDE"),
        (400.8, -7035.0, 4.2, 2.9, pool_gy + 1.35, "RockMossBasaltDE"),
        (418.8, -7039.0, 4.4, 3.0, pool_gy + 1.55, "RockGorgeLightDE"),
        (415.8, -7033.8, 3.6, 2.7, pool_gy + 1.30, "RockGorgeDE"),
    ]
    for bi, (bx_p, bz_p, bw_p, bd_p, by_p, bm_p) in enumerate(pool_rim):
        add_sculpted_rock_w(sc, bx_p, bz_p, bw_p, bd_p, by_p, bm_p,
                            yaw_deg=18.0 + bi * 27.0, seed=613 + bi * 31, skirt=4.0, taper=0.46, n_sides=7)
    # Smooth terrain-draped outflow stream ribbons leading east/south-east from the basin (no boxes)
    for k_out, (dx_off, dz_off, ww) in enumerate([
        (0.0, -0.4, 2.1), (2.8, 0.6, 1.9), (5.4, 1.2, 1.7), (7.8, 1.9, 1.5),
    ]):
        # Small curved stream segment between rocks
        pts_a = (416.0 - k_out * 4.4, -7047.2 + k_out * 1.2)
        pts_b = (416.0 - (k_out + 1) * 4.4, -7047.2 + (k_out + 1) * 1.2)
        if k_out % 2 == 0:
            add_sculpted_rock_w(sc, pts_a[0] + 0.8, pts_a[1] + 2.5, 3.1, 2.0, sc.ground_y(pts_a[0], pts_a[1]) + 1.15,
                                "RockGorgeDE", yaw_deg=28.0 + k_out * 15.0, seed=701 + k_out * 13, skirt=3.2, taper=0.46, n_sides=6)
            add_sculpted_rock_w(sc, pts_a[0] - 1.0, pts_a[1] - 2.4, 2.9, 1.9, sc.ground_y(pts_a[0], pts_a[1]) + 1.05,
                                "RockGorgeLightDE", yaw_deg=14.0 + k_out * 12.0, seed=733 + k_out * 17, skirt=3.2, taper=0.46, n_sides=6)
    add_draped_stream_ribbon(sc, [(421.0, -7046.8), (416.5, -7047.6), (412.0, -7048.2)], width=2.4,
                             lift=0.18, mat=M_FOAM, mat_core="WaterFallFrothDE")
    # Viewing terrace / stone steps overlooking cascade (true terrain ~336.1m)
    t_gy = max(sc.ground_y(x, z) for x, z in [(369.5, -7026.0), (374.5, -7022.0), (372.0, -7019.5), (367.0, -7023.5)])
    add_box_w(sc, 371.0, -7022.8, 11.0, 3.8, t_gy - 2.6, t_gy + 0.35, "ParkWallTuffDE", yaw_deg=-28.0)
    for p_i in range(5):
        px_s = 371.0 + (p_i - 2) * 2.3
        pz_s = -7021.0 + (p_i - 2) * 1.22
        add_box_w(sc, px_s, pz_s, 0.44, 3.6, t_gy - 1.5, t_gy + 0.95, "ParkWallTuffDE", yaw_deg=-28.0)
    b_gy = min(sc.ground_y(374.5 + dx, -7020.5 + dz) for dx in (-0.8, 0, 0.8) for dz in (-0.3, 0.3)) - 0.10
    furniture_de.add_german_park_bench(sc, (374.5, -7020.5), base_y=b_gy, yaw=-28.0, length=1.8)

    # --- 3. TEUFELSBRUECKE (Devil's Bridge (260.5,-6937.8) -> (275.4,-6924.4)) ---
    tb0 = (260.5, -6937.8)
    tb1 = (275.4, -6924.4)
    tb_dx, tb_dz = tb1[0] - tb0[0], tb1[1] - tb0[1]
    tb_len = math.hypot(tb_dx, tb_dz)
    tb_ux, tb_uz = tb_dx / tb_len, tb_dz / tb_len
    tb_nx, tb_nz = -tb_uz, tb_ux
    tb_yaw = math.degrees(math.atan2(-tb_uz, tb_ux))
    tb_mx, tb_mz = (tb0[0] + tb1[0]) * 0.5, (tb0[1] + tb1[1]) * 0.5
    end_gy = max(sc.ground_y(*tb0), sc.ground_y(*tb1))
    tb_deck_y = end_gy + 1.55  # raised deck so the rugged arch has bold rise
    # Thick stone deck slab + rugged stepped voussoir spandrels
    add_box_w(sc, tb_mx, tb_mz, tb_len + 2.4, 3.8, tb_deck_y - 0.62, tb_deck_y, "granite_de", yaw_deg=tb_yaw)
    # Heavy rough-tuff side parapets with individual irregular coping blocks (matches commons_02-05,07)
    for side in (-1, 1):
        px = tb_mx + tb_nx * (side * 1.72)
        pz = tb_mz + tb_nz * (side * 1.72)
        add_box_w(sc, px, pz, tb_len + 1.5, 0.80, tb_deck_y - 0.35, tb_deck_y + 1.16, M_AQ, yaw_deg=tb_yaw)
        # Individually protruding uneven rough parapet coping stones
        n_cop = 9
        for ci in range(n_cop):
            tc = (ci + 0.5) / n_cop
            cx_c = px + tb_ux * (tc - 0.5) * (tb_len + 0.8)
            cz_c = pz + tb_uz * (tc - 0.5) * (tb_len + 0.8)
            ch_c = 0.16 + (0.07 if ci % 3 == 0 else (-0.03 if ci % 3 == 1 else 0.03))
            add_box_w(sc, cx_c, cz_c, (tb_len + 1.4) / n_cop - 0.08, 0.96 + (0.08 if ci % 2 == 0 else -0.04),
                      tb_deck_y + 1.12, tb_deck_y + 1.18 + ch_c, M_TRIM, yaw_deg=tb_yaw)
    # Bold open semicircular rough-tuff arch spanning the full ~20m gorge (arch_rise 4.45 m)
    # Cycle 3: deep warm-brown TeufelIntradosDE soffit (higher bounce contrast than black) + keystone trim
    add_arch_bay_w(sc, tb0, tb1, y_top=tb_deck_y - 0.62, thickness=3.65,
                   arch_rise=4.45, spandrel_h=1.20, pier_w=3.6,
                   mat=M_AQ, mat_trim=M_TRIM, n_voussoirs=11,
                   mat_intrados="TeufelIntradosDE")
    # Massive battered rough-tuff abutment piers & flanking buttresses buried deep into gorge banks
    for (ax, az) in (tb0, tb1):
        agy_w = sc.ground_y(ax, az)
        # Cycle 5: mossy weathered waterline base course under each abutment
        add_box_w(sc, ax, az, 5.95, 5.75, agy_w - 6.6, agy_w + 0.55, "AqueductMossDE", yaw_deg=tb_yaw)
        add_box_w(sc, ax, az, 5.4, 5.2, agy_w - 6.0, tb_deck_y - 0.12, M_AQD, yaw_deg=tb_yaw)
        add_box_w(sc, ax, az, 5.9, 5.7, tb_deck_y - 0.30, tb_deck_y + 0.14, M_TRIM, yaw_deg=tb_yaw)
        # Battered triangular-ish buttress rib on both faces of each abutment
        for side in (-1, 1):
            bx_b = ax + tb_nx * side * 2.55
            bz_b = az + tb_nz * side * 2.55
            add_box_w(sc, bx_b, bz_b, 3.6, 1.4, agy_w - 4.5, tb_deck_y - 1.4, M_AQ, yaw_deg=tb_yaw)
    # Stone approach stair flight on SW bank leading up from camera path to bridge abutment (commons_02/04/05)
    tb_sw_x, tb_sw_z = tb0[0] - tb_ux * 8.0, tb0[1] - tb_uz * 8.0
    for st_i in range(6):
        d_st = 1.6 + st_i * 1.05
        sx_tb = tb0[0] - tb_ux * d_st
        sz_tb = tb0[1] - tb_uz * d_st
        sgy_tb = sc.ground_y(sx_tb, sz_tb)
        top_tb = max(sgy_tb + 0.16, tb_deck_y - 0.04 - st_i * 0.20)
        add_box_w(sc, sx_tb, sz_tb, 1.25, 3.4, min(sgy_tb - 1.6, top_tb - 1.4), top_tb, "granite_de", yaw_deg=tb_yaw)
        # Low rough-tuff cheek walls flanking steps
        for side in (-1, 1):
            add_box_w(sc, sx_tb + tb_nx * side * 1.85, sz_tb + tb_nz * side * 1.85, 1.35, 0.55,
                      min(sgy_tb - 1.4, top_tb - 1.6), top_tb + 0.78, M_AQ, yaw_deg=tb_yaw)
    # Dramatic sculpted cool-grey basalt crag outcrops flanking the gorge stream under & around the bridge
    g_gy = sc.ground_y(tb_mx, tb_mz)
    # Irregular sculpted riverbed ledge beneath arch (no box)
    add_sculpted_rock_w(sc, tb_mx, tb_mz, 14.5, 4.2, g_gy + 0.10, "RockBasaltDarkDE",
                        yaw_deg=tb_yaw + 38.0, seed=811, skirt=3.2, taper=0.60, n_sides=8)
    # Cycle 8: low wet-basalt stream-bed splash shelves only (the 5 large under-arch blocks were removed to
    # open the arch soffit; now just three tapered low shelves sit at stream level under the opening).
    y_crown_tb = (tb_deck_y - 0.62) - 1.20
    for idx_c, (cu_off, cw_tb, cd_tb, cy_lift, cyaw_off, cmat) in enumerate([
        (-2.6, 3.2, 2.0, 1.05, 18.0, "RockWetDarkDE"),
        (0.2, 3.0, 1.9, 0.90, -12.0, "RockBasaltDarkDE"),
        (2.8, 3.0, 2.0, 1.00, 24.0, "RockWetDarkDE"),
    ]):
        lx_c = tb_mx + tb_ux * cu_off + tb_nx * 0.10
        lz_c = tb_mz + tb_uz * cu_off + tb_nz * 0.10
        add_sculpted_rock_w(sc, lx_c, lz_c, cw_tb, cd_tb, g_gy + cy_lift,
                            cmat, yaw_deg=tb_yaw + cyaw_off, seed=821 + idx_c * 17, skirt=3.0, taper=0.72, n_sides=6)
    # Small rough masonry voussoir chips / projecting blocks under arch
    for k_v in (-3, -2, -1, 1, 2, 3):
        vx_b = tb_mx + tb_ux * (k_v * 2.35)
        vz_b = tb_mz + tb_uz * (k_v * 2.35)
        vy_b = y_crown_tb - 0.42 * (k_v * k_v) * 0.16
        for side in (-1, 1):
            add_box_w(sc, vx_b + tb_nx * side * 1.85, vz_b + tb_nz * side * 1.85, 0.72, 0.28,
                      vy_b - 0.36, vy_b + 0.26, M_TRIM, yaw_deg=tb_yaw)
    # Cycle 7: SE flank crags pushed out of the downstream viewing corridor (|u| >= 9.5 m from bridge centre)
    # and capped at/below deck height so the full Teufelsbruecke arch is unobstructed from sv_commons_02/03/04/05
    # and hero_teufelsbruecke_gorge; NW backdrop crags lowered to sit just below the deck skyline.
    crag_specs = [
        (tb_mx - tb_nx * 8.2 - tb_ux * 10.2, tb_mz - tb_nz * 8.2 - tb_uz * 10.2, 7.6, 6.2, g_gy + 1.7, M_ROCKL, 24.0),
        (tb_mx + tb_nx * 8.0 - tb_ux * 3.2, tb_mz + tb_nz * 8.0 - tb_uz * 3.2, 8.4, 6.4, g_gy + 1.5, M_ROCK, -34.0),
        (tb_mx - tb_nx * 9.5 + tb_ux * 17.5, tb_mz - tb_nz * 9.5 + tb_uz * 17.5, 6.4, 5.4, g_gy + 1.4, M_ROCK, 12.0),
        (tb_mx + tb_nx * 8.4 + tb_ux * 3.8, tb_mz + tb_nz * 8.4 + tb_uz * 3.8, 8.8, 6.2, g_gy + 1.7, M_ROCKL, 48.0),
        (tb_mx - tb_nx * 10.5 - tb_ux * 15.6, tb_mz - tb_nz * 10.5 - tb_uz * 15.6, 8.8, 5.8, g_gy + 2.4, M_ROCK, -18.0),
        (tb_mx + tb_nx * 9.5 - tb_ux * 9.6, tb_mz + tb_nz * 9.5 - tb_uz * 9.6, 8.2, 5.6, g_gy + 1.6, M_ROCKL, 38.0),
    ]
    for ci_cr, (rx, rz, rw, rd, ry, rm, ryw) in enumerate(crag_specs):
        add_sculpted_rock_w(sc, rx, rz, rw, rd, ry, rm, yaw_deg=ryw, seed=853 + ci_cr * 23, skirt=5.0, n_sides=7)
    # Cycle 5: Extra sunlit cool-grey sculpted basalt crag terraces on the EAST/NW gorge wall behind the bridge
    # (fills the dark overhanging-tree void so the gorge background reads as sunlit rocky slope instead of black canopy)
    for ci_ex, (cu_x, cn_x, cw_x, cd_x, cy_x, cm_x, yaw_x) in enumerate([
        (-9.8, 8.6, 8.4, 5.4, g_gy + 2.1, M_ROCKL, 30.0),
        (0.4, 9.8, 9.0, 5.8, g_gy + 2.5, M_ROCK, -16.0),
        (9.4, 8.8, 8.2, 5.2, g_gy + 2.2, M_ROCKL, 22.0),
        (-11.2, 5.2, 7.2, 4.8, g_gy + 1.8, M_ROCK, -28.0),
    ]):
        ex_x = tb_mx + tb_nx * cn_x + tb_ux * cu_x
        ex_z = tb_mz + tb_nz * cn_x + tb_uz * cu_x
        add_sculpted_rock_w(sc, ex_x, ex_z, cw_x, cd_x, cy_x, cm_x,
                            yaw_deg=tb_yaw + yaw_x, seed=893 + ci_ex * 29, skirt=5.2, n_sides=7)
    # Smooth curved white-water gorge stream draped along the gorge bed under the arch (no boxes)
    gorge_stream_pts = [
        (tb_mx - tb_ux * 10.5, tb_mz - tb_uz * 10.5),
        (tb_mx - tb_ux * 5.2, tb_mz - tb_uz * 5.2),
        (tb_mx, tb_mz),
        (tb_mx + tb_ux * 5.2, tb_mz + tb_uz * 5.2),
        (tb_mx + tb_ux * 10.5, tb_mz + tb_uz * 10.5),
    ]
    add_draped_stream_ribbon(sc, gorge_stream_pts, width=2.6, lift=0.30,
                             mat=M_FOAM, mat_core="WaterFallFrothDE")
    # Sculpted cool-grey basalt cascade step under the SE gorge lip (visible in commons_02/09 views)
    add_sculpted_rock_w(sc, tb_mx + tb_nx * 5.2, tb_mz + tb_nz * 5.2, 8.5, 6.2, g_gy + 3.4,
                        M_ROCKL, yaw_deg=30.0, seed=881, skirt=4.0, n_sides=7)
    add_sculpted_rock_w(sc, tb_mx + tb_nx * 4.6, tb_mz + tb_nz * 4.6, 6.0, 4.4, g_gy + 2.2,
                        "RockWetDarkDE", yaw_deg=22.0, seed=887, skirt=3.5, n_sides=6)

    # --- 4. PLUTOGROTTE ((246.2, -6987.7), footprint ~15 x 34 m, Cycle 4: lifted warm vaulted niches + sculpted basalt flanks) ---
    px_c, pz_c = 246.2, -6987.7
    pgy = sc.ground_y(px_c, pz_c)
    # Anchor top at west hillside rim elevation (~359.6) so east cliff facade stands ~11.5 m proud above eastern terrain (~348.0)
    pg_top = pgy + 9.4
    # Stepped travertine plinth base facing east
    add_box_w(sc, px_c + 1.2, pz_c, 15.2, 34.4, pgy - 4.0, pgy - 1.2, M_AQD, yaw_deg=0.0)
    # Main rusticated cool-grey basalt core block
    add_box_w(sc, px_c + 1.0, pz_c, 14.2, 33.4, pgy - 1.2, pg_top, M_ROCK, yaw_deg=0.0)
    # Ashlar travertine quoin pilasters along east facade corners & dividing bays
    for qz in (-16.6, -9.8, -2.2, 2.2, 9.8, 16.6):
        pz_q = pz_c + qz * 0.5
        add_box_w(sc, px_c + 8.25, pz_q, 1.05, 1.55, pgy - 3.6, pg_top + 0.15, M_TRIM, yaw_deg=0.0)
    # 3 monumental Roman arched vault niches on the EAST face (facing +x, camera at 277,-6992)
    for k in (-1, 0, 1):
        nz_i = pz_c + k * 8.2
        # Cycle 4: Warm lit weathered-tuff vaulted back plane flush with core wall (LoewTuffVaultDE, never black)
        add_box_w(sc, px_c + 8.12, nz_i, 0.18, 4.9, pgy - 0.6, pgy + 5.4, "LoewTuffVaultDE", yaw_deg=0.0)
        # Heavy stone arch surround jambs projecting 0.7m proud of core wall (dressed travertine)
        for jz in (-2.85, 2.85):
            add_box_w(sc, px_c + 8.45, nz_i + jz, 0.88, 0.92, pgy - 3.2, pgy + 5.55, M_AQ, yaw_deg=0.0)
            # Inner return reveal pier facing into niche
            add_box_w(sc, px_c + 8.26, nz_i + jz * 0.76, 0.52, 0.48, pgy - 0.6, pgy + 5.15, M_TRIM, yaw_deg=0.0)
        # Stone semicircular arch spandrel + projecting voussoir ring around each vault opening facing east (+x)
        for v_i in range(8):
            a0 = math.pi * (v_i / 8.0)
            a1 = math.pi * ((v_i + 1) / 8.0)
            r_in = 2.45
            r_out = 3.15
            c_y0 = pgy + 5.35
            z0q, y0q = nz_i - math.cos(a0) * r_in, c_y0 + math.sin(a0) * r_in
            z1q, y1q = nz_i - math.cos(a1) * r_in, c_y0 + math.sin(a1) * r_in
            z0o, y0o = nz_i - math.cos(a0) * r_out, c_y0 + math.sin(a0) * r_out
            z1o, y1o = nz_i - math.cos(a1) * r_out, c_y0 + math.sin(a1) * r_out
            add_quad_out(sc, (px_c + 8.45, y0q, z0q), (px_c + 8.45, y1q, z1q),
                         (px_c + 8.45, y1o, z1o), (px_c + 8.45, y0o, z0o), M_TRIM, (1.0, 0.0, 0.0))
            # Intrados soffit of vault arch: warm travertine connecting core plane (8.18) to projecting arch face (8.45)
            add_quad_out(sc, (px_c + 8.18, y0q, z0q), (px_c + 8.18, y1q, z1q),
                         (px_c + 8.45, y1q, z1q), (px_c + 8.45, y0q, z0q), "TravertineWarmDE",
                         (0.0, -0.8, (nz_i - 0.5 * (z0q + z1q))))
            # Keystone / crown voussoir relief block on each arch ring
            if v_i == 3 or v_i == 4:
                az_m = 0.5 * (z0q + z1q)
                ay_m = 0.5 * (y0q + y1q)
                add_box_w(sc, px_c + 8.50, az_m, 0.30, 0.72, ay_m - 0.35, ay_m + 0.35, M_AQ, yaw_deg=0.0)
        # Inner vault narrow arched doorway recess (lifted warm dark stone, PlutoDoorwayDE) + travertine door jambs
        add_box_w(sc, px_c + 8.24, nz_i, 0.26, 1.75, pgy + 0.35, pgy + 3.75, "PlutoDoorwayDE", yaw_deg=0.0)
        for dz_d in (-1.08, 1.08):
            add_box_w(sc, px_c + 8.30, nz_i + dz_d, 0.42, 0.36, pgy - 0.5, pgy + 4.05, M_TRIM, yaw_deg=0.0)
        add_box_w(sc, px_c + 8.30, nz_i, 0.42, 2.85, pgy + 3.85, pgy + 4.25, M_TRIM, yaw_deg=0.0)
        # Stone ledge / altar plinth inside each vault niche
        add_box_w(sc, px_c + 8.22, nz_i, 0.55, 3.0, pgy + 0.55, pgy + 1.05, M_TRIM, yaw_deg=0.0)
        # Sculpted irregular cool-grey basalt rock pillars flanking each vault niche
        add_sculpted_rock_w(sc, px_c + 8.45, nz_i + 4.10, 1.55, 1.65, pg_top - 0.3,
                            M_ROCKL, yaw_deg=8.0 + k * 12.0, seed=901 + k * 19, skirt=3.8, n_sides=6)
    # Top cornice, stone parapet & crenellation merlons along roof edge of Plutogrotte
    add_box_w(sc, px_c + 1.0, pz_c, 15.0, 34.2, pg_top - 0.15, pg_top + 0.68, M_TRIM, yaw_deg=0.0)
    for m in range(15):
        add_box_w(sc, px_c + 8.25, pz_c - 16.2 + m * 2.315, 0.62, 1.25, pg_top + 0.68, pg_top + 1.65, M_AQ, yaw_deg=0.0)
        add_box_w(sc, px_c - 6.25, pz_c - 16.2 + m * 2.315, 0.62, 1.25, pg_top + 0.68, pg_top + 1.65, M_AQ, yaw_deg=0.0)
    # North & south tall end walls (matching OSM polygon z=-7005.5 & z=-6968.5)
    add_box_w(sc, px_c + 1.0, pz_c - 16.5, 14.2, 3.2, pgy - 4.0, pg_top + 0.25, M_AQ, yaw_deg=0.0)
    add_box_w(sc, px_c + 1.0, pz_c + 16.5, 14.2, 3.2, pgy - 4.0, pg_top + 0.25, M_AQ, yaw_deg=0.0)
    # Broad stone external stair descending east from grotto terrace (from x=255.0 to x=265.5 at z=-6987.7)
    for st_g in range(8):
        gx_st = 255.6 + st_g * 1.12
        ggy_st = sc.ground_y(gx_st, pz_c)
        top_st = max(ggy_st + 0.16, pgy + 3.25 - st_g * 0.42)
        add_box_w(sc, gx_st, pz_c, 1.35, 4.8, min(ggy_st - 1.5, top_st - 1.6), top_st, "TravertineLightDE", yaw_deg=0.0)
        for side_s in (-1, 1):
            add_box_w(sc, gx_st, pz_c + side_s * 2.52, 1.42, 0.52, min(ggy_st - 1.4, top_st - 1.8),
                      top_st + 0.62, M_TRIM, yaw_deg=0.0)
    # Flanking sculpted irregular basalt rock outcrops & buttresses anchoring grotto into the slope
    for idx_g, (rx_g, rz_g, rw_g, rd_g, ry_g, rm_g) in enumerate([
        (px_c - 6.4, pz_c - 12.5, 5.0, 7.2, pgy + 7.2, M_ROCKL),
        (px_c - 6.5, pz_c + 12.0, 5.0, 7.4, pgy + 7.0, M_ROCK),
        (px_c + 8.4, pz_c - 14.2, 3.8, 4.4, pgy + 6.2, M_ROCK),
        (px_c + 8.4, pz_c + 14.0, 3.8, 4.4, pgy + 6.0, M_ROCKL),
    ]):
        add_sculpted_rock_w(sc, rx_g, rz_g, rw_g, rd_g, ry_g, rm_g,
                            yaw_deg=8.0 + idx_g * 17.0, seed=931 + idx_g * 23, skirt=4.2, n_sides=7)

    # --- 5. CESTIUSPYRAMIDE ((516.4, -6908.7), gy=322.4, Cycle 3 enriched Roman steep pyramid) ---
    cx_c, cz_c = 516.4, -6908.7
    c_gy = sc.ground_y(cx_c, cz_c)
    # 3 stepped travertine podium courses + plinth
    add_box_w(sc, cx_c, cz_c, 7.4, 7.4, c_gy - 3.2, c_gy + 1.05, "TravertineWarmDE", yaw_deg=8.0)
    add_box_w(sc, cx_c, cz_c, 6.6, 6.6, c_gy + 1.05, c_gy + 2.55, "TravertineLightDE", yaw_deg=8.0)
    add_box_w(sc, cx_c, cz_c, 5.65, 5.65, c_gy + 2.55, c_gy + 4.45, "TravertineLightDE", yaw_deg=8.0)
    # Projecting cornice slab with warm travertine frieze
    add_box_w(sc, cx_c, cz_c, 6.35, 6.35, c_gy + 4.35, c_gy + 4.92, M_TRIM, yaw_deg=8.0)
    add_box_w(sc, cx_c, cz_c, 5.55, 5.55, c_gy + 4.92, c_gy + 5.35, "TravertineWarmDE", yaw_deg=8.0)
    # Recessed arched doorway facing SW (camera 502.5,-6929 looking SE hdg 145.6 -> sees +x / -z? Wait SW corner faces
    # back toward camera: put doorway on WEST face (-x) and SOUTH face (-z)? Camera at (502.5,-6929) is NW of monument (dx=+13.9, dz=+20.3 -> east & south +z)!
    # Camera looks SE (+x,+z) so visible faces are WEST (-x) and NORTH (-z)!
    add_box_w(sc, cx_c - 2.86, cz_c, 0.42, 2.2, c_gy + 0.6, c_gy + 3.55, "LoewTuffDarkDE", yaw_deg=8.0)
    add_box_w(sc, cx_c - 2.98, cz_c, 0.30, 2.65, c_gy + 3.45, c_gy + 4.35, M_TRIM, yaw_deg=8.0)
    add_box_w(sc, cx_c, cz_c - 2.86, 2.2, 0.42, c_gy + 0.6, c_gy + 3.55, "LoewTuffDarkDE", yaw_deg=8.0)
    add_box_w(sc, cx_c, cz_c - 2.98, 2.65, 0.30, c_gy + 3.45, c_gy + 4.35, M_TRIM, yaw_deg=8.0)
    # Corner stone pilaster strips on podium faces
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_box_w(sc, cx_c + sx * 2.72, cz_c + sz * 2.72, 0.42, 0.42, c_gy + 1.05, c_gy + 4.5,
                      "TravertineWarmDE", yaw_deg=8.0)
    # Steep smooth pyramid (base 2.78 m half-width matching frieze top 5.55/2=2.775)
    add_pyramid_spire_w(sc, cx_c, cz_c, 2.76, 2.76, c_gy + 5.30, c_gy + 14.85, "TravertineLightDE",
                        yaw_deg=8.0, finial_top=True, mat_finial="LoewGoldFinialDE")
    # Horizontal weathered travertine stringcourses across pyramid faces
    for f_p in (0.28, 0.56, 0.80):
        yp = c_gy + 5.30 + (14.85 - 5.30) * f_p
        hwp = 2.76 * (1.0 - f_p) + 0.14
        add_box_w(sc, cx_c, cz_c, hwp * 2.0, hwp * 2.0, yp - 0.12, yp + 0.12, "TravertineWarmDE", yaw_deg=8.0)
    # 4 corner hip edge ribs on pyramid
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_box_w(sc, cx_c + sx * 1.35, cz_c + sz * 1.35, 0.22, 0.22, c_gy + 6.2, c_gy + 12.6,
                      "TravertineWarmDE", yaw_deg=8.0)

    # --- 6. GRABMAL DES VERGIL ((522.5, -7016.8), true gy=313.7, Cycle 3 enriched Roman mausoleum) ---
    vx_c, vz_c = 522.5, -7016.8
    v_gy = sc.ground_y(vx_c, vz_c)
    # 2-step podium surrounded by low platform
    add_box_w(sc, vx_c, vz_c, 7.4, 6.6, v_gy - 3.2, v_gy + 0.60, "TravertineWarmDE", yaw_deg=10.0)
    add_box_w(sc, vx_c, vz_c, 6.2, 5.4, v_gy + 0.60, v_gy + 1.18, "TravertineLightDE", yaw_deg=10.0)
    # Main square cella body
    add_box_w(sc, vx_c, vz_c, 4.6, 4.0, v_gy + 1.05, v_gy + 5.45, "TravertineLightDE", yaw_deg=10.0)
    # Corner pilasters
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_box_w(sc, vx_c + sx * 2.14, vz_c + sz * 1.84, 0.60, 0.60, v_gy + 1.05, v_gy + 5.50, M_TRIM, yaw_deg=10.0)
    # Recessed arched niches & dark doorway facing NW (camera 507,-7032 -> dx=+15.5,dz=+15.2 looking SE; sees west -x & north -z faces)
    add_box_w(sc, vx_c - 2.30, vz_c, 0.26, 1.72, v_gy + 1.05, v_gy + 4.05, "LoewTuffDarkDE", yaw_deg=10.0)
    add_box_w(sc, vx_c - 2.44, vz_c, 0.22, 2.05, v_gy + 4.15, v_gy + 4.65, M_TRIM, yaw_deg=10.0)
    add_box_w(sc, vx_c, vz_c - 2.00, 1.72, 0.26, v_gy + 1.05, v_gy + 4.05, "LoewTuffDarkDE", yaw_deg=10.0)
    add_box_w(sc, vx_c, vz_c - 2.14, 2.05, 0.22, v_gy + 4.15, v_gy + 4.65, M_TRIM, yaw_deg=10.0)
    # Molded entablature cornice overhanging cella
    add_box_w(sc, vx_c, vz_c, 5.15, 4.55, v_gy + 5.25, v_gy + 5.72, "TravertineWarmDE", yaw_deg=10.0)
    add_box_w(sc, vx_c, vz_c, 5.55, 4.95, v_gy + 5.72, v_gy + 6.10, M_TRIM, yaw_deg=10.0)
    # Steep pyramidion roof + corner acroteria + gilded urn finial
    add_pyramid_spire_w(sc, vx_c, vz_c, 2.15, 1.90, v_gy + 6.08, v_gy + 9.55, "TravertineLightDE",
                        yaw_deg=10.0, finial_top=True, mat_finial="LoewGoldFinialDE")
    for f_v in (0.35, 0.68):
        yv = v_gy + 6.08 + (9.55 - 6.08) * f_v
        hwv = 2.15 * (1.0 - f_v) + 0.12
        add_box_w(sc, vx_c, vz_c, hwv * 2.0, hwv * 1.76, yv - 0.10, yv + 0.10, "TravertineWarmDE", yaw_deg=10.0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ax_v = vx_c + sx * 2.15
            az_v = vz_c + sz * 1.90
            add_box_w(sc, ax_v, az_v, 0.44, 0.44, v_gy + 6.05, v_gy + 6.52, M_TRIM, yaw_deg=10.0)
            add_cylinder_w(sc, ax_v, az_v, v_gy + 6.52, v_gy + 6.92, 0.18, "LoewGoldFinialDE", segs=8, cap_top=True)

    # --- 7. EREMITAGE DES SOKRATES ((355.5, -6810.4), gy=345.5) ---
    sx_c, sz_c = 355.5, -6810.4
    s_gy = sc.ground_y(sx_c, sz_c)
    add_cylinder_w(sc, sx_c, sz_c, s_gy - 2.8, s_gy + 3.8, 3.0, M_TRIM, segs=16, cap_top=True)
    add_cylinder_w(sc, sx_c - 0.2, sz_c, s_gy + 3.55, s_gy + 4.45, 3.35, "TravertineLightDE", segs=16, cap_top=True)
    add_box_w(sc, sx_c + 2.72, sz_c + 1.0, 1.4, 2.0, s_gy - 0.5, s_gy + 3.0, "LoewTuffDarkDE", yaw_deg=-35.0)
    add_box_w(sc, sx_c + 3.30, sz_c + 1.32, 0.75, 2.4, s_gy - 0.4, s_gy + 0.85, "TravertineLightDE", yaw_deg=-35.0)
    for side in (-1, 1):
        add_cylinder_w(sc, sx_c + 2.6 - side * 1.1, sz_c + 0.6 + side * 1.05, s_gy - 1.2, s_gy + 3.5, 0.34, "TravertineLightDE", segs=10, cap_top=True)
    # Cycle 5: Enriched classical park-ruin details around the Sokrates Eremitage rotunda:
    # a broken peristyle ring of weathered travertine column stubs on moulded plinths, two fallen drums,
    # and dressed kerb stones flanking the approach gravel walk from the c01 viewpoint.
    for (ec_x, ec_z, ec_h) in [
        (353.89, -6805.98, 1.35), (351.43, -6808.05, 0.85), (350.87, -6811.22, 2.05),
        (352.48, -6814.00, 0.65), (355.50, -6815.10, 1.60), (358.52, -6814.00, 1.05),
    ]:
        ec_gy = sc.ground_y(ec_x, ec_z)
        add_box_w(sc, ec_x, ec_z, 0.96, 0.96, ec_gy - 0.8, ec_gy + 0.30, "TravertineWarmDE", yaw_deg=16.0)
        add_box_w(sc, ec_x, ec_z, 0.78, 0.78, ec_gy + 0.30, ec_gy + 0.42, M_TRIM, yaw_deg=16.0)
        add_cylinder_w(sc, ec_x, ec_z, ec_gy + 0.36, ec_gy + 0.42 + ec_h, 0.36, "TravertineLightDE", segs=10, cap_top=True)
        add_cylinder_w(sc, ec_x, ec_z, ec_gy + 0.42 + ec_h - 0.10, ec_gy + 0.42 + ec_h + 0.04, 0.42,
                       "TravertineWarmDE", segs=10, cap_top=True)
    for (fd_x, fd_z, fd_yaw, fd_len) in [(358.25, -6809.75, 28.0, 1.25), (352.15, -6811.85, -62.0, 1.05)]:
        fd_gy = sc.ground_y(fd_x, fd_z)
        add_box_w(sc, fd_x, fd_z, fd_len, 0.62, fd_gy - 0.05, fd_gy + 0.58, "TravertineLightDE", yaw_deg=fd_yaw)
    for (ek_x, ek_z, ek_yaw) in [
        (362.33, -6808.04, 25.0), (360.71, -6805.40, 25.0), (361.05, -6808.82, 25.0), (359.43, -6806.18, 25.0),
        (359.78, -6809.60, 25.0), (358.16, -6806.96, 25.0), (358.50, -6810.38, 25.0), (356.89, -6807.74, 25.0),
        (357.23, -6811.16, 25.0), (355.61, -6808.51, 25.0),
    ]:
        ek_gy = sc.ground_y(ek_x, ek_z)
        add_box_w(sc, ek_x, ek_z, 0.95, 0.34, ek_gy - 0.5, ek_gy + 0.17, M_TRIM, yaw_deg=ek_yaw)

    # --- 8. Footbridge over cascade channel (OSM footway bridge near 339,-7003 -> 345,-6998) ---
    fb0, fb1 = (337.5, -7004.5), (345.5, -6998.0)
    fb_mx, fb_mz = 341.5, -7001.25
    fb_gy0, fb_gy1 = sc.ground_y(*fb0), sc.ground_y(*fb1)
    fb_y = max(fb_gy0, fb_gy1) + 0.45
    add_box_w(sc, fb_mx, fb_mz, 9.4, 2.2, fb_y - 0.35, fb_y, "granite_de", yaw_deg=-42.0)
    for side in (-1, 1):
        # bridge low parapets
        add_box_w(sc, fb_mx + side * 0.95 * math.sin(math.radians(-42.0)), fb_mz + side * 0.95 * math.cos(math.radians(-42.0)),
                  9.2, 0.24, fb_y, fb_y + 0.85, M_AQ, yaw_deg=-42.0)
    # bridge abutments grounded
    for (ax_b, az_b) in (fb0, fb1):
        add_box_w(sc, ax_b, az_b, 2.0, 2.6, sc.ground_y(ax_b, az_b) - 2.6, fb_y, M_AQ, yaw_deg=-42.0)

    # --- 9. Organic park hedges + benches around Aquaedukt & Teufelsbruecke ---
    sc.add_hedge([(318.0, -7022.0), (348.0, -7006.0), (378.0, -6988.0)], height=1.15, width=0.85, style="privet_trimmed", seed=23)
    for (bx, bz, byaw) in [(350.5, -6994.0, 30.0), (263.0, -6941.0, -48.0), (336.0, -7008.5, 15.0)]:
        if sc.is_asphalt(bx, bz):
            continue
        by = min(sc.ground_y(bx + dx, bz + dz) for dx in (-0.8, 0, 0.8) for dz in (-0.3, 0.3)) - 0.12
        furniture_de.add_german_park_bench(sc, (bx, bz), base_y=by, yaw=byaw, length=1.8)

    # --- 10. Native trees around Aqueduct, Waterfall, Teufelsbruecke, Plutogrotte, monuments ---
    # Cycle 5: blocking trees adjacent to Teufelsbruecke gorge & Steinhoefel Wasserfall cameras relocated
    # to clean, off-sightline ridge spots; two tall native conifers frame the c01 Eremitage valley view.
    tree_list = [
        # Waterfall / Aqueduct ridge (kept)
        (332.0, -7032.0, "oak", 1.05), (346.0, -7018.0, "linden", 0.95),
        (422.0, -6984.0, "oak", 1.05), (436.0, -6986.0, "conifer", 1.15),
        (424.0, -7008.0, "oak", 1.0), (432.0, -7024.0, "linden", 0.95),
        (392.0, -7048.0, "conifer", 1.2), (366.0, -7040.0, "oak", 1.1),
        (414.0, -7064.0, "oak", 1.15), (440.0, -7054.0, "conifer", 1.1),
        # Relocated (were blocking wf / gorge sightlines)
        (336.0, -6994.0, "oak", 1.05), (346.0, -7044.0, "oak", 1.1),
        (320.0, -7002.0, "linden", 0.95), (352.0, -6952.0, "oak", 1.0),
        (322.0, -6978.0, "conifer", 1.05), (310.0, -7010.0, "oak", 1.05),
        (346.0, -6984.0, "linden", 0.95), (300.0, -7000.0, "oak", 1.05),
        (288.0, -6976.0, "conifer", 1.05), (330.0, -6970.0, "linden", 0.95),
        (274.0, -6998.0, "conifer", 1.05),
        # Gluberg / Plutogrotte west ridge & Cestius/Vergil slopes
        (226.0, -7006.0, "oak", 1.15), (224.0, -6972.0, "conifer", 1.1),
        (260.0, -7008.0, "linden", 1.0), (262.0, -6966.0, "oak", 1.05),
        (218.0, -6990.0, "oak", 1.1), (236.0, -6984.0, "oak", 1.1),
        (504.0, -6915.0, "oak", 1.1), (532.0, -6914.0, "conifer", 1.1),
        (531.0, -6894.0, "oak", 1.05), (504.0, -6896.0, "linden", 1.0),
        (510.0, -7024.0, "conifer", 1.1), (536.0, -7018.0, "oak", 1.1),
        (535.0, -7004.0, "linden", 0.95), (509.0, -7006.0, "oak", 1.05),
        # Eremitage / Apolloberg slopes (c01 valley view framed by tall conifers left & right)
        (342.0, -6818.0, "oak", 1.1), (344.0, -6800.0, "linden", 0.95),
        (378.0, -6828.0, "oak", 1.1), (330.0, -6826.0, "oak", 1.05),
        (332.0, -6792.0, "conifer", 1.1),
        (388.0, -6782.0, "conifer", 1.05), (395.79, -6799.20, "conifer", 1.05),
    ]
    # Clear sightline corridors for Hero QA cameras (Cycle 3): Aquaedukt, Waterfall, Teufelsbruecke, Cestius, Vergil, Plutogrotte
    hero_sight_segs = [
        ((486.0, -7018.0), (558.5, -7083.0)),   # hero_aqueduct (north-edge arcade)
        ((474.0, -7032.0), (558.5, -7083.0)),   # wider oblique corridor
        ((346.0, -6950.0), (380.0, -6991.0)),   # hero_waterfall
        ((352.0, -6996.0), (370.0, -7025.0)),   # hero_waterfall camera to ravine
        ((308.2, -6982.5), (305.2, -6962.0)),   # sv_commons_09 view of side boulder cascade
        ((254.0, -6952.0), (270.0, -6930.0)),   # hero_teufelsbruecke
        ((502.5, -6929.0), (516.4, -6908.7)),   # hero_cestiuspyramide
        ((507.0, -7032.0), (522.5, -7016.8)),   # hero_grabmal_vergil
        ((277.0, -6992.0), (253.0, -6988.0)),   # hero_plutogrotte
        ((292.0, -6983.0), (254.0, -6988.0)),   # sv_commons_08 toward Plutogrotte
    ]
    def _near_hero_sight(tx, tz, pad=7.5):
        for (ax, az), (bx, bz) in hero_sight_segs:
            dx, dz = bx - ax, bz - az
            L2 = dx * dx + dz * dz
            if L2 < 1e-6:
                continue
            u = max(0.0, min(1.0, ((tx - ax) * dx + (tz - az) * dz) / L2))
            px, pz = ax + dx * u, az + dz * u
            if math.hypot(tx - px, tz - pz) < pad:
                return True
        return False

    for tx, tz, sp, sca in tree_list:
        if sc.is_asphalt(tx, tz) or _near_hero_sight(tx, tz):
            continue
        sc.add_tree((tx, tz), species=sp, scale=sca, yaw_deg=(tx * 29.0) % 360.0)
        # Cycle 5: Eremitage c01 framing conifers need a 60 m load radius (c01 cam is 33 m away);
        # all other trees fall back to the compact 14 m radius in register_all to respect maxActive=72.
        if (abs(tx - 388.0) < 0.05 and abs(tz + 6782.0) < 0.05) or (abs(tx - 395.79) < 0.05 and abs(tz + 6799.20) < 0.05):
            sc.tree_instances[-1]["radius"] = 60.0

    # --- 11. Collision boxes & mask (Cycle 3: expanded to contain north-edge Aquaedukt x 516..599 z -7090..-7060) ---
    sc.register_collision_box("aqueduct_arcade", "wall", 0.5 * (aq_start[0] + aq_end[0]), 0.5 * (aq_start[1] + aq_end[1]),
                              aq_span * n_bays + 2.0, 4.6, aq_yaw, 296.5, 35.0)
    sc.register_collision_box("teufelsbruecke", "structure", tb_mx, tb_mz, tb_len + 2.4, 4.8, tb_yaw, 346.0, 13.0)
    sc.register_collision_box("plutogrotte", "building", px_c + 1.0, pz_c, 16.0, 34.5, 0.0, pgy - 4.0, 15.5)
    sc.register_collision_box("cestiuspyramide", "structure", cx_c, cz_c, 7.4, 7.4, 8.0, c_gy - 3.2, 21.0)
    sc.register_collision_box("vergil_grabmal", "structure", vx_c, vz_c, 7.4, 6.6, 10.0, v_gy - 3.2, 15.5)
    sc.register_collision_box("sokrates_eremitage", "structure", sx_c, sz_c, 6.8, 6.8, 0.0, s_gy - 2.8, 7.5)

    # Expanded mask strictly inside KS-023 bbox [0..600, -7100..-6400], disjoint from bergpark_west (maxX=208),
    # apolloberg (minZ=-6784), and KS-022 masks (minX=650).
    sc.register_mask(209.0, 599.0, -7099.0, -6786.0, "aqueduct_waterfall_monuments")
    out_glb = os.path.join(LANDMARKS_DIR, "ks023_aqueduct_waterfall.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks023_aqueduct_waterfall_manifest.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB2 aqueduct_waterfall] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} errors={rep['errors'][:5]}", flush=True)
    return sc, rep, out_glb, "ks023_aqueduct_waterfall", "KS-023 Aquaedukt, Steinhoefel Wasserfall & Bergpark Monuments"


# ==============================================================================
# SUB-BLOCK 3 & 4: PARK PATH HELPER + BERG PARK WEST + APOLLOBERG MIDPARK
# ==============================================================================

def add_gravel_path_w(sc: MapScene, pts_world, width: float = 2.4, mat: str = "ParkGravelDE", lift: float = 0.02):
    """Terrain-conforming flat ribbon path along a world XZ polyline (strictly off asphalt)."""
    if len(pts_world) < 2:
        return
    lift = min(float(lift), 0.02)
    n = len(pts_world)
    left_pts, right_pts = [], []
    for i in range(n):
        x, z = pts_world[i]
        if i == 0:
            dx, dz = pts_world[1][0] - x, pts_world[1][1] - z
        elif i == n - 1:
            dx, dz = x - pts_world[i - 1][0], z - pts_world[i - 1][1]
        else:
            dx, dz = pts_world[i + 1][0] - pts_world[i - 1][0], pts_world[i + 1][1] - pts_world[i - 1][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            dx, dz, L = 1.0, 0.0, 1.0
        nx, nz = -dz / L, dx / L
        hw = width * 0.5
        lx, lz = x + nx * hw, z + nz * hw
        rx, rz = x - nx * hw, z - nz * hw
        if sc.is_asphalt(lx, lz) or sc.is_asphalt(rx, rz) or sc.is_asphalt(x, z):
            left_pts.append(None)
            right_pts.append(None)
            continue
        ly = sc.ground_y(lx, lz) + lift
        ry = sc.ground_y(rx, rz) + lift
        left_pts.append((lx, ly, lz))
        right_pts.append((rx, ry, rz))
    for i in range(n - 1):
        l0, r0 = left_pts[i], right_pts[i]
        l1, r1 = left_pts[i + 1], right_pts[i + 1]
        if l0 is None or r0 is None or l1 is None or r1 is None:
            continue
        # Mid-edge vertices follow true terrain so neither edge can span a steep slope or float
        mx = 0.5 * (l0[0] + l1[0])
        mz = 0.5 * (l0[2] + l1[2])
        nx = 0.5 * (r0[0] + r1[0])
        nz = 0.5 * (r0[2] + r1[2])
        ml = (mx, sc.ground_y(mx, mz) + lift, mz)
        mr = (nx, sc.ground_y(nx, nz) + lift, nz)
        sc.mesh.add_quad_auto_uv(_pt_l(sc, *l0), _pt_l(sc, *ml), _pt_l(sc, *mr), _pt_l(sc, *r0),
                                 mat, force_up=True)
        sc.mesh.add_quad_auto_uv(_pt_l(sc, *ml), _pt_l(sc, *l1), _pt_l(sc, *r1), _pt_l(sc, *mr),
                                 mat, force_up=True)


def _seg_hits_asphalt(sc: MapScene, p0, p1, pad_r: float = 2.2) -> bool:
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    n = max(2, int(L / 1.0))
    for i in range(n + 1):
        t = i / n
        x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        for ox, oz in ((0, 0), (pad_r, 0), (-pad_r, 0), (0, pad_r), (0, -pad_r)):
            if sc.is_asphalt(x + ox, z + oz):
                return True
    return False


def build_bergpark_west():
    sc = make_scene("ks023_bergpark_west", (105.0, -6760.0), 152.0)

    # OSM footways/paths/tracks inside west sub-block (x 2..205)
    for s in OSM.get("streets", []):
        hw = s.get("highway") or ""
        if hw not in ("footway", "path", "track", "pedestrian", "steps"):
            continue
        g = s.get("geometry_world") or []
        if len(g) < 2:
            continue
        pts = [(float(p[0]), float(p[1])) for p in g if 2.0 <= p[0] <= 205.0 and -7096.0 <= p[1] <= -6404.0]
        if len(pts) < 2:
            continue
        add_gravel_path_w(sc, pts, width=2.6 if s.get("name") == "Kirschweg" else 2.1, mat="ParkGravelDE", lift=0.07)

    # Historic mossy sandstone boundary walls (skip any segment within 2.2m of GM_ASPHALT)
    wall_runs = [
        ((32.0, -6648.0), (32.0, -6850.0)),
        ((32.0, -6850.0), (166.0, -6850.0)),
        ((76.0, -6674.0), (76.0, -6742.0)),
        ((128.0, -6736.0), (128.0, -6880.0)),
        ((130.0, -6880.0), (170.0, -6880.0)),
    ]
    for p0, p1 in wall_runs:
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n_sub = max(1, int(round(L / 8.0)))
        for k in range(n_sub):
            t0, t1 = k / n_sub, (k + 1) / n_sub
            a = (p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0)
            b = (p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1)
            if _seg_hits_asphalt(sc, a, b, 2.2):
                continue
            add_crenellated_wall_w(sc, a, b, wall_h=1.05, thickness=0.62,
                                   mat_wall="ParkWallMossDE", mat_trim="LoewTuffTrimDE", mat_dark="LoewTuffShadowDE",
                                   skirt=1.4, low_wall=True)

    # Organic trimmed hedges forming historic vistas (check asphalt-free)
    hedge_runs = [
        [(86.0, -6682.0), (124.0, -6682.0)],
        [(86.0, -6664.0), (124.0, -6664.0)],
        [(90.0, -6556.0), (146.0, -6556.0)],
        [(90.0, -6538.0), (146.0, -6538.0)],
        [(168.0, -6710.0), (186.0, -6742.0), (192.0, -6778.0)],
    ]
    for hi, hr in enumerate(hedge_runs):
        safe = [pt for pt in hr if not sc.is_asphalt(pt[0], pt[1])]
        if len(safe) >= 2:
            if not _seg_hits_asphalt(sc, safe[0], safe[-1], 1.0):
                sc.add_hedge(safe, height=1.30, width=0.92, style="privet_trimmed", seed=11 + hi)

    # Historic park benches & lamps at scenic meadow overlooks
    for bx, bz, byaw in [
        (105.0, -6655.0, 180.0), (105.0, -6642.0, 0.0),
        (136.0, -6718.0, 90.0), (140.0, -6700.0, 270.0),
        (96.0, -6822.0, 180.0), (118.0, -6858.0, 0.0),
        (64.0, -6780.0, 270.0), (152.0, -6820.0, 90.0),
        (110.0, -6520.0, 180.0),
    ]:
        if sc.is_asphalt(bx, bz):
            continue
        by = min(sc.ground_y(bx + dx, bz + dz) for dx in (-0.8, 0, 0.8) for dz in (-0.3, 0.3)) - 0.12
        furniture_de.add_german_park_bench(sc, (bx, bz), base_y=by, yaw=byaw, length=1.8)
    for lx, lz in [(104.5, -6664.0), (134.0, -6708.0), (108.0, -6840.0), (42.0, -6710.0), (160.0, -6650.0)]:
        if sc.is_asphalt(lx, lz):
            continue
        sc.add_lamp_row([(lx, lz)], spacing=50.0, style="de_galv_led", min_dedup_m=5.0, height=4.6)

    # Dense native tree groves across west park slope
    rng = random.Random(2301)
    species_cycle = ["oak", "linden", "conifer", "oak", "linden"]
    grove_centers = [
        (32.0, -7040.0, 26.0, 18), (68.0, -7010.0, 22.0, 14),
        (28.0, -6620.0, 24.0, 16), (72.0, -6480.0, 26.0, 16),
        (138.0, -6510.0, 28.0, 16), (182.0, -6550.0, 20.0, 14),
        (32.0, -6900.0, 22.0, 14), (178.0, -6950.0, 24.0, 16),
        (184.0, -6730.0, 22.0, 14), (96.0, -6930.0, 18.0, 10),
        (52.0, -6760.0, 16.0, 8), (156.0, -6610.0, 18.0, 10),
    ]
    placed = 0
    for gcx, gcz, rad_g, target_n in grove_centers:
        cnt = 0
        for _ in range(target_n * 4):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rr = math.sqrt(rng.uniform(0.0, 1.0)) * rad_g
            tx = gcx + math.cos(ang) * rr
            tz = gcz + math.sin(ang) * rr
            if not (8.0 <= tx <= 204.0 and -7092.0 <= tz <= -6408.0):
                continue
            if 84 < tx < 132 and -6695 < tz < -6640:
                continue
            if sc.is_asphalt(tx, tz):
                continue
            sp = species_cycle[placed % len(species_cycle)]
            sca = round(rng.uniform(0.85, 1.30), 2)
            sc.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=sca, yaw_deg=round(rng.uniform(0, 360), 1))
            placed += 1
            cnt += 1
            if cnt >= target_n:
                break

    sc.register_mask(0.0, 208.0, -7100.0, -6400.0, "bergpark_west")
    out_glb = os.path.join(LANDMARKS_DIR, "ks023_bergpark_west.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks023_bergpark_west_manifest.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB3 bergpark_west] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} trees={len(sc.tree_instances)} errors={rep['errors'][:5]}", flush=True)
    return sc, rep, out_glb, "ks023_bergpark_west", "KS-023 Bergpark West Meadow, Trails & Forest"


def build_apolloberg_midpark():
    sc = make_scene("ks023_apolloberg_midpark", (400.0, -6675.0), 132.0)

    # --- 1. APOLLOTEMPEL circular classical stone monopteros rotunda (fully welded single grounded assembly) ---
    ax, az = 442.0, -6646.0
    agy = sc.ground_y(ax, az)
    # 3-stepped circular stylobate
    add_cylinder_w(sc, ax, az, agy - 2.6, agy + 0.50, 6.20, "plinth_dark_de", segs=24, cap_top=True)
    add_cylinder_w(sc, ax, az, agy + 0.50, agy + 0.92, 5.65, "TravertineLightDE", segs=24, cap_top=True)
    add_cylinder_w(sc, ax, az, agy + 0.92, agy + 1.35, 5.10, "TravertineLightDE", segs=24, cap_top=True)
    y_col_base = agy + 1.35
    y_ent_top = y_col_base + 5.40   # 6.75
    # 8 Doric columns placed at radial 4.72 (0.03m inside entablature ring 4.75) on 45° angles matching 24-seg ring
    n_cols = 8
    col_r = 4.72
    col_shaft_r = 0.34
    for i in range(n_cols):
        ang = 2.0 * math.pi * i / n_cols + 0.25   # offset matching cylinder ring? use pure angle 0 + k*2pi/24
        ang = 2.0 * math.pi * (i * 3) / 24.0
        cx_i = ax + math.cos(ang) * col_r
        cz_i = az + math.sin(ang) * col_r
        # Column shaft: from stylobate top y_col_base up to entablature bottom y_ent_top
        # Outer ring vertex at radius col_shaft_r: radial 4.72+0.34=5.06 near step3 ring 5.10 (0.04 diff, same angle if aligned)
        # Use segs=24 so vertices at multiples of 15°; column center at angle ang = cardinal/diagonal; at vertex angle ang+0
        # outer vertex is at radial 5.06 vs step3 ring 5.10 -> within 0.04 => welded to grounded step3 cylinder!
        add_cylinder_w(sc, cx_i, cz_i, y_col_base, y_ent_top, col_shaft_r,
                       "TravertineLightDE", segs=24, cap_top=True, cap_bottom=False)
        # Capital abacus ring welded via exact center vertex at top (cap_top center coincides)
        add_cylinder_w(sc, cx_i, cz_i, y_ent_top - 0.38, y_ent_top, col_shaft_r + 0.10,
                       "LoewTuffTrimDE", segs=12, cap_top=True)
    # Circular entablature ring beam (radius 4.75, bottom ring vertices at radius 4.75 on 15° steps;
    # columns top cap center at radial 4.72 on same 45° steps -> distance 0.03 => welded to columns!)
    add_cylinder_w(sc, ax, az, y_ent_top, y_ent_top + 0.72, 4.75, "TravertineLightDE", segs=24, cap_top=True)
    add_cylinder_w(sc, ax, az, y_ent_top + 0.72, y_ent_top + 1.02, 5.05, "LoewTuffTrimDE", segs=24, cap_top=True)
    # Shallow conical slate dome roof: base radius 5.08 vs corbel cap 5.05 (0.03 diff, same 24 segs) => welded!
    add_cone_roof_w(sc, ax, az, 5.08, y_ent_top + 1.02, 3.25, "roof_slate_de", segs=24, finial=True)
    # Inner circular cella podium (welded: bottom at y_col_base on stylobate? attach within 1m to step1; add grounded core? Not needed)
    # Make cella podium a cylinder from agy-0.3 (grounded itself) to y_col_base+0.2 so it's grounded_structure.
    add_cylinder_w(sc, ax, az, agy - 1.2, y_col_base + 3.6, 1.65, "TravertineLightDE", segs=16, cap_top=True)
    add_box_w(sc, ax, az, 1.15, 1.15, y_col_base + 3.4, y_col_base + 5.2, "LoewTuffTrimDE", yaw_deg=22.0)
    # Stone stair flight ascending the SW knoll approach up to stylobate (matches commons_01 / Apolloberg)
    st_yaw = 126.9  # looking from (418,-6664) toward (442,-6646)
    rad_st = math.radians(st_yaw)
    st_ux, st_uz = -math.sin(rad_st), -math.cos(rad_st)  # toward camera SW
    for st_i in range(7):
        dist_s = 6.1 + st_i * 0.62
        sx_i = ax + st_ux * dist_s
        sz_i = az + st_uz * dist_s
        sgy_i = sc.ground_y(sx_i, sz_i)
        top_i = max(sgy_i + 0.15, agy + 1.32 - st_i * 0.18)
        add_box_w(sc, sx_i, sz_i, 2.2, 3.1, min(sgy_i - 1.2, top_i - 1.5), top_i, "TravertineLightDE", yaw_deg=st_yaw)
    # Cycle 5: Enriched classical park-ruin details on the Apolloberg knoll & SW gravel approach:
    # 7 weathered travertine column stubs / ruin drums scattered on the ruin terrace + dressed kerb stones.
    for (ac_x, ac_z, ac_h) in [
        (431.80, -6657.20, 1.40), (434.40, -6661.20, 2.20), (446.80, -6658.80, 0.90),
        (453.60, -6649.20, 2.50), (447.30, -6637.40, 1.70), (435.20, -6641.00, 2.00),
        (440.00, -6632.00, 2.30),
    ]:
        ac_gy = sc.ground_y(ac_x, ac_z)
        add_box_w(sc, ac_x, ac_z, 0.98, 0.98, ac_gy - 0.8, ac_gy + 0.30, "TravertineWarmDE", yaw_deg=10.0)
        add_box_w(sc, ac_x, ac_z, 0.80, 0.80, ac_gy + 0.30, ac_gy + 0.44, "LoewTuffTrimDE", yaw_deg=10.0)
        add_cylinder_w(sc, ac_x, ac_z, ac_gy + 0.38, ac_gy + 0.44 + ac_h, 0.37, "TravertineLightDE", segs=10, cap_top=True)
        add_cylinder_w(sc, ac_x, ac_z, ac_gy + 0.44 + ac_h - 0.10, ac_gy + 0.44 + ac_h + 0.05, 0.43,
                       "TravertineWarmDE", segs=10, cap_top=True)
    for (ak_x, ak_z) in [
        (433.41, -6666.11), (435.93, -6667.55), (434.74, -6663.78), (437.26, -6665.22),
        (436.07, -6661.45), (438.59, -6662.89), (437.41, -6659.11), (439.93, -6660.55),
        (438.74, -6656.78), (441.26, -6658.22), (440.07, -6654.45), (442.59, -6655.89),
    ]:
        ak_gy = sc.ground_y(ak_x, ak_z)
        add_box_w(sc, ak_x, ak_z, 1.30, 0.30, ak_gy - 0.5, ak_gy + 0.15, "TravertineWarmDE", yaw_deg=119.7)

    # --- 2. NEUER BURGWEG & connecting scenic paths ---
    add_gravel_path_w(sc, [(268.1, -6671.4), (289.0, -6631.8), (326.2, -6609.1), (349.9, -6587.0)], width=2.8, mat="ParkGravelDE", lift=0.08)
    add_gravel_path_w(sc, [(338.3, -6694.5), (375.1, -6713.0), (416.7, -6752.3), (441.7, -6785.1)], width=2.8, mat="ParkGravelDE", lift=0.08)
    add_gravel_path_w(sc, [(441.7, -6785.1), (456.0, -6798.8), (511.2, -6828.4)], width=2.6, mat="ParkGravelDE", lift=0.08)
    add_gravel_path_w(sc, [(452.0, -6795.0), (458.0, -6742.0), (448.5, -6670.0), (442.0, -6654.0)], width=2.4, mat="ParkGravelDE", lift=0.08)
    add_gravel_path_w(sc, [(375.1, -6713.0), (406.0, -6692.0), (434.0, -6668.0), (442.0, -6654.0)], width=2.2, mat="ParkGravelDE", lift=0.08)

    # View benches around Apollotempel knoll
    for (bx, bz, byaw) in [(436.8, -6664.0, -157.0), (450.5, -6654.0, -68.0)]:
        if sc.is_asphalt(bx, bz):
            continue
        by = min(sc.ground_y(bx + dx, bz + dz) for dx in (-0.8, 0, 0.8) for dz in (-0.3, 0.3)) - 0.12
        furniture_de.add_german_park_bench(sc, (bx, bz), base_y=by, yaw=byaw, length=1.8)
    for (lx, lz) in [(414.0, -6750.0), (448.0, -6772.0), (452.0, -6704.0), (346.0, -6668.0)]:
        if sc.is_asphalt(lx, lz):
            continue
        sc.add_lamp_row([(lx, lz)], spacing=50.0, style="de_galv_led", min_dedup_m=5.0, height=4.6)

    # Organic hedges bordering meadow below Apolloberg
    hedge_runs = [
        [(352.0, -6686.0), (394.0, -6698.0), (430.0, -6716.0)],
        [(446.0, -6618.0), (482.0, -6608.0), (516.0, -6602.0)],
        [(450.0, -6620.0), (430.0, -6630.0), (414.0, -6646.0)],
    ]
    for hi, hr in enumerate(hedge_runs):
        if not any(sc.is_asphalt(x, z) for x, z in hr):
            sc.add_hedge(hr, height=1.18, width=0.85, style="privet_trimmed", seed=31 + hi)

    # Native forest trees lining Neuer Burgweg & surrounding mid-park ridges
    rng = random.Random(2302)
    grove_centers = [
        (252.0, -6670.0, 18.0, 12), (262.0, -6750.0, 22.0, 14),
        (312.0, -6600.0, 22.0, 14), (352.0, -6560.0, 22.0, 14),
        (292.0, -6740.0, 20.0, 12), (336.0, -6770.0, 22.0, 14),
        (396.0, -6640.0, 20.0, 12), (478.0, -6690.0, 24.0, 16),
        (524.0, -6740.0, 26.0, 18), (534.0, -6830.0, 20.0, 14),
        (410.0, -6786.0, 18.0, 10), (486.0, -6632.0, 22.0, 14),
        (546.0, -6640.0, 20.0, 14), (496.0, -6758.0, 18.0, 12),
    ]
    placed = 0
    species_cycle = ["linden", "oak", "oak", "conifer", "linden"]
    for gcx, gcz, rad_g, target_n in grove_centers:
        cnt = 0
        for _ in range(target_n * 4):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rr = math.sqrt(rng.uniform(0.0, 1.0)) * rad_g
            tx = gcx + math.cos(ang) * rr
            tz = gcz + math.sin(ang) * rr
            if not (212.0 <= tx <= 558.0 and -6783.0 <= tz <= -6594.0):
                continue
            if math.hypot(tx - ax, tz - az) < 14.0:
                continue
            # Clear SW viewing corridor toward Apollotempel from (418,-6664) and meadow
            if any(math.hypot(tx - cx_c, tz - cz_c) < 12.0 for (cx_c, cz_c) in [(418.0, -6664.8), (402.0, -6682.0), (436.8, -6662.0)]):
                continue
            # Cycle 7: clear foreground oak/linden cluster (399-405,-6773..-6780) from sv_commons_01 Eremitage valley view
            if 394.0 <= tx <= 411.0 and -6784.0 <= tz <= -6767.0:
                continue
            if sc.is_asphalt(tx, tz):
                continue
            sp = species_cycle[placed % len(species_cycle)]
            sca = round(rng.uniform(0.85, 1.28), 2)
            sc.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=sca, yaw_deg=round(rng.uniform(0, 360), 1))
            placed += 1
            cnt += 1
            if cnt >= target_n:
                break

    # --- Cycle 9: c01 distant valley detail (visible from Eremitage of Sokrates at (362.58,-6806.07) hdg 115)
    # Sunlit mixed valley grove (lime linden / golden oak / small conifers) + 3 red-roofed Kassel-valley houses
    # peeking through the canopy on the mid-distance slopes (all inside sector bounds & apolloberg mask x<=558).
    valley_trees = [
        # Cycle 9b: placed on the nearer ridge crests inside the c01 frame (sx 0.37-0.83, canopy top sy 0.56-0.79)
        (462.0, -6755.0, "linden", 1.15), (462.0, -6746.0, "oak", 1.15), (471.0, -6752.0, "linden", 1.20),
        (471.0, -6743.0, "oak", 1.10), (495.0, -6734.0, "linden", 1.15), (494.0, -6719.0, "oak", 1.05),
        (501.0, -6716.0, "linden", 1.15), (492.0, -6755.0, "oak", 1.10), (507.0, -6735.0, "linden", 1.10),
        (516.0, -6725.0, "oak", 1.10), (482.5, -6739.0, "linden", 1.05), (495.5, -6746.0, "oak", 1.10),
        (498.0, -6718.0, "linden", 1.10),
    ]
    for (vx, vz, vsp, vsc) in valley_trees:
        if sc.is_asphalt(vx, vz):
            continue
        sc.add_tree((vx, vz), species=vsp, scale=vsc, yaw_deg=(vx * 23.0) % 360.0)
    # 3 small distant valley houses (pale plaster + red clay-tile hip roofs) nestled among the grove
    for (hx, hz, hw, hd, hyaw, hwall, hroof_h) in [
        (478.5, -6737.0, 3.8, 3.0, 18.0, 2.9, 1.7),
        (489.5, -6744.5, 4.0, 3.1, -14.0, 3.0, 1.8),
        (503.0, -6726.0, 3.7, 3.0, 26.0, 2.8, 1.7),
    ]:
        if sc.is_asphalt(hx, hz):
            continue
        hgy = min(sc.ground_y(hx + dx, hz + dz) for dx in (-hw * 0.5, 0.0, hw * 0.5) for dz in (-hd * 0.5, 0.0, hd * 0.5))
        add_box_w(sc, hx, hz, hw, hd, hgy - 2.4, hgy + hwall, "ValleyPlasterDE", yaw_deg=hyaw)
        add_gable_roof_w(sc, hx, hz, hw + 0.9, hd + 0.9, hgy + hwall, hroof_h, ridge_axis="x",
                         mat_roof="KarClayRoofDE", yaw_deg=hyaw)
        # dark window strips on the c01-facing gable/eave side
        for k_w in (-1, 0, 1):
            wx_h = hx + math.cos(math.radians(hyaw)) * (k_w * hw * 0.28)
            wz_h = hz - math.sin(math.radians(hyaw)) * (k_w * hw * 0.28)
            add_box_w(sc, wx_h, wz_h, 0.78, 0.14, hgy + 1.25, hgy + 2.55, "LoewTuffShadowDE", yaw_deg=hyaw)
        sc.register_collision_box("valley_house", "building", hx, hz, hw, hd, hyaw, hgy - 2.4, hwall + hroof_h + 2.4)

    sc.register_collision_box("apollotempel", "structure", ax, az, 11.0, 11.0, 0.0, agy - 2.6, 11.4)
    sc.register_mask(212.0, 558.0, -6784.0, -6592.0, "apolloberg_midpark")
    out_glb = os.path.join(LANDMARKS_DIR, "ks023_apolloberg_midpark.glb")
    out_man = os.path.join(EXPORTS_DIR, "ks023_apolloberg_midpark_manifest.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=out_man, raise_on_fail=False)
    print(f"[GLB4 apolloberg_midpark] ok={ok} size={rep['size_mib']}MiB tris={rep['tris']} road_hits={rep['road_hits']} lev={rep['max_levitation_m']} trees={len(sc.tree_instances)} errors={rep['errors'][:5]}", flush=True)
    return sc, rep, out_glb, "ks023_apolloberg_midpark", "KS-023 Apolloberg & Midpark (Apollotempel, Neuer Burgweg)"


# ==============================================================================
# ATOMIC REGISTRATION (with groundAnchor for exact FSB placement + tree dedup)
# ==============================================================================

def register_all(scene_specs):
    sec = ksh.load_sector("KS-023")
    bbox = [float(v) for v in sec["bbox_world"]]
    sup = list(SUPERSEDES)
    forbidden = kbk.collect_retained_other_masks("KS-023", supersedes=sup)

    entries = []
    coll_by_id = {}
    placed_trees = []
    tree_idx = 0
    for spec in scene_specs:
        sc = spec["scene"]
        eid = spec["id"]
        ename = spec["name"]
        glb_rel = os.path.relpath(spec["glb"], ksh.ASSETS_DIR).replace("\\", "/")
        rep = spec["report"]

        raw_masks = list(sc.masks or []) + list(rep.get("masks") or [])
        disjoint_masks = kbk.make_disjoint_masks(raw_masks, bbox, forbidden)
        forbidden.extend(disjoint_masks)

        cboxes = list(sc.collision_boxes or rep.get("collision_boxes") or [])
        ax, ay, az = round(sc.anchor_x, 3), round(sc.anchor_y, 3), round(sc.anchor_z, 3)
        entry = {
            "id": eid,
            "name": ename,
            "glb": glb_rel,
            "x": ax,
            "z": az,
            "y": ay,
            "yOffset": 0.0,
            "yawDeg": 0.0,
            "rotY": 0.0,
            "scale": 1.0,
            "radius": round(float(sc.radius), 1),
            "sectorId": "KS-023",
            "groundAnchor": [ax, az],
            "masks": disjoint_masks,
        }
        # Cycle 4/5: suppress stray stock FSB 'struct' slabs & blocking stock FSB trees on Loewenburg meadow sightlines
        if eid == "ks023_loewenburg_hero":
            entry["clearStruct"] = [
                {"minX": 435.0, "maxX": 548.0, "minZ": -6605.0, "maxZ": -6495.0, "minY": 345.0, "maxY": 385.0},
                {"minX": 435.0, "maxX": 598.0, "minZ": -6499.0, "maxZ": -6405.0, "minY": 350.0, "maxY": 385.0},
            ]
            # Cycle 5: stock FSB trees blocking sv_commons_06 / sv_commons_10 castle sightlines
            # (403.2,-6558.6 dead-centre; 471.1/-6562.1, 485.6/-6548.2, 504.0/-6561.9 inside castle frontage)
            entry["clearTrees"] = [
                {"minX": 393.0, "maxX": 411.0, "minZ": -6566.0, "maxZ": -6550.0},
                {"minX": 466.0, "maxX": 524.0, "minZ": -6570.0, "maxZ": -6542.0},
                # Cycle 6: stock FSB trees blocking c06 olive ridge wall & c10 right-hand sky opening
                {"minX": 408.0, "maxX": 421.0, "minZ": -6540.0, "maxZ": -6527.0},
                {"minX": 464.0, "maxX": 476.0, "minZ": -6516.0, "maxZ": -6504.0},
                {"minX": 500.0, "maxX": 545.0, "minZ": -6512.0, "maxZ": -6480.0},
                {"minX": 510.0, "maxX": 542.0, "minZ": -6480.0, "maxZ": -6455.0},
            ]
        # Cycle 5: suppress overhanging stock FSB trees behind NW hillside of Teufelsbruecke gorge & waterfall cascade,
        # and the two central stock trees blocking the sv_commons_01 Eremitage valley view.
        if eid == "ks023_aqueduct_waterfall":
            entry["clearTrees"] = [
                {"minX": 250.0, "maxX": 296.0, "minZ": -6956.0, "maxZ": -6912.0},
                {"minX": 214.0, "maxX": 248.0, "minZ": -6962.0, "maxZ": -6922.0},
                {"minX": 358.0, "maxX": 376.0, "minZ": -7010.0, "maxZ": -6996.0},
                {"minX": 374.0, "maxX": 421.0, "minZ": -7042.0, "maxZ": -7014.0},
                {"minX": 412.0, "maxX": 424.0, "minZ": -7006.0, "maxZ": -6972.0},
                {"minX": 380.0, "maxX": 405.0, "minZ": -6796.0, "maxZ": -6786.0},
                # Cycle 8: clear 4 stock FSB trees overlapping the left third of hero_aqueduct_oblique (546..563,-7072..-7046)
                {"minX": 545.0, "maxX": 565.0, "minZ": -7074.0, "maxZ": -7046.0},
            ]
        if cboxes:
            entry["collisionBoxes"] = cboxes
            coll_by_id[eid] = cboxes
        entries.append(entry)

        # Native tree entries (NO masks), enforce >= 6.3 m spacing across all 4 scenes
        trees = list(rep.get("tree_instances") or sc.tree_instances or [])
        for t in trees:
            wx = float(t.get("x", t.get("wx", 0.0)))
            wz = float(t.get("z", t.get("wz", 0.0)))
            if not (bbox[0] <= wx <= bbox[1] and bbox[2] <= wz <= bbox[3]):
                continue
            if sc.is_asphalt(wx, wz):
                continue
            if any(math.hypot(wx - px, wz - pz) < 6.3 for px, pz in placed_trees):
                continue
            placed_trees.append((wx, wz))
            # Cycle 6 fix: manifest tree entries carry only "glb" (e.g. tree_conifer_lod1.glb), no "species" key.
            sp = str(t.get("species", "")).lower()
            _glb_n = os.path.basename(str(t.get("glb", ""))).lower()
            if not sp:
                if "autumn_beech" in _glb_n:
                    sp = "autumn_beech"
                elif "cool_beech" in _glb_n:
                    sp = "cool_beech"
                elif "conifer" in _glb_n:
                    sp = "conifer"
                elif "oak" in _glb_n:
                    sp = "oak"
                elif "birch" in _glb_n:
                    sp = "birch"
                elif "broadleaf" in _glb_n:
                    sp = "broadleaf"
                elif "pine" in _glb_n:
                    sp = "pine"
                else:
                    sp = "linden"
            if sp == "autumn_beech":
                glb_tree = "landmarks/ks023_tree_autumn_beech_lod1.glb"
            elif sp == "cool_beech":
                glb_tree = "landmarks/ks023_tree_cool_beech_lod1.glb"
            else:
                glb_tree = kbk.NATIVE_TREE_GLBS.get(sp, kbk.NATIVE_TREE_GLBS["linden"])
            ty_ground = round(float(sc.ground_y(wx, wz)), 2)
            # Cycle 5: load radius policy - Loewenburg framing trees keep their per-tree c06+c10 load radius
            # (manifest radius); explicitly-overridden aqueduct framing conifers keep theirs; all other native
            # trees use compact 24 m radius (radius*1.15 = 27.6 m) so active slots stay well below maxActive=72.
            t_rad = float(t.get("radius", sc.radius)) if isinstance(t, dict) else float(sc.radius)
            if eid == "ks023_loewenburg_hero":
                reg_rad = t_rad
            elif t_rad < float(sc.radius) - 0.5:
                reg_rad = t_rad
            else:
                reg_rad = 24.0
            tree_idx += 1
            entries.append({
                "id": f"ks023_tree_{tree_idx:03d}",
                "name": f"KS-023 Tree {sp}",
                "glb": glb_tree,
                "x": round(wx, 2),
                "z": round(wz, 2),
                "y": ty_ground,
                "groundAnchor": [round(wx, 2), round(wz, 2)],
                "yOffset": -0.05,
                "rotY": round(float(t.get("yaw_deg", 0.0)) * math.pi / 180.0, 3),
                "scale": round(float(t.get("scale", 0.85)), 3),
                "radius": round(max(14.0, reg_rad), 1),
                "sectorId": "KS-023",
            })
    res = ksh.register_sector_entries("KS-023", entries, collision_boxes=coll_by_id, supersedes=sup)
    print(f"[REGISTER] KS-023 entries={len(entries)} (trees={tree_idx}) result_keys={list(res.keys()) if isinstance(res, dict) else type(res)}", flush=True)


def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    builders = [
        build_loewenburg_hero,
        build_aqueduct_waterfall,
        build_bergpark_west,
        build_apolloberg_midpark,
    ]
    scene_specs = []
    for fn in builders:
        print(f"\n=== Running {fn.__name__} ===", flush=True)
        sc, rep, out_glb, eid, ename = fn()
        scene_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": out_glb,
            "report": rep,
        })
    print("\n=== Registering KS-023 sector entries atomically ===", flush=True)
    register_all(scene_specs)


if __name__ == "__main__":
    main()
