# -*- coding: utf-8 -*-
"""
Главный сборщик модели немецкого модульного автомобиля скорой помощи
Koffer-RTW (`em_ambulance_rtw`, «RETTUNGSDIENST 112», до 2001 г.).

Собирает все 5 модулей, настраивает драйверы открываемых дверей/капота/руля/колёс,
проверяет точные габариты, экспортирует чистый игровой `export/em_ambulance_rtw.glb`
(БЕЗ студийного пола/ламп/камер!), затем добавляет встроенную студию освещения и камер
и сохраняет мастер-файл `EM_Ambulance_RTW.blend`.
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import specs as S
from geom_utils import get_or_create_collection, make_empty
from build_cab import build_cab_and_closures
from build_cab_interior import build_cab_interior
from build_koffer_box import build_koffer_box
from build_patient_interior import build_patient_interior
from build_chassis_engine_wheels import build_chassis_engine_wheels


def _add_driver(obj, prop_path, index, root_obj, custom_prop, expr):
    """Привязывает скриптовый драйвер к объекту от пользовательского свойства на Root."""
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "val"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root_obj
    v.targets[0].data_path = f'["{custom_prop}"]'
    d.expression = expr


def _setup_drivers(root, cab_pivots, koffer_pivots, wheel_pivots, sw_piv):
    """Настраивает пользовательские параметры на Root и драйверы всех подвижных узлов."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),
        "open_door_FR":     (0.0, 0.0, 1.0),
        "open_hood":        (0.0, 0.0, 1.0),
        "open_rear_door_L": (0.0, 0.0, 1.0),
        "open_rear_door_R": (0.0, 0.0, 1.0),
        "open_side_door_R": (0.0, 0.0, 1.0),
        "steer_angle_deg":  (0.0, -34.0, 34.0),
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # Передние двери и капот
    _add_driver(cab_pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL", "-val * 1.15")
    _add_driver(cab_pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR", "val * 1.15")
    _add_driver(cab_pivots["Hood"],    "rotation_euler", 0, root, "open_hood",    "val * 0.85")

    # Двойные распашные задние двери (до ±135° наружу!) и боковая дверь пациента
    _add_driver(koffer_pivots["RearDoor_L"], "rotation_euler", 2, root, "open_rear_door_L", "-val * 2.35")
    _add_driver(koffer_pivots["RearDoor_R"], "rotation_euler", 2, root, "open_rear_door_R", "val * 2.35")
    _add_driver(koffer_pivots["SideDoor_R"], "rotation_euler", 2, root, "open_side_door_R", "val * 1.55")

    # Поворот передних колёс и руля SteeringWheel
    _add_driver(wheel_pivots["Wheel_FL_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_FR_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(sw_piv, "rotation_euler", 1, root, "steer_angle_deg", "radians(val) * 15.0")

    # Вращение всех 4 колёс
    for wtag in ("Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"):
        _add_driver(wheel_pivots[f"{wtag}_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")


def _report_geometry_and_bounds():
    """Печатает статистику геометрии и мировые габариты модели."""
    deps = bpy.context.evaluated_depsgraph_get()
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Studio_")]
    total_verts = 0
    total_polys = 0
    total_tris = 0
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for o in mesh_objs:
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        total_verts += len(me.vertices)
        total_polys += len(me.polygons)
        for p in me.polygons:
            total_tris += max(1, len(p.vertices) - 2)
        for v in me.vertices:
            w = eo.matrix_world @ v.co
            mins[0] = min(mins[0], w.x); maxs[0] = max(maxs[0], w.x)
            mins[1] = min(mins[1], w.y); maxs[1] = max(maxs[1], w.y)
            mins[2] = min(mins[2], w.z); maxs[2] = max(maxs[2], w.z)
        eo.to_mesh_clear()

    print(f"[EM_AMBULANCE_RTW] Meshes: {len(mesh_objs)} | Verts: {total_verts:,} | Polys: {total_polys:,} | Tris: {total_tris:,}")
    print(f"[BOUNDS] X: {mins[0]:+.3f} .. {maxs[0]:+.3f} (W = {maxs[0]-mins[0]:.3f} m, incl. mirrors)")
    print(f"[BOUNDS] Y: {mins[1]:+.3f} .. {maxs[1]:+.3f} (L = {maxs[1]-mins[1]:.3f} m)")
    print(f"[BOUNDS] Z: {mins[2]:+.3f} .. {maxs[2]:+.3f} (H = {maxs[2]-mins[2]:.3f} m)")


def _export_glb():
    """Экспортирует чистую игровую модель Koffer-RTW в GLB (без студийного окружения)."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=S.GLB_PATH,
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB: {S.GLB_PATH} ({os.path.getsize(S.GLB_PATH)/1024/1024:.2f} MB)")


def _setup_embedded_studio():
    """Встраивает студийное освещение, односторонний пол и 4 камеры шоукейса в .blend."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.62

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.11, 0.13, 0.17, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.40, 0.44, 0.50, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.68, 0.73, 0.80, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.80
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=52.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.14, 0.16, 0.19, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.36
    fbsdf.inputs["Specular IOR Level"].default_value = 0.32
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    add_area("Studio_Overhead",   ( 0.0,  0.0, 6.8), (0.0,  0.0, 1.4), 380, 5.8, 7.6, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-5.6,  4.8, 3.4), (0.0,  0.2, 1.3), 460, 4.4, 3.2, (1.00, 0.98, 0.96))
    add_area("Studio_FillFrontR", ( 5.8,  4.2, 3.1), (0.0,  0.2, 1.3), 290, 4.2, 3.0, (0.92, 0.96, 1.00))
    add_area("Studio_RimRearR",   ( 4.6, -6.0, 3.5), (0.0, -0.4, 1.4), 380, 4.8, 2.8, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-4.8, -5.6, 3.0), (0.0, -0.4, 1.3), 280, 4.2, 2.6, (0.96, 0.98, 1.00))
    # Мягкий внутренний клинический свет медицинского отсека (имитирует потолочные LED-панели + мягкий отсвет на потолок!)
    add_area("Studio_PatientBay_LED", (0.0, -1.35, 2.46), (0.0, -1.45, 1.10), 48, 0.85, 2.10, (0.95, 0.98, 1.00))
    add_area("Studio_PatientBay_BounceUp", (0.0, -1.65, 1.35), (0.0, -1.65, 2.55), 26, 0.90, 1.80, (0.96, 0.98, 1.00))

    cams = [
        ("Cam_01_Front34",  (-6.20,  5.95, 2.45), (0.0,  0.05, 1.32), 40.0),
        ("Cam_02_Rear34",   ( 6.15, -6.05, 2.45), (0.0, -0.10, 1.32), 40.0),
        ("Cam_03_OpenRear", ( 0.65, -5.35, 1.72), (-0.08, -1.45, 1.35), 28.0),
        ("Cam_04_Side",     (-8.50,  0.00, 1.38), (0.0,  0.00, 1.38), 50.0),
    ]
    hero = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 150.0
        co = bpy.data.objects.new(cname, cd)
        co.location = cloc
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if hero is None:
            hero = co
    scene.camera = hero


def main():
    bpy.ops.wm.read_factory_settings(use_empty=False)
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.collections):
        for item in list(coll):
            coll.remove(item)

    col_root = get_or_create_collection("EM_Ambulance_RTW")
    root = make_empty("EM_Ambulance_RTW_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.06)

    cab_pivots    = build_cab_and_closures(root)
    sw_piv        = build_cab_interior(root)
    koffer_pivots = build_koffer_box(root)
    build_patient_interior(root)
    wheel_pivots  = build_chassis_engine_wheels(root)

    _setup_drivers(root, cab_pivots, koffer_pivots, wheel_pivots, sw_piv)
    bpy.context.view_layer.update()

    _report_geometry_and_bounds()
    _export_glb()

    _setup_embedded_studio()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
