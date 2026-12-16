# -*- coding: utf-8 -*-
"""
QHD (2560x1440) EEVEE Verification Renderer for Messe Kassel Phase 1 + Phase 2 (~600 m x 400 m).
Loads ALL 8 modular game GLBs (5 Phase 1 + 3 Phase 2) placed at their exact landmarks.json
coordinates atop the exact 16-tile DriveSim terrain heightmesh, and renders 4 QHD views:
  - 09_phase2_aerial_full_600m.png
  - 10_phase2_halls_east_loading_docks.png
  - 11_phase2_west_damaschkestrasse_corridor.png
  - 12_phase2_north_fuldaaue_viaduct.png

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_P2_JSON = os.path.join(SCRIPT_DIR, "kassel_messe_phase2_terrain_grid.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_messe_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from build_kassel_messe import ANCHORS
from build_kassel_messe_phase2 import ANCHORS_P2, terrain_h2, road_y2

ORG_X, ORG_Z = 6418.69, -4043.37
ORG_Y = terrain_h2(ORG_X, ORG_Z)


def w_to_scene(wx, wz, wy):
    return Vector((wx - ORG_X, -(wz - ORG_Z), wy - ORG_Y))


def setup_scene(res_x=2560, res_y=1440):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.14

    world = bpy.data.worlds.new("KasselPhase2Sky")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.76, 0.85, 0.95, 1.0)
    e0 = ramp.color_ramp.elements.new(0.08)
    e0.color = (0.58, 0.76, 0.94, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.24, 0.50, 0.88, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80
    ramp.color_ramp.elements[-1].color = (0.10, 0.28, 0.70, 1.0)
    bg.inputs["Strength"].default_value = 1.22
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.9
    sun.color = (1.0, 0.96, 0.88)
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(42), 0.0, math.radians(146))
    scene.collection.objects.link(so)
    return scene


def build_terrain_underlay():
    """Builds the full 720m x 500m DriveSim terrain mesh underneath all 8 GLBs."""
    with open(TERRAIN_P2_JSON, "r") as f:
        tg = json.load(f)
    nx, nz = tg["nx"], tg["nz"]
    x0, z0, step = tg["x0"], tg["z0"], tg["step"]
    H = tg["heights"]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    xs = list(range(0, nx, 3))
    zs = list(range(0, nz, 3))
    vgrid = {}
    for j_i, j in enumerate(zs):
        wz = z0 + j * step
        for i_i, i in enumerate(xs):
            wx = x0 + i * step
            p = w_to_scene(wx, wz, H[j][i] - 0.025)
            vgrid[(i_i, j_i)] = bm.verts.new(p)
    for j_i in range(len(zs) - 1):
        for i_i in range(len(xs) - 1):
            v00 = vgrid[(i_i, j_i)]
            v10 = vgrid[(i_i + 1, j_i)]
            v11 = vgrid[(i_i + 1, j_i + 1)]
            v01 = vgrid[(i_i, j_i + 1)]
            fb = bm.faces.new((v01, v11, v10, v00))
            for lp in fb.loops:
                lp[uv_layer].uv = (lp.vert.co.x / 10.0, lp.vert.co.y / 10.0)
    mesh = bpy.data.meshes.new("RealTerrainUnderlayP2")
    bm.to_mesh(mesh)
    bm.free()

    mat = bpy.data.materials.new("UnderlayGrassP2")
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "messe_grass_verge.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("RealTerrainUnderlayP2", mesh)
    bpy.context.scene.collection.objects.link(obj)


def place_all_8_glbs():
    all_anchors = {}
    all_anchors.update(ANCHORS)
    all_anchors.update(ANCHORS_P2)
    for stem, (ax, az) in all_anchors.items():
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_p)
        new_objs = [o for o in bpy.context.scene.objects if o not in before]
        roots = [o for o in new_objs if o.parent is None]
        holder = bpy.data.objects.new(f"Anchor_{stem}", None)
        bpy.context.scene.collection.objects.link(holder)
        for r in roots:
            r.parent = holder
        ay = terrain_h2(ax, az)
        holder.location = w_to_scene(ax, az, ay)


def set_cam(cam_obj, eye_wxz, eye_h, tgt_wxz, tgt_h, lens=24.0):
    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    ey = road_y2(ex, ez) + eye_h
    ty = road_y2(tx, tz) + tgt_h
    p_eye = w_to_scene(ex, ez, ey)
    p_tgt = w_to_scene(tx, tz, ty)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.25
    cam_obj.data.clip_end = 1800.0


def main():
    scene = setup_scene(2560, 1440)
    build_terrain_underlay()
    place_all_8_glbs()

    cam_data = bpy.data.cameras.new("Phase2Cam")
    cam_obj = bpy.data.objects.new("Phase2Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        # 1. Full ~600 m x 400 m sweeping aerial overview of ALL 8 Phase 1 + Phase 2 GLBs!
        ("09_phase2_aerial_full_600m.png",
         (6485.0, -4325.0), 265.0, (6490.0, -4020.0), 2.0, 22.0),
        # 2. Eastern Halls 3/4, 5/6, 8/9, Rothenbach-Halle 10/11 + 3D truck loading docks (Laderampen) & Tor C!
        ("10_phase2_halls_east_loading_docks.png",
         (6605.0, -4092.0), 15.0, (6705.0, -4006.0), 5.5, 22.0),
        # 3. West Damaschkestrasse corridor curve toward A49/Waldau, expanded Parkplatz A, west railway viaduct & Fulda approach!
        ("11_phase2_west_damaschkestrasse_corridor.png",
         (6258.0, -4055.0), 19.0, (6342.0, -3942.0), 2.0, 21.0),
        # 4. North Fuldaaue park & Damaschkestrasse North beyond the historic railway viaduct, Buga-See lot, paths, benches & signage!
        ("12_phase2_north_fuldaaue_viaduct.png",
         (6398.0, -4076.0), 5.2, (6390.0, -4175.0), 2.4, 22.0),
    ]

    only_prefixes = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_prefixes = tuple(a.split("=", 1)[1].split(","))

    for fname, eye, eh, tgt, th, lens in shots:
        if only_prefixes and not fname.startswith(only_prefixes):
            continue
        set_cam(cam_obj, eye, eh, tgt, th, lens)
        out_p = os.path.join(PREVIEW_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER-P2] Saved {out_p}")


if __name__ == "__main__":
    main()
