#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE visual verification renderer for Wave 35:
  1. 01_wabern_jagdschloss_baroque_hero.png (1701 Baroque Jagdschloss Wabern Mittelrisalit, 3 arched windows, dormers & blue-clock cupola!)
  2. 02_wabern_bahnhof_zuckerfabrik_hero.png(Main-Weser Bahnhof Wabern & 1880 Zuckerfabrik brick silos + 48m chimney!)
  3. 03_treysa_totenkirche_rathaus_hero.png (1230 Open Gothic Totenkirche Ruin arcades & 34m Butzenturm + 1650 Rathaus Treysa w/ Eckerker!)
  4. 04_diemeltalsperre_dam_hero.png        (1912-1923 194m x 42m Curved Stone Diemeltalsperre Dam, 12 vaulted buttresses, spillway & Kraftwerk!)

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

from wave35_common import (
    ANCHORS, MASKS, GAME_LANDMARKS, ROADS_RAILS_JSON,
    ArchBuilder, LocalFrame, clear_scene, terrain_h,
)

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave35_preview"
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

    world = bpy.data.worlds.new("W35_Sky")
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

    sun_data = bpy.data.lights.new("W35_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("W35_Sun", sun_data)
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
    # Shot 1: Baroque Jagdschloss Wabern (looking W from formal east garden lawn onto Mittelrisalit, 3 arched windows, dormers & blue-clock cupola!)
    _render_shot(
        "wabern", "wabern_jagdschloss_baroque",
        cam_wx=-4028.0, cam_wz=16496.0, cam_wy=174.5,
        tgt_wx=-4075.3, tgt_wz=16490.0, tgt_wy=177.0,
        lens=24.0, out_path=os.path.join(OUT_DIR, "01_wabern_jagdschloss_baroque_hero.png"),
        sun_rot=60.0,
    )

    # Shot 2: Wabern Main-Weser Bahnhof & 1880 Zuckerfabrik (framing DB Bahnhof Wabern in foreground + Zuckerfabrik silos & 48m chimney behind!)
    _render_shot(
        "wabern", "wabern_bahnhof_junction",
        cam_wx=-3080.0, cam_wz=16655.0, cam_wy=176.5,
        tgt_wx=-3175.0, tgt_wz=16722.0, tgt_wy=178.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "02_wabern_bahnhof_zuckerfabrik_hero.png"),
        sun_rot=200.0,
    )

    # Shot 3A & 3B: Treysa — 2-panel side-by-side QHD showcase of 1230 Open Gothic Totenkirche Ruin + 1650 Rathaus Treysa w/ twin Eckerker!
    _render_shot(
        "treysa", "treysa_totenkirche_marktplatz",
        cam_wx=-14665.0, cam_wz=37855.0, cam_wy=248.0,
        tgt_wx=-14696.0, tgt_wz=37823.0, tgt_wy=247.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "_treysa_totenkirche.png"), res_x=1280, res_y=1440,
        sun_rot=140.0,
    )
    _render_shot(
        "treysa", "treysa_totenkirche_marktplatz",
        cam_wx=-14747.0, cam_wz=37846.0, cam_wy=247.0,
        tgt_wx=-14749.7, tgt_wz=37882.4, tgt_wy=248.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_treysa_rathaus.png"), res_x=1280, res_y=1440,
        sun_rot=215.0,
    )

    # Shot 4: Diemeltalsperre — Iconic valley vista from north tailwater looking straight up at the 194m x 42m Curved Stone Dam, 12 vaulted buttresses, twin towers, foaming spillways & Kraftwerk!
    _render_shot(
        "diemelsee", "diemeltalsperre_diemelsee_dam",
        cam_wx=-46872.0, cam_wz=-14015.0, cam_wy=368.0,
        tgt_wx=-46898.0, tgt_wz=-13902.0, tgt_wy=362.0,
        lens=22.0, out_path=os.path.join(OUT_DIR, "04_diemeltalsperre_dam_hero.png"),
        sun_rot=225.0,
    )
    print("[RENDER] All 4 QHD Wave 35 renders complete.")


if __name__ == "__main__":
    main()
