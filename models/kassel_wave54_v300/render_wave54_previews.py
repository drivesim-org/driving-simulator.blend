#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 3 QHD (2560x1440) EEVEE hero previews + 3 aerial panels for Wave 54:
  01_wave54_battenberg_neuburg.png
  02_wave54_usseln_kilianskirche.png
  03_wave54_obervellmar_kirche.png
  + aerial panels (stitched into 04_wave54_eder_upland_aerial.png by system python3)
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
from wave54_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave54_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def add_terrain_skirt(zone, ax, az, half=260.0, step=8.0):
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
    # 1. Battenberg (Eder): Dramatic low-cliff hero view looking NNW up at canary-ochre 1732 Schloss Neuburg + Stadtkirche!
    setup_scene_and_render("battenberg_schloss_neuburg", "battenberg", [
        ("01_wave54_battenberg_neuburg.png",
         (-52862.0, 26138.0, terrain_h(-52895.0, 26071.0, "battenberg") + 4.0),
         (-52905.0, 26068.0, terrain_h(-52895.0, 26071.0, "battenberg") + 9.0),
         30.0, 2560, 1440),
        ("_aerial_battenberg.png",
         (-52950.0, 26285.0, terrain_h(-52960.0, 26065.0, "battenberg") + 170.0),
         (-52960.0, 26065.0, terrain_h(-52960.0, 26065.0, "battenberg") + 5.0),
         26.0, 854, 1440),
    ])

    # 2. Willingen-Usseln: Looking NE at 12th-c. Kilianskirche (slate tower, louver, golden corner clock, 2-tier dormers + B 251!)
    setup_scene_and_render("willingen_usseln_kilianskirche", "usseln", [
        ("02_wave54_usseln_kilianskirche.png",
         (-51492.0, -3422.0, terrain_h(-51450.0, -3465.0, "usseln") + 17.0),
         (-51448.0, -3465.0, terrain_h(-51450.0, -3465.0, "usseln") + 13.0),
         32.0, 2560, 1440),
        ("_aerial_usseln.png",
         (-51450.0, -3235.0, terrain_h(-51450.0, -3455.0, "usseln") + 175.0),
         (-51450.0, -3455.0, terrain_h(-51450.0, -3455.0, "usseln") + 6.0),
         26.0, 853, 1440),
    ])

    # 3. Vellmar-Obervellmar: Looking NE at 1616 Ev. Kirche (fieldstone tower, Gothic portal, octagonal slate belfry + Welsche Haube!)
    setup_scene_and_render("vellmar_obervellmar_kirche", "obervellmar", [
        ("03_wave54_obervellmar_kirche.png",
         (3794.0, -12554.0, terrain_h(3835.0, -12594.0, "obervellmar") + 16.0),
         (3838.0, -12594.0, terrain_h(3835.0, -12594.0, "obervellmar") + 13.5),
         32.0, 2560, 1440),
        ("_aerial_obervellmar.png",
         (3840.0, -12375.0, terrain_h(3840.0, -12595.0, "obervellmar") + 175.0),
         (3840.0, -12595.0, terrain_h(3840.0, -12595.0, "obervellmar") + 5.0),
         26.0, 853, 1440),
    ])
