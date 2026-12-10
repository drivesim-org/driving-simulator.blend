# -*- coding: utf-8 -*-
"""
Главный сборщик 3-осного вездеходного телескопического автокрана 6×6 (50 т,
All-Terrain Mobile Crane `generic_mobile_crane`) в нейтральном фирменном окрасе
DriveSim Heavy (чистый белый + кобальтово-синий + графитово-серый + красно-белая штриховка).

Настраивает все драйверы на `Generic_Mobile_Crane_Root`:
- open_door_FL / open_door_FR (распашные двери нижней кабины водителя + сдвижная дверь верхней кабины);
- open_door_RL / open_door_RR (выдвижение в стороны всех 4 балок аутригеров + опускание гидроопор до Z=0!);
- open_hood (открытие 2-створчатого капота моторного отсека над дизелем 10.5L + поворот башни на +35°!);
- open_trunk (подъём телескопической стрелы на +48° + выдвижение 2-й и 3-й секций + гидроцилиндр + крюкоблок!);
- steer_angle_deg (подруливание 1-й и 3-й осей в противофазе + вращение грузового руля!);
- wheel_spin_deg (синхронное вращение всех 6 вездеходных колёс 16.00 R25);
- engine_crank_deg (коленвал и маховик 6-цил. рядного дизеля 10.5L).

Экспортирует чистые игровые `.glb` и `.fbx` (БЕЗ студии!), затем добавляет студию 70×70 м
и сохраняет мастер-файл `Generic_Mobile_Crane_50t.blend`.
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
from build_chassis_suspension import build_chassis_and_suspension
from build_wheels_brakes import build_wheels_and_brakes
from build_carrier_cab import build_carrier_cab_and_interior
from build_crane_superstructure import build_crane_superstructure
from build_engine_internals import build_engine_internals
from build_engine_bay import build_engine_bay
from build_drivetrain_gearbox import build_drivetrain_and_gearbox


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


def _setup_drivers(root, outrig_pivots, wheel_pivots, cab_door_pivots, sw_piv, boom_pivots, hood_pivots, crank_piv):
    """Настраивает пользовательские параметры на Generic_Mobile_Crane_Root и все драйверы."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),    # левая дверь нижней кабины + сдвижная дверь верхней кабины!
        "open_door_FR":     (0.0, 0.0, 1.0),    # правая дверь нижней кабины
        "open_door_RL":     (0.0, 0.0, 1.0),    # левые аутригеры (выдвижение балок + опускание гидроопор до Z=0)
        "open_door_RR":     (0.0, 0.0, 1.0),    # правые аутригеры (выдвижение балок + опускание гидроопор до Z=0)
        "open_hood":        (0.0, 0.0, 1.0),    # 2-створчатый капот дизеля 10.5L + поворот башни на +35°!
        "open_trunk":       (0.0, 0.0, 1.0),    # подъём стрелы на +48° + 2 телескопические секции + крюкоблок!
        "steer_angle_deg":  (0.0, -32.0, 32.0), # подруливание 1-й (+100%) и 3-й (-65%) осей + руль!
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. Двери нижней кабины водителя (передние петли на стойках A -> наружу на 70°!) + сдвижная дверь верхней кабины
    _add_driver(cab_door_pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL", "-val * 1.22")
    _add_driver(cab_door_pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR", "val * 1.22")
    udoor = boom_pivots["UpperCab_Door"]
    udoor_y0 = udoor.location.y
    _add_driver(udoor, "location", 1, root, "open_door_FL", f"{udoor_y0:.5f} - val * 0.680")

    # 2. 4 выносных гидравлических аутригера (open_door_RL = левые FL/RL, open_door_RR = правые FR/RR)
    for tag, prop_name, sign_x in (
        ("FL", "open_door_RL", -1.0),
        ("RL", "open_door_RL", -1.0),
        ("FR", "open_door_RR", +1.0),
        ("RR", "open_door_RR", +1.0),
    ):
        ext_p = outrig_pivots[f"Outrig_{tag}_Ext"]
        jack_p = outrig_pivots[f"Outrig_{tag}_Jack"]
        x0 = ext_p.location.x
        _add_driver(ext_p, "location", 0, root, prop_name,
                    f"{x0:.5f} + ({sign_x:+.1f}) * val * {S.OUTRIG_EXTEND_X:.4f}")
        _add_driver(jack_p, "location", 2, root, prop_name,
                    f"-val * {S.OUTRIG_JACK_DROP_Z:.4f}")

    # 3. Открытие 2-створчатого капота моторного отсека на 88° + поворот крановой башни на +35° (open_hood!)
    _add_driver(hood_pivots["Hood_L"], "rotation_euler", 1, root, "open_hood", "-val * 1.54")
    _add_driver(hood_pivots["Hood_R"], "rotation_euler", 1, root, "open_hood", "val * 1.54")
    slew_rad = math.radians(S.TURRET_SLEW_DEG)
    _add_driver(boom_pivots["Turret_Slew"], "rotation_euler", 2, root, "open_hood", f"val * {slew_rad:.6f}")

    # 4. Подъём телескопической стрелы на +48°, выдвижение 2 секций, точный гидроцилиндр и полиспаст крюка (open_trunk!)
    boom_rad = math.radians(S.BOOM_MAX_ANGLE_DEG)
    _add_driver(boom_pivots["Boom_Root"], "rotation_euler", 0, root, "open_trunk", f"val * {boom_rad:.6f}")
    _add_driver(boom_pivots["Boom_Sec2"], "location", 1, root, "open_trunk", f"val * {S.BOOM_EXTEND_SEC2:.4f}")
    _add_driver(boom_pivots["Boom_Sec3"], "location", 1, root, "open_trunk", f"val * {S.BOOM_EXTEND_SEC3:.4f}")

    # Математически точная кинематика наклонного гидроцилиндра подъёма стрелы (0°..48° без зазоров!)
    bp_y, bp_z = S.BOOM_PIVOT_LOC[1], S.BOOM_PIVOT_LOC[2]
    lb_y, lb_z = S.LUFF_BOT_LOC[1],   S.LUFF_BOT_LOC[2]
    lt_y, lt_z = S.LUFF_TOP0_LOC[1],  S.LUFF_TOP0_LOC[2]
    dy0 = lt_y - bp_y
    dz0 = lt_z - bp_z
    th_e = f"(val * {boom_rad:.6f})"
    vy_e = f"({bp_y - lb_y:.5f} + {dy0:.5f}*cos({th_e}) - ({dz0:.5f})*sin({th_e}))"
    vz_e = f"({bp_z - lb_z:.5f} + {dy0:.5f}*sin({th_e}) + ({dz0:.5f})*cos({th_e}))"
    _add_driver(boom_pivots["Luff_Cyl"], "rotation_euler", 0, root, "open_trunk", f"-atan2({vy_e}, {vz_e})")
    _add_driver(boom_pivots["Luff_Rod"], "location", 2, root, "open_trunk", f"sqrt(({vy_e})**2 + ({vz_e})**2)")

    # Вертикальный подвес 4-кратного полиспаста и опускание тяжёлого крюкоблока 50 т
    _add_driver(boom_pivots["Hook_Hang"], "rotation_euler", 0, root, "open_trunk", f"-val * {boom_rad:.6f}")
    rope_len_e = f"({S.ROPE_LEN_STOWED:.4f} + val * {S.ROPE_DROP_WORK:.4f})"
    for robj in boom_pivots["Hook_Ropes"]:
        _add_driver(robj, "scale", 2, root, "open_trunk", rope_len_e)
    _add_driver(boom_pivots["Hook_Block"], "location", 2, root, "open_trunk", f"-({rope_len_e})")

    # 5. Подруливание 1-й (+100%) и 3-й (-65%) осей + вращение грузового руля в нижней кабине
    for wtag in ("Wheel_Ax1_L_Steer", "Wheel_Ax1_R_Steer"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    for wtag in ("Wheel_Ax3_L_Steer", "Wheel_Ax3_R_Steer"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 2, root, "steer_angle_deg", "-0.65 * radians(val)")
    _add_driver(sw_piv, "rotation_euler", 1, root, "steer_angle_deg", "radians(val) * 16.0")

    # 6. Вращение всех 6 вездеходных колёс 16.00 R25
    for ax_i in (1, 2, 3):
        for sname in ("L", "R"):
            _add_driver(wheel_pivots[f"Wheel_Ax{ax_i}_{sname}_Spin"], "rotation_euler", 0,
                        root, "wheel_spin_deg", "-radians(val)")

    # 7. Вращение коленвала и маховика 6-цил. дизеля 10.5L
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
    """Экспортирует чистую модель 3-осного автокрана (БЕЗ студии и камер!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "Generic_Mobile_Crane_50t.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "Generic_Mobile_Crane_50t.fbx")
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
    """Встраивает студию (пол 70×70 м!), мягкий студийный свет и 5 камер под 11.1-метровый автокран."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.50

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
    ramp.color_ramp.elements[1].color = (0.48, 0.53, 0.60, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.76, 0.80, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.92
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.17, 0.19, 0.22, 1.0)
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

    # Широкие студийные софтбоксы, покрывающие весь 11.1-метровый кран и поднятую стрелу до 11 м!
    add_area("Studio_Overhead",   ( 0.0,  0.0, 14.5), (0.0,  0.0, 2.2), 1450, 9.0, 16.0, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-10.5, 10.5, 6.4), (0.0,  0.4, 2.0), 1350, 7.5,  6.5, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 10.5,  9.5, 5.8), (0.0,  0.2, 2.0),  920, 7.0,  5.5, (0.92, 0.96, 1.00))
    add_area("Studio_RimRear",    (  9.5,-11.5, 6.4), (0.0, -0.8, 2.0), 1150, 7.5,  5.5, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  ( -9.5,-10.5, 5.6), (0.0, -0.8, 1.8),  860, 7.0,  5.0, (0.96, 0.98, 1.00))
    add_area("Studio_UnderF",     (  0.0,  1.8, -3.5), (0.0,  1.8, 0.7), 680, 5.0,  6.5, (0.96, 0.98, 1.0), hidden=True)
    add_area("Studio_UnderR",     (  0.0, -2.8, -3.5), (0.0, -2.8, 0.7), 680, 5.0,  6.5, (0.96, 0.98, 1.0), hidden=True)

    cams = [
        ("Cam_Hero_Front34", (-10.60, 10.20, 3.85), (0.0,  0.00, 1.90), 38.0),
        ("Cam_Rear34",       ( 10.80,-10.60, 3.95), (0.0, -0.20, 1.95), 38.0),
        ("Cam_Side_Profile", (-17.50,  0.00, 1.85), (0.0,  0.00, 1.85), 50.0),
        ("Cam_UpperCab",     ( -2.80, -0.80, 2.95), (-0.85,-1.55, 2.75), 30.0),
        ("Cam_Cockpit",      ( -0.20,  2.15, 2.05), (-0.30, 3.35, 1.82), 24.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 260.0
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

    col_root = get_or_create_collection("Generic_Mobile_Crane_50t")
    root = make_empty("Generic_Mobile_Crane_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.14)

    outrig_pivots         = build_chassis_and_suspension(root)
    wheel_pivots          = build_wheels_and_brakes(root)
    cab_door_pivots, sw_p = build_carrier_cab_and_interior(root)
    boom_pivots           = build_crane_superstructure(root)
    eng_root, crank_piv   = build_engine_internals(root)
    hood_pivots           = build_engine_bay(root, eng_root)
    build_drivetrain_and_gearbox(root, eng_root, crank_piv)

    _setup_drivers(root, outrig_pivots, wheel_pivots, cab_door_pivots, sw_p, boom_pivots, hood_pivots, crank_piv)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[GENERIC MOBILE CRANE 50t] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
