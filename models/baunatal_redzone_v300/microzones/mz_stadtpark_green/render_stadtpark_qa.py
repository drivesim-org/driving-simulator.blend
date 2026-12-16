#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_stadtpark_qa.py -- Daylight eye-level (H = 1.75 m) scenic QA renderer
for Baunatal Stadtpark Green Corridors (bz_redzone_stadtpark_paths).

Imports the exported compacted GLB at its exact game anchor (715.0, 0.0),
builds live FSB terrain/road context around each camera view, loads neighboring
landmarks.json buildings & native tree_*_lod1.glb trees in context, and renders
2 crisp eye-level (H = 1.75 m) scenic park-from-roadside views (1280x720 JPEG):

  View 1: Stadtpark East Promenade & Swale - eye level on west promenade edge
          looking east-northeast across the curved Wassergebundene Decke gravel
          promenade, roofed 'Stadtpark Baunatal' Schaukasten, timber footbridge
          & railings over the swale, perennial bed, reed strips, shrubs,
          anthracite Pollerleuchten, and neighboring Altenritter buildings
          (bz_mz16_altenritter_north_detail, bz_mz19_altenbauna_sw) + trees.

  View 2: Friedrich-Ebert-Allee North Park Strip - eye level on south-east path
          looking west across bench + waste bin, roofed Schaukasten, curved
          gravel paths, timber footbridge br_fea_north_swale with railings,
          perennial bed, reed strips, conifer/birch park trees, and neighboring
          UF2 civic buildings (uf2_fea_west_heroes, uf2_fea_west_residential).

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_stadtpark_green/render_stadtpark_qa.py

Strictly ASCII / English identifiers (zero Cyrillic).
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
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_stadtpark_green"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_stadtpark_paths.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "stadtpark_manifest.json")
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]

FMT = "JPEG"
sample_tmp = ""


def make_solid_mat(name, rgb, rough=0.86, spec=0.18):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    return m


def build_fsb_terrain(ax, ay, az, roi):
    rx0, rx1, rz0, rz1 = roi
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.36, 0.37, 0.39, 1.0), roughness=0.80, normal_strength=0.65,
        max_dim=512)
    m_asph.use_backface_culling = False
    m_paver = upk.make_polyhaven_pbr_mat(
        "QA_Paving", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg",
        "rectangular_paving_rough.jpg", tint=(1.05, 1.18, 1.38),
        roughness=0.86, normal_strength=0.72, max_dim=512)
    m_paver.use_backface_culling = False
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_ParkGrass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.42, 0.56, 0.30, 1.0), roughness=0.93, normal_strength=0.55,
        max_dim=512)
    m_grass.use_backface_culling = False
    m_kerb = make_solid_mat("QA_Kerb", (0.30, 0.29, 0.27), 0.84, 0.14)
    m_kerb.use_backface_culling = False
    mats = [m_asph, m_paver, m_grass, m_kerb]

    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Smooth base terrain grid (FSB bilinear heights)
    nx = max(28, min(64, int((rx1 - rx0) / 5.0) + 1))
    nz = max(28, min(64, int((rz1 - rz0) / 5.0) + 1))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = []
    for z in gz:
        row = []
        for x in gx:
            hy = float(fsb_tmp_hgt(float(x), float(z))) - 0.06
            row.append(bm.verts.new(w2l(float(x), float(z), hy)))
        gv.append(row)
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x / 3.5, v.y / 3.5)

    # Vectorized explicit FSB ground triangles (asphalt, paving, kerbs, verges) in ROI
    n_tris = 0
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
        mask_m = np.isin(mats_g, [0, 2, 3, 7, 8, 9, 10, 12, 13])
        sel = np.where(mask_m)[0]
        if len(sel) == 0:
            continue
        tri = gidx[sel]
        in_roi = (
            (wx[tri].max(axis=1) >= rx0) & (wx[tri].min(axis=1) <= rx1)
            & (wz[tri].max(axis=1) >= rz0) & (wz[tri].min(axis=1) <= rz1)
        )
        sel = sel[in_roi]
        n_tris += len(sel)
        print(f"[QA] tile ({ix},{iz}): {len(sel)} FSB tris in ROI", flush=True)
        for k in sel:
            m = int(mats_g[k])
            tt = gidx[k]
            xs, ys, zs = wx[tt], wy[tt], wz[tt]
            if m == 0:
                mi, zo = 0, 0.0
            elif m == 8:
                mi, zo = 3, 0.004
            elif m in (2, 3, 7, 12, 13):
                mi, zo = 1, 0.002
            elif m == 9:
                mi, zo = 2, -0.012
            else:
                mi, zo = 1, -0.008
            try:
                vs = [bm.verts.new(w2l(float(xs[j]), float(zs[j]), float(ys[j]) + zo)) for j in range(3)]
                f = bm.faces.new((vs[0], vs[1], vs[2]))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)
            except ValueError:
                pass
    print(f"[QA] FSB terrain total ROI tris={n_tris}", flush=True)

    mesh = bpy.data.meshes.new("SP_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("SP_QA_FSB", mesh)
    bpy.context.collection.objects.link(obj)
    return obj


# Global tile height sampler for base terrain
_TILE_HGT = {}


def load_tile_hgts():
    _TILE_HGT.clear()
    for ix, iz in TILES:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        n = int(hdr.get("terrainN", 101))
        tmin = float(hdr.get("terrainMin", hdr["yBase"]))
        tsc = float(hdr.get("terrainScale", 0.04))
        hgt = (tmin + fsu._decode_section(payload, secs["hgt"]).astype(np.float64) * tsc).reshape(n, n)
        _TILE_HGT[(ix, iz)] = (tcx - 250.0, tcz - 250.0, 500.0, n, hgt)


def fsb_tmp_hgt(wx, wz):
    ix = int(math.floor(wx / 500.0)) + 400
    iz = int(math.floor(wz / 500.0)) + 400
    tile = _TILE_HGT.get((ix, iz))
    if tile is None:
        return 211.0
    x0, z0, size, n, h = tile
    step = size / (n - 1)
    fx_ = max(0.0, min(n - 1.0001, (wx - x0) / step))
    fz_ = max(0.0, min(n - 1.0001, (wz - z0) / step))
    i, j = int(math.floor(fx_)), int(math.floor(fz_))
    tx, tz = fx_ - i, fz_ - j
    h00, h10 = float(h[j, i]), float(h[j, i + 1])
    h01, h11 = float(h[j + 1, i]), float(h[j + 1, i + 1])
    if tx + tz <= 1.0:
        return h00 + (h10 - h00) * tx + (h01 - h00) * tz
    return h11 + (h01 - h11) * (1.0 - tx) + (h10 - h11) * (1.0 - tz)


def resolve_glb_path(ent):
    rel = str(ent.get("glb", ""))
    p = os.path.join(LANDMARKS_GLB_DIR, rel)
    if os.path.exists(p):
        return p
    p2 = os.path.join(LANDMARKS_GLB_DIR, "landmarks", os.path.basename(rel))
    if os.path.exists(p2):
        return p2
    p3 = os.path.join(LANDMARKS_GLB_DIR, os.path.basename(rel))
    if os.path.exists(p3):
        return p3
    return None


def import_glb_entry(ent, ax, ay, az, scale_override=None):
    path = resolve_glb_path(ent)
    if not path:
        return []
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        print(f"[QA] WARN import {ent.get('id')}: {e}", flush=True)
        return []
    new_objs = [o for o in bpy.data.objects if o not in before]
    ex, ez = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
    ga = ent.get("groundAnchor", True)
    if isinstance(ga, (list, tuple)) and len(ga) >= 2:
        gax, gaz = float(ga[0]), float(ga[1])
    else:
        gax, gaz = ex, ez
    gy = float(fsb_tmp_hgt(gax, gaz)) + float(ent.get("yOffset", 0.0))
    loc = Vector((ex - ax, -(ez - az), gy - ay))
    yaw_rad = math.radians(float(ent.get("yawDeg", 0.0)))
    sc = float(scale_override if scale_override is not None else ent.get("scale", 1.0))
    mat = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw_rad), "XYZ").to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
    for o in new_objs:
        if o.parent is None:
            o.matrix_world = mat @ o.matrix_world
    return new_objs


def main():
    views = (1, 2)
    for a in sys.argv[1:]:
        if a.startswith("--view="):
            v = int(a.split("=", 1)[1])
            views = (v,) if v in (1, 2) else (1, 2)
    os.makedirs(OUT_DIR, exist_ok=True)
    t_start = time.time()
    load_tile_hgts()
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, ay, az = float(man["anchor_xz"][0]), float(man["anchor_y"]), float(man["anchor_xz"][1])
    print(f"[QA] anchor=({ax},{ay:.3f},{az})", flush=True)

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
    bpl.render.resolution_y = 720
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 92
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.35

    # Daylight sky + sun (fast Nishita sky when available, flat daylight fallback)
    world = bpy.data.worlds.new("SP_QA_World")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.62
    try:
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
    except Exception:
        bg.inputs["Color"].default_value = (0.45, 0.64, 0.90, 1.0)
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("SP_Sun", type="SUN")
    sun_d.energy = 3.9
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SP_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    fill_d = bpy.data.lights.new("SP_Fill", type="SUN")
    fill_d.energy = 1.3
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("SP_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    # Import our exported Stadtpark GLB
    print("[QA] importing exported stadtpark GLB...", flush=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            for ms in o.material_slots:
                if ms.material:
                    mat = ms.material
                    mat.use_backface_culling = False
                    mname = (mat.name or "").lower()
                    if "mask" in mname or "perennial" in mname or "reed" in mname or "shrub" in mname:
                        if hasattr(mat, "surface_render_method"):
                            mat.surface_render_method = "DITHERED"
                        if hasattr(mat, "blend_method"):
                            mat.blend_method = "CLIP"
                        if hasattr(mat, "alpha_threshold"):
                            mat.alpha_threshold = 0.42
    print(f"[QA] imported own GLB in {time.time()-t_start:.1f}s", flush=True)

    # Load landmarks.json for context buildings & trees
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm = json.load(f)
    entries = lm.get("buildings", [])
    by_id = {e.get("id", ""): e for e in entries}

    cam_d = bpy.data.cameras.new("SP_QA_Cam")
    cam_d.lens = 26.0
    cam_d.clip_start = 0.15
    cam_d.clip_end = 2200.0
    cam_o = bpy.data.objects.new("SP_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    view_state = {"fsb": None, "ctx_objs": [], "tree_objs": []}

    def remove_objs(objs):
        for o in objs:
            try:
                if o.name in bpy.data.objects:
                    bpy.data.objects.remove(o, do_unlink=True)
            except Exception:
                pass

    def purge_orphans():
        try:
            bpy.data.orphans_purge(do_recursive=True)
        except Exception:
            pass

    def build_trees(tc_x, tc_z, tree_radius, max_trees):
        remove_objs(view_state["tree_objs"])
        view_state["tree_objs"] = []
        cands = []
        for ent in entries:
            glb = str(ent.get("glb", ""))
            if "tree_" not in glb and "tree_" not in str(ent.get("id", "")):
                continue
            tx, tz = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
            d = math.hypot(tx - tc_x, tz - tc_z)
            if d <= tree_radius:
                cands.append((d, ent))
        cands.sort(key=lambda t: t[0])
        n_t = 0
        tree_tmpl = {}
        for _, ent in cands[:max_trees]:
            tglb = str(ent["glb"])
            tp = resolve_glb_path(ent)
            if not tp:
                continue
            if tglb not in tree_tmpl:
                before_t = set(bpy.data.objects)
                try:
                    bpy.ops.import_scene.gltf(filepath=tp)
                except Exception as e:
                    print(f"[QA] WARN tree import {tglb}: {e}", flush=True)
                    tree_tmpl[tglb] = []
                    continue
                new_t = [o for o in bpy.data.objects if o not in before_t]
                tmpl_entries = [(o.data, o.matrix_world.copy()) for o in new_t if o.type == "MESH"]
                for o in new_t:
                    bpy.data.objects.remove(o, do_unlink=True)
                tree_tmpl[tglb] = tmpl_entries
            tx, tz = float(ent["x"]), float(ent["z"])
            ty = float(fsb_tmp_hgt(tx, tz)) + float(ent.get("yOffset", 0.0))
            loc = Vector((tx - ax, -(tz - az), ty - ay))
            yaw_r = math.radians(float(ent.get("yawDeg", 0.0)))
            sc = float(ent.get("scale", 1.0))
            mat = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
            for mi, (mdata, rel_mat) in enumerate(tree_tmpl[tglb]):
                obj = bpy.data.objects.new(f"QA_TREE_{n_t}_{mi}", mdata)
                obj.matrix_world = mat @ rel_mat
                bpy.context.collection.objects.link(obj)
                view_state["tree_objs"].append(obj)
            n_t += 1
        print(f"[QA] placed {n_t} native tree_* proxies near ({tc_x:.0f},{tc_z:.0f}) radius={tree_radius:.0f}", flush=True)

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens, terrain_roi,
                    ctx_glb_specs, tree_center, tree_radius, max_trees=18, sun_az_deg=55.0):
        t0 = time.time()
        # Update directional sun per view so camera-facing park surfaces & trees are front-lit
        az = math.radians(float(sun_az_deg))
        elev_l = math.radians(38.0)
        sd = Vector((math.cos(elev_l) * math.cos(az), math.cos(elev_l) * math.sin(az), -math.sin(elev_l)))
        sun_o.rotation_euler = sd.to_track_quat("-Z", "Y").to_euler()
        # Clean previous view context + FSB
        remove_objs([view_state["fsb"]] if view_state["fsb"] is not None else [])
        remove_objs(view_state["ctx_objs"])
        view_state["ctx_objs"] = []
        purge_orphans()
        # Build FSB terrain for this view ROI
        view_state["fsb"] = build_fsb_terrain(ax, ay, az, terrain_roi)
        # Import neighboring landmarks GLBs for this view
        for gid, sc_override in ctx_glb_specs:
            ent = by_id.get(gid)
            if not ent:
                print(f"[QA] WARN context landmark missing: {gid}", flush=True)
                continue
            new_objs = import_glb_entry(ent, ax, ay, az, scale_override=sc_override)
            view_state["ctx_objs"].extend(new_objs)
            print(f"[QA] imported context GLB: {gid} objs={len(new_objs)}", flush=True)
        # Native trees around this view
        build_trees(tree_center[0], tree_center[1], tree_radius, max_trees)
        # Camera & fill light
        cam_d.lens = lens
        c_pos = Vector((cam_pos_w[0] - ax, -(cam_pos_w[2] - az), cam_pos_w[1] - ay))
        c_tgt = Vector((cam_tgt_w[0] - ax, -(cam_tgt_w[2] - az), cam_tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        print(f"[QA] rendering {os.path.basename(out_jpg)} (prep {time.time()-t0:.1f}s) ...", flush=True)
        tr0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg} render={time.time()-tr0:.1f}s total={time.time()-t0:.1f}s", flush=True)

    # VIEW 1: Stadtpark East Promenade & Swale (eye level on west promenade edge)
    if 1 in views:
        v1_y = fsb_tmp_hgt(739.0, -547.0) + 1.75
        render_view(
            os.path.join(OUT_DIR, "qa_stadtpark_view1_east_promenade_schaukasten.jpg"),
            cam_pos_w=(739.0, v1_y, -547.0),
            cam_tgt_w=(772.0, 207.4, -556.0),
            lens=26.0,
            terrain_roi=(680.0, 930.0, -660.0, -420.0),
            ctx_glb_specs=[
                ("bz_mz16_altenritter_north_detail", 1.0),
                ("bz_mz19_altenbauna_sw", 1.0),
            ],
            tree_center=(760.0, -550.0),
            tree_radius=85.0,
            max_trees=18,
            sun_az_deg=35.0,
        )

    # VIEW 2: FEA North Park Strip - looking west from south-east path across
    # bench + bin, Schaukasten front, curved gravel paths, timber footbridge
    # br_fea_north_swale, railings, reed/perennial beds, and UF2 civic buildings
    if 2 in views:
        v2_y = fsb_tmp_hgt(362.0, -391.0) + 1.75
        render_view(
            os.path.join(OUT_DIR, "qa_stadtpark_view2_fea_north_park_bridge.jpg"),
            cam_pos_w=(362.0, v2_y, -391.0),
            cam_tgt_w=(330.5, 217.6, -388.5),
            lens=22.0,
            terrain_roi=(190.0, 460.0, -450.0, -230.0),
            ctx_glb_specs=[
                ("uf2_fea_west_heroes", 1.0),
            ],
            tree_center=(340.0, -385.0),
            tree_radius=90.0,
            max_trees=18,
            sun_az_deg=144.0,
        )
    print(f"[QA] ALL DONE in {time.time()-t_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
