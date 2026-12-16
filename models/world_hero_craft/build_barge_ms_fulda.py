#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AAA Museum-Grade 52 m German Inland River Cargo Barge ("MS FULDA * KASSEL")
Standalone Landmark Builder -> docs/game_assets/landmarks/kassel_barge_ms_fulda.glb

Exact Hafen Kassel Fulda river berth coordinates from build_kassel_wave15.py:
  - Quay center: (8155.0, -7254.0), heading 14.0 deg (qu = ENE along quay, qv = NNW riverward)
  - Fulda water level: WATER_Y = 133.40 m (exact groundY at berth = 133.40 m!)
  - Barge center: (8139.985, -7289.420), yawDeg = 14.0 deg, yOffset = 0.0
  - Positioned directly under the Hafen Kassel portal gantry crane hook with clearance off quay!

Built with genuine Poly Haven PBR maps (ph_bridge_steel, rusty_metal_02, corrugated_iron,
ph_metal, gravel_road), baseline JPEG textures (0 SOF2, 0 WebP, 0 Draco, <= 3.45 MiB),
and strictly English/German comments/strings (0 Cyrillic).
"""

import os
import sys
import math
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from craft_geom import (
    CraftFrame,
    CraftBuilder,
    make_pbr_image_mat,
    make_pbr_solid_mat,
    export_craft_glb,
    verify_glb_quality,
)

TEX_DIR = os.path.join(BASE_DIR, "textures")
EXP_DIR = os.path.join(BASE_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"


def add_iso_container_20ft(cb: CraftBuilder, fr: CraftFrame, cx: float, cy: float, z_bot: float,
                           quad_uv, m_cont: int, m_galv: int, m_dk: int, length=6.06, width=2.44, height=2.59):
    """Detailed 20-ft ISO shipping container with corrugated ribs, corner castings & 4 vertical door locking bars."""
    u0, v0, u1, v1 = quad_uv
    hx, hy = length * 0.5, width * 0.5
    # Main container box mapped cleanly to the container livery quadrant
    # End doors ("front"/"back") use clean corrugated steel band below logo so text never mirrors on doors!
    end_uv = (u0 + 0.10 * (u1 - u0), v0 + 0.06 * (v1 - v0), u1 - 0.10 * (u1 - u0), v0 + 0.34 * (v1 - v0))
    face_uvs = {
        "left":  (u0, v0, u1, v1),
        "right": (u0, v0, u1, v1),
        "front": end_uv,
        "back":  end_uv,
        "top":   (u0 + 0.05 * (u1 - u0), v0 + 0.72 * (v1 - v0), u1 - 0.05 * (u1 - u0), v1 - 0.06 * (v1 - v0)),
    }
    cb.add_box_uv(fr, cx - hx, cx + hx, cy - hy, cy + hy, z_bot, z_bot + height, m_cont,
                  uv_box=quad_uv, face_uvs=face_uvs, skip_faces=("bottom",))
    # 8 Steel ISO corner castings protruding subtly at corners
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (0.0, height - 0.18):
                cb.add_box_uv(fr,
                              cx + sx * (hx - 0.09) - 0.11, cx + sx * (hx - 0.09) + 0.11,
                              cy + sy * (hy - 0.09) - 0.11, cy + sy * (hy - 0.09) + 0.11,
                              z_bot + sz, z_bot + sz + 0.18, m_dk)
    # 4 Galvanized vertical end-door locking bars on aft end (-hx)
    for by_off in (-0.84, -0.32, 0.32, 0.84):
        cb.add_smooth_cyl(fr.pt(cx - hx - 0.035, cy + by_off, z_bot + 0.16),
                          fr.pt(cx - hx - 0.035, cy + by_off, z_bot + height - 0.16),
                          0.024, 0.024, 6, m_galv)


def add_lifebuoy(cb: CraftBuilder, center: Vector, normal: Vector, up_vec: Vector,
                 r_major: float, r_minor: float, m_org: int, m_wht: int):
    """3D toroidal orange/white marine lifebuoy ring mounted on cabin or railing."""
    n = normal.normalized()
    u = up_vec.normalized()
    v = n.cross(u).normalized()
    u = v.cross(n).normalized()
    n_maj, n_min = 16, 8
    for i in range(n_maj):
        a0 = 2.0 * math.pi * i / n_maj
        a1 = 2.0 * math.pi * (i + 1) / n_maj
        # 4 crisp white reflective bands around orange ring
        is_wht = (i % 4 == 0)
        mat = m_wht if is_wht else m_org
        c0 = center + (u * math.cos(a0) + v * math.sin(a0)) * r_major
        c1 = center + (u * math.cos(a1) + v * math.sin(a1)) * r_major
        rad0 = (u * math.cos(a0) + v * math.sin(a0))
        rad1 = (u * math.cos(a1) + v * math.sin(a1))
        r0, r1 = [], []
        for j in range(n_min):
            b = 2.0 * math.pi * j / n_min
            r0.append(c0 + rad0 * (math.cos(b) * r_minor) + n * (math.sin(b) * r_minor))
            r1.append(c1 + rad1 * (math.cos(b) * r_minor) + n * (math.sin(b) * r_minor))
        cb.add_loft_welded([r0, r1], [[(0.5, 0.5)] * n_min, [(0.5, 0.5)] * n_min],
                           mat, smooth=True, close_loop=True, centers=[c0, c1])


def build_ms_fulda_barge():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t = lambda fn: os.path.join(TEX_DIR, fn)

    mats = [
        make_pbr_image_mat("Barge_HullSteel", t("barge_hull_steel_diff.jpg"),
                           nor_path=t("barge_hull_steel_nor.jpg"),
                           rough_path=t("barge_hull_steel_rough.jpg"),
                           roughness=0.62, metallic=0.38, spec=0.45, normal_strength=0.95),
        make_pbr_image_mat("Barge_Containers", t("barge_containers_atlas.jpg"),
                           nor_path=t("barge_containers_nor.jpg"),
                           roughness=0.58, metallic=0.28, spec=0.42, normal_strength=1.15),
        make_pbr_image_mat("Barge_Wheelhouse", t("barge_wheelhouse_details.jpg"),
                           roughness=0.42, metallic=0.14, spec=0.52),
        make_pbr_solid_mat("Barge_MarineWhite", (0.92, 0.93, 0.94), roughness=0.34, metallic=0.08, spec=0.55),
        make_pbr_solid_mat("Barge_DarkSteel",   (0.14, 0.16, 0.19), roughness=0.52, metallic=0.56, spec=0.42),
        make_pbr_solid_mat("Barge_GalvSteel",   (0.62, 0.65, 0.68), roughness=0.36, metallic=0.78, spec=0.56),
        make_pbr_solid_mat("Barge_Rubber",      (0.08, 0.08, 0.09), roughness=0.82, metallic=0.04, spec=0.22),
        make_pbr_solid_mat("Barge_Glass",       (0.06, 0.14, 0.20), roughness=0.08, metallic=0.15, spec=0.90, alpha=0.58),
        make_pbr_solid_mat("Barge_HelmWood",    (0.42, 0.24, 0.11), roughness=0.48, metallic=0.04, spec=0.42),
        make_pbr_solid_mat("Barge_Brass",       (0.80, 0.64, 0.24), roughness=0.28, metallic=0.88, spec=0.72),
        make_pbr_solid_mat("Barge_RescueOrg",   (0.92, 0.28, 0.06), roughness=0.36, metallic=0.06, spec=0.48, double_sided=True),
        make_pbr_solid_mat("Barge_NavRed",      (0.92, 0.08, 0.08), roughness=0.18, metallic=0.0, spec=0.75,
                           emission=(0.95, 0.10, 0.08), emission_strength=1.2),
        make_pbr_solid_mat("Barge_NavGrn",      (0.08, 0.86, 0.24), roughness=0.18, metallic=0.0, spec=0.75,
                           emission=(0.10, 0.92, 0.26), emission_strength=1.2),
        make_pbr_solid_mat("Barge_Rope",        (0.68, 0.60, 0.44), roughness=0.88, metallic=0.0, spec=0.18),
    ]
    (M_HULL, M_CONT, M_WH, M_WHITE, M_DARK, M_GALV, M_RUB, M_GLASS,
     M_WOOD, M_BRASS, M_ORG, M_NRED, M_NGRN, M_ROPE) = range(len(mats))

    cb = CraftBuilder()
    # Local origin z=0.0 is the EXACT Fulda waterline (133.40 m)!
    # +X = Bow, +Y = Starboard (quay side when yawDeg=14), -Y = Port (river side)
    fr = CraftFrame(Vector((0.0, 0.0, 0.0)), heading_deg=0.0)

    # ------------------------------------------------------------------
    # 1. SMOOTHLY FLARED 52 m WELDED STEEL HULL (GMS / Johann-Welker Class)
    #    Draft z = -1.65 m -> Freeboard z = +1.95 m midship -> +2.68 m bow sheer!
    # ------------------------------------------------------------------
    # Stations: (fx, half_beam_bot, half_beam_wl, half_beam_top, z_bot, z_top)
    hull_st = [
        ( 26.20, 0.12, 0.18, 0.40, -0.35, 2.74),  # Sharp raked stem prow
        ( 25.20, 0.72, 1.35, 1.88, -1.15, 2.66),
        ( 23.40, 1.85, 2.68, 3.22, -1.55, 2.52),
        ( 20.80, 3.08, 3.72, 4.08, -1.65, 2.34),
        ( 17.50, 3.88, 4.26, 4.40, -1.65, 2.12),
        ( 12.00, 4.02, 4.38, 4.42, -1.65, 1.98),
        (  0.00, 4.02, 4.38, 4.42, -1.65, 1.96),
        (-12.00, 4.02, 4.38, 4.42, -1.65, 1.98),
        (-17.50, 3.82, 4.22, 4.36, -1.65, 2.06),
        (-21.20, 2.95, 3.68, 4.06, -1.48, 2.16),
        (-24.20, 1.85, 2.75, 3.45, -1.05, 2.24),
        (-25.90, 1.15, 1.95, 2.85, -0.62, 2.28),  # Classic European transom stern
    ]

    # Build BOTH sides cleanly with mirror-free hull plate UV mapping (top half of barge_hull_steel_diff.jpg!)
    # v_hull: 0.505 (keel / oxide-red bottom) -> 0.670 (waterline z=0) -> 0.995 (white gunwale top!)
    for side_s in (-1.0, 1.0):
        r_pts, r_uvs, ctrs = [], [], []
        for fx, hb_b, hb_w, hb_t, zb, zt in hull_st:
            ctrs.append(fr.pt(fx, 0.0, 0.5 * (zb + zt)))
            u = (26.20 - fx) / 52.10 if side_s < 0 else (fx + 25.90) / 52.10
            u = max(0.004, min(0.996, u))
            # 7 cross-section points from keel centerline -> rounded bilge chine -> flared gunwale top
            prof = [
                (0.0,          zb,                   0.504),
                (hb_b * 0.72,  zb,                   0.525),
                (hb_b,         zb + 0.24,            0.575),
                (hb_w,         0.0,                  0.668),  # Exact waterline z=0!
                (hb_w * 0.5 + hb_t * 0.5, zt * 0.52, 0.815),
                (hb_t,         zt - 0.14,            0.950),
                (hb_t,         zt,                   0.994),
            ]
            r_pts.append([fr.pt(fx, side_s * py, pz) for py, pz, _ in prof])
            r_uvs.append([(u, pv) for _, _, pv in prof])
        cb.add_loft_welded(r_pts, r_uvs, M_HULL, smooth=True, close_loop=False, centers=ctrs)

    # Close stern transom & bow stem smoothly
    st_last = hull_st[-1]
    cb.add_quad_outward(fr.pt(st_last[0], -st_last[3], st_last[5]),
                        fr.pt(st_last[0],  st_last[3], st_last[5]),
                        fr.pt(st_last[0],  st_last[1], st_last[4]),
                        fr.pt(st_last[0], -st_last[1], st_last[4]),
                        -fr.fwd, [(0.52, 0.01), (0.98, 0.01), (0.98, 0.08), (0.52, 0.08)], M_HULL)
    st_first = hull_st[0]
    cb.add_quad_outward(fr.pt(st_first[0], -st_first[3], st_first[5]),
                        fr.pt(st_first[0],  st_first[3], st_first[5]),
                        fr.pt(st_first[0],  st_first[1], st_first[4]),
                        fr.pt(st_first[0], -st_first[1], st_first[4]),
                        fr.fwd, [(0.02, 0.95), (0.08, 0.95), (0.08, 0.52), (0.02, 0.52)], M_HULL)

    # Main continuous weathered steel deck plate spanning across the hull top (z_top curve)
    DECK_UV = (0.515, 0.115, 0.985, 0.485)
    for si in range(len(hull_st) - 1):
        x0, _, _, w0, _, z0 = hull_st[si]
        x1, _, _, w1, _, z1 = hull_st[si + 1]
        cb.add_quad_outward(fr.pt(x0, -w0, z0), fr.pt(x0, w0, z0),
                            fr.pt(x1,  w1, z1), fr.pt(x1, -w1, z1),
                            fr.up, [(DECK_UV[0], DECK_UV[1]), (DECK_UV[2], DECK_UV[1]),
                                    (DECK_UV[2], DECK_UV[3]), (DECK_UV[0], DECK_UV[3])], M_HULL)

    # Heavy steel rubbing strake fender rail + 6 Hung Black Rubber Tire Fenders on STARBOARD (quay side)!
    for side_s in (-1.0, 1.0):
        cb.add_box_uv(fr, -19.0, 19.0, side_s * 4.38, side_s * 4.54, 1.62, 1.84, M_DARK)
    for fx_f in (-16.0, -9.5, -3.0, 3.5, 10.0, 16.5):
        # Black tire hanging at z=0.85 against starboard hull face (+4.52)
        cb.add_beveled_wheel(fr.pt(fx_f, 4.58, 0.92), fr.rt, 0.46, 0.15, 16, M_RUB, uv_hub=(0.0, 0.0, 0.1, 0.1))
        cb.add_smooth_cyl(fr.pt(fx_f, 4.54, 1.36), fr.pt(fx_f, 4.44, 2.02), 0.022, 0.022, 6, M_ROPE)

    # Twin Bow Anchor Hawsepipes & Heavy Stockless Hall-Type Steel Anchors!
    for side_s in (-1.0, 1.0):
        cb.add_smooth_cyl(fr.pt(23.1, side_s * 2.95, 1.85), fr.pt(23.1, side_s * 3.24, 1.85), 0.24, 0.24, 12, M_DARK)
        # Anchor shank & twin heavy flukes nestled cleanly into hawsepipe pocket
        cb.add_box_uv(fr, 22.85, 23.35, side_s * 3.16, side_s * 3.36, 1.05, 1.82, M_DARK)
        cb.add_box_uv(fr, 22.65, 23.55, side_s * 3.18, side_s * 3.44, 0.85, 1.24, M_DARK)

    # ------------------------------------------------------------------
    # 2. FOREDECK: BULWARK, ANCHOR WINDLASS WINCH, BOLLARDS, MOORING ROPES & JACKSTAFF
    # ------------------------------------------------------------------
    # Raised bow bulwark collar following sheer (fx = +19.2..+26.0)
    for si in range(4):
        x0, _, _, w0, _, z0 = hull_st[si]
        x1, _, _, w1, _, z1 = hull_st[si + 1]
        for side_s in (-1.0, 1.0):
            cb.add_quad_outward(fr.pt(x0, side_s * w0, z0), fr.pt(x1, side_s * w1, z1),
                                fr.pt(x1, side_s * w1, z1 + 0.78), fr.pt(x0, side_s * w0, z0 + 0.78),
                                fr.rt * side_s, [(0.02, 0.96), (0.20, 0.96), (0.20, 0.995), (0.02, 0.995)], M_WHITE)
            cb.add_smooth_cyl(fr.pt(x0, side_s * w0, z0 + 0.80), fr.pt(x1, side_s * w1, z1 + 0.80), 0.045, 0.045, 6, M_WHITE)

    # Mechanical Anchor Windlass Winch on foredeck (fx = +21.6)
    cb.add_box_uv(fr, 21.1, 22.3, -1.15, 1.15, 2.38, 3.05, M_DARK)
    cb.add_smooth_cyl(fr.pt(21.7, -1.45, 2.92), fr.pt(21.7, 1.45, 2.92), 0.34, 0.34, 14, M_GALV)
    cb.add_box_uv(fr, 18.8, 20.4, -0.75, 0.75, 2.25, 2.72, M_WHITE)  # Bow forecastle companionway hatch
    # Forward Jackstaff Mast & Headlight + Red/White Pennant
    cb.add_smooth_cyl(fr.pt(25.1, 0.0, 2.66), fr.pt(25.1, 0.0, 6.20), 0.065, 0.040, 8, M_WHITE)
    cb.add_smooth_cyl(fr.pt(25.1, -0.55, 5.20), fr.pt(25.1, 0.55, 5.20), 0.028, 0.028, 6, M_WHITE)
    cb.add_box_uv(fr, 24.4, 25.1, -0.02, 0.02, 5.55, 6.02, M_ORG)
    # Cast-iron twin mooring bollards (Poller) at bow, midships & stern + coiled mooring hawsers!
    for bx, by, bz in [(22.4, 3.1, 2.42), (22.4, -3.1, 2.42), (18.2, 4.0, 2.12), (18.2, -4.0, 2.12),
                       (-13.8, 4.0, 2.00), (-13.8, -4.0, 2.00), (-23.6, 2.9, 2.24), (-23.6, -2.9, 2.24)]:
        cb.add_box_uv(fr, bx - 0.52, bx + 0.52, by - 0.22, by + 0.22, bz, bz + 0.14, M_DARK)
        for dx_b in (-0.28, 0.28):
            cb.add_smooth_cyl(fr.pt(bx + dx_b, by, bz + 0.12), fr.pt(bx + dx_b, by, bz + 0.56), 0.12, 0.11, 10, M_DARK)
            cb.add_smooth_cyl(fr.pt(bx + dx_b, by, bz + 0.52), fr.pt(bx + dx_b, by, bz + 0.60), 0.15, 0.15, 10, M_DARK)
    # Mooring hawsers coiled neatly on bow & stern decks
    for rx, ry, rz in [(22.4, 2.45, 2.46), (-23.2, 2.30, 2.26)]:
        cb.add_smooth_cyl(fr.pt(rx, ry, rz), fr.pt(rx, ry, rz + 0.16), 0.38, 0.34, 14, M_ROPE)

    # ------------------------------------------------------------------
    # 3. LONG RAISED CARGO HOLD COAMING (DENNEBAUM) + SLIDING CORRUGATED HATCHES
    #    + 4 DETAILED 20-ft ISO CONTAINERS + BULK RIVER-GRAVEL CARGO BAY!
    # ------------------------------------------------------------------
    # Coaming box spans fx = -12.6 .. +17.4 (30.0 m long), y = +/- 3.55 m (7.10 m wide!), z = 1.96 .. 3.45 m
    cx0, cx1, cy_out, cy_in, cz0, cz1 = -12.6, 17.4, 3.56, 3.30, 1.96, 3.45
    # Outer white/galvanized coaming walls + inner dark steel hold walls & steel hold floor (z=0.55 m!)
    for sy in (-1.0, 1.0):
        y_a, y_b = (cy_in, cy_out) if sy > 0 else (-cy_out, -cy_in)
        cb.add_box_uv(fr, cx0, cx1, y_a, y_b, cz0, cz1, M_WHITE)
        # Galvanized hatch roller track rail atop coaming lip
        cb.add_box_uv(fr, cx0 - 0.1, cx1 + 0.1, sy * 3.42 - 0.14, sy * 3.42 + 0.14, cz1, cz1 + 0.14, M_GALV)
        # Vertical external coaming stiffener ribs every 2.5 m along the walkway (Gangbord)!
        for rx_s in range(-12, 18, 3):
            cb.add_box_uv(fr, rx_s - 0.08, rx_s + 0.08, sy * 3.54, sy * 3.74, cz0, cz1 - 0.08, M_WHITE)
    # Forward & Aft transverse coaming bulkheads + hold tanktop floor (z=0.72)
    cb.add_box_uv(fr, cx1 - 0.28, cx1, -cy_out, cy_out, cz0, cz1, M_WHITE)
    cb.add_box_uv(fr, cx0, cx0 + 0.28, -cy_out, cy_out, cz0, cz1, M_WHITE)
    cb.add_box_uv(fr, cx0 + 0.26, cx1 - 0.26, -cy_in, cy_in, 0.62, 0.76, M_DARK)

    # Corrugated Aluminium Sliding Hatch Covers (Lukendeckel, mapped to BL corrugated_iron quadrant!)
    HATCH_UV = (0.01, 0.01, 0.49, 0.49)
    def add_hatch_panel(x_a, x_b, z_base):
        # Slightly arched trapezoidal aluminium hatch cover spanning y = -3.62 .. +3.62
        r0 = [fr.pt(x_a, -3.62, z_base), fr.pt(x_a, -3.30, z_base + 0.34),
              fr.pt(x_a,  0.00, z_base + 0.56), fr.pt(x_a,  3.30, z_base + 0.34), fr.pt(x_a, 3.62, z_base)]
        r1 = [fr.pt(x_b, -3.62, z_base), fr.pt(x_b, -3.30, z_base + 0.34),
              fr.pt(x_b,  0.00, z_base + 0.56), fr.pt(x_b,  3.30, z_base + 0.34), fr.pt(x_b, 3.62, z_base)]
        u0, v0, u1, v1 = HATCH_UV
        uvs0 = [(u0 + (u1 - u0) * (k / 4.0), v0) for k in range(5)]
        uvs1 = [(u0 + (u1 - u0) * (k / 4.0), v1) for k in range(5)]
        cb.add_loft_welded([r0, r1], [uvs0, uvs1], M_HULL, smooth=False, close_loop=False,
                           centers=[fr.pt(x_a, 0.0, z_base - 1.0), fr.pt(x_b, 0.0, z_base - 1.0)])
        # End gable caps of hatch cover
        for xe, hint in [(x_a, -fr.fwd), (x_b, fr.fwd)]:
            cb.add_quad_outward(fr.pt(xe, -3.60, z_base), fr.pt(xe, 3.60, z_base),
                                fr.pt(xe,  3.30, z_base + 0.34), fr.pt(xe, -3.30, z_base + 0.34),
                                hint, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_GALV)

    # 3 stacked aluminium hatch covers parked neatly aft + 2 closed covers at forward end!
    add_hatch_panel(-12.5, -8.5, 3.55)
    add_hatch_panel(-12.2, -8.2, 3.92)
    add_hatch_panel(-8.4,  -5.4, 3.55)
    add_hatch_panel(11.6,  14.5, 3.55)
    add_hatch_panel(14.5,  17.4, 3.55)

    # 4 Crisp Corrugated 20-ft ISO Shipping Containers nestled inside the open hold (fx = -5.2..+7.4)!
    Q_HAPAG = (0.005, 0.505, 0.495, 0.995)   # Orange HAPAG-LLOYD
    Q_MAERSK = (0.505, 0.505, 0.995, 0.995)  # Ice-blue MAERSK
    Q_FULDA = (0.005, 0.005, 0.495, 0.495)   # Deep-blue FULDA CARGO
    Q_HAMBG = (0.505, 0.005, 0.995, 0.495)   # Crimson HAMBURG SUED

    # Aft container bay (fx = -2.0): two side-by-side containers + 1 second-tier container on top!
    add_iso_container_20ft(cb, fr, -2.0, -1.32, 0.78, Q_HAPAG, M_CONT, M_GALV, M_DARK)
    add_iso_container_20ft(cb, fr, -2.0,  1.32, 0.78, Q_MAERSK, M_CONT, M_GALV, M_DARK)
    add_iso_container_20ft(cb, fr, -2.0, -1.32, 3.38, Q_FULDA, M_CONT, M_GALV, M_DARK)
    # Mid container bay (fx = +4.35): two side-by-side containers (one red HAMBURG SUED, one orange HAPAG-LLOYD!)
    add_iso_container_20ft(cb, fr,  4.35, -1.32, 0.78, Q_HAMBG, M_CONT, M_GALV, M_DARK)
    add_iso_container_20ft(cb, fr,  4.35,  1.32, 0.78, Q_FULDA, M_CONT, M_GALV, M_DARK)
    add_iso_container_20ft(cb, fr,  4.35,  1.32, 3.38, Q_HAPAG, M_CONT, M_GALV, M_DARK)

    # Open Bulk River-Gravel / Sand Cargo Bay (fx = +7.5..+11.5) mapped to Poly Haven gravel_road!
    GRAV_UV = (0.51, 0.02, 0.99, 0.98)
    nx_g, ny_g = 6, 6
    g_pts = []
    for ix in range(nx_g + 1):
        u_f = ix / nx_g
        gx = 7.55 + u_f * 3.95
        row = []
        for iy in range(ny_g + 1):
            v_f = iy / ny_g
            gy = -3.22 + v_f * 6.44
            # Natural poured gravel mound profile peaking at z = 3.25 m in center
            mound = math.sin(math.pi * u_f) * math.sin(math.pi * v_f)
            gz = 1.65 + 1.65 * (mound ** 0.72) + 0.14 * math.sin(gx * 1.9 + gy * 1.3)
            row.append(fr.pt(gx, gy, gz))
        g_pts.append(row)
    for ix in range(nx_g):
        for iy in range(ny_g):
            u0 = GRAV_UV[0] + (GRAV_UV[2] - GRAV_UV[0]) * (ix / nx_g)
            u1 = GRAV_UV[0] + (GRAV_UV[2] - GRAV_UV[0]) * ((ix + 1) / nx_g)
            v0 = GRAV_UV[1] + (GRAV_UV[3] - GRAV_UV[1]) * (iy / ny_g)
            v1 = GRAV_UV[1] + (GRAV_UV[3] - GRAV_UV[1]) * ((iy + 1) / ny_g)
            cb.add_quad_outward(g_pts[ix][iy], g_pts[ix + 1][iy], g_pts[ix + 1][iy + 1], g_pts[ix][iy + 1],
                                fr.up, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], M_WH, smooth=True)

    # ------------------------------------------------------------------
    # 4. AFT CREW ACCOMMODATION CABIN + ELEVATED PANORAMIC WHEELHOUSE (STEUERHAUS)
    #    + INTERIOR HELM & RADAR + FOLDING RADAR MAST + DAVIT WORK DINGHY + LIFEBUOYS!
    # ------------------------------------------------------------------
    # Lower White Marine-Enamel Crew Quarters (fx = -22.8 .. -13.6, y = +/- 3.15 m, z = 2.02 .. 4.35 m)
    # Strictly stay inside left white-enamel strip (u=0.01..0.23) so green radar screen NEVER leaks onto cabin walls!
    ENAMEL_UV = (0.01, 0.02, 0.23, 0.98)
    cb.add_box_uv(fr, -22.8, -13.6, -3.15, 3.15, 2.02, 4.35, M_WH, uv_box=ENAMEL_UV)
    # Crisp dark marine rubbing strip & overhanging cabin roof eave
    cb.add_box_uv(fr, -23.0, -13.4, -3.28, 3.28, 4.28, 4.46, M_WHITE)
    cb.add_box_uv(fr, -22.9, -13.5, -3.20, 3.20, 2.04, 2.28, M_DARK)

    # Brass-ringed Circular Portholes & Framed Rectangular Cabin Windows + Watertight Doors on both sides!
    for sy in (-1.0, 1.0):
        # 2 Rectangular crew windows forward + 2 Brass circular portholes aft
        for wx_c in (-15.2, -17.4):
            cb.add_box_uv(fr, wx_c - 0.65, wx_c + 0.65, sy * 3.14, sy * 3.22, 3.05, 3.88, M_DARK)
            cb.add_box_uv(fr, wx_c - 0.56, wx_c + 0.56, sy * 3.16, sy * 3.24, 3.14, 3.79, M_GLASS)
        for px_c in (-19.8, -21.4):
            cb.add_smooth_cyl(fr.pt(px_c, sy * 3.14, 3.45), fr.pt(px_c, sy * 3.22, 3.45), 0.34, 0.34, 14, M_BRASS)
            cb.add_smooth_cyl(fr.pt(px_c, sy * 3.17, 3.45), fr.pt(px_c, sy * 3.24, 3.45), 0.25, 0.25, 14, M_GLASS)
        # Watertight steel cabin door at fx = -14.2
        cb.add_box_uv(fr, -14.55, -13.75, sy * 3.14, sy * 3.22, 2.22, 4.02, M_GALV)
        # Exterior white tubular safety railings around aft roof terrace!
        for rx_r in (-22.6, -20.0, -17.4, -14.8, -13.6):
            cb.add_smooth_cyl(fr.pt(rx_r, sy * 3.18, 4.44), fr.pt(rx_r, sy * 3.18, 5.42), 0.032, 0.032, 6, M_WHITE)
        cb.add_smooth_cyl(fr.pt(-22.6, sy * 3.18, 5.42), fr.pt(-13.6, sy * 3.18, 5.42), 0.036, 0.036, 6, M_WHITE)
        cb.add_smooth_cyl(fr.pt(-22.6, sy * 3.18, 4.94), fr.pt(-13.6, sy * 3.18, 4.94), 0.026, 0.026, 6, M_WHITE)
        # Orange/White 3D Lifebuoy mounted proudly on cabin flank!
        add_lifebuoy(cb, fr.pt(-16.3, sy * 3.24, 3.45), fr.rt * sy, fr.up, 0.34, 0.085, M_ORG, M_WHITE)
        # Companionway steel ladder climbing from side deck to roof terrace
        cb.add_smooth_cyl(fr.pt(-13.5, sy * 3.35, 2.02), fr.pt(-14.6, sy * 3.35, 4.44), 0.035, 0.035, 6, M_GALV)
        cb.add_smooth_cyl(fr.pt(-13.5, sy * 3.85, 2.02), fr.pt(-14.6, sy * 3.85, 4.44), 0.035, 0.035, 6, M_GALV)
        for st_k in range(8):
            tf = (st_k + 0.5) / 8.0
            cb.add_box_uv(fr, -13.5 - tf * 1.1 - 0.10, -13.5 - tf * 1.1 + 0.10,
                          min(sy * 3.35, sy * 3.85), max(sy * 3.35, sy * 3.85),
                          2.02 + tf * 2.40 - 0.03, 2.02 + tf * 2.40 + 0.03, M_GALV)
    # Rear roof railing
    cb.add_smooth_cyl(fr.pt(-22.6, -3.18, 5.42), fr.pt(-22.6, 3.18, 5.42), 0.036, 0.036, 6, M_WHITE)

    # Twin Weathered Diesel Exhaust Stacks behind wheelhouse!
    for sy in (-1.0, 1.0):
        cb.add_smooth_cyl(fr.pt(-20.4, sy * 1.85, 4.44), fr.pt(-20.4, sy * 1.85, 6.85), 0.18, 0.16, 12, M_DARK)
        cb.add_smooth_cyl(fr.pt(-20.4, sy * 1.85, 6.80), fr.pt(-20.6, sy * 1.85, 7.25), 0.14, 0.12, 10, M_GALV)

    # Elevated Panoramic Wheelhouse (Steuerhaus, fx = -18.8 .. -14.8, y = +/- 2.15 m, z = 4.46 .. 6.85 m)
    # Hydraulic lifting pedestal column + lower white steel apron + angled panoramic bridge glazing!
    cb.add_smooth_cyl(fr.pt(-16.8, 0.0, 4.38), fr.pt(-16.8, 0.0, 4.72), 0.55, 0.55, 14, M_GALV)
    cb.add_box_uv(fr, -18.8, -14.8, -2.15, 2.15, 4.65, 5.55, M_WH, uv_box=ENAMEL_UV)

    # Interior Helm Console + Wooden Spoked Ship's Wheel + Captain's Chair + Glowing Radar Display!
    cb.add_box_uv(fr, -15.85, -15.10, -1.45, 1.45, 5.05, 5.72, M_WOOD)
    # Radar PPI screen mapped cleanly to radar console region of barge_wheelhouse_details.jpg!
    cb.add_box_uv(fr, -15.72, -15.22, 0.42, 1.10, 5.72, 6.08, M_WH, uv_box=(0.26, 0.02, 0.49, 0.48))
    # Wooden Ship's Helm Wheel (ring + 6 spokes)
    cb.add_smooth_cyl(fr.pt(-15.92, 0.0, 5.72), fr.pt(-15.65, 0.0, 5.72), 0.08, 0.08, 10, M_BRASS)
    add_lifebuoy(cb, fr.pt(-15.94, 0.0, 5.72), fr.fwd, fr.up, 0.32, 0.035, M_WOOD, M_WOOD)
    # Captain's helm seat
    cb.add_smooth_cyl(fr.pt(-16.65, 0.0, 5.05), fr.pt(-16.65, 0.0, 5.55), 0.07, 0.07, 8, M_DARK)
    cb.add_box_uv(fr, -16.92, -16.38, -0.28, 0.28, 5.52, 5.66, M_DARK)
    cb.add_box_uv(fr, -16.96, -16.82, -0.26, 0.26, 5.62, 6.26, M_DARK)

    # Raked Forward-Sloped Panoramic Wheelhouse Windows (trapezoid overhang wider at roof!)
    # Lower corners at z=5.55 (x=-18.8..-14.8, y=+/-2.15); Upper corners at z=6.78 (x=-18.9..-14.35, y=+/-2.28)!
    wh_bot = [fr.pt(-14.8, -2.15, 5.55), fr.pt(-14.8, 2.15, 5.55),
              fr.pt(-18.8,  2.15, 5.55), fr.pt(-18.8, -2.15, 5.55)]
    wh_top = [fr.pt(-14.35, -2.28, 6.78), fr.pt(-14.35, 2.28, 6.78),
              fr.pt(-18.90,  2.28, 6.78), fr.pt(-18.90, -2.28, 6.78)]
    wh_hints = [fr.fwd, fr.rt, -fr.fwd, -fr.rt]
    for i in range(4):
        j = (i + 1) % 4
        # Semi-transparent glazed panoramic wall so interior helm & wheel are visible!
        cb.add_quad_outward(wh_bot[i], wh_bot[j], wh_top[j], wh_top[i],
                            wh_hints[i], [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
        # Crisp white corner & intermediate window mullions!
        cb.add_smooth_cyl(wh_bot[i], wh_top[i], 0.055, 0.055, 6, M_WHITE)
        for t_m in (0.33, 0.67):
            cb.add_smooth_cyl(wh_bot[i].lerp(wh_bot[j], t_m), wh_top[i].lerp(wh_top[j], t_m), 0.032, 0.032, 6, M_WHITE)
    # Overhanging Wheelhouse Roof Visor + Blue/White Inland Waterway Diamond Sign + Red/Green Nav Lights!
    cb.add_box_uv(fr, -19.10, -14.05, -2.46, 2.46, 6.76, 7.02, M_WHITE)
    cb.add_box_uv(fr, -19.05, -14.10, -2.40, 2.40, 6.98, 7.08, M_DARK)
    # Blue/white Binnenschifffahrt diamond sign on starboard bridge wing
    cb.add_box_uv(fr, -16.8, -16.7, 2.38, 3.15, 6.20, 6.96, M_WH, uv_box=(0.255, 0.755, 0.372, 0.992))
    # Port (red) and Starboard (green) navigation light boards
    cb.add_box_uv(fr, -14.9, -14.5, -2.62, -2.36, 6.60, 6.92, M_NRED)
    cb.add_box_uv(fr, -14.9, -14.5,  2.36,  2.62, 6.60, 6.92, M_NGRN)

    # Folding White Radar Mast on Wheelhouse Roof (z = 7.02 -> 10.65 m) + White Spinning River Radar Bar!
    cb.add_smooth_cyl(fr.pt(-16.6, 0.0, 7.02), fr.pt(-16.6, 0.0, 10.55), 0.10, 0.055, 10, M_WHITE)
    cb.add_smooth_cyl(fr.pt(-17.4, 0.0, 7.02), fr.pt(-16.6, 0.0, 8.95), 0.055, 0.045, 8, M_WHITE)
    cb.add_smooth_cyl(fr.pt(-16.6, -1.15, 9.25), fr.pt(-16.6, 1.15, 9.25), 0.036, 0.036, 8, M_WHITE)
    # Spinning white marine river-radar scanner bar (2.1 m wide!)
    cb.add_smooth_cyl(fr.pt(-16.6, 0.0, 10.25), fr.pt(-16.6, 0.0, 10.56), 0.16, 0.14, 10, M_WHITE)
    cb.add_box_uv(fr, -16.74, -16.46, -1.08, 1.08, 10.52, 10.74, M_WHITE)
    # Top white masthead anchor/navigation beacon
    cb.add_smooth_cyl(fr.pt(-16.6, 0.0, 10.74), fr.pt(-16.6, 0.0, 11.10), 0.04, 0.04, 8, M_BRASS)

    # Stern Hydraulic Davit Crane + Bright Orange Work Dinghy (Beiboot, fx = -24.3, z = 2.65 m)!
    cb.add_smooth_cyl(fr.pt(-23.2, -1.55, 2.26), fr.pt(-23.2, -1.55, 4.95), 0.11, 0.09, 10, M_GALV)
    cb.add_smooth_cyl(fr.pt(-23.2, -1.55, 4.88), fr.pt(-24.4, -0.35, 5.25), 0.085, 0.065, 8, M_GALV)
    cb.add_smooth_cyl(fr.pt(-24.4, -0.35, 5.22), fr.pt(-24.4, -0.35, 3.65), 0.022, 0.022, 6, M_DARK)
    # Sculpted 3.8 m Orange Marine Workboat (Beiboot) resting on stern chocks!
    dinghy_st = [
        (-24.4, -1.85, 0.08, 0.25),
        (-24.4, -1.10, 0.62, 0.54),
        (-24.4,  0.00, 0.78, 0.58),
        (-24.4,  1.10, 0.68, 0.54),
        (-24.4,  1.85, 0.42, 0.46),
    ]
    d_r, d_u, d_c = [], [], []
    for dx, dy, hw, hh in dinghy_st:
        d_c.append(fr.pt(dx, dy, 3.05))
        d_r.append([
            fr.pt(dx - hw, dy, 3.05 + hh * 0.65),
            fr.pt(dx - hw * 0.78, dy, 3.05 - hh * 0.40),
            fr.pt(dx, dy, 3.05 - hh * 0.52),
            fr.pt(dx + hw * 0.78, dy, 3.05 - hh * 0.40),
            fr.pt(dx + hw, dy, 3.05 + hh * 0.65),
        ])
        d_u.append([(0.5, 0.5)] * 5)
    cb.add_loft_welded(d_r, d_u, M_ORG, smooth=True, close_loop=False, centers=d_c)
    # Wooden thwarts inside dinghy + white rubbing strake
    for ty_d in (-0.65, 0.45):
        cb.add_box_uv(fr, -25.05, -23.75, ty_d - 0.14, ty_d + 0.14, 3.08, 3.16, M_WOOD)

    # Underwater Steel Rudder Blade & Brass 4-Blade Propeller tucked under stern transom!
    cb.add_box_uv(fr, -25.5, -24.0, -0.10, 0.10, -1.45, -0.58, M_DARK)
    cb.add_smooth_cyl(fr.pt(-23.9, 0.0, -1.10), fr.pt(-23.2, 0.0, -1.10), 0.16, 0.16, 10, M_BRASS)

    glb_path = os.path.join(OUT_GAME, "kassel_barge_ms_fulda.glb")
    blend_path = os.path.join(EXP_DIR, "kassel_barge_ms_fulda.blend")
    tris, n_mats = export_craft_glb(cb, mats, "MS_Fulda_Kassel_Barge", glb_path, blend_path)
    print(f"[EXPORT-BARGE] kassel_barge_ms_fulda.glb: {tris} tris | {n_mats} mats")
    verify_glb_quality(glb_path)


if __name__ == "__main__":
    build_ms_fulda_barge()
