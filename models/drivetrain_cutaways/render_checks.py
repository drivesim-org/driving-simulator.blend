# SPDX-License-Identifier: AGPL-3.0-only
# -*- coding: utf-8 -*-
"""
Render 4 studio EEVEE 1280x720 verification PNGs into `renders/`:
  - 01_manual_pip_engaged.png     (exact PiP camera angle, clutch engaged, Cyl 1 firing)
  - 02_manual_clutch_open_shift.png (exact PiP angle, clutch visibly open & Synchro_34 shifted)
  - 03_auto_pip_view.png          (exact PiP angle showing torque converter + planetary + bands)
  - 04_closeup_gears_and_pistons.png (macro close-up verifying helical teeth, pistons, rods & rims)

Always invoke under `flock /tmp/blender_eevee.lock`:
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

import gear_utils as G


def _aim_camera(cam, loc, tgt, fov_deg=34.0):
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24.0
    cam.data.lens = 12.0 / math.tan(math.radians(fov_deg * 0.5))
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat("-Z", "Y").to_euler()


def _set_material_emissive(mat_name, hex_color, strength, base_hex=None):
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.node_tree:
        return
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if not bsdf:
        return
    if base_hex is not None:
        bsdf.inputs["Base Color"].default_value = G.hex_to_linear(base_hex)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = G.hex_to_linear(hex_color)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = strength


def _pose_engine_kinematics(crank_angle_rad, fire_cyl=1):
    """
    Pose Crankshaft, Camshaft, Pistons 1..4, Rods 1..4, and CombustionGlow_1..4
    using the exact `src/render/drivetrainview.cpp` slider-crank equations!
    Note: glTF `rotation.z = -a` corresponds to Blender `rotation_euler.y = +a`.
    """
    crank = bpy.data.objects.get("Crankshaft")
    cam = bpy.data.objects.get("Camshaft")
    if crank:
        crank.rotation_euler.y = +crank_angle_rad
    if cam:
        cam.rotation_euler.y = +crank_angle_rad * 0.5

    for i in range(4):
        th = crank_angle_rad + G.CRANK_PHASE[i]
        pin_x = G.CRANK_R * math.sin(th)
        pin_z = G.CRANK_R * math.cos(th)
        piston_z = pin_z + math.sqrt(max(1e-6, G.ROD_L * G.ROD_L - pin_x * pin_x))
        # In Blender coords, glTF rotation.z = +rodTilt maps to Blender rotation_euler.y = -rodTilt
        rod_tilt = math.asin(max(-0.95, min(0.95, pin_x / G.ROD_L)))

        p_obj = bpy.data.objects.get(f"Piston_{i+1}")
        r_obj = bpy.data.objects.get(f"Rod_{i+1}")
        if p_obj:
            p_obj.location.z = piston_z
        if r_obj:
            r_obj.location.z = piston_z
            r_obj.rotation_euler.y = -rod_tilt

        if (i + 1) == fire_cyl:
            _set_material_emissive(f"CombustionGlow_{i+1}", "#FF5408", 3.6, base_hex="#FF8218")
        else:
            _set_material_emissive(f"CombustionGlow_{i+1}", "#FF4808", 0.06, base_hex="#262A34")


def _configure_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"


def _render(scene, filename):
    os.makedirs(G.RENDER_DIR, exist_ok=True)
    out_path = os.path.join(G.RENDER_DIR, filename)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {out_path}")
    return out_path


def main():
    # Exact PiP camera coordinates matching `src/render/drivetrainview.cpp`
    # glTF (+1.55, +0.68, +0.95) -> Blender (+1.55, -0.95, +0.68)
    # glTF lookAt (0.0, +0.07, +0.06) -> Blender (0.0, -0.06, +0.07)
    pip_loc = (1.55, -0.95, 0.68)
    pip_tgt = (0.00, -0.05, 0.07)

    # -------------------------------------------------------------------------
    # Shot 1: Manual PiP Engaged (clutch closed, 2nd gear engaged, Cyl 1 firing)
    # -------------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "cutaway_manual.blend"))
    scene = bpy.context.scene
    _configure_render(scene)
    _pose_engine_kinematics(math.radians(32.0), fire_cyl=1)
    # Engage Synchro_12 cleanly into 2nd gear (-0.044 in Blender Y) with emerald active highlight
    s12 = bpy.data.objects.get("Synchro_12")
    if s12:
        s12.location.y -= 0.044
    _set_material_emissive("SynchroBrass_12", "#18E090", 0.85)
    _aim_camera(scene.camera, pip_loc, pip_tgt, fov_deg=34.0)
    _render(scene, "01_manual_pip_engaged.png")

    # -------------------------------------------------------------------------
    # Shot 2: Manual Clutch Open & Synchro_34 Mid-Shift (visibly separated clutch!)
    # -------------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "cutaway_manual.blend"))
    scene = bpy.context.scene
    _configure_render(scene)
    _pose_engine_kinematics(math.radians(28.0), fire_cyl=1)

    # Apply exact `drivetrainview.cpp` clutchSmooth_ = 1.0 axial translations!
    # glTF +Z translates along Blender -Y.
    cd = bpy.data.objects.get("ClutchDisc")
    pp = bpy.data.objects.get("PressurePlate")
    tb = bpy.data.objects.get("ThrowoutBearing")
    if cd:
        cd.location.y -= 0.042
    if pp:
        pp.location.y -= 0.068
    if tb:
        tb.location.y += 0.022
    _set_material_emissive("ClutchFriction_Active", "#1FD2FF", 1.35)

    # Shift Synchro_34 onto 3rd gear (+0.044 in Blender Y -> glTF -0.044) with bright amber shift glow
    s34 = bpy.data.objects.get("Synchro_34")
    if s34:
        s34.location.y += 0.044
    _set_material_emissive("SynchroBrass_34", "#FFAA1A", 1.35)

    _aim_camera(scene.camera, pip_loc, pip_tgt, fov_deg=34.0)
    _render(scene, "02_manual_clutch_open_shift.png")

    # -------------------------------------------------------------------------
    # Shot 3: Automatic PiP View (torque converter + planetary sun/planets/ring + bands)
    # -------------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "cutaway_auto.blend"))
    scene = bpy.context.scene
    _configure_render(scene)
    _pose_engine_kinematics(math.radians(32.0), fire_cyl=1)
    # Highlight active torque converter fluid coupling (cyan slip) and active ClutchBand_1 (1st gear)
    _set_material_emissive("StatorFluid_Active", "#1AC8FF", 1.45)
    _set_material_emissive("ClutchBand_Active_1", "#22D88A", 0.95)
    _aim_camera(scene.camera, pip_loc, pip_tgt, fov_deg=34.0)
    _render(scene, "03_auto_pip_view.png")

    # -------------------------------------------------------------------------
    # Shot 4: Macro Close-up verifying crisp helical gear teeth, pistons, rods & cutaway rims
    # -------------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE_DIR, "cutaway_manual.blend"))
    scene = bpy.context.scene
    _configure_render(scene)
    _pose_engine_kinematics(math.radians(36.0), fire_cyl=1)
    # Slightly open clutch (0.75) + shift Synchro_12 so macro shows pistons, rods, clutch springs & helical teeth!
    cd = bpy.data.objects.get("ClutchDisc")
    pp = bpy.data.objects.get("PressurePlate")
    tb = bpy.data.objects.get("ThrowoutBearing")
    if cd:
        cd.location.y -= 0.032
    if pp:
        pp.location.y -= 0.052
    if tb:
        tb.location.y += 0.016
    s12 = bpy.data.objects.get("Synchro_12")
    if s12:
        s12.location.y += 0.036
    _aim_camera(scene.camera, (1.10, -0.34, 0.38), (0.00, +0.04, +0.10), fov_deg=34.0)
    _render(scene, "04_closeup_gears_and_pistons.png")


if __name__ == "__main__":
    main()
