#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) EEVEE Visual Verification Renderer for Wave 47:
  01_bad_wildungen_1403_stadtkirche_hero.png
  02_kassel_unterneustadt_schillstrasse_hero.png
  03_kassel_kurhessen_therme_pagoda_hero.png
  + 3 aerial panels stitched into 04_wave47_urban_masterpieces_aerial.png by system python3.
"""

import os
import sys
import math
import bpy
import bmesh

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from wave47_common import ANCHORS, terrain_h, LocalFrame

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave47_preview"
os.makedirs(OUT_DIR, exist_ok=True)


def add_terrain_skirt(zone, anchor_x, anchor_z, radius=260.0, step=8.0):
    fr = LocalFrame(anchor_x, anchor_z, zone)
    bm = bmesh.new()
    xs = [anchor_x - radius + i * step for i in range(int(2 * radius / step) + 1)]
    zs = [anchor_z - radius + j * step for j in range(int(2 * radius / step) + 1)]
    grid = [[bm.verts.new(fr.terrain_pt(x, z, -0.08)) for x in xs] for z in zs]
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    mesh = bpy.data.meshes.new("TerrainSkirt")
    bm.to_mesh(mesh); bm.free()
    mat = bpy.data.materials.new("TerrainMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.14, 0.21, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.94
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("TerrainSkirt", mesh)
    bpy.context.scene.collection.objects.link(obj)


def setup_render(w=2560, h=1440, sun_deg=(48.0, 0.0, -40.0)):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    if hasattr(sc, "eevee") and hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.exposure = -1.35

    world = bpy.data.worlds.new("SkyWorld")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.22
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(30.0)
    sky.sun_rotation = math.radians(142.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = 2.2
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    sun_o.rotation_euler = tuple(math.radians(a) for a in sun_deg)
    sc.collection.objects.link(sun_o)


def render_cam(cam_w, tgt_w, zone, anchor_x, anchor_z, lens, out_png, w=2560, h=1440):
    fr = LocalFrame(anchor_x, anchor_z, zone)
    c_pt = fr.pt(*cam_w)
    t_pt = fr.pt(*tgt_w)
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.clip_start = 0.5
    cd.clip_end = 4000.0
    co = bpy.data.objects.new("Cam", cd)
    co.location = c_pt
    co.rotation_euler = (t_pt - c_pt).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(co)
    bpy.context.scene.camera = co
    bpy.context.scene.render.resolution_x = w
    bpy.context.scene.render.resolution_y = h
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co, do_unlink=True)
    print(f"[RENDER] Saved {out_png}")


def render_model(stem, zone, hero_cam, hero_tgt, hero_lens, hero_png, aer_cam, aer_tgt, aer_png, sun_deg=(48.0, 0.0, -40.0)):
    blend_path = os.path.join(SCRIPT_DIR, f"{stem}.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    ax, az = ANCHORS[stem]
    add_terrain_skirt(zone, ax, az, radius=260.0, step=8.0)
    setup_render(2560, 1440, sun_deg=sun_deg)
    render_cam(hero_cam, hero_tgt, zone, ax, az, hero_lens, os.path.join(OUT_DIR, hero_png), 2560, 1440)
    render_cam(aer_cam, aer_tgt, zone, ax, az, 34.0, os.path.join(OUT_DIR, aer_png), 1280, 960)


def main():
    # 1. Bad Wildungen Altstadt: Dramatic SE hero showing Polygonal Choir Apse + 4 Quergiebel + 52.5m West Tower + Rathaus!
    y_bw = terrain_h(-19360.0, 14865.0, "bad_wildungen")
    render_model(
        "bad_wildungen_altstadt_stadtkirche", "bad_wildungen",
        hero_cam=(-19288.0, 14912.0, y_bw + 32.0),
        hero_tgt=(-19366.0, 14864.0, y_bw + 24.0),
        hero_lens=24.0,
        hero_png="01_bad_wildungen_1403_stadtkirche_hero.png",
        aer_cam=(-19185.0, 15040.0, y_bw + 140.0),
        aer_tgt=(-19358.0, 14865.0, y_bw + 12.0),
        aer_png="_panel_01_bw.png",
        sun_deg=(48.0, 0.0, -42.0),
    )

    # 2. Kassel-Unterneustadt East: Elevated SW boulevard view of Retail Arcade, 6-Story Brick Towers & Urban Blocks!
    y_un = terrain_h(7835.0, -6965.0, "unterneustadt")
    render_model(
        "kassel_unterneustadt_schillstrasse", "unterneustadt",
        hero_cam=(7732.0, -6890.0, y_un + 30.0),
        hero_tgt=(7878.0, -6965.0, y_un + 12.0),
        hero_lens=24.0,
        hero_png="02_kassel_unterneustadt_schillstrasse_hero.png",
        aer_cam=(7615.0, -6685.0, y_un + 150.0),
        aer_tgt=(7845.0, -6965.0, y_un + 8.0),
        aer_png="_panel_02_un.png",
        sun_deg=(48.0, 0.0, -35.0),
    )

    # 3. Kassel-Bad Wilhelmshoehe Kurhessen-Therme: Dramatic SE hero showcasing Crimson Pagoda Gate, Zen Bridge, Turquoise Lagoons & Green-Copper Vaults!
    y_kt = terrain_h(1705.0, -6785.0, "kurhessen_therme")
    render_model(
        "kassel_bad_wilhelmshoehe_kurhessen_therme", "kurhessen_therme",
        hero_cam=(1764.0, -6758.0, y_kt + 19.0),
        hero_tgt=(1708.0, -6784.0, y_kt + 6.5),
        hero_lens=24.0,
        hero_png="03_kassel_kurhessen_therme_pagoda_hero.png",
        aer_cam=(1855.0, -6645.0, y_kt + 135.0),
        aer_tgt=(1735.0, -6785.0, y_kt + 6.0),
        aer_png="_panel_03_kt.png",
        sun_deg=(46.0, 0.0, -45.0),
    )


if __name__ == "__main__":
    main()
