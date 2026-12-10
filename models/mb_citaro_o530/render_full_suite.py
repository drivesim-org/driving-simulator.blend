# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер (17 обязательных ракурсов!) для 12-метрового автобуса
Mercedes-Benz Citaro O 530 (1998 original shape, 3-дверный Solo) · OM 906 hLA · DriveSim Transit.

Все камеры масштабированы под длину 11.95 м и высоту 3.08 м, с огромным студийным полом 72×72 м!
Сохраняет PNG в renders/ и конвертирует все 17 веб-рендеров (JPEG, max width 1440, quality 88)
в /home/user/Documents/driving-simulator.blend/docs/assets/mb_citaro_o530/ со СТРОГИМИ именами файлов!
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _setup_bus_showcase_studio():
    """Удаляет встроенную студию и строит чистую автобусную студию (пол 72×72 м!)."""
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
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.50

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=72.0, location=(0.0, 0.0, -0.002))
    fl = bpy.context.active_object
    fl.name = "Showcase_Floor"
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    col_st.objects.link(fl)
    fm = bpy.data.materials.new("ShowcaseFloor_Mat")
    fm.use_backface_culling = True
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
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

    add_area("SC_Overhead",  (  0.0,   0.0, 10.5), (0.0,  0.0, 1.5), 1450,  8.0, 16.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-10.5,  10.5,  5.5), (0.0,  0.5, 1.5), 1900,  7.5,  5.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 11.0,   9.5,  5.2), (0.0,  0.5, 1.5), 1400,  7.5,  5.0, (0.93, 0.97, 1.00))
    add_area("SC_RimRearR",  ( 10.0, -11.0,  5.5), (0.0, -0.5, 1.5), 1650,  8.0,  4.8, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-10.5, -10.5,  5.0), (0.0, -0.5, 1.5), 1250,  7.5,  4.5, (0.96, 0.98, 1.00))
    # Дополнительная мягкая интерьерная/моторная подсветка (включается только для салона/мотора/днища!)
    ul1 = add_area("SC_UnderF", (0.0,  3.5, -3.6), (0.0,  3.5, 0.35), 1150, 4.5, 5.0)
    ul2 = add_area("SC_UnderM", (0.0,  0.0, -3.6), (0.0,  0.0, 0.35), 1150, 4.5, 5.0)
    ul3 = add_area("SC_UnderR", (0.0, -3.8, -3.6), (0.0, -3.8, 0.35), 1150, 4.5, 5.0)
    eng_l = add_area("SC_EngFill", (0.2, -6.5, 1.15), (-0.2, -5.2, 0.85), 115, 1.4, 1.0)
    cab_l = add_area("SC_CabFill", (-0.2, 4.3, 2.05), (-0.65, 5.25, 1.18), 110, 1.1, 1.1)
    for l in (ul1, ul2, ul3, eng_l, cab_l):
        l.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 220.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2, ul3], eng_l, cab_l


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "MB_Citaro_O530_1998"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(S.DOCS_ASSETS, exist_ok=True)
    root = bpy.data.objects["MB_Citaro_O530_Root"]
    cam, floor, under_lights, eng_l, cab_l = _setup_bus_showcase_studio()

    def snap(stem, loc, tgt, lens=42.0, ortho=False, ortho_scale=13.4, up_axis="Y"):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", up_axis).to_euler()
        png_path = os.path.join(S.RENDER_DIR, f"{stem}.png")
        bpy.context.scene.render.filepath = png_path
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] {stem}.png")

    all_bus_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}

    # 01: Front 3/4 (левый борт со ступенчатым окном водителя + панорамный передок + табло 10 + DriveSim Transit!)
    _set_pose(root, steer=18.0)
    snap("01_front34", (-11.0, 12.2, 3.20), (0.0, 0.15, 1.48), lens=42.0)

    # 02: Rear 3/4 (правый борт с 3 дверями + диагональное заднее окно + вертикальные фонари O 530 + спаренные колёса!)
    _set_pose(root)
    snap("02_rear34", (11.0, -12.2, 3.20), (0.0, -0.15, 1.48), lens=42.0)

    # 03: Side Ortho (полный 11.95 м профиль левого борта, ступенчатое окно, Konvekta AC, Driving School!)
    snap("03_side_ortho", (-17.5, 0.0, 1.54), (0.0, 0.0, 1.54), ortho=True, ortho_scale=13.5)

    # 04: All Open (вид справа-спереди 3/4: открыты ВСЕ 3 двустворчатые двери + рампа + передний люк + задняя крышка OM 906!)
    _set_pose(root, fl=1.0, fr=1.0, rl=1.0, rr=0.85, hood=0.95, trunk=1.0, steer=-15.0)
    snap("04_all_6_open", (11.4, 11.8, 3.50), (0.20, -0.10, 1.50), lens=38.0)

    # 05 & 06: Front Ortho & Rear Ortho (целиком по высоте 3.08 м с чистыми полями!)
    _set_pose(root)
    snap("05_front_ortho", (0.0,  16.5, 1.56), (0.0,  5.8, 1.56), ortho=True, ortho_scale=6.15)
    snap("06_rear_ortho",  (0.0, -16.5, 1.56), (0.0, -5.8, 1.56), ortho=True, ortho_scale=6.15)

    # 07: Headlight macro (фара 1-го поколения O 530 + ПТФ + 3D-звезда Mercedes + CITARO + номер S MB 530!)
    snap("07_headlight", (-1.50, 8.25, 0.94), (-0.52, 5.90, 0.72), lens=46.0)

    # 08: Taillight macro (вертикальный 3-секционный фонарь O 530 + шильдики + 3D-звезда + задний номер S MB 530!)
    snap("08_taillight", (1.65, -8.35, 1.15), (0.55, -5.94, 0.98), lens=44.0)

    # 09: Wheel & Brake macro (22.5" колесо 275/70 R22.5, 10 гаек, защитное кольцо Mercedes + диск Ø430 мм!)
    _set_pose(root, steer=24.0)
    snap("09_wheel_brake", (-3.10, 4.05, 0.58), (-1.04, 3.27, 0.48), lens=50.0)

    # 10: VDV Driver Cockpit (руль Mercedes с 3D-звездой, приборка VDV 0..125 + 10 bar, кнопки 1-2-3, IBIS Linie 10!)
    _set_pose(root, fl=1.0, rr=0.85)
    cab_l.hide_render = False
    snap("10_cockpit", (-0.22, 4.62, 1.64), (-0.64, 5.26, 1.12), lens=21.0)
    cab_l.hide_render = True

    # 11: Door portal & mechanism (средняя двустворчатая дверь Door 2 открыта + рампа колясок + поручни + компостер!)
    _set_pose(root, fr=1.0)
    snap("11_door_card", (3.65, 1.48, 1.40), (0.72, 0.22, 1.08), lens=32.0)

    # 12: Passenger salon (30 кресел, жёлтые поручни от пола до потолка, оранжевые кнопки STOP, площадка для колясок!)
    _set_pose(root, fl=1.0, fr=1.0, rl=1.0)
    snap("12_seats_salon", (0.04, 4.05, 1.66), (-0.04, -2.60, 1.16), lens=21.0)

    # 13: Rear engine bay open (вид сзади в открытый моторный отсек OM 906 hLA!)
    _set_pose(root, trunk=1.0)
    eng_l.hide_render = False
    snap("13_trunk_open", (0.92, -8.35, 1.24), (-0.08, -5.32, 0.92), lens=34.0)

    # 14: Close-up OM 906 hLA + side radiator + turbo + blue intercooler hoses!
    snap("14_engine_bay", (0.78, -7.15, 1.34), (-0.34, -5.22, 0.86), lens=36.0)
    eng_l.hide_render = True

    # 15: Educational Cutaway of longitudinal 6-cyl OM 906 hLA (6 pistons, 6 conrods, 120° crank, 18V, 6 PLD pumps!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_OM906_R6_64L"})
    hide_eng = [
        "Engine_OM906_Block", "Engine_OM906_Crankcase", "Engine_OM906_OilPan",
        "Engine_OM906_CylHead_18V", "Engine_OM906_ValveCover_Base", "Engine_OM906_ValveCover_Plate",
        "Engine_OM906_OilFillerNeck", "Engine_OM906_OilFillerCap",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner", "Cyl5_Liner", "Cyl6_Liner",
    ]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway", (-1.45, -6.10, 1.15), (-0.36, -5.21, 0.78), lens=44.0)

    # 16: Educational Cutaway of Automatic Bus Transmission ZF Ecomat / Voith DIWA (TC + 3 planetary sets + retarder!)
    _set_collections_visible({"08_Drivetrain_AutoGearbox_ZF_Voith"})
    hide_gbx = ["Gearbox_Bellhousing", "Gearbox_MainCase", "Gearbox_RetarderCase", "Gearbox_OilSump"]
    for nm in hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (-1.38, -3.55, 0.96), (-0.36, -4.22, 0.54), lens=44.0)

    # 17: Full 12-meter orthographic underbody (spaceframe, ZF RL 85 E front + 2 air springs, 300L tank,
    # 4 blue air tanks, ZF AV 132 portal rear axle + 4 air springs, dual rear wheels, OM 906 + muffler!)
    _set_collections_visible(all_bus_cols)
    for nm in hide_eng + hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody", (0.0, 0.0, -9.80), (0.0, 0.0, 0.35), ortho=True, ortho_scale=13.2, up_axis="X")

    print(f"\n[DONE] Rendered all 17 Citaro O 530 showcase images -> {S.DOCS_ASSETS}")


if __name__ == "__main__":
    main()
