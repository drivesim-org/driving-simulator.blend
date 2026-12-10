# -*- coding: utf-8 -*-
"""
Procedural Blender 5.3 builder for `pallet_jack` (classic German/European
industrial hydraulic hand pallet truck `Hubwagen` in safety orange #E65C10
and dark steel).

Coordinate frame:
  +Y = forward (twin 1.15 m forks), -X = left, +Z = up, Z = 0.0 = ground

Hierarchy & named pivots:
  Pallet_Jack_Root (0, 0, 0)
   ├── Twin 1.15 m tapered steel forks + internal push-rods + entry glide rollers
   ├── Tandem nylon load rollers (4 rollers, Ø80 mm, resting cleanly at Z=0)
   ├── Welded orange headstock shoulder apron + 2500 kg capacity plate + torsion rocker
   ├── Cast-iron hydraulic pump block + polished chrome lift piston + plunger coil spring + foot pedal
   ├── Swivel turret + twin Ø180 mm steering wheels resting cleanly at Z=0
   └── Tiller (articulated drawbar tiller handle pivot w/ ergonomic closed loop grip & release lever)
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

import common as C


FORK_LEN = 1.150       # Standard Euro-pallet fork length (+Y: 0.00 -> 1.150 m)
FORK_W = 0.160         # Width of each fork tine
FORK_X = 0.190         # Centerline X of each fork (overall width = 2*(0.19+0.08) = 0.540 m)
FORK_TOP_Z = 0.085     # Lowered top height of forks
LOAD_ROLLER_R = 0.040  # Ø80 mm tandem nylon load rollers (center Z=0.040 -> bottom Z=0.000)
STEER_WHEEL_R = 0.090  # Ø180 mm twin steering wheels (center Z=0.090 -> bottom Z=0.000)
Y_PUMP = -0.175        # Hydraulic pump & swivel turret axis Y


def _make_coil_spring(name, radius=0.024, wire_r=0.0042, height=0.115, turns=6.5,
                      location=(0.0, 0.0, 0.0), mat_name="forged_steel", col=None, parent=None):
    """Build a realistic helical steel return spring around the hydraulic pump plunger."""
    total_pts = int(turns * 20) + 1
    pts = []
    for i in range(total_pts):
        f = i / float(total_pts - 1)
        ang = f * turns * 2.0 * math.pi
        z = (f - 0.5) * height
        pts.append((radius * math.cos(ang), radius * math.sin(ang), z))
    obj = C.make_tube_along_points(
        name, pts, radius=wire_r, segments=8, samples=total_pts,
        closed=False, cap_ends=True, mat_name=mat_name, col=col, parent=parent,
        use_spline=False
    )
    obj.location = Vector(location)
    return obj


def build_forks_and_load_rollers(root, col):
    """Build twin 1.15 m tapered steel forks, internal push-rods, and tandem nylon load rollers at Z=0."""
    # Profile of each fork along Y (in YZ plane) showing clean tapered nose tip at Y = 1.03..1.15 m
    top_pts = [
        (-0.02, 0.072),
        ( 1.04, 0.072),
        ( 1.15, 0.046),
        ( 1.15, 0.056),
        ( 1.04, FORK_TOP_Z),
        (-0.02, FORK_TOP_Z),
    ]
    side_pts = [
        (-0.02, 0.038),
        ( 0.80, 0.038),
        ( 0.84, 0.054),   # Wheel cutout clearance arch over tandem bogie
        ( 1.03, 0.054),
        ( 1.06, 0.042),
        ( 1.15, 0.046),
        ( 1.15, 0.056),
        ( 1.04, FORK_TOP_Z),
        (-0.02, FORK_TOP_Z),
    ]

    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        fx = sx * FORK_X
        # Top deck plate of formed C-channel fork
        C.make_extruded_polygon_2d(
            f"Fork_{tag}_TopDeck", top_pts, depth=FORK_W, axis="X", bevel=0.003,
            location=(fx, 0.0, 0.0), mat_name="safety_orange", col=col, parent=root
        )
        # Outer & inner downturned steel C-channel side skirts
        for s_fl, ftag in ((-1.0, "In" if sx > 0 else "Out"), (1.0, "Out" if sx > 0 else "In")):
            C.make_extruded_polygon_2d(
                f"Fork_{tag}_SideWall_{ftag}", side_pts, depth=0.014, axis="X", bevel=0.002,
                location=(fx + s_fl * (FORK_W * 0.5 - 0.007), 0.0, 0.0),
                mat_name="safety_orange", col=col, parent=root
            )
        # Rounded steel nose tip reinforcement block
        C.make_box(
            f"Fork_{tag}_TipCap", size=(FORK_W - 0.006, 0.045, 0.014),
            location=(fx, 1.128, 0.052), rotation=(math.radians(-12.0), 0.0, 0.0),
            bevel=0.004, mat_name="safety_orange", col=col, parent=root
        )
        # Small underside nylon entry glide roller tucked neatly inside tapered tip
        C.make_cylinder(
            f"Fork_{tag}_EntryRoller", radius=0.014, depth=0.048, segments=16, axis="X",
            location=(fx, 1.072, 0.044), bevel=0.002,
            mat_name="black_plastic", col=col, parent=root
        )
        C.make_cylinder(
            f"Fork_{tag}_EntryRollerPin", radius=0.005, depth=FORK_W - 0.006, segments=10, axis="X",
            location=(fx, 1.072, 0.044), mat_name="forged_steel", col=col, parent=root
        )

        # Internal underside steel lift push-rod running from rear bellcrank to tandem bogie frame
        C.make_rod(
            f"Fork_{tag}_PushRod", (fx, -0.02, 0.052), (fx, 0.86, 0.052),
            radius=0.012, segments=12, mat_name="dark_steel", col=col, parent=root
        )
        # Pivoted tandem bogie swing bracket connecting fork frame to tandem load rollers
        C.make_cylinder(
            f"Bogie_{tag}_MainPivotPin", radius=0.010, depth=FORK_W + 0.004, segments=12, axis="X",
            location=(fx, 0.865, 0.064), mat_name="forged_steel", col=col, parent=root
        )
        for s_side, stag in ((-1.0, "L"), (1.0, "R")):
            C.make_box(
                f"Bogie_{tag}_RockerPlate_{stag}", size=(0.014, 0.195, 0.034),
                location=(fx + s_side * 0.046, 0.935, 0.046), bevel=0.003,
                mat_name="dark_steel", col=col, parent=root
            )
            C.make_beam(
                f"Bogie_{tag}_HangerLink_{stag}",
                (fx + s_side * 0.046, 0.865, 0.064),
                (fx + s_side * 0.046, 0.935, 0.048),
                width=0.014, height=0.028, bevel=0.002,
                mat_name="dark_steel", col=col, parent=root
            )

        # Pair of tandem cream/ivory nylon load rollers per fork resting cleanly at Z = 0.000!
        for ri, ry in enumerate((0.880, 0.990), start=1):
            C.make_cylinder(
                f"LoadRoller_{tag}_{ri}_Nylon", radius=LOAD_ROLLER_R, depth=0.072,
                segments=28, axis="X", location=(fx, ry, LOAD_ROLLER_R), bevel=0.005,
                mat_name="nylon_roller", col=col, parent=root
            )
            C.make_cylinder(
                f"LoadRoller_{tag}_{ri}_Bearing", radius=0.018, depth=0.078,
                segments=16, axis="X", location=(fx, ry, LOAD_ROLLER_R),
                mat_name="forged_steel", col=col, parent=root
            )
            C.make_cylinder(
                f"LoadRoller_{tag}_{ri}_Axle", radius=0.009, depth=0.112,
                segments=12, axis="X", location=(fx, ry, LOAD_ROLLER_R),
                mat_name="dark_steel", col=col, parent=root
            )


def build_headstock_and_hydraulics(root, col):
    """Build welded orange headstock shoulder apron, hydraulic pump block + chrome piston, and twin steering wheels."""
    # Rear torsion bellcrank shaft linking left & right fork push-rods beneath the headstock
    C.make_cylinder(
        "Headstock_TorsionShaft", radius=0.022, depth=0.48, segments=18, axis="X",
        location=(0.0, -0.045, 0.115), mat_name="dark_steel", col=col, parent=root
    )
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        fx = sx * FORK_X
        C.make_beam(
            f"Headstock_Bellcrank_{tag}",
            (fx, -0.045, 0.115), (fx, -0.02, 0.052),
            width=0.032, height=0.032, bevel=0.003,
            mat_name="dark_steel", col=col, parent=root
        )
        # Welded vertical headstock side cheeks rising cleanly from fork heels up to shoulder top
        cheek_pts = [
            (-0.08, 0.068),
            ( 0.05, 0.068),
            ( 0.03, 0.435),
            (-0.09, 0.435),
            (-0.11, 0.240),
        ]
        C.make_extruded_polygon_2d(
            f"Headstock_SideCheek_{tag}", cheek_pts, depth=FORK_W, axis="X", bevel=0.006,
            location=(fx, 0.0, 0.0), mat_name="safety_orange", col=col, parent=root
        )

    # Central welded orange headstock front shield plate + sculpted top thrust cap bridge
    C.make_box(
        "Headstock_FrontPlate", size=(0.54, 0.048, 0.36),
        location=(0.0, 0.012, 0.260), bevel=0.008,
        mat_name="safety_orange", col=col, parent=root
    )
    # Sculpted curved shoulder bridge cap overhanging the chrome lift piston at Y = Y_PUMP (-0.175)
    cap_pts = [
        (-0.23, 0.415),
        ( 0.04, 0.415),
        ( 0.04, 0.460),
        (-0.18, 0.460),
        (-0.23, 0.442),
    ]
    C.make_extruded_polygon_2d(
        "Headstock_ShoulderCap", cap_pts, depth=0.34, axis="X", bevel=0.008,
        location=(0.0, 0.0, 0.0), mat_name="safety_orange", col=col, parent=root
    )
    # Side diagonal shoulder gusset ribs tying side cheeks smoothly into shoulder cap
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"Headstock_ShoulderGusset_{tag}",
            (sx * 0.20, -0.05, 0.39), (sx * 0.14, -0.17, 0.43),
            width=0.042, height=0.048, bevel=0.005,
            mat_name="safety_orange", col=col, parent=root
        )
    # Compact tubular backrest bar above headstock + 2500 kg industrial capacity nameplate
    C.make_box(
        "Headstock_TopRail", size=(0.50, 0.030, 0.030),
        location=(0.0, 0.010, 0.468), bevel=0.005,
        mat_name="safety_orange", col=col, parent=root
    )
    C.make_warning_plate(
        "Headstock_CapacityPlate", width=0.22, height=0.11, thickness=0.008,
        facing="+Y", location=(0.0, 0.038, 0.315), mat_name="capacity_plate",
        col=col, parent=root, u_scale=1.0, v_scale=1.0
    )

    # ================= CAST-IRON HYDRAULIC PUMP BLOCK & CHROME LIFT PISTON =================
    # Lower swivel bearing turret housing joining steering wheel axle to pump block
    C.make_cylinder(
        "Pump_SwivelTurret", radius=0.072, depth=0.055, segments=24, axis="Z",
        location=(0.0, Y_PUMP, 0.148), bevel=0.005,
        mat_name="charcoal_cast", col=col, parent=root
    )
    # Connecting link arms from pump turret forward to headstock torsion frame
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"Pump_TieArm_{tag}",
            (sx * 0.068, Y_PUMP + 0.02, 0.165),
            (sx * 0.095, -0.045, 0.120),
            width=0.026, height=0.048, bevel=0.004,
            mat_name="charcoal_cast", col=col, parent=root
        )
    # Main cast-iron hydraulic pump reservoir base block
    C.make_box(
        "Pump_BaseBlock", size=(0.150, 0.155, 0.105),
        location=(0.0, Y_PUMP - 0.012, 0.210), bevel=0.012,
        mat_name="charcoal_cast", col=col, parent=root
    )
    # Main vertical hydraulic lift cylinder barrel + gland collar (exposing tall gleaming chrome ram!)
    C.make_cylinder(
        "Pump_MainCylinder", radius=0.046, depth=0.115, segments=26, axis="Z",
        location=(0.0, Y_PUMP + 0.010, 0.248), bevel=0.006,
        mat_name="charcoal_cast", col=col, parent=root
    )
    C.make_cylinder(
        "Pump_GlandNut", radius=0.038, depth=0.026, segments=8, axis="Z",
        location=(0.0, Y_PUMP + 0.010, 0.308), bevel=0.003,
        mat_name="forged_steel", col=col, parent=root
    )
    # Prominent polished chrome main hydraulic lift piston ram rising into headstock shoulder cap!
    C.make_cylinder(
        "Pump_ChromePiston", radius=0.025, depth=0.135, segments=28, axis="Z",
        location=(0.0, Y_PUMP + 0.010, 0.372), mat_name="chrome", col=col, parent=root
    )
    # Steel thrust ball socket cup welded beneath the orange shoulder cap
    C.make_cylinder(
        "Pump_ThrustCup", radius=0.036, depth=0.028, segments=20, axis="Z",
        location=(0.0, Y_PUMP + 0.010, 0.422), bevel=0.004,
        mat_name="dark_steel", col=col, parent=root
    )

    # Secondary pump plunger piston + helical coil return spring (behind main lift cylinder!)
    y_plunger = Y_PUMP - 0.068  # -0.243
    C.make_cylinder(
        "Pump_PlungerBoss", radius=0.028, depth=0.055, segments=18, axis="Z",
        location=(0.0, y_plunger, 0.275), bevel=0.004,
        mat_name="charcoal_cast", col=col, parent=root
    )
    C.make_cylinder(
        "Pump_PlungerChrome", radius=0.014, depth=0.125, segments=18, axis="Z",
        location=(0.0, y_plunger, 0.335), mat_name="chrome", col=col, parent=root
    )
    C.make_cylinder(
        "Pump_PlungerCap", radius=0.032, depth=0.022, segments=20, axis="Z",
        location=(0.0, y_plunger, 0.392), bevel=0.004,
        mat_name="dark_steel", col=col, parent=root
    )
    _make_coil_spring(
        "Pump_ReturnSpring", radius=0.025, wire_r=0.0044, height=0.100, turns=6.0,
        location=(0.0, y_plunger, 0.338), mat_name="forged_steel", col=col, parent=root
    )

    # Brass oil filler plug, overload valve boss, and foot lowering pedal
    C.make_cylinder(
        "Pump_OilFillerPlug", radius=0.014, depth=0.022, segments=6, axis="X",
        location=(-0.082, Y_PUMP - 0.01, 0.245), mat_name="brass", col=col, parent=root
    )
    C.make_cylinder(
        "Pump_ReliefValve", radius=0.015, depth=0.030, segments=6, axis="Y",
        location=(0.048, Y_PUMP - 0.105, 0.200), mat_name="brass", col=col, parent=root
    )
    # Foot lowering release pedal on rear-right of pump block
    C.make_beam(
        "Pump_FootPedalArm",
        (0.048, Y_PUMP - 0.08, 0.195), (0.072, Y_PUMP - 0.145, 0.185),
        width=0.018, height=0.014, mat_name="dark_steel", col=col, parent=root
    )
    C.make_box(
        "Pump_FootPedalPad", size=(0.056, 0.038, 0.014),
        location=(0.076, Y_PUMP - 0.155, 0.188), bevel=0.003,
        mat_name="black_plastic", col=col, parent=root
    )

    # Twin Tiller Pivot Hinge Ears cast onto back of pump block (for `Tiller` pivot!)
    tiller_piv_loc = Vector((0.0, Y_PUMP - 0.058, 0.265))
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Pump_TillerEar_{tag}", size=(0.022, 0.085, 0.095),
            location=(sx * 0.068, Y_PUMP - 0.055, 0.258), bevel=0.005,
            mat_name="charcoal_cast", col=col, parent=root
        )
    C.make_cylinder(
        "Pump_TillerHingePin", radius=0.014, depth=0.175, segments=16, axis="X",
        location=tiller_piv_loc, bevel=0.002,
        mat_name="forged_steel", col=col, parent=root
    )

    # ================= TWIN STEERING WHEELS AT Z = 0.000 =================
    # Heavy steering wheel fork yoke suspended directly beneath the swivel turret
    C.make_box(
        "SteerFork_Crown", size=(0.135, 0.090, 0.038),
        location=(0.0, Y_PUMP, 0.122), bevel=0.005,
        mat_name="charcoal_cast", col=col, parent=root
    )
    C.make_box(
        "SteerFork_CenterPost", size=(0.058, 0.075, 0.058),
        location=(0.0, Y_PUMP, 0.095), bevel=0.005,
        mat_name="charcoal_cast", col=col, parent=root
    )
    C.make_cylinder(
        "Steer_AxleShaft", radius=0.016, depth=0.255, segments=18, axis="X",
        location=(0.0, Y_PUMP, STEER_WHEEL_R), mat_name="forged_steel", col=col, parent=root
    )
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        wx = sx * 0.088
        # Thick red polyurethane outer industrial tire tread (center Z=0.090, r=0.090 -> bottom Z=0.000!)
        C.make_cylinder(
            f"SteerWheel_{tag}_Tread", radius=STEER_WHEEL_R, depth=0.052,
            segments=36, axis="X", location=(wx, Y_PUMP, STEER_WHEEL_R), bevel=0.007,
            mat_name="poly_red_wheel", col=col, parent=root
        )
        # Cast aluminum silver wheel hub core
        C.make_cylinder(
            f"SteerWheel_{tag}_Rim", radius=0.068, depth=0.056,
            segments=28, axis="X", location=(wx, Y_PUMP, STEER_WHEEL_R), bevel=0.004,
            mat_name="rim_silver", col=col, parent=root
        )
        # Bolted steel center bearing cap
        C.make_cylinder(
            f"SteerWheel_{tag}_HubCap", radius=0.028, depth=0.068,
            segments=18, axis="X", location=(wx, Y_PUMP, STEER_WHEEL_R), bevel=0.003,
            mat_name="dark_steel", col=col, parent=root
        )

    return tiller_piv_loc


def build_tiller_handle(root, tiller_piv_loc, col):
    """Build articulated drawbar tiller handle (`Tiller` pivot) with closed loop grip and release lever."""
    # Rotated +14 deg around X so the tiller leans ergonomically rearward (-Y) from vertical
    tiller = C.make_empty(
        "Tiller", location=tiller_piv_loc,
        rotation=(math.radians(14.0), 0.0, 0.0), col=col, parent=root, size=0.16
    )

    # Heavy cast lower clevis base embracing the pump hinge pin & engaging pump plunger cap
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Tiller_ClevisArm_{tag}", size=(0.022, 0.075, 0.14),
            location=(sx * 0.044, 0.0, 0.045), bevel=0.005,
            mat_name="charcoal_steel", col=col, parent=tiller
        )
    # Pump plunger drive bridge + roller contacting the chrome plunger cap
    C.make_box(
        "Tiller_PlungerBridge", size=(0.105, 0.068, 0.052),
        location=(0.0, -0.012, 0.118), bevel=0.006,
        mat_name="charcoal_steel", col=col, parent=tiller
    )
    C.make_cylinder(
        "Tiller_PlungerCamRoller", radius=0.018, depth=0.062, segments=16, axis="X",
        location=(0.0, -0.040, 0.112), mat_name="forged_steel", col=col, parent=tiller
    )

    # Tapered formed safety-orange steel drawbar shaft (local Z = 0.13 -> 0.80 m)
    bm_sh = bmesh.new()
    # Loft 6 rounded-rectangular cross-sections tapering cleanly up to the ergonomic loop neck
    sections = [
        (0.130, 0.050, 0.032),
        (0.240, 0.044, 0.028),
        (0.420, 0.035, 0.024),
        (0.620, 0.028, 0.021),
        (0.760, 0.024, 0.020),
        (0.815, 0.026, 0.022),
    ]
    rings = []
    segs = 16
    for sz, rx, ry in sections:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            # Superellipse (squircle) profile for authentic stamped-steel tiller column
            ca, sa = math.cos(a), math.sin(a)
            px = math.copysign(abs(ca) ** 0.72, ca) * rx
            py = math.copysign(abs(sa) ** 0.72, sa) * ry
            ring.append(bm_sh.verts.new((px, py, sz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm_sh.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    bm_sh.faces.new(list(reversed(rings[0])))
    bm_sh.faces.new(rings[-1])
    C.create_mesh_object("Tiller_DrawbarShaft", bm_sh, mat_name="safety_orange",
                         col=col, parent=tiller, smooth=True, edge_split_deg=42.0)

    # Ergonomic Closed Loop Safety Grip Handle (D-loop at top: local Z = 0.80 .. 0.99 m, width 0.24 m)
    C.make_box(
        "Tiller_LoopNeckCollar", size=(0.068, 0.056, 0.052),
        location=(0.0, 0.0, 0.815), bevel=0.010,
        mat_name="black_plastic", col=col, parent=tiller
    )
    # Closed D-loop curve in XZ plane (with slight ergonomic tilt)
    loop_pts = [
        ( 0.000,  0.000, 0.815),
        ( 0.072,  0.000, 0.832),
        ( 0.118,  0.000, 0.880),
        ( 0.120,  0.000, 0.955),
        ( 0.085,  0.000, 0.990),
        ( 0.000,  0.000, 0.996),
        (-0.085,  0.000, 0.990),
        (-0.120,  0.000, 0.955),
        (-0.118,  0.000, 0.880),
        (-0.072,  0.000, 0.832),
    ]
    C.make_tube_along_points(
        "Tiller_LoopGrip", loop_pts, radius=0.019, segments=16, samples=44,
        closed=True, cap_ends=False, mat_name="black_plastic", col=col, parent=tiller,
        use_spline=True
    )
    # Orange inner palm-guard accent trim along outer sides of loop
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Tiller_LoopGuard_{tag}", size=(0.018, 0.044, 0.085),
            location=(sx * 0.124, 0.0, 0.915), bevel=0.005,
            mat_name="safety_orange", col=col, parent=tiller
        )

    # 3-Position Release Lever (bright red squeeze trigger inside upper loop + pull-rod)
    C.make_box(
        "Tiller_ReleasePivotBox", size=(0.042, 0.046, 0.042),
        location=(0.0, 0.0, 0.855), bevel=0.006,
        mat_name="dark_steel", col=col, parent=tiller
    )
    C.make_beam(
        "Tiller_ReleaseStem",
        (0.0, 0.0, 0.855), (0.0, 0.008, 0.940),
        width=0.022, height=0.016, bevel=0.003,
        mat_name="lever_red", col=col, parent=tiller
    )
    # Contoured red horizontal squeeze trigger bar right under top grip bar
    C.make_box(
        "Tiller_ReleaseLever", size=(0.135, 0.026, 0.022),
        location=(0.0, 0.010, 0.942), bevel=0.006,
        mat_name="lever_red", col=col, parent=tiller
    )
    # Internal/rear galvanized release pull-rod running along shaft back down to pump valve link
    C.make_rod(
        "Tiller_ReleaseRod", (0.0, -0.022, 0.840), (0.0, -0.032, 0.125),
        radius=0.005, segments=8, mat_name="galvanized_steel", col=col, parent=tiller
    )

    return tiller


def build():
    """Assemble pallet_jack, audit BVH, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_model = C.get_or_create_collection("Pallet_Jack")
    root = C.make_empty("Pallet_Jack_Root", location=(0.0, 0.0, 0.0), col=col_model, size=0.18)

    build_forks_and_load_rollers(root, col_model)
    tiller_piv_loc = build_headstock_and_hydraulics(root, col_model)
    build_tiller_handle(root, tiller_piv_loc, col_model)

    floating, components, stats = C.run_world_space_bvh_audit("pallet_jack")
    if floating or len(components) > 1:
        raise RuntimeError(f"BVH audit failed for pallet_jack: {len(floating)} floating, {len(components)} islands")

    C.export_clean_glb("pallet_jack.glb")
    C.setup_studio(
        cam_loc=(-1.92, -1.58, 1.16),
        cam_tgt=(0.0, 0.28, 0.56),
        lens=36.0,
        floor_size=14.0,
        light_scale=0.58,
    )
    C.save_blend("pallet_jack.blend")
    return stats


if __name__ == "__main__":
    build()
