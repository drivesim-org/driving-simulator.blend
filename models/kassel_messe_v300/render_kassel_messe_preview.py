# -*- coding: utf-8 -*-
"""
Multi-angle EEVEE verification renderer for Kassel Messe Haupteingang (51.2886773, 9.4935776).
Imports all 5 exported game GLBs placed at their EXACT landmarks.json world coordinates
on top of the exact 412_391/413_391/412_392/413_392 terrain mesh and renders 7 verification
views matching the real-world Google Street View & Satellite reference photos!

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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "kassel_messe_terrain_grid.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_messe_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from build_kassel_messe import ANCHORS, terrain_h, road_y_world

# Scene world origin = target pin (6418.69, -4043.37)
ORG_X, ORG_Z = 6418.69, -4043.37
ORG_Y = terrain_h(ORG_X, ORG_Z)


def w_to_scene(wx, wz, wy):
    return Vector((wx - ORG_X, -(wz - ORG_Z), wy - ORG_Y))


def setup_scene(res_x=1440, res_y=900):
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
    scene.view_settings.exposure = -0.15

    # Crisp Hessian summer sky matching Aug 2023 Street View daylight
    world = bpy.data.worlds.new("KasselSummerSky")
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
    bg.inputs["Strength"].default_value = 1.20
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm midday summer sun from SSW (casting crisp picket shadows across south forecourt!)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.8
    sun.color = (1.0, 0.96, 0.88)
    sun.angle = math.radians(1.4)
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(44), 0.0, math.radians(148))
    scene.collection.objects.link(so)
    return scene


def build_terrain_underlay():
    """Builds the real DriveSim tile terrain heightmesh underneath all 5 GLBs for accurate grounding verification."""
    with open(TERRAIN_JSON, "r") as f:
        tg = json.load(f)
    nx, nz = tg["nx"], tg["nz"]
    x0, z0, step = tg["x0"], tg["z0"], tg["step"]
    H = tg["heights"]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Subsample every 2nd grid point (4 m step) for fast clean terrain underlay
    xs = list(range(0, nx, 2))
    zs = list(range(0, nz, 2))
    vgrid = {}
    for j_i, j in enumerate(zs):
        wz = z0 + j * step
        for i_i, i in enumerate(xs):
            wx = x0 + i * step
            # Drop terrain slightly (-0.015 m) so road/plaza surfaces never z-fight with underlay
            p = w_to_scene(wx, wz, H[j][i] - 0.015)
            vgrid[(i_i, j_i)] = bm.verts.new(p)
    for j_i in range(len(zs) - 1):
        for i_i in range(len(xs) - 1):
            v00 = vgrid[(i_i, j_i)]
            v10 = vgrid[(i_i + 1, j_i)]
            v11 = vgrid[(i_i + 1, j_i + 1)]
            v01 = vgrid[(i_i, j_i + 1)]
            f_bm = bm.faces.new((v01, v11, v10, v00))
            for lp in f_bm.loops:
                lp[uv_layer].uv = (lp.vert.co.x / 8.0, lp.vert.co.y / 8.0)
    mesh = bpy.data.meshes.new("RealTerrainUnderlay")
    bm.to_mesh(mesh)
    bm.free()

    mat = bpy.data.materials.new("UnderlayGrass")
    mn, ml = mat.node_tree.nodes, mat.node_tree.links
    bsdf = mn["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "messe_grass_verge.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("RealTerrainUnderlay", mesh)
    bpy.context.scene.collection.objects.link(obj)


def place_all_glbs():
    """Imports all 5 game GLBs at their exact landmarks.json world coordinates."""
    for stem, (ax, az) in ANCHORS.items():
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_p)
        new_objs = [o for o in bpy.context.scene.objects if o not in before]
        roots = [o for o in new_objs if o.parent is None]
        holder = bpy.data.objects.new(f"Anchor_{stem}", None)
        bpy.context.scene.collection.objects.link(holder)
        for r in roots:
            r.parent = holder
        ay = terrain_h(ax, az)
        holder.location = w_to_scene(ax, az, ay)


def set_cam(cam_obj, eye_wxz, eye_h_over_road, tgt_wxz, tgt_h_over_road, lens=24.0):
    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    ey = road_y_world(ex, ez) + eye_h_over_road
    ty = road_y_world(tx, tz) + tgt_h_over_road
    p_eye = w_to_scene(ex, ez, ey)
    p_tgt = w_to_scene(tx, tz, ty)
    cam_obj.location = p_eye
    direction = p_tgt - p_eye
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 1000.0


def main():
    scene = setup_scene(1440, 900)
    build_terrain_underlay()
    place_all_glbs()

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # 7 verification shots matching exact real-world Google Street View & Satellite angles!
    shots = [
        # 1. Looking NORTH toward double-span olive-green viaduct & sandstone pier (matches step_12_shot_1!)
        ("01_sv_north_viaduct.png",
         (6419.5, -4045.0), 2.35, (6414.0, -4070.0), 4.2, 22.0),
        # 2. Looking SOUTH toward Messe Haupteingang pavilion, 4 flagpoles, security blocks, fence, canopy (matches step_14_shot_2!)
        ("02_sv_south_messe_pavilion.png",
         (6419.0, -4042.5), 2.30, (6428.0, -4004.0), 4.6, 22.0),
        # 3. Looking WEST across curved junction: two-tone asphalt seam, island Zeichen 205+1002-12, Messe pylon (matches step_18_shot_1!)
        ("03_sv_west_junction_pylon.png",
         (6418.0, -4042.0), 2.30, (6384.0, -4037.0), 2.4, 21.0),
        # 4. Looking EAST along Damaschkestrasse: lane markings, arrow, tar cracks, Zeichen 286, gantry A, Hall 1/2 (matches step_14_shot_1!)
        ("04_sv_east_damaschkestrasse.png",
         (6418.5, -4043.0), 2.30, (6480.0, -4052.0), 3.2, 22.0),
        # 5. From EAST looking WEST past planted curb tip (Leitbake 605, Zeichen 125 & 314 P<-, red hydrant, Tor A!) (matches step_25_shot_1!)
        ("05_sv_from_east_looking_west.png",
         (6474.0, -4051.5), 2.30, (6415.0, -4041.0), 2.4, 23.0),
        # 6. Under EAST span of railway bridge looking SOUTH: riveted underside cross-girders, X-bracing, sandstone pier close-up, pavilion (matches step_28_shot_1!)
        ("06_sv_under_viaduct_south.png",
         (6414.5, -4065.0), 2.35, (6418.0, -4022.0), 4.4, 20.0),
        # 7. Close-up of Messe Kassel Haupteingang curtain wall, vestibule, glass canopy, connector garage door, boulders (matches step_31_shot_1!)
        ("07_sv_closeup_pavilion.png",
         (6422.5, -4033.0), 2.20, (6432.5, -4003.0), 4.8, 30.0),
        # 8. High aerial overview matching full ~245 m x 160 m satellite footprint (matches step_10_shot_1!)
        ("08_aerial_overview.png",
         (6435.0, -4115.0), 155.0, (6438.0, -4018.0), 1.0, 24.0),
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
        print(f"[RENDER] Saved {out_p}")


if __name__ == "__main__":
    main()
