#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render QHD (2560x1440) Blender 5.3.1 EEVEE hero previews for all 3
Belarus, Baltics & Ukraine iconic landmarks into:
  /home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_by_ua_preview/

Uses MULTIPLE_SCATTERING sky, AgX, bg=0.22, sun=2.2, exposure=-1.35. Zero Cyrillic.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_by_ua_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def add_horizon_ground(z_level=-0.12, rgba=(0.15, 0.21, 0.12, 1.0)):
    bm = bmesh.new()
    s = 450.0
    v = [
        bm.verts.new((-s, -s, z_level)),
        bm.verts.new((s, -s, z_level)),
        bm.verts.new((s, s, z_level)),
        bm.verts.new((-s, s, z_level)),
    ]
    bm.faces.new(v)
    mesh = bpy.data.meshes.new("HorizonGround")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("HorizonMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.94
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("HorizonGround", mesh)
    bpy.context.scene.collection.objects.link(obj)


def add_vilnius_valley_ground():
    """Neris river channel water strip flanked by continuous green Vilnius valley riverbanks."""
    # River water strip along y=-23..+23
    bm = bmesh.new()
    s = 460.0
    bm.faces.new([bm.verts.new(p) for p in ((-s, -24.0, -3.55), (s, -24.0, -3.55), (s, 24.0, -3.55), (-s, 24.0, -3.55))])
    mesh_w = bpy.data.meshes.new("NerisHorizonWater")
    bm.to_mesh(mesh_w); bm.free()
    mw = bpy.data.materials.new("NerisWaterHorizon")
    mw.use_nodes = True
    mw.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.04, 0.12, 0.19, 1.0)
    mw.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.08
    mesh_w.materials.append(mw)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("NerisHorizonWater", mesh_w))

    # Green valley terrain outside river channel (y <= -24 and y >= +24)
    bm2 = bmesh.new()
    for y0, y1 in ((-s, -24.0), (24.0, s)):
        bm2.faces.new([bm2.verts.new(p) for p in ((-s, y0, -0.14), (s, y0, -0.14), (s, y1, -0.14), (-s, y1, -0.14))])
    mesh_g = bpy.data.meshes.new("VilniusValleyGround")
    bm2.to_mesh(mesh_g); bm2.free()
    mg = bpy.data.materials.new("VilniusValleyMat")
    mg.use_nodes = True
    mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.21, 0.11, 1.0)
    mg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    mesh_g.materials.append(mg)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("VilniusValleyGround", mesh_g))


def render_landmark(blend_stem, out_png, cam_pos, tgt_pos, sun_from, lens=24.0, ground_z=-0.12, ground_rgba=(0.14, 0.20, 0.11, 1.0), vilnius_valley=False):
    blend_path = os.path.join(SCRIPT_DIR, f"{blend_stem}.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    if vilnius_valley:
        add_vilnius_valley_ground()
    else:
        add_horizon_ground(ground_z, ground_rgba)

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.render.resolution_x = 2560
    sc.render.resolution_y = 1440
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
    sky.sun_elevation = math.radians(32.0)
    sky.sun_rotation = math.radians(138.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 2.2
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_dir = (Vector(tgt_pos) - Vector(sun_from)).normalized()
    sun_o.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o
    cam_o.location = Vector(cam_pos)
    cam_o.rotation_euler = (Vector(tgt_pos) - Vector(cam_pos)).to_track_quat("-Z", "Y").to_euler()

    out_path = os.path.join(PREV_DIR, out_png)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[PREVIEW] {out_path} ({os.path.getsize(out_path) // 1024} KB)")


def main(only=None):
    # 1. Brest PL-BY M1/E30 Border Checkpoint + Brest Stele + Belarusian Green M1 Portal Gantry
    if only is None or "01" in only:
        render_landmark(
            "by_brest_m1_border_gateway",
            "01_by_brest_m1_border_gateway.png",
            cam_pos=(-42.0, -34.0, 13.5),
            tgt_pos=(10.0, 2.0, 4.5),
            sun_from=(-90.0, -60.0, 85.0),
            lens=26.0,
            ground_z=-0.16,
        )

    # 2. Gates of Minsk (Vorota Minska, Privokzalnaya Square twin towers + FULL West clock & East BSSR emblem + transit stop)
    if only is None or "02" in only:
        render_landmark(
            "by_minsk_city_gates_station",
            "02_by_minsk_city_gates_station.png",
            cam_pos=(-42.0, -64.0, 14.5),
            tgt_pos=(0.0, 9.0, 23.0),
            sun_from=(-90.0, -95.0, 95.0),
            lens=22.0,
            ground_z=-0.16,
            ground_rgba=(0.18, 0.19, 0.20, 1.0),
        )

    # 3. Vilnius Gediminas Tower on Castle Hill + King Mindaugas Tied-Arch Bridge + Via Baltica Gantry + Baltic Streetfront
    if only is None or "03" in only:
        render_landmark(
            "lt_vilnius_gediminas_neris_bridge",
            "03_lt_vilnius_gediminas_neris_bridge.png",
            cam_pos=(-46.0, 46.0, 19.5),
            tgt_pos=(10.0, -26.0, 14.5),
            sun_from=(-75.0, 82.0, 95.0),
            lens=23.5,
            vilnius_valley=True,
        )


if __name__ == "__main__":
    main()
