# -*- coding: utf-8 -*-
"""
Modular 4-GLB 3D Architectural Builder for Wave 6 — Crown Jewel of Kassel:
  1. kassel_bahnhof_wilhelmshoehe.glb       (ICE Bahnhof Kassel-Wilhelmshoehe: iconic
                                             Brandt & Asisi 96x62m pillared 'Kasseler Dach'
                                             forecourt canopy w/ 42 skylight domes, golden-ochre
                                             X-braced Querbahnsteig concourse + vaulted glass
                                             gallery, 3 arched 185m vaulted ICE platform canopies,
                                             diagonal ramps, 2 sleek white DB ICE 4 high-speed
                                             trains on exact rail tracks, KVG Tram/RegioTram hub
                                             w/ DFI displays, Atrium & flanking Wilhelmshoeher Allee)
  2. kassel_wilhelmshoeher_allee_west.glb   (Bad Wilhelmshoehe & Wilhelmshoeher Allee West
                                             imperial boulevard: 97 real HVBG LoD2 Gruenderzeit
                                             & Jugendstil villas/townhouses w/ 22cm recessed windows,
                                             3D Erker bay windows, copper turrets, mansard roofs,
                                             central KVG Tram 1 cobblestone trackbed + catenary +
                                             Tram 1 stop, double linden avenue & heritage lamps)
  3. kassel_schloss_wilhelmshoehe.glb       (UNESCO World Heritage Schloss Wilhelmshoehe:
                                             rose-ochre sandstone Corps de Logis w/ twin 6-column
                                             Ionic porticos, gilded 'WILHELMVS I EL CONDIDIT'
                                             frieze, triangular pediments, rooftop urn Attika,
                                             patinated copper-green cupola dome, curved arcaded
                                             galleries, Kirchfluegel, Weissensteinfluegel, Ballhaus
                                             w/ formal tree parterre, gravel forecourt & Lac lake)
  4. kassel_herkules_oktogon_kaskaden.glb   (Herkules Monument, Oktogon & Baroque Wasserkaskaden,
                                             radius=4500m visible across Kassel & Baunatal:
                                             weathered volcanic-tuff Oktogon w/ 8x3 arched galleries
                                             & open courtyard, central tower + tapering Pyramid +
                                             sculpted 8.25m patinated copper-green Farnese Herkules
                                             statue w/ club & lion skin at y=597m, craggy grotto,
                                             360m stepped foaming Wasserkaskaden + twin 535-step
                                             staircases + 3 curved basins + Neptunbassin +
                                             Besucherzentrum Herkules & Habichtswald conifers)

Strictly English/German identifiers and comments (ZERO Cyrillic).
Strictly ZERO blocky placeholder cars (DriveSim spawns real PBR vehicles).
"""

import os
import sys
import json
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_ROOT = "/home/user/Documents/driving-simulator.blend/models"
sys.path.insert(0, MODELS_ROOT)
sys.path.insert(0, SCRIPT_DIR)

import kvg_dfi_helper as kdfi
from wilhelmshoehe_common import (
    ANCHORS, MASKS, OBBS_JSON, AXIS_DEG, terrain_h, min_road_dist, ensure_textures,
    LocalFrame, LocalRot, make_kw_materials, export_kw_glb,
    add_sign_plate, add_recessed_window, add_gruenderzeit_villa, add_ice_train,
    add_deciduous_tree, add_conifer_tree, add_streetlamp, clear_scene, ArchBuilder,
    M_SANDSTONE, M_TUFF, M_COPPER, M_WATER, M_OCHRE_ST, M_CANOPY, M_CREAM, M_ROSE,
    M_OCHRE, M_RCLAY, M_RSLATE, M_COBBLE, M_GRAVEL, M_CONC, M_ASP, M_GRASS, M_ATLAS,
    M_WHITE, M_DARK, M_STEEL, M_GLASS, M_SKYGL, M_RED, M_YELLOW, M_GOLD, M_LAC,
    M_BRICK, M_BARK, M_LEAF1, M_LEAF2, M_PINE, M_LAMP, M_KVG_BLUE, M_KVG_GREEN,
)
from mathutils import Vector

with open(OBBS_JSON, "r") as _f:
    _ALL_OBBS = json.load(_f)["obbs"]


# ==============================================================================
# GLB 1: ICE BAHNHOF KASSEL-WILHELMSHOEHE + BAHNHOFSPLATZ + ATRIUM
# ==============================================================================
def build_bahnhof_wilhelmshoehe():
    clear_scene()
    ensure_textures()
    mats = make_kw_materials()
    fr = LocalFrame(*ANCHORS["kassel_bahnhof_wilhelmshoehe"])
    ab = ArchBuilder()
    rng = random.Random(3413110)

    # 1. ICONIC BRANDT & ASISI 'KASSELER DACH' FORECOURT CANOPY (cx=3163.2, cz=-6741.0, 95.8 x 61.8 m, deg=+4.2!)
    lr_roof = LocalRot(fr, 3163.2, -6741.0, deg=4.2)
    yr_min, yr_max, yr_avg = lr_roof.min_max_h(-48.0, 48.0, -31.0, 31.0)
    y_roof_bot = yr_avg + 13.6
    y_roof_top = yr_avg + 14.85
    # Giant flat dark-tar roof slab w/ warm golden-ochre fascia perimeter rim (05_wiki_bahnhof_2.jpg!)
    lr_roof.box(ab, -48.0, 48.0, -31.0, 31.0, y_roof_bot, y_roof_top, M_OCHRE_ST, M_ASP, 8.0, skip_bot=False)
    lr_roof.box(ab, -48.3, 48.3, -31.3, 31.3, y_roof_top - 0.35, y_roof_top + 0.30, M_OCHRE_ST, M_DARK, 6.0)
    # 42 Translucent White Hemispherical Skylight Domes (Lichtkuppeln, 7 cols x 6 rows!)
    for ix in range(7):
        ud = -39.0 + ix * 13.0
        for iy in range(6):
            vd = -24.0 + iy * 9.6
            pc = lr_roof.pt(ud, vd, y_roof_top)
            ab.add_cyl(pc, pc + Vector((0, 0, 0.42)), 1.85, 1.78, 8, M_WHITE)
            ab.add_cyl(pc + Vector((0, 0, 0.42)), pc + Vector((0, 0, 1.55)), 1.70, 0.45, 8, M_SKYGL)
    # 30 Slender Tall White Cylindrical Colonnade Columns (5 rows x 6 cols, clear over KVG tram tracks!)
    for uc in (-45.5, -27.3, -9.1, 9.1, 27.3, 45.5):
        for vc in (-28.5, -14.2, 0.0, 14.2, 28.5):
            # Leave center tram sweep slightly wider
            if abs(uc) < 12.0 and abs(vc) < 5.0:
                continue
            gy_c = terrain_h(*lr_roof.wxz(uc, vc))
            ab.add_cyl(lr_roof.pt(uc, vc, gy_c - 2.0), lr_roof.pt(uc, vc, y_roof_bot + 0.1), 0.44, 0.38, 10, M_WHITE)
            ab.add_cyl(lr_roof.pt(uc, vc, gy_c - 0.1), lr_roof.pt(uc, vc, gy_c + 1.2), 0.56, 0.48, 10, M_CONC)
            # Authentic royal-blue square platform sector signs ('F'/'E') strapped onto concrete columns (ref Wikimedia!)
            if uc in (-9.1, 9.1) and vc in (-14.2, 14.2):
                kdfi.add_column_sector_sign(
                    ab, lr_roof.pt(uc, vc, gy_c), 0.42, -lr_roof.eu,
                    -lr_roof.ev if vc > 0 else lr_roof.ev, lr_roof.pt(uc, vc, gy_c + 3.45).z,
                    mat_blue=M_KVG_BLUE, mat_white=M_WHITE, mat_silver=M_STEEL,
                    letter="F" if uc < 0 else "E", size=0.52,
                )
    # Bold 'DB Kassel-Wilhelmshoehe' signs facing North (Wilhelmshoeher Allee) & West (Bahnhofsplatz)!
    add_sign_plate(ab, lr_roof.pt(0.0, -31.5, y_roof_bot + 0.7), -lr_roof.ev, lr_roof.ez, 16.0, 2.8, "db_bahnhof_sign", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, lr_roof.pt(-48.5, 0.0, y_roof_bot + 0.7), -lr_roof.eu, lr_roof.ez, 14.0, 2.6, "db_bahnhof_sign", M_ATLAS, M_DARK, 0.14)

    # KVG TRAM 1/3/4/7 & REGIOTRAM ISLAND PLATFORMS BENEATH KASSELER DACH (terrain-following 4 segments -> zero floating!)
    for vp_t in (-18.0, -3.5, 11.5):
        for seg_i in range(4):
            u_s0 = -38.0 + seg_i * 19.0
            u_s1 = u_s0 + 19.0
            ys_min, ys_max, ys_avg = lr_roof.min_max_h(u_s0, u_s1, vp_t - 2.3, vp_t + 2.3)
            yp_s = ys_max + 0.30
            lr_roof.box(ab, u_s0, u_s1, vp_t - 2.3, vp_t + 2.3, ys_min - 2.2, yp_s, M_CONC, M_CONC, 4.0)
            lr_roof.box(ab, u_s0, u_s1, vp_t - 2.25, vp_t - 1.90, yp_s, yp_s + 0.04, M_YELLOW, M_YELLOW, 2.0)
            lr_roof.box(ab, u_s0, u_s1, vp_t + 1.90, vp_t + 2.25, yp_s, yp_s + 0.04, M_YELLOW, M_YELLOW, 2.0)
        yp = terrain_h(*lr_roof.wxz(0.0, vp_t)) + 0.35
        # Sleek glass wind shelter + authentic KVG LED DFI departure screen (1.60 x 0.70 m, ref Wikimedia!)
        lr_roof.box(ab, -7.0, 7.0, vp_t - 0.12, vp_t + 0.12, yp + 0.15, yp + 2.6, M_GLASS, M_DARK, 2.0)
        lr_roof.box(ab, -7.2, 7.2, vp_t - 1.1, vp_t + 1.1, yp + 2.6, yp + 2.78, M_DARK, M_STEEL, 2.0)
        # Authentic KVG LED DFI suspended HIGH from concrete forecourt canopy soffit facing ALONG platform (ref Wikimedia!)
        kdfi.add_kvg_hanging_dfi(
            ab, lr_roof.pt(14.0, vp_t, yp + 3.45), lr_roof.pt(14.0, vp_t, y_roof_bot + 0.05).z, -lr_roof.eu,
            lambda c, fd, w, h, th: add_sign_plate(ab, c, fd, lr_roof.ez, w, h, "kvg_dfi", M_ATLAS, M_DARK, th, double_sided=True),
            mat_silver=M_STEEL, mat_dark=M_DARK, mat_blue=M_KVG_BLUE, cab_w=1.18, cab_h=0.82,
        )

    # 2. TWO-STORY GOLDEN-OCHRE TRANSVERSE BRIDGE CONCOURSE (QUERBAHNSTEIG, cx=3135.5, cz=-6698.4, 120 x 15 m!)
    lr_qb = LocalRot(fr, 3145.0, -6702.0, deg=4.2)
    yq_min, yq_max, yq_avg = lr_qb.min_max_h(-68.0, 68.0, -8.0, 8.0)
    yq_base = yq_avg + 0.2
    lr_qb.box(ab, -66.0, 66.0, -7.2, 7.2, yq_min - 4.0, yq_base + 11.4, M_OCHRE_ST, M_ASP, 5.0)
    # Dark steel structural cornice & ground-floor arcade frieze
    lr_qb.box(ab, -66.3, 66.3, -7.5, 7.5, yq_base + 10.9, yq_base + 11.7, M_DARK, M_STEEL, 4.0)
    lr_qb.box(ab, -66.2, 66.2, -7.4, 7.4, yq_base + 5.2, yq_base + 5.75, M_DARK, M_DARK, 4.0)
    # Signature dark-steel X-bracing + 22 cm shadow-box windows along entire 132 m concourse facade (05_wiki_bahnhof_2!)
    for uk in range(-60, 62, 8):
        add_recessed_window(ab, lr_qb, "N", uk, yq_base + 6.4, yq_base + 10.2, 4.4, -7.2, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_qb, "S", uk, yq_base + 6.4, yq_base + 10.2, 4.4, 7.2, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_qb, "N", uk, yq_base + 0.6, yq_base + 4.8, 5.2, -7.2, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        # Diagonal dark steel X-truss brace on intermediate piers
        p_a = lr_qb.pt(uk - 3.6, -7.32, yq_base + 5.7)
        p_b = lr_qb.pt(uk - 2.3, -7.32, yq_base + 10.8)
        p_c = lr_qb.pt(uk - 2.3, -7.32, yq_base + 5.7)
        p_d = lr_qb.pt(uk - 3.6, -7.32, yq_base + 10.8)
        ab.add_beam(p_a, p_b, 0.14, 0.14, M_DARK)
        ab.add_beam(p_c, p_d, 0.14, 0.14, M_DARK)
    # Sweeping Translucent Vaulted Glass Gallery Roof Barrel crowning the concourse!
    n_vg = 8
    r_vg = 5.4
    for k in range(n_vg):
        a0 = math.pi * (k / n_vg)
        a1 = math.pi * ((k + 1) / n_vg)
        v0, z0 = math.cos(a0) * r_vg, yq_base + 11.4 + math.sin(a0) * 3.8
        v1, z1 = math.cos(a1) * r_vg, yq_base + 11.4 + math.sin(a1) * 3.8
        ab.add_quad(lr_qb.pt(-56.0, v0, z0), lr_qb.pt(56.0, v0, z0), lr_qb.pt(56.0, v1, z1), lr_qb.pt(-56.0, v1, z1),
                    [(0, 0), (14, 0), (14, 1), (0, 1)], M_SKYGL)
    # Grand DB Bahnhof sign mounted cleanly on Querbahnsteig north roof cornice
    add_sign_plate(ab, lr_qb.pt(-16.0, -7.55, yq_base + 12.6), -lr_qb.ev, lr_qb.ez, 13.5, 2.4, "db_bahnhof_sign", M_ATLAS, M_DARK, 0.14)
    # Broad ceremonial concrete steps from Querbahnsteig onto Bahnhofsplatz
    for st in range(5):
        lr_qb.box(ab, -22.0, 22.0, -11.2 + st * 0.8, -7.2, yq_min - 2.0, yq_base + 0.15 + st * 0.24, M_CONC, M_CONC, 3.0)

    # 3. SWEEPING ARCHED VAULTED ICE PLATFORM CANOPIES (3 LONG ISLAND HALLS ALONG EXACT RAIL TRACKS, deg=71.2!)
    # Tracks run NNW->SSE from Z=-6694 (X=3130..3190) -> Z=-6490 (X=3195..3265) -> deg=+71.2 deg!
    lr_pl = LocalRot(fr, 3165.0, -6688.0, deg=71.2)
    y_rail_base = terrain_h(3188.0, -6600.0)
    # 3 Parallel Vaulted Metallic-Silver/Bronze Island Platform Canopies (v = -28, 0, +28 m; u = 4..186 m!)
    for vp in (-26.5, 0.0, 26.5):
        # Concrete high-speed ICE platform deck (+0.96 m above rail head, 10.6 m wide, 184 m long!)
        lr_pl.box(ab, 4.0, 188.0, vp - 5.3, vp + 5.3, y_rail_base - 3.0, y_rail_base + 0.96, M_CONC, M_CONC, 5.0)
        lr_pl.box(ab, 4.0, 188.0, vp - 5.2, vp - 4.85, y_rail_base + 0.96, y_rail_base + 1.00, M_YELLOW, M_YELLOW, 2.0)
        lr_pl.box(ab, 4.0, 188.0, vp + 4.85, vp + 5.2, y_rail_base + 0.96, y_rail_base + 1.00, M_YELLOW, M_YELLOW, 2.0)
        # Iconic Curved Vaulted Canopy Roof (13.8 m wide, central translucent skylight strip!)
        n_arc = 6
        r_can = 7.4
        h_eave = y_rail_base + 6.4
        for ka in range(n_arc):
            t0 = -0.42 * math.pi + (0.84 * math.pi) * (ka / n_arc)
            t1 = -0.42 * math.pi + (0.84 * math.pi) * ((ka + 1) / n_arc)
            v0, z0 = vp + math.sin(t0) * r_can, h_eave + (math.cos(t0) - 0.25) * 3.1
            v1, z1 = vp + math.sin(t1) * r_can, h_eave + (math.cos(t1) - 0.25) * 3.1
            mat_seg = M_SKYGL if ka in (2, 3) else M_CANOPY
            ab.add_quad(lr_pl.pt(4.0, v1, z1), lr_pl.pt(184.0, v1, z1), lr_pl.pt(184.0, v0, z0), lr_pl.pt(4.0, v0, z0),
                        [(0, 0), (24, 0), (24, 1), (0, 1)], mat_seg)
            # Underside soffit
            ab.add_quad(lr_pl.pt(4.0, v0, z0 - 0.28), lr_pl.pt(184.0, v0, z0 - 0.28), lr_pl.pt(184.0, v1, z1 - 0.28), lr_pl.pt(4.0, v1, z1 - 0.28),
                        [(0, 0), (24, 0), (24, 1), (0, 1)], M_DARK)
        # Tall paired steel support columns every 24 m + suspended DB Gleis 3 indicator!
        for uc_p in range(18, 184, 24):
            ab.add_cyl(lr_pl.pt(uc_p, vp, y_rail_base + 0.9), lr_pl.pt(uc_p, vp, h_eave + 2.0), 0.36, 0.32, 8, M_STEEL)
        add_sign_plate(ab, lr_pl.pt(42.0, vp, y_rail_base + 4.3), -lr_pl.eu, lr_pl.ez, 3.6, 1.5, "db_gleis", M_ATLAS, M_DARK, 0.16, double_sided=True)
        # Signature Brandt & Asisi Monumental Diagonal Descending Ramp from Querbahnsteig -> Platform!
        r_top = lr_pl.pt(6.0, vp, y_rail_base + 6.4)
        r_bot = lr_pl.pt(46.0, vp, y_rail_base + 1.05)
        ab.add_beam(r_top, r_bot, 4.4, 0.55, M_CONC)
        for dv_r in (-2.05, 2.05):
            ab.add_beam(lr_pl.pt(6.0, vp + dv_r, y_rail_base + 7.5), lr_pl.pt(46.0, vp + dv_r, y_rail_base + 2.15), 0.14, 1.15, M_GLASS)

    # 4. TWO SLEEK FULL-LENGTH WHITE DB ICE 4 HIGH-SPEED TRAINS PARKED CLEANLY ON THE RAIL TRACKS!
    # Track 1 sits partly under canopy, Track 2 extends boldly past south canopy edge so aerodynamic nose & red stripe gleam!
    wx_t1, wz_t1 = lr_pl.wxz(18.0, -13.2)
    add_ice_train(ab, fr, wx_t1, wz_t1, deg=71.2, length=116.0, rail_y=y_rail_base + 0.05)
    wx_t2, wz_t2 = lr_pl.wxz(96.0, 13.2)
    add_ice_train(ab, fr, wx_t2, wz_t2, deg=71.2, length=116.0, rail_y=y_rail_base + 0.05)

    # 5. ATRIUM WILHELMSHOEHE & FLANKING BAHNHOFSPLATZ / WILHELMSHOEHER ALLEE BLOCKS (REAL HVBG LoD2!)
    msk = MASKS["kassel_bahnhof_wilhelmshoehe"]
    for obb in sorted(_ALL_OBBS, key=lambda x: -x["area"]):
        cx, cz = obb["cx"], obb["cz"]
        if not (msk["minX"] <= cx <= msk["maxX"] and msk["minZ"] <= cz <= msk["maxZ"]):
            continue
        if obb["area"] < 80.0:
            continue
        # Exclude the station's own Kasseler Dach, Querbahnsteig & rail canopy footprints (already hand-crafted!)
        if 3075.0 <= cx <= 3250.0 and -6785.0 <= cz <= -6515.0:
            continue
        # Atrium Wilhelmshoehe Shopping & Office Complex (cx=3037.2, cz=-6852.8 & cx=3006.4, cz=-6717.4!)
        if (3000.0 <= cx <= 3075.0 and -6880.0 <= cz <= -6820.0) or (2990.0 <= cx <= 3040.0 and -6765.0 <= cz <= -6685.0):
            lr_at = LocalRot(fr, cx, cz, obb["deg"])
            lu, lv = obb["lu"], obb["lv"]
            if lv > lu:
                lu, lv = lv, lu
                lr_at = LocalRot(fr, cx, cz, obb["deg"] + 90.0)
            hu, hv = lu * 0.5, lv * 0.5
            ya_min, ya_max, ya_avg = lr_at.min_max_h(-hu, hu, -hv, hv)
            h_at = max(11.5, min(18.5, obb["h_med"] + 2.0))
            lr_at.box(ab, -hu, hu, -hv, hv, ya_min - 3.5, ya_avg + h_at, M_WHITE, M_ASP, 6.0)
            lr_at.box(ab, -hu - 0.18, hu + 0.18, -hv - 0.18, hv + 0.18, ya_avg + h_at - 0.4, ya_avg + h_at + 0.85, M_DARK, M_STEEL, 5.0)
            # Sleek modern glazed curtain-wall bands on all 4 facades (proud_box=True!)
            n_g = max(3, min(6, int((lu - 4.0) / 7.5)))
            st_g = (lu - 4.0) / n_g
            for fl_a in range(3):
                z0_a = ya_avg + 1.0 + fl_a * (h_at - 2.0) / 3.0
                z1_a = z0_a + (h_at - 2.0) / 3.0 - 0.85
                for kg in range(n_g):
                    ug = -hu + 2.0 + (kg + 0.5) * st_g
                    add_recessed_window(ab, lr_at, "S", ug, z0_a, z1_a, st_g * 0.72, hv, M_STEEL, M_GLASS, M_CONC, 0.20, proud_box=True)
                    add_recessed_window(ab, lr_at, "N", ug, z0_a, z1_a, st_g * 0.72, -hv, M_STEEL, M_GLASS, M_CONC, 0.20, proud_box=True)
            add_sign_plate(ab, lr_at.pt(0.0, hv + 0.25, ya_avg + h_at - 1.4), lr_at.ev, lr_at.ez, 9.6, 2.8, "atrium_sign", M_ATLAS, M_DARK, 0.14)
        else:
            add_gruenderzeit_villa(ab, fr, obb, rng, commercial=(cz < -6750.0), add_erker=(obb["area"] < 650.0))

    # Crisp Bahnhofsplatz heritage streetlights (road-clearance checked; ZERO baked geometric trees — DriveSim spawns PBR trees!)
    for (tx, tz) in [
        (3075, -6742), (3088, -6732), (3062, -6760), (3238, -6724), (3254, -6738),
        (3085, -6796), (3135, -6792), (3190, -6788), (3245, -6784), (3055, -6718),
    ]:
        if min_road_dist(tx, tz) >= 5.2:
            add_streetlamp(ab, fr.terrain_pt(tx + 3.5, tz), height=8.6, arm_dir=Vector((0, -1, 0)))

    return export_kw_glb(ab, mats, "Kassel_Bahnhof_Wilhelmshoehe", "kassel_bahnhof_wilhelmshoehe")


# ==============================================================================
# GLB 2: WILHELMSHOEHER ALLEE WEST & BAD WILHELMSHOEHE GRUENDERZEIT BOULEVARD
# ==============================================================================
def build_wilhelmshoeher_allee_west():
    clear_scene()
    ensure_textures()
    mats = make_kw_materials()
    fr = LocalFrame(*ANCHORS["kassel_wilhelmshoeher_allee_west"])
    ab = ArchBuilder()
    rng = random.Random(3413120)

    msk = MASKS["kassel_wilhelmshoeher_allee_west"]
    b_list = [
        r for r in _ALL_OBBS
        if msk["minX"] <= r["cx"] <= msk["maxX"] and msk["minZ"] <= r["cz"] <= msk["maxZ"]
        and r["area"] >= 72.0
    ]
    # Build ALL 97 real HVBG LoD2 Gruenderzeit & Jugendstil villas/townhouses along Wilhelmshoeher Allee!
    for r in sorted(b_list, key=lambda x: (round(x["cx"], 1), round(x["cz"], 1))):
        # Ground-floor shops/cafes directly flanking Wilhelmshoeher Allee centerline (Z ~ -6835 +- 28m)
        z_allee = -6832.0 + (r["cx"] - 2390.0) * math.tan(math.radians(AXIS_DEG))
        on_blvd = abs(r["cz"] - z_allee) <= 32.0
        add_gruenderzeit_villa(ab, fr, r, rng, commercial=(on_blvd and r["area"] >= 180.0), add_erker=on_blvd)

    # GRAND IMPERIAL BOULEVARD: CENTRAL KVG TRAM 1 COBBLESTONE TRACKBED + CATENARY + DOUBLE LINDEN AVENUE!
    # Exact Wilhelmshoeher Allee axis across X = 2155..2625 (Z(x) = -6832.0 + (x - 2390.0) * tan(4.23 deg))
    lr_al = LocalRot(fr, 2390.0, -6832.0, deg=AXIS_DEG)
    seg_step = 16.0
    n_seg = int(464.0 / seg_step)
    for ks in range(n_seg):
        u0 = -232.0 + ks * seg_step
        u1 = u0 + seg_step
        y0 = terrain_h(*lr_al.wxz(u0, 0.0)) + 0.14
        y1 = terrain_h(*lr_al.wxz(u1, 0.0)) + 0.14
        # Central 5.4 m cobblestone KVG Tram 1 trackbed ribbon
        p0, p1 = lr_al.pt(u0, -2.7, y0), lr_al.pt(u1, -2.7, y1)
        p2, p3 = lr_al.pt(u1, 2.7, y1),  lr_al.pt(u0, 2.7, y0)
        ab.add_quad(p3, p2, p1, p0, [(0, 0), (4, 0), (4, 1.5), (0, 1.5)], M_COBBLE)
        # 4 shining steel Tram 1 running rails (two tracks at v = -1.35 +- 0.72 and +1.35 +- 0.72)
        for rv in (-2.07, -0.63, 0.63, 2.07):
            ab.add_beam(lr_al.pt(u0, rv, y0 + 0.05), lr_al.pt(u1, rv, y1 + 0.05), 0.08, 0.08, M_STEEL)
        # Overhead Tram 1 contact wires (+5.8 m)
        for wv in (-1.35, 1.35):
            ab.add_beam(lr_al.pt(u0, wv, y0 + 5.85), lr_al.pt(u1, wv, y1 + 5.85), 0.04, 0.04, M_DARK)
        # Center twin-arm catenary & heritage boulevard luminaire pole every 32 m!
        if ks % 2 == 0:
            pm = lr_al.pt(u0, 0.0, y0)
            ab.add_cyl(pm - Vector((0, 0, 0.5)), pm + Vector((0, 0, 7.2)), 0.12, 0.08, 7, M_DARK)
            ab.add_beam(pm + Vector((0, 0, 6.2)) - lr_al.ev * 2.2, pm + Vector((0, 0, 6.2)) + lr_al.ev * 2.2, 0.08, 0.08, M_DARK)
            # Heritage warm LED boulevard streetlamps on outer curb edges (v = +-10.8 m; ZERO baked geometric trees!)
            for sv in (-10.8, 10.8):
                wx_l, wz_l = lr_al.wxz(u0 + 8.0, sv)
                add_streetlamp(ab, fr.terrain_pt(wx_l, wz_l), height=7.8, arm_dir=-lr_al.ev if sv > 0 else lr_al.ev)

    # KVG TRAM 1 STOP 'KURHAUSSTRASSE / BAD WILHELMSHOEHE' (u = -20..+14 m along central boulevard!)
    ys_t = terrain_h(*lr_al.wxz(-3.0, 0.0)) + 0.34
    for sv_p in (-4.4, 4.4):
        lr_al.box(ab, -20.0, 14.0, sv_p - 1.35, sv_p + 1.35, ys_t - 1.2, ys_t, M_CONC, M_CONC, 3.0)
        lr_al.box(ab, -20.0, 14.0, sv_p - (1.2 if sv_p > 0 else -0.9), sv_p - (0.9 if sv_p > 0 else -1.2), ys_t, ys_t + 0.04, M_YELLOW, M_YELLOW, 2.0)
        # Glass passenger shelter + Haltestelle H sign + KVG LED DFI board!
        lr_al.box(ab, -6.0, 4.0, sv_p + (0.95 if sv_p > 0 else -1.10), sv_p + (1.10 if sv_p > 0 else -0.95), ys_t + 0.15, ys_t + 2.55, M_GLASS, M_DARK, 2.0)
        lr_al.box(ab, -6.2, 4.2, sv_p - 1.15, sv_p + 1.15, ys_t + 2.55, ys_t + 2.74, M_DARK, M_STEEL, 2.0)
        # ONE authentic 1.10 x 0.90 m cantilevered silver-post flag-mounted KVG DFI facing ALONG Wilhelmshoeher Allee!
        kdfi.add_kvg_dfi_pole(
            ab, lr_al.pt(-12.0, sv_p + (0.85 if sv_p > 0 else -0.85), ys_t), -lr_al.eu,
            -lr_al.ev if sv_p > 0 else lr_al.ev,
            lambda c, fd, w, h, th: add_sign_plate(ab, c, fd, lr_al.ez, w, h, "kvg_dfi", M_ATLAS, M_DARK, th, double_sided=True),
            mat_silver=M_STEEL, mat_dark=M_DARK, mat_blue=M_KVG_BLUE, mat_yellow=M_YELLOW,
            mat_white=M_WHITE, mat_green=M_KVG_GREEN, mat_red=M_RED, cab_w=1.10, cab_h=0.90,
        )

    return export_kw_glb(ab, mats, "Kassel_Wilhelmshoeher_Allee_West", "kassel_wilhelmshoeher_allee_west")


# ==============================================================================
# GLB 3: SCHLOSS WILHELMSHOEHE (UNESCO WORLD HERITAGE) + BALLHAUS + LAC LAKE
# ==============================================================================
def build_schloss_wilhelmshoehe():
    clear_scene()
    ensure_textures()
    mats = make_kw_materials()
    fr = LocalFrame(*ANCHORS["kassel_schloss_wilhelmshoehe"])
    ab = ArchBuilder()
    rng = random.Random(3413130)

    # Exact HVBG LoD2 Corps de Logis: cx=1013.9, cz=-6930.9, 21.0 m (E-W) x 79.4 m (N-S), deg=+3.7!
    lr = LocalRot(fr, 1013.9, -6930.9, deg=3.7)
    yc_min, yc_max, yc_avg = lr.min_max_h(-12.0, 12.0, -42.0, 42.0)
    y0 = max(yc_avg + 0.15, terrain_h(1013.9, -6930.9))

    # 1. GRAND CRUSHED-GRAVEL COUR D'HONNEUR & COMPACT TERRACE PODIUM (East terrace trimmed cleanly to u=+24m!)
    lr.box(ab, -56.0, 24.0, -50.0, 50.0, yc_min - 5.5, y0 + 0.08, M_SANDSTONE, M_GRAVEL, 9.0)
    # Classical sandstone balustrade rim along East terrace edge (u=+23.2..+24.0, leaving central stairs clear!)
    for (v_a, v_b) in ((-50.0, -14.5), (14.5, 50.0)):
        lr.box(ab, 23.2, 24.0, v_a, v_b, y0 + 0.08, y0 + 1.25, M_SANDSTONE, M_SANDSTONE, 3.0)
    # Gentle crushed-gravel ceremonial approach apron east of terrace following natural Bergpark meadow slope
    for k_ap in range(4):
        ua_p = 24.0 + k_ap * 8.0
        ub_p = ua_p + 8.0
        ya_p = terrain_h(*lr.wxz(ua_p, 0.0)) + 0.15
        yb_p = terrain_h(*lr.wxz(ub_p, 0.0)) + 0.15
        ab.add_quad(lr.pt(ua_p, 16.0, ya_p), lr.pt(ub_p, 16.0, yb_p), lr.pt(ub_p, -16.0, yb_p), lr.pt(ua_p, -16.0, ya_p),
                    [(0, 0), (2, 0), (2, 4), (0, 4)], M_GRAVEL)

    # 2. CENTRAL CORPS DE LOGIS (21.6 m deep x 79.4 m wide x 19.6 m main cornice, rose-ochre sandstone!)
    hu, hv = 10.8, 39.7
    # Rusticated sandstone basement plinth (-4.5 m skirt) + 3 grand neoclassical stories
    lr.box(ab, -hu - 0.35, hu + 0.35, -hv - 0.35, hv + 0.35, yc_min - 4.8, y0 + 3.2, M_SANDSTONE, M_SANDSTONE, 4.5)
    lr.box(ab, -hu, hu, -hv, hv, y0 + 3.2, y0 + 18.8, M_SANDSTONE, M_RSLATE, 5.5)
    # Horizontal classical stone stringcourses & heavy dentil cornice wrapping Corps de Logis
    for zc in (y0 + 3.2, y0 + 8.6, y0 + 14.0, y0 + 18.5):
        lr.box(ab, -hu - 0.28, hu + 0.28, -hv - 0.28, hv + 0.28, zc - 0.24, zc + 0.24, M_SANDSTONE, M_SANDSTONE, 4.0)
    # Rooftop Classical Parapet Attika (+18.8 .. +20.9 m) + 14 Sculpted Sandstone Urns (05_wiki_schloss_1.jpg!)
    lr.box(ab, -hu - 0.12, hu + 0.12, -hv - 0.12, hv + 0.12, y0 + 18.8, y0 + 20.6, M_SANDSTONE, M_SANDSTONE, 4.5)
    for vu in range(-36, 38, 6):
        for su in (-hu + 0.1, hu - 0.1):
            pu = lr.pt(su, vu, y0 + 20.6)
            ab.add_cyl(pu, pu + Vector((0, 0, 0.45)), 0.32, 0.18, 7, M_SANDSTONE)
            ab.add_cyl(pu + Vector((0, 0, 0.45)), pu + Vector((0, 0, 1.35)), 0.42, 0.22, 7, M_SANDSTONE)
    # Glazed Atrium Skylight Roof Ridge (visible in 03_sat_schloss_wilhelmshoehe_z18.png!)
    lr.box(ab, -6.5, 6.5, -35.0, 35.0, y0 + 19.0, y0 + 21.8, M_SANDSTONE, M_SKYGL, 5.0)

    # 28 cm DEEP RECESSED NEOCLASSICAL WINDOWS ALONG BOTH EAST (+u) & WEST (-u) FACADES!
    # 13 grand bays across 79.4 m (skip center 3 bays behind 6-column Ionic portico -> place portico doors/windows inside!)
    for fl, (wz0, wz1, ped) in enumerate([
        (y0 + 3.8,  y0 + 7.6,  True),   # Bel Etage tall windows w/ classical stone pediments
        (y0 + 9.4,  y0 + 13.0, True),   # Second state floor
        (y0 + 14.8, y0 + 17.5, False),  # Mezzanine attic floor
    ]):
        for vk in range(-34, 36, 5):
            if abs(vk) <= 10 and fl < 2:
                continue  # framed by monumental 6-column Ionic portico!
            add_recessed_window(ab, lr, "E", vk, wz0, wz1, 2.25, hu, M_WHITE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True, add_pediment=ped)
            add_recessed_window(ab, lr, "W", vk, wz0, wz1, 2.25, -hu, M_WHITE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True, add_pediment=ped)

    # MONUMENTAL 6-COLUMN IONIC PORTICOS + GILDED 'WILHELMVS · I · EL · CONDIDIT' PEDIMENTS (EAST & WEST!)
    for sgn in (1.0, -1.0):
        u_wall = sgn * hu
        u_col = sgn * (hu + 4.8)
        u_edge = sgn * (hu + 5.8)
        # Sweeping ceremonial sandstone steps + portico podium platform
        for st in range(7):
            u_st = sgn * (hu + 5.8 + (6 - st) * 0.65)
            lr.box(ab, min(u_wall, u_st), max(u_wall, u_st), -13.0, 13.0, yc_min - 3.0, y0 + 0.35 + st * 0.42, M_SANDSTONE, M_SANDSTONE, 4.0)
        # 6 Tall Fluted Rose-Ochre Ionic Columns (bases + tapered shafts + Ionic volute capitals!)
        for vc in (-10.5, -6.3, -2.1, 2.1, 6.3, 10.5):
            p_cb = lr.pt(u_col, vc, y0 + 3.0)
            p_ct = lr.pt(u_col, vc, y0 + 15.8)
            lr.box(ab, u_col - 0.85, u_col + 0.85, vc - 0.85, vc + 0.85, y0 + 2.8, y0 + 3.5, M_SANDSTONE, M_SANDSTONE, 2.0)
            ab.add_cyl(p_cb, p_ct, 0.68, 0.56, 12, M_SANDSTONE)
            # Ionic volute capital cushion + abacus block
            lr.box(ab, u_col - 0.78, u_col + 0.78, vc - 0.96, vc + 0.96, y0 + 15.5, y0 + 16.3, M_SANDSTONE, M_SANDSTONE, 2.0)
        # Recessed grand palace portals behind colonnade
        for vd in (-6.5, 0.0, 6.5):
            add_recessed_window(ab, lr, "E" if sgn > 0 else "W", vd, y0 + 3.5, y0 + 9.2, 3.0, u_wall, M_WHITE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True)
            add_recessed_window(ab, lr, "E" if sgn > 0 else "W", vd, y0 + 10.2, y0 + 14.2, 2.6, u_wall, M_WHITE, M_GLASS, M_SANDSTONE, 0.28, proud_box=True)
        # Classical Entablature Architrave carrying EXACT gilded 'WILHELMVS · I · EL · CONDIDIT' frieze (05_wiki_schloss_2!)
        lr.box(ab, min(u_wall, u_edge), max(u_wall, u_edge), -12.6, 12.6, y0 + 16.2, y0 + 18.8, M_SANDSTONE, M_SANDSTONE, 4.0)
        add_sign_plate(ab, lr.pt(u_edge + sgn * 0.16, 0.0, y0 + 17.5), lr.eu * sgn, lr.ez, 23.0, 2.35, "schloss_frieze", M_ATLAS, M_SANDSTONE, 0.10)
        # Sculpted 3D Triangular Sandstone Pediment (Portikusgiebel, +18.8 .. +24.4 m!)
        p_l = lr.pt(u_edge, -13.0, y0 + 18.8)
        p_r = lr.pt(u_edge, 13.0, y0 + 18.8)
        p_a = lr.pt(u_edge, 0.0, y0 + 24.4)
        p_lb = lr.pt(u_wall, -13.0, y0 + 18.8)
        p_rb = lr.pt(u_wall, 13.0, y0 + 18.8)
        p_ab = lr.pt(u_wall, 0.0, y0 + 24.4)
        if sgn > 0:
            ab.add_tri(p_r, p_l, p_a, [(0, 0), (6, 0), (3, 2)], M_SANDSTONE)
            ab.add_quad(p_l, p_lb, p_ab, p_a, [(0, 0), (2, 0), (2, 4), (0, 4)], M_RSLATE)
            ab.add_quad(p_rb, p_r, p_a, p_ab, [(0, 0), (2, 0), (2, 4), (0, 4)], M_RSLATE)
        else:
            ab.add_tri(p_l, p_r, p_a, [(0, 0), (6, 0), (3, 2)], M_SANDSTONE)
            ab.add_quad(p_lb, p_l, p_a, p_ab, [(0, 0), (2, 0), (2, 4), (0, 4)], M_RSLATE)
            ab.add_quad(p_r, p_rb, p_ab, p_a, [(0, 0), (2, 0), (2, 4), (0, 4)], M_RSLATE)
        # Raking stone pediment cornice trim beams
        ab.add_beam(p_l, p_a, 0.55, 0.55, M_SANDSTONE)
        ab.add_beam(p_r, p_a, 0.55, 0.55, M_SANDSTONE)

    # ICONIC PATINATED COPPER-GREEN CLASSICAL CUPOLA DOME & GILDED FINIAL CROWNING CORPS DE LOGIS!
    pc_d = lr.pt(0.0, 0.0, y0 + 20.5)
    # Octagonal sandstone drum with tall arched lantern windows
    ab.add_cyl(pc_d, pc_d + Vector((0, 0, 5.2)), 8.6, 8.4, 12, M_SANDSTONE)
    ab.add_cyl(pc_d + Vector((0, 0, 1.2)), pc_d + Vector((0, 0, 4.2)), 8.65, 8.65, 12, M_GLASS)
    # Stepped curved verdigris copper-green dome (M_COPPER!)
    dome_rings = [(5.2, 8.5), (7.6, 7.6), (10.0, 5.8), (11.8, 3.2), (12.8, 1.4)]
    for kr in range(len(dome_rings) - 1):
        z0_d, r0_d = dome_rings[kr]
        z1_d, r1_d = dome_rings[kr + 1]
        ab.add_cyl(pc_d + Vector((0, 0, z0_d)), pc_d + Vector((0, 0, z1_d)), r0_d, r1_d, 16, M_COPPER)
    # Copper cupola lantern & gilded imperial orb/finial spire!
    ab.add_cyl(pc_d + Vector((0, 0, 12.8)), pc_d + Vector((0, 0, 15.6)), 1.35, 1.25, 10, M_SANDSTONE)
    ab.add_cyl(pc_d + Vector((0, 0, 15.6)), pc_d + Vector((0, 0, 17.4)), 1.45, 0.20, 10, M_COPPER)
    ab.add_cyl(pc_d + Vector((0, 0, 17.4)), pc_d + Vector((0, 0, 19.2)), 0.14, 0.05, 6, M_GOLD)

    # 3. TWIN CURVED ARCADED CONNECTING GALLERIES + KIRCHFLUEGEL (NORTH) & WEISSENSTEINFLUEGEL (SOUTH)!
    # Exact HVBG LoD2 side wings: Kirchfluegel (980.5, -7002.9, 50x21m, +24.4deg) & Weissensteinfluegel (970.4, -6863.5, 51x21m, -16.4deg)
    wing_defs = [
        ("Kirchfluegel",        980.5, -7002.9, 50.0, 21.2,  24.4, 17.6),
        ("Weissensteinfluegel", 970.4, -6863.5, 51.0, 21.4, -16.4, 17.6),
    ]
    for wname, wcx, wcz, wlu, wlv, wdeg, wh in wing_defs:
        lr_w = LocalRot(fr, wcx, wcz, deg=wdeg)
        hwu, hwv = wlu * 0.5, wlv * 0.5
        yw_min, yw_max, yw_avg = lr_w.min_max_h(-hwu, hwu, -hwv, hwv)
        yw0 = max(yw_avg, y0 - 0.5)
        lr_w.box(ab, -hwu - 0.25, hwu + 0.25, -hwv - 0.25, hwv + 0.25, yw_min - 4.8, yw0 + 2.8, M_SANDSTONE, M_SANDSTONE, 4.5)
        lr_w.box(ab, -hwu, hwu, -hwv, hwv, yw0 + 2.8, yw0 + wh, M_SANDSTONE, M_RSLATE, 5.5)
        lr_w.box(ab, -hwu - 0.25, hwu + 0.25, -hwv - 0.25, hwv + 0.25, yw0 + wh - 0.3, yw0 + wh + 0.4, M_SANDSTONE, M_SANDSTONE, 4.0)
        # Hipped dark-slate neoclassical roof
        e_y, r_y = yw0 + wh + 0.3, yw0 + wh + 4.4
        n0, n1 = lr_w.pt(-hwu - 0.4, -hwv - 0.4, e_y), lr_w.pt(hwu + 0.4, -hwv - 0.4, e_y)
        s0, s1 = lr_w.pt(-hwu - 0.4, hwv + 0.4, e_y), lr_w.pt(hwu + 0.4, hwv + 0.4, e_y)
        r0, r1 = lr_w.pt(-hwu + 6.5, 0.0, r_y), lr_w.pt(hwu - 6.5, 0.0, r_y)
        ab.add_quad(n1, n0, r0, r1, [(0, 0), (10, 0), (10, 3), (0, 3)], M_RSLATE)
        ab.add_quad(s0, s1, r1, r0, [(0, 0), (10, 0), (10, 3), (0, 3)], M_RSLATE)
        ab.add_tri(n0, s0, r0, [(0, 0), (5, 0), (2.5, 3)], M_RSLATE)
        ab.add_tri(s1, n1, r1, [(0, 0), (5, 0), (2.5, 3)], M_RSLATE)
        # 28 cm recessed windows along both wing facades
        for fl_w, (wz0, wz1) in enumerate([(yw0 + 3.4, yw0 + 7.0), (yw0 + 8.6, yw0 + 12.0), (yw0 + 13.6, yw0 + 16.2)]):
            for uk in range(-20, 22, 5):
                add_recessed_window(ab, lr_w, "N", uk, wz0, wz1, 2.1, -hwv, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True, add_pediment=(fl_w == 0))
                add_recessed_window(ab, lr_w, "S", uk, wz0, wz1, 2.1, hwv, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True, add_pediment=(fl_w == 0))

    # Twin Curved Arcaded Connecting Galleries smoothly bridging Corps de Logis -> Side Wings!
    for (gcx, gcz, gdeg) in ((1009.5, -6980.0, -28.0), (1002.5, -6881.5, 34.0)):
        lr_g = LocalRot(fr, gcx, gcz, deg=gdeg)
        yg_min, _, yg_avg = lr_g.min_max_h(-8.0, 8.0, -18.0, 18.0)
        lr_g.box(ab, -7.8, 7.8, -17.5, 17.5, yg_min - 4.5, y0 + 15.2, M_SANDSTONE, M_RSLATE, 5.0)
        for vk in range(-12, 14, 6):
            add_recessed_window(ab, lr_g, "E", vk, y0 + 3.2, y0 + 8.2, 3.0, 7.8, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True)
            add_recessed_window(ab, lr_g, "W", vk, y0 + 3.2, y0 + 8.2, 3.0, -7.8, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True)
            add_recessed_window(ab, lr_g, "E", vk, y0 + 9.6, y0 + 13.4, 2.4, 7.8, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True)
            add_recessed_window(ab, lr_g, "W", vk, y0 + 9.6, y0 + 13.4, 2.4, -7.8, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True)

    # 4. BALLHAUS (cx=986.3, cz=-7080.2, 18.9 x 35.0 m, h=13.2 m) + FORMAL TREE-GRID PARTERRE (03_sat_schloss!)
    lr_bh = LocalRot(fr, 986.3, -7080.2, deg=-1.3)
    yb_min, _, yb_avg = lr_bh.min_max_h(-9.5, 9.5, -17.5, 17.5)
    lr_bh.box(ab, -9.5, 9.5, -17.5, 17.5, yb_min - 4.0, yb_avg + 10.6, M_SANDSTONE, M_RSLATE, 5.0)
    # Hipped dark-slate Ballhaus roof
    n0, n1 = lr_bh.pt(-10.0, -18.0, yb_avg + 10.6), lr_bh.pt(10.0, -18.0, yb_avg + 10.6)
    s0, s1 = lr_bh.pt(-10.0, 18.0, yb_avg + 10.6), lr_bh.pt(10.0, 18.0, yb_avg + 10.6)
    r0, r1 = lr_bh.pt(0.0, -11.5, yb_avg + 14.5), lr_bh.pt(0.0, 11.5, yb_avg + 14.5)
    ab.add_quad(n0, s0, r1, r0, [(0, 0), (8, 0), (8, 3), (0, 3)], M_RSLATE)
    ab.add_quad(s1, n1, r0, r1, [(0, 0), (8, 0), (8, 3), (0, 3)], M_RSLATE)
    ab.add_tri(n1, n0, r0, [(0, 0), (4, 0), (2, 3)], M_RSLATE)
    ab.add_tri(s0, s1, r1, [(0, 0), (4, 0), (2, 3)], M_RSLATE)
    for vk in range(-12, 14, 6):
        add_recessed_window(ab, lr_bh, "E", vk, yb_avg + 2.2, yb_avg + 8.4, 2.8, 9.5, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True, add_pediment=True)
        add_recessed_window(ab, lr_bh, "W", vk, yb_avg + 2.2, yb_avg + 8.4, 2.8, -9.5, M_WHITE, M_GLASS, M_SANDSTONE, 0.26, proud_box=True, add_pediment=True)
    # Ballhaus parterre left clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    # 5. REFLECTING 'LAC' LAKE (X=1150..1310, Z=-6870..-6770, visible bottom-right of 03_sat_schloss!)
    # Sculpted curved lake surface elevated cleanly above depression center w/ natural embankment skirt!
    y_lac = max(terrain_h(1185.0, -6835.0), terrain_h(1225.0, -6820.0), terrain_h(1265.0, -6805.0)) + 0.45
    for (lx, lz, rx) in ((1198.0, -6832.0, 56.0), (1256.0, -6810.0, 48.0)):
        ab.add_cyl(fr.pt(lx, lz, y_lac - 4.5), fr.pt(lx, lz, y_lac - 0.08), rx + 2.5, rx + 1.5, 24, M_GRASS)
        ab.add_cyl(fr.pt(lx, lz, y_lac - 0.15), fr.pt(lx, lz, y_lac), rx, rx, 24, M_LAC)

    # UNESCO World Heritage Bergpark Wilhelmshoehe stele totem on East palace promenade!
    p_st = fr.terrain_pt(1056.0, -6928.0)
    add_sign_plate(ab, p_st + Vector((0, 0, 2.3)), Vector((1, 0, 0)), Vector((0, 0, 1)), 1.6, 3.8, "unesco_bergpark", M_ATLAS, M_DARK, 0.22, double_sided=True)

    # Bergpark meadows left clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_kw_glb(ab, mats, "Kassel_Schloss_Wilhelmshoehe", "kassel_schloss_wilhelmshoehe")


# ==============================================================================
# GLB 4: HERKULES MONUMENT, OKTOGON & BAROQUE WASSERKASKADEN (RADIUS 4500 m!)
# ==============================================================================
def build_herkules_oktogon_kaskaden():
    clear_scene()
    ensure_textures()
    mats = make_kw_materials()
    fr = LocalFrame(*ANCHORS["kassel_herkules_oktogon_kaskaden"])
    ab = ArchBuilder()
    rng = random.Random(3413140)

    # Exact HVBG LoD2 Oktogon center (-597.5, -7050.0) & exact Herkules->Schloss Imperial Axis (+4.23 deg!)
    lr = LocalRot(fr, -597.5, -7050.0, deg=AXIS_DEG)
    y_okt = terrain_h(-597.5, -7050.0)   # ~527.1 m summit elevation!

    # Helper to build hollow octagonal rings with outward & inward faces + top/bottom caps!
    def add_oct_ring(r_in, r_out, z_bot, z_top, mat_side, mat_top=None, uv_s=5.5, rot_off=22.5):
        if mat_top is None:
            mat_top = mat_side
        n = 8
        for k in range(n):
            a0 = math.radians(rot_off + k * 45.0)
            a1 = math.radians(rot_off + (k + 1) * 45.0)
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            # Outer wall (outward normal): clockwise order around +Z -> p1 -> p0!
            po0_b, po1_b = lr.pt(r_out * c0, r_out * s0, z_bot), lr.pt(r_out * c1, r_out * s1, z_bot)
            po0_t, po1_t = lr.pt(r_out * c0, r_out * s0, z_top), lr.pt(r_out * c1, r_out * s1, z_top)
            elen = math.hypot(r_out * (c1 - c0), r_out * (s1 - s0))
            du, dh = elen / uv_s, (z_top - z_bot) / uv_s
            # Check orientation: in lr, (u, v) has +v = South (-Y_bl), so increasing angle (cos, sin) goes CLOCKWISE in Blender XY!
            # Wait: check! u=cos(a), v=sin(a) -> Blender X=cos(a), Y=-sin(a) -> CLOCKWISE as a increases!
            # For clockwise p0 -> p1 around +Z, (p1 - p0) x (+Z) points OUTWARD!
            # So outward quad is (po0_b, po1_b, po1_t, po0_t)! Let's verify: (p1-p0) x (0,0,1) = outward! YES!
            ab.add_quad(po0_b, po1_b, po1_t, po0_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)
            if r_in > 0.1:
                pi0_b, pi1_b = lr.pt(r_in * c0, r_in * s0, z_bot), lr.pt(r_in * c1, r_in * s1, z_bot)
                pi0_t, pi1_t = lr.pt(r_in * c0, r_in * s0, z_top), lr.pt(r_in * c1, r_in * s1, z_top)
                # Inner wall faces INWARD -> reverse order (pi1_b, pi0_b, pi0_t, pi1_t)
                ab.add_quad(pi1_b, pi0_b, pi0_t, pi1_t, [(0, 0), (du, 0), (du, dh), (0, dh)], mat_side)
                # Top deck ring faces UP (+Z): (po0_t, po1_t, pi1_t, pi0_t) -> check: (po1-po0) x (pi0-po0) = CW x inward = +Z UP!
                ab.add_quad(po0_t, po1_t, pi1_t, pi0_t, [(0, 0), (du, 0), (du, (r_out - r_in) / uv_s), (0, (r_out - r_in) / uv_s)], mat_top)
            else:
                ctr_t = lr.pt(0.0, 0.0, z_top)
                ab.add_tri(po0_t, po1_t, ctr_t, [(0, 0), (du, 0), (du * 0.5, r_out / uv_s)], mat_top)

    # 1. MASSIVE STEPPED VOLCANIC-TUFF BAROQUE OKTOGON (73 m outer diameter, grounded -10 m deep into summit!)
    add_oct_ring(0.0,  37.8, y_okt - 10.5, y_okt + 1.8, M_TUFF, M_GRAVEL, 6.0)
    add_oct_ring(13.5, 34.8, y_okt + 1.8,  y_okt + 6.2, M_TUFF, M_TUFF, 5.5)
    # Main Two-Story Classical Arcaded Stone Gallery Ring (inner open courtyard R=14.2 m, outer R=31.5 m, +6.2..+20.5 m!)
    add_oct_ring(14.2, 31.5, y_okt + 6.2,  y_okt + 20.2, M_TUFF, M_GRAVEL, 5.5)
    # Projecting heavy Baroque cornice & octagonal stone parapet balustrade (+20.2..+22.4 m!)
    add_oct_ring(13.8, 32.3, y_okt + 19.6, y_okt + 20.6, M_TUFF, M_TUFF, 5.0)
    add_oct_ring(30.4, 31.8, y_okt + 20.6, y_okt + 22.3, M_TUFF, M_TUFF, 4.0)
    add_oct_ring(14.0, 15.2, y_okt + 20.6, y_okt + 22.0, M_TUFF, M_TUFF, 4.0)

    # 8 x 3 = 24 DEEP RECESSED CLASSICAL GALLERY ARCHED PORTALS + COUPLED GIANT STONE PILASTERS (05_wiki_herkules_1.jpg!)
    for k in range(8):
        a0 = math.radians(22.5 + k * 45.0)
        a1 = math.radians(22.5 + (k + 1) * 45.0)
        am = 0.5 * (a0 + a1)
        # Tangent along face & outward normal in (u, v)
        nx_f, nz_f = math.cos(am), math.sin(am)
        tx_f, tz_f = -math.sin(am), math.cos(am)
        r_face = 31.5 * math.cos(math.radians(22.5))  # exact apothem of octagon!
        for bay in (-7.2, 0.0, 7.2):
            # Dark recessed tall arched gallery niche (3.4 m wide x 10.5 m tall!) slightly proud of wall face
            uc = r_face * nx_f + bay * tx_f
            vc = r_face * nz_f + bay * tz_f
            # Recessed dark arch shadow back + deep tuff voussoir surround + coupled stone pilasters
            p_c = lr.pt(uc, vc, y_okt + 7.5)
            nv = (lr.eu * nx_f + lr.ev * nz_f).normalized()
            tv = (lr.eu * tx_f + lr.ev * tz_f).normalized()
            uv = lr.ez
            # Outward check: ensure tv x uv = +nv!
            if tv.cross(uv).dot(nv) < 0:
                tv = -tv
            # Dark recessed portal back (+0.08 m clear of outer face) framed by 0.9 m proud stone piers!
            hw_a, hh_a = 1.65, 10.2
            ab.add_quad(p_c - tv * hw_a + nv * 0.08, p_c + tv * hw_a + nv * 0.08,
                        p_c + tv * hw_a + uv * hh_a + nv * 0.08, p_c - tv * hw_a + uv * hh_a + nv * 0.08,
                        [(0, 0), (1, 0), (1, 2), (0, 2)], M_DARK)
            # Paired projecting giant rusticated stone pilasters flanking each arcade arch!
            for sp in (-hw_a - 0.55, hw_a + 0.55):
                pb = p_c + tv * sp + nv * 0.48
                ab.add_beam(pb - uv * 1.2, pb + uv * (hh_a + 1.8), 1.05, 0.95, M_TUFF)
            # Heavy horizontal architrave lintel & keystone cap above arch
            ab.add_beam(p_c - tv * (hw_a + 0.9) + uv * (hh_a + 0.45) + nv * 0.45,
                        p_c + tv * (hw_a + 0.9) + uv * (hh_a + 0.45) + nv * 0.45, 0.95, 0.95, M_TUFF)

    # 2. MONUMENTAL CENTRAL EAST TOWER + TAPERING VOLCANIC-STONE PYRAMID + 8.25 m COPPER-GREEN HERKULES!
    # Exact HVBG LoD2 position: cx=-579.3, cz=-7048.8 -> local u = +18.2, v = 0.0 (sitting on East Oktogon gallery!)
    tu_c = 18.2
    # A. Massive Square Rusticated Tower Base (15.0 x 15.0 m, +20.0 .. +34.5 m!)
    lr.box(ab, tu_c - 7.5, tu_c + 7.5, -7.5, 7.5, y_okt + 16.0, y_okt + 34.5, M_TUFF, M_TUFF, 5.0)
    lr.box(ab, tu_c - 8.1, tu_c + 8.1, -8.1, 8.1, y_okt + 33.8, y_okt + 35.1, M_TUFF, M_TUFF, 4.5)
    # Recessed grand classical arch on East & West tower faces
    add_recessed_window(ab, lr, "E", 0.0, y_okt + 22.0, y_okt + 31.5, 5.2, tu_c + 7.5, M_TUFF, M_DARK, M_TUFF, 0.45, proud_box=True)
    add_recessed_window(ab, lr, "W", 0.0, y_okt + 22.0, y_okt + 31.5, 5.2, tu_c - 7.5, M_TUFF, M_DARK, M_TUFF, 0.45, proud_box=True)

    # B. STEEP TAPERING VOLCANIC-STONE PYRAMID (Pyramide, +35.0 .. +58.5 m! 05_wiki_herkules_1.jpg!)
    pyr_h0, pyr_h1 = y_okt + 35.0, y_okt + 58.5
    pw0, pw1 = 6.6, 1.85
    pb00, pb10, pb11, pb01 = lr.pt(tu_c - pw0, -pw0, pyr_h0), lr.pt(tu_c + pw0, -pw0, pyr_h0), lr.pt(tu_c + pw0, pw0, pyr_h0), lr.pt(tu_c - pw0, pw0, pyr_h0)
    pt00, pt10, pt11, pt01 = lr.pt(tu_c - pw1, -pw1, pyr_h1), lr.pt(tu_c + pw1, -pw1, pyr_h1), lr.pt(tu_c + pw1, pw1, pyr_h1), lr.pt(tu_c - pw1, pw1, pyr_h1)
    ab.add_quad(pb10, pb00, pt00, pt10, [(0, 0), (3, 0), (1, 5), (0, 5)], M_TUFF)  # North slope
    ab.add_quad(pb01, pb11, pt11, pt01, [(0, 0), (3, 0), (1, 5), (0, 5)], M_TUFF)  # South slope
    ab.add_quad(pb11, pb10, pt10, pt11, [(0, 0), (3, 0), (1, 5), (0, 5)], M_TUFF)  # East slope (facing Kassel!)
    ab.add_quad(pb00, pb01, pt01, pt00, [(0, 0), (3, 0), (1, 5), (0, 5)], M_TUFF)  # West slope
    ab.add_quad(pt01, pt11, pt10, pt00, [(0, 0), (1, 0), (1, 1), (0, 1)], M_TUFF)
    # 3 Vertical Arched Viewing Windows ascending the East face of the Pyramid (05_wiki_herkules_1.jpg!)
    for idx_w, frac in enumerate((0.24, 0.50, 0.74)):
        z_w = pyr_h0 + (pyr_h1 - pyr_h0) * frac
        u_w = tu_c + pw0 * (1.0 - frac) + pw1 * frac + 0.14
        lr.box(ab, u_w - 0.18, u_w + 0.22, -0.95, 0.95, z_w - 1.2, z_w + 1.2, M_GLASS, M_TUFF, 2.0)

    # C. PATINATED COPPER/STONE SUMMIT PEDESTAL LANTERN (+58.5 .. +62.6 m)
    p_ped = lr.pt(tu_c, 0.0, pyr_h1)
    ab.add_cyl(p_ped, p_ped + Vector((0, 0, 3.4)), 2.05, 1.85, 12, M_COPPER)
    ab.add_cyl(p_ped + Vector((0, 0, 3.4)), p_ped + Vector((0, 0, 4.1)), 2.25, 1.95, 12, M_COPPER)

    # D. ICONIC SCULPTED 8.25 m PATINATED VERDIGRIS COPPER-GREEN FARNESE HERKULES STATUE (+62.6 .. +70.85 m -> y ~ 598 m!)
    # Faces straight East (+eu, +4.23 deg) overlooking Kassel & Baunatal!
    yh = pyr_h1 + 4.1
    def h_pt(du, dv, dz):
        return lr.pt(tu_c + du, dv, yh + dz)
    # Muscular contrapposto legs (right weight-bearing leg + left slightly forward bent leg!)
    ab.add_cyl(h_pt(0.0,  0.58, 0.0),  h_pt(0.05,  0.54, 2.0),  0.46, 0.42, 10, M_COPPER)  # Right lower leg
    ab.add_cyl(h_pt(0.05, 0.54, 2.0),  h_pt(0.0,   0.46, 4.0),  0.48, 0.52, 10, M_COPPER)  # Right thigh
    ab.add_cyl(h_pt(0.35, -0.68, 0.0), h_pt(0.45, -0.62, 1.9),  0.44, 0.40, 10, M_COPPER)  # Left lower leg (stepped forward!)
    ab.add_cyl(h_pt(0.45, -0.62, 1.9), h_pt(0.05, -0.44, 4.0),  0.46, 0.52, 10, M_COPPER)  # Left thigh
    # Heroic pelvis, muscular tapered torso & broad shoulders
    ab.add_cyl(h_pt(0.0, 0.0, 3.7), h_pt(0.0, 0.0, 4.9), 0.92, 0.88, 12, M_COPPER)          # Hips / waist
    ab.add_cyl(h_pt(0.0, 0.0, 4.8), h_pt(0.08, 0.0, 6.75), 0.90, 1.22, 12, M_COPPER)        # Broad hero chest
    ab.add_cyl(h_pt(0.08, -1.25, 6.45), h_pt(0.08, 1.25, 6.45), 0.50, 0.50, 10, M_COPPER)   # Shoulders
    # Neck & bearded head looking out across Kassel
    ab.add_cyl(h_pt(0.12, 0.0, 6.7), h_pt(0.18, 0.0, 7.2), 0.38, 0.35, 10, M_COPPER)
    ab.add_cyl(h_pt(0.20, 0.0, 7.15), h_pt(0.20, 0.0, 8.25), 0.52, 0.44, 12, M_COPPER)
    # Right arm bent behind back/hip (classic Farnese Herkules pose!)
    ab.add_cyl(h_pt(0.0, 1.20, 6.45), h_pt(-0.35, 1.48, 5.15), 0.36, 0.30, 8, M_COPPER)
    ab.add_cyl(h_pt(-0.35, 1.48, 5.15), h_pt(-0.55, 0.72, 4.25), 0.30, 0.25, 8, M_COPPER)
    # Left arm resting over draped Nemean lion skin & tall gnarled wooden club!
    ab.add_cyl(h_pt(0.10, -1.20, 6.45), h_pt(0.25, -1.52, 5.35), 0.36, 0.32, 8, M_COPPER)
    ab.add_cyl(h_pt(0.25, -1.52, 5.35), h_pt(0.15, -1.42, 4.10), 0.32, 0.28, 8, M_COPPER)
    # Tall gnarled Herkules Club + draped Nemean Lion Skin support column on left (-v) side!
    ab.add_cyl(h_pt(0.12, -1.52, 0.0), h_pt(0.18, -1.48, 5.25), 0.48, 0.62, 10, M_COPPER)
    ab.add_cyl(h_pt(0.16, -1.48, 2.2), h_pt(0.22, -1.45, 5.45), 0.72, 0.58, 10, M_COPPER)  # Draped lion pelt!

    # 3. RIESENSCHLOSS / VEXIERWASSER CRAGGY GROTTO TERRACE (u = 37..92 m directly east of Oktogon!)
    for ku in range(4):
        ug0 = 37.0 + ku * 13.5
        ug1 = ug0 + 14.0
        yg = terrain_h(*lr.wxz(0.5 * (ug0 + ug1), 0.0))
        hw_g = 24.0 - ku * 2.5
        lr.box(ab, ug0, ug1, -hw_g, hw_g, yg - 6.0, yg + 1.8, M_TUFF, M_TUFF, 5.0)
        # Craggy jagged volcanic rock flanking bastions (05_wiki_herkules_1.jpg!)
        for sv in (-1.0, 1.0):
            lr.box(ab, ug0 + 1.0, ug1 - 1.0, sv * (hw_g - 5.0), sv * (hw_g + 1.5), yg - 4.0, yg + 5.2 + (ku % 2) * 1.4, M_TUFF, M_TUFF, 4.0)
        # Foaming central grotto water chute
        lr.box(ab, ug0, ug1, -5.5, 5.5, yg + 1.5, yg + 1.95, M_WATER, M_WATER, 4.0)

    # 4. SWEEPING 360-METER BAROQUE WASSERKASKADEN + TWIN 535-STEP STAIRCASES + 3 CURVED BASINS (u = 92..442 m!)
    # Every single cascade tier samples exact DriveSim terrain_h(wx, wz) along the 122 m hillside descent!
    n_tiers = 28
    u_start, u_end = 92.0, 442.0
    du_t = (u_end - u_start) / float(n_tiers)
    basin_tiers = {6, 13, 20}  # 3 Iconic Widened Curved Baroque Intermediate Basins (04_sat_herkules_kaskaden!)
    for kt in range(n_tiers):
        ua = u_start + kt * du_t
        ub = ua + du_t
        ya = terrain_h(*lr.wxz(ua, 0.0)) + 0.55
        yb = terrain_h(*lr.wxz(ub, 0.0)) + 0.55
        y_top = max(ya, yb)
        y_low = min(ya, yb)
        is_basin = (kt in basin_tiers)
        w_wat = 13.5 if is_basin else 6.8
        w_tot = 22.0 if is_basin else 14.5
        # Solid dark volcanic-tuff stepped stone weir + deep -5.5 m mountain retaining skirt (ZERO floating!)
        lr.box(ab, ua, ub + 0.4, -w_tot, w_tot, y_low - 5.5, y_top, M_TUFF, M_TUFF, 5.0)
        # Twin flanking stone staircase balustrade walls (535-step grand Baroque Treppen!)
        for sv in (-1.0, 1.0):
            lr.box(ab, ua, ub + 0.2, sv * (w_wat + 0.4), sv * (w_wat + 1.6), y_top - 0.5, y_top + 1.45, M_TUFF, M_TUFF, 3.5)
            lr.box(ab, ua, ub + 0.2, sv * (w_tot - 1.3), sv * w_tot, y_top - 0.5, y_top + 1.65, M_TUFF, M_TUFF, 3.5)
        # Shimmering foaming turquoise-white horizontal basin pool + vertical spilling waterfall curtain!
        lr.box(ab, ua + 0.2, ub - 0.1, -w_wat, w_wat, y_top - 0.2, y_top + 0.14, M_WATER, M_WATER, 4.5)
        # Vertical foaming waterfall curtain spilling down the East step drop!
        if kt < n_tiers - 1:
            y_next = terrain_h(*lr.wxz(ub + du_t * 0.5, 0.0)) + 0.55
            if y_top > y_next + 0.25:
                ab.add_quad(lr.pt(ub + 0.45, w_wat - 0.3, y_next - 0.3), lr.pt(ub + 0.45, -w_wat + 0.3, y_next - 0.3),
                            lr.pt(ub + 0.45, -w_wat + 0.3, y_top + 0.14), lr.pt(ub + 0.45, w_wat - 0.3, y_top + 0.14),
                            [(0, 0), (2, 0), (2, 1.5), (0, 1.5)], M_WATER)

    # 5. DRAMATIC CRAGGY CLIFF WATERFALL & DOUBLE-LOBED NEPTUNBASSIN (u = 442..516 m, 05_wiki_kaskaden_1.jpg!)
    y_nep = terrain_h(*lr.wxz(478.0, 0.0)) + 0.25
    # Sculpted tapered organic volcanic basalt cliff crags flanking the grand lower waterfall curtain!
    for sv in (-1.0, 1.0):
        pc_cr = lr.pt(441.0, sv * 17.5, y_nep - 4.5)
        ab.add_cyl(pc_cr, pc_cr + Vector((0, 0, 11.5)), 8.2, 5.4, 7, M_TUFF)
        ab.add_cyl(pc_cr + Vector((0, sv * 2.5, 8.5)), pc_cr + Vector((0, sv * 2.0, 16.5)), 5.0, 1.8, 7, M_TUFF)
        ab.add_cyl(pc_cr + Vector((2.5, sv * -2.2, 6.0)), pc_cr + Vector((2.0, sv * -2.0, 13.0)), 4.2, 1.4, 6, M_TUFF)
    # Broad curved waterfall cliff apron spilling into Neptunbassin
    ab.add_quad(lr.pt(446.0, 12.0, y_nep - 0.2), lr.pt(446.0, -12.0, y_nep - 0.2),
                lr.pt(443.5, -11.5, y_nep + 9.2), lr.pt(443.5, 11.5, y_nep + 9.2),
                [(0, 0), (3, 0), (3, 2), (0, 2)], M_WATER)
    # Iconic double-lobed emerald-turquoise Neptunbassin + curved stone coping & viewing gravel promenade!
    for (u_nb, v_nb, r_nb) in ((474.0, -14.0, 26.0), (474.0, 14.0, 26.0), (470.0, 0.0, 24.0)):
        ab.add_cyl(lr.pt(u_nb, v_nb, y_nep - 4.5), lr.pt(u_nb, v_nb, y_nep + 0.25), r_nb + 2.2, r_nb + 2.0, 20, M_TUFF)
        ab.add_cyl(lr.pt(u_nb, v_nb, y_nep + 0.20), lr.pt(u_nb, v_nb, y_nep + 0.36), r_nb, r_nb, 20, M_WATER)
    # Eastern gravel viewing apron overlooking Schloss Wilhelmshoehe!
    lr.box(ab, 494.0, 520.0, -34.0, 34.0, y_nep - 5.0, y_nep + 0.22, M_TUFF, M_GRAVEL, 6.0)

    # 6. BESUCHERZENTRUM HERKULES (exact HVBG LoD2 cx=-584.8, cz=-7174.3, 42 x 33 m faceted modern pavilion!)
    lr_bz = LocalRot(fr, -584.8, -7174.3, deg=-35.0)
    ybz_min, _, ybz_avg = lr_bz.min_max_h(-20.0, 20.0, -16.0, 16.0)
    lr_bz.box(ab, -19.0, 19.0, -14.5, 14.5, ybz_min - 4.0, ybz_avg + 6.4, M_DARK, M_CANOPY, 5.0)
    lr_bz.box(ab, -19.6, 19.6, -15.2, 15.2, ybz_avg + 6.2, ybz_avg + 7.2, M_CANOPY, M_CANOPY, 5.0)
    for uk in (-12.0, -4.0, 4.0, 12.0):
        add_recessed_window(ab, lr_bz, "S", uk, ybz_avg + 0.5, ybz_avg + 5.6, 6.0, 14.5, M_STEEL, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_bz, "N", uk, ybz_avg + 0.5, ybz_avg + 5.6, 6.0, -14.5, M_STEEL, M_GLASS, M_CONC, 0.22, proud_box=True)
    # UNESCO World Heritage stele at Herkules summit visitor plaza
    p_hu = lr.g_pt(-46.0, -12.0)
    add_sign_plate(ab, p_hu + Vector((0, 0, 2.3)), -lr.eu, lr.ez, 1.6, 3.8, "unesco_bergpark", M_ATLAS, M_DARK, 0.22, double_sided=True)

    # 7. HABICHTSWALD SLOPES LEFT CLEAR OF LEGACY BAKED TREES (DriveSim spawns real instanced PBR trees).

    return export_kw_glb(ab, mats, "Kassel_Herkules_Oktogon_Kaskaden", "kassel_herkules_oktogon_kaskaden")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("kassel_bahnhof_wilhelmshoehe",     build_bahnhof_wilhelmshoehe),
        ("kassel_wilhelmshoeher_allee_west", build_wilhelmshoeher_allee_west),
        ("kassel_schloss_wilhelmshoehe",     build_schloss_wilhelmshoehe),
        ("kassel_herkules_oktogon_kaskaden", build_herkules_oktogon_kaskaden),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = set(a.split("=", 1)[1].split(","))

    print("\n=== BUILDING WAVE 6: KASSEL-WILHELMSHOEHE + SCHLOSS + HERKULES (4 MODULAR GLBS) ===")
    tot_tris = 0
    tot_kb = 0.0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
        tot_kb += kb
    print(f"=== COMPLETE: {tot_tris} total tris | {tot_kb/1024.0:.2f} MB across exported GLBs ===\n")
