# -*- coding: utf-8 -*-
"""
Полный студийный рендер всех 17 обязательных ракурсов Mercedes-Benz E-Class W210 (1999 Mopf) · E 270 CDI
с автоматическим сохранением JPEG (max width 1440, quality 88) в docs/assets/mb_w210/:
  01_front34.jpg, 02_rear34.jpg, 03_side_ortho.jpg, 04_all_6_open.jpg,
  05_front_ortho.jpg, 06_rear_ortho.jpg, 07_headlight.jpg, 08_taillight.jpg,
  09_wheel_brake.jpg, 10_cockpit.jpg, 11_door_card.jpg, 12_seats_salon.jpg,
  13_trunk_open.jpg, 14_engine_bay.jpg, 15_engine_cutaway.jpg, 16_gearbox_cutaway.jpg, 17_underbody.jpg
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _setup_studio():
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
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.58

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    world = bpy.data.worlds.new("StudioWorld")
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

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, -0.002))
    fl = bpy.context.active_object
    fl.name = "Showcase_Floor"
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    col_st.objects.link(fl)
    fm = bpy.data.materials.new("ShowcaseFloor_Mat")
    fm.use_backface_culling = True
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.155, 0.18, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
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

    add_area("SC_Overhead",   ( 0.0, -0.1, 4.8), (0.0, -0.1, 0.7), 280, 4.4, 6.2, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL",  (-4.2,  3.8, 2.4), (0.0,  0.0, 0.6), 440, 3.6, 2.4, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR", ( 4.4,  3.2, 2.2), (0.0,  0.0, 0.6), 280, 3.4, 2.2, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",    ( 3.2, -5.0, 2.4), (0.0, -0.3, 0.7), 340, 4.0, 2.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL",  (-3.8, -4.4, 2.0), (0.0, -0.3, 0.6), 240, 3.6, 2.0, (0.96, 0.98, 1.00))
    ld_int = bpy.data.lights.new("SC_InteriorPt", type="POINT")
    ld_int.energy = 55
    ld_int.color = (1.0, 0.96, 0.88)
    lo_int = bpy.data.objects.new("SC_InteriorPt", ld_int)
    lo_int.location = (0.0, -0.20, 1.24)
    col_st.objects.link(lo_int)

    ul1 = add_area("SC_UnderF", (0.0,  1.2, -1.9), (0.0,  1.2, 0.3), 420, 3.0, 3.0)
    ul2 = add_area("SC_UnderR", (0.0, -1.3, -1.9), (0.0, -1.3, 0.3), 420, 3.0, 3.0)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.03
    cd.clip_end = 120.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _hide_collections(names, hide=True):
    for cn in names:
        c = bpy.data.collections.get(cn)
        if c:
            c.hide_render = hide


def _hide_prefixes(prefixes, hide=True):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes):
            o.hide_render = hide


def _reset_visibility():
    for c in bpy.data.collections:
        c.hide_render = False
    for o in bpy.data.objects:
        if o.name.startswith("SC_Under"):
            continue
        o.hide_render = False


def main():
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    only = set()
    if "--" in sys.argv:
        only = set(sys.argv[sys.argv.index("--") + 1:])
    def want(k):
        return (not only) or (k in only)

    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    root = bpy.data.objects["MB_W210_Root"]
    cam, floor, under_lights = _setup_studio()

    def snap(fname, loc, tgt, lens=48.0, ortho=False, ortho_scale=4.5, roll_up="Y"):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", roll_up).to_euler()
        bpy.context.view_layer.update()
        out_path = os.path.join(S.DOCS_ASSETS_DIR, fname)
        bpy.context.scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[render] Saved {out_path}")

    # 01. Перед 3/4 (руль слегка повёрнут!)
    if want("01"):
        _reset_visibility()
        _set_pose(root, steer=-14.0)
        snap("01_front34.jpg", (-4.15, 4.95, 1.48), (0.0, -0.06, 0.68), lens=48.0)

    # 02. Зад 3/4
    if want("02"):
        _reset_visibility()
        _set_pose(root)
        snap("02_rear34.jpg", (4.15, -5.15, 1.48), (0.0, -0.16, 0.68), lens=48.0)

    # 03. Профиль (ортография)
    if want("03"):
        _reset_visibility()
        _set_pose(root)
        snap("03_side_ortho.jpg", (-6.80, -0.12, 0.74), (0.0, -0.12, 0.74), ortho=True, ortho_scale=5.35)

    # 04. Все 6 панелей открыты!
    if want("04"):
        _reset_visibility()
        _set_pose(root, fl=0.90, fr=0.90, rl=0.88, rr=0.88, hood=0.95, trunk=0.95, steer=12.0)
        snap("04_all_6_open.jpg", (-4.85, 4.65, 2.28), (0.0, -0.12, 0.76), lens=42.0)

    # 05. Фронт ортография (4 овальные фары + решётка Mopf + стоящая звезда + короб Driving School!)
    if want("05"):
        _reset_visibility()
        _set_pose(root)
        snap("05_front_ortho.jpg", (0.0, 6.20, 0.84), (0.0, 2.00, 0.80), ortho=True, ortho_scale=2.92)

    # 06. Корма ортография (двухцветные фонари Mopf + 3D-звезда + E 270 CDI + S E2 199 + короб!)
    if want("06"):
        _reset_visibility()
        _set_pose(root)
        snap("06_rear_ortho.jpg", (0.0, -6.40, 0.84), (0.0, -2.20, 0.80), ortho=True, ortho_scale=2.92)

    # 07. Крупный план 4 овальных фар, хромированной решётки Mopf и стоящей звезды!
    if want("07"):
        _reset_visibility()
        _set_pose(root)
        snap("07_headlight.jpg", (-0.82, 3.25, 0.80), (-0.34, 2.10, 0.60), lens=46.0)

    # 08. Крупный план двухцветного заднего фонаря Mopf 1999, шильдика E 270 CDI и номера!
    if want("08"):
        _reset_visibility()
        _set_pose(root)
        snap("08_taillight.jpg", (-0.84, -3.55, 0.82), (-0.38, -2.38, 0.72), lens=46.0)

    # 09. 16" 5-лучевой диск Avantgarde + 3D-звезда + вентилируемый тормоз!
    if want("09"):
        _reset_visibility()
        _set_pose(root)
        snap("09_wheel_brake.jpg", (-2.05, S.Y_FRONT_AXLE, 0.34), (-0.77, S.Y_FRONT_AXLE, 0.32), lens=62.0)

    # 10. Кокпит W210 Mopf (4-спиц. мультируль, приборка Mopf, COMAND 2.0, THERMOTRONIC, Wurzelnuss!)
    if want("10"):
        _reset_visibility()
        _set_pose(root, fl=0.95, fr=0.95)
        snap("10_cockpit.jpg", (0.04, -0.46, 1.04), (-0.12, 0.44, 0.71), lens=21.0)

    # 11. Открытая водительская дверь и дверная карта (Wurzelnuss + пульт сиденья Mercedes!)
    if want("11"):
        _reset_visibility()
        _set_pose(root, fl=0.98, rl=0.90)
        snap("11_door_card.jpg", (-1.92, -0.72, 0.94), (-0.78, 0.14, 0.62), lens=30.0)

    # 12. Обзор 5-местного бизнес-салона Quarz Beige (5 подголовников на хромовых штырях!)
    if want("12"):
        _reset_visibility()
        _set_pose(root, fl=0.98, rl=0.98)
        snap("12_seats_salon.jpg", (-2.42, -1.78, 1.48), (0.05, -0.25, 0.66), lens=36.0)

    # 13. Открытый багажник седана (с запаской в нише пола и внутренними секциями фонарей!)
    if want("13"):
        _reset_visibility()
        _set_pose(root, trunk=0.98)
        # Приоткроем/скроем фальшпол в этом кадре не будем — покажем чистый багажник (или слегка скроем фальшпол, чтобы была видна запаска!)
        o_fl = bpy.data.objects.get("Trunk_Liftable_FloorCarpet")
        if o_fl:
            o_fl.hide_render = True
        o_hd = bpy.data.objects.get("Trunk_Floor_PullHandle")
        if o_hd:
            o_hd.hide_render = True
        snap("13_trunk_open.jpg", (0.55, -3.72, 1.44), (0.0, -1.96, 0.60), lens=36.0)

    # 14. Открытый моторный отсек 5-цил. E 270 CDI (OM 612 + крышка MERCEDES-BENZ 270 CDI!)
    if want("14"):
        _reset_visibility()
        _set_pose(root, hood=0.98)
        snap("14_engine_bay.jpg", (-1.15, 2.68, 1.56), (0.0, 1.48, 0.54), lens=36.0)

    # 15. УЧЕБНЫЙ РАЗРЕЗ 5-ЦИЛ. ДИЗЕЛЯ OM 612 (5 поршней + 5 шатунов + КВ 72° + 20 клапанов + Common Rail!)
    if want("15"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_W210_Salon",
                           "08_Drivetrain_RWD_716_6"], True)
        _hide_prefixes(["OM612_AcousticCover", "OM612_Cover_", "OM612_ValveCover", "OM612_OilFiller",
                        "OM612_TimingChain_FrontCover", "OM612_Block_Wall_L", "OM612_Block_Skirt_L",
                        "OM612_Block_FrontWall", "OM612_CylinderHead_SideWall_L", "OM612_CylinderBore_1",
                        "OM612_CylinderBore_2", "OM612_CylinderBore_3", "OM612_Block_FreezePlug_L_",
                        "OM612_OilPan_", "Radiator_", "AC_Condenser", "Intercooler_", "Boost_Pipe_",
                        "Coolant_", "ABS_", "Brake_", "ECU_", "Washer_", "AirFilter_", "Intake_Manifold_",
                        "EGR_", "OilFilter_", "Diesel_FuelFilter", "Alternator_", "PowerSteering_",
                        "AC_Compressor_", "Viscous_Fan", "OM612_Left_Accessory", "OM612_Right_AC",
                        "Accessory_Crank_", "Serpentine_", "Engine_Mount", "Engine_Hydro", "Starter_"], True)
        snap("15_engine_cutaway.jpg", (-0.82, 1.88, 0.78), (0.02, 1.46, 0.50), lens=44.0)

    # 16. УЧЕБНЫЙ РАЗРЕЗ СЦЕПЛЕНИЯ DMF + 6-МКПП MERCEDES 716.6 (RWD)!
    if want("16"):
        _reset_visibility()
        _set_pose(root)
        _hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                           "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_W210_Salon",
                           "06_Engine_OM612_Externals", "07_Engine_OM612_Internals"], True)
        _hide_prefixes(["Gearbox_716_", "Gearbox_Mount_"], True)
        snap("16_gearbox_cutaway.jpg", (-0.78, 0.88, 0.68), (0.0, 0.86, 0.34), lens=44.0)

    # 17. ПОЛНЫЙ ВИД НА НАСТОЯЩЕЕ RWD-ДНИЩЕ (6-МКПП -> кардан -> подвесной -> задний редуктор -> полуоси -> 5-link!)
    if want("17"):
        _reset_visibility()
        _set_pose(root)
        floor.hide_render = True
        for ul in under_lights:
            ul.hide_render = False
        snap("17_underbody.jpg", (0.0, -0.12, -5.20), (0.0, -0.12, 0.25),
             ortho=True, ortho_scale=5.35, roll_up="X")

    print(f"[render] Completed requested W210 renders in {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
