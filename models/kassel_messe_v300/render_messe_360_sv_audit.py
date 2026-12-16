#!/usr/bin/env python3
"""
Full 360-degree + Exact Street-View-Matched QHD (2560x1440) EEVEE Renderer for Messe Kassel
(51.2886773, 9.4935776 -- Damaschkestrasse 55, 34121 Kassel).
Loads ALL 8 modular game GLBs (5 Phase 1 + 3 Phase 2) onto the full 720m x 500m real DriveSim
terrain heightmesh and renders:
  - 8 exact camera-matched Street View counterparts (sv01..sv08)
  - 4 intermediate 360-degree diagonal views from the pin (dir09 NE, dir10 SE, dir11 SW, dir12 NW)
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
OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_messe_360_audit"
os.makedirs(OUT_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from build_kassel_messe import ANCHORS, DAM_X0, DAM_Z0, DAM_UX, DAM_UZ, DAM_NX, DAM_NZ
from build_kassel_messe_phase2 import ANCHORS_P2, terrain_h2, road_y2

ORG_X, ORG_Z = 6418.69, -4043.37
ORG_Y = terrain_h2(ORG_X, ORG_Z)


def dam_wxz(u, v):
    return (DAM_X0 + u * DAM_UX + v * DAM_NX,
            DAM_Z0 + u * DAM_UZ + v * DAM_NZ)


def w_to_scene(wx, wz, wy):
    return Vector((wx - ORG_X, -(wz - ORG_Z), wy - ORG_Y))


def setup_scene(res_x=2560, res_y=1440):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "1024"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.10

    world = bpy.data.worlds.new("KasselSummerSky360")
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
    bg.inputs["Strength"].default_value = 1.24
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.9
    sun.color = (1.0, 0.96, 0.89)
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(42), 0.0, math.radians(146))
    scene.collection.objects.link(so)
    return scene


def build_terrain_underlay():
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
    mesh = bpy.data.meshes.new("RealTerrainUnderlay360")
    bm.to_mesh(mesh)
    bm.free()

    mat = bpy.data.materials.new("UnderlayGrass360")
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "messe_grass_verge.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("RealTerrainUnderlay360", mesh)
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


def set_cam_uv(cam_obj, eye_uv, eye_h, tgt_uv, tgt_h, lens=20.0):
    ex, ez = dam_wxz(*eye_uv)
    tx, tz = dam_wxz(*tgt_uv)
    ey = road_y2(ex, ez) + eye_h
    ty = road_y2(tx, tz) + tgt_h
    p_eye = w_to_scene(ex, ez, ey)
    p_tgt = w_to_scene(tx, tz, ty)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 1800.0


def main():
    scene = setup_scene(2560, 1440)
    build_terrain_underlay()
    place_all_8_glbs()

    cam_data = bpy.data.cameras.new("AuditCam360")
    cam_obj = bpy.data.objects.new("AuditCam360", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Exact Street View car camera height ~2.35 m, wide Street View FOV (~18-22 mm on 36 mm full-frame)
    # Using exact Damaschkestrasse road-aligned (u, v) coordinates:
    #   u = 0 at junction centerline, +u = East along Damaschkestrasse, -u = West
    #   v = 0 at centerline, +v = South (Messe Haupteingang), -v = North (Railway Viaduct)
    shots = [
        # --- 8 EXACT STREET VIEW COUNTERPARTS ---
        # SV1 NORTH (matches step_12_shot_1_sv_view1_north_353.png)
        ("sv01_north_viaduct.png",
         (15.2, -1.8), 2.35, (14.2, -26.0), 4.0, 19.5),
        # SV2 EAST (matches step_14_shot_1_sv_view2_east_80.png)
        ("sv02_east_damaschkestrasse.png",
         (14.5, -0.4), 2.35, (62.0, 0.2), 2.8, 19.0),
        # SV3 SOUTH (matches step_14_shot_2_sv_view3_south_168_messe.png: all 4 flagpoles, 3 lamps, 7 blocks, Hall 1 & canopy!)
        ("sv03_south_messe_pavilion.png",
         (15.2, -1.6), 2.35, (15.5, 38.0), 4.2, 16.5),
        # SV4 WEST (matches step_18_shot_1_sv_view4_west_255.png: solid line bottom-left, arrow tip bottom-center, cobra pole right!)
        ("sv04_west_junction_pylon.png",
         (16.0, -0.4), 2.35, (-16.0, -0.7), 2.1, 18.0),
        # SV5 FROM WEST LOOKING EAST (matches step_22_shot_1_sv_view5_from_west_looking_east.png: Pylon behind, Autobahn sign right!)
        ("sv05_from_west_looking_east.png",
         (-10.8, 1.4), 2.35, (32.0, 0.6), 2.6, 19.0),
        # SV6 FROM EAST LOOKING WEST (matches step_25_shot_1_sv_view6_from_east_looking_west.png)
        ("sv06_from_east_looking_west.png",
         (66.5, -0.2), 2.35, (12.0, 0.2), 2.5, 20.0),
        # SV7 UNDER EAST SPAN LOOKING SOUTH (matches step_28_shot_1_sv_view7_from_north_looking_south.png: girders overhead + pier right!)
        ("sv07_under_viaduct_south.png",
         (12.0, -23.4), 2.35, (12.0, 16.0), 3.2, 17.5),
        # SV8 PAVILION CLOSEUP (matches step_31_shot_1_sv_view8_closeup_messe_pavilion.png: blocks + diagonal band + lamp + full pavilion!)
        ("sv08_closeup_pavilion.png",
         (16.2, 1.8), 2.25, (20.8, 34.0), 4.6, 24.0),

        # --- 4 EXTRA 360-DEGREE DIAGONAL VIEWS FROM THE EXACT PIN (51.2886773, 9.4935776) ---
        # NE (~35 deg): East span of viaduct, curved guardrail, Zeichen 250 right, embankment & eastern road
        ("dir09_northeast_viaduct_damaschke.png",
         (14.5, -0.6), 2.35, (36.0, -22.0), 3.4, 20.0),
        # SE (~125 deg): Messe east corner, Zeichen 286, security blocks, Tor A, Halleneinfahrt gantry & Halls 1-11
        ("dir10_southeast_tor_a_halls.png",
         (14.5, -0.6), 2.35, (48.0, 22.0), 3.6, 20.0),
        # SW (~215 deg): Curved walkway canopy, illuminated Messe Pylon, Parkplatz A aisles & shade trees
        ("dir11_southwest_canopy_parkplatz_a.png",
         (14.5, -0.6), 2.35, (-14.0, 22.0), 3.0, 20.0),
        # NW (~305 deg): West viaduct span, rusticated center pier, teardrop island & Fuldaaue park beyond
        ("dir12_northwest_west_span_fuldaaue.png",
         (14.5, -0.6), 2.35, (-8.0, -24.0), 3.8, 20.0),
    ]

    only_prefixes = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_prefixes = tuple(a.split("=", 1)[1].split(","))

    for fname, eye_uv, eh, tgt_uv, th, lens in shots:
        if only_prefixes and not fname.startswith(only_prefixes):
            continue
        set_cam_uv(cam_obj, eye_uv, eh, tgt_uv, th, lens)
        out_p = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER-360] {fname} ({os.path.getsize(out_p)/1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    main()
