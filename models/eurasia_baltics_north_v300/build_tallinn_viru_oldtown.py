#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1:1 photorealistic PolyHaven PBR landmark:
  ee_tallinn_viru_oldtown.glb
  Tallinn Viru Gate (Viru varav) twin circular medieval limestone barbican towers with steep
  conical red-clay tile roofs, medieval limestone town wall & pointed side arches, cobbled Viru St,
  Hanseatic Old Town facades (real window_atlas_de.jpg), Town Hall / St. Olaf gothic copper spire,
  and Estonian 4/E67 Via Baltica directional gantry & tram tracks.

Grounded to Wikimedia Commons references:
  04_tallinn_viru_gate_front.jpg, 05_tallinn_viru_gate_street.jpg, 06_tallinn_oldtown_spires.jpg
Zero baked geometric trees. Zero literal Cyrillic in source.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from bn_common import (
    WIN_GRID_UVS,
    MeshBuilder,
    clear_scene,
    export_landmark_glb,
    make_pbr_tex_mat,
    make_solid_mat,
)

UV_EE_GANTRY = (0.004, 0.996, 0.664, 0.996)
UV_VIRU_PLAQUE = (0.004, 0.496, 0.334, 0.656)
UV_EE_FLAG = (0.504, 0.996, 0.334, 0.656)
UV_VIRU_SHOP = (0.004, 0.496, 0.004, 0.326)
UV_VIRU_TRAM = (0.504, 0.996, 0.004, 0.326)


def make_materials():
    return [
        make_pbr_tex_mat("Tall_Limestone", "ph_tallinn_limestone_diff.jpg", "ph_tallinn_limestone_nor.jpg", rough=0.88, nor_strength=1.05),  # 0
        make_pbr_tex_mat("Tall_ClayRoof", "ph_clay_roof_diff.jpg", "ph_clay_roof_nor.jpg", rough=0.74, nor_strength=0.95),                   # 1
        make_pbr_tex_mat("Tall_Cobble", "ph_cobble_diff.jpg", "ph_cobble_nor.jpg", rough=0.84, nor_strength=0.95),                           # 2
        make_pbr_tex_mat("Tall_Asphalt", "ph_asphalt_diff.jpg", "ph_asphalt_nor.jpg", rough=0.84, nor_strength=0.95),                        # 3
        make_pbr_tex_mat("Tall_Cream", "ph_cream_plaster_diff.jpg", "ph_stucco_nor.jpg", rough=0.80, nor_strength=0.45),                     # 4
        make_pbr_tex_mat("Tall_Ochre", "ph_ochre_plaster_diff.jpg", "ph_stucco_nor.jpg", rough=0.80, nor_strength=0.45),                     # 5
        make_pbr_tex_mat("Tall_Copper", "ph_copper_patina_diff.jpg", "ph_copper_patina_nor.jpg", rough=0.46, metal=0.68, nor_strength=0.95), # 6
        make_pbr_tex_mat("Tall_Grass", "ph_grass_diff.jpg", "ph_grass_nor.jpg", rough=0.94, nor_strength=0.85),                              # 7
        make_pbr_tex_mat("Tall_WinDark", "ph_window_dark.jpg", None, rough=0.12, metal=0.18),                                                # 8
        make_pbr_tex_mat("Tall_Atlas", "atlas_tallinn_viru.jpg", None, rough=0.42, metal=0.06),                                              # 9
        make_solid_mat("Tall_GreenRoof", (0.42, 0.56, 0.24, 1.0), rough=0.46, metal=0.45),                                                   # 10 (iconic Viru lime-green metal roof!)
        make_solid_mat("Tall_DarkIron", (0.14, 0.16, 0.18, 1.0), rough=0.44, metal=0.78),                                                    # 11
        make_solid_mat("Tall_GalvSteel", (0.68, 0.71, 0.74, 1.0), rough=0.36, metal=0.84),                                                   # 12
        make_solid_mat("Tall_White", (0.93, 0.94, 0.94, 1.0), rough=0.72, metal=0.0),                                                        # 13
        make_solid_mat("Tall_Gold", (0.86, 0.68, 0.22, 1.0), rough=0.26, metal=0.88),                                                        # 14
        make_solid_mat("Tall_Timber", (0.32, 0.20, 0.12, 1.0), rough=0.82, metal=0.0),                                                       # 15
        make_solid_mat("Tall_LampGlow", (0.98, 0.93, 0.80, 1.0), rough=0.20, emit_rgba=(1.0, 0.94, 0.80, 1.0), emit_strength=1.8),           # 16
    ]


M_LIME, M_CLAY, M_COBBLE, M_ASPHALT, M_CREAM, M_OCHRE, M_COPPER, M_GRASS, M_WIN, M_ATLAS = range(10)
M_GROOF, M_DARK, M_GALV, M_WHITE, M_GOLD, M_TIMBER, M_GLOW = range(10, 17)


def build_viru_ground_and_ring(mb):
    """Cobbled Viru Street & Old Town plaza + Pärnu mnt / Viru Ring asphalt boulevard & tram tracks."""
    # Wide cobblestone Viru plaza & Old Town street running North (+Y) through Viru Gate
    mb.box(-46.0, 46.0, -16.0, 56.0, -1.5, 0.0, M_LIME, M_COBBLE, 5.5)
    # South Viru Ring / Parnu mnt E67 boulevard (y=-34..-15.5)
    mb.box(-54.0, 54.0, -34.0, -15.5, -1.5, 0.0, M_LIME, M_ASPHALT, 7.5)
    # Raised cobblestone sidewalks & grassy Viru bastion terrace on West approach (ref 04 left!)
    mb.box(-44.0, -10.5, -15.5, 2.5, 0.0, 1.05, M_LIME, M_GRASS, 5.0)
    mb.box(-44.0, -10.3, -15.5, 2.7, 1.02, 1.28, M_LIME, M_LIME, 3.0)
    # Crisp white boulevard markings & twin Tallinn tram tracks along Viru Ring (y=-24)
    for my in (-27.0, -26.8, -19.0):
        mb.box(-52.0, 52.0, my - 0.07, my + 0.07, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    for ry in (-23.8, -22.7, -21.2, -20.1):
        mb.box(-52.0, 52.0, ry - 0.06, ry + 0.06, 0.01, 0.05, M_DARK, M_GALV, 2.0)


def build_viru_gate_towers_and_wall(mb):
    """
    Iconic XIV c. Viru Gate (Viru varav): twin smooth circular medieval limestone barbican towers
    with steep conical terracotta-tile roofs, medieval limestone wall & pointed side arches (refs 04 & 05!).
    """
    gy = 6.0
    for sx in (-1, 1):
        tx = sx * 7.8
        # Smooth 28-segment circular medieval limestone tower shaft (r = 3.55 -> 3.35 m, z = -1.2..13.8 m)
        tower_prof = [
            (3.75, -1.2),
            (3.65, 1.8),
            (3.45, 2.2),
            (3.38, 12.6),
            (3.55, 13.0),  # Corbelled stone cornice ring under eaves
            (3.68, 13.8),
        ]
        mb.lathe_smooth((tx, gy, 0.0), tower_prof, 28, M_LIME, uv_scale=3.8, smooth=True)
        # Steep iconic Conical Red-Clay Terracotta Tile Roof (z = 13.7..22.2 m, smooth 28-seg lathe!)
        cone_prof = [
            (4.15, 0.0),
            (3.45, 1.6),
            (2.40, 4.0),
            (1.30, 6.2),
            (0.35, 8.0),
            (0.06, 8.6),
        ]
        mb.lathe_smooth((tx, gy, 13.7), cone_prof, 28, M_CLAY, uv_scale=3.2, smooth=True)
        # Slender wrought-iron spire finial, golden orb & medieval weathervane pennant (ref 04!)
        mb.cyl((tx, gy, 22.1), (tx, gy, 26.2), 0.08, 0.04, 8, M_DARK, M_GOLD)
        mb.lathe_smooth((tx, gy, 23.4), [(0.06, 0.0), (0.34, 0.30), (0.06, 0.60)], 12, M_GOLD, 1.0, True)
        mb.box(tx, tx + 0.95, gy - 0.03, gy + 0.03, 24.8, 25.35, M_DARK, M_DARK, 1.0)

        # Recessed medieval watchtower embrasure windows around each circular tower (3 levels)
        for ang_deg in (-90, -45, -135, 90):
            rad = math.radians(ang_deg)
            nrm = Vector((math.cos(rad), math.sin(rad), 0.0))
            for wz in (5.2, 8.8, 11.8):
                pt = Vector((tx, gy, wz)) + nrm * 3.38
                mb.rect_window(pt, nrm, (0, 0, 1), 0.68, 1.15, M_LIME, M_WIN, M_LIME, 0.24, mullions=False, uv_rect=WIN_GRID_UVS[0])

    # Flanking Medieval Limestone Curtain Wall segments with Pointed Pedestrian Side Archways & Red-Tile Roofs!
    for sx in (-1, 1):
        wx0 = -19.2 if sx < 0 else 11.1
        wx1 = -11.1 if sx < 0 else 19.2
        wcx = 0.5 * (wx0 + wx1)
        mb.box(wx0, wx1, gy - 1.35, gy + 1.35, -1.2, 6.6, M_LIME, M_CLAY, 3.6)
        mb.hipped_roof(wx0 - 0.1, wx1 + 0.1, gy - 1.45, gy + 1.45, 6.55, 2.35, M_CLAY, hip_in=0.6, overhang=0.35)
        # Pointed Gothic pedestrian archway on front & rear of curtain wall (visible in ref 04 & 05!)
        mb.arched_window((wcx, gy - 1.36, 2.2), (0, -1, 0), (0, 0, 1), 3.1, 4.1, M_LIME, M_DARK, M_COBBLE, 0.28, mullions=False, segs=6)
        mb.arched_window((wcx, gy + 1.36, 2.2), (0, 1, 0), (0, 0, 1), 3.1, 4.1, M_LIME, M_DARK, M_COBBLE, 0.28, mullions=False, segs=6)
        # Twin upper embrasure windows above arch
        for dx in (-1.2, 1.2):
            mb.rect_window((wcx + dx, gy - 1.36, 5.4), (0, -1, 0), (0, 0, 1), 0.65, 0.95, M_LIME, M_WIN, M_LIME, 0.18, False, uv_rect=WIN_GRID_UVS[1])

    # Massive Western Medieval Bastion Round Turret flanking the left wall (exact match to ref 04 far left!)
    mb.lathe_smooth((-24.5, gy - 0.5, 0.0), [(5.8, -1.2), (5.6, 8.6), (5.8, 9.2)], 24, M_LIME, 4.0, True)
    mb.lathe_smooth((-24.5, gy - 0.5, 9.1), [(6.2, 0.0), (4.4, 3.2), (1.8, 6.4), (0.1, 8.2)], 24, M_CLAY, 3.6, True)

    # Viru Gate UNESCO Heritage Plaque & Estonian Flagpole near entrance
    mb.box(-12.2, -10.4, -2.5, -1.6, 0.0, 1.2, M_LIME, M_LIME, 2.0)
    mb.sign_plate((-11.3, -2.55, 1.85), (0, -1, 0), (0, 0, 1), 1.85, 1.25, UV_VIRU_PLAQUE, M_ATLAS, M_DARK, 0.08)
    mb.cyl((12.4, -3.5, 0.0), (12.4, -3.5, 11.4), 0.10, 0.06, 8, M_WHITE, M_GOLD)
    mb.sign_plate((13.75, -3.5, 10.0), (0, -1, 0), (0, 0, 1), 2.55, 1.55, UV_EE_FLAG, M_ATLAS, M_ATLAS, 0.03)


def build_hanseatic_streetfront_and_spire(mb):
    """
    Hanseatic Old Town merchant houses lining Viru Street (including the signature pale limestone
    house with lime-green metal roof on the right in ref 05!) + iconic Tallinn Town Hall / St. Olaf
    copper spire framed cleanly between the twin Viru Gate towers (exact ref 04 composition!).
    """
    # 1. Right-Foreground Hanseatic Limestone House with Bright Lime-Green Metal Roof (ref 05!)
    hx0, hx1, hy0, hy1 = 18.0, 36.0, -13.5, 5.2
    mb.box(hx0, hx1, hy0, hy1, -1.2, 9.2, M_LIME, M_GROOF, 3.8)
    mb.box(hx0 - 0.25, hx1 + 0.25, hy0 - 0.25, hy1 + 0.25, 8.95, 9.40, M_WHITE, M_GROOF, 2.5)
    mb.hipped_roof(hx0, hx1, hy0, hy1, 9.35, 4.4, M_GROOF, hip_in=2.8, overhang=0.45)
    # Central pointed decorative limestone gable facing Viru Street (-X)
    mb.box(hx0 - 0.35, hx0 + 1.8, -6.2, -1.8, 9.2, 12.6, M_LIME, M_GROOF, 2.8)
    mb.tri((hx0 - 0.36, -6.2, 12.6), (hx0 - 0.36, -1.8, 12.6), (hx0 - 0.36, -4.0, 15.2), [(0, 0), (1, 0), (0.5, 1)], M_LIME)
    # Windows + Viru Kohvik crimson/gold sign + outdoor wooden cafe terrace railing (ref 05!)
    for k, wy in enumerate((-10.2, -6.4, -2.6, 1.2)):
        mb.rect_window((hx0, wy, 2.8), (-1, 0, 0), (0, 0, 1), 1.8, 2.6, M_DARK, M_WIN, M_LIME, 0.20, True, False, WIN_GRID_UVS[k % 4])
        mb.rect_window((hx0, wy, 6.8), (-1, 0, 0), (0, 0, 1), 1.55, 2.2, M_WHITE, M_WIN, M_WHITE, 0.20, True, True, WIN_GRID_UVS[(k + 1) % 4])
    mb.sign_plate((hx0 - 0.14, -4.4, 4.75), (-1, 0, 0), (0, 0, 1), 3.8, 1.35, UV_VIRU_SHOP, M_ATLAS, M_DARK, 0.08)
    # Wooden cafe terrace enclosure along Viru St right foreground
    mb.box(11.6, 17.8, -11.5, -1.0, 0.0, 0.18, M_TIMBER, M_TIMBER, 2.5)
    mb.beam((11.6, -11.5, 1.05), (11.6, -1.0, 1.05), 0.10, 0.12, M_TIMBER)
    mb.beam((11.6, -11.5, 1.05), (17.8, -11.5, 1.05), 0.10, 0.12, M_TIMBER)
    mb.beam((11.6, -1.0, 1.05), (17.8, -1.0, 1.05), 0.10, 0.12, M_TIMBER)

    # 2. Historic Old Town Terraced Buildings lining Viru Street inside the gate (y=+12..+42)
    townhouses = [
        # (x0, x1, y0, y1, h, wall_mat, roof_mat, face_dir)
        (6.4, 18.5, 11.5, 25.0, 14.8, M_CREAM, M_CLAY, -1),
        (6.4, 19.0, 25.2, 39.0, 13.6, M_OCHRE, M_CLAY, -1),
        (-19.5, -6.4, 11.5, 24.8, 13.4, M_OCHRE, M_CLAY, 1),
        (-20.0, -6.4, 25.0, 39.5, 15.2, M_CREAM, M_CLAY, 1),
    ]
    for idx, (x0, x1, y0, y1, hh, mw, mr, fdir) in enumerate(townhouses):
        mb.box(x0, x1, y0, y1, -1.2, hh, mw, mr, 4.0)
        mb.box(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, hh - 0.25, hh + 0.15, M_WHITE, mr, 2.5)
        mb.hipped_roof(x0, x1, y0, y1, hh + 0.10, 4.2, mr, hip_in=2.4, overhang=0.45)
        fx = x0 if fdir < 0 else x1
        nrm = (fdir, 0, 0)
        for fl, wz in enumerate((2.9, 6.6, 10.2, 13.2)):
            if wz + 1.1 > hh:
                break
            for k in range(3):
                wy = y0 + 2.6 + k * ((y1 - y0 - 5.2) / 2.0)
                mb.rect_window((fx, wy, wz), nrm, (0, 0, 1), 1.65, 2.15, M_WHITE if fl > 0 else M_DARK, M_WIN, M_WHITE, 0.18, True, (fl == 1), WIN_GRID_UVS[(idx + k + fl) % 4])
        # South-facing gable/street windows visible through Viru Gate
        for fl, wz in enumerate((6.6, 10.2)):
            mb.rect_window((0.5 * (x0 + x1), y0, wz), (0, -1, 0), (0, 0, 1), 1.65, 2.1, M_WHITE, M_WIN, M_WHITE, 0.18, True, False, WIN_GRID_UVS[(idx + fl) % 4])

    # 3. Iconic Tallinn Town Hall / St. Olaf's Slender Gothic Limestone Tower & Copper Spire (centered at x=0, y=+49!)
    # Framed dramatically RIGHT BETWEEN the twin Viru Gate towers matching ref 04_tallinn_viru_gate_front.jpg!
    sx, sy = 0.0, 49.0
    # Historic Gothic gabled Town Hall / Church nave body
    mb.box(sx - 12.5, sx + 12.5, sy - 6.0, sy + 7.5, -1.2, 14.2, M_CREAM, M_CLAY, 4.2)
    mb.hipped_roof(sx - 12.5, sx + 12.5, sy - 6.0, sy + 7.5, 14.1, 6.2, M_CLAY, hip_in=3.8, overhang=0.50)
    # Slender pale-limestone octagonal Gothic belfry tower (z=0..29.5 m)
    mb.lathe_smooth((sx, sy - 1.5, 0.0), [(3.5, -1.2), (3.3, 27.5), (3.75, 28.4), (3.75, 29.4)], 8, M_CREAM, 3.8, False, phase=math.pi / 8.0)
    # Tall multi-tiered dark patinated-copper Baroque/Gothic Town Hall spire (z=29.2..55.0 m!)
    spire_p = [
        (3.85, 0.0),
        (2.80, 3.2),
        (3.15, 5.2),   # Bulbous lower copper hood
        (1.95, 7.8),
        (1.85, 11.4),  # Open octagonal gallery drum
        (2.35, 13.0),  # Upper copper lantern bulb
        (1.35, 15.6),
        (0.85, 19.5),  # Tall gothic needle spire
        (0.32, 23.8),
        (0.06, 25.8),
    ]
    mb.lathe_smooth((sx, sy - 1.5, 29.2), spire_p, 20, M_COPPER, 3.5, True)
    # Golden Old Thomas weathervane spire top
    mb.cyl((sx, sy - 1.5, 54.8), (sx, sy - 1.5, 58.2), 0.09, 0.04, 8, M_GOLD, M_GOLD)

    # 4. Estonian 4/E67 Via Baltica & Viru Varav Portal Gantry + Viru Tram Stop along Viru Ring (y=-20)
    gy = -29.5
    for gx in (-12.5, 12.5):
        mb.cyl((gx, gy, -0.5), (gx, gy, 8.8), 0.20, 0.18, 10, M_GALV, M_GALV)
    mb.beam((-12.7, gy, 7.2), (12.7, gy, 7.2), 0.28, 0.28, M_GALV)
    mb.beam((-12.7, gy, 8.5), (12.7, gy, 8.5), 0.28, 0.28, M_GALV)
    mb.sign_plate((0.0, gy - 0.18, 7.85), (0, -1, 0), (0, 0, 1), 11.8, 3.1, UV_EE_GANTRY, M_ATLAS, M_GALV, 0.12)
    mb.sign_plate((0.0, gy + 0.18, 7.85), (0, 1, 0), (0, 0, 1), 11.8, 3.1, UV_EE_GANTRY, M_ATLAS, M_GALV, 0.12)

    # Tallinn Viru Tram & Bus stop sign + Old Town iron lamps
    mb.cyl((-14.5, -16.2, 0.0), (-14.5, -16.2, 3.4), 0.07, 0.07, 8, M_DARK, M_DARK)
    mb.sign_plate((-14.5, -16.3, 2.45), (0, -1, 0), (0, 0, 1), 1.55, 1.55, UV_VIRU_TRAM, M_ATLAS, M_DARK, 0.08)
    for lx in (-22.0, -4.5, 4.5, 22.0):
        mb.lamp_post(lx, -16.0, 0.0, 7.2, (0, -1, 0), M_DARK, M_GLOW, dual=False)
    for ly in (14.0, 28.0):
        mb.lamp_post(-5.8, ly, 0.0, 5.4, (1, 0, 0), M_DARK, M_GLOW, dual=False)
        mb.lamp_post(5.8, ly, 0.0, 5.4, (-1, 0, 0), M_DARK, M_GLOW, dual=False)


def main():
    clear_scene()
    mats = make_materials()
    mb = MeshBuilder()
    build_viru_ground_and_ring(mb)
    build_viru_gate_towers_and_wall(mb)
    build_hanseatic_streetfront_and_spire(mb)
    export_landmark_glb(mb, mats, "EE_Tallinn_Viru_OldTown", "ee_tallinn_viru_oldtown", jpeg_q=78)


if __name__ == "__main__":
    main()
