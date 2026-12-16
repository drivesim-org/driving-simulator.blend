#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) EEVEE Visual Verification Renderer for Wave 41:
  01_niedervellmar_kirche_bahnhof_hero.png  (2-up QHD showcase of Adventskirche Zeltdach + Bahnhof RT1/RT4!)
  02_twiste_st_veit_wehrkirche_hero.png     (QHD hero of St. Veit slate Knickhelm + Waldeck Fachwerk!)
  03_heinebach_kirche_kirchberg_hero.png    (QHD hero of Baroque Ev. Kirche Heinebach + Fulda Fachwerk!)
  04_wave41_north_waldeck_fulda_aerial.png  (2x2 QHD aerial overview of all 4 surgical Wave 41 GLBs!)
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

from wave41_common import ANCHORS, terrain_h, LocalFrame

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave41_preview"
os.makedirs(OUT_DIR, exist_ok=True)


def add_terrain_skirt(zone, anchor_x, anchor_z, radius=240.0, step=8.0):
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


def render_model(stem, zone, hero_cam, hero_tgt, hero_lens, hero_png, hero_sz, aer_cam, aer_tgt, aer_png, sun_deg=(48.0, 0.0, -40.0)):
    blend_path = os.path.join(SCRIPT_DIR, f"{stem}.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    ax, az = ANCHORS[stem]
    add_terrain_skirt(zone, ax, az, radius=220.0, step=8.0)
    setup_render(hero_sz[0], hero_sz[1], sun_deg=sun_deg)
    render_cam(hero_cam, hero_tgt, zone, ax, az, hero_lens, os.path.join(OUT_DIR, hero_png), hero_sz[0], hero_sz[1])
    render_cam(aer_cam, aer_tgt, zone, ax, az, 34.0, os.path.join(OUT_DIR, aer_png), 1280, 960)


def main():
    # 1a. Niedervellmar Adventskirche (left panel of 01)
    y_nk = terrain_h(5160.0, -11436.0, "niedervellmar")
    render_model(
        "vellmar_niedervellmar_kirche", "niedervellmar",
        hero_cam=(5106.0, -11484.0, y_nk + 20.0),
        hero_tgt=(5156.0, -11438.0, y_nk + 13.0),
        hero_lens=24.0,
        hero_png="_hero_nv_kirche.png", hero_sz=(1280, 1440),
        aer_cam=(5020.0, -11580.0, y_nk + 115.0),
        aer_tgt=(5158.0, -11440.0, y_nk + 6.0),
        aer_png="_aer_01_nv_kirche.png",
        sun_deg=(48.0, 0.0, -45.0),
    )

    # 1b. Niedervellmar Bahnhof RT1/RT4 (right panel of 01)
    y_nb = terrain_h(5432.0, -11152.0, "niedervellmar")
    render_model(
        "vellmar_niedervellmar_bahnhof", "niedervellmar",
        hero_cam=(5396.0, -11118.0, y_nb + 10.5),
        hero_tgt=(5442.0, -11156.0, y_nb + 3.5),
        hero_lens=26.0,
        hero_png="_hero_nv_bahnhof.png", hero_sz=(1280, 1440),
        aer_cam=(5335.0, -11045.0, y_nb + 90.0),
        aer_tgt=(5436.0, -11155.0, y_nb + 2.0),
        aer_png="_aer_02_nv_bahnhof.png",
        sun_deg=(48.0, 0.0, -30.0),
    )

    # 2. Twistetal-Twiste: St. Veit Wehrkirche (34.2m slate Knickhelm) + Waldeck Fachwerk!
    y_tw = terrain_h(-30320.0, -9360.0, "twiste")
    render_model(
        "twistetal_twiste_st_veit", "twiste",
        hero_cam=(-30362.0, -9305.0, y_tw + 21.0),
        hero_tgt=(-30310.0, -9359.0, y_tw + 14.5),
        hero_lens=25.0,
        hero_png="02_twiste_st_veit_wehrkirche_hero.png", hero_sz=(2560, 1440),
        aer_cam=(-30480.0, -9060.0, y_tw + 135.0),
        aer_tgt=(-30325.0, -9275.0, y_tw + 6.0),
        aer_png="_aer_03_twiste.png",
        sun_deg=(50.0, 0.0, -45.0),
    )

    # 3. Alheim-Heinebach: Baroque Ev. Kirche Heinebach on Kirchberg + Fulda Fachwerk!
    y_hb = terrain_h(18775.0, 22558.0, "heinebach")
    render_model(
        "alheim_heinebach_kirche_fachwerk", "heinebach",
        hero_cam=(18734.0, 22592.0, y_hb + 16.5),
        hero_tgt=(18775.0, 22558.0, y_hb + 11.5),
        hero_lens=25.0,
        hero_png="03_heinebach_kirche_kirchberg_hero.png", hero_sz=(2560, 1440),
        aer_cam=(18605.0, 22745.0, y_hb + 120.0),
        aer_tgt=(18782.0, 22565.0, y_hb + 6.0),
        aer_png="_aer_04_heinebach.png",
        sun_deg=(48.0, 0.0, -42.0),
    )


if __name__ == "__main__":
    main()
