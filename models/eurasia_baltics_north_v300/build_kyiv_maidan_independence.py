#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1:1 photorealistic PolyHaven PBR landmark:
  ua_kyiv_maidan_independence.glb
  Kyiv Maidan Nezalezhnosti:
    - 61 m fluted white marble Independence Monument column topped with gilded Berehynia statue
      over a Baroque-Classical white marble triumphal arch podium with gilded capitals & Tryzub crests
    - Tiered granite amphitheater plaza & curved semi-circular white marble Conservatory colonnade
    - Lyadski Gates classical stone/glass arch with gilded Archangel Michael & Globus glass dome
    - Monumental classical Khreshchatyk 6-storey sandstone facade (real window_atlas_de.jpg)
      & Ukrainian M06/E40 Maidan/Khreshchatyk signage + Kyiv Metro entrance.

Grounded to Wikimedia Commons references:
  07_kyiv_maidan_monument.jpg, 08_kyiv_maidan_square.jpg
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

UV_UA_GANTRY = (0.004, 0.996, 0.684, 0.996)
UV_TRYZUB = (0.006, 0.494, 0.346, 0.674)
UV_UA_FLAG = (0.504, 0.996, 0.344, 0.676)
UV_KYIV_METRO = (0.004, 0.496, 0.004, 0.336)
UV_KYIV_STREET = (0.504, 0.996, 0.004, 0.336)


def make_materials():
    return [
        make_pbr_tex_mat("Kyiv_Marble", "ph_kyiv_marble_diff.jpg", "ph_stucco_nor.jpg", rough=0.38, nor_strength=0.30),           # 0
        make_pbr_tex_mat("Kyiv_Khresh", "ph_kyiv_khreshchatyk_diff.jpg", "ph_stucco_nor.jpg", rough=0.78, nor_strength=0.45),     # 1
        make_pbr_tex_mat("Kyiv_Plinth", "ph_kyiv_plinth_diff.jpg", "ph_kyiv_plinth_nor.jpg", rough=0.84, nor_strength=0.90),      # 2
        make_pbr_tex_mat("Kyiv_Granite", "ph_granite_diff.jpg", "ph_granite_nor.jpg", rough=0.66, nor_strength=0.80),             # 3
        make_pbr_tex_mat("Kyiv_Asphalt", "ph_asphalt_diff.jpg", "ph_asphalt_nor.jpg", rough=0.84, nor_strength=0.95),             # 4
        make_pbr_tex_mat("Kyiv_SlateRoof", "ph_slate_roof_diff.jpg", "ph_slate_roof_nor.jpg", rough=0.64, nor_strength=0.80),     # 5
        make_pbr_tex_mat("Kyiv_WinDark", "ph_window_dark.jpg", None, rough=0.12, metal=0.18),                                     # 6
        make_pbr_tex_mat("Kyiv_Atlas", "atlas_kyiv_maidan.jpg", None, rough=0.40, metal=0.08),                                    # 7
        make_solid_mat("Kyiv_Gold", (0.90, 0.72, 0.20, 1.0), rough=0.22, metal=0.92),                                             # 8
        make_solid_mat("Kyiv_TrimStone", (0.88, 0.85, 0.79, 1.0), rough=0.68, metal=0.0),                                         # 9
        make_solid_mat("Kyiv_GlassDome", (0.14, 0.28, 0.38, 1.0), rough=0.08, metal=0.22),                                        # 10
        make_solid_mat("Kyiv_DarkIron", (0.14, 0.16, 0.19, 1.0), rough=0.42, metal=0.78),                                         # 11
        make_solid_mat("Kyiv_GalvSteel", (0.68, 0.71, 0.74, 1.0), rough=0.36, metal=0.84),                                        # 12
        make_solid_mat("Kyiv_White", (0.94, 0.95, 0.96, 1.0), rough=0.68, metal=0.0),                                             # 13
        make_solid_mat("Kyiv_Water", (0.08, 0.28, 0.42, 1.0), rough=0.06, metal=0.14),                                            # 14
        make_solid_mat("Kyiv_LampGlow", (0.98, 0.94, 0.82, 1.0), rough=0.20, emit_rgba=(1.0, 0.94, 0.82, 1.0), emit_strength=1.8),  # 15
    ]


M_MARBLE, M_KHRESH, M_PLINTH, M_GRANITE, M_ASPHALT, M_SLATE, M_WIN, M_ATLAS = range(8)
M_GOLD, M_TRIM, M_GLASSDOME, M_DARK, M_GALV, M_WHITE, M_WATER, M_GLOW = range(8, 16)


def build_maidan_plaza_and_khreshchatyk(mb):
    """6-lane Khreshchatyk boulevard + multi-tier granite Maidan Nezalezhnosti plaza & fountains."""
    # Full Khreshchatyk St asphalt boulevard (y=-26..-4) + flanking granite promenades
    mb.box(-62.0, 62.0, -26.0, -4.0, -1.5, 0.0, M_GRANITE, M_ASPHALT, 8.0)
    mb.box(-62.0, 62.0, -56.0, -26.0, -1.5, 0.18, M_GRANITE, M_GRANITE, 4.5)
    # Main Maidan granite square (y=-4..+54) stepping upward toward the Monument & Conservatory
    mb.box(-62.0, 62.0, -4.0, 54.0, -1.5, 0.22, M_GRANITE, M_GRANITE, 4.5)
    # Elevated amphitheater granite terrace steps under the Independence Monument
    for step_i, (hw, y0, y1, ztop) in enumerate((
        (26.0, 8.0, 48.0, 0.85),
        (22.0, 11.5, 48.0, 1.50),
        (18.0, 14.5, 48.0, 2.15),
    )):
        mb.box(-hw, hw, y0, y1, 0.15, ztop, M_GRANITE, M_GRANITE, 4.0)

    # Circular granite Maidan fountains flanking the square (visible in ref 08!)
    for fx in (-24.0, 24.0):
        fy = 4.5
        mb.lathe_smooth((fx, fy, 0.20), [(5.8, 0.0), (5.8, 0.65), (5.2, 0.65), (5.2, 0.25)], 24, M_GRANITE, 3.0, True)
        mb.cyl((fx, fy, 0.22), (fx, fy, 0.45), 5.2, 5.2, 24, M_WATER, M_WATER)

    # Crisp white Khreshchatyk 6-lane road markings & wide pedestrian zebra crossings
    for y_c in (-15.15, -14.85):
        mb.box(-58.0, 58.0, y_c - 0.08, y_c + 0.08, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    for dy in (-22.0, -18.5, -11.5, -8.0):
        for dx in range(-56, 56, 7):
            mb.box(dx, dx + 3.4, dy - 0.07, dy + 0.07, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    for zx in (-16, 16):
        for zy in range(-24, -5, 2):
            mb.box(zx - 1.8, zx + 1.8, zy - 0.45, zy + 0.45, 0.01, 0.035, M_WHITE, M_WHITE, 1.0)


def build_independence_monument_61m(mb):
    """
    Iconic 61 m Kyiv Independence Monument (Monument Nezalezhnosti, 2001):
    - White marble Baroque-Classical triumphal temple podium (z=2.1..15.6 m) with paired Corinthian
      columns, gilded capitals, arched portals, Tryzub medallions & golden acanthus wreath base
    - Smooth 32-seg fluted white marble Corinthian column (z=15.6..51.8 m) with golden capital
    - Gilded bronze Berehynia statue on orb holding raised viburnum branch (z=51.8..61.0 m!)
    (1:1 grounded to refs 07_kyiv_maidan_monument.jpg & 08_kyiv_maidan_square.jpg!)
    """
    mx, my = 0.0, 22.0
    z0 = 2.15
    # Broad stepped marble temple plinth (z = 2.15..4.1 m)
    mb.box(mx - 8.2, mx + 8.2, my - 8.2, my + 8.2, z0 - 0.5, z0 + 1.1, M_GRANITE, M_GRANITE, 3.5)
    mb.box(mx - 6.8, mx + 6.8, my - 6.8, my + 6.8, z0 + 1.0, z0 + 2.0, M_MARBLE, M_MARBLE, 3.5)

    # Cruciform Triumphal Arch Temple Podium (4 vaulted corner piers leaving open arched crossways!)
    p_z0, p_z1 = z0 + 2.0, z0 + 10.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            px0 = mx + sx * 3.85 - 1.75
            px1 = mx + sx * 3.85 + 1.75
            py0 = my + sy * 3.85 - 1.75
            py1 = my + sy * 3.85 + 1.75
            mb.box(px0, px1, py0, py1, p_z0, p_z1, M_MARBLE, M_MARBLE, 3.5)
            # Paired fluted Corinthian marble columns with gilded golden capitals on the outer corners (ref 08!)
            for cx_o, cy_o in ((sx * 5.9, sy * 2.7), (sx * 2.7, sy * 5.9)):
                cxp, cyp = mx + cx_o, my + cy_o
                mb.cyl((cxp, cyp, p_z0), (cxp, cyp, p_z0 + 0.55), 0.52, 0.46, 14, M_MARBLE, M_MARBLE)
                mb.cyl((cxp, cyp, p_z0 + 0.55), (cxp, cyp, p_z1 - 0.95), 0.42, 0.38, 14, M_MARBLE, M_MARBLE)
                # Gilded golden Corinthian capital!
                mb.lathe_smooth((cxp, cyp, p_z1 - 0.95), [(0.38, 0.0), (0.56, 0.55), (0.64, 0.95)], 14, M_GOLD, 1.5, True)

    # Heavy entablature, arched cornice & sculpted Ukrainian Baroque scrolled attic (z = 12.75..17.6 m)
    mb.box(mx - 6.6, mx + 6.6, my - 6.6, my + 6.6, p_z1, p_z1 + 1.4, M_MARBLE, M_MARBLE, 3.5)
    mb.box(mx - 5.2, mx + 5.2, my - 5.2, my + 5.2, p_z1 + 1.35, p_z1 + 4.4, M_MARBLE, M_MARBLE, 3.2)
    # 4 Baroque arched pediments with gilded Ukrainian Tryzub crests facing all 4 directions (ref 08!)
    for nrm, pos in (
        ((0, -1, 0), (mx, my - 5.25, p_z1 + 2.8)),
        ((0, 1, 0), (mx, my + 5.25, p_z1 + 2.8)),
        ((-1, 0, 0), (mx - 5.25, my, p_z1 + 2.8)),
        ((1, 0, 0), (mx + 5.25, my, p_z1 + 2.8)),
    ):
        mb.sign_plate(pos, nrm, (0, 0, 1), 3.4, 2.7, UV_TRYZUB, M_ATLAS, M_MARBLE, 0.14)
    # 4 corner gilded urn/flame finials on the Baroque temple shoulders (visible in ref 08!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.lathe_smooth((mx + sx * 5.2, my + sy * 5.2, p_z1 + 1.4), [(0.45, 0.0), (0.28, 0.5), (0.52, 1.2), (0.18, 2.0), (0.04, 2.5)], 12, M_GOLD, 1.5, True)

    # Rich Gilded Golden Acanthus Wreath Collar at column base (exact detail of ref 08!)
    col_z0 = p_z1 + 4.35
    mb.lathe_smooth(
        (mx, my, col_z0),
        [(3.2, 0.0), (3.0, 0.65), (2.75, 1.55), (2.25, 2.35), (1.92, 2.80)],
        28, M_GOLD, uv_scale=2.5, smooth=True,
    )

    # Soaring Fluted White Marble Corinthian Column (z = 19.9..50.8 m, smooth 32-seg fluted shaft!)
    col_profile = [
        (1.92, 0.0),
        (1.85, 6.0),
        (1.76, 14.0),
        (1.66, 22.0),
        (1.56, 30.8),
    ]
    mb.lathe_smooth((mx, my, col_z0 + 2.75), col_profile, 32, M_MARBLE, uv_scale=4.5, smooth=True, flute_amp=0.055, flute_n=24)

    # Ornate Gilded Corinthian Capital & Abacus atop column (z = 50.6..54.2 m)
    cap_z = col_z0 + 33.5
    mb.lathe_smooth(
        (mx, my, cap_z),
        [(1.56, 0.0), (1.85, 0.8), (2.25, 2.0), (2.55, 2.9), (2.72, 3.3), (2.10, 3.6)],
        28, M_GOLD, uv_scale=2.2, smooth=True,
    )

    # Iconic Gilded Bronze Berehynia Statue standing on Golden Orb holding Viburnum Branch aloft (z = 54.2..61.2 m!)
    st_z = cap_z + 3.6
    # Golden orb pedestal
    mb.lathe_smooth((mx, my, st_z), [(0.2, 0.0), (1.05, 0.65), (1.15, 1.15), (0.85, 1.75), (0.35, 2.15)], 20, M_GOLD, 1.5, True)
    # Graceful draped female Berehynia silhouette
    mb.lathe_smooth(
        (mx, my, st_z + 2.0),
        [(0.72, 0.0), (0.58, 1.6), (0.44, 2.8), (0.58, 3.7), (0.32, 4.15), (0.36, 4.75), (0.14, 5.05)],
        16, M_GOLD, 1.5, True,
    )
    # Raised twin golden arms holding the sweeping golden viburnum branch arch aloft (iconic silhouette of ref 07!)
    mb.beam((mx - 0.35, my, st_z + 5.5), (mx - 1.95, my, st_z + 7.1), 0.24, 0.24, M_GOLD)
    mb.beam((mx + 0.35, my, st_z + 5.5), (mx + 1.95, my, st_z + 7.1), 0.24, 0.24, M_GOLD)
    # Sweeping gilded viburnum laurel branch held high above head
    for k in range(8):
        a0 = math.radians(150 - k * 15)
        a1 = math.radians(150 - (k + 1) * 15)
        p0 = (mx + 2.8 * math.cos(a0), my, st_z + 6.3 + 1.9 * math.sin(a0))
        p1 = (mx + 2.8 * math.cos(a1), my, st_z + 6.3 + 1.9 * math.sin(a1))
        mb.beam(p0, p1, 0.22, 0.22, M_GOLD)


def build_conservatory_colonnade_and_lyadski(mb):
    """
    Curved semi-circular white marble Conservatory colonnade sweeping behind the Monument,
    glass-domed Globus skylight pavilion, and classical Lyadski Gates arch across Maidan.
    """
    # 1. Curved Semi-Circular White Neoclassical Colonnade embracing Maidan behind the column (center 0, 22, r=24 m)
    cx, cy, rad = 0.0, 22.0, 23.5
    n_cols = 13
    col_pts = []
    for i in range(n_cols):
        ang = math.radians(15.0 + 150.0 * i / (n_cols - 1))
        px, py = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        col_pts.append((px, py))
        mb.cyl((px, py, 2.10), (px, py, 10.6), 0.44, 0.40, 14, M_MARBLE, M_MARBLE)
        mb.box(px - 0.58, px + 0.58, py - 0.58, py + 0.58, 2.0, 2.65, M_MARBLE, M_MARBLE, 2.0)
        mb.box(px - 0.56, px + 0.56, py - 0.56, py + 0.56, 10.4, 10.85, M_MARBLE, M_MARBLE, 2.0)
    # Curved stone entablature & balustrade connecting all colonnade pillars
    for i in range(n_cols - 1):
        a0, a1 = col_pts[i], col_pts[i + 1]
        mb.beam((a0[0], a0[1], 11.5), (a1[0], a1[1], 11.5), 1.45, 1.45, M_MARBLE, 3.5)
        mb.beam((a0[0], a0[1], 12.65), (a1[0], a1[1], 12.65), 1.05, 0.85, M_TRIM, 3.0)

    # 2. Tchaikovsky National Music Academy (Conservatory) Classical Wing on West flank (x=-54..-26, y=+18..+44)
    kx0, kx1, ky0, ky1 = -54.0, -27.5, 18.0, 42.0
    mb.box(kx0, kx1, ky0, ky1, -0.5, 16.5, M_MARBLE, M_SLATE, 4.5)
    mb.box(kx0 - 0.4, kx1 + 0.4, ky0 - 0.4, ky1 + 0.4, 16.1, 16.9, M_TRIM, M_SLATE, 3.0)
    mb.hipped_roof(kx0, kx1, ky0, ky1, 16.85, 3.8, M_SLATE, hip_in=4.0, overhang=0.55)
    # Giant Corinthian facade portico facing Maidan (-Y)
    for px in (-50.0, -45.0, -40.0, -35.0, -30.5):
        mb.cyl((px, ky0 - 1.2, 0.2), (px, ky0 - 1.2, 15.8), 0.50, 0.44, 14, M_MARBLE, M_MARBLE)
    mb.box(kx0 + 1.5, kx1 - 1.0, ky0 - 2.2, ky0 + 0.2, 15.6, 16.8, M_MARBLE, M_MARBLE, 3.5)
    for fl, wz in enumerate((3.5, 8.0, 12.5)):
        for k, wx in enumerate((-48.0, -43.0, -38.0, -33.0)):
            mb.rect_window((wx, ky0, wz), (0, -1, 0), (0, 0, 1), 2.1, 2.9, M_DARK, M_WIN, M_TRIM, 0.22, True, (fl == 1), WIN_GRID_UVS[(k + fl) % 4])

    # 3. Translucent Glass-Domed Globus Skylight Pavilion (x=+28, y=+16, visible in ref 07 & 08!)
    gx, gy = 30.0, 15.5
    mb.lathe_smooth((gx, gy, 0.20), [(6.8, 0.0), (6.5, 2.2), (5.2, 4.2), (3.0, 5.6), (0.3, 6.2)], 24, M_GLASSDOME, 3.5, True)
    for i in range(12):
        a = 2.0 * math.pi * i / 12.0
        mb.beam((gx + 6.8 * math.cos(a), gy + 6.8 * math.sin(a), 0.25), (gx, gy, 6.25), 0.14, 0.14, M_DARK)

    # 4. Lyadski Gates (Liadski Vorota) Classical Stone & Glass Triumphal Arch + Gilded Archangel Michael (x=+36, y=-29)
    lx, ly = 36.0, -29.5
    mb.box(lx - 5.2, lx - 2.2, ly - 2.6, ly + 2.6, 0.1, 8.8, M_TRIM, M_TRIM, 3.2)
    mb.box(lx + 2.2, lx + 5.2, ly - 2.6, ly + 2.6, 0.1, 8.8, M_TRIM, M_TRIM, 3.2)
    mb.box(lx - 5.8, lx + 5.8, ly - 3.0, ly + 3.0, 8.6, 11.4, M_TRIM, M_GLASSDOME, 3.2)
    mb.box(lx - 3.6, lx + 3.6, ly - 2.0, ly + 2.0, 11.3, 13.0, M_MARBLE, M_MARBLE, 2.8)
    # Gilded Archangel Michael statue atop Lyadski Gates (ref 08 right!)
    mb.lathe_smooth((lx, ly, 13.0), [(0.7, 0.0), (0.55, 1.5), (0.45, 2.6), (0.55, 3.4), (0.25, 4.0)], 12, M_GOLD, 1.5, True)
    mb.beam((lx - 0.3, ly, 15.8), (lx - 1.8, ly - 0.5, 17.5), 0.35, 0.18, M_GOLD)  # Wing L
    mb.beam((lx + 0.3, ly, 15.8), (lx + 1.8, ly - 0.5, 17.5), 0.35, 0.18, M_GOLD)  # Wing R


def build_khreshchatyk_classical_facade(mb):
    """
    Monumental 6-storey warm sandy-ochre classical Khreshchatyk facade across the boulevard
    with grand 3-arch double-height corner portico & real window_atlas_de.jpg windows (exact ref 08!).
    """
    fx0, fx1, fy0, fy1 = -54.0, 26.0, -51.0, -31.5
    # Darker rusticated ground-floor sandstone arcade plinth (z=0..6.2 m)
    mb.box(fx0 - 0.15, fx1 + 0.15, fy0 - 0.15, fy1 + 0.15, -1.2, 6.2, M_PLINTH, M_TRIM, 4.0)
    # 5 upper classical warm sandstone stories (z=6.2..24.2 m)
    mb.box(fx0, fx1, fy0, fy1, 6.1, 24.2, M_KHRESH, M_SLATE, 4.6)
    mb.box(fx0 - 0.55, fx1 + 0.55, fy0 - 0.55, fy1 + 0.55, 23.8, 24.8, M_TRIM, M_SLATE, 3.2)
    mb.hipped_roof(fx0, fx1, fy0, fy1, 24.75, 4.8, M_SLATE, hip_in=5.0, overhang=0.55)

    # Grand 3-Arch Double-Height Corner Portico Colonnade facing Maidan (x=+11..+26, exact match to ref 08!)
    mb.box(10.5, 26.4, fy1 - 0.2, fy1 + 2.8, 17.8, 24.8, M_KHRESH, M_TRIM, 4.0)
    for cxp in (11.6, 16.2, 20.8, 25.4):
        mb.cyl((cxp, fy1 + 2.2, 0.2), (cxp, fy1 + 2.2, 18.0), 0.62, 0.54, 14, M_TRIM, M_TRIM)
    # Rhythmic classical recessed windows across all 6 stories using window_atlas_de.jpg!
    for k in range(14):
        wx = fx0 + 3.2 + k * 4.55
        if wx > 10.0:
            break
        mb.arched_window((wx, fy1 + 0.16, 3.2), (0, 1, 0), (0, 0, 1), 2.5, 4.2, M_TRIM, M_WIN, M_GRANITE, 0.28, True, 8, WIN_GRID_UVS[k % 4])
        for fl, wz in enumerate((8.8, 12.2, 15.6, 19.0, 22.0)):
            mb.rect_window((wx, fy1, wz), (0, 1, 0), (0, 0, 1), 2.05, 2.35, M_DARK, M_WIN, M_TRIM, 0.22, True, (fl == 0), WIN_GRID_UVS[(k + fl) % 4])

    # Tall Ukrainian Blue & Yellow National Flagpole standing proudly on Maidan!
    mb.cyl((22.0, -2.5, 0.2), (22.0, -2.5, 19.5), 0.16, 0.08, 12, M_GALV, M_GOLD)
    mb.sign_plate((24.6, -2.5, 17.6), (0, -1, 0), (0, 0, 1), 5.0, 3.2, UV_UA_FLAG, M_ATLAS, M_ATLAS, 0.04)

    # Ukrainian M06 / E40 Khreshchatyk Overhead Directional Gantry spanning boulevard at x=-38!
    gx = -38.0
    for gy in (-26.2, -3.8):
        mb.cyl((gx, gy, 0.0), (gx, gy, 9.2), 0.20, 0.18, 10, M_GALV, M_GALV)
    mb.beam((gx, -26.4, 7.6), (gx, -3.6, 7.6), 0.30, 0.30, M_GALV)
    mb.beam((gx, -26.4, 8.9), (gx, -3.6, 8.9), 0.30, 0.30, M_GALV)
    mb.sign_plate((gx + 0.20, -15.0, 8.25), (1, 0, 0), (0, 0, 1), 13.0, 3.2, UV_UA_GANTRY, M_ATLAS, M_GALV, 0.12)
    mb.sign_plate((gx - 0.20, -15.0, 8.25), (-1, 0, 0), (0, 0, 1), 13.0, 3.2, UV_UA_GANTRY, M_ATLAS, M_GALV, 0.12)

    # Kyiv Metro "M" Maidan Entrance Totem & Khreshchatyk Street Plaque
    mb.box(-20.0, -17.6, -2.8, -1.8, 0.2, 3.4, M_GRANITE, M_DARK, 2.0)
    mb.sign_plate((-18.8, -2.85, 2.15), (0, -1, 0), (0, 0, 1), 2.1, 2.2, UV_KYIV_METRO, M_ATLAS, M_DARK, 0.08)
    mb.sign_plate((-2.0, fy1 + 0.22, 4.6), (0, 1, 0), (0, 0, 1), 3.2, 2.2, UV_KYIV_STREET, M_ATLAS, M_DARK, 0.08)

    # Classic Kyiv boulevard streetlights lining Khreshchatyk
    for lx in (-46.0, -24.0, -6.0, 12.0, 30.0):
        mb.lamp_post(lx, -3.4, 0.20, 8.2, (0, -1, 0), M_DARK, M_GLOW, dual=False)
        mb.lamp_post(lx, -26.6, 0.18, 8.2, (0, 1, 0), M_DARK, M_GLOW, dual=False)


def main():
    clear_scene()
    mats = make_materials()
    mb = MeshBuilder()
    build_maidan_plaza_and_khreshchatyk(mb)
    build_independence_monument_61m(mb)
    build_conservatory_colonnade_and_lyadski(mb)
    build_khreshchatyk_classical_facade(mb)
    export_landmark_glb(mb, mats, "UA_Kyiv_Maidan_Independence", "ua_kyiv_maidan_independence", jpeg_q=78)


if __name__ == "__main__":
    main()
