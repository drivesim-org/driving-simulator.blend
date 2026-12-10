# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер классического европейского дизельного вилочного погрузчика 2.5 т
(`generic_forklift`, DS-FL25) — СТРОГО 17 веб-рендеров (JPEG, 1440x864, quality 88)
в `/home/user/Documents/driving-simulator.blend/docs/assets/generic_forklift/`.

Компактная студия (28x28 м) и камеры откалиброваны точно под габариты погрузчика
3.65 x 1.18 x 2.15 м, чтобы он занимал кадр крупно и эффектно!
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
    """Создаёт эталонную студию шоукейса под компактный вилочный погрузчик 3.65 м."""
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
    scene.view_settings.exposure = -0.46

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, -0.002))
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

    add_area("SC_Overhead",  ( 0.0,  0.0, 5.4), (0.0,  0.0, 1.0), 360, 4.4, 5.8, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-4.2,  4.6, 3.0), (0.0,  0.2, 1.0), 440, 3.6, 3.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 4.4,  4.0, 2.8), (0.0,  0.1, 1.0), 300, 3.5, 2.8, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 4.0, -4.6, 3.0), (0.0, -0.4, 1.0), 390, 3.6, 3.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-4.0, -4.2, 2.6), (0.0, -0.4, 0.9), 280, 3.4, 2.6, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  0.6, -2.4), (0.0,  0.6, 0.4), 190, 3.2, 3.6)
    ul2 = add_area("SC_UnderR", (0.0, -1.0, -2.4), (0.0, -1.0, 0.4), 190, 3.2, 3.6)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.03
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
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _set_pallet_visible(vis):
    col_p = bpy.data.collections.get("10_Euro_Pallet_Load")
    if col_p:
        for o in col_p.objects:
            o.hide_render = not vis


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "Generic_Forklift"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Generic_Forklift_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    only_set = None
    if "--only" in sys.argv:
        idx = sys.argv.index("--only")
        only_set = set(sys.argv[idx + 1].split(","))

    def snap(fname, loc, tgt, lens=40.0, ortho=False, ortho_scale=4.5, up_axis="Y"):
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

    # 01: Геройский 3/4 спереди-слева (весь погрузчик от кончиков вил до Driving School и маячка!)
    _set_pallet_visible(False)
    _set_pose(root, steer=-26.0)
    snap("01_front34.jpg",     (-4.15,  4.45, 1.66), ( 0.00,  0.05, 1.02), lens=36.0)

    # 02: 3/4 сзади-справа (массивный чугунный противовес, полосы безопасности, выхлоп, маячок, DriveSim Logistics!)
    _set_pose(root, steer=24.0)
    snap("02_rear34.jpg",      ( 4.15, -4.55, 1.68), ( 0.00, -0.15, 1.04), lens=36.0)

    # 03: Ортографический профиль слева (весь погрузчик 3.65 м крупно на весь кадр!)
    _set_pose(root)
    snap("03_side_ortho.jpg",  (-8.00,  0.00, 1.14), ( 0.00,  0.00, 1.14), ortho=True, ortho_scale=4.35)

    # 04: ШОУСТОППЕР! Поднята каретка вил с деревянной европаллетой EPAL на +1.45 м, выдвинута дуплекс-мачта,
    # наклон мачты назад + откинут капот-сиденье назад с полным обзором дизеля 2.2D и гидронасоса!
    _set_pallet_visible(True)
    _set_pose(root, fl=1.0, fr=0.80, rr=0.55, hood=1.0, trunk=1.0, steer=-38.0)
    snap("04_all_6_open.jpg",  (-4.60,  3.55, 2.12), ( 0.00,  0.05, 1.42), lens=34.0)

    # 05: Фронтальный орто-вид (весь погрузчик от пола до верха таблички Driving School и маячка!)
    _set_pallet_visible(False)
    _set_pose(root)
    snap("05_front_ortho.jpg", ( 0.00,  6.50, 1.18), ( 0.00,  0.50, 1.18), ortho=True, ortho_scale=4.65)

    # 06: Задний орто-вид (весь противовес, буксировочный палец, полосы, фонари, выхлоп и маячок!)
    snap("06_rear_ortho.jpg",  ( 0.00, -6.50, 1.18), ( 0.00, -1.20, 1.18), ortho=True, ortho_scale=4.65)

    # 07: Крупный план передних рабочих фар, поворотников, гидроцилиндров наклона и роликовых цепей мачты!
    _set_pose(root, trunk=0.18, fl=0.4)
    snap("07_headlight.jpg",   (-1.95,  2.45, 1.56), (-0.08,  0.32, 1.24), lens=30.0)

    # 08: Крупный план массивного чугунного противовеса с решёткой радиатора, задних фонарей, маячка и буксировочного пальца!
    _set_pose(root)
    snap("08_taillight.jpg",   ( 2.15, -3.75, 1.58), ( 0.00, -1.40, 1.24), lens=30.0)

    # 09: Крупный план переднего ведущего колеса (7.00-12 суперэластик) и барабанно-дискового тормоза + заднего рулевого колеса (6.00-9)!
    # В этом кадре чуть приоткрываем обзор на внутренний барабанно-дисковый тормоз за передним колесом
    _set_pose(root, steer=-42.0)
    # Спереди-слева чуть снизу виден передний 7.00-12 суперэластик, оребрённый тормозной барабан/суппорт внутри и вывернутое заднее 6.00-9!
    for nm in ("Wheel_FL_Tire", "Wheel_FL_RimBarrel", "Wheel_FL_RimDisc", "Wheel_FL_RimLockRing"):
        pass  # оставляем всё колесо на месте, но снимаем спереди-внутри/сбоку, где виден и тормоз, и оба колеса!
    snap("09_wheel_brake.jpg", (-1.52,  1.42, 0.44), (-0.42, -0.25, 0.34), lens=34.0)

    # 10: Рабочее место оператора (камера на уровне глаз оператора ПЕРЕД спинкой кресла!)
    _set_pose(root)
    snap("10_cockpit.jpg",     (-0.12, -0.58, 1.56), ( 0.06,  0.08, 1.08), lens=21.0)

    # 11: Ступенька входа, поручень ROPS, рычаги гидравлики и решётка безопасности каретки!
    snap("11_door_card.jpg",   (-2.25, -0.45, 1.05), ( 0.02, -0.02, 0.90), lens=27.0)

    # 12: Открытая кабина ROPS с эргономичным креслом, оранжевым ремнём безопасности и верхним защитным грилем крыши!
    snap("12_seats_salon.jpg", (-1.68,  0.52, 1.64), ( 0.00, -0.58, 1.38), lens=25.0)

    # 13: Крупный план поднятой дуплекс-мачты, центрального гидроцилиндра, стальных цепей-роликов, каретки бокового смещения и кованых вил!
    _set_pose(root, trunk=0.68, rr=0.80)
    snap("13_trunk_open.jpg",  (-2.45,  2.85, 1.88), ( 0.04,  0.62, 1.58), lens=28.0)

    # 14: Крупный план под откинутым капотом-сиденьем: 4-цил. дизель 2.2D, аксиально-поршневой гидронасос, радиатор сзади и АКБ!
    _set_pose(root, hood=1.0, fr=0.85)
    snap("14_engine_bay.jpg",  (-1.05,  0.18, 1.56), ( 0.04, -0.60, 0.62), lens=29.0)

    # 15: Учебный разрез 4-цил. промышленного дизеля 2.2D (4 поршня, коленвал, распредвал, шестерни ГРМ, рядный ТНВД!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_22D_Diesel"})
    hide_eng = [
        "Engine_Block_LeftWall", "Engine_Block_RearTimingCover", "Engine_OilSump",
        "Engine_CylinderHead_Main", "Engine_ValveCover", "Engine_ValveCover_Plaque",
        "Engine_OilFillerCap",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner",
    ]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway.jpg", (-1.05, -1.05, 0.80), (0.00, -0.58, 0.58), lens=38.0)

    # 16: Разрез ГИДРОСТАТИЧЕСКОЙ ТРАНСМИССИИ (аксиально-поршневой насос переменной производительности
    # с наклонной шайбой + 4 магистрали ВД + 2 гидромотора и 2 планетарных бортовых редуктора передней оси!)
    _set_collections_visible({"07_Hydrostatic_Transmission"})
    hide_hyd = [
        "Hydro_Bellhousing_Cutaway", "Hydro_PumpHousing_LeftCut",
        "Hydro_PumpHousing_TopCut", "Hydro_WorkGearPump_CaseCut",
    ]
    for nm in hide_hyd:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway.jpg", (-0.86, -0.48, 0.92), (0.00, 0.12, 0.37), lens=36.0)

    # 17: Полное днище погрузчика (монокок-рама, передний ведущий мост с гидромоторами,
    # задний управляемый поворотный мост-балка с центральным гидроцилиндром рулевого управления, чугунный противовес!)
    all_cols = {c.name for c in bpy.data.collections if c.name not in ("Showcase_Studio", "10_Euro_Pallet_Load")}
    _set_collections_visible(all_cols)
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Showcase_"):
            if o.users_collection and o.users_collection[0].name != "10_Euro_Pallet_Load":
                o.hide_render = False
    _set_pose(root, steer=-32.0)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody.jpg", (0.00, 0.00, -5.50), (0.00, 0.00, 0.40),
         ortho=True, ortho_scale=4.25, up_axis="X")

    print(f"[SHOWCASE] Rendered all 17 web JPEG images to {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
