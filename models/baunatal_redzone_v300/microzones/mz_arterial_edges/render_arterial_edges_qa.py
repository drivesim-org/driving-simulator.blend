#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_arterial_edges_qa.py -- Daylight driver eye-level (H=1.75 m) QA
renderer for the Baunatal Arterial Cycleways, Guardrails & Median Islands
module (bz_redzone_arterial_edges).

Builds textured FSB ground context (dark charcoal asphalt, muted concrete
sidewalks/verge paving, kerb caps, road markings), imports the exported GLB at
registration anchor, imports nearby landmarks for context, and renders two
crisp 1280x800 driver eye-level JPEG views to:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges/

Run ONLY via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 \
    --python-exit-code 1 --python .../mz_arterial_edges/render_arterial_edges_qa.py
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
REDZONE_DIR = os.path.dirname(os.path.dirname(BASE_DIR))
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (BASE_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fsb_exact as fx
import baunatal_core_fsb_utils as fsu

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_arterial_edges"
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_arterial_edges.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz_arterial_edges_manifest.json")
LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"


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


def make_tex_mat(name, diff_path, rough_path=None, nor_path=None, base_tint=(1, 1, 1, 1),
                 roughness=0.8, metallic=0.0, normal_strength=0.9):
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
    if diff_path and os.path.exists(diff_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(diff_path, check_existing=True)
        nt.links.new(tc.outputs["UV"], td.inputs["Vector"])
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
        nt.links.new(tc.outputs["UV"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if rough_path and os.path.exists(rough_path):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(rough_path, check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(tc.outputs["UV"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    return m


def build_context(idx, ax, ay, az, cx, cz, half):
    """Build local FSB context (asphalt, sidewalk, verge, paving, path, kerb caps, markings)."""
    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    rx0, rx1, rz0, rz1 = cx - half, cx + half, cz - half, cz + half
    pbr = os.path.join(REDZONE_DIR, "pbr_lib")
    m_asph = make_tex_mat(
        "QA_Asphalt", os.path.join(pbr, "asphalt_02_diff.jpg"),
        os.path.join(pbr, "asphalt_02_rough.jpg"), os.path.join(pbr, "asphalt_02_nor.jpg"),
        base_tint=(0.24, 0.25, 0.27, 1.0), roughness=0.80, normal_strength=0.75)
    m_asph.use_backface_culling = False
    m_kerb = make_solid_mat("QA_Kerb", (0.50, 0.49, 0.46), 0.82, 0.16)
    m_kerb.use_backface_culling = False
    m_sw = make_tex_mat(
        "QA_Sidewalk", os.path.join(pbr, "concrete_layers_02_diff.jpg"),
        os.path.join(pbr, "concrete_layers_02_rough.jpg"), None,
        base_tint=(0.62, 0.60, 0.56, 1.0), roughness=0.86, normal_strength=0.5)
    m_sw.use_backface_culling = False
    m_verge = make_tex_mat(
        "QA_Verge", os.path.join(pbr, "park_grass_diff.jpg"),
        None, os.path.join(pbr, "park_grass_nor.jpg"),
        base_tint=(0.55, 0.62, 0.42, 1.0), roughness=0.92, normal_strength=0.55)
    m_verge.use_backface_culling = False
    m_pave = make_tex_mat(
        "QA_Paving", os.path.join(pbr, "precast_stone_paving_diff.jpg"),
        os.path.join(pbr, "precast_stone_paving_rough.jpg"), os.path.join(pbr, "precast_stone_paving_nor.jpg"),
        base_tint=(0.66, 0.63, 0.58, 1.0), roughness=0.85, normal_strength=0.55)
    m_pave.use_backface_culling = False
    m_path = make_solid_mat("QA_Path", (0.40, 0.38, 0.35), 0.86, 0.16)
    m_path.use_backface_culling = False
    m_mark = make_solid_mat("QA_MarkWhite", (0.86, 0.86, 0.84), 0.68, 0.20)
    m_mark.use_backface_culling = False
    qa_mats = [m_asph, m_kerb, m_sw, m_verge, m_pave, m_path, m_mark]
    # map FSB mat id -> qa_mats index
    tri_mat_to_qa = {0: 0, 8: 1, 7: 2, 9: 3, 2: 4, 3: 4, 10: 4, 12: 5, 13: 5}
    uv_sc = {0: 0.22, 1: 0.8, 2: 0.30, 3: 0.20, 4: 0.40, 5: 0.40, 6: 0.2}

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    tris = idx.tris; gmats = idx.mats
    x_min = tris[:, :, 0].min(axis=1); x_max = tris[:, :, 0].max(axis=1)
    z_min = tris[:, :, 2].min(axis=1); z_max = tris[:, :, 2].max(axis=1)
    sel = (x_max >= rx0) & (x_min <= rx1) & (z_max >= rz0) & (z_min <= rz1)
    for tid in np.where(sel)[0]:
        m = int(gmats[tid])
        if m not in tri_mat_to_qa:
            continue
        qa_mi = tri_mat_to_qa[m]
        tr = tris[tid]
        xs, ys, zs = tr[:, 0], tr[:, 1], tr[:, 2]
        yo = -0.015 if m in (7, 2, 3, 12, 13, 10) else (0.0 if m == 0 else -0.012)
        try:
            f = bm.faces.new((
                bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + yo)),
                bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + yo)),
                bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + yo)),
            ))
            f.material_index = qa_mi
            sc = uv_sc.get(qa_mi, 0.25)
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x * sc, v.y * sc)
        except ValueError:
            pass

    # White road markings
    if len(idx.marks20):
        mt = idx.marks20
        mx0, mx1 = mt[:, :, 0].min(axis=1), mt[:, :, 0].max(axis=1)
        mz0, mz1 = mt[:, :, 2].min(axis=1), mt[:, :, 2].max(axis=1)
        msel = (mx1 >= rx0) & (mx0 <= rx1) & (mz1 >= rz0) & (mz0 <= rz1)
        for tid in np.where(msel)[0]:
            tr = mt[tid]
            xs, ys, zs = tr[:, 0], tr[:, 1], tr[:, 2]
            try:
                f = bm.faces.new((
                    bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + 0.012)),
                    bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + 0.012)),
                    bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + 0.012)),
                ))
                f.material_index = 6
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x * 0.25, v.y * 0.25)
            except ValueError:
                pass

    # Kerb cap strips along mat 8 top edges
    m8 = idx.tris[idx.mats == 8]
    for t in m8:
        if t[:, 0].max() < rx0 or t[:, 0].min() > rx1 or t[:, 2].max() < rz0 or t[:, 2].min() > rz1:
            continue
        ord_y = np.argsort(t[:, 1])
        a = t[ord_y[2]]; b = t[ord_y[1]]
        if abs(float(a[1]) - float(b[1])) < 0.09:
            L = math.hypot(float(a[0]) - float(b[0]), float(a[2]) - float(b[2]))
            if L <= 0.12:
                continue
            mx, mz = 0.5 * (float(a[0]) + float(b[0])), 0.5 * (float(a[2]) + float(b[2]))
            dx, dz = float(b[0]) - float(a[0]), float(b[2]) - float(a[2])
            nl = math.hypot(dx, dz)
            if nl < 1e-5:
                continue
            nx, nz = -dz / nl, dx / nl
            p_plus = (mx + nx * 0.10, mz + nz * 0.10)
            p_minus = (mx - nx * 0.10, mz - nz * 0.10)
            if idx.has_asphalt(*p_plus) and not idx.has_asphalt(*p_minus):
                nx, nz = -nx, -nz
            elif idx.has_asphalt(*p_plus) and idx.has_asphalt(*p_minus):
                continue
            w0, w1 = -0.02, 0.14
            try:
                p0 = (float(a[0]) + nx * w0, float(a[1]) + 0.008, float(a[2]) + nz * w0)
                p1 = (float(b[0]) + nx * w0, float(b[1]) + 0.008, float(b[2]) + nz * w0)
                p2 = (float(b[0]) + nx * w1, float(b[1]) + 0.008, float(b[2]) + nz * w1)
                p3 = (float(a[0]) + nx * w1, float(a[1]) + 0.008, float(a[2]) + nz * w1)
                f = bm.faces.new((
                    bm.verts.new(w2l(p0[0], p0[2], p0[1])),
                    bm.verts.new(w2l(p1[0], p1[2], p1[1])),
                    bm.verts.new(w2l(p2[0], p2[2], p2[1])),
                    bm.verts.new(w2l(p3[0], p3[2], p3[1])),
                ))
                f.material_index = 1
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x * 0.8 + v.z * 0.3, v.z * 0.8)
            except ValueError:
                pass

    mesh = bpy.data.meshes.new("AE_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in qa_mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("AE_QA_FSB", mesh)
    bpy.context.collection.objects.link(obj)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])
    idx = fx.ExactFSBIndex()
    exact_ay = float(idx.hgt_at(ax, az))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    engines = [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items]
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scn, "eevee"):
        if hasattr(scn.eevee, "taa_render_samples"):
            scn.eevee.taa_render_samples = 16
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
    scn.view_settings.exposure = -0.95

    world = bpy.data.worlds.new("AEDayWorld")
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
        sky.sun_elevation = math.radians(37.0)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(215.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("AE_Sun", type="SUN")
    sun_d.energy = 3.4
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("AE_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(37.0); azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("AE_QA_Cam")
    cam_d.clip_start = 0.10
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("AE_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scn.camera = cam_o

    fill_d = bpy.data.lights.new("AE_Fill", type="SUN")
    fill_d.energy = 1.0
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("AE_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    shots = [
        # View 1: Heinrich-Nordhoff-Str. / Ulmenstr. junction pad (NH_C0) showing all 3 families:
        # galvanized steel guardrail (left), terracotta-red Geh-/Radweg cycle strip with flush grey
        # concrete divider stones (center), and granite-curbed planted median island with bark mulch
        # bed, alpha-MASK groundcover shrubs and cast-iron manhole (right), near mz31 houses.
        {
            "name": "qa_arterial_view1_nordhoff_guardrail_median.jpg",
            "cam_xz": (1182.2, -607.5),
            "cam_h": 1.75,
            "tgt_xz": (1201.8, -600.6),
            "tgt_y": 205.05,
            "lens": 22.0,
            "half": 30.0,
            "cx": 1192.0, "cz": -604.0,
            "landmarks": [
                ("bz_mz31_altenbauna_fne.glb", 1185.1, -596.3),
            ],
        },
        # View 2: Altenritter Str. (south sidewalk AR_East2) showing terracotta-red Geh-/Radweg
        # strip + flush grey concrete divider border beside dark textured FSB asphalt, with
        # adjacent red-zone crosswalk gullies/bollards and z4 Altenritter context.
        {
            "name": "qa_arterial_view2_altenritter_cycleway_guardrail_island.jpg",
            "cam_xz": (1020.5, -680.3),
            "cam_h": 1.75,
            "tgt_xz": (1050.0, -678.2),
            "tgt_y": 213.6,
            "lens": 21.0,
            "half": 32.0,
            "cx": 1040.0, "cz": -678.5,
            "landmarks": [
                ("bz_mz28_altenbauna_fnorth.glb", 1130.3, -685.2),
            ],
        },
    ]

    persistent = {o.name for o in bpy.data.objects}
    only2 = "--only2" in sys.argv
    only1 = "--only1" in sys.argv
    for si, shot in enumerate(shots):
        if only2 and si != 1:
            continue
        if only1 and si != 0:
            continue
        for o in list(bpy.data.objects):
            if o.name not in persistent:
                bpy.data.objects.remove(o, do_unlink=True)
        cx, cz, half = shot["cx"], shot["cz"], shot["half"]
        print(f"[QA] Shot {si + 1} center=({cx},{cz}) half={half}")
        build_context(idx, ax, exact_ay, az, cx, cz, half)

        # import exported arterial edges GLB at registration transform (anchor at ax,az)
        bpy.ops.import_scene.gltf(filepath=GLB_PATH)
        for o in bpy.data.objects:
            if o.name.startswith("bz_redzone_arterial_edges"):
                if o.parent is None:
                    o.location = Vector((ax - ax, -(az - az), ay - exact_ay))

        # nearby landmarks in context: place by their registration anchor and yaw/scale
        # read landmarks.json entries for exact placement
        lm_data = json.load(open("/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks.json", "r", encoding="utf-8"))
        lm_by_id = {b.get("id"): b for b in lm_data["buildings"]}
        for glb_name, lx, lz in shot["landmarks"]:
            lpath = os.path.join(LANDMARKS_DIR, glb_name)
            if not os.path.exists(lpath):
                continue
            lid = glb_name[:-4]
            # crosswalk microdetails imported at its true anchor (389.25,-222.55)
            ent = lm_by_id.get(lid)
            bx, bz = (float(ent["x"]), float(ent["z"])) if ent else (lx, lz)
            byaw = float(ent.get("yawDeg", 0.0)) if ent else 0.0
            bscale = float(ent.get("scale", 1.0)) if ent else 1.0
            byoff = float(ent.get("yOffset", 0.0)) if ent else 0.0
            gy = float(idx.hgt_at(bx, bz))
            before = set(bpy.data.objects)
            try:
                bpy.ops.import_scene.gltf(filepath=lpath)
            except Exception as e:
                print(f"[QA] skip landmark {glb_name}: {e}")
                continue
            new_objs = [o for o in bpy.data.objects if o not in before]
            first_imp = bpy.data.objects[0] if False else None
            loc = Vector((bx - ax, -(bz - az), (gy + byoff) - exact_ay))
            rot = Euler((0.0, 0.0, math.radians(byaw)), "XYZ").to_matrix().to_4x4()
            mat_t = Matrix.Translation(loc) @ rot @ Matrix.Scale(bscale, 4)
            for o in new_objs:
                if o.parent is None:
                    o.matrix_world = mat_t @ o.matrix_world

        cam_h = float(shot["cam_h"])
        cam_pos_w = (shot["cam_xz"][0], float(idx.hgt_at(*shot["cam_xz"])) + cam_h, shot["cam_xz"][1])
        cam_tgt_w = (shot["tgt_xz"][0], shot["tgt_y"], shot["tgt_xz"][1])
        c_pos = Vector((cam_pos_w[0] - ax, -(cam_pos_w[2] - az), cam_pos_w[1] - exact_ay))
        c_tgt = Vector((cam_tgt_w[0] - ax, -(cam_tgt_w[2] - az), cam_tgt_w[1] - exact_ay))
        cam_o.location = c_pos
        cam_o.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = float(shot["lens"])
        fdir = (c_tgt - c_pos).normalized()
        fill_o.rotation_euler = fdir.to_track_quat("-Z", "Y").to_euler()

        out_jpg = os.path.join(OUT_DIR, shot["name"])
        scn.render.filepath = out_jpg
        bpy.ops.render.render(write_still=True)
        print(f"[QA] Rendered {out_jpg}")


if __name__ == "__main__":
    main()
