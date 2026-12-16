#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build & export 3 photorealistic 1:1 PolyHaven PBR iconic landmarks for DriveSim 3.0.0
Poland & Czechia corridors:
  1. pl_swiecko_a2_border_gateway.glb     (DE-PL A12/A2 Oder bridge & Swiecko border portal)
  2. pl_warsaw_pkin_centrum.glb           (Warsaw Palace of Culture and Science + Marszalkowska ZTM)
  3. cz_prague_nusle_vysehrad_gateway.glb (Prague Nusle Bridge D1 Magistrala + Nusle/Vysehrad skyline)

Also writes docs/game_assets/landmarks_eurasia/pl_cz_landmarks.json with exact
`lcc_eurasia` world coordinates matching tools/germany/projection.mjs.
Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python build_eurasia_pl_cz.py
"""

import json
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from mathutils import Vector
from pl_cz_common import (
    ArchBuilder,
    MANIFEST_PATH,
    clear_scene,
    export_landmark_glb,
    lcc_eurasia_latlon_to_world,
    make_atlas_mat,
    make_pbr_mat,
    make_solid_mat,
)

# =============================================================================
# 1. DE-PL SWIECKO A12/A2 ODER BORDER GATEWAY
# =============================================================================
SW_UV = {
    "eu_polska":     (0.006, 0.628, 0.494, 0.994),
    "pl_a2_gantry":  (0.506, 0.628, 0.994, 0.994),
    "pl_speed_info": (0.006, 0.254, 0.494, 0.620),
    "de_a12_gantry": (0.506, 0.254, 0.994, 0.620),
    "pl_stripes":    (0.006, 0.006, 0.494, 0.244),
    "pl_granica":    (0.506, 0.006, 0.994, 0.244),
}


def build_swiecko_a2_border_gateway():
    clear_scene()
    ab = ArchBuilder()

    mats = [
        make_pbr_mat("SW_Asphalt",    "ph_asphalt",    0.78, 0.00, 0.75),  # 0
        make_pbr_mat("SW_ConcWall",   "ph_conc_wall",  0.86, 0.00, 0.85),  # 1
        make_pbr_mat("SW_ConcFloor",  "ph_conc_floor", 0.84, 0.00, 0.70),  # 2
        make_pbr_mat("SW_Metal",      "ph_metal",      0.38, 0.82, 0.65),  # 3
        make_pbr_mat("SW_BrickPave",  "ph_brick_pave", 0.85, 0.00, 0.80),  # 4
        make_atlas_mat("SW_Atlas",    "atlas_swiecko.jpg", 0.42, 0.06),    # 5
        make_solid_mat("SW_PaintW",   (0.92, 0.93, 0.92, 1.0), 0.55, 0.0), # 6
        make_solid_mat("SW_SteelDk",  (0.16, 0.19, 0.22, 1.0), 0.42, 0.75),# 7
        make_solid_mat("SW_RedBrand", (0.52, 0.11, 0.10, 1.0), 0.52, 0.12),# 8
        make_solid_mat("SW_Glass",    (0.12, 0.20, 0.28, 1.0), 0.10, 0.15),# 9
        make_solid_mat("SW_OderWater",(0.07, 0.17, 0.22, 1.0), 0.14, 0.08),# 10
        make_solid_mat("SW_PlRed",    (0.80, 0.10, 0.12, 1.0), 0.45, 0.02),# 11
        make_solid_mat("SW_LampGlow", (1.00, 0.93, 0.78, 1.0), 0.20, 0.0, (1.0, 0.92, 0.74, 1.0), 2.0), # 12
        make_pbr_mat("SW_Plaster",    "ph_cz_cream",   0.84, 0.00, 0.75, shared_nr_stem="ph_conc_wall"), # 13
        make_solid_mat("SW_BankGrass",(0.22, 0.25, 0.13, 1.0), 0.93, 0.00),# 14
        make_solid_mat("SW_WarnYel",  (0.93, 0.74, 0.08, 1.0), 0.45, 0.05),# 15
    ]
    M_ASP, M_CW, M_CF, M_MET, M_BRK, M_ATL, M_PW, M_DK, M_REDB, M_GLS, M_WAT, M_PLR, M_LMP, M_PLS, M_GRS, M_YEL = range(16)

    # --- A. Oder River Channel, Concrete Bank Abutments & Sloped Grassy Riverbanks (x = -112 .. +18) ---
    ab.add_box(-96.0, 14.0, -52.0, 52.0, -9.2, -8.4, M_WAT, M_WAT, uv_scale=12.0)
    # West (DE) & East (PL) bridge abutments tucked cleanly beneath carriageways
    ab.add_box(-112.0, -92.0, -15.2, 15.2, -10.5, -0.35, M_CW, M_CF, uv_scale=5.0)
    ab.add_box(2.0, 18.0, -15.2, 15.2, -10.5, -0.35, M_CW, M_CF, uv_scale=5.0)
    # West (DE Brandenburg) elevated grassy riverbank & slope down into Oder River
    ab.add_box(-112.0, -92.0, -52.0, -15.0, -8.6, -0.35, M_GRS, M_GRS, uv_scale=8.0)
    ab.add_box(-112.0, -92.0, 15.0, 52.0, -8.6, -0.35, M_GRS, M_GRS, uv_scale=8.0)
    # Smooth West riverbank slope (-92 -> -80, z=-0.35 -> -8.45) on both sides of bridge
    ab.add_quad((-92.0, -52.0, -0.35), (-80.0, -52.0, -8.45), (-80.0, -15.0, -8.45), (-92.0, -15.0, -0.35), [(0, 0), (4, 0), (4, 8), (0, 8)], M_GRS)
    ab.add_quad((-92.0, 15.0, -0.35), (-80.0, 15.0, -8.45), (-80.0, 52.0, -8.45), (-92.0, 52.0, -0.35), [(0, 0), (4, 0), (4, 8), (0, 8)], M_GRS)
    ab.add_quad((-92.0, -15.0, -2.60), (-84.0, -15.0, -8.45), (-84.0, 15.0, -8.45), (-92.0, 15.0, -2.60), [(0, 0), (3, 0), (3, 6), (0, 6)], M_CW)
    # East (PL Lubusz) elevated grassy riverbank & slope down into Oder River (x=18 -> x=4)
    ab.add_box(18.0, 44.0, -52.0, -15.0, -8.6, -0.35, M_GRS, M_GRS, uv_scale=8.0)
    ab.add_box(18.0, 44.0, 15.0, 52.0, -8.6, -0.35, M_GRS, M_GRS, uv_scale=8.0)
    ab.add_quad((4.0, -52.0, -8.45), (18.0, -52.0, -0.35), (18.0, -15.0, -0.35), (4.0, -15.0, -8.45), [(0, 0), (4, 0), (4, 8), (0, 8)], M_GRS)
    ab.add_quad((4.0, 15.0, -8.45), (18.0, 15.0, -0.35), (18.0, 52.0, -0.35), (4.0, 52.0, -8.45), [(0, 0), (4, 0), (4, 8), (0, 8)], M_GRS)
    ab.add_quad((-4.0, -15.0, -8.45), (2.0, -15.0, -2.60), (2.0, 15.0, -2.60), (-4.0, 15.0, -8.45), [(0, 0), (3, 0), (3, 6), (0, 6)], M_CW)

    # --- B. A12/A2 Twin Box-Girder Oder Border Bridge (x = -112 .. +18) ---
    for y_c in (-6.6, 6.6):
        # Roadway slab
        ab.add_box(-112.0, 18.0, y_c - 5.6, y_c + 5.6, -0.45, 0.0, M_CW, M_ASP, M_CW, uv_scale=6.0)
        # Trapezoidal steel-concrete box girder underneath
        ab.add_box(-108.0, 14.0, y_c - 3.6, y_c + 3.6, -2.85, -0.45, M_DK, M_CW, M_DK, uv_scale=5.0)
        # Outer cantilevered concrete kerb + bridge edge coping
        side_y = y_c - 5.95 if y_c < 0 else y_c + 5.95
        ab.add_box(-112.0, 18.0, min(y_c - 5.6, side_y), max(y_c + 5.6, side_y) if y_c > 0 else y_c - 5.6, -0.35, 0.25, M_CW, M_CF, uv_scale=4.0)
        # White motorway edge & dashed center lane markings
        ab.add_box(-110.0, 108.0, y_c - 4.7, y_c - 4.45, 0.01, 0.03, M_PW, M_PW)
        ab.add_box(-110.0, 108.0, y_c + 4.45, y_c + 4.7, 0.01, 0.03, M_PW, M_PW)
        for dx in range(-106, 104, 10):
            ab.add_box(dx, dx + 4.5, y_c - 0.12, y_c + 0.12, 0.01, 0.03, M_PW, M_PW)

    # 4 pairs of tapered Oder River concrete piers with pointed cutwaters
    for px in (-80.0, -52.0, -24.0, 1.0):
        for y_c in (-6.6, 6.6):
            ab.add_box(px - 1.35, px + 1.35, y_c - 2.6, y_c + 2.6, -10.8, -2.75, M_CW, M_CW, uv_scale=4.0)
            # Pier cap beam
            ab.add_box(px - 1.65, px + 1.65, y_c - 3.9, y_c + 3.9, -3.35, -2.65, M_CW, M_CW, uv_scale=3.5)
            # Upstream/downstream cutwater nose
            for yn in (y_c - 3.35, y_c + 3.35):
                ab.add_cyl((px, yn, -10.8), (px, yn, -5.8), 1.15, 0.95, 8, M_CW, cap_top=True)

    # --- C. East Approach & Swiecko Former Border Plaza Apron (x = +18 .. +112) ---
    ab.add_box(18.0, 112.0, -22.0, 22.0, -0.55, 0.0, M_CW, M_ASP, uv_scale=8.0)
    # Concrete shoulder apron strips matching 02_swiecko_2019_a.jpg
    ab.add_box(42.0, 110.0, -22.0, -14.5, -0.02, 0.03, M_CF, M_CF, uv_scale=5.0)
    ab.add_box(42.0, 110.0, 14.5, 22.0, -0.02, 0.03, M_CF, M_CF, uv_scale=5.0)

    # Galvanized W-beam crash guardrails along bridge & plaza flanks
    for ry in (-12.3, -1.0, 1.0, 12.3):
        x_end = 44.0 if abs(ry) < 2.0 else 108.0
        ab.add_box(-110.0, x_end, ry - 0.14, ry + 0.14, 0.52, 0.86, M_MET, M_MET, uv_scale=2.5)
        for gx in range(-108, int(x_end), 4):
            ab.add_box(gx - 0.06, gx + 0.06, ry - 0.08, ry + 0.08, 0.0, 0.88, M_DK, M_DK)

    # Tall motorway light poles along the median & plaza (clear of gantry & pavilion signage!)
    for lx in (-90.0, -56.0, -24.0, 104.0):
        ab.add_cyl((lx, 0.0, 0.0), (lx, 0.0, 10.6), 0.16, 0.10, 8, M_MET)
        for sy in (-1.0, 1.0):
            ab.add_beam((lx, 0.0, 10.2), (lx, sy * 2.8, 10.8), 0.12, 0.12, M_MET)
            ab.add_box(lx - 0.25, lx + 0.25, sy * 2.3, sy * 3.1, 10.62, 10.76, M_LMP, M_DK)

    # --- D. Iconic DE-PL Border Line Bollards & Red-White Border Posts (x = +12 .. +34) ---
    for bx in (12.0, 16.0, 20.0, 24.0, 28.0, 32.0):
        for by in (-12.9, 12.9):
            # Red-white striped Polish U-1a guide bollards
            ab.add_box(bx - 0.08, bx + 0.08, by - 0.08, by + 0.08, 0.0, 0.55, M_PW, M_PW)
            ab.add_box(bx - 0.09, bx + 0.09, by - 0.09, by + 0.09, 0.55, 0.90, M_PLR, M_PLR)
            ab.add_box(bx - 0.08, bx + 0.08, by - 0.08, by + 0.08, 0.90, 1.12, M_PW, M_PW)
    # Twin monumental Polish border posts (Slupek graniczny) at x = +14.5
    for by in (-13.6, 13.6):
        ab.add_box(14.0, 15.0, by - 0.55, by + 0.55, 0.0, 0.45, M_CW, M_CF)
        for k in range(5):
            z0 = 0.45 + k * 0.46
            ab.add_cyl((14.5, by, z0), (14.5, by, z0 + 0.46), 0.22, 0.22, 10, M_PLR if k % 2 == 0 else M_PW, cap_top=(k == 4))

    # --- E. Monumental A2 / EU POLSKA Overhead Motorway Gantry Portal (x = +23.0) ---
    gx = 23.0
    for gy in (-13.8, 13.8):
        # Concrete pier base + twin vertical galvanized steel gantry legs
        ab.add_box(gx - 0.9, gx + 0.9, gy - 0.8, gy + 0.8, 0.0, 1.2, M_CW, M_CF)
        ab.add_cyl((gx - 0.42, gy, 1.2), (gx - 0.42, gy, 9.6), 0.24, 0.22, 10, M_MET)
        ab.add_cyl((gx + 0.42, gy, 1.2), (gx + 0.42, gy, 9.6), 0.24, 0.22, 10, M_MET)
        for hz in (2.5, 4.5, 6.5, 8.5):
            ab.add_beam((gx - 0.42, gy, hz), (gx + 0.42, gy, hz), 0.14, 0.14, M_MET)
    # Overhead horizontal space-frame truss (clear height 6.6 m for HGVs!)
    for ty_z in (6.8, 8.6):
        for tx_o in (-0.42, 0.42):
            ab.add_beam((gx + tx_o, -13.8, ty_z), (gx + tx_o, 13.8, ty_z), 0.20, 0.20, M_MET)
    for ty in range(-12, 14, 2):
        ab.add_beam((gx - 0.42, ty, 6.8), (gx - 0.42, ty, 8.6), 0.12, 0.12, M_MET)
        ab.add_beam((gx + 0.42, ty, 6.8), (gx + 0.42, ty, 8.6), 0.12, 0.12, M_MET)
        ab.add_beam((gx - 0.42, ty, 6.8), (gx + 0.42, ty + 1.6, 8.6), 0.10, 0.10, M_MET)

    # Eastbound signs (normal = -X, centered over right-hand eastbound carriageway y = -12..-1!)
    ab.add_sign_plate((gx - 0.55, -9.6, 8.3), (-1, 0, 0), (0, 0, 1), 5.6, 3.8, SW_UV["eu_polska"], M_ATL, M_DK, 0.12)
    ab.add_sign_plate((gx - 0.55, -3.0, 8.3), (-1, 0, 0), (0, 0, 1), 6.8, 4.1, SW_UV["pl_a2_gantry"], M_ATL, M_DK, 0.12)
    # Westbound sign (normal = +X, facing drivers heading to Frankfurt/Oder & Berlin!)
    ab.add_sign_plate((gx + 0.55, 6.6, 8.3), (1, 0, 0), (0, 0, 1), 7.2, 4.3, SW_UV["de_a12_gantry"], M_ATL, M_DK, 0.12)

    # Roadside Polish National Speed Limit Board at x = +38, y = -13.8
    ab.add_cyl((38.0, -14.8, 0.0), (38.0, -14.8, 5.2), 0.11, 0.11, 8, M_MET)
    ab.add_cyl((38.0, -12.8, 0.0), (38.0, -12.8, 5.2), 0.11, 0.11, 8, M_MET)
    ab.add_sign_plate((37.85, -13.8, 3.85), (-1, 0, 0), (0, 0, 1), 3.4, 2.7, SW_UV["pl_speed_info"], M_ATL, M_DK, 0.09)

    # --- F. Swiecko Former Border Control Twin Winged Steel Canopies & Pavilion (x = +54 .. +98) ---
    # Exact architectural match to 01_swiecko_a2_border.jpg, 02_swiecko_2019_a.jpg, 03_swiecko_2019_b.jpg!
    # Clear 9.4 m drive-through span over BOTH carriageways (columns on central & outer islands, 0 lane obstruction)
    for side in (-1, 1):
        yc = side * 10.0
        # Raised brick-paved inspection islands flanking the 9.4 m clear drive-through lanes
        for iy in (yc - 5.1, yc + 5.1):
            ab.add_box(55.0, 95.0, iy - 0.75, iy + 0.75, 0.0, 0.24, M_CW, M_BRK, uv_scale=3.0)
            # Row of cylindrical galvanized steel canopy columns
            for cx in range(58, 94, 7):
                ab.add_cyl((cx, iy, 0.24), (cx, iy, 5.95), 0.19, 0.19, 10, M_MET)
                # Concrete bumper bollards at island noses
                if cx in (58, 93):
                    ab.add_box(cx - 0.50, cx + 0.50, iy - 0.50, iy + 0.50, 0.24, 0.95, M_CW, M_CF)
        # Longitudinal steel I-beams carrying the canopy
        for iy in (yc - 5.1, yc + 5.1):
            ab.add_box(53.0, 97.0, iy - 0.22, iy + 0.22, 5.75, 6.28, M_MET, M_MET, uv_scale=3.0)
        # Signature upward-tilted V-wing cantilevered metal canopy roof (from photo 02 & 03!)
        for cx in range(54, 98, 7):
            ab.add_beam((cx, yc - 7.1, 6.58), (cx, yc, 6.15), 0.22, 0.28, M_MET)
            ab.add_beam((cx, yc, 6.15), (cx, yc + 7.1, 6.58), 0.22, 0.28, M_MET)
        # Sloped canopy deck wings (left wing & right wing rising outward)
        p_sw = (53.0, yc - 7.2, 6.70); p_se = (97.0, yc - 7.2, 6.70)
        p_mw = (53.0, yc,       6.26); p_me = (97.0, yc,       6.26)
        p_nw = (53.0, yc + 7.2, 6.70); p_ne = (97.0, yc + 7.2, 6.70)
        for dz in (0.0, -0.22):
            a_sw = (p_sw[0], p_sw[1], p_sw[2] + dz); a_se = (p_se[0], p_se[1], p_se[2] + dz)
            a_mw = (p_mw[0], p_mw[1], p_mw[2] + dz); a_me = (p_me[0], p_me[1], p_me[2] + dz)
            a_nw = (p_nw[0], p_nw[1], p_nw[2] + dz); a_ne = (p_ne[0], p_ne[1], p_ne[2] + dz)
            if dz == 0.0:
                ab.add_quad(a_sw, a_se, a_me, a_mw, [(0, 0), (11, 0), (11, 2), (0, 2)], M_MET)
                ab.add_quad(a_mw, a_me, a_ne, a_nw, [(0, 0), (11, 0), (11, 2), (0, 2)], M_MET)
            else:
                ab.add_quad(a_mw, a_me, a_se, a_sw, [(0, 0), (11, 0), (11, 2), (0, 2)], M_DK)
                ab.add_quad(a_nw, a_ne, a_me, a_mw, [(0, 0), (11, 0), (11, 2), (0, 2)], M_DK)
        # Canopy front & rear fascia trim
        ab.add_quad((53.0, yc - 6.9, 6.46), (53.0, yc, 6.04), (53.0, yc, 6.26), (53.0, yc - 6.9, 6.68), [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M_MET)
        ab.add_quad((53.0, yc, 6.04), (53.0, yc + 6.9, 6.46), (53.0, yc + 6.9, 6.68), (53.0, yc, 6.26), [(0, 0), (2, 0), (2, 0.2), (0, 0.2)], M_MET)

    # Central 2-story Border Administration Building (x = +58 .. +92, y = -4.2 .. +4.2)
    ab.add_box(58.0, 92.0, -4.4, 4.4, 0.0, 3.4, M_CW, M_CF, uv_scale=4.0)
    ab.add_box(58.2, 91.8, -4.2, 4.2, 3.4, 6.8, M_GLS, M_DK, uv_scale=4.0)
    # Mullions around upper glazed control gallery
    for mx in range(60, 92, 4):
        ab.add_box(mx - 0.14, mx + 0.14, -4.32, 4.32, 3.4, 6.8, M_DK, M_DK)
    # Signature dark crimson-brown sloped fascia roof matching 03_swiecko_2019_b.jpg
    ab.add_box(56.8, 93.2, -5.2, 5.2, 6.8, 7.75, M_REDB, M_DK, uv_scale=4.0)
    # GRANICA PANSTWA welcome banner on west gable of customs pavilion
    ab.add_sign_plate((57.85, 0.0, 5.15), (-1, 0, 0), (0, 0, 1), 6.4, 2.2, SW_UV["pl_granica"], M_ATL, M_DK, 0.10)

    # --- G. Real-World Swiecko Border Terminal Surroundings (x = +44 .. +112, y = -46 .. +46) ---
    # North & South paved border terminal aprons + grass perimeter verges
    ab.add_box(44.0, 112.0, 22.0, 46.0, -0.55, -0.02, M_CW, M_ASP, uv_scale=8.0)
    ab.add_box(44.0, 112.0, -46.0, -22.0, -0.55, -0.02, M_CW, M_ASP, uv_scale=8.0)
    ab.add_box(44.0, 112.0, 46.0, 50.0, -0.60, -0.05, M_GRS, M_GRS, uv_scale=8.0)
    ab.add_box(44.0, 112.0, -50.0, -46.0, -0.60, -0.05, M_GRS, M_GRS, uv_scale=8.0)
    # Brick-paved service sidewalks along both terminal buildings
    ab.add_box(50.0, 98.0, 22.2, 26.5, -0.02, 0.18, M_CW, M_BRK, uv_scale=3.5)
    ab.add_box(50.0, 98.0, -30.5, -28.0, -0.02, 0.18, M_CW, M_BRK, uv_scale=3.5)

    # G1. North Polish Border Guard (Straz Graniczna) & TIR Customs Inspection Hall (x=54..94, y=28..42)
    hx0, hx1, hy0, hy1 = 54.0, 94.0, 28.0, 42.0
    ab.add_box(hx0, hx1, hy0, hy1, -0.4, 0.75, M_CW, M_CF, uv_scale=4.0)
    ab.add_box(hx0 + 0.15, hx1 - 0.15, hy0 + 0.15, hy1 - 0.15, 0.75, 7.6, M_PLS, M_DK, uv_scale=4.5)
    # Crimson-red & galvanized roof fascia echoing Swiecko central pavilion
    ab.add_box(hx0 - 0.35, hx1 + 0.35, hy0 - 0.35, hy1 + 0.35, 7.45, 8.25, M_REDB, M_DK, uv_scale=4.0)
    ab.add_box(hx0 + 1.2, hx1 - 1.2, hy0 + 1.2, hy1 - 1.2, 8.25, 9.15, M_MET, M_DK, uv_scale=4.0)
    # 3 Tall recessed TIR cargo inspection roll-up bay doors on South facade (-Y)
    for bx in (61.5, 74.0, 86.5):
        ab.add_box(bx - 2.6, bx + 2.6, hy0 - 0.05, hy0 + 0.35, 0.15, 4.95, M_DK, M_DK, uv_scale=2.0)
        ab.add_box(bx - 2.8, bx + 2.8, hy0 - 0.12, hy0 + 0.25, 4.95, 5.40, M_YEL, M_YEL, uv_scale=1.5)
        ab.add_box(bx - 2.5, bx + 2.5, hy0 - 0.08, hy0 + 0.22, 5.65, 6.95, M_GLS, M_DK, uv_scale=2.0)
    # Recessed office windows on West (-X) & East (+X) gables of inspection hall
    for wz0, wz1 in ((1.6, 3.6), (4.6, 6.6)):
        for wy in (31.0, 35.0, 39.0):
            ab.add_box(hx0 - 0.06, hx0 + 0.22, wy - 1.25, wy + 1.25, wz0 - 0.12, wz1 + 0.12, M_PW, M_PW)
            ab.add_box(hx0 - 0.10, hx0 + 0.20, wy - 1.05, wy + 1.05, wz0, wz1, M_GLS, M_DK)
            ab.add_box(hx1 - 0.22, hx1 + 0.06, wy - 1.25, wy + 1.25, wz0 - 0.12, wz1 + 0.12, M_PW, M_PW)
            ab.add_box(hx1 - 0.20, hx1 + 0.10, wy - 1.05, wy + 1.05, wz0, wz1, M_GLS, M_DK)

    # G2. South Port Swiecko / Kantor / MOP Traveler Service Pavilion & TIR Parking Yard (x=54..92, y=-42..-30)
    px0, px1, py0, py1 = 56.0, 88.0, -42.0, -31.5
    ab.add_box(px0, px1, py0, py1, -0.4, 0.45, M_CW, M_CF, uv_scale=4.0)
    ab.add_box(px0 + 0.15, px1 - 0.15, py0 + 0.15, py1 - 0.15, 0.45, 4.85, M_PLS, M_DK, uv_scale=4.0)
    # Panoramic recessed glass storefront facing the A2 motorway (+Y)
    ab.add_box(px0 + 2.0, px1 - 2.0, py1 - 0.20, py1 + 0.06, 0.65, 3.85, M_GLS, M_DK, uv_scale=3.0)
    for mx in range(58, 87, 4):
        ab.add_box(mx - 0.10, mx + 0.10, py1 - 0.22, py1 + 0.12, 0.65, 3.90, M_DK, M_DK)
    # Polish crimson-red + white cantilevered service canopy & fuel/traveler forecourt (y=-31.5..-25.2)
    ab.add_box(px0 - 0.6, px1 + 0.6, py0 - 0.6, py1 + 0.6, 4.75, 5.55, M_REDB, M_DK, uv_scale=4.0)
    ab.add_box(px0 + 1.0, px1 - 1.0, -31.5, -24.8, 4.35, 5.05, M_PW, M_MET, uv_scale=3.5)
    ab.add_box(px0 + 0.8, px1 - 0.8, -25.1, -24.7, 4.30, 5.10, M_PLR, M_PLR, uv_scale=3.0)
    for cx_p in (60.0, 72.0, 84.0):
        ab.add_cyl((cx_p, -26.4, 0.0), (cx_p, -26.4, 4.40), 0.20, 0.18, 10, M_MET)
    # Painted yellow TIR parking bay markings on south service apron (x=46..108, y=-24..-22.2 & x=90..108, y=-42..-26)
    for tx_b in range(91, 108, 4):
        ab.add_box(tx_b - 0.08, tx_b + 0.08, -41.5, -26.5, 0.0, 0.025, M_YEL, M_YEL)

    # G3. Perimeter Border Security Fencing & Apron Floodlight Masts
    for fy in (-45.5, 45.5):
        for hz in (0.7, 1.5, 2.3):
            ab.add_beam((44.5, fy, hz), (111.0, fy, hz), 0.05, 0.05, M_MET)
        for fx in range(45, 112, 6):
            ab.add_cyl((fx, fy, -0.1), (fx, fy, 2.45), 0.05, 0.05, 6, M_MET)
    for lx_y in (49.0, 99.0):
        for ly_y, dir_y in ((24.0, 1.0), (-24.0, -1.0)):
            ab.add_cyl((lx_y, ly_y, 0.0), (lx_y, ly_y, 10.2), 0.14, 0.09, 8, M_MET)
            ab.add_beam((lx_y, ly_y, 9.9), (lx_y, ly_y + dir_y * 2.2, 10.3), 0.10, 0.10, M_MET)
            ab.add_box(lx_y - 0.24, lx_y + 0.24, ly_y + dir_y * 1.9, ly_y + dir_y * 2.5, 10.12, 10.26, M_LMP, M_DK)

    return export_landmark_glb(ab, mats, "PL_Swiecko_A2_Border_Gateway", "pl_swiecko_a2_border_gateway", jpeg_q=76)


# =============================================================================
# 2. WARSAW PALACE OF CULTURE AND SCIENCE (PKiN) + MARSZALKOWSKA TRAM BOULEVARD
# =============================================================================
PK_UV = {
    "pkin_frieze":   (0.004, 0.788, 0.996, 0.996),
    "pkin_clock":    (0.020, 0.300, 0.480, 0.768),
    "ztm_header":    (0.506, 0.538, 0.994, 0.782),
    "pl_d6_ped":     (0.508, 0.292, 0.744, 0.528),
    "ztm_timetable": (0.756, 0.292, 0.994, 0.528),
    "pl_blue_dir":   (0.008, 0.006, 0.992, 0.280),
}


def _add_pkin_attic_crest(ab, x0, x1, y0, y1, z_base, m_stone, m_trim):
    """Add iconic Polish Renaissance scalloped parapet attic & corner pinnacles (attyka polska)."""
    ab.add_box(x0 - 0.45, x1 + 0.45, y0 - 0.45, y1 + 0.45, z_base, z_base + 1.1, m_trim, m_stone, uv_scale=4.0)
    ab.add_box(x0, x1, y0, y1, z_base + 1.1, z_base + 2.8, m_stone, m_trim, uv_scale=4.0)
    # Corner stone obelisk pinnacles (sterczyny)
    for cx in (x0 + 0.6, x1 - 0.6):
        for cy in (y0 + 0.6, y1 - 0.6):
            ab.add_box(cx - 0.55, cx + 0.55, cy - 0.55, cy + 0.55, z_base + 2.8, z_base + 5.2, m_stone, m_trim, uv_scale=2.5)
            ab.add_cyl((cx, cy, z_base + 5.2), (cx, cy, z_base + 7.4), 0.42, 0.08, 4, m_trim)
    # Central scalloped pediment gable on each of the 4 sides
    mx = 0.5 * (x0 + x1)
    my = 0.5 * (y0 + y1)
    ab.add_box(mx - 3.6, mx + 3.6, y0 - 0.15, y0 + 0.75, z_base + 2.8, z_base + 4.8, m_stone, m_trim)
    ab.add_box(mx - 3.6, mx + 3.6, y1 - 0.75, y1 + 0.15, z_base + 2.8, z_base + 4.8, m_stone, m_trim)
    ab.add_box(x0 - 0.15, x0 + 0.75, my - 3.6, my + 3.6, z_base + 2.8, z_base + 4.8, m_stone, m_trim)
    ab.add_box(x1 - 0.75, x1 + 0.15, my - 3.6, my + 3.6, z_base + 2.8, z_base + 4.8, m_stone, m_trim)


def _add_pkin_window_ribs(ab, cx, cy, hw, hd, z0, z1, n_bays, m_stone, m_glass, m_trim):
    """Add vertical recessed window strips + limestone pilasters on all 4 facades of a PKiN tier."""
    # East & West faces (+X, -X)
    for sx in (-1, 1):
        wx = cx + sx * (hw + 0.06)
        span = 2.0 * hd - 4.4
        bay_w = span / n_bays
        for i in range(n_bays):
            yc = cy - span * 0.5 + (i + 0.5) * bay_w
            gw = bay_w * 0.54
            ab.add_box(wx - 0.12, wx + 0.12, yc - gw * 0.5, yc + gw * 0.5, z0 + 1.2, z1 - 1.2, m_glass, m_trim)
            # Vertical limestone pilaster flanking each bay
            py = yc - bay_w * 0.5
            ab.add_box(wx - 0.45, wx + 0.45, py - 0.35, py + 0.35, z0, z1, m_stone, m_trim, uv_scale=6.0)
        # Floor spandrel ledges
        for fz in range(int(z0) + 6, int(z1) - 2, 7):
            ab.add_box(wx - 0.26, wx + 0.26, cy - hd + 1.6, cy + hd - 1.6, fz - 0.45, fz + 0.45, m_trim, m_trim)
    # North & South faces (+Y, -Y)
    for sy in (-1, 1):
        wy = cy + sy * (hd + 0.06)
        span = 2.0 * hw - 4.4
        bay_w = span / n_bays
        for i in range(n_bays):
            xc = cx - span * 0.5 + (i + 0.5) * bay_w
            gw = bay_w * 0.54
            ab.add_box(xc - gw * 0.5, xc + gw * 0.5, wy - 0.12, wy + 0.12, z0 + 1.2, z1 - 1.2, m_glass, m_trim)
            px = xc - bay_w * 0.5
            ab.add_box(px - 0.35, px + 0.35, wy - 0.45, wy + 0.45, z0, z1, m_stone, m_trim, uv_scale=6.0)
        for fz in range(int(z0) + 6, int(z1) - 2, 7):
            ab.add_box(cx - hw + 1.6, cx + hw - 1.6, wy - 0.26, wy + 0.26, fz - 0.45, fz + 0.45, m_trim, m_trim)


def build_warsaw_pkin_centrum():
    clear_scene()
    ab = ArchBuilder()

    mats = [
        make_pbr_mat("PK_Stone",     "ph_pkin_stone",  0.84, 0.00, 0.90),  # 0 PKiN warm weathered limestone
        make_pbr_mat("PK_ConcFloor", "ph_conc_floor",  0.84, 0.00, 0.72),  # 1 Plac Defilad granite/concrete plaza
        make_pbr_mat("PK_Asphalt",   "ph_asphalt",     0.78, 0.00, 0.75),  # 2 Marszalkowska asphalt
        make_pbr_mat("PK_Cobble",    "ph_cobble",      0.86, 0.00, 0.85),  # 3 Tramway cobble bed
        make_pbr_mat("PK_Metal",     "ph_metal",       0.38, 0.80, 0.65),  # 4 Catenary/gantry steel
        make_atlas_mat("PK_Atlas",   "atlas_warsaw_pkin.jpg", 0.42, 0.05), # 5 PKiN + ZTM + D-6 + Blue dir atlas
        make_solid_mat("PK_Trim",    (0.76, 0.72, 0.64, 1.0), 0.76, 0.00), # 6 Carved limestone trim
        make_solid_mat("PK_Glass",   (0.11, 0.21, 0.24, 1.0), 0.12, 0.18), # 7 Deep green-tinted PKiN glass
        make_solid_mat("PK_DarkIron",(0.18, 0.21, 0.24, 1.0), 0.44, 0.72), # 8 Warsaw slate-grey iron poles/rails
        make_solid_mat("PK_ZtmRed",  (0.78, 0.10, 0.12, 1.0), 0.36, 0.10), # 9 Warsaw ZTM crimson red
        make_solid_mat("PK_ZtmYel",  (0.95, 0.76, 0.08, 1.0), 0.36, 0.08), # 10 Warsaw ZTM golden yellow
        make_solid_mat("PK_PaintW",  (0.93, 0.93, 0.92, 1.0), 0.55, 0.00), # 11 Zebra / lane paint
        make_solid_mat("PK_Gold",    (0.84, 0.68, 0.26, 1.0), 0.28, 0.86), # 12 Spire finial / trim gold
    ]
    M_STN, M_CF, M_ASP, M_COB, M_MET, M_ATL, M_TRM, M_GLS, M_IRN, M_RED, M_YEL, M_PW, M_GLD = range(13)

    # --- A. Plac Defilad Plaza & Ceremonial Podium (x = -102 .. +48, y = -94 .. +94) ---
    ab.add_box(-102.0, 48.0, -94.0, 94.0, -0.5, 0.0, M_CF, M_CF, uv_scale=8.0)

    # PKiN center at (cx=-36, cy=0), facing East (+X) toward ul. Marszalkowska!
    cx, cy = -36.0, 0.0
    # Stepped ceremonial granite plinth & grand eastern entrance stairs
    ab.add_box(cx - 56.0, cx + 56.0, cy - 64.0, cy + 64.0, 0.0, 2.6, M_TRM, M_CF, uv_scale=6.0)
    for st in range(6):
        z0 = st * 0.43
        ab.add_box(cx + 56.0 + st * 0.65, cx + 61.0 - st * 0.65, cy - 22.0, cy + 22.0, z0, z0 + 0.45, M_CF, M_CF)

    # --- B. PKiN Tier 1: Flanking North/South Wings & Grand East Portico (z = 2.6 .. 24.0 m) ---
    # Cruciform monumental base + Congress Hall west wing
    ab.add_box(cx - 48.0, cx + 46.0, cy - 46.0, cy + 46.0, 2.6, 24.0, M_STN, M_TRM, uv_scale=8.0)
    ab.add_box(cx - 24.0, cx + 26.0, cy - 62.0, cy + 62.0, 2.6, 20.5, M_STN, M_TRM, uv_scale=8.0)
    ab.add_box(cx - 60.0, cx - 44.0, cy - 28.0, cy + 28.0, 2.6, 22.0, M_STN, M_TRM, uv_scale=8.0)
    # East Grand Portico colonnade facing Marszalkowska (x = cx + 46 .. cx + 53)
    ab.add_box(cx + 45.0, cx + 53.5, cy - 24.0, cy + 24.0, 17.5, 22.2, M_STN, M_TRM, uv_scale=5.0)
    for col_y in (-21.0, -15.0, -9.0, -3.0, 3.0, 9.0, 15.0, 21.0):
        ab.add_cyl((cx + 51.8, cy + col_y, 2.6), (cx + 51.8, cy + col_y, 17.5), 0.92, 0.80, 10, M_STN)
        ab.add_box(cx + 50.5, cx + 53.1, cy + col_y - 1.25, cy + col_y + 1.25, 16.9, 17.6, M_TRM, M_TRM)
    # Dark glazed grand entrance portals behind colonnade
    ab.add_box(cx + 45.8, cx + 46.5, cy - 18.0, cy + 18.0, 2.8, 13.5, M_GLS, M_TRM)
    # Iconic "PALAC KULTURY I NAUKI" red/blue frieze above the east portico (matching photo 04!)
    ab.add_sign_plate((cx + 53.65, cy, 19.8), (1, 0, 0), (0, 0, 1), 34.0, 4.4, PK_UV["pkin_frieze"], M_ATL, M_TRM, 0.16)
    _add_pkin_attic_crest(ab, cx - 24.0, cx + 26.0, cy - 62.0, cy + 62.0, 20.5, M_STN, M_TRM)

    # --- C. PKiN Tier 2: Four Corner Setback Pavilions (z = 24.0 .. 46.0 m) ---
    for sx in (-1, 1):
        for sy in (-1, 1):
            px0 = cx + sx * 30.0 - 11.5
            px1 = cx + sx * 30.0 + 11.5
            py0 = cy + sy * 30.0 - 11.5
            py1 = cy + sy * 30.0 + 11.5
            ab.add_box(px0, px1, py0, py1, 24.0, 46.0, M_STN, M_TRM, uv_scale=7.0)
            _add_pkin_window_ribs(ab, cx + sx * 30.0, cy + sy * 30.0, 11.5, 11.5, 25.0, 44.0, 3, M_STN, M_GLS, M_TRM)
            _add_pkin_attic_crest(ab, px0, px1, py0, py1, 46.0, M_STN, M_TRM)

    # --- D. PKiN Tier 3: Main Central Skyscraper Shaft (z = 24.0 .. 138.0 m) ---
    ab.add_box(cx - 23.0, cx + 23.0, cy - 23.0, cy + 23.0, 24.0, 138.0, M_STN, M_TRM, uv_scale=9.0)
    # Corner projecting setback turrets attached to main shaft (z = 46 .. 118 m)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx0 = cx + sx * 21.5 - 5.2
            tx1 = cx + sx * 21.5 + 5.2
            ty0 = cy + sy * 21.5 - 5.2
            ty1 = cy + sy * 21.5 + 5.2
            ab.add_box(tx0, tx1, ty0, ty1, 44.0, 114.0, M_STN, M_TRM, uv_scale=7.0)
            _add_pkin_attic_crest(ab, tx0, tx1, ty0, ty1, 114.0, M_STN, M_TRM)
    # Deeply recessed vertical window bays across the 114 m tall main shaft
    _add_pkin_window_ribs(ab, cx, cy, 23.0, 23.0, 46.0, 134.0, 7, M_STN, M_GLS, M_TRM)
    _add_pkin_attic_crest(ab, cx - 23.0, cx + 23.0, cy - 23.0, cy + 23.0, 138.0, M_STN, M_TRM)

    # --- E. PKiN Tier 4: 30th-Floor Observation Terrace & Loggia (z = 138.0 .. 155.0 m) ---
    ab.add_box(cx - 17.5, cx + 17.5, cy - 17.5, cy + 17.5, 138.0, 155.0, M_STN, M_TRM, uv_scale=6.0)
    _add_pkin_window_ribs(ab, cx, cy, 17.5, 17.5, 141.0, 152.0, 5, M_STN, M_GLS, M_TRM)
    _add_pkin_attic_crest(ab, cx - 17.5, cx + 17.5, cy - 17.5, cy + 17.5, 155.0, M_STN, M_TRM)

    # --- F. PKiN Tier 5: Millennium Clock Tower Crown (z = 155.0 .. 188.0 m) ---
    ab.add_box(cx - 12.2, cx + 12.2, cy - 12.2, cy + 12.2, 155.0, 178.0, M_STN, M_TRM, uv_scale=5.0)
    # 4 iconic 6.3 m illuminated Millennium Clock Faces on East, West, North, South facades!
    ab.add_sign_plate((cx + 12.35, cy, 168.5), (1, 0, 0),  (0, 0, 1), 8.2, 8.2, PK_UV["pkin_clock"], M_ATL, M_TRM, 0.18)
    ab.add_sign_plate((cx - 12.35, cy, 168.5), (-1, 0, 0), (0, 0, 1), 8.2, 8.2, PK_UV["pkin_clock"], M_ATL, M_TRM, 0.18)
    ab.add_sign_plate((cx, cy + 12.35, 168.5), (0, 1, 0),  (0, 0, 1), 8.2, 8.2, PK_UV["pkin_clock"], M_ATL, M_TRM, 0.18)
    ab.add_sign_plate((cx, cy - 12.35, 168.5), (0, -1, 0), (0, 0, 1), 8.2, 8.2, PK_UV["pkin_clock"], M_ATL, M_TRM, 0.18)
    _add_pkin_attic_crest(ab, cx - 12.2, cx + 12.2, cy - 12.2, cy + 12.2, 178.0, M_STN, M_TRM)

    # --- G. PKiN Tier 6: Octagonal Lantern & Ribbed 49 m Spire to 237.0 m ---
    ab.add_cyl((cx, cy, 178.0), (cx, cy, 192.0), 8.2, 6.2, 8, M_STN, cap_top=True, uv_scale=5.0, smooth=False)
    ab.add_cyl((cx, cy, 192.0), (cx, cy, 206.0), 5.4, 2.2, 8, M_TRM, cap_top=True, uv_scale=4.0, smooth=False)
    ab.add_cyl((cx, cy, 206.0), (cx, cy, 224.0), 1.6, 0.55, 8, M_MET, cap_top=True, uv_scale=3.0)
    ab.add_cyl((cx, cy, 224.0), (cx, cy, 237.0), 0.40, 0.10, 8, M_GLD, cap_top=True, uv_scale=2.0)
    # Decorative spire ring collars
    for sz, sr in ((192.0, 6.8), (206.0, 2.8), (220.0, 1.3)):
        ab.add_cyl((cx, cy, sz - 0.5), (cx, cy, sz + 0.5), sr, sr, 8, M_GLD, cap_top=True)

    # --- H. ul. Marszalkowska Tram Boulevard & ZTM "Centrum 01" Stop (x = +48 .. +88) ---
    # Westbound sidewalk (x = 48..54), Southbound asphalt (54..64), Central Tramway (64..74), Northbound asphalt (74..84), East sidewalk (84..89)
    ab.add_box(48.0, 54.0, -94.0, 94.0, -0.1, 0.16, M_CF, M_CF, uv_scale=4.0)
    ab.add_box(54.0, 64.0, -94.0, 94.0, -0.1, 0.00, M_ASP, M_ASP, uv_scale=6.0)
    ab.add_box(64.0, 74.0, -94.0, 94.0, -0.1, 0.08, M_COB, M_COB, uv_scale=4.0)
    ab.add_box(74.0, 84.0, -94.0, 94.0, -0.1, 0.00, M_ASP, M_ASP, uv_scale=6.0)
    ab.add_box(84.0, 89.0, -94.0, 94.0, -0.1, 0.16, M_CF, M_CF, uv_scale=4.0)

    # White dashed lane markings & zebra pedestrian crossing at y = -28
    for ax in (59.0, 79.0):
        for dy in range(-90, 90, 9):
            ab.add_box(ax - 0.10, ax + 0.10, dy, dy + 4.2, 0.01, 0.03, M_PW, M_PW)
    for zx in (55.0, 56.6, 58.2, 59.8, 61.4, 63.0, 75.0, 76.6, 78.2, 79.8, 81.4, 83.0):
        ab.add_box(zx, zx + 0.85, -30.5, -26.5, 0.01, 0.03, M_PW, M_PW)

    # Dual Tram Tracks (1435 mm standard gauge) + steel pedestrian barrier fences
    for tc in (66.8, 71.2):
        for roff in (-0.72, 0.72):
            ab.add_box(tc + roff - 0.05, tc + roff + 0.05, -94.0, 94.0, 0.08, 0.16, M_IRN, M_MET)
    for fx in (64.15, 73.85):
        ab.add_box(fx - 0.04, fx + 0.04, -92.0, -32.0, 0.92, 1.02, M_IRN, M_IRN)
        ab.add_box(fx - 0.04, fx + 0.04, -24.0, 92.0, 0.92, 1.02, M_IRN, M_IRN)
        for py in range(-90, 92, 4):
            if -32 < py < -24:
                continue
            ab.add_box(fx - 0.04, fx + 0.04, py - 0.04, py + 0.04, 0.08, 1.02, M_IRN, M_IRN)

    # Ornate Warsaw slate-grey tram catenary poles + overhead contact wires (clear of y=-41 gantry!)
    for py in (-78, -56, -26, 2, 30, 58, 84):
        ab.add_cyl((69.0, py, 0.08), (69.0, py, 1.8), 0.24, 0.18, 8, M_IRN)
        ab.add_cyl((69.0, py, 1.8), (69.0, py, 8.6), 0.16, 0.10, 8, M_IRN)
        ab.add_beam((66.0, py, 6.2), (72.0, py, 6.2), 0.10, 0.10, M_IRN)
        ab.add_beam((66.4, py, 7.6), (71.6, py, 7.6), 0.08, 0.08, M_IRN)
    for tc in (66.8, 71.2):
        ab.add_beam((tc, -92.0, 5.85), (tc, 92.0, 5.85), 0.035, 0.035, M_IRN)
        ab.add_beam((tc, -92.0, 7.25), (tc, 92.0, 7.25), 0.035, 0.035, M_IRN)

    # Authentic Warsaw ZTM Red-and-Yellow Tram Stop Platform & Shelter ("CENTRUM 01")
    ab.add_box(62.2, 65.4, -14.0, 18.0, 0.08, 0.34, M_CF, M_CF, uv_scale=3.0)
    # Shelter canopy frame, smoked glass windscreen, red-yellow Warsaw fascia
    for sy in (-10.0, -3.5, 3.0, 9.5):
        ab.add_cyl((63.0, sy, 0.34), (63.0, sy, 3.05), 0.07, 0.07, 8, M_IRN)
    ab.add_box(62.6, 65.1, -10.4, 9.9, 2.95, 3.18, M_IRN, M_MET)
    ab.add_box(62.95, 63.08, -10.0, 9.5, 0.55, 2.85, M_GLS, M_GLS)
    # Vivid ZTM Red-Yellow Header Sign facing East (+X) and West (-X)
    ab.add_sign_plate((65.15, -0.25, 3.45), (1, 0, 0), (0, 0, 1), 6.2, 1.35, PK_UV["ztm_header"], M_ATL, M_RED, 0.08)
    ab.add_sign_plate((62.55, -0.25, 3.45), (-1, 0, 0), (0, 0, 1), 6.2, 1.35, PK_UV["ztm_header"], M_ATL, M_RED, 0.08)
    # ZTM Waiting Bench & Illuminated WTP Timetable Totem
    ab.add_box(63.2, 63.8, -6.0, 5.0, 0.68, 0.78, M_YEL, M_YEL)
    ab.add_box(63.4, 64.2, 12.2, 13.6, 0.34, 2.85, M_IRN, M_RED)
    ab.add_sign_plate((64.28, 12.9, 1.85), (1, 0, 0), (0, 0, 1), 1.15, 1.45, PK_UV["ztm_timetable"], M_ATL, M_IRN, 0.06)

    # Classic Red-Yellow Warsaw Konstal 105Na Tram on dedicated Northbound track (x=71.2, y=-2..+13, ZERO road conflict!)
    tx0, tx1, ty0, ty1 = 70.0, 72.4, -2.5, 11.5
    ab.add_box(tx0 + 0.15, tx1 - 0.15, ty0 + 0.5, ty1 - 0.5, 0.25, 0.85, M_IRN, M_IRN)  # bogies/skirt
    ab.add_box(tx0, tx1, ty0, ty1, 0.85, 1.95, M_RED, M_RED)                             # lower crimson body
    ab.add_box(tx0 - 0.02, tx1 + 0.02, ty0 - 0.02, ty1 + 0.02, 1.95, 2.15, M_YEL, M_YEL) # Warsaw yellow waist stripe
    ab.add_box(tx0 + 0.04, tx1 - 0.04, ty0 + 0.04, ty1 - 0.04, 2.15, 3.05, M_GLS, M_YEL) # panoramic tram windows
    ab.add_box(tx0, tx1, ty0, ty1, 3.05, 3.32, M_YEL, M_YEL)                             # Warsaw yellow roof crown
    for wp in (-1.5, 1.0, 3.5, 6.0, 8.5, 10.5):
        ab.add_box(tx0 - 0.01, tx1 + 0.01, wp - 0.08, wp + 0.08, 2.15, 3.05, M_RED, M_RED)
    # Diamond pantograph rising to overhead catenary wire at z = 5.85 m
    ab.add_beam((71.2, 8.0, 3.32), (71.2, 9.2, 4.6), 0.06, 0.06, M_IRN)
    ab.add_beam((71.2, 9.2, 4.6), (71.2, 8.2, 5.82), 0.06, 0.06, M_IRN)
    ab.add_beam((70.4, 8.2, 5.82), (72.0, 8.2, 5.82), 0.08, 0.06, M_MET)

    # Authentic Polish Blue Urban Direction Gantry spanning Marszalkowska at y = -41.0 (cleanly above 7.25 m tram wires!)
    ab.add_cyl((52.6, -41.0, 0.16), (52.6, -41.0, 11.4), 0.22, 0.20, 10, M_MET)
    ab.add_cyl((85.6, -41.0, 0.16), (85.6, -41.0, 11.4), 0.22, 0.20, 10, M_MET)
    ab.add_beam((52.6, -41.0, 8.8), (85.6, -41.0, 8.8), 0.22, 0.22, M_MET)
    ab.add_beam((52.6, -41.0, 10.6), (85.6, -41.0, 10.6), 0.22, 0.22, M_MET)
    ab.add_sign_plate((69.0, -40.75, 9.8), (0, 1, 0),  (0, 0, 1), 13.5, 3.6, PK_UV["pl_blue_dir"], M_ATL, M_IRN, 0.12)
    ab.add_sign_plate((69.0, -41.25, 9.8), (0, -1, 0), (0, 0, 1), 13.5, 3.6, PK_UV["pl_blue_dir"], M_ATL, M_IRN, 0.12)

    # Authentic Polish Blue D-6 Pedestrian Crossing Signs at zebra crossing (y = -28.5)
    for sx, nrm in ((53.2, (0, 1, 0)), (84.8, (0, -1, 0))):
        ab.add_cyl((sx, -28.5, 0.16), (sx, -28.5, 3.55), 0.06, 0.06, 8, M_MET)
        ab.add_sign_plate((sx, -28.5 + nrm[1] * 0.08, 2.95), nrm, (0, 0, 1), 0.92, 0.92, PK_UV["pl_d6_ped"], M_ATL, M_IRN, 0.05)

    # Iconic Marszalkowska concrete sidewalk planter bowls (zero trees, stone planter rim from photo 05!)
    for py in (-56.0, -38.0, -18.0, 4.0, 26.0, 48.0):
        ab.add_cyl((51.4, py, 0.16), (51.4, py, 0.86), 0.72, 0.92, 10, M_CF, cap_top=True)

    return export_landmark_glb(ab, mats, "PL_Warsaw_PKiN_Centrum", "pl_warsaw_pkin_centrum", jpeg_q=76)


# =============================================================================
# 3. PRAGUE NUSLE BRIDGE (NUSELSKY MOST) D1 MAGISTRALA & VYSEHRAD SKYLINE
# =============================================================================
CZ_UV = {
    "d1_brno_gantry":   (0.006, 0.628, 0.494, 0.994),
    "d8_centrum_gantry":(0.506, 0.628, 0.994, 0.994),
    "nuselsky_plaque":  (0.008, 0.340, 0.492, 0.618),
    "metro_vysehrad":   (0.508, 0.340, 0.992, 0.618),
    "shop_0":           (0.010, 0.008, 0.244, 0.326),
    "shop_1":           (0.258, 0.008, 0.494, 0.326),
    "shop_2":           (0.510, 0.008, 0.744, 0.326),
    "shop_3":           (0.758, 0.008, 0.990, 0.326),
}


def _add_prague_tenement(ab, x0, x1, y0, y1, z_base, floors, m_wall, m_roof, m_stone, m_glass, m_white, m_atlas, shop_uv, face_dir):
    """Build a 1:1 authentic Czech Neo-Renaissance Prague tenement block with terracotta mansard roof & dormers."""
    h_grnd = 3.9
    h_fl = 3.25
    z_eave = z_base + h_grnd + floors * h_fl
    h_roof = 5.4

    # Rusticated stone ground floor + upper coloured Czech plaster floors
    ab.add_box(x0, x1, y0, y1, z_base - 1.5, z_base + h_grnd, m_stone, m_stone, uv_scale=4.0)
    ab.add_box(x0, x1, y0, y1, z_base + h_grnd, z_eave, m_wall, m_roof, uv_scale=4.5)
    # Horizontal string-course & ornate top roof cornice
    ab.add_box(x0 - 0.22, x1 + 0.22, y0 - 0.22, y1 + 0.22, z_base + h_grnd - 0.22, z_base + h_grnd + 0.16, m_white, m_white)
    ab.add_box(x0 - 0.35, x1 + 0.35, y0 - 0.35, y1 + 0.35, z_eave - 0.32, z_eave + 0.22, m_white, m_roof)

    # Steep Prague terracotta clay-tile hipped/mansard roof
    ox0, ox1, oy0, oy1 = x0 - 0.45, x1 + 0.45, y0 - 0.45, y1 + 0.45
    rx0, rx1, ry0, ry1 = x0 + 3.2, x1 - 3.2, y0 + 3.2, y1 - 3.2
    if rx1 <= rx0:
        rx0 = rx1 = 0.5 * (x0 + x1)
    if ry1 <= ry0:
        ry0 = ry1 = 0.5 * (y0 + y1)
    z_top = z_eave + h_roof
    sx = max(1.0, (ox1 - ox0) / 3.8)
    sy = max(1.0, (oy1 - oy0) / 3.8)
    sl = h_roof / 3.2
    # 4 pitched clay-tile roof slopes + flat top deck
    ab.add_quad((ox0, oy0, z_eave), (ox1, oy0, z_eave), (rx1, ry0, z_top), (rx0, ry0, z_top), [(0, 0), (sx, 0), (sx, sl), (0, sl)], m_roof)
    ab.add_quad((ox1, oy1, z_eave), (ox0, oy1, z_eave), (rx0, ry1, z_top), (rx1, ry1, z_top), [(0, 0), (sx, 0), (sx, sl), (0, sl)], m_roof)
    ab.add_quad((ox1, oy0, z_eave), (ox1, oy1, z_eave), (rx1, ry1, z_top), (rx1, ry0, z_top), [(0, 0), (sy, 0), (sy, sl), (0, sl)], m_roof)
    ab.add_quad((ox0, oy1, z_eave), (ox0, oy0, z_eave), (rx0, ry0, z_top), (rx0, ry1, z_top), [(0, 0), (sy, 0), (sy, sl), (0, sl)], m_roof)
    if rx1 > rx0 and ry1 > ry0:
        ab.add_quad((rx0, ry0, z_top), (rx1, ry0, z_top), (rx1, ry1, z_top), (rx0, ry1, z_top), [(0, 0), (2, 0), (2, 2), (0, 2)], m_roof)

    # Brick chimneys
    cx_m, cy_m = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    ab.add_box(cx_m - 0.65, cx_m + 0.65, cy_m - 0.65, cy_m + 0.65, z_top - 0.5, z_top + 2.2, m_stone, m_white)

    # Crisp white-framed recessed windows on all 4 facades (lightweight quads + 3D lintel/sill)
    nx = max(2, int((x1 - x0) // 4.2))
    ny = max(2, int((y1 - y0) // 4.2))
    for fl in range(floors):
        wz0 = z_base + h_grnd + 0.85 + fl * h_fl
        wz1 = wz0 + 1.85
        for i in range(nx):
            wx = x0 + (i + 0.5) * ((x1 - x0) / nx)
            # South face (-Y)
            ab.add_quad((wx - 0.80, y0 - 0.05, wz0 - 0.14), (wx + 0.80, y0 - 0.05, wz0 - 0.14), (wx + 0.80, y0 - 0.05, wz1 + 0.16), (wx - 0.80, y0 - 0.05, wz1 + 0.16), [(0, 0), (1, 0), (1, 1), (0, 1)], m_white)
            ab.add_quad((wx - 0.64, y0 - 0.08, wz0), (wx + 0.64, y0 - 0.08, wz0), (wx + 0.64, y0 - 0.08, wz1), (wx - 0.64, y0 - 0.08, wz1), [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)
            # North face (+Y)
            ab.add_quad((wx + 0.80, y1 + 0.05, wz0 - 0.14), (wx - 0.80, y1 + 0.05, wz0 - 0.14), (wx - 0.80, y1 + 0.05, wz1 + 0.16), (wx + 0.80, y1 + 0.05, wz1 + 0.16), [(0, 0), (1, 0), (1, 1), (0, 1)], m_white)
            ab.add_quad((wx + 0.64, y1 + 0.08, wz0), (wx - 0.64, y1 + 0.08, wz0), (wx - 0.64, y1 + 0.08, wz1), (wx + 0.64, y1 + 0.08, wz1), [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)
        for j in range(ny):
            wy = y0 + (j + 0.5) * ((y1 - y0) / ny)
            # West face (-X)
            ab.add_quad((x0 - 0.05, wy + 0.80, wz0 - 0.14), (x0 - 0.05, wy - 0.80, wz0 - 0.14), (x0 - 0.05, wy - 0.80, wz1 + 0.16), (x0 - 0.05, wy + 0.80, wz1 + 0.16), [(0, 0), (1, 0), (1, 1), (0, 1)], m_white)
            ab.add_quad((x0 - 0.08, wy + 0.64, wz0), (x0 - 0.08, wy - 0.64, wz0), (x0 - 0.08, wy - 0.64, wz1), (x0 - 0.08, wy + 0.64, wz1), [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)
            # East face (+X)
            ab.add_quad((x1 + 0.05, wy - 0.80, wz0 - 0.14), (x1 + 0.05, wy + 0.80, wz0 - 0.14), (x1 + 0.05, wy + 0.80, wz1 + 0.16), (x1 + 0.05, wy - 0.80, wz1 + 0.16), [(0, 0), (1, 0), (1, 1), (0, 1)], m_white)
            ab.add_quad((x1 + 0.08, wy - 0.64, wz0), (x1 + 0.08, wy + 0.64, wz0), (x1 + 0.08, wy + 0.64, wz1), (x1 + 0.08, wy - 0.64, wz1), [(0, 0), (1, 0), (1, 1), (0, 1)], m_glass)

    # White-framed attic dormers protruding from clay roof
    for j in range(max(2, ny // 2)):
        wy = y0 + (j + 0.5) * ((y1 - y0) / max(2, ny // 2))
        dx_d = x1 - 1.2 if face_dir > 0 else x0 + 1.2
        ab.add_box(dx_d - 0.9, dx_d + 0.9, wy - 0.85, wy + 0.85, z_eave + 0.8, z_eave + 2.6, m_white, m_roof)
        gx_d = dx_d + 0.92 if face_dir > 0 else dx_d - 0.92
        ab.add_box(gx_d - 0.06, gx_d + 0.06, wy - 0.55, wy + 0.55, z_eave + 1.0, z_eave + 2.25, m_glass, m_white)

    # Ground-floor Czech shopfront sign plaque facing the bridge/street
    sx_shop = x1 + 0.12 if face_dir > 0 else x0 - 0.12
    ab.add_sign_plate((sx_shop, cy_m, z_base + 2.6), (face_dir, 0, 0), (0, 0, 1), 4.6, 1.55, shop_uv, m_atlas, m_stone, 0.08)


def build_prague_nusle_vysehrad_gateway():
    clear_scene()
    ab = ArchBuilder()

    mats = [
        make_pbr_mat("CZ_ConcWall",  "ph_conc_wall",  0.86, 0.00, 0.90),                                  # 0 Nusle Bridge prestressed concrete
        make_pbr_mat("CZ_Asphalt",   "ph_asphalt",    0.78, 0.00, 0.75),                                  # 1 D1 Magistrala 6-lane asphalt
        make_pbr_mat("CZ_ConcFloor", "ph_conc_floor", 0.84, 0.00, 0.72, shared_nr_stem="ph_conc_wall"),   # 2 Sidewalk / valley street curb
        make_pbr_mat("CZ_Cobble",    "ph_cobble",     0.85, 0.00, 0.85),                                  # 3 Nusle valley cobbled street
        make_pbr_mat("CZ_Metal",     "ph_metal",      0.38, 0.82, 0.65),                                  # 4 Curved anti-climb fence & gantries
        make_pbr_mat("CZ_Ochre",     "ph_cz_ochre",   0.85, 0.00, 0.82),                                  # 5 Prague golden ochre plaster
        make_pbr_mat("CZ_Terra",     "ph_cz_terra",   0.85, 0.00, 0.82, shared_nr_stem="ph_cz_ochre"),    # 6 Prague terracotta-salmon plaster
        make_pbr_mat("CZ_Cream",     "ph_cz_cream",   0.84, 0.00, 0.80, shared_nr_stem="ph_cz_ochre"),    # 7 Prague Bohemian cream plaster
        make_pbr_mat("CZ_RoofTile",  "ph_cz_roof",    0.78, 0.00, 0.88),                                  # 8 Prague terracotta clay roof tiles
        make_atlas_mat("CZ_Atlas",   "atlas_prague_nusle.jpg", 0.42, 0.05),                               # 9 Czech D1/D8/Metro/Shop atlas
        make_solid_mat("CZ_Glass",   (0.12, 0.19, 0.26, 1.0), 0.12, 0.16),                                # 10 Tenement & fence screen glass
        make_solid_mat("CZ_White",   (0.90, 0.88, 0.83, 1.0), 0.68, 0.00),                                # 11 Window frames / cornices / paint
        make_solid_mat("CZ_Dark",    (0.17, 0.19, 0.22, 1.0), 0.45, 0.70),                                # 12 Gantry backing / steel trim
    ]
    M_CW, M_ASP, M_CF, M_COB, M_MET, M_OCH, M_TER, M_CRM, M_ROOF, M_ATL, M_GLS, M_WHT, M_DK = range(13)

    # Bridge spans Y = -126 .. +126 at roadway Z = 0.0, soaring 42.5 m above Nusle Valley (Z = -42.5 m)!
    y_min, y_max = -126.0, 126.0
    z_valley = -42.5

    # --- A. Nusle Bridge Prestressed Concrete Hollow Box Girder (Metro Line C runs inside!) ---
    # Top 6-lane roadway deck (26.5 m wide: X = -13.25 .. +13.25)
    ab.add_box(-13.25, 13.25, y_min, y_max, -0.85, 0.0, M_CW, M_ASP, M_CW, uv_scale=7.0)
    # Pedestrian sidewalks flanking the 6-lane carriageway
    ab.add_box(-13.25, -10.8, y_min, y_max, 0.0, 0.22, M_CF, M_CF, uv_scale=4.0)
    ab.add_box(10.8, 13.25, y_min, y_max, 0.0, 0.22, M_CF, M_CF, uv_scale=4.0)
    # Central median barrier separating 3 northbound & 3 southbound lanes
    ab.add_box(-0.75, 0.75, y_min, y_max, 0.0, 0.78, M_CW, M_CF, uv_scale=4.0)
    # Crisp white lane markings (3 lanes per direction)
    for lx in (-10.4, -0.95, 0.95, 10.4):
        ab.add_box(lx - 0.11, lx + 0.11, y_min + 2, y_max - 2, 0.01, 0.03, M_WHT, M_WHT)
    for lx in (-7.2, -4.0, 4.0, 7.2):
        for dy in range(int(y_min) + 4, int(y_max) - 4, 10):
            ab.add_box(lx - 0.10, lx + 0.10, dy, dy + 4.8, 0.01, 0.03, M_WHT, M_WHT)

    # Deep trapezoidal hollow concrete box girder beneath deck (matching photos 07 & 09!)
    # Top width 13.2 m (x = -6.6..+6.6), bottom width 10.4 m (x = -5.2..+5.2), depth Z = -0.85 .. -6.8 m
    bx_t, bx_b, z_t, z_b = 6.6, 5.2, -0.85, -6.8
    # Sloped west & east box walls
    ab.add_quad((-bx_t, y_min, z_t), (-bx_t, y_max, z_t), (-bx_b, y_max, z_b), (-bx_b, y_min, z_b), [(0, 0), (42, 0), (42, 1.5), (0, 1.5)], M_CW)
    ab.add_quad((bx_t, y_max, z_t), (bx_t, y_min, z_t), (bx_b, y_min, z_b), (bx_b, y_max, z_b), [(0, 0), (42, 0), (42, 1.5), (0, 1.5)], M_CW)
    # Bottom soffit of box girder
    ab.add_quad((-bx_b, y_max, z_b), (bx_b, y_max, z_b), (bx_b, y_min, z_b), (-bx_b, y_min, z_b), [(0, 0), (2.5, 0), (2.5, 42), (0, 42)], M_CW)
    # End caps (north/south abutment joints)
    ab.add_box(-6.6, 6.6, y_min - 1.5, y_min + 0.5, z_b, -0.5, M_CW, M_CW)
    ab.add_box(-6.6, 6.6, y_max - 0.5, y_max + 1.5, z_b, -0.5, M_CW, M_CW)

    # Underside cantilevered concrete ribs supporting outer deck wings (exact detail from photo 09!)
    for ry in range(-122, 124, 6):
        for sx in (-1, 1):
            ab.add_beam((sx * 6.4, ry, -2.5), (sx * 12.9, ry, -0.85), 0.36, 0.72, M_CW)

    # --- B. 3 Monumental Pairs of Tapered Twin-Blade Concrete Piers (matching photo 07 & 09!) ---
    for py in (-78.0, 0.0, 78.0):
        for sx in (-1, 1):
            # Twin-blade pier: two massive tapered concrete blades side by side (outer x=5.5, inner x=1.4)
            x_in_top, x_out_top = sx * 1.15, sx * 5.65
            x_in_bot, x_out_bot = sx * 1.65, sx * 4.95
            xa0, xa1 = min(x_in_top, x_out_top), max(x_in_top, x_out_top)
            xb0, xb1 = min(x_in_bot, x_out_bot), max(x_in_bot, x_out_bot)
            # Build clean tapered pier shaft from z_valley - 2.0 up to box soffit z_b + 0.3
            z0p, z1p = z_valley - 2.0, z_b + 0.35
            dy_t, dy_b = 1.85, 2.35
            # 4 faces of tapered pier blade
            ab.add_quad((xb0, py - dy_b, z0p), (xb1, py - dy_b, z0p), (xa1, py - dy_t, z1p), (xa0, py - dy_t, z1p), [(0, 0), (1.2, 0), (1.2, 9.0), (0, 9.0)], M_CW)
            ab.add_quad((xb1, py + dy_b, z0p), (xb0, py + dy_b, z0p), (xa0, py + dy_t, z1p), (xa1, py + dy_t, z1p), [(0, 0), (1.2, 0), (1.2, 9.0), (0, 9.0)], M_CW)
            ab.add_quad((xb1, py - dy_b, z0p), (xb1, py + dy_b, z0p), (xa1, py + dy_t, z1p), (xa1, py - dy_t, z1p), [(0, 0), (1.2, 0), (1.2, 9.0), (0, 9.0)], M_CW)
            ab.add_quad((xb0, py + dy_b, z0p), (xb0, py - dy_b, z0p), (xa0, py - dy_t, z1p), (xa0, py + dy_t, z1p), [(0, 0), (1.2, 0), (1.2, 9.0), (0, 9.0)], M_CW)
            # Foundation plinth at valley floor
            ab.add_box(xb0 - 0.55, xb1 + 0.55, py - dy_b - 0.55, py + dy_b + 0.55, z_valley - 2.0, z_valley + 1.2, M_CW, M_CF)

    # --- C. Iconic 2.7 m Curved-Top Galvanized Anti-Climb Parapet Fencing (matching photo 07!) ---
    for sx in (-1, 1):
        fx = sx * 13.05
        # Lower balustrade & top inward-curved overhang hood rails
        ab.add_box(fx - 0.08, fx + 0.08, y_min, y_max, 0.22, 1.15, M_MET, M_MET, uv_scale=3.0)
        ab.add_box(fx - 0.06, fx + 0.06, y_min, y_max, 1.15, 2.55, M_GLS, M_MET, uv_scale=4.0)
        # Inward-curving overhang lip at z = 2.55 .. 2.85 m
        ix = fx - sx * 0.72
        ab.add_quad((fx, y_min, 2.55), (fx, y_max, 2.55), (ix, y_max, 2.88), (ix, y_min, 2.88), [(0, 0), (42, 0), (42, 1), (0, 1)], M_MET)
        ab.add_quad((ix, y_min, 2.88), (ix, y_max, 2.88), (fx, y_max, 2.55), (fx, y_min, 2.55), [(0, 0), (42, 0), (42, 1), (0, 1)], M_DK)
        # Vertical curved hoop stanchions every 6 m
        for sy_p in range(int(y_min) + 2, int(y_max), 6):
            ab.add_beam((fx, sy_p, 0.22), (fx, sy_p, 2.55), 0.09, 0.11, M_DK)
            ab.add_beam((fx, sy_p, 2.55), (ix, sy_p, 2.88), 0.09, 0.11, M_DK)

    # Central Median T-Arm Streetlight Masts (matching photo 07 & 08!)
    for ly in range(-112, 120, 28):
        ab.add_cyl((0.0, ly, 0.78), (0.0, ly, 10.4), 0.16, 0.10, 8, M_MET)
        ab.add_beam((-2.8, ly, 10.35), (2.8, ly, 10.35), 0.13, 0.13, M_MET)
        ab.add_box(-3.1, -2.2, ly - 0.22, ly + 0.22, 10.18, 10.34, M_WHT, M_DK)
        ab.add_box(2.2, 3.1, ly - 0.22, ly + 0.22, 10.18, 10.34, M_WHT, M_DK)

    # --- D. Authentic Czech D1 / D8 Motorway Overhead Gantries & Prague Plaques ---
    # Southbound Gantry (y = -58, facing +Y -> drivers coming from Centrum heading south toward D1 Brno)
    for gy, uv_k, face_ny in ((-58.0, "d1_brno_gantry", 1), (58.0, "d8_centrum_gantry", -1)):
        for gx in (-12.4, 12.4):
            ab.add_cyl((gx, gy, 0.22), (gx, gy, 8.6), 0.22, 0.20, 10, M_MET)
        ab.add_beam((-12.4, gy, 6.8), (12.4, gy, 6.8), 0.22, 0.22, M_MET)
        ab.add_beam((-12.4, gy, 8.2), (12.4, gy, 8.2), 0.22, 0.22, M_MET)
        # Main sign over 3-lane carriageway
        sx_sign = -5.6 if face_ny > 0 else 5.6
        ab.add_sign_plate((sx_sign, gy + face_ny * 0.25, 7.6), (0, face_ny, 0), (0, 0, 1), 9.6, 4.4, CZ_UV[uv_k], M_ATL, M_DK, 0.12)

    # Classic Prague red-and-white enamel plaque + Metro C Vysehrad portal sign at south terrace
    ab.add_sign_plate((-12.4, -112.0, 2.2), (1, 0, 0), (0, 0, 1), 3.6, 1.9, CZ_UV["nuselsky_plaque"], M_ATL, M_DK, 0.08)
    ab.add_sign_plate((12.4, -112.0, 2.2), (-1, 0, 0), (0, 0, 1), 3.6, 1.9, CZ_UV["metro_vysehrad"], M_ATL, M_DK, 0.08)

    # --- E. Nusle Valley Cobble Street & Classic Czech Ochre/Terracotta Skyline Blocks ---
    # Valley floor street running East-West beneath the massive bridge piers (z = -42.5 m)
    ab.add_box(-76.0, 76.0, -98.0, 98.0, z_valley - 0.6, z_valley, M_CF, M_COB, uv_scale=8.0)
    ab.add_box(-76.0, 76.0, -48.0, -32.0, z_valley - 0.05, z_valley + 0.05, M_ASP, M_ASP, uv_scale=6.0)
    ab.add_box(-76.0, 76.0, 32.0, 48.0, z_valley - 0.05, z_valley + 0.05, M_ASP, M_ASP, uv_scale=6.0)

    # 8 iconic 4-5 story Prague Neo-Renaissance tenement blocks (ochre, terracotta, cream + clay mansard roofs!)
    # Positioned cleanly on West (x = -66..-24) and East (x = +24..+66) of the viaduct (matching photo 07!)
    blocks = [
        # (x0, x1, y0, y1, floors, m_wall, shop_uv, face_dir)
        (-64.0, -28.0, -90.0, -54.0, 4, M_OCH, CZ_UV["shop_0"],  1),
        (-62.0, -26.0, -24.0,  22.0, 5, M_TER, CZ_UV["shop_1"],  1),
        (-64.0, -28.0,  54.0,  90.0, 4, M_CRM, CZ_UV["shop_2"],  1),
        ( 28.0,  64.0, -90.0, -54.0, 5, M_CRM, CZ_UV["shop_3"], -1),
        ( 26.0,  62.0, -24.0,  22.0, 4, M_OCH, CZ_UV["shop_0"], -1),
        ( 28.0,  64.0,  54.0,  90.0, 5, M_TER, CZ_UV["shop_2"], -1),
    ]
    for x0, x1, y0, y1, fl, mw, suv, fdir in blocks:
        _add_prague_tenement(ab, x0, x1, y0, y1, z_valley, fl, mw, M_ROOF, M_CW, M_GLS, M_WHT, M_ATL, suv, fdir)

    return export_landmark_glb(ab, mats, "CZ_Prague_Nusle_Vysehrad_Gateway", "cz_prague_nusle_vysehrad_gateway", jpeg_q=72)


def write_manifest():
    """Write docs/game_assets/landmarks_eurasia/pl_cz_landmarks.json with exact lcc_eurasia coords."""
    specs = [
        {
            "id": "pl_swiecko_a2_border_gateway",
            "name": "DE-PL Swiecko A12/A2 Oder Border Gateway",
            "country": "PL",
            "shard": "world-pl",
            "glb": "landmarks_eurasia/pl_cz/pl_swiecko_a2_border_gateway.glb",
            "lat": 52.3238,
            "lon": 14.5582,
            "yOffset": 0.0,
            "yawDeg": -10.5,
            "scale": 1.0,
            "radius": 650.0,
            "maskHalf": (118.0, 48.0),
        },
        {
            "id": "pl_warsaw_pkin_centrum",
            "name": "Warsaw Palace of Culture and Science (PKiN) & Marszalkowska ZTM",
            "country": "PL",
            "shard": "world-pl",
            "glb": "landmarks_eurasia/pl_cz/pl_warsaw_pkin_centrum.glb",
            "lat": 52.2319,
            "lon": 21.0067,
            "yOffset": 0.0,
            "yawDeg": 14.5,
            "scale": 1.0,
            "radius": 1800.0,
            "maskHalf": (110.0, 100.0),
        },
        {
            "id": "cz_prague_nusle_vysehrad_gateway",
            "name": "Prague Nusle Bridge (Nuselsky most) D1 Magistrala & Vysehrad Skyline",
            "country": "CZ",
            "shard": "world-cz-sk",
            "glb": "landmarks_eurasia/pl_cz/cz_prague_nusle_vysehrad_gateway.glb",
            "lat": 50.0695,
            "lon": 14.4302,
            "yOffset": 0.0,
            "yawDeg": -2.5,
            "scale": 1.0,
            "radius": 1200.0,
            "maskHalf": (72.0, 132.0),
        },
    ]

    buildings = []
    for s in specs:
        wx, wz = lcc_eurasia_latlon_to_world(s["lat"], s["lon"])
        hx, hz = s["maskHalf"]
        buildings.append({
            "id": s["id"],
            "name": s["name"],
            "country": s["country"],
            "shard": s["shard"],
            "projection": "lcc_eurasia",
            "glb": s["glb"],
            "lat": s["lat"],
            "lon": s["lon"],
            "x": round(wx, 2),
            "z": round(wz, 2),
            "yOffset": s["yOffset"],
            "yawDeg": s["yawDeg"],
            "scale": s["scale"],
            "radius": s["radius"],
            "mask": {
                "minX": round(wx - hx, 1),
                "maxX": round(wx + hx, 1),
                "minZ": round(wz - hz, 1),
                "maxZ": round(wz + hz, 1),
            },
        })

    doc = {
        "version": 1,
        "projection": "lcc_eurasia",
        "region": "eurasia_poland_czechia_v300",
        "shards": ["world-pl", "world-cz-sk"],
        "buildings": buildings,
    }
    os.makedirs(os.path.dirname(MANIFEST_PATH), exist_ok=True)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
        f.write("\n")
    print(f"[MANIFEST] Wrote {len(buildings)} landmark entries -> {MANIFEST_PATH}")


def main():
    r1 = build_swiecko_a2_border_gateway()
    r2 = build_warsaw_pkin_centrum()
    r3 = build_prague_nusle_vysehrad_gateway()
    write_manifest()
    print("[SUMMARY] All 3 Poland & Czechia landmarks built and exported cleanly:")
    for name, (tris, mb, path) in [
        ("pl_swiecko_a2_border_gateway", r1),
        ("pl_warsaw_pkin_centrum", r2),
        ("cz_prague_nusle_vysehrad_gateway", r3),
    ]:
        print(f"  - {name:36s}: {tris:6d} tris | {mb:.2f} MB")


if __name__ == "__main__":
    main()
