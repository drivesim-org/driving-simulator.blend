# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер всех 17 веб-ракурсов
Mercedes-Benz C-Class W202 (1997 Facelift / Mopf) · C 220 CDI (OM 611, 125 л.с., RWD)
в разрешении 1440x864 (JPEG quality=88 в docs/assets/mb_w202/):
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

WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/mb_w202"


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

    add_area("SC_Overhead",   ( 0.0, -0.1, 4.8), (0.0, -0.1, 0.7), 600, 2.2, 6.0, (0.99, 0.995, 1.00))
    add_area("SC_KeyFrontL",  (-4.2,  4.5, 3.1), (0.0,  0.0, 0.65), 940, 4.2, 2.3, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR", ( 4.6,  3.5, 2.7), (0.0,  0.0, 0.65), 820, 4.2, 2.1, (0.90, 0.95, 1.00))
    add_area("SC_RimRearR",   ( 3.8, -4.5, 3.8), (0.0, -0.2, 0.65), 880, 4.2, 1.8, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL",  (-4.4, -3.9, 3.4), (0.0, -0.2, 0.65), 700, 3.8, 1.8, (0.95, 0.97, 1.00))

    pt_d = bpy.data.lights.new("SC_InteriorPt", type="POINT")
    pt_d.energy = 55
    pt_d.color = (1.00, 0.95, 0.86)
    pt_o = bpy.data.objects.new("SC_InteriorPt", pt_d)
    pt_o.location = (0.0, -0.10, 1.20)
    col_st.objects.link(pt_o)

    ul1 = add_area("SC_UnderF", (0.0,  1.1, -1.8), (0.0,  1.1, 0.3), 360, 2.8, 3.0)
    ul2 = add_area("SC_UnderR", (0.0, -1.2, -1.8), (0.0, -1.2, 0.3), 360, 2.8, 3.0)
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
    root = bpy.data.objects["MB_W202_Root"]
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

    # 01. Экстерьер перед 3/4 (Polarweiß 149, хром-решётка, стоящая звезда, белые поворотники Mopf, монодворник!)
    if want("01"):
        _reset_visibility()
        _set_pose(root, steer=-15.0)
        snap("01_front34.jpg", (-4.10, 4.65, 1.44), (0.0, -0.08, 0.68), lens=48.0)

    # 02. Экстерьер зад 3/4 (треугольные затемнённые фонари Mopf, 3D-звезда, кнопка замка, C 220 CDI, S C2 097!)
    if want("02"):
        _reset_visibility()
        _set_pose(root)
        snap("02_rear34.jpg", (4.10, -4.75, 1.46), (0.0, -0.14, 0.68), lens=48.0)

    # 03. Чистый вид сбоку (ортография — классический строгий силуэт Бруно Сакко!)
    if want("03"):
        _reset_visibility()
        _set_pose(root)
        snap("03_side_ortho.jpg", (-6.80, -0.10, 0.76), (0.0, -0.10, 0.76), ortho=True, ortho_scale=5.02)

    # 04. Все 6 открываемых панелей открыты (4 двери + капот с решёткой и звездой + багажник!)
    if want("04"):
        _reset_visibility()
        _set_pose(root, fl=0.92, fr=0.92, rl=0.90, rr=0.90, hood=0.95, trunk=0.95, steer=-10.0)
        snap("04_all_6_open.jpg", (-4.55, 4.45, 2.22), (0.0, -0.10, 0.76), lens=42.0)

    # 05. Фронтальная ортография (решётка Mercedes, стоящая звезда, фары, S C2 097, DriveSim.org, Driving School!)
    if want("05"):
        _reset_visibility()
        _set_pose(root)
        snap("05_front_ortho.jpg", (0.0, 5.80, 0.88), (0.0, 2.00, 0.86), ortho=True, ortho_scale=2.84)

    # 06. Задняя ортография (треугольные фонари W202 Mopf, звезда, кнопка замка, C 220 CDI, S C2 097, DriveSim.org!)
    if want("06"):
        _reset_visibility()
        _set_pose(root)
        snap("06_rear_ortho.jpg", (0.0, -6.00, 0.88), (0.0, -2.20, 0.86), ortho=True, ortho_scale=2.84)

    # 07. Макро: фара W202 с рифлёным стеклом + белый угловой поворотник + хром-решётка + стоящая 3D-звезда!
    if want("07"):
        _reset_visibility()
        _set_pose(root)
        snap("07_headlight.jpg", (-0.82, 3.22, 0.78), (-0.26, 2.04, 0.65), lens=48.0)

    # 08. Макро: треугольно-клиновидный затемнённый фонарь W202 Mopf + C 220 CDI + 3D-звезда + кнопка + S C2 097!
    if want("08"):
        _reset_visibility()
        _set_pose(root)
        snap("08_taillight.jpg", (-0.84, -3.50, 0.80), (-0.32, -2.24, 0.73), lens=48.0)

    # 09. Макро: 15" 8-дырочный диск Mercedes 8-Loch (Gullideckel) + 3D-звезда + дисковый тормоз!
    if want("09"):
        _reset_visibility()
        _set_pose(root)
        snap("09_wheel_brake.jpg", (-2.05, 1.345, 0.35), (-0.75, 1.345, 0.317), lens=60.0)

    # 10. Кокпит Mercedes-Benz W202 (3-шкальная приборка 0..240, 4-сп. руль со звездой, Zebrano, климат 21°C, Audio 10 RDS!)
    if want("10"):
        _reset_visibility()
        _set_pose(root, fl=0.95, fr=0.95)
        snap("10_cockpit.jpg", (0.06, -0.40, 1.02), (-0.12, 0.48, 0.70), lens=21.0)

    # 11. Крупный план открытой водительской двери и дверной карты W202 (Zebrano + поручень + хром-ручка!)
    if want("11"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.90)
        snap("11_door_card.jpg", (-1.92, -0.58, 0.90), (-0.78, 0.22, 0.58), lens=32.0)

    # 12. 5-местный салон W202 (5 подголовников на хром-штырях, в т.ч. фирменные откидные задние подголовники!)
    if want("12"):
        _reset_visibility()
        _set_pose(root, fl=0.96, rl=0.96)
        snap("12_seats_salon.jpg", (-2.35, -1.62, 1.40), (0.04, -0.24, 0.66), lens=35.0)

    # 13. Открытый багажник W202 (запаска 15" 8-Loch в штампованной нише пола + АКБ 95Ah справа!)
    if want("13"):
        _reset_visibility()
        _set_pose(root, trunk=0.98)
        _hide_by_prefixes(["Trunk_Liftable_FloorCarpet", "Trunk_Floor_LiftHandle"], True)
        snap("13_trunk_open.jpg", (0.50, -3.40, 1.42), (0.0, -1.86, 0.54), lens=34.0)

    # 14. Открытый моторный отсек продольного турбодизеля OM 611 ('MERCEDES-BENZ · CDI 16V' с 3D-звездой!)
    if want("14"):
        _reset_visibility()
        _set_pose(root, hood=0.98)
        snap("14_engine_bay.jpg", (-1.04, 2.48, 1.62), (0.0, 1.40, 0.56), lens=34.0)

    # 15. УЧЕБНЫЙ РАЗРЕЗ ПРОДОЛЬНОГО 16V DOHC COMMON RAIL OM 611 (4 поршня, КВ, 16 клапанов, 2 РВ, форсунки + рампа!)
    if want("15"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_MB_W202",
                           "08_Drivetrain_MB717_4_RWD"], True)
        _hide_by_prefixes([
            "Engine_Acoustic_Cover_CDI", "Engine_Cover_", "Engine_ValveCover_DOHC", "Engine_OilFiller_Cap",
            "Engine_Block_Wall_L", "Engine_Block_Skirt_L", "Engine_Block_FrontWall", "Engine_Block_FreezePlug_L_",
            "Engine_CylinderBore_1", "Engine_CylinderBore_2", "Engine_CylinderHead_SideWall_L",
            "Engine_OilPan_", "Timing_FrontCover_Alu", "Engine_Left_AccessoryBracket",
            "PowerSteering_", "AC_Compressor_", "Accessory_Crank_", "Serpentine_", "Viscous_Fan_",
            "WaterPump_Fan_Shaft", "Radiator_", "AC_Condenser", "Coolant_", "Intercooler_", "Boost_Pipe_",
            "Intake_Manifold_", "EGR_Valve_", "OilFilter_", "Oil_Dipstick_", "Diesel_FuelFilter",
            "Washer_", "ABS_", "Brake_", "ECU_", "EngineBay_FuseBox", "AirFilter_", "AirIntake_", "MAF_",
            "Starter_", "Engine_Harness_", "GlowPlug_",
        ], True)
        snap("15_engine_cutaway.jpg", (-0.88, 1.85, 0.80), (0.00, 1.38, 0.50), lens=38.0)

    # 16. УЧЕБНЫЙ РАЗРЕЗ СЦЕПЛЕНИЯ DMF И 5-МКПП MERCEDES 717.4 (RWD)
    if want("16"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "06_Engine_OM611_Externals",
                           "07_Engine_OM611_Internals", "09_Interior_MB_W202"], True)
        _hide_by_prefixes(["Gearbox_717_4_", "Driveshaft_FrontTube", "Driveshaft_RearTube",
                           "Driveshaft_CenterSupport", "Driveshaft_Center_UJoint", "Driveshaft_Rear_HardyDisc",
                           "RearDiff_"], True)
        snap("16_gearbox_cutaway.jpg", (-0.92, 0.82, 0.62), (0.00, 0.82, 0.34), lens=38.0)

    # 17. ПОЛНЫЙ ОРТОГРАФИЧЕСКИЙ ВИД ДНИЩА RWD ВДОЛЬ ДЛИННОЙ СТОРОНЫ КАДРА!
    if want("17"):
        _reset_visibility()
        _set_pose(root)
        floor.hide_render = True
        for ul in under_lights:
            ul.hide_render = False
        snap("17_underbody.jpg", (0.0, -0.10, -4.90), (0.0, -0.10, 0.30),
             ortho=True, ortho_scale=4.92, roll_up="X")

    print(f"[SHOWCASE] Completed requested renders in {WEB_ASSETS_DIR}")


if __name__ == "__main__":
    main()
