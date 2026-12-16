#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz08_qa.py -- Daylight driver-eye-level QA renderer for MZ-08
(bz_mz08_altenritter_nw). Imports the exported compacted GLB, FSB road/terrain
context (charcoal asphalt #35383E, warm-grey footpaths), adjacent Z1/Z2
landmarks in correct world placement, and native mz08_tree_* + nearby tree
LOD1 proxies, then renders 2 crisp 1280x800 daylight driver eye-level
(H=1.75 m) street views to scratch/qa_mz08/.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_08/render_mz08_qa.py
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz08"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz08_altenritter_nw.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz08_manifest.json")
GAME_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
LANDMARKS_JSON = os.path.join(GAME_DIR, "landmarks.json")
TILES = [(400, 398)]
AX, AZ = 170.0, -745.0

_ADJ_ALL = [
    "bz_z1_north_altenritter_houses",
    "bz_z1_roundabouts_altenritter",
    "bz_z2_streetscape_overpass",
    "bz_z2_aquapark_ksv_riegel",
    "bz_z2_altenritter_stadtpark_res",
]
ADJACENT_IDS = _ADJ_ALL if os.environ.get("QA_INCLUDE_ADJACENT") == "1" else []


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
    # Charcoal-grey FSB asphalt (#35383E), warm-grey footpaths, muted park grass
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_AsphaltCharcoal", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.050, 0.054, 0.064, 1.0), roughness=0.80, normal_strength=0.60,
    )
    m_asph.use_backface_culling = False
    m_path = make_solid_mat("QA_SidewalkFSB", (0.27, 0.26, 0.235), 0.86, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.33, 0.45, 0.24, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_path, m_grass]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 18.0, 320.0, -818.0, -668.0
    nx, nz = 78, 78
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
            if m not in (0, 7, 8):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = 0 if m == 0 else 1
            zo = 0.0 if m == 0 else -0.015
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

    mesh = bpy.data.meshes.new("MZ08_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ08_QA_FSB", mesh))


def import_landmark_glb(rel_glb, ex, ez, fsb, ay):
    path = os.path.join(GAME_DIR, rel_glb)
    if not os.path.exists(path):
        return []
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        print(f"[QA] failed import {rel_glb}: {e}")
        return []
    new_objs = [o for o in bpy.data.objects if o not in before]
    gy = fsb.hgt_at(float(ex), float(ez))
    delta = Vector((float(ex) - AX, -(float(ez) - AZ), (gy - ay)))
    mat_d = Matrix.Translation(delta)
    for o in new_objs:
        if o.parent is None:
            o.matrix_world = mat_d @ o.matrix_world
    return new_objs


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ay = float(man["anchor_y"])
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpl = bpy.context.scene
    engines = [i.identifier for i in bpl.render.bl_rna.properties["engine"].enum_items]
    bpl.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(bpl, "eevee"):
        if hasattr(bpl.eevee, "taa_render_samples"):
            bpl.eevee.taa_render_samples = 2
        if hasattr(bpl.eevee, "use_shadows"):
            bpl.eevee.use_shadows = True
        if hasattr(bpl.eevee, "use_gtao"):
            bpl.eevee.use_gtao = False
        for attr in ("use_raytracing", "use_bloom", "use_motion_blur"):
            if hasattr(bpl.eevee, attr):
                try:
                    setattr(bpl.eevee, attr, False)
                except Exception:
                    pass
    bpl.render.resolution_x = 960
    bpl.render.resolution_y = 600
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 92
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.20

    world = bpy.data.worlds.new("MZ08DayWorld")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    bg.inputs["Color"].default_value = (0.55, 0.70, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ08_Sun", type="SUN")
    sun_d.energy = 4.8
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ08_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import MZ-08 exported GLB (anchored at AX, AZ, anchor_y)
    print("[QA] importing MZ08 GLB", flush=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    print("[QA] MZ08 GLB imported", flush=True)

    # 2) FSB road/terrain context
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(10.0, 325.0, -820.0, -665.0))
    print("[QA] building FSB context", flush=True)
    build_context(ts_ctx, ay)
    print("[QA] FSB context built", flush=True)

    # 3) Import adjacent Z1/Z2 landmarks in correct world placement
    lm_by_id = {b["id"]: b for b in lm.get("buildings", [])}
    for bid in ADJACENT_IDS:
        b = lm_by_id.get(bid)
        if not b:
            continue
        n_imp = import_landmark_glb(b.get("glb", f"landmarks/{bid}.glb"), b["x"], b["z"], ts_ctx, ay)
        print(f"[QA] adjacent {bid}: imported {len(n_imp)} objs", flush=True)

    # 4) Import native tree LOD1 proxies: our 8 mz08_tree_* + up to 8 nearest existing trees
    tree_entries = list(man.get("tree_instances", []))
    cand_existing = []
    for b in lm.get("buildings", []):
        tid = str(b.get("id", ""))
        if "_tree_" not in tid and not tid.startswith("mz08_tree_"):
            continue
        tx, tz = b.get("x"), b.get("z")
        if tx is None or tz is None:
            continue
        if 22.0 <= float(tx) <= 315.0 and -815.0 <= float(tz) <= -670.0:
            cand_existing.append((float(tx), float(tz), tid, b))
    # Keep trees nearest to the two camera view corridors (avoid OOM from importing 130 LOD1 trees)
    def _dist_to_corridor(t):
        tx, tz = t[0], t[1]
        d1 = math.hypot(tx - 160.0, tz + 788.0)
        d2 = math.hypot(tx - 175.0, tz + 693.0)
        return min(d1, d2)
    cand_existing.sort(key=_dist_to_corridor)
    for tx, tz, tid, b in cand_existing[:2]:
        tree_entries.append({
            "id": tid, "glb": b.get("glb", ""), "x": tx, "z": tz,
            "yOffset": b.get("yOffset", 0.0), "yawDeg": b.get("yawDeg", 0.0), "scale": b.get("scale", 1.0),
        })
    seen_ids = set()
    tree_entries_dedup = []
    for te in tree_entries:
        if te["id"] in seen_ids:
            continue
        seen_ids.add(te["id"])
        tree_entries_dedup.append(te)
    tree_entries = tree_entries_dedup
    tree_cache = {}
    for te in tree_entries:
        rel = te.get("glb", "")
        tpath = os.path.join(GAME_DIR, rel) if not str(rel).startswith("landmarks/") else os.path.join(GAME_DIR, rel)
        if not os.path.exists(tpath):
            tpath = os.path.join(GAME_DIR, "landmarks", os.path.basename(rel))
        if not os.path.exists(tpath):
            continue
        if tpath not in tree_cache:
            before = set(bpy.data.objects)
            try:
                bpy.ops.import_scene.gltf(filepath=tpath)
            except Exception:
                continue
            tmpl = [o for o in bpy.data.objects if o not in before]
            # Hide template originals far below ground (kept in memory for linked duplicates)
            tree_cache[tpath] = tmpl
        src_objs = tree_cache[tpath]
        tx, tz = float(te["x"]), float(te["z"])
        ty = ts_ctx.hgt_at(tx, tz)
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, -math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        for o in src_objs:
            if o.parent is None:
                dup = o.copy()
                dup.data = o.data
                dup.matrix_world = mat_t @ o.matrix_world
                bpy.context.collection.objects.link(dup)
        # Move template masters underground so only duplicates appear
        for o in src_objs:
            if o.parent is None:
                o.location.z -= 500.0
    print(f"[QA] tree proxies imported: {len(tree_entries)}", flush=True)

    print("[QA] scene setup done", flush=True)

    # 5) Camera & fill light
    cam_d = bpy.data.cameras.new("MZ08_QA_Cam")
    cam_d.lens = 26.0
    cam_d.clip_start = 0.15
    cam_d.clip_end = 1600.0
    cam_o = bpy.data.objects.new("MZ08_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ08_Fill", type="SUN")
    fill_d.energy = 1.3
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ08_Fill", fill_d)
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
        print(f"[QA] rendering {out_jpg}", flush=True)
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}", flush=True)

    # View 1: Driver eye-level H=1.75 m on Altenbauner Strasse looking west
    # View 2: Driver eye-level H=1.75 m on private road 172764 looking east along strip
    sel = 0
    for a in sys.argv:
        if a.startswith("--view="):
            sel = int(a.split("=", 1)[1])
    if sel in (0, 1):
        v1_x, v1_z = 186.0, -782.6
        v1_y = ts_ctx.hgt_at(v1_x, v1_z) + 1.75
        render_view(
            os.path.join(OUT_DIR, "qa_mz08_view1_altenbauner_driver.png"),
            cam_pos_w=(v1_x, v1_y, v1_z),
            cam_tgt_w=(134.0, ts_ctx.hgt_at(134.0, -790.0) + 2.4, -790.5),
            lens=21.0,
        )
    if sel in (0, 2):
        v2_x, v2_z = 154.5, -697.9
        v2_y = ts_ctx.surface_y(v2_x, v2_z, mode="road") + 1.75
        render_view(
            os.path.join(OUT_DIR, "qa_mz08_view2_strip_driver.png"),
            cam_pos_w=(v2_x, v2_y, v2_z),
            cam_tgt_w=(198.0, ts_ctx.hgt_at(198.0, -690.0) + 3.2, -692.5),
            lens=20.0,
        )

if __name__ == "__main__":
    main()
