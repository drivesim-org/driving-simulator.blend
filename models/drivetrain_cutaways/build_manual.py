# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Build the complete 6-speed + Reverse Manual Drivetrain Cutaway (`cutaway_manual.blend`
and `export/cutaway_manual.glb`) combining the shared Inline-4 engine cutaway with:
  - Cutaway ribbed aluminum bellhousing & 6-speed gearbox casing (open on +X, CutawayRed rims)
  - Flywheel (48-tooth starter ring gear)
  - ClutchDisc (woven friction lining with `ClutchFriction_Active` slot 0 + 6 coiled damper springs)
  - PressurePlate (cast ring + cutaway cover + 18 orange-gold radial diaphragm spring fingers)
  - ThrowoutBearing (release bearing collar on quill guide + red clutch release fork)
  - InputShaft (splined shaft + 19-tooth helical constant-mesh gear)
  - LayShaft (countershaft at Z = -0.132 + 7 exact-module helical/spur gears)
  - OutputShaft (splined mainshaft + 6 helical stepped speed gears + Reverse + Idler + rear yoke)
  - Synchro_12, Synchro_34, Synchro_56, Synchro_R (bright brass grooved dog-clutch sleeves)

Usage:
  blender --background --python build_manual.py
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

# Center-to-center distance between Main/OutputShaft (Z = 0.0) and LayShaft (Z = -0.132)
GEAR_CD = 0.132
LAY_Z = -GEAR_CD
# Bold exact constant module across all 6 helical speed pairs + input pair (Z_sum = 40)
# Gives 25% larger, crisp involute teeth legible even in a 320x200 PiP overlay!
GEAR_MOD = (2.0 * GEAR_CD) / 40.0  # 0.00660 m


def _build_synchro_sleeve(name, y_pos, mat_name, col):
    """
    Build a grooved golden-bronze synchronizer dog-clutch sleeve as a single Mesh object
    whose material slot 0 is `mat_name` (`SynchroBrass_*`), guaranteeing that C++
    `firstMat(synchro)` binds the exact dedicated highlight material.
    """
    bm = bmesh.new()
    segs = 18
    # Axial cross-section profile (y_off, r_out) creating twin ribs + central shift-fork groove
    profile = [
        (-0.014, 0.0385),
        (-0.0055, 0.0395),
        (-0.0045, 0.0330),
        (+0.0045, 0.0330),
        (+0.0055, 0.0395),
        (+0.014, 0.0385),
    ]
    r_inner = 0.0165

    outer_rings = []
    for (yo, ro) in profile:
        ring = []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            # Subtle 24-flute radial spline undulation on outer rim lands for visual motion clarity
            r_eff = ro + (0.0012 if (ro > 0.038 and i % 2 == 0) else 0.0)
            ring.append(bm.verts.new((r_eff * math.cos(a), yo, r_eff * math.sin(a))))
        outer_rings.append(ring)

    in_back = [
        bm.verts.new((r_inner * math.cos(2.0 * math.pi * i / segs), -0.014,
                      r_inner * math.sin(2.0 * math.pi * i / segs)))
        for i in range(segs)
    ]
    in_front = [
        bm.verts.new((r_inner * math.cos(2.0 * math.pi * i / segs), +0.014,
                      r_inner * math.sin(2.0 * math.pi * i / segs)))
        for i in range(segs)
    ]

    # Stitch outer sculpted rings
    for r_idx in range(len(outer_rings) - 1):
        r0, r1 = outer_rings[r_idx], outer_rings[r_idx + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            f.material_index = 0

    # Stitch end caps and inner spline bore
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((outer_rings[-1][i], outer_rings[-1][inext], in_front[inext], in_front[i]))
        bm.faces.new((in_back[i], in_back[inext], outer_rings[0][inext], outer_rings[0][i]))
        bm.faces.new((in_back[inext], in_back[i], in_front[i], in_front[inext]))

    return G.create_mesh_object(
        name, bm, mat_names=mat_name, col=col,
        smooth=True, edge_split_deg=34.0, location=(0.0, y_pos, 0.0)
    )


def _build_manual_housing(col):
    """Build cutaway aluminum bellhousing, ribbed 6-speed gearbox case, and shift forks."""
    # Conical cutaway bellhousing joining engine rear flange (Y=+0.160) to gearbox front wall (Y=-0.132)
    G.make_cutaway_shell(
        "Manual_Bellhousing",
        r_outer_front=0.168, r_inner_front=0.152,
        r_outer_back=0.132, r_inner_back=0.116,
        depth=0.292, arc_start_deg=66.0, arc_end_deg=294.0,
        segments=20, axis="Y", location=(0.0, +0.014, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )
    # External bellhousing structural ribs on -X side
    for ang_deg in (120.0, 165.0, 210.0, 250.0):
        a = math.radians(ang_deg)
        G.make_box(
            f"Manual_BellRib_{int(ang_deg)}", size=(0.012, 0.255, 0.016),
            location=(0.150 * math.cos(a), +0.014, 0.150 * math.sin(a)),
            rotation=(0.0, -a, 0.0), mat_name="CastAluminumGearCase", col=col
        )

    # Gearbox front bearing bulkhead (Y = -0.135) supporting InputShaft & LayShaft bearings
    G.make_box(
        "Manual_FrontBulkhead", size=(0.175, 0.022, 0.345),
        location=(-0.055, -0.135, -0.062), bevel=0.004, bevel_segs=1,
        mat_name="CastAluminumGearCase", col=col
    )
    G.make_box(
        "Manual_FrontBulkhead_CutRim", size=(0.010, 0.023, 0.345),
        location=(+0.032, -0.135, -0.062), mat_name="CutawayRed", col=col
    )
    # Input shaft front bearing & stationary throwout-bearing quill guide tube
    G.make_hollow_cylinder(
        "Manual_InputFrontBearing", r_outer=0.038, r_inner=0.0165, depth=0.026,
        segments=20, axis="Y", location=(0.0, -0.135, 0.0),
        mat_name="BronzeBearing", col=col
    )
    G.make_hollow_cylinder(
        "Manual_QuillGuideTube", r_outer=0.0225, r_inner=0.0180, depth=0.092,
        segments=18, axis="Y", location=(0.0, -0.082, 0.0),
        mat_name="ShaftSteel", col=col
    )
    # LayShaft front bearing
    G.make_hollow_cylinder(
        "Manual_LayFrontBearing", r_outer=0.034, r_inner=0.0165, depth=0.026,
        segments=18, axis="Y", location=(0.0, -0.135, LAY_Z),
        mat_name="BronzeBearing", col=col
    )

    # Main 6-speed gearbox sculpted cast-aluminum cutaway casing (rounded arch top + ribbed wall)
    case_yc = -0.442
    case_len = 0.618
    # Rounded cast upper-gearbox barrel shell wrapping MainShaft (open on +X with CutawayRed rims!)
    G.make_cutaway_shell(
        "Manual_Case_UpperBarrel",
        r_outer_front=0.132, r_inner_front=0.116,
        r_outer_back=0.122, r_inner_back=0.106,
        depth=case_len, arc_start_deg=68.0, arc_end_deg=192.0,
        segments=20, axis="Y", location=(0.0, case_yc, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )
    # Lower cast gearbox back wall enclosing LayShaft (-X side)
    G.make_box(
        "Manual_Case_BackWall", size=(0.026, case_len, 0.242),
        location=(-0.118, case_yc, -0.114), bevel=0.004, bevel_segs=1,
        mat_name="CastAluminumGearCase", col=col
    )
    # Exterior cast aluminum structural strengthening ribs wrapping the -X flank & roof
    for ry in (-0.21, -0.33, -0.45, -0.57, -0.68):
        G.make_cutaway_shell(
            f"Manual_Case_ArchRib_{int(-ry*100)}",
            r_outer_front=0.140, r_inner_front=0.124,
            depth=0.012, arc_start_deg=76.0, arc_end_deg=186.0,
            segments=14, axis="Y", location=(0.0, ry, 0.0),
            mat_body="CastAluminumGearCase", mat_cut=None, col=col
        )
        G.make_box(
            f"Manual_Case_SideRib_{int(-ry*100)}", size=(0.014, 0.012, 0.220),
            location=(-0.134, ry, -0.112), mat_name="CastAluminumGearCase", col=col
        )

    # Bottom sump wall + cooling fins + CutawayRed lower lip
    G.make_box(
        "Manual_Case_Bottom", size=(0.185, case_len, 0.022),
        location=(-0.038, case_yc, -0.232), bevel=0.004, bevel_segs=1,
        mat_name="CastAluminumGearCase", col=col
    )
    for fx in (-0.10, -0.06, -0.02, +0.02, +0.045):
        G.make_box(
            f"Manual_Case_BottomFin_{int((fx+0.2)*100)}", size=(0.006, case_len - 0.04, 0.010),
            location=(fx, case_yc, -0.245), mat_name="CastAluminumGearCase", col=col
        )
    G.make_box(
        "Manual_Case_BottomCutRim", size=(0.012, case_len + 0.004, 0.022),
        location=(+0.054, case_yc, -0.232), mat_name="CutawayRed", col=col
    )

    # Rear bearing bulkhead (Y = -0.746) & cutaway tailhousing cone
    G.make_box(
        "Manual_RearBulkhead", size=(0.175, 0.024, 0.345),
        location=(-0.055, -0.746, -0.062), bevel=0.004, bevel_segs=1,
        mat_name="CastAluminumGearCase", col=col
    )
    G.make_box(
        "Manual_RearBulkhead_CutRim", size=(0.010, 0.025, 0.345),
        location=(+0.032, -0.746, -0.062), mat_name="CutawayRed", col=col
    )
    G.make_hollow_cylinder(
        "Manual_OutputRearBearing", r_outer=0.040, r_inner=0.0175, depth=0.028,
        segments=20, axis="Y", location=(0.0, -0.746, 0.0),
        mat_name="BronzeBearing", col=col
    )
    G.make_hollow_cylinder(
        "Manual_LayRearBearing", r_outer=0.034, r_inner=0.0165, depth=0.026,
        segments=18, axis="Y", location=(0.0, -0.746, LAY_Z),
        mat_name="BronzeBearing", col=col
    )
    G.make_cutaway_shell(
        "Manual_Tailhousing",
        r_outer_front=0.068, r_inner_front=0.052,
        r_outer_back=0.048, r_inner_back=0.034,
        depth=0.046, arc_start_deg=65.0, arc_end_deg=295.0,
        segments=20, axis="Y", location=(0.0, -0.768, 0.0),
        mat_body="CastAluminumGearCase", mat_cut="CutawayRed", col=col
    )

    # Shift Selector Rail & 4 Static Bronze Shift Fork Arms seated behind the top of each synchro
    G.make_cylinder(
        "Manual_ShiftRail_Main", radius=0.0085, depth=0.610, segments=12, axis="Y",
        location=(-0.062, -0.440, +0.078), mat_name="ShaftSteel", col=col
    )
    G.make_cylinder(
        "Manual_ShiftRail_Aux", radius=0.0075, depth=0.610, segments=12, axis="Y",
        location=(-0.088, -0.440, +0.072), mat_name="ShaftSteel", col=col
    )
    for tag, sy in (("12", -0.275), ("34", -0.420), ("56", -0.565), ("R", -0.665)):
        # Hub collar on shift rail + angled fork arm descending behind (-X) into synchro groove
        G.make_cylinder(
            f"Manual_ShiftForkHub_{tag}", radius=0.013, depth=0.020, segments=12, axis="Y",
            location=(-0.062, sy, +0.078), mat_name="ShiftForkAlloy", col=col
        )
        pts = [
            (-0.062, sy, +0.078),
            (-0.046, sy, +0.052),
            (-0.028, sy, +0.024),
        ]
        G.make_tube_along_points(
            f"Manual_ShiftForkArm_{tag}", pts, radius=0.0055, segments=8,
            mat_name="ShiftForkAlloy", col=col
        )
        G.make_cutaway_shell(
            f"Manual_ShiftForkShoe_{tag}",
            r_outer_front=0.040, r_inner_front=0.0335,
            depth=0.008, arc_start_deg=98.0, arc_end_deg=230.0,
            segments=12, axis="Y", location=(0.0, sy, 0.0),
            mat_body="ShiftForkAlloy", mat_cut=None, col=col
        )

    # Reverse Idler Gear mounted on its own steel shaft off the -X back wall (Y = -0.715)
    # Exact 2D circle-circle intersection bridging Lay Reverse (Z=12) & Main Reverse (Z=20)
    r_idler = 12 * GEAR_MOD * 0.5  # 0.0396 m
    r1 = 20 * GEAR_MOD * 0.5 + r_idler
    r2 = 12 * GEAR_MOD * 0.5 + r_idler
    z_idl = -(GEAR_CD ** 2 + r1 ** 2 - r2 ** 2) / (2.0 * GEAR_CD)
    x_idl = -math.sqrt(max(1e-6, r1 ** 2 - z_idl ** 2))
    G.make_cylinder(
        "Manual_ReverseIdlerShaft", radius=0.012, depth=0.068, segments=14, axis="Y",
        location=(x_idl, -0.728, z_idl), mat_name="ShaftSteel", col=col
    )
    G.make_box(
        "Manual_ReverseIdlerBoss", size=(0.070, 0.026, 0.036),
        location=(x_idl - 0.035, -0.742, z_idl), bevel=0.003, bevel_segs=1,
        mat_name="CastAluminumGearCase", col=col
    )
    G.make_helical_gear(
        "Manual_ReverseIdlerGear", n_teeth=12, pitch_radius=r_idler, face_width=0.022,
        bore_radius=0.012, helix_deg=0.0, recess_web=False,
        location=(x_idl, -0.715, z_idl), mat_name="BronzeBearing", col=col
    )


def _build_clutch_assembly(col):
    """Build Flywheel, ClutchDisc, PressurePlate, and ThrowoutBearing with exact separation math."""
    # -------------------------------------------------------------------------
    # 1. Flywheel at (0.0, +0.100, 0.0)
    # -------------------------------------------------------------------------
    fw_pivot = G.make_empty("Flywheel", location=(0.0, +0.100, 0.0), col=col)
    G.make_cylinder(
        "Flywheel_Body", radius=0.137, depth=0.024, segments=32, axis="Y",
        bevel=0.002, location=(0.0, 0.0, 0.0), mat_name="FlywheelIron",
        col=col, parent=fw_pivot
    )
    # Machined friction ring surface on rear (-Y) face of flywheel
    G.make_hollow_cylinder(
        "Flywheel_FrictionFace", r_outer=0.130, r_inner=0.072, depth=0.006,
        segments=28, axis="Y", location=(0.0, -0.013, 0.0),
        mat_name="MachinedCrankSteel", col=col, parent=fw_pivot
    )
    # Central bolt boss connecting cleanly to Crank_RearFlangeDisc
    G.make_cylinder(
        "Flywheel_CenterHub", radius=0.044, depth=0.028, segments=20, axis="Y",
        location=(0.0, +0.004, 0.0), mat_name="CrankWebDark",
        col=col, parent=fw_pivot
    )
    for k in range(6):
        a = (2.0 * math.pi * k) / 6.0
        G.make_cylinder(
            f"Flywheel_Bolt_{k+1}", radius=0.0055, depth=0.032, segments=6, axis="Y",
            location=(0.030 * math.cos(a), 0.0, 0.030 * math.sin(a)),
            mat_name="BronzeBearing", col=col, parent=fw_pivot
        )
    # 36-tooth starter ring gear around outer perimeter (crisp & readable at PiP size)
    G.make_helical_gear(
        "Flywheel_StarterRingGear", n_teeth=36, pitch_radius=0.142, face_width=0.015,
        bore_radius=0.132, helix_deg=0.0, recess_web=False,
        location=(0.0, +0.003, 0.0), mat_name="StarterRingSteel",
        col=col, parent=fw_pivot
    )

    # -------------------------------------------------------------------------
    # 2. ClutchDisc at (0.0, +0.076, 0.0)
    #    Mesh object directly named `ClutchDisc` with `ClutchFriction_Active` slot 0
    #    so `firstMat(clutchDisc_)` in `drivetrainview.cpp` always highlights the friction disc!
    # -------------------------------------------------------------------------
    cd_obj = G.make_hollow_cylinder(
        "ClutchDisc", r_outer=0.125, r_inner=0.080, depth=0.015,
        segments=28, axis="Y", location=(0.0, +0.076, 0.0),
        mat_name="ClutchFriction_Active", col=col
    )
    # Stamped steel cushion carrier disc
    G.make_hollow_cylinder(
        "ClutchDisc_CarrierPlate", r_outer=0.106, r_inner=0.028, depth=0.005,
        segments=24, axis="Y", location=(0.0, 0.0, 0.0),
        mat_name="ShaftSteel", col=col, parent=cd_obj
    )
    # Splined central hub riding on InputShaft
    G.make_hollow_cylinder(
        "ClutchDisc_SplineHub", r_outer=0.032, r_inner=0.016, depth=0.032,
        segments=18, axis="Y", location=(0.0, -0.002, 0.0),
        mat_name="MachinedCrankSteel", col=col, parent=cd_obj
    )
    # 6 Helical Brass Torsion Damper Springs seated proudly around r = 0.058
    for k in range(6):
        a = (2.0 * math.pi * k) / 6.0
        G.make_coil_spring(
            f"ClutchDisc_DamperSpring_{k+1}",
            coil_radius=0.0098, wire_radius=0.0026, length=0.030,
            turns=3.5, segs_per_turn=6, wire_segs=4, axis="X",
            location=(0.058 * math.cos(a), -0.003, 0.058 * math.sin(a)),
            rotation=(0.0, -(a + math.pi * 0.5), 0.0),
            mat_name="BronzeBearing", col=col, parent=cd_obj
        )

    # -------------------------------------------------------------------------
    # 3. PressurePlate at (0.0, +0.052, 0.0)
    #    Moves -0.068 in Blender Y when disengaged (`clutch = 1.0`).
    # -------------------------------------------------------------------------
    pp_pivot = G.make_empty("PressurePlate", location=(0.0, +0.052, 0.0), col=col)
    # Cast-iron pressure ring pressing on rear face of ClutchDisc (+0.008 local -> +0.060 world)
    G.make_hollow_cylinder(
        "PressurePlate_CastRing", r_outer=0.126, r_inner=0.080, depth=0.016,
        segments=28, axis="Y", location=(0.0, +0.008, 0.0),
        mat_name="FlywheelIron", col=col, parent=pp_pivot
    )
    # Cutaway stamped steel clutch cover bowl (open on +X so diaphragm fingers shine clearly!)
    G.make_cutaway_shell(
        "PressurePlate_CoverBowl",
        r_outer_front=0.136, r_inner_front=0.124,
        r_outer_back=0.114, r_inner_back=0.102,
        depth=0.044, arc_start_deg=62.0, arc_end_deg=298.0,
        segments=24, axis="Y", location=(0.0, +0.012, 0.0),
        mat_body="ClutchCoverSteel", mat_cut="CutawayRed",
        col=col, parent=pp_pivot
    )
    # Diaphragm spring fulcrum ring & 18 heat-treated orange-gold radial spring fingers
    G.make_hollow_cylinder(
        "PressurePlate_DiaphragmRim", r_outer=0.108, r_inner=0.086, depth=0.006,
        segments=26, axis="Y", location=(0.0, -0.008, 0.0),
        mat_name="DiaphragmSpringGold", col=col, parent=pp_pivot
    )
    for k in range(18):
        a = (2.0 * math.pi * k) / 18.0
        # Each finger slopes cleanly from fulcrum r=0.094, y=-0.008 inward to tip r=0.032, y=-0.024
        pts = [
            (0.096 * math.cos(a), -0.008, 0.096 * math.sin(a)),
            (0.064 * math.cos(a), -0.017, 0.064 * math.sin(a)),
            (0.033 * math.cos(a), -0.025, 0.033 * math.sin(a)),
        ]
        # Build clean tapered flat finger strap using oriented box
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0)
        bmesh.ops.scale(bm_f, vec=Vector((0.064, 0.0045, 0.0095)), verts=bm_f.verts)
        # Tilt inward slightly toward -Y (so inner tip reaches y=-0.025)
        bmesh.ops.rotate(bm_f, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-14.5), 3, "Z"), verts=bm_f.verts)
        bmesh.ops.translate(bm_f, vec=Vector((0.064, -0.016, 0.0)), verts=bm_f.verts)
        bmesh.ops.rotate(bm_f, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, "Y"), verts=bm_f.verts)
        G.create_mesh_object(
            f"PressurePlate_Finger_{k+1:02d}", bm_f, mat_names="DiaphragmSpringGold",
            col=col, parent=pp_pivot, smooth=False, edge_split_deg=None
        )

    # -------------------------------------------------------------------------
    # 4. ThrowoutBearing at (0.0, -0.078, 0.0)
    #    Slides +0.022 in Blender Y toward diaphragm fingers when clutch pedal depressed.
    # -------------------------------------------------------------------------
    tb_pivot = G.make_empty("ThrowoutBearing", location=(0.0, -0.078, 0.0), col=col)
    G.make_hollow_cylinder(
        "ThrowoutBearing_Collar", r_outer=0.041, r_inner=0.0225, depth=0.024,
        segments=20, axis="Y", location=(0.0, +0.002, 0.0),
        mat_name="BronzeBearing", col=col, parent=tb_pivot
    )
    G.make_hollow_cylinder(
        "ThrowoutBearing_FaceRace", r_outer=0.039, r_inner=0.024, depth=0.008,
        segments=20, axis="Y", location=(0.0, +0.014, 0.0),
        mat_name="MachinedCrankSteel", col=col, parent=tb_pivot
    )
    # Articulated Clutch Release Fork cradling bearing collar down to bellhousing wall
    G.make_box(
        "ThrowoutBearing_ForkArm", size=(0.022, 0.018, 0.145),
        location=(-0.018, -0.006, -0.068), rotation=(0.0, math.radians(-12.0), 0.0),
        bevel=0.003, bevel_segs=1, mat_name="ReleaseForkRed", col=col, parent=tb_pivot
    )
    G.make_cutaway_shell(
        "ThrowoutBearing_ForkYoke", r_outer_front=0.048, r_inner_front=0.038,
        depth=0.016, arc_start_deg=110.0, arc_end_deg=265.0,
        segments=14, axis="Y", location=(0.0, -0.006, 0.0),
        mat_body="ReleaseForkRed", mat_cut=None, col=col, parent=tb_pivot
    )

    return fw_pivot, cd_obj, pp_pivot, tb_pivot


def _build_gearbox_shafts_and_synchros(col):
    """Build InputShaft, LayShaft, OutputShaft with exact-mesh helical gears + 4 Synchronizers."""
    # -------------------------------------------------------------------------
    # 1. InputShaft at (0.0, -0.060, 0.0)
    # -------------------------------------------------------------------------
    in_pivot = G.make_empty("InputShaft", location=(0.0, -0.060, 0.0), col=col)
    # Spans world Y = -0.205 .. +0.095 -> local Y = -0.145 .. +0.155 (length 0.300, center +0.005)
    G.make_splined_shaft(
        "InputShaft_Core", radius=0.016, length=0.300,
        spline_regions=((+0.115, +0.148, 0.0185),), n_splines=8,
        location=(0.0, +0.005, 0.0), mat_name="ShaftSteel",
        col=col, parent=in_pivot
    )
    # Constant-mesh 15-tooth helical input gear at world Y = -0.175 (local -0.115)
    z_in = 15
    r_in = z_in * GEAR_MOD * 0.5
    G.make_helical_gear(
        "InputShaft_DriveGear", n_teeth=z_in, pitch_radius=r_in, face_width=0.022,
        bore_radius=0.0155, helix_deg=+18.0, phase=-math.pi * 0.5,
        recess_web=True, location=(0.0, -0.115, 0.0),
        mat_name="MainGearSteel", col=col, parent=in_pivot
    )

    # -------------------------------------------------------------------------
    # 2. OutputShaft at (0.0, -0.490, 0.0)
    #    6 stepped helical speed gears (1st..6th) + straight-cut Reverse + Rear Flange Yoke
    # -------------------------------------------------------------------------
    out_pivot = G.make_empty("OutputShaft", location=(0.0, -0.490, 0.0), col=col)
    # Spans world Y = -0.785 .. -0.195 -> local Y = -0.295 .. +0.295 (length 0.590, center 0.0)
    G.make_splined_shaft(
        "OutputShaft_Core", radius=0.017, length=0.590,
        spline_regions=(
            (+0.200, +0.230, 0.0195),  # Synchro_12 hub zone
            (+0.055, +0.085, 0.0195),  # Synchro_34 hub zone
            (-0.090, -0.060, 0.0195),  # Synchro_56 hub zone
            (-0.190, -0.160, 0.0195),  # Synchro_R hub zone
        ),
        n_splines=8, location=(0.0, 0.0, 0.0),
        mat_name="ShaftSteel", col=col, parent=out_pivot
    )

    # Mainshaft gears: (label, world_y, z_main, helix_deg, dog_side) — Z_main + Z_lay = 40
    main_gears = [
        ("Gear1", -0.225, 27, +18.0, -1),
        ("Gear2", -0.325, 24, +18.0, +1),
        ("Gear3", -0.370, 21, +18.0, -1),
        ("Gear4", -0.470, 19, +18.0, +1),
        ("Gear5", -0.515, 16, +18.0, -1),
        ("Gear6", -0.615, 13, +18.0, +1),
        ("GearR", -0.715, 20,   0.0, +1),
    ]
    for label, wy, zm, hdeg, dog_side in main_gears:
        rm = zm * GEAR_MOD * 0.5
        G.make_helical_gear(
            f"OutputShaft_{label}", n_teeth=zm, pitch_radius=rm, face_width=0.022,
            bore_radius=0.0165, helix_deg=hdeg, phase=-math.pi * 0.5,
            recess_web=(zm >= 24), dog_side=dog_side,
            location=(0.0, wy - (-0.490), 0.0),
            mat_name="MainGearSteel", dog_mat_name="BronzeBearing",
            col=col, parent=out_pivot
        )

    # Rear Output Flange & 4-Bolt Universal Drive Yoke at world Y = -0.785 (local -0.295)
    G.make_cylinder(
        "OutputShaft_RearFlange", radius=0.048, depth=0.016, segments=20, axis="Y",
        bevel=0.002, location=(0.0, -0.295, 0.0),
        mat_name="MachinedCrankSteel", col=col, parent=out_pivot
    )
    for k in range(4):
        a = (2.0 * math.pi * k) / 4.0 + math.pi * 0.25
        G.make_cylinder(
            f"OutputShaft_FlangeBolt_{k+1}", radius=0.005, depth=0.022, segments=6, axis="Y",
            location=(0.034 * math.cos(a), -0.298, 0.034 * math.sin(a)),
            mat_name="BronzeBearing", col=col, parent=out_pivot
        )

    # -------------------------------------------------------------------------
    # 3. LayShaft (Countershaft) at (0.0, -0.440, -0.132)
    #    Opposite helix angle (-18 deg) & tooth-valley aligned at +pi/2 for true mesh!
    # -------------------------------------------------------------------------
    lay_pivot = G.make_empty("LayShaft", location=(0.0, -0.440, LAY_Z), col=col)
    G.make_cylinder(
        "LayShaft_Core", radius=0.016, depth=0.625, segments=18, axis="Y",
        location=(0.0, 0.0, 0.0), mat_name="ShaftSteel", col=col, parent=lay_pivot
    )

    lay_gears = [
        ("InputDriven", -0.175, 25, -18.0),
        ("Gear1",       -0.225, 13, -18.0),
        ("Gear2",       -0.325, 16, -18.0),
        ("Gear3",       -0.370, 19, -18.0),
        ("Gear4",       -0.470, 21, -18.0),
        ("Gear5",       -0.515, 24, -18.0),
        ("Gear6",       -0.615, 27, -18.0),
        ("GearR",       -0.715, 12,   0.0),
    ]
    for label, wy, zl, hdeg in lay_gears:
        rl = zl * GEAR_MOD * 0.5
        # Half-pitch offset at +pi/2 puts a tooth valley directly opposing MainShaft tooth tip at -pi/2
        lay_phase = math.pi * 0.5 + math.pi / float(zl)
        G.make_helical_gear(
            f"LayShaft_{label}", n_teeth=zl, pitch_radius=rl, face_width=0.022,
            bore_radius=0.0155, helix_deg=hdeg, phase=lay_phase,
            recess_web=(zl >= 22),
            location=(0.0, wy - (-0.440), 0.0),
            mat_name="LayGearSteel", col=col, parent=lay_pivot
        )

    # -------------------------------------------------------------------------
    # 4. Four Sliding Brass Synchronizer Dog-Clutch Sleeves
    # -------------------------------------------------------------------------
    synchros = {}
    for name, wy, mat_name in (
        ("Synchro_12", -0.275, "SynchroBrass_12"),
        ("Synchro_34", -0.420, "SynchroBrass_34"),
        ("Synchro_56", -0.565, "SynchroBrass_56"),
        ("Synchro_R",  -0.665, "SynchroBrass_R"),
    ):
        synchros[name] = _build_synchro_sleeve(name, wy, mat_name, col)

    return in_pivot, lay_pivot, out_pivot, synchros


def build_manual_cutaway():
    """Build, export clean GLB, attach EEVEE studio, and save `cutaway_manual.blend`."""
    G.reset_scene()
    build_engine.build_inline4_engine()

    col_case = G.get_or_create_collection("03_Manual_Cutaway_Casing")
    col_clutch = G.get_or_create_collection("04_Manual_Clutch_Assembly")
    col_gears = G.get_or_create_collection("05_Manual_Gearset_Synchros")

    _build_manual_housing(col_case)
    _build_clutch_assembly(col_clutch)
    _build_gearbox_shafts_and_synchros(col_gears)

    # Run clean BVH check & export GLB BEFORE adding Studio lighting/camera
    G.run_world_space_bvh_audit("cutaway_manual")
    G.export_clean_glb("cutaway_manual.glb")

    # Add EEVEE studio lights & PiP camera for renders and save `.blend`
    G.setup_studio(cam_loc=(1.55, -0.95, 0.68), cam_tgt=(0.0, -0.05, 0.06), fov_deg=34.0)
    G.save_blend("cutaway_manual.blend")


if __name__ == "__main__":
    build_manual_cutaway()
