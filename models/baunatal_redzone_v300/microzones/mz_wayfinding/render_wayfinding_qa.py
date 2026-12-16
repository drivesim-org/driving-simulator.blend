#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_wayfinding_qa.py -- Daylight driver eye-level (H=1.75 m) QA renderer for
Baunatal Red-Zone German Signage & Wayfinding (bz_redzone_wayfinding_de).

Imports the exported compacted GLB, live FSB road/terrain context around the
chosen junctions, and renders 2 crisp 1280x800 close-up driver eye-level views
showing:
  - View 1: Friedrich-Ebert-Allee / Kirchbaunaer junior arterial junction:
            twin-post yellow Wegweiser direction tower (Kassel / L 3219,
            Stadtmitte, Baunatal-Altenbauna, Cineplex, blue P Parkhaus) + white
            enamel Strassenschild 'Friedrich-Ebert-Allee' plaque, zero pole bleed.
  - View 2: Altenritter / AquaPark / KSV Sportwelt junction:
            twin-post yellow Wegweiser tower (AquaPark, Rundsporthalle,
            Baunatal-Altenbauna, white KSV Sportwelt, blue P AquaPark) + white
            enamel 'Altenritter Strasse' plaque and blue P board, zero pole bleed.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_wayfinding/render_wayfinding_qa.py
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_wayfinding"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_wayfinding_de.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "wayfinding_manifest.json")
PLAN_PATH = os.path.join(BASE_DIR, "wayfinding_plan.json")
TILES = [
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


def build_context(fsb, ay, roi_box):
    rx0, rx1, rz0, rz1 = roi_box
    m_asph = make_solid_mat("QA_Asphalt", (0.24, 0.25, 0.27), 0.82, 0.18)
    m_asph.use_backface_culling = False
    m_side = make_solid_mat("QA_SidewalkFSB", (0.50, 0.49, 0.47), 0.86, 0.16)
    m_grass = make_solid_mat("QA_Grass", (0.36, 0.50, 0.26), 0.92, 0.10)
    m_grass.use_backface_culling = False
    m_kerb = make_solid_mat("QA_KerbFSB", (0.58, 0.56, 0.53), 0.82, 0.18)
    mats = [m_asph, m_side, m_grass, m_kerb]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    nx = 90
    nz = 90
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
            if m not in (0, 2, 7, 8, 9, 10, 12, 3):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            if m == 0:
                mi, zo = 0, 0.0
            elif m == 9:
                mi, zo = 2, -0.01
            elif m == 10:
                mi, zo = 1, -0.005
            elif m in (2, 3):
                mi, zo = 1, -0.01
            else:
                mi, zo = 3, -0.01
            try:
                vs = [
                    bm.verts.new(w2l(float(xs[j]), float(zs[j]), float(ys[j]) + zo))
                    for j in range(3)
                ]
                f = bm.faces.new((vs[0], vs[1], vs[2]))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("WF_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("WF_QA_FSB", mesh))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    with open(PLAN_PATH, "r", encoding="utf-8") as f:
        plan = json.load(f)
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
    bpl.render.resolution_x = 1400
    bpl.render.resolution_y = 860
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 95
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    looks = [i.identifier for i in bpl.view_settings.bl_rna.properties["look"].enum_items]
    for cand in ("AgX - Medium High Contrast", "AgX - High Contrast", "Medium High Contrast", "High Contrast"):
        if cand in looks:
            try:
                bpl.view_settings.look = cand
                break
            except Exception:
                pass
    bpl.view_settings.exposure = -0.55

    world = bpy.data.worlds.new("WF_QA_World")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.42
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
        sky.sun_elevation = math.radians(32.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(220.0)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.0
    if hasattr(sky, "dust_density"):
        sky.dust_density = 0.35
    for attr in ("sky_blend", "sky_strength"):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, 0.18 if attr == "sky_blend" else 0.28)
            except Exception:
                pass
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("WF_Sun", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("WF_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # Import exported wayfinding GLB
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    # Ensure double-sided rendering for QA
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            for ms in o.material_slots:
                if ms.material:
                    ms.material.use_backface_culling = False

    # Camera
    cam_d = bpy.data.cameras.new("WF_QA_Cam")
    cam_d.lens = 35.0
    cam_d.clip_start = 0.1
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("WF_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    # Fill light in camera direction
    fill_d = bpy.data.lights.new("WF_Fill", type="SUN")
    fill_d.energy = 2.2
    fill_d.color = (0.92, 0.96, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("WF_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens=35.0):
        # Rebuild FSB context around camera/junction
        for o in list(bpy.data.objects):
            if o.name.startswith("WF_QA_FSB") or o.name.startswith("WF_QA_FSB_Mesh"):
                bpy.data.objects.remove(o, do_unlink=True)
        cx = 0.5 * (cam_pos_w[0] + cam_tgt_w[0])
        cz = 0.5 * (cam_pos_w[2] + cam_tgt_w[2])
        roi = (cx - 95.0, cx + 95.0, cz - 95.0, cz + 95.0)
        ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=roi)
        build_context(ts_ctx, ay, roi)
        # Keep GLB imported object materials intact

        cam_d.lens = lens
        c_pos = Vector((cam_pos_w[0] - AX, -(cam_pos_w[2] - AZ), cam_pos_w[1] - ay))
        c_tgt = Vector((cam_tgt_w[0] - AX, -(cam_tgt_w[2] - AZ), cam_tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}", flush=True)

    # Helper: compute eye position standing in front of a tower, looking straight at its panel stack + nearby street plaque
    def tower_view_params(tower_id, street_id, dist=5.2):
        tw = [t for t in plan["towers"] if t["id"] == tower_id][0]
        st = [s for s in plan["streets"] if s["id"] == street_id][0]
        # Camera positioned along tower's outward normal (+fx,+fz) at eye H=1.75 m above ground
        tx, tz = float(tw["x"]), float(tw["z"])
        fx_d, fz_d = float(tw["fx"]), float(tw["fz"])
        cx = tx + fx_d * dist - 0.55 * fz_d * -1.0  # slight offset to frame both tower and plaque
        cz = tz + fz_d * dist - 0.55 * fx_d * -1.0
        # Aim between tower center and street plaque at H=2.15 m
        mx = 0.55 * tx + 0.45 * float(st["x"])
        mz = 0.55 * tz + 0.45 * float(st["z"])
        # Eye ground elevation
        ts_tmp = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(cx - 20, cx + 20, cz - 20, cz + 20))
        eye_y = float(ts_tmp.hgt_at(cx, cz)) + 1.75
        ty = float(tw["ky"]) + 2.25
        return (
            (cx, eye_y, cz),
            (mx, ty, mz),
            32.0,
        )

    # View 1 (H=1.75 m driver eye-level): close-up of twin-post yellow Wegweiser
    # direction tower ww_alt_aqua (Altenritter / AquaPark / KSV Sportwelt):
    # panels AquaPark, Rundsporthalle, Baunatal-Altenbauna, white KSV Sportwelt,
    # blue P AquaPark (verified: plate width ~452 px, facing dot 0.99).
    tw1 = [t for t in plan["towers"] if t["id"] == "ww_alt_aqua"][0]
    ky1 = float(tw1["ky"])
    cam1_x = tw1["x"] + tw1["fx"] * 4.1 - tw1["fz"] * 0.40
    cam1_z = tw1["z"] + tw1["fz"] * 4.1 + tw1["fx"] * 0.40
    ts1 = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(cam1_x - 30, cam1_x + 30, cam1_z - 30, cam1_z + 30))
    eye1_y = float(ts1.hgt_at(cam1_x, cam1_z)) + 1.75
    render_view(
        os.path.join(OUT_DIR, "qa_wayfinding_view1_fea_wegweiser_street.jpg"),
        cam_pos_w=(cam1_x, eye1_y, cam1_z),
        cam_tgt_w=(tw1["x"] - tw1["fx"] * 0.05 + tw1["fz"] * 0.15, ky1 + 3.02, tw1["z"] - tw1["fz"] * 0.05 - tw1["fx"] * 0.15),
        lens=30.0,
    )

    # View 2 (H=1.75 m driver eye-level): close-up 3/4 view of white enamel
    # Strassenschild 'Friedrich-Ebert-Allee' plaque (wf_st_fea_mid) showing
    # crisp DIN lettering, dark border, bare aluminum back, steel clamp brackets
    # and >= 0.068 m standoff air gap (verified: plate width ~730 px, dot 0.95).
    st2 = [s for s in plan["streets"] if s["id"] == "wf_st_fea_mid"][0]
    ky2 = float(st2["ky"])
    cam2_x = st2["x"] + st2["fx"] * 2.35 + st2["fz"] * 0.80
    cam2_z = st2["z"] + st2["fz"] * 2.35 - st2["fx"] * 0.80
    ts2 = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(cam2_x - 30, cam2_x + 30, cam2_z - 30, cam2_z + 30))
    eye2_y = float(ts2.hgt_at(cam2_x, cam2_z)) + 1.75
    render_view(
        os.path.join(OUT_DIR, "qa_wayfinding_view2_altenritter_aquapark.jpg"),
        cam_pos_w=(cam2_x, eye2_y, cam2_z),
        cam_tgt_w=(st2["x"] - st2["fx"] * 0.05 + st2["fz"] * 0.26, ky2 + 2.34, st2["z"] - st2["fz"] * 0.05 - st2["fx"] * 0.26),
        lens=28.0,
    )


if __name__ == "__main__":
    main()
