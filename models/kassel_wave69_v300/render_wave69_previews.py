#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 69:
  01_wave69_ronshausen_kirche.png
  02_wave69_oedelsheim_martinskirche.png
  03_wave69_hatzfeld_stadtkirche_burg.png
  04_wave69_tann_fachwerkkirche.png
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
from wave69_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave69_preview"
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
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o

    def w2b(wx, wz, wy):
        return Vector((wx - ax, -(wz - az), wy - ay))

    for out_png, cam_w, tgt_w, lens, res_x, res_y in shots:
        sc.render.resolution_x = res_x
        sc.render.resolution_y = res_y
        cam_d.lens = lens
        c_pt = w2b(*cam_w)
        t_pt = w2b(*tgt_w)
        cam_o.location = c_pt
        cam_o.rotation_euler = (t_pt - c_pt).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(PREV_DIR, out_png)
        bpy.ops.render.render(write_still=True)
        print("[RENDER]", sc.render.filepath)


if __name__ == "__main__":
    # 1. Ronshausen: 1:1 Wikimedia SW-to-NE angle showing Buntsandstein nave, 2 slate dormers & 1240 Chorturm!
    setup_scene_and_render("ronshausen_kirche_fachwerk", "ronshausen", [
        ("01_wave69_ronshausen_kirche.png",
         (32356.0, 33544.0, terrain_h(32380.0, 33516.4, "ronshausen") + 15.0),
         (32381.0, 33516.0, terrain_h(32380.0, 33516.4, "ronshausen") + 12.5),
         25.0, 2560, 1440),
    ])

    # 2. Oedelsheim: 1:1 SE-to-NW angle showing Engelhard fieldstone Martinskirche, 4 arched windows, East apse & transverse West Tower!
    setup_scene_and_render("oberweser_oedelsheim_weser", "oedelsheim", [
        ("02_wave69_oedelsheim_martinskirche.png",
         (13224.0, -37632.0, terrain_h(13187.9, -37667.0, "oedelsheim") + 14.5),
         (13188.0, -37667.0, terrain_h(13187.9, -37667.0, "oedelsheim") + 11.5),
         26.0, 2560, 1440),
    ])

    # 3. Hatzfeld (Eder): Dramatic SW-to-NE view framing 14th-c. dark-slate Stadtkirche (foreground) AND hilltop 1213 Burgruine (431.7m background)!
    setup_scene_and_render("hatzfeld_eder_altstadt_burg", "hatzfeld", [
        ("03_wave69_hatzfeld_stadtkirche_burg.png",
         (-59685.0, 28848.0, terrain_h(-59646.5, 28810.0, "hatzfeld") + 22.0),
         (-59605.0, 28782.0, terrain_h(-59646.5, 28810.0, "hatzfeld") + 26.0),
         22.0, 2560, 1440),
    ])

    # 4. Ludwigsau-Tann: 1:1 SW street-level hero shot showcasing burgundy-timber Fachwerkkirche, Mansard roof & Baroque slate Dachreiter!
    setup_scene_and_render("ludwigsau_tann_rohrbach", "tann", [
        ("04_wave69_tann_fachwerkkirche.png",
         (21254.0, 36910.0, terrain_h(21276.8, 36886.3, "tann") + 9.5),
         (21276.0, 36886.0, terrain_h(21276.8, 36886.3, "tann") + 9.5),
         24.0, 2560, 1440),
    ])
