# -*- coding: utf-8 -*-
"""
Главный сборщик VW Golf IV (1J5) Variant (1999) 1.9 TDI (AHF) — Candy White (LB9A) + DriveSim.org.
Собирает все 10 модулей, настраивает драйверы 6 открываний / руля / колёс / коленвала,
конвертирует 3D-шильдики в Mesh, экспортирует чистые игровые .glb и .fbx (без студии!),
затем добавляет встроенную студию освещения, односторонний пол, 5 камер и MATERIAL-вьюпорт 1-в-1
как в шоукейсе и сохраняет мастер-файл VW_Golf_IV_Variant_1999_19TDI.blend.
"""

import os
import sys
import math
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import specs as S
from geom_utils import get_or_create_collection, make_empty, make_box
from build_body import build_body_and_closures
from build_exterior_details import build_exterior_details
from build_wheels_brakes import build_wheels_and_brakes
from build_chassis_suspension import build_chassis_and_suspension
from build_engine_internals import build_engine_internals
from build_engine_bay import build_engine_bay
from build_drivetrain_gearbox import build_drivetrain_and_gearbox
from build_door_cards import build_all_door_cards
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


def _setup_drivers(root, body_pivots, wheel_pivots, sw_piv, crank_piv):
    """Настраивает пользовательские параметры на корневом Empty и драйверы всех подвижных узлов."""
    props = {
        "open_door_FL":    (0.0, 0.0, 1.0),
        "open_door_FR":    (0.0, 0.0, 1.0),
        "open_door_RL":    (0.0, 0.0, 1.0),
        "open_door_RR":    (0.0, 0.0, 1.0),
        "open_hood":       (0.0, 0.0, 1.0),
        "open_tailgate":   (0.0, 0.0, 1.0),
        "steer_angle_deg": (0.0, -34.0, 34.0),
        "wheel_spin_deg":  (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 6 открываемых панелей
    _add_driver(body_pivots["Door_FL"],  "rotation_euler", 2, root, "open_door_FL",  "-val * 1.15")
    _add_driver(body_pivots["Door_FR"],  "rotation_euler", 2, root, "open_door_FR",  "val * 1.15")
    _add_driver(body_pivots["Door_RL"],  "rotation_euler", 2, root, "open_door_RL",  "-val * 1.15")
    _add_driver(body_pivots["Door_RR"],  "rotation_euler", 2, root, "open_door_RR",  "val * 1.15")
    _add_driver(body_pivots["Hood"],     "rotation_euler", 0, root, "open_hood",     "val * 0.86")
    # 5-я дверь универсала поднимается ВВЕРХ на 93° вокруг верхних петель у крыши!
    _add_driver(body_pivots["Tailgate"], "rotation_euler", 0, root, "open_tailgate", "-val * 1.62")

    # Поворот передних колёс и 3-спицевого руля
    _add_driver(wheel_pivots["Wheel_FL_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_FR_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(sw_piv, "rotation_euler", 1, root, "steer_angle_deg", "radians(val) * 14.5")

    # Вращение всех 4 колёс + тормозных дисков
    for wtag in ["Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"]:
        _add_driver(wheel_pivots[f"{wtag}_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")

    # Вращение поперечного коленвала и маховика DMF (ось X!)
    _add_driver(crank_piv, "rotation_euler", 0, root, "engine_crank_deg", "radians(val)")


def _convert_font_objects_to_mesh():
    """Конвертирует 3D-шильдики (FONT) в Mesh для безупречного экспорта в glTF/FBX."""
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
    """Экспортирует чистую модель автомобиля (БЕЗ студии и камер!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "VW_Golf_IV_Variant_1999_19TDI.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "VW_Golf_IV_Variant_1999_19TDI.fbx")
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
    """
    Встраивает студийный свет, StudioWorld, односторонний пол (use_backface_culling=True),
    5 студийных камер и переводит активный 3D-вьюпорт в режим MATERIAL + use_scene_lights/world=True,
    AgX - Medium High Contrast, exposure=-0.60 — 1-в-1 как в шоукейсе сразу при открытии .blend!
    """
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.60

    # Студийное небо StudioWorld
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
    bg.inputs["Strength"].default_value = 0.88
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    # Односторонний студийный пол (невидим снизу при осмотре днища благодаря use_backface_culling!)
    bpy.ops.mesh.primitive_plane_add(size=36.0, location=(0.0, 0.0, -0.002))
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

    add_area("Studio_Overhead",   ( 0.0,  0.2, 4.8), (0.0, 0.0, 0.7), 220, 4.4, 5.6, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-3.8,  3.2, 2.2), (0.0, 0.1, 0.6), 310, 3.2, 2.2, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 4.0,  2.6, 2.0), (0.0, 0.1, 0.6), 190, 3.0, 2.0, (0.92, 0.96, 1.00))
    add_area("Studio_RimRear",    ( 2.8, -4.4, 2.3), (0.0, -0.3, 0.7), 240, 3.8, 1.8, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-3.4, -3.8, 1.9), (0.0, -0.3, 0.6), 175, 3.2, 1.8, (0.96, 0.98, 1.00))
    # Нижние лампы — выключены по умолчанию (не пересвечивают пол!), включаются только при рендере днища
    add_area("Studio_UnderFront", (0.0,  1.2, -1.5), (0.0,  1.2, 0.3), 180, 2.4, 2.4, (0.96, 0.98, 1.0), hidden=True)
    add_area("Studio_UnderRear",  (0.0, -1.2, -1.5), (0.0, -1.2, 0.3), 180, 2.4, 2.4, (0.96, 0.98, 1.0), hidden=True)

    # 5 встроенных камер шоукейса (с идеальным полным кадрированием универсала целиком!)
    cams = [
        ("Cam_Hero_Front34", (-4.25,  4.15, 1.52), (0.0,  0.00, 0.78), 42.0),
        ("Cam_Rear34",       ( 4.25, -4.25, 1.55), (0.0, -0.10, 0.78), 42.0),
        ("Cam_Side_Profile", (-5.80,  0.00, 0.90), (0.0,  0.00, 0.82), 55.0),
        ("Cam_EngineBay",    (-0.75,  2.65, 1.85), (0.0,  1.45, 0.55), 34.0),
        ("Cam_Cockpit",      (-0.08, -0.46, 1.12), (-0.18, 0.55, 0.72), 26.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 120.0
        co = bpy.data.objects.new(cname, cd)
        co.location = cloc
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if hero_cam is None:
            hero_cam = co
    scene.camera = hero_cam

    # Настраиваем 3D-вьюпорты во всех экранах: MATERIAL + студийный свет + вид из Hero-камеры!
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

    col_root = get_or_create_collection("VW_Golf_IV_Variant_1999_19TDI")
    root = make_empty("VW_Golf_IV_Variant_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.05)

    # Пошаговая сборка всех 10 инженерных модулей
    body_pivots = build_body_and_closures(root)
    build_exterior_details(root)
    wheel_pivots = build_wheels_and_brakes(root)
    build_chassis_and_suspension(root)
    eng_root, crank_piv = build_engine_internals(root)
    build_engine_bay(root, eng_root)
    build_drivetrain_and_gearbox(root, eng_root, crank_piv)
    build_all_door_cards(body_pivots)
    sw_piv = build_interior(root)

    _setup_drivers(root, body_pivots, wheel_pivots, sw_piv, crank_piv)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    # Статистика модели
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[GOLF IV VARIANT 1999] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    # 1. Экспорт чистых игровых .glb и .fbx (ДО добавления студии!)
    _export_game_formats()

    # 2. Встроенная студия + MATERIAL-вьюпорт + сохранение .blend
    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
