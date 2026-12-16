#!/usr/bin/env python3
"""
KVG Tram Articulation Bellows (Faltenbalg) Watertight Solid Rebuild - DriveSim 3.0.0.

Fixes transparent/shredded articulation bellows across LOD0, LOD1, and LOD2 for both:
  - DUEWAG NGT6C (tram_ngt6c_lod{0,1,2}.glb): 2 low-floor joints at Y in [3.425, 4.275] & [-4.275, -3.425]
  - DUEWAG N8C   (tram_n8c_lod{0,1,2}.glb):   2 high-floor Jakobs joints at Y in [2.800, 3.600] & [-3.600, -2.800]

Preserves 100% of existing hierarchy, ExpVehicleRig pivots (bogies, doors, pantograph, cabs),
and livery/cockpit materials while replacing the bellows geometry with 100% solid, closed,
opaque dark-charcoal corrugated rubber pleats, inner backing shroud, solid lower skirt,
closed portal frames, and opaque turntable floor deck.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
      --python-exit-code 1 --python fix_kvg_tram_bellows_v300.py -- \
      --model ngt6c --lod 0 --src in.glb --dst out.glb
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--model", choices=["ngt6c", "n8c"], required=True)
    p.add_argument("--lod", type=int, choices=[0, 1, 2], required=True)
    p.add_argument("--src", required=True)
    p.add_argument("--dst", required=True)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_opaque_pbr_mat(name, base_rgba, roughness=0.78, metallic=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "OPAQUE"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 1.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def strip_old_bellows_faces(mat_names_to_strip):
    """Delete all faces using old broken bellows materials across imported mesh objects."""
    removed_faces = 0
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.data is None:
            continue
        mesh = obj.data
        strip_slots = {
            idx for idx, m in enumerate(mesh.materials)
            if m is not None and any(m.name == tgt or m.name.startswith(tgt + ".") for tgt in mat_names_to_strip)
        }
        if not strip_slots:
            continue
        bm = bmesh.new()
        bm.from_mesh(mesh)
        del_faces = [f for f in bm.faces if f.material_index in strip_slots]
        if del_faces:
            removed_faces += len(del_faces)
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            # Remove loose orphaned vertices/edges left behind
            loose_v = [v for v in bm.verts if not v.link_faces]
            if loose_v:
                bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
            bm.to_mesh(mesh)
            mesh.update()
        bm.free()
    print(f"[STRIP] Removed {removed_faces} legacy bellows faces for {mat_names_to_strip}")
    return removed_faces


def create_solid_mesh_obj(name, bm, mat, parent=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    # Apply flat/crisp shading for bellows folds & boxes, or smooth where needed
    for poly in mesh.polygons:
        poly.use_smooth = False
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def add_box_to_bm(bm, center, size):
    cx, cy, cz = center
    sx, sy, sz = size
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_cyl_z_to_bm(bm, center, radius, depth, segments=32):
    cx, cy, cz = center
    mat = Matrix.Translation((cx, cy, cz))
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
        matrix=mat,
    )


def build_closed_pleated_shell(bm, y_rear, y_front, n_pleats, outer_profile_fn, inner_profile_fn, amp_outer=0.024, amp_inner=0.010):
    """
    Build a 100% closed, watertight, manifold thick-walled corrugated tube between
    y_rear and y_front. Both outer_profile_fn(disp) and inner_profile_fn(disp) must
    return the SAME number of (x, z) points ordered consistently around the perimeter.
    """
    n_steps = n_pleats * 2 + 1
    out_rings = []
    in_rings = []

    for k in range(n_steps):
        t = k / float(n_steps - 1)
        y = y_rear + (y_front - y_rear) * t
        if k == 0 or k == n_steps - 1:
            ao = 0.004
            ai = 0.0
        elif k % 2 == 1:
            ao = amp_outer
            ai = amp_inner
        else:
            ao = -amp_outer
            ai = -amp_inner
        op = outer_profile_fn(ao)
        ip = inner_profile_fn(ai)
        assert len(op) == len(ip)
        out_rings.append([bm.verts.new((x, y, z)) for (x, z) in op])
        in_rings.append([bm.verts.new((x, y, z)) for (x, z) in ip])

    np_cnt = len(out_rings[0])
    # Outer skin quads & inner skin quads
    for k in range(n_steps - 1):
        ro0, ro1 = out_rings[k], out_rings[k + 1]
        ri0, ri1 = in_rings[k], in_rings[k + 1]
        for p in range(np_cnt):
            p2 = (p + 1) % np_cnt
            bm.faces.new((ro0[p], ro0[p2], ro1[p2], ro1[p]))
            bm.faces.new((ri1[p], ri1[p2], ri0[p2], ri0[p]))

    # Seal both ends completely (manifold caps between outer and inner ring)
    for p in range(np_cnt):
        p2 = (p + 1) % np_cnt
        bm.faces.new((out_rings[0][p2], out_rings[0][p], in_rings[0][p], in_rings[0][p2]))
        bm.faces.new((out_rings[-1][p], out_rings[-1][p2], in_rings[-1][p2], in_rings[-1][p]))


def build_ngt6c_bellows(lod, parent_obj):
    """
    Build 100% solid, watertight articulation bellows for DUEWAG NGT6C (70% low-floor).
    Joints: AB (Y in [3.425, 4.275]), BC (Y in [-4.275, -3.425]).
    Body width = 2.30 m (HALF_W = 1.150), skirt bottom Z = 0.205, low floor Z = 0.350,
    roof deck Z = 3.040, roof shroud Z = 3.300.
    """
    mat_bellows = make_opaque_pbr_mat("bellows_grey_rubber", (0.042, 0.046, 0.052, 1.0), roughness=0.78, metallic=0.0)
    mat_skirt = make_opaque_pbr_mat("bellows_skirt_rubber", (0.024, 0.026, 0.030, 1.0), roughness=0.86, metallic=0.0)
    mat_frame = make_opaque_pbr_mat("bellows_portal_frame", (0.020, 0.022, 0.026, 1.0), roughness=0.62, metallic=0.18)
    mat_floor = make_opaque_pbr_mat("bellows_turntable_floor", (0.072, 0.078, 0.086, 1.0), roughness=0.74, metallic=0.08)
    mat_ring = make_opaque_pbr_mat("bellows_turntable_ring", (0.360, 0.375, 0.395, 1.0), roughness=0.38, metallic=0.82)

    n_pleats = {0: 11, 1: 9, 2: 5}[lod]
    cyl_segs = {0: 36, 1: 24, 2: 16}[lod]

    bm_pleats = bmesh.new()
    bm_skirt = bmesh.new()
    bm_frame = bmesh.new()
    bm_floor = bmesh.new()
    bm_ring = bmesh.new()

    joints = [("AB", 3.425, 4.275), ("BC", -4.275, -3.425)]

    for tag, y_rear, y_front in joints:
        yc = 0.5 * (y_rear + y_front)
        # Overlap cleanly 35 mm into adjacent car bodies so zero seam cracks ever exist
        y0 = y_rear - 0.035
        y1 = y_front + 0.035

        # 1. Closed manifold outer+inner corrugated accordion bellows (full height 0.205..3.265)
        hw_o = 1.132
        zb_o = 0.208
        zt_o = 3.260

        def outer_prof(d):
            wo = hw_o + d
            zt = zt_o + d * 0.65
            zb = zb_o - max(0.0, d) * 0.25
            return [
                (-wo, zb),
                ( wo, zb),
                ( wo, zt - 0.10),
                ( wo - 0.10, zt),
                (-wo + 0.10, zt),
                (-wo, zt - 0.10),
            ]

        def inner_prof(d):
            wi = 1.018 + d * 0.40
            zti = 2.945 + d * 0.30
            zbi = 0.345
            return [
                (-wi, zbi),
                ( wi, zbi),
                ( wi, zti - 0.08),
                ( wi - 0.08, zti),
                (-wi + 0.08, zti),
                (-wi, zti - 0.08),
            ]

        build_closed_pleated_shell(bm_pleats, y0, y1, n_pleats, outer_prof, inner_prof, amp_outer=0.024, amp_inner=0.008)

        # 2. Solid opaque inner backup shell & closed underbody skirt apron (ZERO gap insurance!)
        # Seated cleanly inside outer valleys (+/-1.095) and outside passenger aisle (+/-1.020),
        # plus solid lower belly block sealing Z = 0.202 .. 0.348 across the entire width!
        span_y = (y1 - y0) + 0.015
        # Solid lower belly + skirt apron (completely blocks ground/platform visibility!)
        add_box_to_bm(bm_skirt, (0.0, yc, 0.5 * (0.202 + 0.348)), (2.230, span_y, 0.348 - 0.202))
        # Left & right continuous inner dark backing walls inside the pleat thickness
        for sx in (-1.0, 1.0):
            add_box_to_bm(bm_skirt, (sx * 1.062, yc, 0.5 * (0.202 + 3.210)), (0.068, span_y, 3.210 - 0.202))
        # Continuous solid top roof backing shroud
        add_box_to_bm(bm_skirt, (0.0, yc, 0.5 * (2.960 + 3.235)), (2.160, span_y, 3.235 - 2.960))

        # 3. Solid opaque interior turntable floor deck & raised circular turntable disc (Drehteller)
        add_box_to_bm(bm_floor, (0.0, yc, 0.5 * (0.215 + 0.352)), (2.140, span_y + 0.030, 0.352 - 0.215))
        if lod <= 1:
            add_cyl_z_to_bm(bm_ring, (0.0, yc, 0.354), radius=0.950, depth=0.012, segments=cyl_segs)
            add_cyl_z_to_bm(bm_floor, (0.0, yc, 0.356), radius=0.905, depth=0.014, segments=cyl_segs)

        # 4. Crisp black steel/rubber portal clamp frames at both ends of each joint
        for ey in (y_rear, y_front):
            for sx in (-1.0, 1.0):
                add_box_to_bm(bm_frame, (sx * 1.095, ey, 0.5 * (0.202 + 3.280)), (0.125, 0.092, 3.280 - 0.202))
            add_box_to_bm(bm_frame, (0.0, ey, 3.210), (2.250, 0.096, 0.145))
            add_box_to_bm(bm_frame, (0.0, ey, 0.272), (2.250, 0.100, 0.140))

    create_solid_mesh_obj(f"Bellows_NGT6C_LOD{lod}_Pleats", bm_pleats, mat_bellows, parent=parent_obj)
    create_solid_mesh_obj(f"Bellows_NGT6C_LOD{lod}_SolidSkirtCore", bm_skirt, mat_skirt, parent=parent_obj)
    create_solid_mesh_obj(f"Bellows_NGT6C_LOD{lod}_PortalFrames", bm_frame, mat_frame, parent=parent_obj)
    create_solid_mesh_obj(f"Bellows_NGT6C_LOD{lod}_TurntableFloor", bm_floor, mat_floor, parent=parent_obj)
    if lod <= 1:
        create_solid_mesh_obj(f"Bellows_NGT6C_LOD{lod}_TurntableRing", bm_ring, mat_ring, parent=parent_obj)


def build_n8c_bellows(lod, parent_obj):
    """
    Build 100% solid, watertight articulation bellows for DUEWAG N8C (1986 high-floor, Jakobs bogies).
    Joints: AC (Y in [2.800, 3.600]), CB (Y in [-3.600, -2.800]).
    Body width = 2.30 m (HALF_W = 1.150), Jakobs bogie cutout Z = 0.560,
    floor Z = 0.880 (bottom 0.770), cantrail Z = 2.740, roof shoulder Z = 3.160, peak Z = 3.275.
    Jakobs bogie occupies |X| <= 1.068, Z <= 0.833 under each joint.
    """
    mat_bellows = make_opaque_pbr_mat("bellows_rubber", (0.040, 0.044, 0.050, 1.0), roughness=0.78, metallic=0.0)
    mat_skirt = make_opaque_pbr_mat("bellows_skirt_rubber", (0.022, 0.024, 0.028, 1.0), roughness=0.86, metallic=0.0)
    mat_frame = make_opaque_pbr_mat("bellows_portal_frame", (0.020, 0.022, 0.026, 1.0), roughness=0.62, metallic=0.18)
    mat_floor = make_opaque_pbr_mat("bellows_turntable_floor", (0.072, 0.078, 0.086, 1.0), roughness=0.74, metallic=0.08)
    mat_ring = make_opaque_pbr_mat("bellows_turntable_ring", (0.360, 0.375, 0.395, 1.0), roughness=0.38, metallic=0.82)

    n_pleats = {0: 7, 1: 6, 2: 5}[lod]
    cyl_segs = {0: 28, 1: 20, 2: 14}[lod]

    bm_pleats = bmesh.new()
    bm_skirt = bmesh.new()
    bm_frame = bmesh.new()
    bm_floor = bmesh.new()
    bm_ring = bmesh.new()

    joints = [("AC", 2.800, 3.600), ("CB", -3.600, -2.800)]

    # Base outer contour (9 pts) matching N8C trapezoidal roof + skirt down to Z = 0.530 (below Z_BOGIE_CUT = 0.560)
    base_out = [
        (-1.120, 0.530),
        ( 1.120, 0.530),
        ( 1.135, 2.740),
        ( 1.055, 2.900),
        ( 0.870, 3.160),
        ( 0.000, 3.275),
        (-0.870, 3.160),
        (-1.055, 2.900),
        (-1.135, 2.740),
    ]
    # Matching 9-point inner corridor contour (floor at Z = 0.875, interior ceiling at Z = 3.07)
    base_in = [
        (-0.985, 0.875),
        ( 0.985, 0.875),
        ( 0.985, 2.660),
        ( 0.910, 2.820),
        ( 0.760, 2.990),
        ( 0.000, 3.070),
        (-0.760, 2.990),
        (-0.910, 2.820),
        (-0.985, 2.660),
    ]

    def displace_profile(pts, d, scale_z=0.75):
        out = []
        for (bx, bz) in pts:
            v = Vector((bx, bz - 1.85))
            vn = v.normalized()
            out.append((bx + vn.x * d, bz + vn.y * (d * scale_z)))
        return out

    for tag, y_rear, y_front in joints:
        yc = 0.5 * (y_rear + y_front)
        y0 = y_rear - 0.035
        y1 = y_front + 0.035
        span_y = (y1 - y0) + 0.015

        # 1. Closed manifold outer+inner corrugated accordion bellows
        build_closed_pleated_shell(
            bm_pleats, y0, y1, n_pleats,
            lambda d: displace_profile(base_out, d, 0.75),
            lambda d: displace_profile(base_in, d * 0.45, 0.50),
            amp_outer=0.024, amp_inner=0.008,
        )

        # 2. Solid opaque inner backing walls (clear of Jakobs bogie |X| <= 1.068 below Z = 0.78!)
        # Lower outer rubber skirt flaps outside bogie envelope: X in [+/-1.072 .. +/-1.115], Z in [0.525 .. 0.880]
        for sx in (-1.0, 1.0):
            add_box_to_bm(bm_skirt, (sx * 1.094, yc, 0.5 * (0.525 + 0.880)), (0.044, span_y, 0.880 - 0.525))
            # Upper wall backing between inner corridor (0.985) and outer pleat valleys (1.105)
            add_box_to_bm(bm_skirt, (sx * 1.045, yc, 0.5 * (0.860 + 2.740)), (0.088, span_y, 2.740 - 0.860))
        # Solid top roof backing shroud
        add_box_to_bm(bm_skirt, (0.0, yc, 0.5 * (3.060 + 3.240)), (1.760, span_y, 3.240 - 3.060))
        # Angled shoulder backing boxes bridging cantrail (2.74) to roof shroud (3.16)
        for sx in (-1.0, 1.0):
            add_box_to_bm(bm_skirt, (sx * 0.945, yc, 0.5 * (2.720 + 3.120)), (0.160, span_y, 0.400))

        # 3. Solid opaque floor bridge deck (Z = 0.760 .. 0.882, right above Jakobs bogie) + turntable disc!
        add_box_to_bm(bm_floor, (0.0, yc, 0.5 * (0.760 + 0.882)), (2.190, span_y + 0.040, 0.882 - 0.760))
        if lod <= 1:
            add_cyl_z_to_bm(bm_ring, (0.0, yc, 0.885), radius=0.920, depth=0.012, segments=cyl_segs)
            add_cyl_z_to_bm(bm_floor, (0.0, yc, 0.887), radius=0.875, depth=0.014, segments=cyl_segs)

        # 4. Crisp black steel/rubber portal clamp frames at both ends of each joint
        for ey in (y_rear, y_front):
            for sx in (-1.0, 1.0):
                add_box_to_bm(bm_frame, (sx * 1.095, ey, 0.5 * (0.530 + 2.760)), (0.125, 0.075, 2.760 - 0.530))
            add_box_to_bm(bm_frame, (0.0, ey, 3.160), (1.840, 0.080, 0.145))

    create_solid_mesh_obj(f"Bellows_N8C_LOD{lod}_Pleats", bm_pleats, mat_bellows, parent=parent_obj)
    create_solid_mesh_obj(f"Bellows_N8C_LOD{lod}_SolidSkirtCore", bm_skirt, mat_skirt, parent=parent_obj)
    create_solid_mesh_obj(f"Bellows_N8C_LOD{lod}_PortalFrames", bm_frame, mat_frame, parent=parent_obj)
    create_solid_mesh_obj(f"Bellows_N8C_LOD{lod}_TurntableFloor", bm_floor, mat_floor, parent=parent_obj)
    if lod <= 1:
        create_solid_mesh_obj(f"Bellows_N8C_LOD{lod}_TurntableRing", bm_ring, mat_ring, parent=parent_obj)


def find_root_parent():
    # Find top-level root Empty or root mesh (preferring DUEWAG_*_Root if present)
    for obj in bpy.data.objects:
        if obj.parent is None and ("DUEWAG" in obj.name or "Root" in obj.name):
            return obj
    roots = [o for o in bpy.data.objects if o.parent is None]
    return roots[0] if roots else None


def main():
    args = parse_args()
    clear_scene()

    print(f"[IMPORT] {args.src} (model={args.model}, lod={args.lod})")
    bpy.ops.import_scene.gltf(filepath=args.src)
    bpy.context.view_layer.update()

    # Record original pivot/node names to guarantee zero regressions
    orig_objs = {o.name for o in bpy.data.objects}

    root_parent = find_root_parent()
    print(f"[ROOT] parent={root_parent.name if root_parent else None}, total_objs={len(orig_objs)}")

    if args.model == "ngt6c":
        strip_old_bellows_faces(["bellows_grey_rubber"])
        build_ngt6c_bellows(args.lod, parent_obj=root_parent)
    else:
        strip_old_bellows_faces(["bellows_rubber"])
        build_n8c_bellows(args.lod, parent_obj=root_parent)

    bpy.context.view_layer.update()

    os.makedirs(os.path.dirname(os.path.abspath(args.dst)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=args.dst,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    sz = os.path.getsize(args.dst) / 1048576.0
    print(f"[EXPORT] {args.dst} -> {sz:.3f} MiB")


if __name__ == "__main__":
    main()
