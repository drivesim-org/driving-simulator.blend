#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE visual verification renderer for Wave 32:
  1. 01_diemelstadt_rhoden_schloss_hero.png (1647 Baroque Schloss Rhoden East Wing, 8 dormers, cupola & Waldeck crest!)
  2. 02_wanfried_schlagd_harbor_hero.png    (Across Werra river & barge onto 1600 Schlagd warehouse + 51m Neo-Gothic Stadtkirche!)
  3. 03_sontra_marktplatz_st_georg_hero.png (Marktplatz Maibaum + 1668 Fachwerk Rathaus Sontra + hilltop St. Georg Welsche Haube!)
  4. 04_wave32_diemel_werra_aerial.png      (3-panel QHD aerial montage of Rhoden, Wanfried & Sontra!)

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

from wave32_common import (
    ANCHORS, MASKS, GAME_LANDMARKS, ROADS_RAILS_JSON,
    ArchBuilder, LocalFrame, clear_scene, terrain_h,
)

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave32_preview"
os.makedirs(OUT_DIR, exist_ok=True)


def _setup_eevee_and_sky(res_x=2560, res_y=1440, sun_rot=142.0):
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
    scene.view_settings.exposure = -0.30
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True

    world = bpy.data.worlds.new("W32_Sky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "PREETHAM"
    sky.sun_elevation = math.radians(34.0)
    sky.sun_rotation = math.radians(sun_rot)
    if hasattr(sky, "turbidity"):
        sky.turbidity = 2.3
    bg.inputs["Strength"].default_value = 0.56
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("W32_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("W32_Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(sun_rot))


def _make_terrain_and_roads(zone, stem):
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, zone)
    mk = MASKS[stem]
    x0, x1 = mk["minX"] - 180.0, mk["maxX"] + 180.0
    z0, z1 = mk["minZ"] - 180.0, mk["maxZ"] + 180.0
    step = 10.0
    nx = int((x1 - x0) / step) + 1
    nz = int((z1 - z0) / step) + 1

    mat_g = bpy.data.materials.new("Preview_Terrain")
    mat_g.use_nodes = True
    mat_g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.24, 0.09, 1.0)
    mat_g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95

    mat_r = bpy.data.materials.new("Preview_Road")
    mat_r.use_nodes = True
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.095, 0.105, 1.0)
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86

    ab = ArchBuilder()
    pts = [[fr.terrain_pt(x0 + ix * step, z0 + iz * step, -0.05) for ix in range(nx)] for iz in range(nz)]
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            ab.add_quad(pts[iz][ix], pts[iz][ix + 1], pts[iz + 1][ix + 1], pts[iz + 1][ix],
                        [(0, 0), (1, 0), (1, 1), (0, 1)], 0)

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
            p0 = fr.terrain_pt(ax0 - nxv, az0 - nzv, 0.06)
            p1 = fr.terrain_pt(ax0 + nxv, az0 + nzv, 0.06)
            p2 = fr.terrain_pt(bx0 + nxv, bz0 + nzv, 0.06)
            p3 = fr.terrain_pt(bx0 - nxv, bz0 - nzv, 0.06)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], 1)

    mesh = bpy.data.meshes.new("Preview_Backdrop")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.materials.append(mat_g)
    mesh.materials.append(mat_r)
    obj = bpy.data.objects.new("Preview_Backdrop", mesh)
    bpy.context.scene.collection.objects.link(obj)


def _render_shot(zone, stem, cam_wx, cam_wz, cam_wy, tgt_wx, tgt_wz, tgt_wy, lens, out_path, res_x=2560, res_y=1440, sun_rot=142.0):
    clear_scene()
    _setup_eevee_and_sky(res_x, res_y, sun_rot=sun_rot)
    _make_terrain_and_roads(zone, stem)
    glb_path = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
    bpy.ops.import_scene.gltf(filepath=glb_path)

    fr = LocalFrame(*ANCHORS[stem], zone)
    cam_pt = fr.pt(cam_wx, cam_wz, cam_wy)
    tgt_pt = fr.pt(tgt_wx, tgt_wz, tgt_wy)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam_data.clip_start = 0.25
    cam_data.clip_end = 4000.0
    cam_obj = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = cam_pt
    direction = (tgt_pt - cam_pt).normalized()
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDER] {out_path}")


def main():
    # Shot 1: Diemelstadt-Rhoden — looking WSW onto 1647 Baroque Schloss Rhoden East Wing, 8 dormers, Waldeck crest & cupola!
    _render_shot(
        "rhoden", "diemelstadt_rhoden_baroque_schloss",
        cam_wx=-27420.0, cam_wz=-24615.0, cam_wy=329.5,
        tgt_wx=-27466.0, tgt_wz=-24636.0, tgt_wy=334.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "01_diemelstadt_rhoden_schloss_hero.png"),
        sun_rot=60.0,
    )

    # Shot 2: Wanfried — across Werra harbor water & moored barge onto 1600 Schlagd trading warehouse + 51m Neo-Gothic Stadtkirche!
    _render_shot(
        "wanfried", "wanfried_werra_historic_harbor",
        cam_wx=53430.0, cam_wz=7132.0, cam_wy=175.0,
        tgt_wx=53495.0, tgt_wz=7168.0, tgt_wy=179.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "02_wanfried_schlagd_harbor_hero.png"),
        sun_rot=215.0,
    )

    # Shot 3: Sontra — Marktplatz looking SSW past Guild Maibaum onto unobstructed 1668 Fachwerk Rathaus & hilltop St. Georg Welsche Haube!
    _render_shot(
        "sontra", "sontra_b27_fachwerk_altstadt",
        cam_wx=37470.0, cam_wz=19999.0, cam_wy=233.5,
        tgt_wx=37454.0, tgt_wz=20068.0, tgt_wy=243.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "03_sontra_marktplatz_st_georg_hero.png"),
        sun_rot=240.0,
    )

    # Shot 4: 3-panel QHD Aerial Montage renders
    _render_shot(
        "rhoden", "diemelstadt_rhoden_baroque_schloss",
        cam_wx=-27240.0, cam_wz=-24505.0, cam_wy=415.0,
        tgt_wx=-27425.0, tgt_wz=-24630.0, tgt_wy=318.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_aer_rhoden.png"), res_x=2200, res_y=640,
        sun_rot=60.0,
    )
    _render_shot(
        "wanfried", "wanfried_werra_historic_harbor",
        cam_wx=53360.0, cam_wz=7050.0, cam_wy=268.0,
        tgt_wx=53545.0, tgt_wz=7225.0, tgt_wy=172.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_aer_wanfried.png"), res_x=1440, res_y=810,
        sun_rot=215.0,
    )
    _render_shot(
        "sontra", "sontra_b27_fachwerk_altstadt",
        cam_wx=37585.0, cam_wz=19895.0, cam_wy=332.0,
        tgt_wx=37455.0, tgt_wz=20075.0, tgt_wy=232.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_aer_sontra.png"), res_x=1440, res_y=810,
        sun_rot=240.0,
    )
    print("[RENDER] All 6 raw Wave 32 renders complete.")


if __name__ == "__main__":
    main()
