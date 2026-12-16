# -*- coding: utf-8 -*-
"""Инспекция геометрии рулевых колес и кокпитов во всех 14 целевых GLB-моделях."""
import json
import math
import os
import bpy
from mathutils import Vector

VEHICLES = [
    "e39", "e38", "w202", "w210", "w140",
    "astrag", "zafira", "vectrab", "corsab", "omegab",
    "kastenwagen", "semi_tractor", "bus_citaro", "bus_setra",
]

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
OUT_JSON = "/home/user/Documents/driving-simulator.blend/models/steering_wheels/bmw_mb_opel/glb_inspection.json"

# Проверка доступных движков рендера в Blender 5.3
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
print("RENDER_ENGINES:", engines)

results = {}

for vid in VEHICLES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    glb_path = os.path.join(GLB_DIR, f"{vid}_lod0.glb")
    bpy.ops.import_scene.gltf(filepath=glb_path)
    bpy.context.view_layer.update()

    all_objs = list(bpy.data.objects)
    names = [o.name for o in all_objs]
    sw_objs = [o for o in all_objs if any(k in o.name.lower() for k in ["steer", "wheel", "stalk", "column", "dash", "cockpit", "cluster", "gauge", "seat", "interior"])]

    # Найти SteeringWheel_Pivot и всех его потомков
    pivot = None
    for o in all_objs:
        if "steeringwheel_pivot" in o.name.lower() or o.name == "SteeringWheel_Pivot":
            pivot = o
            break
    if pivot is None:
        for o in all_objs:
            if "steer" in o.name.lower():
                pivot = o
                break

    def world_bbox(objs):
        pts = []
        for o in objs:
            if o.type == 'MESH' and len(o.data.vertices) > 0:
                for corner in o.bound_box:
                    pts.append(o.matrix_world @ Vector(corner))
        if not pts:
            return None
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]
        return {"min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx],
                "size": [round(mx[i] - mn[i], 4) for i in range(3)],
                "center": [round((mn[i] + mx[i]) * 0.5, 4) for i in range(3)]}

    def collect_descendants(root):
        out = [root]
        for c in root.children:
            out.extend(collect_descendants(c))
        return out

    info = {
        "total_objects": len(all_objs),
        "relevant_names": sorted([o.name for o in sw_objs])[:60],
        "vehicle_bbox": world_bbox(all_objs),
    }

    if pivot:
        desc = collect_descendants(pivot)
        mw = pivot.matrix_world
        loc, rot_q, scl = mw.decompose()
        eul = rot_q.to_euler('XYZ')
        # Локальные оси pivot в мировых координатах
        ax_x = (mw.to_3x3() @ Vector((1, 0, 0))).normalized()
        ax_y = (mw.to_3x3() @ Vector((0, 1, 0))).normalized()
        ax_z = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()

        # Оценка локального bbox всех потомков в системе координат pivot
        mw_inv = mw.inverted()
        local_pts = []
        tris = 0
        for o in desc:
            if o.type == 'MESH':
                o.data.calc_loop_triangles()
                tris += len(o.data.loop_triangles)
                for v in o.data.vertices:
                    local_pts.append(mw_inv @ (o.matrix_world @ v.co))
        local_bb = None
        if local_pts:
            mn = [min(p[i] for p in local_pts) for i in range(3)]
            mx = [max(p[i] for p in local_pts) for i in range(3)]
            local_bb = {"min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx],
                        "size": [round(mx[i] - mn[i], 4) for i in range(3)],
                        "center": [round((mn[i] + mx[i]) * 0.5, 4) for i in range(3)]}

        info["pivot"] = {
            "name": pivot.name,
            "type": pivot.type,
            "parent": pivot.parent.name if pivot.parent else None,
            "children": [c.name for c in pivot.children],
            "descendants": [c.name for c in desc],
            "world_loc": [round(v, 4) for v in loc],
            "world_euler_deg": [round(math.degrees(v), 2) for v in eul],
            "world_scale": [round(v, 4) for v in scl],
            "axis_x": [round(v, 4) for v in ax_x],
            "axis_y": [round(v, 4) for v in ax_y],
            "axis_z": [round(v, 4) for v in ax_z],
            "world_bbox": world_bbox(desc),
            "local_bbox": local_bb,
            "tris": tris,
        }
    else:
        info["pivot"] = None

    # Также найдём любые отдельные объекты руля/колонки вне pivot
    extra_steer = []
    pivot_desc_set = set(info["pivot"]["descendants"]) if info["pivot"] else set()
    for o in all_objs:
        nl = o.name.lower()
        if any(k in nl for k in ["steer", "stalk", "column", "dash", "cluster", "gauge", "binnacle"]):
            if o.name not in pivot_desc_set:
                extra_steer.append({
                    "name": o.name,
                    "type": o.type,
                    "parent": o.parent.name if o.parent else None,
                    "world_bbox": world_bbox([o]),
                })
    info["extra_cockpit"] = extra_steer[:30]

    results[vid] = info
    p = info["pivot"]
    if p:
        print(f"[{vid:12s}] pivot={p['name']} loc={p['world_loc']} eul={p['world_euler_deg']} "
              f"local_size={p['local_bbox']['size'] if p['local_bbox'] else None} "
              f"axY={p['axis_y']} axZ={p['axis_z']} tris={p['tris']} children={p['children']}")
    else:
        print(f"[{vid:12s}] NO PIVOT FOUND! names={names[:20]}")

with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump({"render_engines": engines, "vehicles": results}, f, indent=2)
print("Saved inspection to", OUT_JSON)
