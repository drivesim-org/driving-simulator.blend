#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build all 4 DriveSim 3.0.0 Ural & Western Siberia photorealistic 1:1 PolyHaven PBR assets:
  1. ru_ural_europe_asia_obelisk.glb     - Europe-Asia Border Monument (P242 17 km, Yekaterinburg)
  2. ru_yekaterinburg_iset_plotinka.glb  - Yekaterinburg Iset Tower & Vysotsky + Plotinka Embankment
  3. ru_omsk_uspensky_metrobridge.glb    - Omsk Dormition Cathedral + Irtysh Metro Bridge
  4. eurasia_ru_pl_style_kit.glb         - Eastern Europe & Russia Regional Authenticity Kit

Strict constraints:
  - PolyHaven PBR diffuse + normal + roughness textures
  - Baseline JPEG/PNG only (0 Draco, 0 WebP, 0 SOF2), <= 3.45 MB per GLB
  - ZERO baked geometric trees
  - ZERO literal Cyrillic characters in source (all Cyrillic drawn via \\u04xx Pillow atlases)
"""

import math
import os
import sys
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from eurasia_common import (
    ArchBuilder,
    clear_scene,
    export_asset,
    make_atlas_mat,
    make_ph_pbr_mat,
    make_solid_mat,
)


# ==============================================================================
# 1. EUROPE-ASIA BORDER MONUMENT (17 km Novo-Moskovsky Trakt / P242)
# ==============================================================================
def build_europe_asia_obelisk():
    clear_scene()
    mats = [
        make_ph_pbr_mat("EA_GranitePodium",  "granite_tile_02",     tint=(0.76, 0.72, 0.70), normal_strength=0.75),  # 0
        make_ph_pbr_mat("EA_GraniteBurgundy","granite_tile_02",     tint=(0.44, 0.22, 0.22), rough_val=0.45, normal_strength=0.55, use_rough_map=False),  # 1
        make_ph_pbr_mat("EA_CobblePlaza",    "cobblestone_02",      tint=(0.86, 0.84, 0.80), normal_strength=0.80),  # 2
        make_ph_pbr_mat("EA_AsphaltP242",    "asphalt_02",          tint=(0.88, 0.88, 0.90), normal_strength=0.70),  # 3
        make_ph_pbr_mat("EA_SteelDark",      "rusty_metal_02",      tint=(0.42, 0.44, 0.48), rough_val=0.42, metal=0.78, normal_strength=0.35, use_rough_map=False),  # 4
        make_atlas_mat("EA_SignsAtlas",      "obelisk_signs_atlas.jpg", rough=0.40, metal=0.08),  # 5
        make_solid_mat("EA_GoldBrass",       (0.88, 0.70, 0.24, 1.0), rough=0.24, metal=0.92),  # 6
        make_solid_mat("EA_GalvSteel",       (0.68, 0.71, 0.74, 1.0), rough=0.36, metal=0.82),  # 7
        make_solid_mat("EA_RoadWhite",       (0.92, 0.92, 0.90, 1.0), rough=0.72, metal=0.0),   # 8
        make_solid_mat("EA_DarkBack",        (0.16, 0.18, 0.21, 1.0), rough=0.55, metal=0.45),  # 9
        make_solid_mat("EA_RedReflect",      (0.84, 0.14, 0.12, 1.0), rough=0.30, metal=0.10),  # 10
    ]
    M_GRAN, M_BURG, M_COBB, M_ASPH, M_STEEL, M_ATLAS, M_GOLD, M_GALV, M_WHITE, M_DARK, M_RED = range(11)

    ab = ArchBuilder()

    # 1) Grounded P242 Highway Layby & Approach Road (south side, y = -19..-10)
    ab.add_box(-22.0, 22.0, -19.5, -10.2, -0.35, 0.0, M_ASPH, M_ASPH, uv_scale=4.0)
    # Raised granite sidewalk & curb separating P242 layby from monument terrace
    ab.add_box(-22.0, 22.0, -10.2, -8.8, -0.25, 0.18, M_GRAN, M_COBB, uv_scale=3.0)
    # Crisp Russian white layby edge line & 5 parking bay dividers
    ab.add_box(-21.5, 21.5, -18.8, -18.58, 0.0, 0.025, M_WHITE, M_WHITE)
    ab.add_box(-21.5, 21.5, -10.55, -10.35, 0.0, 0.025, M_WHITE, M_WHITE)
    for bx in (-14.0, -7.0, 0.0, 7.0, 14.0):
        ab.add_box(bx - 0.08, bx + 0.08, -14.8, -10.55, 0.0, 0.025, M_WHITE, M_WHITE)
    # Reflective Russian roadside white/red guide bollards along layby edge
    for bx in (-19.5, -12.5, -5.5, 5.5, 12.5, 19.5):
        ab.add_cyl((bx, -10.0, 0.16), (bx, -10.0, 0.96), 0.075, 0.065, 10, M_WHITE, M_WHITE)
        ab.add_cyl((bx, -10.0, 0.72), (bx, -10.0, 0.86), 0.078, 0.076, 10, M_RED, M_RED)

    # 2) Circular Ural Granite Monument Terrace & 3 Stepped Podium Tiers (centered at 0, 2.0)
    cx, cy = 0.0, 2.0
    ab.add_cyl((cx, cy, -0.40), (cx, cy, 0.22), 11.4, 11.2, 32, M_GRAN, M_COBB, uv_scale=4.0, smooth=False)
    ab.add_cyl((cx, cy, 0.20),  (cx, cy, 0.62),  8.8,  8.6, 32, M_GRAN, M_COBB, uv_scale=3.5, smooth=False)
    ab.add_cyl((cx, cy, 0.60),  (cx, cy, 1.04),  6.2,  6.0, 32, M_BURG, M_GRAN, uv_scale=3.0, smooth=False)

    # 4 directional granite stair flights (N, S, E, W)
    for ang_deg in (0, 90, 180, 270):
        for step_i, (r_in, r_out, z_hi) in enumerate([(8.4, 9.6, 0.40), (5.8, 7.2, 0.82), (4.6, 5.9, 1.04)]):
            r = math.radians(ang_deg)
            sx = cx + math.sin(r) * (0.5 * (r_in + r_out))
            sy = cy - math.cos(r) * (0.5 * (r_in + r_out))
            ab.add_rot_box(sx, sy, 0.0, z_hi, 2.1, 0.68, ang_deg, M_GRAN, M_GRAN, uv_scale=2.5)

    # Continental Divide Brass & Dark Granite Meridian Strip bisecting the entire plaza (N-S at x = 0)
    ab.add_box(-0.28, 0.28, -9.8, 13.0, 0.19, 0.25, M_BURG, M_BURG)
    ab.add_box(-0.07, 0.07, -9.8, 13.0, 0.24, 0.28, M_GOLD, M_GOLD)
    ab.add_box(-0.07, 0.07, cy - 6.0, cy + 6.0, 1.03, 1.09, M_GOLD, M_GOLD)

    # 3) Dual Trapezoidal Dark Burgundy Ural Granite Plinth Slabs (matching 01_ref_europe_asia_obelisk.jpg!)
    # Left (West) = EUROPE block, Right (East) = ASIA block, with polished vertical central meridian cleft
    # Tapered trapezoid pedestal via custom quads
    z_p0, z_p1 = 1.04, 3.05
    # West slab (x = -3.8..-0.24 at base, -3.3..-0.24 at top)
    for side_sign, u_rect in ((-1, (0.01, 0.49, 0.51, 0.99)), (+1, (0.51, 0.99, 0.51, 0.99))):
        x_in = 0.22 * side_sign
        x_out_b = 3.75 * side_sign
        x_out_t = 3.25 * side_sign
        y_b = 1.35
        y_t = 1.02
        x0b, x1b = min(x_in, x_out_b), max(x_in, x_out_b)
        x0t, x1t = min(x_in, x_out_t), max(x_in, x_out_t)
        # Main stepped trapezoid block
        ab.add_box(x0b, x1b, cy - y_b, cy + y_b, z_p0, z_p0 + 0.55, M_BURG, M_BURG, uv_scale=2.0)
        ab.add_box(x0t, x1t, cy - y_t, cy + y_t, z_p0 + 0.50, z_p1, M_BURG, M_GRAN, uv_scale=2.0)
        # Gold trim molding cap
        ab.add_box(x0t - 0.04, x1t + 0.04, cy - y_t - 0.04, cy + y_t + 0.04, z_p1 - 0.08, z_p1 + 0.04, M_GOLD, M_GOLD)
        # Crisp embossed EVROPA / AZIYA granite plaques on BOTH South (highway-facing) and North faces!
        px = 0.5 * (x0t + x1t)
        ab.add_atlas_panel((px, cy - y_t - 0.03, z_p0 + 1.28), (0, -1, 0), (0, 0, 1), 2.55, 1.32, u_rect, M_ATLAS, M_DARK, thick=0.05)
        ab.add_atlas_panel((px, cy + y_t + 0.03, z_p0 + 1.28), (0, 1, 0),  (0, 0, 1), 2.55, 1.32, u_rect, M_ATLAS, M_DARK, thick=0.05)

    # Central granite meridian stele core between Europe & Asia slabs
    ab.add_box(-0.24, 0.24, cy - 1.15, cy + 1.15, z_p0, z_p1 + 0.32, M_GRAN, M_GOLD, uv_scale=2.0)

    # 4) Iconic Intersecting Steel Meridian Lattice Rings & Twin-Blade Soaring Obelisk Spire (matching 01_ref!)
    ring_c = Vector((cx, cy, 4.95))
    ring_r = 2.85
    n_seg = 28
    # Two tilted intersecting circular steel lattice rings (creating the dramatic globe/meridian silhouette)
    for tilt_deg, yaw_deg in ((28.0, 22.0), (-28.0, -22.0)):
        tr = math.radians(tilt_deg)
        yr = math.radians(yaw_deg)
        ct, st = math.cos(tr), math.sin(tr)
        cyw, syw = math.cos(yr), math.sin(yr)
        def ring_pt(ang, rad):
            lx = rad * math.cos(ang)
            ly = rad * math.sin(ang)
            # Tilt around X, then rotate around Z
            y1 = ly * ct
            z1 = ly * st
            wx = lx * cyw - y1 * syw
            wy = lx * syw + y1 * cyw
            return ring_c + Vector((wx, wy, z1))
        for i in range(n_seg):
            a0 = 2.0 * math.pi * i / n_seg
            a1 = 2.0 * math.pi * (i + 1) / n_seg
            # Outer & inner parallel chord hoops + diagonal truss struts
            p0_out, p1_out = ring_pt(a0, ring_r), ring_pt(a1, ring_r)
            p0_in, p1_in = ring_pt(a0, ring_r - 0.34), ring_pt(a1, ring_r - 0.34)
            ab.add_beam(p0_out, p1_out, 0.09, 0.09, M_STEEL)
            ab.add_beam(p0_in, p1_in, 0.07, 0.07, M_STEEL)
            ab.add_beam(p0_out, p0_in, 0.06, 0.06, M_GOLD if i % 4 == 0 else M_STEEL)
            ab.add_beam(p0_out, p1_in, 0.05, 0.05, M_STEEL)

    # Horizontal equatorial compass band around ring waist
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * (i + 1) / n_seg
        ab.add_beam(
            (cx + 3.05 * math.cos(a0), cy + 3.05 * math.sin(a0), 3.35),
            (cx + 3.05 * math.cos(a1), cy + 3.05 * math.sin(a1), 3.35),
            0.10, 0.14, M_STEEL,
        )

    # Four angled buttress legs anchoring the ring & central obelisk into the granite plinth
    for dx, dy in ((-1.7, -0.7), (1.7, -0.7), (-1.7, 0.7), (1.7, 0.7)):
        ab.add_beam((cx + dx, cy + dy, z_p1), (cx + dx * 0.22, cy + dy * 0.22, 8.6), 0.22, 0.22, M_STEEL)

    # Soaring Twin-Blade Tapered Obelisk Pillar (z = 3.1 .. 18.8 m) with golden central needle
    # West & East curved/swept tapered steel ribs converging sharply toward z = 18.2 m
    blade_levels = [
        (3.1, 1.35, 0.28),
        (5.5, 0.92, 0.24),
        (8.5, 0.56, 0.20),
        (12.0, 0.32, 0.16),
        (15.5, 0.16, 0.12),
        (18.4, 0.05, 0.07),
    ]
    for k in range(len(blade_levels) - 1):
        z0, x0, t0 = blade_levels[k]
        z1, x1, t1 = blade_levels[k + 1]
        ab.add_beam((cx - x0, cy, z0), (cx - x1, cy, z1), t0, t0 * 1.4, M_STEEL)
        ab.add_beam((cx + x0, cy, z0), (cx + x1, cy, z1), t0, t0 * 1.4, M_STEEL)
        # Horizontal tie-bars between the twin obelisk blades
        ab.add_beam((cx - x0, cy, z0), (cx + x0, cy, z0), 0.09, 0.12, M_GOLD)
    # Central gleaming vertical needle shaft + golden sphere & double-headed crest finial at z = 18.4..20.2 m
    ab.add_cyl((cx, cy, 3.1), (cx, cy, 19.6), 0.18, 0.04, 14, M_BURG, M_GOLD)
    ab.add_lathe((cx, cy, 18.2), [(0.0, 0.0), (0.42, 0.35), (0.42, 0.65), (0.0, 1.0)], 16, M_GOLD, smooth=True)
    ab.add_cyl((cx, cy, 19.2), (cx, cy, 20.4), 0.06, 0.015, 10, M_GOLD, M_GOLD)

    # 5) Rear Wrought-Iron Terrace Fence & Heritage Boundary Posts
    for i in range(18):
        a0 = math.radians(-15.0 + i * 11.8)
        a1 = math.radians(-15.0 + (i + 1) * 11.8)
        p0 = (cx + 10.6 * math.cos(a0), cy + 10.6 * math.sin(a0))
        p1 = (cx + 10.6 * math.cos(a1), cy + 10.6 * math.sin(a1))
        ab.add_beam((p0[0], p0[1], 0.22), (p0[0], p0[1], 1.42), 0.09, 0.09, M_STEEL)
        for hz in (0.48, 0.92, 1.36):
            ab.add_beam((p0[0], p0[1], hz), (p1[0], p1[1], hz), 0.05, 0.05, M_STEEL)

    # 6) Authentic Russian GOST Highway Direction Sign (P242 / E22) & Brown Tourist Sign beside P242 Layby!
    # Left/West: Tall blue GOST P242/E22 highway direction board facing South (-Y) toward drivers
    s1_x, s1_y = -13.2, -9.3
    for ox in (-1.35, 1.35):
        ab.add_cyl((s1_x + ox, s1_y, 0.16), (s1_x + ox, s1_y, 5.45), 0.09, 0.08, 12, M_GALV, M_GALV)
        ab.add_box(s1_x + ox - 0.22, s1_x + ox + 0.22, s1_y - 0.22, s1_y + 0.22, 0.16, 0.42, M_GRAN, M_GRAN)
    ab.add_atlas_panel((s1_x, s1_y - 0.08, 3.85), (0, -1, 0), (0, 0, 1), 3.60, 2.75, (0.01, 0.49, 0.01, 0.49), M_ATLAS, M_DARK, thick=0.09)

    # Right/East: Brown GOST 6.11 Tourist Landmark Board facing South (-Y)
    s2_x, s2_y = 12.6, -9.3
    for ox in (-1.15, 1.15):
        ab.add_cyl((s2_x + ox, s2_y, 0.16), (s2_x + ox, s2_y, 4.75), 0.08, 0.075, 12, M_GALV, M_GALV)
        ab.add_box(s2_x + ox - 0.20, s2_x + ox + 0.20, s2_y - 0.20, s2_y + 0.20, 0.16, 0.40, M_GRAN, M_GRAN)
    ab.add_atlas_panel((s2_x, s2_y - 0.08, 3.35), (0, -1, 0), (0, 0, 1), 3.15, 2.35, (0.51, 0.99, 0.01, 0.49), M_ATLAS, M_DARK, thick=0.09)

    # Decorative granite plaza streetlamps (4 around perimeter)
    for lx, ly in ((-8.2, -5.2), (8.2, -5.2), (-8.2, 8.8), (8.2, 8.8)):
        ab.add_cyl((lx, ly, 0.22), (lx, ly, 0.95), 0.22, 0.16, 10, M_BURG, M_BURG)
        ab.add_cyl((lx, ly, 0.95), (lx, ly, 4.65), 0.08, 0.055, 10, M_STEEL, M_STEEL)
        ab.add_lathe((lx, ly, 4.60), [(0.0, 0.0), (0.24, 0.18), (0.24, 0.34), (0.0, 0.50)], 12, M_WHITE, smooth=True)

    return export_asset(ab, mats, "RU_Ural_Europe_Asia_Obelisk", "ru_ural_europe_asia_obelisk", jpeg_q=78)


# ==============================================================================
# 2. YEKATERINBURG ISET TOWER & VYSOTSKY SKYSCRAPER + PLOTINKA EMBANKMENT
# ==============================================================================
def build_yekaterinburg_iset_plotinka():
    clear_scene()
    mats = [
        make_ph_pbr_mat("EKB_GraniteWall",   "sandstone_blocks_04", tint=(0.68, 0.64, 0.60), normal_strength=0.80),  # 0
        make_ph_pbr_mat("EKB_CobbleProm",    "cobblestone_02",      tint=(0.82, 0.80, 0.78), normal_strength=0.75),  # 1
        make_ph_pbr_mat("EKB_AsphaltBridge", "asphalt_02",          tint=(0.86, 0.86, 0.88), normal_strength=0.65),  # 2
        make_ph_pbr_mat("EKB_PlasterWhite",  "painted_plaster_wall",tint=(0.94, 0.93, 0.90), normal_strength=0.45),  # 3
        make_atlas_mat("EKB_GlassAtlas",     "yekaterinburg_atlas.jpg", rough=0.16, metal=0.22),  # 4
        make_solid_mat("EKB_BronzeFin",      (0.46, 0.36, 0.25, 1.0), rough=0.34, metal=0.82),    # 5
        make_solid_mat("EKB_SilverAlum",     (0.76, 0.80, 0.84, 1.0), rough=0.28, metal=0.85),    # 6
        make_solid_mat("EKB_MintRoof",       (0.16, 0.52, 0.44, 1.0), rough=0.46, metal=0.25),    # 7
        make_solid_mat("EKB_RiverWater",     (0.08, 0.20, 0.28, 1.0), rough=0.08, metal=0.15),    # 8
        make_solid_mat("EKB_DarkIron",       (0.14, 0.16, 0.19, 1.0), rough=0.42, metal=0.72),    # 9
        make_solid_mat("EKB_GoldAccent",     (0.86, 0.70, 0.26, 1.0), rough=0.26, metal=0.88),    # 10
        make_solid_mat("EKB_RoadWhite",      (0.92, 0.92, 0.90, 1.0), rough=0.70, metal=0.0),     # 11
    ]
    M_GRAN, M_COBB, M_ASPH, M_PLAS, M_ATLAS, M_BRONZE, M_SILV, M_MINT, M_WATER, M_IRON, M_GOLD, M_WHITE = range(12)

    ab = ArchBuilder()

    # 1) Iset River Basin & Plotinka 1723 Historic Granite Embankment / Dam (1:1 human scale!)
    # Water basin on south/front (y = -46..-14) and upper pond channel (y = -14..26 in middle gap)
    ab.add_box(-64.0, 64.0, -48.0, -14.0, -0.4, 0.25, M_WATER, M_WATER, uv_scale=8.0)
    # Main Plotinka Prospekt Lenina Embankment & Granite Dam Wall (y = -14..38)
    ab.add_box(-64.0, 64.0, -14.0, 38.0, -0.5, 4.2, M_GRAN, M_COBB, uv_scale=4.5)
    # Stepped lower granite waterfront promenade walkway right at water level (y = -19..-14)
    ab.add_box(-64.0, 64.0, -19.5, -14.0, -0.4, 1.45, M_GRAN, M_COBB, uv_scale=4.0)
    # Plotinka iconic 3 arched stone spillway sluice portals carved in center of dam wall!
    for sx in (-12.0, 0.0, 12.0):
        ab.add_box(sx - 3.6, sx + 3.6, -14.4, -13.6, 0.2, 3.3, M_IRON, M_GRAN)
        # Decorative stone voussoir arch frame & spillway waterfall cascade
        ab.add_box(sx - 4.1, sx - 3.4, -14.6, -13.8, 0.2, 3.8, M_GRAN, M_GRAN)
        ab.add_box(sx + 3.4, sx + 4.1, -14.6, -13.8, 0.2, 3.8, M_GRAN, M_GRAN)
        ab.add_box(sx - 4.1, sx + 4.1, -14.6, -13.8, 3.3, 4.1, M_GRAN, M_GRAN)
        ab.add_box(sx - 3.1, sx + 3.1, -19.4, -14.3, 0.26, 0.42, M_WATER, M_WATER)
    # Prospekt Lenina asphalt roadway crossing atop Plotinka dam (y = -11.5..-2.5)
    ab.add_box(-64.0, 64.0, -11.5, -2.5, 4.18, 4.30, M_ASPH, M_ASPH, uv_scale=4.0)
    ab.add_box(-63.5, 63.5, -7.12, -6.88, 4.30, 4.33, M_WHITE, M_WHITE)

    # Ornate Plotinka cast-iron river balustrade & heritage lamp posts along embankment edge (y = -13.8)
    for i in range(25):
        px = -60.0 + i * 5.0
        ab.add_box(px - 0.35, px + 0.35, -14.2, -13.4, 4.2, 5.45, M_GRAN, M_GRAN, uv_scale=2.0)
        if i < 24:
            ab.add_beam((px + 0.35, -13.8, 5.25), (px + 4.65, -13.8, 5.25), 0.12, 0.10, M_IRON)
            ab.add_beam((px + 0.35, -13.8, 4.42), (px + 4.65, -13.8, 4.42), 0.10, 0.08, M_IRON)
            for b in range(1, 5):
                bx = px + b * 1.0
                ab.add_beam((bx, -13.8, 4.42), (bx, -13.8, 5.25), 0.05, 0.05, M_IRON)
        if i % 4 == 0:
            ab.add_cyl((px, -13.8, 5.45), (px, -13.8, 9.2), 0.11, 0.06, 10, M_IRON, M_IRON)
            ab.add_lathe((px, -13.8, 9.1), [(0.0, 0.0), (0.30, 0.22), (0.30, 0.42), (0.0, 0.62)], 10, M_WHITE, smooth=True)

    # Plotinka 1723 bronze heritage monument plaque centered on dam parapet
    ab.add_box(-3.6, 3.6, -15.4, -14.2, 1.45, 4.6, M_GRAN, M_GRAN, uv_scale=2.5)
    ab.add_atlas_panel((0.0, -15.46, 3.05), (0, -1, 0), (0, 0, 1), 5.6, 2.55, (0.51, 0.99, 0.255, 0.49), M_ATLAS, M_IRON, thick=0.08)

    # 2) HERO SKYSCRAPER A: ISET TOWER (West, x = -28, y = 16; true 52-floor cylindrical bronze skyscraper!)
    ix, iy, iz0 = -28.0, 16.0, 4.2
    iset_h = 152.0   # Dramatic soaring cylindrical silhouette proportional to the embankment showcase
    iset_r = 13.8
    # Stepped modern granite & glass architectural podium (3 tiers)
    ab.add_box(ix - 21.0, ix + 21.0, iy - 17.0, iy + 16.0, iz0, iz0 + 8.5, M_GRAN, M_COBB, uv_scale=4.0)
    ab.add_box(ix - 17.5, ix + 17.5, iy - 14.5, iy + 14.5, iz0 + 8.5, iz0 + 14.0, M_BRONZE, M_GRAN, uv_scale=3.5)
    # Illuminated "BASHNYA ISET" podium fascia facing South (-Y)
    ab.add_atlas_panel((ix, iy - 17.08, iz0 + 5.8), (0, -1, 0), (0, 0, 1), 13.5, 4.2, (0.01, 0.49, 0.01, 0.24), M_ATLAS, M_IRON, thick=0.12)

    # Main 24-sided cylindrical curtain wall shaft mapped cleanly to bronze-champagne glass quadrant (u=0..0.5, v=0.5..1.0)
    segs_iset = 24
    bands_iset = 10
    bh = (iset_h - 14.0) / bands_iset
    for b in range(bands_iset):
        zb0 = iz0 + 14.0 + b * bh
        zb1 = zb0 + bh
        r0 = iset_r * (1.0 - 0.018 * (b / bands_iset))
        r1 = iset_r * (1.0 - 0.018 * ((b + 1) / bands_iset))
        for k in range(segs_iset):
            a0 = 2.0 * math.pi * k / segs_iset
            a1 = 2.0 * math.pi * (k + 1) / segs_iset
            p00 = (ix + r0 * math.cos(a0), iy + r0 * math.sin(a0), zb0)
            p10 = (ix + r0 * math.cos(a1), iy + r0 * math.sin(a1), zb0)
            p11 = (ix + r1 * math.cos(a1), iy + r1 * math.sin(a1), zb1)
            p01 = (ix + r1 * math.cos(a0), iy + r1 * math.sin(a0), zb1)
            # Map each panel segment cleanly into top-left Iset glass quadrant (0.01..0.49, 0.51..0.99)
            u0 = 0.01 + ((k % 4) / 4.0) * 0.48
            u1 = 0.01 + (((k % 4) + 1) / 4.0) * 0.48
            ab.add_quad(p00, p10, p11, p01, [(u0, 0.51), (u1, 0.51), (u1, 0.99), (u0, 0.99)], M_ATLAS, smooth=False)

    # Signature Iset Tower 24 vertical champagne-bronze structural ribs rising ABOVE the roof into the open crown!
    crown_h = 11.5
    for k in range(segs_iset):
        a = 2.0 * math.pi * k / segs_iset
        ca, sa = math.cos(a), math.sin(a)
        px0, py0 = ix + (iset_r + 0.35) * ca, iy + (iset_r + 0.35) * sa
        px1, py1 = ix + (iset_r * 0.982 + 0.35) * ca, iy + (iset_r * 0.982 + 0.35) * sa
        ab.add_beam((px0, py0, iz0 + 14.0), (px1, py1, iz0 + iset_h + crown_h), 0.44, 0.85, M_BRONZE)
    # Crown parapet ring & recessed glass penthouse core (matching 02_ref_yekaterinburg_iset_tower.jpg!)
    ab.add_cyl((ix, iy, iz0 + iset_h - 1.0), (ix, iy, iz0 + iset_h + 4.5), iset_r * 0.86, iset_r * 0.86, 20, M_BRONZE, M_IRON)
    for z_ring in (iz0 + iset_h + 1.5, iz0 + iset_h + crown_h - 0.5):
        for k in range(segs_iset):
            a0 = 2.0 * math.pi * k / segs_iset
            a1 = 2.0 * math.pi * (k + 1) / segs_iset
            r_c = iset_r * 0.982 + 0.30
            ab.add_beam(
                (ix + r_c * math.cos(a0), iy + r_c * math.sin(a0), z_ring),
                (ix + r_c * math.cos(a1), iy + r_c * math.sin(a1), z_ring),
                0.55, 0.65, M_GOLD if z_ring > iz0 + iset_h + 5 else M_BRONZE,
            )

    # 3) HERO SKYSCRAPER B: VYSOTSKY BUSINESS CENTER (East, x = 28, y = 16; matching 03c_ref_vysotsky_exterior.jpg!)
    vx, vy, vz0 = 28.0, 16.0, 4.2
    vys_h = 138.0
    vrx, vry = 14.5, 10.6   # Signature sleek elliptical plan!
    # Podium base
    ab.add_box(vx - 19.5, vx + 19.5, vy - 14.5, vy + 14.0, vz0, vz0 + 11.0, M_GRAN, M_SILV, uv_scale=4.0)
    # Iconic silver-white "Vysotsky" illuminated podium sign facing South (-Y)
    ab.add_atlas_panel((vx, vy - 14.58, vz0 + 6.4), (0, -1, 0), (0, 0, 1), 15.0, 5.2, (0.01, 0.49, 0.26, 0.49), M_ATLAS, M_IRON, thick=0.14)

    # Elliptical cool sky-blue reflective glass curtain wall shaft (top-right atlas quadrant: 0.51..0.99, 0.51..0.99)
    segs_v = 24
    bands_v = 10
    bvh = (vys_h - 11.0) / bands_v
    for b in range(bands_v):
        zb0 = vz0 + 11.0 + b * bvh
        zb1 = zb0 + bvh
        is_mech = b in (6, 9)  # Two signature silver louvered mechanical floors visible in 03c_ref!
        for k in range(segs_v):
            a0 = 2.0 * math.pi * k / segs_v
            a1 = 2.0 * math.pi * (k + 1) / segs_v
            p00 = (vx + vrx * math.cos(a0), vy + vry * math.sin(a0), zb0)
            p10 = (vx + vrx * math.cos(a1), vy + vry * math.sin(a1), zb0)
            p11 = (vx + vrx * math.cos(a1), vy + vry * math.sin(a1), zb1)
            p01 = (vx + vrx * math.cos(a0), vy + vry * math.sin(a0), zb1)
            if is_mech:
                ab.add_quad(p00, p10, p11, p01, [(0, 0), (1, 0), (1, 1), (0, 1)], M_SILV, smooth=False)
            else:
                u0 = 0.51 + ((k % 4) / 4.0) * 0.48
                u1 = 0.51 + (((k % 4) + 1) / 4.0) * 0.48
                ab.add_quad(p00, p10, p11, p01, [(u0, 0.51), (u1, 0.51), (u1, 0.99), (u0, 0.99)], M_ATLAS, smooth=False)

    # Twin signature silver-grey chamfered vertical aluminum side wings flanking Vysotsky (matching 03c_ref!)
    for side in (-1, 1):
        ab.add_box(vx + side * (vrx - 0.6) - 1.2, vx + side * (vrx - 0.6) + 1.2, vy - 5.2, vy + 5.2, vz0 + 11.0, vz0 + vys_h + 2.5, M_SILV, M_SILV, uv_scale=4.0)
    # Stepped circular rooftop observation deck drum (52nd floor sky deck!) + spire mast
    ab.add_cyl((vx, vy, vz0 + vys_h), (vx, vy, vz0 + vys_h + 7.2), 10.5, 10.2, 24, M_SILV, M_IRON, rx_scale=1.18, ry_scale=0.86)
    ab.add_cyl((vx, vy, vz0 + vys_h + 7.2), (vx, vy, vz0 + vys_h + 11.5), 6.2, 5.8, 20, M_IRON, M_SILV)
    ab.add_cyl((vx, vy, vz0 + vys_h + 11.5), (vx, vy, vz0 + vys_h + 21.0), 0.35, 0.08, 10, M_SILV, M_SILV)

    # 4) Historic Mint-Teal & White Sevastyanov-Style Neoclassical Riverside Pavilion (Center between towers, x=0, y=14)
    # Echoing the iconic turquoise-roofed historic Ural riverfront architecture in 02_ref_yekaterinburg_iset_tower.jpg!
    ab.add_box(-11.0, 11.0, 4.0, 21.0, 4.2, 6.4, M_GRAN, M_PLAS, uv_scale=3.0)
    ab.add_box(-10.5, 10.5, 4.5, 20.5, 6.4, 16.5, M_PLAS, M_MINT, uv_scale=3.5)
    # Mint-teal & arched white neoclassical facade panels on front (-Y) and side walls
    ab.add_atlas_panel((0.0, 4.44, 11.4), (0, -1, 0), (0, 0, 1), 19.6, 8.8, (0.51, 0.99, 0.01, 0.24), M_ATLAS, M_PLAS, thick=0.08)
    # White neoclassical cornice + corner pilasters + mint-teal hipped roof & central corner belvedere dome!
    ab.add_box(-11.1, 11.1, 4.1, 20.9, 16.3, 17.2, M_PLAS, M_MINT)
    # Sloped turquoise hipped roof
    p_r = [(-11.2, 4.0, 17.2), (11.2, 4.0, 17.2), (11.2, 21.0, 17.2), (-11.2, 21.0, 17.2)]
    p_t = [(-6.5, 8.5, 21.4), (6.5, 8.5, 21.4), (6.5, 16.5, 21.4), (-6.5, 16.5, 21.4)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(p_r[i], p_r[j], p_t[j], p_t[i], [(0, 0), (2, 0), (2, 1), (0, 1)], M_MINT)
    ab.add_quad(p_t[0], p_t[1], p_t[2], p_t[3], [(0, 0), (2, 0), (2, 2), (0, 2)], M_MINT)
    # Iconic Sevastyanov rotunda belvedere cupola with golden finial
    ab.add_cyl((0.0, 6.5, 16.5), (0.0, 6.5, 22.8), 3.4, 3.4, 16, M_PLAS, M_MINT)
    ab.add_lathe((0.0, 6.5, 22.8), [(3.5, 0.0), (3.2, 1.4), (2.2, 2.8), (0.8, 3.8), (0.0, 4.3)], 16, M_MINT, smooth=True)
    ab.add_cyl((0.0, 6.5, 27.0), (0.0, 6.5, 29.5), 0.14, 0.04, 10, M_GOLD, M_GOLD)

    return export_asset(ab, mats, "RU_Yekaterinburg_Iset_Plotinka", "ru_yekaterinburg_iset_plotinka", jpeg_q=78)


# ==============================================================================
# 3. OMSK DORMITION CATHEDRAL (USPENSKY SOBOR) + IRTYSH METRO BRIDGE
# ==============================================================================
def build_omsk_uspensky_metrobridge():
    clear_scene()
    mats = [
        make_ph_pbr_mat("OM_PlasterWhite",   "painted_plaster_wall",tint=(0.95, 0.94, 0.91), normal_strength=0.45),  # 0
        make_ph_pbr_mat("OM_RedBrick",       "brick_wall_001",      tint=(0.78, 0.34, 0.25), normal_strength=0.75),  # 1
        make_ph_pbr_mat("OM_ConcretePier",   "concrete_wall_006",   tint=(0.82, 0.82, 0.80), normal_strength=0.75),  # 2
        make_ph_pbr_mat("OM_AsphaltDeck",    "asphalt_02",          tint=(0.88, 0.88, 0.90), normal_strength=0.65),  # 3
        make_ph_pbr_mat("OM_CobblePlaza",    "cobblestone_02",      tint=(0.88, 0.85, 0.80), normal_strength=0.70),  # 4
        make_ph_pbr_mat("OM_SteelTruss",     "rusty_metal_02",      tint=(0.48, 0.52, 0.56), rough_val=0.45, metal=0.78, normal_strength=0.35, use_rough_map=False),  # 5
        make_atlas_mat("OM_Atlas",           "omsk_atlas.jpg",      rough=0.42, metal=0.10),  # 6
        make_solid_mat("OM_GoldDome",        (0.95, 0.78, 0.24, 1.0), rough=0.14, metal=0.96),  # 7
        make_solid_mat("OM_TealRoof",        (0.09, 0.48, 0.50, 1.0), rough=0.34, metal=0.35),  # 8
        make_solid_mat("OM_RiverWater",      (0.08, 0.18, 0.26, 1.0), rough=0.08, metal=0.15),  # 9
        make_solid_mat("OM_RoadWhite",       (0.94, 0.94, 0.92, 1.0), rough=0.70, metal=0.0),   # 10
        make_solid_mat("OM_RoadYellow",      (0.94, 0.78, 0.14, 1.0), rough=0.65, metal=0.0),   # 11
        make_solid_mat("OM_DarkBack",        (0.16, 0.18, 0.21, 1.0), rough=0.50, metal=0.45),  # 12
    ]
    M_PLAS, M_BRICK, M_CONC, M_ASPH, M_COBB, M_STEEL, M_ATLAS, M_GOLD, M_TEAL, M_WATER, M_WHITE, M_YEL, M_DARK = range(13)

    ab = ArchBuilder()

    # 1) Irtysh River Water Channel & Embankment Ground (River in foreground y = -46..-10, Cathedral Plaza y = -10..34)
    ab.add_box(-64.0, 64.0, -48.0, -10.0, -0.4, 0.25, M_WATER, M_WATER, uv_scale=10.0)
    # Concrete river embankment wall & Sobornaya Square granite/cobble terrace
    ab.add_box(-64.0, 64.0, -10.0, 36.0, -0.4, 2.8, M_CONC, M_COBB, uv_scale=4.5)
    # Approach embankments at East & West ends of Metro Bridge
    ab.add_box(-64.0, -44.0, -46.0, -10.0, -0.4, 9.8, M_CONC, M_CONC, uv_scale=4.0)
    ab.add_box(44.0, 64.0, -46.0, -10.0, -0.4, 9.8, M_CONC, M_CONC, uv_scale=4.0)

    # 2) OMSK DORMITION CATHEDRAL (USPENSKY SOBOR, 1898) — matching 04_ref_omsk_uspensky_cathedral.jpg!
    # Centered at (cx=4.0, cy=14.0, base z=2.8), Bell tower on West side (x=-15.5)
    cx, cy, z0 = 6.0, 14.0, 2.8
    # Stepped white stone sanctuary plinth
    ab.add_box(cx - 26.5, cx + 17.5, cy - 15.5, cy + 15.5, z0, z0 + 1.4, M_CONC, M_COBB, uv_scale=3.0)
    zb = z0 + 1.4

    # Main Cruciform Cathedral Hall (24 m x 24 m x 14.5 m tall) with crisp white plaster + horizontal red-brick bands!
    ab.add_box(cx - 12.0, cx + 12.0, cy - 12.0, cy + 12.0, zb, zb + 14.5, M_PLAS, M_TEAL, uv_scale=3.5)
    # Projecting North, South, East transept gables & triple-bay arched window facades
    ab.add_box(cx - 7.5, cx + 7.5, cy - 14.6, cy + 14.6, zb, zb + 12.8, M_PLAS, M_TEAL, uv_scale=3.5)
    ab.add_box(cx + 11.8, cx + 15.8, cy - 8.2, cy + 8.2, zb, zb + 11.5, M_PLAS, M_TEAL, uv_scale=3.5)  # East apse
    # Red-brick horizontal decorative cornice & frieze stringcourses wrapping sanctuary
    for bz in (zb + 1.8, zb + 8.8, zb + 12.4, zb + 14.1):
        ab.add_box(cx - 12.3, cx + 12.3, cy - 12.3, cy + 12.3, bz, bz + 0.65, M_BRICK, M_BRICK, uv_scale=2.5)
    # Ornate arched diamond-lattice cathedral window facades (top-left of omsk_atlas.jpg: 0.01..0.49, 0.51..0.99)
    ab.add_atlas_panel((cx, cy - 14.66, zb + 6.4), (0, -1, 0), (0, 0, 1), 11.6, 8.6, (0.01, 0.49, 0.51, 0.99), M_ATLAS, M_PLAS, thick=0.06)
    ab.add_atlas_panel((cx, cy + 14.66, zb + 6.4), (0, 1, 0),  (0, 0, 1), 11.6, 8.6, (0.01, 0.49, 0.51, 0.99), M_ATLAS, M_PLAS, thick=0.06)
    ab.add_atlas_panel((cx + 15.86, cy, zb + 5.8), (1, 0, 0),  (0, 0, 1), 11.2, 8.0, (0.01, 0.49, 0.51, 0.99), M_ATLAS, M_PLAS, thick=0.06)
    # South Gabled Entrance Porch with paired red-white columns & teal pyramidal roof (matching 04_ref!)
    ab.add_box(cx - 4.4, cx + 4.4, cy - 18.2, cy - 14.5, zb, zb + 5.6, M_PLAS, M_TEAL, uv_scale=2.5)
    ab.add_box(cx - 4.6, cx + 4.6, cy - 18.4, cy - 14.4, zb + 5.2, zb + 5.8, M_BRICK, M_TEAL)
    ab.add_lathe((cx, cy - 16.4, zb + 5.8), [(3.9, 0.0), (2.2, 2.6), (0.5, 4.8), (0.0, 5.5)], 4, M_TEAL, phase=math.pi / 4.0, smooth=False)
    ab.add_cyl((cx, cy - 16.4, zb + 11.2), (cx, cy - 16.4, zb + 13.0), 0.14, 0.06, 8, M_GOLD, M_GOLD)
    for col_x in (cx - 3.6, cx - 1.2, cx + 1.2, cx + 3.6):
        ab.add_cyl((col_x, cy - 18.0, zb), (col_x, cy - 18.0, zb + 5.2), 0.34, 0.30, 10, M_BRICK, M_PLAS)

    # Tiered Kokoshnik Gable Pediments around central dome base
    for gx, gy in ((cx, cy - 14.0), (cx, cy + 14.0)):
        sign = -1 if gy < cy else 1
        ab.add_tri((gx - 7.5, gy + sign * 0.6, zb + 12.8), (gx + 7.5, gy + sign * 0.6, zb + 12.8), (gx, gy + sign * 0.6, zb + 18.2),
                   [(0, 0), (2, 0), (1, 1)], M_PLAS)
        ab.add_beam((gx - 7.6, gy + sign * 0.7, zb + 12.8), (gx, gy + sign * 0.7, zb + 18.4), 0.55, 0.65, M_TEAL)
        ab.add_beam((gx + 7.6, gy + sign * 0.7, zb + 12.8), (gx, gy + sign * 0.7, zb + 18.4), 0.55, 0.65, M_TEAL)

    # HUGE CENTRAL GOLDEN ONION DOME over tall arched red-brick drum!
    drum_z0 = zb + 14.5
    ab.add_cyl((cx, cy, drum_z0), (cx, cy, drum_z0 + 7.8), 6.2, 6.0, 24, M_BRICK, M_TEAL, uv_scale=2.5)
    # 12 white arched window piers ringing the central red-brick drum
    for k in range(12):
        a = 2.0 * math.pi * k / 12
        px, py = cx + 6.15 * math.cos(a), cy + 6.15 * math.sin(a)
        ab.add_beam((px, py, drum_z0 + 0.8), (px, py, drum_z0 + 6.8), 0.48, 0.45, M_PLAS)
    # Decorative white cornice collar below golden dome
    ab.add_cyl((cx, cy, drum_z0 + 7.4), (cx, cy, drum_z0 + 8.3), 6.45, 6.35, 24, M_PLAS, M_PLAS)
    ab.add_onion_dome((cx, cy), drum_z0 + 8.1, radius=7.1, height=11.4, mat_dome=M_GOLD, mat_cross=M_GOLD, segs=24, cross_h=5.2)

    # FOUR FLANKING TURQUOISE STAR-TILED ONION DOMES (matching 04_ref_omsk_uspensky_cathedral.jpg!)
    turq_uv = (0.51, 0.99, 0.51, 0.99)
    for dx, dy in ((-8.2, -8.2), (8.2, -8.2), (-8.2, 8.2), (8.2, 8.2)):
        fx, fy = cx + dx, cy + dy
        ab.add_cyl((fx, fy, zb + 14.2), (fx, fy, zb + 20.0), 2.55, 2.45, 16, M_BRICK, M_TEAL, uv_scale=2.0)
        ab.add_cyl((fx, fy, zb + 19.6), (fx, fy, zb + 20.3), 2.75, 2.68, 16, M_PLAS, M_PLAS)
        for k in range(8):
            a = 2.0 * math.pi * k / 8
            ab.add_beam((fx + 2.55 * math.cos(a), fy + 2.55 * math.sin(a), zb + 14.8),
                        (fx + 2.55 * math.cos(a), fy + 2.55 * math.sin(a), zb + 19.6), 0.28, 0.28, M_PLAS)
        ab.add_onion_dome((fx, fy), zb + 20.1, radius=3.15, height=5.4, mat_dome=M_ATLAS, mat_cross=M_GOLD, uv_rect=turq_uv, segs=18, cross_h=3.4)

    # SOARING WEST BELL TOWER WITH TURQUOISE OCTAGONAL TENTED SPIRE (SHATYOR) & GOLDEN CUPOLA!
    bx, by = cx - 20.0, cy
    # Refectory hall connecting bell tower to main nave
    ab.add_box(bx + 4.5, cx - 11.8, by - 7.5, by + 7.5, zb, zb + 10.6, M_PLAS, M_TEAL, uv_scale=3.0)
    ab.add_box(bx + 4.5, cx - 11.8, by - 7.7, by + 7.7, zb + 9.8, zb + 10.6, M_BRICK, M_TEAL)
    # Tier 1 base (10.5 x 10.5 x 11.5 m)
    ab.add_box(bx - 5.2, bx + 5.2, by - 5.2, by + 5.2, zb, zb + 11.5, M_PLAS, M_BRICK, uv_scale=3.0)
    for bz in (zb + 1.8, zb + 9.2, zb + 11.0):
        ab.add_box(bx - 5.5, bx + 5.5, by - 5.5, by + 5.5, bz, bz + 0.65, M_BRICK, M_BRICK)
    # Tier 2 patterned octagonal/square shaft (8.4 x 8.4 x 9.5 m)
    ab.add_box(bx - 4.2, bx + 4.2, by - 4.2, by + 4.2, zb + 11.5, zb + 21.0, M_PLAS, M_BRICK, uv_scale=2.5)
    ab.add_atlas_panel((bx, by - 4.26, zb + 16.2), (0, -1, 0), (0, 0, 1), 7.2, 7.6, (0.01, 0.49, 0.51, 0.99), M_ATLAS, M_PLAS, thick=0.05)
    ab.add_atlas_panel((bx - 4.26, by, zb + 16.2), (-1, 0, 0), (0, 0, 1), 7.2, 7.6, (0.01, 0.49, 0.51, 0.99), M_ATLAS, M_PLAS, thick=0.05)
    # Tier 3 open arched belfry (z = 21..29 m) with 8 corner piers & hanging bronze bells inside!
    ab.add_box(bx - 4.4, bx + 4.4, by - 4.4, by + 4.4, zb + 20.6, zb + 21.5, M_BRICK, M_PLAS)
    for px_o, py_o in ((-3.4, -3.4), (3.4, -3.4), (3.4, 3.4), (-3.4, 3.4)):
        ab.add_box(bx + px_o - 0.7, bx + px_o + 0.7, by + py_o - 0.7, by + py_o + 0.7, zb + 21.5, zb + 28.5, M_PLAS, M_BRICK)
    ab.add_box(bx - 4.3, bx + 4.3, by - 4.3, by + 4.3, zb + 28.2, zb + 29.4, M_BRICK, M_PLAS)
    # Sculpted hanging bronze bell visible inside belfry
    ab.add_lathe((bx, by, zb + 23.8), [(1.15, 0.0), (0.95, 0.5), (0.65, 1.5), (0.55, 2.2), (0.0, 2.5)], 14, M_GOLD, smooth=True)
    # Tier 4 iconic turquoise octagonal tented spire (shatyor, z = 29.4..43.2 m) + golden lantern cupola & tall cross!
    ab.add_lathe((bx, by, zb + 29.4), [(4.1, 0.0), (2.7, 5.2), (1.3, 10.6), (0.65, 13.8)], 8, M_ATLAS, uv_rect=turq_uv, uv_rep_u=4.0, uv_rep_v=1.0, smooth=False)
    # 4 white decorative lucarne dormers projecting on the turquoise spire flanks
    for d_ang in (0, 90, 180, 270):
        r = math.radians(d_ang)
        ab.add_rot_box(bx + 2.5 * math.cos(r), by + 2.5 * math.sin(r), zb + 32.0, zb + 35.6, 0.85, 0.85, d_ang, M_PLAS, M_TEAL)
    ab.add_cyl((bx, by, zb + 43.0), (bx, by, zb + 45.2), 0.95, 0.88, 12, M_PLAS, M_PLAS)
    ab.add_onion_dome((bx, by), zb + 45.0, radius=1.45, height=2.9, mat_dome=M_GOLD, mat_cross=M_GOLD, segs=16, cross_h=3.6)

    # Cathedral forecourt heritage sign plaque
    ab.add_box(-16.5, -11.5, -5.5, -4.7, 2.8, 3.3, M_CONC, M_CONC)
    ab.add_atlas_panel((-14.0, -5.56, 4.6), (0, -1, 0), (0, 0, 1), 4.6, 2.2, (0.51, 0.99, 0.01, 0.24), M_ATLAS, M_DARK, thick=0.08)

    # 3) OMSK IRTYSH METRO BRIDGE ("60-LETIYA POBEDY") — matching 05_ref_omsk_metro_bridge.jpg!
    # Double-deck bridge running East-West across Irtysh River at y = -28 (x = -62..+62)
    by_br = -28.0
    # 3 pairs of heavy Siberian twin concrete river piers with upstream pointed icebreakers!
    for px in (-28.0, 0.0, 28.0):
        for py_off in (-5.2, 5.2):
            ab.add_box(px - 2.3, px + 2.3, by_br + py_off - 2.1, by_br + py_off + 2.1, -0.4, 9.6, M_CONC, M_CONC, uv_scale=3.5)
            # Pointed concrete icebreaker prow on south/upstream side
            ab.add_rot_box(px, by_br + py_off - 2.2, -0.4, 4.2, 1.45, 1.45, 45.0, M_CONC, M_CONC, uv_scale=3.0)
        # Heavy pier cap crossbeam linking twin shafts
        ab.add_box(px - 2.7, px + 2.7, by_br - 8.4, by_br + 8.4, 8.8, 10.2, M_CONC, M_CONC, uv_scale=3.5)

    # Lower enclosed Metro Tunnel Deck (z = 10.2..15.8 m) with rhythmic white-silver oval-window fascia (omsk_atlas.jpg bot-left!)
    ab.add_box(-63.0, 63.0, by_br - 6.8, by_br + 6.8, 10.2, 15.6, M_STEEL, M_CONC, uv_scale=4.0)
    # Rhythmic metro fascia segments along BOTH South (-Y) and North (+Y) bridge faces!
    seg_w = 15.5
    for k in range(8):
        sx = -54.25 + k * seg_w
        ab.add_atlas_panel((sx, by_br - 6.88, 12.9), (0, -1, 0), (0, 0, 1), seg_w - 0.1, 5.2, (0.01, 0.49, 0.01, 0.49), M_ATLAS, M_STEEL, thick=0.06)
        ab.add_atlas_panel((sx, by_br + 6.88, 12.9), (0, 1, 0),  (0, 0, 1), seg_w - 0.1, 5.2, (0.01, 0.49, 0.01, 0.49), M_ATLAS, M_STEEL, thick=0.06)
    # Steel under-deck truss chords & diagonal web braces visible beneath lower metro box
    for side in (-1, 1):
        ys = by_br + side * 6.5
        ab.add_beam((-62.0, ys, 9.8), (62.0, ys, 9.8), 0.45, 0.45, M_STEEL)
        for k in range(20):
            x0 = -60.0 + k * 6.0
            ab.add_beam((x0, ys, 9.8), (x0 + 3.0, ys, 15.6), 0.22, 0.22, M_STEEL)
            ab.add_beam((x0 + 3.0, ys, 15.6), (x0 + 6.0, ys, 9.8), 0.22, 0.22, M_STEEL)

    # Upper 4-Lane Highway Roadway Deck (z = 15.6..16.5 m, width 19.6 m overhanging metro tube!)
    ab.add_box(-63.5, 63.5, by_br - 9.8, by_br + 9.8, 15.6, 16.45, M_CONC, M_ASPH, uv_scale=4.5)
    # Russian double-yellow centerline + dashed white lane dividers + outer white edge lines
    ab.add_box(-63.0, 63.0, by_br - 0.26, by_br - 0.10, 16.45, 16.49, M_YEL, M_YEL)
    ab.add_box(-63.0, 63.0, by_br + 0.10, by_br + 0.26, 16.45, 16.49, M_YEL, M_YEL)
    for dy_e in (-8.4, 8.4):
        ab.add_box(-63.0, 63.0, by_br + dy_e - 0.10, by_br + dy_e + 0.10, 16.45, 16.49, M_WHITE, M_WHITE)
    for dash_x in range(-58, 60, 8):
        for dy_l in (-4.2, 4.2):
            ab.add_box(dash_x, dash_x + 3.8, by_br + dy_l - 0.08, by_br + dy_l + 0.08, 16.45, 16.49, M_WHITE, M_WHITE)
    # Outer steel guardrails & rhythmic tall highway bridge lamp masts (matching 05_ref silhouette!)
    for side in (-1, 1):
        yg = by_br + side * 9.55
        ab.add_beam((-63.0, yg, 17.55), (63.0, yg, 17.55), 0.18, 0.14, M_STEEL)
        ab.add_beam((-63.0, yg, 17.05), (63.0, yg, 17.05), 0.14, 0.10, M_STEEL)
        for lx in range(-56, 60, 14):
            ab.add_cyl((lx, yg, 16.45), (lx, yg, 24.2), 0.15, 0.09, 8, M_STEEL, M_STEEL)
            # Swept luminaire arm extending inward over carriageway
            ab.add_beam((lx, yg, 24.0), (lx, yg - side * 2.4, 24.5), 0.12, 0.12, M_STEEL)
            ab.add_box(lx - 0.45, lx + 0.45, yg - side * 2.7 - 0.22, yg - side * 2.7 + 0.22, 24.3, 24.55, M_WHITE, M_STEEL)

    # Prominent Blue GOST "r. IRTYSH / METROMOST" River Sign at West Bridge Approach!
    ab.add_cyl((-46.5, by_br - 10.6, 9.8), (-46.5, by_br - 10.6, 20.6), 0.14, 0.12, 10, M_STEEL, M_STEEL)
    ab.add_cyl((-41.5, by_br - 10.6, 9.8), (-41.5, by_br - 10.6, 20.6), 0.14, 0.12, 10, M_STEEL, M_STEEL)
    ab.add_atlas_panel((-44.0, by_br - 10.72, 19.0), (0, -1, 0), (0, 0, 1), 6.4, 3.0, (0.51, 0.99, 0.26, 0.49), M_ATLAS, M_DARK, thick=0.10)

    return export_asset(ab, mats, "RU_Omsk_Uspensky_MetroBridge", "ru_omsk_uspensky_metrobridge", jpeg_q=78)


# ==============================================================================
# 4. EASTERN EUROPE & RUSSIA REGIONAL AUTHENTICITY KIT (P-44T, KHRUSHCHYOVKA, PO-2,
#    GOST 5.19.1, BLUE P254/M7 + GREEN M11/M12 GANTRIES, SIBERIAN BUS SHELTER, RAIL BARRIER)
# ==============================================================================
def build_eurasia_ru_pl_style_kit():
    clear_scene()
    mats = [
        make_ph_pbr_mat("SK_BrickP44T",      "brick_wall_001",      tint=(0.86, 0.44, 0.28), normal_strength=0.75),  # 0
        make_ph_pbr_mat("SK_PlasterWhite",   "painted_plaster_wall",tint=(0.94, 0.93, 0.90), normal_strength=0.45),  # 1
        make_ph_pbr_mat("SK_ConcretePanel",  "concrete_wall_006",   tint=(0.82, 0.83, 0.81), normal_strength=0.80),  # 2
        make_ph_pbr_mat("SK_GranitePlinth",  "granite_tile_02",     tint=(0.64, 0.65, 0.66), normal_strength=0.75),  # 3
        make_ph_pbr_mat("SK_AsphaltRoad",    "asphalt_02",          tint=(0.88, 0.88, 0.90), normal_strength=0.65),  # 4
        make_ph_pbr_mat("SK_Corrugated",     "corrugated_iron",     tint=(0.42, 0.60, 0.66), rough_val=0.46, metal=0.58, normal_strength=0.85, use_rough_map=False),  # 5
        make_ph_pbr_mat("SK_SteelRail",      "rusty_metal_02",      tint=(0.56, 0.50, 0.46), rough_val=0.48, metal=0.78, normal_strength=0.40, use_rough_map=False),  # 6
        make_atlas_mat("SK_SignsAtlas",      "style_kit_atlas.jpg", rough=0.38, metal=0.06),  # 7
        make_solid_mat("SK_MansardTeal",     (0.24, 0.36, 0.38, 1.0), rough=0.52, metal=0.30),  # 8
        make_solid_mat("SK_GalvSteel",       (0.72, 0.75, 0.78, 1.0), rough=0.34, metal=0.85),  # 9
        make_solid_mat("SK_RoadWhite",       (0.94, 0.94, 0.92, 1.0), rough=0.68, metal=0.0),   # 10
        make_solid_mat("SK_RoadYellow",      (0.95, 0.82, 0.12, 1.0), rough=0.62, metal=0.0),   # 11
        make_solid_mat("SK_DarkFrame",       (0.16, 0.18, 0.21, 1.0), rough=0.50, metal=0.45),  # 12
        make_solid_mat("SK_SignalRed",       (0.94, 0.10, 0.08, 1.0), rough=0.20, metal=0.10, emit_rgba=(1.0, 0.12, 0.06, 1.0), emit_strength=3.2),  # 13
        make_solid_mat("SK_WoodBench",       (0.46, 0.29, 0.16, 1.0), rough=0.78, metal=0.0),   # 14
    ]
    (M_BRICK, M_WHITE_P, M_CONC, M_GRAN, M_ASPH, M_CORR, M_STEEL, M_ATLAS,
     M_MANSARD, M_GALV, M_RWHITE, M_RYEL, M_DARK, M_REDEMIT, M_WOOD) = range(15)

    ab = ArchBuilder()

    # 0) Clean Exhibition Ground Pad & Foreground 2-Lane Russian Street (x = -38..+38, y = -22..+22)
    ab.add_box(-38.0, 38.0, -22.0, 22.0, -0.35, 0.0, M_CONC, M_CONC, uv_scale=6.0)
    # 2-Lane Asphalt Highway Strip along foreground (y = -18..-5.5)
    ab.add_box(-37.5, 37.5, -18.0, -5.5, 0.0, 0.06, M_ASPH, M_ASPH, uv_scale=4.0)
    # Iconic Russian alternating black-and-white painted curbs along roadway edge!
    for i in range(36):
        kx0 = -36.0 + i * 2.0
        ab.add_box(kx0, kx0 + 1.98, -5.55, -5.25, 0.02, 0.22, M_RWHITE if i % 2 == 0 else M_DARK, M_RWHITE if i % 2 == 0 else M_DARK)
    # Dashed centerline & Russian white-and-yellow GOST zebra crosswalk at x = -11..-6!
    for dx in range(-35, 34, 6):
        if -12 <= dx <= -4:
            continue
        ab.add_box(dx, dx + 2.8, -11.85, -11.65, 0.06, 0.09, M_RWHITE, M_RWHITE)
    for zi in range(11):
        zy0 = -17.4 + zi * 1.08
        ab.add_box(-10.8, -6.4, zy0, zy0 + 0.56, 0.06, 0.09, M_RWHITE if zi % 2 == 0 else M_RYEL, M_RWHITE if zi % 2 == 0 else M_RYEL)

    # ------------------------------------------------------------------
    # ARCHETYPE 1: P-44T 10-STORY PANEL APARTMENT BUILDING (Back-Left: x=-22, y=12)
    # Matching 06_ref_p44t_panel_building.jpg!
    # ------------------------------------------------------------------
    px, py = -22.0, 12.0
    pw, pd = 22.0, 12.4
    p_floors = 10
    fh = 2.95
    ph = 2.6 + p_floors * fh   # 32.1 m
    # Rusticated grey stone-patterned ground plinth
    ab.add_box(px - pw * 0.5, px + pw * 0.5, py - pd * 0.5, py + pd * 0.5, 0.0, 2.8, M_GRAN, M_GRAN, uv_scale=3.0)
    # Warm terracotta-orange brick precast tower body
    ab.add_box(px - pw * 0.5, px + pw * 0.5, py - pd * 0.5, py + pd * 0.5, 2.8, ph, M_BRICK, M_MANSARD, uv_scale=3.8)
    # Two iconic full-height WHITE chamfered bay-window erkers on South (-Y) front!
    for ex in (px - 6.2, px + 6.2):
        # Trapezoidal projecting white erker shaft (matching 06_ref!)
        ab.add_box(ex - 2.3, ex + 2.3, py - pd * 0.5 - 1.55, py - pd * 0.5 + 0.1, 2.8, ph + 0.2, M_WHITE_P, M_MANSARD, uv_scale=3.0)
        # Side chamfer buttresses
        ab.add_rot_box(ex - 2.15, py - pd * 0.5 - 0.85, 2.8, ph, 0.85, 0.85, 45.0, M_WHITE_P, M_MANSARD, uv_scale=2.5)
        ab.add_rot_box(ex + 2.15, py - pd * 0.5 - 0.85, 2.8, ph, 0.85, 0.85, 45.0, M_WHITE_P, M_MANSARD, uv_scale=2.5)
        # Windows on every floor of white erker
        for fl in range(p_floors):
            wz = 3.2 + fl * fh + 1.35
            ab.add_atlas_panel((ex, py - pd * 0.5 - 1.58, wz), (0, -1, 0), (0, 0, 1), 3.6, 1.85, (0.51, 0.99, 0.01, 0.24), M_ATLAS, M_DARK, thick=0.04)
    # Central glazed loggia balconies & brick facade windows
    for fl in range(p_floors):
        wz = 3.2 + fl * fh + 1.35
        ab.add_box(px - 2.4, px + 2.4, py - pd * 0.5 - 0.9, py - pd * 0.5 + 0.1, wz - 1.1, wz - 0.15, M_WHITE_P, M_WHITE_P)
        ab.add_atlas_panel((px, py - pd * 0.5 - 0.92, wz + 0.32), (0, -1, 0), (0, 0, 1), 4.4, 1.45, (0.51, 0.99, 0.26, 0.49), M_ATLAS, M_DARK, thick=0.04)
        # Side facade windows
        ab.add_atlas_panel((px - pw * 0.5 - 0.04, py, wz), (-1, 0, 0), (0, 0, 1), 7.6, 1.75, (0.51, 0.99, 0.01, 0.24), M_ATLAS, M_DARK, thick=0.04)
        ab.add_atlas_panel((px + pw * 0.5 + 0.04, py, wz), (1, 0, 0),  (0, 0, 1), 7.6, 1.75, (0.51, 0.99, 0.26, 0.49), M_ATLAS, M_DARK, thick=0.04)
    # Signature P-44T pitched slate-teal mansard crown roof + elevator penthouse
    ab.add_box(px - pw * 0.5 - 0.35, px + pw * 0.5 + 0.35, py - pd * 0.5 - 0.35, py + pd * 0.5 + 0.35, ph - 0.2, ph + 0.3, M_WHITE_P, M_MANSARD)
    r_b = [(px - pw * 0.5 - 0.2, py - pd * 0.5 - 0.2, ph + 0.3), (px + pw * 0.5 + 0.2, py - pd * 0.5 - 0.2, ph + 0.3),
           (px + pw * 0.5 + 0.2, py + pd * 0.5 + 0.2, ph + 0.3), (px - pw * 0.5 - 0.2, py + pd * 0.5 + 0.2, ph + 0.3)]
    r_t = [(px - pw * 0.5 + 1.4, py - pd * 0.5 + 1.4, ph + 2.8), (px + pw * 0.5 - 1.4, py - pd * 0.5 + 1.4, ph + 2.8),
           (px + pw * 0.5 - 1.4, py + pd * 0.5 - 1.4, ph + 2.8), (px - pw * 0.5 + 1.4, py + pd * 0.5 - 1.4, ph + 2.8)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_quad(r_b[i], r_b[j], r_t[j], r_t[i], [(0, 0), (2, 0), (2, 1), (0, 1)], M_MANSARD)
    ab.add_quad(r_t[0], r_t[1], r_t[2], r_t[3], [(0, 0), (2, 0), (2, 2), (0, 2)], M_CONC)
    ab.add_box(px - 2.6, px + 2.6, py - 2.2, py + 2.2, ph + 2.7, ph + 5.2, M_WHITE_P, M_MANSARD)

    # ------------------------------------------------------------------
    # ARCHETYPE 2: KHRUSHCHYOVKA 5-STORY PANEL APARTMENT BLOCK (Back-Right: x=17, y=12)
    # Matching 07_ref_khrushchyovka_5story.jpg!
    # ------------------------------------------------------------------
    kx, ky = 17.5, 12.0
    kw, kd = 26.0, 11.4
    k_floors = 5
    kfh = 2.85
    kh = 1.2 + k_floors * kfh   # 15.45 m
    ab.add_box(kx - kw * 0.5, kx + kw * 0.5, ky - kd * 0.5, ky + kd * 0.5, 0.0, 1.3, M_GRAN, M_CONC, uv_scale=3.0)
    ab.add_box(kx - kw * 0.5, kx + kw * 0.5, ky - kd * 0.5, ky + kd * 0.5, 1.3, kh, M_CONC, M_CONC, uv_scale=3.5)
    # Crisp dark recessed precast concrete panel seam lines (horizontal floor joints + vertical slab joints!)
    for fl in range(1, k_floors + 1):
        sz = 1.3 + fl * kfh
        ab.add_box(kx - kw * 0.5 - 0.04, kx + kw * 0.5 + 0.04, ky - kd * 0.5 - 0.04, ky + kd * 0.5 + 0.04, sz - 0.05, sz + 0.05, M_DARK, M_DARK)
    for col_x in range(-12, 14, 4):
        ab.add_box(kx + col_x - 0.04, kx + col_x + 0.04, ky - kd * 0.5 - 0.04, ky + kd * 0.5 + 0.04, 1.3, kh, M_DARK, M_DARK)
    # 5 stories of Russian 3-pane windows + alternating projecting Soviet balconies!
    for fl in range(k_floors):
        wz = 1.3 + fl * kfh + 1.45
        for bi, ox in enumerate((-9.5, -5.2, 5.2, 9.5)):
            ab.add_atlas_panel((kx + ox, ky - kd * 0.5 - 0.05, wz), (0, -1, 0), (0, 0, 1), 3.1, 1.65, (0.51, 0.99, 0.01, 0.24), M_ATLAS, M_DARK, thick=0.04)
            # Projecting Soviet cantilevered concrete balcony on floors 2..5
            if fl >= 1 and bi in (0, 2, 3):
                by0 = ky - kd * 0.5 - 1.15
                ab.add_box(kx + ox - 1.65, kx + ox + 1.65, by0, ky - kd * 0.5, wz - 1.05, wz - 0.90, M_CONC, M_CONC)
                # Balcony railing or corrugated glazing enclosure
                if (fl + bi) % 2 == 0:
                    ab.add_box(kx + ox - 1.65, kx + ox + 1.65, by0, by0 + 0.08, wz - 0.90, wz + 0.05, M_CORR, M_DARK)
                else:
                    ab.add_beam((kx + ox - 1.62, by0 + 0.04, wz + 0.05), (kx + ox + 1.62, by0 + 0.04, wz + 0.05), 0.06, 0.06, M_DARK)
                    for rb in (-1.55, -0.8, 0.0, 0.8, 1.55):
                        ab.add_beam((kx + ox + rb, by0 + 0.04, wz - 0.90), (kx + ox + rb, by0 + 0.04, wz + 0.05), 0.04, 0.04, M_DARK)
        # Side gable windows (2 columns matching 07_ref!)
        for sy_o in (-2.6, 2.6):
            ab.add_atlas_panel((kx + kw * 0.5 + 0.05, ky + sy_o, wz), (1, 0, 0), (0, 0, 1), 2.3, 1.55, (0.51, 0.99, 0.26, 0.49), M_ATLAS, M_DARK, thick=0.04)
    # Central Soviet entrance vestibule (pod'ezd), concrete visor canopy (kozyryok), and vertical stairwell glass!
    ab.add_box(kx - 1.8, kx + 1.8, ky - kd * 0.5 - 1.8, ky - kd * 0.5, 0.0, 2.9, M_CONC, M_CONC)
    ab.add_box(kx - 2.1, kx + 2.1, ky - kd * 0.5 - 2.3, ky - kd * 0.5, 2.85, 3.08, M_CONC, M_CONC)
    ab.add_box(kx - 0.9, kx + 0.9, ky - kd * 0.5 - 1.84, ky - kd * 0.5 - 1.72, 0.0, 2.3, M_DARK, M_DARK)
    ab.add_atlas_panel((kx, ky - kd * 0.5 - 0.06, 9.0), (0, -1, 0), (0, 0, 1), 2.4, 11.2, (0.51, 0.99, 0.01, 0.49), M_ATLAS, M_DARK, thick=0.05)
    # Flat parapet rim + Soviet roof brick ventilation shafts
    ab.add_box(kx - kw * 0.5 - 0.25, kx + kw * 0.5 + 0.25, ky - kd * 0.5 - 0.25, ky + kd * 0.5 + 0.25, kh - 0.1, kh + 0.45, M_CONC, M_DARK)
    for vx_o in (-7.0, 0.0, 7.0):
        ab.add_box(kx + vx_o - 0.85, kx + vx_o + 0.85, ky - 0.7, ky + 0.7, kh + 0.4, kh + 2.1, M_BRICK, M_CONC)

    # ------------------------------------------------------------------
    # ARCHETYPE 3: ICONIC PO-2 DIAMOND-PATTERNED CONCRETE FENCE (Mid-Left: x=-34..-19, y=-2.8)
    # Matching 08_ref_po2_concrete_fence.jpg — true 3D sculpted 4x5 faceted diamond bosses!
    # ------------------------------------------------------------------
    fy = -2.8
    bay_w = 2.65
    for bay in range(5):
        bx0 = -34.5 + bay * bay_w
        bx1 = bx0 + bay_w - 0.08
        # Heavy precast concrete footing "stakan" shoe at every post joint
        ab.add_box(bx0 - 0.28, bx0 + 0.28, fy - 0.48, fy + 0.48, 0.0, 0.46, M_GRAN, M_CONC, uv_scale=1.5)
        # Main concrete panel slab + outer raised perimeter frame ribs
        ab.add_box(bx0, bx1, fy - 0.11, fy + 0.11, 0.35, 2.85, M_CONC, M_CONC, uv_scale=2.2)
        ab.add_box(bx0 - 0.02, bx1 + 0.02, fy - 0.16, fy + 0.16, 2.74, 2.92, M_CONC, M_CONC, uv_scale=1.8)
        ab.add_box(bx0 - 0.02, bx1 + 0.02, fy - 0.16, fy + 0.16, 0.32, 0.48, M_CONC, M_CONC, uv_scale=1.8)
        ab.add_box(bx0 - 0.04, bx0 + 0.10, fy - 0.16, fy + 0.16, 0.32, 2.92, M_CONC, M_CONC, uv_scale=1.8)
        ab.add_box(bx1 - 0.10, bx1 + 0.04, fy - 0.16, fy + 0.16, 0.32, 2.92, M_CONC, M_CONC, uv_scale=1.8)
        # True 3D 4 rows x 5 cols of Boris Lakhman's PO-2 truncated-pyramid bosses on front (-Y) face!
        inner_w = (bx1 - bx0) - 0.24
        inner_h = 2.24
        cw, ch = inner_w / 5.0, inner_h / 4.0
        for row in range(4):
            for col in range(5):
                cx_b = bx0 + 0.12 + (col + 0.5) * cw
                cz_b = 0.50 + (row + 0.5) * ch
                hw0, hh0 = cw * 0.46, ch * 0.46
                hw1, hh1 = cw * 0.22, ch * 0.22
                y_base = fy - 0.11
                y_tip = fy - 0.24
                b_pts = [(cx_b - hw0, y_base, cz_b - hh0), (cx_b + hw0, y_base, cz_b - hh0),
                         (cx_b + hw0, y_base, cz_b + hh0), (cx_b - hw0, y_base, cz_b + hh0)]
                t_pts = [(cx_b - hw1, y_tip, cz_b - hh1), (cx_b + hw1, y_tip, cz_b - hh1),
                         (cx_b + hw1, y_tip, cz_b + hh1), (cx_b - hw1, y_tip, cz_b + hh1)]
                for s in range(4):
                    s2 = (s + 1) % 4
                    ab.add_quad(b_pts[s], b_pts[s2], t_pts[s2], t_pts[s], [(0, 0), (0.3, 0), (0.25, 0.25), (0.05, 0.25)], M_CONC)
                ab.add_quad(t_pts[0], t_pts[1], t_pts[2], t_pts[3], [(0.1, 0.1), (0.3, 0.1), (0.3, 0.3), (0.1, 0.3)], M_CONC)
    # Final end stakan footing
    ab.add_box(-34.5 + 5 * bay_w - 0.28, -34.5 + 5 * bay_w + 0.28, fy - 0.48, fy + 0.48, 0.0, 0.46, M_GRAN, M_CONC)

    # ------------------------------------------------------------------
    # ARCHETYPE 4: DUAL RUSSIAN GOST OVERHEAD HIGHWAY GANTRY PORTAL
    # Carrying BOTH Blue M7/P254 Federal Board AND Green M11/M12 Expressway Board!
    # Spanning across foreground highway at x = -22..+2, y = -11.75 (facing -Y and -X!)
    # ------------------------------------------------------------------
    gx_c, gy_c = -1.5, -11.75
    g_span_x = 18.0
    g_h = 8.4
    # Twin galvanized 3D lattice portal towers standing on concrete crash plinths on North & South sides?
    # Wait: highway runs East-West, so let's span the gantry cleanly along X (facing South -Y so camera sees BOTH boards!)
    # Put portal legs at x = -11.5 and x = +8.5 along y = -4.2 (straddling the showcase street apron!)
    gx0, gx1, gy_g = -14.5, 4.5, -4.4
    for gx in (gx0, gx1):
        ab.add_box(gx - 0.55, gx + 0.55, gy_g - 0.65, gy_g + 0.65, 0.0, 0.75, M_CONC, M_CONC)
        for dy in (-0.38, 0.38):
            ab.add_cyl((gx, gy_g + dy, 0.70), (gx, gy_g + dy, g_h), 0.13, 0.11, 10, M_GALV, M_GALV)
        for hz in range(1, 8):
            ab.add_beam((gx, gy_g - 0.38, hz), (gx, gy_g + 0.38, hz + 0.9), 0.07, 0.07, M_GALV)
            ab.add_beam((gx, gy_g + 0.38, hz), (gx, gy_g - 0.38, hz + 0.9), 0.07, 0.07, M_GALV)
    # Overhead 3D space-truss girder spanning gx0..gx1 at z = 6.9..8.1 m
    for dz in (6.9, 8.1):
        for dy in (-0.38, 0.38):
            ab.add_beam((gx0, gy_g + dy, dz), (gx1, gy_g + dy, dz), 0.14, 0.14, M_GALV)
    for sx in range(int(gx0), int(gx1), 1):
        ab.add_beam((sx, gy_g - 0.38, 6.9), (sx + 1, gy_g - 0.38, 8.1), 0.07, 0.07, M_GALV)
        ab.add_beam((sx, gy_g + 0.38, 6.9), (sx + 1, gy_g + 0.38, 8.1), 0.07, 0.07, M_GALV)
        ab.add_beam((sx, gy_g - 0.38, 8.1), (sx, gy_g + 0.38, 8.1), 0.07, 0.07, M_GALV)
    # Left Gantry Board: BLUE Federal Highway M7 / P254 / E30 (top-left of style_kit_atlas.jpg!)
    ab.add_atlas_panel((gx0 + 5.0, gy_g - 0.46, 7.5), (0, -1, 0), (0, 0, 1), 7.4, 3.85, (0.01, 0.49, 0.51, 0.99), M_ATLAS, M_DARK, thick=0.12)
    # Right Gantry Board: GREEN Expressway M11 / M12 VOSTOK (top-right of style_kit_atlas.jpg!)
    ab.add_atlas_panel((gx1 - 5.0, gy_g - 0.46, 7.5), (0, -1, 0), (0, 0, 1), 7.4, 3.85, (0.51, 0.99, 0.51, 0.99), M_ATLAS, M_DARK, thick=0.12)

    # ------------------------------------------------------------------
    # ARCHETYPE 5: RUSSIAN GOST YELLOW-FRAMED 5.19.1 CROSSWALK SIGN (Foreground Left: x=-12.5, y=-5.1)
    # ------------------------------------------------------------------
    cw_x, cw_y = -12.6, -5.05
    ab.add_box(cw_x - 0.25, cw_x + 0.25, cw_y - 0.25, cw_y + 0.25, 0.0, 0.28, M_CONC, M_CONC)
    ab.add_cyl((cw_x, cw_y, 0.25), (cw_x, cw_y, 3.85), 0.06, 0.055, 10, M_GALV, M_GALV)
    ab.add_atlas_panel((cw_x, cw_y - 0.08, 3.15), (0, -1, 0), (0, 0, 1), 1.38, 1.38, (0.005, 0.245, 0.255, 0.495), M_ATLAS, M_DARK, thick=0.06)

    # ------------------------------------------------------------------
    # ARCHETYPE 6: SIBERIAN HIGHWAY BUS SHELTER (Mid-Right: x=12.5, y=-3.2)
    # Concrete base, corrugated steel pavilion, wooden waiting bench, GOST 5.16 bus sign!
    # ------------------------------------------------------------------
    bs_x, bs_y = 12.5, -2.6
    ab.add_box(bs_x - 3.3, bs_x + 3.3, bs_y - 1.6, bs_y + 1.5, 0.0, 0.22, M_CONC, M_CONC, uv_scale=2.0)
    # Rear & side corrugated metal walls
    ab.add_box(bs_x - 3.0, bs_x + 3.0, bs_y + 1.15, bs_y + 1.32, 0.22, 2.85, M_CORR, M_CORR, uv_scale=2.2)
    ab.add_box(bs_x - 3.05, bs_x - 2.90, bs_y - 1.1, bs_y + 1.32, 0.22, 2.95, M_CORR, M_CORR, uv_scale=2.2)
    ab.add_box(bs_x + 2.90, bs_x + 3.05, bs_y - 1.1, bs_y + 1.32, 0.22, 2.95, M_CORR, M_CORR, uv_scale=2.2)
    # Galvanized steel corner posts & cantilevered sloped corrugated roof
    for px_s in (bs_x - 2.95, bs_x + 2.95):
        ab.add_cyl((px_s, bs_y - 1.15, 0.22), (px_s, bs_y - 1.15, 3.08), 0.065, 0.065, 8, M_GALV, M_GALV)
    # Sloped canopy roof (higher in front for headroom & Siberian snow shedding to rear!)
    ab.add_quad((bs_x - 3.35, bs_y - 1.65, 3.12), (bs_x + 3.35, bs_y - 1.65, 3.12),
                (bs_x + 3.35, bs_y + 1.60, 2.75), (bs_x - 3.35, bs_y + 1.60, 2.75), [(0, 0), (3, 0), (3, 1.5), (0, 1.5)], M_CORR)
    ab.add_box(bs_x - 3.35, bs_x + 3.35, bs_y - 1.68, bs_y - 1.50, 2.96, 3.16, M_DARK, M_CORR)
    # Timber waiting bench inside shelter
    ab.add_box(bs_x - 2.4, bs_x + 2.4, bs_y + 0.45, bs_y + 1.05, 0.62, 0.72, M_WOOD, M_WOOD)
    ab.add_box(bs_x - 2.4, bs_x + 2.4, bs_y + 0.96, bs_y + 1.08, 0.72, 1.22, M_WOOD, M_WOOD)
    for lx in (bs_x - 2.1, bs_x, bs_x + 2.1):
        ab.add_box(lx - 0.06, lx + 0.06, bs_y + 0.50, bs_y + 1.02, 0.22, 0.64, M_DARK, M_DARK)
    # Blue GOST 5.16 Bus Stop Sign & Siberian Route Board mounted on pole at shelter corner!
    ab.add_cyl((bs_x - 3.6, bs_y - 1.5, 0.0), (bs_x - 3.6, bs_y - 1.5, 3.75), 0.055, 0.05, 10, M_GALV, M_GALV)
    ab.add_atlas_panel((bs_x - 3.6, bs_y - 1.58, 3.05), (0, -1, 0), (0, 0, 1), 1.32, 1.32, (0.255, 0.495, 0.255, 0.495), M_ATLAS, M_DARK, thick=0.06)

    # ------------------------------------------------------------------
    # ARCHETYPE 7: CLASSIC RED-WHITE RUSSIAN RAIL LEVEL-CROSSING BARRIER (Shlagbaum)
    # Foreground Right: Broad-gauge 1520 mm track crossing highway at x = 23.5, y = -20..+2
    # ------------------------------------------------------------------
    rx = 24.0
    # Raised crushed-stone railway ballast & timber sleepers
    ab.add_box(rx - 2.0, rx + 2.0, -20.5, 2.5, 0.0, 0.14, M_GRAN, M_GRAN, uv_scale=2.0)
    for sy in range(-20, 3):
        ab.add_box(rx - 1.35, rx + 1.35, sy - 0.13, sy + 0.13, 0.12, 0.20, M_WOOD, M_WOOD)
    # Dual 1520 mm broad-gauge steel rails!
    for ro in (-0.76, 0.76):
        ab.add_box(rx + ro - 0.055, rx + ro + 0.055, -20.5, 2.5, 0.18, 0.34, M_STEEL, M_GALV)
    # Barrier motorized drive cabinet (Shlagbaum pedestal on west side of track at x=20.4, y=-5.0)
    sh_x, sh_y = 20.4, -5.0
    ab.add_box(sh_x - 0.45, sh_x + 0.45, sh_y - 0.45, sh_y + 0.45, 0.0, 0.35, M_CONC, M_CONC)
    ab.add_box(sh_x - 0.32, sh_x + 0.32, sh_y - 0.28, sh_y + 0.28, 0.35, 1.65, M_GALV, M_DARK)
    # Pivot housing & heavy rear counterweight
    ab.add_cyl((sh_x, sh_y, 1.35), (sh_x, sh_y - 0.38, 1.35), 0.18, 0.18, 12, M_DARK, M_DARK)
    ab.add_box(sh_x - 1.55, sh_x - 0.25, sh_y - 0.45, sh_y - 0.22, 1.18, 1.52, M_DARK, M_DARK)
    # Long red-white diagonally striped barrier boom arm spanning across road/track (slightly angled at 18 deg for crisp silhouette!)
    boom_len = 6.8
    ab.add_atlas_panel((sh_x + boom_len * 0.5, sh_y - 0.35, 1.38), (0, -1, 0), (0, 0, 1), boom_len, 0.26, (0.01, 0.49, 0.135, 0.245), M_ATLAS, M_RWHITE, thick=0.08)
    # Classic Russian red-white hanging safety fringe skirt underneath barrier boom
    for fx in range(1, 7):
        ab.add_beam((sh_x + fx * 0.95, sh_y - 0.35, 0.52), (sh_x + fx * 0.95, sh_y - 0.35, 1.26), 0.035, 0.035, M_RWHITE)
    ab.add_beam((sh_x + 0.85, sh_y - 0.35, 0.52), (sh_x + 5.85, sh_y - 0.35, 0.52), 0.04, 0.04, M_REDEMIT)

    # Tall striped Russian Railway Crossing Semaphore Mast + Twin Glowing Red Lamps + GOST 1.3.2 St. Andrew's Cross!
    sm_x, sm_y = 20.4, -3.5
    ab.add_box(sm_x - 0.35, sm_x + 0.35, sm_y - 0.35, sm_y + 0.35, 0.0, 0.40, M_CONC, M_CONC)
    # Black-white banded vertical mast
    for m_i in range(9):
        mz0 = 0.40 + m_i * 0.48
        ab.add_cyl((sm_x, sm_y, mz0), (sm_x, sm_y, mz0 + 0.48), 0.085, 0.085, 10, M_RWHITE if m_i % 2 == 0 else M_DARK, M_DARK)
    # Twin hooded red railway warning lanterns (z = 2.95 m)
    ab.add_box(sm_x - 0.85, sm_x + 0.85, sm_y - 0.12, sm_y + 0.12, 2.86, 3.04, M_DARK, M_DARK)
    for lx_o in (-0.62, 0.62):
        ab.add_cyl((sm_x + lx_o, sm_y + 0.05, 2.95), (sm_x + lx_o, sm_y - 0.25, 2.95), 0.26, 0.26, 14, M_DARK, M_DARK)
        ab.add_cyl((sm_x + lx_o, sm_y - 0.22, 2.95), (sm_x + lx_o, sm_y - 0.29, 2.95), 0.19, 0.19, 14, M_REDEMIT, M_REDEMIT)
    # Iconic 3D GOST 1.3.2 Red-White St. Andrew's Cross mounted atop mast (z = 4.1 m)
    ab.add_atlas_panel((sm_x, sm_y - 0.14, 4.10), (0, -1, 0), (0, 0, 1), 1.85, 0.82, (0.01, 0.49, 0.01, 0.12), M_ATLAS, M_DARK, thick=0.06)

    return export_asset(ab, mats, "Eurasia_RU_PL_Style_Kit", "eurasia_ru_pl_style_kit", jpeg_q=78)


def main():
    print("=== Building 4 DriveSim 3.0.0 Ural & Western Siberia Photorealistic PBR Assets ===")
    r1 = build_europe_asia_obelisk()
    r2 = build_yekaterinburg_iset_plotinka()
    r3 = build_omsk_uspensky_metrobridge()
    r4 = build_eurasia_ru_pl_style_kit()
    print("=== ALL 4 GLBs EXPORTED ===")
    for name, (tris, mb) in (
        ("ru_ural_europe_asia_obelisk.glb", r1),
        ("ru_yekaterinburg_iset_plotinka.glb", r2),
        ("ru_omsk_uspensky_metrobridge.glb", r3),
        ("eurasia_ru_pl_style_kit.glb", r4),
    ):
        status = "OK" if mb <= 3.45 else "OVER_BUDGET!"
        print(f"  {name:38s} | {tris:6d} tris | {mb:5.2f} MB | {status}")


if __name__ == "__main__":
    main()
