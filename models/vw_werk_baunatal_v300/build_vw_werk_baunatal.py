# -*- coding: utf-8 -*-
"""
Modular 7-GLB 3D Architectural Builder for Volkswagen Werk Kassel (Baunatal)
at Dr.-Rudolf-Leiding-Platz 1, 34225 Baunatal.

Exports 7 compact, streaming-safe GLBs (each <= 3.2 MB, baseline JPEG/PNG only,
zero WebP, zero Draco) directly into docs/game_assets/landmarks/:
  1. vw_werk_tor1_verwaltung.glb      (Nordrandbau 4-story red-brick admin, Tor 1 portal
                                       bridge, 3D VOLKSWAGEN + VW roof signs, white annex,
                                       oval pond, concrete pedestrian skybridge over L3311)
  2. vw_werk_halls_west.glb           (Halle 1 145,142 m2 sawtooth mega-hall, West Facade
                                       with charcoal/orange stair towers, 28.1 m spine tower,
                                       western rail loading sheds & HI-CUBE freight cars)
  3. vw_werk_halls_center.glb         (Halle 2 & Halle 3 sawtooth mega-halls, 21.5 m high-bay
                                       spines, cross-hall conveyor bridges, Suedstrasse docks)
  4. vw_werk_halls_east_a49.glb       (Halle 4 sawtooth mega-hall, SE rooftop PV solar array,
                                       A49 Autobahn facade with giant VW medallion & banner)
  5. vw_werk_halls_east_otc.glb       (VW Original Teile Center OTC 1 east of A49 on 30 deg
                                       axis, two 35.5 m high-bay silos, red loading canopy,
                                       white skylight-grid halls & eastern rooftop solar array)
  6. vw_werk_kraftwerk_rail.glb       (Red-brick VW-Kraftwerk with 2x3 cooling fan bank,
                                       white annex, twin 72/64 m smokestacks, 3 mint tanks,
                                       steam pipe bridges, central rail yard & Halle 6 Giesserei
                                       with 18.8 m ridge monitors + 52 m foundry smokestack)
  7. vw_werk_parkhaus_streetscape.glb (Halle 15 SW halls, multi-story concrete Parkhaus,
                                       Parkplatz Nord 1 lighting, Tor 2/3 gatehouses, NW transit
                                       shelter, perimeter fences, European trees & hedges)

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from vw_werk_common import (
    ANCHORS, MAIN_UX, MAIN_UZ, MAIN_VX, MAIN_VZ,
    main_wxz, otc_wxz, terrain_h, min_max_terrain_uv, ensure_textures,
    LocalFrame, make_shared_materials, make_pbr_mat, export_modular_glb, uv_frame_vecs,
    add_uv_box, add_sign_plate, add_3d_vw_medallion, add_3d_rooftop_volkswagen,
    add_sawtooth_hall, add_flat_hall, add_brick_admin_wing, add_loading_dock_row,
    add_semi_trailer, add_freight_railcar, add_smokestack, add_storage_tank,
    add_deciduous_tree, add_streetlamp, clear_scene, ArchBuilder,
    M_BRICK, M_TRAP_L, M_TRAP_D, M_TRAP_W, M_ROOF_S, M_ROOF_W, M_ROOF_F, M_ROOF_OTC,
    M_SOLAR, M_CONC, M_ASP, M_BAL, M_GRASS, M_ATLAS, M_VWBLUE, M_GLASS, M_SKYGL,
    M_WHITE, M_STEEL, M_DARK, M_ORANGE, M_YELLOW, M_RED, M_MINT, M_STACK, M_WATER,
    M_BARK, M_LEAF1, M_LEAF2, M_RAIL,
)
from mathutils import Vector


# ==============================================================================
# GLB 1: TOR 1 / HAUPTEINGANG, RED-BRICK NORDRANDBAU, WHITE ANNEX & SKYBRIDGE
# ==============================================================================
def build_tor1_verwaltung():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_tor1_verwaltung"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)
    rng = random.Random(3422501)

    # 1. Iconic ~1,000 m 4-story Red-Brick Nordrandbau spanning the entire northern front!
    # West wing in front of Halle 1 (u=46..334)
    add_brick_admin_wing(ab, fr, 46.0, 334.0, -29.5, -12.5, h_total=16.4, floors=4)
    # Center-west wing in front of Halle 2 (u=334..634, h=19.4 m)
    y_cw, ytop_cw = add_brick_admin_wing(ab, fr, 334.0, 634.0, -29.5, -12.5, h_total=19.4, floors=4)
    # Rear connector behind Center-west Nordrandbau (u=334..634, v=-12.5..-4.8, h=10.4 m)
    add_flat_hall(ab, fr, 334.0, 634.0, -12.5, -4.8, h_eave=10.4, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.6)

    # Tor 1 Portal Bridge + Center-East wing (u=634..898.5, open driveway portal at u=635..662!)
    y_ce, ytop_ce = add_brick_admin_wing(
        ab, fr, 634.0, 898.5, -29.5, -12.5, h_total=20.4, floors=4, open_portal_u=(635.0, 662.0)
    )
    # Rear connector behind Center-East wing (starts east of Tor 1 driveway at u=664..898.5!)
    add_flat_hall(ab, fr, 664.0, 898.5, -12.5, -4.8, h_eave=13.5, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.6)

    # East wing in front of Halle 4 (u=898.5..1151, h=16.0 m)
    add_brick_admin_wing(ab, fr, 898.5, 1151.0, -29.5, -12.5, h_total=16.0, floors=4)
    add_flat_hall(ab, fr, 898.5, 1143.0, -12.5, -4.8, h_eave=11.3, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.6)

    # 2. ICONIC GIANT 3D BLUE ROOFTOP 'VOLKSWAGEN' BLOCK LETTERS + GIANT 3D 'VW' EMBLEM!
    # Positioned atop Center-west Nordrandbau roof parapet (matching 09_3d_closeup & 12_sv_skybridge!)
    add_3d_rooftop_volkswagen(ab, fr, 415.0, 595.0, -27.2, ytop_cw + 0.55, letter_h=7.2, depth=0.95)
    # Towering circular 3D VW Medallion mounted above Nordrandbau east of letters (u=616)
    med_base = fr.uv_pt(616.0, -26.5, ytop_cw + 0.4)
    for du_m in (-2.4, 2.4):
        pb = fr.uv_pt(616.0 + du_m, -26.5, ytop_cw)
        pt = fr.uv_pt(616.0 + du_m, -26.5, ytop_cw + 5.8)
        ab.add_beam(pb, pt, 0.30, 0.30, M_STEEL)
        ab.add_beam(fr.uv_pt(616.0 + du_m, -21.5, ytop_cw), pt, 0.24, 0.24, M_STEEL)
    add_3d_vw_medallion(ab, med_base + Vector((0, 0, 5.2)), -ev, radius=4.8, depth=0.75, double_sided=True)

    # Crisp 'TOR 1 · HAUPTEINGANG' and 'VOLKSWAGEN · WERK KASSEL' signage right on Tor 1 portal fascia!
    y_tor = terrain_h(*main_wxz(648.5, -29.5))
    add_sign_plate(ab, fr.uv_pt(648.5, -29.8, y_tor + 7.6), -ev, ez, 9.2, 3.6, "tor_1", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, fr.uv_pt(710.0, -29.8, y_tor + 9.2), -ev, ez, 12.2, 5.4, "vw_wordmark", M_ATLAS, M_DARK, 0.14)

    # 3. Tor 1 Security Gatehouse Booths, Barrier Arms & Covered Pedestrian Pavilion (west of driveway!)
    # Central security island kiosk under Tor 1 portal bridge
    add_uv_box(ab, fr, 646.8, 650.2, -26.0, -16.0, y_tor - 2.0, y_tor + 3.4, M_DARK, M_STEEL, 3.0)
    add_uv_box(ab, fr, 646.6, 650.4, -25.4, -16.6, y_tor + 1.1, y_tor + 2.6, M_GLASS, M_DARK, 3.0)
    # Red/white striped automated security barrier arms flanking central island
    for u_bar, dir_s in ((646.4, -1.0), (650.6, 1.0)):
        bp = fr.uv_pt(u_bar, -27.5, y_tor)
        ab.add_cyl(bp - Vector((0, 0, 0.3)), bp + Vector((0, 0, 1.1)), 0.16, 0.16, 8, M_ORANGE)
        arm0 = bp + Vector((0, 0, 0.96))
        for k in range(6):
            a0 = arm0 + eu * (dir_s * k * 0.95)
            a1 = arm0 + eu * (dir_s * (k + 1) * 0.95)
            ab.add_beam(a0, a1, 0.08, 0.09, M_RED if k % 2 == 0 else M_WHITE)

    # Covered pedestrian entrance walkway pavilion WEST of Tor 1 carriageway (u=602..634, v=-88..-76 -> 100% road clear!)
    y_pav = terrain_h(*main_wxz(618.0, -82.0))
    add_uv_box(ab, fr, 602.0, 634.0, -88.0, -76.0, y_pav + 3.6, y_pav + 4.3, M_CONC, M_ROOF_F, 4.0)
    for uc in (604.0, 614.0, 624.0, 632.0):
        for vc in (-86.8, -77.2):
            pc = fr.uv_pt(uc, vc, y_pav)
            ab.add_cyl(pc - Vector((0, 0, 1.2)), pc + Vector((0, 0, 3.7)), 0.22, 0.22, 8, M_WHITE)
    # Reception/turnstile glass pavilion below canopy (west of carriageway!)
    add_uv_box(ab, fr, 607.0, 629.0, -85.2, -78.8, y_pav - 1.5, y_pav + 3.6, M_GLASS, M_DARK, 3.0)

    # Row of 5 VW corporate flagpoles flanking east side of entrance plaza (clear of wall banner at u=710!)
    for k in range(5):
        uf = 668.0 + k * 5.2
        pf = fr.uv_ground(uf, -46.5)
        ab.add_cyl(pf - Vector((0, 0, 0.5)), pf + Vector((0, 0, 11.5)), 0.10, 0.06, 8, M_STEEL)
        add_sign_plate(ab, pf + Vector((0, 0, 9.2)) + eu * 0.95, -ev, ez, 1.75, 3.4, "vw_flag", M_ATLAS, M_ATLAS, 0.03, double_sided=True)

    # 4. MODERN 3-STORY WHITE OFFICE ANNEX (matching 09_3d_closeup_tor1_nordrandbau!)
    # Exact LoD2 footprint: u=762..818, v=-102..-68, h=9.6 m
    y_min_a, y_max_a, y_avg_a = min_max_terrain_uv(762.0, 818.0, -102.0, -68.0)
    add_uv_box(ab, fr, 762.0, 818.0, -102.0, -68.0, y_min_a - 3.0, y_avg_a + 9.6, M_WHITE, M_ROOF_F, 6.0)
    # 3 crisp continuous horizontal dark reflective glass ribbon bands wrapping all 4 sides!
    for fl in range(3):
        fy0 = y_avg_a + 0.9 + fl * 3.0
        fy1 = fy0 + 1.65
        add_uv_box(ab, fr, 761.8, 818.2, -102.2, -67.8, fy0, fy1, M_GLASS, M_DARK, 4.0)
    # Crisp dark metal roof fascia & rooftop mechanical chiller block (09_3d_closeup!)
    add_uv_box(ab, fr, 761.7, 818.3, -102.3, -67.7, y_avg_a + 9.2, y_avg_a + 10.1, M_DARK, M_STEEL, 4.0)
    add_uv_box(ab, fr, 778.0, 804.0, -94.0, -76.0, y_avg_a + 9.6, y_avg_a + 12.1, M_STEEL, M_DARK, 4.0)

    # 5. LANDSCAPED OVAL STORMWATER RETENTION POND (west of White Annex, matching 09_3d_closeup!)
    # Center around u=718, v=-88, ~46 m x 28 m oval recessed slightly into green lawn berm
    y_pond = terrain_h(*main_wxz(718.0, -88.0))
    n_p = 20
    rx_p, rz_p = 22.0, 13.5
    p_ctr = fr.uv_pt(718.0, -88.0, y_pond + 0.14)
    p_ring = []
    b_ring = []
    for k in range(n_p):
        a = 2.0 * math.pi * k / n_p
        ca, sa = math.cos(a), math.sin(a)
        p_ring.append(fr.uv_pt(718.0 + ca * rx_p, -88.0 + sa * rz_p, y_pond + 0.14))
        b_ring.append(fr.uv_pt(718.0 + ca * (rx_p + 3.2), -88.0 + sa * (rz_p + 2.6), y_pond + 0.35))
    for k in range(n_p):
        kn = (k + 1) % n_p
        ab.add_tri(p_ctr, p_ring[kn], p_ring[k], [(0.5, 0.5), (1, 0), (0, 1)], M_WATER)
        ab.add_quad(p_ring[k], p_ring[kn], b_ring[kn], b_ring[k], [(0, 0), (2, 0), (2, 1), (0, 1)], M_GRASS)
    # Lush deciduous trees framing the retention pond (matching 09_3d_closeup!)
    for k in range(14):
        a = 2.0 * math.pi * k / 14.0 + 0.12
        ut = 718.0 + math.cos(a) * (rx_p + 4.5)
        vt = -88.0 + math.sin(a) * (rz_p + 4.0)
        tp = fr.uv_ground(ut, vt, -0.1)
        add_deciduous_tree(ab, tp, rng.uniform(7.5, 11.2), rng.uniform(3.2, 4.4), rng,
                           M_LEAF1 if k % 2 == 0 else M_LEAF2, n_cards=14)

    # 6. CONCRETE PEDESTRIAN SKYBRIDGE & SLOPED RAMP OVER L3311 TO PARKPLATZ NORD 1 (09 & 12!)
    # Main high span crosses L3311 from u=620, v=-76 (Tor 1 plaza) NNW to u=606, v=-148 (Parkplatz Nord 1)
    # Deck clear height ~ +5.8 m above road so trucks/buses pass underneath with generous clearance!
    def add_skybridge_segment(u_a, v_a, y_a, u_b, v_b, y_b, width=4.4, piers=2):
        pa = fr.uv_pt(u_a, v_a, y_a)
        pb = fr.uv_pt(u_b, v_b, y_b)
        d = pb - pa
        dlen = d.length
        if dlen < 0.5:
            return
        t = d / dlen
        right = Vector((t.y, -t.x, 0.0)).normalized() * (width * 0.5)
        # Concrete deck girder box (0.85 m thick)
        top_h = Vector((0, 0, 0.0))
        bot_h = Vector((0, 0, -0.85))
        t0, t1, t2, t3 = pa - right, pb - right, pb + right, pa + right
        b0, b1, b2, b3 = t0 + bot_h, t1 + bot_h, t2 + bot_h, t3 + bot_h
        uv_l = [(0, 0), (dlen / 4.0, 0), (dlen / 4.0, 1.0), (0, 1.0)]
        # Top deck (asphalt/concrete walkway)
        ab.add_quad(t0, t1, t2, t3, uv_l, M_CONC)
        # Underside soffit & side fascia beams
        ab.add_quad(b3, b2, b1, b0, uv_l, M_CONC)
        ab.add_quad(b0, b1, t1, t0, uv_l, M_CONC)
        ab.add_quad(b2, b3, t3, t2, uv_l, M_CONC)
        # Crisp light-grey metal safety railings along BOTH sides (matching 12_sv_skybridge_plaza!)
        rail_h = 1.22
        for sgn_r in (-1.0, 1.0):
            rr = right * (sgn_r * 0.94)
            # Top & mid horizontal rails
            for rh in (rail_h, rail_h * 0.52):
                ab.add_beam(pa + rr + Vector((0, 0, rh)), pb + rr + Vector((0, 0, rh)), 0.06, 0.06, M_STEEL)
            # Vertical handrail posts every ~2.2 m
            n_posts = max(3, int(dlen / 2.2))
            for kp in range(n_posts + 1):
                f = kp / n_posts
                pp = pa.lerp(pb, f) + rr
                ab.add_beam(pp, pp + Vector((0, 0, rail_h)), 0.045, 0.045, M_STEEL)
        # Supporting concrete piers grounded deep into terrain
        for kp in range(piers):
            f = (kp + 0.5) / piers if piers > 1 else 0.5
            ux_p = u_a + (u_b - u_a) * f
            vx_p = v_a + (v_b - v_a) * f
            yp_top = y_a + (y_b - y_a) * f - 0.75
            yp_g = terrain_h(*main_wxz(ux_p, vx_p))
            p_base = fr.uv_pt(ux_p, vx_p, yp_g - 2.0)
            p_cap = fr.uv_pt(ux_p, vx_p, yp_top)
            ab.add_cyl(p_base, p_cap, 0.55, 0.48, 10, M_CONC)
            # Pier hammerhead cap beam
            ab.add_beam(p_cap - right * 0.85, p_cap + right * 0.85, 0.65, 0.55, M_CONC)

    y_road_l3311 = terrain_h(*main_wxz(614.0, -112.0))
    y_deck_hi = y_road_l3311 + 6.2
    # Main high span over L3311
    add_skybridge_segment(622.0, -78.0, y_deck_hi, 604.0, -148.0, y_deck_hi, width=4.6, piers=3)
    # South access ramp descending smoothly down onto Haupteingang plaza (west toward u=576)
    y_plaza_s = terrain_h(*main_wxz(572.0, -72.0)) + 0.3
    add_skybridge_segment(622.0, -78.0, y_deck_hi, 566.0, -68.0, y_plaza_s, width=4.2, piers=3)
    # North long sloped ramp descending directly into Parkplatz Nord 1 (u=604 -> u=530, matching 12!)
    y_park_n = terrain_h(*main_wxz(530.0, -142.0)) + 0.3
    add_skybridge_segment(604.0, -148.0, y_deck_hi, 530.0, -142.0, y_park_n, width=4.2, piers=3)

    # 7. SIGNATURE STVO SIGN POST AT TOR 1 PLAZA ISLAND (matching 12_sv_skybridge_plaza.png!)
    # Shows Zeichen 272 (Wendeverbot) + Zusatzzeichen "Werksverkehr frei" + Zeichen 253 (LKW-Verbot)
    sp = fr.uv_ground(632.0, -96.0)
    ab.add_cyl(sp - Vector((0, 0, 0.4)), sp + Vector((0, 0, 3.6)), 0.045, 0.045, 8, M_STEEL)
    add_sign_plate(ab, sp + Vector((0, 0, 3.25)) - ev * 0.06, -ev, ez, 0.72, 0.72, "stvo_no_uturn", M_ATLAS, M_STEEL, 0.025)
    add_sign_plate(ab, sp + Vector((0, 0, 2.58)) - ev * 0.06, -ev, ez, 0.78, 0.44, "stvo_werk_frei", M_ATLAS, M_STEEL, 0.025)
    add_sign_plate(ab, sp + Vector((0, 0, 1.92)) - ev * 0.06, -ev, ez, 0.72, 0.72, "stvo_no_truck", M_ATLAS, M_STEEL, 0.025)

    # Streetlamps & neat trees along Dr.-Rudolf-Leiding-Platz & Nordstrasse boulevard (11 & 12!)
    for uk in range(360, 960, 42):
        if 630 <= uk <= 666:
            continue
        lp = fr.uv_ground(uk, -36.0)
        add_streetlamp(ab, lp, height=9.2, arm_dir=-ev)
        if uk % 84 == 24:
            tp = fr.uv_ground(uk + 14.0, -34.5, -0.1)
            add_deciduous_tree(ab, tp, rng.uniform(7.5, 9.8), rng.uniform(2.8, 3.6), rng, M_LEAF1, n_cards=12)

    return export_modular_glb(ab, mats, "VW_Werk_Tor1_Verwaltung", "vw_werk_tor1_verwaltung")


# ==============================================================================
# GLB 2: HALLE 1 MEGA-HALL (WEST), ORANGE-BANDED STAIR TOWERS & WEST RAIL SIDINGS
# ==============================================================================
def build_halls_west():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_halls_west"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)
    rng = random.Random(3422502)

    # 1. HALLE 1 MAIN SAWTOOTH PRODUCTION HALL (145,142 m2, u=46..334, v=-12..519.5, h=16.0 m!)
    # Includes authentic alternating bright-white renovated & weathered-grey sawtooth bays (03 & 06!)
    y_h1, y_eave1 = add_sawtooth_hall(
        ab, fr, 46.0, 334.0, -12.0, 519.5, h_eave=16.0, ridge_h=2.7, bay_pitch=14.8,
        mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, mat_roof_alt=M_ROOF_W,
        ribbon_sides=("W", "S"), pilaster_sides=("W", "S"), vw_blue_band=False, rng=rng
    )

    # 2. ICONIC HALLE 1 WEST FACADE STAIR/VENT TOWERS WITH ORANGE ACCENT BAND (13_sv_west_halle1_rail!)
    # 7 protruding dark-charcoal vertical towers spaced cleanly along u=46, v=35..485!
    for k in range(7):
        vt = 40.0 + k * 74.0
        y_t = terrain_h(*main_wxz(46.0, vt))
        # Dark-charcoal corrugated protruding vertical shaft (10 m wide x 3.2 m proud)
        add_uv_box(ab, fr, 42.8, 46.5, vt - 5.2, vt + 5.2, y_t - 3.5, y_eave1 + 1.4, M_TRAP_D, M_DARK, 5.0)
        # Signature crisp HORIZONTAL ORANGE ACCENT STRIPE near the top of every tower (13_sv_west!)
        add_uv_box(ab, fr, 42.65, 46.6, vt - 5.32, vt + 5.32, y_eave1 - 1.9, y_eave1 - 0.5, M_ORANGE, M_ORANGE, 4.0)
        # Rooftop exhaust cowl atop every service tower
        add_uv_box(ab, fr, 43.4, 46.0, vt - 3.2, vt + 3.2, y_eave1 + 1.4, y_eave1 + 3.0, M_STEEL, M_DARK, 3.0)

    # Crisp giant circular 3D VW medallion + 'HALLE 1 · GETRIEBEBAU' plate facing WEST toward Ulmenstrasse/L3219!
    add_3d_vw_medallion(ab, fr.uv_pt(45.5, 114.0, y_eave1 - 4.2), -eu, radius=4.2, depth=0.55, double_sided=False)
    add_sign_plate(ab, fr.uv_pt(45.6, 152.0, y_eave1 - 3.6), -eu, ez, 11.0, 5.2, "halle_1", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, fr.uv_pt(190.0, 520.2, y_eave1 - 3.5), ev, ez, 12.0, 5.4, "halle_1", M_ATLAS, M_DARK, 0.14)

    # 3. HALLE 1-2 DRAMATIC 28.1 m HIGH-BAY SPINE TOWER (R29) & EASTERN SPINE (R08)!
    # Exact LoD2: R29 u=330..344, v=199..398, h=28.1 m!
    add_flat_hall(ab, fr, 330.0, 345.0, 199.0, 398.0, h_eave=28.1, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F,
                  parapet_h=1.2, vw_blue_band=True)
    # R08 High-Bay spine between Halle 1 & Halle 2: u=358..389, v=-5..519.5, h=18.1 m
    add_flat_hall(ab, fr, 358.0, 389.3, -5.0, 519.5, h_eave=18.1, mat_wall=M_TRAP_L, mat_roof=M_ROOF_S,
                  parapet_h=1.0, skylight_strips=1)
    # Elevated enclosed steel conveyor bridges spanning alley between Halle 1 & R08 (u=334..358)
    for vb in (85.0, 215.0, 355.0, 465.0):
        yb = terrain_h(*main_wxz(346.0, vb))
        add_uv_box(ab, fr, 332.0, 360.0, vb - 3.2, vb + 3.2, yb + 9.0, yb + 13.6, M_TRAP_D, M_STEEL, 4.0)
        add_uv_box(ab, fr, 334.0, 358.0, vb - 3.3, vb + 3.3, yb + 10.6, yb + 12.1, M_GLASS, M_DARK, 3.0)

    # 4. WESTERN RAIL LOADING SHEDS (R44 u=20..39, v=-11..100 h=9.4m; R25 u=14..36, v=381..519.5 h=6.8m)
    add_flat_hall(ab, fr, 20.0, 46.0, -11.0, 100.0, h_eave=9.4, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, parapet_h=0.6)
    add_flat_hall(ab, fr, 14.0, 46.0, 381.0, 519.5, h_eave=6.8, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, parapet_h=0.6)
    # Covered rail loading canopy between sheds (u=26..46, v=100..381)
    y_can = terrain_h(*main_wxz(36.0, 240.0))
    add_uv_box(ab, fr, 26.0, 46.0, 100.0, 381.0, y_can + 5.8, y_can + 6.6, M_DARK, M_STEEL, 6.0)
    for vc in range(110, 380, 22):
        pc = fr.uv_ground(27.5, vc)
        ab.add_beam(pc - Vector((0, 0, 1.0)), pc + Vector((0, 0, 6.0)), 0.32, 0.32, M_STEEL)

    # 5. WESTERN MULTI-TRACK FREIGHT RAIL SIDING WITH BALLAST, RAILS & HI-CUBE BOXCARS (13_sv_west!)
    # Crushed-granite railway trackbed strip running along Halle 1 west siding (u=0..22, v=65..385)
    for iv in range(10):
        va = 65.0 + iv * 32.0
        vb = va + 32.0
        p00 = fr.uv_ground(-1.0, va, 0.06)
        p10 = fr.uv_ground(22.0, va, 0.06)
        p11 = fr.uv_ground(22.0, vb, 0.06)
        p01 = fr.uv_ground(-1.0, vb, 0.06)
        ab.add_quad(p01, p11, p10, p00, [(0, 0), (3, 0), (3, 4), (0, 4)], M_BAL)
    for u_trk, v_list in ((14.0, range(108, 365, 22)), (5.5, range(126, 355, 23))):
        # Twin steel rails along entire siding
        for du_r in (-0.72, 0.72):
            for iv in range(10):
                p0 = fr.uv_ground(u_trk + du_r, 70.0 + iv * 31.0, 0.18)
                p1 = fr.uv_ground(u_trk + du_r, 101.0 + iv * 31.0, 0.18)
                ab.add_beam(p0, p1, 0.14, 0.14, M_RAIL)
        for idx_c, vc in enumerate(v_list):
            wx, wz = main_wxz(u_trk, vc)
            key = "railcar_hicube" if (idx_c % 3 != 1) else "railcar_blue"
            add_freight_railcar(ab, fr, wx, wz, MAIN_VX, MAIN_VZ, length=18.8, key=key)

    # South truck loading bays along Suedstrasse (v=519.5)
    add_loading_dock_row(ab, fr, 85.0, 295.0, 519.5, face_sign=1, n_docks=10, add_trailers=True)

    return export_modular_glb(ab, mats, "VW_Werk_Halls_West", "vw_werk_halls_west")


# ==============================================================================
# GLB 3: HALLE 2 & HALLE 3 CENTRAL PRODUCTION MEGA-HALLS & HIGH-BAY SPINES
# ==============================================================================
def build_halls_center():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_halls_center"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)

    # 1. HALLE 2 SAWTOOTH MEGA-HALL (85,579 m2, u=389.2..556.8, v=-4.8..507.3, h=12.4 m)
    y_h2, y_eave2 = add_sawtooth_hall(
        ab, fr, 389.2, 556.8, -4.8, 507.3, h_eave=12.4, ridge_h=2.5, bay_pitch=15.0,
        mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, ribbon_sides=("S",), pilaster_sides=("S",)
    )
    # Red-brick / white south headwall strip of Halle 2 (exact LoD2 R43: u=389.3..556, v=507.1..519.5, h=15.5 m)
    add_flat_hall(ab, fr, 389.3, 556.0, 507.1, 519.5, h_eave=15.5, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.8)

    # 2. HALLE 2-3 HIGH-BAY SPINE COMPLEX (R06: u=556..622.6, v=-4.7..519.5, h=19.5 m; R23/R30 east strip)
    add_sawtooth_hall(
        ab, fr, 556.0, 622.6, -4.7, 519.5, h_eave=19.2, ridge_h=2.4, bay_pitch=18.0,
        mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, ribbon_sides=("E", "S"), pilaster_sides=("E", "S")
    )
    add_flat_hall(ab, fr, 622.3, 640.6, 11.3, 212.2, h_eave=19.4, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.8)
    add_flat_hall(ab, fr, 622.3, 640.6, 354.9, 507.0, h_eave=14.6, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.8)
    # Elevated enclosed conveyor & utility bridges spanning central alley (u=640..658)
    for vb in (65.0, 185.0, 310.0, 440.0):
        yb = terrain_h(*main_wxz(649.0, vb))
        add_uv_box(ab, fr, 638.0, 660.0, vb - 3.6, vb + 3.6, yb + 9.2, yb + 14.0, M_TRAP_D, M_STEEL, 4.0)
        add_uv_box(ab, fr, 640.0, 658.0, vb - 3.7, vb + 3.7, yb + 10.8, yb + 12.4, M_GLASS, M_DARK, 3.0)

    # 3. HALLE 3 SAWTOOTH MEGA-HALL (98,746 m2 + high-bay west spine R10!)
    # West high-bay wing of Halle 3 (u=657.7..695.0, v=-4.9..519.4, h=21.2 m)
    add_flat_hall(ab, fr, 657.7, 695.0, -4.9, 519.4, h_eave=21.2, mat_wall=M_TRAP_L, mat_roof=M_ROOF_W,
                  parapet_h=1.0, skylight_strips=1)
    # Main Halle 3 sawtooth production hall (u=695.0..886.2, v=3.7..519.5, h=15.0 m)
    y_h3, y_eave3 = add_sawtooth_hall(
        ab, fr, 695.0, 886.2, 3.7, 519.5, h_eave=15.0, ridge_h=2.6, bay_pitch=15.0,
        mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, ribbon_sides=("S",), pilaster_sides=("S",)
    )
    # Halle 3-4 bright white central roof connector strip (matching 03 & 04 bright white lane!)
    add_flat_hall(ab, fr, 886.2, 933.5, 35.0, 444.0, h_eave=15.6, mat_wall=M_TRAP_W, mat_roof=M_ROOF_W,
                  parapet_h=0.9, skylight_strips=2)

    # 4. Crisp Hall Signs & Recessed Truck Loading Bays along Suedstrasse (v=519.5)
    add_sign_plate(ab, fr.uv_pt(472.0, 520.2, y_eave2 + 1.0), ev, ez, 12.0, 5.4, "halle_2", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, fr.uv_pt(790.0, 520.2, y_eave3 - 3.2), ev, ez, 12.0, 5.4, "halle_3", M_ATLAS, M_DARK, 0.14)
    add_loading_dock_row(ab, fr, 415.0, 535.0, 519.5, face_sign=1, n_docks=6, add_trailers=True)
    add_loading_dock_row(ab, fr, 710.0, 865.0, 519.5, face_sign=1, n_docks=8, add_trailers=True)

    return export_modular_glb(ab, mats, "VW_Werk_Halls_Center", "vw_werk_halls_center")


# ==============================================================================
# GLB 4: HALLE 4 EAST MEGA-HALL, SOLAR PV ROOF ARRAY & A49 AUTOBAHN FACADE
# ==============================================================================
def build_halls_east_a49():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_halls_east_a49"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)

    # 1. Halle 4 West Spine (u=921.6..958.6, v=-5.0..519.6, h=13.5 m)
    add_flat_hall(ab, fr, 921.6, 958.6, -5.0, 519.6, h_eave=13.5, mat_wall=M_TRAP_W, mat_roof=M_ROOF_W, parapet_h=0.9)

    # 2. HALLE 4 MAIN SAWTOOTH MEGA-HALL (96,780 m2, u=958.4..1143.3, v=-5.1..519.6, h=10.8 m)
    y_h4, y_eave4 = add_sawtooth_hall(
        ab, fr, 958.4, 1143.3, -5.1, 519.6, h_eave=10.8, ridge_h=2.5, bay_pitch=15.0,
        mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, ribbon_sides=("S",), pilaster_sides=("S",)
    )

    # 3. EAST A49-FACING WING (matching 04_sat_central_kraftwerk & 08_3d_east_to_west!)
    # North extension (u=1143..1173, v=-12.6..106.7, h=10.2 m)
    add_flat_hall(ab, fr, 1143.2, 1173.1, -12.6, 106.7, h_eave=10.2, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=0.9, vw_blue_band=True)
    # East-North flat white membrane roof wing (u=1142.6..1219.3, v=106.7..285.0, h=10.6 m)
    y_e1, ye_e1 = add_flat_hall(
        ab, fr, 1142.6, 1219.3, 106.7, 285.0, h_eave=10.6, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
        parapet_h=1.0, vw_blue_band=True, skylight_strips=2
    )
    # East-South MASSIVE BLACK ROOFTOP PV SOLAR ARRAY WING (u=1142.6..1219.3, v=285.0..519.6, h=10.6 m!)
    y_e2, ye_e2 = add_flat_hall(
        ab, fr, 1142.6, 1219.3, 285.0, 519.6, h_eave=10.6, mat_wall=M_TRAP_L, mat_roof=M_DARK,
        parapet_h=1.0, vw_blue_band=True, solar_array=True
    )
    # SE Shipping Hall facing A49 (u=1174.8..1218.9, v=519.6..575.6, h=10.0 m)
    add_flat_hall(ab, fr, 1174.8, 1218.9, 519.6, 575.6, h_eave=10.0, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=0.9, vw_blue_band=True)

    # 4. A49 AUTOBAHN SIGNATURE EAST FACADE BRANDING (facing +eu directly toward A49 drivers!)
    add_3d_vw_medallion(ab, fr.uv_pt(1220.2, 220.0, ye_e1 - 3.6), eu, radius=4.4, depth=0.60, double_sided=False)
    add_sign_plate(ab, fr.uv_pt(1220.0, 265.0, ye_e1 - 3.8), eu, ez, 16.0, 7.2, "vw_wordmark", M_ATLAS, M_DARK, 0.16)
    add_sign_plate(ab, fr.uv_pt(1220.0, 395.0, ye_e2 - 3.6), eu, ez, 11.5, 5.2, "halle_4", M_ATLAS, M_DARK, 0.14)

    # Recessed loading docks along Halle 4 South wall facing Suedstrasse / Kraftwerk yard
    add_loading_dock_row(ab, fr, 980.0, 1125.0, 519.6, face_sign=1, n_docks=7, add_trailers=True)

    return export_modular_glb(ab, mats, "VW_Werk_Halls_East_A49", "vw_werk_halls_east_a49")


# ==============================================================================
# GLB 5: VW ORIGINAL TEILE CENTER (OTC 1, EAST OF A49 ON EXACT 30.00 DEG AXIS!)
# ==============================================================================
def build_halls_east_otc():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_halls_east_otc"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, otc_wxz)

    # 1. OTC HALL 1 WEST (69,640 m2, exact OTC UV: ou=-98..142, ov=-149..227, h=16.5 m)
    # Bright white membrane roof with dense skylight grid & raised Lichtbaender (matching 05_sat_otc1!)
    y_o1, ye_o1 = add_flat_hall(
        ab, fr, -98.1, 142.0, -149.2, 226.7, h_eave=16.5, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
        parapet_h=1.2, vw_blue_band=True, skylight_strips=4, to_wxz=otc_wxz
    )
    # South stepped wings of OTC Hall 1 (S07, S09, S14)
    add_flat_hall(ab, fr, -98.2, -37.6, 226.7, 351.0, h_eave=14.2, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, vw_blue_band=True, to_wxz=otc_wxz)
    add_flat_hall(ab, fr, -38.5, 82.3, 225.5, 306.7, h_eave=18.0, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.1, vw_blue_band=True, to_wxz=otc_wxz)
    add_flat_hall(ab, fr, 81.2, 141.8, 226.7, 351.1, h_eave=16.5, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, vw_blue_band=True, to_wxz=otc_wxz)

    # 2. BOTH TOWERING 35.5 m AUTOMATED HIGH-BAY STORAGE SILOS (HOCHREGALLAGER, S17 & S19!)
    # Silo West (right beside A49!): ou=-87.9..-35.8, ov=60.3..151.9, h=35.6 m!
    y_s1, ye_s1 = add_flat_hall(
        ab, fr, -87.9, -35.8, 60.3, 151.9, h_eave=35.6, mat_wall=M_TRAP_W, mat_roof=M_ROOF_W,
        parapet_h=1.4, vw_blue_band=True, to_wxz=otc_wxz
    )
    # Silo East: ou=81.2..131.2, ov=61.4..151.0, h=35.4 m!
    add_flat_hall(
        ab, fr, 81.2, 131.2, 61.4, 151.0, h_eave=35.4, mat_wall=M_TRAP_W, mat_roof=M_ROOF_W,
        parapet_h=1.4, vw_blue_band=True, to_wxz=otc_wxz
    )
    # Giant A49-Facing Branding on 35.6 m Silo West (-eu facing directly across A49 Autobahn!)
    add_3d_vw_medallion(ab, fr.uv_pt(-88.8, 86.0, ye_s1 - 8.5, otc_wxz), -eu, radius=5.4, depth=0.72, double_sided=False)
    add_sign_plate(ab, fr.uv_pt(-88.6, 124.0, ye_s1 - 8.5, otc_wxz), -eu, ez, 24.0, 10.8, "vw_otc_sign", M_ATLAS, M_DARK, 0.20)
    # Also brand North face of Silo West (-ev facing southbound A49 traffic!)
    add_sign_plate(ab, fr.uv_pt(-62.0, 59.5, ye_s1 - 8.0, otc_wxz), -ev, ez, 22.0, 10.0, "vw_otc_sign", M_ATLAS, M_DARK, 0.20)

    # 3. SIGNATURE RED/DARK TRIANGULAR-TIPPED LOADING CANOPY ON WEST APRON (05_sat_otc1_east.png!)
    y_can = terrain_h(*otc_wxz(-72.0, 382.0))
    # Main canopy deck (ou=-94..-48, ov=351..386) + crisp red architectural wedge tip jutting south
    add_uv_box(ab, fr, -94.0, -48.0, 351.0, 384.0, y_can + 6.0, y_can + 7.2, M_DARK, M_DARK, 5.0, otc_wxz)
    p_c0 = fr.uv_pt(-94.0, 384.0, y_can + 7.2, otc_wxz)
    p_c1 = fr.uv_pt(-48.0, 384.0, y_can + 7.2, otc_wxz)
    p_tip = fr.uv_pt(-74.0, 412.0, y_can + 7.5, otc_wxz)
    p_c0b = p_c0 - Vector((0, 0, 1.1))
    p_c1b = p_c1 - Vector((0, 0, 1.1))
    p_tipb = p_tip - Vector((0, 0, 1.1))
    ab.add_tri(p_c0, p_tip, p_c1, [(0, 0), (1, 0), (0.5, 1)], M_RED)
    ab.add_tri(p_c1b, p_tipb, p_c0b, [(0, 0), (1, 0), (0.5, 1)], M_DARK)
    ab.add_quad(p_c0b, p_tipb, p_tip, p_c0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_RED)
    ab.add_quad(p_tipb, p_c1b, p_c1, p_tip, [(0, 0), (1, 0), (1, 1), (0, 1)], M_RED)
    # Canopy steel support columns
    for u_col, v_col in ((-90, 380), (-72, 398), (-52, 380)):
        pc = fr.uv_ground(u_col, v_col, 0.0, otc_wxz)
        ab.add_cyl(pc - Vector((0, 0, 1.0)), pc + Vector((0, 0, 6.4)), 0.36, 0.34, 8, M_STEEL)

    # Recessed OTC truck loading docks + white VW semi-trailers along South & West aprons!
    add_loading_dock_row(ab, fr, -28.0, 74.0, 306.7, face_sign=1, n_docks=6, to_wxz=otc_wxz, add_trailers=True)

    # 4. OTC HALL 2 CENTER (S02 + S03 + S10 + S18: ou=174..384, ov=-189..340)
    add_flat_hall(ab, fr, 174.4, 325.1, -188.9, 80.7, h_eave=10.6, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, vw_blue_band=True, skylight_strips=3, to_wxz=otc_wxz)
    add_flat_hall(ab, fr, 219.1, 355.1, -188.9, -98.4, h_eave=14.6, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, to_wxz=otc_wxz)
    add_flat_hall(ab, fr, 174.2, 361.8, 80.7, 339.8, h_eave=10.8, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, vw_blue_band=True, skylight_strips=3, to_wxz=otc_wxz)

    # Elevated enclosed inter-hall logistics bridge connecting OTC Hall 2 & Hall 3 (ou=361..430, ov=90..104, matching 05!)
    y_br = terrain_h(*otc_wxz(395.0, 96.0))
    add_uv_box(ab, fr, 358.0, 432.0, 90.0, 102.0, y_br + 6.2, y_br + 10.6, M_WHITE, M_ROOF_W, 5.0, otc_wxz)
    add_uv_box(ab, fr, 360.0, 430.0, 89.8, 102.2, y_br + 7.6, y_br + 9.2, M_GLASS, M_DARK, 4.0, otc_wxz)
    for uc_b in (378.0, 412.0):
        pc = fr.uv_ground(uc_b, 96.0, 0.0, otc_wxz)
        ab.add_cyl(pc - Vector((0, 0, 1.5)), pc + Vector((0, 0, 6.4)), 0.55, 0.50, 8, M_CONC)

    # 5. OTC HALL 3 & 4 EAST WITH ROOFTOP PV SOLAR ARRAYS (S04 + south wings: ou=430..626, ov=-69..209)
    add_flat_hall(ab, fr, 429.7, 625.7, -69.1, 82.0, h_eave=10.9, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, vw_blue_band=True, solar_array=True, to_wxz=otc_wxz)
    add_flat_hall(ab, fr, 429.7, 625.6, 82.0, 208.7, h_eave=10.7, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, skylight_strips=3, to_wxz=otc_wxz)
    # North OTC logistics wing (S13: ou=94..298, ov=-358..-292, h=13.5 m)
    add_flat_hall(ab, fr, 93.9, 298.4, -357.6, -291.7, h_eave=13.5, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=1.0, vw_blue_band=True, to_wxz=otc_wxz)

    return export_modular_glb(ab, mats, "VW_Werk_Halls_East_OTC", "vw_werk_halls_east_otc")


# ==============================================================================
# GLB 6: VW-KRAFTWERK, SMOKESTACKS, TANK FARM, CENTRAL RAIL YARD & HALLE 6 GIESSEREI
# ==============================================================================
def build_kraftwerk_rail():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_kraftwerk_rail"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)

    # 1. CREAM-WHITE SKYLIGHT-GRID SERVICE HALL WEST OF KRAFTWERK (S12: u=933..1006, v=575..696, h=10.4 m)
    add_flat_hall(ab, fr, 933.4, 1005.6, 575.3, 695.5, h_eave=10.4, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC,
                  parapet_h=0.9, skylight_strips=2)

    # 2. ICONIC VW-KRAFTWERK (POWER STATION, matching 10_3d_closeup_kraftwerk.png!)
    # White cladded vertical filter/boiler annex (west side of Kraftwerk)
    add_flat_hall(ab, fr, 1012.0, 1049.0, 608.0, 672.0, h_eave=21.2, mat_wall=M_TRAP_W, mat_roof=M_ROOF_W, parapet_h=1.0)
    # Main Red-Brick Turbine & Boiler Hall (stepped 16 m -> 22.5 m -> 30.3 m exact LoD2 S37/S48!)
    y_kw1, ye_kw1 = add_flat_hall(ab, fr, 1052.0, 1124.0, 586.0, 648.0, h_eave=17.5, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.8)
    y_kw2, ye_kw2 = add_flat_hall(ab, fr, 1068.0, 1122.0, 592.0, 626.0, h_eave=29.8, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.9)
    # Tall industrial steel-mullion window bays on Red-Brick Kraftwerk facade (10_3d_closeup_kraftwerk!)
    for uk in range(1058, 1120, 10):
        add_uv_box(ab, fr, uk - 3.6, uk + 3.6, 585.8, 648.2, y_kw1 + 6.2, y_kw1 + 13.8, M_GLASS, M_DARK, 3.0)
        add_uv_box(ab, fr, uk - 0.18, uk + 0.18, 585.6, 648.4, y_kw1 + 6.0, y_kw1 + 14.0, M_DARK, M_DARK, 2.0)
    for uk in range(1074, 1118, 10):
        add_uv_box(ab, fr, uk - 3.4, uk + 3.4, 591.8, 626.2, y_kw2 + 19.6, y_kw2 + 26.2, M_GLASS, M_DARK, 3.0)
        add_uv_box(ab, fr, uk - 0.18, uk + 0.18, 591.6, 626.4, y_kw2 + 19.4, y_kw2 + 26.4, M_DARK, M_DARK, 2.0)
    # Industrial roof ducts & mechanical penthouses atop white boiler annex
    add_uv_box(ab, fr, 1020.0, 1042.0, 616.0, 636.0, terrain_h(*main_wxz(1030, 626)) + 21.2,
               terrain_h(*main_wxz(1030, 626)) + 24.4, M_STEEL, M_DARK, 4.0)

    # PROMINENT 2x3 ROOFTOP COOLING-TOWER FAN BANK (6 cylindrical fan shrouds in steel deck, matching 10!)
    y_fan_base = ye_kw1 + 0.5
    add_uv_box(ab, fr, 1056.0, 1094.0, 626.0, 647.0, y_fan_base, y_fan_base + 5.2, M_STEEL, M_DARK, 4.0)
    for iu in range(3):
        for iv in range(2):
            uf = 1062.5 + iu * 12.2
            vf = 631.5 + iv * 10.0
            pf = fr.uv_pt(uf, vf, y_fan_base + 5.1)
            ab.add_cyl(pf, pf + Vector((0, 0, 2.6)), 3.8, 3.4, 14, M_STEEL)
            ab.add_cyl(pf + Vector((0, 0, 0.2)), pf + Vector((0, 0, 2.7)), 3.0, 3.0, 12, M_DARK)

    # TWO TOWERING SLENDER REDDISH-BROWN BRICK/CONCRETE SMOKESTACKS (72 m & 64 m tall!)
    add_smokestack(ab, fr, *main_wxz(1106.0, 654.0), height=72.0, r_bot=2.7, r_top=1.50, mat_body=M_STACK, aviation_bands=True)
    add_smokestack(ab, fr, *main_wxz(1068.0, 672.0), height=64.0, r_bot=2.3, r_top=1.35, mat_body=M_STACK, aviation_bands=True)
    # 3 shorter brushed-silver boiler flue stacks rising from Kraftwerk roof (matching 10!)
    for us, vs, hs in ((1090.0, 636.0, 38.0), (1076.0, 624.0, 35.0), (1030.0, 634.0, 33.0)):
        add_smokestack(ab, fr, *main_wxz(us, vs), height=hs, r_bot=1.1, r_top=0.85, mat_body=M_STEEL, aviation_bands=False, segs=12)

    # TANK FARM: 3 LARGE PALE MINT-GREEN CYLINDRICAL TANKS + 2 SMALLER WHITE TANKS (matching 10!)
    add_storage_tank(ab, fr, *main_wxz(1028.0, 704.0), radius=12.6, height=15.5, mat_wall=M_MINT)
    add_storage_tank(ab, fr, *main_wxz(1086.0, 702.0), radius=11.0, height=14.8, mat_wall=M_MINT)
    add_storage_tank(ab, fr, *main_wxz(1106.0, 718.0), radius=10.2, height=14.2, mat_wall=M_MINT)
    add_storage_tank(ab, fr, *main_wxz(1046.0, 682.0), radius=5.6, height=10.5, mat_wall=M_WHITE, segs=16)
    add_storage_tank(ab, fr, *main_wxz(1060.0, 682.0), radius=5.4, height=10.5, mat_wall=M_WHITE, segs=16)

    # Overhead Insulated Silver Steam Pipe Bridges connecting Kraftwerk north to Halle 4 & west!
    def add_pipe_bridge(u0, v0, u1, v1, clear_h=8.5, n_bents=4):
        y_a = terrain_h(*main_wxz(u0, v0)) + clear_h
        y_b = terrain_h(*main_wxz(u1, v1)) + clear_h
        pa = fr.uv_pt(u0, v0, y_a)
        pb = fr.uv_pt(u1, v1, y_b)
        d = pb - pa
        t = d.normalized()
        r = Vector((t.y, -t.x, 0.0)).normalized()
        # Steel truss girder + 3 parallel insulated silver steam pipes
        ab.add_beam(pa, pb, 2.2, 0.5, M_DARK)
        for off_p, rad_p in ((-0.75, 0.36), (0.0, 0.42), (0.75, 0.32)):
            ab.add_cyl(pa + r * off_p + Vector((0, 0, 0.65)), pb + r * off_p + Vector((0, 0, 0.65)), rad_p, rad_p, 8, M_STEEL)
        for k in range(n_bents):
            f = (k + 0.5) / n_bents
            uk = u0 + (u1 - u0) * f
            vk = v0 + (v1 - v0) * f
            gk = terrain_h(*main_wxz(uk, vk))
            pk_top = fr.uv_pt(uk, vk, y_a + (y_b - y_a) * f)
            for sgn in (-1.0, 1.0):
                pb_leg = fr.uv_pt(uk, vk, gk - 1.5) + r * (sgn * 1.1)
                ab.add_beam(pb_leg, pk_top + r * (sgn * 1.0), 0.28, 0.28, M_STEEL)

    add_pipe_bridge(1082.0, 586.0, 1082.0, 519.0, clear_h=9.5, n_bents=3)
    add_pipe_bridge(1014.0, 624.0, 933.0, 624.0, clear_h=8.8, n_bents=3)
    # Route south steam pipe bridge cleanly BETWEEN the mint storage tanks (u=1056 -> zero tank clipping!)
    add_pipe_bridge(1056.0, 650.0, 1056.0, 876.0, clear_h=10.2, n_bents=5)

    # 3. INTERMEDIATE SERVICE & BRIGHT SILVER BARREL-VAULT HALLS WEST OF KRAFTWERK (matching 04 & 06!)
    # Exact LoD2: R22 (u=767..834, v=671..728, h=10.5 m), R47 (u=705..747, v=689..733, h=10.8 m) + curved silver bays
    add_flat_hall(ab, fr, 705.0, 747.1, 688.8, 732.9, h_eave=10.8, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, parapet_h=0.6)
    add_flat_hall(ab, fr, 766.9, 833.7, 671.3, 727.5, h_eave=9.4, mat_wall=M_TRAP_L, mat_roof=M_ROOF_W, parapet_h=0.6)
    # 3 shiny arched silver barrel-vault bays north of R22 (u=765..885, v=590..662, visible bright white/silver in 04 & 06!)
    for k in range(3):
        ub0 = 768.0 + k * 38.0
        ub1 = ub0 + 34.0
        y_bv, ye_bv = add_flat_hall(ab, fr, ub0, ub1, 592.0, 660.0, h_eave=8.2, mat_wall=M_TRAP_L, mat_roof=M_ROOF_W, parapet_h=0.4)
        # Curved arch roof ridge running along v
        u_mid = 0.5 * (ub0 + ub1)
        add_uv_box(ab, fr, u_mid - 11.0, u_mid + 11.0, 593.0, 659.0, ye_bv, ye_bv + 2.4, M_STEEL, M_ROOF_W, 6.0)
        add_uv_box(ab, fr, u_mid - 5.5, u_mid + 5.5, 593.0, 659.0, ye_bv + 2.4, ye_bv + 3.4, M_STEEL, M_ROOF_W, 6.0)

    # 4. CENTRAL MULTI-TRACK INDUSTRIAL FREIGHT RAIL YARD (v=746..828, u=620..1150, matching 10!)
    # Ballast strip + 5 parallel steel rail corridors + 24 parked HI-CUBE & DB Cargo boxcars!
    y_ry_min, y_ry_max, y_ry_avg = min_max_terrain_uv(620.0, 1140.0, 746.0, 824.0)
    # Crushed ballast embankment bed lifted slightly (+0.08 m) over terrain
    for iu in range(12):
        ua = 620.0 + iu * 44.0
        ub = ua + 44.0
        p00 = fr.uv_ground(ua, 748.0, 0.08)
        p10 = fr.uv_ground(ub, 748.0, 0.08)
        p11 = fr.uv_ground(ub, 820.0, 0.08)
        p01 = fr.uv_ground(ua, 820.0, 0.08)
        ab.add_quad(p01, p11, p10, p00, [(0, 0), (5, 0), (5, 8), (0, 8)], M_BAL)
    # 5 parallel rail tracks with parked VW automotive parts freight railcar strings!
    track_vs = [756.0, 768.0, 782.0, 796.0, 810.0]
    for ti, vt in enumerate(track_vs):
        # Twin steel rails along entire 500 m siding
        for dv_r in (-0.72, 0.72):
            for iu in range(10):
                p0 = fr.uv_ground(630.0 + iu * 50.0, vt + dv_r, 0.22)
                p1 = fr.uv_ground(680.0 + iu * 50.0, vt + dv_r, 0.22)
                ab.add_beam(p0, p1, 0.14, 0.14, M_RAIL)
        # Parked boxcar trains (staggered per track so yard looks authentically busy like 10!)
        u_car0 = 665.0 + ti * 38.0
        for ci in range(5):
            uc = u_car0 + ci * 21.5
            if uc > 1125.0:
                break
            wx, wz = main_wxz(uc, vt)
            key = "railcar_blue" if ((ti + ci) % 2 == 0) else "railcar_hicube"
            add_freight_railcar(ab, fr, wx, wz, MAIN_UX, MAIN_UZ, length=19.2, key=key)
    # Tall rail yard floodlight lattice masts
    for um in (660.0, 785.0, 910.0, 1035.0, 1140.0):
        pm = fr.uv_ground(um, 744.0)
        ab.add_cyl(pm - Vector((0, 0, 1.0)), pm + Vector((0, 0, 22.0)), 0.34, 0.16, 8, M_STEEL)
        add_uv_box(ab, fr, um - 1.8, um + 1.8, 743.5, 744.5, terrain_h(*main_wxz(um, 744.0)) + 21.5,
                   terrain_h(*main_wxz(um, 744.0)) + 22.8, M_WHITE, M_DARK, 2.0)

    # 5. VW HALLE 6 (GIESSEREI / FOUNDRY, SOUTH OF RAIL YARD: u=682..1252, v=856..1200!)
    # Main Foundry Hall (S01: 52,495 m2, u=682.6..881.2, v=856.2..1147.9, h=12.2 m)
    y_f1, ye_f1 = add_flat_hall(
        ab, fr, 682.6, 881.2, 856.2, 1147.9, h_eave=12.2, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F,
        parapet_h=1.0, skylight_strips=4
    )
    # TWO Iconic Raised 18.8 m Foundry Furnace Ridge Monitors (exact LoD2 S46 & S47!)
    add_flat_hall(ab, fr, 688.0, 875.0, 918.0, 944.0, h_eave=18.8, mat_wall=M_TRAP_D, mat_roof=M_ROOF_S, parapet_h=0.6)
    add_flat_hall(ab, fr, 688.0, 875.0, 1014.0, 1040.0, h_eave=18.8, mat_wall=M_TRAP_D, mat_roof=M_ROOF_S, parapet_h=0.6)
    # Clerestory louver vents along the raised foundry furnace monitors
    for vm_l in (917.8, 944.2, 1013.8, 1040.2):
        add_uv_box(ab, fr, 692.0, 870.0, vm_l - 0.15, vm_l + 0.15, ye_f1 + 2.5, ye_f1 + 5.2, M_SKYGL, M_DARK, 4.0)

    # East Foundry Wings (S16, S05, S27, S23, S15, S22 exact LoD2 footprints!)
    add_flat_hall(ab, fr, 879.6, 902.8, 915.3, 1147.9, h_eave=15.5, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, parapet_h=0.8)
    add_flat_hall(ab, fr, 932.6, 982.0, 858.5, 1038.1, h_eave=8.6, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, parapet_h=0.6)
    add_sawtooth_hall(ab, fr, 1004.2, 1126.0, 901.2, 1038.3, h_eave=16.8, ridge_h=2.2, bay_pitch=16.0,
                      mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, ribbon_sides=("E", "N"), pilaster_sides=("E",))
    add_flat_hall(ab, fr, 1004.9, 1125.9, 876.6, 901.3, h_eave=20.7, mat_wall=M_BRICK, mat_roof=M_ROOF_F, parapet_h=0.8)
    add_flat_hall(ab, fr, 1036.0, 1126.1, 1038.2, 1080.0, h_eave=20.0, mat_wall=M_TRAP_L, mat_roof=M_ROOF_F, parapet_h=0.8)
    add_flat_hall(ab, fr, 1005.9, 1142.8, 1131.0, 1197.9, h_eave=15.6, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC, parapet_h=0.9)
    add_flat_hall(ab, fr, 1197.4, 1252.3, 1035.4, 1108.3, h_eave=15.2, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC, parapet_h=0.9)

    # 3rd ICONIC TALL REDDISH-BROWN FOUNDRY SMOKESTACK (54 m tall at NE corner of Halle 6, matching 04/06/08!)
    add_smokestack(ab, fr, *main_wxz(1086.0, 888.0), height=54.0, r_bot=2.2, r_top=1.25, mat_body=M_STACK, aviation_bands=True)
    # 'HALLE 6 · GIESSEREI' signage facing rail yard / north and east toward A49
    add_sign_plate(ab, fr.uv_pt(782.0, 855.5, ye_f1 - 3.2), -ev, ez, 13.0, 5.8, "halle_6", M_ATLAS, M_DARK, 0.14)
    add_loading_dock_row(ab, fr, 710.0, 850.0, 1147.9, face_sign=1, n_docks=6, add_trailers=True)

    return export_modular_glb(ab, mats, "VW_Werk_Kraftwerk_Rail", "vw_werk_kraftwerk_rail")


# ==============================================================================
# GLB 7: HALLE 15 SW HALLS, MULTI-STORY PARKHAUS, PERIMETER GATES & STREETSCAPE
# ==============================================================================
def build_parkhaus_streetscape():
    clear_scene()
    ensure_textures()
    mats = make_shared_materials()
    fr = LocalFrame(*ANCHORS["vw_werk_parkhaus_streetscape"])
    ab = ArchBuilder()
    eu, ev, ez = uv_frame_vecs(fr, main_wxz)
    rng = random.Random(3422507)

    # 1. SW LOGISTICS & SUPPORT HALLS (HALLE 15 AREA, exact LoD2 footprints u=160..565, v=575..760!)
    add_flat_hall(ab, fr, 160.1, 226.7, 612.4, 645.6, h_eave=8.0, mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, parapet_h=0.6)
    add_flat_hall(ab, fr, 179.5, 235.5, 692.4, 758.0, h_eave=7.2, mat_wall=M_TRAP_L, mat_roof=M_ROOF_W, parapet_h=0.6)
    add_flat_hall(ab, fr, 315.0, 390.0, 575.0, 642.0, h_eave=9.2, mat_wall=M_TRAP_L, mat_roof=M_ROOF_S, parapet_h=0.6)
    add_flat_hall(ab, fr, 415.0, 563.6, 575.1, 615.0, h_eave=9.5, mat_wall=M_TRAP_W, mat_roof=M_ROOF_OTC, parapet_h=0.7)
    add_loading_dock_row(ab, fr, 430.0, 545.0, 615.0, face_sign=1, n_docks=5, add_trailers=True)

    # 2. MULTI-STORY OPEN-DECK CONCRETE EMPLOYEE PARKHAUS (along Parkplatz Nord 1 edge, u=210..335, v=-136..-94!)
    # 4 concrete parking levels (h=11.4 m) with open concrete decks, safety guardrails & glazed stair cores!
    pu0, pu1, pv0, pv1 = 210.0, 335.0, -136.0, -94.0
    yp_min, yp_max, yp_avg = min_max_terrain_uv(pu0, pu1, pv0, pv1)
    # Concrete base plinth
    add_uv_box(ab, fr, pu0, pu1, pv0, pv1, yp_min - 3.2, yp_avg + 0.45, M_CONC, M_ASP, 6.0)
    # 4 stacked open concrete parking slabs + perimeter concrete crash parapets & steel guardrails!
    deck_hs = [3.1, 6.0, 8.9, 11.8]
    for dh in deck_hs:
        yd = yp_avg + dh
        # Cantilevered concrete slab deck
        add_uv_box(ab, fr, pu0, pu1, pv0, pv1, yd - 0.38, yd, M_CONC, M_ASP, 6.0)
        # Perimeter precast concrete safety spandrel parapet (1.05 m high) + galvanized top rail
        for (su0, su1, sv0, sv1) in [
            (pu0, pu1, pv0, pv0 + 0.32), (pu0, pu1, pv1 - 0.32, pv1),
            (pu0, pu0 + 0.32, pv0, pv1), (pu1 - 0.32, pu1, pv0, pv1),
        ]:
            add_uv_box(ab, fr, su0, su1, sv0, sv1, yd, yd + 0.95, M_CONC, M_STEEL, 4.0)
            add_uv_box(ab, fr, su0, su1, sv0, sv1, yd + 1.15, yd + 1.24, M_STEEL, M_STEEL, 4.0)
    # Exposed reinforced concrete structural column grid supporting all 4 decks
    for iu in range(11):
        uc = pu0 + 2.5 + iu * ((pu1 - pu0 - 5.0) / 10.0)
        for vc in (pv0 + 1.5, 0.5 * (pv0 + pv1), pv1 - 1.5):
            add_uv_box(ab, fr, uc - 0.32, uc + 0.32, vc - 0.32, vc + 0.32,
                       yp_avg + 0.2, yp_avg + 11.8, M_CONC, M_CONC, 3.0)
    # Two external glazed stairwell & elevator cores (west & east ends of Parkhaus) + blue 'P PARKPLATZ NORD 1' sign!
    for us_c in (pu0 + 4.0, pu1 - 4.0):
        add_uv_box(ab, fr, us_c - 3.6, us_c + 3.6, pv1 - 0.2, pv1 + 4.2,
                   yp_min - 2.5, yp_avg + 14.4, M_DARK, M_STEEL, 4.0)
        add_uv_box(ab, fr, us_c - 2.8, us_c + 2.8, pv1 + 0.2, pv1 + 4.35,
                   yp_avg + 1.2, yp_avg + 13.4, M_GLASS, M_DARK, 3.0)
    add_sign_plate(ab, fr.uv_pt(pu1 - 22.0, pv1 + 0.45, yp_avg + 10.5), ev, ez, 9.0, 4.4, "park_nord", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, fr.uv_pt(pu0 + 22.0, pv0 - 0.45, yp_avg + 10.5), -ev, ez, 9.0, 4.4, "park_nord", M_ATLAS, M_DARK, 0.14)

    # 3. PARKPLATZ NORD 1 LIGHTING MASTS & PERIMETER TREES (matching 03 & 09!)
    for up in range(360, 580, 48):
        for vp in (-125.0, -90.0):
            lp = fr.uv_ground(up, vp)
            add_streetlamp(ab, lp, height=10.5, arm_dir=ev, double_arm=True)

    # 4. TOR 2 (LIEFERANTEN) GATEHOUSE ON WEST/NW CORNER + VW-WERK TRAM/BUS STOP SHELTER
    # Tor 2 near NW corner of Halle 1 (u=26, v=-38)
    y_t2 = terrain_h(*main_wxz(26.0, -38.0))
    add_uv_box(ab, fr, 20.0, 32.0, -42.0, -34.0, y_t2 - 2.0, y_t2 + 3.8, M_TRAP_D, M_STEEL, 3.0)
    add_uv_box(ab, fr, 19.8, 32.2, -41.5, -34.5, y_t2 + 1.1, y_t2 + 2.7, M_GLASS, M_DARK, 3.0)
    add_uv_box(ab, fr, 14.0, 38.0, -44.0, -32.0, y_t2 + 3.8, y_t2 + 4.5, M_VWBLUE, M_STEEL, 4.0)
    add_sign_plate(ab, fr.uv_pt(26.0, -44.2, y_t2 + 4.3), -ev, ez, 7.6, 3.4, "tor_2", M_ATLAS, M_DARK, 0.10)

    # 4B. 1:1 REAL EBO / BOstrab TRANSITION SIGNAL BESIDE VW-WERK TRAM TRACK CURVE (RAIL#509 / Ulmenstrasse!)
    #     Generic colliding 12 m shelter at (1724.3, -1044.5) REMOVED so live C++ procedural VW-Werk shelter +
    #     cantilevered DFI (PLACE 630, poles at 1730.3,-1029.4 & 1712.4,-1049.3) renders with zero overlap!
    #     Matches real photo th__Tramhaltestelle_VW-Werk,_2,_Altenbauna,_Baunatal,_Landkreis_Kassel.jpg 1:1!
    M_EBO = len(mats); mats.append(make_pbr_mat("VW_EBO_BOstrab_Atlas", "vw_ebo_bostrab_signal.jpg", None, rough_val=0.35, spec=0.42))
    M_SIG_RED = len(mats); mats.append(make_pbr_mat("VW_EBO_RedAspect", None, None, tint=(0.98, 0.08, 0.06), rough_val=0.14, emissive=(1.0, 0.08, 0.05, 3.6)))

    def _add_ebo_quad(ctr, f_dir, w_p, h_p, u0, v0, u1, v1, thick=0.03):
        f = f_dir.normalized()
        r = ez.cross(f).normalized()
        hw, hh = w_p * 0.5, h_p * 0.5
        off = f * (thick * 0.5 + 0.005)
        ab.add_quad(ctr - r * hw - ez * hh + off, ctr + r * hw - ez * hh + off,
                    ctr + r * hw + ez * hh + off, ctr - r * hw + ez * hh + off,
                    [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_EBO)
        ab.add_quad(ctr + r * hw - ez * hh - off, ctr - r * hw - ez * hh - off,
                    ctr - r * hw + ez * hh - off, ctr + r * hw + ez * hh - off,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_STEEL)

    # Exact trackside divider between RAIL#509 (1730.5,-1001.1) and Ulmenstrasse (1725.0,-997.8)
    # Signal faces NNE toward trams departing VW-Werk stop southward into the EBO section!
    sig_f = Vector((0.28, 0.96, 0.0)).normalized()  # Blender (+X=East, +Y=North) -> NNE!
    sig_r = ez.cross(sig_f).normalized()
    p_sig = fr.terrain_pt(1728.6, -1001.6)
    # Concrete signal foundation + grey steel trackside relay cabinet at base (photo _2_!)
    ab.add_beam(p_sig - ez * 0.5, p_sig + ez * 0.16, 0.55, 0.55, M_CONC)
    ab.add_beam(p_sig - sig_r * 0.42 - ez * 0.25, p_sig - sig_r * 0.42 + ez * 0.92, 0.48, 0.36, M_STEEL)
    # Main H-beam steel signal mast (h=4.35 m) + red-white-red Mastschild plate
    ab.add_beam(p_sig - ez * 0.35, p_sig + ez * 4.35, 0.14, 0.16, M_STEEL)
    _add_ebo_quad(p_sig + ez * 1.92 + sig_f * 0.10, sig_f, 0.14, 1.35, 0.04, 0.02, 0.46, 0.24)  # red-white-red Mastschild
    # Signal number "3", "EBO / BOstrab" crossed-out transition plate & top diagonal-slash plate!
    _add_ebo_quad(p_sig + ez * 2.86 + sig_f * 0.11, sig_f, 0.34, 0.34, 0.03, 0.26, 0.47, 0.48)  # "3"
    _add_ebo_quad(p_sig + ez * 3.30 + sig_f * 0.11, sig_f, 0.62, 0.38, 0.03, 0.51, 0.97, 0.77)  # "EBO / BOstrab"
    _add_ebo_quad(p_sig + ez * 3.68 + sig_f * 0.11, sig_f, 0.42, 0.34, 0.03, 0.79, 0.97, 0.98)  # So16 dot-slash
    # Iconic black rectangular Hp/Ks railway signal head (0.64 x 1.24 m) w/ glowing red Hp0 lens & sun hoods!
    hc_ebo = p_sig + ez * 4.52 + sig_f * 0.08
    ab.add_beam(hc_ebo - ez * 0.62, hc_ebo + ez * 0.62, 0.64, 0.34, M_DARK)
    for dx_l, dz_l, m_l in ((-0.15, 0.30, M_SIG_RED), (0.15, 0.30, M_DARK), (-0.15, -0.05, M_DARK), (0.15, -0.28, M_DARK)):
        lc = hc_ebo + sig_r * dx_l + ez * dz_l + sig_f * 0.18
        ab.add_cyl(lc - sig_f * 0.02, lc + sig_f * 0.04, 0.095, 0.095, 8, m_l)
        ab.add_beam(lc + ez * 0.10 + sig_f * 0.02, lc + ez * 0.10 + sig_f * 0.24, 0.20, 0.03, M_DARK)
    # Yellow trackside PZB Indusi magnet clamped right beside the right rail (photo _2_!)
    p_pzb = fr.terrain_pt(1729.8, -1001.4)
    ab.add_beam(p_pzb - sig_f * 0.45 + ez * 0.08, p_pzb + sig_f * 0.45 + ez * 0.08, 0.18, 0.14, M_YELLOW)
    # Opposite catenary mast on east side of track w/ iconic blue "T" & "Porschestr." sign (photo _2_ left!)
    p_cat = fr.terrain_pt(1733.0, -1002.2)
    ab.add_beam(p_cat - ez * 0.5, p_cat + ez * 6.8, 0.24, 0.24, M_CONC)
    _add_ebo_quad(p_cat + ez * 3.15 + sig_f * 0.14, sig_f, 0.38, 0.44, 0.53, 0.26, 0.97, 0.48)  # Blue "T"
    _add_ebo_quad(p_cat + ez * 2.58 + sig_f * 0.14, sig_f, 0.38, 0.46, 0.53, 0.02, 0.97, 0.24)  # "Porschestr."

    # 5. INDUSTRIAL PERIMETER FENCE ALONG NORDSTRASSE (ZERO BAKED TREES — live Poly Haven trees handle foliage!)
    for uf in range(60, 1120, 16):
        if 618 <= uf <= 678:
            continue
        p0 = fr.uv_ground(uf, -36.5)
        p1 = fr.uv_ground(min(1120, uf + 16), -36.5)
        ab.add_cyl(p0 - Vector((0, 0, 0.3)), p0 + Vector((0, 0, 2.4)), 0.05, 0.05, 5, M_DARK)
        for fh in (0.35, 1.35, 2.30):
            ab.add_beam(p0 + Vector((0, 0, fh)), p1 + Vector((0, 0, fh)), 0.04, 0.04, M_DARK)

    return export_modular_glb(ab, mats, "VW_Werk_Parkhaus_Streetscape", "vw_werk_parkhaus_streetscape", image_fmt="JPEG", jpeg_q=78)


# ==============================================================================
# MAIN BUILD ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("vw_werk_tor1_verwaltung",      build_tor1_verwaltung),
        ("vw_werk_halls_west",           build_halls_west),
        ("vw_werk_halls_center",         build_halls_center),
        ("vw_werk_halls_east_a49",       build_halls_east_a49),
        ("vw_werk_halls_east_otc",       build_halls_east_otc),
        ("vw_werk_kraftwerk_rail",       build_kraftwerk_rail),
        ("vw_werk_parkhaus_streetscape", build_parkhaus_streetscape),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = set(a.split("=", 1)[1].split(","))

    print("\n=== BUILDING VOLKSWAGEN WERK KASSEL (BAUNATAL) 7-GLB COMPLEX ===")
    tot_tris = 0
    tot_kb = 0.0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
        tot_kb += kb
    print(f"=== COMPLETE: {tot_tris} total tris | {tot_kb/1024.0:.2f} MB across exported GLBs ===\n")
