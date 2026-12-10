# -*- coding: utf-8 -*-
"""
Студийный шоукейс-рендер VW Lupo (6X, 1998) · 1.4 TDI PD (AMF, 75 л.с.) — 11 ракурсов в 1600×960 (HEADLESS!).
Включает экстерьер Candy White с круглыми фарами и поворотниками, брендингом DriveSim.org и коробом Driving School,
4 открытые панели 3-дверного хэтчбека, сине-красный кокпит Lupo с 2 глубокими круглыми колодцами,
4-местный салон с кольцевыми подголовниками, открытый багажник 130 л с 14" докаткой,
подкапотное пространство 1.4 TDI PD (AMF), учебный разрез 3-цил. ДВС, разрез 5-МКПП и полное днище VW A00.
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
    ul1 = add_area("SC_UnderF", (0.0,  1.1, -1.7), (0.0,  1.1, 0.3), 260, 2.8, 2.8)
    ul2 = add_area("SC_UnderR", (0.0, -1.1, -1.7), (0.0, -1.1, 0.3), 260, 2.8, 2.8)
    ul1.hide_render = True
    ul2.hide_render = True

    cd = bpy.data.cameras.new("Showcase_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 120.0
    cam = bpy.data.objects.new("Showcase_Cam", cd)
    col_st.objects.link(cam)
    scene.camera = cam
    return cam, fl, [ul1, ul2]


def _set_pose(root, fl=0, fr=0, hood=0, trunk=0, steer=0):
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = 0.0
    root["open_door_RR"] = 0.0
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def _set_collections_visible(keep_names):
    for col in bpy.data.collections:
        if col.name in ("Showcase_Studio", "VW_Lupo_6X_1998_14TDI"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    root = bpy.data.objects["VW_Lupo_6X_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(fname, loc, tgt, lens=46.0, ortho=False, ortho_scale=4.5):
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
    snap("01_hero_front34.png",   (-3.55,  3.45, 1.44), (0.0,  0.00, 0.76), lens=44.0)
    _set_pose(root)
    snap("02_rear34.png",         ( 3.55, -3.55, 1.46), (0.0, -0.05, 0.76), lens=44.0)
    snap("03_side_profile.png",   (-5.00,  0.00, 0.88), (0.0,  0.00, 0.80), ortho=True, ortho_scale=4.05)
    snap("04_right_side34.png",   ( 3.55,  3.35, 1.42), (0.0,  0.00, 0.76), lens=44.0)

    _set_pose(root, fl=0.85, fr=0.85, hood=0.92, trunk=0.95, steer=12.0)
    snap("05_all6_open.png",      (-3.85,  3.60, 1.68), (0.0, -0.06, 0.84), lens=38.0)

    _set_pose(root, fl=0.95, fr=0.95)
    snap("06_cockpit_lupo6x.png", ( 0.08, -0.40, 0.98), (-0.18, 0.34, 0.70), lens=24.0)

    _set_pose(root, fl=0.90, trunk=0.98)
    snap("07_salon_and_trunk.png",(-2.35, -2.25, 1.42), ( 0.05,-0.84, 0.76), lens=36.0)

    _set_pose(root, hood=1.0)
    snap("08_engine_bay_14tdi.png",(-0.65, 2.10, 1.68), (0.02, 1.15, 0.50), lens=34.0)

    _set_pose(root)
    _set_collections_visible({"06_Engine_14TDI_AMF_Internals"})
    for hide_nm in (
        "Engine_CastIron_Block", "Engine_Crankcase_Skirt", "Engine_CylinderHead_8V",
        "Engine_ValveCover_TDI", "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner",
    ):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("09_engine_14tdi_cutaway.png", (0.55, 2.04, 0.66), (0.11, 1.17, 0.46), lens=44.0)

    _set_collections_visible({"08_Drivetrain_Clutch_02J"})
    for hide_nm in ("Gearbox_02J_Bellhousing", "Gearbox_02J_MainCase", "Gearbox_02J_5thGear_EndCover", "Gearbox_02J_DiffCase"):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("10_clutch_gbx_cutaway.png", (-0.62, 1.86, 0.58), (-0.18, 1.15, 0.32), lens=44.0)

    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 4.05
    cam.location = (0.0, 0.0, -4.20)
    cam.rotation_euler = (Vector((0.0, 0.0, 0.30)) - Vector((0.0, 0.0, -4.20))).to_track_quat("-Z", "X").to_euler()
    bpy.context.scene.render.filepath = os.path.join(S.RENDER_DIR, "11_underbody_full_a00.png")
    bpy.ops.render.render(write_still=True)
    print(f"[SHOWCASE] Rendered 11 showcase images to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
