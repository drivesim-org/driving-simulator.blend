# -*- coding: utf-8 -*-
"""
Главный сборщик VW T4 (70X, рестайлинг 1995 «Langer Vorderwagen») Multivan · 2.5 TDI (ACV, 102 PS, 5-цил.)
в цвете Candy White (LB9A) для DriveSim.org.

Собирает все 10 модулей, настраивает драйверы всех открываемых панелей
(open_door_FL, open_door_FR, open_door_RL=0, СДВИЖНАЯ ПРАВАЯ ДВЕРЬ open_door_RR по location X/Y,
open_hood, высокая подъёмная 5-я дверь open_trunk, steer_angle_deg, wheel_spin_deg, engine_crank_deg),
конвертирует 3D-шильдики в Mesh, экспортирует чистые игровые .glb и .fbx (БЕЗ студии!),
затем добавляет встроенную студию освещения, односторонний пол, 5 камер и MATERIAL-вьюпорт
и сохраняет мастер-файл VW_T4_1995_Multivan_25TDI.blend.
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
from geom_utils import get_or_create_collection, make_empty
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
    """Настраивает пользовательские параметры на VW_T4_1995_Root и драйверы всех подвижных узлов."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),
        "open_door_FR":     (0.0, 0.0, 1.0),
        "open_door_RL":     (0.0, 0.0, 0.0),  # на стандартном VW T4 нет левой задней двери!
        "open_door_RR":     (0.0, 0.0, 1.0),  # ПРАВАЯ СДВИЖНАЯ ДВЕРЬ (выдвижение +X и откат -Y!)
        "open_hood":        (0.0, 0.0, 1.0),
        "open_trunk":       (0.0, 0.0, 1.0),  # огромная верхнепетлевая подъёмная 5-я дверь!
        "steer_angle_deg":  (0.0, -34.0, 34.0),
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # Передние распашные двери кабины
    _add_driver(body_pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL", "-val * 1.15")
    _add_driver(body_pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR", "val * 1.15")

    # ПРАВАЯ СДВИЖНАЯ ДВЕРЬ VW T4 (open_door_RR):
    # фаза 0..0.24 -> плавно выходит наружу (+X на +0.095 м);
    # фаза 0.16..1.0 -> откатывается назад вдоль хромированной рельсы (-Y на -1.00 м)!
    px_rr, py_rr, _ = S.PIVOT_DOOR_RR
    _add_driver(
        body_pivots["Door_RR"], "location", 0, root, "open_door_RR",
        f"{px_rr:.4f} + 0.095 * (1.0 - (1.0 - min(1.0, val / 0.24)) ** 2)"
    )
    _add_driver(
        body_pivots["Door_RR"], "location", 1, root, "open_door_RR",
        f"{py_rr:.4f} - 1.000 * max(0.0, (val - 0.16) / 0.84)"
    )

    # Короткий наклонный капот и огромная подъёмная 5-я дверь (open_trunk)
    _add_driver(body_pivots["Hood"],  "rotation_euler", 0, root, "open_hood",  "val * 0.88")
    _add_driver(body_pivots["Trunk"], "rotation_euler", 0, root, "open_trunk", "-val * 1.56")

    # Поворот передних колёс и 4-спицевого фургонного руля
    _add_driver(wheel_pivots["Wheel_FL_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_FR_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(sw_piv, "rotation_euler", 1, root, "steer_angle_deg", "radians(val) * 15.5")

    # Вращение всех 4 колёс + тормозных дисков
    for wtag in ["Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"]:
        _add_driver(wheel_pivots[f"{wtag}_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")

    # Вращение поперечного 5-цилиндрового коленвала и маховика DMF (ось X!)
    _add_driver(crank_piv, "rotation_euler", 0, root, "engine_crank_deg", "radians(val)")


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
    """Экспортирует чистую модель микроавтобуса VW T4 (БЕЗ студии и камер!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "VW_T4_1995_Multivan_25TDI.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "VW_T4_1995_Multivan_25TDI.fbx")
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
    """Встраивает студию, односторонний пол и 5 камер, адаптированных под высоту 1.94 м + вывеску Driving School."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.58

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

    bpy.ops.mesh.primitive_plane_add(size=42.0, location=(0.0, 0.0, -0.002))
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

    add_area("Studio_Overhead",   ( 0.0,  0.2, 5.4), (0.0,  0.0, 1.0), 260, 4.8, 6.2, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-4.4,  3.8, 2.7), (0.0,  0.1, 0.9), 340, 3.6, 2.6, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 4.6,  3.2, 2.5), (0.0,  0.1, 0.9), 220, 3.4, 2.4, (0.92, 0.96, 1.00))
    add_area("Studio_RimRear",    ( 3.4, -4.8, 2.8), (0.0, -0.3, 1.0), 270, 4.0, 2.2, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-3.8, -4.4, 2.4), (0.0, -0.3, 0.9), 195, 3.6, 2.0, (0.96, 0.98, 1.00))
    add_area("Studio_UnderFront", ( 0.0,  1.4, -1.7), (0.0,  1.4, 0.35), 210, 2.6, 2.6, (0.96, 0.98, 1.0), hidden=True)
    add_area("Studio_UnderRear",  ( 0.0, -1.4, -1.7), (0.0, -1.4, 0.35), 210, 2.6, 2.6, (0.96, 0.98, 1.0), hidden=True)

    # 5 камер, адаптированных под высокий и длинный VW T4 (L=4.789 м, H=2.12 м с вывеской!)
    cams = [
        ("Cam_Hero_Front34", (-4.85,  4.75, 1.88), (0.0,  0.05, 1.02), 40.0),
        ("Cam_Rear34",       ( 4.85, -4.85, 1.90), (0.0, -0.08, 1.02), 40.0),
        ("Cam_Side_Profile", (-6.80,  0.00, 1.06), (0.0,  0.00, 1.06), 55.0),
        ("Cam_EngineBay",    (-0.78,  2.95, 2.08), (0.04, 1.66, 0.80), 34.0),
        ("Cam_Cockpit",      (-0.08, -0.25, 1.44), (-0.22, 0.82, 0.98), 25.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 140.0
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

    col_root = get_or_create_collection("VW_T4_1995_Multivan_25TDI")
    root = make_empty("VW_T4_1995_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.05)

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

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[VW T4 1995 MULTIVAN 2.5 TDI] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
