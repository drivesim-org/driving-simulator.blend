# -*- coding: utf-8 -*-
"""
Главный сборщик 3-секционного 6-осного сочленённого низкопольного трамвая
DUEWAG NGT 6C (1996, 28.75 м, колея 1435 мм, 70% низкий пол) ·
2 моторные тележки + средняя безбалочная тележка EEF · IGBT-инвертор 600V DC -> 3~ AC ·
нейтральная собственная ливрея DriveSim Transit (бортовой номер 451).

Настраивает риг и драйверы на DUEWAG_NGT6C_Root:
- open_door_FL: правые прислонно-сдвижные двери секций A–B (D1, D2, D3);
- open_door_FR: правая прислонно-сдвижная дверь секции C (D4);
- open_door_RL: левые прислонно-сдвижные двери секций A–B (D1, D2, D3);
- open_door_RR: левая прислонно-сдвижная дверь секции C (D4);
- open_hood:    подъём высоковольтного полупантографа на крыше секции A (до Z ≈ 4.90 м!);
- open_trunk:   открытие крышного сервисного люка IGBT-контейнера в секции B;
- steer_angle_deg:  встречный поворот моторных тележек A и C на кривой пути;
- wheel_spin_deg:   синхронное вращение всех 12 стальных колёс на 3 тележках;
- engine_crank_deg: вращение ротора и вентилятора 3-фазного асинхронного тягового двигателя!

Конвертирует 3D-шильдики FONT в Mesh, экспортирует чистые игровые .glb и .fbx (БЕЗ студии!),
встраивает масштабную трамвайную студию (пол 130×130 м!) и сохраняет DUEWAG_NGT6C_1996_Tram.blend.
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
from build_bogies_underbody import build_bogies_and_underbody
from build_traction_motor_gearbox import build_traction_motor_and_gearbox
from build_roof_power_bay import build_roof_power_equipment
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


def _setup_drivers(root, body_pivots, panto_pivots, bogie_pivots, rotor_piv):
    """Настраивает пользовательские параметры на DUEWAG_NGT6C_Root и драйверы всех подвижных узлов."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),     # Правые двери секций A–B (D1, D2, D3)
        "open_door_FR":     (0.0, 0.0, 1.0),     # Правая дверь секции C (D4)
        "open_door_RL":     (0.0, 0.0, 1.0),     # Левые двери секций A–B (D1, D2, D3)
        "open_door_RR":     (0.0, 0.0, 1.0),     # Левая дверь секции C (D4)
        "open_hood":        (0.0, 0.0, 1.0),     # Подъём высоковольтного полупантографа!
        "open_trunk":       (0.0, 0.0, 1.0),     # Крышный сервисный люк IGBT-контейнера
        "steer_angle_deg":  (0.0, -25.0, 25.0),  # Поворот тележек на кривой
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. Прислонно-сдвижные двери (Außenschwenkschiebetüren): выход наружу +0.095 м по X и сдвиг ±0.56 м по Y!
    for pkey, (piv, sx, dir_y) in body_pivots["doors"].items():
        # pkey = "Door_{R/L}_{D1..D4}_{F/R}"
        parts = pkey.split("_")
        side_lbl, dtag = parts[1], parts[2]
        if side_lbl == "R":
            prop_name = "open_door_FL" if dtag in ("D1", "D2", "D3") else "open_door_FR"
        else:
            prop_name = "open_door_RL" if dtag in ("D1", "D2", "D3") else "open_door_RR"

        x0 = piv.location.x
        y0 = piv.location.y
        # Плавный быстрый выход наружу в начале хода (min(1, val*2.5)) + линейный сдвиг вдоль борта!
        _add_driver(piv, "location", 0, root, prop_name, f"{x0:.5f} + ({sx:+.1f}) * 0.095 * min(1.0, val * 2.5)")
        _add_driver(piv, "location", 1, root, prop_name, f"{y0:.5f} + ({dir_y:+.1f}) * 0.560 * val")

    # 2. Кинематический полупантограф (open_hood: 0 -> сложен, 1 -> поднят до ~4.90 м, лыжа строго горизонтальна!)
    _add_driver(panto_pivots["lower"], "rotation_euler", 0, root, "open_hood", "-val * 0.48")
    _add_driver(panto_pivots["upper"], "rotation_euler", 0, root, "open_hood", "val * 0.96")
    _add_driver(panto_pivots["head"],  "rotation_euler", 0, root, "open_hood", "-val * 0.48")

    # 3. Крышный откидной сервисный люк IGBT-контейнера (open_trunk: открывается на ~81° вокруг левой петли Y!)
    _add_driver(body_pivots["igbt_hatch"], "rotation_euler", 1, root, "open_trunk", "-val * 1.42")

    # 4. Поворот тележек A и C на кривой рельсового пути (steer_angle_deg)
    _add_driver(bogie_pivots["bogie_A"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val) * 0.30")
    _add_driver(bogie_pivots["bogie_C"], "rotation_euler", 2, root, "steer_angle_deg", "-radians(val) * 0.30")

    # 5. Синхронное вращение всех 12 стальных трамвайных колёс (оси A/C + 4 независимых колеса EEF B!)
    for spiv in bogie_pivots["wheel_spins"]:
        _add_driver(spiv, "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")

    # 6. Вращение короткозамкнутого ротора и вентилятора 3-фазного тягового электродвигателя (ось Y!)
    _add_driver(rotor_piv, "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")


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
    """Экспортирует чистую модель 28.75-метрового трамвая DUEWAG NGT 6C (БЕЗ студии!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "DUEWAG_NGT6C_1996_Tram.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "DUEWAG_NGT6C_1996_Tram.fbx")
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
    """Встраивает масштабную трамвайную студию (пол 130×130 м!) и 5 камер под габариты 28.75 × 2.30 × 3.30 м."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.45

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
    ramp.color_ramp.elements[1].color = (0.50, 0.54, 0.60, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.78, 0.82, 0.88, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.88
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    # Огромный студийный пол 130×130 м (требование ТЗ под 28.75-метровый 3-секционный трамвай!)
    bpy.ops.mesh.primitive_plane_add(size=130.0, location=(0.0, 0.0, -0.002))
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

    # Масштабное равномерное освещение для 28.75-метрового трамвая!
    add_area("Studio_Overhead",   (  0.0,   0.0, 14.0), (0.0,   0.0, 1.8), 4200, 10.0, 34.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-16.0,  18.0,  7.5), (0.0,   4.0, 1.8), 4800, 12.0,  7.0, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 16.0,  16.0,  7.0), (0.0,   4.0, 1.8), 3600, 12.0,  7.0, (0.93, 0.97, 1.00))
    add_area("Studio_RimRearR",   ( 16.0, -18.0,  7.5), (0.0,  -4.0, 1.8), 4400, 12.0,  7.0, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-16.0, -16.0,  7.0), (0.0,  -4.0, 1.8), 3400, 12.0,  7.0, (0.96, 0.98, 1.00))
    add_area("Studio_UnderA",     (  0.0,  10.0, -4.5), (0.0,  10.0, 0.3), 2400,  5.5,  9.0, (0.96, 0.98, 1.00), hidden=True)
    add_area("Studio_UnderB",     (  0.0,   0.0, -4.5), (0.0,   0.0, 0.3), 2400,  5.5,  9.0, (0.96, 0.98, 1.00), hidden=True)
    add_area("Studio_UnderC",     (  0.0, -10.0, -4.5), (0.0, -10.0, 0.3), 2400,  5.5,  9.0, (0.96, 0.98, 1.00), hidden=True)

    # 5 встроенных камер под 28.75-метровый трамвай!
    cams = [
        ("Cam_Hero_Front34", (-16.5,  23.5, 4.20), (0.0,   1.20, 1.85), 38.0),
        ("Cam_Rear34",       ( 16.5, -23.5, 4.20), (0.0,  -1.20, 1.85), 38.0),
        ("Cam_Side_Profile", (-32.0,   0.0, 2.00), (0.0,   0.00, 2.00), 50.0),
        ("Cam_Roof_IGBT",    (  2.6,   2.2, 5.20), (0.0,  -0.10, 3.18), 34.0),
        ("Cam_Cockpit_A",    ( -0.18, 12.82, 1.72), (0.02, 13.78, 1.24), 22.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 350.0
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

    col_root = get_or_create_collection("DUEWAG_NGT6C_1996_Tram")
    root = make_empty("DUEWAG_NGT6C_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.15)

    body_pivots = build_body_and_closures(root)
    panto_pivots = build_exterior_details(root)
    bogie_pivots = build_bogies_and_underbody(root)
    motor_root, rotor_piv, gbx_root = build_traction_motor_and_gearbox(bogie_pivots["bogie_A"])
    build_roof_power_equipment(root)
    build_interior(root)

    _setup_drivers(root, body_pivots, panto_pivots, bogie_pivots, rotor_piv)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[DUEWAG NGT 6C 1996] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
