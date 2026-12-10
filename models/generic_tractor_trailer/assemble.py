# -*- coding: utf-8 -*-
"""
Главный сборщик классического европейского сельскохозяйственного трактора 4WD (110 л.с.)
с двухосным самосвальным прицепом на поворотном круге (`generic_tractor_trailer`)
в нейтральном фирменном окрасе DriveSim Agri (классический тракторный красный + чугун + серебристые диски).

Настраивает все драйверы на `Generic_Tractor_Trailer_Root`:
- open_door_FL, open_door_FR (распашные двери кабины ROPS на 70°);
- open_door_RL, open_door_RR (маятниковые боковые борта самосвального прицепа на 26°);
- open_hood (подъём цельного капота трактора над 4-цил. дизелем 4.5L на 56°);
- open_trunk (опрокидывание кузова самосвального прицепа на 38° + живой 4-ступенчатый гидроцилиндр + задний борт!);
- steer_angle_deg (передние колёса 4WD + поворотные крылья + тракторный руль с шаром-крутилкой);
- wheel_spin_deg (синхронное вращение всех 8 колёс с учётом радиусов Ø1.62 / Ø1.16 / Ø0.94 м!);
- engine_crank_deg (коленвал и маховик продольного 4-цил. дизеля 4.5L).
Экспортирует чистые игровые `.glb` и `.fbx` (БЕЗ студии!), затем добавляет студию 56x56 м
и сохраняет мастер-файл `Generic_Tractor_Trailer.blend`.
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
from build_trailer import build_trailer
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


def _setup_drivers(root, body_pivots, trailer_pivots, wheel_pivots, sw_piv, crank_piv):
    """Настраивает пользовательские параметры на Generic_Tractor_Trailer_Root и все драйверы."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),
        "open_door_FR":     (0.0, 0.0, 1.0),
        "open_door_RL":     (0.0, 0.0, 1.0),    # левый маятниковый борт прицепа
        "open_door_RR":     (0.0, 0.0, 1.0),    # правый маятниковый борт прицепа
        "open_hood":        (0.0, 0.0, 1.0),    # подъём капота над 4-цил. дизелем 4.5L
        "open_trunk":       (0.0, 0.0, 1.0),    # опрокидывание кузова прицепа на 38° + задний борт + гидроцилиндр!
        "steer_angle_deg":  (0.0, -35.0, 35.0),
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. Двери кабины ROPS (петли на средних стойках B -> открываются наружу на 58° без касания заднего крыла!)
    _add_driver(body_pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL", "val * 1.01")
    _add_driver(body_pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR", "-val * 1.01")

    # 2. Подъём капота трактора вверх на 56°
    _add_driver(body_pivots["Hood"], "rotation_euler", 0, root, "open_hood", "val * 0.98")

    # 3. Маятниковые боковые борта самосвального прицепа (на верхних петлях, +26° наружу!)
    _add_driver(trailer_pivots["Door_RL"], "rotation_euler", 1, root, "open_door_RL", "val * 0.45")
    _add_driver(trailer_pivots["Door_RR"], "rotation_euler", 1, root, "open_door_RR", "-val * 0.45")

    # 4. Опрокидывание кузова прицепа на 38° + открытие заднего борта + 4-ступенчатый гидроцилиндр!
    tip_rad = math.radians(S.TIP_ANGLE_DEG)  # 0.663225 рад (38°)
    _add_driver(trailer_pivots["Trailer_Bed"],      "rotation_euler", 0, root, "open_trunk", f"val * {tip_rad:.6f}")
    _add_driver(trailer_pivots["Trailer_Tailgate"], "rotation_euler", 0, root, "open_trunk", "-val * 0.7854")

    # Точная кинематика карданного наклона и 4 ступеней выдвижения гидроцилиндра опрокидывания!
    dy_expr = f"(2.00*(1.0 - cos(val*{tip_rad:.6f})) + 0.02*sin(val*{tip_rad:.6f}))"
    dz_expr = f"(0.34 + 2.00*sin(val*{tip_rad:.6f}) + 0.02*cos(val*{tip_rad:.6f}))"
    _add_driver(trailer_pivots["Trailer_TipCyl"], "rotation_euler", 0, root, "open_trunk",
                f"atan2({dy_expr}, {dz_expr})")
    len_expr = f"max(0.0, sqrt(({dy_expr})**2 + ({dz_expr})**2) - 0.36)"
    for si, spiv in enumerate(trailer_pivots["Trailer_TipStages"]):
        frac = (si + 1) / 4.0
        _add_driver(spiv, "location", 2, root, "open_trunk", f"({len_expr}) * {frac:.4f}")

    # 5. Поворот передних колёс 4WD (вместе с поворотными крыльями!) и тракторного руля с шаром-крутилкой
    _add_driver(wheel_pivots["Wheel_TR_FL_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_TR_FR_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(sw_piv, "rotation_euler", 1, root, "steer_angle_deg", "radians(val) * 14.0")

    # 6. Вращение всех 8 колёс с физически верным передаточным соотношением радиусов!
    for wtag in ("Wheel_TR_RL_Spin", "Wheel_TR_RR_Spin"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")
    ratio_f = S.TR_R_TIRE_R / S.TR_F_TIRE_R
    for wtag in ("Wheel_TR_FL_Spin", "Wheel_TR_FR_Spin"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 0, root, "wheel_spin_deg", f"-radians(val) * {ratio_f:.5f}")
    ratio_trl = S.TR_R_TIRE_R / S.TRL_TIRE_R
    for wtag in ("Wheel_TRL_FL_Spin", "Wheel_TRL_FR_Spin", "Wheel_TRL_RL_Spin", "Wheel_TRL_RR_Spin"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 0, root, "wheel_spin_deg", f"-radians(val) * {ratio_trl:.5f}")

    # 7. Вращение продольного коленвала и маховика 4-цил. дизеля 4.5L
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
    """Экспортирует чистую модель трактора с прицепом (БЕЗ студии и камер!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "Generic_Tractor_Trailer.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "Generic_Tractor_Trailer.fbx")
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
    """Встраивает студию (пол 56x56 м), мягкий студийный свет и 5 камер под весь автопоезд длиной 9.84 м!"""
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
    bg.inputs["Strength"].default_value = 0.90
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=56.0, location=(0.0, 0.0, -0.002))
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

    # Широкие студийные софтбоксы, покрывающие весь 9.84-метровый автопоезд!
    add_area("Studio_Overhead",   ( 0.0,  0.0, 9.2), (0.0,  0.0, 1.5), 780, 7.0, 13.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-8.2,  8.5, 4.8), (0.0,  0.6, 1.4), 980, 6.0,  5.0, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 8.4,  7.5, 4.4), (0.0,  0.4, 1.4), 640, 5.8,  4.4, (0.92, 0.96, 1.00))
    add_area("Studio_RimRear",    ( 7.6, -9.2, 4.8), (0.0, -0.8, 1.4), 840, 6.2,  4.4, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-7.6, -8.5, 4.2), (0.0, -0.8, 1.3), 620, 5.8,  4.0, (0.96, 0.98, 1.00))
    add_area("Studio_UnderF",     ( 0.0,  2.5, -2.8), (0.0,  2.5, 0.7), 560, 4.5, 5.5, (0.96, 0.98, 1.0), hidden=True)
    add_area("Studio_UnderR",     ( 0.0, -2.5, -2.8), (0.0, -2.5, 0.7), 560, 4.5, 5.5, (0.96, 0.98, 1.0), hidden=True)

    cams = [
        ("Cam_Hero_Front34", (-8.60,  8.40, 3.05), (0.0, -0.10, 1.38), 36.0),
        ("Cam_Rear34",       ( 8.60, -8.60, 3.05), (0.0,  0.10, 1.38), 36.0),
        ("Cam_Side_Profile", (-14.50, 0.00, 1.50), (0.0,  0.00, 1.50), 50.0),
        ("Cam_EngineBay",    (-1.65,  4.35, 1.85), (0.0,  3.75, 1.18), 34.0),
        ("Cam_Cockpit",      (-0.22,  1.60, 2.25), (0.0,  2.55, 1.92), 24.0),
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

    col_root = get_or_create_collection("Generic_Tractor_Trailer")
    root = make_empty("Generic_Tractor_Trailer_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.10)

    body_pivots    = build_body_and_closures(root)
    build_exterior_details(root, body_pivots)
    wheel_pivots   = build_wheels_and_brakes(root)
    build_chassis_and_suspension(root)
    trailer_pivots = build_trailer(root)
    eng_root, crank_piv = build_engine_internals(root)
    build_engine_bay(root, eng_root)
    build_drivetrain_and_gearbox(root, eng_root, crank_piv)
    sw_piv         = build_interior(root)

    _setup_drivers(root, body_pivots, trailer_pivots, wheel_pivots, sw_piv, crank_piv)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[GENERIC TRACTOR + TRAILER] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
