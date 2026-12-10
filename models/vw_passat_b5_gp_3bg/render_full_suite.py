# -*- coding: utf-8 -*-
"""
Полный цикл рендеринга 10 диагностических и презентационных ракурсов
собранной модели VW Passat B5 GP (3BG, 10/2000) 1.9 TDI Highline:
  01. Экстерьер перед 3/4 (закрыт)
  02. Экстерьер зад 3/4 (закрыт)
  03. Чистый вид сбоку (ортография)
  04. Все 6 открываемых панелей открыты (4 двери + капот + багажник)
  05. Светлый салон Highline (вид на торпедо, руль, приборку, Climatronic, MFD, сиденья)
  06. Крупный план открытой водительской двери и дверной карты (Sonnenbeige + Vavona)
  07. Открытый моторный отсек 1.9 TDI (компоновка PL45)
  08. Учебный разрез ДВС 1.9 TDI (поршни с омега-камерой, шатуны, КВ, клапаны, РВ, PD-форсунки, ГРМ, турбина)
  09. Учебный разрез сцепления DMF и 6-МКПП 01E (двухмассовый маховик, корзина, 6 пар шестерён, синхронизаторы, дифференциал)
  10. Полный вид снизу на днище, 4-рычажную переднюю подвеску, торсионную балку, выхлоп 1.9 TDI и топливный бак!
"""

import os
import sys
import math
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import specs as S
from geom_utils import get_or_create_collection


def setup_studio_lighting():
    # Удаляем встроенную студию из .blend перед созданием рендер-студии (чтобы свет и пол не дублировались!)
    old_st = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if old_st is not None:
        for o in list(old_st.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old_st)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = -0.55

    col_st = get_or_create_collection("99_Studio_Setup")

    # Мягкий студийный градиент неба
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

    # Студийный пол
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    mat_fl = bpy.data.materials.new("StudioFloorMat")
    bsdf = mat_fl.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.10, 0.105, 0.115, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    floor.data.materials.append(mat_fl)
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)

    lights = [
        ("KeyLight",    "AREA", ( 4.4,  4.8, 3.8), (5.0, 2.5), 1250, (1.0, 0.98, 0.95)),
        ("FillLight",   "AREA", (-5.2,  2.2, 2.6), (4.5, 2.2),  620, (0.86, 0.92, 1.0)),
        ("RimLight",    "AREA", (-3.2, -5.5, 3.4), (5.5, 1.8), 1050, (0.95, 0.97, 1.0)),
        ("TopStrip",    "AREA", ( 0.0,  0.2, 4.4), (1.8, 6.0),  620, (1.0, 1.0, 1.0)),
        ("InteriorPt",  "POINT", (0.0, -0.1, 1.24), (0.3, 0.3),  45, (1.0, 0.95, 0.86)),
        ("UnderLight1", "AREA", ( 0.0,  1.2, -1.6), (2.4, 3.2), 650, (0.95, 0.97, 1.0)),
        ("UnderLight2", "AREA", ( 0.0, -1.2, -1.6), (2.4, 3.2), 650, (0.95, 0.97, 1.0)),
    ]
    under_lights = []
    for lname, ltype, loc, sz, energy, col_rgb in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = col_rgb
        if ltype == "AREA":
            ld.shape = "RECTANGLE"
            ld.size = sz[0]
            ld.size_y = sz[1]
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        if ltype == "AREA":
            tgt = Vector((0, loc[1] if lname.startswith("Under") else 0.0, 0.65))
            lo.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        if lname.startswith("Under"):
            lo.hide_render = True
            under_lights.append(lo)

    cam_d = bpy.data.cameras.new("RenderCam")
    cam_d.clip_start = 0.02
    cam_d.clip_end = 100.0
    cam_o = bpy.data.objects.new("RenderCam", cam_d)
    col_st.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o, floor, under_lights


def render_view(cam_o, loc, target, fname, lens=48.0, ortho_scale=None, roll_up="Y"):
    cam_o.location = loc
    direction = Vector(target) - Vector(loc)
    cam_o.rotation_euler = direction.to_track_quat("-Z", roll_up).to_euler()
    if ortho_scale is not None:
        cam_o.data.type = "ORTHO"
        cam_o.data.ortho_scale = ortho_scale
    else:
        cam_o.data.type = "PERSP"
        cam_o.data.lens = lens
    bpy.context.view_layer.update()
    path = os.path.join(S.RENDER_DIR, fname)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[render] Saved {fname}")


def set_open(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"]    = float(hood)
    root["open_trunk"]   = float(trunk)
    root["steer_angle_deg"] = float(steer)
    # Явно обновляем dependency graph чтобы драйверы применились
    bpy.context.view_layer.update()


def hide_by_prefixes(prefixes, hide=True):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes):
            o.hide_render = hide


def hide_collections(col_names, hide=True):
    for cn in col_names:
        c = bpy.data.collections.get(cn)
        if c:
            c.hide_render = hide


def main():
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    only = set()
    if "--" in sys.argv:
        only = set(sys.argv[sys.argv.index("--") + 1:])
    def want(k):
        return (not only) or (k in only)

    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    root = bpy.data.objects["VW_Passat_B5_GP_Root"]
    cam_o, floor, under_lights = setup_studio_lighting()

    # 1. Экстерьер перед 3/4
    if want("01"):
        set_open(root, steer=-12.0)
        render_view(cam_o, (-4.1, 4.9, 1.52), (0.0, 0.05, 0.68), "01_exterior_front34.png", lens=50)

    # 2. Экстерьер зад 3/4
    if want("02"):
        set_open(root, steer=0.0)
        render_view(cam_o, (-4.0, -4.9, 1.52), (0.0, -0.10, 0.68), "02_exterior_rear34.png", lens=50)

    # 3. Чистый вид сбоку
    if want("03"):
        set_open(root, steer=0.0)
        render_view(cam_o, (-6.5, 0.0, 0.72), (0.0, 0.0, 0.72), "03_exterior_side_ortho.png", ortho_scale=5.3)

    # 4. ВСЕ 6 ПАНЕЛЕЙ ОТКРЫТЫ!
    if want("04"):
        set_open(root, fl=0.92, fr=0.92, rl=0.90, rr=0.90, hood=0.95, trunk=0.95)
        render_view(cam_o, (-4.7, 4.5, 2.25), (0.0, -0.05, 0.75), "04_all_6_open.png", lens=44)

    # 5. Интерьер Highline Sonnenbeige (кокпит)
    if want("05"):
        set_open(root, fl=0.95, fr=0.95, rl=0.0, rr=0.0, hood=0.0, trunk=0.0)
        render_view(cam_o, (0.04, -0.34, 1.05), (-0.12, 0.56, 0.72), "05_interior_cockpit.png", lens=21)

    # 6. Крупный план открытой водительской двери, дверной карты Highline и салона!
    if want("06"):
        set_open(root, fl=0.98, rl=0.90)
        render_view(cam_o, (-1.85, -0.58, 0.94), (-0.75, 0.25, 0.62), "06_door_card_closeup.png", lens=30)

    # 11. Обзор светлого скульптурного салона Highline (передние и задние кресла + дверные карты + торпедо напрямую!)
    if want("11"):
        set_open(root, fl=0.98, rl=0.98)
        render_view(cam_o, (-2.35, -1.65, 1.48), (0.05, -0.15, 0.65), "11_seats_salon_view.png", lens=36)

    # 7. Открытый моторный отсек 1.9 TDI PD
    if want("07"):
        set_open(root, hood=0.98)
        render_view(cam_o, (-1.15, 2.75, 1.55), (0.0, 1.62, 0.54), "07_engine_bay_open.png", lens=36)

    # 8. УЧЕБНЫЙ РАЗРЕЗ ДВС 1.9 TDI
    if want("08"):
        set_open(root)
        hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                          "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_Highline_Beige"], True)
        hide_by_prefixes(["Engine_Acoustic_Cover", "Engine_Cover_", "Engine_ValveCover",
                          "Engine_OilFiller_Cap", "Engine_PCV_Breather", "Turbo_OilFeed_Line",
                          "FuelFilter_To_Tandem_Hose", "Timing_Belt_UpperCover", "Timing_Belt_LowerCover",
                          "Engine_Block_Wall_L", "Engine_Block_Skirt_L", "Engine_Block_FrontWall",
                          "Engine_CylinderHead_SideWall_L", "Engine_CylinderBore_1", "Engine_CylinderBore_2",
                          "Engine_Block_FreezePlug_L_", "Engine_OilPan_", "Radiator_", "AC_Condenser",
                          "Aux_ElectricFan", "Viscous_Fan", "Coolant_", "ABS_", "PowerSteering_",
                          "Washer_", "Battery_", "Brake_", "ECU_", "Cabin_", "Intercooler_", "Boost_Pipe_",
                          "OilFilter_", "Diesel_FuelFilter", "Gearbox_01E_", "Alternator_", "Oil_Dipstick_",
                          "Engine_Left_AccessoryBracket", "AC_Compressor_", "Accessory_Crank_",
                          "Engine_Mount_", "Starter_Bellhousing_", "AirFilter_MountFoot_"], True)
        render_view(cam_o, (-0.72, 2.08, 0.78), (0.02, 1.74, 0.49), "08_engine_internals_cutaway.png", lens=44)

    # 9. УЧЕБНЫЙ РАЗРЕЗ СЦЕПЛЕНИЯ DMF И 6-МКПП 01E
    if want("09"):
        hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                          "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "09_Interior_Highline_Beige",
                          "06_Engine_19TDI_Externals", "07_Engine_19TDI_Internals"], True)
        hide_by_prefixes(["Gearbox_01E_"], True)
        render_view(cam_o, (-0.72, 1.15, 0.68), (0.0, 1.24, 0.34), "09_clutch_gearbox_cutaway.png", lens=44)

    # 10. ПОЛНЫЙ ВИД НА ДНИЩЕ СНИЗУ
    if want("10"):
        hide_collections(["01_Exterior_Body", "02_Closures_Openable", "03_Chassis_Underbody",
                          "04_Suspension_Steering_Brakes", "05_Wheels_Tires", "06_Engine_19TDI_Externals",
                          "07_Engine_19TDI_Internals", "08_Clutch_Gearbox_01E", "09_Interior_Highline_Beige"], False)
        for o in bpy.data.objects:
            o.hide_render = False
        floor.hide_render = True
        for ul in under_lights:
            ul.hide_render = False
        render_view(cam_o, (-1.85, -0.35, -3.65), (0.0, 0.0, 0.25), "10_underbody_full.png", lens=35, roll_up="Y")
    print("[render] Requested showcase & verification renders completed!")


if __name__ == "__main__":
    main()
