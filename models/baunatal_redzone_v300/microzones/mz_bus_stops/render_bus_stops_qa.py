#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_bus_stops_qa.py -- Street-level daylight QA renderer (H=1.75 m) for
Baunatal 1:1 NVV Bus Stops & Shelters (bz_redzone_nvv_bus_stops).

Imports the exported compacted GLB at exact registration placement, builds live
FSB context (textured dark asphalt, kerb caps, sidewalks, paving, verges, paths,
road markings) around hero stop sites, imports adjacent registered landmark GLBs
with exact engine placement (groundAnchor list or median local-box hgt), then
renders 2 crisp 1280x800 JPEGs to:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_bus_stops/

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_bus_stops/render_bus_stops_qa.py

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import struct
import sys
import time

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
MX_CW_DIR = os.path.join(os.path.dirname(BASE_DIR), "mz_crosswalks")
for _p in (BASE_DIR, MX_CW_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import redzone_common as rc
import baunatal_core_fsb_utils as fsu

LID = "bz_redzone_nvv_bus_stops"
OUT_DIR = (
    "/home/user/.gemini/antigravity/brain/"
    "dc538804-6411-49e8-a859-3df201100547/scratch/qa_bus_stops"
)
GLB_PATH = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz_bus_stops_manifest.json")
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


def make_tex_mat(name, diff_path, rough_path=None, nor_path=None, base_tint=(1, 1, 1, 1),
                 roughness=0.8, metallic=0.0, normal_strength=0.9, uv_scale=(1.0, 1.0)):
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
    mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    if diff_path and os.path.exists(diff_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(diff_path, check_existing=True)
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = base_tint
        nt.links.new(td.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_tint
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
    """Exact FSB ground context around world (cx, cz), anchored at (ax, az, ay)."""
    rx0, rx1, rz0, rz1 = cx - half, cx + half, cz - half, cz + half
    pbr = os.path.join(REDZONE_DIR, "pbr_lib")
    m_asph = make_tex_mat(
        "BSQA_Asphalt", os.path.join(pbr, "asphalt_02_diff.jpg"),
        os.path.join(pbr, "asphalt_02_rough.jpg"), os.path.join(pbr, "asphalt_02_nor.jpg"),
        base_tint=(0.28, 0.29, 0.32, 1.0), roughness=0.80, normal_strength=0.75, uv_scale=(0.25, 0.25))
    m_asph.use_backface_culling = False
    m_kerb = make_tex_mat(
        "BSQA_Kerb", os.path.join(pbr, "concrete_wall_008_diff.jpg"),
        os.path.join(pbr, "concrete_wall_008_rough.jpg"), os.path.join(pbr, "concrete_wall_008_nor.jpg"),
        base_tint=(0.86, 0.84, 0.80, 1.0), roughness=0.84, normal_strength=0.55, uv_scale=(0.6, 0.6))
    m_kerb.use_backface_culling = False
    m_sw = make_tex_mat(
        "BSQA_Sidewalk", os.path.join(pbr, "concrete_layers_02_diff.jpg"),
        os.path.join(pbr, "concrete_layers_02_rough.jpg"), None,
        base_tint=(0.70, 0.68, 0.64, 1.0), roughness=0.86, normal_strength=0.5, uv_scale=(0.35, 0.35))
    m_sw.use_backface_culling = False
    m_verge = make_tex_mat(
        "BSQA_Verge", os.path.join(pbr, "park_grass_diff.jpg"),
        None, os.path.join(pbr, "park_grass_nor.jpg"),
        base_tint=(0.58, 0.66, 0.36, 1.0), roughness=0.92, normal_strength=0.55, uv_scale=(0.25, 0.25))
    m_verge.use_backface_culling = False
    m_path = make_solid_mat("BSQA_Path", (0.44, 0.42, 0.39), 0.86, 0.16)
    m_path.use_backface_culling = False
    m_mark = make_solid_mat("BSQA_MarkWhite", (0.86, 0.86, 0.84), 0.68, 0.20)
    m_mark.use_backface_culling = False
    qa_mats = [m_asph, m_kerb, m_sw, m_verge, m_path, m_mark]

    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # terrain base grid (prevent sky-under gaps)
    ng = 18
    gx = np.linspace(rx0, rx1, ng)
    gz = np.linspace(rz0, rz1, ng)
    gverts = [[bm.verts.new(w2l(float(x), float(z), float(idx.hgt_at(float(x), float(z))) - 0.18)) for x in gx] for z in gz]
    for j in range(ng - 1):
        for i in range(ng - 1):
            f = bm.faces.new((gverts[j + 1][i], gverts[j + 1][i + 1], gverts[j][i + 1], gverts[j][i]))
            f.material_index = 4
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x * 0.25, v.y * 0.25)

    tri_mat_to_qa = {0: 0, 10: 0, 8: 1, 7: 2, 9: 3, 2: 2, 3: 2, 12: 4, 13: 4}
    uv_scale = {0: 1.0 / 4.0, 1: 1.0 / 1.2, 2: 1.0 / 2.0, 3: 1.0 / 3.0, 4: 1.0 / 2.0, 5: 1.0}
    tris = idx.tris
    gmats = idx.mats
    x_min = tris[:, :, 0].min(axis=1)
    x_max = tris[:, :, 0].max(axis=1)
    z_min = tris[:, :, 2].min(axis=1)
    z_max = tris[:, :, 2].max(axis=1)
    sel = (x_max >= rx0) & (x_min <= rx1) & (z_max >= rz0) & (z_min <= rz1)
    t0 = time.time()
    for tid in np.where(sel)[0]:
        m = int(gmats[tid])
        if m not in tri_mat_to_qa:
            continue
        qa_mi = tri_mat_to_qa[m]
        tr = tris[tid]
        xs, ys, zs = tr[:, 0], tr[:, 1], tr[:, 2]
        yo = 0.0
        if m in (7, 2, 3, 12, 13):
            yo = -0.012
        elif m == 10:
            yo = -0.030
        try:
            f = bm.faces.new((
                bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + yo)),
                bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + yo)),
                bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + yo)),
            ))
            f.material_index = qa_mi
            sc = uv_scale.get(qa_mi, 0.25)
            for lp in f.loops:
                v = lp.vert.co
                if qa_mi == 1:
                    lp[uv_layer].uv = (v.x * 0.8 + v.z * 0.3, v.z * 0.8)
                else:
                    lp[uv_layer].uv = (v.x * sc, v.y * sc)
        except ValueError:
            pass

    # white road markings
    if len(idx.marks20):
        mt = idx.marks20
        mx0, mx1 = mt[:, :, 0].min(axis=1), mt[:, :, 0].max(axis=1)
        mz0, mz1 = mt[:, :, 2].min(axis=1), mt[:, :, 2].max(axis=1)
        msel = (mx1 >= rx0) & (mx0 <= rx1) & (mz1 >= rz0) & (mz0 <= rz1)
        for tid in np.where(msel)[0]:
            tr = mt[tid]
            xs, ys, zs = tr[:, 0], tr[:, 1], tr[:, 2]
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + 0.012)),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + 0.012)),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + 0.012)),
                ))
                f.material_index = 5
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x * 0.25, v.y * 0.25)
            except ValueError:
                pass

    # kerb 14 cm granite cap strips along mat 8 top edges
    m8 = idx.tris[idx.mats == 8]
    for t in m8:
        if t[:, 0].max() < rx0 or t[:, 0].min() > rx1 or t[:, 2].max() < rz0 or t[:, 2].min() > rz1:
            continue
        ord_y = np.argsort(t[:, 1])
        a = t[ord_y[2]]
        b = t[ord_y[1]]
        if abs(float(a[1]) - float(b[1])) >= 0.09:
            continue
        if math.hypot(float(a[0]) - float(b[0]), float(a[2]) - float(b[2])) <= 0.12:
            continue
        mx, mz = 0.5 * (float(a[0]) + float(b[0])), 0.5 * (float(a[2]) + float(b[2]))
        dx, dz = float(b[0]) - float(a[0]), float(b[2]) - float(a[2])
        nl = math.hypot(dx, dz)
        if nl < 1e-5:
            continue
        nx, nz = -dz / nl, dx / nl
        p_plus = (mx + nx * 0.10, mz + nz * 0.10)
        p_minus = (mx - nx * 0.10, mz - nz * 0.10)
        if idx.has_asphalt(*p_plus) and not idx.has_asphalt(*p_minus):
            nx, nz = -nx, -nz
        elif idx.has_asphalt(*p_plus) and idx.has_asphalt(*p_minus):
            continue
        w0, w1 = -0.02, 0.14
        try:
            p0 = (float(a[0]) + nx * w0, float(a[1]) + 0.010, float(a[2]) + nz * w0)
            p1 = (float(b[0]) + nx * w0, float(b[1]) + 0.010, float(b[2]) + nz * w0)
            p2 = (float(b[0]) + nx * w1, float(b[1]) + 0.010, float(b[2]) + nz * w1)
            p3 = (float(a[0]) + nx * w1, float(a[1]) + 0.010, float(a[2]) + nz * w1)
            f = bm.faces.new((
                bm.verts.new(w2l(p0[0], p0[2], p0[1])),
                bm.verts.new(w2l(p1[0], p1[2], p1[1])),
                bm.verts.new(w2l(p2[0], p2[2], p2[1])),
                bm.verts.new(w2l(p3[0], p3[2], p3[1])),
            ))
            f.material_index = 1
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x * 0.8 + v.z * 0.3, v.z * 0.8)
        except ValueError:
            pass

    mesh = bpy.data.meshes.new("BS_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in qa_mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("BS_QA_FSB", mesh))
    print(f"[BSQA] context built in {time.time() - t0:.1f}s half={half}")


def glb_box(path):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20:20 + jlen].decode("utf-8"))
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    for m in g.get("meshes", []):
        for pr in m.get("primitives", []):
            a = g["accessors"][pr["attributes"]["POSITION"]]
            if "min" in a and "max" in a:
                for k in range(3):
                    mn[k] = min(mn[k], a["min"][k])
                    mx[k] = max(mx[k], a["max"][k])
    return [mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]]


class FSBAccess:
    def __init__(self, ts):
        self.ts = ts

    def hgt_at(self, wx, wz):
        return float(self.ts.hgt_at(float(wx), float(wz)))


def landmark_ground_y(entry, lbox, ts):
    ex, ez = float(entry["x"]), float(entry["z"])
    yaw = math.radians(float(entry.get("yawDeg", 0.0)))
    sc = float(entry.get("scale", 1.0))
    c, s = math.cos(yaw), math.sin(yaw)
    bx0, bx1 = lbox[0] * sc, lbox[3] * sc
    bz0, bz1 = lbox[2] * sc, lbox[5] * sc
    span = max(bx1 - bx0, bz1 - bz0)
    ys = [float(ts.hgt_at(ex, ez))]
    if span >= 1.0:
        for lx, lz in ((bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)):
            ys.append(float(ts.hgt_at(ex + lx * c + lz * s, ez - lx * s + lz * c)))
    ga = entry.get("groundAnchor")
    if isinstance(ga, list) and len(ga) >= 2 and isinstance(ga[0], (int, float)) and isinstance(ga[1], (int, float)):
        return float(ts.hgt_at(float(ga[0]), float(ga[1])))
    ys.sort()
    return ys[len(ys) // 2]


def import_context_landmarks(wanted, ax, ay, az, ts):
    if not os.path.exists(LANDMARKS_JSON):
        return
    lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    for entry in lm.get("buildings", []):
        lid = entry.get("id", "")
        if lid not in wanted:
            continue
        glb_rel = entry.get("glb", "")
        tp = os.path.join(LANDMARKS_DIR, os.path.basename(glb_rel))
        if not os.path.exists(tp):
            continue
        ex, ez = float(entry["x"]), float(entry["z"])
        lbox = glb_box(tp)
        gy = landmark_ground_y(entry, lbox, ts) + float(entry.get("yOffset", 0.0))
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=tp)
        except Exception as e:
            print(f"[BSQA] import failed {lid}: {e}")
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        loc = Vector((ex - ax, -(ez - az), gy - ay))
        rot = Euler((0.0, 0.0, math.radians(float(entry.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(entry.get("scale", 1.0)), 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat @ o.matrix_world
        print(f"[BSQA] context landmark {lid}: gy={gy:.2f} objs={len(new_objs)}", flush=True)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    idx = fx.ExactFSBIndex()
    exact_ay = float(idx.hgt_at(ax, az))

    shots = [
        {
            "name": "qa_bus_stops_shot1_rathaus_shelter_pylon.jpg",
            "label": "Rathaus",
            "half": 24.0,
            "cam_wx": 944.8, "cam_wz": -362.6, "cam_h": 1.75,
            "tgt_wx": 950.3, "tgt_wz": -355.6, "tgt_h": 1.45,
            "lens": 27.0,
            "context": [
                "bz_z4_rathaus_shell_kirchbaunaer",
                "bz_z4_streetscape_roundabouts",
            ],
        },
        {
            "name": "qa_bus_stops_shot2_langenberg_shelter.jpg",
            "label": "Langenbergstrasse",
            "half": 22.0,
            "cam_wx": 816.2, "cam_wz": -422.8, "cam_h": 1.75,
            "tgt_wx": 822.9, "tgt_wz": -420.8, "tgt_h": 1.45,
            "lens": 27.0,
            "context": [
                "bz_z4_europaplatz_cineplex_aral",
            ],
        },
    ]

    only = None
    for _arg in sys.argv:
        if _arg.startswith("--shot="):
            try:
                only = int(_arg.split("=", 1)[1])
            except ValueError:
                pass
    for _si, shot in enumerate(shots, 1):
        if only is not None and _si != only:
            continue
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
                scn.eevee.use_gtao = False
        scn.render.resolution_x = 1024
        scn.render.resolution_y = 640
        scn.render.resolution_percentage = 100
        scn.render.image_settings.file_format = "JPEG"
        scn.render.image_settings.quality = 92
        vts = [i.identifier for i in scn.view_settings.bl_rna.properties["view_transform"].enum_items]
        scn.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
        scn.view_settings.exposure = -0.30

        world = bpy.data.worlds.new("BSDayWorld")
        scn.world = world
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
            sky.sun_rotation = math.radians(215.0)
        wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

        sun_d = bpy.data.lights.new("BS_Sun", type="SUN")
        sun_d.energy = 4.2
        sun_d.color = (1.0, 0.95, 0.88)
        sun_d.angle = math.radians(1.0)
        sun_o = bpy.data.objects.new("BS_Sun", sun_d)
        bpy.context.collection.objects.link(sun_o)
        elev = math.radians(38.0)
        azim = math.radians(215.0)
        sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
        sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

        cam_d = bpy.data.cameras.new("BS_QA_Cam")
        cam_d.lens = float(shot["lens"])
        cam_d.clip_start = 0.08
        cam_d.clip_end = 1800.0
        cam_o = bpy.data.objects.new("BS_QA_Cam", cam_d)
        bpy.context.collection.objects.link(cam_o)
        scn.camera = cam_o

        fill_d = bpy.data.lights.new("BS_Fill", type="SUN")
        fill_d.energy = 1.3
        fill_d.color = (0.85, 0.92, 1.0)
        if hasattr(fill_d, "use_shadow"):
            fill_d.use_shadow = False
        fill_o = bpy.data.objects.new("BS_Fill", fill_d)
        bpy.context.collection.objects.link(fill_o)

        mid_x = 0.5 * (shot["cam_wx"] + shot["tgt_wx"])
        mid_z = 0.5 * (shot["cam_wz"] + shot["tgt_wz"])
        build_context(idx, ax, ay, az, mid_x, mid_z, shot["half"])

        # Import exported bus stops GLB at registration placement
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=GLB_PATH)
        new_objs = [o for o in bpy.data.objects if o not in before]
        for o in new_objs:
            if o.parent is None:
                o.location = Vector((0.0, 0.0, ay - exact_ay))
        print(f"[BSQA] shot={shot['name']} imported {len(new_objs)} objects", flush=True)

        # Import nearby existing landmarks (anchor/ground exact)
        if shot.get("context"):
            import_context_landmarks(set(shot["context"]), ax, ay, az, idx)

        cam_y = float(idx.hgt_at(shot["cam_wx"], shot["cam_wz"])) + float(shot["cam_h"])
        tgt_y = float(idx.hgt_at(shot["tgt_wx"], shot["tgt_wz"])) + float(shot["tgt_h"])
        c_pos = Vector((shot["cam_wx"] - ax, -(shot["cam_wz"] - az), cam_y - exact_ay))
        c_tgt = Vector((shot["tgt_wx"] - ax, -(shot["tgt_wz"] - az), tgt_y - exact_ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()

        out_jpg = os.path.join(OUT_DIR, shot["name"])
        scn.render.filepath = out_jpg
        print(f"[BSQA] starting render {out_jpg} engine={scn.render.engine} samples={getattr(scn.eevee,'taa_render_samples','n/a')}", flush=True)
        bpy.ops.render.render(write_still=True)
        print(f"[BSQA] render call returned", flush=True)
        print(f"[BSQA] rendered {out_jpg}")


if __name__ == "__main__":
    main()
