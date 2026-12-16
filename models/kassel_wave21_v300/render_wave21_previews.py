#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE visual verification renderer for Wave 21:
  1. 01_hofgeismar_marktplatz_rathaus_sv.png   (1595 Rathaus stepped gable, Marktbrunnen, Maibaum, Fachwerk & St. Marien)
  2. 02_wolfhagen_rathaus_st_anna_hero.png     (1657 Burgundy-Fachwerk Rathaus, Maerchenbrunnen & 51.5m Gothic St. Anna)
  3. 03_sandershausen_kirche_niestetal_sv.png  (Baroque Ev. Kirche Sandershausen Welsche Haube, NVV Bus 30/32/52 & Fachwerk)
  4. 04_wave21_fairy_tale_towns_aerial.png     (3-panel QHD aerial montage of Hofgeismar, Wolfhagen & Niestetal-Sandershausen)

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

from wave21_common import (
    ANCHORS, MASKS, GAME_LANDMARKS, ROADS_RAILS_JSON,
    ArchBuilder, LocalFrame, clear_scene,
)

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave21_preview"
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
    scene.view_settings.exposure = -0.30
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 32
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True

    world = bpy.data.worlds.new("W21_Sky")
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

    sun_data = bpy.data.lights.new("W21_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("W21_Sun", sun_data)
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

    mat_g = bpy.data.materials.new("Preview_Terrain")
    mat_g.use_nodes = True
    mat_g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.25, 0.09, 1.0)
    mat_g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95

    mat_r = bpy.data.materials.new("Preview_Road")
    mat_r.use_nodes = True
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.095, 0.105, 1.0)
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86

    ab = ArchBuilder()
    pts = [[fr.terrain_pt(x0 + ix * step, z0 + iz * step, -0.04) for ix in range(nx)] for iz in range(nz)]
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
            p0 = fr.terrain_pt(ax0 - nxv, az0 - nzv, 0.05)
            p1 = fr.terrain_pt(ax0 + nxv, az0 + nzv, 0.05)
            p2 = fr.terrain_pt(bx0 + nxv, bz0 + nzv, 0.05)
            p3 = fr.terrain_pt(bx0 - nxv, bz0 - nzv, 0.05)
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], 1)

    mesh = bpy.data.meshes.new("Preview_Backdrop")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.materials.append(mat_g)
    mesh.materials.append(mat_r)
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


def main():
    # Shot 1: Hofgeismar Marktplatz looking S across Marktbrunnen & Maibaum to 1595 Rathaus stepped gable & St. Marien spire
    _render_shot(
        "hofgeismar", "hofgeismar_altstadt_marktplatz",
        cam_wx=-1643.0, cam_wz=-27074.0, cam_h=6.8,
        tgt_wx=-1635.0, tgt_wz=-27002.0, tgt_h=12.5,
        lens=24.0, out_path=os.path.join(OUT_DIR, "01_hofgeismar_marktplatz_rathaus_sv.png"),
    )

    # Shot 2: Wolfhagen Marktplatz framing BOTH full 51.5m Gothic St. Anna spire AND 1657 Burgundy-Fachwerk Rathaus + Maerchenbrunnen!
    _render_shot(
        "wolfhagen", "wolfhagen_altstadt_rathaus",
        cam_wx=-16250.0, cam_wz=-7966.0, cam_h=7.8,
        tgt_wx=-16292.0, tgt_wz=-7968.0, tgt_h=20.5,
        lens=16.5, out_path=os.path.join(OUT_DIR, "02_wolfhagen_rathaus_st_anna_hero.png"),
    )

    # Shot 3: Niestetal-Sandershausen Ev. Kirche Welsche Haube + NVV Bus 30/32/52 shelter + Fachwerk village core!
    _render_shot(
        "sandershausen", "niestetal_sandershausen_fulda",
        cam_wx=10426.0, cam_wz=-7772.0, cam_h=7.2,
        tgt_wx=10388.0, tgt_wz=-7737.0, tgt_h=13.5,
        lens=24.0, out_path=os.path.join(OUT_DIR, "03_sandershausen_kirche_niestetal_sv.png"),
    )

    # Shot 4: 3-panel QHD Aerial Montage renders (stitched via system Python PIL!)
    _render_shot(
        "hofgeismar", "hofgeismar_altstadt_marktplatz",
        cam_wx=-1685.0, cam_wz=-27210.0, cam_h=118.0,
        tgt_wx=-1695.0, tgt_wz=-27002.0, tgt_h=14.0,
        lens=28.0, out_path=os.path.join(OUT_DIR, "_aer_hofgeismar.png"), res_x=1440, res_y=810,
    )
    _render_shot(
        "wolfhagen", "wolfhagen_altstadt_rathaus",
        cam_wx=-16130.0, cam_wz=-8082.0, cam_h=118.0,
        tgt_wx=-16288.0, tgt_wz=-7955.0, tgt_h=22.0,
        lens=25.0, out_path=os.path.join(OUT_DIR, "_aer_wolfhagen.png"), res_x=2200, res_y=640,
    )
    _render_shot(
        "sandershausen", "niestetal_sandershausen_fulda",
        cam_wx=10360.0, cam_wz=-7365.0, cam_h=152.0,
        tgt_wx=10240.0, tgt_wz=-7620.0, tgt_h=10.0,
        lens=23.0, out_path=os.path.join(OUT_DIR, "_aer_sandershausen.png"), res_x=1440, res_y=810,
    )
    print("[RENDER] All 6 raw Wave 21 renders complete.")


if __name__ == "__main__":
    main()
