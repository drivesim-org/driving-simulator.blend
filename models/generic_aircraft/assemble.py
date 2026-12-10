# -*- coding: utf-8 -*-
"""
Главный сборщик лёгкого одномоторного 2-местного учебного самолёта-высокоплана
(`generic_aircraft`, ливрея DriveSim Air, бортовой D-EDSM) с открытым без стёкол кокпитом,
тянущим 2-лопастным винтом Ø1.88 м, 4-цилиндровым оппозитным двигателем Flat-4 Boxer 160 hp
и 3-стоечным шасси.

Настраивает все 9 пользовательских параметров и драйверов на `Generic_Light_Aircraft_Root`:
- open_door_FL (0..1): открывание левой двери кабины пилотов на 78°;
- open_door_FR (0..1): открывание правой двери кабины пилотов на 78°;
- open_door_RL (0..1): выпуск закрылков (Flaps) на 30°;
- open_door_RR (0..1): дифференциальное отклонение элеронов (±18°), руля высоты (16°) и штурвалов;
- open_hood (0..1): подъём верхней створки капота двигателя Boxer на 55°;
- open_trunk (0..1): открывание боковой багажной дверцы сзади кабины на 92°;
- steer_angle_deg (-35..+35): поворот носовой олео-стойки + синхронное отклонение руля направления и педалей;
- wheel_spin_deg: синхронное вращение всех 3 авиационных колёс;
- engine_crank_deg: синхронное вращение 2-лопастного винта, кока, коленвала Boxer и шестерён магнето!

Экспортирует чистые игровые `.glb` и `.fbx` (БЕЗ студии!), затем встраивает студию 56x56 м
и сохраняет мастер-файл `Generic_Light_Aircraft.blend`.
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
from build_fuselage_doors import build_fuselage_and_doors
from build_wings_empennage import build_wings_and_empennage
from build_landing_gear import build_landing_gear
from build_engine_boxer import build_engine_and_prop_system
from build_cockpit_interior import build_cockpit_interior


def _add_driver(obj, prop_path, index, root_obj, custom_prop, expr):
    """Привязывает драйвер с одной переменной `val` к свойству объекта."""
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "val"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root_obj
    v.targets[0].data_path = f'["{custom_prop}"]'
    d.expression = expr


def _setup_drivers(root, body_pivots, wing_pivots, gear_pivots, cockpit_pivots, crank_piv):
    """Создаёт все 9 параметров на Generic_Light_Aircraft_Root и привязывает драйверы."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),
        "open_door_FR":     (0.0, 0.0, 1.0),
        "open_door_RL":     (0.0, 0.0, 1.0),
        "open_door_RR":     (0.0, 0.0, 1.0),
        "open_hood":        (0.0, 0.0, 1.0),
        "open_trunk":       (0.0, 0.0, 1.0),
        "steer_angle_deg":  (0.0, -S.NOSE_STEER_MAX, S.NOSE_STEER_MAX),
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. Двери кабины пилотов (FL / FR) на передних петлях
    _add_driver(body_pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL",
                f"-val * {math.radians(S.DOOR_OPEN_DEG):.6f}")
    _add_driver(body_pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR",
                f"val * {math.radians(S.DOOR_OPEN_DEG):.6f}")

    # 2. Подъём верхней створки капота двигателя на 55° (open_hood)
    _add_driver(body_pivots["Hood"], "rotation_euler", 0, root, "open_hood",
                f"val * {math.radians(S.HOOD_OPEN_DEG):.6f}")

    # 3. Открывание боковой багажной дверцы слева на 92° (open_trunk)
    _add_driver(body_pivots["Trunk"], "rotation_euler", 2, root, "open_trunk",
                f"-val * {math.radians(S.TRUNK_OPEN_DEG):.6f}")

    # 4. Выпуск обоих закрылков на 30° вниз (open_door_RL)
    _add_driver(wing_pivots["Flap_L"], "rotation_euler", 0, root, "open_door_RL",
                f"val * {math.radians(S.FLAP_MAX_DEG):.6f}")
    _add_driver(wing_pivots["Flap_R"], "rotation_euler", 0, root, "open_door_RL",
                f"val * {math.radians(S.FLAP_MAX_DEG):.6f}")

    # 5. Отклонение элеронов (±18°), руля высоты (+16° вверх) и поворот обоих штурвалов (open_door_RR)
    _add_driver(wing_pivots["Aileron_L"], "rotation_euler", 0, root, "open_door_RR",
                f"-val * {math.radians(S.AILERON_MAX_DEG):.6f}")
    _add_driver(wing_pivots["Aileron_R"], "rotation_euler", 0, root, "open_door_RR",
                f"val * {math.radians(S.AILERON_MAX_DEG):.6f}")
    _add_driver(wing_pivots["Elevator"],  "rotation_euler", 0, root, "open_door_RR",
                f"-val * {math.radians(S.ELEV_MAX_DEG):.6f}")
    _add_driver(cockpit_pivots["Yoke_L"], "rotation_euler", 1, root, "open_door_RR",
                f"-val * {math.radians(32.0):.6f}")
    _add_driver(cockpit_pivots["Yoke_R"], "rotation_euler", 1, root, "open_door_RR",
                f"-val * {math.radians(32.0):.6f}")

    # 6. Поворот носовой олео-стойки + синхронное отклонение руля направления и педалей (steer_angle_deg)
    _add_driver(gear_pivots["NoseGear_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wing_pivots["Rudder"],         "rotation_euler", 2, root, "steer_angle_deg", "-radians(val) * 0.68")
    _add_driver(cockpit_pivots["Rudder_LeftPedals"],  "rotation_euler", 0, root, "steer_angle_deg", "-radians(val) * 0.45")
    _add_driver(cockpit_pivots["Rudder_RightPedals"], "rotation_euler", 0, root, "steer_angle_deg", "radians(val) * 0.45")

    # 7. Синхронное вращение всех 3 колёс (учёт диаметров Ø0.42 м и Ø0.36 м!)
    _add_driver(gear_pivots["Wheel_ML_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")
    _add_driver(gear_pivots["Wheel_MR_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")
    ratio_nose = S.MAIN_TIRE_R / S.NOSE_TIRE_R  # 0.210 / 0.180 = 1.16667
    _add_driver(gear_pivots["Wheel_Nose_Spin"], "rotation_euler", 0, root, "wheel_spin_deg",
                f"-radians(val) * {ratio_nose:.5f}")

    # 8. Вращение 2-лопастного винта, полированного кока, коленвала Boxer и шестерён (engine_crank_deg)
    _add_driver(crank_piv, "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")


def _convert_font_objects_to_mesh():
    """Конвертирует 3D-тексты (если есть) в Mesh для чистого экспорта glTF/FBX."""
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
    """Экспортирует чистую модель самолёта (БЕЗ студии!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "Generic_Light_Aircraft.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "Generic_Light_Aircraft.fbx")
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
    """Встраивает авиационную студию 56x56 м, свет и 5 камер под размах крыла 10.60 м!"""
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
    ramp.color_ramp.elements[0].color = (0.14, 0.17, 0.22, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.42, 0.48, 0.56, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.72, 0.78, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    # Студийный пол 56x56 м (строго по ТЗ под размах крыла 10.60 м!)
    bpy.ops.mesh.primitive_plane_add(size=56.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.22, 1.0)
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

    add_area("Studio_Overhead",   (  0.0,   0.0, 12.0), (0.0,  0.0, 1.4), 3200, 14.0, 10.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-11.0,  11.5,  6.5), (0.0,  0.4, 1.4), 4200,  9.0,  6.0, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 11.5,  10.0,  6.0), (0.0,  0.2, 1.4), 2600,  9.0,  6.0, (0.90, 0.95, 1.00))
    add_area("Studio_RimRear",    ( 10.5, -11.5,  6.5), (0.0, -0.5, 1.4), 3600,  9.0,  6.0, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-10.5, -10.5,  5.8), (0.0, -0.5, 1.3), 2400,  8.5,  5.5, (0.95, 0.97, 1.00))
    add_area("Studio_Under",      (  0.0,   0.0, -6.5), (0.0,  0.0, 1.2), 3800, 12.0,  9.0, (0.97, 0.99, 1.00), hidden=True)

    cams = [
        ("Cam_Hero_Front34", (-8.8,  10.4, 3.0), (0.0,  0.35, 1.35), 38.0),
        ("Cam_Rear34",       ( 8.8, -10.4, 3.1), (0.0, -0.35, 1.35), 38.0),
        ("Cam_Side_Profile", (-16.0,  0.0, 1.4), (0.0,  0.00, 1.35), 50.0),
        ("Cam_EngineBay",    (-1.45, 3.75, 1.75), (0.0, 3.05, 1.22), 34.0),
        ("Cam_Cockpit",      (-0.04, 1.38, 1.41), (0.0, 2.10, 1.20), 21.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.03
        cd.clip_end = 250.0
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

    col_root = get_or_create_collection("Generic_Light_Aircraft")
    root = make_empty("Generic_Light_Aircraft_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.16)

    body_pivots    = build_fuselage_and_doors(root)
    wing_pivots    = build_wings_and_empennage(root)
    gear_pivots    = build_landing_gear(root)
    crank_piv      = build_engine_and_prop_system(root)
    cockpit_pivots = build_cockpit_interior(root)

    _setup_drivers(root, body_pivots, wing_pivots, gear_pivots, cockpit_pivots, crank_piv)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[GENERIC LIGHT AIRCRAFT D-EDSM] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
