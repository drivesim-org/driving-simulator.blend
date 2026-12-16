#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 65:
  01_wave65_wildeck_schloss_blumenstein.png
  02_wave65_berkatal_frankershausen.png
  03_wave65_schwarzenborn_knuell.png
  04_wave65_hohenroda_mansbach_schloss.png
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
from wave65_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave65_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def add_terrain_skirt(zone, ax, az, half=340.0, step=8.0):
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
    # 1. Wildeck Blumenstein: Iconic 1727 hilltop Torbogen archway + ruined corner turret & courtyard overlooking the valley!
    setup_scene_and_render("wildeck_richelsdorf_schloss_blumenstein", "richelsdorf", [
        ("01_wave65_wildeck_schloss_blumenstein.png",
         (39428.0, 32605.0, terrain_h(39394.4, 32563.7, "richelsdorf") + 12.5),
         (39394.0, 32562.0, terrain_h(39394.4, 32563.7, "richelsdorf") + 6.5),
         24.0, 2560, 1440),
    ])

    # 2. Berkatal-Frankershausen: 1:1 West-South hero angle showing 1827 4-column banded Doric portico, crimson doors & East Chorturm!
    setup_scene_and_render("berkatal_frankershausen_frau_holle", "frankershausen", [
        ("02_wave65_berkatal_frankershausen.png",
         (36350.0, 1368.0, terrain_h(36379.4, 1344.1, "frankershausen") + 10.5),
         (36381.0, 1344.0, terrain_h(36379.4, 1344.1, "frankershausen") + 12.0),
         23.0, 2560, 1440),
    ])

    # 3. Schwarzenborn (480m Knuell): Showcasing 1305 Ev. Stadtkirche (1673 slate lantern + high choir) & Rathaus Marktplatz!
    setup_scene_and_render("schwarzenborn_knuell_480m", "schwarzenborn", [
        ("03_wave65_schwarzenborn_knuell.png",
         (3340.0, 38092.0, terrain_h(3382.5, 38056.3, "schwarzenborn") + 19.0),
         (3378.0, 38055.0, terrain_h(3382.5, 38056.3, "schwarzenborn") + 15.0),
         24.0, 2560, 1440),
    ])

    # 4. Hohenroda-Mansbach: Clear panoramic SE-to-NW vista framing golden Geyso-Schloss + Schlosstor (L), 1577 Oberhof (C) & 35m Ev. Kirche (R)!
    setup_scene_and_render("hohenroda_mansbach_schloss", "mansbach", [
        ("04_wave65_hohenroda_mansbach_schloss.png",
         (36535.0, 52080.0, terrain_h(36495.0, 51980.0, "mansbach") + 28.0),
         (36482.0, 51982.0, terrain_h(36495.0, 51980.0, "mansbach") + 11.0),
         21.0, 2560, 1440),
    ])
