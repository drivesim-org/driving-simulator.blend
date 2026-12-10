# -*- coding: utf-8 -*-
"""
Мастер-сборщик полной 3D-модели VW Passat B5 GP (3BG, 10/2000) 1.9 TDI PD (AVF)
Седан Highline (Candy White LB9A + светлый салон Sonnenbeige / Vavona):
- Объединяет все 10 коллекций (экстерьер, 6 открываемых элементов, шасси/днище,
  4-рычажная и торсионная подвеска, колёса Road America 16" и тормоза,
  подкапотное 1.9 TDI, внутренности ДВС, сцепление DMF + 6-МКПП 01E с потрохами,
  интерьер Highline + 4 дверные карты, риг-контроллеры);
- Настраивает интерактивные Custom Properties + драйверы на VW_Passat_B5_GP_Root
  для плавного открывания каждой из 6 дверей/капота/багажника, поворота руля/колёс
  и вращения КВ/РВ/маховика;
- Конвертирует 3D-шильдики в чистый Mesh, упаковывает все текстуры, сохраняет .blend
  и экспортирует игровые модели .glb и .fbx!
"""

import os
import sys
import math
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import specs as S
from geom_utils import get_or_create_collection, make_empty
from build_body import build_body_and_closures
from build_exterior_details import build_exterior_details
from build_wheels_brakes import build_wheels_and_brakes
from build_chassis_suspension import build_chassis_and_suspension
from build_engine_internals import build_engine_internals
from build_engine_bay import build_engine_bay
from build_drivetrain_gearbox import build_drivetrain_and_gearbox
from build_door_cards import build_all_door_cards
from build_interior import build_interior_highline


def _add_driver(target_obj, data_path, index, root_obj, prop_name, expr):
    """Создаёт драйвер Blender, связывающий свойство корня с поворотом узла."""
    fc = target_obj.driver_add(data_path, index)
    drv = fc.driver
    drv.type = "SCRIPTED"
    var = drv.variables.new()
    var.name = "v"
    var.type = "SINGLE_PROP"
    var.targets[0].id = root_obj
    var.targets[0].data_path = f'["{prop_name}"]'
    drv.expression = expr


def _setup_interactive_drivers(root, pivots, wheel_pivots, sw_piv, crank_piv, cam_piv, cl_piv):
    """Настраивает пользовательские слайдеры (Custom Properties) на корневом объекте для управления моделью."""
    props = [
        ("open_door_FL",     0.0, 0.0, 1.0,  "Открытие передней левой двери (0..1)"),
        ("open_door_FR",     0.0, 0.0, 1.0,  "Открытие передней правой двери (0..1)"),
        ("open_door_RL",     0.0, 0.0, 1.0,  "Открытие задней левой двери (0..1)"),
        ("open_door_RR",     0.0, 0.0, 1.0,  "Открытие задней правой двери (0..1)"),
        ("open_hood",        0.0, 0.0, 1.0,  "Открытие капота (0..1)"),
        ("open_trunk",       0.0, 0.0, 1.0,  "Открытие крышки багажника (0..1)"),
        ("steer_angle_deg",  0.0, -35.0, 35.0, "Угол поворота передних колёс (град)"),
        ("wheel_spin_deg",   0.0, -3600.0, 3600.0, "Вращение колёс и тормозных дисков (град)"),
        ("engine_crank_deg", 0.0, -3600.0, 3600.0, "Вращение коленвала/маховика/распредвала (град)"),
    ]
    for name, default, mn, mx, desc in props:
        root[name] = default
        try:
            ui = root.id_properties_ui(name)
            ui.update(min=mn, max=mx, soft_min=mn, soft_max=mx, description=desc)
        except Exception:
            pass

    # Драйверы 6 открываемых элементов
    _add_driver(pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL", "-v * 1.12")
    _add_driver(pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR", " v * 1.12")
    _add_driver(pivots["Door_RL"], "rotation_euler", 2, root, "open_door_RL", "-v * 1.02")
    _add_driver(pivots["Door_RR"], "rotation_euler", 2, root, "open_door_RR", " v * 1.02")
    _add_driver(pivots["Hood"],    "rotation_euler", 0, root, "open_hood",    " v * 0.94")
    _add_driver(pivots["Trunk"],   "rotation_euler", 0, root, "open_trunk",   "-v * 1.32")

    # Драйверы рулевого управления (передние колёса + руль в салоне с передаточным числом 15:1!)
    _add_driver(wheel_pivots["FL"][0], "rotation_euler", 2, root, "steer_angle_deg", "radians(v)")
    _add_driver(wheel_pivots["FR"][0], "rotation_euler", 2, root, "steer_angle_deg", "radians(v)")
    _add_driver(sw_piv,                "rotation_euler", 1, root, "steer_angle_deg", "radians(v * 15.0)")

    # Драйверы вращения всех 4 колёс (вокруг оси X, качение вперёд при -X!)
    for tag in ["FL", "FR", "RL", "RR"]:
        _add_driver(wheel_pivots[tag][1], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(v)")

    # Драйверы вращения КВ, маховика/сцепления (1:1) и распредвала (1:2 — 4-тактный дизель!)
    _add_driver(crank_piv, "rotation_euler", 1, root, "engine_crank_deg", "radians(v)")
    _add_driver(cl_piv,    "rotation_euler", 1, root, "engine_crank_deg", "radians(v)")
    _add_driver(cam_piv,   "rotation_euler", 1, root, "engine_crank_deg", "radians(v * 0.5)")


def _convert_font_badges_to_mesh():
    """Конвертирует 3D-шильдики типа FONT (PASSAT, TDI) в чистую сетку Mesh для совместимости с GLB/FBX."""
    font_objs = [o for o in bpy.data.objects if o.type == "FONT"]
    if not font_objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in font_objs:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.select_all(action="DESELECT")


def _setup_studio_scene_and_viewport(root):
    """
    Встраивает студийный свет, AgX, EEVEE, односторонний студийный пол (невидимый при осмотре днища снизу!),
    пресет-камеры и чистый режим 3D Viewport ('RENDERED') прямо внутрь .blend,
    чтобы при открытии в Blender модель сразу выглядела 1-в-1 как на шоукейс-рендерах!
    """
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_samples"):
            scene.eevee.taa_samples = 16
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True

    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.60

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    # 1. Мягкий студийный градиент неба (идентичен шоукейсу!)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.32, 0.38, 0.48, 1.0)
    ramp.color_ramp.elements[-1].position = 0.90
    ramp.color_ramp.elements[-1].color = (0.72, 0.78, 0.86, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 2. Односторонний студийный пол (чистый Principled BSDF + use_backface_culling — НОЛЬ шума и засвета сверху,
    #    и полностью прозрачен для камеры при осмотре днища снизу!)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, -0.001))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    floor.hide_select = True
    mat_fl = bpy.data.materials.new("StudioFloorMat")
    mat_fl.use_backface_culling = True
    bsdf = mat_fl.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.095, 0.100, 0.110, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.46
    floor.data.materials.append(mat_fl)
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)

    # 3. Студийный свет (Key, Fill, Rim, TopStrip, салонный заполняющий — 1-в-1 как в шоукейсе;
    #    нижние лампы Studio_Under* выключены по умолчанию, чтобы не засвечивать пол и борта, их можно включить в Outliner для осмотра днища!)
    lights = [
        ("Studio_KeyLight",    "AREA",  ( 4.4,  4.8,  3.8), (5.0, 2.5), 1250, (1.00, 0.98, 0.95), (0.0,  0.0, 0.65)),
        ("Studio_FillLight",   "AREA",  (-5.2,  2.2,  2.6), (4.5, 2.2),  620, (0.86, 0.92, 1.00), (0.0,  0.0, 0.65)),
        ("Studio_RimLight",    "AREA",  (-3.2, -5.5,  3.4), (5.5, 1.8), 1050, (0.95, 0.97, 1.00), (0.0,  0.0, 0.65)),
        ("Studio_TopStrip",    "AREA",  ( 0.0,  0.2,  4.4), (1.8, 6.0),  620, (1.00, 1.00, 1.00), (0.0,  0.0, 0.65)),
        ("Studio_InteriorPt",  "POINT", ( 0.0, -0.1,  1.24),(0.3, 0.3),   45, (1.00, 0.95, 0.86), None),
        ("Studio_UnderFront",  "AREA",  ( 0.0,  1.2, -1.6), (2.2, 2.6),  520, (0.95, 0.97, 1.00), (0.0,  1.2, 0.35)),
        ("Studio_UnderRear",   "AREA",  ( 0.0, -1.2, -1.6), (2.2, 2.6),  520, (0.95, 0.97, 1.00), (0.0, -1.2, 0.35)),
    ]
    for lname, ltype, loc, sz, energy, col_rgb, tgt in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = col_rgb
        if ltype == "AREA":
            ld.shape = "RECTANGLE"
            ld.size = sz[0]
            ld.size_y = sz[1]
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        if tgt is not None:
            lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lo.hide_select = True
        if lname.startswith("Studio_Under"):
            lo.hide_viewport = True
            lo.hide_render = True
        col_st.objects.link(lo)

    # 4. Набор готовых студийных камер (Numpad 0 -> сразу кадр шоукейса!)
    cam_presets = [
        ("Cam_01_Front34",  (-4.1,  4.9,  1.52), ( 0.00,  0.05, 0.68), 50.0),
        ("Cam_02_Rear34",   (-4.0, -4.9,  1.52), ( 0.00, -0.10, 0.68), 50.0),
        ("Cam_03_Cockpit",  ( 0.04,-0.34, 1.05), (-0.12,  0.56, 0.72), 22.0),
        ("Cam_04_EngineBay",(-1.15, 2.75, 1.55), ( 0.00,  1.62, 0.54), 36.0),
        ("Cam_05_Underbody",(-1.85,-0.35,-3.65), ( 0.00,  0.00, 0.25), 35.0),
    ]
    first_cam = None
    for cname, cloc, ctgt, clens in cam_presets:
        cd = bpy.data.cameras.new(cname)
        cd.lens = clens
        cd.clip_start = 0.02
        cd.clip_end = 150.0
        co = bpy.data.objects.new(cname, cd)
        co.location = cloc
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if first_cam is None:
            first_cam = co
    scene.camera = first_cam

    # Уменьшаем все Empty-пивоты, чтобы не загромождали сцену
    for o in bpy.data.objects:
        if o.type == "EMPTY":
            o.empty_display_size = 0.05 if o == root else 0.022

    # 5. Настраиваем ВСЕ 3D Viewport в сохранённых экранах Blender в режим 'MATERIAL' с scene lights/world
    #    (использует тот же EEVEE + AgX + StudioWorld + студийные лампы 1-в-1 как в шоукейсе, и НЕ сбрасывается Blender в SOLID при открытии!)
    vp_cam_loc = Vector((-4.1, 4.9, 1.52))
    vp_target = Vector((0.0, -0.05, 0.68))
    vp_dist = (vp_cam_loc - vp_target).length
    vp_rot = (vp_target - vp_cam_loc).to_track_quat("-Z", "Y")

    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                space.lens = 50.0
                space.clip_start = 0.02
                space.clip_end = 200.0
                space.shading.type = "MATERIAL"
                space.shading.use_scene_lights = True
                space.shading.use_scene_world = True
                space.shading.use_scene_lights_render = True
                space.shading.use_scene_world_render = True
                space.overlay.show_relationship_lines = False
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                space.overlay.show_cursor = False
                space.overlay.show_extras = False
                space.overlay.show_bones = False
                if space.region_3d is not None:
                    space.region_3d.view_perspective = "PERSP"
                    space.region_3d.view_location = vp_target
                    space.region_3d.view_distance = vp_dist
                    space.region_3d.view_rotation = vp_rot

    # Делаем активным корень (чтобы в Object Properties -> Custom Properties сразу были слайдеры дверей!), но снимаем оранжевую обводку
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = root


def build_full_passat():
    """Строит всю модель VW Passat B5 GP (3BG) 1.9 TDI Highline в чистой сцене Blender со студийным вьюпортом."""
    # Загружаем заводскую сцену с сохранением стандартных UI-экранов (Layout, Modeling, Shading и т.д.)!
    bpy.ops.wm.read_factory_settings(use_empty=False)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c)
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    col_rig = get_or_create_collection("10_Rig_Controls")
    root = make_empty("VW_Passat_B5_GP_Root", (0, 0, 0), col=col_rig, size=0.05)

    # Пошаговая сборка всех систем автомобиля
    pivots = build_body_and_closures(root)
    build_exterior_details(root)
    wheel_pivots = build_wheels_and_brakes(root)
    build_chassis_and_suspension(root)
    _, crank_piv, cam_piv = build_engine_internals(root)
    build_engine_bay(root)
    cl_piv = build_drivetrain_and_gearbox(root)
    build_all_door_cards(pivots)
    sw_piv = build_interior_highline(root)

    _convert_font_badges_to_mesh()
    _setup_interactive_drivers(root, pivots, wheel_pivots, sw_piv, crank_piv, cam_piv, cl_piv)
    _setup_studio_scene_and_viewport(root)

    # Упаковываем все текстуры внутрь .blend
    try:
        bpy.ops.file.pack_all()
    except Exception as e:
        print("[assemble] pack_all warning:", e)

    # Подсчёт статистики модели (только объекты автомобиля, без студии!)
    col_st = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    st_objs = set(col_st.objects) if col_st else set()
    car_objs = [o for o in bpy.data.objects if o not in st_objs]
    n_objs = len(car_objs)
    n_meshes = sum(1 for o in car_objs if o.type == "MESH")
    n_verts = sum(len(o.data.vertices) for o in car_objs if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in car_objs if o.type == "MESH")
    print(f"[assemble] Built VW Passat B5 GP (3BG) 1.9 TDI Highline:")
    print(f"           Car Objects={n_objs}, Meshes={n_meshes}, Base Verts={n_verts:,}, Base Polys={n_polys:,}")
    return root, pivots, wheel_pivots


def save_and_export(export_game=True):
    """Сохраняет мастер .blend (со студией и настроенным вьюпортом) и экспортирует чистые игровые .glb/.fbx (без студии!)."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[assemble] Saved master blend: {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)//1024} KB)")

    if export_game:
        # Выбираем ТОЛЬКО объекты автомобиля (исключаем студийный пол, лампы и камеры 00_Studio_Lighting_Cameras!)
        col_st = bpy.data.collections.get("00_Studio_Lighting_Cameras")
        st_objs = set(col_st.objects) if col_st else set()
        bpy.ops.object.select_all(action="DESELECT")
        for o in bpy.data.objects:
            if o not in st_objs:
                o.select_set(True)

        # 1. Экспорт в glTF Binary (.glb) — стандарт для Unity, Godot, Three.js, Unreal, WebGL
        glb_path = os.path.join(S.EXPORT_DIR, "VW_Passat_B5_GP_3BG_19TDI_Highline.glb")
        try:
            bpy.ops.export_scene.gltf(
                filepath=glb_path,
                export_format="GLB",
                use_selection=True,
                export_apply=True,
                export_yup=True,
                export_materials="EXPORT",
            )
            print(f"[export] Saved GLB: {glb_path} ({os.path.getsize(glb_path)//1024} KB)")
        except Exception as e:
            print("[export] GLB export warning:", e)

        # 2. Экспорт в FBX (.fbx) — стандарт для Unreal Engine / Unity / BeamNG
        fbx_path = os.path.join(S.EXPORT_DIR, "VW_Passat_B5_GP_3BG_19TDI_Highline.fbx")
        try:
            bpy.ops.export_scene.fbx(
                filepath=fbx_path,
                use_selection=True,
                use_mesh_modifiers=True,
                apply_scale_options="FBX_SCALE_ALL",
                path_mode="COPY",
                embed_textures=True,
            )
            print(f"[export] Saved FBX: {fbx_path} ({os.path.getsize(fbx_path)//1024} KB)")
        except Exception as e:
            print("[export] FBX export warning:", e)

        bpy.ops.object.select_all(action="DESELECT")


if __name__ == "__main__":
    build_full_passat()
    save_and_export(export_game=True)
