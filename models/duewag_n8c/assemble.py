# -*- coding: utf-8 -*-
"""
Главный сборщик 3-секционного 8-осного сочленённого высокопольного двустороннего трамвая
DUEWAG N8C (1986, 26.64 м, колея 1435 мм) в нейтральной собственной ливрее DriveSim Transit.

Собирает все модули, настраивает риг и драйверы на DUEWAG_N8C_Root:
- open_door_FL: правые двери секции A (A_R1, A_R2) + выдвижные подножки;
- open_door_FR: правые двери секции B (B_R1, B_R2) + выдвижные подножки;
- open_door_RL: левые двери секции A (A_L1, A_L2) + выдвижные подножки;
- open_door_RR: левые двери секции B (B_L1, B_L2) + выдвижные подножки;
- open_hood: параллелограммный подъём полупантографа (Einholmstromabnehmer) на крыше секции A;
- open_trunk: открытие крышки тиристорного блока Chopper на крыше и сервисного лючка B;
- steer_angle_deg: поворот 4 двухосных тележек вокруг шкворней;
- wheel_spin_deg: вращение всех 8 осей (16 стальных колёс с ребордами) и полых валов;
- engine_crank_deg: вращение роторов тяговых электродвигателей 600V DC и ведущих конических шестерён.

Конвертирует 3D-шильдики FONT в Mesh, экспортирует чистые игровые .glb и .fbx (БЕЗ студии!),
встраивает трамвайную студию 120×120 м с камерами под 26.64 м и сохраняет DUEWAG_N8C_1986_Tram.blend.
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
from build_roof_pantograph import build_roof_and_pantograph
from build_bogies_underbody import build_bogies_and_underbody
from build_traction_motor import build_traction_motors
from build_bogie_gearbox import build_bogie_gearboxes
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


def _setup_drivers(root, body_pivots, roof_pivots, bogie_data, motor_pivs, gbx_pivs):
    """Настраивает пользовательские параметры на DUEWAG_N8C_Root и драйверы всех узлов."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),     # Правые двери секции A + подножки
        "open_door_FR":     (0.0, 0.0, 1.0),     # Правые двери секции B + подножки
        "open_door_RL":     (0.0, 0.0, 1.0),     # Левые двери секции A + подножки
        "open_door_RR":     (0.0, 0.0, 1.0),     # Левые двери секции B + подножки
        "open_hood":        (0.0, 0.0, 1.0),     # Подъём полупантографа (Einholmstromabnehmer)!
        "open_trunk":       (0.0, 0.0, 1.0),     # Открытие инспекционной крышки Chopper и лючка B
        "steer_angle_deg":  (0.0, -15.0, 15.0),  # Поворот 4 тележек вокруг шкворней
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. Все 8 жёлтых складных дверей с реальным складыванием «книжкой» + выдвижные подножки
    door_prop_map = {
        "Door_A_R1": "open_door_FL",
        "Door_A_R2": "open_door_FL",
        "Door_B_R1": "open_door_FR",
        "Door_B_R2": "open_door_FR",
        "Door_A_L1": "open_door_RL",
        "Door_A_L2": "open_door_RL",
        "Door_B_L1": "open_door_RR",
        "Door_B_L2": "open_door_RR",
    }
    for dtag, dinfo in body_pivots["doors"].items():
        prop = door_prop_map[dtag]
        side = dinfo["side"]  # +1 right, -1 left
        for ptag, pobj in dinfo["pivots"]:
            if ptag == "F1":
                _add_driver(pobj, "rotation_euler", 2, root, prop, f"{side:+.1f} * 1.32 * val")
            elif ptag == "F2":
                _add_driver(pobj, "rotation_euler", 2, root, prop, f"{-side:+.1f} * 2.58 * val")
            elif ptag == "R1":
                _add_driver(pobj, "rotation_euler", 2, root, prop, f"{-side:+.1f} * 1.32 * val")
            elif ptag == "R2":
                _add_driver(pobj, "rotation_euler", 2, root, prop, f"{side:+.1f} * 2.58 * val")
        step_obj = dinfo["step"]
        x0 = step_obj.location.x
        _add_driver(step_obj, "location", 0, root, prop, f"{x0:.4f} + ({side:+.1f}) * 0.145 * val")

    # 2. Параллелограммный подъём полупантографа (open_hood: 0 -> сложен 3.80 м, 1 -> поднят 4.55 м!)
    p_low  = roof_pivots["panto"]["lower"]
    p_up   = roof_pivots["panto"]["upper"]
    p_head = roof_pivots["panto"]["head"]
    _add_driver(p_low,  "rotation_euler", 0, root, "open_hood", " 0.08 + 0.34 * val")
    _add_driver(p_up,   "rotation_euler", 0, root, "open_hood", "-2.0 * (0.08 + 0.34 * val)")
    _add_driver(p_head, "rotation_euler", 0, root, "open_hood", " 0.08 + 0.34 * val")

    # 3. Сервисная крышка тиристорного блока Chopper и лючок на маске B (open_trunk)
    _add_driver(roof_pivots["chopper_lid"],  "rotation_euler", 1, root, "open_trunk", "-1.40 * val")
    _add_driver(body_pivots["service_hatch"], "rotation_euler", 0, root, "open_trunk", "-1.15 * val")

    # 4. Поворот 4 двухосных тележек вокруг вертикальной оси Z (шкворня)
    _add_driver(bogie_data["bogies"]["Bogie_1"], "rotation_euler", 2, root, "steer_angle_deg", " radians(val) * 0.45")
    _add_driver(bogie_data["bogies"]["Bogie_2"], "rotation_euler", 2, root, "steer_angle_deg", " radians(val) * 0.18")
    _add_driver(bogie_data["bogies"]["Bogie_3"], "rotation_euler", 2, root, "steer_angle_deg", "-radians(val) * 0.18")
    _add_driver(bogie_data["bogies"]["Bogie_4"], "rotation_euler", 2, root, "steer_angle_deg", "-radians(val) * 0.45")

    # 5. Вращение всех 8 осей (16 колёс 1435 мм) и ведомых конических колёс на полых валах!
    for ax_piv in bogie_data["axles"]:
        _add_driver(ax_piv, "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")
    for cr_piv in gbx_pivs["crowns"]:
        _add_driver(cr_piv, "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")

    # 6. Вращение роторов обоих тяговых электродвигателей 600V DC и ведущих конических шестерён!
    _add_driver(motor_pivs["MotorA_Rotor"], "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")
    _add_driver(motor_pivs["MotorB_Rotor"], "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")
    for _, pin_piv in gbx_pivs["pinions"]:
        _add_driver(pin_piv, "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")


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
    """Экспортирует чистую модель трамвая DUEWAG N8C (БЕЗ студии и камер!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "DUEWAG_N8C_1986_Tram.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "DUEWAG_N8C_1986_Tram.fbx")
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
    """Встраивает трамвайную студию 120×120 м и 5 камер под габариты 26.64 × 2.30 × 4.35 м."""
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

    # Огромный студийный пол 120×120 м под 26.64-метровый 3-секционный трамвай!
    bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 0.0, -0.002))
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

    # Масштабное освещение для 26.64-метрового 3-секционного трамвая!
    add_area("Studio_Overhead",   (  0.0,   0.0, 14.5), (0.0,  0.0, 1.8), 3800, 10.0, 32.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontR",  ( 16.0,  18.0,  7.5), (0.0,  2.0, 1.8), 4200, 12.0,  6.5, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontL", (-16.0,  16.0,  7.0), (0.0,  2.0, 1.8), 3200, 12.0,  6.5, (0.93, 0.97, 1.00))
    add_area("Studio_RimRearL",   (-16.0, -18.0,  7.5), (0.0, -2.0, 1.8), 3600, 12.0,  6.5, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearR",  ( 16.0, -16.0,  7.0), (0.0, -2.0, 1.8), 2900, 12.0,  6.0, (0.96, 0.98, 1.00))

    cams = [
        ("Cam_Hero_Front34", ( 21.8,  25.8, 4.70), (0.0,  2.20, 1.85), 38.0),
        ("Cam_Rear34",       (-21.8, -25.8, 4.70), (0.0, -2.20, 1.85), 38.0),
        ("Cam_Side_Profile", ( 35.0,   0.0, 2.05), (0.0,  0.00, 2.05), 50.0),
        ("Cam_Roof_HV",      (  3.7,  12.6, 5.25), (0.0,  9.15, 3.55), 32.0),
        ("Cam_Cockpit",      (  0.02, 12.26, 2.04), (-0.08, 12.88, 1.50), 18.0),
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

    col_root = get_or_create_collection("DUEWAG_N8C_1986_Tram")
    root = make_empty("DUEWAG_N8C_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.20)

    body_pivots = build_body_and_closures(root)
    build_exterior_details(root)
    roof_pivots = build_roof_and_pantograph(root)
    bogie_data  = build_bogies_and_underbody(root)
    motor_pivs  = build_traction_motors(bogie_data["bogies"])
    gbx_pivs    = build_bogie_gearboxes(bogie_data["bogies"])
    build_interior(root)

    _setup_drivers(root, body_pivots, roof_pivots, bogie_data, motor_pivs, gbx_pivs)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[DUEWAG N8C 1986] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
