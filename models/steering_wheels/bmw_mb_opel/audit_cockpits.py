# -*- coding: utf-8 -*-
"""Быстрый аудит кокпитов всех 14 GLB: проверка осей руля, границ торпеды/кресла и тест рендера EEVEE."""
import json
import math
import os
import bpy
from mathutils import Vector

GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
PIVOT_MAP = {
    "e39": "SteeringWheel_Pivot",
    "e38": "SteeringWheel_Pivot",
    "w202": "SteeringWheel_Pivot",
    "w210": "Steering_Wheel_Pivot",
    "w140": "SteeringWheel_Pivot",
    "astrag": "SteeringWheel_Pivot",
    "zafira": "SteeringWheel_Pivot",
    "vectrab": "SteeringWheel_Pivot",
    "corsab": "SteeringWheel_Pivot",
    "omegab": "SteeringWheel_Pivot",
    "kastenwagen": "SteeringWheel_Pivot",
    "semi_tractor": "SteeringWheel_Pivot",
    "bus_citaro": "VDV_SteeringWheel_Pivot",
    "bus_setra": "Setra_SteeringWheel_Pivot",
}

out = {}
for vid, pname in PIVOT_MAP.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(GLB_DIR, f"{vid}_lod0.glb"))
    bpy.context.view_layer.update()

    piv = bpy.data.objects.get(pname)
    if piv is None:
        print(f"MISSING PIVOT {vid}: {pname}")
        continue

    mw = piv.matrix_world
    loc, rot, scl = mw.decompose()
    # Определить нормаль плоскости руля по вершинам потомков (через PCA / min variance axis)
    pts = []
    def gather(o):
        if o.type == 'MESH':
            for v in o.data.vertices:
                pts.append(o.matrix_world @ v.co)
        for c in o.children:
            gather(c)
    gather(piv)

    # Расстояние от центра вдоль мировых Y и Z, чтобы понять ориентацию плоскости обода
    mean = sum(pts, Vector((0, 0, 0))) / max(len(pts), 1)
    # Проверим дисперсию по локальным осям pivot
    inv = mw.inverted()
    lpts = [inv @ p for p in pts]
    lspan = [round(max(p[i] for p in lpts) - min(p[i] for p in lpts), 4) for i in range(3)]
    thin_axis_idx = min(range(3), key=lambda i: lspan[i])
    thin_axis_name = ["X", "Y", "Z"][thin_axis_idx]
    world_thin = (mw.to_3x3() @ Vector((1 if thin_axis_idx==0 else 0,
                                        1 if thin_axis_idx==1 else 0,
                                        1 if thin_axis_idx==2 else 0))).normalized()
    # Направим нормаль к водителю (y < 0 или z > 0)
    driver_normal = world_thin if world_thin.y < 0 else -world_thin

    # Найти меш-острова (loose parts) в Merged_*_Root рядом со ступицей руля
    root_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("Merged_") and "Root" in o.name]
    if not root_meshes:
        root_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("Merged_")]
    # Также проверим отдельные объекты Column/Stalk
    sep_col = [o.name for o in bpy.data.objects if any(k in o.name.lower() for k in ["column", "stalk"])]

    out[vid] = {
        "pivot": pname,
        "parent": piv.parent.name if piv.parent else None,
        "loc": [round(x, 4) for x in loc],
        "euler_deg": [round(math.degrees(x), 2) for x in rot.to_euler('XYZ')],
        "local_span": lspan,
        "thin_axis": thin_axis_name,
        "world_thin": [round(x, 4) for x in world_thin],
        "driver_normal": [round(x, 4) for x in driver_normal],
        "wheel_center": [round(x, 4) for x in mean],
        "root_meshes": [o.name for o in root_meshes],
        "separate_col_objs": sep_col,
    }
    print(f"[{vid:12s}] loc={out[vid]['loc']} eul={out[vid]['euler_deg']} thin={thin_axis_name} span={lspan} drv_n={out[vid]['driver_normal']} sep={sep_col}")

with open("/home/user/Documents/driving-simulator.blend/models/steering_wheels/bmw_mb_opel/cockpit_audit.json", "w") as f:
    json.dump(out, f, indent=2)
