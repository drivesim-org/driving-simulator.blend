# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер 3-осного вездеходного телескопического автокрана 6×6 (50 т,
`generic_mobile_crane`) в окрасе DriveSim Heavy — СТРОГО 17 веб-рендеров
(JPEG, 1440×864, quality 88) в `/home/user/Documents/driving-simulator.blend/docs/assets/generic_mobile_crane/`.

Большой студийный пол 70×70 м и камеры отмасштабированы под полную транспортную длину 11.10 м
и полностью развёрнутое рабочее положение в 04_all_6_open.jpg (высота стрелы ~11.8 м, размах опор 5.4 м!).
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _setup_showcase_studio():
    """Заменяет встроенную студию эталонной студией 70×70 м с софтбоксами под автокран 50 т."""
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
    scene.view_settings.exposure = -0.50

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0.0, 0.0, -0.002))
    fl = bpy.context.active_object
    fl.name = "Showcase_Floor"
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    col_st.objects.link(fl)
    fm = bpy.data.materials.new("ShowcaseFloor_Mat")
    fm.use_backface_culling = True
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.17, 0.19, 0.22, 1.0)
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

    add_area("SC_Overhead",  (  0.0,   0.0, 15.0), (0.0,  0.0, 2.2), 1550, 9.5, 16.5, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-11.0,  11.0,  6.8), (0.0,  0.4, 2.2), 1450, 7.8,  6.8, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 11.0,  10.0,  6.2), (0.0,  0.2, 2.2),  980, 7.2,  5.8, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 10.0, -11.5,  6.6), (0.0, -0.8, 2.2), 1250, 7.6,  5.8, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-10.0, -10.5,  6.0), (0.0, -0.8, 2.0),  920, 7.2,  5.2, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.8, -3.8), (0.0,  1.8, 0.7), 720, 5.2, 6.8)
    ul2 = add_area("SC_UnderR", (0.0, -2.8, -3.8), (0.0, -2.8, 0.7), 720, 5.2, 6.8)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 260.0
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
    root.update_tag()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current + 1)
    bpy.context.view_layer.update()


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "Generic_Mobile_Crane_50t"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Generic_Mobile_Crane_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    only_env = os.environ.get("ONLY_SHOTS", "").strip()
    only_set = {s.strip() for s in only_env.split(",") if s.strip()} if only_env else None

    def snap(fname, loc, tgt, lens=40.0, ortho=False, ortho_scale=12.0, up_axis="Y"):
        if only_set is not None and fname not in only_set:
            return
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", up_axis).to_euler()
        out_path = os.path.join(S.DOCS_ASSETS_DIR, fname)
        bpy.context.scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)

    # 01: Геройский 3/4 спереди-слева — весь 11.10 м вездеходный автокран 6×6 в транспортном положении!
    _set_pose(root, steer=18.0)
    snap("01_front34.jpg",     (-11.20, 10.60, 3.85), ( 0.00,  0.05, 1.92), lens=38.0)

    # 02: 3/4 сзади-справа — весь кран, противовесы 50t, задняя оптика, красно-белый бампер, стрела!
    _set_pose(root)
    snap("02_rear34.jpg",      ( 11.40,-10.80, 4.05), ( 0.00, -0.20, 1.95), lens=38.0)

    # 03: Ортографический профиль слева — вся длина 11.10 м целиком в кадре!
    snap("03_side_ortho.jpg",  (-20.00,  0.00, 1.85), ( 0.00,  0.00, 1.85), ortho=True, ortho_scale=12.60)

    # 04: ШОУСТОППЕР! Полностью развёрнут в рабочее положение: 4 аутригера на земле, башня +35°,
    #     стрела +48° + 2 выдвижные секции + крюкоблок на стальном тросе + открыты двери и моторный капот!
    _set_pose(root, fl=1.0, fr=1.0, rl=1.0, rr=1.0, hood=1.0, trunk=1.0, steer=0.0)
    snap("04_all_6_open.jpg",  (-22.20, 14.50, 7.10), (-1.15, -0.45, 6.05), lens=28.0)

    # 05: Фронтальный орто-вид (низкая кабина, Driving School, 2 маячка, DS CR 500, оголовок стрелы и крюк целиком!)
    _set_pose(root)
    snap("05_front_ortho.jpg", (  0.00, 14.50, 1.85), ( 0.00,  3.80, 1.85), ortho=True, ortho_scale=7.10)

    # 06: Задний орто-вид (шевронный бампер, европейские фонари, DS CR 500, противовесы 50t целиком!)
    snap("06_rear_ortho.jpg",  (  0.00,-14.50, 1.85), ( 0.00, -5.00, 1.85), ortho=True, ortho_scale=7.10)

    # 07: Крупный план передка: прямоугольная блок-фара, ПТФ, красно-белый бампер, проушина, DS CR 500 и DriveSim Heavy!
    snap("07_headlight.jpg",   ( -1.55,  6.25, 1.25), (-0.28,  3.88, 1.05), lens=44.0)

    # 08: Крупный план задней оптики: 4-секционный фонарь с защитной решёткой, шевроны, DS CR 500 и DriveSim Heavy 50t!
    snap("08_taillight.jpg",   (  1.65, -7.85, 1.18), ( 0.35, -5.52, 0.98), lens=44.0)

    # 09: Крупный план вездеходного колеса 16.00 R25 (Ø1.36 м) с 3D-протектором, 10-шпилечным диском, планетаркой и тормозом!
    _set_pose(root, steer=-24.0)
    snap("09_wheel_brake.jpg", ( -3.35,  2.75, 0.98), (-1.00,  1.35, 0.72), lens=42.0)

    # 10: Кокпит нижней кабины водителя шасси (руль, светящаяся приборка 6×6 и все 12 LED-кнопок блокировок дифференциалов!)
    _set_pose(root, fl=1.0, fr=1.0)
    snap("10_cockpit.jpg",     ( -0.18,  2.40, 2.08), (-0.34,  3.42, 1.84), lens=21.0)

    # 11: ВЕРХНЯЯ КАБИНА КРАНОВЩИКА (открытая сдвижная дверь, кресло, 2 джойстика, E-Stop и 100% открытый экран LIC/LMI '50t · RADIUS 6.5m'!)
    _set_pose(root, fl=1.0)
    snap("11_door_card.jpg",   ( -2.06, -2.02, 2.86), (-0.70, -1.16, 2.52), lens=26.0)

    # 12: Вид в обе кабины + зубчатый поворотный круг (ОПУ) и противовесы башни!
    _set_pose(root, fl=1.0, fr=1.0, hood=0.40)
    snap("12_seats_salon.jpg", ( -5.20,  3.80, 3.30), (-0.35,  0.15, 2.10), lens=28.0)

    # 13: Крупный план поворотной платформы: ГРУЗОВАЯ ТРОСОВАЯ ЛЕБЁДКА с намоткой каната, плиты противовеса, гидроцилиндр подъёма и ОПУ!
    _set_pose(root, trunk=0.58, hood=0.30)
    snap("13_trunk_open.jpg",  (  4.20, -6.20, 4.95), (-0.10, -3.45, 2.78), lens=35.0)

    # 14: Открытый 2-створчатый моторный отсек сверху-спереди (6-цил. дизель 10.5L + 3 кобальтово-синих гидронасоса крана + радиатор!)
    _set_pose(root, hood=1.0)
    snap("14_engine_bay.jpg",  (  1.05,  1.15, 3.25), ( 0.12, -0.45, 1.56), lens=34.0)

    # 15: Учебный разрез 6-цил. рядного дизеля 10.5L (6 поршней, шатуны, коленвал, ГРМ, клапаны, турбокомпрессор!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_105L_I6_Diesel"})
    hide_eng = [
        "Engine_Block_LeftWall", "Engine_Block_FrontTimingCover", "Engine_OilSump",
        "Engine_CylinderHead_Main", "Engine_ValveCover", "Engine_ValveCover_Plaque",
        "Engine_OilFillerCap", "Engine_IntakeManifold",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner", "Cyl5_Liner", "Cyl6_Liner",
        "Engine_IntakeRunner_1", "Engine_IntakeRunner_2", "Engine_IntakeRunner_3",
        "Engine_IntakeRunner_4", "Engine_IntakeRunner_5", "Engine_IntakeRunner_6",
        "Engine_MountArm_+0.34_-1", "Engine_MountArm_-0.34_-1",
        "Engine_MountArm_+0.34_+1", "Engine_MountArm_-0.34_+1",
    ]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway.jpg", (-1.35,  0.52, 2.02), (0.06, -0.40, 1.50), lens=42.0)

    # 16: Учебный разрез КПП + раздаточной коробки 6×6 с межосевым дифференциалом и коробки отбора мощности (PTO)!
    _set_collections_visible({"08_TransferCase_6x6_PTO"})
    for nm in ("Gbx_ClutchBellhousing", "Gbx_MainCase_LeftCover", "Transfer_Case_LeftCover",
               "PTO_Case_OuterCover", "Transfer_FrameCrossMount_-1.38", "Transfer_FrameCrossMount_-1.92"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway.jpg", (-1.58, -0.88, 1.54), (0.04, -1.62, 1.06), lens=38.0)

    # 17: Полное 3-осное полноприводное шасси 6×6 снизу (3 моста, 3 кардана, раздатка, гидроподвеска, рама и 4 балки аутригеров!)
    all_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_cols)
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Showcase_"):
            o.hide_render = False
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody.jpg", (0.00, -0.82, -12.00), (0.00, -0.82, 0.70),
         ortho=True, ortho_scale=10.60, up_axis="X")

    print(f"[SHOWCASE] Rendered all 17 web JPEG images to {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
