#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_garages_bins_qa.py -- Daylight eye-level (H=1.75 m) courtyard QA renderer
for Baunatal Red-Zone German Fertiggaragen, Muelltonnenboxen & Fahrrad-Anlehnbuegel
(bz_redzone_garages_bins_de).

Imports the exported compacted GLB, live FSB textured dark asphalt / pavement /
grass / kerb context, and adjacent existing landmarks.json apartment/civic blocks
around the chosen courtyard clusters, then renders 2 crisp 1400x860 JPEG views:
  - View 1: Z7 Theodor-Heuss-Allee South / Stadtmitte courtyard cluster (Z7):
            gb_garage_z7_tha_south (2-bay Fertiggarage with ribbed GarageDoorSteelDE),
            gb_bins_z7_tha_south (4-color Muelltonnenbox with blue/yellow/brown/dark-grey
            bins visible through 3D slats), gb_bikes_z7_tha_south (4 galvanized
            Fahrrad-Anlehnbuegel hoops), neighboring baunatal_stadtmitte_south_courtyards
            residential block and textured dark FSB asphalt road in context.
  - View 2: Z6 Rudolf-Diesel-Strasse mid courtyard cluster (Z6):
            gb_garage_z6_rd_mid (2-bay Fertiggarage), gb_bins_z6_rd_mid (4-color
            Muelltonnenbox), gb_bikes_z6_rd_mid (4 galvanized Fahrrad-Anlehnbuegel),
            neighboring rudolf_diesel_strasse_3_9 apartment block and textured FSB
            dark asphalt road in context.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_garages_bins/render_garages_bins_qa.py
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
MICROZONES_DIR = os.path.dirname(BASE_DIR)
REDZONE_DIR = os.path.dirname(MICROZONES_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_garages_bins"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_garages_bins_de.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "garages_bins_manifest.json")
PLAN_PATH = os.path.join(BASE_DIR, "garages_bins_plan.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
ALL_TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]
AX, AZ = 389.25, -222.55


def make_solid_mat(name, rgb, rough=0.84, spec=0.22):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    return m


def build_qamats():
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.27, 0.28, 0.30, 1.0), roughness=0.80, normal_strength=0.70,
    )
    m_asph.use_backface_culling = False
    # German prefabricated courtyard concrete/paving slabs (muted warm grey)
    m_pave = upk.make_polyhaven_pbr_mat(
        "QA_PavingFSB", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        tint=(0.78, 0.78, 0.76), roughness=0.88, normal_strength=0.70,
    )
    m_pave.use_backface_culling = False
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.32, 0.44, 0.23, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    m_kerb = make_solid_mat("QA_KerbFSB", (0.40, 0.39, 0.37), 0.84, 0.16)
    m_kerb.use_backface_culling = False
    return [m_asph, m_pave, m_grass, m_kerb]


def build_fsb_context(fsb, mats, ay, roi_box, tiles):
    rx0, rx1, rz0, rz1 = roi_box

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    nx = 72
    nz = 72
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.12)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)

    for ix, iz in tiles:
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
            if m not in (0, 2, 3, 7, 8, 9, 10, 12, 13):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            if m == 0:
                mi, zo = 0, 0.0
            elif m == 8:
                mi, zo = 3, -0.005
            elif m in (2, 3, 7, 12, 13):
                mi, zo = 1, -0.01
            elif m == 9:
                mi, zo = 2, -0.015
            else:
                continue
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

    mesh = bpy.data.meshes.new("GB_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("GB_QA_FSB", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


CTX_IMPORTED_OBJS = []


def import_context_glb(ent, ts, ay):
    rel = str(ent.get("glb", ""))
    path = os.path.join(LANDMARKS_GLB_DIR, rel)
    if not os.path.exists(path):
        path = os.path.join(LANDMARKS_GLB_DIR, "landmarks", os.path.basename(rel))
    if not os.path.exists(path):
        return False
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as ex:
        print(f"[QA] WARN import fail {ent.get('id')}: {ex}", flush=True)
        return False
    new_objs = [o for o in bpy.data.objects if o not in before]
    ax, az = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
    ga = ent.get("groundAnchor", True)
    if isinstance(ga, (list, tuple)) and len(ga) >= 2:
        gax, gaz = float(ga[0]), float(ga[1])
    else:
        gax, gaz = ax, az
    gy = float(ts.hgt_at(gax, gaz)) + float(ent.get("yOffset", 0.0))
    loc = Vector((ax - AX, -(az - AZ), gy - ay))
    yaw_rad = math.radians(float(ent.get("yawDeg", 0.0)))
    sc = float(ent.get("scale", 1.0))
    mat = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw_rad), "XYZ").to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
    for o in new_objs:
        if o.parent is None:
            o.matrix_world = mat @ o.matrix_world
    CTX_IMPORTED_OBJS.extend(new_objs)
    return True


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
            bpl.eevee.taa_render_samples = 24
        if hasattr(bpl.eevee, "use_shadows"):
            bpl.eevee.use_shadows = True
        if hasattr(bpl.eevee, "use_gtao"):
            bpl.eevee.use_gtao = True
    bpl.render.resolution_x = 1400
    bpl.render.resolution_y = 860
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 92
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.45

    world = bpy.data.worlds.new("GB_QA_World")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.70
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
        sky.sun_rotation = math.radians(220.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("GB_Sun", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("GB_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(39.0)
    azim = math.radians(218.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # Import exported compacted GLB
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            for ms in o.material_slots:
                if ms.material:
                    ms.material.use_backface_culling = False

    # Landmarks lookup for context buildings
    lm_path = os.path.join(LANDMARKS_GLB_DIR, "landmarks.json")
    lm = json.load(open(lm_path, "r", encoding="utf-8"))
    by_id = {str(e.get("id", "")): e for e in lm.get("buildings", [])}

    qamats = build_qamats()

    cam_d = bpy.data.cameras.new("GB_QA_Cam")
    cam_d.lens = 28.0
    cam_d.clip_start = 0.12
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("GB_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("GB_Fill", type="SUN")
    fill_d.energy = 0.85
    fill_d.color = (0.88, 0.94, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("GB_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def render_view(out_jpg, cam_w, tgt_w, ctx_ids, lens=28.0):
        for o in CTX_IMPORTED_OBJS:
            if o is not None:
                try:
                    bpy.data.objects.remove(o, do_unlink=True)
                except Exception:
                    pass
        CTX_IMPORTED_OBJS.clear()
        for o in list(bpy.data.objects):
            if o.name.startswith("GB_QA_FSB"):
                bpy.data.objects.remove(o, do_unlink=True)
        cx = 0.5 * (cam_w[0] + tgt_w[0])
        cz = 0.5 * (cam_w[2] + tgt_w[2])
        spread = max(abs(cam_w[0] - tgt_w[0]), abs(cam_w[2] - tgt_w[2]))
        half = max(44.0, spread * 1.40 + 24.0)
        roi = (cx - half, cx + half, cz - half, cz + half)
        ts_ctx = fsu.FSBSurfaceSampler(ALL_TILES, AX, AZ, roi=roi)
        build_fsb_context(ts_ctx, qamats, ay, roi, ALL_TILES)
        loaded = []
        for cid in ctx_ids:
            ent = by_id.get(cid)
            if ent is None:
                continue
            if import_context_glb(ent, ts_ctx, ay):
                loaded.append(cid)
        print(f"[QA] View {os.path.basename(out_jpg)} context GLBs: {loaded}", flush=True)

        cam_d.lens = lens
        c_pos = Vector((cam_w[0] - AX, -(cam_w[2] - AZ), cam_w[1] - ay))
        c_tgt = Vector((tgt_w[0] - AX, -(tgt_w[2] - AZ), tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}", flush=True)

    # View 1 (H=1.75 m eye-level): Z7 Theodor-Heuss-Allee South / Stadtmitte courtyard cluster
    # gb_garage_z7_tha_south at (801.8, 300.2) yaw=0, 2-bay Fertiggarage doors facing NORTH (-Z)
    # gb_bins_z7_tha_south at (810.5, 300.2) yaw=90, 4-color Muelltonnenbox doors facing WEST (-X)
    # gb_bikes_z7_tha_south at (797.0, 300.2) yaw=90, 4 galvanized Fahrrad-Anlehnbuegel
    # Camera stands on textured dark FSB asphalt road looking south at the full courtyard ensemble
    # backed by baunatal_stadtmitte_south_courtyards residential block (z >= 305).
    c1x, c1z = 802.0, 289.5
    ts1 = fsu.FSBSurfaceSampler(ALL_TILES, AX, AZ, roi=(c1x - 20, c1x + 20, c1z - 20, c1z + 20))
    eye1_y = float(ts1.hgt_at(c1x, c1z)) + 1.75
    render_view(
        os.path.join(OUT_DIR, "qa_garages_bins_view1_z7_tha_south_courtyard.jpg"),
        cam_w=(c1x, eye1_y, c1z),
        tgt_w=(802.5, 209.65, 298.0),
        ctx_ids=[
            "baunatal_stadtmitte_south_courtyards",
        ],
        lens=19.0,
    )

    # View 2 (H=1.75 m eye-level): Z6 Rudolf-Diesel-Strasse mid courtyard cluster
    # gb_garage_z6_rd_mid at (558.5, -152.8) yaw=90, 2-bay Fertiggarage doors facing WEST (-X)
    # gb_bins_z6_rd_mid at (553.0, -145.0) yaw=0, 4-color Muelltonnenbox doors facing SOUTH (+Z)
    # gb_bikes_z6_rd_mid at (554.0, -158.5) yaw=0, 4 galvanized Fahrrad-Anlehnbuegel
    # Camera stands on textured dark FSB asphalt road (x ~ 563.5) looking west at the cluster
    # backed by rudolf_diesel_strasse_3_9 apartment block (x 537..548, height 6.6 m).
    c2x, c2z = 563.8, -152.0
    ts2 = fsu.FSBSurfaceSampler(ALL_TILES, AX, AZ, roi=(c2x - 20, c2x + 20, c2z - 20, c2z + 20))
    eye2_y = float(ts2.hgt_at(c2x, c2z)) + 1.75
    render_view(
        os.path.join(OUT_DIR, "qa_garages_bins_view2_z6_rd_mid_courtyard.jpg"),
        cam_w=(c2x, eye2_y, c2z),
        tgt_w=(555.0, 211.9, -152.0),
        ctx_ids=[
            "rudolf_diesel_strasse_3_9",
        ],
        lens=19.0,
    )

if __name__ == "__main__":
    main()
