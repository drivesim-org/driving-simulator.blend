#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz26_context_qa.py -- Fast daylight driver eye-level (H=1.75 m) QA renderer
for MZ-26 (bz_mz26_altenbauna_njunc). Imports the exported compacted GLB, textured
live FSB terrain/road/sidewalk context (dark charcoal asphalt, muted grey pavers,
green verges), adjacent existing Z4 landmark GLBs in engine-consistent placement
(materials remapped to lightweight shared context set for fast software EEVEE),
native mz26_tree_* LOD1 proxies and nearby existing tree landmarks.

Renders 2 driver eye-level views (1280x720 JPEG):
  qa_mz26_day1_eye.jpg  West approach along L3219 toward 4-way junction
  qa_mz26_day2_eye.jpg  South-east approach along L3219 looking NW toward hillside

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python render_mz26_context_qa.py
"""
import json
import math
import os
import sys

import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_mz26 as B
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz26"
OUT1 = os.path.join(QA_DIR, "qa_mz26_day1_eye.jpg")
OUT2 = os.path.join(QA_DIR, "qa_mz26_day2_eye.jpg")
GLB_PATH = B.OUT_GLB
MANIFEST_PATH = os.path.join(BASE_DIR, "mz26_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
LANDMARKS_JSON = os.path.join(LANDMARKS_GLB_DIR, "landmarks.json")
TILES = [(402, 398)]

# Adjacent existing context landmarks (id, world x, world z, exact engine ground Y)
ADJACENT_LANDMARKS = [
    ("bz_z4_altenritter_altenbauna", 980.0, -640.0, 209.032),
    ("bz_z4_streetscape_roundabouts", 1050.0, -490.0, 206.338),
    ("baunatal_altenritter_erlenbach_courtyards", 935.0, -540.0, 206.400),
]

_CTX_MATS = {}


def _solid_mat(name, rgb, rough=0.85, metallic=0.0):
    if name in _CTX_MATS:
        return _CTX_MATS[name]
    import bpy
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
    m.use_backface_culling = False
    _CTX_MATS[name] = m
    return m


def _ctx_mat_for(name):
    if not _CTX_MATS:
        _CTX_MATS["facade"] = _solid_mat("QA_CtxFacade", (0.56, 0.52, 0.46), 0.88)
        _CTX_MATS["facade2"] = _solid_mat("QA_CtxFacadeWarm", (0.62, 0.52, 0.42), 0.88)
        _CTX_MATS["roof"] = _solid_mat("QA_CtxRoof", (0.22, 0.17, 0.15), 0.82)
        _CTX_MATS["glass"] = _solid_mat("QA_CtxGlass", (0.05, 0.07, 0.10), 0.22)
        _CTX_MATS["pave"] = _solid_mat("QA_CtxPave", (0.32, 0.31, 0.29), 0.88)
        _CTX_MATS["metal"] = _solid_mat("QA_CtxMetal", (0.34, 0.36, 0.38), 0.45, 0.7)
        _CTX_MATS["green"] = _solid_mat("QA_CtxGreen", (0.14, 0.30, 0.12), 0.92)
    ln = str(name).lower()
    if any(k in ln for k in ("roof", "ziegel", "clay", "dach", "slate", "schiefer")):
        return _CTX_MATS["roof"]
    if any(k in ln for k in ("gl", "window", "tha7", "scheibe")):
        return _CTX_MATS["glass"]
    if any(k in ln for k in ("asph", "pav", "side", "granit", "kerb", "curb", "cobble", "stone", "walk", "path", "terrain", "ground")):
        return _CTX_MATS["pave"]
    if any(k in ln for k in ("metal", "steel", "galv", "rail", "sign", "stvo", "lamp", "pole", "frame")):
        return _CTX_MATS["metal"]
    if any(k in ln for k in ("leaf", "foliage", "grass", "hedge", "tree", "botan")):
        return _CTX_MATS["green"]
    if any(k in ln for k in ("plaster", "warm", "cream", "sand")):
        return _CTX_MATS["facade2"]
    return _CTX_MATS["facade"]


def _remap_imported_materials(new_objs):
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


def build_context(fsb, ax, ay, az):
    import bpy
    import bmesh
    # Slot 0: dark charcoal FSB asphalt #35383E
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_AsphaltCharcoal", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.25, 0.27, 0.32, 1.0), roughness=0.84, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    # Slot 1: muted warm grey paver #8A8780 (GM_PAVING m==2)
    m_paver = upk.make_polyhaven_pbr_mat(
        "QA_PaverWarm", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg", None,
        base_color_factor=(0.64, 0.74, 0.92, 1.0), roughness=0.86, normal_strength=0.70,
    )
    m_paver.use_backface_culling = False
    # Slot 2: muted grey sidewalk / kerb (m==7, m==8)
    m_side = upk.make_polyhaven_pbr_mat(
        "QA_SidewalkGrey", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", None,
        base_color_factor=(0.82, 0.84, 0.86, 1.0), roughness=0.88, normal_strength=0.60,
    )
    m_side.use_backface_culling = False
    # Slot 3: realistic green grass (m==3, m==9, m==4, base terrain)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_GrassGreen", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.26, 0.62, 0.32, 1.0), roughness=0.94, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_paver, m_side, m_grass]
    slot_of = {0: 0, 2: 1, 12: 1, 7: 2, 8: 2, 3: 3, 9: 3, 4: 3, 5: 3, 1: 3}

    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = ax - 95.0, ax + 125.0, az - 80.0, az + 90.0
    nx, nz = 58, 46
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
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
            zo = 0.016 if m == 0 else (0.032 if m in (2, 7, 12, 8) else 0.024)
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                ))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 1.6, v.y / 1.6)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("MZ26_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ26_QA_FSB", mesh))


def main():
    import bpy
    from mathutils import Vector, Matrix, Euler
    from PIL import Image

    views = (1, 2)
    for a in sys.argv[1:]:
        if a.startswith("--view="):
            v = int(a.split("=", 1)[1])
            views = (v,) if v in (1, 2) else (1, 2)

    os.makedirs(QA_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, az = float(man["anchor_xz"][0]), float(man["anchor_xz"][1])
    ay = float(man["anchor_y"])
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

    world = bpy.data.worlds.new("MZ26DayWorld")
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
    sun_azim_deg, sun_elev_deg = 235.0, 34.0
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(float(sun_elev_deg))
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(float(sun_azim_deg))
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ26_Sun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ26_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(float(sun_elev_deg))
    azim = math.radians(float(sun_azim_deg))
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import our compacted exported GLB (keep its real PBR materials)
    print(f"[QA] importing {GLB_PATH} ...", flush=True)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    print("[QA] imported GLB", flush=True)

    # 2) FSB road/terrain context
    ts_ctx = fsu.FSBSurfaceSampler(TILES, ax, az, roi=(ax - 220.0, ax + 210.0, az - 210.0, az + 210.0), cell_size=8.0)
    build_context(ts_ctx, ax, ay, az)
    print("[QA] FSB context built", flush=True)

    # 3) Adjacent existing Z4 context landmarks (materials remapped to light solid set)
    for lid, bx, bz, gy in ADJACENT_LANDMARKS:
        gpath = os.path.join(LANDMARKS_GLB_DIR, f"{lid}.glb")
        if not os.path.exists(gpath):
            print(f"[QA] missing context {lid}", flush=True)
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=gpath)
        except Exception as exc:
            print(f"[QA] WARN adjacent import failed {lid}: {exc}", flush=True)
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        _remap_imported_materials(new_objs)
        loc = Vector((bx - ax, -(bz - az), gy - ay))
        _place_imported(new_objs, Matrix.Translation(loc))
        print(f"[QA] context {lid} at loc={tuple(round(v, 2) for v in loc)} objs={len(new_objs)}", flush=True)
        try:
            bpy.data.orphans_purge(do_recursive=True)
        except Exception:
            pass

    # 4) Native mz26_tree_* LOD1 proxies (keep cutout foliage materials)
    for te in man.get("tree_instances", []):
        tpath = os.path.join(LANDMARKS_GLB_DIR, te["glb"])
        if not os.path.exists(tpath):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=tpath)
        except Exception:
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        tx, tz = float(te["x"]), float(te["z"])
        ty = float(ts_ctx.hgt_at(tx, tz))
        loc = Vector((tx - ax, -(tz - az), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        _place_imported(new_objs, Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4))
        try:
            bpy.data.orphans_purge(do_recursive=True)
        except Exception:
            pass
    print("[QA] placed mz26 tree proxies", flush=True)

    # 5) Nearby existing tree landmarks for realistic context
    if os.path.exists(LANDMARKS_JSON):
        lm = json.load(open(LANDMARKS_JSON, "r", encoding="utf-8")).get("buildings", [])
        n_ctx_trees = 0
        for b in lm:
            bid = str(b.get("id", ""))
            if bid.startswith("bz_mz26") or bid.startswith("mz26_tree_"):
                continue
            if "tree_" not in bid and "tree_" not in os.path.basename(str(b.get("glb", ""))):
                continue
            tx, tz = float(b.get("x", 0.0)), float(b.get("z", 0.0))
            if math.hypot(tx - ax, tz - az) > 80.0:
                continue
            glb_bn = os.path.basename(str(b.get("glb") or f"landmarks/{bid}.glb"))
            tpath = os.path.join(LANDMARKS_GLB_DIR, glb_bn)
            if not os.path.exists(tpath):
                tpath = os.path.join(LANDMARKS_GLB_DIR, "landmarks", glb_bn)
            if not os.path.exists(tpath):
                continue
            before = set(bpy.data.objects)
            try:
                bpy.ops.import_scene.gltf(filepath=tpath)
            except Exception:
                continue
            new_objs = [o for o in bpy.data.objects if o not in before]
            ty = float(ts_ctx.hgt_at(tx, tz))
            loc = Vector((tx - ax, -(tz - az), (ty - ay) + float(b.get("yOffset", -0.08))))
            rot = Euler((0.0, 0.0, math.radians(float(b.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
            _place_imported(new_objs, Matrix.Translation(loc) @ rot @ Matrix.Scale(float(b.get("scale", 1.0)), 4))
            n_ctx_trees += 1
        print(f"[QA] placed {n_ctx_trees} existing context trees", flush=True)

    cam_d = bpy.data.cameras.new("MZ26_QA_Cam")
    cam_d.lens = 26.0
    cam_d.clip_start = 0.15
    cam_d.clip_end = 2200.0
    cam_o = bpy.data.objects.new("MZ26_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ26_Fill", type="SUN")
    fill_d.energy = 0.6
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ26_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    def render_view(out_jpg, cam_pos_w, cam_tgt_w, lens=26.0):
        cam_d.lens = lens
        c_pos = Vector((cam_pos_w[0] - ax, -(cam_pos_w[2] - az), cam_pos_w[1] - ay))
        c_tgt = Vector((cam_tgt_w[0] - ax, -(cam_tgt_w[2] - az), cam_tgt_w[1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()
        bpl.render.filepath = out_jpg
        print(f"[QA] Rendering {out_jpg} ...", flush=True)
        bpy.ops.render.render(write_still=True)
        im = Image.open(out_jpg).convert("RGB")
        arr = np.asarray(im, dtype=np.float32)
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        mean_l = float(luma.mean())
        std_l = float(luma.std())
        blk = float((luma < 6.0).mean())
        print(f"[QA] Rendered {out_jpg} mean_luma={mean_l:.1f} std={std_l:.1f} black_frac={blk:.3f}", flush=True)
        if mean_l < 45.0 or std_l < 18.0:
            raise RuntimeError(f"QA render brightness gate failed for {out_jpg}")

    if 1 in views:
        # View 1: West approach along L3219 toward central 4-way junction, eye H=1.75 m above asphalt
        ry1 = float(ts_ctx.surface_y(1048.0, -638.0, mode="road"))
        ty1 = float(ts_ctx.surface_y(1092.0, -627.0, mode="road"))
        render_view(OUT1, (1048.0, ry1 + 1.75, -638.0), (1092.0, ty1 + 1.55, -627.0), lens=26.0)
    if 2 in views:
        # View 2: South-east approach along L3219 looking NW toward junctions & hillside houses
        ry2 = float(ts_ctx.surface_y(1136.0, -611.0, mode="road"))
        ty2 = float(ts_ctx.surface_y(1097.0, -629.0, mode="road"))
        render_view(OUT2, (1136.0, ry2 + 1.75, -611.0), (1097.0, ty2 + 1.75, -629.0), lens=26.0)
    print("[QA] done", flush=True)


if __name__ == "__main__":
    main()
