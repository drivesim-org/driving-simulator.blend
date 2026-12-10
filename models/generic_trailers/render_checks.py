# SPDX-License-Identifier: AGPL-3.0-only
"""
Render 4 studio EEVEE 1280x720 check PNGs for the 3 trailers into `renders/`:
  - renders/01_car_trailer.png           (3/4 view + open tailgate ramp)
  - renders/02_drawbar_trailer.png       (3/4 view showing drawbar, tandem wheels, open 270 deg rear doors & wooden deck)
  - renders/03_semi_trailer_front34.png  (full 13.6 m semi-trailer front-left 3/4 view showing kingpin, landing legs, tri-axle)
  - renders/04_semi_trailer_rear_open.png (rear 3/4 view with 270 deg open doors revealing hollow cargo deck interior, locking rods & rear lights)

Note: Poses (opening tailgate/rear doors & extending landing legs) are applied strictly
in memory during rendering — the saved `.blend` and `.glb` files stay in clean rest pose!
Always invoke under `flock /tmp/blender_eevee.lock`.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import common as C


def _aim_camera(cam, loc, tgt, lens):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()


def _pose_car_trailer_open():
    tg = bpy.data.objects.get("Tailgate")
    if tg:
        # Drop tailgate ramp backward & downward cleanly onto the studio floor
        tg.rotation_euler.x = math.radians(109.5)


def _pose_drawbar_open():
    dl = bpy.data.objects.get("RearDoor_L")
    dr = bpy.data.objects.get("RearDoor_R")
    legs = bpy.data.objects.get("LandingLegs")
    if dl:
        dl.rotation_euler.z = -math.radians(266.0)
    if dr:
        dr.rotation_euler.z = +math.radians(266.0)
    if legs:
        # Extend landing leg -0.42 m down cleanly onto Z = 0.00 studio floor
        legs.location.z -= 0.42


def _pose_semi_front34():
    legs = bpy.data.objects.get("LandingLegs")
    if legs:
        # Deploy dual JOST landing legs cleanly to Z = 0.00 so uncoupled trailer stands grounded
        legs.location.z -= 0.42


def _pose_semi_rear_open():
    dl = bpy.data.objects.get("RearDoor_L")
    dr = bpy.data.objects.get("RearDoor_R")
    legs = bpy.data.objects.get("LandingLegs")
    if dl:
        # Left door swung wide open (~108 deg) so its twin stainless locking rods, handles & ECE R70 plate shine clearly!
        dl.rotation_euler.z = -math.radians(108.0)
    if dr:
        # Right door folded fully 266 deg cleanly flat against the right sidewall
        dr.rotation_euler.z = +math.radians(266.0)
    if legs:
        legs.location.z -= 0.42


SHOTS = [
    (
        "car_trailer.blend",
        "01_car_trailer.png",
        (-6.15, -4.40, 2.38),
        ( 0.05, -0.10, 0.90),
        34.0,
        _pose_car_trailer_open,
    ),
    (
        "drawbar_trailer.blend",
        "02_drawbar_trailer.png",
        (-11.40, -3.60, 2.82),
        ( 0.00,  1.35, 1.65),
        35.0,
        _pose_drawbar_open,
    ),
    (
        "semi_trailer.blend",
        "03_semi_trailer_front34.png",
        (-9.80, 14.80, 1.06),
        ( 0.00,  2.80, 2.02),
        32.0,
        _pose_semi_front34,
    ),
    (
        "semi_trailer.blend",
        "04_semi_trailer_rear_open.png",
        (-5.75, -9.85, 2.45),
        ( 0.25, -1.65, 2.02),
        33.0,
        _pose_semi_rear_open,
    ),
]

# Optional close-up diagnostic angles for front drawbars when `--diag` is passed
DIAG_SHOTS = [
    (
        "car_trailer.blend",
        "diag_car_front34.png",
        (-3.60, 4.95, 1.65),
        ( 0.00, 1.35, 0.88),
        36.0,
        None,
    ),
    (
        "drawbar_trailer.blend",
        "diag_drawbar_front34.png",
        (-5.40, 8.20, 2.15),
        ( 0.00, 2.85, 1.35),
        36.0,
        _pose_drawbar_open,
    ),
]


def render_list(shot_list, out_dir, only=None):
    os.makedirs(out_dir, exist_ok=True)
    for blend_file, out_png, cam_loc, cam_tgt, lens, pose_fn in shot_list:
        if only is not None and out_png not in only:
            continue
        blend_path = os.path.join(BASE_DIR, blend_file)
        bpy.ops.wm.open_mainfile(filepath=blend_path)
        if pose_fn is not None:
            pose_fn()
        bpy.context.view_layer.update()

        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        cam = scene.camera
        _aim_camera(cam, cam_loc, cam_tgt, lens)

        out_path = os.path.join(out_dir, out_png)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] {out_path}")


def main():
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    render_list(SHOTS, C.RENDER_DIR, only=only)
    if "--diag" in sys.argv:
        render_list(DIAG_SHOTS, "/tmp/generic_trailers_diag", only=only)


if __name__ == "__main__":
    main()
