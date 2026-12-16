# -*- coding: utf-8 -*-
"""Полный аудит геометрии, материалов и текстур docs/game_assets/passat3bg_lod0.glb."""
import bpy
import mathutils
import os
import json

GLB_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/passat3bg_lod0.glb"
OUT_JSON = "/home/user/Documents/driving-simulator.blend/models/vw_passat_b5_gp_3bg/interior_v300_upgrade/audit_before.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB_PATH)

def world_bbox(obj):
    if obj.type != 'MESH' or not obj.data.vertices:
        return None
    mw = obj.matrix_world
    pts = [mw @ v.co for v in obj.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    return mn, mx

report = {
    "glb_path": GLB_PATH,
    "file_size_bytes": os.path.getsize(GLB_PATH),
    "total_objects": len(bpy.data.objects),
    "total_meshes": 0,
    "total_tris": 0,
    "objects": [],
    "materials": [],
    "images": [],
}

for img in bpy.data.images:
    report["images"].append({
        "name": img.name,
        "size": list(img.size),
        "packed": img.packed_file is not None,
    })

for mat in bpy.data.materials:
    info = {"name": mat.name, "use_nodes": mat.use_nodes, "base_color": None, "roughness": None, "metallic": None, "textures": []}
    if mat.use_nodes and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                bc = n.inputs.get("Base Color")
                if bc:
                    info["base_color"] = [round(c, 4) for c in bc.default_value]
                r = n.inputs.get("Roughness")
                if r:
                    info["roughness"] = round(r.default_value, 4)
                m = n.inputs.get("Metallic")
                if m:
                    info["metallic"] = round(m.default_value, 4)
            elif n.type == 'TEX_IMAGE' and n.image:
                info["textures"].append(n.image.name)
    report["materials"].append(info)

for obj in sorted(bpy.data.objects, key=lambda o: o.name):
    entry = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "location": [round(v, 4) for v in obj.matrix_world.translation],
    }
    if obj.type == 'MESH':
        report["total_meshes"] += 1
        me = obj.data
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        report["total_tris"] += tris
        bb = world_bbox(obj)
        entry["tris"] = tris
        entry["verts"] = len(me.vertices)
        entry["materials"] = [m.name if m else None for m in me.materials]
        if bb:
            entry["bbox_min"] = [round(x, 4) for x in bb[0]]
            entry["bbox_max"] = [round(x, 4) for x in bb[1]]
            # Также glTF Y-up координаты: x=x, y=z, z=-y
            entry["gltf_y_min"] = round(bb[0][2], 4)
            entry["gltf_y_max"] = round(bb[1][2], 4)
            entry["gltf_z_min"] = round(-bb[1][1], 4)
            entry["gltf_z_max"] = round(-bb[0][1], 4)
        # Проверка материалов по граням
        mat_tris = {}
        for lt in me.loop_triangles:
            mname = me.materials[lt.material_index].name if lt.material_index < len(me.materials) and me.materials[lt.material_index] else "NONE"
            mat_tris[mname] = mat_tris.get(mname, 0) + 1
        entry["mat_tris"] = mat_tris
    report["objects"].append(entry)

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print(f"=== AUDIT SUMMARY: {report['total_meshes']} meshes, {report['total_tris']} tris, {len(report['materials'])} mats, {len(report['images'])} images ===")
for o in report["objects"]:
    if o["type"] == "MESH":
        print(f"  {o['name']:42s} tris={o['tris']:6d}  B_X=[{o['bbox_min'][0]:6.3f},{o['bbox_max'][0]:6.3f}] B_Y=[{o['bbox_min'][1]:6.3f},{o['bbox_max'][1]:6.3f}] B_Z=[{o['bbox_min'][2]:6.3f},{o['bbox_max'][2]:6.3f}]  mats={list(o['mat_tris'].keys())}")
    else:
        print(f"  [EMPTY/OTHER] {o['name']} ({o['type']}) parent={o['parent']} loc={o['location']}")
print("=== MATERIALS ===")
for m in report["materials"]:
    print(f"  {m['name']:36s} col={m['base_color']} R={m['roughness']} M={m['metallic']} tex={m['textures']}")
print("=== IMAGES ===")
for im in report["images"]:
    print(f"  {im['name']} size={im['size']} packed={im['packed']}")
