# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер классического европейского трактора 4WD с двухосным самосвальным прицепом
(`generic_tractor_trailer`) — СТРОГО 17 веб-рендеров (JPEG, 1440x864, quality 88)
в `/home/user/Documents/driving-simulator.blend/docs/assets/generic_tractor_trailer/`.

Студийный пол 56x56 м и камеры масштабированы под полную длину автопоезда 9.84 м!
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
    """Удаляет встроенную студию и строит эталонную студию шоукейса (56x56 м) под автопоезд 9.84 м."""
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
    scene.view_settings.exposure = -0.52

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=56.0, location=(0.0, 0.0, -0.002))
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

    add_area("SC_Overhead",  ( 0.0,  0.0, 9.4), (0.0,  0.0, 1.5), 820, 7.2, 13.5, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-8.2,  8.6, 4.8), (0.0,  0.8, 1.4), 1020, 6.2, 5.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 8.4,  7.6, 4.4), (0.0,  0.6, 1.4), 680, 5.8,  4.4, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 7.6, -9.4, 4.8), (0.0, -0.8, 1.4), 860, 6.2,  4.4, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-7.6, -8.6, 4.2), (0.0, -0.8, 1.3), 660, 5.8,  4.0, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  2.5, -3.2), (0.0,  2.5, 0.7), 620, 4.8, 6.0)
    ul2 = add_area("SC_UnderR", (0.0, -2.5, -3.2), (0.0, -2.5, 0.7), 620, 4.8, 6.0)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 220.0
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


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "Generic_Tractor_Trailer"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Generic_Tractor_Trailer_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=40.0, ortho=False, ortho_scale=11.0, up_axis="Y"):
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

    # 01: Геройский 3/4 спереди-слева — ВЕСЬ автопоезд 9.84 м целиком (трактор 4WD + дышло + прицеп!)
    _set_pose(root, steer=18.0)
    snap("01_front34.jpg",     (-9.40,  9.20, 3.35), ( 0.00, -0.15, 1.38), lens=38.0)

    # 02: 3/4 сзади-справа — ВЕСЬ автопоезд целиком (прицеп с SMV/40/DS AG 400 + выхлоп и кабина трактора!)
    _set_pose(root)
    snap("02_rear34.jpg",      ( 9.50, -9.60, 3.35), ( 0.00,  0.15, 1.38), lens=38.0)

    # 03: Ортографический профиль слева — ВЕСЬ 9.84 м автопоезд идеально вписан в кадр!
    snap("03_side_ortho.jpg",  (-16.00, 0.00, 1.52), ( 0.00,  0.00, 1.52), ortho=True, ortho_scale=11.20)

    # 04: ШОУСТОППЕР! Открыты обе двери кабины, поднят капот над дизелем, ОПРОКИНУТ кузов прицепа на 38° и открыт задний борт!
    _set_pose(root, fl=0.90, fr=0.90, rl=0.35, rr=0.35, hood=1.0, trunk=1.0, steer=-15.0)
    snap("04_all_6_open.jpg",  (-10.80, 6.20, 3.65), ( 0.00, -0.15, 1.72), lens=35.0)

    # 05: Фронтальный орто-вид (балластные грузы, передняя маска DriveSim Agri, ROPS, маячок, Driving School, зелёный DS AG 400)
    _set_pose(root)
    snap("05_front_ortho.jpg", ( 0.00, 11.50, 1.62), ( 0.00,  3.80, 1.62), ortho=True, ortho_scale=5.90)

    # 06: Задний орто-вид (самосвальный прицеп, SMV, 40, DriveSim.org · DriveSim Agri, европейская оптика, DS AG 400)
    snap("06_rear_ortho.jpg",  ( 0.00,-11.50, 1.60), ( 0.00, -4.50, 1.60), ortho=True, ortho_scale=5.85)

    # 07: Крупный план передка: прямоугольные фары, 3D-эмблема DriveSim Agri, 8 чугунных балластов и зелёный DS AG 400!
    snap("07_headlight.jpg",   (-1.55,  6.55, 1.55), (-0.08,  4.58, 1.24), lens=44.0)

    # 08: Крупный план задней оптики прицепа: 3-секционный фонарь, треугольный катафот, SMV, 40, зерновой шибер и DS AG 400!
    snap("08_taillight.jpg",   ( 1.65, -7.15, 1.28), ( 0.12, -4.90, 1.06), lens=40.0)

    # 09: Крупный план огромного заднего тракторного колеса Ø1.62 м с 3D-протектором «ёлочка» и бортового планетарного редуктора!
    _set_pose(root)
    snap("09_wheel_brake.jpg", (-2.95,  2.85, 1.05), (-0.92,  1.54, 0.82), lens=38.0)

    # 10: Кокпит трактора ROPS (руль с шаром-крутилкой, тахометр/моточасы, раздельные тормоза L/R, рычаги КПП и гидрораспределителя!)
    _set_pose(root, fl=0.95, fr=0.95)
    snap("10_cockpit.jpg",     (-0.14,  1.72, 2.34), ( 0.06,  2.60, 1.94), lens=23.0)

    # 11: Проём и 3-ступенчатая лестница входа в кабину + гидравлические рычаги, правая консоль и задняя навеска!
    snap("11_door_card.jpg",   (-2.95,  2.65, 1.58), ( 0.00,  2.15, 1.48), lens=30.0)

    # 12: Кабина ROPS с подвесным креслом тракториста, откидным пассажирским сиденьем и задним обзором на сцепку/прицеп!
    _set_pose(root, fl=1.0, fr=1.0)
    snap("12_seats_salon.jpg", (-2.45,  2.65, 2.42), ( 0.12,  1.68, 1.82), lens=26.0)

    # 13: Крупный план задней 3-точечной навески (2 гидроцилиндра, нижние тяги, ВОМ), дышла, поворотного круга и открытого прицепа!
    _set_pose(root, trunk=0.62)
    snap("13_trunk_open.jpg",  ( 3.45, -1.60, 2.35), ( 0.00, -0.35, 1.25), lens=28.0)

    # 14: Крупный план продольного 4-цил. тракторного дизеля 4.5L с вертикальной выхлопной трубой, радиатором и ТНВД под поднятым капотом!
    _set_pose(root, hood=1.0)
    snap("14_engine_bay.jpg",  (-2.15,  4.70, 2.02), ( 0.15,  3.65, 1.32), lens=28.0)

    # 15: Учебный разрез 4-цил. тракторного дизеля (4 поршня, коленвал, распредвал, шестерни ГРМ, рядный ТНВД Bosch!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_45L_Diesel"})
    hide_eng = [
        "Engine_Block_LeftWall", "Engine_Block_FrontTimingCover", "Engine_OilSump",
        "Engine_CylinderHead_Main", "Engine_ValveCover", "Engine_ValveCover_Plaque",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner",
    ]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway.jpg", (-1.18, 4.48, 1.44), (0.00, 3.74, 1.06), lens=42.0)

    # 16: Разрез тракторной 16-КПП с делителем, реверсом, конической главной передачей, раздаткой 4WD и валом ВОМ (PTO)!
    _set_collections_visible({"08_Tractor_Gearbox_PTO"})
    for nm in ("Gbx_ClutchBellhousing", "Gbx_MainHousing_Case", "Gbx_RearDiffConnector"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway.jpg", (-2.15, 2.30, 1.45), (0.00, 2.22, 0.80), lens=34.0)

    # 17: Полное днище ВЕСЬ автопоезд (безрамный чугунный остов, кардан 4WD, задний мост с планетарками, дышло, поворотный круг и 2 оси прицепа!)
    all_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_cols)
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Showcase_"):
            o.hide_render = False
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody.jpg", (0.00, 0.00, -10.50), (0.00, 0.00, 0.60),
         ortho=True, ortho_scale=11.00, up_axis="X")

    print(f"[SHOWCASE] Rendered all 17 web JPEG images to {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
