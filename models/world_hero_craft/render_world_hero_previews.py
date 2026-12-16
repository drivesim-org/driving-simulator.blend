#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QHD (2560x1440) EEVEE Preview Renderer for ALL DriveSim 3.0.0 World Hero Craft:
  1. 01_ksf_airbus_a320_sundair_hero.png      (3/4 front-left closeup of A320, engines, sharklets, gear, airstairs & tug)
  2. 02_ksf_apron_a320_bizjet_tower.png       (wide KSF apron shot: A320, Citation XLS+, terminal & 32 m DFS tower)
  3. 03_barge_ms_fulda_hero.png               (3/4 bow-starboard hero shot of 52 m MS FULDA cargo barge on Fulda water)
  4. 04_barge_ms_fulda_wheelhouse_closeup.png (2-panel QHD closeup: aft wheelhouse/helm/dinghy + containers/bow)
  5. 05_weser_ferry_and_christoph7.png        (4-panel QHD showcase: Weserfaehre, MS Hessen, Christoph 7 front & Fenestron!)

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender -b -t 2 --python render_world_hero_previews.py
"""

import os
import sys
import json
import math
import subprocess
import bpy
import bmesh
from mathutils import Vector

PREV_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/world_hero_craft_preview"
LM_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
W18_REF = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave18_refs"
os.makedirs(PREV_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_daylight_eevee(samples=24):
    sc = bpy.context.scene
    # Use BLENDER_EEVEE_NEXT or BLENDER_EEVEE depending on Blender 4/5 enum
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            pass
    if hasattr(sc, "eevee") and hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = min(samples, 16)
    if hasattr(sc, "eevee") and hasattr(sc.eevee, "use_raytracing"):
        sc.eevee.use_raytracing = False
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.65

    # Crisp European daylight Nishita / Sky world
    world = bpy.data.worlds.new("HeroDaylight")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.28
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "NISHITA"
        sky.sun_disc = True
        sky.sun_elevation = math.radians(34.0)
        sky.sun_rotation = math.radians(42.0)
        sky.air_density = 1.2
        sky.dust_density = 0.8
    except Exception:
        pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm crisp key sun + subtle cool sky bounce sun
    sun_d = bpy.data.lights.new("KeySun", type="SUN")
    sun_d.energy = 2.4
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("KeySun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(48.0), math.radians(14.0), math.radians(-38.0))

    fill_d = bpy.data.lights.new("SkyFill", type="SUN")
    fill_d.energy = 0.55
    fill_d.color = (0.76, 0.86, 1.0)
    fill_o = bpy.data.objects.new("SkyFill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    fill_o.rotation_euler = (math.radians(65.0), math.radians(-18.0), math.radians(135.0))


def import_glb(path, loc=(0.0, 0.0, 0.0)):
    bpy.ops.import_scene.gltf(filepath=path)
    if loc != (0.0, 0.0, 0.0):
        for o in bpy.context.selected_objects:
            if o.parent is None:
                o.location = Vector(loc)


def add_water_plane(z=0.0, size=240.0, color=(0.05, 0.14, 0.18)):
    bm = bmesh.new()
    hs = size * 0.5
    v = [bm.verts.new((-hs, -hs, z)), bm.verts.new((hs, -hs, z)),
         bm.verts.new((hs, hs, z)), bm.verts.new((-hs, hs, z))]
    bm.faces.new(v)
    m = bpy.data.meshes.new("WaterPlane")
    bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new("WaterPlane", m)
    bpy.context.collection.objects.link(o)
    mat = bpy.data.materials.new("FuldaWeserWater")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["Metallic"].default_value = 0.10
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.75
    o.data.materials.append(mat)


def add_helipad_pad(z=0.0, r=12.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=r, radius2=r, depth=0.30)
    for v in bm.verts:
        v.co.z += z - 0.15
    m = bpy.data.meshes.new("PreviewHelipad")
    bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new("PreviewHelipad", m)
    bpy.context.collection.objects.link(o)
    mat = bpy.data.materials.new("PadConcrete")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.34, 0.36, 0.38, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    o.data.materials.append(mat)


def sample_tgs(g, wx, wz):
    x0, z0, step, nx, nz, vals = g["x0"], g["z0"], g["step"], g["nx"], g["nz"], g["h"]
    fx, fz = (wx - x0) / step, (wz - z0) / step
    ix = max(0, min(nx - 2, int(math.floor(fx))))
    iz = max(0, min(nz - 2, int(math.floor(fz))))
    tx, tz = max(0.0, min(1.0, fx - ix)), max(0.0, min(1.0, fz - iz))
    def at(i, j): return vals[j][i] if isinstance(vals[0], list) else vals[j * nx + i]
    return (1 - tz) * ((1 - tx) * at(ix, iz) + tx * at(ix + 1, iz)) + tz * ((1 - tx) * at(ix, iz + 1) + tx * at(ix + 1, iz + 1))


def add_ksf_ground(g, anc_x, anc_z, anc_y):
    bm = bmesh.new()
    h_ap = sample_tgs(g, -510.0, -18350.0) - anc_y - 0.35
    v = [bm.verts.new((-1200, -1200, h_ap)), bm.verts.new((1200, -1200, h_ap)),
         bm.verts.new((1200, 1200, h_ap)), bm.verts.new((-1200, 1200, h_ap))]
    bm.faces.new(v)
    m = bpy.data.meshes.new("GroundGrass")
    bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new("GroundGrass", m)
    bpy.context.collection.objects.link(o)
    mat = bpy.data.materials.new("AirfieldGrass")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.20, 0.30, 0.14, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    o.data.materials.append(mat)


def render_cam(cam_pos, target, out_path, w=2560, h=1440, lens=36.0):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens
    cam_d.clip_start = 0.1
    cam_d.clip_end = 4000.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = Vector(cam_pos)
    direction = Vector(target) - Vector(cam_pos)
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_o
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_o, do_unlink=True)
    print(f"[RENDER] {os.path.basename(out_path)} ({w}x{h})")


def stitch_via_python3(spec_json):
    code = r'''
import os, sys, json
from PIL import Image, ImageDraw, ImageFont

def label_bar(im, text):
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    d.rectangle([0, 0, im.size[0], 46], fill=(16, 20, 28))
    d.text((18, 9), text, font=font, fill=(248, 248, 244))
    return im

spec = json.loads(sys.argv[1])
for job in spec:
    out = Image.new("RGB", tuple(job["size"]))
    for p in job["panels"]:
        im = Image.open(p["src"]).convert("RGB")
        if p.get("label"):
            im = label_bar(im, p["label"])
        out.paste(im, tuple(p["pos"]))
    out.save(job["out"])
    for p in job["panels"]:
        if os.path.exists(p["src"]):
            os.remove(p["src"])
    print("[STITCH]", os.path.basename(job["out"]))
'''
    subprocess.run(["python3", "-c", code, json.dumps(spec_json)], check=True)


def render_all():
    # ==================================================================
    # 1 & 2. KASSEL-CALDEN AIRPORT (KSF): A320 SUNDAIR HERO + WIDE APRON SHOT
    # ==================================================================
    clear_scene()
    setup_daylight_eevee(24)
    g1 = json.load(open(os.path.join(W18_REF, "terrain_ksf_airport.json")))
    anc_x, anc_z = -540.0, -18280.0
    ay = sample_tgs(g1, anc_x, anc_z)
    add_ksf_ground(g1, anc_x, anc_z, ay)
    import_glb(os.path.join(LM_DIR, "kassel_calden_airport_ksf.glb"))

    # A320 world (-482, -18348), heading 84 deg -> local org & basis
    a320_z = sample_tgs(g1, -482.0, -18348.0) - ay + 0.24
    a_org = Vector((-482.0 - anc_x, -(-18348.0 - anc_z), a320_z))
    rad = math.radians(84.0)
    fwd = Vector((math.cos(rad), math.sin(rad), 0.0))
    rt = Vector((fwd.y, -fwd.x, 0.0))
    up = Vector((0.0, 0.0, 1.0))

    # SHOT 1: Dramatic 3/4 Front-Left (Port) Hero Closeup of Sundair A320, CFM56, Airstairs & Schopf Tug!
    cam1 = a_org + fwd * 30.0 + rt * (-21.5) + up * 5.8
    tgt1 = a_org + fwd * 4.5 + rt * (-1.5) + up * 3.8
    render_cam(cam1, tgt1, os.path.join(PREV_DIR, "01_ksf_airbus_a320_sundair_hero.png"), w=2560, h=1440, lens=38.0)

    # SHOT 2: Wide Apron View: Sundair A320 + Citation XLS+ BizJet + 119 m Terminal + 32 m DFS Tower!
    cam2 = Vector((-428.0 - anc_x, -(-18426.0 - anc_z), sample_tgs(g1, -428.0, -18426.0) - ay + 15.5))
    tgt2 = Vector((-524.0 - anc_x, -(-18312.0 - anc_z), sample_tgs(g1, -524.0, -18312.0) - ay + 7.5))
    render_cam(cam2, tgt2, os.path.join(PREV_DIR, "02_ksf_apron_a320_bizjet_tower.png"), w=2560, h=1440, lens=30.0)

    # ==================================================================
    # 3 & 4. MS FULDA KASSEL 52 m CARGO BARGE HERO & CLOSEUPS
    # ==================================================================
    clear_scene()
    setup_daylight_eevee(24)
    add_water_plane(0.0, 260.0, (0.06, 0.16, 0.20))
    import_glb(os.path.join(LM_DIR, "kassel_barge_ms_fulda.glb"))

    # SHOT 3: Dramatic 3/4 Bow-Starboard Hero Shot of entire 52 m MS FULDA barge!
    render_cam((35.5, -24.5, 11.2), (-2.0, 0.0, 3.0),
               os.path.join(PREV_DIR, "03_barge_ms_fulda_hero.png"), w=2560, h=1440, lens=36.0)

    # SHOT 4: 2-Panel QHD Closeup (Left: Aft Wheelhouse/Helm/Lifebuoys/Dinghy | Right: Containers/Hatches/Bow)
    p4l = os.path.join(PREV_DIR, "_tmp_04l.png")
    p4r = os.path.join(PREV_DIR, "_tmp_04r.png")
    render_cam((-8.5, -13.5, 7.6), (-18.2, 0.0, 4.4), p4l, w=1280, h=1440, lens=34.0)
    render_cam((26.5, -16.5, 7.8), (4.5, 0.0, 2.4), p4r, w=1280, h=1440, lens=34.0)

    # ==================================================================
    # 5. BONUS HERO CRAFT SHOWCASE (WESERFAEHRE + MS HESSEN + CHRISTOPH 7 H135!)
    # ==================================================================
    p5a = os.path.join(PREV_DIR, "_tmp_05a.png")
    p5b = os.path.join(PREV_DIR, "_tmp_05b.png")
    p5c = os.path.join(PREV_DIR, "_tmp_05c.png")
    p5d = os.path.join(PREV_DIR, "_tmp_05d.png")

    # 5A: Weserfaehre Veckerhagen-Hemeln
    clear_scene(); setup_daylight_eevee(20)
    add_water_plane(0.0, 200.0, (0.06, 0.17, 0.22))
    import_glb(os.path.join(LM_DIR, "reinhardshagen_weser_ferry_boat.glb"))
    render_cam((21.0, -17.5, 8.8), (0.0, -1.0, 2.6), p5a, w=1280, h=720, lens=34.0)

    # 5B: MS Hessen Fulda Excursion Ship
    clear_scene(); setup_daylight_eevee(20)
    add_water_plane(0.0, 200.0, (0.06, 0.16, 0.21))
    import_glb(os.path.join(LM_DIR, "kassel_fulda_excursion_ship.glb"))
    render_cam((19.5, -14.8, 7.2), (0.0, 0.0, 2.5), p5b, w=1280, h=720, lens=34.0)

    # 5C & 5D: Christoph 7 (D-HZSI) Airbus H135 Front-Starboard & Rear-Fenestron Closeups
    clear_scene(); setup_daylight_eevee(24)
    add_helipad_pad(0.0, 12.0)
    import_glb(os.path.join(LM_DIR, "kassel_christoph7_h135.glb"))
    render_cam((8.2, -6.4, 3.4), (-0.8, 0.0, 1.8), p5c, w=1280, h=720, lens=38.0)
    render_cam((-9.8, -5.2, 3.6), (-3.0, 0.0, 2.0), p5d, w=1280, h=720, lens=38.0)

    stitch_via_python3([
        {
            "out": os.path.join(PREV_DIR, "04_barge_ms_fulda_wheelhouse_closeup.png"),
            "size": [2560, 1440],
            "panels": [
                {"src": p4l, "pos": [0, 0], "label": "MS FULDA  |  Wheelhouse, Helm, Lifebuoys, Exhaust Stacks & Davit"},
                {"src": p4r, "pos": [1280, 0], "label": "MS FULDA  |  Flared Bow, ISO Containers, Sliding Hatches & Bulk Gravel"},
            ],
        },
        {
            "out": os.path.join(PREV_DIR, "05_weser_ferry_and_christoph7.png"),
            "size": [2560, 1440],
            "panels": [
                {"src": p5a, "pos": [0, 0], "label": "Weserfaehre Veckerhagen-Hemeln  (29 m Cable Car Ferry)"},
                {"src": p5b, "pos": [1280, 0], "label": "MS Hessen  (26 m Fulda-Schifffahrt Excursion Vessel)"},
                {"src": p5c, "pos": [0, 720], "label": "Christoph 7  (D-HZSI  |  Airbus H135 Zivilschutz - Cockpit, Hoist & 4-Blade Rotor)"},
                {"src": p5d, "pos": [1280, 720], "label": "Christoph 7  (D-HZSI  |  Shrouded 10-Blade Fenestron Tail Rotor & Exhaust)"},
            ],
        },
    ])
    print("=== ALL 5 QHD World Hero Craft Previews rendered successfully! ===")


if __name__ == "__main__":
    render_all()
