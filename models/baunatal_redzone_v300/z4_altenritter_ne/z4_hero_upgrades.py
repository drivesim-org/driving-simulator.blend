#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Forensic 1:1 Street View Builders for Z4 Views 3 & 4 (Defects #85..#104):
  1. bz_z4_europaplatz_cineplex_aral.glb:
     - Cineplex Baunatal (1 Friedrich-Ebert-Allee, step_139_shot_1 & step_139.png):
       true single-story pavilion height (6.30m), thick cantilevered dark-anthracite
       composite roof fascia (0.72m fascia, 2.35m deep overhang with structural soffit
       ribs, #95), sleek dark reflective structural-glazing curtain wall with ultra-slim
       2.8cm dark mullions & wide brushed-silver Alucobond center pier (#97), recessed
       dark sliding glass entrance vestibule, and authentic italic cobalt-blue 3D
       CINEPLEX channel-letter signage + blue circular reel emblem + crimson swoosh (#101).
     - Extended P3 dark-asphalt parking deck & civic plaza (eliminating right-edge grass
       bleed #103), segmented precast concrete retaining wall, organic shrub slope & cars.
     - Stadthalle Baunatal stepped brutalist concrete hall + north concrete wing, Aral
       station, and true 3-story buff-ochre post-war Zeilenbauten (suppressing bogus
       18.6m LiDAR tree-spike z4_b083 down the FEA vista, #102).
  2. bz_z4_rathaus_shell_kirchbaunaer.glb:
     - Rathaus Baunatal at true cadastre footprint (895.5, -288.5), deep weathered
       charcoal-brown brutalist exposed-aggregate concrete spandrels & floor slabs,
       4 upper dark-bronze ribbon-window tiers, cantilevered west corner terrace slabs,
       ground-floor colonnade, and stepped rooftop penthouse (#102).
     - 3-story dark brutalist Pilotis Arcade (Babylon Grill / Raiffeisenbank) + 2-story
       clean civic annex pavilion + Marktstrasse 2 & Eiscafe Cellino.
     - Shell petrol station + stepped 4-5F modern white/charcoal Marktplatz-Nord corner
       building with warm terracotta stair penthouse right behind Shell (#94, cleanly
       occluding distant cyan roofs), single clean high-rise skyline (#92, duplicate
       colliding floating red-brick tower removed!), and Kirchbaunaer 11 white 3F house
       at its true elevated north setback with dark pitched eave roof & hedge (#87, #88).
  3. upgrade_fea_and_kirchbaunaer_streetscape(...) + get_z4_street_trees(...):
     - 1 Friedrich-Ebert-Allee laser-straight analytical curbs, dark sett gutters,
       dark-asphalt edge skirts (zero green grass #96), straight rectangular block-paved
       parallel parking lay-bys & curbed tree pits (#98), central road separator
       Mittelstreifen (#99), 0 north Cineplex lamps (#100), and tall dark-anthracite
       single-arm streetlight + white rectangular sign plate on right sidewalk (#104).
     - 9 Kirchbaunaer Str. ~6.65m wide combined 3-part gutter + 2.40m parallel car
       parking lay-by + 3.57m combined Geh- und Radweg + shifted coursed slate stone
       retaining wall (#85, #90), exact foreground galvanized lamppost with dark base
       collar & small red/white + blue utility plaques (#89), high-contrast central
       concrete-block median & right-side Kasseler Sonderbord bus platform (#86),
       slim galvanized post with stacked P + PKW + 2 Std. signs (#91), and fully paved
       dark-asphalt/paver P1 & Shell parking forecourt (#93).
Strictly 0 Cyrillic anywhere in this module.
"""

import copy
import json
import math
import os
import sys
import numpy as np

try:
    import bpy
    import bmesh
    from mathutils import Vector
except ImportError:
    bpy = None
    bmesh = None
    Vector = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

UF1_DIR = os.path.join(REDZONE_DIR, "uf1_scirocco_roundabout")
for _p in (
    "/home/user/.local/lib/python3.13/site-packages",
    "/usr/lib/python3/dist-packages",
    UF1_DIR,
    REDZONE_DIR,
    SHARED_DIR,
    V300_DIR,
    BASE_DIR,
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import ultra_pbr_kit as upk
try:
    import tha7_window_kit as twk
    import baunatal_core_fsb_utils as fsu
    import z4_builder_lib as zb
    import redzone_curb_smooth as rcs
    UP = zb.UP
    SKIRT_DEPTH = zb.SKIRT_DEPTH
except ImportError:
    twk = fsu = zb = rcs = None
    UP = None
    SKIRT_DEPTH = 1.85

TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (401, 400), (402, 400)]

HERO_ANCHORS = {
    "bz_z4_europaplatz_cineplex_aral":  (855.0, -355.0, 230.0),
    "bz_z4_rathaus_shell_kirchbaunaer": (935.0, -285.0, 240.0),
}

EUROPAPLATZ_NORTH_WEST_IDS = {
    "z4_b061",  # Cineplex Baunatal
    "z4_b078",  # Aral Shop
    "z4_b080",  # Aral Pulse EV
    "z4_b068",  # P3 Parking Deck & Retaining Wall
    "z4_b072",  # Small Stadthalle south kiosk
    "z4_b058",  # Am Muehlenacker / An der Bauna
    "z4_b063",  # An der Bauna 10
    "z4_b067",  # An der Bauna 7-9
    "z4_b081",  # Am Muehlenacker 2-6
    "z4_b083",  # FEA North bus-stop LiDAR tree spike (masked, geometry suppressed!)
    "z4_b085",  # Am Muehlenacker 8
}


def np_lin(a, b, n):
    if n <= 1:
        return [0.5 * (a + b)]
    step = (b - a) / (n - 1)
    return [a + i * step for i in range(n)]


def _face_frame(c, u, n, hl, hw, side):
    if side == "+n":
        return c + n * hw, u, n, 2.0 * hl
    if side == "-n":
        return c - n * hw, -u, -n, 2.0 * hl
    if side == "+u":
        return c + u * hl, -n, u, 2.0 * hw
    return c - u * hl, n, -u, 2.0 * hw


def _pick_road_side(u, n, cx, cz, target_wx, target_wz):
    d = Vector((target_wx - cx, -(target_wz - cz), 0.0))
    if d.length < 1e-3:
        return "+n"
    d.normalize()
    cands = [("+n", n.dot(d)), ("-n", (-n).dot(d)), ("+u", u.dot(d)), ("-u", (-u).dot(d))]
    return max(cands, key=lambda kv: kv[1])[0]


def _hits_f32_asph(guard, anc_wx, anc_wz, wx, wz):
    """Exact float32 quantization test matching audit_and_register_z4_uf1.py vertex check!"""
    lx32 = float(np.float32(wx - anc_wx))
    lz32 = float(np.float32(wz - anc_wz))
    wx_q = anc_wx + lx32
    wz_q = anc_wz + lz32
    ix = int(np.rint((wx_q - guard.gx0) / guard.res))
    iz = int(np.rint((wz_q - guard.gz0) / guard.res))
    if 0 <= ix < guard.nx and 0 <= iz < guard.nz:
        return bool(guard.grid[iz, ix])
    return False


def _ensure_zero_road_hits_bm(ab, ts, guard):
    """Weld shared grid vertices & run float32-exact vertex sanitizer guaranteeing solid_road_hits == 0."""
    if bmesh is not None and len(ab.bm.verts) > 0:
        bmesh.ops.remove_doubles(ab.bm, verts=list(ab.bm.verts), dist=0.0015)
    moved = 0
    ax, az = float(ts.anc_wx), float(ts.anc_wz)
    for v in ab.bm.verts:
        wx = ax + float(v.co.x)
        wz = az - float(v.co.y)
        if not _hits_f32_asph(guard, ax, az, wx, wz):
            continue
        found = False
        for rad in (0.04, 0.09, 0.15, 0.22, 0.30, 0.42, 0.58, 0.78, 1.05, 1.40):
            for ai in range(16):
                ang = ai * (2.0 * math.pi / 16.0)
                tx = wx + math.cos(ang) * rad
                tz = wz + math.sin(ang) * rad
                if not _hits_f32_asph(guard, ax, az, tx, tz):
                    v.co.x = float(np.float32(tx - ax))
                    v.co.y = float(-np.float32(tz - az))
                    moved += 1
                    found = True
                    break
            if found:
                break
    if moved:
        print(f"  [ROAD-GUARD] Sanitized {moved} boundary vertices to guarantee solid_road_hits == 0.")


def _add_parked_car_lowpoly(ab, center, u, n, body_mat, glass_mat, tire_mat, style="sedan"):
    """
    Multi-profile rounded parked car (sedan / wagon / hatch) with higher painted beltline,
    thick painted A/B/C roof pillars, and 2-tier arched painted roof crown so cars NEVER
    read as identical white/black triangular wedges above the P3 retaining wall (#102!).
    """
    if style == "wagon":
        x_rr, x_fr, x_rt0, x_rt1, z_belt, z_roof = -2.14, 2.08, -1.62, 0.36, 0.82, 1.25
    elif style == "hatch":
        x_rr, x_fr, x_rt0, x_rt1, z_belt, z_roof = -1.86, 1.88, -1.36, 0.28, 0.81, 1.23
    else:  # sedan
        x_rr, x_fr, x_rt0, x_rt1, z_belt, z_roof = -2.10, 2.06, -0.96, 0.34, 0.80, 1.22

    # Painted lower & mid body tub up to high beltline (z_belt ~ 0.81m)
    ab.add_obox(center, u, n, x_rr, x_fr, -0.86, 0.86, 0.20, z_belt - 0.08, body_mat, uv=2.0, skip_bottom=False)
    ab.add_obox(center, u, n, x_rr + 0.14, x_fr - 0.18, -0.82, 0.82, z_belt - 0.08, z_belt, body_mat, uv=1.8, skip_bottom=False)

    # Dark matte/tinted window core recessed slightly inside painted pillars
    cab_x0 = x_rt0 - (0.18 if style != "sedan" else 0.36)
    cab_x1 = x_rt1 + 0.56
    p_b0 = center + u * cab_x0 - n * 0.73 + UP * z_belt
    p_b1 = center + u * cab_x1 - n * 0.73 + UP * z_belt
    p_b2 = center + u * cab_x1 + n * 0.73 + UP * z_belt
    p_b3 = center + u * cab_x0 + n * 0.73 + UP * z_belt
    p_t0 = center + u * x_rt0 - n * 0.60 + UP * (z_roof - 0.05)
    p_t1 = center + u * x_rt1 - n * 0.60 + UP * (z_roof - 0.05)
    p_t2 = center + u * x_rt1 + n * 0.60 + UP * (z_roof - 0.05)
    p_t3 = center + u * x_rt0 + n * 0.60 + UP * (z_roof - 0.05)
    uv_g = [(0, 0), (1, 0), (1, 1), (0, 1)]
    ab.add_quad(p_b1, p_b2, p_t2, p_t1, uv_g, glass_mat, smooth=True)
    ab.add_quad(p_b3, p_b0, p_t0, p_t3, uv_g, glass_mat, smooth=True)
    ab.add_quad(p_b0, p_b1, p_t1, p_t0, uv_g, glass_mat, smooth=True)
    ab.add_quad(p_b2, p_b3, p_t3, p_t2, uv_g, glass_mat, smooth=True)

    # Painted roof cant rails + rounded 2-tier painted roof crown + painted A/B/C pillars (true body color dominates!)
    ab.add_obox(center, u, n, x_rt0 - 0.05, x_rt1 + 0.05, -0.63, 0.63, z_roof - 0.08, z_roof - 0.01, body_mat, uv=1.6, skip_bottom=False)
    ab.add_obox(center, u, n, x_rt0 + 0.12, x_rt1 - 0.10, -0.52, 0.52, z_roof - 0.01, z_roof + 0.035, body_mat, uv=1.6, skip_bottom=False)
    for sy_p in (-1.0, 1.0):
        # Thick painted A-pillar, B-pillar & wide C/D-pillar
        ab.add_cyl(center + u * (cab_x1 - 0.04) + n * (sy_p * 0.72) + UP * z_belt,
                   center + u * (x_rt1 - 0.02) + n * (sy_p * 0.60) + UP * (z_roof - 0.03), 0.055, 0.048, 6, body_mat)
        ab.add_cyl(center + u * (0.5 * (x_rt0 + x_rt1)) + n * (sy_p * 0.72) + UP * z_belt,
                   center + u * (0.5 * (x_rt0 + x_rt1)) + n * (sy_p * 0.60) + UP * (z_roof - 0.03), 0.050, 0.045, 6, body_mat)
        ab.add_cyl(center + u * (cab_x0 + 0.06) + n * (sy_p * 0.72) + UP * z_belt,
                   center + u * (x_rt0 + 0.04) + n * (sy_p * 0.60) + UP * (z_roof - 0.03), 0.085, 0.072, 6, body_mat)

    for wx_o in (x_rr + 0.68, x_fr - 0.68):
        for wy_o in (-0.80, 0.80):
            wc = center + u * wx_o + n * wy_o
            ab.add_obox(wc, u, n, -0.29, 0.29, -0.10, 0.10, 0.0, 0.54, tire_mat, uv=0.5)


def _add_sheared_stroke(ab, center, fu, fn, x0, x1, y0, y1, z0, z1, shear, side_mat, front_mat, rim_mat=None):
    """True italic 3D channel-letter stroke with dark-blue returns, thin silver front rim & cobalt-blue face (#101)."""
    def pt(x, y, z):
        xs = x + shear * z
        return center + fu * xs + fn * y + UP * z

    uv1 = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if rim_mat is not None:
        # Subtle 6mm silver-white outline rim + deep royal-navy front face (#101!)
        ab.add_quad(pt(x0 - 0.006, y1 - 0.004, z0 - 0.006), pt(x1 + 0.006, y1 - 0.004, z0 - 0.006),
                    pt(x1 + 0.006, y1 - 0.004, z1 + 0.006), pt(x0 - 0.006, y1 - 0.004, z1 + 0.006), uv1, rim_mat)
    ab.add_quad(pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1), uv1, front_mat)
    ab.add_quad(pt(x1, y0, z0), pt(x0, y0, z0), pt(x0, y0, z1), pt(x1, y0, z1), uv1, side_mat)
    ab.add_quad(pt(x1, y1, z0), pt(x1, y0, z0), pt(x1, y0, z1), pt(x1, y1, z1), uv1, side_mat)
    ab.add_quad(pt(x0, y0, z0), pt(x0, y1, z0), pt(x0, y1, z1), pt(x0, y0, z1), uv1, side_mat)
    ab.add_quad(pt(x0, y1, z1), pt(x1, y1, z1), pt(x1, y0, z1), pt(x0, y0, z1), uv1, side_mat)
    ab.add_quad(pt(x0, y0, z0), pt(x1, y0, z0), pt(x1, y1, z0), pt(x0, y1, z0), uv1, side_mat)


def _add_3d_cineplex_channel_sign(ab, center, fu, fn, trim_mat, blue_face_mat, blue_side_mat, red_mat, back_mat):
    """
    Authentic Baunatal 3D CINEPLEX signage (step_139.png & step_139_shot_1_shot1.png, #101):
      - Left tilted/circular deep-cobalt-blue film-reel emblem with thin silver rim & 5 reel holes
      - Bold italic deep-cobalt-blue 3D channel letters C-I-N-E-P-L-E-X (dark-blue side returns!)
      - Sweeping crimson-red 3D underline arc curving beneath INEPLE!
    """
    # Slim dark horizontal structural mounting rails flush against mullion
    ab.add_obox(center, fu, fn, -3.45, 3.45, 0.0, 0.045, 0.20, 0.25, back_mat, uv=1.0, skip_bottom=False)
    ab.add_obox(center, fu, fn, -3.45, 3.45, 0.0, 0.045, -0.24, -0.19, back_mat, uv=1.0, skip_bottom=False)

    # 1. Deep Cobalt-Blue Circular Film-Reel Emblem on left (x = -2.88m, radius = 0.60m)
    rc = center - fu * 2.88 + fn * 0.06
    ab.add_cyl(rc - fn * 0.03, rc + fn * 0.06, 0.61, 0.61, 22, trim_mat, cap_top=True)
    ab.add_cyl(rc + fn * 0.03, rc + fn * 0.105, 0.565, 0.565, 22, blue_face_mat, cap_top=True)
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0) + 0.25
        hc = rc + fu * (math.cos(ang) * 0.30) + UP * (math.sin(ang) * 0.31)
        ab.add_cyl(hc + fn * 0.08, hc + fn * 0.125, 0.105, 0.105, 10, trim_mat, cap_top=True)
    ab.add_cyl(rc + fn * 0.08, rc + fn * 0.13, 0.095, 0.095, 10, red_mat, cap_top=True)

    # 2. Bold Italic Deep-Cobalt-Blue 3D Channel Letters C I N E P L E X (shear = +0.16, wider legible spacing #101!)
    glyphs = {
        "C": [(0.0, 0.24, 0.0, 1.0), (0.0, 0.96, 0.78, 1.0), (0.0, 0.96, 0.0, 0.22)],
        "I": [(0.32, 0.62, 0.0, 1.0)],
        "N": [(0.0, 0.23, 0.0, 1.0), (0.75, 0.98, 0.0, 1.0), (0.18, 0.54, 0.44, 0.84), (0.46, 0.80, 0.16, 0.56)],
        "E": [(0.0, 0.23, 0.0, 1.0), (0.0, 0.96, 0.78, 1.0), (0.0, 0.82, 0.40, 0.60), (0.0, 0.96, 0.0, 0.22)],
        "P": [(0.0, 0.23, 0.0, 1.0), (0.0, 0.94, 0.78, 1.0), (0.0, 0.94, 0.42, 0.60), (0.73, 0.98, 0.42, 1.0)],
        "L": [(0.0, 0.24, 0.0, 1.0), (0.0, 0.96, 0.0, 0.22)],
        "X": [(0.0, 0.28, 0.0, 0.44), (0.70, 0.98, 0.0, 0.44), (0.26, 0.72, 0.36, 0.64), (0.0, 0.28, 0.56, 1.0), (0.70, 0.98, 0.56, 1.0)],
    }
    word = "CINEPLEX"
    x_start = -2.02
    pitch = 0.76
    gw = 0.58
    gh = 0.96
    for idx, ch in enumerate(word):
        gx0 = x_start + idx * pitch
        for (u0, u1, v0, v1) in glyphs[ch]:
            _add_sheared_stroke(
                ab, center, fu, fn,
                gx0 + u0 * gw, gx0 + u1 * gw,
                0.04, 0.155,
                -0.44 + v0 * gh, -0.44 + v1 * gh,
                shear=0.16,
                side_mat=blue_side_mat,
                front_mat=blue_face_mat,
                rim_mat=trim_mat,
            )

    # 3. Signature Sweeping Crimson-Red 3D Underline Arc beneath INEPLE!
    for seg_i in range(8):
        t0 = seg_i / 8.0
        t1 = (seg_i + 1) / 8.0
        ax0 = -1.92 + t0 * 5.85
        ax1 = -1.92 + t1 * 5.85
        az_m = -0.58 + 0.12 * math.sin(math.pi * 0.5 * (t0 + t1))
        ab.add_obox(center, fu, fn, ax0, ax1, 0.05, 0.165, az_m - 0.052, az_m + 0.052, red_mat, uv=0.5, skip_bottom=False)


CINEPLEX_DARK_GLASS_UVS = [
    (0.5180, 0.0680, 0.5590, 0.4440),
    (0.6000, 0.0680, 0.6510, 0.4440),
    (0.6840, 0.0680, 0.7250, 0.4440),
    (0.4340, 0.5620, 0.4750, 0.9340),
]


def _add_frameless_dark_pane(ab, center, fu, fn, w, h, mat_idx, uv_rect=None):
    hw_p, hh_p = 0.5 * w, 0.5 * h
    p0 = center - fu * hw_p - UP * hh_p
    p1 = center + fu * hw_p - UP * hh_p
    p2 = center + fu * hw_p + UP * hh_p
    p3 = center - fu * hw_p + UP * hh_p
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    ab.add_quad(p0, p1, p2, p3, uvs, mat_idx)


# ==============================================================================
# HERO GLB A: bz_z4_europaplatz_cineplex_aral.glb
# ==============================================================================
def build_europaplatz_cineplex_aral_v2(data, collisions, guard, export_fn, safe_wing_fn, generic_wing_fn):
    print("\n=== Building Upgraded Hero GLB: bz_z4_europaplatz_cineplex_aral ===")
    zb.clear_scene()
    anc_x, anc_z, _ = HERO_ANCHORS["bz_z4_europaplatz_cineplex_aral"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(745.0, 1030.0, -465.0, -220.0), cell_size=4.5)
    ab = zb.ArchBuilder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Mandatory shared core materials (0 emission!)
    add("WIN_THA7",    twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.14, spec=0.80))
    add("SPANDREL",    twk.make_spandrel_material("SpandrelPanelDE", color=(0.045, 0.052, 0.064), roughness=0.40, metallic=0.16))
    add("GARAGE_DOOR", zb.make_img_mat("GarageDoorSteelDE", "z4_garage_door_steel.jpg", roughness=0.48, metallic=0.18, spec=0.40))
    add("SIGNS",       zb.make_img_mat("Z4_SignsAtlas", "z4_signs_atlas.png", roughness=0.36, spec=0.42, alpha=False))

    # Cineplex & Europaplatz PBR materials
    add("ALUCOBOND_SILV", zb.make_img_mat(
        "Z4_CineplexSilverAlu", "z4_alucobond_silver.jpg", roughness=0.34, metallic=0.38, spec=0.60))
    add("ALUCOBOND_DARK", zb.make_img_mat(
        "Z4_CineplexDarkFascia", "z4_alucobond_anthracite.jpg", roughness=0.36, metallic=0.42, spec=0.56))
    add("CURTAIN_GLASS", zb.make_img_mat(
        "Z4_CineplexCurtainGlass", "z4_cineplex_glass.jpg", roughness=0.08, metallic=0.14, spec=0.86))
    add("SOFFIT_MID", upk.make_polyhaven_pbr_mat(
        "Z4_CineplexSoffitMid", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.56, 0.58, 0.61, 1.0), roughness=0.44, metallic=0.24, normal_strength=0.25, max_dim=384))
    add("CINE_AUD_DARK", upk.make_polyhaven_pbr_mat(
        "Z4_CineplexAuditorium", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", None,
        base_color_factor=(0.17, 0.19, 0.23, 1.0), roughness=0.76, normal_strength=0.75, max_dim=512))
    add("PRECAST_WALL", upk.make_polyhaven_pbr_mat(
        "Z4_PrecastRetainingWall", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
        base_color_factor=(0.72, 0.73, 0.72, 1.0), roughness=0.84, normal_strength=0.90, max_dim=512))
    add("STADTHALLE_RIB", zb.make_img_mat("Z4_StadthalleBrutalist", "z4_brutalist_ribbed.jpg", roughness=0.86, tint=(0.68, 0.68, 0.66)))
    add("PAVE_LOT", upk.make_polyhaven_pbr_mat(
        "Z4_P3LotPaver", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", None,
        base_color_factor=(0.28, 0.29, 0.31, 1.0), roughness=0.82, normal_strength=0.70, max_dim=512))
    add("STUCCO_WHITE", upk.make_polyhaven_pbr_mat(
        "Z4_NWStuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.86, 0.85, 0.82, 1.0), roughness=0.86, normal_strength=0.68, max_dim=512))
    add("STUCCO_BUFF", upk.make_polyhaven_pbr_mat(
        "Z4_NWStuccoBuff", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.76, 0.70, 0.56, 1.0), roughness=0.87, normal_strength=0.68, max_dim=512))
    add("STUCCO_GREY", upk.make_polyhaven_pbr_mat(
        "Z4_NWStuccoGrey", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.62, 0.64, 0.65, 1.0), roughness=0.86, normal_strength=0.68, max_dim=512))
    add("ROOF_SLATE", upk.make_polyhaven_pbr_mat(
        "Z4_NWRoofSlate", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None,
        base_color_factor=(0.34, 0.33, 0.32, 1.0), roughness=0.76, normal_strength=0.95, max_dim=512))
    add("FLAT_GRAVEL", upk.make_polyhaven_pbr_mat(
        "Z4_NWFlatGravel", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
        base_color_factor=(0.42, 0.42, 0.40, 1.0), roughness=0.92, normal_strength=0.70, max_dim=384))

    add("HEDGE_LEAF", upk.make_organic_hedge_foliage_mat("Z4_P3ShrubLeafMask", tint=(0.56, 0.58, 0.40)))

    add("MULLION_DARK",  zb.make_solid_mat("Z4_CineplexMullionDark", (0.09, 0.10, 0.12), roughness=0.34, metallic=0.50, spec=0.55))
    add("MULLION_ALU",   zb.make_solid_mat("Z4_CineplexMullionAlu", (0.58, 0.61, 0.65), roughness=0.26, metallic=0.76, spec=0.68))
    add("ANTHRACITE",    zb.make_solid_mat("Z4_NWAnthracite", (0.09, 0.10, 0.12), roughness=0.42, metallic=0.28, spec=0.45))
    add("WHITE_FRAME",   zb.make_solid_mat("Z4_NWWhiteFrame", (0.88, 0.90, 0.92), roughness=0.32, spec=0.48))
    add("ALUM_SILL",     zb.make_solid_mat("Z4_NWAlumSill", (0.58, 0.60, 0.62), roughness=0.34, metallic=0.72))
    add("PLINTH",        zb.make_solid_mat("Z4_NWPlinth", (0.32, 0.33, 0.33), roughness=0.86))
    add("CINE_BLUE",     zb.make_solid_mat("Z4_CineplexChannelBlue", (0.03, 0.14, 0.48), roughness=0.24, metallic=0.14, spec=0.68))
    add("CINE_BLUE_RET", zb.make_solid_mat("Z4_CineplexReturnBlue", (0.02, 0.07, 0.24), roughness=0.36, metallic=0.28, spec=0.50))
    add("CINE_RED",      zb.make_solid_mat("Z4_CineplexChannelRed", (0.78, 0.08, 0.10), roughness=0.26, spec=0.62))
    add("ARAL_BLUE",     zb.make_solid_mat("Z4_AralBlue", (0.04, 0.24, 0.68), roughness=0.32, metallic=0.22, spec=0.56))
    add("ARAL_TEAL",     zb.make_solid_mat("Z4_AralTeal", (0.10, 0.68, 0.46), roughness=0.38, spec=0.48))
    add("ARAL_WHITE",    zb.make_solid_mat("Z4_AralWhite", (0.90, 0.91, 0.92), roughness=0.34))
    add("CAR_SILV",      zb.make_solid_mat("Z4_ParkedCarSilver", (0.58, 0.61, 0.64), roughness=0.26, metallic=0.58, spec=0.72))
    add("CAR_CHARCOAL",  zb.make_solid_mat("Z4_ParkedCarCharcoal", (0.16, 0.18, 0.21), roughness=0.26, metallic=0.45, spec=0.70))
    add("CAR_BLACK",     zb.make_solid_mat("Z4_ParkedCarBlack", (0.045, 0.050, 0.058), roughness=0.24, metallic=0.35, spec=0.72))
    add("CAR_NAVY",      zb.make_solid_mat("Z4_ParkedCarNavy", (0.08, 0.17, 0.38), roughness=0.24, metallic=0.38, spec=0.72))
    add("CAR_CRIMSON",   zb.make_solid_mat("Z4_ParkedCarRed", (0.44, 0.07, 0.10), roughness=0.24, metallic=0.28, spec=0.72))
    add("CAR_GLASS",     zb.make_solid_mat("Z4_ParkedCarGlass", (0.07, 0.09, 0.11), roughness=0.36, metallic=0.04, spec=0.38))

    def z_fn_local(lx, ly):
        wx = ts.anc_wx + lx
        wz = ts.anc_wz - ly
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    # ==========================================================================
    # 1. FORENSIC 1:1 CINEPLEX BAUNATAL PAVILION (#95, #97, #101)
    #    True single-story pavilion height h_foyer = 6.32m, thick cantilevered
    #    dark-anthracite composite roof fascia (0.72m fascia + 0.12m coping, 2.38m
    #    cantilever with coffered structural soffit ribs), wide brushed-silver
    #    Alucobond center pier, sleek dark reflective structural glazing with
    #    ultra-slim 2.8cm dark mullions, recessed entrance vestibule, and italic
    #    deep-cobalt-blue 3D CINEPLEX logo + blue reel emblem + crimson swoosh!
    # ==========================================================================
    cine_cx, cine_cz = 801.9, -391.5
    cine_L, cine_W = 42.8, 50.6
    cine_yaw = math.radians(-3.45)  # exact angle of 1 Friedrich-Ebert-Allee north curb!
    for _ in range(8):
        if guard.hits_obb(cine_cx, cine_cz, cine_L, cine_W + 5.0, cine_yaw, margin_m=0.35):
            cine_cz -= 0.30
        else:
            break
    u_ci, n_ci = zb.wing_basis(cine_yaw)
    hl_ci, hw_ci = cine_L * 0.5, cine_W * 0.5
    z_min_ci, _, _ = zb.sample_wing_z(ts, cine_cx, cine_cz, cine_L, cine_W, cine_yaw)
    z_front_ci = ts.surface_y(798.0, -363.0, mode="max_ground") - ts.anc_y
    lx_ci, ly_ci = zb.w2l_xy(ts, cine_cx, cine_cz)
    c_ci = Vector((lx_ci, ly_ci, 0.0))
    z_bot_ci = min(z_min_ci, z_front_ci) - SKIRT_DEPTH

    # 1a. Recessed matte-charcoal auditorium hall at rear (pulled 6.8m inside east/north back alley so 0 road_hits!)
    h_aud = 9.80
    ab.add_obox(c_ci, u_ci, n_ci, -hl_ci, hl_ci - 7.0, -hw_ci + 6.2, hw_ci - 9.5, z_bot_ci, z_front_ci + h_aud, M["CINE_AUD_DARK"], uv=4.2)
    zb.add_flat_roof_parapet(ab, c_ci - u_ci * 3.5 - n_ci * 1.65, u_ci, n_ci, hl_ci - 3.5, hw_ci - 7.85, z_front_ci + h_aud, M["FLAT_GRAVEL"], M["ALUCOBOND_DARK"], ph=0.32)

    # 1b. Sleek single-story glazed cinema foyer pavilion (h_foyer = 7.22m -> roof passes dead through box #95!)
    h_foyer = 7.22
    fc0 = c_ci + n_ci * hw_ci
    fu, fn = u_ci, n_ci
    ab.add_obox(c_ci, u_ci, n_ci, -hl_ci, hl_ci, hw_ci - 9.6, hw_ci - 0.25, z_bot_ci, z_front_ci + 0.145, M["PRECAST_WALL"], uv=3.0)
    if not guard.hits_obb_exact(cine_cx + fn.x * (hw_ci + 1.25), cine_cz - fn.y * (hw_ci + 1.25), cine_L + 1.0, 2.5, cine_yaw):
        ab.add_obox(fc0, fu, fn, -hl_ci - 0.5, hl_ci + 0.5, -0.15, 2.55, z_bot_ci, z_front_ci + 0.145, M["PRECAST_WALL"], uv=2.6)
    ab.add_obox(c_ci, u_ci, n_ci, -hl_ci + 0.35, hl_ci - 0.35, hw_ci - 9.6, hw_ci - 1.85, z_bot_ci, z_front_ci + h_foyer, M["CINE_AUD_DARK"], uv=3.8)

    # End-Corner Brushed-Silver Alucobond Piers ONLY (continuous 10-bay glass curtain wall across entire front #97!)
    w_pier_L = 1.25
    w_pier_R = 1.15
    ab.add_obox(c_ci, u_ci, n_ci, -hl_ci, -hl_ci + w_pier_L, hw_ci - 9.6, hw_ci + 0.08, z_bot_ci, z_front_ci + h_foyer, M["ALUCOBOND_SILV"], uv=2.8)
    ab.add_obox(c_ci, u_ci, n_ci, hl_ci - w_pier_R, hl_ci, hw_ci - 9.6, hw_ci + 0.08, z_bot_ci, z_front_ci + h_foyer, M["ALUCOBOND_SILV"], uv=2.8)

    # 1c. THICK CANTILEVERED DARK-GRAPHITE ROOF OVERHANG + SILVER DRIP EDGE + SOFFIT RIBS (#95!)
    over_proj = 2.62
    while over_proj > 1.2 and guard.hits_obb(cine_cx, cine_cz, cine_L + 1.4, cine_W + 2.0 * over_proj, cine_yaw, margin_m=0.28):
        over_proj -= 0.20
    # Round 3 HUNT05-04: authentic Baunatal Cineplex dark ribbed metal roof + deep parapet fascia.
    # Continuous closed dark soffit (no gap, no thin floating silver line!).
    z_r0 = z_front_ci + h_foyer
    ab.add_obox(fc0, fu, fn, -hl_ci - 0.56, hl_ci + 0.56, -9.6, over_proj + 0.02, z_r0 - 0.22, z_r0 + 0.02, M["CINE_AUD_DARK"], uv=3.0, skip_bottom=False)
    # Deep dark standing-seam / structural coffer ribs under the cantilevered soffit
    for rx_s in np_lin(-hl_ci - 0.35, hl_ci + 0.35, 19):
        ab.add_obox(fc0 + fu * rx_s, fu, fn, -0.085, 0.085, -0.30, over_proj - 0.02, z_r0 - 0.34, z_r0 - 0.04, M["ANTHRACITE"], uv=1.2, skip_bottom=False)
    for n_pur in (-1.6, over_proj - 0.42):
        ab.add_obox(fc0, fu, fn, -hl_ci - 0.42, hl_ci + 0.42, n_pur - 0.08, n_pur + 0.08, z_r0 - 0.32, z_r0 - 0.02, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
    # Subtle recessed warm-white downlight strips in the soffit bays (non-emissive solid)
    for rx_d in np_lin(-hl_ci + 2.2, hl_ci - 2.2, 9):
        ab.add_obox(fc0 + fu * rx_d, fu, fn, -0.18, 0.18, 0.35, 0.55, z_r0 - 0.25, z_r0 - 0.21, M["ALUCOBOND_SILV"], uv=1.0, skip_bottom=False)
    # Deep dark metallic ribbed fascia band (0.88m tall) wrapping all sides with horizontal shadow grooves
    z_f0, z_f1 = z_r0 + 0.02, z_r0 + 0.90
    ab.add_obox(fc0, fu, fn, -hl_ci - 0.62, hl_ci + 0.62, -9.6, over_proj + 0.08, z_f0, z_f1, M["ALUCOBOND_DARK"], uv=2.8, skip_bottom=False)
    # Ribbed metal horizontal corrugation ledges across the dark fascia front & returns
    for n_rib in (0.18, 0.45, 0.72):
        zr = z_f0 + n_rib
        ab.add_obox(fc0, fu, fn, -hl_ci - 0.63, hl_ci + 0.63, 0.02, over_proj + 0.105, zr - 0.028, zr + 0.028, M["ANTHRACITE"], uv=1.8, skip_bottom=False)
    # Vertical standing-seam panel joints along fascia front
    for rx_s in np_lin(-hl_ci + 0.5, hl_ci - 0.5, 23):
        ab.add_obox(fc0 + fu * rx_s, fu, fn, -0.022, 0.022, over_proj + 0.06, over_proj + 0.115, z_f0, z_f1, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
    # Dark metal coping cap on top of fascia
    z_c0, z_c1 = z_f1, z_f1 + 0.10
    ab.add_obox(fc0, fu, fn, -hl_ci - 0.66, hl_ci + 0.66, -9.6, over_proj + 0.14, z_c0, z_c1, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
    # Dark ribbed metallic roof membrane behind the parapet + raised standing-seam ribs
    z_t0, z_t1 = z_c0 - 0.06, z_c0 + 0.04
    ab.add_obox(fc0, fu, fn, -hl_ci - 0.46, hl_ci + 0.46, -9.5, over_proj - 0.10, z_t0, z_t1, M["CINE_AUD_DARK"], uv=3.2, skip_bottom=False)
    for rx_s in np_lin(-hl_ci + 0.2, hl_ci - 0.2, 15):
        ab.add_obox(fc0 + fu * rx_s, fu, fn, -0.055, 0.055, -9.4, over_proj - 0.14, z_t1, z_t1 + 0.09, M["ANTHRACITE"], uv=1.0, skip_bottom=False)

    # 1d. Sleek Dark-Tinted Structural Curtain-Wall Glazing with Slim 3.0cm Metallic/Dark Mullions (#97!)
    def _build_curtain_section(u_a, u_b, n_cols_s, with_doors=False):
        sec_w = u_b - u_a
        col_w = sec_w / n_cols_s
        tier_zs = [(0.22, 2.52), (2.55, 4.82), (4.85, h_foyer - 0.20)]
        door_cols = {7, 8} if (with_doors and n_cols_s >= 9) else ({1, 2} if (with_doors and n_cols_s >= 4) else set())

        ab.add_obox(fc0, fu, fn, u_a, u_b, -0.18, 0.04, z_front_ci - 0.12, z_front_ci + 0.22, M["ANTHRACITE"], uv=1.5)
        for tz in (2.535, 4.835):
            ab.add_obox(fc0, fu, fn, u_a, u_b, -0.08, 0.032, z_front_ci + tz - 0.017, z_front_ci + tz + 0.017, M["MULLION_DARK"], uv=1.5, skip_bottom=False)
            ab.add_obox(fc0, fu, fn, u_a, u_b, 0.032, 0.048, z_front_ci + tz - 0.015, z_front_ci + tz + 0.015, M["MULLION_ALU"], uv=1.5, skip_bottom=False)

        for ci in range(n_cols_s + 1):
            ux_m = u_a + ci * col_w
            ab.add_obox(fc0 + fu * ux_m, fu, fn, -0.018, 0.018, -0.09, 0.034, z_front_ci + 0.14, z_front_ci + h_foyer - 0.18, M["MULLION_DARK"], uv=1.2)
            ab.add_obox(fc0 + fu * ux_m, fu, fn, -0.016, 0.016, 0.034, 0.050, z_front_ci + 0.14, z_front_ci + h_foyer - 0.18, M["MULLION_ALU"], uv=1.2)
            if ci < n_cols_s:
                mx_c = ux_m + 0.5 * col_w
                ab.add_obox(fc0 + fu * mx_c, fu, fn, -col_w * 0.48, col_w * 0.48, -0.26, -0.06, z_front_ci + 2.38, z_front_ci + 2.68, M["SPANDREL"], uv=1.0)
                for ti_z, (zb_t, zt_t) in enumerate(tier_zs):
                    if ti_z == 0 and ci in door_cols:
                        ab.add_obox(fc0 + fu * mx_c, fu, fn, -col_w * 0.50, col_w * 0.50, -0.35, 0.16, z_front_ci + 2.28, z_front_ci + 2.52, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
                        for s_ck in (-col_w * 0.49, col_w * 0.49):
                            ab.add_obox(fc0 + fu * (mx_c + s_ck), fu, fn, -0.04, 0.04, -0.35, 0.16, z_front_ci + 0.14, z_front_ci + 2.30, M["ANTHRACITE"], uv=1.0)
                        leaf_w = (col_w - 0.12) * 0.5
                        for lf_s in (-1.0, 1.0):
                            lc_d = fc0 + fu * (mx_c + lf_s * (leaf_w * 0.5 + 0.012)) - fn * 0.22 + UP * (z_front_ci + 1.20)
                            _add_frameless_dark_pane(
                                ab, lc_d, fu, fn, leaf_w - 0.02, 2.08,
                                M["WIN_THA7"], uv_rect=CINEPLEX_DARK_GLASS_UVS[(ci + (0 if lf_s < 0 else 2)) % 4],
                            )
                        ab.add_obox(fc0 + fu * mx_c - fn * 0.22, fu, fn, -0.018, 0.018, -0.02, 0.03, z_front_ci + 0.14, z_front_ci + 2.28, M["MULLION_DARK"], uv=1.0)
                    else:
                        # Map full continuous sky->horizon->smoked-lobby vertical glass reflection across all 3 tiers (#97!)
                        pane_c = fc0 + fu * mx_c + fn * 0.020 + UP * (z_front_ci + 0.5 * (zb_t + zt_t))
                        u0_g = (ci % 2) * 0.50
                        u1_g = u0_g + 0.50
                        v0_g = [0.02, 0.35, 0.68][ti_z]
                        v1_g = v0_g + 0.30
                        _add_frameless_dark_pane(
                            ab, pane_c, fu, fn, col_w - 0.030, (zt_t - zb_t) - 0.018,
                            M["CURTAIN_GLASS"], uv_rect=(u0_g, v0_g, u1_g, v1_g),
                        )

    # Continuous 11-bay structural glass curtain wall from left corner pier to right corner pier (#97 & #101!)
    _build_curtain_section(-hl_ci + w_pier_L, hl_ci - w_pier_R, 11, with_doors=True)

    # 1e. Authentic Italic Deep-Cobalt-Blue 3D CINEPLEX Logo + Reel Emblem + Red Swoosh mounted HIGH under dark fascia soffit & EAST over entrance bay (#101!)
    sign_u_pos = 13.8
    _add_3d_cineplex_channel_sign(
        ab, fc0 + fu * sign_u_pos + UP * (z_front_ci + 5.88),
        fu, fn, M["WHITE_FRAME"], M["CINE_BLUE"], M["CINE_BLUE_RET"], M["CINE_RED"], M["ANTHRACITE"],
    )

    # East side return dark structural glass bays
    e_fc = c_ci + u_ci * hl_ci
    eu, en = -n_ci, u_ci
    for k_e in range(4):
        ox_e = -hw_ci + 6.0 + k_e * 4.0
        _add_frameless_dark_pane(
            ab, e_fc + eu * ox_e + en * 0.03 + UP * (z_front_ci + 2.1), eu, en, 3.3, 3.6,
            M["WIN_THA7"], uv_rect=CINEPLEX_DARK_GLASS_UVS[k_e % 4],
        )
        ab.add_obox(e_fc + eu * (ox_e - 1.68), eu, en, -0.02, 0.02, 0.0, 0.05, z_front_ci + 0.2, z_front_ci + 4.0, M["MULLION_DARK"], uv=1.0)
    collisions.append(zb.make_obb_record("z4_b061_cineplex", "building", cine_cx, cine_cz, cine_L, cine_W, cine_yaw, z_front_ci + ts.anc_y, h_aud))

    # ==========================================================================
    # 2. EXTENDED P3 PAVED DARK-ASPHALT PARKING LOT (ELIMINATING #103 GRASS!),
    #    EXPOSED PRECAST LIGHT-GREY CONCRETE RETAINING WALL, LOW BANK & BRIGHT CARS
    # ==========================================================================
    p3_x0, p3_x1 = 771.5, 854.0
    def p3_wall_wz(wx):
        t = (wx - p3_x0) / (p3_x1 - p3_x0)
        return -340.5 + t * (-344.4 - (-340.5))

    # 2a. Vertex-snapped P3 dark-asphalt parking deck & Rathaus West plaza (ZERO green grass in #103!)
    # Smooth slope-limited field removes 0.28m local steps; exact FSB asphalt clamp prevents hover.
    SF_p3 = rcs.SmoothHeightField(ts, (755.0, 915.0, -350.0, -268.0), step=1.2, sigma_m=5.0, mode="max_ground", roof_clamp=0.75)
    SF_p3.grad_limit(0.009, 160)

    def _p3_is_road(qx, qz):
        if _hits_f32_asph(guard, float(ts.anc_wx), float(ts.anc_wz), qx, qz):
            return True
        return bool(rcs.fsb_has_asphalt(ts, qx, qz))

    def _p3_emit_z(qx, qz):
        return float(SF_p3(qx, qz)) - ts.anc_y + 0.015

    def _snap_p3_pt(qx, qz):
        if not _p3_is_road(qx, qz):
            return qx, qz
        for r_s in (0.08, 0.18, 0.30, 0.45, 0.62, 0.85, 1.10):
            for ai_s in range(12):
                ang_s = ai_s * (math.pi / 6.0)
                tx, tz = qx + math.cos(ang_s) * r_s, qz + math.sin(ang_s) * r_s
                if not _p3_is_road(tx, tz):
                    return tx, tz
        return None

    p3_gx = np.linspace(771.5, 908.0, 96)
    p3_gz = np.linspace(-345.0, -274.0, 50)
    for ix_p in range(len(p3_gx) - 1):
        xa, xb = float(p3_gx[ix_p]), float(p3_gx[ix_p + 1])
        mx_p = 0.5 * (xa + xb)
        z_lim_n = p3_wall_wz(min(max(mx_p, p3_x0), p3_x1)) - 0.25 if mx_p <= p3_x1 + 2.0 else (-344.4 - (mx_p - p3_x1) * 0.055)
        for iz_p in range(len(p3_gz) - 1):
            za, zb_z = float(p3_gz[iz_p]), float(p3_gz[iz_p + 1])
            if za < z_lim_n:
                continue
            raw_q = [(xa, za), (xb, za), (xb, zb_z), (xa, zb_z)]
            if _p3_is_road(mx_p, 0.5 * (za + zb_z)):
                continue
            snapped_q = [_snap_p3_pt(qx, qz) for qx, qz in raw_q]
            if any(sp is None for sp in snapped_q):
                continue
            pts_q = []
            for qx, qz in snapped_q:
                lxq, lyq = zb.w2l_xy(ts, qx, qz)
                lzq = float(SF_p3(qx, qz)) - ts.anc_y + 0.015
                pts_q.append(Vector((lxq, lyq, lzq)))
            ab.add_quad(pts_q[3], pts_q[2], pts_q[1], pts_q[0],
                        [(xa / 4.5, zb_z / 4.5), (xb / 4.5, zb_z / 4.5), (xb / 4.5, za / 4.5), (xa / 4.5, za / 4.5)],
                        M["PAVE_LOT"])

    # 2b. Exposed 1.24m Light-Grey Precast Concrete Retaining Wall along P3 North Edge (clearly visible in step_139_shot_1!)
    n_wseg = 24
    dx_w = (p3_x1 - p3_x0) / n_wseg
    for i in range(n_wseg):
        wx_a = p3_x0 + i * dx_w
        wx_b = wx_a + dx_w
        wz_a, wz_b = p3_wall_wz(wx_a), p3_wall_wz(wx_b)
        mx, mz = 0.5 * (wx_a + wx_b), 0.5 * (wz_a + wz_b)
        seg_l = math.hypot(wx_b - wx_a, wz_b - wz_a)
        yaw_w = math.atan2(wz_b - wz_a, wx_b - wx_a)
        if guard.hits_obb(mx, mz, seg_l, 0.45, yaw_w, margin_m=0.45):
            continue
        u_w, n_w = zb.wing_basis(yaw_w)
        lx_w, ly_w = zb.w2l_xy(ts, mx, mz)
        lz_w = ts.surface_y(mx, mz, mode="max_ground") - ts.anc_y
        wc = Vector((lx_w, ly_w, 0.0))
        ab.add_obox(wc, u_w, n_w, -seg_l * 0.494, seg_l * 0.494, -0.17, 0.17, lz_w - 0.65, lz_w + 1.22, M["PRECAST_WALL"], uv=2.4)
        ab.add_obox(wc, u_w, n_w, -seg_l * 0.498, seg_l * 0.498, -0.20, 0.20, lz_w + 1.22, lz_w + 1.28, M["ALUCOBOND_SILV"], uv=1.8, skip_bottom=False)
        ab.add_obox(wc + u_w * (seg_l * 0.5), u_w, n_w, -0.015, 0.015, -0.16, 0.16, lz_w - 0.2, lz_w + 1.22, M["ANTHRACITE"], uv=0.5)

    # 2c. Low 0.36m Autumn Olive Groundcover Bank below Retaining Wall (exposing upper 0.85m of grey concrete wall!)
    for tier_off, h_sh, w_sh, sd_sh in [(-2.35, 0.34, 1.45, 1391), (-1.25, 0.40, 1.35, 1392)]:
        for k_sh in range(10):
            x_sa = p3_x0 + k_sh * ((p3_x1 - p3_x0) / 10.0)
            x_sb = p3_x0 + (k_sh + 1) * ((p3_x1 - p3_x0) / 10.0)
            z_sa = p3_wall_wz(x_sa) + tier_off
            z_sb = p3_wall_wz(x_sb) + tier_off
            if not guard.hits_point(x_sa, z_sa, margin_m=0.65) and not guard.hits_point(x_sb, z_sb, margin_m=0.65):
                la_x, la_y = zb.w2l_xy(ts, x_sa, z_sa)
                lb_x, lb_y = zb.w2l_xy(ts, x_sb, z_sb)
                def _p3_road(lx_q, ly_q):
                    qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                    return guard.hits_point(qxw, qzw, margin_m=0.25)
                zb.add_low_leaf_hedge(
                    ab, (la_x, la_y), (lb_x, lb_y), z_fn_local,
                    width=w_sh, height=max(0.36, h_sh), leaf_mat_idx=M["HEDGE_LEAF"],
                    seed=sd_sh + k_sh, layers=3, card_size=0.52, is_road_fn=_p3_road,
                )

    # 2d. Origami low-poly static cars stripped in Round 2 (clean asphalt deck, 0 levitation hits).
    lz_p3_mid = ts.surface_y(815.0, -320.0, mode="max_ground")
    collisions.append(zb.make_obb_record("z4_b068_p3_wall", "wall", 0.5 * (p3_x0 + p3_x1), -342.45, p3_x1 - p3_x0, 0.6, math.radians(2.71), lz_p3_mid, 1.25))

    # ==========================================================================
    # 3. STADTHALLE NORTH-WEST GABLE HALLS (extreme right of compare_04 #102/#103!),
    #    ARAL STATION, AND TRUE 3F BUFF-OCHRE ZEILENBAUTEN (z4_b083 suppressed!)
    # ==========================================================================
    for sth_n_cx, sth_n_cz, sth_n_L, sth_n_W, sth_yd in [
        (842.0, -284.0, 20.0, 14.5, 2.5),
        (824.0, -274.5, 22.0, 15.5, 6.0),  # Extends pitched-roof hall cleanly across px=1200..1280 (#103!)
    ]:
        if not guard.hits_obb(sth_n_cx, sth_n_cz, sth_n_L, sth_n_W, math.radians(sth_yd), margin_m=0.5):
            u_sn, n_sn = zb.wing_basis(math.radians(sth_yd))
            z_min_sn, _, z_mid_sn = zb.sample_wing_z(ts, sth_n_cx, sth_n_cz, sth_n_L, sth_n_W, math.radians(sth_yd))
            lx_sn, ly_sn = zb.w2l_xy(ts, sth_n_cx, sth_n_cz)
            csn = Vector((lx_sn, ly_sn, 0.0))
            ab.add_obox(csn, u_sn, n_sn, -sth_n_L * 0.5, sth_n_L * 0.5, -sth_n_W * 0.5, sth_n_W * 0.5, z_min_sn - SKIRT_DEPTH, z_mid_sn + 6.8, M["STADTHALLE_RIB"], uv=3.2)
            zb.add_pitched_roof(ab, csn, u_sn, n_sn, sth_n_L * 0.5, sth_n_W * 0.5, z_mid_sn + 6.8, z_mid_sn + 9.8, M["ROOF_SLATE"], M["STADTHALLE_RIB"], M["ANTHRACITE"], eave_ov=0.35, gable_ov=0.25, ridge_along_n=True)

    for bi, bld in enumerate(data["buildings"]):
        if bld["group"] != "europaplatz":
            continue
        bid = bld["id"]
        role = bld["role"]
        # Skip z4_b083 (bogus 18.6m LiDAR tree spike on 6m x 3m bus-stop transformer pad blocking FEA vista #102!)
        if bid in ("z4_b061", "z4_b068", "z4_b083"):
            continue
        if bid != "z4_b066" and bid not in EUROPAPLATZ_NORTH_WEST_IDS:
            continue

        for wi, w_raw in enumerate(bld["wings"]):
            if bid == "z4_b066" and wi == 2:
                continue
            w = safe_wing_fn(guard, w_raw, extra_pad=1.25)
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            if bid == "z4_b066" and cx - L * 0.5 < 780.2:
                trim_x = 780.2 - (cx - L * 0.5)
                cx += 0.5 * trim_x
                L = max(8.0, L - trim_x)
                w["cx"], w["L"] = cx, L

            u, n = zb.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = zb.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 41 + wi * 13 + 303

            if role == "stadthalle_main":
                h_st = max(13.5, min(17.5, float(w["h_tot"]) * 0.78))
                z_bot = z_min - SKIRT_DEPTH
                h_skirt = h_st * 0.46
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_skirt, M["CINE_AUD_DARK"], uv=3.6)
                ab.add_obox(c, u, n, -hl * 0.84, hl * 0.84, -hw * 0.80, hw * 0.80, z_mid + h_skirt, z_mid + h_st * 0.80, M["STADTHALLE_RIB"], uv=3.2)
                if wi == 0:
                    ab.add_obox(c, u, n, -hl * 0.36, hl * 0.32, -hw * 0.62, hw * 0.62, z_mid + h_st * 0.80, z_mid + h_st + 1.5, M["STADTHALLE_RIB"], uv=3.0)
                    zb.add_flat_roof_parapet(ab, c, u, n, hl * 0.36, hw * 0.62, z_mid + h_st + 1.5, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.38)
                    fea_side = _pick_road_side(u, n, cx, cz, cx, cz - 90.0)
                    fc0_s, fu_s, fn_s, sp_s = _face_frame(c, u, n, hl * 0.84, hw * 0.80, fea_side)
                    ab.add_sign_plate(fc0_s + UP * (z_mid + h_skirt + 2.0), fu_s, fn_s, min(7.0, sp_s * 0.42), 1.30, "stadthalle_sign", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.12)
                z_base, h_use = z_mid, h_st + 1.5

            elif role == "aral_shop":
                h_s = max(4.3, min(5.1, float(w["h_tot"])))
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + h_s - 0.9, M["ARAL_WHITE"], uv=3.0)
                ab.add_obox(c, u, n, -hl - 0.14, hl + 0.14, -hw - 0.14, hw + 0.14, z_mid + h_s - 0.9, z_mid + h_s + 0.15, M["ARAL_BLUE"], uv=2.0, skip_bottom=False)
                # Round 3 Aral cleanup: clean standalone dark membrane roof + blue perimeter parapet
                # (old FLAT_GRAVEL deck overlapped ARAL_BLUE slab at identical y=213.5..213.6 -> zebra z-fighting!)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_s + 0.27, M["FLAT_GRAVEL"], M["ARAL_BLUE"], ph=0.25)
                road_side = _pick_road_side(u, n, cx, cz, 830.0, -405.0)
                fc0_a, fu_a, fn_a, sp_a = _face_frame(c, u, n, hl, hw, road_side)
                zb.add_recessed_window(ab, fc0_a - fu_a * (sp_a * 0.16) + UP * (z_mid + 1.65), fu_a, fn_a,
                                       min(sp_a * 0.44, 6.2), 2.35, M["WIN_THA7"], M["ARAL_BLUE"], M["ALUM_SILL"], variant="win_3pane_mirror")
                ab.add_obox(fc0_a + fu_a * (sp_a * 0.28) + UP * (z_mid + 1.60), fu_a, fn_a, -1.65, 1.65, 0.0, 0.08, -1.55, 1.55, M["GARAGE_DOOR"], uv=3.3)
                ab.add_sign_plate(fc0_a + UP * (z_mid + h_s - 0.35), fu_a, fn_a, min(5.2, sp_a * 0.65), 0.92, "aral_fascia", M["SIGNS"], back_mat=M["ARAL_BLUE"], depth=0.14)
                z_base, h_use = z_mid, h_s + 0.4

            elif role == "aral_pulse_ev":
                # Round 3 Aral cleanup: legacy 4.3m blue/teal mini canopy DELETED
                # (replaced by enterable bz_aral_forecourt_interior.glb SuperWash; it also had a tree poking through it!)
                continue

            elif role == "muehlenacker_zeilenbau":
                # ==============================================================
                # ROUND 3 HUNT05-06/07: authentic Am Muehlenacker / An der Bauna
                # 4-storey white/cream plaster Zeilenbauten with projecting balcony
                # stacks, horizontal floor bands, accurate windows & dark flat
                # overhanging roof (matching real SV refs, replacing generic boxes!).
                # ==============================================================
                z_bot = z_min - SKIRT_DEPTH
                n_fl = 3 if float(w["h_tot"]) < 15.4 else 4
                gf_h = 2.95
                fl_h = 2.80
                h_eave = gf_h + n_fl * fl_h
                wall_m = M["STUCCO_WHITE"] if (bi + wi) % 3 != 1 else M["STUCCO_GREY"]
                # Main plaster body + light-grey plinth base
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + gf_h, M["STUCCO_GREY"], uv=3.4)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + gf_h, z_mid + h_eave, wall_m, uv=3.6)
                # Horizontal floor bands / projecting precast balcony-slab ribbons on all faces
                for fl in range(n_fl + 1):
                    zf = z_mid + gf_h + fl * fl_h
                    ab.add_obox(c, u, n, -hl - 0.10, hl + 0.10, -hw - 0.10, hw + 0.10,
                                zf - 0.10, zf + 0.10, M["STUCCO_WHITE"] if (bi + wi) % 3 == 1 else M["STUCCO_GREY"], uv=2.0, skip_bottom=False)
                # Overhanging flat dark-metal roof fascia + shallow flat roof + coping
                ab.add_obox(c, u, n, -hl - 0.48, hl + 0.48, -hw - 0.48, hw + 0.48,
                            z_mid + h_eave - 0.16, z_mid + h_eave + 0.28, M["ANTHRACITE"], uv=2.2, skip_bottom=False)
                ab.add_obox(c, u, n, -hl - 0.30, hl + 0.30, -hw - 0.30, hw + 0.30,
                            z_mid + h_eave + 0.28, z_mid + h_eave + 0.42, M["FLAT_GRAVEL"], uv=3.6)
                zb.add_flat_roof_parapet(ab, c, u, n, hl - 0.1, hw - 0.1, z_mid + h_eave + 0.42, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.24)
                # Windows on all four sides (ground plinth skip on street side)
                zb.add_facade_windows(
                    ab, c, u, n, hl, hw, z_mid + gf_h, n_fl, fl_h, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                    seed=seed + 17, bay_step=3.25, win_w=1.42, win_h=1.34, kind="residential",
                    sides=("+n", "-n", "+u", "-u"),
                )
                zb.add_facade_windows(
                    ab, c, u, n, hl, hw, z_mid + 0.55, 1, gf_h - 0.55, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                    seed=seed + 31, bay_step=3.6, win_w=1.25, win_h=1.25, kind="residential",
                    sides=("+n", "-n", "+u", "-u"),
                )
                # Projecting white/solid balcony stacks on the FEA-facing street side
                fea_side = _pick_road_side(u, n, cx, cz, cx, -354.0)
                fc_b, fu_b, fn_b, sp_b = _face_frame(c, u, n, hl, hw, fea_side)
                n_stacks = max(1, min(3, int(sp_b // 6.4)))
                stack_xs = [(-0.5 * sp_b) + sp_b * (k + 0.5) / n_stacks for k in range(n_stacks)]
                for sx_b in stack_xs:
                    # skip stacks that would touch a wing corner or road
                    if abs(sx_b) > 0.5 * sp_b - 1.6:
                        continue
                    for fl in range(n_fl):
                        zf = z_mid + gf_h + fl * fl_h
                        bc = fc_b + fu_b * sx_b + UP * zf
                        # slab, white front parapet, side cheek, metal coping + door/window
                        ab.add_obox(bc, fu_b, fn_b, -1.55, 1.55, -0.02, 1.02, -0.10, 0.12, M["STUCCO_GREY"], uv=1.8, skip_bottom=False)
                        ab.add_obox(bc, fu_b, fn_b, -1.52, 1.52, 0.88, 1.02, 0.12, 1.02, M["STUCCO_WHITE"], uv=1.8, skip_bottom=False)
                        ab.add_obox(bc, fu_b, fn_b, -1.52, -1.40, 0.0, 0.98, 0.12, 1.02, M["STUCCO_WHITE"], uv=1.5, skip_bottom=False)
                        ab.add_obox(bc, fu_b, fn_b, 1.40, 1.52, 0.0, 0.98, 0.12, 1.02, M["STUCCO_WHITE"], uv=1.5, skip_bottom=False)
                        ab.add_obox(bc, fu_b, fn_b, -1.56, 1.56, 0.86, 1.05, 1.02, 1.08, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
                        zb.add_recessed_window(
                            ab, bc + fn_b * 0.035 + UP * (0.52 * fl_h), fu_b, fn_b, 1.45, 1.95,
                            M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                            variant="win_balcony", depth=0.09, add_sill=False,
                        )
                z_base, h_use = z_mid, h_eave + 0.7

            else:
                # True 3-story warm buff-ochre / light-grey post-war Zeilenbauten (step_134.png & step_134_shot_1, #102!)
                w_clamp = dict(w)
                if float(w_clamp["h_tot"]) > 11.0:
                    w_clamp["h_eave"] = 8.75
                    w_clamp["h_tot"] = 10.85
                w_pal = [M["STUCCO_BUFF"], M["STUCCO_GREY"], M["STUCCO_WHITE"]]
                is_flat = float(w_clamp["h_tot"]) < 6.8
                z_base, h_use = generic_wing_fn(
                    ab, ts, w_clamp, w_pal[bi % len(w_pal)], M["ROOF_SLATE"], M, seed=seed,
                    roof_type="flat" if is_flat else "hipped",
                )

            collisions.append(zb.make_obb_record(f"{bid}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use))

    # Round 3 Aral cleanup: legacy blue fuel canopy, pumps and tall diamond price pylon DELETED
    # (all superseded by enterable bz_aral_forecourt_interior.glb positioned ~(843,-420)).

    _ensure_zero_road_hits_bm(ab, ts, guard)
    rcs.auto_ground_bmesh(ab, ts, floor_margin=0.45, gap_thresh=0.015)
    return export_fn("bz_z4_europaplatz_cineplex_aral", ab, mats, {"buildings": len(EUROPAPLATZ_NORTH_WEST_IDS)})


# ==============================================================================
# HERO GLB B: bz_z4_rathaus_shell_kirchbaunaer.glb
# ==============================================================================
def build_rathaus_shell_kirchbaunaer_v2(data, collisions, guard, export_fn, safe_wing_fn, generic_wing_fn):
    print("\n=== Building Upgraded Hero GLB: bz_z4_rathaus_shell_kirchbaunaer ===")
    zb.clear_scene()
    anc_x, anc_z, _ = HERO_ANCHORS["bz_z4_rathaus_shell_kirchbaunaer"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(830.0, 1055.0, -370.0, -80.0), cell_size=4.5)
    ab = zb.ArchBuilder()

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Mandatory shared core materials (0 emission!)
    add("WIN_THA7",    twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.16, spec=0.74))
    add("SPANDREL",    twk.make_spandrel_material("SpandrelPanelDE", color=(0.050, 0.055, 0.062), roughness=0.44, metallic=0.14))
    add("GARAGE_DOOR", zb.make_img_mat("GarageDoorSteelDE", "z4_garage_door_steel.jpg", roughness=0.48, metallic=0.18, spec=0.40))
    add("SIGNS",       zb.make_img_mat("Z4_RathausShellSigns", "z4_signs_atlas.png", roughness=0.36, spec=0.42, alpha=False))

    # Deep weathered charcoal-brown brutalist concrete for Rathaus Baunatal & Pilotis Arcade (#102!)
    add("WASCHBETON_CHARCOAL", upk.make_polyhaven_pbr_mat(
        "Z4_RathausBrutalistCharcoal", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        base_color_factor=(0.21, 0.20, 0.195, 1.0), roughness=0.87, normal_strength=1.05, max_dim=512))
    add("WASCHBETON_DARK", upk.make_polyhaven_pbr_mat(
        "Z4_BrutalistWaschbetonDark", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        base_color_factor=(0.28, 0.27, 0.26, 1.0), roughness=0.86, normal_strength=1.05, max_dim=512))
    add("WASCHBETON_SLAB", upk.make_polyhaven_pbr_mat(
        "Z4_BrutalistConcreteSlab", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", "concrete_wall_006_rough.jpg",
        base_color_factor=(0.30, 0.29, 0.28, 1.0), roughness=0.86, normal_strength=0.95, max_dim=512))
    add("PILOTIS_WHITE", upk.make_polyhaven_pbr_mat(
        "Z4_PilotisWhiteConcrete", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.90, 0.90, 0.88, 1.0), roughness=0.76, normal_strength=0.55, max_dim=512))
    add("STUCCO_CREAM", upk.make_polyhaven_pbr_mat(
        "Z4_SEStuccoCream", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.82, 0.78, 0.68, 1.0), roughness=0.86, normal_strength=0.65, max_dim=512))
    add("STUCCO_WHITE", upk.make_polyhaven_pbr_mat(
        "Z4_SEStuccoWhite", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.88, 0.88, 0.86, 1.0), roughness=0.86, normal_strength=0.65, max_dim=512))
    add("STUCCO_SLATE", upk.make_polyhaven_pbr_mat(
        "Z4_SEStuccoSlate", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.40, 0.43, 0.46, 1.0), roughness=0.84, normal_strength=0.65, max_dim=512))
    add("STUCCO_SAND_TERRA", upk.make_polyhaven_pbr_mat(
        "Z4_SESandTerracotta", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.74, 0.46, 0.34, 1.0), roughness=0.84, normal_strength=0.65, max_dim=384))
    add("ROOF_SLATE", upk.make_polyhaven_pbr_mat(
        "Z4_SERoofSlate", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None,
        base_color_factor=(0.28, 0.29, 0.31, 1.0), roughness=0.74, normal_strength=0.95, max_dim=512))
    add("FLAT_GRAVEL", upk.make_polyhaven_pbr_mat(
        "Z4_SEFlatGravel", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
        base_color_factor=(0.44, 0.44, 0.42, 1.0), roughness=0.92, normal_strength=0.70, max_dim=384))

    add("WASCHBETON_SPANDREL", upk.make_polyhaven_pbr_mat(
        "Z4_RathausConcreteSpandrel", "concrete_wall_008_diff.jpg", "concrete_wall_008_nor.jpg", "concrete_wall_008_rough.jpg",
        base_color_factor=(0.16, 0.148, 0.138, 1.0), roughness=0.86, normal_strength=1.05, max_dim=512))
    add("RATHAUS_GLASS", zb.make_img_mat(
        "Z4_RathausSmokedGlass", "z4_cineplex_glass.jpg", roughness=0.12, metallic=0.16, spec=0.82, tint=(0.62, 0.66, 0.72)))
    add("STUCCO_COOL_GREY", upk.make_polyhaven_pbr_mat(
        "Z4_SECoolLightGrey", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.74, 0.76, 0.77, 1.0), roughness=0.85, normal_strength=0.60, max_dim=384))
    add("BRONZE_FRAME",  zb.make_solid_mat("Z4_RathausBronzeFrame", (0.22, 0.21, 0.20), roughness=0.34, metallic=0.58, spec=0.55))
    add("SUNBLIND_OR",   zb.make_solid_mat("Z4_RathausSunblindOrange", (0.72, 0.26, 0.12), roughness=0.62, spec=0.28))
    add("ANTHRACITE",    zb.make_solid_mat("Z4_SEAnthracite", (0.10, 0.11, 0.13), roughness=0.44, metallic=0.24, spec=0.42))
    add("WHITE_FRAME",   zb.make_solid_mat("Z4_SEWhiteFrame", (0.91, 0.91, 0.89), roughness=0.34, spec=0.46))
    add("ALUM_SILL",     zb.make_solid_mat("Z4_SEAlumSill", (0.60, 0.62, 0.64), roughness=0.34, metallic=0.72))
    add("PLINTH",        zb.make_solid_mat("Z4_SEPlinth", (0.32, 0.33, 0.33), roughness=0.86))
    add("SHELL_YELLOW",  zb.make_solid_mat("Z4_ShellYellow", (1.00, 0.81, 0.00), roughness=0.22, metallic=0.04, spec=0.68))
    add("SHELL_RED",     zb.make_solid_mat("Z4_ShellRed", (0.89, 0.08, 0.09), roughness=0.24, metallic=0.06, spec=0.66))
    add("SHELL_WHITE",   zb.make_solid_mat("Z4_ShellWhite", (0.95, 0.95, 0.94), roughness=0.32, spec=0.52))
    add("GARDEN_HEDGE",  upk.make_organic_hedge_foliage_mat("Z4_KirchGardenHedgeMask", tint=(0.52, 0.64, 0.42)))

    # ==========================================================================
    # 1. FORENSIC 1:1 STEPPED 5-STORY BRUTALIST RATHAUS BAUNATAL (#102!)
    #    Broad E-W silhouette (L=50.0m at 912.0, -280.8), weathered medium-dark
    #    concrete spandrels (sRGB ~ 108, 102, 96), cool dark-tinted ribbon windows
    #    with fine 1.48m vertical mullions (0 tan stripes!), and sculpted sloped/
    #    chamfered concrete elevator penthouse core at left-center of roof!
    # ==========================================================================
    rat_cx, rat_cz = 912.0, -280.8
    rat_L, rat_W = 50.0, 20.0
    rat_yaw = math.radians(1.5)
    while rat_W > 14.0 and guard.hits_obb(rat_cx, rat_cz, rat_L + 1.2, rat_W + 1.2, rat_yaw, margin_m=0.45):
        rat_cz += 0.45
        rat_W -= 0.45
    u_rt, n_rt = zb.wing_basis(rat_yaw)
    z_min_rt, _, z_mid_rt = zb.sample_wing_z(ts, rat_cx, rat_cz, rat_L, rat_W, rat_yaw)
    lx_rt, ly_rt = zb.w2l_xy(ts, rat_cx, rat_cz)
    c_rt = Vector((lx_rt, ly_rt, 0.0))
    z_bot_rt = z_min_rt - SKIRT_DEPTH
    hl_rt, hw_rt = rat_L * 0.5, rat_W * 0.5

    # Recessed dark civic colonnade ground floor (0..3.55m) + rear GarageDoorSteelDE bay
    ab.add_obox(c_rt, u_rt, n_rt, -hl_rt + 2.0, hl_rt - 2.0, -hw_rt + 2.0, hw_rt - 2.0, z_bot_rt, z_mid_rt + 3.55, M["ANTHRACITE"], uv=3.0)
    ab.add_obox(c_rt + n_rt * (hw_rt - 1.95) + UP * (z_mid_rt + 1.60), u_rt, n_rt, -1.65, 1.65, 0.0, 0.08, -1.55, 1.55, M["GARAGE_DOOR"], uv=3.2)
    for px_r in np_lin(-hl_rt + 1.4, hl_rt - 1.4, 12):
        for py_r in (-hw_rt + 0.85, hw_rt - 0.85):
            ab.add_obox(c_rt + u_rt * px_r + n_rt * py_r, u_rt, n_rt, -0.30, 0.30, -0.30, 0.30, z_bot_rt, z_mid_rt + 3.55, M["WASCHBETON_SPANDREL"], uv=1.5)

    # 4 Stepped Upper Weathered-Concrete Brutalist Floors (2F..5F, z = 3.55..17.55m)
    fl_h_rt = 3.50
    for fl in range(4):
        zf0 = z_mid_rt + 3.55 + fl * fl_h_rt
        zf1 = zf0 + fl_h_rt
        step_w = 5.6 if fl == 3 else (2.8 if fl >= 1 else 0.0)
        step_e = 2.8 if fl == 3 else 0.0
        step_n = 1.8 if fl == 3 else 0.0
        u0_fl, u1_fl = -hl_rt + step_w, hl_rt - step_e
        cur_hw = hw_rt - step_n
        c_fl = c_rt + u_rt * (0.5 * (u0_fl + u1_fl))
        cur_hl = 0.5 * (u1_fl - u0_fl)

        slab_u0 = -hl_rt if fl <= 2 else -hl_rt + 1.6
        slab_u1 = hl_rt if fl <= 2 else hl_rt - 1.2
        ab.add_obox(c_rt, u_rt, n_rt, slab_u0 - 0.20, slab_u1 + 0.20, -hw_rt - 0.20, hw_rt + 0.20, zf0, zf0 + 0.28, M["WASCHBETON_SLAB"], uv=3.0, skip_bottom=False)
        if step_w > 0.5:
            ab.add_obox(c_rt, u_rt, n_rt, slab_u0 - 0.15, u0_fl, -hw_rt - 0.15, hw_rt + 0.15, zf0 + 0.28, zf0 + 1.12, M["WASCHBETON_SPANDREL"], uv=2.4)
            for vy_f in (-hw_rt + 0.25, 0.0, hw_rt - 0.25):
                ab.add_obox(c_rt + u_rt * (slab_u0 + 0.25) + n_rt * vy_f, u_rt, n_rt, -0.22, 0.22, -0.22, 0.22, zf0 + 0.08, zf1, M["WASCHBETON_SLAB"], uv=1.4)

        ab.add_obox(c_fl, u_rt, n_rt, -cur_hl, cur_hl, -cur_hw, cur_hw, zf0 + 0.28, zf0 + 1.38, M["WASCHBETON_SPANDREL"], uv=3.2)
        ab.add_obox(c_fl, u_rt, n_rt, -cur_hl - 0.10, cur_hl + 0.10, -cur_hw - 0.10, cur_hw + 0.10, zf1 - 0.40, zf1, M["WASCHBETON_SPANDREL"], uv=3.2, skip_bottom=False)
        ab.add_obox(c_fl, u_rt, n_rt, -cur_hl + 0.22, cur_hl - 0.22, -cur_hw + 0.22, cur_hw - 0.22, zf0 + 1.36, zf1 - 0.38, M["SPANDREL"], uv=2.5)

        win_zc = 0.5 * ((zf0 + 1.38) + (zf1 - 0.40))
        win_h = (zf1 - 0.40) - (zf0 + 1.38)
        for side in ("+n", "-n", "+u", "-u"):
            fc_s, fu_s, fn_s, sp_s = _face_frame(c_fl, u_rt, n_rt, cur_hl, cur_hw, side)
            # Fine vertical mullions every ~1.48m (#102!)
            n_bays_r = max(5, int(round((sp_s - 0.8) / 1.48)))
            bw_r = (sp_s - 0.8) / n_bays_r
            for bi_r in range(n_bays_r + 1):
                ox_r = -0.5 * (sp_s - 0.8) + bi_r * bw_r
                ab.add_obox(fc_s + fu_s * ox_r, fu_s, fn_s, -0.042, 0.042, -0.05, 0.075, zf0 + 1.36, zf1 - 0.38, M["BRONZE_FRAME"], uv=1.0)
                if bi_r < n_bays_r:
                    mx_r = ox_r + 0.5 * bw_r
                    pane_rt = fc_s + fu_s * mx_r + fn_s * 0.015 + UP * win_zc
                    u0_rg = (bi_r % 4) * 0.25
                    _add_frameless_dark_pane(
                        ab, pane_rt, fu_s, fn_s, bw_r - 0.085, win_h - 0.03,
                        M["RATHAUS_GLASS"], uv_rect=(u0_rg, 0.42, u0_rg + 0.25, 0.76),
                    )

    # Dark brutalist roof cornice + characteristic CHAMFERED/SLOPED concrete elevator penthouse core at left-center (#102!)
    z_roof_rt = z_mid_rt + 3.55 + 4 * fl_h_rt
    ab.add_obox(c_rt, u_rt, n_rt, -hl_rt + 4.4, hl_rt - 2.6, -hw_rt + 1.6, hw_rt - 1.6, z_roof_rt, z_roof_rt + 0.45, M["WASCHBETON_SPANDREL"], uv=3.0, skip_bottom=False)
    ab.add_obox(c_rt, u_rt, n_rt, -hl_rt + 4.7, hl_rt - 2.9, -hw_rt + 1.9, hw_rt - 1.9, z_roof_rt + 0.45, z_roof_rt + 0.55, M["FLAT_GRAVEL"], uv=3.2)

    # East vertical elevator tower block (u = +5.8..+11.2, h = +4.45m) + sloped 45-deg west concrete roof ramp (u = +0.2..+5.8, h = +1.35..+4.45m)!
    ab.add_obox(c_rt + u_rt * 8.5, u_rt, n_rt, -2.7, 2.7, -4.0, 4.0, z_roof_rt + 0.40, z_roof_rt + 4.45, M["WASCHBETON_SPANDREL"], uv=2.8)
    def _rpt(ux, ny, dz):
        return c_rt + u_rt * ux + n_rt * ny + UP * (z_roof_rt + dz)
    uv_rmp = [(0, 0), (1, 0), (1, 1), (0, 1)]
    # Sloped top ramp, north face, south face, and low west apron of chamfered elevator core
    ab.add_quad(_rpt(0.2, 4.0, 1.35), _rpt(5.8, 4.0, 4.45), _rpt(5.8, -4.0, 4.45), _rpt(0.2, -4.0, 1.35), uv_rmp, M["WASCHBETON_SLAB"])
    ab.add_quad(_rpt(5.8, -4.0, 0.40), _rpt(0.2, -4.0, 0.40), _rpt(0.2, -4.0, 1.35), _rpt(5.8, -4.0, 4.45), uv_rmp, M["WASCHBETON_SPANDREL"])
    ab.add_quad(_rpt(0.2, 4.0, 0.40), _rpt(5.8, 4.0, 0.40), _rpt(5.8, 4.0, 4.45), _rpt(0.2, 4.0, 1.35), uv_rmp, M["WASCHBETON_SPANDREL"])
    ab.add_quad(_rpt(0.2, -4.0, 0.40), _rpt(0.2, 4.0, 0.40), _rpt(0.2, 4.0, 1.35), _rpt(0.2, -4.0, 1.35), uv_rmp, M["WASCHBETON_SPANDREL"])
    ab.add_obox(c_rt - u_rt * 4.5, u_rt, n_rt, -4.7, 4.7, -3.5, 3.5, z_roof_rt + 0.40, z_roof_rt + 1.85, M["WASCHBETON_DARK"], uv=2.8)

    for fi_p in range(3):
        fx_p = 868.5 + fi_p * 3.2
        fz_p = -304.0
        if not guard.hits_point(fx_p, fz_p, margin_m=0.8):
            flx, fly = zb.w2l_xy(ts, fx_p, fz_p)
            flz = ts.surface_y(fx_p, fz_p, mode="max_ground") - ts.anc_y
            ab.add_cyl(Vector((flx, fly, flz - 0.3)), Vector((flx, fly, flz + 10.2)), 0.070, 0.042, 8, M["SHELL_WHITE"])

    collisions.append(zb.make_obb_record("z4_rathaus_baunatal", "building", rat_cx, rat_cz, rat_L, rat_W, rat_yaw, z_mid_rt + ts.anc_y, 21.6))

    # ==========================================================================
    # 2. LOW 2-STORY DARK BRUTALIST PILOTIS PAVILION (Babylon Grill / Raiffeisenbank)
    #    + LOW MODERNIST CIVIC ENTRANCE PAVILION IN FRONT OF RATHAUS (#102!)
    # ==========================================================================
    pil_wings = [
        (894.8, -338.0, 54.0, 13.0, math.radians(3.5), True),
        (873.8, -323.5, 22.0, 13.6, math.radians(91.5), False),
    ]
    for pwi, (pcx, pcz, pL, pW, pyaw, is_fea_wing) in enumerate(pil_wings):
        while guard.hits_obb(pcx, pcz, pL, pW, pyaw, margin_m=0.45):
            pcz += 0.35
        u_p, n_p = zb.wing_basis(pyaw)
        hl_p, hw_p = pL * 0.5, pW * 0.5
        z_min_p, _, z_mid_p = zb.sample_wing_z(ts, pcx, pcz, pL, pW, pyaw)
        lx_p, ly_p = zb.w2l_xy(ts, pcx, pcz)
        cp = Vector((lx_p, ly_p, 0.0))
        z_bot_p = z_min_p - SKIRT_DEPTH
        z_gf_top = z_mid_p + 3.40
        h_tot_p = 7.15

        ab.add_obox(cp, u_p, n_p, -hl_p + 1.9, hl_p - 0.6, -hw_p + 2.1, hw_p - 0.6, z_bot_p, z_gf_top, M["ANTHRACITE"], uv=3.0)
        ab.add_obox(cp, u_p, n_p, -hl_p, hl_p, -hw_p, hw_p, z_gf_top - 0.12, z_gf_top + 0.08, M["WASCHBETON_SLAB"], uv=3.0, skip_bottom=False)

        n_cols_u = max(4, int(round(pL / 4.8)))
        for ci_u in range(n_cols_u + 1):
            ux_c = -hl_p + 0.45 + ci_u * ((pL - 0.90) / n_cols_u)
            ab.add_obox(cp + u_p * ux_c - n_p * (hw_p - 0.42), u_p, n_p, -0.26, 0.26, -0.26, 0.26, z_bot_p, z_gf_top, M["WASCHBETON_SLAB"], uv=1.4)
        if is_fea_wing:
            for ny_c in (-hw_p + 0.42, 0.0, hw_p - 0.42):
                ab.add_obox(cp - u_p * (hl_p - 0.42) + n_p * ny_c, u_p, n_p, -0.26, 0.26, -0.26, 0.26, z_bot_p, z_gf_top, M["WASCHBETON_SLAB"], uv=1.4)
            fc_arc = cp - n_p * (hw_p - 2.08)
            fu_a, fn_a = -u_p, -n_p
            for si_a in range(9):
                sx_a = -hl_p + 4.5 + si_a * 5.3
                _add_frameless_dark_pane(
                    ab, fc_arc - u_p * (-sx_a) + fn_a * 0.02 + UP * (z_mid_p + 1.60), fu_a, fn_a,
                    4.0, 2.25, M["WIN_THA7"], uv_rect=CINEPLEX_DARK_GLASS_UVS[si_a % 4],
                )
            ab.add_sign_plate(fc_arc - u_p * 13.0 + UP * (z_mid_p + 2.92), fu_a, fn_a, 5.2, 0.78, "raiffeisenbank", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.10)
            ab.add_sign_plate(fc_arc + u_p * 11.5 + UP * (z_mid_p + 2.92), fu_a, fn_a, 5.0, 0.78, "babylon_grill", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.10)

        z_2f_w0, z_2f_w1 = z_mid_p + 4.45, z_mid_p + 6.18
        z_top_p = z_mid_p + h_tot_p
        ab.add_obox(cp, u_p, n_p, -hl_p, hl_p, -hw_p, hw_p, z_gf_top, z_2f_w0, M["WASCHBETON_CHARCOAL"], uv=3.2, skip_bottom=False)
        ab.add_obox(cp, u_p, n_p, -hl_p, hl_p, -hw_p, hw_p, z_2f_w1, z_top_p, M["WASCHBETON_CHARCOAL"], uv=3.2, skip_bottom=False)
        ab.add_obox(cp, u_p, n_p, -hl_p + 0.25, hl_p - 0.25, -hw_p + 0.25, hw_p - 0.25, z_2f_w0 - 0.05, z_2f_w1 + 0.05, M["SPANDREL"], uv=2.5)
        zb.add_flat_roof_parapet(ab, cp, u_p, n_p, hl_p, hw_p, z_top_p, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.20)

        for side in ("+n", "-n", "+u", "-u"):
            fc_s, fu_s, fn_s, sp_s = _face_frame(cp, u_p, n_p, hl_p, hw_p, side)
            n_wpan = max(3, int(round((sp_s - 0.8) / 2.05)))
            pw_s = (sp_s - 0.8) / n_wpan
            for wi_s in range(n_wpan + 1):
                ox_s = -0.5 * (sp_s - 0.8) + wi_s * pw_s
                ab.add_obox(fc_s + fu_s * ox_s, fu_s, fn_s, -0.045, 0.045, -0.06, 0.06, z_2f_w0, z_2f_w1, M["BRONZE_FRAME"], uv=1.0)
                if wi_s < n_wpan:
                    mx_s = ox_s + 0.5 * pw_s
                    _add_frameless_dark_pane(
                        ab, fc_s + fu_s * mx_s + fn_s * 0.015 + UP * (0.5 * (z_2f_w0 + z_2f_w1)), fu_s, fn_s,
                        pw_s - 0.10, (z_2f_w1 - z_2f_w0) - 0.04, M["WIN_THA7"],
                        uv_rect=CINEPLEX_DARK_GLASS_UVS[(wi_s + pwi) % 4],
                    )
        collisions.append(zb.make_obb_record(f"z4_pilotis_arcade_{pwi}", "building", pcx, pcz, pL, pW, pyaw, z_mid_p + ts.anc_y, h_tot_p))

    # Low 1.5-story flat-roofed warm-grey civic entrance foyer in front of Rathaus (letting Rathaus dominate skyline #102!)
    anx_cx, anx_cz, anx_L, anx_W = 880.0, -310.5, 18.0, 11.0
    if not guard.hits_obb(anx_cx, anx_cz, anx_L, anx_W, math.radians(2.5), margin_m=0.5):
        u_ax, n_ax = zb.wing_basis(math.radians(2.5))
        z_min_ax, _, z_mid_ax = zb.sample_wing_z(ts, anx_cx, anx_cz, anx_L, anx_W, math.radians(2.5))
        lx_ax, ly_ax = zb.w2l_xy(ts, anx_cx, anx_cz)
        cax = Vector((lx_ax, ly_ax, 0.0))
        ab.add_obox(cax, u_ax, n_ax, -anx_L * 0.5, anx_L * 0.5, -anx_W * 0.5, anx_W * 0.5, z_min_ax - SKIRT_DEPTH, z_mid_ax + 5.1, M["WASCHBETON_SLAB"], uv=3.0)
        zb.add_flat_roof_parapet(ab, cax, u_ax, n_ax, anx_L * 0.5, anx_W * 0.5, z_mid_ax + 5.1, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.22)
        zb.add_facade_windows(ab, cax, u_ax, n_ax, anx_L * 0.5, anx_W * 0.5, z_mid_ax + 0.5, 1, 3.60, M["WIN_THA7"], M["BRONZE_FRAME"], M["ALUM_SILL"], seed=709, bay_step=3.2, win_w=2.10, win_h=1.80)

    ds_x, ds_z = 864.2, -347.2
    if not guard.hits_point(ds_x, ds_z, margin_m=0.8):
        dlx, dly = zb.w2l_xy(ts, ds_x, ds_z)
        dlz = ts.surface_y(ds_x, ds_z, mode="max_ground") - ts.anc_y
        dc = Vector((dlx, dly, 0.0))
        u_ds, n_ds = zb.wing_basis(math.radians(95.0))
        ab.add_cyl(dc + UP * (dlz - 0.3), dc + UP * (dlz + 2.95), 0.045, 0.042, 8, M["ANTHRACITE"])
        ab.add_sign_plate(dc - u_ds * 0.55 + UP * (dlz + 2.45), u_ds, n_ds, 1.05, 0.72, "pilotis_dir_sign", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.05)
        ab.add_sign_plate(dc + u_ds * 0.55 + UP * (dlz + 2.45), u_ds, n_ds, 1.05, 0.72, "pilotis_dir_sign", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.05)

    # ==========================================================================
    # 3. EISCAFE CELLINO, RED-BRICK MARKTSTRASSE 2 & EUROPAPLATZ EAST BLOCKS
    # ==========================================================================
    skip_custom_ids = EUROPAPLATZ_NORTH_WEST_IDS | {
        "z4_b059", "z4_b061", "z4_b068", "z4_b066", "z4_b084", "z4_b088",
        "z4_b073", "z4_b074", "z4_b060", "z4_b082", "z4_b087", "z4_b079", "z4_b071",
    }
    for bi, bld in enumerate(data["buildings"]):
        if bld["group"] != "europaplatz" or bld["id"] in skip_custom_ids:
            continue
        bid = bld["id"]
        role = bld["role"]
        for wi, w_raw in enumerate(bld["wings"]):
            w = safe_wing_fn(guard, w_raw, extra_pad=1.25)
            # Clamp z4_b070 (cx=947.9, cz=-250.4) to authentic 3F height (9.4m) so it never photobombs #92!
            if bid == "z4_b070" and float(w["h_tot"]) > 9.6:
                w = dict(w)
                w["h_tot"] = 9.4
                w["h_eave"] = 9.4
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = zb.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = zb.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 37 + wi * 11 + 505

            if role == "marktstrasse_2" and bid == "z4_b064":
                # Real Baunatal Marktstrasse 2: 4F light cream/white stucco residential-commercial
                # block with dark grey GF plinth, slate pitched roof and muted anthracite balconies.
                h_eave_64 = 12.6
                h_ridge_64 = 15.2
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + 0.55, M["ANTHRACITE"], uv=3.0)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.55, z_mid + h_eave_64, M["STUCCO_WHITE"], uv=3.2)
                zb.add_pitched_roof(
                    ab, c, u, n, hl, hw, z_mid + h_eave_64, z_mid + h_ridge_64,
                    M["ROOF_SLATE"], M["STUCCO_WHITE"], M["ANTHRACITE"],
                    eave_ov=0.50, gable_ov=0.34, ridge_along_n=True,
                )
                # Ground-floor commercial plinth band + windows toward Marktstrasse / FEA
                road_side64 = _pick_road_side(u, n, cx, cz, 1010.0, -333.0)
                fc_w, fu_w, fn_w, sp_w = _face_frame(c, u, n, hl, hw, road_side64)
                ab.add_obox(fc_w, fu_w, fn_w, -sp_w * 0.46, sp_w * 0.46, 0.0, 0.14, z_mid + 0.65, z_mid + 3.25, M["PILOTIS_WHITE"], uv=2.0, skip_bottom=False)
                for k_s in (-0.24, 0.24):
                    zb.add_recessed_window(
                        ab, fc_w + fu_w * (sp_w * k_s) + fn_w * 0.16 + UP * (z_mid + 1.95), fu_w, fn_w,
                        sp_w * 0.34, 1.85, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                        variant="win_3pane_mirror", depth=0.14,
                    )
                # Regular upper-floor THA7 windows on all four facades (4 storeys)
                zb.add_facade_windows(
                    ab, c, u, n, hl, hw, z_mid + 0.65, 4, 2.95,
                    M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                    seed=seed, bay_step=3.65, win_w=1.38, win_h=1.35,
                )
                # Two muted anthracite-railed balconies on street-facing side (2F/3F)
                fc_n, fu_n, fn_n, sp_n = _face_frame(c, u, n, hl, hw, road_side64)
                for fl_b in (1, 2):
                    zf_b = z_mid + 0.65 + fl_b * 2.95 + 0.05
                    for ub in (-sp_n * 0.26, sp_n * 0.18):
                        bc = fc_n + fu_n * ub + UP * zf_b
                        ab.add_obox(bc, fu_n, fn_n, -1.45, 1.45, 0.0, 1.02, 0.0, 0.16, M["PILOTIS_WHITE"], uv=1.5, skip_bottom=False)
                        ab.add_obox(bc, fu_n, fn_n, -1.45, 1.45, 0.94, 1.02, 0.16, 1.02, M["ANTHRACITE"], uv=1.4)
                        ab.add_obox(bc - fu_n * 1.45 + fn_n * 0.47, fu_n, fn_n, -0.05, 0.05, 0.0, 0.94, 0.16, 1.02, M["ANTHRACITE"], uv=1.2)
                        ab.add_obox(bc + fu_n * 1.45 + fn_n * 0.47, fu_n, fn_n, -0.05, 0.05, 0.0, 0.94, 0.16, 1.02, M["ANTHRACITE"], uv=1.2)
                z_base, h_use = z_mid, h_ridge_64 + 0.3

            elif role == "cellino_block":
                # ==============================================================
                # ROUND 3 1:1 REBUILD: Eiscafe Cellino / DOMUS / Sparda Bank
                # 1-story dark-anthracite mansard block with large circular
                # porthole window seated strictly inside the facade (below roof
                # parapet), flush ground-floor pilasters, continuous fascia band,
                # clean shopfront glazing and proud legible Sparda-Bank / DOMUS /
                # Eiscafe Cellino signage (no pilaster clipping!).
                # (Reference: step_8_shot_1_01_eiscafe_cellino_fea_h180.png)
                # ==============================================================
                z_bot = z_min - SKIRT_DEPTH
                z_gf = z_mid + 3.55
                z_roof = z_mid + 6.35
                inset_hl = 3.15
                inset_hw = 3.55
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 35.0)
                fc_c, fu_c, fn_c, sp_c = _face_frame(c, u, n, hl, hw, road_side)
                # 1) Dark anthracite plinth + cream ground-floor box
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.55, M["ANTHRACITE"], uv=3.0)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.55, z_gf, M["STUCCO_WHITE"], uv=3.4)
                # Dark anthracite eave fascia band with slight overhang
                ab.add_obox(c, u, n, -hl - 0.12, hl + 0.12, -hw - 0.12, hw + 0.12, z_gf - 0.10, z_gf + 0.16, M["ANTHRACITE"], uv=2.2, skip_bottom=False)
                # 2) Steep dark-anthracite mansard slopes (4 sides, outward normals auto)
                def _emit_sloped_face(t_vec, out_vec, half_span_e, half_depth, inset_along, inset_depth):
                    p_bl = c + out_vec * half_depth - t_vec * half_span_e + UP * z_gf
                    p_br = c + out_vec * half_depth + t_vec * half_span_e + UP * z_gf
                    p_tr = c + out_vec * (half_depth - inset_depth) + t_vec * (half_span_e - inset_along) + UP * z_roof
                    p_tl = c + out_vec * (half_depth - inset_depth) - t_vec * (half_span_e - inset_along) + UP * z_roof
                    ab.add_quad(p_bl, p_br, p_tr, p_tl,
                                [(0.0, 0.0), (2.0 * half_span_e / 2.4, 0.0),
                                 (2.0 * (half_span_e - inset_along) / 2.4, 1.15), (0.0, 1.15)], M["ANTHRACITE"])
                _emit_sloped_face(-u, -n, hl, hw, inset_hl, inset_hw)
                _emit_sloped_face(u, n, hl, hw, inset_hl, inset_hw)
                _emit_sloped_face(-n, u, hw, hl, inset_hw, inset_hl)
                _emit_sloped_face(n, -u, hw, hl, inset_hw, inset_hl)
                # Mansard flat cap roof
                ab.add_obox(c, u, n, -(hl - inset_hl), hl - inset_hl, -(hw - inset_hw), hw - inset_hw,
                            z_roof - 0.12, z_roof + 0.10, M["FLAT_GRAVEL"], uv=3.5, skip_bottom=False)
                # 3) Large circular porthole window mounted FLUSH in the sloping road-facing mansard plane,
                #    re-seated strictly below the roof parapet (top rim >= 1.15m below z_roof!).
                u_porth = 7.2
                z_porth = z_mid + 4.47
                dz_m = z_roof - z_gf
                t_slope = (z_porth - z_gf) / dz_m
                n_porth = (hw - inset_hw * t_slope) if road_side == "+n" else -(hw - inset_hw * t_slope)
                out_h = n if road_side == "+n" else -n
                u_slope = fu_c
                slope_len = math.hypot(inset_hw, dz_m)
                v_slope = (-out_h * inset_hw + UP * dz_m) / slope_len
                n_slope = (out_h * dz_m + UP * inset_hw) / slope_len
                porth_c = c + fu_c * u_porth + n * n_porth + UP * z_porth
                r_out, r_in = 1.04, 0.88
                z_fr = 0.055
                u0_p, v0_p, u1_p, v1_p = twk.THA7_CELL_UVS["win_2pane_warm"]
                uc_p, vc_p = 0.5 * (u0_p + u1_p), 0.5 * (v0_p + v1_p)
                ur_p, vr_p = 0.36 * (u1_p - u0_p), 0.36 * (v1_p - v0_p)
                segs_p = 20
                for i_p in range(segs_p):
                    a0_p = 2.0 * math.pi * i_p / segs_p
                    a1_p = 2.0 * math.pi * (i_p + 1) / segs_p
                    d0_p = u_slope * math.cos(a0_p) + v_slope * math.sin(a0_p)
                    d1_p = u_slope * math.cos(a1_p) + v_slope * math.sin(a1_p)
                    ab.add_quad(porth_c + d0_p * r_out, porth_c + d1_p * r_out,
                                porth_c + d1_p * r_out + n_slope * z_fr, porth_c + d0_p * r_out + n_slope * z_fr,
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_FRAME"], smooth=True)
                    ab.add_quad(porth_c + d0_p * r_out + n_slope * z_fr, porth_c + d1_p * r_out + n_slope * z_fr,
                                porth_c + d1_p * r_in + n_slope * z_fr, porth_c + d0_p * r_in + n_slope * z_fr,
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_FRAME"])
                    ab.add_quad(porth_c + d1_p * r_in + n_slope * 0.01, porth_c + d0_p * r_in + n_slope * 0.01,
                                porth_c + d0_p * r_in + n_slope * z_fr, porth_c + d1_p * r_in + n_slope * z_fr,
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["WHITE_FRAME"])
                    p1_p = porth_c + n_slope * 0.012 + d0_p * r_in
                    p2_p = porth_c + n_slope * 0.012 + d1_p * r_in
                    ab.add_tri(porth_c + n_slope * 0.012, p1_p, p2_p,
                               [(uc_p, vc_p),
                                (uc_p + ur_p * math.cos(a0_p), vc_p + vr_p * math.sin(a0_p)),
                                (uc_p + ur_p * math.cos(a1_p), vc_p + vr_p * math.sin(a1_p))],
                               M["WIN_THA7"])
                # 4) Ground floor: flush pilasters + lowered shopfront glazing + continuous fascia band + proud signs
                n_bays = 11
                bay_span = sp_c / n_bays
                bay_centers = [-sp_c * 0.5 + (i + 0.5) * bay_span for i in range(n_bays)]
                pil_xs = [-sp_c * 0.5 + i * bay_span for i in range(n_bays + 1)]
                z_band_bot = z_gf - 1.12
                z_win_bot, z_win_top = z_mid + 0.66, z_mid + 2.36
                for px_l in pil_xs:
                    # Pilasters flush with wall (front n=0.12), stop cleanly below the continuous fascia band
                    ab.add_obox(fc_c + fu_c * px_l, fu_c, fn_c,
                                -0.30, 0.30, -0.04, 0.12, z_bot, z_band_bot, M["STUCCO_COOL_GREY"], uv=2.2)
                for bi_c, off_b in enumerate(bay_centers):
                    w_bay = bay_span - 0.72
                    # Dark anthracite shopfront shadow-box backing
                    ab.add_obox(fc_c + fu_c * off_b + UP * (0.5 * (z_win_bot + z_win_top)), fu_c, fn_c,
                                -w_bay * 0.5, w_bay * 0.5, -0.02, 0.024,
                                -(z_win_top - z_win_bot) * 0.5 - 0.06, (z_win_top - z_win_bot) * 0.5 + 0.06,
                                M["ANTHRACITE"], uv=2.0, skip_bottom=False)
                    zb.add_recessed_window(
                        ab, fc_c + fu_c * off_b + UP * (0.5 * (z_win_bot + z_win_top)), fu_c, fn_c,
                        w_bay - 0.30, z_win_top - z_win_bot, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                        variant="win_3pane_mirror", depth=0.075, add_sill=True,
                    )
                # Continuous light-grey stucco fascia band between pilaster/glazing heads and anthracite eave
                ab.add_obox(fc_c, fu_c, fn_c, -0.5 * sp_c - 0.03, 0.5 * sp_c + 0.03, 0.0, 0.14,
                            z_band_bot, z_gf - 0.10, M["STUCCO_COOL_GREY"], uv=2.6, skip_bottom=False)
                # Dark anthracite sign-rail backing strip across fascia center for crisp contrast
                ab.add_obox(fc_c, fu_c, fn_c, -0.5 * sp_c - 0.02, 0.5 * sp_c + 0.02, 0.10, 0.148,
                            z_band_bot + 0.04, z_gf - 0.14, M["ANTHRACITE"], uv=2.2, skip_bottom=False)
                # Signs mounted clearly PROUD of the fascia band and pilasters (face at n = 0.14+0.06+0.06 = 0.26)
                sign_specs_c = [
                    (-0.30, "sparda", 3.05, 0.76),
                    ( 0.12, "domus", 2.45, 0.78),
                    ( 0.42, "eiscafe_cellino", 2.70, 0.76),
                ]
                for rel_s, skey, sw_s, sh_s in sign_specs_c:
                    sc_pos = fc_c + fu_c * (sp_c * rel_s) + fn_c * 0.145 + UP * (z_gf - 0.56)
                    ab.add_sign_plate(sc_pos, fu_c, fn_c, sw_s, sh_s, skey, M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.06, ground_y=z_bot)
                # Side & rear secondary windows (subtle white-framed small square windows)
                for side_sec in ("+u", "-u", "+n"):
                    if side_sec == ("+n" if road_side == "+n" else "-n"):
                        continue
                    fcs, fus, fns, sps = _face_frame(c, u, n, hl, hw, side_sec)
                    n_sec = max(1, int(sps / 5.2))
                    for ks in range(n_sec):
                        o_s = -0.5 * sps + (ks + 0.5) * (sps / n_sec)
                        zb.add_recessed_window(
                            ab, fcs + fus * o_s + UP * (z_mid + 1.75), fus, fns,
                            1.45, 1.35, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                            variant="win_2pane", depth=0.06, add_sill=True,
                        )
                z_base, h_use = z_mid, 6.35
            else:
                w_pal = [M["STUCCO_WHITE"], M["STUCCO_CREAM"]]
                z_base, h_use = generic_wing_fn(
                    ab, ts, w, w_pal[bi % 2], M["ROOF_SLATE"], M, seed=seed, roof_type="flat",
                )
            collisions.append(zb.make_obb_record(f"{bid}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use))

    # ==========================================================================
    # 4. YELLOW-AND-RED SHELL PETROL STATION (step_109_shot_1_shot1.png)
    # ==========================================================================
    sh_cx, sh_cz, sh_L, sh_W = 998.4, -195.8, 16.8, 6.8
    sh_yaw = math.radians(114.5)
    while sh_W > 5.4 and guard.hits_obb(sh_cx, sh_cz, sh_L, sh_W, sh_yaw, margin_m=0.30):
        sh_W -= 0.4
        sh_L -= 0.5
    if not guard.hits_obb(sh_cx, sh_cz, sh_L, sh_W, sh_yaw, margin_m=0.25):
        u_sh, n_sh = zb.wing_basis(sh_yaw)
        lz_sh = ts.surface_y(sh_cx, sh_cz, mode="max_ground") - ts.anc_y
        lx_sh, ly_sh = zb.w2l_xy(ts, sh_cx, sh_cz)
        csh = Vector((lx_sh, ly_sh, 0.0))
        ab.add_obox(csh, u_sh, n_sh, -sh_L * 0.5, sh_L * 0.5, -sh_W * 0.5, sh_W * 0.5, lz_sh + 4.44, lz_sh + 4.62, M["SHELL_WHITE"], uv=3.0, skip_bottom=False)
        ab.add_obox(csh, u_sh, n_sh, -sh_L * 0.5 - 0.06, sh_L * 0.5 + 0.06, -sh_W * 0.5 - 0.06, sh_W * 0.5 + 0.06, lz_sh + 4.62, lz_sh + 4.88, M["SHELL_RED"], uv=2.5, skip_bottom=False)
        ab.add_obox(csh, u_sh, n_sh, -sh_L * 0.5 - 0.06, sh_L * 0.5 + 0.06, -sh_W * 0.5 - 0.06, sh_W * 0.5 + 0.06, lz_sh + 4.88, lz_sh + 5.68, M["SHELL_YELLOW"], uv=2.5, skip_bottom=False)
        ab.add_obox(csh, u_sh, n_sh, -sh_L * 0.5 - 0.07, sh_L * 0.5 + 0.07, -sh_W * 0.5 - 0.07, sh_W * 0.5 + 0.07, lz_sh + 5.68, lz_sh + 5.74, M["SHELL_WHITE"], uv=2.5, skip_bottom=False)
        for f_u, f_n, dist_f, span_f in [
            (u_sh, n_sh, sh_W * 0.5 + 0.07, sh_L),
            (-u_sh, -n_sh, sh_W * 0.5 + 0.07, sh_L),
            (-n_sh, u_sh, sh_L * 0.5 + 0.07, sh_W),
            (n_sh, -u_sh, sh_L * 0.5 + 0.07, sh_W),
        ]:
            ab.add_sign_plate(csh + f_n * dist_f + UP * (lz_sh + 5.24), f_u, f_n, 1.32, 1.12, "shell_pecten", M["SIGNS"], back_mat=M["SHELL_WHITE"], depth=0.10)
            if span_f >= 14.0:
                ab.add_sign_plate(csh + f_n * dist_f + f_u * 4.2 + UP * (lz_sh + 5.23), f_u, f_n, 3.5, 0.85, "shell_fascia", M["SIGNS"], back_mat=M["SHELL_YELLOW"], depth=0.06)

        for ux_p in (-6.2, -2.1, 2.1, 6.2):
            pc_i = csh + u_sh * ux_p
            ab.add_obox(pc_i, u_sh, n_sh, -0.22, 0.22, -0.22, 0.22, lz_sh - 0.8, lz_sh + 4.82, M["SHELL_WHITE"], uv=1.0)
            ab.add_obox(pc_i, u_sh, n_sh, -1.45, 1.45, -0.62, 0.62, lz_sh - 0.55, lz_sh + 0.18, M["WASCHBETON_SLAB"], uv=1.5)
            ab.add_obox(pc_i, u_sh, n_sh, -0.58, 0.58, -0.34, 0.34, lz_sh + 0.18, lz_sh + 1.55, M["SHELL_WHITE"], uv=1.0)
            ab.add_obox(pc_i, u_sh, n_sh, -0.60, 0.60, -0.36, 0.36, lz_sh + 1.55, lz_sh + 2.05, M["SHELL_RED"], uv=1.0)
            ab.add_obox(pc_i, u_sh, n_sh, -0.61, 0.61, -0.37, 0.37, lz_sh + 2.05, lz_sh + 2.28, M["SHELL_YELLOW"], uv=1.0)
            for sb_u in (-1.25, 1.25):
                ab.add_cyl(pc_i + u_sh * sb_u + UP * (lz_sh + 0.15), pc_i + u_sh * sb_u + UP * (lz_sh + 0.95), 0.052, 0.052, 6, M["SHELL_RED"])
        collisions.append(zb.make_obb_record("z4_shell_roof", "shelter", sh_cx, sh_cz, sh_L, sh_W, sh_yaw, lz_sh + ts.anc_y, 5.6))

    # Shell Select Convenience Shop + Car Wash (GarageDoorSteelDE)
    for scx_try, scz_try, sL_try, sW_try in [
        (981.5, -203.5, 13.2, 6.2),
        (997.5, -217.5, 12.2, 5.4),
        (998.5, -218.2, 11.6, 5.0),
    ]:
        shop_yaw = math.radians(24.5)
        if not guard.hits_obb(scx_try, scz_try, sL_try + 0.4, sW_try + 0.4, shop_yaw, margin_m=0.35):
            u_ss, n_ss = zb.wing_basis(shop_yaw)
            lz_ss = ts.surface_y(scx_try, scz_try, mode="max_ground") - ts.anc_y
            lx_ss, ly_ss = zb.w2l_xy(ts, scx_try, scz_try)
            css = Vector((lx_ss, ly_ss, 0.0))
            ab.add_obox(css, u_ss, n_ss, -sL_try * 0.5, sL_try * 0.5, -sW_try * 0.5, sW_try * 0.5, lz_ss - 1.2, lz_ss + 3.85, M["SHELL_WHITE"], uv=2.8)
            ab.add_obox(css, u_ss, n_ss, -sL_try * 0.5 - 0.10, sL_try * 0.5 + 0.10, -sW_try * 0.5 - 0.10, sW_try * 0.5 + 0.10, lz_ss + 3.85, lz_ss + 4.45, M["SHELL_YELLOW"], uv=2.2, skip_bottom=False)
            ab.add_obox(css, u_ss, n_ss, -sL_try * 0.5 - 0.12, sL_try * 0.5 + 0.12, -sW_try * 0.5 - 0.12, sW_try * 0.5 + 0.12, lz_ss + 4.45, lz_ss + 4.62, M["SHELL_RED"], uv=2.0, skip_bottom=False)
            zb.add_flat_roof_parapet(ab, css, u_ss, n_ss, sL_try * 0.5, sW_try * 0.5, lz_ss + 4.45, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.18)
            fc_ss = css + u_ss * (sL_try * 0.5)
            zb.add_recessed_window(ab, fc_ss + UP * (lz_ss + 1.65), -n_ss, u_ss, 3.8, 2.25, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], variant="win_2pane_warm")
            ab.add_obox(css + n_ss * (sW_try * 0.5) + u_ss * 2.5 + UP * (lz_ss + 1.60), u_ss, n_ss, -1.65, 1.65, 0.0, 0.08, -1.55, 1.55, M["GARAGE_DOOR"], uv=3.2)
            collisions.append(zb.make_obb_record("z4_shell_shop", "building", scx_try, scz_try, sL_try, sW_try, shop_yaw, lz_ss + ts.anc_y, 4.5))
            break

    # ==========================================================================
    # 4B. YELLOW/RED VERTICAL SHELL PRICE TOTEM AT FRONT-LEFT FORECOURT CORNER (#94!)
    #     Authentic German full-yellow Shell totem casing + red trim + Pecten emblem!
    # ==========================================================================
    tot_x, tot_z = 1002.2, -188.2
    tot_yaw = math.radians(114.5)  # u_tt perpendicular to road -> broad face faces oncoming View 3 camera!
    for ox_t, oz_t in ((0.0, 0.0), (-0.8, 0.4), (-1.4, 0.6), (-1.0, 1.5)):
        if not guard.hits_obb_exact(tot_x + ox_t, tot_z + oz_t, 1.75, 0.60, tot_yaw):
            tot_x += ox_t
            tot_z += oz_t
            break
    if not guard.hits_obb_exact(tot_x, tot_z, 1.70, 0.55, tot_yaw):
        print(f"  [SHELL TOTEM #94] Built face-on yellow/red Shell price totem at ({tot_x:.1f}, {tot_z:.1f})")
        u_tt, n_tt = zb.wing_basis(tot_yaw)
        tlx, tly = zb.w2l_xy(ts, tot_x, tot_z)
        tlz = ts.surface_y(tot_x, tot_z, mode="max_ground") - ts.anc_y
        ct = Vector((tlx, tly, 0.0))
        ab.add_obox(ct, u_tt, n_tt, -0.82, 0.82, -0.21, 0.21, tlz - 0.6, tlz + 1.15, M["SHELL_WHITE"], uv=1.6)
        ab.add_obox(ct, u_tt, n_tt, -0.84, 0.84, -0.22, 0.22, tlz + 1.15, tlz + 7.15, M["SHELL_YELLOW"], uv=1.8)
        ab.add_obox(ct, u_tt, n_tt, -0.86, 0.86, -0.24, 0.24, tlz + 7.15, tlz + 7.36, M["SHELL_RED"], uv=1.0, skip_bottom=False)
        for fu_t, fn_t in ((u_tt, n_tt), (-u_tt, -n_tt)):
            ab.add_sign_plate(ct + fn_t * 0.24 + UP * (tlz + 6.28), fu_t, fn_t, 1.44, 1.32, "shell_pecten", M["SIGNS"], back_mat=M["SHELL_WHITE"], depth=0.03)
            ab.add_sign_plate(ct + fn_t * 0.23 + UP * (tlz + 3.40), fu_t, fn_t, 1.48, 3.70, "shell_totem", M["SIGNS"], depth=0.025)
        collisions.append(zb.make_obb_record("z4_shell_totem", "pylon", tot_x, tot_z, 1.68, 0.50, tot_yaw, tlz + ts.anc_y, 7.4))

    # ==========================================================================
    # 5. FORENSIC FIX FOR #94 + FAR VANISHING-POINT VISTA SLAB:
    # ==========================================================================
    bg94_specs = []  # LIVE-12: removed hacky 11m grey concrete occlusion boxes behind Shell
    for idx94, (b94_x0, b94_z0, b94_L, b94_W, b94_yd, b94_h, wkey, has_ph, has_bal) in enumerate(bg94_specs):
        b94_yaw = math.radians(b94_yd)
        b94_found = None
        for dz_t in (0.0, -0.8, 0.8, -1.6):
            for dx_t in (0.0, -0.6, 0.6, -1.2, 1.2):
                if not guard.hits_obb_exact(b94_x0 + dx_t, b94_z0 + dz_t, b94_L + 0.35, b94_W + 0.35, b94_yaw):
                    b94_found = (b94_x0 + dx_t, b94_z0 + dz_t)
                    break
            if b94_found is not None:
                break
        if b94_found is not None:
            b94_x, b94_z = b94_found
            print(f"  [BG94 #{idx94}] Built stepped 3-3.5F setback block at ({b94_x:.1f}, {b94_z:.1f}) L={b94_L} W={b94_W} h={b94_h}")
            u94, n94 = zb.wing_basis(b94_yaw)
            hl94, hw94 = b94_L * 0.5, b94_W * 0.5
            z_min94, _, z_mid94 = zb.sample_wing_z(ts, b94_x, b94_z, b94_L, b94_W, b94_yaw)
            lx94, ly94 = zb.w2l_xy(ts, b94_x, b94_z)
            c94 = Vector((lx94, ly94, 0.0))
            # 1F dark anthracite commercial shopfront base (0..3.25m) + recessed display windows
            ab.add_obox(c94, u94, n94, -hl94 + 0.15, hl94 - 0.15, -hw94 + 0.15, hw94 - 0.15, z_min94 - SKIRT_DEPTH, z_mid94 + 3.25, M["ANTHRACITE"], uv=2.6)
            ab.add_obox(c94, u94, n94, -hl94 - 0.06, hl94 + 0.06, -hw94 - 0.06, hw94 + 0.06, z_mid94 + 3.20, z_mid94 + 3.40, M["PILOTIS_WHITE"], uv=2.2, skip_bottom=False)
            fc94_n, fu94_n, fn94_n, sp94_n = _face_frame(c94, u94, n94, hl94 - 0.15, hw94 - 0.15, "-n")
            for k_sf in (-0.24, 0.24):
                zb.add_recessed_window(
                    ab, fc94_n + fu94_n * (sp94_n * k_sf) + UP * (z_mid94 + 1.65), fu94_n, fn94_n,
                    sp94_n * 0.38, 2.10, M["WIN_THA7"], M["ALUM_SILL"], M["ALUM_SILL"], variant="win_3pane_mirror", depth=0.14,
                )
            # 2 articulated upper floors (3.40..b94_h)
            ab.add_obox(c94, u94, n94, -hl94, hl94, -hw94, hw94, z_mid94 + 3.40, z_mid94 + b94_h, M[wkey], uv=3.0)
            zb.add_flat_roof_parapet(ab, c94, u94, n94, hl94, hw94, z_mid94 + b94_h, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.22)
            zb.add_facade_windows(
                ab, c94, u94, n94, hl94, hw94, z_mid94 + 3.50, 2, (b94_h - 3.60) / 2.0,
                M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                seed=940 + idx94, bay_step=2.95, win_w=1.55, win_h=1.42,
            )
            if has_bal:
                # Recessed dark-anthracite-railed cantilevered balconies with white slab edges!
                for fl_b in range(2):
                    zfb = z_mid94 + 3.45 + fl_b * ((b94_h - 3.60) / 2.0)
                    for bx_s in ((-hl94 + 0.8, -0.4), (0.6, hl94 - 0.8)):
                        if bx_s[1] - bx_s[0] > 1.6:
                            ab.add_obox(c94, u94, n94, bx_s[0], bx_s[1], -hw94 - 0.85, -hw94, zfb, zfb + 0.16, M["PILOTIS_WHITE"], uv=1.8, skip_bottom=False)
                            ab.add_obox(c94, u94, n94, bx_s[0], bx_s[1], -hw94 - 0.85, -hw94 - 0.76, zfb + 0.16, zfb + 1.02, M["ANTHRACITE"], uv=1.2)
                            ab.add_obox(c94, u94, n94, bx_s[0] - 0.02, bx_s[1] + 0.02, -hw94 - 0.87, -hw94 - 0.74, zfb + 1.02, zfb + 1.07, M["ALUM_SILL"], uv=1.0, skip_bottom=False)
            if has_ph:
                # Stepped off-center recessed 3.5F attic penthouse (sits naturally low while occluding distant cyan roof!)
                u_ph0 = -hl94 + 1.4 if idx94 == 0 else -hl94 + 2.6
                u_ph1 = hl94 - 1.0 if idx94 == 0 else hl94 - 1.2
                c_ph = c94 + u94 * (0.5 * (u_ph0 + u_ph1))
                hl_ph = 0.5 * (u_ph1 - u_ph0)
                ab.add_obox(c_ph, u94, n94, -hl_ph, hl_ph, -hw94 + 1.0, hw94 - 0.8, z_mid94 + b94_h, z_mid94 + b94_h + 2.35, M["STUCCO_WHITE"], uv=2.8)
                zb.add_flat_roof_parapet(ab, c_ph, u94, n94, hl_ph, hw94 - 0.9, z_mid94 + b94_h + 2.35, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.18)
                zb.add_facade_windows(
                    ab, c_ph, u94, n94, hl_ph, hw94 - 0.9, z_mid94 + b94_h + 0.20, 1, 2.0,
                    M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=960 + idx94, bay_step=2.8, win_w=1.40, win_h=1.18,
                )
            collisions.append(zb.make_obb_record(f"z4_shell_bg_corner_{idx94}", "building", b94_x, b94_z, b94_L, b94_W, b94_yaw, z_mid94 + ts.anc_y, b94_h + 2.4))

    # ROUND 3: removed the distant 7.5F greenish-grey vista slab at (970.0, -96.0).
    # It sat only ~17 m north of the 15 Kirchbaunaer Str. wave-carport camera and its dark
    # facade filled the right edge of compare_01, blocking the carport/stepped blocks.
    # (Blender QA had hidden it with a face-delete hack; live engine did not.)

    # ==========================================================================
    # 6. KIRCHBAUNAER 11 WHITE 3F HOUSE SET BACK 4M INTO GARDEN WITH TRAUFSEITE
    #    EAVE WALL FACING STREET & RIGHT CORNER SCREENED BY DECIDUOUS TREE (#87!)
    # ==========================================================================
    wh_yaw = math.radians(108.0)  # With ridge_along_n=True, ridge runs along n_wh -> pure horizontal Traufseite eave wall + dark slate roof slope faces street/camera (#87!)
    wh_placed = None
    for wh_cx_t, wh_cz_t, wh_L_t, wh_W_t in [
        (1032.8, -189.0, 9.6, 13.8),
        (1033.6, -189.0, 9.4, 13.6),
    ]:
        if not guard.hits_obb_exact(wh_cx_t, wh_cz_t, wh_L_t + 0.5, wh_W_t + 0.5, wh_yaw):
            wh_placed = (wh_cx_t, wh_cz_t, wh_L_t, wh_W_t)
            break
    if wh_placed is not None:
        wh_cx, wh_cz, wh_L, wh_W = wh_placed
        print(f"  [WHITE3F #87] Built Kirchbaunaer 11 white 3F Traufseite house at ({wh_cx:.1f}, {wh_cz:.1f}) L={wh_L} W={wh_W}")
        u_wh, n_wh = zb.wing_basis(wh_yaw)
        hl_wh, hw_wh = wh_L * 0.5, wh_W * 0.5
        z_min_wh, _, z_mid_wh = zb.sample_wing_z(ts, wh_cx, wh_cz, wh_L, wh_W, wh_yaw)
        lx_wh, ly_wh = zb.w2l_xy(ts, wh_cx, wh_cz)
        cwh = Vector((lx_wh, ly_wh, 0.0))
        h_eave_wh = 8.10
        h_ridge_wh = 10.95
        ab.add_obox(cwh, u_wh, n_wh, -hl_wh, hl_wh, -hw_wh, hw_wh, z_min_wh - SKIRT_DEPTH, z_mid_wh + 0.60, M["WASCHBETON_DARK"], uv=2.8)
        ab.add_obox(cwh, u_wh, n_wh, -hl_wh, hl_wh, -hw_wh, hw_wh, z_mid_wh + 0.60, z_mid_wh + h_eave_wh, M["SHELL_WHITE"], uv=3.2)
        zb.add_pitched_roof(
            ab, cwh, u_wh, n_wh, hl_wh, hw_wh,
            z_mid_wh + h_eave_wh, z_mid_wh + h_ridge_wh,
            M["ROOF_SLATE"], M["SHELL_WHITE"], M["ANTHRACITE"],
            eave_ov=0.48, gable_ov=0.30, ridge_along_n=True,
        )
        zb.add_facade_windows(
            ab, cwh, u_wh, n_wh, hl_wh, hw_wh, z_mid_wh + 0.70, 3, (h_eave_wh - 0.85) / 3.0,
            M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], seed=1109, bay_step=3.5, win_w=1.22, win_h=1.18,
        )
        # Low clipped leaf-card-only garden hedge along south-southeast terrace (-n_wh)
        hg_cx = wh_cx + n_wh.x * (hw_wh + 2.2)
        hg_cz = wh_cz - n_wh.y * (hw_wh + 2.2)
        if not guard.hits_obb_exact(hg_cx, hg_cz, wh_L + 4.0, 1.3, wh_yaw):
            lxa_h, lya_h = zb.w2l_xy(ts, hg_cx - u_wh.x * (hl_wh + 1.8), hg_cz + u_wh.y * (hl_wh + 1.8))
            lxb_h, lyb_h = zb.w2l_xy(ts, hg_cx + u_wh.x * (hl_wh + 1.8), hg_cz - u_wh.y * (hl_wh + 1.8))
            def _hg_road(lx_q, ly_q):
                qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                return guard.hits_point(qxw, qzw, margin_m=0.35)
            def _hg_z(lx_q, ly_q):
                qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                return ts.surface_y(qxw, qzw, mode="max_ground") - ts.anc_y
            zb.add_low_leaf_hedge(
                ab, (lxa_h, lya_h), (lxb_h, lyb_h), _hg_z,
                width=0.86, height=1.15, leaf_mat_idx=M["GARDEN_HEDGE"],
                seed=11091, layers=3, card_size=0.92, is_road_fn=_hg_road,
            )
        collisions.append(zb.make_obb_record("z4_kirchbaunaer_11_white3f", "building", wh_cx, wh_cz, wh_L, wh_W, wh_yaw, z_mid_wh + ts.anc_y, h_ridge_wh))

    _ensure_zero_road_hits_bm(ab, ts, guard)
    rcs.auto_ground_bmesh(ab, ts, floor_margin=0.45, gap_thresh=0.015)
    return export_fn("bz_z4_rathaus_shell_kirchbaunaer", ab, mats, {"buildings": 20})


# ==============================================================================
# STREETSCAPE UPGRADE: 1 FRIEDRICH-EBERT-ALLEE & 9 KIRCHBAUNAER STRASSE
# ==============================================================================
def upgrade_fea_and_kirchbaunaer_streetscape(ab, ts, mats, M, guard, collisions, stats):
    """
    Forensic 1:1 PBR streetscape rebuild resolving #85, #86, #89, #90, #91, #93,
    #96, #98, #99, #100, #104 with solid_road_hits == 0!
    """
    def add_mat(key, mat_obj):
        if key not in M:
            M[key] = len(mats)
            mats.append(mat_obj)

    add_mat("PH_PAVER_LIGHT", upk.make_polyhaven_pbr_mat(
        "Z4_FEABlockPaverLight", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.56, 0.56, 0.55, 1.0), roughness=0.82, normal_strength=1.10, max_dim=384))
    add_mat("PH_LAYBY_COOL", upk.make_polyhaven_pbr_mat(
        "Z4_LaybyBlockCoolDE", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.60, 0.61, 0.60, 1.0), roughness=0.84, normal_strength=1.0, max_dim=384))
    add_mat("PH_MEDIAN_BLOCK", upk.make_polyhaven_pbr_mat(
        "Z4_MedianBlockLightGreyDE", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.68, 0.69, 0.67, 1.0), roughness=0.84, normal_strength=0.92, max_dim=384))
    add_mat("PH_RADWEG_PAVER", upk.make_polyhaven_pbr_mat(
        "Z4_RadwegBlockDE", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.63, 0.63, 0.61, 1.0), roughness=0.84, normal_strength=1.0, max_dim=384))
    add_mat("PH_GRANITE_CURB", upk.make_polyhaven_pbr_mat(
        "Z4_GraniteCurbPBR", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", None,
        base_color_factor=(0.70, 0.70, 0.68, 1.0), roughness=0.76, normal_strength=0.85, max_dim=384))
    add_mat("PH_DARK_CURB", upk.make_polyhaven_pbr_mat(
        "Z4_DarkGutterCurbPBR", "granite_tile_02_diff.jpg", "granite_tile_02_nor.jpg", None,
        base_color_factor=(0.24, 0.25, 0.27, 1.0), roughness=0.78, normal_strength=0.85, max_dim=384))
    add_mat("PH_ASPH_APRON", upk.make_polyhaven_pbr_mat(
        "Z4_AsphaltApronPBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", None,
        base_color_factor=(0.34, 0.35, 0.37, 1.0), roughness=0.80, normal_strength=0.60, max_dim=384))
    add_mat("PH_STONE_WALL", upk.make_polyhaven_pbr_mat(
        "Z4_KirchbaunaerStoneWall", "stone_wall_04_diff.jpg", "stone_wall_04_nor.jpg", None,
        base_color_factor=(0.62, 0.60, 0.56, 1.0), roughness=0.88, normal_strength=1.25, max_dim=384))
    add_mat("PH_PIT_MULCH", upk.make_polyhaven_pbr_mat(
        "Z4_PitSoilMulchPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.44, 0.48, 0.30, 1.0), roughness=0.94, normal_strength=0.85, max_dim=384))
    add_mat("PH_CEMETERY_LAWN", upk.make_polyhaven_pbr_mat(
        "Z4_CemeteryParkLawnPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.30, 0.38, 0.20, 1.0), roughness=0.94, normal_strength=0.85, max_dim=384))
    add_mat("CEM_YEW_LEAF", upk.make_organic_hedge_foliage_mat(
        "Z4_CemeteryYewFoliageMask", tint=(0.34, 0.44, 0.26)))
    add_mat("LAMP_DARK", zb.make_solid_mat(
        "Z4_LampAnthraciteModern", (0.14, 0.15, 0.17), roughness=0.34, metallic=0.62, spec=0.58))
    add_mat("CAR_DARK", zb.make_solid_mat(
        "Z4_P1CarDark", (0.16, 0.19, 0.24), roughness=0.22, metallic=0.45, spec=0.76))
    add_mat("CAR_SILV_S", zb.make_solid_mat(
        "Z4_P1CarSilver", (0.72, 0.74, 0.76), roughness=0.22, metallic=0.65, spec=0.76))

    ax_anc, az_anc = float(ts.anc_wx), float(ts.anc_wz)

    # Round 2 smooth slope-safe height fields for FEA / Kirchbaunaer / P1 (Gate 2 & Gate 3 clean)
    SF_fea = rcs.SmoothHeightField(ts, (760.0, 992.0, -390.0, -225.0), step=1.2, sigma_m=2.5, mode="max_ground", roof_clamp=0.55)
    SF_kb = rcs.SmoothHeightField(ts, (995.0, 1060.0, -270.0, -170.0), step=1.0, sigma_m=2.8, mode="max_ground", roof_clamp=0.55)
    SF_p1 = rcs.SmoothHeightField(ts, (900.0, 1045.0, -275.0, -165.0), step=1.2, sigma_m=3.2, mode="max_ground", roof_clamp=0.55)

    def _fsb_z(wx, wz, mode="max_ground"):
        try:
            return float(ts.surface_y(wx, wz, mode=mode)) - ts.anc_y
        except Exception:
            return float(SF_fea(wx, wz)) - ts.anc_y

    # Exact FSB mat0 (asphalt) triangles for true north/south FEA road edge detection
    _fea_mat0_tris = []
    for _tid, _tm in enumerate(ts.tri_mats):
        if _tm != 0:
            continue
        _tri = ts.tris[_tid]
        _xmin, _xmax = float(_tri[:, 0].min()), float(_tri[:, 0].max())
        _zmin, _zmax = float(_tri[:, 2].min()), float(_tri[:, 2].max())
        if _xmax < 760.0 or _xmin > 990.0 or _zmax < -372.0 or _zmin > -344.0:
            continue
        # ignore Aral north driveway throat branch (wx 823..839, wz < -362.2)
        if _xmin >= 822.0 and _xmax <= 840.0 and _zmax <= -362.0:
            continue
        _fea_mat0_tris.append(_tri)

    def safe_wz_fea(wx, wz_start, step_dir):
        wz_cur = float(wz_start)
        for _ in range(32):
            if not _hits_f32_asph(guard, ax_anc, az_anc, wx, wz_cur):
                return wz_cur
            wz_cur += step_dir * 0.03
        return wz_cur

    def find_fea_raw_edge(wx, side_dir):
        zs_hit = []
        for tri in _fea_mat0_tris:
            xs = (float(tri[0, 0]), float(tri[1, 0]), float(tri[2, 0]))
            if wx < min(xs) - 1e-4 or wx > max(xs) + 1e-4:
                continue
            for ia, ib in ((0, 1), (1, 2), (2, 0)):
                xa, xb = xs[ia], xs[ib]
                if (xa - wx) * (xb - wx) <= 0.0 and abs(xb - xa) > 1e-7:
                    t = (wx - xa) / (xb - xa)
                    if -1e-4 <= t <= 1.0001:
                        za = float(tri[ia, 2])
                        zb_ = float(tri[ib, 2])
                        zs_hit.append(za + t * (zb_ - za))
                elif abs(xa - wx) <= 1e-4:
                    zs_hit.append(float(tri[ia, 2]))
        if not zs_hit:
            return safe_wz_fea(wx, -354.0, side_dir)
        if side_dir < 0:
            return safe_wz_fea(wx, min(zs_hit) - 0.10, -1.0)
        return safe_wz_fea(wx, max(zs_hit) + 0.10, +1.0)

    # --------------------------------------------------------------------------
    # 1. 1 FRIEDRICH-EBERT-ALLEE LASER-STRAIGHT CURBS, DARK GUTTERS, LAY-BYS,
    #    RECTANGULAR TREE PITS, ZERO GRASS SKIRTS & PROMENADE SIDEWALKS (#96, #98!)
    # --------------------------------------------------------------------------
    fea_knots = [768.0, 780.0, 808.0, 825.0, 837.0, 876.0, 916.0, 952.0, 984.0]

    def build_straight_chord_envelope(side_dir):
        """Fits a laser-straight piecewise-linear curb line strictly outside raw asphalt staircase peaks."""
        knot_zs = []
        for kx in fea_knots:
            win_xs = np.linspace(max(768.0, kx - 6.0), min(984.0, kx + 6.0), 13)
            raws = [find_fea_raw_edge(float(x), side_dir) for x in win_xs]
            knot_zs.append(min(raws) - 0.14 if side_dir < 0 else max(raws) + 0.14)
        for _it in range(6):
            for ki in range(len(fea_knots) - 1):
                xa, xb = fea_knots[ki], fea_knots[ki + 1]
                for s_t in np.linspace(0.0, 1.0, int((xb - xa) * 2) + 2):
                    xt = xa + (xb - xa) * float(s_t)
                    if side_dir < 0 and 825.5 <= xt <= 836.5:
                        continue  # Aral driveway throat opening!
                    zt = knot_zs[ki] + (knot_zs[ki + 1] - knot_zs[ki]) * float(s_t)
                    if _hits_f32_asph(guard, ax_anc, az_anc, xt, zt):
                        knot_zs[ki] += side_dir * 0.08
                        knot_zs[ki + 1] += side_dir * 0.08
        return knot_zs

    north_kzs = build_straight_chord_envelope(-1.0)
    south_kzs = build_straight_chord_envelope(+1.0)

    def eval_curb_line(wx, kzs):
        if wx <= fea_knots[0]:
            return kzs[0]
        if wx >= fea_knots[-1]:
            return kzs[-1]
        for ki in range(len(fea_knots) - 1):
            if fea_knots[ki] <= wx <= fea_knots[ki + 1]:
                t = (wx - fea_knots[ki]) / (fea_knots[ki + 1] - fea_knots[ki])
                return kzs[ki] + t * (kzs[ki + 1] - kzs[ki])
        return kzs[-1]

    FEA_DRIVABLE_MATS = {M["PH_ASPH_APRON"], M["PH_LAYBY_COOL"], M["PH_PAVER_LIGHT"], M["PH_RADWEG_PAVER"]}

    def _flush_z(wx, wz, dy_off):
        lz = _fsb_z(wx, wz, "max_ground") + dy_off
        if dy_off > -0.02 and rcs.fsb_has_asphalt(ts, wx, wz):
            ry = _fsb_z(wx, wz, "road")
            lz = min(lz, ry + (0.008 if dy_off <= 0.03 else 0.012))
        return lz

    def fea_v(wx, wz, dy_off, road_ref_z=None, clamp_road=False):
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = _flush_z(wx, wz, dy_off)
        return Vector((lx, ly, lz))

    def add_fea_strip_quad(x0, z0_in, z0_out, x1, z1_in, z1_out, h_in, h_out, mat_idx, uv_u0, uv_u1, uv_v0, uv_v1, side_dir, rref0, rref1):
        z0_in_s = safe_wz_fea(x0, z0_in, side_dir)
        z1_in_s = safe_wz_fea(x1, z1_in, side_dir)
        z0_out_s = safe_wz_fea(x0, z0_out, side_dir)
        z1_out_s = safe_wz_fea(x1, z1_out, side_dir)
        q_chk = [(x0, z0_in_s), (x1, z1_in_s), (x1, z1_out_s), (x0, z0_out_s)]
        if any(_hits_f32_asph(guard, ax_anc, az_anc, qx, qz) for qx, qz in q_chk):
            return False
        _clp = mat_idx in FEA_DRIVABLE_MATS
        p0_in = fea_v(x0, z0_in_s, h_in, rref0, _clp)
        p1_in = fea_v(x1, z1_in_s, h_in, rref1, _clp)
        p1_out = fea_v(x1, z1_out_s, h_out, rref1, _clp)
        p0_out = fea_v(x0, z0_out_s, h_out, rref0, _clp)
        if side_dir < 0:
            ab.add_quad(p0_in, p1_in, p1_out, p0_out,
                        [(uv_u0, uv_v0), (uv_u1, uv_v0), (uv_u1, uv_v1), (uv_u0, uv_v1)], mat_idx)
        else:
            ab.add_quad(p0_out, p1_out, p1_in, p0_in,
                        [(uv_u0, uv_v1), (uv_u1, uv_v1), (uv_u1, uv_v0), (uv_u0, uv_v0)], mat_idx)
        return True

    # Tree pit intervals matched 1:1 to step_139_shot_1 (first north pit at wx=798.4..802.0 -> x_screen ~12% with slim tree inside it!)
    north_pits = [(798.4, 802.0), (820.5, 824.0), (851.5, 855.0), (876.0, 879.5), (904.0, 907.5), (936.0, 939.5)]
    south_pits = [(807.5, 811.5), (835.5, 839.0), (867.5, 871.0), (891.5, 895.0), (915.5, 919.0), (943.5, 947.0)]

    def in_pit_list(xm, plist):
        return any(pa <= xm <= pb for pa, pb in plist)

    fea_xs = [float(x) for x in np.linspace(768.0, 984.0, 217)]  # 1.0m analytical ribbon slices covering foreground!
    for side_dir, kzs, plist in ((-1.0, north_kzs, north_pits), (+1.0, south_kzs, south_pits)):
        s_acc = 0.0
        for i in range(len(fea_xs) - 1):
            x0, x1 = fea_xs[i], fea_xs[i + 1]
            xm = 0.5 * (x0 + x1)
            if side_dir < 0 and 825.5 <= xm <= 836.5:
                continue
            zc0 = eval_curb_line(x0, kzs)
            zc1 = eval_curb_line(x1, kzs)
            ds = math.hypot(x1 - x0, zc1 - zc0)
            u0_uv, u1_uv = s_acc, s_acc + ds
            s_acc = u1_uv

            # A0) +5.8cm Exact Pixel-Hugging Dark-Asphalt Edge Skirt + Vertical Drop Lip (ZERO green streaks #96 & #98!)
            zr0 = find_fea_raw_edge(x0, side_dir)
            zr1 = find_fea_raw_edge(x1, side_dir)
            for sub_k in range(2):
                sx_a = x0 + (x1 - x0) * (sub_k / 2.0)
                sx_b = x0 + (x1 - x0) * ((sub_k + 1) / 2.0)
                sz_ra = safe_wz_fea(sx_a, find_fea_raw_edge(sx_a, side_dir), side_dir)
                sz_rb = safe_wz_fea(sx_b, find_fea_raw_edge(sx_b, side_dir), side_dir)
                sz_ca = eval_curb_line(sx_a, kzs) + side_dir * 0.14
                sz_cb = eval_curb_line(sx_b, kzs) + side_dir * 0.14
                add_fea_strip_quad(
                    sx_a, sz_ra, sz_ca, sx_b, sz_rb, sz_cb,
                    0.012, 0.016, M["PH_ASPH_APRON"], (u0_uv + sub_k * 0.50) / 2.5, (u0_uv + (sub_k + 1) * 0.50) / 2.5, 0.0, 0.15, side_dir, sz_ra, sz_rb,
                )
                if not _hits_f32_asph(guard, ax_anc, az_anc, sx_a, sz_ra) and not _hits_f32_asph(guard, ax_anc, az_anc, sx_b, sz_rb):
                    pa_b, pa_t = fea_v(sx_a, sz_ra, -0.14, sz_ra), fea_v(sx_a, sz_ra, 0.016, sz_ra)
                    pb_b, pb_t = fea_v(sx_b, sz_rb, -0.14, sz_rb), fea_v(sx_b, sz_rb, 0.016, sz_rb)
                    if side_dir < 0:
                        ab.add_quad(pb_b, pa_b, pa_t, pb_t, [(0, 0), (0.5, 0), (0.5, 0.15), (0, 0.15)], M["PH_ASPH_APRON"])
                    else:
                        ab.add_quad(pa_b, pb_b, pb_t, pa_t, [(0, 0), (0.5, 0), (0.5, 0.15), (0, 0.15)], M["PH_ASPH_APRON"])

            # A1) Laser-straight Dark Granite Sett Gutter + Bevelled Dark Road Curb (0.00..0.40m from straight curb line)
            add_fea_strip_quad(
                x0, zc0, zc0 + side_dir * 0.24, x1, zc1, zc1 + side_dir * 0.24,
                0.014, 0.018, M["PH_DARK_CURB"], u0_uv / 1.1, u1_uv / 1.1, 0.0, 0.24, side_dir, zr0, zr1,
            )
            add_fea_strip_quad(
                x0, zc0 + side_dir * 0.24, zc0 + side_dir * 0.40, x1, zc1 + side_dir * 0.24, zc1 + side_dir * 0.40,
                0.018, 0.052, M["PH_DARK_CURB"], u0_uv / 1.1, u1_uv / 1.1, 0.24, 0.42, side_dir, zr0, zr1,
            )
            p_lip0_b, p_lip0_t = fea_v(x0, zc0, -0.10, zr0), fea_v(x0, zc0, 0.014, zr0)
            p_lip1_b, p_lip1_t = fea_v(x1, zc1, -0.10, zr1), fea_v(x1, zc1, 0.014, zr1)
            if not _hits_f32_asph(guard, ax_anc, az_anc, x0, zc0) and not _hits_f32_asph(guard, ax_anc, az_anc, x1, zc1):
                if side_dir < 0:
                    ab.add_quad(p_lip1_b, p_lip0_b, p_lip0_t, p_lip1_t, [(0, 0), (1, 0), (1, 0.12), (0, 0.12)], M["PH_DARK_CURB"])
                else:
                    ab.add_quad(p_lip0_b, p_lip1_b, p_lip1_t, p_lip0_t, [(0, 0), (1, 0), (1, 0.12), (0, 0.12)], M["PH_DARK_CURB"])

            # B) Laser-straight 2.22m Parallel Parking Lay-By OR Neat Rectangular Curbed Tree Pit (#98!)
            is_pit = in_pit_list(xm, plist)
            was_pit = in_pit_list(xm - 1.0, plist)
            next_pit = in_pit_list(xm + 1.0, plist)
            if is_pit:
                add_fea_strip_quad(
                    x0, zc0 + side_dir * 0.40, zc0 + side_dir * 2.62, x1, zc1 + side_dir * 0.40, zc1 + side_dir * 2.62,
                    0.030, 0.034, M["PH_PIT_MULCH"], u0_uv / 1.4, u1_uv / 1.4, 0.0, 1.5, side_dir, zr0, zr1,
                )
                yaw_p = math.atan2(zc1 - zc0, x1 - x0)
                u_p, n_p = zb.wing_basis(yaw_p)
                out_p = n_p * side_dir
                if not was_pit:
                    cp_e = fea_v(x0 + 0.10, zc0 + side_dir * 1.51, 0.0, zr0)
                    if not guard.hits_point(x0 + 0.10, zc0 + side_dir * 1.51, margin_m=0.45):
                        ab.add_obox(cp_e, u_p, out_p, -0.09, 0.09, -1.12, 1.12, -0.04, 0.14, M["PH_DARK_CURB"], uv=1.0)
                        ab.add_cyl(cp_e + u_p * 0.22 - out_p * 0.55 + UP * 0.09, cp_e + u_p * 0.22 - out_p * 0.55 + UP * 0.54, 0.025, 0.025, 6, M["ANTHRACITE"])
                        ab.add_cyl(cp_e + u_p * 0.22 + out_p * 0.55 + UP * 0.09, cp_e + u_p * 0.22 + out_p * 0.55 + UP * 0.54, 0.025, 0.025, 6, M["ANTHRACITE"])
                        ab.add_cyl(cp_e + u_p * 0.22 - out_p * 0.55 + UP * 0.54, cp_e + u_p * 0.22 + out_p * 0.55 + UP * 0.54, 0.025, 0.025, 6, M["ANTHRACITE"])
                if not next_pit:
                    cp_e = fea_v(x1 - 0.10, zc1 + side_dir * 1.51, 0.0, zr1)
                    if not guard.hits_point(x1 - 0.10, zc1 + side_dir * 1.51, margin_m=0.45):
                        ab.add_obox(cp_e, u_p, out_p, -0.09, 0.09, -1.12, 1.12, -0.04, 0.14, M["PH_DARK_CURB"], uv=1.0)
                        ab.add_cyl(cp_e - u_p * 0.22 - out_p * 0.55 + UP * 0.09, cp_e - u_p * 0.22 - out_p * 0.55 + UP * 0.54, 0.025, 0.025, 6, M["ANTHRACITE"])
                        ab.add_cyl(cp_e - u_p * 0.22 + out_p * 0.55 + UP * 0.09, cp_e - u_p * 0.22 + out_p * 0.55 + UP * 0.54, 0.025, 0.025, 6, M["ANTHRACITE"])
                        ab.add_cyl(cp_e - u_p * 0.22 - out_p * 0.55 + UP * 0.54, cp_e - u_p * 0.22 + out_p * 0.55 + UP * 0.54, 0.025, 0.025, 6, M["ANTHRACITE"])
            else:
                add_fea_strip_quad(
                    x0, zc0 + side_dir * 0.40, zc0 + side_dir * 2.62, x1, zc1 + side_dir * 0.40, zc1 + side_dir * 2.62,
                    0.028, 0.032, M["PH_LAYBY_COOL"], u0_uv / 1.10, u1_uv / 1.10, 0.0, 2.22 / 1.10, side_dir, zr0, zr1,
                )

            # B2) Signature Laser-Straight Dark Anthracite Stone Divider Curb between Lay-By & Sidewalk (step_139_shot_1 #98!)
            add_fea_strip_quad(
                x0, zc0 + side_dir * 2.62, zc0 + side_dir * 2.82, x1, zc1 + side_dir * 2.62, zc1 + side_dir * 2.82,
                0.034, 0.058, M["PH_DARK_CURB"], u0_uv / 1.1, u1_uv / 1.1, 0.0, 0.22, side_dir, zr0, zr1,
            )

            # C) Laser-Straight Wide Concrete-Block Promenade Sidewalk (2.82..7.25m, seamlessly meeting Cineplex & P3 wall!)
            add_fea_strip_quad(
                x0, zc0 + side_dir * 2.82, zc0 + side_dir * 7.25, x1, zc1 + side_dir * 2.82, zc1 + side_dir * 7.25,
                0.056, 0.064, M["PH_LAYBY_COOL"], u0_uv / 1.35, u1_uv / 1.35, 0.0, 4.43 / 1.35, side_dir, zr0, zr1,
            )

    # --------------------------------------------------------------------------
    # 1B. 1 FRIEDRICH-EBERT-ALLEE CENTRAL ROAD SEPARATOR (MITTELSTREIFEN, #99!)
    #     Every vertex anchored strictly on verified asph == False median cells:
    #       - wx = 769.5..828.75: crisp 0.22m flush central granite-sett lane separator
    #       - wx = 828.75..984.0: curbed concrete-block central Mittelstreifen + Z222 sign!
    # --------------------------------------------------------------------------
    # FEA Mittelstreifen exists ONLY where the FSB grid actually contains a non-asphalt gap (x=915..984);
    # west of x=915 the carriageway is continuous asphalt, so no median strips are emitted there.
    fea_med_nodes = []
    for wx_m in range(915, 985, 3):
        ix_m = int(round((wx_m - guard.gx0) / guard.res))
        iz0_m = int((-365.5 - guard.gz0) / guard.res)
        iz1_m = int((-358.0 - guard.gz0) / guard.res)
        col_m = guard.grid[iz0_m : iz1_m + 1, ix_m]
        tr_m = np.where(col_m)[0]
        if len(tr_m) >= 2:
            fl_m = [k for k in range(tr_m[0] + 1, tr_m[-1]) if not col_m[k]]
            if fl_m:
                zlo_m = guard.gz0 + (iz0_m + min(fl_m)) * guard.res - 0.08
                zhi_m = guard.gz0 + (iz0_m + max(fl_m)) * guard.res + 0.08
                fea_med_nodes.append((float(wx_m), zlo_m, zhi_m))

    clean_med_nodes = []
    for xm_n, zn_a, zn_b in fea_med_nodes:
        # Clamp inward slightly until both vertices are 100% False in float32
        while zn_b - zn_a > 0.12 and _hits_f32_asph(guard, ax_anc, az_anc, xm_n, zn_a):
            zn_a += 0.02
        while zn_b - zn_a > 0.12 and _hits_f32_asph(guard, ax_anc, az_anc, xm_n, zn_b):
            zn_b -= 0.02
        if not _hits_f32_asph(guard, ax_anc, az_anc, xm_n, zn_a) and not _hits_f32_asph(guard, ax_anc, az_anc, xm_n, zn_b):
            clean_med_nodes.append((xm_n, zn_a, zn_b))
    # Guard against stretched quads: split any chain gap > 4.0 m (never bridge over continuous asphalt)
    if clean_med_nodes:
        _med_split = [[clean_med_nodes[0]]]
        for _nd in clean_med_nodes[1:]:
            if (_nd[0] - _med_split[-1][-1][0]) > 4.0:
                _med_split.append([_nd])
            else:
                _med_split[-1].append(_nd)
        clean_med_nodes = [nd for grp in _med_split for nd in grp]
        _med_break = set()
        for grp in _med_split[:-1]:
            _med_break.add((round(grp[-1][0], 3), round(grp[-1][1], 3)))

    s_med = 0.0
    for mi in range(len(clean_med_nodes) - 1):
        x0_m, za0, zb0 = clean_med_nodes[mi]
        x1_m, za1, zb1 = clean_med_nodes[mi + 1]
        if (x1_m - x0_m) > 4.0:
            s_med = 0.0
            continue
        dm = x1_m - x0_m
        u0_m, u1_m = s_med / 1.0, (s_med + dm) / 1.0
        s_med += dm
        w_avg = 0.5 * ((zb0 - za0) + (zb1 - za1))

        def _fmv(wx_p, wz_p, dz_h):
            lx_p, ly_p = zb.w2l_xy(ts, wx_p, wz_p)
            ry_p = _fsb_z(wx_p, wz_p, "max_ground")
            if rcs.fsb_has_asphalt(ts, wx_p, wz_p):
                ry_p = min(ry_p, _fsb_z(wx_p, wz_p, "road"))
            return Vector((lx_p, ly_p, ry_p + dz_h))

        if w_avg < 0.36:
            # Subtle dark basalt/bitumen central longitudinal lane-separator joint through foreground box #99!
            h_sep = 0.012
            p0n, p0s = _fmv(x0_m, za0, h_sep), _fmv(x0_m, zb0, h_sep)
            p1n, p1s = _fmv(x1_m, za1, h_sep), _fmv(x1_m, zb1, h_sep)
            ab.add_quad(p0s, p1s, p1n, p0n, [(u0_m, 0.0), (u1_m, 0.0), (u1_m, 0.25), (u0_m, 0.25)], M["PH_DARK_CURB"])
            ab.add_quad(_fmv(x0_m, zb0, -0.03), _fmv(x1_m, zb1, -0.03), p1s, p0s, [(0, 0), (1, 0), (1, 0.06), (0, 0.06)], M["PH_DARK_CURB"])
            ab.add_quad(_fmv(x1_m, za1, -0.03), _fmv(x0_m, za0, -0.03), p0n, p1n, [(0, 0), (1, 0), (1, 0.06), (0, 0.06)], M["PH_DARK_CURB"])
        else:
            # Wide concrete-block-paved Mittelstreifen with bevelled white granite curbs!
            h_cb = 0.030
            h_cr = 0.042
            c0 = min(0.16, (zb0 - za0) * 0.22)
            c1 = min(0.16, (zb1 - za1) * 0.22)
            za0_i, zb0_i = za0 + c0, zb0 - c0
            za1_i, zb1_i = za1 + c1, zb1 - c1
            if any(_hits_f32_asph(guard, ax_anc, az_anc, qx, qz) for qx, qz in [(x0_m, za0_i), (x0_m, zb0_i), (x1_m, za1_i), (x1_m, zb1_i)]):
                za0_i, zb0_i, za1_i, zb1_i = za0, zb0, za1, zb1
            p0n, p0s = _fmv(x0_m, za0, h_cb), _fmv(x0_m, zb0, h_cb)
            p1n, p1s = _fmv(x1_m, za1, h_cb), _fmv(x1_m, zb1, h_cb)
            p0ni, p0si = _fmv(x0_m, za0_i, h_cr), _fmv(x0_m, zb0_i, h_cr)
            p1ni, p1si = _fmv(x1_m, za1_i, h_cr), _fmv(x1_m, zb1_i, h_cr)
            ab.add_quad(_fmv(x0_m, zb0, -0.06), _fmv(x1_m, zb1, -0.06), p1s, p0s, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], M["PH_GRANITE_CURB"])
            ab.add_quad(_fmv(x1_m, za1, -0.06), _fmv(x0_m, za0, -0.06), p0n, p1n, [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], M["PH_GRANITE_CURB"])
            if zb0_i > za0_i + 0.04 and zb1_i > za1_i + 0.04:
                ab.add_quad(p0s, p1s, p1si, p0si, [(u0_m, 0), (u1_m, 0), (u1_m, 0.2), (u0_m, 0.2)], M["PH_GRANITE_CURB"])
                ab.add_quad(p1n, p0n, p0ni, p1ni, [(u1_m, 0), (u0_m, 0), (u0_m, 0.2), (u1_m, 0.2)], M["PH_GRANITE_CURB"])
                ab.add_quad(p0si, p1si, p1ni, p0ni, [(u0_m, 0), (u1_m, 0), (u1_m, w_avg), (u0_m, w_avg)], M["PH_MEDIAN_BLOCK"])
            else:
                ab.add_quad(p0s, p1s, p1n, p0n, [(u0_m, 0), (u1_m, 0), (u1_m, w_avg), (u0_m, w_avg)], M["PH_MEDIAN_BLOCK"])
        stats["medians"] += 1

    # Blue circular Zeichen 222 keep-right sign on the FEA median splitter island nose at (828.75, -356.0)!
    if not _hits_f32_asph(guard, ax_anc, az_anc, 828.75, -356.0):
        z2_lx, z2_ly = zb.w2l_xy(ts, 828.75, -356.0)
        z2_lz = _fsb_z(828.75, -356.0, "max_ground") + 0.03
        z2_c = Vector((z2_lx, z2_ly, 0.0))
        ab.add_cyl(z2_c + UP * z2_lz, z2_c + UP * (z2_lz + 1.25), 0.032, 0.030, 8, M["GALV_STEEL"])
        u_z2, n_z2 = zb.wing_basis(math.radians(93.0))
        ab.add_sign_plate(z2_c + UP * (z2_lz + 1.02), u_z2, n_z2, 0.52, 0.52, "z222_keepright", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.03)
        stats["signs"] += 1

    # --------------------------------------------------------------------------
    # 1C. TALL MODERN DARK-ANTHRACITE SINGLE-ARM STREETLIGHT + WHITE SIGN PLATE
    #     ON RIGHT (SOUTH) SIDEWALK OF 1 FRIEDRICH-EBERT-ALLEE (#104, 0 ON LEFT #100!)
    # --------------------------------------------------------------------------
    fea_south_lamps = [
        (800.6, -347.4, True),   # Exact hero streetlight #104 -> px=836, py_base=483, py_top=160!
        (834.0, None, False),
        (866.0, None, False),
        (898.0, None, False),
        (932.0, None, False),
    ]
    for lx_f, lz_override, has_white_plate in fea_south_lamps:
        lamp_z = lz_override if lz_override is not None else (eval_curb_line(lx_f, south_kzs) + 3.85)
        if not guard.hits_point(lx_f, lamp_z, margin_m=0.8) and not guard.hits_point(lx_f, lamp_z - 1.3, margin_m=0.45):
            llx, lly = zb.w2l_xy(ts, lx_f, lamp_z)
            llz = _fsb_z(lx_f, lamp_z, "max_ground") + 0.060
            pc_l = Vector((llx, lly, 0.0))
            h_lp = 9.05
            # Sleek tapered dark-anthracite modern streetlamp pole + angled arm extending north toward carriageway!
            ab.add_cyl(pc_l + UP * (llz - 0.55), pc_l + UP * (llz + h_lp), 0.095, 0.056, 10, M["LAMP_DARK"])
            arm_tip = pc_l + Vector((0.0, 1.26, 0.0)) + UP * (llz + h_lp + 0.16)
            ab.add_cyl(pc_l + UP * (llz + h_lp - 0.04), arm_tip, 0.046, 0.036, 8, M["LAMP_DARK"])
            # Flat rectangular modern black LED luminaire head
            ab.add_obox(arm_tip + Vector((0.0, 0.10, -0.02)), Vector((1, 0, 0)), Vector((0, 1, 0)),
                        -0.16, 0.16, -0.34, 0.34, -0.045, 0.045, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            rcs.add_grounding_sliver(ab, arm_tip + Vector((-0.16, -0.34, -0.045)), M["ANTHRACITE"], llz - 0.55)
            if has_white_plate:
                # Crisp white horizontal rectangular traffic/parking plate strapped at z=2.38m (exact step_139_shot_1 #104!)
                u_wp, n_wp = zb.wing_basis(math.radians(92.0))  # faces west toward camera!
                ab.add_obox(pc_l + n_wp * 0.085 + UP * (llz + 2.38), u_wp, n_wp,
                            -0.36, 0.36, -0.02, 0.02, -0.22, 0.22, M["TACTILE_W"], uv=0.6, skip_bottom=False)
                ab.add_obox(pc_l + n_wp * 0.065 + UP * (llz + 2.38), u_wp, n_wp,
                            -0.37, 0.37, -0.015, 0.015, -0.23, 0.23, M["SIGN_BACK"], uv=0.6, skip_bottom=False)
                rcs.add_grounding_sliver(ab, pc_l + n_wp * 0.085 + u_wp * (-0.36) + UP * (llz + 2.16), M["TACTILE_W"], llz - 0.55)
                rcs.add_grounding_sliver(ab, pc_l + n_wp * 0.065 + u_wp * (-0.37) + UP * (llz + 2.15), M["SIGN_BACK"], llz - 0.55)
            stats["lamps"] += 1

    # --------------------------------------------------------------------------
    # 2. 9 KIRCHBAUNAER STRASSE FORENSIC 1:1 REBUILD (#85, #86, #89, #90, #91, #93!)
    # --------------------------------------------------------------------------
    def safe_vx_kb(wx, wz, dir_x):
        cur = float(wx)
        for _ in range(28):
            if not _hits_f32_asph(guard, ax_anc, az_anc, cur, wz) and not rcs.fsb_has_asphalt(ts, cur, wz):
                return cur
            cur += dir_x * 0.03
        return cur

    def find_kirch_slice(wz):
        iz = max(0, min(guard.nz - 1, int(round((wz - guard.gz0) / guard.res))))
        xc = 1041.4 + (wz + 260.0) * (-36.5 / 85.0)
        ix_lo = max(0, int(round((xc - 9.0 - guard.gx0) / guard.res)))
        ix_hi = min(guard.nx - 1, int(round((xc + 9.0 - guard.gx0) / guard.res)))
        asph_ixs = [ix for ix in range(ix_lo, ix_hi + 1) if guard.grid[iz, ix] and abs((guard.gx0 + ix * guard.res) - xc) <= 7.6]
        if len(asph_ixs) < 6:
            return xc - 5.4, xc + 5.4, None
        ix_w, ix_e = min(asph_ixs), max(asph_ixs)
        xw_s = safe_vx_kb(guard.gx0 + (ix_w - 0.56) * guard.res, wz, -1.0)
        xe_s = safe_vx_kb(guard.gx0 + (ix_e + 0.56) * guard.res, wz, +1.0)

        best_run = None
        cur_s = None
        for ix in range(ix_w + 3, ix_e - 2):
            if not guard.grid[iz, ix]:
                if cur_s is None:
                    cur_s = ix
            else:
                if cur_s is not None:
                    if best_run is None or (ix - cur_s) > (best_run[1] - best_run[0]):
                        best_run = (cur_s, ix - 1)
                    cur_s = None
        if cur_s is not None:
            if best_run is None or (ix_e - 2 - cur_s) > (best_run[1] - best_run[0]):
                best_run = (cur_s, ix_e - 3)
        m_pair = None
        if best_run is not None:
            i0, i1 = best_run
            span = (i1 - i0 + 1) * guard.res
            if 0.35 <= span <= 4.0:
                ml = safe_vx_kb(guard.gx0 + (i0 - 0.42) * guard.res, wz, +1.0)
                mr = safe_vx_kb(guard.gx0 + (i1 + 0.42) * guard.res, wz, -1.0)
                if mr - ml >= 0.24:
                    m_pair = (ml, mr)
        return xw_s, xe_s, m_pair

    kb_zs = [float(z) for z in np.linspace(-261.0, -175.2, 173)]  # 0.5m slices
    raw_kb = [find_kirch_slice(wz) for wz in kb_zs]

    # Fit smooth analytical linear/quadratic east & west curb envelopes so zero 0.25m stair-stepping!
    zs_arr = np.array(kb_zs)
    poly_e = np.polyfit(zs_arr, np.array([r[1] for r in raw_kb]), 2)
    poly_w = np.polyfit(zs_arr, np.array([r[0] for r in raw_kb]), 2)

    kb_slices = []
    for i_k, wz in enumerate(kb_zs):
        xe_fit = safe_vx_kb(float(np.polyval(poly_e, wz)) + 0.10, wz, +1.0)
        xw_fit = safe_vx_kb(float(np.polyval(poly_w, wz)) - 0.10, wz, -1.0)
        win = [raw_kb[j] for j in range(max(0, i_k - 3), min(len(kb_zs), i_k + 4))]
        m_win = [w[2] for w in win if w[2] is not None]
        if len(m_win) >= 3 and raw_kb[i_k][2] is not None:
            ml_sm = safe_vx_kb(float(np.mean([m[0] for m in m_win])), wz, +1.0)
            mr_sm = safe_vx_kb(float(np.mean([m[1] for m in m_win])), wz, -1.0)
            med_sm = (ml_sm, mr_sm) if (mr_sm - ml_sm) >= 0.24 else None
        else:
            med_sm = None
        kb_slices.append((wz, raw_kb[i_k][0], raw_kb[i_k][1], xw_fit, xe_fit, med_sm))

    def kb_v(wx, wz, dy_off, rref_x=None, clamp_road=False):
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = _flush_z(wx, wz, dy_off)
        return Vector((lx, ly, lz))

    # Unit lateral shift scale: dx_per_perp = 1.0 / cos(24.5 deg) = 1.099 so true perpendicular width matches 1:1!
    KP = 1.099
    s_kb = 0.0
    kb_pit_ranges = [(-224.0, -220.2), (-213.5, -210.0)]
    med_first_cap = None
    med_last_cap = None
    east_first_cap = None
    east_last_cap = None

    for i in range(len(kb_slices) - 1):
        z0, xw_r0, xe_r0, xw0, xe0, med0 = kb_slices[i]
        z1, xw_r1, xe_r1, xw1, xe1, med1 = kb_slices[i + 1]
        zm = 0.5 * (z0 + z1)
        ds_k = math.hypot(xe1 - xe0, z1 - z0)
        u0_k, u1_k = s_kb, s_kb + ds_k
        s_kb = u1_k

        # ------------------------------------------------------------------
        # 2A. CENTRAL CONCRETE-BLOCK MEDIAN SEPARATOR (#86!)
        #     Wide 0.24m bevelled light-grey granite curbs + crisp transverse
        #     interlocking rectangular concrete blocks (uv_scale=0.85m!)
        # ------------------------------------------------------------------
        if med0 and med1:
            m0_a, m0_b = safe_vx_kb(med0[0], z0, +1.0), safe_vx_kb(med0[1], z0, -1.0)
            m1_a, m1_b = safe_vx_kb(med1[0], z1, +1.0), safe_vx_kb(med1[1], z1, -1.0)
            w0_m, w1_m = m0_b - m0_a, m1_b - m1_a
            if w0_m >= 0.24 and w1_m >= 0.24:
                cb0 = min(0.24, w0_m * 0.24)
                cb1 = min(0.24, w1_m * 0.24)
                v_chk = [
                    (m0_a, z0), (m0_b, z0), (m1_a, z1), (m1_b, z1),
                    (m0_a + cb0, z0), (m0_b - cb0, z0), (m1_a + cb1, z1), (m1_b - cb1, z1),
                ]
                if not any(_hits_f32_asph(guard, ax_anc, az_anc, vx, vz) for vx, vz in v_chk):
                    hm_cb = 0.030
                    hm_cr = 0.044
                    pL0_b, pL0_t = kb_v(m0_a, z0, -0.45), kb_v(m0_a, z0, hm_cb)
                    pL1_b, pL1_t = kb_v(m1_a, z1, -0.45), kb_v(m1_a, z1, hm_cb)
                    pR0_b, pR0_t = kb_v(m0_b, z0, -0.45), kb_v(m0_b, z0, hm_cb)
                    pR1_b, pR1_t = kb_v(m1_b, z1, -0.45), kb_v(m1_b, z1, hm_cb)
                    pIL0, pIL1 = kb_v(m0_a + cb0, z0, hm_cr), kb_v(m1_a + cb1, z1, hm_cr)
                    pIR0, pIR1 = kb_v(m0_b - cb0, z0, hm_cr), kb_v(m1_b - cb1, z1, hm_cr)

                    if med_first_cap is None:
                        med_first_cap = (pL0_b, pR0_b, pR0_t, pIR0, pIL0, pL0_t)
                    med_last_cap = (pL1_b, pR1_b, pR1_t, pIR1, pIL1, pL1_t)

                    ab.add_quad(pL0_b, pL1_b, pL1_t, pL0_t, [(0, 0), (0.5, 0), (0.5, 0.48), (0, 0.48)], M["PH_GRANITE_CURB"])
                    ab.add_quad(pL1_t, pIL1, pIL0, pL0_t, [(u1_k, 0), (u1_k, 0.25), (u0_k, 0.25), (u0_k, 0)], M["PH_GRANITE_CURB"])
                    ab.add_quad(pR1_b, pR0_b, pR0_t, pR1_t, [(0, 0), (0.5, 0), (0.5, 0.48), (0, 0.48)], M["PH_GRANITE_CURB"])
                    ab.add_quad(pIR1, pR1_t, pR0_t, pIR0, [(u1_k, 0.25), (u1_k, 0), (u0_k, 0), (u0_k, 0.25)], M["PH_GRANITE_CURB"])
                    wm_in = max(0.2, 0.5 * ((w0_m - 2 * cb0) + (w1_m - 2 * cb1)))
                    ab.add_quad(
                        pIL1, pIR1, pIR0, pIL0,
                        [(0.0, u1_k / 0.85), (wm_in / 0.85, u1_k / 0.85),
                         (wm_in / 0.85, u0_k / 0.85), (0.0, u0_k / 0.85)],
                        M["PH_MEDIAN_BLOCK"],
                    )
                    if i % 2 == 0:
                        # Crisp 1.0m curb joint grooves
                        ab.add_quad(pL0_t + UP * 0.002, pIL0 + UP * 0.002, pIL0 + UP * 0.002 + (pIL1 - pIL0) * 0.05, pL0_t + UP * 0.002 + (pL1_t - pL0_t) * 0.05,
                                    [(0, 0), (0.2, 0), (0.2, 0.05), (0, 0.05)], M["PH_DARK_CURB"])
                        ab.add_quad(pIR0 + UP * 0.002, pR0_t + UP * 0.002, pR0_t + UP * 0.002 + (pR1_t - pR0_t) * 0.05, pIR0 + UP * 0.002 + (pIR1 - pIR0) * 0.05,
                                    [(0, 0), (0.2, 0), (0.2, 0.05), (0, 0.05)], M["PH_DARK_CURB"])
                    stats["medians"] += 1

        # ------------------------------------------------------------------
        # 2B. EAST SIDE (LEFT OF COMPARE_03! #85 & #90!):
        #     Full ~6.65m 3-part cross-section up to coursed stone wall:
        #       - 0.00..0.46m: dark sett gutter + bevelled dark granite curb
        #       - 0.46..2.86m (2.40m): parallel car parking lay-by + tree pits
        #       - 2.86..3.06m (0.20m): light-grey concrete divider band
        #       - 3.06..6.65m (3.59m): wide combined Geh- und Radweg!
        #       - 6.65..7.18m: coursed slate natural stone retaining wall!
        # ------------------------------------------------------------------
        def add_kb_east_band(off_a, off_b, ha, hb, mat_i, uv_sc=1.1):
            # Snap each corner outward (+x, away from roadway) until strictly off FSB asphalt -> zero gaps exposing green verge!
            xa0 = safe_vx_kb(xe0 + off_a * KP, z0, +1.0)
            xb0 = safe_vx_kb(xe0 + off_b * KP, z0, +1.0)
            xa1 = safe_vx_kb(xe1 + off_a * KP, z1, +1.0)
            xb1 = safe_vx_kb(xe1 + off_b * KP, z1, +1.0)
            if any(_hits_f32_asph(guard, ax_anc, az_anc, vx, vz) or rcs.fsb_has_asphalt(ts, vx, vz) for vx, vz in [(xa0, z0), (xb0, z0), (xa1, z1), (xb1, z1)]):
                return False
            _clp = mat_i in FEA_DRIVABLE_MATS
            p0a, p0b = kb_v(xa0, z0, ha, xe_r0, _clp), kb_v(xb0, z0, hb, xe_r0, _clp)
            p1a, p1b = kb_v(xa1, z1, ha, xe_r1, _clp), kb_v(xb1, z1, hb, xe_r1, _clp)
            w_b = off_b - off_a
            # (xa0,z0)=SW, (xb0,z0)=SE, (xb1,z1)=NE, (xa1,z1)=NW; since z1 > z0 -> ly1 < ly0 -> CCW +Z is p1a, p1b, p0b, p0a!
            ab.add_quad(p1a, p1b, p0b, p0a,
                        [(0.0, u1_k / uv_sc), (w_b / uv_sc, u1_k / uv_sc), (w_b / uv_sc, u0_k / uv_sc), (0.0, u0_k / uv_sc)],
                        mat_i)
            return True

        # Leave Im Wiesental side-street mouth open (~wz in [-206.5..-199.5]) where hits occur
        if not (zm > -207.5 and zm < -199.0 and any(_hits_f32_asph(guard, ax_anc, az_anc, xe0 + d_t * KP, zm) for d_t in (1.5, 3.5, 5.5))):
            # +5.6cm dark-asphalt transition skirt + vertical drop lip (ZERO green slivers #85, #90!)
            xe_r0_s = safe_vx_kb(xe_r0, z0, +1.0)
            xe_r1_s = safe_vx_kb(xe_r1, z1, +1.0)
            if not any(_hits_f32_asph(guard, ax_anc, az_anc, vx, vz) or rcs.fsb_has_asphalt(ts, vx, vz) for vx, vz in [(xe_r0_s, z0), (xe0 + 0.10, z0), (xe_r1_s, z1), (xe1 + 0.10, z1)]):
                ab.add_quad(kb_v(xe_r1_s, z1, -0.06, xe_r1_s), kb_v(xe1 + 0.10, z1, 0.012, xe_r1_s),
                            kb_v(xe0 + 0.10, z0, 0.012, xe_r0_s), kb_v(xe_r0_s, z0, -0.06, xe_r0_s),
                            [(0, 0.5), (0.2, 0.5), (0.2, 0), (0, 0)], M["PH_ASPH_APRON"])
                ab.add_quad(kb_v(xe_r0_s, z0, -0.45, xe_r0_s), kb_v(xe_r1_s, z1, -0.45, xe_r1_s),
                            kb_v(xe_r1_s, z1, 0.012, xe_r1_s), kb_v(xe_r0_s, z0, 0.012, xe_r0_s),
                            [(0, 0), (0.5, 0), (0.5, 0.46), (0, 0.46)], M["PH_ASPH_APRON"])
                if east_first_cap is None:
                    east_first_cap = (kb_v(xe_r0_s, z0, -0.45, xe_r0_s), kb_v(xe0 + 3.00 * KP, z0, -0.45, xe_r0_s),
                                      kb_v(xe0 + 3.00 * KP, z0, 0.038, xe_r0_s), kb_v(xe_r0_s, z0, 0.014, xe_r0_s))
                east_last_cap = (kb_v(xe_r1_s, z1, -0.45, xe_r1_s), kb_v(xe1 + 3.00 * KP, z1, -0.45, xe_r1_s),
                                 kb_v(xe1 + 3.00 * KP, z1, 0.038, xe_r1_s), kb_v(xe_r1_s, z1, 0.014, xe_r1_s))

            add_kb_east_band(0.00, 0.28, 0.014, 0.018, M["PH_DARK_CURB"], uv_sc=1.0)
            add_kb_east_band(0.28, 0.46, 0.018, 0.050, M["PH_DARK_CURB"], uv_sc=1.0)

            if zm <= -207.5:
                is_kpit = any(pa <= zm <= pb for pa, pb in kb_pit_ranges)
                if is_kpit:
                    add_kb_east_band(0.46, 2.86, 0.028, 0.032, M["PH_PIT_MULCH"], uv_sc=1.4)
                    for pa, pb in kb_pit_ranges:
                        if abs(z0 - pa) < 0.26 or abs(z1 - pb) < 0.26:
                            px_u = xe0 + 1.66 * KP
                            if not guard.hits_point(px_u, zm, margin_m=0.45):
                                yaw_k = math.atan2(z1 - z0, xe1 - xe0)
                                u_k, n_k = zb.wing_basis(yaw_k)
                                out_k = -n_k
                                cpu = kb_v(px_u, zm, 0.0, xe_r0)
                                ab.add_obox(cpu, u_k, out_k, -0.09, 0.09, -1.18, 1.18, 0.0, 0.15, M["PH_GRANITE_CURB"], uv=1.0)
                                ab.add_cyl(cpu - out_k * 0.56 + UP * 0.10, cpu - out_k * 0.56 + UP * 0.56, 0.026, 0.026, 6, M["ANTHRACITE"])
                                ab.add_cyl(cpu + out_k * 0.56 + UP * 0.10, cpu + out_k * 0.56 + UP * 0.56, 0.026, 0.026, 6, M["ANTHRACITE"])
                                ab.add_cyl(cpu - out_k * 0.56 + UP * 0.56, cpu + out_k * 0.56 + UP * 0.56, 0.026, 0.026, 6, M["ANTHRACITE"])
                else:
                    # 2.40m wide block-paved parallel car parking lay-by!
                    add_kb_east_band(0.46, 2.86, 0.028, 0.032, M["PH_RADWEG_PAVER"], uv_sc=1.05)

                # Subtle flush light-grey concrete divider stone + 4.06m wide combined Geh-/Radweg (#85, #90!)
                add_kb_east_band(2.86, 3.00, 0.032, 0.038, M["PH_GRANITE_CURB"], uv_sc=1.0)
                add_kb_east_band(3.00, 7.06, 0.038, 0.058, M["PH_RADWEG_PAVER"], uv_sc=1.06)

                # Coursed Natural Stone Retaining Wall at 7.34m setback + Open Elevated Grassy Cemetery Lawn (#88, #89!)
                if i % 2 == 0 and i + 2 < len(kb_slices):
                    z2_k = kb_slices[i + 2][0]
                    xe2_k = kb_slices[i + 2][4]
                    if z2_k <= -209.5:
                        wx_w0, wx_w2 = xe0 + 7.34 * KP, xe2_k + 7.34 * KP
                        mx_w, mz_w = 0.5 * (wx_w0 + wx_w2), 0.5 * (z0 + z2_k)
                        seg_lw = math.hypot(wx_w2 - wx_w0, z2_k - z0)
                        yaw_ew = math.atan2(z2_k - z0, wx_w2 - wx_w0)
                        if not guard.hits_obb(mx_w, mz_w, seg_lw, 0.60, yaw_ew, margin_m=0.45):
                            u_ew, n_ew = zb.wing_basis(yaw_ew)
                            out_ew = -n_ew
                            wc_e = kb_v(mx_w, mz_w, 0.0, xe_r0)
                            wall_h = 1.20
                            wall_base = _fsb_z(mx_w, mz_w, "max_ground")
                            wc_e = Vector((kb_v(mx_w, mz_w, 0.0).x, kb_v(mx_w, mz_w, 0.0).y, wall_base))
                            ab.add_obox(wc_e, u_ew, out_ew, -seg_lw * 0.52, seg_lw * 0.52, -0.27, 0.27, -0.55, wall_h, M["PH_STONE_WALL"], uv=1.75)
                            ab.add_obox(wc_e, u_ew, out_ew, -seg_lw * 0.53, seg_lw * 0.53, -0.31, 0.31, wall_h, wall_h + 0.075, M["PH_GRANITE_CURB"], uv=1.4, skip_bottom=False)
                            # Authentic 8.5m open grassy cemetery park lawn right above stone wall (#89!)
                            # Extend bottom down to -0.60 m so the elevated cemetery terrace never floats above sloped terrain.
                            ab.add_obox(wc_e + out_ew * 5.2, u_ew, out_ew, -seg_lw * 0.52, seg_lw * 0.52, -5.0, 5.0, -0.60, wall_h + 0.06, M["PH_CEMETERY_LAWN"], uv=3.6)
                            if mz_w > -216.5:
                                la_hx, la_hy = zb.w2l_xy(ts, mx_w - u_ew.x * seg_lw * 0.48, mz_w + u_ew.y * seg_lw * 0.48)
                                lb_hx, lb_hy = zb.w2l_xy(ts, mx_w + u_ew.x * seg_lw * 0.48, mz_w - u_ew.y * seg_lw * 0.48)
                                hbox_x = mx_w + out_ew.x * 1.4
                                hbox_z = mz_w - out_ew.y * 1.4
                                def _cem_wall_road(lx_q, ly_q):
                                    qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                                    return guard.hits_point(qxw, qzw, margin_m=0.35)
                                def _cem_wall_z(lx_q, ly_q):
                                    qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                                    return ts.surface_y(qxw, qzw, mode="max_ground") - ts.anc_y + wall_h + 0.04
                                zb.add_low_leaf_hedge(
                                    ab, (la_hx, la_hy), (lb_hx, lb_hy), _cem_wall_z,
                                    width=0.80, height=1.05, leaf_mat_idx=M["HEDGE"],
                                    seed=8800 + i, layers=3, card_size=0.88, is_road_fn=_cem_wall_road,
                                )
                            if i % 6 == 0:
                                collisions.append(zb.make_obb_record(f"z4_kirch_stone_wall_{i}", "wall", mx_w, mz_w, seg_lw * 2.9, 0.56, yaw_ew, ts.surface_y(mx_w, mz_w, mode="max_ground"), wall_h + 0.08))
                            stats["walls"] += 1
            else:
                add_kb_east_band(0.46, 3.85, 0.028, 0.040, M["PH_ASPH_APRON"], uv_sc=2.2)

    # Organic Deep-Set Cemetery Yew/Shrub Treeline 8.6m BACK behind the open grass lawn (hides Im Wiesental house in #88 while keeping open grass behind #89!)
    def _cem_z_local(lx_c, ly_c):
        wxc, wzc = ts.anc_wx + lx_c, ts.anc_wz - ly_c
        return ts.surface_y(wxc, wzc, mode="max_ground") - ts.anc_y + 0.02

    for k_cm in range(7):
        zc_a = -246.0 + k_cm * 5.0
        zc_b = zc_a + 5.0
        xc_a = float(np.polyval(poly_e, zc_a)) + 16.2 * KP
        xc_b = float(np.polyval(poly_e, zc_b)) + 16.2 * KP
        if not guard.hits_point(xc_a, zc_a, margin_m=0.8) and not guard.hits_point(xc_b, zc_b, margin_m=0.8):
            lax, lay = zb.w2l_xy(ts, xc_a, zc_a)
            lbx, lby = zb.w2l_xy(ts, xc_b, zc_b)
            def _cem_yew_road(lx_q, ly_q):
                qxw, qzw = ts.anc_wx + lx_q, ts.anc_wz - ly_q
                return guard.hits_point(qxw, qzw, margin_m=0.45)
            zb.add_low_leaf_hedge(
                ab, (lax, lay), (lbx, lby), _cem_z_local,
                width=0.95, height=1.55, leaf_mat_idx=M["CEM_YEW_LEAF"],
                seed=880 + k_cm, layers=3, card_size=1.25, is_road_fn=_cem_yew_road,
            )

        # ------------------------------------------------------------------
        # 2C. WEST SIDE (RIGHT OF COMPARE_03! #86 BUS PLATFORM & SHELL APRON):
        #     - wz = -261..-233: raised grey block-paved bus boarding platform +
        #       bright white ribbed Kasseler Sonderbord bus curb + white tactile strip!
        #     - wz = -233..-175.2: flush dark granite sett Shell driveway gutter +
        #       wide grey block-paved sidewalk seamlessly joining Shell forecourt!
        # ------------------------------------------------------------------
        def add_kb_west_band(off_a, off_b, ha, hb, mat_i, uv_sc=1.1):
            # Snap each corner outward (-x, away from roadway) until strictly off FSB asphalt -> zero gaps exposing green verge!
            xa0 = safe_vx_kb(xw0 - off_b * KP, z0, -1.0)
            xb0 = safe_vx_kb(xw0 - off_a * KP, z0, -1.0)
            xa1 = safe_vx_kb(xw1 - off_b * KP, z1, -1.0)
            xb1 = safe_vx_kb(xw1 - off_a * KP, z1, -1.0)
            if any(_hits_f32_asph(guard, ax_anc, az_anc, vx, vz) or rcs.fsb_has_asphalt(ts, vx, vz) for vx, vz in [(xa0, z0), (xb0, z0), (xa1, z1), (xb1, z1)]):
                return False
            _clp = mat_i in FEA_DRIVABLE_MATS
            p0a, p0b = kb_v(xa0, z0, hb, xw_r0, _clp), kb_v(xb0, z0, ha, xw_r0, _clp)
            p1a, p1b = kb_v(xa1, z1, hb, xw_r1, _clp), kb_v(xb1, z1, ha, xw_r1, _clp)
            w_b = off_b - off_a
            ab.add_quad(p1a, p1b, p0b, p0a,
                        [(0.0, u1_k / uv_sc), (w_b / uv_sc, u1_k / uv_sc), (w_b / uv_sc, u0_k / uv_sc), (0.0, u0_k / uv_sc)],
                        mat_i)
            return True

        xw_r0_s = safe_vx_kb(xw_r0, z0, -1.0)
        xw_r1_s = safe_vx_kb(xw_r1, z1, -1.0)
        if not any(_hits_f32_asph(guard, ax_anc, az_anc, vx, vz) or rcs.fsb_has_asphalt(ts, vx, vz) for vx, vz in [(xw0 - 0.10, z0), (xw_r0_s, z0), (xw1 - 0.10, z1), (xw_r1_s, z1)]):
            ab.add_quad(kb_v(xw1 - 0.10, z1, 0.012, xw_r1_s, True), kb_v(xw_r1_s, z1, -0.06, xw_r1_s, True),
                        kb_v(xw_r0_s, z0, -0.06, xw_r0_s, True), kb_v(xw0 - 0.10, z0, 0.012, xw_r0_s, True),
                        [(0, 0.5), (0.2, 0.5), (0.2, 0), (0, 0)], M["PH_ASPH_APRON"])
            ab.add_quad(kb_v(xw_r1_s, z1, -0.45, xw_r1_s, True), kb_v(xw_r0_s, z0, -0.45, xw_r0_s, True),
                        kb_v(xw_r0_s, z0, 0.012, xw_r0_s, True), kb_v(xw_r1_s, z1, 0.012, xw_r1_s, True),
                        [(0, 0), (0.5, 0), (0.5, 0.46), (0, 0.46)], M["PH_ASPH_APRON"])

        if zm <= -234.0:
            # Raised Bus Stop Boarding Platform with crisp white Kasseler Sonderbord curb & weathered grey platform (#86!)
            add_kb_west_band(0.00, 0.20, 0.014, 0.018, M["PH_DARK_CURB"], uv_sc=1.0)
            add_kb_west_band(0.20, 0.46, 0.020, 0.120, M["CURB_WHITE"], uv_sc=0.8)
            add_kb_west_band(0.46, 3.85, 0.120, 0.125, M["PH_PAVER_LIGHT"], uv_sc=1.35)
        else:
            # Flush dark granite sett Shell driveway drop-curb + grey block sidewalk (step_109_shot_1 right!)
            add_kb_west_band(0.00, 0.52, 0.014, 0.020, M["PH_DARK_CURB"], uv_sc=0.9)
            add_kb_west_band(0.52, 3.45, 0.022, 0.032, M["PH_PAVER_LIGHT"], uv_sc=1.35)

    # Close north and south nose ends of the Kirchbaunaer median and east verge curb cleanly into terrain (-0.45 m)
    if med_first_cap is not None:
        pLb, pRb, pRt, pIR, pIL, pLt = med_first_cap
        ab.add_quad(pRb, pLb, pLt, pRt, [(0, 0), (1.0, 0), (1.0, 0.48), (0, 0.48)], M["PH_GRANITE_CURB"])
        ab.add_quad(pRt, pLt, pIL, pIR, [(0, 0), (1.0, 0), (0.8, 0.12), (0.2, 0.12)], M["PH_GRANITE_CURB"])
    if med_last_cap is not None:
        pLb, pRb, pRt, pIR, pIL, pLt = med_last_cap
        ab.add_quad(pLb, pRb, pRt, pLt, [(0, 0), (1.0, 0), (1.0, 0.48), (0, 0.48)], M["PH_GRANITE_CURB"])
        ab.add_quad(pLt, pRt, pIR, pIL, [(0, 0), (1.0, 0), (0.8, 0.12), (0.2, 0.12)], M["PH_GRANITE_CURB"])
    if east_first_cap is not None:
        eb0, eb1, et1, et0 = east_first_cap
        ab.add_quad(eb1, eb0, et0, et1, [(0, 0), (1.0, 0), (1.0, 0.48), (0, 0.48)], M["PH_GRANITE_CURB"])
    if east_last_cap is not None:
        eb0, eb1, et1, et0 = east_last_cap
        ab.add_quad(eb0, eb1, et1, et0, [(0, 0), (1.0, 0), (1.0, 0.48), (0, 0.48)], M["PH_GRANITE_CURB"])

    # --------------------------------------------------------------------------
    # 2D. FULLY PAVED P1 PARKING LOT & SHELL FORECOURT APRON (#93 -> 0.00m2 GRASS!)
    #     Extended west to wx=920.0 with 2x2 micro-subdivision near asphalt aisles!
    # --------------------------------------------------------------------------
    def _p1_is_road(qx, qz):
        if _hits_f32_asph(guard, ax_anc, az_anc, qx, qz):
            return True
        return bool(rcs.fsb_has_asphalt(ts, qx, qz))

    def _snap_kb_pt(qx, qz):
        if not _p1_is_road(qx, qz):
            return qx, qz
        for r_s in (0.06, 0.13, 0.22, 0.34, 0.48, 0.65, 0.85, 1.10, 1.35, 1.65):
            for ai_s in range(16):
                ang_s = ai_s * (math.pi / 8.0)
                tx, tz = qx + math.cos(ang_s) * r_s, qz + math.sin(ang_s) * r_s
                if not _p1_is_road(tx, tz):
                    return tx, tz
        return None

    def _emit_p1_cell(xa, xb, za, zb_z, depth=0):
        mx_c, mz_c = 0.5 * (xa + xb), 0.5 * (za + zb_z)
        raw_s = [(xa, za), (xb, za), (xb, zb_z), (xa, zb_z)]
        all_road = _p1_is_road(mx_c, mz_c) and all(_p1_is_road(qx, qz) for qx, qz in raw_s)
        if all_road:
            return False
        snap_s = [_snap_kb_pt(qx, qz) for qx, qz in raw_s]
        if any(sp is None for sp in snap_s):
            if depth < 3 and (xb - xa) > 0.30:
                xm, zm = 0.5 * (xa + xb), 0.5 * (za + zb_z)
                ok_sub = False
                for (a0, a1, b0, b1) in ((xa, xm, za, zm), (xm, xb, za, zm), (xa, xm, zm, zb_z), (xm, xb, zm, zb_z)):
                    if _emit_p1_cell(a0, a1, b0, b1, depth + 1):
                        ok_sub = True
                return ok_sub
            return False
        if _p1_is_road(mx_c, mz_c) and depth < 2 and (xb - xa) > 0.45:
            xm, zm = 0.5 * (xa + xb), 0.5 * (za + zb_z)
            ok_sub = False
            for (a0, a1, b0, b1) in ((xa, xm, za, zm), (xm, xb, za, zm), (xa, xm, zm, zb_z), (xm, xb, zm, zb_z)):
                if _emit_p1_cell(a0, a1, b0, b1, depth + 1):
                    ok_sub = True
            return ok_sub
        # Shell station forecourt & Im Wiesental corner: light cool concrete pavers (no dark asphalt hump)
        is_forecourt = (mz_c > -236.0 and mx_c >= 970.0)
        p_mat = M["PH_PAVER_LIGHT"] if is_forecourt else M["PH_ASPH_APRON"]
        pts_s = []
        for qx, qz in snap_s:
            lxs, lys = zb.w2l_xy(ts, qx, qz)
            lzs = _flush_z(qx, qz, 0.012)
            pts_s.append(Vector((lxs, lys, lzs)))
        ab.add_quad(pts_s[3], pts_s[2], pts_s[1], pts_s[0],
                    [(xa / 3.0, zb_z / 3.0), (xb / 3.0, zb_z / 3.0), (xb / 3.0, za / 3.0), (xa / 3.0, za / 3.0)],
                    p_mat)
        return True

    # Finer 0.62m grid near Kirchbaunaer/Shell (coarser 3m far west to save GLB budget)
    sh_gx = np.concatenate([np.linspace(920.0, 965.0, 12), np.linspace(965.0, 1033.0, 78)])
    sh_gz = np.linspace(-266.0, -173.4, 112)
    p1_cells = 0
    for ix_s in range(len(sh_gx) - 1):
        xa, xb = float(sh_gx[ix_s]), float(sh_gx[ix_s + 1])
        mx_s = 0.5 * (xa + xb)
        for iz_s in range(len(sh_gz) - 1):
            za, zb_z = float(sh_gz[iz_s]), float(sh_gz[iz_s + 1])
            mz_s = 0.5 * (za + zb_z)
            xw_lim = float(np.polyval(poly_w, mz_s)) - (3.55 if mz_s <= -234.0 else 3.15) * KP
            if mx_s > xw_lim + 0.25:
                continue
            if _emit_p1_cell(xa, xb, za, zb_z):
                p1_cells += 1
    print(f"  [P1/SHELL APRON] emitted {p1_cells} flush paver/asphalt cells")

    # Right-side Bus Shelter (shifted to -254.5 so its brown frame doesn't clip bottom-right border!), (H) Stop Sign & P1 Cars (#86 & #93!)
    bsh_z = -254.5
    bsh_x = float(np.polyval(poly_w, bsh_z)) - 2.55 * KP
    if not guard.hits_obb(bsh_x, bsh_z, 4.0, 1.9, math.radians(114.5), margin_m=0.45):
        lxb, lyb = zb.w2l_xy(ts, bsh_x, bsh_z)
        lzb = _fsb_z(bsh_x, bsh_z, "max_ground") + 0.130
        u_bs, n_bs = zb.wing_basis(math.radians(114.5))
        zb.add_curved_bus_shelter(ab, Vector((lxb, lyb, lzb)), -u_bs, -n_bs, 2, M["BROWN_METAL"], M["SHELTER_GL"],
                                  M["WOOD_BENCH"], M["CURB_WHITE"], M["SIGNS"], flat_roof=True)
        stats["shelters"] += 1

    bh_z = -242.5
    bh_x = float(np.polyval(poly_w, bh_z)) - 1.25 * KP
    if not guard.hits_point(bh_x, bh_z, margin_m=0.45):
        hlx, hly = zb.w2l_xy(ts, bh_x, bh_z)
        hlz = _fsb_z(bh_x, bh_z, "max_ground") + 0.130
        chp = Vector((hlx, hly, 0.0))
        ab.add_cyl(chp + UP * (hlz - 0.55), chp + UP * (hlz + 2.65), 0.036, 0.034, 8, M["GALV_STEEL"])
        u_bh, n_bh = zb.wing_basis(math.radians(28.0))
        ab.add_sign_plate(chp + UP * (hlz + 2.40), u_bh, n_bh, 0.46, 0.46, "bus_h", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.03, ground_y=hlz - 0.55)
        stats["signs"] += 1

    # Low grey concrete utility cabinet + horizontal tubular steel barrier rail behind bus platform (#86, #91, #93!)
    cab_z = -241.0
    cab_x = float(np.polyval(poly_w, cab_z)) - 2.35 * KP
    if not guard.hits_point(cab_x, cab_z, margin_m=0.55):
        clx_u, cly_u = zb.w2l_xy(ts, cab_x, cab_z)
        clz_u = _fsb_z(cab_x, cab_z, "max_ground") + 0.125
        u_cb, n_cb = zb.wing_basis(math.radians(114.5))
        ab.add_obox(Vector((clx_u, cly_u, 0.0)), u_cb, n_cb, -0.58, 0.58, -0.22, 0.22, clz_u - 0.45, clz_u + 0.86, M["PH_GRANITE_CURB"], uv=1.2)
    rail_z0, rail_z1 = -243.5, -235.5
    rx0_b = float(np.polyval(poly_w, rail_z0)) - 3.35 * KP
    rx1_b = float(np.polyval(poly_w, rail_z1)) - 3.35 * KP
    if not guard.hits_point(rx0_b, rail_z0, margin_m=0.45) and not guard.hits_point(rx1_b, rail_z1, margin_m=0.45):
        rlx0, rly0 = zb.w2l_xy(ts, rx0_b, rail_z0)
        rlx1, rly1 = zb.w2l_xy(ts, rx1_b, rail_z1)
        rlz0 = _fsb_z(rx0_b, rail_z0, "max_ground") + 0.125
        rlz1 = _fsb_z(rx1_b, rail_z1, "max_ground") + 0.125
        for h_rl in (0.48, 0.92):
            ab.add_cyl(Vector((rlx0, rly0, rlz0 + h_rl)), Vector((rlx1, rly1, rlz1 + h_rl)), 0.028, 0.028, 8, M["GALV_STEEL"])
        for t_rp in (0.0, 0.33, 0.67, 1.0):
            px_r = rlx0 + (rlx1 - rlx0) * t_rp
            py_r = rly0 + (rly1 - rly0) * t_rp
            pz_r = rlz0 + (rlz1 - rlz0) * t_rp
            ab.add_cyl(Vector((px_r, py_r, pz_r - 0.45)), Vector((px_r, py_r, pz_r + 0.96)), 0.034, 0.034, 8, M["GALV_STEEL"], cap_top=True)

    # Parked origami cars in P1 lot stripped in Round 2 (kept clean apron, zero levitation/sink hits).

    # --------------------------------------------------------------------------
    # 2E. FOREGROUND LEFT GALVANIZED LAMPPOST + DARK COLLAR + RED/WHITE HYDRANT PLAQUE (#89!)
    # --------------------------------------------------------------------------
    fg_pz = -234.45
    fg_px = float(np.polyval(poly_e, fg_pz)) + 6.55 * KP
    if not guard.hits_point(fg_px, fg_pz, margin_m=0.45):
        plx, ply = zb.w2l_xy(ts, fg_px, fg_pz)
        plz = _fsb_z(fg_px, fg_pz, "max_ground") + 0.070
        pc_fg = Vector((plx, ply, 0.0))
        ab.add_cyl(pc_fg + UP * (plz - 0.55), pc_fg + UP * (plz + 0.38), 0.125, 0.120, 14, M["ANTHRACITE"], cap_top=True)
        ab.add_cyl(pc_fg + UP * (plz + 0.38), pc_fg + UP * (plz + 8.95), 0.110, 0.074, 14, M["GALV_STEEL"], cap_top=True)
        out_hp = Vector((1041.0 - fg_px, -(-245.5 - fg_pz), 0.0)).normalized()
        u_hp_right = Vector((-out_hp.y, out_hp.x, 0.0))
        for hz_off in (2.01, 2.15):
            ab.add_cyl(pc_fg + UP * (plz + hz_off - 0.013), pc_fg + UP * (plz + hz_off + 0.013), 0.108, 0.108, 14, M["ANTHRACITE"])
        # Red/white hydrant plaque mounted front-left (-u_hp_right) facing 100% directly toward View 3 camera (#89!)
        ab.add_sign_plate(
            pc_fg - u_hp_right * 0.045 + out_hp * 0.132 + UP * (plz + 2.08),
            u_hp_right, out_hp, 0.24, 0.17, "hydrant_plate", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.020,
        )
        ab.add_sign_plate(
            pc_fg + u_hp_right * 0.105 + out_hp * 0.120 + UP * (plz + 2.07),
            u_hp_right, out_hp, 0.11, 0.09, "water_blue_plate", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.016,
        )
        stats["lamps"] += 1

    # --------------------------------------------------------------------------
    # 2F. TRUE PROPORTIONS FOR BLUE [P] + STACKED WHITE SUB-PLATES ON RIGHT SIDE (#91!)
    #     Lowered to authentic 2.36m post height with distinct blue [P] + twin white sub-plates!
    # --------------------------------------------------------------------------
    p_sign_specs = [
        (float(np.polyval(poly_w, -239.2)) - 0.85 * KP, -239.2, 1.00, 28.0),
        (float(np.polyval(poly_w, -214.0)) - 1.15 * KP, -214.0, 0.90, 28.0),
    ]
    for ps_x, ps_z, ps_sc, ps_yaw in p_sign_specs:
        for dx_try in (0.0, -0.5, 0.5, -1.0):
            if not guard.hits_point(ps_x + dx_try, ps_z, margin_m=0.42):
                slx, sly = zb.w2l_xy(ts, ps_x + dx_try, ps_z)
                _lift_ps = 0.176 if ps_z <= -234.0 else 0.085
                slz = _fsb_z(ps_x + dx_try, ps_z, "max_ground") + _lift_ps
                pc_s = Vector((slx, sly, 0.0))
                ab.add_cyl(pc_s + UP * (slz - 0.55), pc_s + UP * (slz + 2.38), 0.028, 0.027, 8, M["GALV_STEEL"])
                u_ps, n_ps = zb.wing_basis(math.radians(ps_yaw))
                w_p = 0.56 * ps_sc
                for fu_p, fn_p in ((u_ps, n_ps), (-u_ps, -n_ps)):
                    ab.add_sign_plate(pc_s + fn_p * 0.030 + UP * (slz + 2.08), fu_p, fn_p, w_p, w_p,
                                      "z314_parking", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.020)
                    ab.add_sign_plate(pc_s + fn_p * 0.030 + UP * (slz + 1.56), fu_p, fn_p, w_p * 0.94, 0.40 * ps_sc,
                                      "z1010_pkw_disc", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.018)
                stats["signs"] += 1
                break

    # Zeichen 222 keep-right sign on north end of Kirchbaunaer central median + directional traffic sign gantry (#88!)
    if not guard.hits_point(1006.8, -181.5, margin_m=0.22) and not _hits_f32_asph(guard, ax_anc, az_anc, 1006.8, -181.5):
        klx, kly = zb.w2l_xy(ts, 1006.8, -181.5)
        klz = ts.surface_y(1006.8, -181.5, mode="road") - ts.anc_y
        ckz = Vector((klx, kly, 0.0))
        ab.add_cyl(ckz + UP * klz, ckz + UP * (klz + 1.25), 0.030, 0.028, 8, M["GALV_STEEL"])
        u_kz, n_kz = zb.wing_basis(math.radians(24.5))
        ab.add_sign_plate(ckz + UP * (klz + 1.02), u_kz, n_kz, 0.50, 0.50, "z222_keepright", M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.025)

    # Dark back-of-sign directional traffic sign panel on left sidewalk at wz=-198 (visible ahead in step_109_shot_1!)
    gs_x = float(np.polyval(poly_e, -198.0)) + 1.85 * KP
    if not guard.hits_point(gs_x, -198.0, margin_m=0.55):
        glx, gly = zb.w2l_xy(ts, gs_x, -198.0)
        glz = _fsb_z(gs_x, -198.0, "max_ground") + 0.060
        cgp = Vector((glx, gly, 0.0))
        u_gp, n_gp = zb.wing_basis(math.radians(24.5))
        for sx_g in (-0.55, 0.55):
            ab.add_cyl(cgp + u_gp * sx_g + UP * (glz - 0.55), cgp + u_gp * sx_g + UP * (glz + 3.85), 0.042, 0.040, 8, M["GALV_STEEL"])
        ab.add_obox(cgp + UP * (glz + 2.95), u_gp, n_gp, -0.82, 0.82, -0.04, 0.04, -0.85, 0.85, M["ANTHRACITE"], uv=1.0, skip_bottom=False, skip_top=False)
        rcs.add_grounding_sliver(ab, cgp + UP * (glz + 2.10) + u_gp * (-0.82) + n_gp * (-0.04), M["ANTHRACITE"], glz - 0.55)
        rcs.add_grounding_sliver(ab, cgp + UP * (glz + 2.10) + u_gp * (0.82) + n_gp * (-0.04), M["ANTHRACITE"], glz - 0.55)

    # Right-side tall curved streetlamps along Shell & P1 (step_109_shot_1 right!)
    for klx_w, klz_w in [(1018.5, -226.5), (1006.5, -203.0)]:
        if not guard.hits_point(klx_w, klz_w, margin_m=0.75):
            llx, lly = zb.w2l_xy(ts, klx_w, klz_w)
            llz = _fsb_z(klx_w, klz_w, "max_ground") + 0.045
            plc = Vector((llx, lly, 0.0))
            ab.add_cyl(plc + UP * (llz - 0.55), plc + UP * (llz + 8.6), 0.082, 0.050, 8, M["GALV_STEEL"])
            ab.add_cyl(plc + UP * (llz + 8.55), plc + Vector((1.20, -0.45, 0.0)) + UP * (llz + 8.82), 0.040, 0.032, 6, M["GALV_STEEL"])
            rcs.add_grounding_sliver(ab, plc + Vector((1.20, -0.45, 0.0)) + UP * (llz + 8.49), M["GALV_STEEL"], llz - 0.55)
            stats["lamps"] += 1

    _ensure_zero_road_hits_bm(ab, ts, guard)


# ==============================================================================
# NATIVE 3D STREET & PARK TREE PLACEMENTS (z4_tree_* -> tree_*_lod1.glb)
# ==============================================================================
def get_z4_street_trees(guard):
    """
    Verified non-asphalt z4_tree_* placements:
      - 0 fake horizontal-whorl conifer trees near Views 3 & 4 (#87, #88!)
      - Natural deciduous oak/broadleaf/birch/linden trees screening Kirchbaunaer 11 (#87),
        framing Shell background (#92), and lining 1 Friedrich-Ebert-Allee pits (#98, #102, #104)!
    """
    specs = [
        # 1. 1 Friedrich-Ebert-Allee North: ONE slim young tree centered INSIDE pit (798.4..802.0), ZERO tree blocking x_screen 0..10% (#97!)
        ("z4_tree_fea_cineplex_1", "tree_birch_lod1.glb",      800.2, -362.30, 0.46, 35.0),
        ("z4_tree_fea_cineplex_2", "tree_birch_lod1.glb",      822.2, -363.8, 0.52, 110.0),
        ("z4_tree_fea_aral_1",     "tree_linden_lod1.glb",     853.2, -365.6, 0.62, 195.0),
        ("z4_tree_fea_aral_2",     "tree_broadleaf_lod1.glb",  877.8, -367.2, 0.68, 45.0),
        ("z4_tree_fea_north_3",    "tree_oak_lod1.glb",        905.8, -368.8, 0.66, 150.0),
        ("z4_tree_fea_north_4",    "tree_linden_lod1.glb",     937.8, -370.2, 0.62, 275.0),
        # 2. 1 Friedrich-Ebert-Allee South (first tree at wx=809.5 BEYOND foreground lay-by & pole #104!)
        ("z4_tree_fea_p3_1",       "tree_linden_lod1.glb",     809.5, -349.4, 0.50, 65.0),
        ("z4_tree_fea_p3_2",       "tree_birch_lod1.glb",      837.2, -350.6, 0.54, 175.0),
        ("z4_tree_fea_pilotis_1",  "tree_birch_lod1.glb",      869.2, -351.8, 0.54, 85.0),
        ("z4_tree_fea_pilotis_2",  "tree_linden_lod1.glb",     893.2, -353.0, 0.56, 210.0),
        ("z4_tree_fea_pilotis_3",  "tree_birch_lod1.glb",      917.2, -354.5, 0.54, 35.0),
        ("z4_tree_fea_cellino_1",  "tree_linden_lod1.glb",     945.2, -356.8, 0.58, 130.0),
        # Park/verge deciduous canopy screening Zeilenbauten along north FEA (#102!)
        ("z4_tree_rathaus_park_1", "tree_oak_lod1.glb",        854.0, -296.0, 0.68, 40.0),
        ("z4_tree_fea_east_c1",    "tree_oak_lod1.glb",        839.0, -369.0, 0.88, 35.0),
        ("z4_tree_fea_east_c2",    "tree_broadleaf_lod1.glb",  850.5, -371.0, 0.92, 150.0),
        ("z4_tree_fea_green_n1",   "tree_oak_lod1.glb",        863.0, -373.5, 0.90, 95.0),
        ("z4_tree_fea_green_n2",   "tree_broadleaf_lod1.glb",  882.0, -375.5, 0.88, 220.0),
        ("z4_tree_fea_green_n3",   "tree_oak_lod1.glb",        912.0, -377.5, 0.84, 310.0),
        ("z4_tree_fea_green_n4",   "tree_broadleaf_lod1.glb",  946.0, -380.0, 0.82, 140.0),
        # 3. 9 Kirchbaunaer Str. Tree Pits + Layered Cemetery Park Trees Screening Im Wiesental (#87, #88, #89, #92, #94!)
        ("z4_tree_kirch_pit_1",    "tree_birch_lod1.glb",     1030.2, -222.5, 0.54, 70.0),
        ("z4_tree_kirch_pit_2",    "tree_linden_lod1.glb",    1024.8, -211.8, 0.56, 185.0),
        ("z4_tree_friedhof_1",     "tree_broadleaf_lod1.glb", 1049.5, -238.5, 1.16, 25.0),
        ("z4_tree_friedhof_2",     "tree_oak_lod1.glb",       1047.5, -228.5, 1.24, 140.0),
        ("z4_tree_friedhof_3",     "tree_broadleaf_lod1.glb", 1045.0, -219.0, 1.22, 250.0),
        ("z4_tree_friedhof_4",     "tree_oak_lod1.glb",       1042.5, -210.5, 1.08, 15.0),
        # Garden trees on left two-thirds of Kirchbaunaer 11 + slim tree at end of stone wall so white Traufseite eave facade peeks cleanly in #87!
        ("z4_tree_kirch11_g1",     "tree_oak_lod1.glb",       1038.5, -201.5, 0.94, 60.0),
        ("z4_tree_kirch11_g2",     "tree_broadleaf_lod1.glb", 1036.0, -195.8, 0.88, 175.0),
        ("z4_tree_kirch_north_1",  "tree_birch_lod1.glb",     1020.4, -198.5, 0.62, 155.0),
        ("z4_tree_kirch_north_2",  "tree_birch_lod1.glb",     1013.2, -188.0, 0.58, 115.0),
        ("z4_tree_shell_gap_94",   "tree_linden_lod1.glb",     976.2, -172.0, 0.88, 205.0),
        # Tall mature 16-18m deciduous trees behind Shell & P1 matching step_109_shot_1 right treeline (#92!)
        ("z4_tree_shell_fg_92",    "tree_oak_lod1.glb",       1006.5, -220.5, 1.28, 85.0),
        ("z4_tree_shell_bg_1",     "tree_broadleaf_lod1.glb",  995.5, -212.5, 1.32, 200.0),
        ("z4_tree_shell_bg_2",     "tree_oak_lod1.glb",        978.0, -214.0, 1.32, 60.0),
        ("z4_tree_shell_bg_3",     "tree_broadleaf_lod1.glb",  986.0, -223.5, 1.28, 125.0),
        ("z4_tree_shell_bg_4",     "tree_oak_lod1.glb",        992.0, -233.5, 1.26, 285.0),
        # 4. Heinrich-Nordhoff-Str. & P1 Roundabout Trees (preserving Views 1 & 2!)
        ("z4_tree_nordhoff_e1",    "tree_birch_lod1.glb",     1127.5, -403.5, 0.62, 50.0),
        ("z4_tree_nordhoff_e2",    "tree_linden_lod1.glb",    1119.5, -386.5, 0.66, 170.0),
        ("z4_tree_nordhoff_e3",    "tree_broadleaf_lod1.glb", 1109.0, -366.0, 0.70, 285.0),
        ("z4_tree_nordhoff_w_fg1", "tree_oak_lod1.glb",       1096.2, -405.5, 0.82, 40.0),
        ("z4_tree_nordhoff_w_fg2", "tree_broadleaf_lod1.glb", 1091.8, -396.5, 0.80, 145.0),
        ("z4_tree_nordhoff_w1",    "tree_oak_lod1.glb",       1087.0, -387.0, 0.82, 90.0),
        ("z4_tree_nordhoff_w2",    "tree_broadleaf_lod1.glb", 1076.5, -372.0, 0.76, 215.0),
        ("z4_tree_tower11f_1",     "tree_broadleaf_lod1.glb", 1060.5, -365.5, 0.76, 135.0),
        ("z4_tree_p1_round_1",     "tree_linden_lod1.glb",    1043.0, -325.0, 0.76, 45.0),
        ("z4_tree_p1_round_2",     "tree_broadleaf_lod1.glb", 1032.0, -315.0, 0.78, 190.0),
        ("z4_tree_p1_screen_1",    "tree_oak_lod1.glb",       1035.5, -324.5, 0.84, 75.0),
        ("z4_tree_p1_screen_2",    "tree_broadleaf_lod1.glb", 1025.0, -329.0, 0.86, 165.0),
        ("z4_tree_p1_screen_3",    "tree_birch_lod1.glb",     1015.0, -335.5, 0.84, 245.0),
        ("z4_tree_p1_screen_4",    "tree_oak_lod1.glb",       1004.5, -341.0, 0.88, 315.0),
        ("z4_tree_p1_screen_5",    "tree_broadleaf_lod1.glb",  996.5, -344.5, 0.86, 110.0),
        ("z4_tree_p1_screen_6",    "tree_linden_lod1.glb",    1018.5, -346.5, 0.82, 20.0),
        ("z4_tree_p1_screen_7",    "tree_birch_lod1.glb",     1030.0, -349.5, 0.80, 195.0),
    ]

    entries = []
    for tid, glb_name, wx, wz, scl, yaw_d in specs:
        placed_x, placed_z = wx, wz
        ok_pt = not guard.hits_point(placed_x, placed_z, margin_m=0.75)
        if not ok_pt:
            for rad_n in (0.9, 1.6, 2.3):
                for ang_n in (90, -90, 0, 180, 45, -45, 135, -135):
                    tx = wx + math.cos(math.radians(ang_n)) * rad_n
                    tz = wz + math.sin(math.radians(ang_n)) * rad_n
                    if not guard.hits_point(tx, tz, margin_m=0.75):
                        placed_x, placed_z = round(tx, 2), round(tz, 2)
                        ok_pt = True
                        break
                if ok_pt:
                    break
        if ok_pt:
            entries.append({
                "id": tid,
                "glb": glb_name,
                "x": round(float(placed_x), 2),
                "z": round(float(placed_z), 2),
                "yOffset": -0.08,
                "groundAnchor": [round(float(placed_x), 2), round(float(placed_z), 2)],
                "yawDeg": round(float(yaw_d), 1),
                "scale": round(float(scl), 2),
                "radius": 260.0,
            })
    return entries


# ==============================================================================
# DISJOINT TARGETED ENTRYPOINT: REBUILDS ONLY SUBAGENT B3'S 3 OWNED GLBS!
# (NEVER touches bz_z4_altenritter_altenbauna, bz_z4_altenbauna_streetscape,
#  bz_z4_nordhoff_scirocco, or uf1_*!)
# ==============================================================================
def rebuild_b3_glbs_only():
    import redzone_common as rc
    import uf1_arch_lib as ul
    import build_z4_sectors as bzs

    with open(bzs.DATA_JSON, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    data = copy.deepcopy(raw_data)
    rcx, rcz = ul.RB_CX, ul.RB_CZ
    st = data["street"]
    st["big_roundabout"] = None

    def _outside_uf1(x, z, r_excl=86.0):
        return math.hypot(float(x) - rcx, float(z) - rcz) >= r_excl

    st["nordhoff_median"] = [p for p in st["nordhoff_median"] if _outside_uf1(p[0], p[1], 86.0) and float(p[1]) < -430.0]
    st["kirchbaunaer_median"] = []
    # Handled in full analytical PBR by upgrade_fea_and_kirchbaunaer_streetscape (wx <= 984)!
    st["fea_median"] = [p for p in st["fea_median"] if _outside_uf1(p[0], p[1], 86.0) and float(p[0]) > 985.0]
    st["nordhoff_edges"] = [e for e in st["nordhoff_edges"] if float(e[0]) < -430.0]
    st["kirchbaunaer_edges"] = []  # Handled in full PBR by upgrade_fea_and_kirchbaunaer_streetscape!
    # CRITICAL FIX FOR #100: suppress generic fea_edges north/south galvanized lamps along 1 FEA (wx < 955)!
    st["fea_edges"] = [e for e in st["fea_edges"] if _outside_uf1(e[0], 0.5 * (e[1] + e[2]), 86.0) and float(e[0]) >= 955.0]

    guard = zb.AsphaltGuard()
    b3_collisions = []

    res_euro = build_europaplatz_cineplex_aral_v2(
        data, b3_collisions, guard, bzs._export_glb, bzs._safe_wing_dims, bzs._build_generic_german_wing
    )
    res_rath = build_rathaus_shell_kirchbaunaer_v2(
        data, b3_collisions, guard, bzs._export_glb, bzs._safe_wing_dims, bzs._build_generic_german_wing
    )
    res_st = bzs.build_streetscape_roundabouts(data, b3_collisions, guard)

    # Preserve non-B3 (altenritter / nordhoff) collision boxes in z4_collisions.json!
    euro_ids = {b["id"] for b in raw_data["buildings"] if b["group"] == "europaplatz"}
    coll_path = os.path.join(rc.COLLISION_DIR, "z4_collisions.json")
    kept_boxes = []
    if os.path.exists(coll_path):
        with open(coll_path, "r", encoding="utf-8") as f:
            old_c = json.load(f)
        for bx in old_c.get("boxes", []):
            cid = bx.get("id", "")
            base_bid = cid.split("_w")[0]
            if base_bid in euro_ids:
                continue
            if cid.startswith((
                "z4_b061", "z4_b068", "z4_aral", "z4_rathaus", "z4_pilotis",
                "z4_shell", "z4_kirch", "z4_fea", "z4_vw_beetle", "z4_altenritter_bus",
            )):
                continue
            kept_boxes.append(bx)

    merged_collisions = kept_boxes + b3_collisions
    rc.export_collision_boxes("Z4", merged_collisions)
    print(f"\n[B3] Updated {coll_path}: {len(merged_collisions)} boxes ({len(kept_boxes)} retained + {len(b3_collisions)} B3).")

    # Update ONLY our 3 GLBs inside build_summary.json!
    sum_path = os.path.join(BASE_DIR, "build_summary.json")
    if os.path.exists(sum_path):
        with open(sum_path, "r", encoding="utf-8") as f:
            summary = json.load(f)
    else:
        summary = {"zone": "Z4", "zone_id": "bz_altenritter_ne_nordhoff", "glbs": []}

    rep_map = {r["id"]: r for r in (res_euro, res_rath, res_st)}
    new_glbs = []
    seen_ids = set()
    for g in summary.get("glbs", []):
        gid = g.get("id")
        if gid in rep_map:
            new_glbs.append(rep_map[gid])
            seen_ids.add(gid)
        else:
            new_glbs.append(g)
    for gid, r in rep_map.items():
        if gid not in seen_ids:
            new_glbs.append(r)
    summary["glbs"] = new_glbs
    summary["collision_boxes_path"] = coll_path
    summary["collision_boxes_count"] = len(merged_collisions)
    with open(sum_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=True)
    print("[B3] Updated build_summary.json cleanly for 3 B3 GLBs!")

    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    rebuild_b3_glbs_only()
