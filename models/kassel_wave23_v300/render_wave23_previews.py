#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) Blender EEVEE visual verification renderer for Wave 23:
  1. 01_edertalsperre_1914_dam_hero.png        (Dramatic valley view of curved 1914 Edertalsperre dam, twin towers, 39 bays & Kraftwerk!)
  2. 02_schloss_waldeck_cliff_hero.png         (Dramatic cliffside hero view of 12th-c. Schloss Waldeck high above Lake Edersee!)
  3. 03_schloss_friedrichstein_baroque_hero.png (Iconic valley-up golden-yellow Baroque Schloss Friedrichstein & round onion-dome tower!)
  4. 04_wave23_edersee_castles_aerial.png      (3-panel QHD aerial montage of Edertalsperre, Schloss Waldeck & Schloss Friedrichstein!)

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

from wave23_common import (
    ANCHORS, MASKS, GAME_LANDMARKS, ROADS_RAILS_JSON,
    ArchBuilder, LocalFrame, clear_scene, terrain_h,
)

OUT_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave23_preview"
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

    world = bpy.data.worlds.new("W23_Sky")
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

    sun_data = bpy.data.lights.new("W23_Sun", type="SUN")
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_data.angle = math.radians(1.4)
    sun_obj = bpy.data.objects.new("W23_Sun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(12.0), math.radians(sun_rot))


def _make_terrain_and_roads(zone, stem, lake_level=None):
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, zone)
    mk = MASKS[stem]
    x0, x1 = mk["minX"] - 220.0, mk["maxX"] + 220.0
    z0, z1 = mk["minZ"] - 220.0, mk["maxZ"] + 220.0
    step = 10.0
    nx = int((x1 - x0) / step) + 1
    nz = int((z1 - z0) / step) + 1

    mat_g = bpy.data.materials.new("Preview_Terrain")
    mat_g.use_nodes = True
    mat_g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.24, 0.09, 1.0)
    mat_g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95

    mat_w = bpy.data.materials.new("Preview_Lake")
    mat_w.use_nodes = True
    bsdf_w = mat_w.node_tree.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.05, 0.20, 0.28, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.08

    mat_r = bpy.data.materials.new("Preview_Road")
    mat_r.use_nodes = True
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.095, 0.105, 1.0)
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86

    ab = ArchBuilder()
    pts = [[fr.terrain_pt(x0 + ix * step, z0 + iz * step, -0.05) for ix in range(nx)] for iz in range(nz)]
    hs = [[terrain_h(x0 + ix * step, z0 + iz * step, zone) for ix in range(nx)] for iz in range(nz)]
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            is_lake = (lake_level is not None and
                       max(hs[iz][ix], hs[iz][ix + 1], hs[iz + 1][ix + 1], hs[iz + 1][ix]) <= lake_level + 0.6 and
                       min(hs[iz][ix], hs[iz][ix + 1], hs[iz + 1][ix + 1], hs[iz + 1][ix]) >= lake_level - 1.2)
            ab.add_quad(pts[iz][ix], pts[iz][ix + 1], pts[iz + 1][ix + 1], pts[iz + 1][ix],
                        [(0, 0), (1, 0), (1, 1), (0, 1)], 1 if is_lake else 0)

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
            ab.add_quad(p0, p1, p2, p3, [(0, 0), (1, 0), (1, 1), (0, 1)], 2)

    mesh = bpy.data.meshes.new("Preview_Backdrop")
    ab.bm.to_mesh(mesh)
    ab.bm.free()
    mesh.materials.append(mat_g)
    mesh.materials.append(mat_w)
    mesh.materials.append(mat_r)
    obj = bpy.data.objects.new("Preview_Backdrop", mesh)
    bpy.context.scene.collection.objects.link(obj)


def _render_shot(zone, stem, cam_wx, cam_wz, cam_wy, tgt_wx, tgt_wz, tgt_wy, lens, out_path, res_x=2560, res_y=1440, lake_level=None, sun_rot=142.0):
    clear_scene()
    _setup_eevee_and_sky(res_x, res_y, sun_rot=sun_rot)
    _make_terrain_and_roads(zone, stem, lake_level=lake_level)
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
    # Shot 1: Iconic downstream valley panorama of 1914 Edertalsperre (matching 05_wiki_waldeck_2.jpg!)
    _render_shot(
        "edertalsperre", "edersee_edertalsperre_dam",
        cam_wx=-23745.0, cam_wz=7925.0, cam_wy=248.0,
        tgt_wx=-23905.0, tgt_wz=7765.0, tgt_wy=228.0,
        lens=24.0, out_path=os.path.join(OUT_DIR, "01_edertalsperre_1914_dam_hero.png"),
        lake_level=244.8, sun_rot=215.0,
    )

    # Shot 2: Dramatic cliffside view looking up at 12th-c. Schloss Waldeck perched above Lake Edersee!
    _render_shot(
        "waldeck", "edersee_schloss_waldeck",
        cam_wx=-24020.0, cam_wz=5655.0, cam_wy=406.0,
        tgt_wx=-24105.0, tgt_wz=5510.0, tgt_wy=422.0,
        lens=28.0, out_path=os.path.join(OUT_DIR, "02_schloss_waldeck_cliff_hero.png"),
        lake_level=244.8, sun_rot=155.0,
    )

    # Shot 3: Iconic valley-up Baroque Schloss Friedrichstein view (matching 06_wiki_friedrichstein_2.jpg!)
    _render_shot(
        "friedrichstein", "bad_wildungen_schloss_friedrichstein",
        cam_wx=-19148.0, cam_wz=14392.0, cam_wy=302.0,
        tgt_wx=-19052.0, tgt_wz=14342.0, tgt_wy=318.0,
        lens=32.0, out_path=os.path.join(OUT_DIR, "03_schloss_friedrichstein_baroque_hero.png"),
        sun_rot=130.0,
    )

    # Shot 4: 3-panel QHD Aerial Montage renders (stitched via system Python PIL!)
    _render_shot(
        "edertalsperre", "edersee_edertalsperre_dam",
        cam_wx=-23635.0, cam_wz=7945.0, cam_wy=355.0,
        tgt_wx=-23890.0, tgt_wz=7765.0, tgt_wy=225.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_aer_dam.png"), res_x=2200, res_y=640,
        lake_level=244.8, sun_rot=215.0,
    )
    _render_shot(
        "waldeck", "edersee_schloss_waldeck",
        cam_wx=-24020.0, cam_wz=5710.0, cam_wy=525.0,
        tgt_wx=-24045.0, tgt_wz=5455.0, tgt_wy=412.0,
        lens=26.0, out_path=os.path.join(OUT_DIR, "_aer_waldeck.png"), res_x=1440, res_y=810,
        lake_level=244.8, sun_rot=155.0,
    )
    _render_shot(
        "friedrichstein", "bad_wildungen_schloss_friedrichstein",
        cam_wx=-19245.0, cam_wz=14455.0, cam_wy=418.0,
        tgt_wx=-19065.0, tgt_wz=14295.0, tgt_wy=306.0,
        lens=28.0, out_path=os.path.join(OUT_DIR, "_aer_friedrichstein.png"), res_x=1440, res_y=810,
        sun_rot=130.0,
    )
    print("[RENDER] All 6 raw Wave 23 renders complete.")


if __name__ == "__main__":
    main()
