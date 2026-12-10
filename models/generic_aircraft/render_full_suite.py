# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер лёгкого одномоторного 2-местного учебного самолёта-высокоплана
(`generic_aircraft`, DriveSim Air, D-EDSM) — СТРОГО 17 веб-рендеров (JPEG, 1440x864, quality 88)
в `/home/user/Documents/driving-simulator.blend/docs/assets/generic_aircraft/`.

Студийный пол 56x56 м и все 17 камер откалиброваны под габариты самолёта:
размах крыла 10.60 м, длина фюзеляжа 7.90 м, высота по килю 2.65 м!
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
    """Создаёт эталонную авиационную студию 56x56 м с мягким объёмным светом."""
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
    bsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.22, 1.0)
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

    add_area("SC_Overhead",  (  0.0,   0.0, 12.0), (0.0,  0.0, 1.4), 3200, 14.0, 10.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-11.0,  11.5,  6.5), (0.0,  0.4, 1.4), 4200,  9.0,  6.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 11.5,  10.0,  6.0), (0.0,  0.2, 1.4), 2600,  9.0,  6.0, (0.90, 0.95, 1.00))
    add_area("SC_RimRear",   ( 10.5, -11.5,  6.5), (0.0, -0.5, 1.4), 3600,  9.0,  6.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-10.5, -10.5,  5.8), (0.0, -0.5, 1.3), 2400,  8.5,  5.5, (0.95, 0.97, 1.00))
    # Локальные мягкие подсветки для детальных разрезов двигателя/кокпита (включаются по необходимости)
    cl_eng = add_area("SC_CloseLight", (-1.5, 3.8, 2.8), (0.0, 3.05, 1.24), 120, 1.6, 1.6, (1.0, 0.98, 0.96))
    cl_eng.hide_render = True
    ul1 = add_area("SC_UnderF", (0.0,  1.2, -6.5), (0.0,  1.2, 1.2), 3600, 12.0, 6.0)
    ul2 = add_area("SC_UnderR", (0.0, -1.6, -6.5), (0.0, -1.6, 1.2), 3200, 10.0, 6.0)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.03
    cd.clip_end = 250.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2], cl_eng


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
        if col.name in ("Showcase_Studio", "Generic_Light_Aircraft"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.DOCS_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Generic_Light_Aircraft_Root"]
    cam, floor, under_lights, close_light = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=38.0, ortho=False, ortho_scale=12.0, up_axis="Y"):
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

    # 01: Геройский 3/4 спереди-слева (ВЕСЬ размах крыла 10.60 м целиком в кадре!)
    _set_pose(root, steer=-18.0)
    snap("01_front34.jpg",     (-9.40,  10.80, 3.15), ( 0.00,  0.25, 1.32), lens=36.0)

    # 02: 3/4 сзади-справа (весь размах крыла 10.60 м, стреловидный киль D-EDSM, DriveSim Air!)
    _set_pose(root, steer=18.0)
    snap("02_rear34.jpg",      ( 9.40, -10.80, 3.25), ( 0.00, -0.25, 1.32), lens=36.0)

    # 03: Ортографический профиль слева (вся длина 7.90 м и высота 2.65 м крупно!)
    _set_pose(root)
    snap("03_side_ortho.jpg",  (-18.00,  0.00, 1.36), ( 0.00,  0.00, 1.36), ortho=True, ortho_scale=8.90)

    # 04: ШОУСТОППЕР! Открыты обе двери FL/FR, поднят верхний капот Boxer (55°),
    # открыта багажная дверца, выпущены закрылки Flaps 30° и отклонены элероны/руль высоты/направления!
    _set_pose(root, fl=1.0, fr=1.0, rl=1.0, rr=1.0, hood=1.0, trunk=1.0, steer=-24.0)
    snap("04_all_6_open.jpg",  (-9.60,  10.60, 3.45), ( 0.00,  0.30, 1.38), lens=35.0)

    # 05: Фронтальный орто-вид (весь размах крыльев 10.60 м + подкосы + 3-стоечное шасси + винт!)
    _set_pose(root)
    snap("05_front_ortho.jpg", ( 0.00,  18.00, 1.36), ( 0.00,  0.50, 1.36), ortho=True, ortho_scale=11.80)

    # 06: Задний орто-вид (весь размах крыльев 10.60 м + стреловидный киль + ГС + маяк!)
    snap("06_rear_ortho.jpg",  ( 0.00, -18.00, 1.36), ( 0.00, -0.50, 1.36), ortho=True, ortho_scale=11.80)

    # 07: Крупный план носовой части: 2-лопастной винт с полированным коком, воздухозаборники,
    # посадочная/рулёжная фара в носу и левом крыле + трубка Пито под левым крылом!
    _set_pose(root, steer=-10.0)
    snap("07_headlight.jpg",   (-3.65,   5.75, 1.56), (-0.82,  2.55, 1.44), lens=38.0)

    # 08: Крупный план хвостового оперения: киль с эмблемой DriveSim Air / D-EDSM,
    # руль направления, ГС, руль высоты с триммером, красный маяк на киле и белый хвостовой огонь!
    _set_pose(root, rr=0.65, steer=-22.0)
    snap("08_taillight.jpg",   (-3.55,  -5.15, 2.18), ( 0.00, -3.15, 1.78), lens=38.0)

    # 09: Крупный план управляемой носовой олео-стойки с демпфером шимми и ножницами +
    # правой рессорной стойки основного шасси с шиной 6.00-6, стальным тормозным диском и красным суппортом!
    _set_pose(root, steer=24.0)
    snap("09_wheel_brake.jpg", (-1.15,   3.95, 0.54), ( 0.42,  1.85, 0.28), lens=34.0)

    # 10: Аутентичная 2-местная авиационная кабина пилотов (перед спинками кресел — полный обзор Six-Pack,
    # обоих штурвалов, тахометра RPM, NAV/COM 118.400, рычагов газа/смеси/обогрева и педалей!)
    _set_pose(root)
    close_light.hide_render = False
    close_light.location = (0.0, 1.48, 1.74)
    close_light.rotation_euler = (Vector((0.0, 2.10, 1.18)) - close_light.location).to_track_quat("-Z", "Y").to_euler()
    close_light.data.energy = 85.0
    snap("10_cockpit.jpg",     (-0.04,   1.38, 1.41), ( 0.00,  2.10, 1.20), lens=21.0)

    # 11: Открытая левая дверь кабины с подножкой, подкосом крыла, поручнем и карманом для VFR-карт!
    _set_pose(root, fl=1.0)
    close_light.location = (-2.2, 1.2, 1.8)
    close_light.rotation_euler = (Vector((-0.5, 1.4, 1.1)) - close_light.location).to_track_quat("-Z", "Y").to_euler()
    close_light.data.energy = 110.0
    snap("11_door_card.jpg",   (-2.25,   0.45, 1.18), (-0.82,  1.65, 1.06), lens=34.0)

    # 12: Вид сквозь полностью открытые без стёкол проёмы кабины на оба пилотских кресла с 4-точечными
    # красными ремнями, оба штурвала и задний багажный отсек!
    _set_pose(root, fl=1.0, fr=1.0)
    snap("12_seats_salon.jpg", (-1.92,   2.48, 1.72), ( 0.08,  1.24, 1.15), lens=26.0)

    # 13: Открытая боковая багажная дверца сзади кабины с доступом к багажному отсеку,
    # трубчатому силовому набору фюзеляжа, ремням, лётной сумке и огнетушителю!
    _set_pose(root, trunk=1.0)
    close_light.location = (-1.6, 0.4, 1.4)
    close_light.rotation_euler = (Vector((0.0, 0.45, 1.05)) - close_light.location).to_track_quat("-Z", "Y").to_euler()
    close_light.data.energy = 120.0
    snap("13_trunk_open.jpg",  (-2.05,  -0.18, 1.24), (-0.16,  0.54, 1.02), lens=34.0)

    # 14: Крупный план под открытым капотом: 4-цилиндровый оппозитник Flat-4 Boxer 160 hp,
    # по 2 оребрённых цилиндра с каждой стороны, двойные магнето, маслорадиатор, выхлоп, моторама!
    _set_pose(root, hood=1.0)
    close_light.location = (-1.4, 3.6, 2.4)
    close_light.rotation_euler = (Vector((0.0, 3.05, 1.24)) - close_light.location).to_track_quat("-Z", "Y").to_euler()
    close_light.data.energy = 140.0
    snap("14_engine_bay.jpg",  (-1.42,   3.58, 1.98), ( 0.00,  3.02, 1.24), lens=35.0)

    # 15: Учебный разрез ОППОЗИТНОГО 4-ЦИЛИНДРОВОГО BOXER (4 горизонтальных оппозитных поршня
    # напротив друг друга, 4 шатуна, коленвал Boxer, нижний распредвал и 8 толкателей/клапанов!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_Boxer_Flat4"})
    hide_eng = [
        "Boxer_Crankcase_TopCut", "Boxer_Crankcase_SpineCut", "Boxer_Engine_PlaqueCut",
        "Boxer_Cyl1_UpperFinCut", "Boxer_Cyl2_UpperFinCut", "Boxer_Cyl3_UpperFinCut", "Boxer_Cyl4_UpperFinCut",
        "Boxer_Head1_UpperCut", "Boxer_Head2_UpperCut", "Boxer_Head3_UpperCut", "Boxer_Head4_UpperCut",
        "Boxer_RockerCoverCut_1", "Boxer_RockerCoverCut_2", "Boxer_RockerCoverCut_3", "Boxer_RockerCoverCut_4",
        "Boxer_SparkPlugTopCut_1", "Boxer_SparkPlugTopCut_2", "Boxer_SparkPlugTopCut_3", "Boxer_SparkPlugTopCut_4",
        "Boxer_IgnitionLeadCut_1", "Boxer_IgnitionLeadCut_2", "Boxer_IgnitionLeadCut_3", "Boxer_IgnitionLeadCut_4",
        "Boxer_CoolingBaffleCut_L", "Boxer_CoolingBaffleCut_R",
    ]
    for k in range(6):
        hide_eng.append(f"Boxer_CaseBoltCut_{k}")
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    close_light.location = (-0.9, 3.6, 2.3)
    close_light.rotation_euler = (Vector((0.0, 3.04, 1.24)) - close_light.location).to_track_quat("-Z", "Y").to_euler()
    close_light.data.energy = 120.0
    snap("15_engine_cutaway.jpg", (-0.88, 3.72, 1.96), (0.00, 3.04, 1.22), lens=44.0)

    # 16: Учебный разрез СИСТЕМЫ ПРИВОДА ВИНТА И ДВОЙНОГО МАГНЕТО + УЗЛА УПРАВЛЕНИЯ ЭЛЕРОНАМИ/ЗАКРЫЛКАМИ
    # (фланец винта, упорный подшипник с шариками, механизм ступицы, шестерни 2 магнето и привод элеронов/закрылков!)
    _set_collections_visible({"07_PropDrive_Magnetos_Controls"})
    for nm in ("PropSpinner_DomeCut", "PropDrive_NoseHousingCut", "PropDrive_ThrustBearing_OuterCut",
               "AccGearbox_CaseCut", "Magneto_Housing_LCut", "Magneto_Cap_LCut"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    close_light.location = (-1.6, 3.4, 2.3)
    close_light.rotation_euler = (Vector((0.0, 3.05, 1.26)) - close_light.location).to_track_quat("-Z", "Y").to_euler()
    close_light.data.energy = 140.0
    snap("16_gearbox_cutaway.jpg", (-1.72, 3.68, 1.76), (0.00, 3.00, 1.26), lens=35.0)

    # 17: Полный вид снизу (крыло 10.60 м с подкосами, элеронами, закрылками, регистрацией D-EDSM,
    # 3-стоечное шасси, выхлопные трубы оппозитника, топливные дренажи и хвостовое оперение!)
    all_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_cols)
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("Showcase_"):
            o.hide_render = False
    close_light.hide_render = True
    _set_pose(root, rl=0.50, steer=-18.0)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody.jpg", (0.00, 0.00, -14.00), (0.00, 0.00, 1.20),
         ortho=True, ortho_scale=14.20, up_axis="Y")

    print(f"[SHOWCASE] Rendered all 17 web JPEG images to {S.DOCS_ASSETS_DIR}")


if __name__ == "__main__":
    main()
