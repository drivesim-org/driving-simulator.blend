#!/usr/bin/env python3
"""Build LOD1 and LOD2 GLBs for BMW E39 M5 from optimized LOD0 GLB (headless Blender).
LOD1: interior/engine-underbody stripped, textures removed, per-parent join, decimate to ~14500 tris.
LOD2: single merged silhouette mesh, flat PBR materials, decimate to ~4800 tris, no UV/textures.
ASCII only.
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(PROJECT_ROOT, "docs", "game_assets")

LOD0 = os.path.join(OUT_DIR, "e39m5_lod0.glb")
LOD1 = os.path.join(OUT_DIR, "e39m5_lod1.glb")
LOD2 = os.path.join(OUT_DIR, "e39m5_lod2.glb")

STRIP_PATTERNS = (
    "seat", "headrest", "dashboard", "centerconsole", "steeringwheel", "gauge", "radio",
    "climate", "ihka", "floor_mat", "carpet", "headliner", "door_card", "inner_metalframe",
    "engine", "m57", "clutch", "crankshaft", "camshaft", "gearbox", "driveshaft", "radiator",
    "exhaust_manifold", "turbo", "piston", "muffler", "underbody", "floorpan", "trunk_",
    "saloon_trunk", "saloon_parcel", "saloon_interior", "saloon_thirdbrake", "saloon_pillar_reveal",
    "saloon_rearwindow_innershroud", "spare_wheel", "sunroof_headliner", "sunroof_glass",
    "fuel_tank", "battery", "pedal", "shifter", "handbrake", "wiper", "roofsign", "roof_rail",
    "door_opening_seal", "seatbelt", "latch", "hinge", "inner_tl", "trunk_latch", "trunk_release",
)

KEEP_PIVOT_PREFIXES = (
    "door_fl_pivot", "door_fr_pivot", "door_rl_pivot", "door_rr_pivot",
    "hood_pivot", "trunk_pivot", "wheel_", "steeringwheel", "sunroof",
)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def total_tris():
    deps = bpy.context.evaluated_depsgraph_get()
    n = 0
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        me.calc_loop_triangles()
        n += len(me.loop_triangles)
        eo.to_mesh_clear()
    return n


def strip_textures():
    for mat in bpy.data.materials:
        nt = getattr(mat, "node_tree", None)
        if not nt:
            continue
        # capture base color from BSDF default before removing nodes
        bsdf = None
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                bsdf = n
                break
        for n in list(nt.nodes):
            if n.type in ("TEX_IMAGE", "NORMAL_MAP", "BUMP"):
                nt.nodes.remove(n)
        if bsdf is not None:
            for l in list(nt.links):
                if l.to_node == bsdf and l.to_socket.name in ("Base Color", "Normal", "Emission Color", "Roughness", "Metallic", "Alpha"):
                    nt.links.remove(l)
        # remove image references from material so exporter drops images
        for attr in ("use_nodes",):
            pass


def strip_interior():
    to_del = []
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        lo = o.name.lower()
        if any(p in lo for p in ("seat", "headrest", "dashboard", "centerconsole", "steeringwheel", "gauge", "radio", "climate", "floor_mat", "carpet", "headliner", "door_card")):
            to_del.append(o)
            continue
        if any(p in lo for p in ("engine_m57", "merged_engine", "clutch", "crankshaft", "camshaft", "gearbox", "driveshaft", "radiator", "underbody", "floorpan", "spare_wheel", "fuel_tank", "battery", "exhaust_steel")) and "bezel" not in lo:
            to_del.append(o)
            continue
        if lo.startswith("saloon_interior") or lo.startswith("saloon_parcel") or lo.startswith("saloon_trunk") or "innershroud" in lo or "headliner" in lo or lo == "sunroof_headlinerbacking_v300" or lo.startswith("interior_") or "door_opening_seal" in lo or "inner_metalframe" in lo or "seatbelt" in lo:
            to_del.append(o)
            continue
        if lo.startswith("merged_door_"):
            to_del.append(o)
            continue
        if lo in ("saloon_rearwindow_innershroud_v300", "sunroof_headlinerbacking_v300", "sunroof_glass_v300", "saloon_thirdbrake_lens"):
            to_del.append(o)
            continue
    for o in to_del:
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass
    print(f"[LOD] stripped {len(to_del)} interior/mechanical objects")


def apply_decimate_to_target(target_tris, min_polys=24):
    cur = total_tris()
    if cur <= target_tris or cur <= 0:
        return
    ratio = max(0.05, min(0.95, float(target_tris) / float(cur)))
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.data:
            continue
        if len(o.data.polygons) < min_polys:
            continue
        mod = o.modifiers.new(name="LOD_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.08, ratio)
        mod.use_collapse_triangulate = True
    bpy.context.view_layer.update()


def apply_all_modifiers():
    deps = bpy.context.evaluated_depsgraph_get()
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.modifiers:
            continue
        eo = o.evaluated_get(deps)
        new_me = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=deps)
        old = o.data
        o.modifiers.clear()
        o.data = new_me
        if old.users == 0:
            bpy.data.meshes.remove(old)


def join_by_parent():
    from mathutils import Matrix
    groups = {}
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.data or len(o.data.polygons) == 0:
            continue
        if o.children:
            continue
        pk = o.parent.name if o.parent else "__ROOT__"
        groups.setdefault(pk, []).append(o)
    for pk, objs in groups.items():
        if len(objs) <= 1:
            continue
        active = objs[0]
        inv = active.matrix_world.inverted_safe()
        bm = bmesh.new()
        mat_list = []
        mat_map = {}
        for o in objs:
            for s in o.material_slots:
                m = s.material
                if m and m not in mat_map:
                    mat_map[m] = len(mat_list)
                    mat_list.append(m)
        for o in objs:
            rel = inv @ o.matrix_world
            tmp = bmesh.new()
            tmp.from_mesh(o.data)
            tmp.transform(rel)
            if o.material_slots:
                l2g = [mat_map.get(s.material, 0) for s in o.material_slots]
                for f in tmp.faces:
                    if 0 <= f.material_index < len(l2g):
                        f.material_index = l2g[f.material_index]
            tme = bpy.data.meshes.new("_tmp_join")
            tmp.to_mesh(tme)
            tmp.free()
            bm.from_mesh(tme)
            bpy.data.meshes.remove(tme)
        new_me = bpy.data.meshes.new(f"Merged_{pk}")
        for m in mat_list:
            new_me.materials.append(m)
        bm.to_mesh(new_me)
        bm.free()
        old = active.data
        active.data = new_me
        active.name = f"Merged_{pk}"
        if old.users == 0:
            bpy.data.meshes.remove(old)
        for o in objs[1:]:
            om = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if om.users == 0:
                bpy.data.meshes.remove(om)


def export_glb(path, image_format="NONE", texcoords=True, jpeg_q=80):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kwargs = dict(
        filepath=path,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_texcoords=texcoords,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format=image_format,
        export_image_quality=jpeg_q,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )
    valid = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    bpy.ops.export_scene.gltf(**{k: v for k, v in kwargs.items() if k in valid})
    print(f"[LOD] exported {path} ({os.path.getsize(path)/1048576:.3f} MiB, {total_tris()} tris)")


def build_lod1():
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=LOD0)
    bpy.context.view_layer.update()
    strip_interior()
    strip_textures()
    join_by_parent()
    apply_decimate_to_target(12500)
    apply_all_modifiers()
    # remove UV layers so non-textured LOD1 saves bytes
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.data.uv_layers:
            while len(o.data.uv_layers):
                o.data.uv_layers.remove(o.data.uv_layers[0])
    export_glb(LOD1, image_format="AUTO", texcoords=False)


def build_lod2():
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=LOD1)
    bpy.context.view_layer.update()
    # Strip tiny interior/fastener objects & small parts, keep exterior silhouette + wheels + lights
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.data and len(o.data.polygons) > 0]
    # Collapse everything into one mesh preserving world transforms/materials
    for o in mesh_objs:
        mat = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mat
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = "LOD2_Silhouette"
    # decimate whole silhouette to ~5200 tris
    cur = len(obj.data.polygons)
    target_tris = 5200
    if cur * 2 > target_tris:
        mod = obj.modifiers.new("LOD2_Dec", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.05, target_tris / float(cur * 2))
        mod.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        eo = obj.evaluated_get(deps)
        new_me = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=deps)
        obj.modifiers.clear()
        old_me = obj.data
        obj.data = new_me
        if old_me.users == 0:
            bpy.data.meshes.remove(old_me)
    # remove remaining non-mesh empties
    for o in list(bpy.data.objects):
        if o != obj:
            bpy.data.objects.remove(o, do_unlink=True)
    # drop UVs and textures
    while len(obj.data.uv_layers):
        obj.data.uv_layers.remove(obj.data.uv_layers[0])
    strip_textures()
    export_glb(LOD2, image_format="AUTO", texcoords=False)


if __name__ == "__main__":
    build_lod1()
    build_lod2()
    print("ALL LODS DONE")
