#!/usr/bin/env python3
"""
Blender 5.3+ QHD (2560x1440) EEVEE Preview Renderer for Kassel Hauptbahnhof /
KulturBahnhof v2 (5 targeted architectural & street-level verification views).

Renders:
  01_kulturbahnhof_facade_himmelsstuermer.png  - Full exterior facade + Himmelsstuermer + teal plaza
  02_regiotram_wood_arch_canopy_platforms.png  - Inside curved wood-lined RegioTram arch canopy + platforms 4/5/6 + green DB canopies
  03_hbf_forecourt_dfi_stop_closeup.png        - Haltestelle Hauptbahnhof Platform A shelter + KVG cantilevered DFI facing along platform
  04_foyer_interior_caricatura_nordfluegel.png - Recessed 3D foyer mural/clock + Nordfluegel waffle grid, skeleton clock & Caricatura figurines
  05_kulturbahnhof_aerial_tracks_overview.png  - High oblique aerial showing complete station, wood vault, green DB roofs & street clearance
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector

BASE_DIR = "/home/user/Documents/driving-simulator.blend/models/kassel_kulturbahnhof_v2"
GLB_PATH = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks/kassel_kulturbahnhof_treppenstrasse.glb"
GRID_PATH = "/home/user/Documents/driving-simulator.blend/models/kassel_inner_ring_v300/grid_kulturbahnhof.json"
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_kulturbahnhof_preview"
os.makedirs(OUT_DIR, exist_ok=True)

ANCHOR_X, ANCHOR_Z = 6100.0, -7330.0
OX, OZ = 6170.0, -7305.0
UX, UZ = 0.9585, 0.2851
VX, VZ = 0.2851, -0.9585


def load_grid():
    with open(GRID_PATH, "r") as f:
        d = json.load(f)
    return d


def h_at(d, wx, wz):
    fx = (wx - d["x0"]) / d["step"]
    fz = (wz - d["z0"]) / d["step"]
    ix = max(0, min(d["nx"] - 2, int(math.floor(fx))))
    iz = max(0, min(d["nz"] - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - ix))
    tz = max(0.0, min(1.0, fz - iz))
    g = d["grid"]
    return (1 - tz) * ((1 - tx) * g[iz][ix] + tx * g[iz][ix + 1]) + tz * ((1 - tx) * g[iz + 1][ix] + tx * g[iz + 1][ix + 1])


def add_context_terrain(d, y_anchor):
    """Lightweight surrounding terrain backdrop mesh so renders show real Kassel slope context."""
    bm = bmesh.new()
    step = 8.0
    xs = [5910.0 + i * step for i in range(48)]
    zs = [-7430.0 + j * step for j in range(32)]
    verts = []
    for wz in zs:
        row = []
        for wx in xs:
            wy = h_at(d, wx, wz) - 0.08
            row.append(bm.verts.new((wx - ANCHOR_X, -(wz - ANCHOR_Z), wy - y_anchor)))
        verts.append(row)
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    mesh = bpy.data.meshes.new("ContextTerrain")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("ContextTerrain", mesh)
    bpy.context.collection.objects.link(obj)
    m = bpy.data.materials.new("CtxGround")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.30, 0.31, 0.32, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    obj.data.materials.append(m)


def setup_lighting_and_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.eevee.taa_render_samples = 14
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "512"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.15

    # Crisp daylight sky
    world = bpy.data.worlds.new("DaySky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(34.0)
    sky.sun_rotation = math.radians(122.0)  # Morning-midday sun illuminating ESE facade cleanly!
    sky.air_density = 1.0
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Primary warm sun light + soft fill sun for canopy interior readability
    sun_d = bpy.data.lights.new("SunMain", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SunMain", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(-58.0))

    fill_d = bpy.data.lights.new("SunFill", type="SUN")
    fill_d.energy = 1.1
    fill_d.color = (0.82, 0.90, 1.0)
    fill_o = bpy.data.objects.new("SunFill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(64.0), math.radians(-10.0), math.radians(115.0))


def aim_camera(cam, pos: Vector, target: Vector, lens: float = 32.0):
    cam.location = pos
    direction = target - pos
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.2
    cam.data.clip_end = 1500.0


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = load_grid()
    y_anchor = h_at(d, ANCHOR_X, ANCHOR_Z)
    y_hall = h_at(d, 6167.0, -7306.0)

    # Import exported GLB directly to verify the exact final runtime artifact!
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    add_context_terrain(d, y_anchor)
    scene = bpy.context.scene
    setup_lighting_and_render(scene)

    cam_d = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    def spt(u: float, v: float, lz: float, y_ref: float = None) -> Vector:
        wx = OX + u * UX + v * VX
        wz = OZ + u * UZ + v * VZ
        yr = y_hall if y_ref is None else y_ref
        return Vector((wx - ANCHOR_X, -(wz - ANCHOR_Z), (yr + lz) - y_anchor))

    def plat_y(u: float) -> float:
        t = max(0.0, min(1.0, (u - (-164.2)) / ((-75.3) - (-164.2))))
        return 181.36 + t * (183.16 - 181.36)

    shots = [
        # 1. Iconic street-level view across Rainer-Dierichs-Platz (matching 01_kulturbahnhof_facade_1.jpg & 07_caricatura_2.jpg!)
        ("01_kulturbahnhof_facade_himmelsstuermer.png",
         spt(+72.0, -34.0, 2.2), spt(+4.0, +4.0, 9.8), 26.0),

        # 2. Inside curved wood-lined RegioTram arch canopy looking ESE along platforms 5/6 & adjacent green DB canopies!
        ("02_regiotram_wood_arch_canopy_platforms.png",
         spt(-160.0, -3.6, 2.5, plat_y(-160.0) + 0.76), spt(-78.0, -4.8, 3.6, plat_y(-78.0) + 0.76), 24.0),

        # 3. Close-up of Haltestelle Hauptbahnhof Platform A shelter + KVG cantilevered silver-post DFI facing along platform!
        ("03_hbf_forecourt_dfi_stop_closeup.png",
         spt(+68.5, -14.5, 2.0, h_at(d, 6228.0, -7278.0)), spt(+60.8, -5.0, 2.2, h_at(d, 6228.0, -7278.0)), 32.0),

        # 4. Close-up of recessed 3D entrance foyer (mural + clock), Himmelsstuermer base, Burger King, Caricatura figurines & Nordfluegel!
        ("04_foyer_interior_caricatura_nordfluegel.png",
         spt(+30.0, -14.0, 3.2), spt(+3.5, +12.5, 6.2), 26.0),

        # 5. High oblique aerial showing complete Kulturbahnhof, curved wood arch roof, 3 green DB canopies, Suedfluegel & teal plaza!
        ("05_kulturbahnhof_aerial_tracks_overview.png",
         spt(+92.0, -96.0, 88.0), spt(-42.0, +2.0, 6.0), 30.0),
    ]

    for fname, pos, tgt, lens in shots:
        aim_camera(cam, pos, tgt, lens)
        out_p = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER-KBH-V2] Saved {out_p}", flush=True)


if __name__ == "__main__":
    main()
