# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Shared Inline-4 DOHC/SOHC educational cutaway engine builder used by both
`cutaway_manual.glb` and `cutaway_auto.glb`.

Exact pivot nodes created (all zero-rotation at rest for clean C++ glTF articulation):
  - Crankshaft  at Blender (0.0, +0.430,  0.000) -> rotates around Blender Y (glTF Z)
  - Camshaft    at Blender (-0.022, +0.430, +0.368) -> rotates at 0.5x crank speed
  - Piston_1..4 at Blender (0.0, CYL_Y[i], piston_z0) -> translates along Blender Z (glTF Y)
  - Rod_1..4    at Blender (0.0, CYL_Y[i], piston_z0) -> translates Z & rocks about Y (glTF Z)
  - Glow_1..4   at Blender (0.0, CYL_Y[i], +0.242) -> CombustionGlow_1..4 emissive chambers

All slider-crank dimensions (`CRANK_R = 0.048`, `ROD_L = 0.145`, crankshaft Z = 0.0)
match `src/render/drivetrainview.cpp` verbatim so the live C++ PiP animation tracks
with zero offset or disconnection.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import gear_utils as G


def _build_crank_web(name, dir_sign, y_local, parent, col):
    """Build a sculpted tear-drop counterweighted crankshaft web centered at local Y."""
    bm = bmesh.new()
    # Outline in (X, Z): rounded pin lobe toward dir_sign * +0.068, heavy counterweight fan opposite
    pts_2d = []
    # Pin lobe arc (from -40 deg to +40 deg around dir_sign * Z)
    for k in range(7):
        a = math.radians(-42.0 + 84.0 * k / 6.0)
        cx = 0.026 * math.sin(a)
        cz = dir_sign * (0.048 + 0.021 * math.cos(a))
        pts_2d.append((cx, cz))
    # Waist on +X side down into counterweight fan
    pts_2d.append((0.034, dir_sign * 0.006))
    # Wide counterweight arc on opposite side (-dir_sign * Z)
    for k in range(9):
        a = math.radians(58.0 - 116.0 * k / 8.0)
        cx = 0.068 * math.sin(a)
        cz = -dir_sign * (0.012 + 0.056 * math.cos(a))
        pts_2d.append((cx, cz))
    # Waist on -X side back up to pin lobe
    pts_2d.append((-0.034, dir_sign * 0.006))

    thick = 0.014
    y0 = y_local - thick * 0.5
    y1 = y_local + thick * 0.5
    v_back = [bm.verts.new((px, y0, pz)) for (px, pz) in pts_2d]
    v_front = [bm.verts.new((px, y1, pz)) for (px, pz) in pts_2d]
    n = len(pts_2d)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v_back[i], v_back[inext], v_front[inext], v_front[i]))
    bm.faces.new(list(reversed(v_back)))
    bm.faces.new(v_front)

    return G.create_mesh_object(
        name, bm, mat_names="CrankWebDark", col=col, parent=parent,
        smooth=True, edge_split_deg=35.0
    )


def _build_cam_lobe(name, y_local, lobe_angle_rad, parent, col):
    """Build an authentic egg-shaped overhead camshaft lobe at local Y rotated by lobe_angle_rad."""
    bm = bmesh.new()
    segs = 20
    r_base = 0.017
    lift = 0.013
    thick = 0.014
    y0 = y_local - thick * 0.5
    y1 = y_local + thick * 0.5
    vb, vf = [], []
    for i in range(segs):
        a = (2.0 * math.pi * i) / segs
        # Smooth cosine-cubed cam nose around local angle 0
        c = max(0.0, math.cos(a))
        r = r_base + lift * (c ** 3)
        ang = a + lobe_angle_rad
        px = r * math.cos(ang)
        pz = r * math.sin(ang)
        vb.append(bm.verts.new((px, y0, pz)))
        vf.append(bm.verts.new((px, y1, pz)))
    for i in range(segs):
        inext = (i + 1) % segs
        bm.faces.new((vb[i], vb[inext], vf[inext], vf[i]))
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vf)
    return G.create_mesh_object(
        name, bm, mat_names="MachinedCrankSteel", col=col, parent=parent,
        smooth=True, edge_split_deg=35.0
    )


def _build_timing_belt(col):
    """Build the closed toothed rubber timing belt loop linking crankshaft and camshaft sprockets."""
    y_belt = 0.722
    # Tangent loop around Cam sprocket (-0.022, 0.368, r=0.066),
    # Crank sprocket (0.0, 0.0, r=0.036), and Tensioner idler (-0.068, 0.185, r=0.024).
    cam_c = Vector((-0.022, 0.368))
    crank_c = Vector((0.0, 0.0))
    idler_c = Vector((-0.066, 0.185))

    loop_2d = []
    # Top arc around Cam sprocket (-10 deg -> +190 deg)
    for k in range(13):
        a = math.radians(-12.0 + 206.0 * k / 12.0)
        loop_2d.append((cam_c.x + 0.066 * math.cos(a), cam_c.y + 0.066 * math.sin(a)))
    # Back-side tensioner wrap around idler (-X side, gently indented)
    loop_2d.append((idler_c.x - 0.024, idler_c.y + 0.012))
    loop_2d.append((idler_c.x - 0.024, idler_c.y - 0.012))
    # Bottom arc around Crank sprocket (175 deg -> 355 deg)
    for k in range(11):
        a = math.radians(175.0 + 185.0 * k / 10.0)
        loop_2d.append((crank_c.x + 0.036 * math.cos(a), crank_c.y + 0.036 * math.sin(a)))

    # Convert closed 2D centerline into a thick ribbon (radial thickness 0.007, width 0.020)
    bm = bmesh.new()
    n = len(loop_2d)
    belt_w = 0.020
    belt_t = 0.007
    y0 = y_belt - belt_w * 0.5
    y1 = y_belt + belt_w * 0.5

    in_b, in_f, out_b, out_f = [], [], [], []
    for i in range(n):
        p_prev = Vector(loop_2d[(i - 1) % n])
        p_cur = Vector(loop_2d[i])
        p_next = Vector(loop_2d[(i + 1) % n])
        t1 = (p_cur - p_prev).normalized()
        t2 = (p_next - p_cur).normalized()
        tang = (t1 + t2).normalized()
        # Outward normal for CCW loop in (X, Z)
        nrm = Vector((tang.y, -tang.x))
        pi = p_cur - nrm * (belt_t * 0.35)
        po = p_cur + nrm * (belt_t * 0.65)
        in_b.append(bm.verts.new((pi.x, y0, pi.y)))
        in_f.append(bm.verts.new((pi.x, y1, pi.y)))
        out_b.append(bm.verts.new((po.x, y0, po.y)))
        out_f.append(bm.verts.new((po.x, y1, po.y)))

    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((out_b[i], out_b[inext], out_f[inext], out_f[i]))
        bm.faces.new((in_b[inext], in_b[i], in_f[i], in_f[inext]))
        bm.faces.new((out_f[i], out_f[inext], in_f[inext], in_f[i]))
        bm.faces.new((in_b[i], in_b[inext], out_b[inext], out_b[i]))

    G.create_mesh_object(
        "Engine_TimingBelt", bm, mat_names="TimingBeltRubber", col=col,
        smooth=True, edge_split_deg=35.0
    )

    # Tensioner idler pulley & mounting boss linking cleanly to front engine bulkhead
    G.make_cylinder(
        "Engine_TimingIdler", radius=0.023, depth=0.024, segments=18, axis="Y",
        location=(idler_c.x, y_belt, idler_c.y), mat_name="BronzeBearing", col=col
    )
    G.make_cylinder(
        "Engine_TimingIdlerStud", radius=0.010, depth=0.048, segments=12, axis="Y",
        location=(idler_c.x, y_belt - 0.024, idler_c.y), mat_name="ShaftSteel", col=col
    )


def _build_piston_assembly(idx, cyl_y, phase, col):
    """Build `Piston_{idx}` and `Rod_{idx}` at rest crankAngle=0 with exact slider-crank geometry."""
    dir_sign = math.cos(phase)  # +1 for cyl 1 & 4 (TDC), -1 for cyl 2 & 3 (BDC)
    piston_z0 = G.ROD_L + dir_sign * G.CRANK_R  # +0.193 or +0.097

    # ---- Piston pivot ----
    p_pivot = G.make_empty(f"Piston_{idx}", location=(0.0, cyl_y, piston_z0), col=col)

    # Machined billet aluminum piston crown + recessed skirt
    G.make_cylinder(
        f"Piston_{idx}_Crown", radius=0.0405, depth=0.036, segments=18, axis="Z",
        bevel=0.002, location=(0.0, 0.0, +0.013), mat_name="PistonAluminum",
        col=col, parent=p_pivot
    )
    # Recessed combustion dish on piston top crown
    G.make_cylinder(
        f"Piston_{idx}_Dish", radius=0.028, depth=0.005, segments=14, axis="Z",
        location=(0.0, 0.0, +0.0305), mat_name="ForgedSteelRod",
        col=col, parent=p_pivot
    )
    # Skirt halves along +/-Y (cutaway pockets around wrist pin on +/-X for realism)
    for sy in (-0.020, +0.020):
        G.make_box(
            f"Piston_{idx}_Skirt_{'F' if sy > 0 else 'R'}",
            size=(0.068, 0.026, 0.034), location=(0.0, sy, -0.009),
            bevel=0.003, bevel_segs=1, mat_name="PistonAluminum",
            col=col, parent=p_pivot
        )
    # Three sharp dark piston rings (2 compression + 1 oil control ring)
    for r_idx, rz in enumerate((+0.024, +0.016, +0.008), start=1):
        G.make_hollow_cylinder(
            f"Piston_{idx}_Ring_{r_idx}", r_outer=0.0422, r_inner=0.0385, depth=0.0036,
            segments=18, axis="Z", location=(0.0, 0.0, rz),
            mat_name="PistonRingDark", col=col, parent=p_pivot
        )
    # Hardened steel wrist pin (gudgeon pin) centered at local (0, 0, 0)
    G.make_cylinder(
        f"Piston_{idx}_WristPin", radius=0.0105, depth=0.068, segments=16, axis="Y",
        bevel=0.001, location=(0.0, 0.0, 0.0), mat_name="MachinedCrankSteel",
        col=col, parent=p_pivot
    )

    # ---- Connecting Rod pivot (origin at wrist pin; big end centered at local Z = -ROD_L = -0.145) ----
    r_pivot = G.make_empty(f"Rod_{idx}", location=(0.0, cyl_y, piston_z0), col=col)

    # Small end eye + bronze bushing at wrist pin (0, 0, 0)
    G.make_hollow_cylinder(
        f"Rod_{idx}_SmallEnd", r_outer=0.0155, r_inner=0.0098, depth=0.022,
        segments=16, axis="Y", location=(0.0, 0.0, 0.0),
        mat_name="ForgedSteelRod", col=col, parent=r_pivot
    )
    G.make_hollow_cylinder(
        f"Rod_{idx}_SmallBush", r_outer=0.0118, r_inner=0.0096, depth=0.023,
        segments=14, axis="Y", location=(0.0, 0.0, 0.0),
        mat_name="BronzeBearing", col=col, parent=r_pivot
    )

    # Forged steel I-beam shank (central web + front/rear raised flanges)
    shank_len = G.ROD_L - 0.034
    shank_zc = -G.ROD_L * 0.5
    G.make_box(
        f"Rod_{idx}_Web", size=(0.014, 0.008, shank_len),
        location=(0.0, 0.0, shank_zc), bevel=0.001, bevel_segs=1,
        mat_name="ForgedSteelRod", col=col, parent=r_pivot
    )
    for fx in (-0.0075, +0.0075):
        G.make_box(
            f"Rod_{idx}_Flange_{'R' if fx > 0 else 'L'}",
            size=(0.0045, 0.018, shank_len),
            location=(fx, 0.0, shank_zc), bevel=0.0008, bevel_segs=1,
            mat_name="MachinedCrankSteel", col=col, parent=r_pivot
        )

    # Split big-end bearing housing centered exactly at local (0, 0, -ROD_L)
    G.make_hollow_cylinder(
        f"Rod_{idx}_BigEnd", r_outer=0.0275, r_inner=0.0180, depth=0.028,
        segments=20, axis="Y", location=(0.0, 0.0, -G.ROD_L),
        mat_name="ForgedSteelRod", col=col, parent=r_pivot
    )
    G.make_hollow_cylinder(
        f"Rod_{idx}_BigBearing", r_outer=0.0215, r_inner=0.0178, depth=0.030,
        segments=18, axis="Y", location=(0.0, 0.0, -G.ROD_L),
        mat_name="BronzeBearing", col=col, parent=r_pivot
    )
    # Bolted split cap shoulders & 2 bronze-steel rod bolts
    G.make_box(
        f"Rod_{idx}_CapLugs", size=(0.064, 0.022, 0.014),
        location=(0.0, 0.0, -G.ROD_L - 0.002), bevel=0.002, bevel_segs=1,
        mat_name="ForgedSteelRod", col=col, parent=r_pivot
    )
    for bx in (-0.026, +0.026):
        G.make_cylinder(
            f"Rod_{idx}_Bolt_{'R' if bx > 0 else 'L'}", radius=0.0038, depth=0.032,
            segments=8, axis="Z", location=(bx, 0.0, -G.ROD_L - 0.004),
            mat_name="BronzeBearing", col=col, parent=r_pivot
        )

    return p_pivot, r_pivot


def build_inline4_engine():
    """
    Build the complete shared Inline-4 cutaway engine assembly in the current Blender scene.
    Returns a dict of created pivot objects.
    """
    col_block = G.get_or_create_collection("01_Engine_Cutaway_Block")
    col_internals = G.get_or_create_collection("02_Engine_Moving_Internals")

    # =========================================================================
    # 1. Cutaway Cast-Iron Block, Cooling Passages, Main Bearing Webs & Oil Pan
    # =========================================================================
    # Rear -X back wall of cylinder block (unobstructed +X window!)
    G.make_box(
        "Engine_Block_BackWall", size=(0.095, 0.525, 0.325),
        location=(-0.096, G.CRANK_CENTER_Y, 0.090), bevel=0.005, bevel_segs=1,
        mat_name="CastIronBlock", col=col_block
    )
    # Recessed dark cooling-jacket channels cast into the back wall
    for i, cy in enumerate(G.CYL_Y, start=1):
        G.make_box(
            f"Engine_WaterJacket_{i}", size=(0.018, 0.064, 0.145),
            location=(-0.050, cy, 0.165), mat_name="OilPanDark", col=col_block
        )

    # Front (+Y) and Rear (-Y) cast-iron bulkheads with CutawayRed machined vertical rims
    for tag, by in (("Front", 0.684), ("Rear", 0.174)):
        G.make_box(
            f"Engine_Bulkhead_{tag}", size=(0.155, 0.022, 0.325),
            location=(-0.062, by, 0.090), bevel=0.003, bevel_segs=1,
            mat_name="CastIronBlock", col=col_block
        )
        # CutawayRed sliced edge facing +X on each end bulkhead
        G.make_box(
            f"Engine_Bulkhead_{tag}_CutRim", size=(0.010, 0.023, 0.325),
            location=(+0.016, by, 0.090), mat_name="CutawayRed", col=col_block
        )

    # Rear bellhousing mounting flange ring (partial cutaway arc open on +X)
    G.make_cutaway_shell(
        "Engine_RearFlange", r_outer_front=0.165, r_inner_front=0.032,
        depth=0.020, arc_start_deg=65.0, arc_end_deg=295.0, segments=24, axis="Y",
        location=(0.0, 0.162, 0.0), mat_body="CastIronBlock", mat_cut="CutawayRed",
        col=col_block
    )

    # 5 Main Bearing Webs & Crank Saddles supporting Crankshaft at Z = 0.0
    main_ys = (0.680, 0.550, 0.430, 0.310, 0.180)
    for idx, my in enumerate(main_ys, start=1):
        # Saddle bridge from back wall into crank journal centerline
        G.make_box(
            f"Engine_MainWeb_{idx}", size=(0.105, 0.018, 0.125),
            location=(-0.045, my, -0.018), bevel=0.002, bevel_segs=1,
            mat_name="CastIronBlock", col=col_block
        )
        G.make_hollow_cylinder(
            f"Engine_MainBearingCap_{idx}", r_outer=0.034, r_inner=0.0225, depth=0.020,
            segments=18, axis="Y", location=(0.0, my, 0.0),
            mat_name="BronzeBearing", col=col_block
        )

    # Cutaway Oil Pan Sump underneath crankcase (-X & bottom intact, +X lip painted CutawayRed)
    G.make_box(
        "Engine_OilPan_Bottom", size=(0.205, 0.525, 0.032),
        location=(-0.042, G.CRANK_CENTER_Y, -0.142), bevel=0.006, bevel_segs=1,
        mat_name="OilPanDark", col=col_block
    )
    G.make_box(
        "Engine_OilPan_BackWall", size=(0.028, 0.525, 0.088),
        location=(-0.132, G.CRANK_CENTER_Y, -0.095), bevel=0.004, bevel_segs=1,
        mat_name="OilPanDark", col=col_block
    )
    for tag, sy in (("Front", 0.684), ("Rear", 0.174)):
        G.make_box(
            f"Engine_OilPan_{tag}", size=(0.200, 0.022, 0.086),
            location=(-0.042, sy, -0.095), bevel=0.003, bevel_segs=1,
            mat_name="OilPanDark", col=col_block
        )
    # Oil pan longitudinal cooling fins on underside
    for fx in (-0.11, -0.07, -0.03, +0.01, +0.045):
        G.make_box(
            f"Engine_OilPan_Fin_{int((fx+0.2)*100)}", size=(0.007, 0.495, 0.012),
            location=(fx, G.CRANK_CENTER_Y, -0.160), mat_name="OilPanDark", col=col_block
        )
    # CutawayRed top sump rail along +X open rim
    G.make_box(
        "Engine_OilPan_CutRim", size=(0.014, 0.530, 0.016),
        location=(+0.056, G.CRANK_CENTER_Y, -0.128), mat_name="CutawayRed", col=col_block
    )

    # =========================================================================
    # 2. Four Honed Cutaway Cylinder Liners & Dedicated Combustion Glow Discs
    # =========================================================================
    glows = []
    for i, cy in enumerate(G.CYL_Y, start=1):
        # Back 196-deg honed steel sleeve open on +X with bright CutawayRed vertical edges
        G.make_cutaway_shell(
            f"Engine_CylinderLiner_{i}",
            r_outer_front=0.051, r_inner_front=0.043,
            depth=0.180, arc_start_deg=82.0, arc_end_deg=278.0,
            segments=14, axis="Z", location=(0.0, cy, 0.162),
            mat_body="HonedSteelLiner", mat_cut="CutawayRed", col=col_block
        )
        # Dedicated combustion glow chamber disc at top of bore (`Z = +0.232 .. +0.252`)
        # Mesh object directly named `Glow_{i}` so `drivetrainview.cpp` grabs `CombustionGlow_{i}` cleanly.
        glow_obj = G.make_cylinder(
            f"Glow_{i}", radius=0.0395, depth=0.020, segments=20, axis="Z",
            bevel=0.003, location=(0.0, cy, 0.242),
            mat_name=f"CombustionGlow_{i}", col=col_internals
        )
        glows.append(glow_obj)

    # =========================================================================
    # 3. Finned Cutaway Aluminum Cylinder Head, Exposed Valves, Springs & Spark Plugs
    # =========================================================================
    # Back half of cylinder head casting (-X behind the valves so +X opens 4 clear valve bays!)
    G.make_box(
        "Engine_CylHead_Back", size=(0.094, 0.528, 0.092),
        location=(-0.095, G.CRANK_CENTER_Y, 0.298), bevel=0.005, bevel_segs=1,
        mat_name="CastAluminumHead", col=col_block
    )
    # Lower combustion deck & upper cam deck plates framing the 4 open valve-spring bays
    G.make_box(
        "Engine_CylHead_LowerDeck", size=(0.158, 0.528, 0.014),
        location=(-0.062, G.CRANK_CENTER_Y, 0.258), bevel=0.002, bevel_segs=1,
        mat_name="CastAluminumHead", col=col_block
    )
    G.make_box(
        "Engine_CylHead_LowerDeck_CutRim", size=(0.010, 0.530, 0.015),
        location=(+0.018, G.CRANK_CENTER_Y, 0.258), mat_name="CutawayRed", col=col_block
    )
    G.make_box(
        "Engine_CylHead_UpperDeck", size=(0.140, 0.528, 0.012),
        location=(-0.072, G.CRANK_CENTER_Y, 0.340), bevel=0.002, bevel_segs=1,
        mat_name="CastAluminumHead", col=col_block
    )
    G.make_box(
        "Engine_CylHead_UpperDeck_CutRim", size=(0.010, 0.530, 0.013),
        location=(-0.001, G.CRANK_CENTER_Y, 0.340), mat_name="CutawayRed", col=col_block
    )
    # 5 vertical head-bay cutaway partition walls between cylinders (with crisp red front edges)
    for idx, my in enumerate(main_ys, start=1):
        G.make_box(
            f"Engine_CylHead_Web_{idx}", size=(0.068, 0.016, 0.082),
            location=(-0.016, my, 0.298), bevel=0.002, bevel_segs=1,
            mat_name="CastAluminumHead", col=col_block
        )
        G.make_box(
            f"Engine_CylHead_WebCut_{idx}", size=(0.009, 0.017, 0.082),
            location=(+0.018, my, 0.298), mat_name="CutawayRed", col=col_block
        )
    # Cast cooling fins along the rear -X exterior of the cylinder head
    for fi in range(4):
        fz = 0.264 + fi * 0.022
        G.make_box(
            f"Engine_CylHead_Fin_{fi+1}", size=(0.022, 0.515, 0.006),
            location=(-0.148, G.CRANK_CENTER_Y, fz), mat_name="CastAluminumHead", col=col_block
        )

    # Cutaway dark ribbed Valve Cover framing the overhead camshaft on -X
    G.make_box(
        "Engine_ValveCover_Back", size=(0.088, 0.520, 0.072),
        location=(-0.102, G.CRANK_CENTER_Y, 0.378), bevel=0.008, bevel_segs=1,
        mat_name="ValveCoverDark", col=col_block
    )
    G.make_box(
        "Engine_ValveCover_CutRim", size=(0.010, 0.522, 0.070),
        location=(-0.058, G.CRANK_CENTER_Y, 0.378), mat_name="CutawayRed", col=col_block
    )

    # 8 Overhead Valves + Coiled Valve Springs + 4 Spark Plugs with Red Coil Boots
    for i, cy in enumerate(G.CYL_Y, start=1):
        for v_idx, dy in enumerate((-0.022, +0.022), start=1):
            vx = -0.016
            vy = cy + dy
            # Valve tulip head sitting at chamber roof
            G.make_cylinder(
                f"Engine_ValveHead_{i}_{v_idx}", radius=0.014, depth=0.006, segments=14, axis="Z",
                location=(vx, vy, 0.252), mat_name="MachinedCrankSteel", col=col_block
            )
            # Valve stem rising cleanly into open valve bay up to cam lobe
            G.make_cylinder(
                f"Engine_ValveStem_{i}_{v_idx}", radius=0.0040, depth=0.098, segments=10, axis="Z",
                location=(vx, vy, 0.300), mat_name="MachinedCrankSteel", col=col_block
            )
            # Coiled golden valve spring & retainer cap fully visible inside cutaway bay
            G.make_coil_spring(
                f"Engine_ValveSpring_{i}_{v_idx}", coil_radius=0.0115, wire_radius=0.0025,
                length=0.052, turns=3.5, segs_per_turn=6, wire_segs=4, axis="Z",
                location=(vx, vy, 0.308), mat_name="BronzeBearing", col=col_block
            )
            G.make_cylinder(
                f"Engine_ValveRetainer_{i}_{v_idx}", radius=0.0135, depth=0.007, segments=12, axis="Z",
                location=(vx, vy, 0.340), mat_name="ForgedSteelRod", col=col_block
            )

        # Spark plug ceramic insulator & red ignition coil boot angled neatly from lower deck
        sp_rot = (0.0, math.radians(16.0), 0.0)
        G.make_cylinder(
            f"Engine_SparkPlug_{i}_Body", radius=0.0075, depth=0.056, segments=12, axis="Z",
            location=(+0.010, cy, 0.292), rotation=sp_rot,
            mat_name="SparkPlugCeramic", col=col_block
        )
        G.make_cylinder(
            f"Engine_SparkPlug_{i}_Boot", radius=0.0115, depth=0.044, segments=12, axis="Z",
            location=(+0.020, cy, 0.336), rotation=sp_rot,
            mat_name="IgnitionBootRed", col=col_block
        )

    # 5 Machined Aluminum Camshaft Bearing Bridges
    for idx, my in enumerate(main_ys, start=1):
        G.make_box(
            f"Engine_CamTower_{idx}", size=(0.052, 0.016, 0.040),
            location=(-0.032, my, 0.356), bevel=0.002, bevel_segs=1,
            mat_name="CastAluminumHead", col=col_block
        )

    # =========================================================================
    # 4. Sculpted Intake Manifold & 4-into-1 Exhaust Header (on -X side only)
    # =========================================================================
    # Cast aluminum intake plenum & throttle body on -X upper flank
    G.make_cylinder(
        "Engine_Intake_Plenum", radius=0.034, depth=0.460, segments=16, axis="Y",
        bevel=0.004, location=(-0.215, G.CRANK_CENTER_Y, 0.348),
        mat_name="IntakeAluminum", col=col_block
    )
    G.make_cylinder(
        "Engine_ThrottleBody", radius=0.026, depth=0.055, segments=14, axis="Y",
        location=(-0.215, 0.675, 0.348), mat_name="MachinedCrankSteel", col=col_block
    )
    for i, cy in enumerate(G.CYL_Y, start=1):
        # Swept intake runner from cylinder head (-0.135, 0.305) up into plenum (-0.215, 0.348)
        pts_in = [
            (-0.125, cy, 0.302),
            (-0.172, cy, 0.306),
            (-0.205, cy, 0.324),
            (-0.215, cy, 0.348),
        ]
        G.make_tube_along_points(
            f"Engine_IntakeRunner_{i}", pts_in, radius=0.018, segments=10,
            mat_name="IntakeAluminum", col=col_block
        )

        # Swept 4-into-1 heat-tinted exhaust header pipe down to lower rear collector
        pts_ex = [
            (-0.128, cy, 0.258),
            (-0.188, cy, 0.244),
            (-0.216, cy - 0.035, 0.175),
            (-0.205, 0.185, 0.082),
        ]
        G.make_tube_along_points(
            f"Engine_ExhaustHeader_{i}", pts_ex, radius=0.0155, segments=10,
            mat_name="ExhaustHeatSteel", col=col_block
        )
    # Exhaust 4-into-1 collector stub
    G.make_cylinder(
        "Engine_ExhaustCollector", radius=0.028, depth=0.095, segments=14, axis="Y",
        location=(-0.205, 0.155, 0.082), mat_name="ExhaustHeatSteel", col=col_block
    )

    # =========================================================================
    # 5. Crankshaft (pivoted at Blender (0.0, +0.430, 0.0), zero rotation)
    # =========================================================================
    crank_pivot = G.make_empty("Crankshaft", location=(0.0, G.CRANK_CENTER_Y, 0.0), col=col_internals)

    # 5 main bearing journals + front nose + rear flywheel hub flange
    for idx, my in enumerate(main_ys, start=1):
        G.make_cylinder(
            f"Crank_MainJournal_{idx}", radius=0.0225, depth=0.032, segments=18, axis="Y",
            location=(0.0, my - G.CRANK_CENTER_Y, 0.0),
            mat_name="MachinedCrankSteel", col=col_internals, parent=crank_pivot
        )
    # Front nose shaft reaching timing sprocket & harmonic damper
    G.make_cylinder(
        "Crank_FrontNose", radius=0.019, depth=0.085, segments=16, axis="Y",
        location=(0.0, 0.715 - G.CRANK_CENTER_Y, 0.0),
        mat_name="MachinedCrankSteel", col=col_internals, parent=crank_pivot
    )
    # Rear crankshaft flange connecting directly to flywheel / flexplate
    G.make_cylinder(
        "Crank_RearFlangeShaft", radius=0.024, depth=0.082, segments=18, axis="Y",
        location=(0.0, 0.140 - G.CRANK_CENTER_Y, 0.0),
        mat_name="MachinedCrankSteel", col=col_internals, parent=crank_pivot
    )
    G.make_cylinder(
        "Crank_RearFlangeDisc", radius=0.044, depth=0.016, segments=20, axis="Y",
        location=(0.0, 0.112 - G.CRANK_CENTER_Y, 0.0),
        mat_name="CrankWebDark", col=col_internals, parent=crank_pivot
    )

    # 4 crankpins & 8 sculpted counterweighted crank webs (0 / 180 / 180 / 0 deg)
    for i, (cy, phase) in enumerate(zip(G.CYL_Y, G.CRANK_PHASE), start=1):
        ly = cy - G.CRANK_CENTER_Y
        dir_sign = math.cos(phase)  # +1, -1, -1, +1
        G.make_cylinder(
            f"Crank_Pin_{i}", radius=0.018, depth=0.046, segments=16, axis="Y",
            location=(0.0, ly, dir_sign * G.CRANK_R),
            mat_name="MachinedCrankSteel", col=col_internals, parent=crank_pivot
        )
        _build_crank_web(f"Crank_Web_{i}F", dir_sign, ly + 0.028, crank_pivot, col_internals)
        _build_crank_web(f"Crank_Web_{i}R", dir_sign, ly - 0.028, crank_pivot, col_internals)

    # Front 16-tooth timing sprocket & harmonic balancer pulley on Crankshaft
    G.make_helical_gear(
        "Crank_TimingSprocket", n_teeth=16, pitch_radius=0.032, face_width=0.020,
        bore_radius=0.017, helix_deg=0.0, recess_web=False,
        location=(0.0, 0.722 - G.CRANK_CENTER_Y, 0.0),
        mat_name="MachinedCrankSteel", col=col_internals, parent=crank_pivot
    )
    G.make_cylinder(
        "Crank_HarmonicDamper", radius=0.052, depth=0.018, segments=24, axis="Y",
        bevel=0.002, location=(0.0, 0.748 - G.CRANK_CENTER_Y, 0.0),
        mat_name="OilPanDark", col=col_internals, parent=crank_pivot
    )

    # =========================================================================
    # 6. Overhead Camshaft (pivoted at (-0.022, +0.430, +0.368), 0.5x crank)
    # =========================================================================
    cam_pivot = G.make_empty("Camshaft", location=(-0.022, G.CRANK_CENTER_Y, 0.368), col=col_internals)
    G.make_cylinder(
        "Cam_ShaftBar", radius=0.0125, depth=0.555, segments=16, axis="Y",
        location=(0.0, 0.456 - G.CRANK_CENTER_Y, 0.0),
        mat_name="MachinedCrankSteel", col=col_internals, parent=cam_pivot
    )
    # 8 phased egg-shaped cam lobes (1-3-4-2 four-stroke timing)
    cam_base_angles = (0.0, 1.5 * math.pi, 0.5 * math.pi, math.pi)
    for i, (cy, base_a) in enumerate(zip(G.CYL_Y, cam_base_angles), start=1):
        ly = cy - G.CRANK_CENTER_Y
        _build_cam_lobe(f"Cam_Lobe_{i}_In", ly - 0.021, base_a - 0.45, cam_pivot, col_internals)
        _build_cam_lobe(f"Cam_Lobe_{i}_Ex", ly + 0.021, base_a + 1.35, cam_pivot, col_internals)

    # 32-tooth overhead camshaft timing sprocket (exact 2:1 ratio with crank sprocket!)
    G.make_helical_gear(
        "Cam_TimingSprocket", n_teeth=32, pitch_radius=0.062, face_width=0.020,
        bore_radius=0.012, helix_deg=0.0, recess_web=True,
        location=(0.0, 0.722 - G.CRANK_CENTER_Y, 0.0),
        mat_name="BronzeBearing", col=col_internals, parent=cam_pivot
    )

    # Static front timing belt + tensioner pulley linking crank & cam sprockets
    _build_timing_belt(col_block)

    # =========================================================================
    # 7. Four Pistons & Forged I-Beam Connecting Rods
    # =========================================================================
    pistons, rods = [], []
    for i, (cy, phase) in enumerate(zip(G.CYL_Y, G.CRANK_PHASE), start=1):
        p_piv, r_piv = _build_piston_assembly(i, cy, phase, col_internals)
        pistons.append(p_piv)
        rods.append(r_piv)

    return {
        "Crankshaft": crank_pivot,
        "Camshaft": cam_pivot,
        "Pistons": pistons,
        "Rods": rods,
        "Glows": glows,
    }
