# -*- coding: utf-8 -*-
"""
Shared geometry primitives, PBR material library, procedural packed textures,
world-space BVH floating-part auditor, GLB exporter, and EEVEE studio setup
for the German roadworks & warehouse machinery pack (`roadwork_machinery`).

Coordinate convention (strict across all 4 models):
  +Y = forward
  -X = left (+X = right)
  +Z = up
  Z = 0.0 = ground plane
"""

import math
import os
from collections import deque

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_DIR = os.path.join(BASE_DIR, "export")
TEX_DIR = os.path.join(BASE_DIR, "textures")
RENDER_DIR = os.path.join(BASE_DIR, "renders")


def srgb_to_linear(c):
    """Convert a single sRGB channel [0, 1] to linear light space."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_str, alpha=1.0):
    """Convert '#RRGGBB' hex color to Blender linear RGBA tuple."""
    h = hex_str.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def reset_scene():
    """Start from a completely empty Blender scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l, do_unlink=True)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def get_or_create_collection(name, parent=None):
    """Return an existing collection or create and link a new one."""
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def make_empty(name, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
               col=None, parent=None, size=0.12):
    """Create a named Empty pivot object."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "ARROWS"
    emp.empty_display_size = size
    emp.location = location
    emp.rotation_euler = rotation
    if col is not None:
        col.objects.link(emp)
    else:
        bpy.context.scene.collection.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


def _create_packed_image(name, width, height, rgba_srgb_uint8):
    """Create a Blender image from a (H, W, 4) uint8 sRGB numpy array, save to disk, and pack."""
    os.makedirs(TEX_DIR, exist_ok=True)
    if name in bpy.data.images:
        return bpy.data.images[name]
    img = bpy.data.images.new(name=name, width=width, height=height, alpha=True)
    # Blender expects float [0, 1] RGBA laid out bottom-to-top
    arr = np.flipud(rgba_srgb_uint8).astype(np.float32) / 255.0
    img.pixels.foreach_set(arr.ravel())
    filepath = os.path.join(TEX_DIR, f"{name}.png")
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    img.pack()
    return img


def ensure_warning_stripe_texture(name="tex_red_white_warning", red_white=True,
                                  width=512, height=128, stripes=8):
    """Generate crisp DIN 30710 diagonal warning stripes (red/white or yellow/black)."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width]
    period = width / float(stripes)
    phase = ((xx + yy * 1.15) % period) / period
    mask = phase < 0.5
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 3] = 255
    if red_white:
        # Retroreflective German traffic red (#CC1818) & bright white (#F2F2EE)
        rgba[mask, 0] = 204
        rgba[mask, 1] = 24
        rgba[mask, 2] = 24
        rgba[~mask, 0] = 242
        rgba[~mask, 1] = 242
        rgba[~mask, 2] = 238
    else:
        # Hazard yellow (#E6A817) & charcoal black (#22252A)
        rgba[mask, 0] = 230
        rgba[mask, 1] = 168
        rgba[mask, 2] = 23
        rgba[~mask, 0] = 34
        rgba[~mask, 1] = 37
        rgba[~mask, 2] = 42
    return _create_packed_image(name, width, height, rgba)


def ensure_wood_plank_texture(name="tex_wood_plank", width=512, height=512):
    """Generate a subtle warm European pine wood-grain texture for Bauwagen interior bench/table."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    u = xx / width
    v = yy / height
    grain = (
        0.5
        + 0.25 * np.sin((v * 26.0 + 0.6 * np.sin(u * 9.0)) * math.pi * 2.0)
        + 0.15 * np.sin((v * 64.0 + 0.25 * np.cos(u * 17.0)) * math.pi * 2.0)
        + 0.10 * np.sin(u * 5.0 * math.pi)
    )
    grain = np.clip(grain, 0.0, 1.0)
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(165 + grain * 55, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(115 + grain * 48, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(62 + grain * 34, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = 255
    # Plank seams
    for row in (0, 128, 256, 384):
        rgba[row:row + 3, :, 0:3] = (rgba[row:row + 3, :, 0:3] * 0.45).astype(np.uint8)
    return _create_packed_image(name, width, height, rgba)


def ensure_capacity_plate_texture(name="tex_capacity_2500kg", width=256, height=128):
    """Generate a simple dark industrial nameplate with yellow safety frame for the pallet jack."""
    if name in bpy.data.images:
        return bpy.data.images[name]
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, 0] = 28
    rgba[:, :, 1] = 30
    rgba[:, :, 2] = 34
    rgba[:, :, 3] = 255
    # Yellow outer frame
    rgba[6:14, 6:-6, 0:3] = [230, 168, 23]
    rgba[-14:-6, 6:-6, 0:3] = [230, 168, 23]
    rgba[6:-6, 6:14, 0:3] = [230, 168, 23]
    rgba[6:-6, -14:-6, 0:3] = [230, 168, 23]
    # Stylized bright bars suggesting technical data rows
    rgba[26:48, 28:228, 0:3] = [230, 168, 23]
    rgba[60:72, 28:180, 0:3] = [225, 228, 232]
    rgba[82:94, 28:150, 0:3] = [225, 228, 232]
    rgba[102:110, 28:210, 0:3] = [180, 185, 190]
    return _create_packed_image(name, width, height, rgba)


def get_material(name):
    """Return a cached or newly created PBR material."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    defs = {
        # Primary construction paints
        "const_yellow": dict(
            base_color=hex_to_linear("#E6A817"), metallic=0.08, roughness=0.26,
            coat=0.65, coat_rough=0.08
        ),
        "const_yellow_satin": dict(
            base_color=hex_to_linear("#D69B12"), metallic=0.06, roughness=0.38,
            coat=0.25, coat_rough=0.14
        ),
        "charcoal_steel": dict(
            base_color=hex_to_linear("#282C30"), metallic=0.45, roughness=0.42,
            coat=0.15, coat_rough=0.18
        ),
        "charcoal_cast": dict(
            base_color=hex_to_linear("#23272B"), metallic=0.62, roughness=0.50
        ),
        "safety_orange": dict(
            base_color=hex_to_linear("#E65C10"), metallic=0.08, roughness=0.24,
            coat=0.72, coat_rough=0.07
        ),
        "bauwagen_blue": dict(
            base_color=hex_to_linear("#1B5699"), metallic=0.10, roughness=0.32,
            coat=0.45, coat_rough=0.10
        ),
        "bauwagen_yellow": dict(
            base_color=hex_to_linear("#E6A817"), metallic=0.08, roughness=0.32,
            coat=0.40, coat_rough=0.12
        ),
        "galvanized_steel": dict(
            base_color=hex_to_linear("#A6ADB5"), metallic=0.84, roughness=0.36
        ),
        "machined_drum_steel": dict(
            base_color=hex_to_linear("#B8BEC4"), metallic=0.92, roughness=0.22,
            coat=0.15, coat_rough=0.10
        ),
        "forged_steel": dict(
            base_color=hex_to_linear("#4B5057"), metallic=0.86, roughness=0.36
        ),
        "worn_steel_tip": dict(
            base_color=hex_to_linear("#8D939B"), metallic=0.92, roughness=0.26
        ),
        "dark_steel": dict(
            base_color=hex_to_linear("#2D3238"), metallic=0.72, roughness=0.38
        ),
        "chrome": dict(
            base_color=(0.94, 0.95, 0.97, 1.0), metallic=1.0, roughness=0.04,
            coat=0.20, coat_rough=0.02
        ),
        "brass": dict(
            base_color=hex_to_linear("#C99E3A"), metallic=0.92, roughness=0.26
        ),
        "exhaust_steel": dict(
            base_color=hex_to_linear("#3A3634"), metallic=0.70, roughness=0.55
        ),
        "rim_silver": dict(
            base_color=hex_to_linear("#B4BBC2"), metallic=0.78, roughness=0.28,
            coat=0.30, coat_rough=0.10
        ),
        # Rubbers, plastics, fabrics
        "rubber_track": dict(
            base_color=hex_to_linear("#1B1D20"), metallic=0.0, roughness=0.78
        ),
        "tire_rubber": dict(
            base_color=hex_to_linear("#1D1F22"), metallic=0.0, roughness=0.76
        ),
        "hydraulic_hose": dict(
            base_color=hex_to_linear("#181A1D"), metallic=0.04, roughness=0.60
        ),
        "black_plastic": dict(
            base_color=hex_to_linear("#202327"), metallic=0.02, roughness=0.52
        ),
        "seat_fabric": dict(
            base_color=hex_to_linear("#2C3036"), metallic=0.0, roughness=0.86
        ),
        "nylon_roller": dict(
            base_color=hex_to_linear("#EAE3D2"), metallic=0.0, roughness=0.34,
            coat=0.15, coat_rough=0.15
        ),
        "poly_red_wheel": dict(
            base_color=hex_to_linear("#B8251C"), metallic=0.0, roughness=0.40,
            coat=0.20, coat_rough=0.15
        ),
        "lever_red": dict(
            base_color=hex_to_linear("#C92018"), metallic=0.04, roughness=0.30
        ),
        "cab_interior_grey": dict(
            base_color=hex_to_linear("#484D54"), metallic=0.05, roughness=0.65
        ),
        "bauwagen_wall_interior": dict(
            base_color=hex_to_linear("#DCD5C4"), metallic=0.0, roughness=0.72
        ),
        "bauwagen_floor": dict(
            base_color=hex_to_linear("#5B4C3E"), metallic=0.0, roughness=0.74
        ),
        # Glass & lights
        "cab_glass": dict(
            base_color=hex_to_linear("#7FA3B0"), metallic=0.0, roughness=0.06,
            ior=1.50, alpha=0.26, coat=0.9, coat_rough=0.02
        ),
        "window_glass": dict(
            base_color=hex_to_linear("#8EB0BE"), metallic=0.0, roughness=0.05,
            ior=1.50, alpha=0.24, coat=0.9, coat_rough=0.02
        ),
        "beacon_amber": dict(
            base_color=hex_to_linear("#FF7B00"), metallic=0.0, roughness=0.10,
            ior=1.50, alpha=0.84, coat=1.0, coat_rough=0.03,
            emission=hex_to_linear("#FF8800"), emission_strength=1.4
        ),
        "headlight_lens": dict(
            base_color=(0.96, 0.96, 0.92, 1.0), metallic=0.0, roughness=0.08,
            emission=(1.0, 0.96, 0.85, 1.0), emission_strength=0.9
        ),
        "taillight_red": dict(
            base_color=hex_to_linear("#C81414"), metallic=0.0, roughness=0.10,
            emission=hex_to_linear("#D61818"), emission_strength=0.65
        ),
        "taillight_amber": dict(
            base_color=hex_to_linear("#E88008"), metallic=0.0, roughness=0.10,
            emission=hex_to_linear("#F08810"), emission_strength=0.55
        ),
        "white_paint": dict(
            base_color=hex_to_linear("#EAECEB"), metallic=0.02, roughness=0.35
        ),
        # Textured materials (backed by packed PNG images for clean GLB export)
        "warning_red_white": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.28,
            coat=0.35, coat_rough=0.08,
            image_fn=lambda: ensure_warning_stripe_texture("tex_red_white_warning", True)
        ),
        "hazard_yellow_black": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.04, roughness=0.32,
            coat=0.25, coat_rough=0.10,
            image_fn=lambda: ensure_warning_stripe_texture("tex_yellow_black_hazard", False)
        ),
        "wood_pine": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.0, roughness=0.62,
            image_fn=lambda: ensure_wood_plank_texture("tex_wood_plank")
        ),
        "capacity_plate": dict(
            base_color=(1.0, 1.0, 1.0, 1.0), metallic=0.15, roughness=0.35,
            image_fn=lambda: ensure_capacity_plate_texture("tex_capacity_2500kg")
        ),
    }

    cfg = defs.get(name, dict(base_color=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.5))
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = cfg.get("base_color", (0.5, 0.5, 0.5, 1.0))
    bsdf.inputs["Metallic"].default_value = cfg.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = cfg.get("roughness", 0.5)
    bsdf.inputs["IOR"].default_value = cfg.get("ior", 1.45)
    alpha = cfg.get("alpha", 1.0)
    bsdf.inputs["Alpha"].default_value = alpha

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = cfg.get("coat", 0.0)
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = cfg.get("coat_rough", 0.08)
    if "Emission Color" in bsdf.inputs and "emission" in cfg:
        bsdf.inputs["Emission Color"].default_value = cfg["emission"]
    if "Emission Strength" in bsdf.inputs and "emission_strength" in cfg:
        bsdf.inputs["Emission Strength"].default_value = cfg["emission_strength"]

    if "image_fn" in cfg:
        img = cfg["image_fn"]()
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        tex_node.extension = "REPEAT"
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])

    if alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False

    return mat


def set_smooth(mesh, smooth=True):
    """Set per-polygon smooth shading cleanly in Blender 5.3."""
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * n)
    mesh.update()


def assign_planar_uv(mesh, axis="Y", flip_x=False, u_scale=1.0, v_scale=1.0):
    """Assign normalized planar UVs onto a mesh."""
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
            uv_layer.data[li].uv = (u * u_scale, v * v_scale)


def assign_box_uv(mesh, scale=1.0):
    """Assign clean tri-planar box UVs."""
    uv_layer = mesh.uv_layers.new(name="UVMap") if not mesh.uv_layers else mesh.uv_layers.active
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            v = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                uv = (v.x * scale, v.y * scale)
            elif ax >= ay:
                uv = (v.y * scale, v.z * scale)
            else:
                uv = (v.x * scale, v.z * scale)
            uv_layer.data[li].uv = uv


def create_mesh_object(name, bm, mat_name="charcoal_steel", col=None, parent=None,
                       smooth=True, edge_split_deg=35.0, location=(0.0, 0.0, 0.0),
                       rotation=(0.0, 0.0, 0.0)):
    """Finalize a BMesh into a Blender mesh object with consistent outward normals."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth=smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat_name:
        mat = get_material(mat_name) if isinstance(mat_name, str) else mat_name
        obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if smooth and edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(edge_split_deg)
        mod.use_edge_sharp = True
    return obj


def make_box(name, size=(1.0, 1.0, 1.0), location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
             bevel=0.0, bevel_segs=2, mat_name="charcoal_steel", col=None, parent=None,
             box_uv_scale=0.0):
    """Create a beveled box primitive."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs,
                        affect="EDGES", clamp_overlap=True)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def make_cylinder(name, radius=0.05, depth=0.1, segments=28, axis="Z",
                  location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                  cap_ends=True, bevel=0.0, mat_name="dark_steel",
                  col=None, parent=None, r_top=None):
    """Create a cylinder or frustum aligned along axis X, Y, or Z."""
    bm = bmesh.new()
    rt = radius if r_top is None else r_top
    bmesh.ops.create_cone(
        bm, cap_ends=cap_ends, cap_tris=False, segments=segments,
        radius1=radius, radius2=rt, depth=depth
    )
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    if bevel > 0.0 and cap_ends:
        cap_edges = [
            e for e in bm.edges
            if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5
        ]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=bevel, segments=2,
                            affect="EDGES", clamp_overlap=True)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_hollow_cylinder(name, r_outer=0.05, r_inner=0.035, depth=0.1, segments=32,
                         axis="Z", location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                         mat_name="dark_steel", col=None, parent=None):
    """Create a thick-walled hollow cylinder / sleeve / drum shell."""
    bm = bmesh.new()
    h = depth * 0.5
    ro_b, ro_t, ri_b, ri_t = [], [], [], []
    for k in range(segments):
        a = 2.0 * math.pi * k / segments
        ca, sa = math.cos(a), math.sin(a)
        ro_b.append(bm.verts.new((r_outer * ca, r_outer * sa, -h)))
        ro_t.append(bm.verts.new((r_outer * ca, r_outer * sa, h)))
        ri_b.append(bm.verts.new((r_inner * ca, r_inner * sa, -h)))
        ri_t.append(bm.verts.new((r_inner * ca, r_inner * sa, h)))
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((ro_b[k], ro_b[k2], ro_t[k2], ro_t[k]))
        bm.faces.new((ri_t[k], ri_t[k2], ri_b[k2], ri_b[k]))
        bm.faces.new((ro_t[k], ro_t[k2], ri_t[k2], ri_t[k]))
        bm.faces.new((ri_b[k], ri_b[k2], ro_b[k2], ro_b[k]))
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm.verts)
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)


def make_rod(name, p1, p2, radius=0.02, segments=16, mat_name="dark_steel", col=None, parent=None,
             bevel=0.0):
    """Create a cylinder spanning strictly from 3D point p1 to p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_cylinder(name, radius=radius, depth=length, segments=segments, axis="Z",
                         location=mid, rotation=rot, bevel=bevel, mat_name=mat_name,
                         col=col, parent=parent)


def make_beam(name, p1, p2, width=0.05, height=0.05, bevel=0.004,
              mat_name="charcoal_steel", col=None, parent=None):
    """Create a rectangular beam spanning strictly from 3D point p1 to p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = max(diff.length, 1e-4)
    mid = 0.5 * (v1 + v2)
    rot = diff.normalized().to_track_quat("Z", "Y").to_euler()
    return make_box(name, size=(width, height, length), location=mid, rotation=rot,
                    bevel=bevel, mat_name=mat_name, col=col, parent=parent)


def make_extruded_polygon_2d(name, pts_2d, depth=0.1, axis="X", bevel=0.0,
                             location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                             mat_name="const_yellow", col=None, parent=None,
                             box_uv_scale=0.0):
    """
    Extrude a 2D polygon [(u, v), ...] centered across [-depth/2, +depth/2]:
      axis="X": (u, v) = (y, z), extrude along X
      axis="Y": (u, v) = (x, z), extrude along Y
      axis="Z": (u, v) = (x, y), extrude along Z
    """
    bm = bmesh.new()
    h = depth * 0.5
    v_bot, v_top = [], []
    for (u, v) in pts_2d:
        if axis == "Z":
            v_bot.append(bm.verts.new((u, v, -h)))
            v_top.append(bm.verts.new((u, v, h)))
        elif axis == "X":
            v_bot.append(bm.verts.new((-h, u, v)))
            v_top.append(bm.verts.new((h, u, v)))
        else:
            v_bot.append(bm.verts.new((u, -h, v)))
            v_top.append(bm.verts.new((u, h, v)))
    n = len(pts_2d)
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((v_bot[k], v_bot[k2], v_top[k2], v_top[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2,
                        affect="EDGES", clamp_overlap=True)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=True, edge_split_deg=35.0, location=location, rotation=rotation)
    if box_uv_scale > 0.0:
        assign_box_uv(obj.data, scale=box_uv_scale)
    return obj


def catmull_rom(pts, t):
    """Evaluate a Catmull-Rom spline at t in [0, 1]."""
    n = len(pts)
    if n == 1:
        return Vector(pts[0])
    t = max(0.0, min(1.0, t))
    seg = t * (n - 1)
    i = min(int(seg), n - 2)
    u = seg - i
    p0 = Vector(pts[max(i - 1, 0)])
    p1 = Vector(pts[i])
    p2 = Vector(pts[i + 1])
    p3 = Vector(pts[min(i + 2, n - 1)])
    u2 = u * u
    u3 = u2 * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


def make_tube_along_points(name, points, radius=0.014, segments=12, samples=28,
                           closed=False, cap_ends=True, mat_name="hydraulic_hose",
                           col=None, parent=None, use_spline=True):
    """Sweep a circular cross-section tube along a 3D polyline or Catmull-Rom curve."""
    if use_spline and len(points) > 2:
        pts = [catmull_rom(points, i / max(1, samples - 1)) for i in range(samples)]
    else:
        pts = [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_n = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()
        if tang.length < 1e-6:
            tang = Vector((0.0, 1.0, 0.0))
        if abs(tang.dot(prev_n)) > 0.94:
            prev_n = Vector((1.0, 0.0, 0.0))
        bn = tang.cross(prev_n).normalized()
        nm = bn.cross(tang).normalized()
        prev_n = nm
        ring = []
        for k in range(segments):
            a = 2.0 * math.pi * k / segments
            pt = p + (nm * math.cos(a) + bn * math.sin(a)) * radius
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n_pts - 1):
        r1, r2 = rings[i], rings[i + 1]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    if closed and n_pts > 2:
        r1, r2 = rings[-1], rings[0]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((r1[k], r1[k2], r2[k2], r2[k]))
    elif cap_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                              smooth=True, edge_split_deg=42.0)


def make_hydraulic_cylinder(prefix, p_base, p_tip, barrel_r=0.042, rod_r=0.024,
                            barrel_frac=0.58, clevis_r=0.036, clevis_w=0.068,
                            barrel_mat="charcoal_steel", rod_mat="chrome",
                            col=None, parent=None):
    """
    Build a realistic double-acting hydraulic cylinder strictly between p_base and p_tip,
    including end clevis eyes, gland collar, hydraulic ports, and polished chrome piston rod.
    """
    v0 = Vector(p_base)
    v1 = Vector(p_tip)
    axis = v1 - v0
    total_len = axis.length
    u = axis.normalized()

    p_gland = v0 + u * (total_len * barrel_frac)
    p_barrel_start = v0 + u * (clevis_r * 0.55)
    p_rod_end = v1 - u * (clevis_r * 0.55)

    objs = []
    # Base clevis eye (oriented along X for standard side-pinned excavator/roller cylinders)
    objs.append(make_cylinder(
        f"{prefix}_BaseEye", radius=clevis_r, depth=clevis_w, segments=20, axis="X",
        location=v0, bevel=0.003, mat_name=barrel_mat, col=col, parent=parent
    ))
    objs.append(make_cylinder(
        f"{prefix}_BasePin", radius=clevis_r * 0.52, depth=clevis_w + 0.036, segments=16, axis="X",
        location=v0, bevel=0.002, mat_name="forged_steel", col=col, parent=parent
    ))
    # Main barrel
    objs.append(make_rod(
        f"{prefix}_Barrel", p_barrel_start, p_gland, radius=barrel_r, segments=22,
        bevel=0.004, mat_name=barrel_mat, col=col, parent=parent
    ))
    # Gland nut / wiper seal collar
    objs.append(make_rod(
        f"{prefix}_Gland", p_gland - u * 0.035, p_gland + u * 0.025,
        radius=barrel_r * 1.12, segments=20, bevel=0.003, mat_name="dark_steel",
        col=col, parent=parent
    ))
    # Chrome piston rod (extends slightly inside gland so BVH overlap is solid)
    objs.append(make_rod(
        f"{prefix}_Rod", p_gland - u * 0.02, p_rod_end, radius=rod_r, segments=20,
        mat_name=rod_mat, col=col, parent=parent
    ))
    # Rod-end clevis eye + pin
    objs.append(make_cylinder(
        f"{prefix}_RodEye", radius=clevis_r * 0.92, depth=clevis_w * 0.92, segments=20, axis="X",
        location=v1, bevel=0.003, mat_name=barrel_mat, col=col, parent=parent
    ))
    objs.append(make_cylinder(
        f"{prefix}_RodPin", radius=clevis_r * 0.50, depth=clevis_w + 0.036, segments=16, axis="X",
        location=v1, bevel=0.002, mat_name="forged_steel", col=col, parent=parent
    ))
    # Twin hydraulic port bosses on barrel
    perp = Vector((0.0, 0.0, 1.0)).cross(u)
    if perp.length < 0.1:
        perp = Vector((1.0, 0.0, 0.0)).cross(u)
    up_perp = u.cross(perp).normalized()
    for tag, frac in (("PortA", 0.14), ("PortB", barrel_frac - 0.08)):
        pt = v0 + u * (total_len * frac)
        objs.append(make_rod(
            f"{prefix}_{tag}", pt, pt + up_perp * (barrel_r + 0.028),
            radius=0.013, segments=12, mat_name="brass", col=col, parent=parent
        ))
    return objs


def make_beacon(prefix, location, col=None, parent=None, scale=1.0):
    """Build a German DIN rotating amber roof warning beacon resting on a black mounting base."""
    loc = Vector(location)
    s = scale
    # Rubberized black mounting base
    make_cylinder(
        f"{prefix}_Base", radius=0.068 * s, r_top=0.060 * s, depth=0.048 * s, segments=24,
        axis="Z", location=loc + Vector((0, 0, 0.022 * s)), bevel=0.003 * s,
        mat_name="black_plastic", col=col, parent=parent
    )
    # Internal rotating reflector core
    make_cylinder(
        f"{prefix}_Core", radius=0.032 * s, r_top=0.026 * s, depth=0.070 * s, segments=16,
        axis="Z", location=loc + Vector((0, 0, 0.072 * s)),
        mat_name="chrome", col=col, parent=parent
    )
    # Translucent glowing amber dome
    bm = bmesh.new()
    segs = 24
    rings_z = [
        (0.038 * s, 0.056 * s),
        (0.085 * s, 0.054 * s),
        (0.115 * s, 0.048 * s),
        (0.132 * s, 0.036 * s),
        (0.140 * s, 0.018 * s),
    ]
    rings = []
    for rz, rr in rings_z:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), rz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    top_v = bm.verts.new((0.0, 0.0, 0.143 * s))
    for k in range(segs):
        k2 = (k + 1) % segs
        bm.faces.new((rings[-1][k], rings[-1][k2], top_v))
    bm.faces.new(list(reversed(rings[0])))
    create_mesh_object(f"{prefix}_Dome", bm, mat_name="beacon_amber", col=col, parent=parent,
                       smooth=True, edge_split_deg=None, location=loc)


def make_warning_plate(name, width, height, thickness=0.008, facing="+Y",
                       location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                       mat_name="warning_red_white", col=None, parent=None,
                       u_scale=1.0, v_scale=1.0):
    """Create a flat textured warning/decal plate with clean planar UVs."""
    bm = bmesh.new()
    if facing in ("+Y", "-Y"):
        size = (width, thickness, height)
        axis = "Y"
        flip_x = (facing == "+Y")
    elif facing in ("+X", "-X"):
        size = (thickness, width, height)
        axis = "X"
        flip_x = (facing == "-X")
    else:
        size = (width, height, thickness)
        axis = "Z"
        flip_x = False
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    obj = create_mesh_object(name, bm, mat_name=mat_name, col=col, parent=parent,
                             smooth=False, edge_split_deg=None, location=location, rotation=rotation)
    assign_planar_uv(obj.data, axis=axis, flip_x=flip_x, u_scale=u_scale, v_scale=v_scale)
    return obj


def make_operator_seat(prefix, location=(0.0, 0.0, 0.0), col=None, parent=None, scale=1.0):
    """Build a detailed suspended industrial machinery operator seat facing +Y."""
    loc = Vector(location)
    s = scale
    # Accordion suspension boot & steel mounting pedestal
    make_box(f"{prefix}_Pedestal", size=(0.28 * s, 0.30 * s, 0.16 * s),
             location=loc + Vector((0, 0, 0.08 * s)), bevel=0.010 * s,
             mat_name="charcoal_steel", col=col, parent=parent)
    # Seat base pan
    make_box(f"{prefix}_BasePan", size=(0.44 * s, 0.42 * s, 0.04 * s),
             location=loc + Vector((0, 0.02 * s, 0.17 * s)), bevel=0.008 * s,
             mat_name="dark_steel", col=col, parent=parent)
    # Contoured cushion
    make_box(f"{prefix}_Cushion", size=(0.45 * s, 0.43 * s, 0.10 * s),
             location=loc + Vector((0, 0.03 * s, 0.23 * s)), bevel=0.032 * s,
             mat_name="seat_fabric", col=col, parent=parent)
    # Side bolsters on cushion
    for sx, tag in ((-1, "L"), (1, "R")):
        make_box(f"{prefix}_Bolster_{tag}", size=(0.08 * s, 0.40 * s, 0.11 * s),
                 location=loc + Vector((sx * 0.20 * s, 0.02 * s, 0.25 * s)), bevel=0.024 * s,
                 mat_name="seat_fabric", col=col, parent=parent)
    # Backrest frame + padded backrest (tilted slightly backward: +X rotation moves +Z toward -Y)
    make_box(f"{prefix}_BackShell", size=(0.42 * s, 0.05 * s, 0.48 * s),
             location=loc + Vector((0, -0.19 * s, 0.46 * s)),
             rotation=(math.radians(12.0), 0.0, 0.0), bevel=0.012 * s,
             mat_name="black_plastic", col=col, parent=parent)
    make_box(f"{prefix}_BackPad", size=(0.43 * s, 0.09 * s, 0.46 * s),
             location=loc + Vector((0, -0.15 * s, 0.46 * s)),
             rotation=(math.radians(12.0), 0.0, 0.0), bevel=0.028 * s,
             mat_name="seat_fabric", col=col, parent=parent)
    # Headrest (posts seated firmly inside tilted backrest shell)
    make_box(f"{prefix}_HeadrestPostL", size=(0.020 * s, 0.020 * s, 0.22 * s),
             location=loc + Vector((-0.07 * s, -0.225 * s, 0.69 * s)),
             rotation=(math.radians(12.0), 0.0, 0.0),
             mat_name="chrome", col=col, parent=parent)
    make_box(f"{prefix}_HeadrestPostR", size=(0.020 * s, 0.020 * s, 0.22 * s),
             location=loc + Vector((0.07 * s, -0.225 * s, 0.69 * s)),
             rotation=(math.radians(12.0), 0.0, 0.0),
             mat_name="chrome", col=col, parent=parent)
    make_box(f"{prefix}_Headrest", size=(0.24 * s, 0.08 * s, 0.14 * s),
             location=loc + Vector((0.0, -0.245 * s, 0.80 * s)),
             rotation=(math.radians(12.0), 0.0, 0.0), bevel=0.025 * s,
             mat_name="seat_fabric", col=col, parent=parent)
    # Armrests
    for sx, tag in ((-1, "L"), (1, "R")):
        make_beam(f"{prefix}_ArmMount_{tag}",
                  loc + Vector((sx * 0.20 * s, -0.15 * s, 0.34 * s)),
                  loc + Vector((sx * 0.25 * s, -0.12 * s, 0.42 * s)),
                  width=0.03 * s, height=0.03 * s, mat_name="dark_steel", col=col, parent=parent)
        make_box(f"{prefix}_Armrest_{tag}", size=(0.075 * s, 0.32 * s, 0.045 * s),
                 location=loc + Vector((sx * 0.255 * s, 0.02 * s, 0.42 * s)), bevel=0.015 * s,
                 mat_name="black_plastic", col=col, parent=parent)


def make_pneumatic_wheel(prefix, tire_r=0.38, tire_w=0.22, rim_r=0.21, location=(0.0, 0.0, 0.0),
                         tread_blocks=28, col=None, parent=None, side_sign=1.0):
    """Build a detailed pneumatic rubber tire with steel rim, lug bolts, and molded tread lugs."""
    loc = Vector(location)
    # Molded toroidal tire carcass (axis = X)
    bm = bmesh.new()
    segs_c = 40
    # Cross-section profile (x_offset_from_center, radius)
    hw = tire_w * 0.5
    prof = [
        (-hw * 0.78, rim_r * 0.96),
        (-hw * 0.96, rim_r + (tire_r - rim_r) * 0.35),
        (-hw * 1.00, rim_r + (tire_r - rim_r) * 0.72),
        (-hw * 0.86, tire_r - 0.012),
        (-hw * 0.50, tire_r - 0.008),
        (0.0,        tire_r - 0.006),
        (hw * 0.50,  tire_r - 0.008),
        (hw * 0.86,  tire_r - 0.012),
        (hw * 1.00,  rim_r + (tire_r - rim_r) * 0.72),
        (hw * 0.96,  rim_r + (tire_r - rim_r) * 0.35),
        (hw * 0.78,  rim_r * 0.96),
    ]
    rings = []
    for k in range(segs_c):
        a = 2.0 * math.pi * k / segs_c
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for px, pr in prof:
            ring.append(bm.verts.new((px, pr * ca, pr * sa)))
        rings.append(ring)
    n_p = len(prof)
    for k in range(segs_c):
        k2 = (k + 1) % segs_c
        for j in range(n_p):
            j2 = (j + 1) % n_p
            bm.faces.new((rings[k][j], rings[k2][j], rings[k2][j2], rings[k][j2]))
    create_mesh_object(f"{prefix}_Tire", bm, mat_name="tire_rubber", col=col, parent=parent,
                       smooth=True, edge_split_deg=45.0, location=loc)

    # Molded tread lugs merged into one clean BMesh (outermost surface touches exact tire_r!)
    bm_t = bmesh.new()
    lug_h = 0.010
    lug_r = tire_r - lug_h * 0.5 - 0.002
    lug_len = (2.0 * math.pi * tire_r / tread_blocks) * 0.46
    for i in range(tread_blocks):
        a = 2.0 * math.pi * i / tread_blocks
        # Outer shoulder lugs (left & right) + center rib block
        for x_off, lw, ang_off in (
            (-hw * 0.56, hw * 0.55, 0.0),
            (0.0,        hw * 0.42, math.pi / tread_blocks),
            (hw * 0.56,  hw * 0.55, 0.0),
        ):
            ang = a + ang_off
            res = bmesh.ops.create_cube(bm_t, size=1.0)
            verts = res["verts"]
            bmesh.ops.scale(bm_t, vec=Vector((lw, lug_len, lug_h + 0.004)), verts=verts)
            # Rotate around X so local Z points radially outward at angle ang
            rot_m = Matrix.Rotation(ang, 3, "X")
            bmesh.ops.rotate(bm_t, matrix=rot_m, verts=verts)
            center = Vector((x_off, -math.sin(ang) * lug_r, math.cos(ang) * lug_r))
            bmesh.ops.translate(bm_t, vec=center, verts=verts)
    create_mesh_object(f"{prefix}_Tread", bm_t, mat_name="tire_rubber", col=col, parent=parent,
                       smooth=False, edge_split_deg=None, location=loc)

    # Steel wheel rim barrel & face disc
    make_cylinder(f"{prefix}_RimBarrel", radius=rim_r * 1.03, depth=tire_w * 0.80,
                  segments=32, axis="X", location=loc, bevel=0.005,
                  mat_name="rim_silver", col=col, parent=parent)
    make_cylinder(f"{prefix}_RimDisc", radius=rim_r * 0.90, depth=0.032,
                  segments=32, axis="X",
                  location=loc + Vector((side_sign * tire_w * 0.24, 0.0, 0.0)),
                  bevel=0.004, mat_name="rim_silver", col=col, parent=parent)
    # Hub cap & 5 lug nuts on outer face
    make_cylinder(f"{prefix}_HubCap", radius=rim_r * 0.30, depth=0.065,
                  segments=20, axis="X",
                  location=loc + Vector((side_sign * tire_w * 0.30, 0.0, 0.0)),
                  bevel=0.005, mat_name="dark_steel", col=col, parent=parent)
    bm_lug = bmesh.new()
    for i in range(5):
        a = 2.0 * math.pi * i / 5.0
        res = bmesh.ops.create_cone(bm_lug, cap_ends=True, cap_tris=False, segments=6,
                                    radius1=0.013, radius2=0.013, depth=0.025)
        verts = res["verts"]
        bmesh.ops.rotate(bm_lug, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=verts)
        bmesh.ops.translate(
            bm_lug,
            vec=Vector((side_sign * (tire_w * 0.31), rim_r * 0.56 * math.cos(a), rim_r * 0.56 * math.sin(a))),
            verts=verts
        )
    create_mesh_object(f"{prefix}_LugNuts", bm_lug, mat_name="forged_steel", col=col, parent=parent,
                       smooth=False, edge_split_deg=None, location=loc)


def compute_model_stats(skip_prefixes=("Studio_", "Showcase_", "Audit_")):
    """Return mesh count, vertex count, triangle count, and world-space bounding box."""
    deps = bpy.context.evaluated_depsgraph_get()
    n_meshes = 0
    n_verts = 0
    n_tris = 0
    min_pt = Vector((1e9, 1e9, 1e9))
    max_pt = Vector((-1e9, -1e9, -1e9))

    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        if any(obj.name.startswith(p) for p in skip_prefixes):
            continue
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        me.calc_loop_triangles()
        n_meshes += 1
        n_verts += len(me.vertices)
        n_tris += len(me.loop_triangles)
        mw = eo.matrix_world
        for v in me.vertices:
            wco = mw @ v.co
            min_pt.x = min(min_pt.x, wco.x)
            min_pt.y = min(min_pt.y, wco.y)
            min_pt.z = min(min_pt.z, wco.z)
            max_pt.x = max(max_pt.x, wco.x)
            max_pt.y = max(max_pt.y, wco.y)
            max_pt.z = max(max_pt.z, wco.z)
        eo.to_mesh_clear()

    return {
        "meshes": n_meshes,
        "verts": n_verts,
        "tris": n_tris,
        "bbox_min": min_pt,
        "bbox_max": max_pt,
        "size": max_pt - min_pt,
    }


def run_world_space_bvh_audit(model_label="Model", threshold=0.008):
    """
    Audit every non-studio mesh in world space using BVH overlap and nearest-point queries.
    Returns (floating_list, connected_components, stats_dict).
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    objs = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith(("Studio_", "Audit_", "Showcase_")):
            continue
        objs.append(o)

    bboxes = {}
    bvhs = {}
    for o in objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        if len(me.vertices) == 0:
            eo.to_mesh_clear()
            continue
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(eo.matrix_world)
        eo.to_mesh_clear()
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        bboxes[o.name] = (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs))))
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        bm.free()

    names = list(bvhs.keys())
    adj = {n: set() for n in names}
    min_dists = {n: 999.0 for n in names}
    margin = threshold * 2.0

    for i in range(len(names)):
        na = names[i]
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        for j in range(i + 1, len(names)):
            nb = names[j]
            bmin_b, bmax_b = bboxes[nb]
            if (bmax_a.x + margin < bmin_b.x or bmin_a.x - margin > bmax_b.x or
                bmax_a.y + margin < bmin_b.y or bmin_a.y - margin > bmax_b.y or
                bmax_a.z + margin < bmin_b.z or bmin_a.z - margin > bmax_b.z):
                continue
            if bvh_a.overlap(bvhs[nb]):
                adj[na].add(nb)
                adj[nb].add(na)
                min_dists[na] = 0.0
                min_dists[nb] = 0.0
                continue
            # Two-way nearest surface probe from bbox centers and overlapping box midpoint
            d = 999.0
            ca = 0.5 * (bmin_a + bmax_a)
            cb = 0.5 * (bmin_b + bmax_b)
            cm = 0.5 * (
                Vector((max(bmin_a.x, bmin_b.x), max(bmin_a.y, bmin_b.y), max(bmin_a.z, bmin_b.z))) +
                Vector((min(bmax_a.x, bmax_b.x), min(bmax_a.y, bmax_b.y), min(bmax_a.z, bmax_b.z)))
            )
            for seed in (ca, cb, cm):
                h1 = bvhs[nb].find_nearest(seed)
                if h1[0] is not None:
                    h2 = bvh_a.find_nearest(h1[0])
                    if h2[0] is not None:
                        d = min(d, (h1[0] - h2[0]).length)
                h3 = bvh_a.find_nearest(seed)
                if h3[0] is not None:
                    h4 = bvhs[nb].find_nearest(h3[0])
                    if h4[0] is not None:
                        d = min(d, (h3[0] - h4[0]).length)
            if d < min_dists[na]:
                min_dists[na] = d
            if d < min_dists[nb]:
                min_dists[nb] = d
            if d <= threshold:
                adj[na].add(nb)
                adj[nb].add(na)

    floating = []
    for na in names:
        if not adj[na]:
            floating.append((na, min_dists[na], bboxes[na]))

    visited = set()
    components = []
    for n in names:
        if n in visited:
            continue
        comp = []
        q = deque([n])
        visited.add(n)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        components.append(comp)
    components.sort(key=lambda c: -len(c))

    stats = compute_model_stats()
    print(f"\n========== BVH AUDIT: {model_label} ({len(names)} meshes, {stats['tris']:,} tris) ==========")
    print(f"  Bounds: X=[{stats['bbox_min'].x:+.3f}, {stats['bbox_max'].x:+.3f}] "
          f"Y=[{stats['bbox_min'].y:+.3f}, {stats['bbox_max'].y:+.3f}] "
          f"Z=[{stats['bbox_min'].z:+.3f}, {stats['bbox_max'].z:+.3f}] "
          f"(W={stats['size'].x:.2f}m, L={stats['size'].y:.2f}m, H={stats['size'].z:.2f}m)")
    if not floating:
        print("  [PASS] 0 floating parts (every mesh connected within 8 mm).")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [FAIL] {len(floating)} floating parts detected:")
        for na, d, (b0, b1) in floating[:30]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:40s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print(f"  Connected components: {len(components)} (sizes: {[len(c) for c in components[:10]]})")
    if len(components) > 1:
        for idx, comp in enumerate(components[1:10], start=2):
            print(f"    Island #{idx} ({len(comp)} meshes): {', '.join(comp[:6])}")
    print("=" * 72 + "\n")
    return floating, components, stats


def export_clean_glb(glb_filename):
    """Export only the model objects (before adding any studio scene) as a single .glb file."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_DIR, glb_filename)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB: {glb_path} ({os.path.getsize(glb_path) / 1024.0:.1f} KB)")
    return glb_path


def setup_studio(cam_loc, cam_tgt, lens=38.0, floor_size=26.0, light_scale=1.0):
    """Attach a clean EEVEE studio environment, soft area lights, floor, and hero camera."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.35

    # Clean sky-to-horizon studio gradient world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.16, 0.19, 0.23, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.50, 0.54, 0.60, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.78, 0.82, 0.88, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.95
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    # Studio floor at Z = -0.001 so Z = 0 contact shadows look crisp without z-fighting
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=2, y_segments=2, size=floor_size * 0.5)
    bmesh.ops.translate(bm_fl, vec=Vector((0.0, 0.0, -0.001)), verts=bm_fl.verts)
    fl_mat = bpy.data.materials.new("StudioFloor_Mat")
    fl_mat.use_nodes = True
    bsdf = fl_mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.20, 0.22, 0.25, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    fl_obj = create_mesh_object("Studio_Floor", bm_fl, mat_name=fl_mat, col=col_st,
                                smooth=False, edge_split_deg=None)

    s = light_scale

    def add_area(name, loc, tgt, energy, sx, sy, rgb=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy * (s * s)
        ld.shape = "RECTANGLE"
        ld.size = sx * s
        ld.size_y = sy * s
        ld.color = rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc) * s
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    tgt = Vector(cam_tgt)
    add_area("Studio_Overhead",  ( 0.0,  0.0, 5.5), tgt, 380, 4.5, 5.5, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL", (-4.5,  4.8, 3.2), tgt, 480, 3.6, 3.0, (1.00, 0.97, 0.93))
    add_area("Studio_FillFrontR",( 4.6,  4.0, 2.8), tgt, 300, 3.4, 2.8, (0.90, 0.95, 1.00))
    add_area("Studio_RimRear",   ( 4.2, -4.8, 3.2), tgt, 400, 3.6, 3.0, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL", (-4.0, -4.2, 2.6), tgt, 260, 3.2, 2.6, (0.94, 0.97, 1.00))

    cd = bpy.data.cameras.new("Studio_Hero_Cam")
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 150.0
    cam = bpy.data.objects.new("Studio_Hero_Cam", cd)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl_obj


def save_blend(blend_filename):
    """Pack all generated textures and save the .blend file cleanly."""
    blend_path = os.path.join(BASE_DIR, blend_filename)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[SAVED] Blend: {blend_path} ({os.path.getsize(blend_path) / 1024.0:.1f} KB)")
    return blend_path
