#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Shared Blender 5.3 PBR material, sculpted geometry, wheel, cockpit, and
progressive LOD0/LOD1/LOD2 GLB export utilities for DriveSim v3.0.0 vehicles.

Coordinate system (matches all driving-simulator.blend vehicles):
  +Y = forward (front bumper)
  -Y = rear
  +X = right (passenger / sliding side door)
  -X = left (driver LHD)
  +Z = up (road surface at Z = 0.0)
"""

import json
import math
import os
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(BASE_DIR, "textures")

PIVOT_PREFIXES = (
    "door_", "hood", "trunk", "tailgate", "reardoor", "wheel_",
    "steeringwheel", "steeringcolumn", "stalk_", "navscreen",
    "headlight_", "sprinter_cockpit",
)

INTERIOR_STRIP_PATTERNS = (
    "engine_", "radiator", "battery", "airbox", "exhaust_muffler",
    "pedal", "floor_mat", "carpet", "headliner", "seat_", "dash_",
    "interior_", "console", "shifter", "handbrake", "sunvisor",
    "dome_light", "door_card", "armrest", "cluster", "radio",
    "hvac", "bulkhead_glass", "cargo_rib", "cargo_tie", "cargo_wall",
    "caliper", "brake_pad", "dust_shield", "valve_stem",
)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def tex_path(filename):
    return os.path.join(TEX_DIR, filename)


def load_image(filename, non_color=False):
    path = tex_path(filename)
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        try:
            img.colorspace_settings.name = "Non-Color"
        except Exception:
            pass
    return img


def make_pbr_mat(
    name,
    base_color=(0.5, 0.5, 0.5),
    metallic=0.0,
    roughness=0.45,
    coat=0.0,
    coat_roughness=0.08,
    alpha=1.0,
    emission=None,
    emission_strength=0.0,
    albedo_tex=None,
    bump_tex=None,
    bump_strength=0.22,
    bump_distance=0.008,
    normal_tex=None,
    normal_strength=1.0,
    rough_tex=None,
    tex_scale=(1.0, 1.0),
    emit_from_albedo=False,
    ior=1.48,
):
    """Create a glTF-clean Principled BSDF material with optional packed image maps."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (base_color[0], base_color[1], base_color[2], alpha)
    mat.metallic = metallic
    mat.roughness = roughness
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (base_color[0], base_color[1], base_color[2], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if coat > 0.0 and "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if alpha < 0.999 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"

    need_mapping = any(x is not None for x in (albedo_tex, bump_tex, normal_tex, rough_tex)) and (
        abs(tex_scale[0] - 1.0) > 1e-4 or abs(tex_scale[1] - 1.0) > 1e-4
    )
    vec_out = None
    if need_mapping:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (tex_scale[0], tex_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        vec_out = mp.outputs["Vector"]

    alb_node = None
    if albedo_tex:
        alb_node = nt.nodes.new("ShaderNodeTexImage")
        alb_node.image = load_image(albedo_tex, non_color=False)
        if vec_out is not None:
            nt.links.new(vec_out, alb_node.inputs["Vector"])
        nt.links.new(alb_node.outputs["Color"], bsdf.inputs["Base Color"])

    if rough_tex:
        rn = nt.nodes.new("ShaderNodeTexImage")
        rn.image = load_image(rough_tex, non_color=True)
        if vec_out is not None:
            nt.links.new(vec_out, rn.inputs["Vector"])
        nt.links.new(rn.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_tex:
        nn = nt.nodes.new("ShaderNodeTexImage")
        nn.image = load_image(normal_tex, non_color=True)
        if vec_out is not None:
            nt.links.new(vec_out, nn.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(nn.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    elif bump_tex:
        bn = nt.nodes.new("ShaderNodeTexImage")
        bn.image = load_image(bump_tex, non_color=True)
        if vec_out is not None:
            nt.links.new(vec_out, bn.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_distance
        nt.links.new(bn.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emit_from_albedo and alb_node is not None and emission_strength > 0.0:
        for sock in ("Emission Color", "Emission"):
            if sock in bsdf.inputs:
                nt.links.new(alb_node.outputs["Color"], bsdf.inputs[sock])
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    elif emission is not None and emission_strength > 0.0:
        for sock in ("Emission Color", "Emission"):
            if sock in bsdf.inputs:
                bsdf.inputs[sock].default_value = (emission[0], emission[1], emission[2], 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_common_palette(paint_rgba, paint_tex=None, paint_rough_tex=None, paint_metallic=0.22, paint_roughness=0.24, paint_coat=0.65):
    """Standard high-detail PBR material palette shared across upgraded v3.0.0 vehicles."""
    return {
        "paint": make_pbr_mat(
            "Paint", paint_rgba, metallic=paint_metallic, roughness=paint_roughness,
            coat=paint_coat, coat_roughness=0.07,
            albedo_tex=paint_tex, rough_tex=paint_rough_tex,
        ),
        "paint_accent": make_pbr_mat("Paint_Accent_Dark", (0.12, 0.14, 0.16), metallic=0.28, roughness=0.42, coat=0.25),
        "dark_trim": make_pbr_mat("Black_Plastic_Trim", (0.032, 0.035, 0.040), metallic=0.04, roughness=0.46, coat=0.14),
        "rubber_seal": make_pbr_mat("Rubber_Seal", (0.026, 0.028, 0.032), metallic=0.0, roughness=0.74),
        "tire_van": make_pbr_mat("Tire_Van_Rubber", (0.04, 0.042, 0.046), metallic=0.0, roughness=0.80, albedo_tex="tire_van_albedo.png", bump_tex="tire_van_tread_bump.png", bump_strength=0.34, bump_distance=0.008),
        "tire_mud": make_pbr_mat("Tire_Mud_Rubber", (0.045, 0.044, 0.042), metallic=0.0, roughness=0.84, albedo_tex="tire_mud_albedo.png", bump_tex="tire_mud_bump.png", bump_strength=0.42, bump_distance=0.012),
        "steel": make_pbr_mat("Chassis_Steel", (0.12, 0.13, 0.145), metallic=0.76, roughness=0.46, albedo_tex="weathered_steel_albedo.png", rough_tex="weathered_steel_rough.png"),
        "steel_bright": make_pbr_mat("Steel_Machined", (0.64, 0.66, 0.70), metallic=0.88, roughness=0.24),
        "diamond_plate": make_pbr_mat("Steel_DiamondPlate", (0.48, 0.50, 0.53), metallic=0.82, roughness=0.36, albedo_tex="diamond_plate_albedo.png", bump_tex="diamond_plate_bump.png", bump_strength=0.36, bump_distance=0.006, tex_scale=(2.2, 2.2)),
        "chrome": make_pbr_mat("Chrome_Polished", (0.90, 0.92, 0.94), metallic=0.98, roughness=0.08),
        "alloy": make_pbr_mat("Wheel_Alloy", (0.72, 0.74, 0.77), metallic=0.85, roughness=0.24),
        "wheel_dark": make_pbr_mat("Wheel_Steel_Gunmetal", (0.17, 0.18, 0.20), metallic=0.74, roughness=0.36),
        "brake_rotor": make_pbr_mat("Brake_Rotor_Steel", (0.58, 0.60, 0.62), metallic=0.86, roughness=0.32, albedo_tex="brake_rotor_tex.png"),
        "red_accent": make_pbr_mat("Red_Accent", (0.74, 0.07, 0.06), metallic=0.32, roughness=0.30, coat=0.4),
        "yellow_accent": make_pbr_mat("Yellow_Safety", (0.88, 0.62, 0.06), metallic=0.14, roughness=0.34, coat=0.3),
        "orange_rescue": make_pbr_mat("Orange_Rescue", (0.86, 0.30, 0.04), metallic=0.18, roughness=0.32, coat=0.45),
        "interior": make_pbr_mat("Interior_Dash_Charcoal", (0.075, 0.080, 0.088), metallic=0.0, roughness=0.68, bump_tex="dash_grain_bump.png", bump_strength=0.10, bump_distance=0.002, tex_scale=(5.0, 5.0)),
        "interior_slate": make_pbr_mat("Interior_Slate_Grey", (0.14, 0.15, 0.165), metallic=0.0, roughness=0.64, bump_tex="dash_grain_bump.png", bump_strength=0.08, bump_distance=0.002, tex_scale=(4.0, 4.0)),
        "seat": make_pbr_mat("Seat_Fabric_Woven", (0.16, 0.18, 0.20), metallic=0.0, roughness=0.88, albedo_tex="seat_fabric_albedo.png", bump_tex="seat_fabric_bump.png", bump_strength=0.18, bump_distance=0.003, tex_scale=(3.5, 3.5)),
        "cargo_floor": make_pbr_mat("Cargo_Plywood_Phenolic", (0.28, 0.20, 0.14), metallic=0.0, roughness=0.72, albedo_tex="cargo_plywood_albedo.png", bump_tex="cargo_plywood_bump.png", bump_strength=0.25, bump_distance=0.004, tex_scale=(1.6, 1.6)),
        "cargo_birch": make_pbr_mat("Cargo_Birch_Lining", (0.68, 0.56, 0.40), metallic=0.0, roughness=0.76, albedo_tex="cargo_birch_wall.png", tex_scale=(1.5, 1.5)),
        "cargo_wall": make_pbr_mat("Cargo_Galvanized_Steel", (0.62, 0.64, 0.66), metallic=0.38, roughness=0.48),
        "spruce_bark": make_pbr_mat("Timber_Spruce_Bark", (0.34, 0.25, 0.17), metallic=0.0, roughness=0.90, albedo_tex="polyhaven_bark_albedo.png", normal_tex="polyhaven_bark_nor.png", normal_strength=1.35, rough_tex="polyhaven_bark_rough.png"),
        "spruce_end": make_pbr_mat("Timber_Spruce_EndGrain", (0.80, 0.66, 0.44), metallic=0.0, roughness=0.82, albedo_tex="timber_endgrain_hd.png", bump_tex="timber_endgrain_bump.png", bump_strength=0.35, bump_distance=0.008),
        "canvas_tarp": make_pbr_mat("Cargo_Canvas_Tarp", (0.34, 0.36, 0.28), metallic=0.0, roughness=0.88, albedo_tex="canvas_tarp_albedo.png", bump_tex="canvas_tarp_bump.png", bump_strength=0.36, bump_distance=0.012, tex_scale=(2.0, 2.0)),
        "glass": make_pbr_mat("Window_Glass", (0.10, 0.16, 0.20), metallic=0.08, roughness=0.05, coat=0.85, alpha=0.32, ior=1.52),
        "glass_tint": make_pbr_mat("Window_Glass_Tinted", (0.05, 0.08, 0.10), metallic=0.10, roughness=0.06, coat=0.85, alpha=0.56, ior=1.52),
        "headlight_crystal": make_pbr_mat("Headlight_Crystal_Round", (0.94, 0.94, 0.90), metallic=0.18, roughness=0.08, coat=0.9, albedo_tex="headlight_round_crystal.png", bump_tex="headlight_flute_bump.png", bump_strength=0.16, bump_distance=0.003, emit_from_albedo=True, emission_strength=0.65),
        "headlight_sprinter": make_pbr_mat("Headlight_Sprinter_Atlas", (0.94, 0.94, 0.90), metallic=0.16, roughness=0.09, coat=0.9, albedo_tex="headlight_sprinter_atlas.png", bump_tex="headlight_flute_bump.png", bump_strength=0.15, bump_distance=0.003, emit_from_albedo=True, emission_strength=0.55),
        "headlight_led": make_pbr_mat("Headlight_LED_Bar", (0.95, 0.97, 1.00), metallic=0.10, roughness=0.08, emission=(0.95, 0.97, 1.00), emission_strength=1.5),
        "taillight_sprinter": make_pbr_mat("Taillight_Sprinter_Atlas", (0.82, 0.12, 0.08), metallic=0.06, roughness=0.14, coat=0.8, albedo_tex="taillight_sprinter_atlas.png", bump_tex="taillight_prism_bump.png", bump_strength=0.22, bump_distance=0.004, emit_from_albedo=True, emission_strength=0.45),
        "taillight": make_pbr_mat("Taillight_Red", (0.72, 0.04, 0.03), metallic=0.05, roughness=0.14, coat=0.8, bump_tex="taillight_prism_bump.png", bump_strength=0.24, bump_distance=0.004, emission=(0.88, 0.05, 0.03), emission_strength=0.65),
        "amber": make_pbr_mat("Indicator_Amber", (0.88, 0.42, 0.03), metallic=0.05, roughness=0.16, coat=0.75, bump_tex="taillight_prism_bump.png", bump_strength=0.20, bump_distance=0.003, emission=(0.96, 0.46, 0.03), emission_strength=0.75),
        "reverse": make_pbr_mat("Reverse_White", (0.90, 0.92, 0.94), metallic=0.05, roughness=0.14, coat=0.75, bump_tex="taillight_prism_bump.png", bump_strength=0.18, bump_distance=0.003),
        "mirror": make_pbr_mat("Mirror_Glass", (0.86, 0.89, 0.92), metallic=0.98, roughness=0.03),
        "navscreen": make_pbr_mat("NavScreen_Topo", (0.12, 0.22, 0.28), metallic=0.0, roughness=0.16, albedo_tex="offroad_nav_topo.png", emit_from_albedo=True, emission_strength=0.75),
        "chevron_rw": make_pbr_mat("Chevron_RedWhite", (0.9, 0.9, 0.9), metallic=0.06, roughness=0.28, coat=0.4, albedo_tex="chevron_red_white.png"),
        "chevron_yb": make_pbr_mat("Chevron_YellowBlack", (0.9, 0.8, 0.1), metallic=0.08, roughness=0.36, albedo_tex="chevron_yellow_black.png"),
        "decal_drivesim": make_pbr_mat("Decal_DriveSim", (0.92, 0.94, 0.96), metallic=0.04, roughness=0.26, coat=0.4, albedo_tex="decal_drivesim_van.png"),
        "engine_alu": make_pbr_mat("Engine_CastAlloy", (0.50, 0.52, 0.55), metallic=0.80, roughness=0.38),
        "radiator": make_pbr_mat("Radiator_Core", (0.12, 0.13, 0.15), metallic=0.68, roughness=0.52, bump_tex="diamond_plate_bump.png", bump_strength=0.28, bump_distance=0.004, tex_scale=(5.0, 5.0)),
        "exhaust": make_pbr_mat("Exhaust_HeatSteel", (0.36, 0.31, 0.27), metallic=0.78, roughness=0.46),
        "winch_cable": make_pbr_mat("Winch_SteelCable", (0.48, 0.50, 0.54), metallic=0.86, roughness=0.34, bump_tex="dash_grain_bump.png", bump_strength=0.35, bump_distance=0.004, tex_scale=(8.0, 8.0)),
        "crate_olive": make_pbr_mat("Crate_MilitaryOlive", (0.24, 0.28, 0.20), metallic=0.12, roughness=0.68, albedo_tex="weathered_steel_albedo.png"),
    }


def make_plate_mat(prefix):
    return make_pbr_mat(
        f"License_Plate_{prefix}", (0.95, 0.95, 0.93), metallic=0.05, roughness=0.26, coat=0.35,
        albedo_tex=f"plate_{prefix}_albedo.png", bump_tex=f"plate_{prefix}_bump.png",
        bump_strength=0.24, bump_distance=0.003,
    )


def link_obj(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.20
    e.location = to_local(loc, parent)
    e.rotation_euler = Euler(rot, "XYZ")
    return link_obj(e, parent)


def to_local(world_pt, parent):
    if parent is None:
        return Vector(world_pt)
    inv = Vector((0.0, 0.0, 0.0))
    p = parent
    while p is not None:
        inv += p.location
        p = p.parent
    return Vector(world_pt) - inv


def apply_box_uvs(bm, scale=0.85):
    """Assign clean meter-scaled triplanar box UVs to every face of a bmesh."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u + 0.5, v + 0.5)


def finish_mesh_obj(name, bm, center_world, mat, parent=None, rot=(0, 0, 0), smooth=True, edge_split_deg=38.0, uv_scale=0.85, skip_auto_uv=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if not skip_auto_uv:
        apply_box_uvs(bm, scale=uv_scale)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if isinstance(mat, (list, tuple)):
        for m in mat:
            mesh.materials.append(m)
    else:
        mesh.materials.append(mat)
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = to_local(center_world, parent)
    obj.rotation_euler = Euler(rot, "XYZ")
    link_obj(obj, parent)
    if smooth and edge_split_deg is not None and edge_split_deg > 0.0:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.split_angle = math.radians(edge_split_deg)
    return obj


def add_box(name, center, size, mat, parent=None, rot=(0, 0, 0), bevel=0.0, segs=2, smooth=True, edge_split_deg=36.0, uv_scale=0.85):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    return finish_mesh_obj(name, bm, center, mat, parent, rot=rot, smooth=smooth, edge_split_deg=edge_split_deg, uv_scale=uv_scale)


def add_cyl(name, center, radius, depth, mat, parent=None, segs=24, axis="Z", rot=(0, 0, 0), bevel=0.0, r2=None, smooth=True, uv_scale=1.0):
    bm = bmesh.new()
    rad2 = radius if r2 is None else r2
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=rad2, depth=depth)
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < 0.5]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    return finish_mesh_obj(name, bm, center, mat, parent, rot=rot, smooth=smooth, edge_split_deg=42.0, uv_scale=uv_scale)


def add_tube_path(name, pts, radius, mat, parent=None, segs=12, cap_ends=True, closed=False):
    """Sweep a circular cross-section cleanly along a 3D polyline in world coords."""
    bm = bmesh.new()
    wpts = [Vector(p) for p in pts]
    ctr = sum(wpts, Vector((0, 0, 0))) / len(wpts)
    lpts = [p - ctr for p in wpts]
    rings = []
    n_p = len(lpts)
    for i, p in enumerate(lpts):
        if i == 0:
            tang = (lpts[1] - lpts[0]).normalized() if not closed else (lpts[1] - lpts[-1]).normalized()
        elif i == n_p - 1:
            tang = (lpts[-1] - lpts[-2]).normalized() if not closed else (lpts[0] - lpts[-2]).normalized()
        else:
            tang = (lpts[i + 1] - lpts[i - 1]).normalized()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((1, 0, 0))
        u_vec = tang.cross(ref).normalized()
        v_vec = tang.cross(u_vec).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            v = bm.verts.new(p + u_vec * (radius * math.cos(a)) + v_vec * (radius * math.sin(a)))
            ring.append(v)
        rings.append(ring)
    n_seg_links = n_p if closed else (n_p - 1)
    for i in range(n_seg_links):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_p]
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((r0[k], r1[k], r1[k2], r0[k2]))
    if cap_ends and not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=True, edge_split_deg=45.0, uv_scale=1.5)


def add_extruded_profile_x(name, yz_pts, x_min, x_max, mat, parent=None, bevel=0.014, segs=2, uv_scale=0.85):
    """Extrude a 2D (y, z) closed polygon along X from x_min to x_max."""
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
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    return finish_mesh_obj(name, bm, (cx, cy, cz), mat, parent, smooth=True, edge_split_deg=35.0, uv_scale=uv_scale)


def add_loft_sections(name, sections, mat, parent=None, cap_start=True, cap_end=True, smooth=True, edge_split_deg=38.0, uv_scale=0.85):
    """
    Loft a sequence of equal-length 3D closed point rings (world coords) into a sculpted body shell.
    Each section is a list of (x, y, z) tuples in consistent loop order.
    """
    bm = bmesh.new()
    all_pts = [Vector(p) for sec in sections for p in sec]
    ctr = sum(all_pts, Vector((0, 0, 0))) / len(all_pts)
    rings = [[bm.verts.new(Vector(p) - ctr) for p in sec] for sec in sections]
    m = len(rings[0])
    for i in range(len(rings) - 1):
        for j in range(m):
            j2 = (j + 1) % m
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])
    return finish_mesh_obj(name, bm, ctr, mat, parent, smooth=smooth, edge_split_deg=edge_split_deg, uv_scale=uv_scale)


def add_curved_arch_flare(name, center_x, center_y, center_z, radius_in, radius_out, depth_x, side_sign, mat, parent=None, segs=18, start_deg=8.0, end_deg=172.0):
    """Build a true curved semi-circular rubber/steel wheel-arch flare (never a flat rectangular slab)."""
    bm = bmesh.new()
    ring_in_0, ring_in_1 = [], []
    ring_out_0, ring_out_1 = [], []
    x0 = 0.0
    x1 = side_sign * depth_x
    for i in range(segs + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * (i / segs))
        ca, sa = math.cos(a), math.sin(a)
        # Slightly chamfered outer lip
        ring_in_0.append(bm.verts.new((x0, ca * radius_in, sa * radius_in)))
        ring_in_1.append(bm.verts.new((x1 * 0.92, ca * (radius_in + 0.012), sa * (radius_in + 0.012))))
        ring_out_1.append(bm.verts.new((x1, ca * radius_out, sa * radius_out)))
        ring_out_0.append(bm.verts.new((x0, ca * (radius_out + 0.015), sa * (radius_out + 0.015))))
    for i in range(segs):
        # Inner underside, outer face, top bevel, back wall
        bm.faces.new((ring_in_0[i], ring_in_0[i + 1], ring_in_1[i + 1], ring_in_1[i]))
        bm.faces.new((ring_in_1[i], ring_in_1[i + 1], ring_out_1[i + 1], ring_out_1[i]))
        bm.faces.new((ring_out_1[i], ring_out_1[i + 1], ring_out_0[i + 1], ring_out_0[i]))
        bm.faces.new((ring_out_0[i], ring_out_0[i + 1], ring_in_0[i + 1], ring_in_0[i]))
    # End caps
    bm.faces.new((ring_in_0[0], ring_in_1[0], ring_out_1[0], ring_out_0[0]))
    bm.faces.new((ring_in_0[-1], ring_out_0[-1], ring_out_1[-1], ring_in_1[-1]))
    return finish_mesh_obj(name, bm, (center_x, center_y, center_z), mat, parent, smooth=True, edge_split_deg=38.0, uv_scale=1.6)


def add_decal_quad(name, center, width, height, normal_vec, mat, parent=None, up_hint=(0, 0, 1), thickness=0.0):
    """
    Create a UV-exact [0..1] upright textured quad (license plate, gauge cluster,
    NavScreen, headlight/taillight lens, side decal) guaranteed NEVER mirrored!
    When viewing the front face (looking opposite to normal_vec):
      u=0 -> viewer left, u=1 -> viewer right, v=0 -> bottom, v=1 -> top.
    """
    bm = bmesh.new()
    n = Vector(normal_vec).normalized()
    up = Vector(up_hint).normalized()
    if abs(n.dot(up)) > 0.98:
        up = Vector((0, 1, 0))
    # Viewer looks along (-n), so viewer right is (-n) x up
    right = (-n).cross(up).normalized()
    true_up = right.cross(-n).normalized()

    hw, hh = width * 0.5, height * 0.5
    p0 = -right * hw - true_up * hh
    p1 = +right * hw - true_up * hh
    p2 = +right * hw + true_up * hh
    p3 = -right * hw + true_up * hh

    uv_layer = bm.loops.layers.uv.verify()
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    # Front face normal points along +n: (p1-p0)x(p3-p0) = right x true_up = -(-n) = +n!
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[uv_layer].uv = uv

    if thickness > 0.0:
        b0 = bm.verts.new(p0 - n * thickness)
        b1 = bm.verts.new(p1 - n * thickness)
        b2 = bm.verts.new(p2 - n * thickness)
        b3 = bm.verts.new(p3 - n * thickness)
        sides = [
            bm.faces.new((b0, b3, b2, b1)),
            bm.faces.new((v0, b0, b1, v1)),
            bm.faces.new((v1, b1, b2, v2)),
            bm.faces.new((v2, b2, b3, v3)),
            bm.faces.new((v3, b3, b0, v0)),
        ]
        for sf in sides:
            for lp in sf.loops:
                lp[uv_layer].uv = (0.02, 0.02)

    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = to_local(center, parent)
    return link_obj(obj, parent)


def add_round_lamp_disc(name, center, radius, normal_vec, mat, parent=None, segs=24):
    """Create a circular UV-mapped [0..1] crystal lamp lens facing normal_vec."""
    bm = bmesh.new()
    n = Vector(normal_vec).normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.95 else Vector((0, 1, 0))
    right = (-n).cross(up).normalized()
    true_up = right.cross(-n).normalized()
    uv_layer = bm.loops.layers.uv.verify()

    c_vert = bm.verts.new(n * (radius * 0.14))  # Slight convex crystal dome!
    ring = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        p = right * (radius * math.cos(a)) + true_up * (radius * math.sin(a))
        ring.append((bm.verts.new(p), 0.5 + 0.48 * math.cos(a), 0.5 + 0.48 * math.sin(a)))
    for i in range(segs):
        j = (i + 1) % segs
        v_a, ua, va = ring[i]
        v_b, ub, vb = ring[j]
        f = bm.faces.new((c_vert, v_a, v_b))
        for loop, uv in zip(f.loops, [(0.5, 0.5), (ua, va), (ub, vb)]):
            loop[uv_layer].uv = uv
    bm.normal_update()
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.location = to_local(center, parent)
    return link_obj(obj, parent)


# ---------------------------------------------------------------------------
# High-Detail Sculpted Tire & Wheel Assembly Builder
# ---------------------------------------------------------------------------
def build_detailed_wheel(
    prefix,
    center,
    radius,
    width,
    mats,
    steer=False,
    style="van",
    rim_mat=None,
    lug_count_bolts=6,
    parent_override=None,
    create_pivots=True,
):
    """
    Build photorealistic articulated wheel assembly preserving exact DriveSim pivots:
      Wheel_<prefix>_Steer_Pivot -> Wheel_<prefix>_Spin_Pivot (when steer=True)
      Wheel_<prefix>_Spin_Pivot (when steer=False)
    Styles:
      'van'      : Commercial Mercedes Sprinter steel rim (12 cooling holes, 6 lug bolts, highway tire)
      'beadlock' : Heavy 4x4 deep-dish beadlock alloy rim (16 outer beadlock bolts, deep chevron mud lugs)
      'heavy'    : 10-lug heavy 6x6/8x8 military/forestry wheel with planetary portal hub & oversized chevron lugs
    """
    x, y, z = center
    side = 1.0 if x >= 0 else -1.0
    if create_pivots:
        if steer:
            steer_p = make_empty(f"Wheel_{prefix}_Steer_Pivot", (x, y, z))
            spin_p = make_empty(f"Wheel_{prefix}_Spin_Pivot", (x, y, z), parent=steer_p)
        else:
            steer_p = None
            spin_p = make_empty(f"Wheel_{prefix}_Spin_Pivot", (x, y, z))
    else:
        steer_p = parent_override
        spin_p = parent_override

    tire_mat = mats["tire_van"] if style == "van" else mats["tire_mud"]
    rim_m = rim_mat or (mats["alloy"] if style == "van" else mats["wheel_dark"])

    # 1. Non-spinning ventilated brake rotor + caliper + dust shield (skipped for spare tire)
    if create_pivots:
        brake_p = steer_p
        rot_x = x - side * width * 0.24
        add_cyl(f"Wheel_{prefix}_BrakeRotor", (rot_x, y, z), radius * 0.45, 0.030, mats["brake_rotor"], brake_p, segs=24, axis="X")
        add_cyl(f"Wheel_{prefix}_DustShield", (rot_x - side * 0.025, y, z), radius * 0.48, 0.012, mats["steel"], brake_p, segs=20, axis="X")
        add_box(f"Wheel_{prefix}_Caliper", (rot_x, y - radius * 0.25, z + radius * 0.14), (0.095, 0.15, 0.125), mats["red_accent"], brake_p, bevel=0.014)

    # 2. Revolved Toroidal Curved-Shoulder Tire Carcass with Clean Circumferential UVs
    rim_r = radius * (0.55 if style == "van" else (0.52 if style == "beadlock" else 0.49))
    hw = width * 0.5
    # Profile (local_x, local_r, u_coord) from inner bead -> inner sidewall -> tread crown -> outer sidewall -> outer bead
    profile = [
        (-hw * 0.80, rim_r * 0.99, 0.00),
        (-hw * 0.96, rim_r + (radius - rim_r) * 0.28, 0.08),
        (-hw * 1.02, rim_r + (radius - rim_r) * 0.64, 0.16),
        (-hw * 0.94, radius * 0.985, 0.24),
        (-hw * 0.72, radius * 1.000, 0.34),
        (0.0,        radius * 1.005, 0.50),
        (+hw * 0.72, radius * 1.000, 0.66),
        (+hw * 0.94, radius * 0.985, 0.76),
        (+hw * 1.02, rim_r + (radius - rim_r) * 0.64, 0.84),
        (+hw * 0.96, rim_r + (radius - rim_r) * 0.28, 0.92),
        (+hw * 0.80, rim_r * 0.99, 1.00),
    ]
    n_seg = 48 if radius > 0.50 else 44
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    for i in range(n_seg):
        ang = 2.0 * math.pi * i / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        ring = [bm.verts.new((px, ca * pr, sa * pr)) for (px, pr, _u) in profile]
        rings.append(ring)
    n_prof = len(profile)
    for i in range(n_seg):
        i2 = (i + 1) % n_seg
        v0 = (i / n_seg) * 3.0
        v1 = ((i + 1) / n_seg) * 3.0
        for j in range(n_prof - 1):
            f = bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j + 1], rings[i][j + 1]))
            u0, u1 = profile[j][2], profile[j + 1][2]
            for lp, uv in zip(f.loops, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]):
                lp[uv_layer].uv = uv
    finish_mesh_obj(f"Wheel_{prefix}_Tire", bm, (x, y, z), tire_mat, spin_p, smooth=True, edge_split_deg=52.0, skip_auto_uv=True)

    # 3. Sculpted 3D Deep-Chevron Mud/Forestry Tread Lugs + Shoulder Bite Blocks (for offroad styles)
    if style in ("beadlock", "heavy"):
        n_lugs = 22 if style == "heavy" else 18
        lug_h = 0.032 if style == "heavy" else 0.024
        lug_w = width * 0.42
        lug_l = (2.0 * math.pi * radius / n_lugs) * 0.48
        bm_l = bmesh.new()
        for k in range(n_lugs):
            ang = (k / n_lugs) * 2.0 * math.pi
            for row in (-1, 1):
                a2 = ang + (0.5 * math.pi / n_lugs if row > 0 else 0.0)
                ry = math.cos(a2) * (radius + lug_h * 0.25)
                rz = math.sin(a2) * (radius + lug_h * 0.25)
                rx = row * width * 0.21
                # Angled chevron block
                yaw_ang = row * 0.34
                m = (
                    Matrix.Translation((rx, ry, rz))
                    @ Matrix.Rotation(a2, 4, "X")
                    @ Matrix.Rotation(yaw_ang, 4, "Y")
                )
                res = bmesh.ops.create_cube(bm_l, size=1.0)
                bmesh.ops.scale(bm_l, vec=Vector((lug_w, lug_h, lug_l)), verts=res["verts"])
                # Taper top outer half for sculpted cleat silhouette
                for v in res["verts"]:
                    if v.co.y > 0:
                        v.co.x *= 0.84
                        v.co.z *= 0.78
                bmesh.ops.transform(bm_l, matrix=m, verts=res["verts"])
                # Sidewall shoulder bite tooth
                if k % 2 == 0:
                    sx_b = row * width * 0.47
                    ry_b = math.cos(a2) * (radius * 0.92)
                    rz_b = math.sin(a2) * (radius * 0.92)
                    mb = Matrix.Translation((sx_b, ry_b, rz_b)) @ Matrix.Rotation(a2, 4, "X")
                    rb = bmesh.ops.create_cube(bm_l, size=1.0)
                    bmesh.ops.scale(bm_l, vec=Vector((0.024, lug_h * 1.4, lug_l * 0.65)), verts=rb["verts"])
                    bmesh.ops.transform(bm_l, matrix=mb, verts=rb["verts"])
        finish_mesh_obj(f"Wheel_{prefix}_MudLugs", bm_l, (x, y, z), tire_mat, spin_p, smooth=False, edge_split_deg=None, uv_scale=2.0)

    # 4. Sculpted Multi-Piece Rim Barrel, Dish, Beadlock / Cooling Holes, Hub & Lug Bolts
    bm_r = bmesh.new()
    # Revolved deep-dish rim profile
    rim_prof = [
        (-hw * 0.82, rim_r * 1.03),
        (-hw * 0.72, rim_r * 0.92),
        (+hw * 0.24 * side if side > 0 else -hw * 0.24, rim_r * 0.90),
    ]
    # Build symmetric inner barrel + dished outer face cleanly relative to side
    s = side
    r_prof = [
        (-s * hw * 0.84, rim_r * 1.02),
        (-s * hw * 0.74, rim_r * 0.90),
        (+s * hw * 0.22, rim_r * 0.88),
        (+s * hw * 0.36, rim_r * 0.76),
        (+s * hw * 0.42, rim_r * 0.56),
        (+s * hw * 0.26, rim_r * 0.26),
        (+s * hw * 0.26, rim_r * 0.04),
    ]
    # Outer lip flange ring
    lip_prof = [
        (+s * hw * 0.66, rim_r * 0.91),
        (+s * hw * 0.84, rim_r * 1.03),
        (+s * hw * 0.86, rim_r * 0.96),
        (+s * hw * 0.68, rim_r * 0.86),
    ]
    for prof_set in (r_prof, lip_prof):
        rrs = []
        n_rs = 40
        for i in range(n_rs):
            a = 2.0 * math.pi * i / n_rs
            ca, sa = math.cos(a), math.sin(a)
            rrs.append([bm_r.verts.new((px, ca * pr, sa * pr)) for (px, pr) in prof_set])
        for i in range(n_rs):
            i2 = (i + 1) % n_rs
            for j in range(len(prof_set) - 1):
                bm_r.faces.new((rrs[i][j], rrs[i2][j], rrs[i2][j + 1], rrs[i][j + 1]))

    # Spokes / reinforcement ribs on rim face
    n_spokes = 12 if style == "van" else (6 if style == "beadlock" else 8)
    for k in range(n_spokes):
        a = k * (2.0 * math.pi / n_spokes)
        ca, sa = math.cos(a), math.sin(a)
        sp_r = rim_r * 0.68
        m = Matrix.Translation((s * hw * 0.44, ca * sp_r, sa * sp_r)) @ Matrix.Rotation(a, 4, "X")
        res = bmesh.ops.create_cube(bm_r, size=1.0)
        if style == "van":
            bmesh.ops.scale(bm_r, vec=Vector((0.025, rim_r * 0.30, rim_r * 0.09)), verts=res["verts"])
        else:
            bmesh.ops.scale(bm_r, vec=Vector((0.036, rim_r * 0.46, rim_r * 0.14)), verts=res["verts"])
        bmesh.ops.transform(bm_r, matrix=m, verts=res["verts"])

    finish_mesh_obj(f"Wheel_{prefix}_Rim", bm_r, (x, y, z), rim_m, spin_p, smooth=True, edge_split_deg=35.0)

    # Central planetary/locking hub cap + lug nuts + beadlock ring bolts
    hub_mat = mats["dark_trim"] if style == "van" else mats["steel"]
    hub_len = 0.11 if style == "heavy" else 0.08
    hub_rad = rim_r * (0.34 if style == "heavy" else 0.28)
    add_cyl(f"Wheel_{prefix}_Hub", (x + s * (hw * 0.50), y, z), hub_rad, hub_len, hub_mat, spin_p, segs=16, axis="X", bevel=0.008)
    if style == "heavy":
        # Central Tire Inflation System (CTIS) protective cap & 8 planetary cover bolts
        add_cyl(f"Wheel_{prefix}_CTIS", (x + s * (hw * 0.62), y, z), hub_rad * 0.56, 0.055, mats["red_accent"], spin_p, segs=12, axis="X", bevel=0.006)

    # Lug bolts & beadlock bolts combined in single crisp chrome mesh
    bm_b = bmesh.new()
    n_lug = 10 if style == "heavy" else lug_count_bolts
    lug_ring_r = rim_r * (0.56 if style == "heavy" else 0.48)
    lug_sz = 0.017 if style == "heavy" else 0.013
    for k in range(n_lug):
        a = k * (2.0 * math.pi / n_lug)
        res = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=lug_sz, radius2=lug_sz, depth=0.042)
        bmesh.ops.rotate(bm_b, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res["verts"])
        bmesh.ops.translate(bm_b, vec=Vector((s * hw * 0.48, math.cos(a) * lug_ring_r, math.sin(a) * lug_ring_r)), verts=res["verts"])
    if style in ("beadlock", "heavy"):
        n_bl = 16 if style == "beadlock" else 14
        bl_r = rim_r * 0.93
        for k in range(n_bl):
            a = k * (2.0 * math.pi / n_bl)
            res = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.009, radius2=0.009, depth=0.022)
            bmesh.ops.rotate(bm_b, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res["verts"])
            bmesh.ops.translate(bm_b, vec=Vector((s * hw * 0.85, math.cos(a) * bl_r, math.sin(a) * bl_r)), verts=res["verts"])
    # Rubber tire valve stem on outer rim dish
    res_v = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=8, radius1=0.006, radius2=0.005, depth=0.032)
    bmesh.ops.rotate(bm_b, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res_v["verts"])
    bmesh.ops.translate(bm_b, vec=Vector((s * hw * 0.68, rim_r * 0.78, 0.0)), verts=res_v["verts"])
    finish_mesh_obj(f"Wheel_{prefix}_Bolts", bm_b, (x, y, z), mats["steel_bright"], spin_p, smooth=False, edge_split_deg=None)


# ---------------------------------------------------------------------------
# Detailed Ergonomic Bolstered Seat & Steering Wheel Builders
# ---------------------------------------------------------------------------
def add_bolstered_seat(prefix, cx, cy, z_floor, mats, parent=None, width=0.50, heavy_air=False):
    """Build a contoured commercial / off-road seat with side bolsters, headrest, rails & pedestal."""
    # Pedestal base / air suspension bellows
    if heavy_air:
        add_box(f"Seat_{prefix}_Base", (cx, cy, z_floor + 0.14), (width * 0.72, 0.36, 0.24), mats["dark_trim"], parent, bevel=0.015)
        for k in range(3):
            add_box(f"Seat_{prefix}_Bellow_{k}", (cx, cy, z_floor + 0.08 + k * 0.06), (width * 0.78, 0.40, 0.032), mats["rubber_seal"], parent, bevel=0.01)
    else:
        add_box(f"Seat_{prefix}_Base", (cx, cy, z_floor + 0.13), (width * 0.76, 0.42, 0.24), mats["steel"], parent, bevel=0.012)
        for sx in (-width * 0.34, width * 0.34):
            add_box(f"Seat_{prefix}_Rail_{'R' if sx > 0 else 'L'}", (cx + sx, cy, z_floor + 0.025), (0.04, 0.48, 0.04), mats["steel_bright"], parent)

    # Sculpted cushion + side thigh bolsters
    z_cush = z_floor + 0.31
    add_box(f"Seat_{prefix}_Cushion", (cx, cy + 0.02, z_cush), (width * 0.86, 0.48, 0.12), mats["seat"], parent, bevel=0.032, segs=3)
    for sx in (-1, 1):
        add_box(f"Seat_{prefix}_CushBolster_{'R' if sx > 0 else 'L'}", (cx + sx * width * 0.43, cy + 0.02, z_cush + 0.035), (0.095, 0.46, 0.12), mats["seat"], parent, rot=(0.0, sx * -0.18, 0.0), bevel=0.028, segs=2)

    # Contoured backrest + side lumbar bolsters
    z_back = z_floor + 0.68
    add_box(f"Seat_{prefix}_Back", (cx, cy - 0.22, z_back), (width * 0.84, 0.11, 0.60), mats["seat"], parent, rot=(0.16, 0, 0), bevel=0.032, segs=3)
    for sx in (-1, 1):
        add_box(f"Seat_{prefix}_BackBolster_{'R' if sx > 0 else 'L'}", (cx + sx * width * 0.42, cy - 0.19, z_back - 0.02), (0.095, 0.14, 0.52), mats["seat"], parent, rot=(0.16, 0.0, sx * 0.22), bevel=0.028, segs=2)

    # Twin chrome headrest posts + contoured headrest
    for sx in (-0.065, 0.065):
        add_cyl(f"Seat_{prefix}_HRPost_{'R' if sx > 0 else 'L'}", (cx + sx, cy - 0.27, z_floor + 0.99), 0.008, 0.12, mats["chrome"], parent, segs=10, axis="Z")
    add_box(f"Seat_{prefix}_Headrest", (cx, cy - 0.28, z_floor + 1.08), (0.25, 0.10, 0.18), mats["seat"], parent, rot=(0.12, 0, 0), bevel=0.03, segs=2)


def build_steering_wheel_detailed(sw_pos, tilt_rad, mats, radius=0.195, spokes=4, include_column_root=False, emblem_ring=True):
    """
    Build detailed steering wheel + column + stalks matching DriveSim SteeringWheel_Pivot!
    If include_column_root=True (for Kastenwagen Sprinter W901), preserves SteeringColumn_Root,
    SteeringWheel_Pivot, Stalk_Turn_Pivot, and Stalk_Cruise_Pivot!
    """
    if include_column_root:
        col_root = make_empty("SteeringColumn_Root", sw_pos, rot=(tilt_rad, 0.0, 0.0))
        sw_p = make_empty("SteeringWheel_Pivot", sw_pos, parent=col_root)
        # Shroud & ignition lock aligned along local +Y column shaft
        add_cyl("SteeringColumn_Shroud_Ignition", (sw_pos[0], sw_pos[1] + 0.13, sw_pos[2]), 0.056, 0.26, mats["interior"], col_root, segs=16, axis="Y", bevel=0.01)
        # Turn / wiper stalk & cruise stalk
        st_t = make_empty("Stalk_Turn_Pivot", (sw_pos[0] - 0.057, sw_pos[1] + 0.102, sw_pos[2] + 0.002), parent=col_root)
        add_cyl("Stalk_Kombischalter_Sprinter", (sw_pos[0] - 0.125, sw_pos[1] + 0.102, sw_pos[2] + 0.002), 0.009, 0.15, mats["dark_trim"], st_t, segs=10, axis="X", bevel=0.003)
        st_c = make_empty("Stalk_Cruise_Pivot", (sw_pos[0] - 0.050, sw_pos[1] + 0.112, sw_pos[2] + 0.036), parent=col_root)
        add_cyl("Stalk_Tempomat_Sprinter", (sw_pos[0] - 0.105, sw_pos[1] + 0.112, sw_pos[2] + 0.036), 0.007, 0.11, mats["dark_trim"], st_c, segs=10, axis="X", bevel=0.002)
        local_tilt = 0.0
    else:
        col_root = None
        sw_p = make_empty("SteeringWheel_Pivot", sw_pos, rot=(tilt_rad, 0.0, 0.0))
        add_cyl("SteeringWheel_Column", (sw_pos[0], sw_pos[1] + 0.15, sw_pos[2] - 0.06), 0.044, 0.34, mats["dark_trim"], None, segs=14, axis="Y", rot=(tilt_rad, 0, 0), bevel=0.006)
        local_tilt = 0.0

    # True smooth torus rim in bmesh (28 major x 12 minor segments)
    bm = bmesh.new()
    n_maj, n_min = 28, 12
    tube_r = 0.019
    rings = []
    for i in range(n_maj):
        a = 2.0 * math.pi * i / n_maj
        ca, sa = math.cos(a), math.sin(a)
        c = Vector((ca * radius, 0.0, sa * radius))
        rad_v = Vector((ca, 0.0, sa))
        ring = []
        for j in range(n_min):
            b = 2.0 * math.pi * j / n_min
            p = c + rad_v * (tube_r * math.cos(b)) + Vector((0.0, tube_r * math.sin(b), 0.0))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(n_maj):
        i2 = (i + 1) % n_maj
        for j in range(n_min):
            j2 = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    if abs(local_tilt) > 1e-4:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(local_tilt, 3, "X"), verts=bm.verts)
    finish_mesh_obj("SteeringWheel_Rim", bm, sw_pos, mats["dark_trim"], sw_p, smooth=True, edge_split_deg=55.0)

    # Central airbag / horn boss + spokes
    add_box("SteeringWheel_Airbag", sw_pos, (0.145, 0.058, 0.115), mats["interior"], sw_p, rot=(local_tilt, 0, 0), bevel=0.022, segs=2)
    spoke_angles = [-0.24, math.pi + 0.24, -1.12, -math.pi + 1.12] if spokes == 4 else [0.0, math.pi, -math.pi * 0.5]
    bm_sp = bmesh.new()
    for ang in spoke_angles:
        res = bmesh.ops.create_cube(bm_sp, size=1.0)
        bmesh.ops.scale(bm_sp, vec=Vector((radius * 0.86, 0.024, 0.036)), verts=res["verts"])
        bmesh.ops.translate(bm_sp, vec=Vector((radius * 0.48, 0.008, 0.0)), verts=res["verts"])
        bmesh.ops.rotate(bm_sp, cent=(0, 0, 0), matrix=Matrix.Rotation(ang, 3, "Y"), verts=res["verts"])
    if abs(local_tilt) > 1e-4:
        bmesh.ops.rotate(bm_sp, cent=(0, 0, 0), matrix=Matrix.Rotation(local_tilt, 3, "X"), verts=bm_sp.verts)
    finish_mesh_obj("SteeringWheel_Spokes_Boss", bm_sp, sw_pos, mats["interior"], sw_p, smooth=True, edge_split_deg=40.0)

    if emblem_ring:
        add_cyl("SteeringWheel_Emblem", (sw_pos[0], sw_pos[1] - 0.032, sw_pos[2]), 0.022, 0.008, mats["chrome"], sw_p, segs=18, axis="Y", rot=(local_tilt, 0, 0))
    return sw_p


# ---------------------------------------------------------------------------
# Detailed Winch Drum (with 3D wound steel wire coils!) & Recovery Shackles
# ---------------------------------------------------------------------------
def add_winch_assembly(prefix, center, drum_width, drum_rad, mats, parent=None):
    """Build realistic front/rear recovery winch with spooled wire cable, fairlead rollers & hook."""
    cx, cy, cz = center
    # Side mounting cheeks
    for sx in (-1, 1):
        add_box(f"{prefix}_Cheek_{'R' if sx > 0 else 'L'}", (cx + sx * (drum_width * 0.54), cy, cz), (0.032, drum_rad * 2.3, drum_rad * 2.2), mats["steel"], parent, bevel=0.008)
    # Motor housing on left cheek
    add_cyl(f"{prefix}_Motor", (cx - drum_width * 0.72, cy, cz), drum_rad * 0.82, drum_width * 0.36, mats["dark_trim"], parent, segs=16, axis="X", bevel=0.01)
    # Wound steel cable coils on drum (10 distinct coiled torus rings!)
    bm_c = bmesh.new()
    n_coils = 10
    coil_r = drum_width / (n_coils * 2.05)
    for k in range(n_coils):
        lx = -drum_width * 0.45 + (k + 0.5) * (drum_width * 0.90 / n_coils)
        res = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=20, radius1=drum_rad, radius2=drum_rad, depth=coil_r * 1.75)
        bmesh.ops.rotate(bm_c, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=res["verts"])
        bmesh.ops.translate(bm_c, vec=Vector((lx, 0.0, 0.0)), verts=res["verts"])
    finish_mesh_obj(f"{prefix}_CableDrum", bm_c, (cx, cy, cz), mats["winch_cable"], parent, smooth=True, edge_split_deg=50.0)
    # 4-way chrome roller fairlead in front of drum (+Y)
    fy = cy + drum_rad + 0.055
    fw = drum_width * 0.74
    add_cyl(f"{prefix}_Roller_Top", (cx, fy, cz + 0.032), 0.016, fw, mats["chrome"], parent, segs=12, axis="X")
    add_cyl(f"{prefix}_Roller_Bot", (cx, fy, cz - 0.032), 0.016, fw, mats["chrome"], parent, segs=12, axis="X")
    for sx in (-1, 1):
        add_cyl(f"{prefix}_Roller_{'R' if sx > 0 else 'L'}", (cx + sx * (fw * 0.48), fy, cz), 0.016, 0.088, mats["chrome"], parent, segs=12, axis="Z")
    # Heavy red forged recovery hook resting on fairlead
    add_tube_path(
        f"{prefix}_Hook",
        [(cx, fy + 0.01, cz), (cx, fy + 0.065, cz - 0.01), (cx + 0.03, fy + 0.085, cz - 0.045), (cx + 0.01, fy + 0.055, cz - 0.075)],
        0.015, mats["red_accent"], parent, segs=10,
    )


def add_d_shackle(name, center, mats, parent=None, scale=1.0):
    """Build a forged red recovery D-shackle + mounting clevis + chrome cross-pin."""
    cx, cy, cz = center
    s = scale
    add_box(f"{name}_Clevis", (cx, cy - 0.02 * s, cz), (0.040 * s, 0.07 * s, 0.085 * s), mats["steel"], parent, bevel=0.008 * s)
    pts = [
        (cx - 0.030 * s, cy + 0.01 * s, cz + 0.020 * s),
        (cx - 0.036 * s, cy + 0.055 * s, cz + 0.010 * s),
        (cx - 0.028 * s, cy + 0.088 * s, cz - 0.025 * s),
        (cx,             cy + 0.098 * s, cz - 0.048 * s),
        (cx + 0.028 * s, cy + 0.088 * s, cz - 0.025 * s),
        (cx + 0.036 * s, cy + 0.055 * s, cz + 0.010 * s),
        (cx + 0.030 * s, cy + 0.01 * s, cz + 0.020 * s),
    ]
    add_tube_path(f"{name}_Bow", pts, 0.014 * s, mats["red_accent"], parent, segs=10)
    add_cyl(f"{name}_Pin", (cx, cy + 0.015 * s, cz + 0.020 * s), 0.013 * s, 0.095 * s, mats["chrome"], parent, segs=10, axis="X")


# ---------------------------------------------------------------------------
# Progressive LOD0 / LOD1 / LOD2 Optimizer & GLB Exporter
# ---------------------------------------------------------------------------
def is_pivot_obj(obj):
    if obj is None:
        return False
    if obj.type == "EMPTY":
        return True
    lo = obj.name.lower()
    if "navscreen" in lo or lo in ("headlight_l", "headlight_r"):
        return True
    return any(lo.startswith(p) for p in PIVOT_PREFIXES)


def total_triangles():
    deps = bpy.context.evaluated_depsgraph_get()
    tris = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        eo.to_mesh_clear()
    return tris


def apply_all_modifiers():
    mod_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.modifiers]
    if not mod_objs:
        return
    deps = bpy.context.evaluated_depsgraph_get()
    for obj in mod_objs:
        try:
            eo = obj.evaluated_get(deps)
            new_mesh = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=deps)
            old_mesh = obj.data
            obj.modifiers.clear()
            obj.data = new_mesh
            if old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)
        except Exception:
            pass


def join_mesh_list(meshes, target_name=None):
    valid = [o for o in meshes if o and o.name in bpy.data.objects and o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if len(valid) <= 1:
        return valid[0] if valid else None

    active = valid[0]
    inv_active = active.matrix_world.inverted_safe()

    mat_list = []
    mat_idx_map = {}
    for o in valid:
        for slot in o.material_slots:
            m = slot.material
            if m and m not in mat_idx_map:
                mat_idx_map[m] = len(mat_list)
                mat_list.append(m)

    bm = bmesh.new()
    for o in valid:
        me = o.data
        rel = inv_active @ o.matrix_world
        local_to_global = [mat_idx_map.get(slot.material, 0) if slot.material else 0 for slot in o.material_slots]
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(rel)
        if local_to_global:
            for f in tmp.faces:
                if 0 <= f.material_index < len(local_to_global):
                    f.material_index = local_to_global[f.material_index]
        tmp_me = bpy.data.meshes.new("_tmp_merge")
        tmp.to_mesh(tmp_me)
        tmp.free()
        bm.from_mesh(tmp_me)
        bpy.data.meshes.remove(tmp_me)

    if target_name == "LOD2_Silhouette":
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.005)
    new_me = bpy.data.meshes.new(target_name or active.name)
    for m in mat_list:
        new_me.materials.append(m)
    bm.to_mesh(new_me)
    bm.free()

    old_me = active.data
    active.data = new_me
    if target_name:
        active.name = target_name
    if old_me and old_me.users == 0:
        bpy.data.meshes.remove(old_me)

    for o in valid[1:]:
        old = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if old and old.users == 0:
            bpy.data.meshes.remove(old)
    return active


def join_static_by_parent():
    """Join non-pivot sibling meshes sharing the same parent, preserving every pivot node."""
    apply_all_modifiers()
    groups = {}
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data or len(obj.data.polygons) == 0:
            continue
        if obj.children or is_pivot_obj(obj):
            continue
        pkey = obj.parent.name if obj.parent else "__ROOT__"
        groups.setdefault(pkey, []).append(obj)
    for pkey, meshes in groups.items():
        if len(meshes) > 1:
            join_mesh_list(meshes, target_name=f"Merged_{pkey}")


def collapse_to_single_mesh():
    apply_all_modifiers()
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    if not meshes:
        return
    for o in meshes:
        mat = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mat
    merged = join_mesh_list(meshes, target_name="LOD2_Silhouette")
    for o in list(bpy.data.objects):
        if o != merged:
            try:
                bpy.data.objects.remove(o, do_unlink=True)
            except Exception:
                pass


def strip_interior_for_lod(lod_idx):
    to_remove = []
    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            continue
        lo = obj.name.lower()
        if any(p in lo for p in INTERIOR_STRIP_PATTERNS):
            to_remove.append(obj)
    for obj in to_remove:
        try:
            bpy.data.objects.remove(obj, do_unlink=True)
        except Exception:
            pass


def strip_textures(keep_base_only=False, strip_all=False):
    for mat in bpy.data.materials:
        nt = getattr(mat, "node_tree", None)
        if not nt:
            continue
        for link in list(nt.links):
            if link.from_node.type == "TEX_IMAGE":
                if strip_all or (keep_base_only and link.to_socket.name != "Base Color"):
                    nt.links.remove(link)


def resize_images(max_dim):
    for img in list(bpy.data.images):
        if img.source not in ("FILE", "GENERATED") or img.size[0] == 0 or img.size[1] == 0:
            continue
        w, h = img.size[0], img.size[1]
        if max(w, h) <= max_dim:
            continue
        sc = max_dim / float(max(w, h))
        img.scale(max(32, int(round(w * sc))), max(32, int(round(h * sc))))
        try:
            img.pack()
        except Exception:
            pass


def apply_decimate(target_tris):
    cur = total_triangles()
    if cur <= target_tris or cur <= 0:
        return
    ratio = max(0.02, min(0.96, float(target_tris) / float(cur)))
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data or len(obj.data.polygons) < 16:
            continue
        mod = obj.modifiers.new(name="LOD_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True


def export_glb(filepath, image_format="JPEG", jpeg_quality=85, export_texcoords=True):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    kwargs = dict(
        filepath=filepath,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_texcoords=export_texcoords,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format=image_format,
        export_image_quality=jpeg_quality,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )
    valid = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    bpy.ops.export_scene.gltf(**{k: v for k, v in kwargs.items() if k in valid})


def purge_unused_materials_and_images():
    """Remove unreferenced palette materials and images before packing so each asset stays lean."""
    used_mats = set()
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.data:
            for m in obj.data.materials:
                if m:
                    used_mats.add(m)
    for m in list(bpy.data.materials):
        if m not in used_mats:
            bpy.data.materials.remove(m, do_unlink=True)
    used_imgs = set()
    for m in bpy.data.materials:
        nt = getattr(m, "node_tree", None)
        if not nt:
            continue
        for node in nt.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                used_imgs.add(node.image)
    for img in list(bpy.data.images):
        if img not in used_imgs:
            bpy.data.images.remove(img, do_unlink=True)


def save_blend_and_export_lods(asset_id, lod_caps=(52000, 16000, 4000)):
    """
    Pack active textures, save master .blend, and generate progressive LOD0/LOD1/LOD2 GLBs
    in /home/user/Documents/driving-simulator.blend/models/v300_vehicles_upgraded/.
    Returns stats dict.
    """
    purge_unused_materials_and_images()
    bpy.ops.file.pack_all()
    blend_path = os.path.join(BASE_DIR, f"{asset_id}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    raw_tris = total_triangles()
    pivots = sorted({o.name for o in bpy.data.objects if is_pivot_obj(o)})
    active_imgs = sorted(img.name for img in bpy.data.images)
    print(f"[BLEND] {asset_id}.blend saved ({raw_tris} raw tris, {len(active_imgs)} packed textures, {len(pivots)} pivots)")

    stats = {"id": asset_id, "raw_tris": raw_tris, "textures": active_imgs, "pivots": pivots, "lods": {}}

    lod_specs = [
        (0, lod_caps[0], 1024, "JPEG", 86, False, False, True),
        (1, lod_caps[1], 512,  "JPEG", 78, True,  False, True),
        (2, lod_caps[2], 128,  "JPEG", 70, False, True,  False),
    ]

    for lod_idx, tri_cap, img_max, img_fmt, jpg_q, keep_base_only, strip_all, keep_uv in lod_specs:
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        if lod_idx >= 1:
            strip_interior_for_lod(lod_idx)
        if lod_idx == 0:
            join_static_by_parent()
        elif lod_idx == 1:
            strip_textures(keep_base_only=keep_base_only, strip_all=strip_all)
            join_static_by_parent()
        else:
            strip_textures(keep_base_only=False, strip_all=True)
            collapse_to_single_mesh()
        resize_images(img_max)
        apply_decimate(tri_cap)
        out_glb = os.path.join(BASE_DIR, f"{asset_id}_lod{lod_idx}.glb")
        export_glb(out_glb, image_format=img_fmt, jpeg_quality=jpg_q, export_texcoords=keep_uv)
        tris_out = total_triangles()
        sz_bytes = os.path.getsize(out_glb)
        stats["lods"][str(lod_idx)] = {"file": os.path.basename(out_glb), "tris": tris_out, "bytes": sz_bytes}
        print(f"  [LOD{lod_idx}] {os.path.basename(out_glb):28s} {tris_out:6d} tris | {sz_bytes // 1024:4d} KB")

    # Save JSON stats summary
    with open(os.path.join(BASE_DIR, f"stats_{asset_id}.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    return stats
