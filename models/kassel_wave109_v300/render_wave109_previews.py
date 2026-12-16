#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 109:
  01_wave109_cassdorf_kirche.png
  02_wave109_ersrode_kirche.png
  03_wave109_grossenenglis_wehrturm.png
  04_wave109_wangershausen_kirche.png
Uses Blender 5.3.1 MULTIPLE_SCATTERING sky, bg=0.22, sun=2.2, exposure=-1.35. Zero Cyrillic.
"""

import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from wave109_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave109_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def add_terrain_skirt(zone, ax, az, half=320.0, step=8.0):
    ay = terrain_h(ax, az, zone)
    bm = bmesh.new()
    n = int(2 * half / step) + 1
    grid = []
    for iz in range(n):
        row = []
        wz = az - half + iz * step
        for ix in range(n):
            wx = ax - half + ix * step
            wy = terrain_h(wx, wz, zone) - 0.14
            row.append(bm.verts.new(Vector((wx - ax, -(wz - az), wy - ay))))
        grid.append(row)
    for iz in range(n - 1):
        for ix in range(n - 1):
            bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])).smooth = True
    mesh = bpy.data.meshes.new("TerrainSkirt")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("TerrainMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.14, 0.21, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("TerrainSkirt", mesh)
    bpy.context.scene.collection.objects.link(obj)


def setup_scene_and_render(blend_stem, zone, shots):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SCRIPT_DIR, f"{blend_stem}.blend"))
    ax, az = ANCHORS[blend_stem]
    ay = terrain_h(ax, az, zone)
    add_terrain_skirt(zone, ax, az)

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -1.35

    w = bpy.data.worlds.new("SkyWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.22
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(31.0)
    sky.sun_rotation = math.radians(142.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 2.2
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(52), math.radians(12), math.radians(36))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.clip_start = 0.2
    cam_d.clip_end = 2200.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o

    sc.render.resolution_x = 2560
    sc.render.resolution_y = 1440
    sc.render.resolution_percentage = 100

    for out_name, cam_l, tgt_l, lens in shots:
        cam_o.location = Vector(cam_l)
        cam_d.lens = lens
        d = Vector(tgt_l) - Vector(cam_l)
        cam_o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(PREV_DIR, out_name)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[PREVIEW] Rendered {out_path} ({os.path.getsize(out_path) // 1024} KB) | ay={ay:.1f}m")


def main():
    # 1. Homberg-Cassdorf: SE 3/4 matching 05_wiki_sec1_1.jpg (Chorturm + flat silver-slate Helm + clay-red hipped nave + plaque!)
    setup_scene_and_render(
        "homberg_cassdorf_kirche", "sec1",
        [("01_wave109_cassdorf_kirche.png", (16.5, -28.0, 7.2), (-1.0, 0.0, 10.2), 18.0)],
    )
    # 2. Ludwigsau-Ersrode: SSW 3/4 showing 1840-43 red-sandstone hall + 24 m twin-arch South Tower + Sandsteinquader wall!
    setup_scene_and_render(
        "ludwigsau_ersrode_kirche", "sec2",
        [("02_wave109_ersrode_kirche.png", (-8.8, -33.5, 8.2), (0.0, -3.5, 11.8), 17.5)],
    )
    # 3. Borken-Grossenenglis: SE 3/4 matching 07_wiki_ge_wehrturm.jpg (24 m Gatehouse Wehrturm + 1608 Old Church + plaque!)
    setup_scene_and_render(
        "borken_grossenenglis_wehrturm", "sec3",
        [("03_wave109_grossenenglis_wehrturm.png", (-13.1, -20.5, 8.2), (-40.5, 1.5, 11.5), 17.5)],
    )
    # 4. Frankenberg-Wangershausen: SE 3/4 showing 1772/73 Fachwerk Auferstehungskirche + Dreiseitschluss + Baroque Dachreiter!
    setup_scene_and_render(
        "frankenberg_wangershausen_kirche", "sec4",
        [("04_wave109_wangershausen_kirche.png", (16.5, -26.8, 7.2), (0.5, -0.5, 10.2), 18.0)],
    )


if __name__ == "__main__":
    main()
