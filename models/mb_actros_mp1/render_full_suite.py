# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер Mercedes-Benz Actros MP1 (1996, 1843 LS 4x2 MegaSpace / L-Cab) —
СТРОГО 17 веб-рендеров (JPEG, 1440x864, quality 88) в /home/user/Documents/driving-simulator.blend/docs/assets/mb_actros_mp1/
(а также локально в renders/).

Все камеры точно масштабированы под габариты седельного тягача (L=5.98 м, W=2.50 м, H=3.65 м):
01_front34.jpg      — Геройский 3/4 спереди-слева (Polarweiß, решётка Actros MP1, 3 дефлектора, Driving School)
02_rear34.jpg       — 3/4 сзади-справа (седло JOST, 600л бак, двускатная спарка, DriveSim.org, спиральные шланги)
03_side_ortho.jpg   — Ортографический профиль слева (вся длина 5.98 м x 3.65 м)
04_all_6_open.jpg   — ОТКИНУТАЯ ВПЕРЁД НА 52° КАБИНА + открытые двери + люки + поднятая решётка + открытый V6 OM 501 LA!
05_front_ortho.jpg  — Фронтальный орто-вид (симметрия решётки, 3D-звезда, 1843, ACTROS, дефлекторы, козырёк)
06_rear_ortho.jpg   — Задний орто-вид (двускатные спарки, задняя стенка DriveSim.org, 3-цветные фонари, S MB 184)
07_headlight.jpg    — Крупный план угла: решётка, 3D-звезда, 3 дефлектора-жабры, 2-ярусная оптика, 3 ступеньки
08_taillight.jpg    — Крупный план задней оптики: 3-цветный 6-секционный фонарь Hella, брызговик, балка, S MB 184
09_wheel_brake.jpg  — Крупный план грузового колеса 315/80 R22.5, защитного кольца гаек, диска Ø430 мм и камеры Telligent
10_cockpit.jpg      — Кокпит Actros MP1: 4-спицевый руль со звездой, приборка Telligent 1843, джойстик на подлокотнике!
11_door_card.jpg    — Крупный план открытой левой двери: дверная карта Actros MP1 + порог и 3 ступеньки
12_seats_salon.jpg  — Высокий салон L-Cab: 2 пневмокресла на гофрах + джойстик Telligent + широкая спальная полка (Liege)!
13_trunk_open.jpg   — Крупный план седельно-сцепного устройства JOST Fifth Wheel, Catwalk, спиральных шлангов и пневмобаллонов!
14_engine_bay.jpg   — Крупный план V6 OM 501 LA при откинутой кабине (6 крышек MERCEDES-BENZ V6, турбина, интеркулер, вентилятор)
15_engine_cutaway.jpg  — Учебный разрез 90° V6 OM 501 LA (6 поршней Ø130 мм, 6 шатунов, коленвал, 24 клапана, PLD!)
16_gearbox_cutaway.jpg — Учебный разрез сцепления Ø430 мм + 16-МКПП Mercedes G210/G240 Telligent + планетарка!
17_underbody.jpg    — Полный ортографический вид снизу (лестничная рама, V6 + КПП, кардан, мост HL6 на 4 подушках, спарки!)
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
    """Удаляет встроенную студию и строит эталонную студию шоукейса для Actros MP1 (L=5.98 м, H=3.65 м)."""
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

    bpy.ops.mesh.primitive_plane_add(size=54.0, location=(0.0, 0.0, -0.002))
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

    add_area("SC_Overhead",  ( 0.0,  0.2, 8.4), (0.0,  0.0, 1.6), 540, 6.5, 8.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-6.8,  5.8, 4.4), (0.0,  0.2, 1.6), 720, 5.2, 4.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 7.0,  5.2, 4.0), (0.0,  0.2, 1.6), 460, 4.8, 3.6, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 5.4, -7.2, 4.4), (0.0, -0.4, 1.5), 560, 5.4, 3.4, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-5.8, -6.6, 3.8), (0.0, -0.4, 1.4), 420, 5.0, 3.2, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.6, -2.6), (0.0,  1.6, 0.7), 440, 4.2, 4.2)
    ul2 = add_area("SC_UnderR", (0.0, -1.6, -2.6), (0.0, -1.6, 0.7), 440, 4.2, 4.2)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 180.0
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
        if col.name in ("Showcase_Studio", "MB_Actros_MP1_1996_1843"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    root = bpy.data.objects["MB_Actros_MP1_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=40.0, ortho=False, ortho_scale=6.8, up_axis="Y"):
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

    # 01: Геройский 3/4 спереди-слева (Polarweiß, решётка Actros MP1, дефлекторы, Driving School, колёса +14°!)
    _set_pose(root, steer=14.0)
    snap("01_front34.jpg",     (-6.60,  6.50, 2.75), ( 0.00,  0.08, 1.65), lens=38.0)

    # 02: Ракурс 3/4 сзади-справа (седло JOST, 600л бак, двускатные спарки, задняя стенка DriveSim.org!)
    _set_pose(root)
    snap("02_rear34.jpg",      ( 6.60, -6.70, 2.75), ( 0.00, -0.15, 1.52), lens=38.0)

    # 03: Боковой орто-профиль слева (вся длина 5.98 м x высота 3.65 м идеально вписана!)
    snap("03_side_ortho.jpg",  (-10.50, 0.00, 1.82), ( 0.00,  0.00, 1.82), ortho=True, ortho_scale=7.15)

    # 04: ШОУСТОППЕР! Откинутая вперёд на 52° кабина + открытые двери + люки + поднятая решётка -> ОТКРЫТЫЙ V6 OM 501 LA!
    _set_pose(root, fl=0.82, fr=0.82, rl=0.85, rr=0.85, hood=1.0, trunk=0.85, steer=-12.0)
    snap("04_all_6_open.jpg",  (-9.40,  3.50, 3.15), ( 0.00,  0.88, 1.88), lens=32.0)

    # 05: Фронтальный орто-вид (высота 3.65 м, ширина 2.50 м + зеркала)
    _set_pose(root)
    snap("05_front_ortho.jpg", ( 0.00, 10.50, 1.82), ( 0.00,  2.50, 1.82), ortho=True, ortho_scale=6.45)

    # 06: Задний орто-вид (двускатные спарки, седло, задняя стенка DriveSim.org, 3-цветные фонари)
    snap("06_rear_ortho.jpg",  ( 0.00,-10.50, 1.82), ( 0.00, -2.50, 1.82), ortho=True, ortho_scale=6.45)

    # 07: Крупный план переднего угла: трапециевидная решётка, 3D-звезда, 3 дефлектора, 2-ярусные фары, ступеньки
    snap("07_headlight.jpg",   (-1.75,  4.85, 1.38), (-0.42,  2.85, 1.18), lens=42.0)

    # 08: Крупный план заднего угла: 3-цветный 6-секционный фонарь грузовика Hella, брызговик, балка, S MB 184
    snap("08_taillight.jpg",   ( 1.25, -4.65, 0.92), ( 0.36, -2.92, 0.72), lens=44.0)

    # 09: Крупный план переднего колеса 315/80 R22.5, защитного кольца гаек, ступицы и арки
    _set_pose(root, steer=26.0)
    snap("09_wheel_brake.jpg", (-2.42,  2.42, 0.68), (-1.02,  1.54, 0.54), lens=42.0)

    # 10: Кокпит Actros MP1 (перед спинкой кресла! Весь 4-спицевый руль со звездой, приборка Telligent 1843, радио, климат, джойстик!)
    _set_pose(root, fl=0.95, fr=0.95)
    snap("10_cockpit.jpg",     (-0.28,  1.86, 2.34), (-0.42,  2.46, 2.08), lens=18.5)

    # 11: Крупный план открытой левой двери: дверная карта Actros MP1 + порог и 3 ступеньки
    snap("11_door_card.jpg",   (-3.15,  1.15, 1.98), (-1.28,  2.05, 1.72), lens=34.0)

    # 12: Высокий салон L-Cab: 2 пневмокресла на гофрах + джойстик Telligent + широкая спальная полка (Liege)!
    _set_pose(root, fl=0.98, fr=0.98)
    snap("12_seats_salon.jpg", ( 1.88,  2.06, 2.32), (-0.36,  1.34, 1.96), lens=18.5)

    # 13: Седельно-сцепное устройство JOST Fifth Wheel, рифлёный алюминиевый настил Catwalk, спиральные шланги и пневмобаллоны!
    _set_pose(root)
    snap("13_trunk_open.jpg",  ( 2.95, -3.25, 2.25), ( 0.00, -1.10, 1.12), lens=32.0)

    # 14: Крупный план 90° V6 OM 501 LA при откинутой на 52° кабине (6 крышек MERCEDES-BENZ V6, турбина, интеркулер, радиатор!)
    _set_pose(root, hood=1.0)
    snap("14_engine_bay.jpg",  (-1.85,  1.35, 2.22), ( 0.05,  1.92, 1.15), lens=32.0)

    # 15: Учебный разрез 90° V6 OM 501 LA (скрываем стенки/гильзы/головки/крышки левого ряда -> видны 6 поршней Ø130 мм, шатуны, КВ, клапаны, PLD!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_V6_OM501LA"})
    hide_eng = [
        "Engine_V6_BlockBank_L", "Engine_V6_BlockBank_R", "Engine_V6_CrankcaseLower",
        "Engine_OilSump_Main", "Engine_OilSump_DeepBowl", "Engine_V6_FrontTimingCase",
        "Engine_V6_RearFlywheelHousing",
        "Engine_MountArm_L_Front", "Engine_MountArm_L_Rear",
        "Engine_RubberMount_L_Front", "Engine_RubberMount_L_Rear",
        "Cyl4_Liner_L", "Cyl5_Liner_L", "Cyl6_Liner_L",
        "Cyl4_IndivHead_L", "Cyl5_IndivHead_L", "Cyl6_IndivHead_L",
        "Cyl4_ValveCover_L", "Cyl5_ValveCover_L", "Cyl6_ValveCover_L",
        "Cyl4_ValvePlaque_L", "Cyl5_ValvePlaque_L", "Cyl6_ValvePlaque_L",
    ]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway.jpg", (-1.18, 2.58, 1.48), (0.04, 1.82, 1.06), lens=40.0)

    # 16: Учебный разрез сцепления Ø430 мм + 16-МКПП Mercedes G210/G240 Telligent + планетарная группа + пневмоблок!
    _set_collections_visible({"08_Drivetrain_Gearbox_Telligent"})
    for nm in (
        "Gbx_Telligent_Bellhousing", "Gbx_Telligent_MainCase", "Gbx_Telligent_RangeCase",
        "Gbx_MountBracket_L", "Gbx_MountBracket_R",
    ):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway.jpg", (-1.22, 1.18, 1.12), (0.00, 0.78, 0.86), lens=40.0)

    # 17: Полный ортографический вид снизу вдоль длинной оси кадра (лестничная рама, V6 + 16-МКПП, кардан, мост HL6, 4 подушки, спарки!)
    all_truck_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_truck_cols)
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Showcase_"):
            o.hide_render = False
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody.jpg", (0.00, 0.00, -6.50), (0.00, 0.00, 0.65),
         ortho=True, ortho_scale=6.75, up_axis="X")

    print(f"[SHOWCASE] Rendered all 17 web JPEG images to {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
