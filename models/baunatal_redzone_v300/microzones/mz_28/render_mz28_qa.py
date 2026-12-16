#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz28_qa.py -- Daylight eye-level QA renderer for MZ-28
(bz_mz28_altenbauna_fnorth, Altenbauna Far North Edge).
Imports the exported compacted GLB, dark charcoal FSB road / muted grey sidewalk
context, adjacent legacy landmarks, and native mz28_tree_* LOD1 proxies,
then renders 2 driver eye-level (H=1.75 m) street views (1280x800 JPEG).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_28/render_mz28_qa.py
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz28"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz28_altenbauna_fnorth.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz28_manifest.json")
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [(402, 398)]
AX, AZ = 1130.33, -685.17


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
    # 1) FSB context mesh: muted terrain + dark charcoal GM_ASPHALT + muted grey pavement
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_AsphaltCharcoal", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.255, 0.262, 0.278, 1.0), roughness=0.80, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    # Linear RGB values targeting muted German sidewalk/kerb/grass in AgX daylight.
    m_path = make_solid_mat("QA_SidewalkGrey", (0.235, 0.230, 0.218), 0.86, 0.16)
    m_kerb = make_solid_mat("QA_FsbKerbGrey", (0.265, 0.262, 0.255), 0.80, 0.18)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_GrassMuted", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.30, 0.38, 0.24, 1.0), roughness=0.92, normal_strength=0.50,
        max_dim=256,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_path, m_kerb, m_grass]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 1020.0, 1245.0, -750.0, -670.0
    nx, nz = 76, 55
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 3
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
            if m not in (0, 2, 7, 8, 9):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            if m == 0:
                mi = 0; zo = 0.0
            elif m in (2, 7):
                # GM_PAVING / GM_SIDEWALK: muted grey concrete paver
                mi = 1; zo = 0.008
            elif m == 8:
                # GM_KERB: concrete curb grey (never neon green)
                mi = 2; zo = 0.008
            else:
                # GM_VERGE: muted lawn/verge
                mi = 3; zo = -0.03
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

    mesh = bpy.data.meshes.new("MZ28_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ28_QA_FSB", mesh))


def import_legacy_context(fsb, ay):
    if not os.path.exists(LANDMARKS_JSON):
        return
    lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    for entry in lm.get("buildings", []):
        lid = entry.get("id", "")
        if lid == "bz_mz28_altenbauna_fnorth" or str(lid).startswith("mz28_tree_"):
            continue
        if lid not in ("baunatal_altenritter_north_courtyards", "bz_z4_altenritter_altenbauna"):
            continue
        glb_rel = entry.get("glb", "")
        tp = os.path.join(LANDMARKS_GLB_DIR, glb_rel)
        if not os.path.exists(tp):
            continue
        ex, ez = float(entry["x"]), float(entry["z"])
        ga = entry.get("groundAnchor", True)
        if isinstance(ga, list) and len(ga) >= 2:
            gy = float(fsb.hgt_at(float(ga[0]), float(ga[1])))
        else:
            gy = float(fsb.hgt_at(ex, ez))
        gy += float(entry.get("yOffset", 0.0))
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=tp)
        except Exception as e:
            print(f"[QA] Failed legacy import {lid}: {e}")
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        offset = Vector((ex - AX, -(ez - AZ), gy - ay))
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = Matrix.Translation(offset) @ o.matrix_world
        print(f"[QA] Imported legacy context {lid} at anchor=({ex:.1f},{ez:.1f}) gy={gy:.2f}")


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
    bpl.view_settings.exposure = -0.25

    # Sky & daylight sun
    world = bpy.data.worlds.new("MZ28DayWorld")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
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
        sky.sun_rotation = math.radians(215.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ28_Sun", type="SUN")
    sun_d.energy = 4.8
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ28_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0); azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import exported compacted GLB
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 2) FSB road/terrain context
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(1015.0, 1245.0, -755.0, -665.0))
    build_context(ts_ctx, ay)

    # 3) Adjacent legacy landmarks in context
    import_legacy_context(ts_ctx, ay)

    # 4) Native tree LOD1 proxies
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
        ts_tmp = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(tx - 8, tx + 8, tz - 8, tz + 8))
        ty = ts_tmp.hgt_at(tx, tz)
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat_t @ o.matrix_world

    # 5) Camera & fill light
    cam_d = bpy.data.cameras.new("MZ28_QA_Cam")
    cam_d.lens = 24.0
    cam_d.clip_start = 0.15
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ28_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ28_Fill", type="SUN")
    fill_d.energy = 1.4
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ28_Fill", fill_d)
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

    # Eye-level driver view H=1.75 m above local road/terrain
    ts_view = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(1025.0, 1240.0, -745.0, -675.0))

    # View 1: Central residential lane (road 8980) looking west-southwest.
    # Shows granite curbs + warm-grey paver footpaths, central Hessian row on left,
    # north-central houses on right, hedges, walls and trees.
    c1x, c1z = 1110.8, -697.8
    c1y = float(ts_view.hgt_at(c1x, c1z)) + 1.75
    t1x, t1z = 1084.0, -699.6
    t1y = float(ts_view.hgt_at(t1x, t1z)) + 2.4
    render_view(
        os.path.join(OUT_DIR, "qa_mz28_view1_central_lane.jpg"),
        cam_pos_w=(c1x, c1y, c1z),
        cam_tgt_w=(t1x, t1y, t1z),
        lens=23.0,
    )

    # View 2: Birkenallee NE row on road 2867 near bend, looking west toward
    # H_ne2/H_ne1 with rounded curb, paver sidewalk, gardens, retaining wall/hedges
    # and distant central trees.
    c2x, c2z = 1199.4, -682.85
    c2y = float(ts_view.hgt_at(c2x, c2z)) + 1.75
    t2x, t2z = 1171.0, -687.4
    t2y = float(ts_view.hgt_at(t2x, t2z)) + 2.8
    render_view(
        os.path.join(OUT_DIR, "qa_mz28_view2_birkenallee_row.jpg"),
        cam_pos_w=(c2x, c2y, c2z),
        cam_tgt_w=(t2x, t2y, t2z),
        lens=24.0,
    )


if __name__ == "__main__":
    main()
