# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер всех 17 веб-ракурсов BMW 7 Series E38 (1998 Facelift) · 740i (V8 RWD)
в разрешении 1440x864 (и экспорт в JPEG quality=88 в docs/assets/bmw_e38/!):
  01_front34.jpg, 02_rear34.jpg, 03_side_ortho.jpg, 04_all_6_open.jpg,
  05_front_ortho.jpg, 06_rear_ortho.jpg, 07_headlight.jpg, 08_taillight.jpg,
  09_wheel_brake.jpg, 10_cockpit.jpg, 11_door_card.jpg, 12_seats_salon.jpg,
  13_trunk_open.jpg, 14_engine_bay.jpg, 15_engine_cutaway.jpg, 16_gearbox_cutaway.jpg,
  17_underbody.jpg.
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S

WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/bmw_e38"


def _setup_showcase_studio():
    col_old = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if col_old:
        for o in list(col_old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(col_old)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 864
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 88
    if hasattr(scene, "eevee"):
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
    scene.view_settings.exposure = -0.58

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    # Мягкий студийный градиент неба
    world = bpy.data.worlds.new("ShowcaseWorld")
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

    # Односторонний студийный пол
    bpy.ops.mesh.primitive_plane_add(size=44.0, location=(0.0, 0.0, -0.002))
    fl = bpy.context.active_object
    fl.name = "Showcase_Floor"
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    col_st.objects.link(fl)
    fm = bpy.data.materials.new("ShowcaseFloor_Mat")
    fm.use_backface_culling = True
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.12, 0.14, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.40
    fl.data.materials.append(fm)

    def add_area(name, loc, tgt, energy, sx, sy, col_rgb=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = col_rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        return lo

    add_area("SC_Overhead",  ( 0.0, -0.1, 4.8), (0.0, -0.1, 0.7), 620, 2.2, 6.2, (0.99, 0.995, 1.00))
    add_area("SC_KeyFrontL", (-4.4,  4.8, 3.4), (0.0,  0.0, 0.65), 980, 4.4, 2.2, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 4.6,  4.4, 3.4), (0.0,  0.0, 0.65), 860, 4.4, 2.2, (0.90, 0.95, 1.00))
    add_area("SC_RimRearR",  ( 3.8, -5.6, 3.6), (0.0, -0.2, 0.65), 940, 4.6, 2.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-3.8, -5.6, 3.6), (0.0, -0.2, 0.65), 820, 4.4, 2.0, (0.95, 0.97, 1.00))

    # Мягкая точечная подсветка салона
    pt_d = bpy.data.lights.new("SC_InteriorPt", type="POINT")
    pt_d.energy = 55
    pt_d.color = (1.00, 0.94, 0.84)
    pt_o = bpy.data.objects.new("SC_InteriorPt", pt_d)
    pt_o.location = (0.0, -0.12, 1.22)
    col_st.objects.link(pt_o)

    ul1 = add_area("SC_UnderF", (0.0,  1.2, -1.8), (0.0,  1.2, 0.3), 680, 3.0, 3.2)
    ul2 = add_area("SC_UnderR", (0.0, -1.4, -1.8), (0.0, -1.4, 0.3), 680, 3.0, 3.2)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.02
    cd.clip_end = 150.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"]    = float(hood)
    root["open_trunk"]   = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _reset_visibility():
    for col in bpy.data.collections:
        col.hide_render = False
    for o in bpy.data.objects:
        if not o.name.startswith("SC_Under"):
            o.hide_render = False


def _hide_collections(col_names, hide=True):
    for cn in col_names:
        c = bpy.data.collections.get(cn)
        if c:
            c.hide_render = hide


def _hide_by_prefixes(prefixes, hide=True):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes):
            o.hide_render = hide


def main():
    os.makedirs(WEB_ASSETS_DIR, exist_ok=True)
    only = set()
    if "--" in sys.argv:
        only = set(sys.argv[sys.argv.index("--") + 1:])

    def want(k):
        return (not only) or (k in only)

    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    root = bpy.data.objects["BMW_E38_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=46.0, ortho=False, ortho_scale=5.0, roll_up="Y"):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", roll_up).to_euler()
        bpy.context.view_layer.update()
        out_path = os.path.join(WEB_ASSETS_DIR, fname)
        bpy.context.scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[render] Saved {fname} ({os.path.getsize(out_path)//1024} KB)")

    # 01. Экстерьер перед 3/4 (геройский кадр!)
    if want("01"):
        _reset_visibility()
        _set_pose(root, steer=-15.0)
        snap("01_front34.jpg", (-4.45, 5.10, 1.48), (0.0, -0.14, 0.68), lens=48.0)

    # 02. Экстерьер зад 3/4
    if want("02"):
        _reset_visibility()
        _set_pose(root)
        snap("02_rear34.jpg", (4.45, -5.25, 1.50), (0.0, -0.22, 0.68), lens=48.0)

    # 03. Чистый вид сбоку (ортография)
    if want("03"):
        _reset_visibility()
        _set_pose(root)
        snap("03_side_ortho.jpg", (-7.20, -0.17, 0.78), (0.0, -0.17, 0.78), ortho=True, ortho_scale=5.48)

    # 04. Все 6 открываемых панелей открыты!
    if want("04"):
        _reset_visibility()
        _set_pose(root, fl=0.92, fr=0.92, rl=0.90, rr=0.90, hood=0.95, trunk=0.95, steer=-10.0)
        snap("04_all_6_open.jpg", (-4.85, 4.75, 2.28), (0.0, -0.18, 0.76), lens=42.0)

    # 05. Фронтальная ортография (широкие ноздри, ступенчатые фары 1998, M E3 898, BMW, DriveSim.org, Driving School)
    if want("05"):
        _reset_visibility()
        _set_pose(root)
        snap("05_front_ortho.jpg", (0.0, 6.20, 0.82), (0.0, 2.20, 0.80), ortho=True, ortho_scale=2.76)

    # 06. Задняя ортография (хрустальные L-фонари, хром-планка, BMW, 740i, M E3 898, DriveSim.org)
    if want("06"):
        _reset_visibility()
        _set_pose(root)
        snap("06_rear_ortho.jpg", (0.0, -6.50, 0.84), (0.0, -2.50, 0.82), ortho=True, ortho_scale=2.76)

    # 07. Макро: ступенчатая фара E38 Facelift + двойные «ноздри» + круглая эмблема BMW
    if want("07"):
        _reset_visibility()
        _set_pose(root)
        snap("07_headlight.jpg", (-0.84, 3.38, 0.76), (-0.34, 2.18, 0.65), lens=56.0)

    # 08. Макро: хрустальный L-фонарь E38 Facelift + шильдик 740i + хром-планка + M E3 898
    if want("08"):
        _reset_visibility()
        _set_pose(root)
        snap("08_taillight.jpg", (0.82, -3.72, 0.82), (0.32, -2.54, 0.76), lens=54.0)

    # 09. Макро: 16" многоспицевый диск BMW Style 32 + 3D-эмблема BMW + 4-поршневой суппорт Brembo/BMW!
    if want("09"):
        _reset_visibility()
        _set_pose(root)
        snap("09_wheel_brake.jpg", (-2.18, 1.465, 0.37), (-0.78, 1.465, 0.344), lens=60.0)

    # 10. Кокпит BMW E38 (янтарная приборка #FF6A00, 4-спицевый руль, орех Vavona, 4:3 Bordmonitor, IHKA 21.5°C)
    if want("10"):
        _reset_visibility()
        _set_pose(root, fl=0.95, fr=0.95)
        snap("10_cockpit.jpg", (0.06, -0.40, 1.04), (-0.14, 0.54, 0.72), lens=21.0)

    # 11. Крупный план открытой водительской двери и дверной карты BMW E38 (орех + кожа + ручка)
    if want("11"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.90)
        snap("11_door_card.jpg", (-2.05, -0.62, 0.92), (-0.82, 0.22, 0.60), lens=32.0)

    # 12. Представительский салон (5 кожаных мест, 5 подголовников, телефон BMW GSM в подлокотнике)
    if want("12"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.96)
        snap("12_seats_salon.jpg", (-2.48, -1.72, 1.44), (0.04, -0.25, 0.68), lens=35.0)

    # 13. Открытый багажник седана E38 (откидной ящик инструментов BMW + запаска Style 32 в нише пола!)
    if want("13"):
        _reset_visibility()
        _set_pose(root, trunk=0.98)
        _hide_by_prefixes(["Trunk_Liftable_FloorCarpet", "Trunk_Floor_LiftHandle"], True)
        snap("13_trunk_open.jpg", (0.55, -3.72, 1.48), (0.0, -2.02, 0.58), lens=34.0)

    # 14. Открытый моторный отсек продольного V8 M62B44 ('BMW V8 · 4.4')
    if want("14"):
        _reset_visibility()
        _set_pose(root, hood=0.98)
        snap("14_engine_bay.jpg", (-1.12, 2.68, 1.66), (0.0, 1.54, 0.58), lens=34.0)

    # 15. УЧЕБНЫЙ РАЗРЕЗ 90° V8 M62B44 (8 поршней, 8 шатунов, крестообразный КВ, 2x16V ГБЦ, 4 РВ, V-цепь ГРМ!)
    if want("15"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_E38_Executive",
                           "08_Drivetrain_Getrag420G_RWD"], True)
        _hide_by_prefixes([
            "Engine_Acoustic_Cover_V8", "Engine_Cover_V8_", "Engine_V8_ValveCover_", "Engine_V8_CoilRailCover_",
            "Engine_V8_OilFillerCap", "Engine_V8_IntakePlenum_Core", "Engine_V8_IntakeRunner_",
            "Engine_V8_FuelRail_", "Engine_V8_FuelInjector_", "Engine_V8_ThrottleBody",
            "Engine_V8_BlockWall_Outer_", "Engine_V8_BlockWall_Valley_", "Engine_V8_BlockSkirt_", "Engine_V8_Block_FrontWall",
            "Engine_V8_CylinderBore_L", "Engine_V8_CylinderBore_R1", "Engine_V8_CylinderBore_R2",
            "Engine_V8_CylinderHead_Base_L", "Engine_V8_HeadGasket_L",
            "Engine_V8_CylinderHead_Wall_Out_", "Engine_V8_CylinderHead_Wall_In_L",
            "Engine_V8_ExhaustManifold_L", "Engine_MainBearing_Web_1", "Engine_MainBearing_Web_2",
            "Engine_OilPan_", "Engine_V8_ValleyPan_",
            "Timing_V8_LowerCover", "Timing_V8_UpperCover_",
            "WaterPump_V8_", "Viscous_Fan_", "Accessory_", "Serpentine_",
            "Alternator_", "PowerSteering_", "AC_Compressor_", "Engine_Left_AccessoryBracket",
            "Radiator_", "AC_Condenser", "Aux_ElectricFan", "Coolant_",
            "AirFilter_", "AirIntake_", "MAF_", "V8_Throttle_", "OilFilter_", "Oil_Dipstick_",
            "Washer_", "ABS_", "Brake_", "ECU_", "Cabin_", "EngineBay_", "Starter_", "Engine_Harness_",
        ], True)
        snap("15_engine_cutaway.jpg", (-0.86, 2.26, 0.72), (0.00, 1.50, 0.47), lens=42.0)

    # 16. УЧЕБНЫЙ РАЗРЕЗ СЦЕПЛЕНИЯ DMF И 6-МКПП GETRAG 420G (RWD)
    if want("16"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "06_Engine_V8_M62B44_Externals",
                           "07_Engine_V8_M62B44_Internals", "09_Interior_E38_Executive"], True)
        _hide_by_prefixes(["Gearbox_420G_", "Driveshaft_FrontTube", "Driveshaft_RearTube",
                           "Driveshaft_CenterSupport", "Driveshaft_Center_UJoint", "Driveshaft_Rear_CVJoint",
                           "RearDiff_"], True)
        snap("16_gearbox_cutaway.jpg", (-0.98, 0.88, 0.62), (0.00, 0.88, 0.34), lens=42.0)

    # 17. ПОЛНЫЙ ОРТОГРАФИЧЕСКИЙ ВИД ДНИЩА RWD ВДОЛЬ ДЛИННОЙ СТОРОНЫ КАДРА!
    if want("17"):
        _reset_visibility()
        _set_pose(root)
        floor.hide_render = True
        for ul in under_lights:
            ul.hide_render = False
        snap("17_underbody.jpg", (0.0, -0.17, -5.10), (0.0, -0.17, 0.30),
             ortho=True, ortho_scale=5.42, roll_up="X")

    print(f"[SHOWCASE] Completed requested renders in {WEB_ASSETS_DIR}")


if __name__ == "__main__":
    main()
