#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 86:
  01_wave86_meineringhausen_romanik.png
  02_wave86_wichmannshausen_martinskirche.png
  03_wave86_niedermeiser_kirche.png
  04_wave86_kuelte_transverse_tower.png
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
from wave86_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave86_preview"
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
    # 1. Korbach-Meineringhausen: SW 3/4 view matching 05_wiki photo (slate saddle-roof Romanesque tower + clay nave + steps!)
    y1 = terrain_h(-31725.0, -90.0, "sec1")
    setup_scene_and_render("korbach_meineringhausen_kirche", "sec1", [
        ("01_wave86_meineringhausen_romanik.png",
         (-31760.0, -56.0, y1 + 12.0),
         (-31726.0, -89.0, y1 + 9.5),
         22.5, 2560, 1440),
    ])

    # 2. Sontra-Wichmannshausen: SW/W 3/4 view matching 06b_wiki photo (1580 portal + crimson stone-Fachwerk West gable + crimson Fachwerk tower!)
    y2 = terrain_h(39895.0, 15780.0, "sec2")
    setup_scene_and_render("sontra_wichmannshausen_martinskirche", "sec2", [
        ("02_wave86_wichmannshausen_martinskirche.png",
         (39860.0, 15810.0, y2 + 13.5),
         (39895.0, 15780.0, y2 + 11.5),
         21.5, 2560, 1440),
    ])

    # 3. Liebenau-Niedermeiser: SE 3/4 view matching 07b_wiki photo (white plaster, red quoins, white clocks & 36.8m slate spire!)
    y3 = terrain_h(-6735.0, -22936.0, "sec3")
    setup_scene_and_render("liebenau_niedermeiser_kirche", "sec3", [
        ("03_wave86_niedermeiser_kirche.png",
         (-6694.0, -22894.0, y3 + 17.5),
         (-6735.0, -22936.0, y3 + 16.0),
         20.5, 2560, 1440),
    ])

    # 4. Volkmarsen-Kuelte: SE/S 3/4 view matching 08_wiki photo (23.9m Romanesque stone nave, Fachwerk E gable & 32.1m transverse saddle tower + spire!)
    y4 = terrain_h(-22800.0, -16533.0, "sec4")
    setup_scene_and_render("volkmarsen_kuelte_kirche", "sec4", [
        ("04_wave86_kuelte_transverse_tower.png",
         (-22768.0, -16492.0, y4 + 16.5),
         (-22801.0, -16533.0, y4 + 15.0),
         21.5, 2560, 1440),
    ])
