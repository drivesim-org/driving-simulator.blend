# -*- coding: utf-8 -*-
"""
Headless Blender build script for the German Polizei VW Passat B5 GP (3BG) patrol car
(`em_police_passat_3bg`), derived directly from the donor VW Passat B5 GP `.blend`.

Usage:
    blender --background --python build_police_passat.py

Workflow:
1. Generates crisp PIL PNG textures (livery maps, POLIZEI decals, RTK 6 panels,
   WI-31428 / HE 110 German police plates, interior Hella RTK 6 / BOS control panel).
2. Opens the donor VW Passat B5 GP (3BG) `.blend` file.
3. Strips all studio lights, cameras, floor, driving-school roof sign, and DriveSim decals.
4. Repaints the body to authentic ~2000s German Polizei Silber-Blau:
   - Reflex Silver Metallic (#C4C9CE) base
   - Signal Blue (#1B4E9B) hood, trunk, doors, fenders, and bumper livery panels
   - Reflective neon-yellow/blue side and bumper safety accents
   - BVH-snapped conformal POLIZEI decals on hood, both front doors, and trunk lid
5. Builds and mounts authentic German police equipment:
   - Hella RTK 6 blue roof lightbar parented to Empty `Lightbar` with roof-rail rubber feet,
     aluminum frame, translucent glowing blue domes (`BlueBeacon_L`, `BlueBeacon_R`), internal
     parabolic reflectors, and backlit white `POLIZEI` center box (front & rear)
   - Twin blue front grille flashers (`GrilleFlash_L`, `GrilleFlash_R`) mounted inside grille slats
   - Roof BOS-Funk police radio whip antenna behind the lightbar
   - Interior police dashboard control console + center-console BOS radio handset & spiral cord
   - Authentic Wiesbaden/Hessen German police plates (`WI-31428` / `HE 110`)
6. Verifies all existing interactive pivots & drivers remain intact.
7. Runs an automated BVH contact / floating-part audit (0 floating parts, <= 5.0 mm clearance).
8. Packs all textures, saves clean vehicle-only `EM_Police_Passat_3BG.blend`, and exports
   `export/em_police_passat_3bg.glb`.
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from generate_police_textures import (
    SIDE_Y_MAX,
    SIDE_Y_MIN,
    SIDE_Z_MAX,
    SIDE_Z_MIN,
    generate_all_police_textures,
)

DONOR_BLEND = (
    "/home/user/Documents/driving-simulator.blend/models/"
    "vw_passat_b5_gp_3bg/VW_Passat_B5_GP_3BG_19TDI_Highline.blend"
)
TEX_DIR = os.path.join(THIS_DIR, "textures")
EXPORT_DIR = os.path.join(THIS_DIR, "export")
OUT_BLEND = os.path.join(THIS_DIR, "EM_Police_Passat_3BG.blend")
OUT_GLB = os.path.join(EXPORT_DIR, "em_police_passat_3bg.glb")
AUDIT_JSON = os.path.join(THIS_DIR, "bvh_audit_report.json")


# ---------------------------------------------------------------------------
# Color & Geometry Helpers
# ---------------------------------------------------------------------------

def srgb_hex_to_linear(hex_str):
    """Convert an #RRGGBB hex string to linear-space (r, g, b, 1.0) for Blender shaders."""
    hex_str = hex_str.lstrip("#")
    vals = [int(hex_str[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in vals
    ]
    return (lin[0], lin[1], lin[2], 1.0)


def get_or_create_collection(name):
    """Return an existing collection by name or create and link it to the scene root."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_only_to_collection(obj, col):
    """Ensure `obj` belongs exclusively to `col`."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_smooth(mesh, smooth=True):
    """Set polygon smooth shading cleanly in Blender 5.x."""
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))


def create_mesh_object(name, bm, mat=None, col=None, parent=None,
                       smooth=True, edge_split_deg=None, location=(0.0, 0.0, 0.0),
                       rotation=(0.0, 0.0, 0.0)):
    """Convert a BMesh into a Blender mesh object linked to `col` and optionally parented."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth=smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    if mat is not None:
        obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.split_angle = math.radians(edge_split_deg)
    return obj


def make_box(name, size, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
             bevel=0.0, bevel_segs=2, mat=None, col=None, parent=None,
             smooth=True, edge_split_deg=45.0):
    """Create a beveled box centered at `location`."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm, geom=list(bm.edges), offset=bevel, offset_type="OFFSET",
            segments=bevel_segs, profile=0.5, affect="EDGES", clamp_overlap=True,
        )
    return create_mesh_object(
        name, bm, mat=mat, col=col, parent=parent, smooth=smooth,
        edge_split_deg=edge_split_deg, location=location, rotation=rotation,
    )


def make_cylinder(name, radius, depth, segments=24, axis="Z",
                  location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0),
                  mat=None, col=None, parent=None, smooth=True, edge_split_deg=42.0,
                  r_top=None):
    """Create a cylinder or tapered frustum aligned along X, Y, or Z."""
    bm = bmesh.new()
    r2 = radius if r_top is None else r_top
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=r2, depth=depth,
    )
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    return create_mesh_object(
        name, bm, mat=mat, col=col, parent=parent, smooth=smooth,
        edge_split_deg=edge_split_deg, location=location, rotation=rotation,
    )


def make_tube_along_points(name, points, radius_start, radius_end=None, segments=12,
                           mat=None, col=None, parent=None, cap_ends=True):
    """Sweep a circular tube with optional radius taper along a polyline of 3D points."""
    if radius_end is None:
        radius_end = radius_start
    pts = [Vector(p) for p in points]
    n = len(pts)
    bm = bmesh.new()
    rings = []
    prev_up = None
    for i, p in enumerate(pts):
        t = i / max(n - 1, 1)
        r = radius_start * (1.0 - t) + radius_end * t
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()
        if prev_up is None:
            ref = Vector((0.0, 0.0, 1.0)) if abs(tangent.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            side = tangent.cross(ref).normalized()
            up = side.cross(tangent).normalized()
        else:
            side = tangent.cross(prev_up).normalized()
            up = side.cross(tangent).normalized()
        prev_up = up

        ring = []
        for k in range(segments):
            ang = 2.0 * math.pi * k / segments
            offset = (math.cos(ang) * side + math.sin(ang) * up) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(n - 1):
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    if cap_ends:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))

    return create_mesh_object(name, bm, mat=mat, col=col, parent=parent, smooth=True, edge_split_deg=50.0)


def make_uv_quad_grid(name, grid_pts, u_vals, v_vals, mat, col, parent=None, flip_normal=False):
    """
    Build a thin conformal UV-mapped quad surface from `grid_pts[iv][iu]`.
    Winding order with flip_normal=False yields normal along dP/du x dP/dv.
    """
    nv = len(grid_pts)
    nu = len(grid_pts[0])
    bm = bmesh.new()
    verts = [[bm.verts.new(grid_pts[iv][iu]) for iu in range(nu)] for iv in range(nv)]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iv in range(nv - 1):
        for iu in range(nu - 1):
            if not flip_normal:
                quad = (verts[iv][iu], verts[iv][iu + 1], verts[iv + 1][iu + 1], verts[iv + 1][iu])
                uvs = (
                    (u_vals[iu], v_vals[iv]),
                    (u_vals[iu + 1], v_vals[iv]),
                    (u_vals[iu + 1], v_vals[iv + 1]),
                    (u_vals[iu], v_vals[iv + 1]),
                )
            else:
                quad = (verts[iv][iu], verts[iv + 1][iu], verts[iv + 1][iu + 1], verts[iv][iu + 1])
                uvs = (
                    (u_vals[iu], v_vals[iv]),
                    (u_vals[iu], v_vals[iv + 1]),
                    (u_vals[iu + 1], v_vals[iv + 1]),
                    (u_vals[iu + 1], v_vals[iv]),
                )
            face = bm.faces.new(quad)
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth(mesh, smooth=True)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def build_world_bvh(obj_names, depsgraph=None):
    """Build a combined world-space BVHTree from evaluated meshes of `obj_names`."""
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    all_verts = []
    all_polys = []
    v_off = 0
    for name in obj_names:
        o = bpy.data.objects.get(name)
        if o is None or o.type != "MESH":
            continue
        eo = o.evaluated_get(depsgraph)
        me = eo.to_mesh()
        mw = o.matrix_world
        for v in me.vertices:
            all_verts.append(mw @ v.co)
        for p in me.polygons:
            if len(p.vertices) >= 3:
                all_polys.append([vi + v_off for vi in p.vertices])
        v_off += len(me.vertices)
        eo.to_mesh_clear()
    return BVHTree.FromPolygons(all_verts, all_polys)


def eval_front_face_y(x, z):
    """Donor Passat 3BG front nose surface equation (matches build_exterior_details.py)."""
    u = min(abs(x) / 0.84, 1.0)
    y_plan = 2.3365 - 0.258 * (u ** 2.08)
    if z < 0.43:
        t = (0.43 - z) / 0.27
        y_prof = -0.062 * (t ** 1.60)
    else:
        t = (z - 0.43) / 0.28
        y_prof = -0.078 * (t ** 1.32)
    return y_plan + y_prof


# ---------------------------------------------------------------------------
# Material & Image Helpers
# ---------------------------------------------------------------------------

def load_packed_image(filename, colorspace="sRGB"):
    """Load an image from TEX_DIR, configure colorspace, and pack into the .blend."""
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing texture file: {path}")
    img = bpy.data.images.load(path, check_existing=False)
    img.name = filename
    img.colorspace_settings.name = colorspace
    img.pack()
    return img


def make_pbr_material(name, base_color=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.4,
                      coat=0.0, coat_rough=0.04, specular=0.5, alpha=1.0, ior=1.48,
                      emission=(0.0, 0.0, 0.0, 1.0), emission_strength=0.0,
                      base_tex=None, mr_tex=None, emis_tex=None, bump_tex=None,
                      bump_strength=0.18, use_tex_alpha=False, double_sided=False):
    """Create a glTF-2.0 and EEVEE compatible Principled BSDF material."""
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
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

    if base_tex is not None:
        img = load_packed_image(base_tex, "sRGB")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = "CLIP" if use_tex_alpha else "EXTEND"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if use_tex_alpha:
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if emission_strength > 0.0 and emis_tex is None:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])

    if mr_tex is not None:
        # Official Blender -> glTF 2.0 metallicRoughnessTexture pattern (G=Roughness, B=Metallic)
        img_mr = load_packed_image(mr_tex, "Non-Color")
        tex_mr = nt.nodes.new("ShaderNodeTexImage")
        tex_mr.image = img_mr
        tex_mr.extension = "EXTEND"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex_mr.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    if emis_tex is not None:
        img_em = load_packed_image(emis_tex, "sRGB")
        tex_em = nt.nodes.new("ShaderNodeTexImage")
        tex_em.image = img_em
        tex_em.extension = "EXTEND"
        nt.links.new(tex_em.outputs["Color"], bsdf.inputs["Emission Color"])

    if bump_tex is not None:
        img_b = load_packed_image(bump_tex, "Non-Color")
        tex_b = nt.nodes.new("ShaderNodeTexImage")
        tex_b.image = img_b
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(tex_b.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if use_tex_alpha or alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = (not double_sided) and use_tex_alpha

    return mat


# ---------------------------------------------------------------------------
# Step 1: Cleanup Studio, Driving School Sign, and DriveSim Decals
# ---------------------------------------------------------------------------

def strip_studio_and_driving_school():
    """Remove all studio cameras/lights/floor and donor Driving School / DriveSim parts."""
    # 1. Remove studio collection and any stray cameras/lights/floors
    studio_col = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if studio_col is not None:
        for obj in list(studio_col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(studio_col)

    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT") or obj.name in ("Studio_Floor", "Audit_Floor"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Clear studio world so clean vehicle blend carries no studio environment
    bpy.context.scene.world = None
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)

    # 2. Remove Driving School roof sign, DriveSim decals, and donor civilian roof antenna
    remove_exact = {
        "Roof_DrivingSchool_Mount_L",
        "Roof_DrivingSchool_Mount_R",
        "Roof_DrivingSchool_Clamp_L",
        "Roof_DrivingSchool_Clamp_R",
        "Roof_DrivingSchool_BaseRail",
        "Roof_DrivingSchool_Housing",
        "Roof_DrivingSchool_Face_Front",
        "Roof_DrivingSchool_Face_Rear",
        "Hood_Decal_DriveSim",
        "Door_FL_Decal_DriveSim",
        "Door_FR_Decal_DriveSim",
        "Rear_Bumper_Decal_DriveSim",
        "Roof_Antenna_Base",
        "Roof_Antenna_Whip",
    }
    removed = []
    for name in sorted(remove_exact):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
            removed.append(name)

    # Purge obsolete donor materials and images
    for mname in ("decal_drivesim", "roof_sign_driving_school", "roof_sign_frame_blue", "StudioFloorMat"):
        m = bpy.data.materials.get(mname)
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)
    for iname in ("drivesim_decal.png", "driving_school_sign.png"):
        im = bpy.data.images.get(iname)
        if im is not None and im.users == 0:
            bpy.data.images.remove(im)

    print(f"[cleanup] Removed studio setup + {len(removed)} donor driving-school/antenna objects.")


# ---------------------------------------------------------------------------
# Step 2: Repaint Body to Authentic German Polizei Silber-Blau + Plates
# ---------------------------------------------------------------------------

def assign_side_world_uv(obj):
    """Project world-space (Y, Z) onto UVMap matching `polizei_side_base.png`."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers.active
    mw = obj.matrix_world
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            wco = mw @ me.vertices[vi].co
            u = (wco.y - SIDE_Y_MIN) / (SIDE_Y_MAX - SIDE_Y_MIN)
            v = (wco.z - SIDE_Z_MIN) / (SIDE_Z_MAX - SIDE_Z_MIN)
            uv_layer.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))


def assign_bumper_uv(obj, is_front=True):
    """Project perimeter angle (left corner -> center -> right corner) and world Z onto UVMap."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers.active
    mw = obj.matrix_world
    # Pivot center inside car behind bumper so atan2 sweeps monotonically from left to right corner
    y_center = 1.55 if is_front else -1.55
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            wco = mw @ me.vertices[vi].co
            dy = (wco.y - y_center) if is_front else (y_center - wco.y)
            ang = math.atan2(wco.x, max(dy, 0.01))  # -pi/2 (left) .. 0 (center) .. +pi/2 (right)
            u = 0.5 + ang / math.pi
            v = (wco.z - SIDE_Z_MIN) / (SIDE_Z_MAX - SIDE_Z_MIN)
            uv_layer.data[li].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))


def upgrade_paint_and_livery():
    """Upgrade body materials, livery panels, license plates, and conformal POLIZEI decals."""
    # 1. Convert donor Candy White -> Metallic Reflex Silver (#C4C9CE)
    silver_lin = srgb_hex_to_linear("#C4C9CE")
    blue_lin = srgb_hex_to_linear("#1B4E9B")

    mat_white = bpy.data.materials.get("paint_candy_white")
    if mat_white is not None:
        mat_white.name = "paint_reflex_silver"
        bsdf = mat_white.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = silver_lin
        bsdf.inputs["Metallic"].default_value = 0.78
        bsdf.inputs["Roughness"].default_value = 0.20
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.03
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.55

    mat_inner = bpy.data.materials.get("paint_white_inner")
    if mat_inner is not None:
        mat_inner.name = "paint_silver_inner"
        bsdf = mat_inner.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.48, 0.51, 0.54, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.60
        bsdf.inputs["Roughness"].default_value = 0.34
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.30

    # 2. Signal-Blue (#1B4E9B) automotive livery paint
    mat_blue = make_pbr_material(
        "paint_polizei_blue",
        base_color=blue_lin,
        metallic=0.16,
        roughness=0.16,
        coat=1.0,
        coat_rough=0.03,
        specular=0.55,
    )

    # 3. Side & bumper multi-zone livery materials (Reflex Silver + Signal Blue + Neon-Yellow)
    mat_side = make_pbr_material(
        "paint_polizei_side_livery",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.5,
        roughness=0.2,
        coat=1.0,
        coat_rough=0.03,
        specular=0.55,
        emission_strength=0.22,
        base_tex="polizei_side_base.png",
        mr_tex="polizei_side_mr.png",
        emis_tex="polizei_side_emis.png",
    )
    mat_fbumper = make_pbr_material(
        "paint_polizei_front_bumper",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.5,
        roughness=0.2,
        coat=1.0,
        coat_rough=0.03,
        specular=0.55,
        emission_strength=0.22,
        base_tex="polizei_front_bumper_base.png",
        mr_tex="polizei_front_bumper_mr.png",
        emis_tex="polizei_front_bumper_emis.png",
    )
    mat_rbumper = make_pbr_material(
        "paint_polizei_rear_bumper",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.5,
        roughness=0.2,
        coat=1.0,
        coat_rough=0.03,
        specular=0.55,
        emission_strength=0.22,
        base_tex="polizei_rear_bumper_base.png",
        mr_tex="polizei_rear_bumper_mr.png",
        emis_tex="polizei_rear_bumper_emis.png",
    )

    # Apply UV-mapped side livery to fenders, all four doors, rear quarters, and fuel flap
    # Keep inward-facing engine-bay / jamb flanges in clean factory silver (`paint_silver_inner`)
    mat_silver_in = bpy.data.materials.get("paint_silver_inner")
    side_targets = [
        ("Fender_Front_L", -1), ("Fender_Front_R", 1),
        ("Door_FL_Outer_Skin", -1), ("Door_FR_Outer_Skin", 1),
        ("Door_RL_Outer_Skin", -1), ("Door_RR_Outer_Skin", 1),
        ("Rear_Quarter_L", -1), ("Rear_Quarter_R", 1),
        ("Fuel_Filler_Flap_R", 1),
    ]
    for name, side_sign in side_targets:
        obj = bpy.data.objects.get(name)
        if obj is not None:
            assign_side_world_uv(obj)
            obj.data.materials.clear()
            obj.data.materials.append(mat_side)
            if mat_silver_in is not None and name.startswith("Fender_Front_"):
                obj.data.materials.append(mat_silver_in)
                mw3 = obj.matrix_world.to_3x3()
                for poly in obj.data.polygons:
                    wn = (mw3 @ poly.normal).normalized()
                    # Faces turned inward toward the engine bay or upward under the hood edge get silver inner paint
                    if wn.x * side_sign < 0.25:
                        poly.material_index = 1

    # Apply UV-mapped bumper liveries
    fb = bpy.data.objects.get("Front_Bumper_White")
    if fb is not None:
        assign_bumper_uv(fb, is_front=True)
        fb.data.materials.clear()
        fb.data.materials.append(mat_fbumper)

    rb = bpy.data.objects.get("Rear_Bumper_White")
    if rb is not None:
        assign_bumper_uv(rb, is_front=False)
        rb.data.materials.clear()
        rb.data.materials.append(mat_rbumper)

    # Assign solid Signal-Blue wrap to hood, trunk lid, bumper bridges, and rub strips
    blue_targets = [
        "Hood_Outer_Skin",
        "Trunk_Lid_Outer_Skin",
        "Trunk_License_LightBar",
        "Front_Bumper_Bridge_L",
        "Front_Bumper_Bridge_R",
        "Front_Headlight_WasherCap_L",
        "Front_Headlight_WasherCap_R",
        "Front_Bumper_RubStrip_L",
        "Front_Bumper_RubStrip_R",
        "Rear_Bumper_RubStrip",
        "Door_FL_RubStrip",
        "Door_FR_RubStrip",
        "Door_RL_RubStrip",
        "Door_RR_RubStrip",
    ]
    for name in blue_targets:
        obj = bpy.data.objects.get(name)
        if obj is not None:
            obj.data.materials.clear()
            obj.data.materials.append(mat_blue)

    # 4. Upgrade German license plates (WI-31428) and Kennzeichenhalter frame strip (HE 110)
    mat_plate = make_pbr_material(
        "license_plate_polizei",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.20,
        roughness=0.26,
        coat=0.35,
        coat_rough=0.12,
        base_tex="polizei_plate_de.png",
        bump_tex="polizei_plate_de_bump.png",
        bump_strength=0.28,
    )
    mat_holder = make_pbr_material(
        "plate_holder_polizei",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.0,
        roughness=0.45,
        base_tex="polizei_plate_holder.png",
    )
    for pname in ("Front_License_Plate", "Rear_License_Plate"):
        obj = bpy.data.objects.get(pname)
        if obj is not None:
            obj.data.materials.clear()
            obj.data.materials.append(mat_plate)
    for hname in ("Front_PlateHolder_Text", "Rear_PlateHolder_Text"):
        obj = bpy.data.objects.get(hname)
        if obj is not None:
            obj.data.materials.clear()
            obj.data.materials.append(mat_holder)

    # Purge replaced donor license plate materials/images
    for old_m in ("license_plate", "plate_holder_drivesim"):
        m = bpy.data.materials.get(old_m)
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)
    for old_i in ("license_plate_de.png", "license_plate_de_bump.png", "plate_holder_drivesim.png"):
        im = bpy.data.images.get(old_i)
        if im is not None and im.users == 0:
            bpy.data.images.remove(im)

    # 5. Build BVH-snapped conformal POLIZEI decals (exact ~1.8 mm clearance from evaluated Subsurf skin)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    col_clos = get_or_create_collection("02_Closures_Openable")

    mat_dec_hood = make_pbr_material(
        "decal_polizei_hood",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.02,
        roughness=0.28,
        coat=0.25,
        coat_rough=0.10,
        base_tex="polizei_decal_hood.png",
        use_tex_alpha=True,
    )
    mat_dec_door = make_pbr_material(
        "decal_polizei_door",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.02,
        roughness=0.28,
        coat=0.25,
        coat_rough=0.10,
        base_tex="polizei_decal_door.png",
        use_tex_alpha=True,
    )
    mat_dec_trunk = make_pbr_material(
        "decal_polizei_trunk",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.02,
        roughness=0.28,
        coat=0.25,
        coat_rough=0.10,
        base_tex="polizei_decal_trunk.png",
        use_tex_alpha=True,
    )

    decal_offset = 0.0018  # 1.8 mm off evaluated surface -> zero z-fighting, well under 5 mm audit limit

    def snap_pt(bvh, seed_world, ray_dir, fallback_norm):
        """Raycast onto host mesh along ray_dir; fall back to closest point, then offset along outward normal."""
        loc, norm, _, _ = bvh.ray_cast(seed_world - ray_dir * 0.15, ray_dir, 0.40)
        if loc is None:
            loc, norm, _, _ = bvh.find_nearest(seed_world)
        if norm.dot(fallback_norm) < 0.0:
            norm = -norm
        return loc + norm.normalized() * decal_offset

    # 5a. Hood POLIZEI decal (parented to Hood_Pivot; viewed from +Y looking -Y: u=0 is +X, v=0 is front Y=2.19)
    bvh_hood = build_world_bvh(["Hood_Outer_Skin"], deps)
    hood_piv = bpy.data.objects["Hood_Pivot"]
    mw_hood_inv = hood_piv.matrix_world.inverted()
    nu, nv = 24, 10
    u_vals = [i / (nu - 1) for i in range(nu)]
    v_vals = [j / (nv - 1) for j in range(nv)]
    g_hood = []
    for v in v_vals:
        yy = 2.185 - v * (2.185 - 1.945)
        row = []
        for u in u_vals:
            xx = 0.36 - u * 0.72
            wpt = snap_pt(bvh_hood, Vector((xx, yy, 0.80)), Vector((0.0, 0.0, -1.0)), Vector((0.0, 0.0, 1.0)))
            row.append(mw_hood_inv @ wpt)
        g_hood.append(row)
    make_uv_quad_grid("Hood_Decal_Polizei", g_hood, u_vals, v_vals, mat_dec_hood, col_clos, parent=hood_piv)

    # 5b. Left & Right Front Door POLIZEI decals (parented to Door_FL_Pivot & Door_FR_Pivot)
    for side, dname, piv_name, skin_name in [
        (-1, "Door_FL_Decal_Polizei", "Door_FL_Pivot", "Door_FL_Outer_Skin"),
        ( 1, "Door_FR_Decal_Polizei", "Door_FR_Pivot", "Door_FR_Outer_Skin"),
    ]:
        bvh_door = build_world_bvh([skin_name], deps)
        dpiv = bpy.data.objects[piv_name]
        mw_d_inv = dpiv.matrix_world.inverted()
        g_door = []
        for v in v_vals:
            zz = 0.515 + v * (0.710 - 0.515)
            row = []
            for u in u_vals:
                # Left side (-X): viewer looks toward +X -> left is +Y (0.76), right is -Y (0.00)
                # Right side (+X): viewer looks toward -X -> left is -Y (0.00), right is +Y (0.76)
                yy = (0.76 - u * 0.76) if side < 0 else (0.00 + u * 0.76)
                ray_d = Vector((-side, 0.0, 0.0))
                out_n = Vector((side, 0.0, 0.0))
                wpt = snap_pt(bvh_door, Vector((side * 0.88, yy, zz)), ray_d, out_n)
                row.append(mw_d_inv @ wpt)
            g_door.append(row)
        make_uv_quad_grid(dname, g_door, u_vals, v_vals, mat_dec_door, col_clos, parent=dpiv)

    # 5c. Trunk Lid POLIZEI decal (parented to Trunk_Lid_Pivot; clean top rear deck Y=-2.18..-1.96)
    # Viewed from behind (-Y looking +Y): left is -X (u=0), right is +X (u=1), bottom is rear (-2.18, v=0)
    bvh_trunk = build_world_bvh(["Trunk_Lid_Outer_Skin"], deps)
    tpiv = bpy.data.objects["Trunk_Lid_Pivot"]
    mw_t_inv = tpiv.matrix_world.inverted()
    g_trunk = []
    for v in v_vals:
        yy = -2.180 + v * (-1.955 - (-2.180))
        row = []
        for u in u_vals:
            xx = -0.36 + u * 0.72
            wpt = snap_pt(bvh_trunk, Vector((xx, yy, 0.96)), Vector((0.0, 0.0, -1.0)), Vector((0.0, 0.0, 1.0)))
            row.append(mw_t_inv @ wpt)
        g_trunk.append(row)
    make_uv_quad_grid("Trunk_Decal_Polizei", g_trunk, u_vals, v_vals, mat_dec_trunk, col_clos, parent=tpiv)

    print("[livery] Upgraded Reflex Silver / Signal Blue / Neon-Yellow livery, plates, and POLIZEI decals.")


# ---------------------------------------------------------------------------
# Step 3: Roof Hella RTK 6 Blue Lightbar (Parented to Empty `Lightbar`)
# ---------------------------------------------------------------------------

def build_hella_rtk6_lightbar(root, col_pol):
    """
    Build a detailed ~2000s German Hella RTK 6 lightbar mounted on the roof rails
    behind the sunroof (Y = -0.490) with zero floating parts:
    - Named Empty `Lightbar` parented to `root`
    - Contoured rubber roof mounting feet + rail clamps seated onto Roof_Rear_Panel & CantRails
    - Central roof cable pass-through grommet
    - Extruded anodized aluminum lower chassis, dividers, end caps, top rails, siren louver grille
    - Translucent glowing blue domes (`BlueBeacon_L`, `BlueBeacon_R`) with internal parabolic
      chrome reflectors and glowing xenon strobe tubes
    - Illuminated white center box with backlit front & rear `POLIZEI` panels
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_roof = build_world_bvh(
        ["Roof_Rear_Panel", "Body_CantRail_PillarA_L", "Body_CantRail_PillarA_R"], deps
    )

    def sample_roof_z(x, y):
        loc, _, _, _ = bvh_roof.ray_cast(Vector((x, y, 2.0)), Vector((0.0, 0.0, -1.0)), 1.0)
        if loc is not None:
            return loc.z
        loc, _, _, _ = bvh_roof.find_nearest(Vector((x, y, 1.43)))
        return loc.z

    y_bar = -0.525
    z_crown = sample_roof_z(0.0, y_bar)

    # Named Empty `Lightbar` positioned on roof centerline right beneath the bar
    lb_empty = bpy.data.objects.new("Lightbar", None)
    lb_empty.empty_display_type = "PLAIN_AXES"
    lb_empty.empty_display_size = 0.04
    lb_empty.location = (0.0, y_bar, z_crown)
    col_pol.objects.link(lb_empty)
    lb_empty.parent = root

    # Materials for the Hella RTK 6
    mat_rubber = bpy.data.materials.get("rubber_black") or make_pbr_material(
        "rubber_black", (0.028, 0.029, 0.031, 1.0), roughness=0.78
    )
    mat_black = bpy.data.materials.get("trim_black_matte") or make_pbr_material(
        "trim_black_matte", (0.042, 0.044, 0.048, 1.0), roughness=0.62
    )
    mat_alu = make_pbr_material(
        "rtk6_aluminum_frame",
        base_color=(0.74, 0.77, 0.80, 1.0),
        metallic=0.92,
        roughness=0.22,
        coat=0.25,
        coat_rough=0.10,
    )
    mat_chrome = bpy.data.materials.get("mirror_chrome") or make_pbr_material(
        "mirror_chrome", (0.98, 0.985, 0.99, 1.0), metallic=1.0, roughness=0.03
    )
    mat_white_housing = make_pbr_material(
        "rtk6_center_white_housing",
        base_color=(0.90, 0.92, 0.95, 1.0),
        metallic=0.04,
        roughness=0.18,
        coat=0.85,
        coat_rough=0.04,
        emission=(0.86, 0.92, 1.0, 1.0),
        emission_strength=0.20,
    )
    mat_panel_front = make_pbr_material(
        "rtk6_polizei_panel_front",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.0,
        roughness=0.44,
        coat=0.06,
        coat_rough=0.22,
        specular=0.25,
        base_tex="polizei_rtk6_front.png",
        emission_strength=0.32,
    )
    mat_panel_rear = make_pbr_material(
        "rtk6_polizei_panel_rear",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.0,
        roughness=0.44,
        coat=0.06,
        coat_rough=0.22,
        specular=0.25,
        base_tex="polizei_rtk6_rear.png",
        emission_strength=0.32,
    )
    # Required material names: BlueBeacon_L & BlueBeacon_R (rich Hella royal-cobalt translucent polycarbonate)
    mat_beacon_l = make_pbr_material(
        "BlueBeacon_L",
        base_color=(0.004, 0.055, 0.86, 1.0),
        metallic=0.0,
        roughness=0.04,
        coat=1.0,
        coat_rough=0.01,
        specular=0.95,
        ior=1.58,
        alpha=0.68,
        emission=(0.008, 0.11, 1.0, 1.0),
        emission_strength=1.65,
        double_sided=True,
    )
    mat_beacon_r = make_pbr_material(
        "BlueBeacon_R",
        base_color=(0.004, 0.055, 0.86, 1.0),
        metallic=0.0,
        roughness=0.04,
        coat=1.0,
        coat_rough=0.01,
        specular=0.95,
        ior=1.58,
        alpha=0.68,
        emission=(0.008, 0.11, 1.0, 1.0),
        emission_strength=1.65,
        double_sided=True,
    )
    mat_strobe_core = make_pbr_material(
        "rtk6_xenon_tube",
        base_color=(0.30, 0.65, 1.0, 1.0),
        metallic=0.0,
        roughness=0.08,
        emission=(0.14, 0.45, 1.0, 1.0),
        emission_strength=5.2,
    )

    # Local Z heights relative to `Lightbar` empty (which sits at z_crown)
    z_base_bot = 0.022      # Underside of aluminum extrusion clears roof crown by 22 mm
    z_base_top = 0.048      # Top of aluminum extrusion (26 mm tall extruded frame)
    z_dome_top = 0.128      # Top of Hella RTK 6 domes & center box (80 mm optical section)
    hw_total = 0.560        # 1.12 m overall lightbar width spanning roof rails
    hw_center = 0.246       # Center illuminated POLIZEI box: X in [-0.246, +0.246] (492 mm wide)

    # 1. Contoured Rubber Mounting Feet + Roof-Rail Gutter Clamps (left & right)
    for side, tag in [(-1, "L"), (1, "R")]:
        # Build conformal rubber mounting foot whose bottom face follows exact BVH roof surface
        x_in = side * 0.415
        x_out = side * 0.545
        if x_in > x_out:
            x_in, x_out = x_out, x_in
        y0, y1 = -0.098, 0.098
        nx_f, ny_f = 6, 8
        bm_f = bmesh.new()
        bot_grid = []
        top_grid = []
        for iy in range(ny_f):
            ly = y0 + (y1 - y0) * iy / (ny_f - 1)
            b_row = []
            t_row = []
            for ix in range(nx_f):
                lx = x_in + (x_out - x_in) * ix / (nx_f - 1)
                # Seat 2 mm into roof surface for airtight rubber pad compression (0.0 mm gap)
                lz_bot = (sample_roof_z(lx, y_bar + ly) - z_crown) - 0.002
                # Slight inward taper toward top where foot joins aluminum extrusion
                tx_c = (lx - 0.5 * (x_in + x_out))
                ty_c = ly
                b_row.append(bm_f.verts.new((lx, ly, lz_bot)))
                t_row.append(bm_f.verts.new((0.5 * (x_in + x_out) + tx_c * 0.88, ty_c * 0.90, z_base_bot + 0.005)))
            bot_grid.append(b_row)
            top_grid.append(t_row)

        # Bottom, top, and four perimeter side walls
        for iy in range(ny_f - 1):
            for ix in range(nx_f - 1):
                bm_f.faces.new((bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]))
                bm_f.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]))
        for ix in range(nx_f - 1):
            bm_f.faces.new((bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix]))
            bm_f.faces.new((bot_grid[-1][ix + 1], bot_grid[-1][ix], top_grid[-1][ix], top_grid[-1][ix + 1]))
        for iy in range(ny_f - 1):
            bm_f.faces.new((bot_grid[iy + 1][0], bot_grid[iy][0], top_grid[iy][0], top_grid[iy + 1][0]))
            bm_f.faces.new((bot_grid[iy][-1], bot_grid[iy + 1][-1], top_grid[iy + 1][-1], top_grid[iy][-1]))

        create_mesh_object(
            f"Lightbar_Foot_{tag}", bm_f, mat=mat_rubber, col=col_pol,
            parent=lb_empty, smooth=True, edge_split_deg=42.0,
        )

        # Black anodized steel roof-rail clamp bracket wrapping onto Body_CantRail_PillarA
        x_cl = side * 0.556
        lz_rail = (sample_roof_z(x_cl, y_bar) - z_crown) - 0.002
        h_cl = (z_base_bot + 0.012) - lz_rail
        make_box(
            f"Lightbar_RailClamp_{tag}",
            size=(0.032, 0.140, h_cl),
            location=(x_cl - side * 0.004, 0.0, lz_rail + h_cl * 0.5),
            bevel=0.004, mat=mat_black, col=col_pol, parent=lb_empty,
        )
        # Stainless clamp bolts (fore & aft)
        for by, btag in [(-0.045, "R"), (0.045, "F")]:
            make_cylinder(
                f"Lightbar_ClampBolt_{tag}_{btag}",
                radius=0.0045, depth=0.014, segments=12, axis="X",
                location=(x_cl + side * 0.009, by, lz_rail + h_cl * 0.58),
                mat=mat_chrome, col=col_pol, parent=lb_empty,
            )

    # Central roof wiring pass-through rubber grommet connecting bar underside solidly to roof
    make_cylinder(
        "Lightbar_CableGrommet",
        radius=0.018, depth=z_base_bot + 0.008, segments=20, axis="Z",
        location=(0.0, -0.02, (z_base_bot + 0.004) * 0.5 - 0.003),
        mat=mat_rubber, col=col_pol, parent=lb_empty, r_top=0.014,
    )

    # 2. Extruded Anodized Aluminum Lower Chassis Frame (sleek Hella RTK 6 aerodynamic profile)
    def build_profile_extrusion(name, x_stations, profile_yz, mat, taper_ends=True):
        """Extrude a closed (y, z) cross-section across X stations with optional beveled end caps."""
        bm = bmesh.new()
        rings = []
        n_s = len(x_stations)
        n_p = len(profile_yz)
        z_mid = 0.5 * (min(p[1] for p in profile_yz) + max(p[1] for p in profile_yz))
        for idx, xx in enumerate(x_stations):
            if taper_ends and idx in (0, n_s - 1):
                sy, sz = 0.86, 0.88
            elif taper_ends and idx in (1, n_s - 2):
                sy, sz = 0.96, 0.97
            else:
                sy, sz = 1.0, 1.0
            ring = [
                bm.verts.new((xx, py * sy, z_mid + (pz - z_mid) * sz))
                for (py, pz) in profile_yz
            ]
            rings.append(ring)
        for ix in range(n_s - 1):
            for j in range(n_p):
                j2 = (j + 1) % n_p
                bm.faces.new((rings[ix][j], rings[ix + 1][j], rings[ix + 1][j2], rings[ix][j2]))
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[-1]))
        return create_mesh_object(name, bm, mat=mat, col=col_pol, parent=lb_empty, smooth=True, edge_split_deg=40.0)

    # Aluminum lower tray cross-section (Y, Z): aerodynamic chamfered skirt, 214 mm deep
    tray_prof = [
        (-0.104, z_base_bot),
        ( 0.104, z_base_bot),
        ( 0.110, z_base_bot + 0.008),
        ( 0.108, z_base_top),
        (-0.108, z_base_top),
        (-0.110, z_base_bot + 0.008),
    ]
    x_tray = [-hw_total, -hw_total + 0.012, -hw_total + 0.030, hw_total - 0.030, hw_total - 0.012, hw_total]
    build_profile_extrusion("Lightbar_Aluminum_Chassis", x_tray, tray_prof, mat_alu, taper_ends=True)

    # Dark neoprene weather seal gasket strip running full length between aluminum tray and domes
    seal_prof = [
        (-0.106, z_base_top - 0.002),
        ( 0.106, z_base_top - 0.002),
        ( 0.104, z_base_top + 0.005),
        (-0.104, z_base_top + 0.005),
    ]
    x_seal = [-hw_total + 0.012, hw_total - 0.012]
    build_profile_extrusion("Lightbar_BaseGasket", x_seal, seal_prof, mat_rubber, taper_ends=False)

    # 3. Optical Section Profile shared seamlessly by Left Dome, Center POLIZEI Box, and Right Dome
    # Classic Hella RTK 6 low-profile wedge/dome contour
    z_opt_bot = z_base_top + 0.002
    opt_prof = [
        (-0.103, z_opt_bot),
        ( 0.103, z_opt_bot),
        ( 0.098, z_opt_bot + 0.022),
        ( 0.088, z_dome_top - 0.016),
        ( 0.072, z_dome_top - 0.003),
        ( 0.045, z_dome_top),
        (-0.045, z_dome_top),
        (-0.072, z_dome_top - 0.003),
        (-0.088, z_dome_top - 0.016),
        (-0.098, z_opt_bot + 0.022),
    ]

    # 3a. Left & Right Translucent Glowing Blue Polycarbonate Domes (BlueBeacon_L, BlueBeacon_R)
    for side, tag, mat_dome in [(-1, "L", mat_beacon_l), (1, "R", mat_beacon_r)]:
        x_in = side * (hw_center + 0.004)
        x_out = side * hw_total
        # Build smooth rounded outer-cap station sequence
        if side < 0:
            xs_d = [x_out, x_out + 0.008, x_out + 0.022, x_out + 0.042, x_in]
            # Taper only the outer end (indices 0, 1, 2), keep inner seam crisp flush with divider
            scales = [(0.74, 0.78), (0.90, 0.92), (0.97, 0.98), (1.0, 1.0), (1.0, 1.0)]
        else:
            xs_d = [x_in, x_out - 0.042, x_out - 0.022, x_out - 0.008, x_out]
            scales = [(1.0, 1.0), (1.0, 1.0), (0.97, 0.98), (0.90, 0.92), (0.74, 0.78)]

        bm_d = bmesh.new()
        rings_d = []
        z_m = 0.5 * (z_opt_bot + z_dome_top)
        for xx, (sy, sz) in zip(xs_d, scales):
            ring = [
                bm_d.verts.new((xx, py * sy, z_m + (pz - z_m) * sz))
                for (py, pz) in opt_prof
            ]
            rings_d.append(ring)
        n_p = len(opt_prof)
        for ix in range(len(rings_d) - 1):
            for j in range(n_p):
                j2 = (j + 1) % n_p
                bm_d.faces.new((rings_d[ix][j], rings_d[ix + 1][j], rings_d[ix + 1][j2], rings_d[ix][j2]))
        bm_d.faces.new(tuple(reversed(rings_d[0])))
        bm_d.faces.new(tuple(rings_d[-1]))
        create_mesh_object(
            f"Lightbar_Dome_{tag}", bm_d, mat=mat_dome, col=col_pol,
            parent=lb_empty, smooth=True, edge_split_deg=55.0,
        )

        # Internal Hella rotating mirror / double-flash xenon beacon module visible inside each dome
        x_mod = side * 0.400
        # Black aluminum motor/strobe deck seated squarely on top of aluminum extrusion
        make_cylinder(
            f"Lightbar_ModuleBase_{tag}",
            radius=0.056, depth=0.016, segments=24, axis="Z",
            location=(x_mod, 0.0, z_base_top + 0.008),
            mat=mat_black, col=col_pol, parent=lb_empty,
        )
        # Parabolic mirror-chrome rotating reflector cup (slightly angled for realistic glint)
        bm_ref = bmesh.new()
        n_ang = 20
        n_r = 6
        ref_rings = []
        for ir in range(n_r):
            tr = ir / (n_r - 1)
            rr = 0.012 + 0.032 * tr
            dy_p = -0.022 * (1.0 - tr ** 1.7)
            ring = []
            for k in range(n_ang):
                a = 2.0 * math.pi * k / n_ang
                ring.append(bm_ref.verts.new((rr * math.cos(a), dy_p, rr * math.sin(a))))
            ref_rings.append(ring)
        for ir in range(n_r - 1):
            for k in range(n_ang):
                k2 = (k + 1) % n_ang
                bm_ref.faces.new((ref_rings[ir][k], ref_rings[ir][k2], ref_rings[ir + 1][k2], ref_rings[ir + 1][k]))
        create_mesh_object(
            f"Lightbar_Reflector_{tag}", bm_ref, mat=mat_chrome, col=col_pol,
            parent=lb_empty, smooth=True, edge_split_deg=None,
            location=(x_mod, 0.004, z_base_top + 0.044),
            rotation=(0.0, 0.0, side * 0.35),
        )
        # Glowing vertical xenon flash bulb inside reflector
        make_cylinder(
            f"Lightbar_Bulb_{tag}",
            radius=0.009, depth=0.044, segments=16, axis="Z",
            location=(x_mod, 0.0, z_base_top + 0.038),
            mat=mat_strobe_core, col=col_pol, parent=lb_empty,
        )
        # Secondary outer corner LED/mirror module seated squarely on aluminum chassis (0.0 mm gap)
        make_box(
            f"Lightbar_CornerOptic_{tag}",
            size=(0.022, 0.072, 0.046),
            location=(side * 0.500, 0.0, z_base_top + 0.023),
            bevel=0.003, mat=mat_chrome, col=col_pol, parent=lb_empty,
        )

        # Anodized aluminum divider collar separating blue dome from white center box
        x_div = side * hw_center
        div_prof = [(py * 1.02, pz + (0.002 if pz > z_opt_bot + 0.04 else -0.001)) for (py, pz) in opt_prof]
        build_profile_extrusion(
            f"Lightbar_Divider_{tag}", [x_div - 0.009, x_div + 0.009], div_prof, mat_alu, taper_ends=False
        )

    # 3b. White Illuminated Center Box with Front & Rear `POLIZEI` Panels
    x_ctr = [-hw_center, hw_center]
    build_profile_extrusion("Lightbar_CenterBox_Body", x_ctr, opt_prof, mat_white_housing, taper_ends=False)

    # Brushed aluminum top crown cap & Martinshorn acoustic speaker grille on center box roof
    make_box(
        "Lightbar_TopCap_Center",
        size=(hw_center * 2.0 - 0.010, 0.106, 0.008),
        location=(0.0, 0.0, z_dome_top + 0.002),
        bevel=0.002, mat=mat_alu, col=col_pol, parent=lb_empty,
    )
    for i_rib in range(5):
        ry = -0.032 + i_rib * 0.016
        make_box(
            f"Lightbar_SirenGrille_{i_rib + 1}",
            size=(0.170, 0.006, 0.005),
            location=(0.0, ry, z_dome_top + 0.006),
            bevel=0.001, mat=mat_black, col=col_pol, parent=lb_empty,
        )

    # Front (+Y) & Rear (-Y) backlit `POLIZEI` text panels flush on center box sloped face (+1.5 mm)
    # Center box face runs smoothly from (y=0.098, z=z_opt_bot+0.022) to (y=0.088, z=z_dome_top-0.016)
    hw_txt = hw_center - 0.020
    z_p0 = z_opt_bot + 0.012
    z_p1 = z_dome_top - 0.016
    y_p0 = 0.1018
    y_p1 = 0.0895

    # Front panel (+Y): viewer at +Y looking -Y -> left is +X (u=0), right is -X (u=1)
    # dP/du=(-1,0,0), dP/dv=(0,0,+1) -> cross=(0,+1,0) strictly forward (+Y)
    g_front = [
        [Vector(( hw_txt, y_p0, z_p0)), Vector((-hw_txt, y_p0, z_p0))],
        [Vector(( hw_txt, y_p1, z_p1)), Vector((-hw_txt, y_p1, z_p1))],
    ]
    make_uv_quad_grid(
        "Lightbar_CenterPanel_Front", g_front, [0.0, 1.0], [0.0, 1.0],
        mat_panel_front, col_pol, parent=lb_empty, flip_normal=False,
    )

    # Rear panel (-Y): viewer at -Y looking +Y -> left is -X (u=0), right is +X (u=1)
    # dP/du=(+1,0,0), dP/dv=(0,0,+1) -> cross=(0,-1,0) strictly backward (-Y)
    g_rear = [
        [Vector((-hw_txt, -y_p0, z_p0)), Vector(( hw_txt, -y_p0, z_p0))],
        [Vector((-hw_txt, -y_p1, z_p1)), Vector(( hw_txt, -y_p1, z_p1))],
    ]
    make_uv_quad_grid(
        "Lightbar_CenterPanel_Rear", g_rear, [0.0, 1.0], [0.0, 1.0],
        mat_panel_rear, col_pol, parent=lb_empty, flip_normal=False,
    )

    print(f"[lightbar] Built Hella RTK 6 lightbar on Empty `Lightbar` at Y={y_bar:.3f}, Z_crown={z_crown:.4f}.")
    return lb_empty


# ---------------------------------------------------------------------------
# Step 4: Twin Blue Front Grille Flashers (`GrilleFlash_L`, `GrilleFlash_R`)
# ---------------------------------------------------------------------------

def build_front_grille_flashers(root, col_pol):
    """
    Mount twin blue LED/halogen Hella BSX-style front grille flashers (`GrilleFlash_L`, `GrilleFlash_R`)
    cleanly inside the radiator grille slats on left and right of the VW emblem.
    """
    mat_black = bpy.data.materials.get("trim_black_matte")
    mat_chrome = bpy.data.materials.get("mirror_chrome")

    mat_gf_l = make_pbr_material(
        "GrilleFlash_L",
        base_color=(0.005, 0.065, 0.90, 1.0),
        metallic=0.0,
        roughness=0.045,
        coat=1.0,
        coat_rough=0.01,
        specular=0.95,
        alpha=0.76,
        emission=(0.010, 0.14, 1.0, 1.0),
        emission_strength=1.9,
    )
    mat_gf_r = make_pbr_material(
        "GrilleFlash_R",
        base_color=(0.005, 0.065, 0.90, 1.0),
        metallic=0.0,
        roughness=0.045,
        coat=1.0,
        coat_rough=0.01,
        specular=0.95,
        alpha=0.76,
        emission=(0.010, 0.14, 1.0, 1.0),
        emission_strength=1.9,
    )

    # Slat 2 is at Z=0.575..0.586, Slat 3 is at Z=0.607..0.618 -> center gap at Z=0.5965
    z_gf = 0.5965
    for side, tag, mat_gf in [(-1, "L", mat_gf_l), (1, "R", mat_gf_r)]:
        x_gf = side * 0.188
        y_front = eval_front_face_y(x_gf, z_gf)
        # Compute local yaw matching the curved front grille contour
        dy_dx = (eval_front_face_y(x_gf + 0.03, z_gf) - eval_front_face_y(x_gf - 0.03, z_gf)) / 0.06
        yaw = math.atan2(dy_dx, 1.0)
        # Pitch matching vertical grille rake
        dy_dz = (eval_front_face_y(x_gf, z_gf + 0.02) - eval_front_face_y(x_gf, z_gf - 0.02)) / 0.04
        pitch = -math.atan2(dy_dz, 1.0)
        rot = (pitch, 0.0, yaw)

        # Black anodized flasher housing spanning deeply from Grille_Backing_Black to front slat plane
        # Depth 50 mm guarantees solid mechanical seating into Grille_Backing_Black & slats 2/3
        make_box(
            f"GrilleFlash_Housing_{tag}",
            size=(0.096, 0.050, 0.027),
            location=(x_gf, y_front - 0.024, z_gf),
            rotation=rot, bevel=0.0025,
            mat=mat_black, col=col_pol, parent=root,
        )
        # Upper & lower mounting tabs clamping directly onto Grille_Slat_Black_2 and Grille_Slat_Black_3
        make_box(
            f"GrilleFlash_Bracket_{tag}",
            size=(0.078, 0.034, 0.038),
            location=(x_gf, y_front - 0.028, z_gf),
            rotation=rot, bevel=0.0015,
            mat=mat_black, col=col_pol, parent=root,
        )
        # Internal chrome 3-cell LED/halogen micro-optic reflector bar inside housing
        make_box(
            f"GrilleFlash_Optics_{tag}",
            size=(0.082, 0.008, 0.017),
            location=(x_gf, y_front - 0.003, z_gf),
            rotation=rot, bevel=0.001,
            mat=mat_chrome, col=col_pol, parent=root,
        )
        # Glowing blue front lens named `GrilleFlash_L` / `GrilleFlash_R`
        make_box(
            f"GrilleFlash_{tag}",
            size=(0.088, 0.008, 0.021),
            location=(x_gf, y_front + 0.0015, z_gf),
            rotation=rot, bevel=0.002,
            mat=mat_gf, col=col_pol, parent=root,
        )

    print("[grille] Built twin blue front grille flashers (`GrilleFlash_L`, `GrilleFlash_R`).")


# ---------------------------------------------------------------------------
# Step 5: Roof Police BOS-Funk Radio Whip Antenna Behind the Lightbar
# ---------------------------------------------------------------------------

def build_police_roof_antenna(root, col_pol):
    """Build an authentic German BOS-Funk roof whip antenna behind the lightbar."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_roof = build_world_bvh(["Roof_Rear_Panel"], deps)

    y_ant = -0.780
    loc, norm, _, _ = bvh_roof.ray_cast(Vector((0.0, y_ant, 2.0)), Vector((0.0, 0.0, -1.0)), 1.0)
    z_roof = loc.z if loc is not None else 1.4158

    mat_rubber = bpy.data.materials.get("rubber_black")
    mat_black = bpy.data.materials.get("trim_black_matte")
    mat_steel = bpy.data.materials.get("forged_steel") or make_pbr_material(
        "forged_steel", (0.24, 0.25, 0.27, 1.0), metallic=0.90, roughness=0.32
    )

    # 1. Contoured EPDM rubber roof gasket & heavy-duty BOS antenna pod seated 2 mm into roof
    make_box(
        "Police_Antenna_Base",
        size=(0.044, 0.078, 0.024),
        location=(0.0, y_ant, z_roof + 0.009),
        rotation=(-0.10, 0.0, 0.0),
        bevel=0.008, mat=mat_rubber, col=col_pol, parent=root,
    )
    # 2. Spring-loaded barrel loading coil sitting solidly inside the base pod
    make_cylinder(
        "Police_Antenna_Coil",
        radius=0.0095, depth=0.044, segments=18, axis="Z",
        location=(0.0, y_ant - 0.005, z_roof + 0.036),
        rotation=(-0.22, 0.0, 0.0),
        mat=mat_steel, col=col_pol, parent=root, r_top=0.0072,
    )
    # 3. Slender tapered 4m-Band BOS whip rod rising from the loading coil
    p0 = Vector((0.0, y_ant - 0.010, z_roof + 0.054))
    p1 = Vector((0.0, y_ant - 0.052, z_roof + 0.260))
    p2 = Vector((0.0, y_ant - 0.105, z_roof + 0.465))
    make_tube_along_points(
        "Police_Antenna_Whip", [p0, p1, p2],
        radius_start=0.0028, radius_end=0.0012, segments=10,
        mat=mat_black, col=col_pol, parent=root, cap_ends=True,
    )
    # Protective safety ball tip at top of whip
    bm_tip = bmesh.new()
    bmesh.ops.create_uvsphere(bm_tip, u_segments=12, v_segments=8, radius=0.0032)
    create_mesh_object("Police_Antenna_Tip", bm_tip, mat=mat_black, col=col_pol, parent=root, location=p2)

    print(f"[antenna] Built BOS-Funk police whip antenna at Y={y_ant:.3f}, Z_roof={z_roof:.4f}.")


# ---------------------------------------------------------------------------
# Step 6: Interior Police Dashboard Control Panel & BOS Radio Handset
# ---------------------------------------------------------------------------

def build_interior_police_equipment(root, col_pol):
    """
    Build authentic interior German Polizei equipment mounted cleanly onto the
    dashboard and center console (zero floating parts):
    - Dashboard Hella RTK 6 / BOS-Funk Aufsatzkonsole pod above center air vents
    - Center-console BOS radio transceiver base unit ahead of the gear shifter
    - Passenger-side center-stack bracket, cradle, BOS handset with PTT button,
      and 3D helical spiral cord connecting handset directly into the base unit
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    bvh_dash = build_world_bvh(["Interior_Dashboard_Sculpted"], deps)
    bvh_sh = build_world_bvh(["Interior_Shifter_WoodSurround"], deps)

    def sample_dash_z(x, y):
        loc, _, _, _ = bvh_dash.ray_cast(Vector((x, y, 1.25)), Vector((0.0, 0.0, -1.0)), 0.8)
        return loc.z if loc is not None else 0.876

    mat_black = bpy.data.materials.get("trim_black_matte")
    mat_dash = bpy.data.materials.get("interior_dash_top")
    mat_rubber = bpy.data.materials.get("rubber_black")
    mat_red = bpy.data.materials.get("badge_red")
    mat_chrome = bpy.data.materials.get("chrome")
    mat_panel = make_pbr_material(
        "polizei_control_panel_mat",
        base_color=(1.0, 1.0, 1.0, 1.0),
        metallic=0.0,
        roughness=0.26,
        coat=0.35,
        coat_rough=0.10,
        base_tex="polizei_control_panel.png",
        emission_strength=0.65,
    )
    mat_led_green = make_pbr_material(
        "polizei_radio_led_green",
        base_color=(0.10, 0.92, 0.22, 1.0),
        roughness=0.15,
        emission=(0.12, 1.0, 0.25, 1.0),
        emission_strength=2.5,
    )

    # 1. Dashboard Aufsatzkonsole (Hella RTK 6 / BOS-Funk Control Panel Pod) above center air vents
    # Spans X=[-0.095, +0.095], Y=[0.578, 0.692], bottom vertices conform directly to dash top (-2 mm seat)
    x0_c, x1_c = -0.095, 0.095
    y0_c, y1_c = 0.578, 0.692
    z_top_front = 0.946  # Rear-facing top lip (closest to cabin)
    z_top_back = 0.916   # Forward-sloping top toward windshield

    bm_pod = bmesh.new()
    nx_p, ny_p = 7, 5
    b_grid, t_grid = [], []
    for iy in range(ny_p):
        ty = iy / (ny_p - 1)
        yy = y0_c + (y1_c - y0_c) * ty
        b_row, t_row = [], []
        for ix in range(nx_p):
            tx = ix / (nx_p - 1)
            xx = x0_c + (x1_c - x0_c) * tx
            zb = sample_dash_z(xx, yy) - 0.002
            # Subtle hooded profile sloping gently forward toward windshield
            zt = z_top_front * (1.0 - ty) + z_top_back * ty
            y_top = (y0_c + 0.012) * (1.0 - ty) + y1_c * ty
            b_row.append(bm_pod.verts.new((xx, yy, zb)))
            t_row.append(bm_pod.verts.new((xx * 0.95, y_top, zt)))
        b_grid.append(b_row)
        t_grid.append(t_row)

    for iy in range(ny_p - 1):
        for ix in range(nx_p - 1):
            bm_pod.faces.new((b_grid[iy][ix], b_grid[iy + 1][ix], b_grid[iy + 1][ix + 1], b_grid[iy][ix + 1]))
            bm_pod.faces.new((t_grid[iy][ix], t_grid[iy][ix + 1], t_grid[iy + 1][ix + 1], t_grid[iy + 1][ix]))
    for ix in range(nx_p - 1):
        bm_pod.faces.new((b_grid[0][ix], b_grid[0][ix + 1], t_grid[0][ix + 1], t_grid[0][ix]))
        bm_pod.faces.new((b_grid[-1][ix + 1], b_grid[-1][ix], t_grid[-1][ix], t_grid[-1][ix + 1]))
    for iy in range(ny_p - 1):
        bm_pod.faces.new((b_grid[iy + 1][0], b_grid[iy][0], t_grid[iy][0], t_grid[iy + 1][0]))
        bm_pod.faces.new((b_grid[iy][-1], b_grid[iy + 1][-1], t_grid[iy + 1][-1], t_grid[iy][-1]))

    create_mesh_object(
        "Police_ControlPanel_Housing", bm_pod, mat=mat_dash, col=col_pol,
        parent=root, smooth=True, edge_split_deg=38.0,
    )

    # Illuminated control faceplate seated +1.5 mm onto the cabin-facing (-Y) front of the pod
    # Viewer sits in cabin (-Y looking +Y) -> left is -X (u=0), right is +X (u=1)
    zb_f = sample_dash_z(0.0, y0_c) + 0.005
    zt_f = z_top_front - 0.006
    yf_bot = y0_c - 0.0015
    yf_top = (y0_c + 0.012) - 0.0015
    g_cp = [
        [Vector((-0.086, yf_bot, zb_f)), Vector((0.086, yf_bot, zb_f))],
        [Vector((-0.086, yf_top, zt_f)), Vector((0.086, yf_top, zt_f))],
    ]
    make_uv_quad_grid(
        "Police_ControlPanel_Face", g_cp, [0.0, 1.0], [0.0, 1.0],
        mat_panel, col_pol, parent=root, flip_normal=False,
    )

    # 2. BOS-Funk Transceiver Base Unit seated cleanly on top of Interior_Shifter_WoodSurround ahead of shifter
    loc_sh, _, _, _ = bvh_sh.ray_cast(Vector((0.0, 0.425, 0.80)), Vector((0.0, 0.0, -1.0)), 0.5)
    z_sh_top = loc_sh.z if loc_sh is not None else 0.498
    make_box(
        "Police_Radio_BaseUnit",
        size=(0.156, 0.088, 0.028),
        location=(0.0, 0.422, z_sh_top + 0.012),
        bevel=0.003, mat=mat_black, col=col_pol, parent=root,
    )
    make_box(
        "Police_Radio_BaseLED",
        size=(0.014, 0.004, 0.006),
        location=(-0.056, 0.377, z_sh_top + 0.016),
        bevel=0.001, mat=mat_led_green, col=col_pol, parent=root,
    )

    # 3. Center-Console Side Bracket + Cradle + German BOS-Funk Telephone-Style Handset
    # Bolted directly into right cheek of Interior_CenterStack_WoodBezel (X = +0.129, Y = 0.50..0.58, Z = 0.48..0.78)
    make_box(
        "Police_Radio_MountBracket",
        size=(0.036, 0.044, 0.092),
        location=(0.142, 0.525, 0.628),
        rotation=(-0.15, 0.0, 0.18),
        bevel=0.003, mat=mat_black, col=col_pol, parent=root,
    )
    make_box(
        "Police_Radio_Cradle",
        size=(0.026, 0.048, 0.106),
        location=(0.162, 0.515, 0.630),
        rotation=(-0.15, 0.0, 0.25),
        bevel=0.004, mat=mat_dash, col=col_pol, parent=root,
    )

    # Sculpted curved BOS-Funk radio handset seated firmly inside the cradle
    hs_center = Vector((0.175, 0.502, 0.634))
    hs_rot = Euler((-0.15, 0.08, 0.28), "XYZ")
    hs_mat = Matrix.Translation(hs_center) @ hs_rot.to_matrix().to_4x4()

    # Main ergonomic handset spine
    spine_pts = [
        hs_mat @ Vector((0.0, -0.010, -0.072)),
        hs_mat @ Vector((0.0,  0.002, -0.035)),
        hs_mat @ Vector((0.0,  0.006,  0.000)),
        hs_mat @ Vector((0.0,  0.002,  0.035)),
        hs_mat @ Vector((0.0, -0.010,  0.072)),
    ]
    make_tube_along_points(
        "Police_Radio_Handset", spine_pts,
        radius_start=0.015, radius_end=0.016, segments=16,
        mat=mat_black, col=col_pol, parent=root, cap_ends=True,
    )
    # Earpiece (top) & microphone capsule (bottom) cups seated directly onto handset spine
    for dz_cup, ctag in [(0.068, "Ear"), (-0.068, "Mic")]:
        cup_pos = hs_mat @ Vector((0.0, -0.018, dz_cup))
        make_cylinder(
            f"Police_Radio_Handset_{ctag}",
            radius=0.021, depth=0.022, segments=20, axis="Y",
            location=cup_pos, rotation=hs_rot,
            mat=mat_dash, col=col_pol, parent=root,
        )
    # Red Push-To-Talk (PTT) bar on inner edge of handset
    ptt_pos = hs_mat @ Vector((-0.013, 0.001, 0.008))
    make_box(
        "Police_Radio_PTT_Button",
        size=(0.008, 0.012, 0.036),
        location=ptt_pos, rotation=hs_rot,
        bevel=0.002, mat=mat_red, col=col_pol, parent=root,
    )
    # Chrome hang-up stud locking handset into cradle
    stud_pos = hs_mat @ Vector((-0.011, 0.005, 0.000))
    make_cylinder(
        "Police_Radio_HandsetStud",
        radius=0.007, depth=0.014, segments=12, axis="X",
        location=stud_pos, rotation=hs_rot,
        mat=mat_chrome, col=col_pol, parent=root,
    )

    # 4. Coiled 3D Spiral Cord from bottom of handset directly into right side of Police_Radio_BaseUnit
    p_start = hs_mat @ Vector((0.0, -0.008, -0.070))
    p_end = Vector((0.074, 0.422, z_sh_top + 0.012))  # Enters inside right wall of BaseUnit (X=0.078)
    p_ctrl = Vector((0.155, 0.435, z_sh_top + 0.022))

    cord_pts = []
    n_steps = 84
    n_turns = 14.0
    coil_r = 0.0065
    for i in range(n_steps):
        t = i / (n_steps - 1)
        # Quadratic Bezier spine
        spine = ((1.0 - t) ** 2) * p_start + 2.0 * (1.0 - t) * t * p_ctrl + (t ** 2) * p_end
        deriv = (2.0 * (1.0 - t) * (p_ctrl - p_start) + 2.0 * t * (p_end - p_ctrl)).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(deriv.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u_ax = deriv.cross(ref).normalized()
        v_ax = deriv.cross(u_ax).normalized()
        # Smooth envelope so ends enter handset and base unit axially without protruding
        env = math.sin(min(1.0, t / 0.12) * math.pi * 0.5) * math.sin(min(1.0, (1.0 - t) / 0.12) * math.pi * 0.5)
        ang = 2.0 * math.pi * n_turns * t
        pt = spine + (math.cos(ang) * u_ax + math.sin(ang) * v_ax) * (coil_r * env)
        cord_pts.append(pt)

    make_tube_along_points(
        "Police_Radio_SpiralCord", cord_pts,
        radius_start=0.0024, radius_end=0.0024, segments=8,
        mat=mat_rubber, col=col_pol, parent=root, cap_ends=True,
    )

    print("[interior] Built dashboard Hella RTK 6 / BOS control console + center-console radio handset & spiral cord.")


# ---------------------------------------------------------------------------
# Step 7: Automated Pivot Verification & BVH Contact / Floating-Part Audit
# ---------------------------------------------------------------------------

def verify_interactive_pivots():
    """Verify all donor interactive pivots and drivers work cleanly, including police decals."""
    root = bpy.data.objects["VW_Passat_B5_GP_Root"]
    required_empties = [
        "VW_Passat_B5_GP_Root",
        "Door_FL_Pivot", "Door_FR_Pivot", "Door_RL_Pivot", "Door_RR_Pivot",
        "Hood_Pivot", "Trunk_Lid_Pivot",
        "Wheel_SteerPivot_FL", "Wheel_SteerPivot_FR",
        "Wheel_SpinPivot_FL", "Wheel_SpinPivot_FR", "Wheel_SpinPivot_RL", "Wheel_SpinPivot_RR",
        "SteeringWheel_Pivot", "Crankshaft_Pivot", "Camshaft_Pivot", "Clutch_DMF_Pivot",
        "Lightbar",
    ]
    missing = [n for n in required_empties if bpy.data.objects.get(n) is None]
    assert not missing, f"Missing required pivots: {missing}"

    # Exercise every custom property driver and verify non-zero rotation response
    checks = [
        ("open_door_FL", 0.8, "Door_FL_Pivot", 2),
        ("open_door_FR", 0.8, "Door_FR_Pivot", 2),
        ("open_door_RL", 0.8, "Door_RL_Pivot", 2),
        ("open_door_RR", 0.8, "Door_RR_Pivot", 2),
        ("open_hood", 0.8, "Hood_Pivot", 0),
        ("open_trunk", 0.8, "Trunk_Lid_Pivot", 0),
        ("steer_angle_deg", 20.0, "Wheel_SteerPivot_FL", 2),
        ("steer_angle_deg", 20.0, "SteeringWheel_Pivot", 1),
        ("wheel_spin_deg", 90.0, "Wheel_SpinPivot_FL", 0),
        ("engine_crank_deg", 180.0, "Crankshaft_Pivot", 1),
    ]
    for prop, val, piv_name, axis_idx in checks:
        root[prop] = val
        root.update_tag()
        bpy.context.scene.frame_set(bpy.context.scene.frame_current)
        bpy.context.view_layer.update()
        ang = bpy.data.objects[piv_name].rotation_euler[axis_idx]
        assert abs(ang) > 0.05, f"Driver failure: {prop}={val} did not rotate {piv_name}[{axis_idx}] (got {ang})"
        root[prop] = 0.0
    root.update_tag()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    bpy.context.view_layer.update()
    print(f"[pivots] Verified all {len(required_empties)} required pivots and {len(checks)} interactive driver responses.")


def run_bvh_contact_audit(max_clearance_mm=5.0):
    """
    Run an automated BVH contact / floating-part audit on EVERY newly added and modified
    police part and decal:
    - For solid mounted parts: verifies minimum surface distance (or mesh overlap) to its
      host/supporting geometry is <= `max_clearance_mm`.
    - For conformal decals: verifies EVERY vertex across the entire decal sits within
      <= `max_clearance_mm` of its host painted panel (zero floating corners!).
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()

    # Audit specification: (part_name, list_of_support_object_names, mode)
    # mode = "min" (contact mount) or "all_verts" (conformal decal where every vertex must hug surface)
    audit_specs = [
        # Roof lightbar mounting feet, rail clamps, and cable grommet -> roof & cantrails
        ("Lightbar_Foot_L", ["Roof_Rear_Panel", "Body_CantRail_PillarA_L"], "min"),
        ("Lightbar_Foot_R", ["Roof_Rear_Panel", "Body_CantRail_PillarA_R"], "min"),
        ("Lightbar_RailClamp_L", ["Body_CantRail_PillarA_L", "Lightbar_Foot_L"], "min"),
        ("Lightbar_RailClamp_R", ["Body_CantRail_PillarA_R", "Lightbar_Foot_R"], "min"),
        ("Lightbar_ClampBolt_L_F", ["Lightbar_RailClamp_L"], "min"),
        ("Lightbar_ClampBolt_L_R", ["Lightbar_RailClamp_L"], "min"),
        ("Lightbar_ClampBolt_R_F", ["Lightbar_RailClamp_R"], "min"),
        ("Lightbar_ClampBolt_R_R", ["Lightbar_RailClamp_R"], "min"),
        ("Lightbar_CableGrommet", ["Roof_Rear_Panel"], "min"),
        # Lightbar superstructure mechanical chain
        ("Lightbar_Aluminum_Chassis", ["Lightbar_Foot_L", "Lightbar_Foot_R"], "min"),
        ("Lightbar_BaseGasket", ["Lightbar_Aluminum_Chassis"], "min"),
        ("Lightbar_CenterBox_Body", ["Lightbar_BaseGasket", "Lightbar_Aluminum_Chassis"], "min"),
        ("Lightbar_TopCap_Center", ["Lightbar_CenterBox_Body"], "min"),
        ("Lightbar_SirenGrille_1", ["Lightbar_TopCap_Center"], "min"),
        ("Lightbar_SirenGrille_3", ["Lightbar_TopCap_Center"], "min"),
        ("Lightbar_SirenGrille_5", ["Lightbar_TopCap_Center"], "min"),
        ("Lightbar_Divider_L", ["Lightbar_Aluminum_Chassis", "Lightbar_CenterBox_Body"], "min"),
        ("Lightbar_Divider_R", ["Lightbar_Aluminum_Chassis", "Lightbar_CenterBox_Body"], "min"),
        ("Lightbar_Dome_L", ["Lightbar_BaseGasket", "Lightbar_Divider_L"], "min"),
        ("Lightbar_Dome_R", ["Lightbar_BaseGasket", "Lightbar_Divider_R"], "min"),
        ("Lightbar_ModuleBase_L", ["Lightbar_Aluminum_Chassis", "Lightbar_BaseGasket"], "min"),
        ("Lightbar_ModuleBase_R", ["Lightbar_Aluminum_Chassis", "Lightbar_BaseGasket"], "min"),
        ("Lightbar_Reflector_L", ["Lightbar_ModuleBase_L"], "min"),
        ("Lightbar_Reflector_R", ["Lightbar_ModuleBase_R"], "min"),
        ("Lightbar_Bulb_L", ["Lightbar_ModuleBase_L"], "min"),
        ("Lightbar_Bulb_R", ["Lightbar_ModuleBase_R"], "min"),
        ("Lightbar_CornerOptic_L", ["Lightbar_Aluminum_Chassis", "Lightbar_BaseGasket"], "min"),
        ("Lightbar_CornerOptic_R", ["Lightbar_Aluminum_Chassis", "Lightbar_BaseGasket"], "min"),
        ("Lightbar_CenterPanel_Front", ["Lightbar_CenterBox_Body"], "all_verts"),
        ("Lightbar_CenterPanel_Rear", ["Lightbar_CenterBox_Body"], "all_verts"),
        # Front grille flashers
        ("GrilleFlash_Housing_L", ["Grille_Backing_Black", "Grille_Slat_Black_2_L", "Grille_Slat_Black_3_L"], "min"),
        ("GrilleFlash_Housing_R", ["Grille_Backing_Black", "Grille_Slat_Black_2_R", "Grille_Slat_Black_3_R"], "min"),
        ("GrilleFlash_Bracket_L", ["Grille_Slat_Black_2_L", "Grille_Slat_Black_3_L"], "min"),
        ("GrilleFlash_Bracket_R", ["Grille_Slat_Black_2_R", "Grille_Slat_Black_3_R"], "min"),
        ("GrilleFlash_Optics_L", ["GrilleFlash_Housing_L"], "min"),
        ("GrilleFlash_Optics_R", ["GrilleFlash_Housing_R"], "min"),
        ("GrilleFlash_L", ["GrilleFlash_Housing_L"], "min"),
        ("GrilleFlash_R", ["GrilleFlash_Housing_R"], "min"),
        # Roof police whip antenna
        ("Police_Antenna_Base", ["Roof_Rear_Panel"], "min"),
        ("Police_Antenna_Coil", ["Police_Antenna_Base"], "min"),
        ("Police_Antenna_Whip", ["Police_Antenna_Coil"], "min"),
        ("Police_Antenna_Tip", ["Police_Antenna_Whip"], "min"),
        # Interior police dashboard control console & BOS radio handset
        ("Police_ControlPanel_Housing", ["Interior_Dashboard_Sculpted"], "min"),
        ("Police_ControlPanel_Face", ["Police_ControlPanel_Housing"], "all_verts"),
        ("Police_Radio_BaseUnit", ["Interior_Shifter_WoodSurround"], "min"),
        ("Police_Radio_BaseLED", ["Police_Radio_BaseUnit"], "min"),
        ("Police_Radio_MountBracket", ["Interior_CenterStack_WoodBezel"], "min"),
        ("Police_Radio_Cradle", ["Police_Radio_MountBracket"], "min"),
        ("Police_Radio_Handset", ["Police_Radio_Cradle"], "min"),
        ("Police_Radio_Handset_Ear", ["Police_Radio_Handset"], "min"),
        ("Police_Radio_Handset_Mic", ["Police_Radio_Handset"], "min"),
        ("Police_Radio_PTT_Button", ["Police_Radio_Handset"], "min"),
        ("Police_Radio_HandsetStud", ["Police_Radio_Handset", "Police_Radio_Cradle"], "min"),
        ("Police_Radio_SpiralCord", ["Police_Radio_Handset", "Police_Radio_BaseUnit"], "min"),
        # Conformal POLIZEI decals & modified plate holder text strips (every vertex audited!)
        ("Hood_Decal_Polizei", ["Hood_Outer_Skin"], "all_verts"),
        ("Door_FL_Decal_Polizei", ["Door_FL_Outer_Skin"], "all_verts"),
        ("Door_FR_Decal_Polizei", ["Door_FR_Outer_Skin"], "all_verts"),
        ("Trunk_Decal_Polizei", ["Trunk_Lid_Outer_Skin"], "all_verts"),
        ("Front_PlateHolder_Text", ["Front_License_Plate_RimBot"], "all_verts"),
        ("Rear_PlateHolder_Text", ["Rear_License_Plate_RimBot"], "all_verts"),
    ]

    bvh_cache = {}
    results = []
    floating = []
    overall_max_mm = 0.0

    for part_name, supports, mode in audit_specs:
        obj = bpy.data.objects.get(part_name)
        assert obj is not None and obj.type == "MESH", f"Audited object missing: {part_name}"

        sup_key = tuple(supports)
        if sup_key not in bvh_cache:
            bvh_cache[sup_key] = build_world_bvh(supports, deps)
        sup_bvh = bvh_cache[sup_key]

        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        mw = obj.matrix_world
        verts_w = [mw @ v.co for v in me.vertices]
        polys_w = [list(p.vertices) for p in me.polygons if len(p.vertices) >= 3]
        eo.to_mesh_clear()

        part_bvh = BVHTree.FromPolygons(verts_w, polys_w)
        overlaps = len(part_bvh.overlap(sup_bvh))

        dists_mm = []
        for vw in verts_w:
            _, _, _, d = sup_bvh.find_nearest(vw)
            if d is not None:
                dists_mm.append(d * 1000.0)
        min_mm = 0.0 if (mode == "min" and overlaps > 0) else min(dists_mm)
        max_mm = max(dists_mm)
        metric_mm = max_mm if mode == "all_verts" else min_mm
        passed = metric_mm <= max_clearance_mm
        overall_max_mm = max(overall_max_mm, metric_mm)

        entry = {
            "part": part_name,
            "supports": supports,
            "mode": mode,
            "overlaps": overlaps,
            "min_dist_mm": round(min_mm, 3),
            "max_dist_mm": round(max_mm, 3),
            "audited_clearance_mm": round(metric_mm, 3),
            "passed": passed,
        }
        results.append(entry)
        if not passed:
            floating.append(entry)

    report = {
        "max_allowed_clearance_mm": max_clearance_mm,
        "parts_audited": len(results),
        "floating_parts_count": len(floating),
        "worst_clearance_mm": round(overall_max_mm, 3),
        "passed": len(floating) == 0,
        "details": results,
    }
    with open(AUDIT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(
        f"[bvh-audit] Audited {len(results)} parts | Floating={len(floating)} | "
        f"Worst clearance={overall_max_mm:.3f} mm (limit <= {max_clearance_mm:.1f} mm)"
    )
    if floating:
        for e in floating:
            print(f"  FAIL: {e['part']} -> {e['audited_clearance_mm']:.3f} mm (supports={e['supports']})")
        raise AssertionError(f"BVH audit failed: {len(floating)} floating part(s) exceeded {max_clearance_mm} mm.")
    return report


# ---------------------------------------------------------------------------
# Step 8: Clean Save (.blend) & GLB Export
# ---------------------------------------------------------------------------

def save_clean_blend_and_glb():
    """Verify zero studio objects remain, pack images, save clean .blend, and export .glb."""
    # Final safety guard: ensure zero cameras or lights exist in clean vehicle file
    stray = [o.name for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT") or o.name.startswith("Studio_")]
    assert not stray, f"Unexpected studio objects present before save: {stray}"

    # Remove any orphan datablocks cleanly
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass

    # Pack all image textures inside the .blend
    bpy.ops.file.pack_all()

    os.makedirs(EXPORT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    # Export glTF 2.0 binary (.glb)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    bpy.ops.object.select_all(action="DESELECT")

    # Compute evaluated mesh & triangle statistics
    deps = bpy.context.evaluated_depsgraph_get()
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    base_verts = sum(len(o.data.vertices) for o in mesh_objs)
    base_polys = sum(len(o.data.polygons) for o in mesh_objs)
    eval_tris = 0
    for o in mesh_objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        eval_tris += len(me.loop_triangles)
        eo.to_mesh_clear()

    print(
        f"[output] Saved {OUT_BLEND} ({os.path.getsize(OUT_BLEND) // 1024} KB)\n"
        f"[output] Saved {OUT_GLB} ({os.path.getsize(OUT_GLB) // 1024} KB)\n"
        f"[stats]  Objects={len(bpy.data.objects)}, Meshes={len(mesh_objs)}, "
        f"BaseVerts={base_verts:,}, BasePolys={base_polys:,}, EvalTriangles={eval_tris:,}"
    )


def main():
    # 1. Regenerate all PIL textures cleanly
    generate_all_police_textures(TEX_DIR)

    # 2. Open donor VW Passat B5 GP (3BG) blend
    bpy.ops.wm.open_mainfile(filepath=DONOR_BLEND)
    root = bpy.data.objects["VW_Passat_B5_GP_Root"]

    # 3. Strip studio lighting/cameras/floor and donor driving school equipment
    strip_studio_and_driving_school()

    # 4. Upgrade paint, livery panels, license plates, and conformal POLIZEI decals
    upgrade_paint_and_livery()

    # 5. Build dedicated German police equipment collection
    col_pol = get_or_create_collection("11_Police_Equipment")
    build_hella_rtk6_lightbar(root, col_pol)
    build_front_grille_flashers(root, col_pol)
    build_police_roof_antenna(root, col_pol)
    build_interior_police_equipment(root, col_pol)

    # 6. Verify all interactive pivots & drivers remain healthy
    verify_interactive_pivots()

    # 7. Run automated BVH contact / floating-part audit (must pass <= 5.0 mm!)
    run_bvh_contact_audit(max_clearance_mm=5.0)

    # 8. Pack textures, save clean vehicle-only .blend, and export .glb
    save_clean_blend_and_glb()


if __name__ == "__main__":
    main()
