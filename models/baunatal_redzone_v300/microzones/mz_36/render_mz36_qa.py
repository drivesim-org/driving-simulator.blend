#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz36_qa.py -- Daylight QA renderer for MZ-36 (bz_mz36_birkenallee_se).
Imports the exported compacted GLB, FSB road/terrain context (including GM_PAVING,
GM_SIDEWALK, GM_KERB, GM_VERGE), adjacent existing landmarks.json GLBs (zob_*,
bz_z4_*, baunatal_maximilian_kolbe_south) and native tree LOD1 proxies, then renders
3 crisp daylight QA views (1280x800 JPEG): 2 driver eye-level (H = 1.75 m) street
views + 1 elevated overview.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_36/render_mz36_qa.py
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz36"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz36_birkenallee_se.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz36_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [(401, 399), (402, 399)]
AX, AZ = 977.5, -105.0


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
    # 1) FSB context mesh: grass/terrain grid + live FSB triangles (exact material mapping)
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.38, 0.39, 0.41, 1.0), roughness=0.78, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    # Muted warm-grey German concrete pavers (#8A8780) -- never blinding white.
    m_path = upk.make_polyhaven_pbr_mat(
        "QA_SidewalkFSB", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg",
        "rectangular_paving_rough.jpg", tint=(1.09, 1.25, 1.49),
        roughness=0.86, normal_strength=0.72,
    )
    m_path.use_backface_culling = False
    m_curb = make_solid_mat("QA_KerbFSB", (0.245, 0.238, 0.222), 0.84, 0.14)
    m_curb.use_backface_culling = False
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.42, 0.56, 0.30, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_path, m_grass, m_curb]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 845.0, 1110.0, -170.0, -40.0
    nx, nz = 88, 44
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
            if m not in (0, 2, 3, 7, 8, 9, 12, 13):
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
                mi, zo = 1, -0.012
            elif m == 9:
                mi, zo = 2, -0.02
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

    mesh = bpy.data.meshes.new("MZ36_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ36_QA_FSB", mesh))


_CTX_PALETTE = {}


def _ctx_palette_mat(key, rgb, rough=0.82, metal=0.0):
    full = f"MZ36_QA_Ctx_{key}"
    m = bpy.data.materials.get(full)
    if m is None:
        m = bpy.data.materials.new(full)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (*rgb, 1.0)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        m.use_backface_culling = False
    _CTX_PALETTE[key] = m
    return m


def _ctx_palette_for_name(nm):
    n = (nm or "").lower()
    if any(k in n for k in ("glass", "window", "glazing", "vitrine", "spandrel")):
        return _ctx_palette_mat("glass", (0.10, 0.13, 0.18), 0.28, 0.1)
    if any(k in n for k in ("foliage", "leaf", "hedge", "grass", "green", "tree", "botanical")):
        return _ctx_palette_mat("foliage", (0.16, 0.27, 0.12), 0.90)
    if any(k in n for k in ("wood", "bark", "trunk")):
        return _ctx_palette_mat("wood", (0.20, 0.14, 0.09), 0.88)
    if any(k in n for k in ("roof", "tile", "slate", "ziegel", "clay")):
        if any(k in n for k in ("clay", "red", "ziegel", "terracotta")):
            return _ctx_palette_mat("roof_red", (0.36, 0.15, 0.10), 0.84)
        return _ctx_palette_mat("roof_dark", (0.17, 0.18, 0.20), 0.72)
    if any(k in n for k in ("garage", "door", "steel", "galv", "metal", "signback", "frame")):
        return _ctx_palette_mat("metal", (0.33, 0.35, 0.37), 0.48, 0.45)
    if any(k in n for k in ("asph", "road", "cobble", "pav", "sidewalk", "kerb", "curb", "granite", "stone", "concrete", "plinth", "sockel")):
        return _ctx_palette_mat("stone", (0.31, 0.30, 0.28), 0.86)
    if any(k in n for k in ("cream", "sand", "beige")):
        return _ctx_palette_mat("plaster_cream", (0.62, 0.55, 0.43), 0.84)
    if any(k in n for k in ("warm", "ochre", "yellow")):
        return _ctx_palette_mat("plaster_warm", (0.57, 0.47, 0.35), 0.84)
    if any(k in n for k in ("grey", "gray", "plaster", "wall", "facade", "stucco", "brick")):
        return _ctx_palette_mat("plaster_grey", (0.47, 0.46, 0.44), 0.84)
    return _ctx_palette_mat("neutral", (0.42, 0.41, 0.39), 0.84)


def remap_glb_materials(objs):
    """Replace imported glTF material slots with a small shared solid palette."""
    done = set()
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.data
        if me.as_pointer() in done:
            continue
        done.add(me.as_pointer())
        for i, slot in enumerate(me.materials):
            if slot is None:
                continue
            me.materials[i] = _ctx_palette_for_name(slot.name)


def _make_qa_palette_mat(name, rgb, rough=0.82, metal=0.0):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


_PALETTE_CACHE = {}


def _palette_mat_for_orig(orig_name):
    low = (orig_name or "").lower()
    if any(k in low for k in ("glass", "window", "glazing", "vitrine", "spandrel")):
        key, rgb, rough, metal = "Glass", (0.10, 0.13, 0.17), 0.28, 0.05
    elif any(k in low for k in ("foliage", "leaf", "hedge", "botanical", "tree", "grass")):
        key, rgb, rough, metal = "Foliage", (0.15, 0.26, 0.12), 0.90, 0.0
    elif any(k in low for k in ("wood", "bark", "trunk")):
        key, rgb, rough, metal = "Wood", (0.20, 0.14, 0.09), 0.88, 0.0
    elif any(k in low for k in ("roof", "tile", "slate", "ziegel", "clay", "terracotta")):
        if any(k in low for k in ("clay", "red", "terracotta", "ziegel")):
            key, rgb, rough, metal = "RoofRed", (0.36, 0.16, 0.11), 0.84, 0.0
        else:
            key, rgb, rough, metal = "RoofDark", (0.17, 0.18, 0.20), 0.72, 0.0
    elif any(k in low for k in ("garage", "door", "steel", "galv", "metal", "signback", "frame")):
        key, rgb, rough, metal = "Metal", (0.33, 0.35, 0.37), 0.50, 0.40
    elif any(k in low for k in ("asphalt", "road", "cobble", "pav", "sidewalk", "kerb", "curb", "granite", "stone", "concrete", "plinth", "sockel")):
        key, rgb, rough, metal = "Stone", (0.31, 0.30, 0.28), 0.86, 0.0
    elif any(k in low for k in ("cream", "sand", "beige", "plaster_cream")):
        key, rgb, rough, metal = "PlasterCream", (0.61, 0.54, 0.42), 0.84, 0.0
    elif any(k in low for k in ("warm", "ochre", "yellow")):
        key, rgb, rough, metal = "PlasterWarm", (0.56, 0.46, 0.34), 0.84, 0.0
    elif any(k in low for k in ("grey", "gray", "plaster", "wall", "facade", "stucco", "brick")):
        key, rgb, rough, metal = "PlasterGrey", (0.46, 0.45, 0.43), 0.84, 0.0
    else:
        key, rgb, rough, metal = "Neutral", (0.41, 0.40, 0.38), 0.84, 0.0
    if key not in _PALETTE_CACHE:
        _PALETTE_CACHE[key] = _make_qa_palette_mat("MZ36_QA_Ctx_" + key, rgb, rough, metal)
    return _PALETTE_CACHE[key]


def remap_imported_materials(objs):
    """Keep context GLBs lightweight in QA: replace imported textured materials with
    a small shared solid palette (per slot, preserving face material indices) so EEVEE
    does not compile 200+ heavy shaders during headless software-GL renders."""
    seen_meshes = set()
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.data
        ptr = me.as_pointer()
        if ptr in seen_meshes:
            continue
        seen_meshes.add(ptr)
        if not me.materials:
            continue
        new_slots = [_palette_mat_for_orig(slot.name if slot is not None else "") for slot in me.materials]
        for i, nm in enumerate(new_slots):
            me.materials[i] = nm


def import_context_glbs(ts, ay):
    """Import adjacent existing landmarks.json GLBs at exact game groundAnchor positions."""
    lm_path = os.path.join(LANDMARKS_GLB_DIR, "landmarks.json")
    if not os.path.exists(lm_path):
        return []
    with open(lm_path, "r", encoding="utf-8") as f:
        lm = json.load(f)
    entries = lm.get("buildings", [])
    by_id = {str(e.get("id", "")): e for e in entries}
    ctx_ids = [
        "zob_sector_marktplatz_civic",
        "zob_sector_east_towers",
        "baunatal_maximilian_kolbe_south",
        "bz_z4_altenbauna_streetscape",
        "bz_z4_rathaus_shell_kirchbaunaer",
    ]
    loaded = []
    for lid in ctx_ids:
        ent = by_id.get(lid)
        if not ent:
            continue
        rel = str(ent.get("glb", ""))
        path = os.path.join(LANDMARKS_GLB_DIR, rel)
        if not os.path.exists(path):
            path = os.path.join(LANDMARKS_GLB_DIR, "landmarks", os.path.basename(rel))
        if not os.path.exists(path):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=path)
        except Exception as ex:
            print(f"[QA] WARN import fail {lid}: {ex}", flush=True)
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        remap_imported_materials(new_objs)
        ax, az = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
        ga = ent.get("groundAnchor", True)
        if isinstance(ga, (list, tuple)) and len(ga) >= 2:
            gax, gaz = float(ga[0]), float(ga[1])
        else:
            gax, gaz = ax, az
        gy = float(ts.hgt_at(gax, gaz)) + float(ent.get("yOffset", 0.0))
        # Blender-local coordinates relative to MZ-36 anchor
        loc = Vector((ax - AX, -(az - AZ), gy - ay))
        yaw_rad = math.radians(float(ent.get("yawDeg", 0.0)))
        sc = float(ent.get("scale", 1.0))
        mat = Matrix.Translation(loc) @ Euler((0.0, 0.0, yaw_rad), "XYZ").to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
        for o in new_objs:
            if o.parent is None:
                o.matrix_world = mat @ o.matrix_world
        loaded.append(lid)
        print(f"[QA] Context GLB imported: {lid}", flush=True)
    return loaded


def import_trees(ts, ay, man):
    """Import our mz36_tree_* trees from manifest plus adjacent landmarks.json tree proxies.
    Deduplicates glTF imports per unique tree species GLB and instantiates lightweight
    linked mesh copies so shader compilation / texture memory stays small and fast."""
    specs = list(man.get("tree_instances", []))
    lm_path = os.path.join(LANDMARKS_GLB_DIR, "landmarks.json")
    if os.path.exists(lm_path):
        with open(lm_path, "r", encoding="utf-8") as f:
            entries = json.load(f).get("buildings", [])
        for ent in entries:
            eid = str(ent.get("id", ""))
            if eid.startswith("mz36_tree_"):
                continue
            glb = str(ent.get("glb", ""))
            if "tree_" not in glb:
                continue
            tx, tz = float(ent.get("x", 0.0)), float(ent.get("z", 0.0))
            if 872.0 <= tx <= 1100.0 and -166.0 <= tz <= -92.0:
                specs.append(ent)
    cache = {}
    n_loaded = 0
    for te in specs:
        tpath = os.path.join(LANDMARKS_GLB_DIR, str(te.get("glb", "")))
        if not os.path.exists(tpath):
            tpath = os.path.join(LANDMARKS_GLB_DIR, "landmarks", os.path.basename(str(te.get("glb", ""))))
        if not os.path.exists(tpath):
            continue
        tx, tz = float(te["x"]), float(te["z"])
        ty = float(ts.hgt_at(tx, tz)) + float(te.get("yOffset", 0.0))
        loc = Vector((tx - AX, -(tz - AZ), ty - ay))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        if tpath not in cache:
            before = set(bpy.data.objects)
            try:
                bpy.ops.import_scene.gltf(filepath=tpath)
            except Exception:
                cache[tpath] = []
                continue
            tmpl = [o for o in bpy.data.objects if o not in before]
            remap_imported_materials(tmpl)
            root = tmpl[0] if tmpl else None
            if root is not None:
                # Normalize template so its root sits at identity local transform
                inv_root = root.matrix_world.inverted()
                cache[tpath] = [(o, inv_root @ o.matrix_world) for o in tmpl]
            else:
                cache[tpath] = []
        tmpl = cache.get(tpath, [])
        if not tmpl:
            continue
        id_map = {}
        for o, local_m in tmpl:
            c = o.copy()
            c.data = o.data
            bpy.context.collection.objects.link(c)
            id_map[o] = c
        for o, local_m in tmpl:
            c = id_map[o]
            if o.parent is not None and o.parent in id_map:
                c.parent = id_map[o.parent]
                c.matrix_local = o.matrix_local.copy()
            else:
                c.matrix_world = mat @ local_m
        n_loaded += 1
    return n_loaded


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
    bpl.view_settings.exposure = -0.35

    # Daylight sky + sun
    world = bpy.data.worlds.new("MZ36DayWorld")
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
        sky.sun_elevation = math.radians(40.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(215.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ36_Sun", type="SUN")
    sun_d.energy = 3.6
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("MZ36_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(40.0); azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import exported compacted MZ-36 GLB
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 2) FSB road/terrain context with muted warm-grey pavers & kerbs
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(845.0, 1135.0, -168.0, -40.0))
    build_context(ts_ctx, ay)

    # 3) Adjacent real neighborhood landmark GLBs + trees from landmarks.json
    ctx_loaded = import_context_glbs(ts_ctx, ay)
    n_trees = import_trees(ts_ctx, ay, man)
    print(f"[QA] Context GLBs: {ctx_loaded} | tree proxies: {n_trees}", flush=True)

    # 4) Camera & soft fill light
    cam_d = bpy.data.cameras.new("MZ36_QA_Cam")
    cam_d.lens = 26.0
    cam_d.clip_start = 0.18
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ36_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ36_Fill", type="SUN")
    fill_d.energy = 0.9
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ36_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def road_y(wx, wz):
        return float(ts_ctx.road_y_near(wx, wz, 8.0))

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens=26.0):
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

    # View 1: Driver eye-level (H = 1.75 m) on SE lane looking north to SE parcel houses A/B/C,
    # clean paved parking bays with wheel stops (no proxy car), low kerbs, hedges & context.
    c1x, c1z = 1033.8, -132.2
    c1y = road_y(c1x, c1z) + 1.75
    t1 = (1052.5, road_y(1044.0, -115.0) + 3.2, -112.0)
    render_view(
        os.path.join(OUT_DIR, "qa_mz36_view1_se_junction.jpg"),
        cam_pos_w=(c1x, c1y, c1z),
        cam_tgt_w=t1,
        lens=23.0,
    )

    # View 2: Driver eye-level (H = 1.75 m) on Birkenallee West looking east toward the spur
    # junction (rounded low granite kerbs, paver footpaths, dense trimmed hedges, context trees).
    c2x, c2z = 881.0, -153.7
    c2y = road_y(c2x, c2z) + 1.75
    t2 = (938.0, road_y(926.0, -154.8) + 1.65, -154.9)
    render_view(
        os.path.join(OUT_DIR, "qa_mz36_view2_birkenallee_west.jpg"),
        cam_pos_w=(c2x, c2y, c2z),
        cam_tgt_w=t2,
        lens=26.0,
    )

    # View 3: Elevated overview of MZ-36 junctions, buildings, SE parcel & neighborhood context.
    render_view(
        os.path.join(OUT_DIR, "qa_mz36_overview.jpg"),
        cam_pos_w=(938.0, ay + 44.0, -177.0),
        cam_tgt_w=(1018.0, ay + 3.0, -114.0),
        lens=21.0,
    )


if __name__ == "__main__":
    main()
