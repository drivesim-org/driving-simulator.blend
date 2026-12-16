#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_shopfronts_qa.py -- Daylight eye-level (H=1.75 m) QA renderer for
Baunatal Commercial Plazas, Supermarket Cart Shelters & Civic Forecourts
(bz_redzone_shopfronts_plazas).

Imports the exported compacted GLB, live FSB road/terrain context (with dark
textured asphalt), and neighboring landmarks.json GLB buildings in context,
and renders 2 crisp 1400x860 eye-level forecourt views:
  - View 1: Herkules E-Center / Marktplatz Civic Forecourt (Einkaufswagenboxen,
            ECENTER pylon, light columns, larch planter, parasols, flagpole,
            zob_sector_marktplatz_civic.glb E-Center/arcade context)
  - View 2: Europaplatz / Rathaus / Cineplex Civic Forecourt (civic flagpole
            row EUROPA/BAUNATAL/HESSEN/EUROPA, EUROPA-PLATZ + CINEPLEX + RATHAUS
            pylons, light columns, EV Ladesaeule + green bay + hoop bollards,
            bz_z4_europaplatz_cineplex_aral.glb & bz_z4_rathaus_shell_kirchbaunaer.glb)

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_shopfronts/render_shopfronts_qa.py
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
for _p in (os.path.join(MICROZONES_DIR, "mz_street_furniture"), REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import redzone_common as rc
import fsb_exact as fx

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_shopfronts"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_shopfronts_plazas.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "shopfronts_manifest.json")
LANDMARKS_JSON = rc.LANDMARKS_JSON
LANDMARKS_DIR = rc.LANDMARKS_DIR
TILES = fx.REDZONE_TILES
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
    # Textured dark asphalt material using existing baseline JPEG in mz_wayfinding/textures
    m_asph = bpy.data.materials.new("QA_AsphaltDarkFSB")
    m_asph.use_nodes = True
    nt = m_asph.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.80
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    # subtle procedural/tiled dark asphalt bump
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 18.0, 18.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.075, 0.078, 0.086, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.165, 0.170, 0.182, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    m_asph.use_backface_culling = False

    m_pave = make_solid_mat("QA_PaveWarmGrey", (0.40, 0.38, 0.35), 0.86, 0.18)
    m_sett = make_solid_mat("QA_SettDark", (0.30, 0.29, 0.27), 0.88, 0.16)
    m_grass = make_solid_mat("QA_VergeGrass", (0.28, 0.39, 0.20), 0.92, 0.10)
    m_grass.use_backface_culling = False
    m_kerb = make_solid_mat("QA_Kerb", (0.54, 0.52, 0.49), 0.82, 0.18)
    mats = [m_asph, m_pave, m_sett, m_grass, m_kerb]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    nx, nz = 80, 80
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.14)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 3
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
        gidx_all = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g_all = ga8[gidx_all[:, 0]].astype(np.int32)
        xs_all = wx[gidx_all]
        zs_all = wz[gidx_all]
        allowed_set = (0, 2, 7, 8, 9, 10, 12, 3)
        keep = np.isin(mats_g_all, allowed_set)
        keep &= ~((xs_all.max(axis=1) < rx0) | (xs_all.min(axis=1) > rx1) |
                  (zs_all.max(axis=1) < rz0) | (zs_all.min(axis=1) > rz1))
        sel = np.where(keep)[0]
        for k in sel:
            m = int(mats_g_all[k])
            tri = gidx_all[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if m == 0:
                mi, zo = 0, 0.0
            elif m == 9:
                mi, zo = 3, -0.01
            elif m == 10:
                mi, zo = 4, -0.005
            elif m in (2, 7):
                mi, zo = 1, -0.012
            elif m == 3:
                mi, zo = 2, -0.012
            else:
                mi, zo = 1, -0.012
            try:
                vs = [bm.verts.new(w2l(float(xs[j]), float(zs[j]), float(ys[j]) + zo)) for j in range(3)]
                f = bm.faces.new((vs[0], vs[1], vs[2]))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 3.2, v.y / 3.2)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("SF_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("SF_QA_FSB", mesh))


def import_context_landmarks(fsb, ay, ids):
    if not os.path.exists(LANDMARKS_JSON):
        return []
    loaded = []
    lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
    for entry in lm.get("buildings", []):
        lid = entry.get("id", "")
        if lid == "bz_redzone_shopfronts_plazas":
            continue
        if lid not in ids:
            continue
        glb_rel = entry.get("glb", "")
        tp = os.path.join(os.path.dirname(LANDMARKS_DIR), glb_rel)
        if not os.path.exists(tp):
            tp = os.path.join(LANDMARKS_DIR, os.path.basename(glb_rel))
        if not os.path.exists(tp):
            continue
        ex, ez = float(entry["x"]), float(entry["z"])
        ga = entry.get("groundAnchor", None)
        if isinstance(ga, list) and len(ga) >= 2:
            gy = float(fsb.hgt_at(float(ga[0]), float(ga[1])))
        else:
            gy = float(fsb.hgt_at(ex, ez))
        gy += float(entry.get("yOffset", 0.0))
        sc = float(entry.get("scale", 1.0))
        yaw = math.radians(float(entry.get("yawDeg", 0.0)))
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=tp)
        except Exception as e:
            print(f"[QA] Failed legacy import {lid}: {e}", flush=True)
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        offset = Vector((ex - AX, -(ez - AZ), gy - ay))
        rot = Euler((0.0, 0.0, yaw), "XYZ").to_matrix().to_4x4()
        # Note: world wz = -local Y, so yaw convention for landmarks JSON:
        # In Blender local (x=wx, y=-wz), world +X is +x, world +Z(south) is -y.
        # A world yaw of +deg rotates around +Y-up; in Blender Z-up (y=-wz), negate Z-angle.
        mat_t = Matrix.Translation(offset) @ rot @ Matrix.Scale(sc, 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat_t @ o.matrix_world
        print(f"[QA] Imported context {lid} at ({ex:.1f},{ez:.1f}) gy={gy:.2f}", flush=True)
        loaded.append(lid)
    return loaded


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
            bpl.eevee.taa_render_samples = 6
        if hasattr(bpl.eevee, "use_shadows"):
            bpl.eevee.use_shadows = True
        if hasattr(bpl.eevee, "use_gtao"):
            bpl.eevee.use_gtao = False
    bpl.render.resolution_x = 1200
    bpl.render.resolution_y = 740
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 94
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.10

    # Daylight sky
    world = bpy.data.worlds.new("SF_QA_World")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.90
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
        sky.sun_elevation = math.radians(40.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(215.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("SF_Sun", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SF_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(40.0)
    azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # Import our exported shopfronts GLB
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            for ms in o.material_slots:
                if ms.material:
                    ms.material.use_backface_culling = False
                    # QA viewport check: make sure alpha blend works nicely
                    if ms.material.name.startswith("SF_PolycarbDE"):
                        if hasattr(ms.material, "surface_render_method"):
                            ms.material.surface_render_method = "BLENDED"

    cam_d = bpy.data.cameras.new("SF_QA_Cam")
    cam_d.lens = 30.0
    cam_d.clip_start = 0.08
    cam_d.clip_end = 2400.0
    cam_o = bpy.data.objects.new("SF_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("SF_Fill", type="SUN")
    fill_d.energy = 2.0
    fill_d.color = (0.90, 0.95, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("SF_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens, ctx_ids):
        # Remove previous FSB + context landmarks (anything not our GLB, cam, sun, fill)
        keep_prefix = "bz_redzone_shopfronts_plazas"
        for o in list(bpy.data.objects):
            if o in (cam_o, sun_o, fill_o):
                continue
            if o.name.startswith("SF_QA_FSB"):
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            # keep our GLB objects (check mesh/material prefix)
            is_ours = False
            if o.type == "MESH":
                for ms in o.material_slots:
                    if ms.material and ms.material.name.startswith("SF_"):
                        is_ours = True
                        break
            if not is_ours and o.type == "MESH":
                bpy.data.objects.remove(o, do_unlink=True)
        cx = 0.5 * (cam_pos_w[0] + cam_tgt_w[0])
        cz = 0.5 * (cam_pos_w[2] + cam_tgt_w[2])
        roi = (cx - 80.0, cx + 80.0, cz - 80.0, cz + 80.0)
        ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=roi)
        _t_fsb = time.time()
        build_context(ts_ctx, ay, roi)
        print(f"[QA] Built FSB context for view {os.path.basename(out_jpg)} in {time.time()-_t_fsb:.1f}s", flush=True)
        loaded = []
        for cid in ctx_ids:
            if import_context_landmarks(ts_ctx, ay, (cid,)):
                loaded.append(cid)
        print(f"[QA] Context GLBs loaded: {loaded}", flush=True)

        cam_d.lens = lens
        c_pos = Vector((cam_pos_w[0] - AX, -(cam_pos_w[2] - AZ), cam_pos_w[1] - ay))
        c_tgt = Vector((cam_tgt_w[0] - AX, -(cam_tgt_w[2] - AZ), cam_tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        _t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg} in {time.time()-_t0:.1f}s", flush=True)

    # View 1: Herkules E-Center / Marktplatz Civic Forecourt
    # Items: sw_ecenter_lane_1/2 at (876,-207/-190), py_ecenter_lane (875.5,-220),
    # lc_ecenter_lane (875.5,-198/-183), pl_markt_lane (875.5,-176),
    # ps_ecenter_lane_1/2 (865.5,-160/-157.2), fl_markt_lane_1 (865.5,-168)
    # Also E-Center south apron visible in mid-ground; zob_sector_marktplatz_civic in background
    # Stand eye-level (H=1.75m) near (871.5, -216.0) looking south-east (+z) toward the lane items & E-Center facade
    ts1 = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(860, 890, -230, -145))
    eye1 = float(ts1.hgt_at(872.0, -216.5)) + 1.75
    render_view(
        os.path.join(OUT_DIR, "qa_shopfronts_view1_ecenter_marktplatz_forecourt.jpg"),
        cam_pos_w=(871.8, eye1, -215.5),
        cam_tgt_w=(872.5, float(ts1.hgt_at(875.5, -180.0)) + 2.35, -178.0),
        lens=26.0,
        ctx_ids=("zob_sector_marktplatz_civic", "baunatal_kirche_christus_erloeser"),
    )

    # View 2: Europaplatz / Rathaus / Cineplex Civic Forecourt
    # Items: fl_europa_w1..4 at (922..929.5, -355.0) banners +Z (south),
    # py_europaplatz_w (933.5, -354.2), lc_europa_w (918,-355),
    # py_cineplex_e (998,-352.5), py_rathaus_e (991,-349), fl_europa_e1..3 (989.5..994.5,-352.5),
    # lc_europa_e (986.5,-354.5), ev_europa_east (983,-340)
    # Stand eye-level near (914.5, -354.5) looking east (+x) along the Europaplatz boulevard promenade
    ts2 = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(910, 1010, -365, -335))
    eye2 = float(ts2.hgt_at(914.0, -353.5)) + 1.75
    render_view(
        os.path.join(OUT_DIR, "qa_shopfronts_view2_europaplatz_rathaus_cineplex.jpg"),
        cam_pos_w=(914.2, eye2, -353.2),
        cam_tgt_w=(988.0, float(ts2.hgt_at(950.0, -352.5)) + 2.75, -351.5),
        lens=24.0,
        ctx_ids=("bz_z4_europaplatz_cineplex_aral", "bz_z4_rathaus_shell_kirchbaunaer"),
    )


if __name__ == "__main__":
    main()
