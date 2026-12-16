#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE visual verification renderer for Wave 26:
  1. 01_bad_karlshafen_baroque_harbor_sv.png  (Across Hafenbecken past MS Hessen straight onto 1718 White-Baroque Rathaus!)
  2. 02_trendelburg_rapunzel_castle_hero.png  (40m Weser red-sandstone Rapunzelturm w/ cascading golden braid & stepped-gable Palas!)
  3. 03_sababurg_sleeping_beauty_hero.png     (1334 Dornroeschenschloss Sababurg twin onion-dome towers, ivy ruins & gatehouse!)
  4. 04_wave26_grimm_fairy_tale_aerial.png    (3-panel QHD aerial montage of Bad Karlshafen, Trendelburg & Sababurg!)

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

from wave26_common import (
    ANCHORS, MASKS, GAME_LANDMARKS, ROADS_RAILS_JSON,
    ArchBuilder, LocalFrame, clear_scene, terrain_h,
)

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave26_preview"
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

    world = bpy.data.worlds.new("W26_Sky")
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

    sun_data = bpy.data.lights.new("W26_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("W26_Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(sun_rot))


def _make_terrain_and_roads(zone, stem):
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, zone)
    mk = MASKS[stem]
    x0, x1 = mk["minX"] - 160.0, mk["maxX"] + 160.0
    z0, z1 = mk["minZ"] - 160.0, mk["maxZ"] + 160.0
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
    # Shot 1: Bad Karlshafen looking SW from NE harbor quay across Hafenbecken & MS Hessen onto 1718 White-Baroque Rathaus!
    _render_shot(
        "karlshafen", "bad_karlshafen_baroque_harbor",
        cam_wx=3293.0, cam_wz=-43352.0, cam_wy=109.4,
        tgt_wx=3244.0, tgt_wz=-43296.0, tgt_wy=108.5,
        lens=22.0, out_path=os.path.join(OUT_DIR, "01_bad_karlshafen_baroque_harbor_sv.png"),
        sun_rot=125.0,
    )

    # Shot 2: Trendelburg Rapunzel Castle looking E onto 40m Rapunzelturm w/ cascading golden braid, stepped-gable Palas & flags!
    _render_shot(
        "trendelburg", "trendelburg_rapunzel_castle",
        cam_wx=1264.0, cam_wz=-35736.0, cam_wy=181.0,
        tgt_wx=1336.0, tgt_wz=-35740.0, tgt_wy=185.0,
        lens=24.0, out_path=os.path.join(OUT_DIR, "02_trendelburg_rapunzel_castle_hero.png"),
        sun_rot=155.0,
    )

    # Shot 3: Sababurg Sleeping Beauty Castle looking SE onto twin Baroque onion-dome towers, Renaissance Palas & arched gatehouse!
    _render_shot(
        "sababurg", "sababurg_sleeping_beauty_castle",
        cam_wx=9192.0, cam_wz=-32476.0, cam_wy=347.0,
        tgt_wx=9264.0, tgt_wz=-32436.0, tgt_wy=352.0,
        lens=28.0, out_path=os.path.join(OUT_DIR, "03_sababurg_sleeping_beauty_hero.png"),
        sun_rot=205.0,
    )

    # Shot 4: 3-panel QHD Aerial Montage renders (stitched via system Python PIL!)
    _render_shot(
        "karlshafen", "bad_karlshafen_baroque_harbor",
        cam_wx=3395.0, cam_wz=-43455.0, cam_wy=215.0,
        tgt_wx=3274.0, tgt_wz=-43326.0, tgt_wy=104.0,
        lens=28.0, out_path=os.path.join(OUT_DIR, "_aer_karlshafen.png"), res_x=2200, res_y=640,
        sun_rot=125.0,
    )
    _render_shot(
        "trendelburg", "trendelburg_rapunzel_castle",
        cam_wx=1195.0, cam_wz=-35635.0, cam_wy=265.0,
        tgt_wx=1320.0, tgt_wz=-35738.0, tgt_wy=168.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_aer_trendelburg.png"), res_x=1440, res_y=810,
        sun_rot=160.0,
    )
    _render_shot(
        "sababurg", "sababurg_sleeping_beauty_castle",
        cam_wx=9105.0, cam_wz=-32550.0, cam_wy=442.0,
        tgt_wx=9250.0, tgt_wz=-32442.0, tgt_wy=342.0,
        lens=28.0, out_path=os.path.join(OUT_DIR, "_aer_sababurg.png"), res_x=1440, res_y=810,
        sun_rot=205.0,
    )
    print("[RENDER] All 6 raw Wave 26 renders complete.")


if __name__ == "__main__":
    main()
