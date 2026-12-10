# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер VW Sharan I (7M, 1995–1999 Original Shape) 1.9 TDI (AFN) — 11 ракурсов (HEADLESS!).
Включает экстерьер Candy White + DriveSim.org + Driving School между рейлингами, 6 открытых панелей,
зелёный кокпит Sharan 1997 с 4-спицевым рулём, 3-рядный 7-местный салон + открытую 5-ю дверь,
поперечный моторный отсек 1.9 TDI (AFN), учебный разрез ДВС AFN, разрез 5-МКПП и полное днище 7M!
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
    """Удаляет встроенную студию и строит эталонную студию шоукейса под высокий 1.76 м MPV."""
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

    bpy.ops.mesh.primitive_plane_add(size=44.0, location=(0.0, 0.0, -0.002))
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

    add_area("SC_Overhead",  ( 0.0,  0.2, 5.4), (0.0,  0.0, 0.9), 240, 4.8, 6.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-4.2,  3.6, 2.5), (0.0,  0.1, 0.8), 320, 3.4, 2.4, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 4.4,  3.0, 2.3), (0.0,  0.1, 0.8), 205, 3.2, 2.2, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 3.2, -4.8, 2.6), (0.0, -0.3, 0.9), 255, 4.0, 2.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-3.8, -4.2, 2.2), (0.0, -0.3, 0.8), 190, 3.4, 2.0, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.4, -1.8), (0.0,  1.4, 0.3), 270, 3.0, 3.0)
    ul2 = add_area("SC_UnderR", (0.0, -1.4, -1.8), (0.0, -1.4, 0.3), 270, 3.0, 3.0)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 120.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rl=0, rr=0, hood=0, tail=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_tailgate"] = float(tail)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "VW_Sharan_I_7M_1997_19TDI"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    root = bpy.data.objects["VW_Sharan_7M_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=46.0, ortho=False, ortho_scale=5.2):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # 01-04: Закрытый экстерьер (высокий 1.76 м MPV + короб Driving School целиком в кадре с полями!)
    _set_pose(root, steer=16.0)
    snap("01_hero_front34.png",   (-4.70,  4.60, 1.75), (0.0,  0.00, 0.94), lens=40.0)
    _set_pose(root)
    snap("02_rear34.png",         ( 4.70, -4.65, 1.78), (0.0, -0.10, 0.94), lens=40.0)
    snap("03_side_profile.png",   (-6.20,  0.00, 1.04), (0.0,  0.00, 1.00), ortho=True, ortho_scale=5.15)
    snap("04_right_side34.png",   ( 4.70,  4.45, 1.74), (0.0,  0.00, 0.94), lens=40.0)

    # 05: Все 6 открываемых панелей (4 двери + покатый капот + высокая 5-я дверь MPV!)
    _set_pose(root, fl=0.85, fr=0.85, rl=0.82, rr=0.82, hood=0.92, tail=0.95, steer=12.0)
    snap("05_all6_open.png",      (-4.95,  4.75, 2.05), (0.0, -0.10, 1.02), lens=36.0)

    # 06: Зелёный кокпит VW Sharan I (1997) с 4-спицевым рулём, VW Beta/Gamma и 3 крутилками A/C!
    _set_pose(root, fl=0.95, fr=0.95)
    snap("06_cockpit_sharan.png", (-0.10, -0.14, 1.24), (-0.18, 0.78, 0.88), lens=25.0)

    # 07: 3-рядный 7-местный салон (2+3+2) + открытая 5-я дверь MPV!
    _set_pose(root, fl=0.90, rl=0.90, tail=0.98)
    snap("07_salon_7seat_open.png", (-3.15, -2.85, 1.78), ( 0.05, -0.70, 0.94), lens=34.0)

    # 08: Открытый моторный отсек поперечного 1.9 TDI (AFN)
    _set_pose(root, hood=1.0)
    snap("08_engine_bay_19tdi.png", (-0.56, 2.88, 1.56), (0.02, 1.66, 0.62), lens=34.0)

    # 09: Учебный разрез ПОПЕРЕЧНОГО ДВС 1.9 TDI (AFN): поршни, кольца, шатуны, КВ, ТНВД VP37, ГРМ!
    _set_pose(root)
    _set_collections_visible({"06_Engine_19TDI_AFN_Internals"})
    for hide_nm in (
        "Engine_CastIron_Block", "Engine_Crankcase_Skirt", "Engine_CylinderHead_8V",
        "Engine_ValveCover_TDI", "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner",
    ):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("09_engine_afn_cutaway.png", (0.58, 2.46, 0.74), (0.13, 1.56, 0.54), lens=44.0)

    # 10: Учебный разрез сцепления DMF + ПОПЕРЕЧНОЙ 5-МКПП (5 пар шестерён, 3 синхронизатора, дифф, ШРУСы)!
    _set_collections_visible({"08_Drivetrain_Clutch_006"})
    for hide_nm in ("Gearbox_02J_Bellhousing", "Gearbox_02J_MainCase", "Gearbox_02J_5thGear_EndCover", "Gearbox_02J_DiffCase"):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("10_clutch_gearbox_cutaway.png", (-0.65, 2.28, 0.66), (-0.18, 1.52, 0.38), lens=44.0)

    # 11: Полный вид днища VW Sharan 7M (4.62 м целиком: McPherson, косые рычаги, 70л бак, подвесная запаска, TDI выхлоп!)
    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 5.20
    cam.location = (0.0, 0.0, -4.80)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.32)) - Vector((0.0, 0.0, -4.80))).to_track_quat("-Z", "X").to_euler()
    bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, "11_underbody_full_7m.png")
    bpy.ops.render.render(write_still=True)
    print(f"[SHOWCASE] Rendered 11 showcase images to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
