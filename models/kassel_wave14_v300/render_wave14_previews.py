# -*- coding: utf-8 -*-
"""
2560x1440 QHD EEVEE verification renderer for Wave 14:
  1. 01_kassel_waldau_kirche_fachwerk_sv.png   (Ev. Kirche Waldau quarry-stone Wehrturm +
                                                red-clay pyramid spire, gold/navy clock,
                                                authentic black-timber Hessian Fachwerk village!)
  2. 02_lohfelden_rathaus_buergerhaus_sv.png   (Rathaus Lohfelden + Buergerhaus + cobblestone
                                                Rathausplatz fountain + civic flags + Kirche Crumbach!)
  3. 03_harleshausen_erloeserkirche_sv.png     (Ev. Erloeserkirche Harleshausen cream-stucco &
                                                sandstone-quoin tower, 44m dark-slate spire w/
                                                Roman clocks, twin rose-window gables & Fachwerk!)
  4. 04_wave14_suburbs_aerial.png              (Sweeping oblique aerial of Lohfelden Town Center
                                                looking west across Autohof Lohfeldener Ruessel!)

Strictly English/German identifiers and comments (ZERO Cyrillic).
"""

import os
import sys
import json
import math
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_LANDMARKS = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wave14_terrain_grids.json")
ROADS_JSON = os.path.join(SCRIPT_DIR, "wave14_roads.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_wave14_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from wave14_common import ANCHORS, terrain_h

with open(TERRAIN_JSON, "r") as _f:
    _TGRIDS = json.load(_f)
with open(ROADS_JSON, "r") as _f:
    _ROADS = json.load(_f)


def setup_scene(res_x=2560, res_y=1440):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "shadow_pool_size"):
        scene.eevee.shadow_pool_size = "1024"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = -0.05

    world = bpy.data.worlds.new("Wave14Sky")
    scene.world = world
    wn, wl = world.node_tree.nodes, world.node_tree.links
    wn.clear()
    out = wn.new("ShaderNodeOutputWorld")
    bg = wn.new("ShaderNodeBackground")
    tc = wn.new("ShaderNodeTexCoord")
    sep = wn.new("ShaderNodeSeparateXYZ")
    ramp = wn.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.80, 0.88, 0.97, 1.0)
    e0 = ramp.color_ramp.elements.new(0.08); e0.color = (0.56, 0.76, 0.95, 1.0)
    e1 = ramp.color_ramp.elements.new(0.28); e1.color = (0.20, 0.46, 0.86, 1.0)
    ramp.color_ramp.elements[-1].position = 0.80; ramp.color_ramp.elements[-1].color = (0.07, 0.24, 0.66, 1.0)
    bg.inputs["Strength"].default_value = 1.25
    wl.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wl.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wl.new(ramp.outputs["Color"], bg.inputs["Color"])
    wl.new(bg.outputs["Background"], out.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 4.7
    sun.color = (1.0, 0.95, 0.87)
    sun.angle = math.radians(1.5)
    if hasattr(sun, "shadow_maximum_resolution"):
        sun.shadow_maximum_resolution = 0.08
    so = bpy.data.objects.new("Sun", sun)
    so.rotation_euler = (math.radians(46), 0.0, math.radians(-140))
    scene.collection.objects.link(so)

    fill = bpy.data.lights.new("SkyFill", "SUN")
    fill.energy = 1.25
    fill.color = (0.76, 0.86, 1.0)
    fill.angle = math.radians(12.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("SkyFill", fill)
    fo.rotation_euler = (math.radians(52), 0.0, math.radians(40))
    scene.collection.objects.link(fo)
    return scene


def render_shot(fname, zone_key, org_x, org_z, eye_wxz, eye_h, tgt_wxz, tgt_h, lens, glbs):
    scene = setup_scene(2560, 1440)
    org_y = terrain_h(org_x, org_z, zone_key)

    def w2s(wx, wz, wy):
        return Vector((wx - org_x, -(wz - org_z), wy - org_y))

    tg = _TGRIDS[zone_key]
    step = 10.0
    x0, z0 = tg["x0"], tg["z0"]
    x1, z1 = x0 + (tg["nx"] - 1) * tg["step"], z0 + (tg["nz"] - 1) * tg["step"]
    xs = [x0 + i * step for i in range(int((x1 - x0) / step) + 1)]
    zs = [z0 + j * step for j in range(int((z1 - z0) / step) + 1)]

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    vg = {}
    for ji, wz in enumerate(zs):
        for ii, wx in enumerate(xs):
            vg[(ii, ji)] = bm.verts.new(w2s(wx, wz, terrain_h(wx, wz, zone_key) - 0.05))
    for ji in range(len(zs) - 1):
        for ii in range(len(xs) - 1):
            f = bm.faces.new((vg[(ii, ji + 1)], vg[(ii + 1, ji + 1)], vg[(ii + 1, ji)], vg[(ii, ji)]))
            for lp in f.loops:
                lp[uv_l].uv = (lp.vert.co.x / 20.0, lp.vert.co.y / 20.0)
    mesh = bpy.data.meshes.new(f"Terrain_{zone_key}")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mat_g = bpy.data.materials.new(f"Grass_{zone_key}")
    mn, ml = mat_g.node_tree.nodes, mat_g.node_tree.links
    mn["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    t = mn.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "w14_grass.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], mn["Principled BSDF"].inputs["Base Color"])
    mesh.materials.append(mat_g)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(f"Terrain_{zone_key}", mesh))

    # Road asphalt overlay
    bm_r = bmesh.new()
    for rd in _ROADS.get(zone_key, []):
        pts = rd["pts"]
        if len(pts) < 2:
            continue
        hw = max(2.6, rd.get("w", 5.5) * 0.54)
        for k in range(len(pts) - 1):
            x0r, _, z0r = pts[k]
            x1r, _, z1r = pts[k + 1]
            dx, dz = x1r - x0r, z1r - z0r
            dl = math.hypot(dx, dz)
            if dl < 0.5 or dl > 95.0:
                continue
            nxr, nzr = -dz / dl * hw, dx / dl * hw
            g0, g1 = terrain_h(x0r, z0r, zone_key) + 0.08, terrain_h(x1r, z1r, zone_key) + 0.08
            try:
                bm_r.faces.new((
                    bm_r.verts.new(w2s(x0r - nxr, z0r - nzr, g0)),
                    bm_r.verts.new(w2s(x1r - nxr, z1r - nzr, g1)),
                    bm_r.verts.new(w2s(x1r + nxr, z1r + nzr, g1)),
                    bm_r.verts.new(w2s(x0r + nxr, z0r + nzr, g0)),
                ))
            except ValueError:
                pass
    rm = bpy.data.meshes.new(f"Roads_{zone_key}")
    bm_r.to_mesh(rm)
    bm_r.free()
    mat_r = bpy.data.materials.new(f"Asphalt_{zone_key}")
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.16, 1.0)
    mat_r.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.86
    rm.materials.append(mat_r)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(f"Roads_{zone_key}", rm))

    for stem, (ax, az) in glbs:
        glb_p = os.path.join(GAME_LANDMARKS, f"{stem}.glb")
        if not os.path.exists(glb_p):
            continue
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_p)
        roots = [o for o in bpy.context.scene.objects if o not in before and o.parent is None]
        holder = bpy.data.objects.new(f"Anchor_{stem}", None)
        bpy.context.scene.collection.objects.link(holder)
        for r in roots:
            r.parent = holder
        ay = terrain_h(ax, az, zone_key)
        holder.location = w2s(ax, az, ay)
        print(f"[LOAD] Placed {stem}.glb at ({ax:.1f}, {ay:.2f}, {az:.1f})")

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    p_eye = w2s(ex, ez, terrain_h(ex, ez, zone_key) + eye_h)
    p_tgt = w2s(tx, tz, terrain_h(tx, tz, zone_key) + tgt_h)
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 7000.0

    out_p = os.path.join(PREVIEW_DIR, fname)
    scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"[QHD-RENDER] Saved {out_p}")


def main():
    only_prefixes = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_prefixes = tuple(a.split("=", 1)[1].split(","))

    jobs = [
        # 1. Kassel-Waldau Historic Village Street/Oblique View (Bergshaeuser Strasse looking NE straight at
        #    Ev. Kirche Waldau Wehrturm + red-clay pyramid roof, gold/navy clock & Fachwerk village!)
        ("01_kassel_waldau_kirche_fachwerk_sv.png", "waldau", 7800.0, -4185.0,
         (7748.0, -4168.0), 16.0, (7804.0, -4206.0), 12.0, 24.0,
         [("kassel_waldau_historic_village", ANCHORS["kassel_waldau_historic_village"])]),

        # 2. Lohfelden Town Center Hero View (wide-open Rathausplatz corner u=+14,v=+30 looking WSW across
        #    octagonal stone fountain, civic flags, Rathaus Lohfelden glazed atrium, Buergerhaus & Kirche Crumbach!)
        ("02_lohfelden_rathaus_buergerhaus_sv.png", "lohfelden", 9840.0, -2715.0,
         (9872.0, -2732.0), 9.5, (9822.0, -2736.0), 8.0, 18.0,
         [("lohfelden_town_center", ANCHORS["lohfelden_town_center"])]),

        # 3. Kassel-Harleshausen Erloeserkirche Hero View (from Harleshaeuser Strasse looking WNW straight at
        #    44m dark-slate needle spire w/ white Roman clocks, sandstone quoins, twin rose-window gables & Fachwerk!)
        ("03_harleshausen_erloeserkirche_sv.png", "harleshausen", 2815.0, -8895.0,
         (2756.0, -8912.0), 14.0, (2692.0, -8940.0), 16.0, 22.0,
         [("kassel_harleshausen_erloeserkirche", ANCHORS["kassel_harleshausen_erloeserkirche"])]),

        # 4. Sweeping Wave 14 Suburb Aerial Overview (Lohfelden Town Center Rathaus + Kirche Crumbach + Hauptstr.!)
        ("04_wave14_suburbs_aerial.png", "lohfelden", 9840.0, -2715.0,
         (9995.0, -2560.0), 135.0, (9835.0, -2725.0), 10.0, 26.0,
         [("lohfelden_town_center", ANCHORS["lohfelden_town_center"])]),
    ]

    for job in jobs:
        if only_prefixes and not job[0].startswith(only_prefixes):
            continue
        render_shot(*job)


if __name__ == "__main__":
    main()
