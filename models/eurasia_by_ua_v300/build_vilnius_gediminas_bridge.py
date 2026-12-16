#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1:1 photorealistic PolyHaven PBR landmark:
  lt_vilnius_gediminas_neris_bridge.glb
  Vilnius Gediminas Tower (XIV c. octagonal red-brick Upper Castle + palace ruins + funicular)
  on Castle Hill, King Mindaugas Tied-Arch Steel Bridge across the Neris River,
  and Baltic Historic Old Town / Arsenal Streetfront + A2/E67 Via Baltica signage.

Grounded to Wikimedia Commons references:
  05_vilnius_gediminas_tower.jpg, 06_vilnius_gediminas_closeup.jpg,
  07_vilnius_mindaugas_bridge.jpg, 08_vilnius_mindaugas_neris.jpg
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

# UV rects on atlas_vilnius_gediminas.jpg (Blender V=0 bottom, V=1 top)
UV_VIABALTICA = (0.004, 0.996, 0.684, 0.996)
UV_BRIDGE_PLAQUE = (0.004, 0.496, 0.344, 0.676)
UV_LT_FLAG = (0.504, 0.996, 0.344, 0.676)
UV_JUDU_TRANSIT = (0.004, 0.496, 0.004, 0.336)
UV_GEDIMINAS_PLAQUE = (0.504, 0.996, 0.004, 0.336)


def make_materials():
    return [
        make_pbr_tex_mat("Viln_RedBrick", "ph_gediminas_brick_diff.jpg", "ph_gediminas_brick_nor.jpg", rough=0.84, nor_strength=1.05),   # 0
        make_pbr_tex_mat("Viln_Rubble", "ph_gediminas_rubble_diff.jpg", "ph_gediminas_rubble_nor.jpg", rough=0.90, nor_strength=1.10),   # 1
        make_pbr_tex_mat("Viln_Grass", "ph_grass_diff.jpg", "ph_grass_nor.jpg", rough=0.94, nor_strength=0.85),                          # 2
        make_pbr_tex_mat("Viln_Cobble", "ph_cobble_diff.jpg", "ph_cobble_nor.jpg", rough=0.84, nor_strength=0.95),                       # 3
        make_pbr_tex_mat("Viln_Asphalt", "ph_asphalt_diff.jpg", "ph_asphalt_nor.jpg", rough=0.84, nor_strength=0.95),                    # 4
        make_pbr_tex_mat("Viln_RedPaver", "ph_paver_red_diff.jpg", "ph_paver_red_nor.jpg", rough=0.84, nor_strength=0.90),               # 5
        make_pbr_tex_mat("Viln_Concrete", "ph_concrete_diff.jpg", "ph_concrete_nor.jpg", rough=0.86, nor_strength=0.85),                 # 6
        make_pbr_tex_mat("Viln_BridgeSteel", "ph_bridge_steel_diff.jpg", "ph_bridge_steel_nor.jpg", rough=0.38, metal=0.76, nor_strength=1.0),  # 7
        make_pbr_tex_mat("Viln_CreamWall", "ph_vilnius_cream_diff.jpg", "ph_stucco_nor.jpg", rough=0.82, nor_strength=0.75),             # 8
        make_pbr_tex_mat("Viln_OchreWall", "ph_vilnius_ochre_diff.jpg", "ph_stucco_nor.jpg", rough=0.82, nor_strength=0.75),             # 9
        make_pbr_tex_mat("Viln_ClayRoof", "ph_clay_roof_diff.jpg", "ph_clay_roof_nor.jpg", rough=0.76, nor_strength=0.95),               # 10
        make_pbr_tex_mat("Viln_Atlas", "atlas_vilnius_gediminas.jpg", None, rough=0.42, metal=0.06),                                     # 11
        make_solid_mat("Viln_NerisWater", (0.04, 0.12, 0.19, 1.0), rough=0.07, metal=0.14),                                              # 12
        make_solid_mat("Viln_GalvSteel", (0.64, 0.67, 0.70, 1.0), rough=0.36, metal=0.84),                                               # 13
        make_solid_mat("Viln_DarkSteel", (0.14, 0.17, 0.21, 1.0), rough=0.42, metal=0.76),                                               # 14
        make_pbr_tex_mat("Viln_Glass", "ph_window_single.jpg", None, rough=0.12, metal=0.18),                                            # 15
        make_solid_mat("Viln_White", (0.93, 0.94, 0.94, 1.0), rough=0.70, metal=0.0),                                                    # 16
        make_solid_mat("Viln_TimberDeck", (0.34, 0.22, 0.14, 1.0), rough=0.84, metal=0.0),                                               # 17
        make_solid_mat("Viln_LampGlow", (0.98, 0.94, 0.82, 1.0), rough=0.20, emit_rgba=(1.0, 0.94, 0.82, 1.0), emit_strength=1.9),       # 18
        make_pbr_tex_mat("Viln_SlateRoof", "ph_slate_roof_diff.jpg", "ph_slate_roof_nor.jpg", rough=0.68, nor_strength=0.90),            # 19
    ]


M_BRICK, M_RUBBLE, M_GRASS, M_COBBLE, M_ASPHALT, M_PAVER, M_CONC, M_BSTEEL = range(8)
M_CREAM, M_OCHRE, M_CLAY, M_ATLAS = range(8, 12)
M_WATER, M_GALV, M_DARK, M_GLASS, M_WHITE, M_TIMBER, M_GLOW, M_SLATE = range(12, 20)


def build_neris_river_and_embankments(mb):
    """Neris River channel (y=-22..+22), sloped cobblestone embankments & promenade quays."""
    # Deep water surface (x=-56..+66, y=-23..+23, z=-3.4)
    mb.box(-56.0, 66.0, -23.0, 23.0, -4.6, -3.4, M_CONC, M_WATER, 12.0)

    # North & South concrete/stone river quay promenades + sloped embankments
    for side in (-1, 1):
        y_wat = side * 21.8
        y_prom = side * 25.0
        y_top = side * 28.8
        # Lower riverside pedestrian quay at z=-1.85 m
        mb.box(-56.0, 66.0, min(y_wat, y_prom), max(y_wat, y_prom), -4.8, -1.85, M_CONC, M_COBBLE, 4.0)
        # Sloped grassy/cobble river bank climbing from z=-1.85 to z=0.0 m
        p0 = (-56.0, y_prom, -1.85)
        p1 = (66.0, y_prom, -1.85)
        p2 = (66.0, y_top, 0.0)
        p3 = (-56.0, y_top, 0.0)
        if side < 0:
            mb.quad(p3, p2, p1, p0, [(0, 0), (24, 0), (24, 1.2), (0, 1.2)], M_GRASS)
        else:
            mb.quad(p0, p1, p2, p3, [(0, 0), (24, 0), (24, 1.2), (0, 1.2)], M_GRASS)

    # South bank Arsenalo St embankment avenue & historic plateau (y=-72..-28.8)
    mb.box(-56.0, 66.0, -72.0, -28.8, -4.8, 0.0, M_CONC, M_GRASS, 10.0)
    mb.box(-54.0, 14.0, -37.0, -29.0, -0.05, 0.06, M_CONC, M_ASPHALT, 7.0)
    mb.box(-54.0, 14.0, -39.2, -37.0, 0.0, 0.16, M_CONC, M_PAVER, 3.0)
    # North bank Zirmunu / Rinktines St approach plateau (y=+28.8..+48)
    mb.box(-56.0, 66.0, 28.8, 48.0, -4.8, 0.0, M_CONC, M_GRASS, 10.0)
    mb.box(-54.0, 64.0, 30.0, 38.0, -0.05, 0.06, M_CONC, M_ASPHALT, 7.0)


def build_mindaugas_bridge(mb):
    """
    King Mindaugas Bridge (Karaliaus Mindaugo tiltas, 2003) across the Neris River:
    - Twin riveted blue-grey steel box-girder tied arches spanning 64 m (y=-32..+32)
    - Sloped concrete abutments, 4-lane asphalt deck, red-brick pedestrian sidewalks,
      galvanized crash barriers, steel suspender rods, multi-rail guardrails & Via Baltica signage.
    """
    # Approach roadway ramps + heavy concrete abutments
    mb.box(-10.8, 10.8, -46.0, -29.0, -1.6, 0.65, M_CONC, M_ASPHALT, 6.0)
    mb.box(-10.8, 10.8, 29.0, 46.0, -1.6, 0.65, M_CONC, M_ASPHALT, 6.0)
    for ay in (-29.5, 29.5):
        mb.box(-11.4, 11.4, ay - 2.6, ay + 2.6, -4.6, 0.72, M_CONC, M_CONC, 3.5)

    # Cambered bridge deck (y=-31..+31, 20 segments)
    n_seg = 20
    y_span = 31.0

    def deck_z(y):
        t = y / y_span
        return 0.68 + 0.85 * (1.0 - t * t)

    def arch_z(y):
        t = y / y_span
        return 0.95 + 11.2 * (1.0 - t * t)

    for k in range(n_seg):
        ya = -y_span + (2.0 * y_span) * k / n_seg
        yb = -y_span + (2.0 * y_span) * (k + 1) / n_seg
        za, zb = deck_z(ya), deck_z(yb)
        # Structural steel underside box girder
        mb.beam((0.0, ya, za - 0.55), (0.0, yb, zb - 0.55), 14.5, 1.05, M_BSTEEL, 4.0)
        # 4-lane asphalt carriageway (x=-6.6..+6.6)
        mb.quad((-6.6, ya, za), (6.6, ya, za), (6.6, yb, zb), (-6.6, yb, zb), [(0, 0), (2.2, 0), (2.2, 0.6), (0, 0.6)], M_ASPHALT)
        # Twin red-brick pedestrian/cycle decks (matches 08_vilnius_mindaugas_neris.jpg!)
        mb.quad((-10.4, ya, za + 0.14), (-6.8, ya, za + 0.14), (-6.8, yb, zb + 0.14), (-10.4, yb, zb + 0.14),
                [(0, 0), (1.2, 0), (1.2, 0.8), (0, 0.8)], M_PAVER)
        mb.quad((6.8, ya, za + 0.14), (10.4, ya, za + 0.14), (10.4, yb, zb + 0.14), (6.8, yb, zb + 0.14),
                [(0, 0), (1.2, 0), (1.2, 0.8), (0, 0.8)], M_PAVER)
        # Steel deck edge fascia girders
        for sx in (-10.45, 10.45):
            mb.beam((sx, ya, za - 0.18), (sx, yb, zb - 0.18), 0.35, 0.72, M_BSTEEL, 3.0)
        # White center double line & dashed lane dividers
        mb.beam((-0.14, ya, za + 0.025), (-0.14, yb, zb + 0.025), 0.11, 0.03, M_WHITE)
        mb.beam((0.14, ya, za + 0.025), (0.14, yb, zb + 0.025), 0.11, 0.03, M_WHITE)
        if k % 2 == 0:
            mb.beam((-3.3, ya, za + 0.025), (-3.3, yb, zb + 0.025), 0.10, 0.03, M_WHITE)
            mb.beam((3.3, ya, za + 0.025), (3.3, yb, zb + 0.025), 0.10, 0.03, M_WHITE)

        # Galvanized W-beam crash barriers separating roadway from brick sidewalks (ref 08!)
        for gx in (-6.75, 6.75):
            mb.beam((gx, ya, za + 0.68), (gx, yb, zb + 0.68), 0.12, 0.28, M_GALV)
            mb.box(gx - 0.07, gx + 0.07, ya - 0.07, ya + 0.07, za, za + 0.78, M_DARK, M_GALV, 1.0)
        # Multi-rail dark-steel outer pedestrian railings (4 horizontal rails, ref 08!)
        for rx in (-10.35, 10.35):
            for rz in (0.38, 0.64, 0.90, 1.18):
                mb.beam((rx, ya, za + rz), (rx, yb, zb + rz), 0.06, 0.06, M_DARK)
            mb.box(rx - 0.06, rx + 0.06, ya - 0.06, ya + 0.06, za + 0.12, za + 1.22, M_DARK, M_DARK, 1.0)

        # Twin Iconic Riveted Blue-Grey Steel Box-Girder Arches (slightly inward leaning!)
        aza, azb = arch_z(ya), arch_z(yb)
        for sx in (-1, 1):
            ax_a = sx * (7.35 - 0.55 * (1.0 - (ya / y_span) ** 2))
            ax_b = sx * (7.35 - 0.55 * (1.0 - (yb / y_span) ** 2))
            mb.beam((ax_a, ya, aza), (ax_b, yb, azb), 1.08, 1.18, M_BSTEEL, 4.0)

    # Vertical & Diagonal Steel Suspender Rods connecting twin arches to bridge deck (ref 08!)
    for k in range(2, n_seg - 1):
        yk = -y_span + (2.0 * y_span) * k / n_seg
        zk_d = deck_z(yk)
        zk_a = arch_z(yk)
        for sx in (-1, 1):
            ax = sx * (7.35 - 0.55 * (1.0 - (yk / y_span) ** 2))
            mb.cyl((sx * 7.25, yk, zk_d), (ax, yk, zk_a - 0.35), 0.07, 0.07, 8, M_DARK, M_DARK)
            # Signature diagonal tension hanger near arch quarters (visible in ref 08!)
            if k in (4, 15):
                y_diag = yk + (3.2 if k == 4 else -3.2)
                mb.cyl((sx * 7.25, y_diag, deck_z(y_diag)), (ax, yk, zk_a - 0.35), 0.06, 0.06, 8, M_DARK, M_DARK)

    # Overhead steel wind-bracing cross struts between the two arches near the crown
    for cy in (-11.0, -5.5, 0.0, 5.5, 11.0):
        az = arch_z(cy)
        ax = 7.35 - 0.55 * (1.0 - (cy / y_span) ** 2)
        mb.beam((-ax, cy, az - 0.10), (ax, cy, az - 0.10), 0.55, 0.45, M_BSTEEL, 3.0)

    # Bridge lamps along deck sidewalks
    for ly in (-22.0, -8.0, 8.0, 22.0):
        lz = deck_z(ly) + 0.14
        mb.lamp_post(-10.1, ly, lz, 7.2, (1, 0, 0), M_DARK, M_GLOW, dual=False)
        mb.lamp_post(10.1, ly, lz, 7.2, (-1, 0, 0), M_DARK, M_GLOW, dual=False)

    # Lithuanian A2 / E67 Via Baltica & Karaliaus Mindaugo Tiltas Portal Gantry at South-West Arsenalo St / Bridgehead!
    gy = -31.8
    for gx in (-11.2, 11.2):
        mb.cyl((gx, gy, 0.0), (gx, gy, 9.0), 0.20, 0.18, 10, M_GALV, M_GALV)
    mb.beam((-11.4, gy, 7.4), (11.4, gy, 7.4), 0.30, 0.30, M_GALV)
    mb.beam((-11.4, gy, 8.7), (11.4, gy, 8.7), 0.30, 0.30, M_GALV)
    mb.sign_plate((0.0, gy + 0.22, 8.0), (0, 1, 0), (0, 0, 1), 11.8, 3.0, UV_VIABALTICA, M_ATLAS, M_GALV, 0.12)
    mb.sign_plate((0.0, gy - 0.22, 8.0), (0, -1, 0), (0, 0, 1), 11.8, 3.0, UV_VIABALTICA, M_ATLAS, M_GALV, 0.12)

    # Heritage Bridge Plaque & JUDU Transit Stop at South Bridgehead (y=-34)
    mb.box(-11.8, -10.8, -34.2, -33.2, 0.0, 1.4, M_CONC, M_CONC, 2.0)
    mb.sign_plate((-11.3, -33.15, 1.95), (0, 1, 0), (0, 0, 1), 1.65, 1.15, UV_BRIDGE_PLAQUE, M_ATLAS, M_DARK, 0.08)
    mb.cyl((11.4, -36.5, 0.0), (11.4, -36.5, 3.4), 0.07, 0.07, 8, M_DARK, M_DARK)
    mb.sign_plate((11.4, -36.4, 2.45), (0, 1, 0), (0, 0, 1), 1.45, 1.55, UV_JUDU_TRANSIT, M_ATLAS, M_DARK, 0.08)


def build_gediminas_castle_hill_and_tower(mb):
    """
    Steep grassy Gediminas Castle Hill (z=0..26 m) + funicular track + battered fieldstone bastion
    + iconic XIV c. Octagonal Red-Brick Gediminas Tower (z=26..44.5 m) with Lithuanian flag
    + Upper Castle Gothic Red-Brick Palace Ruins (matching refs 05, 06, 07!).
    """
    hx, hy = 35.0, -52.0
    # Sculpted organic smooth grass-terraced Gediminas Castle Hill mound (48 radial x 14 S-curve rings,
    # SHARED welded vertices so Blender computes true smooth Phong normals with ZERO polygonal facets!)
    segs = 48
    n_rings = 14
    bm_rings = []
    top_pts = []
    for k in range(n_rings):
        t = k / (n_rings - 1)  # 0 at base, 1 at summit plateau
        # Smooth organic S-curve glacis slope + subtle grass terracing benches
        s_curve = t * t * (3.0 - 2.0 * t)
        terrace = 0.025 * math.sin(t * 6.0 * math.pi) * (1.0 - t)
        rz = -1.5 + 26.0 * min(1.0, max(0.0, s_curve + terrace))
        # Broad natural elliptical foothills tapering smoothly to hilltop courtyard
        rx_base = 44.0 * (1.0 - t) + 16.4 * t + 2.8 * math.sin(t * math.pi)
        ry_base = 34.5 * (1.0 - t) + 12.6 * t + 2.2 * math.sin(t * math.pi)
        row_verts = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            # Organic natural hilltop landform asymmetry (zero mechanical cone ridges!)
            wob = (1.0 - 0.55 * t) * (1.0 + 0.055 * math.cos(2.0 * a - 0.6) + 0.032 * math.sin(3.0 * a + 0.4) + 0.018 * math.cos(5.0 * a))
            px = hx + rx_base * wob * math.cos(a)
            py = hy + ry_base * wob * math.sin(a)
            # Subtle organic elevation undulation around flank (flat at summit rim t=1)
            dz_org = (1.0 - t) * t * 1.45 * (math.sin(2.0 * a + 0.5) + 0.5 * math.cos(3.0 * a))
            v = mb.bm.verts.new(Vector((px, py, rz + dz_org)))
            row_verts.append(v)
            if k == n_rings - 1:
                top_pts.append((px, py, rz))
        bm_rings.append(row_verts)

    for k in range(n_rings - 1):
        r0 = bm_rings[k]
        r1 = bm_rings[k + 1]
        v0 = k * 0.65
        v1 = (k + 1) * 0.65
        for i in range(segs):
            j = (i + 1) % segs
            try:
                f = mb.bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                f.material_index = M_GRASS
                f.smooth = True
                u0 = i * (26.0 / segs)
                u1 = (i + 1) * (26.0 / segs)
                for lp, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    lp[mb.uv].uv = uv
            except ValueError:
                pass

    # Cobblestone hilltop Upper Castle courtyard plateau at z=24.5 m
    ctr = (hx, hy, 24.55)
    for i in range(segs):
        j = (i + 1) % segs
        mb.tri(ctr, top_pts[i], top_pts[j], [(0.5, 0.5), (1.0, 0.0), (1.0, 1.0)], M_COBBLE)

    # Fieldstone perimeter curtain wall wrapping the Castle Hill rim (z=23.4..27.2 m)
    for i in range(0, segs, 2):
        j = (i + 2) % segs
        a0, a1 = top_pts[i], top_pts[j]
        mb.beam((a0[0], a0[1], 25.3), (a1[0], a1[1], 25.3), 1.35, 3.0, M_RUBBLE, 3.5)

    # Iconic Diagonal Gediminas Hill Funicular Track climbing the North slope (ref 07!)
    p_fun_bot = Vector((hx - 8.2, hy + 30.5, 0.35))
    p_fun_top = Vector((hx - 2.6, hy + 12.6, 24.5))
    mb.beam(p_fun_bot, p_fun_top, 2.5, 0.58, M_CONC, 3.5)
    mb.beam(p_fun_bot + Vector((-0.72, 0, 0.38)), p_fun_top + Vector((-0.72, 0, 0.38)), 0.14, 0.16, M_DARK)
    mb.beam(p_fun_bot + Vector((0.72, 0, 0.38)), p_fun_top + Vector((0.72, 0, 0.38)), 0.14, 0.16, M_DARK)
    # Proper dark-slate & fieldstone masonry upper funicular pavilion integrated into the stone bastion wall!
    fx0, fx1 = p_fun_top.x - 2.4, p_fun_top.x + 2.4
    fy0, fy1 = p_fun_top.y - 2.0, p_fun_top.y + 1.4
    mb.box(fx0 - 0.25, fx1 + 0.25, fy0 - 0.2, fy1 + 0.25, 22.8, 25.2, M_RUBBLE, M_CONC, 3.2)
    mb.box(fx0, fx1, fy0, fy1, 25.15, 27.6, M_RUBBLE, M_DARK, 3.2)
    # Recessed dark mullioned panoramic viewing bays on north & flank faces
    mb.rect_window((p_fun_top.x - 1.0, fy1 + 0.02, 26.35), (0, 1, 0), (0, 0, 1), 1.45, 1.55, M_DARK, M_GLASS, M_CONC, 0.18, True)
    mb.rect_window((p_fun_top.x + 1.0, fy1 + 0.02, 26.35), (0, 1, 0), (0, 0, 1), 1.45, 1.55, M_DARK, M_GLASS, M_CONC, 0.18, True)
    # Dark slate-tile hipped roof crowning the upper funicular pavilion
    mb.hipped_roof(fx0, fx1, fy0, fy1, 27.62, 1.45, M_SLATE, hip_in=1.2, overhang=0.38)
    # Lower funicular stone-and-plaster boarding house at hill foot
    mb.box(p_fun_bot.x - 2.4, p_fun_bot.x + 2.4, p_fun_bot.y - 1.4, p_fun_bot.y + 1.6, -0.5, 3.1, M_CREAM, M_SLATE, 2.8)
    mb.hipped_roof(p_fun_bot.x - 2.4, p_fun_bot.x + 2.4, p_fun_bot.y - 1.4, p_fun_bot.y + 1.6, 3.1, 1.25, M_SLATE, hip_in=1.1, overhang=0.35)

    # === ICONIC OCTAGONAL RED-BRICK GEDIMINAS TOWER (West Summit of Castle Hill!) ===
    tx, ty = hx - 8.5, hy + 1.5
    # Battered rough fieldstone rubble bastion base (z=21.2..28.2 m, matches refs 05 & 06!)
    mb.lathe(
        (tx, ty, 21.2),
        [(8.4, 0.0), (7.6, 3.5), (6.8, 7.0)],
        8, M_RUBBLE, uv_scale=3.8, smooth=False, phase=math.pi / 8.0,
    )
    # Octagonal 3-storey medieval red-brick tower shaft (radius 6.05 m, z=27.8..43.0 m)
    oct_r = 6.05
    mb.lathe(
        (tx, ty, 27.8),
        [
            (oct_r + 0.18, 0.0),
            (oct_r + 0.18, 0.55),
            (oct_r, 0.60),
            (oct_r, 5.20),
            (oct_r + 0.18, 5.35),   # Brick stringcourse 1
            (oct_r + 0.18, 5.65),
            (oct_r - 0.06, 5.70),
            (oct_r - 0.06, 10.30),
            (oct_r + 0.14, 10.45),  # Brick stringcourse 2
            (oct_r + 0.14, 10.75),
            (oct_r - 0.12, 10.80),
            (oct_r - 0.12, 14.95),
            (oct_r + 0.22, 15.10),  # Machicolated upper cornice
            (oct_r + 0.22, 15.65),
            (oct_r - 0.55, 15.65),
        ],
        8, M_BRICK, uv_scale=3.6, smooth=False, phase=math.pi / 8.0,
    )
    # Recessed rooftop timber-planked observation deck at z=42.75 m
    deck_pts = []
    for i in range(8):
        a = math.pi / 8.0 + 2.0 * math.pi * i / 8.0
        deck_pts.append((tx + (oct_r - 0.55) * math.cos(a), ty + (oct_r - 0.55) * math.sin(a), 42.75))
    for i in range(8):
        j = (i + 1) % 8
        mb.tri((tx, ty, 42.75), deck_pts[i], deck_pts[j], [(0.5, 0.5), (1, 0), (1, 1)], M_TIMBER)
        # Crenellated brick parapet merlons around each octagonal face
        p_a = Vector(deck_pts[i])
        p_b = Vector(deck_pts[j])
        mid = 0.5 * (p_a + p_b)
        d = (p_b - p_a).normalized()
        for frac in (-0.30, 0.30):
            mc = mid + d * (frac * (p_b - p_a).length)
            mb.beam(mc - d * 0.72 + Vector((0, 0, 0.55)), mc + d * 0.72 + Vector((0, 0, 0.55)), 0.55, 1.15, M_BRICK, 2.5)

    # 24 Recessed Gothic Arched Windows/Embrasures across all 8 octagonal faces x 3 stories!
    for i in range(8):
        face_ang = (2.0 * math.pi * i / 8.0) + math.pi / 4.0
        nrm = Vector((math.cos(face_ang), math.sin(face_ang), 0.0))
        apothem = oct_r * math.cos(math.pi / 8.0)
        for fl, (wz, ww, wh) in enumerate(((30.6, 1.85, 2.35), (35.4, 1.48, 2.55), (40.0, 1.45, 2.45))):
            c_pt = Vector((tx, ty, wz)) + nrm * (apothem - 0.02 - fl * 0.05)
            mb.arched_window(c_pt, nrm, (0, 0, 1), ww, wh, M_BRICK, M_GLASS, M_RUBBLE, 0.34, mullions=(fl > 0), segs=6)

    # Tall White Flagpole & Billowing Lithuanian Yellow-Green-Red National Flag at Tower Summit!
    mb.cyl((tx, ty, 42.70), (tx, ty, 54.8), 0.13, 0.07, 10, M_WHITE, M_WHITE)
    mb.sign_plate((tx + 2.35, ty, 53.0), (0, 1, 0), (0, 0, 1), 4.5, 2.7, UV_LT_FLAG, M_ATLAS, M_ATLAS, 0.04)

    # Museum heritage plaque at Castle Hill base approach
    mb.box(hx - 15.8, hx - 13.8, hy + 27.5, hy + 28.5, 0.0, 1.2, M_RUBBLE, M_CONC, 2.0)
    mb.sign_plate((hx - 14.8, hy + 28.55, 1.95), (0, 1, 0), (0, 0, 1), 1.85, 1.25, UV_GEDIMINAS_PLAQUE, M_ATLAS, M_DARK, 0.08)

    # === UPPER CASTLE GOTHIC RED-BRICK PALACE RUINS (East Summit, matching refs 05 & 07!) ===
    rx0, rx1, ry0, ry1 = hx + 3.5, hx + 14.5, hy - 6.5, hy + 2.5
    # Fieldstone lower ruin base + tall iconic red-brick Gothic blind-arcade ruin wall
    mb.box(rx0, rx1, ry0, ry1, 23.6, 28.4, M_RUBBLE, M_TIMBER, 3.6)
    mb.box(rx0, rx1, ry1 - 1.35, ry1, 28.2, 34.2, M_BRICK, M_BRICK, 3.6)
    mb.box(rx0, rx0 + 1.35, ry0, ry1, 28.2, 32.0, M_BRICK, M_BRICK, 3.6)
    mb.box(rx1 - 1.35, rx1, ry0, ry1, 28.2, 31.4, M_BRICK, M_BRICK, 3.6)
    # 3 giant Gothic blind arches recessed along the North palace ruin facade (visible in ref 05!)
    for ax in (rx0 + 2.2, rx0 + 5.5, rx0 + 8.8):
        mb.arched_window((ax, ry1 + 0.02, 31.1), (0, 1, 0), (0, 0, 1), 2.55, 4.4, M_BRICK, M_BRICK, M_RUBBLE, 0.36, mullions=False, segs=8)


def build_baltic_historic_streetfront(mb):
    """
    Baltic Historic Old Town & Arsenal Streetfront along Arsenalo St (West of Castle Hill,
    matching the cream & ochre neoclassical buildings with clay-tile roofs in refs 05 & 08).
    """
    # 1. Historic White/Cream Neoclassical Arsenal Wing (x=-29..-14, y=-48..-39.5)
    ax0, ax1, ay0, ay1 = -29.5, -13.8, -48.5, -39.5
    mb.box(ax0, ax1, ay0, ay1, -1.4, 1.1, M_RUBBLE, M_CONC, 3.4)
    mb.box(ax0 + 0.1, ax1 - 0.1, ay0 + 0.1, ay1 - 0.1, 1.0, 8.6, M_CREAM, M_CONC, 4.2)
    mb.box(ax0 - 0.25, ax1 + 0.25, ay0 - 0.25, ay1 + 0.25, 8.35, 8.80, M_WHITE, M_CLAY, 3.0)
    mb.hipped_roof(ax0, ax1, ay0, ay1, 8.75, 4.2, M_CLAY, hip_in=3.4, overhang=0.55)
    # Rhythmic neoclassical windows + arched ground entry
    mb.arched_window((-21.6, ay1 - 0.08, 2.7), (0, 1, 0), (0, 0, 1), 2.4, 3.4, M_WHITE, M_GLASS, M_CONC, 0.24, True, segs=8)
    for wx in (-26.8, -24.2, -19.0, -16.4):
        mb.rect_window((wx, ay1 - 0.08, 2.9), (0, 1, 0), (0, 0, 1), 1.45, 2.05, M_WHITE, M_GLASS, M_WHITE, 0.18, True)
    for wx in (-26.8, -24.2, -21.6, -19.0, -16.4):
        mb.rect_window((wx, ay1 - 0.08, 6.2), (0, 1, 0), (0, 0, 1), 1.45, 2.15, M_WHITE, M_GLASS, M_WHITE, 0.18, True, pediment=True)
        mb.rect_window((wx, ay0 + 0.08, 6.2), (0, -1, 0), (0, 0, 1), 1.45, 2.15, M_WHITE, M_GLASS, M_WHITE, 0.18, True)

    # 2. Warm Baltic Ochre Historic Old Town Building (x=-48..-30.5, y=-49..-39.5)
    bx0, bx1, by0, by1 = -48.0, -30.5, -49.2, -39.5
    mb.box(bx0, bx1, by0, by1, -1.4, 1.1, M_CONC, M_CONC, 3.4)
    mb.box(bx0 + 0.1, bx1 - 0.1, by0 + 0.1, by1 - 0.1, 1.0, 11.4, M_OCHRE, M_CONC, 4.2)
    mb.box(bx0 - 0.28, bx1 + 0.28, by0 - 0.28, by1 + 0.28, 11.15, 11.65, M_WHITE, M_CLAY, 3.0)
    mb.hipped_roof(bx0, bx1, by0, by1, 11.60, 4.5, M_CLAY, hip_in=3.6, overhang=0.55)
    for wx in (-45.0, -41.5, -38.0, -34.5):
        mb.arched_window((wx, by1 - 0.08, 2.8), (0, 1, 0), (0, 0, 1), 1.65, 2.6, M_WHITE, M_GLASS, M_CONC, 0.20, True, segs=6)
        mb.rect_window((wx, by1 - 0.08, 6.4), (0, 1, 0), (0, 0, 1), 1.55, 2.1, M_WHITE, M_GLASS, M_WHITE, 0.18, True, pediment=True)
        mb.rect_window((wx, by1 - 0.08, 9.6), (0, 1, 0), (0, 0, 1), 1.55, 1.9, M_WHITE, M_GLASS, M_WHITE, 0.18, True)
        mb.rect_window((wx, by0 + 0.08, 6.4), (0, -1, 0), (0, 0, 1), 1.55, 2.1, M_WHITE, M_GLASS, M_WHITE, 0.18, True)

    # Classic Baltic Old Town dark-iron embankment lamps along Arsenalo St
    for lx in (-44.0, -31.0, -18.0):
        mb.lamp_post(lx, -37.5, 0.16, 6.4, (0, 1, 0), M_DARK, M_GLOW, dual=False)


def main():
    clear_scene()
    mats = make_materials()
    mb = MeshBuilder()
    build_neris_river_and_embankments(mb)
    build_mindaugas_bridge(mb)
    build_gediminas_castle_hill_and_tower(mb)
    build_baltic_historic_streetfront(mb)
    export_landmark_glb(mb, mats, "LT_Vilnius_Gediminas_Neris_Bridge", "lt_vilnius_gediminas_neris_bridge", jpeg_q=78)


if __name__ == "__main__":
    main()
