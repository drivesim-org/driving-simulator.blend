# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер (17 обязательных ракурсов!) для 12-метрового пригородного автобуса
Setra S 315 NF (1996, MultiClass 300, 2-дверный Überlandbus) · OM 457 hLA (R6 12.0L, 299 л.с.) · DriveSim Regional.

Все камеры масштабированы под длину 12.00 м и высоту 3.10 м, с огромным студийным полом 72×72 м!
Сохраняет PNG в renders/ и конвертирует все 17 веб-рендеров (JPEG, max width 1440, quality 88)
в /home/user/Documents/driving-simulator.blend/docs/assets/setra_s315nf/ со СТРОГИМИ именами файлов!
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
    # Дополнительная подсветка для днища, моторного отсека и кабины водителя
    ul1 = add_area("SC_UnderF", (0.0,  3.5, -3.6), (0.0,  3.5, 0.35), 1150, 4.5, 5.0)
    ul2 = add_area("SC_UnderM", (0.0,  0.0, -3.6), (0.0,  0.0, 0.35), 1150, 4.5, 5.0)
    ul3 = add_area("SC_UnderR", (0.0, -3.8, -3.6), (0.0, -3.8, 0.35), 1150, 4.5, 5.0)
    eng_l = add_area("SC_EngFill", (0.15, -7.25, 1.25), (0.05, -5.20, 0.72), 340, 2.4, 1.6)
    cab_l = add_area("SC_CabFill", (0.12,  4.25, 2.15), (-0.64,  5.26, 1.15), 150, 1.2, 1.2)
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
        if col.name in ("Showcase_Studio", "Setra_S315NF_1996"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(S.DOCS_ASSETS, exist_ok=True)
    root = bpy.data.objects["Setra_S315NF_Root"]
    cam, floor, under_lights, eng_l, cab_l = _setup_bus_showcase_studio()

    only_stems = None
    for arg in sys.argv:
        if arg.startswith("--only="):
            only_stems = set(arg.split("=", 1)[1].split(","))

    def snap(stem, loc, tgt, lens=42.0, ortho=False, ortho_scale=13.5, up_axis="Y"):
        if only_stems is not None and stem not in only_stems:
            return
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", up_axis).to_euler()
        png_path = os.path.join(S.RENDER_DIR, f"{stem}.png")
        jpg_path = os.path.join(S.DOCS_ASSETS, f"{stem}.jpg")
        scene = bpy.context.scene
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = png_path
        bpy.ops.render.render(write_still=True)
        # Сохраняем веб-JPEG (1440x864, quality 88) прямо в docs/assets/setra_s315nf/!
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 88
        bpy.data.images["Render Result"].save_render(filepath=jpg_path, scene=scene)
        scene.render.image_settings.file_format = "PNG"
        print(f"[RENDER] {stem}.jpg ({scene.render.resolution_x}x{scene.render.resolution_y}, {os.path.getsize(jpg_path)/1024:.1f} KB)")

    all_bus_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}

    # 01: Front 3/4 (левый борт со ступенчатой линией S 315 NF + культовый передок Setra (K) S E T R A + DriveSim Regional!)
    _set_pose(root, steer=18.0)
    snap("01_front34", (-11.1, 12.3, 3.20), (0.0, 0.15, 1.50), lens=42.0)

    # 02: Rear 3/4 (правый борт с 2 пригородными дверями + прямая корма Setra + 3-цветные фонари + спарка!)
    _set_pose(root)
    snap("02_rear34", (11.1, -12.3, 3.20), (0.0, -0.15, 1.50), lens=42.0)

    # 03: Side Ortho (полный 12.00 м профиль левого борта, подъём подоконника, кондиционер крыши, Driving School!)
    snap("03_side_ortho", (-17.6, 0.0, 1.55), (0.0, 0.0, 1.55), ortho=True, ortho_scale=13.6)

    # 04: All 6 Open (вид справа-спереди 3/4: открыты обе выносно-сдвижные двери + пандус + люки + передний люк + задняя крышка!)
    _set_pose(root, fl=1.0, fr=1.0, rl=1.0, rr=0.85, hood=0.95, trunk=1.0, steer=-15.0)
    snap("04_all_6_open", (11.5, 11.9, 3.55), (0.20, -0.10, 1.50), lens=38.0)

    # 05 & 06: Front Ortho & Rear Ortho (целиком по высоте 3.10 м с чистыми полями!)
    _set_pose(root)
    snap("05_front_ortho", (0.0,  16.8, 1.56), (0.0,  5.8, 1.56), ortho=True, ortho_scale=6.25)
    snap("06_rear_ortho",  (0.0, -16.8, 1.56), (0.0, -5.8, 1.56), ortho=True, ortho_scale=6.25)

    # 07: Headlight macro (фирменная фара Setra с широкой оранжевой полосой сверху + трапеция (K) S E T R A + UL S 315!)
    snap("07_headlight", (1.35, 8.35, 0.90), (0.35, 5.94, 0.66), lens=44.0)

    # 08: Taillight macro (горизонтальный ступенчатый 3-цветный фонарь Setra + S E T R A / S 315 NF + номер UL S 315!)
    snap("08_taillight", (1.45, -8.45, 1.15), (0.36, -5.96, 0.96), lens=42.0)

    # 09: Wheel & Brake macro (22.5" колесо 295/80 R22.5 Ø 1.04 м, 10 хром-гаек, хром-кольцо Setra + диск Ø430 мм!)
    _set_pose(root, steer=24.0)
    snap("09_wheel_brake", (-3.25, 4.18, 0.62), (-1.03, 3.35, 0.52), lens=50.0)

    # 10: Setra MultiClass Driver Cockpit (полукруглая панель, руль Setra с (K), приборка 0..125 + 10 bar, касса, TÜR 1-2!)
    _set_pose(root, fl=1.0, rr=0.85)
    cab_l.hide_render = False
    snap("10_cockpit", (-0.18, 4.30, 1.66), (-0.56, 5.26, 1.18), lens=23.0)
    cab_l.hide_render = True

    # 11: Door portal & mechanism (средняя двустворчатая выносно-сдвижная дверь Door 2 открыта + пандус + компостер!)
    _set_pose(root, fr=1.0)
    snap("11_door_card", (3.75, 1.18, 1.42), (0.72, -0.14, 1.10), lens=32.0)

    # 12: Suburban passenger salon (43 высоких кресла Setra с хром-дугами, багажные полки, серо-синие поручни!)
    _set_pose(root, fl=1.0, fr=1.0)
    snap("12_seats_salon", (0.04, 4.05, 1.68), (-0.04, -2.80, 1.22), lens=21.0)

    # 13: Rear engine bay open (вид сзади в открытый моторный отсек горизонтального OM 457 hLA!)
    _set_pose(root, trunk=1.0)
    eng_l.hide_render = False
    snap("13_trunk_open", (0.72, -8.15, 0.90), (0.04, -5.32, 0.68), lens=36.0)

    # 14: Close-up OM 457 hLA (горизонтальный 12L блок, ремни, 2 генератора 28V, турбина, синие патрубки интеркулера!)
    snap("14_engine_bay", (0.58, -6.92, 0.78), (0.06, -5.22, 0.62), lens=40.0)
    eng_l.hide_render = True

    # 15: Educational Cutaway of horizontal 6-cyl OM 457 hLA (R6 12.0L, 6 поршней Ø128, 6 шатунов, 24V, 6 PLD!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_OM457_hLA_12L"})
    hide_eng = [
        "Engine_OM457_Block", "Engine_OM457_Crankcase", "Engine_OM457_OilPan",
        "Engine_OM457_CylHead_24V", "Engine_OM457_ValveCover_Base", "Engine_OM457_ValveCover_Plate",
        "Engine_OM457_OilFillerNeck", "Engine_OM457_OilFillerCap",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner", "Cyl5_Liner", "Cyl6_Liner",
    ]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway", (0.18, -6.55, 1.52), (-0.04, -5.22, 0.60), lens=42.0)

    # 16: Educational Cutaway of ZF Ecomat / S 6-1600 Transmission (TC + 3 planetary sets + ZF Intarder!)
    _set_collections_visible({"08_Drivetrain_Gearbox_ZF_Ecomat"})
    hide_gbx = [
        "Gearbox_Bellhousing", "Gearbox_MainCase", "Gearbox_RetarderCase", "Gearbox_OilSump",
        "Gearbox_FrameMount_-0.22", "Gearbox_FrameMount_+0.22",
    ]
    for nm in hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (-1.40, -3.42, 0.98), (-0.34, -4.12, 0.545), lens=44.0)

    # 17: Full 12-meter orthographic underbody (Kässbohrer spaceframe, ZF RL 75 E front independent + 2 air springs,
    # 350L aluminum tank, 4 blue air tanks, ZF AV 132 portal rear axle + 4 air springs, dual rear wheels, OM 457!)
    _set_collections_visible(all_bus_cols)
    for nm in hide_eng + hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody", (0.0, 0.0, -9.90), (0.0, 0.0, 0.35), ortho=True, ortho_scale=13.4, up_axis="X")

    print(f"\n[DONE] Rendered all 17 Setra S 315 NF showcase images -> {S.DOCS_ASSETS}")


if __name__ == "__main__":
    main()
