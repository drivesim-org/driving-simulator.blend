#!/usr/bin/env python3
"""
QHD (2560x1440) Blender Verification Renderer for European Russia Iconic Landmarks
(DriveSim 3.0.0 `world-ru-west`).
Imports the EXACT exported game GLBs from `docs/game_assets/landmarks_eurasia/ru_west/`
and renders 6 crisp daylight hero + detail verification shots into `eurasia_ru_west_preview/`.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python render_ru_west_previews.py
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = "/home/user/Documents/driving-simulator.blend/models/eurasia_ru_west_v300"
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import ru_west_common as rc

GLB_DIR = rc.OUT_GAME
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_ru_west_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def setup_scene(sun_rot_deg, sun_elev_deg=28.0, exposure=-0.35):
    rc.clear_scene()
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue
    print(f"[PREVIEW] Render engine: {scene.render.engine}", flush=True)
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 32
        scene.cycles.use_denoising = True
    else:
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 24
        if hasattr(scene.eevee, "shadow_pool_size"):
            try:
                scene.eevee.shadow_pool_size = "256"
            except Exception:
                pass
        if hasattr(scene.eevee, "shadow_resolution_scale"):
            try:
                scene.eevee.shadow_resolution_scale = 0.5
            except Exception:
                pass

    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Crisp daylight Nishita sky
    world = bpy.data.worlds.new("EurasiaSky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        try:
            sky.sky_type = "NISHITA"
        except Exception:
            pass
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev_deg)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_rot_deg)
    bg.inputs["Strength"].default_value = 0.28
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.view_settings.exposure = exposure

    # Primary warm daylight sun
    sun_d = bpy.data.lights.new("Sun_Key", type="SUN")
    sun_d.energy = 2.6
    sun_d.color = (1.0, 0.96, 0.88)
    sun_o = bpy.data.objects.new("Sun_Key", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), math.radians(10.0), math.radians(sun_rot_deg))

    # Cool shadowless sky fill for crisp architectural detail
    fill_d = bpy.data.lights.new("Sun_Fill", type="SUN")
    fill_d.energy = 0.45
    fill_d.color = (0.76, 0.86, 1.0)
    fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("Sun_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(60.0), 0.0, math.radians(sun_rot_deg + 145.0))

    cam_d = bpy.data.cameras.new("HeroCam")
    cam_o = bpy.data.objects.new("HeroCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    return cam_o


def load_glb(filename: str):
    path = os.path.join(GLB_DIR, filename)
    assert os.path.exists(path), f"Missing exported GLB: {path}"
    bpy.ops.import_scene.gltf(filepath=path)
    print(f"[PREVIEW] Imported {filename} ({os.path.getsize(path) / (1024*1024):.2f} MB)", flush=True)


def render_shot(cam_o, out_name: str, eye, tgt, lens_mm: float = 24.0):
    eye_v = Vector(eye)
    tgt_v = Vector(tgt)
    cam_o.location = eye_v
    cam_o.data.lens = lens_mm
    cam_o.data.clip_start = 0.3
    cam_o.data.clip_end = 2500.0
    direction = (tgt_v - eye_v).normalized()
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    out_p = os.path.join(PREV_DIR, out_name)
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {out_name:40s} -> {os.path.getsize(out_p)//1024:5d} KB", flush=True)


def add_river_horizon(y_w0: float, y_w1: float, z_w: float, z_land: float = -0.45, half: float = 1200.0):
    """Preview-only river & city ground horizon apron (never exported to GLB)."""
    def _plane(name, x0, x1, y0, y1, z, rgba, rough):
        bm = bmesh.new()
        v0 = bm.verts.new(Vector((x0, y0, z)))
        v1 = bm.verts.new(Vector((x1, y0, z)))
        v2 = bm.verts.new(Vector((x1, y1, z)))
        v3 = bm.verts.new(Vector((x0, y1, z)))
        bm.faces.new((v0, v1, v2, v3))
        m = bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        mat = bpy.data.materials.new(f"{name}_Mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        m.materials.append(mat)
        obj = bpy.data.objects.new(name, m)
        bpy.context.scene.collection.objects.link(obj)

    _plane("HorizonWater", -half, half, y_w0, y_w1, z_w, (0.05, 0.16, 0.24, 1.0), 0.16)
    _plane("HorizonLandSouth", -half, half, -half, y_w0, z_land, (0.20, 0.22, 0.18, 1.0), 0.92)
    _plane("HorizonLandNorth", -half, half, y_w1, half, z_land, (0.20, 0.22, 0.18, 1.0), 0.92)


def main():
    # --- LANDMARK 1: MOSCOW-CITY & KUTUZOVSKY HUB ---
    cam = setup_scene(sun_rot_deg=-38.0, sun_elev_deg=32.0, exposure=-0.30)
    load_glb("ru_moscow_city_kutuzovsky_hub.glb")
    add_river_horizon(-10.0, 48.0, -4.35, -0.55)
    # Shot 1: Wide hero skyline framing FULL 1:1 towers (Federation 374m, Imperia, Evolution, Mercury), Bagration Bridge & Kutuzovsky!
    render_shot(cam, "01_moscow_city_hero.png", eye=(-132.0, -295.0, 62.0), tgt=(0.0, 68.0, 152.0), lens_mm=18.0)
    # Shot 2: Street-level driver POV on Kutuzovsky Prospekt showing blue GOST gantry, 5.19.1, Mosgortrans shelter & Bagration Bridge!
    render_shot(cam, "02_moscow_city_street_detail.png", eye=(-52.0, -27.5, 3.2), tgt=(-4.0, -12.0, 8.2), lens_mm=24.0)

    # --- LANDMARK 2: MOSCOW KREMLIN & BOLSHOY MOSKVORETSKY EMBANKMENT ---
    cam = setup_scene(sun_rot_deg=-32.0, sun_elev_deg=29.0, exposure=-0.30)
    load_glb("ru_moscow_kremlin_embankment.glb")
    add_river_horizon(-92.0, -28.0, -4.15, -0.55)
    # Shot 3: Classic riverside hero across Bolshoy Moskvoretsky Bridge to Kremlin walls, Spasskaya Tower & Saint Basil's!
    render_shot(cam, "03_moscow_kremlin_hero.png", eye=(-72.0, -112.0, 26.0), tgt=(8.0, 26.0, 24.0), lens_mm=24.0)
    # Shot 4: Tight architectural showcase of FULL Spasskaya Tower (ruby star + clock + pinnacles) & Saint Basil's onion domes!
    render_shot(cam, "04_moscow_kremlin_spasskaya_basil.png", eye=(84.0, -32.0, 24.0), tgt=(6.0, 40.0, 35.0), lens_mm=24.0)

    # --- LANDMARK 3: KAZAN KREMLIN & MILLENNIUM BRIDGE ---
    cam = setup_scene(sun_rot_deg=-42.0, sun_elev_deg=30.0, exposure=-0.30)
    load_glb("ru_kazan_kremlin_millennium_bridge.glb")
    add_river_horizon(-62.0, 14.0, -4.65, -0.55)
    # Shot 5: Wide Kazanka River hero showing giant golden M-shaped Millennium Bridge + Kul Sharif + Suyumbike + white walls!
    render_shot(cam, "05_kazan_kremlin_millennium_hero.png", eye=(-6.0, -128.0, 34.0), tgt=(2.0, 24.0, 27.0), lens_mm=22.0)
    # Shot 6: Architectural close-up of FULL Kul Sharif minarets & turquoise dome + leaning Suyumbike Tower + white Kremlin walls!
    render_shot(cam, "06_kazan_kul_sharif_suyumbike_detail.png", eye=(-34.0, -40.0, 24.0), tgt=(-30.0, 58.0, 36.0), lens_mm=21.0)

    print("[PREVIEW] All 6 QHD (2560x1440) European Russia landmark renders complete!", flush=True)


if __name__ == "__main__":
    main()
