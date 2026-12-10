# -*- coding: utf-8 -*-
"""
Builder script for the German Doctor Rapid-Response Estate Car
(`em_doctor_nef` / Notarzteinsatzfahrzeug - NEF) derived directly from
the BMW 5 Series E39 Touring (2000 Facelift) master .blend.

Operations performed in headless Blender (`blender --background`):
1. Opens `BMW_E39_Touring_2000_530d.blend` and preserves ALL existing named
   door, hood, tailgate, wheel, steering, and drivetrain pivots & drivers.
2. Strips the driving-school roof sign, DriveSim.org decals, 530d tailgate
   badge, and extended cargo cover sheet (so trunk medical gear is unobstructed).
3. Refinishes body paint to crisp Alpine White (#F1F2EE) and applies authentic
   German NEF livery with fluorescent signal-red (#E8321E) bumper stripes,
   side waist stripes, DIN 30710 rear diagonal chevrons, and crisp PIL-generated
   NOTARZT / 112 lettering on hood (mirrored), both sides, and tailgate, plus
   Munich NEF license plates (M NE 1120).
4. Constructs an authentic German roof blue lightbar under a `Lightbar` Empty
   pivot with mounting feet clamping cleanly onto both roof rails (0 floating
   parts), translucent glowing blue domes (`BlueBeacon_L`, `BlueBeacon_R`) with
   internal reflectors & LED cores, illuminated white `NOTARZT` center module,
   rear roof-corner blue flasher beacons, and twin front kidney-grille blue
   flashers (`GrilleFlash_L`, `GrilleFlash_R`).
5. Equips the rear estate trunk load floor with detailed, firmly seated German
   NEF emergency medical gear (0 floating parts):
   - Heavy-duty non-slip floor equipment tray
   - Red/silver emergency medical case (`Notfallkoffer`)
   - Yellow/grey ECG defibrillator monitor (`Defibrillator`) with live screen & paddles
   - White EN 1089-3 medical oxygen cylinder in floor cradle with brass regulator & gauge
   - DIN 13164 German First-Aid Kit (`FirstAid_Kit`)
6. Runs automated world-space BVH floating-part verification across all meshes.
7. Exports clean game-ready `export/em_doctor_nef.glb` (without studio), then
   embeds a clean studio lighting & camera setup and saves `EM_Doctor_NEF.blend`.
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

SOURCE_BLEND = "/home/user/Documents/driving-simulator.blend/models/bmw_e39_touring/BMW_E39_Touring_2000_530d.blend"
TEX_DIR = os.path.join(PROJECT_DIR, "textures")
EXPORT_DIR = os.path.join(PROJECT_DIR, "export")
OUTPUT_BLEND = os.path.join(PROJECT_DIR, "EM_Doctor_NEF.blend")
OUTPUT_GLB = os.path.join(EXPORT_DIR, "em_doctor_nef.glb")

# BMW E39 Touring reference axle / wheel-arch constants (matching source .blend)
Y_FRONT_AXLE = 1.5475
Y_REAR_AXLE = -1.2825
TIRE_RADIUS = 0.327
ARCH_RADIUS = 0.368


# =============================================================================
# Color, Material, and Texture Helpers
# =============================================================================

def srgb_to_linear(c):
    """Convert a single sRGB channel [0..1] to linear light for Blender shaders."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(hex_str, alpha=1.0):
    """Convert '#RRGGBB' hex color to linear (R, G, B, A) tuple."""
    h = hex_str.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b, alpha)


def load_packed_image(filename):
    """Load an image from TEX_DIR and pack it into the .blend file."""
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required NEF texture not found: {path}")
    img = bpy.data.images.load(path, check_existing=True)
    img.pack()
    return img


def make_pbr_mat(
    name,
    base_color=(0.8, 0.8, 0.8, 1.0),
    metallic=0.0,
    roughness=0.4,
    coat=0.0,
    coat_rough=0.05,
    alpha=1.0,
    emission=(0.0, 0.0, 0.0, 1.0),
    emission_strength=0.0,
    specular=0.5,
    tex_file=None,
    use_tex_alpha=False,
    emit_from_tex=False,
    backface_cull=False,
):
    """Create or replace a clean Principled BSDF material compatible with EEVEE & glTF."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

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

    if tex_file:
        img = load_packed_image(tex_file)
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = img
        tex_node.extension = "CLIP" if use_tex_alpha else "EXTEND"
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        if use_tex_alpha:
            nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
        if emit_from_tex and emission_strength > 0.0:
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])

    if use_tex_alpha or alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = backface_cull
    return mat


def get_or_create_collection(name, parent_col=None):
    """Fetch an existing collection by name or create and link a new one."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent_col if parent_col is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def make_empty(name, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), col=None, parent=None, size=0.05):
    """Create a named Empty pivot object."""
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = size
    emp.location = Vector(location)
    emp.rotation_euler = Euler(rotation, "XYZ")
    if col is not None:
        col.objects.link(emp)
    if parent is not None:
        emp.parent = parent
    return emp


# =============================================================================
# Mesh & Geometry Builders
# =============================================================================

def set_smooth_shading(mesh, smooth=True):
    """Apply smooth or flat polygon shading safely in Blender 5.x."""
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def finalize_bmesh_object(name, bm, mat, col, parent=None, smooth=True, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0)):
    """Convert a BMesh into a Blender object with valid normals and material."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh, smooth=smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_box(name, size, location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), bevel=0.0, mat=None, col=None, parent=None, smooth=True):
    """Create a centered box mesh with optional bevelled edges."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        b = min(bevel, sx * 0.42, sy * 0.42, sz * 0.42)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=2, affect="EDGES", clamp_overlap=True)
    return finalize_bmesh_object(name, bm, mat, col, parent=parent, smooth=smooth, location=location, rotation=rotation)


def make_cylinder(name, radius, depth, segments=24, axis="Z", location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), bevel=0.0, mat=None, col=None, parent=None, smooth=True):
    """Create a closed cylinder aligned along X, Y, or Z."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segments,
        radius1=radius, radius2=radius, depth=depth,
    )
    if axis == "X":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "Y"), verts=bm.verts)
    elif axis == "Y":
        bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.pi * 0.5, 3, "X"), verts=bm.verts)
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.5]
        if cap_edges:
            bmesh.ops.bevel(bm, geom=cap_edges, offset=min(bevel, radius * 0.3, depth * 0.3), segments=2, affect="EDGES", clamp_overlap=True)
    return finalize_bmesh_object(name, bm, mat, col, parent=parent, smooth=smooth, location=location, rotation=rotation)


def make_uv_quad_panel(name, corners_bl_br_tr_tl, mat, col, parent=None, smooth=False):
    """Create a clean UV-mapped quad face from (bottom-left, bottom-right, top-right, top-left) corners."""
    bm = bmesh.new()
    verts = [bm.verts.new(Vector(p)) for p in corners_bl_br_tr_tl]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new(verts)
    for loop, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh, smooth=smooth)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_tube_along_points(name, points, radius, segments=10, closed=False, mat=None, col=None, parent=None):
    """Sweep a circular cross-section smoothly along a 3D polyline."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
        u_ax = t.cross(up).normalized()
        v_ax = t.cross(u_ax).normalized()
        ring = []
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            v_pos = p + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * radius
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    n_seg = n if closed else n - 1
    for i in range(n_seg):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for s in range(segments):
            s2 = (s + 1) % segments
            bm.faces.new((r0[s], r0[s2], r1[s2], r1[s]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return finalize_bmesh_object(name, bm, mat, col, parent=parent, smooth=True)


# =============================================================================
# BVH-Exact Conformal Decal Projection Engine
# =============================================================================

def build_world_bvh(obj, depsgraph):
    """Build a world-space BVHTree from an evaluated mesh object (including Subsurf)."""
    eo = obj.evaluated_get(depsgraph)
    me = eo.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(eo.matrix_world)
    eo.to_mesh_clear()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def make_projected_conformal_decal(
    name,
    target_bvh,
    probe_fn,
    nu,
    nv,
    offset_dist,
    outward_hint,
    mat,
    col,
    parent,
    flange_depth=0.0,
    u_range=(0.0, 1.0),
    v_range=(0.0, 1.0),
):
    """
    Create a dense conformal UV-mapped decal mesh projected directly onto the
    evaluated target surface BVH so it follows curved/subsurfed panels with
    exact offset_dist (zero z-fighting, zero floating gap).

    Parameters:
    - probe_fn(u_norm, v_norm) -> world Vector probe near the desired point
    - outward_hint: callable(world_pt) -> Vector OR fixed Vector indicating outward normal
    - flange_depth: optional inward perimeter flange (>0 makes opaque vinyl stripes
      intersect the body panel directly for 0.0 mm BVH distance)
    """
    inv_parent = parent.matrix_world.inverted() if parent is not None else Matrix.Identity(4)
    u0, u1 = u_range
    v0, v1 = v_range

    world_grid = []
    nor_grid = []
    for iv in range(nv):
        vn = iv / (nv - 1)
        row_p = []
        row_n = []
        for iu in range(nu):
            un = iu / (nu - 1)
            probe = Vector(probe_fn(un, vn))
            hint = outward_hint(probe) if callable(outward_hint) else Vector(outward_hint)
            hint = hint.normalized()

            hit_loc, hit_nor, _, _ = target_bvh.find_nearest(probe)
            if hit_loc is None:
                p_w = probe
                n_w = hint
            else:
                n_w = hit_nor.normalized() if hit_nor.length > 1e-6 else hint
                if n_w.dot(hint) < 0.0:
                    n_w = -n_w
                # Blend slightly with hint at sharp bevel edges to stay smooth
                if n_w.dot(hint) < 0.35:
                    n_w = hint
                p_w = hit_loc + n_w * offset_dist
            row_p.append(p_w)
            row_n.append(n_w)
        world_grid.append(row_p)
        nor_grid.append(row_n)

    # Verify winding direction against outward_hint using center quad
    ic_v = nv // 2
    ic_u = nu // 2
    p00 = world_grid[max(0, ic_v - 1)][max(0, ic_u - 1)]
    p10 = world_grid[max(0, ic_v - 1)][min(nu - 1, ic_u)]
    p01 = world_grid[min(nv - 1, ic_v)][max(0, ic_u - 1)]
    tri_n = (p10 - p00).cross(p01 - p00)
    center_hint = nor_grid[ic_v][ic_u]
    flip_winding = tri_n.dot(center_hint) < 0.0

    bm = bmesh.new()
    verts = [[bm.verts.new(inv_parent @ world_grid[iv][iu]) for iu in range(nu)] for iv in range(nv)]
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for iv in range(nv - 1):
        vf0 = v0 + (v1 - v0) * (iv / (nv - 1))
        vf1 = v0 + (v1 - v0) * ((iv + 1) / (nv - 1))
        for iu in range(nu - 1):
            uf0 = u0 + (u1 - u0) * (iu / (nu - 1))
            uf1 = u0 + (u1 - u0) * ((iu + 1) / (nu - 1))
            if not flip_winding:
                quad = (verts[iv][iu], verts[iv][iu + 1], verts[iv + 1][iu + 1], verts[iv + 1][iu])
                uvs = ((uf0, vf0), (uf1, vf0), (uf1, vf1), (uf0, vf1))
            else:
                quad = (verts[iv][iu], verts[iv + 1][iu], verts[iv + 1][iu + 1], verts[iv][iu + 1])
                uvs = ((uf0, vf0), (uf0, vf1), (uf1, vf1), (uf1, vf0))
            f = bm.faces.new(quad)
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    # Optional subtle inward perimeter flange for opaque stripes so BVH overlap is exact 0.0 mm
    if flange_depth > 0.0:
        perim = []
        for iu in range(nu):
            perim.append((0, iu))
        for iv in range(1, nv):
            perim.append((iv, nu - 1))
        for iu in range(nu - 2, -1, -1):
            perim.append((nv - 1, iu))
        for iv in range(nv - 2, 0, -1):
            perim.append((iv, 0))
        back_verts = [
            bm.verts.new(inv_parent @ (world_grid[iv][iu] - nor_grid[iv][iu] * flange_depth))
            for (iv, iu) in perim
        ]
        n_p = len(perim)
        for k in range(n_p):
            k2 = (k + 1) % n_p
            iv0, iu0 = perim[k]
            iv1, iu1 = perim[k2]
            try:
                f_fl = bm.faces.new((verts[iv0][iu0], back_verts[k], back_verts[k2], verts[iv1][iu1]))
                for loop in f_fl.loops:
                    loop[uv_layer].uv = (0.02, 0.02)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    set_smooth_shading(mesh, smooth=True)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    if col is not None:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


# =============================================================================
# Step 1: Strip Driving-School Assets & Refresh Alpine White / NEF Plates
# =============================================================================

def strip_driving_school_and_prepare_base():
    """
    Remove all Driving School roof sign objects, DriveSim.org decals, the 530d
    badge (so tailgate NOTARZT/112 lettering sits cleanly), and the extended
    cargo cover sheet (so trunk medical gear is fully visible when tailgate opens).
    Keep ALL existing named pivots and drivers completely untouched!
    """
    remove_exact = {
        "Hood_Decal_DriveSim",
        "Door_FL_Decal_DriveSim",
        "Door_FR_Decal_DriveSim",
        "Rear_Bumper_Decal_DriveSim",
        "Badge_530d_3D",
        # Retract extended cargo cover sheet & pull bar while keeping cassette stowed
        "Trunk_CargoCover_RetractSheet",
        "Trunk_CargoCover_PullBar",
    }
    removed = []
    for obj in list(bpy.data.objects):
        if obj.name.startswith("RoofSign_") or obj.name in remove_exact:
            removed.append(obj.name)
            bpy.data.objects.remove(obj, do_unlink=True)

    # Remove embedded studio collection before building & exporting GLB
    col_studio = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if col_studio is not None:
        for obj in list(col_studio.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col_studio)

    # Clean up unused driving-school materials
    for mname in ("decal_drivesim", "roof_sign_driving_school", "roof_sign_frame_blue"):
        m = bpy.data.materials.get(mname)
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)

    # Refine Alpine White body paint to crisp #F1F2EE
    paint_white = bpy.data.materials.get("paint_alpine_white")
    if paint_white and paint_white.node_tree:
        bsdf = paint_white.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            # Crisp Alpine White #F1F2EE in linear light (slightly lifted for AgX studio brightness)
            bsdf.inputs["Base Color"].default_value = hex_to_linear_rgba("#F1F2EE")
            bsdf.inputs["Metallic"].default_value = 0.03
            bsdf.inputs["Roughness"].default_value = 0.11
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 1.0
            if "Coat Roughness" in bsdf.inputs:
                bsdf.inputs["Coat Roughness"].default_value = 0.022

    # Upgrade German license plate to Munich NEF ('M NE 1120')
    mat_plate = bpy.data.materials.get("license_plate")
    if mat_plate and mat_plate.node_tree:
        img_plate = load_packed_image("nef_license_plate_de.png")
        for node in mat_plate.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image and "bump" not in node.image.name.lower():
                node.image = img_plate

    # Upgrade plate holder bottom strip from DriveSim.org to NOTARZT · RETTUNGSDIENST · 112
    mat_ph = bpy.data.materials.get("plate_holder_drivesim")
    if mat_ph and mat_ph.node_tree:
        img_ph = load_packed_image("nef_plate_holder.png")
        for node in mat_ph.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.image = img_ph
        mat_ph.name = "plate_holder_nef"

    print(f"[NEF BASE] Stripped {len(removed)} driving-school / clutter objects; updated paint & plates.")


# =============================================================================
# Step 2: Authentic German NEF Materials
# =============================================================================

def create_nef_materials():
    """Create all shared PBR materials for NEF livery, emergency lighting, and medical gear."""
    signal_red_lin = hex_to_linear_rgba("#E8321E")
    alpine_white_lin = hex_to_linear_rgba("#F1F2EE")

    mats = {
        # High-visibility fluorescent signal-red vinyl (#E8321E / RAL 3024)
        "signal_red": make_pbr_mat(
            "nef_signal_red",
            base_color=signal_red_lin,
            metallic=0.02,
            roughness=0.22,
            coat=0.85,
            coat_rough=0.06,
            emission=signal_red_lin,
            emission_strength=0.07,
        ),
        "hood_notarzt": make_pbr_mat(
            "nef_decal_hood_notarzt",
            roughness=0.24,
            coat=0.65,
            coat_rough=0.08,
            tex_file="nef_hood_notarzt.png",
            use_tex_alpha=True,
            emit_from_tex=True,
            emission_strength=0.06,
            backface_cull=True,
        ),
        "side_front_door": make_pbr_mat(
            "nef_livery_front_door",
            roughness=0.24,
            coat=0.80,
            coat_rough=0.06,
            tex_file="nef_side_front_door.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.06,
        ),
        "side_rear_door": make_pbr_mat(
            "nef_livery_rear_door",
            roughness=0.24,
            coat=0.80,
            coat_rough=0.06,
            tex_file="nef_side_rear_door.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.06,
        ),
        "side_quarter": make_pbr_mat(
            "nef_livery_quarter",
            roughness=0.24,
            coat=0.80,
            coat_rough=0.06,
            tex_file="nef_side_quarter.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.06,
        ),
        "side_plain_stripe": make_pbr_mat(
            "nef_livery_plain_stripe",
            roughness=0.24,
            coat=0.80,
            coat_rough=0.06,
            tex_file="nef_side_plain_stripe.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.06,
        ),
        "rear_chevrons": make_pbr_mat(
            "nef_rear_chevrons",
            roughness=0.22,
            coat=0.85,
            coat_rough=0.05,
            tex_file="nef_rear_chevrons.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.08,
        ),
        "tailgate_notarzt": make_pbr_mat(
            "nef_tailgate_notarzt",
            roughness=0.22,
            coat=0.85,
            coat_rough=0.05,
            tex_file="nef_tailgate_notarzt.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.07,
        ),
        "tailgate_112": make_pbr_mat(
            "nef_tailgate_112",
            roughness=0.22,
            coat=0.85,
            coat_rough=0.05,
            tex_file="nef_tailgate_112.png",
            use_tex_alpha=False,
            emit_from_tex=True,
            emission_strength=0.07,
        ),
        # Emergency lighting materials
        "lightbar_alu": make_pbr_mat(
            "nef_lightbar_aluminum",
            base_color=(0.56, 0.59, 0.63, 1.0),
            metallic=0.88,
            roughness=0.24,
            coat=0.35,
        ),
        "lightbar_housing_white": make_pbr_mat(
            "nef_lightbar_white_housing",
            base_color=alpine_white_lin,
            metallic=0.02,
            roughness=0.16,
            coat=0.85,
            coat_rough=0.04,
        ),
        "lightbar_notarzt_glow": make_pbr_mat(
            "nef_lightbar_notarzt_illuminated",
            roughness=0.22,
            coat=0.75,
            coat_rough=0.05,
            tex_file="nef_lightbar_notarzt.png",
            emit_from_tex=True,
            emission_strength=0.45,
        ),
        "blue_dome": make_pbr_mat(
            "nef_blue_beacon_dome",
            base_color=(0.005, 0.08, 0.92, 1.0),
            metallic=0.0,
            roughness=0.04,
            coat=1.0,
            coat_rough=0.015,
            alpha=0.64,
            specular=1.0,
            emission=(0.015, 0.20, 1.0, 1.0),
            emission_strength=1.35,
        ),
        "blue_led_core": make_pbr_mat(
            "nef_blue_led_emitter",
            base_color=(0.15, 0.55, 1.0, 1.0),
            metallic=0.0,
            roughness=0.10,
            emission=(0.08, 0.45, 1.0, 1.0),
            emission_strength=7.5,
        ),
        "dark_anodized": make_pbr_mat(
            "nef_dark_anodized",
            base_color=(0.045, 0.048, 0.055, 1.0),
            metallic=0.55,
            roughness=0.36,
        ),
        # Medical emergency gear materials
        "tray_rubber": make_pbr_mat(
            "nef_trunk_tray_rubber",
            base_color=(0.032, 0.035, 0.040, 1.0),
            metallic=0.0,
            roughness=0.72,
        ),
        "case_red": make_pbr_mat(
            "nef_medical_case_red",
            base_color=hex_to_linear_rgba("#D42218"),
            metallic=0.04,
            roughness=0.26,
            coat=0.65,
            coat_rough=0.08,
        ),
        "brushed_silver": make_pbr_mat(
            "nef_brushed_silver_alu",
            base_color=(0.76, 0.78, 0.82, 1.0),
            metallic=0.92,
            roughness=0.22,
            coat=0.30,
        ),
        "defib_yellow": make_pbr_mat(
            "nef_defib_rescue_yellow",
            base_color=hex_to_linear_rgba("#F2B807"),
            metallic=0.0,
            roughness=0.32,
            coat=0.40,
            coat_rough=0.12,
        ),
        "defib_grey": make_pbr_mat(
            "nef_defib_body_grey",
            base_color=(0.11, 0.12, 0.14, 1.0),
            metallic=0.05,
            roughness=0.44,
        ),
        "defib_screen": make_pbr_mat(
            "nef_defib_ecg_screen",
            roughness=0.08,
            coat=0.90,
            coat_rough=0.03,
            tex_file="nef_defib_screen.png",
            emit_from_tex=True,
            emission_strength=1.15,
        ),
        "notfallkoffer_plate": make_pbr_mat(
            "nef_notfallkoffer_plate",
            roughness=0.25,
            coat=0.45,
            tex_file="nef_notfallkoffer_label.png",
        ),
        "firstaid_lid": make_pbr_mat(
            "nef_firstaid_lid",
            roughness=0.26,
            coat=0.55,
            tex_file="nef_firstaid_lid.png",
        ),
        "o2_white": make_pbr_mat(
            "nef_o2_cylinder_white",
            base_color=hex_to_linear_rgba("#F5F6F3"),
            metallic=0.10,
            roughness=0.16,
            coat=0.90,
            coat_rough=0.03,
        ),
        "o2_label": make_pbr_mat(
            "nef_o2_label",
            roughness=0.28,
            coat=0.45,
            tex_file="nef_o2_label.png",
        ),
        "o2_gauge": make_pbr_mat(
            "nef_o2_gauge",
            roughness=0.10,
            coat=0.95,
            tex_file="nef_o2_gauge.png",
        ),
        "brass_valve": make_pbr_mat(
            "nef_brass_regulator",
            base_color=(0.82, 0.62, 0.18, 1.0),
            metallic=0.94,
            roughness=0.22,
        ),
        "medical_green": make_pbr_mat(
            "nef_medical_green",
            base_color=hex_to_linear_rgba("#129448"),
            metallic=0.0,
            roughness=0.34,
            coat=0.4,
        ),
        "strap_orange": make_pbr_mat(
            "nef_retention_strap_orange",
            base_color=hex_to_linear_rgba("#E85D14"),
            metallic=0.0,
            roughness=0.72,
        ),
    }
    return mats


# =============================================================================
# Step 3: Conformal NEF Livery Application (Parented to Movable Panel Pivots!)
# =============================================================================

def build_nef_livery(mats, root, col_livery):
    """
    Build BVH-projected conformal fluorescent signal-red livery stripes, rear
    diagonal chevrons, and PIL-generated NOTARZT / 112 graphics across hood,
    front bumper, fenders, all 4 doors, rear quarters, rear bumper, and tailgate.
    Every decal on an openable panel is parented directly to its pivot Empty.
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()

    bvh_cache = {}

    def get_bvh(obj_name):
        if obj_name not in bvh_cache:
            bvh_cache[obj_name] = build_world_bvh(bpy.data.objects[obj_name], deps)
        return bvh_cache[obj_name]

    hood_piv = bpy.data.objects["Hood_Pivot"]
    trunk_piv = bpy.data.objects["Trunk_Pivot"]
    door_fl_piv = bpy.data.objects["Door_FL_Pivot"]
    door_fr_piv = bpy.data.objects["Door_FR_Pivot"]
    door_rl_piv = bpy.data.objects["Door_RL_Pivot"]
    door_rr_piv = bpy.data.objects["Door_RR_Pivot"]

    # 1. HOOD: Mirrored NOTARZT lettering behind the BMW roundel (parented to Hood_Pivot)
    # Viewed from front (+Y): u=0 is +X (viewer left), u=1 is -X (viewer right);
    # v=0 is front (+Y=2.165), v=1 is rear (+Y=1.845). Aspect: 0.96 m x 0.31 m = 3.1:1 (matches 2048x640!)
    make_projected_conformal_decal(
        "NEF_Hood_Notarzt_Decal",
        get_bvh("Hood_Outer_Skin"),
        probe_fn=lambda u, v: (0.48 - u * 0.96, 2.165 - v * 0.310, 0.95),
        nu=24, nv=10,
        offset_dist=0.0024,
        outward_hint=Vector((0.0, 0.14, 0.99)),
        mat=mats["hood_notarzt"],
        col=col_livery,
        parent=hood_piv,
        flange_depth=0.0,
    )

    # 2. FRONT BUMPER: Continuous smooth wrap-around fluorescent signal-red visibility stripes (upper & lower L/R)
    # Parameterize along a smooth quarter-superellipse arc around the front bumper corners -> zero corner gap!
    bvh_fb = get_bvh("Front_Bumper_White")
    for side, tag in [(-1, "L"), (1, "R")]:
        def fb_arc_probe(u, z, sgn=side, x_start=0.295, y_end=1.945):
            # Smooth quarter-ellipse sweep from front face (u=0) around corner to front wheel arch (u=1)
            ang = u * (math.pi * 0.5)
            # Blend from x_start..0.95 and y=2.45..y_end with smooth corner curvature
            x = sgn * (x_start + (0.95 - x_start) * (math.sin(ang) ** 0.78))
            y = y_end + (2.46 - y_end) * (math.cos(ang) ** 0.78)
            return Vector((x, y, z))

        def fb_hint(pt):
            return Vector((pt.x * 1.10, max(0.08, pt.y - 1.78), 0.05)).normalized()

        # Upper front bumper signal-red stripe (Z = 0.492 .. 0.548, above black rub strip, below headlights)
        make_projected_conformal_decal(
            f"NEF_FrontBumper_RedStripe_Upper_{tag}",
            bvh_fb,
            probe_fn=lambda u, v, sgn=side: fb_arc_probe(u, 0.492 + v * (0.548 - 0.492), sgn=sgn, x_start=0.295, y_end=1.945),
            nu=36, nv=5,
            offset_dist=0.0025,
            outward_hint=fb_hint,
            mat=mats["signal_red"],
            col=col_livery,
            parent=root,
            flange_depth=0.0045,
        )

        # Lower front bumper corner fluorescent signal-red stripe (Z = 0.376 .. 0.432, below rub strip)
        make_projected_conformal_decal(
            f"NEF_FrontBumper_RedStripe_Lower_{tag}",
            bvh_fb,
            probe_fn=lambda u, v, sgn=side: fb_arc_probe(u, 0.376 + v * (0.432 - 0.376), sgn=sgn, x_start=0.310, y_end=1.955),
            nu=36, nv=5,
            offset_dist=0.0025,
            outward_hint=fb_hint,
            mat=mats["signal_red"],
            col=col_livery,
            parent=root,
            flange_depth=0.0045,
        )

    # 3. CONTINUOUS SIDE WAIST STRIPE (Z = 0.566 .. 0.744) on Front Fenders, Front Doors, Rear Doors, Rear Quarters
    # Sits cleanly above the front/rear bumper seam (Z=0.562) and below door handles (Z=0.767)!
    z_w0, z_w1 = 0.566, 0.744

    for side, tag, d_front_piv, d_rear_piv in [
        (-1, "L", door_fl_piv, door_rl_piv),
        (1, "R", door_fr_piv, door_rr_piv),
    ]:
        out_x = Vector((float(side), 0.0, 0.0))

        # 3a. Front Fender waist stripe (behind front wheel arch, neatly contoured to arch curve!)
        def fender_probe(u, v, sgn=side):
            z = z_w0 + v * (z_w1 - z_w0)
            dz = z - TIRE_RADIUS
            r_clr = ARCH_RADIUS + 0.018
            if abs(dz) < r_clr:
                y_arch = Y_FRONT_AXLE - math.sqrt(max(0.0, r_clr * r_clr - dz * dz))
            else:
                y_arch = Y_FRONT_AXLE - 0.04
            y_rear = 0.950
            y_front = max(y_rear + 0.08, min(1.26, y_arch))
            y = (y_front - u * (y_front - y_rear)) if sgn < 0 else (y_rear + u * (y_front - y_rear))
            return Vector((sgn * 0.96, y, z))

        make_projected_conformal_decal(
            f"NEF_SideStripe_Fender_{tag}",
            get_bvh(f"Fender_Front_{tag}"),
            probe_fn=fender_probe,
            nu=12, nv=8,
            offset_dist=0.0022,
            outward_hint=out_x,
            mat=mats["side_plain_stripe"],
            col=col_livery,
            parent=root,
            flange_depth=0.0040,
        )

        # 3b. Front Door waist stripe + bold white 'NOTARZT' (parented to Door_FL_Pivot / Door_FR_Pivot)
        # Length = 0.992 m (Y = -0.068 .. +0.924), height = 0.178 m -> aspect 5.57:1 (matches 2048x392)
        def front_door_probe(u, v, sgn=side):
            z = z_w0 + v * (z_w1 - z_w0)
            y = (0.924 - u * (0.924 - (-0.068))) if sgn < 0 else (-0.068 + u * (0.924 - (-0.068)))
            return Vector((sgn * 0.96, y, z))

        make_projected_conformal_decal(
            f"NEF_SideLivery_DoorF_{tag}",
            get_bvh(f"Door_F{tag}_Outer_Skin"),
            probe_fn=front_door_probe,
            nu=24, nv=8,
            offset_dist=0.0022,
            outward_hint=out_x,
            mat=mats["side_front_door"],
            col=col_livery,
            parent=d_front_piv,
            flange_depth=0.0040,
        )

        # 3c. Rear Door waist stripe + white cross + '112 | RETTUNGSDIENST' (parented to Door_RL/RR_Pivot)
        # Rear edge cleanly follows rear wheel arch contour so nothing overhangs the door cutout
        def rear_door_probe(u, v, sgn=side):
            z = z_w0 + v * (z_w1 - z_w0)
            y_front = -0.092
            dz = z - TIRE_RADIUS
            r_clr = ARCH_RADIUS + 0.014
            if abs(dz) < r_clr:
                y_arch_f = Y_REAR_AXLE + math.sqrt(max(0.0, r_clr * r_clr - dz * dz))
            else:
                y_arch_f = -1.015
            y_rear = max(-1.015, y_arch_f + 0.015)
            y = (y_front - u * (y_front - y_rear)) if sgn < 0 else (y_rear + u * (y_front - y_rear))
            return Vector((sgn * 0.96, y, z))

        make_projected_conformal_decal(
            f"NEF_SideLivery_DoorR_{tag}",
            get_bvh(f"Door_R{tag}_Outer_Skin"),
            probe_fn=rear_door_probe,
            nu=24, nv=8,
            offset_dist=0.0022,
            outward_hint=out_x,
            mat=mats["side_rear_door"],
            col=col_livery,
            parent=d_rear_piv,
            flange_depth=0.0040,
        )

        # 3d. Rear Quarter Panel waist stripe + Star of Life + 'NEF //' behind rear wheel arch
        def quarter_probe(u, v, sgn=side):
            z = z_w0 + v * (z_w1 - z_w0)
            dz = z - TIRE_RADIUS
            r_clr = ARCH_RADIUS + 0.018
            if abs(dz) < r_clr:
                y_arch_r = Y_REAR_AXLE - math.sqrt(max(0.0, r_clr * r_clr - dz * dz))
            else:
                y_arch_r = -1.580
            y_front = min(-1.585, y_arch_r - 0.014)
            y_rear = -2.218
            y = (y_front - u * (y_front - y_rear)) if sgn < 0 else (y_rear + u * (y_front - y_rear))
            return Vector((sgn * 0.96, y, z))

        make_projected_conformal_decal(
            f"NEF_SideLivery_Quarter_{tag}",
            get_bvh(f"Rear_Quarter_{tag}"),
            probe_fn=quarter_probe,
            nu=18, nv=8,
            offset_dist=0.0022,
            outward_hint=out_x,
            mat=mats["side_quarter"],
            col=col_livery,
            parent=root,
            flange_depth=0.0040,
        )

    # 4. REAR BUMPER: High-visibility DIN 30710 diagonal fluorescent signal-red & white chevrons
    # Covers Z = 0.280 .. 0.468 across full rear bumper face (X = -0.76 .. +0.76, aspect 8.0:1)
    bvh_rb = get_bvh("Rear_Bumper_White")

    def rb_chevron_probe(u, v):
        x = -0.80 + u * 1.60
        z = 0.280 + v * (0.468 - 0.280)
        y = -2.48 + 0.14 * ((abs(x) / 0.80) ** 2.4)
        return Vector((x, y, z))

    def rb_hint(pt):
        return Vector((pt.x * 0.35, -1.0, 0.02)).normalized()

    make_projected_conformal_decal(
        "NEF_RearBumper_DiagonalChevrons",
        bvh_rb,
        probe_fn=rb_chevron_probe,
        nu=36, nv=7,
        offset_dist=0.0026,
        outward_hint=rb_hint,
        mat=mats["rear_chevrons"],
        col=col_livery,
        parent=root,
        flange_depth=0.0044,
    )

    # 5. TAILGATE: Left 'NOTARZT' & Right '112 +' fluorescent signal-red panels flanking BMW roundel
    # Parented directly to Trunk_Pivot so they lift smoothly with the opening tailgate!
    bvh_tg = get_bvh("Trunk_Lower_OuterSkin")
    out_rear = Vector((0.0, -1.0, 0.14)).normalized()

    # Left tailgate panel: X = -0.575 .. -0.072, Z = 0.795 .. 0.913 (0.503 m x 0.118 m -> 4.26:1)
    make_projected_conformal_decal(
        "NEF_Tailgate_Notarzt_L",
        bvh_tg,
        probe_fn=lambda u, v: (-0.575 + u * (-0.072 - (-0.575)), -2.42, 0.795 + v * (0.913 - 0.795)),
        nu=18, nv=6,
        offset_dist=0.0024,
        outward_hint=out_rear,
        mat=mats["tailgate_notarzt"],
        col=col_livery,
        parent=trunk_piv,
        flange_depth=0.0042,
    )

    # Right tailgate panel: X = +0.072 .. +0.575, Z = 0.795 .. 0.913 (0.503 m x 0.118 m -> 4.26:1)
    make_projected_conformal_decal(
        "NEF_Tailgate_112_R",
        bvh_tg,
        probe_fn=lambda u, v: (0.072 + u * (0.575 - 0.072), -2.42, 0.795 + v * (0.913 - 0.795)),
        nu=18, nv=6,
        offset_dist=0.0024,
        outward_hint=out_rear,
        mat=mats["tailgate_112"],
        col=col_livery,
        parent=trunk_piv,
        flange_depth=0.0042,
    )
    print("[NEF LIVERY] Built conformal hood, bumper, side waist, rear chevron, and tailgate liveries.")


# =============================================================================
# Step 4: Emergency Lighting (Roof Lightbar, Rear Corner Beacons, Grille Flashers)
# =============================================================================

def _make_aerodynamic_dome_mesh(name, x_in, x_out, y_half, z_bot, z_top, mat, col, parent):
    """
    Create a smooth, tapered, rounded aerodynamic blue polycarbonate lightbar dome
    spanning [x_in, x_out] along X (supports either left or right side cleanly).
    """
    x0, x1 = min(x_in, x_out), max(x_in, x_out)
    is_left = x_out < x_in
    bm = bmesh.new()

    nx = 14
    n_prof = 18  # closed rounded aerodynamic cross-section in YZ plane
    rings = []
    for ix in range(nx):
        tx = ix / (nx - 1)
        x = x0 + (x1 - x0) * tx
        # Taper softly at the outer tip for authentic Hella RTK 6 / Haensch DBS profile
        outer_frac = (1.0 - tx) if is_left else tx
        if outer_frac > 0.72:
            k = (outer_frac - 0.72) / 0.28
            scale_y = 1.0 - 0.26 * (k ** 1.8)
            scale_z = 1.0 - 0.24 * (k ** 1.8)
        else:
            scale_y = 1.0
            scale_z = 1.0

        zc = 0.5 * (z_bot + z_top)
        hz = 0.5 * (z_top - z_bot) * scale_z
        hy = y_half * scale_y

        ring = []
        for ip in range(n_prof):
            ang = 2.0 * math.pi * ip / n_prof
            ca, sa = math.cos(ang), math.sin(ang)
            # Superellipse cross-section: flat-ish bottom & top, sleek rounded front/rear lens edges
            sy = math.copysign(abs(ca) ** 0.58, ca) * hy
            sz = math.copysign(abs(sa) ** 0.62, sa) * hz
            # Keep bottom flush with z_bot across inner mounting span
            pz = max(z_bot, zc + sz) if sa < -0.35 else (zc + sz)
            ring.append(bm.verts.new(Vector((x, sy, pz))))
        rings.append(ring)

    for ix in range(nx - 1):
        r0, r1 = rings[ix], rings[ix + 1]
        for ip in range(n_prof):
            ip2 = (ip + 1) % n_prof
            bm.faces.new((r0[ip], r1[ip], r1[ip2], r0[ip2]))

    # Cap inner and outer ends cleanly
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    return finalize_bmesh_object(name, bm, mat, col, parent=parent, smooth=True)


def build_emergency_lighting(mats, root, col_lights):
    """
    Build the complete German NEF blue emergency lighting suite:
    1. Roof blue lightbar (`Lightbar` Empty pivot) with sturdy rail-clamp feet
       wrapping directly onto `Roof_Rail_Bar_L` and `Roof_Rail_Bar_R`,
       translucent glowing blue domes (`BlueBeacon_L`, `BlueBeacon_R`) with
       internal rotating reflectors & glowing LED emitter cores, and an
       illuminated white `NOTARZT` center module + roof power cable gland.
    2. Rear roof-corner blue flasher beacons (`RearBeacon_L`, `RearBeacon_R`)
       seated directly onto the rear ends of both roof rails (clear of open tailgate).
    3. Twin front BMW kidney-grille blue flashers (`GrilleFlash_L`, `GrilleFlash_R`)
       mounted solidly onto the kidney grille backing & slats.
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()

    mat_rubber = bpy.data.materials.get("rubber_black") or mats["dark_anodized"]
    mat_black = bpy.data.materials.get("trim_black_matte") or mats["dark_anodized"]
    mat_chrome = bpy.data.materials.get("chrome") or mats["brushed_silver"]
    mat_mirror = bpy.data.materials.get("mirror_chrome") or mats["brushed_silver"]

    # Query exact Roof_Rail_Bar_L / R and Roof_Rear_Panel height at Y = -0.580
    y_bar = -0.580
    bvh_rail_l = build_world_bvh(bpy.data.objects["Roof_Rail_Bar_L"], deps)
    bvh_rail_r = build_world_bvh(bpy.data.objects["Roof_Rail_Bar_R"], deps)
    bvh_roof = build_world_bvh(bpy.data.objects["Roof_Rear_Panel"], deps)

    hit_rl = bvh_rail_l.find_nearest(Vector((-0.56, y_bar, 1.52)))[0]
    hit_rr = bvh_rail_r.find_nearest(Vector((0.56, y_bar, 1.52)))[0]
    hit_rf = bvh_roof.find_nearest(Vector((0.0, y_bar, 1.52)))[0]

    # Exact rail tube top & center Z at Y = -0.580
    z_rail_top = 0.5 * (hit_rl.z + hit_rr.z)          # ~1.486
    x_rail_mag = 0.5 * (abs(hit_rl.x) + abs(hit_rr.x))  # ~0.554
    z_rail_ctr = z_rail_top - 0.0135                  # rail tube radius = 0.0135 m
    z_pivot = z_rail_top + 0.016                      # ~1.502 (base of lightbar deck)

    # --- 1. ROOF LIGHTBAR (`Lightbar` Empty pivot) ---
    lb_piv = make_empty("Lightbar", location=(0.0, y_bar, z_pivot), col=col_lights, parent=root, size=0.06)

    # Heavy-duty anodized aluminum base deck (spans cleanly across both roof rails)
    make_box(
        "Lightbar_BaseChassis",
        size=(1.190, 0.238, 0.024),
        location=(0.0, 0.0, 0.012),
        bevel=0.005,
        mat=mats["lightbar_alu"],
        col=col_lights,
        parent=lb_piv,
    )
    make_box(
        "Lightbar_LowerTrimSkirt",
        size=(1.160, 0.210, 0.012),
        location=(0.0, 0.0, 0.000),
        bevel=0.003,
        mat=mats["dark_anodized"],
        col=col_lights,
        parent=lb_piv,
    )

    # Roof Rail Mounting Feet clamping solidly around Roof_Rail_Bar_L & Roof_Rail_Bar_R (0 floating parts!)
    z_rail_local = z_rail_ctr - z_pivot  # negative (~ -0.0295 m)
    for side, tag in [(-1, "L"), (1, "R")]:
        x_ft = side * x_rail_mag
        # Upper mounting stanchion bridging lightbar chassis to rail clamp
        h_stanchion = abs(z_rail_local) + 0.012
        make_box(
            f"Lightbar_MountFoot_{tag}",
            size=(0.056, 0.142, h_stanchion),
            location=(x_ft, 0.0, 0.004 - h_stanchion * 0.5 + 0.006),
            bevel=0.005,
            mat=mats["dark_anodized"],
            col=col_lights,
            parent=lb_piv,
        )
        # Contoured lower jaw clamping snugly UNDER the roof rail tube (BVH guaranteed contact!)
        make_box(
            f"Lightbar_RailClampJaw_{tag}",
            size=(0.062, 0.150, 0.036),
            location=(x_ft, 0.0, z_rail_local),
            bevel=0.006,
            mat=mat_rubber,
            col=col_lights,
            parent=lb_piv,
        )
        # Outer clamp bolt heads for crisp industrial detail
        for dy_b, btag in [(-0.048, "R"), (0.048, "F")]:
            make_cylinder(
                f"Lightbar_ClampBolt_{tag}_{btag}",
                radius=0.005,
                depth=0.010,
                segments=10,
                axis="X",
                location=(x_ft + side * 0.032, dy_b, z_rail_local + 0.002),
                mat=mat_chrome,
                col=col_lights,
                parent=lb_piv,
            )

    # Authentic center power cable grommet connecting lightbar cleanly down into Roof_Rear_Panel
    z_roof_local = hit_rf.z - z_pivot
    make_cylinder(
        "Lightbar_RoofCableGrommet",
        radius=0.022,
        depth=0.016,
        segments=18,
        axis="Z",
        location=(0.0, 0.0, z_roof_local + 0.003),
        bevel=0.004,
        mat=mat_rubber,
        col=col_lights,
        parent=lb_piv,
    )
    make_cylinder(
        "Lightbar_PowerCableConduit",
        radius=0.010,
        depth=abs(z_roof_local) + 0.012,
        segments=14,
        axis="Z",
        location=(0.0, 0.0, 0.5 * z_roof_local),
        mat=mat_black,
        col=col_lights,
        parent=lb_piv,
    )

    # White illuminated NOTARZT Center Module (X in [-0.255, +0.255])
    make_box(
        "Lightbar_CenterHousing",
        size=(0.510, 0.244, 0.104),
        location=(0.0, 0.0, 0.072),
        bevel=0.010,
        mat=mats["lightbar_housing_white"],
        col=col_lights,
        parent=lb_piv,
    )
    make_box(
        "Lightbar_CenterTopCap",
        size=(0.516, 0.212, 0.014),
        location=(0.0, 0.0, 0.123),
        bevel=0.005,
        mat=mats["lightbar_alu"],
        col=col_lights,
        parent=lb_piv,
    )
    # Acoustic siren speaker louver ribs on top of center module
    for idx_s in range(5):
        xs_rib = -0.14 + idx_s * 0.07
        make_box(
            f"Lightbar_SirenLouver_{idx_s + 1}",
            size=(0.044, 0.070, 0.008),
            location=(xs_rib, 0.0, 0.130),
            bevel=0.002,
            mat=mats["dark_anodized"],
            col=col_lights,
            parent=lb_piv,
        )

    # Illuminated front & rear 'NOTARZT' sign panels (recessed cleanly onto center module faces)
    # Front face (+Y): viewed from +Y -> BL is +X, BR is -X -> normal points +Y
    make_uv_quad_panel(
        "Lightbar_NotarztFace_Front",
        [
            ( 0.242,  0.1235, 0.025),
            (-0.242,  0.1235, 0.025),
            (-0.242,  0.1235, 0.118),
            ( 0.242,  0.1235, 0.118),
        ],
        mat=mats["lightbar_notarzt_glow"],
        col=col_lights,
        parent=lb_piv,
    )
    # Rear face (-Y): viewed from -Y -> BL is -X, BR is +X -> normal points -Y
    make_uv_quad_panel(
        "Lightbar_NotarztFace_Rear",
        [
            (-0.242, -0.1235, 0.025),
            ( 0.242, -0.1235, 0.025),
            ( 0.242, -0.1235, 0.118),
            (-0.242, -0.1235, 0.118),
        ],
        mat=mats["lightbar_notarzt_glow"],
        col=col_lights,
        parent=lb_piv,
    )

    # Translucent Glowing Blue Domes (`BlueBeacon_L`, `BlueBeacon_R`) + Internal Reflectors & LED Cores
    for side, tag in [(-1, "L"), (1, "R")]:
        # Black rubber seal collar separating center module from blue dome
        make_box(
            f"Lightbar_Gasket_{tag}",
            size=(0.018, 0.248, 0.106),
            location=(side * 0.256, 0.0, 0.072),
            bevel=0.004,
            mat=mat_rubber,
            col=col_lights,
            parent=lb_piv,
        )
        # Internal mounting deck inside the blue dome
        make_box(
            f"BlueBeacon_InnerDeck_{tag}",
            size=(0.310, 0.185, 0.016),
            location=(side * 0.430, 0.0, 0.028),
            bevel=0.003,
            mat=mats["dark_anodized"],
            col=col_lights,
            parent=lb_piv,
        )
        # Internal chrome parabolic reflector cup + intense glowing blue LED/strobe core
        cx_b = side * 0.445
        make_cylinder(
            f"BlueBeacon_Reflector_{tag}",
            radius=0.056,
            depth=0.058,
            segments=24,
            axis="Z",
            location=(cx_b, 0.0, 0.062),
            bevel=0.004,
            mat=mat_mirror,
            col=col_lights,
            parent=lb_piv,
        )
        make_cylinder(
            f"BlueBeacon_LEDCore_{tag}",
            radius=0.036,
            depth=0.068,
            segments=20,
            axis="Z",
            location=(cx_b, 0.0, 0.068),
            bevel=0.006,
            mat=mats["blue_led_core"],
            col=col_lights,
            parent=lb_piv,
        )
        # Secondary front & rear directional LED strobe modules seated solidly on internal deck
        for dy_s, stag in [(0.078, "F"), (-0.078, "R")]:
            make_box(
                f"BlueBeacon_LEDStrip_{tag}_{stag}",
                size=(0.240, 0.024, 0.056),
                location=(side * 0.420, dy_s, 0.060),
                bevel=0.004,
                mat=mats["blue_led_core"],
                col=col_lights,
                parent=lb_piv,
            )
        # Translucent glowing aerodynamic blue polycarbonate dome (exact requested names!)
        _make_aerodynamic_dome_mesh(
            f"BlueBeacon_{tag}",
            x_in=side * 0.258,
            x_out=side * 0.625,
            y_half=0.128,
            z_bot=0.020,
            z_top=0.124,
            mat=mats["blue_dome"],
            col=col_lights,
            parent=lb_piv,
        )

    # --- 2. REAR ROOF CORNER BLUE FLASHER BEACONS (`RearBeacon_L`, `RearBeacon_R`) ---
    # Mounted cleanly on the rear section of Roof_Rail_Bar_L/R at Y = -1.860
    # (safely ahead of Trunk_Pivot at Y = -2.033 so open tailgate clears cleanly!)
    y_rb = -1.860
    for side, tag, bvh_r in [(-1, "L", bvh_rail_l), (1, "R", bvh_rail_r)]:
        hit_r = bvh_r.find_nearest(Vector((side * 0.55, y_rb, 1.52)))[0]
        xr_b = hit_r.x
        zr_top = hit_r.z
        # Contoured black aluminum clamp base wrapping solidly onto rear roof rail
        make_box(
            f"RearBeacon_ClampBase_{tag}",
            size=(0.056, 0.118, 0.040),
            location=(xr_b, y_rb, zr_top - 0.004),
            bevel=0.007,
            mat=mats["dark_anodized"],
            col=col_lights,
            parent=root,
        )
        # Rubber weather collar
        make_cylinder(
            f"RearBeacon_Collar_{tag}",
            radius=0.044,
            depth=0.016,
            segments=24,
            axis="Z",
            location=(xr_b, y_rb, zr_top + 0.018),
            bevel=0.003,
            mat=mat_rubber,
            col=col_lights,
            parent=root,
        )
        # Glowing internal blue LED flasher core
        make_cylinder(
            f"RearBeacon_LEDCore_{tag}",
            radius=0.024,
            depth=0.042,
            segments=18,
            axis="Z",
            location=(xr_b, y_rb, zr_top + 0.044),
            bevel=0.005,
            mat=mats["blue_led_core"],
            col=col_lights,
            parent=root,
        )
        # Translucent glowing blue aerodynamic beacon dome
        make_cylinder(
            f"RearBeacon_{tag}",
            radius=0.042,
            depth=0.062,
            segments=26,
            axis="Z",
            location=(xr_b, y_rb, zr_top + 0.050),
            bevel=0.016,
            mat=mats["blue_dome"],
            col=col_lights,
            parent=root,
        )

    # --- 3. TWIN FRONT GRILLE BLUE FLASHERS (`GrilleFlash_L`, `GrilleFlash_R`) ---
    # Mounted cleanly inside the twin BMW E39 kidney grilles (Hänsch Sputnik style)
    for side, tag in [(-1, "L"), (1, "R")]:
        bvh_kb = build_world_bvh(bpy.data.objects[f"BMW_Kidney_Backing_{tag}"], deps)
        cx_g = side * 0.168
        cz_g = 0.648
        hit_kb = bvh_kb.find_nearest(Vector((cx_g, 2.45, cz_g)))[0]
        y_back = hit_kb.y  # ~2.362
        yaw_g = -side * 0.08

        # Black anodized mounting housing anchored straight into kidney backing & slats
        make_box(
            f"GrilleFlash_Housing_{tag}",
            size=(0.118, 0.036, 0.044),
            location=(cx_g, y_back + 0.008, cz_g),
            rotation=(0.0, 0.0, yaw_g),
            bevel=0.005,
            mat=mats["dark_anodized"],
            col=col_lights,
            parent=root,
        )
        # Chrome micro-reflector tray inside housing
        make_box(
            f"GrilleFlash_Reflector_{tag}",
            size=(0.102, 0.012, 0.030),
            location=(cx_g, y_back + 0.022, cz_g),
            rotation=(0.0, 0.0, yaw_g),
            bevel=0.002,
            mat=mat_mirror,
            col=col_lights,
            parent=root,
        )
        # 4 bright glowing blue LED diodes per grille flasher
        for idx_d in range(4):
            dx_d = -0.034 + idx_d * (0.068 / 3.0)
            px = cx_g + dx_d * math.cos(yaw_g)
            py = (y_back + 0.027) + dx_d * math.sin(yaw_g)
            make_cylinder(
                f"GrilleFlash_LED_{tag}_{idx_d + 1}",
                radius=0.0065,
                depth=0.008,
                segments=12,
                axis="Y",
                location=(px, py, cz_g),
                rotation=(0.0, 0.0, yaw_g),
                mat=mats["blue_led_core"],
                col=col_lights,
                parent=root,
            )
        # Translucent glowing blue polycarbonate lens cover (exact requested names!)
        make_box(
            f"GrilleFlash_{tag}",
            size=(0.108, 0.014, 0.036),
            location=(cx_g, y_back + 0.028, cz_g),
            rotation=(0.0, 0.0, yaw_g),
            bevel=0.004,
            mat=mats["blue_dome"],
            col=col_lights,
            parent=root,
        )

    print("[NEF LIGHTS] Built Lightbar (BlueBeacon_L/R + NOTARZT center), RearBeacon_L/R, and GrilleFlash_L/R.")


# =============================================================================
# Step 5: Detailed Medical Emergency Gear Seated Cleanly on Estate Trunk Floor
# =============================================================================

def build_trunk_medical_gear(mats, root, col_gear):
    """
    Build detailed German NEF medical emergency gear resting solidly on the
    BMW E39 Touring rear estate load floor (`Trunk_Touring_LoadFloor`, top Z = 0.568):
    - Heavy-duty aluminum-edged non-slip floor equipment tray (`NEF_Trunk_EquipmentMat`)
    - Back-Left:  Red/silver emergency medical case (`Notfallkoffer`)
    - Back-Right: Yellow/grey ECG defibrillator monitor (`Defibrillator`) with live screen & paddles
    - Front-Left: White medical oxygen cylinder (`Oxygen_Cylinder`) in steel cradle (`Oxygen_Cradle`)
    - Front-Right: DIN 13164 German First-Aid Kit (`FirstAid_Kit`)
    Every item overlaps its supporting floor tray by 1.5-2.0 mm -> 0 floating parts!
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    floor_obj = bpy.data.objects["Trunk_Touring_LoadFloor"]
    bvh_floor = build_world_bvh(floor_obj, deps)
    hit_fl = bvh_floor.find_nearest(Vector((0.0, -1.70, 0.80)))[0]
    z_floor_top = hit_fl.z  # ~0.568

    mat_black = bpy.data.materials.get("trim_black_matte") or mats["dark_anodized"]
    mat_rubber = bpy.data.materials.get("rubber_black") or mats["tray_rubber"]
    mat_chrome = bpy.data.materials.get("chrome") or mats["brushed_silver"]

    # --- 0. HEAVY-DUTY NEF TRUNK EQUIPMENT FLOOR TRAY ---
    # Overlaps Trunk_Touring_LoadFloor by 2 mm -> 0.0 mm BVH distance!
    tray_thick = 0.012
    z_deck = z_floor_top + tray_thick - 0.002  # Top surface of equipment tray = ~0.578
    make_box(
        "NEF_Trunk_EquipmentMat",
        size=(0.940, 0.880, tray_thick),
        location=(0.0, -1.700, z_deck - tray_thick * 0.5),
        bevel=0.003,
        mat=mats["tray_rubber"],
        col=col_gear,
        parent=root,
    )
    # Brushed aluminum perimeter frame rails on the equipment tray
    for side, tag in [(-1, "L"), (1, "R")]:
        make_box(
            f"NEF_Trunk_TrayRail_{tag}",
            size=(0.018, 0.884, 0.020),
            location=(side * 0.464, -1.700, z_deck + 0.004),
            bevel=0.003,
            mat=mats["brushed_silver"],
            col=col_gear,
            parent=root,
        )
    make_box(
        "NEF_Trunk_TrayLip_Rear",
        size=(0.944, 0.020, 0.018),
        location=(0.0, -2.134, z_deck + 0.003),
        bevel=0.003,
        mat=mats["brushed_silver"],
        col=col_gear,
        parent=root,
    )

    # --- 1. RED/SILVER EMERGENCY MEDICAL CASE (`Notfallkoffer`) — Back-Left ---
    # Standing upright facing -Y (rearward) so red shell, silver frame, latches & label face open tailgate!
    nk_x, nk_y = -0.235, -1.460
    nk_w, nk_d, nk_h = 0.410, 0.165, 0.295
    z_nk_bot = z_deck + 0.008  # Base of shell sits on 4 rubber feet contacting z_deck

    # 4 rubber feet extending 2 mm into tray (0 floating!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            make_box(
                f"Notfallkoffer_Foot_{'L' if sx < 0 else 'R'}_{'F' if sy > 0 else 'R'}",
                size=(0.042, 0.038, 0.014),
                location=(nk_x + sx * (nk_w * 0.38), nk_y + sy * (nk_d * 0.34), z_deck + 0.004),
                bevel=0.003,
                mat=mat_rubber,
                col=col_gear,
                parent=root,
            )

    # Main red molded ABS/aluminum hardshell body (`Notfallkoffer`)
    make_box(
        "Notfallkoffer",
        size=(nk_w, nk_d, nk_h),
        location=(nk_x, nk_y, z_nk_bot + nk_h * 0.5),
        bevel=0.012,
        mat=mats["case_red"],
        col=col_gear,
        parent=root,
    )
    # Center silver aluminum clamshell seam & perimeter extrusion trim
    make_box(
        "Notfallkoffer_AluCenterRim",
        size=(nk_w + 0.008, 0.026, nk_h + 0.008),
        location=(nk_x, nk_y, z_nk_bot + nk_h * 0.5),
        bevel=0.004,
        mat=mats["brushed_silver"],
        col=col_gear,
        parent=root,
    )
    # 8 brushed silver protective corner bumpers
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                make_box(
                    f"Notfallkoffer_Corner_{'L' if sx < 0 else 'R'}{'F' if sy > 0 else 'R'}{'T' if sz > 0 else 'B'}",
                    size=(0.044, 0.044, 0.044),
                    location=(
                        nk_x + sx * (nk_w * 0.5 - 0.016),
                        nk_y + sy * (nk_d * 0.5 - 0.016),
                        z_nk_bot + nk_h * 0.5 + sz * (nk_h * 0.5 - 0.016),
                    ),
                    bevel=0.007,
                    mat=mats["brushed_silver"],
                    col=col_gear,
                    parent=root,
                )
    # Dual chrome flip latches on top edge
    for sx, ltag in [(-1, "L"), (1, "R")]:
        make_box(
            f"Notfallkoffer_Latch_{ltag}",
            size=(0.038, 0.042, 0.018),
            location=(nk_x + sx * 0.125, nk_y, z_nk_bot + nk_h + 0.006),
            bevel=0.003,
            mat=mat_chrome,
            col=col_gear,
            parent=root,
        )
    # Ergonomic top carry handle (two side posts + arched grip bar)
    for sx, htag in [(-1, "L"), (1, "R")]:
        make_box(
            f"Notfallkoffer_HandlePost_{htag}",
            size=(0.020, 0.028, 0.038),
            location=(nk_x + sx * 0.068, nk_y, z_nk_bot + nk_h + 0.016),
            bevel=0.004,
            mat=mat_black,
            col=col_gear,
            parent=root,
        )
    make_box(
        "Notfallkoffer_HandleGrip",
        size=(0.156, 0.030, 0.022),
        location=(nk_x, nk_y, z_nk_bot + nk_h + 0.036),
        bevel=0.007,
        mat=mat_rubber,
        col=col_gear,
        parent=root,
    )
    # Crisp PIL-textured front identification plate facing -Y (rearward)
    make_box(
        "Notfallkoffer_PlateBacking",
        size=(0.286, 0.006, 0.146),
        location=(nk_x, nk_y - nk_d * 0.5 - 0.001, z_nk_bot + nk_h * 0.54),
        bevel=0.002,
        mat=mats["brushed_silver"],
        col=col_gear,
        parent=root,
    )
    y_nkp = nk_y - nk_d * 0.5 - 0.0045
    zc_nkp = z_nk_bot + nk_h * 0.54
    make_uv_quad_panel(
        "Notfallkoffer_LabelPlate",
        [
            (nk_x - 0.140, y_nkp, zc_nkp - 0.070),
            (nk_x + 0.140, y_nkp, zc_nkp - 0.070),
            (nk_x + 0.140, y_nkp, zc_nkp + 0.070),
            (nk_x - 0.140, y_nkp, zc_nkp + 0.070),
        ],
        mat=mats["notfallkoffer_plate"],
        col=col_gear,
        parent=root,
    )
    # Dual orange retention straps cleanly between the white nameplate (±0.143) and silver corners (±0.167)
    for sx, stag in [(-1, "L"), (1, "R")]:
        make_box(
            f"Notfallkoffer_RetentionStrap_{stag}",
            size=(0.020, nk_d + 0.020, nk_h + 0.020),
            location=(nk_x + sx * 0.155, nk_y, z_deck + (nk_h + 0.020) * 0.5 - 0.002),
            bevel=0.003,
            mat=mats["strap_orange"],
            col=col_gear,
            parent=root,
        )

    # --- 2. YELLOW/GREY DEFIBRILLATOR MONITOR (`Defibrillator`) — Back-Right ---
    # Standing upright facing -Y (slightly angled 10 deg inward so ECG screen faces camera!)
    df_piv = make_empty(
        "Defibrillator_Anchor",
        location=(0.225, -1.465, z_deck),
        rotation=(0.0, 0.0, math.radians(10.0)),
        col=col_gear,
        parent=root,
        size=0.02,
    )
    df_w, df_d, df_h = 0.340, 0.175, 0.282

    # Rugged rescue-yellow lower shock-absorber base overlapping tray by 2 mm
    make_box(
        "Defibrillator_YellowBase",
        size=(df_w + 0.012, df_d + 0.012, 0.038),
        location=(0.0, 0.0, 0.017),
        bevel=0.010,
        mat=mats["defib_yellow"],
        col=col_gear,
        parent=df_piv,
    )
    # Main dark charcoal-grey ruggedized monitor body (`Defibrillator`)
    make_box(
        "Defibrillator",
        size=(df_w, df_d, df_h),
        location=(0.0, 0.0, 0.016 + df_h * 0.5),
        bevel=0.014,
        mat=mats["defib_grey"],
        col=col_gear,
        parent=df_piv,
    )
    # Signature rescue-yellow outer protective roll-cage cheeks (left, right, top arch)
    for sx, stag in [(-1, "L"), (1, "R")]:
        make_box(
            f"Defibrillator_YellowBumper_{stag}",
            size=(0.038, df_d + 0.016, df_h + 0.010),
            location=(sx * (df_w * 0.5 - 0.006), 0.0, 0.016 + df_h * 0.5),
            bevel=0.012,
            mat=mats["defib_yellow"],
            col=col_gear,
            parent=df_piv,
        )
    make_box(
        "Defibrillator_YellowTopBar",
        size=(df_w + 0.016, df_d + 0.012, 0.032),
        location=(0.0, 0.0, 0.016 + df_h - 0.004),
        bevel=0.010,
        mat=mats["defib_yellow"],
        col=col_gear,
        parent=df_piv,
    )
    # Integrated carry handle arch above yellow top bar
    for sx, htag in [(-1, "L"), (1, "R")]:
        make_box(
            f"Defibrillator_HandlePost_{htag}",
            size=(0.024, 0.032, 0.044),
            location=(sx * 0.088, 0.0, 0.016 + df_h + 0.024),
            bevel=0.005,
            mat=mats["defib_yellow"],
            col=col_gear,
            parent=df_piv,
        )
    make_box(
        "Defibrillator_HandleGrip",
        size=(0.200, 0.036, 0.026),
        location=(0.0, 0.0, 0.016 + df_h + 0.044),
        bevel=0.009,
        mat=mat_rubber,
        col=col_gear,
        parent=df_piv,
    )

    # Recessed backlit ECG monitor bezel & glowing live waveform screen (facing -Y)
    make_box(
        "Defibrillator_ScreenBezel",
        size=(0.214, 0.012, 0.168),
        location=(-0.030, -df_d * 0.5 - 0.002, 0.016 + df_h * 0.54),
        bevel=0.004,
        mat=mat_black,
        col=col_gear,
        parent=df_piv,
    )
    y_scr = -df_d * 0.5 - 0.0085
    zc_scr = 0.016 + df_h * 0.54
    make_uv_quad_panel(
        "Defibrillator_ECGScreen",
        [
            (-0.030 - 0.098, y_scr, zc_scr - 0.074),
            (-0.030 + 0.098, y_scr, zc_scr - 0.074),
            (-0.030 + 0.098, y_scr, zc_scr + 0.074),
            (-0.030 - 0.098, y_scr, zc_scr + 0.074),
        ],
        mat=mats["defib_screen"],
        col=col_gear,
        parent=df_piv,
    )

    # Right-side control column: energy rotary dial, red SHOCK button, status buttons
    make_cylinder(
        "Defibrillator_RotaryDial",
        radius=0.022,
        depth=0.018,
        segments=20,
        axis="Y",
        location=(0.112, -df_d * 0.5 - 0.006, 0.016 + df_h * 0.68),
        bevel=0.004,
        mat=mats["defib_yellow"],
        col=col_gear,
        parent=df_piv,
    )
    make_box(
        "Defibrillator_ShockButton",
        size=(0.042, 0.014, 0.028),
        location=(0.112, -df_d * 0.5 - 0.005, 0.016 + df_h * 0.44),
        bevel=0.004,
        mat=mats["signal_red"],
        col=col_gear,
        parent=df_piv,
    )
    make_box(
        "Defibrillator_ChargeButton",
        size=(0.042, 0.014, 0.024),
        location=(0.112, -df_d * 0.5 - 0.005, 0.016 + df_h * 0.28),
        bevel=0.004,
        mat=mats["medical_green"],
        col=col_gear,
        parent=df_piv,
    )

    # Twin docked defibrillator shock paddles + coiled lead cables on left & right holsters
    for sx, ptag in [(-1, "L"), (1, "R")]:
        px_pad = sx * (df_w * 0.5 + 0.022)
        make_box(
            f"Defibrillator_PaddlePlate_{ptag}",
            size=(0.032, 0.092, 0.095),
            location=(px_pad, -0.010, 0.145),
            bevel=0.006,
            mat=mats["brushed_silver"],
            col=col_gear,
            parent=df_piv,
        )
        make_box(
            f"Defibrillator_PaddleGrip_{ptag}",
            size=(0.036, 0.068, 0.076),
            location=(px_pad + sx * 0.014, -0.010, 0.155),
            bevel=0.008,
            mat=mats["case_red"],
            col=col_gear,
            parent=df_piv,
        )
        # Lead cable curving cleanly from paddle into defibrillator side port
        make_tube_along_points(
            f"Defibrillator_PaddleCable_{ptag}",
            [
                (px_pad + sx * 0.010, -0.010, 0.115),
                (px_pad + sx * 0.016, -0.035, 0.082),
                (px_pad - sx * 0.012, -0.042, 0.062),
                (sx * (df_w * 0.5 - 0.012), -0.038, 0.062),
            ],
            radius=0.0055,
            segments=8,
            mat=mat_rubber,
            col=col_gear,
            parent=df_piv,
        )

    # --- 3. WHITE MEDICAL OXYGEN CYLINDER IN CRADLE (`Oxygen_Cylinder` + `Oxygen_Cradle`) — Front-Left ---
    # Low-profile horizontal mounting across front-left of trunk so it never blocks Notfallkoffer behind it!
    o2_x, o2_y = -0.215, -1.915
    o2_r = 0.058
    o2_body_len = 0.340
    z_o2_ctr = z_deck + 0.072  # ~0.650 (top at ~0.708 -> low, sleek foreground hero!)

    # Heavy-duty steel mounting cradle plate bolted solidly to trunk equipment tray
    make_box(
        "Oxygen_Cradle",
        size=(0.355, 0.155, 0.014),
        location=(o2_x, o2_y, z_deck + 0.005),
        bevel=0.003,
        mat=mats["dark_anodized"],
        col=col_gear,
        parent=root,
    )
    # Dual curved U-saddles + quick-release clamping rings holding cylinder tightly
    for dx_c, ctag in [(-0.115, "L"), (0.115, "R")]:
        cx_c = o2_x + dx_c
        make_box(
            f"Oxygen_Cradle_Support_{ctag}",
            size=(0.034, 0.132, 0.052),
            location=(cx_c, o2_y, z_deck + 0.032),
            bevel=0.005,
            mat=mats["dark_anodized"],
            col=col_gear,
            parent=root,
        )
        # Circular retention clamp strap wrapping cleanly around oxygen cylinder
        strap_pts = []
        n_st = 20
        for k in range(n_st):
            ang = 2.0 * math.pi * k / n_st
            strap_pts.append(Vector((cx_c, o2_y + (o2_r + 0.003) * math.cos(ang), z_o2_ctr + (o2_r + 0.003) * math.sin(ang))))
        make_tube_along_points(
            f"Oxygen_Cradle_StrapRing_{ctag}",
            strap_pts,
            radius=0.0065,
            segments=8,
            closed=True,
            mat=mat_rubber,
            col=col_gear,
            parent=root,
        )

    # White EN 1089-3 medical oxygen cylinder body (`Oxygen_Cylinder`) with hemispherical shoulder dome!
    bm_o2 = bmesh.new()
    # Build lathe profile along X: flat base at x=-0.195, cylindrical body to +0.115, rounded dome to +0.190
    prof_xr = [
        (-0.195, 0.0001),
        (-0.195, o2_r * 0.88),
        (-0.185, o2_r),
        ( 0.105, o2_r),
        ( 0.128, o2_r * 0.94),
        ( 0.150, o2_r * 0.78),
        ( 0.168, o2_r * 0.54),
        ( 0.182, o2_r * 0.30),
        ( 0.196, 0.015),
        ( 0.196, 0.0001),
    ]
    n_seg_o2 = 28
    o2_rings = []
    for px, pr in prof_xr:
        ring = []
        for s in range(n_seg_o2):
            ang = 2.0 * math.pi * s / n_seg_o2
            ring.append(bm_o2.verts.new(Vector((o2_x + px, o2_y + pr * math.cos(ang), z_o2_ctr + pr * math.sin(ang)))))
        o2_rings.append(ring)
    for ir in range(len(o2_rings) - 1):
        r0, r1 = o2_rings[ir], o2_rings[ir + 1]
        for s in range(n_seg_o2):
            s2 = (s + 1) % n_seg_o2
            bm_o2.faces.new((r0[s], r1[s], r1[s2], r0[s2]))
    finalize_bmesh_object("Oxygen_Cylinder", bm_o2, mats["o2_white"], col_gear, parent=root, smooth=True)

    # Curved medical O2 identification label centered cleanly between the two cradle rings!
    bm_lbl = bmesh.new()
    uv_lbl = bm_lbl.loops.layers.uv.new("UVMap")
    nu_l, nv_l = 12, 14
    lbl_verts = []
    for iv in range(nv_l):
        # Angle wraps cleanly around top-rear quadrant facing the open trunk camera (-Y and +Z)
        ang = math.radians(172.0 - 128.0 * (iv / (nv_l - 1)))
        row = []
        for iu in range(nu_l):
            px = o2_x - 0.105 + 0.210 * (iu / (nu_l - 1))
            py = o2_y + (o2_r + 0.0018) * math.cos(ang)
            pz = z_o2_ctr + (o2_r + 0.0018) * math.sin(ang)
            row.append(bm_lbl.verts.new(Vector((px, py, pz))))
        lbl_verts.append(row)
    for iv in range(nv_l - 1):
        vf0 = iv / (nv_l - 1)
        vf1 = (iv + 1) / (nv_l - 1)
        for iu in range(nu_l - 1):
            uf0 = iu / (nu_l - 1)
            uf1 = (iu + 1) / (nu_l - 1)
            f = bm_lbl.faces.new((lbl_verts[iv][iu], lbl_verts[iv][iu + 1], lbl_verts[iv + 1][iu + 1], lbl_verts[iv + 1][iu]))
            for loop, uv in zip(f.loops, ((uf0, vf0), (uf1, vf0), (uf1, vf1), (uf0, vf1))):
                loop[uv_lbl].uv = uv
    m_lbl = bpy.data.meshes.new("Oxygen_Cylinder_Label")
    bm_lbl.to_mesh(m_lbl)
    bm_lbl.free()
    set_smooth_shading(m_lbl, smooth=True)
    o_lbl = bpy.data.objects.new("Oxygen_Cylinder_Label", m_lbl)
    o_lbl.data.materials.append(mats["o2_label"])
    col_gear.objects.link(o_lbl)
    o_lbl.parent = root

    # Brass/chrome pressure regulator valve, green handwheel, and circular O2 pressure gauge!
    x_val = o2_x + 0.214
    make_cylinder(
        "Oxygen_Valve_Neck",
        radius=0.015,
        depth=0.044,
        segments=18,
        axis="X",
        location=(x_val - 0.010, o2_y, z_o2_ctr),
        mat=mats["brass_valve"],
        col=col_gear,
        parent=root,
    )
    make_box(
        "Oxygen_Regulator_Body",
        size=(0.048, 0.042, 0.044),
        location=(x_val + 0.022, o2_y, z_o2_ctr),
        bevel=0.006,
        mat=mat_chrome,
        col=col_gear,
        parent=root,
    )
    # Green flow-control handwheel
    make_cylinder(
        "Oxygen_Valve_Handwheel",
        radius=0.024,
        depth=0.014,
        segments=16,
        axis="X",
        location=(x_val + 0.052, o2_y, z_o2_ctr),
        bevel=0.003,
        mat=mats["medical_green"],
        col=col_gear,
        parent=root,
    )
    # Circular pressure manometer dial facing -Y toward the open trunk!
    make_cylinder(
        "Oxygen_Gauge_Stem",
        radius=0.006,
        depth=0.024,
        segments=10,
        axis="Z",
        location=(x_val + 0.020, o2_y - 0.004, z_o2_ctr + 0.028),
        mat=mats["brass_valve"],
        col=col_gear,
        parent=root,
    )
    make_cylinder(
        "Oxygen_Gauge_Housing",
        radius=0.026,
        depth=0.018,
        segments=24,
        axis="Y",
        location=(x_val + 0.020, o2_y - 0.004, z_o2_ctr + 0.056),
        bevel=0.003,
        mat=mat_black,
        col=col_gear,
        parent=root,
    )
    # Circular polar-UV pressure manometer dial recessed cleanly inside round gauge bezel!
    gx, gy, gz, gr = x_val + 0.020, o2_y - 0.0138, z_o2_ctr + 0.056, 0.0235
    bm_gd = bmesh.new()
    uv_gd = bm_gd.loops.layers.uv.new("UVMap")
    n_gd = 24
    vc_gd = bm_gd.verts.new(Vector((gx, gy, gz)))
    ring_gd = []
    for k in range(n_gd):
        a = 2.0 * math.pi * k / n_gd
        ring_gd.append(bm_gd.verts.new(Vector((gx + gr * math.cos(a), gy, gz + gr * math.sin(a)))))
    for k in range(n_gd):
        k2 = (k + 1) % n_gd
        a0 = 2.0 * math.pi * k / n_gd
        a1 = 2.0 * math.pi * k2 / n_gd
        f_gd = bm_gd.faces.new((vc_gd, ring_gd[k], ring_gd[k2]))
        f_gd.loops[0][uv_gd].uv = (0.5, 0.5)
        f_gd.loops[1][uv_gd].uv = (0.5 + 0.48 * math.cos(a0), 0.5 + 0.48 * math.sin(a0))
        f_gd.loops[2][uv_gd].uv = (0.5 + 0.48 * math.cos(a1), 0.5 + 0.48 * math.sin(a1))
    m_gd = bpy.data.meshes.new("Oxygen_Gauge_Dial")
    bm_gd.to_mesh(m_gd)
    bm_gd.free()
    set_smooth_shading(m_gd, smooth=False)
    o_gd = bpy.data.objects.new("Oxygen_Gauge_Dial", m_gd)
    o_gd.data.materials.append(mats["o2_gauge"])
    col_gear.objects.link(o_gd)
    o_gd.parent = root

    # --- 4. GERMAN DIN 13164 FIRST-AID KIT (`FirstAid_Kit`) — Front-Right ---
    # Seated flat on the equipment tray right foreground so top lid graphic reads crisply!
    fa_x, fa_y = 0.245, -1.915
    fa_w, fa_d, fa_h = 0.295, 0.195, 0.105
    z_fa_ctr = z_deck + fa_h * 0.5 - 0.002  # overlaps floor tray by 2 mm -> 0 floating!

    make_box(
        "FirstAid_Kit",
        size=(fa_w, fa_d, fa_h),
        location=(fa_x, fa_y, z_fa_ctr),
        bevel=0.010,
        mat=mats["case_red"],
        col=col_gear,
        parent=root,
    )
    # Contrasting white lid seam strip around perimeter
    make_box(
        "FirstAid_Kit_LidSeam",
        size=(fa_w + 0.005, fa_d + 0.005, 0.012),
        location=(fa_x, fa_y, z_deck + fa_h * 0.68),
        bevel=0.002,
        mat=mats["o2_white"],
        col=col_gear,
        parent=root,
    )
    # Dual black front clasp clips facing -Y
    for sx, ctag in [(-1, "L"), (1, "R")]:
        make_box(
            f"FirstAid_Kit_Clasp_{ctag}",
            size=(0.032, 0.014, 0.034),
            location=(fa_x + sx * 0.088, fa_y - fa_d * 0.5 - 0.004, z_deck + fa_h * 0.66),
            bevel=0.003,
            mat=mat_black,
            col=col_gear,
            parent=root,
        )
    # Molded carry handle on rear-facing (-Y) front edge
    make_box(
        "FirstAid_Kit_Handle",
        size=(0.110, 0.026, 0.016),
        location=(fa_x, fa_y - fa_d * 0.5 - 0.010, z_deck + fa_h * 0.44),
        bevel=0.005,
        mat=mat_black,
        col=col_gear,
        parent=root,
    )
    # Crisp PIL-textured DIN 13164 'ERSTE HILFE' top lid label (facing +Z, reads upright from behind trunk!)
    z_lid = z_deck + fa_h - 0.0005
    make_uv_quad_panel(
        "FirstAid_Kit_LidGraphic",
        [
            (fa_x - 0.132, fa_y - 0.082, z_lid),
            (fa_x + 0.132, fa_y - 0.082, z_lid),
            (fa_x + 0.132, fa_y + 0.082, z_lid),
            (fa_x - 0.132, fa_y + 0.082, z_lid),
        ],
        mat=mats["firstaid_lid"],
        col=col_gear,
        parent=root,
    )

    print("[NEF GEAR] Built Notfallkoffer, Defibrillator, Oxygen_Cylinder + Cradle, and FirstAid_Kit on trunk floor.")


# =============================================================================
# Step 6: World-Space BVH Floating-Part Audit
# =============================================================================

def run_world_space_bvh_audit(max_gap_m=0.008):
    """
    Verify every mesh in the model in world coordinates has zero floating or
    disconnected parts (distance to nearest neighbor mesh <= max_gap_m).
    Returns a list of any floating objects found (empty list = PASS).
    """
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.hide_render and not o.name.startswith("Studio_") and not o.name.startswith("Audit_")
    ]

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

    floating = []
    names = list(bvhs.keys())
    pad = max_gap_m * 2.0
    for i, na in enumerate(names):
        bmin_a, bmax_a = bboxes[na]
        bvh_a = bvhs[na]
        connected = False
        min_dist = 999.0
        for j, nb in enumerate(names):
            if i == j:
                continue
            bmin_b, bmax_b = bboxes[nb]
            if (
                bmax_a.x + pad < bmin_b.x or bmin_a.x - pad > bmax_b.x
                or bmax_a.y + pad < bmin_b.y or bmin_a.y - pad > bmax_b.y
                or bmax_a.z + pad < bmin_b.z or bmin_a.z - pad > bmax_b.z
            ):
                continue
            if bvh_a.overlap(bvhs[nb]):
                connected = True
                min_dist = 0.0
                break
            ca = 0.5 * (bmin_a + bmax_a)
            hit = bvhs[nb].find_nearest(ca)
            if hit[0] is not None:
                hit2 = bvh_a.find_nearest(hit[0])
                if hit2[0] is not None:
                    d = (hit[0] - hit2[0]).length
                    if d < min_dist:
                        min_dist = d
                    if d <= max_gap_m:
                        connected = True
                        break
        if not connected and min_dist > max_gap_m:
            floating.append((na, min_dist, bboxes[na]))

    print(f"\n========== WORLD-SPACE BVH AUDIT ({len(names)} MESHES) ==========")
    if not floating:
        print("  [PASS] 0 floating/disconnected objects! Every mesh is solidly attached.")
    else:
        floating.sort(key=lambda t: -t[1])
        print(f"  [FAIL] Found {len(floating)} floating objects (dist > {max_gap_m*1000:.1f} mm):")
        for na, d, (b0, b1) in floating[:40]:
            c = 0.5 * (b0 + b1)
            print(f"    - {na:42s} dist={d*1000:5.1f} mm  center=({c.x:+.3f}, {c.y:+.3f}, {c.z:+.3f})")
    print("===================================================================\n")
    return floating


# =============================================================================
# Step 7: Embedded Studio Setup & Exports
# =============================================================================

def setup_embedded_studio():
    """Embed clean studio lighting, floor, world gradient, and cameras into EM_Doctor_NEF.blend."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.55

    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.48, 0.52, 0.58, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.76, 0.80, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.90
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=44.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = make_pbr_mat(
        "StudioFloor_Mat",
        base_color=(0.18, 0.20, 0.23, 1.0),
        roughness=0.34,
        specular=0.35,
        backface_cull=True,
    )
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    add_area("Studio_Overhead",   ( 0.0,  0.2, 5.0), (0.0,  0.0, 0.7), 235, 4.6, 6.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-4.1,  3.5, 2.2), (0.0,  0.1, 0.6), 330, 3.4, 2.2, (1.00, 0.98, 0.96))
    add_area("Studio_FillFrontR", ( 4.2,  2.8, 2.0), (0.0,  0.1, 0.6), 210, 3.2, 2.0, (0.94, 0.97, 1.00))
    add_area("Studio_RimRear",    ( 3.0, -4.6, 2.3), (0.0, -0.3, 0.7), 260, 3.8, 1.8, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-3.6, -4.0, 1.9), (0.0, -0.3, 0.6), 205, 3.4, 1.8, (0.96, 0.98, 1.00))

    cams = [
        ("Cam_01_Front34",        (-4.55,  4.45, 1.54), (0.0,  0.00, 0.80), 42.0),
        ("Cam_02_Rear34",         ( 4.55, -4.55, 1.58), (0.0, -0.10, 0.80), 42.0),
        ("Cam_03_OpenTrunkGear",  ( 0.32, -3.28, 1.24), (0.0, -1.68, 0.70), 34.0),
        ("Cam_04_SideProfile",    (-6.20,  0.00, 0.92), (0.0,  0.00, 0.84), 52.0),
    ]
    hero = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.04
        cd.clip_end = 120.0
        co = bpy.data.objects.new(cname, cd)
        co.location = Vector(cloc)
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if hero is None:
            hero = co
    scene.camera = hero


def export_clean_glb():
    """Export clean game-ready GLB without studio lights/cameras/floor."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUTPUT_GLB,
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB: {OUTPUT_GLB} ({os.path.getsize(OUTPUT_GLB) / (1024 * 1024):.2f} MB)")


def verify_preserved_pivots():
    """Assert all expected named vehicle pivots and custom driver properties remain intact."""
    required_pivots = [
        "BMW_E39_Touring_Root",
        "Door_FL_Pivot", "Door_FR_Pivot", "Door_RL_Pivot", "Door_RR_Pivot",
        "Hood_Pivot", "Trunk_Pivot",
        "Wheel_FL_Steer_Pivot", "Wheel_FL_Spin_Pivot",
        "Wheel_FR_Steer_Pivot", "Wheel_FR_Spin_Pivot",
        "Wheel_RL_Steer_Pivot", "Wheel_RL_Spin_Pivot",
        "Wheel_RR_Steer_Pivot", "Wheel_RR_Spin_Pivot",
        "SteeringWheel_Pivot",
        "Lightbar",
    ]
    missing = [p for p in required_pivots if bpy.data.objects.get(p) is None]
    if missing:
        raise RuntimeError(f"Missing required pivots: {missing}")

    root = bpy.data.objects["BMW_E39_Touring_Root"]
    required_props = [
        "open_door_FL", "open_door_FR", "open_door_RL", "open_door_RR",
        "open_hood", "open_trunk", "steer_angle_deg", "wheel_spin_deg", "engine_crank_deg",
    ]
    missing_props = [k for k in required_props if k not in root.keys()]
    if missing_props:
        raise RuntimeError(f"Missing required root driver properties: {missing_props}")
    print(f"[PIVOTS] Verified all {len(required_pivots)} named pivots and {len(required_props)} driver properties intact.")


def main():
    # Ensure textures exist (auto-generate if missing)
    if not os.path.exists(os.path.join(TEX_DIR, "nef_defib_screen.png")):
        import generate_nef_textures
        generate_nef_textures.generate_all()

    bpy.ops.wm.open_mainfile(filepath=SOURCE_BLEND)
    strip_driving_school_and_prepare_base()

    root = bpy.data.objects["BMW_E39_Touring_Root"]
    # Reset all poses to neutral closed state for accurate geometry placement & BVH audit
    for k in ("open_door_FL", "open_door_FR", "open_door_RL", "open_door_RR", "open_hood", "open_trunk", "steer_angle_deg"):
        if k in root.keys():
            root[k] = 0.0
    bpy.context.view_layer.update()

    mats = create_nef_materials()
    col_livery = get_or_create_collection("11_NEF_Livery")
    col_lights = get_or_create_collection("12_NEF_Emergency_Lighting")
    col_gear = get_or_create_collection("13_NEF_Trunk_Medical_Gear")

    build_nef_livery(mats, root, col_livery)
    build_emergency_lighting(mats, root, col_lights)
    build_trunk_medical_gear(mats, root, col_gear)

    verify_preserved_pivots()
    floating = run_world_space_bvh_audit(max_gap_m=0.008)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    print(f"[EM_DOCTOR_NEF] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    # 1. Export clean GLB BEFORE adding studio objects!
    export_clean_glb()

    # 2. Add studio lighting & cameras, pack all PIL textures, and save EM_Doctor_NEF.blend
    setup_embedded_studio()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUTPUT_BLEND)
    print(f"[SAVED] {OUTPUT_BLEND} ({os.path.getsize(OUTPUT_BLEND) / (1024 * 1024):.2f} MB)")

    if floating:
        sys.exit(2)


if __name__ == "__main__":
    main()
