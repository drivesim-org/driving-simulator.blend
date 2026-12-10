# -*- coding: utf-8 -*-
"""
Главный сборщик 12-метрового городского низкопольного автобуса
Mercedes-Benz Citaro O 530 (1998 original shape, 1-е поколение, 3-дверный Solo) ·
OM 906 hLA (R6 6.4L, 279 л.с.) + АКПП ZF Ecomat/Voith DIWA + портальный мост ZF AV 132
в нейтральной собственной ливрее DriveSim Transit.

Собирает все модули, настраивает риг и драйверы на MB_Citaro_O530_Root:
- open_door_FL: 1-я (передняя) двустворчатая дверь;
- open_door_FR: 2-я (средняя) двустворчатая дверь + откидная рампа для колясок;
- open_door_RL: 3-я (задняя) двустворчатая дверь;
- open_door_RR: дверца кабины водителя + левый сервисный люк АКБ;
- open_hood: передний сервисный люк маски со звездой Mercedes;
- open_trunk: большая подъёмная задняя крышка моторного отсека OM 906 hLA;
- steer_angle_deg, wheel_spin_deg, engine_crank_deg.
Конвертирует 3D-шильдики FONT в Mesh, экспортирует чистые игровые .glb и .fbx (БЕЗ студии!),
встраивает масштабную автобусную студию (пол 70×70 м!) и сохраняет MB_Citaro_O530_1998.blend.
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
from build_body import build_body_and_closures
from build_exterior_details import build_exterior_details
from build_wheels_brakes import build_wheels_and_brakes
from build_chassis_suspension import build_chassis_and_suspension
from build_engine_internals import build_engine_internals
from build_engine_bay import build_engine_bay
from build_drivetrain_gearbox import build_drivetrain_and_gearbox
from build_interior import build_interior


def _add_driver(obj, prop_path, index, root_obj, custom_prop, expr):
    """Привязывает анимируемый драйвер к объекту от пользовательского свойства на Root."""
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "val"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root_obj
    v.targets[0].data_path = f'["{custom_prop}"]'
    d.expression = expr


def _setup_drivers(root, body_pivots, wheel_pivots, sw_piv, cab_door_piv, crank_piv):
    """Настраивает пользовательские параметры на MB_Citaro_O530_Root и драйверы всех подвижных узлов."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),   # Передняя двустворчатая дверь (Door 1)
        "open_door_FR":     (0.0, 0.0, 1.0),   # Средняя двустворчатая дверь (Door 2) + рампа!
        "open_door_RL":     (0.0, 0.0, 1.0),   # Задняя двустворчатая дверь (Door 3)
        "open_door_RR":     (0.0, 0.0, 1.0),   # Дверца кабины VDV + левый люк АКБ
        "open_hood":        (0.0, 0.0, 1.0),   # Передний сервисный люк маски
        "open_trunk":       (0.0, 0.0, 1.0),   # Задняя подъёмная крышка двигателя OM 906 hLA
        "steer_angle_deg":  (0.0, -42.0, 42.0),
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 3 двустворчатые пассажирские двери (наружный поворот ±85°!) + рампа колясок в Door 2
    _add_driver(body_pivots["Door1_F"], "rotation_euler", 2, root, "open_door_FL", "val * 1.48")
    _add_driver(body_pivots["Door1_R"], "rotation_euler", 2, root, "open_door_FL", "-val * 1.48")

    _add_driver(body_pivots["Door2_F"], "rotation_euler", 2, root, "open_door_FR", "val * 1.48")
    _add_driver(body_pivots["Door2_R"], "rotation_euler", 2, root, "open_door_FR", "-val * 1.48")
    _add_driver(body_pivots["Ramp"],    "rotation_euler", 1, root, "open_door_FR", "val * 3.36")

    _add_driver(body_pivots["Door3_F"], "rotation_euler", 2, root, "open_door_RL", "val * 1.48")
    _add_driver(body_pivots["Door3_R"], "rotation_euler", 2, root, "open_door_RL", "-val * 1.48")

    # Дверца кабины VDV и левый сервисный люк АКБ
    _add_driver(cab_door_piv,           "rotation_euler", 2, root, "open_door_RR", "-val * 1.30")
    _add_driver(body_pivots["SvcFlap"], "rotation_euler", 1, root, "open_door_RR", "val * 1.45")

    # Передний сервисный люк маски (open_hood) и задняя крышка двигателя OM 906 hLA (open_trunk)
    _add_driver(body_pivots["Hood"],    "rotation_euler", 0, root, "open_hood",    "val * 1.12")
    _add_driver(body_pivots["Trunk"],   "rotation_euler", 0, root, "open_trunk",   "-val * 1.48")

    # Поворот передних колёс и автобусного руля Mercedes (ось локальной Z на sw_piv!)
    _add_driver(wheel_pivots["Wheel_FL_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_FR_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(sw_piv,                         "rotation_euler", 2, root, "steer_angle_deg", "radians(val) * 18.0")

    # Вращение всех 4 колёсных узлов (2 передних + 4 спаренных задних!)
    for wtag in ["Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"]:
        _add_driver(wheel_pivots[f"{wtag}_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")

    # Вращение продольного 6-цилиндрового коленвала OM 906 hLA (ось Y!)
    _add_driver(crank_piv, "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")


def _convert_font_objects_to_mesh():
    """Конвертирует все 3D-шильдики (FONT) в Mesh для чистого экспорта в glTF/FBX."""
    font_objs = [o for o in bpy.data.objects if o.type == "FONT"]
    if not font_objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for fo in font_objs:
        fo.select_set(True)
    bpy.context.view_layer.objects.active = font_objs[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.select_all(action="DESELECT")


def _export_game_formats():
    """Экспортирует чистую модель автобуса Citaro O 530 (БЕЗ студии и камер!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "MB_Citaro_O530_1998.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "MB_Citaro_O530_1998.fbx")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", export_apply=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
    )
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_mesh_modifiers=True, path_mode="COPY", embed_textures=True,
        bake_anim=False, add_leaf_bones=False,
    )
    print(f"[EXPORT] GLB: {glb_path} ({os.path.getsize(glb_path)/1024/1024:.2f} MB)")
    print(f"[EXPORT] FBX: {fbx_path} ({os.path.getsize(fbx_path)/1024/1024:.2f} MB)")


def _setup_embedded_studio_viewport():
    """Встраивает большую автобусную студию (пол 72×72 м!) и 5 камер под габариты 11.95 × 2.55 × 3.08 м."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.52

    world = bpy.data.worlds.new("StudioWorld")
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
    bg.inputs["Strength"].default_value = 0.86
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=72.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.34
    fbsdf.inputs["Specular IOR Level"].default_value = 0.35
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, color=(1, 1, 1), hidden=False):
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
        if hidden:
            lo.hide_viewport = True
            lo.hide_render = True
        return lo

    # Масштабное освещение для 12-метрового автобуса!
    add_area("Studio_Overhead",   (  0.0,   0.0, 10.5), (0.0,  0.0, 1.5), 1450,  8.0, 16.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-10.5,  10.5,  5.5), (0.0,  0.5, 1.5), 1900,  7.5,  5.0, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 11.0,   9.5,  5.2), (0.0,  0.5, 1.5), 1350,  7.5,  5.0, (0.93, 0.97, 1.00))
    add_area("Studio_RimRearR",   ( 10.0, -11.0,  5.5), (0.0, -0.5, 1.5), 1650,  8.0,  4.8, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-10.5, -10.5,  5.0), (0.0, -0.5, 1.5), 1250,  7.5,  4.5, (0.96, 0.98, 1.00))
    add_area("Studio_UnderF",     (  0.0,   3.5, -3.6), (0.0,  3.5, 0.3),  950,  4.5,  5.0, (0.96, 0.98, 1.00), hidden=True)
    add_area("Studio_UnderM",     (  0.0,   0.0, -3.6), (0.0,  0.0, 0.3),  950,  4.5,  5.0, (0.96, 0.98, 1.00), hidden=True)
    add_area("Studio_UnderR",     (  0.0,  -3.8, -3.6), (0.0, -3.8, 0.3),  950,  4.5,  5.0, (0.96, 0.98, 1.00), hidden=True)

    # 5 встроенных камер под 11.95 м автобус!
    cams = [
        ("Cam_Hero_Front34", (-10.8,  11.8, 3.15), (0.0,  0.20, 1.48), 42.0),
        ("Cam_Rear34",       ( 10.8, -11.8, 3.15), (0.0, -0.20, 1.48), 42.0),
        ("Cam_Side_Profile", (-16.5,   0.0, 1.52), (0.0,  0.00, 1.52), 55.0),
        ("Cam_EngineBay",    (  0.95, -8.35, 1.25), (-0.08, -5.35, 0.92), 34.0),
        ("Cam_Cockpit",      ( -0.18,  4.38, 1.62), (-0.64,  5.28, 1.14), 24.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 220.0
        co = bpy.data.objects.new(cname, cd)
        co.location = cloc
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if hero_cam is None:
            hero_cam = co
    scene.camera = hero_cam

    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.shading.type = "MATERIAL"
                        sp.shading.use_scene_lights = True
                        sp.shading.use_scene_world = True
                        sp.overlay.show_floor = False
                        sp.overlay.show_axis_x = False
                        sp.overlay.show_axis_y = False
                        sp.overlay.show_relationship_lines = False
                        sp.overlay.show_extras = False
                        if sp.region_3d:
                            sp.region_3d.view_perspective = "CAMERA"


def main():
    bpy.ops.wm.read_factory_settings(use_empty=False)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l, do_unlink=True)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)

    col_root = get_or_create_collection("MB_Citaro_O530_1998")
    root = make_empty("MB_Citaro_O530_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.10)

    body_pivots = build_body_and_closures(root)
    build_exterior_details(root, body_pivots)
    wheel_pivots = build_wheels_and_brakes(root)
    build_chassis_and_suspension(root)
    eng_root, crank_piv = build_engine_internals(root)
    build_engine_bay(root, eng_root)
    build_drivetrain_and_gearbox(root, eng_root, crank_piv)
    sw_piv, cab_door_piv = build_interior(root)

    _setup_drivers(root, body_pivots, wheel_pivots, sw_piv, cab_door_piv, crank_piv)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[MB CITARO O 530 1998] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
