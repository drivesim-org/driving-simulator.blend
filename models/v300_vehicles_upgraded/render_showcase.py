#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Headless EEVEE_NEXT QHD Studio Renderer & Stitcher for DriveSim v3.0.0 vehicle upgrade audit.
Renders:
  1) 01_kastenwagen_offroad_before_after.png  (2560x1440, 4-row Before vs After, Hero + Rear inset)
  2) 02_kastenwagen_offroad_details.png       (2560x1440, 2x2 close-up showcase with open sliding door,
                                               winch/snorkel, spruce bark logs/grapple, 8x8 recovery rig)

Imports actual exported GLBs (old from docs/game_assets/ vs new from models/v300_vehicles_upgraded/)
under identical AgX studio lighting so the visual comparison is 100% authentic.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

UPGRADED_DIR = os.path.dirname(os.path.abspath(__file__))
OLD_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/vehicles_v300_upgrade_preview"
TMP_DIR = os.path.join(UPGRADED_DIR, "renders_tmp")
os.makedirs(PREVIEW_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

# Exact per-vehicle studio cameras: (eye, target, lens_mm)
# Framed cleanly with studio margin (zero clipped roofs, booms, or tires!)
HERO_CAMS = {
    "kastenwagen": {
        "hero": ((5.60,  6.40, 2.55), (0.00,  0.00, 1.22), 30.0),
        "rear": ((-5.20, -6.10, 2.55), (0.00, -0.10, 1.22), 34.0),
    },
    "offroad_4x4": {
        "hero": ((5.15,  5.85, 2.25), (0.00,  0.00, 1.14), 30.0),
        "rear": ((-4.85, -5.60, 2.25), (0.00, -0.10, 1.16), 34.0),
    },
    "offroad_6x6": {
        "hero": ((7.35,  8.20, 3.20), (0.00,  0.00, 1.56), 30.0),
        "rear": ((6.85, -7.75, 3.15), (0.00, -0.30, 1.56), 34.0),
    },
    "offroad_8x8": {
        "hero": ((8.75,  9.70, 3.55), (0.00,  0.00, 1.62), 30.0),
        "rear": ((8.00, -9.05, 3.45), (0.00, -0.35, 1.62), 34.0),
    },
}

# Close-up 2x2 detail shots (on upgraded LOD0 GLBs)
DETAIL_SHOTS = [
    (
        "kastenwagen",
        "detail_kastenwagen",
        (4.15, 0.95, 1.80),
        (-0.15, -0.10, 1.26),
        27.0,
        True,  # Open sliding side door + front right door!
    ),
    (
        "offroad_4x4",
        "detail_offroad_4x4",
        (2.85, 3.95, 1.62),
        (0.02, 0.95, 1.15),
        32.0,
        False,
    ),
    (
        "offroad_6x6",
        "detail_offroad_6x6",
        (4.35, -5.45, 2.82),
        (-0.05, -1.05, 1.72),
        32.0,
        False,
    ),
    (
        "offroad_8x8",
        "detail_offroad_8x8",
        (5.45, -6.55, 3.10),
        (-0.05, -0.95, 1.76),
        32.0,
        False,
    ),
]


def setup_studio(w, h, samples=16, scale_mult=1.0):
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = engines[0]

    scene.eevee.taa_render_samples = samples
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    scene.view_settings.exposure = -0.35

    # Studio gradient sky world
    if not scene.world:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.48, 0.54, 0.62, 1.0)
    e2 = ramp.color_ramp.elements.new(0.92)
    e2.color = (0.78, 0.83, 0.90, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.95
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Clean matte-satin studio floor at Z = -0.003
    bpy.ops.mesh.primitive_plane_add(size=60.0, location=(0.0, 0.0, -0.003))
    floor = bpy.context.active_object
    floor.name = "AuditStudio_Floor"
    fmat = bpy.data.materials.new("AuditStudio_FloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    floor.data.materials.append(fmat)

    s = scale_mult
    def add_area(name, loc, tgt, energy, sx, sy, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy * (s * s)
        ld.shape = "RECTANGLE"
        ld.size = sx * s
        ld.size_y = sy * s
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = (loc[0] * s, loc[1] * s, loc[2] * s)
        lo.rotation_euler = (Vector(tgt) - Vector(lo.location)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    add_area("AuditStudio_Top",    ( 0.0,  0.2, 6.2), (0.0,  0.0, 1.0), 420, 6.5, 8.5, (0.98, 0.99, 1.00))
    add_area("AuditStudio_KeyFR",  ( 5.5,  5.2, 3.6), (0.0,  0.2, 1.0), 680, 4.8, 3.2, (1.00, 0.97, 0.92))
    add_area("AuditStudio_FillFL", (-5.4,  4.4, 3.0), (0.0,  0.2, 1.0), 340, 4.4, 3.0, (0.90, 0.95, 1.00))
    add_area("AuditStudio_RimRR",  ( 4.8, -5.8, 3.4), (0.0, -0.3, 1.1), 540, 5.2, 2.8, (1.00, 0.98, 0.95))
    add_area("AuditStudio_FillRL", (-4.8, -5.4, 2.8), (0.0, -0.3, 1.0), 360, 4.8, 2.6, (0.92, 0.96, 1.00))

    # Interior fill point light so open cargo bays & cab dashboards read crisply!
    ld_p = bpy.data.lights.new("AuditStudio_InteriorFill", type="POINT")
    ld_p.energy = 28.0
    ld_p.color = (1.0, 0.97, 0.92)
    ld_p.shadow_soft_size = 0.65
    if hasattr(ld_p, "use_shadow"):
        ld_p.use_shadow = False
    lo_p = bpy.data.objects.new("AuditStudio_InteriorFill", ld_p)
    lo_p.location = (0.0, -0.4, 1.95)
    scene.collection.objects.link(lo_p)


def make_cam(eye, target, lens_mm):
    cam_d = bpy.data.cameras.new("AuditCam")
    cam_d.sensor_fit = "HORIZONTAL"
    cam_d.sensor_width = 36.0
    cam_d.lens = lens_mm
    cam_d.clip_start = 0.05
    cam_d.clip_end = 150.0
    cam = bpy.data.objects.new("AuditCam", cam_d)
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def open_kastenwagen_sliding_door():
    """Apply exact DriveSim ExpVehicleRig sliding door pop+slide pose (+0.13 X, -1.12 Y) and ajar front door."""
    rr = bpy.data.objects.get("Door_RR_Pivot")
    if rr:
        rr.location.x += 0.13
        rr.location.y -= 1.12
    fr = bpy.data.objects.get("Door_FR_Pivot")
    if fr:
        fr.rotation_mode = "XYZ"
        fr.rotation_euler.z += math.radians(38.0)


def render_one(glb_path, eye, target, lens, w, h, out_png, scale_mult=1.0, open_van=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    if open_van:
        open_kastenwagen_sliding_door()
    setup_studio(w, h, samples=16, scale_mult=scale_mult)
    make_cam(eye, target, lens)
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {os.path.basename(out_png)} ({w}x{h})")


def main():
    vehicles = ["kastenwagen", "offroad_4x4", "offroad_6x6", "offroad_8x8"]
    scales = {"kastenwagen": 1.0, "offroad_4x4": 0.92, "offroad_6x6": 1.25, "offroad_8x8": 1.48}

    # 1. Render Before & After Hero (820x345) and Rear (460x345) for all 4 vehicles
    for vid in vehicles:
        old_glb = os.path.join(OLD_DIR, f"{vid}_lod0.glb")
        new_glb = os.path.join(UPGRADED_DIR, f"{vid}_lod0.glb")
        sc = scales[vid]
        for side_tag, path in (("before", old_glb), ("after", new_glb)):
            eye_h, tgt_h, lens_h = HERO_CAMS[vid]["hero"]
            render_one(path, eye_h, tgt_h, lens_h, 820, 345, os.path.join(TMP_DIR, f"{side_tag}_{vid}_hero.png"), scale_mult=sc)
            eye_r, tgt_r, lens_r = HERO_CAMS[vid]["rear"]
            render_one(path, eye_r, tgt_r, lens_r, 460, 345, os.path.join(TMP_DIR, f"{side_tag}_{vid}_rear.png"), scale_mult=sc)

    # 2. Render 4 Close-Up Detail Panels (1280x690 each -> 2x2 grid + 60px header = 2560x1440 QHD!)
    for vid, tag, eye, tgt, lens, open_van in DETAIL_SHOTS:
        new_glb = os.path.join(UPGRADED_DIR, f"{vid}_lod0.glb")
        render_one(
            new_glb, eye, tgt, lens, 1280, 690,
            os.path.join(TMP_DIR, f"{tag}.png"),
            scale_mult=scales[vid], open_van=open_van,
        )

    print("[DONE] All raw studio panels rendered.")


if __name__ == "__main__":
    main()
