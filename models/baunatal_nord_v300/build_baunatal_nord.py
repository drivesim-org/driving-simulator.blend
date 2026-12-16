# -*- coding: utf-8 -*-
"""
Modular 4-GLB 3D Architectural Builder for Baunatal-Nord Connecting Corridor:
  1. baunatal_parkstadion.glb                (Parkstadion Baunatal w/ cable-stayed
                                              orange/dark Haupttribuene, 7 concrete A-pylons,
                                              4 x 38m floodlight towers, 8-lane tartan oval,
                                              FIFA pitch + goals, LED scoreboard, Tennishalle
                                              + 6 clay courts, east synthetic training pitch)
  2. baunatal_aquapark_rundsporthalle.glb    (AquaPark Baunatal w/ iconic 55m retractable
                                              Cabrio-Kuppel fan-dome, 25m outdoor lane pool,
                                              white/red indoor hall w/ 2 skylight vaults,
                                              yellow spiral figure-8 water slide, kidney pool,
                                              white spiral-ramp footbridge over Altenritter Str.,
                                              Stadtpark pond & 2 football training pitches
                                              connecting seamlessly to Rundsporthalle!)
  3. baunatal_heinrich_nordhoff_corridor.glb (94 real HVBG LoD2 Hessian residential & mixed-use
                                              buildings across Altenbauna / Heinrich-Nordhoff-Str.
                                              w/ 22cm recessed windows, balconies, overhanging
                                              tiled roofs, gutters, chimneys, PV panels & trees)
  4. baunatal_altenbauna_vw_gateway.glb      (Porschestrasse / Ulmenstrasse / L3219 VW-Werk West
                                              Gateway: Autohaus Baunatal glass showroom, 28
                                              forecourt cars, glazed workshop bays, solar-roofed
                                              commercial halls & Bauna valley embankment trees)

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import random

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from baunatal_nord_common import (
    ANCHORS, MASKS, OBBS_JSON, terrain_h, ensure_textures,
    LocalFrame, LocalRot, make_bn_materials, export_bn_glb,
    add_sign_plate, add_recessed_window, add_hessian_building,
    add_parked_car, add_football_goal, add_deciduous_tree, add_streetlamp,
    clear_scene, ArchBuilder,
    M_PITCH, M_TARTAN, M_CLAY, M_POOL, M_CREAM, M_OCHRE, M_SGREY, M_RCLAY, M_RSLATE,
    M_SOLAR, M_CONC, M_ASP, M_GRASS, M_ATLAS, M_WHITE, M_DARK, M_STEEL, M_GLASS,
    M_SKYGL, M_ORANGE, M_YELLOW, M_RED, M_BLUE, M_SAND, M_BRICK, M_HEDGE, M_POND,
    M_BARK, M_LEAF1, M_LEAF2, M_LAMP,
)
from mathutils import Vector

with open(OBBS_JSON, "r") as _f:
    _ALL_OBBS = json.load(_f)["obbs"]

_ROADS_JSON = os.path.join(SCRIPT_DIR, "baunatal_nord_roads_rails.json")
_ROAD_SEGS = []
if os.path.exists(_ROADS_JSON):
    with open(_ROADS_JSON, "r") as _rf:
        for _rd in json.load(_rf).get("roads", []):
            _pts = _rd.get("pts", [])
            for _k in range(len(_pts) - 1):
                _ROAD_SEGS.append((_pts[_k][0], _pts[_k][2], _pts[_k + 1][0], _pts[_k + 1][2]))


def min_road_dist(wx, wz):
    """Exact 2D distance from world (wx, wz) to nearest road centerline segment."""
    best = 1e9
    for x0, z0, x1, z1 in _ROAD_SEGS:
        dx, dz = x1 - x0, z1 - z0
        l2 = dx * dx + dz * dz
        if l2 < 1e-4:
            continue
        t = max(0.0, min(1.0, ((wx - x0) * dx + (wz - z0) * dz) / l2))
        px, pz = x0 + t * dx, z0 + t * dz
        d = math.hypot(wx - px, wz - pz)
        if d < best:
            best = d
    return best


# ==============================================================================
# GLB 1: PARKSTADION BAUNATAL + TENNISPARK + EAST TRAINING PITCH
# ==============================================================================
def build_parkstadion():
    clear_scene()
    ensure_textures()
    mats = make_bn_materials()
    fr = LocalFrame(*ANCHORS["baunatal_parkstadion"])
    ab = ArchBuilder()
    rng = random.Random(3422510)

    # Exact Parkstadion Baunatal oval center & axis (-1.9 deg, derived from HVBG LoD2 Haupttribuene!)
    # Grandstand sits at (-129.2, -473.4), width 22.9m, length 94.1m -> local u = -67.7, v = 0!
    lr = LocalRot(fr, -61.5, -475.5, deg=-1.9)
    y_min_b, y_max_b, y_avg_b = lr.min_max_h(-56.0, 56.0, -90.0, 90.0)
    # Level stadium bowl slab slightly above local ground so zero terrain pokes through track/pitch!
    y_bowl = max(y_avg_b + 0.35, terrain_h(-61.5, -475.5) + 0.25)

    # 1. LEVEL STADIUM BOWL BASE + STRIPED FIFA FOOTBALL PITCH (68 m x 105 m) + 3D GOALS!
    # Concrete perimeter stadium plinth foundation skirt around the oval
    n_arc = 22
    st_half = 42.5       # half straight length = 42.5 m (total straight = 85 m)
    r_in = 36.2          # inner track radius = 36.2 m
    r_out = 46.2         # outer 8-lane track radius = 46.2 m (10 m wide track!)

    def oval_ring(radius, y_val, n_curve=n_arc):
        pts = []
        # North semicircle (v = -st_half, angle from pi -> 0: West -> North -> East)
        for k in range(n_curve + 1):
            a = math.pi * (1.0 - k / n_curve)
            pts.append(lr.pt(math.cos(a) * radius, -st_half - math.sin(a) * radius, y_val))
        # South semicircle (v = +st_half, angle from 0 -> pi: East -> South -> West)
        for k in range(n_curve + 1):
            a = math.pi * (k / n_curve)
            pts.append(lr.pt(math.cos(a) * radius, st_half + math.sin(a) * radius, y_val))
        return pts

    # Inner green D-sector grass infield + outer bowl rim
    in_pts = oval_ring(r_in, y_bowl + 0.02)
    out_pts = oval_ring(r_out, y_bowl + 0.04)
    curb_pts = oval_ring(r_out + 1.2, y_bowl + 0.16)
    skirt_pts = oval_ring(r_out + 1.4, y_min_b - 3.0)
    ctr_pt = lr.pt(0.0, 0.0, y_bowl + 0.02)
    n_tot = len(in_pts)
    for k in range(n_tot):
        kn = (k + 1) % n_tot
        # Inner infield grass fan
        ab.add_tri(ctr_pt, in_pts[kn], in_pts[k], [(0.5, 0.5), (1, 0), (0, 1)], M_GRASS)
        # 8-lane brick-red tartan track quad strip (U runs radially across 8 lanes!)
        ab.add_quad(in_pts[k], in_pts[kn], out_pts[kn], out_pts[k],
                    [(0, 0), (0, 1), (1, 1), (1, 0)], M_TARTAN)
        # White concrete track curb & grounding skirt
        ab.add_quad(out_pts[k], out_pts[kn], curb_pts[kn], curb_pts[k], [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)
        ab.add_quad(curb_pts[k], curb_pts[kn], skirt_pts[kn], skirt_pts[k], [(0, 0), (1, 0), (1, 1), (0, 1)], M_CONC)

    # Crisp striped FIFA football pitch (68 m wide x 105 m long, +0.06 m above infield grass)
    p00 = lr.pt(-34.0, -52.5, y_bowl + 0.07)
    p10 = lr.pt(34.0, -52.5, y_bowl + 0.07)
    p11 = lr.pt(34.0, 52.5, y_bowl + 0.07)
    p01 = lr.pt(-34.0, 52.5, y_bowl + 0.07)
    ab.add_quad(p01, p11, p10, p00, [(0, 0), (1, 0), (1, 1), (0, 1)], M_PITCH)
    # Authentic FIFA 3D goals at North (v=-49.0) & South (v=+49.0) goal lines!
    add_football_goal(ab, lr, 0.0, -49.0, face_dir_v=1.0, gy_override=y_bowl + 0.07)
    add_football_goal(ab, lr, 0.0, 49.0, face_dir_v=-1.0, gy_override=y_bowl + 0.07)

    # 2. ICONIC CABLE-STAYED HAUPTTRIBUENE (WEST GRANDSTAND, matching 03_wiki_parkstadion_1.jpg!)
    # Exact LoD2 footprint: u = -78.5..-55.5, v = -47.0..+47.0!
    # A. Vivid ORANGE ground-floor concourse wall & dark recessed entrance portals (03_wiki_parkstadion_1.jpg!)
    lr.box(ab, -78.5, -55.5, -47.0, 47.0, y_min_b - 3.5, y_bowl + 0.6, M_CONC, M_CONC, 4.0)
    lr.box(ab, -78.5, -73.0, -47.0, 47.0, y_bowl + 0.6, y_bowl + 4.0, M_ORANGE, M_CONC, 5.0)
    # Crisp white concrete horizontal fascia band above orange concourse wall
    lr.box(ab, -78.7, -72.8, -47.2, 47.2, y_bowl + 3.9, y_bowl + 4.45, M_WHITE, M_WHITE, 4.0)
    # Dark recessed entrance bays along West promenade facade (u = -78.5)
    for vd in range(-40, 44, 14):
        lr.box(ab, -78.65, -78.2, vd - 2.4, vd + 2.4, y_bowl + 0.5, y_bowl + 3.4, M_DARK, M_DARK, 2.0)
    # Continuous recessed clerestory glazing strip between orange concourse & cantilevered roof (u = -78.2)
    lr.box(ab, -78.3, -73.2, -46.2, 46.2, y_bowl + 4.45, y_bowl + 6.95, M_GLASS, M_DARK, 4.0)
    for vm in range(-44, 46, 4):
        lr.box(ab, -78.45, -78.15, vm - 0.08, vm + 0.08, y_bowl + 4.45, y_bowl + 7.0, M_DARK, M_DARK, 2.0)
    # 7 Vintage White-Globe Promenade Lamps along west grandstand entrance (03_wiki_parkstadion_1.jpg!)
    for vl in range(-42, 44, 14):
        pl = lr.g_pt(-80.2, vl)
        ab.add_cyl(pl - Vector((0, 0, 0.3)), pl + Vector((0, 0, 3.6)), 0.07, 0.06, 6, M_STEEL)
        ab.add_cyl(pl + Vector((0, 0, 3.55)), pl + Vector((0, 0, 4.05)), 0.24, 0.24, 8, M_LAMP)

    # B. 12 Tiered Seating Rows (concrete treads + vivid orange seating decks) rising east -> west
    for row in range(12):
        ua = -54.5 - row * 1.55
        ub = ua - 1.55
        ya = y_bowl + 0.9 + row * 0.52
        yb = ya + 0.52
        lr.box(ab, ub, ua, -46.2, 46.2, y_bowl + 0.2, yb, M_CONC, M_ORANGE if row % 2 == 0 else M_CONC, 4.0)
    # Glazed Press / VIP Box centered at rear of seating tier
    lr.box(ab, -76.5, -70.5, -10.5, 10.5, y_bowl + 6.8, y_bowl + 9.4, M_DARK, M_DARK, 3.0)
    lr.box(ab, -70.7, -70.2, -9.8, 9.8, y_bowl + 7.3, y_bowl + 9.0, M_GLASS, M_DARK, 3.0)

    # C. Cantilevered Dark-Charcoal Grandstand Roof Canopy (sloping up toward the pitch!)
    r_w0 = lr.pt(-79.6, -48.0, y_bowl + 7.6)
    r_w1 = lr.pt(-79.6, 48.0, y_bowl + 7.6)
    r_e0 = lr.pt(-52.2, -48.0, y_bowl + 11.4)
    r_e1 = lr.pt(-52.2, 48.0, y_bowl + 11.4)
    r_th = Vector((0, 0, -0.78))
    ab.add_quad(r_w1, r_e1, r_e0, r_w0, [(0, 0), (8, 0), (8, 20), (0, 20)], M_RSLATE)       # Top roof
    ab.add_quad(r_w0 + r_th, r_e0 + r_th, r_e1 + r_th, r_w1 + r_th, [(0, 0), (8, 0), (8, 20), (0, 20)], M_DARK)  # Soffit
    ab.add_quad(r_w0 + r_th, r_w1 + r_th, r_w1, r_w0, [(0, 0), (16, 0), (16, 1), (0, 1)], M_DARK)  # West fascia
    ab.add_quad(r_e1 + r_th, r_e0 + r_th, r_e0, r_e1, [(0, 0), (16, 0), (16, 1), (0, 1)], M_DARK)  # East fascia
    ab.add_quad(r_e0 + r_th, r_w0 + r_th, r_w0, r_e0, [(0, 0), (6, 0), (6, 1), (0, 1)], M_DARK)    # North fascia
    ab.add_quad(r_w1 + r_th, r_e1 + r_th, r_e1, r_w1, [(0, 0), (6, 0), (6, 1), (0, 1)], M_DARK)    # South fascia

    # D. 7 DRAMATIC TAPERED CONCRETE SUSPENSION PYLONS (21 m TALL!) + TWIN STEEL CABLES (03_wiki_parkstadion_1.jpg!)
    for vp in (-44.0, -29.5, -15.0, 0.0, 15.0, 29.5, 44.0):
        # Tapered concrete mast leaning slightly backward at u=-77.8 -> u=-79.4, height +20.8 m!
        p_bot = lr.pt(-77.6, vp, y_min_b - 2.0)
        p_top = lr.pt(-79.2, vp, y_bowl + 20.8)
        ab.add_cyl(p_bot, p_top, 0.85, 0.36, 8, M_CONC)
        # Main longitudinal cantilevered roof girder beam under each pylon
        ab.add_beam(lr.pt(-78.5, vp, y_bowl + 7.2), lr.pt(-52.5, vp, y_bowl + 10.9), 0.42, 0.55, M_STEEL)
        # Twin diagonal galvanized suspension cables anchoring pylon tip -> roof canopy (front & mid!)
        ab.add_cyl(p_top - Vector((0, 0, 0.8)), lr.pt(-54.2, vp, y_bowl + 11.2), 0.06, 0.06, 6, M_STEEL)
        ab.add_cyl(p_top - Vector((0, 0, 1.4)), lr.pt(-63.5, vp, y_bowl + 9.9), 0.055, 0.055, 6, M_STEEL)
        # Back-stay tension cable anchoring pylon tip down to rear concrete anchor block!
        ab.add_cyl(p_top - Vector((0, 0, 0.6)), lr.pt(-83.5, vp, y_bowl + 0.5), 0.06, 0.06, 6, M_STEEL)

    # Crisp 'PARKSTADION BAUNATAL · KSV BAUNATAL' fascia sign centered on west promenade & pitch-side fascia!
    add_sign_plate(ab, lr.pt(-79.8, 0.0, y_bowl + 7.9), -lr.eu, lr.ez, 14.0, 2.8, "parkstadion_sign", M_ATLAS, M_DARK, 0.12)
    add_sign_plate(ab, lr.pt(-51.9, 0.0, y_bowl + 11.1), lr.eu, lr.ez, 16.0, 3.0, "parkstadion_sign", M_ATLAS, M_DARK, 0.12)

    # 3. EAST STEPPED CONCRETE TERRACING (GEGENTRIBUENE) & CURVED BOWL EMBANKMENTS
    for row in range(9):
        ua = 48.0 + row * 1.45
        ub = ua + 1.45
        yb = y_bowl + 0.8 + row * 0.45
        lr.box(ab, ua, ub, -46.0, 46.0, y_min_b - 2.5, yb, M_CONC, M_CONC, 4.0)
    # Concrete terrace retaining wall & safety rail at top of east stand
    lr.box(ab, 60.8, 61.5, -46.5, 46.5, y_bowl + 4.4, y_bowl + 5.6, M_CONC, M_STEEL, 3.0)

    # 4. 4 TOWERING 38 m GALVANIZED TUBULAR STADIUM FLOODLIGHT MASTS (FLUTLICHTMASTEN, 03_wiki_parkstadion_1.jpg!)
    for (uf, vf) in ((-55.0, -76.0), (-55.0, 76.0), (55.0, -76.0), (55.0, 76.0)):
        gy_f = terrain_h(*lr.wxz(uf, vf))
        p0 = lr.pt(uf, vf, gy_f - 3.0)
        p1 = lr.pt(uf, vf, gy_f + 37.5)
        # Sleek tapered tubular steel stadium floodlight mast + mid-height service platform
        ab.add_cyl(p0, p1, 0.88, 0.42, 10, M_STEEL)
        ab.add_cyl(lr.pt(uf, vf, gy_f + 26.0), lr.pt(uf, vf, gy_f + 26.35), 1.15, 1.15, 10, M_DARK)
        # Aim giant rectangular luminaire bank directly toward stadium pitch center (0, 0)!
        aim = (lr.pt(0.0, 0.0, y_bowl + 1.0) - p1).normalized()
        right = Vector((0, 0, 1)).cross(aim).normalized()
        up_l = aim.cross(right).normalized()
        # Tilted floodlight frame housing (5.2 m wide x 6.8 m tall) + bright white lamp array!
        hc = p1 + aim * 0.65 + Vector((0, 0, 1.8))
        hw_l, hh_l = 2.6, 3.4
        c0 = hc - right * hw_l - up_l * hh_l
        c1 = hc + right * hw_l - up_l * hh_l
        c2 = hc + right * hw_l + up_l * hh_l
        c3 = hc - right * hw_l + up_l * hh_l
        bk = -aim * 0.65
        ab.add_quad(c0, c1, c2, c3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_LAMP)
        ab.add_quad(c1 + bk, c0 + bk, c3 + bk, c2 + bk, [(0, 0), (1, 0), (1, 1), (0, 1)], M_DARK)
        ab.add_quad(c0 + bk, c1 + bk, c1, c0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_STEEL)
        ab.add_quad(c2 + bk, c3 + bk, c3, c2, [(0, 0), (1, 0), (1, 1), (0, 1)], M_STEEL)
        ab.add_quad(c3 + bk, c0 + bk, c0, c3, [(0, 0), (1, 0), (1, 1), (0, 1)], M_STEEL)
        ab.add_quad(c1 + bk, c2 + bk, c2, c1, [(0, 0), (1, 0), (1, 1), (0, 1)], M_STEEL)

    # 5. LED STADIUM SCOREBOARD (North end behind curve!) & CLUBHOUSES (East LoD2 footprints!)
    sb_g = terrain_h(*lr.wxz(0.0, -90.0))
    for du_s in (-3.2, 3.2):
        ab.add_cyl(lr.pt(du_s, -90.0, sb_g - 2.0), lr.pt(du_s, -90.0, sb_g + 9.2), 0.28, 0.26, 8, M_STEEL)
    add_sign_plate(ab, lr.pt(0.0, -89.6, sb_g + 7.2), lr.ev, lr.ez, 9.6, 4.8, "scoreboard", M_ATLAS, M_DARK, 0.35)

    # East stadium clubhouses & ticket booths (exact LoD2 obbs inside Parkstadion mask!)
    for obb in _ALL_OBBS:
        if 15.0 <= obb["cx"] <= 85.0 and -450.0 <= obb["cz"] <= -375.0 and obb["area"] >= 90:
            add_hessian_building(ab, fr, obb, rng, commercial=False, force_pitched=True)

    # 6. TENNISHALLE BAUNATAL (cx=-3.5, cz=-645.6, 73.2 x 37.1 m, -8.9 deg) + 6 RED-CLAY TENNIS COURTS!
    lr_t = LocalRot(fr, -3.5, -645.6, deg=-8.9)
    yt_min, yt_max, yt_avg = lr_t.min_max_h(-36.6, 36.6, -18.5, 18.5)
    # Concrete base + stucco walls + recessed high clerestory windows + iconic 2-tone clay/solar roof (04_esri_sat!)
    lr_t.box(ab, -36.6, 36.6, -18.5, 18.5, yt_min - 3.2, yt_avg + 6.4, M_CREAM, M_RCLAY, 5.0)
    for uk in range(-30, 32, 8):
        add_recessed_window(ab, lr_t, "S", uk, yt_avg + 3.4, yt_avg + 5.6, 4.2, 18.5, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_t, "N", uk, yt_avg + 3.4, yt_avg + 5.6, 4.2, -18.5, M_WHITE, M_GLASS, M_CONC, 0.22, proud_box=True)
    # Low-pitched arched gable roof: North slope terracotta clay, South slope crisp blue PV solar panels (04_esri_sat!)
    e_y, r_y = yt_avg + 6.4, yt_avg + 10.2
    n0, n1 = lr_t.pt(-37.2, -19.2, e_y - 0.1), lr_t.pt(37.2, -19.2, e_y - 0.1)
    s0, s1 = lr_t.pt(-37.2, 19.2, e_y - 0.1), lr_t.pt(37.2, 19.2, e_y - 0.1)
    r0, r1 = lr_t.pt(-37.2, 0.0, r_y), lr_t.pt(37.2, 0.0, r_y)
    ab.add_quad(n1, n0, r0, r1, [(0, 0), (14, 0), (14, 5), (0, 5)], M_RCLAY)
    ab.add_quad(s0, s1, r1, r0, [(0, 0), (12, 0), (12, 4), (0, 4)], M_SOLAR)
    ab.add_tri(lr_t.pt(-36.6, -18.5, e_y), lr_t.pt(-36.6, 18.5, e_y), lr_t.pt(-36.6, 0.0, r_y), [(0, 0), (1, 0), (0.5, 1)], M_CREAM)
    ab.add_tri(lr_t.pt(36.6, 18.5, e_y), lr_t.pt(36.6, -18.5, e_y), lr_t.pt(36.6, 0.0, r_y), [(0, 0), (1, 0), (0.5, 1)], M_CREAM)
    add_sign_plate(ab, lr_t.pt(0.0, -18.7, yt_avg + 4.8), -lr_t.ev, lr_t.ez, 7.2, 3.6, "tennishalle_sign", M_ATLAS, M_DARK, 0.10)

    # 6 Outdoor Red-Clay Tennis Courts (Ascheplaetze) beside & south of Tennishalle (04_esri_sat!)
    court_centers = [(-22.0, 36.0), (0.0, 36.0), (22.0, 36.0), (54.0, -14.0), (76.0, -14.0), (65.0, 22.0)]
    for cu, cv in court_centers:
        yc_min, yc_max, _ = lr_t.min_max_h(cu - 9.2, cu + 9.2, cv - 17.5, cv + 17.5)
        yc = yc_max + 0.28
        lr_t.box(ab, cu - 9.2, cu + 9.2, cv - 17.5, cv + 17.5, yc_min - 2.6, yc, M_CONC, M_CLAY, 18.4)
        # Re-map crisp top court quad cleanly 0..1 UVs + 3D tennis net across center!
        q00, q10 = lr_t.pt(cu - 9.0, cv - 17.2, yc + 0.03), lr_t.pt(cu + 9.0, cv - 17.2, yc + 0.03)
        q11, q01 = lr_t.pt(cu + 9.0, cv + 17.2, yc + 0.03), lr_t.pt(cu - 9.0, cv + 17.2, yc + 0.03)
        ab.add_quad(q01, q11, q10, q00, [(0, 0), (1, 0), (1, 1), (0, 1)], M_CLAY)
        ab.add_cyl(lr_t.pt(cu - 6.0, cv, yc), lr_t.pt(cu - 6.0, cv, yc + 1.08), 0.05, 0.05, 6, M_DARK)
        ab.add_cyl(lr_t.pt(cu + 6.0, cv, yc), lr_t.pt(cu + 6.0, cv, yc + 1.08), 0.05, 0.05, 6, M_DARK)
        ab.add_beam(lr_t.pt(cu - 6.0, cv, yc + 1.02), lr_t.pt(cu + 6.0, cv, yc + 1.02), 0.04, 0.06, M_WHITE)

    # 7. EAST SYNTHETIC TURF TRAINING PITCH (Kunstrasenplatz, cx=+86, cz=-472, 62x96 m!)
    lr_k = LocalRot(fr, 86.0, -472.0, deg=-1.9)
    yk_min, yk_max, yk_avg = lr_k.min_max_h(-31.0, 31.0, -48.0, 48.0)
    yk = max(yk_avg + 0.25, terrain_h(86.0, -472.0) + 0.22)
    lr_k.box(ab, -32.0, 32.0, -49.0, 49.0, yk_min - 2.6, yk, M_CONC, M_GRASS, 10.0)
    ab.add_quad(lr_k.pt(-30.5, 47.5, yk + 0.04), lr_k.pt(30.5, 47.5, yk + 0.04),
                lr_k.pt(30.5, -47.5, yk + 0.04), lr_k.pt(-30.5, -47.5, yk + 0.04),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_PITCH)
    add_football_goal(ab, lr_k, 0.0, -44.5, face_dir_v=1.0, gy_override=yk + 0.04)
    add_football_goal(ab, lr_k, 0.0, 44.5, face_dir_v=-1.0, gy_override=yk + 0.04)

    # Lush European park trees framing Parkstadion oval & parking approaches (04_esri_sat!)
    for ang_d in range(0, 360, 18):
        a = math.radians(ang_d)
        ut = math.cos(a) * 68.0
        vt = math.sin(a) * 102.0
        if ut < -50.0 and -55.0 <= vt <= 55.0:
            continue  # keep west grandstand promenade clear
        tp = lr.g_pt(ut, vt, -0.1)
        add_deciduous_tree(ab, tp, rng.uniform(9.5, 14.0), rng.uniform(3.8, 5.2), rng,
                           M_LEAF1 if ang_d % 36 == 0 else M_LEAF2, n_cards=13)

    return export_bn_glb(ab, mats, "Baunatal_Parkstadion", "baunatal_parkstadion")


# ==============================================================================
# GLB 2: AQUAPARK BAUNATAL + SPIRAL FOOTBRIDGE + STADTPARK / RUNDSPORTHALLE GROUNDS
# ==============================================================================
def build_aquapark_rundsporthalle():
    clear_scene()
    ensure_textures()
    mats = make_bn_materials()
    fr = LocalFrame(*ANCHORS["baunatal_aquapark_rundsporthalle"])
    ab = ArchBuilder()
    rng = random.Random(3422520)

    # 1. ICONIC 55 m CIRCULAR RETRACTABLE FAN-DOME (CABRIO-KUPPEL, cx=301.4, cz=-642.6, 03_wiki_aquapark_2.jpg!)
    cx_d, cz_d = 301.4, -642.6
    R_d = 27.5
    yd = terrain_h(cx_d, cz_d)
    # Circular cream-concrete pool terrace deck grounded with -3.0 m foundation skirt
    ab.add_cyl(fr.pt(cx_d, cz_d, yd - 3.0), fr.pt(cx_d, cz_d, yd + 0.45), R_d + 1.2, R_d + 1.1, 32, M_CONC)
    # Crystal-turquoise 25 m swimming pool (on East open half of the dome!) + shallow kids pool (03_wiki_aquapark_2!)
    lr_p = LocalRot(fr, cx_d + 10.5, cz_d + 1.5, deg=-22.0)
    lr_p.box(ab, -7.2, 7.2, -13.0, 13.0, yd + 0.44, yd + 0.54, M_WHITE, M_POOL, 14.4)
    ab.add_quad(lr_p.pt(-7.0, 12.6, yd + 0.56), lr_p.pt(7.0, 12.6, yd + 0.56),
                lr_p.pt(7.0, -12.6, yd + 0.56), lr_p.pt(-7.0, -12.6, yd + 0.56),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M_POOL)
    # Shallow kids pool right beside 25 m pool + 3D diving tower (1m & 3m springboards!)
    lr_p.box(ab, -7.0, 4.0, 14.5, 20.5, yd + 0.44, yd + 0.55, M_WHITE, M_POOL, 8.0)
    lr_p.box(ab, -1.8, 1.8, -14.8, -12.8, yd + 0.45, yd + 3.4, M_CONC, M_CONC, 2.0)
    lr_p.box(ab, -0.5, 0.5, -14.2, -10.4, yd + 3.35, yd + 3.50, M_WHITE, M_BLUE, 2.0)

    # 5 STEPPED TELESCOPING DARK-SLATE PIE-SLICE SHELL ROOF SEGMENTS (spanning NW-SW 192 deg arc, 03_wiki_aquapark_2!)
    # Angles in Blender XY: 0=+X East, 90=+Y North, 180=-X West, 270=-Y South!
    # Shells cover 98 deg -> 284 deg leaving the sunlit turquoise 25m outdoor pool sparkling clearly on East/NE!
    shell_defs = [
        ( 98.0, 136.0, 12.2),
        (134.0, 173.0, 11.2),
        (171.0, 210.0, 10.2),
        (208.0, 247.0,  9.2),
        (245.0, 284.0,  8.2),
    ]
    c_ctr_bot = fr.pt(cx_d, cz_d, yd + 0.45)
    for a0_d, a1_d, h_apex in shell_defs:
        n_s = 6
        h_eave = h_apex - 3.6
        apex_pt = fr.pt(cx_d, cz_d, yd + h_apex)
        # Curved outer perimeter stucco + recessed clerestory glazing drum wall + crisp vertical aluminum mullions!
        for k in range(n_s):
            t0 = math.radians(a0_d + (a1_d - a0_d) * (k / n_s))
            t1 = math.radians(a0_d + (a1_d - a0_d) * ((k + 1) / n_s))
            x0, y0_b = cx_d + math.cos(t0) * R_d, cz_d - math.sin(t0) * R_d
            x1, y1_b = cx_d + math.cos(t1) * R_d, cz_d - math.sin(t1) * R_d
            pb0 = fr.pt(x0, y0_b, yd + 0.45); pb1 = fr.pt(x1, y1_b, yd + 0.45)
            pm0 = fr.pt(x0, y0_b, yd + 2.4);  pm1 = fr.pt(x1, y1_b, yd + 2.4)
            pt0 = fr.pt(x0, y0_b, yd + h_eave); pt1 = fr.pt(x1, y1_b, yd + h_eave)
            # Lower white stucco plinth wall + upper curved clerestory glass ring
            ab.add_quad(pb0, pb1, pm1, pm0, [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], M_WHITE)
            ab.add_quad(pm0, pm1, pt1, pt0, [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
            # Vertical 3D aluminum mullion post between every curved clerestory pane
            ab.add_beam(pm0, pt0, 0.14, 0.14, M_WHITE)
            # Conical dark-slate shell roof triangle + underside soffit
            ab.add_tri(pt0, pt1, apex_pt, [(0, 0), (1, 0), (0.5, 4)], M_RSLATE)
            ab.add_tri(pt1, pt0, apex_pt - Vector((0, 0, 0.35)), [(0, 0), (1, 0), (0.5, 4)], M_WHITE)
            # Crisp radial white structural arch rib along segment boundary
            if k == 0 or k == n_s - 1:
                ab.add_beam(pt0, apex_pt + Vector((0, 0, 0.22)), 0.38, 0.45, M_WHITE)
        # Vertical crescent step wall closing the telescoping height step between adjacent shells!
        t_e = math.radians(a0_d)
        pe_out = fr.pt(cx_d + math.cos(t_e) * R_d, cz_d - math.sin(t_e) * R_d, yd + h_eave)
        ab.add_quad(pe_out, apex_pt, apex_pt - Vector((0, 0, 1.3)), pe_out - Vector((0, 0, 1.3)),
                    [(0, 0), (4, 0), (4, 1), (0, 1)], M_SKYGL)

    # 2. MAIN AQUAPARK INDOOR WATERPARK HALLS (exact LoD2 X=355..424, Z=-712..-652, 03_wiki_aquapark_2.jpg!)
    lr_aq = LocalRot(fr, 390.0, -682.0, deg=-1.5)
    ya_min, ya_max, ya_avg = lr_aq.min_max_h(-35.0, 34.0, -30.0, 30.0)
    # Main dark-slate-roofed indoor pool hall + crisp white stucco facades with 22 cm recessed glazing on ALL 4 sides!
    lr_aq.box(ab, -34.0, 33.0, -29.0, 28.0, ya_min - 3.2, ya_avg + 8.6, M_WHITE, M_RSLATE, 6.0)
    # Crisp dark-charcoal roof cornice & aqua accent fascia trim band wrapping top of hall
    lr_aq.box(ab, -34.25, 33.25, -29.25, 28.25, ya_avg + 8.15, ya_avg + 8.95, M_DARK, M_RSLATE, 5.0)
    lr_aq.box(ab, -34.20, 33.20, -29.20, 28.20, ya_avg + 7.55, ya_avg + 8.15, M_BLUE, M_BLUE, 5.0)
    # Recessed tall pool-hall glazing along South, North, WEST (facing Cabrio-Kuppel!), and East walls!
    for uk in range(-28, 30, 7):
        add_recessed_window(ab, lr_aq, "S", uk, ya_avg + 1.4, ya_avg + 6.8, 4.8, 28.0, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_aq, "N", uk, ya_avg + 1.6, ya_avg + 6.2, 4.2, -29.0, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
    for vk in range(-20, 23, 8):
        add_recessed_window(ab, lr_aq, "W", vk, ya_avg + 1.4, ya_avg + 6.8, 5.2, -34.0, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_aq, "E", vk, ya_avg + 1.4, ya_avg + 6.8, 5.2, 33.0, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
    # TWO ICONIC RAISED TRANSLUCENT WHITE VAULTED SKYLIGHT BAYS (Lichtkuppeln, 03_wiki_aquapark_2.jpg!)
    for (su0, su1, sv0, sv1) in ((-22.0, 4.0, -22.0, 2.0), (8.0, 29.0, -18.0, 14.0)):
        lr_aq.box(ab, su0, su1, sv0, sv1, ya_avg + 8.4, ya_avg + 10.6, M_WHITE, M_SKYGL, 5.0)
        # Raised curved ridge crest
        um = 0.5 * (su0 + su1)
        lr_aq.box(ab, um - (su1 - su0) * 0.34, um + (su1 - su0) * 0.34, sv0 + 0.5, sv1 - 0.5,
                  ya_avg + 10.6, ya_avg + 11.8, M_SKYGL, M_SKYGL, 5.0)
    # Higher north-east dive/hall block (exact LoD2 h=10.8 m!)
    lr_aq.box(ab, 8.0, 33.0, 6.0, 28.0, ya_avg + 8.4, ya_avg + 11.4, M_WHITE, M_RSLATE, 5.0)

    # SIGNATURE RED VERTICAL ENTRANCE TOWER & CANTILEVERED WHITE FOYER (facing Altenritter Str., 03_wiki_aquapark_2!)
    lr_aq.box(ab, -36.0, -20.0, -34.0, -18.0, ya_min - 3.0, ya_avg + 9.2, M_WHITE, M_RSLATE, 4.0)
    lr_aq.box(ab, -38.5, -31.5, -34.8, -26.5, ya_min - 3.0, ya_avg + 10.8, M_RED, M_DARK, 4.0)
    add_recessed_window(ab, lr_aq, "N", -27.0, ya_avg + 4.8, ya_avg + 7.6, 8.5, -34.0, M_DARK, M_GLASS, M_WHITE, 0.22, proud_box=True)
    # Crisp 'AQUAPARK BAUNATAL · ERLEBNISBAD' signs on North (Altenritter Str.), West (Cabrio-Kuppel), & South!
    add_sign_plate(ab, lr_aq.pt(-24.0, -34.5, ya_avg + 3.4), -lr_aq.ev, lr_aq.ez, 10.4, 3.2, "aquapark_sign", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, lr_aq.pt(-38.7, -30.6, ya_avg + 6.4), -lr_aq.eu, lr_aq.ez, 7.6, 2.5, "aquapark_sign", M_ATLAS, M_DARK, 0.14)
    add_sign_plate(ab, lr_aq.pt(0.0, 28.4, ya_avg + 8.0), lr_aq.ev, lr_aq.ez, 12.0, 3.6, "aquapark_sign", M_ATLAS, M_DARK, 0.14)

    # Long White Single-Story Entry / Changing Wing along Altenritter Strasse (exact LoD2 cx=306.8, cz=-702.8!)
    lr_w = LocalRot(fr, 306.8, -702.8, deg=-1.5)
    yw_min, yw_max, yw_avg = lr_w.min_max_h(-22.7, 22.7, -7.3, 7.3)
    lr_w.box(ab, -22.7, 22.7, -7.3, 7.3, yw_min - 2.8, yw_avg + 4.5, M_WHITE, M_RSLATE, 5.0)
    lr_w.box(ab, -22.9, 22.9, -7.5, 7.5, yw_avg + 4.3, yw_avg + 4.85, M_DARK, M_RSLATE, 4.0)
    for uk in range(-18, 20, 6):
        add_recessed_window(ab, lr_w, "N", uk, yw_avg + 1.4, yw_avg + 3.4, 3.2, -7.3, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_w, "S", uk, yw_avg + 1.4, yw_avg + 3.4, 3.2, 7.3, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
    for vk in (-3.2, 3.2):
        add_recessed_window(ab, lr_w, "W", vk, yw_avg + 1.4, yw_avg + 3.4, 2.8, -22.7, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)
        add_recessed_window(ab, lr_w, "E", vk, yw_avg + 1.4, yw_avg + 3.4, 2.8, 22.7, M_DARK, M_GLASS, M_CONC, 0.22, proud_box=True)

    # 3. BRIGHT YELLOW SPIRAL FIGURE-8 WATER SLIDE (RUTSCHE) & OUTDOOR KIDNEY POOL (03_wiki_aquapark_2.jpg!)
    sx_t, sz_t = 403.0, -645.0
    ys = terrain_h(sx_t, sz_t)
    # Crisp white glazed slide start tower (11.8 m tall)
    lr_st = LocalRot(fr, sx_t, sz_t, deg=-1.5)
    lr_st.box(ab, -3.2, 3.2, -3.2, 3.2, ys - 2.5, ys + 11.8, M_WHITE, M_DARK, 4.0)
    add_recessed_window(ab, lr_st, "S", 0.0, ys + 2.2, ys + 10.6, 2.4, 3.2, M_DARK, M_GLASS, M_WHITE, 0.20, proud_box=True)
    # Genuine 3D multi-turn bright YELLOW helical fiberglass tube spiraling down to splash pool!
    n_sl = 38
    pts_sl = []
    for k in range(n_sl + 1):
        t = k / float(n_sl)
        ang = t * math.pi * 3.85  # ~1.9 full figure-8 spiral loops
        rad = 6.2 + 2.8 * math.sin(t * math.pi * 2.0)
        wx_s = sx_t + 6.5 + math.cos(ang) * rad
        wz_s = sz_t + 9.5 + math.sin(ang) * rad * 0.82
        wy_s = ys + 10.4 * (1.0 - t) + 1.15
        pts_sl.append((wx_s, wz_s, wy_s, fr.pt(wx_s, wz_s, wy_s)))
    for k in range(n_sl):
        ab.add_cyl(pts_sl[k][3], pts_sl[k + 1][3], 0.72, 0.72, 10, M_YELLOW)
        if k % 6 == 3:
            # Galvanized steel vertical support column under slide loop
            wx_s, wz_s, wy_s, p_s = pts_sl[k]
            ab.add_cyl(fr.terrain_pt(wx_s, wz_s, -1.5), p_s - Vector((0, 0, 0.5)), 0.16, 0.16, 6, M_STEEL)
    # Turquoise kidney-shaped outdoor leisure pool + stone deck + 4 red sun parasols + beach-volleyball sand court!
    for (pkx, pkz, prx, prz) in ((355.0, -636.0, 12.5, 9.5), (366.0, -622.0, 10.0, 8.5)):
        yp = terrain_h(pkx, pkz)
        ab.add_cyl(fr.pt(pkx, pkz, yp - 2.0), fr.pt(pkx, pkz, yp + 0.36), prx + 1.6, prx + 1.5, 20, M_CONC)
        ab.add_cyl(fr.pt(pkx, pkz, yp + 0.34), fr.pt(pkx, pkz, yp + 0.44), prx, prx, 20, M_POOL)
    for (ux_p, uz_p) in ((345.0, -650.0), (353.0, -650.0), (344.0, -641.0), (376.0, -642.0)):
        pp = fr.terrain_pt(ux_p, uz_p)
        ab.add_cyl(pp, pp + Vector((0, 0, 2.5)), 0.06, 0.06, 6, M_WHITE)
        ab.add_cyl(pp + Vector((0, 0, 2.35)), pp + Vector((0, 0, 2.85)), 1.9, 0.12, 10, M_RED)
    # Beach-volleyball sand court (X=405..428, Z=-618..-598)
    lr_bv = LocalRot(fr, 416.0, -608.0, deg=-1.5)
    ybv = terrain_h(416.0, -608.0) + 0.15
    lr_bv.box(ab, -11.5, 11.5, -8.5, 8.5, ybv - 1.5, ybv, M_CONC, M_SAND, 8.0)
    ab.add_cyl(lr_bv.pt(0.0, -5.0, ybv), lr_bv.pt(0.0, -5.0, ybv + 2.45), 0.06, 0.06, 6, M_STEEL)
    ab.add_cyl(lr_bv.pt(0.0, 5.0, ybv), lr_bv.pt(0.0, 5.0, ybv + 2.45), 0.06, 0.06, 6, M_STEEL)
    ab.add_beam(lr_bv.pt(0.0, -5.0, ybv + 2.25), lr_bv.pt(0.0, 5.0, ybv + 2.25), 0.05, 0.55, M_WHITE)

    # 4. ICONIC WHITE SPIRAL-RAMP PEDESTRIAN FOOTBRIDGE OVER ALTENRITTER STRASSE (03_wiki_aquapark_1 & 2!)
    # Crosses BOTH access road (Z=-722.2) AND Altenritter Strasse (Z=-742.8, w=9.75m) with >= 5.9 m clear headroom!
    # North pier & helical spiral ramp sit 100% on the north lawn (Z <= -756.8, completely clear of all traffic lanes!)
    y_road_max = max(terrain_h(472.0, -742.8), terrain_h(472.0, -722.2), terrain_h(472.0, -764.0))
    y_br_top = y_road_max + 6.20  # >= 5.92 m net underside clearance over Altenritter Strasse!
    # Main straight bridge deck spanning N-S across BOTH roads (Z=-694.0 -> -764.0) with ZERO mid-road piers!
    p_s = fr.pt(472.0, -694.0, y_br_top)
    p_n = fr.pt(472.0, -764.0, y_br_top)
    ab.add_beam(p_s, p_n, 3.2, 0.55, M_WHITE)
    # Metal safety railings on both sides of full 70 m clear bridge span
    for dx_r in (-1.45, 1.45):
        ab.add_beam(p_s + Vector((dx_r, 0, 1.15)), p_n + Vector((dx_r, 0, 1.15)), 0.06, 0.06, M_STEEL)
        for kz in range(21):
            pz = p_s.lerp(p_n, kz / 20.0) + Vector((dx_r, 0, 0.25))
            ab.add_beam(pz, pz + Vector((0, 0, 0.95)), 0.05, 0.05, M_STEEL)
    # Signature circular helical pedestrian ramp loop on north lawn (cx=479.2, cz=-764.0, r=7.2 -> all Z in [-771.2..-756.8]!)
    # Continuous extruded quad ribbon (ZERO stair-stepped beam gaps, grounded smoothly into north lawn!)
    n_lp = 36
    cx_lp, cz_lp, r_lp = 479.2, -764.0, 7.2
    hw_lp, th_lp = 1.35, 0.48
    ang_end = math.pi + math.pi * 1.92
    wx_end = cx_lp + math.cos(ang_end) * r_lp
    wz_end = cz_lp + math.sin(ang_end) * r_lp
    y_lp_end = terrain_h(wx_end, wz_end) - 0.10  # embeds smoothly into north hillside grass (0 floating!)
    lp_rings = []
    for k in range(n_lp + 1):
        t = k / float(n_lp)
        ang = math.pi + t * math.pi * 1.92
        ca, sa = math.cos(ang), math.sin(ang)
        wx_c = cx_lp + ca * r_lp
        wz_c = cz_lp + sa * r_lp
        # Follow linear descent while never clipping below terrain before the final touchdown
        wy_c = y_br_top * (1.0 - t) + y_lp_end * t
        if t < 0.92:
            wy_c = max(wy_c, terrain_h(wx_c, wz_c) + 0.35)
        p_in_t  = fr.pt(cx_lp + ca * (r_lp - hw_lp), cz_lp + sa * (r_lp - hw_lp), wy_c)
        p_out_t = fr.pt(cx_lp + ca * (r_lp + hw_lp), cz_lp + sa * (r_lp + hw_lp), wy_c)
        p_in_b  = fr.pt(cx_lp + ca * (r_lp - hw_lp), cz_lp + sa * (r_lp - hw_lp), wy_c - th_lp)
        p_out_b = fr.pt(cx_lp + ca * (r_lp + hw_lp), cz_lp + sa * (r_lp + hw_lp), wy_c - th_lp)
        r_in    = fr.pt(cx_lp + ca * (r_lp - hw_lp + 0.12), cz_lp + sa * (r_lp - hw_lp + 0.12), wy_c + 1.12)
        r_out   = fr.pt(cx_lp + ca * (r_lp + hw_lp - 0.12), cz_lp + sa * (r_lp + hw_lp - 0.12), wy_c + 1.12)
        lp_rings.append((wx_c, wz_c, wy_c, p_in_t, p_out_t, p_in_b, p_out_b, r_in, r_out))
    for k in range(n_lp):
        wx0, wz0, wy0, it0, ot0, ib0, ob0, ri0, ro0 = lp_rings[k]
        wx1, wz1, wy1, it1, ot1, ib1, ob1, ri1, ro1 = lp_rings[k + 1]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        ab.add_quad(it0, ot0, ot1, it1, uv, M_WHITE)   # smooth continuous top walkway
        ab.add_quad(ob0, ib0, ib1, ob1, uv, M_WHITE)   # smooth continuous soffit underside
        ab.add_quad(ot0, ob0, ob1, ot1, uv, M_WHITE)   # outer side fascia
        ab.add_quad(ib0, it0, it1, ib1, uv, M_WHITE)   # inner side fascia
        ab.add_beam(ri0, ri1, 0.06, 0.06, M_STEEL)
        ab.add_beam(ro0, ro1, 0.06, 0.06, M_STEEL)
        if k % 3 == 0:
            ab.add_beam(it0 + Vector((0, 0, 0.02)), ri0, 0.045, 0.045, M_STEEL)
            ab.add_beam(ot0 + Vector((0, 0, 0.02)), ro0, 0.045, 0.045, M_STEEL)
        if k % 9 == 0 and k > 0 and (wy0 - terrain_h(wx0, wz0)) > 1.1:
            ab.add_cyl(fr.terrain_pt(wx0, wz0, -1.8), fr.pt(wx0, wz0, wy0 - th_lp + 0.05), 0.36, 0.34, 8, M_WHITE)
    # Concrete abutment pad at helical ramp touchdown so it grounds solidly into the north hillside!
    lr_lp_end = LocalRot(fr, wx_end, wz_end, deg=0.0)
    lr_lp_end.box(ab, -1.8, 1.8, -1.8, 1.8, y_lp_end - 2.0, y_lp_end + 0.05, M_CONC, M_CONC, 2.0)
    # South sloped ramp descending cleanly onto AquaPark promenade + south & north lawn abutment piers (0 road piers!)
    p_s_end = fr.terrain_pt(452.0, -688.0, 0.25)
    ab.add_beam(p_s, p_s_end, 2.8, 0.48, M_WHITE)
    ab.add_cyl(fr.terrain_pt(472.0, -694.0, -1.5), p_s - Vector((0, 0, 0.2)), 0.45, 0.42, 8, M_WHITE)
    ab.add_cyl(fr.terrain_pt(472.0, -764.0, -1.5), p_n - Vector((0, 0, 0.2)), 0.45, 0.42, 8, M_WHITE)

    # 5. STADTPARK & RUNDSPORTHALLE CONNECTING SPORTS GROUNDS (X=245..495, Z=-580..-410!)
    # Stadtpark Duck Pond (X=298, Z=-575, clearly visible in 04_esri_sat!)
    y_pd = terrain_h(298.0, -575.0)
    ab.add_cyl(fr.pt(298.0, -575.0, y_pd - 1.0), fr.pt(298.0, -575.0, y_pd + 0.14), 22.0, 21.5, 22, M_POND)
    # Two manicured green football training pitches connecting AquaPark & Parkstadion directly to Rundsporthalle!
    for (pcx, pcz, pw, pl) in ((298.0, -478.0, 58.0, 96.0), (382.0, -496.0, 56.0, 92.0)):
        lr_f = LocalRot(fr, pcx, pcz, deg=-1.0)
        yf_min, yf_max, yf_avg = lr_f.min_max_h(-pw * 0.5, pw * 0.5, -pl * 0.5, pl * 0.5)
        yf = max(yf_avg + 0.22, terrain_h(pcx, pcz) + 0.20)
        lr_f.box(ab, -pw * 0.5 - 1.2, pw * 0.5 + 1.2, -pl * 0.5 - 1.2, pl * 0.5 + 1.2, yf_min - 2.2, yf, M_CONC, M_GRASS, 10.0)
        ab.add_quad(lr_f.pt(-pw * 0.5, pl * 0.5, yf + 0.04), lr_f.pt(pw * 0.5, pl * 0.5, yf + 0.04),
                    lr_f.pt(pw * 0.5, -pl * 0.5, yf + 0.04), lr_f.pt(-pw * 0.5, -pl * 0.5, yf + 0.04),
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M_PITCH)
        add_football_goal(ab, lr_f, 0.0, -pl * 0.46, face_dir_v=1.0, gy_override=yf + 0.04)
        add_football_goal(ab, lr_f, 0.0, pl * 0.46, face_dir_v=-1.0, gy_override=yf + 0.04)

    # Crisp 'SPORTPARK BAUNATAL' directional totems (one at AquaPark entrance, one facing Rundsporthalle!)
    for (tx, tz, fdir) in ((354.0, -722.0, Vector((0, 1, 0))), (515.0, -412.0, Vector((0, -1, 0)))):
        pt = fr.terrain_pt(tx, tz)
        add_sign_plate(ab, pt + Vector((0, 0, 2.4)), fdir, Vector((0, 0, 1)), 1.75, 4.2, "sportpark_totem", M_ATLAS, M_DARK, 0.24, double_sided=True)

    # Lush Stadtpark deciduous trees separating AquaPark & training pitches (no static placeholder cars — DriveSim spawns PBR vehicles!)
    tree_spots = [
        (256, -640), (262, -605), (278, -592), (326, -586), (350, -582), (388, -578), (434, -588),
        (456, -618), (452, -654), (260, -545), (338, -542), (424, -552), (460, -525), (468, -460),
        (338, -445), (255, -430), (428, -425), (492, -435), (518, -465), (505, -535),
    ]
    for idx_t, (tx, tz) in enumerate(tree_spots):
        add_deciduous_tree(ab, fr.terrain_pt(tx, tz, -0.1), rng.uniform(9.5, 14.5), rng.uniform(3.8, 5.2),
                           rng, M_LEAF1 if idx_t % 2 == 0 else M_LEAF2, n_cards=13)

    return export_bn_glb(ab, mats, "Baunatal_AquaPark_Rundsporthalle", "baunatal_aquapark_rundsporthalle")


# ==============================================================================
# GLB 3: HEINRICH-NORDHOFF-STRASSE / ALTENBAUNA CONNECTING CORRIDOR (94 REAL BUILDINGS!)
# ==============================================================================
def build_heinrich_nordhoff_corridor():
    clear_scene()
    ensure_textures()
    mats = make_bn_materials()
    fr = LocalFrame(*ANCHORS["baunatal_heinrich_nordhoff_corridor"])
    ab = ArchBuilder()
    rng = random.Random(3422530)

    msk = MASKS["baunatal_heinrich_nordhoff_corridor"]
    b_list = [
        r for r in _ALL_OBBS
        if msk["minX"] <= r["cx"] <= msk["maxX"] and msk["minZ"] <= r["cz"] <= msk["maxZ"]
        and r["area"] >= 45.0
    ]
    # Build every real HVBG LoD2 residential & commercial building with 22 cm recessed 3D relief!
    for r in sorted(b_list, key=lambda x: (round(x["cx"], 1), round(x["cz"], 1))):
        # Commercial retail along Heinrich-Nordhoff-Strasse / Neue Strasse junction (Z ~ -640..-440, area >= 260 m2)
        is_comm = (r["area"] >= 260.0 and -660.0 <= r["cz"] <= -440.0)
        add_hessian_building(ab, fr, r, rng, commercial=is_comm)

    # Street furniture along Altenbauna / Heinrich-Nordhoff-Strasse / Neue Strasse connector:
    # German Haltestelle Bus Shelter + H sign near Altenbauna junction (1282, -578, clear of road!)
    bs_x, bs_z = 1282.0, -576.5
    y_bs = terrain_h(bs_x, bs_z)
    lr_bs = LocalRot(fr, bs_x, bs_z, deg=-12.0)
    lr_bs.box(ab, -2.6, 2.6, -0.9, 0.9, y_bs + 2.55, y_bs + 2.74, M_DARK, M_STEEL, 2.0)
    lr_bs.box(ab, -2.5, 2.5, 0.72, 0.85, y_bs + 0.15, y_bs + 2.55, M_GLASS, M_DARK, 2.0)
    lr_bs.box(ab, -1.8, 1.8, 0.15, 0.58, y_bs + 0.45, y_bs + 0.56, M_OCHRE, M_OCHRE, 1.5)  # passenger bench
    for ux_p in (-2.4, -0.8, 0.8, 2.4):
        ab.add_cyl(lr_bs.pt(ux_p, 0.75, y_bs - 0.3), lr_bs.pt(ux_p, 0.75, y_bs + 2.6), 0.06, 0.06, 6, M_DARK)
    ab.add_cyl(lr_bs.pt(3.4, -0.4, y_bs - 0.3), lr_bs.pt(3.4, -0.4, y_bs + 3.2), 0.045, 0.045, 6, M_STEEL)
    add_sign_plate(ab, lr_bs.pt(3.4, -0.4, y_bs + 2.85), -lr_bs.eu, lr_bs.ez, 0.62, 0.62, "bus_stop", M_ATLAS, M_ATLAS, 0.04, double_sided=True)

    # Streetlamps, clipped garden hedges, parked cars & street trees (strictly road-clearance checked!)
    lamp_pts = [
        (1265, -575), (1310, -576), (1355, -582), (1405, -586), (1450, -578),
        (1298, -365), (1316, -402), (1336, -440), (1354, -475), (1385, -422), (1412, -372),
        (1285, -715), (1335, -745), (1385, -765), (1435, -770),
    ]
    car_cols = [M_SGREY, M_WHITE, M_DARK, M_RED, M_BLUE]
    for idx_l, (lx, lz) in enumerate(lamp_pts):
        if min_road_dist(lx, lz) >= 4.2:
            add_streetlamp(ab, fr.terrain_pt(lx, lz), height=8.2, arm_dir=Vector((0, -1, 0)))
        cx_p, cz_p = lx + 4.5, lz + 6.0
        if idx_l % 2 == 0 and min_road_dist(cx_p, cz_p) >= 6.8:
            add_parked_car(ab, fr, cx_p, cz_p, deg=rng.uniform(-18, 18), body_mat=car_cols[idx_l % len(car_cols)])
        hx, hz = lx - 4.0, lz + 7.5
        if min_road_dist(hx, hz) >= 7.0:
            yh = terrain_h(hx, hz)
            lr_h = LocalRot(fr, hx, hz, deg=rng.uniform(-15, 15))
            lr_h.box(ab, -4.2, 4.2, -0.55, 0.55, yh - 0.3, yh + 1.15, M_HEDGE, M_HEDGE, 2.0)
        tx, tz = lx + 9.0, lz + 10.0
        if min_road_dist(tx, tz) >= 7.2:
            add_deciduous_tree(ab, fr.terrain_pt(tx, tz, -0.1), rng.uniform(7.5, 11.2), rng.uniform(2.8, 3.8),
                               rng, M_LEAF1 if idx_l % 2 == 0 else M_LEAF2, n_cards=10)

    return export_bn_glb(ab, mats, "Baunatal_Heinrich_Nordhoff_Corridor", "baunatal_heinrich_nordhoff_corridor")


# ==============================================================================
# GLB 4: ALTENBAUNA / PORSCHESTRASSE / L3219 VW-WERK WEST GATEWAY (AUTOHAUS BAUNATAL!)
# ==============================================================================
def build_altenbauna_vw_gateway():
    clear_scene()
    ensure_textures()
    mats = make_bn_materials()
    fr = LocalFrame(*ANCHORS["baunatal_altenbauna_vw_gateway"])
    ab = ArchBuilder()
    rng = random.Random(3422540)

    msk = MASKS["baunatal_altenbauna_vw_gateway"]
    b_list = [
        r for r in _ALL_OBBS
        if msk["minX"] <= r["cx"] <= msk["maxX"] and msk["minZ"] <= r["cz"] <= msk["maxZ"]
        and r["area"] >= 80.0
    ]

    for r in sorted(b_list, key=lambda x: -x["area"]):
        cx, cz, lu, lv, deg = r["cx"], r["cz"], r["lu"], r["lv"], r["deg"]
        if lv > lu:
            lu, lv = lv, lu
            deg = deg + 90.0
        # Iconic large Autohaus Baunatal dealership showrooms (N03, N25, N26, N28 -> area >= 1000 m2!)
        if r["area"] >= 1000.0:
            lr = LocalRot(fr, cx, cz, deg)
            hu, hv = lu * 0.5, lv * 0.5
            y_min, y_max, y_avg = lr.min_max_h(-hu, hu, -hv, hv)
            h_top = max(6.4, min(9.8, r["h_max"] + 0.5))
            # Modern silver-grey & white automotive dealership showroom + dark anthracite parapet
            lr.box(ab, -hu, hu, -hv, hv, y_min - 3.2, y_avg + h_top, M_SGREY, M_DARK, 6.0)
            lr.box(ab, -hu - 0.15, hu + 0.15, -hv - 0.15, hv + 0.15, y_avg + h_top - 0.4, y_avg + h_top + 0.75, M_DARK, M_STEEL, 4.0)
            # Crisp VW/Audi deep-blue corporate accent fascia stripe wrapping dealership parapet
            lr.box(ab, -hu - 0.20, hu + 0.20, -hv - 0.20, hv + 0.20, y_avg + h_top - 1.35, y_avg + h_top - 0.25, M_BLUE, M_BLUE, 4.0)
            # Tall floor-to-ceiling 22 cm recessed showroom curtain glazing along BOTH long walls!
            n_g = max(3, int((lu - 4.0) / 5.5))
            step_g = (lu - 4.0) / n_g
            for kg in range(n_g):
                ug = -hu + 2.0 + (kg + 0.5) * step_g
                add_recessed_window(ab, lr, "S", ug, y_avg + 0.4, y_avg + h_top - 1.55, step_g * 0.72, hv, M_STEEL, M_GLASS, M_CONC, 0.24, proud_box=True)
                add_recessed_window(ab, lr, "N", ug, y_avg + 0.4, y_avg + h_top - 1.55, step_g * 0.72, -hv, M_STEEL, M_GLASS, M_CONC, 0.24, proud_box=True)
            # Glazed automotive service workshop sectional garage doors on East end (+u)
            for vg in (-hv * 0.45, 0.0, hv * 0.45):
                add_sign_plate(ab, lr.pt(hu + 0.10, vg, y_avg + 2.3), lr.eu, lr.ez, 3.8, 3.6, "garage_glass", M_ATLAS, M_DARK, 0.08)
            # Proud rooftop solar PV array on flat dealership roof (visible in 02_esri_sat_heinrich_nordhoff!)
            lr.box(ab, -hu + 2.5, hu - 2.5, -hv + 2.5, hv - 2.5, y_avg + h_top + 0.45, y_avg + h_top + 1.05, M_STEEL, M_SOLAR, 6.0)
            # Cantilevered glass dealership entrance canopy + 'AUTOHAUS BAUNATAL · VW · AUDI · SEAT · CUPRA' sign!
            lr.box(ab, -6.5, 6.5, hv, hv + 4.2, y_avg + 4.2, y_avg + 4.8, M_WHITE, M_DARK, 3.0)
            add_sign_plate(ab, lr.pt(0.0, hv + 4.3, y_avg + 4.6), lr.ev, lr.ez, 11.5, 3.2, "autohaus_sign", M_ATLAS, M_DARK, 0.12)
            # Display cars parked cleanly in front of the showroom!
            car_cols = [M_WHITE, M_BLUE, M_RED, M_SGREY, M_DARK, M_ORANGE]
            for kc in range(6):
                wx_c, wz_c = lr.wxz(-hu + 5.0 + kc * 6.0, hv + 7.5)
                add_parked_car(ab, fr, wx_c, wz_c, deg=deg + 90.0, body_mat=car_cols[kc % len(car_cols)])
        else:
            add_hessian_building(ab, fr, r, rng, commercial=True)

    # Iconic 11 m tall Autohaus Baunatal gateway brand pylon at Porschestrasse / Ulmenstrasse corner
    p_py = fr.terrain_pt(1558.0, -868.0)
    ab.add_cyl(p_py - Vector((0, 0, 1.5)), p_py + Vector((0, 0, 11.2)), 0.45, 0.38, 8, M_BLUE)
    add_sign_plate(ab, p_py + Vector((0, 0, 8.8)), Vector((-1, 0.3, 0)).normalized(), Vector((0, 0, 1)), 5.8, 2.6, "autohaus_sign", M_ATLAS, M_BLUE, 0.32, double_sided=True)

    # Lush Bauna-valley embankment deciduous trees along L 3219 / Ulmenstrasse bridging to VW Werk Kassel!
    for idx_t in range(22):
        tz = -1080.0 + idx_t * 24.0
        tx = 1482.0 + rng.uniform(-8.0, 12.0)
        add_deciduous_tree(ab, fr.terrain_pt(tx, tz, -0.1), rng.uniform(9.5, 14.0), rng.uniform(3.6, 4.8),
                           rng, M_LEAF1 if idx_t % 2 == 0 else M_LEAF2, n_cards=11)
        if idx_t % 3 == 0:
            add_streetlamp(ab, fr.terrain_pt(1560.0, tz), height=8.8, arm_dir=Vector((1, 0, 0)))

    return export_bn_glb(ab, mats, "Baunatal_Altenbauna_VW_Gateway", "baunatal_altenbauna_vw_gateway")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    ensure_textures()
    builders = [
        ("baunatal_parkstadion",                build_parkstadion),
        ("baunatal_aquapark_rundsporthalle",    build_aquapark_rundsporthalle),
        ("baunatal_heinrich_nordhoff_corridor", build_heinrich_nordhoff_corridor),
        ("baunatal_altenbauna_vw_gateway",      build_altenbauna_vw_gateway),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = set(a.split("=", 1)[1].split(","))

    print("\n=== BUILDING BAUNATAL-NORD CONNECTING CORRIDOR (4 MODULAR GLBS) ===")
    tot_tris = 0
    tot_kb = 0.0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
        tot_kb += kb
    print(f"=== COMPLETE: {tot_tris} total tris | {tot_kb/1024.0:.2f} MB across exported GLBs ===\n")
