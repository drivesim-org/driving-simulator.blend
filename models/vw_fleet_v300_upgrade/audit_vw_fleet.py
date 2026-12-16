# -*- coding: utf-8 -*-
"""Полный аудит 3 целевых VW GLB (golf4v_lod0, bora_lod0, polo3_lod0) и их исходных .blend."""
import bpy
import json
import os

GAME_ASSETS = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
MODELS_DIR = "/home/user/Documents/driving-simulator.blend/models"
OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/vw_fleet_v300_upgrade/audit"
os.makedirs(OUT_DIR, exist_ok=True)

TARGETS = [
    ("golf4v", os.path.join(GAME_ASSETS, "golf4v_lod0.glb"),
     os.path.join(MODELS_DIR, "vw_golf_iv_variant_1j5", "VW_Golf_IV_Variant_1999_19TDI.blend")),
    ("bora",   os.path.join(GAME_ASSETS, "bora_lod0.glb"),
     os.path.join(MODELS_DIR, "vw_bora_1j2", "VW_Bora_1J2_1999_19TDI.blend")),
    ("polo3",  os.path.join(GAME_ASSETS, "polo3_lod0.glb"),
     os.path.join(MODELS_DIR, "vw_polo_iii_6n2", "VW_Polo_III_6N2_2000_14TDI.blend")),
]


def world_bbox(obj):
    if obj.type != "MESH" or not obj.data or not obj.data.vertices:
        return None
    mw = obj.matrix_world
    pts = [mw @ v.co for v in obj.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    return mn, mx


def inspect_scene(label, path):
    report = {
        "label": label,
        "path": path,
        "bytes": os.path.getsize(path) if os.path.exists(path) else 0,
        "total_objects": len(bpy.data.objects),
        "total_meshes": 0,
        "total_tris": 0,
        "collections": [c.name for c in bpy.data.collections],
        "objects": [],
        "materials": [],
        "images": [],
    }
    for img in bpy.data.images:
        report["images"].append({
            "name": img.name,
            "size": list(img.size),
            "channels": img.channels,
            "colorspace": img.colorspace_settings.name,
            "packed": img.packed_file is not None,
        })
    for mat in bpy.data.materials:
        info = {
            "name": mat.name,
            "base_color": None,
            "roughness": None,
            "metallic": None,
            "alpha": None,
            "textures": [],
            "normal_links": [],
        }
        if mat.use_nodes and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    for k, key in (("Base Color", "base_color"), ("Roughness", "roughness"),
                                   ("Metallic", "metallic"), ("Alpha", "alpha")):
                        inp = n.inputs.get(k)
                        if inp:
                            if key == "base_color":
                                info[key] = [round(c, 4) for c in inp.default_value]
                            else:
                                info[key] = round(float(inp.default_value), 4)
                elif n.type == "TEX_IMAGE" and n.image:
                    info["textures"].append({"img": n.image.name, "cs": n.image.colorspace_settings.name})
                elif n.type == "NORMAL_MAP":
                    col_inp = n.inputs.get("Color")
                    if col_inp and col_inp.is_linked:
                        src = col_inp.links[0].from_node
                        info["normal_links"].append(f"NORMAL_MAP<-{src.type}({getattr(getattr(src, 'image', None), 'name', src.name)})")
        report["materials"].append(info)

    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        entry = {
            "name": obj.name,
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "loc": [round(v, 4) for v in obj.matrix_world.translation],
            "cols": [c.name for c in obj.users_collection],
        }
        if obj.type == "MESH" and obj.data:
            report["total_meshes"] += 1
            me = obj.data
            me.calc_loop_triangles()
            tris = len(me.loop_triangles)
            report["total_tris"] += tris
            entry["tris"] = tris
            entry["mats"] = [m.name if m else None for m in me.materials]
            bb = world_bbox(obj)
            if bb:
                entry["bbox_min"] = [round(x, 4) for x in bb[0]]
                entry["bbox_max"] = [round(x, 4) for x in bb[1]]
        report["objects"].append(entry)
    return report


for tag, glb_path, blend_path in TARGETS:
    # 1. GLB
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    rep_glb = inspect_scene(f"{tag}_glb", glb_path)
    with open(os.path.join(OUT_DIR, f"audit_{tag}_glb.json"), "w", encoding="utf-8") as f:
        json.dump(rep_glb, f, indent=2, ensure_ascii=False)

    print(f"\n================ {tag.upper()} GLB ({rep_glb['total_meshes']} meshes, {rep_glb['total_tris']} tris, {rep_glb['bytes']/1024/1024:.2f} MB) ================")
    for o in rep_glb["objects"]:
        if o["type"] == "MESH":
            bb_s = f"X[{o['bbox_min'][0]:.2f},{o['bbox_max'][0]:.2f}] Y[{o['bbox_min'][1]:.2f},{o['bbox_max'][1]:.2f}] Z[{o['bbox_min'][2]:.2f},{o['bbox_max'][2]:.2f}]" if "bbox_min" in o else ""
            print(f"  M {o['name']:40s} p={str(o['parent']):24s} tris={o['tris']:6d} {bb_s}")
        else:
            print(f"  E {o['name']:40s} p={str(o['parent']):24s} loc={o['loc']}")
    print("  Normal map links:")
    for m in rep_glb["materials"]:
        if m["normal_links"]:
            print(f"    mat {m['name']:32s} -> {m['normal_links']}")
    print("  Images:")
    for im in rep_glb["images"]:
        print(f"    img {im['name']:36s} {im['size']} ch={im['channels']} cs={im['colorspace']}")

    # 2. Master .blend summary (collections + object counts)
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    col_stats = {}
    for c in bpy.data.collections:
        ms = [o for o in c.objects if o.type == "MESH"]
        tris = 0
        for o in ms:
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
        col_stats[c.name] = {"objs": len(c.objects), "meshes": len(ms), "tris": tris}
    sw = bpy.data.objects.get("SteeringWheel_Pivot")
    sw_loc = [round(v, 4) for v in sw.matrix_world.translation] if sw else None
    print(f"--- {tag.upper()} SOURCE BLEND: {os.path.basename(blend_path)} (SW_Pivot={sw_loc}) ---")
    for cname, st in col_stats.items():
        print(f"  COL {cname:38s}: objs={st['objs']:4d}, meshes={st['meshes']:4d}, tris={st['tris']:7d}")
    with open(os.path.join(OUT_DIR, f"audit_{tag}_blend_cols.json"), "w", encoding="utf-8") as f:
        json.dump({"blend": blend_path, "sw_loc": sw_loc, "collections": col_stats}, f, indent=2, ensure_ascii=False)
