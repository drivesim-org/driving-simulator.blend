#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 92:
  01_wave92_lenderscheid_kirche.png
  02_wave92_obermoellrich_kirche.png
  03_wave92_dorfitter_bartholomaeus.png
  04_wave92_unterhaun_kirche.png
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
from wave92_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave92_preview"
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
    # 1. Frielendorf-Lenderscheid: SW corner 3/4 view matching 05_wiki photo (full spire cross headroom!)
    y1 = terrain_h(-1824.2, 31722.3, "sec1")
    setup_scene_and_render("frielendorf_lenderscheid_kirche", "sec1", [
        ("01_wave92_lenderscheid_kirche.png",
         (-1843.5, 31746.5, y1 + 11.2),
         (-1824.2, 31722.3, y1 + 11.2),
         20.5, 2560, 1440),
    ])

    # 2. Fritzlar-Obermoellrich: SSW elevated view matching 06_wiki photo (full steps + plaque + spire cross!)
    y2 = terrain_h(-5712.2, 14015.4, "sec2")
    setup_scene_and_render("fritzlar_obermoellrich_kirche", "sec2", [
        ("02_wave92_obermoellrich_kirche.png",
         (-5717.5, 14043.5, y2 + 10.5),
         (-5711.5, 14015.4, y2 + 9.4),
         21.5, 2560, 1440),
    ])

    # 3. Voehl-Dorfitter: Open ESE view matching 07_wiki photo (full golden weathercock headroom!)
    y3 = terrain_h(-35713.2, 1919.7, "sec3")
    setup_scene_and_render("voehl_dorfitter_bartholomaeus", "sec3", [
        ("03_wave92_dorfitter_bartholomaeus.png",
         (-35690.5, 1924.5, y3 + 11.5),
         (-35713.2, 1919.7, y3 + 8.6),
         20.0, 2560, 1440),
    ])

    # 4. Hauneck-Unterhaun: SSW view matching 08_wiki photo (full golden orb & weathercock headroom!)
    y4 = terrain_h(22515.8, 46295.4, "sec4")
    setup_scene_and_render("hauneck_unterhaun_kirche", "sec4", [
        ("04_wave92_unterhaun_kirche.png",
         (22497.5, 46323.5, y4 + 12.8),
         (22515.5, 46295.4, y4 + 12.6),
         20.0, 2560, 1440),
    ])
