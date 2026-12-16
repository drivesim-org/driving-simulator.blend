#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz29_qa.py -- Daylight driver eye-level (H=1.75 m) QA renderer for MZ-29
(bz_mz29_altenbauna_east). Imports exported compacted GLB, live FSB
road/terrain context (dark charcoal asphalt, muted grey sidewalks/kerbs),
adjacent existing landmarks in context, and native mz29_tree_* LOD1 proxies,
then renders 2 crisp 1280x800 JPEGs.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_29/render_mz29_qa.py
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz29"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz29_altenbauna_east.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz29_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [(401, 398), (402, 398), (401, 399), (402, 399)]
AX, AZ = 1174.2, -499.8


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
        base_color_factor=(0.28, 0.29, 0.31, 1.0), roughness=0.80, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    m_path = make_solid_mat("QA_SidewalkFSB", (0.47, 0.46, 0.44), 0.86, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.42, 0.55, 0.30, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    m_kerb = make_solid_mat("QA_KerbFSB", (0.55, 0.53, 0.50), 0.82, 0.18)
    mats = [m_asph, m_path, m_grass, m_kerb]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 1100.0, 1265.0, -580.0, -420.0
    nx, nz = 56, 54
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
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
            if m not in (0, 2, 7, 8, 9, 12):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            if m == 0:
                mi, zo = 0, 0.0
            elif m == 9:
                mi, zo = 2, -0.01
            elif m in (7, 8, 12):
                mi, zo = 3, -0.01
            else:
                mi, zo = 1, -0.02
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

    mesh = bpy.data.meshes.new("MZ29_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ29_QA_FSB", mesh))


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
            bpl.eevee.taa_render_samples = 16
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
    bpl.view_settings.exposure = -0.30

    world = bpy.data.worlds.new("MZ29DayWorld")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.80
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
        sky.sun_elevation = math.radians(36.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(220.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ29_Sun", type="SUN")
    sun_d.energy = 5.0
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ29_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0); azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import exported compacted MZ-29 GLB
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 2) FSB road/terrain context
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(1090.0, 1270.0, -590.0, -410.0))
    build_context(ts_ctx, ay)

    # 3) Adjacent existing landmarks in context (simple root placement, light)
    for ctx_glb, anc_x, anc_z in (
        ("bz_z4_nordhoff_scirocco.glb", 1135.0, -370.0),
        ("bz_z4_altenritter_altenbauna.glb", 980.0, -640.0),
    ):
        cpath = os.path.join(LANDMARKS_GLB_DIR, "landmarks", ctx_glb)
        if not os.path.exists(cpath):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=cpath)
        except Exception as e:
            print(f"[QA] skip {ctx_glb}: {e}")
            continue
        gy = float(ts_ctx.hgt_at(anc_x, anc_z))
        for o in bpy.data.objects:
            if o not in before and o.parent is None:
                o.location = Vector((anc_x - AX, -(anc_z - AZ), gy - ay))

    # 4) Native mz29_tree_* LOD1 proxies
    for te in man.get("tree_instances", []):
        tpath = os.path.join(LANDMARKS_GLB_DIR, te["glb"])
        if not os.path.exists(tpath):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=tpath)
        except Exception:
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        tx, tz = float(te["x"]), float(te["z"])
        ty = ts_ctx.hgt_at(tx, tz)
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat_t @ o.matrix_world

    cam_d = bpy.data.cameras.new("MZ29_QA_Cam")
    cam_d.lens = 24.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ29_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ29_Fill", type="SUN")
    fill_d.energy = 1.5
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ29_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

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
        print(f"[QA] Rendered {out_jpg}")

    def eye(wx, wz):
        return float(ts_ctx.hgt_at(wx, wz)) + 1.75

    # View 1: Bingeweg driver eye-level looking north along new west kerb/footpath + east houses
    render_view(
        os.path.join(OUT_DIR, "qa_mz29_view1_bingeweg_driver.jpg"),
        cam_pos_w=(1227.0, eye(1227.0, -543.0), -543.0),
        cam_tgt_w=(1215.0, float(ts_ctx.hgt_at(1215.0, -500.0)) + 3.2, -500.0),
        lens=23.0,
    )
    # View 2: West core lane driver eye-level looking west across houses W1-W6 + walls/hedges/trees
    render_view(
        os.path.join(OUT_DIR, "qa_mz29_view2_west_lanes_driver.jpg"),
        cam_pos_w=(1147.2, eye(1147.2, -521.0), -521.0),
        cam_tgt_w=(1129.0, float(ts_ctx.hgt_at(1129.0, -516.0)) + 3.8, -516.0),
        lens=22.0,
    )


if __name__ == "__main__":
    main()
