# -*- coding: utf-8 -*-
"""
Headless EEVEE studio renderer for the German Polizei VW Passat B5 GP (3BG)
(`em_police_passat_3bg`).

Opens the clean vehicle-only `EM_Police_Passat_3BG.blend`, builds a fresh studio
environment (gradient world, seamless studio floor, 5-point studio lighting, camera),
and renders 4 verification PNGs (1280x720) into `renders/`:
  - 01_front34.png          : Front 3/4 exterior (closed, wheels steered slightly)
  - 02_rear34.png           : Rear 3/4 exterior (closed)
  - 03_open6.png            : All 6 closures open (4 doors, hood, trunk) showing interior & engine
  - 04_lightbar_closeup.png : Close-up of Hella RTK 6 lightbar, mounting feet, POLIZEI text & antenna

Usage:
    flock /tmp/blender_eevee.lock blender --background --python render_police_passat.py
"""

import os
import sys
import bpy
from mathutils import Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(THIS_DIR, "EM_Police_Passat_3BG.blend")
RENDER_DIR = os.path.join(THIS_DIR, "renders")


def setup_studio():
    """Create a clean EEVEE + AgX studio lighting & floor setup without modifying the saved .blend."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True

    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.55

    col_st = bpy.data.collections.new("99_Studio_Render")
    scene.collection.children.link(col_st)

    # Studio gradient sky world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.88
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.12, 0.14, 0.18, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.30, 0.36, 0.46, 1.0)
    ramp.color_ramp.elements[-1].position = 0.90
    ramp.color_ramp.elements[-1].color = (0.74, 0.80, 0.88, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Seamless neutral dark-gray studio floor
    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, -0.001))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    mat_fl = bpy.data.materials.new("StudioFloorMat")
    bsdf = mat_fl.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.095, 0.102, 0.114, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    floor.data.materials.append(mat_fl)
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)

    # Balanced automotive studio lights (Key, Fill, Rim, TopStrip, Cabin Point)
    lights = [
        ("KeyLight",   "AREA",  ( 4.4,  4.8, 3.8), (5.0, 2.5), 1300, (1.00, 0.98, 0.96), (0.0, 0.0, 0.72)),
        ("FillLight",  "AREA",  (-5.2,  2.4, 2.6), (4.6, 2.2),  680, (0.88, 0.94, 1.00), (0.0, 0.0, 0.72)),
        ("RimLight",   "AREA",  (-3.2, -5.5, 3.4), (5.5, 1.8), 1100, (0.96, 0.98, 1.00), (0.0, 0.0, 0.72)),
        ("TopStrip",   "AREA",  ( 0.0,  0.1, 4.4), (1.8, 6.2),  660, (1.00, 1.00, 1.00), (0.0, 0.0, 0.72)),
        ("InteriorPt", "POINT", ( 0.0,  0.0, 1.24),(0.3, 0.3),   55, (1.00, 0.96, 0.90), None),
    ]
    for lname, ltype, loc, sz, energy, col_rgb, tgt in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = col_rgb
        if ltype == "AREA":
            ld.shape = "RECTANGLE"
            ld.size = sz[0]
            ld.size_y = sz[1]
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        if tgt is not None:
            lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)

    cam_d = bpy.data.cameras.new("RenderCam")
    cam_d.clip_start = 0.02
    cam_d.clip_end = 120.0
    cam_o = bpy.data.objects.new("RenderCam", cam_d)
    col_st.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def set_vehicle_pose(root, fl=0.0, fr=0.0, rl=0.0, rr=0.0, hood=0.0, trunk=0.0, steer=0.0):
    """Apply interactive rig custom properties and refresh the dependency graph."""
    root["open_door_FL"] = float(fl)
    root["open_door_FR"] = float(fr)
    root["open_door_RL"] = float(rl)
    root["open_door_RR"] = float(rr)
    root["open_hood"] = float(hood)
    root["open_trunk"] = float(trunk)
    root["steer_angle_deg"] = float(steer)
    root.update_tag()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    bpy.context.view_layer.update()


def shoot(cam_o, loc, target, fname, lens=50.0, out_dir=None):
    """Aim camera from `loc` toward `target` and render a PNG."""
    cam_o.location = loc
    cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_o.data.type = "PERSP"
    cam_o.data.lens = lens
    bpy.context.view_layer.update()
    path = os.path.join(out_dir or RENDER_DIR, fname)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[render] Saved {path}")


def main():
    os.makedirs(RENDER_DIR, exist_ok=True)
    extra_check = "--extra-checks" in sys.argv

    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    root = bpy.data.objects["VW_Passat_B5_GP_Root"]
    cam_o = setup_studio()

    # 1. Front 3/4 exterior view (left side, front grille flashers, blue hood POLIZEI, plate, lightbar)
    set_vehicle_pose(root, steer=-12.0)
    shoot(cam_o, (-4.1, 4.9, 1.52), (0.0, 0.05, 0.72), "01_front34.png", lens=50.0)

    # 2. Rear 3/4 exterior view (trunk POLIZEI, rear bumper stripes, plate, rear RTK 6 text, antenna)
    set_vehicle_pose(root, steer=0.0)
    shoot(cam_o, (-4.0, -4.9, 1.52), (0.0, -0.10, 0.72), "02_rear34.png", lens=50.0)

    # 3. All 6 closures open (4 doors + hood + trunk, proving pivots & decals follow cleanly)
    set_vehicle_pose(root, fl=0.92, fr=0.92, rl=0.90, rr=0.90, hood=0.95, trunk=0.95, steer=0.0)
    shoot(cam_o, (-4.7, 4.5, 2.25), (0.0, -0.05, 0.76), "03_open6.png", lens=44.0)

    # 4. Lightbar close-up (Hella RTK 6 domes, center POLIZEI box, aluminum frame, rubber roof feet & antenna)
    set_vehicle_pose(root, steer=0.0)
    shoot(cam_o, (-1.18, 0.85, 1.88), (0.02, -0.56, 1.49), "04_lightbar_closeup.png", lens=55.0)

    # Optional diagnostic checks (saved in /tmp so renders/ stays cleanly with the 4 required PNGs)
    if extra_check:
        # Right 3/4 view to verify right-door POLIZEI text is NOT backwards!
        shoot(cam_o, (4.1, 4.9, 1.52), (0.0, 0.05, 0.72), "diag_right_front34.png", lens=50.0, out_dir="/tmp")
        # Interior cockpit close-up to verify dashboard control panel + center console radio handset
        set_vehicle_pose(root, fl=0.95, fr=0.95)
        shoot(cam_o, (0.04, -0.34, 1.06), (0.02, 0.56, 0.74), "diag_cockpit.png", lens=24.0, out_dir="/tmp")
        # Front grille close-up to verify GrilleFlash_L / GrilleFlash_R fitment and plate
        set_vehicle_pose(root)
        shoot(cam_o, (0.0, 3.35, 0.58), (0.0, 2.25, 0.54), "diag_grille.png", lens=55.0, out_dir="/tmp")

    print("[render] All renders completed cleanly.")


if __name__ == "__main__":
    main()
