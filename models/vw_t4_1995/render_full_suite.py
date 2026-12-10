# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер VW T4 (70X, 1995 Facelift «Langer Vorderwagen») Multivan · 2.5 TDI (ACV, 102 PS) —
11 ракурсов в высоком разрешении (HEADLESS!), адаптированных под высоту микроавтобуса 1.94 м + вывеску Driving School.
Включает экстерьер с брендингом DriveSim.org, правый борт со сдвижной дверью и хромированной рельсой,
все открытые панели (включая откаченную сдвижную дверь и поднятую высокую 5-ю дверь!),
кокпит VW T4 с 4-спицевым рулём и длинным напольным рычагом, 7-местный салон Multivan,
моторный отсек с верхним интеркулером TMIC, учебный разрез 5-ЦИЛИНДРОВОГО 2.5 TDI (ACV, 72° КВ),
учебный разрез DMF + 5-МКПП 02G и полный вид днища (торсионы + косые рычаги + подвесная запаска)!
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
    """Удаляет встроенную студию и строит эталонную студию шоукейса VW T4."""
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
    scene.view_settings.exposure = -0.58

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

    add_area("SC_Overhead",  ( 0.0,  0.2, 5.5), (0.0,  0.0, 1.0), 260, 4.8, 6.2, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-4.4,  3.8, 2.7), (0.0,  0.1, 0.9), 340, 3.6, 2.6, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 4.6,  3.2, 2.5), (0.0,  0.1, 0.9), 230, 3.4, 2.4, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 3.4, -4.8, 2.8), (0.0, -0.3, 1.0), 275, 4.0, 2.2, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-3.8, -4.4, 2.4), (0.0, -0.3, 0.9), 205, 3.6, 2.0, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.4, -1.9), (0.0,  1.4, 0.35), 280, 3.0, 3.0)
    ul2 = add_area("SC_UnderR", (0.0, -1.4, -1.9), (0.0, -1.4, 0.35), 280, 3.0, 3.0)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 140.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, rr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = 0.0
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "VW_T4_1995_Multivan_25TDI"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    root = bpy.data.objects["VW_T4_1995_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=42.0, ortho=False, ortho_scale=5.4):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # 01-04: Закрытый экстерьер (весь высокий фургон + вывеска Driving School с идеальными полями!)
    _set_pose(root, steer=16.0)
    snap("01_hero_front34.png",    (-4.85,  4.75, 1.88), (0.0,  0.05, 1.02), lens=40.0)
    _set_pose(root)
    snap("02_rear34.png",          ( 4.85, -4.85, 1.90), (0.0, -0.08, 1.02), lens=40.0)
    snap("03_side_profile.png",    (-6.80,  0.00, 1.06), (0.0,  0.00, 1.06), ortho=True, ortho_scale=5.45)
    snap("04_right_side34.png",    ( 4.85,  4.60, 1.88), (0.0,  0.05, 1.02), lens=40.0)

    # 05: Все открываемые панели открыты (вид справа-спереди 3/4, чтобы видно и КАПОТ, и ОТКАЧЕННУЮ СДВИЖНУЮ ДВЕРЬ, и 5-ю ДВЕРЬ!)
    _set_pose(root, fl=0.85, fr=0.82, rr=0.95, hood=0.92, trunk=0.95, steer=-12.0)
    snap("05_all_open.png",        ( 5.25,  4.75, 2.25), (0.0, -0.15, 1.15), lens=36.0)

    # 06: Кокпит VW T4 1995 (приборка 0..220 VW T4 2.5 TDI + 4-спицевый руль + длинный напольный рычаг!)
    _set_pose(root, fl=0.95, fr=0.95)
    snap("06_cockpit_t4.png",      (-0.12, -0.10, 1.42), (-0.24, 0.82, 0.98), lens=24.0)

    # 07: 7-местный салон Multivan сквозь широко открытую правую сдвижную дверь + поднятую 5-ю дверь!
    _set_pose(root, fr=0.85, rr=0.98, trunk=0.98)
    snap("07_multivan_7seats.png", ( 3.25, -0.95, 1.52), (-0.15, -0.85, 0.95), lens=32.0)

    # 08: Открытый моторный отсек 5-цил. 2.5 TDI (ACV) с верхним интеркулером TMIC!
    _set_pose(root, hood=1.0)
    snap("08_engine_bay_25tdi.png",(-0.78,  2.95, 2.08), ( 0.04, 1.66, 0.82), lens=34.0)

    # 09: Учебный разрез ПОПЕРЕЧНОГО 5-ЦИЛИНДРОВОГО ДВС 2.5 TDI (ACV): 5 поршней (72°), 5 шатунов, 5-канальный VP37!
    _set_pose(root)
    _set_collections_visible({"06_Engine_25TDI_ACV_5Cyl"})
    for hide_nm in (
        "Engine_CastIron_Block", "Engine_Crankcase_Skirt", "Engine_CylinderHead_10V",
        "Engine_ValveCover_25TDI", "Engine_OilFiller_Neck", "Engine_OilFiller_Cap",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner", "Cyl5_Liner",
    ):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("09_engine_acv_5cyl_cutaway.png", (0.72, 2.66, 0.82), (0.16, 1.64, 0.60), lens=44.0)

    # 10: Учебный разрез сцепления DMF + 5-МКПП VW 02G (5 пар шестерён, 3 бронзовых синхронизатора, дифф)!
    _set_collections_visible({"08_Drivetrain_Clutch_02G"})
    for hide_nm in ("Gearbox_02G_Bellhousing", "Gearbox_02G_MainCase", "Gearbox_02G_5thGear_EndCover", "Gearbox_02G_DiffCase"):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("10_clutch_02g_cutaway.png", (-0.75, 2.42, 0.72), (-0.22, 1.60, 0.42), lens=44.0)

    # 11: Полный ортографический вид днища VW T4 вдоль длинной оси кадра (торсионы + 5-цил. + бак + косые рычаги + подвесная запаска!)
    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 5.35
    cam.location = (0.0, 0.0, -5.00)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.35)) - Vector((0.0, 0.0, -5.00))).to_track_quat("-Z", "X").to_euler()
    bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, "11_underbody_full_t4.png")
    bpy.ops.render.render(write_still=True)
    print(f"[SHOWCASE] Rendered 11 showcase images to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
