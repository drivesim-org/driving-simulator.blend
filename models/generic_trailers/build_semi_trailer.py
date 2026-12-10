# SPDX-License-Identifier: AGPL-3.0-only
"""
Build the European 13.6 m tri-axle box/curtainsider semi-trailer (`semi_trailer`,
Schmitz Cargobull / Krone Profi Liner style).

Exact game physics dimensions (`src/sim/semitrailer.h` -> SEMI_TRAILER):
  - Origin (0, 0, 0): ground directly under center of tri-axle group
  - Tri-axle group:   3 axles at Y = +1.31, 0.00, -1.31 (axleSpread = 1.31 m)
  - Track width:      2.04 m (X = +/-1.02 m)
  - Wheel radius:     0.48 m (385/65 R22.5 super-single tires touching Z = 0.000 m)
  - Fifth-wheel kingpin: Y = +7.75 m, Z = 1.15 m
  - Cargo body:       Y = -4.25 m (rear) to Y = +9.35 m (front, 1.60 m ahead of kingpin; length = 13.60 m)
  - Width:            2.55 m (X = +/-1.275 m)
  - Total height:     4.00 m, cargo floor height: Z = 1.38 m (hollow interior for pallets)
  - Pivots:           RearDoor_L (-1.26, -4.25, 1.38), RearDoor_R (+1.26, -4.25, 1.38),
                      LandingLegs (0.0, +5.45, 0.85),
                      Wheel_L1, Wheel_R1, Wheel_L2, Wheel_R2, Wheel_L3, Wheel_R3
"""

import math
import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import common as C

# Exact physics constants
AXLE_Y = (+1.31, 0.00, -1.31)
TRACK_HALF = 1.02
WHEEL_R = 0.48
TIRE_W = 0.385
RIM_R = 0.285

Y_REAR = -4.25
Y_FRONT = +9.35
Y_KINGPIN = +7.75
Z_KINGPIN = 1.15
Y_LEGS = +5.45
HALF_W = 1.275
Z_FLOOR = 1.38
Z_ROOF = 4.00


def build_ladder_chassis_and_kingpin(col):
    """Build stepped European steel ladder chassis, fifth-wheel rubbing plate, hardened kingpin, and underbody gear."""
    rail_x = 0.64

    # Main rear/mid twin I-beam ladder rails (Y = -4.18 .. +5.80, Z = 0.96..1.32)
    main_y0, main_y1 = Y_REAR + 0.07, 5.80
    main_len = main_y1 - main_y0
    main_cy = 0.5 * (main_y0 + main_y1)
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(f"Chassis_MainWeb_{tag}", size=(0.026, main_len, 0.32),
                   location=(sx * rail_x, main_cy, 1.14), mat_name="ChassisSteel", col=col)
        C.make_box(f"Chassis_MainTop_{tag}", size=(0.135, main_len, 0.024),
                   location=(sx * rail_x, main_cy, 1.305), bevel=0.003, mat_name="ChassisSteel", col=col)
        C.make_box(f"Chassis_MainBot_{tag}", size=(0.135, main_len, 0.024),
                   location=(sx * rail_x, main_cy, 0.975), bevel=0.003, mat_name="ChassisSteel", col=col)

        # Gooseneck stepped taper transition (Y = +5.75 .. +6.35)
        C.make_extruded_polygon_2d(
            f"Chassis_NeckTransition_{tag}",
            [(5.75, 0.965), (6.35, 1.165), (6.35, 1.318), (5.75, 1.318)],
            depth=0.130, axis="X", bevel=0.004,
            location=(sx * rail_x, 0.0, 0.0), mat_name="ChassisSteel", col=col
        )

        # Slim front gooseneck longitudinal rails over tractor fifth-wheel (Y = +6.30 .. +9.30, Z = 1.17..1.32)
        gn_y0, gn_y1 = 6.30, Y_FRONT - 0.05
        C.make_box(f"Chassis_Gooseneck_{tag}", size=(0.130, gn_y1 - gn_y0, 0.145),
                   location=(sx * rail_x, 0.5 * (gn_y0 + gn_y1), 1.245), bevel=0.004,
                   mat_name="ChassisSteel", col=col)

    # Dense transverse steel cross-members (Quertraeger) supporting the 13.6 m cargo floor deck
    y_cross = [Y_REAR + 0.14 + i * 0.72 for i in range(19)]
    if y_cross[-1] < Y_FRONT - 0.15:
        y_cross.append(Y_FRONT - 0.12)
    for idx, yc in enumerate(y_cross):
        h_cm = 0.072 if yc > 6.10 else 0.092
        z_cm = 1.315 - h_cm * 0.5 + 0.015
        C.make_box(
            f"Chassis_CrossMember_{idx}", size=(HALF_W * 2.0 - 0.08, 0.068, h_cm),
            location=(0.0, yc, z_cm), bevel=0.003, mat_name="ChassisSteel", col=col
        )

    # Heavy steel fifth-wheel rubbing plate (Gleitplatte) at Z = 1.15..1.19 + chamfered front pickup ramp
    C.make_box(
        "Kingpin_RubbingPlate", size=(1.94, 2.25, 0.042),
        location=(0.0, Y_KINGPIN + 0.12, Z_KINGPIN + 0.022), bevel=0.006,
        mat_name="ForgedSteel", col=col
    )
    C.make_extruded_polygon_2d(
        "Kingpin_FrontPickupRamp",
        [(8.92, 1.152), (9.31, 1.265), (9.31, 1.310), (8.92, 1.205)],
        depth=1.94, axis="X", bevel=0.004, location=(0.0, 0.0, 0.0),
        mat_name="ChassisSteel", col=col
    )

    # Hardened forged 2-inch SAE kingpin (Koenigszapfen) centered at exact (0.0, +7.75, 1.15)
    C.make_cylinder(
        "Kingpin_MountingFlange", radius=0.118, depth=0.028, segments=24, axis="Z",
        location=(0.0, Y_KINGPIN, Z_KINGPIN - 0.006), bevel=0.004,
        mat_name="GalvanizedSteel", col=col
    )
    C.make_cylinder(
        "Kingpin_UpperShank", radius=0.042, depth=0.048, segments=20, axis="Z",
        location=(0.0, Y_KINGPIN, Z_KINGPIN - 0.038), mat_name="StainlessSteel", col=col
    )
    C.make_cylinder(
        "Kingpin_LockWaist", radius=0.030, depth=0.030, segments=20, axis="Z",
        location=(0.0, Y_KINGPIN, Z_KINGPIN - 0.072), mat_name="ForgedSteel", col=col
    )
    C.make_cylinder(
        "Kingpin_BottomCollar", radius=0.042, r_top=0.038, depth=0.032, segments=20, axis="Z",
        location=(0.0, Y_KINGPIN, Z_KINGPIN - 0.098), bevel=0.005,
        mat_name="StainlessSteel", col=col
    )

    # Tri-axle SAF/BPW running gear: tubular axles, trailing arms, 6 air suspension bellows, 6 shocks, 6 mudguards
    for ax_idx, ay in enumerate(AXLE_Y, start=1):
        C.make_cylinder(
            f"Axle_{ax_idx}_Tube", radius=0.072, depth=1.68, segments=24, axis="X",
            location=(0.0, ay, WHEEL_R), mat_name="ChassisSteel", col=col
        )
        for sx, stag in ((-1, "L"), (1, "R")):
            # Stub spindle connecting straight into wheel brake disc/hub
            C.make_cylinder(
                f"Axle_{ax_idx}_Spindle_{stag}", radius=0.052, depth=0.36, segments=18,
                axis="X", location=(sx * (TRACK_HALF - 0.14), ay, WHEEL_R),
                mat_name="ForgedSteel", col=col
            )
            # Heavy front trailing-arm hanger welded beneath I-beam
            C.make_box(
                f"Susp_{ax_idx}_Hanger_{stag}", size=(0.13, 0.16, 0.42),
                location=(sx * rail_x, ay + 0.36, 0.80), bevel=0.006,
                mat_name="ChassisSteel", col=col
            )
            # Parabolic trailing arm spanning from hanger under axle back to air bellows
            C.make_beam(
                f"Susp_{ax_idx}_TrailingArm_{stag}",
                (sx * rail_x, ay + 0.36, 0.62),
                (sx * rail_x, ay - 0.30, 0.49),
                width=0.095, height=0.064, bevel=0.006,
                mat_name="ChassisSteel", col=col
            )
            # Axle U-bolt saddle clamp
            C.make_box(
                f"Susp_{ax_idx}_Clamp_{stag}", size=(0.14, 0.17, 0.19),
                location=(sx * rail_x, ay, 0.52), bevel=0.005,
                mat_name="ForgedSteel", col=col
            )
            # Ribbed rubber pneumatic air suspension bellows (Luftfederbalg)
            C.make_air_spring_bellows(
                f"Susp_{ax_idx}_AirBellows_{stag}",
                location=(sx * rail_x, ay - 0.27, 0.745),
                radius=0.148, height=0.45, col=col
            )
            # Angled hydraulic shock absorber (Stossdaempfer)
            C.make_rod(
                f"Susp_{ax_idx}_Shock_{stag}",
                (sx * (rail_x + 0.10), ay + 0.08, 0.52),
                (sx * (rail_x + 0.05), ay + 0.26, 0.99),
                radius=0.026, segments=12, mat_name="BlackPlastic", col=col
            )
            # Pneumatic brake actuator cylinder
            C.make_cylinder(
                f"Axle_{ax_idx}_BrakeChamber_{stag}", radius=0.075, depth=0.16, segments=16,
                axis="Y", location=(sx * (rail_x + 0.14), ay + 0.12, 0.60), bevel=0.010,
                mat_name="ChassisSteel", col=col
            )
            # Individual curved black polypropylene mudguard arch over each super-single wheel
            C.make_curved_mudguard(
                f"Mudguard_{ax_idx}_{stag}",
                wheel_center=(sx * TRACK_HALF, ay, WHEEL_R),
                radius=0.545, width=0.44, thickness=0.016, arc_deg=170.0,
                chassis_x=rail_x, side_sign=sx,
                add_flap=(ax_idx == 3), flap_len=0.34, col=col
            )

    # Twin horizontal pressurized air brake reservoirs + EBS valve box between chassis rails
    for idx, (ax_off, tz) in enumerate(((-0.22, 0.88), (+0.22, 0.88), (0.0, 1.07))):
        C.make_cylinder(
            f"AirTank_{idx}", radius=0.098, depth=0.96, segments=20, axis="Y",
            location=(ax_off, 2.02, tz), bevel=0.020, mat_name="ChassisSteel", col=col
        )
    for by in (1.72, 2.32):
        C.make_box(f"AirTank_Strap_{int(by*100)}", size=(rail_x * 2.0, 0.038, 0.042),
                   location=(0.0, by, 0.99), mat_name="GalvanizedSteel", col=col)

    # Under-chassis closed steel pallet box (Palettenkasten, Y = +2.55 .. +4.75)
    pb_y0, pb_y1 = 2.55, 4.75
    pb_cy = 0.5 * (pb_y0 + pb_y1)
    C.make_box(
        "PalletBox_Main", size=(2.28, pb_y1 - pb_y0, 0.52),
        location=(0.0, pb_cy, 0.82), bevel=0.012, mat_name="ChassisSteel", col=col
    )
    # Mounting brackets welding pallet box to underside of chassis I-beams
    for sx, tag in ((-1, "L"), (1, "R")):
        for by in (2.82, 3.65, 4.48):
            C.make_box(f"PalletBox_Bracket_{tag}_{int(by*100)}", size=(0.08, 0.09, 0.24),
                       location=(sx * rail_x, by, 1.08), mat_name="ChassisSteel", col=col)
        # Drop-down pallet box door seams & stainless T-latches on both left & right faces
        for dy in (-0.52, +0.52):
            C.make_box(
                f"PalletBox_Door_{tag}_{int((dy+1)*10)}", size=(0.018, 0.98, 0.44),
                location=(sx * 1.145, pb_cy + dy, 0.82), bevel=0.005,
                mat_name="ChassisSteel", col=col
            )
            C.make_box(
                f"PalletBox_Latch_{tag}_{int((dy+1)*10)}", size=(0.022, 0.085, 0.068),
                location=(sx * 1.156, pb_cy + dy, 0.94), bevel=0.003,
                mat_name="StainlessSteel", col=col
            )

    # Dual anodized aluminum side cyclist underrun guards (both sides: ahead & behind axles)
    for sx, tag in ((-1, "L"), (1, "R")):
        gx = sx * (HALF_W - 0.048)
        # Forward span between pallet box / landing gear and front axle (Y = +1.96 .. +5.05)
        # Note: runs cleanly outside/in front of pallet box with open frame near front axle
        for span_tag, y0, y1, posts in (
            ("Mid",  1.96, 2.52, (2.24,)),
            ("Fwd",  4.78, 5.18, (4.98,)),
            ("Rear", -4.02, -2.02, (-3.76, -2.96, -2.22)),
        ):
            for r_idx, rz in enumerate((0.50, 0.68, 0.86)):
                C.make_box(
                    f"SideGuard_{span_tag}Rail_{tag}_{r_idx}", size=(0.034, y1 - y0, 0.082),
                    location=(gx, 0.5 * (y0 + y1), rz), bevel=0.004,
                    mat_name="AluminumExtrusion", col=col
                )
            for p_idx, py in enumerate(posts):
                C.make_box(
                    f"SideGuard_{span_tag}Post_{tag}_{p_idx}", size=(0.044, 0.048, 0.82),
                    location=(gx - sx * 0.032, py, 0.89), bevel=0.003,
                    mat_name="GalvanizedSteel", col=col
                )
                C.make_beam(
                    f"SideGuard_{span_tag}Brace_{tag}_{p_idx}",
                    (gx - sx * 0.032, py, 0.68), (sx * rail_x, py, 1.04),
                    width=0.038, height=0.038, bevel=0.002,
                    mat_name="GalvanizedSteel", col=col
                )
        # Continuous slim outer aluminum rub rail bridging across the pallet box face
        C.make_box(
            f"SideGuard_PalletRail_{tag}", size=(0.034, 2.30, 0.082),
            location=(gx, pb_cy, 0.50), bevel=0.004, mat_name="AluminumExtrusion", col=col
        )

    # Under-chassis spare wheel carrier behind tri-axle (Y = -2.85, holding a 385/65 R22.5 super-single tire)
    sp_x, sp_y, sp_z = -0.05, -2.88, 0.72
    for dy in (-0.42, +0.42):
        C.make_box(f"Spare_CradleBar_{int((dy+1)*10)}", size=(1.12, 0.055, 0.048),
                   location=(sp_x, sp_y + dy, sp_z - 0.21), bevel=0.004,
                   mat_name="GalvanizedSteel", col=col)
        for dx in (-0.50, +0.50):
            C.make_box(
                f"Spare_Hanger_{int((dx+1)*10)}_{int((dy+1)*10)}", size=(0.048, 0.048, 0.62),
                location=(sp_x + dx, sp_y + dy, sp_z + 0.10), mat_name="GalvanizedSteel", col=col
            )
    C.make_cylinder("Spare_SuperSingleTire", radius=0.46, depth=0.36, segments=28, axis="Z",
                    location=(sp_x, sp_y, sp_z), bevel=0.025, mat_name="TireRubber", col=col)
    C.make_cylinder("Spare_SuperSingleRim", radius=0.28, depth=0.37, segments=24, axis="Z",
                    location=(sp_x, sp_y, sp_z), bevel=0.006, mat_name="RimSilver", col=col)

    # Rear ECE R58 heavy steel underrun protection bumper (Y = -4.16, Z = 0.50..0.62)
    C.make_box(
        "Rear_UnderrunBeam", size=(HALF_W * 2.0 - 0.14, 0.115, 0.125),
        location=(0.0, Y_REAR + 0.09, 0.545), bevel=0.007,
        mat_name="GalvanizedSteel", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_beam(
            f"Rear_UnderrunStrutV_{tag}",
            (sx * rail_x, Y_REAR + 0.13, 0.55), (sx * rail_x, Y_REAR + 0.15, 1.02),
            width=0.082, height=0.082, bevel=0.004, mat_name="ChassisSteel", col=col
        )
        C.make_beam(
            f"Rear_UnderrunBrace_{tag}",
            (sx * rail_x, Y_REAR + 0.13, 0.58), (sx * rail_x, Y_REAR + 0.68, 0.99),
            width=0.062, height=0.062, bevel=0.004, mat_name="ChassisSteel", col=col
        )

    # Pull-out galvanized rear boarding ladder stowed under right rear sill
    C.make_box("Rear_BoardingLadderHousing", size=(0.44, 0.42, 0.075),
               location=(+0.78, Y_REAR + 0.24, 1.18), bevel=0.004,
               mat_name="GalvanizedSteel", col=col)
    C.make_box("Rear_BoardingLadderRung", size=(0.38, 0.048, 0.036),
               location=(+0.78, Y_REAR + 0.02, 1.18), bevel=0.003,
               mat_name="AluminumExtrusion", col=col)


def build_superstructure_and_interior(col):
    """
    Build the 13.6 m Schmitz/Krone Profi Liner curtainsider/box body with full hollow cargo interior:
    phenolic plywood floor (Z = 1.38), aluminum kick-plates, vertical lashing rails & slats,
    translucent skylight roof strips, taut side curtains with buckles, contour tape, & DriveSim.org livery.
    """
    box_len = Y_FRONT - Y_REAR  # 13.60 m
    box_cy = 0.5 * (Y_FRONT + Y_REAR)  # +2.55 m
    floor_t = 0.064
    wall_t = 0.042
    roof_t = 0.056

    # --- Full-length phenolic anti-slip plywood cargo deck (top strictly at Z = 1.38 m) ---
    C.make_box(
        "Cargo_PhenolicDeck", size=(HALF_W * 2.0 - 0.08, box_len - 0.08, floor_t),
        location=(0.0, box_cy, Z_FLOOR - floor_t * 0.5),
        bevel=0.003, mat_name="PhenolicWoodFloor", col=col, box_uv_scale=0.50
    )
    # Recessed longitudinal galvanized pallet-guide / lashing floor rails
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Cargo_FloorLashingStrip_{tag}", size=(0.055, box_len - 0.24, 0.010),
            location=(sx * (HALF_W - 0.14), box_cy, Z_FLOOR - 0.002),
            mat_name="GalvanizedSteel", col=col
        )

    # --- Heavy ribbed steel front headboard bulkhead (Stirnwand, Y = +9.28..+9.35) ---
    wall_h = Z_ROOF - Z_FLOOR - 0.06
    wall_cz = Z_FLOOR + 0.02 + wall_h * 0.5
    C.make_box(
        "Body_FrontBulkhead", size=(HALF_W * 2.0 - 0.08, 0.062, wall_h + 0.02),
        location=(0.0, Y_FRONT - 0.031, wall_cz), bevel=0.004,
        mat_name="Paint", col=col
    )
    # Vertical structural strengthening ribs on outer front bulkhead
    for r_idx, rx in enumerate((-0.90, -0.45, 0.00, +0.45, +0.90)):
        C.make_box(
            f"Body_FrontRib_{r_idx}", size=(0.055, 0.024, wall_h - 0.12),
            location=(rx, Y_FRONT + 0.005, wall_cz), bevel=0.004,
            mat_name="AluminumExtrusion", col=col
        )
    # Interior front impact protection steel kick-plate
    C.make_box(
        "Interior_FrontKickPlate", size=(HALF_W * 2.0 - 0.14, 0.018, 1.35),
        location=(0.0, Y_FRONT - 0.068, Z_FLOOR + 0.675),
        mat_name="PhenolicWoodFloor", col=col, box_uv_scale=0.5
    )
    # Front header clean DriveSim.org badge
    C.make_decal_plate(
        "Body_FrontHeaderBanner", width=1.92, height=0.46, thickness=0.006, facing="+Y",
        location=(0.0, Y_FRONT + 0.018, 3.55), mat_name="Livery_Banner", col=col
    )

    # Front air & electrical bulkhead connection console (Y = +9.35, Z = 1.56..1.86)
    C.make_box(
        "Front_AirElecConsole", size=(0.76, 0.075, 0.26),
        location=(0.0, Y_FRONT + 0.032, 1.66), bevel=0.006,
        mat_name="ChassisSteel", col=col
    )
    # Red (supply / Vorrat) & Yellow (brake / Bremse) ISO palm couplings + 24V ABS/EBS & lighting sockets
    for cname, cx, cz, cmat in (
        ("Socket_AirRed",     -0.24, 1.68, "AirHoseRed"),
        ("Socket_AirYellow",  -0.08, 1.68, "AirHoseYellow"),
        ("Socket_EBS_24V",    +0.10, 1.68, "BlackPlastic"),
        ("Socket_Light_15Pin",+0.24, 1.68, "BlackPlastic"),
    ):
        C.make_cylinder(
            cname, radius=0.032, depth=0.065, segments=16, axis="Y",
            location=(cx, Y_FRONT + 0.082, cz), bevel=0.004, mat_name=cmat, col=col
        )
    # Black cylindrical trailer document holder tube on front wall
    C.make_cylinder(
        "Front_DocumentTube", radius=0.042, depth=0.34, segments=16, axis="Z",
        location=(-0.82, Y_FRONT + 0.045, 1.72), bevel=0.005,
        mat_name="BlackPlastic", col=col
    )

    # --- Left & Right Taut Curtainsider / Box Walls, Interior Stanchions, Slats, Buckles & Livery ---
    stanchion_ys = [-1.45, +1.35, +4.15, +6.95]
    for sx, tag in ((-1, "L"), (1, "R")):
        wx = sx * (HALF_W - wall_t * 0.5)
        # Main smooth exterior curtain / wall shell (Paint)
        C.make_box(
            f"Body_SideCurtain_{tag}", size=(wall_t, box_len - 0.16, wall_h),
            location=(wx, box_cy, wall_cz), bevel=0.002,
            mat_name="Paint", col=col
        )
        # Inner bright curtain/wall face
        C.make_box(
            f"Interior_SideLining_{tag}", size=(0.008, box_len - 0.22, wall_h - 0.04),
            location=(sx * (HALF_W - wall_t - 0.002), box_cy, wall_cz),
            mat_name="InteriorWall", col=col
        )
        # Interior anodized aluminum lower pallet kick-plate (Scheuerleiste, Z = 1.38..1.70)
        C.make_box(
            f"Interior_KickPlate_{tag}", size=(0.016, box_len - 0.22, 0.30),
            location=(sx * (HALF_W - wall_t - 0.010), box_cy, Z_FLOOR + 0.15),
            bevel=0.002, mat_name="AluminumExtrusion", col=col
        )
        # Vertical interior steel sliding stanchions (Rungen) & lashing rails
        for s_idx, sy in enumerate(stanchion_ys):
            C.make_box(
                f"Interior_Stanchion_{tag}_{s_idx}", size=(0.042, 0.115, wall_h - 0.02),
                location=(sx * (HALF_W - wall_t - 0.022), sy, wall_cz),
                bevel=0.003, mat_name="GalvanizedSteel", col=col
            )
        # 4 rows of horizontal anodized aluminum cargo retaining slats (Einstecklatten) inside walls
        for l_idx, lz in enumerate((1.92, 2.38, 2.84, 3.30)):
            C.make_box(
                f"Interior_RetainingSlat_{tag}_{l_idx}", size=(0.022, box_len - 0.26, 0.115),
                location=(sx * (HALF_W - wall_t - 0.014), box_cy, lz),
                bevel=0.002, mat_name="AluminumExtrusion", col=col
            )

        # Clean subtle DriveSim.org side fleet graphic panel centered along mid 9.6 m of curtain
        C.make_decal_plate(
            f"Body_SideLivery_{tag}", width=9.60, height=2.24, thickness=0.005,
            facing="-X" if sx < 0 else "+X",
            location=(sx * (HALF_W + 0.0012), box_cy + 0.55, 2.66),
            mat_name="Livery_SemiSide", col=col
        )

        # Stainless-steel curtain tensioning buckles (Planenschnallen) along bottom aluminum rave rail
        n_buckles = 16
        for b_idx in range(n_buckles):
            by = Y_REAR + 0.48 + b_idx * ((box_len - 0.96) / (n_buckles - 1))
            C.make_box(
                f"Curtain_Buckle_{tag}_{b_idx}", size=(0.020, 0.036, 0.115),
                location=(sx * (HALF_W + 0.006), by, Z_FLOOR + 0.035), bevel=0.003,
                mat_name="StainlessSteel", col=col
            )
        # Rear vertical curtain ratchet tensioning pole at Y = -4.10
        C.make_cylinder(
            f"Curtain_RatchetPole_{tag}", radius=0.018, depth=0.38, segments=12, axis="Z",
            location=(sx * (HALF_W + 0.006), Y_REAR + 0.16, Z_FLOOR + 0.14),
            mat_name="GalvanizedSteel", col=col
        )

        # Reflective yellow ECE R104 full-length contour tape along lower rave rail + upper corner chevrons
        C.make_box(
            f"ContourTape_SideLow_{tag}", size=(0.006, box_len - 0.22, 0.055),
            location=(sx * (HALF_W + 0.002), box_cy, Z_FLOOR - 0.018),
            mat_name="ContourYellow", col=col
        )
        for cy_end, ctag in ((Y_REAR + 0.32, "Rear"), (Y_FRONT - 0.32, "Front")):
            C.make_box(
                f"ContourTape_TopCorner_{ctag}_{tag}", size=(0.006, 0.42, 0.052),
                location=(sx * (HALF_W + 0.002), cy_end, Z_ROOF - 0.12),
                mat_name="ContourWhite", col=col
            )

        # Amber LED side marker lamps every ~2.2 m along bottom side rave rail
        for m_idx in range(6):
            my = Y_REAR + 0.85 + m_idx * 2.38
            C.make_box(
                f"SideMarker_{tag}_{m_idx}", size=(0.018, 0.098, 0.038),
                location=(sx * (HALF_W + 0.006), my, Z_FLOOR - 0.095), bevel=0.003,
                mat_name="MarkerAmber", col=col
            )

    # --- Roof Frame with Translucent Skylight Strips (Lichtdach) & Galvanized Roof Bows ---
    # Outer roof top sits strictly at Z = 4.000 m!
    C.make_box(
        "Body_RoofLeft", size=(0.74, box_len - 0.08, roof_t),
        location=(-0.88, box_cy, Z_ROOF - roof_t * 0.5), bevel=0.005, mat_name="Paint", col=col
    )
    C.make_box(
        "Body_RoofRight", size=(0.74, box_len - 0.08, roof_t),
        location=(+0.88, box_cy, Z_ROOF - roof_t * 0.5), bevel=0.005, mat_name="Paint", col=col
    )
    # Translucent milky-white GRP center skylight strip letting studio daylight into hollow interior
    C.make_box(
        "Body_RoofTranslucentStrip", size=(1.04, box_len - 0.20, 0.026),
        location=(0.0, box_cy, Z_ROOF - 0.022), mat_name="RoofTranslucent", col=col
    )
    for b_idx in range(10):
        yb = Y_REAR + 0.72 + b_idx * 1.35
        C.make_box(
            f"Interior_RoofBow_{b_idx}", size=(HALF_W * 2.0 - 0.14, 0.048, 0.040),
            location=(0.0, yb, Z_ROOF - 0.062), mat_name="GalvanizedSteel", col=col
        )

    # --- Anodized Aluminum Cant Rails, Side Rave Rails, Front Corners, & Rear Portal Frame ---
    for sx, tag in ((-1, "L"), (1, "R")):
        # Front structural corner stanchion (strictly capped at Z_ROOF = 4.000)
        h_fc = Z_ROOF - (Z_FLOOR - 0.10)
        C.make_box(
            f"Alu_FrontCorner_{tag}", size=(0.095, 0.095, h_fc),
            location=(sx * (HALF_W - 0.044), Y_FRONT - 0.044, Z_ROOF - h_fc * 0.5),
            bevel=0.016, mat_name="AluminumExtrusion", col=col
        )
        # Rear galvanized structural portal post (strictly capped at Z_ROOF = 4.000)
        h_rp = Z_ROOF - (Z_FLOOR - 0.14)
        C.make_box(
            f"Portal_RearPost_{tag}", size=(0.096, 0.105, h_rp),
            location=(sx * (HALF_W - 0.046), Y_REAR + 0.052, Z_ROOF - h_rp * 0.5),
            bevel=0.008, mat_name="GalvanizedSteel", col=col
        )
        # Upper sliding-curtain track cant rail (top flush at Z_ROOF = 4.000)
        C.make_box(
            f"Alu_RoofCantRail_{tag}", size=(0.088, box_len, 0.105),
            location=(sx * (HALF_W - 0.042), box_cy, Z_ROOF - 0.0525),
            bevel=0.012, mat_name="AluminumExtrusion", col=col
        )
        # Heavy bottom side rave rail (Z = 1.24 .. 1.39)
        C.make_box(
            f"Alu_BottomRave_{tag}", size=(0.078, box_len, 0.145),
            location=(sx * (HALF_W - 0.036), box_cy, Z_FLOOR - 0.062),
            bevel=0.006, mat_name="AluminumExtrusion", col=col
        )
        # Front upper & lower white outline marker lamps
        C.make_box(f"FrontMarkerTop_{tag}", size=(0.044, 0.028, 0.044),
                   location=(sx * (HALF_W - 0.045), Y_FRONT + 0.008, Z_ROOF - 0.05), bevel=0.004,
                   mat_name="MarkerWhite", col=col)
        C.make_box(f"FrontMarkerBot_{tag}", size=(0.048, 0.030, 0.042),
                   location=(sx * (HALF_W - 0.035), Y_FRONT + 0.010, Z_FLOOR + 0.04), bevel=0.004,
                   mat_name="MarkerWhite", col=col)
        # Rear upper red corner outline markers
        C.make_box(f"RearMarkerTop_{tag}", size=(0.046, 0.028, 0.046),
                   location=(sx * (HALF_W - 0.045), Y_REAR - 0.006, Z_ROOF - 0.05), bevel=0.004,
                   mat_name="TailLight", col=col)
        # Twin heavy rubber dock buffers (Rammpuffer) bolted to lower rear corners
        C.make_box(
            f"Rear_DockBuffer_{tag}", size=(0.105, 0.095, 0.195),
            location=(sx * (HALF_W - 0.105), Y_REAR - 0.025, Z_FLOOR - 0.085), bevel=0.014,
            mat_name="RubberBumper", col=col
        )

    # Front header, front bottom rail, rear portal header & rear steel threshold sill
    C.make_box("Alu_FrontHeader", size=(HALF_W * 2.0, 0.098, 0.105),
               location=(0.0, Y_FRONT - 0.046, Z_ROOF - 0.0525), bevel=0.012,
               mat_name="AluminumExtrusion", col=col)
    C.make_box("Alu_FrontBottom", size=(HALF_W * 2.0, 0.088, 0.145),
               location=(0.0, Y_FRONT - 0.042, Z_FLOOR - 0.062), bevel=0.006,
               mat_name="AluminumExtrusion", col=col)
    C.make_box("Portal_RearHeader", size=(HALF_W * 2.0, 0.108, 0.115),
               location=(0.0, Y_REAR + 0.054, Z_ROOF - 0.0575), bevel=0.008,
               mat_name="GalvanizedSteel", col=col)
    C.make_box("Portal_RearSill", size=(HALF_W * 2.0, 0.135, 0.155),
               location=(0.0, Y_REAR + 0.065, Z_FLOOR - 0.078), bevel=0.006,
               mat_name="GalvanizedSteel", col=col)


def build_rear_lighting_apron(col):
    """Build recessed rear light carrier, multi-chamber LED/incandescent lamps, triangular reflectors, & plate."""
    bar_y = Y_REAR + 0.11
    bar_z = 0.96
    C.make_box(
        "Rear_LightCarrier", size=(HALF_W * 2.0 - 0.12, 0.12, 0.22),
        location=(0.0, bar_y, bar_z), bevel=0.006, mat_name="ChassisSteel", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Rear_LightCarrierStay_{tag}", size=(0.10, 0.15, 0.28),
            location=(sx * 0.92, bar_y + 0.02, 1.15), mat_name="ChassisSteel", col=col
        )
        # Multi-chamber rear lamp cluster (TailLight, BrakeLight, Blinker_L/R, ReverseLight)
        C.make_lamp_cluster(
            f"RearLamp_{tag}",
            location=(sx * 0.94, bar_y - 0.060, bar_z),
            side_sign=sx, scale=1.10, col=col
        )
        # Mandatory German red triangular trailer retroreflector
        C.make_triangle_reflector(
            f"RearTriReflector_{tag}",
            location=(sx * 0.52, bar_y - 0.060, bar_z - 0.005),
            size=0.160, mat_name="ReflectorRed", col=col
        )

    # German rear license plate ('K DS 136') with black frame & twin illuminators
    C.make_box("Rear_LicenseFrame", size=(0.54, 0.020, 0.130),
               location=(0.0, bar_y - 0.058, bar_z), bevel=0.003, mat_name="BlackPlastic", col=col)
    C.make_decal_plate(
        "Rear_LicensePlate", width=0.52, height=0.112, thickness=0.006, facing="-Y",
        location=(0.0, bar_y - 0.068, bar_z), mat_name="LicensePlate_Semi", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(f"Rear_PlateLamp_{tag}", size=(0.058, 0.028, 0.026),
                   location=(sx * 0.16, bar_y - 0.072, bar_z + 0.076), bevel=0.003,
                   mat_name="BlackPlastic", col=col)


def build_rear_doors(col):
    """
    Build opening pivots `RearDoor_L` (-1.26, -4.25, 1.38) and `RearDoor_R` (+1.26, -4.25, 1.38).
    Swings open 266-270 deg flat against side curtains with stainless-steel locking bars,
    ECE R70 plates, reflective contour tape, and zero wall clipping!
    """
    door_h = (Z_ROOF - 0.115) - Z_FLOOR  # 2.505 m
    door_w = 1.230
    door_t = 0.048

    pivots = {}
    for sx, tag in ((-1, "L"), (1, "R")):
        pname = f"RearDoor_{tag}"
        piv = C.make_empty(pname, location=(sx * 1.26, Y_REAR, Z_FLOOR), col=col, size=0.24)
        pivots[pname] = piv

        inward = -sx
        panel_cx = inward * (0.025 + door_w * 0.5)
        # Door panel sits cleanly recessed forward of hinge axis (Y_local = +0.015..+0.063)
        C.make_box(
            f"{pname}_Panel", size=(door_w, door_t, door_h),
            location=(panel_cx, 0.039, door_h * 0.5 + 0.005), bevel=0.004,
            mat_name="Paint", col=col, parent=piv
        )
        # Inner aluminum/GRP lining + detailed inner perimeter aluminum frame & ribs + center rubber lip seal
        C.make_box(
            f"{pname}_Inner", size=(door_w - 0.04, 0.010, door_h - 0.04),
            location=(panel_cx, 0.064, door_h * 0.5 + 0.005),
            mat_name="InteriorWall", col=col, parent=piv
        )
        for ib_tag, ibz in (("Bot", 0.05), ("Low", 0.86), ("High", 1.68), ("Top", door_h - 0.04)):
            C.make_box(
                f"{pname}_InnerFrameH_{ib_tag}", size=(door_w - 0.02, 0.014, 0.056),
                location=(panel_cx, 0.066, ibz), bevel=0.002,
                mat_name="AluminumExtrusion", col=col, parent=piv
            )
        for iv_tag, ivx in (("Hinge", inward * 0.052), ("Center", inward * (door_w - 0.004))):
            C.make_box(
                f"{pname}_InnerFrameV_{iv_tag}", size=(0.054, 0.014, door_h - 0.02),
                location=(ivx, 0.066, door_h * 0.5 + 0.005), bevel=0.002,
                mat_name="AluminumExtrusion", col=col, parent=piv
            )
        C.make_box(
            f"{pname}_CenterSeal", size=(0.026, 0.044, door_h + 0.01),
            location=(inward * (0.025 + door_w), 0.039, door_h * 0.5 + 0.005),
            mat_name="RubberBumper", col=col, parent=piv
        )

        # 4 heavy stainless-steel strap hinges aligned strictly on hinge axis (0, 0)
        for h_idx, hz in enumerate((0.22, 0.92, 1.62, 2.30)):
            C.make_cylinder(
                f"{pname}_HingePin_{h_idx}", radius=0.017, depth=0.076, segments=14, axis="Z",
                location=(0.0, 0.002, hz), mat_name="StainlessSteel", col=col, parent=piv
            )
            C.make_box(
                f"{pname}_HingeStrap_{h_idx}", size=(0.25, 0.018, 0.048),
                location=(inward * 0.115, 0.008, hz), bevel=0.003,
                mat_name="StainlessSteel", col=col, parent=piv
            )

        # Twin vertical stainless-steel external espagnolette locking rods per door (4 total!)
        for r_idx, x_frac in enumerate((0.55, 0.84)):
            C.make_door_lock_rod(
                f"{pname}_LockRod_{r_idx}",
                x_pos=inward * (0.025 + door_w * x_frac),
                y_face=0.015, z_bot=0.05, z_top=door_h - 0.03,
                handle_z=0.66, handle_dir=-inward,
                col=col, parent=piv
            )

        # ECE R70 red/yellow heavy trailer marker plate on lower door
        C.make_decal_plate(
            f"{pname}_ECE_R70", width=0.56, height=0.195, thickness=0.006, facing="-Y",
            location=(inward * 0.40, 0.013, 0.28), mat_name="ECE_R70_Plate", col=col, parent=piv
        )
        # Subtle fleet stripe accent across rear doors
        C.make_box(
            f"{pname}_FleetStripe", size=(door_w - 0.05, 0.005, 0.22),
            location=(panel_cx, 0.013, 1.32), mat_name="FleetBlue", col=col, parent=piv
        )
        # Reflective ECE R104 rear contour tape framing outer vertical, top & bottom door perimeter
        C.make_box(
            f"{pname}_ContourV", size=(0.052, 0.005, door_h - 0.08),
            location=(inward * 0.075, 0.013, door_h * 0.5), mat_name="ContourYellow", col=col, parent=piv
        )
        C.make_box(
            f"{pname}_ContourTop", size=(door_w - 0.05, 0.005, 0.052),
            location=(panel_cx, 0.013, door_h - 0.045), mat_name="ContourYellow", col=col, parent=piv
        )
        C.make_box(
            f"{pname}_ContourBot", size=(door_w - 0.05, 0.005, 0.052),
            location=(panel_cx, 0.013, 0.065), mat_name="ContourYellow", col=col, parent=piv
        )
        # 80 km/h speed limit disc on right door
        if sx > 0:
            C.make_decal_plate(
                f"{pname}_Speed80", width=0.21, height=0.21, thickness=0.005, facing="-Y",
                location=(inward * 0.36, 0.013, 1.88), mat_name="SpeedDisc_80", col=col, parent=piv
            )

    return pivots


def build_jost_landing_legs(col):
    """
    Build heavy dual JOST telescopic landing gear legs at Y = +5.45.
    Fixed twin outer leg housings + diagonal chassis braces + cross-shaft + right-side 2-speed hand crank.
    Movable `LandingLegs` pivot holds twin inner galvanized telescopic tubes + articulating sand shoes.
    Rest pose bottom sits at Z = 0.42 m so ExpVehicleRig::setLandingLegs(1.0) lowers -0.42 m cleanly to Z = 0.00 m!
    """
    leg_x = 0.90

    # Fixed JOST outer square leg housings, chassis gusset plates, cross-braces & drive shaft
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"LandingGear_OuterLeg_{tag}", size=(0.175, 0.175, 0.78),
            location=(sx * leg_x, Y_LEGS, 0.91), bevel=0.008,
            mat_name="ChassisSteel", col=col
        )
        # Heavy triangular gusset mounting bracket bolted directly to main I-beam
        C.make_box(
            f"LandingGear_MountPlate_{tag}", size=(0.42, 0.28, 0.14),
            location=(sx * 0.78, Y_LEGS, 1.24), bevel=0.006,
            mat_name="ChassisSteel", col=col
        )
        # Longitudinal diagonal stabilizer brace from lower leg back to main I-beam
        C.make_beam(
            f"LandingGear_DiagBrace_{tag}",
            (sx * leg_x, Y_LEGS - 0.06, 0.64),
            (sx * 0.64, Y_LEGS - 0.62, 1.06),
            width=0.052, height=0.052, bevel=0.003,
            mat_name="ChassisSteel", col=col
        )
        # Lateral diagonal brace to cross-member
        C.make_beam(
            f"LandingGear_CrossBrace_{tag}",
            (sx * leg_x, Y_LEGS, 0.66),
            (0.0, Y_LEGS, 1.12),
            width=0.048, height=0.048, bevel=0.003,
            mat_name="ChassisSteel", col=col
        )

    # Transverse horizontal synchronizing shaft & cross-bar connecting left & right JOST housings
    C.make_cylinder(
        "LandingGear_SyncShaft", radius=0.022, depth=leg_x * 2.0, segments=14, axis="X",
        location=(0.0, Y_LEGS, 0.96), mat_name="GalvanizedSteel", col=col
    )
    C.make_box(
        "LandingGear_TieBar", size=(leg_x * 2.0, 0.052, 0.056),
        location=(0.0, Y_LEGS, 0.72), bevel=0.003, mat_name="ChassisSteel", col=col
    )

    # Right-side 2-speed JOST gearbox & stowed hand crank (Kurbel)
    C.make_box(
        "LandingGear_Gearbox", size=(0.11, 0.22, 0.26),
        location=(leg_x + 0.12, Y_LEGS, 0.96), bevel=0.008,
        mat_name="ChassisSteel", col=col
    )
    C.make_cylinder(
        "LandingGear_CrankSpindle", radius=0.018, depth=0.16, segments=12, axis="X",
        location=(leg_x + 0.20, Y_LEGS, 0.96), mat_name="GalvanizedSteel", col=col
    )
    C.make_beam(
        "LandingGear_CrankArm",
        (leg_x + 0.26, Y_LEGS, 0.96), (leg_x + 0.26, Y_LEGS - 0.08, 0.64),
        width=0.024, height=0.028, bevel=0.003, mat_name="GalvanizedSteel", col=col
    )
    C.make_cylinder(
        "LandingGear_CrankGrip", radius=0.016, depth=0.12, segments=12, axis="X",
        location=(leg_x + 0.20, Y_LEGS - 0.08, 0.64), bevel=0.004,
        mat_name="BlackPlastic", col=col
    )

    # Movable `LandingLegs` pivot at (0.0, +5.45, 0.85)
    piv = C.make_empty("LandingLegs", location=(0.0, Y_LEGS, 0.85), col=col, size=0.24)
    for sx, tag in ((-1, "L"), (1, "R")):
        # Inner galvanized telescopic square leg (local Z = -0.38..+0.22 => world Z = 0.47..1.07)
        C.make_box(
            f"LandingLegs_InnerTube_{tag}", size=(0.130, 0.130, 0.60),
            location=(sx * leg_x, 0.0, -0.08), bevel=0.005,
            mat_name="GalvanizedSteel", col=col, parent=piv
        )
        # Articulating heavy steel sand shoe (local Z = -0.43..-0.37 => world Z_bottom = 0.42 at rest!)
        C.make_box(
            f"LandingLegs_SandShoe_{tag}", size=(0.30, 0.34, 0.056),
            location=(sx * leg_x, 0.0, -0.402), bevel=0.008,
            mat_name="ForgedSteel", col=col, parent=piv
        )
        C.make_cylinder(
            f"LandingLegs_ShoePin_{tag}", radius=0.022, depth=0.20, segments=14, axis="X",
            location=(sx * leg_x, 0.0, -0.355), mat_name="ForgedSteel", col=col, parent=piv
        )
    return piv


def build_wheels(col):
    """Build all 6 super-single wheel pivots (`Wheel_L1`, `Wheel_R1`, `Wheel_L2`, `Wheel_R2`, `Wheel_L3`, `Wheel_R3`)."""
    pivots = {}
    for ax_idx, ay in enumerate(AXLE_Y, start=1):
        for sx, stag in ((-1, "L"), (1, "R")):
            pname = f"Wheel_{stag}{ax_idx}"
            piv = C.make_empty(pname, location=(sx * TRACK_HALF, ay, WHEEL_R), col=col, size=0.20)
            C.make_trailer_wheel(
                pname, tire_r=WHEEL_R, tire_w=TIRE_W, rim_r=RIM_R,
                dual=False, lug_count=10, side_sign=sx, col=col, parent=piv
            )
            pivots[pname] = piv
    return pivots


def build_semi_trailer(save=True, export_glb=True):
    """Build complete semi_trailer, run BVH audit, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_chassis = C.get_or_create_collection("01_Chassis_Kingpin_TriAxle")
    col_body = C.get_or_create_collection("02_Curtainsider_Interior")
    col_open = C.get_or_create_collection("03_Doors_LandingLegs")
    col_wheels = C.get_or_create_collection("04_TriAxle_Wheels")

    build_ladder_chassis_and_kingpin(col_chassis)
    build_superstructure_and_interior(col_body)
    build_rear_lighting_apron(col_body)
    build_rear_doors(col_open)
    build_jost_landing_legs(col_open)
    build_wheels(col_wheels)

    floating, components, stats = C.run_world_space_bvh_audit("semi_trailer")

    if export_glb:
        C.export_clean_glb("semi_trailer.glb")

    C.setup_studio(
        cam_loc=(-11.50, 12.60, 4.10),
        cam_tgt=(0.00, 2.55, 1.95),
        lens=36.0, floor_size=64.0, light_scale=2.0
    )
    if save:
        C.save_blend("semi_trailer.blend")

    return floating, components, stats


if __name__ == "__main__":
    build_semi_trailer(save=True, export_glb=True)
