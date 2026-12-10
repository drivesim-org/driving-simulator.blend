# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер всех 17 веб-ракурсов Mercedes-Benz S-Class W140 (1996–1998 Facelift) · S 500
в разрешении 1440x864 (JPEG quality=88) в /home/user/Documents/driving-simulator.blend/docs/assets/mb_w140/:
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

WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/mb_w140"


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

    add_area("SC_Overhead",  ( 0.0, -0.1, 4.9), (0.0, -0.1, 0.72), 620, 2.2, 6.4, (0.99, 0.995, 1.00))
    add_area("SC_KeyFrontL", (-4.6,  5.0, 3.3), (0.0,  0.0, 0.68), 980, 4.5, 2.4, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 5.0,  4.0, 2.8), (0.0,  0.0, 0.68), 860, 4.5, 2.2, (0.90, 0.95, 1.00))
    add_area("SC_RimRearR",  ( 3.8, -5.8, 3.3), (0.0, -0.2, 0.68), 980, 4.8, 2.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-4.4, -5.2, 2.7), (0.0, -0.2, 0.68), 760, 4.2, 2.0, (0.95, 0.97, 1.00))

    pt_d = bpy.data.lights.new("SC_InteriorPt", type="POINT")
    pt_d.energy = 60
    pt_d.color = (1.00, 0.94, 0.84)
    pt_o = bpy.data.objects.new("SC_InteriorPt", pt_d)
    pt_o.location = (0.0, -0.10, 1.28)
    col_st.objects.link(pt_o)

    ul1 = add_area("SC_UnderF", (0.0,  1.3, -1.8), (0.0,  1.3, 0.3), 700, 3.0, 3.4)
    ul2 = add_area("SC_UnderR", (0.0, -1.4, -1.8), (0.0, -1.4, 0.3), 700, 3.0, 3.4)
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
    root = bpy.data.objects["MB_W140_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=46.0, ortho=False, ortho_scale=5.2, roll_up="Y"):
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
        snap("01_front34.jpg", (-4.60, 5.25, 1.54), (0.0, -0.14, 0.72), lens=48.0)

    # 02. Экстерьер зад 3/4
    if want("02"):
        _reset_visibility()
        _set_pose(root)
        snap("02_rear34.jpg", (4.60, -5.40, 1.56), (0.0, -0.22, 0.72), lens=48.0)

    # 03. Чистый вид сбоку (ортография)
    if want("03"):
        _reset_visibility()
        _set_pose(root)
        snap("03_side_ortho.jpg", (-7.40, -0.14, 0.80), (0.0, -0.14, 0.80), ortho=True, ortho_scale=5.62)

    # 04. Все 6 открываемых панелей открыты!
    if want("04"):
        _reset_visibility()
        _set_pose(root, fl=0.92, fr=0.92, rl=0.90, rr=0.90, hood=0.95, trunk=0.95, steer=-10.0)
        snap("04_all_6_open.jpg", (-5.00, 4.90, 2.34), (0.0, -0.16, 0.78), lens=42.0)

    # 05. Фронтальная ортография (вертикальная решётка, стоящая 3D-звезда, дворники фар, S W1 498, DriveSim.org!)
    if want("05"):
        _reset_visibility()
        _set_pose(root)
        snap("05_front_ortho.jpg", (0.0, 6.60, 0.88), (0.0, 2.30, 0.86), ortho=True, ortho_scale=3.08)

    # 06. Задняя ортография (ребристые фонари W140, 3D-звезда, выдвижная ручка, S 500, S W1 498, DriveSim.org!)
    if want("06"):
        _reset_visibility()
        _set_pose(root)
        snap("06_rear_ortho.jpg", (0.0, -6.90, 0.90), (0.0, -2.55, 0.88), ortho=True, ortho_scale=3.08)

    # 07. Макро: прямоугольная рифлёная фара W140 + дворник-омыватель + белый поворотник + решётка + стоящая звезда!
    if want("07"):
        _reset_visibility()
        _set_pose(root)
        snap("07_headlight.jpg", (-0.86, 3.55, 0.80), (-0.34, 2.28, 0.68), lens=54.0)

    # 08. Макро: ребристый двухцветный задний фонарь W140 + шильдик S 500 + 3D-звезда + S W1 498!
    if want("08"):
        _reset_visibility()
        _set_pose(root)
        snap("08_taillight.jpg", (-0.86, -3.82, 0.86), (-0.32, -2.58, 0.78), lens=52.0)

    # 09. Макро: 16" 8-дырочный диск Mercedes Gullideckel (8-Loch) + 3D-звезда + 4-поршневой суппорт!
    if want("09"):
        _reset_visibility()
        _set_pose(root)
        snap("09_wheel_brake.jpg", (-2.22, 1.520, 0.37), (-0.80, 1.520, 0.344), lens=60.0)

    # 10. Кокпит Mercedes-Benz W140 (3-шкальная приборка, кожано-деревянный руль со звездой, Wurzelnuss, KLA, Exquisit RDS, кулиса АКПП!)
    if want("10"):
        _reset_visibility()
        _set_pose(root, fl=0.95, fr=0.95)
        snap("10_cockpit.jpg", (0.06, -0.36, 1.08), (-0.14, 0.58, 0.74), lens=21.0)

    # 11. Крупный план открытой водительской двери и дверной карты W140 (корень ореха + пульт сидений в форме кресла!)
    if want("11"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.90)
        snap("11_door_card.jpg", (-2.12, -0.58, 0.94), (-0.84, 0.28, 0.62), lens=32.0)

    # 12. Королевский салон W140 (5 кресел Champignon, 5 подголовников на хромированных штырях, подлокотник!)
    if want("12"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.96)
        snap("12_seats_salon.jpg", (-2.55, -1.75, 1.48), (0.04, -0.25, 0.70), lens=35.0)

    # 13. Открытый багажник W140 (аварийный треугольник на крышке + полноразмерная запаска 8-Loch в нише пола!)
    if want("13"):
        _reset_visibility()
        _set_pose(root, trunk=0.98)
        _hide_by_prefixes(["Trunk_Liftable_FloorCarpet", "Trunk_Floor_LiftHandle"], True)
        snap("13_trunk_open.jpg", (0.56, -3.82, 1.54), (0.0, -2.06, 0.60), lens=34.0)

    # 14. Открытый моторный отсек продольного V8 M119 (двойной фильтр + 3D-звезда + 'MERCEDES-BENZ · V8 5.0 32V'!)
    if want("14"):
        _reset_visibility()
        _set_pose(root, hood=0.98)
        snap("14_engine_bay.jpg", (-1.15, 2.78, 1.72), (0.0, 1.58, 0.60), lens=34.0)

    # 15. УЧЕБНЫЙ РАЗРЕЗ 90° V8 M119.980 (8 поршней, 8 шатунов, крестообразный КВ, 2x16V ГБЦ, 4 РВ, 2-рядная цепь ГРМ!)
    if want("15"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_W140_SClass",
                           "08_Drivetrain_7226_5AT_RWD"], True)
        _hide_by_prefixes([
            "Engine_M119_DualAirbox_", "Engine_M119_AirIntake_", "Engine_Cover_V8_",
            "Engine_V8_ValveCover_", "Engine_V8_ValveCoverRib_", "Engine_V8_CoilRailCover_",
            "Engine_V8_OilFillerCap", "Engine_V8_IntakePlenum_Core", "Engine_V8_IntakeRunner_",
            "Engine_V8_FuelRail_", "Engine_V8_FuelInjector_", "Engine_V8_ThrottleBody",
            "Exhaust_V8_Manifold",
            "Engine_V8_BlockWall_Outer_", "Engine_V8_BlockWall_Valley_L", "Engine_V8_BlockSkirt_", "Engine_V8_Block_FrontWall",
            "Engine_V8_CylinderBore_L", "Engine_V8_CylinderBore_R1", "Engine_V8_CylinderBore_R2",
            "Engine_V8_HeadGasket_L", "Engine_V8_CylinderHead_Base_L", "Engine_V8_CylinderHead_Wall_Out_",
            "Engine_OilPan_", "Engine_V8_ValleyPan_",
            "Timing_V8_LowerCover", "Timing_V8_UpperCover_",
            "WaterPump_V8_", "Viscous_Fan_", "Accessory_", "Serpentine_",
            "Alternator_", "PowerSteering_", "AC_Compressor_", "Engine_Left_AccessoryBracket",
            "Radiator_", "AC_Condenser", "Aux_DualElectricFan_", "Coolant_",
            "OilFilter_", "Oil_Dipstick_", "Washer_", "ABS_", "Brake_", "ECU_", "Fuse_",
            "EngineBay_", "Starter_", "Engine_Harness_", "Engine_PositiveCable_",
        ], True)
        snap("15_engine_cutaway.jpg", (-0.96, 2.34, 0.72), (0.00, 1.54, 0.44), lens=44.0)

    # 16. УЧЕБНЫЙ РАЗРЕЗ 5-АКПП MERCEDES 722.6 (гидротрансформатор с лопатками, 3 планетарки, фрикционы K1-K3, гидроблок!)
    if want("16"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "06_Engine_V8_M119_Externals",
                           "07_Engine_V8_M119_Internals", "09_Interior_W140_SClass"], True)
        _hide_by_prefixes(["Gearbox_7226_", "AT7226_Planetary_Front_RingGear", "AT7226_Planetary_Mid_RingGear",
                           "AT7226_Planetary_Rear_RingGear", "AT7226_ClutchDrum_",
                           "Driveshaft_FrontTube", "Driveshaft_RearTube",
                           "Driveshaft_CenterSupport", "Driveshaft_Center_UJoint", "Driveshaft_Rear_HardyFlex",
                           "RearDiff_"], True)
        snap("16_gearbox_cutaway.jpg", (-0.82, 0.90, 0.60), (0.00, 0.92, 0.34), lens=44.0)

    # 17. ПОЛНЫЙ ОРТОГРАФИЧЕСКИЙ ВИД ДНИЩА RWD W140 (2-рычажка, V8 + 722.6, кардан, редуктор, 5-рычажка, двойной выхлоп!)
    if want("17"):
        _reset_visibility()
        _set_pose(root)
        floor.hide_render = True
        for ul in under_lights:
            ul.hide_render = False
        snap("17_underbody.jpg", (0.0, -0.14, -5.25), (0.0, -0.14, 0.30),
             ortho=True, ortho_scale=5.58, roll_up="X")

    print(f"[SHOWCASE] Completed requested renders in {WEB_ASSETS_DIR}")


if __name__ == "__main__":
    main()
