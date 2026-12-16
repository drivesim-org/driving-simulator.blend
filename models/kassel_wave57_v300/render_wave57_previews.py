#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) EEVEE hero previews (1 full QHD shot per Wave 57 landmark):
  01_wave57_reichensachsen_kirche.png
  02_wave57_friedlos_fuldatal.png
  03_wave57_roehrenfurth_kirche.png
  04_wave57_geismar_donareiche.png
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
from wave57_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave57_preview"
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
    # 1. Reichensachsen: Full 58.8 m spire + golden finial + Baroque red-clay hipped nave + B 27/B 452 Fachwerk!
    setup_scene_and_render("wehretal_reichensachsen_kirche", "reichensachsen", [
        ("01_wave57_reichensachsen_kirche.png",
         (41522.0, 10862.0, terrain_h(41586.0, 10781.0, "reichensachsen") + 30.0),
         (41588.0, 10781.0, terrain_h(41586.0, 10781.0, "reichensachsen") + 28.0),
         24.0, 2560, 1440),
    ])

    # 2. Friedlos: Full 32.8 m spire + golden cross + semicircular apse + yellow B 27 sign!
    setup_scene_and_render("ludwigsau_friedlos_fuldatal", "friedlos", [
        ("02_wave57_friedlos_fuldatal.png",
         (24258.0, 38990.0, terrain_h(24313.0, 38945.0, "friedlos") + 19.0),
         (24314.0, 38943.0, terrain_h(24313.0, 38945.0, "friedlos") + 16.5),
         27.0, 2560, 1440),
    ])

    # 3. Roehrenfurth: Clean 3/4 oblique angle showcasing stone-and-Fachwerk nave + Dachreiter + B 83 village!
    setup_scene_and_render("melsungen_roehrenfurth_kirche", "roehrenfurth", [
        ("03_wave57_roehrenfurth_kirche.png",
         (10396.0, 10808.0, terrain_h(10431.0, 10768.0, "roehrenfurth") + 17.5),
         (10431.0, 10768.0, terrain_h(10431.0, 10768.0, "roehrenfurth") + 11.5),
         28.0, 2560, 1440),
    ])

    # 4. Fritzlar-Geismar: Dramatic 1:1 Wikimedia angle over semicircular SW Wehrmauer bastion + 723 AD Donareiche monolith up to Wehrkirche tower!
    setup_scene_and_render("fritzlar_geismar_donareiche_kirche", "geismar", [
        ("04_wave57_geismar_donareiche.png",
         (-10655.0, 12774.0, terrain_h(-10630.0, 12725.0, "geismar") + 12.0),
         (-10628.0, 12728.0, terrain_h(-10630.0, 12725.0, "geismar") + 10.5),
         28.0, 2560, 1440),
    ])
