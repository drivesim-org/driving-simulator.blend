# SPDX-License-Identifier: AGPL-3.0-only
"""
Render 4 studio EEVEE 1280x720 verification PNGs into `renders/`:
  1. `renders/01_loader_crane_stowed.png`  (Actros loader crane truck 3/4 view, boom stowed)
  2. `renders/02_loader_crane_deployed.png` (outriggers extended, jacks planted on Z=0, boom & 3 extensions articulated)
  3. `renders/03_tower_crane_full.png`     (dramatic 3/4 view of full 50 m lattice tower crane)
  4. `renders/04_tower_crane_cab_head.png` (close-up of slewing ring, glazed cab + joysticks, cathead, pendant ties, hoist winch & trolley)

Run under `flock /tmp/blender_eevee.lock`:
  flock /tmp/blender_eevee.lock blender --background --python render_checks.py
"""

import math
import os
import sys

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import crane_common as C


def _aim_camera(cam, loc, tgt, lens, clip_end=350.0):
    cam.data.type = "PERSP"
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = clip_end
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()


def _aim_hydraulic_ram(piv_name, rod_name, target_obj_name, target_local_pt):
    """Aim a two-piece hydraulic cylinder pivot + rod tip precisely at a posed clevis pin."""
    piv = bpy.data.objects.get(piv_name)
    rod = bpy.data.objects.get(rod_name)
    tgt_obj = bpy.data.objects.get(target_obj_name)
    if not (piv and rod and tgt_obj):
        return
    bpy.context.view_layer.update()
    parent_inv = piv.parent.matrix_world.inverted()
    p_a = piv.location.copy()
    p_b_world = tgt_obj.matrix_world @ Vector(target_local_pt)
    p_b = parent_inv @ p_b_world
    d = p_b - p_a
    length = d.length
    if length < 1e-4:
        return
    piv.rotation_euler = d.normalized().to_track_quat("Z", "X").to_euler()
    rod.location = Vector((0.0, 0.0, length))


def _pose_loader_crane(slew_deg, inner_deg, outer_deg, ext, outrig_frac, jack_stroke):
    """Apply exact articulated crane pose (matches ExpVehicleRig::setCraneState('loader'))."""
    turret = bpy.data.objects.get("Turret")
    inner = bpy.data.objects.get("InnerBoom")
    outer = bpy.data.objects.get("OuterBoom")
    if turret:
        turret.rotation_euler = (0.0, 0.0, math.radians(slew_deg))
    if inner:
        inner.rotation_euler = (math.radians(inner_deg), 0.0, 0.0)
    if outer:
        outer.rotation_euler = (math.radians(outer_deg), 0.0, 0.0)

    for idx, ename in enumerate(("BoomExt_1", "BoomExt_2", "BoomExt_3")):
        ep = bpy.data.objects.get(ename)
        if ep:
            base_y = 2.50 + 0.10 * idx
            ep.location.y = base_y + ext * 1.75 * (idx + 1)

    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        ou = bpy.data.objects.get(f"Outrigger_{stag}")
        jk = bpy.data.objects.get(f"Jack_{stag}")
        if ou:
            ou.location.x = sx * (1.20 + outrig_frac * 1.40)
        if jk:
            jk.location.z = -0.35 - jack_stroke

    # Aim lift and folding hydraulic cylinders at their exact posed clevis pins
    _aim_hydraulic_ram("LiftCyl_Pivot", "LiftCyl_Rod", "InnerBoom", (0.0, 0.77, -0.23))
    _aim_hydraulic_ram("FoldCyl_Pivot", "FoldCyl_Rod", "OuterBoom", (0.0, 0.52, -0.08))
    bpy.context.view_layer.update()


def _add_studio_tower_hook_and_ropes(trolley_y, rope_drop=11.0):
    """Add temporary studio-only hoist ropes + yellow/black hook block under Trolley (render only)."""
    turret = bpy.data.objects.get("Turret")
    col = C.get_or_create_collection("00_Studio_Lighting_Cameras")
    if turret is None:
        return
    sheave_z = 31.00
    jib_z = 31.30
    jib_len = 50.00
    # Horizontal jib hoist & trolley ropes along the jib
    C.make_rod("Studio_HoistRope_RootToTrolley", (0.0, 1.25, jib_z + 0.08),
               (0.10, trolley_y - 0.25, sheave_z + 0.12), radius=0.022, segments=6,
               mat_name="steel_wire_rope", col=col, parent=turret)
    C.make_rod("Studio_JibRope_TrolleyToTip", (-0.10, trolley_y + 0.25, sheave_z + 0.12),
               (0.0, jib_len - 0.15, jib_z + 0.12), radius=0.020, segments=6,
               mat_name="steel_wire_rope", col=col, parent=turret)
    # Twin vertical wire rope falls descending from the trolley sheaves
    hook_z = sheave_z - rope_drop
    for sx, stag in ((-1.0, "L"), (1.0, "R")):
        C.make_rod(f"Studio_FallRope_{stag}", (sx * 0.16, trolley_y, sheave_z),
                   (sx * 0.16, trolley_y, hook_z + 0.35), radius=0.022, segments=6,
                   mat_name="steel_wire_rope", col=col, parent=turret)
    # Yellow/black striped hook block hanging cleanly at the bottom of the falls
    C.make_box("Studio_HookBlock_Body", size=(0.56, 0.44, 0.62),
               location=(0.0, trolley_y, hook_z + 0.08), bevel=0.020,
               mat_name="hazard_yellow_black", col=col, parent=turret, box_uv_scale=1.2)
    C.make_cylinder("Studio_HookBlock_CrossPin", radius=0.075, depth=0.62, segments=14, axis="X",
                    location=(0.0, trolley_y, hook_z - 0.24), mat_name="forged_steel", col=col, parent=turret)
    C.make_tube_path(
        "Studio_HookBlock_Hook",
        [(0.0, trolley_y, hook_z - 0.24), (0.0, trolley_y, hook_z - 0.46),
         (0.0, trolley_y - 0.18, hook_z - 0.62), (0.0, trolley_y - 0.14, hook_z - 0.86),
         (0.0, trolley_y + 0.06, hook_z - 0.94), (0.0, trolley_y + 0.24, hook_z - 0.82),
         (0.0, trolley_y + 0.26, hook_z - 0.62)],
        radius=0.055, segments=10, mat_name="tower_yellow", col=col, parent=turret
    )


def _render_to(out_path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {out_path}")


def main():
    os.makedirs(C.RENDER_DIR, exist_ok=True)
    diag = "--diag" in sys.argv
    diag_dir = "/tmp/cranes_diag"
    if diag:
        os.makedirs(diag_dir, exist_ok=True)

    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))

    # ---- Shot 1: Loader Crane Truck — Stowed Road Configuration (3/4 front-left) ----
    if only is None or "01_loader_crane_stowed.png" in only:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "loader_crane_truck.blend"))
        _pose_loader_crane(slew_deg=0.0, inner_deg=78.0, outer_deg=-166.0, ext=0.0,
                           outrig_frac=0.0, jack_stroke=0.0)
        cam = bpy.context.scene.camera
        _aim_camera(cam, loc=(-10.6, 7.6, 3.65), tgt=(0.0, -0.45, 1.78), lens=36.0)
        _render_to(os.path.join(C.RENDER_DIR, "01_loader_crane_stowed.png"))
        if diag:
            _aim_camera(cam, loc=(10.2, -9.8, 3.65), tgt=(0.0, -0.8, 1.55), lens=36.0)
            _render_to(os.path.join(diag_dir, "diag_01_loader_rear34.png"))

    # ---- Shot 2: Loader Crane Truck — Deployed Working Stance (outriggers, jacks, 3 extensions) ----
    if only is None or "02_loader_crane_deployed.png" in only:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "loader_crane_truck.blend"))
        _pose_loader_crane(slew_deg=105.0, inner_deg=38.0, outer_deg=-24.0, ext=0.82,
                           outrig_frac=1.0, jack_stroke=0.50)
        cam = bpy.context.scene.camera
        _aim_camera(cam, loc=(-13.8, 12.6, 4.95), tgt=(-2.6, 0.10, 2.35), lens=32.0)
        _render_to(os.path.join(C.RENDER_DIR, "02_loader_crane_deployed.png"))

    # ---- Shot 3: 50 m Lattice Tower Crane — Dramatic Full 3/4 View ----
    if only is None or "03_tower_crane_full.png" in only:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "tower_crane.blend"))
        trolley = bpy.data.objects.get("Trolley")
        if trolley:
            trolley.location.y = 24.0
        _add_studio_tower_hook_and_ropes(trolley_y=24.0, rope_drop=13.5)
        bpy.context.view_layer.update()
        cam = bpy.context.scene.camera
        _aim_camera(cam, loc=(-59.0, 55.0, 22.5), tgt=(0.0, 17.5, 20.2), lens=28.0, clip_end=500.0)
        _render_to(os.path.join(C.RENDER_DIR, "03_tower_crane_full.png"))
        if diag:
            _aim_camera(cam, loc=(11.0, 11.0, 4.6), tgt=(0.0, 0.0, 1.9), lens=35.0, clip_end=250.0)
            _render_to(os.path.join(diag_dir, "diag_03_tower_base.png"))

    # ---- Shot 4: Tower Crane — Close-Up of Slewing Ring, Glazed Cab, Cathead, Winch & Trolley ----
    if only is None or "04_tower_crane_cab_head.png" in only:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "tower_crane.blend"))
        trolley = bpy.data.objects.get("Trolley")
        if trolley:
            trolley.location.y = 5.4
        _add_studio_tower_hook_and_ropes(trolley_y=5.4, rope_drop=6.5)
        bpy.context.view_layer.update()
        cam = bpy.context.scene.camera
        _aim_camera(cam, loc=(15.8, 13.8, 33.6), tgt=(0.0, -1.0, 34.4), lens=28.0, clip_end=350.0)
        _render_to(os.path.join(C.RENDER_DIR, "04_tower_crane_cab_head.png"))
        if diag:
            # Close-up right into the panoramic operator cab interior (joysticks & LMI screen)
            _aim_camera(cam, loc=(4.25, 4.25, 31.30), tgt=(1.70, 1.62, 30.82), lens=38.0, clip_end=200.0)
            _render_to(os.path.join(diag_dir, "diag_04_cab_interior.png"))


if __name__ == "__main__":
    main()
