# -*- coding: utf-8 -*-
"""
Генератор полной серии из 17 студийных веб-рендеров BMW 5 Series E39 Touring (2000 Facelift) · 530d RWD!
Сохраняет:
- 17 оптимизированных JPEG (1440x864, quality=88) в /home/user/Documents/driving-simulator.blend/docs/assets/bmw_e39_touring/
  со строго требуемыми именами:
  01_front34.jpg .. 17_underbody.jpg
- и локальные копии в models/bmw_e39_touring/renders/ для быстрой проверки.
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
    """Удаляет встроенную студию и строит эталонную студию шоукейса для всех 17 ракурсов."""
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
    scene.render.image_settings.color_mode = "RGB"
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

    add_area("SC_Overhead",  ( 0.0,  0.2, 5.0), (0.0,  0.0, 0.7), 230, 4.6, 6.0, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-4.1,  3.5, 2.2), (0.0,  0.1, 0.6), 320, 3.4, 2.2, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 4.2,  2.8, 2.0), (0.0,  0.1, 0.6), 205, 3.2, 2.0, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 3.0, -4.6, 2.3), (0.0, -0.3, 0.7), 255, 3.8, 1.8, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-3.6, -4.0, 1.9), (0.0, -0.3, 0.6), 190, 3.4, 1.8, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.4, -1.8), (0.0,  1.4, 0.3), 270, 3.0, 3.0)
    ul2 = add_area("SC_UnderM", (0.0,  0.0, -1.8), (0.0,  0.0, 0.3), 240, 2.8, 2.8)
    ul3 = add_area("SC_UnderR", (0.0, -1.4, -1.8), (0.0, -1.4, 0.3), 270, 3.0, 3.0)
    for ul in (ul1, ul2, ul3):
        ul.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 120.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2, ul3]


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
        if col.name in ("Showcase_Studio", "BMW_E39_Touring_2000_530d"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(S.WEB_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["BMW_E39_Touring_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    only_set = set(os.environ.get("ONLY_VIEWS", "").split(",")) - {""}

    def snap(stem_name, loc, tgt, lens=46.0, ortho=False, ortho_scale=5.2, up_axis="Y"):
        if only_set and stem_name not in only_set:
            return
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", up_axis).to_euler()
        jpg_path = os.path.join(S.WEB_ASSETS_DIR, f"{stem_name}.jpg")
        bpy.context.scene.render.filepath = jpg_path
        bpy.ops.render.render(write_still=True)
        # Локальная копия в models/bmw_e39_touring/renders/
        import shutil
        shutil.copy2(jpg_path, os.path.join(S.RENDER_DIR, f"{stem_name}.jpg"))

    # 01..06: Внешние студийные виды BMW E39 Touring
    _set_pose(root, steer=15.0)
    snap("01_front34",    (-4.65,  4.55, 1.52), (0.0,  0.00, 0.78), lens=42.0)
    _set_pose(root)
    snap("02_rear34",     ( 4.65, -4.65, 1.55), (0.0, -0.10, 0.78), lens=42.0)
    snap("03_side_ortho", (-6.20,  0.00, 0.88), (0.0,  0.00, 0.80), ortho=True, ortho_scale=5.35)
    _set_pose(root, fl=0.85, fr=0.85, rl=0.82, rr=0.82, hood=0.92, trunk=0.95, steer=12.0)
    snap("04_all_6_open", (-4.75,  4.55, 1.85), (0.0, -0.10, 0.86), lens=38.0)
    _set_pose(root)
    snap("05_front_ortho", (0.0,  5.80, 0.84), (0.0,  2.00, 0.82), ortho=True, ortho_scale=2.55)
    snap("06_rear_ortho",  (0.0, -5.80, 0.84), (0.0, -2.00, 0.82), ortho=True, ortho_scale=2.55)

    # 07..09: Макро экстерьера — Angel Eyes + ноздри, L-фонарь Celis + 530d, колесо Style 33 + тормоз
    snap("07_headlight",   (-0.78,  3.25, 0.72), (-0.24,  2.26, 0.63), lens=54.0)
    snap("08_taillight",   ( 0.64, -3.38, 0.80), ( 0.24, -2.28, 0.72), lens=50.0)
    snap("09_wheel_brake", (-2.05,  1.55, 0.34), (-0.75,  1.55, 0.32), lens=58.0)

    # 10..13: Салон, дверная карта с тёмным орехом, 5 кресел с подголовниками, открытый багажник Touring
    _set_pose(root, fl=0.95, fr=0.95, rl=0.95, rr=0.95)
    snap("10_cockpit",     ( 0.04, -0.34, 1.03), (-0.18,  0.54, 0.73), lens=23.5)
    snap("11_door_card",   (-2.15, -0.55, 0.84), (-0.72,  0.34, 0.60), lens=36.0)
    snap("12_seats_salon", (-2.05, -0.68, 1.08), ( 0.00, -0.46, 0.76), lens=35.0)
    _set_pose(root, trunk=0.98)
    snap("13_trunk_open",  ( 0.48, -3.60, 1.28), ( 0.00, -1.72, 0.72), lens=34.0)

    # 14: Открытый моторный отсек рядной шестёрки M57D30
    _set_pose(root, hood=1.0)
    snap("14_engine_bay",  (-0.78,  2.85, 1.86), ( 0.00,  1.52, 0.56), lens=34.0)

    # 15: Учебный разрез ПРОДОЛЬНОЙ РЯДНОЙ ШЕСТЁРКИ BMW M57D30 (6 поршней, 6 шатунов, 6-коленный КВ, 24V DOHC, Common Rail!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_M57D30_R6_Internals"})
    hide_eng = [
        "Engine_Block_Wall_L", "Engine_Block_Skirt_L", "Engine_Block_FrontWall",
        "Engine_CylinderHead_SideWall_L", "Engine_CylinderHead_EndWall_Front",
        "Engine_OilPan_UpperSkirt", "Engine_OilPan_DeepSump",
    ] + [f"Engine_CylinderBore_{i}" for i in range(1, 7)] + [f"Engine_Block_FreezePlug_L_{i}" for i in range(1, 7)]
    for nm in hide_eng:
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway", (-0.88, 1.98, 0.68), (0.00, 1.52, 0.48), lens=44.0)

    # 16: Учебный разрез сцепления DMF + ПРОДОЛЬНОЙ 5-МКПП ZF S5D-390Z + Guibo + начало кардана RWD!
    _set_collections_visible({"08_Drivetrain_RWD_ZF5_Propshaft_Diff"})
    for nm in (
        "Gearbox_ZF_Bellhousing", "Gearbox_ZF_MainCase_Upper", "Gearbox_ZF_MainCase_Lower",
        "Gearbox_ZF_RearTailHousing", "Gearbox_ZF_CastRib_1", "Gearbox_ZF_CastRib_2",
        "Gearbox_ZF_CastRib_3", "Gearbox_ZF_CastRib_4", "Gearbox_ZF_CastRib_5",
    ):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (-0.82, 1.18, 0.56), (0.00, 0.94, 0.33), lens=44.0)

    # 17: Полный вид днища BMW E39 RWD (5-МКПП ZF -> карданный вал -> задний редуктор -> полуоси + алюминиевая подвеска!)
    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody", (0.0, 0.0, -5.00), (0.0, 0.0, 0.30), ortho=True, ortho_scale=5.40, up_axis="X")
    print(f"[SHOWCASE] Rendered all 17 web renders to {S.WEB_ASSETS_DIR}")


if __name__ == "__main__":
    main()
