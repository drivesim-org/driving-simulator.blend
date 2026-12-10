# -*- coding: utf-8 -*-
"""
Render 1280x720 EEVEE studio check PNGs for all 4 `roadwork_machinery` models into `renders/`:
  - renders/01_excavator.png
  - renders/02_road_roller.png
  - renders/03_bauwagen.png
  - renders/04_pallet_jack.png

Pass `--diag-rear` to additionally render temporary rear-3/4 verification views into
`/tmp/roadwork_diag/` for back-side visual QC.
"""

import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import common as C


SHOTS = [
    (
        "mini_excavator.blend",
        "01_excavator.png",
        (-5.35, 4.95, 2.38),
        ( 0.10, 0.85, 1.24),
        36.0,
        ( 5.00,-3.85, 2.40),
        ( 0.10, 0.50, 1.18),
    ),
    (
        "road_roller.blend",
        "02_road_roller.png",
        (-4.65, 4.35, 2.18),
        ( 0.00,-0.05, 1.20),
        36.0,
        ( 4.65,-4.35, 2.20),
        ( 0.00,-0.08, 1.22),
    ),
    (
        "bauwagen.blend",
        "03_bauwagen.png",
        (-6.45, 5.20, 2.55),
        ( 0.00, 0.32, 1.44),
        36.0,
        (-5.80,-5.45, 2.42),
        ( 0.00,-0.25, 1.40),
    ),
    (
        "pallet_jack.blend",
        "04_pallet_jack.png",
        (-1.92,-1.58, 1.16),
        ( 0.00, 0.28, 0.56),
        36.0,
        (-2.25, 2.10, 1.22),
        ( 0.00, 0.28, 0.54),
    ),
]


def _aim_camera(cam, loc, tgt, lens):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()


def main():
    os.makedirs(C.RENDER_DIR, exist_ok=True)
    diag_rear = "--diag-rear" in sys.argv
    diag_dir = "/tmp/roadwork_diag"
    if diag_rear:
        os.makedirs(diag_dir, exist_ok=True)

    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

    for blend_file, out_png, cam_loc, cam_tgt, lens, rear_loc, rear_tgt in SHOTS:
        if only is not None and out_png not in only:
            continue
        blend_path = os.path.join(BASE_DIR, blend_file)
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        cam = scene.camera
        _aim_camera(cam, cam_loc, cam_tgt, lens)

        out_path = os.path.join(C.RENDER_DIR, out_png)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] {out_path}")

        if diag_rear:
            _aim_camera(cam, rear_loc, rear_tgt, lens)
            rear_path = os.path.join(diag_dir, "rear_" + out_png)
            scene.render.filepath = rear_path
            bpy.ops.render.render(write_still=True)
            print(f"[DIAG]   {rear_path}")


if __name__ == "__main__":
    main()
