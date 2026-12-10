# -*- coding: utf-8 -*-
"""
Procedural Blender 5.3 builder for `mini_excavator` (~3.5 t German construction
mini-excavator in construction yellow #E6A817 and charcoal #282C30).

Coordinate frame:
  +Y = forward, -X = left, +Z = up, Z = 0.0 = ground

Hierarchy & named articulation pivots:
  Mini_Excavator_Root (0, 0, 0)
   ├── Undercarriage (rubber tracks w/ grouser lugs, sprockets, idlers, rollers, dozer blade at Z=0)
   └── Turret (slewing upper house, counterweight, engine bay, louvers, exhaust, ROPS glass cab)
        └── Boom (curved gooseneck box boom + boom cylinder + arm cylinder + hoses)
             └── Arm (dipper stick + bucket cylinder + H-link + tipping link + hoses)
                  └── Bucket (heavy digging bucket w/ 4 forged steel digging teeth)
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


def _build_track_loop_profile(y_rear, y_front, z_center, r_inner, thickness, width, n_arc=18):
    """
    Create a continuous closed rubber track belt wrapping around rear sprocket
    and front idler with exact outer surface radius = r_inner + thickness.
    Returns (belt_bm, sample_points_with_normals) where each sample is (y, z, ny, nz).
    """
    r_out = r_inner + thickness
    # Perimeter points (y, z, ny, nz) going CCW in YZ plane
    pts_in = []
    pts_out = []
    # Front semicircle: angle from -pi/2 (bottom) to +pi/2 (top)
    for i in range(n_arc + 1):
        a = -math.pi * 0.5 + math.pi * (i / n_arc)
        ny, nz = math.cos(a), math.sin(a)
        pts_in.append((y_front + r_inner * ny, z_center + r_inner * nz))
        pts_out.append((y_front + r_out * ny, z_center + r_out * nz))
    # Rear semicircle: angle from +pi/2 (top) to +3*pi/2 (bottom)
    for i in range(n_arc + 1):
        a = math.pi * 0.5 + math.pi * (i / n_arc)
        ny, nz = math.cos(a), math.sin(a)
        pts_in.append((y_rear + r_inner * ny, z_center + r_inner * nz))
        pts_out.append((y_rear + r_out * ny, z_center + r_out * nz))

    bm = bmesh.new()
    hx = width * 0.5
    n = len(pts_in)
    v_in_l, v_in_r, v_out_l, v_out_r = [], [], [], []
    for (yi, zi), (yo, zo) in zip(pts_in, pts_out):
        v_in_l.append(bm.verts.new((-hx, yi, zi)))
        v_in_r.append(bm.verts.new((hx, yi, zi)))
        v_out_l.append(bm.verts.new((-hx, yo, zo)))
        v_out_r.append(bm.verts.new((hx, yo, zo)))

    for i in range(n):
        j = (i + 1) % n
        # Outer surface
        bm.faces.new((v_out_l[i], v_out_r[i], v_out_r[j], v_out_l[j]))
        # Inner surface
        bm.faces.new((v_in_r[i], v_in_l[i], v_in_l[j], v_in_r[j]))
        # Left sidewall
        bm.faces.new((v_in_l[i], v_out_l[i], v_out_l[j], v_in_l[j]))
        # Right sidewall
        bm.faces.new((v_out_r[i], v_in_r[i], v_in_r[j], v_out_r[j]))

    return bm


def _build_track_tread_lugs(y_rear, y_front, z_center, r_outer, lug_h, width, n_lugs=38):
    """
    Create evenly spaced rubber tread lugs (grouser cleats) around the continuous track loop.
    Bottom lugs touch Z = z_center - (r_outer + lug_h) = 0.000 exactly!
    """
    straight = y_front - y_rear
    arc = math.pi * r_outer
    perim = 2.0 * straight + 2.0 * arc
    bm = bmesh.new()

    for idx in range(n_lugs):
        s = (idx / float(n_lugs)) * perim
        if s < straight:
            # Bottom run: rear -> front, outward normal = (0, -1)
            y = y_rear + s
            z = z_center - r_outer
            ny, nz = 0.0, -1.0
        elif s < straight + arc:
            # Front arc: -pi/2 -> +pi/2
            a = -math.pi * 0.5 + ((s - straight) / arc) * math.pi
            ny, nz = math.cos(a), math.sin(a)
            y = y_front + r_outer * ny
            z = z_center + r_outer * nz
        elif s < 2.0 * straight + arc:
            # Top run: front -> rear, outward normal = (0, +1)
            y = y_front - (s - straight - arc)
            z = z_center + r_outer
            ny, nz = 0.0, 1.0
        else:
            # Rear arc: +pi/2 -> +3*pi/2
            a = math.pi * 0.5 + ((s - 2.0 * straight - arc) / arc) * math.pi
            ny, nz = math.cos(a), math.sin(a)
            y = y_rear + r_outer * ny
            z = z_center + r_outer * nz

        # Staggered dual-chevron rubber grouser cleat (slight embed into belt for solid BVH union)
        embed = 0.006
        center_r = (lug_h - embed) * 0.5
        cy = y + ny * center_r
        cz = z + nz * center_r
        ang_x = math.atan2(-ny, nz)  # rotates local +Z to (0, ny, nz)

        # Two offset tread bars across the width with center guide slot
        for x_off, bar_w in ((-width * 0.255, width * 0.44), (width * 0.255, width * 0.44)):
            res = bmesh.ops.create_cube(bm, size=1.0)
            verts = res["verts"]
            bmesh.ops.scale(bm, vec=Vector((bar_w, 0.044, lug_h + embed)), verts=verts)
            bmesh.ops.rotate(bm, matrix=Matrix.Rotation(ang_x, 3, "X"), verts=verts)
            bmesh.ops.translate(bm, vec=Vector((x_off, cy, cz)), verts=verts)

    return bm


def _make_sprocket_wheel(name, radius, width, teeth=14, location=(0, 0, 0),
                         mat_name="charcoal_cast", col=None, parent=None):
    """Build a toothed final-drive track sprocket wheel centered along X."""
    bm = bmesh.new()
    h = width * 0.5
    r_root = radius * 0.90
    r_tip = radius * 1.08
    n_prof = teeth * 4
    ring_l, ring_r = [], []
    step = 2.0 * math.pi / teeth
    for t in range(teeth):
        a0 = t * step
        for rad, ang in (
            (r_root, a0 + step * 0.08),
            (r_tip,  a0 + step * 0.30),
            (r_tip,  a0 + step * 0.56),
            (r_root, a0 + step * 0.78),
        ):
            ca, sa = math.cos(ang), math.sin(ang)
            ring_l.append(bm.verts.new((-h, rad * ca, rad * sa)))
            ring_r.append(bm.verts.new((h, rad * ca, rad * sa)))
    bm.faces.new(list(reversed(ring_l)))
    bm.faces.new(ring_r)
    for k in range(n_prof):
        k2 = (k + 1) % n_prof
        bm.faces.new((ring_l[k], ring_l[k2], ring_r[k2], ring_r[k]))
    return C.create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                                smooth=True, edge_split_deg=35.0, location=location)


def build_undercarriage(root, col):
    """Build tracked undercarriage, drive sprockets, idlers, track rollers, and dozer blade at Z=0."""
    y_rear = -0.80
    y_front = 0.80
    z_ctr = 0.255
    r_inner = 0.215
    t_belt = 0.024
    h_lug = 0.016
    # Verify ground contact: z_ctr - (r_inner + t_belt + h_lug) = 0.255 - 0.255 = 0.000
    track_w = 0.30
    x_track = 0.64

    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        tx = sx * x_track
        # Continuous rubber track belt + tread lugs
        bm_belt = _build_track_loop_profile(y_rear, y_front, z_ctr, r_inner, t_belt, track_w)
        C.create_mesh_object(f"Track_Belt_{tag}", bm_belt, mat_name="rubber_track",
                             col=col, parent=root, smooth=True, edge_split_deg=42.0,
                             location=(tx, 0.0, 0.0))

        bm_lugs = _build_track_tread_lugs(y_rear, y_front, z_ctr, r_inner + t_belt, h_lug, track_w, n_lugs=38)
        C.create_mesh_object(f"Track_Lugs_{tag}", bm_lugs, mat_name="rubber_track",
                             col=col, parent=root, smooth=False, edge_split_deg=None,
                             location=(tx, 0.0, 0.0))

        # Heavy charcoal steel track side frame beam with sloped top mud-shedder
        beam_pts = [
            (-0.74, 0.16),
            ( 0.74, 0.16),
            ( 0.70, 0.36),
            (-0.70, 0.36),
        ]
        C.make_extruded_polygon_2d(
            f"Track_Frame_{tag}", beam_pts, depth=0.19, axis="X", bevel=0.008,
            location=(tx, 0.0, 0.0), mat_name="charcoal_steel", col=col, parent=root
        )
        # Side rock guard skirts extending down toward bottom rollers
        C.make_box(f"Track_RockGuard_{tag}", size=(0.24, 1.24, 0.09),
                   location=(tx, 0.0, 0.17), bevel=0.006,
                   mat_name="charcoal_cast", col=col, parent=root)

        # Rear toothed drive sprocket + planetary final drive motor hub
        _make_sprocket_wheel(
            f"Track_Sprocket_{tag}", radius=r_inner, width=0.075, teeth=14,
            location=(tx, y_rear, z_ctr), mat_name="forged_steel", col=col, parent=root
        )
        C.make_cylinder(
            f"Track_FinalDrive_{tag}", radius=0.145, depth=0.22, segments=24, axis="X",
            location=(tx - sx * 0.05, y_rear, z_ctr), bevel=0.008,
            mat_name="charcoal_cast", col=col, parent=root
        )
        C.make_cylinder(
            f"Track_SprocketCap_{tag}", radius=0.105, depth=0.08, segments=20, axis="X",
            location=(tx + sx * 0.05, y_rear, z_ctr), bevel=0.006,
            mat_name="dark_steel", col=col, parent=root
        )

        # Front idler wheel + tensioner fork
        C.make_cylinder(
            f"Track_Idler_{tag}", radius=r_inner + 0.004, depth=0.11, segments=28, axis="X",
            location=(tx, y_front, z_ctr), bevel=0.006,
            mat_name="forged_steel", col=col, parent=root
        )
        C.make_cylinder(
            f"Track_IdlerFlange_{tag}", radius=r_inner + 0.014, depth=0.036, segments=28, axis="X",
            location=(tx, y_front, z_ctr), bevel=0.003,
            mat_name="dark_steel", col=col, parent=root
        )
        C.make_box(
            f"Track_IdlerYoke_{tag}", size=(0.17, 0.24, 0.13),
            location=(tx, y_front - 0.09, z_ctr), bevel=0.006,
            mat_name="charcoal_steel", col=col, parent=root
        )

        # 4 bottom track rollers per side overlapping inner track belt (z_inner_bot = 0.040)
        for ri, ry in enumerate((-0.48, -0.16, 0.16, 0.48), start=1):
            C.make_cylinder(
                f"Track_BotRoller_{tag}_{ri}", radius=0.068, depth=0.16, segments=20, axis="X",
                location=(tx, ry, 0.104), bevel=0.005,
                mat_name="dark_steel", col=col, parent=root
            )
            C.make_box(
                f"Track_BotRollerBrkt_{tag}_{ri}", size=(0.19, 0.075, 0.10),
                location=(tx, ry, 0.145), bevel=0.004,
                mat_name="charcoal_cast", col=col, parent=root
            )

        # Top carrier roller supporting upper track run (z_inner_top = 0.470)
        C.make_cylinder(
            f"Track_TopRoller_{tag}", radius=0.056, depth=0.15, segments=20, axis="X",
            location=(tx, 0.0, 0.420), bevel=0.004,
            mat_name="dark_steel", col=col, parent=root
        )
        C.make_box(
            f"Track_TopRollerPost_{tag}", size=(0.10, 0.10, 0.12),
            location=(tx, 0.0, 0.375), bevel=0.005,
            mat_name="charcoal_steel", col=col, parent=root
        )

    # Heavy X-frame / H-frame carbody connecting left & right track frames
    for cy, tag in ((-0.36, "Rear"), (0.36, "Front")):
        C.make_box(f"Undercarriage_CrossBeam_{tag}", size=(1.22, 0.24, 0.18),
                   location=(0.0, cy, 0.30), bevel=0.010,
                   mat_name="charcoal_steel", col=col, parent=root)
    # Central octagonal carbody deck + slew ring bearing pedestal
    C.make_cylinder(
        "Undercarriage_CenterBody", radius=0.46, depth=0.20, segments=16, axis="Z",
        location=(0.0, 0.0, 0.33), bevel=0.010,
        mat_name="charcoal_steel", col=col, parent=root
    )
    C.make_cylinder(
        "Undercarriage_SlewRing", radius=0.38, depth=0.11, segments=32, axis="Z",
        location=(0.0, 0.0, 0.465), bevel=0.006,
        mat_name="forged_steel", col=col, parent=root
    )

    # Front Hydraulic Dozer Blade (+Y) resting cleanly at Z = 0.000
    blade_w = 1.62
    # Curved concave moldboard cross-section in (y, z); bottom bevel touches Z = 0.000 exactly
    blade_pts = [
        (1.30, 0.000),  # bottom front cutting edge on ground Z = 0.000
        (1.37, 0.000),  # sharp cutting shoe underside
        (1.38, 0.045),
        (1.33, 0.165),
        (1.36, 0.310),
        (1.39, 0.375),  # top spill lip
        (1.34, 0.390),
        (1.27, 0.330),
        (1.25, 0.165),
        (1.28, 0.035),
    ]
    C.make_extruded_polygon_2d(
        "Dozer_Blade_Moldboard", blade_pts, depth=blade_w, axis="X", bevel=0.004,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow", col=col, parent=root
    )
    # Bolted hardened steel lower cutting edge bar resting at Z = 0.000
    C.make_box(
        "Dozer_Blade_CuttingEdge", size=(blade_w + 0.01, 0.055, 0.048),
        location=(0.0, 1.352, 0.024), bevel=0.003,
        mat_name="worn_steel_tip", col=col, parent=root
    )
    # End cheek plates & rear box stiffener beam on dozer blade
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(
            f"Dozer_Blade_EndPlate_{tag}", size=(0.022, 0.16, 0.34),
            location=(sx * (blade_w * 0.5 - 0.01), 1.32, 0.185), bevel=0.004,
            mat_name="const_yellow", col=col, parent=root
        )
    C.make_box(
        "Dozer_Blade_BackBeam", size=(1.10, 0.10, 0.14),
        location=(0.0, 1.24, 0.18), bevel=0.006,
        mat_name="const_yellow_satin", col=col, parent=root
    )

    # Twin heavy push arms connecting undercarriage crossbeam to dozer blade
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        ax = sx * 0.38
        C.make_box(
            f"Dozer_FrameLug_{tag}", size=(0.11, 0.18, 0.14),
            location=(ax, 0.50, 0.25), bevel=0.006,
            mat_name="charcoal_steel", col=col, parent=root
        )
        C.make_beam(
            f"Dozer_PushArm_{tag}", (ax, 0.50, 0.25), (ax, 1.25, 0.16),
            width=0.085, height=0.095, bevel=0.006,
            mat_name="charcoal_steel", col=col, parent=root
        )
        C.make_cylinder(
            f"Dozer_ArmPin_{tag}", radius=0.024, depth=0.14, segments=16, axis="X",
            location=(ax, 0.52, 0.25), mat_name="forged_steel", col=col, parent=root
        )
    # Diagonal stabilizer cross-tube between push arms
    C.make_box(
        "Dozer_ArmCrossBrace", size=(0.76, 0.08, 0.08),
        location=(0.0, 0.92, 0.20), bevel=0.005,
        mat_name="charcoal_steel", col=col, parent=root
    )

    # Center hydraulic dozer lift cylinder + protective steel cover
    C.make_box(
        "Dozer_CylBaseMount", size=(0.15, 0.18, 0.14),
        location=(0.0, 0.49, 0.38), bevel=0.006,
        mat_name="charcoal_steel", col=col, parent=root
    )
    C.make_box(
        "Dozer_CylBladeMount", size=(0.15, 0.12, 0.14),
        location=(0.0, 1.24, 0.29), bevel=0.006,
        mat_name="const_yellow", col=col, parent=root
    )
    C.make_hydraulic_cylinder(
        "Dozer_LiftCyl", (0.0, 0.53, 0.39), (0.0, 1.22, 0.30),
        barrel_r=0.036, rod_r=0.021, barrel_frac=0.58, clevis_r=0.030, clevis_w=0.056,
        barrel_mat="charcoal_steel", rod_mat="chrome", col=col, parent=root
    )


def build_turret_and_cab(root, col):
    """Build the slewing upper house (`Turret` pivot), counterweight, engine bay, and ROPS glass cab."""
    turret = C.make_empty("Turret", location=(0.0, 0.0, 0.50), col=col, parent=root, size=0.22)

    # Main revolving steel deck platform (overlaps slew ring cleanly at local z = -0.02..+0.14)
    C.make_box(
        "Turret_MainDeck", size=(1.50, 1.62, 0.16),
        location=(0.0, -0.10, 0.06), bevel=0.012,
        mat_name="charcoal_steel", col=col, parent=turret
    )
    # Upper yellow perimeter side skirt / beltline tub
    C.make_box(
        "Turret_SkirtBand", size=(1.54, 1.54, 0.16),
        location=(0.0, -0.12, 0.18), bevel=0.015,
        mat_name="const_yellow", col=col, parent=turret
    )

    # Sculpted rounded rear counterweight (zero/short tail swing German mini-excavator look)
    cw_pts = []
    # Semicircular back from X = -0.77 to +0.77 around Y = -0.60, extending to Y = -1.04
    for i in range(17):
        a = math.pi * (i / 16.0)  # 0 (+X) -> pi (-X)
        x = 0.77 * math.cos(a)
        y = -0.60 - 0.44 * math.sin(a)
        cw_pts.append((x, y))
    cw_pts.extend([(-0.77, -0.45), (0.77, -0.45)])
    # Charcoal heavy cast-iron lower bumper skirt of counterweight
    C.make_extruded_polygon_2d(
        "Turret_Counterweight_Lower", cw_pts, depth=0.24, axis="Z", bevel=0.012,
        location=(0.0, 0.0, 0.12), mat_name="charcoal_cast", col=col, parent=turret
    )
    # Construction-yellow main counterweight body
    cw_pts_up = [(x * 0.985, y * 0.99) for (x, y) in cw_pts]
    C.make_extruded_polygon_2d(
        "Turret_Counterweight_Upper", cw_pts_up, depth=0.48, axis="Z", bevel=0.018,
        location=(0.0, 0.0, 0.46), mat_name="const_yellow", col=col, parent=turret
    )
    # Curved rear red/white warning stripe band hugging the counterweight arc cleanly!
    bm_ws = bmesh.new()
    n_ws = 16
    z_ws0, z_ws1 = 0.285, 0.395
    a_start, a_end = math.radians(52.0), math.radians(128.0)
    v_in_b, v_in_t, v_out_b, v_out_t = [], [], [], []
    for k in range(n_ws + 1):
        a = a_start + (a_end - a_start) * (k / float(n_ws))
        xi = 0.752 * math.cos(a)
        yi = -0.60 - 0.430 * math.sin(a)
        xo = 0.774 * math.cos(a)
        yo = -0.60 - 0.444 * math.sin(a)
        v_in_b.append(bm_ws.verts.new((xi, yi, z_ws0)))
        v_in_t.append(bm_ws.verts.new((xi, yi, z_ws1)))
        v_out_b.append(bm_ws.verts.new((xo, yo, z_ws0)))
        v_out_t.append(bm_ws.verts.new((xo, yo, z_ws1)))
    for k in range(n_ws):
        bm_ws.faces.new((v_out_b[k], v_out_b[k + 1], v_out_t[k + 1], v_out_t[k]))
        bm_ws.faces.new((v_in_t[k], v_in_t[k + 1], v_in_b[k + 1], v_in_b[k]))
        bm_ws.faces.new((v_out_t[k], v_out_t[k + 1], v_in_t[k + 1], v_in_t[k]))
        bm_ws.faces.new((v_in_b[k], v_in_b[k + 1], v_out_b[k + 1], v_out_b[k]))
    bm_ws.faces.new((v_in_b[0], v_out_b[0], v_out_t[0], v_in_t[0]))
    bm_ws.faces.new((v_out_b[-1], v_in_b[-1], v_in_t[-1], v_out_t[-1]))
    ws_obj = C.create_mesh_object(
        "Turret_RearWarning_Stripe", bm_ws, mat_name="warning_red_white",
        col=col, parent=turret, smooth=True, edge_split_deg=45.0
    )
    C.assign_planar_uv(ws_obj.data, axis="Y", flip_x=False, u_scale=1.6, v_scale=1.0)
    # Recessed rear taillight bezels hugging counterweight curve
    for sx, tag, ang_deg in ((-1.0, "L", 136.0), (1.0, "R", 44.0)):
        a = math.radians(ang_deg)
        lx = 0.745 * math.cos(a)
        ly = -0.60 - 0.425 * math.sin(a)
        rot_z = sx * math.radians(-38.0)
        C.make_box(
            f"Turret_RearLightBezel_{tag}", size=(0.13, 0.055, 0.075),
            location=(lx, ly, 0.56), rotation=(0.0, 0.0, rot_z), bevel=0.006,
            mat_name="charcoal_steel", col=col, parent=turret
        )
        C.make_box(
            f"Turret_RearLight_{tag}", size=(0.10, 0.025, 0.052),
            location=(lx + math.cos(a) * 0.022, ly - math.sin(a) * 0.022, 0.56),
            rotation=(0.0, 0.0, rot_z), bevel=0.003,
            mat_name="taillight_red", col=col, parent=turret
        )

    # Right-side engine bay & sculpted sloped hood (X = +0.16..+0.77, Y = -0.68..+0.56)
    hood_pts = [
        (-0.68, 0.22),
        ( 0.56, 0.22),
        ( 0.58, 0.52),
        ( 0.26, 0.78),
        (-0.56, 0.80),
        (-0.74, 0.68),
    ]
    C.make_extruded_polygon_2d(
        "Turret_EngineHood", hood_pts, depth=0.60, axis="X", bevel=0.016,
        location=(0.46, 0.0, 0.0), mat_name="const_yellow", col=col, parent=turret
    )
    # Recessed dark charcoal engine louver bay + 7 angled louver slats on +X right side
    C.make_box(
        "Engine_LouverBacking", size=(0.03, 0.62, 0.30),
        location=(0.755, -0.14, 0.49), bevel=0.004,
        mat_name="charcoal_cast", col=col, parent=turret
    )
    for li in range(7):
        lz = 0.37 + li * 0.040
        C.make_box(
            f"Engine_SideLouver_{li + 1}", size=(0.032, 0.56, 0.016),
            location=(0.768, -0.14, lz), rotation=(0.0, math.radians(-26.0), 0.0),
            bevel=0.002, mat_name="charcoal_steel", col=col, parent=turret
        )
    # Top engine heat-vent louvers
    C.make_box(
        "Engine_TopVentFrame", size=(0.38, 0.42, 0.03),
        location=(0.48, -0.22, 0.795), bevel=0.005,
        mat_name="charcoal_cast", col=col, parent=turret
    )
    for li in range(5):
        ly = -0.36 + li * 0.070
        C.make_box(
            f"Engine_TopLouver_{li + 1}", size=(0.34, 0.030, 0.022),
            location=(0.48, ly, 0.812), rotation=(math.radians(22.0), 0.0, 0.0),
            bevel=0.002, mat_name="dark_steel", col=col, parent=turret
        )
    # Fuel/hydraulic filler cap + right-side grab rail
    C.make_cylinder(
        "Engine_FillerCap", radius=0.045, depth=0.055, segments=18, axis="Z",
        location=(0.56, 0.24, 0.76), bevel=0.004,
        mat_name="black_plastic", col=col, parent=turret
    )
    C.make_tube_along_points(
        "Engine_GrabRail",
        [(0.66, 0.42, 0.56), (0.72, 0.40, 0.76), (0.70, 0.05, 0.88), (0.65, -0.10, 0.78)],
        radius=0.015, segments=12, samples=20, mat_name="charcoal_steel", col=col, parent=turret
    )

    # Vertical exhaust stack with curved outlet tip and perforated heat shield
    C.make_cylinder(
        "Exhaust_BaseFlange", radius=0.058, depth=0.08, segments=18, axis="Z",
        location=(0.48, -0.58, 0.78), bevel=0.004,
        mat_name="charcoal_cast", col=col, parent=turret
    )
    C.make_tube_along_points(
        "Exhaust_Stack",
        [(0.48, -0.58, 0.78), (0.48, -0.58, 1.06), (0.48, -0.59, 1.24), (0.52, -0.66, 1.32)],
        radius=0.030, segments=16, samples=22, mat_name="exhaust_steel", col=col, parent=turret
    )
    C.make_hollow_cylinder(
        "Exhaust_HeatShield", r_outer=0.048, r_inner=0.038, depth=0.30, segments=18, axis="Z",
        location=(0.48, -0.58, 0.96), mat_name="charcoal_steel", col=col, parent=turret
    )

    # ================= ROPS OPERATOR CAB (left-offset X = -0.74 .. +0.18) =================
    cx_l, cx_r = -0.72, 0.18
    cx_mid = 0.5 * (cx_l + cx_r)  # -0.27
    cw_cab = cx_r - cx_l           # 0.90

    # Cab floor + lower steel tub walls
    C.make_box(
        "Cab_Floor", size=(cw_cab, 1.12, 0.08),
        location=(cx_mid, -0.06, 0.18), bevel=0.006,
        mat_name="charcoal_steel", col=col, parent=turret
    )
    C.make_box(
        "Cab_FloorMat", size=(cw_cab - 0.08, 0.98, 0.025),
        location=(cx_mid, -0.04, 0.225), bevel=0.004,
        mat_name="rubber_track", col=col, parent=turret
    )
    # Lower front nose wall + rear wall + right divider wall + left door sill
    C.make_box("Cab_LowerFrontWall", size=(cw_cab, 0.08, 0.44),
               location=(cx_mid, 0.48, 0.40), bevel=0.010,
               mat_name="const_yellow", col=col, parent=turret)
    C.make_box("Cab_LowerRearWall", size=(cw_cab, 0.08, 0.64),
               location=(cx_mid, -0.58, 0.50), bevel=0.010,
               mat_name="const_yellow", col=col, parent=turret)
    C.make_box("Cab_LowerRightWall", size=(0.07, 1.08, 0.64),
               location=(cx_r - 0.02, -0.05, 0.50), bevel=0.008,
               mat_name="const_yellow", col=col, parent=turret)
    C.make_box("Cab_LowerLeftSill", size=(0.08, 1.08, 0.18),
               location=(cx_l + 0.02, -0.05, 0.28), bevel=0.008,
               mat_name="charcoal_steel", col=col, parent=turret)
    # Side cab entry step
    C.make_box("Cab_EntryStep", size=(0.14, 0.36, 0.035),
               location=(cx_l - 0.06, 0.08, 0.16), bevel=0.005,
               mat_name="charcoal_cast", col=col, parent=turret)

    # 4 heavy ROPS corner pillars (slight modern forward-top rake)
    p_fl_b, p_fl_t = Vector((cx_l + 0.03,  0.46, 0.20)), Vector((cx_l + 0.04,  0.34, 1.84))
    p_fr_b, p_fr_t = Vector((cx_r - 0.03,  0.46, 0.20)), Vector((cx_r - 0.04,  0.34, 1.84))
    p_rl_b, p_rl_t = Vector((cx_l + 0.03, -0.56, 0.20)), Vector((cx_l + 0.04, -0.53, 1.84))
    p_rr_b, p_rr_t = Vector((cx_r - 0.03, -0.56, 0.20)), Vector((cx_r - 0.04, -0.53, 1.84))

    for nm, p1, p2 in (
        ("Cab_ROPS_Pillar_FL", p_fl_b, p_fl_t),
        ("Cab_ROPS_Pillar_FR", p_fr_b, p_fr_t),
        ("Cab_ROPS_Pillar_RL", p_rl_b, p_rl_t),
        ("Cab_ROPS_Pillar_RR", p_rr_b, p_rr_t),
    ):
        C.make_beam(nm, p1, p2, width=0.062, height=0.062, bevel=0.008,
                    mat_name="charcoal_steel", col=col, parent=turret)

    # Horizontal top perimeter ROPS ring beams & mid-belt crossbars
    C.make_beam("Cab_ROPS_TopFront", p_fl_t, p_fr_t, width=0.062, height=0.065, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_beam("Cab_ROPS_TopRear",  p_rl_t, p_rr_t, width=0.062, height=0.065, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_beam("Cab_ROPS_TopLeft",  p_fl_t, p_rl_t, width=0.062, height=0.065, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_beam("Cab_ROPS_TopRight", p_fr_t, p_rr_t, width=0.062, height=0.065, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_beam("Cab_ROPS_MidFront",
                Vector((cx_l + 0.03, 0.44, 0.60)), Vector((cx_r - 0.03, 0.44, 0.60)),
                width=0.055, height=0.055, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_beam("Cab_ROPS_MidRear",
                Vector((cx_l + 0.03, -0.55, 0.82)), Vector((cx_r - 0.03, -0.55, 0.82)),
                width=0.055, height=0.055, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_beam("Cab_ROPS_MidRight",
                Vector((cx_r - 0.03, -0.55, 0.82)), Vector((cx_r - 0.03, 0.42, 0.82)),
                width=0.052, height=0.052, bevel=0.006,
                mat_name="charcoal_steel", col=col, parent=turret)

    # Sculpted cab roof cap with front rain visor overhang
    roof_pts = [
        (-0.58, 1.83),
        ( 0.48, 1.83),
        ( 0.52, 1.88),
        ( 0.36, 1.93),
        (-0.52, 1.93),
        (-0.60, 1.89),
    ]
    C.make_extruded_polygon_2d(
        "Cab_RoofCap", roof_pts, depth=cw_cab + 0.04, axis="X", bevel=0.012,
        location=(cx_mid, 0.0, 0.0), mat_name="charcoal_steel", col=col, parent=turret
    )
    # Yellow roof trim accent panel
    C.make_box(
        "Cab_RoofAccent", size=(cw_cab - 0.08, 0.82, 0.035),
        location=(cx_mid, -0.09, 1.93), bevel=0.008,
        mat_name="const_yellow", col=col, parent=turret
    )

    # Left side openable door frame (horizontal mid-bar, outer handle, hinges, mirror)
    C.make_beam("Cab_Door_MidBar",
                Vector((cx_l + 0.025, -0.53, 0.92)), Vector((cx_l + 0.025, 0.41, 0.92)),
                width=0.045, height=0.055, bevel=0.005,
                mat_name="charcoal_steel", col=col, parent=turret)
    C.make_box("Cab_Door_LowerPanel", size=(0.04, 0.94, 0.56),
               location=(cx_l + 0.02, -0.06, 0.62), bevel=0.006,
               mat_name="const_yellow", col=col, parent=turret)
    C.make_box("Cab_Door_Handle", size=(0.045, 0.14, 0.035),
               location=(cx_l - 0.018, 0.20, 0.92), bevel=0.006,
               mat_name="black_plastic", col=col, parent=turret)
    for hz in (0.55, 1.48):
        C.make_cylinder(f"Cab_Door_Hinge_{int(hz*100)}", radius=0.016, depth=0.075, segments=12, axis="Z",
                        location=(cx_l - 0.005, -0.54, hz), mat_name="dark_steel", col=col, parent=turret)
    # Side rearview mirror on tubular bracket
    C.make_tube_along_points(
        "Cab_MirrorArm",
        [(cx_l + 0.02, 0.38, 1.48), (cx_l - 0.14, 0.44, 1.54), (cx_l - 0.16, 0.44, 1.38)],
        radius=0.010, segments=10, samples=14, mat_name="charcoal_steel", col=col, parent=turret
    )
    C.make_box("Cab_MirrorHousing", size=(0.038, 0.12, 0.20),
               location=(cx_l - 0.16, 0.44, 1.42), rotation=(0.0, 0.0, math.radians(-18.0)),
               bevel=0.008, mat_name="black_plastic", col=col, parent=turret)

    # Tinted glass panels (seated squarely into ROPS frame beams so 0 floating parts!)
    # Front tilted windshield
    ws_ang = math.atan2(0.44 - 0.34, 1.84 - 0.60)  # ~4.6 deg backward tilt
    C.make_box("Cab_Glass_Front", size=(cw_cab - 0.06, 0.014, 1.28),
               location=(cx_mid, 0.39, 1.22), rotation=(ws_ang, 0.0, 0.0),
               mat_name="cab_glass", col=col, parent=turret)
    # Windshield wiper motor pivot boss + arm + blade
    C.make_cylinder("Cab_WiperMotor", radius=0.024, depth=0.085, segments=14, axis="Y",
                    location=(cx_mid - 0.20, 0.355, 1.81), mat_name="black_plastic",
                    col=col, parent=turret)
    C.make_rod("Cab_WiperArm", (cx_mid - 0.20, 0.385, 1.81), (cx_mid + 0.06, 0.422, 1.34),
               radius=0.008, segments=10, mat_name="black_plastic", col=col, parent=turret)
    C.make_box("Cab_WiperBlade", size=(0.018, 0.020, 0.48),
               location=(cx_mid + 0.06, 0.422, 1.26), rotation=(ws_ang, 0.0, 0.0),
               mat_name="rubber_track", col=col, parent=turret)
    # Left, right, and rear glass panes
    C.make_box("Cab_Glass_Left", size=(0.014, 0.96, 0.94),
               location=(cx_l + 0.032, -0.08, 1.38),
               mat_name="cab_glass", col=col, parent=turret)
    C.make_box("Cab_Glass_Right", size=(0.014, 0.96, 1.04),
               location=(cx_r - 0.032, -0.08, 1.33),
               mat_name="cab_glass", col=col, parent=turret)
    C.make_box("Cab_Glass_Rear", size=(cw_cab - 0.06, 0.014, 1.04),
               location=(cx_mid, -0.545, 1.33),
               mat_name="cab_glass", col=col, parent=turret)

    # Amber rotating roof warning beacon + twin front LED worklights
    C.make_beacon("Cab_Beacon", location=(cx_l + 0.16, -0.36, 1.925), col=col, parent=turret, scale=1.05)
    for lx, tag in ((cx_l + 0.16, "L"), (cx_r - 0.16, "R")):
        C.make_box(f"Cab_WorkLightHousing_{tag}", size=(0.12, 0.08, 0.085),
                   location=(lx, 0.46, 1.88), bevel=0.008,
                   mat_name="charcoal_steel", col=col, parent=turret)
        C.make_box(f"Cab_WorkLightLens_{tag}", size=(0.10, 0.02, 0.065),
                   location=(lx, 0.498, 1.88), bevel=0.003,
                   mat_name="headlight_lens", col=col, parent=turret)

    # ================= CAB INTERIOR (seat, dual joysticks, foot pedals) =================
    C.make_operator_seat("Cab_Seat", location=(cx_mid, -0.22, 0.22), col=col, parent=turret, scale=0.88)

    # Left & right hydraulic pilot joystick consoles + dual joysticks
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        jx = cx_mid + sx * 0.30
        C.make_box(f"Cab_Console_{tag}", size=(0.14, 0.44, 0.36),
                   location=(jx, -0.08, 0.38), bevel=0.012,
                   mat_name="cab_interior_grey", col=col, parent=turret)
        C.make_cylinder(f"Cab_JoyBoot_{tag}", radius=0.042, r_top=0.022, depth=0.075,
                        segments=16, axis="Z", location=(jx, 0.06, 0.59),
                        mat_name="rubber_track", col=col, parent=turret)
        C.make_rod(f"Cab_JoyShaft_{tag}", (jx, 0.06, 0.60), (jx - sx * 0.02, 0.09, 0.78),
                   radius=0.010, segments=12, mat_name="chrome", col=col, parent=turret)
        C.make_cylinder(f"Cab_JoyGrip_{tag}", radius=0.020, r_top=0.024, depth=0.11,
                        segments=16, axis="Z", location=(jx - sx * 0.02, 0.095, 0.82),
                        bevel=0.006, mat_name="black_plastic", col=col, parent=turret)
    # Red hydraulic safety lockout lever on left console
    C.make_rod("Cab_LockoutLever", (cx_mid - 0.30, 0.10, 0.54), (cx_mid - 0.22, 0.24, 0.62),
               radius=0.012, segments=12, mat_name="lever_red", col=col, parent=turret)

    # Dual travel control levers + foot pedals at the front of the cab floor
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        px = cx_mid + sx * 0.085
        # Floor hinge block
        C.make_box(f"Cab_PedalBase_{tag}", size=(0.07, 0.14, 0.06),
                   location=(px, 0.28, 0.24), bevel=0.005,
                   mat_name="charcoal_cast", col=col, parent=turret)
        # Angled steel foot treadle pedal
        C.make_box(f"Cab_FootPedal_{tag}", size=(0.075, 0.22, 0.022),
                   location=(px, 0.25, 0.295), rotation=(math.radians(22.0), 0.0, 0.0),
                   bevel=0.004, mat_name="dark_steel", col=col, parent=turret)
        # Tall travel lever rising from pedal hinge
        C.make_rod(f"Cab_TravelLever_{tag}", (px, 0.30, 0.28), (px, 0.24, 0.80),
                   radius=0.009, segments=12, mat_name="dark_steel", col=col, parent=turret)
        C.make_cylinder(f"Cab_TravelKnob_{tag}", radius=0.018, depth=0.085, segments=14, axis="Z",
                        location=(px, 0.238, 0.83), bevel=0.005,
                        mat_name="black_plastic", col=col, parent=turret)
    # Right-side auxiliary swing pedal + instrument gauge pod
    C.make_box("Cab_AuxPedal", size=(0.08, 0.18, 0.03),
               location=(cx_r - 0.14, 0.26, 0.26), rotation=(math.radians(18.0), 0.0, 0.0),
               bevel=0.004, mat_name="dark_steel", col=col, parent=turret)
    C.make_box("Cab_DashPod", size=(0.24, 0.16, 0.18),
               location=(cx_r - 0.16, 0.36, 0.66), rotation=(math.radians(-24.0), 0.0, 0.0),
               bevel=0.010, mat_name="black_plastic", col=col, parent=turret)

    # ================= FRONT KINGPOST / BOOM SWING CASTING =================
    kp_x = 0.18
    C.make_box("Turret_KingpostBase", size=(0.36, 0.34, 0.42),
               location=(kp_x, 0.64, 0.22), bevel=0.012,
               mat_name="charcoal_cast", col=col, parent=turret)
    # Twin side clevis ears for Boom foot pin at (kp_x, 0.76, 0.36)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Turret_BoomEar_{tag}", size=(0.045, 0.24, 0.32),
                   location=(kp_x + sx * 0.115, 0.72, 0.32), bevel=0.006,
                   mat_name="charcoal_cast", col=col, parent=turret)
    # Lower boom cylinder anchor clevis ears at (kp_x, 0.80, 0.14)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Turret_BoomCylEar_{tag}", size=(0.036, 0.18, 0.14),
                   location=(kp_x + sx * 0.055, 0.77, 0.14), bevel=0.004,
                   mat_name="charcoal_cast", col=col, parent=turret)
    # Hydraulic manifold valve distribution block near kingpost base (hose anchor!)
    C.make_box("Turret_HydManifold", size=(0.26, 0.14, 0.12),
               location=(kp_x, 0.56, 0.44), bevel=0.006,
               mat_name="dark_steel", col=col, parent=turret)

    return turret, Vector((kp_x, 0.76, 0.36)), Vector((kp_x, 0.80, 0.14))


def build_digging_linkage(turret, boom_pivot_local, boom_cyl_base_local, col):
    """
    Build articulated digging linkage with exact named pivots:
      Boom -> Arm -> Bucket (4 steel digging teeth)
    plus hydraulic cylinders (boom, arm, bucket), H-link tipping mechanism,
    and continuous black hydraulic hoses connecting cleanly between pivots.
    """
    # ---------- 1. BOOM PIVOT ----------
    boom = C.make_empty("Boom", location=boom_pivot_local, col=col, parent=turret, size=0.20)

    # Gooseneck / swan-neck box-section boom profile in Boom local (y, z)
    # Origin (0, 0) = foot pin; Tip (1.60, 1.46) = Arm pivot
    boom_pts = [
        (-0.10, -0.06),
        ( 0.09, -0.10),
        ( 0.70,  0.98),  # underside knee
        ( 1.66,  1.38),  # tip lower
        ( 1.66,  1.54),  # tip upper
        ( 0.62,  1.34),  # upper knee apex
        ( 0.36,  1.12),
        (-0.10,  0.12),
    ]
    C.make_extruded_polygon_2d(
        "Boom_MainBody", boom_pts, depth=0.175, axis="X", bevel=0.010,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow", col=col, parent=boom
    )
    # Heavy welded side reinforcement cheek plates along knee
    cheek_pts = [
        (0.28, 0.52),
        (0.70, 0.99),
        (1.04, 1.13),
        (0.96, 1.38),
        (0.58, 1.31),
        (0.20, 0.76),
    ]
    C.make_extruded_polygon_2d(
        "Boom_KneeReinforce", cheek_pts, depth=0.205, axis="X", bevel=0.006,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow_satin", col=col, parent=boom
    )
    # Foot & tip heavy cylindrical pin bosses + steel pins
    C.make_cylinder("Boom_FootBoss", radius=0.088, depth=0.21, segments=22, axis="X",
                    location=(0.0, 0.0, 0.0), bevel=0.005,
                    mat_name="charcoal_steel", col=col, parent=boom)
    C.make_cylinder("Boom_FootPin", radius=0.040, depth=0.31, segments=18, axis="X",
                    location=(0.0, 0.0, 0.0), bevel=0.003,
                    mat_name="forged_steel", col=col, parent=boom)

    arm_pivot_in_boom = Vector((0.0, 1.60, 1.46))
    C.make_cylinder("Boom_TipBoss", radius=0.076, depth=0.20, segments=22, axis="X",
                    location=arm_pivot_in_boom, bevel=0.005,
                    mat_name="charcoal_steel", col=col, parent=boom)
    C.make_cylinder("Boom_TipPin", radius=0.036, depth=0.28, segments=18, axis="X",
                    location=arm_pivot_in_boom, bevel=0.003,
                    mat_name="forged_steel", col=col, parent=boom)

    # Boom worklight mounted on left side of boom knee
    C.make_box("Boom_WorkLightBrkt", size=(0.07, 0.08, 0.08),
               location=(-0.11, 0.56, 1.05), bevel=0.004,
               mat_name="charcoal_steel", col=col, parent=boom)
    C.make_box("Boom_WorkLight", size=(0.07, 0.09, 0.075),
               location=(-0.145, 0.60, 1.06), bevel=0.006,
               mat_name="charcoal_steel", col=col, parent=boom)
    C.make_box("Boom_WorkLightLens", size=(0.055, 0.02, 0.058),
               location=(-0.145, 0.642, 1.06), mat_name="headlight_lens", col=col, parent=boom)

    # Underside lug on Boom for Boom Lift Cylinder (in Boom local space)
    boom_cyl_tip_in_boom = Vector((0.0, 0.68, 0.90))
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Boom_LiftCylEar_{tag}", size=(0.036, 0.16, 0.22),
                   location=(sx * 0.055, 0.65, 0.97), bevel=0.005,
                   mat_name="const_yellow", col=col, parent=boom)

    # Boom Lift Hydraulic Cylinder (spans exact Turret lower ear -> Boom underside ear!)
    boom_cyl_tip_in_turret = boom_pivot_local + boom_cyl_tip_in_boom
    C.make_hydraulic_cylinder(
        "Cyl_BoomLift", boom_cyl_base_local, boom_cyl_tip_in_turret,
        barrel_r=0.044, rod_r=0.025, barrel_frac=0.56, clevis_r=0.036, clevis_w=0.068,
        barrel_mat="charcoal_steel", rod_mat="chrome", col=col, parent=turret
    )

    # Sloped triangular upper lug on Boom back for Arm Cylinder base
    arm_cyl_base_in_boom = Vector((0.0, 0.54, 1.40))
    ear_arm_pts = [
        (0.42, 1.15),
        (0.68, 1.32),
        (0.58, 1.46),
        (0.48, 1.44),
    ]
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_extruded_polygon_2d(
            f"Boom_ArmCylEar_{tag}", ear_arm_pts, depth=0.034, axis="X", bevel=0.004,
            location=(sx * 0.055, 0.0, 0.0), mat_name="const_yellow", col=col, parent=boom
        )

    # ---------- 2. ARM PIVOT ----------
    arm = C.make_empty("Arm", location=arm_pivot_in_boom, col=col, parent=boom, size=0.18)

    # Dipper arm profile in Arm local (y, z):
    # Origin (0, 0) = Boom-to-Arm pin; Top lever tail (-0.10, +0.34) = Arm cyl pin;
    # Bottom tip (0.48, -1.28) = Bucket pivot!
    arm_pts = [
        (-0.18,  0.34),  # upper tail ear for arm cylinder
        (-0.02,  0.42),
        ( 0.14,  0.22),  # front lug base for bucket cylinder
        ( 0.55, -1.24),  # lower front tip
        ( 0.44, -1.35),  # tip bottom
        ( 0.34, -1.24),  # lower rear
        (-0.10, -0.06),  # rear throat
    ]
    C.make_extruded_polygon_2d(
        "Arm_MainBody", arm_pts, depth=0.135, axis="X", bevel=0.008,
        location=(0.0, 0.0, 0.0), mat_name="const_yellow", col=col, parent=arm
    )
    # Arm top pivot & lower bucket pivot bosses
    C.make_cylinder("Arm_UpperBoss", radius=0.065, depth=0.16, segments=20, axis="X",
                    location=(0.0, 0.0, 0.0), bevel=0.004,
                    mat_name="charcoal_steel", col=col, parent=arm)
    bucket_pivot_in_arm = Vector((0.0, 0.46, -1.28))
    C.make_cylinder("Arm_BucketBoss", radius=0.062, depth=0.16, segments=20, axis="X",
                    location=bucket_pivot_in_arm, bevel=0.004,
                    mat_name="charcoal_steel", col=col, parent=arm)
    C.make_cylinder("Arm_BucketPin", radius=0.032, depth=0.27, segments=16, axis="X",
                    location=bucket_pivot_in_arm, bevel=0.003,
                    mat_name="forged_steel", col=col, parent=arm)

    # Arm Cylinder connecting Boom top lug -> Arm top tail lug
    arm_cyl_tip_in_arm = Vector((0.0, -0.08, 0.34))
    arm_cyl_tip_in_boom = arm_pivot_in_boom + arm_cyl_tip_in_arm
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Arm_TopCylEar_{tag}", size=(0.032, 0.14, 0.16),
                   location=(sx * 0.052, -0.07, 0.30), bevel=0.004,
                   mat_name="const_yellow", col=col, parent=arm)
    C.make_hydraulic_cylinder(
        "Cyl_ArmStick", arm_cyl_base_in_boom, arm_cyl_tip_in_boom,
        barrel_r=0.040, rod_r=0.023, barrel_frac=0.58, clevis_r=0.034, clevis_w=0.062,
        barrel_mat="charcoal_steel", rod_mat="chrome", col=col, parent=boom
    )

    # Bucket Hydraulic Cylinder + H-link + Power Tipping Link (in Arm local space!)
    bkt_cyl_base = Vector((0.0, 0.12, 0.24))
    bkt_cyl_tip = Vector((0.0, 0.56, -0.84))
    hlink_arm_pin = Vector((0.0, 0.38, -1.04))
    bkt_ear_in_bucket = Vector((0.0, -0.14, 0.16))
    bkt_ear_in_arm = bucket_pivot_in_arm + bkt_ear_in_bucket  # (0.0, 0.32, -1.12)

    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_box(f"Arm_BktCylBaseEar_{tag}", size=(0.030, 0.14, 0.14),
                   location=(sx * 0.048, 0.10, 0.21), bevel=0.004,
                   mat_name="const_yellow", col=col, parent=arm)
    C.make_hydraulic_cylinder(
        "Cyl_BucketCurl", bkt_cyl_base, bkt_cyl_tip,
        barrel_r=0.036, rod_r=0.021, barrel_frac=0.60, clevis_r=0.030, clevis_w=0.056,
        barrel_mat="charcoal_steel", rod_mat="chrome", col=col, parent=arm
    )
    # Twin H-link guide plates (Arm lower lug -> Bucket cylinder rod pin)
    C.make_cylinder("Link_HLink_ArmPin", radius=0.026, depth=0.22, segments=16, axis="X",
                    location=hlink_arm_pin, mat_name="forged_steel", col=col, parent=arm)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"Link_HBar_{tag}",
            hlink_arm_pin + Vector((sx * 0.082, 0.0, 0.0)),
            bkt_cyl_tip + Vector((sx * 0.068, 0.0, 0.0)),
            width=0.028, height=0.052, bevel=0.004,
            mat_name="charcoal_steel", col=col, parent=arm
        )
    # Twin Power Tipping Links (Bucket cylinder rod pin -> Bucket rear hitch ear)
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_beam(
            f"Link_PowerBar_{tag}",
            bkt_cyl_tip + Vector((sx * 0.050, 0.0, 0.0)),
            bkt_ear_in_arm + Vector((sx * 0.050, 0.0, 0.0)),
            width=0.026, height=0.050, bevel=0.004,
            mat_name="charcoal_steel", col=col, parent=arm
        )
    C.make_cylinder("Link_BucketEarPin", radius=0.026, depth=0.22, segments=16, axis="X",
                    location=bkt_ear_in_arm, mat_name="forged_steel", col=col, parent=arm)

    # ---------- 3. BUCKET PIVOT (with 4 steel digging teeth) ----------
    bucket = C.make_empty("Bucket", location=bucket_pivot_in_arm, col=col, parent=arm, size=0.16)

    bkt_w = 0.56
    # Curved heavy charcoal bucket wrapper shell in Bucket local (y, z)
    # Sweeps from top hangar plate down around deep rounded heel to forward cutting lip
    shell_outer = [
        (-0.22,  0.04),
        ( 0.08,  0.00),
        ( 0.24, -0.10),
        ( 0.30, -0.26),
        ( 0.24, -0.42),
        ( 0.08, -0.49),
        (-0.22, -0.45),
    ]
    shell_inner = [
        (-0.21, -0.41),
        ( 0.07, -0.44),
        ( 0.20, -0.38),
        ( 0.25, -0.25),
        ( 0.20, -0.12),
        ( 0.06, -0.04),
        (-0.22,  0.00),
    ]
    shell_pts = shell_outer + shell_inner
    C.make_extruded_polygon_2d(
        "Bucket_CurvedShell", shell_pts, depth=bkt_w, axis="X", bevel=0.004,
        location=(0.0, 0.0, 0.0), mat_name="charcoal_steel", col=col, parent=bucket
    )
    # Left & right thick side cutter cheek plates
    side_pts = [
        (-0.22,  0.04),
        ( 0.08,  0.00),
        ( 0.24, -0.10),
        ( 0.30, -0.26),
        ( 0.24, -0.42),
        ( 0.08, -0.49),
        (-0.22, -0.45),
        (-0.18, -0.20),
    ]
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_extruded_polygon_2d(
            f"Bucket_SidePlate_{tag}", side_pts, depth=0.028, axis="X", bevel=0.004,
            location=(sx * (bkt_w * 0.5 - 0.012), 0.0, 0.0),
            mat_name="charcoal_steel", col=col, parent=bucket
        )
    # Reinforced top bridge beam & twin heavy hitch hanger ears (embrace main pin & tipping ear)
    C.make_box("Bucket_TopBridge", size=(bkt_w, 0.26, 0.055),
               location=(0.0, -0.06, 0.02), bevel=0.005,
               mat_name="charcoal_cast", col=col, parent=bucket)
    ear_pts = [
        (-0.24,  0.02),
        ( 0.09,  0.00),
        ( 0.08,  0.09),
        (-0.12,  0.22),
        (-0.22,  0.18),
    ]
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        C.make_extruded_polygon_2d(
            f"Bucket_HitchEar_{tag}", ear_pts, depth=0.032, axis="X", bevel=0.004,
            location=(sx * 0.095, 0.0, 0.0), mat_name="charcoal_steel", col=col, parent=bucket
        )
    # Heavy hardened cutting lip bar along bottom front edge
    C.make_box("Bucket_CuttingLip", size=(bkt_w + 0.01, 0.11, 0.044),
               location=(0.0, -0.21, -0.435), rotation=(math.radians(8.0), 0.0, 0.0),
               bevel=0.004, mat_name="forged_steel", col=col, parent=bucket)
    # 3 curved bottom wear strips
    for wx in (-0.18, 0.0, 0.18):
        C.make_box(f"Bucket_WearStrip_{int((wx+0.2)*100)}", size=(0.065, 0.34, 0.026),
                   location=(wx, 0.05, -0.475), rotation=(math.radians(10.0), 0.0, 0.0),
                   bevel=0.004, mat_name="forged_steel", col=col, parent=bucket)

    # 4 Forged Steel Digging Teeth evenly spaced along cutting lip (pointing -Y/down-back in curl pose)
    tooth_xs = (-0.205, -0.068, 0.068, 0.205)
    tooth_pts = [
        ( 0.06,  0.028),  # adapter overlap onto lip
        ( 0.06, -0.028),
        (-0.04, -0.024),
        (-0.15, -0.006),  # sharp chisel digging tip
        (-0.15,  0.008),
        (-0.03,  0.024),
    ]
    for ti, tx in enumerate(tooth_xs, start=1):
        # Adapter shank welded to cutting lip
        C.make_box(f"Bucket_ToothAdapter_{ti}", size=(0.056, 0.10, 0.056),
                   location=(tx, -0.24, -0.432), rotation=(math.radians(8.0), 0.0, 0.0),
                   bevel=0.004, mat_name="charcoal_cast", col=col, parent=bucket)
        # Tapered forged steel tooth tip
        C.make_extruded_polygon_2d(
            f"Bucket_Tooth_{ti}", tooth_pts, depth=0.046, axis="X", bevel=0.003,
            location=(tx, -0.285, -0.428), rotation=(math.radians(8.0), 0.0, 0.0),
            mat_name="worn_steel_tip", col=col, parent=bucket
        )
        # Tooth retention pin
        C.make_cylinder(f"Bucket_ToothPin_{ti}", radius=0.008, depth=0.064, segments=10, axis="X",
                        location=(tx, -0.265, -0.430), mat_name="forged_steel", col=col, parent=bucket)

    # ---------- 4. HYDRAULIC HARDLINES, CLAMPS & BLACK FLEXIBLE HOSES ----------
    # Hose clamps welded along left & right sides of Boom and Arm
    for sx, tag in ((-1.0, "L"), (1.0, "R")):
        hx = sx * 0.105
        # Clamp blocks on Boom
        C.make_box(f"Hyd_BoomClamp1_{tag}", size=(0.045, 0.075, 0.065),
                   location=(hx, 0.30, 0.68), bevel=0.004,
                   mat_name="dark_steel", col=col, parent=boom)
        C.make_box(f"Hyd_BoomClamp2_{tag}", size=(0.045, 0.075, 0.065),
                   location=(hx, 0.72, 1.24), bevel=0.004,
                   mat_name="dark_steel", col=col, parent=boom)
        C.make_box(f"Hyd_BoomClamp3_{tag}", size=(0.045, 0.075, 0.065),
                   location=(hx, 1.26, 1.44), bevel=0.004,
                   mat_name="dark_steel", col=col, parent=boom)

        # Rigid steel hydraulic pipes along boom flanks
        C.make_tube_along_points(
            f"Hyd_BoomHardline_{tag}",
            [(hx, 0.28, 0.66), (hx, 0.56, 1.12), (hx, 0.74, 1.25), (hx, 1.28, 1.44)],
            radius=0.012, segments=10, samples=22, mat_name="forged_steel", col=col, parent=boom
        )

        # Flexible black rubber hose #1: Turret manifold -> Boom foot loop -> Boom Clamp 1 (in Turret space)
        p_man = Vector((boom_pivot_local.x + sx * 0.075, 0.58, 0.44))
        p_arch1 = boom_pivot_local + Vector((sx * 0.125, -0.04, 0.26))
        p_arch2 = boom_pivot_local + Vector((sx * 0.125, 0.14, 0.50))
        p_end1 = boom_pivot_local + Vector((hx, 0.30, 0.68))
        C.make_tube_along_points(
            f"Hyd_Hose_TurretToBoom_{tag}",
            [p_man, p_arch1, p_arch2, p_end1],
            radius=0.016, segments=12, samples=24, mat_name="hydraulic_hose", col=col, parent=turret
        )

        # Flexible black rubber hose #2: Boom Clamp 3 -> looping over Arm pivot -> Arm upper clamp (in Boom space)
        arm_clamp_in_arm = Vector((sx * 0.088, 0.20, -0.26))
        C.make_box(f"Hyd_ArmClamp1_{tag}", size=(0.042, 0.065, 0.065),
                   location=arm_clamp_in_arm, bevel=0.004,
                   mat_name="dark_steel", col=col, parent=arm)
        arm_clamp_in_boom = arm_pivot_in_boom + arm_clamp_in_arm
        p_b3 = Vector((hx, 1.26, 1.44))
        p_loop_a = Vector((sx * 0.135, 1.54, 1.62))
        p_loop_b = Vector((sx * 0.120, 1.76, 1.48))
        C.make_tube_along_points(
            f"Hyd_Hose_BoomToArm_{tag}",
            [p_b3, p_loop_a, p_loop_b, arm_clamp_in_boom],
            radius=0.015, segments=12, samples=26, mat_name="hydraulic_hose", col=col, parent=boom
        )

        # Flexible black rubber hose #3: Boom Clamp 2 -> Arm Cylinder ports
        port_y = 0.68 if sx < 0 else 1.06
        port_z = 1.47 if sx < 0 else 1.64
        C.make_tube_along_points(
            f"Hyd_Hose_ArmCyl_{tag}",
            [(hx, 0.72, 1.24), (sx * 0.105, 0.74, 1.46), (sx * 0.045, port_y, port_z), (0.0, port_y, port_z - 0.02)],
            radius=0.013, segments=10, samples=18, mat_name="hydraulic_hose", col=col, parent=boom
        )

        # Flexible black rubber hose #4: Arm Clamp -> Bucket Cylinder ports (in Arm local space)
        b_port_y = 0.18 if sx < 0 else 0.34
        b_port_z = 0.10 if sx < 0 else -0.32
        C.make_tube_along_points(
            f"Hyd_Hose_BktCyl_{tag}",
            [arm_clamp_in_arm, Vector((sx * 0.10, 0.24, -0.06)), Vector((sx * 0.05, b_port_y, b_port_z)), Vector((0.0, b_port_y, b_port_z))],
            radius=0.013, segments=10, samples=18, mat_name="hydraulic_hose", col=col, parent=arm
        )

    # Boom lift cylinder feeder hoses from Turret manifold -> Boom cylinder ports
    for sx, tag, frac in ((-1.0, "BasePort", 0.14), (1.0, "HeadPort", 0.48)):
        pt = boom_cyl_base_local.lerp(boom_cyl_tip_in_turret, frac)
        p_man = Vector((boom_pivot_local.x + sx * 0.05, 0.60, 0.40))
        p_mid = Vector((boom_pivot_local.x + sx * 0.09, pt.y - 0.10, 0.5 * (0.40 + pt.z)))
        C.make_tube_along_points(
            f"Hyd_Hose_BoomCyl_{tag}",
            [p_man, p_mid, pt],
            radius=0.013, segments=10, samples=18, mat_name="hydraulic_hose", col=col, parent=turret
        )

    return boom, arm, bucket


def build():
    """Assemble mini_excavator, audit BVH, export clean GLB, attach studio, and save .blend."""
    C.reset_scene()
    col_model = C.get_or_create_collection("Mini_Excavator")
    root = C.make_empty("Mini_Excavator_Root", location=(0.0, 0.0, 0.0), col=col_model, size=0.25)

    build_undercarriage(root, col_model)
    turret, boom_piv, boom_cyl_base = build_turret_and_cab(root, col_model)
    build_digging_linkage(turret, boom_piv, boom_cyl_base, col_model)

    floating, components, stats = C.run_world_space_bvh_audit("mini_excavator")
    if floating or len(components) > 1:
        raise RuntimeError(f"BVH audit failed for mini_excavator: {len(floating)} floating, {len(components)} islands")

    C.export_clean_glb("mini_excavator.glb")
    C.setup_studio(
        cam_loc=(-5.35, 4.95, 2.38),
        cam_tgt=(0.10, 0.85, 1.24),
        lens=36.0,
        floor_size=28.0,
        light_scale=1.1,
    )
    C.save_blend("mini_excavator.blend")
    return stats


if __name__ == "__main__":
    build()
