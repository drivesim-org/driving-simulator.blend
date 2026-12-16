#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz22_qa.py -- Daylight QA renderer for MZ-22 (bz_mz22_birkenallee_west).

Imports exported compacted MZ-22 GLB, textures live FSB terrain properly
(charcoal asphalt #35383E for GM_ASPHALT m==0, muted warm paver for sidewalks/
footpaths, stone grey kerbs, realistic green grass for m==3/m==9), loads adjacent
landmarks.json GLBs in context (bz_z4_altenbauna_streetscape,
bz_z4_rathaus_shell_kirchbaunaer, uf1_hotel_scirocco_corners,
uf1_east_roundabout_streetscape) and native mz22_tree_* LOD1 proxies, then renders
2 driver eye-level (H=1.75 m) street-perspective views plus 1 elevated overview.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_22/render_mz22_qa.py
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

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz22"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz22_birkenallee_west.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz22_manifest.json")
LANDMARKS_GLB_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
TILES = [(401, 399), (402, 399)]
AX, AZ = 1010.0, -225.0

ADJACENT_LANDMARKS = [
    ("bz_z4_altenbauna_streetscape", 1040.0, -260.0),
    ("bz_z4_rathaus_shell_kirchbaunaer", 935.0, -285.0),
    ("uf1_hotel_scirocco_corners", 1098.0, -340.0),
    ("uf1_east_roundabout_streetscape", 1071.9, -341.35),
]


def build_context(fsb, ay):
    # Slot 0: charcoal asphalt #35383E
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_AsphaltCharcoal", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.25, 0.27, 0.32, 1.0), roughness=0.84, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    # Slot 1: muted warm grey paver #8B8880 (m==2 GM_PAVING)
    m_paver = upk.make_polyhaven_pbr_mat(
        "QA_PaverWarm", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.62, 0.78, 1.04, 1.0), roughness=0.86, normal_strength=0.75,
    )
    m_paver.use_backface_culling = False
    # Slot 2: stone grey sidewalk (m==7 GM_SIDEWALK)
    m_side = upk.make_polyhaven_pbr_mat(
        "QA_SidewalkGrey", "precast_stone_paving_diff.jpg", "precast_stone_paving_nor.jpg", None,
        base_color_factor=(0.72, 0.86, 1.06, 1.0), roughness=0.86, normal_strength=0.70,
    )
    m_side.use_backface_culling = False
    # Slot 3: muted warm paver footpath/cycleway (m==12 GM_PATH)
    m_path = upk.make_polyhaven_pbr_mat(
        "QA_PathWarm", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.54, 0.68, 0.88, 1.0), roughness=0.88, normal_strength=0.72,
    )
    m_path.use_backface_culling = False
    # Slot 4: realistic green grass (m==3 / m==9 / base terrain)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_GrassGreen", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.26, 0.62, 0.32, 1.0), roughness=0.94, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    # Slot 5: old dark asphalt (m==10)
    m_old = upk.make_polyhaven_pbr_mat(
        "QA_AsphaltOld", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.20, 0.22, 0.26, 1.0), roughness=0.86, normal_strength=0.65,
    )
    m_old.use_backface_culling = False
    mats = [m_asph, m_paver, m_side, m_path, m_grass, m_old]
    slot_of = {0: 0, 2: 1, 7: 2, 12: 3, 3: 4, 9: 4, 10: 5, 8: 2}

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = 945.0, 1075.0, -285.0, -165.0
    nx, nz = 60, 55
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2l(float(x), float(z), fsb.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 4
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
                    lp[uv_layer].uv = (v.x / 1.0, v.y / 1.0)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("MZ22_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ22_QA_FSB", mesh))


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


_CTX_MATS = {}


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
    bpl.view_settings.exposure = -0.35

    world = bpy.data.worlds.new("MZ22DayWorld")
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

    sun_d = bpy.data.lights.new("MZ22_Sun", type="SUN")
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ22_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(40.0)
    azim = math.radians(200.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=(920.0, 1100.0, -355.0, -150.0))
    print("[QA] FSB sampler ready; building textured terrain context...", flush=True)
    build_context(ts_ctx, ay)
    print("[QA] Terrain context built.", flush=True)

    # Adjacent registered landmark GLBs in context
    for lid, bx, bz in ADJACENT_LANDMARKS:
        gpath = os.path.join(LANDMARKS_GLB_DIR, f"landmarks/{lid}.glb")
        if not os.path.exists(gpath):
            continue
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=gpath)
        except Exception as exc:
            print(f"[QA] WARN adjacent import failed {lid}: {exc}")
            continue
        new_objs = [o for o in bpy.data.objects if o not in before]
        _remap_imported_materials(new_objs)
        ay_lm = float(ts_ctx.hgt_at(bx, bz))
        loc = Vector((bx - AX, AZ - bz, ay_lm - ay))
        _place_imported(new_objs, Matrix.Translation(loc))
        print(f"[QA] Context landmark {lid}: loc={tuple(round(v,2) for v in loc)} objs={len(new_objs)} (mats remapped to shared context set)", flush=True)
        try:
            bpy.data.orphans_purge(do_recursive=True)
        except Exception:
            pass

    # Native mz22_tree_* LOD1 proxies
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
        # Keep tree LOD1 cutout foliage materials (alphaMode MASK) intact.
        tx, tz = float(te["x"]), float(te["z"])
        ty = ts_ctx.hgt_at(tx, tz)
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        _place_imported(new_objs, Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4))
        try:
            bpy.data.orphans_purge(do_recursive=True)
        except Exception:
            pass

    cam_d = bpy.data.cameras.new("MZ22_QA_Cam")
    cam_d.lens = 24.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ22_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ22_Fill", type="SUN")
    fill_d.energy = 0.55
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ22_Fill", fill_d)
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
        print(f"[QA] Rendering {out_jpg} ...", flush=True)
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}", flush=True)

    # Driver eye-level H=1.75 m on live GM_ASPHALT (mat==0) carriageways.
    # View 1: West street looking south toward P6 (Kh 27 m), P2 brick apartment (Kh 39 m),
    # P10 (Kh 52 m), P4 (Kh 56 m) - both P6/P2 front facades with balconies + walkways.
    ry_w = float(ts_ctx.surface_y(981.0, -232.0, mode="road"))
    render_view(
        os.path.join(OUT_DIR, "qa_mz22_view1_eye_west.jpg"),
        cam_pos_w=(981.0, ry_w + 1.75, -232.0),
        cam_tgt_w=(983.0, ry_w + 2.05, -264.0),
        lens=22.0,
    )
    # View 2: Central street looking south toward P5 Park Mitte (Kh 12 m), P9 (Kh 36 m),
    # P2 (Kh 41 m), P4 (Kh 50 m) - balconies, picket railings, eave fascia, downspouts.
    ry_c = float(ts_ctx.surface_y(1011.0, -224.0, mode="road"))
    render_view(
        os.path.join(OUT_DIR, "qa_mz22_view2_eye_central.jpg"),
        cam_pos_w=(1011.0, ry_c + 1.75, -224.0),
        cam_tgt_w=(1012.0, ry_c + 2.05, -258.0),
        lens=22.0,
    )
    render_view(
        os.path.join(OUT_DIR, "qa_mz22_view3_overview.jpg"),
        cam_pos_w=(1006.0, ay + 36.0, -298.0),
        cam_tgt_w=(1014.0, ay + 3.0, -244.0),
        lens=20.0,
    )


if __name__ == "__main__":
    main()
