# -*- coding: utf-8 -*-
"""
2560x1440 QHD EEVEE verification renderer for Wave 12:
  1. 01_fuldatalbruecke_a44_valley_hero.png      (Valley oblique showing 755m A 44 Warren truss,
                                                  6 x 55m concrete piers, Fulda River, A 44 gantry
                                                  & Fuldabrueck-Bergshausen village!)
  2. 02_lohfeldener_ruessel_autohof_a7_sv.png    (Autohof Lohfeldener Ruessel hero: crimson sawtooth
                                                  solar-roof building, 36m Autobahn pylon totem,
                                                  high-clearance fuel canopies, Drive-In & A 7 gantry!)
  3. 03_wehlheiden_goethestern_boulevard_sv.png  (Goethestern / Friedrich-Ebert-Strasse boulevard
                                                  looking toward Adventskirche sandstone tower &
                                                  diamond-lattice nave, Gruenderzeit blocks & KVG tracks!)
  4. 04_autobahn_wave12_aerial_overview.png      (Sweeping high aerial showing A 44 Fuldatalbruecke
                                                  connecting straight across the Fulda Valley to
                                                  A 7 / A 49 Autohof Lohfeldener Ruessel!)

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
TERRAIN_JSON = os.path.join(SCRIPT_DIR, "wave12_terrain_grids.json")
ROADS_JSON = os.path.join(SCRIPT_DIR, "wave12_roads_rails.json")
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
PREVIEW_DIR = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/kassel_autobahn_wave12_preview"
os.makedirs(PREVIEW_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
from wave12_common import ANCHORS, terrain_h

with open(TERRAIN_JSON, "r") as _f:
    _TGRIDS = json.load(_f)
with open(ROADS_JSON, "r") as _f:
    _RR = json.load(_f)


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

    world = bpy.data.worlds.new("Wave12Sky")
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
    so.rotation_euler = (math.radians(46), 0.0, math.radians(-142))
    scene.collection.objects.link(so)

    fill = bpy.data.lights.new("SkyFill", "SUN")
    fill.energy = 1.25
    fill.color = (0.76, 0.86, 1.0)
    fill.angle = math.radians(12.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("SkyFill", fill)
    fo.rotation_euler = (math.radians(52), 0.0, math.radians(38))
    scene.collection.objects.link(fo)
    return scene


def build_zone_underlay(zone_key, org_x, org_z, org_y, extra_neighbors=None, add_fulda_water=False):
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
    t.image = bpy.data.images.load(os.path.join(TEX_DIR, "w12_grass.jpg"), check_existing=True)
    ml.new(t.outputs["Color"], mn["Principled BSDF"].inputs["Base Color"])
    mesh.materials.append(mat_g)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(f"Terrain_{zone_key}", mesh))

    # Optional Fulda River water plane at exact riverbed surface y = 139.55 m!
    if add_fulda_water:
        bm_w = bmesh.new()
        wy_r = 139.55
        bm_w.faces.new((
            bm_w.verts.new(w2s(6500.0, -1300.0, wy_r)),
            bm_w.verts.new(w2s(7150.0, -1300.0, wy_r)),
            bm_w.verts.new(w2s(7150.0,  -650.0, wy_r)),
            bm_w.verts.new(w2s(6500.0,  -650.0, wy_r)),
        ))
        wm = bpy.data.meshes.new("FuldaRiverWater")
        bm_w.to_mesh(wm)
        bm_w.free()
        mat_w = bpy.data.materials.new("FuldaWaterMat")
        bsdf = mat_w.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.09, 0.25, 0.30, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.14
        wm.materials.append(mat_w)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("FuldaRiverWater", wm))

    # Render roads (using EXACT road node y elevations so A 44 bridge deck floats cleanly on top of our truss!)
    bm_r = bmesh.new()
    for rd in _RR.get("roads", {}).get(zone_key, []):
        pts = rd["pts"]
        if len(pts) < 2:
            continue
        hw = max(2.8, rd.get("w", 6.0) * 0.56)
        for k in range(len(pts) - 1):
            x0r, y0r, z0r = pts[k]
            x1r, y1r, z1r = pts[k + 1]
            dx, dz = x1r - x0r, z1r - z0r
            dl = math.hypot(dx, dz)
            if dl < 0.5:
                continue
            # Subdivide long Autobahn bridge edges into 25 m segments so terrain/deck alignment is exact
            n_sub = max(1, int(math.ceil(dl / 25.0)))
            nxr, nzr = -dz / dl * hw, dx / dl * hw
            for s in range(n_sub):
                ta, tb = s / n_sub, (s + 1) / n_sub
                xa, ya, za = x0r + ta * dx, y0r + ta * (y1r - y0r), z0r + ta * dz
                xb, yb, zb = x0r + tb * dx, y0r + tb * (y1r - y0r), z0r + tb * dz
                ga = max(ya, terrain_h(xa, za, zone_key)) + 0.10
                gb = max(yb, terrain_h(xb, zb, zone_key)) + 0.10
                try:
                    bm_r.faces.new((
                        bm_r.verts.new(w2s(xa - nxr, za - nzr, ga)),
                        bm_r.verts.new(w2s(xb - nxr, zb - nzr, gb)),
                        bm_r.verts.new(w2s(xb + nxr, zb + nzr, gb)),
                        bm_r.verts.new(w2s(xa + nxr, za + nzr, ga)),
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

    # Load GLBs into scene
    for stem, (ax, az), z_ref in (extra_neighbors or []):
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
        ay = terrain_h(ax, az, z_ref)
        holder.location = w2s(ax, az, ay)
        print(f"[LOAD] Placed {stem}.glb at ({ax:.1f}, {ay:.2f}, {az:.1f})")


def render_shot(fname, zone_key, org_x, org_z, eye_wxz, eye_h, tgt_wxz, tgt_h, lens, glbs, add_water=False):
    scene = setup_scene(2560, 1440)
    org_y = terrain_h(org_x, org_z, zone_key)
    build_zone_underlay(zone_key, org_x, org_z, org_y, glbs, add_fulda_water=add_water)

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    ex, ez = eye_wxz
    tx, tz = tgt_wxz
    p_eye = Vector((ex - org_x, -(ez - org_z), terrain_h(ex, ez, zone_key) + eye_h - org_y))
    p_tgt = Vector((tx - org_x, -(tz - org_z), terrain_h(tx, tz, zone_key) + tgt_h - org_y))
    cam_obj.location = p_eye
    cam_obj.rotation_euler = (p_tgt - p_eye).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.5
    cam_obj.data.clip_end = 9000.0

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
        # 1. A 44 Fuldatalbruecke Bergshausen Valley Hero (from south Fulda riverside looking NNE across the Fulda
        #    River up at the 55m concrete piers, 755m steel Warren truss, A 44 gantry & Bergshausen village + church!)
        ("01_fuldatalbruecke_a44_valley_hero.png", "fuldatalbruecke", 6800.0, -870.0,
         (6665.0, -675.0), 16.0, (6810.0, -885.0), 34.0, 26.0,
         [("kassel_fuldatalbruecke_a44", ANCHORS["kassel_fuldatalbruecke_a44"], "fuldatalbruecke")], True),

        # 2. Autohof Lohfeldener Ruessel (A 7 / A 49) Hero View (from SW entry loop looking ENE across the Drive-In
        #    pavilion, crimson sawtooth solar-roof Autohof, towering 36m illuminated Autobahn pylon totem & fuel canopies!)
        ("02_lohfeldener_ruessel_autohof_a7_sv.png", "lohfeldener_ruessel", 8740.0, -2215.0,
         (8590.0, -2115.0), 22.0, (8740.0, -2215.0), 11.0, 24.0,
         [("kassel_lohfeldener_ruessel_a7", ANCHORS["kassel_lohfeldener_ruessel_a7"], "lohfeldener_ruessel")], False),

        # 3. Kassel-Wehlheiden / Goethestern & Adventskirche Street View (from Goethestrasse open plaza
        #    looking WNW directly at Adventskirche sandstone tower + diamond-lattice Betonglas nave,
        #    cobblestone KVG Tram 4/8 tracks & shelters, Goethestern trees & ornate Gruenderzeit blocks!)
        ("03_wehlheiden_goethestern_boulevard_sv.png", "goethestern", 4955.0, -6965.0,
         (5052.0, -6908.0), 8.5, (4976.0, -6884.0), 13.5, 20.0,
         [("kassel_wehlheiden_goethestern", ANCHORS["kassel_wehlheiden_goethestern"], "goethestern")], False),

        # 4. Sweeping Autobahn Wave 12 High Oblique Overview (Autohof Lohfeldener Ruessel + A 7 gantry + Logistics
        #    complex & Fuldatalbruecke valley horizon!)
        ("04_autobahn_wave12_aerial_overview.png", "lohfeldener_ruessel", 8740.0, -2215.0,
         (8420.0, -1930.0), 155.0, (8765.0, -2225.0), 10.0, 25.0,
         [("kassel_lohfeldener_ruessel_a7", ANCHORS["kassel_lohfeldener_ruessel_a7"], "lohfeldener_ruessel"),
          ("kassel_fuldatalbruecke_a44", ANCHORS["kassel_fuldatalbruecke_a44"], "fuldatalbruecke")], False),
    ]

    for job in jobs:
        if only_prefixes and not job[0].startswith(only_prefixes):
            continue
        render_shot(*job)


if __name__ == "__main__":
    main()
