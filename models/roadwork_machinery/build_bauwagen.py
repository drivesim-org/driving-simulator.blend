# -*- coding: utf-8 -*-
"""
Procedural Blender 5.3 builder for `bauwagen` (classic German 1-axle wheeled
construction site trailer: ~4.2 m corrugated yellow/blue sheet-metal cabin
+ 1.3 m front A-frame drawbar with hitch ring & jockey wheel at Z=0).

Coordinate frame:
  +Y = forward (drawbar), -X = left, +Z = up, Z = 0.0 = ground

Hierarchy & named pivots:
  Bauwagen_Root (0, 0, 0)
   ├── Chassis, single axle, leaf springs, 2 pneumatic tires (Z=0), drawbar, hitch ring, jockey wheel (Z=0)
   ├── Corrugated yellow/blue cabin with real window & door openings, pitched corrugated roof, chimney flue
   ├── Shuttered side windows (left & right), red/white DIN 30710 roadwork warning striping, rear lights
   ├── Interior floor, walls, pine wooden table, benches, shelf
   ├── Fold-down rear metal steps reaching Z=0 with tubular handrails
   └── Door (hinged rear entrance door pivot with window, handle, hinges)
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


CABIN_W = 2.20        # X in [-1.10, +1.10]
CABIN_L = 4.20        # Y in [-2.10, +2.10]
Z_FLOOR = 0.720       # Cabin floor deck height above ground
Z_WAIST = 1.380       # Blue/yellow two-tone beltline height
Z_EAVE  = 2.720       # Wall top / roof eave height
Z_RIDGE = 3.040       # Pitched roof ridge apex height
TIRE_R  = 0.380       # Pneumatic tire outer radius (center Z=0.380 -> bottom Z=0.000)
Y_AXLE  = -0.150      # Slightly rear of center for realistic tongue weight


def _make_corrugated_wall_panel(name, span_u, height_v, thick=0.032, amp=0.014,
                                pitch=0.12, axis="X", facing_sign=1.0,
                                location=(0, 0, 0), rotation=(0, 0, 0),
                                mat_name="bauwagen_yellow", col=None, parent=None):
    """
    Create a genuine 3D vertically corrugated sheet-metal wall panel:
      axis="X": wall faces +/-X (normal along X), width along Y (=span_u), height along Z (=height_v).
      axis="Y": wall faces +/-Y (normal along Y), width along X (=span_u), height along Z (=height_v).
    Ribs run vertically along Z with smooth sinusoidal corrugation on the outer face.
    """
    n_ribs = max(4, int(round(span_u / pitch)) * 4)
    bm = bmesh.new()
    half_u = span_u * 0.5
    half_v = height_v * 0.5
    half_t = thick * 0.5

    outer_bot, outer_top, inner_bot, inner_top = [], [], [], []
    for i in range(n_ribs + 1):
        u = -half_u + span_u * (i / float(n_ribs))
        wave = amp * math.sin(2.0 * math.pi * (u + half_u) / pitch)
        d_out = facing_sign * (half_t + wave)
        d_in = -facing_sign * half_t
        if axis == "X":
            outer_bot.append(bm.verts.new((d_out, u, -half_v)))
            outer_top.append(bm.verts.new((d_out, u,  half_v)))
            inner_bot.append(bm.verts.new((d_in,  u, -half_v)))
            inner_top.append(bm.verts.new((d_in,  u,  half_v)))
        else:
            outer_bot.append(bm.verts.new((u, d_out, -half_v)))
            outer_top.append(bm.verts.new((u, d_out,  half_v)))
            inner_bot.append(bm.verts.new((u, d_in,  -half_v)))
            inner_top.append(bm.verts.new((u, d_in,   half_v)))

    for i in range(n_ribs):
        bm.faces.new((outer_bot[i], outer_bot[i + 1], outer_top[i + 1], outer_top[i]))
        bm.faces.new((inner_top[i], inner_top[i + 1], inner_bot[i + 1], inner_bot[i]))
        bm.faces.new((outer_top[i], outer_top[i + 1], inner_top[i + 1], inner_top[i]))
        bm.faces.new((inner_bot[i], inner_bot[i + 1], outer_bot[i + 1], outer_bot[i]))
    # End caps
    bm.faces.new((inner_bot[0], outer_bot[0], outer_top[0], inner_top[0]))
    bm.faces.new((outer_bot[-1], inner_bot[-1], inner_top[-1], outer_top[-1]))

    return C.create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                                smooth=True, edge_split_deg=48.0, location=location, rotation=rotation)


def _make_corrugated_roof_slope(name, side_sign, length_y, half_span_x, z_eave, z_ridge,
                                thick=0.026, amp=0.014, pitch=0.14,
                                mat_name="galvanized_steel", col=None, parent=None):
    """
    Create one half of the pitched corrugated roof (corrugations running down the slope,
    i.e., wave oscillates along Y length).
    """
    n_segs = max(8, int(round(length_y / pitch)) * 4)
    bm = bmesh.new()
    hy = length_y * 0.5
    p_eave = Vector((side_sign * half_span_x, 0.0, z_eave))
    p_ridge = Vector((0.0, 0.0, z_ridge))
    slope_vec = (p_eave - p_ridge).normalized()
    # Upward normal perpendicular to roof slope in XZ plane
    up_n = Vector((side_sign * (z_ridge - z_eave), 0.0, half_span_x)).normalized()

    e_top, r_top, e_bot, r_bot = [], [], [], []
    for i in range(n_segs + 1):
        y = -hy + length_y * (i / float(n_segs))
        wave = amp * math.sin(2.0 * math.pi * (y + hy) / pitch)
        off_top = up_n * (thick * 0.5 + wave)
        off_bot = -up_n * (thick * 0.5)
        pe = Vector((p_eave.x, y, p_eave.z))
        pr = Vector((p_ridge.x, y, p_ridge.z))
        e_top.append(bm.verts.new(pe + off_top))
        r_top.append(bm.verts.new(pr + off_top))
        e_bot.append(bm.verts.new(pe + off_bot))
        r_bot.append(bm.verts.new(pr + off_bot))

    for i in range(n_segs):
        bm.faces.new((e_top[i], e_top[i + 1], r_top[i + 1], r_top[i]))
        bm.faces.new((r_bot[i], r_bot[i + 1], e_bot[i + 1], e_bot[i]))
        bm.faces.new((e_bot[i], e_bot[i + 1], e_top[i + 1], e_top[i]))
        bm.faces.new((r_top[i], r_top[i + 1], r_bot[i + 1], r_bot[i]))
    bm.faces.new((e_bot[0], e_top[0], r_top[0], r_bot[0]))
    bm.faces.new((r_bot[-1], r_top[-1], e_top[-1], e_bot[-1]))

    return C.create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                                smooth=True, edge_split_deg=48.0)


def build_chassis_axle_and_drawbar(root, col):
    """Build steel chassis frame, single axle + 2 tires at Z=0, drawbar, hitch ring & jockey wheel at Z=0."""
    # Twin longitudinal C-channel steel main rails under cabin
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Chassis_Rail_{tag}", size=(0.095, CABIN_L + 0.04, 0.14),
                   location=(sx * 0.68, 0.0, Z_FLOOR - 0.09), bevel=0.006,
                   mat_name="charcoal_steel", col=col, parent=root)
    # 7 transverse steel floor crossmembers spanning full cabin width
    for ci, cy in enumerate((-2.06, -1.36, -0.68, 0.0, 0.68, 1.36, 2.06), start=1):
        C.make_box(f"Chassis_CrossMember_{ci}", size=(CABIN_W - 0.04, 0.085, 0.095),
                   location=(0.0, cy, Z_FLOOR - 0.055), bevel=0.004,
                   mat_name="charcoal_steel", col=col, parent=root)

    # Single heavy steel axle beam + leaf spring suspension + 2 pneumatic tires at Z=0
    C.make_box("Axle_MainBeam", size=(1.86, 0.09, 0.09),
               location=(0.0, Y_AXLE, TIRE_R), bevel=0.008,
               mat_name="charcoal_cast", col=col, parent=root)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        # Multi-leaf spring stack + front/rear chassis shackles
        C.make_box(f"Axle_LeafSpring_{tag}", size=(0.075, 0.92, 0.065),
                   location=(sx * 0.68, Y_AXLE, TIRE_R + 0.085), bevel=0.005,
                   mat_name="forged_steel", col=col, parent=root)
        C.make_box(f"Axle_SpringPad_{tag}", size=(0.12, 0.15, 0.12),
                   location=(sx * 0.68, Y_AXLE, TIRE_R + 0.05), bevel=0.005,
                   mat_name="charcoal_cast", col=col, parent=root)
        for sy, stag in ((-1.0, "R"), (1.0, "F")):
            C.make_box(f"Axle_Shackle_{tag}_{stag}", size=(0.10, 0.09, 0.19),
                       location=(sx * 0.68, Y_AXLE + sy * 0.44, TIRE_R + 0.165), bevel=0.004,
                       mat_name="dark_steel", col=col, parent=root)
        # Brake drum & stub axle spindle
        C.make_cylinder(f"Axle_BrakeDrum_{tag}", radius=0.165, depth=0.14, segments=24, axis="X",
                        location=(sx * 0.86, Y_AXLE, TIRE_R), bevel=0.006,
                        mat_name="charcoal_cast", col=col, parent=root)
        C.make_cylinder(f"Axle_Spindle_{tag}", radius=0.052, depth=0.36, segments=18, axis="X",
                        location=(sx * 0.94, Y_AXLE, TIRE_R),
                        mat_name="forged_steel", col=col, parent=root)
        # Pneumatic tire + steel rim + tread lugs (center Z=0.380, radius=0.380 -> bottom Z=0.000!)
        C.make_pneumatic_wheel(
            f"Wheel_{tag}", tire_r=TIRE_R, tire_w=0.225, rim_r=0.215,
            location=(sx * 1.005, Y_AXLE, TIRE_R), tread_blocks=28,
            col=col, parent=root, side_sign=sx
        )
        # Curved galvanized mudguard / fender arch over wheel
        arch_pts = []
        r_in_f, r_out_f = 0.435, 0.465
        for k in range(13):
            a = math.radians(15.0 + 150.0 * (k / 12.0))
            arch_pts.append((Y_AXLE + r_out_f * math.cos(a), TIRE_R + r_out_f * math.sin(a)))
        for k in range(12, -1, -1):
            a = math.radians(15.0 + 150.0 * (k / 12.0))
            arch_pts.append((Y_AXLE + r_in_f * math.cos(a), TIRE_R + r_in_f * math.sin(a)))
        C.make_extruded_polygon_2d(
            f"Chassis_Mudguard_{tag}", arch_pts, depth=0.26, axis="X", bevel=0.003,
            location=(sx * 1.01, 0.0, 0.0), mat_name="galvanized_steel", col=col, parent=root
        )
        # Mudguard mounting struts into chassis rail
        for sy, stag in ((-1.0, "R"), (1.0, "F")):
            C.make_beam(
                f"Chassis_MudguardStay_{tag}_{stag}",
                (sx * 0.72, Y_AXLE + sy * 0.40, Z_FLOOR - 0.10),
                (sx * 0.98, Y_AXLE + sy * 0.42, TIRE_R + 0.16),
                width=0.032, height=0.032, mat_name="dark_steel", col=col, parent=root
            )

    # Rear galvanized/charcoal bumper beam with trailer light clusters & red/white warning stripe
    C.make_box("Chassis_RearBumper", size=(CABIN_W + 0.02, 0.11, 0.14),
               location=(0.0, -2.14, 0.56), bevel=0.008,
               mat_name="charcoal_steel", col=col, parent=root)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        # Bumper mounting brackets down from main rails
        C.make_box(f"Chassis_BumperBrkt_{tag}", size=(0.09, 0.18, 0.18),
                   location=(sx * 0.68, -2.08, 0.61), bevel=0.004,
                   mat_name="charcoal_steel", col=col, parent=root)
        # Rear corner stabilizer drop-leg tubes extended cleanly to ground Z = 0.000
        C.make_box(f"Chassis_StabBracket_{tag}", size=(0.10, 0.10, 0.12),
                   location=(sx * 0.96, -1.96, 0.66), bevel=0.004,
                   mat_name="dark_steel", col=col, parent=root)
        C.make_cylinder(f"Chassis_StabLeg_{tag}", radius=0.026, depth=0.68, segments=14, axis="Z",
                        location=(sx * 0.96, -1.96, 0.35), mat_name="galvanized_steel", col=col, parent=root)
        C.make_box(f"Chassis_StabFoot_{tag}", size=(0.12, 0.12, 0.020),
                   location=(sx * 0.96, -1.96, 0.010), bevel=0.002,
                   mat_name="galvanized_steel", col=col, parent=root)
        # Rear trailer light housing (red brake/tail + amber turn indicator + triangular trailer reflector)
        C.make_box(f"Rear_LightBox_{tag}", size=(0.24, 0.055, 0.10),
                   location=(sx * 0.88, -2.19, 0.56), bevel=0.006,
                   mat_name="black_plastic", col=col, parent=root)
        C.make_box(f"Rear_LightRed_{tag}", size=(0.11, 0.020, 0.075),
                   location=(sx * 0.83, -2.218, 0.56), mat_name="taillight_red", col=col, parent=root)
        C.make_box(f"Rear_LightAmber_{tag}", size=(0.09, 0.020, 0.075),
                   location=(sx * 0.94, -2.218, 0.56), mat_name="taillight_amber", col=col, parent=root)
        # Triangular German trailer reflector on rear lower corner
        tri_pts = [(-0.07, -0.05), (0.07, -0.05), (0.0, 0.07)]
        C.make_extruded_polygon_2d(
            f"Rear_TriReflector_{tag}", tri_pts, depth=0.018, axis="Y", bevel=0.003,
            location=(sx * 0.64, -2.198, 0.56), mat_name="taillight_red", col=col, parent=root
        )

    # ================= FRONT A-FRAME DRAWBAR (1.3 m), HITCH RING & JOCKEY WHEEL (Z=0) =================
    # Twin converging heavy channel arms: Y = +2.02 -> +3.24 (+1.22 m + 0.15 m hitch ring = 1.37 m)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"Drawbar_Arm_{tag}",
            (sx * 0.68, 2.02, Z_FLOOR - 0.10),
            (sx * 0.075, 3.22, 0.54),
            width=0.075, height=0.11, bevel=0.006,
            mat_name="galvanized_steel", col=col, parent=root
        )
    # Transverse gusset plates reinforcing the A-frame
    C.make_box("Drawbar_CrossPlateMid", size=(0.64, 0.14, 0.09),
               location=(0.0, 2.74, 0.57), bevel=0.005,
               mat_name="galvanized_steel", col=col, parent=root)
    C.make_box("Drawbar_HeadBox", size=(0.20, 0.24, 0.12),
               location=(0.0, 3.22, 0.54), bevel=0.008,
               mat_name="dark_steel", col=col, parent=root)

    # Forged steel DIN towing hitch ring (Zugöse) at front tip Y = +3.35..+3.45
    C.make_cylinder("Drawbar_HitchShank", radius=0.032, depth=0.14, segments=16, axis="Y",
                    location=(0.0, 3.31, 0.54), mat_name="forged_steel", col=col, parent=root)
    ring_pts = [
        (0.056 * math.cos(2.0 * math.pi * k / 24), 3.41 + 0.056 * math.sin(2.0 * math.pi * k / 24), 0.54)
        for k in range(24)
    ]
    C.make_tube_along_points(
        "Drawbar_HitchRing", ring_pts, radius=0.020, segments=12, samples=24,
        closed=True, cap_ends=False, mat_name="forged_steel", col=col, parent=root,
        use_spline=False
    )

    # Overrun brake bellows + handbrake lever on top of drawbar head
    C.make_cylinder("Drawbar_BrakeBoot", radius=0.044, depth=0.15, segments=16, axis="Y",
                    location=(0.0, 3.16, 0.58), mat_name="rubber_track", col=col, parent=root)
    C.make_box("Drawbar_HandbrakeQuad", size=(0.035, 0.14, 0.11),
               location=(0.06, 3.06, 0.64), bevel=0.004,
               mat_name="dark_steel", col=col, parent=root)
    C.make_rod("Drawbar_HandbrakeLever", (0.06, 3.06, 0.64), (0.06, 2.86, 0.90),
               radius=0.011, segments=12, mat_name="galvanized_steel", col=col, parent=root)
    C.make_cylinder("Drawbar_HandbrakeGrip", radius=0.018, depth=0.11, segments=14, axis="Y",
                    location=(0.06, 2.85, 0.91), rotation=(math.radians(52.0), 0.0, 0.0),
                    bevel=0.005, mat_name="black_plastic", col=col, parent=root)

    # Vertical Jockey Wheel (Stützrad) clamped at Y = +2.74, wheel resting cleanly at Z = 0.000!
    jy = 2.74
    jw_r = 0.100  # Wheel radius 0.100 m -> center at Z = 0.100 -> bottom = 0.000!
    C.make_box("Jockey_ClampBracket", size=(0.13, 0.12, 0.15),
               location=(0.0, jy, 0.57), bevel=0.006,
               mat_name="dark_steel", col=col, parent=root)
    C.make_rod("Jockey_ClampHandle", (0.06, jy, 0.57), (0.16, jy + 0.03, 0.60),
               radius=0.009, segments=10, mat_name="galvanized_steel", col=col, parent=root)
    C.make_cylinder("Jockey_OuterTube", radius=0.030, depth=0.52, segments=18, axis="Z",
                    location=(0.0, jy, 0.60), mat_name="galvanized_steel", col=col, parent=root)
    C.make_cylinder("Jockey_InnerTube", radius=0.022, depth=0.38, segments=18, axis="Z",
                    location=(0.0, jy, 0.34), mat_name="chrome", col=col, parent=root)
    # Top winding crank arm + spinning grip
    C.make_rod("Jockey_CrankArm", (0.0, jy, 0.87), (0.12, jy, 0.89),
               radius=0.009, segments=10, mat_name="galvanized_steel", col=col, parent=root)
    C.make_cylinder("Jockey_CrankGrip", radius=0.014, depth=0.085, segments=12, axis="Z",
                    location=(0.12, jy, 0.93), bevel=0.004,
                    mat_name="black_plastic", col=col, parent=root)
    # Lower fork yoke + jockey tire touching Z = 0.000
    C.make_box("Jockey_ForkCrown", size=(0.095, 0.065, 0.030),
               location=(0.0, jy, 0.195), bevel=0.004,
               mat_name="galvanized_steel", col=col, parent=root)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Jockey_ForkLeg_{tag}", size=(0.016, 0.048, 0.12),
                   location=(sx * 0.042, jy - 0.01, 0.14), bevel=0.003,
                   mat_name="galvanized_steel", col=col, parent=root)
    C.make_cylinder("Jockey_WheelAxle", radius=0.012, depth=0.105, segments=12, axis="X",
                    location=(0.0, jy - 0.01, jw_r), mat_name="forged_steel", col=col, parent=root)
    C.make_cylinder("Jockey_WheelHub", radius=0.056, depth=0.055, segments=20, axis="X",
                    location=(0.0, jy - 0.01, jw_r), mat_name="rim_silver", col=col, parent=root)
    C.make_cylinder("Jockey_WheelTire", radius=jw_r, depth=0.052, segments=28, axis="X",
                    location=(0.0, jy - 0.01, jw_r), bevel=0.008,
                    mat_name="tire_rubber", col=col, parent=root)


def build_corrugated_cabin_and_roof(root, col):
    """Build two-tone corrugated yellow/blue sheet-metal cabin with real cutouts, pitched roof, and warning stripes."""
    hx = CABIN_W * 0.5   # 1.10
    hy = CABIN_L * 0.5   # 2.10
    wall_t = 0.055

    # Insulated wooden/steel cabin floor platform
    C.make_box("Cabin_FloorDeck", size=(CABIN_W, CABIN_L, 0.055),
               location=(0.0, 0.0, Z_FLOOR), bevel=0.005,
               mat_name="bauwagen_floor", col=col, parent=root)

    # Interior light cream wall liner panels (match exterior openings cleanly!)
    # Front interior wall (solid)
    C.make_box("Cabin_IntWall_Front", size=(CABIN_W - 0.08, 0.028, Z_EAVE - Z_FLOOR),
               location=(0.0, hy - 0.04, 0.5 * (Z_FLOOR + Z_EAVE)),
               mat_name="bauwagen_wall_interior", col=col, parent=root)

    # Helper to place two-tone (blue lower + yellow upper) corrugated exterior panels cleanly
    def add_two_tone_side_segment(prefix, x_face, facing_sign, y0, y1, z0, z1):
        span = y1 - y0
        yc = 0.5 * (y0 + y1)
        if z0 < Z_WAIST:
            zb1 = min(z1, Z_WAIST)
            _make_corrugated_wall_panel(
                f"{prefix}_Blue", span_u=span, height_v=(zb1 - z0), thick=0.036,
                amp=0.013, pitch=0.12, axis="X", facing_sign=facing_sign,
                location=(x_face, yc, 0.5 * (z0 + zb1)),
                mat_name="bauwagen_blue", col=col, parent=root
            )
        if z1 > Z_WAIST:
            zy0 = max(z0, Z_WAIST)
            _make_corrugated_wall_panel(
                f"{prefix}_Yellow", span_u=span, height_v=(z1 - zy0), thick=0.036,
                amp=0.013, pitch=0.12, axis="X", facing_sign=facing_sign,
                location=(x_face, yc, 0.5 * (zy0 + z1)),
                mat_name="bauwagen_yellow", col=col, parent=root
            )

    # Left (-X) and Right (+X) side walls with real window opening: Y in [-0.35, +0.85], Z in [1.54, 2.34]
    wy0, wy1 = -0.35, 0.85
    wz0, wz1 = 1.54, 2.34
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        xf = sx * (hx - 0.018)
        # Rear segment: Y in [-2.10, -0.35]
        add_two_tone_side_segment(f"Wall_{tag}_Rear", xf, sx, -hy, wy0, Z_FLOOR, Z_EAVE)
        # Front segment: Y in [+0.85, +2.10]
        add_two_tone_side_segment(f"Wall_{tag}_Front", xf, sx, wy1, hy, Z_FLOOR, Z_EAVE)
        # Below window: Y in [-0.35, +0.85], Z in [Z_FLOOR, wz0]
        add_two_tone_side_segment(f"Wall_{tag}_BelowWin", xf, sx, wy0, wy1, Z_FLOOR, wz0)
        # Above window: Y in [-0.35, +0.85], Z in [wz1, Z_EAVE]
        add_two_tone_side_segment(f"Wall_{tag}_AboveWin", xf, sx, wy0, wy1, wz1, Z_EAVE)

        # Interior liner backing around the window opening
        xi = sx * (hx - 0.048)
        C.make_box(f"Cabin_IntWall_{tag}_Rear", size=(0.026, wy0 - (-hy), Z_EAVE - Z_FLOOR),
                   location=(xi, 0.5 * (-hy + wy0), 0.5 * (Z_FLOOR + Z_EAVE)),
                   mat_name="bauwagen_wall_interior", col=col, parent=root)
        C.make_box(f"Cabin_IntWall_{tag}_Front", size=(0.026, hy - wy1, Z_EAVE - Z_FLOOR),
                   location=(xi, 0.5 * (wy1 + hy), 0.5 * (Z_FLOOR + Z_EAVE)),
                   mat_name="bauwagen_wall_interior", col=col, parent=root)
        C.make_box(f"Cabin_IntWall_{tag}_Below", size=(0.026, wy1 - wy0, wz0 - Z_FLOOR),
                   location=(xi, 0.5 * (wy0 + wy1), 0.5 * (Z_FLOOR + wz0)),
                   mat_name="bauwagen_wall_interior", col=col, parent=root)
        C.make_box(f"Cabin_IntWall_{tag}_Above", size=(0.026, wy1 - wy0, Z_EAVE - wz1),
                   location=(xi, 0.5 * (wy0 + wy1), 0.5 * (wz1 + Z_EAVE)),
                   mat_name="bauwagen_wall_interior", col=col, parent=root)

        # Horizontal waist molding trim bar + lower perimeter steel skirt covering floor deck edge
        C.make_box(f"Wall_{tag}_WaistTrim", size=(0.055, CABIN_L + 0.02, 0.045),
                   location=(sx * (hx + 0.004), 0.0, Z_WAIST), bevel=0.004,
                   mat_name="bauwagen_blue", col=col, parent=root)
        C.make_box(f"Wall_{tag}_BotSkirtTrim", size=(0.062, CABIN_L + 0.04, 0.072),
                   location=(sx * (hx - 0.004), 0.0, Z_FLOOR + 0.005), bevel=0.004,
                   mat_name="bauwagen_blue", col=col, parent=root)

        # Shuttered side window frame, muntin bars, clear glass, and hinged storm shutters
        w_w = wy1 - wy0
        w_h = wz1 - wz0
        wy_c = 0.5 * (wy0 + wy1)
        wz_c = 0.5 * (wz0 + wz1)
        # Perimeter blue steel window frame
        C.make_box(f"Window_{tag}_Sill", size=(0.095, w_w + 0.10, 0.050),
                   location=(sx * (hx - 0.01), wy_c, wz0 - 0.015), bevel=0.005,
                   mat_name="bauwagen_blue", col=col, parent=root)
        C.make_box(f"Window_{tag}_Header", size=(0.095, w_w + 0.10, 0.055),
                   location=(sx * (hx - 0.01), wy_c, wz1 + 0.018), bevel=0.005,
                   mat_name="bauwagen_blue", col=col, parent=root)
        C.make_box(f"Window_{tag}_JambRear", size=(0.085, 0.055, w_h + 0.04),
                   location=(sx * (hx - 0.015), wy0 - 0.015, wz_c), bevel=0.004,
                   mat_name="bauwagen_blue", col=col, parent=root)
        C.make_box(f"Window_{tag}_JambFront", size=(0.085, 0.055, w_h + 0.04),
                   location=(sx * (hx - 0.015), wy1 + 0.015, wz_c), bevel=0.004,
                   mat_name="bauwagen_blue", col=col, parent=root)
        # Center vertical mullion + horizontal glazing bar
        C.make_box(f"Window_{tag}_MullionV", size=(0.036, 0.034, w_h),
                   location=(sx * (hx - 0.025), wy_c, wz_c), mat_name="white_paint", col=col, parent=root)
        C.make_box(f"Window_{tag}_MullionH", size=(0.032, w_w, 0.026),
                   location=(sx * (hx - 0.025), wy_c, wz_c + 0.04), mat_name="white_paint", col=col, parent=root)
        # Clear window glass pane seated cleanly inside frame
        C.make_box(f"Window_{tag}_Glass", size=(0.012, w_w, w_h),
                   location=(sx * (hx - 0.028), wy_c, wz_c), mat_name="window_glass", col=col, parent=root)

        # Twin hinged corrugated metal storm shutters folded wide open against the wall
        sh_w = w_w * 0.50
        for sy_s, stag in ((-1.0, "Rear"), (1.0, "Front")):
            hinge_y = wy0 - 0.02 if sy_s < 0 else wy1 + 0.02
            # Left hero side folded open ~155 deg so interior bench & table shine clearly;
            # Right side slightly angled ~135 deg for natural lived-in character
            open_deg = 158.0 if sx < 0 else 135.0
            # Hinge pins bridging jamb to shutter edge
            for hz in (wz0 + 0.16, wz1 - 0.16):
                C.make_cylinder(f"Shutter_{tag}_{stag}_Hinge_{int(hz*100)}", radius=0.014, depth=0.065,
                                segments=12, axis="Z",
                                location=(sx * (hx + 0.028), hinge_y, hz),
                                mat_name="galvanized_steel", col=col, parent=root)
            # Shutter rotated outward around vertical Z axis at hinge_y
            # Closed direction points along -sy_s * Y; rotating outward swings around X=sx*(hx+0.03)
            ang = math.radians(180.0 - open_deg)  # small angle away from cabin wall
            # Center of shutter extends outward along +sy_s * Y from hinge_y, slightly off wall by sin(ang)
            sh_cx = sx * (hx + 0.034 + (sh_w * 0.5) * math.sin(ang))
            sh_cy = hinge_y + sy_s * (sh_w * 0.5) * math.cos(ang)
            rot_z = -sx * sy_s * ang
            _make_corrugated_wall_panel(
                f"Shutter_{tag}_{stag}_Leaf", span_u=sh_w, height_v=w_h + 0.02, thick=0.026,
                amp=0.009, pitch=0.10, axis="X", facing_sign=sx,
                location=(sh_cx, sh_cy, wz_c), rotation=(0.0, 0.0, rot_z),
                mat_name="bauwagen_blue", col=col, parent=root
            )
            # Galvanized horizontal reinforcing strap across shutter leaf
            C.make_box(
                f"Shutter_{tag}_{stag}_Strap", size=(0.038, sh_w + 0.02, 0.048),
                location=(sh_cx, sh_cy, wz_c), rotation=(0.0, 0.0, rot_z), bevel=0.003,
                mat_name="galvanized_steel", col=col, parent=root
            )

    # Front wall (+Y = +2.10): full width, two-tone blue/yellow corrugated
    _make_corrugated_wall_panel(
        "Wall_Front_Blue", span_u=CABIN_W, height_v=(Z_WAIST - Z_FLOOR), thick=0.038,
        amp=0.013, pitch=0.12, axis="Y", facing_sign=1.0,
        location=(0.0, hy - 0.018, 0.5 * (Z_FLOOR + Z_WAIST)),
        mat_name="bauwagen_blue", col=col, parent=root
    )
    _make_corrugated_wall_panel(
        "Wall_Front_Yellow", span_u=CABIN_W, height_v=(Z_EAVE - Z_WAIST), thick=0.038,
        amp=0.013, pitch=0.12, axis="Y", facing_sign=1.0,
        location=(0.0, hy - 0.018, 0.5 * (Z_WAIST + Z_EAVE)),
        mat_name="bauwagen_yellow", col=col, parent=root
    )
    C.make_box("Wall_Front_WaistTrim", size=(CABIN_W + 0.04, 0.055, 0.045),
               location=(0.0, hy + 0.004, Z_WAIST), bevel=0.004,
               mat_name="bauwagen_blue", col=col, parent=root)
    C.make_box("Wall_Front_BotSkirtTrim", size=(CABIN_W + 0.04, 0.062, 0.072),
               location=(0.0, hy - 0.004, Z_FLOOR + 0.005), bevel=0.004,
               mat_name="bauwagen_blue", col=col, parent=root)

    # Rear wall (-Y = -2.10) with REAL centered entrance door cutout: X in [-0.44, +0.44], Z in [0.74, 2.54]
    dx0, dx1 = -0.44, 0.44
    dz1 = 2.54
    for sx, tag, x_a, x_b in ((-1.0, "L", -hx, dx0), (1.0, "R", dx1, hx)):
        span_x = x_b - x_a
        xc = 0.5 * (x_a + x_b)
        _make_corrugated_wall_panel(
            f"Wall_Rear_{tag}_Blue", span_u=span_x, height_v=(Z_WAIST - Z_FLOOR), thick=0.038,
            amp=0.013, pitch=0.12, axis="Y", facing_sign=-1.0,
            location=(xc, -hy + 0.018, 0.5 * (Z_FLOOR + Z_WAIST)),
            mat_name="bauwagen_blue", col=col, parent=root
        )
        _make_corrugated_wall_panel(
            f"Wall_Rear_{tag}_Yellow", span_u=span_x, height_v=(Z_EAVE - Z_WAIST), thick=0.038,
            amp=0.013, pitch=0.12, axis="Y", facing_sign=-1.0,
            location=(xc, -hy + 0.018, 0.5 * (Z_WAIST + Z_EAVE)),
            mat_name="bauwagen_yellow", col=col, parent=root
        )
        C.make_box(f"Cabin_IntWall_Rear_{tag}", size=(span_x, 0.026, Z_EAVE - Z_FLOOR),
                   location=(xc, -hy + 0.048, 0.5 * (Z_FLOOR + Z_EAVE)),
                   mat_name="bauwagen_wall_interior", col=col, parent=root)
        C.make_box(f"Wall_Rear_{tag}_WaistTrim", size=(span_x + 0.02, 0.055, 0.045),
                   location=(xc, -hy - 0.004, Z_WAIST), bevel=0.004,
                   mat_name="bauwagen_blue", col=col, parent=root)
        C.make_box(f"Wall_Rear_{tag}_BotSkirtTrim", size=(span_x + 0.04, 0.062, 0.072),
                   location=(xc, -hy + 0.004, Z_FLOOR + 0.005), bevel=0.004,
                   mat_name="bauwagen_blue", col=col, parent=root)
    # Transom header wall panel above rear door
    _make_corrugated_wall_panel(
        "Wall_Rear_AboveDoor", span_u=(dx1 - dx0), height_v=(Z_EAVE - dz1), thick=0.038,
        amp=0.013, pitch=0.12, axis="Y", facing_sign=-1.0,
        location=(0.0, -hy + 0.018, 0.5 * (dz1 + Z_EAVE)),
        mat_name="bauwagen_yellow", col=col, parent=root
    )

    # 4 vertical structural corner angle-iron trims
    for sx, tx in ((-1.0, "L"), (1.0, "R")):
        for sy, ty in ((-1.0, "R"), (1.0, "F")):
            C.make_box(f"Cabin_CornerTrim_{tx}{ty}", size=(0.08, 0.08, Z_EAVE - Z_FLOOR + 0.04),
                       location=(sx * (hx - 0.01), sy * (hy - 0.01), 0.5 * (Z_FLOOR + Z_EAVE)),
                       bevel=0.006, mat_name="bauwagen_blue", col=col, parent=root)

    # Front & rear triangular gable infill panels closing under pitched roof
    gable_pts = [(-hx, Z_EAVE - 0.02), (hx, Z_EAVE - 0.02), (0.0, Z_RIDGE)]
    for sy, tag in ((-1.0, "Rear"), (1.0, "Front")):
        C.make_extruded_polygon_2d(
            f"Cabin_Gable_{tag}", gable_pts, depth=0.055, axis="Y", bevel=0.003,
            location=(0.0, sy * (hy - 0.02), 0.0), mat_name="bauwagen_yellow", col=col, parent=root
        )

    # Pitched Corrugated Galvanized Steel Roof + Ridge Cap + Eaves Gutters + Heater Flue
    roof_len = CABIN_L + 0.24  # 0.12 m front/rear eaves overhang
    roof_half_w = hx + 0.10    # 0.10 m side eaves overhang
    _make_corrugated_roof_slope("Roof_Slope_L", -1.0, roof_len, roof_half_w, Z_EAVE - 0.03, Z_RIDGE,
                                mat_name="galvanized_steel", col=col, parent=root)
    _make_corrugated_roof_slope("Roof_Slope_R",  1.0, roof_len, roof_half_w, Z_EAVE - 0.03, Z_RIDGE,
                                mat_name="galvanized_steel", col=col, parent=root)
    C.make_box("Roof_RidgeCap", size=(0.14, roof_len + 0.02, 0.055),
               location=(0.0, 0.0, Z_RIDGE + 0.015), bevel=0.008,
               mat_name="galvanized_steel", col=col, parent=root)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Roof_Fascia_{tag}", size=(0.055, roof_len, 0.075),
                   location=(sx * (roof_half_w - 0.01), 0.0, Z_EAVE - 0.04), bevel=0.005,
                   mat_name="bauwagen_blue", col=col, parent=root)
        C.make_cylinder(f"Roof_Gutter_{tag}", radius=0.032, depth=roof_len + 0.02, segments=14, axis="Y",
                        location=(sx * (roof_half_w + 0.025), 0.0, Z_EAVE - 0.055),
                        mat_name="galvanized_steel", col=col, parent=root)
    # Classic Bauwagen heater chimney flue with rain cap on front-right roof slope
    C.make_cylinder("Roof_ChimneyFlue", radius=0.052, depth=0.52, segments=18, axis="Z",
                    location=(0.56, 1.32, Z_EAVE + 0.36), mat_name="galvanized_steel", col=col, parent=root)
    C.make_cylinder("Roof_ChimneyCap", radius=0.105, r_top=0.018, depth=0.075, segments=18, axis="Z",
                    location=(0.56, 1.32, Z_EAVE + 0.65), mat_name="galvanized_steel", col=col, parent=root)
    for ci in range(3):
        a = 2.0 * math.pi * ci / 3.0
        C.make_rod(
            f"Roof_ChimneyCapStay_{ci + 1}",
            (0.56 + 0.048 * math.cos(a), 1.32 + 0.048 * math.sin(a), Z_EAVE + 0.56),
            (0.56 + 0.075 * math.cos(a), 1.32 + 0.075 * math.sin(a), Z_EAVE + 0.63),
            radius=0.006, segments=8, mat_name="galvanized_steel", col=col, parent=root
        )

    # ================= RED/WHITE DIN 30710 ROADWORK WARNING STRIPING =================
    # Prominent vertical/horizontal DIN corner warning marker panels on front & rear faces!
    for sx, tx in ((-1.0, "L"), (1.0, "R")):
        # Front corner red/white warning plates (+Y face, crisp 45 deg DIN 30710 stripes)
        C.make_warning_plate(
            f"Warning_FrontCorner_{tx}", width=0.28, height=0.58, thickness=0.018,
            facing="+Y", location=(sx * (hx - 0.18), hy + 0.022, 1.08),
            mat_name="warning_red_white", col=col, parent=root, u_scale=0.35, v_scale=2.2
        )
        # Rear corner red/white warning plates (-Y face)
        C.make_warning_plate(
            f"Warning_RearCorner_{tx}", width=0.28, height=0.58, thickness=0.018,
            facing="-Y", location=(sx * (hx - 0.18), -hy - 0.022, 1.08),
            mat_name="warning_red_white", col=col, parent=root, u_scale=0.35, v_scale=2.2
        )
        # Side corner horizontal warning marker strips near front & rear skirts
        for sy, ty in ((-1.0, "Rear"), (1.0, "Front")):
            C.make_warning_plate(
                f"Warning_Side_{tx}_{ty}", width=0.42, height=0.14, thickness=0.018,
                facing="+X" if sx > 0 else "-X",
                location=(sx * (hx + 0.022), sy * (hy - 0.28), 0.90),
                mat_name="warning_red_white", col=col, parent=root, u_scale=1.2, v_scale=1.0
            )
    # Full-width horizontal red/white bumper stripe along rear bumper
    C.make_warning_plate(
        "Warning_RearBumper", width=1.08, height=0.10, thickness=0.014,
        facing="-Y", location=(0.0, -2.198, 0.56),
        mat_name="warning_red_white", col=col, parent=root, u_scale=2.0, v_scale=1.0
    )


def build_door_and_steps(root, col):
    """Build hinged rear entrance door (`Door` pivot) and fold-down metal steps reaching Z=0."""
    hy = CABIN_L * 0.5
    dx0, dx1 = -0.44, 0.44
    dz0, dz1 = Z_FLOOR + 0.02, 2.54
    dw = dx1 - dx0   # 0.88 m
    dh = dz1 - dz0   # 1.80 m

    # Fixed steel door frame jambs + header + sill welded into rear wall
    C.make_box("DoorFrame_JambL", size=(0.065, 0.095, dh + 0.04),
               location=(dx0 - 0.02, -hy, 0.5 * (dz0 + dz1)), bevel=0.004,
               mat_name="bauwagen_blue", col=col, parent=root)
    C.make_box("DoorFrame_JambR", size=(0.065, 0.095, dh + 0.04),
               location=(dx1 + 0.02, -hy, 0.5 * (dz0 + dz1)), bevel=0.004,
               mat_name="bauwagen_blue", col=col, parent=root)
    C.make_box("DoorFrame_Header", size=(dw + 0.14, 0.095, 0.065),
               location=(0.0, -hy, dz1 + 0.02), bevel=0.004,
               mat_name="bauwagen_blue", col=col, parent=root)
    C.make_box("DoorFrame_Sill", size=(dw + 0.14, 0.12, 0.045),
               location=(0.0, -hy - 0.01, Z_FLOOR + 0.01), bevel=0.004,
               mat_name="galvanized_steel", col=col, parent=root)

    # Named Empty pivot `Door` on the left vertical hinge line
    door_piv = C.make_empty("Door", location=(dx0, -hy - 0.02, 0.5 * (dz0 + dz1)),
                            col=col, parent=root, size=0.18)
    # Hinges linking jamb to Door leaf
    for hz in (-0.62, 0.0, 0.62):
        C.make_cylinder(f"Door_Hinge_{int((hz+1)*100)}", radius=0.016, depth=0.075, segments=12, axis="Z",
                        location=(-0.005, -0.012, hz), mat_name="galvanized_steel", col=col, parent=door_piv)

    # Door structural perimeter rails (with upper glazed window opening!)
    # Local X in [0, dw], local Z in [-dh/2, +dh/2]
    xc = dw * 0.5
    # Lower blue panel: Z in [-0.90, -0.25]
    _make_corrugated_wall_panel(
        "Door_LowerPanel_Blue", span_u=dw - 0.04, height_v=0.66, thick=0.036,
        amp=0.008, pitch=0.10, axis="Y", facing_sign=-1.0,
        location=(xc, 0.0, -0.57), mat_name="bauwagen_blue", col=col, parent=door_piv
    )
    # Mid yellow panel: Z in [-0.25, +0.18]
    _make_corrugated_wall_panel(
        "Door_MidPanel_Yellow", span_u=dw - 0.04, height_v=0.44, thick=0.036,
        amp=0.008, pitch=0.10, axis="Y", facing_sign=-1.0,
        location=(xc, 0.0, -0.03), mat_name="bauwagen_yellow", col=col, parent=door_piv
    )
    # Door steel perimeter frame & upper window surround
    C.make_box("Door_StileL", size=(0.11, 0.052, dh), location=(0.055, 0.0, 0.0),
               bevel=0.004, mat_name="bauwagen_blue", col=col, parent=door_piv)
    C.make_box("Door_StileR", size=(0.11, 0.052, dh), location=(dw - 0.055, 0.0, 0.0),
               bevel=0.004, mat_name="bauwagen_blue", col=col, parent=door_piv)
    C.make_box("Door_TopRail", size=(dw, 0.052, 0.14), location=(xc, 0.0, dh * 0.5 - 0.07),
               bevel=0.004, mat_name="bauwagen_blue", col=col, parent=door_piv)
    C.make_box("Door_BotRail", size=(dw, 0.052, 0.08), location=(xc, 0.0, -dh * 0.5 + 0.04),
               bevel=0.004, mat_name="bauwagen_blue", col=col, parent=door_piv)
    C.make_box("Door_MidRail", size=(dw, 0.052, 0.065), location=(xc, 0.0, 0.18),
               bevel=0.004, mat_name="bauwagen_blue", col=col, parent=door_piv)
    C.make_box("Door_WaistTrim", size=(dw - 0.02, 0.056, 0.044), location=(xc, -0.004, -0.25),
               bevel=0.004, mat_name="bauwagen_blue", col=col, parent=door_piv)
    # Upper door glass window pane
    C.make_box("Door_WindowGlass", size=(dw - 0.18, 0.012, 0.58),
               location=(xc, 0.0, 0.49), mat_name="window_glass", col=col, parent=door_piv)
    # Exterior & interior metal lever handle + escutcheon lock plate
    C.make_box("Door_LockPlate", size=(0.055, 0.066, 0.18),
               location=(dw - 0.075, -0.006, -0.08), bevel=0.004,
               mat_name="galvanized_steel", col=col, parent=door_piv)
    C.make_cylinder("Door_HandleSpindle", radius=0.010, depth=0.12, segments=12, axis="Y",
                    location=(dw - 0.075, -0.01, -0.05), mat_name="chrome", col=col, parent=door_piv)
    C.make_cylinder("Door_HandleLeverOut", radius=0.011, depth=0.13, segments=12, axis="X",
                    location=(dw - 0.13, -0.062, -0.05), bevel=0.004,
                    mat_name="chrome", col=col, parent=door_piv)
    C.make_cylinder("Door_HandleLeverIn", radius=0.011, depth=0.13, segments=12, axis="X",
                    location=(dw - 0.13,  0.045, -0.05), bevel=0.004,
                    mat_name="chrome", col=col, parent=door_piv)

    # ================= FOLD-DOWN METAL ENTRANCE STEPS REACHING Z = 0.000 =================
    step_w = 0.86
    # Twin angled steel stair stringers from rear sill (-2.12, 0.70) straight down to ground footpads (-2.68, 0.00)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        # Hinge mount clevis under rear sill
        C.make_box(f"Steps_HingeMount_{tag}", size=(0.065, 0.12, 0.10),
                   location=(sx * 0.44, -2.14, 0.68), bevel=0.004,
                   mat_name="charcoal_steel", col=col, parent=root)
        # Sloped side stringer channel (stops cleanly inside footpad above Z=0.000)
        C.make_beam(
            f"Steps_Stringer_{tag}",
            (sx * 0.44, -2.14, 0.69), (sx * 0.44, -2.66, 0.048),
            width=0.036, height=0.082, bevel=0.004,
            mat_name="galvanized_steel", col=col, parent=root
        )
        # Flat steel footpad resting cleanly at Z = 0.000!
        C.make_box(
            f"Steps_FootPad_{tag}", size=(0.090, 0.16, 0.026),
            location=(sx * 0.44, -2.67, 0.013), bevel=0.002,
            mat_name="galvanized_steel", col=col, parent=root
        )
        # Tubular handrail ascending from bottom step up into rear wall grab bracket
        C.make_tube_along_points(
            f"Steps_Handrail_{tag}",
            [
                (sx * 0.46, -2.62, 0.16),
                (sx * 0.46, -2.62, 0.92),
                (sx * 0.46, -2.18, 1.44),
                (sx * 0.48, -2.09, 1.44),
            ],
            radius=0.016, segments=12, samples=22, mat_name="galvanized_steel",
            col=col, parent=root, use_spline=False
        )
        # Mid handrail support post
        C.make_rod(
            f"Steps_HandrailMidPost_{tag}",
            (sx * 0.44, -2.40, 0.36), (sx * 0.46, -2.40, 1.18),
            radius=0.013, segments=10, mat_name="galvanized_steel", col=col, parent=root
        )

    # 3 wide metal stair treads with anti-slip ribs
    for ti, (ty, tz) in enumerate(((-2.58, 0.18), (-2.42, 0.36), (-2.26, 0.54)), start=1):
        C.make_box(f"Steps_Tread_{ti}", size=(step_w, 0.21, 0.032),
                   location=(0.0, ty, tz), bevel=0.003,
                   mat_name="galvanized_steel", col=col, parent=root)
        # Front nosing lip
        C.make_box(f"Steps_Nosing_{ti}", size=(step_w, 0.025, 0.042),
                   location=(0.0, ty - 0.10, tz - 0.008), bevel=0.002,
                   mat_name="charcoal_steel", col=col, parent=root)

    return door_piv


def build_interior_furniture(root, col):
    """Build warm pine wooden table, benches, and wall shelf firmly bolted inside the Bauwagen."""
    zf = Z_FLOOR + 0.025  # Floor surface = 0.745 m

    # Heavy German site-trailer pine wooden table (centered right beside the open-shuttered windows!)
    tb_x, tb_y = 0.10, 0.30
    tb_w, tb_l = 0.82, 1.42
    tb_top_z = zf + 0.76  # 1.505 m — clearly visible through windows!
    C.make_box("Interior_TableTop", size=(tb_w, tb_l, 0.045),
               location=(tb_x, tb_y, tb_top_z), bevel=0.006,
               mat_name="wood_pine", col=col, parent=root, box_uv_scale=0.8)
    # Steel apron frame + 4 steel legs welded to floor
    C.make_box("Interior_TableApron", size=(tb_w - 0.12, tb_l - 0.14, 0.055),
               location=(tb_x, tb_y, tb_top_z - 0.045),
               mat_name="charcoal_steel", col=col, parent=root)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx = tb_x + sx * (tb_w * 0.5 - 0.07)
            ly = tb_y + sy * (tb_l * 0.5 - 0.08)
            C.make_box(f"Interior_TableLeg_{int(sx)}_{int(sy)}", size=(0.045, 0.045, 0.76),
                       location=(lx, ly, zf + 0.37), mat_name="charcoal_steel", col=col, parent=root)

    # Twin long wooden benches flanking left & right walls (storage-box base + pine plank seat + backrest)
    for sx, tag, bx, by, bl in (
        (-1.0, "L", -0.82, 0.30, 1.80),
        ( 1.0, "R",  0.84, 0.30, 1.60),
    ):
        seat_z = zf + 0.45
        # Steel bench legs bolted to floor
        for ly in (by - bl * 0.40, by, by + bl * 0.40):
            C.make_box(f"Interior_BenchLeg_{tag}_{int((ly+2)*10)}", size=(0.36, 0.048, 0.45),
                       location=(bx, ly, zf + 0.22), mat_name="charcoal_steel", col=col, parent=root)
        # Warm pine bench seat plank
        C.make_box(f"Interior_BenchSeat_{tag}", size=(0.40, bl, 0.042),
                   location=(bx, by, seat_z), bevel=0.005,
                   mat_name="wood_pine", col=col, parent=root, box_uv_scale=0.8)
        # Bench backrest plank mounted along cabin wall posts
        C.make_box(f"Interior_BenchBack_{tag}", size=(0.036, bl, 0.24),
                   location=(bx + sx * 0.18, by, seat_z + 0.26), bevel=0.004,
                   mat_name="wood_pine", col=col, parent=root, box_uv_scale=0.8)
        for ly in (by - bl * 0.40, by + bl * 0.40):
            C.make_box(f"Interior_BenchPost_{tag}_{int((ly+2)*10)}", size=(0.040, 0.040, 0.38),
                       location=(bx + sx * 0.18, ly, seat_z + 0.17),
                       mat_name="charcoal_steel", col=col, parent=root)

    # Front interior wooden storage bench / locker chest & overhead shelf along front wall (+Y)
    C.make_box("Interior_FrontChest", size=(1.96, 0.44, 0.46),
               location=(0.0, 1.80, zf + 0.225), bevel=0.006,
               mat_name="wood_pine", col=col, parent=root, box_uv_scale=0.7)
    C.make_box("Interior_FrontShelf", size=(1.92, 0.32, 0.036),
               location=(0.0, 1.88, zf + 1.48), bevel=0.004,
               mat_name="wood_pine", col=col, parent=root, box_uv_scale=0.8)
    for sx, tag in ((-0.75, "L"), (0.0, "C"), (0.75, "R")):
        C.make_box(f"Interior_ShelfBrkt_{tag}", size=(0.032, 0.26, 0.16),
                   location=(sx, 1.91, zf + 1.39), mat_name="charcoal_steel", col=col, parent=root)


def build():
    """Assemble bauwagen, audit BVH, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_model = C.get_or_create_collection("Bauwagen")
    root = C.make_empty("Bauwagen_Root", location=(0.0, 0.0, 0.0), col=col_model, size=0.28)

    build_chassis_axle_and_drawbar(root, col_model)
    build_corrugated_cabin_and_roof(root, col_model)
    build_door_and_steps(root, col_model)
    build_interior_furniture(root, col_model)

    floating, components, stats = C.run_world_space_bvh_audit("bauwagen")
    if floating or len(components) > 1:
        raise RuntimeError(f"BVH audit failed for bauwagen: {len(floating)} floating, {len(components)} islands")

    C.export_clean_glb("bauwagen.glb")
    C.setup_studio(
        cam_loc=(-6.4, 5.4, 2.75),
        cam_tgt=(0.0, 0.25, 1.38),
        lens=36.0,
        floor_size=34.0,
        light_scale=1.35,
    )
    C.save_blend("bauwagen.blend")
    return stats


if __name__ == "__main__":
    build()
