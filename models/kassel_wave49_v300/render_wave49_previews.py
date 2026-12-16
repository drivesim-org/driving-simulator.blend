#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 3 QHD (2560x1440) EEVEE hero previews + 3 aerial panels for Wave 49 Kassel Inner-City Gaps:
  01_wave49_suedstadt_sepulkral.png
  02_wave49_rothenditmold_st_joseph.png
  03_wave49_fasanenhof_erloeserkirche.png
  + aerial panels (stitched into 04_wave49_kassel_gaps_aerial.png by system python3)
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
from wave49_common import ANCHORS, terrain_h

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave49_preview"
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
    # 1. Suedstadt / Weinberg / Museum fuer Sepulkralkultur (looking NW up Weinbergterrassen toward Sepulkralkultur rotunda + pyramid!)
    setup_scene_and_render("kassel_suedstadt_weinberg_sepulkral", "grimmwelt", [
        ("01_wave49_suedstadt_sepulkral.png",
         (6062.0, -6218.0, terrain_h(6062.0, -6218.0, "grimmwelt") + 38.0),
         (5995.0, -6295.0, terrain_h(5995.0, -6295.0, "grimmwelt") + 7.0),
         30.0, 2560, 1440),
        ("_aerial_suedstadt.png",
         (5945.0, -6065.0, terrain_h(5945.0, -6260.0, "grimmwelt") + 175.0),
         (5948.0, -6268.0, terrain_h(5948.0, -6268.0, "grimmwelt") + 4.0),
         26.0, 854, 1440),
    ])

    # 2. Rothenditmold / St. Joseph + Marienkrankenhaus + 1929 Otto Haesler Rothenbergsiedlung
    setup_scene_and_render("kassel_rothenditmold_st_joseph", "rothenditmold", [
        ("02_wave49_rothenditmold_st_joseph.png",
         (5390.0, -8602.0, terrain_h(5390.0, -8602.0, "rothenditmold") + 32.0),
         (5476.0, -8485.0, terrain_h(5476.0, -8485.0, "rothenditmold") + 11.0),
         26.0, 2560, 1440),
        ("_aerial_rothenditmold.png",
         (5480.0, -8235.0, terrain_h(5475.0, -8495.0, "rothenditmold") + 175.0),
         (5475.0, -8495.0, terrain_h(5475.0, -8495.0, "rothenditmold") + 6.0),
         26.0, 853, 1440),
    ])

    # 3. Fasanenhof / 1957 Ev. Erloeserkirche (looking NW from south-east to showcase 3 PV solar strips, louver balcony, open clock & Zeltdach spire!)
    setup_scene_and_render("kassel_fasanenhof_erloeserkirche", "fasanenhof", [
        ("03_wave49_fasanenhof_erloeserkirche.png",
         (7688.0, -8770.0, terrain_h(7688.0, -8770.0, "fasanenhof") + 22.0),
         (7626.0, -8822.0, terrain_h(7626.0, -8822.0, "fasanenhof") + 13.0),
         32.0, 2560, 1440),
        ("_aerial_fasanenhof.png",
         (7635.0, -8600.0, terrain_h(7635.0, -8825.0, "fasanenhof") + 175.0),
         (7635.0, -8825.0, terrain_h(7635.0, -8825.0, "fasanenhof") + 5.0),
         26.0, 853, 1440),
    ])
