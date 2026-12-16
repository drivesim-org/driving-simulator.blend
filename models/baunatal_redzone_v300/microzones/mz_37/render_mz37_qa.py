#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz37_qa.py -- Driver eye-level daylight QA renderer for MZ-37
(bz_mz37_max_kolbe_detail, Maximilian-Kolbe-Str. South & East Corridor).
Renders 2 driver eye-level (H=1.75 m) daylight QA views (1280x800 JPEG) with
textured dark charcoal FSB asphalt, FSB sidewalks/grass terrain, adjacent
landmarks.json GLBs in context (zob_sector_east_towers, baunatal_maximilian_kolbe_south),
muted warm-grey pavers, smooth 12-14 cm granite kerbs, detailed Baunatal
buildings with balconies/hedges/lamps/signs, and native mz37_tree_* LOD1 proxies.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_37/render_mz37_qa.py
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np
for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz37"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz37_max_kolbe_detail.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz37_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [(401, 399), (401, 400), (402, 399), (402, 400)]
AX, AZ = 1004.6, 84.4


def make_solid_mat(name, rgb, rough=0.84, spec=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    return m


def build_context(fsb, ay):
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.15, 0.155, 0.17, 1.0), roughness=0.82, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    m_path = make_solid_mat("QA_SidewalkFSB", (0.44, 0.42, 0.39), 0.88, 0.14)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.30, 0.42, 0.21, 1.0), roughness=0.94, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_path, m_grass]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 930.0, 1118.0, -14.0, 166.0
    nx, nz = 76, 72
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.10)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x / 5.0, v.y / 5.0)

    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats_g[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = 0 if m == 0 else 1
            zo = 0.0 if m == 0 else -0.02
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                ))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("MZ37_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ37_QA_FSB", mesh))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ay = float(man["anchor_y"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpl = bpy.context.scene
    engines = [i.identifier for i in bpl.render.bl_rna.properties["engine"].enum_items]
    bpl.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(bpl, "eevee"):
        if hasattr(bpl.eevee, "taa_render_samples"):
            bpl.eevee.taa_render_samples = 32
        if hasattr(bpl.eevee, "use_shadows"):
            bpl.eevee.use_shadows = True
        if hasattr(bpl.eevee, "use_gtao"):
            bpl.eevee.use_gtao = True
    bpl.render.resolution_x = 1280
    bpl.render.resolution_y = 800
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 92
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("MZ37DayWorld")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.75
    sky = wnt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("NISHITA", "SINGLE_SCATTERING", "PREETHAM"):
            if cand in enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(38.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(225.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ37_Sun", type="SUN")
    sun_d.energy = 4.0
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ37_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(225.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import exported compacted MZ-37 GLB
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 2) FSB road/terrain context with textured dark charcoal asphalt & warm-grey sidewalks
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(930.0, 1118.0, -14.0, 166.0))
    build_context(ts_ctx, ay)

    # 3) Adjacent real neighborhood landmark GLBs from landmarks.json at exact groundAnchor positions
    lm_path = os.path.join(LANDMARKS_GLB_DIR, "landmarks.json")
    lm = {}
    if os.path.exists(lm_path):
        with open(lm_path, "r", encoding="utf-8") as f:
            lm = json.load(f)
    by_id = {str(e.get("id", "")): e for e in lm.get("buildings", [])}
    ctx_ids = ["zob_sector_east_towers", "baunatal_maximilian_kolbe_south"]
    loaded = []
    for lid in ctx_ids:
        ent = by_id.get(lid)
        if not ent:
            continue
        rel = str(ent.get("glb", ""))
        cpath = os.path.join(LANDMARKS_GLB_DIR, rel)
        if not os.path.exists(cpath):
            cpath = os.path.join(LANDMARKS_GLB_DIR, "landmarks", os.path.basename(rel))
        if not os.path.exists(cpath):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=cpath)
        except Exception as ex:
            print(f"[QA] WARN import fail {lid}: {ex}", flush=True)
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        ax_c, az_c = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
        ga = ent.get("groundAnchor", True)
        if isinstance(ga, (list, tuple)) and len(ga) >= 2:
            gax, gaz = float(ga[0]), float(ga[1])
        else:
            gax, gaz = ax_c, az_c
        gy = float(ts_ctx.hgt_at(gax, gaz)) + float(ent.get("yOffset", 0.0))
        loc = Vector((ax_c - AX, -(az_c - AZ), gy - ay))
        yaw_rad = math.radians(float(ent.get("yawDeg", 0.0)))
        sc_c = float(ent.get("scale", 1.0))
        mat_c = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw_rad), "XYZ").to_matrix().to_4x4() @ Matrix.Scale(sc_c, 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat_c @ o.matrix_world
        loaded.append(lid)
        print(f"[QA] Context GLB imported: {lid}", flush=True)

    # 4) Native tree LOD1 proxies: mz37_tree_* plus adjacent landmark trees in view
    tree_specs = list(man.get("tree_instances", []))
    for ent in lm.get("buildings", []):
        eid = str(ent.get("id", ""))
        glb = str(ent.get("glb", ""))
        if "tree_" not in glb or eid.startswith("mz37_tree_"):
            continue
        tx, tz = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
        if 936.0 <= tx <= 1112.0 and -8.0 <= tz <= 160.0:
            tree_specs.append(ent)
    cache = {}
    n_trees = 0
    for te in tree_specs:
        tg = str(te.get("glb", ""))
        tpath = os.path.join(LANDMARKS_GLB_DIR, tg)
        if not os.path.exists(tpath):
            tpath = os.path.join(LANDMARKS_GLB_DIR, "landmarks", os.path.basename(tg))
        if not os.path.exists(tpath):
            continue
        tx, tz = float(te["x"]), float(te["z"])
        ty = float(ts_ctx.hgt_at(tx, tz)) + float(te.get("yOffset", 0.0))
        loc = Vector((tx - AX, -(tz - AZ), ty - ay))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        if tpath not in cache:
            before = set(bpy.data.objects)
            try:
                bpy.ops.import_scene.gltf(filepath=tpath)
            except Exception:
                cache[tpath] = []
                continue
            tmpl = [o for o in bpy.data.objects if o not in before]
            root = tmpl[0] if tmpl else None
            if root is not None:
                inv_root = root.matrix_world.inverted()
                cache[tpath] = [(o, inv_root @ o.matrix_world) for o in tmpl]
            else:
                cache[tpath] = []
        tmpl = cache.get(tpath, [])
        if not tmpl:
            continue
        id_map = {}
        for o, local_m in tmpl:
            c = o.copy()
            c.data = o.data
            bpy.context.collection.objects.link(c)
            id_map[o] = c
        for o, local_m in tmpl:
            c = id_map[o]
            if o.parent is not None and o.parent in id_map:
                c.parent = id_map[o.parent]
                c.matrix_local = o.matrix_local.copy()
            else:
                c.matrix_world = mat_t @ local_m
        n_trees += 1
    print(f"[QA] Context GLBs: {loaded} | tree proxies: {n_trees}", flush=True)

    # 5) Camera & soft fill light
    cam_d = bpy.data.cameras.new("MZ37_QA_Cam")
    cam_d.lens = 24.0
    cam_d.clip_start = 0.18
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ37_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ37_Fill", type="SUN")
    fill_d.energy = 0.9
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ37_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def road_y(wx, wz):
        return float(ts_ctx.road_y_near(wx, wz, 8.0))

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens=24.0):
        cam_d.lens = lens
        c_pos = Vector((cam_pos_w[0] - AX, -(cam_pos_w[2] - AZ), cam_pos_w[1] - ay))
        c_tgt = Vector((cam_tgt_w[0] - AX, -(cam_tgt_w[2] - AZ), cam_tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        im = Image.open(out_jpg).convert("RGB")
        arr = np.asarray(im, dtype=np.float32)
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        print(f"[QA] Rendered {out_jpg} mean_luma={luma.mean():.1f} std={luma.std():.1f} black_frac={(luma<6).mean():.3f}", flush=True)

    # View 1 (driver eye-level H=1.75m): Maximilian-Kolbe-Str. looking south-southeast
    # down the main corridor toward J2 (1010.9, 76.9) and south road.
    c1x, c1z = 994.5, 12.0
    c1y = road_y(c1x, c1z) + 1.75
    t1 = (1019.0, road_y(1015.0, 85.0) + 2.2, 88.0)
    render_view(
        os.path.join(OUT_DIR, "qa_mz37_view1_south_corridor.jpg"),
        cam_pos_w=(c1x, c1y, c1z),
        cam_tgt_w=t1,
        lens=24.0,
    )

    # View 2 (driver eye-level H=1.75m): East Corridor looking north-northeast across
    # Galleria courtyard, warm-grey pavers, B01/B02/B03/B04 facades, balconies, hedges,
    # planters, bench, trees & context kolbe_south towers.
    c2x, c2z = 1032.5, 104.0
    c2y = road_y(c2x, c2z) + 1.75
    t2 = (1048.5, road_y(1047.0, 72.0) + 2.6, 68.0)
    render_view(
        os.path.join(OUT_DIR, "qa_mz37_view2_east_galleria.jpg"),
        cam_pos_w=(c2x, c2y, c2z),
        cam_tgt_w=t2,
        lens=24.0,
    )

    # View 3: Elevated overview of MZ-37 corridor & context buildings
    render_view(
        os.path.join(OUT_DIR, "qa_mz37_overview.jpg"),
        cam_pos_w=(950.0, ay + 58.0, -30.0),
        cam_tgt_w=(1040.0, ay + 2.0, 82.0),
        lens=20.0,
    )


if __name__ == "__main__":
    main()
