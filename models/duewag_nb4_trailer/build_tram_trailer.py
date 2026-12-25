#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Procedural Blender 5.3.1 builder for the DUEWAG NB4 / B4 Low-Floor Tram Trailer (Beiwagen),
modeled in the exact visual language, proportions, PBR palette, and pivot naming of
DUEWAG_NGT6C_1996_Tram (DriveSim Transit Polar White + Deep Blue + Sky Cyan livery).

Coordinate system (Blender, metres):
  +Y = front (coupled to the rear of the motor unit)
  -Y = rear (tail of the consist, with oval taillights and rear LED destination display)
  +X = right side (2 double-leaf plug-sliding doors D1, D2)
  -X = left side (2 mirrored double-leaf plug-sliding doors D1, D2)
  +Z = up from rail top (Z = 0.000 m)

Exact dimensions aligned with `src/sim/rail.cpp` (RAIL_TRAM trailer = 12.40 m):
  Length: 12.400 m (Y in [-6.200, +6.200])
  Width:   2.300 m (X in [-1.150, +1.150])
  Height:  3.300 m (roof deck 3.040 m, roof shroud 3.300 m)
"""

import math
import os
import shutil
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.dirname(PROJECT_DIR)
NGT6C_DIR = os.path.join(MODELS_DIR, "duewag_ngt6c")
TEX_DIR = os.path.join(PROJECT_DIR, "textures")
RENDER_DIR = os.path.join(PROJECT_DIR, "renders")
EXPORT_DIR = os.path.join(PROJECT_DIR, "export")
BLEND_PATH = os.path.join(PROJECT_DIR, "DUEWAG_NB4_1998_Trailer.blend")

# Exact dimensions matching DUEWAG NGT 6C & rail.cpp (12.4 m Beiwagen)
LENGTH = 12.400
HALF_L = LENGTH * 0.5          # 6.200 m
WIDTH = 2.300
HALF_W = WIDTH * 0.5           # 1.150 m
HEIGHT_BODY = 3.300
Z_ROOF_DECK = 3.040
Z_ROOF_SHROUD = 3.300

# Subtle aerodynamic taper at both ends (|Y| = 5.35 .. 6.20) matching NGT 6C family
Y_TAPER_START = 5.350
HALF_W_END_BELT = 0.985
HALF_W_END_TOP = 0.945

# Standard European 1435 mm track gauge, 2 low-floor bogies (4 axles / 8 wheels)
TRACK_GAUGE = 1.435
WHEEL_TRACK_X = 0.750
WHEEL_DIAMETER = 0.660
WHEEL_RADIUS = WHEEL_DIAMETER * 0.5   # 0.330 m
FLANGE_RADIUS = 0.346
WHEEL_WIDTH = 0.130
BOGIE_WB = 1.800
Y_BOGIE_A = 4.150              # Front bogie (+Y, axles +5.05, +3.25)
Y_BOGIE_B = -4.150             # Rear bogie (-Y, axles -3.25, -5.05)

# Vertical body & livery stations (identical to DUEWAG NGT 6C!)
Z_SKIRT_BOT = 0.205
Z_UNDER_LOW = 0.240
Z_FLOOR_LOW = 0.350            # Central low-floor boarding bay between bogies
Z_FLOOR_HIGH = 0.580           # Floor over front and rear bogies
Y_STEP_A = 3.050
Y_STEP_B = -3.050

Z_BLUE_TOP = 0.620
Z_CYAN_TOP = 0.790
Z_WIN_BOT = 1.020
Z_TRANSOM = 2.020
Z_WIN_TOP = 2.420
Z_ROOF_EDGE = 2.980
Z_WALL_THICK = 0.068

# Two wide 1.30 m double-leaf plug-sliding doors on both sides
DOOR_WIDTH = 1.300
DOOR_LEAF_W = 0.645
DOORS_SPEC = [
    ("D1",  1.450,  2.750,  2.100),
    ("D2", -2.750, -1.450, -2.100),
]


def end_y_profile(z):
    """Positive longitudinal coordinate Y (up to +6.200) of the streamlined trailer end mask."""
    pts = [
        (0.205, 6.170),
        (0.320, 6.195),
        (0.450, 6.180),
        (0.500, 6.155),
        (0.950, 6.125),
        (1.020, 6.110),
        (2.440, 5.880),
        (2.480, 5.870),
        (2.980, 5.825),
        (3.040, 5.805),
        (3.300, 5.560),
    ]
    if z <= pts[0][0]:
        return pts[0][1]
    if z >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        z0, y0 = pts[i]
        z1, y1 = pts[i + 1]
        if z0 <= z <= z1:
            t = (z - z0) / max(z1 - z0, 1e-6)
            return y0 + (y1 - y0) * t
    return pts[-1][1]


def end_half_width(abs_y, z=1.0):
    """Half-width X at longitudinal coordinate |y| and height z."""
    if abs_y <= Y_TAPER_START:
        return HALF_W
    y_end = end_y_profile(z)
    t = (abs_y - Y_TAPER_START) / max(y_end - Y_TAPER_START, 0.05)
    t = max(0.0, min(1.0, t))
    t_smooth = t * t * (3.0 - 2.0 * t)
    w_tip = HALF_W_END_BELT if z <= 1.02 else (
        HALF_W_END_BELT + (HALF_W_END_TOP - HALF_W_END_BELT) * min(1.0, (z - 1.02) / 2.02)
    )
    return HALF_W + (w_tip - HALF_W) * t_smooth


def ensure_textures():
    """Copy shared DriveSim Transit tram textures from duewag_ngt6c so this project is self-contained."""
    os.makedirs(TEX_DIR, exist_ok=True)
    needed = [
        "brake_disc_tram.png",
        "fleet_num_451B.png",
        "floor_altros_tram.png",
        "led_front_8.png",
        "led_side_8.png",
        "livery_drivesim_decal.png",
        "seat_fabric_ngt6c.png",
        "taillight_prism_bump.png",
    ]
    src_dir = os.path.join(NGT6C_DIR, "textures")
    for fn in needed:
        dst = os.path.join(TEX_DIR, fn)
        src = os.path.join(src_dir, fn)
        if not os.path.exists(dst) and os.path.exists(src):
            shutil.copy2(src, dst)


# ========================================================================= Materials
_MAT_CACHE = {}


def _load_image(filename):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    for img in bpy.data.images:
        if img.filepath == path or img.name == filename:
            return img
    img = bpy.data.images.load(path, check_existing=True)
    img.pack()
    return img


def _make_mat(name, base_color=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.5,
              coat=0.0, coat_rough=0.05, alpha=1.0, emission=(0.0, 0.0, 0.0, 1.0),
              emission_strength=0.0, sheen=0.0, specular=0.5, tex_file=None,
              bump_file=None, bump_strength=0.08, proc_noise_scale=0.0, proc_bump=0.0,
              use_tex_alpha=False):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_rough
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen

    if tex_file:
        img = _load_image(tex_file)
        if img is not None:
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = img
            tex_node.extension = "CLIP" if use_tex_alpha else "REPEAT"
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
            if use_tex_alpha:
                nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
            if emission_strength > 0.0:
                nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])

    if bump_file:
        img_b = _load_image(bump_file)
        if img_b is not None:
            img_b.colorspace_settings.name = "Non-Color"
            btex = nt.nodes.new("ShaderNodeTexImage")
            btex.image = img_b
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.002
            nt.links.new(btex.outputs["Color"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif proc_noise_scale > 0.0 and proc_bump > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = proc_noise_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = proc_bump
        bump.inputs["Distance"].default_value = 0.0015
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if use_tex_alpha or alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if use_tex_alpha:
            mat.use_backface_culling = True

    _MAT_CACHE[name] = mat
    return mat


def get_material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    defs = {
        "paint_polar_white": dict(
            base_color=(0.91, 0.92, 0.935, 1.0), metallic=0.04, roughness=0.14,
            coat=1.0, coat_rough=0.03, specular=0.6
        ),
        "livery_drivesim_blue": dict(
            base_color=(0.022, 0.130, 0.360, 1.0), metallic=0.16, roughness=0.15,
            coat=1.0, coat_rough=0.032, specular=0.62
        ),
        "livery_drivesim_cyan": dict(
            base_color=(0.068, 0.455, 0.800, 1.0), metallic=0.12, roughness=0.16,
            coat=1.0, coat_rough=0.035, specular=0.60
        ),
        "roof_deck_grey": dict(
            base_color=(0.46, 0.49, 0.53, 1.0), metallic=0.05, roughness=0.58,
            proc_noise_scale=140.0, proc_bump=0.05
        ),
        "hvac_pod_grey": dict(
            base_color=(0.64, 0.67, 0.71, 1.0), metallic=0.22, roughness=0.38, coat=0.25
        ),
        "gloss_black": dict(
            base_color=(0.018, 0.020, 0.024, 1.0), metallic=0.05, roughness=0.09, coat=0.9, coat_rough=0.03
        ),
        "trim_black_matte": dict(
            base_color=(0.042, 0.046, 0.052, 1.0), metallic=0.0, roughness=0.66,
            proc_noise_scale=240.0, proc_bump=0.05
        ),
        "rubber_black": dict(
            base_color=(0.026, 0.028, 0.032, 1.0), metallic=0.0, roughness=0.78,
            proc_noise_scale=180.0, proc_bump=0.05
        ),
        "chrome": dict(
            base_color=(0.95, 0.96, 0.98, 1.0), metallic=1.0, roughness=0.05, coat=0.2
        ),
        "marker_white_glow": dict(
            base_color=(0.96, 0.95, 0.90, 1.0), metallic=0.05, roughness=0.10,
            emission=(0.96, 0.93, 0.84, 1.0), emission_strength=1.1
        ),
        "amber_bulb": dict(
            base_color=(0.96, 0.44, 0.02, 1.0), metallic=0.12, roughness=0.08, coat=0.85,
            bump_file="taillight_prism_bump.png", bump_strength=0.14,
            emission=(1.0, 0.46, 0.02, 1.0), emission_strength=0.85
        ),
        "taillight_red": dict(
            base_color=(0.64, 0.010, 0.012, 1.0), metallic=0.0, roughness=0.03,
            alpha=0.82, coat=1.0, coat_rough=0.01, specular=1.0,
            bump_file="taillight_prism_bump.png", bump_strength=0.16,
            emission=(0.78, 0.015, 0.012, 1.0), emission_strength=0.95
        ),
        "reverse_white_lens": dict(
            base_color=(0.90, 0.92, 0.94, 1.0), metallic=0.0, roughness=0.04,
            alpha=0.72, coat=1.0, bump_file="taillight_prism_bump.png", bump_strength=0.12
        ),
        # Material names matched directly by ExpVehicleRig::setTramDisplay()
        "matrix_rear": dict(
            tex_file="led_front_8.png", roughness=0.18, coat=0.6,
            emission=(1.0, 0.65, 0.08, 1.0), emission_strength=2.2
        ),
        "led_side_8": dict(
            tex_file="led_side_8.png", roughness=0.18, coat=0.5,
            emission=(1.0, 0.65, 0.08, 1.0), emission_strength=2.0
        ),
        "decal_drivesim": dict(
            tex_file="livery_drivesim_decal.png", roughness=0.18, coat=0.9, use_tex_alpha=True
        ),
        "decal_num_451B": dict(
            tex_file="fleet_num_451B.png", roughness=0.22, coat=0.7, use_tex_alpha=True
        ),
        "chassis_black": dict(
            base_color=(0.065, 0.072, 0.082, 1.0), metallic=0.45, roughness=0.52,
            proc_noise_scale=120.0, proc_bump=0.05
        ),
        "bogie_frame_grey": dict(
            base_color=(0.13, 0.15, 0.18, 1.0), metallic=0.62, roughness=0.42,
            proc_noise_scale=95.0, proc_bump=0.04
        ),
        "rail_wheel_tread": dict(
            base_color=(0.76, 0.79, 0.83, 1.0), metallic=0.96, roughness=0.14
        ),
        "rail_wheel_web": dict(
            base_color=(0.24, 0.26, 0.29, 1.0), metallic=0.78, roughness=0.38
        ),
        "brake_disc_steel": dict(
            tex_file="brake_disc_tram.png", metallic=0.92, roughness=0.24
        ),
        "brake_caliper_yellow": dict(
            base_color=(0.86, 0.56, 0.04, 1.0), metallic=0.35, roughness=0.32, coat=0.4
        ),
        "mag_brake_coil": dict(
            base_color=(0.16, 0.24, 0.34, 1.0), metallic=0.55, roughness=0.40
        ),
        "spring_blue": dict(
            base_color=(0.06, 0.30, 0.68, 1.0), metallic=0.35, roughness=0.28, coat=0.55
        ),
        "spring_red": dict(
            base_color=(0.72, 0.10, 0.08, 1.0), metallic=0.30, roughness=0.28, coat=0.55
        ),
        "machined_steel": dict(
            base_color=(0.74, 0.77, 0.81, 1.0), metallic=0.95, roughness=0.18
        ),
        "cast_iron": dict(
            base_color=(0.20, 0.22, 0.25, 1.0), metallic=0.75, roughness=0.48,
            proc_noise_scale=180.0, proc_bump=0.06
        ),
        "floor_tram_altros": dict(
            tex_file="floor_altros_tram.png", roughness=0.62, proc_noise_scale=90.0, proc_bump=0.04
        ),
        "interior_wall_light": dict(
            base_color=(0.82, 0.85, 0.88, 1.0), metallic=0.0, roughness=0.45
        ),
        "interior_ceiling_light": dict(
            base_color=(0.88, 0.90, 0.92, 1.0), metallic=0.0, roughness=0.42
        ),
        "salon_light_strip": dict(
            base_color=(0.98, 0.97, 0.92, 1.0), roughness=0.20,
            emission=(1.0, 0.97, 0.90, 1.0), emission_strength=1.5
        ),
        "seat_shell_grey": dict(
            base_color=(0.48, 0.52, 0.56, 1.0), metallic=0.05, roughness=0.40, coat=0.25
        ),
        "seat_fabric": dict(
            tex_file="seat_fabric_ngt6c.png", roughness=0.84, sheen=0.45
        ),
        "pole_yellow": dict(
            base_color=(0.96, 0.74, 0.02, 1.0), metallic=0.22, roughness=0.20, coat=0.75
        ),
        "pole_blue": dict(
            base_color=(0.05, 0.34, 0.74, 1.0), metallic=0.25, roughness=0.20, coat=0.75
        ),
        "btn_green": dict(
            base_color=(0.06, 0.72, 0.22, 1.0), roughness=0.22, coat=0.6,
            emission=(0.08, 0.85, 0.25, 1.0), emission_strength=0.45
        ),
        "btn_orange": dict(
            base_color=(0.96, 0.36, 0.02, 1.0), roughness=0.24, coat=0.5,
            emission=(1.0, 0.38, 0.02, 1.0), emission_strength=0.35
        ),
        "btn_red": dict(
            base_color=(0.86, 0.06, 0.05, 1.0), roughness=0.24, coat=0.6,
            emission=(0.92, 0.08, 0.06, 1.0), emission_strength=0.45
        ),
    }
    return _make_mat(name, **defs[name])


# ========================================================================= Geometry Utilities
def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def make_empty(name, location=(0, 0, 0), rotation=(0, 0, 0), col=None, parent=None, size=0.12):
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = size
    emp.location = location
    emp.rotation_euler = rotation
    (col.objects if col else bpy.context.scene.collection.objects).link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def create_mesh_object(name, bm, mat_name=None, col=None, parent=None,
                       smooth=True, edge_split_deg=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat_name:
        obj.data.materials.append(get_material(mat_name))
    (col.objects if col else bpy.context.scene.collection.objects).link(obj)
    if parent is not None:
        obj.parent = parent
    if edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(edge_split_deg)
        mod.use_edge_sharp = True
    return obj


def assign_planar_uv(mesh, axis="Z", flip_x=False, flip_y=False):
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    verts = mesh.vertices
    if not verts:
        return
    coords = []
    for v in verts:
        if axis == "Y":
            coords.append((v.co.x, v.co.z))
        elif axis == "X":
            coords.append((v.co.y, v.co.z))
        else:
            coords.append((v.co.x, v.co.y))
    us = [c[0] for c in coords]
    vs = [c[1] for c in coords]
    umin, umax = min(us), max(us)
    vmin, vmax = min(vs), max(vs)
    du = max(umax - umin, 1e-6)
    dv = max(vmax - vmin, 1e-6)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            u = (coords[vi][0] - umin) / du
            v = (coords[vi][1] - vmin) / dv
            if flip_x:
                u = 1.0 - u
            if flip_y:
                v = 1.0 - v
            uv_layer.data[li].uv = (u, v)


def make_box(name, size, location=(0, 0, 0), rotation=(0, 0, 0), bevel=0.0,
             mat_name=None, col=None, parent=None, smooth=True):
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        max_b = min(sx, sy, sz) * 0.35
        b = min(bevel, max_b)
        if b > 1e-5:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=2,
                            affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=smooth, edge_split_deg=34.0 if smooth else None,
                              location=location, rotation=rotation)


def make_cylinder(name, radius, depth, segments=24, axis="Z", location=(0, 0, 0),
                  rotation=(0, 0, 0), bevel=0.0, mat_name=None, col=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and
                     abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=min(bevel, radius * 0.3, depth * 0.3),
                            segments=2, affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_hollow_cylinder(name, r_outer, r_inner, depth, segments=28, axis="X",
                         location=(0, 0, 0), mat_name=None, col=None, parent=None):
    bm = bmesh.new()
    hd = depth * 0.5
    ring_o0, ring_o1, ring_i0, ring_i1 = [], [], [], []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        ring_o0.append(bm.verts.new((r_outer * ca, r_outer * sa, -hd)))
        ring_o1.append(bm.verts.new((r_outer * ca, r_outer * sa, hd)))
        ring_i0.append(bm.verts.new((r_inner * ca, r_inner * sa, -hd)))
        ring_i1.append(bm.verts.new((r_inner * ca, r_inner * sa, hd)))
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((ring_o0[k], ring_o0[k2], ring_o1[k2], ring_o1[k]))
        bm.faces.new((ring_i1[k], ring_i1[k2], ring_i0[k2], ring_i0[k]))
        bm.faces.new((ring_o1[k], ring_o1[k2], ring_i1[k2], ring_i1[k]))
        bm.faces.new((ring_i0[k], ring_i0[k2], ring_o0[k2], ring_o0[k]))
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location)


def make_coil_spring(name, radius, wire_radius, height, turns=5.0, location=(0, 0, 0),
                     mat_name="spring_blue", col=None, parent=None):
    bm = bmesh.new()
    n_steps = int(turns * 14)
    n_sec = 8
    rings = []
    for i in range(n_steps + 1):
        t = i / n_steps
        ang = t * turns * 2.0 * math.pi
        z = (t - 0.5) * height
        cx, cy = radius * math.cos(ang), radius * math.sin(ang)
        rad_dir = Vector((math.cos(ang), math.sin(ang), 0.0))
        up_dir = Vector((0.0, 0.0, 1.0))
        ring = []
        for s in range(n_sec):
            sa = 2.0 * math.pi * s / n_sec
            pt = Vector((cx, cy, z)) + rad_dir * (wire_radius * math.cos(sa)) + up_dir * (wire_radius * math.sin(sa))
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n_steps):
        for s in range(n_sec):
            s2 = (s + 1) % n_sec
            bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, location=location)


def _add_prism_from_z_profile(name, x0_fn, x1_fn, y_z_fn, z_list, mat_name, col, parent,
                              y_back_fn=None, end_sign=1.0):
    bm = bmesh.new()
    rings = []
    for z in z_list:
        yf = end_sign * y_z_fn(z)
        yb = end_sign * y_back_fn(z) if y_back_fn is not None else yf - end_sign * 0.068
        w0 = x0_fn(z) if callable(x0_fn) else x0_fn
        w1 = x1_fn(z) if callable(x1_fn) else x1_fn
        rings.append((
            bm.verts.new((w0, yf, z)),
            bm.verts.new((w1, yf, z)),
            bm.verts.new((w1, yb, z)),
            bm.verts.new((w0, yb, z)),
        ))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def _make_tapered_wall_strip(name, y_start, y_end, z0, z1, side_sign, thick, mat_name, col, parent,
                             end_sign=1.0, n_y=8, outer_offset=0.0):
    bm = bmesh.new()
    rings = []
    for i in range(n_y + 1):
        f = i / n_y
        abs_y = y_start + (y_end - y_start) * f
        y = end_sign * abs_y
        w0 = end_half_width(abs_y, z0) + outer_offset
        w1 = end_half_width(abs_y, z1) + outer_offset
        rings.append((
            bm.verts.new((side_sign * w0, y, z0)),
            bm.verts.new((side_sign * w1, y, z1)),
            bm.verts.new((side_sign * (w1 - thick), y, z1)),
            bm.verts.new((side_sign * (w0 - thick), y, z0)),
        ))
    for i in range(n_y):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0)


def _make_decal_quad(name, center, width, height, normal_axis, sign, mat_name, col, parent):
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    cx, cy, cz = center
    t = 0.004
    if normal_axis == "X":
        xf = cx + sign * 0.003
        xb = cx - sign * t
        v0 = bm.verts.new((xf, cy - hw, cz - hh))
        v1 = bm.verts.new((xf, cy + hw, cz - hh))
        v2 = bm.verts.new((xf, cy + hw, cz + hh))
        v3 = bm.verts.new((xf, cy - hw, cz + hh))
        b0 = bm.verts.new((xb, cy - hw, cz - hh))
        b1 = bm.verts.new((xb, cy + hw, cz - hh))
        b2 = bm.verts.new((xb, cy + hw, cz + hh))
        b3 = bm.verts.new((xb, cy - hw, cz + hh))
        bm.faces.new((v1, v0, v3, v2) if sign > 0 else (v0, v1, v2, v3))
        for a, b, c, d in [(v0, v1, b1, b0), (v1, v2, b2, b1), (v2, v3, b3, b2), (v3, v0, b0, b3)]:
            bm.faces.new((a, b, c, d))
        obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=False)
        assign_planar_uv(obj.data, axis="X", flip_x=(sign < 0), flip_y=False)
        return obj
    else:
        yf = cy + sign * 0.003
        yb = cy - sign * t
        v0 = bm.verts.new((cx - hw, yf, cz - hh))
        v1 = bm.verts.new((cx + hw, yf, cz - hh))
        v2 = bm.verts.new((cx + hw, yf, cz + hh))
        v3 = bm.verts.new((cx - hw, yf, cz + hh))
        b0 = bm.verts.new((cx - hw, yb, cz - hh))
        b1 = bm.verts.new((cx + hw, yb, cz - hh))
        b2 = bm.verts.new((cx + hw, yb, cz + hh))
        b3 = bm.verts.new((cx - hw, yb, cz + hh))
        bm.faces.new((v1, v0, v3, v2) if sign > 0 else (v0, v1, v2, v3))
        for a, b, c, d in [(v0, v1, b1, b0), (v1, v2, b2, b1), (v2, v3, b3, b2), (v3, v0, b0, b3)]:
            bm.faces.new((a, b, c, d))
        obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent, smooth=False)
        assign_planar_uv(obj.data, axis="Y", flip_x=(sign > 0), flip_y=False)
        return obj


# ========================================================================= 1. Body & Doors
def _build_end_mask(tag, end_sign, is_rear, col, parent):
    """Streamlined front (+Y) and rear (-Y) trailer end masks in NGT 6C design language."""
    # Lower blue skirt
    z_skirt = [Z_SKIRT_BOT, 0.28, 0.36, 0.45, 0.475]
    _add_prism_from_z_profile(
        f"End{tag}_LowerSkirt",
        lambda z: -end_half_width(end_y_profile(z), z),
        lambda z:  end_half_width(end_y_profile(z), z),
        end_y_profile, z_skirt, "livery_drivesim_blue", col, parent,
        y_back_fn=lambda z: end_y_profile(z) - 0.110, end_sign=end_sign
    )
    make_box(f"End{tag}_SkirtGroove", (1.92, 0.045, 0.016),
             location=(0.0, end_sign * (end_y_profile(0.470) - 0.010), 0.470),
             mat_name="trim_black_matte", col=col, parent=parent)

    # Ribbed blue/cyan belt panel (Z = 0.470 .. 1.015)
    z_rib = [0.470, 0.62, 0.78, 0.96, 1.015]
    _add_prism_from_z_profile(
        f"End{tag}_RibPanelBase",
        lambda z: -end_half_width(end_y_profile(z), z),
        lambda z:  end_half_width(end_y_profile(z), z),
        lambda z: end_y_profile(z) - 0.018, z_rib, "livery_drivesim_blue", col, parent,
        y_back_fn=lambda z: end_y_profile(z) - 0.125, end_sign=end_sign
    )
    for i in range(7):
        zr = 0.505 + i * 0.068
        yr = end_y_profile(zr) - 0.004
        w_rib = 1.92 if (not is_rear or i == 0 or i >= 5) else 1.12
        mat_r = "livery_drivesim_cyan" if i in (4, 5) else "livery_drivesim_blue"
        make_box(f"End{tag}_HorizRib_{i+1}", (w_rib, 0.036, 0.034),
                 location=(0.0, end_sign * yr, zr), bevel=0.006,
                 mat_name=mat_r, col=col, parent=parent)

    # Central rubber bumper
    y_buf = end_y_profile(0.515) + 0.032
    make_box(f"End{tag}_RubberBuffer_Body", (0.480, 0.105, 0.140),
             location=(0.0, end_sign * y_buf, 0.515), bevel=0.018,
             mat_name="rubber_black", col=col, parent=parent)
    for bi in range(3):
        make_box(f"End{tag}_RubberBuffer_Rib{bi+1}", (0.460, 0.028, 0.020),
                 location=(0.0, end_sign * (y_buf + 0.048), 0.475 + bi * 0.040), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Front (+Y) Scharfenberg coupling pocket + jumper cable sockets under skirt
    if not is_rear:
        make_box("FrontCoupler_Pocket", (0.46, 0.24, 0.22),
                 location=(0.0, end_y_profile(0.32) - 0.02, 0.33), bevel=0.012,
                 mat_name="chassis_black", col=col, parent=parent)
        make_box("FrontCoupler_Head", (0.28, 0.26, 0.18),
                 location=(0.0, end_y_profile(0.34) + 0.10, 0.35), bevel=0.014,
                 mat_name="bogie_frame_grey", col=col, parent=parent)
        make_cylinder("FrontCoupler_Cone", radius=0.042, depth=0.12, segments=14, axis="Y",
                      location=(-0.06, end_y_profile(0.34) + 0.24, 0.35),
                      mat_name="machined_steel", col=col, parent=parent)
        make_box("FrontCoupler_ElecBox", (0.22, 0.11, 0.085),
                 location=(0.0, end_y_profile(0.34) + 0.12, 0.47), bevel=0.008,
                 mat_name="trim_black_matte", col=col, parent=parent)

    # Rear (-Y) signature DUEWAG oval taillight pods (stop/tail + reverse + turn signal)
    if is_rear:
        z_hl = 0.685
        y_hl = end_y_profile(z_hl) - 0.004
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            xc = sx * 0.740
            bm_ov = bmesh.new()
            n_seg = 24
            rx, rz = 0.190, 0.082
            front_ring, back_ring = [], []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                ca, sa = math.cos(a), math.sin(a)
                px = math.copysign(abs(ca) ** 0.62, ca) * rx
                pz = math.copysign(abs(sa) ** 0.62, sa) * rz
                front_ring.append(bm_ov.verts.new((px, end_sign * 0.028, pz)))
                back_ring.append(bm_ov.verts.new((px, -end_sign * 0.048, pz)))
            for k in range(n_seg):
                k2 = (k + 1) % n_seg
                bm_ov.faces.new((front_ring[k], front_ring[k2], back_ring[k2], back_ring[k]))
            bm_ov.faces.new(front_ring)
            bm_ov.faces.new(list(reversed(back_ring)))
            create_mesh_object(f"Rear_TailBezel_{slbl}", bm_ov, mat_name="gloss_black",
                               col=col, parent=parent, smooth=True, edge_split_deg=35.0,
                               location=(xc, end_sign * y_hl, z_hl))
            # Inner red stop/tail lamp
            lx_red = xc - sx * 0.095
            make_hollow_cylinder(f"Rear_RedStop_Ring_{slbl}", r_outer=0.056, r_inner=0.046,
                                 depth=0.044, segments=24, axis="Y",
                                 location=(lx_red, end_sign * (y_hl + 0.024), z_hl),
                                 mat_name="chrome", col=col, parent=parent)
            make_cylinder(f"Rear_RedStop_Lens_{slbl}", radius=0.052, depth=0.024,
                          segments=24, axis="Y",
                          location=(lx_red, end_sign * (y_hl + 0.036), z_hl),
                          bevel=0.005, mat_name="taillight_red", col=col, parent=parent)
            # Mid tail lamp with white reverse center
            lx_mid = xc + sx * 0.020
            make_hollow_cylinder(f"Rear_TailMid_Ring_{slbl}", r_outer=0.056, r_inner=0.046,
                                 depth=0.044, segments=24, axis="Y",
                                 location=(lx_mid, end_sign * (y_hl + 0.024), z_hl),
                                 mat_name="chrome", col=col, parent=parent)
            make_cylinder(f"Rear_TailMid_Red_{slbl}", radius=0.052, depth=0.022,
                          segments=24, axis="Y",
                          location=(lx_mid, end_sign * (y_hl + 0.035), z_hl),
                          bevel=0.005, mat_name="taillight_red", col=col, parent=parent)
            make_cylinder(f"Rear_TailMid_Rev_{slbl}", radius=0.024, depth=0.012,
                          segments=18, axis="Y",
                          location=(lx_mid, end_sign * (y_hl + 0.044), z_hl),
                          bevel=0.003, mat_name="reverse_white_lens", col=col, parent=parent)
            # Outer amber turn signal
            make_box(f"Rear_TurnSignal_{slbl}", (0.068, 0.036, 0.112),
                     location=(xc + sx * 0.125, end_sign * (y_hl + 0.032), z_hl),
                     bevel=0.016, mat_name="amber_bulb", col=col, parent=parent)

    # Corner roof marker lights (white on front, red on rear) + central rear brake bar
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        y_top_m = end_y_profile(2.96) + 0.004
        make_box(f"End{tag}_{slbl}_TopMarkerBase", (0.088, 0.026, 0.036),
                 location=(sx * 0.80, end_sign * y_top_m, 2.96), bevel=0.005,
                 mat_name="trim_black_matte", col=col, parent=parent)
        make_box(f"End{tag}_{slbl}_TopMarkerLens", (0.072, 0.020, 0.024),
                 location=(sx * 0.80, end_sign * (y_top_m + 0.010), 2.96), bevel=0.004,
                 mat_name="taillight_red" if is_rear else "marker_white_glow",
                 col=col, parent=parent)
    if is_rear:
        y_cm = end_y_profile(2.47) + 0.006
        make_box("Rear_CenterBrakeLamp", (0.32, 0.024, 0.032),
                 location=(0.0, end_sign * y_cm, 2.47), bevel=0.004,
                 mat_name="taillight_red", col=col, parent=parent)

    # Panoramic end window seals (open frame matching NGT 6C)
    y_ws_b = end_y_profile(1.015)
    make_box(f"End{tag}_WinSealBot", (1.92, 0.095, 0.055),
             location=(0.0, end_sign * (y_ws_b - 0.025), 1.005), bevel=0.006,
             mat_name="rubber_black", col=col, parent=parent)
    y_ws_t = end_y_profile(2.440)
    make_box(f"End{tag}_WinSealTop", (1.86, 0.095, 0.052),
             location=(0.0, end_sign * (y_ws_t - 0.025), 2.455), bevel=0.006,
             mat_name="rubber_black", col=col, parent=parent)

    # Header above panoramic end window:
    # Rear gets full black destination LED box (`matrix_rear`), Front gets clean Polar White header with cyan stripe!
    z_hdr = [2.460, 2.72, 2.985]
    _add_prism_from_z_profile(
        f"End{tag}_HeaderBox",
        lambda z: -(end_half_width(end_y_profile(z), z) - 0.012),
        lambda z:  (end_half_width(end_y_profile(z), z) - 0.012),
        end_y_profile, z_hdr, "gloss_black" if is_rear else "paint_polar_white", col, parent,
        y_back_fn=lambda z: end_y_profile(z) - 0.220, end_sign=end_sign
    )
    if is_rear:
        bm_led = bmesh.new()
        z0_l, z1_l = 2.530, 2.925
        y0_l = end_sign * (end_y_profile(z0_l) + 0.005)
        y1_l = end_sign * (end_y_profile(z1_l) + 0.005)
        hw_l = 0.775
        v0 = bm_led.verts.new((-hw_l, y0_l, z0_l))
        v1 = bm_led.verts.new(( hw_l, y0_l, z0_l))
        v2 = bm_led.verts.new(( hw_l, y1_l, z1_l))
        v3 = bm_led.verts.new((-hw_l, y1_l, z1_l))
        bm_led.faces.new((v0, v1, v2, v3))
        led_obj = create_mesh_object("EndRear_LED_Matrix", bm_led, mat_name="matrix_rear",
                                     col=col, parent=parent, smooth=False)
        assign_planar_uv(led_obj.data, axis="Y", flip_x=False, flip_y=False)
    else:
        # Subtle DriveSim Transit cyan stripe across front header
        y_st = end_y_profile(2.91) + 0.004
        make_box("EndFront_HeaderCyanStripe", (1.84, 0.018, 0.068),
                 location=(0.0, y_st, 2.91), bevel=0.002,
                 mat_name="livery_drivesim_cyan", col=col, parent=parent)

    # Sloped white roof cap
    z_cap = [2.970, 3.040, 3.180, Z_ROOF_SHROUD]
    _add_prism_from_z_profile(
        f"End{tag}_RoofCap",
        lambda z: -(end_half_width(end_y_profile(z), z) - 0.015),
        lambda z:  (end_half_width(end_y_profile(z), z) - 0.015),
        end_y_profile, z_cap, "paint_polar_white", col, parent,
        y_back_fn=lambda z: Y_TAPER_START - 0.030, end_sign=end_sign
    )
    make_box(f"End{tag}_CeilingCap", (1.88, 0.54, 0.075),
             location=(0.0, end_sign * 5.50, 2.945),
             mat_name="interior_ceiling_light", col=col, parent=parent)

    # Tapered side corner bays & sloped corner pillars
    for side_sign, s_lbl in [(-1.0, "L"), (1.0, "R")]:
        bands = [
            ("Blue",  Z_SKIRT_BOT, Z_BLUE_TOP, "livery_drivesim_blue", 0.0),
            ("Cyan",  Z_BLUE_TOP - 0.004, Z_CYAN_TOP, "livery_drivesim_cyan", 0.001),
            ("White", Z_CYAN_TOP - 0.004, Z_WIN_BOT + 0.006, "paint_polar_white", 0.0),
        ]
        for bname, za, zb, mat, off in bands:
            y_tip = min(end_y_profile(za), end_y_profile(zb)) - 0.015
            _make_tapered_wall_strip(
                f"End{tag}_{s_lbl}_Lower_{bname}", Y_TAPER_START - 0.015, y_tip, za, zb,
                side_sign, 0.068, mat, col, parent, end_sign=end_sign, n_y=8, outer_offset=off
            )
        y_tip_top = end_y_profile(Z_ROOF_EDGE) - 0.010
        _make_tapered_wall_strip(
            f"End{tag}_{s_lbl}_UpperFrieze", Y_TAPER_START - 0.015, y_tip_top,
            Z_WIN_TOP - 0.005, Z_ROOF_EDGE + 0.006, side_sign, 0.072,
            "paint_polar_white", col, parent, end_sign=end_sign, n_y=6
        )
        _make_tapered_wall_strip(
            f"End{tag}_{s_lbl}_RoofStripe", Y_TAPER_START - 0.015, y_tip_top - 0.02,
            Z_ROOF_EDGE - 0.075, Z_ROOF_EDGE + 0.002, side_sign, 0.018,
            "livery_drivesim_cyan", col, parent, end_sign=end_sign, n_y=6, outer_offset=0.003
        )
        # Tapered roof shroud side strip
        bm_sh = bmesh.new()
        y_sh_end = end_y_profile(Z_ROOF_SHROUD)
        y_sh_bot = end_y_profile(Z_ROOF_EDGE)
        rings = []
        for i in range(7):
            f = i / 6.0
            yb_a = Y_TAPER_START - 0.015 + (y_sh_bot - (Y_TAPER_START - 0.015)) * f
            yt_a = Y_TAPER_START - 0.015 + (y_sh_end - (Y_TAPER_START - 0.015)) * f
            wb = end_half_width(yb_a, Z_ROOF_EDGE)
            wt = end_half_width(yt_a, Z_ROOF_SHROUD) - 0.025
            rings.append((
                bm_sh.verts.new((side_sign * wb, end_sign * yb_a, Z_ROOF_EDGE - 0.006)),
                bm_sh.verts.new((side_sign * wt, end_sign * yt_a, Z_ROOF_SHROUD)),
                bm_sh.verts.new((side_sign * (wt - 0.055), end_sign * yt_a, Z_ROOF_SHROUD)),
                bm_sh.verts.new((side_sign * (wb - 0.062), end_sign * yb_a, Z_ROOF_EDGE - 0.006)),
            ))
        for i in range(6):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                bm_sh.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        bm_sh.faces.new(list(reversed(rings[0])))
        bm_sh.faces.new(rings[-1])
        create_mesh_object(f"End{tag}_{s_lbl}_RoofShroud", bm_sh, mat_name="paint_polar_white",
                           col=col, parent=parent, smooth=True, edge_split_deg=35.0)

        # Signature blue corner pillar matching NGT 6C A-pillar
        bm_ap = bmesh.new()
        z_steps = [Z_WIN_BOT - 0.04, 1.35, 1.72, 2.08, Z_WIN_TOP + 0.04, Z_ROOF_EDGE + 0.01]
        ap_rings = []
        for z in z_steps:
            yf_abs = end_y_profile(z)
            yb_abs = yf_abs - 0.115
            wf = end_half_width(yf_abs, z)
            wb = end_half_width(yb_abs, z)
            ap_rings.append((
                bm_ap.verts.new((side_sign * (wf + 0.004), end_sign * (yf_abs + 0.004), z)),
                bm_ap.verts.new((side_sign * (wb + 0.004), end_sign * yb_abs, z)),
                bm_ap.verts.new((side_sign * (wb - 0.072), end_sign * yb_abs, z)),
                bm_ap.verts.new((side_sign * (wf - 0.080), end_sign * (yf_abs - 0.032), z)),
            ))
        for i in range(len(ap_rings) - 1):
            r0, r1 = ap_rings[i], ap_rings[i + 1]
            for k in range(4):
                k2 = (k + 1) % 4
                bm_ap.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        bm_ap.faces.new(list(reversed(ap_rings[0])))
        bm_ap.faces.new(ap_rings[-1])
        create_mesh_object(f"End{tag}_{s_lbl}_CornerPillar", bm_ap, mat_name="livery_drivesim_blue",
                           col=col, parent=parent, smooth=True, edge_split_deg=35.0)

        # Side window seals in tapered corner bay
        y_win_f_bot = end_y_profile(Z_WIN_BOT) - 0.095
        y_win_f_top = end_y_profile(Z_WIN_TOP) - 0.095
        _make_tapered_wall_strip(
            f"End{tag}_{s_lbl}_WinSealBot", Y_TAPER_START, y_win_f_bot,
            Z_WIN_BOT - 0.004, Z_WIN_BOT + 0.028, side_sign, 0.076,
            "rubber_black", col, parent, end_sign=end_sign, n_y=5, outer_offset=0.003
        )
        _make_tapered_wall_strip(
            f"End{tag}_{s_lbl}_WinSealTop", Y_TAPER_START, y_win_f_top,
            Z_WIN_TOP - 0.028, Z_WIN_TOP + 0.005, side_sign, 0.076,
            "rubber_black", col, parent, end_sign=end_sign, n_y=5, outer_offset=0.003
        )


def _build_main_body_shell(root, col):
    """Straight 10.70 m main shell (-5.35 .. +5.35) with panoramic windows, 4 doorways, and roof shroud."""
    y_rear, y_front = -Y_TAPER_START, Y_TAPER_START
    length = y_front - y_rear
    doors_sorted = sorted(DOORS_SPEC, key=lambda d: d[1])
    solid_spans = []
    cur = y_rear
    for dtag, dy0, dy1, dyc in doors_sorted:
        if dy0 > cur + 0.02:
            solid_spans.append((cur, dy0))
        cur = dy1
    if y_front > cur + 0.02:
        solid_spans.append((cur, y_front))

    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        for idx, (ya, yb) in enumerate(solid_spans):
            slen = yb - ya
            syc = 0.5 * (ya + yb)
            make_box(f"Body_{slbl}_Blue_{idx}", (Z_WALL_THICK, slen + 0.008, Z_BLUE_TOP - Z_SKIRT_BOT),
                     location=(sx * (HALF_W - Z_WALL_THICK * 0.5), syc, 0.5 * (Z_SKIRT_BOT + Z_BLUE_TOP)),
                     bevel=0.004, mat_name="livery_drivesim_blue", col=col, parent=root)
            make_box(f"Body_{slbl}_Cyan_{idx}", (Z_WALL_THICK + 0.004, slen + 0.008, Z_CYAN_TOP - Z_BLUE_TOP + 0.008),
                     location=(sx * (HALF_W - Z_WALL_THICK * 0.5), syc, 0.5 * (Z_BLUE_TOP + Z_CYAN_TOP)),
                     bevel=0.003, mat_name="livery_drivesim_cyan", col=col, parent=root)
            make_box(f"Body_{slbl}_WhiteLow_{idx}", (Z_WALL_THICK, slen + 0.008, Z_WIN_BOT - Z_CYAN_TOP + 0.010),
                     location=(sx * (HALF_W - Z_WALL_THICK * 0.5), syc, 0.5 * (Z_CYAN_TOP + Z_WIN_BOT)),
                     bevel=0.004, mat_name="paint_polar_white", col=col, parent=root)
            z_in_bot = Z_FLOOR_HIGH if abs(syc) > Y_STEP_A - 0.1 else Z_FLOOR_LOW
            make_box(f"Body_{slbl}_InnerWall_{idx}", (0.018, slen + 0.004, Z_WIN_BOT - z_in_bot + 0.02),
                     location=(sx * (HALF_W - Z_WALL_THICK - 0.004), syc, 0.5 * (z_in_bot + Z_WIN_BOT)),
                     mat_name="interior_wall_light", col=col, parent=root)

            # Panoramic window seals & upper transom bar
            make_box(f"Body_{slbl}_WinSealBot_{idx}", (0.078, slen + 0.008, 0.032),
                     location=(sx * (HALF_W - 0.036), syc, Z_WIN_BOT + 0.012),
                     bevel=0.004, mat_name="rubber_black", col=col, parent=root)
            make_box(f"Body_{slbl}_WinSealTop_{idx}", (0.078, slen + 0.008, 0.032),
                     location=(sx * (HALF_W - 0.036), syc, Z_WIN_TOP - 0.012),
                     bevel=0.004, mat_name="rubber_black", col=col, parent=root)
            make_box(f"Body_{slbl}_Transom_{idx}", (0.034, slen + 0.008, 0.032),
                     location=(sx * (HALF_W - 0.028), syc, Z_TRANSOM),
                     bevel=0.003, mat_name="trim_black_matte", col=col, parent=root)

            n_bays = max(1, int(round(slen / 1.42)))
            for bi in range(n_bays + 1):
                py = ya + (bi / n_bays) * slen
                is_edge = (bi == 0 or bi == n_bays)
                p_w = 0.092 if is_edge else 0.068
                make_box(f"Body_{slbl}_Pillar_{idx}_{bi}", (0.072, p_w, Z_WIN_TOP - Z_WIN_BOT + 0.04),
                         location=(sx * (HALF_W - 0.035), py, 0.5 * (Z_WIN_BOT + Z_WIN_TOP)),
                         bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)

        # Doorway portals & sliding rails
        for dtag, dy0, dy1, dyc in doors_sorted:
            make_box(f"DoorFrame_{dtag}_{slbl}_Sill", (0.120, DOOR_WIDTH + 0.06, 0.115),
                     location=(sx * (HALF_W - 0.058), dyc, Z_FLOOR_LOW - 0.058),
                     bevel=0.005, mat_name="trim_black_matte", col=col, parent=root)
            for e_lbl, ey in [("R", dy0), ("F", dy1)]:
                make_box(f"DoorFrame_{dtag}_{slbl}_Post_{e_lbl}", (0.082, 0.052, Z_WIN_TOP - Z_SKIRT_BOT + 0.04),
                         location=(sx * (HALF_W - 0.038), ey, 0.5 * (Z_SKIRT_BOT + Z_WIN_TOP)),
                         bevel=0.004, mat_name="rubber_black", col=col, parent=root)
            make_box(f"DoorFrame_{dtag}_{slbl}_Rail", (0.092, DOOR_WIDTH + 1.15, 0.055),
                     location=(sx * (HALF_W - 0.036), dyc, Z_WIN_TOP + 0.032),
                     bevel=0.004, mat_name="trim_black_matte", col=col, parent=root)

        # Continuous upper white frieze, cyan roof stripe, and white/blue roof shroud
        make_box(f"Body_{slbl}_UpperFrieze", (Z_WALL_THICK + 0.006, length + 0.012, Z_ROOF_EDGE - Z_WIN_TOP + 0.012),
                 location=(sx * (HALF_W - Z_WALL_THICK * 0.5), 0.0, 0.5 * (Z_WIN_TOP + Z_ROOF_EDGE)),
                 bevel=0.006, mat_name="paint_polar_white", col=col, parent=root)
        make_box(f"Body_{slbl}_TopCyanStripe", (0.016, length + 0.010, 0.068),
                 location=(sx * (HALF_W + 0.002), 0.0, Z_ROOF_EDGE - 0.040),
                 bevel=0.002, mat_name="livery_drivesim_cyan", col=col, parent=root)
        make_box(f"Body_{slbl}_RoofShroud", (0.056, length + 0.010, Z_ROOF_SHROUD - Z_ROOF_EDGE + 0.025),
                 location=(sx * (HALF_W - 0.035), 0.0, 0.5 * (Z_ROOF_EDGE + Z_ROOF_SHROUD)),
                 bevel=0.008, mat_name="paint_polar_white", col=col, parent=root)
        make_box(f"Body_{slbl}_RoofShroudTrim", (0.062, length + 0.012, 0.026),
                 location=(sx * (HALF_W - 0.035), 0.0, Z_ROOF_SHROUD - 0.010),
                 bevel=0.004, mat_name="livery_drivesim_blue", col=col, parent=root)

        # Side orange LED destination display (`led_side_8`) centered between D1 and D2
        make_box(f"SideLED_{slbl}_Frame", (0.045, 0.96, 0.24),
                 location=(sx * (HALF_W - 0.012), 0.0, 2.66), bevel=0.006,
                 mat_name="gloss_black", col=col, parent=root)
        _make_decal_quad(f"SideLED_{slbl}_Matrix", (sx * (HALF_W + 0.010), 0.0, 2.66),
                         0.88, 0.18, "X", sx, "led_side_8", col, root)

        # DriveSim Transit livery decal & fleet number `451B` on both sides
        _make_decal_quad(f"Decal_DriveSim_{slbl}", (sx * HALF_W, 0.0, 0.905),
                         1.45, 0.16, "X", sx, "decal_drivesim", col, root)
        for fy in (4.92, -4.92):
            _make_decal_quad(f"Decal_Num_{slbl}_{fy:+.0f}", (sx * HALF_W, fy, 0.43),
                             0.42, 0.13, "X", sx, "decal_num_451B", col, root)
        for my in (5.05, -5.05):
            # Amber side clearance/repeater marker lamp
            make_box(f"SideMarker_{slbl}_{my:+.0f}", (0.018, 0.095, 0.032),
                     location=(sx * (HALF_W + 0.004), my, 0.56), bevel=0.004,
                     mat_name="amber_bulb", col=col, parent=root)

        # Bogie ventilation louver grilles on lower blue skirt
        for by in (Y_BOGIE_A, Y_BOGIE_B):
            make_box(f"SkirtVent_{slbl}_{by:+.1f}", (0.018, 0.56, 0.24),
                     location=(sx * (HALF_W + 0.002), by, 0.44), bevel=0.003,
                     mat_name="trim_black_matte", col=col, parent=root)

    # Roof deck, salon ceiling, ceiling light strip, and sleek low-profile HVAC pods (NO pantograph!)
    make_box("Body_RoofDeck", (WIDTH - 0.08, length + 0.016, 0.075),
             location=(0.0, 0.0, Z_ROOF_DECK - 0.028), bevel=0.006,
             mat_name="roof_deck_grey", col=col, parent=root)
    make_box("Body_CeilingPanel", (WIDTH - 0.14, length - 0.02, 0.045),
             location=(0.0, 0.0, Z_ROOF_EDGE - 0.065),
             mat_name="interior_ceiling_light", col=col, parent=root)
    make_box("Body_CeilingLightStrip", (0.28, length - 0.50, 0.022),
             location=(0.0, 0.0, Z_ROOF_EDGE - 0.092), bevel=0.004,
             mat_name="salon_light_strip", col=col, parent=root)

    # Two compact passenger-cabin HVAC rooftop pods (cleanly recessed inside roof shroud!)
    for hy, hlbl in [(2.15, "Front"), (-2.15, "Rear")]:
        make_box(f"Roof_HVAC_{hlbl}_Casing", (1.42, 2.35, 0.22),
                 location=(0.0, hy, Z_ROOF_DECK + 0.11), bevel=0.035,
                 mat_name="hvac_pod_grey", col=col, parent=root)
        for gx in (-0.38, 0.38):
            make_box(f"Roof_HVAC_{hlbl}_Grille_{gx:+.1f}", (0.50, 1.85, 0.025),
                     location=(gx, hy, Z_ROOF_DECK + 0.225), bevel=0.005,
                     mat_name="trim_black_matte", col=col, parent=root)
    # Central roof ventilation & auxiliary converter cover
    make_box("Roof_AuxBox_Center", (1.18, 1.55, 0.16),
             location=(0.0, 0.0, Z_ROOF_DECK + 0.08), bevel=0.020,
             mat_name="paint_polar_white", col=col, parent=root)
    # Anti-slip catwalk ribs along roof centerline
    for ry in (-4.45, 4.45):
        make_box(f"Roof_Walkway_{ry:+.1f}", (0.72, 1.35, 0.024),
                 location=(0.0, ry, Z_ROOF_DECK + 0.015), bevel=0.004,
                 mat_name="trim_black_matte", col=col, parent=root)


def _build_sliding_plug_doors(root, col):
    """Build 4 double-leaf plug-sliding doors (2 right + 2 left = 8 leaves) with exact NGT6C pivot names."""
    door_pivots = {}
    leaf_h = Z_WIN_TOP - Z_SKIRT_BOT - 0.025
    z_bot = Z_SKIRT_BOT + 0.015
    z_top = z_bot + leaf_h
    z_win0 = Z_WIN_BOT + 0.010
    z_win1 = Z_WIN_TOP - 0.065
    zc = 0.5 * (z_bot + z_top)

    for sx, slbl in [(1.0, "R"), (-1.0, "L")]:
        for dtag, dy0, dy1, dyc in DOORS_SPEC:
            for leaf_lbl, y_leaf_c, dir_y in [("F", dyc + DOOR_LEAF_W * 0.5, 1.0),
                                               ("R", dyc - DOOR_LEAF_W * 0.5, -1.0)]:
                pkey = f"Door_{slbl}_{dtag}_{leaf_lbl}"
                piv = make_empty(f"{pkey}_Pivot",
                                 location=(sx * (HALF_W - 0.024), y_leaf_c, zc),
                                 col=col, parent=root, size=0.08)
                door_pivots[pkey] = (piv, sx, dir_y)

                lw = DOOR_LEAF_W - 0.008
                thick = 0.048
                make_box(f"{pkey}_BlueBot", (thick, lw, Z_BLUE_TOP - z_bot),
                         location=(0.0, 0.0, 0.5 * (z_bot + Z_BLUE_TOP) - zc),
                         bevel=0.004, mat_name="livery_drivesim_blue", col=col, parent=piv)
                make_box(f"{pkey}_CyanMid", (thick + 0.003, lw, Z_CYAN_TOP - Z_BLUE_TOP + 0.006),
                         location=(0.0, 0.0, 0.5 * (Z_BLUE_TOP + Z_CYAN_TOP) - zc),
                         bevel=0.003, mat_name="livery_drivesim_cyan", col=col, parent=piv)
                make_box(f"{pkey}_WhiteSill", (thick, lw, z_win0 - Z_CYAN_TOP + 0.008),
                         location=(0.0, 0.0, 0.5 * (Z_CYAN_TOP + z_win0) - zc),
                         bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)
                make_box(f"{pkey}_TopBar", (thick, lw, z_top - z_win1 + 0.010),
                         location=(0.0, 0.0, 0.5 * (z_win1 + z_top) - zc),
                         bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)

                stile_w = 0.066
                for st_lbl, sy_off in [("Outer", dir_y * (lw * 0.5 - stile_w * 0.5)),
                                       ("Meet", -dir_y * (lw * 0.5 - stile_w * 0.5))]:
                    make_box(f"{pkey}_Stile_{st_lbl}", (thick, stile_w, z_win1 - z_win0 + 0.025),
                             location=(0.0, sy_off, 0.5 * (z_win0 + z_win1) - zc),
                             bevel=0.004, mat_name="paint_polar_white", col=col, parent=piv)

                make_box(f"{pkey}_RubberMeetEdge", (thick + 0.008, 0.024, leaf_h - 0.01),
                         location=(0.0, -dir_y * (lw * 0.5 - 0.002), 0.0),
                         bevel=0.005, mat_name="rubber_black", col=col, parent=piv)
                make_box(f"{pkey}_WinSealB", (thick + 0.006, lw - 0.11, 0.022),
                         location=(0.0, 0.0, z_win0 - zc + 0.006), mat_name="rubber_black", col=col, parent=piv)
                make_box(f"{pkey}_WinSealT", (thick + 0.006, lw - 0.11, 0.022),
                         location=(0.0, 0.0, z_win1 - zc - 0.006), mat_name="rubber_black", col=col, parent=piv)

                make_cylinder(f"{pkey}_InnerGrabBar", radius=0.014, depth=lw - 0.08, axis="Y",
                              location=(-sx * 0.044, 0.0, 1.12 - zc),
                              mat_name="pole_yellow", col=col, parent=piv)
                make_box(f"{pkey}_UpperCarriage", (0.078, 0.110, 0.042),
                         location=(-sx * 0.022, dir_y * (lw * 0.30), z_top - zc + 0.016),
                         bevel=0.004, mat_name="machined_steel", col=col, parent=piv)
                make_cylinder(f"{pkey}_ExtButtonRing", radius=0.034, depth=0.016, axis="X",
                              location=(sx * (thick * 0.5 + 0.005), -dir_y * (lw * 0.32), 1.18 - zc),
                              mat_name="pole_yellow", col=col, parent=piv)
                make_cylinder(f"{pkey}_ExtButtonCore", radius=0.022, depth=0.018, axis="X",
                              location=(sx * (thick * 0.5 + 0.008), -dir_y * (lw * 0.32), 1.18 - zc),
                              mat_name="btn_green", col=col, parent=piv)
    return door_pivots


# ========================================================================= 2. Bogies & Underbody
def _make_tram_wheel_bochum54(name, side_sign, col, parent):
    bm = bmesh.new()
    in_s = -side_sign
    hw = WHEEL_WIDTH * 0.5
    R = WHEEL_RADIUS
    Rf = FLANGE_RADIUS
    profile = [
        (in_s * (hw + 0.004), 0.115),
        (in_s * (hw + 0.004), 0.275),
        (in_s * (hw + 0.002), Rf - 0.005),
        (in_s * (hw - 0.012), Rf),
        (in_s * (hw - 0.024), R + 0.003),
        (in_s * (-hw + 0.006), R - 0.002),
        (in_s * (-hw),         R - 0.012),
        (in_s * (-hw),         0.268),
        (in_s * (-hw + 0.016), 0.258),
        (in_s * (-hw + 0.016), 0.115),
    ]
    n_seg = 28
    rings = []
    for k in range(n_seg):
        a = 2.0 * math.pi * k / n_seg
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((px, pr * ca, pr * sa)) for (px, pr) in profile])
    np_ = len(profile)
    for k in range(n_seg):
        k2 = (k + 1) % n_seg
        for p in range(np_):
            p2 = (p + 1) % np_
            bm.faces.new((rings[k][p], rings[k][p2], rings[k2][p2], rings[k2][p]))
    create_mesh_object(f"{name}_TireBandage", bm, mat_name="rail_wheel_tread",
                       col=col, parent=parent, smooth=True, edge_split_deg=36.0)
    make_cylinder(f"{name}_HubWeb", radius=0.255, depth=0.088, segments=22, axis="X",
                  bevel=0.006, mat_name="rail_wheel_web", col=col, parent=parent)
    make_hollow_cylinder(f"{name}_RubberDampRing", r_outer=0.268, r_inner=0.228, depth=0.098,
                         segments=22, axis="X", mat_name="rubber_black", col=col, parent=parent)
    make_cylinder(f"{name}_CenterCap", radius=0.092, depth=0.145, segments=18, axis="X",
                  location=(side_sign * 0.020, 0.0, 0.0), bevel=0.010,
                  mat_name="bogie_frame_grey", col=col, parent=parent)
    disc = make_cylinder(f"{name}_BrakeDisc", radius=0.225, depth=0.026, segments=24, axis="X",
                         location=(side_sign * 0.072, 0.0, 0.0), bevel=0.003,
                         mat_name="brake_disc_steel", col=col, parent=parent)
    assign_planar_uv(disc.data, axis="X")


def _build_trailer_bogie(tag, y_center, end_sign, root, col):
    steer_piv = make_empty(f"Bogie_{tag}_Steer_Pivot", location=(0.0, y_center, WHEEL_RADIUS),
                           col=col, parent=root, size=0.12)
    spin_pivots = []
    wb_half = BOGIE_WB * 0.5
    wx = WHEEL_TRACK_X

    make_box(f"Bogie_{tag}_BolsterBeam", (1.88, 0.34, 0.145),
             location=(0.0, 0.0, 0.065), bevel=0.010,
             mat_name="bogie_frame_grey", col=col, parent=steer_piv)
    make_cylinder(f"Bogie_{tag}_KingpinTurret", radius=0.195, depth=0.26, segments=20, axis="Z",
                  location=(0.0, 0.0, 0.175), bevel=0.010,
                  mat_name="chassis_black", col=col, parent=steer_piv)

    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_box(f"Bogie_{tag}_SideFrame_{slbl}", (0.115, 2.34, 0.160),
                 location=(sx * 0.955, 0.0, 0.045), bevel=0.012,
                 mat_name="bogie_frame_grey", col=col, parent=steer_piv)
        for ai, ay in enumerate([wb_half, -wb_half]):
            make_box(f"Bogie_{tag}_AxleBox_{slbl}_{ai+1}", (0.155, 0.24, 0.22),
                     location=(sx * 0.935, ay, 0.005), bevel=0.012,
                     mat_name="cast_iron", col=col, parent=steer_piv)
            make_box(f"Bogie_{tag}_Caliper_{slbl}_{ai+1}", (0.095, 0.165, 0.135),
                     location=(sx * (wx + 0.072), ay - (0.19 if ai == 0 else -0.19), 0.025),
                     bevel=0.010, mat_name="brake_caliper_yellow", col=col, parent=steer_piv)
        for sy_o, sylbl in [(-0.26, "R"), (0.26, "F")]:
            make_coil_spring(f"Bogie_{tag}_SecSpring_{slbl}_{sylbl}", radius=0.082, wire_radius=0.013,
                             height=0.220, turns=5.0, location=(sx * 0.955, sy_o, 0.195),
                             mat_name="spring_blue", col=col, parent=steer_piv)
        make_cylinder(f"Bogie_{tag}_DamperCyl_{slbl}", radius=0.032, depth=0.22, segments=14, axis="Z",
                      location=(sx * 0.955, 0.0, 0.190), mat_name="spring_red", col=col, parent=steer_piv)
        make_box(f"Bogie_{tag}_MagBrake_Coil_{slbl}", (0.115, 0.96, 0.130),
                 location=(sx * wx, 0.0, -0.215), bevel=0.010,
                 mat_name="mag_brake_coil", col=col, parent=steer_piv)
        make_box(f"Bogie_{tag}_MagBrake_Shoe_{slbl}", (0.092, 1.02, 0.038),
                 location=(sx * wx, 0.0, -0.292), bevel=0.005,
                 mat_name="machined_steel", col=col, parent=steer_piv)

    for ey_lbl, ey in [("Front", 1.14), ("Rear", -1.14)]:
        make_box(f"Bogie_{tag}_EndCrossBeam_{ey_lbl}", (1.96, 0.115, 0.125),
                 location=(0.0, ey, 0.045), bevel=0.008,
                 mat_name="bogie_frame_grey", col=col, parent=steer_piv)

    for ai, ay in enumerate([wb_half, -wb_half]):
        axle_piv = make_empty(f"Bogie_{tag}_Axle{ai+1}_Spin_Pivot",
                              location=(0.0, ay, 0.0), col=col, parent=steer_piv, size=0.09)
        spin_pivots.append(axle_piv)
        make_cylinder(f"Bogie_{tag}_Axle{ai+1}_Shaft", radius=0.058, depth=1.92, segments=18, axis="X",
                      mat_name="machined_steel", col=col, parent=axle_piv)
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            wpiv = make_empty(f"Bogie_{tag}_Axle{ai+1}_Wheel_{slbl}_Pos",
                              location=(sx * wx, 0.0, 0.0), col=col, parent=axle_piv, size=0.06)
            _make_tram_wheel_bochum54(f"Bogie_{tag}_Axle{ai+1}_Wheel_{slbl}", sx, col, wpiv)

    return steer_piv, spin_pivots


def _build_underbody_and_bogies(root, col):
    # Central low-floor steel underframe & end bogie subframes
    make_box("Underbody_CenterPan", (2.14, 6.20, 0.095),
             location=(0.0, 0.0, Z_FLOOR_LOW - 0.065), bevel=0.008,
             mat_name="chassis_black", col=col, parent=root)
    for tag, yc in [("Front", 4.55), ("Rear", -4.55)]:
        make_box(f"Underbody_{tag}Deck", (2.06, 2.95, 0.095),
                 location=(0.0, yc, Z_FLOOR_HIGH - 0.065), bevel=0.008,
                 mat_name="chassis_black", col=col, parent=root)
    # Auxiliary brake air tanks & battery box under low-floor center
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_cylinder(f"Underbody_AirTank_{slbl}", radius=0.105, depth=1.15, segments=16, axis="Y",
                      location=(sx * 0.56, 0.0, Z_UNDER_LOW + 0.01),
                      mat_name="bogie_frame_grey", col=col, parent=root)

    piv_a, spins_a = _build_trailer_bogie("A", Y_BOGIE_A,  1.0, root, col)
    piv_b, spins_b = _build_trailer_bogie("B", Y_BOGIE_B, -1.0, root, col)
    return {
        "bogie_A": piv_a,
        "bogie_B": piv_b,
        "wheel_spins": spins_a + spins_b,
    }


# ========================================================================= 3. Low-Floor Passenger Salon
def _add_passenger_seat(name, x, y, z_floor, facing_sign, col, parent):
    zs = z_floor + 0.435
    make_box(f"{name}_Pedestal", (0.085, 0.095, 0.43),
             location=(x, y - facing_sign * 0.04, z_floor + 0.215), bevel=0.006,
             mat_name="chassis_black", col=col, parent=parent)
    make_box(f"{name}_ShellBase", (0.425, 0.435, 0.048),
             location=(x, y, zs), bevel=0.014,
             mat_name="seat_shell_grey", col=col, parent=parent)
    make_box(f"{name}_PadSeat", (0.375, 0.365, 0.036),
             location=(x, y + facing_sign * 0.015, zs + 0.026), bevel=0.012,
             mat_name="seat_fabric", col=col, parent=parent)
    y_back = y - facing_sign * 0.195
    pitch = facing_sign * math.radians(11.0)
    make_box(f"{name}_ShellBack", (0.415, 0.046, 0.50),
             location=(x, y_back, zs + 0.255), rotation=(pitch, 0.0, 0.0), bevel=0.014,
             mat_name="seat_shell_grey", col=col, parent=parent)
    make_box(f"{name}_PadBack", (0.365, 0.034, 0.41),
             location=(x, y_back + facing_sign * 0.022, zs + 0.248), rotation=(pitch, 0.0, 0.0), bevel=0.010,
             mat_name="seat_fabric", col=col, parent=parent)
    hx = x - (0.145 if x > 0 else -0.145)
    make_box(f"{name}_GrabHandle", (0.125, 0.048, 0.072),
             location=(hx, y_back - facing_sign * 0.046, zs + 0.486), rotation=(pitch, 0.0, 0.0), bevel=0.008,
             mat_name="pole_yellow", col=col, parent=parent)


def _build_interior(root, col):
    # Floors (center low-floor + end bogie platforms)
    floor_zones = [
        ("Center_Low", Y_STEP_B - 0.02, Y_STEP_A + 0.02, Z_FLOOR_LOW,  2.18),
        ("Front_High", Y_STEP_A + 0.02, 5.95,            Z_FLOOR_HIGH, 2.04),
        ("Rear_High",  -5.95,           Y_STEP_B - 0.02, Z_FLOOR_HIGH, 2.04),
    ]
    for zname, y0, y1, zt, fw in floor_zones:
        fl = make_box(f"Salon_Floor_{zname}", (fw, y1 - y0, 0.036),
                      location=(0.0, 0.5 * (y0 + y1), zt - 0.016),
                      mat_name="floor_tram_altros", col=col, parent=root)
        assign_planar_uv(fl.data, axis="Z")

    # Yellow door threshold strips & interior steps
    for dtag, dy0, dy1, dyc in DOORS_SPEC:
        for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
            make_box(f"Salon_DoorEdgeYellow_{dtag}_{slbl}", (0.11, DOOR_WIDTH, 0.012),
                     location=(sx * (HALF_W - 0.135), dyc, Z_FLOOR_LOW + 0.002),
                     mat_name="pole_yellow", col=col, parent=root)
    for tag, sy, esign in [("Front", Y_STEP_A, 1.0), ("Rear", Y_STEP_B, -1.0)]:
        make_box(f"Salon_Step_{tag}_Mid", (2.14, 0.28, 0.12),
                 location=(0.0, sy - esign * 0.14, Z_FLOOR_LOW + 0.055), bevel=0.005,
                 mat_name="floor_tram_altros", col=col, parent=root)
        make_box(f"Salon_Step_{tag}_TopYellow", (2.14, 0.045, 0.018),
                 location=(0.0, sy + esign * 0.02, Z_FLOOR_HIGH + 0.002),
                 mat_name="pole_yellow", col=col, parent=root)

    # 28 passenger seats (2+2 over front & rear bogies, 2+1 + wheelchair bay in low-floor center)
    sc = 0
    for sy, face in [(3.55, 1.0), (4.45, -1.0), (5.35, -1.0)]:
        xs = (-0.84, -0.42, 0.42, 0.84) if abs(sy) < 5.0 else (-0.64, 0.0, 0.64)
        for sx in xs:
            sc += 1
            _add_passenger_seat(f"Seat_{sc:02d}_F", sx, sy, Z_FLOOR_HIGH, face, col, root)
    for sy, face in [(-3.55, -1.0), (-4.45, 1.0), (-5.35, 1.0)]:
        xs = (-0.84, -0.42, 0.42, 0.84) if abs(sy) < 5.0 else (-0.64, 0.0, 0.64)
        for sx in xs:
            sc += 1
            _add_passenger_seat(f"Seat_{sc:02d}_R", sx, sy, Z_FLOOR_HIGH, face, col, root)
    # Center low-floor bay (between D1 and D2, Y in [-1.15 .. +1.15]): 2+1 seats on left, wheelchair bay on right
    for sy, face in [(-0.65, 1.0), (0.65, -1.0)]:
        for sx in (-0.84, -0.42):
            sc += 1
            _add_passenger_seat(f"Seat_{sc:02d}_Mid", sx, sy, Z_FLOOR_LOW, face, col, root)
    # Wheelchair/stroller bay on right center (+X, Y in [-0.85 .. +0.85])
    make_box("WheelchairBay_BackPad", (0.095, 1.35, 0.24),
             location=(1.045, 0.0, Z_FLOOR_LOW + 0.62), bevel=0.024,
             mat_name="seat_fabric", col=col, parent=root)
    for fy_o in (-0.32, 0.32):
        sc += 1
        make_box(f"FlipSeat_{sc:02d}_Cush", (0.34, 0.38, 0.055),
                 location=(0.86, fy_o, Z_FLOOR_LOW + 0.44), bevel=0.014,
                 mat_name="seat_fabric", col=col, parent=root)
        make_box(f"FlipSeat_{sc:02d}_Mount", (0.14, 0.06, 0.68),
                 location=(1.00, fy_o, Z_FLOOR_LOW + 0.33),
                 mat_name="chassis_black", col=col, parent=root)

    # Overhead blue grab rails + vertical yellow stanchions + STOP buttons + ticket validators
    z_ceil = Z_ROOF_EDGE - 0.065
    z_oh = 2.160
    for sx, slbl in [(-1.0, "L"), (1.0, "R")]:
        make_cylinder(f"Handrail_Overhead_{slbl}", radius=0.017, depth=10.2,
                      segments=12, axis="Y", location=(sx * 0.46, 0.0, z_oh),
                      mat_name="pole_blue", col=col, parent=root)
        for hi, hy in enumerate([-4.5, -2.5, -0.5, 0.5, 2.5, 4.5]):
            make_cylinder(f"Handrail_Drop_{slbl}_{hi+1}", radius=0.014,
                          depth=(z_ceil - z_oh + 0.04), segments=10, axis="Z",
                          location=(sx * 0.46, hy, 0.5 * (z_oh + z_ceil) + 0.01),
                          mat_name="pole_blue", col=col, parent=root)
        for si, sy in enumerate([-3.5, -1.8, -0.6, 0.6, 1.8, 3.5]):
            make_box(f"Strap_{slbl}_{si+1}_Clip", (0.040, 0.034, 0.044),
                     location=(sx * 0.46, sy, z_oh), mat_name="trim_black_matte", col=col, parent=root)
            make_box(f"Strap_{slbl}_{si+1}_Belt", (0.010, 0.026, 0.140),
                     location=(sx * 0.46, sy, z_oh - 0.086), mat_name="rubber_black", col=col, parent=root)
            make_box(f"Strap_{slbl}_{si+1}_Handle", (0.020, 0.100, 0.024),
                     location=(sx * 0.46, sy, z_oh - 0.160), bevel=0.006,
                     mat_name="pole_yellow", col=col, parent=root)

    vert_poles = [
        ("D1_R_F",  0.88,  2.86, Z_FLOOR_LOW, True,  True),
        ("D1_R_R",  0.88,  1.34, Z_FLOOR_LOW, True,  False),
        ("D1_L_F", -0.88,  2.86, Z_FLOOR_LOW, True,  False),
        ("D1_L_R", -0.88,  1.34, Z_FLOOR_LOW, True,  True),
        ("D2_R_F",  0.88, -1.34, Z_FLOOR_LOW, True,  False),
        ("D2_R_R",  0.88, -2.86, Z_FLOOR_LOW, True,  True),
        ("D2_L_F", -0.88, -1.34, Z_FLOOR_LOW, True,  True),
        ("D2_L_R", -0.88, -2.86, Z_FLOOR_LOW, True,  False),
        ("Mid_L",  -0.46,  0.00, Z_FLOOR_LOW, True,  False),
        ("Mid_R",   0.46,  0.00, Z_FLOOR_LOW, True,  False),
        ("HiF_L",  -0.46,  3.95, Z_FLOOR_HIGH, False, False),
        ("HiF_R",   0.46,  3.95, Z_FLOOR_HIGH, False, False),
        ("HiR_L",  -0.46, -3.95, Z_FLOOR_HIGH, False, False),
        ("HiR_R",   0.46, -3.95, Z_FLOOR_HIGH, False, False),
    ]
    for pname, px, py, zf, has_stop, has_val in vert_poles:
        make_cylinder(f"VertPole_{pname}", radius=0.017, depth=(z_ceil - zf) + 0.030,
                      segments=12, axis="Z", location=(px, py, 0.5 * (zf + z_ceil)),
                      mat_name="pole_yellow", col=col, parent=root)
        if abs(px) > 0.65:
            sx = 1.0 if px > 0 else -1.0
            make_cylinder(f"VertPole_{pname}_CrossTie", radius=0.014, depth=0.45, segments=10, axis="X",
                          location=(sx * 0.67, py, z_oh), mat_name="pole_yellow", col=col, parent=root)
        if has_stop:
            make_box(f"StopBtn_{pname}_Housing", (0.044, 0.056, 0.115),
                     location=(px, py, 1.38), bevel=0.008,
                     mat_name="btn_orange", col=col, parent=root)
            make_box(f"StopBtn_{pname}_Cap", (0.052, 0.034, 0.054),
                     location=(px, py, 1.38), bevel=0.004,
                     mat_name="btn_red", col=col, parent=root)
        if has_val:
            sx_in = -1.0 if px > 0 else 1.0
            make_box(f"Validator_{pname}_Body", (0.125, 0.145, 0.215),
                     location=(px + sx_in * 0.068, py, 1.15), bevel=0.012,
                     mat_name="pole_yellow", col=col, parent=root)
            make_box(f"Validator_{pname}_Slot", (0.132, 0.085, 0.026),
                     location=(px + sx_in * 0.068, py, 1.19),
                     mat_name="trim_black_matte", col=col, parent=root)


def _add_driver(obj, prop_path, index, root_obj, custom_prop, expr):
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "val"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root_obj
    v.targets[0].data_path = f'["{custom_prop}"]'
    d.expression = expr


def _setup_drivers(root, door_pivots, bogie_pivots):
    props = {
        "open_door_R":     (0.0, 0.0, 1.0),
        "open_door_L":     (0.0, 0.0, 1.0),
        "steer_angle_deg": (0.0, -25.0, 25.0),
        "wheel_spin_deg":  (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    for pkey, (piv, sx, dir_y) in door_pivots.items():
        prop_name = "open_door_R" if sx > 0 else "open_door_L"
        x0, y0 = piv.location.x, piv.location.y
        _add_driver(piv, "location", 0, root, prop_name, f"{x0:.5f} + ({sx:+.1f}) * 0.095 * min(1.0, val * 2.5)")
        _add_driver(piv, "location", 1, root, prop_name, f"{y0:.5f} + ({dir_y:+.1f}) * 0.560 * val")

    _add_driver(bogie_pivots["bogie_A"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val) * 0.30")
    _add_driver(bogie_pivots["bogie_B"], "rotation_euler", 2, root, "steer_angle_deg", "-radians(val) * 0.30")
    for spiv in bogie_pivots["wheel_spins"]:
        _add_driver(spiv, "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")


def _setup_studio_and_render(root):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.34, 0.38, 0.44, 1.0)
    bg.inputs["Strength"].default_value = 0.95
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.20, 0.22, 0.25, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.38
    floor.data.materials.append(fmat)

    for lname, loc, tgt, energy, sx, sy in [
        ("KeyLight",  (14.0, 12.0, 12.0), (0, 0, 1.6), 4500.0, 12.0, 10.0),
        ("FillLight", (-14.0, -10.0, 10.0), (0, 0, 1.6), 2400.0, 12.0, 10.0),
        ("TopSoft",   (0.0, 0.0, 15.0),   (0, 0, 1.6), 2200.0, 16.0, 8.0),
    ]:
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)

    os.makedirs(RENDER_DIR, exist_ok=True)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    col_st.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        ("01_front34.png",   (10.8,  10.8, 3.6), (0.0, 0.2, 1.65), 0.0),
        ("02_rear34.png",    (10.8, -10.8, 3.6), (0.0, -0.2, 1.65), 0.0),
        ("03_side_ortho.png", (16.5,  0.0, 1.85), (0.0, 0.0, 1.65), 0.0),
        ("04_doors_open.png", (10.5,  5.5, 2.8), (0.0, 0.0, 1.55), 1.0),
    ]
    for fname, loc, tgt, door_v in shots:
        root["open_door_R"] = door_v
        bpy.context.view_layer.update()
        cam_obj.location = loc
        cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)
    root["open_door_R"] = 0.0
    bpy.context.view_layer.update()


def main():
    ensure_textures()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = make_empty("DUEWAG_NB4_Trailer_Root", location=(0.0, 0.0, 0.0), size=0.35)

    col_body = get_or_create_collection("01_Body_Shell_Doors")
    col_bogie = get_or_create_collection("02_Bogies_Underbody")
    col_int = get_or_create_collection("03_Interior_Salon")

    _build_main_body_shell(root, col_body)
    _build_end_mask("Front",  1.0, False, col_body, root)
    _build_end_mask("Rear",  -1.0, True,  col_body, root)
    door_pivots = _build_sliding_plug_doors(root, col_body)
    bogie_pivots = _build_underbody_and_bogies(root, col_bogie)
    _build_interior(root, col_int)
    _setup_drivers(root, door_pivots, bogie_pivots)

    # Export clean game GLB (before adding studio objects!)
    os.makedirs(EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_DIR, "DUEWAG_NB4_1998_Trailer.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", export_apply=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
    )
    print(f"[EXPORT] Raw GLB: {glb_path} ({os.path.getsize(glb_path) / 1024:.1f} KB)")

    # Add studio + render visual verification shots, then save .blend
    _setup_studio_and_render(root)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"[SAVE] Blend: {BLEND_PATH} ({os.path.getsize(BLEND_PATH) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
