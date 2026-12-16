#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE visual verification renderer for Wave 17:
  1. 01_vellmar_rathausplatz_tram1_sv.png   (Vellmar Rathausplatz, Kulturhalle Piazza, fountain, flags, KVG Tram 1)
  2. 02_kaufungen_1017_stiftskirche_hero.png (1017 Romanesque Imperial Abbey Stiftskirche Oberkaufungen & Fachwerk)
  3. 03_fasanenhof_ihringshausen_b3_sv.png   (Kassel-Fasanenhof B 3 highway sign, Tram 3/6/7 Terminus, Versoehnungskirche)
  4. 04_wave17_north_east_towns_aerial.png   (3-panel QHD aerial montage of all 3 Wave 17 towns)

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave17_common import (
    ANCHORS, MASKS, GAME_LANDMARKS, ROADS_RAILS_JSON,
    ArchBuilder, LocalFrame, clear_scene, terrain_h,
)

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave17_preview"
os.makedirs(OUT_DIR, exist_ok=True)


def _setup_eevee_and_sky(res_x=2560, res_y=1440):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            pass
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -0.32
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True

    world = bpy.data.worlds.new("W17_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "PREETHAM"
    sky.sun_elevation = math.radians(34.0)
    sky.sun_rotation = math.radians(135.0)
    if hasattr(sky, "turbidity"):
        sky.turbidity = 2.4
    bg.inputs["Strength"].default_value = 0.55
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("W17_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("W17_Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(138.0))


def _make_terrain_and_roads(zone, stem):
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, zone)
    mk = MASKS[stem]
    x0, x1 = mk["minX"] - 140.0, mk["maxX"] + 140.0
    z0, z1 = mk["minZ"] - 140.0, mk["maxZ"] + 140.0
    step = 10.0
    nx = int((x1 - x0) / step) + 1
    nz = int((z1 - z0) / step) + 1

    # Grassy rolling terrain backdrop
    mat_g = bpy.data.materials.new("Preview_Terrain")
    mat_g.use_nodes = True
    bsdf = mat_g.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.14, 0.25, 0.09, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95

    mat_r = bpy.data.materials.new("Preview_Road")
    mat_r.use_nodes = True
    bsdf_r = mat_r.node_tree.nodes["Principled BSDF"]
    bsdf_r.inputs["Base Color"].default_value = (0.09, 0.095, 0.105, 1.0)
    bsdf_r.inputs["Roughness"].default_value = 0.86

    mat_rl = bpy.data.materials.new("Preview_Rail")
    mat_rl.use_nodes = True
    bsdf_rl = mat_rl.node_tree.nodes["Principled BSDF"]
    bsdf_rl.inputs["Base Color"].default_value = (0.34, 0.28, 0.22, 1.0)
    bsdf_rl.inputs["Roughness"].default_value = 0.82

    ab = ArchBuilder()
    pts = [[fr.terrain_pt(x0 + ix * step, z0 + iz * step, -0.04) for ix in range(nx)] for iz in range(nz)]
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            ab.add_quad(pts[iz][ix], pts[iz][ix + 1], pts[iz + 1][ix + 1], pts[iz + 1][ix],
                        [(0, 0), (1, 0), (1, 1), (0, 1)], 0)

    # Overlay real DriveSim roads & live tram rails so QA sees exact lane/rail alignment!
    with open(ROADS_RAILS_JSON, "r") as rf:
        rr = json.load(rf)
    for rd in rr.get("roads", {}).get(zone, []):
        rpts = rd.get("pts", [])
        hw = float(rd.get("w", 6.0)) * 0.5
        for k in range(len(rpts) - 1):
            ax0, az0 = rpts[k][0], rpts[k][2]
            bx0, bz0 = rpts[k + 1][0], rpts[k + 1][2]
            dx, dz = bx0 - ax0, bz0 - az0
            L = math.hypot(dx, dz)
            if L < 0.2 or not (x0 <= ax0 <= x1 and z0 <= az0 <= z1):
                continue
            nxv, nzv = -dz / L * hw, dx / L * hw
            p0 = fr.terrain_pt(ax0 - nxv, az0 - nzv, 0.05)
            p1 = fr.terrain_pt(ax0 + nxv, az0 + nzv, 0.05)
            p2 = fr.terrain_pt(bx0 + nxv, bz0 + nzv, 0.05)
            p3 = fr.terrain_pt(bx0 - nxv, bz0 - nzv, 0.05)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], 1)

    for rl in rr.get("rails", {}).get(zone, []):
        rpts = rl.get("pts", [])
        hw = 1.45
        for k in range(len(rpts) - 1):
            ax0, az0 = rpts[k][0], rpts[k][2]
            bx0, bz0 = rpts[k + 1][0], rpts[k + 1][2]
            dx, dz = bx0 - ax0, bz0 - az0
            L = math.hypot(dx, dz)
            if L < 0.2 or not (x0 <= ax0 <= x1 and z0 <= az0 <= z1):
                continue
            nxv, nzv = -dz / L * hw, dx / L * hw
            p0 = fr.terrain_pt(ax0 - nxv, az0 - nzv, 0.09)
            p1 = fr.terrain_pt(ax0 + nxv, az0 + nzv, 0.09)
            p2 = fr.terrain_pt(bx0 + nxv, bz0 + nzv, 0.09)
            p3 = fr.terrain_pt(bx0 - nxv, bz0 - nzv, 0.09)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], 2)

    mesh = bpy.data.meshes.new("Preview_Backdrop")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.materials.append(mat_g)
    mesh.materials.append(mat_r)
    mesh.materials.append(mat_rl)
    obj = bpy.data.objects.new("Preview_Backdrop", mesh)
    bpy.context.scene.collection.objects.link(obj)


def _render_shot(zone, stem, cam_wx, cam_wz, cam_h, tgt_wx, tgt_wz, tgt_h, lens, out_path, res_x=2560, res_y=1440):
    clear_scene()
    _setup_eevee_and_sky(res_x, res_y)
    _make_terrain_and_roads(zone, stem)
    glb_path = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
    bpy.ops.import_scene.gltf(filepath=glb_path)

    fr = LocalFrame(*ANCHORS[stem], zone)
    cam_pt = fr.terrain_pt(cam_wx, cam_wz, cam_h)
    tgt_pt = fr.terrain_pt(tgt_wx, tgt_wz, tgt_h)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.25
    cam_data.clip_end = 3000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = cam_pt
    direction = (tgt_pt - cam_pt).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {out_path}")


def _stitch_3panel_aerial(p1, p2, p3, out_path):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 2560, 1440
    canvas = Image.new("RGB", (W, H), (22, 26, 32))
    # Top row: Vellmar (left) & Kassel-Fasanenhof (right); Bottom full-width panoramic hero: 1017 Stiftskirche Oberkaufungen!
    im1 = Image.open(p1).convert("RGB").resize((1272, 712), Image.LANCZOS)
    im2 = Image.open(p3).convert("RGB").resize((1272, 712), Image.LANCZOS)
    im3 = Image.open(p2).convert("RGB").resize((2552, 716), Image.LANCZOS)
    canvas.paste(im1, (4, 4))
    canvas.paste(im2, (1284, 4))
    canvas.paste(im3, (4, 720))

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    labels = [
        (24, 20, "VELLMAR TOWN CENTER  |  Rathausplatz · Kulturhalle Piazza · Ahnepark · KVG Tram 1"),
        (1304, 20, "KASSEL-FASANENHOF / B 3  |  Ihringshaeuser Str. · Tram 3/6/7 · Versoehnungskirche"),
        (24, 738, "OBERKAUFUNGEN  |  1017 Romanesque Imperial Abbey Stiftskirche · Stiftsgarten · Medieval Fachwerk Core"),
    ]
    for lx, ly, txt in labels:
        bbox = draw.textbbox((lx, ly), txt, font=font)
        draw.rectangle([bbox[0] - 10, bbox[1] - 6, bbox[2] + 14, bbox[3] + 8], fill=(14, 22, 34))
        draw.text((lx, ly), txt, fill=(246, 248, 250), font=font)
    canvas.save(out_path, format="PNG")
    print(f"[MONTAGE] {out_path}")


def main():
    # Shot 1: Vellmar Rathausplatz, Kulturhalle Piazza, fountain, flags, KVG Tram 1 (100% clear view!)
    _render_shot(
        "vellmar", "vellmar_rathausplatz_ahnepark",
        cam_wx=4596.0, cam_wz=-12142.0, cam_h=9.5,
        tgt_wx=4602.0, tgt_wz=-12072.0, tgt_h=8.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "01_vellmar_rathausplatz_tram1_sv.png"),
    )

    # Shot 2: 1017 Romanesque Imperial Abbey Stiftskirche Oberkaufungen & Fachwerk (full 39m spires & crosses in frame!)
    _render_shot(
        "kaufungen", "kaufungen_stiftskirche_oberkaufungen",
        cam_wx=16164.0, cam_wz=-3198.0, cam_h=14.0,
        tgt_wx=16234.0, tgt_wz=-3158.0, tgt_h=18.5,
        lens=24.0, out_path=os.path.join(OUT_DIR, "02_kaufungen_1017_stiftskirche_hero.png"),
    )

    # Shot 3: Kassel-Fasanenhof B 3 highway sign, Tram 3/6/7 Terminus (DFI facing cam!) & Versoehnungskirche campanile
    _render_shot(
        "fasanenhof", "kassel_fasanenhof_ihringshausen",
        cam_wx=8028.0, cam_wz=-9758.0, cam_h=7.2,
        tgt_wx=8085.0, tgt_wz=-9694.0, tgt_h=9.5,
        lens=24.0, out_path=os.path.join(OUT_DIR, "03_fasanenhof_ihringshausen_b3_sv.png"),
    )

    # Shot 4: 3-panel QHD Aerial Montage renders (stitched via system Python PIL right after!)
    tmp1 = os.path.join(OUT_DIR, "_aer_vellmar.png")
    tmp2 = os.path.join(OUT_DIR, "_aer_kaufungen.png")
    tmp3 = os.path.join(OUT_DIR, "_aer_fasanenhof.png")
    _render_shot(
        "vellmar", "vellmar_rathausplatz_ahnepark",
        cam_wx=4495.0, cam_wz=-12245.0, cam_h=120.0,
        tgt_wx=4575.0, tgt_wz=-12085.0, tgt_h=6.0,
        lens=32.0, out_path=tmp1, res_x=1440, res_y=810,
    )
    _render_shot(
        "kaufungen", "kaufungen_stiftskirche_oberkaufungen",
        cam_wx=16130.0, cam_wz=-3252.0, cam_h=102.0,
        tgt_wx=16236.0, tgt_wz=-3152.0, tgt_h=14.0,
        lens=32.0, out_path=tmp2, res_x=2200, res_y=640,
    )
    _render_shot(
        "fasanenhof", "kassel_fasanenhof_ihringshausen",
        cam_wx=7945.0, cam_wz=-9860.0, cam_h=125.0,
        tgt_wx=8075.0, tgt_wz=-9685.0, tgt_h=8.0,
        lens=30.0, out_path=tmp3, res_x=1440, res_y=810,
    )
    print("[RENDER] All 6 raw renders complete (stitching via system Python PIL).")


if __name__ == "__main__":
    main()
