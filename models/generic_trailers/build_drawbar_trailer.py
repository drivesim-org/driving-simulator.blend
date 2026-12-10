# SPDX-License-Identifier: AGPL-3.0-only
"""
Build the German CE tandem center-axle box truck trailer (`drawbar_trailer`, Krone / Schmitz style).

Exact game physics dimensions (`src/sim/trailer.h` -> TANDEM_TRAILER):
  - Origin (0, 0, 0): ground directly under center of tandem axles
  - Tandem dual-tire axles: Y = +0.65 and Y = -0.65 (axleSpread = 1.30 m)
  - Track width:  2.04 m (X = +/-1.02 m)
  - Wheel radius: 0.40 m (dual 235/75 R17.5 tires touching Z = 0.000 m)
  - A-frame drawbar DIN 40/50 towing eye: Y = +5.40 m, Z = 0.72 m
  - Box body:     Y = -2.50 m (rear) to Y = +3.90 m (front), length = 6.40 m (total 7.90 m)
  - Width:        2.50 m (X = +/-1.25 m)
  - Roof height:  3.60 m, cargo floor height: Z = 1.15 m
  - Pivots:       RearDoor_L (-1.24, -2.50, 1.15), RearDoor_R (+1.24, -2.50, 1.15),
                  LandingLegs (0.0, +3.45, 0.85), Wheel_L1, Wheel_R1, Wheel_L2, Wheel_R2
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
AXLE_Y = (+0.65, -0.65)
TRACK_HALF = 1.02
WHEEL_R = 0.40
TIRE_W = 0.205
DUAL_GAP = 0.028
RIM_R = 0.225

Y_REAR = -2.50
Y_FRONT = +3.90
Y_HITCH = +5.40
Z_HITCH = 0.72
HALF_W = 1.25
Z_FLOOR = 1.15
Z_ROOF = 3.60
Y_LEGS = +3.45


def build_chassis_and_running_gear(col):
    """Build steel I-beam chassis frame, cross-members, air suspension tandem axles, and underbody gear."""
    rail_x = 0.49
    # Main longitudinal steel I-beam rails (web + top & bottom flanges)
    rail_len = (Y_FRONT - 0.04) - (Y_REAR + 0.08)
    rail_cy = 0.5 * ((Y_FRONT - 0.04) + (Y_REAR + 0.08))
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(f"Chassis_IBeamWeb_{tag}", size=(0.024, rail_len, 0.23),
                   location=(sx * rail_x, rail_cy, 0.94), mat_name="ChassisSteel", col=col)
        C.make_box(f"Chassis_IBeamTop_{tag}", size=(0.115, rail_len, 0.022),
                   location=(sx * rail_x, rail_cy, 1.055), bevel=0.003, mat_name="ChassisSteel", col=col)
        C.make_box(f"Chassis_IBeamBot_{tag}", size=(0.115, rail_len, 0.022),
                   location=(sx * rail_x, rail_cy, 0.825), bevel=0.003, mat_name="ChassisSteel", col=col)

    # Transverse chassis cross-members supporting cargo deck
    for idx, yc in enumerate((-2.38, -1.80, -1.25, -0.65, 0.00, 0.65, 1.30, 1.95, 2.60, 3.20, 3.45, 3.84)):
        C.make_box(
            f"Chassis_CrossMember_{idx}", size=(HALF_W * 2.0 - 0.10, 0.075, 0.075),
            location=(0.0, yc, 1.078), bevel=0.004, mat_name="ChassisSteel", col=col
        )

    # Tandem axle running gear: tubular axles, trailing arms, air bellows, shocks, & mudguards
    for ax_idx, ay in enumerate(AXLE_Y, start=1):
        # Main commercial axle tube
        C.make_cylinder(
            f"Axle_{ax_idx}_Tube", radius=0.064, depth=1.68, segments=22, axis="X",
            location=(0.0, ay, WHEEL_R), mat_name="ChassisSteel", col=col
        )
        for sx, stag in ((-1, "L"), (1, "R")):
            # Axle stub spindle reaching firmly into wheel hub/brake drum
            C.make_cylinder(
                f"Axle_{ax_idx}_Spindle_{stag}", radius=0.045, depth=0.38, segments=18,
                axis="X", location=(sx * (TRACK_HALF - 0.14), ay, WHEEL_R),
                mat_name="ForgedSteel", col=col
            )
            # Front hanger bracket welded beneath main I-beam
            C.make_box(
                f"Susp_{ax_idx}_Hanger_{stag}", size=(0.11, 0.14, 0.34),
                location=(sx * rail_x, ay + 0.34, 0.68), bevel=0.005,
                mat_name="ChassisSteel", col=col
            )
            # Heavy parabolic trailing arm from hanger under axle back to air bellows
            C.make_beam(
                f"Susp_{ax_idx}_Arm_{stag}",
                (sx * rail_x, ay + 0.34, 0.54),
                (sx * rail_x, ay - 0.28, 0.42),
                width=0.082, height=0.056, bevel=0.005,
                mat_name="ChassisSteel", col=col
            )
            # Axle clamp U-bolt saddle block joining axle tube to trailing arm
            C.make_box(
                f"Susp_{ax_idx}_Clamp_{stag}", size=(0.12, 0.15, 0.16),
                location=(sx * rail_x, ay, 0.45), bevel=0.005,
                mat_name="ForgedSteel", col=col
            )
            # Ribbed rubber air suspension bellows (Luftfederbalg)
            C.make_air_spring_bellows(
                f"Susp_{ax_idx}_AirBag_{stag}",
                location=(sx * rail_x, ay - 0.25, 0.635),
                radius=0.132, height=0.39, col=col
            )
            # Angled hydraulic shock absorber (Stossdaempfer)
            C.make_rod(
                f"Susp_{ax_idx}_Shock_{stag}",
                (sx * (rail_x + 0.08), ay + 0.06, 0.44),
                (sx * (rail_x + 0.04), ay + 0.24, 0.84),
                radius=0.024, segments=12, mat_name="BlackPlastic", col=col
            )
            # Brake chamber diaphragm canister on axle
            C.make_cylinder(
                f"Axle_{ax_idx}_BrakeChamber_{stag}", radius=0.068, depth=0.14, segments=16,
                axis="Y", location=(sx * (rail_x + 0.16), ay + 0.12, 0.50), bevel=0.008,
                mat_name="ChassisSteel", col=col
            )
            # Individual curved black polypropylene mudguard arch over each dual wheel
            C.make_curved_mudguard(
                f"Mudguard_{ax_idx}_{stag}",
                wheel_center=(sx * TRACK_HALF, ay, WHEEL_R),
                radius=0.465, width=0.47, thickness=0.015, arc_deg=172.0,
                chassis_x=rail_x, side_sign=sx,
                add_flap=(ax_idx == 2), flap_len=0.28, col=col
            )

    # Twin horizontal pneumatic air brake tanks tucked cleanly between chassis rails
    for idx, tz in enumerate((0.68, 0.86)):
        C.make_cylinder(
            f"AirTank_{idx}", radius=0.092, depth=0.82, segments=20, axis="Y",
            location=(0.0, 1.92, tz), bevel=0.018, mat_name="ChassisSteel", col=col
        )
        for by in (1.66, 2.18):
            C.make_box(
                f"AirTank_{idx}_Bracket_{int(by*100)}", size=(rail_x * 2.0, 0.035, 0.035),
                location=(0.0, by, tz + 0.09), mat_name="GalvanizedSteel", col=col
            )

    # Side anodized aluminum cyclist underrun guards (Seitlicher Unterfahrschutz)
    for sx, tag in ((-1, "L"), (1, "R")):
        gx = sx * (HALF_W - 0.045)
        # Forward guard span between landing leg and front tandem wheel
        y0, y1 = 1.38, 3.32
        for r_idx, rz in enumerate((0.46, 0.62, 0.78)):
            C.make_box(
                f"SideGuard_FrontRail_{tag}_{r_idx}", size=(0.032, y1 - y0, 0.075),
                location=(gx, 0.5 * (y0 + y1), rz), bevel=0.004,
                mat_name="AluminumExtrusion", col=col
            )
        for s_idx, sy in enumerate((1.62, 2.38, 3.12)):
            C.make_box(
                f"SideGuard_FrontPost_{tag}_{s_idx}", size=(0.042, 0.046, 0.66),
                location=(gx - sx * 0.03, sy, 0.76), bevel=0.003,
                mat_name="GalvanizedSteel", col=col
            )
            C.make_beam(
                f"SideGuard_FrontBrace_{tag}_{s_idx}",
                (gx - sx * 0.03, sy, 0.62), (sx * rail_x, sy, 0.90),
                width=0.036, height=0.036, bevel=0.002,
                mat_name="GalvanizedSteel", col=col
            )
        # Rear short guard span behind rear tandem wheel
        ry0, ry1 = -2.32, -1.32
        for r_idx, rz in enumerate((0.46, 0.62, 0.78)):
            C.make_box(
                f"SideGuard_RearRail_{tag}_{r_idx}", size=(0.032, ry1 - ry0, 0.075),
                location=(gx, 0.5 * (ry0 + ry1), rz), bevel=0.004,
                mat_name="AluminumExtrusion", col=col
            )
        for s_idx, sy in enumerate((-2.14, -1.52)):
            C.make_box(
                f"SideGuard_RearPost_{tag}_{s_idx}", size=(0.042, 0.046, 0.66),
                location=(gx - sx * 0.03, sy, 0.76), bevel=0.003,
                mat_name="GalvanizedSteel", col=col
            )
            C.make_beam(
                f"SideGuard_RearBrace_{tag}_{s_idx}",
                (gx - sx * 0.03, sy, 0.62), (sx * rail_x, sy, 0.90),
                width=0.036, height=0.036, bevel=0.002,
                mat_name="GalvanizedSteel", col=col
            )

    # Underbody spare tire carrier on right side (Y = +2.35) holding horizontal 17.5" spare wheel
    sp_x, sp_y, sp_z = +0.58, 2.32, 0.64
    C.make_box("Spare_CradleBarF", size=(0.68, 0.048, 0.042),
               location=(sp_x, sp_y + 0.34, sp_z - 0.13), bevel=0.003, mat_name="GalvanizedSteel", col=col)
    C.make_box("Spare_CradleBarR", size=(0.68, 0.048, 0.042),
               location=(sp_x, sp_y - 0.34, sp_z - 0.13), bevel=0.003, mat_name="GalvanizedSteel", col=col)
    for dy in (-0.34, +0.34):
        for dx in (-0.28, +0.28):
            C.make_box(
                f"Spare_Hanger_{int((dx+1)*10)}_{int((dy+1)*10)}",
                size=(0.042, 0.042, 0.56),
                location=(sp_x + dx, sp_y + dy, sp_z + 0.14),
                mat_name="GalvanizedSteel", col=col
            )
    C.make_cylinder("Spare_Tire", radius=0.38, depth=0.20, segments=26, axis="Z",
                    location=(sp_x, sp_y, sp_z), bevel=0.018, mat_name="TireRubber", col=col)
    C.make_cylinder("Spare_Rim", radius=0.22, depth=0.21, segments=22, axis="Z",
                    location=(sp_x, sp_y, sp_z), bevel=0.005, mat_name="RimSilver", col=col)

    # Molded black polymer underbody tool box (Staukasten) on left side (Y = +2.32)
    C.make_box("ToolBox_Body", size=(0.56, 0.72, 0.44),
               location=(-0.82, 2.32, 0.80), bevel=0.012, mat_name="BlackPlastic", col=col)
    for lx in (-0.18, +0.18):
        C.make_box(f"ToolBox_Latch_{int((lx+1)*10)}", size=(0.018, 0.065, 0.085),
                   location=(-1.102, 2.32 + lx, 0.78), bevel=0.003, mat_name="StainlessSteel", col=col)
    C.make_box("ToolBox_MountBracket", size=(0.46, 0.56, 0.10),
               location=(-0.74, 2.32, 1.03), mat_name="GalvanizedSteel", col=col)

    # Rear steel underrun protection bumper (ECE R58, Z = 0.46..0.58)
    C.make_box(
        "Rear_UnderrunBeam", size=(HALF_W * 2.0 - 0.14, 0.105, 0.115),
        location=(0.0, Y_REAR + 0.08, 0.515), bevel=0.006,
        mat_name="GalvanizedSteel", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_beam(
            f"Rear_UnderrunStrutV_{tag}",
            (sx * rail_x, Y_REAR + 0.12, 0.52),
            (sx * rail_x, Y_REAR + 0.14, 0.88),
            width=0.072, height=0.072, bevel=0.004, mat_name="ChassisSteel", col=col
        )
        C.make_beam(
            f"Rear_UnderrunBrace_{tag}",
            (sx * rail_x, Y_REAR + 0.12, 0.54),
            (sx * rail_x, Y_REAR + 0.58, 0.85),
            width=0.056, height=0.056, bevel=0.004, mat_name="ChassisSteel", col=col
        )


def build_drawbar_and_hoses(col):
    """Build heavy galvanized A-frame drawbar, DIN 40/50 towing eye at Y=+5.40 Z=0.72, and coiled air/electric lines."""
    # Twin heavy galvanized steel A-frame drawbar beams
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_beam(
            f"Drawbar_Arm_{tag}",
            (sx * 0.49, Y_FRONT - 0.04, 0.86),
            (sx * 0.075, Y_HITCH - 0.24, Z_HITCH),
            width=0.072, height=0.115, bevel=0.005,
            mat_name="GalvanizedSteel", col=col
        )
        # Pivot clevis ear under main chassis rail
        C.make_box(
            f"Drawbar_PivotEar_{tag}", size=(0.13, 0.18, 0.16),
            location=(sx * 0.49, Y_FRONT - 0.04, 0.85), bevel=0.005,
            mat_name="ChassisSteel", col=col
        )

    # Drawbar cross-braces & front welded nose gusset box
    C.make_box("Drawbar_CrossMid", size=(0.68, 0.078, 0.095),
               location=(0.0, 4.52, 0.785), bevel=0.004, mat_name="GalvanizedSteel", col=col)
    C.make_box("Drawbar_NoseBlock", size=(0.21, 0.28, 0.125),
               location=(0.0, Y_HITCH - 0.24, Z_HITCH), bevel=0.008, mat_name="GalvanizedSteel", col=col)

    # Forged DIN 40/50 towing eye shank + heavy steel ring centered near Y = +5.36 (front edge at +5.41)
    C.make_cylinder(
        "Drawbar_EyeShank", radius=0.036, depth=0.22, segments=18, axis="Y",
        location=(0.0, Y_HITCH - 0.14, Z_HITCH), mat_name="ForgedSteel", col=col
    )
    C.make_hollow_cylinder(
        "Drawbar_TowingEye", r_outer=0.060, r_inner=0.025, depth=0.052, segments=26,
        axis="Z", location=(0.0, Y_HITCH - 0.055, Z_HITCH),
        mat_name="ForgedSteel", col=col
    )

    # Height-adjusting drawbar spring/turnbuckle stabilizer strut
    C.make_rod(
        "Drawbar_HeightAdjuster",
        (0.0, Y_FRONT - 0.02, 1.08),
        (0.0, 4.52, 0.81),
        radius=0.018, segments=12, mat_name="GalvanizedSteel", col=col
    )

    # Drawbar pneumatic/electrical hose support gantry stand (Y = +4.84)
    C.make_rod(
        "Drawbar_HoseStand",
        (0.0, 4.52, 0.82), (0.0, 4.78, 1.04),
        radius=0.016, segments=12, mat_name="GalvanizedSteel", col=col
    )
    C.make_box(
        "Drawbar_HoseHeadBar", size=(0.28, 0.042, 0.045),
        location=(0.0, 4.78, 1.04), bevel=0.004, mat_name="GalvanizedSteel", col=col
    )

    # Front bulkhead coupling socket panel (Y = +3.90, Z = 1.24)
    C.make_box(
        "Front_BulkheadSocketBox", size=(0.44, 0.075, 0.15),
        location=(0.0, Y_FRONT + 0.025, 1.24), bevel=0.006,
        mat_name="ChassisSteel", col=col
    )

    # Coiled Red (supply / Vorrat), Yellow (control / Bremse), & Black 24V ABS/lighting spiral hoses
    hose_specs = [
        ("Hose_RedSupply",   -0.11, "AirHoseRed",    0.026, 0.0085, 13),
        ("Hose_YellowBrake", +0.11, "AirHoseYellow", 0.026, 0.0085, 13),
        ("Cable_24V_Spiral",  0.00, "CableBlack",    0.022, 0.0075, 15),
    ]
    for hname, hx, hmat, cr, tr, turns in hose_specs:
        # Palm coupling / plug boss at bulkhead & at drawbar park bracket
        C.make_cylinder(
            f"{hname}_BulkheadPort", radius=0.022, depth=0.055, segments=14, axis="Y",
            location=(hx, Y_FRONT + 0.062, 1.24), mat_name=hmat, col=col
        )
        C.make_cylinder(
            f"{hname}_ParkCap", radius=0.024, depth=0.058, segments=14, axis="Y",
            location=(hx, 4.80, 1.04), mat_name=hmat, col=col
        )
        C.make_coil_hose(
            hname,
            [
                (hx, Y_FRONT + 0.062, 1.24),
                (hx * 1.15, 4.18, 1.12),
                (hx * 1.10, 4.50, 0.98),
                (hx, 4.80, 1.04),
            ],
            coil_radius=cr, tube_radius=tr, turns=turns,
            mat_name=hmat, col=col
        )


def build_box_body_and_interior(col):
    """Build insulated white/silver Krone/Schmitz cargo box, hardwood deck, interior lashing tracks & livery."""
    wall_t = 0.052
    roof_t = 0.055
    floor_t = 0.058

    # Heavy commercial hardwood plank cargo deck (top strictly at Z = 1.15)
    C.make_box(
        "Cargo_HardwoodDeck", size=(HALF_W * 2.0 - 0.06, Y_FRONT - Y_REAR - 0.06, floor_t),
        location=(0.0, 0.5 * (Y_FRONT + Y_REAR), Z_FLOOR - floor_t * 0.5),
        bevel=0.003, mat_name="HardwoodDeck", col=col, box_uv_scale=0.55
    )

    # Outer insulated sandwich side walls (Paint) + inner bright GRP lining + aluminum kick-plates + lashing tracks
    box_len = Y_FRONT - Y_REAR
    box_cy = 0.5 * (Y_FRONT + Y_REAR)
    wall_h = Z_ROOF - Z_FLOOR - 0.06
    wall_cz = Z_FLOOR + 0.02 + wall_h * 0.5

    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Box_SideWall_{tag}", size=(wall_t, box_len - 0.08, wall_h),
            location=(sx * (HALF_W - wall_t * 0.5), box_cy, wall_cz),
            bevel=0.003, mat_name="Paint", col=col
        )
        # Inner insulated wall surface
        C.make_box(
            f"Box_SideInner_{tag}", size=(0.010, box_len - 0.14, wall_h - 0.04),
            location=(sx * (HALF_W - wall_t - 0.003), box_cy, wall_cz),
            mat_name="InteriorWall", col=col
        )
        # Lower anodized aluminum forklift kick-plate (Scheuerleiste)
        C.make_box(
            f"Interior_KickPlate_{tag}", size=(0.014, box_len - 0.16, 0.28),
            location=(sx * (HALF_W - wall_t - 0.009), box_cy, Z_FLOOR + 0.14),
            bevel=0.002, mat_name="AluminumExtrusion", col=col
        )
        # Dual horizontal galvanized slotted cargo lashing tracks (Zurrschienen)
        for t_idx, tz in enumerate((1.88, 2.58)):
            C.make_box(
                f"Interior_LashingTrack_{tag}_{t_idx}", size=(0.016, box_len - 0.24, 0.115),
                location=(sx * (HALF_W - wall_t - 0.010), box_cy, tz),
                bevel=0.002, mat_name="GalvanizedSteel", col=col
            )
        # Clean white/blue DriveSim.org side fleet stripe & branding plate (positioned clear of 270 deg folded rear doors!)
        C.make_decal_plate(
            f"Box_SideLivery_{tag}", width=4.85, height=1.78, thickness=0.006,
            facing="-X" if sx < 0 else "+X",
            location=(sx * (HALF_W + 0.0015), 1.32, 2.34),
            mat_name="Livery_DrawbarSide", col=col
        )
        # Reflective yellow lower contour tape along side rave rail
        C.make_box(
            f"ContourTape_Side_{tag}", size=(0.006, box_len - 0.20, 0.052),
            location=(sx * (HALF_W + 0.002), box_cy, Z_FLOOR - 0.01),
            mat_name="ContourYellow", col=col
        )
        # Amber side marker LEDs along lower side rave rail
        for m_idx, my in enumerate((-1.95, 0.00, 1.95, 3.45)):
            C.make_box(
                f"SideMarker_{tag}_{m_idx}", size=(0.018, 0.095, 0.038),
                location=(sx * (HALF_W + 0.006), my, 1.075), bevel=0.003,
                mat_name="MarkerAmber", col=col
            )

    # Front insulated wall + interior protection board + front header DriveSim banner
    C.make_box(
        "Box_FrontWall", size=(HALF_W * 2.0 - 0.08, wall_t, wall_h + 0.02),
        location=(0.0, Y_FRONT - wall_t * 0.5, wall_cz),
        bevel=0.004, mat_name="Paint", col=col
    )
    C.make_box(
        "Box_FrontInnerKick", size=(HALF_W * 2.0 - 0.14, 0.018, 1.25),
        location=(0.0, Y_FRONT - wall_t - 0.008, Z_FLOOR + 0.625),
        mat_name="PhenolicWoodFloor", col=col, box_uv_scale=0.6
    )
    C.make_decal_plate(
        "Box_FrontHeaderBanner", width=1.88, height=0.50, thickness=0.006, facing="+Y",
        location=(0.0, Y_FRONT + 0.002, 3.05), mat_name="Livery_Banner", col=col
    )

    # Insulated roof panel (outer top strictly at Z = 3.60) + translucent skylight strip + interior LED bars
    C.make_box(
        "Box_RoofLeft", size=(0.78, box_len - 0.06, roof_t),
        location=(-0.84, box_cy, Z_ROOF - roof_t * 0.5), bevel=0.005, mat_name="Paint", col=col
    )
    C.make_box(
        "Box_RoofRight", size=(0.78, box_len - 0.06, roof_t),
        location=(+0.84, box_cy, Z_ROOF - roof_t * 0.5), bevel=0.005, mat_name="Paint", col=col
    )
    C.make_box(
        "Box_RoofSkylight", size=(0.94, box_len - 0.18, 0.024),
        location=(0.0, box_cy, Z_ROOF - 0.020), mat_name="RoofTranslucent", col=col
    )
    for idx, yb in enumerate((-1.80, -0.60, 0.60, 1.80, 3.00)):
        C.make_box(
            f"Interior_RoofBow_{idx}", size=(HALF_W * 2.0 - 0.12, 0.045, 0.036),
            location=(0.0, yb, Z_ROOF - 0.056), mat_name="AluminumExtrusion", col=col
        )

    # Anodized satin aluminum box perimeter rails, corner posts & galvanized rear portal frame
    for sx, tag in ((-1, "L"), (1, "R")):
        # Front vertical corner extrusion (strictly capped at Z_ROOF = 3.600)
        h_fc = Z_ROOF - (Z_FLOOR - 0.10)
        C.make_box(
            f"Alu_FrontCorner_{tag}", size=(0.088, 0.088, h_fc),
            location=(sx * (HALF_W - 0.038), Y_FRONT - 0.038, Z_ROOF - h_fc * 0.5),
            bevel=0.018, mat_name="AluminumExtrusion", col=col
        )
        # Rear stainless/galvanized structural portal corner post (strictly capped at Z_ROOF = 3.600)
        h_rp = Z_ROOF - (Z_FLOOR - 0.14)
        C.make_box(
            f"Portal_RearPost_{tag}", size=(0.088, 0.095, h_rp),
            location=(sx * (HALF_W - 0.042), Y_REAR + 0.048, Z_ROOF - h_rp * 0.5),
            bevel=0.008, mat_name="AluminumExtrusion", col=col
        )
        # Upper roof cant rail
        C.make_box(
            f"Alu_RoofCantRail_{tag}", size=(0.082, box_len, 0.092),
            location=(sx * (HALF_W - 0.038), box_cy, Z_ROOF - 0.046),
            bevel=0.014, mat_name="AluminumExtrusion", col=col
        )
        # Lower heavy side rave rail
        C.make_box(
            f"Alu_BottomRave_{tag}", size=(0.072, box_len, 0.125),
            location=(sx * (HALF_W - 0.032), box_cy, Z_FLOOR - 0.042),
            bevel=0.006, mat_name="AluminumExtrusion", col=col
        )
        # Front white outline marker lamps (top & bottom corners)
        C.make_box(
            f"FrontOutlineMarkerTop_{tag}", size=(0.042, 0.026, 0.042),
            location=(sx * (HALF_W - 0.04), Y_FRONT + 0.008, Z_ROOF - 0.045), bevel=0.004,
            mat_name="MarkerWhite", col=col
        )
        C.make_box(
            f"FrontOutlineMarkerBot_{tag}", size=(0.048, 0.030, 0.042),
            location=(sx * (HALF_W - 0.03), Y_FRONT + 0.010, Z_FLOOR + 0.02), bevel=0.004,
            mat_name="MarkerWhite", col=col
        )
        # Rear upper red corner outline marker lamp
        C.make_box(
            f"RearOutlineMarkerTop_{tag}", size=(0.044, 0.028, 0.044),
            location=(sx * (HALF_W - 0.04), Y_REAR - 0.006, Z_ROOF - 0.045), bevel=0.004,
            mat_name="TailLight", col=col
        )
        # Heavy black rubber dock bumper block at rear lower corner
        C.make_box(
            f"Rear_DockBumper_{tag}", size=(0.095, 0.085, 0.165),
            location=(sx * (HALF_W - 0.095), Y_REAR - 0.022, Z_FLOOR - 0.075), bevel=0.012,
            mat_name="RubberBumper", col=col
        )

    # Front & rear top headers + rear threshold sill
    C.make_box("Alu_FrontHeader", size=(HALF_W * 2.0, 0.090, 0.095),
               location=(0.0, Y_FRONT - 0.040, Z_ROOF - 0.048), bevel=0.014, mat_name="AluminumExtrusion", col=col)
    C.make_box("Alu_FrontBottom", size=(HALF_W * 2.0, 0.082, 0.125),
               location=(0.0, Y_FRONT - 0.038, Z_FLOOR - 0.042), bevel=0.006, mat_name="AluminumExtrusion", col=col)
    C.make_box("Portal_RearHeader", size=(HALF_W * 2.0, 0.098, 0.105),
               location=(0.0, Y_REAR + 0.048, Z_ROOF - 0.052), bevel=0.008, mat_name="AluminumExtrusion", col=col)
    C.make_box("Portal_RearSill", size=(HALF_W * 2.0, 0.115, 0.135),
               location=(0.0, Y_REAR + 0.055, Z_FLOOR - 0.068), bevel=0.006, mat_name="GalvanizedSteel", col=col)


def build_rear_lamps_and_plate(col):
    """Build recessed rear light carrier, commercial multi-chamber lamps, triangular reflectors, & plate."""
    bar_y = Y_REAR + 0.095
    bar_z = 0.855
    C.make_box(
        "Rear_LightCarrier", size=(HALF_W * 2.0 - 0.12, 0.11, 0.21),
        location=(0.0, bar_y, bar_z), bevel=0.006, mat_name="ChassisSteel", col=col
    )
    # Gusset brackets tying light carrier cleanly up into rear sill
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Rear_LightCarrierStay_{tag}", size=(0.09, 0.14, 0.22),
            location=(sx * 0.88, bar_y + 0.02, 0.99), mat_name="ChassisSteel", col=col
        )
        C.make_lamp_cluster(
            f"RearLamp_{tag}",
            location=(sx * 0.92, bar_y - 0.055, bar_z),
            side_sign=sx, scale=1.05, col=col
        )
        # Mandatory German red triangular trailer retroreflector
        C.make_triangle_reflector(
            f"RearTriReflector_{tag}",
            location=(sx * 0.52, bar_y - 0.056, bar_z - 0.006),
            size=0.155, mat_name="ReflectorRed", col=col
        )

    # Rear German license plate ('K DS 600') + black frame + illuminators
    C.make_box("Rear_LicenseFrame", size=(0.54, 0.020, 0.130),
               location=(0.0, bar_y - 0.054, bar_z), bevel=0.003, mat_name="BlackPlastic", col=col)
    C.make_decal_plate(
        "Rear_LicensePlate", width=0.52, height=0.112, thickness=0.006, facing="-Y",
        location=(0.0, bar_y - 0.064, bar_z), mat_name="LicensePlate_Drawbar", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(f"Rear_PlateLamp_{tag}", size=(0.058, 0.028, 0.026),
                   location=(sx * 0.16, bar_y - 0.068, bar_z + 0.075), bevel=0.003,
                   mat_name="BlackPlastic", col=col)


def build_rear_doors(col):
    """
    Build opening pivots `RearDoor_L` (-1.24, -2.50, 1.15) and `RearDoor_R` (+1.24, -2.50, 1.15).
    Each insulated door sits cleanly inside the rear portal frame and swings outward 266-270 deg
    flat against the trailer side wall without clipping!
    """
    door_h = (Z_ROOF - 0.105) - Z_FLOOR  # 2.345 m
    door_w = 1.210
    door_t = 0.048

    pivots = {}
    for sx, tag in ((-1, "L"), (1, "R")):
        pname = f"RearDoor_{tag}"
        piv = C.make_empty(pname, location=(sx * 1.24, Y_REAR, Z_FLOOR), col=col, size=0.22)
        pivots[pname] = piv

        # Local X runs inward from outer corner hinge toward center X = 0
        inward = -sx
        panel_cx = inward * (0.025 + door_w * 0.5)
        # Door panel sits slightly recessed forward of hinge axis (Y_local = +0.015..+0.063)
        # so when swung 266 deg around Z, the panel clears the +/-1.25 side wall cleanly!
        C.make_box(
            f"{pname}_Panel", size=(door_w, door_t, door_h),
            location=(panel_cx, 0.039, door_h * 0.5 + 0.005), bevel=0.004,
            mat_name="Paint", col=col, parent=piv
        )
        # Perimeter rubber weather seal around door edge
        C.make_box(
            f"{pname}_SealEdge", size=(0.024, 0.040, door_h + 0.01),
            location=(inward * (0.025 + door_w), 0.039, door_h * 0.5 + 0.005),
            mat_name="RubberBumper", col=col, parent=piv
        )
        # Interior insulated door lining + aluminum inner perimeter frame & reinforcement ribs
        C.make_box(
            f"{pname}_Inner", size=(door_w - 0.04, 0.010, door_h - 0.04),
            location=(panel_cx, 0.064, door_h * 0.5 + 0.005),
            mat_name="InteriorWall", col=col, parent=piv
        )
        for ib_tag, ibz in (("Bot", 0.05), ("Mid", door_h * 0.50), ("Top", door_h - 0.04)):
            C.make_box(
                f"{pname}_InnerFrameH_{ib_tag}", size=(door_w - 0.02, 0.014, 0.055),
                location=(panel_cx, 0.066, ibz), bevel=0.002,
                mat_name="AluminumExtrusion", col=col, parent=piv
            )
        for iv_tag, ivx in (("Hinge", inward * 0.05), ("Center", inward * (door_w - 0.005))):
            C.make_box(
                f"{pname}_InnerFrameV_{iv_tag}", size=(0.052, 0.014, door_h - 0.02),
                location=(ivx, 0.066, door_h * 0.5 + 0.005), bevel=0.002,
                mat_name="AluminumExtrusion", col=col, parent=piv
            )

        # 4 heavy stainless-steel strap hinges connecting door to hinge pin at local (0, 0)
        for h_idx, hz in enumerate((0.20, 0.86, 1.54, 2.16)):
            C.make_cylinder(
                f"{pname}_HingePin_{h_idx}", radius=0.016, depth=0.072, segments=14, axis="Z",
                location=(0.0, 0.002, hz), mat_name="StainlessSteel", col=col, parent=piv
            )
            C.make_box(
                f"{pname}_HingeStrap_{h_idx}", size=(0.24, 0.018, 0.046),
                location=(inward * 0.11, 0.008, hz), bevel=0.003,
                mat_name="StainlessSteel", col=col, parent=piv
            )

        # Twin vertical stainless external locking bars (Drehstangenverschluss) per door
        for r_idx, x_frac in enumerate((0.56, 0.84)):
            C.make_door_lock_rod(
                f"{pname}_LockRod_{r_idx}",
                x_pos=inward * (0.025 + door_w * x_frac),
                y_face=0.015, z_bot=0.05, z_top=door_h - 0.03,
                handle_z=0.62, handle_dir=-inward,
                col=col, parent=piv
            )

        # ECE R70 red/yellow heavy trailer marker plate on lower door
        C.make_decal_plate(
            f"{pname}_ECE_R70", width=0.54, height=0.19, thickness=0.006, facing="-Y",
            location=(inward * 0.42, 0.013, 0.28), mat_name="ECE_R70_Plate", col=col, parent=piv
        )
        # Subtle blue fleet stripe continuation across mid door
        C.make_box(
            f"{pname}_FleetStripe", size=(door_w - 0.04, 0.005, 0.22),
            location=(panel_cx, 0.013, 1.18), mat_name="FleetBlue", col=col, parent=piv
        )
        # Reflective white/yellow contour border on outer vertical & top edges
        C.make_box(
            f"{pname}_ContourV", size=(0.048, 0.005, door_h - 0.10),
            location=(inward * 0.07, 0.013, door_h * 0.5), mat_name="ContourYellow", col=col, parent=piv
        )
        C.make_box(
            f"{pname}_ContourTop", size=(door_w - 0.06, 0.005, 0.048),
            location=(panel_cx, 0.013, door_h - 0.04), mat_name="ContourYellow", col=col, parent=piv
        )
        # 80 km/h German speed disc on right door
        if sx > 0:
            C.make_decal_plate(
                f"{pname}_Speed80", width=0.20, height=0.20, thickness=0.005, facing="-Y",
                location=(inward * 0.36, 0.013, 1.72), mat_name="SpeedDisc_80", col=col, parent=piv
            )

    return pivots


def build_landing_leg(col):
    """
    Build front retractable drop-down support leg at Y = +3.45.
    Fixed outer steel housing bolts to chassis; movable `LandingLegs` pivot holds
    telescoping inner leg & sand shoe. Rest pose bottom is at Z = 0.42 m so
    ExpVehicleRig::setLandingLegs(1.0) translates -0.42 m down cleanly onto Z = 0.00 m!
    """
    # Fixed outer square leg housing + mounting gussets & hand crank on chassis
    C.make_box(
        "LandingLeg_OuterHousing", size=(0.145, 0.145, 0.58),
        location=(0.0, Y_LEGS, 0.77), bevel=0.006, mat_name="ChassisSteel", col=col
    )
    C.make_box(
        "LandingLeg_TopPlate", size=(0.38, 0.24, 0.045),
        location=(0.0, Y_LEGS, 1.06), bevel=0.004, mat_name="ChassisSteel", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_beam(
            f"LandingLeg_Brace_{tag}",
            (sx * 0.06, Y_LEGS, 0.62), (sx * 0.49, Y_LEGS, 0.94),
            width=0.044, height=0.044, bevel=0.003, mat_name="ChassisSteel", col=col
        )
    # Right-side hand crank shaft & folding crank arm
    C.make_cylinder(
        "LandingLeg_GearShaft", radius=0.018, depth=0.68, segments=14, axis="X",
        location=(0.36, Y_LEGS, 0.86), mat_name="GalvanizedSteel", col=col
    )
    C.make_beam(
        "LandingLeg_CrankArm",
        (0.68, Y_LEGS, 0.86), (0.68, Y_LEGS - 0.06, 0.62),
        width=0.022, height=0.026, bevel=0.003, mat_name="GalvanizedSteel", col=col
    )
    C.make_cylinder(
        "LandingLeg_CrankHandle", radius=0.015, depth=0.11, segments=12, axis="X",
        location=(0.73, Y_LEGS - 0.06, 0.62), bevel=0.003, mat_name="BlackPlastic", col=col
    )

    # Movable LandingLegs pivot (centered at Y = +3.45, Z = 0.85)
    piv = C.make_empty("LandingLegs", location=(0.0, Y_LEGS, 0.85), col=col, size=0.20)
    # Inner telescoping galvanized leg (local Z = -0.39..+0.16 => world Z = 0.46..1.01)
    C.make_box(
        "LandingLegs_InnerTube", size=(0.105, 0.105, 0.55),
        location=(0.0, 0.0, -0.115), bevel=0.005,
        mat_name="GalvanizedSteel", col=col, parent=piv
    )
    # Heavy articulating steel sand shoe (local Z = -0.43..-0.38 => world Z_bottom = 0.42 at rest!)
    C.make_box(
        "LandingLegs_SandShoe", size=(0.28, 0.28, 0.046),
        location=(0.0, 0.0, -0.407), bevel=0.006,
        mat_name="ForgedSteel", col=col, parent=piv
    )
    C.make_cylinder(
        "LandingLegs_ShoePin", radius=0.018, depth=0.18, segments=12, axis="X",
        location=(0.0, 0.0, -0.365), mat_name="ForgedSteel", col=col, parent=piv
    )
    return piv


def build_wheels(col):
    """Build all 4 dual-tire wheel pivots (`Wheel_L1`, `Wheel_R1`, `Wheel_L2`, `Wheel_R2`)."""
    pivots = {}
    for ax_idx, ay in enumerate(AXLE_Y, start=1):
        for sx, stag in ((-1, "L"), (1, "R")):
            pname = f"Wheel_{stag}{ax_idx}"
            piv = C.make_empty(pname, location=(sx * TRACK_HALF, ay, WHEEL_R), col=col, size=0.18)
            C.make_trailer_wheel(
                pname, tire_r=WHEEL_R, tire_w=TIRE_W, rim_r=RIM_R,
                dual=True, dual_gap=DUAL_GAP, lug_count=8, side_sign=sx,
                col=col, parent=piv
            )
            pivots[pname] = piv
    return pivots


def build_drawbar_trailer(save=True, export_glb=True):
    """Build complete drawbar_trailer, run BVH audit, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_chassis = C.get_or_create_collection("01_Chassis_Drawbar_Axles")
    col_body = C.get_or_create_collection("02_Cargo_Box_Interior")
    col_open = C.get_or_create_collection("03_Doors_LandingLegs")
    col_wheels = C.get_or_create_collection("04_Dual_Wheels")

    build_chassis_and_running_gear(col_chassis)
    build_drawbar_and_hoses(col_chassis)
    build_box_body_and_interior(col_body)
    build_rear_lamps_and_plate(col_body)
    build_rear_doors(col_open)
    build_landing_leg(col_open)
    build_wheels(col_wheels)

    floating, components, stats = C.run_world_space_bvh_audit("drawbar_trailer")

    if export_glb:
        C.export_clean_glb("drawbar_trailer.glb")

    C.setup_studio(
        cam_loc=(-7.40, -6.20, 3.00),
        cam_tgt=(0.00, 0.90, 1.75),
        lens=34.0, floor_size=44.0, light_scale=1.35
    )
    if save:
        C.save_blend("drawbar_trailer.blend")

    return floating, components, stats


if __name__ == "__main__":
    build_drawbar_trailer(save=True, export_glb=True)
