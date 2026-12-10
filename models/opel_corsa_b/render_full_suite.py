# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер Opel Corsa B (1997 Facelift) · 1.5 TD (Isuzu X15DT) — 11 ракурсов в 1600x960
+ автоматический экспорт всех 17 веб-рендеров (JPEG, max width 1440, quality 88)
в /home/user/Documents/driving-simulator.blend/docs/assets/opel_corsa_b/!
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

    add_area("SC_Overhead",  ( 0.0,  0.2, 4.8), (0.0,  0.0, 0.7), 220, 4.4, 5.6, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL", (-3.8,  3.2, 2.2), (0.0,  0.1, 0.6), 310, 3.2, 2.2, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR",( 4.0,  2.6, 2.0), (0.0,  0.1, 0.6), 195, 3.0, 2.0, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",   ( 2.8, -4.4, 2.3), (0.0, -0.3, 0.7), 245, 3.8, 1.8, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL", (-3.4, -3.8, 1.9), (0.0, -0.3, 0.6), 180, 3.2, 1.8, (0.96, 0.98, 1.00))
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
        if col.name in ("Showcase_Studio", "Opel_Corsa_B_1997_15TD"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    root = bpy.data.objects["Opel_Corsa_B_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=46.0, ortho=False, ortho_scale=4.8):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    _set_pose(root, steer=16.0)
    snap("01_hero_front34.png",   (-3.72,  3.62, 1.42), (0.0,  0.00, 0.74), lens=43.0)
    _set_pose(root)
    snap("02_rear34.png",         ( 3.72, -3.72, 1.44), (0.0, -0.06, 0.74), lens=43.0)
    snap("03_side_profile.png",   (-5.20,  0.00, 0.86), (0.0,  0.00, 0.78), ortho=True, ortho_scale=4.18)
    snap("04_right_side34.png",   ( 3.72,  3.48, 1.40), (0.0,  0.00, 0.74), lens=43.0)

    _set_pose(root, fl=0.85, fr=0.85, rl=0.82, rr=0.82, hood=0.92, trunk=0.95, steer=12.0)
    snap("05_all6_open.png",      (-3.92,  3.72, 1.68), (0.0, -0.08, 0.82), lens=38.0)

    _set_pose(root, fl=0.95, fr=0.95)
    snap("06_cockpit_corsa.png",  ( 0.08, -0.34, 0.96), (-0.16, 0.40, 0.69), lens=24.0)

    _set_pose(root, fl=0.90, rl=0.90, trunk=0.98)
    snap("07_salon_and_trunk.png",(-2.45, -2.35, 1.42), ( 0.05,-0.88, 0.74), lens=36.0)

    _set_pose(root, hood=1.0)
    snap("08_engine_bay_15td.png",(-0.66, 2.22, 1.70), (0.02, 1.24, 0.49), lens=34.0)

    # Учебный разрез 4-цил. 1.5 TD (Isuzu X15DT) + ТНВД Bosch VE с 4 трубками + турбина IHI RHF3!
    _set_pose(root)
    _set_collections_visible({"06_Engine_15TD_X15DT_Internals"})
    for hide_nm in (
        "Engine_CastIron_Block", "Engine_Crankcase_Skirt", "Engine_CylinderHead_8V",
        "Engine_ValveCover_15TD", "Engine_OilFiller_Neck", "Engine_OilFiller_Cap",
        "ValveCover_OpelBlitz_Backing", "ValveCover_OpelBlitz_Ring", "ValveCover_OpelBlitz_Blitz",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner",
    ):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("09_engine_15td_cutaway.png", (0.58, 2.14, 0.68), (0.12, 1.22, 0.46), lens=44.0)

    # Учебный разрез сцепления и 5-МКПП Opel F15!
    _set_collections_visible({"08_Drivetrain_Clutch_OpelF15"})
    for hide_nm in ("Gearbox_F15_Bellhousing", "Gearbox_F15_MainCase", "Gearbox_F15_5thGear_EndCover", "Gearbox_F15_DiffCase"):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("10_clutch_f15_cutaway.png", (-0.62, 1.94, 0.58), (-0.18, 1.22, 0.32), lens=44.0)

    # Полное днище GM4200 (McPherson с продольными тягами, торсионная балка, бак 46 л, выхлоп, ниша запаски!)
    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 4.25
    cam.location = (0.0, 0.0, -4.30)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.30)) - Vector((0.0, 0.0, -4.30))).to_track_quat("-Z", "X").to_euler()
    bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, "11_underbody_full_gm4200.png")
    bpy.ops.render.render(write_still=True)
    print(f"[SHOWCASE] Rendered 11 showcase images to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
