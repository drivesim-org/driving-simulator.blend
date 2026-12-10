# -*- coding: utf-8 -*-
"""
Полный студийный шоукейс-рендер Opel Zafira A (1999 Original Shape) · 2.0 DTI 16V (Flex7, FWD) —
ВСЕ 17 ОБЯЗАТЕЛЬНЫХ РАКУРСОВ (HEADLESS EEVEE, 1440x864 PNG -> веб-JPEG quality 88 в docs/assets/opel_zafira_a/):
  01_front34, 02_rear34, 03_side_ortho, 04_all_6_open, 05_front_ortho, 06_rear_ortho,
  07_headlight, 08_taillight, 09_wheel_brake, 10_cockpit, 11_door_card, 12_seats_salon,
  13_trunk_open, 14_engine_bay, 15_engine_cutaway, 16_gearbox_cutaway, 17_underbody.
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
import specs as S

WEB_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/assets/opel_zafira_a"


def _setup_showcase_studio():
    """Удаляет встроенную студию и строит эталонную студию шоукейса под Opel Zafira A (1.684 м)."""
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
    scene.render.image_settings.file_format = "PNG"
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

    add_area("SC_Overhead",   ( 0.0,  0.2, 5.2), (0.0,  0.0, 0.85), 240, 4.6, 5.8, (0.98, 0.99, 1.00))
    add_area("SC_KeyFrontL",  (-4.0,  3.5, 2.4), (0.0,  0.1, 0.78), 320, 3.2, 2.3, (1.00, 0.98, 0.95))
    add_area("SC_FillFrontR", ( 4.2,  2.9, 2.2), (0.0,  0.1, 0.78), 210, 3.0, 2.2, (0.92, 0.96, 1.00))
    add_area("SC_RimRear",    ( 3.0, -4.6, 2.5), (0.0, -0.2, 0.85), 260, 3.8, 2.0, (0.96, 0.98, 1.00))
    add_area("SC_FillRearL",  (-3.6, -4.0, 2.1), (0.0, -0.2, 0.78), 195, 3.2, 2.0, (0.96, 0.98, 1.00))
    ul1 = add_area("SC_UnderF", (0.0,  1.3, -1.8), (0.0,  1.3, 0.30), 270, 3.0, 3.0)
    ul2 = add_area("SC_UnderR", (0.0, -1.3, -1.8), (0.0, -1.3, 0.30), 270, 3.0, 3.0)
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
        if col.name in ("Showcase_Studio", "Opel_Zafira_A_1999_20DTI"):
            continue
        vis = col.name in keep_names
        for o in col.objects:
            o.hide_render = not vis


def main():
    bpy.ops.wm.open_mainfile(filepath=S.BLEND_PATH)
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    os.makedirs(WEB_ASSETS_DIR, exist_ok=True)
    root = bpy.data.objects["Opel_Zafira_A_Root"]
    cam, floor, under_lights = _setup_showcase_studio()

    def snap(stem, loc, tgt, lens=46.0, ortho=False, ortho_scale=5.0, up_axis="Y"):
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

    # 01: Front 3/4 Hero (steered front wheels!)
    _set_pose(root, steer=16.0)
    snap("01_front34", (-4.42,  4.32, 1.62), (0.0,  0.00, 0.88), lens=40.0)

    # 02: Rear 3/4
    _set_pose(root)
    snap("02_rear34",  ( 4.42, -4.38, 1.64), (0.0, -0.08, 0.88), lens=40.0)

    # 03: Side Orthographic Profile
    snap("03_side_ortho", (-6.00, 0.00, 0.96), (0.0, 0.00, 0.92), ortho=True, ortho_scale=4.85)

    # 04: All 6 Open (4 doors + hood + tailgate!)
    _set_pose(root, fl=0.85, fr=0.85, rl=0.82, rr=0.82, hood=0.92, trunk=0.95, steer=12.0)
    snap("04_all_6_open", (-4.68, 4.50, 1.92), (0.0, -0.08, 0.94), lens=36.0)

    # 05 & 06: Pure Front & Rear Orthographic
    _set_pose(root)
    snap("05_front_ortho", (0.0,  6.00, 0.96), (0.0,  2.00, 0.96), ortho=True, ortho_scale=3.00)
    snap("06_rear_ortho",  (0.0, -6.00, 0.96), (0.0, -2.00, 0.96), ortho=True, ortho_scale=3.00)

    # 07: Headlight + Trapezoidal Chrome-Framed Opel Grille + 3D Blitz + Fog Light Macro
    snap("07_headlight", (-0.82, 3.12, 0.78), (-0.24, 1.98, 0.58), lens=50.0)

    # 08: Tall 1999 Vertical Taillight + 2.0 DTI 16V Badge + Opel Blitz + GG ZA 199 Macro
    snap("08_taillight", ( 0.96, -3.32, 0.84), ( 0.42, -2.04, 0.78), lens=44.0)

    # 09: 15" 5-Spoke Opel Alloy Wheel (5x110, 3D Blitz) + Disc Brake Macro
    snap("09_wheel_brake", (-2.04, 1.3405, 0.35), (-0.735, 1.3405, 0.32), lens=56.0)

    # 10: Amber Opel Zafira A Cockpit (Amber Cluster, MID/TID, 3-Spoke Wheel, CDR 500, 3 AC Dials)
    _set_pose(root, fl=0.95, fr=0.95)
    snap("10_cockpit", (-0.10, -0.18, 1.18), (-0.16, 0.72, 0.84), lens=24.0)

    # 11: Sculpted Door Card + Jamb + Hinges (Front Left Open)
    snap("11_door_card", (-2.28, -0.45, 0.95), (-0.76, 0.40, 0.66), lens=35.0)

    # 12: 7-Seat Flex7 Cabin (2 + 3 + 2, all 7 headrests on 14 chrome posts!)
    _set_pose(root, fl=0.90, rl=0.90, trunk=0.98)
    snap("12_seats_salon", (-3.00, -2.68, 1.68), ( 0.04, -0.62, 0.88), lens=34.0)

    # 13: Open High Tailgate / Trunk + Row 3 Flex7 Seats
    _set_pose(root, trunk=1.0)
    snap("13_trunk_open", ( 0.52, -3.72, 1.32), ( 0.00, -1.55, 0.82), lens=32.0)

    # 14: Open Engine Bay (Transverse 2.0 DTI 16V ECOTEC + 3D Blitz)
    _set_pose(root, hood=1.0)
    snap("14_engine_bay", (-0.54, 2.74, 1.48), ( 0.02, 1.56, 0.58), lens=34.0)

    # 15: Educational Cutaway — Transverse Opel 2.0 DTI 16V (16 valves, pistons, crank, timing chain, Bosch VP44!)
    _set_pose(root)
    _set_collections_visible({"06_Engine_20DTI_16V_Internals"})
    for hide_nm in (
        "Engine_CastIron_Block", "Engine_Crankcase_Skirt", "Engine_CylinderHead_16V",
        "Engine_ValveCover_ECOTEC", "Engine_OilFiller_Neck", "Engine_OilFiller_Cap",
        "Cyl1_Liner", "Cyl2_Liner", "Cyl3_Liner", "Cyl4_Liner",
    ):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("15_engine_cutaway", (0.68, 2.54, 0.74), (0.12, 1.485, 0.54), lens=38.0)

    # 16: Educational Cutaway — Clutch + Transverse 5-Speed Opel F23 Gearbox!
    _set_collections_visible({"08_Drivetrain_Clutch_F23"})
    for hide_nm in ("Gearbox_F23_Bellhousing", "Gearbox_F23_MainCase", "Gearbox_F23_5thGear_EndCover", "Gearbox_F23_DiffCase"):
        o = bpy.data.objects.get(hide_nm)
        if o:
            o.hide_render = True
    snap("16_gearbox_cutaway", (-0.64, 2.20, 0.65), (-0.18, 1.445, 0.37), lens=44.0)

    # 17: Pure Orthographic Underbody (GM T-Platform: perimeter subframe, torsion beam, 58L tank, exhaust, spare basket!)
    all_car_cols = {c.name for c in bpy.data.collections if c.name != "Showcase_Studio"}
    _set_collections_visible(all_car_cols)
    floor.hide_render = True
    for ul in under_lights:
        ul.hide_render = False
    snap("17_underbody", (0.0, 0.0, -4.60), (0.0, 0.0, 0.30), ortho=True, ortho_scale=4.85, up_axis="X")

    print(f"[SHOWCASE] Rendered all 17 PNG showcase views to {S.RENDER_DIR}")


if __name__ == "__main__":
    main()
