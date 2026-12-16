#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz16_qa.py -- Daylight driver eye-level (H=1.75 m) QA renderer for MZ-16
(bz_mz16_altenritter_north_detail). Imports exported compacted MZ-16 GLB intact
with all 24 PBR materials, builds textured FSB terrain context (charcoal asphalt,
muted warm-grey paver sidewalks, stone kerbs, green grass), imports the closest
adjacent landmark GLB in context (materials remapped to shared simple context
materials for fast EEVEE shader compile), duplicates each distinct native tree
LOD1 GLB once per species for mz16_tree_* instances, then renders 2 crisp
1152x720 JPEGs.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_16/render_mz16_qa.py
"""

import json
import math
import os
import struct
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz16"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz16_altenritter_north_detail.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz16_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
TILES = [(401, 398)]
AX, AZ = 777.5, -721.7

ADJACENT_LANDMARKS = (
    "baunatal_altenritter_north_courtyards",
    "bz_z2_altenritter_stadtpark_res",
)


def build_context(fsb, ay):
    # Slot 0: charcoal asphalt #35383E textured
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_AsphaltCharcoal", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.25, 0.27, 0.32, 1.0), roughness=0.84, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    # Slot 1: muted warm grey paver #8A8780 (m==7 / m==2)
    m_paver = upk.make_polyhaven_pbr_mat(
        "QA_PaverWarm", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg", None,
        base_color_factor=(0.72, 0.86, 1.06, 1.0), roughness=0.86, normal_strength=0.70,
    )
    m_paver.use_backface_culling = False
    # Slot 2: realistic green grass (m==9 / base terrain)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_GrassGreen", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.26, 0.62, 0.32, 1.0), roughness=0.94, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    # Slot 3: stone grey FSB kerb (m==8)
    m_kerb = bpy.data.materials.new("QA_KerbGrey")
    m_kerb.use_nodes = True
    kb = m_kerb.node_tree.nodes.get("Principled BSDF")
    kb.inputs["Base Color"].default_value = (0.48, 0.46, 0.43, 1.0)
    kb.inputs["Roughness"].default_value = 0.84
    m_kerb.use_backface_culling = False
    mats = [m_asph, m_paver, m_grass, m_kerb]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Tight ROI around the two driver camera views
    rx0, rx1, rz0, rz1 = 720.0, 890.0, -775.0, -658.0
    nx, nz = 60, 52
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)

    slot_of = {0: 0, 2: 1, 7: 1, 8: 3, 9: 2, 12: 1}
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
            if m not in slot_of:
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = slot_of[m]
            zo = 0.016 if m == 0 else (0.032 if m in (2, 7, 12) else 0.024)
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

    mesh = bpy.data.meshes.new("MZ16_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ16_QA_FSB", mesh))


def glb_local_box(path):
    raw = open(path, "rb").read()
    jlen = struct.unpack_from("<I", raw, 12)[0]
    g = json.loads(raw[20 : 20 + jlen].decode("utf-8", errors="replace"))
    mins = [1e18, 1e18, 1e18]
    maxs = [-1e18, -1e18, -1e18]
    for mesh in g.get("meshes", []):
        for pr in mesh.get("primitives", []):
            acc = g["accessors"][pr["attributes"]["POSITION"]]
            if "min" in acc and "max" in acc:
                for i in range(3):
                    mins[i] = min(mins[i], float(acc["min"][i]))
                    maxs[i] = max(maxs[i], float(acc["max"][i]))
    return mins, maxs


def engine_ground_y(entry, glb_path, ts):
    ga = entry.get("groundAnchor")
    dx, dz = float(entry["x"]), float(entry["z"])
    if isinstance(ga, list) and len(ga) >= 2 and isinstance(ga[0], (int, float)) and isinstance(ga[1], (int, float)):
        return float(ts.hgt_at(float(ga[0]), float(ga[1])))
    ys = [float(ts.hgt_at(dx, dz))]
    try:
        mn, mx = glb_local_box(glb_path)
        scale = float(entry.get("scale", 1.0))
        bx0, bx1, bz0, bz1 = mn[0] * scale, mx[0] * scale, mn[2] * scale, mx[2] * scale
        yaw = math.radians(float(entry.get("yawDeg", 0.0)))
        c, s = math.cos(yaw), math.sin(yaw)
        for lx, lz in ((bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)):
            wx = dx + lx * c + lz * s
            wz = dz - lx * s + lz * c
            ys.append(float(ts.hgt_at(wx, wz)))
    except Exception:
        pass
    ys.sort()
    return ys[len(ys) // 2]


_CTX_MATS = {}


def _solid_mat(name, rgb, rough=0.85, metallic=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
    m.use_backface_culling = False
    return m


def _ctx_mat_for(name):
    if not _CTX_MATS:
        _CTX_MATS["facade"] = _solid_mat("QA_CtxFacade", (0.56, 0.52, 0.46), 0.88)
        _CTX_MATS["roof"] = _solid_mat("QA_CtxRoof", (0.22, 0.17, 0.15), 0.82)
        _CTX_MATS["glass"] = _solid_mat("QA_CtxGlass", (0.05, 0.07, 0.10), 0.22)
        _CTX_MATS["pave"] = _solid_mat("QA_CtxPave", (0.32, 0.31, 0.29), 0.88)
        _CTX_MATS["metal"] = _solid_mat("QA_CtxMetal", (0.34, 0.36, 0.38), 0.45, 0.7)
        _CTX_MATS["green"] = _solid_mat("QA_CtxGreen", (0.14, 0.30, 0.12), 0.92)
    ln = str(name).lower()
    if any(k in ln for k in ("roof", "ziegel", "clay", "dach")):
        return _CTX_MATS["roof"]
    if any(k in ln for k in ("gl", "window", "tha7", "scheibe")):
        return _CTX_MATS["glass"]
    if any(k in ln for k in ("asph", "pav", "side", "granit", "kerb", "curb", "cobble", "stone", "walk", "path", "terrain", "ground")):
        return _CTX_MATS["pave"]
    if any(k in ln for k in ("metal", "steel", "galv", "rail", "sign", "stvo", "lamp", "pole", "frame")):
        return _CTX_MATS["metal"]
    if any(k in ln for k in ("leaf", "foliage", "grass", "hedge", "tree", "botan")):
        return _CTX_MATS["green"]
    return _CTX_MATS["facade"]


def _remap_imported_materials(new_objs):
    """Remap adjacent context landmark materials to 6 shared simple solids so EEVEE compiles in seconds."""
    for o in new_objs:
        if o.type != "MESH" or not o.data.materials:
            continue
        old = list(o.data.materials)
        remapped = [_ctx_mat_for(m.name if m else "") for m in old]
        o.data.materials.clear()
        for m in remapped:
            o.data.materials.append(m)


def _place_imported(new_objs, mat_t):
    for o in new_objs:
        if o.parent is None:
            o.matrix_world = mat_t @ o.matrix_world


def import_landmark_entry(entry, ts, ay):
    glb_rel = entry.get("glb", "")
    tpath = os.path.join(LANDMARKS_GLB_DIR, glb_rel)
    if not os.path.exists(tpath):
        return
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=tpath)
    except Exception as e:
        print(f"[QA] skip import {entry.get('id')}: {e}")
        return
    new_objs = [o for o in bpy.data.objects if o not in before]
    _remap_imported_materials(new_objs)
    dx, dz = float(entry["x"]), float(entry["z"])
    gy = engine_ground_y(entry, tpath, ts) + float(entry.get("yOffset", 0.0))
    loc = Vector((dx - AX, -(dz - AZ), gy - ay))
    rot = Euler((0.0, 0.0, math.radians(float(entry.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
    mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(entry.get("scale", 1.0)), 4)
    _place_imported(new_objs, mat_t)
    try:
        bpy.data.orphans_purge(do_recursive=True)
    except Exception:
        pass
    print(f"[QA] Imported context landmark {entry.get('id')} objs={len(new_objs)}", flush=True)


def import_trees_once(man, ts, ay):
    """Import each distinct tree LOD1 GLB once, then duplicate mesh objects per mz16_tree_* instance."""
    tree_dirs = [os.path.join(LANDMARKS_GLB_DIR, "flags"), os.path.join(LANDMARKS_GLB_DIR, "trees"), LANDMARKS_GLB_DIR]
    cache = {}  # glb_rel -> list of template objects
    for te in man.get("tree_instances", []):
        glb_rel = str(te.get("glb", ""))
        tpath = None
        for d in tree_dirs:
            cand = os.path.join(d, glb_rel)
            if os.path.exists(cand):
                tpath = cand
                break
        if tpath is None:
            for d in tree_dirs:
                cand = os.path.join(d, os.path.basename(glb_rel))
                if os.path.exists(cand):
                    tpath = cand
                    break
        if tpath is None or not os.path.exists(tpath):
            continue
        if tpath not in cache:
            before = set(bpy.data.objects)
            try:
                bpy.ops.import_scene.gltf(filepath=tpath)
            except Exception:
                cache[tpath] = []
                continue
            new_objs = [o for o in bpy.data.objects if o not in before]
            cache[tpath] = new_objs
        tx, tz = float(te["x"]), float(te["z"])
        ty = float(ts.hgt_at(tx, tz))
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        inst_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        for src in cache[tpath]:
            dup = src.copy()
            if src.data is not None:
                dup.data = src.data
            bpy.context.collection.objects.link(dup)
            dup.matrix_world = inst_t @ src.matrix_world
    try:
        bpy.data.orphans_purge(do_recursive=True)
    except Exception:
        pass
    print(f"[QA] Imported {len(cache)} distinct tree LOD1 types for {len(man.get('tree_instances', []))} native instances", flush=True)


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
            bpl.eevee.taa_render_samples = 8
        if hasattr(bpl.eevee, "use_shadows"):
            bpl.eevee.use_shadows = True
        if hasattr(bpl.eevee, "use_gtao"):
            bpl.eevee.use_gtao = True
    bpl.render.resolution_x = 1152
    bpl.render.resolution_y = 720
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 92
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("MZ16DayWorld")
    bpl.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.55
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
        sky.sun_rotation = math.radians(20.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ16_Sun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ16_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(40.0)
    azim = math.radians(200.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import exported compacted MZ-16 GLB intact (all textures preserved)
    print("[QA] Importing MZ-16 GLB...", flush=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 2) Textured FSB road/terrain context
    print("[QA] Building FSB terrain context...", flush=True)
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(715.0, 895.0, -780.0, -638.0))
    build_context(ts_ctx, ay)
    print("[QA] FSB terrain context ready.", flush=True)

    # 3) Closest adjacent landmarks in context (materials remapped to shared solids for speed)
    try:
        lm_data = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8"))
        ctx_ids = set(ADJACENT_LANDMARKS)
        for b in lm_data.get("buildings", []):
            bid = str(b.get("id", ""))
            if bid in ctx_ids:
                import_landmark_entry(b, ts_ctx, ay)
    except Exception as e:
        print(f"[QA] context landmark import warning: {e}")

    # 4) Native mz16_tree_* LOD1 proxies (each distinct GLB imported once, duplicated per instance)
    print("[QA] Importing native trees (deduplicated by type)...", flush=True)
    import_trees_once(man, ts_ctx, ay)

    print("[QA] Scene setup complete; starting camera & renders...", flush=True)

    cam_d = bpy.data.cameras.new("MZ16_QA_Cam")
    cam_d.lens = 22.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ16_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ16_Fill", type="SUN")
    fill_d.energy = 0.55
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ16_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens=22.0):
        cam_d.lens = lens
        c_pos = Vector((cam_pos_w[0] - AX, -(cam_pos_w[2] - AZ), cam_pos_w[1] - ay))
        c_tgt = Vector((cam_tgt_w[0] - AX, -(cam_tgt_w[2] - AZ), cam_tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        print(f"[QA] Rendering {out_jpg} ...", flush=True)
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}", flush=True)

    def road_eye(wx, wz):
        return float(ts_ctx.surface_y(wx, wz, mode="road")) + 1.75

    # View 1: Driver eye-level H=1.75m on live FSB GM_ASPHALT (mat==0 at 805.5,-713.5, y=212.50)
    # looking ESE toward upper_villa/central courtyard, east_high_house (balcony + retaining wall),
    # east_garden_row, garage_central, hedges, timber fences, lamps, trees, and north_courtyards GLB.
    render_view(
        os.path.join(OUT_DIR, "qa_mz16_view1_east_corridor_driver.jpg"),
        cam_pos_w=(805.5, road_eye(805.5, -713.5), -713.5),
        cam_tgt_w=(838.0, float(ts_ctx.hgt_at(838.0, -685.0)) + 3.2, -685.0),
        lens=22.0,
    )
    # View 2: Driver eye-level H=1.75m on live FSB GM_ASPHALT (mat==0 at 750.0,-700.5, y=210.27)
    # looking S along central residential lane: smooth curb/sidewalk K4 right beside carriageway,
    # central_courtyard_house + central_mid_row W-facing facades/balconies, timber fence,
    # dense hedge, streetlamp, native linden trees, south_central row in distance.
    render_view(
        os.path.join(OUT_DIR, "qa_mz16_view2_central_corridor_driver.jpg"),
        cam_pos_w=(750.0, road_eye(750.0, -700.5), -700.5),
        cam_tgt_w=(760.0, float(ts_ctx.hgt_at(760.0, -676.0)) + 3.2, -676.0),
        lens=22.0,
    )


if __name__ == "__main__":
    main()
