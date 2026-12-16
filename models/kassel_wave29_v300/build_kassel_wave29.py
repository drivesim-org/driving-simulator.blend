#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 29 Architectural 3D Builder (Schwalm-Eder Water Fortress, Volcanic Castle Peak & Historic Saltworks):
  1. schwalmstadt_ziegenhain_water_fortress.glb (1537 Wasserfestung Ziegenhain, Schloss, Schlosskirche, Moat & Fachwerk)
  2. felsberg_felsburg_castle_peak.glb          (11th-c. Volcanic Peak Felsburg 30m Butterfassturm, Stadtkirche & Fachwerk)
  3. bad_sooden_allendorf_gradierwerk.glb       (140m Timber & Blackthorn Gradierwerk, WerratalTherme, Kurhaus & Werra Fachwerk)

Zero baked stick-trees, zero static cars, baseline JPEG/PNG only, 0 Draco/WebP/SOF2/Cyrillic.
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave29_common import (
    ANCHORS, MASKS, OBBS_JSON, TERRAIN_JSON,
    M_WHITE, M_OCHRE, M_ROSE, M_RUBBLE, M_BASALT, M_CREAM_TWR,
    M_FW_WHITE, M_FW_CREAM, M_RSLATE, M_RTILE, M_COPPER, M_OAK,
    M_SCHWARZ, M_COBBLE, M_MOAT, M_POOL, M_GLASS, M_DARK, M_GOLD,
    M_RED, M_ATLAS,
    ArchBuilder, LocalFrame, LocalRot, clear_scene, terrain_h,
    make_w29_materials, add_recessed_window, add_sign_plate,
    add_gabled_roof, add_hipped_roof, add_flagpole, add_fachwerk_house,
    export_w29_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)
with open(TERRAIN_JSON, "r") as _tf:
    ALL_TGRIDS = json.load(_tf)


def _in_mask(o, mk, margin=2.0):
    return (mk["minX"] + margin <= o["cx"] <= mk["maxX"] - margin and
            mk["minZ"] + margin <= o["cz"] <= mk["maxZ"] - margin)


def _far_from_heroes(o, heroes):
    for hx, hz, hr in heroes:
        if math.hypot(o["cx"] - hx, o["cz"] - hz) < hr:
            return False
    return True


def _add_welsche_haube(ab, base_pt, rad, slate_h=5.2, lantern_h=2.4, cap_h=3.2):
    """Baroque slate-and-copper onion dome with 8-column open lantern & gold spire finial."""
    ab.add_lathe(base_pt, [
        (rad + 0.10, 0.0), (rad + 0.35, slate_h * 0.32),
        (rad * 0.84, slate_h * 0.65), (rad * 0.45, slate_h * 0.88),
        (rad * 0.34, slate_h),
    ], 16, M_COPPER, 3.0)
    ab.add_textured_cyl(base_pt + Vector((0, 0, slate_h - 0.1)),
                        base_pt + Vector((0, 0, slate_h + lantern_h)),
                        rad * 0.30, rad * 0.28, 8, M_GLASS, M_COPPER, 2.0)
    for ci in range(8):
        ang = 2.0 * math.pi * ci / 8.0
        cp = base_pt + Vector((math.cos(ang) * (rad * 0.34), math.sin(ang) * (rad * 0.34), slate_h - 0.05))
        ab.add_cyl(cp, cp + Vector((0, 0, lantern_h + 0.1)), 0.09, 0.09, 6, M_COPPER)
    ab.add_lathe(base_pt + Vector((0, 0, slate_h + lantern_h - 0.05)), [
        (rad * 0.38, 0.0), (rad * 0.42, cap_h * 0.28),
        (rad * 0.22, cap_h * 0.65), (0.05, cap_h),
    ], 12, M_COPPER, 2.0)
    ab.add_beam(base_pt + Vector((0, 0, slate_h + lantern_h + cap_h - 0.1)),
                base_pt + Vector((0, 0, slate_h + lantern_h + cap_h + 2.2)), 0.12, 0.12, M_GOLD)


# ============================================================================
# 1. SCHWALMSTADT-ZIEGENHAIN 1537 WATER FORTRESS (WASSERFESTUNG ZIEGENHAIN)
# ============================================================================
def build_schwalmstadt_ziegenhain_water_fortress():
    stem = "schwalmstadt_ziegenhain_water_fortress"
    zone = "ziegenhain"
    clear_scene()
    mats = make_w29_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1537)

    # 1A. Real Carved Festungsgraben Water Moat (only inside real FSB terrain moat cells < 211.0 m!)
    tg = ALL_TGRIDS[zone]
    H = tg["heights"]
    x0, z0, step, nx, nz = tg["x0"], tg["z0"], tg["step"], tg["nx"], tg["nz"]
    mk = MASKS[stem]
    y_water = 210.75
    for iz in range(nz - 1):
        wz = z0 + iz * step
        if not (mk["minZ"] - 10.0 <= wz <= mk["maxZ"] + 10.0):
            continue
        for ix in range(nx - 1):
            wx = x0 + ix * step
            if not (mk["minX"] - 10.0 <= wx <= mk["maxX"] + 10.0):
                continue
            h_min = min(H[iz][ix], H[iz][ix + 1], H[iz + 1][ix], H[iz + 1][ix + 1])
            if h_min < 211.10:
                p0 = fr.pt(wx, wz, y_water)
                p1 = fr.pt(wx + step, wz, y_water)
                p2 = fr.pt(wx + step, wz + step, y_water)
                p3 = fr.pt(wx, wz + step, y_water)
                ab.add_quad(p0, p3, p2, p1, [(0, 0), (0, 0.4), (0.4, 0.4), (0.4, 0)], M_MOAT)

    # 1B. Massive Stone Star-Bastion Escarpment Wall wrapping the NE Horseshoe Bastion (-11362, 37905)
    # Using crisp UV-scaled LocalRot.box walls dipping -6.5 m cleanly into the water moat!
    yb_f = 212.2
    bastion_pts = [
        (-11418.0, 37878.0),
        (-11400.0, 37855.0),
        (-11368.0, 37846.0),
        (-11332.0, 37852.0),
        (-11306.0, 37874.0),
        (-11300.0, 37912.0),
        (-11308.0, 37952.0),
        (-11334.0, 37974.0),
    ]
    for k in range(len(bastion_pts) - 1):
        ax0, az0 = bastion_pts[k]
        bx0, bz0 = bastion_pts[k + 1]
        mx, mz = 0.5 * (ax0 + bx0), 0.5 * (az0 + bz0)
        dx, dz = bx0 - ax0, bz0 - az0
        hl = 0.5 * math.hypot(dx, dz) + 0.8
        lr_b = LocalRot(fr, mx, mz, math.degrees(math.atan2(dz, dx)))
        # Thick fortress rampart descending deep into moat + stone parapet cap
        lr_b.box(ab, -hl, hl, -1.6, 1.6, yb_f - 6.5, yb_f + 3.2, M_RUBBLE, M_COBBLE, 4.4)
        lr_b.box(ab, -hl - 0.1, hl + 0.1, -1.85, 1.85, yb_f + 3.15, yb_f + 3.60, M_CREAM_TWR, M_CREAM_TWR, 3.0)
    # Corner Fortress Watchturrets overlooking the northern & eastern water moat!
    for tx, tz in ((-11368.0, 37846.0), (-11306.0, 37874.0)):
        ab.add_textured_cyl(fr.pt(tx, tz, yb_f - 6.5), fr.pt(tx, tz, yb_f + 8.5), 3.6, 3.4, 10, M_RUBBLE, M_RSLATE, 3.8)
        ab.add_textured_cyl(fr.pt(tx, tz, yb_f + 8.4), fr.pt(tx, tz, yb_f + 13.4), 3.9, 0.05, 10, M_RSLATE, M_RSLATE, 2.8)

    # Curved East Bastion Historic Fortress Wings (exact HVBG coords (-11355.4, 37933.5) & (-11325.4, 37934.2))
    for cx, cz, lu, lv, deg, hh in [
        (-11355.4, 37928.0, 26.0, 12.0, -25.0, 11.2),
        (-11330.0, 37918.0, 28.0, 11.5, 45.0,  11.2),
        (-11332.0, 37950.0, 26.0, 11.5, -52.0, 10.8),
    ]:
        lr_w = LocalRot(fr, cx, cz, deg)
        hu, hv = lu * 0.5, lv * 0.5
        lr_w.box(ab, -hu, hu, -hv, hv, yb_f - 5.0, yb_f + 3.0, M_RUBBLE, M_COBBLE, 4.4)
        lr_w.box(ab, -hu, hu, -hv, hv, yb_f + 2.95, yb_f + hh, M_OCHRE, M_RSLATE, 4.4)
        add_hipped_roof(ab, lr_w, hu, hv, yb_f + hh, 4.2, M_RSLATE, 2.6, 0.45)
        for uk in (-8.5, -4.2, 0.0, 4.2, 8.5):
            for wz0 in (yb_f + 4.2, yb_f + 7.6):
                add_recessed_window(ab, lr_w, "S", uk, wz0, wz0 + 1.8, 1.3, hv, M_WHITE, M_GLASS, M_DARK, 0.20, proud_box=True)
                add_recessed_window(ab, lr_w, "N", uk, wz0, wz0 + 1.8, 1.3, -hv, M_WHITE, M_GLASS, M_DARK, 0.20, proud_box=True)

    # 1C. SCHLOSS ZIEGENHAIN (1537 Renaissance 4-Wing Palace + 34m Copper-Domed Schlossturm!)
    # North Palas Wing with 4 iconic dark-slate gabled dormers (Zwerchhaeuser!)
    lr_np = LocalRot(fr, -11424.0, 37942.0, 174.6)
    lr_np.box(ab, -16.2, 16.2, -6.8, 6.8, yb_f - 5.0, yb_f + 3.2, M_RUBBLE, M_COBBLE, 4.2)
    lr_np.box(ab, -16.2, 16.2, -6.8, 6.8, yb_f + 3.15, yb_f + 13.6, M_WHITE, M_RSLATE, 4.5)
    add_gabled_roof(ab, lr_np, 16.2, 6.8, yb_f + 13.6, 6.8, M_RSLATE, M_WHITE, 0.48)
    for du in (-10.8, -3.6, 3.6, 10.8):
        # 4 iconic Renaissance gabled dormers on BOTH sides!
        for sv in (-4.8, 4.8):
            lr_np.box(ab, du - 1.9, du + 1.9, sv - 1.8, sv + 1.8, yb_f + 13.5, yb_f + 16.6, M_WHITE, M_RSLATE, 3.2)
            add_gabled_roof(ab, lr_np, 1.9, 1.8, yb_f + 16.6, 2.2, M_RSLATE, M_WHITE, 0.25, uc=du, vc=sv)
            add_recessed_window(ab, lr_np, "S" if sv > 0 else "N", du, yb_f + 14.1, yb_f + 15.9, 1.25,
                                sv + (1.8 if sv > 0 else -1.8), M_WHITE, M_GLASS, M_DARK, 0.16, proud_box=True)
        for fl in range(3):
            wz0 = yb_f + 4.1 + fl * 3.1
            add_recessed_window(ab, lr_np, "S", du, wz0, wz0 + 1.85, 1.4, 6.8, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True)
            add_recessed_window(ab, lr_np, "N", du, wz0, wz0 + 1.85, 1.4, -6.8, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True)

    # Iconic 34m Round Copper-Domed Schlossturm / Luederturm (-11388.3, 37960.2)!
    st_x, st_z = -11388.3, 37960.2
    ab.add_textured_cyl(fr.pt(st_x, st_z, yb_f - 5.0), fr.pt(st_x, st_z, yb_f + 22.8), 4.6, 4.4, 16, M_WHITE, M_CREAM_TWR, 4.4)
    ab.add_textured_cyl(fr.pt(st_x, st_z, yb_f + 22.3), fr.pt(st_x, st_z, yb_f + 23.0), 4.85, 4.85, 16, M_CREAM_TWR, M_CREAM_TWR, 3.0)
    _add_welsche_haube(ab, fr.pt(st_x, st_z, yb_f + 22.9), 4.75, slate_h=5.2, lantern_h=2.5, cap_h=3.2)
    lr_st = LocalRot(fr, st_x, st_z, 0.0)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        ra = math.radians(ang_d)
        n_v = Vector((math.cos(ra), -math.sin(ra), 0.0))
        add_sign_plate(ab, fr.pt(st_x + math.cos(ra) * 4.52, st_z + math.sin(ra) * 4.52, yb_f + 19.6),
                       n_v, Vector((0, 0, 1)), 2.2, 2.2, "clock_gold", M_ATLAS, M_DARK, 0.07)

    # East, West & South Courtyard Wings of Schloss Ziegenhain
    lr_ew = LocalRot(fr, -11398.4, 37963.5, 90.0)
    lr_ew.box(ab, -15.5, 15.5, -6.5, 6.5, yb_f - 5.0, yb_f + 12.8, M_WHITE, M_RSLATE, 4.4)
    add_gabled_roof(ab, lr_ew, 15.5, 6.5, yb_f + 12.8, 6.0, M_RSLATE, M_WHITE, 0.45)
    for uk in (-10.0, -5.0, 0.0, 5.0, 10.0):
        for wz0 in (yb_f + 4.0, yb_f + 8.0):
            add_recessed_window(ab, lr_ew, "S", uk, wz0, wz0 + 1.85, 1.35, 6.5, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True)
            add_recessed_window(ab, lr_ew, "N", uk, wz0, wz0 + 1.85, 1.35, -6.5, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True)

    lr_ww = LocalRot(fr, -11443.9, 37967.9, 87.9)
    lr_ww.box(ab, -17.0, 17.0, -5.2, 5.2, yb_f - 5.0, yb_f + 11.4, M_WHITE, M_RSLATE, 4.4)
    add_gabled_roof(ab, lr_ww, 17.0, 5.2, yb_f + 11.4, 5.2, M_RSLATE, M_WHITE, 0.42)
    for uk in (-11.0, -5.5, 0.0, 5.5, 11.0):
        for wz0 in (yb_f + 3.6, yb_f + 7.4):
            add_recessed_window(ab, lr_ww, "S", uk, wz0, wz0 + 1.8, 1.35, 5.2, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True)
            add_recessed_window(ab, lr_ww, "N", uk, wz0, wz0 + 1.8, 1.35, -5.2, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True)

    lr_sw = LocalRot(fr, -11430.0, 37995.5, 42.0)
    lr_sw.box(ab, -15.5, 15.5, -5.6, 5.6, yb_f - 5.0, yb_f + 2.6, M_RUBBLE, M_COBBLE, 4.2)
    lr_sw.box(ab, -15.5, 15.5, -5.6, 5.6, yb_f + 2.55, yb_f + 10.6, M_WHITE, M_RTILE, 4.4)
    add_hipped_roof(ab, lr_sw, 15.5, 5.6, yb_f + 10.6, 4.8, M_RTILE, 2.8, 0.42)
    for uk in (-11.6, -7.2, 7.2, 11.6):
        for wz0 in (yb_f + 3.4, yb_f + 7.0):
            add_recessed_window(ab, lr_sw, "S", uk, wz0, wz0 + 1.9, 1.45, 5.6, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True, fast=True)
    for uk in (-11.6, -5.8, 0.0, 5.8, 11.6):
        add_recessed_window(ab, lr_sw, "N", uk, yb_f + 6.8, yb_f + 8.7, 1.4, -5.6, M_WHITE, M_GLASS, M_CREAM_TWR, 0.22, proud_box=True, fast=True)
    # Recessed palace courtyard archway below the Wasserfestung banner
    add_recessed_window(ab, lr_sw, "S", 0.0, yb_f + 0.1, yb_f + 3.4, 3.2, 5.6, M_CREAM_TWR, M_DARK, M_COBBLE, 0.30, proud_box=True, fast=True)
    add_sign_plate(ab, lr_sw.pt(0.0, 5.75, yb_f + 4.8), lr_sw.ev, lr_sw.ez, 8.6, 1.55, "schloss_ziegenhain", M_ATLAS, M_DARK, 0.09)
    add_sign_plate(ab, lr_sw.pt(0.0, 5.75, yb_f + 7.8), lr_sw.ev, lr_sw.ez, 2.1, 2.1, "coat_hessen", M_ATLAS, M_DARK, 0.08)

    # 1D. SCHLOSSKIRCHE ZIEGENHAIN (1:1 from 04_wiki_ziegenhain_kirche_2.jpg — -11478.5, 37989.6!)
    lr_sk = LocalRot(fr, -11478.5, 37989.6, 164.6)
    ky_min, ky_max, ky_avg = lr_sk.min_max_h(-11.5, 11.5, -9.0, 9.0)
    kb = ky_avg + 0.15
    # Quarry-rubble nave
    lr_sk.box(ab, -11.4, 11.4, -8.8, 8.8, ky_min - 5.0, kb + 10.2, M_RUBBLE, M_RSLATE, 4.2)
    add_hipped_roof(ab, lr_sk, 11.4, 8.8, kb + 10.2, 7.6, M_RSLATE, hip_inset=5.4, overhang=0.52)
    # 3 tall Gothic pointed-arch lancet windows on BOTH south (Paradeplatz) & north facades!
    for face_lbl, fc in (("N", -8.8), ("S", 8.8)):
        for uk in (-6.6, 0.0, 6.6):
            wz0 = kb + (4.2 if uk == 0.0 else 1.8)
            add_recessed_window(ab, lr_sk, face_lbl, uk, wz0, kb + 8.6, 2.15, fc, M_CREAM_TWR, M_GLASS, M_RUBBLE, 0.28, proud_box=True)
        # Red-sandstone Renaissance portal framing sage/copper double doors!
        lr_sk.box(ab, -2.1, 2.1, fc - 0.35, fc + 0.35, kb, kb + 4.1, M_ROSE, M_ROSE, 2.5)
        lr_sk.box(ab, -1.25, 1.25, fc - 0.42, fc + 0.42, kb, kb + 3.2, M_COPPER, M_COPPER, 2.5)
    # Iconic central square slate belfry w/ 3 louver vents, open viewing gallery railing & octagonal slate cupola turret!
    lr_sk.box(ab, -3.2, 3.2, -3.2, 3.2, kb + 15.8, kb + 22.0, M_RSLATE, M_RSLATE, 3.0)
    # 3 dark louver slats on south & north faces of belfry
    for lu_x in (-1.7, 0.0, 1.7):
        lr_sk.box(ab, lu_x - 0.55, lu_x + 0.55, -3.32, 3.32, kb + 19.6, kb + 21.3, M_DARK, M_DARK, 2.0)
    # Open viewing gallery platform & perimeter railing
    lr_sk.box(ab, -3.6, 3.6, -3.6, 3.6, kb + 21.9, kb + 22.25, M_DARK, M_COBBLE, 3.0)
    for rx in (-3.45, 3.45):
        ab.add_beam(lr_sk.pt(rx, -3.45, kb + 23.2), lr_sk.pt(rx, 3.45, kb + 23.2), 0.08, 0.08, M_DARK)
    for ry in (-3.45, 3.45):
        ab.add_beam(lr_sk.pt(-3.45, ry, kb + 23.2), lr_sk.pt(3.45, ry, kb + 23.2), 0.08, 0.08, M_DARK)
    ab.add_textured_cyl(lr_sk.pt(0.0, 0.0, kb + 22.2), lr_sk.pt(0.0, 0.0, kb + 25.0), 1.65, 1.55, 8, M_RSLATE, M_RSLATE, 2.5)
    ab.add_textured_cyl(lr_sk.pt(0.0, 0.0, kb + 24.9), lr_sk.pt(0.0, 0.0, kb + 27.6), 1.85, 0.05, 8, M_RSLATE, M_RSLATE, 2.5)
    ab.add_beam(lr_sk.pt(0.0, 0.0, kb + 27.4), lr_sk.pt(0.0, 0.0, kb + 29.8), 0.10, 0.10, M_GOLD)

    # 1E. Paradeplatz Cobblestone Historic Square (-11472, 38028, strictly clear of live perimeter lanes!) + 3 Flags!
    lr_pp = LocalRot(fr, -11472.0, 38028.0, -15.0)
    py = terrain_h(-11472.0, 38028.0, zone)
    lr_pp.box(ab, -22.0, 22.0, -14.0, 14.0, py - 1.5, py + 0.06, M_COBBLE, M_COBBLE, 4.5)
    add_flagpole(ab, fr, -11456.0, 38014.0, 9.5, [M_RED, M_WHITE])
    add_flagpole(ab, fr, -11452.0, 38016.0, 9.5, [M_DARK, M_RED, M_GOLD])
    add_flagpole(ab, fr, -11448.0, 38018.0, 9.5, [M_RED, M_GOLD])

    # 1F. Museum der Schwalm (-11500.8, 37998.4) + 38 Real HVBG LoD2 Schwalm 3D Fachwerk Fortress-Town Houses!
    heroes = [
        (-11418.0, 37965.0, 44.0), (-11345.0, 37930.0, 42.0),
        (-11478.5, 37989.6, 18.0), (-11472.0, 38028.0, 19.0),
    ]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 65.0]
    candidates.sort(key=lambda o: math.hypot(o["cx"] + 11500.8, o["cz"] - 37998.4))
    for idx_o, o in enumerate(candidates[:40]):
        sk = "museum_schwalm" if idx_o == 0 else None
        add_fachwerk_house(ab, fr, o, rng, shop_key=sk, max_floors=3, skirt=5.5)

    return export_w29_glb(ab, mats, "Schwalmstadt_Ziegenhain_Water_Fortress", stem, jpeg_q=76)


# ============================================================================
# 2. FELSBERG — 11TH-C. VOLCANIC BASALT PEAK FELSBURG & 30M BUTTERFASSTURM
# ============================================================================
def build_felsberg_felsburg_castle_peak():
    stem = "felsberg_felsburg_castle_peak"
    zone = "felsberg"
    clear_scene()
    mats = make_w29_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1060)
    mk = MASKS[stem]

    # 2A. ICONIC 11TH-C. FELSBURG CASTLE CROWNING THE 210m VOLCANIC BASALT PEAK (1415.5, 12981.7)
    # 1:1 from 05_wiki_felsburg_1.jpg & 05_wiki_felsburg_2.jpg!
    bf_x, bf_z = 1415.5, 12981.7
    yb = terrain_h(bf_x, bf_z, zone)  # ~210.4 m!

    # Deep volcanic basalt cliff foundation & fortress plateau (-15 m steep basalt peak skirts!)
    lr_fc = LocalRot(fr, 1412.0, 12980.0, 15.0)
    lr_fc.box(ab, -26.0, 22.0, -14.0, 16.0, yb - 16.0, yb + 0.4, M_BASALT, M_COBBLE, 4.6)

    # 30-METER CREAM-WHITE PLASTERED CIRCULAR "BUTTERFASSTURM" (Butter-Churn 2-Tier Medieval Keep!)
    # Lower basalt socket -> Wider cream-white cylinder (r=5.2 m, h=17.5 m) -> Stone cornice -> Narrower upper watchtower (r=3.35 m, h=12.5 m)!
    ab.add_textured_cyl(fr.pt(bf_x, bf_z, yb - 14.0), fr.pt(bf_x, bf_z, yb + 2.5), 5.55, 5.35, 20, M_BASALT, M_BASALT, 4.2)
    ab.add_textured_cyl(fr.pt(bf_x, bf_z, yb + 2.4), fr.pt(bf_x, bf_z, yb + 18.8), 5.20, 5.05, 20, M_CREAM_TWR, M_CREAM_TWR, 4.5)
    # Projecting stone cornice ring at the Butterfass step-in!
    ab.add_textured_cyl(fr.pt(bf_x, bf_z, yb + 18.5), fr.pt(bf_x, bf_z, yb + 19.3), 5.42, 5.35, 20, M_BASALT, M_COBBLE, 3.0)
    # Upper narrower circular cream-white watchtower cylinder!
    ab.add_textured_cyl(fr.pt(bf_x, bf_z, yb + 19.2), fr.pt(bf_x, bf_z, yb + 30.8), 3.38, 3.30, 20, M_CREAM_TWR, M_CREAM_TWR, 4.0)
    # Top projecting stone viewing rim & crenelated parapet!
    ab.add_textured_cyl(fr.pt(bf_x, bf_z, yb + 30.4), fr.pt(bf_x, bf_z, yb + 31.3), 3.68, 3.68, 20, M_CREAM_TWR, M_COBBLE, 3.0)
    # Narrow recessed medieval tower slits on lower & upper tiers
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        lr_sl = LocalRot(fr, bf_x, bf_z, ang_d)
        add_recessed_window(ab, lr_sl, "S", 0.0, yb + 15.2, yb + 17.0, 0.85, 5.10, M_BASALT, M_DARK, M_BASALT, 0.16, proud_box=True)
        add_recessed_window(ab, lr_sl, "S", 0.0, yb + 28.0, yb + 29.6, 0.78, 3.35, M_BASALT, M_DARK, M_BASALT, 0.16, proud_box=True)
    # Fluttering Hessen red-white flag crowning the 30m Butterfassturm!
    add_flagpole(ab, fr, bf_x, bf_z, 6.2, [M_RED, M_WHITE], y_override=yb + 31.2)

    # Rugged Dark Volcanic Basalt Curtain Walls (Ringmauer), Slate-Roofed Burgkapelle & Palas (matching Wikimedia photos!)
    # South-west Burgkapelle & Palas wing (1402.8, 12978.2)
    lr_bk = LocalRot(fr, 1402.0, 12980.0, 16.0)
    lr_bk.box(ab, -12.0, 8.0, -7.0, 9.0, yb - 15.0, yb + 9.2, M_BASALT, M_RSLATE, 4.4)
    add_hipped_roof(ab, lr_bk, 10.0, 8.0, yb + 9.2, 4.4, M_RSLATE, 3.0, 0.45, uc=-2.0, vc=1.0)
    for uk in (-7.5, -2.5, 2.5):
        add_recessed_window(ab, lr_bk, "S", uk, yb + 4.4, yb + 6.8, 1.55, 9.0, M_CREAM_TWR, M_GLASS, M_BASALT, 0.22, proud_box=True)
    # East Bastion Square Keep Block & Ringmauer (1426.7, 12989.2)
    lr_eb = LocalRot(fr, 1425.0, 12989.0, 19.9)
    lr_eb.box(ab, -9.5, 9.5, -7.5, 7.5, yb - 16.0, yb + 8.8, M_BASALT, M_COBBLE, 4.4)
    lr_eb.box(ab, -9.7, 9.7, -7.7, 7.7, yb + 8.75, yb + 9.25, M_RUBBLE, M_COBBLE, 3.0)
    add_recessed_window(ab, lr_eb, "S", 0.0, yb + 4.8, yb + 6.9, 1.9, 7.5, M_CREAM_TWR, M_DARK, M_BASALT, 0.22, proud_box=True)
    add_sign_plate(ab, lr_eb.pt(0.0, 7.72, yb + 2.8), lr_eb.ev, lr_eb.ez, 7.6, 1.55, "burg_felsburg", M_ATLAS, M_DARK, 0.10)
    add_flagpole(ab, fr, 1432.0, 12991.0, 7.5, [M_RED, M_WHITE], y_override=yb + 9.2)
    # North Basalt Curtain Wall (Ringmauer) along cliff crest
    lr_nw = LocalRot(fr, 1404.0, 12966.5, 14.8)
    lr_nw.box(ab, -24.0, 24.0, -1.6, 1.6, yb - 15.0, yb + 7.2, M_BASALT, M_COBBLE, 4.4)
    # Iconic Lower NW Round Basalt Watchtower (1366.2, 12958.9, visible at far right of 05_wiki_felsburg_1.jpg & left of _2.jpg!)
    wt_y = terrain_h(1366.2, 12958.9, zone)
    ab.add_textured_cyl(fr.pt(1366.2, 12958.9, wt_y - 12.0), fr.pt(1366.2, 12958.9, wt_y + 10.5), 3.4, 3.3, 14, M_BASALT, M_COBBLE, 3.8)
    ab.add_textured_cyl(fr.pt(1366.2, 12958.9, wt_y + 10.2), fr.pt(1366.2, 12958.9, wt_y + 12.2), 3.85, 3.85, 14, M_BASALT, M_COBBLE, 3.2)

    # 2B. HISTORIC EV. STADTKIRCHE FELSBERG (1416.3, 13080.4, h=33.5m tower + 1428.8, 13077.8 nave!)
    lr_fk = LocalRot(fr, 1425.0, 13079.0, -8.5)
    ky_min, ky_max, ky_avg = lr_fk.min_max_h(-13.0, 14.0, -6.5, 6.5)
    ky = ky_avg + 0.15
    # West Square Sandstone/Rubble Bell Tower (h=19.8m + 14m octagonal slate spire = 33.8m!)
    lr_fk.box(ab, -13.0, -5.0, -4.2, 4.2, ky_min - 6.0, ky + 19.8, M_RUBBLE, M_RSLATE, 4.2)
    ab.add_textured_cyl(lr_fk.pt(-9.0, 0.0, ky + 19.6), lr_fk.pt(-9.0, 0.0, ky + 33.6), 3.8, 0.06, 8, M_RSLATE, M_RSLATE, 2.8)
    ab.add_beam(lr_fk.pt(-9.0, 0.0, ky + 33.3), lr_fk.pt(-9.0, 0.0, ky + 36.0), 0.12, 0.12, M_GOLD)
    add_sign_plate(ab, lr_fk.pt(-9.0, 4.32, ky + 16.5), lr_fk.ev, lr_fk.ez, 2.1, 2.1, "clock_gold", M_ATLAS, M_DARK, 0.07)
    add_sign_plate(ab, lr_fk.pt(-9.0, -4.32, ky + 16.5), -lr_fk.ev, lr_fk.ez, 2.1, 2.1, "clock_gold", M_ATLAS, M_DARK, 0.07)
    # Stone Nave & Steep Warm Terracotta Hipped Roof (matches 05_wiki_felsburg_2.jpg bottom-left!)
    lr_fk.box(ab, -5.0, 14.0, -5.8, 5.8, ky_min - 6.0, ky + 10.6, M_RUBBLE, M_RTILE, 4.2)
    add_hipped_roof(ab, lr_fk, 9.5, 5.8, ky + 10.6, 7.2, M_RTILE, hip_inset=3.8, overhang=0.48, uc=4.5, vc=0.0)
    for uk in (-1.0, 3.8, 8.6):
        add_recessed_window(ab, lr_fk, "S", uk, ky + 2.8, ky + 8.4, 1.75, 5.8, M_CREAM_TWR, M_GLASS, M_RUBBLE, 0.24, proud_box=True)
        add_recessed_window(ab, lr_fk, "N", uk, ky + 2.8, ky + 8.4, 1.75, -5.8, M_CREAM_TWR, M_GLASS, M_RUBBLE, 0.24, proud_box=True)

    # 2C. RATHAUS FELSBERG (1441.7, 13076.3) & 42 Real HVBG LoD2 White/Dark-Timber Hessian Fachwerk Old-Town Houses!
    heroes = [
        (1412.0, 12980.0, 38.0), (1366.2, 12958.9, 14.0),
        (1425.0, 13079.0, 18.0),
    ]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: math.hypot(o["cx"] - 1441.7, o["cz"] - 13076.3))
    for idx_o, o in enumerate(candidates[:42]):
        sk = "rathaus_felsberg" if idx_o == 0 else None
        add_fachwerk_house(ab, fr, o, rng, shop_key=sk, max_floors=3, skirt=7.5)

    return export_w29_glb(ab, mats, "Felsberg_Felsburg_Castle_Peak", stem, jpeg_q=76)


# ============================================================================
# 3. BAD SOODEN-ALLENDORF — 140M TIMBER & BLACKTHORN GRADIERWERK + SPA TOWN
# ============================================================================
def build_bad_sooden_allendorf_gradierwerk():
    stem = "bad_sooden_allendorf_gradierwerk"
    zone = "bsa"
    clear_scene()
    mats = make_w29_materials()
    ab = ArchBuilder()
    fr = LocalFrame(*ANCHORS[stem], zone)
    rng = random.Random(1538)
    mk = MASKS[stem]

    # 3A. MONUMENTAL 140M TIMBER & BLACKTHORN GRADIERWERK (1:1 from 06_wiki_bsa_gradierwerk_1 & _2 & satellite!)
    # Exact HVBG axis: (39349.2, -2252.0) to (39481.3, -2300.3), center=(39415.2, -2276.2), deg=-20.05 deg!
    lr_gr = LocalRot(fr, 39415.2, -2276.2, -20.05)
    gy_min, gy_max, gy_avg = lr_gr.min_max_h(-68.0, 68.0, -7.0, 7.0)
    yg = gy_avg + 0.05  # ~148.4 m

    # Build West Wing (u=-66..-5.5) and East Wing (u=+5.5..+62.0) of the 140m Gradierwerk!
    for u0, u1 in [(-66.0, -5.5), (5.5, 62.0)]:
        # Stone/Oak Brine Collection Trough Base (Solebecken) dipping -4.0 m into ground
        lr_gr.box(ab, u0, u1, -3.2, 3.2, gy_min - 4.0, yg + 1.15, M_RUBBLE, M_OAK, 4.0)
        # Dense Sloped Dark-Blackthorn Brushwood Core (Schwarzdorn, tapered 3.8m bottom -> 2.4m top, 11.4m tall!)
        b00 = lr_gr.pt(u0, -1.9, yg + 1.1); b10 = lr_gr.pt(u1, -1.9, yg + 1.1)
        b11 = lr_gr.pt(u1,  1.9, yg + 1.1); b01 = lr_gr.pt(u0,  1.9, yg + 1.1)
        t00 = lr_gr.pt(u0, -1.2, yg + 11.5); t10 = lr_gr.pt(u1, -1.2, yg + 11.5)
        t11 = lr_gr.pt(u1,  1.2, yg + 11.5); t01 = lr_gr.pt(u0,  1.2, yg + 11.5)
        ul = (u1 - u0) / 3.8
        hl = 10.4 / 3.8
        ab.add_quad(b00, b10, t10, t00, [(0, 0), (ul, 0), (ul, hl), (0, hl)], M_SCHWARZ)
        ab.add_quad(b11, b01, t01, t11, [(0, 0), (ul, 0), (ul, hl), (0, hl)], M_SCHWARZ)
        ab.add_quad(b10, b11, t11, t10, [(0, 0), (1, 0), (1, hl), (0, hl)], M_SCHWARZ)
        ab.add_quad(b01, b00, t00, t01, [(0, 0), (1, 0), (1, hl), (0, hl)], M_SCHWARZ)
        ab.add_quad(t00, t10, t11, t01, [(0, 0), (ul, 0), (ul, 1), (0, 1)], M_OAK)

        # Upper Wooden Brine-Trough Catwalk & Safety Handrail crowning the 11.5 m blackthorn wall!
        lr_gr.box(ab, u0, u1, -1.55, 1.55, yg + 11.45, yg + 11.85, M_OAK, M_OAK, 3.0)
        for sv in (-1.45, 1.45):
            ab.add_beam(lr_gr.pt(u0, sv, yg + 12.85), lr_gr.pt(u1, sv, yg + 12.85), 0.12, 0.12, M_OAK)

        # Continuous Covered Lower Walkway Galleries (Wandelgang) on BOTH South & North Sides!
        for side in (-1.0, 1.0):
            # Elevated oak promenade deck + handrail
            lr_gr.box(ab, u0, u1, side * 1.9, side * 5.2, yg + 0.55, yg + 0.85, M_OAK, M_OAK, 3.5)
            ab.add_beam(lr_gr.pt(u0, side * 5.05, yg + 1.85), lr_gr.pt(u1, side * 5.05, yg + 1.85), 0.12, 0.12, M_OAK)
            ab.add_beam(lr_gr.pt(u0, side * 5.05, yg + 1.35), lr_gr.pt(u1, side * 5.05, yg + 1.35), 0.10, 0.10, M_OAK)
            # Warm Terracotta Clay-Tile Lean-To Roof sheltering the promenade gallery!
            r_in0 = lr_gr.pt(u0, side * 1.85, yg + 4.35); r_in1 = lr_gr.pt(u1, side * 1.85, yg + 4.35)
            r_ot0 = lr_gr.pt(u0, side * 5.65, yg + 3.25); r_ot1 = lr_gr.pt(u1, side * 5.65, yg + 3.25)
            if side > 0:
                ab.add_quad(r_ot0, r_ot1, r_in1, r_in0, [(0, 0), (ul, 0), (ul, 1.2), (0, 1.2)], M_RTILE)
                ab.add_quad(r_in0, r_in1, r_ot1, r_ot0, [(0, 0), (ul, 0), (ul, 1.2), (0, 1.2)], M_OAK)
            else:
                ab.add_quad(r_in0, r_in1, r_ot1, r_ot0, [(0, 0), (ul, 0), (ul, 1.2), (0, 1.2)], M_RTILE)
                ab.add_quad(r_ot0, r_ot1, r_in1, r_in0, [(0, 0), (ul, 0), (ul, 1.2), (0, 1.2)], M_OAK)

        # Rhythmic Heavy Weathered Oak A-Frame Timber Posts & Iconic Long Diagonal Buttress Struts (every 4.8 m)!
        n_bays = max(4, int(round((u1 - u0) / 4.8)))
        for bi in range(n_bays + 1):
            ub = u0 + (bi / n_bays) * (u1 - u0)
            for side in (-1.0, 1.0):
                # Tall vertical wall timber post hugging the Schwarzdorn core
                ab.add_beam(lr_gr.pt(ub, side * 1.95, yg), lr_gr.pt(ub, side * 1.30, yg + 12.8), 0.28, 0.28, M_OAK)
                # Iconic long outer diagonal A-frame raking buttress strut anchored to stone block on promenade!
                if bi % 2 == 0:
                    ab.add_beam(lr_gr.pt(ub, side * 6.55, yg + 0.1), lr_gr.pt(ub, side * 1.45, yg + 11.4), 0.26, 0.26, M_OAK)
                    lr_gr.box(ab, ub - 0.35, ub + 0.35, side * 6.2, side * 6.9, yg - 0.8, yg + 0.45, M_RUBBLE, M_COBBLE, 2.0)
                else:
                    # Secondary mid-height diagonal brace & walkway roof post
                    ab.add_beam(lr_gr.pt(ub, side * 4.95, yg), lr_gr.pt(ub, side * 4.95, yg + 3.45), 0.22, 0.22, M_OAK)
                    ab.add_beam(lr_gr.pt(ub, side * 2.1, yg + 4.3), lr_gr.pt(ub, side * 1.55, yg + 9.2), 0.22, 0.22, M_OAK)

    # Central Timber Gateway Portal bridging the two wings (u=-5.5..+5.5) w/ Iconic White/Red-Crest Sign on BOTH faces!
    lr_gr.box(ab, -5.8, 5.8, -2.4, 2.4, yg + 4.6, yg + 11.6, M_SCHWARZ, M_OAK, 3.8)
    for up_c in (-5.2, 5.2):
        for sv in (-2.2, 2.2, -5.0, 5.0):
            ab.add_beam(lr_gr.pt(up_c, sv, yg), lr_gr.pt(up_c, sv, yg + 11.8), 0.34, 0.34, M_OAK)
    lr_gr.box(ab, -6.0, 6.0, -5.6, 5.6, yg + 4.4, yg + 4.9, M_OAK, M_RTILE, 3.5)
    add_sign_plate(ab, lr_gr.pt(0.0,  5.72, yg + 5.65),  lr_gr.ev, lr_gr.ez, 10.6, 1.55, "gradierwerk_bsa", M_ATLAS, M_DARK, 0.10)
    add_sign_plate(ab, lr_gr.pt(0.0, -5.72, yg + 5.65), -lr_gr.ev, lr_gr.ez, 10.6, 1.55, "gradierwerk_bsa", M_ATLAS, M_DARK, 0.10)

    # East Square Timber & Terracotta Windmuehlenturm / Pumpenturm (u=+65.5, 39479, -2299, h=16.8m!) + Flag!
    lr_gr.box(ab, 61.5, 69.5, -4.2, 4.2, gy_min - 4.0, yg + 13.8, M_FW_CREAM, M_RTILE, 4.0)
    add_hipped_roof(ab, lr_gr, 4.0, 4.2, yg + 13.8, 4.6, M_RTILE, hip_inset=2.2, overhang=0.55, uc=65.5, vc=0.0)
    tw_wx, tw_wz = lr_gr.wxz(65.5, 0.0)
    add_flagpole(ab, fr, tw_wx, tw_wz, 5.0, [M_RED, M_WHITE], y_override=yg + 18.2)
    # West End Timber Pavilion (u=-68.5, 39349, -2252, h=14.2m!)
    lr_gr.box(ab, -71.5, -65.5, -3.5, 3.5, gy_min - 4.0, yg + 11.8, M_FW_WHITE, M_RTILE, 3.8)
    add_hipped_roof(ab, lr_gr, 3.0, 3.5, yg + 11.8, 3.8, M_RTILE, hip_inset=1.5, overhang=0.45, uc=-68.5, vc=0.0)

    # 3B. WERRATAL THERME & OUTDOOR TURQUOISE SALTWATER POOLS (directly north of Gradierwerk: 39425, -2355!)
    lr_wt = LocalRot(fr, 39425.0, -2355.0, 10.0)
    ty = terrain_h(39425.0, -2355.0, zone)
    # Sleek modern glazed thermal bath complex + twin hexagonal dark-slate spa domes (exact satellite layout!)
    lr_wt.box(ab, -16.0, 18.0, -26.0, 22.0, ty - 4.0, ty + 8.6, M_WHITE, M_RSLATE, 4.5)
    for uk in (-10.0, -3.0, 4.0, 11.0):
        add_recessed_window(ab, lr_wt, "S", uk, ty + 1.2, ty + 6.8, 5.2, 22.0, M_DARK, M_GLASS, M_COBBLE, 0.25, proud_box=True)
    # Twin Hexagonal Slate Thermal Domes
    for dx_d, dz_d, rad_d in ((39424.0, -2358.0, 11.5), (39418.0, -2410.0, 10.0)):
        ab.add_textured_cyl(fr.pt(dx_d, dz_d, ty + 7.5), fr.pt(dx_d, dz_d, ty + 11.2), rad_d, rad_d * 0.96, 6, M_GLASS, M_RSLATE, 3.5, smooth=False)
        ab.add_textured_cyl(fr.pt(dx_d, dz_d, ty + 11.1), fr.pt(dx_d, dz_d, ty + 14.8), rad_d + 0.5, 1.2, 6, M_RSLATE, M_RSLATE, 3.5, smooth=False)
    add_sign_plate(ab, lr_wt.pt(0.0, 22.2, ty + 7.5), lr_wt.ev, lr_wt.ez, 9.2, 1.85, "werratal_therme", M_ATLAS, M_DARK, 0.10)
    # Sparkling Turquoise Outdoor Saltwater Solebecken Pools (west side of WerratalTherme, exact satellite location!)
    lr_pl = LocalRot(fr, 39398.0, -2344.0, -18.0)
    lr_pl.box(ab, -14.0, 14.0, -9.5, 9.5, ty - 2.0, ty + 0.25, M_COBBLE, M_COBBLE, 3.5)
    lr_pl.box(ab, -11.5, 11.5, -7.0, 7.0, ty + 0.10, ty + 0.32, M_POOL, M_POOL, 4.0)

    # 3C. HISTORIC KURHAUS & WANDELHALLE (39387.6, -2458.9 & 39350.2, -2456.4 — sweeping terracotta-roofed spa pavilions!)
    lr_kh = LocalRot(fr, 39380.0, -2462.0, -21.3)
    ky = terrain_h(39380.0, -2462.0, zone)
    lr_kh.box(ab, -34.0, 32.0, -7.5, 7.5, ky - 4.0, ky + 9.2, M_OCHRE, M_RTILE, 4.4)
    add_hipped_roof(ab, lr_kh, 33.0, 7.5, ky + 9.2, 5.4, M_RTILE, 3.6, 0.50, uc=-1.0, vc=0.0)
    for uk in range(-26, 28, 6):
        add_recessed_window(ab, lr_kh, "S", uk, ky + 1.4, ky + 4.4, 2.4, 7.5, M_WHITE, M_GLASS, M_COBBLE, 0.22, proud_box=True)
        add_recessed_window(ab, lr_kh, "S", uk, ky + 5.4, ky + 7.8, 2.0, 7.5, M_WHITE, M_GLASS, M_COBBLE, 0.22, proud_box=True)
    add_sign_plate(ab, lr_kh.pt(0.0, 7.72, ky + 4.8), lr_kh.ev, lr_kh.ez, 8.8, 2.2, "kurhaus_bsa", M_ATLAS, M_DARK, 0.09)

    # 3D. SALZMUSEUM / SOODENER HOF (39474.9, -2179.3, h=19.5m!) & ~38 Real HVBG LoD2 Werra Fachwerk Spa Houses!
    lr_sm = LocalRot(fr, 39474.9, -2179.3, 64.1)
    sy_min, sy_max, sy_avg = lr_sm.min_max_h(-18.0, 18.0, -7.4, 7.4)
    sy = sy_avg + 0.1
    lr_sm.box(ab, -18.5, 18.5, -7.2, 7.2, sy_min - 5.0, sy + 3.4, M_RUBBLE, M_COBBLE, 4.2)
    lr_sm.box(ab, -18.7, 18.7, -7.4, 7.4, sy + 3.35, sy + 11.4, M_FW_WHITE, M_RTILE, 4.2)
    add_hipped_roof(ab, lr_sm, 18.7, 7.4, sy + 11.4, 6.2, M_RTILE, 3.6, 0.48)
    for uk in (-13.0, -6.5, 0.0, 6.5, 13.0):
        for wz0 in (sy + 4.4, sy + 8.0):
            add_recessed_window(ab, lr_sm, "S", uk, wz0, wz0 + 1.85, 1.45, 7.4, M_WHITE, M_GLASS, M_DARK, 0.20, proud_box=True)
            add_recessed_window(ab, lr_sm, "N", uk, wz0, wz0 + 1.85, 1.45, -7.4, M_WHITE, M_GLASS, M_DARK, 0.20, proud_box=True)
    add_sign_plate(ab, lr_sm.pt(0.0, 7.62, sy + 3.8), lr_sm.ev, lr_sm.ez, 7.2, 1.65, "salzmuseum_bsa", M_ATLAS, M_DARK, 0.09)

    heroes = [
        (39385.0, -2265.0, 36.0), (39452.0, -2290.0, 36.0),
        (39425.0, -2355.0, 38.0), (39418.0, -2410.0, 22.0),
        (39380.0, -2462.0, 38.0), (39474.9, -2179.3, 24.0),
    ]
    candidates = [o for o in ALL_OBBS[zone] if _in_mask(o, mk, 2.0) and _far_from_heroes(o, heroes) and o["lu"] * o["lv"] >= 60.0]
    candidates.sort(key=lambda o: o["lu"] * o["lv"], reverse=True)
    for o in candidates[:38]:
        add_fachwerk_house(ab, fr, o, rng, shop_key=None, max_floors=3, skirt=5.5)

    return export_w29_glb(ab, mats, "Bad_Sooden_Allendorf_Gradierwerk", stem, jpeg_q=76)


def main():
    r1 = build_schwalmstadt_ziegenhain_water_fortress()
    r2 = build_felsberg_felsburg_castle_peak()
    r3 = build_bad_sooden_allendorf_gradierwerk()
    print("\n=== WAVE 29 EXPORT SUMMARY ===")
    for name, (tris, kb) in [
        ("schwalmstadt_ziegenhain_water_fortress.glb", r1),
        ("felsberg_felsburg_castle_peak.glb", r2),
        ("bad_sooden_allendorf_gradierwerk.glb", r3),
    ]:
        print(f"  {name:46s}: {tris:6d} tris | {kb:7.1f} KB")


if __name__ == "__main__":
    main()
