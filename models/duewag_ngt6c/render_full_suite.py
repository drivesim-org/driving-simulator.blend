# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер (17 обязательных ракурсов!) для 28.75-метрового 3-секционного
6-осного низкопольного трамвая DUEWAG NGT 6C (1996) в нейтральной ливрее DriveSim Transit (#451).

Студийный пол 130×130 м! Все камеры откалиброваны под длину 28.750 м и высоту 3.300 м (+ полупантограф)!
Сохраняет PNG в renders/ и автоматически конвертирует все 17 веб-рендеров (JPEG, max width 1440, quality 88)
в /home/user/Documents/driving-simulator.blend/docs/assets/duewag_ngt6c/ со СТРОГИМИ именами файлов!
"""

import os
import sys
import subprocess
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S


def _setup_tram_showcase_studio():
    """Удаляет встроенную студию и строит чистую масштабную студию 130×130 м под 28.75-метровый трамвай."""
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

    # Огромный студийный пол 130×130 м!
    bpy.ops.mesh.primitive_plane_add(size=130.0, location=(0.0, 0.0, -0.002))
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

    # Мощное равномерное студийное освещение на всю 28.75-метровую длину!
    add_area("SC_Overhead",   (  0.0,   0.0, 14.0), (0.0,   0.0, 1.8), 4400, 10.0, 34.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL",  (-16.0,  18.0,  7.5), (0.0,   4.0, 1.8), 5000, 12.0,  7.0, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR", ( 16.0,  16.0,  7.0), (0.0,   4.0, 1.8), 3800, 12.0,  7.0, (0.93, 0.97, 1.00))
    add_area("SC_RimRearR",   ( 16.0, -18.0,  7.5), (0.0,  -4.0, 1.8), 4600, 12.0,  7.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL",  (-16.0, -16.0,  7.0), (0.0,  -4.0, 1.8), 3600, 12.0,  7.0, (0.96, 0.98, 1.00))

    # Локальные вспомогательные подсветки (включаются только для днища, кабины, тележки и разрезов!)
    ul1 = add_area("SC_UnderA", (0.0,  10.0, -5.0), (0.0,  10.0, 0.35), 3200, 5.5, 10.0)
    ul2 = add_area("SC_UnderB", (0.0,   0.0, -5.0), (0.0,   0.0, 0.35), 3200, 5.5, 10.0)
    ul3 = add_area("SC_UnderC", (0.0, -10.0, -5.0), (0.0, -10.0, 0.35), 3200, 5.5, 10.0)
    cab_l = add_area("SC_CabFill", (0.0, 13.0, 2.25), (0.0, 13.75, 1.22), 140, 1.1, 1.1)
    bog_l = add_area("SC_BogieFill", (3.2, 10.6, 0.85), (0.65, 10.2, 0.35), 260, 2.2, 1.2)
    cut_l = add_area("SC_CutFill", (2.0, 10.6, 1.45), (0.42, 10.6, 0.33), 240, 1.8, 1.5)
    roof_l = add_area("SC_RoofFill", (2.8, 0.5, 5.6), (0.0, 0.0, 3.15), 420, 3.2, 4.0)
    for l in (ul1, ul2, ul3, cab_l, bog_l, cut_l, roof_l):
        l.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 350.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2, ul3], cab_l, bog_l, cut_l, roof_l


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
        if col.name in ("Showcase_Studio", "DUEWAG_NGT6C_1996_Tram"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def _export_jpg_from_png(png_path, jpg_path, max_width=1440, quality=88):
    """Конвертирует PNG в оптимизированный веб-JPEG (max width 1440, quality 88) системным python3 + Pillow."""
    py_code = (
        "from PIL import Image; import sys; "
        "im = Image.open(sys.argv[1]).convert('RGB'); "
        "mw = int(sys.argv[3]); "
        "im = im.resize((mw, int(round(im.height * mw / im.width))), Image.Resampling.LANCZOS) if im.width > mw else im; "
        "im.save(sys.argv[2], format='JPEG', quality=int(sys.argv[4]), optimize=True)"
    )
    subprocess.run(["python3", "-c", py_code, png_path, jpg_path, str(max_width), str(quality)], check=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(S.DOCS_ASSETS, exist_ok=True)

    root = bpy.data.objects["DUEWAG_NGT6C_Root"]
    cam, floor, under_lights, cab_l, bog_l, cut_l, roof_l = _setup_tram_showcase_studio()

    only_stems = None
    if "--only" in sys.argv:
        idx = sys.argv.index("--only")
        if idx + 1 < len(sys.argv):
            only_stems = set(sys.argv[idx + 1].split(","))

    def snap(stem, loc, tgt, lens=40.0, ortho=False, ortho_scale=31.0, up_axis="Y"):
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
        bpy.context.scene.render.filepath = png_path
        bpy.ops.render.render(write_still=True)
        _export_jpg_from_png(png_path, jpg_path, max_width=1440, quality=88)
        print(f"[RENDER] {stem}.jpg ({os.path.getsize(jpg_path)//1024} KB)")

    all_tram_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}

    # 01: Front 3/4 — ВЕСЬ 28.75-метровый 3-секционный трамвай в кадре, полупантограф поднят!
    _set_pose(root, hood=0.85)
    snap("01_front34", (-15.8, 24.8, 4.10), (0.0, 1.15, 1.85), lens=37.0)

    # 02: Rear 3/4 — весь 28.75-метровый трамвай сзади-справа, 2 гармошки, 4 двери, кабина C!
    _set_pose(root, hood=0.85)
    snap("02_rear34", (15.8, -24.8, 4.10), (0.0, -1.15, 1.85), lens=37.0)

    # 03: Side Ortho — полный 28.75-метровый профиль (3 секции A-B-C, 2 гармошки, 4 двери, пантограф!)
    _set_pose(root, hood=0.85)
    snap("03_side_ortho", (-34.0, 0.0, 2.25), (0.0, 0.0, 2.25), ortho=True, ortho_scale=31.6)

    # 04: All Open — ВСЕ 4 двустворчатые прислонно-сдвижные двери открыты + пантограф поднят + крышный люк IGBT открыт!
    _set_pose(root, fl=1.0, fr=1.0, rl=1.0, rr=1.0, hood=1.0, trunk=1.0)
    snap("04_all_6_open", (16.4, 24.2, 4.55), (0.0, 0.85, 1.95), lens=36.0)

    # 05 & 06: Front Ortho & Rear Ortho (целиком по высоте 3.30 м + сложенный/поднятый пантограф!)
    _set_pose(root, hood=0.0)
    snap("05_front_ortho", (0.0,  26.0, 1.85), (0.0,  14.0, 1.85), ortho=True, ortho_scale=7.10)
    snap("06_rear_ortho",  (0.0, -26.0, 1.85), (0.0, -14.0, 1.85), ortho=True, ortho_scale=7.10)

    # 07: Headlight macro — овальный блок сдвоенных круглых фар + поворотник + ребристая синяя маска + буфер + 451 + DUEWAG NGT 6C!
    snap("07_headlight", (-1.15, 16.55, 0.88), (-0.34, 14.30, 0.68), lens=48.0)

    # 08: Taillight macro — задний овальный блок красных фонарей/стопов + ребристая панель + буфер + 451!
    snap("08_taillight", (1.15, -16.55, 0.88), (0.34, -14.30, 0.68), lens=48.0)

    # 09: Wheel & Brake macro — крупный план передней ведущей тележки A (снимаем сервисную юбку + боковую накладку!)
    hide_bogie_view = [
        "Body_A_BogieSkirt_R", "Body_A_R_Cyan_1", "Body_A_R_WhiteLow_1",
        "Body_A_R_InnerWall_1", "Decal_DriveSim_A_R",
    ]
    for nm in hide_bogie_view:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    bog_l.hide_render = False
    snap("09_wheel_brake", (3.15, 11.35, 0.68), (0.72, 10.22, 0.36), lens=44.0)
    bog_l.hide_render = True
    for nm in hide_bogie_view:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False

    # 10: Cockpit macro — современная 1996-го года панорамная кабина вагоновожатого A (джойстик слева, спидометр 0..80, IBIS, кнопки!)
    cab_l.hide_render = False
    headrest_a = bpy.data.objects.get("CabA_Seat_Headrest")
    headpost_a = bpy.data.objects.get("CabA_Seat_HeadPost")
    if headrest_a:
        headrest_a.hide_render = True
    if headpost_a:
        headpost_a.hide_render = True
    snap("10_cockpit", (-0.06, 12.92, 1.72), (0.00, 13.78, 1.24), lens=18.0)
    if headrest_a:
        headrest_a.hide_render = False
    if headpost_a:
        headpost_a.hide_render = False
    cab_l.hide_render = True

    # 11: Door card & portal — открытая прислонно-сдвижная двустворчатая дверь D2 в секции B (порог, кнопки, поручни, компостер!)
    _set_pose(root, fl=1.0)
    snap("11_door_card", (3.65, 3.35, 1.38), (0.65, 2.15, 1.08), lens=32.0)

    # 12: Low-floor passenger salon — 28.75-метровая перспектива светлого салона сквозь гармошки, ~62 сиденья и сине-жёлтые поручни!
    _set_pose(root, fl=1.0, fr=1.0)
    snap("12_seats_salon", (0.04, 7.65, 1.62), (-0.02, -3.50, 1.15), lens=21.0)

    # 13: Roof IGBT service hatch open — открытый крышный люк контейнера IGBT + тормозные резисторы + поднятый полупантограф!
    _set_pose(root, hood=0.95, trunk=1.0)
    roof_l.hide_render = False
    snap("13_trunk_open", (4.85, -3.65, 5.55), (0.0, 2.35, 3.45), lens=27.0)

    # 14: Roof power equipment bay macro — IGBT-инвертор 600V DC->3~ AC, медные шины, конденсаторы, табличка и резисторы!
    snap("14_engine_bay", (2.45, -1.65, 4.75), (0.02, 0.15, 3.16), lens=36.0)
    roof_l.hide_render = True

    # 15: Educational Cutaway — 3-фазный асинхронный тяговый электродвигатель (3-фазная медная обмотка, ротор, вентилятор!)
    _set_pose(root, crank=24.0)
    _set_collections_visible({"05_Traction_Motor_3Phase_AC"})
    hide_motor = [
        "Motor_Cutaway_OuterHousing", "Motor_Cutaway_FrontShield",
        "Motor_Cutaway_RearShield", "Motor_Cutaway_TermBox", "Motor_Cutaway_StatorUpperArc",
        "TM_FrameStrut",
    ]
    for nm in hide_motor:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    cut_l.hide_render = False
    floor.hide_render = True
    snap("15_engine_cutaway", (1.28, 9.68, 0.70), (0.42, 10.22, 0.34), lens=48.0)

    # 16: Educational Cutaway — компактный бортовой планетарно-конический редуктор низкопольной тележки!
    _set_collections_visible({"06_Gearbox_Planetary_Bevel"})
    hide_gbx = [
        "Gearbox_Cutaway_HousingUpper", "Gearbox_Cutaway_HousingLower",
        "Gearbox_Cutaway_InputBell", "GBX_TorqueReactionArm",
    ]
    for nm in hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (1.12, 10.36, 0.68), (0.50, 11.00, 0.33), lens=48.0)
    cut_l.hide_render = True

    # 17: Full 28.75-meter orthographic underbody — 3 тележки (2 моторные + безбалочная EEF!), колея 1435 мм, 2 сочленения, рельсовые тормоза!
    _set_collections_visible(all_tram_cols)
    for nm in hide_motor + hide_gbx:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
    _set_pose(root, hood=0.0)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody", (0.0, 0.0, -16.5), (0.0, 0.0, 0.33), ortho=True, ortho_scale=31.4, up_axis="X")

    print(f"\n[DONE] Rendered all 17 DUEWAG NGT 6C showcase JPEGs -> {S.DOCS_ASSETS}")


if __name__ == "__main__":
    main()
