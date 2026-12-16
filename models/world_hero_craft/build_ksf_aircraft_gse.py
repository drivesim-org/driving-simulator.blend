#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AAA Museum-Grade Parked Aircraft & Ground Support Equipment (GSE) Builder
for Flughafen Kassel-Calden (KSF / EDVK):
  1. Airbus A320-214 (Sundair / D-ASGK, 37.57 m length, 35.8 m wingspan):
     - 32-seg smooth double-bubble fuselage with mirror-free livery & panel normals
     - Recessed 6-pane flat-faceted cockpit windscreen + interior seats/glare-shield + wipers
     - Sculpted Karman wing-root belly fairing, swept NACA airfoil wings, 3 flap-track canoes/wing,
       curved Sundair crimson/gold Sharklets, wingtip nav lights
     - Twin high-bypass CFM56-5B turbofans with chrome intake lips, 24-blade fan disks,
       black/white spiral spinners, core exhaust cones & swept wing pylons
     - Swept NACA vertical tailfin + horizontal stabilizers + titanium APU exhaust
     - Detailed tricycle landing gear with chrome pistons, torque links, gear doors & wheel chocks
     - Self-propelled passenger airstairs docked cleanly to Door L1, Schopf F59 pushback tug
       with steel towbar coupled to nose gear, and apron safety cones
  2. Cessna Citation XLS+ Executive Business Jet (D-CKSF, 16.8 m length, 17.2 m span):
     - Smooth 24-seg sculpted fuselage, curved cockpit windshield, sweeping navy/gold livery
     - Swept NACA airfoil wings with upturned winglets, twin rear-fuselage turbofans,
       swept T-tail with bullet fairing, tricycle gear & deployed integrated cabin airstair door

Strictly English/German strings and comments (ZERO Cyrillic).
"""

import os
import math
from mathutils import Vector
from craft_geom import (
    CraftFrame,
    CraftBuilder,
    make_pbr_image_mat,
    make_pbr_solid_mat,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")


def create_ksf_aircraft_materials(prefix="KSF_Craft"):
    """Creates all packed PBR materials for the KSF A320, Citation XLS+, and GSE."""
    t = lambda fn: os.path.join(TEX_DIR, fn)
    mats = [
        ("A320_Fuse",    make_pbr_image_mat(f"{prefix}_A320_Fuse",
                                            t("a320_sundair_fuselage_diff.jpg"),
                                            nor_path=t("a320_sundair_fuselage_nor.jpg"),
                                            roughness=0.26, metallic=0.14, spec=0.68, normal_strength=0.65)),
        ("A320_Wing",    make_pbr_image_mat(f"{prefix}_A320_Wing",
                                            t("a320_sundair_wing_tail_diff.jpg"),
                                            roughness=0.28, metallic=0.22, spec=0.66)),
        ("A320_GSE",     make_pbr_image_mat(f"{prefix}_A320_GSE",
                                            t("a320_gse_atlas.jpg"),
                                            roughness=0.46, metallic=0.16, spec=0.48)),
        ("BizJet_Fuse",  make_pbr_image_mat(f"{prefix}_BizJet_Fuse",
                                            t("bizjet_citation_diff.jpg"),
                                            roughness=0.24, metallic=0.14, spec=0.70)),
        ("Craft_Chrome", make_pbr_solid_mat(f"{prefix}_Chrome",    (0.84, 0.87, 0.90), roughness=0.14, metallic=0.92, spec=0.80, double_sided=True)),
        ("Craft_Metal",  make_pbr_solid_mat(f"{prefix}_Metal",     (0.56, 0.59, 0.63), roughness=0.34, metallic=0.72, spec=0.58)),
        ("Craft_Exhaust",make_pbr_solid_mat(f"{prefix}_Exhaust",   (0.24, 0.25, 0.28), roughness=0.42, metallic=0.78, spec=0.52, double_sided=True)),
        ("Craft_Dark",   make_pbr_solid_mat(f"{prefix}_Dark",      (0.08, 0.09, 0.11), roughness=0.58, metallic=0.12, spec=0.32, double_sided=True)),
        ("Craft_Glass",  make_pbr_solid_mat(f"{prefix}_Glass",     (0.05, 0.10, 0.16), roughness=0.06, metallic=0.18, spec=0.92)),
        ("Craft_Int",    make_pbr_solid_mat(f"{prefix}_Interior",  (0.18, 0.20, 0.24), roughness=0.78, metallic=0.05, spec=0.20)),
        ("Craft_Red",    make_pbr_solid_mat(f"{prefix}_Crimson",   (0.78, 0.09, 0.15), roughness=0.26, metallic=0.12, spec=0.64)),
        ("Craft_Yellow", make_pbr_solid_mat(f"{prefix}_Yellow",    (0.92, 0.68, 0.06), roughness=0.36, metallic=0.10, spec=0.48)),
        ("Craft_Orange", make_pbr_solid_mat(f"{prefix}_ConeOrg",   (0.94, 0.30, 0.04), roughness=0.42, metallic=0.02, spec=0.40)),
        ("Craft_White",  make_pbr_solid_mat(f"{prefix}_White",     (0.94, 0.95, 0.96), roughness=0.28, metallic=0.08, spec=0.60)),
        ("Craft_Navy",   make_pbr_solid_mat(f"{prefix}_Navy",      (0.07, 0.16, 0.35), roughness=0.26, metallic=0.14, spec=0.62)),
        ("Craft_NavRed", make_pbr_solid_mat(f"{prefix}_NavRed",    (0.96, 0.08, 0.08), roughness=0.14, metallic=0.0, spec=0.80,
                                            emission=(1.0, 0.12, 0.08), emission_strength=1.4)),
        ("Craft_NavGrn", make_pbr_solid_mat(f"{prefix}_NavGrn",    (0.08, 0.90, 0.24), roughness=0.14, metallic=0.0, spec=0.80,
                                            emission=(0.10, 1.0, 0.28), emission_strength=1.4)),
    ]
    return mats


# ==============================================================================
# 1. MUSEUM-GRADE AIRBUS A320-214 (SUNDAIR / D-ASGK) + GSE
# ==============================================================================
def add_hero_a320_sundair(cb: CraftBuilder, org: Vector, heading_deg: float, M: dict):
    """
    Builds a museum-grade 37.57 m Airbus A320-214 (Sundair / D-ASGK) resting flush on z=0
    with CFM56-5B turbofans, swept NACA wings, Sharklets, landing gear, airstairs, pushback tug & cones.
    """
    fr = CraftFrame(org, heading_deg)
    m_fuse = M["A320_Fuse"]
    m_wing = M["A320_Wing"]
    m_gse = M["A320_GSE"]
    m_chr = M["Craft_Chrome"]
    m_met = M["Craft_Metal"]
    m_exh = M["Craft_Exhaust"]
    m_dk = M["Craft_Dark"]
    m_gl = M["Craft_Glass"]
    m_int = M["Craft_Int"]
    m_red = M["Craft_Red"]
    m_yel = M["Craft_Yellow"]
    m_org = M["Craft_Orange"]
    m_wht = M["Craft_White"]
    m_nred = M["Craft_NavRed"]
    m_ngrn = M["Craft_NavGrn"]

    # ------------------------------------------------------------------
    # A. 32-SEGMENT SMOOTH DOUBLE-BUBBLE FUSELAGE (37.57 m length, 3.95 m wide, 4.14 m high)
    #    Split cleanly along crown/keel into PORT (top UV half) & STARBOARD (bottom UV half)
    #    so SUNDAIR, D-ASGK, German flag & cargo doors never mirror!
    # ------------------------------------------------------------------
    # Stations: (fx, zc, rw, rh_top, rh_bot) — authentic A320 nose droop & upswept tailcone!
    fuse_stations = [
        ( 18.78, 3.04, 0.04, 0.04, 0.04),
        ( 18.62, 3.05, 0.34, 0.32, 0.30),
        ( 18.25, 3.09, 0.72, 0.66, 0.62),
        ( 17.65, 3.16, 1.12, 1.02, 0.96),
        ( 16.95, 3.26, 1.44, 1.32, 1.28),
        ( 16.10, 3.44, 1.72, 1.62, 1.60),
        ( 15.20, 3.64, 1.88, 1.86, 1.82),
        ( 14.20, 3.78, 1.95, 2.02, 1.96),
        ( 13.00, 3.85, 1.975, 2.07, 2.04),
        ( 10.00, 3.85, 1.975, 2.07, 2.04),
        (  5.00, 3.85, 1.975, 2.07, 2.04),
        (  0.00, 3.85, 1.975, 2.07, 2.04),
        ( -5.00, 3.85, 1.975, 2.07, 2.04),
        ( -9.50, 3.85, 1.975, 2.07, 2.04),
        (-11.80, 3.88, 1.92, 2.00, 1.96),
        (-13.40, 3.96, 1.72, 1.78, 1.68),
        (-15.00, 4.08, 1.40, 1.46, 1.34),
        (-16.50, 4.22, 1.02, 1.06, 0.94),
        (-17.75, 4.34, 0.62, 0.64, 0.56),
        (-18.52, 4.42, 0.28, 0.30, 0.26),
        (-18.78, 4.44, 0.16, 0.18, 0.16),
    ]

    n_side = 16  # 16 segments per side = 32 around full circumference!
    for side_sign, is_stbd in [(-1.0, False), (1.0, True)]:
        rings_pts, rings_uvs, ctrs = [], [], []
        for fx, zc, rw, rht, rhb in fuse_stations:
            ctrs.append(fr.pt(fx, 0.0, zc))
            u = (18.78 - fx) / 37.56
            if is_stbd:
                u = 1.0 - u
            u = max(0.001, min(0.999, u))
            rp, ru = [], []
            for k in range(n_side + 1):
                deg = -90.0 + 180.0 * (k / n_side)  # -90 keel -> 0 side -> +90 crown
                ang = math.radians(deg)
                # Subtle Airbus double-bubble lobe width refinement near waist
                c_a = math.cos(ang)
                s_a = math.sin(ang)
                rh = rht if s_a >= 0.0 else rhb
                # Subtle cockpit brow flattening on forward stations (fx=15.2..16.95, deg=12..46)
                y_loc = side_sign * c_a * rw
                z_loc = zc + s_a * rh
                if 14.8 <= fx <= 17.0 and 8.0 <= deg <= 48.0:
                    flat_f = math.sin(math.pi * (fx - 14.8) / 2.2) * math.sin(math.pi * (deg - 8.0) / 40.0)
                    z_loc -= 0.05 * flat_f
                rp.append(fr.pt(fx, y_loc, z_loc))
                v_base = 0.0 if is_stbd else 0.5
                v = v_base + 0.002 + 0.496 * (k / n_side)
                ru.append((u, v))
            rings_pts.append(rp)
            rings_uvs.append(ru)
        cb.add_loft_welded(rings_pts, rings_uvs, m_fuse, smooth=True, close_loop=False, centers=ctrs)

    # Metallic APU exhaust nozzle protruding cleanly from the tailcone tip (-18.72 -> -19.08 m)
    cb.add_smooth_cyl(fr.pt(-18.68, 0.0, 4.44), fr.pt(-19.08, 0.0, 4.46), 0.17, 0.13, 14, m_exh, cap0=False, cap1=True)
    cb.add_smooth_cyl(fr.pt(-19.04, 0.0, 4.46), fr.pt(-19.12, 0.0, 4.46), 0.11, 0.10, 12, m_dk, cap0=False, cap1=True)

    # ------------------------------------------------------------------
    # B. ICONIC 6-PANE FLAT-FACETED A320 COCKPIT WINDSCREEN + WIPERS
    #    Computed directly on the interpolated outer nose surface (+0.035/+0.055 m proud)
    #    so the signature 6-pane Airbus cockpit mask is 100% crisp and never buried!
    # ------------------------------------------------------------------
    def _a320_skin_pt(fx_q, sy_q, deg_q, extra=0.0):
        # Linearly interpolate fuselage cross-section (zc, rw, rht) from fuse_stations
        for idx_s in range(len(fuse_stations) - 1):
            xA, zA, rwA, rhtA, _ = fuse_stations[idx_s]
            xB, zB, rwB, rhtB, _ = fuse_stations[idx_s + 1]
            if xA >= fx_q >= xB:
                t = (xA - fx_q) / max(1e-6, (xA - xB))
                zc = zA + (zB - zA) * t
                rw = rwA + (rwB - rwA) * t
                rht = rhtA + (rhtB - rhtA) * t
                ang = math.radians(deg_q)
                y_l = sy_q * math.cos(ang) * rw
                z_l = zc + math.sin(ang) * rht
                if 14.8 <= fx_q <= 17.0 and 8.0 <= deg_q <= 48.0:
                    flat_f = math.sin(math.pi * (fx_q - 14.8) / 2.2) * math.sin(math.pi * (deg_q - 8.0) / 40.0)
                    z_l -= 0.05 * flat_f
                out_dir = (fr.rt * (sy_q * math.cos(ang)) + fr.up * math.sin(ang) + fr.fwd * 0.35).normalized()
                return fr.pt(fx_q, y_l, z_l) + out_dir * extra
        return fr.pt(fx_q, 0.0, 4.2)

    # 4 vertical frame posts around each half of nose: (fx_bot, deg_bot, fx_top, deg_top)
    cockpit_cols = [
        (17.56, 86.0, 16.68, 86.0),  # Center post (narrow nose bridge)
        (16.92, 46.0, 16.22, 58.0),  # Front-to-mid mullion
        (16.05, 22.0, 15.56, 40.0),  # Mid-to-aft mullion
        (15.05, 20.0, 14.82, 38.0),  # Aft angled A320 corner post
    ]
    for sy in (-1.0, 1.0):
        for pi in range(3):
            fxb0, db0, fxt0, dt0 = cockpit_cols[pi]
            fxb1, db1, fxt1, dt1 = cockpit_cols[pi + 1]
            p_b0 = _a320_skin_pt(fxb0, sy, db0, extra=0.040)
            p_b1 = _a320_skin_pt(fxb1, sy, db1, extra=0.040)
            p_t1 = _a320_skin_pt(fxt1, sy, dt1, extra=0.040)
            p_t0 = _a320_skin_pt(fxt0, sy, dt0, extra=0.040)
            out_h = ((p_b0 + p_b1 + p_t0 + p_t1) * 0.25 - fr.pt(15.4, 0.0, 3.45)).normalized()
            cb.add_quad_outward(p_b0, p_b1, p_t1, p_t0,
                                out_h, [(0, 0), (1, 0), (1, 1), (0, 1)], m_dk, smooth=False)
            c_pane = (p_b0 + p_b1 + p_t0 + p_t1) * 0.25
            inset = 0.85
            g0 = c_pane.lerp(p_b0, inset) + out_h * 0.024
            g1 = c_pane.lerp(p_b1, inset) + out_h * 0.024
            g2 = c_pane.lerp(p_t1, inset) + out_h * 0.024
            g3 = c_pane.lerp(p_t0, inset) + out_h * 0.024
            cb.add_quad_outward(g0, g1, g2, g3, out_h, [(0, 0), (1, 0), (1, 1), (0, 1)], m_gl, smooth=False)
        # Windshield wiper blade resting cleanly at base of front pane
        w_base = _a320_skin_pt(17.50, sy, 80.0, extra=0.075)
        w_tip = _a320_skin_pt(17.02, sy, 54.0, extra=0.075)
        cb.add_smooth_cyl(w_base, w_tip, 0.015, 0.011, 6, m_dk, cap0=True, cap1=True)

    # ------------------------------------------------------------------
    # C. SCULPTED WING-TO-BODY KARMAN BELLY FAIRING + DORSAL ANTENNAS
    # ------------------------------------------------------------------
    belly_st = [
        ( 6.4, 1.98, 0.45, 0.22),
        ( 5.0, 2.02, 1.55, 0.42),
        ( 2.8, 2.04, 2.06, 0.56),
        ( 0.0, 2.04, 2.06, 0.56),
        (-2.8, 2.04, 1.96, 0.50),
        (-4.8, 2.08, 1.35, 0.36),
        (-6.4, 2.15, 0.42, 0.18),
    ]
    b_rings, b_uvs, b_ctrs = [], [], []
    for fx, zc, bw, bh in belly_st:
        b_ctrs.append(fr.pt(fx, 0.0, zc + 0.25))
        rp, ru = [], []
        for k in range(16):
            ang = 2.0 * math.pi * k / 16.0
            rp.append(fr.pt(fx, math.cos(ang) * bw, zc + math.sin(ang) * bh))
            ru.append((0.55 + 0.40 * (fx + 6.4) / 12.8, 0.55 + 0.35 * (k / 16.0)))
        b_rings.append(rp)
        b_uvs.append(ru)
    cb.add_loft_welded(b_rings, b_uvs, m_wing, smooth=True, close_loop=True, centers=b_ctrs, cap_start=True, cap_end=True)

    # Dorsal VHF blade antennas, SATCOM Wi-Fi radome hump & glowing red anti-collision beacons
    for ax_a, az_a, ah_a in [(7.5, 5.90, 0.38), (-4.2, 5.90, 0.36), (-8.5, 5.88, 0.34)]:
        cb.add_box_uv(fr, ax_a - 0.18, ax_a + 0.18, -0.02, 0.02, az_a, az_a + ah_a, m_wht)
    # Modern SATCOM roof radome fairing
    sat_r, sat_u, sat_c = [], [], []
    for fx, rw, rh in [(2.6, 0.10, 0.06), (1.8, 0.38, 0.26), (0.6, 0.42, 0.28), (-0.6, 0.36, 0.24), (-1.4, 0.10, 0.05)]:
        sat_c.append(fr.pt(fx, 0.0, 5.88))
        sat_r.append([fr.pt(fx, math.cos(math.pi * k / 10.0) * rw, 5.86 + math.sin(math.pi * k / 10.0) * rh) for k in range(11)])
        sat_u.append([(0.5, 0.5)] * 11)
    cb.add_loft_welded(sat_r, sat_u, m_wht, smooth=True, close_loop=False, centers=sat_c)
    # Top & belly red anti-collision strobe beacons
    cb.add_smooth_cyl(fr.pt(4.2, 0.0, 5.90), fr.pt(4.2, 0.0, 6.08), 0.08, 0.06, 10, m_nred)
    cb.add_smooth_cyl(fr.pt(1.5, 0.0, 1.50), fr.pt(1.5, 0.0, 1.36), 0.08, 0.06, 10, m_nred)

    # ------------------------------------------------------------------
    # D. SWEPT NACA-AIRFOIL MAIN WINGS (35.8 m SPAN) + CURVED SUNDAIR SHARKLETS
    #    + 3 FLAP-TRACK CANOE FAIRINGS PER WING + CFM56-5B TURBOFAN NACELLES!
    # ------------------------------------------------------------------
    WING_UV = (0.506, 0.506, 0.994, 0.994)
    SHARK_UV = (0.506, 0.008, 0.994, 0.244)
    COWL_UV = (0.506, 0.256, 0.994, 0.494)
    FAN_UV = (0.008, 0.008, 0.492, 0.492)

    for sy in (-1.0, 1.0):
        # Main wing airfoil stations (exact A320 25-deg sweep + Yehudi kink + 5.1-deg dihedral)
        wing_stations = [
            {"le": fr.pt( 5.20, sy * 1.65, 2.42), "chord": 7.10, "thick_scale": 1.15, "span_t": 0.00},
            {"le": fr.pt( 3.00, sy * 5.90, 2.80), "chord": 4.65, "thick_scale": 1.04, "span_t": 0.28},
            {"le": fr.pt( 0.05, sy * 11.40, 3.30), "chord": 3.00, "thick_scale": 0.95, "span_t": 0.64},
            {"le": fr.pt(-2.85, sy * 16.85, 3.80), "chord": 1.62, "thick_scale": 0.88, "span_t": 1.00},
        ]
        cb.add_airfoil_wing(fr, wing_stations, m_wing, uv_box=WING_UV, n_half=9, thickness=0.125, camber=0.022, cap_tip=False)

        # Curved Airbus Sharklet wingtip blending smoothly upward from wingtip!
        shark_stations = []
        for si in range(6):
            t = si / 5.0
            # Curve smoothly from horizontal (0 deg) to near-vertical (78 deg canted outward!)
            cant = math.radians(78.0 * (t ** 0.72))
            y_s = 16.85 + 0.55 * math.sin(math.pi * 0.5 * t) + 0.52 * t
            z_s = 3.80 + 2.38 * (t ** 1.18)
            x_le = -2.85 - 1.38 * t
            ch_s = 1.62 * (1.0 - 0.54 * t)
            # Thickness normal rotates from +up toward inward (-sy * rt) as winglet curves up
            tdir = (fr.up * math.cos(cant) - fr.rt * (sy * math.sin(cant))).normalized()
            shark_stations.append({
                "le": fr.pt(x_le, sy * y_s, z_s),
                "chord": ch_s,
                "thick_scale": 0.82 * (1.0 - 0.25 * t),
                "thick_dir": tdir,
                "span_t": t,
            })
        cb.add_airfoil_wing(fr, shark_stations, m_wing, uv_box=SHARK_UV, n_half=7, thickness=0.10, camber=0.0, cap_tip=True)

        # Wingtip navigation light (Red = Port -1, Green = Starboard +1)
        nav_m = m_nred if sy < 0 else m_ngrn
        cb.add_smooth_cyl(fr.pt(-2.82, sy * 16.92, 3.84), fr.pt(-3.04, sy * 16.98, 3.88), 0.075, 0.06, 8, nav_m)

        # 3 Sculpted Underwing Flap-Track Fairings ("Canoes") per wing!
        for cy_f, cx_f, cz_f, c_len, c_rad in [
            ( 6.15, -1.60, 2.48, 3.05, 0.23),
            ( 9.55, -2.55, 2.84, 2.65, 0.20),
            (12.90, -3.50, 3.16, 2.15, 0.16),
        ]:
            canoe_st = [
                (cx_f + c_len * 0.45, 0.04, 0.04),
                (cx_f + c_len * 0.22, c_rad * 0.85, c_rad * 1.15),
                (cx_f - c_len * 0.10, c_rad * 0.92, c_rad * 1.20),
                (cx_f - c_len * 0.42, c_rad * 0.52, c_rad * 0.65),
                (cx_f - c_len * 0.65, 0.04, 0.05),
            ]
            c_r, c_u, c_c = [], [], []
            for fx_c, ryc, rzc in canoe_st:
                c_c.append(fr.pt(fx_c, sy * cy_f, cz_f))
                c_r.append([fr.pt(fx_c, sy * cy_f + math.cos(2.0 * math.pi * k / 10.0) * ryc,
                                  cz_f + math.sin(2.0 * math.pi * k / 10.0) * rzc) for k in range(10)])
                c_u.append([(0.72, 0.72)] * 10)
            cb.add_loft_welded(c_r, c_u, m_wing, smooth=True, close_loop=True, centers=c_c, cap_start=True, cap_end=True)

        # --------------------------------------------------------------
        # CFM56-5B HIGH-BYPASS TURBOFAN ENGINE NACELLE + CHROME LIP
        # + 24-BLADE FAN DISK + SPIRAL SPINNER + EXHAUST CONE + SWEPT PYLON
        # --------------------------------------------------------------
        ey = sy * 5.75
        ez = 1.78
        # Outer contoured barrel + rounded chrome intake lip + inner acoustic duct (24 segs!)
        # Stations along nacelle from inner fan plane -> lip front -> max barrel -> fan exit nozzle
        nac_outer = [
            # (fx, radius, u_frac)
            ( 5.42, 0.90, 0.00),  # front chrome lip inner throat
            ( 5.52, 0.98, 0.04),  # leading lip highlight
            ( 5.46, 1.05, 0.09),  # lip outer shoulder
            ( 5.05, 1.11, 0.22),  # forward cowling swell
            ( 4.10, 1.13, 0.46),  # max diameter fan cowl
            ( 3.05, 1.08, 0.72),  # thrust reverser sleeve
            ( 2.18, 0.95, 0.94),  # fan nozzle exit lip
            ( 2.08, 0.88, 1.00),  # inner fan exit edge
        ]
        n_eng = 24
        e_rings, e_uvs, e_ctrs = [], [], []
        cu0, cv0, cu1, cv1 = COWL_UV
        for fx_e, rad_e, uf in nac_outer:
            e_ctrs.append(fr.pt(fx_e, ey, ez))
            rp, ru = [], []
            for k in range(n_eng):
                ang = 2.0 * math.pi * k / n_eng
                # Real CFM56 has subtle flattened bottom ("hamster pouch") for ground clearance
                y_o = math.cos(ang) * rad_e
                z_o = math.sin(ang) * rad_e
                if z_o < -rad_e * 0.78:
                    z_o = -rad_e * 0.78 + (z_o + rad_e * 0.78) * 0.35
                rp.append(fr.pt(fx_e, ey + y_o, ez + z_o))
                # Keep DANGER arrow pointing forward & text upright on BOTH port and starboard sides
                v_cowl = cv0 + (cv1 - cv0) * (0.5 + 0.46 * math.sin(ang))
                u_cowl = cu0 + (cu1 - cu0) * (uf if sy < 0.0 else (1.0 - uf))
                ru.append((u_cowl, v_cowl))
            e_rings.append(rp)
            e_uvs.append(ru)
        cb.add_loft_welded(e_rings, e_uvs, m_wing, smooth=True, close_loop=True, centers=e_ctrs)

        # Gleaming polished chrome intake lip ring overlay right at the intake nose (fx=5.40..5.54)
        lip_st = [(5.36, 0.88), (5.48, 0.91), (5.54, 0.99), (5.47, 1.06), (5.34, 1.08)]
        l_r, l_u, l_c = [], [], []
        for fx_l, rl in lip_st:
            l_c.append(fr.pt(fx_l, ey, ez))
            l_r.append([fr.pt(fx_l, ey + math.cos(2.0 * math.pi * k / n_eng) * rl,
                              ez + math.sin(2.0 * math.pi * k / n_eng) * rl) for k in range(n_eng)])
            l_u.append([(0.5, 0.5)] * n_eng)
        cb.add_loft_welded(l_r, l_u, m_chr, smooth=True, close_loop=True, centers=l_c)

        # Recessed dark inner acoustic intake liner barrel (fx=5.38 -> 4.58)
        cb.add_smooth_cyl(fr.pt(4.56, ey, ez), fr.pt(5.38, ey, ez), 0.87, 0.88, n_eng, m_dk, cap0=False, cap1=False)
        # 24-blade titanium fan disk at fx=4.68 mapped radially to FAN_UV!
        cb.add_smooth_cyl(fr.pt(4.62, ey, ez), fr.pt(4.70, ey, ez), 0.87, 0.87, n_eng, m_wing,
                          uv_box=FAN_UV, cap0=False, cap1=True, radial_cap_uv=True)
        # Sculpted 3D black spinner cone protruding forward from fan hub with white spiral tip!
        cb.add_smooth_cyl(fr.pt(4.70, ey, ez), fr.pt(5.06, ey, ez), 0.24, 0.04, 16, m_dk, cap0=False, cap1=True)
        cb.add_smooth_cyl(fr.pt(5.04, ey, ez), fr.pt(5.11, ey, ez), 0.045, 0.012, 12, m_wht, cap0=False, cap1=True)

        # Rear dark-metallic core exhaust nozzle & central titanium exhaust plug (fx=2.12 -> 0.52)
        cb.add_smooth_cyl(fr.pt(1.22, ey, ez), fr.pt(2.18, ey, ez), 0.54, 0.72, 20, m_exh, cap0=True, cap1=False)
        cb.add_smooth_cyl(fr.pt(0.56, ey, ez), fr.pt(1.26, ey, ez), 0.08, 0.34, 16, m_chr, cap0=True, cap1=False)

        # Sculpted aerodynamic swept engine pylon fairing joining nacelle top to wing underside!
        pylon_st = [
            {"le": fr.pt(5.15, ey, ez + 1.06), "chord": 3.45, "thick_scale": 0.90, "thick_dir": fr.rt, "span_t": 0.0},
            {"le": fr.pt(3.85, ey, ez + 1.48), "chord": 3.95, "thick_scale": 0.85, "thick_dir": fr.rt, "span_t": 0.5},
            {"le": fr.pt(3.15, ey, ez + 1.82), "chord": 4.25, "thick_scale": 0.80, "thick_dir": fr.rt, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(fr, pylon_st, m_wing, uv_box=(0.54, 0.62, 0.80, 0.85), n_half=6, thickness=0.14, camber=0.0, cap_tip=False)

        # --------------------------------------------------------------
        # SWEPT NACA-AIRFOIL HORIZONTAL STABILIZERS (12.45 m SPAN)
        # --------------------------------------------------------------
        ht_st = [
            {"le": fr.pt(-13.65, sy * 0.55, 4.30), "chord": 3.55, "thick_scale": 0.95, "span_t": 0.0},
            {"le": fr.pt(-15.50, sy * 3.45, 4.58), "chord": 2.38, "thick_scale": 0.88, "span_t": 0.5},
            {"le": fr.pt(-17.15, sy * 6.22, 4.86), "chord": 1.25, "thick_scale": 0.82, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(fr, ht_st, m_wing, uv_box=WING_UV, n_half=7, thickness=0.105, camber=0.0, cap_tip=True)

    # ------------------------------------------------------------------
    # E. ICONIC SWEPT VERTICAL TAILFIN (11.76 m HEIGHT, SUNDAIR CRIMSON + SUN BURST!)
    # ------------------------------------------------------------------
    TAIL_UV = (0.008, 0.506, 0.492, 0.992)
    # Build vertical fin with custom UV mapping: u along chord (LE=u0 -> TE=u1), v along height (root=v0 -> tip=v1)
    vt_st = [
        ( -9.60, 5.10, 8.20, 0.11, 0.00),  # dorsal fin fillet root
        (-11.40, 5.75, 6.45, 0.11, 0.14),
        (-13.80, 8.40, 4.45, 0.10, 0.54),
        (-15.95, 11.45, 2.55, 0.09, 0.96),
        (-16.18, 11.76, 2.25, 0.08, 1.00),
    ]
    from craft_geom import naca_airfoil_pts
    vt_af = naca_airfoil_pts(n_half=8, thickness=1.0, camber=0.0)
    vt_rings, vt_uvs, vt_ctrs = [], [], []
    tu0, tv0, tu1, tv1 = TAIL_UV
    for x_le, z_h, ch, th_r, ht_t in vt_st:
        vt_ctrs.append(fr.pt(x_le - ch * 0.45, 0.0, z_h))
        rp, ru = [], []
        for xc, yc in vt_af:
            rp.append(fr.pt(x_le - xc * ch, yc * ch * th_r, z_h))
            # u: LE (xc=0) -> TE (xc=1); v: root (ht_t=0) -> tip (ht_t=1)
            ru.append((tu0 + (tu1 - tu0) * xc, tv0 + (tv1 - tv0) * ht_t))
        vt_rings.append(rp)
        vt_uvs.append(ru)
    cb.add_loft_welded(vt_rings, vt_uvs, m_wing, smooth=True, close_loop=True, centers=vt_ctrs, cap_end=True,
                       cap_end_uv=(0.25, 0.98))

    # ------------------------------------------------------------------
    # F. MUSEUM-GRADE TRICYCLE LANDING GEAR + OPEN GEAR DOORS + CHOCKS
    # ------------------------------------------------------------------
    HUB_UV = (0.506, 0.006, 0.994, 0.494)
    # 1. Nose Landing Gear (fx = +13.50, y = 0.0, tires resting flush on z = 0.0!)
    nx = 13.50
    nr = 0.39
    # Main upper oleo strut + gleaming chrome lower piston + scissor torque link + drag brace
    cb.add_smooth_cyl(fr.pt(nx, 0.0, 1.08), fr.pt(nx, 0.0, 2.38), 0.13, 0.15, 14, m_wht)
    cb.add_smooth_cyl(fr.pt(nx, 0.0, nr), fr.pt(nx, 0.0, 1.12), 0.095, 0.095, 14, m_chr)
    cb.add_smooth_cyl(fr.pt(nx, 0.0, 1.95), fr.pt(nx + 0.72, 0.0, 2.35), 0.05, 0.05, 8, m_met)
    # Scissor torque links aft of strut
    cb.add_smooth_cyl(fr.pt(nx - 0.12, 0.0, 1.15), fr.pt(nx - 0.30, 0.0, 0.82), 0.032, 0.032, 6, m_met)
    cb.add_smooth_cyl(fr.pt(nx - 0.30, 0.0, 0.82), fr.pt(nx - 0.10, 0.0, 0.50), 0.032, 0.032, 6, m_met)
    # Twin LED taxi/takeoff lamp cluster on front of nose strut
    cb.add_box_uv(fr, nx + 0.12, nx + 0.22, -0.18, 0.18, 1.24, 1.44, m_chr)
    # Axle & twin beveled nose tires
    cb.add_smooth_cyl(fr.pt(nx, -0.44, nr), fr.pt(nx, 0.44, nr), 0.075, 0.075, 10, m_met)
    for wy in (-0.30, 0.30):
        cb.add_beveled_wheel(fr.pt(nx, wy, nr), fr.rt, nr, 0.11, 20, m_gse, uv_hub=HUB_UV)
    # Open nose gear bay doors hanging on both sides of nose wheel well
    for sy in (-1.0, 1.0):
        cb.add_box_uv(fr, nx - 0.55, nx + 0.75, sy * 0.56, sy * 0.62, 1.48, 2.15, m_wht)
    # Yellow rubber nose-wheel chocks
    for cx_ch in (nx - 0.46, nx + 0.46):
        cb.add_box_uv(fr, cx_ch - 0.09, cx_ch + 0.09, -0.44, 0.44, 0.0, 0.16, m_yel)

    # 2. Twin Main Landing Gear Bogies (fx = -0.80, y = +/- 3.80 m, flush on z = 0.0!)
    mx = -0.80
    mr = 0.56
    for sy in (-1.0, 1.0):
        my = sy * 3.80
        # Heavy main shock strut + chrome lower piston + diagonal side-stay strut bracing into fuselage!
        cb.add_smooth_cyl(fr.pt(mx, my, 1.32), fr.pt(mx, my, 2.75), 0.16, 0.19, 14, m_wht)
        cb.add_smooth_cyl(fr.pt(mx, my, mr), fr.pt(mx, my, 1.38), 0.12, 0.12, 14, m_chr)
        cb.add_smooth_cyl(fr.pt(mx, my, 1.42), fr.pt(mx, sy * 1.95, 2.38), 0.075, 0.085, 10, m_wht)
        # Torque link + hydraulic brake lines
        cb.add_smooth_cyl(fr.pt(mx - 0.16, my, 1.36), fr.pt(mx - 0.38, my, 0.96), 0.04, 0.04, 6, m_met)
        cb.add_smooth_cyl(fr.pt(mx - 0.38, my, 0.96), fr.pt(mx - 0.14, my, 0.60), 0.04, 0.04, 6, m_met)
        # Heavy axle + twin wide beveled main tires
        cb.add_smooth_cyl(fr.pt(mx, my - 0.66, mr), fr.pt(mx, my + 0.66, mr), 0.11, 0.11, 12, m_met)
        for wy in (-0.46, 0.46):
            cb.add_beveled_wheel(fr.pt(mx, my + wy, mr), fr.rt, mr, 0.18, 22, m_gse, uv_hub=HUB_UV)
        # Main gear strut fairing door mounted outboard on strut
        cb.add_box_uv(fr, mx - 0.42, mx + 0.42, my + sy * 0.22, my + sy * 0.28, 1.25, 2.65, m_wht)
        # Yellow wheel chocks
        for cx_ch in (mx - 0.64, mx + 0.64):
            cb.add_box_uv(fr, cx_ch - 0.10, cx_ch + 0.10, my - 0.68, my + 0.68, 0.0, 0.20, m_yel)

    # ------------------------------------------------------------------
    # G. GROUND SUPPORT EQUIPMENT (GSE):
    #    1. Self-Propelled Passenger Boarding Airstairs docked cleanly to Door L1!
    #    2. Yellow Schopf F59 Pushback Tug + Towbar coupled to Nose Gear!
    #    3. Orange/White Apron Safety Cones!
    # ------------------------------------------------------------------
    PANEL_UV = (0.008, 0.508, 0.492, 0.992)
    TREAD_UV = (0.508, 0.508, 0.992, 0.992)
    TUG_UV = (0.008, 0.008, 0.492, 0.492)

    # 1. Passenger Airstairs on PORT side (-rt) aligned perpendicularly to Door L1 (fx = +12.1)!
    #    Platform sits at y = -2.12..-3.55 m, z = 3.32 m; stairs descend outward to y = -7.85 m, z = 0.25 m!
    st_x = 12.10
    # Chassis base & engine/cab truck bed
    cb.add_box_uv(fr, st_x - 1.15, st_x + 1.15, -7.80, -2.55, 0.48, 1.18, m_gse, uv_box=(0.01, 0.51, 0.49, 0.58))
    # Forward compact driver cab on right/front of stair truck
    cb.add_box_uv(fr, st_x + 0.35, st_x + 1.25, -4.45, -2.75, 1.18, 2.15, m_wht)
    cb.add_box_uv(fr, st_x + 0.42, st_x + 1.26, -4.35, -2.85, 1.52, 2.04, m_gl)
    # 4 Chassis wheels resting flush on z = 0
    for wx_s in (st_x - 0.92, st_x + 0.92):
        for wy_s in (-7.05, -3.35):
            cb.add_beveled_wheel(fr.pt(wx_s, wy_s, 0.34), fr.fwd, 0.34, 0.12, 16, m_gse, uv_hub=HUB_UV)
    # Top boarding landing platform + dark rubber aircraft bumper kissing Door L1 with ZERO clip!
    cb.add_box_uv(fr, st_x - 0.96, st_x + 0.96, -3.55, -2.06, 3.16, 3.36, m_gse, uv_box=TREAD_UV)
    cb.add_box_uv(fr, st_x - 0.98, st_x + 0.98, -2.10, -2.00, 3.18, 3.55, m_dk)  # protective rubber bumper
    # Vertical hydraulic support struts under top platform
    for sx_p in (st_x - 0.85, st_x + 0.85):
        cb.add_smooth_cyl(fr.pt(sx_p, -2.85, 1.15), fr.pt(sx_p, -2.85, 3.18), 0.08, 0.07, 8, m_met)
    # 15 Individual metallic diamond-plate steps climbing cleanly from y=-7.70 (z=0.22) -> y=-3.55 (z=3.18)
    n_steps = 15
    for si in range(n_steps):
        t0 = si / n_steps
        t1 = (si + 1) / n_steps
        y_a = -7.75 + t0 * 4.20
        y_b = -7.75 + t1 * 4.20
        z_s = 0.20 + t1 * 2.98
        cb.add_box_uv(fr, st_x - 0.86, st_x + 0.86, y_a, y_b + 0.04, z_s - 0.07, z_s, m_gse, uv_box=TREAD_UV)
    # Iconic sloped white/crimson/gold "KASSEL AIRPORT * KSF" side skirt panels on BOTH stair flanks!
    for s_side, sx_w in [(-1.0, st_x - 0.92), (1.0, st_x + 0.92)]:
        # Sloped side enclosure quad along stair stringer
        q0 = fr.pt(sx_w, -7.75, 0.45)
        q1 = fr.pt(sx_w, -3.55, 2.35)
        q2 = fr.pt(sx_w, -3.55, 4.32)
        q3 = fr.pt(sx_w, -7.75, 1.48)
        out_n = fr.fwd * s_side
        # On +fwd face (s_side > 0), y=-3.55 is left and y=-7.75 is right -> swap U so text reads left-to-right!
        if s_side > 0.0:
            p_uvs = [(PANEL_UV[2], PANEL_UV[1]), (PANEL_UV[0], PANEL_UV[1]),
                     (PANEL_UV[0], PANEL_UV[3]), (PANEL_UV[2], PANEL_UV[3])]
        else:
            p_uvs = [(PANEL_UV[0], PANEL_UV[1]), (PANEL_UV[2], PANEL_UV[1]),
                     (PANEL_UV[2], PANEL_UV[3]), (PANEL_UV[0], PANEL_UV[3])]
        cb.add_quad_outward(q0, q1, q2, q3, out_n, p_uvs, m_gse)
        cb.add_quad_outward(q0, q3, q2, q1, -out_n,
                            [(0.02, 0.72), (0.02, 0.82), (0.48, 0.82), (0.48, 0.72)], m_wht)
        # Tubular galvanized steel handrails along climb & around upper platform
        cb.add_smooth_cyl(fr.pt(sx_w, -7.75, 1.50), fr.pt(sx_w, -3.55, 4.35), 0.032, 0.032, 6, m_chr)
        cb.add_smooth_cyl(fr.pt(sx_w, -3.55, 4.35), fr.pt(sx_w, -2.06, 4.35), 0.032, 0.032, 6, m_chr)
        cb.add_smooth_cyl(fr.pt(sx_w, -2.06, 3.36), fr.pt(sx_w, -2.06, 4.35), 0.030, 0.030, 6, m_chr)
        cb.add_smooth_cyl(fr.pt(sx_w, -3.55, 3.36), fr.pt(sx_w, -3.55, 4.35), 0.030, 0.030, 6, m_chr)

    # 2. Yellow Schopf F59 Airport Pushback Tug ahead of Nose Gear (fx = +20.2..24.6 m) + Steel Towbar!
    tx0, tx1 = 20.30, 24.75
    # Low-profile heavy steel ballast body in weathered safety yellow + black/yellow chevron bumpers!
    cb.add_box_uv(fr, tx0, tx1, -1.26, 1.26, 0.34, 1.18, m_gse, uv_box=TUG_UV)
    # Recessed glazed low-profile operator cab on tug center-aft
    cb.add_box_uv(fr, tx0 + 0.65, tx0 + 2.45, -0.96, 0.96, 1.18, 1.88, m_yel)
    cb.add_box_uv(fr, tx0 + 0.62, tx0 + 2.48, -0.88, 0.88, 1.32, 1.80, m_gl)
    cb.add_box_uv(fr, tx0 + 0.58, tx0 + 2.52, -1.00, 1.00, 1.86, 1.94, m_dk)
    # Amber rotating safety beacon on cab roof
    cb.add_smooth_cyl(fr.pt(tx0 + 1.55, 0.0, 1.94), fr.pt(tx0 + 1.55, 0.0, 2.16), 0.09, 0.08, 10, m_org)
    # 4 heavy wide pushback tractor tires
    for wx_t in (tx0 + 0.88, tx1 - 0.88):
        for wy_t in (-1.14, 1.14):
            cb.add_beveled_wheel(fr.pt(wx_t, wy_t, 0.44), fr.rt, 0.44, 0.22, 18, m_gse, uv_hub=HUB_UV)
    # Long yellow/steel Aircraft Towbar stretching cleanly from tug hitch (20.30) to A320 nose gear (13.78)!
    cb.add_smooth_cyl(fr.pt(13.82, 0.0, 0.46), fr.pt(20.32, 0.0, 0.56), 0.072, 0.078, 10, m_yel)
    cb.add_box_uv(fr, 13.52, 13.92, -0.18, 0.18, 0.34, 0.56, m_dk)  # towbar clevis head on nose gear
    # Small dolly wheels mid-towbar
    for wy_tb in (-0.30, 0.30):
        cb.add_beveled_wheel(fr.pt(16.80, wy_tb, 0.18), fr.rt, 0.18, 0.05, 12, m_gse, uv_hub=HUB_UV)

    # 3. 6 Apron Safety Cones (orange + reflective white collar) around engines, wingtips & nose!
    cone_pts = [
        ( 6.60, -5.75), ( 6.60,  5.75),
        (-3.60, -17.40), (-3.60, 17.40),
        (18.90, -2.40), (18.90,  2.40),
    ]
    for cx_k, cy_k in cone_pts:
        cb.add_box_uv(fr, cx_k - 0.20, cx_k + 0.20, cy_k - 0.20, cy_k + 0.20, 0.0, 0.04, m_dk)
        cb.add_smooth_cyl(fr.pt(cx_k, cy_k, 0.04), fr.pt(cx_k, cy_k, 0.68), 0.15, 0.032, 10, m_org)
        cb.add_smooth_cyl(fr.pt(cx_k, cy_k, 0.34), fr.pt(cx_k, cy_k, 0.48), 0.098, 0.072, 10, m_wht, cap0=False, cap1=False)


# ==============================================================================
# 2. SLEEK CESSNA CITATION XLS+ BUSINESS JET (D-CKSF) + INTEGRATED AIRSTAIR DOOR
# ==============================================================================
def add_hero_citation_xls(cb: CraftBuilder, org: Vector, heading_deg: float, M: dict):
    """
    Builds a sleek 16.8 m Cessna Citation XLS+ executive business jet (D-CKSF)
    with smooth sculpted fuselage, curved windshield, swept wings + winglets,
    twin rear-fuselage PW545C turbofans, swept T-tail, tricycle gear & deployed cabin airstairs!
    """
    fr = CraftFrame(org, heading_deg)
    m_bj = M["BizJet_Fuse"]
    m_wing = M["A320_Wing"]
    m_gse = M["A320_GSE"]
    m_chr = M["Craft_Chrome"]
    m_met = M["Craft_Metal"]
    m_exh = M["Craft_Exhaust"]
    m_dk = M["Craft_Dark"]
    m_gl = M["Craft_Glass"]
    m_wht = M["Craft_White"]
    m_nav = M["Craft_Navy"]
    m_nred = M["Craft_NavRed"]
    m_ngrn = M["Craft_NavGrn"]

    # A. Smooth 24-segment Sculpted Executive Fuselage (fx = +8.6 nose -> -8.6 tailcone)
    bj_st = [
        ( 8.60, 1.56, 0.03, 0.03),
        ( 8.35, 1.58, 0.26, 0.24),
        ( 7.75, 1.66, 0.56, 0.52),
        ( 6.95, 1.78, 0.80, 0.78),
        ( 6.00, 1.94, 0.94, 0.96),
        ( 4.80, 2.02, 0.98, 1.02),
        ( 2.00, 2.02, 0.98, 1.02),
        (-1.80, 2.02, 0.98, 1.02),
        (-3.60, 2.04, 0.92, 0.95),
        (-5.40, 2.12, 0.74, 0.76),
        (-7.10, 2.22, 0.46, 0.48),
        (-8.35, 2.30, 0.20, 0.22),
        (-8.60, 2.32, 0.08, 0.09),
    ]
    n_side = 12
    for sy, is_stbd in [(-1.0, False), (1.0, True)]:
        r_pts, r_uvs, ctrs = [], [], []
        for fx, zc, rw, rh in bj_st:
            ctrs.append(fr.pt(fx, 0.0, zc))
            u = (8.60 - fx) / 17.20
            if is_stbd:
                u = 1.0 - u
            u = max(0.002, min(0.998, u))
            rp, ru = [], []
            for k in range(n_side + 1):
                ang = math.radians(-90.0 + 180.0 * (k / n_side))
                rp.append(fr.pt(fx, sy * math.cos(ang) * rw, zc + math.sin(ang) * rh))
                v_base = 0.0 if is_stbd else 0.5
                ru.append((u, v_base + 0.004 + 0.492 * (k / n_side)))
            r_pts.append(rp)
            r_uvs.append(ru)
        cb.add_loft_welded(r_pts, r_uvs, m_bj, smooth=True, close_loop=False, centers=ctrs)

    # B. Curved Wrap-Around 2-Pane Executive Cockpit Windshield computed directly on outer nose skin!
    def _bj_skin_pt(fx_q, sy_q, deg_q, extra=0.0):
        for idx_s in range(len(bj_st) - 1):
            xA, zA, rwA, rhA = bj_st[idx_s]
            xB, zB, rwB, rhB = bj_st[idx_s + 1]
            if xA >= fx_q >= xB:
                t = (xA - fx_q) / max(1e-6, (xA - xB))
                zc = zA + (zB - zA) * t
                rw = rwA + (rwB - rwA) * t
                rh = rhA + (rhB - rhA) * t
                ang = math.radians(deg_q)
                out_dir = (fr.rt * (sy_q * math.cos(ang)) + fr.up * math.sin(ang) + fr.fwd * 0.35).normalized()
                return fr.pt(fx_q, sy_q * math.cos(ang) * rw, zc + math.sin(ang) * rh) + out_dir * extra
        return fr.pt(fx_q, 0.0, 2.4)

    ws_cols = [
        (7.55, 84.0, 6.65, 84.0),
        (7.05, 46.0, 6.28, 58.0),
        (6.42, 22.0, 5.88, 42.0),
        (5.78, 22.0, 5.56, 40.0),
    ]
    for sy in (-1.0, 1.0):
        for pi in range(3):
            fxb0, db0, fxt0, dt0 = ws_cols[pi]
            fxb1, db1, fxt1, dt1 = ws_cols[pi + 1]
            p0 = _bj_skin_pt(fxb0, sy, db0, extra=0.028)
            p1 = _bj_skin_pt(fxb1, sy, db1, extra=0.028)
            p2 = _bj_skin_pt(fxt1, sy, dt1, extra=0.028)
            p3 = _bj_skin_pt(fxt0, sy, dt0, extra=0.028)
            oh = ((p0 + p1 + p2 + p3) * 0.25 - fr.pt(6.1, 0.0, 1.85)).normalized()
            cb.add_quad_outward(p0, p1, p2, p3, oh, [(0, 0), (1, 0), (1, 1), (0, 1)], m_dk)
            c_p = (p0 + p1 + p2 + p3) * 0.25
            cb.add_quad_outward(c_p.lerp(p0, 0.85) + oh * 0.018, c_p.lerp(p1, 0.85) + oh * 0.018,
                                c_p.lerp(p2, 0.85) + oh * 0.018, c_p.lerp(p3, 0.85) + oh * 0.018,
                                oh, [(0, 0), (1, 0), (1, 1), (0, 1)], m_gl)

    # C. Swept NACA-Airfoil Wings (17.2 m span) + Curved Navy Winglets + Rear PW545C Turbofans + T-Tail!
    WING_UV = (0.506, 0.506, 0.994, 0.994)
    FAN_UV = (0.008, 0.008, 0.492, 0.492)
    HUB_UV = (0.506, 0.006, 0.994, 0.494)

    for sy in (-1.0, 1.0):
        w_st = [
            {"le": fr.pt( 1.95, sy * 0.85, 1.24), "chord": 3.45, "thick_scale": 1.05, "span_t": 0.0},
            {"le": fr.pt( 0.40, sy * 4.40, 1.48), "chord": 2.20, "thick_scale": 0.96, "span_t": 0.46},
            {"le": fr.pt(-1.25, sy * 8.15, 1.74), "chord": 1.12, "thick_scale": 0.86, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(fr, w_st, m_wing, uv_box=WING_UV, n_half=8, thickness=0.115, camber=0.018, cap_tip=False)
        # Sleek canted navy winglet
        wl_st = []
        for si in range(5):
            t = si / 4.0
            cant = math.radians(72.0 * (t ** 0.75))
            wl_st.append({
                "le": fr.pt(-1.25 - 0.82 * t, sy * (8.15 + 0.52 * t), 1.74 + 1.18 * (t ** 1.15)),
                "chord": 1.12 * (1.0 - 0.52 * t),
                "thick_scale": 0.80,
                "thick_dir": (fr.up * math.cos(cant) - fr.rt * (sy * math.sin(cant))).normalized(),
                "span_t": t,
            })
        cb.add_airfoil_wing(fr, wl_st, m_nav, uv_box=(0, 0, 1, 1), n_half=6, thickness=0.09, camber=0.0, cap_tip=True)
        cb.add_smooth_cyl(fr.pt(-1.24, sy * 8.18, 1.76), fr.pt(-1.38, sy * 8.22, 1.79), 0.045, 0.035, 8, m_nred if sy < 0 else m_ngrn)

        # Twin Rear-Fuselage Turbofan Nacelles (PW545C) mounted on swept horizontal pylons!
        ey, ez = sy * 1.42, 2.38
        nac_st = [(-3.28, 0.42), (-3.18, 0.47), (-3.75, 0.52), (-4.95, 0.51), (-5.95, 0.42), (-6.28, 0.34)]
        er, eu, ec = [], [], []
        for fx_e, re in nac_st:
            ec.append(fr.pt(fx_e, ey, ez))
            er.append([fr.pt(fx_e, ey + math.cos(2.0 * math.pi * k / 18.0) * re,
                             ez + math.sin(2.0 * math.pi * k / 18.0) * re) for k in range(18)])
            eu.append([(0.5, 0.5)] * 18)
        cb.add_loft_welded(er, eu, m_wht, smooth=True, close_loop=True, centers=ec)
        # Chrome intake lip, recessed fan disk + spinner & dark exhaust nozzle
        cb.add_smooth_cyl(fr.pt(-3.36, ey, ez), fr.pt(-3.16, ey, ez), 0.41, 0.46, 18, m_chr, cap0=False, cap1=False)
        cb.add_smooth_cyl(fr.pt(-3.75, ey, ez), fr.pt(-3.34, ey, ez), 0.40, 0.41, 18, m_dk, cap0=False, cap1=False)
        cb.add_smooth_cyl(fr.pt(-3.72, ey, ez), fr.pt(-3.66, ey, ez), 0.40, 0.40, 18, m_wing, uv_box=FAN_UV, cap0=False, cap1=True, radial_cap_uv=True)
        cb.add_smooth_cyl(fr.pt(-3.66, ey, ez), fr.pt(-3.46, ey, ez), 0.12, 0.02, 12, m_dk, cap0=False, cap1=True)
        cb.add_smooth_cyl(fr.pt(-6.62, ey, ez), fr.pt(-6.18, ey, ez), 0.24, 0.33, 14, m_exh, cap0=True, cap1=False)
        # Swept fuselage-to-engine pylon
        cb.add_box_uv(fr, -5.45, -3.75, min(sy * 0.65, sy * 1.15), max(sy * 0.65, sy * 1.15), 2.26, 2.48, m_nav)

        # High Swept T-Tail Horizontal Stabilizer (span 6.4 m at z = 5.42 m!)
        ht_st = [
            {"le": fr.pt(-7.35, sy * 0.14, 5.40), "chord": 1.65, "thick_scale": 0.92, "span_t": 0.0},
            {"le": fr.pt(-8.65, sy * 3.18, 5.48), "chord": 0.85, "thick_scale": 0.82, "span_t": 1.0},
        ]
        cb.add_airfoil_wing(fr, ht_st, m_wht, uv_box=(0, 0, 1, 1), n_half=6, thickness=0.095, camber=0.0, cap_tip=True)

    # Swept Navy Vertical Tailfin + Aerodynamic T-Tail Bullet Fairing!
    vt_st = [
        {"le": fr.pt(-4.70, 0.0, 2.75), "chord": 3.45, "thick_scale": 0.95, "thick_dir": fr.rt, "span_t": 0.0},
        {"le": fr.pt(-6.35, 0.0, 4.15), "chord": 2.35, "thick_scale": 0.90, "thick_dir": fr.rt, "span_t": 0.5},
        {"le": fr.pt(-7.45, 0.0, 5.52), "chord": 1.65, "thick_scale": 0.85, "thick_dir": fr.rt, "span_t": 1.0},
    ]
    cb.add_airfoil_wing(fr, vt_st, m_nav, uv_box=(0, 0, 1, 1), n_half=7, thickness=0.095, camber=0.0, cap_tip=True)
    cb.add_smooth_cyl(fr.pt(-8.95, 0.0, 5.46), fr.pt(-6.95, 0.0, 5.44), 0.10, 0.22, 12, m_wht)

    # D. Tricycle Landing Gear (flush on z=0) + Deployed Port Integrated Cabin Airstair Door!
    # Nose gear (fx = +6.25, y = 0)
    cb.add_smooth_cyl(fr.pt(6.25, 0.0, 0.56), fr.pt(6.25, 0.0, 1.38), 0.075, 0.085, 10, m_wht)
    cb.add_smooth_cyl(fr.pt(6.25, 0.0, 0.24), fr.pt(6.25, 0.0, 0.60), 0.055, 0.055, 10, m_chr)
    cb.add_beveled_wheel(fr.pt(6.25, 0.0, 0.24), fr.rt, 0.24, 0.09, 16, m_gse, uv_hub=HUB_UV)
    # Main gear (fx = -0.65, y = +/- 2.35)
    for sy in (-1.0, 1.0):
        my = sy * 2.35
        cb.add_smooth_cyl(fr.pt(-0.65, my, 0.68), fr.pt(-0.65, my, 1.46), 0.09, 0.10, 10, m_wht)
        cb.add_smooth_cyl(fr.pt(-0.65, my, 0.34), fr.pt(-0.65, my, 0.72), 0.068, 0.068, 10, m_chr)
        for wy in (-0.22, 0.22):
            cb.add_beveled_wheel(fr.pt(-0.65, my + wy, 0.34), fr.rt, 0.34, 0.11, 18, m_gse, uv_hub=HUB_UV)
        cb.add_box_uv(fr, -0.95, -0.35, my + sy * 0.12, my + sy * 0.16, 0.65, 1.40, m_wht)

    # Deployed Port-Side Integrated Airstair Door at fx = +4.50 (reaches down cleanly to z = 0.04 m!)
    for si in range(5):
        t = si / 4.0
        y_st = -1.00 - t * 1.18
        z_st = 1.24 - t * 1.12
        cb.add_box_uv(fr, 4.18, 4.82, y_st - 0.18, y_st + 0.08, z_st - 0.05, z_st, m_met)
    for sx_h in (4.16, 4.84):
        cb.add_smooth_cyl(fr.pt(sx_h, -0.95, 1.32), fr.pt(sx_h, -2.26, 0.06), 0.03, 0.03, 6, m_wht)
        cb.add_smooth_cyl(fr.pt(sx_h, -0.95, 2.02), fr.pt(sx_h, -2.26, 0.86), 0.022, 0.022, 6, m_chr)
        cb.add_smooth_cyl(fr.pt(sx_h, -2.26, 0.06), fr.pt(sx_h, -2.26, 0.86), 0.022, 0.022, 6, m_chr)
