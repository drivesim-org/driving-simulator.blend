# -*- coding: utf-8 -*-
"""
Studio EEVEE 4-view verification renderer (1280x720 PNG) for `em_doctor_nef`.

Renders into `renders/`:
- `01_front34.png`:        Front 3/4 hero view (mirrored hood NOTARZT, grille flashers, bumper stripes, lightbar)
- `02_rear34.png`:         Rear 3/4 view (rear diagonal chevrons, tailgate NOTARZT/112, rear roof beacons, side livery)
- `03_open_trunk_gear.png`: Open estate tailgate view (`open_trunk = 1.0`) inspecting trunk medical gear
- `04_side.png`:           Clean full left-side orthographic profile (waist stripe continuity, lightbar rail feet)

Always invoke via `flock /tmp/blender_eevee.lock blender --background ...`
to prevent GPU/EEVEE contention.
"""

import os
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(PROJECT_DIR, "EM_Doctor_NEF.blend")
RENDER_DIR = os.path.join(PROJECT_DIR, "renders")


def set_pose(root, fl=0.0, fr=0.0, rl=0.0, rr=0.0, hood=0.0, trunk=0.0, steer=0.0):
    """Apply clean pose values via the preserved BMW_E39_Touring_Root drivers."""
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    bpy.context.view_layer.update()


def add_trunk_fill_light():
    """Add a soft studio fill light aimed into the open trunk for crisp medical gear inspection."""
    ld = bpy.data.lights.new("Trunk_Inspection_Fill", type="AREA")
    ld.energy = 85.0
    ld.shape = "RECTANGLE"
    ld.size = 1.4
    ld.size_y = 0.8
    ld.color = (0.98, 0.99, 1.0)
    lo = bpy.data.objects.new("Trunk_Inspection_Fill", ld)
    loc = Vector((0.15, -3.15, 1.55))
    tgt = Vector((0.0, -1.68, 0.68))
    lo.location = loc
    lo.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(lo)
    lo.hide_render = True
    return lo


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    os.makedirs(RENDER_DIR, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.52

    root = bpy.data.objects["BMW_E39_Touring_Root"]

    cd = bpy.data.cameras.new("Check_Cam")
    cd.clip_start = 0.04
    cd.clip_end = 120.0
    cam = bpy.data.objects.new("Check_Cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam

    trunk_fill = add_trunk_fill_light()

    def snap(filename, loc, tgt, lens=42.0, ortho=False, ortho_scale=5.3):
        cam.data.type = "ORTHO" if ortho else "PERSP"
        if ortho:
            cam.data.ortho_scale = ortho_scale
        else:
            cam.data.lens = lens
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(RENDER_DIR, filename)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] Saved {out_path}")

    # 1. Front 3/4 hero shot (slight wheel turn for dynamism)
    set_pose(root, steer=14.0)
    trunk_fill.hide_render = True
    snap("01_front34.png", (-4.55, 4.45, 1.56), (0.0, 0.05, 0.80), lens=42.0)

    # 2. Rear 3/4 hero shot
    set_pose(root)
    snap("02_rear34.png", (4.55, -4.55, 1.58), (0.0, -0.10, 0.82), lens=42.0)

    # 3. Open estate trunk medical equipment close-up
    set_pose(root, trunk=0.98)
    trunk_fill.hide_render = False
    snap("03_open_trunk_gear.png", (0.28, -3.25, 1.24), (0.0, -1.68, 0.71), lens=35.0)

    # 4. Crisp full left-side orthographic profile
    set_pose(root)
    trunk_fill.hide_render = True
    snap("04_side.png", (-6.20, 0.00, 0.92), (0.0, 0.00, 0.84), ortho=True, ortho_scale=5.35)


if __name__ == "__main__":
    main()
