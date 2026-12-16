#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1:1 photorealistic PolyHaven PBR landmark:
  by_brest_m1_border_gateway.glb
  Brest PL-BY M1/E30 Highway Border Checkpoint, Belarusian Green M1/E30 Portal Gantry,
  Customs Admin Hall, and Sculpted Brest Fortress Concrete Gateway Stele.

Grounded to Wikimedia Commons references:
  01_brest_terespol_border.jpg, 02_brest_e30_sign.jpg, 03_brest_m1_highway.jpg
Zero baked geometric trees. Zero literal Cyrillic in source.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from by_ua_common import (
    MeshBuilder,
    clear_scene,
    export_landmark_glb,
    make_pbr_tex_mat,
    make_solid_mat,
)

# UV rects on atlas_brest_m1.jpg (Blender V=0 bottom, V=1 top)
UV_GANTRY_MAIN = (0.002, 0.998, 0.702, 0.998)
UV_BORDER_FASCIA = (0.002, 0.998, 0.502, 0.698)
UV_LANE_PASS = (0.004, 0.246, 0.254, 0.496)
UV_LANE_CUSTOMS = (0.254, 0.496, 0.254, 0.496)
UV_LANE_TIR = (0.504, 0.746, 0.254, 0.496)
UV_BY_WELCOME = (0.754, 0.996, 0.254, 0.496)
UV_BREST_STELE = (0.004, 0.496, 0.004, 0.246)
UV_BY_FLAG = (0.504, 0.996, 0.004, 0.246)


def make_materials():
    return [
        make_pbr_tex_mat("Brest_Asphalt", "ph_asphalt_diff.jpg", "ph_asphalt_nor.jpg", rough=0.84, nor_strength=0.95),        # 0
        make_pbr_tex_mat("Brest_Concrete", "ph_concrete_diff.jpg", "ph_concrete_nor.jpg", rough=0.88, nor_strength=0.85),     # 1
        make_pbr_tex_mat("Brest_RedPaver", "ph_paver_red_diff.jpg", "ph_paver_red_nor.jpg", rough=0.86, nor_strength=0.90),   # 2
        make_pbr_tex_mat("Brest_Grass", "ph_grass_diff.jpg", "ph_grass_nor.jpg", rough=0.94, nor_strength=0.85),              # 3
        make_pbr_tex_mat("Brest_RibbedSteel", "ph_ribbed_steel_diff.jpg", "ph_ribbed_steel_nor.jpg", rough=0.42, metal=0.55, nor_strength=1.1),  # 4
        make_pbr_tex_mat("Brest_Plaster", "ph_vilnius_cream_diff.jpg", "ph_stucco_nor.jpg", rough=0.82, nor_strength=0.75),   # 5
        make_pbr_tex_mat("Brest_ClayRoof", "ph_clay_roof_diff.jpg", "ph_clay_roof_nor.jpg", rough=0.76, nor_strength=0.95),   # 6
        make_pbr_tex_mat("Brest_Atlas", "atlas_brest_m1.jpg", None, rough=0.45, metal=0.05),                                  # 7
        make_solid_mat("Brest_GalvSteel", (0.64, 0.67, 0.70, 1.0), rough=0.36, metal=0.82),                                   # 8
        make_solid_mat("Brest_DarkSteel", (0.14, 0.17, 0.20, 1.0), rough=0.44, metal=0.72),                                   # 9
        make_solid_mat("Brest_Glass", (0.10, 0.18, 0.25, 1.0), rough=0.10, metal=0.18),                                       # 10
        make_solid_mat("Brest_WhitePaint", (0.93, 0.94, 0.94, 1.0), rough=0.72, metal=0.0),                                   # 11
        make_solid_mat("Brest_ByGreen", (0.01, 0.36, 0.18, 1.0), rough=0.42, metal=0.15),                                     # 12
        make_solid_mat("Brest_ByRed", (0.74, 0.10, 0.11, 1.0), rough=0.45, metal=0.08),                                       # 13
        make_solid_mat("Brest_WarnYellow", (0.92, 0.72, 0.08, 1.0), rough=0.48, metal=0.05),                                  # 14
        make_solid_mat("Brest_LedGreen", (0.10, 0.95, 0.28, 1.0), rough=0.20, emit_rgba=(0.1, 0.95, 0.28, 1.0), emit_strength=2.2),  # 15
        make_solid_mat("Brest_LedWarm", (0.98, 0.94, 0.82, 1.0), rough=0.22, emit_rgba=(1.0, 0.95, 0.82, 1.0), emit_strength=1.8),   # 16
        make_solid_mat("Brest_FlowerRed", (0.68, 0.10, 0.12, 1.0), rough=0.88, metal=0.0),                                    # 17
    ]


M_ASPHALT, M_CONC, M_PAVER, M_GRASS, M_RIB, M_PLASTER, M_ROOF, M_ATLAS = range(8)
M_GALV, M_DARK, M_GLASS, M_WHITE, M_GREEN, M_RED, M_YELLOW, M_LED_G, M_LED_W, M_FLOWER = range(8, 18)


def add_guardrail(mb, x0, x1, y, z0, step=3.2):
    # W-beam horizontal rail + steel I-posts
    mb.beam((x0, y, z0 + 0.68), (x1, y, z0 + 0.68), 0.10, 0.30, M_GALV)
    mb.beam((x0, y, z0 + 0.36), (x1, y, z0 + 0.36), 0.07, 0.12, M_GALV)
    n = max(2, int(abs(x1 - x0) / step) + 1)
    for i in range(n):
        t = i / (n - 1)
        px = x0 + (x1 - x0) * t
        mb.box(px - 0.06, px + 0.06, y - 0.06, y + 0.06, z0 - 0.10, z0 + 0.82, M_DARK, M_GALV, 1.0)


def add_striped_barrier(mb, x, y_base, z0, arm_len, dir_y=1.0, raised=False):
    # Barrier motor pedestal
    mb.box(x - 0.24, x + 0.24, y_base - 0.22, y_base + 0.22, z0, z0 + 1.15, M_RED, M_WHITE, 1.5)
    mb.box(x - 0.26, x + 0.26, y_base - 0.24, y_base + 0.24, z0 + 1.05, z0 + 1.18, M_DARK, M_DARK, 1.0)
    # Boom arm in alternating red & white segments
    segs = 8
    ang = math.radians(52.0) if raised else 0.0
    p_hinge = Vector((x, y_base + dir_y * 0.18, z0 + 0.96))
    for i in range(segs):
        l0 = arm_len * i / segs
        l1 = arm_len * (i + 1) / segs
        p0 = p_hinge + Vector((0.0, dir_y * l0 * math.cos(ang), l0 * math.sin(ang)))
        p1 = p_hinge + Vector((0.0, dir_y * l1 * math.cos(ang), l1 * math.sin(ang)))
        mb.beam(p0, p1, 0.09, 0.11, M_RED if i % 2 == 0 else M_WHITE)


def build_border_canopy(mb):
    # Main canopy spanning x=-7.5..+7.5, y=-20.5..+20.5, soffit z=6.0, fascia z=5.8..8.3
    mb.box(-7.8, 7.8, -20.8, 20.8, 5.95, 8.25, M_RIB, M_CONC, 4.5, skip_bottom=False)
    # Crisp Belarusian green upper cornice + red lower trim band
    mb.box(-8.05, 8.05, -21.05, 21.05, 8.10, 8.48, M_GREEN, M_DARK, 3.0)
    mb.box(-8.00, 8.00, -21.00, 21.00, 5.78, 6.02, M_RED, M_DARK, 3.0)

    # Large illuminated checkpoint title fascia banners on BOTH West (-X) and East (+X) fronts!
    mb.sign_plate((-7.88, 0.0, 7.05), (-1, 0, 0), (0, 0, 1), 24.0, 2.05, UV_BORDER_FASCIA, M_ATLAS, M_DARK, 0.12)
    mb.sign_plate((7.88, 0.0, 7.05), (1, 0, 0), (0, 0, 1), 24.0, 2.05, UV_BORDER_FASCIA, M_ATLAS, M_DARK, 0.12)

    # Recessed LED soffit lighting strips under canopy across each active traffic lane
    for ly in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        mb.box(-6.0, 6.0, ly - 0.28, ly + 0.28, 5.88, 5.96, M_LED_W, M_LED_W, 2.0, skip_bottom=False)

    # Overhead lane control sign boxes facing approaching traffic (-X and +X)
    lane_signs = [
        (-15.0, UV_LANE_TIR),
        (-9.0, UV_LANE_CUSTOMS),
        (-3.0, UV_LANE_PASS),
        (3.0, UV_LANE_PASS),
        (9.0, UV_LANE_CUSTOMS),
        (15.0, UV_LANE_TIR),
    ]
    for ly, uvr in lane_signs:
        mb.sign_plate((-7.92, ly, 5.15), (-1, 0, 0), (0, 0, 1), 1.95, 1.35, uvr, M_ATLAS, M_DARK, 0.14)
        mb.sign_plate((7.92, ly, 5.15), (1, 0, 0), (0, 0, 1), 1.95, 1.35, uvr, M_ATLAS, M_DARK, 0.14)

    # 5 concrete border-control islands with structural steel H-columns, booths & barriers
    island_ys = (-18.0, -12.0, -6.0, 0.0, 6.0, 12.0, 18.0)
    for idx, iy in enumerate(island_ys):
        # Tapered safety island curb + red-brick paver deck
        mb.box(-10.5, 10.5, iy - 0.95, iy + 0.95, 0.0, 0.26, M_CONC, M_PAVER, 2.2)
        # Yellow/black protective steel crash bollards at west & east island noses
        for nx in (-10.8, 10.8):
            mb.cyl((nx, iy - 0.55, 0.0), (nx, iy - 0.55, 1.05), 0.12, 0.12, 10, M_YELLOW, M_DARK)
            mb.cyl((nx, iy + 0.55, 0.0), (nx, iy + 0.55, 1.05), 0.12, 0.12, 10, M_YELLOW, M_DARK)
            mb.box(nx - 0.18, nx + 0.18, iy - 0.72, iy + 0.72, 0.20, 0.72, M_YELLOW, M_DARK, 1.0)

        # Twin heavy dark-steel canopy columns on each major island
        if idx in (0, 2, 4, 6):
            for cx in (-5.6, 5.6):
                mb.box(cx - 0.44, cx + 0.44, iy - 0.48, iy + 0.48, 0.24, 1.45, M_CONC, M_CONC, 2.0)
                mb.box(cx - 0.30, cx + 0.30, iy - 0.32, iy + 0.32, 1.40, 6.05, M_DARK, M_DARK, 2.0)
                # Diagonal steel haunch brackets supporting roof beams
                mb.beam((cx, iy, 4.95), (cx + (1.4 if cx < 0 else -1.4), iy, 5.95), 0.20, 0.24, M_DARK)

        # Glazed Passport & Customs inspection booth on interior islands
        if idx in (1, 2, 3, 4, 5):
            # Lower armored cream metal base
            mb.box(-3.6, 3.6, iy - 0.78, iy + 0.78, 0.26, 1.38, M_PLASTER, M_CONC, 2.4)
            # Panoramic booth glazing band + dark corner mullions
            mb.box(-3.50, 3.50, iy - 0.72, iy + 0.72, 1.38, 2.72, M_GLASS, M_DARK, 2.0)
            for mx in (-3.52, -1.2, 1.2, 3.52):
                for sy in (-0.74, 0.74):
                    mb.box(mx - 0.08, mx + 0.08, iy + sy - 0.08, iy + sy + 0.08, 1.34, 2.78, M_DARK, M_DARK, 1.0)
            # Booth roof cap + Belarusian green stripe + roof AC box
            mb.box(-3.95, 3.95, iy - 0.96, iy + 0.96, 2.72, 3.04, M_GREEN, M_RIB, 2.2)
            mb.box(-0.7, 0.7, iy - 0.45, iy + 0.45, 3.04, 3.45, M_GALV, M_GALV, 1.5)
            # Stop/Go lane traffic signal beacon on island pole
            mb.cyl((-8.4, iy, 0.24), (-8.4, iy, 2.95), 0.07, 0.07, 8, M_GALV, M_DARK)
            mb.box(-8.62, -8.32, iy - 0.16, iy + 0.16, 2.45, 3.05, M_DARK, M_DARK, 1.0)
            mb.box(-8.65, -8.60, iy - 0.10, iy + 0.10, 2.52, 2.72, M_LED_G, M_LED_G, 0.5)
            mb.box(-8.65, -8.60, iy - 0.10, iy + 0.10, 2.78, 2.98, M_RED, M_RED, 0.5)

        # Mechanical barrier arms across lanes (alternate open/closed for dynamic realism)
        if idx < 6:
            raised = idx in (1, 2, 4)
            add_striped_barrier(mb, 8.6, iy + 0.72, 0.26, 3.85, dir_y=1.0, raised=raised)


def build_m1_highway_portal_gantry(mb):
    # Iconic Belarusian M1/E30 Green Motorway Overhead Portal at x = +33.0 spanning y = -18.5..+18.5
    gx = 33.0
    for py in (-18.6, 18.6):
        # Concrete foundation pad + twin tubular galvanized lattice legs
        mb.box(gx - 1.15, gx + 1.15, py - 1.05, py + 1.05, -1.2, 0.55, M_CONC, M_CONC, 2.5)
        for dx in (-0.58, 0.58):
            mb.cyl((gx + dx, py, 0.50), (gx + dx, py, 10.6), 0.20, 0.18, 10, M_GALV, M_GALV)
        # Diagonal lattice cross-bracing up each leg
        for kz in range(6):
            z0 = 0.8 + kz * 1.55
            z1 = z0 + 1.55
            mb.beam((gx - 0.58, py, z0), (gx + 0.58, py, z1), 0.09, 0.09, M_GALV)
            mb.beam((gx + 0.58, py, z0), (gx - 0.58, py, z1), 0.09, 0.09, M_GALV)
            mb.beam((gx - 0.58, py, z1), (gx + 0.58, py, z1), 0.10, 0.10, M_GALV)

    # Overhead box-truss bridge girder spanning y = -18.6..+18.6 at z = 7.4..9.4
    for dx in (-0.58, 0.58):
        for tz in (7.45, 9.35):
            mb.beam((gx + dx, -18.8, tz), (gx + dx, 18.8, tz), 0.16, 0.16, M_GALV)
    for k in range(18):
        ya = -18.0 + k * 2.0
        yb = ya + 2.0
        for dx in (-0.58, 0.58):
            mb.beam((gx + dx, ya, 7.45), (gx + dx, yb, 9.35), 0.08, 0.08, M_GALV)
            mb.beam((gx + dx, ya, 7.45), (gx + dx, ya, 9.35), 0.08, 0.08, M_GALV)
        mb.beam((gx - 0.58, ya, 7.45), (gx + 0.58, ya, 7.45), 0.08, 0.08, M_GALV)
        mb.beam((gx - 0.58, ya, 9.35), (gx + 0.58, ya, 9.35), 0.08, 0.08, M_GALV)

    # Giant crisp green Belarusian M1 / E30 Highway Sign Boards mounted on BOTH sides of gantry!
    mb.sign_plate((gx - 0.72, 0.0, 8.45), (-1, 0, 0), (0, 0, 1), 16.5, 4.10, UV_GANTRY_MAIN, M_ATLAS, M_GALV, 0.14)
    mb.sign_plate((gx + 0.72, 0.0, 8.45), (1, 0, 0), (0, 0, 1), 16.5, 4.10, UV_GANTRY_MAIN, M_ATLAS, M_GALV, 0.14)

    # Roadside Republic of Belarus National Entry Speed Limit Sign (x=+22, y=+19.8)
    sx, sy = 21.5, 19.6
    for dy in (-1.2, 1.2):
        mb.cyl((sx, sy + dy, -0.5), (sx, sy + dy, 5.4), 0.09, 0.09, 8, M_GALV, M_GALV)
    mb.sign_plate((sx - 0.12, sy, 3.85), (-1, 0, 0), (0, 0, 1), 3.2, 3.2, UV_BY_WELCOME, M_ATLAS, M_GALV, 0.10)


def build_brest_fortress_stele(mb):
    """
    Sculpted white concrete Brest 1000-Year Fortress-Battlement Gateway Stele
    (directly inspired by Wikimedia photo 02_brest_e30_sign.jpg!) at x=+20.0, y=-22.5.
    """
    cx, cy = 20.5, -22.8
    # Red-flowerbed curb planter plinth
    mb.box(cx - 5.2, cx + 5.2, cy - 2.6, cy + 2.6, -1.2, 0.42, M_CONC, M_FLOWER, 3.0)
    mb.box(cx - 3.6, cx + 3.6, cy - 1.5, cy + 1.5, 0.40, 0.85, M_CONC, M_CONC, 2.5)

    # Sweeping curved concrete monolith tower (7 stacked tapering segments rising to z=10.8 m)
    segs = [
        (0.80, 2.2, -3.2, 2.8, -0.95, 0.95),
        (2.20, 3.8, -2.5, 2.5, -0.88, 0.88),
        (3.80, 5.6, -2.2, 2.4, -0.82, 0.82),
        (5.60, 7.6, -2.1, 2.5, -0.78, 0.78),
        (7.60, 9.6, -2.2, 2.6, -0.75, 0.75),
        (9.60, 10.6, -2.35, 2.75, -0.75, 0.75),
    ]
    for z0, z1, dx0, dx1, dy0, dy1 in segs:
        mb.box(cx + dx0, cx + dx1, cy + dy0, cy + dy1, z0, z1, M_PLASTER, M_CONC, 4.0)

    # 5 iconic Fortress Battlement Merlons crowning the stele top!
    for k in range(5):
        mx = cx - 2.15 + k * 1.12
        mb.box(mx - 0.34, mx + 0.34, cy - 0.78, cy + 0.78, 10.55, 11.75, M_PLASTER, M_CONC, 2.5)

    # Brest heraldic crest & name plaques facing both highway & approach
    mb.sign_plate((cx, cy + 0.82, 8.0), (0, 1, 0), (0, 0, 1), 4.2, 2.2, UV_BREST_STELE, M_ATLAS, M_CONC, 0.09)
    mb.sign_plate((cx - 2.22, cy, 8.0), (-1, 0, 0), (0, 0, 1), 1.4, 2.2, UV_BREST_STELE, M_ATLAS, M_CONC, 0.08)


def build_customs_admin_hall(mb):
    """
    2-storey Belarusian Customs Administration Hall with red clay hipped roof
    (matching the red-roofed border station behind the canopy in 01_brest_terespol_border.jpg).
    """
    x0, x1, y0, y1 = -13.0, 9.0, 23.5, 34.5
    mb.box(x0, x1, y0, y1, -1.4, 0.9, M_CONC, M_CONC, 3.5)
    mb.box(x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, 0.85, 8.2, M_PLASTER, M_CONC, 4.2)
    # Belarusian green frieze cornice + red hipped clay-tile roof
    mb.box(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, 7.85, 8.35, M_GREEN, M_DARK, 3.0)
    mb.hipped_roof(x0, x1, y0, y1, 8.32, 3.6, M_ROOF, hip_in=3.8, overhang=0.65)
    # Entry portico canopy facing road (-Y)
    mb.box(-5.5, 1.5, y0 - 2.6, y0 + 0.2, 3.45, 3.95, M_GREEN, M_RIB, 2.5, skip_bottom=False)
    for px in (-5.1, -2.0, 1.1):
        mb.cyl((px, y0 - 2.2, 0.0), (px, y0 - 2.2, 3.5), 0.16, 0.14, 10, M_GALV, M_DARK)
    # 2 rows of recessed windows on South (-Y) & West (-X) facades
    for fl in range(2):
        wz = 2.45 + fl * 3.25
        for wx in (-10.2, -6.8, -3.4, 0.0, 3.4, 6.4):
            mb.rect_window((wx, y0 + 0.14, wz), (0, -1, 0), (0, 0, 1), 1.85, 1.85, M_WHITE, M_GLASS, M_DARK, 0.18, True)
            mb.rect_window((wx, y1 - 0.14, wz), (0, 1, 0), (0, 0, 1), 1.85, 1.85, M_WHITE, M_GLASS, M_DARK, 0.18, True)
        for wy in (26.2, 31.4):
            mb.rect_window((x0 + 0.14, wy, wz), (-1, 0, 0), (0, 0, 1), 1.85, 1.85, M_WHITE, M_GLASS, M_DARK, 0.18, True)
            mb.rect_window((x1 - 0.14, wy, wz), (1, 0, 0), (0, 0, 1), 1.85, 1.85, M_WHITE, M_GLASS, M_DARK, 0.18, True)

    # Twin Belarusian National Flagpoles standing on granite pedestals in front of admin hall
    for fx in (-16.0, -19.5):
        fy = 22.8
        mb.box(fx - 0.65, fx + 0.65, fy - 0.65, fy + 0.65, -0.8, 0.45, M_CONC, M_CONC, 2.0)
        mb.cyl((fx, fy, 0.40), (fx, fy, 12.2), 0.11, 0.06, 10, M_GALV, M_YELLOW)
        mb.sign_plate((fx + 1.45, fy, 10.9), (0, -1, 0), (0, 0, 1), 2.75, 1.55, UV_BY_FLAG, M_ATLAS, M_ATLAS, 0.03)


def build_approach_plaza_and_roads(mb):
    # Ground skirt & full 112 x 58 m asphalt highway & border apron
    mb.box(-56.0, 56.0, -24.5, 24.5, -1.5, 0.0, M_CONC, M_ASPHALT, 8.0)
    # Grass highway verges & eastern M1 green central median (matching 03_brest_m1_highway.jpg)
    mb.box(-56.0, 56.0, -34.0, -24.5, -1.5, -0.04, M_GRASS, M_GRASS, 10.0)
    mb.box(-56.0, 56.0, 24.5, 37.0, -1.5, -0.04, M_GRASS, M_GRASS, 10.0)
    # Red-brick central median strip west & east of checkpoint (matching 01_brest_terespol_border.jpg)
    mb.box(-54.0, -11.5, -1.65, 1.65, 0.0, 0.18, M_CONC, M_PAVER, 3.0)
    mb.box(11.5, 54.0, -1.85, 1.85, 0.0, 0.18, M_CONC, M_GRASS, 4.0)
    # Sidewalk promenade in front of customs hall
    mb.box(-24.0, 16.0, 20.8, 24.6, 0.0, 0.16, M_CONC, M_PAVER, 3.0)

    # Galvanized steel W-beam guardrails along both sides of central medians and outer highway shoulders
    add_guardrail(mb, -53.0, -12.0, -1.45, 0.16)
    add_guardrail(mb, -53.0, -12.0, 1.45, 0.16)
    add_guardrail(mb, 12.0, 53.0, -1.65, 0.16)
    add_guardrail(mb, 12.0, 53.0, 1.65, 0.16)
    add_guardrail(mb, -53.0, -18.0, -21.2, 0.0)
    add_guardrail(mb, 14.0, 53.0, -21.2, 0.0)
    add_guardrail(mb, -53.0, -18.0, 21.2, 0.0)
    add_guardrail(mb, 18.0, 53.0, 21.2, 0.0)

    # Crisp white highway lane markings (solid edges + dashed dividers + checkpoint stop lines)
    for ey in (-19.5, -2.1, 2.1, 19.5):
        mb.box(-54.0, -11.0, ey - 0.11, ey + 0.11, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
        mb.box(11.0, 54.0, ey - 0.11, ey + 0.11, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    for dy in (-14.5, -9.0, 9.0, 14.5):
        for dx in range(-52, -14, 7):
            mb.box(dx, dx + 3.2, dy - 0.08, dy + 0.08, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
        for dx in range(14, 52, 7):
            mb.box(dx, dx + 3.2, dy - 0.08, dy + 0.08, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    # Stop bars before each inspection booth
    for ly in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        mb.box(-10.2, -9.5, ly - 1.9, ly + 1.9, 0.01, 0.035, M_WHITE, M_WHITE, 1.0)

    # Dual-arm galvanized highway floodlight masts along median & shoulders (matching 01_brest_terespol_border.jpg!)
    for lx in (-40.0, -22.0, 24.0, 44.0):
        mb.lamp_post(lx, 0.0, 0.16, 11.2, (0, 1, 0), M_GALV, M_LED_W, dual=True)
    for lx in (-34.0, 15.0, 46.0):
        mb.lamp_post(lx, -22.2, 0.0, 9.6, (0, 1, 0), M_GALV, M_LED_W, dual=False)
        mb.lamp_post(lx, 22.2, 0.0, 9.6, (0, -1, 0), M_GALV, M_LED_W, dual=False)


def main():
    clear_scene()
    mats = make_materials()
    mb = MeshBuilder()
    build_approach_plaza_and_roads(mb)
    build_border_canopy(mb)
    build_m1_highway_portal_gantry(mb)
    build_brest_fortress_stele(mb)
    build_customs_admin_hall(mb)
    export_landmark_glb(mb, mats, "BY_Brest_M1_Border_Gateway", "by_brest_m1_border_gateway", jpeg_q=78)


if __name__ == "__main__":
    main()
