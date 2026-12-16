#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_street_furniture_qa.py -- Daylight eye-level (H=1.75 m) QA renderer for
the Baunatal Red-Zone German Street Furniture module (bz_redzone_street_furniture).

Imports the compacted GLB at its exact registration anchor (local origin),
builds textured dark FSB asphalt + sidewalk/paving/verge/kerb context around
each shot site, imports nearby landmark GLBs in their registered placement,
and renders 2 crisp 1280x800 JPEGs to:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_street_furniture/

Shot 1: Kirchbaunaer Strasse hub (1008, -264): Briefkasten, Altglascontainer,
        Parkscheinautomat, park bench, hex planters, StVO drop-posts + Rathaus /
        Birkenallee landmark buildings.
Shot 2: Friedrich-Ebert-Allee east boulevard (595..663, -332..-347): Altglascontainer,
        park bench, Briefkasten, hex planter, StVO drop-posts + FEA streetscape/civic.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_street_furniture/render_street_furniture_qa.py

Strictly ASCII / English (zero Cyrillic).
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

OUT_DIR = (
    "/home/user/.gemini/antigravity/brain/"
    "dc538804-6411-49e8-a859-3df201100547/scratch/qa_street_furniture"
)
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_street_furniture.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "street_furniture_manifest.json")
LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
LANDMARKS_JSON = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json"
TILES = [
    (399, 398), (399, 399),
    (400, 398), (400, 399), (400, 400),
    (401, 398), (401, 399), (401, 400),
    (402, 398), (402, 399), (402, 400),
]


def make_solid_mat(name, rgb, rough=0.84, spec=0.22):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    return m


def make_tex_mat(name, diff_path, nor_path=None, rough_path=None, tint=(1, 1, 1, 1),
                 roughness=0.82, metallic=0.0, normal_strength=0.8, uv_tile=4.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / uv_tile, 1.0 / uv_tile, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    if diff_path and os.path.exists(diff_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(diff_path, check_existing=True)
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = tint
        nt.links.new(td.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint
    if nor_path and os.path.exists(nor_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(nor_path, check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if rough_path and os.path.exists(rough_path):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(rough_path, check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    return m


_FSB_TILE_CACHE = {}


def _load_fsb_tile(ix, iz):
    key = (ix, iz)
    if key in _FSB_TILE_CACHE:
        return _FSB_TILE_CACHE[key]
    p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
    if not os.path.exists(p):
        _FSB_TILE_CACHE[key] = None
        return None
    hdr, payload = fsu._read_fsb(p)
    secs = hdr["sections"]
    tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
    gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
    twx = tcx + gp[:, 0].astype(np.float64) * 0.02
    twz = tcz + gp[:, 2].astype(np.float64) * 0.02
    wy = yb + gp[:, 1].astype(np.float64) * 0.01
    gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
    ga8 = fsu._decode_section(payload, secs["ground_a8"])
    gmats = ga8[gidx[:, 0]]
    mark = None
    if "mark_pos" in secs and "mark_idx" in secs and "mark_a8" in secs:
        mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
        mi = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
        ma = fsu._decode_section(payload, secs["mark_a8"])
        if len(mi) > 0:
            mwx = tcx + mp[:, 0] * 0.02
            mwy = yb + mp[:, 1] * 0.01
            mwz = tcz + mp[:, 2] * 0.02
            mm = ma[mi[:, 0]].astype(np.int32)
            mark = (mwx, mwy, mwz, mi, mm)
    val = (twx, wy, twz, gidx, gmats, mark)
    _FSB_TILE_CACHE[key] = val
    return val


def build_fsb_context(ax, ay, az, cx, cz, half, fsb):
    """Build textured local FSB ground context (base grid + asphalt, paving, sett, sidewalk, kerb, verge, marks)."""
    pbr = os.path.join(REDZONE_DIR, "pbr_lib")
    m_base = make_solid_mat("SF_QA_Base", (0.34, 0.34, 0.33), 0.90, 0.14)
    m_asph = make_tex_mat(
        "SF_QA_Asph", os.path.join(pbr, "asphalt_02_diff.jpg"),
        nor_path=os.path.join(pbr, "asphalt_02_nor.jpg"),
        rough_path=os.path.join(pbr, "asphalt_02_rough.jpg"),
        tint=(0.40, 0.41, 0.43, 1.0), roughness=0.78, normal_strength=0.65, uv_tile=4.0)
    m_paving = make_tex_mat(
        "SF_QA_Paving", os.path.join(pbr, "rectangular_paving_diff.jpg"),
        nor_path=os.path.join(pbr, "rectangular_paving_nor.jpg"),
        rough_path=os.path.join(pbr, "rectangular_paving_rough.jpg"),
        tint=(0.86, 0.85, 0.82, 1.0), roughness=0.84, normal_strength=0.65, uv_tile=2.4)
    m_sett = make_tex_mat(
        "SF_QA_Sett", os.path.join(pbr, "cobblestone_03_diff.jpg"),
        nor_path=os.path.join(pbr, "cobblestone_03_nor.jpg"),
        tint=(0.80, 0.78, 0.74, 1.0), roughness=0.84, normal_strength=0.7, uv_tile=2.0)
    m_sw = make_tex_mat(
        "SF_QA_Sidewalk", os.path.join(pbr, "concrete_layers_02_diff.jpg"),
        nor_path=os.path.join(pbr, "concrete_layers_02_nor.jpg"),
        tint=(0.76, 0.75, 0.72, 1.0), roughness=0.86, normal_strength=0.55, uv_tile=2.0)
    m_kerb = make_solid_mat("SF_QA_Kerb", (0.68, 0.66, 0.62), 0.82, 0.18)
    m_verge = make_tex_mat(
        "SF_QA_Verge", os.path.join(pbr, "park_grass_diff.jpg"),
        nor_path=os.path.join(pbr, "park_grass_nor.jpg"),
        tint=(0.54, 0.68, 0.42, 1.0), roughness=0.92, normal_strength=0.5, uv_tile=4.0)
    m_mark = make_solid_mat("SF_QA_MarkWhite", (0.86, 0.86, 0.84), 0.68, 0.20)
    qa_mats = [m_asph, m_paving, m_sett, m_sw, m_kerb, m_verge, m_mark, m_base]
    for m in qa_mats:
        m.use_backface_culling = False

    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    rx0, rx1, rz0, rz1 = cx - half, cx + half, cz - half, cz + half
    mat_map = {0: 0, 2: 1, 3: 2, 7: 3, 8: 4, 9: 5, 12: 3, 13: 3}

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Base terrain grid under everything so FSB/landmark gaps never show voids
    nx, nz = 20, 20
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = []
    for z in gz:
        row = []
        for x in gx:
            try:
                hy = float(fsb.hgt_at(float(x), float(z))) - 0.10
            except Exception:
                hy = ay - 0.10
            row.append(bm.verts.new(w2l(float(x), float(z), hy)))
        gv.append(row)
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 7
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x, v.y)

    for ix, iz in TILES:
        tile = _load_fsb_tile(ix, iz)
        if tile is None:
            continue
        twx, wy, twz, gidx, gmats, mark = tile
        if twx.max() < rx0 or twx.min() > rx1 or twz.max() < rz0 or twz.min() > rz1:
            continue
        for k in range(len(gidx)):
            m = int(gmats[k])
            if m not in mat_map:
                continue
            tri = gidx[k]
            xs, ys, zs = twx[tri], wy[tri], twz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = mat_map[m]
            zo = 0.0 if m in (0, 8) else (-0.012 if m in (7, 2, 3, 12, 13) else -0.015)
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                ))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x, v.y)
            except ValueError:
                pass

        # White road markings near shot (mark_a8 == 20)
        if mark is not None:
            mwx, mwy, mwz, mi, mm = mark
            for k in range(len(mi)):
                if int(mm[k]) != 20:
                    continue
                tri = mi[k]
                xs, ys, zs = mwx[tri], mwy[tri] + 0.012, mwz[tri]
                if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                    continue
                try:
                    f = bm.faces.new((
                        bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]))),
                        bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]))),
                        bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]))),
                    ))
                    f.material_index = 6
                    for lp in f.loops:
                        v = lp.vert.co
                        lp[uv_layer].uv = (v.x, v.y)
                except ValueError:
                    pass

    mesh = bpy.data.meshes.new("SF_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in qa_mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("SF_QA_FSB", mesh)
    bpy.context.collection.objects.link(obj)
    print(f"[SF_QA] FSB context built around ({cx:.1f},{cz:.1f}), half={half}")


def import_glb_transformed(filepath, mat_world, prefix="CTX_LM_"):
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=filepath)
    except Exception as exc:
        print(f"[SF_QA] skip import {filepath}: {exc}")
        return 0
    new_objs = [o for o in bpy.data.objects if o not in before]
    for o in new_objs:
        o.name = prefix + o.name if not o.name.startswith(prefix) else o.name
        if o.parent is None:
            o.matrix_world = mat_world @ o.matrix_world
    return len(new_objs)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    with open(LANDMARKS_JSON, "r", encoding="utf-8") as f:
        lm_by_id = {b.get("id"): b for b in json.load(f).get("buildings", [])}

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    engines = [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items]
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scn, "eevee"):
        if hasattr(scn.eevee, "taa_render_samples"):
            scn.eevee.taa_render_samples = 4
        if hasattr(scn.eevee, "use_shadows"):
            scn.eevee.use_shadows = True
        if hasattr(scn.eevee, "use_gtao"):
            scn.eevee.use_gtao = True
    scn.render.resolution_x = 1280
    scn.render.resolution_y = 800
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "JPEG"
    scn.render.image_settings.quality = 92
    vts = [i.identifier for i in scn.view_settings.bl_rna.properties["view_transform"].enum_items]
    scn.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scn.view_settings.exposure = -0.85

    # Daylight sky + sun
    world = bpy.data.worlds.new("SF_QA_World")
    scn.world = world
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
        sky.sun_elevation = math.radians(38.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(225.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("SF_QA_Sun", type="SUN")
    sun_d.energy = 4.4
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("SF_QA_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(225.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("SF_QA_Cam")
    cam_d.clip_start = 0.15
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("SF_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scn.camera = cam_o

    fill_d = bpy.data.lights.new("SF_QA_Fill", type="SUN")
    fill_d.energy = 1.5
    fill_d.color = (0.86, 0.93, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("SF_QA_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    # Import our exported street furniture GLB (already relative to anchor)
    bpy.ops.import_scene.gltf(filepath=GLB_PATH)
    print(f"[SF_QA] imported {GLB_PATH}")

    fsb = fsu.FSBSurfaceSampler(TILES, ax, az, roi=None, cell_size=4.0)

    shots = [
        {
            "name": "qa_sf_view1_kirchbaunaer_hub.jpg",
            "cx": 1008.0, "cz": -264.0,
            "half": 58.0,
            "landmarks": [
                "bz_mz22_birkenallee_west",
                "bz_z4_rathaus_shell_kirchbaunaer",
            ],
            "cam_pos": (1016.0, fsb.hgt_at(1016.0, -280.0) + 1.75, -280.0),
            "cam_tgt": (1004.5, fsb.hgt_at(1004.5, -264.5) + 0.95, -264.5),
            "lens": 21.0,
        },
        {
            "name": "qa_sf_view2_fea_boulevard.jpg",
            "cx": 632.0, "cz": -340.0,
            "half": 62.0,
            "landmarks": [
                "uf2_fea_east_civic",
            ],
            "cam_pos": (596.0, fsb.hgt_at(596.0, -334.0) + 1.75, -334.0),
            "cam_tgt": (636.0, fsb.hgt_at(636.0, -341.0) + 1.05, -341.0),
            "lens": 19.0,
        },
    ]

    only_view = None
    for arg in sys.argv:
        if arg.startswith("--view="):
            only_view = int(arg.split("=", 1)[1])

    for si, shot in enumerate(shots):
        if only_view is not None and (si + 1) != only_view:
            continue
        for o in list(bpy.data.objects):
            if o.name.startswith(("SF_QA_FSB", "CTX_LM_")):
                bpy.data.objects.remove(o, do_unlink=True)
        cx, cz = shot["cx"], shot["cz"]
        build_fsb_context(ax, ay, az, cx, cz, shot["half"], fsb)

        for lid in shot["landmarks"]:
            ent = lm_by_id.get(lid)
            if not ent:
                print(f"[SF_QA] landmark not in landmarks.json: {lid}")
                continue
            gpath = os.path.join(LANDMARKS_DIR, os.path.basename(ent.get("glb", "")))
            if not os.path.exists(gpath):
                print(f"[SF_QA] missing landmark GLB: {gpath}")
                continue
            lx = float(ent["x"])
            lz = float(ent["z"])
            gy = float(fsb.hgt_at(lx, lz))
            loc = Vector((lx - ax, -(lz - az), (gy - ay) + float(ent.get("yOffset", 0.0))))
            yaw_r = math.radians(float(ent.get("yawDeg", 0.0)))
            rot = Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix().to_4x4()
            mat_w = Matrix.Translation(loc) @ rot @ Matrix.Scale(float(ent.get("scale", 1.0)), 4)
            n = import_glb_transformed(gpath, mat_w)
            print(f"[SF_QA] imported landmark {lid} ({n} objs) anchor=({lx:.1f},{lz:.1f}) y={gy:.2f}")

        c_pos = Vector((shot["cam_pos"][0] - ax, -(shot["cam_pos"][2] - az), shot["cam_pos"][1] - ay))
        c_tgt = Vector((shot["cam_tgt"][0] - ax, -(shot["cam_tgt"][2] - az), shot["cam_tgt"][1] - ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = float(shot["lens"])
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()

        out_jpg = os.path.join(OUT_DIR, shot["name"])
        scn.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        print(f"[SF_QA] Rendered {out_jpg}")


if __name__ == "__main__":
    main()
