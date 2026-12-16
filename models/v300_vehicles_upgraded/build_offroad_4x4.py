#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-detail PBR builder for DriveSim v3.0.0 `offroad_4x4`:
  Heavy Expedition 4x4 (Mercedes-Benz G-Class W463 / Defender Expedition style).

Preserves 100% exact ExpVehicleRig pivot names & world coordinates:
  Wheel_FL_Steer_Pivot / Wheel_FL_Spin_Pivot
  Wheel_FR_Steer_Pivot / Wheel_FR_Spin_Pivot
  Wheel_RL_Spin_Pivot, Wheel_RR_Spin_Pivot
  Door_FL_Pivot, Door_FR_Pivot, Door_RL_Pivot, Door_RR_Pivot
  Hood_Pivot, Trunk_Pivot (side-swing tailgate + full-size spare mud wheel)
  SteeringWheel_Pivot, Headlight_L, Headlight_R, NavScreen
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Matrix, Vector

from common_pbr import (
    add_bolstered_seat,
    add_box,
    add_curved_arch_flare,
    add_cyl,
    add_d_shackle,
    add_decal_quad,
    add_loft_sections,
    add_round_lamp_disc,
    add_tube_path,
    add_winch_assembly,
    build_common_palette,
    build_detailed_wheel,
    build_steering_wheel_detailed,
    clear_scene,
    finish_mesh_obj,
    make_empty,
    make_pbr_mat,
    make_plate_mat,
    save_blend_and_export_lods,
)

# Exact offroad_4x4 dimensions matching original GLB & ExpVehicleRig axles
L = 4.650
W = 1.940
HW = W * 0.5          # 0.970
Y_FRONT = L * 0.5     # +2.325
Y_REAR = -L * 0.5     # -2.325
Y_FA = 1.440
Y_RA = -1.410
WR = 0.440
HX_WHEEL = 0.890
Z_FLOOR = 0.720


def add_coil_spring(name, cx, cy, z_bot, z_top, radius, wire_r, turns, mat, parent=None, segs_per_turn=14):
    """Build a true 3D helical suspension coil spring (not a solid cylinder!)."""
    pts = []
    total = int(turns * segs_per_turn)
    for k in range(total + 1):
        t = k / total
        ang = t * turns * 2.0 * math.pi
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang), z_bot + (z_top - z_bot) * t))
    return add_tube_path(name, pts, wire_r, mat, parent, segs=8)


def add_boxy_fender_with_arch(name, side_sign, y_start, y_end, z_bot, z_top, arch_y, arch_z, arch_r, thickness, mat, parent=None):
    """Build chamfered G-Class side quarter/fender with true circular wheel-arch cutout."""
    bm = bmesh.new()
    ys = [y_start + (y_end - y_start) * (k / 16.0) for k in range(17)]
    for k in range(19):
        a = math.pi * (k / 18.0)
        yy = arch_y + arch_r * math.cos(a)
        if y_end + 0.02 < yy < y_start - 0.02:
            ys.append(yy)
    ys = sorted(set(round(v, 4) for v in ys), reverse=True)

    # Boxy-chamfered profile: crisp lower rocker bevel, flat vertical belt, crisp top crown bevel
    z_fracs = [0.0, 0.14, 0.35, 0.65, 0.88, 0.95, 1.0]
    outer_g, inner_g = [], []
    for yy in ys:
        zb = z_bot
        dy = abs(yy - arch_y)
        if dy < arch_r:
            zb = max(zb, arch_z + math.sqrt(max(0.0, arch_r * arch_r - dy * dy)))
        co, ci = [], []
        for f in z_fracs:
            zz = zb + (z_top - zb) * f
            xo = side_sign * (HW - 0.015)
            if f >= 0.95:
                xo -= side_sign * 0.032 * ((f - 0.90) / 0.10)
            elif zz < 0.78:
                xo -= side_sign * 0.022 * ((0.78 - zz) / 0.16)
            xi = xo - side_sign * thickness
            co.append(bm.verts.new((xo, yy, zz)))
            ci.append(bm.verts.new((xi, yy, zz)))
        outer_g.append(co)
        inner_g.append(ci)

    ny, nz = len(ys), len(z_fracs)
    for i in range(ny - 1):
        for j in range(nz - 1):
            bm.faces.new((outer_g[i][j], outer_g[i + 1][j], outer_g[i + 1][j + 1], outer_g[i][j + 1]))
            bm.faces.new((inner_g[i][j], inner_g[i][j + 1], inner_g[i + 1][j + 1], inner_g[i + 1][j]))
        bm.faces.new((outer_g[i][0], inner_g[i][0], inner_g[i + 1][0], outer_g[i + 1][0]))
        bm.faces.new((outer_g[i][-1], outer_g[i + 1][-1], inner_g[i + 1][-1], inner_g[i][-1]))
    for j in range(nz - 1):
        bm.faces.new((outer_g[0][j], outer_g[0][j + 1], inner_g[0][j + 1], inner_g[0][j]))
        bm.faces.new((outer_g[-1][j], inner_g[-1][j], inner_g[-1][j + 1], outer_g[-1][j + 1]))
    ctr = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    for v in bm.verts:
        v.co -= ctr
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=34.0, uv_scale=0.65)


def build_offroad_4x4():
    clear_scene()
    mats = build_common_palette(
        (0.20, 0.28, 0.19),  # Matte Expedition Alpine Olive with subtle lower mud weathering
        paint_tex="offroad4x4_paint_albedo.png",
        paint_rough_tex="offroad4x4_paint_rough.png",
        paint_metallic=0.18,
        paint_roughness=0.44,
        paint_coat=0.22,
    )
    mat_plate = make_plate_mat("ks_or_404")
    mat_cluster = make_pbr_mat(
        "Offroad4x4_Cluster", (0.9, 0.9, 0.9), roughness=0.20,
        albedo_tex="offroad4x4_cluster.png", emit_from_albedo=True, emission_strength=0.62,
    )

    # =========================================================================
    # 1. HEAVY LADDER FRAME, SOLID PORTAL AXLES, HELICAL COILS & DRIVETRAIN
    # =========================================================================
    for sx in (-0.39, 0.39):
        st = "R" if sx > 0 else "L"
        add_box(f"Chassis_Rail_{st}", (sx, 0.0, 0.58), (0.11, 4.38, 0.155), mats["steel"], bevel=0.012)
        # Longitudinal heavy radius suspension arms (front & rear)
        add_tube_path(f"Susp_RadiusArm_F{st}", [(sx * 1.15, 0.56, 0.52), (sx * 1.32, Y_FA, WR - 0.04)], 0.026, mats["steel"], segs=10)
        add_tube_path(f"Susp_RadiusArm_R{st}", [(sx * 1.15, -0.52, 0.52), (sx * 1.32, Y_RA, WR - 0.04)], 0.026, mats["steel"], segs=10)
    for cy in (-2.05, -1.41, -0.55, 0.05, 0.65, 1.44, 2.08):
        add_box(f"Chassis_Cross_{int((cy+3)*10)}", (0.0, cy, 0.57), (0.94, 0.095, 0.12), mats["steel"], bevel=0.01)

    for ax_name, ay, diff_x in (("Front", Y_FA, +0.16), ("Rear", Y_RA, -0.14)):
        add_cyl(f"{ax_name}_Axle_Tube", (0.0, ay, WR), 0.068, 1.58, mats["steel"], segs=20, axis="X")
        add_cyl(f"{ax_name}_Diff_Pumpkin", (diff_x, ay, WR), 0.155, 0.25, mats["steel"], segs=22, axis="Y", bevel=0.04)
        # Diff cover bolt ring
        add_cyl(f"{ax_name}_Diff_Cover", (diff_x, ay + (0.12 if ay > 0 else -0.12), WR), 0.132, 0.032, mats["steel_bright"], segs=16, axis="Y", bevel=0.008)
        # Panhard lateral track bar
        add_tube_path(f"{ax_name}_PanhardRod", [(-0.46, ay + 0.08, WR + 0.18), (0.52, ay + 0.08, WR + 0.02)], 0.018, mats["steel_bright"], segs=8)
        for sx in (-0.54, 0.54):
            st = "R" if sx > 0 else "L"
            # True 3D helical red coil springs + yellow twin-tube off-road shocks!
            add_coil_spring(f"{ax_name}_CoilSpring_{st}", sx, ay, WR + 0.06, WR + 0.36, 0.066, 0.012, 6.0, mats["red_accent"])
            add_cyl(f"{ax_name}_ShockBody_{st}", (sx * 1.18, ay - 0.10, WR + 0.24), 0.028, 0.28, mats["yellow_accent"], segs=14, axis="Z", rot=(0.12, 0, 0), bevel=0.006)
            add_cyl(f"{ax_name}_ShockRod_{st}", (sx * 1.18, ay - 0.09, WR + 0.12), 0.012, 0.16, mats["chrome"], segs=10, axis="Z", rot=(0.12, 0, 0))
    # Steering tie-rod & drag link on front solid axle
    add_tube_path("Front_SteeringTieRod", [(-0.74, Y_FA - 0.14, WR + 0.03), (0.74, Y_FA - 0.14, WR + 0.03)], 0.018, mats["steel_bright"], segs=10)
    # Transfer case, angled front & rear driveshafts, fuel tank, exhaust
    add_box("Transfer_Case_4x4", (0.0, 0.04, 0.54), (0.36, 0.44, 0.28), mats["engine_alu"], bevel=0.025)
    add_tube_path("Driveshaft_Front", [(0.08, 0.22, 0.52), (0.16, Y_FA - 0.12, WR + 0.02)], 0.036, mats["steel"], segs=12)
    add_tube_path("Driveshaft_Rear", [(-0.06, -0.14, 0.52), (-0.14, Y_RA + 0.12, WR + 0.02)], 0.036, mats["steel"], segs=12)
    add_box("Fuel_Tank_Armored", (0.0, -1.86, 0.56), (0.92, 0.52, 0.24), mats["steel"], bevel=0.02)
    add_tube_path("Exhaust_Pipe_Side", [(-0.34, 1.15, 0.54), (-0.48, 0.10, 0.50), (-0.68, -0.55, 0.52), (-0.98, -0.78, 0.54)], 0.034, mats["exhaust"], segs=12)
    add_cyl("Exhaust_SideTip", (-0.99, -0.78, 0.54), 0.042, 0.14, mats["chrome"], segs=16, axis="X", bevel=0.006)
    # Ribbed diamond-plate aluminum front & transfer skid plates!
    add_box("Front_Skidplate", (0.0, Y_FRONT - 0.34, 0.52), (0.88, 0.72, 0.042), mats["diamond_plate"], rot=(0.36, 0, 0), bevel=0.008)

    # Engine Bay (under articulated Hood_Pivot) — G300 Turbo Diesel / V8
    add_box("Engine_V8_Block", (0.0, 1.56, 0.92), (0.56, 0.74, 0.46), mats["engine_alu"], bevel=0.028, segs=3)
    for sx in (-0.20, 0.20):
        add_box(f"Engine_ValveCover_{'R' if sx > 0 else 'L'}", (sx, 1.56, 1.18), (0.18, 0.64, 0.095), mats["dark_trim"], rot=(0, sx * 1.4, 0), bevel=0.018)
    add_box("Radiator_HD", (0.0, 2.08, 0.98), (0.86, 0.09, 0.48), mats["radiator"], bevel=0.01)
    add_cyl("Radiator_Fan", (0.0, 2.01, 0.98), 0.21, 0.05, mats["dark_trim"], segs=22, axis="Y")
    add_box("Battery_Dual", (-0.54, 1.72, 1.02), (0.24, 0.32, 0.24), mats["dark_trim"], bevel=0.012)
    add_cyl("Airbox_Cyclone", (0.54, 1.66, 1.06), 0.13, 0.28, mats["dark_trim"], segs=18, axis="Y", bevel=0.015)

    # =========================================================================
    # 2. BOXY-CHAMFERED G-CLASS W463 BODY TUB, QUARTERS, PILLARS & FLARED ARCHES
    # =========================================================================
    add_box("Body_FloorPan", (0.0, -0.26, Z_FLOOR), (W - 0.18, 3.68, 0.095), mats["interior"], bevel=0.012)
    add_box("Body_CargoDeckMat", (0.0, -1.62, Z_FLOOR + 0.052), (W - 0.30, 1.18, 0.022), mats["diamond_plate"])

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        # Sculpted front fenders & rear quarter panels with TRUE semi-circular wheel-arch cutouts!
        add_boxy_fender_with_arch(f"Body_FrontFender_{st}", sx, Y_FRONT - 0.08, 0.96, 0.66, 1.38, Y_FA, WR, 0.505, 0.14, mats["paint"])
        add_boxy_fender_with_arch(f"Body_RearQuarter_{st}", sx, -1.00, Y_REAR + 0.06, 0.66, 1.42, Y_RA, WR, 0.505, 0.13, mats["paint"])
        # Inner dark wheelwell liners (zero see-through gaps!)
        add_cyl(f"WheelWell_Liner_F{st}", (sx * 0.78, Y_FA, WR + 0.06), 0.495, 0.40, mats["dark_trim"], segs=22, axis="X")
        add_cyl(f"WheelWell_Liner_R{st}", (sx * 0.78, Y_RA, WR + 0.06), 0.495, 0.40, mats["dark_trim"], segs=22, axis="X")
        # Wide curved heavy rubber expedition wheel-arch flares (true semi-circular arches!)
        add_curved_arch_flare(f"Flare_F{st}", sx * 0.955, Y_FA, WR, 0.485, 0.565, 0.145, sx, mats["dark_trim"], segs=26)
        add_curved_arch_flare(f"Flare_R{st}", sx * 0.955, Y_RA, WR, 0.485, 0.565, 0.145, sx, mats["dark_trim"], segs=26)
        # Rear mudflaps behind all 4 mud tires
        add_box(f"Mudflap_F{st}", (sx * HX_WHEEL, Y_FA - 0.50, 0.34), (0.34, 0.020, 0.36), mats["rubber_seal"], bevel=0.006)
        add_box(f"Mudflap_R{st}", (sx * HX_WHEEL, Y_RA - 0.50, 0.34), (0.34, 0.020, 0.36), mats["rubber_seal"], bevel=0.006)

        # Heavy tubular rock sliders + diamond-plate sidestep tread along sills!
        add_box(f"Body_SillRocker_{st}", (sx * 0.89, -0.04, 0.72), (0.14, 1.98, 0.13), mats["paint"], bevel=0.015)
        add_tube_path(
            f"RockSlider_{st}",
            [(sx * 0.86, 0.94, 0.62), (sx * 1.04, 0.86, 0.62), (sx * 1.04, -0.92, 0.62), (sx * 0.86, -1.00, 0.62)],
            0.036, mats["steel"], segs=14,
        )
        add_box(f"RockSlider_Step_{st}", (sx * 0.985, -0.03, 0.655), (0.12, 1.72, 0.024), mats["diamond_plate"], bevel=0.005)

        # Signature G-Class black side rubbing strip with bright chrome bead along fenders & quarters
        add_box(f"RubStrip_Fender_{st}", (sx * 0.962, 1.76, 1.15), (0.025, 0.96, 0.055), mats["dark_trim"], bevel=0.006)
        add_box(f"RubStrip_Quarter_{st}", (sx * 0.962, -1.64, 1.15), (0.025, 1.24, 0.055), mats["dark_trim"], bevel=0.006)
        # Iconic G-Class wing-top amber indicator pods on top of front fenders!
        add_box(f"FenderIndicator_Base_{st}", (sx * 0.78, Y_FRONT - 0.24, 1.40), (0.072, 0.145, 0.036), mats["dark_trim"], bevel=0.008)
        add_box(f"FenderIndicator_Lens_{st}", (sx * 0.78, Y_FRONT - 0.23, 1.435), (0.062, 0.125, 0.042), mats["amber"], bevel=0.012)

        # Crisp upright G-Class A/B/C/D pillars + rear side tinted glass + rubber window seals
        add_box(f"Body_APillar_{st}", (sx * 0.895, 0.95, 1.71), (0.105, 0.115, 0.68), mats["paint"], rot=(+0.20, 0, 0), bevel=0.015)
        add_box(f"Body_BPillar_{st}", (sx * 0.895, -0.05, 1.42), (0.105, 0.115, 1.26), mats["paint"], bevel=0.014)
        add_box(f"Body_CPillar_{st}", (sx * 0.895, -1.03, 1.71), (0.105, 0.125, 0.64), mats["paint"], bevel=0.014)
        add_box(f"Body_DPillar_{st}", (sx * 0.895, Y_REAR + 0.11, 1.71), (0.125, 0.18, 0.66), mats["paint"], bevel=0.018)
        add_box(f"Body_QuarterWindowFrame_{st}", (sx * 0.905, -1.62, 1.71), (0.045, 1.04, 0.56), mats["rubber_seal"], bevel=0.008)
        add_box(f"Body_QuarterWindowGlass_{st}", (sx * 0.905, -1.62, 1.71), (0.016, 0.98, 0.50), mats["glass_tint"])
        # Continuous roof rain gutter drip rail around the G-Class roofline
        add_tube_path(
            f"Roof_DripRail_{st}",
            [(sx * 0.925, Y_REAR + 0.08, 1.99), (sx * 0.925, 0.88, 1.99)],
            0.016, mats["dark_trim"], segs=8,
        )

    # Slightly crowned boxy-chamfered roof panel + stamped roof channels
    roof_secs = []
    for yy in (Y_REAR + 0.06, -1.50, -0.60, 0.25, 0.84, 0.92):
        hw_r = 0.91 if yy < 0.88 else 0.88
        roof_secs.append([
            (-hw_r, yy, 1.98),
            (-hw_r + 0.04, yy, 2.045),
            (-0.48, yy, 2.085),
            ( 0.00, yy, 2.095),
            (+0.48, yy, 2.085),
            (+hw_r - 0.04, yy, 2.045),
            (+hw_r, yy, 1.98),
        ])
    add_loft_sections("Body_Roof_Sculpted", roof_secs, mats["paint"], smooth=True, edge_split_deg=34.0, uv_scale=0.6)
    add_box("Body_WindscreenHeader", (0.0, 0.88, 2.02), (1.76, 0.14, 0.11), mats["paint"], bevel=0.018)
    add_box("Windscreen_Seal", (0.0, 0.95, 1.71), (1.70, 0.05, 0.62), mats["rubber_seal"], rot=(+0.20, 0, 0), bevel=0.01)
    add_box("Windscreen_Glass", (0.0, 0.952, 1.71), (1.62, 0.02, 0.55), mats["glass"], rot=(+0.20, 0, 0))
    for wx in (-0.36, 0.24):
        add_tube_path(f"Wiper_{'R' if wx > 0 else 'L'}", [(wx, 1.07, 1.43), (wx + 0.22, 1.00, 1.62), (wx + 0.42, 0.99, 1.66)], 0.009, mats["dark_trim"], segs=8)

    # =========================================================================
    # 3. EXPEDITION ROOF RACK, LED LIGHTBAR, JERRY CANS, TRACTION BOARDS & LADDER
    # =========================================================================
    # 6 gutter-clamp feet + perimeter expedition steel tube rack + 7 floor crossbars
    for sx in (-0.82, 0.82):
        for fy in (-2.05, -0.78, 0.48):
            add_box(f"RoofRack_Clamp_{int((sx+2)*10)}_{int((fy+3)*10)}", (sx * 1.06, fy, 2.06), (0.06, 0.07, 0.16), mats["steel"], bevel=0.006)
    rack_pts = [
        (-0.82, 0.56, 2.24), (0.82, 0.56, 2.24), (0.82, -2.14, 2.24), (-0.82, -2.14, 2.24),
    ]
    add_tube_path("RoofRack_TopRail", rack_pts, 0.022, mats["steel"], segs=12, closed=True)
    add_tube_path("RoofRack_BotRail", [(x, y, 2.14) for (x, y, _) in rack_pts], 0.020, mats["steel"], segs=12, closed=True)
    for cx_p, cy_p in [(-0.82, 0.56), (0.82, 0.56), (-0.82, -0.78), (0.82, -0.78), (-0.82, -2.14), (0.82, -2.14)]:
        add_cyl(f"RoofRack_Post_{int((cx_p+2)*10)}_{int((cy_p+3)*10)}", (cx_p, cy_p, 2.19), 0.018, 0.11, mats["steel"], segs=10, axis="Z")
    for k in range(7):
        cy_b = -2.02 + k * 0.41
        add_box(f"RoofRack_Crossbar_{k}", (0.0, cy_b, 2.14), (1.62, 0.042, 0.028), mats["steel"], bevel=0.005)

    # High-output multi-diode LED Lightbar on front brow of roof rack
    add_box("Roof_LEDBar_Housing", (0.0, 0.62, 2.19), (1.32, 0.095, 0.088), mats["dark_trim"], bevel=0.014, segs=3)
    for k in range(12):
        lx = -0.55 + k * 0.10
        add_box(f"Roof_LED_Optic_{k}", (lx, 0.668, 2.19), (0.076, 0.018, 0.056), mats["headlight_led"], bevel=0.005)

    # Twin Waffle yellow recovery traction boards with 3D molded cleats on roof rack left!
    for stack_i in range(2):
        tz = 2.175 + stack_i * 0.036
        add_box(f"Roof_TractionBoard_{stack_i}", (-0.44, -1.25, tz), (0.35, 1.12, 0.028), mats["yellow_accent"], bevel=0.008)
        for k in range(10):
            add_box(f"Roof_TractionCleat_{stack_i}_{k}", (-0.44, -1.72 + k * 0.105, tz + 0.016), (0.31, 0.024, 0.012), mats["yellow_accent"], bevel=0.003)

    # Twin 20L steel Expedition Jerry Cans (red) with stamped X-ribs, handles & caps!
    for ji, jx in enumerate((0.32, 0.56)):
        add_box(f"Roof_JerryCan_{ji}", (jx, -1.68, 2.31), (0.17, 0.36, 0.32), mats["red_accent"], bevel=0.018, segs=3)
        add_tube_path(
            f"Roof_JerryHandle_{ji}",
            [(jx, -1.80, 2.47), (jx, -1.80, 2.52), (jx, -1.56, 2.52), (jx, -1.56, 2.47)],
            0.012, mats["red_accent"], segs=8,
        )
        add_cyl(f"Roof_JerryCap_{ji}", (jx, -1.53, 2.49), 0.024, 0.045, mats["steel_bright"], segs=12, axis="Z", rot=(0.25, 0, 0))
    # Expedition rugged hard storage case (front-right of roof rack)
    add_box("Roof_PelicanCase", (0.34, -0.45, 2.27), (0.58, 0.88, 0.24), mats["dark_trim"], bevel=0.022, segs=3)
    for ly in (-0.70, -0.20):
        add_box(f"Roof_CaseLatch_{int((ly+2)*10)}", (0.635, ly, 2.27), (0.025, 0.06, 0.08), mats["steel_bright"], bevel=0.004)

    # Rear tubular roof-access ladder on left rear side of tailgate opening
    for lx in (-0.74, -0.46):
        add_tube_path(
            f"RearLadder_Rail_{int((lx+1)*100)}",
            [(lx, Y_REAR - 0.08, 0.86), (lx, Y_REAR - 0.11, 1.48), (lx, Y_REAR - 0.07, 2.18)],
            0.016, mats["steel"], segs=10,
        )
    for k in range(5):
        rz = 1.02 + k * 0.26
        add_cyl(f"RearLadder_Rung_{k}", (-0.60, Y_REAR - 0.10, rz), 0.013, 0.28, mats["steel"], segs=10, axis="X")

    # =========================================================================
    # 4. SAFARI RAISED AIR SNORKEL ALONG RIGHT FENDER & A-PILLAR
    # =========================================================================
    snorkel_pts = [
        (HW - 0.04, 1.56, 1.24),
        (HW + 0.06, 1.46, 1.24),
        (HW + 0.06, 1.06, 1.32),
        (HW + 0.045, 0.96, 1.66),
        (HW + 0.035, 0.88, 2.04),
        (HW + 0.035, 0.89, 2.14),
    ]
    add_tube_path("Snorkel_Pipe_Safari", snorkel_pts, 0.046, mats["dark_trim"], segs=16)
    add_box("Snorkel_Head_Ram", (HW + 0.035, 0.93, 2.16), (0.125, 0.185, 0.125), mats["dark_trim"], bevel=0.018, segs=3)
    add_box("Snorkel_Head_Grille", (HW + 0.035, 1.025, 2.16), (0.105, 0.015, 0.095), mats["radiator"])
    add_box("Snorkel_ClampBracket", (HW - 0.01, 0.93, 1.76), (0.08, 0.04, 0.04), mats["steel"])

    # =========================================================================
    # 5. HEAVY STEEL WINCH BUMPER, BRUSH GUARD, ROUND CRYSTAL LAMPS & GRILLE
    # =========================================================================
    # Angled heavy expedition steel bumper with recessed fog lamps & central winch tray
    add_box("Bumper_Front_Center", (0.0, Y_FRONT + 0.02, 0.72), (1.16, 0.30, 0.26), mats["steel"], bevel=0.018, segs=3)
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Bumper_Front_Wing_{st}", (sx * 0.78, Y_FRONT - 0.05, 0.74), (0.48, 0.24, 0.22), mats["steel"], rot=(0, 0, sx * -0.22), bevel=0.016)
        add_cyl(f"Bumper_FogLamp_{st}", (sx * 0.78, Y_FRONT + 0.07, 0.74), 0.052, 0.035, mats["headlight_led"], segs=18, axis="Y")
        # Heavy forged red recovery D-shackles!
        add_d_shackle(f"TowShackle_F{st}", (sx * 0.44, Y_FRONT + 0.16, 0.72), mats, scale=1.05)

    # Detailed 3D electric recovery winch with wound steel cable & 4-way roller fairlead!
    add_winch_assembly("Winch_Front", (0.0, Y_FRONT + 0.04, 0.76), 0.36, 0.072, mats)
    # Front license plate KS OR 404 mounted cleanly on lower skid/bumper chin below winch fairlead
    add_box("Plate_Holder_Front", (0.0, Y_FRONT + 0.175, 0.565), (0.48, 0.018, 0.115), mats["dark_trim"], bevel=0.004)
    add_decal_quad("Plate_Front_KSOR404", (0.0, Y_FRONT + 0.188, 0.565), 0.46, 0.102, (0, 1, 0), mat_plate)

    # Heavy wrap-around tubular steel bullbar / brush guard + headlight lamp hoops!
    add_tube_path(
        "Bullbar_CenterArch",
        [(-0.50, Y_FRONT + 0.08, 0.84), (-0.48, Y_FRONT + 0.10, 1.22),
         ( 0.48, Y_FRONT + 0.10, 1.22), ( 0.50, Y_FRONT + 0.08, 0.84)],
        0.030, mats["steel"], segs=14,
    )
    add_cyl("Bullbar_MidCrossbar", (0.0, Y_FRONT + 0.10, 0.96), 0.022, 0.96, mats["steel"], segs=12, axis="X")
    # Twin compact auxiliary round Hella-style spot lamps on lower crossbar (leaving grille & badge unobstructed!)
    for sx in (-0.28, 0.28):
        st = "R" if sx > 0 else "L"
        add_cyl(f"AuxSpot_Housing_{st}", (sx, Y_FRONT + 0.08, 1.03), 0.068, 0.065, mats["dark_trim"], segs=20, axis="Y", bevel=0.012)
        add_round_lamp_disc(f"AuxSpot_Lens_{st}", (sx, Y_FRONT + 0.116, 1.03), 0.060, (0, 1, 0), mats["headlight_crystal"], segs=22)

    # Slatted G-Class front grille (flush with fenders!) + recessed round crystal headlights + wire stone guards!
    add_box("Front_Mask_Bezel", (0.0, Y_FRONT - 0.10, 1.12), (1.50, 0.10, 0.44), mats["dark_trim"], bevel=0.02)
    add_box("Front_Grille_Mesh", (0.0, Y_FRONT - 0.11, 1.12), (0.94, 0.03, 0.36), mats["radiator"])
    for k in range(5):
        add_box(f"Front_Grille_Slat_{k}", (0.0, Y_FRONT - 0.055, 0.98 + k * 0.070), (0.94, 0.032, 0.024), mats["dark_trim"], bevel=0.005)
    add_cyl("Front_Grille_EmblemRing", (0.0, Y_FRONT - 0.042, 1.12), 0.078, 0.018, mats["chrome"], segs=24, axis="Y", bevel=0.004)
    add_cyl("Front_Grille_EmblemCore", (0.0, Y_FRONT - 0.048, 1.12), 0.066, 0.012, mats["dark_trim"], segs=20, axis="Y")

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        hx = sx * 0.560
        # Recessed headlight pod + chrome bezel ring + crystal lens (exact Headlight_L/R!)
        add_cyl(f"Headlight_Pod_{st}", (hx, Y_FRONT - 0.11, 1.12), 0.125, 0.10, mats["dark_trim"], segs=24, axis="Y", bevel=0.012)
        add_cyl(f"Headlight_Ring_{st}", (hx, Y_FRONT - 0.068, 1.12), 0.118, 0.022, mats["chrome"], segs=24, axis="Y", bevel=0.005)
        add_round_lamp_disc(f"Headlight_{st}", (hx, Y_FRONT - 0.062, 1.12), 0.108, (0, 1, 0), mats["headlight_crystal"], segs=24)
        # Black steel wire stone-guard cage in front of round headlight!
        add_tube_path(
            f"Headlight_GuardFrame_{st}",
            [(hx - 0.135, Y_FRONT - 0.02, 1.00), (hx + 0.135, Y_FRONT - 0.02, 1.00),
             (hx + 0.135, Y_FRONT - 0.02, 1.24), (hx - 0.135, Y_FRONT - 0.02, 1.24)],
            0.007, mats["steel"], segs=8, closed=True,
        )
        for gi in range(4):
            gz = 1.04 + gi * 0.052
            add_cyl(f"Headlight_GuardBarH_{st}_{gi}", (hx, Y_FRONT - 0.02, gz), 0.0045, 0.27, mats["steel"], segs=6, axis="X")
        for gi in (-1, 0, 1):
            add_cyl(f"Headlight_GuardBarV_{st}_{gi+1}", (hx + gi * 0.07, Y_FRONT - 0.02, 1.12), 0.0045, 0.24, mats["steel"], segs=6, axis="Z")

    # =========================================================================
    # 6. REAR STEEL BUMPER, TAILLIGHTS, TOW PINTLE & ARTICULATED TAILGATE + SPARE
    # =========================================================================
    add_box("Bumper_Rear_Steel", (0.0, Y_REAR + 0.02, 0.70), (W + 0.06, 0.24, 0.22), mats["steel"], bevel=0.018, segs=3)
    add_box("Rear_TowReceiver", (0.0, Y_REAR - 0.10, 0.64), (0.14, 0.14, 0.12), mats["steel"], bevel=0.01)
    add_cyl("Rear_TowBall", (0.0, Y_REAR - 0.15, 0.72), 0.032, 0.06, mats["chrome"], segs=16, axis="Z", bevel=0.015)
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Taillight_Pod_{st}", (sx * 0.78, Y_REAR - 0.02, 0.99), (0.24, 0.075, 0.26), mats["dark_trim"], bevel=0.012)
        add_box(f"Taillight_Red_{st}", (sx * 0.78, Y_REAR - 0.052, 0.93), (0.20, 0.028, 0.10), mats["taillight"], bevel=0.006)
        add_box(f"Taillight_Amber_{st}", (sx * 0.78, Y_REAR - 0.052, 1.04), (0.20, 0.028, 0.075), mats["amber"], bevel=0.006)
        add_box(f"Taillight_Rev_{st}", (sx * 0.60, Y_REAR - 0.052, 0.93), (0.09, 0.028, 0.09), mats["reverse"], bevel=0.006)
        # Rear D-shackles (oriented rearward -Y via box clevis + tube)
        add_box(f"TowShackle_R{st}", (sx * 0.56, Y_REAR - 0.11, 0.70), (0.065, 0.09, 0.10), mats["red_accent"], bevel=0.014)

    # Articulated Side-Swinging Tailgate (Trunk_Pivot) + Swing-Away Full-Size Spare Wheel!
    tp = make_empty("Trunk_Pivot", (0.850, -2.265, 1.320))
    add_box("Trunk_Gate_Lower", (0.0, Y_REAR + 0.06, 1.12), (1.58, 0.085, 0.64), mats["paint"], tp, bevel=0.018)
    add_box("Trunk_Gate_UpperFrame", (0.0, Y_REAR + 0.06, 1.71), (1.58, 0.075, 0.58), mats["paint"], tp, bevel=0.016)
    add_box("Trunk_Gate_WindowGlass", (0.0, Y_REAR + 0.05, 1.71), (1.28, 0.018, 0.44), mats["glass_tint"], tp)
    # External rear gate hinges on right D-pillar + latch handle + rear plate KS OR 404
    for hz in (0.96, 1.56):
        add_box(f"Trunk_Hinge_{int(hz*10)}", (0.82, Y_REAR + 0.01, hz), (0.10, 0.04, 0.055), mats["steel"], tp, bevel=0.006)
    add_box("Trunk_PlateHolder", (-0.42, Y_REAR + 0.008, 1.00), (0.50, 0.02, 0.12), mats["dark_trim"], tp, bevel=0.005)
    add_decal_quad("Trunk_Plate_KSOR404", (-0.42, Y_REAR - 0.006, 1.00), 0.48, 0.106, (0, -1, 0), mat_plate, tp)
    add_box("Trunk_Handle", (-0.64, Y_REAR - 0.005, 1.24), (0.14, 0.04, 0.05), mats["dark_trim"], tp, bevel=0.008)
    # Heavy swing-away carrier arm + full-size mud-terrain spare wheel on beadlock rim!
    add_tube_path(
        "Trunk_SpareCarrierArm",
        [(0.78, Y_REAR - 0.02, 1.08), (0.14, Y_REAR - 0.08, 1.08), (0.14, Y_REAR - 0.12, 1.36)],
        0.028, mats["steel"], tp, segs=12,
    )
    spare_p = make_empty("Trunk_SpareMount", (0.14, Y_REAR - 0.19, 1.36), parent=tp, rot=(0.0, 0.0, -math.pi * 0.5))
    build_detailed_wheel(
        "Spare", (0.14, Y_REAR - 0.19, 1.36), WR * 0.94, 0.29, mats,
        steer=False, style="beadlock", rim_mat=mats["wheel_dark"],
        parent_override=spare_p, create_pivots=False,
    )

    # =========================================================================
    # 7. ARTICULATED SCULPTED POWER-DOME HOOD (Hood_Pivot) & 4 EXPOSED-HINGE DOORS
    # =========================================================================
    hp = make_empty("Hood_Pivot", (0.0, 1.080, 1.360))
    hood_secs = []
    for t in (0.0, 0.35, 0.72, 1.0):
        yy = 1.08 + t * 1.15
        zz = 1.39 - t * 0.035
        hw = 0.76 - t * 0.03
        hood_secs.append([
            (-hw, yy, zz - 0.04),
            (-hw, yy, zz),
            (-0.42, yy, zz + 0.035),
            ( 0.00, yy, zz + 0.045),
            (+0.42, yy, zz + 0.035),
            (+hw, yy, zz),
            (+hw, yy, zz - 0.04),
        ])
    add_loft_sections("Hood_Outer_Skin", hood_secs, mats["paint"], hp, smooth=True, edge_split_deg=34.0)
    # Recessed black cowl air intake louver vents on hood + heavy rubber hood latches
    for sx in (-0.34, 0.34):
        add_box(f"Hood_Vent_{'R' if sx > 0 else 'L'}", (sx, 1.24, 1.425), (0.34, 0.14, 0.018), mats["dark_trim"], hp, bevel=0.005)
        add_box(f"Hood_Latch_{'R' if sx > 0 else 'L'}", (sx * 2.15, 2.08, 1.34), (0.032, 0.085, 0.042), mats["dark_trim"], hp, bevel=0.006)

    # 4 Articulated Doors (Door_FL/FR/RL/RR_Pivot) with exposed external hinges, door cards & mirrors!
    for tag, sx, y0, y1 in (("FL", -1.0, 0.94, -0.02), ("FR", 1.0, 0.94, -0.02), ("RL", -1.0, -0.08, -1.00), ("RR", 1.0, -0.08, -1.00)):
        ym = 0.5 * (y0 + y1)
        dl = abs(y0 - y1)
        dp = make_empty(f"Door_{tag}_Pivot", (sx * 0.920, y0, 1.120))
        add_box(f"Door_{tag}_Skin", (sx * 0.925, ym, 1.09), (0.075, dl, 0.68), mats["paint"], dp, bevel=0.016, segs=3)
        add_box(f"Door_{tag}_InnerCard", (sx * 0.875, ym, 1.09), (0.035, dl - 0.06, 0.60), mats["interior"], dp, bevel=0.012)
        add_box(f"Door_{tag}_Armrest", (sx * 0.845, ym - 0.04, 1.14), (0.055, 0.38, 0.052), mats["dark_trim"], dp, bevel=0.012)
        add_box(f"Door_{tag}_RubStrip", (sx * 0.968, ym, 1.15), (0.025, dl - 0.01, 0.055), mats["dark_trim"], dp, bevel=0.005)
        # Window surround frame + tinted door glass
        add_box(f"Door_{tag}_FrameTop", (sx * 0.915, ym, 1.97), (0.058, dl, 0.065), mats["paint"], dp, bevel=0.01)
        add_box(f"Door_{tag}_FrameRear", (sx * 0.915, y1 + 0.03, 1.70), (0.055, 0.055, 0.56), mats["paint"], dp, bevel=0.008)
        add_box(f"Door_{tag}_FrameFront", (sx * 0.915, y0 - 0.03, 1.70), (0.055, 0.055, 0.56), mats["paint"], dp, bevel=0.008)
        add_box(f"Door_{tag}_Glass", (sx * 0.915, ym, 1.70), (0.014, dl - 0.12, 0.52), mats["glass"] if tag in ("FL", "FR") else mats["glass_tint"], dp)
        # Classic push-button external G-Class handle & 2 exposed external barrel hinges!
        add_box(f"Door_{tag}_Handle", (sx * 0.978, y1 + 0.14, 1.24), (0.036, 0.155, 0.042), mats["dark_trim"], dp, bevel=0.008)
        for hz in (0.94, 1.32):
            add_box(f"Door_{tag}_ExtHinge_{int(hz*100)}", (sx * 0.965, y0 - 0.03, hz), (0.036, 0.075, 0.044), mats["steel"], dp, bevel=0.006)
            add_cyl(f"Door_{tag}_HingePin_{int(hz*100)}", (sx * 0.978, y0 - 0.01, hz), 0.011, 0.055, mats["steel_bright"], dp, segs=10, axis="Z")
        # Heavy rectangular G-Class wing mirrors on front doors
        if tag in ("FL", "FR"):
            add_box(f"Door_{tag}_MirrorStalk", (sx * 1.03, 0.80, 1.46), (0.14, 0.045, 0.055), mats["dark_trim"], dp, bevel=0.01)
            add_box(f"Door_{tag}_MirrorHousing", (sx * 1.12, 0.80, 1.54), (0.075, 0.085, 0.24), mats["dark_trim"], dp, bevel=0.018, segs=3)
            add_box(f"Door_{tag}_MirrorGlass", (sx * 1.12, 0.755, 1.54), (0.062, 0.010, 0.21), mats["mirror"], dp)

    # =========================================================================
    # 8. EXPEDITION CABIN INTERIOR, ROLL CAGE, DIFF-LOCK CONSOLE & SEATS
    # =========================================================================
    # Rugged flat-top G-Class dashboard + passenger expedition steel grab handle!
    add_box("Interior_DashMain", (0.0, 0.92, Z_FLOOR + 0.68), (W - 0.24, 0.44, 0.34), mats["interior"], bevel=0.025, segs=3)
    add_box("Interior_ClusterHood", (-0.44, 0.85, Z_FLOOR + 0.88), (0.50, 0.30, 0.16), mats["interior"], bevel=0.022, segs=2)
    add_decal_quad("Interior_Cluster_VDO", (-0.44, 0.715, Z_FLOOR + 0.87), 0.44, 0.155, (0.0, -0.99, 0.14), mat_cluster)
    # Passenger dashboard grab bar
    add_tube_path(
        "Interior_PassGrabBar",
        [(0.26, 0.72, Z_FLOOR + 0.76), (0.28, 0.65, Z_FLOOR + 0.76), (0.72, 0.65, Z_FLOOR + 0.76), (0.74, 0.72, Z_FLOOR + 0.76)],
        0.018, mats["dark_trim"], segs=12,
    )
    # Center console + Topo GPS NavScreen (exact DriveSim name!) + Gear & Low-Range Transfer Levers
    add_box("Interior_CenterConsole", (0.0, 0.68, Z_FLOOR + 0.32), (0.30, 0.66, 0.48), mats["interior"], bevel=0.018)
    add_box("NavScreen_Bezel", (0.0, 0.708, 1.410), (0.27, 0.04, 0.175), mats["dark_trim"], bevel=0.008)
    add_decal_quad("NavScreen", (0.0, 0.686, 1.410), 0.24, 0.148, (0, -1, 0), mats["navscreen"])
    # Main 5-speed shifter + 4H/N/4L low-range transfer lever
    add_cyl("Interior_GearShifter", (-0.05, 0.56, Z_FLOOR + 0.52), 0.011, 0.28, mats["steel_bright"], segs=10, axis="Z", rot=(-0.14, 0, 0))
    add_cyl("Interior_GearKnob", (-0.05, 0.54, Z_FLOOR + 0.66), 0.026, 0.052, mats["dark_trim"], segs=14, axis="Z", bevel=0.014)
    add_cyl("Interior_TransferLever", (+0.07, 0.60, Z_FLOOR + 0.48), 0.010, 0.22, mats["steel_bright"], segs=10, axis="Z", rot=(0.12, 0, 0))
    add_cyl("Interior_TransferKnob", (+0.07, 0.62, Z_FLOOR + 0.60), 0.022, 0.044, mats["red_accent"], segs=14, axis="Z", bevel=0.012)

    # Steering wheel at exact SteeringWheel_Pivot=(-0.440, 0.560, 1.440)
    build_steering_wheel_detailed((-0.440, 0.560, 1.440), tilt_rad=-0.34, mats=mats, radius=0.190, spokes=3)

    # Bolstered front bucket seats + rear 3-seat expedition bench
    add_bolstered_seat("FL", -0.44, 0.16, Z_FLOOR, mats, width=0.48)
    add_bolstered_seat("FR", +0.44, 0.16, Z_FLOOR, mats, width=0.48)
    add_box("Seat_RearBench_Cushion", (0.0, -0.68, Z_FLOOR + 0.30), (1.42, 0.48, 0.14), mats["seat"], bevel=0.032, segs=3)
    add_box("Seat_RearBench_Back", (0.0, -0.92, Z_FLOOR + 0.68), (1.42, 0.13, 0.58), mats["seat"], rot=(0.14, 0, 0), bevel=0.032, segs=3)
    for rx in (-0.46, 0.0, 0.46):
        add_box(f"Seat_Rear_HR_{int((rx+1)*10)}", (rx, -0.98, Z_FLOOR + 1.04), (0.24, 0.10, 0.16), mats["seat"], bevel=0.025)

    # Internal Tubular Steel Expedition Roll Cage / Roll Bar behind B & C pillars!
    add_tube_path(
        "Interior_RollBar_Main",
        [(-0.78, -0.10, Z_FLOOR + 0.06), (-0.78, -0.10, 1.90), (0.78, -0.10, 1.90), (0.78, -0.10, Z_FLOOR + 0.06)],
        0.028, mats["steel"], segs=12,
    )
    add_tube_path(
        "Interior_RollBar_Rear",
        [(-0.78, -1.04, Z_FLOOR + 0.06), (-0.78, -1.04, 1.90), (0.78, -1.04, 1.90), (0.78, -1.04, Z_FLOOR + 0.06)],
        0.026, mats["steel"], segs=12,
    )
    for sx in (-0.78, 0.78):
        add_tube_path(f"Interior_RollBar_Top_{'R' if sx > 0 else 'L'}", [(sx, -0.10, 1.90), (sx, -1.04, 1.90)], 0.026, mats["steel"], segs=10)
    add_tube_path("Interior_RollBar_Diag", [(-0.76, -0.10, 1.88), (0.76, -1.04, Z_FLOOR + 0.18)], 0.024, mats["steel"], segs=10)

    # =========================================================================
    # 9. 4 DEEP-LUG MUD-TERRAIN TIRES ON HEAVY BEADLOCK RIMS (EXACT PIVOTS)
    # =========================================================================
    build_detailed_wheel("FL", (-HX_WHEEL, Y_FA, WR), WR, 0.31, mats, steer=True, style="beadlock", rim_mat=mats["wheel_dark"])
    build_detailed_wheel("FR", (+HX_WHEEL, Y_FA, WR), WR, 0.31, mats, steer=True, style="beadlock", rim_mat=mats["wheel_dark"])
    build_detailed_wheel("RL", (-HX_WHEEL, Y_RA, WR), WR, 0.31, mats, steer=False, style="beadlock", rim_mat=mats["wheel_dark"])
    build_detailed_wheel("RR", (+HX_WHEEL, Y_RA, WR), WR, 0.31, mats, steer=False, style="beadlock", rim_mat=mats["wheel_dark"])

    save_blend_and_export_lods("offroad_4x4", lod_caps=(50000, 15000, 4000))


if __name__ == "__main__":
    build_offroad_4x4()
