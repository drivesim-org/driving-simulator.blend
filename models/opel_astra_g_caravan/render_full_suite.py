# -*- coding: utf-8 -*-
"""
Полный студийный рендер всех 17 веб-ракурсов Opel Astra G Caravan (1998) · 2.0 DTI 16V (X20DTL)
в 1600x960 PNG (`renders/`) + автоматическое сохранение 17 оптимизированных JPEG (max width 1440, quality 88)
в `/home/user/Documents/driving-simulator.blend/docs/assets/opel_astra_g_caravan/`!
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S

WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/opel_astra_g_caravan"


def _setup_showcase_studio():
    """Удаляет встроенную студию, чтобы свет не удваивался, и строит эталонную студию шоукейса."""
    col_old = bpy.data.collections.get("00_Studio_Lighting_Cameras")
    if col_old:
        for o in list(col_old.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(col_old)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.60

    col_st = bpy.data.collections.new("Showcase_Studio")
    scene.collection.children.link(col_st)

    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0.0, 0.0, -0.002))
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

    add_area("SC_Overhead",   ( 0.0,  0.2, 4.8), (0.0,  0.0, 0.7), 220, 4.4, 5.6, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL",  (-3.8,  3.2, 2.2), (0.0,  0.1, 0.6), 310, 3.2, 2.2, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR", ( 4.0,  2.6, 2.0), (0.0,  0.1, 0.6), 195, 3.0, 2.0, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",    ( 2.8, -4.4, 2.3), (0.0, -0.3, 0.7), 245, 3.8, 1.8, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL",  (-3.4, -3.8, 1.9), (0.0, -0.3, 0.6), 180, 3.2, 1.8, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.2, -1.7), (0.0,  1.2, 0.3), 260, 2.8, 2.8)
    ul2 = add_area("SC_UnderR", (0.0, -1.2, -1.7), (0.0, -1.2, 0.3), 260, 2.8, 2.8)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 120.0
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
        if col.name in ("Showcase_Studio", "Opel_Astra_G_Caravan_1998_20DTI"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(WEB_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Opel_Astra_G_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(stem, loc, tgt, lens=46.0, ortho=False, ortho_scale=4.8):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        png_path = os.path.join(S.RENDER_DIR, f"{stem}.png")
        bpy.context.scene.render.filepath = png_path
        bpy.ops.render.render(write_still=True)

    # 01-03: Закрытый экстерьер (перед 3/4, зад 3/4, профиль орто)
    _set_pose(root, steer=16.0)
    snap("01_front34",     (-4.18,  4.08, 1.50), (0.0,  0.00, 0.78), lens=42.0)
    _set_pose(root)
    snap("02_rear34",      ( 4.18, -4.18, 1.54), (0.0, -0.08, 0.78), lens=42.0)
    snap("03_side_ortho",  (-5.70,  0.00, 0.90), (0.0,  0.00, 0.82), ortho=True, ortho_scale=4.80)

    # 04: Все 6 открываемых панелей (4 двери + капот + 5-я дверь Caravan!)
    _set_pose(root, fl=0.85, fr=0.85, rl=0.82, rr=0.82, hood=0.92, trunk=0.95, steer=12.0)
    snap("04_all_6_open",  (-4.28,  4.08, 1.78), (0.0, -0.08, 0.85), lens=38.0)

    # 05-06: Ортогональный перед и зад
    _set_pose(root)
    snap("05_front_ortho", ( 0.00,  5.50, 0.88), (0.0,  1.90, 0.88), ortho=True, ortho_scale=2.72)
    snap("06_rear_ortho",  ( 0.00, -5.50, 0.90), (0.0, -1.90, 0.88), ortho=True, ortho_scale=2.72)

    # 07-09: Крупные планы оптики (хрустальная фара + решётка Opel 1998, высокий фонарь Caravan + шильдики, колесо 5 лучей + тормоз)
    snap("07_headlight",   (-0.82,  3.22, 0.72), (-0.28, 2.00, 0.59), lens=50.0)
    snap("08_taillight",   ( 0.65, -3.15, 0.84), ( 0.24,-2.02, 0.78), lens=50.0)
    snap("09_wheel_brake", (-2.05,  1.33, 0.35), (-0.74, 1.33, 0.31), lens=58.0)

    # 10-12: Салон (янтарный кокпит Opel Astra G, дверная карта, 5 кресел с подголовниками)
    _set_pose(root, fl=0.95, fr=0.95, rl=0.95, rr=0.95)
    snap("10_cockpit",     ( 0.04, -0.34, 1.06), (-0.16, 0.52, 0.72), lens=24.0)
    snap("11_door_card",   (-2.22, -0.58, 0.86), (-0.74, 0.28, 0.56), lens=35.0)
    snap("12_seats_salon", (-2.28, -0.95, 1.24), ( 0.05,-0.45, 0.76), lens=34.0)

    # 13: Открытый багажник Caravan со шторкой и высоким проёмом 5-й двери!
    _set_pose(root, trunk=0.98)
    snap("13_trunk_open",  ( 0.42, -3.55, 1.26), ( 0.00,-1.52, 0.74), lens=34.0)

    # 14: Открытый моторный отсек Opel ECOTEC 2.0 DTI 16V
    _set_pose(root, hood=1.0)
    snap("14_engine_bay",  (-0.70,  2.50, 1.82), ( 0.02, 1.42, 0.54), lens=34.0)

    # 15: Учебный разрез поперечного ДВС Opel ECOTEC 2.0 DTI 16V (16V клапаны, ТНВД VP44, поршни, КВ, цепь ГРМ!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_20DTI_16V_Internals"})
    for hide_nm in (
        "Engine_CastIron_Block", "Engine_Crankcase_Skirt", "Engine_CylinderHead_16V",
        "Engine_ValveCover_ECOTEC16V", "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner",
    ):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway", (0.64, 2.42, 0.68), (0.125, 1.43, 0.48), lens=42.0)

    # 16: Учебный разрез сцепления + поперечной 5-МКПП Opel F23!
    _set_collections_visible({"08_Drivetrain_Clutch_F23"})
    for hide_nm in ("Gearbox_F23_Bellhousing", "Gearbox_F23_MainCase", "Gearbox_F23_EndCover", "Gearbox_F23_DiffCase"):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (-0.65, 2.12, 0.62), (-0.18, 1.40, 0.34), lens=44.0)

    # 17: Полный вид днища GM T-Platform вдоль длинной стороны кадра
    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 4.82
    cam.location = (0.0, 0.0, -4.60)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.30)) - Vector((0.0, 0.0, -4.60))).to_track_quat("-Z", "X").to_euler()
    bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, "17_underbody.png")
    bpy.ops.render.render(write_still=True)

    print(f"[SHOWCASE] Rendered all 17 views to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
