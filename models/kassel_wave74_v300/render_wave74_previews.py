#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews for Wave 74:
  01_wave74_fuerstenhagen_kirche.png
  02_wave74_roehrda_kirche_ringgau.png
  03_wave74_ernsthausen_burgwald.png
  04_wave74_deisel_rosenapfelkirche.png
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
from wave74_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave74_preview"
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
    # 1. Fuerstenhagen: 1:1 SE angle showcasing clay nave roof + dark-slate 5/8 choir cap + 1791 two-stage Baroque slate tower!
    setup_scene_and_render("heli_fuerstenhagen_lossetal", "fuerstenhagen", [
        ("01_wave74_fuerstenhagen_kirche.png",
         (20238.0, 4480.0, terrain_h(20205.5, 4450.0, "fuerstenhagen") + 16.5),
         (20203.0, 4450.0, terrain_h(20205.5, 4450.0, "fuerstenhagen") + 15.5),
         24.0, 2560, 1440),
    ])

    # 2. Ringgau-Roehrda: 1:1 SW angle framing full pointed-arch Kirchhoftor + lantern AND full terracotta-cupola tower finial!
    setup_scene_and_render("ringgau_roehrda_werra_meissner", "roehrda", [
        ("02_wave74_roehrda_kirche_ringgau.png",
         (45716.0, 16344.0, terrain_h(45748.0, 16310.0, "roehrda") + 14.5),
         (45744.0, 16308.0, terrain_h(45748.0, 16310.0, "roehrda") + 17.5),
         20.0, 2560, 1440),
    ])

    # 3. Burgwald-Ernsthausen: 1:1 SW angle framing white plaster, oversized red-sandstone quoins, oculus & 32m North-Choir tower!
    setup_scene_and_render("burgwald_ernsthausen_b252", "ernsthausen", [
        ("03_wave74_ernsthausen_burgwald.png",
         (-46722.0, 29886.0, terrain_h(-46690.1, 29857.0, "ernsthausen") + 16.5),
         (-46688.0, 29855.0, terrain_h(-46690.1, 29857.0, "ernsthausen") + 15.5),
         23.0, 2560, 1440),
    ])

    # 4. Trendelburg-Deisel: 1:1 SE angle framing 5/8 polygonal Gothic choir, Wesersandstein Mansard roof & 1736 3-tier Baroque Haubenlaterne!
    setup_scene_and_render("trendelburg_deisel_diemel", "deisel", [
        ("04_wave74_deisel_rosenapfelkirche.png",
         (340.0, -37774.0, terrain_h(304.7, -37804.8, "deisel") + 16.5),
         (302.0, -37805.0, terrain_h(304.7, -37804.8, "deisel") + 15.5),
         24.0, 2560, 1440),
    ])
