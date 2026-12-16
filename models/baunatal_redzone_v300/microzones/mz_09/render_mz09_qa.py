#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz09_qa.py -- Daylight QA renderer for MZ-09 (bz_mz09_altenritter_nmid).
Imports exported compacted GLB, live FSB road/terrain context (asphalt m0,
sidewalk/footpath m9), adjacent existing streetscape GLB (bz_z2_streetscape_overpass)
and native tree LOD1 proxies, then renders 2 crisp driver eye-level daylight QA
views (1280x800 JPEG) to scratch/qa_mz09/.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_09/render_mz09_qa.py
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz09"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz09_altenritter_nmid.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz09_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [(400, 398), (401, 398)]
AX, AZ = 440.6, -740.9
OLD_GLB = os.path.join(LANDMARKS_GLB_DIR, "landmarks", "bz_z2_streetscape_overpass.glb")
OLD_AX, OLD_AZ = 475.0, -700.0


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
        base_color_factor=(0.22, 0.23, 0.25, 1.0), roughness=0.80, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    m_path = make_solid_mat("QA_SidewalkFSB", (0.345, 0.335, 0.315), 0.86, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.42, 0.56, 0.30, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_path, m_grass]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 295.0, 575.0, -795.0, -660.0
    nx, nz = 94, 46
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
            if m not in (0, 9):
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

    mesh = bpy.data.meshes.new("MZ09_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ09_QA_FSB", mesh))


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
            bpl.eevee.taa_render_samples = 12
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

    world = bpy.data.worlds.new("MZ09DayWorld")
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
        sky.sun_elevation = math.radians(36.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(220.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ09_Sun", type="SUN")
    sun_d.energy = 4.8
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ09_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(36.0); azim = math.radians(220.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import our exported compacted GLB
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 1b) Adjacent existing streetscape context (old GLB authored at ground ~211.04)
    # Old entry in landmarks.json has groundAnchor=True (median -> floats +4.4m in engine),
    # so place it at its authored road-level base (local y=0 corresponds to anchor ~211.04).
    if os.path.exists(OLD_GLB):
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=OLD_GLB)
            new_objs = [o for o in bpy.data.objects if o not in before]
            old_anchor_y = 211.04
            dx = OLD_AX - AX
            # Blender imported local y = -(wz - OLD_AZ); desired local y relative to our AX/AZ anchor:
            # desired blender local coords = (wx - AX, -(wz - AZ), wy - ay)
            # imported has (wx - OLD_AX, -(wz - OLD_AZ), wy - old_anchor_y)
            # => translate x by (OLD_AX - AX), y by -(OLD_AZ - AZ) = (AZ - OLD_AZ), z by (old_anchor_y - ay)
            T = Matrix.Translation((dx, -(OLD_AZ - AZ), old_anchor_y - ay))
            for o in new_objs:
                if o.parent is None:
                    o.matrix_world = T @ o.matrix_world
        except Exception as e:
            print("[QA] old GLB import failed:", e)

    # 2) FSB road/terrain context
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(295.0, 575.0, -795.0, -660.0))
    build_context(ts_ctx, ay)

    # 3) Native tree LOD1 proxies: our mz09_tree_* + nearest nearby z2 trees
    tree_specs = list(man.get("tree_instances", []))
    lm_path = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
    extra_trees = []
    try:
        with open(lm_path, "r", encoding="utf-8") as f:
            lm = json.load(f)
        for b in lm.get("buildings", []):
            bid = str(b.get("id", ""))
            glb = str(b.get("glb", ""))
            if ("tree_" in glb or "_tree_" in bid) and "mz24" not in bid and "mz22" not in bid and "mz36" not in bid:
                tx, tz = float(b.get("x", 0)), float(b.get("z", 0))
                if 305.0 <= tx <= 565.0 and -785.0 <= tz <= -670.0:
                    extra_trees.append({
                        "glb": glb, "x": tx, "z": tz,
                        "yOffset": b.get("yOffset", -0.06),
                        "yawDeg": b.get("yawDeg", 0.0),
                        "scale": b.get("scale", 0.85),
                    })
    except Exception as e:
        print("[QA] tree context error:", e)
    # Keep render memory/time bounded under drivesim-run cgroup caps: nearest 22 context trees
    extra_trees.sort(key=lambda t: (t["x"] - 440.0) ** 2 + (t["z"] + 740.0) ** 2)
    tree_specs.extend(extra_trees[:22])

    for te in tree_specs:
        tname = os.path.basename(str(te.get("glb", "")))
        tpath = os.path.join(LANDMARKS_GLB_DIR, tname)
        if not os.path.exists(tpath):
            tpath = os.path.join(LANDMARKS_GLB_DIR, "landmarks", tname)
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
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", -0.06))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 0.85)), 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat_t @ o.matrix_world

    # 4) Camera & fill light
    cam_d = bpy.data.cameras.new("MZ09_QA_Cam")
    cam_d.lens = 24.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ09_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ09_Fill", type="SUN")
    fill_d.energy = 1.3
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ09_Fill", fill_d)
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

    # View 1: Driver eye-level (H=1.75m) on Altenritter Str. looking EAST toward footbridge,
    # north curb/footpath, NE houses N4/N5 & bus-stop pad
    z_cam1 = ts_ctx.hgt_at(330.0, -749.5)
    render_view(
        os.path.join(OUT_DIR, "qa_mz09_view1_altenritter_east.jpg"),
        cam_pos_w=(330.0, z_cam1 + 1.75, -749.5),
        cam_tgt_w=(482.0, z_cam1 + 2.2, -728.5),
        lens=27.0,
    )
    # View 2: Driver eye-level (H=1.75m) on KSV south lane looking WNW toward
    # central house C1, spur lane, W block houses & north bank retaining wall
    z_cam2 = ts_ctx.hgt_at(470.0, -697.0)
    render_view(
        os.path.join(OUT_DIR, "qa_mz09_view2_central_houses.jpg"),
        cam_pos_w=(470.0, z_cam2 + 1.75, -697.0),
        cam_tgt_w=(424.0, z_cam2 + 3.2, -692.5),
        lens=25.0,
    )
    # View 3: Driver eye-level looking NORTH-EAST from Altenritter west toward W-block pocket curbs
    # (extra diagnostic view, saved alongside for verification; main deliverables are view1 & view2)


if __name__ == "__main__":
    main()
