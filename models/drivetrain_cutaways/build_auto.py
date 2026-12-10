# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Build the complete Automatic Drivetrain Cutaway (`cutaway_auto.blend` and
`export/cutaway_auto.glb`) combining the shared Inline-4 engine cutaway with:
  - Cutaway aluminum transmission housing (open on +X, CutawayRed rims) + cutaway
    hydraulic valve body with red ATF labyrinth passages & shift solenoids underneath
  - TorqueConverter_Impeller (flexplate + starter ring + cutaway golden-bronze pump bowl
    + 16 curved impeller vanes)
  - TorqueConverter_Stator (`StatorFluid_Active` slot 0 finned central stator reactor wheel
    with 14 curved airfoil blades + one-way sprag hub)
  - TorqueConverter_Turbine (cool steel-blue cutaway turbine bowl + 16 oppositely curved
    turbine vanes + splined turbine input shaft)
  - Planetary_Sun (18-tooth golden-brass involute sun gear + front input drum)
  - Planetary_Carrier (3-arm spider + 3 crisp 12-tooth steel planet pinions orbiting at
    40/160/280 deg + rear low/reverse drum)
  - Planetary_Ring (42-tooth cutaway internal-toothed ring gear drum open on +X with
    CutawayRed cut faces + rear reaction drum)
  - ClutchBand_1, ClutchBand_2, ClutchBand_3 (dedicated `ClutchBand_Active_1..3` copper-red
    friction bands with hydraulic servo actuators at Y = -0.240, -0.455, -0.575)
  - OutputShaft (child of Planetary_Carrier: splined shaft + parking pawl gear + rear yoke)

Usage:
  blender --background --python build_auto.py
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import build_engine
import gear_utils as G

# Exact planetary gearset geometry: Z_ring = Z_sun + 2 * Z_planet = 18 + 2*12 = 42
PLANET_MOD = 0.0050
Z_SUN = 18
Z_PLANET = 12
Z_RING = 42
R_SUN = Z_SUN * PLANET_MOD * 0.5          # 0.045 m
R_PLANET = Z_PLANET * PLANET_MOD * 0.5    # 0.030 m
R_ORBIT = R_SUN + R_PLANET                # 0.075 m
R_RING = Z_RING * PLANET_MOD * 0.5        # 0.105 m
PLANET_Y = -0.370
PLANET_BASE_DEG = 26.0                    # 26, 146, 266 deg -> prominent front-upper & lower planets + open golden sun!


def _build_auto_housing_and_valve_body(col):
    """Build cutaway aluminum automatic transmission case, servos, and hydraulic valve body."""
    # Converter bellhousing (Y = -0.125 .. +0.160, open wide on +X with CutawayRed rims)
    G.make_cutaway_shell(
        "Auto_ConverterBellhousing",
        r_outer_front=0.172, r_inner_front=0.156,
        r_outer_back=0.158, r_inner_back=0.142,
        depth=0.286, arc_start_deg=64.0, arc_end_deg=296.0,
        segments=28, axis="Y", location=(0.0, +0.017, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )

    # Front ATF oil pump bulkhead (Y = -0.138) + stationary stator support quill
    G.make_cutaway_shell(
        "Auto_FrontPumpBulkhead",
        r_outer_front=0.158, r_inner_front=0.025,
        depth=0.026, arc_start_deg=64.0, arc_end_deg=296.0,
        segments=24, axis="Y", location=(0.0, -0.138, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )
    # Stationary concentric stator reaction support sleeve reaching from pump bulkhead into Stator
    G.make_hollow_cylinder(
        "Auto_StatorSupportSleeve", r_outer=0.028, r_inner=0.020, depth=0.142,
        segments=18, axis="Y", location=(0.0, -0.068, 0.0),
        mat_name="ShaftSteel", col=col
    )

    # Main cylindrical cutaway planetary transmission case (Y = -0.695 .. -0.145, wide +X window)
    G.make_cutaway_shell(
        "Auto_MainCaseShell",
        r_outer_front=0.162, r_inner_front=0.146,
        r_outer_back=0.152, r_inner_back=0.136,
        depth=0.552, arc_start_deg=74.0, arc_end_deg=286.0,
        segments=28, axis="Y", location=(0.0, -0.420, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )
    # External cast cooling/stiffening ribs wrapping the -X side of the auto case
    for ry in (-0.21, -0.32, -0.44, -0.56, -0.65):
        G.make_cutaway_shell(
            f"Auto_CaseRib_{int(-ry*100)}",
            r_outer_front=0.172, r_inner_front=0.155,
            depth=0.012, arc_start_deg=85.0, arc_end_deg=275.0,
            segments=20, axis="Y", location=(0.0, ry, 0.0),
            mat_body="CastAluminumGearCase", mat_cut=None, col=col
        )

    # Rear tailhousing cone (Y = -0.755 .. -0.688) & output bearing
    G.make_cutaway_shell(
        "Auto_Tailhousing",
        r_outer_front=0.148, r_inner_front=0.036,
        r_outer_back=0.056, r_inner_back=0.036,
        depth=0.068, arc_start_deg=64.0, arc_end_deg=296.0,
        segments=22, axis="Y", location=(0.0, -0.722, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )
    G.make_hollow_cylinder(
        "Auto_OutputBearing", r_outer=0.042, r_inner=0.019, depth=0.030,
        segments=20, axis="Y", location=(0.0, -0.735, 0.0),
        mat_name="BronzeBearing", col=col
    )

    # Mechanical Parking Pawl lever mounted to top casing wall above parking gear (Y = -0.665)
    G.make_box(
        "Auto_ParkingPawlArm", size=(0.018, 0.022, 0.088),
        location=(-0.036, -0.665, +0.095), rotation=(0.0, math.radians(-18.0), 0.0),
        bevel=0.002, bevel_segs=1, mat_name="ReleaseForkRed", col=col
    )

    # ---- Cutaway Hydraulic Valve Body & Fluid Pan underneath (Z = -0.232 .. -0.140) ----
    vb_yc = -0.415
    vb_len = 0.490
    # Cast die-aluminum valve body manifold block bolted to underside of main case
    G.make_box(
        "Auto_ValveBody_Block", size=(0.185, vb_len, 0.046),
        location=(-0.032, vb_yc, -0.168), bevel=0.004, bevel_segs=1,
        mat_name="ValveBodyAluminum", col=col
    )
    # Recessed serpentine red ATF fluid channels carved visibly along the +X cutaway face!
    for ci, cz in enumerate((-0.155, -0.170, -0.184), start=1):
        G.make_box(
            f"Auto_ValveBody_AtfChannel_{ci}", size=(0.010, vb_len - 0.036, 0.008),
            location=(+0.058, vb_yc, cz), mat_name="AtfFluidRed", col=col
        )
    # Vertical red ATF cross-drilled passages linking the horizontal labyrinth galleries
    for py in (-0.59, -0.49, -0.39, -0.29, -0.21):
        G.make_box(
            f"Auto_ValveBody_AtfRiser_{int(-py*100)}", size=(0.010, 0.014, 0.038),
            location=(+0.058, py, -0.170), mat_name="AtfFluidRed", col=col
        )
    # 4 Brass Shift Solenoid Cans protruding neatly along lower-front +X edge of valve body
    for si, sy in enumerate((-0.24, -0.35, -0.47, -0.58), start=1):
        G.make_cylinder(
            f"Auto_ShiftSolenoid_{si}", radius=0.015, depth=0.044, segments=14, axis="X",
            location=(+0.072, sy, -0.172), mat_name="BronzeBearing", col=col
        )
        G.make_cylinder(
            f"Auto_ShiftSolenoidCap_{si}", radius=0.011, depth=0.014, segments=12, axis="X",
            location=(+0.098, sy, -0.172), mat_name="IgnitionBootRed", col=col
        )

    # Stamped dark-steel ATF Fluid Sump Pan framing the valve body with CutawayRed lip
    G.make_box(
        "Auto_FluidPan_Bottom", size=(0.215, vb_len + 0.030, 0.020),
        location=(-0.028, vb_yc, -0.218), bevel=0.005, bevel_segs=1,
        mat_name="OilPanDark", col=col
    )
    G.make_box(
        "Auto_FluidPan_Back", size=(0.022, vb_len + 0.030, 0.075),
        location=(-0.128, vb_yc, -0.178), bevel=0.003, bevel_segs=1,
        mat_name="OilPanDark", col=col
    )
    for tag, py in (("Front", -0.165), ("Rear", -0.665)):
        G.make_box(
            f"Auto_FluidPan_{tag}", size=(0.212, 0.018, 0.074),
            location=(-0.028, py, -0.178), bevel=0.003, bevel_segs=1,
            mat_name="OilPanDark", col=col
        )
    G.make_box(
        "Auto_FluidPan_CutRim", size=(0.014, vb_len + 0.034, 0.018),
        location=(+0.076, vb_yc, -0.212), mat_name="CutawayRed", col=col
    )

    # Three Hydraulic Band Servo Cylinders mounted along the lower-right case wall
    for bi, by in enumerate((-0.240, -0.455, -0.575), start=1):
        G.make_cylinder(
            f"Auto_BandServoCyl_{bi}", radius=0.018, depth=0.056, segments=14, axis="X",
            location=(+0.095, by, -0.118), rotation=(0.0, math.radians(24.0), 0.0),
            mat_name="ServoCopper", col=col
        )
        G.make_cylinder(
            f"Auto_BandServoPin_{bi}", radius=0.007, depth=0.045, segments=10, axis="Z",
            location=(+0.092, by, -0.090), mat_name="MachinedCrankSteel", col=col
        )


def _build_torque_converter(col):
    """Build TorqueConverter_Impeller, TorqueConverter_Stator, and TorqueConverter_Turbine."""
    # -------------------------------------------------------------------------
    # 1. TorqueConverter_Impeller at (0.0, +0.045, 0.0)
    #    Includes engine flexplate + 48-tooth starter ring + cutaway golden torus bowl + 16 vanes
    # -------------------------------------------------------------------------
    imp_pivot = G.make_empty("TorqueConverter_Impeller", location=(0.0, +0.045, 0.0), col=col)

    # Stamped steel flexplate disc connecting directly to Crank_RearFlangeDisc (world Y=+0.105)
    G.make_cylinder(
        "TC_Flexplate", radius=0.138, depth=0.010, segments=32, axis="Y",
        location=(0.0, +0.060, 0.0), mat_name="FlywheelIron",
        col=col, parent=imp_pivot
    )
    G.make_cylinder(
        "TC_FlexplateHub", radius=0.044, depth=0.022, segments=20, axis="Y",
        location=(0.0, +0.064, 0.0), mat_name="CrankWebDark",
        col=col, parent=imp_pivot
    )
    G.make_helical_gear(
        "TC_StarterRingGear", n_teeth=36, pitch_radius=0.142, face_width=0.014,
        bore_radius=0.132, helix_deg=0.0, recess_web=False,
        location=(0.0, +0.060, 0.0), mat_name="StarterRingSteel",
        col=col, parent=imp_pivot
    )
    # Cutaway golden-bronze outer converter torus shell (open on +X with CutawayRed cut edges!)
    G.make_cutaway_shell(
        "TC_Impeller_OuterShell",
        r_outer_front=0.142, r_inner_front=0.128,
        r_outer_back=0.142, r_inner_back=0.128,
        depth=0.118, arc_start_deg=60.0, arc_end_deg=300.0,
        segments=28, axis="Y", location=(0.0, -0.008, 0.0),
        mat_body="ImpellerGoldBronze", mat_cut="CutawayRed",
        col=col, parent=imp_pivot
    )
    # Impeller front bowl backplate (cutaway 240 deg arc)
    G.make_cutaway_shell(
        "TC_Impeller_FrontWall",
        r_outer_front=0.142, r_inner_front=0.040,
        depth=0.014, arc_start_deg=60.0, arc_end_deg=300.0,
        segments=24, axis="Y", location=(0.0, +0.044, 0.0),
        mat_body="ImpellerGoldBronze", mat_cut="CutawayRed",
        col=col, parent=imp_pivot
    )
    # Impeller inner torus guide ring + 16 curved golden-bronze pump impeller vanes
    G.make_hollow_cylinder(
        "TC_Impeller_InnerRing", r_outer=0.129, r_inner=0.121, depth=0.036,
        segments=28, axis="Y", location=(0.0, +0.016, 0.0),
        mat_name="ImpellerGoldBronze", col=col, parent=imp_pivot
    )
    G.make_curved_vane_wheel(
        "TC_Impeller_Vanes", n_vanes=16, r_inner=0.056, r_outer=0.125,
        depth=0.038, vane_thickness=0.0034, curve_angle_deg=+28.0,
        axial_curve=0.010, bowl_dir=+1, location=(0.0, +0.016, 0.0),
        mat_name="ImpellerGoldBronze", col=col, parent=imp_pivot
    )

    # -------------------------------------------------------------------------
    # 2. TorqueConverter_Stator at (0.0, +0.005, 0.0)
    #    Mesh object directly named `TorqueConverter_Stator` with `StatorFluid_Active`
    #    as slot 0 so `fluidMat_ = firstMat(stator_)` glows cyan on slip / emerald on lockup!
    # -------------------------------------------------------------------------
    stator_obj = G.make_curved_vane_wheel(
        "TorqueConverter_Stator", n_vanes=14, r_inner=0.036, r_outer=0.084,
        depth=0.026, vane_thickness=0.0042, curve_angle_deg=+38.0,
        axial_curve=0.006, bowl_dir=0, location=(0.0, +0.005, 0.0),
        mat_name="StatorFluid_Active", col=col
    )
    # Bright cyan inner & outer hydrodynamic stator torus rings
    G.make_hollow_cylinder(
        "TC_Stator_OuterShroud", r_outer=0.088, r_inner=0.081, depth=0.024,
        segments=24, axis="Y", location=(0.0, 0.0, 0.0),
        mat_name="StatorFluid_Active", col=col, parent=stator_obj
    )
    G.make_hollow_cylinder(
        "TC_Stator_SpragHub", r_outer=0.038, r_inner=0.0275, depth=0.030,
        segments=20, axis="Y", location=(0.0, 0.0, 0.0),
        mat_name="BronzeBearing", col=col, parent=stator_obj
    )

    # -------------------------------------------------------------------------
    # 3. TorqueConverter_Turbine at (0.0, -0.038, 0.0)
    #    Anodized blue curved turbine blades + cutaway outer rim + turbine input shaft
    # -------------------------------------------------------------------------
    turb_pivot = G.make_empty("TorqueConverter_Turbine", location=(0.0, -0.038, 0.0), col=col)
    G.make_curved_vane_wheel(
        "TC_Turbine_Vanes", n_vanes=16, r_inner=0.052, r_outer=0.122,
        depth=0.038, vane_thickness=0.0034, curve_angle_deg=-28.0,
        axial_curve=0.010, bowl_dir=-1, location=(0.0, 0.0, 0.0),
        mat_name="TurbineAnodizedBlue", col=col, parent=turb_pivot
    )
    # Cutaway turbine rear shroud bowl (open on +X so blue blades read clearly!)
    G.make_cutaway_shell(
        "TC_Turbine_Shroud",
        r_outer_front=0.125, r_inner_front=0.118,
        r_outer_back=0.110, r_inner_back=0.032,
        depth=0.024, arc_start_deg=60.0, arc_end_deg=300.0,
        segments=24, axis="Y", location=(0.0, -0.020, 0.0),
        mat_body="TurbineAnodizedBlue", mat_cut="CutawayRed",
        col=col, parent=turb_pivot
    )
    # Turbine central hub & splined input shaft extending rearward to the Planetary Sun
    G.make_cylinder(
        "TC_Turbine_Hub", radius=0.034, depth=0.034, segments=20, axis="Y",
        location=(0.0, -0.004, 0.0), mat_name="TurbineAnodizedBlue",
        col=col, parent=turb_pivot
    )
    G.make_splined_shaft(
        "TC_Turbine_InputShaft", radius=0.017, length=0.340,
        spline_regions=((-0.310, -0.250, 0.019),), n_splines=12,
        location=(0.0, -0.175, 0.0), mat_name="ShaftSteel",
        col=col, parent=turb_pivot
    )

    return imp_pivot, stator_obj, turb_pivot


def _build_planetary_and_bands(col):
    """Build Planetary_Sun, Planetary_Carrier (+ OutputShaft), Planetary_Ring, and ClutchBand_1..3."""
    base_rad = math.radians(PLANET_BASE_DEG)

    # -------------------------------------------------------------------------
    # 1. Planetary_Sun at (0.0, -0.370, 0.0)
    #    18-tooth bright golden-brass involute sun gear + front input/overdrive drum
    # -------------------------------------------------------------------------
    sun_pivot = G.make_empty("Planetary_Sun", location=(0.0, PLANET_Y, 0.0), col=col)
    G.make_helical_gear(
        "Planetary_Sun_Gear", n_teeth=Z_SUN, pitch_radius=R_SUN, face_width=0.056,
        bore_radius=0.017, helix_deg=0.0, phase=base_rad, recess_web=False,
        location=(0.0, 0.0, 0.0), mat_name="PlanetarySunBrass",
        col=col, parent=sun_pivot
    )
    # Sun drive sleeve extending forward into Overdrive/Input Clutch Drum under ClutchBand_1 (Y=-0.240)
    G.make_cylinder(
        "Planetary_Sun_Sleeve", radius=0.025, depth=0.145, segments=18, axis="Y",
        location=(0.0, +0.088, 0.0), mat_name="ShaftSteel",
        col=col, parent=sun_pivot
    )
    # Front cutaway clutch drum (under ClutchBand_1 at local Y = +0.130 -> world Y = -0.240)
    G.make_cutaway_shell(
        "Planetary_FrontDrum",
        r_outer_front=0.124, r_inner_front=0.112,
        depth=0.072, arc_start_deg=58.0, arc_end_deg=302.0,
        segments=26, axis="Y", location=(0.0, +0.130, 0.0),
        mat_body="ClutchDrumSteel", mat_cut="CutawayRed",
        col=col, parent=sun_pivot
    )
    G.make_cutaway_shell(
        "Planetary_FrontDrumWeb",
        r_outer_front=0.122, r_inner_front=0.024,
        depth=0.012, arc_start_deg=58.0, arc_end_deg=302.0,
        segments=22, axis="Y", location=(0.0, +0.098, 0.0),
        mat_body="ClutchDrumSteel", mat_cut="CutawayRed",
        col=col, parent=sun_pivot
    )
    # Visible stacked multi-plate wet clutch friction pack discs inside front drum!
    for di, dy in enumerate((+0.112, +0.124, +0.136, +0.148), start=1):
        mat_d = "BronzeBearing" if di % 2 == 1 else "MachinedCrankSteel"
        G.make_hollow_cylinder(
            f"Planetary_WetClutchPack_{di}", r_outer=0.106, r_inner=0.036, depth=0.005,
            segments=24, axis="Y", location=(0.0, dy, 0.0),
            mat_name=mat_d, col=col, parent=sun_pivot
        )

    # -------------------------------------------------------------------------
    # 2. Planetary_Carrier at (0.0, -0.370, 0.0)
    #    3 crisp 12-tooth steel planet pinions + rear spider cage + rear drum + OutputShaft
    # -------------------------------------------------------------------------
    car_pivot = G.make_empty("Planetary_Carrier", location=(0.0, PLANET_Y, 0.0), col=col)
    for k in range(3):
        ang = base_rad + (2.0 * math.pi * k) / 3.0
        px = R_ORBIT * math.cos(ang)
        pz = R_ORBIT * math.sin(ang)
        # Half-pitch shift aligns a planet valley with Sun tooth tip AND Ring internal tooth tip!
        p_phase = ang + math.pi / float(Z_PLANET)
        G.make_helical_gear(
            f"Planetary_Planet_{k+1}", n_teeth=Z_PLANET, pitch_radius=R_PLANET, face_width=0.048,
            bore_radius=0.010, helix_deg=0.0, phase=p_phase, recess_web=False,
            location=(px, 0.0, pz), mat_name="PlanetaryPlanetSteel",
            col=col, parent=car_pivot
        )
        # Hardened bronze planet pinion axle shaft
        G.make_cylinder(
            f"Planetary_PlanetPin_{k+1}", radius=0.0105, depth=0.072, segments=14, axis="Y",
            location=(px, -0.006, pz), mat_name="BronzeBearing",
            col=col, parent=car_pivot
        )
        # Spider arm linking planet pin back to carrier central hub behind the gears (-Y)
        bm_arm = bmesh.new()
        bmesh.ops.create_cube(bm_arm, size=1.0)
        bmesh.ops.scale(bm_arm, vec=Vector((R_ORBIT, 0.014, 0.024)), verts=bm_arm.verts)
        bmesh.ops.translate(bm_arm, vec=Vector((R_ORBIT * 0.5, -0.036, 0.0)), verts=bm_arm.verts)
        bmesh.ops.rotate(bm_arm, cent=(0, -0.036, 0), matrix=Matrix.Rotation(ang, 3, "Y"), verts=bm_arm.verts)
        G.create_mesh_object(
            f"Planetary_CarrierArm_{k+1}", bm_arm, mat_names="ShaftSteel",
            col=col, parent=car_pivot, smooth=False, edge_split_deg=None
        )

    # Carrier rear spider hub & Low/Reverse rear clutch drum (local Y = -0.205 -> world Y = -0.575)
    G.make_cylinder(
        "Planetary_CarrierHub", radius=0.032, depth=0.190, segments=20, axis="Y",
        location=(0.0, -0.125, 0.0), mat_name="ShaftSteel",
        col=col, parent=car_pivot
    )
    G.make_cutaway_shell(
        "Planetary_RearDrum",
        r_outer_front=0.124, r_inner_front=0.112,
        depth=0.072, arc_start_deg=58.0, arc_end_deg=302.0,
        segments=26, axis="Y", location=(0.0, -0.205, 0.0),
        mat_body="ClutchDrumSteel", mat_cut="CutawayRed",
        col=col, parent=car_pivot
    )
    G.make_cutaway_shell(
        "Planetary_RearDrumWeb",
        r_outer_front=0.122, r_inner_front=0.028,
        depth=0.012, arc_start_deg=58.0, arc_end_deg=302.0,
        segments=22, axis="Y", location=(0.0, -0.175, 0.0),
        mat_body="ClutchDrumSteel", mat_cut="CutawayRed",
        col=col, parent=car_pivot
    )
    # Visible rear wet-clutch discs inside rear drum
    for di, dy in enumerate((-0.192, -0.206, -0.220), start=1):
        mat_d = "BronzeBearing" if di % 2 == 1 else "MachinedCrankSteel"
        G.make_hollow_cylinder(
            f"Planetary_RearClutchPack_{di}", r_outer=0.106, r_inner=0.034, depth=0.005,
            segments=24, axis="Y", location=(0.0, dy, 0.0),
            mat_name=mat_d, col=col, parent=car_pivot
        )

    # -------------------------------------------------------------------------
    # OutputShaft (child of Planetary_Carrier so it rotates smoothly in C++ poseAuto(),
    #              AND registered by exact name "OutputShaft" in glTF hierarchy!)
    # -------------------------------------------------------------------------
    out_pivot = G.make_empty("OutputShaft", location=(0.0, -0.250, 0.0), col=col, parent=car_pivot)
    # Spans world Y = -0.785 .. -0.560 -> local Y = -0.165 .. +0.060 (length 0.225, center -0.052)
    G.make_splined_shaft(
        "OutputShaft_Core", radius=0.019, length=0.225,
        spline_regions=((-0.145, -0.105, 0.0215),), n_splines=12,
        location=(0.0, -0.052, 0.0), mat_name="ShaftSteel",
        col=col, parent=out_pivot
    )
    # Toothed Parking Pawl Gear Wheel at world Y = -0.665 (local -0.045)
    G.make_helical_gear(
        "OutputShaft_ParkGear", n_teeth=16, pitch_radius=0.052, face_width=0.022,
        bore_radius=0.0185, helix_deg=0.0, recess_web=False,
        location=(0.0, -0.045, 0.0), mat_name="MainGearSteel",
        col=col, parent=out_pivot
    )
    # Rear 4-Bolt Universal Output Flange Yoke at world Y = -0.775 (local -0.155)
    G.make_cylinder(
        "OutputShaft_RearFlange", radius=0.050, depth=0.016, segments=20, axis="Y",
        bevel=0.002, location=(0.0, -0.155, 0.0),
        mat_name="MachinedCrankSteel", col=col, parent=out_pivot
    )
    for k in range(4):
        a = (2.0 * math.pi * k) / 4.0 + math.pi * 0.25
        G.make_cylinder(
            f"OutputShaft_FlangeBolt_{k+1}", radius=0.005, depth=0.022, segments=6, axis="Y",
            location=(0.035 * math.cos(a), -0.158, 0.035 * math.sin(a)),
            mat_name="BronzeBearing", col=col, parent=out_pivot
        )

    # -------------------------------------------------------------------------
    # 3. Planetary_Ring at (0.0, -0.370, 0.0)
    #    42-tooth cutaway internal involute ring gear drum (wide open +X arc) + reaction drum
    # -------------------------------------------------------------------------
    ring_pivot = G.make_empty("Planetary_Ring", location=(0.0, PLANET_Y, 0.0), col=col)
    G.make_internal_ring_gear_cutaway(
        "Planetary_Ring_Gear", n_teeth=Z_RING, pitch_radius=R_RING, outer_radius=0.125,
        face_width=0.058, arc_start_deg=72.0, arc_end_deg=288.0, phase=base_rad,
        location=(0.0, 0.0, 0.0), mat_body="PlanetaryRingSteel", mat_cut="CutawayRed",
        col=col, parent=ring_pivot
    )
    # Reaction drum extension directly behind the open planetary window (under ClutchBand_2 at Y=-0.455)
    G.make_cutaway_shell(
        "Planetary_Ring_ReactionDrum",
        r_outer_front=0.125, r_inner_front=0.112,
        depth=0.088, arc_start_deg=72.0, arc_end_deg=288.0,
        segments=26, axis="Y", location=(0.0, -0.070, 0.0),
        mat_body="PlanetaryRingSteel", mat_cut="CutawayRed",
        col=col, parent=ring_pivot
    )

    # -------------------------------------------------------------------------
    # 4. Three Distinct Clamping Friction Brake Bands (`ClutchBand_1`, `ClutchBand_2`, `ClutchBand_3`)
    #    Each is a Mesh object directly named `ClutchBand_{i}` with `ClutchBand_Active_{i}`
    #    as material slot 0 so `bandMats_[i] = firstMat(ClutchBand_{i})` binds cleanly!
    # -------------------------------------------------------------------------
    bands = []
    for bi, by in enumerate((-0.240, -0.455, -0.575), start=1):
        band_obj = G.make_cutaway_shell(
            f"ClutchBand_{bi}",
            r_outer_front=0.140, r_inner_front=0.125,
            depth=0.046, arc_start_deg=48.0, arc_end_deg=312.0,
            segments=28, axis="Y", location=(0.0, by, 0.0),
            mat_body=f"ClutchBand_Active_{bi}", mat_cut=None, col=col
        )
        # Outer steel backing strap rib + anchor/apply lugs so bands read cleanly as friction straps
        G.make_cutaway_shell(
            f"ClutchBand_{bi}_OuterStrap",
            r_outer_front=0.144, r_inner_front=0.139,
            depth=0.022, arc_start_deg=52.0, arc_end_deg=308.0,
            segments=24, axis="Y", location=(0.0, 0.0, 0.0),
            mat_body="ForgedSteelRod", mat_cut=None, col=col, parent=band_obj
        )
        for side_tag, ang_d in (("Top", 48.0), ("Bot", 312.0)):
            a = math.radians(ang_d)
            G.make_box(
                f"ClutchBand_{bi}_Lug_{side_tag}", size=(0.024, 0.038, 0.018),
                location=(0.136 * math.cos(a), 0.0, 0.136 * math.sin(a)),
                rotation=(0.0, -a, 0.0), mat_name="ForgedSteelRod",
                col=col, parent=band_obj
            )
        bands.append(band_obj)

    return sun_pivot, car_pivot, ring_pivot, out_pivot, bands


def build_auto_cutaway():
    """Build, export clean GLB, attach EEVEE studio, and save `cutaway_auto.blend`."""
    G.reset_scene()
    build_engine.build_inline4_engine()

    col_case = G.get_or_create_collection("03_Auto_Cutaway_Case_ValveBody")
    col_tc = G.get_or_create_collection("04_Auto_Torque_Converter")
    col_plan = G.get_or_create_collection("05_Auto_Planetary_And_Bands")

    _build_auto_housing_and_valve_body(col_case)
    _build_torque_converter(col_tc)
    _build_planetary_and_bands(col_plan)

    # Run clean BVH check & export GLB BEFORE adding Studio lighting/camera
    G.run_world_space_bvh_audit("cutaway_auto")
    G.export_clean_glb("cutaway_auto.glb")

    # Add EEVEE studio lights & PiP camera for renders and save `.blend`
    G.setup_studio(cam_loc=(1.55, -0.95, 0.68), cam_tgt=(0.0, -0.05, 0.06), fov_deg=34.0)
    G.save_blend("cutaway_auto.blend")


if __name__ == "__main__":
    build_auto_cutaway()
