#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) EEVEE Visual Verification Renderer for Wave 38:
  01_neukirchen_nikolaikirche_markt_hero.png
  02_malsfeld_brauerei_kirche_hero.png
  03_kassel_harleshausen_west_sv.png
  + 3 aerial panels stitched into 04_wave38_knuell_fulda_kassel_aerial.png by system python3.
"""

import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from wave38_common import ANCHORS, terrain_h, LocalFrame

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave38_preview"
os.makedirs(OUT_DIR, exist_ok=True)


def add_terrain_skirt(zone, anchor_x, anchor_z, radius=260.0, step=10.0):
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


def setup_render(w=2560, h=1440, sun_deg=(48.0, 0.0, -38.0)):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    if hasattr(sc, "eevee"):
        if hasattr(sc.eevee, "taa_render_samples"):
            sc.eevee.taa_render_samples = 24
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.exposure = -1.35

    # Crisp North Hesse afternoon sky world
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

    # Golden sun key light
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
    add_terrain_skirt(zone, ax, az, radius=240.0, step=8.0)
    setup_render(2560, 1440, sun_deg=sun_deg)
    render_cam(hero_cam, hero_tgt, zone, ax, az, hero_lens, os.path.join(OUT_DIR, hero_png), 2560, 1440)
    render_cam(aer_cam, aer_tgt, zone, ax, az, 34.0, os.path.join(OUT_DIR, aer_png), 1280, 960)


def main():
    # 1. Neukirchen (Knuell): Dramatic hero angle across Marktplatz toward full 37.5m Nikolaikirche + Rathaus + Knuell-Brunnen!
    y_nk = terrain_h(-3892.0, 42685.0, "neukirchen")
    render_model(
        "neukirchen_knuell_marktplatz", "neukirchen",
        hero_cam=(-3948.0, 42652.0, y_nk + 24.0),
        hero_tgt=(-3886.0, 42686.0, y_nk + 18.0),
        hero_lens=24.0,
        hero_png="01_neukirchen_nikolaikirche_markt_hero.png",
        aer_cam=(-4015.0, 42815.0, y_nk + 115.0),
        aer_tgt=(-3886.0, 42680.0, y_nk + 8.0),
        aer_png="_panel_01_neukirchen.png",
        sun_deg=(50.0, 0.0, -52.0),
    )

    # 2. Malsfeld: Hero SW angle showcasing Ev. Kirche Malsfeld + Gemeinde Hall + Malsfelder Brauerei 34m chimney & banners!
    y_mf = terrain_h(9915.0, 17810.0, "malsfeld")
    render_model(
        "malsfeld_brauerei_fulda", "malsfeld",
        hero_cam=(9802.0, 17915.0, y_mf + 30.0),
        hero_tgt=(9905.0, 17780.0, y_mf + 14.0),
        hero_lens=25.0,
        hero_png="02_malsfeld_brauerei_kirche_hero.png",
        aer_cam=(9730.0, 17985.0, y_mf + 130.0),
        aer_tgt=(9920.0, 17795.0, y_mf + 8.0),
        aer_png="_panel_02_malsfeld.png",
        sun_deg=(48.0, 0.0, -35.0),
    )

    # 3. Kassel-Harleshausen-West: Elevated plaza view showing triangular fountain, NVV Bus shelter, Wolfhager Str. shops, 45.4m Church & Solar Grundschule!
    y_nw = terrain_h(2520.0, -9275.0, "kassel_nw")
    render_model(
        "kassel_harleshausen_west_jungfernkopf", "kassel_nw",
        hero_cam=(2596.0, -9322.0, y_nw + 18.5),
        hero_tgt=(2518.0, -9266.0, y_nw + 16.5),
        hero_lens=24.0,
        hero_png="03_kassel_harleshausen_west_sv.png",
        aer_cam=(2690.0, -9420.0, y_nw + 125.0),
        aer_tgt=(2505.0, -9270.0, y_nw + 8.0),
        aer_png="_panel_03_kassel_nw.png",
        sun_deg=(46.0, 0.0, -45.0),
    )


if __name__ == "__main__":
    main()
