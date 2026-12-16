#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_mz19_qa.py -- Driver eye-level daylight QA renderer for MZ-19
(bz_mz19_altenbauna_sw). Renders 2 street-level daylight QA views (1280x800
JPEG) showing dark charcoal FSB asphalt, muted grey sidewalks, warm-grey
paver footpaths, smooth granite curbs, connected walkways/driveways,
sandstone walls, dense hedges, thin metal-picket balconies, detailed Hessian
houses/garages, native tree LOD1 proxies, and adjacent landmark context.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/microzones/mz_19/render_mz19_qa.py
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import numpy as np

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
MAPKIT_DIR = os.path.join(REDZONE_DIR, "mapkit")
for _p in (BASE_DIR, MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_mz19"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_mz19_altenbauna_sw.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz19_manifest.json")
GAME_ASSETS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets"
LANDMARKS_JSON = os.path.join(GAME_ASSETS_DIR, "landmarks.json")
TILES = [(401, 398), (401, 399)]
AX, AZ = 875.0, -487.0
ROI = (750.0, 985.0, -545.0, -365.0)
ADJACENT_FOR_QA = (
    "baunatal_altenritter_erlenbach_courtyards",
    "bz_z4_europaplatz_cineplex_aral",
    "bz_z4_altenritter_altenbauna",
)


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
    # 1) FSB context mesh: grass/terrain grid + live FSB asphalt/sidewalk triangles
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_Asphalt", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.16, 0.17, 0.185, 1.0), roughness=0.82, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    m_path = make_solid_mat("QA_SidewalkFSB", (0.40, 0.40, 0.38), 0.86, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_Grass", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.38, 0.50, 0.27, 1.0), roughness=0.92, normal_strength=0.55,
    )
    m_grass.use_backface_culling = False
    mats = [m_asph, m_path, m_grass]

    def w2l(wx, wz, wy):
        return (wx - AX, -(wz - AZ), wy - ay)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rx0, rx1, rz0, rz1 = ROI
    nx, nz = 110, 84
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
            if m not in (0, 2):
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

    mesh = bpy.data.meshes.new("MZ19_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("MZ19_QA_FSB", mesh))


def import_glb_transformed(filepath, mat_world):
    """Import a GLB and transform its top-level objects by mat_world."""
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=filepath)
    except Exception as exc:
        print(f"[QA] WARN failed to import {filepath}: {exc}")
        return
    new_objs = [o for o in bpy.data.objects if o not in before]
    for o in new_objs:
        if o.parent is None:
            o.matrix_world = mat_world @ o.matrix_world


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
    bpl.render.resolution_x = 1280
    bpl.render.resolution_y = 800
    bpl.render.resolution_percentage = 100
    bpl.render.image_settings.file_format = "JPEG"
    bpl.render.image_settings.quality = 92
    vts = [i.identifier for i in bpl.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpl.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpl.view_settings.exposure = -0.15

    world = bpy.data.worlds.new("MZ19DayWorld")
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
        sky.sun_elevation = math.radians(38.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(225.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("MZ19_Sun", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("MZ19_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(225.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    # 1) Import exported compacted GLB
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)

    # 2) FSB road/terrain context
    ts_ctx = fsu.FSBSurfaceSampler(TILES, AX, AZ, roi=ROI)
    build_context(ts_ctx, ay)

    # 3) Adjacent landmarks for context
    try:
        with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm = json.load(f)
        by_id = {b.get("id"): b for b in lm.get("buildings", [])}
    except Exception:
        by_id = {}
    for lid in ADJACENT_FOR_QA:
        be = by_id.get(lid)
        if not be:
            continue
        gpath = os.path.join(GAME_ASSETS_DIR, be.get("glb", ""))
        if not os.path.exists(gpath):
            continue
        ga = be.get("groundAnchor", be.get("x", 0.0))
        if isinstance(ga, (list, tuple)) and len(ga) >= 2:
            oax, oaz = float(ga[0]), float(ga[1])
        else:
            oax, oaz = float(be.get("x", 0.0)), float(be.get("z", 0.0))
        try:
            oay = float(ts_ctx.hgt_at(oax, oaz))
        except Exception:
            oay = ay
        loc = Vector((oax - AX, -(oaz - AZ), (oay - ay) + float(be.get("yOffset", 0.0))))
        yaw_r = math.radians(float(be.get("yawDeg", 0.0)))
        rot = Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix().to_4x4()
        mat_w = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(be.get("scale", 1.0)), 4)
        import_glb_transformed(gpath, mat_w)
        print(f"[QA] Imported adjacent landmark {lid} at anchor=({oax:.1f},{oaz:.1f}) y={oay:.2f}")

    # 4) Import native tree LOD1 proxies for mz19_tree_* instances
    for te in man.get("tree_instances", []):
        tpath = os.path.join(GAME_ASSETS_DIR, te["glb"])
        if not os.path.exists(tpath):
            print(f"[QA] WARN missing tree GLB {tpath}")
            continue
        tx, tz = float(te["x"]), float(te["z"])
        try:
            ty = float(ts_ctx.hgt_at(tx, tz))
        except Exception:
            ty = ay
        loc = Vector((tx - AX, -(tz - AZ), (ty - ay) + float(te.get("yOffset", 0.0))))
        rot = Euler((0.0, 0.0, math.radians(float(te.get("yawDeg", 0.0)))), "XYZ").to_matrix().to_4x4()
        mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(te.get("scale", 1.0)), 4)
        import_glb_transformed(tpath, mat_t)

    # 5) Camera & fill light
    cam_d = bpy.data.cameras.new("MZ19_QA_Cam")
    cam_d.lens = 24.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("MZ19_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    bpl.camera = cam_o

    fill_d = bpy.data.lights.new("MZ19_Fill", type="SUN")
    fill_d.energy = 1.6
    fill_d.color = (0.88, 0.94, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("MZ19_Fill", fill_d)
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
        im = Image.open(out_jpg).convert("RGB")
        arr = np.asarray(im, dtype=np.float32)
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        print(f"[QA] Rendered {out_jpg} mean_luma={luma.mean():.1f} std={luma.std():.1f} black_frac={(luma < 6).mean():.3f}")

    # Driver eye-level (H=1.75 m above FSB surface) daylight views
    # View 1: Am Muehlenacker looking east toward garages, e0/e1/e2/e3, hedges, trees
    v1_cam = (819.5, ts_ctx.hgt_at(819.5, -456.0) + 1.75, -456.0)
    v1_tgt = (915.0, ts_ctx.hgt_at(915.0, -458.5) + 1.25, -458.5)
    only = [a for a in sys.argv[1:] if a.startswith("view=") or a.startswith("--view=")]
    want = only[0].split("=", 1)[1] if only else "all"
    if want in ("all", "1"):
        render_view(os.path.join(OUT_DIR, "qa_mz19_view1_am_muehlenacker_east.jpg"), v1_cam, v1_tgt, lens=24.0)

    # View 2: Am Muehlenacker looking west toward junction, curved corner fillets, cp1/wg1
    v2_cam = (913.5, ts_ctx.hgt_at(913.5, -457.8) + 1.75, -457.8)
    v2_tgt = (818.0, ts_ctx.hgt_at(818.0, -455.5) + 1.25, -455.5)
    if want in ("all", "2"):
        render_view(os.path.join(OUT_DIR, "qa_mz19_view2_am_muehlenacker_west.jpg"), v2_cam, v2_tgt, lens=24.0)


if __name__ == "__main__":
    main()
