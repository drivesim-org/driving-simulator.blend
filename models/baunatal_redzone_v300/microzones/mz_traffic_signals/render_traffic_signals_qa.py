#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_traffic_signals_qa.py -- Daylight driver eye-level (H=1.75 m) QA renderer
for Baunatal Red-Zone German Traffic Signals (bz_redzone_traffic_signals_de).

Imports the exported compacted GLB, live FSB road/terrain context around the
chosen junctions (PBR dark charcoal asphalt + paving + kerb + verge + white
markings), and neighboring landmark GLBs at their registered anchors, then
renders 2 crisp driver eye-level views:
  - View 1: Ulmenstrasse / Heinrich-Nordhoff-Str. / Altenritter Str. junction
            (matches wave4_final8_gaps/step_61_shot_1..2_mz31_altne refs):
            Peitschenmast cantilever boom w/ overhead 3-lens heads + low mast
            head + yellow Anforderungstaster + pedestrian signal poles w/ Ampelmann
            & Z350 crosswalk signs.
  - View 2: Theodor-Heuss-Allee / Rudolf-Diesel-Str. curve crossing (outside
            sacred THA 5-7): cantilevered Ampeln + Ampelmann ped poles against
            dark charcoal FSB asphalt + neighboring streetscape.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_traffic_signals/render_traffic_signals_qa.py
  Optional: `-- --view=1` or `-- --view=2`
"""

import json
import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
PBR_DIR = os.path.join(REDZONE_DIR, "pbr_lib")
CROSSWALK_DIR = os.path.join(MICROZONES_DIR, "mz_crosswalks")
for _p in (CROSSWALK_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_traffic_signals"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_traffic_signals_de.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "traffic_signals_manifest.json")
LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"


def make_solid_mat(name, rgb, rough=0.84, spec=0.22):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    return m


def make_tex_mat(name, diff_path, nor_path=None, rough_path=None, tint=(1, 1, 1, 1),
                 roughness=0.82, metallic=0.0, normal_strength=0.8, uv_tile=4.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / uv_tile, 1.0 / uv_tile, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    if diff_path and os.path.exists(diff_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(diff_path, check_existing=True)
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = tint
        nt.links.new(td.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint
    if nor_path and os.path.exists(nor_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(nor_path, check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if rough_path and os.path.exists(rough_path):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(rough_path, check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    return m


def build_context(idx, ax, ay, az, cx, cz, half):
    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    rx0, rx1, rz0, rz1 = cx - half, cx + half, cz - half, cz + half
    m_asph = make_tex_mat(
        "TS_QA_Asphalt", os.path.join(PBR_DIR, "asphalt_02_diff.jpg"),
        nor_path=os.path.join(PBR_DIR, "asphalt_02_nor.jpg"),
        rough_path=os.path.join(PBR_DIR, "asphalt_02_rough.jpg"),
        tint=(0.23, 0.24, 0.27, 1.0), roughness=0.78, normal_strength=0.65, uv_tile=4.0)
    m_paving = make_tex_mat(
        "TS_QA_Paving", os.path.join(PBR_DIR, "rectangular_paving_diff.jpg"),
        nor_path=os.path.join(PBR_DIR, "rectangular_paving_nor.jpg"),
        rough_path=os.path.join(PBR_DIR, "rectangular_paving_rough.jpg"),
        tint=(0.84, 0.83, 0.80, 1.0), roughness=0.84, normal_strength=0.65, uv_tile=2.4)
    m_sett = make_tex_mat(
        "TS_QA_Sett", os.path.join(PBR_DIR, "cobblestone_03_diff.jpg"),
        nor_path=os.path.join(PBR_DIR, "cobblestone_03_nor.jpg"),
        tint=(0.78, 0.76, 0.72, 1.0), roughness=0.84, normal_strength=0.70, uv_tile=2.0)
    m_sw = make_tex_mat(
        "TS_QA_Sidewalk", os.path.join(PBR_DIR, "concrete_layers_02_diff.jpg"),
        nor_path=os.path.join(PBR_DIR, "concrete_layers_02_nor.jpg"),
        tint=(0.76, 0.75, 0.72, 1.0), roughness=0.86, normal_strength=0.55, uv_tile=2.0)
    m_kerb = make_solid_mat("TS_QA_Kerb", (0.68, 0.66, 0.62), 0.82, 0.18)
    m_verge = make_tex_mat(
        "TS_QA_Verge", os.path.join(PBR_DIR, "park_grass_diff.jpg"),
        nor_path=os.path.join(PBR_DIR, "park_grass_nor.jpg"),
        tint=(0.54, 0.68, 0.42, 1.0), roughness=0.92, normal_strength=0.50, uv_tile=4.0)
    m_mark = make_solid_mat("TS_QA_MarkWhite", (0.88, 0.88, 0.85), 0.68, 0.20)
    m_base = make_solid_mat("TS_QA_Base", (0.33, 0.33, 0.32), 0.90, 0.14)
    qa_mats = [m_asph, m_paving, m_sett, m_sw, m_kerb, m_verge, m_mark, m_base]
    for m in qa_mats:
        m.use_backface_culling = False

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    mat_map = {0: 0, 2: 1, 3: 2, 7: 3, 8: 4, 9: 5, 10: 3, 12: 3, 13: 3}

    # Base terrain grid under everything so no voids appear
    nx, nz = 28, 28
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = []
    for z in gz:
        row = []
        for x in gx:
            try:
                hy = float(idx.hgt_at(float(x), float(z))) - 0.12
            except Exception:
                hy = ay - 0.12
            row.append(bm.verts.new(w2l(float(x), float(z), hy)))
        gv.append(row)
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 7
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x, v.y)

    tris = idx.tris
    gmats = idx.mats
    sel = (
        (tris[:, :, 0].max(axis=1) >= rx0) & (tris[:, :, 0].min(axis=1) <= rx1) &
        (tris[:, :, 2].max(axis=1) >= rz0) & (tris[:, :, 2].min(axis=1) <= rz1)
    )
    for tid in np.where(sel)[0]:
        m = int(gmats[tid])
        if m not in mat_map:
            continue
        zo = 0.0 if m in (0, 8) else (-0.012 if m in (7, 2, 3, 12, 13) else -0.015)
        xs, ys, zs = tris[tid, :, 0], tris[tid, :, 1], tris[tid, :, 2]
        try:
            f = bm.faces.new((
                bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
            ))
            f.material_index = mat_map[m]
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x, v.y)
        except ValueError:
            pass

    if len(idx.marks20):
        mt = idx.marks20
        msel = (
            (mt[:, :, 0].max(axis=1) >= rx0) & (mt[:, :, 0].min(axis=1) <= rx1) &
            (mt[:, :, 2].max(axis=1) >= rz0) & (mt[:, :, 2].min(axis=1) <= rz1)
        )
        for tid in np.where(msel)[0]:
            xs, ys, zs = mt[tid, :, 0], mt[tid, :, 1] + 0.012, mt[tid, :, 2]
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]))),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]))),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]))),
                ))
                f.material_index = 6
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x, v.y)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("TS_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in qa_mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("TS_QA_FSB", mesh))
    print(f"[TS_QA] FSB context built around ({cx:.1f},{cz:.1f}), half={half}", flush=True)


def import_glb_transformed(filepath, mat_world, prefix="CTX_LM_"):
    """Fast direct GLB geometry importer for QA context (avoids slow glTF shader compile on heavy neighbor GLBs)."""
    import struct
    import io
    raw = open(filepath, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20:20 + jlen].decode("utf-8", errors="replace"))
    bo = 20 + jlen + 8
    acc = g.get("accessors", [])
    bvs = g.get("bufferViews", [])
    mats = g.get("materials", [])
    imgs = g.get("images", [])
    texs = g.get("textures", [])
    ctypes = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def read_acc(ai):
        a = acc[ai]
        bv = bvs[a["bufferView"]]
        off = bo + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        dt = ctypes[a["componentType"]]
        nc = ncomp[a["type"]]
        arr = np.frombuffer(raw, dtype=dt, count=int(a["count"]) * nc, offset=off)
        return arr.reshape(int(a["count"]), nc) if nc > 1 else arr

    # World anchor of neighbor landmark
    lx = float(mat_w.translation.x)
    lz = float(-mat_w.translation.y)
    # Simple per-material palette derived from material name / baseColorFactor (no PIL dependency inside Blender)
    def name_color(nm):
        low = nm.lower()
        if any(t in low for t in ("glass", "window", "curtain")):
            return (0.06, 0.10, 0.14, 1.0)
        if any(t in low for t in ("brick", "red")):
            return (0.30, 0.11, 0.08, 1.0)
        if any(t in low for t in ("roof", "tile")):
            return (0.20, 0.12, 0.10, 1.0)
        if any(t in low for t in ("plaster", "white", "concrete", "stone", "facade")):
            return (0.62, 0.59, 0.54, 1.0)
        if any(t in low for t in ("metal", "steel", "galv")):
            return (0.42, 0.44, 0.46, 1.0)
        if any(t in low for t in ("leaf", "foliage", "grass", "hedge", "shrub", "tree")):
            return (0.12, 0.24, 0.08, 1.0)
        if any(t in low for t in ("wood", "bark", "trunk")):
            return (0.18, 0.12, 0.07, 1.0)
        return (0.48, 0.46, 0.44, 1.0)

    mat_cols = []
    for m in mats:
        pbr = m.get("pbrMetallicRoughness", {})
        col = pbr.get("baseColorFactor")
        if col is None or len(col) < 3:
            col = name_color(m.get("name", ""))
        mat_cols.append((float(col[0]), float(col[1]), float(col[2]), 1.0))

    verts = []
    faces = []
    face_mi = []
    for m in g.get("meshes", []):
        for pr in m.get("primitives", []):
            attrs = pr.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            P = read_acc(attrs["POSITION"]).astype(np.float32)
            # glTF Y-up -> Blender local (x, -z, y)
            base_i = len(verts)
            for k in range(len(P)):
                verts.append((float(P[k, 0]), -float(P[k, 2]), float(P[k, 1])))
            mi = int(pr.get("material", -1))
            if "indices" in pr:
                idxs = read_acc(pr["indices"]).astype(np.int64).ravel()
            else:
                idxs = np.arange(len(P), dtype=np.int64)
            for k in range(0, len(idxs) - 2, 3):
                a, b, c = int(idxs[k]), int(idxs[k + 1]), int(idxs[k + 2])
                faces.append((base_i + a, base_i + b, base_i + c))
                face_mi.append(mi)

    mesh = bpy.data.meshes.new(prefix + "Mesh")
    mesh.from_pydata(verts, [], faces)
    # Build simple materials once, map per-material palette color -> slot index
    key_to_slot = {}
    mat_list = []
    mat_slot_lookup = []
    for fi_idx, col in enumerate(mat_cols):
        key = (round(col[0], 2), round(col[1], 2), round(col[2], 2))
        if key not in key_to_slot:
            mname = f"CTX_MAT_{prefix}_{len(mat_list)}"
            mm = make_solid_mat(mname, (col[0], col[1], col[2]), 0.82, 0.14)
            mm.use_backface_culling = False
            key_to_slot[key] = len(mat_list)
            mat_list.append(mm)
        mat_slot_lookup.append(key_to_slot[key])
    for mm in mat_list:
        mesh.materials.append(mm)
    poly_mi = [mat_slot_lookup[fi] if 0 <= fi < len(mat_slot_lookup) else 0 for fi in face_mi]
    mesh.polygons.foreach_set("material_index", poly_mi)
    mesh.update()
    obj = bpy.data.objects.new(prefix + "Obj", mesh)
    bpy.context.collection.objects.link(obj)
    # mat_w maps neighbor local origin to our scene local coordinates
    obj.matrix_world = mat_w
    print(f"[TS_QA] fast imported landmark {prefix}: {len(verts)} verts {len(faces)} tris", flush=True)
    return 1


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    juncs = {j["id"]: j for j in man["junctions"]}
    t_qa = time.time()
    idx = fx.ExactFSBIndex()
    print(f"[TS_QA] FSB idx ready ({time.time()-t_qa:.1f}s)", flush=True)
    exact_ay = float(idx.hgt_at(ax, az))
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_by_id = {b.get("id"): b for b in json.load(f).get("buildings", [])}

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    engines = [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items]
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scn, "eevee"):
        if hasattr(scn.eevee, "taa_render_samples"):
            scn.eevee.taa_render_samples = 12
        if hasattr(scn.eevee, "use_shadows"):
            scn.eevee.use_shadows = True
        if hasattr(scn.eevee, "use_gtao"):
            scn.eevee.use_gtao = True
    scn.render.resolution_x = 1280
    scn.render.resolution_y = 800
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "JPEG"
    scn.render.image_settings.quality = 94
    vts = [i.identifier for i in scn.view_settings.bl_rna.properties["view_transform"].enum_items]
    scn.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    looks = [i.identifier for i in scn.view_settings.bl_rna.properties["look"].enum_items]
    for cand in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - High Contrast", "High Contrast"):
        if cand in looks:
            try:
                scn.view_settings.look = cand
                break
            except Exception:
                pass
    scn.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("TS_QA_World")
    scn.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.36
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

    sun_d = bpy.data.lights.new("TS_Sun", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("TS_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(225.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("TS_QA_Cam")
    cam_d.clip_start = 0.10
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("TS_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scn.camera = cam_o

    fill_d = bpy.data.lights.new("TS_Fill", type="SUN")
    fill_d.energy = 1.1
    fill_d.color = (0.86, 0.93, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("TS_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    # Import our exported traffic-signal GLB once (placed at anchor = local origin with y shift)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    for o in set(bpy.data.objects) - before:
        o.name = "TS_OWN_" + o.name if not o.name.startswith("TS_OWN_") else o.name
        if o.parent is None:
            o.location = Vector((0.0, 0.0, ay - exact_ay))
        if o.type == "MESH":
            for ms in o.material_slots:
                if ms.material:
                    ms.material.use_backface_culling = False
    print(f"[TS_QA] imported own GLB {GLB_PATH}", flush=True)

    def eye_at(wx, wz, h=1.75):
        return float(idx.hgt_at(wx, wz)) + h

    def junc_mid(jid):
        m = juncs[jid]["mast"]
        by = math.radians(float(m["boom_yaw_deg"]))
        ux, uz = math.cos(by), math.sin(by)
        mx, mz = float(m["x"]), float(m["z"])
        offs = m["head_offsets"]
        return (mx + ux * sum(offs) / len(offs), mz + uz * sum(offs) / len(offs))

    m1 = juncs["ulmen_nordhoff_altritter"]["mast"]
    mid1 = junc_mid("ulmen_nordhoff_altritter")
    p0_1 = juncs["ulmen_nordhoff_altritter"]["peds"][0]
    cam1x, cam1z = 1177.26, -589.94  # on asphalt 13.5m in front of head mid, straight along face_dir
    tgt1x = 0.55 * mid1[0] + 0.45 * float(p0_1["x"])
    tgt1z = 0.55 * mid1[1] + 0.45 * float(p0_1["z"])

    m2 = juncs["kirchbaunaer_markt"]["mast"]
    mid2 = junc_mid("kirchbaunaer_markt")
    p2_peds = juncs["kirchbaunaer_markt"]["peds"]
    pavg2 = (sum(float(pp["x"]) for pp in p2_peds) / len(p2_peds),
             sum(float(pp["z"]) for pp in p2_peds) / len(p2_peds))
    cam2x, cam2z = 973.1, -154.74  # on asphalt on Kirchbaunaer Strasse facing the signal mast
    tgt2x = 0.58 * mid2[0] + 0.42 * pavg2[0]
    tgt2z = 0.58 * mid2[1] + 0.42 * pavg2[1]

    shots = [
        {
            "name": "qa_traffic_signals_view1_ulmen_nordhoff_90.jpg",
            "cx": 1180.0, "cz": -590.0, "half": 48.0,
            "landmarks": ["bz_mz31_altenbauna_fne"],
            "cam_pos": (cam1x, eye_at(cam1x, cam1z, 1.75), cam1z),
            "cam_tgt": (tgt1x, float(m1["y_ref"]) + 3.05, tgt1z),
            "lens": 21.0,
        },
        {
            "name": "qa_traffic_signals_view2_kirchbaunaer_markt.jpg",
            "cx": 980.0, "cz": -152.0, "half": 48.0,
            "landmarks": ["bz_mz36_birkenallee_se"],
            "cam_pos": (cam2x, eye_at(cam2x, cam2z, 1.75), cam2z),
            "cam_tgt": (tgt2x, float(m2["y_ref"]) + 3.00, tgt2z),
            "lens": 22.0,
        },
    ]

    only_view = None
    for arg in sys.argv:
        if arg.startswith("--view="):
            only_view = int(arg.split("=", 1)[1])

    for si, shot in enumerate(shots):
        if only_view is not None and (si + 1) != only_view:
            continue
        # Clear previous FSB and neighbor landmarks (keep TS_OWN_* and camera/lights)
        for o in list(bpy.data.objects):
            if o.name.startswith(("TS_QA_FSB", "CTX_LM_")):
                bpy.data.objects.remove(o, do_unlink=True)
        build_context(idx, ax, ay, az, shot["cx"], shot["cz"], shot["half"])

        for lid in shot["landmarks"]:
            ent = lm_by_id.get(lid)
            if not ent:
                print(f"[TS_QA] landmark not in landmarks.json: {lid}", flush=True)
                continue
            gpath = os.path.join(LANDMARKS_DIR, os.path.basename(ent.get("glb", "")))
            if not os.path.exists(gpath):
                print(f"[TS_QA] missing landmark GLB: {gpath}", flush=True)
                continue
            lx = float(ent["x"])
            lz = float(ent["z"])
            gy = float(idx.hgt_at(lx, lz))
            loc = Vector((lx - ax, -(lz - az), (gy - ay) + float(ent.get("yOffset", 0.0))))
            yaw_r = math.radians(float(ent.get("yawDeg", 0.0)))
            rot = Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix().to_4x4()
            mat_w = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(ent.get("scale", 1.0)), 4)
            n = import_glb_transformed(gpath, mat_w)
            print(f"[TS_QA] imported landmark {lid} ({n} objs) anchor=({lx:.1f},{lz:.1f}) y={gy:.2f}", flush=True)

        c_pos = Vector((shot["cam_pos"][0] - ax, -(shot["cam_pos"][2] - az), shot["cam_pos"][1] - ay))
        c_tgt = Vector((shot["cam_tgt"][0] - ax, -(shot["cam_tgt"][2] - az), shot["cam_tgt"][1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = float(shot["lens"])
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()

        out_jpg = os.path.join(OUT_DIR, shot["name"])
        scn.render.filepath = out_jpg
        t_r = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[TS_QA] Rendered {out_jpg} ({time.time()-t_r:.1f}s, total {time.time()-t_qa:.1f}s)", flush=True)


if __name__ == "__main__":
    main()
