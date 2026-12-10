# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер всех 17 веб-ракурсов Opel Omega B (1999 Facelift / B2) · 2.5 V6 ECOTEC (RWD)
в разрешении 1440x864 (JPEG quality=88 в docs/assets/opel_omega_b/!):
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

WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/opel_omega_b"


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

    # Мягкая точечная подсветка бизнес-салона (для чёткой читаемости глубокого антрацита, кожи и дерева!)
    pt_d = bpy.data.lights.new("SC_InteriorPt", type="POINT")
    pt_d.energy = 42
    pt_d.color = (1.00, 0.95, 0.88)
    pt_o = bpy.data.objects.new("SC_InteriorPt", pt_d)
    pt_o.location = (0.0, -0.10, 1.24)
    col_st.objects.link(pt_o)

    ul1 = add_area("SC_UnderF", (0.0,  1.1, -1.8), (0.0,  1.1, 0.3), 680, 3.0, 3.2)
    ul2 = add_area("SC_UnderR", (0.0, -1.3, -1.8), (0.0, -1.3, 0.3), 680, 3.0, 3.2)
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
    root = bpy.data.objects["Opel_Omega_B_Root"]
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
        snap("01_front34.jpg", (-4.35, 5.05, 1.48), (0.0, -0.10, 0.68), lens=48.0)

    # 02. Экстерьер зад 3/4 (показывает корму, 2-секционные фонари, GG OB 199, двойной выхлоп слева!)
    if want("02"):
        _reset_visibility()
        _set_pose(root)
        snap("02_rear34.jpg", (-4.35, -5.15, 1.50), (0.0, -0.18, 0.68), lens=48.0)

    # 03. Чистый вид сбоку (ортография)
    if want("03"):
        _reset_visibility()
        _set_pose(root)
        snap("03_side_ortho.jpg", (-7.10, -0.11, 0.78), (0.0, -0.11, 0.78), ortho=True, ortho_scale=5.40)

    # 04. Все 6 открываемых панелей открыты! (решётка радиатора эффектно поднята вместе с капотом!)
    if want("04"):
        _reset_visibility()
        _set_pose(root, fl=0.92, fr=0.92, rl=0.90, rr=0.90, hood=0.95, trunk=0.95, steer=-10.0)
        snap("04_all_6_open.jpg", (-4.80, 4.70, 2.28), (0.0, -0.12, 0.76), lens=42.0)

    # 05. Фронтальная ортография (трапециевидная хром-решётка с Opel Blitz, ксенон, омыватели, ПТФ, GG OB 199, DriveSim.org)
    if want("05"):
        _reset_visibility()
        _set_pose(root)
        snap("05_front_ortho.jpg", (0.0, 6.20, 0.86), (0.0, 2.20, 0.84), ortho=True, ortho_scale=2.98)

    # 06. Задняя ортография (2-секционные фонари, Opel Blitz, OMEGA, 2.5 V6, GG OB 199, DriveSim.org, двойной выхлоп слева!)
    if want("06"):
        _reset_visibility()
        _set_pose(root)
        snap("06_rear_ortho.jpg", (0.0, -6.50, 0.87), (0.0, -2.42, 0.85), ortho=True, ortho_scale=2.98)

    # 07. Макро: хрустальная ксеноновая фара + омыватель + трапециевидная решётка Facelift 1999 с 3D Opel Blitz!
    if want("07"):
        _reset_visibility()
        _set_pose(root)
        snap("07_headlight.jpg", (-0.82, 3.40, 0.74), (-0.30, 2.20, 0.63), lens=54.0)

    # 08. Макро: 2-секционный задний фонарь Omega B2 + 3D Opel Blitz + шильдик 2.5 V6 + GG OB 199!
    if want("08"):
        _reset_visibility()
        _set_pose(root)
        snap("08_taillight.jpg", (0.78, -3.65, 0.80), (0.28, -2.46, 0.72), lens=52.0)

    # 09. Макро: классический 16" 5-лучевой диск Opel Omega B2 (5x110) с 3D Opel Blitz + вентилируемый тормоз!
    if want("09"):
        _reset_visibility()
        _set_pose(root)
        snap("09_wheel_brake.jpg", (-2.12, S.Y_FRONT_AXLE, 0.35), (-0.757, S.Y_FRONT_AXLE, S.TIRE_RADIUS), lens=60.0)

    # 10. Кокпит Opel Omega B2 (янтарная приборка #FFAA22, 4-спицевый мультируль с деревом и Opel Blitz, CID/GID, ECC, NCDC 2013!)
    if want("10"):
        _reset_visibility()
        _set_pose(root, fl=0.95, fr=0.95)
        snap("10_cockpit.jpg", (0.04, -0.38, 1.07), (-0.13, 0.50, 0.74), lens=21.5)

    # 11. Крупный план открытой водительской двери и дверной карты Omega B2 (дерево + кожа + велюр + ручка)
    if want("11"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.90)
        snap("11_door_card.jpg", (-2.00, -0.60, 0.92), (-0.78, 0.22, 0.60), lens=32.0)

    # 12. Бизнес-салон (5 просторных мест, 5 подголовников на хромированных штырях, кожа + велюр)
    if want("12"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.96)
        snap("12_seats_salon.jpg", (-2.55, -1.72, 1.48), (0.04, -0.22, 0.72), lens=34.0)

    # 13. Открытый багажник (полноразмерная 16" 5-лучевая запаска в нише пола, домкрат, треугольник!)
    if want("13"):
        _reset_visibility()
        _set_pose(root, trunk=0.98)
        _hide_by_prefixes(["Trunk_Liftable_FloorCarpet", "Trunk_Floor_LiftHandle"], True)
        snap("13_trunk_open.jpg", (0.52, -3.62, 1.48), (0.0, -1.96, 0.56), lens=34.0)

    # 14. Открытый моторный отсек продольного 54° V6 ECOTEC (многотрубный Dual-Ram + 'OPEL ECOTEC · V6 2.5 24V' + 3D Blitz!)
    if want("14"):
        _reset_visibility()
        _set_pose(root, hood=0.98)
        snap("14_engine_bay.jpg", (-1.08, 2.58, 1.66), (0.0, 1.45, 0.60), lens=34.0)

    # 15. УЧЕБНЫЙ РАЗРЕЗ 54° V6 X25XE (чугунный блок 54°, 6 поршней, 6 шатунов, КВ V6, 2x12V ГБЦ, 4 РВ, зубчатый ремень ГРМ!)
    if want("15"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_OmegaB2_Executive",
                           "08_Drivetrain_GetragR25R28_RWD"], True)
        _hide_by_prefixes([
            "DualRam_", "Engine_DualRam_", "Engine_V6_ValveCover_", "Engine_V6_ValveCoverRib_",
            "Engine_V6_OilFillerCap", "Engine_V6_LowerIntakeDivider", "Engine_V6_FuelRail_",
            "Engine_V6_FuelInjector_", "Engine_V6_ThrottleBody", "Engine_V6_DIS_CoilPack",
            "Engine_V6_BlockWall_Outer_", "Engine_V6_BlockWall_Valley_", "Engine_V6_BlockSkirt_",
            "Engine_V6_Block_FrontWall", "Engine_V6_ValleyOilCooler",
            "Engine_V6_CylinderBore_L", "Engine_V6_CylinderBore_R1",
            "Engine_V6_CylinderHead_Base_", "Engine_V6_HeadGasket_",
            "Engine_V6_CylinderHead_Wall_Out_", "Engine_V6_CylinderHead_Wall_In_",
            "Exhaust_V6_Manifold", "Engine_MainBearing_Web_1", "Engine_MainBearing_Web_2",
            "Engine_OilPan_", "Timing_V6_LowerCover", "Timing_V6_UpperCover_",
            "WaterPump_V6_", "Accessory_", "Serpentine_",
            "Alternator_", "PowerSteering_", "AC_Compressor_", "Engine_Left_AccessoryBracket",
            "Engine_Right_AccessoryBracket", "Radiator_", "AC_Condenser", "Coolant_",
            "AirFilter_", "AirIntake_", "MAF_", "V6_Throttle_", "OilFilter_", "Oil_Dipstick_",
            "Battery_", "Washer_", "ABS_", "Brake_", "ECU_", "Cabin_", "Starter_", "Engine_Harness_",
        ], True)
        snap("15_engine_cutaway.jpg", (-0.80, 2.08, 0.70), (0.00, 1.38, 0.48), lens=42.0)

    # 16. УЧЕБНЫЙ РАЗРЕЗ СЦЕПЛЕНИЯ DMF И 5-МКПП GETRAG R25/R28 (RWD)
    if want("16"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "06_Engine_V6_X25XE_Externals",
                           "07_Engine_V6_X25XE_Internals", "09_Interior_OmegaB2_Executive"], True)
        _hide_by_prefixes(["Gearbox_R25_R28_", "Driveshaft_FrontTube", "Driveshaft_RearTube",
                           "Driveshaft_CenterSupport", "Driveshaft_Center_UJoint", "Driveshaft_Rear_CVJoint",
                           "RearDiff_", "Shift_Linkage_Rod"], True)
        snap("16_gearbox_cutaway.jpg", (-0.94, 0.84, 0.60), (0.00, 0.84, 0.34), lens=42.0)

    # 17. ПОЛНЫЙ ОРТОГРАФИЧЕСКИЙ ВИД ДНИЩА RWD ВДОЛЬ ДЛИННОЙ СТОРОНЫ КАДРА!
    #     (Передний подрамник McPherson -> V6 + Getrag R25/R28 -> 2-секц. кардан с подвесным ->
    #      задний дифференциал + 2 полуоси + косые рычаги Omega B + 2 катализатора + левый глушитель + двойной хром!)
    if want("17"):
        _reset_visibility()
        _set_pose(root)
        floor.hide_render = True
        for ul in under_lights:
            ul.hide_render = False
        snap("17_underbody.jpg", (0.0, -0.11, -5.05), (0.0, -0.11, 0.30),
             ortho=True, ortho_scale=5.32, roll_up="X")

    print(f"[SHOWCASE] Completed requested renders in {WEB_ASSETS_DIR}")


if __name__ == "__main__":
    main()
