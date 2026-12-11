#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Headless Blender builder for DriveSim 3.0.0 new 3D vehicles:
  1. kastenwagen  — Euro 3.5t High-Roof Cargo Panel Van (sliding right door + hollow walkable cargo bay)
  2. offroad_4x4  — Lifted Expedition 4x4 Scout (winch bumper, snorkel, roof rack, solid axles, mud lugs)
  3. offroad_6x6  — Heavy 6x6 Taiga Timber / Utility Truck (3 portal axles, flatbed + bolsters, snorkel, winch)
  4. offroad_8x8  — Super-Heavy 8x8 Recovery / Arctic Rig (4 axles / 8 mud tires, double cab, recovery deck)

Blender coordinate system (matches all driving-simulator.blend vehicles):
  +Y = forward (front bumper), -Y = rear
  +X = right (passenger / sliding door), -X = left (driver LHD)
  +Z = up (road surface at Z = 0.0)
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_ROOT = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(OUT_ROOT, "export")
RENDER_DIR = os.path.join(OUT_ROOT, "renders")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, rgba, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.diffuse_color = (rgba[0], rgba[1], rgba[2], alpha)
    m.metallic = metallic
    m.roughness = roughness
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if alpha < 0.999 and "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
            m.blend_method = "BLEND" if hasattr(m, "blend_method") else "OPAQUE"
        if emission and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


def common_materials(paint_rgba):
    return {
        "paint": make_mat("Paint", paint_rgba, metallic=0.18, roughness=0.26),
        "dark_trim": make_mat("Black_Plastic_Trim", (0.07, 0.075, 0.08), metallic=0.04, roughness=0.68),
        "rubber": make_mat("Tire_Rubber", (0.045, 0.045, 0.048), metallic=0.0, roughness=0.84),
        "steel": make_mat("Chassis_Steel", (0.14, 0.15, 0.16), metallic=0.72, roughness=0.52),
        "steel_bright": make_mat("Steel_Machined", (0.58, 0.60, 0.63), metallic=0.85, roughness=0.30),
        "chrome": make_mat("Chrome", (0.86, 0.88, 0.90), metallic=0.96, roughness=0.10),
        "alloy": make_mat("Wheel_Alloy", (0.72, 0.74, 0.76), metallic=0.82, roughness=0.28),
        "wheel_dark": make_mat("Wheel_Steel_Dark", (0.18, 0.19, 0.21), metallic=0.70, roughness=0.42),
        "red_accent": make_mat("Red_Accent", (0.76, 0.09, 0.08), metallic=0.35, roughness=0.34),
        "yellow_accent": make_mat("Yellow_Accent", (0.86, 0.64, 0.07), metallic=0.15, roughness=0.36),
        "interior": make_mat("Interior_Dark", (0.11, 0.115, 0.125), metallic=0.0, roughness=0.78),
        "seat": make_mat("Seat_Fabric", (0.17, 0.18, 0.20), metallic=0.0, roughness=0.86),
        "cargo_floor": make_mat("Cargo_Plywood", (0.31, 0.24, 0.17), metallic=0.0, roughness=0.82),
        "cargo_wall": make_mat("Cargo_Steel", (0.64, 0.65, 0.66), metallic=0.22, roughness=0.58),
        "wood_log": make_mat("Timber_Log", (0.34, 0.21, 0.11), metallic=0.0, roughness=0.88),
        "glass": make_mat("Window_Glass", (0.14, 0.20, 0.24), metallic=0.10, roughness=0.08, alpha=0.36),
        "headlight": make_mat("Headlight_Lens", (0.94, 0.95, 0.90), metallic=0.05, roughness=0.10, emission=(1.0, 0.97, 0.86), emission_strength=1.4),
        "taillight": make_mat("Taillight_Red", (0.74, 0.05, 0.04), metallic=0.05, roughness=0.18, emission=(0.85, 0.06, 0.04), emission_strength=0.9),
        "amber": make_mat("Indicator_Amber", (0.86, 0.42, 0.03), metallic=0.05, roughness=0.20, emission=(0.95, 0.48, 0.04), emission_strength=0.6),
        "reverse": make_mat("Reverse_White", (0.88, 0.90, 0.92), metallic=0.05, roughness=0.18),
        "mirror": make_mat("Mirror_Glass", (0.82, 0.85, 0.88), metallic=0.96, roughness=0.05),
        "navscreen": make_mat("NavScreen_Mat", (0.06, 0.09, 0.13), metallic=0.0, roughness=0.18, emission=(0.10, 0.18, 0.26), emission_strength=0.6),
        "plate": make_mat("License_Plate", (0.93, 0.93, 0.91), metallic=0.02, roughness=0.35),
        "decal_brand": make_mat("DriveSim_Decal", (0.11, 0.26, 0.56), metallic=0.08, roughness=0.32),
        "engine_alu": make_mat("Engine_Alloy", (0.48, 0.50, 0.52), metallic=0.78, roughness=0.40),
        "radiator": make_mat("Radiator_Core", (0.16, 0.17, 0.18), metallic=0.65, roughness=0.55),
        "rust_exhaust": make_mat("Exhaust_Steel", (0.36, 0.32, 0.28), metallic=0.72, roughness=0.52),
    }


def link_obj(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.22
    e.location = loc
    return link_obj(e, parent)


def to_local(world_pt, parent):
    if parent is None:
        return Vector(world_pt)
    # parent is placed via static translation hierarchy
    inv = Vector((0.0, 0.0, 0.0))
    p = parent
    while p is not None:
        inv += p.location
        p = p.parent
    return Vector(world_pt) - inv


def add_box(name, center, size, mat, parent=None, rot=(0, 0, 0), bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = to_local(center, parent)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    return link_obj(obj, parent)


def add_cyl(name, center, radius, depth, mat, parent=None, segs=24, axis="Z", rot=(0, 0, 0), bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-4 or abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = to_local(center, parent)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return link_obj(obj, parent)


def add_extruded_profile_x(name, yz_pts, x_min, x_max, mat, parent=None, bevel=0.015):
    """Extrude a 2D (y, z) closed profile along X from x_min to x_max (world coords)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    cx = 0.5 * (x_min + x_max)
    cy = sum(p[0] for p in yz_pts) / len(yz_pts)
    cz = sum(p[1] for p in yz_pts) / len(yz_pts)
    hx = 0.5 * (x_max - x_min)
    v_l = [bm.verts.new((-hx, y - cy, z - cz)) for (y, z) in yz_pts]
    v_r = [bm.verts.new((+hx, y - cy, z - cz)) for (y, z) in yz_pts]
    n = len(yz_pts)
    bm.faces.new(list(reversed(v_l)))
    bm.faces.new(v_r)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = to_local((cx, cy, cz), parent)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    return link_obj(obj, parent)


def build_wheel(prefix, center, radius, width, mats, steer=False, knobby=False, rim_mat=None):
    """Build articulated wheel assembly with Steer/Spin pivots, rotor/caliper, rim, bolts & mud lugs."""
    rim_m = rim_mat or mats["alloy"]
    x, y, z = center
    side = 1.0 if x > 0 else -1.0
    if steer:
        steer_p = make_empty(f"Wheel_{prefix}_Steer_Pivot", (x, y, z))
        spin_p = make_empty(f"Wheel_{prefix}_Spin_Pivot", (0.0, 0.0, 0.0), parent=steer_p)
    else:
        steer_p = None
        spin_p = make_empty(f"Wheel_{prefix}_Spin_Pivot", (x, y, z))

    # Brake disc + caliper (on non-spinning steer pivot or world)
    brake_parent = steer_p
    add_cyl(f"Wheel_{prefix}_BrakeRotor", (x - side * width * 0.22, y, z), radius * 0.46, 0.032, mats["steel_bright"], brake_parent, segs=20, axis="X")
    add_box(f"Wheel_{prefix}_Caliper", (x - side * width * 0.22, y - radius * 0.26, z + radius * 0.14), (0.09, 0.14, 0.12), mats["red_accent"], brake_parent, bevel=0.01)

    # Tire carcass (torus-like profile via single beveled cylinder + recessed sidewall)
    add_cyl(f"Wheel_{prefix}_Tire", (x, y, z), radius, width, mats["rubber"], spin_p, segs=28, axis="X", bevel=min(0.045, width * 0.18))
    # Deep off-road knobby tread lugs
    if knobby:
        lug_count = 18 if radius > 0.50 else 16
        lug_w = width * 0.42
        lug_h = 0.026 if radius > 0.50 else 0.020
        lug_l = (2.0 * math.pi * radius / lug_count) * 0.46
        mesh = bpy.data.meshes.new(f"Wheel_{prefix}_Lugs")
        bm = bmesh.new()
        for k in range(lug_count):
            ang = (k / lug_count) * 2.0 * math.pi
            for row in (-1, 1):
                a2 = ang + (0.5 * math.pi / lug_count if row > 0 else 0.0)
                ry = math.cos(a2) * (radius + lug_h * 0.35)
                rz = math.sin(a2) * (radius + lug_h * 0.35)
                rx = row * width * 0.24
                m = Matrix.Translation((rx, ry, rz)) @ Matrix.Rotation(a2, 4, "X")
                res = bmesh.ops.create_cube(bm, size=1.0)
                bmesh.ops.scale(bm, vec=Vector((lug_w, lug_h, lug_l)), verts=res["verts"])
                bmesh.ops.transform(bm, matrix=m, verts=res["verts"])
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        lug_obj = bpy.data.objects.new(f"Wheel_{prefix}_Lugs", mesh)
        lug_obj.location = (0, 0, 0)
        lug_obj.data.materials.append(mats["rubber"])
        link_obj(lug_obj, spin_p)

    # Rim barrel + dish + hub cap + 6 lug nuts (clearly visible on outer face)
    rim_r = radius * 0.56
    add_cyl(f"Wheel_{prefix}_RimBarrel", (x, y, z), rim_r, width * 0.96, rim_m, spin_p, segs=22, axis="X")
    add_cyl(f"Wheel_{prefix}_RimFace", (x + side * width * 0.44, y, z), rim_r * 0.90, 0.06, rim_m, spin_p, segs=20, axis="X")
    add_cyl(f"Wheel_{prefix}_Hub", (x + side * width * 0.49, y, z), rim_r * 0.30, 0.07, mats["dark_trim"], spin_p, segs=14, axis="X")
    for b in range(6):
        ba = b * (2.0 * math.pi / 6.0)
        by = y + math.cos(ba) * rim_r * 0.48
        bz = z + math.sin(ba) * rim_r * 0.48
        add_cyl(f"Wheel_{prefix}_Lug_{b}", (x + side * width * 0.48, by, bz), 0.016, 0.04, mats["chrome"], spin_p, segs=6, axis="X")


def build_steering_and_cab_common(x_drv, y_dash, z_floor, w_cab, mats):
    """Build steering wheel pivot, driver/passenger seats, dashboard & NavScreen."""
    # Dashboard beam
    add_box("Interior_Dash", (0.0, y_dash, z_floor + 0.66), (w_cab - 0.18, 0.44, 0.34), mats["interior"], bevel=0.025)
    add_box("Interior_InstrumentHood", (x_drv, y_dash - 0.06, z_floor + 0.86), (0.48, 0.32, 0.14), mats["interior"], bevel=0.02)
    # NavScreen facing driver (-Y in Blender = rear/towards driver)
    add_box("Interior_NavBezel", (0.0, y_dash - 0.21, z_floor + 0.69), (0.28, 0.04, 0.18), mats["dark_trim"], bevel=0.008)
    add_box("NavScreen", (0.0, y_dash - 0.232, z_floor + 0.69), (0.23, 0.01, 0.14), mats["navscreen"])

    # Steering wheel pivot (tilted toward driver)
    sw_pos = (x_drv, y_dash - 0.36, z_floor + 0.72)
    sw_p = make_empty("SteeringWheel_Pivot", sw_pos)
    add_cyl("SteeringWheel_Column", (x_drv, y_dash - 0.20, z_floor + 0.68), 0.036, 0.36, mats["dark_trim"], None, segs=12, axis="Y", rot=(0.24, 0, 0))
    # Rim torus via 16-segment ring
    mesh = bpy.data.meshes.new("SteeringWheel_Rim")
    bm = bmesh.new()
    segs = 20
    R = 0.185
    r = 0.018
    for i in range(segs):
        a0 = i * 2.0 * math.pi / segs
        a1 = (i + 1) * 2.0 * math.pi / segs
        c0 = Vector((math.cos(a0) * R, 0, math.sin(a0) * R))
        c1 = Vector((math.cos(a1) * R, 0, math.sin(a1) * R))
        mid = 0.5 * (c0 + c1)
        seg_len = (c1 - c0).length * 1.08
        rot_m = Matrix.Rotation(-(a0 + a1) * 0.5, 4, "Y")
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector((r * 1.9, r * 1.9, seg_len)), verts=res["verts"])
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot_m, verts=res["verts"])
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(0.32, 3, "X"), verts=bm.verts)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    rim = bpy.data.objects.new("SteeringWheel_Rim", mesh)
    rim.data.materials.append(mats["dark_trim"])
    link_obj(rim, sw_p)
    add_cyl("SteeringWheel_Hub", sw_pos, 0.065, 0.05, mats["interior"], sw_p, segs=16, axis="Y", rot=(0.32, 0, 0))
    add_box("SteeringWheel_SpokeH", sw_pos, (0.32, 0.025, 0.032), mats["interior"], sw_p, rot=(0.32, 0, 0))

    # Front seats (driver & passenger)
    for tag, sx in (("FL", x_drv), ("FR", -x_drv)):
        sy = y_dash - 0.78
        add_box(f"Seat_{tag}_Cushion", (sx, sy, z_floor + 0.34), (0.48, 0.48, 0.13), mats["seat"], bevel=0.03)
        add_box(f"Seat_{tag}_Back", (sx, sy - 0.22, z_floor + 0.68), (0.46, 0.12, 0.58), mats["seat"], rot=(0.16, 0, 0), bevel=0.03)
        add_box(f"Seat_{tag}_Headrest", (sx, sy - 0.28, z_floor + 1.04), (0.24, 0.10, 0.17), mats["seat"], bevel=0.025)
        add_box(f"Seat_{tag}_Base", (sx, sy, z_floor + 0.14), (0.38, 0.38, 0.26), mats["steel"])


def build_kastenwagen():
    """Build Euro 3.5t High-Roof Cargo Panel Van (Kastenwagen) with hollow cargo bay & sliding right door."""
    clear_scene()
    mats = common_materials((0.92, 0.93, 0.94))  # crisp German utility Arctic White

    L = 5.65
    W = 1.99
    HW = W * 0.5          # 0.995
    H_ROOF = 2.58
    Y_FRONT = L * 0.5     # +2.825
    Y_REAR = -L * 0.5     # -2.825
    Y_FA = 1.825
    Y_RA = -1.725
    WR = 0.375
    Z_FLOOR = 0.56        # low commercial loading floor
    Z_ROOF_IN = 2.46      # 1.90 m standable headroom!
    Y_B_PILLAR = 0.62     # behind cab doors
    Y_SLIDE_REAR = -0.82  # wide 1.44m right sliding cargo door opening!

    # --- Chassis & Underbody ---
    for sx in (-0.42, 0.42):
        add_box(f"Chassis_Rail_{'R' if sx > 0 else 'L'}", (sx, -0.05, 0.36), (0.11, 5.15, 0.14), mats["steel"])
    for cy in (-2.4, -1.7, -0.5, 0.7, 1.8, 2.5):
        add_box(f"Chassis_Cross_{int((cy+3)*10)}", (0.0, cy, 0.35), (0.95, 0.10, 0.10), mats["steel"])
    add_cyl("Rear_Axle_Tube", (0.0, Y_RA, WR), 0.065, 1.62, mats["steel"], axis="X", segs=14)
    add_cyl("Rear_Diff_Housing", (0.0, Y_RA, WR), 0.15, 0.26, mats["steel"], axis="Y", segs=16)
    add_box("Exhaust_Pipe", (-0.52, -0.45, 0.30), (0.07, 3.20, 0.07), mats["rust_exhaust"])
    add_cyl("Exhaust_Muffler", (-0.52, -1.10, 0.32), 0.11, 0.72, mats["rust_exhaust"], axis="Y", segs=14)
    add_box("Fuel_Tank", (0.52, -0.35, 0.36), (0.34, 1.05, 0.24), mats["dark_trim"], bevel=0.02)

    # --- Engine bay (under opening hood) ---
    add_box("Engine_Block_TDI", (0.0, 2.02, 0.68), (0.48, 0.62, 0.48), mats["engine_alu"], bevel=0.02)
    add_box("Engine_ValveCover", (0.0, 2.02, 0.96), (0.38, 0.56, 0.10), mats["dark_trim"], bevel=0.015)
    add_box("Radiator_Front", (0.0, 2.54, 0.76), (0.86, 0.09, 0.50), mats["radiator"])
    add_box("Battery_Box", (-0.56, 2.18, 0.78), (0.24, 0.32, 0.24), mats["dark_trim"])
    add_box("Airbox_Intake", (0.54, 2.24, 0.84), (0.28, 0.34, 0.22), mats["dark_trim"])

    # --- Floor & Hollow Walkable Cargo Bay ---
    add_box("Cargo_Floor_Main", (0.0, -0.50, Z_FLOOR), (W - 0.14, 4.42, 0.08), mats["cargo_floor"])
    # Corrugated ribs on floor
    for rx in (-0.72, -0.48, -0.24, 0.0, 0.24, 0.48, 0.72):
        add_box(f"Cargo_Rib_{int((rx+1)*10)}", (rx, -1.08, Z_FLOOR + 0.048), (0.04, 3.30, 0.018), mats["steel"])
    # Wheel arch inner boxes inside cargo bay
    for sx in (-1, 1):
        add_box(f"Cargo_ArchBox_{'R' if sx > 0 else 'L'}", (sx * (HW - 0.20), Y_RA, Z_FLOOR + 0.22), (0.34, 0.92, 0.38), mats["cargo_wall"], bevel=0.02)
    # Partition bulkhead between cab and cargo bay (with glazed pass-through window)
    add_box("Bulkhead_Lower", (0.0, Y_B_PILLAR - 0.06, Z_FLOOR + 0.52), (W - 0.16, 0.07, 1.00), mats["cargo_wall"])
    add_box("Bulkhead_Left", (-0.64, Y_B_PILLAR - 0.06, Z_FLOOR + 1.44), (0.58, 0.07, 0.86), mats["cargo_wall"])
    add_box("Bulkhead_Right", (0.64, Y_B_PILLAR - 0.06, Z_FLOOR + 1.44), (0.58, 0.07, 0.86), mats["cargo_wall"])
    add_box("Bulkhead_Top", (0.0, Y_B_PILLAR - 0.06, Z_ROOF_IN - 0.12), (W - 0.16, 0.07, 0.24), mats["cargo_wall"])
    add_box("Cargo_Dome_Light", (0.0, -1.10, Z_ROOF_IN - 0.03), (0.28, 0.14, 0.04), mats["headlight"])

    # --- Exterior Body Shell (hollow left wall, right wall behind sliding door, high roof, front nose) ---
    wall_t = 0.075
    # Full solid left cargo wall (from B-pillar to rear corner)
    add_box("Body_Left_CargoWall", (-HW + wall_t * 0.5, (Y_B_PILLAR + Y_REAR) * 0.5, 1.50), (wall_t, Y_B_PILLAR - Y_REAR - 0.06, 1.88), mats["paint"], bevel=0.02)
    # Left wall interior steel ribs
    for ry in (-2.4, -1.6, -0.8, 0.0):
        add_box(f"Cargo_WallRib_L_{int((ry+3)*10)}", (-HW + 0.09, ry, 1.50), (0.04, 0.07, 1.78), mats["cargo_wall"])
    # Right cargo wall BEHIND sliding door opening (from Y_SLIDE_REAR to Y_REAR)
    add_box("Body_Right_RearWall", (HW - wall_t * 0.5, (Y_SLIDE_REAR + Y_REAR) * 0.5, 1.50), (wall_t, Y_SLIDE_REAR - Y_REAR - 0.06, 1.88), mats["paint"], bevel=0.02)
    # Right sliding door sill + upper roof cantrail
    add_box("Body_Right_SlideSill", (HW - wall_t * 0.5, (Y_B_PILLAR + Y_SLIDE_REAR) * 0.5, 0.44), (wall_t + 0.02, Y_B_PILLAR - Y_SLIDE_REAR + 0.04, 0.24), mats["paint"], bevel=0.012)
    add_box("Body_Right_SlideHeader", (HW - wall_t * 0.5, (Y_B_PILLAR + Y_SLIDE_REAR) * 0.5, 2.40), (wall_t + 0.02, Y_B_PILLAR - Y_SLIDE_REAR + 0.08, 0.24), mats["paint"], bevel=0.015)
    # Visible exterior chrome sliding rail along right rear flank!
    add_box("SlideDoor_GuideRail_R", (HW + 0.018, -1.80, 1.32), (0.028, 1.86, 0.048), mats["chrome"], bevel=0.005)
    # Black body side rubbing strips
    add_box("RubStrip_Left", (-HW - 0.012, -1.08, 0.72), (0.025, 3.36, 0.16), mats["dark_trim"], bevel=0.006)
    add_box("RubStrip_RightRear", (HW + 0.012, -1.80, 0.72), (0.025, 1.92, 0.16), mats["dark_trim"], bevel=0.006)

    # High-Roof vaulted canopy (sloped aero brow over cab + flat high roof over cargo bay)
    roof_pts = [
        (Y_REAR + 0.05, 2.42),
        (Y_REAR + 0.12, H_ROOF),
        (1.00, H_ROOF),
        (1.36, 2.38),
        (1.52, 2.13),
        (1.46, 2.08),
        (1.06, 2.42),
    ]
    add_extruded_profile_x("Body_HighRoof", roof_pts, -HW + 0.04, HW - 0.04, mats["paint"], bevel=0.03)

    # Cab sills, front fenders, A-pillars, B-pillars, C-pillars, D-pillars
    for sx in (-1, 1):
        side_t = "R" if sx > 0 else "L"
        add_box(f"Body_CabSill_{side_t}", (sx * (HW - 0.05), 1.15, 0.42), (0.12, 1.12, 0.22), mats["paint"], bevel=0.015)
        add_box(f"Body_FrontFender_{side_t}", (sx * (HW - 0.055), 2.18, 0.88), (0.11, 1.18, 0.72), mats["paint"], bevel=0.022)
        add_box(f"Body_WheelArchFlare_F{side_t}", (sx * (HW + 0.015), Y_FA, 0.72), (0.04, 0.92, 0.12), mats["dark_trim"], bevel=0.012)
        add_box(f"Body_WheelArchFlare_R{side_t}", (sx * (HW + 0.015), Y_RA, 0.72), (0.04, 0.94, 0.12), mats["dark_trim"], bevel=0.012)
        # A-pillar angled back (+X tilts +Z toward -Y in Blender)
        add_box(f"Body_APillar_{side_t}", (sx * (HW - 0.05), 1.66, 1.72), (0.09, 0.11, 0.92), mats["paint"], rot=(+0.44, 0, 0), bevel=0.012)
        # B-pillar
        add_box(f"Body_BPillar_{side_t}", (sx * (HW - 0.05), Y_B_PILLAR, 1.48), (0.09, 0.14, 1.94), mats["paint"], bevel=0.012)
        # High-roof side fairing cleanly matching the sloped brow trapezoid above the cab door
        brow_side = [(Y_B_PILLAR - 0.04, 2.12), (1.46, 2.12), (1.02, 2.52), (Y_B_PILLAR - 0.04, 2.52)]
        x0 = (HW - 0.09) if sx > 0 else (-HW + 0.01)
        x1 = (HW - 0.01) if sx > 0 else (-HW + 0.09)
        add_extruded_profile_x(f"Body_CabHeader_{side_t}", brow_side, x0, x1, mats["paint"], bevel=0.012)
        # D-pillar rear corner
        add_box(f"Body_DPillar_{side_t}", (sx * (HW - 0.06), Y_REAR + 0.08, 1.50), (0.12, 0.14, 1.94), mats["paint"], bevel=0.018)

    # Rear top header above barn doors + rear bumper step
    add_box("Body_RearHeader", (0.0, Y_REAR + 0.07, 2.40), (W - 0.08, 0.12, 0.24), mats["paint"], bevel=0.015)
    add_box("Bumper_Rear", (0.0, Y_REAR - 0.02, 0.44), (W + 0.02, 0.18, 0.24), mats["dark_trim"], bevel=0.02)
    add_box("Bumper_Rear_Step", (0.0, Y_REAR - 0.10, 0.36), (1.28, 0.14, 0.06), mats["steel"])
    # Tall commercial vertical rear taillights
    for sx in (-1, 1):
        side_t = "R" if sx > 0 else "L"
        add_box(f"Taillight_Housing_{side_t}", (sx * (HW - 0.06), Y_REAR - 0.01, 0.96), (0.11, 0.06, 0.56), mats["dark_trim"], bevel=0.01)
        add_box(f"Taillight_Red_{side_t}", (sx * (HW - 0.06), Y_REAR - 0.032, 1.10), (0.09, 0.03, 0.22), mats["taillight"])
        add_box(f"Taillight_Amber_{side_t}", (sx * (HW - 0.06), Y_REAR - 0.032, 0.90), (0.09, 0.03, 0.12), mats["amber"])
        add_box(f"Taillight_Rev_{side_t}", (sx * (HW - 0.06), Y_REAR - 0.032, 0.76), (0.09, 0.03, 0.10), mats["reverse"])

    # Front nose: bumper, slotted grille, twin headlights, cowl & windscreen
    add_box("Bumper_Front", (0.0, Y_FRONT - 0.03, 0.48), (W + 0.02, 0.24, 0.32), mats["dark_trim"], bevel=0.028)
    add_box("Plate_Front", (0.0, Y_FRONT + 0.092, 0.46), (0.52, 0.015, 0.11), mats["plate"])
    add_box("Grille_Surround", (0.0, Y_FRONT - 0.05, 0.86), (1.06, 0.08, 0.34), mats["dark_trim"], bevel=0.015)
    for gs in range(4):
        add_box(f"Grille_Slat_{gs}", (0.0, Y_FRONT - 0.02, 0.74 + gs * 0.075), (0.98, 0.03, 0.025), mats["steel_bright"])
    for sx in (-1, 1):
        side_t = "R" if sx > 0 else "L"
        add_box(f"Headlight_{side_t}", (sx * 0.72, Y_FRONT - 0.05, 0.88), (0.34, 0.10, 0.24), mats["headlight"], bevel=0.015)
        add_box(f"TurnLamp_F_{side_t}", (sx * 0.92, Y_FRONT - 0.09, 0.88), (0.10, 0.14, 0.22), mats["amber"], bevel=0.012)
    add_box("Cowl_Panel", (0.0, 1.94, 1.28), (W - 0.12, 0.22, 0.12), mats["dark_trim"], bevel=0.015)
    add_box("Windscreen_Glass", (0.0, 1.66, 1.72), (W - 0.18, 0.03, 0.88), mats["glass"], rot=(+0.44, 0, 0))

    # --- Articulated Hood_Pivot (slopes down forward = -X rotation around +X) ---
    hood_p = make_empty("Hood_Pivot", (0.0, 1.94, 1.26))
    add_box("Hood_Outer_Skin", (0.0, 2.36, 1.15), (W - 0.22, 0.88, 0.08), mats["paint"], hood_p, rot=(-0.24, 0, 0), bevel=0.022)
    add_box("Hood_Decal_DriveSim", (0.0, 2.62, 1.13), (0.64, 0.14, 0.012), mats["decal_brand"], hood_p, rot=(-0.24, 0, 0))

    # --- Articulated Front Cab Doors (Door_FL_Pivot, Door_FR_Pivot) ---
    for tag, sx in (("FL", -1), ("FR", 1)):
        dp = make_empty(f"Door_{tag}_Pivot", (sx * (HW - 0.04), 1.68, 1.02))
        add_box(f"Door_{tag}_Outer_Skin", (sx * (HW - 0.04), 1.18, 0.92), (0.07, 1.02, 0.78), mats["paint"], dp, bevel=0.015)
        add_box(f"Door_{tag}_InnerCard", (sx * (HW - 0.09), 1.18, 0.92), (0.04, 0.94, 0.68), mats["interior"], dp, bevel=0.01)
        add_box(f"Door_{tag}_RubStrip", (sx * (HW + 0.008), 1.18, 0.72), (0.025, 0.98, 0.16), mats["dark_trim"], dp, bevel=0.005)
        add_box(f"Door_{tag}_Decal_DriveSim", (sx * (HW + 0.004), 1.18, 1.02), (0.01, 0.62, 0.14), mats["decal_brand"], dp)
        add_box(f"Door_{tag}_WindowFrame_Rear", (sx * (HW - 0.04), 0.70, 1.72), (0.06, 0.07, 0.84), mats["paint"], dp, bevel=0.008)
        add_box(f"Door_{tag}_WindowFrame_Top", (sx * (HW - 0.04), 1.10, 2.12), (0.06, 0.86, 0.07), mats["paint"], dp, bevel=0.008)
        add_box(f"Door_{tag}_Handle", (sx * (HW + 0.018), 0.79, 1.06), (0.032, 0.05, 0.16), mats["dark_trim"], dp, bevel=0.006)
        # Commercial twin-arm side mirror
        add_box(f"Door_{tag}_MirrorArm_Top", (sx * (HW + 0.09), 1.56, 1.52), (0.18, 0.03, 0.03), mats["dark_trim"], dp)
        add_box(f"Door_{tag}_MirrorArm_Bot", (sx * (HW + 0.09), 1.56, 1.24), (0.18, 0.03, 0.03), mats["dark_trim"], dp)
        add_box(f"Door_{tag}_MirrorHousing", (sx * (HW + 0.19), 1.54, 1.38), (0.07, 0.07, 0.34), mats["dark_trim"], dp, bevel=0.012)
        add_box(f"Door_{tag}_MirrorGlass", (sx * (HW + 0.19), 1.50, 1.38), (0.06, 0.01, 0.30), mats["mirror"], dp)

    # --- Articulated Sliding Right Side Cargo Door (Door_RR_Pivot) ---
    slide_y = (Y_B_PILLAR + Y_SLIDE_REAR) * 0.5
    slide_len = Y_B_PILLAR - Y_SLIDE_REAR - 0.04
    dp_rr = make_empty("Door_RR_Pivot", (HW - 0.02, slide_y, 1.42))
    add_box("Door_RR_Outer_Skin", (HW - 0.035, slide_y, 1.42), (0.07, slide_len, 1.72), mats["paint"], dp_rr, bevel=0.016)
    add_box("Door_RR_Inner_Shell", (HW - 0.08, slide_y, 1.42), (0.03, slide_len - 0.08, 1.64), mats["cargo_wall"], dp_rr)
    add_box("Door_RR_RubStrip", (HW + 0.012, slide_y, 0.72), (0.025, slide_len - 0.02, 0.16), mats["dark_trim"], dp_rr, bevel=0.005)
    add_box("Door_RR_Handle", (HW + 0.02, Y_B_PILLAR - 0.16, 1.06), (0.035, 0.05, 0.18), mats["dark_trim"], dp_rr, bevel=0.006)
    add_box("Door_RR_RollerBracket", (HW + 0.012, Y_SLIDE_REAR + 0.08, 1.32), (0.045, 0.12, 0.07), mats["steel"], dp_rr)

    # --- Articulated Rear Cargo Doors (Trunk_Pivot) ---
    tp = make_empty("Trunk_Pivot", (0.0, Y_REAR + 0.04, 2.34))
    add_box("Trunk_RearDoors_Panel", (0.0, Y_REAR + 0.03, 1.44), (W - 0.24, 0.075, 1.74), mats["paint"], tp, bevel=0.016)
    add_box("Trunk_CenterSeam", (0.0, Y_REAR - 0.01, 1.44), (0.018, 0.02, 1.70), mats["dark_trim"], tp)
    add_box("Trunk_Plate_Rear", (-0.36, Y_REAR - 0.015, 0.92), (0.50, 0.015, 0.11), mats["plate"], tp)
    add_box("Trunk_Handle", (0.10, Y_REAR - 0.02, 1.06), (0.05, 0.04, 0.15), mats["dark_trim"], tp)
    add_box("Trunk_Decal_DriveSim", (0.0, Y_REAR - 0.015, 1.66), (1.10, 0.012, 0.22), mats["decal_brand"], tp)

    # --- Cab Interior + Steering Wheel + NavScreen ---
    build_steering_and_cab_common(-0.46, 1.72, Z_FLOOR, W, mats)

    # --- 4 Commercial Wheels ---
    hx = HW - 0.12
    build_wheel("FL", (-hx, Y_FA, WR), WR, 0.23, mats, steer=True, knobby=False, rim_mat=mats["wheel_dark"])
    build_wheel("FR", (+hx, Y_FA, WR), WR, 0.23, mats, steer=True, knobby=False, rim_mat=mats["wheel_dark"])
    build_wheel("RL", (-hx, Y_RA, WR), WR, 0.24, mats, steer=False, knobby=False, rim_mat=mats["wheel_dark"])
    build_wheel("RR", (+hx, Y_RA, WR), WR, 0.24, mats, steer=False, knobby=False, rim_mat=mats["wheel_dark"])

    return "kastenwagen"


def build_offroad_4x4():
    """Build Lifted Expedition 4x4 Scout (G-Class / Defender style) with winch, snorkel, roof rack & mud tires."""
    clear_scene()
    mats = common_materials((0.18, 0.27, 0.19))  # Alpine expedition olive-green

    L = 4.65
    W = 1.94
    HW = W * 0.5
    Y_FRONT = L * 0.5
    Y_REAR = -L * 0.5
    Y_FA = 1.44
    Y_RA = -1.41
    WR = 0.44
    Z_FLOOR = 0.72

    # Heavy ladder frame + portal axles + coil springs + skidplate
    for sx in (-0.38, 0.38):
        add_box(f"Chassis_Rail_{'R' if sx > 0 else 'L'}", (sx, 0.0, 0.56), (0.11, 4.35, 0.15), mats["steel"])
    for ax_name, ay in (("Front", Y_FA), ("Rear", Y_RA)):
        add_cyl(f"{ax_name}_Axle_Beam", (0.0, ay, WR), 0.07, 1.66, mats["steel"], axis="X", segs=14)
        add_cyl(f"{ax_name}_Diff", (0.14 if ay > 0 else -0.10, ay, WR), 0.15, 0.24, mats["steel"], axis="Y", segs=16)
        for sx in (-0.54, 0.54):
            add_cyl(f"{ax_name}_Spring_{'R' if sx > 0 else 'L'}", (sx, ay, WR + 0.19), 0.068, 0.32, mats["red_accent"], axis="Z", segs=12)
    add_box("Front_Skidplate", (0.0, Y_FRONT - 0.36, 0.50), (0.86, 0.68, 0.05), mats["steel_bright"], rot=(0.35, 0, 0))
    add_cyl("Transfer_Case", (0.0, 0.05, 0.52), 0.16, 0.48, mats["engine_alu"], axis="Y", segs=12)

    # Boxy heritage off-road body tub + roof + pillars
    add_box("Body_FloorPan", (0.0, -0.25, Z_FLOOR), (W - 0.16, 3.60, 0.10), mats["interior"])
    # Engine bay
    add_box("Engine_V8_Block", (0.0, 1.56, 0.90), (0.58, 0.72, 0.46), mats["engine_alu"], bevel=0.02)
    add_box("Radiator_HD", (0.0, 2.08, 0.96), (0.84, 0.10, 0.48), mats["radiator"])
    # Rear fenders & quarters
    for sx in (-1, 1):
        st = "R" if sx > 0 else "L"
        add_box(f"Body_FrontFender_{st}", (sx * (HW - 0.10), 1.66, 1.08), (0.20, 1.18, 0.56), mats["paint"], bevel=0.02)
        add_box(f"Body_RearQuarter_{st}", (sx * (HW - 0.08), -1.62, 1.12), (0.16, 1.32, 0.64), mats["paint"], bevel=0.02)
        add_box(f"Body_RearWindowPillar_{st}", (sx * (HW - 0.07), -2.20, 1.72), (0.14, 0.18, 0.66), mats["paint"], bevel=0.015)
        add_box(f"Body_APillar_{st}", (sx * (HW - 0.07), 0.96, 1.72), (0.11, 0.12, 0.68), mats["paint"], rot=(+0.20, 0, 0), bevel=0.012)
        add_box(f"Body_BPillar_{st}", (sx * (HW - 0.07), -0.05, 1.42), (0.10, 0.12, 1.32), mats["paint"], bevel=0.01)
        add_box(f"Body_CPillar_{st}", (sx * (HW - 0.07), -1.02, 1.72), (0.11, 0.14, 0.66), mats["paint"], bevel=0.01)
        # Wide mud fender flares + rock sliders
        add_box(f"Flare_F{st}", (sx * (HW + 0.05), Y_FA, 0.96), (0.16, 0.96, 0.12), mats["dark_trim"], bevel=0.015)
        add_box(f"Flare_R{st}", (sx * (HW + 0.05), Y_RA, 0.96), (0.16, 0.96, 0.12), mats["dark_trim"], bevel=0.015)
        add_cyl(f"RockSlider_{st}", (sx * (HW + 0.02), 0.02, 0.64), 0.042, 1.88, mats["steel"], axis="Y", segs=12)

    # Flat expedition roof + expedition tubular roof rack + LED lightbar + recovery boards
    add_box("Body_Roof", (0.0, -0.66, 2.04), (W - 0.16, 3.22, 0.11), mats["paint"], bevel=0.025)
    add_box("RoofRack_Base", (0.0, -0.78, 2.15), (1.56, 2.60, 0.04), mats["dark_trim"])
    for sx in (-0.78, 0.78):
        add_cyl(f"RoofRack_Rail_{'R' if sx > 0 else 'L'}", (sx, -0.78, 2.23), 0.022, 2.60, mats["dark_trim"], axis="Y", segs=10)
    add_box("Roof_LED_Bar", (0.0, 0.60, 2.19), (1.28, 0.09, 0.08), mats["headlight"], bevel=0.01)
    add_box("Roof_TractionBoard_L", (-0.42, -1.25, 2.19), (0.34, 1.05, 0.04), mats["yellow_accent"], bevel=0.008)
    add_box("Roof_JerryCan", (0.46, -1.55, 2.26), (0.20, 0.36, 0.28), mats["red_accent"], bevel=0.015)

    # Raised right A-pillar air intake snorkel!
    add_cyl("Snorkel_Pipe", (HW + 0.02, 1.00, 1.62), 0.048, 0.96, mats["dark_trim"], axis="Z", segs=12, rot=(+0.18, 0, 0))
    add_box("Snorkel_Head", (HW + 0.02, 0.92, 2.10), (0.12, 0.16, 0.12), mats["dark_trim"], bevel=0.012)

    # Heavy steel front winch bumper + bullbar + winch drum + red shackles + round headlamps
    add_box("Bumper_Front_Steel", (0.0, Y_FRONT - 0.02, 0.72), (W + 0.06, 0.28, 0.26), mats["steel"], bevel=0.018)
    add_cyl("Winch_Drum", (0.0, Y_FRONT + 0.06, 0.78), 0.075, 0.34, mats["steel_bright"], axis="X", segs=14)
    add_box("Winch_Fairlead", (0.0, Y_FRONT + 0.14, 0.74), (0.28, 0.04, 0.08), mats["chrome"])
    for sx in (-0.44, 0.44):
        add_box(f"TowShackle_F{'R' if sx > 0 else 'L'}", (sx, Y_FRONT + 0.14, 0.72), (0.07, 0.10, 0.11), mats["red_accent"], bevel=0.01)
    add_cyl("Bullbar_Top", (0.0, Y_FRONT + 0.04, 1.18), 0.034, 1.12, mats["steel"], axis="X", segs=12)
    for sx in (-0.54, 0.54):
        add_cyl(f"Bullbar_Post_{'R' if sx > 0 else 'L'}", (sx, Y_FRONT + 0.04, 0.98), 0.032, 0.44, mats["steel"], axis="Z", segs=10)
    add_box("Front_Grille", (0.0, Y_FRONT - 0.14, 1.10), (1.32, 0.08, 0.42), mats["dark_trim"], bevel=0.015)
    for sx in (-0.56, 0.56):
        add_cyl(f"Headlight_{'R' if sx > 0 else 'L'}", (sx, Y_FRONT - 0.11, 1.12), 0.11, 0.06, mats["headlight"], axis="Y", segs=18)
        add_box(f"FenderIndicator_{'R' if sx > 0 else 'L'}", (sx * 1.38, Y_FRONT - 0.24, 1.38), (0.07, 0.12, 0.06), mats["amber"], bevel=0.008)
    add_box("Windscreen_Glass", (0.0, 0.96, 1.72), (W - 0.28, 0.03, 0.60), mats["glass"], rot=(+0.20, 0, 0))

    # Rear steel bumper + taillights
    add_box("Bumper_Rear_Steel", (0.0, Y_REAR + 0.02, 0.70), (W + 0.04, 0.22, 0.22), mats["steel"], bevel=0.015)
    for sx in (-1, 1):
        st = "R" if sx > 0 else "L"
        add_box(f"Taillight_Red_{st}", (sx * 0.78, Y_REAR - 0.01, 0.94), (0.18, 0.05, 0.12), mats["taillight"])
        add_box(f"Taillight_Amber_{st}", (sx * 0.78, Y_REAR - 0.01, 1.07), (0.18, 0.05, 0.08), mats["amber"])

    # Articulated Hood, 4 Doors, Tailgate + Rear Spare Wheel
    hp = make_empty("Hood_Pivot", (0.0, 1.08, 1.36))
    add_box("Hood_Panel", (0.0, 1.64, 1.38), (W - 0.46, 1.14, 0.08), mats["paint"], hp, bevel=0.02)
    for tag, sx, y0, y1 in (("FL", -1, 0.94, -0.02), ("FR", 1, 0.94, -0.02), ("RL", -1, -0.08, -1.00), ("RR", 1, -0.08, -1.00)):
        ym = 0.5 * (y0 + y1)
        dl = abs(y0 - y1)
        dp = make_empty(f"Door_{tag}_Pivot", (sx * (HW - 0.05), y0, 1.12))
        add_box(f"Door_{tag}_Skin", (sx * (HW - 0.05), ym, 1.10), (0.08, dl, 0.68), mats["paint"], dp, bevel=0.015)
        add_box(f"Door_{tag}_FrameTop", (sx * (HW - 0.05), ym, 1.98), (0.06, dl, 0.07), mats["paint"], dp)
        add_box(f"Door_{tag}_Handle", (sx * (HW + 0.015), y1 + 0.14, 1.24), (0.03, 0.13, 0.04), mats["dark_trim"], dp)
    tp = make_empty("Trunk_Pivot", (HW - 0.12, Y_REAR + 0.06, 1.32))
    add_box("Trunk_Gate", (0.0, Y_REAR + 0.05, 1.36), (W - 0.34, 0.08, 1.12), mats["paint"], tp, bevel=0.016)
    add_cyl("Trunk_SpareTire", (0.0, Y_REAR - 0.14, 1.34), WR * 0.92, 0.28, mats["rubber"], tp, segs=22, axis="Y", bevel=0.03)
    add_cyl("Trunk_SpareRim", (0.0, Y_REAR - 0.16, 1.34), WR * 0.48, 0.26, mats["wheel_dark"], tp, segs=18, axis="Y")

    # Cab Interior + Steering Wheel + NavScreen
    build_steering_and_cab_common(-0.44, 0.92, Z_FLOOR, W - 0.10, mats)

    # 4 Deep-Lug Knobby Mud Tires
    hx = HW - 0.08
    build_wheel("FL", (-hx, Y_FA, WR), WR, 0.31, mats, steer=True, knobby=True, rim_mat=mats["wheel_dark"])
    build_wheel("FR", (+hx, Y_FA, WR), WR, 0.31, mats, steer=True, knobby=True, rim_mat=mats["wheel_dark"])
    build_wheel("RL", (-hx, Y_RA, WR), WR, 0.31, mats, steer=False, knobby=True, rim_mat=mats["wheel_dark"])
    build_wheel("RR", (+hx, Y_RA, WR), WR, 0.31, mats, steer=False, knobby=True, rim_mat=mats["wheel_dark"])

    return "offroad_4x4"


def build_offroad_heavy(rig_id):
    """Build Heavy 6x6 Timber Truck (offroad_6x6) or Super-Heavy 8x8 Recovery Rig (offroad_8x8)."""
    clear_scene()
    is8 = (rig_id == "offroad_8x8")
    mats = common_materials((0.78, 0.35, 0.07) if is8 else (0.24, 0.32, 0.25))  # Arctic rescue orange / Taiga olive

    L = 8.40 if is8 else 6.85
    W = 2.52 if is8 else 2.38
    HW = W * 0.5
    Y_FRONT = L * 0.5
    Y_REAR = -L * 0.5
    WR = 0.62 if is8 else 0.56
    W_TIRE = 0.42 if is8 else 0.38
    Z_FRAME = WR + 0.34
    Z_CAB_FLOOR = Z_FRAME + 0.26

    axles = [
        ("FL", "FR", +2.85, True),
        ("ML", "MR", +1.35, True),
        ("RL", "RR", -1.55, False),
        ("RL2", "RR2", -3.05, False),
    ] if is8 else [
        ("FL", "FR", +2.20, True),
        ("ML", "MR", -1.15, False),
        ("RL", "RR", -2.50, False),
    ]

    # Heavy box-section ladder frame + portal axles + transfer case + fuel tanks
    for sx in (-0.46, 0.46):
        add_box(f"Chassis_Rail_{'R' if sx > 0 else 'L'}", (sx, 0.0, Z_FRAME), (0.16, L - 0.36, 0.24), mats["steel"])
    for cy in [Y_REAR + 0.3, -2.0, -0.5, 1.0, Y_FRONT - 0.4]:
        add_box(f"Chassis_Cross_{int((cy+5)*10)}", (0.0, cy, Z_FRAME), (1.10, 0.14, 0.18), mats["steel"])
    for pL, pR, ay, is_steer in axles:
        add_cyl(f"Axle_{pL}", (0.0, ay, WR), 0.095, W - 0.44, mats["steel"], axis="X", segs=14)
        add_cyl(f"Diff_{pL}", (0.0, ay, WR), 0.20, 0.32, mats["steel"], axis="Y", segs=14)
        for sx in (-0.56, 0.56):
            add_cyl(f"Spring_{pL}_{'R' if sx > 0 else 'L'}", (sx, ay, WR + 0.22), 0.085, 0.34, mats["red_accent"], axis="Z", segs=10)
    add_box("FuelTank_L", (-HW + 0.36, 0.10, Z_FRAME - 0.08), (0.48, 1.25, 0.42), mats["dark_trim"], bevel=0.025)
    add_box("FuelTank_R", (+HW - 0.36, 0.10, Z_FRAME - 0.08), (0.48, 1.25, 0.42), mats["dark_trim"], bevel=0.025)

    # Heavy forward-control armored cab (double cab on 8x8, day cab on 6x6)
    y_cab_f = Y_FRONT - 0.18
    cab_len = 2.95 if is8 else 2.25
    y_cab_r = y_cab_f - cab_len
    z_cab_top = Z_CAB_FLOOR + 1.56
    y_cab_mid = 0.5 * (y_cab_f + y_cab_r)

    add_box("Cab_Floor", (0.0, y_cab_mid, Z_CAB_FLOOR), (W - 0.14, cab_len, 0.12), mats["interior"])
    add_box("Cab_LowerNose", (0.0, y_cab_f - 0.12, Z_CAB_FLOOR + 0.42), (W - 0.10, 0.30, 0.84), mats["paint"], bevel=0.025)
    add_box("Cab_RearWall", (0.0, y_cab_r + 0.08, Z_CAB_FLOOR + 0.78), (W - 0.10, 0.14, 1.54), mats["paint"], bevel=0.02)
    add_box("Cab_Roof", (0.0, y_cab_mid, z_cab_top), (W - 0.12, cab_len, 0.14), mats["paint"], bevel=0.03)
    for sx in (-1, 1):
        st = "R" if sx > 0 else "L"
        add_box(f"Cab_APillar_{st}", (sx * (HW - 0.10), y_cab_f - 0.18, Z_CAB_FLOOR + 1.18), (0.14, 0.14, 0.74), mats["paint"], rot=(+0.14, 0, 0), bevel=0.015)
        add_box(f"Cab_RearSide_{st}", (sx * (HW - 0.10), y_cab_r + 0.42, Z_CAB_FLOOR + 0.78), (0.14, 0.64, 1.48), mats["paint"], bevel=0.015)
        add_box(f"Cab_Step_{st}", (sx * (HW - 0.06), y_cab_f - 0.78, Z_CAB_FLOOR - 0.24), (0.14, 0.52, 0.05), mats["steel_bright"])
        add_box(f"Cab_FenderFlare_{st}", (sx * (HW + 0.02), axles[0][2], WR + 0.58), (0.24, 1.32, 0.08), mats["dark_trim"], bevel=0.012)
    add_box("Windscreen_Glass", (0.0, y_cab_f - 0.18, Z_CAB_FLOOR + 1.18), (W - 0.36, 0.04, 0.64), mats["glass"], rot=(+0.14, 0, 0))
    add_box("Cab_SunVisor", (0.0, y_cab_f - 0.04, z_cab_top - 0.04), (W - 0.24, 0.26, 0.08), mats["dark_trim"], rot=(0.22, 0, 0), bevel=0.01)

    # Heavy front steel bumper + big recovery winch + grille + recessed headlamps + brush guard
    add_box("Bumper_Front_HD", (0.0, Y_FRONT - 0.02, Z_FRAME + 0.04), (W + 0.08, 0.36, 0.34), mats["steel"], bevel=0.02)
    add_cyl("Winch_Drum_HD", (0.0, Y_FRONT + 0.12, Z_FRAME + 0.10), 0.11, 0.54, mats["steel_bright"], axis="X", segs=14)
    for sx in (-0.68, 0.68):
        add_box(f"TowShackle_F{'R' if sx > 0 else 'L'}", (sx, Y_FRONT + 0.18, Z_FRAME + 0.04), (0.09, 0.12, 0.14), mats["red_accent"], bevel=0.01)
        add_cyl(f"Headlight_{'R' if sx > 0 else 'L'}", (sx * 1.24, Y_FRONT - 0.02, Z_FRAME + 0.06), 0.10, 0.06, mats["headlight"], axis="Y", segs=16)
    add_box("Front_Grille_HD", (0.0, y_cab_f + 0.02, Z_CAB_FLOOR + 0.44), (1.42, 0.06, 0.46), mats["dark_trim"], bevel=0.015)

    # Dual vertical exhausts + tall snorkel behind cab + roof beacon/lightbar
    add_cyl("Exhaust_Stack_L", (-HW + 0.24, y_cab_r - 0.12, z_cab_top - 0.36), 0.058, 1.95, mats["chrome"], axis="Z", segs=12)
    add_cyl("Snorkel_Stack_R", (+HW - 0.24, y_cab_r - 0.12, z_cab_top - 0.30), 0.075, 1.85, mats["dark_trim"], axis="Z", segs=12)
    add_box("Snorkel_Cap_R", (+HW - 0.24, y_cab_r - 0.12, z_cab_top + 0.62), (0.18, 0.18, 0.14), mats["dark_trim"], bevel=0.015)
    add_box("Roof_Beacon_Bar", (0.0, y_cab_f - 0.46, z_cab_top + 0.13), (1.36, 0.18, 0.12), mats["amber"], bevel=0.015)

    # Rear utility / logging / recovery flatbed
    bed_f = y_cab_r - 0.24
    bed_r = Y_REAR + 0.08
    bed_l = bed_f - bed_r
    bed_mid = 0.5 * (bed_f + bed_r)
    z_bed = Z_FRAME + 0.30
    add_box("Flatbed_Deck", (0.0, bed_mid, z_bed), (W - 0.06, bed_l, 0.14), mats["steel"], bevel=0.015)
    add_box("Flatbed_Headboard", (0.0, bed_f - 0.06, z_bed + 0.68), (W - 0.10, 0.10, 1.24), mats["steel"], bevel=0.015)
    # Spare mud wheel racked behind cab
    add_cyl("Spare_MudTire", (0.0, bed_f - 0.34, z_bed + WR * 0.92), WR * 0.92, W_TIRE * 0.9, mats["rubber"], axis="Y", segs=20, bevel=0.035)
    add_cyl("Spare_MudRim", (0.0, bed_f - 0.34, z_bed + WR * 0.92), WR * 0.48, W_TIRE * 0.85, mats["wheel_dark"], axis="Y", segs=16)

    if is8:
        # 8x8 Recovery crane gantry + heavy equipment lockers + rear recovery winch
        for sx in (-HW + 0.28, HW - 0.28):
            add_box(f"Recovery_Locker_{'R' if sx > 0 else 'L'}", (sx, bed_mid - 0.25, z_bed + 0.38), (0.44, bed_l - 0.95, 0.62), mats["paint"], bevel=0.02)
        add_box("Recovery_Gantry_Base", (0.0, bed_r + 0.65, z_bed + 0.62), (1.60, 0.44, 1.12), mats["yellow_accent"], bevel=0.02)
        add_box("Recovery_Boom_Stowed", (0.0, bed_mid + 0.25, z_bed + 1.26), (0.44, 2.85, 0.36), mats["yellow_accent"], rot=(0.06, 0, 0), bevel=0.02)
    else:
        # 6x6 Taiga timber logging bolsters + stacked timber logs!
        for by in (bed_f - 1.05, bed_r + 0.72):
            add_box(f"LogBolster_Base_{int((by+5)*10)}", (0.0, by, z_bed + 0.14), (W - 0.10, 0.16, 0.16), mats["red_accent"])
            for sx in (-HW + 0.12, HW - 0.12):
                add_box(f"LogStake_{int((by+5)*10)}_{'R' if sx > 0 else 'L'}", (sx, by, z_bed + 0.76), (0.10, 0.12, 1.24), mats["red_accent"], bevel=0.01)
        # 5 heavy pine logs strapped on the bed
        for li, (lx, lz) in enumerate(((-0.56, 0.34), (0.0, 0.34), (0.56, 0.34), (-0.28, 0.78), (0.28, 0.78))):
            add_cyl(f"Cargo_TimberLog_{li}", (lx, bed_mid - 0.22, z_bed + lz), 0.24, bed_l - 0.65, mats["wood_log"], axis="Y", segs=12)

    # Rear bumper + taillights
    add_box("Bumper_Rear_HD", (0.0, Y_REAR + 0.04, Z_FRAME - 0.04), (W - 0.12, 0.18, 0.22), mats["steel"])
    for sx in (-0.88, 0.88):
        add_box(f"Taillight_Red_{'R' if sx > 0 else 'L'}", (sx, Y_REAR - 0.04, Z_FRAME + 0.02), (0.22, 0.05, 0.12), mats["taillight"])
        add_box(f"Taillight_Amber_{'R' if sx > 0 else 'L'}", (sx + (0.18 if sx > 0 else -0.18), Y_REAR - 0.04, Z_FRAME + 0.02), (0.12, 0.05, 0.12), mats["amber"])

    # Articulated Cab Doors (+ rear crew doors + B-pillar on 8x8 double cab)
    for tag, sx in (("FL", -1), ("FR", 1)):
        dp = make_empty(f"Door_{tag}_Pivot", (sx * (HW - 0.08), y_cab_f - 0.26, Z_CAB_FLOOR + 0.72))
        add_box(f"Door_{tag}_Skin", (sx * (HW - 0.08), y_cab_f - 0.80, Z_CAB_FLOOR + 0.44), (0.09, 1.04, 0.82), mats["paint"], dp, bevel=0.016)
        add_box(f"Door_{tag}_FrameTop", (sx * (HW - 0.08), y_cab_f - 0.80, z_cab_top - 0.08), (0.08, 1.04, 0.08), mats["paint"], dp)
        add_box(f"Door_{tag}_Handle", (sx * (HW + 0.01), y_cab_f - 1.18, Z_CAB_FLOOR + 0.56), (0.04, 0.14, 0.05), mats["dark_trim"], dp)
    if is8:
        for tag, sx in (("RL", -1), ("RR", 1)):
            add_box(f"Cab_BPillar_{tag}", (sx * (HW - 0.09), y_cab_f - 1.36, Z_CAB_FLOOR + 0.76), (0.12, 0.12, 1.46), mats["paint"], bevel=0.012)
            dp = make_empty(f"Door_{tag}_Pivot", (sx * (HW - 0.08), y_cab_f - 1.42, Z_CAB_FLOOR + 0.72))
            add_box(f"Door_{tag}_Skin", (sx * (HW - 0.08), y_cab_f - 1.84, Z_CAB_FLOOR + 0.44), (0.09, 0.84, 0.82), mats["paint"], dp, bevel=0.016)
            add_box(f"Door_{tag}_FrameTop", (sx * (HW - 0.08), y_cab_f - 1.84, z_cab_top - 0.08), (0.08, 0.84, 0.08), mats["paint"], dp)
            add_box(f"Door_{tag}_Handle", (sx * (HW + 0.01), y_cab_f - 2.16, Z_CAB_FLOOR + 0.56), (0.04, 0.14, 0.05), mats["dark_trim"], dp)

    # Cab interior + steering wheel + NavScreen
    build_steering_and_cab_common(-0.56, y_cab_f - 0.34, Z_CAB_FLOOR, W - 0.14, mats)

    # 6 or 8 Huge Knobby Mud Tires
    hx = HW - W_TIRE * 0.52
    for pL, pR, ay, is_steer in axles:
        build_wheel(pL, (-hx, ay, WR), WR, W_TIRE, mats, steer=is_steer, knobby=True, rim_mat=mats["wheel_dark"])
        build_wheel(pR, (+hx, ay, WR), WR, W_TIRE, mats, steer=is_steer, knobby=True, rim_mat=mats["wheel_dark"])

    return rig_id


def render_preview(asset_id):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_specular_highlight = True
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 600
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.76, 0.80, 0.85)

    # Bounding sphere
    pts = []
    for o in bpy.data.objects:
        if o.type == "MESH":
            for c in o.bound_box:
                pts.append(o.matrix_world @ Vector(c))
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = 0.5 * (mn + mx)
    diag = (mx - mn).length

    cam_d = bpy.data.cameras.new("PreviewCam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("PreviewCam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam

    # Front-right 3/4 view (shows sliding door on Kastenwagen + winch/snorkel on offroad!)
    eye = ctr + Vector((diag * 0.72, diag * 0.78, diag * 0.36))
    direction = ctr - eye
    cam.location = eye
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    out_png = os.path.join(RENDER_DIR, f"{asset_id}_preview.png")
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print(f"[RENDER] {out_png}")


def save_and_export(asset_id):
    blend_path = os.path.join(OUT_ROOT, f"{asset_id}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    glb_path = os.path.join(EXPORT_DIR, f"{asset_id}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] {blend_path} & {glb_path} ({os.path.getsize(glb_path)//1024} KB)")


def main():
    builders = [
        build_kastenwagen,
        build_offroad_4x4,
        lambda: build_offroad_heavy("offroad_6x6"),
        lambda: build_offroad_heavy("offroad_8x8"),
    ]
    for fn in builders:
        aid = fn()
        save_and_export(aid)
        render_preview(aid)


if __name__ == "__main__":
    main()
