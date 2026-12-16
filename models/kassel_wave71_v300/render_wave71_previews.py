#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 71:
  01_wave71_dodenau_martinskirche.png
  02_wave71_weiterode_wehrkirche.png
  03_wave71_herzhausen_edersee_west.png
  04_wave71_gottsbueren_wallfahrtskirche.png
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
from wave71_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave71_preview"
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
    # 1. Dodenau: 1:1 South-West angle with full headroom above Knickhelm cross!
    setup_scene_and_render("battenberg_dodenau_eder", "dodenau", [
        ("01_wave71_dodenau_martinskirche.png",
         (-56558.0, 25370.0, terrain_h(-56529.9, 25335.4, "dodenau") + 15.5),
         (-56526.0, 25336.0, terrain_h(-56529.9, 25335.4, "dodenau") + 15.0),
         23.0, 2560, 1440),
    ])

    # 2. Weiterode: South-East angle showcasing 13th-c. Chorturm + 1619 portal + curved Baroque slate dome & nave!
    setup_scene_and_render("bebra_weiterode_kirche", "weiterode", [
        ("02_wave71_weiterode_wehrkirche.png",
         (28894.0, 33222.0, terrain_h(28862.0, 33187.6, "weiterode") + 16.0),
         (28862.0, 33187.0, terrain_h(28862.0, 33187.6, "weiterode") + 13.5),
         25.0, 2560, 1440),
    ])

    # 3. Voehl-Herzhausen: Unobstructed lakeside angle framing Alte Dorfmuehle (L), Nationalpark gateway board (C) & Alte Schule turret (R)!
    setup_scene_and_render("voehl_herzhausen_edersee_west", "herzhausen", [
        ("03_wave71_herzhausen_edersee_west.png",
         (-35442.0, 7710.0, terrain_h(-35425.0, 7675.0, "herzhausen") + 8.5),
         (-35420.0, 7680.0, terrain_h(-35425.0, 7675.0, "herzhausen") + 6.5),
         19.0, 2560, 1440),
    ])

    # 4. Trendelburg-Gottsbueren: 1:1 SW Wikimedia angle with full headroom above 38.8 m spire cross!
    setup_scene_and_render("trendelburg_gottsbueren_wallfahrtskirche", "gottsbueren", [
        ("04_wave71_gottsbueren_wallfahrtskirche.png",
         (6658.0, -36246.0, terrain_h(6692.0, -36298.0, "gottsbueren") + 20.0),
         (6688.0, -36298.0, terrain_h(6692.0, -36298.0, "gottsbueren") + 21.5),
         22.0, 2560, 1440),
    ])
