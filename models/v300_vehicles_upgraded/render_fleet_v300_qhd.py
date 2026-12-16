#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""
Headless EEVEE_NEXT studio close-up renderer for the 4 DriveSim v3.0.0 upgraded fleet vehicles:
  1. offroad_6x6  (Heavy 6x6 Timber Logging Truck with PolyHaven bark logs & Palfinger crane)
  2. kastenwagen  (Mercedes-Benz Sprinter 901 3.5t Cargo Van)
  3. bus_citaro   (Mercedes-Benz Citaro O530 1998 KVG Kassel City Bus)
  4. bus_setra    (Setra S315NF 1996 NVV Regional Low-Entry Bus)

Renders 4 high-resolution 1280x690 panels per vehicle (16 total) to be stitched into
four 2560x1440 QHD audit sheets in fleet_v300_preview/.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

UPGRADED_DIR = os.path.dirname(os.path.abspath(__file__))
TMP_DIR = os.path.join(UPGRADED_DIR, "fleet_renders_tmp")
os.makedirs(TMP_DIR, exist_ok=True)

# (vehicle_id, scale_mult, [(shot_tag, eye, target, lens_mm, mode), ...])
VEHICLE_SHOTS = [
    (
        "offroad_6x6",
        1.28,
        [
            ("hero",   ( 6.60,  7.40, 3.05), ( 0.00, -0.10, 1.65), 32.0, "exterior"),
            ("logs",   ( 3.65, -4.95, 2.75), (-0.05, -1.25, 1.85), 32.0, "exterior"),
            ("crane",  ( 4.15,  1.45, 3.20), ( 0.15, -0.85, 2.25), 30.0, "exterior"),
            ("front",  (-3.75,  5.60, 1.95), ( 0.00,  2.35, 1.48), 32.0, "exterior"),
        ],
    ),
    (
        "kastenwagen",
        1.00,
        [
            ("hero",   ( 5.05,  5.75, 2.32), ( 0.00,  0.00, 1.22), 32.0, "exterior"),
            ("front",  ( 1.95,  4.45, 1.18), ( 0.05,  2.65, 0.86), 38.0, "exterior"),
            ("cargo",  ( 4.00,  0.90, 1.78), (-0.15, -0.10, 1.26), 27.0, "open_van"),
            ("rear",   (-4.60, -5.35, 2.22), ( 0.00, -0.25, 1.22), 34.0, "exterior"),
        ],
    ),
    (
        "bus_citaro",
        1.85,
        [
            ("hero",   ( 8.20,  9.60, 3.05), ( 0.00,  0.20, 1.50), 32.0, "exterior"),
            ("front",  ( 2.85,  8.60, 1.55), ( 0.15,  5.75, 1.25), 34.0, "exterior"),
            ("rear",   ( 7.60, -9.20, 2.95), ( 0.00, -0.60, 1.50), 32.0, "exterior"),
            ("salon",  (-0.08,  1.25, 1.82), (-0.05,  4.85, 1.50), 20.0, "interior"),
        ],
    ),
    (
        "bus_setra",
        1.85,
        [
            ("hero",   ( 8.20,  9.60, 3.05), ( 0.00,  0.20, 1.52), 32.0, "exterior"),
            ("front",  ( 2.85,  8.65, 1.55), ( 0.15,  5.80, 1.25), 34.0, "exterior"),
            ("rear",   ( 7.60, -9.20, 2.95), ( 0.00, -0.60, 1.52), 32.0, "exterior"),
            ("salon",  (-0.08,  1.15, 1.84), (-0.05,  4.95, 1.54), 20.0, "interior"),
        ],
    ),
]


def setup_studio(w, h, scale_mult=1.0, mode="exterior"):
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = engines[0]

    scene.eevee.taa_render_samples = 16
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
        pass
    scene.view_settings.exposure = -0.15 if mode == "interior" else -0.35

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
    ramp.color_ramp.elements[1].position = 0.46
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

    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, -0.003))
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

    add_area("AuditStudio_Top",    ( 0.0,  0.2, 6.2), (0.0,  0.0, 1.2), 440, 6.5, 8.5, (0.98, 0.99, 1.00))
    add_area("AuditStudio_KeyFR",  ( 5.5,  5.2, 3.6), (0.0,  0.2, 1.2), 700, 4.8, 3.2, (1.00, 0.97, 0.92))
    add_area("AuditStudio_FillFL", (-5.4,  4.4, 3.0), (0.0,  0.2, 1.2), 360, 4.4, 3.0, (0.90, 0.95, 1.00))
    add_area("AuditStudio_RimRR",  ( 4.8, -5.8, 3.4), (0.0, -0.3, 1.2), 560, 5.2, 2.8, (1.00, 0.98, 0.95))
    add_area("AuditStudio_FillRL", (-4.8, -5.4, 2.8), (0.0, -0.3, 1.2), 380, 4.8, 2.6, (0.92, 0.96, 1.00))

    # Interior fill lights for open cargo bays & bus salons
    for idx, pos in enumerate([(0.0, -0.4, 2.05), (0.0, 2.8, 2.15), (0.0, 4.6, 1.85)]):
        ld_p = bpy.data.lights.new(f"AuditStudio_Int_{idx}", type="POINT")
        ld_p.energy = 45.0 if mode == "interior" else 26.0
        ld_p.color = (1.0, 0.97, 0.92)
        ld_p.shadow_soft_size = 0.55
        if hasattr(ld_p, "use_shadow"):
            ld_p.use_shadow = False
        lo_p = bpy.data.objects.new(f"AuditStudio_Int_{idx}", ld_p)
        lo_p.location = pos
        scene.collection.objects.link(lo_p)


def aim_cam(cam, eye, target, lens_mm):
    cam.data.lens = lens_mm
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def render_vehicle(vid, scale_mult, shots):
    glb_path = os.path.join(UPGRADED_DIR, f"{vid}_lod0.glb")
    if not os.path.exists(glb_path):
        print(f"[SKIP] Missing {glb_path}")
        return
    for tag, eye, tgt, lens, mode in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        if mode == "open_van":
            rr = bpy.data.objects.get("Door_RR_Pivot")
            if rr:
                rr.location.x += 0.13
                rr.location.y -= 1.12
            fr = bpy.data.objects.get("Door_FR_Pivot")
            if fr:
                fr.rotation_mode = "XYZ"
                fr.rotation_euler.z += math.radians(38.0)
        setup_studio(1280, 690, scale_mult=scale_mult, mode=mode)
        cam_d = bpy.data.cameras.new("AuditCam")
        cam_d.sensor_fit = "HORIZONTAL"
        cam_d.sensor_width = 36.0
        cam_d.clip_start = 0.04
        cam_d.clip_end = 180.0
        cam = bpy.data.objects.new("AuditCam", cam_d)
        bpy.context.scene.collection.objects.link(cam)
        bpy.context.scene.camera = cam
        aim_cam(cam, eye, tgt, lens)
        out_png = os.path.join(TMP_DIR, f"{vid}_{tag}.png")
        bpy.context.scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER] {os.path.basename(out_png)} (1280x690)")


def main():
    only = set()
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        for a in args:
            if a.startswith("--only="):
                only = {x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()}
    for vid, sc, shots in VEHICLE_SHOTS:
        if only and vid not in only:
            continue
        render_vehicle(vid, sc, shots)
    print("[DONE] Fleet QHD panels rendered.")


if __name__ == "__main__":
    main()
