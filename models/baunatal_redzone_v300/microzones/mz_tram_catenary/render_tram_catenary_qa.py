#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_tram_catenary_qa.py -- Driver eye-level (H=1.75 m) daylight QA renderer for
the Baunatal Red-Zone Tram Line 5 Overhead Catenary & Crossing Signals GLB.

Renders 2 crisp driver eye-level (H=1.75 m) views (1280x800 JPEG) to:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_tram_catenary/
    1) 01_crossing_andreaskreuz_catenary.jpg -- road-tram level crossing showing
       StVO Andreaskreuz Z201, red/amber flashing beacons, H-beam catenary mast &
       overhead contact/messenger wires.
    2) 02_curving_corridor_masts_wires.jpg -- along the east curving tram corridor
       showing green/galvanized H-beam masts, cantilevered auslegers, contact wire,
       messenger wire, and droppers.

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background \
    -t 2 --python-exit-code 1 --python .../mz_tram_catenary/render_tram_catenary_qa.py

Strictly ASCII / English (zero Cyrillic).
"""

import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
MZ_CW_DIR = os.path.join(REDZONE_DIR, "microzones", "mz_crosswalks")
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (MZ_CW_DIR, REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

LID = "bz_redzone_tram_catenary"
OUT_DIR = (
    "/home/user/.gemini/antigravity/brain/"
    "dc538804-6411-49e8-a859-3df201100547/scratch/qa_tram_catenary"
)
os.makedirs(OUT_DIR, exist_ok=True)
GLB_PATH = os.path.join(BASE_DIR, "exports", f"{LID}.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "tram_catenary_manifest.json")


def make_solid_mat(name, rgb, rough=0.80, spec=0.25):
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


def make_tex_mat(name, diff_path, rough_path=None, nor_path=None, base_tint=(1, 1, 1, 1),
                 roughness=0.82, metallic=0.0, normal_strength=0.8, uv_scale=(0.25, 0.25)):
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
    mp.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    if diff_path and os.path.exists(diff_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(diff_path, check_existing=True)
        nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = base_tint
        nt.links.new(td.outputs["Color"], mix.inputs[6])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_tint
    if nor_path and os.path.exists(nor_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(nor_path, check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def build_context(idx, ax, ay, az, cx, cz, half):
    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    rx0, rx1, rz0, rz1 = cx - half, cx + half, cz - half, cz + half
    pbr = os.path.join(REDZONE_DIR, "pbr_lib")
    m_asph = make_tex_mat(
        "QA_CatAsph", os.path.join(pbr, "asphalt_02_diff.jpg"),
        os.path.join(pbr, "asphalt_02_rough.jpg"), os.path.join(pbr, "asphalt_02_nor.jpg"),
        base_tint=(0.50, 0.51, 0.53, 1.0), roughness=0.80, normal_strength=0.75, uv_scale=(0.25, 0.25))
    m_asph.use_backface_culling = False
    m_kerb = make_tex_mat(
        "QA_CatKerb", os.path.join(pbr, "concrete_wall_008_diff.jpg"),
        os.path.join(pbr, "concrete_wall_008_rough.jpg"), os.path.join(pbr, "concrete_wall_008_nor.jpg"),
        base_tint=(0.92, 0.90, 0.86, 1.0), roughness=0.82, normal_strength=0.55, uv_scale=(0.6, 0.6))
    m_kerb.use_backface_culling = False
    m_sw = make_tex_mat(
        "QA_CatSidewalk", os.path.join(pbr, "concrete_layers_02_diff.jpg"),
        os.path.join(pbr, "concrete_layers_02_rough.jpg"), None,
        base_tint=(0.78, 0.76, 0.72, 1.0), roughness=0.86, normal_strength=0.5, uv_scale=(0.35, 0.35))
    m_sw.use_backface_culling = False
    m_verge = make_tex_mat(
        "QA_CatVerge", os.path.join(pbr, "park_grass_diff.jpg"),
        None, os.path.join(pbr, "park_grass_nor.jpg"),
        base_tint=(0.72, 0.78, 0.55, 1.0), roughness=0.92, normal_strength=0.55, uv_scale=(0.25, 0.25))
    m_verge.use_backface_culling = False
    m_path = make_solid_mat("QA_CatPath", (0.44, 0.42, 0.39), 0.86, 0.16)
    m_path.use_backface_culling = False
    m_mark = make_solid_mat("QA_CatMarkWhite", (0.86, 0.86, 0.84), 0.68, 0.20)
    m_mark.use_backface_culling = False
    m_rail = make_solid_mat("QA_CatRailSteel", (0.30, 0.28, 0.26), 0.42, 0.78)
    m_rail.use_backface_culling = False
    qa_mats = [m_asph, m_kerb, m_sw, m_verge, m_path, m_mark, m_rail]

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    tri_mat_to_qa = {0: 0, 8: 1, 7: 2, 9: 3, 2: 2, 3: 2, 12: 4, 13: 4}
    uv_scales = {0: 0.25, 1: 0.45, 2: 0.35, 3: 0.25, 4: 0.35, 5: 1.0, 6: 1.0}

    def add_tri(tri, qa_mi, y_off=0.0):
        vs = []
        for k in range(3):
            t = w2l(float(tri[k, 0]), float(tri[k, 2]), float(tri[k, 1]) + y_off)
            vs.append(bm.verts.new(t))
        try:
            f = bm.faces.new(vs)
            f.material_index = qa_mi
            f.smooth = False
            sc = uv_scales.get(qa_mi, 0.25)
            for l in f.loops:
                co = l.vert.co
                l[uv_layer].uv = (co.x * sc, co.y * sc)
        except ValueError:
            pass

    # 1) FSB ground triangles
    for tri, m in zip(idx.tris, idx.mats):
        c = tri.mean(axis=0)
        if c[0] < rx0 - 4 or c[0] > rx1 + 4 or c[2] < rz0 - 4 or c[2] > rz1 + 4:
            continue
        mi = tri_mat_to_qa.get(int(m))
        if mi is not None:
            add_tri(tri, mi, y_off=0.0)

    # 2) FSB stock tram rail tracks (struct_pos 82/86/92)
    for tile_id in ["400_399", "401_399", "402_399"]:
        p = f"/home/user/.cache/drivesim-map/tiles/{tile_id}.fsb"
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        if "struct_pos" not in secs or secs["struct_pos"]["n"] == 0:
            continue
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        sp = fsu._decode_section(payload, secs["struct_pos"]).reshape(-1, 3)
        si = fsu._decode_section(payload, secs["struct_idx"]).reshape(-1, 3)
        sa = fsu._decode_section(payload, secs["struct_a8"])
        sx = tcx + sp[:, 0] * 0.02
        sy = yb + sp[:, 1] * 0.01
        sz = tcz + sp[:, 2] * 0.02
        mats = sa[si[:, 0]].astype(np.int32)
        sel = np.isin(mats, [82, 86, 92])
        tris = np.stack([sx[si[sel]], sy[si[sel]], sz[si[sel]]], axis=-1)
        cen = tris.mean(axis=1)
        inb = (cen[:, 0] >= rx0 - 4) & (cen[:, 0] <= rx1 + 4) & (cen[:, 2] >= rz0 - 4) & (cen[:, 2] <= rz1 + 4)
        for tri in tris[inb]:
            add_tri(tri, 6, y_off=0.035)

    # 3) White road markings
    if len(idx.marks20):
        m20 = idx.marks20
        cen = m20.mean(axis=1)
        inb = (cen[:, 0] >= rx0 - 2) & (cen[:, 0] <= rx1 + 2) & (cen[:, 2] >= rz0 - 2) & (cen[:, 2] <= rz1 + 2)
        for tri in m20[inb]:
            add_tri(tri, 5, y_off=0.022)

    mr = bpy.data.meshes.new("CAT_QA_FSB")
    bm.to_mesh(mr)
    bm.free()
    for m in qa_mats:
        mr.materials.append(m)
    scene = bpy.context.scene
    scene.collection.objects.link(bpy.data.objects.new("CAT_QA_FSB", mr))


def setup_scene():
    scn = bpy.context.scene
    engines = [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items]
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scn, "eevee"):
        if hasattr(scn.eevee, "taa_render_samples"):
            scn.eevee.taa_render_samples = 48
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
    scn.view_settings.exposure = -0.80

    world = bpy.data.worlds.new("CATDayWorld")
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
        sky.sun_elevation = math.radians(35.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(205.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("CAT_Sun", type="SUN")
    sun_d.energy = 3.6
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("CAT_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(35.0)
    azim = math.radians(205.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("CAT_QA_Cam")
    cam_d.clip_start = 0.05
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("CAT_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scn.camera = cam_o

    fill_d = bpy.data.lights.new("CAT_Fill", type="SUN")
    fill_d.energy = 1.1
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("CAT_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)
    return cam_o, cam_d, fill_o


def main():
    idx = fx.ExactFSBIndex()
    man = json.load(open(MANIFEST_PATH, "r", encoding="utf-8"))
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    exact_ay = float(idx.hgt_at(ax, az))

    shots = [
        {
            # Driver eye-level H=1.75 m on the north approach of Maximilian-Kolbe-Strasse
            # looking south toward StVO Andreaskreuz Z01/Z02 fronts, red/amber tram beacons,
            # overhead catenary span (+5.55m contact / +6.05..6.55m messenger), and mast M06.
            "name": "01_crossing_andreaskreuz_catenary.jpg",
            "center": (765.0, -22.5),
            "half": 52.0,
            "cam_wxz": (767.5, -31.2),
            "cam_h": 1.75,
            "tgt_w": (768.0, -16.0, 3.1),
            "lens": 21.0,
        },
        {
            # Driver eye-level H=1.75 m along the curving east tram corridor (wx=840..1050)
            # showing H-beam masts M10..M16, cantilevers, contact wire, messenger wire & droppers
            "name": "02_curving_corridor_masts_wires.jpg",
            "center": (950.0, -27.5),
            "half": 72.0,
            "cam_wxz": (830.0, -23.0),
            "cam_h": 1.75,
            "tgt_w": (1045.0, -30.5, 3.8),
            "lens": 24.0,
        },
    ]

    only_shot = None
    for a in sys.argv:
        if a.startswith("--shot="):
            only_shot = int(a.split("=", 1)[1])

    cam_o, cam_d, fill_o = setup_scene()

    for si, shot in enumerate(shots):
        if only_shot is not None and (si + 1) != only_shot:
            continue
        for o in list(bpy.data.objects):
            if o.name.startswith(("CAT_QA_FSB", LID)):
                bpy.data.objects.remove(o, do_unlink=True)
        cx, cz = shot["center"]
        print(f"[QA] Shot {si + 1} {shot['name']} center=({cx},{cz}) half={shot['half']}")
        build_context(idx, ax, exact_ay, az, cx, cz, shot["half"])

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=GLB_PATH)
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.parent is None:
                o.location = Vector((0.0, 0.0, ay - exact_ay))

        cwx, cwz = shot["cam_wxz"]
        gy_cam = float(idx.hgt_at(cwx, cwz))
        c_pos = Vector((cwx - ax, -(cwz - az), (gy_cam + shot["cam_h"]) - exact_ay))
        twx, twz, twh = shot["tgt_w"]
        gy_tgt = float(idx.hgt_at(twx, twz))
        c_tgt = Vector((twx - ax, -(twz - az), (gy_tgt + twh) - exact_ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = float(shot["lens"])
        fill_o.rotation_euler = (c_tgt - c_pos).normalized().to_track_quat("-Z", "Y").to_euler()

        out_jpg = os.path.join(OUT_DIR, shot["name"])
        bpy.context.scene.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}")


if __name__ == "__main__":
    main()
