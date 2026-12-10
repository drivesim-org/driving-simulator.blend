# SPDX-License-Identifier: AGPL-3.0-only
"""
Build the German BE tandem-axle closed box trailer (`car_trailer`, Humbaur / Boeckmann style).

Exact game physics dimensions (`src/sim/trailer.h` -> CAR_TRAILER):
  - Origin (0, 0, 0): ground directly under center of tandem axles
  - Tandem axles: Y = +0.40 and Y = -0.40 (axleSpread = 0.80 m)
  - Track width:  1.75 m (X = +/-0.875 m)
  - Wheel radius: 0.30 m (tires touching Z = 0.000 m)
  - Drawbar hitch ball coupler: Y = +3.10 m, Z = 0.44 m
  - Box body:     Y = -1.75 m (rear) to Y = +1.95 m (front), length = 3.70 m (total 4.85 m)
  - Width:        2.05 m (X = +/-1.025 m)
  - Roof height:  2.10 m, cargo floor height: Z = 0.52 m
  - Pivots:       Tailgate (0.0, -1.75, 0.52), Wheel_L1, Wheel_R1, Wheel_L2, Wheel_R2
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import common as C

# Exact physics constants
AXLE_Y = (+0.40, -0.40)
TRACK_HALF = 0.875
WHEEL_R = 0.30
TIRE_W = 0.185
RIM_R = 0.175

Y_REAR = -1.75
Y_FRONT = +1.95
Y_HITCH = +3.10
Z_HITCH = 0.44
HALF_W = 1.025
Z_FLOOR = 0.52
Z_ROOF = 2.10

# Wheelhouse cutout envelope (gives ~65 mm suspension clearance above Z = 0.60 tire top)
WH_Y0 = -0.77
WH_Y1 = +0.77
WH_X_IN = 0.72
WH_Z_TOP = 0.67


def build_chassis_and_drawbar(col):
    """Build galvanized V-drawbar, ball coupler, jockey wheel, chassis frame, and torsion axles."""
    # Main longitudinal galvanized chassis rails running under floor inside wheel wells
    rail_z = 0.435
    rail_h = 0.090
    rail_w = 0.055
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Chassis_MainRail_{tag}",
            size=(rail_w, Y_FRONT - Y_REAR - 0.08, rail_h),
            location=(sx * 0.62, 0.5 * (Y_FRONT + Y_REAR), rail_z),
            bevel=0.004, mat_name="GalvanizedSteel", col=col
        )

    # Transverse galvanized cross-members supporting cargo floor
    for idx, yc in enumerate((-1.68, -1.22, -0.78, -0.40, 0.00, 0.40, 0.78, 1.36, 1.91)):
        w_cross = 1.96 if (yc <= WH_Y0 or yc >= WH_Y1) else 1.38
        C.make_box(
            f"Chassis_CrossMember_{idx}",
            size=(w_cross, 0.055, 0.068),
            location=(0.0, yc, 0.455),
            bevel=0.003, mat_name="GalvanizedSteel", col=col
        )

    # Twin AL-KO style hexagonal rubber-torsion tandem axle beams + trailing swing arms
    for ax_idx, ay in enumerate(AXLE_Y, start=1):
        # Central hexagonal torsion axle tube
        C.make_cylinder(
            f"Axle_{ax_idx}_Beam", radius=0.042, depth=1.42, segments=6, axis="X",
            location=(0.0, ay + 0.08, 0.34), mat_name="GalvanizedSteel", col=col
        )
        for sx, stag in ((-1, "L"), (1, "R")):
            # Chassis axle mounting bracket plate
            C.make_box(
                f"Axle_{ax_idx}_Mount_{stag}", size=(0.08, 0.14, 0.13),
                location=(sx * 0.62, ay + 0.08, 0.385), bevel=0.004,
                mat_name="GalvanizedSteel", col=col
            )
            # Trailing swing arm from torsion tube back to wheel hub spindle
            C.make_beam(
                f"Axle_{ax_idx}_SwingArm_{stag}",
                (sx * 0.68, ay + 0.08, 0.34),
                (sx * (TRACK_HALF - 0.11), ay, WHEEL_R),
                width=0.048, height=0.056, bevel=0.004,
                mat_name="ForgedSteel", col=col
            )
            # Stub axle spindle connecting directly into wheel hub/brake drum
            C.make_cylinder(
                f"Axle_{ax_idx}_Spindle_{stag}", radius=0.032, depth=0.18, segments=16,
                axis="X", location=(sx * (TRACK_HALF - 0.07), ay, WHEEL_R),
                mat_name="ForgedSteel", col=col
            )

    # V-shaped galvanized steel drawbar (V-Deichsel) extending forward to Y = +3.10, Z = 0.44
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_beam(
            f"Drawbar_VBeam_{tag}",
            (sx * 0.60, Y_FRONT + 0.02, 0.44),
            (sx * 0.055, Y_HITCH - 0.24, Z_HITCH),
            width=0.048, height=0.082, bevel=0.004,
            mat_name="GalvanizedSteel", col=col
        )
    # Drawbar V-brace cross tie & reinforcement gusset
    C.make_box(
        "Drawbar_CrossTie", size=(0.56, 0.055, 0.068),
        location=(0.0, 2.38, Z_HITCH), bevel=0.003,
        mat_name="GalvanizedSteel", col=col
    )
    C.make_box(
        "Drawbar_CouplerPlate", size=(0.16, 0.28, 0.078),
        location=(0.0, Y_HITCH - 0.28, Z_HITCH), bevel=0.005,
        mat_name="GalvanizedSteel", col=col
    )

    # Overrun brake assembly (Auflaufeinrichtung) + rubber bellows + ball coupler head at Y = +3.10
    C.make_cylinder(
        "Drawbar_OverrunTube", radius=0.032, depth=0.34, segments=20, axis="Y",
        location=(0.0, Y_HITCH - 0.19, Z_HITCH + 0.015),
        mat_name="GalvanizedSteel", col=col
    )
    # Ribbed rubber overrun gaiter bellows (Faltenbalg)
    for k in range(4):
        C.make_cylinder(
            f"Drawbar_Bellows_{k}", radius=0.038 + (k % 2) * 0.004, depth=0.024,
            segments=18, axis="Y", location=(0.0, Y_HITCH - 0.16 + k * 0.024, Z_HITCH + 0.015),
            mat_name="RubberBumper", col=col
        )
    # Cast steel ball coupling head (Kugelkupplung) centered cleanly so front tip sits at Y = +3.10
    C.make_box(
        "Drawbar_CouplerNeck", size=(0.064, 0.13, 0.068),
        location=(0.0, Y_HITCH - 0.068, Z_HITCH + 0.014), bevel=0.008,
        mat_name="GalvanizedSteel", col=col
    )
    C.make_cylinder(
        "Drawbar_BallSocketDome", radius=0.040, r_top=0.030, depth=0.062, segments=20,
        axis="Z", location=(0.0, Y_HITCH - 0.040, Z_HITCH + 0.016), bevel=0.004,
        mat_name="GalvanizedSteel", col=col
    )
    # Red soft-grip coupling latch handle on top of ball head
    C.make_beam(
        "Drawbar_CouplerHandle",
        (0.0, Y_HITCH - 0.055, Z_HITCH + 0.044),
        (0.0, Y_HITCH - 0.145, Z_HITCH + 0.115),
        width=0.028, height=0.018, bevel=0.004,
        mat_name="AirHoseRed", col=col
    )

    # Ratchet handbrake lever (Feststellbremse) on overrun housing
    C.make_box(
        "Drawbar_HandbrakeQuadrant", size=(0.022, 0.11, 0.075),
        location=(0.045, Y_HITCH - 0.30, Z_HITCH + 0.062), bevel=0.004,
        mat_name="GalvanizedSteel", col=col
    )
    C.make_rod(
        "Drawbar_HandbrakeRod",
        (0.045, Y_HITCH - 0.30, Z_HITCH + 0.06),
        (0.052, Y_HITCH - 0.44, Z_HITCH + 0.32),
        radius=0.011, segments=12, mat_name="GalvanizedSteel", col=col
    )
    C.make_rod(
        "Drawbar_HandbrakeGrip",
        (0.051, Y_HITCH - 0.40, Z_HITCH + 0.25),
        (0.053, Y_HITCH - 0.46, Z_HITCH + 0.36),
        radius=0.016, segments=14, mat_name="AirHoseRed", col=col
    )

    # Red breakaway safety cable (Abreissseil) looping visibly below overrun assembly to coupler collar
    C.make_tube_along_points(
        "Drawbar_BreakawayCable",
        [
            (0.035, Y_HITCH - 0.30, Z_HITCH + 0.035),
            (-0.045, Y_HITCH - 0.22, Z_HITCH - 0.068),
            (-0.055, Y_HITCH - 0.10, Z_HITCH - 0.062),
            (0.000, Y_HITCH - 0.055, Z_HITCH + 0.015),
        ],
        radius=0.006, segments=10, samples=24, mat_name="AirHoseRed", col=col
    )

    # 13-pin ISO 11446 coiled electrical cable + plug docked into drawbar parking holster
    C.make_cylinder(
        "Drawbar_PlugHolster", radius=0.024, depth=0.065, segments=16, axis="Y",
        location=(-0.085, Y_HITCH - 0.36, Z_HITCH + 0.048),
        mat_name="BlackPlastic", col=col
    )
    C.make_coil_hose(
        "Drawbar_13PinCable",
        [
            (-0.14, Y_FRONT + 0.01, 0.48),
            (-0.18, 2.35, 0.45),
            (-0.12, 2.62, 0.47),
            (-0.085, Y_HITCH - 0.36, Z_HITCH + 0.048),
        ],
        coil_radius=0.022, tube_radius=0.006, turns=10,
        mat_name="CableBlack", col=col
    )

    # Height-adjustable cranked front jockey wheel (Stuetzrad) clamped to drawbar cross-tie
    jw_x, jw_y = -0.10, 2.40
    C.make_box(
        "Jockey_ClampBracket", size=(0.072, 0.095, 0.095),
        location=(jw_x, jw_y, Z_HITCH + 0.01), bevel=0.005,
        mat_name="GalvanizedSteel", col=col
    )
    # Clamp tommy-bar handle
    C.make_rod(
        "Jockey_ClampHandle",
        (jw_x - 0.035, jw_y, Z_HITCH + 0.01),
        (jw_x - 0.135, jw_y, Z_HITCH + 0.04),
        radius=0.007, segments=10, mat_name="GalvanizedSteel", col=col
    )
    # Vertical outer galvanized tube
    C.make_cylinder(
        "Jockey_OuterTube", radius=0.024, depth=0.44, segments=18, axis="Z",
        location=(jw_x, jw_y, Z_HITCH + 0.08), mat_name="GalvanizedSteel", col=col
    )
    # Inner telescopic spindle extending down to caster fork (retracted safely to Z = 0.18)
    C.make_cylinder(
        "Jockey_InnerTube", radius=0.018, depth=0.22, segments=16, axis="Z",
        location=(jw_x, jw_y, 0.30), mat_name="StainlessSteel", col=col
    )
    # Top crank arm & black spinning grip
    C.make_beam(
        "Jockey_CrankArm",
        (jw_x, jw_y, Z_HITCH + 0.305),
        (jw_x + 0.12, jw_y - 0.03, Z_HITCH + 0.305),
        width=0.016, height=0.014, bevel=0.002,
        mat_name="GalvanizedSteel", col=col
    )
    C.make_cylinder(
        "Jockey_CrankKnob", radius=0.012, depth=0.068, segments=12, axis="Z",
        location=(jw_x + 0.12, jw_y - 0.03, Z_HITCH + 0.34), bevel=0.003,
        mat_name="BlackPlastic", col=col
    )
    # Caster fork + solid rubber jockey wheel (bottom at Z = 0.16 m so coupled travel clears ground!)
    C.make_box(
        "Jockey_ForkTop", size=(0.072, 0.052, 0.018),
        location=(jw_x, jw_y, 0.295), bevel=0.003,
        mat_name="GalvanizedSteel", col=col
    )
    for sx in (-1, 1):
        C.make_beam(
            f"Jockey_ForkLeg_{'L' if sx < 0 else 'R'}",
            (jw_x + sx * 0.032, jw_y, 0.295),
            (jw_x + sx * 0.032, jw_y - 0.035, 0.245),
            width=0.010, height=0.028, bevel=0.002,
            mat_name="GalvanizedSteel", col=col
        )
    C.make_cylinder(
        "Jockey_WheelTire", radius=0.092, depth=0.048, segments=22, axis="X",
        location=(jw_x, jw_y - 0.035, 0.245), bevel=0.006,
        mat_name="TireRubber", col=col
    )
    C.make_cylinder(
        "Jockey_WheelHub", radius=0.048, depth=0.056, segments=16, axis="X",
        location=(jw_x, jw_y - 0.035, 0.245),
        mat_name="RimSilver", col=col
    )


def build_box_body_and_interior(col):
    """Build aluminum-framed plywood closed box body, wheelhouses, wooden floor, and interior tie-downs."""
    wall_t = 0.032
    roof_t = 0.038
    floor_t = 0.036

    # --- Textured anti-slip phenolic plywood cargo floor (top at exact Z = 0.52) ---
    # Split cleanly around tandem wheel wells so tires never clip the floor!
    floor_sections = [
        ("Floor_Front",  (HALF_W * 2.0 - 0.04, Y_FRONT - WH_Y1 + 0.02, floor_t),
         (0.0, 0.5 * (Y_FRONT + WH_Y1) - 0.01, Z_FLOOR - floor_t * 0.5)),
        ("Floor_Rear",   (HALF_W * 2.0 - 0.04, WH_Y0 - Y_REAR + 0.02, floor_t),
         (0.0, 0.5 * (WH_Y0 + Y_REAR) + 0.01, Z_FLOOR - floor_t * 0.5)),
        ("Floor_Center", (WH_X_IN * 2.0 + 0.03, WH_Y1 - WH_Y0 + 0.04, floor_t),
         (0.0, 0.5 * (WH_Y0 + WH_Y1), Z_FLOOR - floor_t * 0.5)),
    ]
    for name, sz, loc in floor_sections:
        C.make_box(name, size=sz, location=loc, bevel=0.002,
                   mat_name="PhenolicWoodFloor", col=col, box_uv_scale=0.85)

    # Interior wheelhouse boxes enclosing tandem tires cleanly inside cargo bay
    for sx, tag in ((-1, "L"), (1, "R")):
        wh_w = HALF_W - WH_X_IN
        wh_cx = sx * (WH_X_IN + wh_w * 0.5)
        # Top wheelbox lid (Z = 0.655..0.680)
        C.make_box(
            f"Wheelhouse_{tag}_Top", size=(wh_w, WH_Y1 - WH_Y0 + 0.04, 0.026),
            location=(wh_cx, 0.0, WH_Z_TOP), bevel=0.003,
            mat_name="PhenolicWoodFloor", col=col, box_uv_scale=1.0
        )
        # Inner vertical wall of wheelbox
        C.make_box(
            f"Wheelhouse_{tag}_Inner", size=(0.024, WH_Y1 - WH_Y0 + 0.04, WH_Z_TOP - Z_FLOOR + 0.04),
            location=(sx * WH_X_IN, 0.0, 0.5 * (WH_Z_TOP + Z_FLOOR) - 0.01), bevel=0.002,
            mat_name="GalvanizedSteel", col=col
        )
        # Front and rear wheelhouse bulkheads
        for e_tag, ey in (("F", WH_Y1), ("R", WH_Y0)):
            C.make_box(
                f"Wheelhouse_{tag}_{e_tag}", size=(wh_w + 0.02, 0.026, WH_Z_TOP - Z_FLOOR + 0.06),
                location=(wh_cx, ey, 0.5 * (WH_Z_TOP + Z_FLOOR) - 0.02), bevel=0.002,
                mat_name="GalvanizedSteel", col=col
            )
        # Black molded ABS tandem fender flare arch outside wheelhouse opening
        C.make_box(
            f"Fender_{tag}_TopFlare", size=(0.055, WH_Y1 - WH_Y0 + 0.08, 0.042),
            location=(sx * (HALF_W + 0.005), 0.0, WH_Z_TOP + 0.005), bevel=0.010,
            mat_name="BlackPlastic", col=col
        )
        for e_tag, ey in (("F", WH_Y1 + 0.02), ("R", WH_Y0 - 0.02)):
            C.make_box(
                f"Fender_{tag}_Leg_{e_tag}", size=(0.055, 0.036, 0.24),
                location=(sx * (HALF_W + 0.005), ey, WH_Z_TOP - 0.11), bevel=0.008,
                mat_name="BlackPlastic", col=col
            )
        # Rubber rear mudflap behind rear tandem wheel
        C.make_box(
            f"Mudflap_{tag}", size=(0.24, 0.012, 0.34),
            location=(sx * TRACK_HALF, WH_Y0 - 0.02, 0.31), bevel=0.002,
            mat_name="RubberBumper", col=col
        )

    # Interior recessed galvanized tie-down rings (6 Zurroesen) + side lashing rails
    for sx, tag in ((-1, "L"), (1, "R")):
        for idx, ty in enumerate((-1.42, 0.00, +1.42)):
            tx = sx * (0.86 if abs(ty) > 0.8 else 0.62)
            C.make_tie_down_ring(f"TieDown_{tag}_{idx}", (tx, ty, Z_FLOOR), col=col)
        # Interior galvanized cargo lashing rail along inner sidewall
        C.make_box(
            f"Interior_LashingRail_{tag}", size=(0.018, Y_FRONT - Y_REAR - 0.14, 0.075),
            location=(sx * (HALF_W - wall_t - 0.006), 0.5 * (Y_FRONT + Y_REAR), 1.18),
            bevel=0.002, mat_name="GalvanizedSteel", col=col
        )

    # --- Exterior & Interior Composite Box Walls (White/Light-Grey Plywood + Anodized Aluminum Frame) ---
    # Front wall (Y = +1.95)
    C.make_box(
        "Body_FrontWall", size=(HALF_W * 2.0 - 0.04, wall_t, Z_ROOF - Z_FLOOR - 0.04),
        location=(0.0, Y_FRONT - wall_t * 0.5, 0.5 * (Z_ROOF + Z_FLOOR)),
        bevel=0.003, mat_name="Paint", col=col
    )
    C.make_box(
        "Body_FrontInnerLining", size=(HALF_W * 2.0 - 0.09, 0.010, Z_ROOF - Z_FLOOR - 0.09),
        location=(0.0, Y_FRONT - wall_t - 0.003, 0.5 * (Z_ROOF + Z_FLOOR)),
        mat_name="InteriorWall", col=col
    )

    # Left & Right Side Walls (split cleanly above & around tandem wheel arches)
    for sx, tag in ((-1, "L"), (1, "R")):
        wx = sx * (HALF_W - wall_t * 0.5)
        # Main upper full-length side panel (Z = WH_Z_TOP .. Z_ROOF - 0.04)
        h_up = (Z_ROOF - 0.04) - (WH_Z_TOP - 0.01)
        C.make_box(
            f"Body_SideUpper_{tag}", size=(wall_t, Y_FRONT - Y_REAR - 0.04, h_up),
            location=(wx, 0.5 * (Y_FRONT + Y_REAR), (WH_Z_TOP - 0.01) + h_up * 0.5),
            bevel=0.002, mat_name="Paint", col=col
        )
        # Inner bright white/grey plywood lining
        C.make_box(
            f"Body_SideInner_{tag}", size=(0.008, Y_FRONT - Y_REAR - 0.10, h_up - 0.04),
            location=(sx * (HALF_W - wall_t - 0.002), 0.5 * (Y_FRONT + Y_REAR), (WH_Z_TOP + 0.01) + (h_up - 0.04) * 0.5),
            mat_name="InteriorWall", col=col
        )
        # Lower front side skirt (ahead of wheel arch)
        C.make_box(
            f"Body_SideLowFront_{tag}", size=(wall_t, Y_FRONT - WH_Y1, WH_Z_TOP - Z_FLOOR + 0.04),
            location=(wx, 0.5 * (Y_FRONT + WH_Y1), 0.5 * (WH_Z_TOP + Z_FLOOR) - 0.01),
            bevel=0.002, mat_name="Paint", col=col
        )
        # Lower rear side skirt (behind wheel arch)
        C.make_box(
            f"Body_SideLowRear_{tag}", size=(wall_t, WH_Y0 - Y_REAR, WH_Z_TOP - Z_FLOOR + 0.04),
            location=(wx, 0.5 * (WH_Y0 + Y_REAR), 0.5 * (WH_Z_TOP + Z_FLOOR) - 0.01),
            bevel=0.002, mat_name="Paint", col=col
        )
        # Clean horizontal blue fleet trim accent stripe on side wall
        C.make_box(
            f"Body_SideAccentStripe_{tag}", size=(0.006, Y_FRONT - Y_REAR - 0.18, 0.085),
            location=(sx * (HALF_W + 0.001), 0.5 * (Y_FRONT + Y_REAR), 0.88),
            mat_name="FleetBlue", col=col
        )
        # Clean DriveSim.org side decal plate
        C.make_decal_plate(
            f"Body_SideBrand_{tag}", width=1.65, height=0.42, thickness=0.005,
            facing="-X" if sx < 0 else "+X",
            location=(sx * (HALF_W + 0.0015), 0.10, 1.48),
            mat_name="Livery_Banner", col=col
        )

    # Roof assembly (outer top strictly at Z = 2.10) with translucent center skylight strip & aluminum bows
    C.make_box(
        "Body_RoofLeft", size=(0.56, Y_FRONT - Y_REAR - 0.04, roof_t),
        location=(-0.72, 0.5 * (Y_FRONT + Y_REAR), Z_ROOF - roof_t * 0.5),
        bevel=0.004, mat_name="Paint", col=col
    )
    C.make_box(
        "Body_RoofRight", size=(0.56, Y_FRONT - Y_REAR - 0.04, roof_t),
        location=(+0.72, 0.5 * (Y_FRONT + Y_REAR), Z_ROOF - roof_t * 0.5),
        bevel=0.004, mat_name="Paint", col=col
    )
    C.make_box(
        "Body_RoofSkylight", size=(0.94, Y_FRONT - Y_REAR - 0.10, 0.022),
        location=(0.0, 0.5 * (Y_FRONT + Y_REAR), Z_ROOF - 0.015),
        mat_name="RoofTranslucent", col=col
    )
    for idx, yb in enumerate((-1.20, -0.40, +0.40, +1.20)):
        C.make_box(
            f"Body_RoofBow_{idx}", size=(HALF_W * 2.0 - 0.08, 0.036, 0.028),
            location=(0.0, yb, Z_ROOF - 0.038), mat_name="AluminumExtrusion", col=col
        )

    # Anodized satin aluminum corner extrusions, top cant rails, bottom rave rails, & rear portal frame
    for sx, tag in ((-1, "L"), (1, "R")):
        # Front & rear vertical corner extrusions (strictly capped at Z_ROOF = 2.100)
        h_cp = Z_ROOF - (Z_FLOOR - 0.03)
        for fy_tag, fy in (("Front", Y_FRONT - 0.022), ("Rear", Y_REAR + 0.022)):
            C.make_box(
                f"Alu_CornerPost_{fy_tag}_{tag}", size=(0.056, 0.056, h_cp),
                location=(sx * (HALF_W - 0.020), fy, Z_ROOF - h_cp * 0.5),
                bevel=0.010, mat_name="AluminumExtrusion", col=col
            )
        # Upper longitudinal roof cant rail
        C.make_box(
            f"Alu_RoofRail_{tag}", size=(0.058, Y_FRONT - Y_REAR, 0.062),
            location=(sx * (HALF_W - 0.022), 0.5 * (Y_FRONT + Y_REAR), Z_ROOF - 0.031),
            bevel=0.010, mat_name="AluminumExtrusion", col=col
        )
        # Lower side aluminum rub rails (ahead of & behind wheel cutout)
        C.make_box(
            f"Alu_SideRailFront_{tag}", size=(0.044, Y_FRONT - WH_Y1, 0.058),
            location=(sx * (HALF_W - 0.016), 0.5 * (Y_FRONT + WH_Y1), Z_FLOOR - 0.010),
            bevel=0.005, mat_name="AluminumExtrusion", col=col
        )
        C.make_box(
            f"Alu_SideRailRear_{tag}", size=(0.044, WH_Y0 - Y_REAR, 0.058),
            location=(sx * (HALF_W - 0.016), 0.5 * (WH_Y0 + Y_REAR), Z_FLOOR - 0.010),
            bevel=0.005, mat_name="AluminumExtrusion", col=col
        )

    # Front & rear top aluminum header extrusions + front bottom extrusion + rear floor sill
    C.make_box(
        "Alu_FrontHeader", size=(HALF_W * 2.0, 0.062, 0.064),
        location=(0.0, Y_FRONT - 0.024, Z_ROOF - 0.032), bevel=0.010,
        mat_name="AluminumExtrusion", col=col
    )
    C.make_box(
        "Alu_FrontBottomRail", size=(HALF_W * 2.0, 0.056, 0.060),
        location=(0.0, Y_FRONT - 0.022, Z_FLOOR - 0.010), bevel=0.005,
        mat_name="AluminumExtrusion", col=col
    )
    C.make_box(
        "Alu_RearHeader", size=(HALF_W * 2.0, 0.068, 0.072),
        location=(0.0, Y_REAR + 0.028, Z_ROOF - 0.036), bevel=0.008,
        mat_name="AluminumExtrusion", col=col
    )
    C.make_box(
        "Alu_RearSill", size=(HALF_W * 2.0, 0.065, 0.055),
        location=(0.0, Y_REAR + 0.028, Z_FLOOR - 0.020), bevel=0.005,
        mat_name="GalvanizedSteel", col=col
    )


def build_exterior_fittings_and_lamps(col):
    """Build front markers, grab handles, wheel chocks, side reflectors, rear bumper bar & lamp clusters."""
    # Front wall white marker lamps (Begrenzungsleuchten), maneuvering handles & wheel chocks
    for sx, tag in ((-1, "L"), (1, "R")):
        # Front white outline marker on lower front corner rubber bracket
        C.make_box(
            f"FrontMarker_Bracket_{tag}", size=(0.068, 0.032, 0.052),
            location=(sx * (HALF_W - 0.005), Y_FRONT + 0.008, 0.56), bevel=0.004,
            mat_name="BlackPlastic", col=col
        )
        C.make_box(
            f"FrontMarker_Lens_{tag}", size=(0.044, 0.018, 0.038),
            location=(sx * (HALF_W + 0.005), Y_FRONT + 0.022, 0.56), bevel=0.003,
            mat_name="MarkerWhite", col=col
        )
        # Front corner maneuvering grab handle (Rangiergriff)
        hx = sx * 0.86
        for bz in (0.78, 0.94):
            C.make_box(
                f"GrabHandle_Base_{tag}_{int(bz*100)}", size=(0.024, 0.042, 0.026),
                location=(hx, Y_FRONT + 0.015, bz), bevel=0.003,
                mat_name="BlackPlastic", col=col
            )
        C.make_rod(
            f"GrabHandle_Bar_{tag}",
            (hx, Y_FRONT + 0.034, 0.78), (hx, Y_FRONT + 0.034, 0.94),
            radius=0.011, segments=12, mat_name="GalvanizedSteel", col=col
        )
        # Plastic yellow wheel chock (Unterlegkeil) in front holder
        cx = sx * 0.56
        C.make_box(
            f"WheelChock_Holder_{tag}", size=(0.11, 0.04, 0.16),
            location=(cx, Y_FRONT + 0.014, 0.64), bevel=0.003,
            mat_name="GalvanizedSteel", col=col
        )
        C.make_extruded_polygon_2d(
            f"WheelChock_{tag}",
            [(-0.045, -0.075), (0.045, -0.075), (0.045, 0.075), (-0.015, 0.075)],
            depth=0.085, axis="X", bevel=0.004,
            location=(cx, Y_FRONT + 0.042, 0.64),
            mat_name="AirHoseYellow", col=col
        )
        # Side amber reflectors (2 per side along bottom rail)
        for r_idx, ry in enumerate((-1.32, +1.36)):
            C.make_box(
                f"SideReflector_Base_{tag}_{r_idx}", size=(0.014, 0.095, 0.044),
                location=(sx * (HALF_W + 0.003), ry, 0.515), bevel=0.002,
                mat_name="BlackPlastic", col=col
            )
            C.make_box(
                f"SideReflector_Lens_{tag}_{r_idx}", size=(0.010, 0.080, 0.032),
                location=(sx * (HALF_W + 0.008), ry, 0.515), bevel=0.002,
                mat_name="MarkerAmber", col=col
            )

    # --- Rear galvanized light carrier bumper bar (Z = 0.34..0.50, cleanly below tailgate hinge) ---
    bar_y = Y_REAR + 0.048
    C.make_box(
        "Rear_BumperBar", size=(HALF_W * 2.0 - 0.06, 0.085, 0.165),
        location=(0.0, bar_y, 0.422), bevel=0.006,
        mat_name="GalvanizedSteel", col=col
    )
    # Gusset brackets tying rear light carrier directly to main chassis rails
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Rear_BumperStay_{tag}", size=(0.052, 0.14, 0.13),
            location=(sx * 0.62, bar_y + 0.06, 0.43), bevel=0.003,
            mat_name="GalvanizedSteel", col=col
        )
        # Multi-chamber German trailer tail/brake/blinker/reverse lamp cluster
        C.make_lamp_cluster(
            f"RearLamp_{tag}",
            location=(sx * 0.74, Y_REAR + 0.004, 0.422),
            side_sign=sx, scale=0.84, col=col
        )
        # Mandatory German triangular rear retroreflector (crisp white prism triangle in dark bezel)
        C.make_triangle_reflector(
            f"RearTriReflector_{tag}",
            location=(sx * 0.42, Y_REAR + 0.003, 0.415),
            size=0.140, mat_name="ReflectorWhite", col=col
        )

    # Rear German license plate ('K DS 140') with black frame & twin plate illuminators
    C.make_box(
        "Rear_LicenseFrame", size=(0.54, 0.018, 0.128),
        location=(0.0, Y_REAR + 0.006, 0.420), bevel=0.003,
        mat_name="BlackPlastic", col=col
    )
    C.make_decal_plate(
        "Rear_LicensePlate", width=0.52, height=0.112, thickness=0.006, facing="-Y",
        location=(0.0, Y_REAR - 0.003, 0.420),
        mat_name="LicensePlate_Car", col=col
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Rear_PlateLamp_{tag}", size=(0.056, 0.026, 0.026),
            location=(sx * 0.16, Y_REAR - 0.006, 0.492), bevel=0.003,
            mat_name="BlackPlastic", col=col
        )

    # Rear corner vertical spring-latch receivers on rear portal posts
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Rear_CornerLatchReceiver_{tag}", size=(0.036, 0.042, 0.088),
            location=(sx * (HALF_W + 0.002), Y_REAR + 0.028, 1.80), bevel=0.004,
            mat_name="GalvanizedSteel", col=col
        )


def build_tailgate_pivot(col):
    """
    Build the opening `Tailgate` pivot at bottom rear edge (0.0, -1.75, 0.52).
    In closed rest pose (rotation = 0), it seals the rear opening; rotating +X drops it
    cleanly backward & down as a loading ramp!
    """
    piv = C.make_empty("Tailgate", location=(0.0, Y_REAR, Z_FLOOR), col=col, size=0.22)

    tg_w = HALF_W * 2.0 - 0.115   # 1.935 m clear width inside rear corner posts
    tg_h = (Z_ROOF - 0.078) - Z_FLOOR  # 1.502 m height (ramp lip stays under 2.100 m)
    tg_t = 0.042

    # Main composite ramp body (recessed slightly forward of hinge axis Y_local = +0.008..+0.050)
    C.make_box(
        "Tailgate_OuterPanel", size=(tg_w, tg_t, tg_h),
        location=(0.0, 0.028, tg_h * 0.5 + 0.005), bevel=0.004,
        mat_name="Paint", col=col, parent=piv
    )
    # Aluminum perimeter frame around tailgate edges
    C.make_box(
        "Tailgate_FrameTop", size=(tg_w + 0.012, tg_t + 0.008, 0.048),
        location=(0.0, 0.028, tg_h - 0.015), bevel=0.005,
        mat_name="AluminumExtrusion", col=col, parent=piv
    )
    C.make_box(
        "Tailgate_FrameBot", size=(tg_w + 0.012, tg_t + 0.008, 0.048),
        location=(0.0, 0.028, 0.026), bevel=0.005,
        mat_name="AluminumExtrusion", col=col, parent=piv
    )
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_box(
            f"Tailgate_FrameSide_{tag}", size=(0.046, tg_t + 0.008, tg_h),
            location=(sx * (tg_w * 0.5 - 0.016), 0.028, tg_h * 0.5 + 0.005), bevel=0.005,
            mat_name="AluminumExtrusion", col=col, parent=piv
        )

    # Interior non-slip phenolic plywood ramp surface + 4 horizontal aluminum anti-slip traction cleats
    C.make_box(
        "Tailgate_RampDeck", size=(tg_w - 0.07, 0.014, tg_h - 0.07),
        location=(0.0, 0.049, tg_h * 0.5 + 0.005),
        mat_name="PhenolicWoodFloor", col=col, parent=piv, box_uv_scale=0.90
    )
    for idx, zf in enumerate((0.22, 0.44, 0.66, 0.88)):
        C.make_box(
            f"Tailgate_TractionCleat_{idx}", size=(tg_w - 0.14, 0.012, 0.026),
            location=(0.0, 0.056, zf * tg_h), bevel=0.002,
            mat_name="AluminumExtrusion", col=col, parent=piv
        )
    # Beveled galvanized transition loading lip at top edge (touches ground smoothly when opened!)
    C.make_extruded_polygon_2d(
        "Tailgate_RampLip",
        [(0.010, 0.000), (0.056, 0.000), (0.052, 0.068), (0.036, 0.068)],
        depth=tg_w - 0.06, axis="X", bevel=0.002,
        location=(0.0, 0.0, tg_h + 0.004),
        mat_name="GalvanizedSteel", col=col, parent=piv
    )

    # 4 heavy galvanized strap hinges along bottom pivot axis (0, 0, 0) overlapping rear sill cleanly
    for idx, hx in enumerate((-0.78, -0.26, +0.26, +0.78)):
        C.make_cylinder(
            f"Tailgate_HingePin_{idx}", radius=0.016, depth=0.088, segments=14, axis="X",
            location=(hx, 0.002, 0.002), mat_name="GalvanizedSteel", col=col, parent=piv
        )
        C.make_box(
            f"Tailgate_HingeStrap_{idx}", size=(0.042, 0.018, 0.22),
            location=(hx, 0.002, 0.11), bevel=0.003,
            mat_name="GalvanizedSteel", col=col, parent=piv
        )

    # Twin stainless-steel vertical locking rods + cam handles on outer tailgate face
    for sx, tag in ((-1, "L"), (1, "R")):
        C.make_door_lock_rod(
            f"Tailgate_Lock_{tag}",
            x_pos=sx * 0.68, y_face=0.007,
            z_bot=0.06, z_top=tg_h - 0.04,
            handle_z=0.58, handle_dir=-sx,
            col=col, parent=piv
        )
        # Side spring-loaded over-center ramp latches near top outer edges
        C.make_box(
            f"Tailgate_SpringLatch_{tag}", size=(0.034, 0.036, 0.14),
            location=(sx * (tg_w * 0.5 - 0.01), 0.002, 1.28), bevel=0.004,
            mat_name="GalvanizedSteel", col=col, parent=piv
        )

    # Subtle fleet badge centered on rear tailgate outer panel
    C.make_decal_plate(
        "Tailgate_BrandBadge", width=1.05, height=0.28, thickness=0.004, facing="-Y",
        location=(0.0, 0.005, 1.05), mat_name="Livery_Banner", col=col, parent=piv
    )
    return piv


def build_wheels(col):
    """Build all 4 named wheel pivots (`Wheel_L1`, `Wheel_R1`, `Wheel_L2`, `Wheel_R2`)."""
    pivots = {}
    for ax_idx, ay in enumerate(AXLE_Y, start=1):
        for sx, stag in ((-1, "L"), (1, "R")):
            pname = f"Wheel_{stag}{ax_idx}"
            piv = C.make_empty(pname, location=(sx * TRACK_HALF, ay, WHEEL_R), col=col, size=0.16)
            C.make_trailer_wheel(
                pname, tire_r=WHEEL_R, tire_w=TIRE_W, rim_r=RIM_R,
                dual=False, lug_count=5, side_sign=sx, col=col, parent=piv
            )
            pivots[pname] = piv
    return pivots


def build_car_trailer(save=True, export_glb=True):
    """Build the complete car_trailer, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_chassis = C.get_or_create_collection("01_Chassis_Drawbar")
    col_body = C.get_or_create_collection("02_Box_Body_Interior")
    col_tailgate = C.get_or_create_collection("03_Tailgate_Pivot")
    col_wheels = C.get_or_create_collection("04_Wheels")

    build_chassis_and_drawbar(col_chassis)
    build_box_body_and_interior(col_body)
    build_exterior_fittings_and_lamps(col_body)
    build_tailgate_pivot(col_tailgate)
    build_wheels(col_wheels)

    floating, components, stats = C.run_world_space_bvh_audit("car_trailer")

    if export_glb:
        C.export_clean_glb("car_trailer.glb")

    C.setup_studio(
        cam_loc=(-4.65, -4.45, 2.05),
        cam_tgt=(0.00, 0.25, 1.02),
        lens=36.0, floor_size=32.0, light_scale=1.0
    )
    if save:
        C.save_blend("car_trailer.blend")

    return floating, components, stats


if __name__ == "__main__":
    build_car_trailer(save=True, export_glb=True)
