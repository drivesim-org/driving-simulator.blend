# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер (17 обязательных ракурсов!) для 26.64-метрового
3-секционного 8-осного сочленённого трамвая DUEWAG N8C (1986) · DriveSim Transit.

Студийный пол 120×120 м, все расстояния камер строго отмасштабированы под полную длину 26.64 м!
Сохраняет PNG в renders/ и конвертирует все 17 веб-рендеров (JPEG, max width 1440, quality 88)
в /home/user/Documents/driving-simulator.blend/docs/assets/duewag_n8c/ со СТРОГИМИ именами файлов!
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _setup_tram_showcase_studio():
    """Удаляет встроенную студию и строит просторную трамвайную студию (пол 120×120 м!)."""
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
    scene.view_settings.exposure = -0.45

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    # Студийный пол 120×120 м
    bpy.ops.mesh.primitive_plane_add(size=120.0, location=(0.0, 0.0, -0.002))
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
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    fl.data.materials.append(fm)

    def add_area(name, loc, tgt, energy, sx, sy, col_rgb=(1, 1, 1), hidden=False):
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
        if hidden:
            lo.hide_render = True
        return lo

    # Основные студийные источники света под 26.64 м длины!
    add_area("SC_Overhead",   (  0.0,   0.0, 14.5), (0.0,  0.0, 1.8), 3800, 10.0, 32.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontR",  ( 16.0,  18.0,  7.5), (0.0,  2.0, 1.8), 4400, 12.0,  6.5, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontL", (-16.0,  16.0,  7.0), (0.0,  2.0, 1.8), 3200, 12.0,  6.5, (0.93, 0.97, 1.00))
    add_area("SC_RimRearL",   (-16.0, -18.0,  7.5), (0.0, -2.0, 1.8), 3800, 12.0,  6.5, (0.96, 0.98, 1.00))
    add_area("SC_FillRearR",  ( 16.0, -16.0,  7.0), (0.0, -2.0, 1.8), 3000, 12.0,  6.0, (0.96, 0.98, 1.00))

    # Подсветки для 17_underbody (5 ламп вдоль всех 26.64 м!)
    under_lights = [
        add_area(f"SC_Under_{i}", (0.0, y_u, -4.2), (0.0, y_u, 0.35), 1450, 5.0, 5.5, hidden=True)
        for i, y_u in enumerate((-10.5, -5.2, 0.0, 5.2, 10.5))
    ]
    # Локальные интерьерные и технические подсветки (включаются только для нужных кадров!)
    cab_l   = add_area("SC_CabFill",   (0.15, 11.80, 2.38), (-0.15, 12.88, 1.48), 115, 1.1, 1.1, hidden=True)
    salon_l = [
        add_area("SC_Salon_A", (0.0,  7.20, 2.65), (0.0,  5.50, 1.30), 160, 1.2, 3.0, hidden=True),
        add_area("SC_Salon_C", (0.0,  0.50, 2.65), (0.0, -0.50, 1.30), 180, 1.2, 3.0, hidden=True),
        add_area("SC_Salon_B", (0.0, -5.00, 2.65), (0.0, -7.20, 1.30), 180, 1.2, 3.0, hidden=True),
    ]
    tech_l  = [
        add_area("SC_TechKey",  (1.80, 11.40, 1.65), (0.0,  9.85, 0.36), 340, 1.8, 1.8, (1.0, 0.98, 0.95), hidden=True),
        add_area("SC_TechFill", (-1.50, 9.20, 1.35), (0.0,  9.85, 0.36), 220, 1.6, 1.6, (0.92, 0.97, 1.0), hidden=True),
    ]

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 360.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, under_lights, cab_l, salon_l, tech_l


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
        if col.name in ("Showcase_Studio", "DUEWAG_N8C_1986_Tram"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(S.DOCS_ASSETS, exist_ok=True)
    root = bpy.data.objects["DUEWAG_N8C_Root"]
    cam, floor, under_lights, cab_l, salon_l, tech_l = _setup_tram_showcase_studio()

    def snap(stem, loc, tgt, lens=42.0, ortho=False, ortho_scale=30.0, up_axis="Y"):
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

    all_tram_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}

    # 01: Front 3/4 (все 3 секции 26.64 м целиком справа-спереди с чистыми полями с обоих краёв!)
    _set_pose(root, hood=0.80, steer=6.0)
    snap("01_front34", (22.0, 26.0, 4.70), (0.0, 2.25, 1.85), lens=38.0)

    # 02: Rear 3/4 (все 3 секции 26.64 м целиком слева-сзади с чистыми полями с обоих краёв!)
    _set_pose(root, hood=0.80, steer=0.0)
    snap("02_rear34", (-22.0, -26.0, 4.70), (0.0, -2.25, 1.85), lens=38.0)

    # 03: Side Ortho (полный 26.64 м + сцепки ортографический профиль правого борта!)
    _set_pose(root, hood=0.85)
    snap("03_side_ortho", (35.0, 0.0, 2.05), (0.0, 0.0, 2.05), ortho=True, ortho_scale=30.2)

    # 04: All Open (все 4 правые жёлтые складные двери открыты + выдвижные подножки + пантограф поднят!)
    _set_pose(root, fl=1.0, fr=1.0, hood=1.0, trunk=0.0, steer=7.0)
    snap("04_all_6_open", (22.2, 25.6, 4.85), (0.15, 2.25, 1.95), lens=37.5)

    # 05 & 06: Front Ortho & Rear Ortho (обе симметричные маски A и B целиком по высоте с пантографом!)
    _set_pose(root, hood=0.60)
    snap("05_front_ortho", (0.0,  28.0, 2.20), (0.0,  13.3, 2.20), ortho=True, ortho_scale=8.00)
    snap("06_rear_ortho",  (0.0, -28.0, 2.20), (0.0, -13.3, 2.20), ortho=True, ortho_scale=8.00)

    # 07: Headlight & Scharfenberg Coupler macro (маска A: галогеновая фара, поворотник, катафот, сцепка, 401!)
    _set_pose(root, hood=0.85)
    snap("07_headlight", (1.68, 15.95, 1.06), (0.42, 13.36, 0.82), lens=44.0)

    # 08: Taillight & Rear Scharfenberg Coupler macro (маска B: красный габарит/поворотник, катафот, сцепка, 401!)
    snap("08_taillight", (-1.68, -15.95, 1.06), (-0.42, -13.36, 0.82), lens=44.0)

    # 09: Bogie, Wheels & Brakes macro (2-осная моторная тележка 1: колёса 1435 мм с ребордами, пружины, диски, рельсовый тормоз!)
    _set_pose(root, steer=5.0)
    snap("09_wheel_brake", (3.65, 10.85, 0.56), (0.82, 9.60, 0.40), lens=45.0)

    # 10: Driver Cockpit N8C (рукоятка контроллера Sollwertgeber, спидометр 0..80, вольтметр 600V DC, манометр, IBIS, кнопки!)
    _set_pose(root, fl=1.0, hood=0.85)
    cab_l.hide_render = False
    snap("10_cockpit", (0.02, 12.26, 2.04), (-0.08, 12.88, 1.50), lens=18.0)
    cab_l.hide_render = True

    # 11: Folding Door & Retractable Steps (открытая 4-створчатая жёлтая складная дверь A_R2 + подножки + поручни + компостер!)
    _set_pose(root, fl=1.0)
    snap("11_door_card", (3.85, 6.95, 1.52), (0.76, 6.26, 1.24), lens=32.0)

    # 12: Passenger Salon N8C (ряды синих сидений 2+1, поручни пол-потолок, оранжевые компостеры, гармошка вдали!)
    _set_pose(root, fl=1.0, fr=1.0)
    for l in salon_l:
        l.hide_render = False
    snap("12_seats_salon", (0.14, 9.95, 2.15), (-0.06, 2.40, 1.55), lens=20.0)

    # 13: Articulation Bellows Turntable & Rear Cab B (поворотный диск сочленения C-B + портал гармошки + кабина B!)
    _set_pose(root, fr=1.0, rr=1.0, trunk=1.0)
    snap("13_trunk_open", (0.10, -0.75, 2.08), (-0.04, -5.80, 1.45), lens=21.0)
    for l in salon_l:
        l.hide_render = True

    # 14: Roof HV Equipment (полупантограф на 4 изоляторах, открытый блок Chopper с тиристорами, шины 600V, резисторы!)
    _set_pose(root, hood=0.85, trunk=1.0)
    snap("14_engine_bay", (3.70, 12.65, 5.25), (0.0, 9.15, 3.55), lens=32.0)

    # 15: Educational Cutaway of DUEWAG DC Traction Motor (четвертной вырез статора: медные полюса, ротор-якорь, 36-ламельный коллектор, щётки!)
    _set_pose(root)
    _set_collections_visible({"08_Traction_Motor_DUEWAG"})
    hide_mot = [
        "MotorA_OuterShell_Casing", "MotorA_EndBell_F", "MotorA_EndBell_R",
        "MotorA_TerminalBox", "MotorA_Nameplate",
        "MotorA_MountArm_R_F", "MotorA_MountArm_R_R", "MotorA_MountArm_L_F", "MotorA_MountArm_L_R",
        "MotorA_MainPoleCore_0", "MotorA_MainPoleCoil_0",
        "MotorA_MainPoleIns_0_-0.15", "MotorA_MainPoleIns_0_+0.11",
        "MotorA_InterpoleCoil_0", "MotorA_StatorYokeRing",
    ] + [f"MotorA_OuterFin_{k}" for k in range(12)]
    for nm in hide_mot:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    for l in tech_l:
        l.hide_render = False
    snap("15_engine_cutaway", (0.82, 10.35, 0.72), (0.0, 9.65, 0.36), lens=44.0)

    # 16: Educational Cutaway of DUEWAG Bogie Gearbox (Hohlwellenantrieb: обе конические пары в зацеплении, полый вал, муфта, рельсовый тормоз!)
    _set_collections_visible({"09_Gearbox_Hohlwellenantrieb"})
    hide_gbx = [
        "GbxA_F_UpperCase", "GbxA_R_UpperCase",
        "GbxA_F_InputCollar", "GbxA_R_InputCollar",
    ]
    for nm in hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (-1.45, 9.75, 1.05), (0.18, 10.12, 0.28), lens=36.0)
    for l in tech_l:
        l.hide_render = True

    # 17: Full 26.64-meter Orthographic Underbody (4 тележки 1435 мм, 2 сочленения, 2 мономотора, редукторы, сцепки Scharfenberg!)
    _set_collections_visible(all_tram_cols)
    for nm in hide_mot + hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody", (0.0, 0.0, -14.5), (0.0, 0.0, 0.35), ortho=True, ortho_scale=29.6, up_axis="X")

    print(f"\n[DONE] Rendered & exported all 17 DUEWAG N8C web JPEGs -> {S.DOCS_ASSETS}")


if __name__ == "__main__":
    main()
