#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 77:
  01_wave77_berndorf_basilika.png
  02_wave77_wickenrode_kirche.png
  03_wave77_kerspenhausen_zwiebelturm.png
  04_wave77_arnsbach_johanneskirche.png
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
from wave77_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave77_preview"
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
    # 1. Twistetal-Berndorf: 1:1 SE angle matching Wikimedia photo (East Choir + Side Aisle + Stepped-Gable West Tower + Dachreiter!)
    y1 = terrain_h(-34700.0, -6308.0, "sec1")
    setup_scene_and_render("twistetal_berndorf_waldeck", "sec1", [
        ("01_wave77_berndorf_basilika.png",
         (-34663.0, -6278.0, y1 + 14.5),
         (-34699.0, -6308.0, y1 + 14.5),
         23.0, 2560, 1440),
    ])

    # 2. Helsa-Wickenrode: 1:1 SW angle (unobstructed view of Wehrmauer, quarry-stone hall, clay hipped roof & dark-slate Dachturm!)
    y2 = terrain_h(22940.0, -700.0, "sec2")
    setup_scene_and_render("helsa_wickenrode_kirche", "sec2", [
        ("02_wave77_wickenrode_kirche.png",
         (22905.0, -674.0, y2 + 16.5),
         (22941.0, -699.0, y2 + 13.5),
         22.0, 2560, 1440),
    ])

    # 3. Niederaula-Kerspenhausen: 1:1 SE angle showcasing Buntsandstein quoins, clay nave roof, heritage board & full 33.8m Zwiebelturm!
    y3 = terrain_h(18120.0, 48758.0, "sec3")
    setup_scene_and_render("niederaula_kerspenhausen_fulda", "sec3", [
        ("03_wave77_kerspenhausen_zwiebelturm.png",
         (18164.0, 48796.0, y3 + 17.5),
         (18122.0, 48758.0, y3 + 15.5),
         20.5, 2560, 1440),
    ])

    # 4. Borken-Arnsbach: 1:1 SW/S angle matching Wikimedia photo (full brown sandstone nave, Treppenturm, board & 4 Wichhaeuschen!)
    y4 = terrain_h(-10748.0, 22036.0, "sec4")
    setup_scene_and_render("borken_arnsbach_schwalm", "sec4", [
        ("04_wave77_arnsbach_johanneskirche.png",
         (-10764.0, 22084.0, y4 + 14.5),
         (-10747.0, 22036.0, y4 + 13.5),
         21.0, 2560, 1440),
    ])
