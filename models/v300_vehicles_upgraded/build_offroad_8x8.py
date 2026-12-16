#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
High-detail PBR builder for DriveSim v3.0.0 `offroad_8x8`:
  Extreme 8x8 Heavy Off-Road Recovery & Arctic Rescue Truck (MAN HX / Tatra 813 8x8 style).

Preserves 100% exact ExpVehicleRig pivot names & world coordinates:
  Wheel_FL_Steer_Pivot / Wheel_FL_Spin_Pivot
  Wheel_FR_Steer_Pivot / Wheel_FR_Spin_Pivot
  Wheel_ML_Steer_Pivot / Wheel_ML_Spin_Pivot
  Wheel_MR_Steer_Pivot / Wheel_MR_Spin_Pivot
  Wheel_RL_Spin_Pivot, Wheel_RR_Spin_Pivot
  Wheel_RL2_Spin_Pivot, Wheel_RR2_Spin_Pivot
  Door_FL_Pivot, Door_FR_Pivot, Door_RL_Pivot, Door_RR_Pivot
  SteeringWheel_Pivot, Headlight_L, Headlight_R, NavScreen
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
from mathutils import Vector

from common_pbr import (
    add_bolstered_seat,
    add_box,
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

# Exact offroad_8x8 dimensions matching original GLB & ExpVehicleRig 4 axles
L = 8.400
W = 2.520
HW = W * 0.5          # 1.260
Y_FRONT = L * 0.5     # +4.200
Y_REAR = -L * 0.5     # -4.200
WR = 0.620
W_TIRE = 0.420
HX_WHEEL = 1.042
Z_FRAME = WR + 0.340  # 0.960
Z_CAB_FLOOR = Z_FRAME + 0.260  # 1.220

AXLES = [
    ("FL", "FR", +2.850, True),
    ("ML", "MR", +1.350, True),
    ("RL", "RR", -1.550, False),
    ("RL2", "RR2", -3.050, False),
]


def add_coil_spring(name, cx, cy, z_bot, z_top, radius, wire_r, turns, mat):
    pts = []
    total = int(turns * 10)
    for k in range(total + 1):
        t = k / total
        ang = t * turns * 2.0 * math.pi
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang), z_bot + (z_top - z_bot) * t))
    return add_tube_path(name, pts, wire_r, mat, segs=7)


def add_sculpted_canvas_tarp_cargo(name, cx, cy, cz, sx, sy, sz, mat):
    """Build an organically draped multi-fold canvas-tarped expedition cargo stack."""
    bm = bmesh.new()
    nx, ny, nz = 8, 10, 6
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    # Create grid cube and displace top/side surfaces with natural fabric fold waves
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=5, use_grid_fill=True)
    for v in bm.verts:
        px = v.co.x * sx
        py = v.co.y * sy
        pz = v.co.z * sz
        # Slightly pinched top edge + soft draped fabric folds
        t_z = (v.co.z + 0.5)
        taper = 1.0 - 0.14 * (t_z ** 1.6)
        fold = 0.025 * math.sin(py * 9.5 + px * 4.2) + 0.016 * math.cos(px * 11.0 - py * 5.0)
        crown = 0.055 * (1.0 - (v.co.x * 2.0) ** 2) * t_z
        v.co = Vector((px * taper + fold * 0.6, py * taper + fold * 0.4, pz + crown + fold * 0.5 * t_z))
    return finish_mesh_obj(name, bm, (cx, cy, cz), mat, smooth=True, edge_split_deg=55.0, uv_scale=0.85)


def build_offroad_8x8():
    clear_scene()
    mats = build_common_palette(
        (0.12, 0.23, 0.38),  # Deep Arctic Rescue Navy Steel
        paint_tex="truck8x8_paint_albedo.png",
        paint_metallic=0.28,
        paint_roughness=0.38,
        paint_coat=0.34,
    )
    mat_plate = make_plate_mat("ks_or_808")
    mat_cluster = make_pbr_mat(
        "HeavyTruck_Cluster", (0.9, 0.9, 0.9), roughness=0.20,
        albedo_tex="heavy_truck_cluster.png", emit_from_albedo=True, emission_strength=0.62,
    )

    # =========================================================================
    # 1. MASSIVE 4-AXLE LADDER CHASSIS, 4 PORTAL AXLES, BOGIES & SIDE TANKS
    # =========================================================================
    for sx in (-0.48, 0.48):
        st = "R" if sx > 0 else "L"
        add_box(f"Chassis_Rail_{st}", (sx, 0.0, Z_FRAME), (0.17, L - 0.32, 0.27), mats["steel"], bevel=0.016)
        # Heavy rear tandem bogie leaf pack bridging axles 3 & 4 (-1.55 and -3.05)
        add_box(f"RearBogie_Leaf_{st}", (sx * 1.18, -2.30, WR + 0.20), (0.13, 1.66, 0.15), mats["steel"], bevel=0.014)
        add_cyl(f"RearBogie_Hub_{st}", (sx * 1.18, -2.30, WR + 0.17), 0.12, 0.20, mats["orange_rescue"], segs=16, axis="X", bevel=0.012)
    for cy in (Y_REAR + 0.30, -3.05, -2.30, -1.55, -0.35, 0.45, 1.35, 2.10, 2.85, Y_FRONT - 0.40):
        add_box(f"Chassis_Cross_{int((cy+5)*10)}", (0.0, cy, Z_FRAME), (1.14, 0.14, 0.20), mats["steel"], bevel=0.012)

    for pL, pR, ay, is_steer in AXLES:
        add_cyl(f"Axle_Tube_{pL}", (0.0, ay, WR), 0.100, W - 0.62, mats["steel"], segs=18, axis="X")
        add_cyl(f"Diff_Housing_{pL}", (0.0, ay, WR), 0.225, 0.36, mats["steel"], segs=20, axis="Y", bevel=0.045)
        for sx in (-1.0, 1.0):
            add_box(f"Portal_Box_{pL}_{'R' if sx > 0 else 'L'}", (sx * 0.80, ay, WR + 0.04), (0.15, 0.20, 0.26), mats["steel"], bevel=0.014)
        if is_steer:
            # Twin-steer front axles: red helical coil springs + yellow shocks + steering tie-rods!
            for sx in (-0.56, 0.56):
                st = "R" if sx > 0 else "L"
                add_coil_spring(f"SteerCoil_{pL}_{st}", sx, ay, WR + 0.10, WR + 0.44, 0.085, 0.015, 5.5, mats["red_accent"])
                add_cyl(f"SteerShock_{pL}_{st}", (sx * 1.24, ay - 0.16, WR + 0.28), 0.035, 0.38, mats["yellow_accent"], segs=12, axis="Z", bevel=0.006)
            add_tube_path(f"SteerTieRod_{pL}", [(-0.84, ay - 0.20, WR + 0.02), (0.84, ay - 0.20, WR + 0.02)], 0.025, mats["steel_bright"], segs=8)

    # Central transfer case & 4 heavy driveshafts + dual side armored fuel tanks & air tanks
    add_box("Transfer_Case_8x8", (0.0, -0.05, Z_FRAME - 0.12), (0.52, 0.72, 0.40), mats["engine_alu"], bevel=0.03)
    add_tube_path("Driveshaft_A2", [(0.0, 0.30, Z_FRAME - 0.14), (0.0, 1.18, WR + 0.05)], 0.048, mats["steel"], segs=10)
    add_tube_path("Driveshaft_A1", [(0.0, 1.54, WR + 0.08), (0.0, 2.68, WR + 0.06)], 0.045, mats["steel"], segs=10)
    add_tube_path("Driveshaft_A3", [(0.0, -0.40, Z_FRAME - 0.14), (0.0, -1.38, WR + 0.05)], 0.048, mats["steel"], segs=10)
    add_tube_path("Driveshaft_A4", [(0.0, -1.72, WR + 0.08), (0.0, -2.88, WR + 0.06)], 0.045, mats["steel"], segs=10)

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"FuelTank_Armored_{st}", (sx * (HW - 0.38), -0.10, Z_FRAME - 0.08), (0.52, 1.38, 0.46), mats["steel"], bevel=0.028)
        for sy in (-0.52, -0.10, 0.32):
            add_box(f"FuelStrap_{st}_{int((sy+2)*10)}", (sx * (HW - 0.38), sy, Z_FRAME - 0.08), (0.54, 0.042, 0.48), mats["dark_trim"])
        # Heavy front twin-steer mudguards & rear tandem mudguards + rubber mudflaps!
        add_box(f"Fender_FrontTandem_{st}", (sx * (HW - 0.14), 2.10, WR + 0.65), (0.50, 2.94, 0.07), mats["dark_trim"], bevel=0.016)
        add_box(f"Fender_RearTandem_{st}", (sx * (HW - 0.14), -2.30, WR + 0.65), (0.50, 2.94, 0.07), mats["dark_trim"], bevel=0.016)
        add_box(f"Mudflap_Front_{st}", (sx * HX_WHEEL, 0.64, 0.52), (0.46, 0.025, 0.52), mats["rubber_seal"], bevel=0.006)
        add_box(f"Mudflap_Rear_{st}", (sx * HX_WHEEL, -3.76, 0.52), (0.46, 0.025, 0.52), mats["rubber_seal"], bevel=0.006)

    # =========================================================================
    # 2. BEVELED ARMORED 4-DOOR CREW CAB, TWIN ROOF BEACONS & FLOODLIGHT CAGE
    # =========================================================================
    y_cab_f = Y_FRONT - 0.18   # +4.020
    cab_len = 2.950
    y_cab_r = y_cab_f - cab_len  # +1.070
    z_cab_top = Z_CAB_FLOOR + 1.58  # 2.800
    y_cab_mid = 0.5 * (y_cab_f + y_cab_r)

    add_box("Cab_Floor", (0.0, y_cab_mid, Z_CAB_FLOOR), (W - 0.14, cab_len, 0.13), mats["interior"], bevel=0.015)
    # Sculpted armored beveled tactical cab nose (MAN HX / Tatra 813 faceted nose!)
    nose_secs = []
    for x_off in (-HW + 0.06, -HW + 0.18, -0.82, 0.0, +0.82, +HW - 0.18, +HW - 0.06):
        tuck = 0.09 if abs(x_off) > 1.12 else 0.0
        nose_secs.append([
            (x_off, y_cab_f - 0.36, Z_CAB_FLOOR - 0.04),
            (x_off, y_cab_f + 0.04 - tuck, Z_CAB_FLOOR + 0.04),
            (x_off, y_cab_f + 0.10 - tuck, Z_CAB_FLOOR + 0.54),
            (x_off, y_cab_f - 0.06 - tuck, Z_CAB_FLOOR + 0.88),
            (x_off, y_cab_f - 0.36, Z_CAB_FLOOR + 0.88),
        ])
    add_loft_sections("Cab_ArmoredNose", nose_secs, mats["paint"], smooth=True, edge_split_deg=34.0, uv_scale=0.55)
    add_box("Cab_RearWall", (0.0, y_cab_r + 0.08, Z_CAB_FLOOR + 0.78), (W - 0.10, 0.15, 1.56), mats["paint"], bevel=0.025)
    add_box("Cab_RearWindow", (0.0, y_cab_r + 0.01, Z_CAB_FLOOR + 1.18), (1.12, 0.035, 0.38), mats["glass_tint"])

    # Faceted chamfered crew cab roof + protective steel expedition cage + TWIN amber beacon bars + 4 floodlights!
    roof_secs = []
    for yy in (y_cab_r + 0.04, y_cab_r + 0.80, y_cab_mid, y_cab_f - 0.75, y_cab_f - 0.22):
        roof_secs.append([
            (-HW + 0.06, yy, z_cab_top - 0.09),
            (-HW + 0.20, yy, z_cab_top + 0.02),
            ( 0.00,      yy, z_cab_top + 0.06),
            (+HW - 0.20, yy, z_cab_top + 0.02),
            (+HW - 0.06, yy, z_cab_top - 0.09),
        ])
    add_loft_sections("Cab_Roof_Armored", roof_secs, mats["paint"], smooth=True, edge_split_deg=34.0, uv_scale=0.55)
    add_cyl("Cab_RoofHatch", (0.48, y_cab_mid - 0.18, z_cab_top + 0.07), 0.32, 0.07, mats["steel"], segs=20, axis="Z", bevel=0.015)

    # Protective tubular roof cage + TWIN amber warning beacon bars (front & rear of roof)!
    cage_pts = [
        (-1.02, y_cab_f - 0.36, z_cab_top + 0.18), (1.02, y_cab_f - 0.36, z_cab_top + 0.18),
        ( 1.02, y_cab_r + 0.18, z_cab_top + 0.18), (-1.02, y_cab_r + 0.18, z_cab_top + 0.18),
    ]
    add_tube_path("RoofCage_Perimeter", cage_pts, 0.024, mats["steel"], segs=10, closed=True)
    for bi, by_b in enumerate((y_cab_f - 0.50, y_cab_r + 0.42)):
        add_box(f"Roof_BeaconBase_{bi}", (0.0, by_b, z_cab_top + 0.085), (1.56, 0.24, 0.05), mats["steel"], bevel=0.008)
        add_box(f"Roof_BeaconBar_{bi}", (0.0, by_b, z_cab_top + 0.160), (1.52, 0.20, 0.115), mats["amber"], bevel=0.020, segs=3)
    # 4 arctic forward LED roof floodlamps on front cage bar + twin comms whip antennas
    for fx in (-0.72, -0.26, +0.26, +0.72):
        add_box(f"Roof_FloodHousing_{int((fx+1)*100)}", (fx, y_cab_f - 0.28, z_cab_top + 0.20), (0.19, 0.10, 0.11), mats["dark_trim"], bevel=0.014)
        add_box(f"Roof_FloodLens_{int((fx+1)*100)}", (fx, y_cab_f - 0.225, z_cab_top + 0.20), (0.16, 0.02, 0.08), mats["headlight_led"])
    for sx in (-1.00, 1.00):
        add_cyl(f"Roof_CommsAntenna_{'R' if sx > 0 else 'L'}", (sx, y_cab_r + 0.22, z_cab_top + 0.68), 0.008, 1.02, mats["dark_trim"], segs=8, axis="Z")

    # Armored slatted radiator grille + twin-pane armored windshield + sun visor with 5 amber clearance lamps
    add_box("Front_Grille_Armor", (0.0, y_cab_f + 0.085, Z_CAB_FLOOR + 0.44), (1.66, 0.07, 0.52), mats["dark_trim"], bevel=0.016)
    add_box("Front_Grille_Mesh", (0.0, y_cab_f + 0.075, Z_CAB_FLOOR + 0.44), (1.56, 0.03, 0.44), mats["radiator"])
    for k in range(6):
        add_box(f"Front_Grille_Slat_{k}", (0.0, y_cab_f + 0.115, Z_CAB_FLOOR + 0.26 + k * 0.072), (1.56, 0.028, 0.024), mats["steel"], bevel=0.004)
    # Rescue orange accent stripe across cab brow & flanks!
    add_box("Cab_RescueStripe_Front", (0.0, y_cab_f + 0.06, Z_CAB_FLOOR + 0.78), (W - 0.28, 0.04, 0.095), mats["orange_rescue"], bevel=0.008)

    add_box("Windscreen_Seal", (0.0, y_cab_f - 0.18, Z_CAB_FLOOR + 1.18), (W - 0.30, 0.06, 0.66), mats["rubber_seal"], rot=(+0.15, 0, 0), bevel=0.01)
    add_box("Windscreen_Glass", (0.0, y_cab_f - 0.178, Z_CAB_FLOOR + 1.18), (W - 0.38, 0.022, 0.59), mats["glass"], rot=(+0.15, 0, 0))
    add_box("Windscreen_ArmorMullion", (0.0, y_cab_f - 0.17, Z_CAB_FLOOR + 1.18), (0.06, 0.045, 0.62), mats["paint"], rot=(+0.15, 0, 0))
    for wx in (-0.56, 0.24):
        add_tube_path(f"Wiper_{'R' if wx > 0 else 'L'}", [(wx, y_cab_f - 0.06, Z_CAB_FLOOR + 0.90), (wx + 0.26, y_cab_f - 0.14, Z_CAB_FLOOR + 1.14), (wx + 0.50, y_cab_f - 0.15, Z_CAB_FLOOR + 1.18)], 0.011, mats["dark_trim"], segs=8)

    add_box("Cab_SunVisor", (0.0, y_cab_f - 0.02, z_cab_top - 0.04), (W - 0.22, 0.32, 0.068), mats["dark_trim"], rot=(0.24, 0, 0), bevel=0.014)
    for k in range(5):
        add_box(f"Roof_MarkerLamp_{k}", (-0.84 + k * 0.42, y_cab_f + 0.09, z_cab_top - 0.01), (0.088, 0.042, 0.036), mats["amber"], bevel=0.008)

    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Cab_APillar_{st}", (sx * (HW - 0.10), y_cab_f - 0.18, Z_CAB_FLOOR + 1.18), (0.14, 0.15, 0.76), mats["paint"], rot=(+0.15, 0, 0), bevel=0.016)
        add_box(f"Cab_BPillar_{st}", (sx * (HW - 0.10), y_cab_f - 1.36, Z_CAB_FLOOR + 0.78), (0.13, 0.13, 1.48), mats["paint"], bevel=0.014)
        add_box(f"Cab_RearSide_{st}", (sx * (HW - 0.10), y_cab_r + 0.36, Z_CAB_FLOOR + 0.78), (0.15, 0.62, 1.50), mats["paint"], bevel=0.018)
        # Side folding steel entry steps behind front wheel
        for sz_i, sz in enumerate((Z_CAB_FLOOR - 0.28, Z_CAB_FLOOR - 0.56)):
            add_box(f"Cab_Step_{st}_{sz_i}", (sx * (HW - 0.05), y_cab_f - 1.88, sz), (0.18, 0.58, 0.045), mats["diamond_plate"], bevel=0.008)

    # Massive Angled Tactical Front Bumper + Ribbed Skid Plate + TWIN Winch Fairleads + Quad Crystal Lamps!
    add_box("Bumper_Front_Tactical", (0.0, Y_FRONT - 0.02, Z_FRAME + 0.06), (W + 0.10, 0.42, 0.38), mats["steel"], bevel=0.024, segs=3)
    add_box("Front_SkidPlate_Arctic", (0.0, Y_FRONT - 0.24, Z_FRAME - 0.22), (1.32, 0.72, 0.055), mats["diamond_plate"], rot=(0.42, 0, 0), bevel=0.01)
    # TWIN Hydraulic Recovery Winches & Fairleads side-by-side!
    add_winch_assembly("Winch_Front_L", (-0.30, Y_FRONT + 0.08, Z_FRAME + 0.10), 0.34, 0.092, mats)
    add_winch_assembly("Winch_Front_R", (+0.30, Y_FRONT + 0.08, Z_FRAME + 0.10), 0.34, 0.092, mats)
    add_box("Plate_Holder_Front", (0.0, Y_FRONT + 0.21, Z_FRAME - 0.08), (0.52, 0.018, 0.12), mats["dark_trim"], bevel=0.004)
    add_decal_quad("Plate_Front_KSOR808", (0.0, Y_FRONT + 0.224, Z_FRAME - 0.08), 0.50, 0.108, (0, 1, 0), mat_plate)
    # Heavy tactical brush-guard bars across nose
    add_tube_path(
        "Bullbar_Tactical",
        [(-0.92, Y_FRONT + 0.16, Z_FRAME + 0.24), (-0.86, Y_FRONT + 0.16, Z_CAB_FLOOR + 0.80),
         ( 0.86, Y_FRONT + 0.16, Z_CAB_FLOOR + 0.80), ( 0.92, Y_FRONT + 0.16, Z_FRAME + 0.24)],
        0.042, mats["steel"], segs=12,
    )
    add_cyl("Bullbar_CrossMid", (0.0, Y_FRONT + 0.16, Z_CAB_FLOOR + 0.48), 0.030, 1.72, mats["steel"], segs=12, axis="X")
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_d_shackle(f"TowShackle_F{st}", (sx * 0.62, Y_FRONT + 0.21, Z_FRAME + 0.06), mats, scale=1.40)
        # Yellow-black hazard warning chevron plaques on bumper corners!
        add_decal_quad(f"Bumper_HazardChevron_{st}", (sx * 1.12, Y_FRONT + 0.195, Z_FRAME + 0.06), 0.28, 0.26, (0, 1, 0), mats["chevron_yb"])
        # Exact Headlight_L/R coordinates (-/+0.843, 4.180, 1.020) + inner fog lamp!
        hx = sx * 0.843
        add_cyl(f"Headlight_Pod_{st}", (hx, Y_FRONT - 0.02, Z_FRAME + 0.06), 0.128, 0.12, mats["dark_trim"], segs=22, axis="Y", bevel=0.012)
        add_round_lamp_disc(f"Headlight_{st}", (hx, Y_FRONT + 0.044, Z_FRAME + 0.06), 0.112, (0, 1, 0), mats["headlight_crystal"], segs=22)
        add_box(f"Front_AmberBlink_{st}", (sx * 1.08, Y_FRONT + 0.04, Z_FRAME + 0.20), (0.14, 0.06, 0.065), mats["amber"], bevel=0.008)

    # TWIN Vertical Exhaust Stacks with Perforated Heat Shields + TWIN Snorkels behind crew cab!
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        ex_x, ex_y = sx * (HW - 0.22), y_cab_r - 0.16
        add_cyl(f"Exhaust_Stack_{st}", (ex_x, ex_y, z_cab_top - 0.18), 0.056, 2.34, mats["chrome"], segs=16, axis="Z")
        add_cyl(f"Exhaust_Tip_{st}", (ex_x, ex_y - 0.04, z_cab_top + 1.00), 0.056, 0.16, mats["chrome"], segs=14, axis="Z", rot=(0.55, 0, 0))
        add_cyl(f"Exhaust_HeatShield_{st}", (ex_x, ex_y, z_cab_top - 0.26), 0.092, 1.44, mats["diamond_plate"], segs=18, axis="Z", bevel=0.008)
        for hz in (z_cab_top - 0.84, z_cab_top - 0.26, z_cab_top + 0.30):
            add_cyl(f"Exhaust_Clamp_{st}_{int(hz*100)}", (ex_x, ex_y, hz), 0.100, 0.032, mats["steel"], segs=16, axis="Z")
        # Twin cyclone air intakes inboard of exhaust stacks
        sn_x = sx * (HW - 0.50)
        add_cyl(f"Snorkel_Pipe_{st}", (sn_x, ex_y, z_cab_top - 0.14), 0.065, 1.72, mats["dark_trim"], segs=14, axis="Z")
        add_cyl(f"Snorkel_Cyclone_{st}", (sn_x, ex_y, z_cab_top + 0.74), 0.135, 0.16, mats["dark_trim"], segs=18, axis="Z", bevel=0.02)

    # =========================================================================
    # 3. SPARE WHEEL DAVIT CRANE, SIDE TOOL LOCKERS, TARPED CARGO & RECOVERY BOOM!
    # =========================================================================
    bed_f = y_cab_r - 0.26   # +0.810
    bed_r = Y_REAR + 0.08    # -4.120
    bed_l = bed_f - bed_r    # 4.930
    bed_mid = 0.5 * (bed_f + bed_r)
    z_bed = Z_FRAME + 0.30   # 1.260

    # Diamond-plate recovery deck + reinforced headache frame
    add_box("Recovery_Deck_Diamond", (0.0, bed_mid, z_bed), (W - 0.04, bed_l, 0.15), mats["diamond_plate"], bevel=0.016, uv_scale=0.5)
    add_box("Recovery_Headboard", (0.0, bed_f - 0.06, z_bed + 0.74), (W - 0.12, 0.10, 1.36), mats["steel"], bevel=0.016)

    # Hydraulic Spare Wheel Davit Crane + Full-Size 8x8 Oversized Spare Mud/Ice Wheel behind crew cab!
    ysp = bed_f - 0.42
    add_cyl("SpareCrane_Post", (-0.64, ysp, z_bed + 0.68), 0.068, 1.26, mats["yellow_accent"], segs=14, axis="Z", bevel=0.01)
    add_tube_path("SpareCrane_Arm", [(-0.64, ysp, z_bed + 1.26), (0.0, ysp, z_bed + 1.38), (0.0, ysp, z_bed + 1.12)], 0.055, mats["yellow_accent"], segs=10)
    add_cyl("SpareCrane_HydRam", (-0.36, ysp, z_bed + 0.92), 0.036, 0.68, mats["chrome"], segs=12, axis="Z", rot=(0, -0.68, 0))
    sp_p = make_empty("SpareWheel_Mount8x8", (0.0, ysp, z_bed + WR * 0.96), rot=(0.0, 0.0, -math.pi * 0.5))
    build_detailed_wheel(
        "Spare8x8", (0.0, ysp, z_bed + WR * 0.96), WR * 0.92, W_TIRE * 0.88, mats,
        steer=False, style="heavy", rim_mat=mats["wheel_dark"],
        parent_override=sp_p, create_pivots=False,
    )

    # Modular Left & Right Steel Side Tool Lockers with doors, T-latches, diamond-plate tops & hazard chevrons!
    locker_l = bed_l - 1.15
    locker_y = bed_mid - 0.36
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        lx = sx * (HW - 0.28)
        add_box(f"ToolLocker_Body_{st}", (lx, locker_y, z_bed + 0.44), (0.48, locker_l, 0.74), mats["paint"], bevel=0.022, segs=3)
        add_box(f"ToolLocker_TopPlate_{st}", (lx, locker_y, z_bed + 0.82), (0.50, locker_l + 0.02, 0.035), mats["diamond_plate"], bevel=0.008)
        add_box(f"ToolLocker_OrangeStripe_{st}", (sx * (HW - 0.03), locker_y, z_bed + 0.72), (0.02, locker_l - 0.06, 0.095), mats["orange_rescue"])
        # 3 distinct recessed locker compartment doors with chrome T-handles & rear yellow-black chevrons!
        for di in range(3):
            dy = locker_y - locker_l * 0.32 + di * (locker_l * 0.32)
            add_box(f"ToolLocker_Door_{st}_{di}", (sx * (HW - 0.035), dy, z_bed + 0.40), (0.032, locker_l * 0.28, 0.54), mats["paint"], bevel=0.012)
            add_box(f"ToolLocker_Handle_{st}_{di}", (sx * (HW - 0.015), dy, z_bed + 0.52), (0.025, 0.11, 0.036), mats["chrome"], bevel=0.005)
        add_decal_quad(f"ToolLocker_RearChevron_{st}", (lx, locker_y - locker_l * 0.502, z_bed + 0.44), 0.44, 0.68, (0, -1, 0), mats["chevron_yb"])

    # Sculpted Cargo Crates, Strapped Fuel Drums & Draped Canvas-Tarped Expedition Gear on center deck!
    add_sculpted_canvas_tarp_cargo("Cargo_TarpedGear", 0.0, bed_f - 1.48, z_bed + 0.44, 1.38, 1.24, 0.74, mats["canvas_tarp"])
    for sy_s in (bed_f - 1.78, bed_f - 1.18):
        add_tube_path(
            f"Cargo_TarpStrap_{int((sy_s+5)*10)}",
            [(-0.74, sy_s, z_bed + 0.08), (-0.70, sy_s, z_bed + 0.78), (0.0, sy_s, z_bed + 0.87), (0.70, sy_s, z_bed + 0.78), (0.74, sy_s, z_bed + 0.08)],
            0.014, mats["orange_rescue"], segs=8,
        )
    # 2 military-style olive steel gear crates + 2 red arctic 200L fuel drums
    add_box("Cargo_SteelCrate_L", (-0.36, bed_f - 2.48, z_bed + 0.34), (0.64, 0.62, 0.52), mats["crate_olive"], bevel=0.018, segs=2)
    add_box("Cargo_SteelCrate_R", (+0.36, bed_f - 2.48, z_bed + 0.34), (0.64, 0.62, 0.52), mats["crate_olive"], bevel=0.018, segs=2)
    for dx in (-0.32, +0.32):
        add_cyl(f"Cargo_FuelDrum_{'R' if dx > 0 else 'L'}", (dx, bed_f - 3.12, z_bed + 0.44), 0.24, 0.72, mats["red_accent"], segs=18, axis="Z", bevel=0.018)

    # Heavy Articulated Hydraulic Recovery Wrecker Boom + Twin A-Frame Gantry + Rear Outriggers!
    yg = bed_r + 0.72  # -3.40
    add_box("Recovery_GantryBase", (0.0, yg, z_bed + 0.22), (1.56, 0.52, 0.36), mats["yellow_accent"], bevel=0.02)
    for sx in (-0.64, 0.64):
        st = "R" if sx > 0 else "L"
        add_tube_path(
            f"Recovery_AFrame_{st}",
            [(sx, yg - 0.18, z_bed + 0.20), (sx * 0.65, yg + 0.04, z_bed + 1.48), (sx, yg + 0.36, z_bed + 0.20)],
            0.078, mats["yellow_accent"], segs=10,
        )
        # Dual hydraulic lift rams driving the heavy recovery boom
        add_cyl(f"Recovery_HydCyl_{st}", (sx * 0.42, yg + 0.45, z_bed + 0.96), 0.068, 0.96, mats["steel"], segs=14, axis="Z", rot=(-0.44, 0, 0), bevel=0.01)
        add_cyl(f"Recovery_HydRod_{st}", (sx * 0.42, yg + 0.72, z_bed + 1.42), 0.042, 0.68, mats["chrome"], segs=12, axis="Z", rot=(-0.44, 0, 0))
        # Rear hydraulic stabilizer outrigger legs & hazard footpads
        add_box(f"Recovery_Outrigger_{st}", (sx * 1.48, bed_r + 0.20, z_bed - 0.24), (0.24, 0.28, 0.96), mats["yellow_accent"], bevel=0.014)
        add_box(f"Recovery_OutriggerPad_{st}", (sx * 1.48, bed_r + 0.20, z_bed - 0.74), (0.34, 0.36, 0.06), mats["chevron_yb"], bevel=0.008)
    # Heavy Telescoping Main Recovery Boom + Coaxial Inner Extension + Sheave Head + Winch + Hanging Hook!
    # Note: rot=(-0.14, 0, 0) slopes boom UPWARD toward rear (-Y): dz/dy = -tan(0.14) -> higher at rear tip!
    boom_tilt = -0.14
    y_bm, z_bm = yg + 0.72, z_bed + 1.48
    add_box("Recovery_BoomMain", (0.0, y_bm, z_bm), (0.50, 2.45, 0.36), mats["yellow_accent"], rot=(boom_tilt, 0, 0), bevel=0.024, segs=3)
    # Coaxial orange inner telescoping section sliding straight out the rear (-Y) of the yellow outer boom!
    dy_ext = -1.18
    y_in = y_bm + dy_ext * math.cos(boom_tilt)
    z_in = z_bm + dy_ext * math.sin(boom_tilt)
    add_box("Recovery_BoomInner", (0.0, y_in, z_in), (0.36, 1.24, 0.25), mats["orange_rescue"], rot=(boom_tilt, 0, 0), bevel=0.018)
    add_cyl("Recovery_WinchDrum", (0.0, yg + 0.14, z_bed + 1.24), 0.15, 0.68, mats["winch_cable"], segs=18, axis="X")
    # Pulley sheave wheel cleanly mounted at the rear tip of the coaxial inner extension
    dy_tip = -1.78
    y_tip = y_bm + dy_tip * math.cos(boom_tilt)
    z_tip = z_bm + dy_tip * math.sin(boom_tilt)
    add_cyl("Recovery_SheaveWheel", (0.0, y_tip, z_tip), 0.135, 0.12, mats["steel_bright"], segs=18, axis="X", bevel=0.01)
    add_tube_path(
        "Recovery_CraneHook",
        [(0.0, y_tip, z_tip - 0.12), (0.0, y_tip, z_tip - 0.48),
         (0.08, y_tip, z_tip - 0.60), (0.0, y_tip, z_tip - 0.70), (-0.06, y_tip, z_tip - 0.62)],
        0.026, mats["red_accent"], segs=10,
    )

    # Rear steel bumper, rear tow underlift stinger, taillights & KS OR 808 plate!
    add_box("Bumper_Rear_HD", (0.0, Y_REAR + 0.04, Z_FRAME - 0.02), (W - 0.08, 0.22, 0.26), mats["steel"], bevel=0.018)
    add_decal_quad("Plate_Rear_KSOR808", (-0.36, Y_REAR - 0.075, Z_FRAME - 0.02), 0.48, 0.104, (0, -1, 0), mat_plate)
    for sx in (-1.0, 1.0):
        st = "R" if sx > 0 else "L"
        add_box(f"Taillight_Housing_{st}", (sx * 0.94, Y_REAR - 0.04, Z_FRAME + 0.02), (0.46, 0.08, 0.15), mats["dark_trim"], bevel=0.01)
        add_box(f"Taillight_Red_{st}", (sx * 0.88, Y_REAR - 0.08, Z_FRAME + 0.02), (0.20, 0.028, 0.11), mats["taillight"], bevel=0.006)
        add_box(f"Taillight_Amber_{st}", (sx * 1.06, Y_REAR - 0.08, Z_FRAME + 0.02), (0.12, 0.028, 0.11), mats["amber"], bevel=0.006)
        add_box(f"Taillight_Rev_{st}", (sx * 0.74, Y_REAR - 0.08, Z_FRAME + 0.02), (0.08, 0.028, 0.11), mats["reverse"], bevel=0.006)

    # =========================================================================
    # 4. ARTICULATED 4 CREW CAB DOORS (Door_FL/FR/RL/RR_Pivot) + TRUCK MIRRORS
    # =========================================================================
    for tag, sx in (("FL", -1.0), ("FR", 1.0)):
        dp = make_empty(f"Door_{tag}_Pivot", (sx * 1.180, 3.760, 1.940))
        add_box(f"Door_{tag}_Skin", (sx * 1.180, y_cab_f - 0.80, Z_CAB_FLOOR + 0.44), (0.095, 1.05, 0.84), mats["paint"], dp, bevel=0.018, segs=2)
        add_box(f"Door_{tag}_OrangeStripe", (sx * 1.232, y_cab_f - 0.80, Z_CAB_FLOOR + 0.74), (0.018, 1.02, 0.095), mats["orange_rescue"], dp)
        add_box(f"Door_{tag}_InnerCard", (sx * 1.120, y_cab_f - 0.80, Z_CAB_FLOOR + 0.44), (0.036, 0.96, 0.74), mats["interior"], dp, bevel=0.012)
        add_box(f"Door_{tag}_FrameTop", (sx * 1.180, y_cab_f - 0.80, z_cab_top - 0.08), (0.082, 1.05, 0.082), mats["paint"], dp, bevel=0.01)
        add_box(f"Door_{tag}_Glass", (sx * 1.180, y_cab_f - 0.80, Z_CAB_FLOOR + 1.18), (0.016, 0.88, 0.66), mats["glass"], dp)
        add_box(f"Door_{tag}_Handle", (sx * 1.255, y_cab_f - 1.18, Z_CAB_FLOOR + 0.56), (0.045, 0.16, 0.052), mats["dark_trim"], dp, bevel=0.008)
        # Double-bar tactical heavy truck mirrors
        add_tube_path(
            f"Door_{tag}_MirrorFrame",
            [(sx * 1.22, y_cab_f - 0.36, Z_CAB_FLOOR + 1.46), (sx * 1.46, y_cab_f - 0.34, Z_CAB_FLOOR + 1.46),
             (sx * 1.46, y_cab_f - 0.34, Z_CAB_FLOOR + 0.90), (sx * 1.22, y_cab_f - 0.36, Z_CAB_FLOOR + 0.90)],
            0.015, mats["steel"], dp, segs=8,
        )
        add_box(f"Door_{tag}_MirrorMain", (sx * 1.48, y_cab_f - 0.34, Z_CAB_FLOOR + 1.24), (0.08, 0.08, 0.36), mats["dark_trim"], dp, bevel=0.014)
        add_box(f"Door_{tag}_MirrorMainGlass", (sx * 1.48, y_cab_f - 0.385, Z_CAB_FLOOR + 1.24), (0.068, 0.010, 0.32), mats["mirror"], dp)
        add_box(f"Door_{tag}_MirrorWide", (sx * 1.48, y_cab_f - 0.34, Z_CAB_FLOOR + 0.98), (0.08, 0.075, 0.14), mats["dark_trim"], dp, bevel=0.012)
        add_box(f"Door_{tag}_MirrorWideGlass", (sx * 1.48, y_cab_f - 0.382, Z_CAB_FLOOR + 0.98), (0.068, 0.010, 0.115), mats["mirror"], dp)

    for tag, sx in (("RL", -1.0), ("RR", 1.0)):
        dp = make_empty(f"Door_{tag}_Pivot", (sx * 1.180, 2.600, 1.940))
        add_box(f"Door_{tag}_Skin", (sx * 1.180, y_cab_f - 1.84, Z_CAB_FLOOR + 0.44), (0.095, 0.85, 0.84), mats["paint"], dp, bevel=0.018, segs=2)
        add_box(f"Door_{tag}_OrangeStripe", (sx * 1.232, y_cab_f - 1.84, Z_CAB_FLOOR + 0.74), (0.018, 0.82, 0.095), mats["orange_rescue"], dp)
        add_box(f"Door_{tag}_InnerCard", (sx * 1.120, y_cab_f - 1.84, Z_CAB_FLOOR + 0.44), (0.036, 0.76, 0.74), mats["interior"], dp, bevel=0.012)
        add_box(f"Door_{tag}_FrameTop", (sx * 1.180, y_cab_f - 1.84, z_cab_top - 0.08), (0.082, 0.85, 0.082), mats["paint"], dp, bevel=0.01)
        add_box(f"Door_{tag}_Glass", (sx * 1.180, y_cab_f - 1.84, Z_CAB_FLOOR + 1.18), (0.016, 0.68, 0.66), mats["glass_tint"], dp)
        add_box(f"Door_{tag}_Handle", (sx * 1.255, y_cab_f - 2.16, Z_CAB_FLOOR + 0.56), (0.045, 0.16, 0.052), mats["dark_trim"], dp, bevel=0.008)

    # =========================================================================
    # 5. TACTICAL 4-SEAT CREW CAB INTERIOR, MULTI-GAUGE CLUSTER & STEERING
    # =========================================================================
    y_dash = y_cab_f - 0.34  # 3.680
    add_box("Interior_Dash_8x8", (0.0, y_dash, Z_CAB_FLOOR + 0.68), (W - 0.24, 0.46, 0.36), mats["interior"], bevel=0.024, segs=2)
    add_box("Interior_ClusterHood", (-0.56, y_dash - 0.06, Z_CAB_FLOOR + 0.90), (0.56, 0.32, 0.18), mats["interior"], bevel=0.02)
    add_decal_quad("Interior_Cluster_8x8", (-0.56, y_dash - 0.22, Z_CAB_FLOOR + 0.89), 0.50, 0.18, (0.0, -0.99, 0.14), mat_cluster)
    add_box("Interior_Doghouse", (0.0, y_cab_mid + 0.38, Z_CAB_FLOOR + 0.26), (0.62, 1.56, 0.42), mats["interior_slate"], bevel=0.03)
    add_box("NavScreen_Bezel", (0.0, 3.470, 1.910), (0.28, 0.04, 0.18), mats["dark_trim"], bevel=0.008)
    add_decal_quad("NavScreen", (0.0, 3.448, 1.910), 0.25, 0.155, (0, -1, 0), mats["navscreen"])
    add_cyl("Interior_GearLever", (-0.18, y_dash - 0.48, Z_CAB_FLOOR + 0.48), 0.013, 0.52, mats["steel_bright"], segs=10, axis="Z", rot=(-0.18, 0, 0))
    add_cyl("Interior_GearKnob", (-0.18, y_dash - 0.53, Z_CAB_FLOOR + 0.74), 0.030, 0.065, mats["dark_trim"], segs=12, axis="Z", bevel=0.014)

    build_steering_wheel_detailed((-0.560, 3.320, 1.940), tilt_rad=-0.42, mats=mats, radius=0.225, spokes=4)
    # 4 Bolstered Crew Seats (2 front air-ride + 2 rear crew seats)
    add_bolstered_seat("FL", -0.60, y_dash - 0.82, Z_CAB_FLOOR, mats, width=0.52, heavy_air=True)
    add_bolstered_seat("FR", +0.60, y_dash - 0.82, Z_CAB_FLOOR, mats, width=0.52, heavy_air=True)
    add_bolstered_seat("RL", -0.60, y_dash - 1.88, Z_CAB_FLOOR, mats, width=0.50, heavy_air=False)
    add_bolstered_seat("RR", +0.60, y_dash - 1.88, Z_CAB_FLOOR, mats, width=0.50, heavy_air=False)

    # =========================================================================
    # 6. 8 HUGE DEEP-LUG BALLOON MUD/ICE TIRES ON 10-LUG TACTICAL PORTAL RIMS
    # =========================================================================
    for pL, pR, ay, is_steer in AXLES:
        build_detailed_wheel(pL, (-HX_WHEEL, ay, WR), WR, W_TIRE, mats, steer=is_steer, style="heavy", rim_mat=mats["wheel_dark"])
        build_detailed_wheel(pR, (+HX_WHEEL, ay, WR), WR, W_TIRE, mats, steer=is_steer, style="heavy", rim_mat=mats["wheel_dark"])

    save_blend_and_export_lods("offroad_8x8", lod_caps=(60000, 18000, 4500))


if __name__ == "__main__":
    build_offroad_8x8()
