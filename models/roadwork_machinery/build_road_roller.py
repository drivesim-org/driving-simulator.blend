# -*- coding: utf-8 -*-
"""
Procedural Blender 5.3 builder for `road_roller` (~3.6 m articulated tandem
asphalt compactor in German construction yellow #E6A817, charcoal #282C30,
and heavy machined steel compaction drums).

Coordinate frame:
  +Y = forward, -X = left, +Z = up, Z = 0.0 = ground

Hierarchy & named pivots:
  Road_Roller_Root (0, 0, 0)
   ├── Rear_Frame (rear drum yoke, sloped engine hood, radiator grille, exhaust,
   │               operator deck, seat, steering wheel, control lever, ROPS + amber beacon)
   │    └── Drum_R (machined steel rear compaction drum resting at Z=0)
   └── Articulation_Pivot (center steering hinge w/ hydraulic steering cylinders)
        └── Front_Frame (front drum yoke, water tank, headlights, scrapers, spray bar)
             └── Drum_F (machined steel front compaction drum resting at Z=0)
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


DRUM_R = 0.430      # Compaction drum radius (diameter 0.86 m; center at Z=0.430 -> bottom at Z=0.000)
DRUM_W = 1.240      # Drum compaction width
Y_DRUM_F = 1.220    # Front drum axle Y
Y_DRUM_R = -1.220   # Rear drum axle Y


def _build_compaction_drum(pivot_name, world_y, parent, parent_origin, col):
    """
    Build a heavy machined steel compaction drum centered at world (0, world_y, DRUM_R)
    with chamfered edges, recessed bulkheads, vibration drive hubs, and rubber isolators.
    """
    local_loc = Vector((0.0, world_y, DRUM_R)) - Vector(parent_origin)
    drum_piv = C.make_empty(pivot_name, location=local_loc, col=col, parent=parent, size=0.20)

    # Outer thick machined steel rolling cylinder shell (bottom touches exact Z=0.000)
    C.make_hollow_cylinder(
        f"{pivot_name}_SteelShell", r_outer=DRUM_R, r_inner=DRUM_R - 0.036,
        depth=DRUM_W, segments=48, axis="X",
        location=(0.0, 0.0, 0.0), mat_name="machined_drum_steel", col=col, parent=drum_piv
    )
    # Recessed internal steel end bulkheads + central vibration axle tube
    C.make_cylinder(
        f"{pivot_name}_CenterTube", radius=0.14, depth=DRUM_W + 0.06, segments=24, axis="X",
        location=(0.0, 0.0, 0.0), mat_name="charcoal_cast", col=col, parent=drum_piv
    )
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_cylinder(
            f"{pivot_name}_Bulkhead_{tag}", radius=DRUM_R - 0.025, depth=0.045,
            segments=36, axis="X", location=(sx * (DRUM_W * 0.5 - 0.14), 0.0, 0.0),
            bevel=0.005, mat_name="charcoal_steel", col=col, parent=drum_piv
        )
        # Circular vibration drive plate + 6 rubber shock-mount isolators connecting drum to fork yoke
        C.make_cylinder(
            f"{pivot_name}_DrivePlate_{tag}", radius=0.22, depth=0.11,
            segments=24, axis="X", location=(sx * (DRUM_W * 0.5 - 0.06), 0.0, 0.0),
            bevel=0.006, mat_name="dark_steel", col=col, parent=drum_piv
        )
        # Rubber shock-mount isolator pucks spanning from drum drive plate to fork arm (x = +-0.68)
        for bi in range(6):
            a = 2.0 * math.pi * bi / 6.0
            C.make_cylinder(
                f"{pivot_name}_Isolator_{tag}_{bi + 1}", radius=0.038, depth=0.12,
                segments=12, axis="X",
                location=(sx * (DRUM_W * 0.5 + 0.02), 0.15 * math.cos(a), 0.15 * math.sin(a)),
                mat_name="rubber_track", col=col, parent=drum_piv
            )
        # Outer hydraulic travel / exciter motor cap bolted through fork arm
        C.make_cylinder(
            f"{pivot_name}_MotorHub_{tag}", radius=0.135, depth=0.18,
            segments=22, axis="X", location=(sx * (DRUM_W * 0.5 + 0.07), 0.0, 0.0),
            bevel=0.008, mat_name="charcoal_cast", col=col, parent=drum_piv
        )
    return drum_piv


def _build_drum_yoke_scrapers_and_spray(tag, world_y, frame_parent, parent_origin, col):
    """
    Build the heavy U-shaped steel drum yoke, twin front/rear vulcanized scraper bars,
    and horizontal water spray pipe with brass mist nozzles for either front or rear drum.
    """
    po = Vector(parent_origin)
    y_rel = world_y - po.y
    z_drum = DRUM_R - po.z
    x_arm = 0.685  # Side yoke arms outside DRUM_W/2 = 0.620

    # Side heavy steel fork arms wrapping down to drum axle
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        arm_pts = [
            (y_rel - 0.54, z_drum + 0.44),
            (y_rel + 0.54, z_drum + 0.44),
            (y_rel + 0.56, z_drum + 0.16),
            (y_rel + 0.24, z_drum - 0.14),
            (y_rel - 0.24, z_drum - 0.14),
            (y_rel - 0.56, z_drum + 0.16),
        ]
        C.make_extruded_polygon_2d(
            f"Yoke_{tag}_SideArm_{stag}", arm_pts, depth=0.075, axis="X", bevel=0.006,
            location=(sx * x_arm, 0.0, 0.0), mat_name="charcoal_steel", col=col, parent=frame_parent
        )
        # Hub reinforcement boss around drum motor
        C.make_cylinder(
            f"Yoke_{tag}_AxleBoss_{stag}", radius=0.175, depth=0.095, segments=22, axis="X",
            location=(sx * x_arm, y_rel, z_drum), bevel=0.006,
            mat_name="charcoal_cast", col=col, parent=frame_parent
        )

    # Front & rear transverse crossbar beams linking the two side fork arms
    for sy, btag in ((-1.0, "Back"), (1.0, "Front")):
        yb = y_rel + sy * 0.515
        C.make_box(
            f"Yoke_{tag}_CrossBeam_{btag}", size=(x_arm * 2.0 + 0.06, 0.095, 0.13),
            location=(0.0, yb, z_drum + 0.46), bevel=0.008,
            mat_name="const_yellow", col=col, parent=frame_parent
        )

        # Scraper bar assembly: steel mounting arms + transverse carrier + rubber wiper touching drum
        y_scr = y_rel + sy * (DRUM_R + 0.042)
        z_scr = z_drum + 0.06
        for sx, stag in ((-1.0, "L"), (1.0, "R")):
            C.make_beam(
                f"Scraper_{tag}_{btag}_Brkt_{stag}",
                (sx * (x_arm - 0.01), y_rel + sy * 0.42, z_drum + 0.18),
                (sx * (x_arm - 0.03), y_scr, z_scr),
                width=0.045, height=0.045, bevel=0.004,
                mat_name="dark_steel", col=col, parent=frame_parent
            )
        # Rigid steel scraper bar carrier spanning across drum width
        C.make_box(
            f"Scraper_{tag}_{btag}_Carrier", size=(DRUM_W + 0.12, 0.055, 0.048),
            location=(0.0, y_scr, z_scr), bevel=0.004,
            mat_name="charcoal_steel", col=col, parent=frame_parent
        )
        # Vulcanized rubber wiper blade angled directly against the steel drum surface
        C.make_box(
            f"Scraper_{tag}_{btag}_Blade", size=(DRUM_W + 0.01, 0.050, 0.020),
            location=(0.0, y_rel + sy * (DRUM_R + 0.012), z_scr - 0.014),
            rotation=(sy * math.radians(18.0), 0.0, 0.0), bevel=0.002,
            mat_name="rubber_track", col=col, parent=frame_parent
        )

    # Water spray bar pipe with 5 brass mist nozzles & feed hose (clearly visible above drum!)
    sy_spray = 1.0 if tag == "Front" else -1.0
    y_pipe = y_rel + sy_spray * 0.445
    z_pipe = z_drum + 0.340
    C.make_cylinder(
        f"SprayPipe_{tag}_Main", radius=0.018, depth=DRUM_W - 0.02, segments=16, axis="X",
        location=(0.0, y_pipe, z_pipe), mat_name="galvanized_steel", col=col, parent=frame_parent
    )
    # Mounting brackets from yoke side arms to spray pipe
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"SprayPipe_{tag}_Mount_{stag}",
            (sx * (x_arm - 0.01), y_rel + sy_spray * 0.48, z_drum + 0.34),
            (sx * (DRUM_W * 0.5 - 0.03), y_pipe, z_pipe),
            width=0.030, height=0.030, bevel=0.003,
            mat_name="dark_steel", col=col, parent=frame_parent
        )
    # 5 brass spray nozzles pointing directly at the steel drum crown
    for ni, nx in enumerate((-0.44, -0.22, 0.0, 0.22, 0.44), start=1):
        C.make_cylinder(
            f"SprayPipe_{tag}_Nozzle_{ni}", radius=0.014, r_top=0.009, depth=0.048,
            segments=12, axis="Z",
            location=(nx, y_pipe - sy_spray * 0.015, z_pipe - 0.025),
            rotation=(sy_spray * math.radians(32.0), 0.0, 0.0),
            mat_name="brass", col=col, parent=frame_parent
        )
    # Rubber water supply hose connecting spray bar into upper chassis water bulkhead
    C.make_tube_along_points(
        f"SprayPipe_{tag}_FeedHose",
        [
            (-0.32, y_pipe, z_pipe),
            (-0.34, y_pipe - sy_spray * 0.04, z_pipe + 0.14),
            (-0.30, y_rel + sy_spray * 0.25, z_drum + 0.54),
        ],
        radius=0.013, segments=10, samples=16, mat_name="hydraulic_hose",
        col=col, parent=frame_parent
    )


def build_front_assembly(root, col):
    """Build center articulation pivot, front frame, water tank, headlights, and `Drum_F`."""
    art_origin = Vector((0.0, 0.0, 0.68))
    art_piv = C.make_empty("Articulation_Pivot", location=art_origin, col=col, parent=root, size=0.22)

    # Massive center articulation kingpin housing & vertical steering pin
    C.make_cylinder(
        "Articulation_KingpinHousing", radius=0.115, depth=0.44, segments=24, axis="Z",
        location=(0.0, 0.0, 0.0), bevel=0.008,
        mat_name="charcoal_cast", col=col, parent=art_piv
    )
    C.make_cylinder(
        "Articulation_KingpinCap", radius=0.085, depth=0.50, segments=20, axis="Z",
        location=(0.0, 0.0, 0.0), bevel=0.006,
        mat_name="forged_steel", col=col, parent=art_piv
    )

    # Front clevis yoke plates gripping the center kingpin and extending forward into front frame
    for sz, ctag in ((-0.15, "Lower"), (0.15, "Upper")):
        C.make_box(
            f"Front_ArtClevis_{ctag}", size=(0.40, 0.56, 0.075),
            location=(0.0, 0.24, sz), bevel=0.008,
            mat_name="charcoal_steel", col=col, parent=art_piv
        )
    # Front hydraulic steering cylinder ear lugs
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Front_SteerEar_{stag}", size=(0.12, 0.14, 0.12),
            location=(sx * 0.34, 0.38, 0.02), bevel=0.005,
            mat_name="charcoal_steel", col=col, parent=art_piv
        )

    # Heavy yellow steel front main frame sitting cleanly above Drum_F
    frame_pts = [
        (0.32, 0.18),
        (1.76, 0.18),
        (1.78, 0.42),
        (1.66, 0.58),
        (0.46, 0.58),
        (0.32, 0.46),
    ]
    C.make_extruded_polygon_2d(
        "Front_MainFrame", frame_pts, depth=1.34, axis="X", bevel=0.015,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow", col=col, parent=art_piv
    )
    # Lower steel transition bridge joining front clevis to front frame underside
    C.make_box(
        "Front_FrameNeck", size=(0.82, 0.48, 0.36),
        location=(0.0, 0.48, 0.06), bevel=0.012,
        mat_name="charcoal_steel", col=col, parent=art_piv
    )
    # Front heavy rubber/steel bumper bar + warning stripes + twin headlights
    C.make_box(
        "Front_Bumper", size=(1.40, 0.10, 0.15),
        location=(0.0, 1.78, 0.28), bevel=0.010,
        mat_name="charcoal_cast", col=col, parent=art_piv
    )
    C.make_warning_plate(
        "Front_WarningStripe", width=0.92, height=0.095, thickness=0.012,
        facing="+Y", location=(0.0, 1.832, 0.28), mat_name="warning_red_white",
        col=col, parent=art_piv, u_scale=1.8, v_scale=1.0
    )
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Front_HeadlightHousing_{stag}", size=(0.15, 0.08, 0.095),
            location=(sx * 0.48, 1.75, 0.46), bevel=0.008,
            mat_name="charcoal_steel", col=col, parent=art_piv
        )
        C.make_box(
            f"Front_HeadlightLens_{stag}", size=(0.125, 0.02, 0.072),
            location=(sx * 0.48, 1.792, 0.46), mat_name="headlight_lens",
            col=col, parent=art_piv
        )

    # Pressurized black poly sprinkler water tank integrated on top of front frame
    tank_pts = [
        (0.68, 0.56),
        (1.62, 0.56),
        (1.54, 0.78),
        (0.76, 0.78),
    ]
    C.make_extruded_polygon_2d(
        "Front_WaterTank", tank_pts, depth=1.06, axis="X", bevel=0.022,
        location=(0.0, 0.0, 0.0), mat_name="black_plastic", col=col, parent=art_piv
    )
    C.make_cylinder(
        "Front_WaterTankCap", radius=0.055, depth=0.06, segments=18, axis="Z",
        location=(-0.34, 1.38, 0.80), bevel=0.005,
        mat_name="bauwagen_blue", col=col, parent=art_piv
    )
    # Protective yellow tank surround side rails
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Front_TankGuardRail_{stag}", size=(0.075, 0.96, 0.20),
            location=(sx * 0.59, 1.15, 0.64), bevel=0.010,
            mat_name="const_yellow", col=col, parent=art_piv
        )

    # Front drum yoke, scrapers, water spray pipe, and Drum_F pivot
    _build_drum_yoke_scrapers_and_spray("Front", Y_DRUM_F, art_piv, art_origin, col)
    drum_f = _build_compaction_drum("Drum_F", Y_DRUM_F, art_piv, art_origin, col)
    return art_piv, drum_f


def build_rear_and_operator_station(root, col):
    """Build rear chassis, steering cylinders, engine hood + radiator grille, ROPS + beacon, and controls."""
    # Rear articulation horizontal yoke beam gripping the center kingpin
    C.make_box(
        "Rear_ArtBridge", size=(0.36, 0.58, 0.22),
        location=(0.0, -0.24, 0.68), bevel=0.010,
        mat_name="charcoal_cast", col=col, parent=root
    )
    # Twin horizontal hydraulic steering cylinders linking Rear Frame <-> Front Frame across pivot
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Rear_SteerEar_{stag}", size=(0.12, 0.14, 0.12),
            location=(sx * 0.36, -0.44, 0.70), bevel=0.005,
            mat_name="charcoal_steel", col=col, parent=root
        )
        C.make_hydraulic_cylinder(
            f"Cyl_Steer_{stag}",
            (sx * 0.36, -0.44, 0.70),
            (sx * 0.34,  0.38, 0.70),
            barrel_r=0.036, rod_r=0.021, barrel_frac=0.56, clevis_r=0.028, clevis_w=0.052,
            barrel_mat="charcoal_steel", rod_mat="chrome", col=col, parent=root
        )
        # Articulation hydraulic crossover hoses
        C.make_tube_along_points(
            f"Articulation_HydHose_{stag}",
            [
                (sx * 0.18, -0.46, 0.86),
                (sx * 0.22, -0.14, 0.90),
                (sx * 0.22,  0.18, 0.90),
                (sx * 0.18,  0.48, 0.86),
            ],
            radius=0.015, segments=10, samples=18, mat_name="hydraulic_hose",
            col=col, parent=root
        )

    # Rear yellow main structural frame & cantilevered operator bridge deck
    rear_frame_pts = [
        (-1.76, 0.86),
        (-0.30, 0.86),
        (-0.30, 1.18),
        (-1.68, 1.24),
        (-1.78, 1.12),
    ]
    C.make_extruded_polygon_2d(
        "Rear_MainFrame", rear_frame_pts, depth=1.34, axis="X", bevel=0.015,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow", col=col, parent=root
    )
    # Rear lower neck bridging kingpin to main frame
    C.make_box(
        "Rear_FrameNeck", size=(0.82, 0.50, 0.36),
        location=(0.0, -0.48, 0.74), bevel=0.012,
        mat_name="charcoal_steel", col=col, parent=root
    )

    # Elevated Operator Floor Deck (cantilevered slightly forward over center joint!)
    C.make_box(
        "Operator_DeckBase", size=(1.28, 1.12, 0.12),
        location=(0.0, -0.26, 1.18), bevel=0.010,
        mat_name="charcoal_steel", col=col, parent=root
    )
    C.make_box(
        "Operator_DeckRubberMat", size=(1.14, 0.98, 0.025),
        location=(0.0, -0.24, 1.248), bevel=0.004,
        mat_name="rubber_track", col=col, parent=root
    )
    # Side operator entry steps & tubular grab handrails on both sides
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"Operator_StepStrutF_{stag}",
            (sx * 0.62, -0.02, 1.16), (sx * 0.62, -0.02, 0.66),
            width=0.04, height=0.04, mat_name="charcoal_steel", col=col, parent=root
        )
        C.make_beam(
            f"Operator_StepStrutR_{stag}",
            (sx * 0.62, -0.42, 1.16), (sx * 0.62, -0.42, 0.66),
            width=0.04, height=0.04, mat_name="charcoal_steel", col=col, parent=root
        )
        for sz, st_i in ((0.68, 1), (0.94, 2)):
            C.make_box(
                f"Operator_StepTread_{stag}_{st_i}", size=(0.14, 0.44, 0.032),
                location=(sx * 0.64, -0.22, sz), bevel=0.004,
                mat_name="dark_steel", col=col, parent=root
            )
        # Side hip safety rail / entry grab handle
        C.make_tube_along_points(
            f"Operator_GrabRail_{stag}",
            [
                (sx * 0.60, -0.58, 1.22),
                (sx * 0.62, -0.56, 1.62),
                (sx * 0.62, -0.18, 1.62),
                (sx * 0.60, -0.16, 1.22),
            ],
            radius=0.018, segments=12, samples=22, mat_name="charcoal_steel",
            col=col, parent=root, use_spline=False
        )

    # ================= SLOPED ENGINE HOOD & RADIATOR GRILLE =================
    # Narrowed cleanly to 1.02 m so ROPS_Leg & ROPS_RearBrace at X=+-0.58 bolt outside on deck!
    hood_pts = [
        (-1.74, 1.18),
        (-0.78, 1.18),
        (-0.78, 1.72),
        (-1.46, 1.70),
        (-1.72, 1.50),
    ]
    C.make_extruded_polygon_2d(
        "Engine_Hood", hood_pts, depth=1.02, axis="X", bevel=0.018,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow", col=col, parent=root
    )
    # Recessed dark charcoal rear radiator grille housing + 7 slanted radiator louver slats
    C.make_box(
        "Engine_RadiatorBack", size=(0.82, 0.08, 0.34),
        location=(0.0, -1.71, 1.36), rotation=(math.radians(-4.0), 0.0, 0.0),
        bevel=0.006, mat_name="charcoal_cast", col=col, parent=root
    )
    for gi in range(7):
        gz = 1.23 + gi * 0.043
        gy = -1.738 + gi * 0.003
        C.make_box(
            f"Engine_RadiatorSlat_{gi + 1}", size=(0.76, 0.055, 0.018),
            location=(0.0, gy, gz), rotation=(math.radians(-18.0), 0.0, 0.0),
            bevel=0.002, mat_name="dark_steel", col=col, parent=root
        )
    # Side engine intake ventilation louver grilles cleanly seated on X=+-0.51 hood flanks
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Engine_SideGrilleBack_{stag}", size=(0.03, 0.50, 0.24),
            location=(sx * 0.508, -1.26, 1.44), bevel=0.004,
            mat_name="charcoal_cast", col=col, parent=root
        )
        for li in range(5):
            C.make_box(
                f"Engine_SideLouver_{stag}_{li + 1}", size=(0.030, 0.44, 0.016),
                location=(sx * 0.520, -1.26, 1.35 + li * 0.044),
                rotation=(0.0, sx * math.radians(-24.0), 0.0), bevel=0.002,
                mat_name="charcoal_steel", col=col, parent=root
            )

    # Vertical exhaust stack rising from rear-right engine deck
    C.make_cylinder(
        "Exhaust_Flange", radius=0.054, depth=0.08, segments=18, axis="Z",
        location=(0.35, -1.16, 1.71), mat_name="charcoal_cast", col=col, parent=root
    )
    C.make_tube_along_points(
        "Exhaust_Pipe",
        [(0.35, -1.16, 1.71), (0.35, -1.16, 1.98), (0.35, -1.18, 2.12), (0.39, -1.26, 2.20)],
        radius=0.028, segments=16, samples=20, mat_name="exhaust_steel", col=col, parent=root
    )
    C.make_hollow_cylinder(
        "Exhaust_Shield", r_outer=0.046, r_inner=0.036, depth=0.26, segments=16, axis="Z",
        location=(0.35, -1.16, 1.88), mat_name="charcoal_steel", col=col, parent=root
    )

    # Rear bumper, red/white roadwork warning striping, and taillights
    C.make_box(
        "Rear_Bumper", size=(1.40, 0.10, 0.15),
        location=(0.0, -1.78, 0.96), bevel=0.010,
        mat_name="charcoal_cast", col=col, parent=root
    )
    C.make_warning_plate(
        "Rear_WarningStripe", width=0.92, height=0.095, thickness=0.012,
        facing="-Y", location=(0.0, -1.832, 0.96), mat_name="warning_red_white",
        col=col, parent=root, u_scale=1.8, v_scale=1.0
    )
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Rear_TailHousing_{stag}", size=(0.14, 0.06, 0.09),
            location=(sx * 0.54, -1.77, 1.12), bevel=0.006,
            mat_name="charcoal_steel", col=col, parent=root
        )
        C.make_box(
            f"Rear_TailRed_{stag}", size=(0.065, 0.02, 0.068),
            location=(sx * 0.51, -1.802, 1.12), mat_name="taillight_red", col=col, parent=root
        )
        C.make_box(
            f"Rear_TailAmber_{stag}", size=(0.055, 0.02, 0.068),
            location=(sx * 0.575, -1.802, 1.12), mat_name="taillight_amber", col=col, parent=root
        )

    # ================= HEAVY ROPS ROLLBAR & AMBER BEACON =================
    # Thick square-tube inverted-U ROPS bar bolted to rear chassis deck behind seat
    x_rops = 0.58
    y_rops = -0.82
    z_rops_top = 2.48
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        # Bolted base gusset plate on frame
        C.make_box(
            f"ROPS_BaseFlange_{stag}", size=(0.16, 0.24, 0.06),
            location=(sx * x_rops, y_rops, 1.24), bevel=0.006,
            mat_name="charcoal_cast", col=col, parent=root
        )
        # Main vertical ROPS leg (slight rearward rake for sporty authentic Hamm/Bomag look)
        C.make_beam(
            f"ROPS_Leg_{stag}",
            (sx * x_rops, y_rops, 1.24),
            (sx * (x_rops - 0.03), y_rops - 0.14, z_rops_top),
            width=0.092, height=0.092, bevel=0.010,
            mat_name="charcoal_steel", col=col, parent=root
        )
        # Rear diagonal bracing strut into rear frame
        C.make_beam(
            f"ROPS_RearBrace_{stag}",
            (sx * x_rops, y_rops - 0.42, 1.22),
            (sx * (x_rops - 0.015), y_rops - 0.07, 1.88),
            width=0.075, height=0.075, bevel=0.008,
            mat_name="charcoal_steel", col=col, parent=root
        )
    # Top horizontal ROPS crossbeam + corner weld gussets
    C.make_beam(
        "ROPS_TopCrossbeam",
        (-(x_rops - 0.01), y_rops - 0.14, z_rops_top - 0.02),
        ( (x_rops - 0.01), y_rops - 0.14, z_rops_top - 0.02),
        width=0.095, height=0.095, bevel=0.010,
        mat_name="charcoal_steel", col=col, parent=root
    )
    # Beacon pedestal plate + glowing amber rotating warning beacon on top of ROPS
    C.make_box(
        "ROPS_BeaconPlate", size=(0.16, 0.16, 0.024),
        location=(0.0, y_rops - 0.14, z_rops_top + 0.032), bevel=0.004,
        mat_name="charcoal_steel", col=col, parent=root
    )
    C.make_beacon("ROPS_Beacon", location=(0.0, y_rops - 0.14, z_rops_top + 0.040),
                  col=col, parent=root, scale=1.10)
    # Twin upper ROPS worklights facing forward (+Y)
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"ROPS_WorkLight_{stag}", size=(0.11, 0.08, 0.08),
            location=(sx * 0.40, y_rops - 0.08, z_rops_top - 0.02), bevel=0.006,
            mat_name="charcoal_steel", col=col, parent=root
        )
        C.make_box(
            f"ROPS_WorkLightLens_{stag}", size=(0.09, 0.02, 0.06),
            location=(sx * 0.40, y_rops - 0.038, z_rops_top - 0.02),
            mat_name="headlight_lens", col=col, parent=root
        )

    # ================= OPERATOR SEAT, STEERING WHEEL & CONTROL LEVER =================
    C.make_operator_seat("Operator_Seat", location=(0.0, -0.46, 1.24), col=col, parent=root, scale=0.92)

    # Sculpted front dashboard & tilted steering console pedestal
    dash_pts = [
        (-0.04, 1.24),
        ( 0.24, 1.24),
        ( 0.22, 1.66),
        ( 0.08, 1.80),
        (-0.10, 1.76),
        (-0.08, 1.48),
    ]
    C.make_extruded_polygon_2d(
        "Operator_DashConsole", dash_pts, depth=0.46, axis="X", bevel=0.016,
        location=(0.0, 0.0, 0.0), mat_name="charcoal_steel", col=col, parent=root
    )
    # Instrument gauge bezel + red emergency stop mushroom button
    C.make_box(
        "Operator_GaugePanel", size=(0.38, 0.14, 0.04),
        location=(0.0, 0.04, 1.78), rotation=(math.radians(24.0), 0.0, 0.0),
        bevel=0.006, mat_name="black_plastic", col=col, parent=root
    )
    C.make_cylinder(
        "Operator_EStopButton", radius=0.024, depth=0.035, segments=16, axis="Z",
        location=(0.15, 0.02, 1.80), bevel=0.004,
        mat_name="lever_red", col=col, parent=root
    )

    # Tilted steering column + 3-spoke rimmed steering wheel + spinner knob
    sw_tilt = math.radians(32.0)  # +X tilts +Z toward -Y (toward the operator!)
    sw_hub_loc = Vector((0.0, -0.07, 1.89))
    C.make_rod(
        "Operator_SteerColumn", (0.0, 0.04, 1.72), sw_hub_loc,
        radius=0.028, segments=16, mat_name="dark_steel", col=col, parent=root
    )
    # Steering wheel built in its tilted local frame via a parent Empty
    sw_piv = C.make_empty("Steering_Wheel_Pivot", location=sw_hub_loc,
                          rotation=(sw_tilt, 0.0, 0.0), col=col, parent=root, size=0.10)
    C.make_cylinder(
        "Operator_SteerHub", radius=0.048, depth=0.050, segments=20, axis="Z",
        location=(0.0, 0.0, 0.0), bevel=0.006, mat_name="black_plastic", col=col, parent=sw_piv
    )
    # Torus steering wheel rim
    sw_r = 0.165
    rim_pts = [
        (sw_r * math.cos(2.0 * math.pi * k / 28), sw_r * math.sin(2.0 * math.pi * k / 28), 0.015)
        for k in range(28)
    ]
    C.make_tube_along_points(
        "Operator_SteerRim", rim_pts, radius=0.016, segments=12, samples=28,
        closed=True, cap_ends=False, mat_name="black_plastic", col=col, parent=sw_piv,
        use_spline=False
    )
    # 3 spokes connecting hub to rim
    for si, ang_deg in enumerate((-30.0, 90.0, 210.0), start=1):
        a = math.radians(ang_deg)
        C.make_rod(
            f"Operator_SteerSpoke_{si}",
            (0.0, 0.0, 0.0), (sw_r * math.cos(a), sw_r * math.sin(a), 0.015),
            radius=0.011, segments=10, mat_name="dark_steel", col=col, parent=sw_piv
        )
    # Iconic road roller spinner knob on steering wheel rim
    C.make_cylinder(
        "Operator_SpinnerPost", radius=0.009, depth=0.036, segments=12, axis="Z",
        location=(-sw_r * 0.72, sw_r * 0.69, 0.032), mat_name="chrome", col=col, parent=sw_piv
    )
    C.make_cylinder(
        "Operator_SpinnerKnob", radius=0.024, r_top=0.020, depth=0.044, segments=16, axis="Z",
        location=(-sw_r * 0.72, sw_r * 0.69, 0.060), bevel=0.008,
        mat_name="black_plastic", col=col, parent=sw_piv
    )

    # Right-hand propulsion & vibration control lever console
    C.make_box(
        "Operator_LeverPedestal", size=(0.14, 0.34, 0.36),
        location=(0.35, -0.26, 1.42), bevel=0.012,
        mat_name="charcoal_steel", col=col, parent=root
    )
    C.make_box(
        "Operator_LeverQuadrant", size=(0.08, 0.24, 0.07),
        location=(0.35, -0.24, 1.62), bevel=0.008,
        mat_name="black_plastic", col=col, parent=root
    )
    # Chrome control lever arm + ergonomic T-handle grip + red vibration button
    C.make_rod(
        "Operator_ControlLeverShaft",
        (0.35, -0.24, 1.61), (0.35, -0.17, 1.84),
        radius=0.011, segments=12, mat_name="chrome", col=col, parent=root
    )
    C.make_cylinder(
        "Operator_ControlLeverGrip", radius=0.022, depth=0.115, segments=16, axis="X",
        location=(0.35, -0.165, 1.85), bevel=0.008,
        mat_name="black_plastic", col=col, parent=root
    )
    C.make_cylinder(
        "Operator_VibButton", radius=0.012, depth=0.024, segments=12, axis="Z",
        location=(0.38, -0.165, 1.872), mat_name="lever_red", col=col, parent=root
    )

    # Rear drum yoke, scrapers, water spray pipe, and Drum_R pivot
    _build_drum_yoke_scrapers_and_spray("Rear", Y_DRUM_R, root, (0.0, 0.0, 0.0), col)
    drum_r = _build_compaction_drum("Drum_R", Y_DRUM_R, root, (0.0, 0.0, 0.0), col)
    return drum_r


def build():
    """Assemble road_roller, audit BVH, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_model = C.get_or_create_collection("Road_Roller")
    root = C.make_empty("Road_Roller_Root", location=(0.0, 0.0, 0.0), col=col_model, size=0.25)

    build_front_assembly(root, col_model)
    build_rear_and_operator_station(root, col_model)

    floating, components, stats = C.run_world_space_bvh_audit("road_roller")
    if floating or len(components) > 1:
        raise RuntimeError(f"BVH audit failed for road_roller: {len(floating)} floating, {len(components)} islands")

    C.export_clean_glb("road_roller.glb")
    C.setup_studio(
        cam_loc=(-4.65, 4.35, 2.18),
        cam_tgt=(0.0, -0.05, 1.20),
        lens=36.0,
        floor_size=26.0,
        light_scale=1.0,
    )
    C.save_blend("road_roller.blend")
    return stats


if __name__ == "__main__":
    build()
