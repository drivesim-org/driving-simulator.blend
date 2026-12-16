#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_crosswalks_qa.py -- Close-up daylight QA renderer for the Baunatal
Red-Zone Road-Edge & Intersection Micro-Detail module (bz_redzone_junction_microdetails).

Imports the exported GLB at its exact registration placement, builds detailed
FSB ground context (asphalt, kerb faces, sidewalk pavers, grass/verge, white
crosswalk markings, nearby landmark GLB context where available), then renders
2 close-up 3/4 corner QA shots (1280x800 JPEG) to:
  /home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_crosswalks/

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background \
    --python-exit-code 1 --python .../mz_crosswalks/render_crosswalks_qa.py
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

LID = "bz_redzone_junction_microdetails"

OUT_DIR = (
    "/home/user/.gemini/antigravity/brain/"
    "dc538804-6411-49e8-a859-3df201100547/scratch/qa_crosswalks"
)
GLB_PATH = os.path.join(BASE_DIR, "exports", "bz_redzone_junction_microdetails.glb")
MANIFEST_PATH = os.path.join(BASE_DIR, "mz_crosswalks_manifest.json")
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
                 roughness=0.8, metallic=0.0, normal_strength=0.9, uv_scale=(1.0, 1.0)):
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
    if rough_path and os.path.exists(rough_path):
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = bpy.data.images.load(rough_path, check_existing=True)
        tr.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], tr.inputs["Vector"])
        nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    return m


def build_context(idx, ax, ay, az, cx, cz, half):
    """
    Build high-detail local FSB context around (cx, cz): terrain/verge grid,
    asphalt, sidewalk, path, cycle, kerb vertical faces, white road markings.
    Coordinates are in world-anchored local Blender space matching GLB export
    (local X = wx - ax, local Y = -(wz - az), local Z = wy - ay).
    """
    def w2l(wx, wz, wy):
        return (wx - ax, -(wz - az), wy - ay)

    rx0, rx1, rz0, rz1 = cx - half, cx + half, cz - half, cz + half
    # Materials
    pbr = os.path.join(REDZONE_DIR, "pbr_lib")
    m_asph = make_tex_mat(
        "QA_Asphalt", os.path.join(pbr, "asphalt_02_diff.jpg"),
        os.path.join(pbr, "asphalt_02_rough.jpg"), os.path.join(pbr, "asphalt_02_nor.jpg"),
        base_tint=(0.50, 0.51, 0.53, 1.0), roughness=0.80, normal_strength=0.75, uv_scale=(0.25, 0.25))
    m_asph.use_backface_culling = False
    m_kerb = make_tex_mat(
        "QA_Kerb", os.path.join(pbr, "concrete_wall_008_diff.jpg"),
        os.path.join(pbr, "concrete_wall_008_rough.jpg"), os.path.join(pbr, "concrete_wall_008_nor.jpg"),
        base_tint=(0.92, 0.90, 0.86, 1.0), roughness=0.82, normal_strength=0.55, uv_scale=(0.6, 0.6))
    m_kerb.use_backface_culling = False
    m_sw = make_tex_mat(
        "QA_Sidewalk", os.path.join(pbr, "concrete_layers_02_diff.jpg"),
        os.path.join(pbr, "concrete_layers_02_rough.jpg"), None,
        base_tint=(0.78, 0.76, 0.72, 1.0), roughness=0.86, normal_strength=0.5, uv_scale=(0.35, 0.35))
    m_sw.use_backface_culling = False
    m_verge = make_tex_mat(
        "QA_Verge", os.path.join(pbr, "park_grass_diff.jpg"),
        None, os.path.join(pbr, "park_grass_nor.jpg"),
        base_tint=(0.72, 0.78, 0.55, 1.0), roughness=0.92, normal_strength=0.55, uv_scale=(0.25, 0.25))
    m_verge.use_backface_culling = False
    m_path = make_solid_mat("QA_Path", (0.44, 0.42, 0.39), 0.86, 0.16)
    m_path.use_backface_culling = False
    m_mark = make_solid_mat("QA_MarkWhite", (0.86, 0.86, 0.84), 0.68, 0.20)
    m_mark.use_backface_culling = False
    qa_mats = [m_asph, m_kerb, m_sw, m_verge, m_path, m_mark]

    # 1) Terrain base grid (high resolution near center for smooth ground)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # 2) Exact FSB triangles for materials 0 (asphalt), 7 (sidewalk), 9 (verge),
    #    2 (paving), 3 (sett), 12 (path), 13 (cycle), 8 (kerb vertical faces)
    # Use exact fsb index arrays
    tri_mat_to_qa = {0: 0, 8: 1, 7: 2, 9: 3, 2: 2, 3: 2, 12: 4, 13: 4}
    uv_scale = {0: 1.0 / 4.0, 1: 1.0 / 1.2, 2: 1.0 / 2.0, 3: 1.0 / 3.0, 4: 1.0 / 2.0, 5: 1.0}

    def add_tri(tri, qa_mi, y_off=0.0):
        xs, ys, zs = tri[:, 0], tri[:, 1], tri[:, 2]
        # outward check: skip underside? all FSB triangles exist both sides; include
        try:
            f = bm.faces.new((
                bm.verts.new(w2l(float(xs[0]), float(zs[0]), float(ys[0]) + y_off)),
                bm.verts.new(w2l(float(xs[1]), float(zs[1]), float(ys[1]) + y_off)),
                bm.verts.new(w2l(float(xs[2]), float(zs[2]), float(ys[2]) + y_off)),
            ))
            f.material_index = qa_mi
            sc = uv_scale.get(qa_mi, 0.25)
            for lp in f.loops:
                v = lp.vert.co
                if qa_mi == 1:
                    lp[uv_layer].uv = (v.x * 0.8 + v.z * 0.3, v.z * 0.8)
                else:
                    lp[uv_layer].uv = (v.x * sc, v.y * sc)
        except ValueError:
            pass

    t0 = time.time()
    # Filter triangles in ROI with exact index grids: iterate all idx.tris and select by bbox
    tris = idx.tris
    gmats = idx.mats
    x_min = tris[:, :, 0].min(axis=1)
    x_max = tris[:, :, 0].max(axis=1)
    z_min = tris[:, :, 2].min(axis=1)
    z_max = tris[:, :, 2].max(axis=1)
    sel = (x_max >= rx0) & (x_min <= rx1) & (z_max >= rz0) & (z_min <= rz1)
    for tid in np.where(sel)[0]:
        m = int(gmats[tid])
        if m not in tri_mat_to_qa:
            continue
        qa_mi = tri_mat_to_qa[m]
        # lift sidewalk/paving slightly to avoid z-fight with terrain? no terrain mesh added separately
        y_off = 0.0
        if m == 8:
            # kerb vertical faces: engine synthesizes a 14 cm cap at topY + 0.01,
            # add a thin cap strip for QA context matching engine look:
            add_tri(tris[tid], qa_mi, y_off=0.0)
        else:
            yo = -0.012 if (m in (7, 2, 3, 12, 13)) else 0.0
            add_tri(tris[tid], qa_mi, y_off=yo)

    # 3) White road markings (mark_a8 == 20) slightly above asphalt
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
                f.material_index = 5
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x * 0.25, v.y * 0.25)
            except ValueError:
                pass

    # 4) Kerb cap strips along mat 8 top edges (synthesized 14 cm granite cap, top +0.01)
    m8 = idx.tris[idx.mats == 8]
    # collect top edges near ROI
    edges = []
    for t in m8:
        if t[:, 0].max() < rx0 or t[:, 0].min() > rx1 or t[:, 2].max() < rz0 or t[:, 2].min() > rz1:
            continue
        ord_y = np.argsort(t[:, 1])
        a = t[ord_y[2]]
        b = t[ord_y[1]]
        if abs(float(a[1]) - float(b[1])) < 0.09:
            L = math.hypot(float(a[0]) - float(b[0]), float(a[2]) - float(b[2]))
            if L > 0.12:
                edges.append((a, b))
    # for each edge, add a 14 cm flat cap quad + 14 cm outward skirt lip? We don't know outward,
    # determine outward by checking asphalt on one side vs non-asphalt; simpler: extend cap
    # 7 cm to each side? Instead find outward from FSB mats at midpoint.
    for a, b in edges:
        mx, mz = 0.5 * (float(a[0]) + float(b[0])), 0.5 * (float(a[2]) + float(b[2]))
        dx, dz = float(b[0]) - float(a[0]), float(b[2]) - float(a[2])
        nl = math.hypot(dx, dz)
        if nl < 1e-5:
            continue
        nx, nz = -dz / nl, dx / nl
        p_plus = (mx + nx * 0.10, mz + nz * 0.10)
        p_minus = (mx - nx * 0.10, mz - nz * 0.10)
        # outward = non-asphalt side (if plus is asphalt, flip)
        if idx.has_asphalt(*p_plus) and not idx.has_asphalt(*p_minus):
            nx, nz = -nx, -nz
        elif idx.has_asphalt(*p_plus) and idx.has_asphalt(*p_minus):
            continue
        ky = 0.5 * (float(a[1]) + float(b[1])) + 0.010
        # cap from kerb edge -2cm (over kerb face) to +14cm outward
        w0, w1 = -0.02, 0.14
        try:
            p0 = (float(a[0]) + nx * w0, float(a[1]) + 0.010, float(a[2]) + nz * w0)
            p1 = (float(b[0]) + nx * w0, float(b[1]) + 0.010, float(b[2]) + nz * w0)
            p2 = (float(b[0]) + nx * w1, float(b[1]) + 0.010, float(b[2]) + nz * w1)
            p3 = (float(a[0]) + nx * w1, float(a[1]) + 0.010, float(a[2]) + nz * w1)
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

    mesh = bpy.data.meshes.new("CW_QA_FSB_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in qa_mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("CW_QA_FSB", mesh)
    bpy.context.collection.objects.link(obj)
    print(f"[QA] context built in {time.time() - t0:.1f}s")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        man = json.load(f)
    ax, az = [float(v) for v in man["anchor_xz"]]
    ay = float(man["anchor_y"])

    # Load exact FSB index to build context around each shot
    idx = fx.ExactFSBIndex()
    exact_ay = float(idx.hgt_at(ax, az))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    engines = [i.identifier for i in scn.render.bl_rna.properties["engine"].enum_items]
    scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scn, "eevee"):
        if hasattr(scn.eevee, "taa_render_samples"):
            scn.eevee.taa_render_samples = 32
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

    world = bpy.data.worlds.new("CWDayWorld")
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
        sky.sun_rotation = math.radians(215.0)
    wnt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("CW_Sun", type="SUN")
    sun_d.energy = 3.4
    sun_d.color = (1.0, 0.95, 0.88)
    sun_d.angle = math.radians(1.0)
    sun_o = bpy.data.objects.new("CW_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    elev = math.radians(38.0)
    azim = math.radians(215.0)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()

    cam_d = bpy.data.cameras.new("CW_QA_Cam")
    cam_d.clip_start = 0.05
    cam_d.clip_end = 1800.0
    cam_o = bpy.data.objects.new("CW_QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    scn.camera = cam_o

    fill_d = bpy.data.lights.new("CW_Fill", type="SUN")
    fill_d.energy = 1.0
    fill_d.color = (0.85, 0.92, 1.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("CW_Fill", fill_d)
    bpy.context.collection.objects.link(fill_o)

    # Pick shot sites from named_sites: ZOB/FEA West (rich multi-detail corner) and FEA Central / MZ41
    named = {s["name"]: s for s in man.get("named_sites", [])}

    shots = [
        # Shot 1: close-up corner at FEA West / Z350 crossing showing white tactile pad,
        # cast-iron gully and granite bollards on curb/sidewalk strip
        {
            "name": "qa_crosswalks_shot1_fea_west_corner.jpg",
            "site": "FEA_West_Junction",
            "offset": (2.15, 1.02, -2.25),   # camera offset in world (dx, dy_up, dz_south) relative to site target
            "target": (0.0, 0.16, 0.0),
            "lens": 35.0,
            "half": 14.0,
        },
        # Shot 2: close-up corner at Theodor-Heuss MZ-41 showing tactile pad + gully + bollard
        {
            "name": "qa_crosswalks_shot2_theodor_heuss_mz41.jpg",
            "site": "TheodorHeuss_MZ41",
            "offset": (-2.05, 1.00, 2.15),
            "target": (0.0, 0.16, 0.0),
            "lens": 35.0,
            "half": 14.0,
        },
    ]

    for si, shot in enumerate(shots):
        # Rebuild context and import GLB for each shot in fresh scene state (memory-safe)
        # Delete previous context/mesh objects if present
        for o in list(bpy.data.objects):
            if o.name.startswith(("CW_QA_FSB", LID)):
                bpy.data.objects.remove(o, do_unlink=True)
        site = named.get(shot["site"])
        if site is None:
            raise RuntimeError(f"Missing named site {shot['site']}")
        items = site["near_items"]
        if items:
            # cluster around closest item to named site for tight close-up framing
            swx, swz = float(site["wx"]), float(site["wz"])
            near0 = min(items, key=lambda it: math.hypot(it["x"] - swx, it["z"] - swz))
            cluster = [it for it in items if math.hypot(it["x"] - near0["x"], it["z"] - near0["z"]) <= 3.6]
            if not cluster:
                cluster = [near0]
            cx = float(np.mean([it["x"] for it in cluster]))
            cz = float(np.mean([it["z"] for it in cluster]))
            site_y = float(np.mean([it.get("y_top", it["y_base"]) for it in cluster]))
        else:
            cx, cz = float(site["wx"]), float(site["wz"])
            site_y = exact_ay

        print(f"[QA] Shot {si + 1} site={shot['site']} center=({cx:.2f},{cz:.2f}) y={site_y:.2f} items={len(items)}")
        build_context(idx, ax, exact_ay, az, cx, cz, shot["half"])

        # Import exported GLB at registration anchor placement
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=GLB_PATH)
        new_objs = [o for o in bpy.data.objects if o not in before]
        loc = Vector((ax - ax, -(az - az), ay - exact_ay + 0.0))  # yOffset 0
        # GLB exported with yup=True: import_scene.gltf converts to Blender Z-up with
        # +Y glTF -> Blender +Z, glTF +Z -> Blender -Y, so imported local coords already
        # match local Blender (x=wx-ax, y=-(wz-az), z=wy-ay). Place at origin with z offset.
        for o in new_objs:
            if o.parent is None:
                o.location = Vector((0.0, 0.0, loc.z))

        # Position camera close-up 3/4 view aimed at the detail cluster center
        off = shot["offset"]
        tgt = shot["target"]
        cam_pos_w = (cx + tgt[0] + off[0], site_y + off[1], cz + tgt[2] + off[2])
        cam_tgt_w = (cx + tgt[0], site_y + tgt[1], cz + tgt[2])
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
