#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render 4 crisp QHD (2560x1440) Blender 5.3.1 EEVEE hero previews for the DriveSim 3.0.0
Ural & Western Siberia landmarks and regional authenticity style kit:
  01_ru_ural_europe_asia_obelisk.png
  02_ru_yekaterinburg_iset_plotinka.png
  03_ru_omsk_uspensky_metrobridge.png
  04_eurasia_ru_pl_style_kit.png
Uses MULTIPLE_SCATTERING sky, AgX, exposure=-1.35, sun=2.3, clean horizon ground skirt.
Zero literal Cyrillic.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/eurasia_ural_siberia_preview"
os.makedirs(PREV_DIR, exist_ok=True)


def add_ground_apron(radius=650.0, z_level=-0.12, color=(0.16, 0.22, 0.13, 1.0)):
    bm = bmesh.new()
    v0 = bm.verts.new((-radius, -radius, z_level))
    v1 = bm.verts.new((radius, -radius, z_level))
    v2 = bm.verts.new((radius, radius, z_level))
    v3 = bm.verts.new((-radius, radius, z_level))
    bm.faces.new((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new("HorizonApron")
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new("HorizonMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.94
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("HorizonApron", mesh)
    bpy.context.scene.collection.objects.link(obj)


def render_blend(blend_stem, out_png, cam_pos, tgt_pos, lens=28.0, sun_rot=(50, 12, 32), apron_z=-0.12):
    blend_path = os.path.join(SCRIPT_DIR, f"{blend_stem}.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    add_ground_apron(radius=900.0, z_level=apron_z)

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    sc.render.resolution_x = 2560
    sc.render.resolution_y = 1440
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -1.35

    w = bpy.data.worlds.new("EurasiaSky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.24
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = math.radians(29.0)
    sky.sun_rotation = math.radians(146.0)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun", type="SUN")
    sun_d.energy = 2.35
    sun_d.angle = math.radians(1.5)
    sun_o = bpy.data.objects.new("Sun", sun_d)
    sc.collection.objects.link(sun_o)
    sun_o.rotation_euler = tuple(math.radians(a) for a in sun_rot)

    cam_d = bpy.data.cameras.new("HeroCam")
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 3500.0
    cam_o = bpy.data.objects.new("HeroCam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o

    c_v = Vector(cam_pos)
    t_v = Vector(tgt_pos)
    cam_o.location = c_v
    cam_o.rotation_euler = (t_v - c_v).to_track_quat("-Z", "Y").to_euler()

    out_path = os.path.join(PREV_DIR, out_png)
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    kb = os.path.getsize(out_path) / 1024.0
    print(f"[PREVIEW QHD] {out_png:44s} ({kb:7.1f} KB) -> {out_path}")


def main():
    # 1. Europe-Asia Border Monument (P242 17 km): low dramatic highway-layby 3/4 view showing obelisk, rings, EVROPA/AZIYA plinth & P242/tourist signs
    render_blend(
        "ru_ural_europe_asia_obelisk",
        "01_ru_ural_europe_asia_obelisk.png",
        cam_pos=(-15.5, -31.5, 6.2),
        tgt_pos=(0.0, 0.5, 7.6),
        lens=26.0,
        sun_rot=(48, 10, 34),
        apron_z=-0.16,
    )

    # 2. Yekaterinburg Iset Tower & Vysotsky Skyscraper + Plotinka Embankment: sweeping river-pond 3/4 hero shot capturing full crowns & spillway dam
    render_blend(
        "ru_yekaterinburg_iset_plotinka",
        "02_ru_yekaterinburg_iset_plotinka.png",
        cam_pos=(-42.0, -248.0, 42.0),
        tgt_pos=(0.0, 12.0, 74.0),
        lens=22.0,
        sun_rot=(46, 12, 32),
        apron_z=-0.20,
    )

    # 3. Omsk Dormition Cathedral + Irtysh Metro Bridge: elevated riverfront 3/4 angle capturing full cathedral facade, smooth golden dome, turquoise spire + double-deck bridge!
    render_blend(
        "ru_omsk_uspensky_metrobridge",
        "03_ru_omsk_uspensky_metrobridge.png",
        cam_pos=(-46.0, -104.0, 34.0),
        tgt_pos=(-4.0, 2.0, 21.5),
        lens=25.5,
        sun_rot=(48, 12, 35),
        apron_z=-0.20,
    )

    # 4. Eastern Europe & Russia Regional Style Kit: clean elevated 3/4 showcase capturing full P-44T mansard crown, Khrushchyovka, PO-2 fence, blue/green gantries, 5.19.1, bus shelter & rail barrier!
    render_blend(
        "eurasia_ru_pl_style_kit",
        "04_eurasia_ru_pl_style_kit.png",
        cam_pos=(-21.0, -69.0, 18.0),
        tgt_pos=(-1.0, 2.5, 12.5),
        lens=23.0,
        sun_rot=(50, 10, 28),
        apron_z=-0.16,
    )


if __name__ == "__main__":
    main()
