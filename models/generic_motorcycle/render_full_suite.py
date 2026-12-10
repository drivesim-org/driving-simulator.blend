# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер классического европейского дорожного мотоцикла 650cc
(`generic_motorcycle`, DriveSim Moto DS-650) — СТРОГО 17 веб-рендеров (JPEG, 1440x864, quality 88)
в `/home/user/Documents/driving-simulator.blend/docs/assets/generic_motorcycle/`.

Компактная студия (16x16 м) и ВСЕ 17 камер откалиброваны под компактные габариты мотоцикла
2.12 x 0.78 x 1.16 м, чтобы каждый узел был показан крупно, резко и музейно!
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
    """Создаёт компактную эталонную студию 16x16 м под дорожный мотоцикл 2.12 м."""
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
    scene.view_settings.exposure = -0.42

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, -0.001))
    fl = bpy.context.active_object
    fl.name = "Showcase_Floor"
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    col_st.objects.link(fl)
    fm = bpy.data.materials.new("ShowcaseFloor_Mat")
    fm.use_backface_culling = True
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.22, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Specular IOR Level"].default_value = 0.40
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

    add_area("SC_Overhead",  ( 0.0,  0.0, 3.6), (0.0,  0.0, 0.60), 175, 2.8, 3.6, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-2.6,  2.8, 2.0), (0.0,  0.1, 0.62), 215, 2.2, 2.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 2.8,  2.5, 1.9), (0.0,  0.0, 0.62), 150, 2.2, 1.9, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 2.5, -2.8, 2.0), (0.0, -0.2, 0.62), 190, 2.4, 2.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-2.5, -2.6, 1.8), (0.0, -0.2, 0.58), 140, 2.2, 1.8, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  0.4, -1.6), (0.0,  0.4, 0.30), 165, 1.8, 2.2)
    ul2 = add_area("SC_UnderR", (0.0, -0.5, -1.6), (0.0, -0.5, 0.30), 165, 1.8, 2.2)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.02
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, trunk=0, steer=0, crank=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    root["engine_crank_deg"] = float(crank)
    bpy.context.view_layer.update()


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "Generic_Motorcycle"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def _restore_all_meshes():
    for col in bpy.data.collections:
        if col.name == "Showcase_Studio":
            continue
        for o in col.objects:
            o.hide_render = False


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Generic_Motorcycle_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=44.0, ortho=False, ortho_scale=2.5, up_axis="Y"):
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

    # 01: Геройский 3/4 спереди-слева (руль эффектно повёрнут, весь мотоцикл с зеркалами в кадре!)
    _restore_all_meshes()
    _set_pose(root, steer=-20.0)
    snap("01_front34.jpg",     (-2.08,  2.14, 0.96), ( 0.00,  0.00, 0.58), lens=44.0)

    # 02: 3/4 сзади-справа (хромированный глушитель 2-в-1, хвост Polarweiß, DS M 650, Driving School, зеркала целиком!)
    _set_pose(root, steer=18.0)
    snap("02_rear34.jpg",      ( 2.08, -2.14, 0.96), ( 0.00, -0.04, 0.58), lens=44.0)

    # 03: Ортографический профиль слева (весь мотоцикл 2.12 м крупно на весь кадр — цепь, звёзды, бак, рама!)
    _set_pose(root)
    snap("03_side_ortho.jpg",  (-4.50,  0.00, 0.59), ( 0.00,  0.00, 0.59), ortho=True, ortho_scale=2.48)

    # 04: ШОУСТОППЕР! Поднят шарнирный бак (+42°), поднято 2-уровневое сиденье (+48° с АКБ и фильтром),
    # откинута боковая подножка до пола и повёрнут руль с передней вилкой!
    _set_pose(root, fl=1.0, hood=1.0, trunk=1.0, steer=-26.0)
    snap("04_all_6_open.jpg",  (-2.22,  1.72, 1.20), ( 0.00, -0.06, 0.68), lens=42.0)

    # 05: Фронтальный орто-вид (круглая фара, поворотники, руль 0.78 м, зеркала 1.16 м целиком, дуги Sturzbügel!)
    _set_pose(root)
    snap("05_front_ortho.jpg", ( 0.00,  4.20, 0.59), ( 0.00,  0.30, 0.59), ortho=True, ortho_scale=2.22)

    # 06: Задний орто-вид (рубиновый фонарь, квадратный немецкий номер DS M 650, табличка Driving School, зеркала целиком!)
    snap("06_rear_ortho.jpg",  ( 0.00, -4.20, 0.59), ( 0.00, -0.30, 0.59), ortho=True, ortho_scale=2.22)

    # 07: Крупный план круглой хромированной фары с рефлектором, передних поворотников, вилки и 2 стаканов приборки!
    _set_pose(root, steer=-12.0)
    snap("07_headlight.jpg",   (-0.56,  1.24, 0.96), ( 0.00,  0.52, 0.87), lens=42.0)

    # 08: Крупный план заднего рубинового фонаря, поворотников, немецкого квадратного номера DS M 650, маятника и глушителя!
    _set_pose(root)
    snap("08_taillight.jpg",   ( 0.64, -1.68, 0.76), ( 0.02, -0.88, 0.63), lens=40.0)

    # 09: Крупный план переднего 17" 5-спицевого литого колеса с ДВУМЯ перфорированными дисками Ø300 мм и 4-поршневыми суппортами!
    _set_pose(root, steer=-14.0)
    snap("09_wheel_brake.jpg", (-0.98,  0.96, 0.42), (-0.02,  0.66, 0.32), lens=42.0)

    # 10: Вид от глаз мотоциклиста (руль, грипсы, рычаги, бачок тормозухи, 2 хромированных колодца 0..220 + 0..11000 + зелёная N + ключ + крышка бака!)
    _set_pose(root)
    snap("10_cockpit.jpg",     ( 0.00, -0.10, 1.28), ( 0.00,  0.38, 0.96), lens=27.0)

    # 11: Крупный план левой стороны рамы: натянутая РОЛИКОВАЯ ЦЕПЬ со звёздами 15T/45T, подножки водителя/пассажира, лапка КПП и боковая подножка!
    _set_pose(root, fl=0.45)
    snap("11_door_card.jpg",   (-1.26, -0.44, 0.44), (-0.08, -0.38, 0.34), lens=42.0)

    # 12: Вид 3/4 сверху на скульптурный топливный бак DriveSim.org, 2-уровневое сиденье, задние поручни, Driving School и дуги Sturzbügel!
    _set_pose(root)
    snap("12_seats_salon.jpg", (-1.18, -0.22, 1.38), ( 0.00, -0.24, 0.76), lens=36.0)

    # 13: Вид в подседельный отсек при поднятом сиденье (фильтр, АКБ 12V AGM с проводами, цветные предохранители, реле, ECU и жёлтый набор ключей!)
    _set_pose(root, trunk=1.0)
    snap("13_trunk_open.jpg",  (-0.72, -0.26, 1.32), ( 0.00, -0.49, 0.72), lens=34.0)

    # 14: Крупный план открытого 2-цилиндрового рядного ДВС 650cc в дуплексной раме (оребрённый блок, 2 хромированных колена 2-в-1, карбюраторы, радиатор, масляный фильтр!)
    _set_pose(root)
    snap("14_engine_bay.jpg",  (-0.78,  0.54, 0.56), ( 0.00,  0.10, 0.44), lens=42.0)

    # 15: Учебный разрез 2-цилиндрового 4-тактного ДВС DOHC (2 поршня с кольцами, 2 шатуна, коленвал 180°, 8 клапанов DOHC, 2 распредвала и цепь ГРМ!)
    _set_pose(root, crank=28.0)
    _set_collections_visible({"08_Engine_650cc_Twin_DOHC"})
    for o in bpy.data.objects:
        if o.name.startswith("Eng_Cut_"):
            o.hide_render = True
    snap("15_engine_cutaway.jpg", ( 0.36,  0.76, 0.62), ( 0.02,  0.11, 0.48), lens=46.0)

    # 16: Учебный разрез МНОГОДИСКОВОГО МОКРОГО СЦЕПЛЕНИЯ + СЕКВЕНТАЛЬНОЙ 6-СТУПЕНЧАТОЙ КПП с копирным валом (Shift Drum), вилками и ведущей звёздочкой 15T!
    _set_pose(root, crank=0.0)
    _set_collections_visible({"10_Gearbox_6Speed_WetClutch"})
    for o in bpy.data.objects:
        if o.name.startswith("Gbx_Cut_") or o.name == "Gbx_FrontSprocketGuard":
            o.hide_render = True
    # Покажем также ведущую звёздочку цепи 15T и первичную шестерню коленвала для наглядности передачи крутящего момента!
    for nm in ("Sprocket_Front_15T", "Sprocket_Front_Nut", "Crank_PrimaryDriveGear"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
    snap("16_gearbox_cutaway.jpg", ( 0.44, -0.52, 0.58), ( 0.04, -0.07, 0.36), lens=42.0)

    # 17: Вид снизу (дуплексная трубчатая рама, 2-в-1 выхлопной коллектор с поддоном картера, центральная и боковая подножки, прогрессия моноамортизатора, маятник и цепная передача!)
    _restore_all_meshes()
    _set_pose(root, steer=-15.0)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody.jpg", ( 0.00,  0.00, -3.40), ( 0.00,  0.00, 0.32),
         ortho=True, ortho_scale=2.45, up_axis="X")

    print(f"[SHOWCASE] Rendered all 17 web JPEG images to {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
